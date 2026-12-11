# Спринты MiniWiki

## Спринт 0. Каркас
Объём: структура каталогов, `create_app()`, `/health`, Dockerfile, docker-compose.yml, README, `.env.example`, `requirements.txt`, `pytest.ini`, настройки ruff.
Критерий: `docker compose up --build` поднимает приложение, `GET /health` → 200 `{"status":"ok"}`. Тест: `tests/test_health.py`.

## Спринт 1. Страницы и Markdown
Объём: таблица `pages`; сервис страниц; CRUD в API; валидация пути (`/docs/nlp`); `render_markdown()` с очисткой; просмотр страницы; Markdown-редактор с предпросмотром (HTMX).
Критерий: тест XSS проходит, `<script>alert(1)</script>` в Markdown не попадает в HTML как тег. Тесты: `test_pages_api.py`, `test_markdown.py`.

## Спринт 2. Поиск, теги, навигация
Объём: таблица `page_tags`; теги при создании и правке; `GET /api/search`; `GET /api/tags`; дерево страниц в боковой панели.
Критерий: поиск находит по заголовку и по тексту (включая кириллицу в другом регистре). Тест: `test_search_tags_tree.py`.

## Спринт 3. Аутентификация и роли
Объём: таблица `users`; argon2; bootstrap admin из окружения; сессии; роли admin/editor/reader; `permissions.py`; фильтрация для reader (только тег `public`); `POST /api/users`.
Критерий: тест матрицы прав на три роли проходит. Тест: `test_auth_roles.py`.

## Спринт 4. Экспорт
Объём: `GET /api/export` и `/_/export` (только admin); zip, структура файлов повторяет пути страниц, front matter с title и tags.
Критерий: `/docs/nlp` → `docs/nlp.md` в архиве; не-admin получает 403. Тест: `test_export.py`.
