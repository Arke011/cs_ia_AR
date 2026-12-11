from PyQt6.QtCore import QCoreApplication, QStandardPaths
from pathlib import Path
from database import Database

ORGANIZATION_NAME = "csia"
APPLICATION_NAME = "receipify"
DATABASE_FILENAME = "receipify.db"

def get_db_path():
    QCoreApplication.setOrganizationName(ORGANIZATION_NAME)
    QCoreApplication.setApplicationName(APPLICATION_NAME)

    datapath = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppDataLocation) # set path for application's data
    return Path(datapath) / DATABASE_FILENAME # set path for the database

def main():
    dbpath = get_db_path() # get the database path
    db = Database(dbpath) # open the database and create its tables
    db.close()

if __name__ == "__main__":
    main()
