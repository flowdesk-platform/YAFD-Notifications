import os

import pytest_asyncio

# Unit and collection-only test runs must not depend on a developer's untracked .env.
# Real integration environments override these values before pytest starts.
os.environ.setdefault("DB_URL", "postgresql+asyncpg://127.0.0.1:55432/test")
os.environ.setdefault("DB_USER", "test")
os.environ.setdefault("DB_PASSWORD", "unused")
os.environ.setdefault("DB_NAME", "test")
os.environ.setdefault("DB_HOST", "127.0.0.1")
os.environ.setdefault("DB_PORT", "55432")
os.environ.setdefault("RABBITMQ_URL", "amqp://127.0.0.1:55672/")
os.environ.setdefault("RABBITMQ_USER", "guest")
os.environ.setdefault("RABBITMQ_PASSWORD", "unused")
os.environ.setdefault("RABBITMQ_HOST", "127.0.0.1")
os.environ.setdefault("RABBITMQ_PORT", "55672")


@pytest_asyncio.fixture(autouse=True)
async def dispose_database_pool_between_tests():
    # asyncpg connections are bound to their creating event loop. Pytest uses
    # function-scoped loops, so no pooled connection may leak into the next test.
    from backend.infrastructure.database.session import engine

    yield
    await engine.dispose()
