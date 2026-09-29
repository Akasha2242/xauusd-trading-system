# 27 — v2.2 Feature Matrix

Classes:
- **KEEP**: existing, justified.
- **ADD VISUAL ONLY**: added to v2.2; it never changes a signal.
- **TEST FIRST**: would change trades; not implemented; test per `26` §5.
- **REJECT**: no evidence, or it adds clutter or risk.
- **REDUNDANT**: already covered.

Evidence codes refer to `03_external_research.md` (B*, C*) and `26_v2_2_research_audit.md` (N*).

Every "Changes trades" entry in the ADD VISUAL ONLY rows is **no**. That is verified by the engine region of v2.2 being byte-identical to v2.1.

## Core (existing)

| Idea | Class | Purpose | Evidence | Benefit | Risk | Repaint risk | Complexity | Changes trades | Default |
|---|---|---|---|---|---|---|---|---|---|
| A+E engine, F-01…F-07, one active setup | **KEEP** | Structure-led breakout → move-away → retest | Best tested architecture; still net-negative (research/22, user runs) | Coherent, non-repainting engine | Not profitable after costs | none (audited) | — | — | ON |
| Fresh-breakout rule, move-away, no-chase resets | **KEEP** | Avoid chasing | Design logic; B2/B3 mechanism | Fewer late entries | — | none | — | — | ON |
| TOUCH ENTRY default | **KEEP (user choice) / TEST FIRST** | Zone behaves like an entry zone | **None** for gold; not the backtested model | Earlier confirmation | Untested; possibly worse | none (completed bars) | — | yes (mode) | ON (disclosed) |
| 5M close rejection | **KEEP** | Conservative, tested entry model | The A+E results used it | Tested | Later entry | none | — | yes (mode) | alternative |
| Compact / Detailed UI | **KEEP** | Simple live view | UX practice (N10) | Clarity | — | none | — | no | COMPACT |

## Visual / UX

| Idea | Class | Purpose | Evidence | Benefit | Risk | Repaint risk | Complexity | Changes trades | Default |
|---|---|---|---|---|---|---|---|---|---|
| Signal age ("CONFIRMED n BARS AGO") | **ADD VISUAL ONLY** | Show how old the signal is | B5 (bounce decays with age, preprint); CP | Prevents late entries | none | none (bar count) | low | no | **ON** |
| DO NOT CHASE statuses (TP1 reached / moved ≥ 50 % to TP1 / old / beyond SL) | **ADD VISUAL ONLY** | Stop stale "BUY/SELL" | Audit U-2; CP | Prevents chasing | Thresholds are heuristics (inputs) | current-price parts change inside the bar (display) | low | no | **ON** |
| Pre-entry wording fix (move-away first; "NOT ACTIVE YET") | **ADD VISUAL ONLY** (bug fix) | Remove misleading "WAITING FOR ENTRY" | Audit U-1 | Avoids entries the engine ignores | none | none | low | no | **ON** |
| "NO TRADE — reason" header/status | **ADD VISUAL ONLY** | F-06 clarity | Audit U-5 | Clarity | none | none | low | no | **ON** |
| Stale-trigger hint ("needs fresh cross") | **ADD VISUAL ONLY** | Explain F-02 waiting | Audit U-4 | Less confusion | none | none | low | no | **ON** |
| R:R now + LOW R:R tag | **ADD VISUAL ONLY** | Honest current geometry | CP; N3 (a stop is risk control) | Better risk judgement | "LOW" threshold is a heuristic; **not a filter** | "now" value changes inside the bar | low | no | **ON** |
| Confirmation-candle marker | **ADD VISUAL ONLY** | See when the signal fired | CP | Clarity | one label | none (confirmed bar) | low | no | **ON** |
| TradingView-style R:R box | **ADD VISUAL ONLY** | Visual reward vs risk | CP (position tool) | Intuitive | Duplicates SL/TP lines | none | low | no | OFF |
| Session shading (Asia/London/NY, IANA time zones) | **ADD VISUAL ONLY** | Time-of-day context | B13, B16 (weak for gold); C7 | Context | Colour clutter; session definitions are conventions | none (bar time) | low | no | OFF |
| Previous-day high/low | **ADD VISUAL ONLY** | Common reference levels | C9 (CP only); D **never validly tested** (research/22) | Context | Might be mistaken for engine levels | none (`[1]` + `lookahead_on`) | low | no | OFF |
| HH/HL/LH/LL labels | **ADD VISUAL ONLY** | Show 5M structure | Same pivots as the engine | Readability | Plotted at the pivot, known 3 bars later (N2) | plotting-in-the-past (labelled) | low | no | OFF |
| Round-number levels | **ADD VISUAL ONLY** | Order-clustering locations | B2, N5 (FX), B14 (gold, old) | Context for targets/stops | Clutter at small steps | none | low | no | OFF |
| Market status (OPEN / DAILY BREAK / WEEKEND) | **ADD VISUAL ONLY (estimate)** | Avoid dead or rollover periods | N1 (hours not exposed), N6, N7 | Awareness | **Not broker-authoritative**; `timenow` freezes without ticks | `timenow` = realtime only | low | no | OFF |
| Candle countdown | **ADD VISUAL ONLY** | Timing of the 5M close | N1/N2 | Convenience | Updates only on ticks | `timenow` | low | no | OFF |
| Context row (1H/15M structure + volatility) | **ADD VISUAL ONLY** | Context strip | B19 (volatility clusters); HTF = context | Context | Might be read as a filter (labelled "context only") | none (`[1]` + `lookahead_on`) | low | no | OFF |
| Breakout marker | **REDUNDANT** | — | — | The entry box starts at the breakout bar | clutter | — | — | no | — |
| Volatility badge (separate) | **REDUNDANT** | — | — | Covered by the context row | — | — | — | no | — |
| Volume-spike markers | **REJECT** | — | OANDA volume is tick volume (C1, C2); no gold evidence | — | False confidence, clutter | none | low | no | — |

## Signal / strategy (none implemented)

| Idea | Class | Purpose | Evidence | Benefit | Risk | Repaint risk | Complexity | Changes trades | Default |
|---|---|---|---|---|---|---|---|---|---|
| Touch vs rejection comparison (T-1) | **TEST FIRST (priority 1)** | Validate the live default | none | Know whether touch is worse or better | — | none | none (the PHASE2 input exists) | yes | — |
| Release setups that confirm without a valid plan (T-2) | **TEST FIRST (priority 2)** | Unblock the engine (E-1) | Audit | More valid setups | Behaviour change | none | low | yes | — |
| E reclaim/rejection from the cluster far edge (T-3) | **TEST FIRST** | Fix the E geometry inconsistency (E-2) | Audit | Consistent zones | Changes A+E results | none | low | yes | — |
| Minimum R:R filter (T-5) | **TEST FIRST** | Skip poor geometry | none specific; N3 | Possibly better expectancy | Fewer trades, overfitting | none | low | yes | — |
| Post-confirmation time stop (T-6) | **TEST FIRST** | End stale setups | B5 (decay) | Frees the slot | Cuts winners | none | low | yes | — |
| Session / rollover exclusion (T-7) | **TEST FIRST** | Avoid spread spikes | N7 (broker CP) | Lower cost | Fewer trades | none | low | yes | — |
| Improved memory retirement / clustering widths / pivot lengths | **TEST FIRST (low priority)** | — | none | unknown | **Parameter mining** on one month | none | low | yes | — |
| Calendar levels (D) in the engine | **TEST FIRST** (first-wave D was invalid) | — | C9 (CP only) | unknown | — | none | medium | yes | — |
| RSI / MACD / Stochastic / Bollinger / EMA or VWAP filters | **REJECT** | — | C10 mixed; N8 marketing | — | Redundant, overfit | — | — | yes | — |
| FVG / order blocks / liquidity-sweep requirement | **REJECT** | — | C6 (no rigorous evidence) | — | Subjective definitions | often repaint-prone | high | yes | — |
| ML / confidence % / win probability | **REJECT** | — | Research rules | — | Fake precision | — | — | — | — |
