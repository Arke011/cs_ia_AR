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