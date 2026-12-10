from PyQt6.QtCore import QCoreApplication, QStandardPaths
from pathlib import Path
from database import Database

def get_db_path():
    QCoreApplication.setOrganizationName("csia")
    QCoreApplication.setApplicationName("receipify")

    datapath = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppDataLocation) # set path for application's data
    return Path(datapath) / "receipify.db" # set path for the database

def main():
    dbpath = get_db_path() # get the database path
    db = Database(dbpath) # open the database and create its tables
    db.close()

if __name__ == "__main__":
    main()
