import datetime
import uuid

from pydantic import BaseModel, ConfigDict, Field

from backend.models.notifications import NotificationType


class NotificationSchema(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
    )

    id: uuid.UUID = Field(
        ...,
        description="Notification ID",
    )
    recipient_id: uuid.UUID = Field(
        ...,
        description="Notification recipient ID",
    )
    ticket_id: uuid.UUID | None = Field(
        default=None,
        description="Related ticket ID",
    )
    type: NotificationType = Field(
        ...,
        description="Notification type",
    )
    title: str = Field(
        ...,
        description="Notification title",
    )
    message: str = Field(
        ...,
        description="Notification message",
    )
    is_read: bool = Field(
        ...,
        description="Notification read status",
    )
    created_at: datetime.datetime = Field(
        ...,
        description="Notification creation timestamp",
    )


class NotificationUpdateSchema(BaseModel):
    is_read: bool = Field(
        ...,
        description="Notification read status",
    )
