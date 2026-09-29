# XAUUSD 5M Structure Zones v4 LIVE

**File:** `XAUUSD_5M_Structure_Zones_v4_LIVE.pine.txt` (repository root).
- v3.1.2 CHANNEL LIVE is unchanged and kept next to it.
- **Engine unchanged** (ENGINE_PARITY_REPORT.md).
- Compiles with **0 errors / 0 warnings** in TradingView's Pine v6 compiler (`test_results/tradingview_compile_check.md`).

## Install

1. In TradingView, open **Pine Editor → New → Indicator**. Delete the template.
2. Paste the whole file and click **Add to chart**. Use **OANDA:XAUUSD, 5 minutes**.
3. Defaults are LIVE CLEAN, panel top right, 5M CLOSE REJECTION. No settings are needed.

**Alerts:**
- For the full plan text: **Create alert → condition "XAU5M v4" → "Any alert() function call"**.
- Or pick a single event, e.g. "SELL CONFIRMED".

## How to read it

| Chart state | What you see | What it means |
|---|---|---|
| **Idle (WAIT)** | Green dashed **BUY WATCH — breakout ABOVE x** and red dashed **SELL WATCH — breakout BELOW y** | Above x a BUY setup *may start*; below y a SELL setup *may start*. A trigger break is **never** an entry. |
| **Breakout** | Panel: "🟢 BUY SETUP · BREAKOUT CONFIRMED". One **BUY RETEST ZONE** box. POTENTIAL SL / TP1 / TP2 as dotted lines. | Do not enter. Price must first move away, then come back to the zone. |
| **Zone hit** | Zone turns orange: "**ZONE HIT — WAIT FOR COMPLETED 5M REJECTION — DO NOT ENTER YET**" (also the moment the live candle touches it) | Wait for the candle to close. |
| **Confirmed** | "🟢 **BUY CONFIRMED** · **ENTRY: NEXT 5M OPEN / LIVE MARKET**", then ENTRY / SL / TP1 / TP2 as solid lines with R | Only this state (fresh, not chased, TP1 not hit) is an entry. |
| **Warnings** | Orange: **DO NOT CHASE** · **OLD SIGNAL** · **TP1 REACHED — DO NOT CHASE** · **SETUP INVALID — DO NOT ENTER** · **NO TRADE — reason** | Do not enter. |

Full mapping: UI_STATE_MAP.md.

**Research status:** signal profitability is not validated (research/40–54, cycles 5–6). This is a structure and decision-support tool, not a proven strategy.

## Folder

| Path | Content |
|---|---|
| `build_v4.py` | Assembles v4 from v3.1.2 (engine lines copied verbatim) + `src/*.pine`. Refuses to build if v3.1.2 changed. |
| `src/00_header.pine`, `10_inputs.pine`, `30_display.pine` | v4 sources. `//@@V312 a-b` = verbatim v3.1.2 lines; `//@@INPUT name group` = a v3.1.2 engine input with only its group changed. |
| `CHANGELOG.md` | Display / alert / bug-fix / engine changes. Engine: none. |
| `ENGINE_PARITY_REPORT.md` | Section map, parity proof, tests, mutation checks |
| `UI_STATE_MAP.md` | Engine state → user status / action, drawings, alerts |
| `tools/acceptance.py` | Real-data walk-through of cases A–I with UI invariants; renders `examples/case_*.png` |
| `examples/` | Illustrative renders of the v4 display rules on real OANDA MID bars (research-engine port; **not** TradingView screenshots) |
| `test_results/` | pytest output, acceptance.json (invariants + cases), TradingView compile check |
| `tools/sender*.html` | Local helpers from the compile-check attempt (not needed to use v4) |

**Tests:** `external_lab/tests/test_v4_live_parity.py` (7), plus the existing suite. 130 passed.

**Rebuild:**

```bash
python research/v4_live_indicator/build_v4.py
```
