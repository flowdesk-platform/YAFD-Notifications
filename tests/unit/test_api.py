import uuid
from unittest.mock import AsyncMock

import pytest
from backend.dependencies.auth import RequestPrincipal, get_request_principal
from backend.dependencies.notifications import get_async_session, get_notification_service
from backend.main import app
from backend.models.notifications import Notification
from backend.services.service import NotificationService
from fastapi.testclient import TestClient
from sqlalchemy.exc import SQLAlchemyError


class UnavailableSession:
    def __init__(self) -> None:
        self.error: Exception = SQLAlchemyError("database unavailable")

    async def execute(self, statement):
        raise self.error


@pytest.mark.parametrize("error", [SQLAlchemyError("database unavailable"), OSError("DNS failed")])
def test_readiness_returns_503_when_database_is_unavailable(error) -> None:
    session = UnavailableSession()
    session.error = error
    app.dependency_overrides[get_async_session] = lambda: session
    try:
        with TestClient(app) as client:
            response = client.get("/ready")
        assert response.status_code == 503
        assert response.json() == {"detail": "Database unavailable"}
    finally:
        app.dependency_overrides.clear()


@pytest.mark.parametrize("found, status_code", [(True, 200), (False, 404)])
def test_mark_as_read_preserves_recipient_and_success_response(found, status_code) -> None:
    notification_id, recipient_id = uuid.uuid4(), uuid.uuid4()
    repository = AsyncMock()
    repository.mark_notification_as_read.return_value = (
        Notification(id=notification_id, recipient_id=recipient_id, is_read=True) if found else None
    )
    app.dependency_overrides[get_notification_service] = lambda: NotificationService(repository)
    app.dependency_overrides[get_request_principal] = lambda: RequestPrincipal(recipient_id)
    try:
        with TestClient(app) as client:
            response = client.patch(
                f"/notifications/{notification_id}/read",
                headers={"X-User-Id": str(recipient_id)},
            )
        assert response.status_code == status_code
        if found:
            assert response.json() == {"is_read": True}
        repository.mark_notification_as_read.assert_awaited_once_with(
            notification_id=notification_id, recipient_id=recipient_id
        )
    finally:
        app.dependency_overrides.clear()
