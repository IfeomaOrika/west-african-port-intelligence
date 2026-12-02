"""
Build the Port Intelligence DuckDB warehouse from curated seeds.

Loads the CSV seeds in data/seeds/ into DuckDB, computes a transparent
West African port competitiveness index, and exports a single data.json
for the dashboard.

Run:  python warehouse/build_duckdb.py
Deps: duckdb, pandas
"""
from __future__ import annotations
import json
import math
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SEEDS = ROOT / "data" / "seeds"
DB_PATH = ROOT / "warehouse" / "port_intelligence.duckdb"
DASH_DATA = ROOT / "dashboard" / "data.json"

# West African ports in scope for the competitiveness index (context ports excluded)
WA_PORTS = ["LOME", "TEMA", "ABIDJAN", "DAKAR", "LAGOS", "LEKKI", "COTONOU"]

# Index weights (documented in notes/methodology.md). Must sum to 1.0.
WEIGHTS = {
    "scale": 0.25,
    "growth": 0.20,
    "infrastructure": 0.20,
    "cost": 0.20,
    "efficiency": 0.15,
}


def load_seeds(con: duckdb.DuckDBPyConnection) -> None:
    for csv in sorted(SEEDS.glob("*.csv")):
        table = csv.stem
        con.execute(
            f"CREATE OR REPLACE TABLE {table} AS "
            f"SELECT * FROM read_csv_auto('{csv.as_posix()}', header=true)"
        )
        print(f"  loaded {table}  ({con.table(table).shape[0]} rows)")


def minmax(series: pd.Series) -> pd.Series:
    lo, hi = series.min(), series.max()
    if pd.isna(lo) or hi == lo:
        return series.apply(lambda v: 50.0 if pd.notna(v) else None)
    return (series - lo) / (hi - lo) * 100.0


def compute_competitiveness(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    ports = con.execute(
        "SELECT port_id, port_name, country, max_draft_m FROM ports "
        f"WHERE port_id IN ({','.join([chr(39)+p+chr(39) for p in WA_PORTS])})"
    ).df()

    tp = con.execute("SELECT port_id, year, teu FROM throughput_teu").df()

    # latest TEU and CAGR per port
    latest, cagr = {}, {}
    for pid in ports.port_id:
        rows = tp[tp.port_id == pid].sort_values("year")
        if rows.empty:
            continue
        latest[pid] = float(rows.iloc[-1].teu)
        if len(rows) >= 2:
            first, last = rows.iloc[0], rows.iloc[-1]
            yrs = int(last.year) - int(first.year)
            if yrs > 0 and first.teu > 0:
                cagr[pid] = (float(last.teu) / float(first.teu)) ** (1 / yrs) - 1

    # cost: vessel berthing midpoint (lower is better)
    charges = con.execute(
        "SELECT port_id, (value_low+value_high)/2.0 AS berth FROM port_charges "
        "WHERE charge_type='vessel_berthing'"
    ).df()
    berth = dict(zip(charges.port_id, charges.berth))

    # efficiency: cargo dwell midpoint (lower is better)
    eff = con.execute(
        "SELECT port_id, (value_low+value_high)/2.0 AS dwell FROM port_efficiency "
        "WHERE metric='cargo_dwell'"
    ).df()
    dwell = dict(zip(eff.port_id, eff.dwell))

    # latest CPPI score per port (higher is better) - used to enrich efficiency
    cppi = con.execute(
        "SELECT port_id, cppi_score FROM cppi_scores "
        "WHERE cppi_score IS NOT NULL QUALIFY row_number() OVER "
        "(PARTITION BY port_id ORDER BY year DESC)=1"
    ).df()
    cppi_latest = dict(zip(cppi.port_id, cppi.cppi_score))

    ports["teu_latest"] = ports.port_id.map(latest)
    ports["teu_cagr"] = ports.port_id.map(cagr)
    ports["berth_cost"] = ports.port_id.map(berth)
    ports["cargo_dwell"] = ports.port_id.map(dwell)
    ports["cppi_score"] = ports.port_id.map(cppi_latest)

    # sub-indices (0-100)
    ports["scale"] = minmax(ports["teu_latest"].apply(lambda v: math.log10(v) if pd.notna(v) and v > 0 else None))
    ports["growth"] = minmax(ports["teu_cagr"])
    ports["infrastructure"] = minmax(ports["max_draft_m"])
    ports["cost"] = minmax(ports["berth_cost"].apply(lambda v: -v if pd.notna(v) else None))

    # efficiency blends vessel dwell (inverted) and CPPI, averaging what's available
    dwell_norm = minmax(ports["cargo_dwell"].apply(lambda v: -v if pd.notna(v) else None))
    cppi_norm = minmax(ports["cppi_score"])
    ports["efficiency"] = pd.concat([dwell_norm, cppi_norm], axis=1).mean(axis=1, skipna=True)

    # composite with reweighting over available dimensions
    def composite(row):
        num = den = 0.0
        covered = 0
        for dim, w in WEIGHTS.items():
            if pd.notna(row[dim]):
                num += row[dim] * w
                den += w
                covered += 1
        score = round(num / den, 1) if den > 0 else None
        return pd.Series({"competitiveness": score,
                          "dims_covered": covered,
                          "dims_total": len(WEIGHTS)})

    ports = pd.concat([ports, ports.apply(composite, axis=1)], axis=1)
    ports = ports.sort_values("competitiveness", ascending=False, na_position="last")

    con.execute("CREATE OR REPLACE TABLE port_competitiveness AS SELECT * FROM ports")
    return ports


def _clean(o):
    """Replace NaN/NaT with None so the output is valid JSON."""
    if isinstance(o, float) and math.isnan(o):
        return None
    if isinstance(o, dict):
        return {k: _clean(v) for k, v in o.items()}
    if isinstance(o, list):
        return [_clean(v) for v in o]
    return o


def export_dashboard_data(con: duckdb.DuckDBPyConnection, comp: pd.DataFrame) -> None:
    def recs(sql):
        return con.execute(sql).df().to_dict("records")

    payload = {
        "generated": pd.Timestamp.utcnow().strftime("%Y-%m-%d"),
        "ports": recs("SELECT * FROM ports"),
        "throughput": recs("SELECT * FROM throughput_teu ORDER BY port_id, year"),
        "cppi": recs("SELECT * FROM cppi_scores ORDER BY port_id, year"),
        "efficiency": recs("SELECT * FROM port_efficiency"),
        "charges": recs("SELECT * FROM port_charges"),
        "corridors": recs("SELECT * FROM corridor_flows"),
        "sources": recs("SELECT * FROM sources"),
        "competitiveness": comp.to_dict("records"),
        "weights": WEIGHTS,
    }
    DASH_DATA.write_text(json.dumps(_clean(payload), indent=2, default=str))
    print(f"  exported {DASH_DATA.relative_to(ROOT)}")


def main() -> None:
    if DB_PATH.exists():
        DB_PATH.unlink()
    con = duckdb.connect(DB_PATH.as_posix())
    print("Loading seeds ...")
    load_seeds(con)
    print("Computing competitiveness index ...")
    comp = compute_competitiveness(con)
    print(comp[["port_name", "competitiveness", "dims_covered", "dims_total"]].to_string(index=False))
    print("Exporting dashboard data ...")
    export_dashboard_data(con, comp)
    con.close()
    print(f"\nDone. Warehouse at {DB_PATH.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
