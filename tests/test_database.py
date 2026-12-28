import pytest
from database import Database, hash_password

@pytest.fixture
def database(tmp_path):
    db_path = tmp_path / "test.db"
    db = Database(db_path)

    yield db

    db.close()

def test_empty_database_has_users(database):
    assert database.has_users() == False

def test_notempty_database_has_users(database):
    database.register("john", "password123")

    assert database.has_users() == True

def test_login_with_correct_details(database):
    database.register("john", "password123")

    user = database.log_in("john", "password123")

    assert user != None
    assert user["username"] == "john"

def test_login_with_wrong_password(database):
    database.register("john", "password123")

    assert database.log_in("john", "wrongPASS") == None

def test_login_with_unknown_user(database):
    assert database.log_in("fakeUSER", "password123") == None

def test_registering_case_insensitive(database):
    database.register("john", "password123")

    with pytest.raises(ValueError, match = "Username unavailable"):
        database.register("JOHN", "differentPASS")

def test_password_hash(database):
    database.register("john", "password123")

    user = database.find_user("john")

    assert user["password_hash"] != None
    assert "password123" not in user["password_hash"]

def test_hashing_same_password():
    first_hash = hash_password("password123")
    second_hash = hash_password("password123")

    assert first_hash != second_hash

def add_sample_receipt(database, user_id, price_cents, image_path = None, product_name = "MP3 Player"):
    return database.add_receipt(
        user_id,
        product_name,
        "kilobaitas.lt",
        "Electronics",
        price_cents,
        "2026-01-01",
        365,
        14,
        image_path,
    )

def test_add_receipt(database):
    user_id = database.register("antanas", "SuslaviciuS")
    receipt_id = add_sample_receipt(database, user_id, 6000)

    receipts = database.receipts(user_id)

    assert len(receipts) == 1
    assert receipts[0].id == receipt_id
    assert receipts[0].price_cents == 6000
    assert receipts[0].product_name == "MP3 Player"
    assert receipts[0].purchase_date == "2026-01-01"

def test_edit_receipt(database):
    user_id = database.register("antanas", "SuslaviciuS")
    receipt_id = add_sample_receipt(database, user_id, 6000)

    did_it_work = database.update_receipt(user_id, receipt_id, "MP3 Leistuvas", "pigu.lt", "Electronics", 10000, "2026-01-01", 365, 14, None)
    receipts = database.receipts(user_id)

    assert len(receipts) == 1 # confirm that editing a receipt does not add a new one

    assert did_it_work == True
    assert receipts[0].id == receipt_id
    assert receipts[0].product_name == "MP3 Leistuvas"
    assert receipts[0].merchant_name == "pigu.lt"
    assert receipts[0].price_cents == 10000

def test_remove_image(database):
    user_id = database.register("antanas", "SuslaviciuS")
    receipt_id = add_sample_receipt(database, user_id, 6000, "photo.png")

    receipt = database.receipts(user_id)[0]
    assert receipt.id == receipt_id
    assert receipt.image_path == "photo.png"

    database.update_receipt(user_id, receipt_id, "MP3 Player", "kilobaitas.lt", "Electronics", 6000, "2026-01-01", 365, 14, None)

    updated_receipt = database.receipts(user_id)[0]
    assert updated_receipt.image_path == None


def test_delete_receipt(database):
    user_id = database.register("antanas", "SuslaviciuS")
    first_id = add_sample_receipt(database, user_id, 6000, product_name = "MP3 Player")
    second_id = add_sample_receipt(database, user_id, 4500, product_name = "Headphones")

    database.delete_receipt(user_id, first_id)

    remaining_receipts = database.receipts(user_id)

    assert len(remaining_receipts) == 1
    assert remaining_receipts[0].id == second_id
    assert remaining_receipts[0].product_name == "Headphones"

