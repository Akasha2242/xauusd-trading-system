# 06 — Zone Engine Architecture (research design, not an implementation)

## 1. Problem with "one pivot → one level"

v1.1 keeps exactly one resistance and one support. Consequences observed in the audit:

- Everything else the market has shown (older swings, PDH/PDL, broken levels) is invisible to the setup logic; only 5M pivots appear, and only as targets.
- A level is consumed on breakout and **discarded on failure**, although a failed breakout proves the level mattered.
- The level can go stale (no age limit) or ratchet on insignificant pivots.
- There is no record of how a level behaved (tests, holds, breaks), so hypotheses about freshness and degradation cannot even be measured.

## 2. Candidate-zone pipeline

```
raw structural candidates (confirmed only)
      │  5M major pivots · (opt.) 15M/1H pivots · PDH/PDL · PWH/PWL · completed-session H/L · retained broken levels
      ▼
cluster nearby candidates  (frozen ATR tolerance, bounded width)
      ▼
record evidence            (source mask → evidence families; round-number tag)
      ▼
assess freshness           (age since birth, age since last test)
      ▼
track meaningful tests     (episode-based: enter from outside → resolve on close out/through → re-arm after departure)
      ▼
track departure            (max excursion since last resolution, in ATR)
      ▼
track role reversal        (role computed from last confirmed break)
      ▼
maintain / retire zone     (retire on double break, inactivity, or distance eviction)
```

The breakout–retest engine (`07_breakout_retest_architecture.md`) then consumes **zones** instead of single levels. Initially the zone engine should run in **shadow mode**: computed and logged by the research strategy while v1.1 logic still decides signals, so the two can be compared on identical bars.

## 3. Zone object (proposed fields)

| Field | Type | Meaning |
|---|---|---|
| `id` | int | Sequential identifier |
| `top`, `bottom`, `mid` | float | Zone bounds; `mid = (top+bottom)/2` |
| `anchor` | float | The extreme price that defines the zone (e.g. pivot high) — the edge price reacts *to* |
| `widthAtr` | float | Width in ATR, **frozen at birth** |
| `atrBirth` | float | ATR at birth (unit for all later distances of this zone) |
| `birthBar`, `birthTime` | int | Bar/time the zone became **known** (not when the price occurred) |
| `srcBar` | int | Bar where the source price occurred (for drawing only; drawing from here is opt-in) |
| `srcPiv5`, `srcHtf`, `srcPD`, `srcPW`, `srcSess`, `srcBrk` | bool | Which sources merged into the zone |
| `tagRound` | bool | Zone contains or is within tolerance of a round number (confirm-only) |
| `sourceTF` | string | Highest timeframe among sources |
| `nCand` | int | Candidates merged |
| `role` | int | +1 support / −1 resistance — **computed** from last break (or birth side) |
| `lastBreakDir`, `lastBreakBar` | int | Last close-confirmed break (direction, bar) |
| `breaks` | int | Close-confirmed breaks |
| `tests`, `holds`, `absorbed` | int | Resolved test episodes: held, broke (counted in `breaks`), unresolved after TTL (`absorbed`) |
| `testOpen`, `testDir`, `testOpenBar` | bool/int/int | Current open episode |
| `armed` | bool | May a new test open? |
| `lastTestBar` | int | Bar of last resolved test |
| `maxDepartAtr` | float | Maximum excursion away from the zone since the last resolution, in `atrBirth` units |
| `state` | enum | ACTIVE · FLIPPED · RETIRED (see §7) |
| `families` | bool×6 | Which evidence families this zone contributes to (STRUCTURE, LOCATION …) |

All fields are updated **only inside `barstate.isconfirmed`**.

## 4. Candidate sources — deterministic definitions

| Source | Price | When known | Initial band (before clustering) |
|---|---|---|---|
| 5M major pivot high (low) | `high` (`low`) of the pivot bar | R bars after the pivot (`confBar`) | Resistance: `[anchor − w, anchor]`; support: `[anchor, anchor + w]` |
| 15M / 1H pivot (optional) | Requested with `[1]` + `lookahead_on` (confirmed HTF bar) | First chart bar of the HTF bar **after** the pivot's confirming HTF bar | Same form; `w` in chart ATR |
| PDH/PDL | `request.security(sym, "D", high[1]/low[1], lookahead_on)` | First chart bar of the new day (broker day boundary — see open questions) | Same form |
| PWH/PWL | Same pattern on "W" | First bar of the new week | Same form |
| Session high/low | Completed session's extreme (e.g. Asia) | First bar **after** the session closes | Same form |
| Retained broken level | A zone that was close-broken (breakout or failed breakout) | Bar of the break | Keeps its bounds; `role` flips |
| Round number (tag only) | Nearest multiple of a step (e.g. $5 / $10) | Always | Not a zone by itself; sets `tagRound` if within tolerance |

**Band width `w` (to be tested, R5):**
- W-A (baseline-like): fixed `k·ATR` (e.g. 0.25·ATR).
- W-B (wick-to-body): distance from the extreme to the nearer body edge of the source candle, clipped to `[0.10, 0.60]·ATR`.
- W-C (v1.1-compatible): `level − tol … level + buffer + tol` as in the v1.1 entry zone.

## 5. Clustering

- **Merge test:** a new band merges into an existing ACTIVE/FLIPPED zone of either role if the bands **overlap** or the gap between them ≤ `mergeTol = m·atrBirth_existing` (m to be tested, e.g. 0.25–0.5).
- **Bounded union:** merged `top/bottom` = union of bands, **but** if the union would exceed `maxWidth = x·atrBirth` (e.g. 0.8·ATR) the candidate does **not** merge; it becomes a separate zone. (Avoids ref 07's unbounded growth.)
- **Anchor:** for a resistance zone the anchor is the **highest** member extreme; for support the **lowest**. (The edge that was actually defended.) The `mid` is informational.
- **Standing sources** (PDH/PDL etc.) are proposed **once per change**, not every bar (ref 03 lesson: re-proposing standing values inflates candidate counts).
- **Width frozen at birth**; merges may widen the union only within `maxWidth`, never through live ATR changes.

## 6. Test episodes, departure and re-arm (the "five candles = one test" rule)

Deterministic definitions (confirmed bars only):

1. **Initial arming.** A newborn zone is **disarmed**. It arms the first time a confirmed close lies ≥ `reArm·atrBirth` beyond its near edge (e.g. `reArm` = 0.5–1.0). Rationale: the bars that created the pivot are not a "test".
2. **Test opens** when `armed` and the bar's range intersects the zone **and** the previous close was outside the zone. `testDir` = the side price came from (+1 from above → testing support; −1 from below → testing resistance).
3. **Test resolves** on the first confirmed close that leaves the zone:
   - back to the side it came from → **HOLD** (`holds++`, `tests++`);
   - through the far edge by more than the break buffer → **BREAK** (`breaks++`, `tests++`, role flips, `lastBreakDir/Bar` set);
   - still inside after `testTTL` bars → **ABSORBED** (`absorbed++`; *not* a hold, *not* a break).
4. After any resolution: `armed := false`, `maxDepartAtr := 0`.
5. **Re-arm** when a confirmed close lies ≥ `reArm·atrBirth` beyond either edge; `maxDepartAtr` tracks the furthest confirmed close from the zone meanwhile.

Worked example (support zone 2400.0–2401.0, `reArm` = 1·ATR = $3):

| Bar | Low / close | Episode logic | Count |
|---|---|---|---|
| 1 | low 2400.6, close 2402.4 | enters from above → test opens → close back above top → HOLD | tests 1, holds 1, disarmed |
| 2–5 | lows 2400.2–2400.9, closes 2401.4–2402.0 | price hovers, never closes ≥ $3 away → **no new test** | unchanged |
| 6 | close 2404.3 | ≥ $3 above top → **re-armed** | — |
| 9 | low 2400.5, close 2401.6 | new approach from above → test → HOLD | tests 2, holds 2 |

Without re-arm, bars 2–5 would have produced four extra "tests" (ref 03 documents live cases of hundreds of spurious tests on one level).

**Is this conceptually supported?** Yes: a retest is defined by traders as a *return after departure*; B4/B5 measure bounces as separate approaches, not bars in contact. **Empirically supported?** Only indirectly (B4/B5 count approach-level bounces). The specific re-arm distance is a free parameter → tested in a neighbourhood, not tuned to a point.

## 7. Role and lifecycle

- **Role (computed):** if `breaks == 0`, role = birth side (pivot high ⇒ resistance). Otherwise role = support if `lastBreakDir == +1` (broken upward), resistance if −1. Never latched as a permanent "flipped" flag.
- **States:**
  - **ACTIVE** — never broken.
  - **FLIPPED** — broken once; now opposite role (this is the zone a breakout–retest trades).
  - **RETIRED** — any of: (a) broken a second time in the opposite direction (chopped through both ways); (b) no test for `maxIdle` sessions **and** `age > maxAge`; (c) evicted by memory cap (evict the zone with the largest `distanceATR − reach·(families − 1)`, following ref 03's reasoning that neither oldest-first nor weakest-first is safe).
- Descriptive tags shown to the user: `UNTESTED`, `TESTED ×n (held h, broke b)`, `FLIPPED`, age in hours/sessions. **No "strength" number.**

## 8. Level degradation — explicit research

The request was to investigate `FRESH → TESTED ONCE → TESTED TWICE → WEAKENED → BROKEN/RETIRED`.

**Arguments for degradation (folklore / S&D school):** each test fills resting orders at the level; after enough fills the remaining liquidity is exhausted and the level breaks.

**Arguments against (quantitative studies found):**
- Garzarelli et al. 2014 (B4): conditional bounce probability **increases** with previous bounces (equities, very short time scales, snippet-level reading).
- Chung & Bellotti 2021 (B5): levels with more previous bounces are **more** likely to bounce; bounce probability **decays with time** (preprint, snippet-level).
- Osler 2003 (B2): order clustering at salient prices is persistent, which supports memory rather than exhaustion.

**Conclusion:** the degradation state machine is **not supported by the evidence found** and is **partly contradicted** by it. It must not be hard-coded. What is supported is that (i) **tests should be counted as episodes** and (ii) **age** is a plausible decay variable.

**Research design (see `10_experiment_plan.md`, E-TEST and E-AGE):**
- Record `tests`, `holds`, `absorbed`, `breaks`, `age`, `ageSinceLastTest` for every retest zone at the moment of each setup.
- Bucket setup outcomes by test count (0 / 1 / 2 / 3+) and by age tercile; compare expectancy with confidence intervals, OOS.
- Pre-registered competing hypotheses: **H-deg** (expectancy falls with tests), **H-mem** (rises with tests), **H-age** (falls with age), **H-null**. Only a result that survives OOS and a parameter neighbourhood (re-arm 0.5/0.75/1.0 ATR, TTL 10/20/30) may change engine behaviour.

## 9. Integration with the breakout–retest engine

- The engine selects the **nearest ACTIVE zone above** price as the breakout candidate for BUY (nearest below for SELL). Trigger = `top + buffer` (BUY) / `bottom − buffer` (SELL).
- **Validity at breakout time:** the zone must be ACTIVE (not already broken) and the breakout bar must be the **first** confirmed close beyond the trigger (fixes B-02).
- On breakout, the zone becomes FLIPPED; its bounds (± tolerance) are the **entry zone** for the retest.
- On a failed breakout (reclaim), the zone records a break *and* a return; lifecycle rules decide whether it becomes RETIRED (double break) or stays as an important level. It is **not** discarded as in v1.1.
- Targets and invalidation come from the zone set (see `08_targets_invalidation.md`).

## 10. Non-repaint requirements

- Every source value must be **known** at the bar it is used: pivots from `confBar`; HTF values via `[1]` + `lookahead_on`; PD/PW via the same; session extremes only after the session closes.
- Clustering, tests and lifecycle update **only on confirmed bars**; drawings are derived from state (last bar only), with "draw from source bar" as an **opt-in** visual (TradingView recommendation, A1).
- Widths and distances use ATR **frozen** at the relevant event.

## 11. Resource/complexity budget (Pine)

- Memory cap: 40–60 zones (loop cost per confirmed bar is small; drawings only for the nearest 2–3 per side).
- Estimated added complexity vs v1.1: high (new UDT, clustering, episode tracking, lifecycle). This is the main reason the zone engine must first **prove** it beats single-pivot levels (experiment E-ZONE) before replacing them.

## 12. Simplest viable version (if the full engine does not earn its complexity)

Keep v1.1's single-level logic, but (a) add the fixes K3/T7/B-01/B-04, (b) retain broken/failed levels as **targets** and as potential future breakout levels, and (c) record the episode-based test count for measurement only. This "v1.1 + memory" variant is the fallback candidate.
