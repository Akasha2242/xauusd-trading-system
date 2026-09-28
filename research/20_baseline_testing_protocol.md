# 20 — Baseline Testing Protocol (v1.1 FIXED control)

Purpose: measure the **control** performance of the unchanged v1.1 FIXED logic before any feature experiment. **Do not change any engine input.** Do not optimise. Do not choose dates for their results.

## 1. Setup

1. Chart: **OANDA:XAUUSD**, timeframe **5 minutes**, regular chart type (**not** Heikin Ashi / Renko — strategies on non-standard charts produce unrealistic fills).
2. Paste `XAUUSD_5M_Research_Strategy_v1_1_FIXED.pine` into the Pine Editor → *Save* → *Add to chart*. Record any compiler warnings.
3. Also add `XAUUSD_5M_Structure_Zones_v1_1_FIXED.pine.txt` (the indicator) for the parity check (§3).
4. Strategy **Inputs**: leave every **ENGINE** input at its default. In **BACKTEST**:
   - Backtest start / end: **leave defaults** (all available history).
   - Estimated spread: **0.50** (run 1). Slippage: **0.00**.
   - Research account 10,000; risk 0.5 %.
   - "Ledger: use 1M data to order same-bar stop/target": **ON**.
   - "Show research statistics table": ON.
5. Strategy **Properties**: initial capital 10,000; order size is set by the script; commission 0; slippage 0; "Recalculate: on every tick" **OFF**; "Fill orders: on bar close" **OFF**.
6. **Bar Magnifier** (Premium plan or higher): Properties → Fill orders → "Using bar magnifier". Run **both** with it OFF (run A) and ON (run B) if available. It only changes TradingView's own fills on bars where stop and target are both reached; the R ledger's rules are the same in both runs (compare the two tester results against the ledger).
7. **Deep Backtesting** (Premium+): if available, run once with Deep Backtesting over the maximum range, in addition to the normal chart-history run. Note that the table (ledger) is computed from the chart's loaded bars, while Deep Backtesting's report comes from TradingView's backtest engine; capture both.

## 2. Runs to perform (no parameter changes)

| Run | Spread | Slippage | Bar Magnifier | Purpose |
|---|---|---|---|---|
| A | 0.50 | 0.00 | OFF | Primary baseline |
| B | 0.50 | 0.00 | ON (if available) | Fill-model sensitivity |
| C | 0.75 | 0.00 | same as A | Cost stress ×1.5 |
| D | 1.00 | 0.10 | same as A | Cost stress ×2 + slippage |

Runs C and D change **cost inputs only** (ledger), not the engine.

## 3. Parity check (before trusting any number)

On 3–5 recent setups (use the chart's markers):

- With both scripts on the chart, open the Data Window on the RTC bar. `State code`, `Trade Plan Valid`, `TP1`, `TP2` and the stop reference (`Invalidation` in the indicator, `Stop ref (setInv)` in the strategy) must be identical.
- The strategy's entry marker must be on the **next** bar, at its **open**.
- RTC bars with an orange ✕ at the top (strategy) must show "NO VALID TRADE PLAN" in the indicator dashboard.

Report any mismatch before analysing results.

## 4. What to capture and return

1. **Strategy Tester → Overview**: screenshot (net profit, closed trades, percent profitable, profit factor, max drawdown, average trade, average bars in trades).
2. **Performance Summary**: screenshot or copy (all rows, long/short split).
3. **List of Trades**: export as CSV if available (⋯ → Export), otherwise screenshots of first and last pages. Include entry/exit time, price, comment (`BUY RTC`, `SELL RTC`, `STOP`, `TARGET`, `THESIS FAIL (next open)`).
4. **Properties** tab: screenshot showing the settings used.
5. **The on-chart research statistics table** (top right) for each run: screenshot, fully visible (zoom out if needed). This is the **primary** result.
6. **History available**: the date/time of the **first** 5M bar loaded (scroll to the left end or use Go-to), the plan name, and whether Deep Backtesting was used. Report the resulting number of trading days.
7. Parity check notes (§3) and any compiler warnings.

## 5. How to read the results (not by win rate)

Primary metrics, all from the **net (cost-adjusted) R ledger**: expectancy R, profit factor, max drawdown R, trade count, approx. t-stat, first-half vs second-half expectancy, expectancy without the best 5 trades, ambiguous-trade count and the upper-bound expectancy, BUY vs SELL, and the funnel (RTC → plan conversion, false-BO / pre-retest failure rate, not-chased and expired counts).

### Clearly negative baseline
Any of:
- ≥ 100 trades and net expectancy ≤ −0.10 R, or
- net profit factor < 0.9 with ≥ 100 trades, or
- **gross** expectancy ≤ 0 (the logic has no edge even before costs), or
- net expectancy < 0 in both halves of the sample.

Interpretation: v1.1 FIXED as a standalone rule set does not earn its costs on this data. Feature experiments must then be judged against this negative control; it is still a valid control.

### Inconclusive baseline
Any of:
- fewer than ~100 trades (too few to separate from noise);
- |net expectancy| < 0.10 R with |t| < 2;
- sign changes between run A and runs C/D (cost-sensitive), or between A and B (fill-model-sensitive);
- positive with ambiguous trades as targets (upper bound) but negative with the default pessimistic scoring (the outcome depends on unknowable intrabar order);
- first half and second half of trades disagree in sign;
- result depends on the best 5 trades (expectancy without them ≤ 0);
- BUY and SELL strongly contradictory with small samples on one side.

Interpretation: no conclusion about edge; more data or longer history needed before feature work can be judged. Feature experiments may still proceed, but only with the same protocol and with very cautious interpretation.

### Potentially interesting baseline
All of:
- ≥ 100 trades (preferably ≥ 200);
- net expectancy ≥ +0.10 R **and** net profit factor ≥ 1.2 in run A;
- still ≥ 0 in run D (cost ×2 + slippage);
- still ≥ 0 with pessimistic ambiguity scoring (default);
- both halves of the trade sequence positive;
- expectancy without the best 5 trades still > 0;
- approx. t-stat ≥ 2 (a rough guide only — overlapping samples and one run of many possible are not a formal test);
- max drawdown R reasonable relative to total R (e.g. total R ≥ 2 × max DD R).

Interpretation: worth freezing as the control and moving to the experiment plan (`10_experiment_plan.md`). It is **not** evidence of a tradeable edge: it is one in-sample run on one feed, and the validation design (development / validation / untouched out-of-sample split) must still be applied.

Win rate is reported only as description. A high win rate with a low payoff can be negative; a low win rate with a large payoff can be positive.

## 6. Guard rails

- Do not rerun with different engine inputs "to see what happens" — that is optimisation and must wait for the experiment plan.
- Do not narrow the date range after seeing results.
- Record every run (including failed or odd ones) in the notes you return; the multiple-testing count starts now.
- The strategy must not be connected to alerts, webhooks or any broker/FTMO account.
