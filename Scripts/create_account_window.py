from pathlib import Path
from PyQt6 import uic
from PyQt6.QtWidgets import QDialog
from cs_ia_AR.Scripts.login import username_check, password_check

class CreateAccountDialog(QDialog):
    def __init__(self, db): # initialize dialog with database connection
        super().__init__() # run the constructor so the window is set up

        uic.loadUi(Path(__file__).parent.parent / "ui" / "create_account.ui", self) # load the ui

        self.db = db # save database reference
        self.errorLBL.setText("") # make sure error label is empty
        self.user = None # initialize initial user login state
        self.create_accountBTN.clicked.connect(self.create_account) # attempt to create account when create_accountBTN is clicked
        self.loginBTN.clicked.connect(self.reject) # close dialog when loginBTN is clicked (status rejected)
        self.cancelBTN.clicked.connect(self.reject) # close dialog when cancelBTN clicked (status rejected)

    def create_account(self):
        username_ = self.usernameTXT.text() # read username
        password = self.passwordTXT.text() # read password
        confirm = self.confirm_passwordTXT.text() # read confirmation password

        try:
            username = username_check(username_, "Username") # validate username
            password_check(password, confirm, "Password") # validate password
            self.db.register(username, password) # create user's account
        except ValueError as error: # catch error when creating account
            self.errorLBL.setText(str(error)) # show error message in errorLBL
            return # let user fix the error

        self.user = self.db.find_user(username) # store new user record
        self.accept() # close dialog