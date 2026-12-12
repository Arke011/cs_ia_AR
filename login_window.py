from PyQt6.QtWidgets import QDialog
from PyQt6 import uic
from pathlib import Path

class LoginDialog(QDialog):
    def __init__(self, db): # initialize dialog with database connection
        super().__init__() # run the constructor so the window is set up
        self.db = db

        uic.loadUi(Path(__file__).parent / "ui" / "login.ui", self) # load the ui

        self.db = db # save database reference
        self.user = None # initialize initial user login state
        self.loginBTN.clicked.connect(self.accept) # close dialog when loginBTN clicked (status accepted)
        self.cancelBTN.clicked.connect(self.reject) # close dialog when cancelBTN clicked (status rejected)