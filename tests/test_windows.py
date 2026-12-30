import pytest
from PyQt6.QtWidgets import QApplication, QMessageBox
from create_account_window import CreateAccountDialog # pyright: ignore[reportMissingImports]
from login_window import LoginDialog # pyright: ignore[reportMissingImports]
from main_window import MainWindow # pyright: ignore[reportMissingImports]
from receipt_window import ReceiptDialog # pyright: ignore[reportMissingImports]
from database import Database # pyright: ignore[reportMissingImports]

"""The functions below address row 1, row9 and row 10 of the testing plan in Table 8."""

settings = {
        "default_warranty_days": 365,
        "default_return_days": 30,
    }

def create_receiptdialog(product_name, price, date, merchant, category, tmp_path):
    dialog = ReceiptDialog([merchant], [category], settings, tmp_path)

    dialog.productTXT.setText(product_name)
    dialog.priceTXT.setText(price)
    dialog.dateTXT.setText(date)
    dialog.merchantTXT.setCurrentText(merchant)
    dialog.categoryTXT.setCurrentText(category)
    dialog.saveBTN.click()

    return dialog

@pytest.fixture(scope = "session")
def application():
    yield QApplication([])

@pytest.fixture
def database(tmp_path):
    db = Database(tmp_path / "test.db")
    yield db
    db.close()

def test_receiptdialog_save(application, tmp_path):
    dialog = create_receiptdialog("Shovel", "12.34", "2026-01-01", "Shop", "Tools", tmp_path)

    assert dialog.values == {
        "product_name": "Shovel",
        "merchant_name": "Shop",
        "category_name": "Tools",
        "price_cents": 1234,
        "purchase_date": "2026-01-01",
        "warranty_days": 365,
        "return_days": 30,
    }

def test_receiptdialog_inputvalidation(application, tmp_path):
    dialog = create_receiptdialog(" hammer", "24,995", "2026-8-5", "Shop", "Tools", tmp_path)
    
    assert dialog.values == {
        "product_name": "hammer",
        "merchant_name": "Shop",
        "category_name": "Tools",
        "price_cents": 2500,
        "purchase_date": "2026-08-05",
        "warranty_days": 365,
        "return_days": 30,
    }

def test_receiptdialog_rejects_empty_field(application, tmp_path, monkeypatch):
    messages = []
    monkeypatch.setattr(QMessageBox, "warning", lambda parent, title, text: messages.append(text))

    dialog = create_receiptdialog("", "12.34", "2026-01-01", "Shop", "Tools", tmp_path)

    assert messages == ["Product name cannot be empty"]
    assert dialog.values == None

def test_receiptdialog_database_save(application, database, tmp_path):
    dialog = create_receiptdialog("Shovel", "12.34", "2026-01-01",
                                   "Shop", "Tools", tmp_path)

    user_id = database.register("john", "groundBeefEnjoyer67")

    database.add_receipt(user_id, **dialog.values, image_path = None)

    receipts = database.receipts(user_id)

    assert receipts[0].product_name == "Shovel"
    assert receipts[0].price_cents == 1234

def test_create_account_valid(application, database):
    dialog = CreateAccountDialog(database)
    dialog.usernameTXT.setText("john")
    dialog.passwordTXT.setText("heloAmComputerscinceIA67")
    dialog.confirm_passwordTXT.setText("heloAmComputerscinceIA67")
    dialog.create_accountBTN.click()

    assert dialog.user["username"] == "john"

def test_create_account_invalid(application, database):
    dialog = CreateAccountDialog(database)
    dialog.usernameTXT.setText("x")
    dialog.passwordTXT.setText("uhh")
    dialog.confirm_passwordTXT.setText("uhh")
    dialog.create_accountBTN.click()

    assert dialog.errorLBL.text() == "Username must be between 4 and 32 characters"
    assert dialog.user == None

def test_login_valid(application, database):
    database.register("john", "heloIamNoobProgarmir67")

    dialog = LoginDialog(database)
    dialog.usernameTXT.setText("john")
    dialog.passwordTXT.setText("heloIamNoobProgarmir67")
    dialog.loginBTN.click()

    assert dialog.user["username"] == "john"

def test_export_disabled_without_receipts(application, database, tmp_path):
    database.register("john", "hiIlikeFortniteBattleRoyale")
    user = database.find_user("john")
    window = MainWindow(database, user, tmp_path)

    assert window.export_csvBTN.isEnabled() == False
    assert window.export_jsonBTN.isEnabled() == False

def test_export_disabled_when_nothing_selected(application, database, tmp_path):
    database.register("john", "ImInTownPartysGoingDownITSGOINGDOWN@@armedANDdangerous@@")
    user = database.find_user("john")

    database.add_receipt(user["user_id"], "Shovel", "Shop", "Tools", 1234, "2026-01-01", 365, 30, None)

    window = MainWindow(database, user, tmp_path)

    assert window.export_csvBTN.isEnabled() == True
    assert window.export_jsonBTN.isEnabled() == True

    window.select_noneBTN.click()

    assert window.export_csvBTN.isEnabled() == False
    assert window.export_jsonBTN.isEnabled() == False