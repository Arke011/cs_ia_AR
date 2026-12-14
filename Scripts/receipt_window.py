from PyQt6.QtWidgets import QDialog, QFileDialog, QMessageBox
from PyQt6.QtCore import Qt, QEvent
from PyQt6.QtGui import QPixmap
from datetime import date
from PyQt6 import uic
from pathlib import Path
from paths import UI_DIR
from receipt import text_check, price_check, date_check, days_check, price_text
from images import image_check, convert_heic
from image_viewer import ImageViewer
from tempfile import TemporaryDirectory

class ReceiptDialog(QDialog):
    def __init__(self, merchants, categories, settings, images_dir, receipt = None):
        super().__init__() # run the constructor so the window is set up

        self.images_dir = Path(images_dir) # find the path to the image directory
        
        if receipt == None:
            uic.loadUi(UI_DIR / "add_receipt.ui", self) # load add receipt ui if there is no receipt
        else:
            uic.loadUi(UI_DIR / "edit_receipt.ui", self) # else load edit receipt

        self.merchantTXT.addItems(merchants) # give merchant options in the combo box
        self.categoryTXT.addItems(categories) # give category options in the combo box

        # set up the dialog state
        self.image_source = None 
        self.image_removed = False
        self.values = None

        self.current_image_path = None # store the path to the image currently being displayed

        self.temp_dir = TemporaryDirectory() # create a temporary directory for HEIC images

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

        self.imageLBL.installEventFilter(self) # monitor events received by the image label
        self.image_nameLBL.installEventFilter(self) # check when the image name label changes size
        self.image_pathLBL.installEventFilter(self) # check when the image path label changes size

    def shorten_text(self, label, text):
        width = label.width() # find the width of the label
        visible = label.fontMetrics().elidedText(text, Qt.TextElideMode.ElideRight, width) # shorten the text if it does not fit
        label.setText(visible) # display the shortened text
        label.setToolTip(text) # show the full text when hovering over the label

    def update_image_labels(self):
        path = self.current_image_path

        if path == None: # check if there is no image
            self.shorten_text(self.image_nameLBL, "")
            self.shorten_text(self.image_pathLBL, "")
        else:
            self.shorten_text(self.image_nameLBL, path.name) # display the image name
            self.shorten_text(self.image_pathLBL, str(path)) # display the image path

    def show_image(self, path):
        if path is None or not Path(path).is_file(): # if no image was selected or the file is missing
            self.imageLBL.clear() # clear the image label so it is empty
            self.imageLBL.setText("No Image") # make the label show that there is no image
            self.current_image_path = None # clear the stored path if there is no image
            self.imageLBL.unsetCursor() # restore the default cursor
        else: # if image was selected
            path_to_image = Path(path) # find the path to the image

            pixmap = QPixmap(str(path)) # read image and store it as an image object

            if pixmap.isNull(): # check if the image could not be loaded
                self.show_image(None) # clear the image label and stored image path
                return # stop processing image

            # scale the image to fit in the image label
            pixmap_scaled = pixmap.scaled(self.imageLBL.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)

            self.imageLBL.setPixmap(pixmap_scaled) # make the image label display the scaled image

            self.current_image_path = path_to_image # store the path to the currently displayed image
            self.imageLBL.setCursor(Qt.CursorShape.PointingHandCursor) # change the cursor to indicate that the image is clickable

        self.update_image_labels() # update both labels when the image changes or is removed

    def eventFilter(self, watched, event):
        if watched in (self.image_nameLBL, self.image_pathLBL) and event.type() == QEvent.Type.Resize:
            self.update_image_labels() # fit the text to the new label widths

        if watched is self.imageLBL:

            if event.type() == QEvent.Type.MouseButtonPress:

                if (event.button() == Qt.MouseButton.LeftButton) and (self.current_image_path is not None):
                    viewer = ImageViewer(self.current_image_path, self) # create the image viewer with the currently displayed image
                    viewer.exec() # open the image viewer

                    return True # show that the mouse press worked

        return super().eventFilter(watched, event) # let other events also work

    def choose_image(self):
        path_to_file, _uneeded = QFileDialog.getOpenFileName(self, "Choose receipt image", "", "Images (*.heic *.png *.jpg *.jpeg *.bmp *.gif *.webp *.tif *.tiff *.ico *.cur *.tga *.wbmp *.pbm *.pgm *.ppm *.xbm *.xpm *.svg *.svgz)") # open file explorer

        if not path_to_file: # if there is no path, stop
            return

        try:
            path = image_check(path_to_file) # check if the selected image is valid and store its path
        except ValueError as error:
            QMessageBox.warning(self, "Invalid Image", str(error)) # if an unsupported file is selected, show an error
            return

        if path.suffix.lower() == ".heic": # check if the image is in HEIC format
            try:
                path = convert_heic(path, self.temp_dir.name) # convert the image to JPEG and store in path
            except (ValueError, OSError) as error:
                QMessageBox.warning(self, "Invalid Image", str(error)) # if HEIC image cannot be converted, show errror
                return

        self.image_source = path # set image source to the found path
        self.image_removed = False # set boolean flag to false
        self.show_image(path) # show the image from the found path
        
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
