# Backend

Серверная часть сервиса бронирования для менторов (FastAPI + PostgreSQL).

## Стек

- Python 3.12 + FastAPI
- SQLAlchemy 2.0 (async) + Alembic
- PostgreSQL 16
- Ruff + Black
- Docker / Docker Compose

## Структура

``` text
backend/
├── app/
│   ├── api/v1/          # Роутеры
│   ├── core/            # Конфиг, БД, security
│   ├── models/          # ORM-модели
│   ├── repositories/    # Слой доступа к данным
│   ├── schemas/         # Pydantic-схемы
│   ├── services/        # Бизнес-логика
│   └── main.py
├── tests/               # Интеграционные и unit-тесты
├── Dockerfile
├── docker-compose.yml
├── pyproject.toml
└── .env.example
```

## Запуск через Docker
```Bash
docker compose up -d --build
docker compose exec backend alembic upgrade head
```

## Тесты
```Bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
docker compose up -d db
pytest tests/ -v
```

## Основные эндпоинты

- POST /api/v1/auth/register — регистрация
- POST /api/v1/auth/login — вход
- GET /api/v1/me — профиль
- PUT /api/v1/me/profile — обновление профиля
- GET/PUT /api/v1/me/schedule/rules — регулярное расписание
- GET/PUT /api/v1/me/schedule/exceptions — исключения
