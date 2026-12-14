from datetime import date, datetime
from receipt import ACTIVE, DATE_FORMAT, EXPIRED, EXPIRING_SOON

MAX_ALERTS = 8

def format_alert(days_left, receipt, period_name):
    # calculate when the warranty or return period expires
    if days_left == 0:
        when = "today"
    elif days_left == 1:
        when = "in 1 day"
    else:
        when = f"in {days_left} days"

    return f"{receipt.product_name}: {period_name} ends {when}" # use the same text in the dashboard and login alert

def summarize(receipts, settings, today = None):
    if today == None:
        today = date.today() # use current date if no date given

    # count variables for statistics
    total_spending = 0
    total_active_warranties = 0
    total_expired_warranties = 0

    # dictionaries to store cents spent in year, month and per category
    years = {}
    months = {}
    categories = {}

    for receipt in receipts:
        total_spending += receipt.price_cents # add receipt's price

        # find warranty status, leave return_status unused intentionally (so that expired or active records are not double scored + return periods are short)
        warranty_status, return_status = receipt.status(today, settings)

        if warranty_status in (ACTIVE, EXPIRING_SOON): # count active warranties
            total_active_warranties += 1
        elif warranty_status == EXPIRED: # count expired warranties
            total_expired_warranties += 1

        purchase_date = datetime.strptime(receipt.purchase_date, DATE_FORMAT).date() # parse purchase date into a date object

        year = purchase_date.year # extract year
        month = purchase_date.month # extract month

        years[year] = years.get(year, 0) + receipt.price_cents # add receipt's price to year total

        if year not in months: # initialize 12 month zero list
            months[year] = [0] * 12
            
        months[year][month - 1] += receipt.price_cents # add receipt's price to month slot

        category_name = receipt.category_name # read category name
        categories[category_name] = categories.get(category_name, 0) + receipt.price_cents # add receipt's price to category total

    if years: # only fill if at least one receipt or year exists
        min_year = min(years) # earliest year
        max_year = max(years) # latest year

        for year in range(min_year, max_year + 1): # check every year across range

            if year not in years: # fill missing gap years with a price of 0
                years[year] = 0

            if year not in months: # fill missing gap years with zero months
                months[year] = [0] * 12

    category_breakdown = []

    for category_name, price_cents in categories.items(): # calculate percentage for each category
        percentage = (price_cents / total_spending) * 100
        category_breakdown.append((category_name, price_cents, percentage)) # store variables as a tuple

    category_breakdown.sort(key = lambda category: (-category[1], category[0])) # sort in descending order (in terms of price)

    years = dict(sorted(years.items())) # sort year keys in ascending order and rebuild dictionary
    months = dict(sorted(months.items())) # sort year keys of months in ascending order and rebuild dictionary

    # return dashboard summary
    return {
        "total": total_spending,
        "active_warranties": total_active_warranties,
        "expired_warranties": total_expired_warranties,
        "years": years,
        "months": months,
        "categories": category_breakdown,
    }

def expiry_alerts(receipts, settings, today = None, limit = MAX_ALERTS):
    if today == None:
        today = date.today() # use current date if no date given

    alerts = [] # list for collecting tuples that expire soon

    for receipt in receipts:
        warranty_status, return_status = receipt.status(today, settings) # check warranty and return status

        # pair status, day count, and label text so it is simpler
        periods = (
            (warranty_status, receipt.warranty_days, "Warranty"),
            (return_status, receipt.return_days, "Return"),
        )

        for status, days, period_name in periods:
            if status == EXPIRING_SOON: # only include periods that will expire soon
                days_left = receipt.days_remaining(days, today) # calculate days remaining until expiry
                item = (days_left, receipt, period_name) # collect data into a tuple
                alerts.append(item) # add tuple to list

    alerts.sort(key=lambda item: (item[0], item[1].product_name.lower(), item[1].id, item[2])) # sort by time left ascending, then by name and receipt id

    shown = alerts[:limit] # get specified number of alerts or all if the limit is set to None
    extra_count = len(alerts) - len(shown) # count how many alerts were not shown
    return shown, extra_count # return visible alerts and how many hidden