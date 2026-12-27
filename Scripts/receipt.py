from dataclasses import dataclass
from datetime import datetime, timedelta, date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

ACTIVE = "Active"
EXPIRING_SOON = "Expiring soon"
EXPIRED = "Expired"
NO_PERIOD = "No period"
STATUSES = (ACTIVE, EXPIRING_SOON, EXPIRED, NO_PERIOD)
SOON_DAYS = 30
MAX_DAYS = 36500
DATE_FORMAT = "%Y-%m-%d"
CENT = Decimal("0.01")
MAX_PRICE = Decimal("1000000")
CENTS_PER_UNIT = 100
CURRENCY = "EUR"

# Functions to check if user input is valid:

def price_check(price_text, field_name):
    try:
        price_ = Decimal(price_text.replace(",", ".")) # convert price to decimal whether with a . or ,

        if not price_.is_finite(): # reject undefined price
            raise ValueError(f"{field_name} must be a finite number")
    
        price_ = price_.quantize(CENT, rounding = ROUND_HALF_UP) # round price to nearest cent, edge case where 24.995 becomes 25
        
    except InvalidOperation: # stop invalid decimal or unsuccessful rounding
        raise ValueError(f"{field_name} must be a valid number")

    if price_ <= 0: # reject negative or zero prices
        raise ValueError(f"{field_name} must be a positive number")

    if price_ > MAX_PRICE: # reject prices above the maximum price cap
        raise ValueError(f"{field_name} must be at most {MAX_PRICE}")

    return int(price_ * CENTS_PER_UNIT) # convert rounded price to cents as an integer

def price_text(cents):
    euros = cents // CENTS_PER_UNIT # find euros without floating point rounding
    remaining_cents = cents % CENTS_PER_UNIT # find the amount of cents remaining

    return f"{euros}.{remaining_cents:02d}" # return decimal string

def format_price(cents):
    # add currency and commas for thousands
    price_ = price_text(cents) 
    euros_, cents_ = price_.split(".")
    euros_format = f"{int(euros_):,}"

    return f"{CURRENCY} {euros_format}.{cents_}"

def format_short_price(cents):
    # calculate the number of euros (add 50 cents before integer division to round to the nearest whole euro)
    euros = (cents + 50) // CENTS_PER_UNIT

    if euros < 1000:
        return f"€{euros}"  # return euros without k sign for thousands
    if euros >= 10000:
        # calculate the number of thousands (add 500 euros before integer division to round to the nearest thousand)
        thousands = (euros + 500) // 1000
        return f"€{thousands}k"  # return euros with k sign for thousands
    else:  # if euros between 1000 and 9999
        # round euros to the nearest hundred (add 50 euros before integer division to round to the nearest hundred)
        hundreds = (euros + 50) // 100 # round eurors to the nearest hundred
        whole = hundreds // 10 # calculate the whole number of thousands
        tenth = hundreds % 10 # calculate the remaining hundreds

    if tenth == 0: # check if there is no decimal point left over
        return f"€{whole}k" # do not show the 0 if the result is something like 10.0
    
    return f"€{whole}.{tenth}k" # display the number
        
def format_status(status, days_left):
    if status == NO_PERIOD or days_left is None: # check if there is no warranty/return period
        return "ℹ️ No period"

    if status == EXPIRED or days_left < 0: # check if the period has already expired
        return "❌ Expired"

    if days_left == 0: # check if the period expires today
        return "⚠️ Expires today"

    symbol = "✅" if status == ACTIVE else "⚠️" # check which symbol to display
    
    unit = "day" if days_left == 1 else "days" # check whether to display day or days

    return f"{symbol} {days_left} {unit} remaining" # return the formatted status text

def date_check(date_text, field_name, today = None):
    if today == None:
        today = date.today() # set today as today's date to know when to reject a date that is in the future

    date_text = date_text.strip() # remove whitespaces from date

    if not date_text: # reject empty field
        raise ValueError(f"{field_name} cannot be empty")

    try:
        purchase_date = datetime.strptime(date_text, DATE_FORMAT).date() # parse text into proper date (make 2026-8-9 turn to 2026-08-09)
    except ValueError: # catch invalid/impossible date
        raise ValueError(f"{field_name} must be a valid date in YYYY-MM-DD format")

    if purchase_date > today: # reject date in the future
        raise ValueError(f"{field_name} cannot be in the future")

    return purchase_date.isoformat() # return a date string in YYYY-MM-DD format
        
def days_check(days_text, field_name):
    days_text = days_text.strip() # remove whitespaces

    if not days_text: # reject empty field
        raise ValueError(f"{field_name} cannot be empty")

    try:
        days = int(days_text) # convert the text to an integer (number of days)
    except ValueError:
        raise ValueError(f"{field_name} must be a whole number")

    if not(days >= 0 and days <= MAX_DAYS): # reject values outside specified range
        raise ValueError(f"{field_name} must be between 0 and {MAX_DAYS}")

    return days # return days as an integer


def text_check(user_input, field_name):
    user_input = user_input.strip() # remove whitespaces

    if not user_input: # reject empty field
        raise ValueError(f"{field_name} cannot be empty")

    return user_input # return clean text

@dataclass
class Receipt:
    id: int
    user_id: int
    product_name: str
    merchant_name: str
    category_name: str
    price_cents: int
    purchase_date: str
    warranty_days: int
    return_days: int
    image_path: str | None
    created_at: str

    def expiry_date(self, purchase_date, days): # calculate expiry date of warranty/return period
        if days <= 0: # check if the warranty/return period exists
            return None
        
        try:
            purchase_date = datetime.strptime(purchase_date, DATE_FORMAT).date() # convert text to a date
        except (ValueError, TypeError): # reject invalid text
            return None
        
        return purchase_date + timedelta(days=days) # add the specified period (in days) to purchase date

    def days_remaining(self, days, today = None):
        if today == None:
            today = date.today() # set today as today's date to find how many days left until expiry of warranty/return

        expiry_date = self.expiry_date(self.purchase_date, days) # calculate the expiry date

        if expiry_date == None:
            return None
        
        days_left = (expiry_date - today).days # find how many days remain until expiry date

        return days_left # return the number of days left

    def status(self, today, settings): # find what the status of the warranty/return periods is
        warranty_threshold = settings["warranty_warning_threshold"]
        return_threshold = settings["return_warning_threshold"]

        statuses = [] # define list of statuses

        for days, threshold in ((self.warranty_days, warranty_threshold), 
                     (self.return_days, return_threshold),
                     ): # iterate through warranties and returns
            days_left = self.days_remaining(days, today) # find number of days until expiry

            if days_left == None:
                statuses.append(NO_PERIOD) # make status = "no period" if there is no period specified
                continue # skip further calculations and check the next period

            if days_left < 0: # check if expiry date has already passed
                statuses.append(EXPIRED)
            elif days_left <= threshold: # check if expiry date is within user warning threshold
                statuses.append(EXPIRING_SOON)
            else: # if expiry date has more than user warning threshold remaining
                statuses.append(ACTIVE)

        status_w, status_r = statuses # assign status from statuses list to warranty and return period

        return status_w, status_r # return statuses as a tuple