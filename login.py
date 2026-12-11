from string import ascii_letters, digits

def username_check(username_text, field_name):
    username_text = username_text.strip()

    if not username_text:
        raise ValueError(f"{field_name} cannot be empty")

    if not(len(username_text) >= 4 and len(username_text) <= 32):
        raise ValueError(f"{field_name} must be between 4 and 32 characters")

    allowed_chars = set(ascii_letters + digits + "._")  

    if any(char not in allowed_chars for char in username_text):
        raise ValueError(f"{field_name} can only contain letters A-Z, numbers, dots and underscores")

    return username_text


def password_check(password_text, confirmation_text, field_name):
    if not password_text:
        raise ValueError(f"{field_name} cannot be empty")

    if not(len(password_text) >= 8 and len(password_text) <= 128):
        raise ValueError(f"{field_name} must be between 8 and 128 characters")

    if password_text != confirmation_text:
        raise ValueError(f"{field_name}s do not match")