import csv
import json
from datetime import date
from cs_ia_AR.Scripts.receipt import DATE_FORMAT, price_text

EXPORT_FIELDS = ("product", "merchant", "category", "price", "purchase_date", "warranty_expiry", "warranty_status", "return_expiry", "return_status") # column names in order

def export_rows(receipts, settings, today = None): # convert receipts to rows for CSV and JSON
    if today == None:
        today = date.today() # use current date if no date given

    rows = [] # create empty list to store rows

    for receipt in receipts: # iterate through receipts
        warranty_expiry = receipt.expiry_date(receipt.purchase_date, receipt.warranty_days) # calculate warranty expiry date
        return_expiry = receipt.expiry_date(receipt.purchase_date, receipt.return_days) # calculate return expiry date

        if warranty_expiry != None: # check if the warranty period exists
            warranty_expiry = warranty_expiry.strftime(DATE_FORMAT) # convert date to text in YYYY-MM-DD format

        if return_expiry != None: # check if the return period exists
            return_expiry = return_expiry.strftime(DATE_FORMAT) # convert date to text in YYYY-MM-DD format

        warranty_status, return_status = receipt.status(today, settings) # check warranty and return status

        # store receipt details in a dictionary
        row = { 
            "product": receipt.product_name,
            "merchant": receipt.merchant_name,
            "category": receipt.category_name,
            "price": price_text(receipt.price_cents), # convert cents to a price without EUR or commas
            "purchase_date": receipt.purchase_date,
            "warranty_expiry": warranty_expiry,
            "warranty_status": warranty_status,
            "return_expiry": return_expiry,
            "return_status": return_status
        }
        rows.append(row) # add one row per receipt

    return rows # return the list of rows

def export_csv(receipts, file_path, settings, today = None):
    rows = export_rows(receipts, settings, today) # get rows to write to the CSV file

    with open(file_path, "w", newline = "", encoding = "utf-8-sig") as file: # avoid empty rows and make Microsoft Excel recognise UTF-8
        writer = csv.DictWriter(file, fieldnames = EXPORT_FIELDS) # set column order
        writer.writeheader() # write column names
        writer.writerows(rows) # write all receipts

def export_json(receipts, file_path, settings, today = None):
    rows = export_rows(receipts, settings, today) # get rows to write to the JSON file

    with open(file_path, "w", encoding = "utf-8") as file: # open the JSON file for writing
        json.dump(rows, file, indent = 2, ensure_ascii = False) # indent by 2 spaces and use ensure_ascii to keep letters like Š and ė readable
