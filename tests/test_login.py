import pytest
from login import username_check, password_check

"""the functions below cover row 9's username and password rules from the testing plan seen in Table 8."""

@pytest.mark.parametrize("username, expected", [
        ("john", "john"),
        ("john.doe_2", "john.doe_2"),
])
def test_valid_username(username, expected):
    assert username_check(username, "Username") == expected

@pytest.mark.parametrize("username, expected", [
        ("a" * 32, "a" * 32),
        ("  john  ", "john"),
])
def test_extreme_username(username, expected):
    assert username_check(username, "Username") == expected

@pytest.mark.parametrize("username, error", [
        ("", "cannot be empty"),
        ("x", "must be between 4 and 32 characters"),
        ("abc", "must be between 4 and 32 characters"),
        ("a" * 33, "must be between 4 and 32 characters"),
        ("john!", "can only contain letters A-Z, numbers, dots and underscores"),
])
def test_invalid_username(username, error):
    with pytest.raises(ValueError, match = error):
        username_check(username, "Username")

def test_valid_password():
    assert password_check("password123", "password123", "Password") == None

@pytest.mark.parametrize("password, confirmation", [
        ("12345678", "12345678"),
        ("a" * 128, "a" * 128),
])
def test_extreme_password(password, confirmation):
    assert password_check(password, confirmation, "Password") == None

@pytest.mark.parametrize("password, confirmation, error", [
        ("", "", "cannot be empty"),
        ("uhh", "uhh", "must be between 8 and 128 characters"),
        ("1234567", "1234567", "must be between 8 and 128 characters"),
        ("a" * 129, "a" * 129, "must be between 8 and 128 characters"),
        ("password123", "different", "Passwords do not match"),
])
def test_invalid_password(password, confirmation, error):
    with pytest.raises(ValueError, match = error):
        password_check(password, confirmation, "Password")