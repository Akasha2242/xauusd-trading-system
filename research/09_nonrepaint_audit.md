# 09 — MTF / Non-Repaint Audit

Primary source: TradingView Pine Script v6 User Manual pages *Repainting*, *Other timeframes and data*, *Strategies*, *Bar states* (read in full via the verbatim GitHub mirror, see `03_external_research.md` A1–A4).

## 1. Definitions used

- **Repainting (TradingView's definition):** "script behavior causing historical vs realtime calculations or plots to behave differently."
- **Future leak:** a historical bar uses information that was not available at that bar's close. This is the unacceptable form.
- **Plotting in the past:** drawing a value at a bar earlier than the bar on which it became known. Not a leak for signals, but visually misleading.

## 2. PIVOT OCCURRED vs PIVOT BECAME KNOWN

| Quantity | Occurred at | Became known at | Legitimate first use |
|---|---|---|---|
| `ta.pivothigh(high, L, R)` value | bar `t − R` | bar `t` (non-na only on bar `t`) | decisions on bar `t` or later |
| v1.1 major pivot (3/3) | `t − 3` | `t` | `t` (engine), stored with `bar = t − 3`, `confBar = t` |
| v1.1 minor pivot (2/2) | `t − 2` | `t` | `t` |
| HTF pivot via `f_htfStructure` (2/2 on HTF) | HTF bar `h − 2` | close of HTF bar `h` | first chart bar of HTF bar `h + 1` (because of `[1]` + `lookahead_on`) |
| Kernel extremum (ref 03) | `t − kW − 1` | `t` | `t` |
| Right-side-only "leg" swing (refs 06/10) | `t − size` | `t` | `t` |
| PDH/PDL | during day `d − 1` | close of day `d − 1` | first bar of day `d` (with `[1]` + `lookahead_on`) |
| Session high/low | during session | session close | first bar after the session |

**Rule for v2:** every stored structural object carries both `srcBar` (occurred) and `knownBar` (became known). Signals, targets, invalidation, clustering and test logic may use an object only when `bar_index ≥ knownBar` (targets: `knownBar < breakoutBar`). Drawing at `srcBar` is an **opt-in** visual, off by default (TradingView's own recommendation).

## 3. `request.security()`

| Pattern | History | Realtime | Verdict |
|---|---|---|---|
| `request.security(sym, htf, expr)` (lookahead_off, no offset) | New value at the **end** of each HTF period | Developing (unconfirmed) HTF value on every tick | **Repaints** — history ≠ realtime |
| `request.security(sym, htf, expr, lookahead_on)` (no offset) | HTF bar's **final** value from the **start** of the period | Developing value | **Future leak** on history — never use |
| `request.security(sym, htf, expr[1], lookahead_on)` | Previous HTF bar's confirmed value from the start of the period | Same | **Non-repainting** (TradingView: `[1]` and `lookahead_on` are interdependent) |
| `request.security(sym, htf, expr[1])` (lookahead_off) | Previous-previous HTF value until the period's last chart bar, then previous | Previous HTF value immediately | **No leak, but inconsistent**: history is one HTF period **staler** than live |

Findings by script:

| Script | Calls | Verdict |
|---|---|---|
| v1.1 | 1H and 15M structure with `[1]` inside the function + `lookahead_on` | **Correct / non-repainting** |
| Ref 02 | HTF POC/pivots/close/regime with `lookahead_off` and **no offset**; prior-period H/L/C with `[1]` + `lookahead_off` | Realtime repaint for the former; historical staleness for the latter |
| Ref 03 | 4h pivots `lookahead_off`, no offset (comment claims "one bar back" — code does not); D/W H/L `[1]` + `lookahead_off` | Realtime repaint for HTF pivots; historical staleness for PD/PW |
| Ref 06 | Previous D/W/M levels `[1]` + `lookahead_on` (correct); HTF FVG with `lookahead_on` and **unoffset** current values | FVG on a higher TF = **future leak** on history |

## 4. `request.security_lower_tf()`

- Returns an array of all available intrabar values, ordered by arrival — the documented, preferred way to read intrabars.
- TradingView notes intrabar requests are **not immune** to repainting because historical and realtime feeds can differ (retroactive corrections, feed races).
- Intrabar history is capped (plan-dependent, ~100k–200k intrabars). For 1M on a 5M XAUUSD chart that is only a few months; older bars receive empty/partial arrays.
- **v1.1 usage** (ordering only, inside an active setup, `seqAvail` requires > 1 element) is **acceptable**. Required for research: log whether 1M data was available for every ambiguous bar and report results separately for the "1M available" window.
- `request.security` to a **lower** TF (not used by v1.1) returns only one intrabar and does not reproduce in realtime — avoid.

## 5. `barstate.isconfirmed`

- True on every historical bar and on the **last** update of a realtime bar. Gating state changes with it makes realtime evaluation reproduce history.
- **v1.1:** entire engine inside `if barstate.isconfirmed` → **correct**.
- **References:** 01 (default mode), 04, 05, 06, 07 (retest counting), 08 (default preview), 10 evaluate conditions on unconfirmed realtime values → intrabar flicker; their alerts are only safe with "once per bar close".
- `barstate.isnew` must **not** be used for logic (true at the bar open in realtime, at the close on history).

## 6. Offsets and plotting

- `plot(..., offset = −R)` or `label.new(bar_index − R, ...)` on pivots = plotting in the past. v1.1 draws levels from the pivot bar (visual only). v2: opt-in.
- Plots used by `alertcondition` placeholders must hold values known at the alert bar (v1.1 complies).

## 7. `var`, `varip`, rollback, objects

- `var` variables roll back on each realtime tick; `varip` does not. `varip` logic cannot be reproduced on history → **avoid in v2 signal logic** (ref 06 uses `varip` only for new-bar detection).
- Mutations of arrays/UDT objects should occur **only** on confirmed bars (v1.1 complies). Whether Pine rolls back field mutations of objects held in `var` collections on realtime ticks was **not verified** in this research; confining all mutation to confirmed bars makes the question moot.

## 8. Other repaint sources that apply to this project

| Source | Effect | Mitigation |
|---|---|---|
| **Dataset starting point** | v1.1 and any stateful engine (locked levels, zone memory) depend on the first loaded bar; chart history start changes with plan and time (1–14 min charts align to week start). Early levels and setups differ between users/reloads. | Research: discard a warm-up period (e.g. first 2 trading days) from statistics; compare runs with different start dates. |
| **Historical data revisions** | Realtime bars may be corrected in history. | Unavoidable; accept small differences. |
| **`timenow`** | Always repaints. | Do not use. |
| **Strategy `calc_on_every_tick = true`** | History (4 ticks/bar) ≠ realtime. | Keep **false** in the research strategy. |
| **Broker-emulator intrabar path** | Default assumes open → nearer extreme → other extreme → close. | Use explicit ambiguity rules + optional Bar Magnifier (Premium+); report "ambiguous" separately. |
| **Session / day boundaries** | PDH/PDL depend on the feed's daily session (broker server time vs 17:00 New York). | Document the boundary used; test sensitivity. |

## 9. v2 non-repaint checklist (to be applied at implementation time)

1. All engine state changes inside `if barstate.isconfirmed`.
2. Every structural object stores `srcBar` and `knownBar`; logic uses `knownBar`.
3. HTF: only `request.security(sym, tf, expr[1], lookahead = barmerge.lookahead_on)` (or a wrapper that enforces it). No unoffset `lookahead_on`, no bare `lookahead_off` for decision inputs.
4. LTF: only `request.security_lower_tf`, ordering use only, with availability logged.
5. ATR and other scale values used for geometry are **frozen** at the event that created the geometry.
6. No `varip`, no `timenow`, no `barstate.isnew` in logic.
7. Drawings derived from state on the last bar; past-plotting opt-in.
8. Alerts: `alert(..., alert.freq_once_per_bar_close)` inside the confirmed block; `alertcondition` flags only true on confirmed bars.
9. Research strategy: `calc_on_every_tick = false`, fills at next bar open, explicit spread/slippage, optional Bar Magnifier comparison.
10. A replay test: run the indicator in Bar Replay across ≥ 3 sessions and verify that no state label changes after its bar closed (manual procedure; see open questions).

**Audit result for v1.1:** no future leak; realtime/historical consistency in the engine; only visual past-plotting and minor 1M feed-difference exposure. v1.1 is already a good non-repaint reference; v2 must not regress.
