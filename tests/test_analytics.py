from datetime import datetime, timedelta, timezone

from app.analytics import _detect_fuel_drops
from app.models import TelemetryData

BASE_TIME = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)


def make_record(minutes_offset: float, fuel_level: float) -> TelemetryData:
    """Helper: a reading `minutes_offset` minutes after BASE_TIME."""
    return TelemetryData(
        car_id="car-001",
        latitude=41.7151,
        longitude=44.8271,
        speed=50.0,
        fuel_level=fuel_level,
        timestamp=BASE_TIME + timedelta(minutes=minutes_offset),
    )


def test_gradual_consumption_is_not_flagged():
    records = [make_record(0, 80.0), make_record(10, 79.0), make_record(20, 78.0)]
    assert _detect_fuel_drops(records) == []


def test_sharp_fast_drop_is_flagged():
    # 15% drop in 5 minutes -> theft-like
    records = [make_record(0, 80.0), make_record(5, 65.0)]
    events = _detect_fuel_drops(records)
    assert len(events) == 1
    assert events[0].drop_percent == 15.0
    assert events[0].fuel_before == 80.0
    assert events[0].fuel_after == 65.0


def test_sharp_but_slow_drop_is_not_flagged():
    # 20% drop, but over an hour -> just a long drive
    records = [make_record(0, 80.0), make_record(60, 60.0)]
    assert _detect_fuel_drops(records) == []


def test_refueling_is_not_flagged():
    # fuel going UP must never be an "event"
    records = [make_record(0, 40.0), make_record(5, 95.0)]
    assert _detect_fuel_drops(records) == []


def test_boundary_drop_exactly_at_threshold_is_flagged():
    # drop == 10.0 and gap == 15 min: both comparisons are inclusive (>=, <=)
    records = [make_record(0, 80.0), make_record(15, 70.0)]
    assert len(_detect_fuel_drops(records)) == 1


def test_single_reading_produces_no_events():
    assert _detect_fuel_drops([make_record(0, 80.0)]) == []


def test_two_separate_drops_produce_two_events():
    records = [
        make_record(0, 90.0),
        make_record(5, 75.0),  # drop 1
        make_record(10, 74.0),  # normal
        make_record(15, 60.0),  # drop 2
    ]
    assert len(_detect_fuel_drops(records)) == 2
