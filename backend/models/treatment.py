from datetime import datetime

from backend.extensions import db


class DoctorAvailability(db.Model):
    __tablename__ = "doctor_availability"

    id = db.Column(db.Integer, primary_key=True)
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctor_profiles.id"), nullable=False)
    available_date = db.Column(db.Date, nullable=False)
    slot_time = db.Column(db.Time, nullable=False)
    is_booked = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    doctor = db.relationship("DoctorProfile", back_populates="availability_slots")

    __table_args__ = (
        db.UniqueConstraint("doctor_id", "available_date", "slot_time", name="uq_slot"),
    )

