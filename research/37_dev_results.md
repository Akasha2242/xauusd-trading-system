# 37 — DEV Results (segment 1 of 3)

**Status.** FACTS only.
- DEV was run **alone**, after the parity gate (research/36) and after the segment lock (`81ebf8a`).
- Nothing has been seen from VAL or OOS.
- No PASS / HOLD / REJECT is taken on DEV alone. The registered decision needs DEV **and** VAL (research/38).

| Item | Value |
|---|---|
| Window (signals) | 2020-01-05T23:00:00Z → 2023-12-31T00:00:00Z (exclusive), about 3.98 years |
| Engine | MID feed, tie rule L-strict / R-non-strict, warm from the dataset start 2020-01-01 23:00 UTC |
| Costs | spread 0.50, slippage 0.00 (primary); stress rows below |
| Files | `external_lab/results/research/DEV_*` (metrics, cost stress, summary, traces, buckets, walk-away) |

## 1. Main metrics (net R ledger; win rate descriptive only)

| Variant | Trades (B / S) | Net exp | Gross exp | Net ΣR | Gross ΣR | Net PF | Max DD R | Win % | Avg win / loss | Halves exp | SE | t |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B0 BASE CLOSE | 2804 (1450 / 1354) | −0.1961 | −0.0743 | −549.7 | −208.3 | 0.597 | 549.9 | 38.4 | +0.758 / −0.790 | −0.230 / −0.162 | 0.0171 | −11.45 |
| T1 TOUCH | 2919 (1498 / 1421) | −0.2012 | −0.0754 | −587.2 | −220.1 | 0.589 | 587.4 | 37.0 | +0.779 / −0.776 | −0.236 / −0.166 | 0.0169 | −11.88 |
| T2 REJ + CONT | 1164 (602 / 562) | −0.1753 | −0.0685 | −204.0 | −79.7 | 0.615 | 204.0 | 43.2 | +0.648 / −0.801 | −0.206 / −0.144 | 0.0257 | −6.81 |
| T3 ROLLOVER EXCL | 2723 (1402 / 1321) | −0.1923 | −0.0712 | −523.6 | −194.0 | 0.603 | 523.7 | 38.5 | +0.759 / −0.787 | −0.228 / −0.157 | 0.0174 | −11.05 |
| T4 TIME STOP | 2804 (1450 / 1354) | −0.1613 | −0.0395 | −452.2 | −110.8 | 0.535 | 452.3 | 32.9 | +0.563 / −0.517 | −0.185 / −0.138 | 0.0135 | −11.92 |
| T5 CALENDAR LEVELS | 2801 (1438 / 1363) | −0.1774 | −0.0553 | −496.9 | −154.8 | 0.633 | 498.8 | 38.8 | +0.788 / −0.789 | −0.214 / −0.140 | 0.0176 | −10.10 |

## 2. Paired comparison vs B0 (same run; SEΔ = SD(B0) × √(introduced + removed + changed); z threshold 2.6)

| Variant | ΔR vs B0 | Δ exp | SEΔ | zΔ | Introduced (n / ΣR) | Removed (n / ΣR) | Changed common (n / ΔR) | ΔR w/o best-5 diffs |
|---|---|---|---|---|---|---|---|---|
| T1 | −37.5 | −0.0051 | 16.5 | −2.27 | 224 / −54.1 | 109 / −16.6 | 0 / +0.0 | −57.9 |
| T2 | +345.7 | +0.0208 | 48.0 | +7.21 | 0 / +0.0 | 1640 / −488.9 | 1159 / −143.2 | +344.6 |
| T3 | +26.2 | +0.0038 | 8.2 | +3.21 | 0 / +0.0 | 81 / −26.2 | 0 / +0.0 | +26.2 |
| T4 | +97.5 | +0.0348 | 32.6 | +2.99 | 0 / +0.0 | 0 / +0.0 | 1293 / +97.5 | +89.5 |
| T5 | +52.8 | +0.0186 | 22.0 | +2.40 | 278 / +2.2 | 281 / −45.1 | 27 / +5.5 | +32.3 |

- B0 has no paired score against itself (research/34 §4 #10).
- **T2:** removes 1640 of 2804 B0 signals (58.5 %). Those signals had -488.9 R net in B0.
- **T4:** 1293 TIME exits, net -259.7 R. B0 earned -357.2 R on the same trades. There are no knock-on trades (every T4 trade has a B0 counterpart).
- **T5:**
  - adoptions {'PDL': 618, 'ASL': 716, 'ASH': 729, 'PDH': 641, 'PWH': 127, 'PWL': 145};
  - breakouts {'PIV': 6242, 'ASL': 150, 'MEM': 550, 'PDH': 94, 'ASH': 171, 'PDL': 67, 'PWL': 5, 'PWH': 6};
  - trades by origin {PIV: 2398 / -459.5 R, ASL: 65 / +6.5 R, MEM: 192 / -32.3 R, PDH: 40 / -14.4 R, ASH: 71 / +5.1 R, PDL: 27 / -2.3 R, PWH: 5 / +0.3 R, PWL: 3 / -0.2 R}.

## 3. Sides, best-5, ambiguity

| Variant | BUY n / exp (SE) | SELL n / exp (SE) | Exp w/o best 5 | AMBIG (n / upper-bound exp) |
|---|---|---|---|---|
| B0 | 1450 / −0.2026 (0.0235) | 1354 / −0.1891 (0.0250) | −0.2066 | 1 / −0.1951 |
| T1 | 1498 / −0.2075 (0.0231) | 1421 / −0.1945 (0.0248) | −0.2119 | 1 / −0.2003 |
| T2 | 602 / −0.1729 (0.0364) | 562 / −0.1778 (0.0364) | −0.1948 | 0 / −0.1753 |
| T3 | 1402 / −0.2035 (0.0239) | 1321 / −0.1804 (0.0254) | −0.2032 | 1 / −0.1913 |
| T4 | 1450 / −0.1763 (0.0183) | 1354 / −0.1452 (0.0200) | −0.1713 | 1 / −0.1603 |
| T5 | 1438 / −0.1766 (0.0247) | 1363 / −0.1783 (0.0250) | −0.1885 | 1 / −0.1765 |

## 4. Cost stress (same trades; net R recomputed per trade from its own 1R)

| Variant | BASE 0.50/0.00 | STRESS 0.75/0.00 | HIGHER 1.00/0.10 |
|---|---|---|---|
| B0 | −0.1961 (ΣR −549.7, PF 0.597) | −0.2569 (ΣR −720.5, PF 0.511) | −0.3571 (ΣR −1001.4, PF 0.400) |
| T1 | −0.2012 (ΣR −587.2, PF 0.589); ΔR −37.5, z −2.27 | −0.2641 (ΣR −770.8, PF 0.502); ΔR −50.3, z −3.03 | −0.3681 (ΣR −1074.4, PF 0.391); ΔR −73.0, z −4.31 |
| T2 | −0.1753 (ΣR −204.0, PF 0.615); ΔR +345.7, z +7.21 | −0.2287 (ΣR −266.2, PF 0.530); ΔR +454.3, z +9.43 | −0.3154 (ΣR −367.1, PF 0.421); ΔR +634.3, z +12.92 |
| T3 | −0.1923 (ΣR −523.6, PF 0.603); ΔR +26.2, z +3.21 | −0.2528 (ΣR −688.4, PF 0.516); ΔR +32.1, z +3.92 | −0.3524 (ΣR −959.5, PF 0.405); ΔR +41.9, z +5.02 |
| T4 | −0.1613 (ΣR −452.2, PF 0.535); ΔR +97.5, z +2.99 | −0.2222 (ΣR −623.0, PF 0.430); ΔR +97.5, z +2.98 | −0.3261 (ΣR −914.3, PF 0.308); ΔR +87.1, z +2.61 |
| T5 | −0.1774 (ΣR −496.9, PF 0.633); ΔR +52.8, z +2.40 | −0.2385 (ΣR −668.0, PF 0.542); ΔR +52.5, z +2.38 | −0.3389 (ΣR −949.2, PF 0.426); ΔR +52.2, z +2.33 |

| Variant | Avg cost / trade (R) | Net exp @0.75 | Net exp @1.00+0.10 | Breakeven spread |
|---|---|---|---|---|
| B0 | 0.1218 | −0.2569 | −0.3571 | −0.305 |
| T1 | 0.1258 | −0.2641 | −0.3681 | −0.300 |
| T2 | 0.1068 | −0.2287 | −0.3154 | −0.321 |
| T3 | 0.1210 | −0.2528 | −0.3524 | −0.294 |
| T4 | 0.1218 | −0.2222 | −0.3261 | −0.162 |
| T5 | 0.1222 | −0.2385 | −0.3389 | −0.226 |

## 5. Engine lock-ups (no-plan RTC holds, research/36 §6; descriptive)

- 31614 of 282901 DEV bars (**11.2 %**) had engine eB holding an RTC-confirmed setup without a valid plan.
- 75 episodes. Longest: 2020-01-02 11:40 → 2020-03-13 16:30 (13994 bars); 2023-09-26 02:25 → 2023-10-13 14:40 (3736 bars); 2022-09-14 18:15 → 2022-10-03 19:40 (3606 bars).
- No signals can occur during these holds. This is part of the frozen engine and is not corrected.

## 6. Each rule condition on DEV alone (descriptive; the registered rules combine DEV, VAL and DEV+VAL; research/38)

| Variant | net_exp >= 0 | net_exp >= +0.05 | net PF >= 1.10 | gross_exp > 0 | gross >= 2 x cost | cost stress (0.75 >= 0, 1.00+0.10 >= -0.02, BE >= 0.80) | total net >= 2 x DD | halves >= 0 | exp w/o best 5 >= 0 | sides >= -0.05 and >= 30 % |
|---|---|---|---|---|---|---|---|---|---|---|
| B0 | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| T1 | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| T2 | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| T3 | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| T4 | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| T5 | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |

## 7. Walk-away (B0, descriptive)

| Exit | n (done) | WA1 | WA3 | WA6 | WA12 | Post MFE12 | Post MAE12 | Target later % | Stop later % |
|---|---|---|---|---|---|---|---|---|---|
| TARGET | 1104 (1104) | +0.027 | +0.049 | +0.049 | +0.057 | 0.769 | 0.656 | — | 26.1 |
| STOP | 404 (404) | +0.007 | −0.017 | −0.032 | −0.042 | 1.043 | 1.092 | 22.3 | — |
| THESIS | 1295 (1295) | +0.016 | +0.021 | +0.043 | +0.040 | 0.616 | 0.570 | 22.7 | — |
| AMBIGUOUS | 1 (1) | +0.352 | −0.377 | −0.166 | −1.828 | 1.200 | 1.842 | 0.0 | — |
| ALL | 2804 (2804) | +0.019 | +0.027 | +0.035 | +0.034 | 0.738 | 0.680 | 51.3 | 54.9 |

## 8. D1–D5 buckets (B0, ALL; descriptive; z = difference from the DEV mean in SE units)

| Dimension | Bucket | n | Net exp | SE | z vs segment | ΣR |
|---|---|---|---|---|---|---|
| D1 SESSION (NY, signal bar) | ROLLOVER 16:30-18:29 | 81 | −0.3232 | 0.0975 | −1.30 | −26.2 |
| D1 SESSION (NY, signal bar) | ASIA 20:00-23:59 | 444 | −0.2611 | 0.0437 | −1.49 | −115.9 |
| D1 SESSION (NY, signal bar) | LONDON 02:00-04:59 | 441 | −0.2139 | 0.0457 | −0.39 | −94.3 |
| D1 SESSION (NY, signal bar) | NEW YORK 07:00-09:59 | 465 | −0.1383 | 0.0397 | +1.45 | −64.3 |
| D1 SESSION (NY, signal bar) | LONDON CLOSE 10:00-11:59 | 330 | −0.0873 | 0.0382 | +2.85 | −28.8 |
| D1 SESSION (NY, signal bar) | OTHER | 1043 | −0.2111 | 0.0296 | −0.51 | −220.2 |
| D2 RANGE/ATR (breakout) | < 0.75 | 254 | −0.2111 | 0.0575 | −0.26 | −53.6 |
| D2 RANGE/ATR (breakout) | 0.75-1.25 | 862 | −0.1961 | 0.0300 | −0.00 | −169.0 |
| D2 RANGE/ATR (breakout) | > 1.25 | 1688 | −0.1938 | 0.0223 | +0.10 | −327.1 |
| D2 BODY/RANGE | < 0.5 | 463 | −0.1769 | 0.0416 | +0.46 | −81.9 |
| D2 BODY/RANGE | >= 0.5 | 2341 | −0.1998 | 0.0188 | −0.20 | −467.8 |
| D2 CLOSE LOCATION | < 0.7 | 543 | −0.1896 | 0.0374 | +0.17 | −102.9 |
| D2 CLOSE LOCATION | >= 0.7 | 2261 | −0.1976 | 0.0192 | −0.08 | −446.8 |
| D2 CLOSE BEYOND TRIGGER/ATR | < 0.25 | 981 | −0.1840 | 0.0275 | +0.44 | −180.5 |
| D2 CLOSE BEYOND TRIGGER/ATR | 0.25-0.5 | 689 | −0.2003 | 0.0382 | −0.11 | −138.0 |
| D2 CLOSE BEYOND TRIGGER/ATR | > 0.5 | 1134 | −0.2040 | 0.0263 | −0.30 | −231.3 |
| D2 3-CANDLE GAP | yes | 1169 | −0.1869 | 0.0272 | +0.33 | −218.5 |
| D2 3-CANDLE GAP | no | 1635 | −0.2026 | 0.0220 | −0.30 | −331.2 |
| D3 12-BAR RANGE/ATR (compression) | < 2.0 | 94 | −0.5419 | 0.0903 | −3.83 | −50.9 |
| D3 12-BAR RANGE/ATR (compression) | 2.0-3.5 | 1652 | −0.1879 | 0.0234 | +0.35 | −310.4 |
| D3 12-BAR RANGE/ATR (compression) | > 3.5 | 1058 | −0.1781 | 0.0256 | +0.70 | −188.4 |
| D3 ATR / 1-DAY AVG (breakout) | < 0.8 | 861 | −0.2715 | 0.0359 | −2.10 | −233.8 |
| D3 ATR / 1-DAY AVG (breakout) | 0.8-1.25 | 1193 | −0.1918 | 0.0254 | +0.17 | −228.8 |
| D3 ATR / 1-DAY AVG (breakout) | > 1.25 | 750 | −0.1162 | 0.0274 | +2.91 | −87.1 |
| D5 1H vs TRADE | aligned | 814 | −0.2020 | 0.0278 | −0.21 | −164.4 |
| D5 1H vs TRADE | neutral | 1212 | −0.1633 | 0.0281 | +1.17 | −197.9 |
| D5 1H vs TRADE | against | 778 | −0.2409 | 0.0324 | −1.39 | −187.5 |
| D5 15M vs TRADE | aligned | 901 | −0.2086 | 0.0306 | −0.41 | −188.0 |
| D5 15M vs TRADE | neutral | 1165 | −0.2130 | 0.0260 | −0.65 | −248.2 |
| D5 15M vs TRADE | against | 738 | −0.1540 | 0.0340 | +1.24 | −113.6 |
| D5 5M STRUCTURE vs TRADE | aligned | 1220 | −0.2476 | 0.0268 | −1.92 | −302.1 |
| D5 5M STRUCTURE vs TRADE | neutral | 1075 | −0.1536 | 0.0270 | +1.57 | −165.2 |
| D5 5M STRUCTURE vs TRADE | against | 509 | −0.1621 | 0.0388 | +0.87 | −82.5 |
| D5 VOLATILITY (signal bar) | LOW < 0.8 | 777 | −0.2826 | 0.0373 | −2.32 | −219.6 |
| D5 VOLATILITY (signal bar) | NORMAL 0.8-1.25 | 1235 | −0.1980 | 0.0257 | −0.08 | −244.6 |
| D5 VOLATILITY (signal bar) | HIGH > 1.25 | 792 | −0.1080 | 0.0267 | +3.30 | −85.6 |
| D5 SIDE | BUY | 1450 | −0.2026 | 0.0235 | −0.28 | −293.7 |
| D5 SIDE | SELL | 1354 | −0.1891 | 0.0250 | +0.28 | −256.0 |
| TRADE ORIGIN | PIVOT | 2591 | −0.1994 | 0.0181 | −0.19 | −516.7 |
| TRADE ORIGIN | MEMORY | 213 | −0.1553 | 0.0493 | +0.83 | −33.1 |

- About 60 cells are inspected, so about 3 are expected to exceed |z| = 2 by chance.
- The §12 gate needs ≥ 30 trades and |z| > 2 with the same sign in **both** DEV and VAL, and applies only to a **new, separately counted** test. It is evaluated in research/38.
- No bucket is used as a filter.

## 9. FACT summary

1. **B0 on DEV is strongly negative before and after costs:**
   - net −0.196 R / trade, gross −0.074 R / trade, PF 0.60, t ≈ −11;
   - the same sign in both halves and on both sides;
   - negative under every cost assumption. The breakeven spread is negative, so B0 loses even at zero spread.
2. **Average cost is 0.122 R / trade on DEV** (0.045 R on the 2026 parity month). This is the recorded limitation (research/34 §4): fixed-USD inputs and a 0.50 spread against lower 2020–2023 gold prices and smaller stops. It is reported and **not** corrected.
3. **Relative to B0 on DEV:**
   - T2 (z +7.2), T3 (+3.2) and T4 (+3.0) are above the 2.6 threshold;
   - T5 is at +2.4, T1 at −2.3.
   - **Every variant has negative net and gross expectancy.** The registered absolute rules (research/23 §6 rule 2 and the gross-expectancy REJECT clause) are evaluated on DEV+VAL in research/38.
4. T2's improvement is mostly **fewer trades**: it removes 58 % of B0's signals, a net −489 R subset. Its own expectancy is still −0.175 R.
