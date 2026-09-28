# 22 — First-Wave Results Audit (second phase)

**Scope.** This audits the first-wave TradingView results for `XAUUSD_5M_Research_Strategy_v2_EXPERIMENTS.pine` (OANDA:XAUUSD 5M, 2026-08-31 → 2026-09-29, $10k, 0.5 % risk, spread 0.50, slippage 0, Bar Magnifier OFF).
**Evidence used.** Only the numbers the user reported, plus a static re-read of the code. No chart, trade list or per-trade data was available, so **no individual trade is described or inferred here**.
**Derived numbers** (marked ≈) are arithmetic on the reported values. Where they depend on an unreported value (for example the standard deviation of R), the assumption is stated.

## 1. Reported results (R ledger = primary)

| Run | Trades | Net exp R | Gross exp R | Net ΣR | Gross ΣR | Net PF | Max DD R | BUY / SELL net exp | Halves (net) | Exp. w/o best 5 | Signals: introduced / removed / common |
|---|---|---|---|---|---|---|---|---|---|---|---|
| CONTROL | 104 | −0.054 | −0.010 | −5.61 | −1.09 | 0.84 | 12.59 | −0.023 / −0.079 | not reported | not reported | — |
| A (memory) | 107 | −0.036 | +0.007 | −3.90 | +0.75 | 0.89 | 10.91 | −0.030 / −0.041 | +0.002 / −0.074 | −0.185 | 11 / 8 / 96 |
| B (tests) | = CONTROL | | | | | | | | | | 0 / 0 |
| C (freshness) | = CONTROL | | | | | | | | | | 0 / 0 |
| D (calendar) | = CONTROL | | | | | | | | | | 0 / 0 |
| E (clusters) | 103 | −0.046 | −0.003 | −4.74 | −0.28 | 0.87 | 12.69 | −0.002 / −0.080 | +0.007 / −0.098 | −0.200 | 4 / 5 / 99 |

**TradingView (gross, broker emulator):**

| Run | Net profit | PF | Max DD |
|---|---|---|---|
| CONTROL | −$43.81 | 0.972 | $476 (4.63 %) |
| A | +$41.08 | 1.026 | $410 |
| E | −$5.26 | 0.997 | $491 |

These agree with the gross R ledger. At about $50 per R:
- A vs CONTROL: +1.84 gross R ≈ +$92, against a TradingView difference of +$85.
- E vs CONTROL: +0.81 gross R ≈ +$40, against a TradingView difference of +$39.

Dollar sizing uses the planned stop (RTC close + spread), so exact equality is not expected. **No ledger/tester inconsistency is indicated.**

## 2. Validity of the first-wave runs

| Run | Finding | Status |
|---|---|---|
| CONTROL | Same trade count as the v1.1 FIXED strategy (104); shadow "changed" = 0/0. | **Valid** control. |
| B | Descriptive tracker by design; identical trades are expected. | Valid; no trade effect by construction. |
| C | 0/0 changes. The gate code is correct (`not na(lockBar)` guard). Most likely no breakout of a level locked more than 288 bars earlier happened in the window. The first-wave counter "Breakouts blocked by freshness (C)" was not reported, so this is **unconfirmed**. | Inert on this sample; **not evidence for or against freshness**. |
| **D** | **CODE DEFECT (first wave).** The adoption condition was `pdhS != e.usedPDH` (same pattern for PDL/PWH/PWL), with `usedPDH` initialised to `na`. In Pine v6 every comparison operator, including `!=`, returns **false** when an operand is `na`. The condition could therefore never be true, D never adopted a calendar level, and the run was a copy of CONTROL. | **Invalid.** The reported conclusion "PDH/PDL/PWH/PWL did not displace…" is **not a finding**. Correct form for any future test: `(na(e.usedPDH) or pdhS != e.usedPDH)`. |
| A, E | Hooks re-read: side-symmetric, completed-bar only, no future data (see §9). | Valid runs of the stated rules. |

The first-wave file is protected and was **not** modified. D is not carried into PHASE 2.

## 3. Anatomy of the control (why small changes look large)

| Quantity | Value | Derivation |
|---|---|---|
| Cost per trade | ≈ 0.0435 R | (−1.09 − (−5.61)) / 104. A: 0.0435; E: 0.0433. |
| Harmonic-mean 1R | ≈ $11.5 of XAUUSD price | 0.50 / 0.0435 |
| Gross breakeven | gross exp must exceed ≈ +0.044 R | = cost per trade |
| Avg winner / avg loser (net) | ≈ +1.0 R / ≈ −0.47 R | From net PF 0.84 and ΣR −5.61 (29 W / 75 L); sensitive to PF rounding (±0.03 R) |
| Best 5 trades (A, E) | ≈ +15.0 R and ≈ +14.9 R | From "exp. without best 5": A −0.185 × 102 = −18.87 vs −3.90; E −0.200 × 98 = −19.60 vs −4.74 |
| Remaining ~25 winners | ≈ +0.6 R each | ≈ 29.5 − 15 R |
| Std dev of R | **≈ 0.9 R (estimate)** | Mixture of about 5 × ~3 R, 25 × ~0.6 R and 75 × ~−0.47 R. The table row "Std dev R" gives the exact value; it was not reported. |
| SE of CONTROL mean | ≈ 0.09 R | 0.9 / √104. 95 % interval for net exp ≈ −0.23 … +0.12 R. |

**Reading.**
- The control has **no gross edge**: gross ≈ −0.01 R against a cost of ≈ 0.044 R.
- Its result is set by about 5 large TP2 winners (≈ 3 R each) against many partial losses. Most losers are not full −1 R: thesis/reclaim exits at the next open are cheaper than the hard stop.
- A single extra or missing TP2 winner therefore moves total R by ≈ 3 R, larger than **any** difference seen between the runs.

## 4. Q1 — Why did A improve?

**What the numbers show**
- Net ΣR improved by **+1.71 R** (gross +1.84 R) with 3 more trades.
- The signal change is 11 introduced + 8 removed = 19 of ≈ 107 (96 common).
- The gain is **entirely on SELL**: −0.079 → −0.041. BUY slightly worsened: −0.023 → −0.030.
- Max DD improved 12.59 → 10.91 R.
- Halves: +0.002 / −0.074, so the second half is clearly negative. Without the best 5: −0.185.

**Mechanism: plausible, not established**
- A adopts a flipped level (a level consumed by a confirmed breakout) when it is nearer to price than the locked level.
- The engine holds **one setup at a time**. Adopting a nearer level therefore changes *which* setups exist afterwards: it creates setups at flipped levels and displaces some control setups (8 removed).
- The +1.71 R is the net of three parts: introduced trades, minus removed trades, plus any change on "common" trades (in A, a common bar can come from a different level).
- The first wave did **not** measure these parts separately. "Trades introduced (n, exp)" and "MEMORY-origin trades" were on the table but not reported.

**Noise check**
- With SD ≈ 0.9 R, the net of 19 changed trades has SE ≈ 0.9 × √19 ≈ 3.9 R, so +1.71 R ≈ **0.45 SE**.
- It is also about half of **one** best-5 winner.

**Verdict:** consistent with reshuffling a handful of trades. **A mechanism cannot be attributed from the data.**

## 5. Q2 — Why did E improve?

**What the numbers show**
- Net ΣR improved by **+0.87 R** (gross +0.81 R); one trade fewer.
- The signal change is small: 4 introduced / 5 removed / 99 common.
- The gain is **entirely on BUY**: −0.023 → −0.002. SELL is unchanged: −0.079 → −0.080.
- Max DD is slightly worse (12.69 vs 12.59). Halves: +0.007 / −0.098. Without the best 5: −0.200.

**Mechanism: plausible, not established.** E changes geometry, not only which setups exist. For a clustered resistance:
- trigger = zone **top** + buffer, so the breakout confirms later and higher;
- entry zone = zone bottom − tolerance … trigger + tolerance, so the zone is deeper;
- the structural stop must lie **below the zone bottom**, so the stop is wider;
- targets are searched from zone top + move-away, so they are further away.

Common trades can therefore have a different stop, target and 1R even on the same bar. The +0.87 R may come partly or wholly from **changed common trades**, not from the 9 changed signals. The first wave could not separate the two ("Levels changed by clustering" and "clustered vs single" were not reported).

**Noise check:** 0.87 R against SE ≈ 0.9 × √9 ≈ 2.7 R (changed signals only) ≈ **0.3 SE**. It is less than a third of one best-5 winner.

**Verdict:** within noise; **not attributable**.

## 6. Q3 — Why is SELL worse than BUY?

1. **Statistics.**
   - CONTROL BUY −0.023 R vs SELL −0.079 R, a difference of 0.056 R.
   - The per-side counts were not reported. With ≈ 52 per side, SE per side ≈ 0.12 R and SE of the difference ≈ 0.17 R, so the difference is ≈ **0.3 SE**. That is not statistically distinguishable.
   - TradingView gross P/L by side (+$40 / −$84) is the same small difference in dollars.
2. **Code symmetry (static re-read).** BUY and SELL branches of the engine, `f_plan`, the ledger and the A/E hooks are exact mirrors. Two known, *documented* asymmetries remain from v1.1 FIXED (`17_…change_log.md`, "Remaining weaknesses" 5):
   - BUY is evaluated first when both sides could confirm on one bar;
   - a crossed level map is not prevented.

   Both are rare by construction and cannot produce a systematic 0.05 R gap on their own. **No coding error was found that treats SELL differently.**
3. **Price-feed / spread modelling (verify, not assumed).** If the chart series is a **bid** series:
   - a real short is stopped out when the ask (≈ bid + spread) reaches the stop, and its target fills when the ask reaches the target;
   - the ledger triggers both on chart prices and charges a flat spread once.

   Shorts would then be *optimistic* in the ledger (earlier stops and later targets are not modelled). A long's exits trigger on bid and are modelled correctly. So the real SELL result would be **no better** than shown. Which price OANDA:XAUUSD plots on TradingView must be checked. It does not explain the gap; it makes SELL, if anything, worse.
4. **Market-regime hypothesis (not assumed).** If the month was mostly one-directional upward, counter-trend SELL setups would be expected to underperform. This is **not asserted**: no market data was inspected. PHASE 2 measures it directly with 1H/15M structure alignment, volatility and session buckets by side.
5. **Cross-experiment pattern.** A improved only SELL; E improved only BUY. Both rules are side-symmetric. A genuine structural improvement would be expected on both sides; one-sided changes on different sides are what reshuffling of a few trades looks like.

**Verdict:** the SELL deficit is **not evidence of a SELL-specific defect or a SELL-specific edge problem** on this sample. **Do not filter or disable SELL** (see §10).

## 7. Q4 — Genuinely useful, or reshuffling?

| Criterion (from `20_…protocol.md`) | A | E |
|---|---|---|
| Net expectancy > 0 | ✗ (−0.036) | ✗ (−0.046) |
| Gross expectancy > cost (≈ 0.044 R) | ✗ (+0.007) | ✗ (−0.003) |
| Both halves ≥ 0 | ✗ (2nd −0.074) | ✗ (2nd −0.098) |
| Without best 5 ≥ 0 | ✗ (−0.185) | ✗ (−0.200) |
| Improvement vs control > 2 SE | ✗ (≈ 0.45 SE) | ✗ (≈ 0.3 SE) |
| Improvement on both sides | ✗ (SELL only) | ✗ (BUY only) |
| Cost robustness | ✗: breakeven spread ≈ 0.007 / 0.087 ≈ **$0.08** | ✗: gross < 0 at any spread |

**Conclusion:** neither A nor E is shown to be useful. The first-wave differences are **indistinguishable from reshuffling**. They remain hypotheses that may be tested once more on a longer, pre-split sample with fixed decision rules (`23_phase2_testing_protocol.md`). They are **not** evidence of improvement.

## 8. Sample-size and robustness warnings

1. **One month, ≈ 100 trades, one feed, one period.** The 95 % interval of any single run's expectancy is roughly ±0.17 R: wider than every difference observed.
2. **Best-5 dependency.** About 15 R comes from 5 trades. Every run is negative without them (A −0.185, E −0.200).
3. **Second-half deterioration** in both A and E (the control's halves were not reported).
4. **Cost sensitivity.** Cost ≈ 0.044 R per trade is 4–6× the largest gross expectancy seen (+0.007). A spread above ≈ $0.08 already makes A negative before slippage.
5. **Multiple testing.**
   - Six runs were made (control + five experiments); two changed trades (A, E); two were inert (B by design, C); one was invalid (D).
   - Picking the better of A and E after the fact carries a winner's-curse bias; the "best" run in a noise-level comparison is expected to regress.
6. **Signal matching was exact-bar.** A setup that shifts by one bar counts as one "removed" plus one "introduced", so 11/8 and 4/5 may overstate how many setups really changed. PHASE 2 reports **shifted pairs** (same side, ≤ 12 bars apart).
7. **Ambiguous bars and Bar Magnifier OFF.** The ledger scores same-bar stop/target pessimistically; TradingView fills them with its OHLC path. This does not change the conclusions here but must be tracked in longer runs.

## 9. Code audit summary (A and E hooks, re-read)

| Check | Result |
|---|---|
| A adoption | Only on idle bars; completed close; candidate must be on the correct side of the close and nearer than the locked level. Locked like a pivot: actionable from the next bar, fresh-breakout rule unchanged. No future data. |
| A memory | Stores the **consumed breakout level** (under E, the zone's breakout edge). Retired on a double break, after 288 bars or when consumed again. Capacity 30. |
| E clustering | Built once at lock from **intact** major pivots confirmed at or before the lock bar, age ≤ 288 bars; frozen afterwards. Member count is never used as a vote. |
| Shared-state contamination | Pivot arrays and broken-marking are shared and are written only in the shared step. Each engine's own state lives in its own `Eng` object; memory lists are per engine. The shadow CONTROL engine cannot read experiment state. |
| First-wave D | Defect (§2). |
| New issue found in A/E | **None.** |

## 10. Q6 — Ideas that should NOT progress

| Idea | Why not |
|---|---|
| **D as tested** | Invalid run (bug). If calendar levels are revisited, it is a **new** pre-registered experiment with the fix, counted as an additional test. It is not part of PHASE 2. |
| **C freshness gate (288 bars)** | Inert on the sample. Any other threshold would be chosen after seeing data, which is optimisation. |
| **B test counts as a gate / filter** | Never tested as a gate. Turning a descriptive count into a filter after looking at buckets is data mining. |
| **Disabling or filtering SELL** | The difference is ≈ 0.3 SE. It would halve the sample and fit one month's direction. |
| **Tuning A (memory age, cap) or E (tolerance, width, pivot lengths)** | No evidence that the defaults matter. Tuning on ≈ 100 trades would fit noise. |
| **Using PHASE 2 buckets as filters** | Buckets are descriptive. There are 11 dimensions × 3–5 cells × 2 sides ≈ 80 comparisons, so several "significant" cells are expected by chance. |
| **RSI / MACD / EMA / VWAP / order blocks / FVG / sweeps / confidence %** | Excluded by the research rules and the brief. |
| **Building the final v2 indicator** | No component has earned its place yet. |

## 11. Minimal diagnostics added in PHASE 2 (what each answers)

| Question | Diagnostic in `XAUUSD_5M_Research_Strategy_v2_PHASE2.pine` |
|---|---|
| Where did A/E's ΔR come from? | **Shadow CONTROL ledger** (control trades simulated with identical rules in the same run) plus trade-level decomposition: **ΣR(exp) − ΣR(ctl) = introduced − removed + Δcommon**, with counts and exp. per group (SUMMARY page). |
| Which trades changed? | **CHANGED TRADES page**: introduced, removed, and common trades whose outcome changed (control exit/R → experiment exit/R), with "(shifted)" marks. |
| Did setups really change or just shift a bar? | Shifted pairs (same side, ≤ 12 bars). |
| Is SELL different, and where? | **BUY vs SELL page**: full metric set per side (exp, PF, DD, halves, best-5, exits, TP1 rate, MAE/MFE, stop distance in ATR, initial R:R, breakout→RTC bars, cost per trade, cost stress, breakeven spread) plus a per-side funnel (breakouts, false-BO rate, expired, not chased, RTC, valid plan). |
| Context by side | **BUCKETS page** (ALL / BUY / SELL): 1H and 15M structure alignment, volatility (ATR/288-bar mean), UTC session, final-target type (structural/projected, TP1/TP2), stop distance, initial R:R, breakout→RTC bars, level age, prior tests, level origin. |
| Offline analysis over long history | Every entry order's comment carries the record (side, origin, NEW/CMN, stop, target, target type, BO→RTC bars, 1H/15M alignment, volatility, session, level age, tests, cluster members/width, memory age). It appears in the Strategy Tester trade list and export, so R can be recomputed where the table cannot run (Deep Backtesting). |
| Cost robustness without extra runs | Net exp at spread 0.75 and at 1.00 + slip 0.10, and the breakeven spread, computed from each trade's actual 1R. |

**All diagnostics are observational.** They are computed after the engines and never feed an engine decision, an order, a stop or a target. **DIAGNOSTIC CONTROL** runs the CONTROL engine and takes exactly the CONTROL trades; only the default statistics page differs.

**Still to request from the first-wave run (already on its table, not reported):** std dev R / t-stat; BUY/SELL trade counts; trades introduced (n, exp) vs also-signalled; MEMORY-origin trades; memory adoptions / retirements; clustered vs single trades; levels changed by clustering; C "breakouts blocked by freshness"; CONTROL halves and exp. without best 5.

## 12. A+E (new mode) — implementation and precedence

- **Defaults:** exactly A's and E's (`MEM_MAX_BARS 288`, `MEM_CAP 30`, `CLUST_TOL_ATR 0.25`, `CLUST_MAXW_ATR 0.80`). Nothing is tuned.
- **Pivot-locked levels** are clustered exactly as in E.
- **Flipped (memory) levels** are adopted exactly as in A and are **never clustered**:
  - A flipped level is a *broken* pivot of the opposite role; E only merges *intact* pivots of the current role. The two sets are disjoint, so a flipped level cannot become a cluster member and clustering cannot absorb it.
  - Adoption locks the flipped price as a single level (zone top = zone bottom = price, one member).
- **Adoption test:** a flipped level is adopted if it is nearer to price than the currently locked level. When that level is a cluster, the comparison uses its breakout edge (zone top for resistance, zone bottom for support). This is the first-wave comparison, unchanged.
- **Trigger edge:** the locked level's breakout edge + buffer. Clustered: zone top (resistance) / zone bottom (support). Memory: the flipped price.
- **Entry zone, invalidation, targets:** E geometry for clustered levels; single-level geometry for memory levels. Both follow v1.1 FIXED F-01/F-04: the stop lies beyond the whole entry zone, and targets lie beyond the move-away level.
- **What A remembers when a cluster breaks:** the zone's **breakout edge** (the locked `resLevel`/`supLevel`). The rest of the zone is not stored.
- **Independence:** the hooks run at different moments (lock vs idle-bar adoption vs breakout), so neither hook's output is an input to the other's rule. They interact only through the single setup slot (which level is currently locked). That is the interaction A+E measures.

## 13. Q5 — What to test next

1. Run PHASE 2 in **CONTROL, DIAGNOSTIC CONTROL, A, E, A+E** on the **same month first** (parity) and read the decomposition and changed-trade pages. This explains the first-wave ΔR without new assumptions.
2. Then run the four trade-producing modes on the **longest reliable history** with the pre-registered split and the decision rules in `23_phase2_testing_protocol.md`.
3. Nothing else (no new features, no parameter changes) until that protocol has produced a written decision.

**Static review of the PHASE 2 file:** STATIC REVIEW PASSED — REQUIRES TRADINGVIEW COMPILATION.
