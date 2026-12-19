# YAFD Notifications

Сервис сохраняет уведомления о создании тикетов и предоставляет получателю доступ к своим записям. Для API нужны PostgreSQL и JWKS сервиса Auth. Для фоновых процессов нужен RabbitMQ.

- `GET /notifications/` возвращает уведомления текущего пользователя.
- `PATCH /notifications/{id}/read` отмечает собственное уведомление как прочитанное. Чужой идентификатор даёт 404.
- `GET /ready` проверяет доступность БД. Состояние очереди проверяется отдельно.

## Запуск

В корне репозитория скопируйте `.env.example` в `.env`. Заполните все поля подключения, используя URL-кодирование для специальных символов. Настройте одинаковый issuer с Auth и доступный JWKS URL.

```sh
uv sync --frozen --python 3.13
uv run alembic upgrade head
# Отдельные терминалы после миграции
uv run uvicorn backend.main:app --port 8001
uv run python -m backend.worker
uv run python -m backend.identity_worker
```

Локальный docker-compose.yaml поднимает БД, брокер, миграцию, API и обработчики. Для проверки защищённых запросов укажите доступный из контейнера Auth. Полный демонстрационный стенд находится в главном репозитории.

Обработчик `notifications.create` сохраняет результат с уникальным ключом
`(source_event_id, recipient_id, type)`. Повторная доставка безопасна для этой записи.
Долговременные ошибки этой очереди требуют наблюдения оператора.
Отдельный обработчик `notifications.identity.v1` применяет возрастающие версии событий с повторными попытками и DLQ.
API требует `notifications:own` и проверяет активность сессии через Auth для каждого
защищенного запроса. При недоступности Auth запрос отклоняется. Состояние блокировки
также поступает асинхронно через проекцию identity.

## Проверки

Для интеграционных тестов направьте переменные БД на отдельную временную PostgreSQL со схемой Alembic head и задайте `YAFD_INTEGRATION_TESTS=1` и `YAFD_IDENTITY_TESTS=1` в shell.

```sh
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest -vv --cov=backend --cov-branch --cov-report=term-missing
uv run pre-commit run --all-files
docker build .
```


## Поставка

[Запуск всей системы и совместимые версии](https://github.com/maniakalochka/YetAnotherFlowDesk).
Для самостоятельной сборки нужны Python 3.13, uv и Docker с BuildKit.
В `vendor/` хранится [yafd-security 0.1.0](https://github.com/maniakalochka/YAFD-Security/tree/3bea75707b1768abebd86a69525ce27b9d127a28).
Сборка проверяет `SHA256SUMS`. При обновлении замените wheel и manifest, закрепите версию и путь в `pyproject.toml`, обновите `uv.lock` и повторите интеграционные проверки.
