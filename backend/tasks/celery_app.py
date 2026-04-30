from celery import Celery, Task

from backend.app import app as flask_app


class FlaskTask(Task):
    def __call__(self, *args, **kwargs):
        with flask_app.app_context():
            return self.run(*args, **kwargs)


celery_app = Celery(
    "hospital_management_system",
    broker=flask_app.config["CELERY_BROKER_URL"],
    backend=flask_app.config["CELERY_RESULT_BACKEND"],
)
celery_app.config_from_object(flask_app.config, namespace="CELERY")
celery_app.Task = FlaskTask

import backend.tasks.jobs  # noqa: E402,F401

