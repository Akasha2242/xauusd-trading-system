# 01 — Baseline Audit: `XAUUSD_5M_Structure_Zones_v1_1.pine.txt`

Status: research only. The baseline file was read in full (1133 lines, Pine v6, CRLF) and was **not modified**.
Line numbers below refer to the baseline file.

Rating legend used for every component:

| Tag | Meaning |
|---|---|
| GOOD | Sound design; keep unless testing says otherwise |
| QUESTIONABLE | Works as written, but the design choice is debatable or untested |
| BUG RISK | Concrete scenario where behaviour is wrong or contradicts the stated intent |
| REPAINT/FUTURE-LEAK RISK | Behaviour differs between history and realtime, or uses information not yet known |
| REDUNDANT | Computes something that is unused, duplicated, or cosmetic only |
| RESEARCH NEEDED | Cannot be judged without data / testing |

---

## 0. Executive summary of the baseline

v1.1 is an **indicator** (no `strategy.*`) that maintains **one locked resistance and one locked support** derived from confirmed 3/3 pivots on the 5M chart. A completed 5M close beyond `level ± frozen buffer` confirms a breakout, which freezes a setup (entry zone, reclaim tolerance, move-away distance, invalidation, TP1/TP2). The setup then walks the sequence

`BREAKOUT CONFIRMED → MOVED AWAY → RETEST READY → ZONE HIT → RETEST CONFIRMED`

with invalidation, expiry and "not chased" resets. All engine logic runs inside `if barstate.isconfirmed` (line 527). HTF (1H/15M) is display-only; an optional 1M array is used only to order same-bar events inside an active setup.

**Overall verdict:** the engine is unusually disciplined about confirmation timing (pivots used only after confirmation, completed-bar evaluation, HTF `[1]` + `lookahead_on`, explicit "intrabar order unknown" handling). Its main weaknesses are not repainting — they are **single-level fragility, a few concrete sequencing bugs, target/invalidation geometry that is not sanity-checked, and a close-based invalidation that the risk panel treats as if it were a stop price.**

The five most important findings:

1. **BUG — TP1 inside the move-away band** (lines 579–631, 780). TP1 is the nearest intact pivot above `zoneTop` with no minimum distance. If TP1 < `awayLvl`, every attempt to move away touches TP1 first and the setup resets with "TP1 REACHED WITHOUT RETEST". A retest is then structurally impossible.
2. **BUG — stale-level immediate confirmation** (lines 757–761). Confirmation is `close > buyTrig`, not a *cross*, and the locked level is not checked for having already been broken while the engine was busy. While the engine is blocked — an opposite-side setup is active, or `rebuildPending` holds the state in WAIT after a reset — price can close beyond the old `resLevel + resBuf` without any confirmation being evaluated. If the first new pivot afterwards is a pivot **low** (which clears `rebuildPending` without replacing `resLevel`), the very next confirmed bar with `close > buyTrig` fires a BUY "breakout" of a level that was actually broken many bars earlier — a chase. (Mirror case for SELL.)
3. **BUG — expiry kills RETEST CONFIRMED setups** (line 603). `age >= iExpiry` (36 bars from *breakout confirmation*) resets even after RETEST CONFIRMED, silently ending a live thesis without an outcome.
4. **QUESTIONABLE — invalidation geometry not sanity-checked** (lines 305–317, 774). Any intact minor low below the broken level qualifies, including one *inside* the entry zone (between `level − tol` and `level`). No minimum/maximum ATR distance → tiny stops inflate R:R and lot size.
5. **QUESTIONABLE — close-based invalidation vs touch-based targets and a touch-based risk panel** (lines 585–595, 1109–1117). The engine invalidates on a *close* beyond `setInv`, but the risk panel sizes a position as if `setInv` were a *stop price*. The actual loss on a close-based exit can exceed the modelled stop distance; a stop order at `setInv` can be hit by a wick the engine ignores.

---

## 1. 5M major structure (lines 426–429, 540–562)

**How it works.** `ph5 = ta.pivothigh(high, 3, 3)` / `pl5 = ta.pivotlow(low, 3, 3)`. A pivot becomes non-na on the bar **3 bars after** the pivot candle (the pivot *occurred* at `bar_index − 3`, it *became known* at `bar_index`). On that confirmation bar the engine pushes a `Pivot` object (`price`, `bar = bar_index − iP5R`, `confBar = bar_index`, `kind`) into `majPH`/`majPL` (cap 200) and shifts `lastPH5/prevPH5` (used only for the dashboard 5M structure label).

| Tag | Finding |
|---|---|
| GOOD | Pivot is only ever used from its confirmation bar; the `Pivot` type records both `bar` and `confBar`, which is exactly the "occurred vs became known" distinction. |
| GOOD | 3/3 is short enough for 5M reactivity (15-minute confirmation lag). |
| QUESTIONABLE | One fixed swing length for everything. 3/3 on 5M produces many shallow pivots in chop and few in trends; no ATR/amplitude qualification except in the replacement rule. |
| RESEARCH NEEDED | Equal highs: how `ta.pivothigh` treats ties with neighbouring bars was **not verified** in this research (documentation page not reachable). Flat double tops may be missed or detected on one side only. Must be checked empirically before relying on pivots for equal-high/liquidity logic. |
| RESEARCH NEEDED | Whether 3/3 vs 5/5 vs amplitude-filtered pivots materially change setup quality. |

## 2. Minor structure (lines 430–431, 535–538)

`mph/mpl = ta.pivothigh/low(2, 2)` pushed into `minPH/minPL`. Used **only** for invalidation selection (and compat mode).

| Tag | Finding |
|---|---|
| GOOD | Separating a finer swing layer for invalidation is structurally sensible (the breakout-leg origin is usually a minor swing). |
| QUESTIONABLE | The minor layer is not hierarchical: minor pivots are not required to lie inside the major leg; any intact minor low below the level within 48 bars qualifies. |
| REDUNDANT (partial) | Many minor pivots coincide with major pivots (every 3/3 pivot is also a 2/2 pivot). Not harmful, but the "minor" list is a superset, not a distinct layer. |

## 3. Support/resistance locking and level replacement (lines 540–562)

**Rule (resistance, mirrored for support).** On a confirmed pivot high `ph5`:
- replace if `resLevel` is na, **or** `ph5 > resLevel`, **or** (`ph5 − winLow ≥ 1.5·ATR` **and** `resLevel − ph5 ≥ 1.0·ATR`);
- on replacement freeze `resBuf` (trigger buffer) and `resZone` (reaction-zone depth) using the ATR **at that bar**.

`winLow = ta.lowest(low, 7)` is the low of the 7-bar window ending at the confirmation bar, i.e. exactly pivot ± 3 bars.

| Tag | Finding |
|---|---|
| GOOD | Level stability: a lower pivot high only replaces resistance if its own swing is significant and the shift is material. This prevents the level from jittering down on every minor bounce. |
| GOOD | Buffer is frozen at lock time → the trigger does not breathe with live ATR (non-repainting by construction). |
| QUESTIONABLE | *Any* higher pivot high replaces resistance, however tiny the swing. In an up-drift the level ratchets up on insignificant pivots. |
| QUESTIONABLE | No age limit. A level can stay locked for days after the market has moved far away; ARMED/RANGE never fire and the displayed map is stale. |
| QUESTIONABLE | Only **one** level per side. Everything else the market "remembers" (prior pivots, PDH/PDL, clusters) is invisible to the engine except as targets. See `06_zone_architecture.md`. |
| BUG RISK | No ordering check: `resLevel < supLevel` can occur (e.g. after one side is consumed, a new pivot high forms below an old support that price undercut without closing beyond the SELL trigger). BUY is evaluated first (line 761), so a crossed map silently prefers BUY. |
| BUG RISK | The level is not marked "already broken" when price closes through it while a setup on the *other* side is active (`f_markBroken` updates pivot objects, not `resLevel/supLevel`). See §5. |
| RESEARCH NEEDED | 1.5·ATR / 1.0·ATR thresholds are unoptimised defaults (labelled as such in tooltips). |

## 4. Trigger construction (lines 124–127, 549, 561, 757–758)

`buyTrig = resLevel + resBuf`, `sellTrig = supLevel − supBuf`; buffer $0.50 (FIXED USD) or 0.1·ATR, frozen at lock.

| Tag | Finding |
|---|---|
| GOOD | A buffer beyond the level plus a completed close is a defensible, testable definition of "close-confirmed breakout". |
| QUESTIONABLE | $0.50 fixed is ~0.1–0.3 ATR on typical 5M gold, but gold's 5M ATR varies several-fold across sessions and regimes; a fixed-USD buffer is regime-blind. ATR mode exists but is not default. |
| RESEARCH NEEDED | Whether buffer size changes false-breakout rate materially (experiment E-BUF in `10_experiment_plan.md`). |

## 5. BUY / SELL breakout confirmation (lines 756–849)

**BUY** fires on a confirmed bar when: no active setup, `not rebuildPending`, `sigAllowed`, `resLevel` exists, and `close > resLevel + resBuf`. **SELL** mirrors with `close < supLevel − supBuf`, evaluated only if BUY did not fire. On confirmation the engine freezes: `setLevel`, `setTrig`, entry zone (`[level − tol, trig + tol]` BUY; `[trig − tol, level + tol]` SELL, tol $1 or 0.15·ATR), reclaim tolerance ($1/0.2·ATR), move-away distance ($2/0.25·ATR, default ATR mode), invalidation, TP1/TP2, and consumes the level (`resLevel := na`).

| Tag | Finding |
|---|---|
| GOOD | Completed-bar close confirmation; all setup parameters frozen at confirmation (no drift). |
| GOOD | Consuming the level after use prevents repeated confirmations of the same level. |
| BUG RISK | **Not a cross.** `close > buyTrig` does not require the previous close to be at/below the trigger. Scenario: engine blocked (opposite setup active, or `rebuildPending` after a reset) → price closes above the old, unconsumed `resLevel + resBuf` unseen → `rebuildPending` cleared by the next *pivot low* (resistance not replaced) → next confirmed bar with `close > buyTrig` fires BUY CONFIRMED for a breakout that happened long ago. This is exactly the "chasing a missed move" the design says it avoids. Fix hypothesis: require `close[1] <= trig` (fresh cross) **and** that the level was intact (no close beyond trigger since lock). |
| BUG RISK | BUY priority when both conditions are true (only possible with a crossed map, §3). |
| QUESTIONABLE | No displacement / breakout-candle quality requirement; a 1-tick close beyond the buffer after a long wick counts the same as a full-body expansion. RESEARCH NEEDED (experiment E-DISP). |
| QUESTIONABLE | No extension cap: a very large breakout candle can confirm *and* satisfy move-away in one bar, and the entry zone may then be far from price (retest may never come — handled by expiry, but the setup still occupies the engine and blocks the opposite side). |

## 6. Move-away logic (lines 143–146, 577–632, 797–799, 842)

**Distance** frozen at confirmation (`setMoveDist`). `awayLvl = zNear + d·setMoveDist` where `zNear` is the zone edge price must return to (zoneTop for BUY). On the confirmation bar only the **close** can satisfy it. On later bars the **extreme** (high for BUY) must reach `awayLvl`. If the same bar also touches the zone, the touch counts as a hit only if the bar **opened** beyond `awayLvl`, or 1M sequencing proves the touch came after the move-away; otherwise it is recorded as "INTRABAR ORDER UNKNOWN" and the touch is ignored (the move-away still counts).

| Tag | Finding |
|---|---|
| GOOD | This is the correct *conceptual* fix for "five candles sitting in the zone are not five retests": a retest must be a return after departure. It matches the episode/re-arm idea in reference 03 and the time-in-zone critique in reference 01. |
| GOOD | Conservative handling of same-bar ambiguity (unknown ⇒ not counted). |
| BUG RISK | TP1 can sit inside `(zoneTop, awayLvl]` (§11) → move-away impossible without "TP1 reached" reset. |
| QUESTIONABLE | Move-away is measured from the zone edge, not from the level; with defaults (ATR mode 0.25·ATR) the away level is only ~0.25 ATR beyond the zone top, i.e. roughly `level + buf + tol + 0.25·ATR`. Whether this is "meaningful departure" on gold 5M is RESEARCH NEEDED. |
| QUESTIONABLE | Mixed units: move distance is ATR-mode by default while buffer/zone/reclaim are USD-mode by default → geometry changes shape across volatility regimes. |

## 7. Retest-ready logic (lines 719–728)

`nearZone = setMoved and not setHit and d·(advExt − zNear) ≤ armDist` (adverse extreme within proximity of the zone edge). Transition to RETEST READY fires `evBuyReady/evSellReady` once (`setReady`).

| Tag | Finding |
|---|---|
| GOOD | Informational pre-alert only; does not affect the engine. |
| BUG RISK (display) | Inconsistent meaning. The **state** requires proximity; the dashboard row "Retest Ready" (line 1082) says YES whenever `setMoved and not setHit`; the zone label (line 986) says "RETEST READY" whenever `setMoved`. A user sees "RETEST READY" while price is far away. |
| REDUNDANT (partial) | `setReady` is only used to de-duplicate the event. |

## 8. Zone-touch logic (lines 581, 633–639)

`touchZone = d·(advExt − zNear) ≤ 0` — for BUY, the bar's **low ≤ zoneTop**.

| Tag | Finding |
|---|---|
| GOOD | Wick touch is the right trigger for "price returned"; confirmation is left to the close. |
| QUESTIONABLE | No maximum penetration: a bar that wicks far below the zone bottom and closes back above the level counts as a normal hit (and may confirm). That is a sweep-and-reclaim pattern, which may be good or bad — RESEARCH NEEDED (experiment E-SWEEP). |
| QUESTIONABLE | Touches *before* move-away are silently ignored (correct), but they are not recorded, so the dashboard cannot show "touched too early". |

## 9. Closed-candle rejection and RETEST CONFIRMED (lines 586, 640–659)

- Default mode `CLOSED-CANDLE REJECTION`: on the hit bar, or on any later bar that **touches the zone again**, a close strictly beyond the broken level (`close > setLevel` for BUY) confirms.
- `TOUCH ONLY`: the hit bar confirms immediately.
- A hit bar where TP1 is also touched never confirms (reset "not chased").

| Tag | Finding |
|---|---|
| GOOD | Separating ZONE HIT from RETEST CONFIRMED is the single most important improvement over naïve "touch = entry" designs. |
| QUESTIONABLE | The rejection test is minimal: a close $0.01 beyond the level counts, even if the candle is a large bearish body closing just above the level. No close-location, body, or wick criterion. RESEARCH NEEDED (experiment E-REJ). |
| QUESTIONABLE | The confirmation threshold is the *level*, not the *trigger*: a close between level and trigger (still inside the zone) confirms. Defensible (reclaim of the broken level) but untested versus "close beyond trigger". |
| QUESTIONABLE | Stage C requires a re-touch; a bar that stays just above the zone and closes beyond the level after a HIT does not confirm. Consistent with the definition, but the HIT state can persist until expiry. |

## 10. False breakout / reclaim handling (lines 589–595)

Invalidation, checked **first** on every managed bar:
1. close beyond `setInv` → "CLOSE BEYOND STRUCTURAL INVALIDATION";
2. else close back through the level by more than `setReclaim` → labelled FALSE BREAKOUT (age ≤ 1), FAILED AFTER RETEST CONFIRMATION (if RTC), or RETEST FAILED.

| Tag | Finding |
|---|---|
| GOOD | A close-based reclaim threshold is a clear, testable definition of "the breakout failed". |
| BUG RISK (label) | "RETEST FAILED" is used even when no move-away or hit ever occurred (age > 1, `setHit` false). Misleading audit text. |
| QUESTIONABLE | Reclaim threshold ($1) equals zone tolerance ($1) by default, so "close below zone bottom" ≈ "reclaim failure" in USD mode but not in ATR modes. The two concepts should be one parameter or explicitly related. |

## 11. Target selection and freshness (lines 320–329, 779–793, 824–838)

- TP1 = nearest **major** pivot beyond the zone edge (`zoneTop` for BUY) that is intact (`brokenBar` na), aged ≤ 288 bars (by pivot bar), and confirmed before the confirmation bar.
- TP2 = nearest qualifying pivot beyond TP1.
- Projection `resLevel + (resLevel − supLevel)` fills TP1 (if none) or TP2 (if TP1 exists but TP2 does not); flagged "PROJECTED — LOWER CONFIDENCE".
- After RETEST CONFIRMED only the **final** target (TP2, else TP1) is tracked.

| Tag | Finding |
|---|---|
| GOOD | Structure-led targets, freshness filter, "existed before confirmation" (no future leak), explicit labelling of projections. |
| BUG RISK | No minimum distance: TP1 can lie inside the move-away band (see §0.1) or a few cents above the zone, producing R:R ≈ 0 and automatic "TP1 reached — not chased" resets. |
| BUG RISK | "Broken" uses `close > price + tol`; a pivot repeatedly wicked through but never closed through remains an "intact" target even though the liquidity above it has been taken. RESEARCH NEEDED. |
| QUESTIONABLE | Targets ignore PDH/PDL, session extremes and clustered zones — only single 5M pivots. |
| QUESTIONABLE | No TP1 event after RTC; the trader is never told TP1 was reached. |
| QUESTIONABLE | Projection uses the *current* opposite level, which may be days old; its width can be arbitrary. |

## 12. Structural invalidation (lines 281–317, 774–776, 819–821)

v1.1: most recent **intact** minor swing on the correct side of the broken level (below it for BUY), pivot bar ≤ 48 bars old, minus an optional ATR buffer (default 0). If none → **N/A** (setup still runs; only reclaim invalidation applies). Compat: most recent at any age, fallback opposite level.

| Tag | Finding |
|---|---|
| GOOD | Refusing to invent an invalidation (N/A) instead of forcing an ATR stop is honest. |
| GOOD | Search stops at the first too-old pivot (array ordered by confirmation; all minor pivots share the same right-bar offset, so order by `bar` is preserved). |
| BUG RISK | Can select a swing **inside** the entry zone (between `level − tol` and `level`): a close in the lower part of the zone then invalidates a setup whose zone is still being tested, and R:R at "worst edge" is computed against an invalidation above the zone bottom. |
| QUESTIONABLE | No min/max stop distance in ATR; a swing 0.1 ATR below entry → absurd lot sizes; a swing 6 ATR below → setups that can never meet a sensible R:R. |
| QUESTIONABLE | The chosen swing is "most recent" rather than "the origin of the breakout leg" — these differ when there are several minor lows during the approach. |
| QUESTIONABLE | Invalidation is evaluated on the **close**, but targets on the **touch**; in Stage D a bar that touches the target and closes beyond invalidation is scored as INVALIDATED (invalidation is checked first). |

## 13. Setup expiry (line 603)

`age = bar_index − setConfBar`; `age ≥ 36` ⇒ reset "SETUP EXPIRED" (unless invalidated on the same bar).

| Tag | Finding |
|---|---|
| GOOD | A retest window is necessary; waiting forever for a retest is chasing in disguise. |
| BUG RISK | Applies to RETEST CONFIRMED setups too, measured from breakout confirmation, so a confirmed retest 30 bars after the breakout has only 6 bars to reach its final target before being silently expired. |
| QUESTIONABLE | Expiry is checked before the target on the same bar. |

## 14. Setup reset / rebuild (lines 731–753, 759–760, 544, 556)

After any reset/invalidation all `set*` fields are cleared and `rebuildPending := true`, which forces WAIT until the **next major pivot of either side** is confirmed.

| Tag | Finding |
|---|---|
| GOOD | Forces a structural refresh before the next signal; avoids instant re-entry on the same impulse. |
| BUG RISK | Rebuild is cleared by a pivot on the *opposite* side without refreshing the relevant level → stale-level confirmation (§5). |
| QUESTIONABLE | After a failed breakout (false breakout) the tested level is discarded (`resLevel := na` at confirmation) instead of being retained as a now-confirmed-significant level. Reference 03/08/10 all keep broken levels and flip their role. |

## 15. Intrabar ambiguity handling (lines 622–628, 641–650, 661–675)

Three same-bar conflicts are recognised: move-away vs zone touch; zone touch vs TP1; final target vs invalidation touch. Resolution order: the bar's **open** (if it already lies beyond one level, that event came first), else 1M sequencing if enabled, else "UNKNOWN" with a conservative outcome (not counted / no outcome assumed).

| Tag | Finding |
|---|---|
| GOOD | Explicit, conservative, audited (event + alert + dashboard). Better than TradingView's own broker-emulator assumption (open→nearer extreme→other extreme→close), which is a heuristic, not a fact. |
| QUESTIONABLE | "No outcome assumed" (target + invalidation same bar) removes the observation instead of scoring it pessimistically. For later statistics this biases results upward unless those cases are counted separately. |
| REPAINT RISK (minor) | See §16. |

## 16. Optional 1M sequencing (lines 153–154, 336–383, 452, 587)

`request.security_lower_tf(syminfo.tickerid, iUse1m ? "1" : timeframe.period, [high, low])`. Used only if the array has more than one element, only inside an active setup, only to order events.

| Tag | Finding |
|---|---|
| GOOD | Uses the documented function for intrabar arrays (ordered by arrival), never creates a setup. |
| REPAINT/FUTURE-LEAK RISK (low) | TradingView documents that intrabar data can differ between historical and realtime feeds (retroactive corrections/races), so an ambiguity resolved one way live may resolve differently after reload. Effect is limited to ordering decisions. |
| QUESTIONABLE | Intrabar history is capped (≈100k intrabars on non-professional plans per the TradingView limitations page as surfaced in search results; 200k maximum). Gold trades ~23 h/day (~1,380 one-minute bars per session day), so 100k intrabars ≈ 70 trading days (~3 calendar months) of 1M data; older bars get size-0/1 arrays → "UNKNOWN". Results therefore change character across the chart history. Any statistics must be split by "1M available / not available". |
| QUESTIONABLE | When the option is off the call still executes (requests chart TF). Harmless but wasteful. |

## 17. Risk sizing panel (lines 388–395, 1091–1120)

`refEntry` = retest close (after RTC) else worst zone edge; `stopDist = |refEntry − setInv| + spread`; `lots = floor(risk / (stopDist × contract) / step) × step`; below min lot ⇒ "RISK BLOCKED". Three risk amounts ($25, $50, 0.5 % of $10k). R:R rows to TP1 from trigger / mid / worst / retest close.

| Tag | Finding |
|---|---|
| GOOD | Rounds **down**, never up; explicit "RISK BLOCKED"; clearly labelled "not broker data". |
| BUG RISK (model) | The stop distance assumes an exit **at** `setInv`, but the engine's invalidation is **close-based** (§12). A close-based exit can fill well beyond `setInv` (gold 5M closes can run several dollars past a swing). Sized risk understates real risk for a close-based exit, while a hard stop at `setInv` would trigger on wicks that the engine ignores. The panel and the engine describe two different trades. |
| QUESTIONABLE | R:R rows exclude spread; lot rows include it — inconsistent. |
| QUESTIONABLE | Contract size default 100 oz/lot is broker-specific; must be verified per broker by the user (the panel says so). |
| RESEARCH NEEDED | Slippage and commission are not modelled. |

## 18. Alerts (lines 896–947)

`alertcondition` for 15 transitions plus `alert()` with `alert.freq_once_per_bar_close` gated by `barstate.isconfirmed`.

| Tag | Finding |
|---|---|
| GOOD | All event flags are only true on the confirmed bar, so both alert channels are non-repainting regardless of the user's alert frequency choice. |
| QUESTIONABLE | ARMED has no hysteresis: price oscillating around the proximity threshold re-arms repeatedly → alert noise. |
| QUESTIONABLE | Multiple events on one bar (e.g. CONF + MOVED) emit multiple alerts. |

## 19. Dashboard (lines 1014–1133)

| Tag | Finding |
|---|---|
| GOOD | Separates MARKET / CURRENT MAP / SETUP / TRADE REFERENCE / SYSTEM; states "context only" for HTF and "not broker data" for risk. No fake probabilities. |
| REPAINT RISK (display only) | "5M Structure", "5M Momentum", distances to triggers use the live `close` → change intrabar. Acceptable for display; must never feed signals. |
| BUG RISK (display) | "Retest Ready" row meaning differs from the state (§7). |
| REDUNDANT | Volume ratio row (tick volume, context only) carries no decision value. EMA20 momentum row duplicates information already in structure. |

## 20. Drawings (lines 952–1009)

Rebuilt on the last bar only. Levels drawn from `resBar`/`supBar` (the **pivot** bar, i.e. 3 bars before the level was known).

| Tag | Finding |
|---|---|
| GOOD | One set of objects; no object leakage. |
| REPAINT RISK (visual) | Level lines start at the pivot bar → visually suggests the level existed before it was known (TradingView calls this "plotting in the past" and recommends making it opt-in). |
| REDUNDANT | **Reaction zones** (`resZone`/`supZone`, $5 or 0.8·ATR) are drawn but never used by the engine. They are cosmetic. |
| QUESTIONABLE | No historical drawings of past setups → visual audit depends on markers only. |

## 21. HTF requests (lines 213–228, 443–444)

`request.security(syminfo.tickerid, "60"/"15", f_htfStructure(...), lookahead_on)` where the function returns `[code[1], lastPH[1], lastPL[1]]`.

| Tag | Finding |
|---|---|
| GOOD | This is the documented non-repainting pattern (offset `[1]` + `lookahead_on`); values change only at the start of a new HTF bar and are identical on history and realtime. |
| REDUNDANT | `h1PH`, `h1PL`, `m15PH`, `m15PL` are requested but never used. |
| QUESTIONABLE | 2/2 HTF pivots + HH/HL classification is a coarse regime label; its incremental value over 5M structure is unknown (RESEARCH NEEDED, `10_experiment_plan.md`). |

## 22. Pivot confirmation timing (global)

| Item | Occurred | Became known | Used by engine from |
|---|---|---|---|
| Major pivot (3/3) | `bar_index − 3` | `bar_index` | `bar_index` (confirmation bar) |
| Minor pivot (2/2) | `bar_index − 2` | `bar_index` | `bar_index` |
| HTF pivot (2/2 on 15M/1H) | HTF bar − 2 | close of HTF bar | first chart bar of the **next** HTF bar (because of `[1]`) |
| Target freshness `confBar < bar_index` | — | — | strictly before the confirmation bar |

No engine decision uses a pivot before it became known. **No future leak found in the engine.**

## 23. Symbol/timeframe gate (lines 433–436)

`isGold` = ticker contains "XAU" or "GOLD"; `tfOk` = chart period "5". QUESTIONABLE: also accepts XAUEUR/XAUJPY etc. Harmless for the intended use.

---

## 24. Consolidated issue list (baseline, no fixes applied)

| ID | Severity | Component | Summary |
|---|---|---|---|
| B-01 | High | Targets / move-away | TP1 inside `(zoneTop, awayLvl]` makes retest impossible |
| B-02 | High | Confirmation | No fresh-cross / level-intact check → stale-level breakout after reset |
| B-03 | High | Expiry | Expiry applies after RETEST CONFIRMED, measured from breakout |
| B-04 | Medium | Invalidation | Invalidation can lie inside the entry zone; no min/max ATR distance |
| B-05 | Medium | Risk panel | Stop-distance model assumes touch exit; engine uses close exit |
| B-06 | Medium | Stage D | Close-beyond-invalidation beats a same-bar target touch |
| B-07 | Low | Map | `resLevel < supLevel` not prevented; BUY priority |
| B-08 | Low | Display | "RETEST READY" shown without proximity |
| B-09 | Low | Labels | "RETEST FAILED" used without any retest |
| B-10 | Low | Alerts | ARMED without hysteresis |
| B-11 | Info | Drawings | Levels drawn from the pivot bar (plotting in the past) |
| B-12 | Info | Unused | Reaction zones cosmetic; HTF pivot prices unused |
| B-13 | Info | 1M | Intrabar coverage limited to recent history → non-stationary ambiguity handling |

These are recorded for the experiment plan. **None has been fixed; the baseline is unchanged.**
