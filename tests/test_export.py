import csv
import json
from export import export_rows, export_csv, export_json
from datetime import date
from receipt import Receipt

"""The functions below address row 10 of the testing plan in Table 8."""

settings = {
    "warranty_warning_threshold": 30,
    "return_warning_threshold": 3,
}

def create_sample_receipt(id, product_name, merchant_name, category_name, price_cents, purchase_date, warranty_days, return_days):
    return Receipt(
        id = id,
        user_id = 1,
        product_name = product_name,
        merchant_name = merchant_name,
        category_name = category_name,
        price_cents = price_cents,
        purchase_date = purchase_date,
        warranty_days = warranty_days,
        return_days = return_days,
        image_path = None,
        created_at = "2026-11-12 00:46:41",
    )

receipts_to_export = [
    create_sample_receipt(1, "Makita Leaf Blower", "senukai.lt", "Tools", 17999, "2026-01-01", 365, 0),
    create_sample_receipt(2, "@#$ kirvis", "žaliagiria.lt", "Tools", 44900, "2025-12-01", 365, 17),
]

def test_export_rows():
    rows = export_rows(receipts_to_export, settings, date(2026, 11, 12))

    assert len(rows) == 2

    assert rows[0]["product"] == "Makita Leaf Blower"
    assert rows[0]["merchant"] == "senukai.lt"
    assert rows[0]["category"] == "Tools"
    assert rows[0]["price"] == "179.99"
    assert rows[0]["purchase_date"] == "2026-01-01"
    assert rows[0]["warranty_expiry"] == "2027-01-01"
    assert rows[0]["warranty_status"] == "Active"
    assert rows[0]["return_expiry"] == None
    assert rows[0]["return_status"] == "No period"

    assert rows[1]["product"] == "@#$ kirvis"
    assert rows[1]["merchant"] == "žaliagiria.lt"
    assert rows[1]["category"] == "Tools"
    assert rows[1]["price"] == "449.00"
    assert rows[1]["purchase_date"] == "2025-12-01"
    assert rows[1]["warranty_expiry"] == "2026-12-01"
    assert rows[1]["warranty_status"] == "Expiring soon"
    assert rows[1]["return_expiry"] == "2025-12-18"
    assert rows[1]["return_status"] == "Expired"

def test_export_json(tmp_path):
    exported_json_file = tmp_path / "receipts.json"
    export_json(receipts_to_export, exported_json_file, settings, date(2026, 11, 12))

    assert exported_json_file.exists()

    read_json_file = exported_json_file.read_text(encoding = "utf-8")

    assert "žaliagiria.lt" in read_json_file # check if letter formatting works

    exported_rows = json.loads(read_json_file)

    expected_exported_rows = export_rows(receipts_to_export, settings, date(2026, 11, 12))

    assert expected_exported_rows == exported_rows

def test_export_csv(tmp_path):
    exported_csv_file = tmp_path / "receipts.csv"
    export_csv(receipts_to_export, exported_csv_file, settings, date(2026, 11, 12))
    
    assert exported_csv_file.exists()

    with open(exported_csv_file, newline = "", encoding = "utf-8-sig") as file:
        reader = csv.DictReader(file)
        exported_rows = list(reader)

    expected_exported_rows = export_rows(receipts_to_export, settings, date(2026, 11, 12))
    expected_exported_rows[0]["return_expiry"] = ""

    assert exported_rows == expected_exported_rows
    assert reader.fieldnames == [
        "product",
        "merchant",
        "category",
        "price",
        "purchase_date",
        "warranty_expiry",
        "warranty_status",
        "return_expiry",
        "return_status",
    ]