# 52 — v4 VAL Results, Combinations and Registered Decision (research/50 S2–S4)

**Order.**
1. DEV committed.
2. VAL: DEV survivors only, run once.
3. Combinations stage.
4. Decision.

Each step was committed before the next one ran.

**Files.** `external_lab/results/v4/{VAL,combos,decision}.json` and `VAL_metrics.csv`.

## S2 — VAL (2023-12-31 → 2025-05-04; non-pristine for B0)

| Var | N (B/S) | Gross exp | Net exp | ΣR gross | ΣR net | PF | Win % | Avg win / loss | Max DD | ΔR | SE | zΔ | Halves | Cost | BUY / SELL | @0.75 | @1.00+0.10 | REAL |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **B0** | 1256 (692/564) | +0.032 | −0.069 | +40.6 | −86.1 | 0.83 | 40.2 | +0.85 / −0.68 | 96.8 | — | 0.0262 | — | −0.065 / −0.073 | 0.101 | −0.016 / −0.133 | −0.119 | −0.201 | −0.056 |
| A3 | 691 (378/313) | +0.002 | −0.063 | +1.4 | −43.3 | 0.81 | 38.2 | +0.69 / −0.53 | 49.6 | +42.8 | 0.0270 | +1.94 | −0.064 / −0.062 | 0.065 | −0.049 / −0.079 | −0.095 | −0.148 | −0.058 |
| C3 | 425 (236/189) | +0.027 | −0.061 | +11.5 | −26.1 | 0.83 | 48.0 | +0.64 / −0.71 | 32.2 | +60.1 | 0.0421 | +2.25 | −0.134 / +0.011 | 0.088 | +0.040 / −0.187 | −0.106 | −0.177 | −0.050 |
| E1 | 474 (233/241) | −0.020 | −0.083 | −9.7 | −39.6 | 0.71 | 41.1 | +0.49 / −0.49 | 39.6 | +46.6 | 0.0255 | +1.80 | −0.101 / −0.066 | 0.063 | −0.029 / −0.136 | −0.115 | −0.166 | −0.077 |
| E2 | 899 (479/420) | +0.001 | −0.079 | +1.2 | −70.9 | 0.77 | 41.2 | +0.64 / −0.58 | 73.6 | +15.3 | 0.0236 | +0.87 | −0.096 / −0.062 | 0.080 | −0.046 / −0.116 | −0.119 | −0.184 | −0.070 |
| E3 | 425 (209/216) | −0.014 | −0.078 | −6.0 | −33.2 | 0.74 | 41.4 | +0.53 / −0.51 | 33.2 | +53.0 | 0.0294 | +1.98 | −0.093 / −0.064 | 0.064 | −0.038 / −0.117 | −0.110 | −0.162 | −0.071 |

The REAL column uses the actual OANDA spread: mean round-trip 0.46 on VAL.

**PROMISING (research/50 §6.3): none.**

Every survivor has ΔR > 0 on VAL, because it trades less. Every one fails both:
- Δ net ≥ +0.03 (actual: −0.014 … +0.008);
- Δ gross > 0: all have **lower** gross expectancy than B0's +0.032.

**The DEV selection did not carry forward.** On VAL, the filtered subsets are no better than the trades they removed.
- The Family E score, fitted on DEV, selects trades with **worse** gross expectancy than B0 on VAL: E1 −0.020 and E3 −0.014, vs +0.032.

## S3 — combinations

**Not run.** Fewer than 2 of the families A–D were PROMISING (research/50 §6.4). Zero combination rounds were used.

## S4 — registered decision (research/23 §6, z = 3.0; DEV+VAL pooled)

| Var | DV N | DV gross | DV net | DV zΔ | Decision | Reason |
|---|---|---|---|---|---|---|
| A3 | 1746 | −0.023 | −0.092 | +10.8 | **REJECT** | gross ≤ 0 over DEV+VAL |
| C3 | 1400 | −0.022 | −0.124 | +9.8 | **REJECT** | gross ≤ 0 over DEV+VAL |
| E1 | 1399 | −0.016 | −0.089 | +10.8 | **REJECT** | gross ≤ 0 over DEV+VAL |
| E2 | 2778 | −0.022 | −0.114 | +9.8 | **REJECT** | gross ≤ 0 over DEV+VAL |
| E3 | 1350 | −0.018 | −0.094 | +10.7 | **REJECT** | gross ≤ 0 over DEV+VAL |

- Every candidate also fails PROGRESS rules 2, 3, 5, 6, 7, 8, 9, 10 and 11.
- Only rules 1 (trade count) and 4 (relative ΔR / z) pass. Those passes are the "losing less" effect.
- The other 13 singles were eliminated by the DEV screen.

**No PROGRESS candidate → STOP (research/50 §6.6).**
- Nothing is locked; `lock.json` does not exist.
- The pre-2020 holdout H was **not downloaded or run** and remains pristine.
- v3.1.2 stays live.
