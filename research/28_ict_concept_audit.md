# 28 — ICT Concept Audit vs XAUUSD v2.2

**Sources studied** (user uploads):
- *The ICT Bible — V1* (Ali Khan, 37 pp., text extracted in full).
- *ICT Templates Cheat Sheet* (Lumi Traders, 1 p.; text labels only, since the page is image-based).
- The *ICT Killzones (EST)* table image.

*The Damn Wiki* was **not uploaded**, so it is not covered.

**Status:** research only. `XAUUSD_5M_Structure_Zones_v2_2_RESEARCHED.pine.txt` is **not modified**.

**Rules applied (RESEARCH_RULES.md):**
- ICT terminology is **not** evidence.
- Evidence classes: **EV** peer-reviewed / empirical · **CP** common practice · **OP** opinion · **MK** marketing.
- References 06/10 (LuxAlgo SMC / OB, CC BY-NC-SA) remain concepts-only.

## 1. What the sources claim (summary)

**Central claim.** The Bible's central claim is that an "Interbank Price Delivery Algorithm (IPDA)" moves prices to:
1. take liquidity beyond old highs/lows; and
2. rebalance "inefficient" price (FVGs).

Everything else is framed as reading IPDA's footprints: "TIME then PRICE" (killzones), AMD / Power of 3, PD arrays (order, breaker, mitigation and rejection blocks, FVG, old highs/lows), dealing range, premium/discount and SMT divergence.

The book gives **no data, sample, statistic or test**. Its closing section itself says the knowledge "does not automatically entitle you to profitability" and asks readers to backtest.

**Templates sheet (names only).** Silver Bullet, Standard Deviation Projection, SMT, Power of 3, MMXM, 3 Drives, Seek & Destroy, IDM, London swing to NY open, London close reversal, Classic buy/sell day, Range to NY open, Consolidation raid on news, London delayed protraction, ATM model, 09:50–10:10 macro, NY Judas swing.

**Killzone table (New York time).**

| Window | Time (NY) |
|---|---|
| Asia | 20:00–00:00 |
| London | 02:00–05:00 |
| NY | 07:00–10:00 |
| London close | 10:00–12:00 |
| Silver Bullets | 03–04, 10–11, 14–15 |
| "Macros" | 20- to 30-minute windows |

## 2. Independent evidence found this pass

Access limits as in `03`/`26`: web-search snippets only, most sites blocked.

| # | Source | Level | Class | Relevance |
|---|---|---|---|---|
| I1 | Osler 2003 (J. Finance); Osler 2005 (J. Int. Money & Finance) — already B2/B3 | SNIPPET | EV | Stop-loss orders cluster **just beyond** obvious levels and round numbers. Hitting them produces **accelerating** moves for hours: "breaks run". Take-profits cluster **at** levels: "levels hold". It supports "liquidity sits beyond old highs/lows". It does **not** show that sweeps typically **reverse**; the cascade evidence points toward continuation. |
| I2 | Holmberg, Lönnbark & Lundström, *Assessing the profitability of intraday opening range breakout strategies* (Finance Research Letters, 2013) | SNIPPET | EV | ORB profitable on (crude-oil) futures; intraday momentum after early-session moves. |
| I3 | Sönnert, *Intraday momentum: day trading gold futures using ORB and GARCH* (thesis, DiVA) | SNIPPET | EV (thesis, low weight) | Momentum after opening-range breakouts in **gold futures** with narrow thresholds; not cost-verified. |
| I4 | Gao et al. 2018 (JFE), already B13 | SNIPPET | EV | Time-of-day structure matters (equity ETFs). |
| I5 | Broker/education pages on gold sessions (TMGM, NordFX, FXNX, akprotraders) | SNIPPET | CP / MK | Gold volatility concentrates in London and the London–NY overlap (≈ 12:00–16:00 GMT, 08:30 ET releases). Asia is quieter. No methods given. |
| I6 | FVG backtests: QuantTradingDiscoveries (EUR/USD), StatOasis "ICT — what survives" (SPY), edgeful, LiquidityScan | SNIPPET | OP / MK (unreviewed) | Conflicting results:<br>• ≈ 64 % of EUR/USD FVGs never filled.<br>• One filtered EUR/USD set is claimed at +1.14 R/trade after heavy filtering (selection risk).<br>• StatOasis: 1,122 SPY bullish FVG retraces showed **no edge** after the retrace (−0.005 % at 5 days): "the fill is real; the meaning attached to it is not". |
| I7 | SMT sources (LuxAlgo library, Come Learn Forex, EBC, MQL5 products) | SNIPPET | CP / MK | Even the more candid sources say correlated pairs "disagree constantly" and "most SMT prints are noise". There is no quantitative study. |
| I8 | Power of 3 / midnight-open pages (edgeful report, FluxCharts, innercircletrader.net) | SNIPPET | MK | Vendor "reports"; no methods. |
| I9 | Liquidity-sweep guides (LuxAlgo, CrossTrade, GrandAlgo, LiquidityScan) | SNIPPET | CP / MK | Even these note that equal numbers of level-pierces continue and reverse. No peer-reviewed study of reversal after a sweep was found. |
| I10 | Open-source implementations: `joshyattridge/smart-money-concepts` (Python, PyPI `smartmoneyconcepts`; FVG, swing highs/lows, BOS/CHoCH, OB, liquidity = clustered equal highs/lows, previous H/L, sessions) and forks; LuxAlgo SMC (ref 06/10, CC BY-NC-SA, concepts only) | FULL (README level) / earlier audit | Implementation | These give usable, **deterministic** definitions to test against. Licence must be checked before copying any code; do not copy CC BY-NC-SA source. |
| — | Park & Irwin 2007; Sullivan, Timmermann & White 1999; Bailey et al. (B7, B9, N4) | SNIPPET | EV | Many named patterns plus flexible definitions produce data-snooping. ICT has dozens of named setups and time windows: a very large rule universe. |

## 3. Concept catalogue

Categories:
1. already implemented
2. similar to existing
3. genuinely new and potentially useful
4. visual / context only
5. needs backtesting
6. unsupported / subjective / marketing claim
7. irrelevant / redundant

| Concept | SOURCE CLAIM | INDEPENDENT EVIDENCE | OPEN-SOURCE IMPL. | OUR CURRENT IMPLEMENTATION | Class | PROPOSED TEST |
|---|---|---|---|---|---|---|
| **IPDA / "the algorithm"** | An algorithm controls prices | None; unfalsifiable | — | — | **6** | none |
| **AMD / accumulation–manipulation–distribution** | Every move = range → false move → expansion | None beyond the sweep/ORB literature | — | — | **6** (narrative) | covered by the sweep and ORB tests |
| **Killzones / time of day** (Asia, London 02–05, NY 07–10, London close 10–12 ET) | "Time then price"; manipulation happens in windows | Time-of-day volatility structure is real (I4, I5, B16). Whether signals are *better* inside windows is untested. | smc library sessions; many TV scripts | v2.2 optional session shading; PHASE2 session buckets (UTC, descriptive) | **4 + 5** | Descriptive first: PHASE2 buckets re-cut to the killzone windows in NY time. Then **one** pre-registered filter (see shortlist #1). |
| **Silver Bullet / "macros"** (e.g., 10–11, 09:50–10:10) | Precise minute windows | None | vendor scripts | — | **6** | none (would be minute-window mining) |
| **3-bar swing** (1/1 pivot) | Swing = middle candle with lower highs both sides | Definition only | smc `swing_highs_lows` | Major pivots 3/3, minor 2/2 (confirmed only) | **2** | none. Changing pivot length is parameter mining. |
| **Liquidity (BSL/SSL) above/below old highs/lows; equal highs/lows** | Price is drawn to stops beyond highs/lows | **Supported as a location** (I1: stops cluster beyond levels) | smc `liquidity` (equal H/L within a range) | Structural levels; E clusters nearby equal-ish pivots; targets = old pivots | **1 / 2** | none new |
| **Liquidity sweep / stop hunt / Judas swing** | Pierce an old high/low, then reverse | **Mixed:** I1 shows breaks through stop clusters *accelerate*; no study shows typical reversal. Practitioner sources concede both happen. | LuxAlgo concept; smc liquidity-swept flag | Engine treats a pierce-and-close-back as **FALSE BREAKOUT / RECLAIM** (invalidation). It never trades the reversal. | **3 + 5** | Shortlist #3 |
| **FVG / BISI / SIBI, CE (50 %), VI, GI** | Imbalance will be rebalanced; FVG edges act as S/R | Weak or negative (I6: fills are common, but no post-retrace edge on SPY; EUR/USD claims are selection-prone) | smc `fvg`; LuxAlgo | None | **5 / 6** | Only as part of displacement (#2). No FVG entries. |
| **Displacement** (fast, large-body move) | Institutional footprint | Momentum after large/opening-range moves (I2, I3; I1 cascades) | Body/ATR filters common | Breakout = close beyond trigger; move-away is later; no bar-strength measure | **3 + 5** | Shortlist #2 |
| **SMT divergence** (XAU vs XAG/DXY) | Failure of a correlated asset to sweep = smart money | None; correlations drift (I7) | MQL5/TV products | None; needs a 2nd symbol via `request.security` | **5 / 6** | Shortlist #7 (lowest) |
| **Power of 3 / NY-midnight "true day open"** | Buy below the midnight open on buy days | Vendor only (I8); related intraday-momentum evidence (I4) is on equities | TV "hourly/midnight open" scripts | None | **4 + 5** | Shortlist #6 |
| **PD arrays hierarchy / matrix** | Arrays "graded and calibrated" | None | — | — | **6** | none |
| **Order block** (last opposite candle before displacement; mean threshold 50 %) | Institutional orders | None found. Earlier audit (05): OB boxes largely coincide with swing extremes. | LuxAlgo (CC BY-NC-SA), smc `ob` | Structural levels at swing extremes; zone + invalidation beyond it | **2 / 7** | none (redundant with swing levels) |
| **Breaker block** (failed swing; broken level returns) | Trapped traders exit at the breaker | None specific; the role-reversal logic is CP | LuxAlgo breakers | **A memory / role reversal**: a consumed level flips role and can be traded after a fresh break → retest | **2** | none new (A already tested) |
| **Mitigation block** | As breaker but after a lower high | None | — | Covered by A + structure | **7** | none |
| **Rejection block** (wick-based) | Wicks as levels | None | — | — | **6** | none |
| **Dealing range; internal vs external range liquidity** | Price alternates internal ↔ external liquidity | None | smc swings | Locked resistance/support = current range. Targets = external pivots (TP1/TP2); projection = range size. | **2** | none |
| **Premium / discount (50 % of dealing range)** | Buy in discount, sell in premium | None | LuxAlgo / smc zones | Not used. Note the **conflict**: our BUY triggers are breakouts **above** resistance, i.e. premium by construction. | **3 + 5** | Shortlist #5 (descriptive) |
| **OTE** (fib retracement entry) | Optimal entry in the 62–79 % retracement | None | many | Retest of the broken level (structure, not fib) | **6 / 7** | none (research rules: Fibonacci excluded) |
| **PDH/PDL, PWH/PWL, DH/DL, MH/ML** | Key liquidity pools | CP + mechanism (I1); **no gold study**; our D experiment was **never validly tested** (na bug) | smc previous H/L; many TV scripts | v2.2 optional PDH/PDL visual; D removed from the engine | **4 + 5** | Shortlist #4 |
| **Asian range high/low; London swing / range to NY open templates** | Session ranges are raided at London/NY | ORB literature (I2, I3) supports momentum *after* range breaks, not raids | session-range scripts | None | **3 + 5** | Merged into #3/#4 (session-range levels) |
| **Standard-deviation projections** | Targets at range multiples | None | vendor | Projected target = measured range (lower-confidence label) | **2** | none |
| **NWOG / NDOG opening gaps** | Gaps act as levels | None | TV scripts | None | **4 / 6** | none (visual at most) |
| **BOS / MSS / CHoCH** | Structure shifts | Definition only | smc `bos_choch` | Fresh breakout of a locked swing level = BOS; HH/HL labels (v2.2 optional) | **1 / 2** | none |
| **False breakouts** | Retail traps | No reliable rate (C5) | — | Fresh-breakout rule, move-away, reclaim invalidation, pre-RTC failure count | **1** | measured already |
| **Retests** | Return to PD array | S/R information modest (B1, B4, B5) | — | Core of the engine (zone hit ≠ confirmation) | **1** | — |
| **Structural targets & invalidation** | External liquidity targets; OB mean threshold | Stops = risk control (N3) | — | Fresh pivot targets beyond move-away (F-01); stop beyond the whole zone (F-04) | **1 / 2** | — |
| **News-driven raids** (CPI/FOMC/NFP) | Manual intervention | News volatility is real (CP) | — | None | **4** | Event calendars are not available in Pine. Test by excluding scheduled release minutes (08:30 ET) only if data allows. |
| **MMXM, 3 Drives, Seek & Destroy, IDM, ATM model, Classic buy/sell day** | Named day templates | None | vendor | — | **6** | none |

## 4. Shortlist (≤ 8, ranked by research strength × difference from what we have)

Each test uses the PHASE2 research strategy with the protocol and decision rules of research/23: DEV / VAL / untouched OOS, net R at spread 0.50 plus cost stress, halves, best-5, paired z ≥ 2.4 raised for the number of variants, BUY/SELL stability. The order is always descriptive first, then one pre-registered rule; no parameter sweeps.

1. **Time-of-day / killzone context.** Strongest external support (volatility seasonality is well documented) and cheap to measure.
   - First bucket existing A+E trades by NY-time windows: Asia 20–00, London 02–05, NY 07–10, London close 10–12, other.
   - Then test **one** pre-registered exclusion: e.g. 16:30–18:30 NY (rollover spread), or signals outside London–NY 02:00–12:00 NY.
2. **Displacement quality of the breakout bar.** Different from anything we have; momentum/cascade evidence (I1–I3).
   - Descriptive: breakout-bar range/ATR, body/range, presence of a 3-candle gap (FVG) at the breakout.
   - Then one rule, e.g. breakout bar range ≥ 1.0 × ATR.
3. **Liquidity-sweep reversal as a separate setup type.** The *opposite* hypothesis to our continuation engine, so it is genuinely new. Evidence is mixed (I1 favours continuation).
   - Test as a separate research mode: completed-bar pierce of a locked level / previous-day or session high-low, close back inside, then the existing structure rules for stop/target.
   - Compare with our current invalidation outcomes. We already count pre-RTC false breakouts, which gives a base rate.
4. **Previous day/week and session-range levels as level sources** (the fixed D experiment, plus the Asian range high/low).
   - Mechanism evidence (I1) and common practice; **never validly tested** here.
   - Re-run with the na-bug fix; the session range counts as a variant.
5. **Premium / discount location of the entry.** It directly challenges our design, since breakouts are "premium".
   - Descriptive bucket of entry position within the last major swing range (0–25–50–75–100 %).
   - No filter unless a bucket survives DEV + VAL.
6. **NY-midnight open (Power of 3) as bias context.** Descriptive: BUY/SELL trades split by price vs the 00:00 NY open at signal time. Evidence is weak; cheap to measure.
7. **SMT divergence vs XAGUSD (or DXY).** Weakest evidence and needs a second data feed. Descriptive only: at signal time, did silver also break its corresponding swing? Keep only if a large, stable split appears.

Not shortlisted:
- FVG entries (weak or negative evidence).
- Order, mitigation and rejection blocks (redundant or subjective).
- OTE / Fibonacci (excluded by the rules).
- Silver Bullet / macros (minute-window mining).
- PD-array grading, IPDA and AMD narrative (unfalsifiable).

**Multiple-testing note.** Seven more hypotheses on top of the earlier experiments: each is counted. Only the descriptive steps can run on the existing month. Any rule needs the long-history protocol.
