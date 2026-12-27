import pytest
from datetime import date
from dashboard import format_alert, summarize
from receipt import Receipt

"""the functions below address row x of the testing plan seen in Table 8."""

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
]

@pytest.mark.parametrize("days_left, receipt, period_name, expected", [
    (0, receipts[0], "Warranty", "Makita Leaf Blower: Warranty ends today"),
    (1, receipts[1], "Return", "Stihl Chainsaw: Return ends in 1 day"),
    (5, receipts[2], "Warranty", "Desk Lamp: Warranty ends in 5 days"),
])
def test_alert_formatting(days_left, receipt, period_name, expected):
    assert format_alert(days_left, receipt, period_name) == expected

receipts = [
    create_sample_receipt(1, "Hammer", "senukai.lt", "Tools", 5000, "2023-12-31", 365),
    create_sample_receipt(2, "Paintbrush", "senukai.lt", "Tools", 2500, "2025-01-01", 180),
    create_sample_receipt(3, "Eye Protection Glasses", "ermitazas.lt", "Home", 2500, "2025-01-31", 90),
]

def test_total_spending():
    settings = {
            "warranty_warning_threshold": 30,
            "return_warning_threshold": 3,
        }

    assert summarize(receipts, settings, date(2025, 6, 1))["total"] == 10000

def test_active_warranties():
    settings = {
            "warranty_warning_threshold": 30,
            "return_warning_threshold": 3,
        }

    assert summarize(receipts, settings, date(2025, 6, 1))["active_warranties"] == 1

def test_expired_warranties():
    settings = {
            "warranty_warning_threshold": 30,
            "return_warning_threshold": 3,
        }

    assert summarize(receipts, settings, date(2025, 6, 1))["expired_warranties"] == 2

def test_categories():
    settings = {
            "warranty_warning_threshold": 30,
            "return_warning_threshold": 3,
        }
    
    assert summarize(receipts, settings, date(2026, 3, 20))["categories"] == [("Tools", 7500, 75), ("Home", 2500, 25)]

def test_years():
    settings = {
            "warranty_warning_threshold": 30,
            "return_warning_threshold": 3,
        }

    assert summarize(receipts, settings, date(2026, 3, 20))["years"] == {2023: 5000, 2024: 0, 2025: 5000}

def test_months():
    settings = {
            "warranty_warning_threshold": 30,
            "return_warning_threshold": 3,
        }

    assert summarize(receipts, settings, date(2026, 3, 20))["months"] == {2023: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 5000],
                                                                          2024: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
                                                                          2025: [5000, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]}