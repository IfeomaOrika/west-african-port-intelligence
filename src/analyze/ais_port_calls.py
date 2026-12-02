"""
Analysis: turn a captured AIS JSONL into a per-port summary.

Reads data/raw/ais_positions.jsonl (produced by src/collect/ais_ingest.py)
and writes data/ais/ais_summary.json. For each port it reports vessels seen,
how many were stationary (berthed or at anchor), a rough observed-dwell
proxy, and the capture window.

Run:
  python3 src/analyze/ais_port_calls.py

This is a measured snapshot, not a precise turnaround figure. A vessel's
observed stationary time is bounded by how long the capture ran, so treat
the dwell proxy as indicative and run longer captures for firmer numbers.
"""
from __future__ import annotations
import json
import statistics
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
IN_PATH = ROOT / "data" / "raw" / "ais_positions.jsonl"
OUT_PATH = ROOT / "data" / "ais" / "ais_summary.json"

STATIONARY_SOG = 0.5          # knots; below this a vessel is treated as at rest
STATIONARY_NAV = {1, 5}       # AIS nav status: 1 = at anchor, 5 = moored


def parse_ts(ts: str | None) -> datetime | None:
    if not ts:
        return None
    # AISStream sends e.g. "2026-12-02 10:15:30.123 +0000 UTC"; take the date+time.
    head = ts.strip()[:19]
    try:
        return datetime.strptime(head, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def is_stationary(obs: dict) -> bool:
    sog = obs.get("sog")
    if sog is not None and sog < STATIONARY_SOG:
        return True
    return obs.get("nav_status") in STATIONARY_NAV


def main() -> None:
    if not IN_PATH.exists():
        raise SystemExit(f"No capture found at {IN_PATH.relative_to(ROOT)}. "
                         f"Run src/collect/ais_ingest.py first.")

    # port -> mmsi -> list of (datetime, stationary_bool)
    by_port: dict[str, dict[int, list]] = defaultdict(lambda: defaultdict(list))
    names: dict[int, str] = {}
    all_ts: list[datetime] = []

    with IN_PATH.open() as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                obs = json.loads(line)
            except json.JSONDecodeError:
                continue
            mmsi = obs.get("mmsi")
            port = obs.get("port")
            if mmsi is None or port is None:
                continue
            t = parse_ts(obs.get("ts"))
            if t:
                all_ts.append(t)
            by_port[port][mmsi].append((t, is_stationary(obs)))
            if obs.get("name"):
                names[mmsi] = obs["name"]

    ports_out = []
    for port, vessels in sorted(by_port.items()):
        dwell_hours = []
        stationary_count = 0
        moving_count = 0
        for mmsi, obs_list in vessels.items():
            stat_times = [t for (t, s) in obs_list if s and t is not None]
            if stat_times:
                stationary_count += 1
                if len(stat_times) >= 2:
                    span = (max(stat_times) - min(stat_times)).total_seconds() / 3600.0
                    if span > 0:
                        dwell_hours.append(span)
            if any((not s) for (t, s) in obs_list):
                moving_count += 1
        ports_out.append({
            "port_id": port,
            "vessels_seen": len(vessels),
            "vessels_stationary": stationary_count,
            "vessels_moving": moving_count,
            "median_observed_stationary_hours": round(statistics.median(dwell_hours), 1) if dwell_hours else None,
            "max_observed_stationary_hours": round(max(dwell_hours), 1) if dwell_hours else None,
        })

    window_start = min(all_ts).isoformat() if all_ts else None
    window_end = max(all_ts).isoformat() if all_ts else None
    duration_h = round((max(all_ts) - min(all_ts)).total_seconds() / 3600.0, 2) if all_ts else 0

    summary = {
        "generated": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "source": "AISStream.io live capture",
        "window_start": window_start,
        "window_end": window_end,
        "capture_hours": duration_h,
        "note": "Measured snapshot. Observed stationary time is bounded by the capture window; longer captures give firmer dwell estimates.",
        "ports": ports_out,
    }
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(summary, indent=2))

    print(f"Capture window: {duration_h} h")
    for p in ports_out:
        print(f"  {p['port_id']:8} seen {p['vessels_seen']:3}  "
              f"stationary {p['vessels_stationary']:3}  "
              f"median rest {p['median_observed_stationary_hours']} h")
    print(f"\nWrote {OUT_PATH.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
