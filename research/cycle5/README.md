# Cycle 5 — how it works

**Result: NO ROBUST EDGE FOUND** (see `FINAL_REPORT.md`). The live indicator `XAUUSD_5M_Structure_Zones_v3_1_2_CHANNEL_LIVE.pine.txt` is unchanged.

## Files

| Path | Content |
|---|---|
| `research/56_cycle5_protocol.md` | Pre-registered protocol: exploration on DEV → frozen grid → nested walk-forward → pristine holdout → robustness |
| `research/cycle5/FINAL_REPORT.md` | All results and the classification |
| `research/cycle5/EXPERIMENT_LOG.csv` | Every experiment (Phase E, walk-forward folds, stability map, post-hoc), failures included |
| `research/cycle5/cumulative_net_R.png` | CONTROL vs the post-hoc long-trend configuration, 2020–2026 |
| `external_lab/results/cycle5/` | Machine-readable results: `phaseE*.json`, `wf_grid.json`, `wf_results.json`, `posthoc_*.json` |
| `external_lab/xlab/wf/sim.py` | Exit-model simulator. The default equals the B0 ledger exactly. Also `greedy()`, the one-slot ledger. |
| `external_lab/xlab/wf/core.py` | Engine scale variants, 20-day trend feature, metrics, paired statistics |
| `external_lab/xlab/wf/explore.py`, `explore2.py` | Phase E (DEV only) |
| `external_lab/xlab/wf/walkforward.py` | Phase W (`--stage grid`, then commit, then `--stage run`) |
| `external_lab/xlab/wf/posthoc.py`, `robust.py`, `plot.py` | Descriptive break tests and the figure |
| `external_lab/tests/test_wf_cycle5.py` | Simulator equals ledger; filter path; R-target / break-even / trail / partial / delay semantics; day-trend causality; costs |

## Re-run

Run from `external_lab/`. The OANDA cache must exist; see `external_lab/README.md` for `xlab.cli download`.

```bash
.venv/Scripts/python -m pytest -q
```

```bash
.venv/Scripts/python -m xlab.wf.explore2
```

```bash
.venv/Scripts/python -m xlab.wf.walkforward --stage run
```

```bash
.venv/Scripts/python -m xlab.wf.robust
```

`walkforward --stage run` refuses to run unless `results/cycle5/wf_grid.json` is committed unmodified.

## Execution assumptions

- Signals are formed only on completed 5M bars.
- Entry is at the next bar's open.
- The structural stop defines 1R.
- 1M data is used only to order a stop and a target hit in the same bar.
- Management rules act from the bar after they trigger.
- Costs: 0.50 / 0.75 / 1.00 + 0.10 spread / slippage, plus the actual OANDA spread as a separate row.
