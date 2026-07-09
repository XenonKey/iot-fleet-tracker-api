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
│   ├── main.py               # FastAPI app + startup (creates DB tables)
│   ├── config.py             # Settings (env vars / .env)
│   ├── database.py           # Async engine/session setup
│   ├── models.py             # SQLAlchemy ORM model: TelemetryData
│   ├── schemas.py            # Pydantic request/response models
│   ├── crud.py                # DB read/write functions
│   ├── analytics.py          # Average speed + fuel-theft detection logic
│   └── routers/
│       └── telemetry.py      # POST /telemetry, GET /report/{car_id}
├── simulator/
│   └── simulate_vehicles.py  # Simulates 10 vehicles sending data concurrently
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── .env.example
```

## API endpoints

### `POST /api/v1/telemetry`

Ingests one telemetry packet from a vehicle.

```bash
curl -X POST http://localhost:8000/api/v1/telemetry \
  -H "Content-Type: application/json" \
  -d '{
        "car_id": "car-001",
        "latitude": 41.7151,
        "longitude": 44.8271,
        "speed": 62.5,
        "fuel_level": 78.3
      }'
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

Interactive docs are available at `http://localhost:8000/docs` (Swagger UI).

## Running it locally (Docker, recommended)

1. Make sure Docker and docker-compose are installed and running.
2. Copy `.env.example` to `.env` (never committed -- it's gitignored) and adjust
   the credentials if you want. `docker-compose.yml` reads `POSTGRES_USER`,
   `POSTGRES_PASSWORD`, and `POSTGRES_DB` from this file automatically (Compose
   loads a `.env` file in the project root by default), instead of having
   real credentials hardcoded in the YAML:

   ```bash
   cp .env.example .env
   ```

3. From the project root:

   ```bash
   docker-compose up --build
   ```

   This starts:
   - `db`: PostgreSQL 16, with a healthcheck (`pg_isready`)
   - `api`: the FastAPI app, which waits for `db` to be healthy before
     starting, and creates the `telemetry_data` table automatically on
     startup

4. Confirm it's up: `curl http://localhost:8000/health` → `{"status": "ok"}`

5. In a second terminal, run the vehicle simulator against the running API:

   ```bash
   uv venv && source .venv/bin/activate
   uv pip install httpx
   python simulator/simulate_vehicles.py
   ```

   This spins up 10 simulated vehicles, each sending 5 telemetry packets
   concurrently (via `asyncio.gather`), roughly every 2 seconds.

6. Query a report for one of the simulated cars, e.g. `car-001` (use a wide
   time range since timestamps are "now"):

   ```bash
   curl "http://localhost:8000/api/v1/report/car-001?start=2020-01-01T00:00:00Z&end=2030-01-01T00:00:00Z"
   ```

## Running it locally without Docker (API on your machine, Postgres in Docker)

This runs Postgres in a container (for convenience) but runs the FastAPI app
directly on your machine in a virtualenv -- useful for debugging, breakpoints,
and fast reload.

The project pins Python 3.12 via a `.python-version` file. Dependency setup
uses [`uv`](https://docs.astral.sh/uv/), which reads that pin automatically
and creates the virtualenv with the right interpreter -- no need to hunt
down a compatible `python3` binary yourself.

```bash
# 1. Start only the database from docker-compose:
docker-compose up -d db

# 2. Create the virtualenv (uv uses the pinned 3.12 automatically) and install deps:
uv venv
source .venv/bin/activate
uv pip install -r requirements.txt

# 3. Point the app at the Dockerized Postgres (published on host port 5432):
export DATABASE_URL=postgresql+asyncpg://iot_user:iot_password@localhost:5432/iot_fleet

# 4. Run the API with auto-reload:
uvicorn app.main:app --reload
```

Then verify with `curl http://localhost:8000/health`.

To stop the database afterwards: `docker-compose stop db` (or `down` to also
remove the container).

## Why async matters for high-frequency telemetry streams

A fleet-tracking backend's core challenge is **concurrency, not raw CPU
work**: thousands of vehicles each send a small GPS/telemetry packet every
few seconds. Each request does almost no computation -- it just waits on
network I/O and a database write.

- **Sync (traditional) stack**: each worker/thread handles one request at a
  time and sits idle while waiting for the DB to respond. To handle more
  concurrent vehicles you need more worker processes/threads, which costs
  memory and OS context-switching.
- **Async stack (this project)**: FastAPI + asyncpg run on a single event
  loop per worker. While one request is awaiting a database write, the
  event loop immediately picks up the next incoming telemetry packet
  instead of sitting idle. A single process can therefore hold open far
  more concurrent "in-flight" requests than a sync equivalent, which is
  exactly the shape of a telematics ingestion workload: many small,
  frequent, concurrent writes rather than a few heavy, CPU-bound requests.

This is also why the simulator uses `httpx.AsyncClient` + `asyncio.gather`
instead of a plain `for` loop with the `requests` library -- it's the only
way to actually generate concurrent traffic from a single script and see
how the API behaves under a realistic multi-vehicle load, instead of
testing one vehicle at a time.

For a real production system, the next steps beyond this pet project would
typically be: Alembic migrations (instead of `create_all` on startup), a
message queue (Kafka/RabbitMQ) in front of the API to buffer bursts, and
partitioning `telemetry_data` by time range once volume grows.
