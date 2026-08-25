from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.db.models import NotificationType


class NotificationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    task_id: int | None
    type: NotificationType
    message: str
    created_at: datetime
