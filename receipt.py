from dataclasses import dataclass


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
