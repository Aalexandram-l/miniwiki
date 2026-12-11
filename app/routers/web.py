"""HTML-интерфейс (Jinja2 + HTMX). Служебные маршруты начинаются с /_/, просмотр страницы последний."""
from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from .. import permissions
from ..deps import current_user, get_conn, web_admin, web_user, web_writer
from ..errors import NotFound, ServiceError, ValidationFailed
from ..services import export as export_svc
from ..services import pages as pages_svc
from ..services import users as users_svc
from ..services.markdown import render_markdown
from ..templating import templates

router = APIRouter()


def _ctx(conn, user, **extra) -> dict:
    tree = pages_svc.build_tree(pages_svc.list_pages(conn, user)) if user else []
    return {"user": user, "tree": tree, **extra}


# ---------- вход и выход ----------
@router.get("/login", response_class=HTMLResponse)
def login_form(request: Request, user=Depends(current_user)):
    if user:
        return RedirectResponse("/", status_code=303)
    return templates.TemplateResponse(request, "login.html", {"user": None, "error": None})


@router.post("/login", response_class=HTMLResponse)
def login_submit(
    request: Request, username: str = Form(...), password: str = Form(...), conn=Depends(get_conn)
):
    user = users_svc.authenticate(conn, username, password)
    if user is None:
        return templates.TemplateResponse(
            request, "login.html",
            {"user": None, "error": "Неверное имя пользователя или пароль"}, status_code=401,
        )
    request.session.clear()
    request.session["uid"] = user["id"]
    return RedirectResponse("/", status_code=303)


@router.post("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse("/login", status_code=303)


# ---------- главная, поиск ----------
@router.get("/", response_class=HTMLResponse)
def home(request: Request, conn=Depends(get_conn), user=Depends(web_user)):
    return templates.TemplateResponse(
        request, "home.html", _ctx(conn, user, tags=pages_svc.list_all_tags(conn, user))
    )


@router.get("/_/search", response_class=HTMLResponse)
def search_page(
    request: Request, q: str = "", tag: str | None = None, conn=Depends(get_conn), user=Depends(web_user)
):
    try:
        results, error = pages_svc.search(conn, q, user, tag), None
    except ValidationFailed as exc:
        results, error = [], exc.message
    return templates.TemplateResponse(
        request, "search.html", _ctx(conn, user, q=q, tag=tag, results=results, error=error)
    )


# ---------- создание, редактирование, удаление ----------
def _render_editor(request, conn, user, mode, action, form, error=None, status_code=200):
    return templates.TemplateResponse(
        request, "edit.html",
        _ctx(conn, user, mode=mode, action=action, form=form, error=error), status_code=status_code,
    )


@router.get("/_/new", response_class=HTMLResponse)
def new_form(request: Request, parent: str = "", conn=Depends(get_conn), user=Depends(web_writer)):
    prefix = (parent.rstrip("/") + "/") if parent.startswith("/") else ""
    form = {"path": prefix, "title": "", "tags": "", "content": ""}
    return _render_editor(request, conn, user, "new", "/_/new", form)


@router.post("/_/new", response_class=HTMLResponse)
def new_submit(
    request: Request, path: str = Form(""), title: str = Form(""), tags: str = Form(""),
    content: str = Form(""), conn=Depends(get_conn), user=Depends(web_writer),
):
    try:
        page = pages_svc.create_page(conn, path, title, content, pages_svc.parse_tags_csv(tags))
    except ServiceError as exc:
        form = {"path": path, "title": title, "tags": tags, "content": content}
        return _render_editor(request, conn, user, "new", "/_/new", form, exc.message, exc.status_code)
    return RedirectResponse(page["path"], status_code=303)


@router.post("/_/preview", response_class=HTMLResponse)
def preview(content: str = Form(""), user=Depends(web_writer)):
    return HTMLResponse(render_markdown(content))


@router.get("/_/export")
def export_zip(conn=Depends(get_conn), user=Depends(web_admin)):
    return Response(
        content=export_svc.build_export_zip(conn),
        media_type="application/zip",
        headers={"Content-Disposition": 'attachment; filename="miniwiki-export.zip"'},
    )


@router.get("/_/edit/{path:path}", response_class=HTMLResponse)
def edit_form(path: str, request: Request, conn=Depends(get_conn), user=Depends(web_writer)):
    norm = pages_svc.normalize_path(path)
    page = pages_svc.get_page(conn, norm)
    if page is None:
        raise NotFound("Страница не найдена")
    form = {"path": page["path"], "title": page["title"], "tags": ", ".join(page["tags"]),
            "content": page["content"]}
    return _render_editor(request, conn, user, "edit", f"/_/edit{page['path']}", form)


@router.post("/_/edit/{path:path}", response_class=HTMLResponse)
def edit_submit(
    path: str, request: Request, title: str = Form(""), tags: str = Form(""), content: str = Form(""),
    conn=Depends(get_conn), user=Depends(web_writer),
):
    norm = pages_svc.normalize_path(path)
    try:
        page = pages_svc.update_page(conn, norm, title, content, pages_svc.parse_tags_csv(tags))
    except ServiceError as exc:
        if exc.status_code == 404:
            raise
        form = {"path": norm, "title": title, "tags": tags, "content": content}
        return _render_editor(request, conn, user, "edit", f"/_/edit{norm}", form, exc.message, exc.status_code)
    return RedirectResponse(page["path"], status_code=303)


@router.post("/_/delete/{path:path}")
def delete_submit(path: str, conn=Depends(get_conn), user=Depends(web_writer)):
    pages_svc.delete_page(conn, path)
    return RedirectResponse("/", status_code=303)


# ---------- управление пользователями (admin) ----------
@router.get("/_/users", response_class=HTMLResponse)
def users_page(request: Request, conn=Depends(get_conn), user=Depends(web_admin)):
    users_list = users_svc.list_users(conn)
    return templates.TemplateResponse(
        request, "users.html", _ctx(conn, user, users=users_list)
    )


@router.post("/_/users", response_class=HTMLResponse)
def create_user_submit(
    request: Request,
    username: str = Form(""),
    password: str = Form(""),
    role: str = Form("reader"),
    conn=Depends(get_conn),
    user=Depends(web_admin),
):
    try:
        users_svc.create_user(conn, username, password, role)
    except ServiceError as exc:
        users_list = users_svc.list_users(conn)
        return templates.TemplateResponse(
            request, "users.html",
            _ctx(conn, user, users=users_list, error=exc.message, form={"username": username, "role": role}),
            status_code=exc.status_code,
        )
    return RedirectResponse("/_/users", status_code=303)


@router.post("/_/users/{username}/delete")
def delete_user_submit(username: str, conn=Depends(get_conn), user=Depends(web_admin)):
    users_svc.delete_user(conn, username)
    return RedirectResponse("/_/users", status_code=303)


# ---------- просмотр страницы (catch-all, должен быть последним) ----------
@router.get("/{path:path}", response_class=HTMLResponse)
def view_page(path: str, request: Request, conn=Depends(get_conn), user=Depends(web_user)):
    try:
        norm = pages_svc.normalize_path(path)
    except ValidationFailed:
        raise NotFound("Страница не найдена")
    page = pages_svc.get_page(conn, norm)
    if page is None:
        raise NotFound("Страница не найдена")
    if not permissions.can_read(user, page["tags"]):
        raise HTTPException(status_code=403, detail="Нет доступа к странице")
    return templates.TemplateResponse(
        request, "page.html",
        _ctx(conn, user, page=page, html=render_markdown(page["content"]),
             can_edit=permissions.can_write(user)),
    )
