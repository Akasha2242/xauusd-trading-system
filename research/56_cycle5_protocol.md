# 56 — Cycle 5 Protocol: Exploration → Walk-Forward → Pristine Holdout (written before any cycle-5 result)

**Question.** Can the existing structure information be turned into a system with a **robust net edge**? That includes:
- trade management and exits;
- engine scale;
- regime and side;
- filters.

**Scope.** Research only. `XAUUSD_5M_Structure_Zones_v3_1_2_CHANNEL_LIVE.pine.txt` stays frozen.

## 0. Project map (source of truth; locked items)

| Item | State |
|---|---|
| **Source of truth** | `external_lab/` Python port of `XAUUSD_5M_Research_Strategy_v2_3_DEEP_LAB.pine`. B0 = PHASE2 A+E engine with 5M close rejection = the v3.1.2 trading engine. Aggregate TradingView parity is exact on the reference month (research/36). |
| **Data** | OANDA XAU_USD M5 + M1, bid / mid / ask, 2020-01-01 → 2026-09-29 14:45 UTC. 162 monthly parquet files, SHA-identical to `data_manifest.json`. **MID** is the signal feed. Tie rule LsRn. |
| **Commands** | `xlab.cli download / integrity / parity / segments / research / nextgen / trace-diff`; `xlab.final`; `xlab.v4 --stage …` |
| **Tests** | 97 (engine, ledger, TA / clock, analysis / trace / data, parity regression on real data, static Pine locks v3.0 / v3.1 / v3.1.2, v4 research) |
| **Parity benchmarks** | PARITY month 109 trades / −4.680 / +0.237 R (and the alt observation 103 / −5.878 / −1.164). DEV / VAL / OOS B0 traces committed (`results/research/traces`). |
| **Locked, rejected** | B0 stand-alone; T1 touch; T2 continuation; T3 rollover; T4 time stop; T5 calendar levels (research/40). H1a / H1b; S1 / S2 sweeps (research/44). A1–A3 stop floors; B1–B3 sweep + retest (research/46). v4: 18 filters (min R:R, level quality, retest quality, regime / channel, DEV-fitted score) (research/54). |
| **Locked segments** | DEV 2020-01-05 → 2023-12-31, VAL → 2025-05-04, OOS → 2026-08-31. **All previously exposed.** |
| **Untouched** | **Pre-2020** OANDA history: never downloaded. FORWARD data (≥ 2026-09-30) does not exist yet. |

**What is new in cycle 5.** Nothing before tested **exits / trade management** or **engine scale** (pivot length, ATR-scaled distances) with the ledger. Filters were tested only with the frozen B0 exit.

## 1. Execution model (unchanged)

- Completed 5M bars only. Signal = a plan-valid RTC at the bar close.
- Market entry at the **next bar open**.
- 1R = |fill − initial structural stop|.
- One position at a time; no pyramiding.
- Gap-through-stop entries are excluded (as in the ledger).
- Same-bar stop + target is ordered by 1M; unresolved = stop.
- 1M is used for nothing else.

**Exit-model conventions (new, explicit).**
- Stop / target: intrabar; open beyond → fill at the open.
- Thesis / engine exits, time exits: next open.
- Management rules (break-even, trailing) are evaluated at a completed bar's close and take effect from the **next** bar. A stop is never loosened.
- An R-multiple target is set at the fill.
- **Partial exit:** two half-size legs. The spread is counted once over the whole position; slippage is counted per non-limit fill, weighted.

**Costs.**
- BASE 0.50 / 0.00; STRESS 0.75 / 0.00; HIGH 1.00 / 0.10.
- REAL (separate, descriptive): the actual OANDA ask − bid at the fill and exit bar opens, halved and summed.

## 2. Phases (in this order; each is committed before the next)

### Phase E — exploration (hypothesis generation)

- **Data:** DEV only (signals 2020-01-05 → 2023-12-31).
- One-factor-at-a-time experiments against CONTROL (B0), coarse grids, each logged in `EXPERIMENT_LOG.csv`, successes and failures alike.
- **Families:**
  - X: exits / management;
  - G: engine scale (pivot length; ATR-mode distances);
  - F: filters / regime, only as new combinations with a different exit or scale — the v4 filters with the B0 exit are not re-run;
  - S: side (long / short asymmetry).
- **Classification per experiment:** REJECT / RETAIN / CANDIDATE.
  - RETAIN needs a DEV **gross** expectancy improvement vs CONTROL with |z| ≥ 2 on the paired statistic, in a stable parameter region (neighbouring values in the same direction).
- **Output:** a **frozen configuration grid** for Phase W, built from RETAIN / CANDIDATE factors only, at most **60 configurations**, plus CONTROL. It is committed before Phase W.

### Phase W — nested chronological walk-forward (the arbiter)

- **Folds** (test = one calendar block; training = everything from 2020-01-05 up to the block start, expanding):

  | Fold | Test block |
  |---|---|
  | W1 | 2024-01-01 → 2025-01-01 |
  | W2 | 2025-01-01 → 2026-01-01 |
  | W3 | 2026-01-01 → 2026-08-31 |

  - Test blocks lie outside the Phase E exploration window (DEV).
  - These periods were exposed for **B0** in earlier cycles; they are labelled "previously exposed historical data".
- **Selection inside each training window (fixed now).**
  - Among grid configurations with ≥ 150 training trades, take the one with the highest **(training net expectancy at BASE − 1 × its SE)**.
  - If no configuration has a positive lower bound, the fold trades **nothing** (FLAT). Flat is a legitimate outcome.
- **Aggregate** the forward test trades only.
- **Robust historical edge** is claimed only if **all** of the following hold:
  - the aggregated forward trades have ≥ 150 trades;
  - net expectancy > 0 at BASE **and** at STRESS 0.75;
  - PF ≥ 1.10;
  - every fold is net ≥ 0 at BASE, or FLAT;
  - neither side's forward net expectancy < −0.05.
- **Also reported:** each grid configuration's fixed (non-selected) forward results, per fold, as a stability map. This is descriptive and cannot overrule the selection rule.

### Phase H — pristine backward holdout (once)

- **Runs only if** Phase W meets the robust-edge criterion.
- **Configuration:** the one the Phase W rule selects on the full 2020-01-05 → 2026-08-31 window.
- **Data:** run once on signals 2016-01-04 → 2020-01-01, engine warm from 2015-11-01. This data is downloaded only then.
- **Pass:**
  - ≥ 100 trades;
  - gross > 0;
  - net ≥ 0 at BASE;
  - PF ≥ 1.0;
  - both halves net ≥ 0.

### Phase R — robustness

**Survivors only.** The checks are:
- STRESS and HIGH costs;
- REAL bid / ask spread;
- one-bar entry delay;
- 10 % / 20 % random missed trades (Monte Carlo);
- 5 %-of-R worse fills;
- ±1 grid step on each parameter;
- removing each component;
- by year, session, side and volatility tercile;
- trade-order reshuffle max-DD distribution;
- bootstrap CI of expectancy;
- alternative start dates;
- warm-up sensitivity.

**Failure** = the edge disappears under a small realistic change.

## 3. Final classification (one of)

- **ROBUST HISTORICAL EDGE FOUND — PROSPECTIVE OOS STILL REQUIRED:** W + H + R all pass.
- **PROMISING BUT INSUFFICIENT EVIDENCE:** W passes but H or R does not; or W is marginal.
- **NO ROBUST EDGE FOUND.**

Because every 2020–2026 period is exposed, even a pass is **"Historical robustness demonstrated; fresh prospective OOS still required."**

## 4. Deliverables

- `research/cycle5/FINAL_REPORT.md`, `EXPERIMENT_LOG.csv`, `README.md`
- `external_lab/results/cycle5/` (machine-readable)
- `external_lab/xlab/wf/` (implementation) + tests
- An experimental Pine strategy **only** for a surviving candidate. It is a separate file; the live v3.1.2 stays untouched.
