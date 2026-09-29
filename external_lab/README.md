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
.venv/bin/python -m xlab.cli parity --trace
.venv/bin/python -m xlab.cli segments
.venv/bin/python -m xlab.cli research --stage devval --component <bid|mid|ask>
.venv/bin/python -m xlab.cli research --stage oos --component <bid|mid|ask>
.venv/bin/python -m xlab.cli trace-diff a.csv b.csv
```

- **Architecture, fidelity notes, pre-registered choices and hand-off:** `../research/34_external_lab_architecture.md`.
- **Raw candles** are not committed. `data_manifest.json` (SHA-256 per monthly file) is committed after download.
