"""Точка входа. Запуск: uvicorn app.main:create_app --factory"""
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.sessions import SessionMiddleware

from .config import Settings, load_settings
from .db import connect, init_db
from .deps import LoginRequired
from .errors import ServiceError
from .routers import api, web
from .services.users import ensure_admin
from .templating import BASE_DIR, templates


def _error_response(request: Request, status_code: int, message: str):
    if request.url.path.startswith("/api"):
        return JSONResponse({"detail": message}, status_code=status_code)
    return templates.TemplateResponse(
        request, "error.html", {"user": None, "tree": [], "code": status_code, "message": message},
        status_code=status_code,
    )


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or load_settings()
    init_db(settings.database_path)
    conn = connect(settings.database_path)
    try:
        ensure_admin(conn, settings.admin_username, settings.admin_password)
    finally:
        conn.close()

    app = FastAPI(
        title="MiniWiki", version="1.0.0",
        description="Упрощённый аналог Wiki.js. Сессия по cookie: сначала POST /api/auth/login.",
        docs_url="/api/docs", redoc_url=None, openapi_url="/api/openapi.json",
    )
    app.state.settings = settings
    app.add_middleware(
        SessionMiddleware, secret_key=settings.secret_key, session_cookie="miniwiki_session",
        same_site="lax", https_only=settings.cookie_secure, max_age=7 * 24 * 3600,
    )
    app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")

    @app.get("/health", tags=["system"])
    def health():
        return {"status": "ok"}

    @app.exception_handler(ServiceError)
    async def service_error_handler(request: Request, exc: ServiceError):
        return _error_response(request, exc.status_code, exc.message)

    @app.exception_handler(StarletteHTTPException)
    async def http_error_handler(request: Request, exc: StarletteHTTPException):
        return _error_response(request, exc.status_code, str(exc.detail))

    @app.exception_handler(LoginRequired)
    async def login_required_handler(request: Request, exc: LoginRequired):
        return RedirectResponse("/login", status_code=303)

    app.include_router(api.router)
    app.include_router(web.router)  # последним: содержит catch-all /{path:path}
    return app
