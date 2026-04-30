from flask_jwt_extended import create_access_token

from backend.extensions import db
from backend.models import PatientProfile, User
from backend.utils.validators import (
    clean_text,
    is_valid_email,
    normalize_phone,
    parse_optional_int,
    validate_full_name,
    validate_gender,
    validate_password,
    validate_phone,
    validate_text_length,
    validate_username,
)


def create_token(user):
    additional_claims = {"role": user.role}
    return create_access_token(identity=str(user.id), additional_claims=additional_claims)


def register_patient(data):
    username = clean_text(data.get("username")).lower()
    full_name = clean_text(data.get("full_name"))
    password = clean_text(data.get("password"))
    email = clean_text(data.get("email")).lower() or None
    raw_phone = data.get("phone")
    phone = normalize_phone(raw_phone)

    name_error = validate_full_name(full_name)
    if name_error:
        return None, name_error

    username_error = validate_username(username)
    if username_error:
        return None, username_error

    password_error = validate_password(password)
    if password_error:
        return None, password_error

    phone_error = validate_phone(raw_phone)
    if phone_error:
        return None, phone_error

    if User.query.filter_by(username=username).first():
        return None, "Username already exists."

    if email and User.query.filter_by(email=email).first():
        return None, "Email already exists."

    if not is_valid_email(email):
        return None, "Please enter a valid email address."

    age, age_error = parse_optional_int(data.get("age"), "Age", min_value=0, max_value=120)
    if age_error:
        return None, age_error

    gender = clean_text(data.get("gender")) or None
    gender_error = validate_gender(gender)
    if gender_error:
        return None, gender_error

    address = clean_text(data.get("address")) or None
    address_error = validate_text_length(address, "Address", 250)
    if address_error:
        return None, address_error

    user = User(
        username=username,
        full_name=full_name,
        email=email,
        phone=phone,
        role="patient",
    )
    user.set_password(password)

    user.patient_profile = PatientProfile(
        age=age,
        gender=gender,
        address=address,
    )

    db.session.add(user)
    db.session.commit()
    return user, "Patient registered successfully."


def login_user(username, password):
    user = User.query.filter_by(username=username.strip().lower()).first()

    if user is None or not user.check_password(password):
        return None, "Invalid username or password."

    if user.is_blacklisted:
        return None, "This user is blacklisted."

    token = create_token(user)
    return user, token
