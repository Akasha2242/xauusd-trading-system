# 30 — Deep Lab Test Specification (frozen before coding)

**Status:** specification only. No Pine code yet. v2.2 is **not** modified, and no v2.3 is being built.

**Scope:** the ten items approved from research/28–29. Every definition below is **frozen**. A threshold written here may not be changed after any lab result has been seen. A change requires a new, separately counted test.

## 0. Common frame (identical for every run)

| Item | Frozen value |
|---|---|
| Instrument / chart | OANDA:XAUUSD, 5M, standard candles |
| Engine | `XAUUSD_5M_Research_Strategy_v2_PHASE2.pine`, mode **A+E**, all engine inputs at their defaults, A/E constants unchanged (MEM 288/30, CLUST 0.25/0.80) |
| Execution | Signal on the completed bar's close; market entry at the **next bar open**. Hard stop = `setInv`. Limit = final target (TP2 if it exists, else TP1). Thesis / engine-end exit at the next open. Same-bar stop + target resolved by open, then 1M, else scored as a stop. One trade at a time; one trade per setup. |
| R | 1R = \|actual entry (next open) − setInv\|. Gross R and net R = gross − (spread + slip × non-limit fills) / 1R. |
| Costs | Primary: spread 0.50, slip 0.00. Stress rows: 0.75 / 1.00 + 0.10. Plus breakeven spread. |
| Segments | research/23 §3: pre-seen history `P = [T0, 2026-08-31)`, split chronologically DEV 60 % / VAL 20 % / untouched OOS 20 %. The seen month is reported but is never evidence. |
| Session clock | **America/New_York** (IANA, DST-aware), via `hour(t, "America/New_York")` / `minute(t, …)` on bar **open** times. |
| ATR | `ta.atr(14)` (engine ATR). Normalisation uses **`atr[1]`** (ATR up to the previous completed bar), so the measured bar is not part of its own denominator. |
| Non-repaint (all) | Decisions only on `barstate.isconfirmed`. HTF data via `[1]` + `lookahead_on`. Pivots used from `confBar`. No `timenow`, no `varip`. The strategy uses `calc_on_every_tick = false`. |
| Multiple testing | Trade-changing variants in this lab: **T1 touch, T2 continuation, T3 rollover exclusion, T4 time stop, T5 calendar levels** (5). The paired-improvement threshold rises to **z ≥ 2.6** (one-sided ≈ 0.025 / 5). Descriptive items (D1–D5) are not hypothesis tests; §12 covers how they can become one. |

**Baseline parity (every run).**
- Where a variant's rule does not fire, its signals equal the baseline's, bar for bar.
- The shadow CONTROL/baseline ledger in the same run reports introduced / removed / changed trades. This extends the PHASE2 decomposition.
- **Exception:** a skipped or shortened trade can let a later signal fill that the baseline skipped as "busy". Those trades are reported separately as **knock-on** trades.

---

## 1. B0 — Baseline: A+E, 5M close rejection

| Field | Definition |
|---|---|
| Formula | PHASE2 A+E exactly, with `Retest confirmation mode = CLOSED-CANDLE REJECTION`. RTC on completed bar *t* when the zone is touched (d·(adverse extreme − zone near edge) ≤ 0), after move-away, and d·(close_t − setLevel) > 0. Signal = RTC with a valid trade plan (F-06). |
| Timing | Signal at the close of *t*; entry at the open of *t+1*. |
| Trades? | Reference |
| Non-repaint | As PHASE2 (audited) |
| Pass/fail | None. Its run must reproduce the reported A+E numbers on the seen month (106 trades, net ΣR −3.02) before any other run is trusted. |
| Identical | Everything |

## 2. T1 — Touch-entry model

| Field | Definition |
|---|---|
| Formula | B0 with `Retest confirmation mode = TOUCH ONLY` (the existing engine branch). RTC on completed bar *t* when the zone is touched after move-away, TP1 is not touched on *t*, and the setup is not invalidated at the close of *t*. |
| Timing | Signal at the close of the touch bar *t*; entry at the open of *t+1*. **No intrabar entry is simulated.** |
| Trades? | **Yes** (mode switch; the engine path changes) |
| Non-repaint | Unchanged; completed bars only |
| Pass/fail | Paired against B0 on DEV+VAL. The live default may **remain TOUCH** only if ΔR(T1−B0) ≥ 0 in DEV **and** VAL, zΔ > −1.0 (not detectably worse), and cost stress at 0.75 is not worse than B0. **Otherwise the live default must revert to 5M close rejection.** Promotion as *better* needs zΔ ≥ 2.6 plus the research/23 §6 absolute rules. |
| Identical | Engine, levels, A+E, targets, stops, execution, costs |

## 3. T2 — Rejection + next-bar continuation

| Field | Definition |
|---|---|
| Formula | The engine runs exactly as B0. A B0 signal at bar *t* (RTC + valid plan) becomes a **candidate**. At the close of *t+1* the candidate becomes a signal only if **all** hold:<br>(a) the engine setup is still active and was not invalidated or reset on *t+1*;<br>(b) d·(close_{t+1} − close_t) > 0, i.e. *t+1* closes beyond the RTC close;<br>(c) TP1 was not touched on *t+1* (d·(favourable extreme_{t+1} − TP1) < 0);<br>(d) d·(close_{t+1} − setInv) > 0.<br>Otherwise: no trade, counted as "continuation failed". |
| Timing | Signal at the close of *t+1*; entry at the open of *t+2*. Stop, target and plan are the frozen B0 values. 1R is taken from the actual entry. |
| Trades? | **Yes** (fewer, later entries) |
| Non-repaint | Uses only completed bars *t* and *t+1* |
| Pass/fail | Paired against B0: zΔ ≥ 2.6 plus the research/23 §6 absolute rules. Also report the share of B0 signals removed, and the net R those removed signals had in B0. |
| Identical | Engine, stops, targets, costs; the signal is only delayed or filtered |

## 4. D1 / T3 — Session buckets and the one rollover exclusion

| Field | Definition |
|---|---|
| Buckets (D1, descriptive) | By the **signal bar's open time** in New York time, first match wins:<br>`ROLL` 16:30–18:29<br>`ASIA` 20:00–23:59<br>`LONDON` 02:00–04:59<br>`NY` 07:00–09:59<br>`LCLOSE` 10:00–11:59<br>`OTHER` all remaining times.<br>For T2 the signal bar is *t+1*. |
| T3 formula (trade-changing) | B0, but a signal is **not taken** when the signal bar's open time is within **16:30–18:29 New York**. The engine is unaffected, and trades already open are managed normally. |
| Timing | Evaluated at the signal close |
| Trades? | D1: no. T3: **yes** (subset of B0 plus knock-on trades) |
| Non-repaint | Bar time only; no `timenow` |
| Pass/fail | D1: §12 rule. T3: paired against B0, zΔ ≥ 2.6; net expectancy at spread 1.00 + 0.10 must improve; no side worse by more than 1 SE. |
| Identical | Everything except skipping signals in that window |

## 5. D2 — Breakout displacement (descriptive only)

Measured on the **breakout-confirmation bar b** (`setConfBar`) and recorded in the setup/trade record at the close of *b*. Here d = +1 BUY, −1 SELL and R_b = high_b − low_b.

| Field | Formula | Fixed buckets |
|---|---|---|
| Range / ATR | R_b / atr[1] at *b* | < 0.75 · 0.75–1.25 · > 1.25 |
| Body / range | \|close_b − open_b\| / R_b (na if R_b = 0) | < 0.5 · ≥ 0.5 |
| Close location | BUY: (close_b − low_b) / R_b. SELL: (high_b − close_b) / R_b. | < 0.7 · ≥ 0.7 |
| Close beyond trigger | d·(close_b − setTrig) / atr[1] | < 0.25 · 0.25–0.5 · > 0.5 |
| 3-candle gap at breakout | BUY: low_b > high_{b−2}. SELL: high_b < low_{b−2}. | yes / no |

- **Trades?** No.
- **Non-repaint:** bars *b*, *b−1*, *b−2* only, all known at the close of *b*. The gap is defined with *b* as the third candle, so no future bar is needed.
- **Pass/fail:** §12. A later single rule (not run in this lab) would be **range/ATR ≥ 1.0**, pre-registered now.
- **Identical:** everything.

## 6. T4 — One fixed time stop

| Field | Definition |
|---|---|
| Formula | For an open trade with entry bar *e* (filled at open_e): at the close of bar **e+5** (six completed bars *e … e+5*), compute MFE_R = max over *e…e+5* of d·(favourable extreme − entry) / 1R. If the trade is still open and **MFE_R < 0.5**, exit at the **open of e+6** (market order, non-limit cost; exit code `TIME`). |
| Timing | Checked once only, at the close of *e+5*. Earlier stop, target or thesis exits take precedence as in B0. |
| Trades? | **Yes** (exits; knock-on entries possible) |
| Non-repaint | Uses completed bars *e…e+5* |
| Pass/fail | Paired against B0: zΔ ≥ 2.6 plus the research/23 §6 absolute rules. Report the number of TIME exits, their net R, and what B0 earned on those trades. |
| Identical | Entries, stops, targets, engine |

## 7. T5 — Calendar and Asian-range levels

| Field | Definition |
|---|---|
| Level values | PDH/PDL = `request.security(ticker, "D", [high[1], low[1]], lookahead_on)`. PWH/PWL = the same with `"W"` (the feed's own D/W sessions). **Asian range** ASH/ASL = highest high / lowest low of 5M bars whose open time is in **20:00–23:59 New York** (previous evening). It is final at the first bar with open ≥ 00:00 NY and valid until 19:59 NY. |
| Adoption rule | The first-wave D rule with the **na bug fixed**. On idle bars (no active setup), after A's memory adoption:<br>• a resistance-side candidate (PDH, PWH, ASH) must be > close and nearer than the locked resistance, or none is locked;<br>• support side mirrored (PDL, PWL, ASL);<br>• if several qualify, the **nearest** wins.<br>Each value is adopted at most once: `na(used) or value != used`. |
| Lock behaviour | Locked like a memory level: lockBar = this bar, fresh breakout on a later bar, full sequence (move-away → retest → RTC → plan). **Never clustered** (E only applies to pivot locks). **Not flipped into A memory** when consumed, so T5 stays isolated from A. |
| Trades? | **Yes** |
| Non-repaint | D/W use `[1]` + `lookahead_on` (completed periods only). The Asian range uses only completed bars of a window that has closed. |
| Pass/fail | Paired against B0: zΔ ≥ 2.6 plus the research/23 §6 absolute rules. Report adoptions, breakouts and trades by origin (PDH/PDL/PWH/PWL/ASH/ASL). |
| Identical | Pivot levels, A, E, geometry, execution |

## 8. D3 — Compression before breakout (descriptive only)

| Field | Definition |
|---|---|
| Formulas | At breakout bar *b*, over the 12 completed bars **b−12 … b−1**:<br>**CR** = (highest high − lowest low) / atr[1] at *b*.<br>**VR** = atr[1] / SMA(ATR, 288)[1]. |
| Buckets | CR: < 2.0 · 2.0–3.5 · > 3.5. VR: < 0.8 · 0.8–1.25 · > 1.25. |
| Timing | Known at the close of *b* |
| Trades? | No |
| Non-repaint | Past bars only |
| Pass/fail | §12 |
| Identical | Everything |

## 9. D4 — Walk-Away Analysis (post-exit diagnostics)

For every closed trade with exit bar *x*, exit price X, side d and 1R:

| Field | Formula |
|---|---|
| WA_k (k = 1, 3, 6, 12) | d·(close_{x+k} − X) / 1R |
| Post-exit MFE_12 / MAE_12 | max d·(favourable extreme − X) / 1R, and max d·(X − adverse extreme) / 1R, over bars *x+1 … x+12* |
| Target-after-stop | For STOP / AMBIG / THESIS / TIME exits: did the favourable extreme reach the trade's final target within *x+1 … x+48*? |
| Stop-after-target | For TARGET exits: did the adverse extreme reach setInv within *x+1 … x+48*? |

- **Timing:** each field is finalised when its window has completed. Trades whose windows are unfinished are reported as **PENDING** and are excluded from WA averages.
- **Trades?** No.
- **Non-repaint:** the fields use bars **after** the exit by design. They are post-hoc diagnostics, stored separately, and never read by any entry, exit or engine logic.
- **Pass/fail:** none. Descriptive, interpreted as follows:
  - a high target-after-stop share points to stop placement;
  - a high WA_12 after TARGET points to exits that are too early;
  - a low MFE before losses points to entry selection.
- **Identical:** everything.

## 10. D5 — Regime diagnostics (descriptive only)

Taken at the **signal bar**:

| Field | Definition | Buckets |
|---|---|---|
| 1H structure vs trade | FIXED `f_htfStructure(2,2)` on "60" via `[1]` + `lookahead_on`. Aligned if BULL & BUY or BEAR & SELL; counter if opposite; otherwise neutral. | aligned · neutral · counter |
| 15M structure vs trade | Same on "15" | same |
| 5M structure | `f_classify` of the last two major 5M pivot highs and lows (confirmed pivots), relative to the trade | same |
| Volatility | VR as in D3 | < 0.8 · 0.8–1.25 · > 1.25 |
| Session | D1 buckets | D1 |
| Side | BUY / SELL | — |

- **Trades?** No.
- **Non-repaint:** HTF uses `[1]` + `lookahead_on`; 5M pivots are used from `confBar`.
- **Pass/fail:** §12.

---

## 11. Output per run (required)

1. The research/23 §5 metric set, including BUY/SELL, halves, best-5 and cost stress.
2. The paired decomposition against the in-run B0 shadow ledger: introduced, removed, changed-common and knock-on trades.
3. A per-trade export (order comment / CSV) carrying D1–D5 fields and the exit code.

## 12. Descriptive-to-rule gate (D1–D5)

A bucket may only become a **new, separately counted** trade-changing test if all of the following hold:
- ≥ 30 trades in that cell in **each** of DEV and VAL;
- the cell's net expectancy differs from the segment's overall expectancy by more than 2 SE, with the **same sign** in DEV and VAL;
- the rule is written down before OOS is looked at.

Otherwise the bucket stays descriptive. Roughly 60 cells are inspected, so about 3 are expected to look "notable" by chance.

## 13. Explicitly out of scope

- Threshold tuning.
- Combining T1–T5.
- Liquidity-sweep reversal (S-7) and premium/discount (S-8): deferred until this lab reports.
- Any change to v2.2.
- Building v2.3.
