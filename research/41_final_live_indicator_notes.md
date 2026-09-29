# 41 — Next Live Indicator: v2.3 LIVE

**File:** `XAUUSD_5M_Structure_Zones_v2_3_LIVE.pine.txt` (Pine v6 `indicator()`, CRLF, 1 899 lines).

**Base:** the current live indicator, `XAUUSD_5M_Structure_Zones_v2_2_RESEARCHED.pine.txt`, which is **unchanged**.

**Built:** only after research/40 was locked.
- The DEV+VAL decision was committed before OOS (`8e74fa6`).
- OOS was run once (`a85ee96`).
- Final PASS / HOLD / REJECT: `808d6cc`.

**Status: STATIC CHECKS PASSED — REQUIRES TRADINGVIEW COMPILATION.** No Pine compiler or runtime exists in this environment.

## 1. Research conclusions this build follows (research/40)

| Item | Locked result | Consequence for the live indicator |
|---|---|---|
| B0 (PHASE2 A+E, 5M close rejection) | **REJECT**: no gross edge; net expectancy < 0 in DEV, VAL and OOS | No claim of an edge anywhere. The status text says **NO PROVEN EDGE**. |
| T1 TOUCH | **REJECT**, and the **live-default clause failed**: ΔR DEV −37.5, VAL −19.5; z −2.76; worse at spread 0.75 | **The default retest mode reverts to 5M CLOSE REJECTION** (research/30 §2). |
| T2 rejection + continuation | REJECT | Not added |
| T3 rollover exclusion | REJECT | Not added |
| T4 time stop | REJECT | Not added (the indicator has no exits anyway) |
| T5 calendar levels | REJECT | Not added. The optional PDH / PDL overlay stays **visual only**, as in v2.2. |
| D1–D5 buckets | 0 cells meet the §12 gate | No filter of any kind |

"No experimental improvement demonstrated" is the result. **No experimental trading logic was added.**

## 2. What changed

### 2.1 Trading behaviour: exactly one change, mandated by the research

| | v2.2 | v2.3 |
|---|---|---|
| `Retest confirmation mode`, default | `TOUCH ENTRY — AGGRESSIVE / EXPERIMENTAL` | **`5M CLOSE REJECTION — DEFAULT (tested B0 entry)`** |
| TOUCH option | selectable (default) | selectable only as `TOUCH ENTRY — REJECTED IN RESEARCH (T1)` (not default), with a warning row in both dashboards |
| The rules themselves | `else if iRetestMode == RT_TOUCH or rejClose` | **identical line**; RTC rules unchanged |

- With the defaults, the v2.3 signal path is the **tested B0 engine**: the A+E engine in 5M close-rejection mode.
- That engine reproduces TradingView's DEEP LAB B0 / PHASE2 A+E exactly on the reference month (research/36).
- Links:
  - v2.2's engine block is byte-identical to v2.1 (research/26);
  - v2.1 / v2 EXPERIMENTAL were audited equal to PHASE2 A+E (research/24–25);
  - PHASE2 A+E = DEEP LAB B0 (research/33 §2, §9);
  - DEEP LAB B0 = the external lab (research/36).
- **After upgrading:** check the input once. A chart that saved the old TOUCH option string may need the mode re-selected.

### 2.2 Display only (never read by the engine; creates, blocks or delays nothing)

| Change | Where |
|---|---|
| Title / short title `v2.3 LIVE` / `XAU5M v2.3`; dashboard headers | `indicator()`, both dashboards |
| Header comment: research status, the one behaviour change, display-only items | lines 2–45 (`indicator()` at line 47) |
| Research status: "NO PROVEN EDGE — B0 and T1–T5 REJECTED …" (replaces "EXPERIMENTAL — NOT VALIDATED PROFITABLE") | detailed dashboard. The compact footer reads "ANALYSIS ONLY — NO PROVEN EDGE (research/40)". |
| **Setup-hold notice.** After an RTC **without** a valid plan, the frozen setup stays active until invalidation or its final target (expiry applies only before RTC, F-03), so no new setup can form (research/36 §6). The compact status now reads `NO TRADE — <reason> · HELD N BARS`, and the detailed dashboard adds a `Setup Hold` row. | `uiHeldBars` / `uiHeldTxt` (UI section), `f_uiStatus`, the SETUP section |
| TOUCH warnings: compact `⚠ TOUCH ENTRY — REJECTED IN RESEARCH`; detailed "Entry Model" and "Note" rows | both dashboards |

## 3. Intentionally NOT changed

| Not changed | Why |
|---|---|
| T2 / T3 / T4 / T5 logic | All REJECTED (research/40) |
| **No-plan RTC lock behaviour** (the engine stays busy after an RTC without a plan) | Changing it changes which setups exist. It is **hypothesis H1**: it needs its own pre-registered test. Only a notice was added. |
| Fixed-USD engine distances (trigger 0.5, zone 5, entry tolerance 1, reclaim 1) | **H2**: a different engine; needs a new protocol. |
| Every other engine input, constant and F-01 … F-07 correction | Frozen. Verified by `test_only_the_retest_default_changes_among_engine_inputs`. |
| Structure engine mode default (V2 A+E), A / E constants (MEM 288 / 30, CLUST 0.25 / 0.80) | This is the tested B0 configuration |
| `Use 1M sequencing` default OFF | As tested. 1M is only ever intrabar sequencing inside an existing setup. |
| Alerts (texts and conditions) | Unchanged. They stay notifications only. |
| No bucket-based filter (session, HTF alignment, volatility, …) | Descriptive only; 0 cells passed §12 |
| No R:R filter, no confidence or win-probability numbers | Unchanged. Percentages remain price distances. |
| No strategy, orders, broker or webhook code | Unchanged: `indicator()` only |

**Invariants preserved** (the code paths are byte-identical to v2.2):
- 1H = HTF context only.
- 15M = structure / context only.
- 5M = structure, triggers and confirmation.
- 1M = intrabar sequencing only.
- A completed 5M close is required for a breakout (F-02 fresh cross). A wick or touch alone is not a breakout.
- Locked triggers do not chase price ("needs fresh cross").
- The move-away → retest → RTC lifecycle is unchanged.
- Structural stops (F-04 fresh minor pivot outside the zone) and structural targets (F-01, fresh major pivots beyond the move-away level, projection labelled) are unchanged.
- Reaction and watch zones are not entries.

## 4. Verification done here

| Check | Result |
|---|---|
| `external_lab/tests/test_live_indicator_static.py` (12 tests) | **Pass** |
| — A+E helpers, engine block and F-06 plan block byte-identical to v2.2 | pass |
| — engine inputs identical except the retest-mode default; RT_REJ is the default; the TOUCH/rejection rule line unchanged | pass |
| — every changed line is in the header, version labels, the RT_ constants / retest input, or the display-only UI section; no state writes, `request.*`, `strategy.*` or `alertcondition` in changed lines; no probability / confidence wording | pass |
| — no strategy / order / broker / webhook code; same `request.security` / `security_lower_tf` count | pass |
| — balanced `()` / `[]`, 4-space block indentation, no tabs, CRLF; new identifiers declared before use | pass |
| — PHASE2, DEEP LAB, v1.1 FIXED, v2.1 and v2.2 source files unchanged in git | pass |
| Mutation check: changing an engine input default, or the expiry line, makes the tests fail | done (2 failures each), then reverted |
| Full lab suite | see §6 |

**Not verified here:** TradingView compilation and runtime limits. The change set is small and uses only constructs already present in v2.2: `str.tostring`, a ternary with `na`, `table.cell` / `merge_cells`, `f_row`.

## 5. TradingView steps (user)

1. Add `XAUUSD_5M_Structure_Zones_v2_3_LIVE.pine.txt` to OANDA:XAUUSD 5M. Record any compiler message verbatim.
2. Inputs → ENTRY ZONES / RETEST: `Retest confirmation mode` should read **5M CLOSE REJECTION — DEFAULT (tested B0 entry)**.
3. Optional cross-check (DETAILED / DEBUG, AUDIT markers): over 2026-08-31 → 09-29 the "BUY / SELL TRADE PLAN VALID" confirmations should coincide with the 109 B0 signal bars in `external_lab/results/parity/traces/B0_main_mid.csv` (`signal_bar_open_utc`).

## 6. Files and tests

- New: `XAUUSD_5M_Structure_Zones_v2_3_LIVE.pine.txt`, `external_lab/tests/test_live_indicator_static.py`, this note.
- Unchanged: every earlier `.pine` / `.pine.txt` file.
- Full external-lab suite: **73 passed**, 0 failed, 0 skipped (`external_lab/results/test_results_junit.xml`). That is the 53 original tests plus 20 from session 2: pagination, speed-up equivalences, the no-plan lock, 3 real-data parity regressions and 12 live-indicator static checks.

## 7. Use status

**Analysis / visualisation only.** B0, the default logic, has **no demonstrated edge**: negative net expectancy in every segment, 2020–2026, on OANDA MID. v2.3 is the most faithful, honestly labelled version of the tested structure engine. It is **not** a validated trading system, and it places no orders.
