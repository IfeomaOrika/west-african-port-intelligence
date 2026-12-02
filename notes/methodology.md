# Methodology: West African Port Competitiveness Index (v1)

## Purpose
A single, transparent, reproducible score (0-100) that lets the main West
African container ports be compared on more than raw volume. It is a
decision-support lens, not an official ranking.

## Ports scored
Lome, Tema, Abidjan, Dakar, Lagos (Apapa + Tin Can), Lekki, Cotonou.
Tanger Med and Durban are carried as context only and excluded from scoring.

## Dimensions and weights
Each dimension is min-max normalised to 0-100 across the scored set, so the
scores are relative to this peer group (not absolute).

| Dimension        | Weight | Signal | Direction |
|------------------|--------|--------|-----------|
| Scale            | 25%    | latest container throughput (TEU), log scale | higher is better |
| Growth           | 20%    | throughput CAGR over available years | higher is better |
| Infrastructure   | 20%    | maximum draft (m) | higher is better |
| Cost             | 20%    | vessel berthing charge per call | lower is better |
| Efficiency       | 15%    | cargo dwell time blended with CPPI score | faster / higher CPPI is better |

The composite reweights over whichever dimensions a port actually has data
for, so a port is never pushed down simply for a missing field. The number
of dimensions covered is reported alongside each score (`dims_covered`).

## Why scale is log-scaled
Throughput spans an order of magnitude (Dakar ~0.85M TEU to Lome ~2.4M).
A log scale stops the largest port from flattening all differences below it.

## Efficiency blend
Cargo dwell time is the primary efficiency signal, but it is reported
inconsistently and is stale for several ports. Where a port has a World Bank
CPPI score (which is built from AIS vessel-time data and is the most
comparable efficiency measure available), that is averaged in. Dakar, for
example, has no clean public dwell figure but is the top-ranked sub-Saharan
port on CPPI 2024 - the blend lets that show up.

## Known limitations (read before quoting a score)
1. **Mixed vintages.** Throughput is mostly 2024-2025; some efficiency and
   cost figures are older. The index is a current-best-picture, not a single
   point in time.
2. **Cost data is advocacy-sourced.** Berthing and clearance figures come
   largely from shipping-industry associations arguing for lower Nigerian
   tariffs. They are directionally consistent across sources but are not
   audited tariff books. Flagged `confidence = low`.
3. **Lagos is under-measured.** Nigeria does not publish consistent
   port-level container TEU for Apapa/Tin Can, so Lagos's scale is proxied
   and flagged `low`. Its score should be read as indicative.
4. **Transshipment vs gateway.** Lome's volume is ~80% transshipment; gateway
   ports (Tema, Abidjan, Lagos) serve domestic/hinterland demand. The index
   does not separate these roles - a v2 refinement.
5. **Small peer group.** With seven ports, min-max normalisation is
   sensitive to the single best and worst port on each dimension.

## Reproducibility
`warehouse/build_duckdb.py` and `dbt/models/marts/port_competitiveness.sql`
implement the same logic two ways and should agree. Change the weights in
one place (`WEIGHTS` in the Python file) to run sensitivity tests.
