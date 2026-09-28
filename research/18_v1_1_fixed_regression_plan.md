# 18 — v1.1 FIXED Regression Plan

Scripts under test:
- **REF** = `XAUUSD_5M_Structure_Zones_v1_1.pine.txt` (unchanged baseline)
- **FIX** = `XAUUSD_5M_Structure_Zones_v1_1_FIXED.pine.txt`

## Status of testing

| Stage | Status |
|---|---|
| Diff review (every changed line vs baseline) | **Done** in this session |
| Static non-repaint review (requests, offsets, pivots, bar-state gating) | **Done** in this session (§J) |
| Code-trace desk check of cases A–H | **Done** in this session (traces below) |
| Compilation in the TradingView Pine editor | **NOT done** — no Pine compiler here and tradingview.com is unreachable |
| Chart execution of cases A–J | **NOT done** — must be run by the user on TradingView |

Nothing below claims a chart result. "Desk check" means the expected behaviour was derived by tracing the code paths, not by running the script.

## Setup for chart testing

1. Open OANDA:XAUUSD, 5-minute chart. Add **REF** and **FIX** with default inputs; display mode AUDIT / DEBUG on both (markers visible).
2. Open the Data Window. Useful plots: `BUY Trigger`, `SELL Trigger`, `Entry Zone Top/Bottom`, `Invalidation` (stop ref), `TP1`, `TP2`, `Retest Close`, `State code`, and on FIX `Trade Plan Valid`.
3. State codes: 0 WAIT, 1 RANGE, 2/3 ARMED, 4/5 BREAKOUT CONFIRMED, 6/7 RETEST READY, 8/9 ZONE HIT, 10/11 INVALIDATED, 12/13 MOVED AWAY, 14/15 RETEST CONFIRMED (BUY/SELL).
4. For each case, record: date/time of the bar, both scripts' state codes, relevant plots, and a screenshot. Use Bar Replay where noted.
5. **Compat cross-check:** with `v1 compatibility mode` ON in both scripts, the `BO`/RTC markers and state codes of FIX and REF must be identical on every bar (logic fixes are bypassed in compat mode). Any difference is a regression.

## Cases

### A. Normal breakout that previously worked
- **Find:** a BUY (or SELL) `BO` marker on REF where the previous bar's close was at/below the trigger and the level was locked at least one bar earlier.
- **Expected (FIX):** same resistance/support, same `BUY/SELL Trigger` value, BO marker on the **same bar**. Entry zone and reclaim identical. Differences allowed only where a fix applies: TP1/TP2 (F-01), stop ref (F-04), state MOVED AWAY on the BO bar if the close already cleared the away level (F-07), expiry after RTC (F-03), trade-plan display (F-05/F-06).
- **Desk check:** fresh-cross conditions are true → FIX takes the same `else if` branch as REF; trigger comes from the same frozen `resLevel + resBuf`. ✔

### B. Pivot/level already beyond the trigger — no immediate breakout
- **Find:** a REF BO marker that fired on the **first bar after** a reset (a pivot that cleared `rebuildPending`) or right after an opposite-side setup ended, where the previous close was already above the BUY trigger (below the SELL trigger).
- **Expected (FIX):** no BO on that bar; state WAIT; dashboard shows "(price beyond trigger — needs a FRESH 5M close cross)"; no ARMED state. A later BO appears only after a completed close returns to/inside the trigger and a following close crosses it, or after a new pivot replaces the level.
- **Desk check:** `close[1] <= buyTrig` is false → `buyFresh` false → falls to the ARMED/RANGE/WAIT branch; `dB < 0` → not ARMED → WAIT (or RANGE if inside levels, which is impossible here because price is above resistance). ✔
- **Note:** a *newly locked* pivot cannot be beyond its own trigger on its lock bar (see change log F-02), so case B arises with levels that were **not** replaced.

### C. Fresh completed 5M cross through the trigger
- **Expected (FIX):** BO on the crossing bar, identical to REF.
- **Desk check:** lock bar earlier, previous close ≤ trigger, current close > trigger → BUY branch. ✔ Mirror for SELL.

### D. TP1 lies before the move-away level
- **Find:** a REF setup whose TP1 (Data Window) lies between `Entry Zone Top` and `Entry Zone Top + move-away distance` (BUY). REF will often reset with "TP1 REACHED WITHOUT RETEST — NOT CHASED".
- **Expected (FIX):** that pivot is not TP1. FIX's TP1 is the next valid pivot beyond the away level, or a projection beyond it, or N/A.
- **Desk check:** `f_target(majPH, setZoneTop + setMoveDist, …)` only accepts `p.price > tgtFrom`. Projection accepted only if `proj > tgtFrom`. ✔

### E. Retest confirms after 36 bars of breakout age
- **Find:** a REF setup that reached RTC and then showed "SETUP EXPIRED" 36 bars after its BO marker (or construct in Bar Replay with a slow retest).
- **Expected (FIX):** after RTC, no "SETUP EXPIRED". The setup ends only on thesis invalidation or final-target completion. Before RTC, expiry at 36 bars still applies (e.g. a ZONE HIT without rejection still expires).
- **Desk check:** expiry guard `age >= iExpiry and (iCompat or not setRtc)`. ✔

### F. Minor swing inside the entry zone
- **Find:** a REF setup whose `Invalidation` lies above `Entry Zone Bottom` (BUY) or below `Entry Zone Top` (SELL).
- **Expected (FIX):** that swing is not used. FIX's stop ref is the most recent intact minor swing **below the zone bottom** (BUY) within 48 bars, or N/A.
- **Desk check:** `f_invFresh(minPL, setZoneBot, 1, …)` requires `p.price < setZoneBot`. ✔

### G. No valid structural invalidation
- **Find/construct:** a setup where FIX shows `Invalidation` = na (no intact minor swing beyond the zone within 48 bars) and a retest is later confirmed.
- **Expected (FIX):** RTC event and marker still appear; state text "… RETEST CONFIRMED — NO VALID STRUCTURAL STOP"; Trade Plan row = NO VALID STRUCTURAL STOP; `Trade Plan Valid` = 0; R:R and all lot rows show "BLOCKED — NO VALID STRUCTURAL STOP"; alert "RETEST CONFIRMED — NO VALID TRADE PLAN" fires (and the "TRADE PLAN VALID" alert does not).
- **Also check:** RTC with a stop ref but TP1 = N/A → Trade Plan = NO VALID TP1, lots blocked.
- **Desk check:** `invValid` false → `tradePlanValid` false → `planBlocked` true → blocked text; `evBuyRtcNoPlan` true. ✔

### H. Confirmation candle itself satisfies move-away
- **Find:** a BO bar whose close is ≥ `Entry Zone Top + move-away` (BUY). On REF the state code stays 4 on that bar.
- **Expected (FIX):** on that same bar: BO marker and moved-away diamond, state code **12** (BUY MOVED AWAY) / **13** (SELL), dashboard "BUY MOVED AWAY — WAIT FOR RETURN".
- **Desk check:** `state := (setMoved and not iCompat) ? ST_BUY_MOVED : ST_BUY_CONF`. ✔

### I. Reload / refresh stability
- **Procedure:** note all BO / MOVED / HIT / RTC / INVALIDATED markers and `Trade Plan Valid` values over the last trading session; reload the chart; compare. Then use Bar Replay over ≥ 3 sessions, stepping bar by bar, and confirm no marker or state changes after its bar closed.
- **Expected:** identical historical events after reload; no marker appears/disappears after bar close. (Exceptions to record, not failures: the chart's first loaded bar moving forward can change early-history state — dataset start effect; 1M-sequenced ambiguity decisions can differ if the feed revised intrabar data.)
- **Desk check:** all state changes inside `if barstate.isconfirmed`; `tradePlanValid` is derived from `var` state that only changes on confirmed bars; event flags are only true on confirmed bars. ✔

### J. Compatibility / non-repaint audit (static, done)

| Item | FIX | Verdict |
|---|---|---|
| `request.security` | Two calls, identical to REF: 1H and 15M, `f_htfStructure` returns `[code[1], lastPH[1], lastPL[1]]`, `lookahead = barmerge.lookahead_on` | Non-repainting pattern, unchanged |
| `request.security_lower_tf` | One call, identical to REF; used only for ordering inside an active setup | Unchanged |
| `ta.pivothigh/low` | Same four global calls; values used only on their confirmation bar | Unchanged |
| `barstate.isconfirmed` | Engine block and `alert()` block unchanged in gating | Unchanged |
| History offsets | Existing: `code[1]`, `lastPH[1]`, `lastPL[1]` (HTF), `ema[3]` (display only). **New:** `close[1]` in the fresh-breakout test = previous completed 5M close | No future data |
| New state | `resLockBar` / `supLockBar` set on the confirmation bar of the pivot | Known at that bar |
| Target/stop geometry | Uses only values frozen at breakout confirmation (`setZone*`, `setMoveDist`) and pivots confirmed before the breakout bar (existing `confBar < bar_index` filter) | No future data |
| `tradePlanValid` | Derived from frozen setup state and the retest close | No future data |
| Drawings | Still rebuilt on the last bar; levels still drawn from the pivot bar (visual past-plotting, pre-existing) | Unchanged visual caveat |

**Result:** no future leak introduced; realtime/historical behaviour of the engine unchanged in kind.

## Pass criteria

- A, C: where both scripts are idle (no active setup, no rebuild) on the same bar, their BO decisions agree except for case B, and triggers are identical. Once the two engines diverge (a skipped stale BO, a setup kept alive by F-03, a different TP1/stop changing when a setup ends), later BO bars may legitimately differ; each difference must be traced back to one such earlier cause.
- B, D, E, F, G, H: behaviour as specified above on at least one real example each (or a Bar Replay reconstruction).
- I: zero post-close changes in Bar Replay.
- Compat cross-check: zero differences with compat ON.
- Compile: no errors or warnings in the TradingView editor (warnings to be recorded if any).
