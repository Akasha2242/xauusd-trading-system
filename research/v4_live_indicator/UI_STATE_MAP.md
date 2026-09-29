# UI STATE MAP — how v4 turns the (unchanged) engine state into one user lifecycle

The internal state machine is untouched. v4 reads it and shows three lines in the CURRENT ACTION panel:
- **HEADLINE**
- **STATUS**
- **ACTION**

It also shows one short status tag above the last candle.

**Colours:**

| Colour | Meaning |
|---|---|
| Green | BUY |
| Red | SELL |
| Grey | WAIT |
| Orange | warning / wait for confirmation / do not enter |

**No probabilities or confidence percentages anywhere.**

## Lifecycle (panel)

| Engine condition (read-only) | HEADLINE | STATUS | ACTION (orange = warning) |
|---|---|---|---|
| no setup, not XAUUSD 5M | SIGNALS OFF | Designed for XAUUSD 5M only | NO SETUPS ON THIS CHART |
| no setup; a setup ended ≤ 6 bars ago | INVALIDATED / EXPIRED / MISSED — DO NOT CHASE / FINAL TARGET REACHED / SETUP ENDED / OUTCOME UNKNOWN (SAME BAR) | Last setup ended N bars ago | NO ACTIVE ENTRY — WAIT FOR THE NEXT SETUP |
| `ST_BUY_ARMED` (close near the BUY trigger) | BUY WATCH | Price is near the BUY breakout trigger | NOT AN ENTRY — a 5M CLOSE above X only STARTS a setup |
| `ST_SELL_ARMED` | SELL WATCH | Price is near the SELL breakout trigger | NOT AN ENTRY — a 5M CLOSE below X only STARTS a setup |
| `ST_WAIT` / `ST_RANGE` / new swing needed | WAIT | No active setup / Price inside the structure range / Waiting for a new confirmed swing | NO ACTIVE ENTRY |
| setup, breakout confirmed, not moved away | 🟢 BUY SETUP / 🔴 SELL SETUP | BREAKOUT CONFIRMED — waiting for move-away | DO NOT ENTER — price must first reach \<move-away\>, then return |
| moved away, not near the zone | … SETUP | RETEST ZONE ACTIVE — waiting for the retest | DO NOT ENTER YET — wait for price to return to the zone |
| `ST_*_RETEST` (near the zone) | … SETUP | RETEST ZONE ACTIVE — price near the zone | DO NOT ENTER YET — wait for a zone touch + 5M close above / below \<broken level\> |
| engine ZONE HIT, **or** the live candle is already inside the zone after the move-away | … SETUP | ZONE HIT (live candle) | **WAIT FOR COMPLETED 5M REJECTION — DO NOT ENTER YET** |
| pre-confirmation, price at / beyond the SL reference | … SETUP | Price is at / beyond the SL reference | SETUP FAILING — DO NOT ENTER |
| RTC, plan incomplete | BUY — NO TRADE | Retest confirmed, but the plan is incomplete | **NO TRADE — NO VALID STRUCTURAL STOP / NO VALID TP1 / …** |
| RTC + valid plan, before the next bar opens | 🟢 **BUY CONFIRMED** | Confirmed on the last 5M close | **ENTRY: NEXT 5M OPEN / LIVE MARKET** |
| RTC + valid plan, the next bar has opened | BUY CONFIRMED | Confirmed N bars ago | ENTRY REFERENCE x (5M OPEN AFTER CONFIRMATION) |
| … and TP1 touched after the confirmation | BUY CONFIRMED | … | **TP1 REACHED — DO NOT CHASE** |
| … and price at / beyond SL | BUY CONFIRMED | … | **SETUP INVALID — PRICE AT / BEYOND SL — DO NOT ENTER** |
| … and ≥ 50 % of the way to TP1, or ≥ 1 ATR beyond the entry | BUY CONFIRMED | … | **DO NOT CHASE — P % TO TP1, X ATR FROM ENTRY** |
| … and more than 12 bars old | BUY CONFIRMED | … | **OLD SIGNAL (N BARS) — DO NOT CHASE** |

**Rules behind the table:**
- **Priority when several warnings apply:** TP1 reached > at / beyond SL > do not chase > old signal.
- **The only "entry allowed" state** (`v4Go`): CONFIRMED + valid plan + TP1 not touched + not beyond SL + not chased + not old.
- **"Live candle"** conditions use the realtime bar and are display-only. They never create, confirm or block anything. The engine still decides only on the completed 5M close.

## Your lifecycle names → v4

| Requested status | Shown as |
|---|---|
| WAIT | WAIT |
| BUY WATCH / SELL WATCH | BUY WATCH / SELL WATCH (idle triggers are always drawn as BUY / SELL WATCH lines) |
| BUY / SELL BREAKOUT CONFIRMED + WAIT FOR MOVE-AWAY | SETUP · BREAKOUT CONFIRMED — waiting for move-away |
| WAIT FOR RETEST / RETEST ZONE ACTIVE | SETUP · RETEST ZONE ACTIVE — waiting for the retest / price near the zone |
| ZONE HIT — WAIT FOR 5M CLOSE | SETUP · ZONE HIT · WAIT FOR COMPLETED 5M REJECTION — DO NOT ENTER YET |
| BUY / SELL CONFIRMED | BUY / SELL CONFIRMED |
| NO TRADE — reason | BUY / SELL — NO TRADE · NO TRADE — reason |
| INVALIDATED / EXPIRED / MISSED — DO NOT CHASE / FINAL TARGET REACHED | shown for 6 bars after the engine ends the setup |
| TP1 REACHED — DO NOT CHASE | CONFIRMED · TP1 REACHED — DO NOT CHASE |

## Chart drawings (LIVE CLEAN)

| Situation | Drawn |
|---|---|
| Idle | **BUY WATCH** dashed green line at the locked BUY trigger. **SELL WATCH** dashed red line at the locked SELL trigger. Each label has the price, the distance from price, and "🔒 N bars" (lock age). Faint grey RESISTANCE / SUPPORT reaction areas are marked "not a sell / not a buy". |
| Setup (any stage) | **One** retest-zone box, drawn with the exact engine zone: "BUY RETEST ZONE low – high — status". The locked BREAKOUT TRIGGER is a dashed line, labelled "(broken — NOT an entry)" before confirmation. Before the move-away, the MOVE-AWAY level is a dotted line. |
| Before confirmation | **POTENTIAL SL / TP1 / TP2**: dotted lines at the frozen setup values, with R measured from the frozen zone middle. |
| Zone hit | Zone border and text turn orange: "ZONE HIT: WAIT FOR 5M CLOSE". |
| Confirmed | Solid **ENTRY** (white), **SL**, **TP1**, **TP2**, with R to each target. There is a "BUY ✓ / SELL ✓" marker on the confirmation candle. Before the next open, the entry label reads "ENTRY REF x (confirmation close — fill = NEXT 5M OPEN)". |
| No structural stop / target | Orange "NO VALID STRUCTURAL STOP — NO TRADE" / "NO VALID TARGET — NO TRADE". |

**Collision rule:** right-side price labels closer than 0.25 ATR are merged into one label (e.g. "TP2 … · TP1 …") instead of overlapping.

## Alerts

**Transition alerts.** Each fires once, on the completed bar where the transition happened.

| Alert | Source |
|---|---|
| BUY / SELL WATCH | `evBuyArmed` / `evSellArmed` |
| BUY / SELL BREAKOUT CONFIRMED | `evBuyConf` / `evSellConf` |
| BUY / SELL RETEST ZONE ACTIVE | `evBuyMoved` / `evSellMoved` |
| BUY / SELL ZONE HIT — WAIT FOR 5M CLOSE | `evHit` and not `evRtc` |
| **BUY / SELL CONFIRMED** | `evBuyRtcPlan` / `evSellRtcPlan` |
| NO TRADE — RETEST WITHOUT A VALID PLAN | RTC without a valid plan |
| **SETUP INVALIDATED** | `evBuyInv` / `evSellInv` |
| SETUP EXPIRED | `evExpired` |
| MISSED — TARGET REACHED WITHOUT RETEST | not-chased reset |
| TP1 REACHED | first completed bar that touches TP1 after confirmation |
| FINAL TARGET REACHED | the engine's final-target reset |
| DO NOT CHASE / SIGNAL STALE | the bar the signal becomes old or chased |

**Live ZONE HIT alert (`alert()`).** Realtime, once per bar, as soon as price enters the zone: "NOT CONFIRMED YET".

**One human-readable `alert()` per completed bar.** It combines every event of that bar.
- CONFIRMED includes: entry reference = next 5M open (with the confirmation close), zone, SL, TP1, TP2, TP1 / TP2 R:R, signal age 0, mode.

**Optional JSON `alert()` (default OFF).** Fields: `symbol`, `timeframe`, `direction`, `event`, `trigger`, `zone_top`, `zone_bottom`, `confirmation_close`, `entry_reference` (`"next_5m_open"`), `stop`, `tp1`, `tp2`, `rr1`, `rr2`, `signal_age`, `mode`, `note`. No broker, no orders.
