import csv
from datetime import date, datetime, timedelta
from pathlib import Path

from backend.extensions import db
from backend.models import Appointment, ExportJob
from backend.tasks.celery_app import celery_app, flask_app


@celery_app.task
def send_daily_reminders():
    today = date.today()
    appointments = (
        Appointment.query.filter_by(appointment_date=today, status="booked")
        .order_by(Appointment.appointment_time.asc())
        .all()
    )

    reminder_lines = []
    for appointment in appointments:
        reminder_lines.append(
            f"Reminder for {appointment.patient.user.full_name}: visit {appointment.doctor.user.full_name} at {appointment.appointment_time.strftime('%H:%M')}."
        )

    export_dir = Path(flask_app.config["EXPORT_DIR"])
    export_dir.mkdir(parents=True, exist_ok=True)
    reminder_file = export_dir / f"daily_reminders_{today.isoformat()}.txt"
    reminder_file.write_text("\n".join(reminder_lines) or "No reminders for today.", encoding="utf-8")

    return {"message": "Daily reminders created.", "count": len(reminder_lines), "file": reminder_file.name}


@celery_app.task
def generate_monthly_doctor_reports():
    today = date.today()
    first_day_of_current_month = today.replace(day=1)
    last_day_of_previous_month = first_day_of_current_month - timedelta(days=1)
    first_day_of_previous_month = last_day_of_previous_month.replace(day=1)

    appointments = (
        Appointment.query.filter(
            Appointment.status == "completed",
            Appointment.appointment_date >= first_day_of_previous_month,
            Appointment.appointment_date <= last_day_of_previous_month,
        )
        .order_by(Appointment.doctor_id.asc(), Appointment.appointment_date.asc())
        .all()
    )

    grouped_data = {}
    for appointment in appointments:
        grouped_data.setdefault(appointment.doctor_id, []).append(appointment)

    export_dir = Path(flask_app.config["EXPORT_DIR"])
    export_dir.mkdir(parents=True, exist_ok=True)
    created_files = []

    for doctor_id, items in grouped_data.items():
        doctor_name = items[0].doctor.user.full_name
        month_label = first_day_of_previous_month.strftime("%B %Y")
        rows = []
        for item in items:
            rows.append(
                "<tr>"
                f"<td>{item.appointment_date.isoformat()}</td>"
                f"<td>{item.patient.user.full_name}</td>"
                f"<td>{item.diagnosis or '-'}</td>"
                f"<td>{item.prescription or '-'}</td>"
                "</tr>"
            )

        report_html = (
            "<html><body>"
            f"<h2>Monthly Doctor Report - {doctor_name}</h2>"
            f"<p>Month: {month_label}</p>"
            f"<p>Total completed appointments: {len(items)}</p>"
            "<table border='1' cellspacing='0' cellpadding='6'>"
            "<tr><th>Date</th><th>Patient</th><th>Diagnosis</th><th>Prescription</th></tr>"
            + "".join(rows)
            + "</table></body></html>"
        )

        file_name = f"doctor_report_{doctor_id}_{first_day_of_previous_month.strftime('%Y_%m')}.html"
        file_path = export_dir / file_name
        file_path.write_text(report_html, encoding="utf-8")
        created_files.append(file_name)

    return {"message": "Monthly doctor reports created.", "files": created_files}


@celery_app.task
def export_patient_history_csv(export_job_id):
    job = db.session.get(ExportJob, export_job_id)
    if job is None:
        return {"message": "Export job not found."}

    try:
        appointments = (
            Appointment.query.filter_by(patient_id=job.user.patient_profile.id)
            .order_by(Appointment.appointment_date.desc(), Appointment.appointment_time.desc())
            .all()
        )

        export_dir = Path(flask_app.config["EXPORT_DIR"])
        export_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        file_name = f"patient_history_{job.user.username}_{timestamp}.csv"
        file_path = export_dir / file_name

        with file_path.open("w", newline="", encoding="utf-8") as file_handle:
            writer = csv.writer(file_handle)
            writer.writerow(
                [
                    "patient_name",
                    "doctor_name",
                    "department",
                    "appointment_date",
                    "appointment_time",
                    "status",
                    "diagnosis",
                    "prescription",
                    "notes",
                ]
            )
            for appointment in appointments:
                writer.writerow(
                    [
                        appointment.patient.user.full_name,
                        appointment.doctor.user.full_name,
                        appointment.doctor.department.name,
                        appointment.appointment_date.isoformat(),
                        appointment.appointment_time.strftime("%H:%M"),
                        appointment.status,
                        appointment.diagnosis or "",
                        appointment.prescription or "",
                        appointment.notes or "",
                    ]
                )

        job.status = "completed"
        job.file_name = file_name
        job.file_path = str(file_path)
        job.message = "Export is ready for download."
        job.completed_at = datetime.utcnow()
        db.session.commit()
        return {"message": "Export created successfully.", "file_name": file_name}
    except Exception as error:  # pragma: no cover
        job.status = "failed"
        job.message = f"Export failed: {error}"
        db.session.commit()
        return {"message": job.message}
