import sqlite3
from pathlib import Path
import hmac
from hashlib import pbkdf2_hmac
from secrets import token_bytes

from receipt import Receipt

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

receipts_query = """
SELECT
    receipts.receipt_id AS id,
    receipts.user_id,
    receipts.product_name AS product,
    merchants.merchant_name AS merchant,
    categories.category_name AS category,
    receipts.price_cents,
    receipts.purchase_date,
    receipts.warranty_days,
    receipts.return_days,
    receipts.image_path,
    receipts.created_at
FROM receipts
INNER JOIN merchants
    ON merchants.merchant_id = receipts.merchant_id
INNER JOIN categories
    ON categories.category_id = receipts.category_id
WHERE receipts.user_id = ?
ORDER BY
    receipts.purchase_date DESC,
    receipts.receipt_id DESC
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

#User logic:

    def has_users(self): # check if any users exist
        row = self.conn.execute("SELECT 1 FROM users LIMIT 1").fetchone() # look up one user
        return row != None

    def log_in(self, username, password):
            user = self.find_user(username) # check whether the user exists for the entered username

            if user != None and verify_password(password, user["password_hash"]): # check if user exists, only call verify password if exists
                return user # return the row of the user rercord if login is successful
            return None # return nothing if the username does not exist or wrong password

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

#Settings logic:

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

    def save_settings(self, user_id, settings):
        with self.conn: # runs the query
            self.conn.execute(
                """INSERT OR REPLACE INTO SETTINGS (user_id, 
                default_warranty_days, 
                default_return_days, 
                warranty_warning_threshold, 
                return_warning_threshold)
                VALUES (:user_id, 
                :default_warranty_days, 
                :default_return_days, 
                :warranty_warning_threshold, 
                :return_warning_threshold)
            """,
            {"user_id": user_id, **settings},
            ) # save/overwrite user preferences (settings)

#Receipt logic:

    def receipts(self, user_id):
        cursor = self.conn.execute(receipts_query, (user_id,)) # runs the receipts query
        receipts: list[Receipt] = [] # creates empty list to store Receipt objects
        for row in cursor: # loops over each row
            """unpacks column names/values and assigns them as values in Receipt properties, 
            appends the Receipt instance to list of Receipt objects (the line below)"""
            receipts.append(Receipt(**row))
        return receipts # return the list of Receipts

    def add_receipt(self, user_id, product, merchant, category, 
                    price_cents, purchase_date, warranty_days = 0, return_days = 0, 
                    image_path = None):
        with self.conn: # save changes if success, undo if error
            merchant_id, category_id = self.name_ids(merchant, category) # get merchant and category ids from their names
            cursor = self.conn.execute(
                """INSERT INTO receipts (
                user_id, 
                merchant_id, 
                category_id, 
                product_name, 
                price_cents,
                purchase_date, 
                warranty_days, 
                return_days, 
                image_path)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (user_id, merchant_id, category_id, product, price_cents,
                 purchase_date, warranty_days, return_days, image_path),
            ) # insert receipt details and protect from SQL injection
        return cursor.lastrowid # return primary key for the new receipt

    def update_receipt(self, user_id, receipt_id, product, merchant, category,
                       price_cents, purchase_date, warranty_days, return_days, image_path):
        with self.conn: # save changes if success, undo if error
            row = self.conn.execute(
                "SELECT receipt_id FROM receipts WHERE receipt_id = ? AND user_id = ?",
                (receipt_id, user_id),
            ).fetchone() # check if the receipt belongs to the user
            if row == None:
                return # skip the update if the receipt does not belong to the user

            merchant_id, category_id = self.name_ids(merchant, category) # get merchant and category ids from their names
            self.conn.execute(
                """UPDATE receipts SET
                merchant_id = ?,
                category_id = ?,
                product_name = ?,
                price_cents = ?,
                purchase_date = ?,
                warranty_days = ?,
                return_days = ?,
                image_path = ?
                WHERE receipt_id = ? AND user_id = ?""",
                (merchant_id, category_id, product, price_cents, purchase_date,
                 warranty_days, return_days, image_path, receipt_id, user_id),
            ) # save the new receipt details

    def delete_receipt(self, user_id, receipt_id):
        with self.conn: # save changes if success, undo if error
            self.conn.execute(
                "DELETE FROM receipts WHERE receipt_id = ? AND user_id = ?",
                (receipt_id, user_id),
            ) # only delete the receipt if it belongs to the user

    def name_ids(self, merchant, category):
        self.conn.execute(
            "INSERT OR IGNORE INTO merchants (merchant_name) VALUES (?)",
            (merchant,),
        ) # add the merchant if it does not exist
        self.conn.execute(
            "INSERT OR IGNORE INTO categories (category_name) VALUES (?)",
            (category,),
        ) # add the category if it does not exist

        merchant_id = self.conn.execute(
            "SELECT merchant_id FROM merchants WHERE merchant_name = ?",
            (merchant,),
        ).fetchone()[0] # get the id for the merchant name
        category_id = self.conn.execute(
            "SELECT category_id FROM categories WHERE category_name = ?",
            (category,),
        ).fetchone()[0] # get the id for the category name
        return merchant_id, category_id # return both ids
