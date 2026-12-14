from PyQt6.QtWidgets import QDialog, QFileDialog, QMessageBox
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap
from datetime import date
from PyQt6 import uic
from pathlib import Path
from receipt import text_check, price_check, date_check, days_check, price_text
from images import image_check

class ReceiptDialog(QDialog):
    def __init__(self, merchants, categories, settings, images_dir, receipt = None):
        super().__init__() # run the constructor so the window is set up

        self.images_dir = Path(images_dir) # find the path to the image directory
        
        if receipt == None:
            uic.loadUi(Path(__file__).parent.parent / "ui" / "add_receipt.ui", self) # load add receipt ui if there is no receipt
        else:
            uic.loadUi(Path(__file__).parent.parent / "ui" / "edit_receipt.ui", self) # else load edit receipt

        self.merchantTXT.addItems(merchants) # give merchant options in the combo box
        self.categoryTXT.addItems(categories) # give category options in the combo box

        # set up the dialog state
        self.image_source = None 
        self.image_removed = False
        self.values = None

        if receipt == None:
            # set texts to empty so they do not show the merchant, since a receipt is being added, not edited
            self.merchantTXT.setCurrentText("")
            self.categoryTXT.setCurrentText("")

            self.dateTXT.setText(date.today().isoformat()) # fill today's date in date text field automatically

            # set warranty and return texts to use the default settings of the user
            self.warrantyTXT.setText(str(settings["default_warranty_days"]))
            self.returnTXT.setText(str(settings["default_return_days"]))
        else:
            # a receipt is being edited, so fill the fields automatically
            self.productTXT.setText(receipt.product_name)
            self.merchantTXT.setCurrentText(receipt.merchant_name)
            self.categoryTXT.setCurrentText(receipt.category_name)
            self.dateTXT.setText(receipt.purchase_date)
            self.priceTXT.setText(price_text(receipt.price_cents)) # convert price to text using helper method
            self.warrantyTXT.setText(str(receipt.warranty_days)) # convert int to string
            self.returnTXT.setText(str(receipt.return_days)) # convert int to string

            full_path = self.images_dir / receipt.image_path if receipt.image_path else None # set path for the receipt image if there is an image attached
            self.show_image(full_path) # show the receipt image or that there is no image

        self.choose_fileBTN.clicked.connect(self.choose_image) # make the choose file button open file explorer
        self.remove_imageBTN.clicked.connect(self.remove_image) # make the remove image button remove the selected image
        self.saveBTN.clicked.connect(self.save) # make the save button save the receipt
        self.cancelBTN.clicked.connect(self.reject) # make the cancel button close the dialog

    def show_image(self, path):
        if path is None or not Path(path).is_file(): # if no image was selected or the file is missing
            self.imageLBL.clear() # clear the image label so it is empty
            self.imageLBL.setText("No Image") # make the label show that there is no image
            self.image_nameLBL.setText("") # empty image name label
            self.image_pathLBL.setText("") # empty image path label
        else: # if image was selected
            path_to_image = Path(path) # find the path to the image

            pixmap = QPixmap(str(path)) # read image and store it as an image object

            # scale the image to fit in the image label
            pixmap_scaled = pixmap.scaled(self.imageLBL.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)

            self.imageLBL.setPixmap(pixmap_scaled) # make the image label display the scaled image

            self.image_nameLBL.setText(path_to_image.name) # display image name from its path
            self.image_pathLBL.setText(str(path_to_image)) # display the path to the image file

    def choose_image(self):
        path_to_file, _uneeded = QFileDialog.getOpenFileName(self, "Choose receipt image", "", "Images (*.png *.jpg *.jpeg)") # open file explorer

        if not path_to_file: # if there is no path, stop
            return

        try:
            image_check(path_to_file) # check if the selected image is valid
        except ValueError as error:
            QMessageBox.warning(self, "Invalid Image", str(error)) # if an unsupported file is selected, show an error
            return

        self.image_source = path_to_file # set image source to the found path
        self.image_removed = False # set boolean flag to false
        self.show_image(path_to_file) # show the image from the found path
        
    def remove_image(self):
        self.image_source = None # set image source to none and prepare for removing
        self.image_removed = True # boolean flag to show that image has been removed
        self.show_image(None) # show that there is no image and clear the image name and path

    def save(self):
        # validate if every field has valid values or text
        try:
            product = text_check(self.productTXT.text(), "Product name")
            merchant = text_check(self.merchantTXT.currentText(), "Merchant")
            category = text_check(self.categoryTXT.currentText(), "Category")
            price_cents = price_check(self.priceTXT.text(), "Price")
            purchase_date = date_check(self.dateTXT.text(), "Purchase date")
            warranty_days = days_check(self.warrantyTXT.text(), "Warranty days")
            return_days = days_check(self.returnTXT.text(), "Return days")
        except ValueError as error: # if the values are not valid
            QMessageBox.warning(self, "Invalid receipt", str(error)) # display error that the receipt is invalid
            return

        # store the receipt values when saving, so they can be used later
        self.values = {
            "product_name": product,
            "merchant_name": merchant,
            "category_name": category,
            "price_cents": price_cents,
            "purchase_date": purchase_date,
            "warranty_days": warranty_days,
            "return_days": return_days,
        }

        self.accept() # close the dialog