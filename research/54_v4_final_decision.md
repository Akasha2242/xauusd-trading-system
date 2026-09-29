# 54 — v4 Final Decision

**Decision: NO v4.**
- `XAUUSD_5M_Structure_Zones_v3_1_2_CHANNEL_LIVE.pine.txt` remains the live indicator, unchanged.
- `XAUUSD_5M_Structure_Zones_v4_0_LIVE.pine.txt` and research/55 are **not** created (research/50 §9).

## What was done (research/50, pre-registered in `e59f817`)

- **Data.** Restored from OANDA: 162 / 162 files identical to the committed manifest.
- **Baseline.** B0 = the v3.1.2 engine, reproduced exactly (PARITY and all three segment traces).
- **Candidates.** 18 single candidates in five families (A minimum R:R / geometry, B level quality, C breakout-retest quality, D asymmetry / regime, E DEV-fitted quality score) were run on DEV.
  - 5 survived the DEV screen: A3, C3, E1, E2, E3.
  - 0 were PROMISING on VAL.
  - 0 combinations were run.
  - 0 reached PROGRESS: all 5 are REJECT because gross ≤ 0 over DEV+VAL.
- **Holdout.** No lock, so W3 is descriptive only and the pristine holdout is untouched.

## Why it failed (FACT)

1. **The engine has no gross edge that any registered signal-time filter can isolate.**
   - B0's gross expectancy is −0.074 (DEV), +0.032 (VAL) and −0.017 (W3).
   - The best filtered subsets reach at most ≈ −0.01 … +0.03 gross in a single segment. That is below the 0.06–0.12 R per trade cost at 0.50 spread, and far below realistic 2025–26 spreads (0.63–0.76).
2. **Every "improvement" is loss reduction by trading less.**
   - The z values of +10 against B0 look impressive but measure only that fewer losing trades are taken. That is the case research/50 excludes.
   - On VAL, every survivor selected trades with **lower** gross expectancy than B0.
3. **Specific negative findings.**
   - A minimum planned R:R of 1.0 or 1.5 makes the engine **worse**: far targets are reached too rarely.
   - "Fresh" vs "tested" levels, retest timing, extension, retest depth, channel direction and position, the 1H asymmetry and volatility regime all fail to produce a positive subset.
   - BUY and SELL do not differ consistently: DEV −0.203 / −0.189, VAL −0.016 / −0.133, W3 −0.070 / −0.069.
4. **The DEV-trained quality score does not generalise.** Its DEV advantage (in-sample) reverses on VAL: E1 gross −0.020 vs B0 +0.032.

## Status of profitability

- **Positive expectancy was NOT demonstrated**, gross or net, by any candidate in any validation segment.
- **Validation was NOT pristine OOS.** No pristine test was needed or spent. The pre-2020 holdout (2016-01 → 2019-12) remains pristine for a future, genuinely different hypothesis.
- **Forward data** (≥ 2026-09-30) remains the only true future test.

## Implications (HYPOTHESES, not acted on)

- Four pre-registered cycles have now failed to find a gross edge in this breakout-retest engine, whether by variants, filters or geometry (research/40, 44, 46, 54). Further filter research on the same engine is **not recommended**.
- A new hypothesis would need a different entry / exit mechanism or a different horizon, not another filter. For example: a higher timeframe where 0.5–0.8 USD costs are a small fraction of R.
- It would need its own pre-registration, and could then use the pristine pre-2020 holdout once.
