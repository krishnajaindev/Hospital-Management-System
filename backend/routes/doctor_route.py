from datetime import date, timedelta

from flask import Blueprint, g, jsonify, request

from backend.models import Appointment
from backend.services.admin_service import serialize_doctor
from backend.services.appointment_service import (
    cancel_appointment,
    complete_appointment,
    create_availability_slots,
    get_available_slots_for_doctor,
    get_patient_history_for_doctor,
    serialize_appointment,
)
from backend.utils.decorators import role_required
from backend.utils.validators import require_fields


doctor_bp = Blueprint("doctor", __name__, url_prefix="/api/doctor")


@doctor_bp.get("/dashboard")
@role_required("doctor")
def dashboard():
    doctor = g.current_user.doctor_profile
    today = date.today()
    week_end = today + timedelta(days=6)

    today_appointments = (
        Appointment.query.filter_by(doctor_id=doctor.id)
        .filter(Appointment.appointment_date == today)
        .order_by(Appointment.appointment_time.asc())
        .all()
    )
    week_appointments = (
        Appointment.query.filter_by(doctor_id=doctor.id)
        .filter(Appointment.appointment_date >= today, Appointment.appointment_date <= week_end)
        .order_by(Appointment.appointment_date.asc(), Appointment.appointment_time.asc())
        .all()
    )

    unique_patients = {}
    for appointment in week_appointments:
        unique_patients[appointment.patient.id] = {
            "id": appointment.patient.id,
            "full_name": appointment.patient.user.full_name,
            "phone": appointment.patient.user.phone,
            "email": appointment.patient.user.email,
        }

    return jsonify(
        {
            "doctor": serialize_doctor(doctor),
            "today_appointments": [serialize_appointment(item) for item in today_appointments],
            "week_appointments": [serialize_appointment(item) for item in week_appointments],
            "patients": list(unique_patients.values()),
            "availability": get_available_slots_for_doctor(doctor.id),
        }
    )


@doctor_bp.get("/appointments")
@role_required("doctor")
def appointments():
    doctor = g.current_user.doctor_profile
    status = request.args.get("status", "").strip().lower()
    query = Appointment.query.filter_by(doctor_id=doctor.id)

    if status:
        query = query.filter_by(status=status)

    appointments_list = query.order_by(Appointment.appointment_date.asc(), Appointment.appointment_time.asc()).all()
    return jsonify({"appointments": [serialize_appointment(item) for item in appointments_list]})


@doctor_bp.get("/availability")
@role_required("doctor")
def availability():
    doctor = g.current_user.doctor_profile
    return jsonify({"slots": get_available_slots_for_doctor(doctor.id)})


@doctor_bp.post("/availability")
@role_required("doctor")
def add_availability():
    doctor = g.current_user.doctor_profile
    data = request.get_json(silent=True) or {}
    slots = data.get("slots", [])

    if not slots:
        return jsonify({"message": "Please provide at least one slot."}), 400

    created_slots, skipped_slots = create_availability_slots(doctor, slots)
    return jsonify(
        {
            "message": "Availability processed successfully.",
            "created_slots": len(created_slots),
            "skipped_slots": skipped_slots,
        }
    )


@doctor_bp.post("/appointments/<int:appointment_id>/complete")
@role_required("doctor")
def complete(appointment_id):
    appointment = Appointment.query.get_or_404(appointment_id)
    if appointment.doctor.user_id != g.current_user.id:
        return jsonify({"message": "This appointment does not belong to this doctor."}), 403

    data = request.get_json(silent=True) or {}
    missing_fields = require_fields(data, ["diagnosis", "prescription"])
    if missing_fields:
        return jsonify({"message": f"Missing fields: {', '.join(missing_fields)}"}), 400

    success, message = complete_appointment(
        appointment,
        data.get("diagnosis"),
        data.get("prescription"),
        data.get("notes"),
    )
    if not success:
        return jsonify({"message": message}), 400

    return jsonify({"message": message, "appointment": serialize_appointment(appointment)})


@doctor_bp.post("/appointments/<int:appointment_id>/cancel")
@role_required("doctor")
def cancel(appointment_id):
    appointment = Appointment.query.get_or_404(appointment_id)
    if appointment.doctor.user_id != g.current_user.id:
        return jsonify({"message": "This appointment does not belong to this doctor."}), 403

    success, message = cancel_appointment(appointment)
    if not success:
        return jsonify({"message": message}), 400

    return jsonify({"message": message, "appointment": serialize_appointment(appointment)})


@doctor_bp.get("/patients/<int:patient_id>/history")
@role_required("doctor")
def patient_history(patient_id):
    doctor = g.current_user.doctor_profile
    history, message = get_patient_history_for_doctor(doctor, patient_id)
    if history is None:
        return jsonify({"message": message}), 404

    return jsonify({"history": history})
