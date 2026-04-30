import os
from pathlib import Path

from celery.schedules import crontab


class Config:
    BASE_DIR = Path(__file__).resolve().parent.parent
    BACKEND_DIR = BASE_DIR / "backend"
    DATA_DIR = Path(os.getenv("HMS_DATA_DIR", str(BASE_DIR)))
    DATABASE_PATH = DATA_DIR / "hospital.db"
    EXPORT_DIR = Path(os.getenv("HMS_EXPORT_DIR", str(BACKEND_DIR / "exports")))

    SECRET_KEY = os.getenv("SECRET_KEY", "hospital-secret-key-for-demo-app-2026")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "hospital-jwt-secret-key-for-demo-app-2026")
    APP_DEBUG = os.getenv("APP_DEBUG", "false").lower() == "true"

    SQLALCHEMY_DATABASE_URI = f"sqlite:///{DATABASE_PATH.as_posix()}"
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    CACHE_DEFAULT_TIMEOUT = int(os.getenv("CACHE_DEFAULT_TIMEOUT", "300"))

    FRONTEND_DEV_URL = os.getenv("FRONTEND_DEV_URL", "http://localhost:5173")
    CORS_ORIGINS = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5000",
        "http://127.0.0.1:5000",
    ]

    CELERY_BROKER_URL = REDIS_URL
    CELERY_RESULT_BACKEND = REDIS_URL
    CELERY_TIMEZONE = "Asia/Kolkata"
    CELERY_TASK_IGNORE_RESULT = False
    CELERY_BEAT_SCHEDULE = {
        "daily-patient-reminder": {
            "task": "backend.tasks.jobs.send_daily_reminders",
            "schedule": crontab(hour=8, minute=0),
        },
        "monthly-doctor-report": {
            "task": "backend.tasks.jobs.generate_monthly_doctor_reports",
            "schedule": crontab(day_of_month=1, hour=9, minute=0),
        },
    }
