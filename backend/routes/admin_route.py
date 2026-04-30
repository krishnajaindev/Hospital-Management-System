from flask import Blueprint, current_app, jsonify, request

from backend.models import Appointment, DoctorProfile, User
from backend.services.admin_service import (
    create_doctor,
    delete_doctor,
    get_dashboard_stats_with_cache,
    get_departments_with_cache,
    list_admin_doctors,
    list_patients,
    serialize_doctor,
    update_doctor,
)
from backend.services.appointment_service import serialize_appointment
from backend.services.cache_service import invalidate_prefix
from backend.utils.decorators import role_required
from backend.utils.validators import require_fields


admin_bp = Blueprint("admin", __name__, url_prefix="/api/admin")


@admin_bp.get("/dashboard")
@role_required("admin")
def dashboard():
    stats = get_dashboard_stats_with_cache(current_app.config)
    return jsonify({"stats": stats})


@admin_bp.get("/departments")
@role_required("admin")
def departments():
    return jsonify({"departments": get_departments_with_cache(current_app.config)})


@admin_bp.get("/doctors")
@role_required("admin")
def doctors():
    search = request.args.get("search", "")
    department_id = request.args.get("department_id", type=int)
    doctors_list = list_admin_doctors(search, department_id)
    return jsonify({"doctors": doctors_list})


@admin_bp.post("/doctors")
@role_required("admin")
def create_doctor_route():
    data = request.get_json(silent=True) or {}
    missing_fields = require_fields(data, ["full_name", "username", "password", "department_id"])
    if missing_fields:
        return jsonify({"message": f"Missing fields: {', '.join(missing_fields)}"}), 400

    doctor, message = create_doctor(data)
    if doctor is None:
        return jsonify({"message": message}), 400

    invalidate_prefix(current_app.config["REDIS_URL"], "doctor_list")
    invalidate_prefix(current_app.config["REDIS_URL"], "admin_dashboard_stats")
    invalidate_prefix(current_app.config["REDIS_URL"], "department_list")
    return jsonify({"message": message, "doctor": serialize_doctor(doctor)}), 201


@admin_bp.put("/doctors/<int:doctor_id>")
@role_required("admin")
def update_doctor_route(doctor_id):
    doctor = DoctorProfile.query.get_or_404(doctor_id)
    data = request.get_json(silent=True) or {}

    success, message = update_doctor(doctor, data)
    if not success:
        return jsonify({"message": message}), 400

    invalidate_prefix(current_app.config["REDIS_URL"], "doctor_list")
    invalidate_prefix(current_app.config["REDIS_URL"], "department_list")
    return jsonify({"message": message, "doctor": serialize_doctor(doctor)})


@admin_bp.delete("/doctors/<int:doctor_id>")
@role_required("admin")
def delete_doctor_route(doctor_id):
    doctor = DoctorProfile.query.get_or_404(doctor_id)
    success, message = delete_doctor(doctor)
    if not success:
        return jsonify({"message": message}), 400

    invalidate_prefix(current_app.config["REDIS_URL"], "doctor_list")
    invalidate_prefix(current_app.config["REDIS_URL"], "admin_dashboard_stats")
    invalidate_prefix(current_app.config["REDIS_URL"], "department_list")
    return jsonify({"message": message})


@admin_bp.get("/patients")
@role_required("admin")
def patients():
    search = request.args.get("search", "")
    return jsonify({"patients": list_patients(search)})


@admin_bp.get("/appointments")
@role_required("admin")
def appointments():
    status = request.args.get("status", "").strip().lower()
    query = Appointment.query
    if status:
        query = query.filter_by(status=status)

    appointments_list = query.order_by(Appointment.appointment_date.desc(), Appointment.appointment_time.desc()).all()
    return jsonify({"appointments": [serialize_appointment(item) for item in appointments_list]})


@admin_bp.post("/blacklist/<int:user_id>")
@role_required("admin")
def blacklist_user(user_id):
    from backend.extensions import db

    user = User.query.get_or_404(user_id)
    user.is_blacklisted = True
    db.session.commit()

    invalidate_prefix(current_app.config["REDIS_URL"], "doctor_list")
    invalidate_prefix(current_app.config["REDIS_URL"], "admin_dashboard_stats")
    invalidate_prefix(current_app.config["REDIS_URL"], "department_list")
    return jsonify({"message": "User blacklisted successfully."})


@admin_bp.post("/unblacklist/<int:user_id>")
@role_required("admin")
def unblacklist_user(user_id):
    from backend.extensions import db

    user = User.query.get_or_404(user_id)
    user.is_blacklisted = False
    db.session.commit()

    invalidate_prefix(current_app.config["REDIS_URL"], "doctor_list")
    invalidate_prefix(current_app.config["REDIS_URL"], "department_list")
    return jsonify({"message": "User removed from blacklist successfully."})
