# 33 — Deep Lab Baseline Parity Debug

| | Trades | Net R |
|---|---|---|
| PHASE2 A+E reference (first wave, user-reported) | 106 | −3.02 |
| DEEP LAB B0 (user's TradingView run, window 2026-08-31 00:00 → 2026-09-29 23:59 UTC) | 109 | −4.68 |

**Status:** parity **not** established. The reference was **not** changed.

## 1. What could and could not be done here

- No Pine runtime and no OANDA data are available in this environment. A real bar-by-bar trace needs TradingView.
- What was done:
  1. a complete **static equivalence audit** of B0 against PHASE2 A+E;
  2. a **TRADE TRACE page** added to DEEP LAB (display only), so the trade-by-trade comparison can be done on your chart;
  3. a decisive two-run test (§4) that separates a code difference from a data / run-configuration difference.
- The trade list, the first divergence and the extra/missing trades **cannot be listed here without that run**. Nothing below is guessed trade data.

## 2. Static equivalence audit (B0 vs PHASE2 A+E)

| Area | Result | Method |
|---|---|---|
| Engine `f_engine` | Identical except one line: `iRetestMode == RT_TOUCH` → `e.x.touch`. eB has `touch = false`, which equals PHASE2's default `RT_REJ`. | diff |
| `f_plan` (F-06) | Identical | diff |
| `f_resetEv`, `f_cluster`, `f_lockMeta`, `f_adoptLevel`, `f_track` | Identical | diff |
| `f_adopt` | + `if e.x.cal → f_adoptCal(e)`. eB has `cal = false`, so it never executes for B0. | diff |
| `f_confMeta` | `else` → `else if e.setSrc == SRC_PIV`. eB can only hold PIV or MEM levels (calendar adoption is off), so the branch is taken in exactly the same cases. | diff + reasoning |
| Engine inputs | All ENGINE inputs and defaults are identical, apart from the removed retest-mode input (replaced by `touch = false`). | diff of the input section |
| Mode | eB runs `M_AE = 6`; `f_isA` / `f_isE` are true, as in PHASE2 mode A+E. Adopted levels lock with `M_CTRL = 0` (not clustered), as in PHASE2. | code |
| Shared pivot step | Same order and code as PHASE2: push minor and major pivots, mark broken, then engines. Engines only **read** the pivot arrays; `brokenBar` is written only in `f_markBroken`. **A third engine therefore cannot change what eB sees.** PHASE2 also ran two engines on the same shared arrays. | grep of all writers |
| Per-engine state | Each engine has its own `Eng`, its own `mem` array and its own `EngX`, created in three separate constructors. No object is shared. | code |
| Ledger `f_led` (B0 kind) | Same rules as the PHASE2 main ledger, step by step:<br>• exit fill at open (phase 3);<br>• entry at open with 1R from the actual entry, gap-through-stop excluded;<br>• stop/target ordered by open, then 1M, else AMBIG scored as stop;<br>• thesis / engine exit at the next open;<br>• booking with `(spread + slip × non-limit) / 1R`;<br>• busy check, then `plannedStop > 0`, pointvalue > 0, final target not na.<br>The T2/T4 branches are not reachable for kind 0. | line comparison |
| Signal gate | `evBuyRtcPlan and inWin and sigAllowed`, as in PHASE2 | code |
| Costs | 0.50 / 0.00 defaults; same formula | code |
| `request.*` | 1H/15M/1M identical. Added D and W requests for T5 do not change the chart's bars or eB's inputs. | code |

**Conclusion of the audit:** no code path through which B0's decisions differ from PHASE2 A+E was found. Static analysis cannot rule out a TradingView runtime effect, which §4 tests.

## 3. Run-configuration differences between the two results (not code)

| | PHASE2 reference run (first wave) | DEEP LAB B0 run |
|---|---|---|
| Backtest window input | Default **01 Jan 1970 → 31 Dec 2099**, i.e. *all loaded bars* | **2026-08-31 00:00 → 2026-09-29 23:59 UTC** (new default) |
| Loaded history | Whatever the chart held when run, ending at the run date (first wave reported ≈ 2026-09-28/29) | Whatever the chart holds now |
| Engine warm-up | From the first loaded bar at that time | From the first loaded bar now |

Why these matter:
1. **End of data.** If the reference run's last bar was before Sep 29 23:59 UTC, any B0 signal between that bar and Sep 29 23:59 exists only in the new run. Trades still open at the reference's last bar were not booked there.
2. **Start of data.** The engine's locked levels, memory and clusters depend on the first loaded bar (research/19 §5.8, research/18 case I). A different first bar can change early setups and, through the one-slot rule, later ones.
3. **Window vs all-bars.** With a 1970–2099 window every loaded bar can signal. With the Aug 31 window, bars before Aug 31 00:00 UTC are warm-up only.

Three extra trades totalling −1.66 R are consistent with (1) and/or (2). This is a **hypothesis until §4 is run**. It is not a conclusion.

## 4. Decisive test (TradingView, same chart, same session)

1. Add **PHASE2** (`XAUUSD_5M_Research_Strategy_v2_PHASE2.pine`, unchanged), Mode **A+E**, and set its Backtest start/end to **exactly** the DEEP LAB window (2026-08-31 00:00 → 2026-09-29 23:59). Spread 0.50, slippage 0.00. Read the SUMMARY table: "Trades (valid R)" and "Total R (net / gross)".
2. Add **DEEP LAB** with defaults. Read the MAIN table B0 row.
3. Interpret:

   | PHASE2 now | DEEP LAB B0 | Meaning |
   |---|---|---|
   | = DEEP LAB (e.g. 109 / −4.68) | 109 / −4.68 | **Code parity holds.** The mismatch comes from the data/window, not the implementation. Whether to re-record the reference on today's data is **your decision**; I will not change it. |
   | 106 / −3.02 (or any value ≠ B0) | 109 / −4.68 | **Real implementation difference.** Go to step 4. |

4. If they differ, locate the first diverging trade:
   - DEEP LAB: Tables = **TRADE TRACE**, "for" = B0. It shows 25 trades per page (set "first trade #" for later pages): signal time, side/origin, level, trigger, zone, stop, TP1, TP2, fill time/price, exit, gross/net R.
   - PHASE2: Strategy Tester → **List of Trades** (export if possible). The entry comment carries the stop and target; entry time = the fill bar.
   - Send the first trade that differs and both rows. That identifies the diverging bar, and the engine state can then be traced exactly.

Also useful: run both with the window set to **1970 → 2099** (PHASE2's original default). That reproduces the reference's "all loaded bars" semantics on today's history.

## 5. Change made in this step

- **DEEP LAB:** added the **TRADE TRACE** page and trace-only record fields.
  - New fields on each trade record: TP1, TP2, level, trigger, zone top/bottom, fill time/price, exit time.
  - Input: "TRADE TRACE: first trade #".

  These are written only for display. No engine, ledger, signal, cost or statistic logic changed; a diff of the file shows additions only.
- **No parity "fix" was applied**, because no implementation difference was found. Changing code without a verified cause would risk breaking a correct baseline.

---

## 6. Update — definitive same-window PHASE2 run (user, TradingView)

| Run (window 2026-08-31 00:00 → 2026-09-29 23:59 UTC; spread 0.50, slip 0.00) | Trades (valid R) | Net R | Gross R | Net exp | Net PF |
|---|---|---|---|---|---|
| **PHASE2 A+E** (unchanged strategy) | **103** | **−5.87** | −1.16 | −0.057 | 0.84 |
| **DEEP LAB B0** | **109** | **−4.68** | — | — | — |

**Conclusions**
- The old **106 / −3.02 R** reference came from PHASE2's **all-loaded-history** run (default window 1970 → 2099) on the history loaded at that time. It is **kept here as the historical all-history reference** and is not the parity target for the explicit window.
- The parity target for the explicit reference window is now **103 trades / −5.87 R net**. This is the DEEP LAB default (`Reference B0 trades` / `Reference B0 net total R`). With the current B0 (109 / −4.68) the banner will correctly show **BASELINE PARITY FAILED**. The target was changed to the correct reference, **not** to make parity pass.
- There is a **genuine B0 mismatch on the same chart and window**. The static audit (§2) found no differing decision path, so the cause must be located from the trades themselves.

## 7. Trade-by-trade trace (both strategies, identical columns)

- **PHASE2** (display-only addition, committed separately): Statistics page **TRADE TRACE**, input "TRADE TRACE: first trade #". It lists the **experiment** ledger's trades.
- **DEEP LAB:** Tables **TRADE TRACE**, "Diagnostics / walk-away / trace tables for" = **B0 BASE CLOSE**, input "TRADE TRACE: first trade #".

Both show 25 trades per page, chronological, with the same 15 columns:
#, signal (RTC close, UTC), side / origin, level, trigger, entry zone, stop, TP1, TP2, entry fill time, fill price, exit type, exit time / price, gross R, net R.

**The first row that differs identifies the diverging setup**:
- a different signal time means a different signal or a different busy slot;
- the same signal with a different level, zone or stop means the engine state diverged earlier;
- the same entry with a different exit means a ledger difference.

The audit continues from that row.

## 8. Areas already audited statically (no difference found)

- **Signal gate:** `evBuyRtcPlan and inWin and sigAllowed`, computed after the engines.
- **Ledger steps:**
  - one-trade slot / busy skip; pending entry; next-open fills;
  - stop / target / ambiguous ordering (open, then 1M, else scored as a stop);
  - thesis / engine exit scheduling; gap-through-stop exclusion; cost formula.
- **Engine behaviour:** setup expiry, TP before retest (not chased), reset timing. The engine code is identical apart from the per-engine touch flag, which is false for B0.
- **Engine state and isolation:**
  - `EngX` defaults are `touch = false` and `cal = false`.
  - Each engine has its own memory list.
  - The shared pivot arrays are written only in the shared step.
  - Ledgers never write engine state, and T1–T5 ledgers cannot block B0: each ledger has its own slot.
- **Lifecycle:** PHASE2's experiment engine and DEEP LAB's eB run the same `f_engine` → `f_plan` sequence on every confirmed bar, whatever the trade state.

---

## 9. Resolution — parity PASSES

The 103 / −5.87 R PHASE2 result in §6 is an **invalid parity comparison**: that run's Backtest start had been set to **2026-08-31 23:30** by accident, instead of 00:00.

With PHASE2 A+E corrected to **2026-08-31 00:00 → 2026-09-29 23:59 UTC**, spread 0.50, slippage 0.00 (user's TradingView runs, same chart):

| Run | Trades (valid R) | Net R |
|---|---|---|
| PHASE2 A+E | **109** | **−4.68** |
| DEEP LAB B0 | **109** | **−4.68** |

**B0 parity PASSES.** No implementation difference existed; the static audit (§2, §8) was correct.

Reference history, all kept for the record:

| Value | Status |
|---|---|
| 106 / −3.02 R | Older all-loaded-history run (window 1970 → 2099). Not comparable. |
| 103 / −5.87 R | **Invalid** — accidental 23:30 start time |
| **109 / −4.68 R** | **Current parity reference** (DEEP LAB default) |

No trading, engine or experiment logic was changed at any point of this debug.
