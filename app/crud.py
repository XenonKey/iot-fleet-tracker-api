from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import TelemetryData
from app.schemas import TelemetryCreate


async def create_telemetry(db: AsyncSession, payload: TelemetryCreate) -> TelemetryData:
    record = TelemetryData(
        car_id=payload.car_id,
        latitude=payload.latitude,
        longitude=payload.longitude,
        speed=payload.speed,
        fuel_level=payload.fuel_level,
        timestamp=payload.timestamp or datetime.now(timezone.utc),
    )
    db.add(record)
    await db.commit()
    await db.refresh(record)
    return record


async def get_telemetry_in_range(db: AsyncSession, car_id: str, start: datetime, end: datetime) -> list[TelemetryData]:

    stmt = (
        select(TelemetryData)
        .where(
            TelemetryData.car_id == car_id,
            TelemetryData.timestamp >= start,
            TelemetryData.timestamp <= end,
        )
        .order_by(TelemetryData.timestamp.asc())
    )
    result = await db.execute(stmt)
    return list(result.scalars().all())
