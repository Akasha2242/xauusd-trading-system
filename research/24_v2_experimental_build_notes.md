# 24 — v2 EXPERIMENTAL Indicator: Build Notes

**File:** `XAUUSD_5M_Structure_Zones_v2_EXPERIMENTAL.pine.txt` (Pine v6 `indicator()`, 1544 lines, CRLF).
**Base:** `XAUUSD_5M_Structure_Zones_v1_1_FIXED.pine.txt` (unchanged). A and E are ported from `XAUUSD_5M_Research_Strategy_v2_PHASE2.pine` (unchanged).
**Status:** STATIC REVIEW PASSED — REQUIRES TRADINGVIEW COMPILATION.

## Evidence status (must be read with the indicator)

In the Aug 31–Sep 29 2026 development sample, A+E produced the best tested architecture. It still remained **negative after the assumed 0.50 spread** and is **not a validated trading edge**.

| Metric (R ledger) | A+E |
|---|---|
| Trades | 106 |
| Net expectancy | −0.028 R |
| Gross expectancy | +0.015 R |
| Net PF | 0.92 |
| Halves | +0.006 / −0.065 |
| Without best 5 | −0.178 |
| Breakeven spread | ≈ 0.17 |

This is one month of in-sample data. The long-history protocol in `research/23` has not been run. The dashboard shows "V2 STATUS: EXPERIMENTAL — NOT VALIDATED PROFITABLE".

## Architecture

- **One engine per chart**, selected by **Structure Engine Mode**:
  - `V2 — A+E EXPERIMENTAL` (default);
  - `V1.1 FIXED CONTROL`.

  Two engines never run together. There is no shadow engine, R ledger, order simulation, trade history or statistics table. It is not a `strategy()` and makes no `strategy.*` calls.
- The v1.1 FIXED engine code (state machine, F-01 … F-07, targets, invalidation, trade-plan validity, 1M sequencing, HTF context, drawings, dashboard) is kept. v2 adds hooks marked `[v2]`.
- **Control mode** disables A (no adoption, no memory) and E (no clustering). Its decisions equal v1.1 FIXED. The only reorder is that pivots are stored and freshness-marked before the level update, as in PHASE2; level locking never reads those arrays.
- **v1 compatibility test mode:** fixed OFF (`const iCompat = false`). v1 regression stays with the FIXED file.

## A — level memory / role reversal (V2 only)

- **At a confirmed breakout,** the consumed level's **breakout edge** is stored as `MLvl`:
  - price;
  - original role and flipped role;
  - original lock bar/time and break bar/time;
  - trigger buffer;
  - whether the original was a cluster;
  - active / adopted / retired.

  Resistance becomes remembered support, and support becomes remembered resistance.
- **Adoption:** on completed idle bars (no active setup), the nearest active, not-yet-adopted memory level on the correct side of the close is adopted if it is **nearer than the locked level** (or none is locked).
  - It is locked like a pivot level: new trigger buffer and lock bar = this bar.
  - It needs the full sequence: fresh completed-close breakout on a later bar → move-away → return → zone hit → completed rejection → RETEST CONFIRMED → trade-plan validation.
- **Retirement:**
  - a completed close through it again (beyond its buffer), or 288 bars after the break;
  - or when an adopted memory level is itself broken (second break).
- **Bounds:** at most 30 stored (oldest dropped). Each level is adopted at most once.

## E — clustered structural zones (V2 only)

- **Building the zone:** when a **pivot** locks a level, intact major pivots are chain-merged in three passes. A pivot is eligible if it is:
  - not decisively broken;
  - already confirmed (`confBar <= bar_index`);
  - at most 288 bars old.

  The merge distance is 0.25 × ATR; the zone width is capped at 0.80 × ATR.
- **Stored on the level:** top, bottom, midpoint (displayed), source count, oldest and newest source bar, role, origin.
- **The zone is frozen at lock.**
- **Geometry, BUY (resistance):**
  - trigger = zone **top** + buffer;
  - entry zone = zone **bottom** − tolerance … trigger + tolerance;
  - structural stop must lie below the whole entry zone (F-04);
  - targets beyond zone top + move-away (F-01).
- **Geometry, SELL:** mirrored (trigger = zone bottom − buffer).
- **Source count** is displayed only; it is **never** used as a confluence vote or score.

## A+E precedence

- Memory levels are **never clustered**. A flipped level is a *broken* pivot of the opposite role; E only merges *intact* pivots of the current role.
- When a cluster breaks, A remembers only its **breakout edge**.
- Adoption compares a memory level with the locked level's breakout edge.

## Dashboard (new rows)

- Header: `XAUUSD 5M STRUCTURE ENGINE v2 EXPERIMENTAL`.
- **Engine** row.
- **V2 Status:** `EXPERIMENTAL — NOT VALIDATED PROFITABLE` (muted).
- **STRUCTURE ORIGIN** section:
  - **Structure Origin:** PIVOT / CLUSTERED PIVOTS / FLIPPED MEMORY LEVEL. It shows the active setup's broken level, or both locked levels when idle.
  - **Cluster Sources:** N, zone, mid, oldest/newest bars ago.
  - **Memory Role:** original → current.
  - **Memory Age.**
  - **Level Age / Prior Tests** (descriptive only).
  - **Memory Levels** eligible/stored (V2 only).
- Risk Model wording: the lot estimate assumes *the user* places a hard stop; the indicator places no stop and no order. The close-based thesis warning is unchanged.
- No probability, confidence, quality or AI score.

## Chart

- Pre-confirmation reaction areas, support/resistance and triggers are unchanged:
  - "BULLISH REACTION AREA — NOT A BUY";
  - "BEARISH REACTION AREA — NOT A SELL".
- Level labels carry an origin tag. A clustered level's reaction area extends to the zone's far edge, with a dotted "CLUSTER ZONE" edge line.
- The active setup label shows `[origin]`.
- In AUDIT mode (or with markers on), up to 8 eligible memory candidates are drawn faintly as "not an entry".

## Alerts

`alertcondition`:
- BUY/SELL ARMED;
- **BUY/SELL BREAKOUT CONFIRMED** (renamed from "… CONFIRMED");
- MOVED AWAY;
- RETEST READY;
- **BUY/SELL ZONE HIT**;
- RETEST CONFIRMED;
- **BUY/SELL TRADE PLAN VALID**;
- RETEST CONFIRMED — NO VALID TRADE PLAN;
- BUY/SELL INVALIDATED;
- **new:** BUY/SELL TARGET REACHED WITHOUT RETEST — NOT CHASED, and SETUP EXPIRED;
- INTRABAR ORDER UNKNOWN.

Setup alerts include the setup origin code from the new data-window plot `Setup Origin Code` (0 PIVOT, 1 CLUSTERED, 2 MEMORY). `alert()` messages include the origin text. There is no webhook or broker code.

## Non-repaint audit

| Item | Result |
|---|---|
| `ta.pivothigh/low` | Same four calls. Pivots are stored on their confirmation bar (`confBar`) and used only from then on. E admits only pivots with `confBar <= bar_index`. **Pivot occurred ≠ pivot known** is preserved. |
| `request.security` | Two calls, unchanged: 1H/15M `f_htfStructure` returning `[x[1]]` with `lookahead_on` = last closed HTF bar. Context only; never creates or blocks a signal. |
| `request.security_lower_tf` | Unchanged; 1M only orders events inside an existing 5M setup. |
| Offsets | `close[1]` (fresh breakout, unchanged) and `prevClose = close[1]` (descriptive test count), both the previous completed bar. `ema[3]` is display only. |
| `barstate.isconfirmed` | Engine, A adoption/flip/retire, E clustering and the test count run only on completed bars. Drawings/dashboard are redrawn on the last bar only. |
| New future data | None. |

## Audits performed (static)

| Audit | Result |
|---|---|
| State machine | Unchanged. ZONE HIT ≠ RETEST CONFIRMED. Not-chased / expired are resets with events. |
| F-01 … F-07 regression | Code paths unchanged. E only changes the zone edges fed into F-01/F-04. |
| A lifecycle | Store → adopt → break → retire, as listed above. |
| E lifecycle | Built at lock only, frozen, cleared by the next lock / consumption. |
| A+E precedence | Adoption uses `clusterOn = false`; a flip stores the breakout edge. |
| Bounds | Memory ≤ 30 (adoption/retire loops ≤ 30 per bar). Clustering runs only at a lock, over ≤ 200 pivots × 3 passes. Drawings ≤ ~20 lines/labels. |
| Mechanical checks | Identifiers resolved, user-function arity, indentation/continuation lines; protected files unchanged. |

## Known limitations

1. Not compiled here, and **not validated profitable**.
2. **E:** a later pivot replaces a clustered level only by the v1.1 rule applied to the zone edge.
3. **A:**
   - a memory level may be adopted inside the span of a previously locked cluster (first-wave rule, unchanged);
   - levels broken while a setup is active (not consumed by a breakout) are not remembered.
4. Remaining v1.1 FIXED weaknesses (`research/17`):
   - an RTC setup with no target can persist until invalidation;
   - BUY is evaluated first;
   - a crossed level map is not prevented;
   - 1M coverage is limited.
5. The chart's first loaded bar affects early locked levels and memory.
6. Alert titles changed from v1.1 FIXED, so existing FIXED alerts do not transfer.
7. Calendar levels (D) are **not included**: the first-wave D test had an na-comparison bug and was never validly tested.
