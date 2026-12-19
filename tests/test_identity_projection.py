import os
import uuid

import pytest
from backend.identity_worker import apply_identity
from backend.infrastructure.database.session import AsyncSessionLocal
from backend.models.identity import IdentityProjectionState, ProcessedIdentityEvent
from sqlalchemy import select

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(os.getenv("YAFD_IDENTITY_TESTS") != "1", reason="isolated DB opt-in"),
]


@pytest.mark.asyncio
async def test_duplicate_and_out_of_order_identity_events():
    user_id, event_id = uuid.uuid4(), uuid.uuid4()
    event = {
        "event_id": str(event_id),
        "aggregate_id": str(user_id),
        "aggregate_version": 2,
        "schema_version": 1,
        "event_type": "identity.user.disabled.v1",
        "payload": {
            "id": str(user_id),
            "email": f"{user_id}@example.com",
            "fname": "Test",
            "lname": "User",
            "role": "user",
            "is_active": False,
            "is_verified": False,
            "deleted": False,
        },
    }
    await apply_identity(event)
    await apply_identity(event)
    await apply_identity(
        {
            **event,
            "event_id": str(uuid.uuid4()),
            "aggregate_version": 1,
            "payload": {**event["payload"], "is_active": True},
        }
    )
    async with AsyncSessionLocal() as db:
        state = await db.get(IdentityProjectionState, user_id)
        assert state.version == 2
        assert state.disabled
        rows = list(
            await db.scalars(
                select(ProcessedIdentityEvent).where(ProcessedIdentityEvent.event_id == event_id)
            )
        )
        assert len(rows) == 1
