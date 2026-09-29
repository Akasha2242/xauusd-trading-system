# 31 — Deep Lab Implementation Notes

**File:** `XAUUSD_5M_Research_Strategy_v2_3_DEEP_LAB.pine` (Pine v6 `strategy()`, 2112 lines, CRLF).
**Spec:** `research/30_deep_lab_test_spec.md`, unchanged. No threshold, definition, timing or pass/fail rule was altered.
**Status:** STATIC REVIEW PASSED — REQUIRES TRADINGVIEW COMPILATION.
**Not modified:** v2.2 live indicator, PHASE2 strategy, and all earlier files.

## 1. Architecture

| Layer | What runs | Source |
|---|---|---|
| Shared pivot step | Pivot storage + broken-marking, once per completed bar | PHASE2, verbatim |
| **3 engines in parallel** | **eB** = A+E, 5M close rejection · **eT** = A+E, touch · **eC** = A+E, close rejection + calendar/Asian levels | PHASE2 `f_engine`, verbatim except the three `[LAB]` hooks (§2) |
| **6 ledgers in parallel** | B0 (eB) · T1 (eT) · T2 (eB) · T3 (eB) · T4 (eB) · T5 (eC) | `f_led` = the PHASE2 ledger rules plus the T2/T4 extensions |
| Orders | TradingView orders mirror **one** ledger (input, default **B0**) | — |
| Tables | MAIN, DIAGNOSTICS, WALK-AWAY; computed on the last bar from the ledgers | — |

**All six variants run at the same time. None has to be selected.** Only two things are selectable:
- which ledger drives TradingView's own orders;
- which ledger the diagnostics / walk-away tables describe.

T2, T3 and T4 change only the execution layer, so they share engine eB with B0. Only T1 (different retest rule) and T5 (different level set) need their own engines.

## 2. Engine hooks (the only differences from PHASE2 A+E; verified by diff)

1. `else if iRetestMode == RT_TOUCH or rejClose` → `else if e.touch or rejClose`. eB and eC use `touch = false`, which is the PHASE2 default (close rejection); eT uses `touch = true`. The global retest-mode input was removed.
2. `f_adopt` calls `f_adoptCal(e)` after A's memory adoption, **only if `e.cal`** (eC only).
3. `f_confMeta` pushes a consumed level into A memory only when `e.setSrc == SRC_PIV`. For A+E this is identical to PHASE2, which pushed every non-MEM level, and only PIV/MEM exist there. For T5 it keeps calendar levels out of memory, per spec §7.

**Compiler-limit fix (after the first TradingView compile).**
- TradingView rejected `Eng.new` with 260 external elements (limit 254). The 21 lab fields had been added directly to `Eng`, making 133 fields.
- They are now grouped in a separate object `EngX`: `touch`, `cal`, the six `used*` values, the six adoption counters, and the seven D2/D3 breakout fields.
- `Eng` has one new field `x`, giving 113 fields (PHASE2 compiled with 112). All references were renamed `e.<field>` → `e.x.<field>`.
- The three constructors pass `x = EngX.new(...)`.
- This was a rename-only change, verified by diff. No logic changed.

Removed from PHASE2: the CONTROL shadow engine, the mode selector, the diagnostic/comment layer and the old statistics. The engine for eB is therefore exactly PHASE2's A+E engine.

## 3. Variants (research/30 §1–§7)

| Variant | Implementation |
|---|---|
| **B0** | eB signals (`evBuyRtcPlan/evSellRtcPlan` and in-window and symbol/TF allowed). Ledger rules as PHASE2: <br>• entry at the next open; hard stop at `setInv`; final-target limit; <br>• same-bar stop+target resolved by open, then 1M, else AMBIG scored as a stop; <br>• thesis / engine-end exit at the next open; gap-through-stop excluded; <br>• costs `(spread + slip × non-limit fills) / 1R`; one trade at a time, busy signals skipped. |
| **T1** | eT signals (touch engine), same ledger. |
| **T2** | A B0-valid signal at bar *t* becomes a candidate. At the close of *t+1* it is taken only if all hold:<br>• eB still holds the same setup (same direction, `setRtc`, same `setRtcBar`), so it was not reset or invalidated on *t+1*;<br>• d·(close − close_t) > 0;<br>• TP1 not touched on *t+1*;<br>• d·(close − setInv) > 0.<br>Entry at the open of *t+2* with the frozen stop/target. The key stays the RTC bar's key, so common setups are matched as "changed". The D1 session is re-stamped to *t+1*. Counts: candidates, continuation failed, skipped busy. |
| **T3** | B0 signals with `isRoll` removed. `isRoll` = open time 16:30–18:29 America/New_York. |
| **T4** | B0 execution. After entry bar *e*, MFE (price) is updated on every bar that did not end the trade intrabar. At the close of `bar_index − entryBar == 5` (bars *e…e+5*), if the trade is still open, no thesis/engine exit was triggered, and MFE < 0.5 × 1R, then exit at the next open with code TIME (two non-limit fills). |
| **T5** | eC signals. Levels:<br>• PDH/PDL and PWH/PWL via `request.security("D"/"W", [high[1], low[1]], lookahead_on)`;<br>• ASH/ASL = high/low of bars opening 20:00–23:59 NY, final at the first bar opening ≥ 00:00 NY, valid on that NY date while outside the next window.<br>Adoption: nearest eligible level beyond the close and nearer than the locked level. na-safe `(na(used) or v != used)`. Every source holding the same value is marked used. Locked via `f_adoptLevel(…, M_CTRL)`, so it is never clustered. Not flipped into memory. Adoption counts are shown by source; trade origin is shown in the diagnostics. |

## 4. Diagnostics (descriptive only; none is read by any decision)

- **D1 session:** New York minute of the signal-bar open. Buckets: ROLL 990–1109, ASIA ≥ 1200, LONDON 120–299, NY 420–599, LC 600–719, OTHER.
- **D2 / D3:** frozen per engine at the close of the breakout bar (`f_boDiag`, triggered by `evBuyConf/evSellConf`). Formulas are exactly spec §5/§8, using `atr[1]`, `high[2]`/`low[2]`, the 12-bar range of b−12…b−1 and `sma(atr,288)[1]`. They are copied into each trade record at the signal.
- **D5 at the signal bar:**
  - 1H/15M = the FIXED `f_htfStructure(2,2)` (`[1]` + `lookahead_on`), aligned/neutral/against;
  - 5M = `f_classify` of the last two confirmed major pivot highs/lows;
  - volatility = `atr[1]/sma(atr,288)[1]`;
  - side.
- **Trade origin:** PIVOT, MEMORY, PDH, PDL, PWH, PWL, ASIA HIGH, ASIA LOW.
- **D4 walk-away (`f_wa`):** for each booked trade, on completed bars *k* = 1…48 after exit:
  - WA at k = 1, 3, 6, 12;
  - best / worst move over 1–12 (trade direction, R);
  - target reached ≤ 48 / stop reached ≤ 48;
  - `waDone` at k = 48.

  Values are written only into the trade record, which no ledger or engine reads. Unfinished windows count as PENDING and are excluded from averages until their bar is reached.

## 5. Statistics

- **Per ledger:**
  - trades (valid R), net / gross expectancy, net PF, DD R, ΣR, win % (net R > 0);
  - BUY / SELL expectancy, average win / loss, halves (chronological), expectancy without the best 5;
  - SD, SE = SD/√n;
  - net expectancy at spread 0.75 (current slippage) and at 1.00 + 0.10, recomputed per trade from its own 1R.
- **Paired vs B0:** keys = RTC bar + side (binary search over chronologically sorted keys).
  - introduced, removed, and common-changed trades, each with ΣR;
  - ΣΔR;
  - zΔ = ΣΔR / (SD_B0 · √(nI + nR + nC)).

  "PASS z ≥ 2.6?" is shown with the reminder that §6 and OOS still apply.
- **Knock-on (spec §0):**
  - **T3:** direct = removed B0 trades whose signal was in the rollover window. Knock-on removed = other removed trades. Knock-on introduced = T3-only trades.
  - **T4:** direct = common trades that T4 exited by TIME (ΣΔR). Knock-on introduced / removed = non-common trades.
- **Parity (spec §1):**
  - **Check:** B0 valid-R trades within ±1 of 106 and ΣR within ±0.30 of −3.02.
  - **When:** AUTO (window = reference ±1 day and costs 0.50/0.00), or ALWAYS.
  - **On failure:** a large red row "BASELINE PARITY FAILED — DO NOT INTERPRET EXPERIMENTS".
  - The ±1 / ±0.30 tolerance is the only number not in research/30, because the spec said "material" without a value. It can be edited as a constant.

## 6. Non-repaint audit

| Item | Result |
|---|---|
| `ta.pivothigh/low` | Unchanged; pivots are used from `confBar`. E admits `confBar <= bar_index`. D5 5M uses stored confirmed pivots. |
| `request.security` | 1H/15M `[1]` + `lookahead_on` (unchanged). **New:** D and W `[high[1], low[1]]` + `lookahead_on` = the last completed feed day/week. |
| `request.security_lower_tf` | Unchanged; 1M only orders same-bar events inside an existing setup or trade. |
| Offsets | `close[1]` (engine, unchanged); `atr[1]`, `high[2]`, `low[2]`, `ta.highest/lowest(…,12)[1]`, `sma(atr,288)[1]`: all past bars. |
| `barstate.isconfirmed` | Engines, ledgers, Asian accumulation and walk-away all run on confirmed bars. `calc_on_every_tick = false`. |
| Calendar boundaries | D/W follow the feed's own sessions (OANDA daily roll). The value switches at the start of the new period and is constant within it. |
| Asian boundaries / DST | `hour/minute(time, "America/New_York")` on bar **open** times (IANA zone, DST-aware). Accumulated only from completed bars. Final only after the window closes. Invalid during the next window and on other NY dates. |
| Walk-away | Uses bars after the exit **by design**. Stored only in records; no decision reads a record. |
| `timenow` / `varip` | Not used. |

## 7. Pine limitations / risks to verify

1. Three engines + six ledgers is ≈ 1.5× PHASE2's engine load. If TradingView reports a loop/time limit, report it. The first thing to reduce would be the **pivot memory (200)**, never the variant logic.
2. **Nested arrays** are not allowed in Pine, so per-variant results are stored flat (stride 19 / 12).
3. **Tables are rebuilt on the last bar.** With ALL pages the three tables may overlap on small screens; switch the "Tables" input.
4. **Strategy Tester P/L** follows only the selected ledger and uses TradingView's own fills (Bar Magnifier OFF). It can differ from the R ledger on ambiguous bars. The R ledger is primary.
5. **Parity depends on loaded history** (the dataset start changes early engine state), as noted in research/19/23.
6. **Adoption counters** for T5 count over all loaded bars, not only the window.
