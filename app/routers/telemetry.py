from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app import analytics, crud
from app.database import get_session_db
from app.models import TelemetryData
from app.schemas import CarReport, TelemetryCreate, TelemetryRead

router = APIRouter(prefix="/api/v1", tags=["telemetry"])


@router.post("/telemetry", response_model=TelemetryRead, status_code=201)
async def ingest_telemetry(payload: TelemetryCreate, session: AsyncSession = Depends(get_session_db)) -> TelemetryData:
    record = await crud.create_telemetry(session, payload)
    return record


@router.get("/report/{car_id}", response_model=CarReport)
async def get_car_report(
    car_id: str,
    start: datetime = Query(..., description="Start of the time range (ISO 8601)"),
    end: datetime = Query(..., description="End of the time range (ISO 8601)"),
    session: AsyncSession = Depends(get_session_db),
) -> CarReport:
    if start >= end:
        raise HTTPException(status_code=400, detail="`start` must be before `end`")

    records = await crud.get_telemetry_in_range(session, car_id, start, end)
    if not records:
        raise HTTPException(
            status_code=404,
            detail=f"No telemetry found for car_id='{car_id}' in the given range",
        )

    return analytics.build_car_report(car_id, start, end, records)
