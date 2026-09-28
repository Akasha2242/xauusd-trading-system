# 21 — v2 Experiment Mapping (first wave)

**File:** `XAUUSD_5M_Research_Strategy_v2_EXPERIMENTS.pine` (Pine v6 `strategy()`, 1731 lines).
**Status:** STATIC REVIEW PASSED — REQUIRES TRADINGVIEW COMPILATION.
**Control reference:** `XAUUSD_5M_Research_Strategy_v1_1_FIXED.pine` — TradingView run on OANDA:XAUUSD 5M: 104 closed trades, PF 0.972, gross P/L −$43.81, BUY +$40.46, SELL −$84.27. No parameter was changed because of this result.

## 1. Architecture

- The v1.1 FIXED engine is reproduced with identical logic. Its state now lives in an `Eng` object (`e.` prefix instead of globals), so two engines run on every completed bar:
  - **EXPERIMENT engine (`ex`)** runs the selected mode and drives all orders and the R ledger.
  - **SHADOW CONTROL engine (`ctl`)** always runs CONTROL; it is used only to count signals changed vs control.
- The pivot storage and pivot "broken" marking run once per bar in a shared step before both engines. In v1.1 they ran inside the engine's structure step; level locking never reads those arrays, so the order change cannot alter CONTROL decisions.
- Experiment hooks are marked `[V2 EXP]` and do nothing in CONTROL:
  - lock metadata;
  - candidate adoption on idle bars;
  - the freshness gate;
  - zone-edge selection;
  - setup-origin metadata;
  - the descriptive test tracker.
- The trade layer (entry at the next open, hard stop at `setInv`, final-target limit, thesis exit at the next open, pessimistic handling of same-bar ambiguity, costs, sizing) is identical to v1.1 FIXED; it just reads the experiment engine's fields.
- **One experiment at a time:** a single dropdown, `Experiment mode`, default **CONTROL**. The named flags `expLevelMemory`, `expTestCounting`, `expLevelFreshness`, `expCalendarLevels` and `expClusteredZones` are derived from it, so at most one can be true.

## 2. CONTROL parity requirement

In CONTROL mode:
- "Signals changed: introduced / removed" must read **0 / 0**; this is a self-check that the two engine copies agree.
- The trade count must match the v1.1 FIXED strategy (**≈104**) on the same history and settings.

Possible sources of a mismatch that must be explained before trusting experiments: different loaded history or start bar, a different plan or Deep Backtesting setting, or Bar Magnifier differing between runs. A logic mismatch would show up as a non-zero "changed" count in CONTROL; if that happens, report it.

## 3. Experiments (predefined defaults — not tuned, not inputs)

| Mode | What changes | Fixed research defaults | Counters / diagnostics |
|---|---|---|---|
| **A — Level memory / role reversal** | When a level is consumed by a confirmed breakout it is stored as a `MLvl` object: price, original role, lock bar, break bar, current (flipped) role, buffer, active/adopted/retired. On idle bars, an active flipped level becomes an eligible candidate if it is on the correct side of the close and nearer to price than the locked level. It is then adopted once and locked exactly like a pivot level, so it still needs a fresh breakout → move-away → retest → rejection → valid plan. A flipped level is retired when it is closed through again (double break), after `MEM_MAX_BARS`, or when consumed again. | `MEM_MAX_BARS = 288` (24 h), `MEM_CAP = 30` | Memory adoptions / retirements; breakouts and trades of MEMORY origin |
| **B — Test counting** | An approach-based tracker on the locked levels (runs in every mode, **descriptive only**). A test is armed only after a completed close at least `REARM_ATR × ATR(at lock)` clear of the level zone. It opens when price re-enters from outside and resolves as HOLD (close back out), BREAK (close beyond the trigger) or ABSORBED (unresolved after `TEST_TTL` bars). The counts **never gate signals**, so B's trades equal CONTROL's. | `REARM_ATR = 1.0`, `TEST_TTL = 20` | Test/hold counts frozen into each setup; expectancy by prior tests 0 / 1 / 2 / 3+ |
| **C — Freshness** | Descriptive age/test/departure data from the tracker, plus the simplest predefined rule: a level locked more than `FRESH_MAX_BARS` ago may not break out (blocked, counted). Nothing else changes. | `FRESH_MAX_BARS = 288` (same value as the existing target max age) | Breakouts blocked by freshness; expectancy by level age < 48 / 48–288 / > 288 bars |
| **D — Calendar levels** | Completed previous-day and previous-week high/low (`request.security(…, "D"/"W", [high[1], low[1]], lookahead_on)`). On idle bars, PDH/PWH above the close (PDL/PWL below it) are adopted if nearer than the locked level; each value is adopted at most once. They then follow the full architecture. Calendar levels are never traded on touch. | Feed's own D/W session boundaries | Adoptions; breakouts and trades by PDH / PDL / PWH / PWL origin |
| **E — Clustered zones** | When a pivot locks a level, intact major pivots (age ≤ 288 bars) within `CLUST_TOL_ATR × ATR` are chain-merged into a zone, capped at `CLUST_MAXW_ATR × ATR`. The zone is frozen at lock and has a top, bottom, member count and source bar; the midpoint = (top + bottom) / 2. For resistance the trigger is zone top + buffer and the entry zone runs from zone bottom − tolerance. Support mirrors this. Member count is recorded but **never used as confluence votes**. | `CLUST_TOL_ATR = 0.25`, `CLUST_MAXW_ATR = 0.80` | Levels changed by clustering at lock; trades clustered vs single |

## 4. Metrics shown (R ledger, primary)

- **Unchanged from v1.1 FIXED:** trades, wins/losses, win rate (descriptive), gross and net total R, expectancy, median, PF (net and gross), max DD R, average winner/loser, payoff, BUY/SELL expectancy, ambiguous outcomes, and the full event funnel (RTC, valid-plan RTC, no-plan RTC by reason).
- **New:**
  - experiment mode;
  - valid-plan RTC signals for experiment vs control;
  - **signals introduced / removed vs control**;
  - trades introduced by the experiment vs trades also signalled by control (n and expectancy);
  - trades by origin (pivot / memory / PDH / PDL / PWH / PWL), clustered vs single;
  - by prior test count; by level age.

## 5. Non-repaint review

| Item | Result |
|---|---|
| Engine | Same completed-bar logic; pivots used only from their confirmation bar (`confBar`); fresh-breakout rule unchanged (`close[1]` = previous completed close). |
| Adopted levels (A, D) | Locked on the adoption bar and actionable from the next bar only (`lockBar < bar_index` plus previous close on the near side). No immediate breakout. |
| Calendar levels | `[high[1], low[1]]` with `lookahead_on` = last **completed** day/week only (TradingView-documented non-repainting pattern). No developing high/low is used. |
| Test tracker | Completed-bar closes only; `close[1]` is the previous completed close. |
| Clustering | Only pivots already confirmed and not broken at the lock bar. |
| LTF | Unchanged: 1M arrays used only for engine ordering (if enabled) and the ledger's same-bar stop/target order. |
| Orders | Created at the completed signal close; filled at the next open. |

## 6. Known limitations / things to verify in TradingView

1. Compile, and record any warnings. Pine may warn that functions using `close[1]` are called inside a conditional block; the strategy executes only on bar close, so the call happens on every calculation.
2. CONTROL parity: the "changed" count is 0 and the trade count ≈ 104 on the same history as the control run.
3. **A:** levels broken while the engine is busy (not consumed by a setup) are not added to memory; only consumed breakout levels flip.
4. **D:** each calendar value is adopted at most once. It is adopted only when nearer to price than the current level, and PDH/PDL only on their natural side (no PDH-as-support; that would combine A and D).
5. **E:** replacement comparisons for later pivots use the zone top/bottom as the locked level.
6. **B and C:** thresholds are predefined and untested; B does not change trades.
7. Execution load is roughly double v1.1 (two engines). If TradingView reports a loop/time limit, report it; the pivot memory cap (200) is the first thing to check.
