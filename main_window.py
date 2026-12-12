from pathlib import Path
from PyQt6 import uic
from PyQt6.QtWidgets import QMainWindow, QMessageBox
from search import SORT_OPTIONS
from search import days_check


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
        self.load_receipts()  # load user's receipts into self.receipts

        self.save_settingsBTN.clicked.connect(self.save_settings) # save settings when save_settingsBTN is clicked
        self.show_settings() # place setting values in settings text fields

    def _on_logout_clicked(self):
        self.logged_out = True  # logout was triggered
        self.close()  # close MainWindow

    def load_receipts(self):
        self.receipts = self.db.receipts(self.user_id)  # store user's receipts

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
        # something will need refreshing I lwk forgot I'm tired bro 💔🫩🫩