"""FastAPI application factory."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI

from config.settings import get_settings
from src.api.endpoints import router as api_router
from src.api.webhooks import router as webhook_router


@asynccontextmanager
async def lifespan(app: FastAPI):  # type: ignore[no-untyped-def]
    """Startup / shutdown lifecycle."""
    # Startup: nothing heavy needed — DB pool is lazy
    yield
    # Shutdown: dispose of async engine
    from src.models.database import async_engine

    await async_engine.dispose()


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "Query intelligence layer for the HousingMind ecosystem. "
            "Aggregates anonymized query metadata to identify regulatory "
            "friction points and emerging policy trends."
        ),
        lifespan=lifespan,
    )

    app.include_router(api_router, prefix="/api/v1")
    app.include_router(webhook_router, prefix="/webhooks")

    @app.get("/health")
    async def health_check() -> dict[str, str]:
        return {"status": "ok", "version": settings.app_version}

    return app


app = create_app()
