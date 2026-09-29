# CHANGELOG — XAUUSD 5M Structure Zones v4 LIVE (from v3.1.2 CHANNEL LIVE)

## ENGINE CHANGES

**NONE.**
- Engine code is byte-identical to v3.1.2.
- All engine inputs keep the same defaults, options and bounds.
- The default is still **5M CLOSE REJECTION**. TOUCH ENTRY is still the rejected, non-default option.

See ENGINE_PARITY_REPORT.md.

## DISPLAY / UI CHANGES

- **One CURRENT ACTION panel** (top right) replaces the two v3.x panels (compact dashboard + v3.1 panel), which showed overlapping, differently worded status.
  - It has a large HEADLINE, a STATUS line and an ACTION line (orange when it is a warning).
  - Then triggers or setup values, and a context summary row.
  - It ends with a one-line footer: "Research status: signal profitability not validated."
- **One lifecycle wording** everywhere: WAIT → BUY / SELL WATCH → SETUP (breakout / retest zone active / zone hit) → CONFIRMED / NO TRADE → INVALIDATED / EXPIRED / MISSED / TP1 REACHED / FINAL TARGET. See UI_STATE_MAP.md.
- **BREAKOUT TRIGGER vs ENTRY / RETEST ZONE are now visually separate.**
  - The trigger is a dashed line: "BREAKOUT TRIGGER 🔒 x (broken — NOT an entry)".
  - The zone is one box: "BUY RETEST ZONE low – high — status".
  - Idle triggers are labelled "BUY WATCH — breakout ABOVE x" / "SELL WATCH — breakout BELOW x", with distance from price and lock age.
- **Trigger locking made visible:** "🔒 locked · N bars" in the panel and on the labels. Values come from the engine's locked levels only; nothing is computed from current price.
- **POTENTIAL vs confirmed values.**
  - Before confirmation, SL / TP1 / TP2 / R are labelled POTENTIAL and drawn dotted.
  - They are frozen at the breakout, and the potential entry is the frozen zone middle. v3.1.2 already used the zone midpoint; v4 labels it clearly and **stops showing the live-price "R:R now" in LIVE mode** (still in AUDIT).
- **Execution reference.**
  - At the confirmation close: "ENTRY: NEXT 5M OPEN / LIVE MARKET".
  - From the next bar: ENTRY = that bar's open (fixed once the bar opens; no repaint). The confirmation close is shown separately.
  - R to TP1 / TP2 uses that reference.
- **Loud warnings:**
  - ZONE HIT — WAIT FOR COMPLETED 5M REJECTION — DO NOT ENTER YET (also on the live candle as soon as price enters the zone);
  - DO NOT CHASE;
  - OLD SIGNAL;
  - TP1 REACHED — DO NOT CHASE;
  - SETUP INVALID / FAILING — DO NOT ENTER;
  - NO TRADE — reason.
- **SL / TP / ENTRY lines** extend right with exact prices.
- A **status tag** sits above the last candle (option).
- **Label collision handling:** right-side labels closer than 0.25 ATR are merged into one label, e.g. TP1 / TP2 only cents apart.
- **LIVE CLEAN is actually clean.** No state codes, counters, cluster / memory internals or history markers.
  - The quieter context defaults are PDH / PDL on, and day open, Asia / London ranges and sweep markers off.
  - The structural channel shows the current channel only (history "Current Only"); change it in settings.
- **AUDIT / DEBUG** keeps the full v3.1.2 technical dashboard (bottom left), the detailed drawings, the historical event markers and the memory levels.
- **Context summary row:** 5M structure · channel direction and position · premium / discount · session · near PDH / PDL. Information only.
- **Settings regrouped:**

| Group | Name |
|---|---|
| 1 | LIVE DISPLAY |
| 2 | STRUCTURE ENGINE |
| 3 | ENTRY / RETEST |
| 4 | TARGET / INVALIDATION |
| 5 | RISK ESTIMATE |
| 6 | CONTEXT |
| 7 | STRUCTURAL CHANNEL |
| 8 | ALERTS |
| 9 | DEBUG / TESTING |

- **Settings merged into one "Display mode":** the separate "UI Mode" and "Display mode" become one setting.
- **Settings removed** (they were duplicates): "Show dashboard" (the panel toggle replaces it), the old PDH / PDL overlay (the context layer has it), and the R:R box.
- **Risk panel.** Optional, default off. Account size, risk %, risk $, stop distance + spread, estimated lot rounded down to the lot step, and "MANUAL ESTIMATE — NOT BROKER DATA".

## ALERT CHANGES

- The 32 v3.1.2 alertconditions are replaced by **17 clear one-time transition alerts**:
  - BUY / SELL WATCH;
  - BREAKOUT CONFIRMED;
  - RETEST ZONE ACTIVE;
  - ZONE HIT — WAIT FOR 5M CLOSE;
  - **BUY / SELL CONFIRMED** (with zone, SL, TP1, TP2, R, mode);
  - NO TRADE;
  - **SETUP INVALIDATED**;
  - SETUP EXPIRED;
  - MISSED;
  - TP1 REACHED;
  - FINAL TARGET REACHED;
  - DO NOT CHASE / SIGNAL STALE.
- **One human-readable `alert()` per completed bar.** It combines that bar's events; CONFIRMED carries the whole plan.
- **Live ZONE HIT `alert()`:** realtime, once per bar, "NOT CONFIRMED YET".
- **Optional JSON `alert()`** for future automation (default off). No broker execution, no orders.
- **Existing v3.1.2 alerts are untouched** because v3.1.2 is unchanged. Alerts must be re-created on v4.

## BUG FIXES

- **Engine:** none needed. No engine bug was found.
- **Display issues fixed:**
  - Two panels showed the same setup with different wording and different "entry" references.
  - The v3.1 plan label and the level labels overlapped near price.
  - Near-identical TP1 / TP2 labels were drawn on top of each other.
  - The confirmation close was presented as "ENTRY" although the executable price is the next 5M open.
