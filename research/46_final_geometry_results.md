# 46 — Final Geometry Results (research/45)

**Order.** Spec `1a024d2` → DEV → VAL → decision (locked) → OOS stage. OOS was **not run**, because no variant reached PROGRESS. Files: `external_lab/results/final/{DEV,VAL,decision,OOS}.json`.

Net / gross in R per trade at spread 0.50; PF is net.

| Variant | DEV net / gross / PF | VAL net / gross / PF | DEV+VAL net / gross | @0.75 DEV / VAL | ΔR vs B0 DEV+VAL (z) | Decision |
|---|---|---|---|---|---|---|
| B0 (v3.0 engine) | −0.196 / −0.074 / 0.60 | −0.069 / +0.032 / 0.83 | −0.157 / −0.041 | −0.257 / −0.119 | — | reference |
| A1 floor 0.5 ATR | = B0 | = B0 | −0.157 / −0.041 | = B0 | 0.0 | REJECT (gross ≤ 0) |
| A2 floor 1.0 ATR | = B0 (±0.0001) | = B0 | −0.157 / −0.041 | = B0 | +0.2 (z 0.12) | REJECT |
| A3 floor max(1 ATR, 5 USD) | −0.145 / −0.056 / 0.61 | −0.063 / +0.018 / 0.82 | −0.120 / −0.033 | −0.190 / −0.103 | +150.7 (z 3.42) | REJECT (gross ≤ 0) |
| B1 sweep + retest, structural target | −0.366 / +0.003 / 0.61 | −0.329 / −0.038 / 0.64 | −0.356 / −0.008 | −0.551 / −0.474 | — | REJECT |
| B2 sweep + retest, 2R | −0.350 / −0.008 / 0.61 | −0.314 / −0.044 / 0.64 | −0.340 / −0.017 | −0.521 / −0.449 | — | REJECT |
| B3 sweep + next-bar confirm | −0.311 / +0.005 / 0.64 | −0.263 / −0.010 / 0.69 | −0.298 / +0.001 | −0.469 / −0.390 | — | HOLD (no code change) |

## FACT

- **B0's structural stops already exceed 1 ATR** in almost every trade, so ATR floors (A1, A2) change nothing.
- **A3's 5 USD floor lowers cost in R** (DEV 0.122 → 0.089; VAL 0.101 → 0.081). That narrows the DEV/VAL cost gap: the H2 regime effect exists and is partly geometric.
  - The ΔR gain is mainly **rescaling**: the same dollar outcomes are divided by a larger 1R. Gross expectancy stays ≤ 0 and net stays negative in both segments.
  - That is the "losing less" case the brief rules out.
- **Sweep + retest has zero gross edge** (−0.04 … +0.005 R). Even with a 1-ATR stop floor, cost is 0.25–0.37 R per trade on 2020–2025 5M ATR, so it is deeply net-negative at every cost level.

## REGISTERED DECISION

- **No PASS.** A1, A2, A3, B1 and B2 are **REJECT**. B3 is **HOLD** (pooled gross +0.001; every progress rule fails).
- No combination round was run, and OOS was not run.
- **v3.0 remains the live engine.** `XAUUSD_5M_Structure_Zones_v3_1_LIVE.pine.txt` was **not** created, because no validated improvement exists.
- **The final experiment also failed. Profitability remains unproven.**
