# Cycle 6 — how it works

**Result: NO ROBUST EDGE FOUND.** The pre-2020 holdout stays locked, and v3.1.2 is unchanged.

## Files

| Path | Content |
|---|---|
| `CYCLE6_PROTOCOL.md` | Pre-registered protocol: families A–E, execution model, benchmarks, DEV → walk-forward → gates → pre-2020 lock |
| `CYCLE6_ROUND2_ADDENDUM.md` | Families F (session drift) and G (range-extension reversal) |
| `FINAL_REPORT.md` | All results and the classification |
| `EXPERIMENT_LOG.csv` | Every run, rejections included |
| `cycle6_summary.png` | Cost-to-risk by TF; DEV baselines vs random entries; the retained run vs benchmarks |
| `external_lab/results/cycle6/*.json` | Machine-readable results |
| `external_lab/xlab/c6/bars.py`, `data.py` | Deterministic 15M / 30M / 1H / 4H / D aggregation from M5 MID; causal `known_at` / `last_known` |
| `external_lab/xlab/c6/sim.py` | Signal → next-M5-open entry → M5 path with M1 ordering; trail / time / session exits; one-slot ledger |
| `external_lab/xlab/c6/families.py`, `round2.py` | Family generators A–G |
| `external_lab/xlab/c6/bench.py` | RAND / LONG / MA benchmarks |
| `external_lab/xlab/c6/costs.py`, `run.py`, `wf.py`, `report.py` | Stage 2, steps 1–2, walk-forward, charts and log |
| `external_lab/tests/test_c6_cycle6.py` | Aggregation, 4H alignment, truncation-invariance for every family, simulator, one-slot |

## Re-run

Run from `external_lab/`. The OANDA cache must exist.

```bash
.venv/Scripts/python -m pytest -q
```

```bash
.venv/Scripts/python -m xlab.c6.costs
```

```bash
.venv/Scripts/python -m xlab.c6.run --step 1
```

```bash
.venv/Scripts/python -m xlab.c6.run --step 2
```

```bash
.venv/Scripts/python -m xlab.c6.wf --stage run
```

```bash
.venv/Scripts/python -m xlab.c6.round2 --step 1
```

```bash
.venv/Scripts/python -m xlab.c6.report
```

`wf --stage run` refuses to run unless the grid file is committed.
