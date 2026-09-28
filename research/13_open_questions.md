# 13 — Open Questions

Questions that block or shape the next phase. Items marked **[USER]** need a decision or information from the repository owner; **[VERIFY]** need a source or a manual check; **[DATA]** need the experiment data.

## A. Decisions for the user

1. **[USER] Approval of the research.** No v2 or research strategy file will be created until approved.
2. **[USER] Scope of the first experiment wave.** Proposed: B0 port validation → B1 fixes → stratification (HTF, session, regime, location, test count, age) → single-feature tests of zone memory and PDH/PDL sources. Agree or reprioritise?
3. **[USER] Broker cost model.** Typical spread on the user's XAUUSD account by session (Asia / London / NY / rollover / major US data), commission, and typical slippage. Needed for realistic metrics.
4. **[USER] Data availability.** TradingView plan (determines chart bars and whether Deep Backtesting is available). If the history is too short for development/validation/OOS with ≥ 100 trades each, options are: longer-plan access, a second feed for robustness, or an external dataset analysed outside TradingView.
5. **[USER] Day boundary for PDH/PDL.** The feed's daily session (OANDA's daily candle boundary) vs New York 17:00 vs UTC midnight. The choice changes the levels.
6. **[USER] Which feed is authoritative?** OANDA:XAUUSD is assumed. Should results also be checked on the actual broker's feed?
7. **[USER] Acceptable trade frequency.** Filters reduce trade count; what minimum frequency keeps the tool useful?
8. **[USER] Prop-firm constraints to reflect in metrics** (e.g. daily loss limit, maximum drawdown) — for measurement only; no FTMO/broker interaction.

## B. Items to verify (sources not fully inspected in this session)

9. **[VERIFY] Full texts of the key S/R papers** (Osler 2000/2003/2005; Garzarelli et al. 2014; Chung & Bellotti 2021) were only seen at snippet level because the hosts were blocked. Before any design decision depends on them (especially the degradation question), read the full papers: definitions of "bounce", tolerances, time scales, datasets, effect sizes.
10. **[VERIFY] TradingView canonical documentation.** The manual was read through a GitHub mirror; confirm key statements on tradingview.com (lookahead semantics, intrabar limits by plan, Deep Backtesting availability, Bar Magnifier plans).
11. **[VERIFY] `ta.pivothigh/low` tie handling** with equal highs/lows (affects equal-high liquidity logic and flat tops).
12. **[VERIFY] Rollback semantics of UDT fields inside `var` arrays on realtime ticks.** v1.1 avoids the issue by mutating only on confirmed bars; confirm before relying on any other pattern.
13. **[VERIFY] Ref 02 calibration behaviour.** Our reading is that its calibration tracker logs only on live (last) bars because the top zone is computed only in the `barstate.islast` block. Confirm by running it (study only) before citing this as fact publicly.
14. **[VERIFY] Ref 02 library `Market_Logic_India/ml_calib/2`.** Only call-site behaviour was inferred (`wilsonLo`, `firstHit`, `phaseOf`). Its implementation is unavailable and was not audited.
15. **[VERIFY] Licensing of refs 04 and 07.** Until independently verified (e.g. TradingView publication page stating open source + licence), treat as concepts only.
16. **[VERIFY] Reddit / community evidence.** Reddit was not reachable; no threads were inspected. If desired, the user can supply specific threads for review; they would be used only to identify practical problems, not to establish profitability.

## C. Research questions that require data

17. **[DATA] How often does B-01 (TP1 inside the move-away band) occur on gold 5M?** Determines how much the room rule changes the baseline.
18. **[DATA] How often does B-02 (stale-level confirmation) occur?**
19. **[DATA] Distribution of actual departure (`maxDepartAtr`) after breakouts** — needed to choose sensible move-away and re-arm grids.
20. **[DATA] False-breakout rate of the baseline** by session and regime.
21. **[DATA] Test-count and age effects (H-mem vs H-deg vs H-age).**
22. **[DATA] Incremental value of PDH/PDL/PWH/PWL and round numbers** beyond 5M pivots.
23. **[DATA] HTF alignment effect and redundancy between 15M and 1H.**
24. **[DATA] Share of outcomes decided on ambiguous bars**, with and without 1M data.
25. **[DATA] Gap between close-based and touch-based invalidation losses** (B-05) — directly relevant to how the user should place protective stops manually.

## D. Engineering questions for later (not now)

26. How to present zone history (tests/holds/breaks, age) compactly on the chart without clutter.
27. Whether the zone engine fits comfortably within Pine execution limits with 40–60 zones and per-bar episode updates (expected yes; to be measured).
28. How to make "draw from source bar" an opt-in without confusing the live map.
29. How to label NO ROOM / EXPIRED / UNKNOWN clearly in alerts so the user never mistakes them for entries.
