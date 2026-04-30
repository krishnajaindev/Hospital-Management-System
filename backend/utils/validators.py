from datetime import date, datetime, timedelta
import re


EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
NAME_PATTERN = re.compile(r"^[A-Za-z][A-Za-z\s.'-]*$")
USERNAME_PATTERN = re.compile(r"^[a-z][a-z0-9_.]*$")
PHONE_PATTERN = re.compile(r"^\d{10,15}$")
GENDER_OPTIONS = {"Male", "Female", "Other"}


def require_fields(data, fields):
    return [field for field in fields if not str(data.get(field, "")).strip()]


def clean_text(value):
    return str(value or "").strip()


def is_valid_email(email):
    if not email:
        return True
    return bool(EMAIL_PATTERN.match(email))


def normalize_phone(phone):
    raw_phone = clean_text(phone)
    if not raw_phone:
        return None
    return re.sub(r"\D", "", raw_phone)


def validate_full_name(full_name):
    value = clean_text(full_name)
    if not value:
        return "Full name is required."
    if len(value) < 3:
        return "Full name must be at least 3 characters long."
    if len(value) > 120:
        return "Full name must be 120 characters or fewer."
    if any(char.isdigit() for char in value):
        return "Full name cannot contain numbers."
    if not NAME_PATTERN.match(value):
        return "Full name can use letters, spaces, apostrophes, dots, and hyphens only."
    return None


def validate_username(username):
    value = clean_text(username).lower()
    if not value:
        return "Username is required."
    if len(value) < 4:
        return "Username must be at least 4 characters long."
    if len(value) > 30:
        return "Username must be 30 characters or fewer."
    if not USERNAME_PATTERN.match(value):
        return "Username must start with a letter and use only letters, numbers, dots, or underscores."
    return None


def validate_password(password):
    value = clean_text(password)
    if not value:
        return "Password is required."
    if len(value) < 6:
        return "Password must be at least 6 characters long."
    if not any(char.isalpha() for char in value):
        return "Password must include at least one letter."
    if not any(char.isdigit() for char in value):
        return "Password must include at least one number."
    return None


def validate_phone(phone):
    raw_value = clean_text(phone)
    if not raw_value:
        return None
    value = normalize_phone(phone)
    if not PHONE_PATTERN.match(value):
        return "Phone number must contain 10 to 15 digits."
    return None


def validate_gender(gender):
    value = clean_text(gender)
    if not value:
        return None
    if value not in GENDER_OPTIONS:
        return "Please choose Male, Female, or Other."
    return None


def validate_text_length(value, field_name, max_length, required=False):
    text = clean_text(value)
    if not text:
        if required:
            return f"{field_name} is required."
        return None
    if len(text) > max_length:
        return f"{field_name} must be {max_length} characters or fewer."
    return None


def parse_optional_int(value, field_name, min_value=0, max_value=None):
    text = clean_text(value)
    if not text:
        return None, None

    try:
        number = int(text)
    except ValueError:
        return None, f"{field_name} must be a whole number."

    if number < min_value:
        return None, f"{field_name} must be {min_value} or more."

    if max_value is not None and number > max_value:
        return None, f"{field_name} must be {max_value} or less."

    return number, None


def parse_iso_date(value):
    return datetime.strptime(value, "%Y-%m-%d").date()


def parse_iso_time(value):
    return datetime.strptime(value, "%H:%M").time()


def is_within_next_seven_days(value):
    today = date.today()
    max_date = today + timedelta(days=6)
    return today <= value <= max_date
