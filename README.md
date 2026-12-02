# West African Port Intelligence

A public-data project on the competitive position of West African ports and
maritime trade. It collects publicly available data on container throughput,
efficiency, congestion, infrastructure, cost and landlocked-corridor trade
flows, loads it into a DuckDB warehouse, models it with dbt, and feeds a
dashboard and a written report.

## What's here

```
port-intelligence/
├── data/
│   ├── seeds/          # curated, hand-verified dataset (CSV) - source of truth for v1
│   └── raw/            # landing zone for collector output
├── src/collect/        # data collectors (World Bank CPPI, live AIS - scaffolds)
├── warehouse/
│   ├── build_duckdb.py # loads seeds -> DuckDB, computes competitiveness, exports dashboard data
│   └── port_intelligence.duckdb
├── dbt/                # staging + mart models (dbt-duckdb); mirrors the Python index
├── dashboard/
│   └── data.json       # the dataset the dashboard reads
└── notes/
    ├── methodology.md   # competitiveness index + confidence levels
    └── data_dictionary.md
```

## Quick start

```bash
pip install -r requirements.txt
python warehouse/build_duckdb.py        # build warehouse + export dashboard/data.json
```

Optional dbt layer:

```bash
cp dbt/profiles.yml.example ~/.dbt/profiles.yml   # or set DBT_PROFILES_DIR
cd dbt && dbt seed && dbt run
```

## Data in v1

Seven West African ports are scored: Lome (Togo), Tema (Ghana), Abidjan
(Cote d'Ivoire), Dakar (Senegal), Lagos/Apapa+Tin Can (Nigeria), Lekki
(Nigeria) and Cotonou (Benin). Tanger Med and Durban are included as context.

Every figure carries a `confidence` flag and a `source_id` that resolves to
`data/seeds/sources.csv`. See `notes/methodology.md` for how the
competitiveness index is built and what it does and does not capture.

## What would extend this (v2)

- Live AIS ingestion (`src/collect/ais_ingest.py`) to compute real vessel
  turnaround and anchor-waiting time rather than relying on reported dwell.
- Automated pull of each CPPI edition (`src/collect/worldbank_cppi.py`).
- Monthly throughput from port-authority bulletins (NPA, GPHA, PAL, PAA).
- A published tariff book per port to replace industry-estimate charges.

## A note on sources

This is an analyst's working dataset assembled from public reporting
(Lloyd's List, World Bank/S&P CPPI, port authorities, terminal operators,
OECD, trade press). It is not an official statistical product. Figures are
reconciled across sources where possible and flagged where they are not.
