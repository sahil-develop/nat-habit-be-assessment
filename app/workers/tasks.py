from datetime import datetime, timezone

from app.db.models import Notification, NotificationType, Task, TaskStatus
from app.db.sync_database import get_sync_db
from app.workers.celery_app import celery_app


@celery_app.task(name="app.workers.tasks.create_reassignment_notification")
def create_reassignment_notification(task_id: int, assignee_id: int) -> None:
    db = get_sync_db()
    try:
        task = db.get(Task, task_id)
        if task is None:
            return

        notification = Notification(
            user_id=assignee_id,
            task_id=task.id,
            type=NotificationType.task_reassigned,
            message=f"You have been assigned to task '{task.title}'",
        )
        db.add(notification)
        db.commit()
    finally:
        db.close()


@celery_app.task(name="app.workers.tasks.check_overdue_tasks")
def check_overdue_tasks() -> int:
    db = get_sync_db()
    try:
        now = datetime.now(timezone.utc)
        overdue_tasks = (
            db.query(Task)
            .filter(
                Task.due_date < now,
                Task.status != TaskStatus.done,
                Task.overdue_notified_at.is_(None),
                Task.assignee_id.is_not(None),
            )
            .all()
        )

        for task in overdue_tasks:
            notification = Notification(
                user_id=task.assignee_id,
                task_id=task.id,
                type=NotificationType.task_overdue,
                message=f"Task '{task.title}' is overdue",
            )
            db.add(notification)
            task.overdue_notified_at = now

        db.commit()
        return len(overdue_tasks)
    finally:
        db.close()
