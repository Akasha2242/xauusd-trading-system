# 07 — Breakout / Retest State Machine

## 1. Current v1.1 sequence

```
REACTION AREA (cosmetic)
  → TRIGGER (level ± frozen buffer)
  → COMPLETED 5M BREAKOUT (close beyond trigger)
  → MOVE AWAY (extreme reaches zone edge + move distance; close-only on the breakout bar)
  → RETEST READY (adverse extreme within proximity of the zone; informational)
  → ZONE HIT (adverse extreme touches the zone after move-away)
  → COMPLETED 5M REJECTION (close beyond the broken level on a zone-touching bar)
  → RETEST CONFIRMED
side exits: INVALIDATED (close beyond invalidation / reclaim), EXPIRED (36 bars from breakout),
            NOT CHASED (TP1 reached before retest/confirmation), UNKNOWN ORDER (conservative)
```

## 2. Comparison with references and external research

| Stage | v1.1 | Ref 01 | Ref 03 | Ref 04 | Refs 05/06/10 | External |
|---|---|---|---|---|---|---|
| Breakout definition | Close beyond level + frozen buffer, bar-confirmed | Close/wick crossover of a thin box (unconfirmed by default) | Break recorded as info only | — (sweep, the opposite event) | Close crossover of latest swing (unconfirmed intrabar) | Close-confirmed breaks of clustered-order levels accelerate (Osler 2003/2005) |
| Departure | Distance (0.25·ATR beyond zone edge) | Time (≥ 2 bars) | Distance re-arm (1·ATR) | — | — | — |
| Retest zone | `[level − tol, trig + tol]` | Pivot-to-neighbour box | Level ± 0.25·ATR frozen | — | OB/breaker box | — |
| Retest confirmation | Close beyond broken level on a touching bar | Close beyond the retest candle's extreme within 2 bars | Close back out of the zone (held) | Close beyond sweep candle mid, body direction | — | No evidence found for any specific rejection rule |
| Invalidation | Close beyond recent minor swing or reclaim beyond tolerance | None | Stop = level extreme ± 0.3·ATR | ATR stop | Mitigation = close/wick beyond OB | — |
| Expiry | 36 bars from breakout | 2-bar retest limiter | Test TTL 20 bars | Confirmation window 2 bars | — | — |
| Ambiguity | Explicit unknown + optional 1M | none | stop-first | stop-first | candle colour | TradingView emulator assumes a path (A3) |

**Assessment:** v1.1's sequence is **more defensible than any reference** on confirmation timing, departure and ambiguity. The references add three useful ideas: (1) episode/re-arm logic (ref 03) for *repeated* retests, (2) break-of-retest-candle confirmation (ref 01) as an alternative rejection rule, (3) sweep-and-reclaim (ref 04) as context at the hit bar. **Preserve the sequence; fix the bugs; test the alternatives one at a time.**

## 3. Proposed v2 state machine (hypothesis for experimentation)

```
WAIT ──(no valid zone / rebuilding / disabled)──────────────────────────────┐
  │                                                                          │
  ├─ RANGE (descriptive: between nearest support & resistance, width ≤ k·ATR)│
  │                                                                          │
  ├─ ARMED (descriptive, with hysteresis: enter ≤ a·ATR, leave > 1.5·a·ATR)  │
  │                                                                          │
  ▼ fresh completed close beyond an ACTIVE zone's trigger (K1+K3)            │
BREAKOUT CONFIRMED ── room check: nearest valid target beyond away level? ─no─► WAIT ("NO ROOM")
  │  (freeze: entry zone, reclaim, move distance, invalidation, targets)     │
  ▼ extreme reaches away level (close-only on breakout bar)                  │
DEPARTED (MOVED AWAY)                                                        │
  ▼ adverse extreme within proximity                                         │
RETEST READY (informational)                                                 │
  ▼ touch after departure (ambiguity → not counted)                          │
ZONE HIT ── penetration > T9 limit? ──yes──► INVALIDATED ("zone failed")     │
  ▼ completed rejection (T4 baseline; T5/T6 variants)                        │
RETEST CONFIRMED ── reference entry = rejection close                        │
  ▼                                                                          │
MANAGING (indicator reference only; separate max-hold horizon)               │
  ├─ FINAL TARGET REACHED                                                    │
  ├─ INVALIDATED (thesis failed)                                             │
  ├─ HORIZON ENDED (scored mark-to-market in research; shown as "time exit") │
  └─ AMBIGUOUS (target & invalidation same bar, order unknown → scored        │
     pessimistically in research, shown as UNKNOWN in the indicator)         │
side exits before RTC: EXPIRED (no retest within window) · NOT CHASED (target│
reached before RTC) · FALSE BREAKOUT (reclaim) ──────────────────────────────┘
```

All transitions are evaluated on **completed 5M bars only**. WAIT/NO-ROOM/EXPIRED are first-class outcomes, displayed with their reason.

## 4. Parameter-by-parameter evaluation (hypotheses, not optimised values)

### 4.1 Breakout buffer
- **Current:** $0.50 fixed (or 0.1·ATR), frozen at level lock.
- **Issue:** fixed USD is regime-blind on gold (5M ATR varies several-fold between Asia and NY).
- **Hypotheses to test (E-BUF):** 0.05 / 0.10 / 0.20 ·ATR, frozen at the moment the zone/level is locked. Measure false-breakout rate and retest rate, not only expectancy.
- **Preserve:** completed close; freeze at lock.

### 4.2 Fresh cross and level validity (fix)
- Breakout valid only if `close[1]` was on the near side of the trigger and the zone/level had no earlier close beyond the trigger since it was locked (K3, fixes B-02).

### 4.3 Move-away distance
- **Current:** 0.25·ATR beyond the entry-zone edge (ATR mode default), frozen at confirmation.
- **Issues:** small relative to typical 5M gold noise; interacts with TP1 placement (B-01).
- **Hypotheses (E-MOVE):** 0.25 / 0.5 / 1.0 ·ATR measured **from the zone edge**; alternative: from the breakout close. Record `maxDepartAtr` for every setup so the distribution of actual departures is known before choosing.
- **Room rule (fix):** the first valid target must lie beyond the away level; otherwise the setup is logged as `NO ROOM` and not armed for a retest (it would be un-retestable by construction).

### 4.4 Retest zone definition
- **Current:** `[level − tol, trigger + tol]`, tol $1 / 0.15·ATR.
- **Alternatives (E-ZW):** W-A fixed ATR band around the level; W-B wick-to-body of the source candle (ref 08 idea); W-C current. Wider zones increase hit rate and worsen average entry.

### 4.5 Reclaim tolerance / false-breakout rule
- **Current:** close back through the level by > $1 / 0.2·ATR.
- **Issue:** equals the zone tolerance in USD mode but not in ATR modes → the two concepts drift apart.
- **Hypothesis:** define **one** "zone failure" threshold = entry-zone far edge + small buffer, close-based. Test vs current (E-RECL).

### 4.6 Rejection definition
- **Baseline (T4):** close beyond the broken level on a bar that touches the zone.
- **Variants (one at a time, E-REJ):**
  - E-REJ-A: close beyond **trigger** (not just level).
  - E-REJ-B: break of the hit-bar's extreme within k ≤ 3 bars (ref 01 idea).
  - E-REJ-C: close-location value ≥ 0.6 (BUY) on the rejection bar.
  - E-REJ-D: adverse wick ≥ 40 % of range on the rejection bar.
  - E-REJ-E: TOUCH ONLY (already in v1.1) — expected to be worse; included as a lower bound.
- **Warning:** each variant reduces sample size; accept only if OOS expectancy improves with a confidence interval, not just win rate.

### 4.7 Maximum penetration (T9)
- **Hypothesis:** a hit whose wick penetrates beyond `level − p·ATR` (BUY) is a failure/sweep, not a retest. Competing hypothesis (L2): deep sweep + reclaim is *better*. Test both directions (E-PEN, E-SWEEP).

### 4.8 Expiry (fix + test)
- **Split:** `retestWindow` (bars from breakout within which ZONE HIT must occur; current 36) and `maxHold` (bars after RTC for the outcome; separate). Expiry after RTC must never silently drop the observation (fixes B-03).
- **Hypotheses (E-EXP):** retest window 12 / 24 / 36 / 48 bars (1–4 h).

### 4.9 Multiple retests
- **Current:** one hit; later re-touches can confirm while waiting.
- **Hypothesis (E-MULTI):** allow a second, separately armed retest (episode re-arm after departure) vs first-retest-only. Record the retest ordinal; literature (B4/B5) suggests later bounces are not weaker, folklore says they are.

### 4.10 ARMED hysteresis
- Enter ARMED at ≤ a·ATR from the trigger, leave only at > 1.5·a·ATR (removes alert flicker, B-10). Descriptive only.

### 4.11 Ambiguity handling
- **Keep** v1.1 behaviour for display. For **statistics**, score target-vs-invalidation same-bar cases **pessimistically** (as a loss) in the main metric and report them as a separate count (fix for the upward bias noted in the audit).

## 5. What must not change without evidence

- Completed-bar confirmation for every transition.
- ZONE HIT ≠ RETEST CONFIRMED.
- Departure before retest.
- NOT CHASED resets (never enter after the target was reached).
- WAIT as the default state.
- No order execution.
