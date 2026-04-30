from sqlalchemy import func, or_

from backend.extensions import db
from backend.models import Appointment, Department, DoctorProfile, PatientProfile, User
from backend.services.cache_service import get_cached_json, set_cached_json
from backend.utils.validators import (
    clean_text,
    is_valid_email,
    normalize_phone,
    parse_optional_int,
    validate_full_name,
    validate_password,
    validate_phone,
    validate_text_length,
    validate_username,
)


def serialize_department(department):
    active_doctors = [
        doctor
        for doctor in department.doctors
        if doctor.is_active and doctor.user and not doctor.user.is_blacklisted
    ]
    return {
        "id": department.id,
        "name": department.name,
        "description": department.description,
        "doctor_count": len(active_doctors),
    }


def serialize_doctor(doctor):
    return {
        "id": doctor.id,
        "user_id": doctor.user.id,
        "username": doctor.user.username,
        "full_name": doctor.user.full_name,
        "email": doctor.user.email,
        "phone": doctor.user.phone,
        "department": {
            "id": doctor.department.id,
            "name": doctor.department.name,
        },
        "qualification": doctor.qualification,
        "room_number": doctor.room_number,
        "experience_years": doctor.experience_years,
        "bio": doctor.bio,
        "is_active": doctor.is_active,
        "is_blacklisted": doctor.user.is_blacklisted,
    }


def serialize_patient(patient):
    return {
        "id": patient.id,
        "user_id": patient.user.id,
        "username": patient.user.username,
        "full_name": patient.user.full_name,
        "email": patient.user.email,
        "phone": patient.user.phone,
        "age": patient.age,
        "gender": patient.gender,
        "address": patient.address,
        "is_blacklisted": patient.user.is_blacklisted,
    }


def get_departments_with_cache(app_config):
    cache_key = "department_list"
    cached_value = get_cached_json(app_config["REDIS_URL"], cache_key)
    if cached_value:
        return cached_value

    departments = Department.query.order_by(Department.name.asc()).all()
    result = [serialize_department(item) for item in departments]
    set_cached_json(
        app_config["REDIS_URL"],
        cache_key,
        result,
        app_config["CACHE_DEFAULT_TIMEOUT"],
    )
    return result


def get_dashboard_stats_with_cache(app_config):
    cache_key = "admin_dashboard_stats"
    cached_value = get_cached_json(app_config["REDIS_URL"], cache_key)
    if cached_value:
        return cached_value

    stats = {
        "doctor_count": User.query.filter_by(role="doctor").count(),
        "patient_count": User.query.filter_by(role="patient").count(),
        "appointment_count": Appointment.query.count(),
        "booked_count": Appointment.query.filter_by(status="booked").count(),
        "completed_count": Appointment.query.filter_by(status="completed").count(),
        "cancelled_count": Appointment.query.filter_by(status="cancelled").count(),
    }
    set_cached_json(
        app_config["REDIS_URL"],
        cache_key,
        stats,
        app_config["CACHE_DEFAULT_TIMEOUT"],
    )
    return stats


def list_admin_doctors(search="", department_id=None):
    safe_search = (search or "").strip().lower()
    query = DoctorProfile.query.join(User).join(Department)

    if safe_search:
        query = query.filter(
            or_(
                func.lower(User.full_name).contains(safe_search),
                func.lower(User.username).contains(safe_search),
                func.lower(Department.name).contains(safe_search),
            )
        )

    if department_id:
        query = query.filter(DoctorProfile.department_id == department_id)

    return [serialize_doctor(item) for item in query.order_by(User.full_name.asc()).all()]


def get_doctors_with_cache(app_config, search="", department_id=None):
    safe_search = (search or "").strip().lower()
    safe_department = department_id or "all"
    cache_key = f"doctor_list:{safe_search}:{safe_department}"
    cached_value = get_cached_json(app_config["REDIS_URL"], cache_key)
    if cached_value:
        return cached_value

    query = (
        DoctorProfile.query.join(User)
        .join(Department)
        .filter(DoctorProfile.is_active.is_(True), User.is_blacklisted.is_(False))
    )

    if safe_search:
        query = query.filter(
            or_(
                func.lower(User.full_name).contains(safe_search),
                func.lower(User.username).contains(safe_search),
                func.lower(Department.name).contains(safe_search),
            )
        )

    if department_id:
        query = query.filter(DoctorProfile.department_id == department_id)

    doctors = [serialize_doctor(item) for item in query.order_by(User.full_name.asc()).all()]
    set_cached_json(
        app_config["REDIS_URL"],
        cache_key,
        doctors,
        app_config["CACHE_DEFAULT_TIMEOUT"],
    )
    return doctors


def list_patients(search=""):
    safe_search = (search or "").strip().lower()
    query = PatientProfile.query.join(User)

    if safe_search:
        filters = [
            func.lower(User.full_name).contains(safe_search),
            func.lower(User.username).contains(safe_search),
            func.lower(func.coalesce(User.email, "")).contains(safe_search),
            func.lower(func.coalesce(User.phone, "")).contains(safe_search),
        ]
        if safe_search.isdigit():
            filters.append(User.id == int(safe_search))

        query = query.filter(or_(*filters))

    return [serialize_patient(item) for item in query.order_by(User.full_name.asc()).all()]


def create_doctor(data):
    username = clean_text(data.get("username")).lower()
    full_name = clean_text(data.get("full_name"))
    password = clean_text(data.get("password"))
    email = clean_text(data.get("email")).lower() or None
    raw_phone = data.get("phone")
    phone = normalize_phone(raw_phone)
    try:
        department_id = int(data.get("department_id"))
    except (TypeError, ValueError):
        return None, "Please choose a valid department."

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

    qualification = clean_text(data.get("qualification")) or None
    qualification_error = validate_text_length(qualification, "Qualification", 120)
    if qualification_error:
        return None, qualification_error

    room_number = clean_text(data.get("room_number")) or None
    room_number_error = validate_text_length(room_number, "Room number", 20)
    if room_number_error:
        return None, room_number_error

    bio = clean_text(data.get("bio")) or None
    bio_error = validate_text_length(bio, "Bio", 500)
    if bio_error:
        return None, bio_error

    if User.query.filter_by(username=username).first():
        return None, "Username already exists."

    if email and User.query.filter_by(email=email).first():
        return None, "Email already exists."

    if not is_valid_email(email):
        return None, "Please enter a valid email address."

    department = db.session.get(Department, department_id)
    if department is None:
        return None, "Department not found."

    user = User(
        username=username,
        full_name=full_name,
        email=email,
        phone=phone,
        role="doctor",
    )
    user.set_password(password)

    experience_years, experience_error = parse_optional_int(
        data.get("experience_years"),
        "Experience years",
        min_value=0,
        max_value=60,
    )
    if experience_error:
        return None, experience_error

    user.doctor_profile = DoctorProfile(
        department=department,
        qualification=qualification,
        room_number=room_number,
        experience_years=experience_years or 0,
        bio=bio,
        is_active=True,
    )

    db.session.add(user)
    db.session.commit()
    return user.doctor_profile, "Doctor created successfully."


def update_doctor(doctor, data):
    if "full_name" in data and str(data.get("full_name", "")).strip():
        full_name = clean_text(data.get("full_name"))
        name_error = validate_full_name(full_name)
        if name_error:
            return False, name_error
        doctor.user.full_name = full_name

    if "email" in data:
        email = clean_text(data.get("email")).lower() or None
        if email and User.query.filter(User.email == email, User.id != doctor.user_id).first():
            return False, "Email already exists."
        if not is_valid_email(email):
            return False, "Please enter a valid email address."
        doctor.user.email = email

    if "phone" in data:
        raw_phone = data.get("phone")
        phone = normalize_phone(raw_phone)
        phone_error = validate_phone(raw_phone)
        if phone_error:
            return False, phone_error
        doctor.user.phone = phone

    if "department_id" in data and str(data.get("department_id", "")).strip():
        try:
            department_id = int(data.get("department_id"))
        except ValueError:
            return False, "Please choose a valid department."
        department = db.session.get(Department, department_id)
        if department is None:
            return False, "Department not found."
        doctor.department = department

    if "qualification" in data:
        qualification = clean_text(data.get("qualification")) or None
        qualification_error = validate_text_length(qualification, "Qualification", 120)
        if qualification_error:
            return False, qualification_error
        doctor.qualification = qualification
    if "room_number" in data:
        room_number = clean_text(data.get("room_number")) or None
        room_number_error = validate_text_length(room_number, "Room number", 20)
        if room_number_error:
            return False, room_number_error
        doctor.room_number = room_number
    if "experience_years" in data:
        experience_years, experience_error = parse_optional_int(
            data.get("experience_years"),
            "Experience years",
            min_value=0,
            max_value=60,
        )
        if experience_error:
            return False, experience_error
        doctor.experience_years = experience_years or 0
    if "bio" in data:
        bio = clean_text(data.get("bio")) or None
        bio_error = validate_text_length(bio, "Bio", 500)
        if bio_error:
            return False, bio_error
        doctor.bio = bio
    if "is_active" in data:
        doctor.is_active = bool(data.get("is_active"))

    db.session.commit()
    return True, "Doctor updated successfully."


def delete_doctor(doctor):
    has_appointments = Appointment.query.filter_by(doctor_id=doctor.id).count() > 0
    if has_appointments:
        doctor.is_active = False
        doctor.user.is_blacklisted = True
        db.session.commit()
        return True, "Doctor has linked appointments, so the account was archived and blacklisted instead of being permanently deleted."

    db.session.delete(doctor.user)
    db.session.commit()
    return True, "Doctor deleted successfully."
