import pytest
from datetime import date
from receipt import Receipt, price_check, days_check, date_check, text_check, format_status

"""the functions below cover row 3 and 5 of the testing plan seen in Table 8. as well as status testing in row 6 of Table 8."""

@pytest.mark.parametrize("value, expected", [
        ("9.99", 999),
        ("24,995", 2500),
])
def test_valid_price(value, expected):
    assert price_check(value, "Price") == expected

@pytest.mark.parametrize("value, expected", [
        ("0.01", 1),
        ("1000000", 100000000),
])
def test_extreme_price(value, expected):
    assert price_check(value, "Price") == expected

@pytest.mark.parametrize("value, error", [
        ("Abc", "must be a valid number"),
        ("1000000.01", "must be at most"),
        ("0", "must be a positive number"),
])
def test_invalid_price(value, error):
    with pytest.raises(ValueError, match = error):
        price_check(value, "Price")

@pytest.mark.parametrize("value, expected", [
        ("365", 365),
        ("0", 0),
        ("36500", 36500),
])
def test_days_check(value, expected):
    assert days_check(value, "Warranty days") == expected

@pytest.mark.parametrize("value, error", [
        ("10.5", "must be a whole number"),
        ("36501", "must be between 0 and"),
        ("-2", "must be between 0 and"),
])
def test_invalid_days(value, error):
    with pytest.raises(ValueError, match = error):
        days_check(value, "Warranty days")

@pytest.mark.parametrize("value, expected", [
        ("2024-01-01", "2024-01-01"),
        (" 2026-6-5", "2026-06-05"),
        ("2026-07-07", "2026-07-07"),
])
def test_date_check(value, expected):
    assert date_check(value, "Purchase date", today = date(2026, 7, 7)) == expected

@pytest.mark.parametrize("value, error", [
        ("", "cannot be empty"),
        ("01-1-2025", "must be a valid date in YYYY-MM-DD format"),
        ("2026-07-08", "cannot be in the future"),
])
def test_invalid_date(value, error):
    with pytest.raises(ValueError, match = error):
        date_check(value, "Purchase date", today = date(2026, 7, 7))

@pytest.mark.parametrize("value, expected", [
        ("Shovel", "Shovel"),
        ("      hammer", "hammer"),
])
def test_text_check(value, expected):
    assert text_check(value, "Product name") == expected

@pytest.mark.parametrize("value, error", [
        ("", "cannot be empty"),
        ("        ", "cannot be empty"),
])
def test_invalid_text(value, error):
    with pytest.raises(ValueError, match = error):
        text_check(value, "Product name")

def create_sample_receipt(purchase_date, warranty_days, return_days = 0):
    return Receipt(id = 1, user_id = 1, product_name = "Drill", merchant_name = "Senukai.lt"
                   , category_name = "Tools", price_cents = 25000, purchase_date = purchase_date,
                     warranty_days = warranty_days, return_days = return_days, image_path = None,
                       created_at = "2026-11-12 00:46:41")

@pytest.mark.parametrize("purchase_date, warranty_days, expected", [
        ("2026-08-15", 365, date(2027, 8, 15)),
        ("2024-02-29", 365, date(2025, 2, 28)), # leap day
        ("2025-01-01", 0, None),
])
def test_expiry_date(purchase_date, warranty_days, expected):
    receipt = create_sample_receipt(purchase_date, warranty_days)
    assert receipt.expiry_date(receipt.purchase_date, receipt.warranty_days) == expected

@pytest.mark.parametrize("warranty_days, return_days, expected", [
        (210, 0, ("Active", "No period")),
        (0, 14, ("No period", "Active")),
        (0, 13, ("No period", "Expiring soon")),
        (0, 10, ("No period", "Expiring soon")),
        (0, 9, ("No period", "Expired")),
        (0, 0, ("No period", "No period")),
        (41, 0, ("Active", "No period")),
        (40, 0, ("Expiring soon", "No period")),
        (15, 4, ("Expiring soon", "Expired")),
])
def test_status(warranty_days, return_days, expected): # today is set as 10 days in the future from the purchase date
    receipt = create_sample_receipt("2026-01-01", warranty_days, return_days)

    settings = {
        "warranty_warning_threshold": 30,
        "return_warning_threshold": 3,
    }

    assert receipt.status(date(2026, 1, 11), settings) == expected

@pytest.mark.parametrize("status, days_left, expected", [
        ("Active", 200, "✅ 200 days remaining"),
        ("Active", 1, "✅ 1 day remaining"),
        ("Expiring soon", 3, "⚠️ 3 days remaining"),
        ("Expiring soon", 0, "⚠️ Expires today"),
        ("Expired", -1, "❌ Expired"),
        ("No period", None, "ℹ️ No period"),
])
def test_format_status(status, days_left, expected):
    assert format_status(status, days_left) == expected