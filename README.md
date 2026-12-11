# MiniWiki

Упрощённый аналог Wiki.js: страницы с иерархическими путями (`/docs/nlp`), Markdown с предпросмотром, поиск, теги, дерево страниц, роли admin / editor / reader, экспорт в `.md`, REST API.

Проект разработан с применением харнесса для ИИ-агента GigaCode (правила, навыки, память в файлах). Описание харнесса: см. раздел «Харнесс» ниже.

## Запуск одной командой

```bash
docker compose up --build
```

Откройте http://localhost:8000. Администратор создаётся при старте, если его нет. По умолчанию логин `admin`, пароль `admin12345` (только для локального запуска). Для своих значений скопируйте `.env.example` в `.env` и измените `SECRET_KEY`, `ADMIN_USERNAME`, `ADMIN_PASSWORD`.

| Переменная | Назначение | Обязательна |
|---|---|---|
| `SECRET_KEY` | ключ подписи сессионных cookie | да |
| `ADMIN_USERNAME` | логин администратора при старте | да |
| `ADMIN_PASSWORD` | пароль администратора при старте | да |
| `DATABASE_PATH` | путь к файлу SQLite (в Docker `/data/miniwiki.db`) | нет |
| `COOKIE_SECURE` | `1` при работе по HTTPS | нет |

## Роли

| Действие | admin | editor | reader |
|---|---|---|---|
| Читать страницы | все | все | только с тегом `public` |
| Поиск, дерево, теги | все | все | только по страницам `public` |
| Создавать, править, удалять | да | да | нет |
| Экспорт в `.md` | да | нет | нет |
| Создавать пользователей | да | нет | нет |

## Функции

- Путь страницы: строчные латинские буквы, цифры, `-`, `_`, сегменты через `/`. Первые сегменты `_`, `api`, `static`, `login`, `logout`, `health` зарезервированы.
- Редактор: слева Markdown, справа предпросмотр (HTMX). HTML очищается (`markdown-it-py` без сырого HTML + `nh3`).
- Поиск без учёта регистра по заголовку и тексту (включая кириллицу). Фильтр по тегу: `/_/search?tag=nlp`.
- Экспорт: кнопка «Экспорт .md» (admin) скачивает zip; страница `/docs/nlp` попадает в `docs/nlp.md` с front matter (`title`, `tags`).

## REST API

Интерактивная документация: http://localhost:8000/api/docs (OpenAPI: `/api/openapi.json`). Аутентификация по сессионной cookie: сначала `POST /api/auth/login`.

| Метод и путь | Роль | Описание |
|---|---|---|
| `GET /health` | любая | проверка работоспособности |
| `POST /api/auth/login` | любая | вход `{username, password}` |
| `POST /api/auth/logout` | любая | выход |
| `GET /api/auth/me` | вошедший | текущий пользователь |
| `GET /api/pages?tag=` | вошедший | список доступных страниц |
| `POST /api/pages` | admin, editor | создать `{path, title, content, tags}` |
| `GET /api/pages/{path}` | вошедший | страница с `content` и `html` |
| `PUT /api/pages/{path}` | admin, editor | изменить `{title?, content?, tags?}` |
| `DELETE /api/pages/{path}` | admin, editor | удалить |
| `GET /api/search?q=&tag=` | вошедший | поиск со сниппетами |
| `GET /api/tags` | вошедший | теги и счётчики |
| `GET /api/tree` | вошедший | дерево страниц |
| `GET /api/stats` | admin, editor | статистика вики (страницы, размеченные, пользователи) |
| `POST /api/render` | admin, editor | предпросмотр `{markdown}` → `{html}` |
| `GET /api/export` | admin | zip со структурой `.md` |
| `GET, POST /api/users` | admin | список и создание пользователей |

Коды ошибок: 401 нет входа, 403 нет прав, 404 не найдено, 409 конфликт, 422 ошибка валидации. Формат: `{"detail": "..."}`.

Пример:

```bash
curl -c jar -H 'Content-Type: application/json' -d '{"username":"admin","password":"admin12345"}' localhost:8000/api/auth/login
curl -b jar -H 'Content-Type: application/json' -d '{"path":"/docs/nlp","title":"NLP","content":"# NLP","tags":["public"]}' localhost:8000/api/pages
curl -b jar -o export.zip localhost:8000/api/export
```

## Разработка и тесты

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
SECRET_KEY=x ADMIN_USERNAME=admin ADMIN_PASSWORD=admin12345 uvicorn app.main:create_app --factory --reload
pytest -q
ruff check .
```

Тесты используют временную БД и собственные настройки, переменные окружения для `pytest` не нужны.

## Харнесс (GigaIDE + GigaCode)

| Каталог | Содержимое |
|---|---|
| `.gigacode/rules/` | правила проекта: `stack`, `security`, `workflow`, `definition-of-done`, `context` |
| `.gigacode/skills/` | навыки: `add-wiki-endpoint`, `security-review`, `session-handoff`, `log-gotcha`, `sprint-workflow` |
| `docs/ai/` | память между сессиями: `PROJECT`, `PROGRESS`, `DECISIONS`, `GOTCHAS` |

Цикл работы: Plan, согласование, Agent, тесты, `session-handoff`.
