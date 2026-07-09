import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class TelemetryCreate(BaseModel):
    car_id: str = Field(..., examples=["car-001"])
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    speed: float = Field(..., ge=0, description="Speed in km/h")
    fuel_level: float = Field(..., ge=0, le=100, description="Fuel level in percent")
    timestamp: datetime | None = None


class TelemetryRead(BaseModel):
    id: uuid.UUID
    car_id: str
    latitude: float
    longitude: float
    speed: float
    fuel_level: float
    timestamp: datetime

    model_config = ConfigDict(from_attributes=True)


class FuelDropEvent(BaseModel):
    from_timestamp: datetime
    to_timestamp: datetime
    fuel_before: float
    fuel_after: float
    drop_percent: float


class CarReport(BaseModel):
    car_id: str
    period_start: datetime
    period_end: datetime
    data_points: int
    average_speed: float
    max_speed: float
    fuel_theft_suspected: bool
    fuel_drop_events: list[FuelDropEvent]
