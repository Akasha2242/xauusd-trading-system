# 26 — v2.2 Research Audit (v2.1 CLEAN → v2.2 RESEARCHED)

**Base audited:** `XAUUSD_5M_Structure_Zones_v2_1_CLEAN.pine.txt` (unchanged).
**Candidate built:** `XAUUSD_5M_Structure_Zones_v2_2_RESEARCHED.pine.txt` (1869 lines, CRLF).
**Status:** STATIC REVIEW PASSED — REQUIRES TRADINGVIEW COMPILATION.
**Evidence status:** A+E is the best architecture tested so far, but it is **negative after the assumed 0.50 spread** in the only sample (Aug 31–Sep 29 2026):

| Metric | A+E |
|---|---|
| Trades | 106 |
| Net expectancy | −0.028 R |
| Net PF | 0.92 |
| Halves | +0.006 / −0.065 |
| Without best 5 | −0.178 |

Nothing in this document claims profitability. v2.2 changes **no signal** (§4).

---

## 1. Phase 1 — Audit of v2.1 CLEAN

Severity: **H** high · **M** medium · **L** low. "Trades?" means that fixing it would change signals.

### 1.1 Engine / state machine (inherited from v1.1 FIXED + A + E; not changed in v2.2)

| # | Finding | Sev | Trades? | Evidence in code |
|---|---|---|---|---|
| E-1 | **A setup that confirms without a valid trade plan can block the engine indefinitely.** One active setup at a time plus F-03 (no expiry after RTC) means such a setup is never traded (F-06), yet it keeps the slot. Without a TP1 there is no final-target exit. Without a stop, only a close back through the level ends it. If price runs away, no new setup can form for hours. E's deeper zones make "NO VALID STRUCTURAL STOP" more likely (F-04 needs a minor swing below the whole, wider zone within 48 bars). | **H** | yes | Stage D exits only on `touchTpF` or invalidation; `tpFinal = na` when TP1 is na |
| E-2 | **E geometry inconsistency.** The entry zone of a clustered level reaches the cluster far edge − tolerance. However, the reclaim failure (`close` beyond `setLevel` by more than `setReclaim`, default $1.00) and the rejection test are measured from `setLevel`, the cluster's *breakout* edge. For clusters wider than about $1, a completed close in the lower part of a BUY zone **invalidates** the setup ("RETEST FAILED"), although the drawn zone says it is valid there. In TOUCH ENTRY that bar is invalidated, not confirmed. The tested A+E results include this behaviour. | M | yes | engine `why` / `rejClose` use `setLevel` |
| E-3 | No post-entry timeout (F-03 by design). A confirmed setup can stay "active" for many hours while the engine watches only the **final** target (TP2 if it exists). TP1 hits after confirmation are not tracked. | M | display: no · engine: yes | Stage D |
| E-4 | **TOUCH ENTRY (v2.1 default) is untested** against the A+E results, which used 5M close rejection. | **H** | yes (mode) | `iRetestMode` default |
| E-5 | Inherited:<br>• BUY is evaluated first when both triggers cross on one bar.<br>• A crossed level map is not prevented.<br>• 1M coverage is limited.<br>• Early state depends on the first loaded bar. | L | yes | research/17 |
| E-6 | **A:**<br>• A memory level can be adopted inside the span of a previously locked cluster.<br>• Levels broken while a setup is active are not remembered (only consumed breakout levels flip). | L | yes | `f_pickMem`, `f_flip` |
| E-7 | Invalidation is **close**-based, while the UI calls the stop reference "SL". Price can trade through the SL intrabar without the engine ending the setup; the setup only ends on a completed close beyond it. The user sees "BUY" with price below the SL. | M (UX) | no | F-05 by design |
| E-8 | `na` handling:<br>• No live `x != na` / `x == na` pattern (the first-wave D bug class) was found.<br>• `prevClose` is `na` on the first bar and compares false, which is harmless.<br>• UI percentages and R:R are guarded (`ref <= 0`, `risk <= 0`). | — | — | grep review |

### 1.2 UI / alerts (v2.1)

| # | Finding | Sev | Fixed in v2.2 |
|---|---|---|---|
| U-1 | "BREAKOUT CONFIRMED" (before move-away) was shown as **"WAITING FOR ENTRY"**, and the box said **"BUY ZONE"**. That invites an entry the engine will **not** count, because touches before move-away are ignored. | **H** | ✔ "BREAKOUT — WAIT FOR MOVE-AWAY", box "BUY ZONE — NOT ACTIVE YET" |
| U-2 | After a valid confirmation the status stayed **"BUY"/"SELL"** indefinitely. This held even after TP1 was touched, after price had run most of the way to TP1, or hours later: a stale-signal / chase risk. | **H** | ✔ signal age, "TP1 REACHED — DO NOT CHASE", "PRICE MOVED x% TO TP1 — DO NOT CHASE", "OLD SIGNAL", "PRICE AT / BEYOND SL"; strong colour only while live |
| U-3 | In TOUCH ENTRY the zone hit and the confirmation happen on the **same bar**. v2.1 then sent "ZONE HIT — WAIT FOR 5M REJECTION" **and** "BUY" together, which is contradictory. The same happens in rejection mode when the hit bar itself rejects. | M | ✔ hit alerts fire only if the bar did not also confirm |
| U-4 | Idle compact triggers were shown even when price had already passed them. Under F-02 no signal can fire until a close returns, so the user may wait for a signal that cannot come. | M | ✔ "(price above — needs fresh cross)" |
| U-5 | The header row read "BUY"/"SELL" (muted) before confirmation, and could be misread as a signal. | M | ✔ "BUY SETUP" / "SELL SETUP"; "BUY — NO TRADE" when the plan is invalid |
| U-6 | R:R was shown only at the signal price. There was no view of the R:R available *now*, and no descriptive flag for poor geometry. | M | ✔ "R:R 1 : x (est.) · now 1 : y", "LOW R:R" tag (**no filter**) |
| U-7 | After a reset (`rebuildPending`) the status read plain WAIT while trigger lines were drawn, but no signal is possible until a new major pivot. | L | ✔ "WAIT — NEW SWING NEEDED" |
| U-8 | Final-target completion and same-bar unknown outcomes were not shown as end states (the status silently returned to WAIT). | L | ✔ "FINAL TARGET REACHED" / "OUTCOME UNKNOWN (SAME BAR)" for 6 bars |
| U-9 | There was no marker at the confirmation candle, so it was hard to see *when* the signal happened. | L | ✔ one label on the active signal's confirmation candle |
| U-10 | The simple alert did not include R:R. | L | ✔ "R:R (TP1): 1 : x" (+ LOW R:R) |

### 1.3 Non-repaint and performance (v2.1 → v2.2)

| Item | Result |
|---|---|
| `ta.pivothigh/low` | Unchanged. Pivots are used from `confBar` only; E admits `confBar <= bar_index`. **Occurred ≠ known** is preserved. The new swing labels are drawn at the pivot candle (plotting in the past, per the Pine manual). This is visual only, OFF by default, and labelled. |
| `request.security` | 1H/15M unchanged (`[1]` + `lookahead_on`). **New:** `"D"` `[high[1], low[1]]` + `lookahead_on` for PDH/PDL. That is the documented non-repainting pattern, used for the optional overlay only. |
| `request.security_lower_tf` | Unchanged; 1M only orders events inside an existing setup. |
| Offsets | `close[1]` (engine) and `prevClose` (tracker) are unchanged. **New:** `setDir[1]` is the previous completed bar's value, for the end status only. |
| `barstate.isconfirmed` | Engine unchanged. The new TP1-after-signal and end-status trackers update on confirmed bars only. |
| Realtime-only displays | "R:R now", "% to TP1" and the DO-NOT-CHASE status use the **current** price, so they can change inside the bar (display only). Market status and countdown use `timenow`, which the manual lists as an inherent repaint source. They are labelled and OFF by default. |
| Engine diff | The helpers + engine + trade-plan region is **byte-identical** to v2.1 (diff = 0). |
| Objects | Worst case with all overlays ≈ 20 lines, 30 labels and 4 boxes, within 100/100/20. The compact table is ≤ 13 rows and the detailed one ≤ 62, of 72. |
| Loops | The new loops are ≤ 12 swing labels (last bar only) and ≤ 4 round-number lines. Per-bar cost is unchanged apart from one daily request and one SMA. |

---

## 2. Phase 2 — External research

**Access.** tradingview.com and oanda.com pages are blocked from this environment (egress policy). Sources were read via web-search snippets (**SNIPPET**) or the GitHub mirror of the Pine v6 manual (**FULL**). Earlier sources are in `03_external_research.md` (B1–B19, C1–C10).

**Evidence classes:** **EV** = peer-reviewed / empirical, **CP** = common practice, **OP** = opinion / anecdote, **MK** = marketing.

### New sources this pass

| # | Source | Level | Class | Relevance |
|---|---|---|---|---|
| N1 | Pine v6 manual (mirror): **Sessions**, **Time** | FULL | Docs | `time(tf, session, tz)` returns `na` outside a session. IANA time zones handle DST. `syminfo.session` is only the session *type* (regular/extended); the symbol's trading-hours spec is **not exposed**. `timenow` is "the current time when the script executes". |
| N2 | Pine v6 manual (mirror): **Repainting**, **Alerts** | FULL | Docs | Scripts using `timenow` repaint. Plotting pivots in the past can mislead. `alertcondition` title/message are `const string`, while `alert()` takes a series string. `[1]` + `lookahead_on` is the non-repainting HTF pattern. |
| N3 | Kaminski & Lo, *When do stop-loss rules stop losses?* (J. Financial Markets 18, 2014) | SNIPPET | EV | Under a random walk, stop-loss rules reduce expected return; they add value only with momentum; no value at short sampling frequencies in their data. Stops are **risk control**, not an edge. |
| N4 | Park & Irwin, *What do we know about the profitability of technical analysis?* (J. Econ. Surveys 21, 2007) | SNIPPET | EV (survey) | 56 of 95 modern studies were positive, but with widespread data-snooping, ex-post rule selection and cost problems. Evidence weakened after the early 1990s. |
| N5 | Osler (J. Finance 2003), re-checked | SNIPPET | EV | Take-profit orders cluster **at** round numbers and stop-losses **just beyond** them (FX, one bank). Reversal frequency at round numbers is ≈ 59 % vs ≈ 55 % at arbitrary numbers: modest. |
| N6 | OANDA hours of operation (US / BVI pages, via search) | SNIPPET | Broker doc | Sunday 17:00 to Friday 17:00 New York. One page lists a short daily break of 16:59–17:05 ET; other brokers list ≈ 17:00–18:00 ET for gold. **Not verified for OANDA XAU/USD specifically.** |
| N7 | Broker education pages on the XAUUSD rollover (TMGM, StarTrader, M4Markets) | SNIPPET | CP / MK | Spreads widen sharply around 17:00 NY rollover and at news. Only qualitative figures ("30 cents → 1–2 USD"). |
| N8 | Breakout "close vs wick", volume and VWAP filter claims (FTO, LuxAlgo blog, Tradewink, For Traders) | SNIPPET | CP / MK | "Close confirmation reduces fakeouts" is universal practice. Specific claims ("2–3× volume is the most effective filter", "VWAP side matters") have **no cited data**. |
| N9 | Role reversal: LuxAlgo concept library, education blogs | SNIPPET | CP / MK | A universal practitioner concept. **No empirical study of role reversal was found.** The closest evidence is the S/R memory studies (B4, B5) and the order-clustering mechanism (B2/B3). |
| N10 | TradingView script-library / blog pages on dashboards (signal age, trade-plan drawings) | SNIPPET | CP / MK | Common practice: show the full plan (entry/SL/TP), signal age and a compact dashboard. No usability evidence. |

### Findings by topic (A–M)

| Topic | Evidence | Common practice | Opinion / marketing | Consequence for this indicator |
|---|---|---|---|---|
| **A. S/R breakout–retest** | S/R levels carry modest information (B1, B4, B5). Breaks through order clusters accelerate (B2, B3). Old rule-profit claims collapse under data-snooping control (B7, N4). | Close-based breakout, then pullback/retest | "Retest entries are high-probability" | Keep the architecture. No evidence that any variant is profitable here; test only with protocol 23. |
| **B. Zone clustering** | None specific. Clustering is a heuristic; B4/B5 support "levels with history". | Common (multi-touch zones) | Vendor "strength scores" | Keep E as tested. Fix E-2 only after a test. |
| **C. Role reversal** | **No direct study found** (N9); indirect support from B2–B5 | Universal | Strong claims without data | Keep A as tested; no extensions. |
| **D. False breakouts** | No reliable published rate (C5 marketing) | Close confirmation, retest | Volume/VWAP filters (N8) without data | Keep close confirmation. Reject volume/VWAP filters (no evidence; tick volume, C1). |
| **E. Entry timing** | None found comparing touch vs close rejection for gold | Both are used | — | Touch entry stays default only because the user chose it. It **must** be tested (§5 T-1). |
| **F. Structural stops** | Stops are risk control, not an edge (N3). Stops cluster just beyond round numbers and obvious levels (B2). | Beyond the zone / swing | "Tight stops = high R:R" | Keep F-04. Show stop distance clearly; warn that close-based invalidation ≠ hard stop. |
| **G. Targets** | Take-profits cluster at round numbers (B2, N5) | Nearest structure, fixed R multiples | Fixed 2R/3R targets | Keep structure-led targets. Round numbers as an **optional visual** only. |
| **H. Stale signals / no-chase** | Intraday S/R bounce probability decays with age (B5, preprint) | Show signal age; "don't chase" | Hard rules like "enter within N bars" | Add a **display-only** age and chase status. Any entry expiry is **TEST FIRST**. |
| **I. Sessions / context** | Intraday time-of-day structure exists (B13 equities; B16 thesis on gold). Volatility clusters (B19). | Session shading, HTF strip | "Only trade London/NY" | Optional session shading and context row, OFF, context only. Session filter: TEST FIRST. |
| **J. Dashboard UX** | No usability research found | Compact plan + age (N10) | "More panels = pro" | One compact plan table; extras optional. |
| **K. Alerts** | Pine docs (N2): `alertcondition` messages are constant; `alert()` is dynamic; once per bar close | Short, actionable text | — | Simple BUY/SELL text + R:R; remove the contradictory hit alert (U-3). |
| **L. Non-repaint** | Pine docs (N1, N2, A1–A3) | `[1]` + `lookahead_on`; confirmed-bar logic | — | All rules kept. `timenow` displays labelled realtime-only. |
| **M. XAUUSD 5M practice** | Gold round-number clustering (B14, old). Rollover spread widening is documented by brokers only (N7). | Avoid the rollover window; check news | Fixed "best hours" | Market-status row (schedule estimate, OFF). Spread/cost remains the main obstacle: the A+E gross edge (+0.015 R) is below cost (≈ 0.044 R). |

### Market status: can Pine represent it reliably?

**No, not authoritatively.**
1. Pine does not expose the symbol's trading-hours specification (`syminfo.session` is only regular/extended, N1).
2. `timenow` updates only when the script executes, which needs ticks or a chart load (N1/N2). During a daily break or weekend no ticks arrive, so the display can freeze.
3. OANDA's published break length could not be verified for XAU/USD (N6).

v2.2 therefore offers an **optional** row: "OPEN / DAILY BREAK / WEEKEND — CLOSED (schedule est.)". It is computed from New York time with user-editable break start and length, and adds "no new bar for N min" when the last bar is stale. It is OFF by default and never presented as broker data.

---

## 3. Phase 5 — Performance context (from repo research; nothing new was run)

- **CONTROL** (v1.1 FIXED): net −0.054 R/trade, gross −0.010 R. **A+E:** net −0.028 R, gross +0.015 R, breakeven spread ≈ 0.17 against an assumed 0.50.
- **Sample:** one month, ≈ 100 trades. Improvements between runs were within noise (research/22).
- **Consequences:**
  - No parameter was tuned to Aug 31–Sep 29.
  - No filter was added.
  - The cost gap (gross edge ≈ ⅓ of cost) is the dominant problem. Cosmetic or UI work cannot close it.

---

## 4. What v2.2 changes (all display / alert; signals unchanged)

1. **Status wording** (U-1, U-5, U-7, U-8), including the "NO TRADE — ‹reason›" status.
2. **Signal age and do-not-chase** (U-2):
   - "CONFIRMED n BARS AGO (m MIN)";
   - "TP1 REACHED — DO NOT CHASE" (TP1 touched after confirmation, completed bars);
   - "PRICE MOVED x% TO TP1 — DO NOT CHASE" (x ≥ 50 %, input);
   - "PRICE AT / BEYOND SL";
   - "OLD SIGNAL — n BARS" (> 12 bars, input).

   The strong BUY/SELL colour is used only while the signal is live.
3. **R:R:**
   - "1 : x (est.)" before confirmation, from the zone midpoint;
   - after confirmation, from the confirming close;
   - "· now 1 : y" from the current price;
   - "LOW R:R" tag below 1.0 (descriptive; **no filter**).
4. **Idle trigger hint** (U-4).
5. **Confirmation-candle marker** (U-9).
6. **Alerts** (U-3, U-10).
7. **Optional overlays, default OFF:**
   - R:R box;
   - session shading (IANA time zones);
   - PDH/PDL;
   - HH/HL/LH/LL labels;
   - round numbers;
   - market status (schedule estimate);
   - candle countdown (updates on ticks);
   - context row (1H/15M structure + volatility, context only).

Nothing was added to the engine. Rejected ideas are listed in `27_v2_2_feature_matrix.md`.

---

## 5. Trade-changing ideas — how each must be tested before any default change

Use `XAUUSD_5M_Research_Strategy_v2_PHASE2.pine` (mode **A+E**) and the protocol and decision rules of `23_phase2_testing_protocol.md`:
- the same history split: DEV / VAL / untouched OOS;
- net R ledger at spread 0.50 plus the cost stress rows;
- halves and best-5;
- a paired comparison against **A+E as tested** (not against CONTROL);
- the multiple-testing threshold raised with each extra variant.

| Test | Change | How | Accept only if |
|---|---|---|---|
| **T-1 (first)** | **Touch vs close-rejection entry** | PHASE2 already exposes "Retest confirmation mode". Run A+E with **TOUCH ONLY**; compare with the tested A+E (rejection). | Protocol 23 §6 rules on DEV+VAL, then OOS. Otherwise the live default should revert to 5M close rejection. |
| T-2 | Release setups that confirm **without** a valid trade plan (E-1) | New strategy-only variant: reset the setup on the RTC bar when `tradePlanValid` is false. Count how often the slot was blocked, and for how long. | Improvement in DEV and VAL, and no side worse by more than 1 SE |
| T-3 | E-2 geometry: measure the reclaim / rejection from the cluster **far** edge | Strategy variant for E / A+E only | Same rules; report the count of invalidations that changed |
| T-4 | Entry expiry after confirmation (e.g., no entry if not filled within N bars) | Irrelevant to the strategy (it enters at the next open). Test only for a limit-order entry model. | — |
| T-5 | Minimum R:R filter (e.g., TP1 R:R ≥ 1.0 at the confirming close) | A **pre-registered** single threshold, no sweep | Paired z ≥ 2.4, and no loss of more than 30 % of trades on one side |
| T-6 | Post-confirmation time stop | Pre-registered single value | Same |
| T-7 | Session filter (e.g., exclude the rollover window 16:30–18:30 NY) | Pre-registered window from the broker's published break | Same, plus a cost-stress improvement |

Each test counts toward the multiple-testing budget. None may be enabled by default from the one-month sample.
