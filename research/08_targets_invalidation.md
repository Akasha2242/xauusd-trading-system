# 08 — Target and Invalidation Architecture

## Part A — Targets

### A1. Principles

1. Targets are **structure-led**: a price where the market has previously shown opposing interest, known **before** the breakout was confirmed.
2. Targets are **not** fixed R multiples. Fixed-R targets (refs 03, 04) are appropriate for *measuring* whether an entry signal has an edge against a control, but they are not the user's objective and they can produce attractive statistics that say nothing about structure. Fixed-R will be used **only** as a secondary research measurement (see `10_experiment_plan.md`, metric set M-R).
3. A target that has already been **traded through** is not a target.
4. If no valid target exists with enough room, the correct output is **WAIT (NO ROOM)**, not an invented target.

### A2. Candidate targets (BUY; mirror for SELL)

| ID | Candidate | Source | In v1.1 |
|---|---|---|---|
| TG-1 | Nearest intact 5M major pivot high above the away level | v1.1 (without the away-level constraint) | PARTIAL |
| TG-2 | Nearest ACTIVE resistance **zone** (zone engine) above the away level | `06_zone_architecture.md` | NO |
| TG-3 | PDH / PWH above the away level | LOCATION | NO |
| TG-4 | Nearest **unswept** swing high (not wicked through since it formed) | LIQUIDITY (L3) | NO |
| TG-5 | Opposing zone boundary (for SELL: nearest support zone below) | zone engine | NO |
| TG-6 | Measured-range projection (`level + (level − opposite level)`) | v1.1 | YES (fallback) |

### A3. Deterministic validity rules

A candidate is **valid** at breakout confirmation if all hold:

- **Known before the signal:** `confBar < breakoutBar` (v1.1 already enforces this for pivots). PD/PW values are known from the start of the day/week.
- **Beyond the away level** (fix for B-01): `candidate > awayLvl` (BUY). Anything between the zone and the away level is inside the departure band and cannot be a target of a retest trade.
- **Not traded through:** no confirmed **close** beyond `candidate + breakTol` since the candidate became known (v1.1 rule). Variant TG-4 additionally requires **no wick** beyond it (liquidity not yet taken).
- **Not stale:** candidate age ≤ `maxTgtAge` (v1.1: 288 bars = 24 h by pivot bar). Zone-engine targets use the zone lifecycle (RETIRED zones are never targets).

### A4. Target tracking after the signal

- The target set is **frozen at breakout confirmation** (no re-selection after the fact; avoids hindsight).
- TP1 reached (touch) is reported as an **event** in every state (fix: v1.1 reports nothing after RTC).
- Final target = TP2 if present, else TP1 (v1.1 behaviour) — to be compared with "TP1 final" (E-TGT).
- A target that is closed through **before** RTC means the move happened without us → NOT CHASED (v1.1 behaviour, keep).

### A5. When projected targets are acceptable

- Only when **no structural candidate** passes A3 within `maxTgtAge`.
- Always labelled **PROJECTED — LOWER CONFIDENCE** (v1.1 already does this).
- Research must report projected-target setups as a **separate stratum**; if they underperform, projection should become WAIT (NO ROOM) instead.

### A6. Room / R:R reporting

- Report R:R to TP1 from the reference entry (rejection close) with the **same stop model the engine uses** (see B5), **including spread** in both R:R and lot size (fix for the inconsistency in v1.1).
- A **minimum room** rule (e.g. TP1 ≥ 1R from the rejection close) is a *filter hypothesis* (E-ROOM), not a target rule; it must be tested, not assumed.

## Part B — Invalidation

### B1. What would objectively invalidate the thesis?

**BUY breakout–retest thesis:** *"Resistance was broken with a completed close; price departed; it returned to the broken level from above; the level now holds as support; continuation toward the next resistance is expected."*

It is objectively falsified when **the broken level no longer holds as support**, i.e. when a completed close re-enters and exits **below** the retest zone (the break was undone). A deeper structural failure is loss of the swing low from which the breakout leg started (the higher low that made the breakout possible).

**SELL:** mirror (a completed close back above the broken support's retest zone; loss of the lower high that launched the breakdown).

### B2. Candidate invalidation definitions

| ID | Definition (BUY) | Known when | Pros | Cons |
|---|---|---|---|---|
| INV-A | v1.1: most recent intact minor swing low below the level, ≤ 48 bars old, minus optional ATR buffer | Breakout confirmation | Structural, existing | May lie inside the zone (B-04); "most recent" ≠ leg origin |
| INV-B | **Breakout-leg origin:** lowest confirmed low between the last opposite pivot and the breakout bar (the swing that launched the breakout) | Breakout confirmation | Directly tied to the thesis | Can be far away → poor R:R |
| INV-C | **Retest swing:** the lowest low of the ZONE HIT → RTC bars, minus buffer | Retest confirmation | Tightest structure-based stop; reflects the actual retest | Only known at RTC; tight stops are wick-sensitive on gold |
| INV-D | **Zone failure:** completed close below the entry-zone bottom (± small buffer) | Breakout confirmation | Exactly the thesis falsification (B1) | Close-based → exit price uncertain |
| INV-E | ATR stop: entry − k·ATR | Any time | Simple | Not structural; used only as a **buffer** or as a comparison control |

### B3. Recommendation for experimentation

Separate two things that v1.1 conflates:

1. **Thesis invalidation (engine state):** INV-D (zone failure, close-based) plus INV-B as the deep structural failure. These decide INVALIDATED.
2. **Risk reference (for sizing and R measurement):** the price at which a trader's protective stop would sit. Candidates INV-A, INV-B, INV-C, each **plus** an ATR buffer (ATR as a buffer only, per research rules), with sanity bounds:
   - reject (WAIT, "stop too tight") if `stopDist < minStop·ATR` (e.g. 0.3·ATR);
   - reject (WAIT, "stop too wide") if `stopDist > maxStop·ATR` (e.g. 3·ATR);
   - never place the risk reference **inside** the entry zone (fix for B-04).

Experiments E-INV-A/B/C compare the three risk references on identical entries; E-INV-D compares close-based vs touch-based thesis invalidation.

### B4. ATR's role

ATR remains a **unit and buffer**: buffer beyond the structural price, sanity bounds, normalisation. It does not replace the structural price. Experiment E-INV-E (pure ATR stop) is included only as a **control** so that any structural choice can be shown to beat it.

### B5. Consistency between engine and risk panel (fix for B-05)

Whatever exit rule the engine uses must be the one the risk panel sizes:

- If thesis invalidation is **close-based**, the modelled loss must be measured as the **close** at which invalidation fired (research strategy: exit at next bar open after the invalidating close, plus spread and slippage), not the structural price.
- If a **touch-based** protective stop is used in research, the engine must also treat a wick through that stop as the exit.
- The research strategy will run **both** models and report them separately (E-INV-D), because the gap between them is itself decision-relevant information for the user.

### B6. Same-bar target vs invalidation

- Keep v1.1's open-price / 1M ordering.
- When ordering is unknown: display UNKNOWN; for statistics score as a **loss** (pessimistic) and report the count separately.
