# 12 — Rejected Ideas (with reasons)

"Rejected" means *not carried into the first experimentation waves*. Anything here can be reopened if new, credible evidence appears — the reason for rejection is recorded so that reopening is a deliberate decision.

| # | Idea | Seen in | Reason for rejection | Reopen if |
|---|---|---|---|---|
| X-01 | **Order blocks as independent evidence** | refs 06, 10 (CC BY-NC-SA) | As constructed, the OB is the extreme candle between the broken swing and the break — largely the swing-extreme region already captured by pivots. Counting it adds a label, not information. No public rigorous evidence found. Licence also prevents reusing the reference code. | An independent, deterministic OB definition shows incremental OOS information beyond swing zones |
| X-02 | **Breaker blocks as separate concept** | ref 10 | Same as role reversal of a broken structural zone (already the core of the breakout–retest thesis). | — |
| X-03 | **Fair value gaps** | ref 06 | Frequent tiny gaps on 5M gold; no evidence; unrelated to the breakout–retest thesis; the reference's HTF option uses a documented future-leak pattern. | Evidence of FVG-fill behaviour on gold intraday |
| X-04 | **Pivot-candle boxes forced to a fixed ATR height ("supply/demand")** | ref 07 (licence unclear) | Not supply/demand (no base, no departure); clamping can exclude the pivot extreme; union merging grows zones without bound; arbitrary strength formula. | — |
| X-05 | **Arbitrary strength / quality / confidence scores** (0–10, 0–100, "%") | refs 02, 04, 07 | Uncalibrated weights presented as strength; violates RESEARCH_RULES ("no fake probability/confidence"). | OOS calibration with sample sizes and CIs (then display as calibrated frequency with CI, never as certainty) |
| X-06 | **Fibonacci retracements / extensions** | ref 02 (AVWAP-σ×Fib), general folklore | Many degrees of freedom (anchor choice, ratio set); no evidence found; high hindsight risk. | — |
| X-07 | **Classic / Camarilla floor pivots** | general | Deterministic functions of prior-day H/L/C → subset of LOCATION already tested via PDH/PDL. | PDH/PDL prove useful *and* the derived levels add OOS information |
| X-08 | **Stacked trend indicators as votes** (EMA20, EMA200, MACD, MA slope) | v1.1 dashboard (EMA20), refs 04 (EMA50 filter) | Same information as structural trend; counting them inflates confluence. At most one trend representation (structural). | — |
| X-09 | **Anchored VWAP (and σ / Fib bands)** | ref 02 | Anchor choice = free parameter; weights are tick counts on OANDA XAUUSD; bands of one VWAP are one information source, not several. | Real-volume data source for gold with evidence |
| X-10 | **Tick-volume profile / HVN / POC / absorption candles** | refs 02, 03 | Tick counts ≠ traded size on a CFD; heavy computation; evidence only for FX tick-volume correlation from broker-affiliated sources. | E-VOL shows tick-volume information on gold |
| X-11 | **Wick breakout as the trigger** | refs 01, 05 options | Wicks through obvious levels are the stop-run behaviour the close filter exists to screen out (Osler 2005 mechanism). Wicks belong to the LIQUIDITY family as context. | — |
| X-12 | **Time-only departure (N bars since breakout)** | ref 01 | Price can sit in the zone for N bars and "retest"; distance measures departure, time does not. (May be *added* to distance as a minimum-bars rule, not used alone.) | — |
| X-13 | **Hard-coded degradation state machine (fresh → weakened)** | ref 07, folklore | Contradicted by the only quantitative studies found (more prior bounces ⇒ higher bounce probability; decay with *time*). Must be measured, not assumed (E-TEST). | E-TEST shows H-deg OOS |
| X-14 | **Premium/discount with fixed 5 % / 2.5 % bands** | ref 06 | Arbitrary constants; redundant with location in a range and HTF structure. (Range-position as a concept stays in NEEDS MORE EVIDENCE.) | — |
| X-15 | **Right-side-only swing detection** | refs 06, 10 | Changes the pivot definition without evidence of benefit; licence-restricted source. | — |
| X-16 | **Fixed-R targets as the product's targets** | refs 03, 04 | Not structure-led; produce attractive statistics by construction. Kept only as a *research control* (metric M-R). | — |
| X-17 | **Hiding losing simulated trades** | ref 04 (default) | Visual survivorship bias. v2 must show all outcomes, including INVALIDATED / EXPIRED / UNKNOWN. | Never |
| X-18 | **Intrabar signal previews** (signals before bar close) | refs 01, 04, 05, 08 defaults | Documented repainting; alerts can fire and retract. | Never for signals (display-only "developing" hints may be considered with clear labelling) |
| X-19 | **Last-bar-only maps with no history** | ref 02 | Cannot be audited or backtested; any statistics about them are unverifiable. | — |
| X-20 | **HTF requests with `lookahead_off` and no offset for decisions** | refs 02, 03 | Realtime values differ from history (repaint). | — |
| X-21 | **`[1]` with `lookahead_off` for prior-period levels** | refs 02, 03 | Non-leaking but historically one period staler than live — history/realtime mismatch. Use `[1]` + `lookahead_on`. | — |
| X-22 | **Session labels from a hard-coded GMT offset** | ref 04 (GMT+3), ref 07 (symbol timezone hours) | DST and broker-server-time errors. Use exchange/IANA time zones via `time(timeframe, session, timezone)`. | — |
| X-23 | **Published "false-breakout rate" statistics for XAUUSD** | marketing blogs | No methodology; unfalsifiable. Our own false-breakout rate will be measured. | — |
