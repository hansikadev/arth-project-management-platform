"""FastAPI application factory."""
import logging
import time
import uuid

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.core.logging_config import configure_logging
from app.database.connection import engine
from app.routers import auth, dashboard, projects, tasks, users

configure_logging()
logger = logging.getLogger("app.http")

DESCRIPTION = """
Lightweight Jira/Trello-style project management API.

**Auth:** call `POST /api/auth/login`, then click **Authorize** and paste the `access_token`.

**Authorization:** every protected operation goes through one PBAC entry point,
`authorize(user, action, resource)`, whose rules live in `app/authorization/policies.json`.
Denials return **403**; a task that fails the completion policy returns **422** with the reasons.
"""


def create_app() -> FastAPI:
    app = FastAPI(title=settings.APP_NAME, version="1.0.0", description=DESCRIPTION)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID"],
    )

    @app.middleware("http")
    async def request_logging(request: Request, call_next):
        request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]
        start = time.perf_counter()
        response = await call_next(request)
        elapsed = (time.perf_counter() - start) * 1000
        response.headers["X-Request-ID"] = request_id
        if request.url.path != "/api/health":
            logger.info("%s %s %s %.1fms rid=%s", request.method, request.url.path, response.status_code, elapsed, request_id)
        return response

    register_exception_handlers(app)

    for router in (auth.router, users.router, projects.router, tasks.router, dashboard.router):
        app.include_router(router)

    @app.get("/api/health", tags=["Health"], summary="Liveness and database connectivity")
    def health():
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {"success": True, "message": "OK", "data": {"status": "healthy", "environment": settings.ENVIRONMENT}}

    return app


app = create_app()
