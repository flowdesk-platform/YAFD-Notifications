import uuid

import pytest
from backend.models.notifications import Notification


@pytest.mark.asyncio
async def test_get_notifications_by_recipient_id(
    notification_repository, notification_service
) -> None:
    recipient_id = uuid.uuid4()
    notifications = [
        Notification(
            id=uuid.uuid4(),
            recipient_id=recipient_id,
            message="Test notification",
            is_read=False,
        )
    ]
    notification_repository.get_notifications_by_recipient_id.return_value = notifications

    result = await notification_service.get_notifications_by_recipient_id(recipient_id)

    assert result == notifications
    notification_repository.get_notifications_by_recipient_id.assert_awaited_once_with(recipient_id)


@pytest.mark.asyncio
@pytest.mark.parametrize("found", [True, False])
async def test_mark_as_read_returns_repository_result(
    notification_repository, notification_service, found: bool
) -> None:
    notification_id, recipient_id = uuid.uuid4(), uuid.uuid4()
    expected = Notification(id=notification_id, recipient_id=recipient_id) if found else None
    notification_repository.mark_notification_as_read.return_value = expected

    result = await notification_service.mark_notification_as_read(notification_id, recipient_id)

    assert result is expected
    notification_repository.mark_notification_as_read.assert_awaited_once_with(
        notification_id=notification_id, recipient_id=recipient_id
    )
