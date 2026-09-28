# 04 — Concept Matrix

Every candidate concept is recorded with the required fields. Evidence-quality scale:

- **A** — peer-reviewed empirical evidence on a related market/horizon (still not XAUUSD 5M)
- **B** — preprint / credible methodology / official technical documentation
- **C** — reasoned mechanism or practitioner consensus without data
- **D** — marketing / anecdote / none

STATUS values: **KEEP** · **TEST** · **REJECT** · **REDUNDANT** · **NEEDS MORE EVIDENCE**. KEEP is never granted merely because a well-known indicator uses a concept; KEEP here means "already in v1.1 and sound, or a correctness fix".

Families (see `05_redundancy_analysis.md`): **STRUCTURE · HTF CONTEXT · LOCATION · REACTION · LIQUIDITY · VOLATILITY/REGIME**, plus **PARTICIPATION (tick volume)** and **META/ENGINEERING** which are not evidence families.

## Summary table

| ID | Concept | Family | In v1.1 | Status |
|---|---|---|---|---|
| S1 | Confirmed 5M swing pivots | STRUCTURE | YES | KEEP |
| S2 | Minor swings for invalidation | STRUCTURE | YES | KEEP |
| S3 | HH/HL/LH/LL classification | STRUCTURE | PARTIAL (display) | TEST (as filter) |
| S4 | BOS = close beyond locked level + buffer | STRUCTURE | YES | KEEP |
| S5 | CHOCH (first break against structure) | STRUCTURE | NO | TEST (context flag) |
| S6 | Swing vs internal hierarchy | STRUCTURE | PARTIAL | TEST |
| S7 | Level-stability replacement rule | STRUCTURE | YES | KEEP (thresholds under review) |
| S8 | Role reversal of broken structure | STRUCTURE | PARTIAL | KEEP (extend via zone memory: TEST) |
| S9 | Right-side-only swing detection | STRUCTURE | NO | REDUNDANT |
| R1 | Single-pivot level | STRUCTURE | YES | KEEP (as baseline source) |
| R2 | Multi-source clustered zones | STRUCTURE+LOCATION | NO | TEST |
| R3 | Multi-touch / test count | STRUCTURE | NO | TEST |
| R4 | ATR cluster tolerance frozen at birth | META | NO | TEST (with R2) |
| R5 | Zone-width rule | META | PARTIAL | TEST |
| R6 | Freshness / age | STRUCTURE | PARTIAL (targets/inv only) | TEST |
| R7 | Hold/break record (episode-based) | STRUCTURE | NO | TEST |
| R8 | Degradation FRESH→…→RETIRED | STRUCTURE | NO | NEEDS MORE EVIDENCE |
| R9 | Retirement rules | META | NO | TEST |
| R10 | v1.1 reaction zones (cosmetic) | — | YES | REDUNDANT |
| D1 | Supply/demand base–departure zones | STRUCTURE | NO | NEEDS MORE EVIDENCE |
| D2 | Fresh vs mitigated S/D | STRUCTURE | NO | REDUNDANT (with R6/R7) |
| D3 | Order blocks | STRUCTURE | NO | REDUNDANT |
| D4 | Breaker blocks | STRUCTURE | NO | REDUNDANT (with S8) |
| D5 | Fair value gaps | REACTION? | NO | REJECT (for now) |
| D6 | Pivot-candle forced-ATR box | — | NO | REJECT |
| K1 | Close-confirmed breakout with buffer | STRUCTURE | YES | KEEP |
| K2 | Wick breakout as trigger | — | NO | REJECT |
| K3 | Fresh cross + level-intact check | META (fix) | NO | KEEP (correctness fix) |
| K4 | Displacement (breakout-bar quality) | REACTION | NO | TEST |
| K5 | Two-stage breakout confirmation | REACTION | NO | TEST |
| K6 | Extension cap on breakout close | VOLATILITY | NO | TEST |
| K7 | False-breakout / reclaim invalidation | STRUCTURE | YES | KEEP |
| K8 | Failed breakout as its own reversal setup | LIQUIDITY | NO | TEST (separate module, later) |
| T1 | Move-away (distance) before retest | STRUCTURE | YES | KEEP |
| T2 | Time-only departure (N bars) | — | NO | REJECT (as sole rule) |
| T3 | Re-arm distance for repeated tests | META | PARTIAL | KEEP (inside zone engine) |
| T4 | Rejection close beyond broken level | REACTION | YES | KEEP |
| T5 | Rejection quality (CLV, wick, body) | REACTION | NO | TEST |
| T6 | Break of retest-candle extreme | REACTION | NO | TEST |
| T7 | Retest window separate from trade horizon | META (fix) | NO | KEEP (correctness fix) |
| T8 | Multiple retests (1st vs 2nd) | STRUCTURE | PARTIAL | TEST |
| T9 | Maximum penetration / zone failure depth | STRUCTURE | NO | TEST |
| L1 | Equal highs/lows | LIQUIDITY | NO | NEEDS MORE EVIDENCE |
| L2 | Sweep beyond swing + reclaim | LIQUIDITY | PARTIAL | TEST |
| L3 | Unswept swing pools as targets | LIQUIDITY | PARTIAL (pivots as TP) | TEST |
| P1 | Previous day high/low | LOCATION | NO | TEST |
| P2 | Previous week high/low | LOCATION | NO | TEST |
| P3 | Session high/low (e.g. Asia range) | LOCATION | NO | TEST |
| P4 | Range midpoint / premium–discount | LOCATION | NO | NEEDS MORE EVIDENCE |
| P5 | Round numbers | LOCATION | NO | TEST (confirm-only) |
| P6 | Fibonacci retracements | LOCATION | NO | REJECT |
| P7 | Classic / Camarilla floor pivots | LOCATION | NO | REDUNDANT (derived from P1 + close) |
| C1 | 1H structure | HTF CONTEXT | YES (display) | TEST (as filter) |
| C2 | 15M structure | HTF CONTEXT | YES (display) | TEST |
| C3 | EMA20 momentum | HTF CONTEXT | YES (display) | REDUNDANT |
| C4 | EMA200 trend | HTF CONTEXT | NO | REDUNDANT (with C1) |
| C5 | Session VWAP | LOCATION | NO | NEEDS MORE EVIDENCE |
| C6 | Anchored VWAP | LOCATION | NO | REJECT (for now) |
| C7 | MACD / MA slope | HTF CONTEXT | NO | REDUNDANT |
| V1 | ATR as unit/buffer | VOLATILITY | YES | KEEP |
| V2 | ATR regime percentile | VOLATILITY | NO | TEST |
| V3 | Compression before breakout | VOLATILITY | NO | TEST |
| V4 | Efficiency ratio / variance ratio regime | VOLATILITY | NO | TEST |
| V5 | Session / time-of-day filter | VOLATILITY | NO | TEST |
| V6 | News blackout | VOLATILITY | NO | NEEDS MORE EVIDENCE |
| Q4 | Engulfing pattern | REACTION | NO | REDUNDANT (with T5/T6) |
| U1 | Relative tick volume / spikes | PARTICIPATION | display only | NEEDS MORE EVIDENCE |
| U2 | Volume profile / HVN from tick volume | PARTICIPATION | NO | REJECT (for now) |
| U3 | COMEX GC futures volume as proxy | PARTICIPATION | NO | NEEDS MORE EVIDENCE |
| X1 | RSI divergence | REACTION/momentum | NO | NEEDS MORE EVIDENCE |
| X2 | Kernel-smoothed extrema (Nadaraya–Watson) | STRUCTURE | NO | NEEDS MORE EVIDENCE |
| M1 | Descriptive family checklist (n/6) | META | NO | TEST (display only) |
| M2 | Weighted 0–10 score / "probability" | META | NO | REJECT |
| M3 | Outcome calibration vs control | META | NO | KEEP (research strategy only) |
| M4 | Intrabar ambiguity handling | META | YES | KEEP |
| M5 | Optional 1M sequencing | META | YES | KEEP (optional) |
| M6 | Manual risk-sizing panel | META | YES | KEEP (with fixes) |

---

## Detailed entries

### S1 — Confirmed 5M swing pivots
- **Family:** STRUCTURE · **Sources:** v1.1; refs 01–07, 10; A1 (plotting-in-the-past)
- **Description:** `ta.pivothigh/low(L, R)`; pivot known R bars after it occurred.
- **Existing in v1.1:** YES (3/3) · **Overlap with:** R1, D3, D4, L1, L3, S9
- **Hypothesis:** Swing extremes mark prices where order flow reversed and where resting orders accumulate.
- **Why it may help:** Objective, deterministic, non-repainting when used from `confBar`.
- **Why it may fail:** Too many insignificant pivots in chop; lag of R bars.
- **Repaint risk:** None if used from the confirmation bar; visual risk if drawn at the pivot bar.
- **Complexity:** Low · **Evidence:** B (B1, B5 use swing-type levels) · **STATUS: KEEP**

### S2 — Minor swings for invalidation
- **Family:** STRUCTURE · **Sources:** v1.1 · **In v1.1:** YES · **Overlap:** S1, S6
- **Hypothesis:** The origin of the breakout leg is the structural point whose loss negates the thesis.
- **May help:** Stop at structure rather than arbitrary ATR.
- **May fail:** "Most recent intact minor low" ≠ "breakout-leg origin"; can be inside the zone (B-04).
- **Repaint:** None · **Complexity:** Low · **Evidence:** C · **STATUS: KEEP** (selection rule to be tested, see `08_targets_invalidation.md`)

### S3 — HH/HL/LH/LL classification
- **Family:** STRUCTURE · **Sources:** v1.1 dashboard, refs 05, 06
- **In v1.1:** PARTIAL (display) · **Overlap:** C1, C2, S5
- **Hypothesis:** Breakouts aligned with 5M swing structure succeed more often.
- **May help:** Cheap trend context. **May fail:** Highly correlated with the breakout itself (a BUY breakout often *creates* an HH).
- **Repaint:** Dashboard version uses live close (display only) · **Complexity:** Low · **Evidence:** C · **STATUS: TEST** (filter), expect redundancy with the breakout event.

### S4 — BOS: completed close beyond locked level + buffer
- **Family:** STRUCTURE · **Sources:** v1.1, refs 05, 06 · **In v1.1:** YES · **Overlap:** K1
- **Hypothesis:** Close-confirmed breaks of significant structure precede continuation (B2/B3 order-clustering mechanism).
- **May fail:** False breakouts; late confirmation.
- **Repaint:** None when bar-confirmed · **Complexity:** Low · **Evidence:** A/B (mechanism B2, B3; B6/B7 caution) · **STATUS: KEEP**

### S5 — CHOCH
- **Family:** STRUCTURE · **Sources:** refs 05, 06 · **In v1.1:** NO · **Overlap:** S3, S4, C1
- **Description:** First close-confirmed break against the prevailing swing trend.
- **Hypothesis:** Breakouts that are CHOCH (counter-trend) behave differently from BOS (with-trend).
- **May help:** Splits results by context without adding a filter.
- **May fail:** Depends on trend-state initialisation and swing length; small samples.
- **Repaint:** None if bar-confirmed · **Complexity:** Low · **Evidence:** D (no study found) · **STATUS: TEST** as a *label for stratifying results*, not as a gate.

### S6 — Swing vs internal hierarchy
- **Sources:** refs 05, 06 · **In v1.1:** PARTIAL (major 3/3 vs minor 2/2) · **Overlap:** S1, S2
- **Hypothesis:** Only breaks of higher-order swings deserve setups; internal swings serve invalidation.
- **May fail:** Longer swings = more lag and fewer setups.
- **Repaint:** None · **Complexity:** Medium · **Evidence:** C · **STATUS: TEST** (e.g. 3/3 vs 5/5 vs amplitude-qualified pivots).

### S7 — Level-stability replacement rule
- **Sources:** v1.1 · **In v1.1:** YES · **Overlap:** R2 (clustering solves the same problem differently)
- **Hypothesis:** Locking a level until a significant alternative appears reduces noise triggers.
- **May fail:** Any higher pivot still replaces (ratchet); no age limit.
- **Repaint:** None · **Complexity:** Low · **Evidence:** C · **STATUS: KEEP** in baseline; superseded if R2 wins.

### S8 — Role reversal (S↔R flip)
- **Sources:** v1.1 (retest of broken level), refs 01, 03, 08, 10; C9 · **In v1.1:** PARTIAL
- **Hypothesis:** A broken level is revisited from the other side and reacts (the breakout-retest thesis itself).
- **May help:** Core of the v1.1 setup; zone memory would let *older* broken levels act as later retest zones/targets.
- **May fail:** Flip labels can be applied to everything (ref 03 comment); latched flags go stale.
- **Repaint:** None if role is **computed** from the last confirmed break, not latched · **Complexity:** Medium · **Evidence:** C (B2 mechanism partially) · **STATUS: KEEP** (as in v1.1); zone-memory extension **TEST**.

### S9 — Right-side-only swing detection (ref 06/10 "leg")
- **In v1.1:** NO · **Overlap:** S1 · **Why rejected:** no evidence it improves on symmetric pivots; changes definition without testable benefit; licence-restricted source. · **Evidence:** D · **STATUS: REDUNDANT**

### R1 — Single-pivot level
- **In v1.1:** YES · **Overlap:** S1 · **STATUS: KEEP** as baseline candidate source (every zone-engine experiment compares against it).

### R2 — Multi-source clustered zones
- **Family:** STRUCTURE + LOCATION · **Sources:** refs 02, 03; B1 (dealer levels are often composites) · **In v1.1:** NO
- **Overlap:** R1, P1–P5, S1
- **Description:** Candidate prices from pivots, prior-period H/L, session H/L, (optionally) HTF pivots; merge within an ATR tolerance frozen at birth; incremental-mean centre or member-span edges.
- **Hypothesis:** Prices identified by several *independent* sources react more reliably than single pivots.
- **May help:** Fewer, more meaningful zones; natural targets.
- **May fail:** Correlated sources inflate "agreement"; clustering parameters add degrees of freedom; a stale cluster can be sticky.
- **Repaint:** None if all sources are confirmed values and clustering happens on confirmed bars.
- **Complexity:** High · **Evidence:** C (ref 03 itself says confluence is unproven and builds a test for it) · **STATUS: TEST**

### R3 — Multi-touch levels (test count)
- **Sources:** refs 03, 07; B4, B5 · **In v1.1:** NO · **Overlap:** R7, R8
- **Hypothesis (two competing):** H-mem: more prior bounces ⇒ more likely to bounce (B4, B5). H-deg: more tests ⇒ weaker (folklore, ref 07).
- **Repaint:** None if episode-based on confirmed bars · **Complexity:** Medium · **Evidence:** A/B for H-mem (different market/time scale), D for H-deg · **STATUS: TEST** (both directions).

### R4 — ATR cluster tolerance frozen at birth
- **Sources:** ref 03 · **In v1.1:** NO · **Hypothesis:** A zone whose width breathes with live ATR effectively repaints its boundaries. · **Complexity:** Low · **Evidence:** C · **STATUS: TEST** (adopted automatically if R2 is adopted).

### R5 — Zone-width rule
- **Sources:** v1.1 (tol around level/trigger), ref 03 (ATR half-width), ref 08 (wick-to-body), ref 07 (forced ATR) · **In v1.1:** PARTIAL
- **Hypothesis:** A zone should span the region where reactions actually occur (wick-to-body of the source candle, clipped to [0.1, 0.6]·ATR).
- **May fail:** Wider zones = more touches but worse entry price; narrower = missed retests.
- **Complexity:** Low · **Evidence:** D · **STATUS: TEST**

### R6 — Freshness / age
- **Sources:** v1.1 (target/invalidation age), B5 (decay over time), refs 02, 07 · **In v1.1:** PARTIAL
- **Hypothesis:** Bounce probability decays with age (B5).
- **Complexity:** Low · **Evidence:** B (B5, preprint, snippet) · **STATUS: TEST**

### R7 — Hold/break record (episode-based)
- **Sources:** ref 03 · **In v1.1:** NO
- **Description:** A test opens when price enters from outside while armed; resolves on a close out (held) or through (broke); unresolved after TTL = neither; re-arm after moving ≥ k·ATR clear.
- **Hypothesis:** Zone history carries information and is needed to evaluate R3/R8 at all.
- **May fail:** Parameters (TTL, re-arm) change counts.
- **Repaint:** None on confirmed bars · **Complexity:** Medium · **Evidence:** C (design), B4/B5 support measuring it · **STATUS: TEST** (record first; use as filter only if it earns it).

### R8 — Level degradation state machine
- **Sources:** folklore, ref 07; contradicted by B4/B5 · **In v1.1:** NO
- **Why needs evidence:** The only quantitative evidence found points the *other* way (more bounces ⇒ stronger; weakening comes from **age**). See `06_zone_architecture.md` §Degradation. · **STATUS: NEEDS MORE EVIDENCE**

### R9 — Retirement rules
- **Sources:** ref 03 (distance-based eviction), v1.1 (consumed on use), refs 07/08 (broken ⇒ historic) · **Hypothesis:** Retire zones that are (a) broken twice in opposite directions, (b) older than N sessions without a test, or (c) far from price when memory is full. · **Complexity:** Low · **Evidence:** C · **STATUS: TEST**

### R10 — v1.1 reaction zones
- Drawn, never used by the engine (01 §20). · **STATUS: REDUNDANT** — replace by real zone objects or remove.

### D1 — Supply/demand base–departure zones
- **Sources:** practitioner literature; ref 07 name only (no real S/D logic); ref 08 (1–2 candle base) · **In v1.1:** NO · **Overlap:** S1, D3, R5
- **Description:** Zone = small-range base candles; departure = strong range expansion away from the base.
- **May help:** Could define *zone width* better than a pivot price.
- **May fail:** Base/departure thresholds are subjective; overlaps heavily with swing extremes.
- **Complexity:** Medium · **Evidence:** D · **STATUS: NEEDS MORE EVIDENCE** (only as a zone-width variant within R5).

### D2 — Fresh vs mitigated S/D
- Equivalent to R6/R7 with a single-test rule. · **STATUS: REDUNDANT**

### D3 — Order blocks
- **Sources:** refs 06, 10 (licence-restricted, concepts only); C6 · **Overlap:** S1 (the OB candle is, in both reference definitions, the extreme candle between the broken swing and the break — usually the swing-low candle before a bullish break), D1, R5
- **Hypothesis:** The last opposite candle before displacement marks institutional orders.
- **May fail:** Adds a new name to a swing-extreme region; no independent evidence.
- **Repaint:** Reference versions unconfirmed intrabar; drawn in the past · **Complexity:** Medium · **Evidence:** D · **STATUS: REDUNDANT** (may reappear only as a zone-width variant of a swing zone).

### D4 — Breaker blocks
- A failed OB that flips role = S8 applied to D3. · **STATUS: REDUNDANT**

### D5 — Fair value gaps
- **Sources:** ref 06 (HTF version has a documented future-leak pattern) · **Hypothesis:** Price revisits three-bar gaps. · **May fail:** On 5M gold, gaps are frequent and tiny; no evidence; adds a new zone type unrelated to the breakout–retest thesis. · **Evidence:** D · **STATUS: REJECT (for now)**

### D6 — Pivot-candle box forced to 1·ATR (ref 07)
- Can exclude the pivot extreme itself; union merges grow unbounded. · **STATUS: REJECT**

### K1 — Close-confirmed breakout with buffer
- = S4 · **STATUS: KEEP**

### K2 — Wick breakout as trigger
- **Sources:** refs 01, 05 options · **Why rejected:** wicks through obvious levels are exactly the stop-run behaviour (B3) that the close filter exists to screen out; a wick beyond a level is information for LIQUIDITY (L2), not a trigger. · **STATUS: REJECT**

### K3 — Fresh cross + level-intact requirement
- **Sources:** baseline bug B-02 · **Hypothesis:** A breakout is only valid on the bar that first closes beyond an intact trigger. · **Evidence:** logical correctness · **STATUS: KEEP (fix)**

### K4 — Displacement
- **Family:** REACTION (of the breakout bar) · **Sources:** SMC vocabulary, refs 02 (range percentile), 04 (range/ATR gates) · **Description:** breakout candle body ≥ x·ATR or range percentile ≥ p, close in the outer third.
- **Hypothesis:** Energetic breaks (stop cascades, B3) continue more often than drifting closes.
- **May fail:** Big breakout candles leave the zone far behind (fewer retests); overlaps with K6.
- **Repaint:** None on confirmed bar · **Complexity:** Low · **Evidence:** C (B3 mechanism) · **STATUS: TEST**

### K5 — Two-stage confirmation
- Require a second consecutive close beyond the trigger. · **May help:** fewer false breakouts. · **May fail:** later entries, fewer retests (price already departed). · **Evidence:** D · **STATUS: TEST**

### K6 — Extension cap
- Reject breakouts whose close is > k·ATR beyond the trigger (the move is already "missed"). · **Evidence:** D · **STATUS: TEST**

### K7 — False-breakout / reclaim invalidation
- v1.1 close back through level by > reclaim tolerance. · **Evidence:** C · **STATUS: KEEP**

### K8 — Failed breakout as its own reversal setup
- **Sources:** ref 04 (sweep & reclaim), B3 · **Overlap:** L2, K7
- **Hypothesis:** A close back inside after a close-confirmed breakout (or after a wick sweep) is tradeable in the opposite direction.
- **May fail:** Doubles the system scope; must not contaminate the breakout–retest statistics.
- **Complexity:** Medium · **Evidence:** C/D · **STATUS: TEST** later, as a separate module with separate statistics.

### T1 — Move-away (distance) before retest
- **Sources:** v1.1; ref 03 re-arm · **Evidence:** C · **STATUS: KEEP**; distance parameter under test (E-MOVE).

### T2 — Time-only departure
- **Sources:** ref 01 · **Why rejected as sole rule:** price can sit in the zone for N bars and "retest"; distance captures departure, time does not. May be *combined* with T1 as a minimum-bars rule. · **STATUS: REJECT (as sole rule)**

### T3 — Re-arm distance for repeated tests
- **Sources:** ref 03 · **STATUS: KEEP** inside the zone engine (it is the only defensible way to count tests).

### T4 — Rejection close beyond broken level
- v1.1 default · **STATUS: KEEP** (baseline)

### T5 — Rejection quality
- **Family:** REACTION · **Sources:** refs 04, 06 (wick filters), practitioner candle analysis
- **Description:** close-location value `CLV = (close − low)/(high − low)` for BUY ≥ c; adverse-wick fraction ≥ w; close beyond trigger (not just level).
- **Hypothesis:** Stronger rejections precede follow-through.
- **May fail:** Filters cut sample size; thresholds overfit easily.
- **Repaint:** None · **Complexity:** Low · **Evidence:** D · **STATUS: TEST** (one variant at a time).

### T6 — Break of retest-candle extreme
- **Sources:** ref 01 · **Description:** after a ZONE HIT, confirm when a later close exceeds the hit candle's high (BUY) within k bars.
- **Evidence:** D · **STATUS: TEST**

### T7 — Retest window separate from trade horizon
- **Sources:** baseline bug B-03 · **STATUS: KEEP (fix)**: expiry applies to *waiting for a retest*; after RTC a separate max-hold horizon applies and is scored (not silently dropped).

### T8 — Multiple retests
- **Hypothesis:** First retest after a breakout differs from second (literature suggests more bounces ⇒ stronger; folklore the opposite). · **STATUS: TEST** (record retest ordinal and stratify results).

### T9 — Maximum penetration / zone failure depth
- **Description:** a hit whose wick penetrates beyond `level − p·ATR` is not a retest but a failure/sweep. · **Evidence:** D · **STATUS: TEST**

### L1 — Equal highs/lows
- **Sources:** ref 06 (concept) · **Hypothesis:** Equal extremes concentrate stop orders (B3 mechanism) → targets or sweep locations. · **May fail:** "Equal" tolerance arbitrary; relies on pivot tie behaviour (unverified). · **Evidence:** C · **STATUS: NEEDS MORE EVIDENCE** (use first as a descriptive tag on targets).

### L2 — Sweep beyond swing + reclaim
- **Sources:** ref 04 (concept), ref 05 (wick removes liquidity), B3 · **In v1.1:** PARTIAL (reclaim invalidation; a zone hit with deep wick then reclaim) · **Overlap:** K8, T9, REACTION family
- **Hypothesis:** A wick beyond an obvious swing that closes back inside marks exhausted stops; as a *context* for a retest (hit bar sweeps the minor low under the zone, then closes back above the level) it may improve RTC quality.
- **May fail:** Hindsight-friendly; sweep definition sensitive to thresholds.
- **Repaint:** None on confirmed bars · **Complexity:** Medium · **Evidence:** C · **STATUS: TEST**

### L3 — Unswept swing pools as targets
- **Sources:** ref 05 (resting liquidity lines), v1.1 (intact pivots as TP) · **Hypothesis:** Unswept (not wicked-through) swing extremes attract price. v1.1 uses "not closed through"; a stricter "not wicked through" is the liquidity variant. · **Evidence:** C · **STATUS: TEST** (target experiment E-TGT).

### P1 / P2 — Previous day / week high & low
- **Family:** LOCATION · **Sources:** refs 02, 03, 06; C9; B2/B3 mechanism · **In v1.1:** NO · **Overlap:** S1 (often coincide with swings), R2
- **Hypothesis:** Widely watched reference prices concentrate orders; as zone sources and targets they add information not in 5M pivots (they are calendar-anchored).
- **May fail:** Day boundary choice (broker server time vs New York 17:00) changes the level; CFD session definitions vary.
- **Repaint:** Must use `request.security(..., "D", high[1], lookahead_on)` (documented non-repainting pattern). The refs 02/03 pattern (`high[1]` with `lookahead_off`) is non-leaking but **historically one period staler than live** (A2).
- **Complexity:** Low · **Evidence:** C · **STATUS: TEST**

### P3 — Session high/low (Asia range, London open range)
- **Sources:** C7, C8, B16 · **Hypothesis:** Gold's Asia range is frequently used as a reference for London/NY breakouts. · **May fail:** Session definitions are arbitrary; highly correlated with V5. · **Evidence:** C/D · **STATUS: TEST**

### P4 — Range midpoint / premium–discount
- **Sources:** ref 06 (5 % bands) · **Hypothesis:** Buying breakouts from the lower half of a 1H/4H range differs from buying at the top. · **May fail:** Arbitrary range anchor; redundant with P1/C1. · **Evidence:** D · **STATUS: NEEDS MORE EVIDENCE** (the 5 %/2.5 % constants are REJECTED).

### P5 — Round numbers
- **Sources:** B2, B3, B14 (gold-specific clustering), ref 03 · **Hypothesis:** $5 / $10 / $50 increments on gold act as order-clustering locations: take-profits at, stops just beyond. · **May help:** Independent (arithmetical) location family. · **May fail:** Step choice; almost every 5M level is within a few dollars of some $5 line. · **Repaint:** None · **Complexity:** Low · **Evidence:** A (FX), A-/B (gold clustering, old) · **STATUS: TEST** (confirm-only tag; not a zone source by itself).

### P6 — Fibonacci retracements
- **Why rejected:** many degrees of freedom (anchor selection, ratio set), no evidence found, high hindsight risk. · **STATUS: REJECT**

### P7 — Classic/Camarilla floor pivots
- Deterministic functions of PDH/PDL/PDC → information subset of P1 + prior close. · **STATUS: REDUNDANT**

### C1 / C2 — 1H / 15M structure
- **Family:** HTF CONTEXT · **Sources:** v1.1 (display), refs 02, 03 · **In v1.1:** YES (display only)
- **Hypothesis:** With-HTF-structure breakouts succeed more often; counter-HTF breakouts fail more often.
- **May fail:** HTF structure lags; nested with 5M structure (correlated); filters halve sample size.
- **Repaint:** v1.1 implementation is correct (`[1]` + `lookahead_on`) · **Complexity:** Low · **Evidence:** D (no study found) · **STATUS: TEST** (options A–D in `11_candidate_v2_architecture.md`).

### C3 / C4 / C7 — EMA20, EMA200, MACD, MA slope
- All are smoothed functions of the same close series and encode trend direction/speed already represented by structure (S3) and HTF structure (C1). · **STATUS: REDUNDANT** (keep at most one trend representation; the structural one is more transparent and aligned with the thesis).

### C5 — Session VWAP
- **Why needs evidence:** On OANDA XAUUSD the weights are tick counts, not traded size; a "VWAP" is then a tick-weighted average price. Whether it behaves like exchange VWAP is unverified. · **STATUS: NEEDS MORE EVIDENCE**

### C6 — Anchored VWAP
- Anchor choice adds degrees of freedom; tick-volume weights (as C5). · **STATUS: REJECT (for now)**

### V1 — ATR as unit/buffer
- **STATUS: KEEP** (normaliser; freeze at event time)

### V2 — ATR regime percentile
- **Hypothesis:** Breakout–retest works differently in low vs high volatility regimes (B19 volatility clustering). · **Evidence:** C · **STATUS: TEST** (stratify first; filter only if a stable difference appears OOS).

### V3 — Compression before breakout
- **Hypothesis:** Breakouts out of compressed ranges expand (magnitude, B19), not necessarily in the breakout direction. · **Evidence:** C · **STATUS: TEST**

### V4 — Efficiency ratio / variance ratio regime
- **Sources:** ref 02, B17, B18 · **Hypothesis:** Trending regime (ER high, VR > 1) favours breakout–retest; ranging regime favours fading. · **May fail:** Window choices; regime lag. · **Evidence:** B (as a diagnostic), D (as a filter) · **STATUS: TEST**

### V5 — Session / time-of-day filter
- **Sources:** B13 (intraday time structure, equities), B16, C7 · **Hypothesis:** Setups during London / London–NY overlap differ from Asia. · **Evidence:** C · **STATUS: TEST** (stratification first).

### V6 — News blackout
- Pine cannot reliably read an economic calendar; user-maintained blackout windows are possible but manual. · **STATUS: NEEDS MORE EVIDENCE** (see open questions).

### Q4 — Engulfing
- A specific configuration of body/close-location; covered by T5/T6. · **STATUS: REDUNDANT**

### U1 — Relative tick volume / spikes
- **Sources:** refs 02, 03; C1 · **Why needs evidence:** tick volume counts quote updates; its link to participation on a CFD feed is unverified for gold; the positive-correlation claims are broker-affiliated and FX-only; the effect on setup outcomes is unknown. · **Evidence:** D · **STATUS: NEEDS MORE EVIDENCE** (lowest-priority experiment, E-VOL).

### U2 — Volume profile / HVN from tick volume
- Heavy computation, tick-volume weights, many parameters. · **STATUS: REJECT (for now)**

### U3 — COMEX GC volume as proxy
- Cross-symbol request is possible (`request.security("COMEX:GC1!", ...)`), but contract rolls, session mismatch and a different price (futures basis) complicate it. · **STATUS: NEEDS MORE EVIDENCE**

### X1 — RSI divergence
- **Sources:** C10 · **Why needs evidence:** divergence definitions usually require a confirmed second swing (lag) and are easy to define with hindsight; evidence is mixed. · **STATUS: NEEDS MORE EVIDENCE** (not in the first experiment wave).

### X2 — Kernel-smoothed extrema
- **Sources:** ref 03 (Lo–Mamaysky–Wang style, B8) · **Hypothesis:** Smoothed turning points are a partially independent structure source. · **May fail:** Lag = half-window (16 bars ≈ 80 min on 5M); overlap with pivots likely high. · **Evidence:** B (B8, daily stocks) · **STATUS: NEEDS MORE EVIDENCE**

### M1 — Descriptive family checklist
- Six ✓/— rows with "required n/6"; **descriptive, not a probability**. · **STATUS: TEST** (display; becomes a gate only if a specific family earns it).

### M2 — Weighted 0–10 score / "probability" / "quality %"
- **Sources:** refs 02, 04, 07 · **Why rejected:** uncalibrated weights presented as strength or confidence; violates RESEARCH_RULES. · **STATUS: REJECT**

### M3 — Outcome calibration vs control
- **Sources:** refs 02, 03; B9, B11 · Belongs in the research **strategy**, not the live indicator (unless calibrated OOS). · **STATUS: KEEP** (research tooling).

### M4 / M5 — Intrabar ambiguity handling / 1M sequencing
- v1.1 is better than references here. · **STATUS: KEEP** (M5 optional; stratify statistics by 1M availability).

### M6 — Manual risk-sizing panel
- **STATUS: KEEP** with fixes (B-05: model the exit that the engine actually uses; include spread consistently).
