from pathlib import Path
from PyQt6 import uic
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QMainWindow, QMessageBox, QListWidgetItem, QDialog
from PyQt6.QtGui import QIcon
from search import SORT_OPTIONS, search
from receipt import days_check, format_price
from receipt_window import ReceiptDialog
from filters_window import FiltersDialog
from images import save_image, delete_image
import sqlite3


class MainWindow(QMainWindow):
    def __init__(self, db, user, images_dir):  # initialize with database, authenticated user, and image folder path
        super().__init__()  # run the constructor so the window is set up

        uic.loadUi(Path(__file__).parent / "ui" / "main.ui", self)  # load the ui

        self.db = db  # save database reference
        self.user = user  # store user info
        self.images_dir = images_dir  # store directory path for images
        self.logged_out = False  # track if the window closed
        self.logoutBTN.clicked.connect(self._on_logout_clicked)  # connect logout button

        self.user_id = user["user_id"]
        self.usernameLBL.setText(f"{user['username']}")
        self.settings = self.db.get_settings(self.user_id)  # load user settings from database
        self.receipts = []  # initialize receipts list before loading records
        self.filters = {}  # make filters inactive
        self.sort_order = SORT_OPTIONS[0]  # default sort option
        self.receiptsLST.setSpacing(6)  # fix PyQt6 loadUi ignoring spacing bug
        self.receiptsLST.itemSelectionChanged.connect(self.update_buttons) # connect receipt gallery so button state changes
        self.load_receipts()  # load user's receipts into self.receipts

        self.save_settingsBTN.clicked.connect(self.save_settings) # save settings when save_settingsBTN is clicked
        self.show_settings() # place setting values in settings text fields

        self.addBTN.clicked.connect(self.add_receipt) # open receipt dialog when addBTN is clicked
        self.editBTN.clicked.connect(self.edit_receipt) # edit selected receipt when editBTN is clicked
        self.deleteBTN.clicked.connect(self.delete_receipt) # delete selected receipt when deleteBTN is clicked
        self.receiptsLST.itemDoubleClicked.connect(self.edit_receipt) # edit receipt when double clicked
        self.filtersBTN.clicked.connect(self.open_filters) # connect filtersBTN to open the filter window

        self.searchTXT.textChanged.connect(self.refresh_gallery) # refresh gallery when something is typed in the search text field

    def _on_logout_clicked(self):
        self.logged_out = True  # logout was triggered
        self.close()  # close MainWindow

    def load_receipts(self):
        self.receipts = self.db.receipts(self.user_id)  # store user's receipts
        self.refresh_gallery()

    def show_settings(self): # show current setting values in the corresponding setting text fields
        self.default_warrantyTXT.setText(str(self.settings["default_warranty_days"]))
        self.default_returnTXT.setText(str(self.settings["default_return_days"]))
        self.warranty_thresholdTXT.setText(str(self.settings["warranty_warning_threshold"]))
        self.return_thresholdTXT.setText(str(self.settings["return_warning_threshold"]))

    def save_settings(self):
        try:
            warranty_days = days_check(self.default_warrantyTXT.text(), "Default warranty")  # parse warranty days
            return_days = days_check(self.default_returnTXT.text(), "Default return period")  # parse return days
            warranty_threshold = days_check(self.warranty_thresholdTXT.text(), "Warranty warning")  # parse warranty warning
            return_threshold = days_check(self.return_thresholdTXT.text(), "Return warning")  # parse return warning
        except ValueError as error:  # stop invalid input
            QMessageBox.warning(self, "Invalid Settings", str(error))  # show error popup
            return  # stop before saving to database

        # settings order
        self.db.save_settings( 
            self.user_id,
            warranty_days,
            return_days,
            warranty_threshold,
            return_threshold,
        )

        self.settings = self.db.get_settings(self.user_id)  # verify saved values by reloading from db
        self.show_settings()  # place setting values in settings text fields
        QMessageBox.information(self, "Settings Saved", "Settings saved")  # save successful

        self.refresh_gallery()

    def refresh_gallery(self):
        shown = search(self.receipts, self.searchTXT.text(), self.filters, self.sort_order, self.settings) # find and sort receipts that match current search + filters
        self.receiptsLST.clear() # clear the gallery so we can display only receipts being searched/filtered for

        for receipt in shown:
            warranty, return_ = receipt.status(None, self.settings) # find warranty and return status
            # format receipt information
            receipt_text = "\n".join([
                f"{receipt.product_name}",
                f"{receipt.merchant_name} · {receipt.category_name} · {receipt.purchase_date}",
                f"Warranty: {warranty} · Return: {return_}",
                f"{format_price(receipt.price_cents)}",
            ])

            item = QListWidgetItem(receipt_text) # create a list item that holds receipt details
            item.setData(Qt.ItemDataRole.UserRole, receipt.id) # store receipt id in item for future

            if receipt.image_path:
                full_path = self.images_dir / receipt.image_path # set path for the receipt image
                
                if full_path.exists(): # check if receipt exists
                    item.setIcon(QIcon(str(full_path))) # set receipt image if the receipt exists

            self.receiptsLST.addItem(item) # add item to the receipt gallery

        self.resultsLBL.setText(f"Showing {len(shown)} of {len(self.receipts)} receipts") # show how many receipts were matched

        self.emptyLBL.setVisible(not shown) # show empty message if there are no receipts

        if not self.receipts: # show message when there are no receipts or the search does not match any
            self.emptyLBL.setText('No receipts yet. Press "Add Receipt" to add one.')
        else:
            self.emptyLBL.setText("No receipts match your search.")

        self.update_buttons() # update button status when refreshing gallery

    def update_buttons(self):
        # set edit/delete buttons to be active only when receipts gallery is selected
        self.editBTN.setEnabled(bool(self.receiptsLST.selectedItems())) 
        self.deleteBTN.setEnabled(bool(self.receiptsLST.selectedItems()))

    def name_lists(self):
        merchants = sorted({receipt.merchant_name for receipt in self.receipts}) # collect merchant_name into a set for each receipt
        categories = sorted({receipt.category_name for receipt in self.receipts}) # collect category_name into a set for each receipt
    
        return merchants, categories

    def open_filters(self):
        merchants, categories = self.name_lists() # get values from function above

        dialog = FiltersDialog(merchants, categories, self.filters, self.sort_order) # instantiate filters dialog with current filters and sort order

        if dialog.exec() == QDialog.DialogCode.Accepted: # check if filters were applied
            self.filters = dialog.filters # store selected filters
            self.sort_order = dialog.sort_order # store selected sort order
            self.refresh_gallery() # refresh gallery with new filter

    def selected_receipt(self):
        if not self.receiptsLST.selectedItems():
            return None
        else:
            selected_items = self.receiptsLST.selectedItems() # return list of the selected rows

        receipt_id = selected_items[0].data(Qt.ItemDataRole.UserRole) # read the receipt.id from a hidden label :)

        for receipt in self.receipts:
            if receipt.id == receipt_id: # if a receipt's id matches receipt_id, return the receipt object
                return receipt

        return None # return none if nothing matches

    def add_receipt(self):
        merchants, categories = self.name_lists() # get values from function

        dialog = ReceiptDialog(merchants, categories, self.settings, self.images_dir)  # instantiate receipt dialog
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return # stop if the user cancelled

        image_name = None # there is no image when initially adding a receipt

        if dialog.image_source: # user chooses file
            try:
                image_name = save_image(dialog.image_source, self.images_dir) # copy the file into the images folder of the application
            except (OSError, ValueError) as error:
                QMessageBox.warning(self, "Image Error", str(error)) # show error message if file copy fails
                return

        try: # try to add the receipt to the database
            self.db.add_receipt(
                self.user_id,
                dialog.values["product_name"],
                dialog.values["merchant_name"],
                dialog.values["category_name"],
                dialog.values["price_cents"],
                dialog.values["purchase_date"],
                dialog.values["warranty_days"],
                dialog.values["return_days"],
                image_name,
            )
        except sqlite3.Error as error: # catch SQL error
            delete_image(image_name, self.images_dir) # delete image if receipt was not saved
            QMessageBox.warning(self, "Database Error", str(error)) # show error mesage

            return

        self.load_receipts() # reload receipts from the database

    def edit_receipt(self):
        receipt = self.selected_receipt()

        if not receipt: # if there is no selected receipt, do nothing
            return

        merchants, categories = self.name_lists() # get values from function

        dialog = ReceiptDialog(merchants, categories, self.settings, self.images_dir, receipt)  # instantiate receipt dialog

        if dialog.exec() != QDialog.DialogCode.Accepted:
            return # stop if the user cancelled

        if dialog.image_source: # user chooses image
            try:
                new_name = save_image(dialog.image_source, self.images_dir) # copy the file into the images folder of the application
            except (OSError, ValueError) as error:
                QMessageBox.warning(self, "Image Error", str(error)) # show error message if file copy fails
                return
        elif dialog.image_removed: # user removes image
            new_name = None
        else:
            new_name = receipt.image_path # keep current image

        try:
            ok = self.db.update_receipt(
                self.user_id,
                receipt.id,
                dialog.values["product_name"],
                dialog.values["merchant_name"],
                dialog.values["category_name"],
                dialog.values["price_cents"],
                dialog.values["purchase_date"],
                dialog.values["warranty_days"],
                dialog.values["return_days"],
                new_name,
            )
        except sqlite3.Error: # catch SQL error
            ok = False

        if not ok:
            if dialog.image_source:
                delete_image(new_name, self.images_dir) # delete new image if receipt was not updated
            QMessageBox.warning(self, "Database Error", "Could not update receipt.")
            return

        if new_name != receipt.image_path:
            delete_image(receipt.image_path, self.images_dir) # delete old image after updating receipt

        self.load_receipts() # reload receipts from the database

    def delete_receipt(self):
        receipt = self.selected_receipt()
        
        if not receipt: # if there is no selected receipt, do nothing
            return

        # warn the user before deleting a receipt
        result = QMessageBox.question(self, "Delete receipt", f"Delete {receipt.product_name}? This action cannot be undone.")

        if result != QMessageBox.StandardButton.Yes:
            return
        else:
            self.db.delete_receipt(self.user_id, receipt.id) # delete the receipt record
            delete_image(receipt.image_path, self.images_dir) # delete the receipt's image

        self.load_receipts() # reload receipts from teh database


