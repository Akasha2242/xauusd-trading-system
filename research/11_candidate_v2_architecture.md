# 11 — Candidate v2 Architecture (for experimentation — NOT permission to build)

This document states what currently deserves to move into **experimentation**. It is not a specification for v2 and does not authorise creating any v2 file. The guiding rule: *prefer the simplest architecture that preserves useful information; every addition must beat the baseline out of sample.*

## Headline judgement

**v1.1's core is already the most defensible design among everything reviewed.** Its bar-confirmed evaluation, frozen setup geometry, move-away requirement, ZONE HIT ≠ RETEST CONFIRMED separation, conservative ambiguity handling and non-repainting HTF requests are better than every reference script. The largest gains available are **not** new indicators; they are (1) correctness fixes, (2) a memory of levels (zones with test/break history) instead of a single disposable level, and (3) better target/invalidation geometry. Most popular additions (order blocks, FVGs, EMA stacks, volume filters, Fibonacci) are redundant or unsupported.

## 1. CORE COMPONENTS (carry forward; fixes are mandatory)

| # | Component | Source | Why |
|---|---|---|---|
| C1 | Completed-5M-bar engine (`barstate.isconfirmed`) | v1.1 | Non-repainting by construction; TradingView-documented guard |
| C2 | Confirmed 5M swing pivots with `srcBar`/`knownBar` | v1.1 | Deterministic structure, no leak |
| C3 | Close-confirmed breakout beyond level/zone + ATR buffer frozen at lock | v1.1 (buffer in ATR) | Clear, testable definition; mechanism support (Osler 2003/2005) |
| C4 | **Fresh-cross + level-intact requirement** | fix B-02 | Prevents stale-level "breakouts" (chasing) |
| C5 | Setup geometry frozen at confirmation | v1.1 | No drift / no hindsight |
| C6 | Move-away (distance) before any retest | v1.1 | The correct definition of a retest |
| C7 | **Room rule:** first valid target must lie beyond the away level, else WAIT (NO ROOM) | fix B-01 | Removes impossible setups |
| C8 | ZONE HIT separate from RETEST CONFIRMED; completed-close rejection | v1.1 | Touch is not an entry |
| C9 | False-breakout / zone-failure invalidation (close-based) | v1.1 (unify reclaim & zone edge) | Thesis falsification |
| C10 | **Retest window separate from post-RTC horizon**; outcomes never silently dropped | fix B-03 | Honest outcomes |
| C11 | **Risk reference with sanity bounds**, never inside the entry zone; engine exit model = risk-panel model; spread in both R:R and lots | fixes B-04, B-05 | Consistent risk |
| C12 | Structure-led targets with validity rules (known before signal, beyond away level, not traded through, not stale); projections labelled | v1.1 + fixes | Realistic targets |
| C13 | NOT CHASED resets | v1.1 | Core discipline |
| C14 | Explicit intrabar ambiguity handling; optional 1M ordering; ambiguous outcomes shown as UNKNOWN and scored pessimistically in research | v1.1 + scoring fix | Honesty |
| C15 | HTF context via `[1]` + `lookahead_on` (display by default) | v1.1 | Non-repainting |
| C16 | WAIT / RANGE / ARMED (with hysteresis) / NO ROOM / EXPIRED as first-class states with reasons | v1.1 + hysteresis | Clear no-trade states |
| C17 | Manual risk panel (rounded down, "RISK BLOCKED"), analysis-only labelling, no strategy/order calls in the indicator | v1.1 | Safety |
| C18 | Clean dashboard: MAP · SETUP · REFERENCE · SYSTEM; descriptive family checklist (✓/—, "n/6 — not a probability") | v1.1 + M1 | Transparency |

## 2. OPTIONAL EXPERIMENTAL COMPONENTS (must earn their place)

Ordered by expected information value per unit of complexity.

| Priority | Component | Family | Experiment | Expected cost |
|---|---|---|---|---|
| 1 | **Zone memory** — retain broken/failed levels; episode-based test/hold/break record; computed role; lifecycle (ACTIVE/FLIPPED/RETIRED) | STRUCTURE | E-ROLE, E-TEST, E-FRESH, E-REARM | Medium |
| 2 | **Calendar LOCATION sources** — PDH/PDL, PWH/PWL (and completed session H/L) as zone sources and targets | LOCATION | E-CLUST-PD, E-CLUST-SESS, E-LOC, E-TGT-3 | Low |
| 3 | **Full clustering** of multiple sources into bounded, frozen-width zones | STRUCTURE+LOCATION | E-ZONE, E-CLUST-* | High |
| 4 | Rejection-quality variant (one of: close beyond trigger / retest-candle break / CLV) | REACTION | E-REJ-A…D | Low |
| 5 | Sweep-and-reclaim context at the hit bar vs max-penetration failure | LIQUIDITY | E-SWEEP vs E-PEN | Low–Medium |
| 6 | HTF alignment as optional or regime-dependent filter | HTF CONTEXT | E-HTF-B/C/D/15 | Low |
| 7 | Regime / session context (ATR percentile, efficiency ratio, session) — stratify first | VOLATILITY | E-REG-*, E-SESS, E-COMP | Low |
| 8 | Breakout-bar displacement / extension cap / two-stage confirmation | REACTION (breakout) | E-DISP, E-EXT, E-2STAGE | Low |
| 9 | Round-number tag (confirm-only) | LOCATION | E-ROUND | Low |
| 10 | Unswept-pool targets | LIQUIDITY | E-TGT-4 | Low |

### HTF role — hypotheses to test (not decided)

| Option | Definition | Hypothesis | Risk |
|---|---|---|---|
| A. Display only | Current v1.1 | HTF adds no incremental information beyond 5M structure | Missing a real effect |
| B. Optional filter | Skip setups against 1H structure | Counter-HTF breakouts fail more | Halves sample; nested with 5M |
| C. Mandatory filter | Require 1H and 15M alignment | Strongest alignment = best | Very few trades; overfit risk |
| D. Regime-dependent | Apply B only when ER/VR indicates trending | Alignment matters only in persistent trends | Two parameters, more DoF |

Default until tested: **A**. Evidence found for B–D: none specific to gold 5M.

## 3. REJECTED COMPONENTS (for now) — see `12_rejected_ideas.md`

Order blocks and breaker blocks as separate evidence (redundant with swing structure and role reversal) · Fair value gaps · Pivot-candle forced-ATR "supply/demand" boxes · Fibonacci retracements · Classic/Camarilla pivots (derived from PD levels) · EMA20/EMA200/MACD/MA-slope as additional votes (redundant with structural trend) · Anchored VWAP · Tick-volume profile/HVN · Weighted 0–10 strength scores, "quality %", or any probability/confidence display · Wick breakouts as triggers · Time-only departure · Hard-coded level-degradation state machine.

## 4. UNKNOWN / REQUIRES DATA

| Question | Why unknown | Resolved by |
|---|---|---|
| Does the zone engine beat single locked levels? | No gold 5M evidence; high complexity | E-ZONE vs B1 |
| Do more prior tests strengthen or weaken a level on gold 5M? | Literature contradicts folklore; different markets/time scales | E-TEST (+ E-REARM) |
| Do PDH/PDL/PWH/PWL add information? | Practitioner consensus, no study found | E-CLUST-PD, E-LOC |
| Is HTF alignment useful, and in which form (A–D)? | No study found | E-HTF-* |
| Which rejection definition is best? | No study found | E-REJ-* |
| Is deep penetration a failure or a sweep-and-reclaim opportunity? | Competing hypotheses | E-PEN vs E-SWEEP |
| Is tick volume informative for OANDA XAUUSD? | Only FX, broker-affiliated evidence | E-VOL (last) |
| Realistic spread/slippage by session for the user's broker | Broker-specific | Measured by the user |
| Is there enough 5M history for three disjoint segments with ≥ 100 trades each? | Depends on plan / Deep Backtesting | Data check before E-series |

## 5. Proposed layering (conceptual, for experiments)

```
┌───────────────────────────────────────────────────────────────┐
│ L0  Data & safety: confirmed bars, frozen ATR, symbol/TF gate │
├───────────────────────────────────────────────────────────────┤
│ L1  Structure: pivots (srcBar/knownBar)                       │
│     [opt] zone memory + calendar sources + clustering         │
├───────────────────────────────────────────────────────────────┤
│ L2  Setup state machine: breakout (fresh, intact) → departed  │
│     → ready → hit → rejection → RTC → managing / outcomes     │
├───────────────────────────────────────────────────────────────┤
│ L3  Geometry: entry zone, room check, targets, thesis         │
│     invalidation, risk reference (sanity-bounded)             │
├───────────────────────────────────────────────────────────────┤
│ L4  Context (descriptive first): HTF, regime, session,        │
│     location, liquidity, reaction → family checklist n/6      │
├───────────────────────────────────────────────────────────────┤
│ L5  Presentation: map, setup, reference, risk panel, alerts   │
│     (once per bar close), audit markers                       │
└───────────────────────────────────────────────────────────────┘
```

Context (L4) starts **descriptive**: it is displayed and logged but does not gate signals until a specific family passes the decision rules in `10_experiment_plan.md` §7.5.

## 6. Simplest acceptable outcome

If none of the optional components survives validation, the recommended next generation is **"v1.1 + fixes + level memory for targets"** (C1–C18 with zone memory used only for targets and logging). That would be a legitimate, evidence-driven result — not a failure of the research.
