# Cycle 6 — Final Report: Is there a different, larger-timeframe XAUUSD edge?

## FINAL CLASSIFICATION: **NO ROBUST EDGE FOUND**

- **Scope.** Seven new mechanisms were tested, in 13 family / timeframe baselines, across two pre-registered rounds.
- **Only one survived the DEV screen:** E_15M, a 1H Donchian breakout with a 1H ATR trail.
  - Its walk-forward selected **FLAT** in every fold.
  - Its DEV-frozen configuration earned less going forward than random entries, always-long entries and MA-trend entries with the same exits.
- **No promotion gate was met.** The protected pre-2020 holdout was therefore **never unlocked**, and remains pristine.
- **Unchanged.** No Pine strategy was created. `XAUUSD_5M_Structure_Zones_v3_1_2_CHANNEL_LIVE.pine.txt` is unchanged.

**Pre-registration.**

| Item | Commit |
|---|---|
| Protocol (`CYCLE6_PROTOCOL.md`) | `167e07b` |
| Round 2 addendum (`CYCLE6_ROUND2_ADDENDUM.md`) | committed before its run |
| Each result stage | its own commit (see §9) |

---

## 1. Stage 1 — repository and data

- **Tests.** 106 / 106 before the cycle, and **123 / 123** now: 17 new Cycle-6 tests, including real-data parity (B0 109 / −4.680 / +0.237).
- **Data.**
  - The Cycle 5 artifacts are intact; the live file is unchanged.
  - 162 / 162 OANDA files are SHA-identical to the manifest.
  - Depth: M5 + M1 bid / mid / ask, 2020-01-01 → 2026-09-29.
- **Aggregation.** 15M / 30M / 1H / 4H / D bars are built deterministically from M5 MID. Bar counts:

| TF | Bars | Alignment |
|---|---|---|
| 15M | 159 459 | UTC |
| 30M | 79 741 | UTC |
| 1H | 39 884 | UTC |
| 4H | 10 429 | from the 17:00 New York feed-day open, DST-aware |

- **Causality.** A higher-timeframe bar is used only after the next bucket's first M5 bar opens. This is strictly causal even when M5 bars are missing at the end of a bucket.
  - Every family has a truncation-invariance test: its signals are identical with or without later data.

## 2. Stage 2 — cost-to-risk (why a higher timeframe should help)

Medians over 2020–2026. Stop = 1.5 ATR of the execution TF.

| Exec TF | ATR | Structural stop | 0.50 in R | 0.75 in R | 1.00 + 2 × 0.10 in R | REAL spread in R | 0.50 in R, 2023 |
|---|---|---|---|---|---|---|---|
| 5M | 1.47 | 2.66 | 0.227 | 0.341 | 0.546 | 0.170 | 0.333 |
| 15M | 2.65 | 4.78 | 0.126 | 0.188 | 0.301 | 0.093 | 0.178 |
| 30M | 3.80 | 7.09 | 0.088 | 0.132 | 0.211 | 0.064 | 0.120 |
| 1H | 5.44 | 10.66 | 0.061 | 0.092 | 0.147 | 0.044 | 0.081 |
| 4H | 10.90 | 21.57 | 0.031 | 0.046 | 0.073 | 0.022 | 0.039 |

- Cost in R falls roughly with √(timeframe).
- It also falls strongly with gold's price level: ATR in 2026 is about 4× its 2021–23 level. The same USD spread therefore costs about 4× less in R.
- **Lower cost did not reveal an edge.** Once costs were small (1H / 4H), gross expectancy of the *entries* was no better than random entries with the same exits.

## 3. Execution model and costs

- Signals are formed at completed execution-bar closes, using only completed HTF bars and confirmed pivots.
- Market entry at the next M5 open. The trade path runs on M5. Stop / target intrabar: an open beyond the level fills at the open; same-bar conflicts are ordered by M1, and unresolved ones count as a stop.
- One position per strategy.
- Costs: BASE 0.50; STRESS 0.75; HIGH 1.00 + 0.10 per market fill; REAL = the actual OANDA ask − bid.
- Sizing: 0.5 % fixed-fractional risk on a $10 000 research account; DD is shown in R and %.

## 4. Round 1 — DEV baselines (2020-01-06 → 2023-12-31, previously exposed)

**Retain rule:**
- N ≥ 100;
- gross ≥ +0.05 R;
- gross − RAND gross ≥ +0.03 R.

| Run | Mechanism | N | Gross | Net | @0.75 | @HIGH | PF | Max DD R / % | Long / short net | RAND / LONG / MA gross | Decision |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A_15M | 1H breakout → pullback → 15M continuation | 833 | −0.032 | −0.108 | −0.146 | −0.210 | 0.83 | 96.1 / 39.0 | −0.108 / −0.107 | +0.009 / +0.017 / +0.036 | ABANDON |
| A_1H | 4H breakout → pullback → 1H continuation | 227 | +0.033 | −0.004 | −0.023 | −0.055 | 0.99 | 27.5 / 13.1 | −0.030 / +0.023 | −0.002 / +0.063 / +0.078 | ABANDON |
| B_15M | 1H trend + 15M box compression → breakout | 1010 | −0.021 | −0.119 | −0.168 | −0.250 | 0.83 | 126.3 / 47.8 | −0.118 / −0.120 | +0.009 / +0.027 / +0.035 | ABANDON |
| B_1H | 4H trend + 1H box → breakout | 256 | −0.001 | −0.041 | −0.062 | −0.095 | 0.94 | 40.2 / 18.4 | +0.004 / −0.115 | +0.037 / +0.057 / +0.079 | ABANDON |
| C_15M | Asian range → London / NY expansion | 971 | −0.034 | −0.126 | −0.172 | −0.250 | 0.81 | 132.4 / 49.3 | −0.186 / −0.060 | +0.012 / −0.023 / +0.047 | ABANDON |
| C_30M | same, 30M | 953 | −0.004 | −0.091 | −0.135 | −0.209 | 0.85 | 101.4 / 40.8 | −0.153 / −0.021 | +0.000 / −0.020 / +0.036 | ABANDON |
| D_15M | ATR-percentile compression → Donchian break | 1858 | −0.039 | −0.270 | −0.385 | −0.578 | 0.68 | 503.3 / 92.3 | −0.273 / −0.267 | +0.001 / +0.013 / +0.016 | ABANDON |
| D_1H | same, 1H | 576 | +0.047 | −0.044 | −0.089 | −0.164 | 0.94 | 51.0 / 23.4 | −0.077 / −0.004 | −0.024 / +0.022 / +0.020 | ABANDON (gross 0.003 below the bar; no rescue) |
| **E_15M** | 1H Donchian-20 breakout, 2 ATR stop, 3 ATR chandelier | 828 | **+0.065** | +0.008 | −0.020 | −0.071 | 1.01 | 56.4 / 25.6 | +0.014 / +0.001 | +0.026 / +0.057 / +0.055 | **RETAIN** |
| E_1H | 4H Donchian-20, same exits | 215 | +0.048 | +0.020 | +0.007 | −0.018 | 1.04 | 22.1 / 10.7 | +0.003 / +0.043 | **+0.082** / +0.118 / +0.116 | ABANDON (random beats it) |

**R distribution.**
- Fixed-2R families: the 5 % / 50 % / 95 % quantiles sit around −1.1 / −1.05 / +1.9. This is the stop / target design; there is no fat tail.
- E_15M: −1.07 / −0.69 / +3.49, a right-skewed trend profile.

**Years.** No abandoned family was positive in more than 2 of the 4 DEV years.

## 5. Round 1 — E_15M research and walk-forward

**Step 2** (8 pre-declared DEV variants; all in `EXPERIMENT_LOG.csv`).
- Net ranges from −0.047 (Donchian 40) to +0.024 (60-bar cap).
- Every variant is **negative at 0.75** and at HIGH cost.
- Every variant beats the LONG / MA benchmarks by only 0.00–0.03 R.

**Step 3 walk-forward.** The grid (DEV-best 60-bar cap + 6 neighbours) was frozen before the run. Training is expanding; selection = max(training net − 1 SE), FLAT if ≤ 0.

| Fold (test) | Best training config | Training net | Lower bound | Selected |
|---|---|---|---|---|
| W1 2024 | trail 4 ATR | +0.065 | −0.010 | **FLAT** |
| W2 2025 | trail 4 ATR | +0.043 | −0.022 | **FLAT** |
| W3 2026-01 → 09 | trail 4 ATR | +0.042 | −0.017 | **FLAT** |

**Forward aggregate:** 0 trades. **Gate 1 fails.**

**DEV-frozen configuration run unchanged forward** (2024-01 → 2026-09, previously exposed; descriptive).

| | Value |
|---|---|
| N | 511 (276 long / 235 short) |
| Gross | +0.094 |
| Net BASE / STRESS / HIGH / REAL | +0.065 / +0.050 / +0.024 / +0.062 |
| PF | 1.12 |
| Max DD | 16.4 R / 8.0 % |
| $10 000 → | $11 624 |
| Years | 2024 +0.020, 2025 +0.032, 2026 +0.184 |
| **Long / short** | **+0.269 / −0.175** |
| **Benchmarks, same exits** | **RAND +0.068, LONG +0.196, MA +0.092** |

- The breakout entries **lose to random entries**, and badly to random-time longs.
- The positive forward P / L is gold's 2024–26 rally (+~100 %) passing through a trailing exit. **This is beta, not alpha. Gate 2 fails.**

## 6. Round 2 — new mechanisms (pre-registered addendum)

| Run | Mechanism | N | Gross | Net | Relevant benchmark gross | Decision |
|---|---|---|---|---|---|---|
| F1 | overnight long 18:00 → 08:00 NY (time-of-day drift) | 1030 | +0.011 | −0.032 | random-time longs +0.019 | ABANDON: no overnight effect beyond drift in 2020–23 |
| F2 | US-session short 08:00 → 16:00 NY | 1009 | +0.026 | −0.023 | random-time shorts −0.006 | ABANDON: beats random shorts by 0.03, but gross < 0.05; years −0.09 … +0.04 |
| G | daily range ≥ 2 × ADR20 → fade at the extreme | 35 | −0.106 | −0.195 | — | ABANDON: too rare (N < 100) and negative |

## 7. What was learned (FACT)

1. **Higher timeframes cut costs 3–7×**, which removes the main B0 problem. None of the entry mechanisms has measurable directional information beyond random timing, however. At 15M–1H the entries' gross expectancy is typically within ±0.04 R of random entries with identical exits.
2. **The only positive P / L anywhere is gold's secular up-drift.**
   - Trend-style exits (trails, long holds) make even **random** entries gross-positive: 4H RAND gross is +0.08 on DEV.
   - Random long entries beat every "trend" strategy forward.
   - A system that profits in 2024–26 is effectively "hold gold longer when possible", and is labelled as such.
3. **Session and time-of-day effects** (Asian → London expansion, overnight drift, US-session weakness) are not present at a tradeable size in 2020–2023.
4. **The volatility-compression breakout** at 1H (D_1H) beat random entries by +0.07 R gross on DEV. Its gross was +0.047, below the pre-registered 0.05 bar.
   - It was **not rescued**. It is recorded as a hypothesis for a future, separately pre-registered cycle, testable on forward data.

## 8. Why the pre-2020 holdout was not unlocked

- §7 requires a walk-forward pass, benchmark superiority, robustness and a single frozen candidate. **No candidate reached even the first gate.**
- Unlocking the holdout for a failed candidate would spend the project's only pristine historical data on a known negative result.
- It remains locked. Forward data from 2026-09-30 onward is the other source of independent evidence.

## 9. Robustness (Stage 13)

- **Not applied**, because nothing reached the finalist stage. The protocol applies the battery only to walk-forward survivors.
- The benchmark comparisons in §5 already break the only candidate:
  - it loses to random entries and to always-long;
  - its forward profit comes entirely from longs during a +100 % gold rally.

## 10. Commits

| Commit | Content |
|---|---|
| `167e07b` | Protocol, aggregation, Stage 2 |
| — | Simulator, families, tests |
| `f3f3027` | Step 1 |
| — | Step 2 definitions |
| — | Step 2 results + frozen grid |
| `a434c6e` | Step 3 |
| — | Round 2 addendum + implementation |
| — | Round 2 results |
| (this commit) | Report |

## 11. Limitations

- Every 2020–2026 period is previously exposed. The DEV / FORWARD split is chronological but not pristine.
- Single broker feed (OANDA MID). Bid / ask was modelled through the REAL spread cost, not separate bid / ask fills.
- 13 family / timeframe baselines were screened. Any future survivor from this style of search needs the full §7 gates and prospective data.
- Family definitions are deliberately simple baselines. A mechanism that needs a more complex entry to show information would be a new, separately registered hypothesis.
