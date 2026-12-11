"""Страницы: валидация, CRUD, поиск, теги, дерево. SQL только параметризованный."""
import re
import sqlite3
from collections import Counter
from datetime import datetime, timezone

from .. import permissions
from ..errors import Conflict, NotFound, ValidationFailed

PATH_RE = re.compile(r"^/[a-z0-9_-]+(/[a-z0-9_-]+)*$")
TAG_RE = re.compile(r"^[a-z0-9а-яё_-]{1,32}$")
RESERVED_FIRST_SEGMENTS = {"_", "api", "static", "login", "logout", "health"}
MAX_PATH_LEN = 200
MAX_CONTENT_LEN = 200_000
MAX_TAGS = 20


def normalize_path(raw: str) -> str:
    path = (raw or "").strip().lower()
    if not path.startswith("/"):
        path = "/" + path
    if len(path) > 1:
        path = path.rstrip("/")
    if len(path) > MAX_PATH_LEN or not PATH_RE.match(path):
        raise ValidationFailed(
            "Некорректный путь: сегменты из строчных латинских букв, цифр, '-' и '_', разделённые '/'"
        )
    if path.split("/")[1] in RESERVED_FIRST_SEGMENTS:
        raise ValidationFailed("Путь начинается с зарезервированного имени")
    return path


def normalize_title(title: str) -> str:
    cleaned = " ".join((title or "").split())
    if not cleaned or len(cleaned) > 200:
        raise ValidationFailed("Заголовок: от 1 до 200 символов")
    return cleaned


def normalize_tags(tags) -> list[str]:
    result: list[str] = []
    for raw in tags or []:
        tag = str(raw).strip().lower()
        if not tag:
            continue
        if not TAG_RE.match(tag):
            raise ValidationFailed(f"Некорректный тег: {tag!r}")
        if tag not in result:
            result.append(tag)
    if len(result) > MAX_TAGS:
        raise ValidationFailed(f"Не более {MAX_TAGS} тегов")
    return result


def parse_tags_csv(value: str) -> list[str]:
    return (value or "").replace(";", ",").split(",")


def _check_content(content: str) -> str:
    content = content or ""
    if len(content) > MAX_CONTENT_LEN:
        raise ValidationFailed("Слишком длинный текст страницы")
    return content


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def get_page(conn: sqlite3.Connection, path: str) -> dict | None:
    row = conn.execute("SELECT * FROM pages WHERE path = ?", (path,)).fetchone()
    if row is None:
        return None
    tag_rows = conn.execute("SELECT tag FROM page_tags WHERE page_id = ? ORDER BY tag", (row["id"],))
    return {**dict(row), "tags": [r["tag"] for r in tag_rows]}


def _set_tags(conn: sqlite3.Connection, page_id: int, tags: list[str]) -> None:
    conn.execute("DELETE FROM page_tags WHERE page_id = ?", (page_id,))
    conn.executemany("INSERT INTO page_tags (page_id, tag) VALUES (?, ?)", [(page_id, t) for t in tags])


def create_page(conn: sqlite3.Connection, path: str, title: str, content: str, tags) -> dict:
    path = normalize_path(path)
    title = normalize_title(title)
    content = _check_content(content)
    tags = normalize_tags(tags)
    if conn.execute("SELECT 1 FROM pages WHERE path = ?", (path,)).fetchone():
        raise Conflict("Страница с таким путём уже существует")
    now = _now()
    cur = conn.execute(
        "INSERT INTO pages (path, title, content, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
        (path, title, content, now, now),
    )
    _set_tags(conn, cur.lastrowid, tags)
    conn.commit()
    return get_page(conn, path)


def update_page(conn: sqlite3.Connection, path: str, title=None, content=None, tags=None) -> dict:
    path = normalize_path(path)
    page = get_page(conn, path)
    if page is None:
        raise NotFound("Страница не найдена")
    new_title = normalize_title(title) if title is not None else page["title"]
    new_content = _check_content(content) if content is not None else page["content"]
    new_tags = normalize_tags(tags) if tags is not None else page["tags"]
    conn.execute(
        "UPDATE pages SET title = ?, content = ?, updated_at = ? WHERE id = ?",
        (new_title, new_content, _now(), page["id"]),
    )
    _set_tags(conn, page["id"], new_tags)
    conn.commit()
    return get_page(conn, path)


def delete_page(conn: sqlite3.Connection, path: str) -> None:
    path = normalize_path(path)
    cur = conn.execute("DELETE FROM pages WHERE path = ?", (path,))
    conn.commit()
    if cur.rowcount == 0:
        raise NotFound("Страница не найдена")


def _tags_map(conn: sqlite3.Connection) -> dict[int, list[str]]:
    result: dict[int, list[str]] = {}
    for row in conn.execute("SELECT page_id, tag FROM page_tags ORDER BY tag"):
        result.setdefault(row["page_id"], []).append(row["tag"])
    return result


def list_pages(conn: sqlite3.Connection, user: dict | None, tag: str | None = None) -> list[dict]:
    """Страницы, доступные пользователю (для reader только с тегом public)."""
    tags_map = _tags_map(conn)
    rows = conn.execute("SELECT id, path, title, created_at, updated_at FROM pages ORDER BY path").fetchall()
    result = []
    for row in rows:
        tags = tags_map.get(row["id"], [])
        if not permissions.can_read(user, tags):
            continue
        if tag and tag.lower() not in tags:
            continue
        result.append({
            "path": row["path"], "title": row["title"], "tags": tags,
            "created_at": row["created_at"], "updated_at": row["updated_at"],
        })
    return result


def make_snippet(content: str, query: str, radius: int = 60) -> str:
    index = content.lower().find(query.lower())
    if index < 0:
        return content[: 2 * radius].replace("\n", " ").strip()
    start = max(0, index - radius)
    end = min(len(content), index + len(query) + radius)
    text = content[start:end].replace("\n", " ").strip()
    return ("…" if start > 0 else "") + text + ("…" if end < len(content) else "")


def search(conn: sqlite3.Connection, query: str, user: dict | None, tag: str | None = None) -> list[dict]:
    """Поиск по заголовку и тексту (без учёта регистра, в том числе для кириллицы)."""
    query = (query or "").strip()
    if len(query) > 200:
        raise ValidationFailed("Слишком длинный поисковый запрос")
    if not query:
        if tag:
            return [{**p, "snippet": ""} for p in list_pages(conn, user, tag)]
        return []
    escaped = query.lower().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    pattern = f"%{escaped}%"
    rows = conn.execute(
        "SELECT id, path, title, content FROM pages "
        "WHERE PYLOWER(title) LIKE ? ESCAPE '\\' OR PYLOWER(content) LIKE ? ESCAPE '\\'",
        (pattern, pattern),
    ).fetchall()
    tags_map = _tags_map(conn)
    results = []
    for row in rows:
        tags = tags_map.get(row["id"], [])
        if not permissions.can_read(user, tags):
            continue
        if tag and tag.lower() not in tags:
            continue
        in_title = query.lower() in row["title"].lower()
        results.append((
            0 if in_title else 1, row["path"],
            {"path": row["path"], "title": row["title"], "tags": tags,
             "snippet": make_snippet(row["content"], query)},
        ))
    results.sort(key=lambda item: (item[0], item[1]))
    return [item[2] for item in results]


def list_all_tags(conn: sqlite3.Connection, user: dict | None) -> list[dict]:
    counter: Counter = Counter()
    for page in list_pages(conn, user):
        counter.update(page["tags"])
    return [{"tag": t, "count": c} for t, c in sorted(counter.items())]


def build_tree(pages: list[dict]) -> list[dict]:
    """Дерево по путям. Промежуточные узлы без страницы помечены exists=False."""
    root: dict = {}
    for page in pages:
        parts = page["path"].strip("/").split("/")
        level = root
        for i, segment in enumerate(parts):
            node = level.setdefault(segment, {
                "name": segment, "path": "/" + "/".join(parts[: i + 1]),
                "title": None, "exists": False, "_children": {},
            })
            if i == len(parts) - 1:
                node["title"], node["exists"] = page["title"], True
            level = node["_children"]

    def to_list(level: dict) -> list[dict]:
        return [
            {"name": n["name"], "path": n["path"], "title": n["title"],
             "exists": n["exists"], "children": to_list(n["_children"])}
            for _, n in sorted(level.items())
        ]

    return to_list(root)


def list_full_pages(conn: sqlite3.Connection) -> list[dict]:
    """Все страницы с содержимым и тегами (для экспорта; права проверяет вызывающий)."""
    tags_map = _tags_map(conn)
    rows = conn.execute("SELECT id, path, title, content FROM pages ORDER BY path").fetchall()
    return [{**dict(r), "tags": tags_map.get(r["id"], [])} for r in rows]


def stats(conn: sqlite3.Connection) -> dict:
    """Статистика wiki: общее число страниц, страниц с тегами, пользователей."""
    pages_count = conn.execute("SELECT COUNT(*) FROM pages").fetchone()[0]
    tagged_count = conn.execute("SELECT COUNT(DISTINCT page_id) FROM page_tags").fetchone()[0]
    users_count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    return {"pages": pages_count, "tagged": tagged_count, "users": users_count}
