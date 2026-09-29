# 40 — Final Variant Decision (B0, T1–T5)

**Status: LOCKED.**
- The DEV+VAL decision was committed before OOS (`8e74fa6`). OOS was run once (`a85ee96`).
- Nothing below changes a registered rule, threshold, segment or variant.
- Machine-readable: `external_lab/results/final_decisions.{json,csv}`, `decision_devval.json`, `summary_by_segment.csv`, `cost_stress_all.csv`.

## 1. Final registered classification

| Variant | Final | Registered reason |
|---|---|---|
| **B0** BASE CLOSE (PHASE2 A+E) | **REJECT** | research/23 §6 CONTROL clause, applied as B0's stand-alone reading (research/34 §4 #10): gross expectancy ≤ 0 over DEV+VAL (−0.041 R / trade). The base logic has **no gross edge**. It also fails rules 2, 3, 5, 6, 7b, 8a, 9a, 10 and 11, and every OOS check except trade count, "neither side < −0.10" and (trivially) ΔR. |
| **T1** TOUCH | **REJECT** | ΔR vs B0 < 0 in DEV+VAL (−57.0 R, z −2.76), and gross ≤ 0. **Live-default clause fails:** ΔR DEV −37.5 and VAL −19.5 (both < 0), z −2.76 (≤ −1.0), and net at spread 0.75 is worse than B0. |
| **T2** REJ + CONT | **REJECT** | Gross expectancy ≤ 0 over DEV+VAL (−0.047). Rule 4 passes (ΔR > 0 in DEV and VAL, z +6.54), but rules 2, 3, 5–11 fail. |
| **T3** ROLLOVER EXCL | **REJECT** | Gross expectancy ≤ 0 over DEV+VAL (−0.039). Rule 4 and both T3 clauses pass; the absolute rules fail. |
| **T4** TIME STOP | **REJECT** | Gross expectancy ≤ 0 over DEV+VAL (−0.019). Rule 4 fails: VAL ΔR −6.5, pooled z +2.34 < 2.6. |
| **T5** CALENDAR LEVELS | **REJECT** | Gross expectancy ≤ 0 over DEV+VAL (−0.022). Rule 4 passes (z +2.87); the absolute rules fail. The relative gain reverses on OOS. |

**No PASS. No HOLD. No experimental improvement was demonstrated** under the registered protocol.

## 2. Facts across the three segments

| Variant | DEV net / gross exp | VAL net / gross exp | DEV+VAL net / gross exp | OOS net / gross exp | ΔR vs B0 DEV / VAL / OOS (z) |
|---|---|---|---|---|---|
| B0 | −0.196 / −0.074 | −0.069 / +0.032 | −0.157 / −0.041 | −0.069 / −0.017 | — |
| T1 | −0.201 / −0.075 | −0.080 / +0.025 | −0.164 / −0.044 | −0.070 / −0.015 | −37.5 (−2.27) / −19.5 (−1.58) / −7.6 (−0.51) |
| T2 | −0.175 / −0.068 | −0.090 / −0.003 | −0.148 / −0.047 | −0.061 / −0.017 | +345.7 (+7.21) / +35.2 (+1.07) / +64.1 (+1.91) |
| T3 | −0.192 / −0.071 | −0.067 / +0.034 | −0.154 / −0.039 | −0.065 / −0.014 | +26.2 (+3.21) / +5.4 (+0.88) / +9.7 (+1.52) |
| T4 | −0.161 / −0.040 | −0.074 / +0.027 | −0.134 / −0.019 | −0.057 / −0.005 | +97.5 (+2.99) / −6.5 (−0.31) / +18.2 (+1.14) |
| T5 | −0.177 / −0.055 | −0.051 / +0.051 | −0.138 / −0.022 | −0.070 / −0.018 | +52.8 (+2.40) / +21.6 (+1.58) / −1.4 (−0.14) |

Trade counts:

| | DEV | VAL | OOS |
|---|---|---|---|
| B0 | 2 804 | 1 256 | 1 500 |
| T1 | 2 919 | 1 315 | 1 602 |
| T2 | 1 164 | 563 | 654 |
| T3 | 2 723 | 1 213 | 1 446 |
| T4 | 2 804 | 1 256 | 1 500 |
| T5 | 2 801 | 1 269 | 1 512 |

All minima are met: DEV+VAL ≥ 300 and OOS ≥ 100. Per-segment details are in research/37, 38 and 39.

## 3. Cost robustness (registered assumptions: 0.50 / 0.00, 0.75 / 0.00, 1.00 / 0.10)

| Variant | ΔR > 0 at all 3 cost levels in DEV | … in VAL | … in OOS | Net exp ≥ 0 at any cost level in any segment |
|---|---|---|---|---|
| T1 | ✗ | ✗ | ✗ | no |
| T2 | ✓ | ✓ | ✓ | no |
| T3 | ✓ | ✓ | ✓ | no |
| T4 | ✓ | ✗ | ✓ | no |
| T5 | ✓ | ✓ | ✗ | no |

- **No variant has non-negative net expectancy under any cost assumption in any segment.** Even at the cheapest 0.50 / 0.00, every one loses. "Robust improvement" does not apply to a strategy that is negative at every cost.
- T2 and T3 improve relative to B0 **more** as costs rise. That is expected: they remove trades, and every removed trade saves its cost. It is not evidence of better trade selection.
  - T2's own expectancy is **worse** than B0's on VAL (−0.090 vs −0.069).
  - T3's per-trade improvement is 0.002–0.004 R.
- **Cost realism.** OANDA's own median spread was 0.63 (2025) and 0.70 (2026) (research/35 §5). The registered 0.50 base is **optimistic** for recent data, so the stress rows are the more realistic ones.
- Breakeven spreads: B0 −0.31 (DEV), +0.16 (VAL), −0.17 (OOS). In DEV and OOS, B0 loses even at zero cost.

## 4. FACT / REGISTERED DECISION / HYPOTHESIS

**FACT.**
- On 5 560 B0 trades (2020-01 → 2026-08), measured with an engine that reproduces TradingView exactly on the reference month (research/36), the PHASE2 A+E logic has net −0.069 to −0.196 R / trade and gross −0.074 to +0.032 R / trade by segment.
- The average cost is 0.05–0.12 R / trade, larger than any gross expectancy measured.
- A significant share of DEV bars (11 %) was spent in engine lock-ups after RTCs without a valid plan (research/36 §6). This is a faithful property of the Pine engine.

**REGISTERED DECISION.** B0, T1, T2, T3, T4 and T5 are all **REJECT**.

**Consequences for the live indicator (research/41).**
1. **T1 failed the registered live-default clause.** research/30 §2 therefore requires the live default to **revert from TOUCH to 5M CLOSED-CANDLE REJECTION**. This is the only trading-behaviour change the completed research mandates.
2. No experimental trading logic (T2–T5) may enter the live indicator.
3. B0 itself is REJECTED as a stand-alone strategy. The live indicator must not present its signals as having a demonstrated edge.

**HYPOTHESES** (not acted on; each would need its own pre-registration, a counted test, and new or forward data):

| # | Hypothesis |
|---|---|
| H1 | **No-plan RTC lock.** A setup whose RTC has no valid plan should be released (e.g. treated like expiry, or reset at RTC). This changes which setups exist and must be tested; it is not a bug-fix that can be assumed neutral. |
| H2 | **Price-level scaling.** The fixed-USD engine distances (trigger 0.5, zone 5, entry tolerance 1, reclaim 1) and a fixed USD spread make DEV costs 0.12 R / trade against 0.05 R on OOS. An ATR- or price-scaled parameter set is a different engine and would need a new protocol. |
| H3 | **T3 (skip 16:30–18:29 NY).** The same sign in all three segments, but tiny (+0.002–0.004 R / trade). It is only worth re-testing on a base logic that has a gross edge. |
| H4 | The **D-buckets gave 0 cells** that pass the §12 gate. There is no descriptive pattern to promote. |

## 5. Remaining limitations

1. **Parity is aggregate, not trade-level** (research/36 §10). The feed (MID) is selected, not proven. A residual of about 0.004 R on one trade is unexplained.
2. **The pivot tie rule is not identified** by the reference month (research/36 §5).
3. The external ledger has **complete 1M data** for 2020–2026. TradingView's Deep Backtesting would lack intrabars for early years and give more AMBIG (stop-scored) outcomes. External results are therefore **not worse** than TradingView's would be.
4. **Single feed and broker.** Results are for OANDA MID candles; bid-vs-ask sensitivity on one month was ≈ 6 R (research/36 §8).
5. **The research/23 "forward OOS"** (≥ 3 months after 2026-09-29) was not possible in this session. It is not needed to change any REJECT.
