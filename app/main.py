from contextlib import asynccontextmanager

from fastapi import FastAPI

from app import models  # noqa: F401  (import registers TelemetryData with Base.metadata)
from app.database import Base, engine
from app.routers.telemetry import router as telemetry_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # In prod should be replaced by Alembic migrations.
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield

    await engine.dispose()


app = FastAPI(
    title="IoT Fleet Tracker API",
    description="Async telemetry ingestion + reporting API for a vehicle fleet.",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(telemetry_router)


@app.get("/health", tags=["health"])
async def health_check():
    return {"status": "ok"}
