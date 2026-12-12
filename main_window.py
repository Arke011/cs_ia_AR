from pathlib import Path
from PyQt6 import uic
from PyQt6.QtWidgets import QMainWindow
from search import SORT_OPTIONS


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
        self.receiptsLST.setSpacing(6)  # fix QtDesigner ignoring spacing bug
        self.load_receipts()  # load user's receipts into self.receipts

    def _on_logout_clicked(self):
        self.logged_out = True  # logout was triggered
        self.close()  # close MainWindow

    def load_receipts(self):
        self.receipts = self.db.receipts(self.user_id)  # store user's receipts