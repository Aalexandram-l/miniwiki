"""REST API MiniWiki. Документация: /api/docs."""
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field

from .. import permissions
from ..deps import api_user, get_conn, require_admin, require_writer
from ..errors import NotFound
from ..services import export as export_svc
from ..services import pages as pages_svc
from ..services import users as users_svc
from ..services.markdown import render_markdown

router = APIRouter(prefix="/api")


class LoginIn(BaseModel):
    username: str = Field(max_length=100)
    password: str = Field(max_length=200)


class PageIn(BaseModel):
    path: str = Field(max_length=250)
    title: str = Field(max_length=300)
    content: str = ""
    tags: list[str] = Field(default_factory=list, max_length=50)


class PageUpdate(BaseModel):
    title: str | None = Field(default=None, max_length=300)
    content: str | None = None
    tags: list[str] | None = Field(default=None, max_length=50)


class RenderIn(BaseModel):
    markdown: str = ""


class UserIn(BaseModel):
    username: str = Field(max_length=100)
    password: str = Field(max_length=200)
    role: Literal["admin", "editor", "reader"]


def _page_out(page: dict) -> dict:
    return {
        "path": page["path"], "title": page["title"], "tags": page["tags"],
        "content": page["content"], "html": render_markdown(page["content"]),
        "created_at": page["created_at"], "updated_at": page["updated_at"],
    }


# ---------- auth ----------
@router.post("/auth/login", tags=["auth"])
def login(data: LoginIn, request: Request, conn=Depends(get_conn)):
    user = users_svc.authenticate(conn, data.username, data.password)
    if user is None:
        raise HTTPException(status_code=401, detail="Неверное имя пользователя или пароль")
    request.session.clear()
    request.session["uid"] = user["id"]
    return user


@router.post("/auth/logout", status_code=204, tags=["auth"])
def logout(request: Request):
    request.session.clear()
    return Response(status_code=204)


@router.get("/auth/me", tags=["auth"])
def me(user=Depends(api_user)):
    return user


# ---------- pages ----------
@router.get("/pages", tags=["pages"])
def list_pages(tag: str | None = None, conn=Depends(get_conn), user=Depends(api_user)):
    return pages_svc.list_pages(conn, user, tag)


@router.post("/pages", status_code=201, tags=["pages"])
def create_page(data: PageIn, conn=Depends(get_conn), user=Depends(require_writer)):
    return _page_out(pages_svc.create_page(conn, data.path, data.title, data.content, data.tags))


@router.get("/pages/{path:path}", tags=["pages"])
def read_page(path: str, conn=Depends(get_conn), user=Depends(api_user)):
    page = pages_svc.get_page(conn, pages_svc.normalize_path(path))
    if page is None:
        raise NotFound("Страница не найдена")
    if not permissions.can_read(user, page["tags"]):
        raise HTTPException(status_code=403, detail="Нет доступа к странице")
    return _page_out(page)


@router.put("/pages/{path:path}", tags=["pages"])
def update_page(path: str, data: PageUpdate, conn=Depends(get_conn), user=Depends(require_writer)):
    page = pages_svc.update_page(conn, path, data.title, data.content, data.tags)
    return _page_out(page)


@router.delete("/pages/{path:path}", status_code=204, tags=["pages"])
def delete_page(path: str, conn=Depends(get_conn), user=Depends(require_writer)):
    pages_svc.delete_page(conn, path)
    return Response(status_code=204)


# ---------- search, tags, tree, render ----------
@router.get("/search", tags=["search"])
def search(q: str = "", tag: str | None = None, conn=Depends(get_conn), user=Depends(api_user)):
    return pages_svc.search(conn, q, user, tag)


@router.get("/tags", tags=["search"])
def tags(conn=Depends(get_conn), user=Depends(api_user)):
    return pages_svc.list_all_tags(conn, user)


@router.get("/tree", tags=["search"])
def tree(conn=Depends(get_conn), user=Depends(api_user)):
    return pages_svc.build_tree(pages_svc.list_pages(conn, user))


# ---------- stats ----------
@router.get("/stats", tags=["stats"])
def stats(conn=Depends(get_conn), user=Depends(require_writer)):
    return pages_svc.stats(conn)


@router.post("/render", tags=["pages"])
def render(data: RenderIn, user=Depends(require_writer)):
    return {"html": render_markdown(data.markdown)}


# ---------- export (admin) ----------
@router.get("/export", tags=["admin"])
def export(conn=Depends(get_conn), user=Depends(require_admin)):
    return Response(
        content=export_svc.build_export_zip(conn),
        media_type="application/zip",
        headers={"Content-Disposition": 'attachment; filename="miniwiki-export.zip"'},
    )


# ---------- users (admin) ----------
@router.post("/users", status_code=201, tags=["admin"])
def create_user(data: UserIn, conn=Depends(get_conn), user=Depends(require_admin)):
    return users_svc.create_user(conn, data.username, data.password, data.role)


@router.get("/users", tags=["admin"])
def list_users(conn=Depends(get_conn), user=Depends(require_admin)):
    return users_svc.list_users(conn)


@router.delete("/users/{username}", status_code=204, tags=["admin"])
def delete_user_api(username: str, conn=Depends(get_conn), user=Depends(require_admin)):
    users_svc.delete_user(conn, username)
    return Response(status_code=204)


@router.put("/users/{username}", tags=["admin"])
def update_user_role_api(username: str, data: UserIn, conn=Depends(get_conn), user=Depends(require_admin)):
    return users_svc.update_user_role(conn, username, data.role)
