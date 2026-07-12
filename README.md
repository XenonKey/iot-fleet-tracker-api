# IoT Fleet Tracker API

A small, production-shaped pet project that simulates a telematics backend
similar to what companies like Gurtam (Wialon) build: vehicles send GPS/fuel
telemetry to an API, and the API can report on driving behavior and flag
possible fuel theft.

Built to demonstrate **async Python** end-to-end: async web framework, async
ORM, async DB driver, and an async load-testing client.

## Tech stack

- Python 3.11, FastAPI
- SQLAlchemy 2.0 (async ORM)
- asyncpg (async PostgreSQL driver)
- Pydantic v2 (request/response validation)
- Docker / docker-compose
- httpx (async HTTP client, used by the vehicle simulator)

## Project structure

```
IoT_Fleet_Tracker_API/
├── app/
│   ├── main.py               # FastAPI app + startup
│   ├── config.py             # Settings (env vars / .env)
│   ├── database.py           # Async engine/session setup
│   ├── models.py             # SQLAlchemy ORM model: TelemetryData
│   ├── schemas.py            # Pydantic request/response models
│   ├── crud.py                # DB read/write functions
│   ├── analytics.py          # Average speed + fuel-theft detection logic
│   └── routers/
│       └── telemetry.py      # POST /telemetry, GET /report/{car_id}
├── migrations/
│   └── ...
├── alembic.ini
├── simulator/
│   └── simulate_vehicles.py  # Simulates 10 vehicles sending data concurrently
├── Dockerfile
├── tests/
│   ├──conftest.py
│   ├── config.py  
│   ├── test_analytics.py
│   └── test_api.py
├── docker-compose.yml
├── requirements.txt
└── .env.example
```

## API endpoints

### `POST /api/v1/telemetry`

Ingests one telemetry packet from a vehicle.

```json
{
  "car_id": "car-001",
  "latitude": 41.7151,
  "longitude": 44.8271,
  "speed": 62.5,
  "fuel_level": 78.3
}
```

### `GET /api/v1/report/{car_id}?start=...&end=...`

Returns average speed, max speed, and fuel-theft alerts for a car within a
time range.

```bash
curl "http://localhost:8000/api/v1/report/car-001?start=2026-07-01T00:00:00Z&end=2026-07-08T00:00:00Z"
```

Example response:

```json
{
  "car_id": "car-001",
  "period_start": "2026-07-01T00:00:00Z",
  "period_end": "2026-07-08T00:00:00Z",
  "data_points": 5,
  "average_speed": 54.32,
  "max_speed": 118.0,
  "fuel_theft_suspected": true,
  "fuel_drop_events": [
    {
      "from_timestamp": "2026-07-01T10:00:00Z",
      "to_timestamp": "2026-07-01T10:05:00Z",
      "fuel_before": 80.0,
      "fuel_after": 58.5,
      "drop_percent": 21.5
    }
  ]
}
```

`http://localhost:8000/docs` (Swagger UI).

## Running it locally
1. From the project root:
   ```bash
   cp .env.example .env
   ```

2. From the project root:
   ```bash
   docker-compose up --build
   ```

   This starts:
   - `db`: PostgreSQL 16, with a healthcheck (`pg_isready`)
   - `api`: the FastAPI app, which waits for `db` to be healthy before
     starting, and creates the `telemetry_data` table automatically on
     startup

4. Confirm it's up: `curl http://localhost:8000/health` → `{"status": "ok"}`

5. Creating DB with Alwmbic:
    ```bash 
    uv run alembic upgrade head
    ```

5. Run the vehicle simulator against the running API:

   ```bash
   uv venv && source .venv/bin/activate
   uv pip install httpx
   python simulator/simulate_vehicles.py
   ```
