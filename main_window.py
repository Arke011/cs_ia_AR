from pathlib import Path
from PyQt6 import uic
from PyQt6.QtWidgets import QMainWindow


class MainWindow(QMainWindow):
    def __init__(self, db, user, images_dir):  # initialize with database, authenticated user, and image folder path
        super().__init__()  # run the constructor so the window is set up

        uic.loadUi(Path(__file__).parent / "ui" / "main.ui", self)  # load the ui

        self.db = db  # save database reference
        self.user = user  # store user info
        self.images_dir = images_dir  # store directory path for images
        self.logged_out = False  # track if the window closed
        self.logoutBTN.clicked.connect(self._on_logout_clicked)  # connect logout button

    def _on_logout_clicked(self):
        self.logged_out = True  # logout was triggered
        self.close()  # close MainWindow