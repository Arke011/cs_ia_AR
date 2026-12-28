import pytest
from database import Database, hash_password

"""The functions below address row 4 and row 8, as well as the accounts and login part of row 9 of the testing plan in Table 8."""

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


def test_user_try_delete_other_user_receipt(database):
    john_id = database.register("john", "folkCity1")
    bob_id = database.register("bob", "folkCity2")
    bob_receipt_id = add_sample_receipt(database, bob_id, 6000)

    database.delete_receipt(john_id, bob_receipt_id)

    bob_receipts = database.receipts(bob_id)
    assert len(bob_receipts) == 1
    assert bob_receipts[0].id == bob_receipt_id


def test_user_try_edit_other_user_receipt(database):
    john_id = database.register("john", "bazingerr1")
    bob_id = database.register("bob", "bazingerr2")
    bob_receipt_id = add_sample_receipt(database, bob_id, 6000)

    did_it_work = database.update_receipt(john_id, bob_receipt_id, "MP3 Player", "kilobaitas.lt", "Electronics", 9999, "2026-01-01", 365, 14, None)

    bob_receipts = database.receipts(bob_id)
    assert did_it_work == False
    assert len(bob_receipts) == 1
    assert bob_receipts[0].price_cents == 6000


def test_receipts_users_restart(tmp_path):
    database_path = tmp_path / "restart.db"
    database = Database(database_path)
    user_id = database.register("john", "tuffProgarmir")
    receipt_id = add_sample_receipt(database, user_id, 6000)
    database.close()

    reopened_database = Database(database_path)
    try:
        user = reopened_database.log_in("john", "tuffProgarmir")
        receipts = reopened_database.receipts(user_id)

        assert user != None
        assert user["username"] == "john"
        assert len(receipts) == 1
        assert receipts[0].id == receipt_id
    finally:
        reopened_database.close()


def test_deleted_database(tmp_path):
    database_path = tmp_path / "deleted.db"
    database = Database(database_path)
    database.register("john", "BigGreenPlankton67@")
    assert database.has_users() == True
    database.close()

    database_path.unlink()

    reopened_database = Database(database_path)
    try:
        assert reopened_database.has_users() == False
    finally:
        reopened_database.close()


def test_default_settings(database):
    user_id = database.register("john", "FortniteBattleRoyale")

    assert database.get_settings(user_id) == {
        "default_warranty_days": 730,
        "default_return_days": 7,
        "warranty_warning_threshold": 30,
        "return_warning_threshold": 3,
    }


def test_saved_settings_restart(tmp_path):
    database_path = tmp_path / "settings.db"
    database = Database(database_path)
    user_id = database.register("john", "groundBeefEnjoyer67")
    database.save_settings(user_id, 100, 14, 10, 2)
    database.close()

    reopened_database = Database(database_path)
    try:
        assert reopened_database.get_settings(user_id) == {
            "default_warranty_days": 100,
            "default_return_days": 14,
            "warranty_warning_threshold": 10,
            "return_warning_threshold": 2,
        }
    finally:
        reopened_database.close()