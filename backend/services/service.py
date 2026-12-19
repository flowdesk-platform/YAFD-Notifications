import uuid

from backend.models.notifications import Notification
from backend.repositories.notifications import NotificationRepository


class NotificationService:
    def __init__(self, repository: NotificationRepository):
        self.repository = repository

    async def get_notifications_by_recipient_id(
        self, recipient_id: uuid.UUID
    ) -> list[Notification]:
        return await self.repository.get_notifications_by_recipient_id(recipient_id)

    async def mark_notification_as_read(
        self, notification_id: uuid.UUID, recipient_id: uuid.UUID
    ) -> Notification | None:
        return await self.repository.mark_notification_as_read(
            notification_id=notification_id, recipient_id=recipient_id
        )
