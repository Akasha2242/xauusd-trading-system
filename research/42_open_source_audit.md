# 42 — Open-Source Script Audit (16 supplied scripts; one pass, concise)

**Scope.** Mechanisms only. No code was copied: every tested concept is re-implemented independently in `external_lab`. Scripts whose header carries no licence are treated as **all rights reserved**, so concept-only use applies.

**Evidence already in hand (research/37–40), used to reject early:**
- The D1–D5 descriptive buckets (session, breakout range/ATR, body, close location, 3-candle gap / FVG at breakout, compression, HTF alignment) gave **0 cells** passing the §12 gate in DEV+VAL.
- The breakout-quality ideas below are therefore **already measured and unsupported** for this engine.

**Status legend:**
- **present** = already in v2.x / DEEP LAB;
- **redundant** = the same information as an existing measured item;
- **new** = not yet tested.

| Script | Licence (header) | Useful concept | Status | Decision |
|---|---|---|---|---|
| Smart Money Concepts [LuxAlgo] | none in file (LuxAlgo usually CC BY-NC-SA 4.0) | BOS / CHoCH, equal highs/lows, premium/discount, OB, FVG | BOS / CHoCH = present (5M structure, D5); FVG = D2 gap (0 §12 cells); **equal highs/lows as liquidity** = feeds the sweep test | Concept used in **S1** (liquidity levels); rest rejected |
| Order Blocks & Breaker Blocks [LuxAlgo] | CC BY-NC-SA 4.0 | Last opposite candle before displacement; breaker = failed OB | Zone concept ≈ E clusters + A role reversal (A = breaker analogue) | Reject (redundant) |
| Fair Value Gap [LuxAlgo] | CC BY-NC-SA 4.0 | 3-candle imbalance, mitigation | = D2 3-candle gap: no effect (DEV z ±0.3) | Reject (measured) |
| ICT Killzones Toolkit [LuxAlgo] | CC BY-NC-SA 4.0 | Session windows, session highs/lows, killzone timing | Timing = D1 sessions (no stable effect); **session highs/lows as liquidity** = new | Used as the level set in **S2**; timing rejected |
| CU Sessions & Levels | none | PDH / PDL, session ranges | Levels present (T5 adoption, rejected); **as sweep targets** = new | **S2** |
| Liquidity Sweep Signals (EVLabs) | MPL 2.0 | Wick beyond a level + close back inside = sweep → reversal entry, stop beyond the sweep extreme + ATR buffer | **new**: a reversal family; the engine only ever trades continuation | **Test (S1 / S2)** |
| Liquidity Sweep v2 | MPL 2.0 | Swing-level sweep; "trap" = sweep + close back, "break" = sweep + hold | Same concept (trap = S1) | Test (with S1) |
| Support and Resistance Retest Breakout Signals [AlgoAlpha] | none | Zone from two swings, clean break then retest, LTF up/down volume balance | Break + retest = present (core engine); up/down volume needs real volume (OANDA gives tick counts only) | Reject |
| Support Resistance with Breaks and Retests (HoanGhetti) | MPL 2.0 | Pivot S/R, break + retest, "potential retest" | Present (it was the reference for the v1 engine; research/02) | Reject (present) |
| MarketStructureLib (Fenomentn / mickes) | MPL 2.0 | Internal / swing structure, BOS / CHoCH library | Present (5M and HTF structure codes) | Reject |
| Volume Delta Suite [vault] | none | LTF buy/sell volume delta | No true volume in FX / CFD OANDA data | Reject (data) |
| Machine Learning: Lorentzian Classification | MPL 2.0 | kNN on oscillator features | Indicator soup / optimisation-prone | Reject |
| QQE MOD | none | RSI-smoothing oscillator | Indicator soup | Reject |
| Hull Suite | none | Hull MA trend | Indicator soup | Reject |
| %R Trend Exhaustion | © upslidedown (no licence text) | Williams %R extremes | Indicator soup | Reject |
| (Engine finding) H1: no-plan RTC lock | — | An RTC without a valid plan locks the engine (11 % of DEV bars) | new (research/36 §6) | **Test (H1)** |

**Shortlist (3 families, within the cap of 5):**
- **H1:** release the no-plan lock.
- **S1:** swing-liquidity sweep reversal.
- **S2:** session / previous-day liquidity sweep reversal.

Breakout displacement (range/ATR ≥ 1.0), FVG and killzone timing are **rejected before testing**: the pre-existing DEV/VAL descriptive evidence shows no stable effect, and re-testing them would spend the multiple-testing budget on known-weak ideas.
