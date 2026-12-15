from paths import UI_DIR
from PyQt6 import uic
from PyQt6.QtCore import Qt, QEvent, QRect
from PyQt6.QtWidgets import QMainWindow, QMessageBox, QListWidgetItem, QDialog, QProgressBar, QLabel, QFileDialog, QFrame, QVBoxLayout
from PyQt6.QtGui import QIcon
from search import SORT_OPTIONS, search
from receipt import days_check, format_price, format_status, format_short_price
from receipt_window import ReceiptDialog
from filters_window import FiltersDialog
from images import save_image, delete_image
import sqlite3
from dashboard import summarize, expiry_alerts, format_alert

BAR_STEPS = 1000 # the tallest bar in the spending chart is 1000 steps high
from export import export_csv, export_json
from image_viewer import ImageViewer


class MainWindow(QMainWindow):
    def __init__(self, db, user, images_dir):  # initialize with database, authenticated user, and image folder path
        super().__init__()  # run the constructor so the window is set up

        uic.loadUi(UI_DIR / "main.ui", self)  # load the ui

        self.tabsTAB.setCurrentIndex(0) # open the receipt gallery first when user logs in
        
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
        self.receiptsLST.viewport().installEventFilter(self) # monitor events received by the receipt gallery
        self.filtersBTN.clicked.connect(self.open_filters) # connect filtersBTN to open the filter window

        self.periodCMB.currentTextChanged.connect(self.draw_chart) # update chart when selected period changes

        self.exportLST.itemChanged.connect(self.update_selection) # update selection when a checkbox changes
        self.select_allBTN.clicked.connect(self.select_all) # select all receipts
        self.select_noneBTN.clicked.connect(self.select_none) # uncheck all receipts
        self.export_csvBTN.clicked.connect(self.export_csv_file) # trigger export csv function when button is clicked
        self.export_jsonBTN.clicked.connect(self.export_json_file) # trigger export json function when button is clicked

        self.searchTXT.textChanged.connect(self.refresh_gallery) # refresh gallery when something is typed in the search text field

    def eventFilter(self, watched, event):
        if watched is self.receiptsLST.viewport(): # check if the event occured in the receipt gallery tab

            # check if the user clicked his left mouse button
            if event.type() == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
                position = event.position().toPoint() # find the position of the user's mouse click
                item = self.receiptsLST.itemAt(position) # find the receipt item at the position of the user's mouse click

                if item: # check if a receipt was clicked
                    image_path = item.data(Qt.ItemDataRole.UserRole + 1) # extract the hidden image path to the receipt image
                    item_rect = self.receiptsLST.visualItemRect(item) # find the position and dimensions of the receipt item

                    size_of_image = self.receiptsLST.iconSize() # find the receipt image icon's dimensions

                    if image_path: # check if there is an image
                        image_rect = QRect(
                            item_rect.left(),
                            item_rect.center().y() - size_of_image.height() // 2,
                            size_of_image.width(),
                            size_of_image.height()
                        )

                        if image_rect.contains(position): # check if the image was clicked
                            viewer = ImageViewer(image_path, self) # create the image viewer with the currently displayed image
                            viewer.exec() # open the image viewer
                            return True # image viewer is open

        return super().eventFilter(watched, event) # let other events also work
        
    def _on_logout_clicked(self):
        self.logged_out = True  # logout was triggered
        self.close()  # close MainWindow

    def load_receipts(self):
        self.receipts = self.db.receipts(self.user_id)  # store user's receipts
        self.refresh_gallery() # update user receipt gallery
        self.refresh_dashboard() # update user statistics in dashboard
        self.fill_export_list() # fill the export list with receipts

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

        self.refresh_gallery() # update user receipt gallery
        self.refresh_dashboard() # update user dashboard

    def refresh_gallery(self):
        shown = search(self.receipts, self.searchTXT.text(), self.filters, self.sort_order, self.settings) # find and sort receipts that match current search + filters
        self.receiptsLST.clear() # clear the gallery so we can display only receipts being searched/filtered for

        label = QLabel("No Image") # create a label for receipts without an image
        label.setFixedSize(self.receiptsLST.iconSize()) # make the label the same size as the receipt image
        label.setAlignment(Qt.AlignmentFlag.AlignCenter) # centre the text in the label
        label.setStyleSheet("border: 1px solid palette(mid); border-radius: 4px; background-color: palette(window);") # add a rounded border around the label
        no_image_icon = QIcon(label.grab()) # convert the label to a pixmap and use it as an icon

        for receipt in shown:
            warranty, return_ = receipt.status(None, self.settings) # find warranty and return status
            warranty_left = receipt.days_remaining(receipt.warranty_days) # calculate how many days remain until warranty ends
            return_left = receipt.days_remaining(receipt.return_days) # calculate how many days remain until return ends

            warranty_text = format_status(warranty, warranty_left) # determine the status of the warranty to display
            return_text = format_status(return_, return_left) # determine the status of the return to display
            # format receipt information
            receipt_text = "\n".join([
                f"{receipt.product_name}",
                f"{receipt.merchant_name} · {receipt.category_name} · {receipt.purchase_date}",
                f"Warranty: {warranty_text}",
                f"Return: {return_text}",
                f"{format_price(receipt.price_cents)}",
            ])

            item = QListWidgetItem(receipt_text) # create a list item that holds receipt details
            item.setData(Qt.ItemDataRole.UserRole, receipt.id) # store receipt id in item for future

            full_path = self.images_dir / receipt.image_path if receipt.image_path else None # set path for the receipt image if there is an image attached
            if full_path and full_path.is_file(): # check if the image path is set and the file exists
                item.setIcon(QIcon(str(full_path))) # add an image icon to the receipt if there is an image
                item.setData(Qt.ItemDataRole.UserRole + 1, str(full_path)) # store the path to the receipt image in the item + the user cannot see it :)
            else: # if no image was attached or the file is missing
                item.setIcon(no_image_icon) # show an empty image box in place of the receipt image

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

    def fill_periods(self):
        old = self.periodCMB.currentText() # store currently selected period
        self.periodCMB.blockSignals(True) # stop chart from refreshing while adding years

        self.periodCMB.clear() # clear previous periods
        self.periodCMB.addItem("All years")
        self.periodCMB.addItems([str(year) for year in self.summary["years"]]) # convert years to strings and add them to combo box

        self.periodCMB.setCurrentText(old) # restore chosen period
        self.periodCMB.blockSignals(False) # enable signals again

        self.draw_chart() # refresh chart

    def refresh_dashboard(self):
        self.summary = summarize(self.receipts, self.settings) # calculate user receipt statistics

        # show total spending, active and expired warranties
        self.totalLBL.setText(format_price(self.summary["total"]))
        self.activeLBL.setText(str(self.summary["active_warranties"]))
        self.expiredLBL.setText(str(self.summary["expired_warranties"]))

        self.fill_periods() # fill period combo box
        self.show_categories() # show spending per category
        self.show_alerts() # show upcoming expiry dates

    def clear_layout(self, layout):
        while layout.count(): # repeat until layout is empty
            item = layout.takeAt(0) # remove first item
            if item.widget() != None:
                item.widget().deleteLater() # delete the widget
            elif item.layout() != None:
                self.clear_layout(item.layout()) # empty a chart column

    def draw_chart(self):
        self.clear_layout(self.chart_layout) # clear any previous chart

        self.chart_layout.setRowStretch(1, 1) # allow the bars to take up the remaining vertical space

        if self.periodCMB.currentText() == "All years":
            values = list(self.summary["years"].values()) # calculate spending per year
            labels = [str(year) for year in self.summary["years"]] # turn years into strings
            self.period_totalLBL.setText("Total: " + format_price(self.summary["total"])) # display total spending across all years
        else:
            year = int(self.periodCMB.currentText()) # get selected year
            values = self.summary["months"][year] # get monthly spending for selected year
            labels = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec") # month labels
            self.period_totalLBL.setText(f"Total ({year}): {format_price(self.summary['years'][year])}") # display total spending for the selected year

        highest_bar = max(values, default = 0) # find the highest spending

        if highest_bar == 0:
            highest_bar = 1 # stop chart from crashing when there is no spending (no spending causes division by zero)

        for column, value in enumerate(values): # get the column's number and its spending
            bar_height = round(value * BAR_STEPS / highest_bar) # height of the bar out of BAR_STEPS, compared to the highest spending
            if value > 0 and bar_height == 0:
                bar_height = 1 # keep very small spending visible

            bar = QFrame() # create a rectangle for the bar
            bar.setStyleSheet("background-color: palette(highlight);") # use the user's system's highlight color
            bar.setFixedWidth(20) # make every bar the same width
            bar.setToolTip(format_price(value)) # show spending when hovering over bar

            # create a label that displays the formatted price or nothing if there is 0 eur spent
            amountLBL = QLabel(format_short_price(value) if value > 0 else "")
            amountLBL.setAlignment(Qt.AlignmentFlag.AlignHCenter)

            column_layout = QVBoxLayout() # stack the empty space, the amount and the bar in one column
            column_layout.setSpacing(2) # keep the amount close to the top of the bar
            column_layout.addStretch(BAR_STEPS - bar_height) # empty space above the bar
            column_layout.addWidget(amountLBL) # spending amount sits directly on top of the bar
            if bar_height > 0:
                column_layout.addWidget(bar, bar_height, Qt.AlignmentFlag.AlignHCenter) # bar takes its share of the height

            self.chart_layout.addLayout(column_layout, 1, column) # add the column to the chart
            self.chart_layout.addWidget(QLabel(labels[column]), 2, column, Qt.AlignmentFlag.AlignHCenter) # add month or year below the bar

    def show_categories(self):
        self.clear_layout(self.category_layout) # clear previous category statistics

        for name, cents, percent in self.summary["categories"]:
            # show category name, total spending and percentage to 1 decimal place
            self.category_layout.addWidget(QLabel(f"{name}: {format_price(cents)} ({percent:.1f}%)"))

            bar = QProgressBar() # create progress bar
            bar.setRange(0, 100) # set the percentage range
            bar.setValue(round(percent)) # round the percentage to an integer
            bar.setTextVisible(False) # hide the percentage drawn on the bar

            self.category_layout.addWidget(bar) # add the bar below category name

        self.category_layout.addStretch() # push everything to the top

    def show_login_alert(self):
        shown, extra = expiry_alerts(self.receipts, self.settings) # find warranties and return periods expiring soon
        if not shown:
            return # skip the popup if there are no alerts

        lines = [] # create an empty list for the formatted alerts

        for days_left, receipt, period_name in shown:
            alert = format_alert(days_left, receipt, period_name) # format the expiry alert
            lines.append(alert) # add the formatted alert to the list

        if extra > 0:
            lines.append(f"…and {extra} more. See the Dashboard tab.") # show how many alerts did not fit

        QMessageBox.warning(self, "Expiring soon", "\n".join(lines)) # show the alerts after login

    def show_alerts(self):
        shown, _uneeded_ = expiry_alerts(self.receipts, self.settings, limit = None) # get expiry alerts and number of remaining alerts
        self.alertsLST.clear() # clear previous alerts

        for days_left, receipt, period_name in shown:
            alert = format_alert(days_left, receipt, period_name) # format the expiry alert
            self.alertsLST.addItem(alert) # add the formatted alert to the list

        self.no_alertsLBL.setVisible(not shown) # show empty message if there are no alerts
        self.alertsLST.setVisible(bool(shown)) # show list only if there are alerts

    def fill_export_list(self):
        self.exportLST.clear() # clear the export list

        for receipt in self.receipts:
            item = QListWidgetItem(f"{receipt.product_name} · {receipt.merchant_name} · {receipt.purchase_date}") # create a row for each receipt
            item.setCheckState(Qt.CheckState.Checked) # give each row a checked checkbox by default
            self.exportLST.addItem(item) # add an item to the export list

        self.update_selection()

    def checked_receipts(self):
        checked = [] # store checked receipts
        for i in range(self.exportLST.count()): # iterate through the export list
            if self.exportLST.item(i).checkState() == Qt.CheckState.Checked: # check if a receipt's checkbox is ticked
                checked.append(self.receipts[i]) # add receipt to checked list

        return checked

    def update_selection(self):
        checked = self.checked_receipts() # count how many receipts are checked
        self.selectionLBL.setText(f"{len(checked)} of {len(self.receipts)} selected") # set the text of the selection label
        self.export_csvBTN.setEnabled(bool(checked)) # enable export to .csv button
        self.export_jsonBTN.setEnabled(bool(checked)) # enable export to .json button

    def select_all(self):
        for i in range(self.exportLST.count()): # iterate through the export list
            self.exportLST.item(i).setCheckState(Qt.CheckState.Checked) # set every checkbox to checked

    def select_none(self):
        for i in range(self.exportLST.count()): # iterate through the export list
            self.exportLST.item(i).setCheckState(Qt.CheckState.Unchecked) # set every checkbox to unchecked

    def export_csv_file(self):
        receipts = self.checked_receipts() # only export receipts that are checked

        # open a save as dialog with title, default filename and file extension
        path, _uneeded_ = QFileDialog.getSaveFileName(self, "Export CSV", "receipts.csv", "CSV files (*.csv)")

        if not path:
            return # user cancelled the export

        try:
            export_csv(receipts, path, self.settings) # attempt to export the csv file to the path
        except OSError as error:
            QMessageBox.warning(self, "Export Error", str(error)) # show error message if export fails
            return # stop the export

        QMessageBox.information(self, "Export complete", f"Exported {len(receipts)} receipts.") # show that the export was completed if successful

    def export_json_file(self):
        receipts = self.checked_receipts() # only export receipts that are checked
    
        # open a save as dialog with title, default filename and file extension
        path, _uneeded_ = QFileDialog.getSaveFileName(self, "Export JSON", "receipts.json", "JSON files (*.json)")
    
        if not path:
            return # user cancelled the export
    
        try:
            export_json(receipts, path, self.settings) # attempt to export the json file to the path
        except OSError as error:
            QMessageBox.warning(self, "Export Error", str(error)) # show error message if export fails
            return # stop the export
    
        QMessageBox.information(self, "Export complete", f"Exported {len(receipts)} receipts.") # show that the export was completed if successful

        