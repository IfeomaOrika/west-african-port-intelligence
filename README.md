# West African Port Intelligence

A public-data project on the competitive position of West African ports and
maritime trade. It collects publicly available data on container throughput,
efficiency, congestion, infrastructure, cost and landlocked-corridor trade
flows, loads it into a DuckDB warehouse, models it with dbt, and feeds a
dashboard and a written report.



<img width="1436" height="776" alt="image" src="https://github.com/user-attachments/assets/77887d5f-2e73-4c54-a9e1-ca8931010e60" />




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
│   ├── index.template.html  # dashboard shell with a __DATA__ placeholder
│   ├── index.html           # built, self-contained dashboard (double-click to open)
│   └── data.json            # the dataset, injected at build time
├── docs/
│   └── index.html      # the built dashboard GitHub Pages serves
├── .github/workflows/
│   └── refresh.yml     # monthly rebuild + redeploy
└── notes/
    ├── methodology.md   # competitiveness index + confidence levels
    └── data_dictionary.md
```

## Quick start

```bash
pip install -r requirements.txt
python warehouse/build_duckdb.py        # build warehouse + export dashboard/data.json
python warehouse/build_dashboard.py     # inject data into dashboard/index.html and docs/index.html
```

Open `dashboard/index.html` in a browser to view it locally. The file is
self-contained, so it also works by double-click or dragged onto a browser tab.

Optional dbt layer:

```bash
cp dbt/profiles.yml.example ~/.dbt/profiles.yml   # or set DBT_PROFILES_DIR
cd dbt && dbt seed && dbt run
```

## Deploy (free, no server)

The site is the `docs/` folder. To publish it:

1. Push this repo to GitHub.
2. In the repo, Settings -> Pages -> Build from branch -> `main` / `docs`.
   The dashboard goes live at `https://<username>.github.io/<repo>/`.
3. The scheduled job in `.github/workflows/refresh.yml` rebuilds the data and
   the dashboard on the 1st of each month (and on demand from the Actions tab),
   commits the result, and Pages redeploys automatically.

To update the data yourself, edit the CSVs in `data/seeds/`, rerun the two
build commands above, and push.

## Data in v1

Seven West African ports are scored: Lome (Togo), Tema (Ghana), Abidjan
(Cote d'Ivoire), Dakar (Senegal), Lagos/Apapa+Tin Can (Nigeria), Lekki
(Nigeria) and Cotonou (Benin). Tanger Med and Durban are included as context.

Every figure carries a `confidence` flag and a `source_id` that resolves to
`data/seeds/sources.csv`. See `notes/methodology.md` for how the
competitiveness index is built and what it does and does not capture.

## Roadmap

- **Measured AIS layer (next phase).** Compute real vessel turnaround and
  anchor-waiting time from live AIS, replacing reported dwell. The collector
  and analysis are built (`src/collect/ais_ingest.py`, `src/analyze/`), but the
  free data source they targeted (aisstream.io) shut down at the end of 2026,
  and the remaining AIS providers are commercial. Turning this on now means a
  paid feed. See `notes/ais_roadmap.md`.
- Automated pull of each CPPI edition (`src/collect/worldbank_cppi.py`).
- Monthly throughput from port-authority bulletins (NPA, GPHA, PAL, PAA).
- A published tariff book per port to replace industry-estimate charges.

## A note on sources

This is an analyst's working dataset assembled from public reporting
(Lloyd's List, World Bank/S&P CPPI, port authorities, terminal operators,
OECD, trade press). It is not an official statistical product. Figures are
reconciled across sources where possible and flagged where they are not.
