# 17 — v1.1 FIXED Change Log

**New file:** `XAUUSD_5M_Structure_Zones_v1_1_FIXED.pine.txt` (Pine v6, 1216 lines, CRLF like the baseline).
**Baseline:** `XAUUSD_5M_Structure_Zones_v1_1.pine.txt` is byte-for-byte unchanged (git blob `798ab906…`).

Scope: correction of confirmed logic/consistency problems only. **No** new indicators, filters, level memory, PDH/PDL, CHOCH/BOS filters, sweeps, OB/S&D, HTF filters or parameter changes. All input defaults are unchanged.

## Numbering note

The fix IDs follow the user's correction brief (B-01 … B-07). They map to `research/01_baseline_audit.md` as follows:

| Brief | Audit ID | Audit title |
|---|---|---|
| B-01 TP1 before move-away | B-01 | same |
| B-02 fresh breakout | B-02 | same |
| B-03 expiry after RTC | B-03 | same |
| B-04 invalidation inside zone | B-04 | same |
| B-05 risk model vs close invalidation | B-05 | same |
| B-06 RTC without valid stop | (new; follows from B-04/B-05) | — |
| B-07 confirmation candle already moved away | (new; not in audit) | — |

Audit items B-06 (close-beyond-invalidation beats same-bar target), B-07 (crossed map), B-08…B-13 are **not** addressed in this release (see "Remaining weaknesses").

## Global rule: v1 compatibility mode

`v1 compatibility mode (testing only)` is kept as a tool to reproduce v1 behaviour. **Every logic fix (F-01 … F-04, F-07) is bypassed when that input is ON**, so the mode still reproduces v1. The display fixes (F-05, F-06) apply in both modes.

## Identity changes (so both scripts can sit on one chart)

- `indicator()` title → `"XAUUSD 5M Structure Zones v1.1 FIXED"`, short title `"XAU5M Structure v1.1F"`.
- Dashboard header → `XAUUSD 5M STRUCTURE ENGINE v1.1 FIXED`.
- Header comment lists F-01 … F-07.

---

## F-01 — Targets must lie beyond the move-away level (brief B-01)

**Problem.** TP1 was the nearest valid pivot beyond the entry-zone edge. A TP1 between the zone edge and the move-away level makes breakout → move-away → retest impossible (price reaches TP1 first → "TP1 REACHED WITHOUT RETEST — NOT CHASED").

**Change.** In both confirmation branches the target search origin is now the **move-away level**:

- BUY: `tgtFrom = setZoneTop + setMoveDist`; TP1 = nearest valid pivot high **strictly above** `tgtFrom`.
- SELL: `tgtFrom = setZoneBot − setMoveDist`; TP1 = nearest valid pivot low **strictly below** `tgtFrom`.
- TP2 = nearest valid pivot beyond TP1 (unchanged rule).
- Projected target: used for TP1 only if no structural TP1 exists **and** projections are enabled **and** the projection lies beyond `tgtFrom` (was: beyond the zone edge). Projection as TP2 unchanged (beyond TP1).
- Otherwise TP1 = **N/A**. No R-multiple target is fabricated.

`setMoveDist` is computed before the target search (unchanged order), so no new dependency is introduced. All existing freshness filters (intact, max age, confirmed before the breakout bar) still apply.

## F-02 — Fresh breakout required (brief B-02)

**Problem.** Confirmation was `close > buyTrig` (`close < sellTrig`) only. A level that price had already passed while the engine was blocked (opposite setup active or `rebuildPending`) could confirm late — a chase.

**New state.** `resLockBar` / `supLockBar`: the bar on which the level became **locked and actionable** (= the confirmation bar of the pivot that set or replaced it). Cleared (`na`) when the level is consumed by a breakout.

**New rule.** BUY confirms only when all hold on the completed bar:
1. `resLockBar < bar_index` — the resistance existed before the breakout bar;
2. `close[1] <= buyTrig` — the previous completed close was at or below the trigger;
3. `close > buyTrig` — the current completed close is above the trigger.

SELL mirrors: `supLockBar < bar_index`, `close[1] >= sellTrig`, `close < sellTrig`.

`close[1]` is the previous **completed** bar's close (the engine only runs inside `barstate.isconfirmed`) — no future data.

**Consistency companion.** If price is already beyond a trigger without a fresh cross, the ARMED state is not shown (`dB >= 0` / `dS >= 0` required); the state is WAIT and the dashboard adds "(price beyond trigger — needs a FRESH 5M close cross)".

**Behaviour in the three required situations:**

| Situation | Behaviour |
|---|---|
| **New pivot confirmation** (level set for the first time) | Locked on its confirmation bar `t` (`lockBar = t`). It cannot confirm on bar `t` (rule 1). On bar `t` the close cannot exceed a newly confirmed pivot high (the pivot's right-side bars, including bar `t`, have highs not above it), so the close is at or below the trigger and rule 2 is satisfied on bar `t+1`, and the first close above the trigger after that is a fresh breakout. Mirror for support. |
| **Level replacement** (higher pivot, or significant lower pivot) | Same as above: `lockBar` moves to the replacement bar; trigger and buffer are re-frozen; a fresh cross of the **new** trigger is required. |
| **After a reset (`rebuildPending`)** | While `rebuildPending` is true the state is WAIT and nothing confirms (unchanged). When the next major pivot clears it, a level that was *not* replaced keeps its old `lockBar`. If price is already beyond that level's trigger, rule 2 fails on every bar until a completed close returns to or inside the trigger and a later close crosses it again; or until a new pivot replaces the level (new `lockBar`). The stale level therefore **waits instead of chasing**. |

## F-03 — Expiry only before retest confirmation (brief B-03)

**Change.** The expiry condition is now `age >= iExpiry and not setRtc` (v1 compat: unchanged). `iExpiry` (default 36) is a pre-RTC timeout covering CONFIRMED / MOVED / READY / ZONE HIT.

After RETEST CONFIRMED the setup ends only through the **existing** terminal conditions:
- thesis invalidation (5M close beyond the structural stop reference, or close back through the broken level by more than the reclaim tolerance);
- final target completion (TP2, else TP1), including the existing same-bar target/invalidation ambiguity handling.

No post-entry timeout was introduced (per brief). **Consequence:** an RTC setup with **no** final target (TP1 and TP2 N/A) can remain active until invalidation. This is documented as a remaining weakness.

## F-04 — Invalidation pivot must lie beyond the whole entry zone (brief B-04)

**Change.** `f_invFresh` is now called with the **zone edge** instead of the broken level:
- BUY: `f_invFresh(minPL, setZoneBot, 1, iMaxInvAge)` → pivot price must be `< setZoneBot`.
- SELL: `f_invFresh(minPH, setZoneTop, −1, iMaxInvAge)` → pivot price must be `> setZoneTop`.

Unchanged: confirmed minor pivots only, max age (48 bars by pivot bar, search stops at the first too-old pivot), intact pivots only, optional ATR buffer applied outward. If no pivot qualifies → `setInv = N/A`. No ATR-only stop, no older distant pivot beyond the max age.

## F-05 — Thesis invalidation vs protective stop reference (brief B-05)

Engine logic unchanged (close-based thesis invalidation). Presentation changes:

- Dashboard row **Thesis Invalidation**: "5M CLOSE beyond ‹setInv› or 5M close back through level by > ‹reclaim›".
- Dashboard row **Protective Stop Ref**: the structural price used only for manual risk estimation, or "N/A — NO VALID STRUCTURAL STOP".
- Row **Risk Model**: "ASSUMES HARD BROKER STOP AT STRUCTURAL STOP REFERENCE".
- Row **Warning**: "Close-based thesis invalidation may exceed displayed risk without an actual hard stop."
- Stop-distance row renamed "Stop-ref dist (… + spread)"; pre-RTC rows marked "(pre-retest)".
- Chart line label: "PROTECTIVE STOP REF / THESIS FAILS ON 5M CLOSE BEYOND ‹price›".
- `alert()` text and RTC `alertcondition` messages say "stop ref" instead of "invalidation". The data-window plot keeps the name `"Invalidation"` so existing alert placeholders remain valid.

## F-06 — RETEST CONFIRMED vs TRADE PLAN VALID (brief B-06)

New derived values (global scope, computed after the engine from frozen setup state):

```
invValid       = setInv exists AND lies beyond the whole entry zone
tp1Valid       = TP1 exists AND lies beyond the move-away level
riskPositive   = RTC AND invValid AND retest close is on the correct side of setInv
tradePlanValid = RTC AND invValid AND tp1Valid AND riskPositive
planGap        = first failing reason (PENDING / NO VALID STRUCTURAL STOP / STOP REFERENCE INSIDE ENTRY ZONE / NO VALID TP1 / INVALID RISK GEOMETRY / COMPLETE)
```

- RETEST CONFIRMED still fires as a market-structure event (unchanged engine).
- Dashboard: **Trade Plan** row; state text appended with " — ‹planGap›" when RTC exists without a valid plan (e.g. "BUY RETEST CONFIRMED — NO VALID STRUCTURAL STOP"); zone label "… RETEST CONFIRMED — NO VALID TRADE PLAN".
- When RTC exists but the plan is invalid, R:R rows, stop-ref distance and all lot rows show "BLOCKED — ‹reason›" (no lot size, no R:R).
- New data-window plot **"Trade Plan Valid"** (1/0).
- New `alertcondition`s: "BUY/SELL RETEST CONFIRMED — TRADE PLAN VALID" and "BUY/SELL RETEST CONFIRMED — NO VALID TRADE PLAN". Existing RTC alertconditions retained and now include `trade plan valid {{plot("Trade Plan Valid")}}`. `alert()` RTC messages state VALID or "NO VALID TRADE PLAN (reason)"; the "***" prefix is only used for valid plans.

## F-07 — Confirmation candle that already moved away (brief B-07)

**Change.** In both confirmation branches: `state := setMoved ? ST_BUY_MOVED : ST_BUY_CONF` (SELL mirrored; v1 compat unchanged). The breakout-confirmed event and the moved-away event both fire on that bar; the bar ends in MOVED AWAY; `lastEvent` notes "— MOVED AWAY ON SAME CLOSE".

---

## Preserved (verified by diff review)

Pine v6 · completed-bar engine · confirmed pivots · locked frozen triggers · move-away before retest · zone hit ≠ retest confirmed · closed-candle rejection default · 1H/15M context only (same `[1]` + `lookahead_on` calls) · optional 1M sequencing only inside an active setup (same call) · target freshness · no-chase resets · symbol/timeframe safety gate · LIVE CLEAN / AUDIT display · no `strategy.*` calls · no order execution · all input defaults.

## Could not be done in this environment

- **No Pine compilation or chart run.** There is no Pine compiler in this environment and TradingView is not reachable. The changes were verified by diff review and code tracing only. The file must be compiled in the TradingView editor, and the regression plan (`18_v1_1_fixed_regression_plan.md`) run on a chart.

## Remaining weaknesses (not fixed, by design of this release)

1. **RTC setups with no final target can persist until invalidation** (consequence of F-03 with no post-entry timeout).
2. Close-beyond-invalidation still takes precedence over a same-bar final-target touch (audit B-06).
3. No min/max stop-distance sanity bounds in ATR (audit B-04 second half); only the zone-geometry part was fixed.
4. R:R rows still exclude spread while lot rows include it.
5. `resLevel < supLevel` (crossed map) is still not prevented; BUY still evaluated first (audit B-07).
6. "RETEST READY" dashboard row still means "moved away and not hit" rather than proximity (audit B-08); "RETEST FAILED" label wording (B-09); ARMED has no hysteresis (B-10).
7. Levels still drawn from the pivot bar (plotting in the past, visual only); reaction zones remain cosmetic; unused HTF pivot outputs remain.
8. A failed breakout still discards the level (no level memory — out of scope).
9. 1M sequencing coverage limited to recent history (plan-dependent).
