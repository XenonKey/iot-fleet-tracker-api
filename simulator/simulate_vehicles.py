"""
Run with the API already up (see README), then:
    python simulator/simulate_vehicles.py
"""
import asyncio
import os
import random
from datetime import datetime, timezone

import httpx

# Override with, e.g., API_URL=http://localhost:8001/api/v1/telemetry
API_URL = os.environ.get("API_URL", "http://localhost:8000/api/v1/telemetry")
NUM_VEHICLES = 10
NUM_ROUNDS = 5             # telemetry packets sent per vehicle
DELAY_BETWEEN_ROUNDS = 2   # seconds, mimics a real GPS reporting interval

# Simulated coordinates are randomized around this base point (Tbilisi, GE).
BASE_LAT, BASE_LON = 41.7151, 44.8271


def build_packet(car_id: str, fuel_level: float) -> dict:
    """Builds one fake telemetry packet for a given vehicle."""
    return {
        "car_id": car_id,
        "latitude": round(BASE_LAT + random.uniform(-0.05, 0.05), 6),
        "longitude": round(BASE_LON + random.uniform(-0.05, 0.05), 6),
        "speed": round(random.uniform(0, 120), 1),
        "fuel_level": round(fuel_level, 1),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


async def simulate_vehicle(client: httpx.AsyncClient, car_id: str) -> None:
    """Sends several telemetry packets for one vehicle, with fuel slowly draining."""
    fuel_level = random.uniform(60, 100)

    for round_number in range(1, NUM_ROUNDS + 1):
        fuel_level -= random.uniform(0.5, 2.0)  # normal consumption

        # 10% chance per round of simulating a sudden theft-like fuel drop.
        if random.random() < 0.1:
            fuel_level -= random.uniform(15, 25)

        fuel_level = max(fuel_level, 0)
        packet = build_packet(car_id, fuel_level)

        try:
            response = await client.post(API_URL, json=packet, timeout=5)
            response.raise_for_status()
            print(f"[{car_id}] round {round_number}/{NUM_ROUNDS}: OK ({response.status_code})")
        except httpx.HTTPError as exc:
            print(f"[{car_id}] round {round_number}/{NUM_ROUNDS}: FAILED ({exc})")

        await asyncio.sleep(DELAY_BETWEEN_ROUNDS)


async def main() -> None:
    car_ids = [f"car-{i + 1:03d}" for i in range(NUM_VEHICLES)]

    async with httpx.AsyncClient() as client:
        await asyncio.gather(*(simulate_vehicle(client, car_id) for car_id in car_ids))

    print("Simulation finished.")


if __name__ == "__main__":
    asyncio.run(main())
