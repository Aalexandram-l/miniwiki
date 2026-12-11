"""Экспорт всех страниц в zip: структура каталогов повторяет пути страниц."""
import io
import json
import sqlite3
import zipfile

from . import pages as pages_svc


def page_to_markdown_file(page: dict) -> str:
    tags = ", ".join(page["tags"])
    front = f"---\ntitle: {json.dumps(page['title'], ensure_ascii=False)}\ntags: [{tags}]\n---\n\n"
    return front + page["content"]


def build_export_zip(conn: sqlite3.Connection) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for page in pages_svc.list_full_pages(conn):
            # путь уже прошёл normalize_path(): только [a-z0-9_-] и '/', выход за каталог невозможен
            archive.writestr(page["path"].lstrip("/") + ".md", page_to_markdown_file(page).encode("utf-8"))
    return buffer.getvalue()
