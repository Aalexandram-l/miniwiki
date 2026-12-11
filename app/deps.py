"""Зависимости FastAPI: соединение с БД, текущий пользователь, проверки ролей."""
from fastapi import Depends, HTTPException, Request

from . import permissions
from .db import connect


class LoginRequired(Exception):
    """Web-маршрут без сессии: обработчик в main.py делает редирект на /login."""


def get_conn(request: Request):
    conn = connect(request.app.state.settings.database_path)
    try:
        yield conn
    finally:
        conn.close()


def current_user(request: Request, conn=Depends(get_conn)) -> dict | None:
    user_id = request.session.get("uid")
    if user_id is None:
        return None
    row = conn.execute("SELECT id, username, role FROM users WHERE id = ?", (user_id,)).fetchone()
    return dict(row) if row else None


# --- API: 401/403 в JSON ---
def api_user(user=Depends(current_user)) -> dict:
    if user is None:
        raise HTTPException(status_code=401, detail="Требуется вход")
    return user


def require_writer(user=Depends(api_user)) -> dict:
    if not permissions.can_write(user):
        raise HTTPException(status_code=403, detail="Недостаточно прав")
    return user


def require_admin(user=Depends(api_user)) -> dict:
    if not permissions.is_admin(user):
        raise HTTPException(status_code=403, detail="Требуется роль admin")
    return user


# --- Web: редирект на /login или HTML-страница ошибки ---
def web_user(user=Depends(current_user)) -> dict:
    if user is None:
        raise LoginRequired()
    return user


def web_writer(user=Depends(web_user)) -> dict:
    if not permissions.can_write(user):
        raise HTTPException(status_code=403, detail="Недостаточно прав")
    return user


def web_admin(user=Depends(web_user)) -> dict:
    if not permissions.is_admin(user):
        raise HTTPException(status_code=403, detail="Требуется роль admin")
    return user
