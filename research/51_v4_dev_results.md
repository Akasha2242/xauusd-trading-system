# 51 — v4 DEV Results (research/50 S0 + S1)

**Order.**
1. Spec `e59f817`.
2. Implementation `6950753`.
3. Data restore + baseline (S0).
4. DEV (S1).

Every stage was committed before the next one ran. There were no bug fixes after results were seen.

**Files.** `external_lab/results/v4/{S0_baseline,DEV,E_model}.json` and `DEV_metrics.csv`.

## S0 — data and baseline

- **Data.** OANDA XAU_USD M5 + M1 were re-downloaded with the existing downloader:
  - to the original data end (M5 2026-09-29 14:45 UTC, M1 14:54 UTC);
  - **162 / 162 files are SHA-256-identical** to the committed `data_manifest.json`.
- **Baseline reproduced exactly:**
  - PARITY month: 109 trades / −4.680 / +0.237;
  - the DEV, VAL and W3 B0 traces are identical row-for-row to the committed `results/research/traces/*_B0.csv`;
  - the parity regression tests pass.
- **Independent per-signal outcome == ledger outcome** for every taken B0 trade. This is the Family E label check.
- **OANDA median ask − bid (M5 open)** by year:

| 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| 0.54 | 0.31 | 0.26 | 0.27 | 0.38 | 0.63 | 0.69 |

- **B0 took every DEV signal** (2 804 signals = 2 804 trades). On DEV, filters therefore remove trades but cannot free a slot for another.

## S1 — all 18 single candidates on DEV

Figures are at spread 0.50 / slip 0.00. Expectancy is in R per trade; ΔR and zΔ are paired vs B0.

| Var | N (B/S) | Gross exp | Net exp | ΣR gross | ΣR net | PF | Win % | Avg win / loss | Max DD | ΔR | SE | zΔ | Halves | Cost / trade | BUY / SELL | Screen |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **B0** | 2804 (1450/1354) | −0.074 | −0.196 | −208.3 | −549.7 | 0.60 | 38.4 | +0.76 / −0.79 | 549.9 | — | 0.0171 | — | −0.230 / −0.162 | 0.122 | −0.203 / −0.189 | — |
| A1 R:R≥1.0 | 1229 (630/599) | −0.104 | −0.244 | −127.7 | −300.2 | 0.62 | 25.5 | +1.56 / −0.86 | 301.6 | +249.5 | 0.0333 | +6.93 | −0.302 / −0.186 | 0.140 | −0.270 / −0.217 | drop |
| A2 R:R≥1.5 | 733 (370/363) | −0.150 | −0.297 | −109.7 | −218.0 | 0.59 | 19.6 | +2.14 / −0.89 | 222.3 | +331.8 | 0.0481 | +8.04 | −0.374 / −0.221 | 0.148 | −0.296 / −0.299 | drop |
| A3 risk≥5 USD | 1055 (569/486) | −0.040 | −0.111 | −42.0 | −117.1 | 0.68 | 38.2 | +0.62 / −0.56 | 117.3 | +432.7 | 0.0214 | +11.41 | −0.141 / −0.081 | 0.071 | −0.127 / −0.092 | **survive** |
| B1 tests=0 | 2069 (1067/1002) | −0.082 | −0.210 | −170.4 | −434.2 | 0.59 | 37.7 | +0.79 / −0.81 | 434.4 | +115.5 | 0.0206 | +4.70 | −0.239 / −0.181 | 0.127 | −0.213 / −0.206 | drop |
| B2 tests≥1 | 735 (383/352) | −0.051 | −0.157 | −37.8 | −115.5 | 0.63 | 40.4 | +0.67 / −0.72 | 118.9 | +434.2 | 0.0299 | +10.53 | −0.188 / −0.127 | 0.106 | −0.173 / −0.140 | drop |
| B3 age≤72 | 2803 (1449/1354) | −0.074 | −0.196 | −207.4 | −548.8 | 0.60 | 38.4 | +0.76 / −0.79 | 548.9 | +1.0 | 0.0171 | +1.08 | −0.230 / −0.162 | 0.122 | −0.202 / −0.189 | drop |
| B4 cluster≥2 | 623 (302/321) | −0.043 | −0.169 | −26.9 | −105.0 | 0.64 | 40.9 | +0.75 / −0.80 | 106.9 | +444.7 | 0.0371 | +10.50 | −0.224 / −0.113 | 0.125 | −0.206 / −0.134 | drop |
| C1 BO→RTC≤12 | 2583 (1331/1252) | −0.074 | −0.194 | −191.4 | −500.9 | 0.60 | 38.4 | +0.75 / −0.78 | 501.0 | +48.9 | 0.0177 | +3.62 | −0.231 / −0.156 | 0.120 | −0.199 / −0.189 | drop |
| C2 prog≤0.5 | 1666 (883/783) | −0.070 | −0.195 | −115.9 | −325.0 | 0.63 | 34.2 | +0.99 / −0.81 | 325.0 | +224.7 | 0.0248 | +7.35 | −0.241 / −0.149 | 0.125 | −0.198 / −0.191 | drop |
| C3 RTC loc≥0.6 | 975 (510/465) | −0.043 | −0.151 | −42.1 | −147.1 | 0.64 | 45.1 | +0.60 / −0.77 | 149.3 | +402.6 | 0.0267 | +10.38 | −0.214 / −0.088 | 0.108 | −0.158 / −0.143 | **survive** |
| C4 depth≤0.25 | 2619 (1362/1257) | −0.071 | −0.192 | −184.8 | −503.5 | 0.60 | 39.2 | +0.75 / −0.80 | 504.2 | +46.3 | 0.0177 | +3.75 | −0.225 / −0.159 | 0.122 | −0.197 / −0.187 | drop |
| D1 vol≥1.0 | 1380 (691/689) | −0.053 | −0.149 | −73.0 | −205.2 | 0.64 | 38.1 | +0.69 / −0.67 | 205.7 | +344.5 | 0.0207 | +10.07 | −0.197 / −0.100 | 0.096 | −0.162 / −0.135 | drop |
| D2 not vs channel | 2740 (1410/1330) | −0.075 | −0.198 | −206.5 | −542.3 | 0.60 | 38.5 | +0.76 / −0.79 | 542.5 | +7.4 | 0.0174 | +1.03 | −0.235 / −0.161 | 0.123 | −0.201 / −0.195 | drop |
| D3 ch pos≤0.75 | 2484 (1282/1202) | −0.071 | −0.195 | −177.2 | −483.2 | 0.60 | 38.3 | +0.77 / −0.80 | 483.3 | +66.6 | 0.0184 | +4.10 | −0.237 / −0.152 | 0.123 | −0.191 / −0.198 | drop |
| D4 asym 1H | 1431 (1043/388) | −0.078 | −0.199 | −112.3 | −285.0 | 0.58 | 38.4 | +0.73 / −0.77 | 287.1 | +264.7 | 0.0233 | +7.88 | −0.216 / −0.182 | 0.121 | −0.189 / −0.227 | drop |
| E1 tier A | 925 (466/459) | −0.014 | −0.092 | −12.6 | −85.0 | 0.69 | 44.9 | +0.46 / −0.54 | 86.6 | +464.8 | 0.0191 | +11.82 | −0.126 / −0.058 | 0.078 | −0.090 / −0.094 | **survive** (in-sample) |
| E2 tiers A+B | 1879 (945/934) | −0.033 | −0.130 | −61.1 | −244.7 | 0.65 | 42.8 | +0.58 / −0.66 | 245.4 | +305.0 | 0.0165 | +11.06 | −0.162 / −0.099 | 0.098 | −0.131 / −0.130 | **survive** (in-sample) |
| E3 unit-weight A | 925 (487/438) | −0.020 | −0.101 | −18.2 | −93.5 | 0.69 | 43.7 | +0.51 / −0.58 | 95.2 | +456.3 | 0.0210 | +11.61 | −0.144 / −0.058 | 0.081 | −0.096 / −0.107 | **survive** (in-sample) |

**Screen (research/50 §6.1).** A candidate survives only with:
- N ≥ 200;
- Δ net ≥ +0.03;
- Δ gross ≥ +0.03;
- zΔ ≥ 2.0.

Most drops come from the gross clause. D1 had Δ gross +0.021; B4 had Δ net +0.028.

**DEV cost stress (net expectancy).**

| Var | BASE 0.50 | STRESS 0.75 | HIGH 1.00 + 0.10 | REAL spread (mean) | Breakeven spread |
|---|---|---|---|---|---|
| B0 | −0.196 | −0.257 | −0.357 | −0.189 (0.51) | −0.30 |
| A3 | −0.111 | −0.147 | −0.205 | −0.124 (0.62) | −0.28 |
| C3 | −0.151 | −0.205 | −0.292 | −0.145 (0.50) | −0.20 |
| E1 | −0.092 | −0.131 | −0.193 | −0.088 (0.52) | −0.09 |
| E2 | −0.130 | −0.179 | −0.258 | −0.128 (0.53) | −0.17 |
| E3 | −0.101 | −0.142 | −0.207 | −0.095 (0.51) | −0.12 |

**Family E model** (`E_model.json`; frozen, DEV-only).
- λ = 1000, the most shrinkage in the grid. The blocked-CV MSE was nearly flat: 0.7518 → 0.7489.
- Largest standardised coefficients:

| Feature | Coefficient |
|---|---|
| log R:R | −0.049 |
| cost share | −0.047 |
| vol | +0.028 |
| 5M structure alignment | −0.023 |

- E3 kept four features: log R:R (−), cost share (−), vol (+) and active session (+).

## FACT

1. **No candidate has non-negative gross or net expectancy on DEV.** Every z in the table is a *relative* statistic. B0 loses 0.196 R per trade, so any filter that removes enough trades "improves" by losing less.
2. **Family A.**
   - A minimum planned R:R makes results **worse**. A1 and A2 have lower gross and net than B0, with win rates of 25 % and 20 %: far targets are simply reached less often.
   - A3 (reject stops < 5 USD) mostly removes **cost**. Cost falls from 0.122 to 0.071 R per trade; gross stays −0.040.
3. **Family B.**
   - Fresh levels (B1) are slightly worse than B0, and tested levels (B2) slightly better. Neither is positive.
   - B3 is degenerate: 2 803 of 2 804 breakouts happen within 72 bars of the level lock.
4. **Family C.** Only the rejection-close location (C3) moved gross by ≥ 0.03, still negative.
5. **Family D.**
   - No side asymmetry on DEV: BUY −0.203, SELL −0.189.
   - The channel filters (D2, D3) change almost nothing.
   - D4 cut SELLs to 388 without improving either side.
6. **Family E** has the best in-sample DEV numbers: E1 gross −0.014. This is in-sample and optimistic by construction.
