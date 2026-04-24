import logging
import sys
from datetime import datetime, timezone
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.config import Settings
from app.database import Database
from app.bind.config_manager import ConfigManager
from app.services.view_service import ViewService
from app.services.zone_service import ZoneService
from app.services.record_service import RecordService
from app.api.routes import router
from app.api.middleware import AuthMiddleware


def _setup_logging(settings: Settings) -> None:
    log_level = getattr(logging, settings.log_level.upper(), logging.INFO)

    if settings.log_format == "json":
        formatter = logging.Formatter(
            '{"time":"%(asctime)s","level":"%(levelname)s","logger":"%(name)s","message":"%(message)s"}'
        )
    else:
        formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)

    root = logging.getLogger()
    root.setLevel(log_level)
    root.handlers.clear()
    root.addHandler(handler)

    logging.getLogger("uvicorn.access").handlers.clear()


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = app.state.settings
    db = Database(settings.db_path)
    db.run_migrations()
    cm = ConfigManager(settings, db)
    app.state.db = db
    app.state.cm = cm
    app.state.view_svc = ViewService(db, cm)
    app.state.zone_svc = ZoneService(db, cm)
    app.state.record_svc = RecordService(db, cm)
    yield


def create_app(settings: Settings | None = None) -> FastAPI:
    if settings is None:
        settings = Settings()
    _setup_logging(settings)

    app = FastAPI(
        title="DNS Manager API",
        version="1.0.0",
        lifespan=lifespan,
    )
    app.state.settings = settings

    origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
    allow_creds = "*" not in origins

    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=allow_creds,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Accept", "Authorization", "Content-Type", "X-CSRF-Token"],
        expose_headers=["Link"],
        max_age=300,
    )

    if settings.auth_enabled:
        app.add_middleware(AuthMiddleware, admin_key=settings.auth_admin_key, read_key=settings.auth_read_key)

    app.include_router(router, prefix="/api/v1")

    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        start = datetime.now(timezone.utc)
        response = await call_next(request)
        duration = (datetime.now(timezone.utc) - start).total_seconds() * 1000
        logging.getLogger("dns-manager").info(
            "%s %s %d %.0fms",
            request.method,
            request.url.path,
            response.status_code,
            duration,
        )
        return response

    @app.get("/health")
    async def health_check():
        bind9_status = "unknown"
        try:
            cm = getattr(app.state, "cm", None)
            if cm:
                bind9_status = cm.status()
        except Exception:
            bind9_status = "unreachable"

        db_ok = False
        try:
            app.state.db.list_views()
            db_ok = True
        except Exception:
            pass

        return {
            "status": "ok",
            "time": datetime.now(timezone.utc).isoformat(),
            "bind9": bind9_status,
            "db": "connected" if db_ok else "error",
        }

    return app
