import pytest
from datetime import date
from receipt import price_check, days_check, date_check, text_check

"""the functions below follow... (to be finished)"""

def test_valid_price():
    assert price_check("9.99", "Price") == 999
    assert price_check("24,995", "Price") == 2500 # check if rounding works

def test_extreme_price():
    assert price_check("0.01", "Price") == 1
    assert price_check("1000000", "Price") == 100000000

def test_invalid_price():
    with pytest.raises(ValueError, match = "must be a valid number"): # test a price that is not a number
        price_check("Abc", "Price")
    with pytest.raises(ValueError, match = "must be at most"): # test a price above the maximum
        price_check("1000000.01", "Price")

def test_valid_days():
    assert days_check("365", "Warranty days") == 365

def test_extreme_days():
    assert days_check("0", "Warranty days") == 0
    assert days_check("36500", "Warranty days") == 36500

def test_invalid_days():
    with pytest.raises(ValueError, match = "must be a whole number"): # test number of days that is not a whole number
        days_check("10.5", "Warranty days")
    with pytest.raises(ValueError, match = "must be between 0 and"): # test a number of days above the limit of 36500
        days_check("36501", "Warranty days")
    with pytest.raises(ValueError, match = "must be between 0 and"): # test a number of days below the minimum of 0
        days_check("-2", "Warranty days")

def test_valid_date():
    assert date_check("2024-01-01", "Purchase date", 
                      today = date(2026, 7, 7)) == "2024-01-01"

def test_extreme_date():
    assert date_check(" 2026-6-5", "Purchase date", 
                      today = date(2026, 7, 7)) == "2026-06-05" # test a date with a space and no zeroes
    assert date_check("2026-07-07", "Purchase date", 
                      today = date(2026, 7, 7)) == "2026-07-07" # test a purchase date set as "today's" date
    
def test_invalid_date():
    with pytest.raises(ValueError, match = "cannot be empty"): # test empty purchase date
        date_check("", "Purchase date", today = date(2026, 7, 7))
    with pytest.raises(ValueError, match = "must be a valid date in YYYY-MM-DD format"): # test a date in non YYYY-MM-DD format
        date_check("01-1-2025", "Purchase date", today = date(2026, 7, 7))
    with pytest.raises(ValueError, match = "cannot be in the future"): # test a date in the future
        date_check("2026-08-08", "Purchase date", today = date(2026, 7, 7))

def test_valid_text():
    assert text_check("Shovel", "Product name") == "Shovel"

def test_extreme_text():
    assert text_check("      hammer", "Product name") == "hammer"

def test_invalid_text():
    with pytest.raises(ValueError, match = "cannot be empty"): # test an empty product name
        text_check("", "Product name")
    with pytest.raises(ValueError, match = "cannot be empty"): # test an empty product name with spaces
        text_check("        ", "Product name")