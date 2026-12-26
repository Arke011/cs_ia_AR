from string import ascii_letters, digits

USERNAME_MIN = 4
USERNAME_MAX = 32
PASSWORD_MIN = 8
PASSWORD_MAX = 128
ALLOWED_CHARS = frozenset(ascii_letters + digits + "._")

def username_check(username_text, field_name):
    username_text = username_text.strip() # strip the text from the username text field to remove spaces

    if not username_text: # if the username text field is empty, show error
        raise ValueError(f"{field_name} cannot be empty")

    # if the length of the username entered is not between 4 and 32 characters, deny it and show error
    if not(len(username_text) >= USERNAME_MIN and len(username_text) <= USERNAME_MAX):
        raise ValueError(f"{field_name} must be between {USERNAME_MIN} and {USERNAME_MAX} characters")

    # if the username includes characters that are not allowed, deny it and show error
    if any(char not in ALLOWED_CHARS for char in username_text):
        raise ValueError(f"{field_name} can only contain letters A-Z, numbers, dots and underscores")

    return username_text # return the stripped username text if no error


def password_check(password_text, confirmation_text, field_name):
    if not password_text: # if the password text field is empty, show error
        raise ValueError(f"{field_name} cannot be empty")

     # if the password is not between 8 and 128 characters, deny it and show error
    if not(len(password_text) >= PASSWORD_MIN and len(password_text) <= PASSWORD_MAX):
        raise ValueError(f"{field_name} must be between {PASSWORD_MIN} and {PASSWORD_MAX} characters")

    if password_text != confirmation_text: # if the password does not match the confirmation password, show error
        raise ValueError(f"{field_name}s do not match")