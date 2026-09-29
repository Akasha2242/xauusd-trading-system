# 44 — Next-Generation Results and Final Engine Selection

**Order.**
- Spec committed first (`dede473`), then DEV, VAL, the decision, and OOS once, each as its own commit.
- Two implementation bugs were fixed **before** the decision and are documented in the commits. Neither changed a definition from research/43:
  - the `h1` flag was not forwarded to the engines;
  - S1 marked swept pivots by Python object id, which gets reused.
- Machine-readable: `external_lab/results/nextgen/{DEV,VAL,decision,OOS}.json`.

## Results (net / gross expectancy in R per trade; spread 0.50, slip 0.00)

| Variant | DEV n / net / gross / PF | VAL n / net / gross / PF | OOS n / net / gross / PF | DEV+VAL net @0.75 / @1.00+0.10 | DEV+VAL stage | Final |
|---|---|---|---|---|---|---|
| B0 | 2804 / −0.196 / −0.074 / 0.60 | 1256 / −0.069 / +0.032 / 0.83 | 1500 / −0.069 / −0.017 / 0.81 | −0.214 / −0.309 | reference (REJECT, research/40) | — |
| H1a | 3110 / −0.185 / −0.063 / 0.62 | 1264 / −0.070 / +0.031 / 0.83 | 1500 / −0.069 / −0.017 / 0.81 | −0.210 / −0.305 | REJECT | REJECT |
| H1b | 3089 / −0.188 / −0.066 / 0.61 | 1262 / −0.070 / +0.031 / 0.83 | 1500 / −0.069 / −0.017 / 0.81 | −0.212 / −0.307 | REJECT | REJECT |
| S1-STR | 13956 / −0.438 / +0.000 / 0.59 | 5130 / −0.384 / −0.003 / 0.63 | 5280 / −0.222 / +0.003 / 0.78 | −0.635 / −0.994 | REJECT | REJECT |
| S1-2R | 15282 / −0.401 / +0.012 / 0.57 | 5631 / −0.385 / −0.025 / 0.58 | 6012 / −0.267 / −0.047 / 0.68 | −0.597 / −0.929 | HOLD | HOLD |
| S2-STR | 1930 / −0.381 / −0.017 / 0.61 | 634 / −0.236 / +0.065 / 0.75 | 641 / −0.242 / −0.084 / 0.73 | −0.520 / −0.815 | HOLD | HOLD |
| S2-2R | 2277 / −0.348 / −0.001 / 0.61 | 739 / −0.315 / −0.033 / 0.64 | 717 / −0.223 / −0.073 / 0.72 | −0.505 / −0.781 | REJECT | REJECT |

**H1 paired vs B0:**

| | DEV | VAL | DEV+VAL | OOS |
|---|---|---|---|---|
| H1a ΔR | −25.5 | −2.1 | −27.6 (z −1.63) | 0 (no lock episodes in OOS) |
| H1b ΔR | −32.2 | −2.4 | −34.6 (z −2.16) | 0 |

## FACT

- **H1.** Releasing the no-plan lock adds about 300 DEV setups. They trade at B0's own negative expectancy, so total R gets **worse**. The lock was costing opportunities in a strategy with negative expectancy, which means it was *saving* R.
- **Sweep reversals.** S1 (swing liquidity) and S2 (PDH / PDL / Asian range) have gross expectancy ≈ 0 (−0.08 … +0.13 R) in every segment.
  - The structural stop just beyond the sweep extreme is small, so the 0.50 spread costs 0.28–0.44 R per trade.
  - Net is −0.22 … −0.44 R per trade in every segment and at every cost level.
- **Nothing progressed.** No variant was "promising" (net > 0 in DEV and in VAL), so the combination round was **not run**.

## REGISTERED DECISION (research/43 rules; locked before OOS)

| Variant | Final | Reason |
|---|---|---|
| H1a, H1b | **REJECT** | ΔR < 0 in DEV+VAL; gross ≤ 0; live-adoption clause failed |
| S1-STR, S2-2R | **REJECT** | gross ≤ 0 over DEV+VAL |
| S1-2R, S2-STR | **HOLD** | Pooled gross marginally ≥ 0, so the no-gross-edge clause does not fire. Every progress rule fails (net ≈ −0.3 R). Per protocol, HOLD means **no code change**. |

- **No candidate** was selected for OOS confirmation.
- **Live engine:** the tested B0 engine, unchanged; the H1 clause did not hold.

## Final engine and indicator

- **`XAUUSD_5M_Structure_Zones_v3_0_LIVE.pine.txt`**:
  - v2.3 engine and inputs, byte-identical (the 5M close-rejection default);
  - updated research status and v3.0 labels only;
  - pinned by `tests/test_live_indicator_static.py`.
- **Profitability remains unproven.**
  - The strongest honestly validated architecture is still B0: the one engine whose TradingView parity is proven.
  - It carries no demonstrated edge: net −0.07 to −0.20 R per trade by segment.

## HYPOTHESIS (not tested; outside this budget)

- Sweep reversals fail on **cost**, not direction (gross ≈ 0). A version with a wider structural stop (e.g. beyond the swept level's cluster) would be a new, separately pre-registered family.
- The engine's continuation logic and the sweep logic both have ~0 gross edge on 5M gold at OANDA MID. A different timeframe or instrument would be new research, not a variant.
