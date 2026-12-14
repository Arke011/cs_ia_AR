from PyQt6.QtWidgets import QDialog
from PyQt6.QtGui import QPixmap
from PyQt6.QtCore import Qt
from PyQt6 import uic
from pathlib import Path

class ImageViewer(QDialog):
    def __init__(self, image_path, parent = None): # initialize dialog with path to the receipt image
        super().__init__(parent) # run the constructor so the window is set up
            
        uic.loadUi(Path(__file__).parent.parent / "ui" / "receipt_image.ui", self) # load the ui

        self.original_image = QPixmap(str(image_path)) # read the receipt image and store it as image object

        self.closeBTN.clicked.connect(self.close) # make closeBTN close the dialog

    def scale_image(self):
        if self.original_image.isNull(): # check if the image could not be loaded
            self.imageLBL.setText("No Image") # show no image if the image could not be loaded
            return

        # scale the image appropriately
        pixmap_scaled = self.original_image.scaled(self.imageLBL.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)

        self.imageLBL.setPixmap(pixmap_scaled) # display the scaled image

    def resizeEvent(self, event):
        super().resizeEvent(event) # run the inherited resize event of the dialog

        self.scale_image() # rescale the image when the window is resized
