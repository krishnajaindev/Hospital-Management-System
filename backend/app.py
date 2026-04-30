import sys
from datetime import date, timedelta
from pathlib import Path

from flask import Flask, jsonify

if __package__ in (None, ""):
    project_root = Path(__file__).resolve().parent.parent
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))

from backend.config import Config
from backend.extensions import cors, db, jwt
from backend.models import Appointment, Department, DoctorAvailability, DoctorProfile, PatientProfile, User
from backend.routes import admin_bp, auth_bp, doctor_bp, patient_bp, web_bp
from backend.services.cache_service import get_redis_client
from backend.utils.validators import parse_iso_time


def create_app():
    app = Flask(__name__, template_folder="templates")
    app.config.from_object(Config)

    db.init_app(app)
    jwt.init_app(app)
    cors.init_app(app, resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}})

    register_blueprints(app)
    register_error_handlers(app)
    register_jwt_handlers()

    with app.app_context():
        Path(app.config["DATA_DIR"]).mkdir(parents=True, exist_ok=True)
        Path(app.config["EXPORT_DIR"]).mkdir(parents=True, exist_ok=True)
        db.create_all()
        seed_database()

    return app


def register_blueprints(app):
    app.register_blueprint(web_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(doctor_bp)
    app.register_blueprint(patient_bp)

    @app.get("/api/health")
    def health():
        redis_client = get_redis_client(app.config["REDIS_URL"])
        redis_status = "disconnected"
        if redis_client is not None:
            try:
                redis_status = "connected" if redis_client.ping() else "disconnected"
            except Exception:
                redis_status = "disconnected"

        return jsonify(
            {
                "message": "Hospital Management System API is running.",
                "redis": redis_status,
            }
        )


def register_error_handlers(app):
    @app.errorhandler(404)
    def not_found(_error):
        return jsonify({"message": "Resource not found."}), 404

    @app.errorhandler(500)
    def internal_server_error(_error):
        return jsonify({"message": "Internal server error."}), 500


def register_jwt_handlers():
    @jwt.user_lookup_loader
    def user_lookup_callback(_jwt_header, jwt_data):
        identity = int(jwt_data["sub"])
        return db.session.get(User, identity)

    @jwt.expired_token_loader
    def expired_token_callback(_jwt_header, _jwt_payload):
        return jsonify({"message": "Token has expired."}), 401

    @jwt.invalid_token_loader
    def invalid_token_callback(_error):
        return jsonify({"message": "Invalid token."}), 401

    @jwt.unauthorized_loader
    def missing_token_callback(_error):
        return jsonify({"message": "Authorization token is missing."}), 401


def seed_database():
    departments = {
        "Cardiology": "Heart and blood vessel care.",
        "Dermatology": "Skin, hair, and nail care.",
        "Neurology": "Brain and nervous system care.",
        "Orthopedics": "Bone and joint care.",
    }

    for name, description in departments.items():
        if Department.query.filter_by(name=name).first() is None:
            db.session.add(Department(name=name, description=description))
    db.session.commit()

    if User.query.filter_by(username="admin").first() is None:
        admin = User(
            username="admin",
            full_name="System Admin",
            email="admin@hospital.com",
            phone="9999999999",
            role="admin",
        )
        admin.set_password("admin123")
        db.session.add(admin)

    if User.query.filter_by(username="doctor1").first() is None:
        cardiology = Department.query.filter_by(name="Cardiology").first()
        doctor_user = User(
            username="doctor1",
            full_name="Dr. Meera Shah",
            email="doctor1@hospital.com",
            phone="8888888888",
            role="doctor",
        )
        doctor_user.set_password("doctor123")
        doctor_user.doctor_profile = DoctorProfile(
            department=cardiology,
            qualification="MD",
            room_number="A-101",
            experience_years=8,
            bio="Specialist in preventive heart care.",
            is_active=True,
        )
        db.session.add(doctor_user)

    if User.query.filter_by(username="doctor2").first() is None:
        neurology = Department.query.filter_by(name="Neurology").first()
        doctor_user = User(
            username="doctor2",
            full_name="Dr. Arjun Rao",
            email="doctor2@hospital.com",
            phone="7777777777",
            role="doctor",
        )
        doctor_user.set_password("doctor123")
        doctor_user.doctor_profile = DoctorProfile(
            department=neurology,
            qualification="DM",
            room_number="B-202",
            experience_years=11,
            bio="Focused on headache and stroke management.",
            is_active=True,
        )
        db.session.add(doctor_user)

    if User.query.filter_by(username="patient1").first() is None:
        patient_user = User(
            username="patient1",
            full_name="Rahul Verma",
            email="patient1@hospital.com",
            phone="6666666666",
            role="patient",
        )
        patient_user.set_password("patient123")
        patient_user.patient_profile = PatientProfile(age=29, gender="Male", address="Pune")
        db.session.add(patient_user)

    db.session.commit()

    doctor = User.query.filter_by(username="doctor1").first().doctor_profile
    patient = User.query.filter_by(username="patient1").first().patient_profile

    sample_slots = [
        (date.today() + timedelta(days=1), "10:00"),
        (date.today() + timedelta(days=1), "11:00"),
        (date.today() + timedelta(days=2), "10:30"),
        (date.today() + timedelta(days=3), "12:00"),
    ]

    existing_slot_keys = {
        (item.available_date, item.slot_time)
        for item in DoctorAvailability.query.filter_by(doctor_id=doctor.id).all()
    }

    for slot_date, slot_time in sample_slots:
        parsed_time = parse_iso_time(slot_time)
        slot_key = (slot_date, parsed_time)
        if slot_key not in existing_slot_keys:
            db.session.add(
                DoctorAvailability(
                    doctor=doctor,
                    available_date=slot_date,
                    slot_time=parsed_time,
                    is_booked=False,
                )
            )
            existing_slot_keys.add(slot_key)

    db.session.commit()

    booked_slot_time = parse_iso_time("10:00")
    sample_appointment = Appointment.query.filter_by(
        doctor_id=doctor.id,
        patient_id=patient.id,
        appointment_date=date.today() + timedelta(days=1),
        appointment_time=booked_slot_time,
    ).first()
    if sample_appointment is None:
        slot = DoctorAvailability.query.filter_by(
            doctor_id=doctor.id,
            available_date=date.today() + timedelta(days=1),
            slot_time=booked_slot_time,
        ).first()
        if slot:
            slot.is_booked = True
        db.session.add(
            Appointment(
                doctor=doctor,
                patient=patient,
                appointment_date=date.today() + timedelta(days=1),
                appointment_time=booked_slot_time,
                status="booked",
                reason="Follow-up consultation",
            )
        )
        db.session.commit()


app = create_app()


if __name__ == "__main__":
    app.run(debug=app.config["APP_DEBUG"])
