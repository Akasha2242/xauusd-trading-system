# 38 — VALIDATION Results and the Registered DEV+VAL Decision

**Part A** (VAL facts) was written and committed **before** the DEV+VAL decision stage was run. **Part B** records the registered decision. OOS has not been run at the time of either part.

---

## PART A — VALIDATION facts (segment 2 of 3)

| Item | Value |
|---|---|
| Window (signals) | 2023-12-31T00:00:00Z → 2025-05-04T00:00:00Z (exclusive), about 1.34 years |
| Order | Run once, after DEV was committed (`e5fd445`); the runner refuses VAL until DEV is committed |
| Engine / costs | as research/37 (MID, frozen semantics, warm from 2020; spread 0.50, slip 0.00) |
| Files | `external_lab/results/research/VAL_*` |

### A1. Main metrics

| Variant | Trades (B / S) | Net exp | Gross exp | Net ΣR | Gross ΣR | Net PF | Max DD R | Win % | Avg win / loss | Halves exp | SE | t |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B0 BASE CLOSE | 1256 (692 / 564) | −0.0686 | +0.0323 | −86.1 | +40.6 | 0.833 | 96.8 | 40.2 | +0.848 / −0.685 | −0.065 / −0.073 | 0.0262 | −2.62 |
| T1 TOUCH | 1315 (720 / 595) | −0.0803 | +0.0253 | −105.6 | +33.3 | 0.807 | 116.0 | 38.5 | +0.871 / −0.675 | −0.077 / −0.083 | 0.0256 | −3.13 |
| T2 REJ + CONT | 563 (327 / 236) | −0.0905 | −0.0034 | −50.9 | −1.9 | 0.771 | 58.2 | 45.1 | +0.676 / −0.720 | −0.064 / −0.117 | 0.0350 | −2.58 |
| T3 ROLLOVER EXCL | 1213 (667 / 546) | −0.0666 | +0.0338 | −80.8 | +41.0 | 0.835 | 88.8 | 40.5 | +0.835 / −0.680 | −0.060 / −0.073 | 0.0264 | −2.53 |
| T4 TIME STOP | 1256 (692 / 564) | −0.0738 | +0.0271 | −92.6 | +34.1 | 0.759 | 98.0 | 37.9 | +0.611 / −0.492 | −0.068 / −0.080 | 0.0212 | −3.48 |
| T5 CALENDAR LEVELS | 1269 (705 / 564) | −0.0509 | +0.0511 | −64.6 | +64.9 | 0.875 | 84.5 | 41.0 | +0.872 / −0.691 | −0.060 / −0.042 | 0.0268 | −1.90 |

### A2. Paired comparison vs B0 (VAL run)

| Variant | ΔR vs B0 | Δ exp | SEΔ | zΔ | Introduced (n / ΣR) | Removed (n / ΣR) | Changed common (n / ΔR) | ΔR w/o best-5 diffs |
|---|---|---|---|---|---|---|---|---|
| T1 | −19.5 | −0.0118 | 12.3 | −1.58 | 118 / −26.5 | 59 / −7.0 | 0 / +0.0 | −30.7 |
| T2 | +35.2 | −0.0219 | 32.9 | +1.07 | 0 / +0.0 | 693 / −118.3 | 562 / −83.1 | +34.7 |
| T3 | +5.4 | +0.0020 | 6.1 | +0.88 | 0 / +0.0 | 43 / −5.4 | 0 / +0.0 | +5.4 |
| T4 | −6.5 | −0.0052 | 20.9 | −0.31 | 0 / +0.0 | 0 / +0.0 | 509 / −6.5 | −13.3 |
| T5 | +21.6 | +0.0177 | 13.7 | +1.58 | 109 / +11.5 | 96 / −12.6 | 13 / −2.5 | +3.4 |

- **T2:** removes 693 of 1256 B0 signals (55.2 %), which had -118.3 R net in B0.
- **T4:** 509 TIME exits, net -72.3 R. B0 earned -65.8 R on the same trades, so the time stop **cost** R on VAL.
- **T5:**
  - adoptions {'PDH': 266, 'PWH': 49, 'ASH': 291, 'ASL': 282, 'PDL': 245, 'PWL': 59};
  - breakouts {'PIV': 2710, 'MEM': 279, 'ASL': 52, 'PDL': 15, 'ASH': 74, 'PDH': 46, 'PWH': 3};
  - trades by origin {PIV: 1087 / -63.3 R, ASL: 21 / -6.6 R, PDL: 8 / +7.2 R, MEM: 98 / -8.6 R, ASH: 34 / -0.4 R, PDH: 20 / +7.7 R, PWH: 1 / -0.4 R}.

### A3. Sides, best-5, ambiguity

| Variant | BUY n / exp (SE) | SELL n / exp (SE) | Exp w/o best 5 | AMBIG (n / upper-bound exp) |
|---|---|---|---|---|
| B0 | 692 / −0.0157 (0.0369) | 564 / −0.1334 (0.0365) | −0.0881 | 1 / −0.0664 |
| T1 | 720 / −0.0258 (0.0362) | 595 / −0.1463 (0.0358) | −0.0990 | 1 / −0.0770 |
| T2 | 327 / −0.0897 (0.0450) | 236 / −0.0916 (0.0558) | −0.1177 | 0 / −0.0905 |
| T3 | 667 / −0.0144 (0.0373) | 546 / −0.1303 (0.0367) | −0.0868 | 1 / −0.0643 |
| T4 | 692 / −0.0401 (0.0293) | 564 / −0.1151 (0.0305) | −0.0916 | 1 / −0.0716 |
| T5 | 705 / −0.0003 (0.0379) | 564 / −0.1141 (0.0372) | −0.0714 | 1 / −0.0487 |

### A4. Cost stress

| Variant | BASE 0.50/0.00 | STRESS 0.75/0.00 | HIGHER 1.00/0.10 |
|---|---|---|---|
| B0 | −0.0686 (ΣR −86.1, PF 0.833) | −0.1190 (ΣR −149.5, PF 0.729) | −0.2014 (ΣR −252.9, PF 0.591) |
| T1 | −0.0803 (ΣR −105.6, PF 0.807); ΔR −19.5, z −1.58 | −0.1331 (ΣR −175.1, PF 0.703); ΔR −25.6, z −2.07 | −0.2200 (ΣR −289.3, PF 0.566); ΔR −36.4, z −2.92 |
| T2 | −0.0905 (ΣR −50.9, PF 0.771); ΔR +35.2, z +1.07 | −0.1340 (ΣR −75.4, PF 0.680); ΔR +74.0, z +2.25 | −0.2042 (ΣR −115.0, PF 0.558); ΔR +137.9, z +4.15 |
| T3 | −0.0666 (ΣR −80.8, PF 0.835); ΔR +5.4, z +0.88 | −0.1168 (ΣR −141.6, PF 0.731); ΔR +7.8, z +1.29 | −0.1986 (ΣR −240.9, PF 0.592); ΔR +12.0, z +1.95 |
| T4 | −0.0738 (ΣR −92.6, PF 0.759); ΔR −6.5, z −0.31 | −0.1242 (ΣR −156.0, PF 0.633); ΔR −6.5, z −0.31 | −0.2096 (ΣR −263.3, PF 0.476); ΔR −10.4, z −0.49 |
| T5 | −0.0509 (ΣR −64.6, PF 0.875); ΔR +21.6, z +1.58 | −0.1019 (ΣR −129.3, PF 0.767); ΔR +20.2, z +1.47 | −0.1849 (ΣR −234.7, PF 0.623); ΔR +18.2, z +1.32 |

| Variant | Avg cost / trade (R) | Net exp @0.75 | Net exp @1.00+0.10 | Breakeven spread |
|---|---|---|---|---|
| B0 | 0.1009 | −0.1190 | −0.2014 | +0.160 |
| T1 | 0.1056 | −0.1331 | −0.2200 | +0.120 |
| T2 | 0.0871 | −0.1340 | −0.2042 | −0.020 |
| T3 | 0.1004 | −0.1168 | −0.1986 | +0.168 |
| T4 | 0.1009 | −0.1242 | −0.2096 | +0.134 |
| T5 | 0.1020 | −0.1019 | −0.1849 | +0.251 |

### A5. Engine lock-ups (descriptive)

- 477 of 94883 VAL bars (0.5 %) were held by no-plan RTCs, in 6 episodes.
- The longest was 2024-10-20 23:00 → 2024-10-21 15:00 (193 bars).

### A6. Each rule condition on VAL alone (descriptive)

| Variant | net_exp >= 0 | net_exp >= +0.05 | net PF >= 1.10 | gross_exp > 0 | gross >= 2 x cost | cost stress (0.75 >= 0, 1.00+0.10 >= -0.02, BE >= 0.80) | total net >= 2 x DD | halves >= 0 | exp w/o best 5 >= 0 | sides >= -0.05 and >= 30 % |
|---|---|---|---|---|---|---|---|---|---|---|
| B0 | ✗ | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| T1 | ✗ | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| T2 | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| T3 | ✗ | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| T4 | ✗ | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| T5 | ✗ | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |

### A7. Walk-away (B0)

| Exit | n (done) | WA1 | WA3 | WA6 | WA12 | Post MFE12 | Post MAE12 | Target later % | Stop later % |
|---|---|---|---|---|---|---|---|---|---|
| TARGET | 507 (507) | −0.001 | −0.015 | −0.049 | −0.047 | 0.788 | 0.813 | — | 23.3 |
| STOP | 122 (122) | −0.030 | +0.001 | −0.018 | +0.144 | 1.165 | 1.181 | 28.7 | — |
| THESIS | 626 (626) | −0.012 | −0.021 | −0.017 | −0.017 | 0.605 | 0.665 | 24.6 | — |
| AMBIGUOUS | 1 (1) | −2.417 | −1.521 | −0.964 | −0.036 | 1.213 | 3.603 | 0.0 | — |
| ALL | 1256 (1256) | −0.012 | −0.017 | −0.031 | −0.013 | 0.733 | 0.777 | 53.8 | 51.0 |

### A8. D1–D5 buckets (B0, ALL; descriptive)

| Dimension | Bucket | n | Net exp | SE | z vs segment | ΣR |
|---|---|---|---|---|---|---|
| D1 SESSION (NY, signal bar) | ROLLOVER 16:30-18:29 | 43 | −0.1247 | 0.1779 | −0.32 | −5.4 |
| D1 SESSION (NY, signal bar) | ASIA 20:00-23:59 | 200 | −0.0483 | 0.0647 | +0.31 | −9.7 |
| D1 SESSION (NY, signal bar) | LONDON 02:00-04:59 | 180 | −0.0651 | 0.0598 | +0.06 | −11.7 |
| D1 SESSION (NY, signal bar) | NEW YORK 07:00-09:59 | 213 | −0.0177 | 0.0589 | +0.86 | −3.8 |
| D1 SESSION (NY, signal bar) | LONDON CLOSE 10:00-11:59 | 133 | −0.0996 | 0.0547 | −0.57 | −13.2 |
| D1 SESSION (NY, signal bar) | OTHER | 487 | −0.0870 | 0.0473 | −0.39 | −42.4 |
| D2 RANGE/ATR (breakout) | < 0.75 | 120 | −0.1575 | 0.0863 | −1.03 | −18.9 |
| D2 RANGE/ATR (breakout) | 0.75-1.25 | 452 | −0.1141 | 0.0425 | −1.07 | −51.6 |
| D2 RANGE/ATR (breakout) | > 1.25 | 684 | −0.0229 | 0.0359 | +1.27 | −15.7 |
| D2 BODY/RANGE | < 0.5 | 206 | −0.1552 | 0.0645 | −1.34 | −32.0 |
| D2 BODY/RANGE | >= 0.5 | 1049 | −0.0549 | 0.0285 | +0.48 | −57.5 |
| D2 BODY/RANGE | n/a | 1 | +3.3793 | — | — | +3.4 |
| D2 CLOSE LOCATION | < 0.7 | 255 | −0.0487 | 0.0622 | +0.32 | −12.4 |
| D2 CLOSE LOCATION | >= 0.7 | 1000 | −0.0771 | 0.0286 | −0.30 | −77.1 |
| D2 CLOSE LOCATION | n/a | 1 | +3.3793 | — | — | +3.4 |
| D2 CLOSE BEYOND TRIGGER/ATR | < 0.25 | 460 | −0.1494 | 0.0394 | −2.05 | −68.7 |
| D2 CLOSE BEYOND TRIGGER/ATR | 0.25-0.5 | 298 | −0.0530 | 0.0554 | +0.28 | −15.8 |
| D2 CLOSE BEYOND TRIGGER/ATR | > 0.5 | 498 | −0.0032 | 0.0438 | +1.49 | −1.6 |
| D2 3-CANDLE GAP | yes | 547 | −0.0810 | 0.0374 | −0.33 | −44.3 |
| D2 3-CANDLE GAP | no | 709 | −0.0590 | 0.0363 | +0.26 | −41.8 |
| D3 12-BAR RANGE/ATR (compression) | < 2.0 | 48 | −0.1042 | 0.1863 | −0.19 | −5.0 |
| D3 12-BAR RANGE/ATR (compression) | 2.0-3.5 | 800 | −0.0808 | 0.0340 | −0.36 | −64.6 |
| D3 12-BAR RANGE/ATR (compression) | > 3.5 | 408 | −0.0405 | 0.0396 | +0.71 | −16.5 |
| D3 ATR / 1-DAY AVG (breakout) | < 0.8 | 366 | −0.0873 | 0.0582 | −0.32 | −32.0 |
| D3 ATR / 1-DAY AVG (breakout) | 0.8-1.25 | 574 | −0.0520 | 0.0364 | +0.45 | −29.9 |
| D3 ATR / 1-DAY AVG (breakout) | > 1.25 | 316 | −0.0769 | 0.0437 | −0.19 | −24.3 |
| D5 1H vs TRADE | aligned | 360 | −0.0587 | 0.0494 | +0.20 | −21.1 |
| D5 1H vs TRADE | neutral | 546 | −0.0435 | 0.0403 | +0.62 | −23.7 |
| D5 1H vs TRADE | against | 350 | −0.1179 | 0.0479 | −1.03 | −41.3 |
| D5 15M vs TRADE | aligned | 403 | −0.0778 | 0.0395 | −0.23 | −31.3 |
| D5 15M vs TRADE | neutral | 525 | −0.0284 | 0.0445 | +0.90 | −14.9 |
| D5 15M vs TRADE | against | 328 | −0.1215 | 0.0511 | −1.04 | −39.9 |
| D5 5M STRUCTURE vs TRADE | aligned | 532 | −0.0815 | 0.0412 | −0.31 | −43.4 |
| D5 5M STRUCTURE vs TRADE | neutral | 518 | −0.0607 | 0.0413 | +0.19 | −31.4 |
| D5 5M STRUCTURE vs TRADE | against | 206 | −0.0550 | 0.0582 | +0.23 | −11.3 |
| D5 VOLATILITY (signal bar) | LOW < 0.8 | 331 | −0.1219 | 0.0602 | −0.89 | −40.3 |
| D5 VOLATILITY (signal bar) | NORMAL 0.8-1.25 | 589 | −0.0526 | 0.0376 | +0.43 | −31.0 |
| D5 VOLATILITY (signal bar) | HIGH > 1.25 | 336 | −0.0441 | 0.0414 | +0.59 | −14.8 |
| D5 SIDE | BUY | 692 | −0.0157 | 0.0369 | +1.43 | −10.9 |
| D5 SIDE | SELL | 564 | −0.1334 | 0.0365 | −1.78 | −75.2 |
| TRADE ORIGIN | PIVOT | 1150 | −0.0646 | 0.0277 | +0.14 | −74.3 |
| TRADE ORIGIN | MEMORY | 106 | −0.1112 | 0.0751 | −0.57 | −11.8 |

### A9. FACT summary (VAL)

1. **B0 on VAL:** net −0.069 R / trade (t ≈ −2.6), gross **+0.032** R / trade, PF 0.83.
   - It is negative after costs at every cost level.
   - The breakeven spread is +0.16, far below the 0.50 assumption.
   - SELL (−0.133) is much weaker than BUY (−0.016).
2. **Relative to B0 on VAL, no variant reaches z 2.6:**

   | Variant | ΔR | z |
   |---|---|---|
   | T1 | −19.5 | −1.58 |
   | T2 | +35.2 | +1.07 (expectancy −0.022 **worse**) |
   | T3 | +5.4 | +0.88 |
   | T4 | −6.5 | −0.31 |
   | T5 | +21.6 | +1.58 |

3. **T4's DEV improvement (z +3.0) reverses sign on VAL.**
4. **T3 and T5 are positive on both DEV and VAL.** T2 is positive in ΔR on both, but through fewer trades, not better trades on VAL.
5. **Every variant has negative net expectancy on VAL.**


---

## PART B — Registered DEV+VAL decision (research/23 §6 with z 2.6 from research/30 §0; research/34 §4)

**How it was produced.**
- Stage `devval` of the runner re-derived the DEV and VAL runs and **refused to proceed unless they were byte-identical** to the committed `DEV_metrics.csv` / `VAL_metrics.csv`. They were.
- It then pooled DEV+VAL as the union of the two segment runs (research/34 §4 #5) and applied the pre-registered rules from `xlab/analysis/rules.py` (unchanged since session 1).
- Written to `external_lab/results/decision_devval.json` and committed **before** OOS.

### B1. DEV+VAL pooled metrics

| Variant | Trades (B / S) | Net exp | Gross exp | Net ΣR | Gross ΣR | Net PF | Max DD R | Win % | Avg win / loss | Halves exp | SE | t |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B0 BASE CLOSE | 4060 (2142 / 1918) | −0.1566 | −0.0413 | −635.9 | −167.7 | 0.662 | 638.5 | 38.9 | +0.786 / −0.758 | −0.208 / −0.106 | 0.0144 | −10.91 |
| T1 TOUCH | 4234 (2218 / 2016) | −0.1636 | −0.0441 | −692.9 | −186.8 | 0.649 | 695.8 | 37.4 | +0.808 / −0.745 | −0.211 / −0.116 | 0.0142 | −11.56 |
| T2 REJ + CONT | 1727 (929 / 798) | −0.1476 | −0.0473 | −255.0 | −81.6 | 0.661 | 256.6 | 43.8 | +0.657 / −0.776 | −0.166 / −0.130 | 0.0208 | −7.10 |
| T3 ROLLOVER EXCL | 3936 (2069 / 1867) | −0.1535 | −0.0389 | −604.3 | −153.0 | 0.666 | 604.3 | 39.1 | +0.784 / −0.755 | −0.197 / −0.110 | 0.0145 | −10.55 |
| T4 TIME STOP | 4060 (2142 / 1918) | −0.1342 | −0.0189 | −544.9 | −76.7 | 0.598 | 547.3 | 34.5 | +0.580 / −0.510 | −0.162 / −0.106 | 0.0114 | −11.74 |
| T5 CALENDAR LEVELS | 4070 (2143 / 1927) | −0.1380 | −0.0221 | −561.5 | −89.9 | 0.700 | 570.4 | 39.5 | +0.815 / −0.759 | −0.190 / −0.086 | 0.0147 | −9.37 |

| Variant | ΔR vs B0 | Δ exp | SEΔ | zΔ | Introduced (n / ΣR) | Removed (n / ΣR) | Changed common (n / ΔR) | ΔR w/o best-5 diffs |
|---|---|---|---|---|---|---|---|---|
| T1 | −57.0 | −0.0070 | 20.7 | −2.76 | 342 / −80.6 | 168 / −23.6 | 0 / +0.0 | −77.4 |
| T2 | +380.9 | +0.0090 | 58.3 | +6.54 | 0 / +0.0 | 2333 / −607.2 | 1721 / −226.3 | +379.8 |
| T3 | +31.5 | +0.0031 | 10.2 | +3.10 | 0 / +0.0 | 124 / −31.5 | 0 / +0.0 | +31.5 |
| T4 | +91.0 | +0.0224 | 38.8 | +2.34 | 0 / +0.0 | 0 / +0.0 | 1802 / +91.0 | +82.8 |
| T5 | +74.4 | +0.0187 | 25.9 | +2.87 | 387 / +13.6 | 377 / −57.7 | 40 / +3.1 | +50.6 |

### B2. Cost stress (DEV+VAL)

| Variant | BASE 0.50/0.00 | STRESS 0.75/0.00 | HIGHER 1.00/0.10 |
|---|---|---|---|
| B0 | −0.1566 (ΣR −635.9, PF 0.662) | −0.2143 (ΣR −870.0, PF 0.570) | −0.3089 (ΣR −1254.3, PF 0.452) |
| T1 | −0.1636 (ΣR −692.9, PF 0.649); ΔR −57.0, z −2.76 | −0.2234 (ΣR −945.9, PF 0.557); ΔR −75.9, z −3.66 | −0.3221 (ΣR −1363.8, PF 0.439); ΔR −109.4, z −5.19 |
| T2 | −0.1476 (ΣR −255.0, PF 0.661); ΔR +380.9, z +6.54 | −0.1978 (ΣR −341.6, PF 0.574); ΔR +528.3, z +9.04 | −0.2792 (ΣR −482.1, PF 0.461); ΔR +772.2, z +12.98 |
| T3 | −0.1535 (ΣR −604.3, PF 0.666); ΔR +31.5, z +3.10 | −0.2109 (ΣR −830.0, PF 0.574); ΔR +40.0, z +3.91 | −0.3050 (ΣR −1200.4, PF 0.455); ΔR +53.9, z +5.18 |
| T4 | −0.1342 (ΣR −544.9, PF 0.598); ΔR +91.0, z +2.34 | −0.1919 (ΣR −779.0, PF 0.487); ΔR +91.0, z +2.34 | −0.2900 (ΣR −1177.6, PF 0.354); ΔR +76.7, z +1.94 |
| T5 | −0.1380 (ΣR −561.5, PF 0.700); ΔR +74.4, z +2.87 | −0.1959 (ΣR −797.3, PF 0.604); ΔR +72.7, z +2.79 | −0.2909 (ΣR −1183.8, PF 0.480); ΔR +70.5, z +2.66 |

### B3. The DEV-and-VAL clauses, checked in each segment SEPARATELY

A strong DEV result does not compensate for VAL.

| Variant | Rule 2: net exp DEV ≥ 0 | Rule 2: net exp VAL ≥ 0 | Rule 2: net exp DEV+VAL ≥ +0.05 | Rule 4: ΔR DEV > 0 | Rule 4: ΔR VAL > 0 | Rule 4: zΔ DEV+VAL ≥ 2.6 | REJECT clause: gross exp DEV+VAL > 0 |
|---|---|---|---|---|---|---|---|
| B0 | −0.1961 ✗ | −0.0686 ✗ | −0.1566 ✗ | — | — | — | −0.0413 ✗ REJECT |
| T1 | −0.2012 ✗ | −0.0803 ✗ | −0.1636 ✗ | −37.5 ✗ | −19.5 ✗ | −2.76 ✗ | −0.0441 ✗ REJECT |
| T2 | −0.1753 ✗ | −0.0905 ✗ | −0.1476 ✗ | +345.7 ✓ | +35.2 ✓ | +6.54 ✓ | −0.0473 ✗ REJECT |
| T3 | −0.1923 ✗ | −0.0666 ✗ | −0.1535 ✗ | +26.2 ✓ | +5.4 ✓ | +3.10 ✓ | −0.0389 ✗ REJECT |
| T4 | −0.1613 ✗ | −0.0738 ✗ | −0.1342 ✗ | +97.5 ✓ | −6.5 ✗ | +2.34 ✗ | −0.0189 ✗ REJECT |
| T5 | −0.1774 ✗ | −0.0509 ✗ | −0.1380 ✗ | +52.8 ✓ | +21.6 ✓ | +2.87 ✓ | −0.0221 ✗ REJECT |

### B4. Registered decision

| Variant | Registered DEV+VAL stage | REJECT reason(s) | Rules passed | Progress rules failed |
|---|---|---|---|---|
| **B0** | **REJECT** | CONTROL clause: gross expectancy <= 0 over DEV+VAL -> the base logic has no gross edge | 1 | 9 |
| **T1** | **REJECT** | dR vs B0 < 0 in DEV+VAL; gross expectancy <= 0 in DEV+VAL | 1 | 10 |
| **T2** | **REJECT** | gross expectancy <= 0 in DEV+VAL | 1, 4 | 9 |
| **T3** | **REJECT** | gross expectancy <= 0 in DEV+VAL | 1, 4, T3, T3 | 9 |
| **T4** | **REJECT** | gross expectancy <= 0 in DEV+VAL | 1 | 10 |
| **T5** | **REJECT** | gross expectancy <= 0 in DEV+VAL | 1, 4 | 9 |

- The full rule-by-rule table is in `decision_devval.json`.
- Rule 12 (fill model) is N/A (research/34 §4 #9).

**T1 live-default clause (research/30 §2).** TOUCH may remain the live default only if all three hold:
- ΔR(T1 − B0) ≥ 0 in DEV **and** VAL: actual −37.5 / −19.5 ✗;
- zΔ > −1.0: actual −2.76 ✗;
- net expectancy at spread 0.75 not worse than B0: actual −0.2234 vs −0.2143 ✗.

→ **`t1_live_touch_allowed = false`. The live default must be the 5M CLOSED-CANDLE REJECTION.**

**T3 extra clauses.** Net expectancy at 1.00 + 0.10 improves vs B0 ✓, and no side is worse by more than 1 SE ✓. It is still rejected by the gross-expectancy clause.

**Combination rule.** Not applicable. No variants are combined (research/30 §13).

**§12 descriptive-to-rule gate** (`DEVVAL_s12_gate_B0.csv`). **0 cells** meet ≥ 30 trades, |z| > 2 and the same sign in DEV and VAL. No bucket becomes a new test.

### B5. Reading (FACT / REGISTERED DECISION / HYPOTHESIS)

**FACT**
- B0 (the PHASE2 A+E logic) has **no gross edge** on 4 060 DEV+VAL trades:
  - gross −0.041 R / trade, net −0.157 R / trade, PF 0.66;
  - net-negative in DEV, in VAL, in both halves, on both sides, and at every cost level.
- T2, T3 and T5 improve on B0 in **both** DEV and VAL, and their pooled zΔ ≥ 2.6: T2 +6.54, T3 +3.10, T5 +2.87.
  - Each of them still has negative gross and net expectancy.
  - T2's gain is almost entirely from trading 57 % fewer signals.
- T4's improvement is DEV-only (VAL ΔR −6.5), pooled z +2.34 < 2.6.
- T1 is worse than B0 in DEV and VAL (pooled z −2.76).

**REGISTERED DECISION (locked here, before OOS)**
- **B0 REJECT** (CONTROL clause: no gross edge).
- **T1 REJECT.**
- **T2, T3, T4, T5 REJECT** (research/23 §6: gross expectancy ≤ 0 in DEV+VAL).
- None progresses to OOS confirmation.
- Under research/23 §6 a REJECT is final and OOS cannot change it. OOS is still run **once** (research/39), as the registered run order requires, to report the untouched-segment facts.

**HYPOTHESIS (for future, separately pre-registered work only; not acted on)**
- The relative effects of T3 (skip 16:30–18:29 NY signals) and T5 (calendar levels) are the same sign in DEV and VAL. They could matter on a base logic that has a gross edge; on this base they cannot make it tradeable.
