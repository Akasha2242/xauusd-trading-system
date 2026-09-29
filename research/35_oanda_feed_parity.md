# 35 — OANDA Data, Integrity and Feed Correspondence

**Status (session 2, 2026-09-29):** Part A (§1–§3) was written and committed **before** any parity or research result existed. Part B (§4 onward) reports what was measured afterwards.

---

## PART A — Pre-registration (before any parity result)

### 1. Evidence available about the TradingView chart feed

| # | Evidence | What it can decide |
|---|---|---|
| E1 | TradingView **aggregate** B0 results on OANDA:XAUUSD 5M, spread 0.50, slippage 0.00:<br>• **main** (window 2026-08-31 00:00 → 09-29 23:59 UTC): 109 trades, net −4.68 R, gross +0.24 R, net PF ≈ 0.87;<br>• **alt** (same chart and session, start 2026-08-31 23:30): 103 trades, net −5.87 R, gross −1.16 R, net PF ≈ 0.84. | Two aggregate observations of the same engine on the same data. The alt run is invalid as the parity **target** but is a valid second observation. |
| E2 | TradingView Help Center, generic: *"the chart data is built at the middle price of the market's Buy and Sell"* ([article 43000647247](https://www.tradingview.com/support/solutions/43000647247-why-is-the-price-of-the-order-execution-different-from-the-close-price-on-the-chart/)). A broker-specific article says the same for FOREX.com ([article 43000612409](https://www.tradingview.com/support/solutions/43000612409-why-was-my-order-executed-not-executed-although-the-price-on-the-chart-reached-or-didn-t-reach-the-order-level/)). | A **documentary prior** for MID. It is not OANDA-specific and not verified against bars. |
| E3 | Machine-readable TradingView OHLC or a TradingView trade list (List of Trades export, TRADE TRACE page values) | **None exists in the repository.** The prices in research/25 are UI mock-ups, not recorded chart values. |

**Consequence (fixed now).** Exact trade-by-trade parity **cannot** be verified in this session. Any parity claim is limited to the aggregate level. The feed component cannot be *proven*; it can only be shown to be consistent or inconsistent with E1 and E2.

**Not done, deliberately.** TradingView's chart data could be pulled via its unofficial websocket. That is outside what the user authorised (read-only OANDA data) and may breach TradingView's terms, so it is **not used**. A user-exported TradingView chart CSV or List of Trades would allow exact parity with `xlab trace-diff`.

### 2. Procedure (fixed before running)

1. **Warm-up = state convergence, not tuning.**
   - For each feed (bid / mid / ask) and each pivot tie rule, the engine is started at `window start − W` for W ∈ {0 (cold), 1, 2, 3, 5, 7, 10, 14, 21, 30, 45, 60, 90, 120, 180, 365} days and at the dataset start (2020-01-01).
   - The counting window never changes.
   - **Converged at W\*:** the B0 window trace (every column) for every start at or before `window start − W*` is identical to the dataset-start trace.
   - **Locked methodology:** the engine always starts at the dataset start (2020-01-01), provided W\* is far shorter than the pre-window history. The same rule then applies to DEV / VAL / OOS (engine warm from the dataset start, research/34 §4 #5).
2. **Data end.**
   - The TradingView runs were made between 12:47 and 13:10 UTC on 2026-09-29.
   - The data end is swept over 12:30 → 13:10 UTC in 5-minute steps; only bars that **closed** by the data end are processed.
   - All data ends are reported. No single data end is selected to make parity pass: a combination counts only if it holds at a common data end for **both** observations.
3. **Pivot tie rule** (`ta.pivothigh/low` on equal values; undocumented).
   - All four strict / non-strict combinations are run.
   - The default is left-strict / right-non-strict (research/34). The default is kept unless the traces differ **and** exactly one tie rule is consistent with E1.
4. **Consistency of a (feed, tie rule, data end) combination.** Both observations (main and alt) must be within the registered DEEP LAB tolerance: ±1 trade and ±0.30 R net.
5. **Feed decision** (in this order):
   - a. If exactly one feed has a consistent combination → **select it**.
   - b. If several feeds are consistent → select **MID** (E2) if it is among them. Otherwise select the one with the smallest D = Σ over both observations of (|Δtrades| + |Δnet R| / 0.30 + |Δgross R| / 0.30), at its best common data end.
   - c. If **no** feed is consistent → debug the implementation (research/33 checklist; no engine input, constant, cost or rule may change). If still none → select **MID** (E2, the documentary prior) and classify parity as **FEED-LIMITED / NOT ESTABLISHED**, with the gaps quantified per feed.
   - In every case, all three feeds' results are reported side by side, and bid-vs-mid-vs-ask trace diffs quantify how much of the reference-month result depends on the feed.
6. **Parity levels** (the achieved level is stated in research/36):

   | Level | Meaning |
   |---|---|
   | EXACT PARITY | Trade-by-trade identical to a TradingView trace. **Not checkable here** (E3). |
   | AGGREGATE PARITY (exact) | Both observations match trades, net R and gross R at the reported rounding. |
   | AGGREGATE PARITY (tolerance) | Both observations are within ±1 trade and ±0.30 R net. |
   | BEHAVIOURAL PARITY | The code-level behaviour is verified (unit and regression tests, static line-by-line port), but the aggregates miss tolerance for reasons attributable to the data feed. |
   | FEED-LIMITED PARITY | The conclusion depends on a feed choice that cannot be proven with the evidence available. |

7. **Frozen after the gate.**
   - The selected feed and tie rule are written to `external_lab/results/pine_semantics.json` and `results/parity/parity_reference.json`.
   - They are used unchanged for DEV / VAL / OOS (research/34 §4 #14).
   - The reference month becomes the regression test `tests/test_parity_regression.py`.

### 3. What may NOT be varied to reach parity

No engine input, lab constant, cost, rule, bucket boundary, window or ledger convention may be varied. Only the three registered unknowns may be varied: feed component, tie rule and data end. The warm-up is a convergence check, not a free parameter.
