import asyncio

from faststream import AckPolicy, FastStream
from sqlalchemy.dialects.postgresql import insert

from backend.infrastructure.broker.queues import (
    NOTIFICATION_CREATE,
)
from backend.infrastructure.broker.rabbit import broker
from backend.infrastructure.database.session import (
    AsyncSessionLocal,
)
from backend.models.notifications import Notification
from backend.schemas.messages import (
    CreateNotificationMessage,
)

faststream = FastStream(broker)


@broker.subscriber(
    NOTIFICATION_CREATE,
    ack_policy=AckPolicy.NACK_ON_ERROR,
)
async def create_notification(
    message: CreateNotificationMessage,
) -> None:
    statement = (
        insert(Notification)
        .values(
            source_event_id=message.event_id,
            recipient_id=message.user_id,
            ticket_id=message.ticket_id,
            type=message.type,
            title=message.title,
            message=message.message,
        )
        .on_conflict_do_nothing(
            constraint=("uq_notification_event_recipient_type"),
        )
    )

    async with AsyncSessionLocal() as session:
        try:
            await session.execute(statement)
            await session.commit()
        except Exception:
            await session.rollback()
            raise


if __name__ == "__main__":
    asyncio.run(faststream.run())
