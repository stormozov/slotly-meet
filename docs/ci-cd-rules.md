# Правила ведения CI/CD файлов (GitHub Actions)

Этот документ регламентирует структуру, правила именования и стандарты разработки конфигурационных файлов CI/CD в монорепозитории проекта **Slotly Meet MVP**. Соблюдение этих правил помогает поддерживать пайплайны чистыми, быстрыми и безопасными для всех направлений (`backend`, `frontend`, `qa`).

## 1. Структура и расположение файлов

Все конфигурационные файлы пайплайнов хранятся строго в директории `.github/workflows/` в корне репозитория.

### Рекомендуемая декомпозиция workflow-файлов

Вместо одного гигантского файла пайплайны разделяются по зонам ответственности и этапам жизненного цикла:

- `.github/workflows/ci-backend.yml` — проверки бэкенда (линтеры, проверка типов, unit- и интеграционные тесты).

- `.github/workflows/ci-frontend.yml` — проверки фронтенда (линтеры, проверка типов TypeScript, тестовая сборка билда).

- `.github/workflows/ci-qa.yml` — запуск e2e или API-тестов (по мере добавления автотестов в директорию `qa/`).

- `.github/workflows/cd-deploy.yml` — сборка продакшен-образов, применение миграций и деплой на стенд.

### Правила именования

- **Имена файлов:** только нижний регистр и дефисы (`kebab-case`), например: `ci-backend.yml`, `cd-staging.yml`.

- **Имена workflow (`name:`):** понятные и лаконичные названия на английском языке, отражающие суть проверки (например, `Backend CI`, `Frontend CI`, `Deploy to Staging`).

- **Имена джоб (`jobs.<id>`):** логические идентификаторы в `kebab-case` (например, `lint-and-typecheck`, `run-tests`, `build-and-deploy`).

## 2. Декомпозиция jobs и зависимости между ними (`needs`)

Вместо одной монолитной джобы, где все шаги свалены в кучу, рекомендуется разбивать пайплайн на логически обособленные `jobs`.

- **Почему несколько `jobs` лучше одной монолитной:**
  - **Прозрачность диагностики:** в интерфейсе GitHub Actions сразу видно, что именно упало — стиль кода/типы, тесты или сборка — без необходимости копаться в длинном логе одного шага.

  - **Параллельное выполнение:** независимые проверки (например, линт и проверка типов или разные тестовые наборы) могут запускаться параллельно, сокращая общее время ожидания результата.

  - **Изоляция окружений:** каждую джобу проще настроить под свои задачи и минимально необходимые права (`permissions`).

- **Управление зависимостями через `needs`:**
  - Если задача зависит от результата другой проверки, явно указывается ключ `needs`.

  - Деплой (`deploy`) всегда должен зависеть от успешного завершения всех обязательных проверок (линтинг, проверка типов, тесты, сборка образа) и **не запускаться**, если хотя бы одна из предыдущих джоб завершилась с ошибкой.

  - Пример цепочки зависимостей:

    ```yaml
    jobs:
      lint-and-typecheck:
        name: Lint & Typecheck
        runs-on: ubuntu-latest
        steps:
          - uses: actions/checkout@v4
          # ... шаги проверки стиля и типов

      test:
        name: Run Tests
        needs: lint-and-typecheck
        runs-on: ubuntu-latest
        steps:
          - uses: actions/checkout@v4
          # ... шаги запуска тестов (запустятся только после успешного lint-and-typecheck)

      deploy:
        name: Deploy to Staging
        needs: [lint-and-typecheck, test]
        if: github.ref == 'refs/heads/main' && github.event_name == 'push'
        runs-on: ubuntu-latest
        steps:
          - uses: actions/checkout@v4
          # ... шаги сборки и деплоя (запустятся только при успешном прохождении обеих джоб)
    ```

## 3. Триггеры и оптимизация запуска (`on` и `paths`)

Поскольку проект ведется в монорепозитории, пайплайны не должны тратить ресурсы впустую, запуская проверки бэкенда при изменении только верстки или документации.

- **Базовые триггеры для CI:** запуск на события `pull_request` в ветку `main` и `push` в `main`.

- **Фильтрация по путям (`paths`):** каждый CI-файл должен отслеживать изменения только в своей директории и своих зависимостях:
  - `ci-backend.yml` реагирует на изменения в `backend/**` и `.github/workflows/ci-backend.yml`.

  - `ci-frontend.yml` реагирует на изменения в `frontend/**` и `.github/workflows/ci-frontend.yml`.

  - Изменения только в `docs/**` или `README.md` не должны запускать тяжелые тесты и сборку кода.

- **Отмена устаревших прогонов (`concurrency`):** в каждом CI-файле обязательно настраивается группа конкурентности, чтобы при новом пуше в ту же ветку PR предыдущий незавершенный прогон автоматически отменялся:

  ```yaml
  concurrency:
    group: ${{ github.workflow }}-${{ github.ref }}
    cancel-in-progress: true
  ```

## 4. Безопасность и работа с секретами

- **Запрет на хардкод:** категорически запрещено указывать пароли, токены доступа, ключи API, строки подключения к БД (`DATABASE_URL`) и адреса серверов в открытом виде внутри `.yml` файлов.

- **Использование GitHub Secrets и Variables:**
  - Конфиденциальные данные (пароли, токены деплоя, `JWT_SECRET`) передаются исключительно через `${{ secrets.SECRET_NAME }}`.

  - Несекретные параметры окружения (например, `ENVIRONMENT: staging`) передаются через `${{ vars.VAR_NAME }}` или блок `env`.

- **Тестовые переменные в CI:** для запуска линтеров и тестов в изолированном окружении CI допускается передавать фейковые заглушки (например, `JWT_SECRET=test-secret-key-for-ci`), если они не дают доступа к реальной инфраструктуре.

- **Минимальные права (`permissions`):** для токена `GITHUB_TOKEN` явно ограничиваются права до минимально необходимых (обычно `contents: read`).

## 5. Стандарты написания шагов (Steps)

1. **Фиксация версий Actions:** при подключении сторонних экшенов обязательно указывать конкретную мажорную версию (например, `actions/checkout@v4`, `actions/setup-python@v5`, `actions/setup-node@v4`), не использовать `@main` или `@master`.

2. **Кэширование зависимостей:** для ускорения прогона PR обязательно включать кэширование пакетов (`cache: 'pip'` / `poetry` для Python, `cache: 'npm'` для Node.js) с привязкой к lock-файлам (`requirements.txt`, `poetry.lock`, `package-lock.json`).

3. **Понятные названия шагов:** каждый шаг (`step`) должен иметь осмысленное поле `name:` (например, `Run Ruff linter`, `Check TypeScript types`, `Run Pytest`), чтобы при падении пайплайна разработчик сразу видел причину в логах GitHub.

4. **Единые команды с локальной разработкой:** команды в CI должны совпадать с командами, описанными в документации проекта (`ruff check .`, `ruff format --check .`, `mypy .`, `pytest`, `npm run lint`, `npm run build`).

## 6. Правила внесения изменений в CI/CD

- **Изменения только через Pull Request:** правки в файлы `.github/workflows/*` вносятся через отдельные ветки с префиксом `chore/ci-...` (например, `chore/ci-add-pytest`) и проходят проверку на тестовом PR до слияния в `main`.

- **Поэтапное наращивание (Incremental CI/CD):**
  - _Этап 1:_ легкие проверки стиля кода и типов (линтеры, форматтеры).

  - _Этап 2:_ подключение автотестов и тестовой базы данных (PostgreSQL service container в GitHub Actions).

  - _Этап 3:_ настройка сборки Docker-образа и автодеплоя (CD).

- **Актуализация документации:** при добавлении новых обязательных секретов или изменении логики пайплайна необходимо обновить информацию в `docs/` или `.env.example`.

## 7. Базовый шаблон CI-файла с несколькими jobs (Пример для Backend)

```yaml
name: Backend CI

on:
  pull_request:
    branches: [main]
    paths:
      - "backend/**"
      - ".github/workflows/ci-backend.yml"
  push:
    branches: [main]
    paths:
      - "backend/**"
      - ".github/workflows/ci-backend.yml"

concurrency:
  group: ${{ github.workflow }}-${{ github.ref }}
  cancel-in-progress: true

permissions:
  contents: read

jobs:
  lint-and-typecheck:
    name: Lint & Typecheck
    runs-on: ubuntu-latest
    defaults:
      run:
        working-directory: ./backend

    steps:
      - name: Checkout repository
        uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.12"
          cache: "pip"
          cache-dependency-path: backend/requirements.txt

      - name: Install dependencies
        run: |
          python -m pip install --upgrade pip
          pip install -r requirements.txt

      - name: Run Ruff linter and formatter check
        run: |
          ruff check .
          ruff format --check .

      - name: Run Mypy type check
        run: mypy .

  test:
    name: Run Tests
    needs: lint-and-typecheck
    runs-on: ubuntu-latest
    defaults:
      run:
        working-directory: ./backend

    steps:
      - name: Checkout repository
        uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.12"
          cache: "pip"
          cache-dependency-path: backend/requirements.txt

      - name: Install dependencies
        run: |
          python -m pip install --upgrade pip
          pip install -r requirements.txt

      - name: Run Pytest
        run: pytest
```
