import sqlite3
from pathlib import Path
import hmac
from hashlib import pbkdf2_hmac
from secrets import token_bytes

DBSCHEMA_ = """
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT COLLATE NOCASE UNIQUE NOT NULL,
    password_hash TEXT NOT NULL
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

default_settings = {
    "default_warranty_days": 730,
    "default_return_days": 7,
    "warranty_warning_threshold": 30,
    "return_warning_threshold": 3,
}

algo_ = "pbkdf2_sha256"
def hash_password(password, iterations = 600000): # salted hash to make each password create a different hash
    salt = token_bytes(16)
    key = pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations) # high iteration count to make brute-force guessing slow

    salt_hex = salt.hex() # turn salt bytes into readable text
    key_hex = key.hex() # turn key bytes into readable text
    return f"{algo_}${iterations}${salt_hex}${key_hex}"

def verify_password(password, stored):
    try:
        algorithm, iterations_text, entered_key, stored_key = stored.split("$") # splits the return of hash_password into 4 fields
        if algorithm != algo_:
            return False

        iterations = int(iterations_text) # convert string field into integer
        salt = bytes.fromhex(entered_key) # convert string field into bytes
        expected_key = bytes.fromhex(stored_key) # convert string field into bytes
    except (AttributeError, ValueError):
        return False # reject missing or non-string values, also reject corrupted hash

    try:
        key_real = pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations) # compute the real key
    except (AttributeError, ValueError, OverflowError):
        return False # reject invalid passwords and out of range parameters

    return hmac.compare_digest(key_real, expected_key) # compare keys in constant time to avoid timing leaks

class Database:
    def __init__(self, path):
        Path(path).parent.mkdir(parents= True, exist_ok = True)
        self.conn = sqlite3.connect(path) # connect to database
        self.conn.row_factory = sqlite3.Row # let rows be read by column name
        self.conn.execute("PRAGMA foreign_keys = ON") # enables foreign key constraints
        self.conn.executescript(DBSCHEMA_) # create database based on defined structure

    def close(self):
        self.conn.close() # close database connection

    def register(self, username, password):
        if self.find_user(username) != None: # check for username duplicates
            raise ValueError("Username unavailable")
        with self.conn: # group INSERT with SQLite transaction
            # insert username and salted hash + protect from sql injection (the line below)
            cursor = self.conn.execute("INSERT INTO users (username, password_hash) VALUES (?, ?)", 
                                       (username, hash_password(password))) 
        return cursor.lastrowid # return primary key for the new row

    def find_user(self, username):
        return self.conn.execute(
            "SELECT user_id, username, password_hash FROM users WHERE username = ?",
            (username,),
        ).fetchone() # look up user's login record

    def get_settings(self, user_id): # load user preferences
        row = self.conn.execute(""" 

        SELECT default_warranty_days, 
               default_return_days, 
               warranty_warning_threshold, 
               return_warning_threshold
        FROM settings where user_id = ?
        """, (user_id,),

        ).fetchone() # look up user settings for user_id

        if row == None:
            return dict(default_settings) # return default settings if no row exists
        else:
            return dict(row) # return the settings

    def log_in(self, username, password):
        user = self.find_user(username) # check whether the user exists for the entered username

        if user != None and verify_password(password, user["password_hash"]): # check if user exists, only call verify password if exists
            return user # return the row of the user rercord if login is successful
        return None # return nothing if the username does not exist or wrong password
