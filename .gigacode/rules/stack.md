# Стек и структура проекта

- Backend: Python 3.12, FastAPI. БД: SQLite (модуль `sqlite3`, без ORM). Frontend: Jinja2 + HTMX.
- Markdown: `markdown-it-py` + очистка `nh3`. Хеши паролей: `argon2-cffi`. Тесты: `pytest` + `httpx`. Линтер: `ruff`.
- Структура: `app/` (код), `app/routers/` (web.py, api.py), `app/services/` (бизнес-логика), `app/templates/`, `tests/`, `docs/ai/` (память агента), `.gigacode/` (харнесс).
- Бизнес-логика живёт только в `app/services/`. Роутеры вызывают сервисы и не содержат SQL.
- Запрещено добавлять зависимость в `requirements.txt` без записи в `docs/ai/DECISIONS.md` (альтернативы и причина).
- Запуск проекта только через `docker compose up --build`. Конфигурация только из переменных окружения.
