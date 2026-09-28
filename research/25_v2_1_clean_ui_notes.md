# 25 — v2.1 CLEAN: UI / Usability Notes

**File:** `XAUUSD_5M_Structure_Zones_v2_1_CLEAN.pine.txt` (Pine v6 `indicator()`, 1697 lines, CRLF).
**Base:** `XAUUSD_5M_Structure_Zones_v2_EXPERIMENTAL.pine.txt`, which is unchanged.
**Status:** STATIC REVIEW PASSED — REQUIRES TRADINGVIEW COMPILATION.
**Scope:** display, wording and alert text only.
- The A+E structure engine and its helpers are byte-identical to v2 (verified by diff).
- F-01 … F-07, the state machine, one active setup at a time, targets, invalidation, trade-plan validity, expiry, no-chase, HTF context and 1M sequencing are unchanged.

## 1. UI Mode (new, default COMPACT LIVE)

| Mode | Chart | Dashboard |
|---|---|---|
| **COMPACT LIVE** | **Idle:** "BUY WATCH" / "SELL WATCH" trigger lines plus faint, unlabeled reaction zones. **Setup active:** entry box, SL line, TP1 line, TP2 line (if any) and a faint trigger line. No EMA, no history markers, no origin text. | Small table (below) |
| **DETAILED / DEBUG** | The full v2 drawings (origin tags, cluster edges, memory candidates in AUDIT mode) | The full v2 dashboard, plus: Simple Status, Entry Model warning, SL/TP distance row |

## 2. Retest default

The option labels were renamed; both rules are **unchanged**:
- `TOUCH ENTRY — AGGRESSIVE / EXPERIMENTAL` = the v2 TOUCH ONLY rule. This is now the **default**.
- `5M CLOSE REJECTION — CONSERVATIVE / TESTED MODE` = the v2 CLOSED-CANDLE REJECTION rule.

**What touch means.** The engine still runs only on **completed** 5M bars. A completed bar that touches the entry zone (after move-away, without TP1 on the same bar) confirms the retest at that bar's close. There is no intrabar or tick-level signal.

**Disclosure (DETAILED mode).** It shows:
- "TOUCH ENTRY = EXPERIMENTAL / NOT BACKTESTED AGAINST CURRENT A+E RESULTS";
- "TOUCH ENTRY WAS NOT THE ENTRY MODEL USED IN THE EXISTING A+E BACKTEST".

The A+E results (net −0.028 R/trade after 0.50 spread) were produced with 5M close rejection. No profitability claim is made for touch entry.

## 3. Compact dashboard (≤ 11 rows)

A warning row is added only if the chart is not XAUUSD 5M.

**Idle**
```
XAUUSD v2
STATUS        WAIT | BUY SETUP FORMING | SELL SETUP FORMING | INVALIDATED | MISSED — DO NOT CHASE | EXPIRED
BUY TRIGGER   4125.20
SELL TRIGGER  4110.30
ANALYSIS ONLY
```

**Setup active**
```
XAUUSD v2
BUY | SELL                (strong colour only after a valid confirmation)
STATUS   WAITING FOR ENTRY
ENTRY    4112.00 – 4114.00
SL       4106.00   -0.16%
TP1      4121.00   +0.19%
TP2      4128.00   +0.36%       (N/A if none; "(PROJ)" if projected)
R:R      1 : 1.4               (N/A if not computable)
ANALYSIS ONLY
```

## 4. Status wording (display only)

| Internal | Shown |
|---|---|
| WAIT / WAIT — RANGE | WAIT |
| BUY / SELL ARMED | BUY SETUP FORMING / SELL SETUP FORMING |
| BREAKOUT CONFIRMED, RETEST READY | WAITING FOR ENTRY |
| MOVED AWAY | WAITING FOR RETEST |
| ZONE HIT | ENTRY ZONE HIT |
| RETEST CONFIRMED + valid plan | BUY / SELL |
| RETEST CONFIRMED without valid plan | NO VALID TRADE PLAN (F-06 preserved) |
| Invalidated / TP without retest / expired | INVALIDATED / MISSED — DO NOT CHASE / EXPIRED (shown for 6 bars after the event, then WAIT) |

## 5. Entry box and lines (compact)

- **Box colour:** green for BUY, red for SELL.
- **Box text:**
  - first line: `BUY ZONE` / `SELL ZONE` before confirmation;
  - after confirmation: `BUY` / `SELL` (or `… — NO VALID PLAN`);
  - then `SL -x.xx%`, `TP1 +x.xx%` and `TP2 +x.xx%` (TP2 only if it exists).
- **Lines:** `SL 4123.62`; `TP1 4110.87 (+0.15%)`; `TP2 4102.20 (+0.36%)`, with ` (PROJ)` for projected targets.

## 6. Percentages and R:R (price distance — never probability)

- **Entry reference:**
  - before RETEST CONFIRMED: entry-zone midpoint `(top + bottom) / 2` (an estimate);
  - after: `setRtcClose`.
- **Distances:** `% = |level − ref| / ref × 100`. SL is shown with `−` and TP1/TP2 with `+`, on both sides; they are loss/reward distances.
- **R:R** = `(dir × (TP1 − ref)) / (dir × (ref − SL))`, shown only if both are > 0; otherwise N/A.
- **Guards:** `na` inputs or ref ≤ 0 give no value, so there is no division by zero.
- **Mirroring:** BUY/SELL use `dir = ±1` throughout.

## 7. Alerts

- **All v2 `alertcondition`s are unchanged.**
- **New input** "Easy-to-read alert() text for BUY / SELL" (default ON). On a RETEST CONFIRMED with a **valid** trade plan, `alert()` sends:
  ```
  *** SELL *** XAUUSD 5m
  Entry zone: xxxx–xxxx
  SL: xxxx
  TP1: xxxx
  TP2: xxxx
  Touch entry (experimental, confirmed on a completed 5M bar).   (touch mode only)
  Analysis only.
  ```
  It replaces the detailed `alert()` text for that one event. All other events keep the detailed text.
- No webhook or broker code.

## 8. Static review

| Check | Result |
|---|---|
| Pine v6 syntax | Identifiers, user-function arity, indentation and continuation lines checked mechanically. Not compiled. |
| Engine | The helper and engine region from `[v2] A + E HELPERS` to the trade-plan block is identical to v2 (diff = 0). Only the retest option *labels* and the *default* changed. |
| One active setup | Unchanged (single frozen setup). |
| Non-repaint | No new `request.*`, no new offsets. UI values derive from frozen setup state. The end-status memory updates only on confirmed bars. Drawings and table are drawn on the last bar only. |
| Division / na | Guarded as in §6. Missing SL/TP shows N/A and draws no line. |
| Limits | Compact table ≤ 11 rows (table allocated 72). Compact drawings ≤ 6 lines + labels and 2 boxes. |
| Mode switching | Detailed drawings run only when `not compact`; the compact block only when `compact`. History markers and EMA are hidden in compact. |

## 9. Known limitations

- Touch entry is untested against the A+E results.
- "Touch" is evaluated when the 5M bar closes, so the chart can show the touch before the status changes.
- End statuses (MISSED / EXPIRED / INVALIDATED) are display-only and last 6 bars.
- All v2 limitations (`research/24`) still apply. The indicator remains **EXPERIMENTAL — NOT VALIDATED PROFITABLE**.
