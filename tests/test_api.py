from datetime import datetime, timedelta, timezone

BASE_TIME = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)


def packet(minutes_offset: float = 0, fuel_level: float = 80.0, car_id: str = "car-001") -> dict:
    return {
        "car_id": car_id,
        "latitude": 41.7151,
        "longitude": 44.8271,
        "speed": 60.0,
        "fuel_level": fuel_level,
        "timestamp": (BASE_TIME + timedelta(minutes=minutes_offset)).isoformat(),
    }


async def test_health(client):
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


async def test_ingest_valid_packet_returns_201_with_id(client):
    response = await client.post("/api/v1/telemetry", json=packet())
    assert response.status_code == 201
    body = response.json()
    assert body["car_id"] == "car-001"
    assert "id" in body  # db.refresh worked


async def test_ingest_invalid_latitude_returns_422(client):
    bad = packet()
    bad["latitude"] = 200  # schema says le=90 -> rejected
    response = await client.post("/api/v1/telemetry", json=bad)
    assert response.status_code == 422


async def test_report_start_after_end_returns_400(client):
    response = await client.get(
        "/api/v1/report/car-001",
        params={"start": "2026-01-02T00:00:00Z", "end": "2026-01-01T00:00:00Z"},
    )
    assert response.status_code == 400


async def test_report_unknown_car_returns_404(client):
    response = await client.get(
        "/api/v1/report/ghost-car",
        params={"start": "2026-01-01T00:00:00Z", "end": "2026-01-02T00:00:00Z"},
    )
    assert response.status_code == 404


async def test_report_detects_planted_fuel_theft(client):

    await client.post("/api/v1/telemetry", json=packet(minutes_offset=0, fuel_level=80.0))
    await client.post("/api/v1/telemetry", json=packet(minutes_offset=5, fuel_level=62.0))  # theft-like cliff 5 minutes later

    response = await client.get(
        "/api/v1/report/car-001",
        params={"start": "2026-01-01T00:00:00Z", "end": "2026-01-01T23:59:59Z"},
    )
    assert response.status_code == 200
    report = response.json()
    assert report["data_points"] == 2
    assert report["fuel_theft_suspected"] is True
    assert len(report["fuel_drop_events"]) == 1
    assert report["fuel_drop_events"][0]["drop_percent"] == 18.0
