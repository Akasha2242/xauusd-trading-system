# 19 — Strategy Mapping: v1.1 FIXED indicator → research strategy

**Strategy file:** `XAUUSD_5M_Research_Strategy_v1_1_FIXED.pine` (Pine v6, `strategy()`, 1200 lines, CRLF).
**Source of the engine:** `XAUUSD_5M_Structure_Zones_v1_1_FIXED.pine.txt` (unchanged).
**Status:** STATIC REVIEW PASSED — REQUIRES TRADINGVIEW COMPILATION.

## 1. What was ported and how fidelity was checked

The strategy contains the FIXED indicator's engine **verbatim**:

| Block | Treatment |
|---|---|
| Constants, `Pivot` type, engine helpers (`f_dist`, `f_pushP`, `f_markBroken`, `f_invFresh`, `f_target`, 1M ordering helpers, …) | Copied verbatim |
| Engine inputs | Same names, **same defaults**; display/alert/dashboard inputs removed |
| `iCompat` (v1 compatibility mode) | Fixed to `false` (FIXED behaviour) |
| `iShowTargets` | Fixed to `true` (a trade plan requires targets) |
| Series (ATR, pivots, windows, symbol/TF gate) | Verbatim (display-only EMA/volume removed) |
| Persistent state + complete engine block (`if barstate.isconfirmed …`) | **Verbatim**, plus 7 added lines tagged `// [STRATEGY PORT] counter` that only set event flags for statistics |
| F-06 trade-plan block (`tradePlanValid`, `planGap`, RTC-with/without-plan events) | Verbatim |
| 1H/15M `request.security` context, drawings, dashboard, alerts | **Not ported**: they never influence the engine (context/display only). Omitting them cannot change any engine decision. |

Fidelity check performed in this session: a line diff of the engine block and the trade-plan block between the FIXED indicator and the strategy, excluding the tagged counter lines, returned **0 differing lines**.

One shared-array change: `request.security_lower_tf` requests 1M when `iUse1m` (engine, default OFF, as in the indicator) **or** the ledger's 1M ambiguity option (default ON) is enabled. The engine only reads the arrays when `iUse1m` is true (`seqAvail = iUse1m and …`), so the engine is unaffected by the ledger option.

## 2. Event → action map

| Indicator event / state transition | Engine (unchanged) | Strategy action |
|---|---|---|
| Pivot confirmed → level **locked** (`resLockBar`/`supLockBar`) | Locks level, freezes buffer | None. Counter `Locked levels BUY/SELL`. |
| **ARMED** | Descriptive | None (no entry). |
| **Fresh breakout** (F-02) → BREAKOUT CONFIRMED | Freezes zone, reclaim, move-away, invalidation, TP1/TP2 | None. Counter `Fresh breakouts`. |
| **Move-away** (incl. F-07 on the breakout bar) | MOVED AWAY | None. Counter `Move-away events`. |
| RETEST READY | Informational | None. |
| **Zone hit** | ZONE HIT | None. Counter `zone hits`. |
| **Completed-candle rejection → RETEST CONFIRMED** (RTC) | RTC, `setRtcClose` recorded | Counter `RTC`. Proceed to trade-plan validation. |
| **Trade-plan validation** (F-06) | `tradePlanValid`, `planGap` | If **not valid** → **RTC_NO_TRADE_PLAN**: no order; counters by reason (no structural stop / no valid TP1 / invalid risk geometry / stop inside zone). If valid → signal. |
| **Signal** (RTC and plan valid, inside the backtest window, symbol/TF allowed, no trade already pending/open) | — | On the completed RTC bar: `strategy.entry` **market** order + `strategy.exit` with `stop = setInv`, `limit = FINAL TARGET`. |
| **Entry** | — | Fills at the **next 5M bar's open** (broker emulator default; `process_orders_on_close = false`, `calc_on_every_tick = false`). The RTC close is **never** the fill. The ledger records `entry = open` of that bar. |
| **1R definition** | — | `1R = |entry − setInv|` using the **actual entry (next open)**. If the entry bar opens at/beyond the stop, 1R is undefined → `gap-through-stop`, counted, excluded from R statistics (TradingView's stop fills at that open). |
| **Protective stop** (hard) | Engine still uses **close**-based invalidation | Stop order at `setInv`, active from the entry bar. Ledger exit price = `setInv`, or the bar's open if it gapped beyond. |
| **Thesis invalidation** (engine: close beyond `setInv`, or close back through the broken level by more than the reclaim tolerance) | Engine invalidates at the bar close | If the hard stop has not already filled on that bar: `strategy.close` issued at the close → fills at the **next bar open**. Ledger exit price = that open. It is **never** booked at `setInv`. (Close beyond `setInv` implies the stop was touched intrabar, so in practice thesis exits come from the **reclaim** rule.) |
| **TP1** | Tracked as a level; not an exit | Ledger records whether TP1 was touched before the final outcome (`TP1 touch rate`). A TP1 touch on a bar that also hit the stop is **not** credited (order unknown). |
| **Final target** (TP2 if it exists, else TP1) | Engine ends the setup "SETUP COMPLETE" on a touch | Limit order at the final target (full position). Ledger exit = target, or the bar's open if it gapped beyond (better price). |
| **Expiry** (pre-RTC only, F-03) | Resets before RTC; never after RTC | No trade exists before RTC, so nothing to exit. Counter `Expired before retest`. |
| **Not chased** (TP1/target reached without retest) | Reset | No trade. Counter `TP reached without retest`. |
| **Pre-RTC invalidation** (false breakout / retest failed) | INVALIDATED | No trade. Counter `Pre-RTC failures` → false-breakout / pre-retest failure rate. |
| **Intrabar ambiguity — engine** (target + invalidation touched in one bar, order unknown) | Resets "no outcome assumed" | The trade faces the same bar: see ledger ambiguity below. Counter `Engine ambiguous resets`. |
| **Intrabar ambiguity — trade** (stop and final target both inside one 5M bar) | — | Order resolved by (1) the bar **open** already beyond one level, else (2) **1M bars** (`f_orderAdvFav`) if the ledger 1M option is on and data exists; else **INTRABAR AMBIGUOUS**: ledger books it as a **stop** (pessimistic) and counts it; an upper-bound expectancy re-scoring ambiguous trades as targets is shown separately. |
| Engine setup ends while a trade is open for any other reason (safety net) | — | `strategy.close` at the close → next open; exit code `ENGINE END`. Expected count ≈ 0. |
| Trade hard-stopped but engine setup continues (price never **closed** beyond the thesis levels) | Setup stays RTC; may later reach its target | Trade is closed; no re-entry from the same setup. Counter `Stopped, then indicator target reached` measures how often the hard stop cut a trade the close-based indicator would have kept. |

## 3. Costs

| Result | Definition |
|---|---|
| **Gross R** (ledger) | `direction × (exit − entry) / 1R` using chart prices. |
| **Cost-adjusted (net) R** (ledger, primary) | `gross − (spread + slippage × n_nonlimit) / 1R`, where spread is charged **once per round trip** and slippage on each market/stop fill (entry, stop, thesis exit; the limit target fill has none). Defaults: spread 0.50, slippage 0.00. |
| TradingView Strategy Tester P/L | **Gross** (commission 0, slippage 0 ticks in the declaration). The user may add slippage in Properties; spread cannot be modelled there. |

No broker commission is assumed.

## 4. Position sizing

TradingView orders are sized for a research account (10,000 USD, 0.5 % risk by default): `qty = riskUSD / ((|RTC close − setInv| + spread) × syminfo.pointvalue)`. Because the fill price (next open) is unknown when the order is placed, the realised dollar risk differs slightly from the plan. `margin_long/short = 0` disables TradingView's margin model (gold notional far exceeds a 10k account at these sizes). **Dollar P/L is secondary**; all conclusions use R.

## 5. Where the strategy cannot perfectly reproduce the indicator (or reality)

1. **Different termination rules by design.** The indicator's thesis failure is close-based; the strategy also has a hard intrabar stop. A trade can be stopped out while the indicator setup stays alive (counted).
2. **Entry price differs from the indicator's reference.** The indicator's R:R uses the RTC close; the strategy uses the next open.
3. **Broker-emulator path vs ledger.** TradingView fills stop vs limit inside one bar using its OHLC path assumption (open → nearer extreme → other extreme → close), or LTF data with Bar Magnifier. The ledger uses open/1M ordering and otherwise scores the trade pessimistically. **Tester P/L and ledger R can therefore disagree on ambiguous bars**; the ledger is primary.
4. **1M coverage is limited** to recent history (plan-dependent intrabar cap). Older ambiguous bars cannot be resolved and are scored pessimistically.
5. **Excursions (MAE/MFE) are approximate**: bars that end the trade intrabar contribute only the exit distance; within-bar path is unknown.
6. **Weekend/session gaps**: entries and exits at the next open may be far from the signal price; handled by using the actual open (gap-through-stop trades excluded from R and counted).
7. **Spread** is a constant estimate; real spreads widen at news/rollover. Stops/limits are evaluated on chart prices (no bid/ask split).
8. **Dataset start**: the engine's locked levels depend on the first loaded bar; early setups may differ between runs with different history lengths.
9. **Display-only parts omitted** (HTF context, drawings, dashboard). They have no effect on engine decisions.
10. One trade per setup and `pyramiding = 0`: if a new plan-valid RTC occurred while a trade was still pending/open it would be skipped and counted (`skipped (busy)`); by engine construction this should be ≈ 0.

## 6. Non-repaint / lookahead audit (strategy)

| Item | Finding |
|---|---|
| `ta.pivothigh/low` | Same four calls as the indicator; pivots used only on their confirmation bar (`Pivot.confBar`); targets require `confBar < breakout bar`. **Pivot occurred (`bar`) ≠ pivot known (`confBar`) preserved.** |
| `request.security` | **None** in the strategy (HTF context not ported). |
| `request.security_lower_tf` | 1M high/low arrays of the **current completed** 5M bar; used only to order events inside that bar (engine only if `iUse1m`; ledger only for an open trade's stop/target). Never creates a signal. |
| Historical offsets | `close[1]` (fresh-breakout rule, previous completed close) — verbatim from FIXED. No other offsets in decision logic. |
| `barstate.isconfirmed` | Engine, counters and all order logic run only on confirmed bars; `calc_on_every_tick = false`. |
| Entry timing | Order created at the completed RTC close; fill at the **next bar open**. No order uses the signal bar's close as a fill. |
| Exit timing | Stop/limit fill intrabar at their prices (or the gap open); close-based exits fill at the next open. |
| `varip`, `timenow`, `barstate.isnew` | Not used. |
| Future data | **None found.** |

## 7. What TradingView must verify

1. Compilation (no errors; record any warnings).
2. Engine parity: with the FIXED indicator and the strategy on the same chart, the Data Window values `State code`, `Trade Plan Valid`, `TP1`, `TP2`, and the stop reference must match bar for bar.
3. Every strategy entry is at the open of the bar after a plan-valid RTC.
4. The ledger's trade count equals the Strategy Tester's closed-trade count (minus any still-open trade).
5. Counts of INTRABAR AMBIGUOUS trades, and whether the tester's result on those trades differs from the ledger.
6. Available 5M history for OANDA:XAUUSD (first bar date), with and without Deep Backtesting.
