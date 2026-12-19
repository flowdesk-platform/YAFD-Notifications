from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import httpx
import pytest
from backend.dependencies import auth
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials


class DatabaseContext:
    def __init__(self) -> None:
        self.db = AsyncMock()

    async def __aenter__(self):
        return self.db

    async def __aexit__(self, exc_type, exc, traceback):
        return False


@pytest.mark.asyncio
async def test_rejects_revoked_access_token(monkeypatch) -> None:
    user_id = uuid4()
    access_value = "fixture-access-value"
    monkeypatch.setattr(
        auth.verifier,
        "verify",
        AsyncMock(
            return_value={
                "sub": str(user_id),
                "scope": "notifications:own",
                "identity_version": 1,
            }
        ),
    )
    auth_client = AsyncMock()
    auth_client.get.return_value = httpx.Response(401)
    request = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(auth_client=auth_client)))

    with pytest.raises(HTTPException) as raised:
        await auth.get_request_principal(
            request,
            HTTPAuthorizationCredentials(scheme="Bearer", credentials=access_value),
        )

    assert raised.value.status_code == 401
    auth_client.get.assert_awaited_once_with(
        f"{auth.settings.AUTH_API_URL.rstrip('/')}/auth/me",
        headers={"Authorization": f"Bearer {access_value}"},
    )


@pytest.mark.asyncio
async def test_accepts_active_access_token(monkeypatch) -> None:
    user_id = uuid4()
    monkeypatch.setattr(
        auth.verifier,
        "verify",
        AsyncMock(
            return_value={
                "sub": str(user_id),
                "scope": "notifications:own",
                "identity_version": 1,
            }
        ),
    )
    auth_client = AsyncMock()
    auth_client.get.return_value = httpx.Response(200, json={"id": str(user_id)})
    request = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(auth_client=auth_client)))
    database = DatabaseContext()
    database.db.get.return_value = None
    monkeypatch.setattr(auth, "AsyncSessionLocal", lambda: database)

    principal = await auth.get_request_principal(
        request,
        HTTPAuthorizationCredentials(scheme="Bearer", credentials="fixture-access-value"),
    )

    assert principal.user_id == user_id


@pytest.mark.asyncio
async def test_fails_closed_when_auth_service_is_unavailable(monkeypatch) -> None:
    user_id = uuid4()
    monkeypatch.setattr(
        auth.verifier,
        "verify",
        AsyncMock(
            return_value={
                "sub": str(user_id),
                "scope": "notifications:own",
                "identity_version": 1,
            }
        ),
    )
    auth_client = AsyncMock()
    auth_client.get.side_effect = httpx.ConnectError("auth service unavailable")
    request = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(auth_client=auth_client)))

    with pytest.raises(HTTPException) as raised:
        await auth.get_request_principal(
            request,
            HTTPAuthorizationCredentials(scheme="Bearer", credentials="fixture-access-value"),
        )

    assert raised.value.status_code == 503
