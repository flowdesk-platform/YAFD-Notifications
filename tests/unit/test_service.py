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
