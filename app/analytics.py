from datetime import datetime

from app.config import settings
from app.models import TelemetryData
from app.schemas import CarReport, FuelDropEvent


def build_car_report(car_id: str, start: datetime, end: datetime, records: list[TelemetryData]) -> CarReport:

    speeds = [record.speed for record in records]
    fuel_drop_events = _detect_fuel_drops(records)

    return CarReport(
        car_id=car_id,
        period_start=start,
        period_end=end,
        data_points=len(records),
        average_speed=round(sum(speeds) / len(speeds), 2),
        max_speed=round(max(speeds), 2),
        fuel_theft_suspected=len(fuel_drop_events) > 0,
        fuel_drop_events=fuel_drop_events,
    )


def _detect_fuel_drops(records: list[TelemetryData]) -> list[FuelDropEvent]:

    events: list[FuelDropEvent] = []

    for previous, current in zip(records, records[1:]):
        minutes_elapsed = (current.timestamp - previous.timestamp).total_seconds() / 60
        fuel_drop = previous.fuel_level - current.fuel_level

        is_fast_enough = minutes_elapsed <= settings.fuel_drop_window_minutes
        is_sharp_enough = fuel_drop >= settings.fuel_drop_threshold_percent

        if is_fast_enough and is_sharp_enough:
            events.append(
                FuelDropEvent(
                    from_timestamp=previous.timestamp,
                    to_timestamp=current.timestamp,
                    fuel_before=previous.fuel_level,
                    fuel_after=current.fuel_level,
                    drop_percent=round(fuel_drop, 2),
                )
            )

    return events
