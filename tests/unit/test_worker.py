import uuid
from unittest.mock import AsyncMock

import pytest
from backend.models.notifications import NotificationType
from backend.schemas.messages import CreateNotificationMessage
from backend.worker import create_notification


class FailingSession:
    def __init__(self) -> None:
        self.execute = AsyncMock(side_effect=RuntimeError("database unavailable"))
        self.commit = AsyncMock()
        self.rollback = AsyncMock()

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False


@pytest.mark.asyncio
async def test_database_failure_propagates_for_broker_redelivery(monkeypatch) -> None:
    session = FailingSession()
    monkeypatch.setattr("backend.worker.AsyncSessionLocal", lambda: session)
    message = CreateNotificationMessage(
        event_id=uuid.uuid4(),
        user_id=uuid.uuid4(),
        ticket_id=uuid.uuid4(),
        type=NotificationType.TICKET_CREATED,
        title="Database outage",
        message="The handler must not ACK this delivery",
    )

    with pytest.raises(RuntimeError, match="database unavailable"):
        await create_notification(message)

    session.rollback.assert_awaited_once()
    session.commit.assert_not_awaited()
