FROM python:3.13-slim AS runtime
WORKDIR /app/services/notifications
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app/services/notifications
RUN pip install --no-cache-dir uv
COPY vendor ./vendor
RUN cd vendor && sha256sum -c SHA256SUMS
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv UV_LINK_MODE=copy UV_HTTP_TIMEOUT=180 uv sync --frozen --no-dev --no-install-project
COPY backend ./backend
COPY alembic.ini ./alembic.ini
CMD ["/app/services/notifications/.venv/bin/uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
FROM runtime AS tests
RUN --mount=type=cache,target=/root/.cache/uv UV_LINK_MODE=copy UV_HTTP_TIMEOUT=180 uv sync --frozen --no-install-project
COPY tests ./tests

FROM runtime AS release
