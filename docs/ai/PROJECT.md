# MiniWiki: краткое описание

Упрощённый аналог Wiki.js: страницы с иерархическими путями, Markdown, поиск, теги, роли.

## Стек
FastAPI, SQLite (`sqlite3`), Jinja2 + HTMX, markdown-it-py + nh3, argon2-cffi, pytest + httpx, Docker.

## Архитектура
```
app/main.py        create_app(): middleware, роутеры, обработчики ошибок, bootstrap admin
app/config.py      Settings из переменных окружения
app/db.py          схема SQLite, connect(), init_db()
app/security.py    argon2: hash_password / verify_password
app/permissions.py can_read / can_write / can_export (единственное место правил доступа)
app/deps.py        зависимости FastAPI: conn, текущий пользователь, require_*
app/services/      pages.py (CRUD, поиск, дерево), markdown.py, export.py, users.py
app/routers/       api.py (REST, /api/*), web.py (HTML, /_/* и просмотр страниц)
app/templates/     Jinja2 + HTMX
tests/             pytest: pages, markdown, search, roles, export, web
```

## Модель данных
- `users(id, username, password_hash, role)`; роли: admin, editor, reader.
- `pages(id, path, title, content, created_at, updated_at)`; path вида `/docs/nlp`.
- `page_tags(page_id, tag)`.

## Маршруты
- Web: `/` главная, `/login`, `/_/new`, `/_/edit/<path>`, `/_/delete/<path>`, `/_/preview`, `/_/search`, `/_/export`, `/<path>` просмотр.
- API: `/api/*`, документация `/api/docs`. `/health` без авторизации.
- Зарезервированные первые сегменты путей: `_`, `api`, `static`, `login`, `logout`, `health`.

## Права
- admin: всё, включая экспорт и создание пользователей.
- editor: читает всё, создаёт, правит, удаляет страницы.
- reader: читает только страницы с тегом `public` (чтение, поиск, дерево, теги).

## Запуск
`docker compose up --build` → http://localhost:8000. Переменные: `SECRET_KEY`, `ADMIN_USERNAME`, `ADMIN_PASSWORD`, `DATABASE_PATH`.
