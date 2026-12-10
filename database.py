import sqlite3
from pathlib import Path
from PyQt6.QtCore import QCoreApplication, QStandardPaths
import hmac
from hashlib import pbkdf2_hmac
from secrets import token_bytes

datapath_ = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppDataLocation))
dbpath_ = datapath_ / "receipify.db"

DBSCHEMA_ = """
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL
    UNIQUE(username COLLATE NOCASE)
);

CREATE TABLE IF NOT EXISTS receipts (
    receipt_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    merchant_id INTEGER NOT NULL,
    category_id INTEGER NOT NULL,
    product_name TEXT NOT NULL,
    price_cents INTEGER NOT NULL DEFAULT 0,
    purchase_date TEXT NOT NULL,
    warranty_days INTEGER NOT NULL DEFAULT 0,
    return_days INTEGER NOT NULL DEFAULT 0,
    image_path TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id),
    FOREIGN KEY (merchant_id) REFERENCES merchants(merchant_id),
    FOREIGN KEY (category_id) REFERENCES categories(category_id)
);

CREATE TABLE IF NOT EXISTS merchants (
    merchant_id INTEGER PRIMARY KEY AUTOINCREMENT,
    merchant_name TEXT UNIQUE NOT NULL
);

CREATE TABLE IF NOT EXISTS categories (
    category_id INTEGER PRIMARY KEY AUTOINCREMENT,
    category_name TEXT UNIQUE NOT NULL
);

CREATE TABLE IF NOT EXISTS settings (
    user_id INTEGER PRIMARY KEY,
    default_warranty_days INTEGER NOT NULL,
    default_return_days INTEGER NOT NULL,
    warranty_warning_threshold INTEGER NOT NULL,
    return_warning_threshold INTEGER NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);
"""

algo_ = "pbkdf2_sha256"
def hash_password(password): # salted hash to make each password create a different hash
    salt = token_bytes(16)
    key = pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 600000) # high iteration count to make brute-force guessing slow

    salt_hex = salt.hex() # turn salt bytes into readable text
    key_hex = key.hex() # turn key bytes into readable text
    return f"{algo_}${600000}${salt_hex}${key_hex}"

class Database:
    def __init__(self, path=dbpath_):
        Path(path).parent.mkdir(parents= True, exist_ok = True)
        self.conn = sqlite3.connect(path) # connect to database
        self.conn.row_factory = sqlite3.Row # let rows be read by column name
        self.conn.execute("PRAGMA foreign_keys = ON") # enables foreign key constraints
        self.conn.executescript(DBSCHEMA_) # create database based on defined structure

    def close(self):
        self.conn.close() # close database connection