from unittest.mock import AsyncMock

import pytest
from backend.dependencies import notifications as dependencies
from fastapi import HTTPException
from sqlalchemy.exc import SQLAlchemyError


class SessionContext:
    def __init__(self, session) -> None:
        self.session = session

    async def __aenter__(self):
        return self.session

    async def __aexit__(self, exc_type, exc, traceback):
        return False


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "cleanup_error",
    [SQLAlchemyError("database unavailable during rollback"), OSError("DNS failed")],
)
async def test_session_cleanup_preserves_original_error_when_rollback_fails(
    monkeypatch, cleanup_error
) -> None:
    session = AsyncMock()
    session.rollback.side_effect = cleanup_error
    monkeypatch.setattr(
        dependencies,
        "AsyncSessionLocal",
        lambda: SessionContext(session),
    )
    generator = dependencies.get_async_session()
    assert await anext(generator) is session

    original = HTTPException(status_code=503, detail="Database unavailable")
    with pytest.raises(HTTPException) as raised:
        await generator.athrow(original)

    assert raised.value is original
    session.rollback.assert_awaited_once()
