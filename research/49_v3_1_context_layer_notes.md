# 49 — v3.1 CONTEXT LIVE (display / context / usability only)

**File:** `XAUUSD_5M_Structure_Zones_v3_1_CONTEXT_LIVE.pine.txt` (base: v3.0 LIVE, which is unchanged).

## Engine lock

- Every line of v3.0 after `indicator()` is present, identical and in the same order.
- v3.1 = v3.0 plus **one appended display-only block** (`[v3.1] CONTEXT LAYER …`), a new title / header, and object limits raised to 120 lines / 120 labels / 24 boxes.
- The block only reads engine variables. It adds no `request.*` call and no lookahead.
- Tests: `external_lab/tests/test_v31_context_static.py`, 5 tests, mutation-checked.

## Added (all display only)

**CONTEXT LAYER.**

| Feature | Default |
|---|---|
| PDH / PDL | ON |
| PWH / PWL | OFF |
| Day open | ON |
| Asian and London session high / low | ON |
| BOS / CHoCH (first close beyond the last confirmed major swing) | OFF |
| Sweep markers (≥ 0.05 ATR beyond PDH / PDL / PWH / PWL / completed session ranges / confirmed swings, then a close back inside) | ON |
| Premium / discount (45–55 % equilibrium band of the last confirmed swing range) | OFF |
| Context row | ON |

- Day and week levels come from the chart's own feed sessions (`timeframe.change`).
- Sessions use the existing session inputs.

**v3.1 live panel.**
- Lifecycle: WAIT, BUY / SELL WATCH, BREAKOUT CONFIRMED — WAITING FOR MOVE-AWAY, MOVED AWAY — WAITING FOR RETEST, RETEST READY, RETEST TOUCHED — CONFIRMATION PENDING, BUY / SELL CONFIRMED, NO VALID PLAN, INVALIDATED.
- Entry banner: WATCH — NOT AN ENTRY / NOT ACTIVE YET / ACTIVE ENTRY / NOT ACTIVE.
- Bars since breakout and since retest; distance to the trigger and to the planned entry (price and ATR).
- **DO NOT CHASE:** price ≥ 1.0 ATR beyond the entry, TP1 touched, or ≥ the existing % to TP1.
- **NO VALID PLAN / STALE SETUP — HELD N BARS.**
- Risk rows: entry, SL, distance, TP1 / TP2, R:R, risk $, estimated or manual lot. Assumptions are shown: 100 oz / lot, spread added, hard stop at SL.
- One reused plan label to the right of price.

**Alerts.** Ten `v3.1 …` alertconditions:
- one-bar engine transition events (WATCH, BREAKOUT, MOVE-AWAY, RETEST READY, RETEST CONFIRMED, BUY / SELL CONFIRMED, INVALIDATED);
- NO VALID PLAN, plus STALE firing once at `iStaleBars`.

No webhook or broker code.

## Verify manually in TradingView

1. It compiles (no compiler here).
2. The BUY / SELL / RTC markers are identical to v3.0 on the same chart.
3. The PDH / PDL lines match the prior daily candle.
4. Session ranges match your broker hours.
5. Panel position does not overlap the main dashboard: default Bottom Right vs Top Right.
