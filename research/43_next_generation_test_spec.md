# 43 — Next-Generation Test Specification (pre-registered before any test)

**Frame (unchanged from research/30 §0 and research/34 §4).**
- OANDA **MID**, frozen tie rule, engine warm from 2020-01-01, costs 0.50 / 0.00 with stress rows 0.75 / 0.00 and 1.00 / 0.10.
- The **locked segments** of `results/segments.json`: DEV 2020-01-05 → 2023-12-31, VAL → 2025-05-04, OOS → 2026-08-31.
- Next-open fills, 1M same-bar ordering (AMBIG = stop), one trade at a time per ledger.

**Honesty note.** The OOS **calendar** period was already used once for B0 / T1–T5 (research/39). For every concept below it is still unseen, and it is run **once**, after the written DEV+VAL decision.

**Multiple testing.** Seven trade-changing variants, including at most one combination, so the paired z threshold is **2.8** (≈ 0.025 / 7 one-sided).

**No re-tuning.** A failed variant is not re-parameterised.

## H1 — release the no-plan RTC lock (engine modification of B0)

| Variant | Rule |
|---|---|
| **H1a RESET** | When a retest is confirmed (RTC) and the F-06 plan is **not** valid, the setup is reset at that bar's close (same reset as any other: `rebuildPending = true`). |
| **H1b EXPIRY** | A setup whose RTC had no valid plan is subject to the normal expiry (age ≥ 36 bars from confirmation). With a valid plan, behaviour is unchanged. |

**Judged as research/30 candidates.**
- Paired against B0 under research/23 §6 with z ≥ 2.8, the gross-expectancy REJECT clause, and the absolute rules.
- **Live-adoption clause** (analogous to research/30 §2; H1 fixes an observed defect, not an edge claim): an H1 variant replaces the lock in the live engine only if ΔR ≥ 0 in DEV **and** in VAL, pooled z > −1.0, and net expectancy at spread 0.75 is not worse than B0.
- If both variants qualify, **H1a** is used, because it is the simpler rule.

## S — liquidity-sweep reversal (new, standalone signal family)

**Sweep bar i** (completed 5M bar), for a liquidity level L:
- **Bearish:** `high_i > L` and `close_i < L`. Among the qualifying levels, the highest is used. → **SELL**.
- **Bullish:** mirrored: `low_i < L` and `close_i > L`, lowest qualifying level. → **BUY**.
- If both qualify on the same bar, there is no signal.

**Trade.**
- Entry at the open of i+1.
- Stop = sweep extreme ± 0.50 USD (the engine's trigger buffer).
- R_ref = |close_i − stop|; there is no signal if R_ref ≤ 0.

| Target variant | Definition |
|---|---|
| **STR** | The nearest intact confirmed major 5M pivot on the opposite side of close_i (age ≤ 288 bars, confirmed before i: the engine's fresh-target rule). No signal unless \|target − close_i\| ≥ 1.0 × R_ref. |
| **2R** | close_i ∓ 2 × R_ref |

**Exits.**
- Stop or target (limit), otherwise a time exit at the next open after 288 bars (one day).
- Costs are booked exactly like the ledger: a limit exit counts one fill, others two.

**Level sets.**
- **S1 SWING:** intact, confirmed major 5M pivot highs / lows (3/3 pivots of the shared store, age ≤ 288 bars, confirmed before i). A pivot can be swept only once.
- **S2 SESSION:** PDH / PDL (previous feed day, 17:00 NY) and the Asian range high / low (20:00–23:59 NY, valid until 19:59 NY). Each value can be swept only once.

**Judged as stand-alone strategies.**
- The absolute research/23 §6 rules: 1, 2 (with ≥ 0 in DEV **and** VAL separately), 3, 5, 6, 7b, 8a, 9a, 10 and 11.
- Gross expectancy ≤ 0 over DEV+VAL → REJECT.
- PROGRESS → OOS confirmation: ≥ 100 trades, net ≥ 0, PF ≥ 1.0, no side < −0.10, net ≥ 0 at spread 0.75.

## Combination round (at most one)

- It runs only if **≥ 2** variants are *promising*: net expectancy > 0 in DEV **and** > 0 in VAL, checked separately.
- One ledger then takes the promising variants' signals, in priority order: engine (B0 / H1) first, then S1, then S2. It is judged by the same absolute rules.

## Candidate selection (written and committed before OOS)

1. Among PROGRESS variants (including a combination), take the highest DEV+VAL net expectancy → OOS once → PASS / REJECT.
2. If **no** variant progresses, no new signal family enters the live indicator.
   - The live engine = B0 plus H1, only if H1's live-adoption clause holds.
   - Profitability is declared **unproven**.
3. OOS is run once for all variants for reporting; it changes no DEV+VAL rejection.

## Rejected before testing (research/42)

Breakout displacement filters, FVG / OB zones, killzone timing, oscillators, ML classification and volume delta.
