from PyQt6.QtCore import QCoreApplication, QStandardPaths
from database import Database

def get_db_path():
    QCoreApplication.setOrganizationName("csia")
    QCoreApplication.setApplicationName("receipify")

    datapath = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppDataLocation) # set path for application's data
    return datapath / "receipify.db" # set path for the database

def main():
    dbpath = get_db_path() # get the database path

if __name__ == "__main__":
    main()
