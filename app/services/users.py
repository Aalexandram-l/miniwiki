"""Пользователи: создание, проверка пароля, bootstrap администратора."""
import re
import sqlite3

from .. import permissions
from ..errors import Conflict, NotFound, ValidationFailed
from ..security import hash_password, verify_password

USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,50}$")


def create_user(conn: sqlite3.Connection, username: str, password: str, role: str) -> dict:
    if not USERNAME_RE.match(username or ""):
        raise ValidationFailed("Имя пользователя: 3-50 символов (латиница, цифры, . _ -)")
    if not 8 <= len(password or "") <= 128:
        raise ValidationFailed("Пароль: от 8 до 128 символов")
    if role not in permissions.ROLES:
        raise ValidationFailed("Роль должна быть admin, editor или reader")
    if conn.execute("SELECT 1 FROM users WHERE username = ?", (username,)).fetchone():
        raise Conflict("Пользователь с таким именем уже существует")
    cur = conn.execute(
        "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
        (username, hash_password(password), role),
    )
    conn.commit()
    return {"id": cur.lastrowid, "username": username, "role": role}


def authenticate(conn: sqlite3.Connection, username: str, password: str) -> dict | None:
    row = conn.execute(
        "SELECT id, username, role, password_hash FROM users WHERE username = ?", (username,)
    ).fetchone()
    if row is None or not verify_password(row["password_hash"], password):
        return None
    return {"id": row["id"], "username": row["username"], "role": row["role"]}


def list_users(conn: sqlite3.Connection) -> list[dict]:
    rows = conn.execute("SELECT id, username, role FROM users ORDER BY username").fetchall()
    return [dict(r) for r in rows]


def delete_user(conn: sqlite3.Connection, username: str) -> None:
    """Удаляет пользователя по username. Если не найден — raises NotFound."""
    cur = conn.execute("DELETE FROM users WHERE username = ?", (username,))
    conn.commit()
    if cur.rowcount == 0:
        raise NotFound("Пользователь не найден")


def update_user_role(conn: sqlite3.Connection, username: str, role: str) -> dict:
    """Меняет роль пользователя. Возвращает обновлённый dict {id, username, role}."""
    if role not in permissions.ROLES:
        raise ValidationFailed("Роль должна быть admin, editor или reader")
    cur = conn.execute(
        "UPDATE users SET role = ? WHERE username = ?",
        (role, username),
    )
    conn.commit()
    if cur.rowcount == 0:
        raise NotFound("Пользователь не найден")
    row = conn.execute("SELECT id, username, role FROM users WHERE username = ?", (username,)).fetchone()
    return dict(row)


def ensure_admin(conn: sqlite3.Connection, username: str, password: str) -> None:
    """Создаёт администратора при старте, если пользователя с таким именем нет."""
    if conn.execute("SELECT 1 FROM users WHERE username = ?", (username,)).fetchone():
        return
    create_user(conn, username, password, "admin")
