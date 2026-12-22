# Менеджер подписок

Календарь списаний, прогноз расходов на 12 месяцев, несколько валют и напоминания.
Сервер на FastAPI хранит данные в PostgreSQL, настольное окно на PySide6 работает
с сервером по HTTP. Есть регистрация и вход по паролю, у каждого пользователя свои данные.
Ссылка на действующую версию проекта:https://mysubs.mirklucha.ru/

## Веб-версия

После `docker compose up -d --build` откройте http://127.0.0.1:3000: вход и регистрация, главная с картой пользователя,
подписки с поиском и категориями, календарь, прогноз, курсы, CSV, тёмная тема. Файлы лежат в `app/web/`.

## Архитектура (по образцу шаблона, Clean Architecture)

| Каталог | Ответственность |
| --- | --- |
| `app/domain/` | Сущности, правила дат (`services/calendar.py`), интерфейсы репозиториев и Unit of Work |
| `app/use_cases/` | Сценарии: регистрация, вход, подписки, курсы, календарь, прогноз, напоминания |
| `app/infrastructure/` | ORM-модели, репозитории, Unit of Work, хеширование паролей и токены |
| `app/api/` | Маршруты FastAPI, схемы Pydantic, обработка ошибок |
| `alembic/` | Миграции базы |
| `desktop/` | Окно PySide6: вход, вкладки, темы; клиент сервера |

Домен не зависит от FastAPI и SQLAlchemy. Пароли хранятся как scrypt-хеш с солью,
вход выдаёт JWT-токен. Любая запись подписки проверяется по `user_id`, чужие данные недоступны.

## Схема базы

```
users 1──∞ subscriptions      users 1──∞ rates
users(id, login UNIQUE, password_hash, created_at)
subscriptions(id, user_id→users, name, amount, currency, period_months 1|3|12,
              start_date, last_day, remind_days 0..30)
rates(user_id→users, code, rate)  PK(user_id, code)
```

## Запуск

Нужны Docker Desktop и Python 3.12+.

```powershell
docker compose up -d --build
```

Поднимутся PostgreSQL и API на `http://127.0.0.1:3000` (миграции применяются при старте).
Документация API: http://127.0.0.1:3000/docs, проверка: http://127.0.0.1:3000/api/health.

Окно (в отдельном виртуальном окружении):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-gui.txt
python run_gui.py
```

Другой адрес сервера: переменная `SUBS_API_URL`. Остановка: `docker compose down`
(данные остаются в томе PostgreSQL).

## Тесты

```powershell
pip install -r requirements-dev.txt
python -m pytest tests/unit          # без базы
docker compose up -d db
Copy-Item .env.example .env
```

Интеграционные тесты требуют базу `subscriptions` с миграциями:

```powershell
$env:DATABASE_URL="postgresql://subs:subs@127.0.0.1:5435/subscriptions"
alembic upgrade head
$env:TEST_DATABASE_URL=$env:DATABASE_URL
python -m pytest
```

## Сборка окна в .exe

```powershell
pip install pyinstaller
python -m PyInstaller --windowed --name MySubs --add-data "resources;resources" run_gui.py
```

## Развитие

Системные уведомления, фильтры и отчёты, автоматические курсы, экспорт в CSV, деплой через workflow.
