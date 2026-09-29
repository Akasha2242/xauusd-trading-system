# external_lab — XAUUSD 5M DEEP LAB, external research environment

Exact Python port of `XAUUSD_5M_Research_Strategy_v2_3_DEEP_LAB.pine`: B0, T1–T5, D1–D5, R ledgers, paired statistics, and the research/23 + research/30 decision rules. It runs on cached OANDA XAU_USD candles.

**Research only:**
- no orders, no broker or account endpoints;
- the OANDA token is read from `OANDA_API_TOKEN` in the environment and is never stored.

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest                 # unit + regression tests
export OANDA_API_TOKEN=...                 # read-only candle access
.venv/bin/python -m xlab.cli download      # M5 + M1, bid/mid/ask, 2020-01-01 -> 2026-09-30 (parquet cache, gitignored)
.venv/bin/python -m xlab.cli integrity
.venv/bin/python -m xlab.cli parity         # sweep feeds x tie rules x warm-ups x data ends, decide, freeze
.venv/bin/python -m xlab.cli segments       # freeze DEV / VAL / OOS (+ segments_lock.json); commit
.venv/bin/python -m xlab.cli research --stage dev      # commit results before the next stage
.venv/bin/python -m xlab.cli research --stage val      # refused until DEV is committed
.venv/bin/python -m xlab.cli research --stage devval   # registered decision -> results/decision_devval.json; commit
.venv/bin/python -m xlab.cli research --stage oos      # once; refused before the decision is committed
.venv/bin/python -m xlab.cli trace-diff a.csv b.csv
.venv/bin/python -m xlab.firstwave          # secondary parity diagnostic (first-wave all-history runs)
```

**Session 2 status (2026-09-29): pipeline complete.**
- Parity: OANDA **MID** reproduces TradingView B0 exactly on the reference month (research/36).
- Segments are locked. DEV → VAL → decision → OOS were run in that order.
- **B0 and T1–T5 are all REJECT** (research/40).
- Next live indicator: `../XAUUSD_5M_Structure_Zones_v2_3_LIVE.pine.txt` (research/41).

- **Architecture, fidelity notes, pre-registered choices and hand-off:** `../research/34_external_lab_architecture.md`.
- **Raw candles** are not committed. `data_manifest.json` (SHA-256 per monthly file) and `results/dataset_fingerprint.json` are committed.
- **Results:** `results/` holds data integrity, parity, segments, DEV / VAL / OOS research outputs, decisions and summaries (research/35–41).
