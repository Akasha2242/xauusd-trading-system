# 02 — Reference Script Audit

All nine reference scripts under `references/` were read completely. Descriptions below are **in our own words**; no source code is reproduced. Licensing restrictions from `RESEARCH_RULES.md` apply:

| Ref | License status | How it may be used |
|---|---|---|
| 01 HoanGhetti Breaks & Retests | MPL-2.0 | Study; code reuse permitted under MPL terms (we will not need to) |
| 02 MarketLogic Confluence S/R MTF | MPL-2.0; depends on unavailable library `Market_Logic_India/ml_calib/2` | Study; **library internals not audited and not invented** |
| 03 MarketLogic Hold Record & Reversal | MPL-2.0 | Study |
| 04 Liquidity Entry Zones | **No license header — unclear** | **Concepts only; no code copied** |
| 05 Market Structure BOS/CHOCH | MPL-2.0 | Study |
| 06 LuxAlgo Smart Money Concepts | **CC BY-NC-SA 4.0** | Architecture/concepts only; no substantial source in v2 |
| 07 Supply Demand Zones PRO | **No license or author — unclear** | **Concepts only; no code copied** |
| 08 Intraday Buy/Sell Zones 5M | MPL-2.0 | Study |
| 10 LuxAlgo Order Blocks & Breakers | **CC BY-NC-SA 4.0** | Architecture/concepts only; no substantial source in v2 |

Field template for each script: methodology · level/zone creation · update · invalidation · S↔R flip · freshness · test counting · breakout · retest · confirmation · HTF · liquidity · volatility · volume · OB/SD · repaint risk · good engineering · weaknesses · overlap with v1.1 · genuinely new.

---

## 01 — HoanGhetti "Breaks and Retests [HG]" (Pine v5, 181 lines)

- **Core methodology.** One most-recent pivot high and one most-recent pivot low (20/20 bars). Each becomes a small box; a close (or wick) through the box is a break; a later return into the box is a "potential retest"; a subsequent close beyond the retest candle's extreme within N bars is a "retest".
- **Creation.** Box between the pivot extreme and the nearer of its two immediate neighbours' extremes (so box height is data-driven and often very thin).
- **Update.** A new pivot replaces the old box; an unbroken old box is deleted.
- **Invalidation.** None beyond replacement; one break allowed per pivot.
- **S↔R flip.** Implicit: after a support break, retest conditions look for price rising *into* the box from below (the old support treated as resistance).
- **Freshness.** Only the latest pivot on each side exists.
- **Test counting.** None; only the first retest after a break.
- **Breakout.** `crossover/crossunder` of close (or high/low) against the box edge.
- **Retest.** Requires at least `N` bars (default 2) since the break — a **time-based** departure, not a distance-based one. Four alternative geometric conditions are OR-ed.
- **Confirmation.** Within a small bar window (default 2) a close beyond the retest candle's extreme (for a resistance-turned-support: close ≥ the potential-retest bar's high). This "break of the retest candle" is a distinct confirmation idea.
- **HTF / liquidity / volatility / volume / OB-SD.** None.
- **Repaint risk.** **High by default**: the default mode ("Repainting: On") evaluates breaks on the live close without `barstate.isconfirmed`; the author offers confirmed-close and high/low options. Boxes and labels are drawn back at the pivot bar (20 bars in the past) and retest labels are back-dated. Pivot lag is 20 bars (100 minutes on 5M).
- **Good engineering.** Distinguishing "potential retest" from "retest"; confirmation by breaking the retest candle's extreme; an explicit limiter so a retest cannot be confirmed many bars later.
- **Weaknesses.** Single latest pivot; time-only departure (price can sit in the box for 2 bars and "retest"); repainting default; no invalidation, targets or expiry beyond a tiny window.
- **Overlap with v1.1.** Break → retest → confirmation sequence (v1.1 is stricter: close-only, move-away by distance, rejection close, invalidation).
- **Genuinely new.** Confirmation = *close beyond the retest candle's extreme* (a two-candle confirmation). Candidate experiment E-REJ-B in `10_experiment_plan.md`.

## 02 — MarketLogic "Confluence S/R Engine – MTF Strength Map" (Pine v6, 2045 lines)

- **Core methodology.** Collect many price "votes" (volume-profile POC/VAH/VAL, naked POCs, high-participation anchor candles, absorption candles, anchored VWAP ± σ and Fibonacci-scaled bands, chart pivots, HTF pivots, HTF POCs, prior-period H/L/C at 15m/1h/4h/D/W), sort them by price, merge votes within a distance, score each cluster 0–10 from tier, method diversity, timeframe spread, recency, tightness and an absorption bonus, and draw the strongest as lines. A regime read (path efficiency + variance ratio on a fixed TF) styles lines solid (range) or dashed (trend) and raises the display threshold in trends.
- **Creation / clustering.** Greedy single pass over price-sorted votes: a vote joins the current cluster if within the merge distance of the running weighted centre (in "core" mode a fixed 0.15 % of price; otherwise 0.5·ATR). Cluster remembers method set, TF set, min/max, weighted age, highest-tier price (optionally snaps the line to it).
- **Update.** The whole map is **rebuilt on the last bar only** (`barstate.islast`). There is no persistent zone object and no history of what the map looked like on earlier bars.
- **Invalidation.** None as an object lifecycle; naked POCs are removed once price crosses them.
- **S↔R flip.** Role is decided each redraw by whether the level is below or above the current close (or by an order-flow bias for POC clusters). Role is therefore a *display* property, not a tracked state.
- **Freshness / test counting.** Recency bucket only; no touch/test counting.
- **Breakout / retest / signals.** Not a setup engine; alerts on "price entered/broke top level".
- **HTF.** Extensive. `request.security` calls use **`lookahead_off` without an offset** for POCs/pivots/close/regime (repainting on realtime bars per TradingView's own documentation); prior-period H/L/C use `expr[1]` with `lookahead_off` (non-leaking, but on history the value updates one HTF bar later than on realtime — history is staler than live).
- **Liquidity.** "Naked POC magnet" (untested POC) is a liquidity-like concept.
- **Volatility.** ATR for merge distances; percentile ranges; regime via Kaufman-style efficiency ratio and Lo–MacKinlay variance ratio.
- **Volume.** Central (volume percentiles, profile, absorption, LTF up/down volume imbalance). On OANDA XAUUSD this is **tick volume**; the script auto-disables volume methods only when volume is absent, not when it is synthetic.
- **OB/SD.** Not explicitly; "anchor" and "absorption" candles are volume-based analogues.
- **The unavailable library `Market_Logic_India/ml_calib/2` (alias `cal`).** Inferred **only from call sites**; implementation not available and not invented:
  - `cal.wilsonLo(hits, total, z)` — called with `z = 1.64`; result is divided by 100, so it returns a **percentage** lower bound of a Wilson score interval.
  - `cal.firstHit(ltfHighs, ltfLows, breakLevel, rejectLevel, isLong, <bool>)` — given lower-timeframe high/low arrays, returns an integer where `1` is treated as "the reject (favourable) barrier was hit first". Semantics of the last boolean argument and of other return codes cannot be inferred.
  - `cal.phaseOf(signalTime, inSampleEnd, outOfSampleEnd)` — returns `1` for in-sample; any other value is treated as out-of-sample.
  - **Not audited:** numerical correctness of these functions, tie handling in `firstHit`, and any other exports. Claims in the header about "ml_calib honesty layer" cannot be verified.
- **Repaint / leak risk.**
  - **Whole map is last-bar-only** → no historical record; the map can change on every tick of the live bar.
  - HTF `lookahead_off` without offset → realtime values differ from history (documented repainting type).
  - **Calibration tracker only runs on live bars.** `topZonePrice` is assigned only inside the `barstate.islast` block, so on historical bars it is `na` and nothing is logged. The "honesty layer" therefore accumulates only while the chart is open live and resets on every reload. Its displayed hit rates are **not** computed over chart history. (This is our reading of the control flow; see `13_open_questions.md` for confirmation needs.)
  - Export plots are only populated on the last bar.
- **Good engineering.** Explicit method/TF diversity bookkeeping (bitsets); separation of "core" fixed-TF levels from chart-TF levels so the map is TF-invariant; triple-barrier-style outcome labelling with pessimistic tie handling via intrabar data; in-sample vs out-of-sample split concept; regime as a *display modifier*.
- **Weaknesses.** Diversity counts correlated methods as independent (e.g. AVWAP, its σ bands and its Fibonacci-scaled bands are one information source; pivots on 15m/1h/4h are nested); hand-set weights and 0–10 score are uncalibrated in core mode; heavy dependence on tick volume; historical invisibility.
- **Overlap with v1.1.** HTF pivots, prior pivots as targets.
- **Genuinely new.** (a) Prior-period H/L (PDH/PDL/PWH/PWL) as level sources; (b) method/TF diversity bookkeeping per cluster; (c) regime read via efficiency ratio / variance ratio; (d) TF-invariant core map; (e) the *idea* of scoring outcomes with a triple barrier and an OOS split.

## 03 — MarketLogic "S/R — Confluence Levels, Hold Record & Reversal Entry" (Pine v6, 929 lines)

- **Core methodology.** Four *proposers* (5M-style swing pivots 10/10, Nadaraya–Watson kernel-smoothed extrema confirmed half a window late, HTF 4h swing pivots, prior-day/prior-week H/L) nominate candidate prices; two *confirmers* (high-volume node from a close-binned profile; round-number grid) vouch for existing levels. A level must have ≥ `minVoice` (default 2) voices. Only the nearest two levels above and below are drawn/eligible to signal.
- **Creation / clustering.** A candidate within `max(0.4·ATR, 2 × half-width)` of an existing level merges into it; the level price becomes an **incremental mean** (`px += (new − px)/n`) so it converges instead of chasing price. Half-width (0.25·ATR) is **frozen at birth**.
- **Update.** Standing values (HTF swing, PDH/PDL) are proposed only **when they change**, not every bar (avoids inflating counts).
- **Eviction.** When memory is full, evict by `distance_in_ATR − 10 × (voices − 1)` — neither oldest-first nor weakest-first (both explained as failure modes).
- **Invalidation / flip.** A level is never deleted on a break; its record counts breaks. The "flipped" tag is **computed** each redraw (role now ≠ role at birth), not latched.
- **Freshness.** None explicit; age is implicit in eviction.
- **Test counting (the key idea).** A test is an **episode**: it opens when price enters the zone *from outside* (previous close beyond the zone) and the level is **armed**; it resolves only when a close leaves the zone — back the way it came (HELD) or through it (BROKE). A test left unresolved for 20 bars is cancelled and counted as **neither**. After any resolution the level is disarmed and re-arms only after a close ≥ 1·ATR clear of the zone. The comments document live failure cases without re-arm (hundreds of "tests" on one level).
- **Breakout.** Break events are reported as information only.
- **Retest / confirmation.** The reversal signal = a HELD resolution on a watched level with relative (tick) volume ≥ 1.2 (volume gates the *signal* but deliberately not the *record*). Entry = signal close; stop = beyond the level extreme + 0.3·ATR; fixed 2R target.
- **HTF.** 4h pivots and daily/weekly prior H/L via `lookahead_off`. The code comment claims the HTF read is "one bar back", but the pivot request has **no `[1]` offset** — comment and code disagree. The D/W requests do use `[1]`.
- **Liquidity / volatility / volume.** ATR throughout; volume node and RVOL use tick volume on CFDs.
- **Calibration.** Direction-matched control trades (a long and a short every 20 bars with ATR risk), same fixed R, stop-first on same-bar ties, mark-to-market expiry, Welch-style t-statistic between high- and low-confluence buckets; states verdict "does confluence rank?" only if |t| > 1.96 and n ≥ 25. The header openly says calibration is in-sample, cost-free and overlapping.
- **Repaint risk.** Low for levels/signals (confirmed bars, frozen widths, sticky confirmers). HTF pivot request without offset can differ realtime vs history. Watched-set membership uses the current close (only consulted on confirmed bars).
- **Good engineering.** Episode-based test counting with re-arm distance and TTL; incremental mean; frozen width; sticky (non-repainting) confirmer votes; distance-based eviction; direction-matched control and "confluence must beat its control" test; honest limitations text.
- **Weaknesses.** Fixed-R target (deliberate for comparison but not structure-led); stop placement relative to the level rather than a swing; in-sample statistics only; round-number step default 100 (NIFTY) must be adapted for gold; volume confirmers use tick volume.
- **Overlap with v1.1.** Pivot levels, prior pivots, closed-candle rejection ("held" = close back out), stop beyond structure.
- **Genuinely new.** Episode/re-arm test counting; hold/break record per level; computed (not latched) role flip; incremental-mean clustering with frozen width; distance-based eviction; the confluence-must-beat-control evaluation idea.

## 04 — "Liquidity Entry Zones [trade_w_samet]" (Pine v6, 1058 lines) — **concepts only (license unclear)**

- **Core methodology (described conceptually).** Store recent swing highs/lows as liquidity references; a **sweep** is a bar whose wick exceeds a stored level by a minimum ATR fraction while its close returns back inside (optionally beyond the candle midpoint); candle quality gates (minimum sweep-side wick fraction, maximum body fraction, minimum range in ATR). A **confirmation** candle within a short window (0–2 bars, the sweep bar itself included) must close in the trade direction, beyond the sweep candle's midpoint, and satisfy an EMA-50 side filter. Cooldown between signals.
- **Creation/update/invalidation.** Levels are stored FIFO; they are **not removed after being swept**, and the sweep search takes the most recent stored level that the current wick exceeds — so an old level that price has been beyond for a long time can be "swept" again if the close falls back across it.
- **S↔R flip, freshness, test counting.** None.
- **Targets/stops.** ATR stop (1.5·ATR) and fixed-R target (default 3R); stop-first on same-bar ties.
- **HTF.** None. **Session** labels use a hard-coded GMT+3 clock.
- **Volatility.** ATR% bands labelled LOW/NORMAL/HIGH with thresholds (0.35 %, 0.80 %) that are far above typical 5M gold ATR% — the state will almost always read LOW on 5M gold.
- **Volume.** None.
- **Repaint risk.** Signals are **not** gated by `barstate.isconfirmed`; they can appear and disappear intrabar (the overview comment says "confirmed on bar close", the code does not enforce it). Alerts depend on the user choosing "once per bar close".
- **Presentation risk.** A 0–100 "quality score" is displayed from arbitrary weights (fake precision). **Stopped-out simulated trades are deleted from the chart by default** while winners stay labelled — a visual survivorship bias.
- **Good concepts.** Sweep = wick beyond a known swing + close back inside; minimum sweep depth in ATR; candle-shape gates; short confirmation window; cooldown.
- **Weaknesses.** Level reuse after sweep; unconfirmed signals; fixed-R/ATR exits; decorative scoring; hidden losers.
- **Overlap with v1.1.** Pivot memory arrays; close-based confirmation idea.
- **Genuinely new.** Liquidity **sweep-and-reclaim** as an event class (the *failed* breakout as a signal in its own right). In v1.1 terms this is the mirror of our "false breakout" invalidation.

## 05 — "Market Structure (BOS / CHOCH)" (Pine v6, 258 lines)

- **Core methodology.** Two layers (swing 25/25, internal 5/5) share one engine: the latest pivot high is the bullish break level, the latest pivot low the bearish break level. A close (or wick) beyond the level is a break; if it is with the current trend it is **BOS**, against it **CHOCH** (which flips the trend state). Each level can be broken once.
- **Creation/update.** Every new pivot replaces the level on its side, even if it is lower/higher than the previous one; HH/HL/LH/LL labels are assigned relative to the previous pivot.
- **Invalidation.** Level retired on break.
- **Liquidity.** Every unbroken swing-layer pivot is projected right as a "resting liquidity" line and removed when a **wick** trades through it.
- **Same-bar double break.** Resolved by candle colour (a heuristic, not an ordering fact).
- **HTF / volatility / volume / OB-SD.** None.
- **Repaint risk.** No `barstate.isconfirmed`; with "Close" confirmation a realtime close can cross and uncross the level intrabar (the author recommends once-per-bar-close alerts). Labels/lines drawn at the pivot bar (in the past).
- **Good engineering.** Clean separation of the break engine from the trend state; per-layer object budgets; clear BOS/CHOCH definitions that are fully deterministic.
- **Weaknesses.** "Latest pivot" definition makes BOS depend on the most recent minor swing, so a lower high immediately becomes the bullish trigger; trend state starts neutral and the first break is always BOS.
- **Overlap with v1.1.** Very high: v1.1's locked level + close beyond trigger *is* a break of structure; v1.1's HH/HL classification ≈ trend state. v1.1 differs by level-stability (not every pivot replaces the level).
- **Genuinely new.** Explicit **CHOCH** (first break against the prevailing structure) as a separate event class; internal vs swing layering; wick-removed liquidity pools.

## 06 — LuxAlgo "Smart Money Concepts" (Pine v5, 848 lines) — **CC BY-NC-SA 4.0: concepts only**

Architecture described in our own words; no code to be carried into v2.

- **Swing detection.** A "leg" function marks a swing when a bar's high (low) exceeds the highest high (lowest low) of the following `size` bars — a **right-side-only** swing test (no left-side condition). Two sizes: swing (default 50) and internal (5); a third short size for equal highs/lows.
- **BOS/CHoCH.** Close crossing the latest swing level, once per level; tag depends on trend bias (same logic family as ref 05). Internal breaks can be filtered by a candle-wick "confluence" condition and are suppressed when the internal level equals the swing level.
- **Order blocks.** On a bullish structure break, the OB is the candle with the **lowest** (volatility-parsed) low between the broken swing and the break bar; bearish mirrored. Candles with range ≥ 2×ATR(200) have their high/low swapped for this search (to avoid giant candles). OB is removed ("mitigated") when close or wick trades beyond its far edge.
- **Equal highs/lows.** Consecutive short-size swings within 0.1×ATR(200).
- **FVG.** Three-bar gap with a cumulative-threshold filter; optional **HTF** via `request.security(..., lookahead_on)` with **unoffset** current-bar values — this is TradingView's documented **future-leak pattern** on historical bars when the FVG timeframe is higher than the chart.
- **Strong/weak high/low, premium/discount.** Trailing extremes since the last swing; premium/discount = top/bottom 5 % of that range; equilibrium ± 2.5 %.
- **MTF levels.** Previous day/week/month H/L via `[1]` + `lookahead_on` (correct non-repainting pattern).
- **Repaint/leak risk.** BOS/OB/EQH events are not gated by `barstate.isconfirmed`; HTF FVG option leaks future data; objects drawn back in time.
- **Good engineering.** Clean UDT architecture; volatility-parsed candle extremes for OB detection; separation of swing vs internal structure.
- **Weaknesses.** OB definition makes the OB, in most cases, the **candle at or near the swing extreme that preceded the break** — i.e. largely the same information as the swing pivot (see `05_redundancy_analysis.md`); premium/discount thresholds are arbitrary constants; no outcome measurement.
- **Overlap with v1.1.** Swing structure, BOS, prior-day levels.
- **Genuinely new (conceptually).** Internal vs swing structure hierarchy; equal-highs/lows as a liquidity marker; FVG as an imbalance concept (not recommended here, see `12_rejected_ideas.md`).

## 07 — "Supply Demand Zones PRO" (Pine v6, 375 lines) — **concepts only (license unclear)**

- **Core methodology (described conceptually).** Every confirmed 12/12 pivot creates a zone from the pivot candle's range, then **forced** to a fixed height (defaults: force = min = max = 1·ATR(20), so every zone is exactly 1 ATR tall, centred on the pivot candle's midpoint). Pivots outside a session clock are dropped; a minimum bar spacing between same-type zones; overlapping same-type zones are merged by **expanding** to the union.
- **Invalidation.** Close (or wick) beyond the far edge; broken zones are greyed ("historic").
- **Test counting.** A "retest" is counted each time price re-enters after having been outside **for any duration** (no distance re-arm) and the check runs on every realtime tick (not gated by bar confirmation).
- **Strength.** `8 − 0.8·retests − min(age/500, 2)` clipped 0–10 — an arbitrary formula displayed as "Strength n/10".
- **Repaint risk.** Zone creation is gated on confirmed bars (good); retest counting is not; zones drawn from the pivot bar (in the past).
- **Weaknesses.** Despite the name, there is **no supply/demand construction** (no base, no departure strength, no imbalance) — zones are pivot-candle boxes; when a pivot candle's range exceeds 1 ATR the clamped zone can exclude the pivot extreme itself; union-merging lets zones grow without bound; strength formula encodes the folklore that each test weakens a zone, which is contradicted by the quantitative studies in `03_external_research.md`.
- **Overlap with v1.1.** Pivot-derived zones (v1.1's reaction zones are the same idea and equally cosmetic).
- **Genuinely new.** Nothing substantive beyond the "degradation with retests" hypothesis, which we record as a hypothesis to test, not a rule.

## 08 — "Intraday Buy/Sell/Average Zones by Chaitu50c" (Pine v5, 429 lines)

- **Core methodology.** Micro-zones from 1- or 2-candle "breakout" patterns: an opposite-colour candle followed by candle(s) closing beyond its extreme. The zone spans from the combined extreme (low for bullish) to the nearest body price of those candles (a wick-to-body "base" box).
- **Update.** Same-type overlaps suppressed or merged; spacing rule in raw points (default 20 points — instrument-specific; on XAUUSD this is $20, far too wide for 5M, or meaningless depending on the feed's point definition); session-scoped (zones only for the last N sessions).
- **Invalidation / flip.** A close beyond the zone flips its type (multi-flip, colour changes), keeping a history of segments.
- **Test counting / freshness.** None beyond session scoping.
- **Confirmation.** Optional; default previews intrabar and re-validates at the close (intrabar alerts can fire and then be retracted).
- **HTF / liquidity / volatility / volume.** None.
- **Good engineering.** Explicit intrabar re-validation step; per-session hygiene; zone flip with segment history.
- **Weaknesses.** Pattern is extremely frequent on 5M (many micro-zones); no outcome logic; point-based spacing not volatility-normalised.
- **Overlap with v1.1.** Role flip idea; base-candle zones ≈ "order block" family.
- **Genuinely new.** Wick-to-body zone geometry (zone edge at the nearest body rather than a symmetric ATR pad) — a possible zone-width rule to test.

## 10 — LuxAlgo "Order Blocks & Breaker Blocks" (Pine v5, 202 lines) — **CC BY-NC-SA 4.0: concepts only**

- **Core methodology (own words).** Right-side swing detection (length 10). When the close breaks above the latest swing high, the bullish OB is the candle with the lowest low (or lowest body) between that swing high and the break. If a later candle *body* closes below the OB bottom, the OB becomes a **breaker** (its role flips to resistance); a later close above the breaker top removes it. A swing high forming inside a bullish breaker is flagged as a breaker "confirmation".
- **HTF / liquidity / volatility / volume.** None.
- **Repaint risk.** No bar-confirmation gate on break detection; everything redrawn on the last bar.
- **Good engineering.** Clear lifecycle: OB → breaker (flip) → removal.
- **Weaknesses.** As in ref 06, the OB is usually the swing-extreme candle before the break, so it overlaps strongly with pivot-based levels; one potential out-of-range array access in the drawing loop when fewer OBs exist than the display count (minor).
- **Overlap with v1.1.** Role reversal of broken structure (v1.1's retest of the broken level is exactly a "breaker" retest in SMC vocabulary).
- **Genuinely new.** The breaker lifecycle as an explicit state machine (fresh → broken/flipped → retired) — which maps directly onto our proposed zone lifecycle.

---

## Cross-reference summary

| Concept | Refs | Present in v1.1 | Most defensible source implementation |
|---|---|---|---|
| Confirmed-close break | 01 (opt), 05, 06, 10 | YES | v1.1 (bar-confirmed) |
| Distance-based departure / re-arm | 03 | YES (move-away) | 03 (episode re-arm) + v1.1 |
| Episode-based test counting | 03 | NO | 03 |
| Hold/break record per level | 03, 07 (naïve) | NO | 03 |
| Role flip (S↔R) | 03, 08, 10, 01 | PARTIAL (retest of broken level only) | 03 (computed) / 10 (lifecycle) |
| Multi-source clustering | 02, 03 | NO | 03 (incremental mean, frozen width) |
| Prior day/week H/L | 02, 03, 06 | NO | 06/02 pattern `[1]`+`lookahead_on` |
| Liquidity sweep + reclaim | 04, 05 | PARTIAL (false-breakout invalidation) | concept from 04; implement independently |
| Equal highs/lows | 06 | NO | concept only |
| Order blocks / breakers | 06, 10 | NO (≈ swing structure) | concept only (licence) |
| Regime (ER / variance ratio) | 02 | NO | concept from 02 |
| Outcome calibration vs control | 02, 03 | NO | 03 design |
| Round numbers | 03 | NO | 03 (confirm-only voice) |
| Tick-volume confirmation | 02, 03 | NO (display only) | none defensible (see 03_external_research) |

**Reference scripts that contributed genuinely useful, non-redundant concepts:** 03 (by far the most), 02 (prior-period levels, regime read, diversity bookkeeping, TF-invariant core), 04 (sweep-and-reclaim event — concept only), 05/06 (CHOCH, swing vs internal hierarchy — concepts), 10 (breaker lifecycle — concept), 01 (retest-candle-break confirmation). 07 and 08 contributed little beyond cautionary examples.
