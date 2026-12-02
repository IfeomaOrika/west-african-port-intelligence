"""
Collector: live AIS vessel traffic for West African ports (AISStream.io).

Connects to the AISStream websocket, subscribes to bounding boxes around
each port, and records position and static messages to a JSONL file. Each
line is one trimmed observation, tagged with the port whose box it fell in.

Setup:
  pip install websockets
  export AISSTREAM_API_KEY=your_key_here     # free key from https://aisstream.io

Run (capture for 2 hours, the default is 60 minutes):
  python3 src/collect/ais_ingest.py --minutes 120

Output:
  data/raw/ais_positions.jsonl   (one JSON observation per line)

The key is read from the environment and is never written to the output.
"""
from __future__ import annotations
import argparse
import asyncio
import json
import os
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT_DEFAULT = ROOT / "data" / "raw" / "ais_positions.jsonl"

# Bounding boxes [[lat_min, lon_min], [lat_max, lon_max]] around each port.
PORT_BBOXES = {
    "LOME":    [[6.00, 1.15], [6.25, 1.45]],
    "TEMA":    [[5.55, -0.10], [5.72, 0.12]],
    "ABIDJAN": [[5.18, -4.12], [5.35, -3.88]],
    "DAKAR":   [[14.58, -17.52], [14.78, -17.35]],
    "LAGOS":   [[6.35, 3.25], [6.52, 3.48]],
    "LEKKI":   [[6.33, 3.95], [6.52, 4.12]],
    "COTONOU": [[6.30, 2.35], [6.45, 2.52]],
}


def _port_for(lat: float, lon: float) -> str | None:
    for pid, ((la0, lo0), (la1, lo1)) in PORT_BBOXES.items():
        if la0 <= lat <= la1 and lo0 <= lon <= lo1:
            return pid
    return None


async def capture(api_key: str, minutes: int, out_path: Path) -> None:
    import websockets  # imported here so the module loads without the dep

    url = "wss://stream.aisstream.io/v0/stream"
    boxes = list(PORT_BBOXES.values())
    sub = {
        "APIKey": api_key,
        "BoundingBoxes": boxes,
        "FilterMessageTypes": ["PositionReport", "ShipStaticData"],
    }
    deadline = time.time() + minutes * 60
    out_path.parent.mkdir(parents=True, exist_ok=True)
    written = 0
    print(f"Capturing AIS for {minutes} min into {out_path.relative_to(ROOT)} ...")
    with out_path.open("a") as out:
        while time.time() < deadline:
            try:
                async with websockets.connect(url, ping_interval=20) as ws:
                    await ws.send(json.dumps(sub))
                    while time.time() < deadline:
                        remaining = deadline - time.time()
                        raw = await asyncio.wait_for(ws.recv(), timeout=min(remaining, 60))
                        msg = json.loads(raw)
                        rec = _trim(msg)
                        if rec is None:
                            continue
                        out.write(json.dumps(rec) + "\n")
                        written += 1
                        if written % 100 == 0:
                            out.flush()
                            print(f"  {written} observations ...")
            except asyncio.TimeoutError:
                continue  # no messages in the window, keep waiting until deadline
            except Exception as e:  # reconnect on any drop
                print(f"  connection dropped ({e}); reconnecting ...")
                await asyncio.sleep(3)
    print(f"Done. Wrote {written} observations.")


def _trim(msg: dict) -> dict | None:
    meta = msg.get("MetaData") or {}
    mtype = msg.get("MessageType")
    lat = meta.get("latitude")
    lon = meta.get("longitude")
    if lat is None or lon is None:
        return None
    port = _port_for(lat, lon)
    if port is None:
        return None
    body = (msg.get("Message") or {}).get(mtype, {})
    return {
        "ts": meta.get("time_utc"),
        "type": mtype,
        "mmsi": meta.get("MMSI"),
        "name": (meta.get("ShipName") or "").strip(),
        "lat": lat,
        "lon": lon,
        "sog": body.get("Sog"),                       # speed over ground, knots
        "nav_status": body.get("NavigationalStatus"),  # 1/5 = anchored/moored
        "port": port,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Capture AIS traffic near West African ports")
    ap.add_argument("--minutes", type=int, default=60, help="capture duration in minutes")
    ap.add_argument("--out", type=Path, default=OUT_DEFAULT, help="output JSONL path")
    args = ap.parse_args()
    key = os.environ.get("AISSTREAM_API_KEY")
    if not key:
        raise SystemExit("Set AISSTREAM_API_KEY first (free key from https://aisstream.io).")
    asyncio.run(capture(key, args.minutes, args.out))


if __name__ == "__main__":
    main()
