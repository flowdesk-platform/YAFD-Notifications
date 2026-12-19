import os
import uuid

import pytest
from backend.infrastructure.database.session import AsyncSessionLocal
from backend.main import app
from backend.models.notifications import Notification, NotificationType
from backend.repositories.notifications import NotificationRepository
from backend.schemas.messages import CreateNotificationMessage
from backend.worker import create_notification
from fastapi.testclient import TestClient
from sqlalchemy import delete, select

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        os.environ.get("YAFD_INTEGRATION_TESTS") != "1",
        reason="requires explicit isolated test database opt-in",
    ),
]


def test_readiness_queries_database() -> None:
    with TestClient(app) as client:
        response = client.get("/ready")
    assert response.status_code == 200
    assert response.json()["service"] == "notifications"


@pytest.mark.asyncio
async def test_consumer_duplicate_does_not_duplicate_notification() -> None:
    message = CreateNotificationMessage(
        event_id=uuid.uuid4(),
        user_id=uuid.uuid4(),
        ticket_id=uuid.uuid4(),
        type=NotificationType.TICKET_CREATED,
        title="Integration test",
        message="Duplicate delivery",
    )
    try:
        await create_notification(message)
        await create_notification(message)
        async with AsyncSessionLocal() as session:
            rows = list(
                await session.scalars(
                    select(Notification).where(Notification.source_event_id == message.event_id)
                )
            )
        assert len(rows) == 1
        assert rows[0].recipient_id == message.user_id
        assert rows[0].ticket_id == message.ticket_id
    finally:
        async with AsyncSessionLocal() as session:
            await session.execute(
                delete(Notification).where(Notification.source_event_id == message.event_id)
            )
            await session.commit()


@pytest.mark.asyncio
async def test_mark_as_read_cannot_cross_recipient_boundary() -> None:
    owner_id, attacker_id = uuid.uuid4(), uuid.uuid4()
    notification = Notification(
        recipient_id=owner_id,
        source_event_id=uuid.uuid4(),
        ticket_id=uuid.uuid4(),
        type=NotificationType.TICKET_CREATED,
        title="Private notification",
        message="Only the recipient may mutate this row",
    )
    async with AsyncSessionLocal() as session:
        session.add(notification)
        await session.commit()
        notification_id = notification.id
    try:
        async with AsyncSessionLocal() as session:
            result = await NotificationRepository(session).mark_notification_as_read(
                notification_id,
                attacker_id,
            )
            assert result is None
        async with AsyncSessionLocal() as session:
            stored = await session.get(Notification, notification_id)
            assert stored is not None
            assert stored.recipient_id == owner_id
            assert not stored.is_read
    finally:
        async with AsyncSessionLocal() as session:
            await session.execute(delete(Notification).where(Notification.id == notification_id))
            await session.commit()
