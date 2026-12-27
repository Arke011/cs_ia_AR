import pytest
from datetime import date
from dashboard import format_alert, summarize, expiry_alerts
from receipt import Receipt

"""The functions below address row 12 and the login alerts in row 6 of the testing plan in Table 8."""

settings = {
    "warranty_warning_threshold": 30,
    "return_warning_threshold": 3,
}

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

format_receipts = [
    create_sample_receipt(1, "Makita Leaf Blower", "senukai.lt", "Tools", 17999, "2026-01-01", 365),
    create_sample_receipt(2, "Stihl Chainsaw", "senukai.lt", "Tools", 44900, "2025-12-01", 365),
    create_sample_receipt(3, "Desk Lamp", "ikea.lt", "Home", 2499, "2025-11-01", 365),
]

@pytest.mark.parametrize("days_left, receipt, period_name, expected", [
    (0, format_receipts[0], "Warranty", "Makita Leaf Blower: Warranty ends today"),
    (1, format_receipts[1], "Return", "Stihl Chainsaw: Return ends in 1 day"),
    (5, format_receipts[2], "Warranty", "Desk Lamp: Warranty ends in 5 days"),
])
def test_alert_formatting(days_left, receipt, period_name, expected):
    assert format_alert(days_left, receipt, period_name) == expected

summary_receipts = [
    create_sample_receipt(1, "Hammer", "senukai.lt", "Tools", 5000, "2023-12-31", 365),
    create_sample_receipt(2, "Paintbrush", "senukai.lt", "Tools", 2500, "2025-01-01", 180),
    create_sample_receipt(3, "Eye Protection Glasses", "ermitazas.lt", "Home", 2500, "2025-01-31", 90),
    create_sample_receipt(4, "Mechanical Pencil", "ermitazas.lt", "Home", 2500, "2025-02-22", 0)
]

def test_total_spending():
    assert summarize(summary_receipts, settings, date(2025, 6, 1))["total"] == 12500

def test_active_warranties():
    assert summarize(summary_receipts, settings, date(2025, 6, 1))["active_warranties"] == 1

def test_expired_warranties():
    assert summarize(summary_receipts, settings, date(2025, 6, 1))["expired_warranties"] == 2

def test_categories():
    assert summarize(summary_receipts, settings, date(2026, 3, 20))["categories"] == [("Tools", 7500, 60.0), ("Home", 5000, 40.0)]

def test_empty_summary():
    summary = summarize([], settings, date(2026, 3, 20))
    assert summary["total"] == 0
    assert summary["categories"] == []

def test_no_warranty():
    summary = summarize([summary_receipts[3]], settings, date(2025, 6, 1))
    assert summary["active_warranties"] == 0
    assert summary["expired_warranties"] == 0

def test_years():
    assert summarize(summary_receipts, settings, date(2026, 3, 20))["years"] == {2023: 5000, 2024: 0, 2025: 7500}

def test_months():
    assert summarize(summary_receipts, settings, date(2026, 3, 20))["months"] == {2023: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 5000],
                                                                          2024: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
                                                                          2025: [5000, 2500, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]}

def create_alert_receipt(number, warranty_days):
    return create_sample_receipt(
        number, f"Receipt {number}", "Store", "Tools", 1000, "2026-01-01", warranty_days
    )

"""days shows the desired number of days remaining, so we must add 10 to produce that 
number of days remaining, as 10 days have already passed from the purchase date"""

alert_receipts = [
    create_alert_receipt(number, days + 10)
    for number, days in enumerate(range(12, 0, -1), 1)  # create 12 receipts in reverse order from 12 to 1 but name them in ascending order from 1 to 12
]

@pytest.mark.parametrize("warranty_days, expected_count", [
        (40, 1),
        (41, 0),
])
def test_expiry_alert_limit(warranty_days, expected_count):
    shown, extra = expiry_alerts(
        [create_alert_receipt(1, warranty_days)], settings, date(2026, 1, 11)
    )
    assert len(shown) == expected_count

def test_expiry_alerts_are_cut_off():
    shown, extra = expiry_alerts(alert_receipts, settings, date(2026, 1, 11))
    assert len(shown) == 8
    assert extra == 4

def test_expiry_alerts_without_limit():
    shown, extra = expiry_alerts(alert_receipts, settings, date(2026, 1, 11), None)
    assert len(shown) == 12
    assert extra == 0

def test_soonest_expiry_alert_comes_first():
    shown, extra = expiry_alerts(alert_receipts, settings, date(2026, 1, 11))
    assert shown[0][0] == 1
