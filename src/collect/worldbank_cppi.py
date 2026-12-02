"""
Collector: World Bank Container Port Performance Index (CPPI).

The CPPI is published annually by the World Bank and S&P Global as a PDF
report plus an open data table. This collector downloads the published
data table and extracts African port scores.

Because the exact download URL changes each edition, set CPPI_DATA_URL to
the current edition's data file (xlsx/csv) from:
  https://www.worldbank.org/en/topic/transport/publication/cppi

Usage:
    CPPI_DATA_URL="https://.../cppi_2024.xlsx" python -m src.collect.worldbank_cppi
"""
from __future__ import annotations
import os
from pathlib import Path

import pandas as pd
import requests

RAW = Path(__file__).resolve().parents[2] / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)

AFRICAN_KEYWORDS = [
    "Lome", "Tema", "Abidjan", "Dakar", "Lagos", "Apapa", "Tin Can", "Lekki",
    "Cotonou", "Onne", "Tanger", "Said", "Durban", "Mombasa", "Walvis",
]


def fetch(url: str) -> Path:
    out = RAW / "cppi_raw.xlsx"
    resp = requests.get(url, timeout=60)
    resp.raise_for_status()
    out.write_bytes(resp.content)
    return out


def extract(path: Path) -> pd.DataFrame:
    df = pd.read_excel(path)
    mask = df.apply(
        lambda r: any(k.lower() in str(r.values).lower() for k in AFRICAN_KEYWORDS),
        axis=1,
    )
    african = df[mask].copy()
    african.to_csv(RAW / "cppi_african_ports.csv", index=False)
    return african


def main() -> None:
    url = os.environ.get("CPPI_DATA_URL")
    if not url:
        raise SystemExit(
            "Set CPPI_DATA_URL to the current CPPI data file. "
            "Find it at worldbank.org/en/topic/transport/publication/cppi"
        )
    print(f"Downloading CPPI data from {url} ...")
    path = fetch(url)
    african = extract(path)
    print(f"Extracted {len(african)} African port rows -> data/raw/cppi_african_ports.csv")


if __name__ == "__main__":
    main()
