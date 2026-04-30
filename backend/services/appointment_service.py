from datetime import date, timedelta

from flask import current_app

from backend.extensions import db
from backend.models import Appointment, DoctorAvailability, DoctorProfile, PatientProfile
from backend.services.cache_service import invalidate_prefix
from backend.utils.validators import (
    is_within_next_seven_days,
    parse_iso_date,
    parse_iso_time,
    validate_text_length,
)


def serialize_appointment(appointment):
    return {
        "id": appointment.id,
        "doctor": {
            "id": appointment.doctor.id,
            "full_name": appointment.doctor.user.full_name,
            "department": appointment.doctor.department.name,
        },
        "patient": {
            "id": appointment.patient.id,
            "full_name": appointment.patient.user.full_name,
            "phone": appointment.patient.user.phone,
        },
        "appointment_date": appointment.appointment_date.isoformat(),
        "appointment_time": appointment.appointment_time.strftime("%H:%M"),
        "status": appointment.status,
        "reason": appointment.reason,
        "diagnosis": appointment.diagnosis,
        "prescription": appointment.prescription,
        "notes": appointment.notes,
        "created_at": appointment.created_at.isoformat(),
        "updated_at": appointment.updated_at.isoformat(),
    }


def serialize_slot(slot):
    return {
        "id": slot.id,
        "doctor_id": slot.doctor_id,
        "available_date": slot.available_date.isoformat(),
        "slot_time": slot.slot_time.strftime("%H:%M"),
        "is_booked": slot.is_booked,
    }


def get_available_slots_for_doctor(doctor_id, target_date=None):
    query = DoctorAvailability.query.filter_by(doctor_id=doctor_id, is_booked=False)

    if target_date:
        query = query.filter_by(available_date=target_date)
    else:
        today = date.today()
        week_end = today + timedelta(days=6)
        query = query.filter(
            DoctorAvailability.available_date >= today,
            DoctorAvailability.available_date <= week_end,
        )

    return [
        serialize_slot(slot)
        for slot in query.order_by(DoctorAvailability.available_date.asc(), DoctorAvailability.slot_time.asc()).all()
    ]


def get_slot(doctor_id, appointment_date, appointment_time):
    return DoctorAvailability.query.filter_by(
        doctor_id=doctor_id,
        available_date=appointment_date,
        slot_time=appointment_time,
    ).first()


def invalidate_appointment_cache():
    invalidate_prefix(current_app.config["REDIS_URL"], "admin_dashboard_stats")


def book_appointment(patient_user, doctor_id, appointment_date_text, appointment_time_text, reason=None):
    patient = patient_user.patient_profile
    doctor = db.session.get(DoctorProfile, doctor_id)

    if doctor is None or doctor.user.is_blacklisted or not doctor.is_active:
        return None, "Doctor not found."

    try:
        appointment_date = parse_iso_date(appointment_date_text)
        appointment_time = parse_iso_time(appointment_time_text)
    except ValueError:
        return None, "Please enter a valid date and time."

    if not is_within_next_seven_days(appointment_date):
        return None, "Appointments can only be booked for the next 7 days."

    slot = get_slot(doctor_id, appointment_date, appointment_time)
    if slot is None:
        return None, "This slot is not available."

    if slot.is_booked:
        return None, "This slot is already booked."

    double_booking = Appointment.query.filter_by(
        doctor_id=doctor_id,
        appointment_date=appointment_date,
        appointment_time=appointment_time,
        status="booked",
    ).first()
    if double_booking:
        return None, "This doctor already has an appointment at the selected time."

    reason_error = validate_text_length(reason, "Reason", 250)
    if reason_error:
        return None, reason_error

    appointment = Appointment(
        doctor=doctor,
        patient=patient,
        appointment_date=appointment_date,
        appointment_time=appointment_time,
        status="booked",
        reason=(reason or "").strip() or None,
    )
    slot.is_booked = True

    db.session.add(appointment)
    db.session.commit()
    invalidate_appointment_cache()
    return appointment, "Appointment booked successfully."


def change_appointment_slot(appointment, new_date_text, new_time_text):
    try:
        new_date = parse_iso_date(new_date_text)
        new_time = parse_iso_time(new_time_text)
    except ValueError:
        return False, "Please enter a valid date and time."

    if not is_within_next_seven_days(new_date):
        return False, "Appointments can only be booked for the next 7 days."

    if appointment.status != "booked":
        return False, "Only booked appointments can be rescheduled."

    if appointment.appointment_date == new_date and appointment.appointment_time == new_time:
        return False, "Please choose a different slot."

    old_slot = get_slot(appointment.doctor_id, appointment.appointment_date, appointment.appointment_time)
    new_slot = get_slot(appointment.doctor_id, new_date, new_time)

    if new_slot is None or new_slot.is_booked:
        return False, "The new slot is not available."

    double_booking = Appointment.query.filter_by(
        doctor_id=appointment.doctor_id,
        appointment_date=new_date,
        appointment_time=new_time,
        status="booked",
    ).first()
    if double_booking:
        return False, "This doctor already has an appointment at the selected time."

    if old_slot:
        old_slot.is_booked = False
    new_slot.is_booked = True
    appointment.appointment_date = new_date
    appointment.appointment_time = new_time

    db.session.commit()
    invalidate_appointment_cache()
    return True, "Appointment rescheduled successfully."


def cancel_appointment(appointment):
    if appointment.status != "booked":
        return False, "Only booked appointments can be cancelled."

    slot = get_slot(appointment.doctor_id, appointment.appointment_date, appointment.appointment_time)
    if slot:
        slot.is_booked = False

    appointment.status = "cancelled"
    db.session.commit()
    invalidate_appointment_cache()
    return True, "Appointment cancelled successfully."


def complete_appointment(appointment, diagnosis, prescription, notes):
    if appointment.status != "booked":
        return False, "Only booked appointments can be completed."

    diagnosis_error = validate_text_length(diagnosis, "Diagnosis", 500, required=True)
    if diagnosis_error:
        return False, diagnosis_error

    prescription_error = validate_text_length(prescription, "Prescription", 500, required=True)
    if prescription_error:
        return False, prescription_error

    notes_error = validate_text_length(notes, "Notes", 500)
    if notes_error:
        return False, notes_error

    appointment.status = "completed"
    appointment.diagnosis = (diagnosis or "").strip()
    appointment.prescription = (prescription or "").strip()
    appointment.notes = (notes or "").strip() or None
    db.session.commit()
    invalidate_appointment_cache()
    return True, "Appointment completed successfully."


def create_availability_slots(doctor, slots):
    created_slots = []
    skipped_slots = []

    for slot in slots:
        try:
            appointment_date = parse_iso_date(slot.get("available_date", ""))
            appointment_time = parse_iso_time(slot.get("slot_time", ""))
        except ValueError:
            skipped_slots.append(
                {
                    "available_date": slot.get("available_date"),
                    "slot_time": slot.get("slot_time"),
                    "reason": "Invalid date or time format.",
                }
            )
            continue

        if not is_within_next_seven_days(appointment_date):
            skipped_slots.append(
                {
                    "available_date": slot.get("available_date"),
                    "slot_time": slot.get("slot_time"),
                    "reason": "Date is outside the next 7 days.",
                }
            )
            continue

        existing_slot = get_slot(doctor.id, appointment_date, appointment_time)
        if existing_slot:
            skipped_slots.append(
                {
                    "available_date": slot.get("available_date"),
                    "slot_time": slot.get("slot_time"),
                    "reason": "Slot already exists.",
                }
            )
            continue

        new_slot = DoctorAvailability(
            doctor=doctor,
            available_date=appointment_date,
            slot_time=appointment_time,
            is_booked=False,
        )
        db.session.add(new_slot)
        created_slots.append(new_slot)

    db.session.commit()
    return created_slots, skipped_slots


def get_patient_history_for_doctor(doctor, patient_id):
    patient = db.session.get(PatientProfile, patient_id)
    if patient is None:
        return None, "Patient not found."

    assigned = Appointment.query.filter_by(doctor_id=doctor.id, patient_id=patient.id).first()
    if assigned is None:
        return None, "This patient is not assigned to the doctor."

    history = (
        Appointment.query.filter_by(patient_id=patient.id)
        .order_by(Appointment.appointment_date.desc(), Appointment.appointment_time.desc())
        .all()
    )
    return [serialize_appointment(item) for item in history], None
