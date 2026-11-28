from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import database
from app.config import Settings, load_settings
from app.routers import admin, menu, orders
from app.seed import seed_if_empty


def create_app(
    database_url: str | None = None,
    admin_api_key: str | None = None,
) -> FastAPI:
    settings = load_settings(database_url=database_url, admin_api_key=admin_api_key)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        database.init_db(app.state.settings.database_url)
        assert database.SessionLocal is not None
        with database.SessionLocal() as db:
            seed_if_empty(db)
        yield

    app = FastAPI(
        title="Пиццерия",
        summary="API меню и заказов для сайта пиццерии",
        version="1.0.0",
        lifespan=lifespan,
    )
    app.state.settings = settings
    _add_cors(app, settings)
    app.include_router(menu.router, prefix="/api")
    app.include_router(orders.router, prefix="/api")
    app.include_router(admin.router, prefix="/api/admin")

    @app.get("/health", tags=["Служебное"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/", include_in_schema=False)
    def root() -> dict[str, str]:
        return {"service": "pizzeria", "docs": "/docs"}

    return app


def _add_cors(app: FastAPI, settings: Settings) -> None:
    raw = settings.cors_origins.strip()
    origins = ["*"] if raw == "*" else [item.strip() for item in raw.split(",") if item.strip()]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )


app = create_app()
