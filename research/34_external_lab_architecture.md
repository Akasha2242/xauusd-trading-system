# 34 — External Lab Architecture (Python port of v2.3 DEEP LAB)

> **Update, session 2 (2026-09-29): the pipeline is complete.** The session-1 status below is kept as written.
> - OANDA data was downloaded and validated (research/35). The session-1 downloader truncated M1 pagination; this was fixed and re-downloaded.
> - The parity gate selected OANDA **MID**, which reproduces TradingView B0 exactly (research/36).
> - Segments were locked; DEV, VAL, the decision and OOS were run in that order (research/37–39).
> - Final result: **B0 and T1–T5 all REJECT** (research/40). Next live indicator: v2.3 LIVE (research/41).
> - The §4 pre-registered choices were applied unchanged. The runner stages are now `dev` → `val` → `devval` → `oos`, each refusing to run before the previous stage's outputs are committed. The research component comes from the frozen parity reference, not from a CLI argument.

**Status (session 1, 2026-09-29):**
- The lab is **built and unit-tested offline**: 53 tests pass, plus 1 parity regression test that is skipped until data exists.
- **No market data has been downloaded yet.** The environment's network policy denied `api-fxpractice.oanda.com` (proxy 403 on CONNECT).
- Parity, DEV / VAL / OOS and reports 35–41 therefore still have to be run. See §6 for the hand-off.
- **No results of any kind have been seen.** Every choice in §4 is fixed **before** any data exists.

**Scope:** research only. There is no order routing, no broker or account endpoint, and no live or demo trading. The OANDA token is used only for `GET /v3/instruments/XAU_USD/candles`.

## 1. Layout (`external_lab/`)

| Path | Content |
|---|---|
| `requirements.txt`, `pyproject.toml` | Pinned dependencies: numpy, pandas, pyarrow, requests, pytest. Python 3.11. |
| `config/lab.toml` | Instrument, dataset window, costs, parity references, segment protocol. The engine constants live in `xlab/config.py`, frozen. |
| `xlab/pine/ta.py` | Pine built-ins, bar-exact: `ta.atr` (RMA seeded by SMA), `ta.pivothigh/low` (tie rule configurable, §3), `ta.highest/lowest`, `ta.sma`, `x[k]`. |
| `xlab/pine/clock.py` | America/New_York clock (IANA, DST-aware). Feed trading day / week = the 17:00 New York session boundary. |
| `xlab/engine/context.py` | Every series the script computes outside the engines: ATR, pivots, 1M intrabar mapping, NY minute, rollover flag, PDH/PDL/PWH/PWL (`[1]` + `lookahead_on`), Asian range, D2/D3 inputs, 1H/15M structure (`[1]` + `lookahead_on`). |
| `xlab/engine/core.py` | **Line-by-line port** of `f_engine`, `f_plan`, `f_adopt`, `f_adoptCal`, `f_adoptLevel`, `f_lockMeta`, `f_cluster`, `f_confMeta`, `f_track`, `f_boDiag`, the shared pivot step (`f_pushP`, `f_markBroken`), `f_invFresh`, `f_target` and the 1M order helpers. |
| `xlab/engine/run.py` | Shared pivot step, then eB (A+E close rejection), eT (touch) and eC (calendar), in the Pine order: reset events → pivots → engines → plans → D2/D3. Records what the ledgers read. |
| `xlab/ledger/ledger.py` | Port of `f_mkRec`, `f_open`, `f_led` (B0, T1, T2, T3, T4, T5), `f_wa`. Replayed per signal window. |
| `xlab/analysis/stats.py` | `f_stats` and the research/23 §5 set: halves, best-5, SD/SE/t, cost stress, breakeven spread, ambiguous upper bound, BUY/SELL SE. `f_pair`: paired ΔR, SEΔ, zΔ. |
| `xlab/analysis/rules.py` | research/23 §6 rules with z ≥ 2.6 (research/30 §0), the T1 live-default clause, the T3 clauses, OOS confirmation, and the B0 absolute-rule reading. |
| `xlab/analysis/segments.py` | T0, the 60 / 20 / 20 split, and nearest-Sunday 00:00 UTC rounding. |
| `xlab/analysis/diagnostics.py` | D1–D5 buckets (ALL / BUY / SELL, with z vs the segment mean), D4 walk-away, T3/T4 knock-on separation. |
| `xlab/trace/trace.py` | Trade trace CSV/JSON (the research/33 §7 columns plus exact UTC times) and the **automated trace diff**: first differing signal; missing / extra trade; level; plan; fill; exit; R. |
| `xlab/data/oanda.py`, `store.py`, `integrity.py` | Paginated BAM candle download, per-month parquet cache plus a SHA-256 manifest, and integrity checks. |
| `xlab/cli.py`, `xlab/pipeline.py`, `xlab/research.py` | `xlab download · integrity · parity · segments · research --stage devval / oos · trace-diff`. |
| `tests/` | Unit and regression tests (§5). |

**Speed.** On synthetic data: context 0.16 s, 3 engines 0.83 s and 6 ledgers 0.12 s per 20 000 bars. The full ~6.7-year M5 history (≈ 480 k bars) is estimated at about 30 s per engine pass.

## 2. Fidelity notes (Pine → Python)

- **na semantics.** Float na is NaN; int na is `None`. Python's NaN comparisons are false, as in Pine. Every `!=` that can see na is guarded exactly like the source (`na(used) or v != used`).
- **Evaluation order per bar.** The order is identical to the script:
  1. `f_resetEv` ×3;
  2. shared pivot push and mark;
  3. `f_engine` ×3, then `f_plan` ×3, then `f_boDiag` ×3;
  4. ledgers in order L0 … L5 (T3's skip counter before its step), then walk-away.
- **`f_markBroken` speed-up.** It keeps only the list of still-intact pivots. It is exactly equivalent, because only intact pivots are ever written; a test compares it to the naive loop.
- **Engine vs ledger windows.** Engines run on every bar. The ledgers take signals only when the signal bar's **open** time is within `[start, end]` (Pine `inWin`), and a trade opened in the window runs to its natural exit.
  - A trade still open at data end is not booked (reported as `open_at_end`).
- **Engine 1M.** `iUse1m` is false by default, so the engines never read 1M.
- **Ledger 1M.** The ledger uses 1M only for a same-bar stop + target, via `f_orderAdvFav` on the minute bars whose open falls inside the 5M bar. Pine requires `array.size > 1`.
- **DEEP LAB vs TradingView on long history.** TradingView supplies intrabars only for the most recent ~100–200 k intrabars. The external lab has 1M data for the whole history, so fewer trades end as AMBIG than a Deep Backtesting run would give.
- **Calendar sessions.** D/W follow the feed's 17:00 New York session, as OANDA's daily candle does.
- **HTF alignment.** 1H/15M bars are UTC-aligned. The feed's 18:00 New York open is on the hour, so the alignment is the same.
- **Descriptive-only parts.** HTF, D2–D5 and walk-away are never read by any decision.

## 3. Parity gate design (automated; research/36)

Reference, on the same chart and data, from the user's TradingView runs:

| Window | B0 trades | Net ΣR | Gross ΣR | Net PF | Status |
|---|---|---|---|---|---|
| 2026-08-31 00:00 → 09-29 23:59 UTC | **109** | **−4.68** | **+0.24** | 0.87 | **Target** |
| 2026-08-31 23:30 → 09-29 23:59 UTC | 103 | −5.87 | −1.16 | 0.84 | Invalid as the target (wrong start), but a valid **second observation** of the same engine on the same data |

**Data end of the reference runs.** Both runs were made between the 12:47 and 13:10 UTC commits on 2026-09-29. The unconfirmed realtime bar is never processed, so the gate sweeps the data end over 12:30–13:10 UTC in 5-minute steps.

**Unknowns resolved by the gate, not by tuning:**
1. **Feed component.** OANDA bid, mid or ask.
2. **Pivot tie rule.** TradingView's `ta.pivothigh/low` behaviour on equal highs/lows is undocumented. Four combinations of left-strict / right-strict are run.
3. **Data end.** As above.

No engine input, constant, cost or rule may be varied to reach parity.

**Pass criterion:**
- the main target lies within the DEEP LAB tolerance (±1 trade and ±0.30 R);
- the exact match of trades, net and gross is reported;
- the second observation must be consistent.

**Result files.**
- The chosen component and tie rule are frozen in `results/pine_semantics.json` and `results/parity/parity_reference.json`.
- Once those exist, the parity month becomes the regression test `tests/test_parity_regression.py`.

**Evidence.** Only aggregates are available from TradingView: no TV trade list exists in the repo. Trade-level diffs therefore compare lab traces with each other: component vs component, tie rule vs tie rule, data end vs data end. If the user later exports the TV trade list, `xlab trace-diff` compares it directly.

## 4. Choices fixed BEFORE any data or result (pre-registration addendum to research/23 / 30)

| # | Item | Fixed value / rule | Why |
|---|---|---|---|
| 1 | Dataset | OANDA XAU_USD M5 + M1, BAM, **2020-01-01 00:00 UTC** → 2026-09-30 00:00 UTC; complete candles only | "Several years" (≈ 6.7 y of P). ≫ 300 / 100-trade minima. |
| 2 | "First loaded bar" | first M5 candle of the dataset | research/23 §3.1 |
| 3 | T0 | open of the first bar of the **3rd trading day** (17:00 NY sessions) | "discard the first 2 trading days" |
| 4 | Segments | research/23 §3 exactly: 60 / 20 / 20 by calendar time of `[T0, 2026-08-31)`, inner boundaries rounded to the nearest Sunday 00:00 UTC (a tie goes to the earlier Sunday). Frozen by `xlab segments` before any ledger run. | protocol |
| 5 | Segment runs | each segment is a separate window run (engine warm from dataset start); DEV+VAL = the union of the DEV and VAL runs' trades | = two TradingView runs combined |
| 6 | Rule 8 ΔR halves | split at the signal bar of the candidate's first second-half trade (trade-count halves as in `f_stats`); B0 trades assigned by signal bar | protocol leaves it open |
| 7 | Rule 9 | ΔR minus the 5 largest positive per-trade differences among **introduced trades and Δcommon**, as the text says; the version including removed trades is reported descriptively | literal reading |
| 8 | Rule 10 "1 SE" | SE of **B0's** side mean on the same segment | reference variability |
| 9 | Rule 12 | **N/A**: the external ledger already orders same-bar events with 1M (the Bar Magnifier equivalent). Cost / fill robustness is covered by rule 6 plus descriptive bid/ask spread statistics (research/35). | "if available" |
| 10 | B0 PASS/HOLD/REJECT | research/30 gives B0 none. B0 is read as a stand-alone strategy under the **absolute** research/23 §6 rules (1, 2, 3, 5, 6, 7b, 8a, 9a, 10, 11) and the CONTROL clause: gross ≤ 0 on DEV+VAL → REJECT (no gross edge). OOS confirmation as for candidates. | user request |
| 11 | z with zero changed trades | z = 0 (identical to B0) | Pine shows "—" |
| 12 | Profit factor with no losers | +∞ (Pine: na) | edge case |
| 13 | OOS | `xlab research --stage oos` refuses to run unless `results/decision_devval.json` is committed unmodified | research/23 §6 "run once, after the written decision" |
| 14 | Parity-selected semantics | the component and tie rule from §3 are used unchanged for DEV / VAL / OOS | no re-selection on long history |

**Known limitation, recorded now.** The engine's fixed-USD inputs, the 0.50 spread and the USD buffers were designed around 2026 prices, with gold far above its 2020–2023 levels. Relative to ATR, they are larger in the early DEV years. This is inherent to the frozen protocol, is reported, and is **not** corrected.

## 5. Tests (`external_lab/tests`, run with `.venv/bin/python -m pytest`)

- **Pine primitives:**
  - pivot confirmation timing and all tie rules;
  - ATR seed and recursion;
  - highest / lowest / shift / sma;
  - New York DST conversion;
  - the 17:00 trading-day and week boundary;
  - nearest-Sunday rounding;
  - T0 warm-up.
- **Engine:**
  - fresh close breakout;
  - a wick is not a breakout;
  - previous close must be on the near side;
  - no breakout on the lock bar;
  - move-away before retest;
  - close-rejection RTC after a failed close;
  - touch variant;
  - move-away plus touch on the same bar is not counted;
  - TP1 without retest is not chased;
  - expiry before RTC only;
  - invalidation beyond the stop;
  - reclaim invalidation;
  - plan invalid without a structural stop;
  - calendar adoption (na-safe, once per value, only in eC);
  - level memory flip, adoption and retirement;
  - cluster chain-merge with a width cap;
  - invalidation / target search;
  - the markBroken speed-up equals the naive loop.
- **Ledger:**
  - next-open entry and R;
  - same-bar stop-first / target-first by 1M;
  - same minute gives AMBIG, scored as a stop;
  - no 1M gives AMBIG;
  - open beyond the stop;
  - gap-through-stop exclusion;
  - thesis and engine-end exits at the next open, with slippage counted twice;
  - one trade slot / busy skip;
  - window gating;
  - T3 rollover skip;
  - T4 time stop (and no stop with MFE);
  - T2 taken, failed, and TP1 touched on t+1.
- **Analysis, trace and data:**
  - `f_stats` definitions, cost stress, breakeven spread;
  - the decomposition identity ΔR = introduced − removed + Δcommon, and z;
  - ambiguous upper bound;
  - REJECT paths, the T1 clause, OOS confirmation;
  - trace diff (first difference, missing / extra);
  - OANDA parsing, pagination, incomplete-candle drop, token masking;
  - full-pipeline determinism and invariants on a 4 000-bar random walk.
- **Parity regression:** skipped until the parity reference exists.

## 6. Hand-off: what the next session runs (network access to `api-fxpractice.oanda.com` required)

```bash
cd external_lab
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
export OANDA_API_TOKEN=...        # given by the user in the session; never written to the repo
.venv/bin/python -m xlab.cli download
.venv/bin/python -m xlab.cli integrity                # -> results/data_integrity.json (research/35)
.venv/bin/python -m xlab.cli parity --trace          # -> results/parity/ (research/36)
.venv/bin/python -m xlab.cli segments                # freeze -> results/segments.json, commit
.venv/bin/python -m xlab.cli research --stage devval --component <parity component>   # research/37, 38; commit decision
.venv/bin/python -m xlab.cli research --stage oos --component <parity component>      # research/39, 40
```

Then, and only after research/40 is locked, write research/41 and build the next live indicator from v2.2 with only the justified changes.
