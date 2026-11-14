import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models.notifications import Notification


class NotificationRepository:
    def __init__(
        self,
        session: AsyncSession,
    ) -> None:
        self.session = session

    async def get_notifications_by_recipient_id(
        self,
        recipient_id: uuid.UUID,
    ) -> list[Notification]:
        statement = (
            select(Notification)
            .where(
                Notification.recipient_id == recipient_id
            )
            .order_by(
                Notification.created_at.desc()
            )
        )

        result = await self.session.scalars(statement)

        return list(result.all())

    async def mark_notification_as_read(
        self,
        notification_id: uuid.UUID,
        recipient_id: uuid.UUID,
    ) -> Notification | None:
        statement = select(Notification).where(
            Notification.id == notification_id,
            Notification.recipient_id == recipient_id,
        )

        notification = await self.session.scalar(statement)

        if notification is None:
            return None

        notification.is_read = True

        await self.session.commit()

        return notification