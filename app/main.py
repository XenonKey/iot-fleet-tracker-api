from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import engine
from app.routers.telemetry import router as telemetry_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Schema is managed by Alembic -- run `uv run alembic upgrade head`
    # before starting the app (see README).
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
