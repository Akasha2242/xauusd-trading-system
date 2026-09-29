# 50 — v4 Profitability Test Specification (pre-registered before any candidate result)

**Status:** written and committed **before** any candidate in this document has been run on any data.
**Goal:** improve the real trading edge of the unchanged v3.1.2 engine (B0) by rejecting low-quality signals.
The goal is not to add features. If nothing passes, v3.1.2 stays live and the failure is documented.

**Scope:** research only. There is no order routing, no broker or account endpoint, and the OANDA token is used for candles only.

---

## 1. Contamination / history audit (what has already been seen)

| Period (UTC) | Name used here | Previously used for | Status for this cycle |
|---|---|---|---|
| 2026-08-31 → 2026-09-29 | PARITY month | Every TradingView run: first wave, PHASE2, DEEP LAB, v2.x checks. The lab parity gate (research/35–36). | **Heavily seen.** Regression test only; never evidence. |
| 2025-05-04 → 2026-08-31 | **W3** (old "OOS") | B0 / T1–T5 OOS (research/39), B0 D1–D5 buckets on it (`OOS_B0_buckets.csv`), H1 / S1 / S2 OOS (research/44) | **Non-pristine.** It was used twice. For this cycle it is only a third chronological fold, run once after the lock. |
| 2023-12-31 → 2025-05-04 | **VAL** | B0 / T1–T5 VAL (research/38), VAL D1–D5 buckets, the §12 gate (0 cells passed), H1 / S1 / S2 / A1–A3 / B1–B3 VAL | **Non-pristine** for B0 and for the D1–D5 bucket dimensions. The new filters below have never been evaluated on it. |
| 2020-01-05 → 2023-12-31 | **DEV** | Every earlier DEV run (research/37, 44, 46), DEV D1–D5 buckets | Development data. All derivation happens here. |
| 2020-01-01 → 2020-01-05 | warm-up | Engine warm-up | — |
| **≤ 2019-12-31** | **H** (holdout) | **Never downloaded, loaded or run** by any session (dataset start 2020-01-01, research/34 §4 #1; TradingView runs covered 2026 only) | **Pristine, backward in time.** It is run once, after the final lock, and only if a candidate is locked. |
| ≥ 2026-09-30 | FORWARD | Does not exist yet | Real final confirmation (research/23 §3.4). |

**What this session has seen before writing this spec:**
- the aggregate DEV / VAL / OOS tables of research/37–46;
- the **DEV** D1–D5 bucket table (research/37 §8).

It has **not** read the VAL or OOS bucket tables. It knows from research/38 / 42 that **no** D1–D5 cell had the same sign with |z| > 2 in both DEV and VAL.

**Honest consequence.**
- No untouched period remains inside 2020-01 → 2026-09.
- The only untouched **historical** data is pre-2020, which is older and in a different price regime. Gold was about 1 050–1 550 USD, so the fixed-USD engine distances and the fixed 0.50 spread are relatively larger (research/34 §4).
- DEV / VAL / W3 results in this cycle are **non-pristine chronological evaluation**. H is a **pristine but backward** holdout. Only FORWARD data would be a true future test.

## 2. Frame (unchanged; research/34–36)

**Data.**
- OANDA XAU_USD, MID feed, M5 + M1.
- Pivot tie rule left-strict / right-non-strict.
- Engine warm from the dataset start.
- Main dataset 2020-01-01 → 2026-09-30, restored with the existing downloader. It must match `data_manifest.json` bit-for-bit (SHA-256 per file) or be explained.

**Engine.** The v3.1.2 trading engine is the DEEP LAB **B0** engine: PHASE2 A+E, 5M close rejection. It is byte-identical from v2.3 → v3.0 → v3.1 → v3.1.2, as pinned by the static tests. **It is not modified.** Every candidate below only decides whether a B0 signal is **taken**.

**Execution (unchanged ledger).**
- Signal = the completed RTC bar with a valid plan.
- Market entry at the next bar's open.
- Hard stop = the structural stop `setInv`. Limit = the final target (TP2 if it exists, otherwise TP1).
- Same-bar stop + target ordered by 1M; unresolved = AMBIG = stop.
- Thesis / engine-end exit at the next open.
- One trade at a time.
- A signal rejected by a filter is **not taken**. The slot stays free, so a later signal that B0 skipped as busy can be taken. Every candidate is therefore run through the real one-slot ledger, not as a subset of B0's trades.

**Costs.**

| Scenario | Spread | Slippage per non-limit fill |
|---|---|---|
| BASE (registered) | 0.50 | 0.00 |
| STRESS | 0.75 | 0.00 |
| HIGH STRESS | 1.00 | 0.10 |
| REAL (descriptive only) | the actual OANDA ask − bid, averaged over the fill bar's open and the exit bar's open (entry and exit half-spreads), per trade | 0.00 |

- The trade set never depends on the cost scenario. Filter thresholds are fixed in USD / ratios, not re-derived per scenario.
- Net R = gross − cost / 1R, as in the ledger.
- The historical ask − bid distribution by year is reported for the main dataset and, if downloaded, for H.

## 3. Validation design

| Stage | Data | Role |
|---|---|---|
| **S0 baseline** | PARITY, DEV, VAL, W3 | Reproduce the known B0 results exactly: PARITY 109 / −4.680 / +0.237; DEV 2804 trades, net ΣR −549.7, gross −208.3; VAL 1256 / −86.1 / +40.6; W3 1500 / −103.9 / −26.2. Trace-diff equality with the committed `results/research/traces/{DEV,VAL,OOS}_B0.csv`. **Nothing proceeds on a broken baseline.** |
| **S1 DEV** | DEV | Every registered single candidate. Family E is fitted here (DEV only). DEV screen (§6.1). |
| **S2 VAL** | VAL | Only DEV survivors. Independent chronological validation. |
| **S3 combinations** | DEV → VAL | At most two rounds, only from PROMISING candidates (§6.3). |
| **S4 decision + lock** | DEV+VAL | research/23 §6 PROGRESS rules. A single final candidate is locked and committed **before** S5. |
| **S5 W3** | W3 | Run once for the locked candidate. Non-pristine third fold, plus calendar-year slices 2020 → 2026-08. |
| **S6 H** | H | Run once, **only if** the locked candidate passes S5. Pristine backward holdout. |
| FORWARD | ≥ 2026-09-30 | Not available. It is the real final test for anything built. |

- **Walk-forward reading.** The chronological folds are DEV (2020–23) → VAL (2024–25/04) → W3 (2025/05–26/08). Every rule or score is frozen on DEV before VAL is seen.
- **Family E** is trained on DEV only and never re-fitted on VAL or W3.
- **H holdout window.**
  - Signals with open time in **[2016-01-04 00:00, 2020-01-01 00:00) UTC**.
  - Engine warm from **2015-11-01**: a separate engine run over pre-2020 data, ≫ the 3-day convergence W\* of research/36.
  - If OANDA has no data that far back, H starts at the first available month + 1 warm-up month.
  - H must contain ≥ 100 locked-candidate trades, otherwise it is **INCONCLUSIVE**.
  - H data is downloaded **only** at S6.

## 4. Signal-time features (all known at the close of the RTC signal bar i; no bar after i is read)

Notation:
- d = +1 BUY, −1 SELL; b = breakout-confirmation bar (`setConfBar`);
- C = close_i (= `setRtcClose`); S = `setInv`; T = final target (TP2 else TP1); T1 = TP1;
- zNear = the entry-zone near edge (BUY `setZoneTop`, SELL `setZoneBot`); L = `setLevel`;
- ATR_i = `ta.atr(14)` at i.

| Id | Feature | Definition |
|---|---|---|
| F1 | rr | d(T − C) / d(C − S): planned reward : risk of the ledger's actual trade, from the signal close |
| F2 | risk_usd | d(C − S) |
| F3 | tests | the level's completed prior tests at breakout (`setTests`) |
| F4 | lvl_age | bars from level lock to breakout (`setAge`) |
| F5 | members | cluster members of the broken level (`setMembers`; 1 = single pivot) |
| F6 | mem | 1 if the level's origin is MEMORY, else 0 |
| F7 | bo_rng, bo_body, bo_loc, bo_beyond | the breakout candle's range / ATR, body / range, close location, close beyond trigger / ATR (existing D2 fields) |
| F8 | bo_to_rtc | i − b |
| F9 | prog | d(max favourable extreme over bars b..i − zNear) / d(T1 − zNear): share of the way to TP1 already travelled before the entry |
| F10 | rtc_loc | the RTC bar's close location in the trade direction: BUY (C − low) / range, SELL (high − C) / range; 0.5 if range = 0 |
| F11 | depth | d(L − adverse extreme_i) / ATR_i: how far the RTC bar's wick went back **through** the broken level (> 0 = through) |
| F12 | vol | ATR1 / 1-day average ATR at the signal bar (existing D5 `vrS`) |
| F13 | sess_active | 1 if the signal bar is in LONDON 02:00–04:59, NY 07:00–09:59 or LONDON CLOSE 10:00–11:59 New York |
| F14 | h1, m15, s5 | alignment codes (+1 aligned, 0 neutral, −1 against): existing D5 context, `[1]` + lookahead_on |
| F15 | ch_dir | d × chDir: the v3.1.2 structural channel state after bar i, ported exactly from the Pine block (confirmed pivots only). 0 = no active channel. |
| F16 | ch_pos | position inside the active channel **in the trade direction**: BUY (C − lower) / width, SELL (upper − C) / width. NA without a channel. |

The channel port is computed independently of the display toggle.

## 5. Candidate families and variants (18 single candidates; thresholds fixed now)

A variant **takes** a B0 signal only if its condition holds; otherwise the signal is skipped.

### Family A — minimum R:R / trade geometry

| Id | Take the signal only if | Rationale |
|---|---|---|
| **A1** | rr ≥ **1.0** | Reward at least equal to risk. This is the existing display-only LOW R:R tag, made binding. |
| **A2** | rr ≥ **1.5** | A stricter geometry requirement |
| **A3** | risk_usd ≥ **5.00 USD** (registered cost ≤ 0.10 R) | Reject setups whose structural stop is so tight that fixed execution cost dominates. The stop is **not** widened: the setup is rejected. This differs from research/45 A3, which floored the stop. |

The target is never moved.

### Family B — level quality / freshness

| Id | Take only if | Rationale |
|---|---|---|
| **B1** | tests = **0** | Untested (fresh) levels |
| **B2** | tests ≥ **1** | Levels that have been tested at least once. Fresher is not assumed to be better, so both directions are measured. |
| **B3** | lvl_age ≤ **72 bars** (one 6-hour session) | Recent structure |
| **B4** | members ≥ **2** | Clustered (multi-pivot) zones |

### Family C — breakout / retest quality and over-extension

| Id | Take only if | Rationale |
|---|---|---|
| **C1** | bo_to_rtc ≤ **12 bars** (1 hour) | Rejects stale retests |
| **C2** | prog ≤ **0.50** | Rejects entries after more than half of the move to TP1 was already made (chased / extended) |
| **C3** | rtc_loc ≥ **0.60** | Requires a decisive rejection close |
| **C4** | depth ≤ **0.25** | Rejects retests whose wick went more than 0.25 ATR back through the broken level (weak hold) |

The D2 breakout-candle buckets (range, body, close location, beyond-trigger, gap) were already measured with no stable effect, so they are **not** re-tested as filters. They remain available to Family E.

### Family D — BUY / SELL asymmetry and regime

| Id | Take only if | Rationale |
|---|---|---|
| **D1** | vol ≥ **1.0** | Expansion regime |
| **D2** | ch_dir ≥ **0** | Not trading against the active structural channel. New: never measured. |
| **D3** | no active channel, or ch_pos ≤ **0.75** | Not entering in the last quarter of the channel toward the trade direction (no room). New. |
| **D4** | BUY: h1 ≥ 0; SELL: h1 = +1 | Asymmetric. BUY is allowed unless the 1H is against it; SELL only when the 1H is bearish (aligned). Rationale: gold's secular up-drift makes counter-drift continuation weaker. |

Side results for every candidate are reported separately (BUY n / exp / SE, SELL n / exp / SE).

### Family E — interpretable setup-quality score (DEV-only fit)

**Training set.**
- **Every** DEV signal, with its **independent** outcome: the ledger's exact exit rules applied as if the slot were free. The label therefore does not depend on which earlier trade was open.
- Label y = net R at BASE cost, winsorised to [−1.5, +3.0].
- Features: F1 (log of rr clipped to [0.1, 10]), F2 (as 0.50 / risk_usd), F3 (capped at 3), F4 (log(1 + age)), F5 (capped at 4), F6, F7 (4 fields), F8 (log(1 + bars)), F9 (clipped [0, 1]), F10, F11 (clipped [−2, 2]), F12 (clipped [0, 3]), F13, F14 (3 codes), F15, F16 (NA → 0.5), and side (BUY = 1).
- NaN values are replaced by the DEV median.
- Each feature is standardised with DEV mean / SD.

**Models.**

| Id | Model | Take only if |
|---|---|---|
| **E1** | Ridge regression of y on the standardised features. λ is chosen from {1, 10, 100, 1000} by 4-fold **blocked chronological** CV inside DEV (minimum MSE). | score ≥ the DEV 67th percentile (**tier A**) |
| **E2** | E1's score | score ≥ the DEV 33rd percentile (tiers A + B; the bottom tier C is skipped) |
| **E3** | Unit-weight score: Σ sign(ρ_j) · z_j over the features whose DEV univariate correlation with y has \|t\| ≥ 2.0 | score ≥ its DEV 67th percentile |

**Frozen after DEV.** Coefficients, λ, medians, means / SDs and tier cut-offs are written to `results/v4/E_model.json` in the DEV commit and **never re-fitted**.

The score is presented only as tiers (A / B / C). **No probability or % is ever shown.**

## 6. Rules

**Multiple testing.** 18 singles + at most 2 combinations = **20** tests. The paired z threshold is therefore **3.0** (≈ 0.025 / 20, one-sided). This z is research/23's approximate paired statistic.

### 6.1 DEV screen (S1). A candidate goes to VAL only if **all** of the following hold

1. N_DEV ≥ **200** trades.
2. Net expectancy − B0 net expectancy ≥ **+0.03 R** per trade on DEV.
3. Gross expectancy − B0 gross expectancy ≥ **+0.03 R** per trade on DEV. The improvement must be selection, not only cost savings.
4. Paired zΔ on DEV ≥ **2.0**.

Family E is in-sample on DEV. Its DEV numbers are reported as optimistic; VAL decides.

### 6.2 VAL reporting (S2)

Every DEV survivor is run on VAL and every metric in §7 is reported.

### 6.3 PROMISING (eligible for combination)

DEV survivor **and**, on VAL:
- ΔR vs B0 > 0;
- net expectancy − B0's ≥ +0.03;
- gross expectancy − B0's > 0;
- N_VAL ≥ 80.

### 6.4 Combinations (at most two rounds; filters are ANDed, i.e. the signal must pass every component)

- **K1 (round 1).** The AND of the best PROMISING variant of **each** family A–D that has one (best = highest DEV+VAL net expectancy). It runs only if ≥ 2 of the families A–D are PROMISING.
  - Rationale: level quality + acceptable geometry + non-extended entry + regime are distinct, non-redundant mechanisms.
- **K2 (round 2).** It runs only if K1 ran and K1 is not PROGRESS.
  - If E is PROMISING: K2 = K1 AND E2 (skip tier C).
  - Otherwise: K2 = the leave-one-family-out subset of K1 with the highest **DEV** net expectancy, chosen on DEV only, then judged on VAL.
- Combinations are judged by the same §6.5 rules.

### 6.5 PROGRESS (DEV+VAL; research/23 §6 unchanged, z = 3.0)

A candidate reaches PROGRESS only if **every** rule holds:

| # | Rule |
|---|---|
| 1 | ≥ 300 trades (DEV+VAL) |
| 2 | Net expectancy ≥ +0.05 over DEV+VAL, **and** ≥ 0 in DEV **and** ≥ 0 in VAL |
| 3 | Net PF ≥ 1.10 |
| 4 | ΔR > 0 in DEV and in VAL, and zΔ ≥ 3.0 over DEV+VAL |
| 5 | Gross expectancy ≥ 2 × average cost |
| 6 | Net ≥ 0 at 0.75; net ≥ −0.02 at 1.00 + 0.10; breakeven spread ≥ 0.80 |
| 7 | DD ≤ 1.1 × B0's DD, and total net ≥ 2 × DD |
| 8 | Both chronological halves net ≥ 0, and ΔR ≥ 0 in each |
| 9 | Expectancy without the best 5 ≥ 0, and ΔR > 0 after removing the 5 largest positive differences |
| 10 | Each side ≥ −0.05, each side ≥ 30 % of trades, and no side worsening by > 1 SE |
| 11 | Pessimistic (AMBIG = stop) net expectancy ≥ 0 |

**REJECT** if any of:
- ΔR < 0 (DEV+VAL);
- gross expectancy ≤ 0 (DEV+VAL);
- the improvement disappears without the best-5 differences;
- the improvement is confined to one side while the other worsens by > 1 SE.

Everything else is **HOLD**, which means no code change. This is implemented by `rules.evaluate_candidate` with `z_pass = 3.0`.

### 6.6 Final lock (S4)

- If ≥ 1 candidate (single or combination) is PROGRESS:
  - lock the one with the highest DEV+VAL net expectancy (tie → fewer conditions);
  - commit `results/v4/lock.json` **before** S5.
- If **none** is PROGRESS: **STOP**.
  - No v4. v3.1.2 stays live.
  - H is **not** downloaded or run; it stays pristine for future research.
  - W3 is run **descriptively** for the best PROMISING (or, if none, the best DEV-surviving) candidate, for the record only.

### 6.7 S5 — W3 confirmation (run once for the locked candidate)

The locked candidate must satisfy **all** of:
- ≥ 100 trades;
- net expectancy ≥ 0;
- net PF ≥ 1.0;
- ΔR vs B0 ≥ 0;
- neither side < −0.10;
- net at 0.75 ≥ 0;
- **time slices:** net expectancy ≥ 0 in at least 4 of the 6 calendar-year slices 2020 … 2025 that have ≥ 30 trades (DEV / VAL / W3 union; the 2026 part of W3 is reported alone).

Failure → **REJECT**; H is not run.

### 6.8 S6 — H confirmation (pristine backward holdout; once)

The same checks as S5 (except the year-slice clause, which is replaced by "both chronological halves of H ≥ 0 net"), plus **gross expectancy > 0**.

| H outcome | Classification |
|---|---|
| **Pass** | **RESEARCH-VALIDATED ON A PRISTINE BACKWARD HOLDOUT, NOT FORWARD-VALIDATED** → v4 is built |
| Fail | **REJECT** → no v4 |
| < 100 trades | **INCONCLUSIVE** → no v4; forward data needed |

## 7. Metrics reported per candidate and segment

- N, BUY N, SELL N;
- gross and net expectancy; total gross and net R;
- net PF; win rate (descriptive); average winner and loser;
- max DD (R);
- paired ΔR vs B0, SEΔ, zΔ;
- SE and t of the mean;
- first-half and second-half expectancy;
- average cost per trade in R;
- net expectancy at STRESS, HIGH STRESS and REAL;
- breakeven spread;
- expectancy without the best 5;
- AMBIG count;
- BUY / SELL expectancy with SE.

Machine-readable: `external_lab/results/v4/{S0_baseline, DEV, VAL, combos, decision, lock, W3, H}.json`.

## 8. Implementation safeguards

- **Stage gating.** `xlab.v4 --stage` refuses:
  - VAL until `DEV.json` + `E_model.json` are committed and clean;
  - the decision until VAL (and any combos) are committed;
  - W3 until `lock.json` is committed;
  - H until `W3.json` is committed with a PASS;
  - any second W3 or H run.
- **No lookahead.** Features read bars ≤ i only. Tests: truncating the data after bar i leaves every feature of signal i unchanged. The filter never reads the trade outcome.
- **Bug fixes.** Any fix after a result is seen is documented separately (commit message + research/51–53). A fix may not change a definition in this file.

## 9. v4 build rule

- A v4 Pine file (`XAUUSD_5M_Structure_Zones_v4_0_LIVE.pine.txt`) is built **only** after an S6 PASS.
- It keeps v3.1.2's display / context layer and adds **only** the validated filter / tier.
- It keeps the engine byte-identical and adds regression tests.
- Otherwise: `XAUUSD_5M_Structure_Zones_v3_1_2_CHANNEL_LIVE.pine.txt` remains the live file, and research/54 records the failure.
