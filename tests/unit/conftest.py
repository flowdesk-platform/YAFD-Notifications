from unittest.mock import create_autospec

import pytest
from backend.repositories.notifications import (
    NotificationRepository,
)
from backend.services.service import NotificationService


@pytest.fixture
def notification_repository():
    return create_autospec(
        NotificationRepository,
        instance=True,
    )


@pytest.fixture
def notification_service(
    notification_repository,
) -> NotificationService:
    return NotificationService(
        repository=notification_repository,
    )
