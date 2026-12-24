# Backend

Серверная часть сервиса бронирования для менторов (FastAPI + PostgreSQL).

## Стек

- Python 3.12 + FastAPI
- SQLAlchemy 2.0 (async) + Alembic
- PostgreSQL 16
- Ruff + Black
- Docker / Docker Compose

## Структура

```text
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
├── onreza.toml
├── pyproject.toml
└── .env.example
```

## Локальный запуск через Docker

### Требования
- Docker и Docker Compose установлены

### Шаги

1. Скопируй `.env.example` в `.env`:
```bash
cp .env.example .env
```

2. Запусти
```bash
docker compose up -d --build
docker compose exec backend alembic upgrade head
```

3. Проверь
```bash
curl http://localhost:8000/api/v1/health
```

## Тесты
```bash
# Установка uv (если нет)
curl -LsSf https://astral.sh/uv/install.sh | sh

# Установка зависимостей
cd backend
uv sync

# Запуск базы данных для тестов
docker compose up -d db

# Запуск тестов
uv run pytest tests/ -v
# или
source .venv/bin/activate
pytest tests/ -v
```

## Основные эндпоинты

- POST /api/v1/auth/register — регистрация
- POST /api/v1/auth/login — вход
- GET /api/v1/me — профиль
- PUT /api/v1/me/profile — обновление профиля
- GET/PUT /api/v1/me/schedule/rules — регулярное расписание
- GET/PUT /api/v1/me/schedule/exceptions — исключения

## Деплой на ONREZA

### Подготовка

1. Убедись, что в репозитории есть файл `backend/onreza.toml` с конфигурацией FastAPI.
2. Все секреты (`DATABASE_URL`, JWT-секреты, SMTP) задаются только в панели ONREZA, не в репозитории.

### Создание проекта

1. В панели ONREZA нажми **Создать проект**.
2. Выбери репозиторий `stormozov/slotly-meet`, ветка `main`.
3. Укажи:
   - **Корневая директория**: `backend`
   - **Пресет фреймворка**: `FastAPI`
   - **Триггер автодеплоя**: `Корневая директория`
4. Нажми **Задеплоить**.

### Переменные окружения

В настройках проекта → **Переменные** задай:

| Ключ | Описание |
|------|----------|
| `DATABASE_URL` | Строка подключения к боевой PostgreSQL (формат `postgresql+asyncpg://...`) |
| `SECRET_KEY` | Секрет для JWT |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD` | Настройки почты (если используются) |

Отмечай секретные значения как **Secret**.

### Миграции

После первого деплоя зайди в контейнер и примени миграции:

```bash
# Через CLI ONREZA или в логах контейнера
alembic upgrade head
```

Или добавь команду миграций в start-команду сервиса.

### Проверка

После деплоя проверь:

```bash
curl https://<твой-домен>.onreza.app/api/v1/health
```

Ожидаемый ответ: `{"status":"ok","database":"connected"}`.
