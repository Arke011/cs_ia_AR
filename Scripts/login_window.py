from PyQt6.QtWidgets import QDialog
from PyQt6 import uic
from pathlib import Path
from cs_ia_AR.Scripts.create_account_window import CreateAccountDialog

class LoginDialog(QDialog):
    def __init__(self, db): # initialize dialog with database connection
        super().__init__() # run the constructor so the window is set up

        uic.loadUi(Path(__file__).parent.parent / "ui" / "login.ui", self) # load the ui

        self.db = db # save database reference
        self.errorLBL.setText("") # make sure error label is empty
        self.user = None # initialize initial user login state
        self.loginBTN.clicked.connect(self.log_in) # attempt to log in when loginBTN is clicked
        self.create_accountBTN.clicked.connect(self.open_create_account)
        self.cancelBTN.clicked.connect(self.reject) # close dialog when cancelBTN clicked (status rejected)

    def log_in(self):
        username = self.usernameTXT.text().strip() # extract user's username from the text field
        # extract user's password from the text field, do not strip since spaces can be used in a password
        password = self.passwordTXT.text()

        if not username or not password: # catch error when login is pressed with empty text fields
            self.errorLBL.setText("Enter your username and password")
            return

        user = self.db.log_in(username, password) # attempt to log in in the back end

        if user == None: # catch error if the user for the login credentials does not exist in db
            self.errorLBL.setText("Incorrect username or password")
            self.passwordTXT.clear() # clear the password text field
            return

        self.user = user # save user record
        self.accept() # close the dialog

    def open_create_account(self):
        dialog = CreateAccountDialog(self.db)  # instantiate sign up dialog with shared db
        if dialog.exec() == QDialog.DialogCode.Accepted:  # check if new account was created
            self.user = dialog.user  # copy created user record onto LoginDialog
            self.accept()  # close dialog