# 05 — Redundancy / Correlation Analysis

## 1. Why this matters

Most popular indicators are different transformations of the **same four numbers per bar** (OHLC) plus, on OANDA XAUUSD, a tick count. When two concepts are deterministic or near-deterministic functions of the same underlying event, their "agreement" is not independent evidence. Counting them separately manufactures confluence:

> A 5M swing high, the "supply zone" drawn around it, the "order block" candle beside it, and the "liquidity pool" above it can all be the **same price region created by the same reversal**. Four ticks on a checklist, one piece of information.

The multiple-testing literature (Sullivan–Timmermann–White 1999; Bailey et al. 2015; Harvey–Liu 2015) adds a second reason: every extra condition is another degree of freedom that raises in-sample fit and lowers out-of-sample reliability.

## 2. Redundancy clusters (same information, different names)

### Cluster A — "Where price last turned" (swing extremes)

| Concept | How it is constructed | Relation to the swing pivot |
|---|---|---|
| Pivot high/low (S1) | Local extreme with L/R qualifying bars | Definition |
| Supply/demand zone (refs 07, D1) | Ref 07: box around the pivot candle | **Same event**, different box |
| Order block (refs 06, 10) | Extreme candle between the broken swing and the break | For a bullish break: the lowest candle of the pull-back before the break ≈ the swing-low candle (or its neighbour) |
| Breaker block (ref 10) | An OB that was closed through | Role reversal of Cluster A (see S8) |
| "Liquidity pool" above/below swing (refs 05, 06) | Unswept swing extreme projected forward | The swing price itself |
| Equal highs/lows (ref 06) | Two consecutive swings within tolerance | Two members of Cluster A at the same price |
| Previous day high/low (P1) | Calendar-anchored extreme | **Partially** in Cluster A: PDH is always *some* swing high on 5M, but it is selected by a calendar rule, not by a local-extreme rule — **partially independent** |
| Kernel extremum (X2) | Extreme of smoothed close, mapped to raw high/low | Frequently the same turning point, delayed |

**Rule:** Cluster A contributes **one** vote to STRUCTURE. OB/S&D/breaker/liquidity-pool labels on the same region add no confluence. They may still be useful as **zone-width** definitions (where the edge of the region is) — that is an engineering choice, not evidence.

### Cluster B — "Which way is the trend"

| Concept | Construction | Relation |
|---|---|---|
| HH/HL structure (S3) | Sequence of swing extremes | Base |
| 15M/1H structure (C1/C2) | Same on aggregated bars | **Nested**: HTF swings are a subset of 5M swings |
| EMA20 / EMA200 position and slope (C3/C4) | Smoothed close | Monotone relation with recent net change |
| MACD (C7) | Difference of two EMAs | Same as EMA slope |
| MA slope | Derivative of an MA | Same |
| Kaufman ER / variance ratio (V4) | Net change vs path length; variance scaling | Measures *trendiness* (direction-free) — **different question**: how orderly, not which way |

**Rule:** choose **one** directional trend representation per timeframe. The structural one (swings) is preferred because it is what the setup itself is built from and is non-repainting when used from confirmation. ER/VR belong to VOLATILITY/REGIME, not to trend direction.

### Cluster C — "The breakout candle was strong"

Displacement (K4), range percentile (ref 02 anchors), body % and close location of the breakout bar, "FVG left behind" (D5) — all describe the same bar's range and close. **One** REACTION measurement of the breakout bar is enough.

### Cluster D — "The retest candle rejected"

Close beyond level (T4), close-location value (T5), wick ratio (T5), engulfing (Q4), break of the retest-candle extreme (T6), sweep-and-reclaim on the hit bar (L2): overlapping descriptions of the same 1–2 bars. They are **alternatives to test**, not stackable votes.

### Cluster E — "Participation" (tick volume)

RVOL, volume spike, volume-consensus percentiles, absorption candles, HVN/POC from tick volume, tick-weighted VWAP: all functions of the same tick count, whose relationship with actual traded size in gold is unverified. At most one experimental measurement; never a mandatory condition before it earns it.

### Cluster F — "Time of day" and "volatility level"

On gold, ATR level, session (Asia/London/NY), and "news" windows are strongly related (volatility is highly seasonal intraday). Stratify by **session** and by **ATR regime** jointly before concluding either matters independently.

## 3. Independent evidence families

The families below are chosen so that, *by construction*, each measures a different aspect of the setup. They are not guaranteed to be statistically independent (that must be measured), but they are not algebraic re-statements of each other.

| Family | Question it answers | Belongs here | Does NOT belong here |
|---|---|---|---|
| **STRUCTURE** | Is there a significant, intact, close-confirmed structural break with a meaningful departure? | Locked/clustered level, BOS (close + buffer), fresh cross, level intact, move-away, role reversal, CHOCH/BOS label, test/hold/break record of the zone | OB/S&D/breaker labels on the same region (Cluster A duplicates); EMA trend |
| **HTF CONTEXT** | Is the 5M setup aligned with, against, or neutral to 15M/1H structure? | 15M and 1H swing structure, from confirmed HTF bars only | EMA/MACD (Cluster B duplicates); HTF pivots used as zone sources (those are LOCATION/STRUCTURE inputs) |
| **LOCATION** | Is the zone at a price that other participants independently watch? | PDH/PDL, PWH/PWL, session high/low, round numbers, (candidate) clustered prior levels from other timeframes | 5M pivots themselves (STRUCTURE); Fibonacci (rejected) |
| **REACTION** | Did the retest bar(s) actually reject the zone? | Close beyond level/trigger, close location, adverse-wick fraction, break of hit-bar extreme, max penetration | Anything measured on bars before the retest |
| **LIQUIDITY** | Were obvious resting orders taken before/at the retest, or are unswept pools ahead as targets? | Sweep of a minor swing/equal lows beneath the zone followed by reclaim; unswept swing pools beyond the entry as targets | The zone's own swing (STRUCTURE) |
| **VOLATILITY / REGIME** | Is the environment one where breakout–retest behaves as expected? | ATR regime percentile, compression before the break, efficiency ratio / variance ratio, session/time-of-day | Direction of trend (HTF CONTEXT) |

Non-family inputs:
- **PARTICIPATION (tick volume):** experimental, excluded from the checklist until it earns a place.
- **META/ENGINEERING:** ATR as a unit, clustering tolerances, 1M sequencing, ambiguity handling — tools, not evidence.

## 4. Counting rules for any future checklist (descriptive only)

1. **One vote per family**, maximum. Several items inside a family agreeing do not add votes.
2. A family votes ✓ only on **pre-registered, deterministic** conditions (written in the experiment plan before testing).
3. The checklist is displayed as:

```
STRUCTURE       ✓
HTF CONTEXT     ✓
LOCATION        —
REACTION        ✓
LIQUIDITY       —
VOLATILITY      ✓
Required: 4/6 (descriptive — not a win probability)
```

4. No weights, no percentages, no "strength /10" — unless an out-of-sample calibration (see `10_experiment_plan.md`) later justifies a mapping, and even then it would be shown with its sample size and confidence interval.
5. The required count itself is a parameter and must be tested like any other (and is likely to be overfit if tuned freely).

## 5. How redundancy will be measured (later, with data)

Pre-registered diagnostics for the research strategy:

| Diagnostic | Method | Decision rule |
|---|---|---|
| Zone co-location | For each STRUCTURE zone, record whether an OB/S&D/liquidity-pool object (independently constructed) overlaps it | If overlap > ~80 %, treat the object as a label, not a family |
| Family co-occurrence | Contingency table of family ✓/— across all setups; φ coefficient per pair | |φ| > 0.5 ⇒ the two families are not independent on this data; do not count both |
| Incremental information | For feature F, compare expectancy of (baseline ∧ F) vs (baseline ∧ ¬F) **within** strata of already-accepted features | F must add OOS expectancy with a confidence interval excluding zero, not just in-sample |
| Nested HTF | Share of 1H-aligned setups that are also 15M-aligned | If ≈ all, keep only one HTF timeframe |
| Session vs ATR regime | Two-way table of outcomes | Decide which one carries the effect, not both |

## 6. Conclusions (pre-data)

- **Order blocks, breaker blocks and pivot-derived "supply/demand" boxes are, as constructed in the references, largely re-labellings of swing-extreme regions and role reversal.** They should not be counted as separate evidence. v1.1's "breakout of structure then retest of the broken level" already *is* a breaker retest in SMC vocabulary.
- **EMA20/EMA200/MACD/MA-slope are redundant with structural trend.** v1.1's EMA20 momentum row adds nothing to decisions.
- **Genuinely different information candidates** (to be tested, not assumed): calendar-anchored LOCATION (PDH/PDL/PWH/PWL, session range, round numbers), REACTION quality at the retest, LIQUIDITY sweep context at the retest, and VOLATILITY/REGIME context.
- **v1.1 already contains the strongest STRUCTURE core** among the references (bar-confirmed, frozen parameters, departure requirement). Several popular concepts would add names, not information.
