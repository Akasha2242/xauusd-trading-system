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

---

## PART B — Measurements (after Part A was committed in `7d25c13`)

### 4. Dataset (OANDA v20 REST, practice host, read-only candle endpoint)

| Item | Value |
|---|---|
| Instrument | `XAU_USD`, `price=BAM` (bid, ask and mid in one request), UTC RFC3339 timestamps, complete candles only |
| Registered start | 2020-01-01 00:00 UTC (kept; no availability problem) |
| First candle (M5 and M1) | **2020-01-01 23:00 UTC** (18:00 New York, the New Year's Day session open) |
| Last candle | M5 2026-09-29 14:45 UTC, M1 14:54 UTC (downloaded 14:50–14:56 UTC on 2026-09-29) |
| M5 | 478 282 candles, 81 monthly files, combined SHA-256 `dc39cbde…2017` |
| M1 | 2 380 007 candles, 81 monthly files, combined SHA-256 `47fdd881…6366` |
| Cache | `external_lab/data_cache/` (parquet, gitignored as vendor data). Per-file SHA-256 in `external_lab/data_manifest.json` (committed); combined hashes in `results/dataset_fingerprint.json`. The September 2026 files are marked non-final (month not over). |

**Downloader defect found and fixed before any use of the data.**
- With `includeFirst=false`, OANDA returns `count − 1` candles (probe: 5000 vs 4999).
- The session-1 downloader treated that short page as "end of data", so every M1 month stopped after 9 999 candles.
- The fix stops only at the requested end or at the live (incomplete) candle.
- Regression test: `test_oanda_pagination_short_pages_continue`, which fails on the old code.
- Everything was re-downloaded with `--force`.

### 5. Integrity (`results/data_integrity.json`) — nothing was repaired, interpolated or removed

| Check | M5 | M1 |
|---|---|---|
| Duplicates / non-monotonic / off-grid timestamps | 0 / 0 / 0 | 0 / 0 / 0 |
| Incomplete candles | 0 | 0 |
| OHLC violations (bid / mid / ask) | 0 / 0 / 0 | 0 / 0 / 0 |
| bid > ask, or mid outside [bid, ask] (close) | 0 | 0 |
| NaN prices | 0 | 0 |
| Coverage of the expected schedule (Sun 18:00 → Fri 17:00 NY, daily 17:00–18:00 NY break) | 98.53 % (7 130 of 485 410 slots absent) | 98.06 % |
| Gaps ≥ 1 h | 75: Christmas, New Year, Good Friday (23–26 h), US-holiday early closes (≈ 4 h) | 75 (same) |
| Short gaps | 27 single slots, 11 of 2–5 slots, 4 of 6–11 (quiet periods without ticks) | 4 641 single minutes, 1 853 of 2–5 |
| Candles inside the scheduled break | 2 (2020-12-07 17:00 and 17:40 NY, volume 1–2); kept as delivered | 2 |
| M5 high/low = max/min of its M1 candles | **100.00 %** (bid, mid, ask) | — |
| M5 candles without any M1 candle | 0 | — |
| M5 candles with fewer than 5 M1 candles | 6 819 (1.4 %), because minutes without ticks have no candle | — |

**Reference month (2026-08-31 → 09-29 13:10 UTC).**
- Only the regular daily break (21:00–22:00 UTC) and the weekends are absent.
- The one exception is the Labor Day early close: 2026-09-07 from 18:30 UTC to the 22:00 UTC reopen.

**Spreads (descriptive, cost realism; the registered 0.50 is not changed).**

| Year | Median ask − bid (M5 close) | P90 |
|---|---|---|
| 2020 | 0.54 | 2.11 |
| 2021 | 0.31 | 0.48 |
| 2022 | 0.25 | 0.32 |
| 2023 | 0.27 | 0.35 |
| 2024 | 0.39 | 0.46 |
| 2025 | 0.63 | 0.90 |
| 2026 | 0.70 | 1.08 |

- Reference month: median 0.54, P90 0.72, P99 0.90.
- The registered 0.50 is **below** OANDA's own median spread in 2025–2026. The 0.75 and 1.00 + 0.10 stress rows are therefore the realistic ones for recent data.

### 6. Feed correspondence — outcome of the Part A procedure (full detail: research/36)

| Feed | B0 main (TV 109 / −4.68 / +0.24 / PF 0.87) | B0 alt (TV 103 / −5.87 / −1.16 / PF 0.84) | Consistent (Part A §2.4) |
|---|---|---|---|
| bid | 108 / +0.11 / +4.85 / 1.00 (other tie rules: up to 112 / −5.02) | 103 / +0.15 / +4.72 / 1.00 | **no** (Δ net +4.79 R) |
| **mid** | **109 / −4.680 / +0.237 / 0.8745** | **103 / −5.878 / −1.164 / 0.8388** | **yes**, all four tie rules |
| ask | 106 / −6.32 / −1.42 / 0.83 (LsRs 105 / −7.52; left-non-strict rules: 0 trades, see research/36 §6) | 101 / −6.57 / −1.81 / 0.82 | **no** (Δ 3 trades, −1.64 R) |

- **Decision branch (a):** exactly one feed is consistent, so **MID** is selected.
- This agrees with the documentary prior E2. The two pieces of evidence are independent: E2 is documentation, the gate is data.
- **Tie rule:** all four rules give the identical MID trace on the parity month, so the default (left strict / right non-strict) is kept (Part A §2.3).
- The tie rule is therefore **not identified** by the reference (research/36 §5).
- Frozen in `external_lab/results/pine_semantics.json` and `results/parity/parity_reference.json`.
