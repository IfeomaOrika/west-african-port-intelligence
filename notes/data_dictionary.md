# Data dictionary

All seeds live in `data/seeds/`. Every fact table carries `confidence`
(high | medium | low) and `source_id` (joins to `sources.csv`).

## ports.csv
One row per port. `port_id` (PK), `port_name`, `country`, `city`,
`latitude`, `longitude`, `role` (gateway | transshipment), `main_operators`,
`max_draft_m`, `design_capacity_teu`, `status`, `notes`.

## throughput_teu.csv
Container throughput time series. `port_id`, `year`, `teu`, `confidence`,
`source_id`, `notes`. Port-level, not terminal-level, except where noted.

## cppi_scores.csv
World Bank / S&P Container Port Performance Index. `port_id`, `year`,
`cppi_score` (0 = global average; +/- vs average), `global_rank`,
`confidence`, `source_id`, `notes`. Not every port has a public numeric
score each year.

## port_efficiency.csv
Turnaround, waiting and dwell metrics. `port_id`, `metric`
(vessel_turnaround | vessel_wait | cargo_dwell), `value_low`, `value_high`,
`unit` (days), `confidence`, `source_id`, `notes`. Ranges, not point values.

## port_charges.csv
Indicative cost comparison. `port_id`, `charge_type`
(vessel_berthing | clearance_per_teu), `value_low`, `value_high`, `unit`,
`confidence`, `source_id`, `notes`. Mostly industry estimates - see
methodology.

## corridor_flows.csv
Landlocked-country transit shares. `landlocked_country`, `port_id`,
`transit_share_pct`, `year`, `confidence`, `source_id`, `notes`.

## sources.csv
`source_id` (PK), `publisher`, `title`, `url`, `access_date`.
