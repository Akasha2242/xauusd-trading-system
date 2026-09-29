# Cycle 6 — Round 2 Addendum (pre-registered before any Round-2 outcome)

**Round 1 outcome.**
- A, B, C, D and E-1H were ABANDONED on DEV.
- E-15M was retained. Its walk-forward was FLAT in every fold, and its DEV-frozen configuration **underperformed** random, always-long and MA benchmarks forward. No candidate.

**Round 2.** Two new families built on different mechanisms. The same execution model, costs, benchmarks, DEV → walk-forward → gates, and locked pre-2020 rules apply (CYCLE6_PROTOCOL.md §3, §5–§9).

## Family F — intraday session drift (time-of-day return concentration)

**Mechanism (prior, not fitted).** Published gold-market studies report that gold's returns concentrate outside US trading hours (Asian / European demand, the overnight session), while the US session carries weak or negative drift. If this is a real time-of-day effect, it should beat **the same-length long exposure taken at random times**. That separates timing information from plain gold beta.

| Id | Rule |
|---|---|
| **F1 overnight long** | Enter long at the first M5 open ≥ 18:00 New York (feed-day open). Exit at the first M5 open ≥ 08:00 New York (time exit). |
| **F2 US-session short** | Enter short at the first M5 open ≥ 08:00 New York. Exit at the first M5 open ≥ 16:00 New York. |

- **Stop.** A catastrophic stop at 2.5 × ATR(1H) at entry, which defines 1R. No target.
- **Frequency.** One trade per feed day per rule. Fridays are skipped for F1 (the weekend gap).
- **Benchmarks.** RAND / LONG / MA with the **same holding duration**: random entry hour, exit after the same number of M5 bars as the median F-trade, same stop rule.
  - F1 must beat **LONG** (random-time longs), not only RAND.
  - F2 must beat random-time shorts (RAND with the short side).

## Family G — daily range-extension reversal (exhaustion)

**Mechanism.** After an unusually large directional day-range extension, late-day continuation is often exhausted as positions are squared. This is a fade of *range extension*, not of a swept level, so it is not the rejected S1 / S2.

- **Signal (1H execution).** At a completed 1H close inside the current feed day:
  - the day's range so far ≥ **2.0 ×** the average daily range of the previous 20 feed days (ADR20, completed days only);
  - the 1H close is in the top 10 % of the day's range → **short**; bottom 10 % → **long**.
  - First qualifying bar per day only.
- **Stop** = the day's extreme ± 0.5 × ATR(1H). **Target** = 2R.
- **Time exit** at the next feed-day open (17:00 New York) or after 24 1H bars.
- **Benchmarks:** RAND (same times-of-day distribution, random side) and MA.

## Rules

- DEV baselines.
- A family / variant is RETAINED if N ≥ 100, gross ≥ +0.05 R, and gross − RAND median gross ≥ +0.03 R. F1 must also beat LONG gross by ≥ +0.03 R.
- Otherwise ABANDONED, with no rescue.
- Retained families go through step 2 (≤ 8 variants), step 3 (a frozen walk-forward grid) and the §7 gates exactly as in Round 1.
- **Multiple-testing note.** Round 1 + Round 2 = 13 baseline families / timeframes tested. Any surviving candidate must also clear the §7 benchmark and robustness gates. Those gates, not the DEV screen, control false discovery.
