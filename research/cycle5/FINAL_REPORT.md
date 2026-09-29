# Cycle 5 — Final Report: Can the XAUUSD 5M structure engine be turned into a profitable system?

## FINAL CLASSIFICATION: **NO ROBUST EDGE FOUND**

- No configuration survived the registered walk-forward.
- The only positive result (long-only + trend-capture exit, 2024–26) was found **post-hoc**. It is negative in 2020–23, fails at the HIGH-stress cost, and behaves like regime-dependent gold beta.
- `XAUUSD_5M_Structure_Zones_v3_1_2_CHANNEL_LIVE.pine.txt` stays live and unchanged.
- **No experimental Pine strategy was produced**, because nothing survived.

**Protocol.** `research/56_cycle5_protocol.md`, committed (`add43c7`) before any cycle-5 result.

**Order of commits.**
1. Protocol.
2. Framework (`e553ad8` includes Phase E + the frozen grid).
3. Walk-forward (`07404cf`).
4. Post-hoc robustness and this report.

---

## 1. Source of truth, data, execution

| Item | Value |
|---|---|
| **Engine** | `external_lab`: exact Python port of the DEEP LAB **B0** (PHASE2 A+E, 5M close rejection) = the v3.1.2 trading engine. The live Pine file is only a display. |
| **Data** | OANDA XAU_USD M5 + M1, bid / mid / ask, 2020-01-01 → 2026-09-29. **MID** is the signal feed. 162 / 162 files are SHA-identical to the committed manifest. |
| **Execution (unchanged)** | Completed 5M bars. Signal = plan-valid RTC at the close; entry at the **next bar open**. 1R = \|fill − structural stop\|. One position; no pyramiding. Gap-through-stop entries excluded. 1M used only to order a same-bar stop + target (unresolved = stop). |
| **New exit conventions** | Break-even / trail evaluated at the close and effective from the next bar; stops never loosen. R-targets placed at the fill. Partial = two half legs, spread counted once. |
| **Costs** | BASE 0.50 / 0; STRESS 0.75 / 0; HIGH 1.00 / 0.10. REAL = actual OANDA ask − bid at the fill and exit bars. |

**Simulator fidelity.**
- The new `xlab/wf/sim.py` with the default exit model reproduces the B0 ledger **exactly**: DEV 2804, VAL 1256, OOS 1500 trades, every trade identical.
- Its filtered greedy ledger equals the ledger's `sig_filter` path.
- Both are pinned by tests.

## 2. Baseline (CONTROL = B0) — reproduced

| | Trades (L / S) | Gross exp | Net exp | Net PF | Max DD R | Long / short net | @0.75 | @1.00 + 0.10 |
|---|---|---|---|---|---|---|---|---|
| **PARITY month** (2026-08-31 → 09-29) | 109 | +0.002 | −0.043 | 0.87 | — | — | — | — |
| **DEV** (2020-01-05 → 2023-12-31) | 2804 (1450 / 1354) | −0.074 | −0.196 | 0.60 | 549.9 | −0.203 / −0.189 | −0.257 | −0.357 |
| **VAL** (→ 2025-05-04) | 1256 (692 / 564) | +0.032 | −0.069 | 0.83 | 96.8 | −0.016 / −0.133 | −0.119 | −0.201 |
| **Historical OOS** (→ 2026-08-31, **previously exposed**) | 1500 (811 / 689) | −0.017 | −0.069 | 0.81 | 118.4 | −0.070 / −0.069 | −0.095 | −0.139 |

- Parity: 109 trades / −4.680 / +0.237 R. All 106 tests pass, including the real-data parity regressions.
- Average cost is 0.12 R per trade on DEV and 0.05–0.10 R later. Actual OANDA median spreads by year:

| 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| 0.54 | 0.31 | 0.26 | 0.27 | 0.38 | 0.63 | 0.69 |

## 3. What was already rejected (not re-run as "new")

| Research | Rejected |
|---|---|
| research/40 | B0 stand-alone, T1 touch, T2 continuation, T3 rollover, T4 time stop, T5 calendar levels |
| research/44 | H1a / H1b no-plan release; S1 / S2 sweep reversals |
| research/46 | A1–A3 stop floors; B1–B3 sweep + retest |
| research/54 (v4) | 18 signal-time filters (min R:R, level freshness / tests / age / cluster, retest timing / progress / close / depth, volatility, channel direction / position, asymmetric 1H, DEV-fitted quality score) |

**Cycle 5 therefore tested what had never been tested:**
- exits and trade management;
- engine scale;
- side asymmetry combined with new exits;
- new regime filters (20-day trend, zone width) combined with new exits.

## 4. Phase E — exploration (DEV 2020–2023 only; 53 logged experiments)

All experiments are in `EXPERIMENT_LOG.csv` and `external_lab/results/cycle5/phaseE2.json`. **RETAIN** = gross expectancy per trade better than CONTROL, paired gross z ≥ 2.

| Id | Change (vs CONTROL) | N | Gross exp | Net exp | PF | Decision |
|---|---|---|---|---|---|---|
| C0 | CONTROL | 2804 | −0.074 | −0.196 | 0.60 | — |
| X01 | nearest target TP1 | 2804 | −0.050 | −0.171 | 0.59 | RETAIN |
| X02 | no thesis exit | 2353 | −0.065 | −0.185 | 0.68 | REJECT |
| X03 / X04 / X05 / X06 | fixed 1 / 1.5 / 2 / 3 R (+ thesis) | 2804 | −0.048 / −0.062 / −0.068 / −0.068 | −0.169 … −0.190 | ≈ 0.60 | RETAIN / REJECT ×3 |
| X07 … X10 | fixed 1 … 3 R, no thesis | 2207 … 1311 | −0.051 … −0.114 | −0.169 … −0.231 | 0.71–0.74 | RETAIN / REJECT ×3 |
| X28 / X12 / X11 | break-even at 0.25 / 0.5 / 1 R | 2804 | −0.027 / −0.048 / −0.059 | −0.149 … −0.181 | 0.49–0.59 | RETAIN |
| X24 / X14 / X25 / X15 | trail 2 / 3 / 4 / 6 ATR after +1R, no target / thesis | 2122 … 1795 | −0.050 / −0.031 / −0.044 / −0.049 | −0.151 … −0.172 | 0.72–0.76 | RETAIN (hump at 3 ATR) |
| X26 / X27 | trail 3 ATR from +0.5 / +2 R | 2317 / 1603 | −0.024 / −0.034 | −0.145 / −0.153 | 0.72 / 0.80 | RETAIN |
| X21 / X17 / X22 / X18 | time exit 6 / 12 / 24 / 48 bars | 2804 | −0.022 / −0.031 / −0.049 / −0.053 | −0.144 … −0.174 | 0.48–0.60 | RETAIN (monotone) |
| X19 / X20 | partial 50 % at 1R (+ structural / + trail) | 2804 / 2045 | −0.061 / −0.043 | −0.183 / −0.163 | 0.58 / 0.73 | REJECT / RETAIN |
| G01 / G02 / G03 | pivots 5/5, 8/8, ATR-scaled distances | 2512 / 2200 / 4683 | −0.066 / −0.065 / −0.023 | −0.189 / −0.186 / −0.216 | 0.52–0.65 | REJECT |
| G04 / G06 … G09 | pivots 8/8 or 5/5 + R-targets / trail / trend | 1029–1664 | −0.041 … −0.074 | −0.160 … −0.192 | 0.74–0.79 | mixed; no plateau |
| S01 / S02 | long only / short only | 1450 / 1354 | −0.082 / −0.066 | −0.203 / −0.189 | 0.58 / 0.61 | REJECT / RETAIN |
| S03 | long only + 3 ATR trail | 1177 | −0.012 | −0.132 | 0.79 | RETAIN |
| F01 / F02 | 20-day trend (frozen exit / + trail 3 ATR) | 1531 / 1220 | −0.077 / **+0.005** | −0.197 / −0.114 | 0.59 / 0.81 | REJECT / RETAIN |
| F07 / F08 | 20-day trend + trail 2 / 4 ATR | 1263 / 1193 | −0.019 / −0.038 | −0.137 / −0.157 | 0.77 / 0.75 | RETAIN |
| F10 / F11 | 20-day trend + trail, long / short | 681 / 558 | **+0.028** / −0.028 | −0.090 / −0.148 | 0.85 / 0.75 | RETAIN |
| F03 / F04 / F05 / F06 | risk ≥ 10 × spread; narrow zone; 1H-aligned (with new exits) | 315–853 | −0.076 … −0.013 | −0.106 … −0.146 | 0.67–0.81 | mixed |

**Phase E facts.**
- Management that takes profit early or holds trends improves **gross** expectancy by 0.02–0.10 R per trade.
- **No DEV configuration comes close to covering DEV costs:** 0.10–0.14 R per trade. The best net is −0.090.
- Larger structure (pivot 5/5, 8/8) and ATR-scaled distances do not help.
- The shorter-is-better time-exit gradient suggests the little information the signal carries is exhausted within minutes. Short holds do not reduce cost per trade, so net does not improve.

## 5. Phase W — nested walk-forward (the arbiter)

**Setup.**
- Grid: 37 configurations built from the RETAIN factors, frozen and committed before the run (`results/cycle5/wf_grid.json`).
- Training: expanding from 2020-01-05. A training trade must have **exited** before its test block.
- Selection: max(training net exp − 1 SE) among configurations with ≥ 150 training trades. FLAT if ≤ 0.

| Fold | Test block | Best training config | Its training net / gross | Training lower bound | Selected |
|---|---|---|---|---|---|
| W1 | 2024 | 20-day trend + long + 3 ATR trail | −0.090 / +0.028 | −0.149 | **FLAT** |
| W2 | 2025 | same | −0.045 / +0.070 | −0.095 | **FLAT** |
| W3 | 2026-01 → 08 | same | −0.023 / +0.079 | −0.064 | **FLAT** |

**Forward aggregate: 0 trades.**
- **Robust-edge criterion: FAIL.**
- Phase H (the pristine pre-2020 holdout) was **not run** and remains pristine.

**Stability map** (each grid configuration fixed, 2024-01 → 2026-08; **previously exposed, descriptive, cannot overrule W**). Top 5 by net, of 37:

| Config | N | Gross | Net | @0.75 | @1.00 + 0.10 | REAL | PF | Max DD | Long / short |
|---|---|---|---|---|---|---|---|---|---|
| L_X14 long + 3 ATR trail | 1156 | +0.145 | **+0.071** | +0.035 | −0.032 | +0.065 | 1.14 | 30.8 | +0.071 / — |
| H1_X14 1H-aligned + trail | 681 | +0.117 | +0.045 | +0.009 | −0.057 | +0.036 | 1.08 | 42.1 | +0.094 / −0.031 |
| T20L_X14 | 793 | +0.105 | +0.030 | −0.007 | −0.074 | +0.023 | 1.06 | 25.7 | +0.030 / — |
| T20_X25 | 1125 | +0.067 | −0.005 | −0.040 | −0.105 | −0.012 | 0.99 | 53.9 | +0.059 / −0.129 |
| T20_X14 | 1181 | +0.065 | −0.006 | −0.042 | −0.107 | −0.014 | 0.99 | 48.8 | +0.041 / −0.100 |
| C0 CONTROL | 2756 | +0.005 | −0.069 | −0.106 | −0.167 | −0.075 | 0.82 | 198.1 | −0.045 / −0.098 |

- 34 of 37 fixed configurations are net-negative over 2024–26.
- In the configurations that trade both sides, **short trades are negative everywhere**; the positive part is the long side.

## 6. Trying to break the best-looking result (post-hoc, descriptive)

L_X14 was chosen by looking at the 2024–26 map. It is the best of 37, so selection bias is expected.

| Test | Result | Verdict |
|---|---|---|
| Out-of-selection history, 2020–2023 | net per year: 2020 −0.141; 2021 −0.202; 2022 −0.143; 2023 −0.031 (gross −0.037 … +0.096) | **broken** |
| Full 2020-01 → 2026-08 | n 2333, net **−0.031**, PF 0.95, max DD 190 R | **negative** |
| Random-entry long, same exit and matched risk (20 seeds) | 2024–26: L_X14 +0.071 vs random median +0.015 (max +0.068). 2020–23: −0.132 vs random −0.140. | structure adds something only in 2024–26 |
| HIGH cost 1.00 + 0.10 (2024–26) | −0.032 | **fails** |
| STRESS 0.75 / REAL spread | +0.035 / +0.065 | holds |
| Worse fills (−5 % R per trade) | +0.021 | thin |
| One-bar entry delay | +0.048 | holds |
| Missed trades 10 % / 20 % (200 MC runs) | median +0.067 / +0.059; negative in 0 % / 0.5 % of runs | holds |
| Trail 2 / 4 / 6 ATR; activation 0.5 / 2 R | +0.058 / +0.098 / +0.133; +0.025 / +0.113 | wide plateau in 2024–26 (a trend regime) |
| Remove "long only" | −0.026 (shorts −0.123) | the long side is the whole effect |
| Add back the thesis exit / structural target | −0.036 / −0.045 | the "edge" is only holding longs |
| By session (2024–26) | LONDON −0.176; others +0.08 … +0.19 | uneven |
| By volatility tercile | low +0.141, mid +0.061, high +0.012 | — |
| Bootstrap 90 % CI of net exp (2024–26) | [−0.004, +0.145]; P(≤ 0) = 6 % | not significant after selection among 37 |
| Trade-order reshuffle max DD | actual 30.8 R; median 32.9; p95 51.5 | — |
| Alternative start dates (fixed config to 2026-08) | 2020 −0.031; 2022 +0.017; 2023 +0.052; 2024 +0.071; 2025 +0.056 | start-date dependent |
| Warm-up (engine from 2022 instead of 2020) | identical trades | engine converged |

**Interpretation (HYPOTHESIS, not a finding).**
- Gold rose about **+31 %** over 2020–23 and about **+102 %** over 2024-01 → 2026-08. A long-only trend-holding exit harvests that drift.
- The structure entries add a few hundredths of R over random long entries **only** in the strong-trend regime.
- It lost 2020–2023 and fails the HIGH cost row, so it is not an edge that survives regime or execution changes.

The pristine pre-2020 holdout was **not** spent on it:
- 2020–23 is already out-of-selection evidence against it;
- the holdout is kept for a structurally different hypothesis.

## 7. Parameter sensitivity summary

| Parameter | DEV result |
|---|---|
| Fixed-R target | gross falls monotonically as the target widens (1R best) |
| Time exit | gross improves monotonically as holds shorten (6 bars best) |
| Trail distance | hump at 3 ATR on DEV; widening improves it in 2024–26. The optimum depends on the regime. |
| Break-even trigger | earlier is better for gross but lowers PF (0.49 at 0.25R) |
| Pivot length 3 → 5 → 8 | no gain |

No parameter produced a positive net region on DEV; the plateaus exist only in gross expectancy.

## 8. Limitations

- Every 2020–2026 period is previously exposed.
- **Only fresh prospective data** (≥ 2026-09-30), or the untouched pre-2020 holdout, can give independent evidence.
- Single broker feed (OANDA MID). Aggregate, not trade-level, TradingView parity.
- Fixed-USD engine distances make costs heavier in the lower-price early years (known since research/34).
- Bid / ask execution was modelled via the REAL spread cost, not via separate bid / ask fills.
- The walk-forward selection used the expanding window registered in research/56. A rolling window would weight 2024–26 more, and would be an unregistered variant.

## 9. Exact final rules

**None adopted.** The live engine and indicator remain v3.1.2.
