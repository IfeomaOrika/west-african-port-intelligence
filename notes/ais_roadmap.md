# Measured AIS layer — next phase

## Goal
Replace reported cargo-dwell figures with vessel turnaround measured directly
from AIS (Automatic Identification System) traffic: when ships arrive, how long
they sit at berth or anchor, and how that compares across the West African
ports. This is the same signal the World Bank CPPI is built on, and it is the
piece no one publishes openly for this region.

## Status
The pipeline is built and tested:
- `src/collect/ais_ingest.py` captures live AIS into `data/raw/ais_positions.jsonl`.
- `src/analyze/ais_port_calls.py` turns a capture into a per-port summary.

What's missing is a data source. The collector targeted aisstream.io, a free
global AIS websocket. In late 2026 aisstream announced it was winding down
(service off at 2026-12-31) and disabled new sign-ups and key creation before
then. With that gone, there is no free, global, real-time AIS feed covering
West African waters.

## Why free options don't cover this region
- **Government feeds** (Norway, Finland, Denmark) are free but national-waters
  only. None reach the Gulf of Guinea or Dakar.
- **AISHub** gives data only to contributors who run their own AIS receiver.
- **Terrestrial free tiers** (VesselFinder, MyShipTracking) are nearshore and
  thin over West Africa, and are trials rather than ongoing feeds.
- **Satellite feeds** (Spire, Kpler, MarineTraffic, now largely one group)
  cover the region well but are commercial and quote-priced.

## What turning this on later takes
1. Pick a provider. Lowest-cost credible options as of late 2026 were
   Datalastic (trial around 9 EUR, starter around 199 EUR/month, lists African
   coverage) and short paid trials from terrestrial providers. Verify the
   provider actually covers Lome, Tema, Abidjan, Dakar, Lagos, Lekki and
   Cotonou before committing.
2. Point the collector at it. `ais_ingest.py` is written around aisstream's
   websocket and subscription shape; swapping in a REST or websocket client for
   the new provider is a small, contained change. The analysis
   (`ais_port_calls.py`) is provider-agnostic and needs no change, since it
   reads the trimmed JSONL the collector writes.
3. Capture and freeze. A one-time capture saved into the repo becomes a dated,
   permanent exhibit, even on a trial, because the saved data outlives the
   trial. A continuous live panel needs an ongoing subscription and a small
   always-on host.

## Honest framing for the project
Until a feed is wired in, the dashboard uses reported dwell times, clearly
flagged. The measured-AIS layer is a credible next step to raise with a port
authority, operator or investor, not a gap in the current work.
