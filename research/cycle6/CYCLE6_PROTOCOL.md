# Cycle 6 Protocol — Genuinely Different, Higher-Timeframe XAUUSD Mechanisms

**When written.** Before any Cycle-6 strategy outcome was computed. Only the Stage 1 checks and the Stage 2 cost analysis (descriptive, no trade outcomes) preceded it.

**B0 is closed.** Nothing here reuses the B0 state machine, its filters or its exits. The live `XAUUSD_5M_Structure_Zones_v3_1_2_CHANNEL_LIVE.pine.txt` and all locked earlier results stay untouched.

## 1. Stage 1 — checks (done)

- Tests: 106 / 106 pass, including the real-data parity regressions (B0 parity month 109 / −4.680 / +0.237).
- Cycle 5 artifacts are intact. The live file is unchanged.
- Data: 162 / 162 OANDA files are SHA-identical to the manifest.
  - M5 + M1, bid / mid / ask, 2020-01-01 23:00 → 2026-09-29 14:45 UTC.
  - **MID** is the signal feed (unchanged). M1 is used for intrabar ordering only. The M5 ask − bid is used for the REAL-cost row.
- Deterministic aggregates (`xlab/c6/bars.py`), built from M5 with no gap filling:

| TF | Bars | Alignment |
|---|---|---|
| 15M | 159 459 | UTC |
| 30M | 79 741 | UTC |
| 1H | 39 884 | UTC |
| 4H | 10 429 | 4-hour blocks from the 17:00 New York feed-day open, DST-aware |
| D | — | feed day |

- A higher-timeframe bar is usable only from the close of its last M5 bar (`known_at`). This rule is pinned by an anti-lookahead test.

## 2. Stage 2 — cost-to-risk (descriptive; `results/cycle6/stage2_cost_to_risk.json`)

Medians over 2020–2026.

| Exec TF | ATR | Structural stop | 0.50 in R (struct / 1.5 ATR) | 0.75 in R | 1.00 + 2 × 0.10 in R | REAL in R |
|---|---|---|---|---|---|---|
| 5M | 1.47 | 2.66 | 0.19 / 0.23 | 0.34 | 0.55 | 0.17 |
| 15M | 2.65 | 4.78 | 0.11 / 0.13 | 0.19 | 0.30 | 0.09 |
| 30M | 3.80 | 7.09 | 0.07 / 0.09 | 0.13 | 0.21 | 0.06 |
| 1H | 5.44 | 10.66 | 0.05 / 0.06 | 0.09 | 0.15 | 0.04 |
| 4H | 10.90 | 21.57 | 0.02 / 0.03 | 0.05 | 0.07 | 0.02 |

- Cost in R falls roughly with √(timeframe).
- In 2021–2023 (low price, low ATR), 15M still costs about 0.15–0.18 R per trade at a 1.5-ATR stop. 1H costs about 0.08 R.
- **Therefore every family is pre-registered at two execution timeframes, 15M and 1H.**

## 3. Execution model (all families)

- Signals are formed only at the **close of a completed execution bar**, using only completed higher-timeframe bars and confirmed pivots.
- **Entry:** market, at the open of the next M5 bar (= the next execution bar's open).
- **Trade path:** simulated on **M5 bars**.
  - Stop / target intrabar. An open beyond the level fills at the open.
  - Stop and target in the same M5 bar: ordered by M1; unresolved = stop.
- Gap-through-stop entries (risk ≤ 0 at the fill) are excluded.
- Management (trail, time exit) is evaluated at execution-bar closes and effective from the next bar. Stops never loosen.
- **One position per strategy.** A new signal is taken only after the previous trade has exited. No pyramiding.
- **Costs** (net R = gross − cost / 1R):

| Scenario | Spread | Slippage per market fill |
|---|---|---|
| BASE | 0.50 | 0.00 |
| STRESS | 0.75 | 0.00 |
| HIGH | 1.00 | 0.10 (entry + non-limit exit) |
| REAL (separate row) | (ask − bid at the fill + at the exit) / 2 | — |

- **Sizing.** Every result is in R: fixed fractional risk, identical risk per trade.
  - Dollar and % results use the research-account convention: **$10 000, 0.5 % risk per trade**, compounding.
  - Drawdown is reported in R and in %.

## 4. Families and simple baselines (rules fixed now)

Notation:
- X = execution TF (15M or 1H);
- C = context TF: **1H** for X = 15M, **4H** for X = 1H;
- ATRx / ATRc = ATR(14) on X / C;
- pivots = confirmed 3 / 3 swing pivots on C, used only after confirmation.

**Common baseline exit:** fixed stop, fixed **2R** target, time exit after **96** X-bars (at the next open).

### Family A — HTF breakout → pullback → continuation (not the B0 state machine)

1. **Breakout.** A C-bar closes above the latest confirmed, still-unbroken C pivot high P. The direction is up, the level is P. Shorts mirror this.
   - A newer breakout replaces an older setup. One setup per direction is active.
2. **Pullback window.** 24 C-bars from the breakout.
   - An X-bar low ≤ P + 0.25 ATRc marks the pullback.
   - Any X close < P − 0.5 ATRc cancels the setup.
3. **Confirmation.** After the pullback, the first X-bar that closes above the previous X-bar's high → **signal** (one per setup).
4. **Stop** = P − 1.0 ATRc (below the broken level). **Target** = 2R.

### Family B — HTF trend + X-TF consolidation → expansion

- **Trend:** C close > EMA50(C) **and** EMA50 rising over 5 C-bars (up); mirror for down.
- **Box:** high / low of the 16 X-bars before the signal bar. Compressed if box width ≤ 1.5 × ATRc.
- **Signal:** an X-bar closes above the box high while the box was compressed and the trend is up (mirror for shorts).
- **Stop** = the opposite side of the box, at least 1.0 ATRx from the entry reference close. **Target** = 2R.

### Family C — Asian range → London / NY expansion (continuation; not the rejected S2 sweep reversal)

- **Asian range:** the M5 high / low from 19:00 to 02:59 New York (DST-aware).
- **Signal:** between 03:00 and 11:59 New York, the first X-bar that **closes** outside the range, in the direction of the break. One trade per day.
- **Stop** = the range midpoint. **Target** = 2R.
- **Time exit** at 16:00 New York (the next M5 open after 16:00), in addition to the 96-bar cap.
- Only X = 15M and 30M are meaningful (1H is too coarse for the window). **30M replaces 1H for this family.**

### Family D — volatility compression → expansion (no trend condition)

- **Compression:** ATRx at the previous bar is at or below the **20th percentile** of ATRx over the trailing 30 feed days.
- **Signal:** the X close is outside the previous 12-bar Donchian channel, in the direction of the break.
- **Stop** = 1.5 ATRx. **Target** = 2R.

### Family E — HTF momentum / trend following (must beat gold beta)

- **Signal:** a C-bar closes above the prior 20-bar C Donchian high (long) or below the low (short). It is executed from the next X open.
- **Stop** = 2 ATRc.
- **No target.** Close-based chandelier trail of 3 ATRc from the best C close, updated at C closes.
- **Exit** on the trail or after 30 C-bars.

## 5. Benchmarks (Stage 5; every family, same period)

| Id | Benchmark |
|---|---|
| RAND | Random X-bar entry times (the family's trade count per year × 3, drawn uniformly, 20 seeds), the **same side mix**, the same stop distance in ATR units (drawn from the family's own distribution) and the same exit rules. One-slot. It measures whether the **entry** has information. |
| LONG | The same as RAND, but always long. It measures what gold beta alone gives with the same exits. |
| MA | Random entry times, side = sign(C close − SMA50(C)), same exits. A simple-trend benchmark. |
| DONCH | Family E itself acts as the simple N-bar-breakout benchmark for A / B / D. |

## 6. Development discipline and validation

**Data.** 2020-01-06 → 2026-09-29, all **previously exposed**.
- DEV = 2020-01-06 → 2023-12-31. FORWARD = 2024-01-01 → 2026-09-29.
- **Pre-2020 is locked** (§8).

**Step 1 — baselines on DEV (10 runs: 5 families × 2 execution TFs).**
- A family / TF is **RETAINED** if on DEV:
  - N ≥ 100;
  - gross expectancy ≥ +0.05 R;
  - gross expectancy − RAND median gross ≥ +0.03 R.
- Otherwise **ABANDONED**. There are no rescue variants.

**Step 2 — small research inside retained families (DEV only).**
- At most **8 variants per retained family / TF**. Exits: 1.5R, 3R, 3 ATRc trail with no target; plus at most 2 single-feature gates stated with a hypothesis.
- The DEV-best variant and its immediate neighbours form the family's frozen walk-forward grid.

**Step 3 — walk-forward** (grid frozen and committed first).
- Expanding training from 2020-01-06. Test blocks: 2024, 2025, 2026-01-01 → 2026-09-29.
- Training trades must have exited before the test block.
- **Selection:** max(training net − 1 SE) among configurations with ≥ 60 training trades. **FLAT** if ≤ 0.
- The forward trades are aggregated only from test blocks.
- Also reported: each retained family's **DEV-frozen** configuration run unchanged over FORWARD.

## 7. Promotion gates (all required before any pre-2020 unlock)

1. The FORWARD walk-forward aggregate:
   - ≥ 60 trades;
   - net > 0 at BASE and STRESS;
   - net ≥ 0 at HIGH;
   - gross > 0;
   - PF ≥ 1.15;
   - ≥ 2 of 3 blocks net ≥ 0, and no block < −0.15 R per trade.
2. FORWARD net expectancy exceeds the RAND median by ≥ 0.05 R **and** exceeds LONG and MA.
3. **Robustness** (the forward period of the selected configuration):
   - one-bar delay net > 0;
   - HIGH-cost net ≥ 0;
   - ±1-step parameter neighbours net > 0;
   - 20 % missed trades: median net > 0;
   - bootstrap P(net ≤ 0) ≤ 10 %;
   - no single year > 60 % of total net R;
   - both sides net ≥ −0.05, unless the design is one-sided **and** it beats LONG;
   - bull / bear sub-periods (C trend) both net ≥ 0.
4. **Exactly ONE** candidate is chosen. Its rules, parameters, code hash and the decision to unlock are committed **before** pre-2020 data is downloaded.

## 8. Pre-2020 holdout

- **Unlocked only through §7.**
- Signals 2016-01-04 → 2019-12-31. Indicators warm from 2015-11-01. Run once.
- **PASS:**
  - ≥ 40 trades;
  - gross > 0;
  - net ≥ 0 at BASE;
  - PF ≥ 1.0;
  - net ≥ RAND median.
- The result is recorded regardless of outcome. No modification afterwards.
- **If §7 is never met, pre-2020 stays locked**, and the report says why.

## 9. Final classification (one of)

- ROBUST NEW EDGE FOUND — HOLDOUT PASSED
- ROBUST HISTORICAL EDGE FOUND — PROSPECTIVE OOS STILL REQUIRED
- PROMISING BUT INSUFFICIENT EVIDENCE
- NO ROBUST EDGE FOUND

## 10. Logging

`research/cycle6/`:
- `EXPERIMENT_LOG.csv` (every run, including rejections);
- `FINAL_REPORT.md`, `README.md`;
- charts.

`external_lab/results/cycle6/` holds the machine-readable results. `external_lab/xlab/c6/` holds the code, with tests in `external_lab/tests/test_c6_*.py`.
