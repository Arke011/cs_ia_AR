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
            uic.loadUi(Path(__file__).parent / "ui" / "add_receipt.ui", self) # load add receipt ui if there is no receipt
        else:
            uic.loadUi(Path(__file__).parent / "ui" / "edit_receipt.ui", self) # else load edit receipt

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

            if receipt.image_path and (self.images_dir / receipt.image_path).exists(): # check if the image path is set and the file exists
                self.show_image(self.images_dir / receipt.image_path)

        self.choose_fileBTN.clicked.connect(self.choose_image) # make the choose file button open file explorer
        self.remove_imageBTN.clicked.connect(self.remove_image) # make the remove image button remove the selected image
        self.saveBTN.clicked.connect(self.save) # make the save button save the receipt
        self.cancelBTN.clicked.connect(self.reject) # make the cancel button close the dialog

    def show_image(self, path):
        if path == None: # if no image was selected
            self.imageLBL.clear() # clear the image label so it is empty
            self.imageLBL.setText("No Image") # make the label display no image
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