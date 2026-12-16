# Backend

Серверная часть сервиса бронирования для менторов (FastAPI + PostgreSQL).

## Стек и ключевые инструменты

- Python 3.12 + FastAPI
- SQLAlchemy 2.0 (async) + Alembic
- PostgreSQL 16
- Ruff + Black
- Docker / Docker Compose

## Структура директории

```text
backend/
├── app/
│   ├── api/v1/          # Роутеры (auth, health и т.д.)
│   ├── core/            # Конфиг, БД, security
│   ├── models/          # ORM-модели
│   ├── repositories/    # Слой доступа к данным (CRUD)
│   ├── schemas/         # Pydantic-схемы
│   ├── services/        # Бизнес-логика
│   └── main.py
├── tests/               # Интеграционные и unit-тесты
├── Dockerfile
├── docker-compose.yml
├── pyproject.toml
└── .env.example
