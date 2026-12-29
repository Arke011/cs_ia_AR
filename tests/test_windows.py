import pytest
from PyQt6.QtWidgets import QApplication
from receipt_window import ReceiptDialog

"""The functions below address row 1, row9 and row 10 of the testing plan in Table 8."""

@pytest.fixture(scope="session")
def app():
    yield QApplication([])

def test_receipt_dialog_save(app, tmp_path):
    settings = {
        "default_warranty_days": 365,
        "default_return_days": 30,
    }

    dialog = ReceiptDialog(["Shop"], ["Tools"], settings, tmp_path)

    dialog.productTXT.setText("Shovel")
    dialog.priceTXT.setText("12.34")
    dialog.dateTXT.setText("2026-01-01")
    dialog.merchantTXT.setCurrentText("Shop")
    dialog.categoryTXT.setCurrentText("Tools")
    dialog.saveBTN.click()

    assert dialog.values == {
        "product_name": "Shovel",
        "merchant_name": "Shop",
        "category_name": "Tools",
        "price_cents": 1234,
        "purchase_date": "2026-01-01",
        "warranty_days": 365,
        "return_days": 30,
    }