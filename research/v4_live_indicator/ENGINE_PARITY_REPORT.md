# ENGINE PARITY REPORT — v4 LIVE vs v3.1.2 CHANNEL LIVE

**Verdict: the signal engine is UNCHANGED.**
- v4 produces the same engine events as v3.1.2, on the same bars, for the same inputs.
- **ENGINE CHANGES: NONE.**

## Files

| File | SHA-256 |
|---|---|
| `XAUUSD_5M_Structure_Zones_v3_1_2_CHANNEL_LIVE.pine.txt` (unchanged, still live) | `e011eb1239ce06725317d26845422383530312316233717aa486e8b83777ba32` |
| `XAUUSD_5M_Structure_Zones_v4_LIVE.pine.txt` | `13064e6072c77371c5ff5c9d15b332923427d119cfbfb07daa9eaf01b8e7d9fc` |

## Section map of v3.1.2 (audit before editing)

| v3.1.2 lines | Section | Role | In v4 |
|---|---|---|---|
| 1–65 | header, `indicator()` | meta | rewritten (title / limits only) |
| 66–172 | constants, UDTs (`Pivot`, `MLvl`, `Lvl`) | **ENGINE** | **byte-for-byte** |
| 173–301 | inputs | **ENGINE inputs** + display inputs | every engine input copied with **only its `group`** changed; display inputs regrouped / renamed |
| 302–537 | helpers (`f_dist`, `f_invFresh`, `f_target`, `f_cluster` helpers, 1M sequencing, lot estimate, drawing helpers) | **ENGINE** (+ shared helpers) | **byte-for-byte** |
| 538–578 | series, HTF context (`request.security`), 1M arrays | **ENGINE** | **byte-for-byte** |
| 579–662 | persistent state, event flags | **ENGINE** | **byte-for-byte** |
| 663–814 | A + E helpers | **ENGINE** | **byte-for-byte** |
| 815–1236 | `if barstate.isconfirmed`: the completed-bar state machine | **ENGINE / STATE MACHINE** | **byte-for-byte** |
| 1237–1257 | F-06 trade-plan validity, plan events | **ENGINE** | **byte-for-byte** |
| 1259–1363 | UI values (`uiRef`, `uiTp1Hit`, `uiAge`, …) | display | copied unchanged |
| 1365–1398 | data-window plots, history markers, session shading | display | copied; `showHist` and the EMA plot condition changed |
| 1400–1480 | alertconditions / `alert()` | alerts | **replaced** by the v4 alerts |
| 1482–1625 | drawings | display | AUDIT drawings copied; LIVE drawings rewritten |
| 1627–1914 | compact dashboard + detailed dashboard | display | compact dashboard replaced by the CURRENT ACTION panel; detailed dashboard kept for AUDIT |
| 1916–2195 | v3.1 context layer, v3.1 panel, plan label, v3.1 alerts | context / display / alerts | context layer copied (quieter defaults); panel / plan label / alerts replaced |
| 2197–2338 | v3.1.2 structural channel | context (display only) | copied unchanged (inputs moved to group 7) |

## How parity is guaranteed (by construction)

`research/v4_live_indicator/build_v4.py` assembles v4 from v3.1.2 and **refuses to build if v3.1.2's SHA-256 changed**.

1. **Engine code.** v3.1.2 lines 66–172 and 302–1257 are copied verbatim, contiguous and in order.
2. **Engine inputs.** All 48 inputs read by the engine code keep their variable name, type, default, options, `minval` / `maxval` / `step` and `inline`. Only the `group =` argument changes.
   - The one exception is the UI selector `iUiMode`. It is now derived from the single "Display mode" input (`LIVE CLEAN` → `COMPACT LIVE`).
   - `iUiMode` is never read by the state machine.
   - Default retest mode: `RT_REJ` (5M CLOSE REJECTION).
3. **Display layer** (everything after the engine block):
   - never assigns an engine variable;
   - never writes a UDT field;
   - never mutates an engine array (`majPH`, `majPL`, `minPH`, `minPL`, `memLv`);
   - calls no `request.*`;
   - uses no `lookahead`;
   - has no negative history offset;
   - does not re-declare any engine name.

Pine evaluates a bar top-down, and the engine's state on each bar depends only on:
- the engine code;
- its inputs;
- its own previous state;
- the bar data.

Identical engine code + identical inputs + a read-only display layer ⇒ identical engine state and identical events on every bar:

| Events | Engine flags |
|---|---|
| BUY / SELL ARMED | `evBuyArmed` / `evSellArmed` |
| Breakout confirmations | `evBuyConf` / `evSellConf` |
| Move-away | `evBuyMoved` / `evSellMoved` |
| Retest ready | `evBuyReady` / `evSellReady` |
| Zone hit | `evBuyHit` / `evSellHit` |
| Retest confirmed | `evBuyRtc` / `evSellRtc` |
| Plan valid / invalid | `evBuyRtcPlan` / `evSellRtcPlan`, `evBuyRtcNoPlan` / `evSellRtcNoPlan` |
| Invalidations | `evBuyInv` / `evSellInv` |
| Expiries | `evExpired` |
| Not-chased / target endings | `evBuyNotChased` / `evSellNotChased`, final-target resets |
| Resets | `rebuildPending` |
| State codes | the `state` variable |

## Automated proof — `external_lab/tests/test_v4_live_parity.py` (7 tests, all pass)

| Test | Asserts |
|---|---|
| `test_v312_unchanged_and_v4_is_crlf` | v3.1.2 SHA-256 unchanged; v4 is Pine v6, CRLF, no tabs, correct title |
| `test_engine_blocks_verbatim_and_in_order` | both engine blocks present verbatim, A before B, display layer after B |
| `test_engine_inputs_identical_except_group` | 47 engine inputs identical modulo `group`; `iUiMode` derived; the state machine never reads `compact` / `iUiMode` / `iDisplayMode`; default = `RT_REJ` |
| `test_display_layer_is_read_only` | no engine-variable assignment, no field write, no engine-array mutation, no `request.*` / lookahead / negative offset / re-declaration |
| `test_engine_events_only_assigned_by_the_engine` | 21 engine event flags are assigned only inside the engine block |
| `test_retained_display_blocks_and_channel_unchanged` | context layer, channel, UI values and AUDIT helpers present verbatim |
| `test_live_ui_contract` | the key user-facing strings exist; no "% confidence / probability / win" text; unique alert titles incl. CONFIRMED / INVALIDATED / ZONE HIT; no `strategy.*` |

**Mutation check** (each change made the suite fail, then the file was restored):

| Injected change | Result |
|---|---|
| `setTrig := close` in the display layer | failed |
| Engine default `iExpiry` 36 → 37 | failed |
| A one-character edit inside the engine block | failed |
| `resM.tests := 0` (field write) | failed |
| `array.push(majPH, na)` | failed |
| `close[-1]` | failed |

## Real-data cross-check of the display semantics (not a parity requirement)

`tools/acceptance.py` steps the research engine port on 41 443 real OANDA MID bars. That port is the tested B0 engine, and it reproduces TradingView aggregates exactly on the reference month (research/36).

On every bar it evaluates the v4 display rules, ported 1:1, and checks seven invariants. **All pass: 0 violations** (`test_results/acceptance.json`):

1. CONFIRMED appears only when the engine has an RTC **and** a valid plan.
2. No entry wording appears before the retest is confirmed.
3. After TP1 is touched, no entry invitation appears.
4. The breakout trigger and zone never change during a setup (trigger locking).
5. POTENTIAL entry / SL / TP / R never change before confirmation (frozen geometry, never live price).
6. The execution reference equals the open of the first bar after the RTC bar.
7. A ZONE HIT is never shown as CONFIRMED.

## Compile check

- TradingView's Pine v6 compiler (the guest Pine Editor diagnostics) reports **0 errors and 0 warnings** for the final v4 file. The control faults were all detected (`test_results/tradingview_compile_check.md`).
- **Not done here:** running both scripts side by side on a chart. That needs a signed-in TradingView account.
  - An optional manual spot check: add v3.1.2 and v4 to the same chart and compare the data-window values `State code`, `BUY Trigger`, `SELL Trigger`, `Entry Zone Top / Bottom`, `Invalidation`, `TP1`, `TP2`, `Retest Close` and `Trade Plan Valid`. Both scripts plot them under identical names.
  - By construction they are identical.

## Bugs

- **Engine bugs found: none.**
- **No engine change was made.** v4's fixes are display-only; see CHANGELOG.
