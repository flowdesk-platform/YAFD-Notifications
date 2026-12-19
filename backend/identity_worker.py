import asyncio
import uuid
from typing import Any

from faststream import AckPolicy, FastStream
from faststream.rabbit import ExchangeType, RabbitBroker, RabbitExchange, RabbitQueue
from faststream.rabbit.annotations import RabbitMessage
from pamqp.commands import Basic
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from backend.core.config import settings
from backend.infrastructure.database.session import AsyncSessionLocal
from backend.models.identity import IdentityProjectionState, ProcessedIdentityEvent

broker = RabbitBroker(settings.RABBITMQ_URL)
exchange = RabbitExchange("identity.events", type=ExchangeType.TOPIC, durable=True)
queue = RabbitQueue("notifications.identity.v1", durable=True, routing_key="identity.user.*.v1")
app = FastStream(broker)


async def apply_identity(event: dict[str, Any]) -> None:
    event_id, user_id = uuid.UUID(event["event_id"]), uuid.UUID(event["aggregate_id"])
    version, data = event["aggregate_version"], event["payload"]
    if event["schema_version"] != 1 or version < 1 or uuid.UUID(data["id"]) != user_id:
        raise ValueError("Invalid identity event")
    async with AsyncSessionLocal() as db, db.begin():
        inserted = await db.scalar(
            insert(ProcessedIdentityEvent)
            .values(event_id=event_id, consumer="notifications")
            .on_conflict_do_nothing()
            .returning(ProcessedIdentityEvent.event_id)
        )
        if inserted is None:
            return
        await db.execute(
            insert(IdentityProjectionState)
            .values(user_id=user_id, version=0, disabled=True, deleted=False)
            .on_conflict_do_nothing()
        )
        state = await db.scalar(
            select(IdentityProjectionState)
            .where(IdentityProjectionState.user_id == user_id)
            .with_for_update()
        )
        if state is None:
            raise RuntimeError("Identity projection row was not created")
        if state.version >= version:
            return
        state.version, state.disabled, state.deleted = (
            version,
            not data["is_active"],
            data["deleted"],
        )


retry_queues = [
    RabbitQueue(
        f"{queue.name}.retry.{index}",
        durable=True,
        arguments={
            "x-message-ttl": delay,
            "x-dead-letter-exchange": "",
            "x-dead-letter-routing-key": queue.name,
        },
    )
    for index, delay in enumerate((5000, 30000, 120000))
]
dlq = RabbitQueue(f"{queue.name}.dlq", durable=True)


@app.after_startup
async def declare_retry_queues() -> None:
    for destination in [*retry_queues, dlq]:
        await broker.declare_queue(destination)


@broker.subscriber(queue, exchange, ack_policy=AckPolicy.MANUAL)
async def consume(event: dict[str, Any], message: RabbitMessage) -> None:
    try:
        await apply_identity(event)
    except Exception as exc:
        attempt = message.headers.get("x-identity-attempt", 0)
        if not isinstance(attempt, int) or attempt < 0:
            attempt = len(retry_queues)
        permanent = isinstance(exc, (ValueError, TypeError, KeyError))
        destination = dlq if permanent or attempt >= len(retry_queues) else retry_queues[attempt]
        try:
            confirmed = await broker.publish(
                event,
                queue=destination,
                persist=True,
                mandatory=True,
                headers={"x-identity-attempt": attempt + 1},
                message_id=message.message_id,
                timeout=10,
            )
            if not isinstance(confirmed, Basic.Ack):
                raise RuntimeError("Retry publication not confirmed")
        except Exception:
            await message.nack(requeue=True)
            return
    await message.ack()


if __name__ == "__main__":
    asyncio.run(app.run())
