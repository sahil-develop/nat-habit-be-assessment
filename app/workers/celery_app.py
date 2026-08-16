from celery import Celery

from app.core.config import settings

celery_app = Celery(
    "taskflow",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=["app.workers.tasks"],
)

celery_app.conf.beat_schedule = {
    "check-overdue-tasks": {
        "task": "app.workers.tasks.check_overdue_tasks",
        "schedule": 60.0,
    },
}
