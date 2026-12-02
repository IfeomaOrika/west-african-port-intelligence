"""
Collector (scaffold): live AIS vessel-traffic ingestion for West African ports.

AIS (Automatic Identification System) is how you measure real vessel traffic,
arrivals, waiting-at-anchor time and berth hours - the raw material behind
turnaround and congestion metrics (and the same signal the World Bank CPPI
is built on).

This is a scaffold. Plug in one of:
  - AISStream.io      (free websocket, good for live positions)
  - MarineTraffic API (paid, port-call events)
  - Spire Maritime    (paid, global coverage)

The pattern: subscribe to a bounding box around each port, record vessel
positions + status, then derive port calls (enter/berth/depart) offline.

Env:
  AISSTREAM_API_KEY   your aisstream.io key

Usage:
    AISSTREAM_API_KEY=... python -m src.collect.ais_ingest
"""
from __future__ import annotations
import asyncio
import json
import os
from pathlib import Path

RAW = Path(__file__).resolve().parents[2] / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)

# Bounding boxes [[lat_min, lon_min], [lat_max, lon_max]] around each port.
PORT_BBOXES = {
    "LOME":    [[6.00, 1.15], [6.20, 1.45]],
    "TEMA":    [[5.55, -0.10], [5.70, 0.10]],
    "ABIDJAN": [[5.20, -4.10], [5.35, -3.90]],
    "DAKAR":   [[14.60, -17.50], [14.75, -17.35]],
    "LAGOS":   [[6.35, 3.25], [6.50, 3.45]],
    "LEKKI":   [[6.35, 3.95], [6.50, 4.10]],
    "COTONOU": [[6.30, 2.35], [6.42, 2.50]],
}


async def stream(api_key: str) -> None:
    try:
        import websockets  # noqa: F401
    except ImportError:
        raise SystemExit("pip install websockets to run the AIS collector")
    import websockets

    url = "wss://stream.aisstream.io/v0/stream"
    boxes = [b for b in PORT_BBOXES.values()]
    sub = {"APIKey": api_key, "BoundingBoxes": boxes,
           "FilterMessageTypes": ["PositionReport"]}
    out = (RAW / "ais_positions.jsonl").open("a")
    async with websockets.connect(url) as ws:
        await ws.send(json.dumps(sub))
        print("Subscribed to AIS stream for", list(PORT_BBOXES))
        async for raw in ws:
            msg = json.loads(raw)
            out.write(json.dumps(msg) + "\n")
            out.flush()


def main() -> None:
    key = os.environ.get("AISSTREAM_API_KEY")
    if not key:
        raise SystemExit("Set AISSTREAM_API_KEY (free at aisstream.io) to run.")
    asyncio.run(stream(key))


if __name__ == "__main__":
    main()
