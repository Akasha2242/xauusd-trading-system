# 29 — Damn Wiki Audit + Combined ICT/Wiki Shortlist

**Source:** `DAMN_WIKI_RELEVANT_RESEARCH.md`, a curated extraction of *The Damn Wiki* (RealDayTrading) supplied by the user. The full Wiki was not read. Page references are the extraction's.

The Wiki is written for **US stocks / SPY** and excludes forex, so each idea is checked for transfer to XAUUSD.

**Status:** research only; v2.2 is not modified. This shortlist **supersedes** the shortlist in `28_ict_concept_audit.md` §4.

## 1. Nature of the source

| Aspect | Wiki | ICT (research/28) |
|---|---|---|
| Kind of source | Discretionary practitioner **methodology**: confirmation, context, no chasing, journaling, sample-size caution. Anecdotal, **no controlled evidence**. | A market-mechanics narrative (IPDA) plus named patterns |
| Fit with our system | Mostly **process** advice; much of it already matches research/20–27 | Mostly **new named objects**, many subjective |
| Stock-only parts | Relative strength vs SPY, stock volume, earnings/gaps, overnight holding. **Not transferable.** | — |

## 2. Catalogue

Classes: 1 implemented · 2 similar · 3 new & potentially useful · 4 visual/context · 5 needs backtesting · 6 unsupported/opinion · 7 irrelevant/redundant.

| Wiki idea (pages) | WIKI CLAIM | TRANSFERABILITY | INDEPENDENT EVIDENCE | OPEN-SOURCE IMPL. | CURRENT OVERLAP | Class | PROPOSED TEST |
|---|---|---|---|---|---|---|---|
| Confirmation over anticipation (410–411) | Waiting costs part of the move but reduces wrong entries | High | None controlled. Close-confirmation is universal practice (N8). | — | Fresh breakout, completed closes, move-away, close-rejection mode; **but the live default is TOUCH** | **1 / 5** | **S-1** (touch vs rejection vs rejection + next-bar continuation) |
| Do not chase (49–50, 128–129) | Skip moves that already ran; wait for a retest | High | B5: bounce probability decays with age (preprint) | — | v2.2 do-not-chase statuses, not-chased resets | **1** | none (display already added) |
| Context / market first (108, 140, 270) | Read regime before trading | Medium (SPY framing does not transfer) | B19: volatility clusters | smc library sessions / structure | 1H/15M context only; PHASE2 buckets (HTF, volatility) | **2 / 4** | Regime stratification, as a diagnostic (§4) |
| S/R contextual, news overrides (196–197, 247) | Levels fail; news dominates | High | B1/B4/B5 (modest S/R information); news volatility is common knowledge | — | Invalidation, reclaim, expiry | **1 / 4** | News/rollover window: part of **S-2** |
| Price action > indicators (195–198, 266–267) | Indicators are lagging/redundant; RSI/Fib criticised | High (as a design rule) | B7/B9 (more rules → more overfitting). RSI/Fib criticism is **opinion**. | — | Our "no indicator soup" rule | **1** (rule) / **6** (RSI/Fib claims) | none |
| Breakout quality / observable confirmation (140, 172–173) | Real breakouts show strong candles and follow-through | Medium–high | Momentum after strong/opening-range moves (I2, I3); stop cascades (I1) | Body/ATR filters are common | Only "close beyond trigger" | **3 + 5** | **S-3** (merged with ICT displacement) |
| Compression before breakout (128–140, 172) | Tight ranges precede expansion | Medium | B19: compression predicts **magnitude**, not direction. Squeeze claims are marketing. | Bollinger/Keltner squeeze scripts | None | **3 + 5** | **S-6** |
| Good entries reduce stop problems; time stop (172–176) | Trades that don't follow through soon should be exited | High | Kaminski & Lo (N3): stop rules help only with momentum. López de Prado triple barrier (B11) formalises time barriers. | — | No post-entry timeout (F-03); MAE/MFE recorded in PHASE2 | **3 + 5** | **S-4** |
| Exit when thesis fails (50) | Exit on invalidation, not on P&L discomfort | High | — | — | Structural thesis invalidation (F-05) | **1** | none |
| Structural stop vs dollar stop (289) | Risk from technical invalidation | High | N3 (stops = risk control) | — | F-04 structural stop; lot from stop distance | **1** | none |
| R:R contextual, no fixed 2R (289) | Geometry must match hit rate | High | — | — | Descriptive R:R, no fabricated targets | **1** | Minimum-R:R filter only as a pre-registered single test (T-5, research/26) |
| Targets from structure, multi-timeframe S/R (304–305) | Exits at meaningful levels | Medium | B2/N5 (take-profits cluster at levels / round numbers) | — | Fresh structure TP1/TP2; projection labelled lower confidence | **1 / 2** | HTF/PDH levels as targets would fall under **S-5** |
| Multi-TF levels, PDH/PWH, session H/L, round numbers (108, 304) | Watch levels across timeframes | Medium | I1 mechanism; C9 common practice; no gold study | smc previous H/L | v2.2 visual PDH/PDL and round numbers; D never validly tested | **4 + 5** | **S-5** |
| Role reversal / acceptance above a level (108) | Accepted level flips role | High | No direct study (N9) | LuxAlgo concept | **A memory** (tested) | **2** | "Acceptance time" as a descriptive variable on A levels (low priority) |
| Repeated tests ≠ fixed strength (108) | Level respect varies | High | B4/B5 vs folklore | — | Descriptive test count (both directions measured) | **1** | none |
| Walk-away analysis (352) | Review price after exit to separate entry, stop, target and timing errors | High | Methodology (B11 path-aware labelling) | — | PHASE2 has MAE/MFE but **no post-exit path** | **3** (diagnostic) | Diagnostic (§4); no trade change |
| Don't overreact to small samples (352) | Grow the sample before changing | High | B7/B9/B10 | — | research/22–23 protocol | **1** | none |
| Volume confirmation (140, 172, 176, 196) | Heavy volume validates moves | **Low** (tick volume) | C1 (FX only, marketing-adjacent) | — | Rejected in 27 | **6 / 7** | none (low priority) |
| Relative strength vs SPY; stock gaps/earnings; overnight holds (68–70, 77, 182, 243) | Core stock edge | **None** | — | — | — | **7** | none (XAU vs DXY is a separate hypothesis) |
| Sizing small so emotion doesn't drive exits (50) | Behavioural | High (process) | — | — | Manual risk estimate; fixed research risk | **1** | none |
| "Institutional" interpretations, win-rate claims (§16) | — | — | None | — | — | **6** | none |

## 3. Combined shortlist (ICT + Wiki), max 8

Ranked by research strength × difference from the current engine.

**Common rules for every item:**
- run in the PHASE2 research strategy with the research/23 protocol;
- descriptive breakdown first;
- then **one** pre-registered rule;
- DEV → VAL → untouched OOS, net R at spread 0.50 plus cost stress, halves, best-5;
- paired z threshold raised for the number of variants;
- no parameter sweeps.

| Rank | Test | Origin | Why ranked here | Differs from current? | First (descriptive) step | Single rule to test |
|---|---|---|---|---|---|---|
| **S-1** | **Entry confirmation model** | Wiki confirmation · ICT n/a · T-1 | Mandatory: the live default (TOUCH) is untested. It is the most direct determinant of results. | Mode already exists | Touch vs 5M close rejection, same A+E engine | + one variant: rejection **and** the next bar closing beyond the RTC close (enter one bar later) |
| **S-2** | **Time-of-day / session / rollover** | ICT killzones · Wiki news/regime | Strongest external support (intraday volatility seasonality; broker-documented rollover spread widening) | New as a rule | Buckets in New York time: Asia 20–00, London 02–05, NY 07–10, London close 10–12, rollover 16:30–18:30, other | Exclude signals in 16:30–18:30 NY (cost argument), **or** keep only 02:00–12:00 NY. Pre-register **one**. |
| **S-3** | **Breakout-bar quality / displacement** | ICT displacement/FVG · Wiki breakout quality | Momentum/cascade evidence (I1–I3); nothing like it in the engine | Genuinely new | Breakout bar range/ATR, body/range, close location, close beyond trigger in ATR, 3-candle gap present | e.g. breakout bar range ≥ 1.0 × ATR |
| **S-4** | **Time-to-follow-through / time stop** | Wiki time stop | Methodology (triple barrier); fixes stale-setup blocking (E-1/E-3) | New | MFE after 1/3/6/12 bars for winners vs losers | Exit at the next open if MFE < 0.5 R after 6 bars |
| **S-5** | **Calendar & session levels** (PDH/PDL/PWH/PWL, Asian range H/L) | ICT PD arrays · Wiki multi-TF | Mechanism (I1) + practice; the D test was never valid | New level source | Fixed D re-run: adoptions, breakouts, trades by origin | Adoption as in first-wave D (bug fixed) |
| **S-6** | **Compression before breakout** | Wiki compression | B19: magnitude, not direction; cheap to measure | New | Pre-breakout N-bar range/ATR buckets | One threshold (pre-registered) |
| **S-7** | **Liquidity-sweep reversal setup** | ICT sweep/Judas | Opposite of our continuation hypothesis. Evidence leans to continuation (I1), so it is a clean falsification test. | Genuinely new setup type | Outcome of our own pre-RTC false breakouts (base rate) | A separate research mode; never mixed into A+E |
| **S-8** | **Premium / discount location** | ICT premium/discount | No evidence; directly challenges "buy the breakout" | New descriptive | Entry position within the last major swing range (quartiles) | Only if a quartile survives DEV + VAL |

**Dropped from the ICT shortlist:**
- NY-midnight open / Power of 3: vendor-only evidence.
- SMT divergence: weakest evidence and needs a second feed.

## 4. Zero-risk diagnostics (not "concepts to test"; no trade change)

Recommended for the next PHASE2 research revision, because they make every test above cheaper to interpret:
- **Walk-away / post-exit path** (Wiki p.352): price at +1/+3/+6/+12 bars after exit; target reached after a stop; stop reached after a target.
- **Regime stratification:** trend/range (1H/15M structure), ATR regime, session, BUY/SELL. This largely exists in the PHASE2 BUCKETS page.
- **Breakout-quality and compression fields** added to the per-trade record, so S-3 and S-6 need no extra runs for their descriptive step.

## 5. What is NOT supported by either source

Unsupported or not transferable:
- IPDA / "algorithm controls price" and AMD narrative;
- PD-array grading and order/mitigation/rejection blocks;
- Silver Bullet / macro minute windows;
- FVG entries, OTE / Fibonacci;
- tick-volume "institutional" claims;
- SPY relative strength;
- any win-rate claims.

None of this becomes code.
