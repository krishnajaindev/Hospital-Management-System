from datetime import datetime, timedelta

from flask import Blueprint, current_app, g, jsonify, request, send_file

from backend.extensions import db
from backend.models import Appointment, ExportJob, User
from backend.services.admin_service import (
    get_departments_with_cache,
    get_doctors_with_cache,
    serialize_patient,
)
from backend.services.appointment_service import (
    book_appointment,
    cancel_appointment,
    change_appointment_slot,
    get_available_slots_for_doctor,
    serialize_appointment,
)
from backend.utils.decorators import role_required
from backend.utils.validators import (
    clean_text,
    is_valid_email,
    normalize_phone,
    parse_optional_int,
    validate_full_name,
    validate_gender,
    validate_phone,
    validate_text_length,
)


patient_bp = Blueprint("patient", __name__, url_prefix="/api/patient")


def sync_export_job(job):
    if job.status in ["completed", "failed"]:
        return job

    if not job.task_id:
        return job

    from backend.tasks.celery_app import celery_app
    from backend.tasks.jobs import export_patient_history_csv

    task_result = celery_app.AsyncResult(job.task_id)
    task_state = task_result.state

    if task_state == "FAILURE":
        job.status = "failed"
        job.message = "Export failed while running in the background."
        job.completed_at = datetime.utcnow()
        db.session.commit()
        return job

    if task_state in ["STARTED", "RETRY"]:
        if job.status != "processing":
            job.status = "processing"
            job.message = "Export is being prepared."
            db.session.commit()
        return job

    # If the task is still pending for too long, complete it in-process so the user
    # does not wait forever when a Celery worker is not running.
    if task_state == "PENDING" and job.created_at <= datetime.utcnow() - timedelta(seconds=15):
        export_patient_history_csv.run(job.id)
        db.session.refresh(job)
        return job

    return job


@patient_bp.get("/dashboard")
@role_required("patient")
def dashboard():
    patient = g.current_user.patient_profile
    upcoming = (
        Appointment.query.filter_by(patient_id=patient.id, status="booked")
        .order_by(Appointment.appointment_date.asc(), Appointment.appointment_time.asc())
        .all()
    )
    history = (
        Appointment.query.filter_by(patient_id=patient.id)
        .filter(Appointment.status.in_(["completed", "cancelled"]))
        .order_by(Appointment.appointment_date.desc(), Appointment.appointment_time.desc())
        .all()
    )

    return jsonify(
        {
            "profile": serialize_patient(patient),
            "departments": get_departments_with_cache(current_app.config),
            "upcoming_appointments": [serialize_appointment(item) for item in upcoming],
            "history": [serialize_appointment(item) for item in history],
        }
    )


@patient_bp.put("/profile")
@role_required("patient")
def update_profile():
    patient = g.current_user.patient_profile
    data = request.get_json(silent=True) or {}

    if str(data.get("full_name", "")).strip():
        full_name = clean_text(data.get("full_name"))
        name_error = validate_full_name(full_name)
        if name_error:
            return jsonify({"message": name_error}), 400
        g.current_user.full_name = full_name
    if "email" in data:
        email = clean_text(data.get("email")).lower() or None
        if email and User.query.filter(User.email == email, User.id != g.current_user.id).first():
            return jsonify({"message": "Email already exists."}), 400
        if not is_valid_email(email):
            return jsonify({"message": "Please enter a valid email address."}), 400
        g.current_user.email = email
    if "phone" in data:
        raw_phone = data.get("phone")
        phone = normalize_phone(raw_phone)
        phone_error = validate_phone(raw_phone)
        if phone_error:
            return jsonify({"message": phone_error}), 400
        g.current_user.phone = phone
    if "age" in data:
        age, age_error = parse_optional_int(data.get("age"), "Age", min_value=0, max_value=120)
        if age_error:
            return jsonify({"message": age_error}), 400
        patient.age = age
    if "gender" in data:
        gender = clean_text(data.get("gender")) or None
        gender_error = validate_gender(gender)
        if gender_error:
            return jsonify({"message": gender_error}), 400
        patient.gender = gender
    if "address" in data:
        address = clean_text(data.get("address")) or None
        address_error = validate_text_length(address, "Address", 250)
        if address_error:
            return jsonify({"message": address_error}), 400
        patient.address = address

    db.session.commit()
    return jsonify({"message": "Profile updated successfully.", "profile": serialize_patient(patient)})


@patient_bp.get("/departments")
@role_required("patient")
def departments():
    return jsonify({"departments": get_departments_with_cache(current_app.config)})


@patient_bp.get("/doctors")
@role_required("patient")
def doctors():
    search = request.args.get("search", "")
    department_id = request.args.get("department_id", type=int)
    doctors_list = get_doctors_with_cache(current_app.config, search, department_id)
    return jsonify({"doctors": doctors_list})


@patient_bp.get("/doctor-slots/<int:doctor_id>")
@role_required("patient")
def doctor_slots(doctor_id):
    target_date = request.args.get("date")
    if target_date:
        from backend.utils.validators import parse_iso_date

        try:
            slots = get_available_slots_for_doctor(doctor_id, parse_iso_date(target_date))
        except ValueError:
            return jsonify({"message": "Please enter a valid date."}), 400
    else:
        slots = get_available_slots_for_doctor(doctor_id)
    return jsonify({"slots": slots})


@patient_bp.post("/appointments")
@role_required("patient")
def create_appointment():
    data = request.get_json(silent=True) or {}
    required_fields = ["doctor_id", "appointment_date", "appointment_time"]
    missing = [field for field in required_fields if not data.get(field)]
    if missing:
        return jsonify({"message": f"Missing fields: {', '.join(missing)}"}), 400

    appointment, message = book_appointment(
        g.current_user,
        data.get("doctor_id"),
        data.get("appointment_date"),
        data.get("appointment_time"),
        data.get("reason"),
    )
    if appointment is None:
        return jsonify({"message": message}), 400

    return jsonify({"message": message, "appointment": serialize_appointment(appointment)}), 201


@patient_bp.put("/appointments/<int:appointment_id>/reschedule")
@role_required("patient")
def reschedule(appointment_id):
    appointment = Appointment.query.get_or_404(appointment_id)
    if appointment.patient.user_id != g.current_user.id:
        return jsonify({"message": "This appointment does not belong to you."}), 403

    data = request.get_json(silent=True) or {}
    if not data.get("appointment_date") or not data.get("appointment_time"):
        return jsonify({"message": "New date and time are required."}), 400

    success, message = change_appointment_slot(
        appointment,
        data.get("appointment_date"),
        data.get("appointment_time"),
    )
    if not success:
        return jsonify({"message": message}), 400

    return jsonify({"message": message, "appointment": serialize_appointment(appointment)})


@patient_bp.post("/appointments/<int:appointment_id>/cancel")
@role_required("patient")
def cancel(appointment_id):
    appointment = Appointment.query.get_or_404(appointment_id)
    if appointment.patient.user_id != g.current_user.id:
        return jsonify({"message": "This appointment does not belong to you."}), 403

    success, message = cancel_appointment(appointment)
    if not success:
        return jsonify({"message": message}), 400

    return jsonify({"message": message, "appointment": serialize_appointment(appointment)})


@patient_bp.get("/history")
@role_required("patient")
def history():
    patient = g.current_user.patient_profile
    history_records = (
        Appointment.query.filter_by(patient_id=patient.id)
        .order_by(Appointment.appointment_date.desc(), Appointment.appointment_time.desc())
        .all()
    )
    return jsonify({"history": [serialize_appointment(item) for item in history_records]})


@patient_bp.post("/exports")
@role_required("patient")
def create_export():
    export_job = ExportJob(user_id=g.current_user.id, status="pending", message="Export is queued.")
    db.session.add(export_job)
    db.session.commit()

    try:
        from backend.tasks.jobs import export_patient_history_csv

        task = export_patient_history_csv.delay(export_job.id)
        export_job.task_id = task.id
        export_job.message = "Export is queued."
    except Exception as error:
        export_job.status = "failed"
        export_job.message = f"Export could not be queued: {error}"

    db.session.commit()
    return jsonify({"message": export_job.message, "job_id": export_job.id}), 202


@patient_bp.get("/exports")
@role_required("patient")
def list_exports():
    jobs = (
        ExportJob.query.filter_by(user_id=g.current_user.id)
        .order_by(ExportJob.created_at.desc())
        .all()
    )

    for job in jobs:
        sync_export_job(job)

    result = []
    for job in jobs:
        result.append(
            {
                "id": job.id,
                "status": job.status,
                "file_name": job.file_name,
                "message": job.message,
                "created_at": job.created_at.isoformat(),
                "completed_at": job.completed_at.isoformat() if job.completed_at else None,
            }
        )
    return jsonify({"jobs": result})


@patient_bp.get("/exports/<int:job_id>/download")
@role_required("patient")
def download_export(job_id):
    job = ExportJob.query.get_or_404(job_id)
    if job.user_id != g.current_user.id:
        return jsonify({"message": "This export does not belong to you."}), 403

    if job.status != "completed" or not job.file_path:
        return jsonify({"message": "Export file is not ready yet."}), 400

    return send_file(job.file_path, as_attachment=True, download_name=job.file_name)
