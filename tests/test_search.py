import pytest
from datetime import date
from receipt import Receipt
from search import allowed_edits, edit_distance, search, PURCHASE_DATE_NEWEST, PURCHASE_DATE_OLDEST, PRICE_LOWEST, PRICE_HIGHEST, NAME_A_Z, NAME_Z_A

"""the functions below cover row 7 of the testing plan seen in Table 8."""

@pytest.mark.parametrize("word, expected", [
        ("abc", 0),
        ("abcd", 1),
        ("abcdefg", 1),
        ("abcdefgh", 2),
])
def test_allowed_edits(word, expected):
    assert allowed_edits(word) == expected

@pytest.mark.parametrize("typed, word, expected", [
        ("drill", "drill", 0),
        ("makta", "makita", 1),
        ("blowr", "blower", 1),
        ("mak", "makita", 0),
        ("drell", "drill", 1),
        ("driill", "drill", 1),
        ("cat", "dog", 3),
])
def test_edit_distance(typed, word, expected):
    assert edit_distance(typed, word) == expected

def create_sample_receipt(id, product_name, merchant_name, category_name, price_cents, purchase_date, warranty_days):
    return Receipt(
        id = id,
        user_id = 1,
        product_name = product_name,
        merchant_name = merchant_name,
        category_name = category_name,
        price_cents = price_cents,
        purchase_date = purchase_date,
        warranty_days = warranty_days,
        return_days = 0,
        image_path = None,
        created_at = "2026-11-12 00:46:41",
    )

receipts = [
    create_sample_receipt(1, "Makita Leaf Blower", "senukai.lt", "Tools", 17999, "2026-01-01", 365),
    create_sample_receipt(2, "Stihl Chainsaw", "senukai.lt", "Tools", 44900, "2025-12-01", 365),
    create_sample_receipt(3, "Desk Lamp", "ikea.lt", "Home", 2499, "2025-11-01", 365),
    create_sample_receipt(4, "Laptop", "pigu.lt", "Electronics", 99900, "2025-10-01", 5),
]

settings = {
    "warranty_warning_threshold": 30,
    "return_warning_threshold": 3,
}

@pytest.mark.parametrize("query_text, expected", [
        ("senukai.lt", ["Makita Leaf Blower", "Stihl Chainsaw"]),
        ("179.99", ["Makita Leaf Blower"]),
        ("STIHL", ["Stihl Chainsaw"]),
        ("Makta blowr", ["Makita Leaf Blower"]),
        ("lamp", ["Desk Lamp"]),
        ("electronics", ["Laptop"]),
        ("MXv", []),
        ("", ["Desk Lamp", "Laptop", "Makita Leaf Blower", "Stihl Chainsaw"]),
])
def test_search(query_text, expected):
    found_receipts = search(receipts, query_text, {}, NAME_A_Z, settings, date(2026, 1, 11))
    names = [receipt.product_name for receipt in found_receipts]

    assert names == expected

@pytest.mark.parametrize("sort_order, expected", [
        (PURCHASE_DATE_NEWEST, ["Makita Leaf Blower", "Stihl Chainsaw", "Desk Lamp", "Laptop"]),
        (PURCHASE_DATE_OLDEST, ["Laptop", "Desk Lamp", "Stihl Chainsaw", "Makita Leaf Blower"]),
        (PRICE_LOWEST, ["Desk Lamp", "Makita Leaf Blower", "Stihl Chainsaw", "Laptop"]),
        (PRICE_HIGHEST, ["Laptop", "Stihl Chainsaw", "Makita Leaf Blower", "Desk Lamp"]),
        (NAME_A_Z, ["Desk Lamp", "Laptop", "Makita Leaf Blower", "Stihl Chainsaw"]),
        (NAME_Z_A, ["Stihl Chainsaw", "Makita Leaf Blower", "Laptop", "Desk Lamp"]),
])
def test_search_sorting(sort_order, expected):
    found_receipts = search(receipts, "", {}, sort_order, settings, date(2026, 1, 11))
    names = [receipt.product_name for receipt in found_receipts]

    assert names == expected

@pytest.mark.parametrize("filters, expected", [
        ({"merchant": "ikea.lt"}, ["Desk Lamp"]),
        ({"category": "Tools"}, ["Makita Leaf Blower", "Stihl Chainsaw"]),
        ({"warranty_status": "Expired"}, ["Laptop"]),
        ({"date_from": "2025-11-01", "date_until": "2025-12-01"}, ["Desk Lamp", "Stihl Chainsaw"]),
        ({"merchant": "ikea.lt", "category": "Tools"}, []),
])
def test_search_filters(filters, expected):
    found_receipts = search(receipts, "", filters, NAME_A_Z, settings, date(2026, 1, 11)) # receipts that have been found
    names = [receipt.product_name for receipt in found_receipts]

    assert names == expected