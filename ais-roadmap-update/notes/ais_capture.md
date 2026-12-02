# Live AIS capture (level one, local)

> Status note (Dec 2026): these steps targeted aisstream.io, which has shut
> down and disabled new keys. The capture flow below stays here as a template.
> To run it you now need a commercial AIS provider. See `ais_roadmap.md`.

This measures real vessel traffic near the West African ports from your own
machine. No server needed. You run a capture, then an analysis turns it into
a per-port summary.

## One-time setup

1. Get a free API key at https://aisstream.io and copy it.
2. Install the websocket library:
   ```bash
   pip install websockets
   ```
3. Put your key in the environment (this stays on your machine, never in the repo):
   ```bash
   export AISSTREAM_API_KEY=paste_your_key_here
   ```

## Run a capture

```bash
python3 src/collect/ais_ingest.py --minutes 120
```

It connects, subscribes to the seven port areas, and writes observations to
`data/raw/ais_positions.jsonl`. Leave it running for the window you chose. A
longer window sees more ships and gives firmer numbers. A few hours is a good
first test; a full day is better.

## Summarise it

```bash
python3 src/analyze/ais_port_calls.py
```

This writes `data/ais/ais_summary.json` and prints a quick table: vessels seen,
how many were stationary (berthed or at anchor), and a rough observed rest time
per port.

## What the numbers mean, and what they don't

- **Vessels seen** and **stationary** are solid for the window captured.
- **Observed stationary hours** is a dwell proxy, not true turnaround. A ship's
  rest time is capped by how long you ran the capture, so a two-hour capture
  can never show a ten-hour stay. Treat it as directional and run longer for
  firmer figures.
- `data/raw/ais_positions.jsonl` can get large. It is git-ignored by default.

## Next step

Send me the `data/ais/ais_summary.json` your capture produces and I will fold a
"Live AIS snapshot" panel into the dashboard, sourced from real traffic rather
than reported figures. The always-on hosted version comes after that.
