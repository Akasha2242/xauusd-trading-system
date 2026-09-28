# 23 — Phase 2 Testing Protocol (CONTROL, A, E, A+E over long history)

**File under test:** `XAUUSD_5M_Research_Strategy_v2_PHASE2.pine` (Pine v6 `strategy()`, 2381 lines, CRLF).
**Status:** STATIC REVIEW PASSED — REQUIRES TRADINGVIEW COMPILATION.
**Purpose:** decide, with rules fixed **before** any new result is seen, whether A, E or A+E may progress. The default outcome is "does not progress".

## 0. Fixed before testing (do not change during this protocol)

- **Engine inputs:** all defaults (v1.1 FIXED).
- **A/E constants:** `MEM_MAX_BARS 288`, `MEM_CAP 30`, `CLUST_TOL_ATR 0.25`, `CLUST_MAXW_ATR 0.80`. These are constants, not inputs.
- **Costs:** spread 0.50, slippage 0.00 (primary). Stress values are computed by the table itself (§5).
- **Ledger:** "use 1M data to order same-bar stop/target" ON. Research account 10,000 and risk 0.5 % (they affect $ only, not R).
- **Properties:** commission 0, slippage 0, "Recalculate on every tick" OFF, "Fill orders on bar close" OFF.
  - Bar Magnifier OFF for the primary runs.
  - Bar Magnifier ON as one sensitivity run per mode, if the plan allows it.
- **Candidates:** exactly three (A, E, A+E), compared with CONTROL. No new candidate may be added inside this protocol.
- **Chart:** OANDA:XAUUSD, 5 minutes, standard candles. The strategy must not be connected to alerts, webhooks, a broker or an FTMO account.

## 1. Modes and pages

| Mode | Trades | Use |
|---|---|---|
| CONTROL (v1.1 FIXED) | v1.1 FIXED | Baseline. Shadow parity must read OK. |
| DIAGNOSTIC CONTROL | **identical to CONTROL** | Opens on the BUY vs SELL page. Use it for the SELL-side diagnostics. |
| A | first-wave A | Level memory / role reversal |
| E | first-wave E | Clustered zones |
| A+E | A and E together | Precedence: `22_…audit.md` §12 |

**Statistics page input** (display only):
- **SUMMARY:** first-wave table plus cost stress, shadow ledger, decomposition, shifted pairs.
- **BUY vs SELL:** ALL / BUY / SELL columns.
- **BUCKETS:** ALL / BUY / SELL, 11 descriptive dimensions.
- **CHANGED TRADES vs CONTROL.**

## 2. Step 1 — Parity on the already-seen month (must pass before anything else)

Use the same chart, the same month (2026-08-31 → 2026-09-29) and the same settings as the first wave.

| Check | Pass condition |
|---|---|
| Compile | No errors. Record every warning verbatim. |
| PHASE2 CONTROL vs `…v1_1_FIXED.pine` | Same trade count (104) and the same R ledger values (net/gross ΣR, PF, DD). |
| PHASE2 CONTROL internal | "Signals changed: introduced / removed" = **0 / 0**. The shadow ledger row reads **"parity with main ledger: OK"**. |
| DIAGNOSTIC CONTROL | Identical SUMMARY numbers to CONTROL. |
| PHASE2 A vs first-wave A | 107 trades, net ΣR −3.90, signals 11 / 8 / 96. |
| PHASE2 E vs first-wave E | 103 trades, net ΣR −4.74, signals 4 / 5 / 99. |
| Shadow ledger in A / E / A+E runs | Trades, net exp and ΣR on the "Shadow CONTROL ledger" row equal the CONTROL run's main ledger. The shadow engine always runs CONTROL on the same shared pivots. |
| Decomposition identity (A, E, A+E) | ΣR(exp) − ΣR(ctl) = introduced − removed + Δcommon, to rounding. |

**On any mismatch, stop and report it.** First rule out different loaded history, since the first bar changes early state.

From this step, record (not decide) the following for the seen month:
- the decomposition;
- the CHANGED TRADES page;
- BUY vs SELL;
- BUCKETS.

This month is **in-sample** and is never counted as validation or out-of-sample evidence.

## 3. Step 2 — History and segments (fixed before running)

1. **Longest reliable history.**
   - Scroll the chart fully left, or use "Go to" on the earliest date, until no more 5M bars load.
   - Record the first loaded bar (date/time UTC) and the plan name.
   - Discard the first **2 trading days** after it as engine warm-up: pivots, locked levels and the 288-bar references need history.
   - Call the warm-up end `T0`.
   - **Deep Backtesting** (Premium or higher): in the Strategy Tester, enable Deep Backtesting and set the widest date range the plan offers. Generate the report and record the earliest date it accepts. Use Deep Backtesting's `T0` if it is earlier than the chart's.
2. **Pre-seen history** `P = [T0, 2026-08-31 00:00 UTC)`.
   - The already-seen month is excluded from every decision segment.
   - Keep the chart's data from before each segment loaded; the engine state then matches a full run.
3. **Proportional chronological split of `P` by calendar time:**

   | Segment | Share of `P` | Role |
   |---|---|---|
   | DEV | first 60 % | Development: results may be looked at freely |
   | VAL | next 20 % | Validation: looked at once, after DEV is recorded |
   | OOS | last 20 % (just before 2026-08-31) | **Untouched out-of-sample**: run once, only after the DEV+VAL decision is written down |

   - Compute the boundary dates from `T0` and 2026-08-31 **only**, round them to the nearest Sunday 00:00 UTC, and write them down before any run.
   - Apply each segment with the inputs **Backtest start / Backtest end**. These gate signals only; the engine still runs on every loaded bar, so segment results equal the full-run trades whose signal falls inside the segment.
4. **Forward OOS (recommended final confirmation).** New data after 2026-09-29, for at least 3 months, with the frozen file and settings.
5. **Minimum data.**
   - DEV+VAL needs ≥ 300 CONTROL trades. At ≈ 100 trades per month that is about 3 months of `P`.
   - OOS needs ≥ 100 trades.
   - If `P` is shorter, use Deep Backtesting. If it is still too short, the outcome is **HOLD (insufficient data)** and forward data is collected. **Do not shrink the thresholds.**

## 4. Step 3 — Runs and what to capture

**Run matrix.** For each segment in order DEV → VAL → (after the written decision) OOS, run the modes CONTROL, A, E and A+E (spread 0.50). DIAGNOSTIC CONTROL is needed once per segment; it is the same trades as CONTROL.

| Capture per run | How |
|---|---|
| Table, all four pages | Screenshot each page (switch the "Statistics page" input). The table covers the chart's loaded bars only. |
| List of Trades | Export (CSV if available) with the entry **Signal/comment** column. The comment carries the diagnostic record: `BUY RTC\|PIV\|CMN\|stop …\|tgt …\|T2s\|q…\|h…\|m…\|v…\|s…\|a…\|k…[\|c…w…][\|ma…]`. |
| Strategy Tester Overview / Performance Summary | Screenshot (gross $, secondary) |
| Settings | Properties tab and inputs; plan; Deep Backtesting yes/no; first bar date |
| Warnings / errors | Verbatim |

**Deep Backtesting note.** The on-chart table and the 1M ambiguity ordering apply only to the chart's loaded bars. For a date range beyond them, recompute R offline from the exported trade list:
- gross R = side × (exit − entry) / |entry − stop|, with the stop taken from the comment;
- net R = gross − (0.50 + slippage × n_non-limit) / |entry − stop|, where n_non-limit = 1 for a target exit and 2 otherwise.

These use TradingView's fills (broker emulator), which differ from the ledger on same-bar stop/target bars. Therefore:
- report both on the overlap period where both exist;
- flag trades whose exit bar touched both stop and target;
- never mix ledger R and offline R inside one comparison.

## 5. Step 4 — Metrics (net R ledger primary; win rate descriptive only)

For every mode and segment, record these metrics:
- trades;
- net and gross expectancy;
- net PF and gross PF;
- total R;
- max DD R;
- std dev and approx. t;
- halves;
- expectancy without best 5;
- ambiguous count and upper bound;
- BUY/SELL expectancy and counts;
- net exp at spread 0.75 and at 1.00 + slip 0.10;
- breakeven spread.

For A, E and A+E, also record from the shadow comparison:
- introduced, removed and common trades (n, ΣR);
- ΔR common;
- shifted pairs.

**Paired improvement statistic** (per segment and for DEV+VAL combined):
- ΔR = ΣR(exp) − ΣR(ctl);
- SEΔ ≈ SD_ctl × √(n_introduced + n_removed + n_common_changed), where SD_ctl is the CONTROL "Std dev R";
- zΔ = ΔR / SEΔ.

This is approximate: trades overlap in time and the calculation is not a formal test.

## 6. Decision rules (conservative; written before results)

**Evaluation.** Candidates are evaluated on **DEV+VAL combined**, and each rule must also hold in **each** of DEV and VAL where stated. **Three** candidates are compared, so the paired-improvement threshold is raised from z 2.0 to **z 2.4** (≈ 0.025 / 3 one-sided).

### PROGRESS: a candidate may progress to the OOS run only if ALL of the following hold

| # | Rule | Threshold |
|---|---|---|
| 1 | Trade count | ≥ 300 (DEV+VAL) for the candidate and for CONTROL |
| 2 | Net expectancy (absolute) | ≥ **+0.05 R** in DEV+VAL, and ≥ 0 in DEV **and** in VAL |
| 3 | Net PF | ≥ **1.10** in DEV+VAL |
| 4 | Improvement vs CONTROL | ΔR > 0 in DEV **and** in VAL, and **zΔ ≥ 2.4** in DEV+VAL |
| 5 | Gross edge vs cost | gross expectancy ≥ 2 × average cost per trade |
| 6 | Cost stress | net exp ≥ 0 at spread 0.75; ≥ −0.02 R at spread 1.00 + slip 0.10; breakeven spread ≥ 0.80 |
| 7 | Drawdown | max DD R ≤ 1.1 × CONTROL's max DD R on the same segment, and total net R ≥ 2 × max DD R |
| 8 | Halves | chronological halves of DEV+VAL both ≥ 0 net, and ΔR vs CONTROL ≥ 0 in both halves |
| 9 | Best-5 | expectancy without the best 5 trades ≥ 0, and ΔR stays > 0 after removing the 5 largest positive per-trade differences (introduced trades or Δcommon) |
| 10 | BUY/SELL stability | Each side net exp ≥ −0.05 R. ΔR vs CONTROL ≥ 0 on both sides, or the worsening side worsens by less than 1 SE of that side's mean. No side has fewer than 30 % of the trades. |
| 11 | Ambiguity | the sign of net expectancy does not depend on ambiguous scoring: pessimistic default ≥ 0 |
| 12 | Fill-model sensitivity | same sign of net expectancy with Bar Magnifier ON (if available) |

**Combination rule (A+E).**
- A+E progresses only if it passes all rules **and** its net expectancy exceeds the better of A and E by ≥ 0.02 R. Otherwise the simpler passing component is preferred.
- If neither A nor E passes alone and only A+E passes, treat it as a found interaction: it needs the **forward OOS** as well as the historical OOS.

### OOS confirmation (run once, only after the written DEV+VAL decision)

A progressing candidate is **confirmed** only if on OOS:
- ≥ 100 trades;
- net expectancy ≥ 0;
- net PF ≥ 1.0;
- ΔR vs CONTROL ≥ 0;
- neither side < −0.10 R;
- cost stress at spread 0.75 ≥ 0.

**Failure means REJECT.** There is no re-run with other constants, no segment re-cut and no removal of periods.

### REJECT (stop testing the idea) if ANY

- ΔR vs CONTROL < 0 in DEV+VAL.
- Gross expectancy ≤ 0 in DEV+VAL.
- The improvement disappears after removing its 5 largest positive per-trade differences.
- The improvement is confined to one side while the other side worsens by more than 1 SE.
- It fails OOS.

### HOLD (no decision, no code change)

Everything else, including insufficient trade counts. Collect more (Deep Backtesting or forward) data under the same frozen rules.

### CONTROL itself

If CONTROL's gross expectancy over DEV+VAL is ≤ 0:
- record that the base v1.1 FIXED logic has **no gross edge** on the long sample;
- note that a candidate which only reduces losses cannot turn it into a tradeable system. A candidate must meet rule 2 (absolute), not only rule 4 (relative).

## 7. SELL-side diagnostic procedure (descriptive only)

1. **DIAGNOSTIC CONTROL, BUY vs SELL page, per segment.** Compare BUY and SELL expectancy with its SE (std dev / √n per side). A difference is "notable" only if it exceeds 2 SE **and** has the same sign in DEV and VAL.
2. **BUCKETS page.** For the 1H alignment, 15M alignment, volatility and session rows, record n, expectancy and ΣR per side.
   - **These are hypotheses, not filters.** There are ≈ 80 cells, so about 4 are expected to look "significant" at 5 % by chance.
   - A bucket pattern may only become a future experiment if it has the same sign in DEV and VAL with ≥ 30 trades per cell. That experiment must be pre-registered, as one new test counted against the multiple-testing budget, and judged by §6 on a later segment.
3. **Price-feed check.** Determine whether OANDA:XAUUSD on TradingView plots bid or mid prices, and record the source.
   - If it is bid, SELL stops and targets are optimistic in both the ledger and the tester.
   - Note it; do not "correct" the engine.
4. **Not allowed:** disabling SELL, side-specific parameters, adding trend filters.

## 8. What not to do during this protocol

- No changes to engine inputs, A/E constants, pivot lengths, bucket boundaries or segment dates after the first run.
- No new features (RSI, MACD, EMA filters, VWAP, order blocks, FVG, liquidity sweeps, confidence percentages), no calendar levels (D) and no freshness gate (C).
- No final v2 indicator.
- No narrowing of date ranges, no removal of "abnormal" periods, and no re-running OOS.
- Record **every** run, including failed or odd ones: the multiple-testing count continues.

## 9. Static review of the PHASE 2 file (done in this session; not a compilation)

| Check | Result |
|---|---|
| Pine v6 | `//@version=6`. The first-wave engine was re-used with only the C/D code removed. |
| CONTROL parity | The engine block diff vs v2 EXPERIMENTS removes only C's freshness gate; with C inactive it equals the v1.1 FIXED branches. The trade layer's order/exit logic is unchanged; only the entry comment text differs. The shadow ledger must reproduce the main ledger (self-check row). |
| A parity | A hooks are identical to the first wave: mode test `mode == M_A` → `f_isA(mode)`. Diagnostic assignments only. |
| E parity | E hook identical (`f_isE(mode)`). The C gate that was removed was always false in E. |
| A+E | Both predicates true; memory adoption locks with `M_CTRL`, so it is never clustered (as in the first wave). |
| Non-repaint | Engine and ledger are unchanged (completed bars, `close[1]`, confirmed pivots, next-open fills). New 1H/15M context uses the FIXED indicator's `f_htfStructure` → `[x[1]]` + `lookahead_on`. The session uses the signal bar's own time; volatility uses the ATR SMA up to the signal bar. |
| Shared state | Pivot arrays are written only in the shared step. Each engine has its own `Eng` and memory list. The new diagnostic `Eng` fields (anchor, cluster width, memory break bar/role) are written by the lock/adopt/breakout helpers and are read **only** by the diagnostic record. Records are built after both engines and the plan evaluation have run, and are written only to diagnostic containers. The shadow trade `Trd` is separate from the main trade state. |
| Static checks | Identifiers and fields resolve; user-function arity consistent; indentation/continuation rules; no tabs; protected files unchanged. |
| Not verified | Compilation, runtime limits (script size, loop time on long histories), and actual TradingView output. |

**STATIC REVIEW PASSED — REQUIRES TRADINGVIEW COMPILATION.**
