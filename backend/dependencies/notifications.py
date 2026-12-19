from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from backend.infrastructure.database.session import (
    AsyncSessionLocal,
)
from backend.repositories.notifications import (
    NotificationRepository,
)
from backend.services.service import NotificationService


async def get_async_session() -> AsyncIterator[AsyncSession]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            try:
                await session.rollback()
            except (OSError, SQLAlchemyError):
                # Preserve the original API/DB error if cleanup cannot reach the DB.
                pass
            raise


def get_notification_repository(
    session: Annotated[
        AsyncSession,
        Depends(get_async_session),
    ],
) -> NotificationRepository:
    return NotificationRepository(session)


def get_notification_service(
    repository: Annotated[
        NotificationRepository,
        Depends(get_notification_repository),
    ],
) -> NotificationService:
    return NotificationService(repository)


NotificationServiceDep = Annotated[
    NotificationService,
    Depends(get_notification_service),
]
