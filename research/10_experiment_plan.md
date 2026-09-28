# 10 — Experiment Plan (design only — nothing has been run)

This plan defines **what** will be tested, **how** results will be measured, and **how** curve-fitting will be prevented. No parameters are optimised here and no dates are chosen for their results.

## 1. Research vehicle

A separate future file (name to be approved later, e.g. `XAUUSD_5M_Research_Strategy_v2.pine`) implementing the engine as a `strategy()` **for measurement only**:

- `calc_on_every_tick = false`; market-order entries fill at the **next bar open** (TradingView default).
- Entry reference = open of the bar after RETEST CONFIRMED (the realistic fill), with the rejection close logged as the "indicator reference" for comparison.
- Explicit spread + slippage model (§6); no broker connection, no alerts to any execution service.
- Every setup (including WAIT reasons, EXPIRED, NOT CHASED, NO ROOM, AMBIGUOUS) is logged, not only trades.
- Optional Bar Magnifier comparison run (Premium+), reported separately.

## 2. Baselines

| ID | Definition | Purpose |
|---|---|---|
| **B0** | Exact v1.1 logic reproduced in the research strategy (verified by matching v1.1 event markers bar-for-bar on a sample period) | The reference point; also validates the port |
| **B1** | B0 + correctness fixes, **each also measured alone**: K3 fresh-cross/level-intact (B-02), T7 expiry split (B-03), room rule TP beyond away level (B-01), invalidation sanity bounds (B-04), consistent stop model (B-05), pessimistic scoring of ambiguous bars | The baseline every feature is compared against |

Fixes are not "features": they correct behaviour that contradicts v1.1's own stated intent. They are still measured individually so their effect on statistics is visible.

## 3. Experiment matrix (each vs B1, one change at a time where practical)

### 3.1 Structure / zone experiments

| ID | Change | Hypothesis | Primary measure |
|---|---|---|---|
| E-ZONE | Zone engine (sources: 5M pivots only) replaces single locked level | Clustering/lifecycle alone improves setup quality | Expectancy (R), false-breakout rate |
| E-CLUST-PD | E-ZONE + PDH/PDL/PWH/PWL as sources | Calendar levels add information | Expectancy vs E-ZONE |
| E-CLUST-SESS | E-ZONE + completed session H/L | Session extremes add information | same |
| E-CLUST-HTF | E-ZONE + 15M/1H pivots as sources | HTF swing locations add information | same |
| E-ROLE | Retain broken / failed levels as future zones & targets | Failed-breakout levels matter (proved significant) | Target hit rate, expectancy |
| E-FRESH | Stratify by zone age at breakout (terciles) | H-age: older levels weaker (B5) | Expectancy by stratum |
| E-TEST | Stratify by prior test count (0/1/2/3+) | H-mem vs H-deg (B4/B5 vs folklore) | Expectancy by stratum |
| E-REARM | Re-arm distance 0.5 / 0.75 / 1.0 ·ATR; TTL 10/20/30 | Episode counting robust to parameters | Stability of E-TEST conclusions |
| E-HIER | Pivot definition 3/3 vs 5/5 vs amplitude-qualified (≥ 1·ATR swing) | Higher-order structure = better breakouts | Expectancy, setup frequency |
| E-CHOCH | Label each breakout BOS vs CHOCH; stratify | Counter-structure breakouts differ | Expectancy by label |

### 3.2 Breakout experiments

| ID | Change | Hypothesis |
|---|---|---|
| E-BUF | Buffer 0.05 / 0.10 / 0.20 ·ATR (frozen at lock) | Larger buffer lowers false breakouts at the cost of later entries |
| E-DISP | Breakout bar range ≥ 1·ATR or body ≥ 60 % of range | Displacement predicts continuation (stop-cascade mechanism) |
| E-2STAGE | Second consecutive close beyond trigger required | Fewer false breakouts; fewer retests |
| E-EXT | Reject breakouts closing > 1.5·ATR beyond trigger | Over-extended breaks rarely retest cleanly |
| E-COMP | Stratify by pre-breakout compression (ATR(14)/ATR(100) tercile) | Compression → larger follow-through magnitude |

### 3.3 Retest / rejection experiments

| ID | Change | Hypothesis |
|---|---|---|
| E-MOVE | Move-away 0.25 / 0.5 / 1.0 ·ATR | Meaningful departure improves retest quality |
| E-ZW | Zone width W-A / W-B / W-C | Wick-to-body zones fit reactions better |
| E-RECL | Unified zone-failure threshold vs v1.1 reclaim | Simpler, equal or better |
| E-REJ-A…E | Rejection variants (close beyond trigger; retest-candle-break; CLV ≥ 0.6; wick ≥ 40 %; touch only) | Stronger rejection → better outcomes (TOUCH ONLY as lower bound) |
| E-PEN | Max penetration p = 0.25 / 0.5 ·ATR beyond level | Deep penetration = failure |
| E-SWEEP | Hit bar sweeps a minor low below the zone and closes back above the level | Sweep-and-reclaim = better retest (competes with E-PEN) |
| E-EXP | Retest window 12 / 24 / 36 / 48 bars | Late retests are weaker |
| E-MULTI | First retest only vs allow second armed retest | Ordinal matters (direction unknown) |

### 3.4 Context experiments

| ID | Change | Hypothesis |
|---|---|---|
| E-HTF-B | 1H structure as optional filter (skip counter-trend) | Alignment improves expectancy |
| E-HTF-C | 1H **and** 15M alignment mandatory | Stronger filter, fewer trades |
| E-HTF-D | HTF filter only in trending regime (ER/VR) | Alignment matters only when trends persist |
| E-HTF-15 | 15M only instead of 1H | Nested redundancy check |
| E-REG-ATR | Stratify/filter by ATR percentile regime | Regime dependence |
| E-REG-ER | Stratify/filter by efficiency ratio / variance ratio | Trending regimes favour breakout–retest |
| E-SESS | Stratify by session (Asia / London / NY / overlap); then filter | Time-of-day dependence |
| E-LOC | Retest zone coincides with PDH/PDL/PWH/PWL (± tolerance) | LOCATION family adds information |
| E-ROUND | Retest zone within tolerance of a $5 / $10 round number | Order clustering at round numbers |

### 3.5 Target / invalidation experiments

| ID | Change |
|---|---|
| E-TGT-1…5 | TG-1 (v1.1 pivots, with away-level rule) vs TG-2 (zones) vs TG-3 (PD/PW) vs TG-4 (unswept) vs TP1-final vs TP2-final |
| E-PROJ | Projected-target setups: keep vs convert to WAIT |
| E-ROOM | Minimum room TP1 ≥ 1R (filter) vs none |
| E-INV-A/B/C | Risk reference: recent minor swing vs breakout-leg origin vs retest swing (+ ATR buffer, sanity bounds) |
| E-INV-D | Close-based vs touch-based invalidation exit |
| E-INV-E | Pure ATR stop (control only) |

### 3.6 Low-prior experiments (run last, only if earlier waves justify)

| ID | Change | Note |
|---|---|---|
| E-VOL | Relative tick volume on breakout / rejection bar ≥ 1.5× | Tick volume on OANDA; stratify only first |
| E-DIV | RSI divergence at the retest (strictly causal definition) | Hindsight risk; low prior |
| E-KER | Kernel-extremum source (ref 03 idea) | Overlap with pivots expected |

### 3.7 Combination stage

Only features that individually beat B1 **out of sample** (§7) enter combinations; combinations are limited to **pairs and one triple**, pre-registered, and counted in the multiple-testing tally.

## 4. Protocol stages

1. **Port validation:** B0 events must match v1.1 markers bar-for-bar on a sample.
2. **Stratification first:** for context features (HTF, session, regime, location, test count, age), first *report outcomes by stratum* with B1 unchanged. Filters are only proposed where a stratum difference is large and stable.
3. **Single-feature tests** on the development set.
4. **Validation-set confirmation** of survivors.
5. **One final OOS evaluation** of the frozen candidate(s).
6. **Forward (paper) observation** in realtime without changes.

## 5. Performance metrics (collected per variant, long/short/total)

| Metric | Definition | Why |
|---|---|---|
| Setup count, trade count | All confirmed breakouts; trades = RTC setups | Frequency and sample size |
| Funnel | breakout → departed → hit → RTC → outcome; with reason counts (EXPIRED, NOT CHASED, NO ROOM, INVALIDATED, AMBIGUOUS) | Shows *where* setups die |
| False-breakout rate | Breakouts invalidated by reclaim before departure / all breakouts | Direct test of the breakout definition |
| Win rate | Trades reaching final target / trades | Reported, never used alone |
| Average winner, average loser (R) | Mean R of wins / losses | Payoff structure |
| Expectancy (R) | Mean R per trade (primary metric) | Combines win rate and payoff |
| Profit factor | Gross R won / gross R lost | Robustness of payoff |
| Max drawdown (R and %) | Peak-to-trough of cumulative R | Survivability (prop-firm constraints) |
| Longest losing streak | Consecutive losses | Psychological/prop-firm relevance |
| MAE / MFE (R and ATR) | Max adverse / favourable excursion per trade | Stop and target placement diagnostics |
| Time in trade, time to outcome | Bars from entry to exit | Capital/attention usage |
| Setup frequency | Setups per day / per session | Practicality |
| Regime / session breakdown | All metrics per stratum | Where the edge lives (if any) |
| Ambiguous-bar count | Same-bar target/invalidation cases | Honesty of results |
| Cost sensitivity | Expectancy at spread ×1, ×1.5, ×2 | Fragility to costs |
| Confidence intervals | Bootstrap 95 % CI for expectancy; Wilson CI for win rate | Uncertainty |
| M-R (secondary) | Outcome with fixed 1R/2R barriers vs direction-matched random-entry control (ref 03 idea) | Tests whether the *entry* has information independent of target choice |

**Why win rate alone is inadequate.** Win rate ignores payoff: a 70 % win rate with average win 0.4R and average loss 1R has expectancy 0.7·0.4 − 0.3·1 = −0.02R. Win rate can also be raised trivially by moving targets closer, stops further, or dropping ambiguous bars — each of which may lower expectancy. It says nothing about drawdown, streaks or cost sensitivity. Expectancy in R (with a confidence interval), profit factor and drawdown are the decision metrics; win rate is descriptive.

## 6. Costs and data limitations

- **Spread:** modelled per trade as a fixed base plus a session multiplier (e.g. wider in the Asia/rollover window and around scheduled US data). Base and multipliers must be **measured from the user's broker** (not assumed); sensitivity at ×1.5 and ×2 is mandatory.
- **Slippage:** fixed ticks per market fill plus stress runs.
- **Commission:** per the user's account model (if any).
- **Swap/rollover:** ignored for intraday trades but flag any trade held across the daily rollover.
- **Feed limitations:** OANDA XAUUSD (CFD) prices ≠ other brokers'; volume is tick volume; daily boundary depends on the feed's session; weekend gaps.
- **History length:** TradingView intraday history is plan-limited (chart 5k–40k bars; Deep Backtesting on Premium+ extends strategy history). 40k 5M bars ≈ 145 trading days. This may be **too short** for three disjoint periods with ≥ 100 trades each; see §7.4.
- **Robustness across feeds:** re-run the final candidate on at least one other XAUUSD feed (e.g. another CFD provider) and report differences.

## 7. Validation design (to prevent curve fitting)

### 7.1 Chronological split (no dates chosen for results)

Split the available history **by proportion, fixed before any run**:

| Segment | Share | Use |
|---|---|---|
| Warm-up | first 2 trading days (or longer if zone memory needs it) | Excluded from statistics (state initialisation) |
| Development (in-sample) | next 60 % | Feature exploration, stratification |
| Validation | next 20 % | Confirm survivors; choose between finalists |
| Final out-of-sample | last 20 % | **Touched once**, after freezing the candidate |
| Forward | after freeze | Realtime paper observation |

If the user later obtains longer data (Deep Backtesting or an exported dataset analysed outside TradingView), the same proportions apply.

### 7.2 Walk-forward (optional)

Rolling windows (e.g. 60 % train / 20 % test, stepping by the test length) to check stability over time. Used only for **stability**, not for re-optimising parameters per window.

### 7.3 Parameter-neighbourhood robustness

- Every numeric parameter is tested only at a **small pre-registered grid** (listed in §3).
- A feature is accepted only if **all** neighbouring grid points have the same sign of improvement and no "cliff" (a single best point surrounded by losers is rejected as overfit).
- Report the full grid, not just the best point.

### 7.4 Multiple-testing control

- Maintain a **trial count** of every variant ever run (including abandoned ones).
- Apply a correction when judging survivors: Bonferroni/Holm for a handful of pre-registered tests, or a false-discovery-rate procedure (B12) for larger sets; optionally Probability of Backtest Overfitting via CSCV (B9) on the final candidate set; Harvey–Liu style haircut when reporting any Sharpe-like figure (B10).
- **Minimum sample:** no conclusion from fewer than ~100 trades per compared arm; below that, report as "insufficient data".
- Overlapping labels: when outcomes overlap in time, purge/embargo in any cross-validation (B11).

### 7.5 Decision rules

A feature moves from TEST to candidate only if:
1. It beats B1 on **expectancy** in development **and** validation, with the validation 95 % CI of the difference not crossing zero (or, for filters, a meaningful reduction in drawdown without an expectancy loss);
2. Its parameter neighbourhood is stable (§7.3);
3. It survives the multiple-testing correction;
4. It does not reduce trade count below practical usefulness (to be agreed with the user);
5. It remains non-repainting and deterministic.

The final OOS segment is then used **once**. If the candidate fails OOS, it is **not** re-tuned on OOS data; the conclusion is recorded as a failure.

## 8. What is explicitly out of scope for testing

- Any order execution, broker or FTMO connectivity.
- Optimising parameters to maximise backtest profit.
- Presenting any output as a probability without OOS calibration.
