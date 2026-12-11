from dataclasses import dataclass
from datetime import datetime, timedelta, date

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


    def expiry_date(self, purchase_date, days):
        if days <= 0:
            return None
        
        try:
            purchase_date = datetime.strptime(purchase_date, "%Y-%m-%d").date()
        except (ValueError, TypeError):
            return None
        
        return purchase_date + timedelta(days=days)

    def status(self, today = None):
        if today == None:
            today = date.today()

        statuses = []

        for days in (self.warranty_days, self.return_days):
            expiry = self.expiry_date(self.purchase_date, days)

            if expiry == None:
                statuses.append("No period")
                continue
            
            days_left = (expiry - today).days

            if days_left < 0: 
                statuses.append("Expired")
            elif days_left <= 30:
                statuses.append("Expiring soon")
            else:
                statuses.append("Active")

        status_w, status_r = statuses

        return status_w, status_r