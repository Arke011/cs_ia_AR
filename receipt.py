from dataclasses import dataclass
from datetime import datetime, timedelta, date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

# Functions to check if user input is valid:

def price_check(price_text, field_name):

    try:
        price_ = Decimal(price_text.replace(",", ".")) # convert price to decimal whether with a . or ,

        if not price_.is_finite(): # reject undefined price
            raise ValueError(f"{field_name} must be a finite number")
    
        price_ = price_.quantize(Decimal("0.01"), rounding = ROUND_HALF_UP) # round price to nearest cent, edge case where 24.995 becomes 25
    except InvalidOperation: # stop invalid decimal or unsuccessful rounding
        raise ValueError(f"{field_name} must be a valid number")

    if price_ <= 0: # reject negative or zero prices
        raise ValueError(f"{field_name} must be a positive number")

    return int(price_ * 100) # convert rounded price to cents as an integer

def date_check(date_text, field_name, today = None):
    if today == None:
        today = date.today() # set today as today's date to know when to a reject a date that is in the future

    date_text = date_text.strip() # remove whitespaces from date

    if not date_text: # reject empty field
        raise ValueError(f"{field_name} cannot be empty")

    try:
        purchase_date = datetime.strptime(date_text, "%Y-%m-%d").date() # parse text into proper date (make 2026-8-9 turn to 2026-08-09)
    except ValueError: # catch invalid/impossible date
        raise ValueError(f"{field_name} must be in YYYY-MM-DD format")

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

    if not(days >= 0 and days <= 36500): # reject values outside specified range
        raise ValueError(f"{field_name} must be between 0 and 36500")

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
            purchase_date = datetime.strptime(purchase_date, "%Y-%m-%d").date() # convert text to a date
        except (ValueError, TypeError): # reject invalid text
            return None
        
        return purchase_date + timedelta(days=days) # add the specified period (in days) to purchase date

    def status(self, today = None): # find what the status of the warranty/return periods is
        if today == None:
            today = date.today() # set today as today's date to find how many days left until expiry of warranty/return

        statuses = [] # define list of statuses

        for days in (self.warranty_days, self.return_days): # iterate through warranties and returns
            expiry = self.expiry_date(self.purchase_date, days) # get the expiry date of the period

            if expiry == None:
                statuses.append("No period") # make status = "no period" if there is no period specified
                continue # skip further calculations and check the next period

            days_left = (expiry - today).days # find number of days until expiry

            if days_left < 0: # check if expiry date has already passed
                statuses.append("Expired")
            elif days_left <= 30: # check if expiry date is within 30 days
                statuses.append("Expiring soon")
            else: # check if expiry date has more than 30 days remaining
                statuses.append("Active")

        status_w, status_r = statuses # assign status from statuses list to warranty and return period

        return status_w, status_r # return statuses as a tuple