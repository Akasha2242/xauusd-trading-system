# 36 — External Parity Results (Python lab vs TradingView)

**Status (session 2, 2026-09-29).** The parity gate ran under the procedure pre-registered in research/35 Part A (commit `7d25c13`). No engine input, constant, cost, rule or window was changed at any point.

**Parity level achieved:**
- **AGGREGATE PARITY (exact)** on the primary reference: 109 trades, −4.68 R net, +0.24 R gross, PF 0.87, net expectancy −0.043, gross expectancy +0.002.
- Corroborated by **five further independent TradingView aggregate observations**. Across all six observations, **43 of 48** reported values are reproduced exactly at the reported rounding; the other 5 lie 0.001–0.003 R outside their rounding band.
- All 48 values are reconciled at once if **one common trade** is 0.003–0.005 R better on TradingView. That is a single-tick-scale feed difference, stated here as a hypothesis (§7).

**Not achieved (not checkable):** EXACT (trade-by-trade) parity. No TradingView trade list or chart OHLC exists in the repository (research/35 E3).

**Selected and frozen:**
- **feed = OANDA MID**;
- pivot tie rule = left strict / right non-strict (default; not identified by the data);
- engine start = dataset start (2020-01-01).

## 1. Primary gate (B0, window 2026-08-31 00:00 → 09-29 23:59 UTC, spread 0.50, slip 0.00)

| | Trades | Net ΣR | Gross ΣR | Net exp | Gross exp | Net PF |
|---|---|---|---|---|---|---|
| TradingView (verified) | 109 | −4.68 | +0.24 | ≈ −0.043 | ≈ +0.002 | ≈ 0.87 |
| **External, MID** | **109** | **−4.6800** | **+0.2369** | **−0.0429** | **+0.0022** | **0.8745** |
| External, bid | 108 | +0.1141 | +4.8480 | +0.0011 | +0.0449 | 1.0032 |
| External, ask | 106 | −6.3202 | −1.4233 | −0.0596 | −0.0134 | 0.8319 |

Second observation (same chart and session, start 2026-08-31 23:30; invalid as the target, valid as data):

| | Trades | Net ΣR | Gross ΣR | Net exp | Net PF |
|---|---|---|---|---|---|
| TradingView (PHASE2 A+E table) | 103 | −5.87 | −1.16 | −0.057 | 0.84 |
| **External, MID** | **103** | **−5.8781** | **−1.1638** | **−0.0571** | **0.8388** |

On the second observation, trades, gross, expectancy and PF match. Net is −5.878, which rounds to −5.88, not −5.87: a **0.003 R** residual beyond the rounding band.

**Only the difference between the two runs:** it isolates the six earliest trades.

| | TradingView | External, MID |
|---|---|---|
| Δ trades | 6 | 6 |
| Δ net | +1.19 R (±0.01) | +1.198 R |
| Δ gross | +1.40 R (±0.01) | +1.401 R |

**Every trade was booked.**
- skip-busy = 0; no trade was open at the data end; one AMBIG exit, scored as a stop.
- 74 THESIS exits (−31.88 R), 30 TARGET exits (+32.60 R), 4 STOP exits (−4.36 R), 1 AMBIG (−1.05 R).

## 2. Warm-up (state convergence; not tuning)

Engine started at `window start − W days`; the counting window was unchanged. `results/parity/warmup_convergence.json`:

| Feed / tie rule | Trace identical to the 2020-start trace for |
|---|---|
| bid, mid, ask with the default tie rule (and every tie rule for bid / mid) | **every W ≥ 3 days**. W = 0–2 all start at the Sunday 2026-08-30 22:00 week open. Their aggregates are identical, but at least one trace column differs (level or stop of an early trade). |
| ask, left-non-strict tie rules | **no finite W up to 365 days**: see §6 |

- **Locked methodology:** the engine always starts at the dataset start (2020-01-01 23:00 UTC).
- For MID it converges from any start at least one full trading day before the window. The research runs use the same rule: every segment gates signals only, with the engine warm from 2020 (research/34 §4 #5).
- Regression check: a 90-day warm-up with eB alone gives the same trace hash as the 2020 start with all three engines and HTF context (`569378b118acdd94`).

## 3. Chart data end

- The TradingView runs were made between 12:47 and 13:10 UTC on 2026-09-29. The sweep covered 12:30–13:10 in 5-minute steps and, descriptively, 08:00–14:40.
- **No MID trade opens or closes between 08:00 and 14:40 UTC on Sep 29.** Every data end gives the same result, so the data end is not a free parameter here.

## 4. What the match exercises (research/33 debug checklist)

Every item below had to be right for 109 / −4.68 / +0.24 / 0.87 and the second observation:
- UTC timestamps, New York DST clock and the 17:00 NY session;
- confirmed-bar semantics and pivot confirmation timing (3/3 and 2/2);
- level locking, memory adoption and retirement (A), chain clustering (E), and fresh-cross breakout gating;
- move-away before retest, the retest / RTC timing, TP-before-retest "not chased", setup expiry before RTC;
- the F-06 plan: fresh minor-pivot stop and fresh major-pivot targets with projection;
- next-open entry, gap-through-stop exclusion, stop / target / 1M ordering (1 AMBIG), THESIS exits at the next open;
- cost booking (0.50 / 1R, net vs gross), window gating on the signal-bar open, and end-of-data handling.

No mismatch had to be debugged. The first run on MID matched.

## 5. Pivot tie rule

- On MID, all four rules (left strict / non-strict × right strict / non-strict) give the **identical** parity-month trace. The reference therefore cannot identify TradingView's `ta.pivothigh/low` behaviour on equal values, and the default is kept (research/35 §2.3).
- On bid the rule matters: left-strict + right-strict gives 112 / −5.02 instead of 108 / +0.11.
- On long history the tie rule can therefore matter. This is a **remaining semantic uncertainty**. It is reported, not tuned.

## 6. Real-data engine finding: the no-plan RTC lock (faithful Pine behaviour, not a port error)

**Mechanism.**
- A setup whose retest is confirmed (RTC) **without a valid plan** (e.g. no fresh TP1 and no projection) can end only through invalidation or its final target.
- Expiry applies only before RTC: `age >= iExpiry and (iCompat or not setRtc)`. This line is identical in DEEP LAB (l. 1037), PHASE2 (l. 978) and v2.2 (l. 873).
- With no final target, only invalidation remains. While price trends away from the level, **no new setup can form**.

**Examples.**
- ask + left-non-strict pivots, engine from 2020: an RTC on 2024-02-15 (BUY, level ≈ 1 996, TP1 = na) was never invalidated, because gold never closed back below it. Engine eB stayed locked for **2.6 years**, giving 0 trades in the parity month; a 365-day warm-up gives 106.
- **MID (the research configuration)** never locks permanently, but has lock-up episodes:

| Episode (eB, MID) | Length |
|---|---|
| 2020-01-02 11:40 → 2020-03-13 16:30 | 13 994 bars (≈ 10 weeks) |
| 2023-09-26 → 2023-10-13 | 3 736 bars |
| 2022-09-14 → 2022-10-03 | 3 606 bars |
| 2023-11-06 → 2023-11-16 | 2 132 bars |
| 2021-10-15 → 2021-10-22 | 1 358 bars |

**Consequences.**
- These episodes are part of the frozen engine, and TradingView would show them too. **Per protocol they are not corrected.** research/37–39 report the share of each segment spent locked.
- Warm-up can also be path-dependent. "Converged" is a verified property of the MID configuration, not a general guarantee.
- A fix is a **hypothesis for a future pre-registered test** (research/41). It is not a change in this experiment.

## 7. Corroboration: first-wave all-history runs (secondary, descriptive)

The first-wave CONTROL / A / E runs (research/22) and the PHASE2 A+E 106 / −3.02 R run used the default window 1970 → 2099. The engine therefore started cold at the chart's unrecorded first loaded bar S, with an unknown data end E. `xlab/firstwave.py` searched S (Aug 17 → Sep 8, 30-min grid) × E (Sep 25 → Sep 29, hourly) on MID.

**Result.**
- Every S from **Fri 2026-08-28 17:30 to the Sun 2026-08-30 22:00 week open** (the same bars, since the weekend has none), with E on **Mon 2026-09-28 from 13:00**, reproduces A, E and A+E exactly and CONTROL's trades and gross.
- No S before 2026-08-28 17:30 works.
- At S = Aug 30 22:00, E = Sep 28 13:00, **33 of 37** research/22 values are exact at their reported rounding. These cover trades, net / gross expectancy, net / gross ΣR, PF, max DD, BUY / SELL expectancy, halves, expectancy without best 5, and introduced / removed / common vs CONTROL (A 11 / 8 / 96, E 4 / 5 / 99).

| Not exact | Reported | External MID |
|---|---|---|
| CONTROL net ΣR | −5.61 | −5.6157 |
| CONTROL max DD | 12.59 | 12.5964 |
| A max DD | 10.91 | 10.9161 |
| E max DD | 12.69 | 12.6966 |

**Joint residual test** (`xlab.firstwave.residual()`, `results/parity/residual_delta.json`):
- Add one δ to every net and gross total, and subtract it from every DD. This covers the 14 value observations: 10 first-wave and 4 of the primary gate.
- **δ ∈ [+0.0031, +0.0047] R is non-empty.**
- So a single trade that is common to all six runs, lies after 2026-08-31 23:30 and is inside every max-DD stretch reconciles **all** reported numbers if TradingView books it 0.003–0.005 R better. 49 trades qualify.
- At their 1R, that means a 2–12 cent difference in one fill or exit price: one tick-level difference between TradingView's OANDA:XAUUSD bars and OANDA's API MID candles.
- It **cannot be identified** without a TradingView trade list. It is stated as the residual, not assumed.

## 8. Feed sensitivity (why the feed matters and how much)

On the reference month B0 is +0.11 R on bid, −4.68 R on mid and −6.32 R on ask.

Trace diffs (`results/parity/feed_diff_main_*.txt`):

| vs MID | Missing | Extra | Common trades with a different R |
|---|---|---|---|
| bid | 21 | 20 | 38 |
| ask | 14 | 11 | 40 |

- Price columns differ on every common trade by construction (the half-spread offset).
- A **half-spread shift (≈ 0.27) moves one month's B0 result by ≈ 5 R.** Single-month results of this engine are extremely feed- and tick-sensitive.
- Long-history conclusions are drawn from thousands of trades on the frozen MID feed and are never compared across feeds.

## 9. Other ledgers on the parity month (in-sample, the seen month; never evidence)

No TradingView reference exists for these. Same run: MID, engine from 2020.

| | Trades | Net ΣR | Gross ΣR | Net PF |
|---|---|---|---|---|
| B0 | 109 | −4.68 | +0.24 | 0.87 |
| T1 touch | 120 | −6.02 | −0.40 | 0.85 |
| T2 rej + cont | 39 | −1.21 | +0.15 | 0.90 |
| T3 rollover excl | 105 | −5.53 | −0.94 | 0.85 |
| T4 time stop | 109 | −3.14 | +1.77 | 0.90 |
| T5 calendar | 112 | −3.38 | +1.69 | 0.91 |

## 10. Classification and remaining limitations

| Level | Status |
|---|---|
| EXACT PARITY | Not checkable: no TradingView trace. |
| **AGGREGATE PARITY (exact)** | **Achieved** on the primary reference: all six reported numbers. |
| AGGREGATE PARITY (tolerance) | Achieved on every observation; the largest difference from a displayed value is 0.008 R (alt net −5.878 vs −5.87). |
| BEHAVIOURAL PARITY | Achieved: 61 tests pass (58 unit / synthetic regression tests + 3 real-data regressions); CONTROL / A / E / A+E engine paths all reproduced. |
| FEED-LIMITED | The feed is **selected**, not proven: it is the only consistent feed, supported by the documentation. A residual of 0.003–0.005 R on one trade remains unexplained (§7). |

**Limitations.**
1. No trade-level comparison exists. A user-exported TradingView List of Trades (DEEP LAB B0 or PHASE2 A+E) would allow `xlab trace-diff` to confirm EXACT parity or locate the residual trade.
2. The pivot tie rule is not identified (§5).
3. TradingView's 1M intrabar history for the ledger is assumed complete on the parity month. The single AMBIG exit matches.
4. On long history TradingView may lack 1M intrabars (research/34 §2). Conclusions refer to the external ledger with full 1M data.

## 11. Files (`external_lab/results/`)

| File | Content |
|---|---|
| `parity/parity_sweep.json` | 3 feeds × 4 tie rules × 17 warm-ups × 9 data ends: main and alt summaries, trace hash, consistency flags |
| `parity/warmup_convergence.json` | Per feed / tie rule: which warm-ups give the 2020-start trace |
| `parity/feed_decision.json` | research/35 §2.5 decision (branch a: MID) |
| `parity/parity_reference.json`, `pine_semantics.json` | Frozen component, tie rule, engine start, B0 summaries, trace hashes, all six ledgers on the month |
| `parity/traces/B0_{main,alt}_{bid,mid,ask}.{csv,json}` | Full B0 traces (the research/33 §7 columns plus UTC times, risk, session, key) |
| `parity/feed_diff_main_mid_vs_{bid,ask}.txt`, `feed_diffs.json` | Automated trace diffs |
| `parity/firstwave_search.json` | Secondary (S, E) search hits |
| `tests/test_parity_regression.py` | Parity month, second observation, first-wave regressions (real data) |
