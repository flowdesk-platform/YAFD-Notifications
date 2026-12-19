from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Annotated

import httpx
import uvicorn
from fastapi import Depends, FastAPI, HTTPException, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.v1.router import notification_router
from backend.dependencies.notifications import get_async_session
from backend.infrastructure.database.session import engine


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    app.state.engine = engine
    app.state.auth_client = httpx.AsyncClient(timeout=3.0, trust_env=False)

    try:
        yield
    finally:
        await app.state.auth_client.aclose()
        await engine.dispose()


app = FastAPI(title="FlowDesk Notifications Service", lifespan=lifespan)
app.include_router(
    notification_router,
    prefix="/notifications",
    tags=["notifications"],
)


@app.get("/ready")
async def readiness(
    session: Annotated[AsyncSession, Depends(get_async_session)],
) -> dict[str, str]:
    try:
        await session.execute(text("SELECT 1"))
    except (OSError, SQLAlchemyError):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database unavailable",
        ) from None
    return {
        "status": "ok",
        "service": "notifications",
    }


if __name__ == "__main__":
    uvicorn.run(
        "backend.main:app",
        host="0.0.0.0",
        port=8001,
        reload=True,
    )
