from PyQt6.QtCore import QCoreApplication, QStandardPaths
from pathlib import Path
from database import Database
from login_window import LoginDialog
from main_window import MainWindow
import sys
from PyQt6.QtWidgets import QApplication, QDialog
from PyQt6.QtGui import QIcon
from paths import UI_DIR

def get_db_path():
    QCoreApplication.setOrganizationName("csia")
    QCoreApplication.setApplicationName("receipify")

    datapath = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppDataLocation) # set path for application's data
    return Path(datapath) / "receipify.db" # set path for the database

def main():
    app = QApplication(sys.argv)  # create QApplication
    app.setWindowIcon(QIcon(str(UI_DIR / "receipify.ico")))  # show the logo on every window and in the taskbar

    dbpath = get_db_path()  # get database path
    db = Database(dbpath)  # open the database and create its tables

    images_dir = Path(dbpath).parent / "images"  # get path of images folder

    while True:  # loop between login and main window until cancel or windwo closed without logging out
        login = LoginDialog(db)  # start a new login dialog each time
        if login.exec() != QDialog.DialogCode.Accepted:  # exit if cancelled or rejected
            break

        window = MainWindow(db, login.user, images_dir)  # create main window with db, user, and images path
        window.show()  # show the main window
        window.show_login_alert() # show upcoming expiry dates once after logging in
        app.exec()  # run Qt event loop until MainWindow closes

        if not window.logged_out:  # stop if user closed window normally
            break

    db.close()  # end database connection

if __name__ == "__main__":
    main()