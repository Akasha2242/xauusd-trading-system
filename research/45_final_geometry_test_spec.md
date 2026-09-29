# 45 — Final Geometry Test Specification (pre-registered before any test)

**Frame.** Unchanged from research/43.
- OANDA MID, frozen semantics, engine warm from 2020.
- Locked segments: DEV / VAL / OOS.
- Next-open fills, 1M same-bar ordering (AMBIG = stop), one trade at a time.
- Costs 0.50 / 0.00; stress 0.75 / 0.00 and 1.00 / 0.10. R = |fill − hard stop|.

**Budget.** 2 families × 3 variants = 6 tests, so the paired z threshold is **2.8**.

ATR is the engine's `ta.atr(14)` on the signal bar. D = direction (+1 BUY, −1 SELL). C = signal-bar close.

## Family A — execution-aware structural risk (B0 signals and exits unchanged; only the hard stop is floored)

Structural distance s = D·(C − setInv), the B0 plan stop measured from the signal close.

Hard stop = C − D·max(s, floor):

| Variant | floor |
|---|---|
| **A1** | 0.5 × ATR |
| **A2** | 1.0 × ATR |
| **A3** | max(1.0 × ATR, 10 × spread), where 10 × 0.50 = 5 USD, i.e. cost ≤ 0.1 R at the registered spread |

**What stays unchanged.**
- The target (B0 structural final target).
- Thesis / engine exits: a close beyond the original structural invalidation still exits at the next open.
- All B0 signals.
- The floor only replaces unrealistically tight hard stops. Every R figure uses the floored stop.

**H2 check (descriptive).** Average cost in R per segment (DEV vs VAL vs OOS) for B0 vs A1–A3.

**Judged as research/30 candidates vs B0.** research/23 §6 with z ≥ 2.8, the gross ≤ 0 REJECT clause, and the absolute rules; DEV **and** VAL checked separately.

## Family B — sweep + quality retest (standalone)

**1. Level.** An intact confirmed major 5M pivot (3/3), age ≤ 288 bars, confirmed before the sweep bar; each pivot used once.

**2. Sweep bar k.**
- SELL: `high_k > L` and `close_k < L` (a completed-bar reclaim).
- BUY: mirrored.
- Nothing is entered on bar k.

**3. Retest confirmation**, within bars k+1 … k+6 (first qualifying bar j):
- SELL: `high_j ≥ L − 0.25 × ATR` (a return to the level) **and** `close_j < L` (rejection).
- BUY: mirrored.
- The candidate dies if any bar closes beyond the sweep extreme, or after k+6.

**4. Entry.** The open of j+1.

**5. Stop.** Beyond the sweep extreme by 0.50 USD, floored as in **A2**: distance from C_j ≥ 1.0 × ATR_j.

**6. Target.**

| Variant | Retest | Target |
|---|---|---|
| **B1** | yes | the nearest intact major pivot on the opposite side of C_j (age ≤ 288); no trade unless the target is ≥ 1.0 R away |
| **B2** | yes | 2.0 R |
| **B3** | no: confirmation = bar k+1 closes beyond close_k in the reversal direction | B1 target |

**7. Exits.** Stop / target (limit); a time exit at the next open after 288 bars. No lookahead: pivots are used only after confirmation, and every condition uses completed bars.

**Judged as stand-alone strategies.** The absolute research/23 §6 rules (as for B0), gross ≤ 0 → REJECT.

## Decisions (identical to research/23 / 43)

- **PROGRESS** needs every absolute rule. That includes:
  - net expectancy ≥ +0.05 over DEV+VAL, and ≥ 0 in DEV **and** in VAL;
  - PF ≥ 1.10;
  - net ≥ 0 at 0.75 and ≥ −0.02 at 1.00 + 0.10, breakeven spread ≥ 0.80;
  - A also needs z ≥ 2.8 and ΔR > 0 in DEV and in VAL.
- **OOS once, only for PROGRESS variants.** PASS requires ≥ 100 trades, net ≥ 0, PF ≥ 1.0, no side < −0.10, and net ≥ 0 at 0.75. Otherwise REJECT.
- **Everything else** is HOLD (no code change) or REJECT.
- **Combination** only if one A variant and one B variant both PROGRESS.
- **Live:** v3.1 is built only for a PASS. Otherwise v3.0 stays.
