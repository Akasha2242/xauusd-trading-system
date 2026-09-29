# 32 — Deep Lab: TradingView Steps

## A. Parity run (do this first)

1. Open **OANDA:XAUUSD**, **5-minute**, standard candles.
2. Pine Editor → New → paste `XAUUSD_5M_Research_Strategy_v2_3_DEEP_LAB.pine` → **Save** → **Add to chart**. Write down any compiler errors or warnings exactly.
3. Strategy **Settings → Properties**: initial capital 10,000; commission 0; slippage 0; Recalculate "on every tick" **OFF**; "on bar close" **OFF**; **Bar Magnifier OFF**.
4. **Settings → Inputs**:
   - All ENGINE inputs: leave at their defaults.
   - BACKTEST:
     - Backtest start = **31 Aug 2026 00:00**;
     - Backtest end = **29 Sep 2026 23:59**;
     - Estimated spread **0.50**; slippage **0.00**;
     - "Ledger: use 1M data…" ON (default).
   - DEEP LAB: leave the defaults:
     - Tables = ALL;
     - orders follow B0;
     - diagnostics for B0;
     - parity check AUTO (reference 106 trades / −3.02 R).
5. Use the **same chart history** as your earlier A+E run: same plan and, if possible, the same first loaded bar. Early engine state depends on it.
6. Look at the second row of the MAIN table:
   - **BASELINE PARITY: OK** → continue.
   - **BASELINE PARITY FAILED** → stop; do not interpret T1–T5. Send the MAIN table plus the Strategy Tester "Overview".
   - **NOT CHECKED** → the window or costs differ from the reference. Fix step 4, or set "Baseline parity check" to ALWAYS.

## B. Screenshots to send (parity month)

1. **MAIN VARIANT TABLE** (top right): all rows, including the parity row, the paired rows and the knock-on rows.
2. **DIAGNOSTIC TABLE** (bottom left) for **B0**.
3. **WALK-AWAY TABLE** (bottom right) for **B0**.
4. Optional: the DIAGNOSTIC table again with "Diagnostics / walk-away tables for" = **T5 CALENDAR LEVELS** (shows trades by origin).
5. Strategy Tester "Overview" (orders follow B0) as a cross-check.

If the tables overlap, set **Tables** to MAIN, then DIAGNOSTICS, then WALK-AWAY and take one screenshot each. Zoom out if a table is cut off.

## C. Later: long-history runs (research/23 protocol)

1. Load the longest history (scroll left, or use Deep Backtesting on Premium+). Write down the first loaded bar.
2. Compute the DEV / VAL / OOS dates from research/23 §3 **before** running.
3. For each segment set Backtest start/end to the segment dates. Parity will read NOT CHECKED, which is expected. Screenshot the three tables for DEV, then VAL.
4. Do not run OOS until the DEV+VAL decision is written down.
5. Do not change any engine or DEEP LAB threshold between runs. Record every run.

## D. What not to do

- Do not change inputs in the ENGINE groups.
- Do not treat a diagnostic bucket as a filter (research/30 §12).
- Do not combine variants.
- The Aug 31 – Sep 29 month is parity only, not evidence.
