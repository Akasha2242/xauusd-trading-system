# 39 — OOS Results (segment 3 of 3; run ONCE)

**Status.**
- OOS was run **once**, after the registered DEV+VAL decision was committed (`8e74fa6`).
- The runner refuses OOS unless `decision_devval.json` is committed unmodified, and refuses any second OOS run.
- No variant, rule, threshold or segment was changed after OOS was seen.

| Item | Value |
|---|---|
| Window (signals) | 2025-05-04T00:00:00Z → 2026-08-31T00:00:00Z (exclusive), about 1.33 years, directly before the excluded reference month |
| Engine / costs | as research/37 (MID, frozen semantics, warm from 2020; spread 0.50, slip 0.00) |
| Files | `external_lab/results/research/OOS_*`, `oos_summary.json`, `results/final_decisions.{json,csv}` |

## 1. Main metrics

| Variant | Trades (B / S) | Net exp | Gross exp | Net ΣR | Gross ΣR | Net PF | Max DD R | Win % | Avg win / loss | Halves exp | SE | t |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B0 BASE CLOSE | 1500 (811 / 689) | −0.0692 | −0.0174 | −103.9 | −26.2 | 0.808 | 118.4 | 28.7 | +1.017 / −0.507 | −0.096 / −0.042 | 0.0224 | −3.10 |
| T1 TOUCH | 1602 (859 / 743) | −0.0696 | −0.0151 | −111.4 | −24.2 | 0.806 | 128.9 | 27.0 | +1.069 / −0.490 | −0.085 / −0.054 | 0.0218 | −3.19 |
| T2 REJ + CONT | 654 (373 / 281) | −0.0607 | −0.0169 | −39.7 | −11.0 | 0.829 | 50.7 | 37.0 | +0.797 / −0.565 | −0.046 / −0.075 | 0.0322 | −1.89 |
| T3 ROLLOVER EXCL | 1446 (777 / 669) | −0.0651 | −0.0142 | −94.2 | −20.5 | 0.818 | 108.7 | 28.9 | +1.011 / −0.503 | −0.080 / −0.051 | 0.0226 | −2.89 |
| T4 TIME STOP | 1500 (811 / 689) | −0.0571 | −0.0053 | −85.6 | −7.9 | 0.810 | 103.2 | 32.1 | +0.758 / −0.443 | −0.077 / −0.037 | 0.0201 | −2.84 |
| T5 CALENDAR LEVELS | 1512 (824 / 688) | −0.0696 | −0.0178 | −105.3 | −26.9 | 0.807 | 120.9 | 28.8 | +1.014 / −0.507 | −0.087 / −0.052 | 0.0222 | −3.13 |

## 2. Paired comparison vs B0 (OOS run)

| Variant | ΔR vs B0 | Δ exp | SEΔ | zΔ | Introduced (n / ΣR) | Removed (n / ΣR) | Changed common (n / ΔR) | ΔR w/o best-5 diffs |
|---|---|---|---|---|---|---|---|---|
| T1 | −7.6 | −0.0003 | 14.9 | −0.51 | 200 / −14.2 | 98 / −6.6 | 0 / +0.0 | −27.6 |
| T2 | +64.1 | +0.0085 | 33.5 | +1.91 | 0 / +0.0 | 846 / −176.2 | 654 / −112.0 | +62.9 |
| T3 | +9.7 | +0.0041 | 6.4 | +1.52 | 0 / +0.0 | 54 / −9.7 | 0 / +0.0 | +9.7 |
| T4 | +18.2 | +0.0121 | 16.0 | +1.14 | 0 / +0.0 | 0 / +0.0 | 340 / +18.2 | +9.3 |
| T5 | −1.4 | −0.0004 | 10.0 | −0.14 | 71 / −7.0 | 59 / −8.3 | 4 / −2.7 | −11.8 |

- **T2:** removes 846 of 1500 B0 signals (56.4 %), which had -176.2 R net in B0.
- **T4:** 340 TIME exits, net -8.0 R. B0 earned -26.2 R on the same trades.
- **T5:**
  - adoptions {'PDH': 303, 'PWH': 48, 'PDL': 299, 'ASH': 304, 'PWL': 58, 'ASL': 304};
  - breakouts {'PIV': 3726, 'MEM': 373, 'PDL': 21, 'ASH': 50, 'ASL': 34, 'PDH': 34, 'PWL': 1, 'PWH': 2};
  - trades by origin {PIV: 1319 / -98.1 R, ASH: 19 / -2.6 R, MEM: 137 / -3.4 R, PWL: 1 / -0.4 R, PDH: 14 / -0.6 R, ASL: 17 / +1.6 R, PDL: 5 / -1.7 R}.

## 3. Sides, best-5, ambiguity

| Variant | BUY n / exp (SE) | SELL n / exp (SE) | Exp w/o best 5 | AMBIG (n / upper-bound exp) |
|---|---|---|---|---|
| B0 | 811 / −0.0697 (0.0286) | 689 / −0.0686 (0.0352) | −0.0878 | 2 / −0.0673 |
| T1 | 859 / −0.0733 (0.0281) | 743 / −0.0652 (0.0340) | −0.0879 | 2 / −0.0674 |
| T2 | 373 / −0.0960 (0.0395) | 281 / −0.0139 (0.0535) | −0.0919 | 1 / −0.0590 |
| T3 | 777 / −0.0657 (0.0291) | 669 / −0.0645 (0.0351) | −0.0833 | 2 / −0.0631 |
| T4 | 811 / −0.0644 (0.0252) | 689 / −0.0485 (0.0322) | −0.0756 | 2 / −0.0551 |
| T5 | 824 / −0.0659 (0.0285) | 688 / −0.0741 (0.0350) | −0.0880 | 2 / −0.0677 |

## 4. Cost stress

| Variant | BASE 0.50/0.00 | STRESS 0.75/0.00 | HIGHER 1.00/0.10 |
|---|---|---|---|
| B0 | −0.0692 (ΣR −103.9, PF 0.808) | −0.0951 (ΣR −142.7, PF 0.749) | −0.1387 (ΣR −208.0, PF 0.664) |
| T1 | −0.0696 (ΣR −111.4, PF 0.806); ΔR −7.6, z −0.51 | −0.0968 (ΣR −155.0, PF 0.744); ΔR −12.3, z −0.83 | −0.1428 (ΣR −228.8, PF 0.655); ΔR −20.8, z −1.38 |
| T2 | −0.0607 (ΣR −39.7, PF 0.829); ΔR +64.1, z +1.91 | −0.0827 (ΣR −54.1, PF 0.776); ΔR +88.6, z +2.64 | −0.1189 (ΣR −77.7, PF 0.699); ΔR +130.3, z +3.86 |
| T3 | −0.0651 (ΣR −94.2, PF 0.818); ΔR +9.7, z +1.52 | −0.0906 (ΣR −131.0, PF 0.758); ΔR +11.7, z +1.83 | −0.1334 (ΣR −193.0, PF 0.673); ΔR +15.1, z +2.35 |
| T4 | −0.0571 (ΣR −85.6, PF 0.810); ΔR +18.2, z +1.14 | −0.0830 (ΣR −124.5, PF 0.739); ΔR +18.2, z +1.14 | −0.1272 (ΣR −190.8, PF 0.638); ΔR +17.3, z +1.07 |
| T5 | −0.0696 (ΣR −105.3, PF 0.807); ΔR −1.4, z −0.14 | −0.0956 (ΣR −144.5, PF 0.748); ΔR −1.8, z −0.18 | −0.1392 (ΣR −210.4, PF 0.663); ΔR −2.4, z −0.24 |

| Variant | Avg cost / trade (R) | Net exp @0.75 | Net exp @1.00+0.10 | Breakeven spread |
|---|---|---|---|---|
| B0 | 0.0518 | −0.0951 | −0.1387 | −0.168 |
| T1 | 0.0544 | −0.0968 | −0.1428 | −0.139 |
| T2 | 0.0438 | −0.0827 | −0.1189 | −0.193 |
| T3 | 0.0510 | −0.0906 | −0.1334 | −0.139 |
| T4 | 0.0518 | −0.0830 | −0.1272 | −0.051 |
| T5 | 0.0519 | −0.0956 | −0.1392 | −0.171 |

## 5. Engine lock-ups (descriptive)

- 0 of 94002 OOS bars (0.0 %) were held by no-plan RTCs, in 0 episodes.
- The share falls from 11.2 % (DEV) to 0.5 % (VAL) to 0 % (OOS), as gold's price level and ATR rose relative to the fixed-USD engine distances.

## 6. OOS confirmation checks (research/23 §6; applied mechanically, with no effect on a REJECT)

| Variant | DEV+VAL stage | >= 100 trades | net exp >= 0 | net PF >= 1.0 | dR vs B0 >= 0 | neither side < -0.10 | net exp at spread 0.75 >= 0 | Final |
|---|---|---|---|---|---|---|---|---|
| B0 | REJECT | ✓ | ✗ | ✗ | ✓ | ✓ | ✗ | **REJECT** |
| T1 | REJECT | ✓ | ✗ | ✗ | ✗ | ✓ | ✗ | **REJECT** |
| T2 | REJECT | ✓ | ✗ | ✗ | ✓ | ✓ | ✗ | **REJECT** |
| T3 | REJECT | ✓ | ✗ | ✗ | ✓ | ✓ | ✗ | **REJECT** |
| T4 | REJECT | ✓ | ✗ | ✗ | ✓ | ✓ | ✗ | **REJECT** |
| T5 | REJECT | ✓ | ✗ | ✗ | ✗ | ✓ | ✗ | **REJECT** |

## 7. Walk-away (B0, descriptive)

| Exit | n (done) | WA1 | WA3 | WA6 | WA12 | Post MFE12 | Post MAE12 | Target later % | Stop later % |
|---|---|---|---|---|---|---|---|---|---|
| TARGET | 433 (433) | +0.036 | +0.052 | +0.032 | +0.132 | 0.969 | 0.770 | — | 24.9 |
| STOP | 77 (77) | +0.004 | −0.105 | −0.094 | −0.281 | 1.055 | 1.529 | 20.8 | — |
| THESIS | 988 (988) | +0.035 | +0.030 | +0.028 | +0.039 | 0.782 | 0.728 | 32.4 | — |
| AMBIGUOUS | 2 (2) | −1.026 | −0.610 | −0.849 | −1.954 | 2.073 | 2.783 | 100.0 | — |
| ALL | 1500 (1500) | +0.032 | +0.029 | +0.022 | +0.046 | 0.852 | 0.784 | 50.3 | 57.3 |

## 8. D1–D5 buckets (B0, ALL; descriptive)

| Dimension | Bucket | n | Net exp | SE | z vs segment | ΣR |
|---|---|---|---|---|---|---|
| D1 SESSION (NY, signal bar) | ROLLOVER 16:30-18:29 | 54 | −0.1790 | 0.1443 | −0.76 | −9.7 |
| D1 SESSION (NY, signal bar) | ASIA 20:00-23:59 | 275 | −0.0894 | 0.0434 | −0.46 | −24.6 |
| D1 SESSION (NY, signal bar) | LONDON 02:00-04:59 | 205 | −0.1684 | 0.0503 | −1.97 | −34.5 |
| D1 SESSION (NY, signal bar) | NEW YORK 07:00-09:59 | 208 | −0.0897 | 0.0569 | −0.36 | −18.7 |
| D1 SESSION (NY, signal bar) | LONDON CLOSE 10:00-11:59 | 135 | −0.0240 | 0.0545 | +0.83 | −3.2 |
| D1 SESSION (NY, signal bar) | OTHER | 623 | −0.0211 | 0.0399 | +1.20 | −13.2 |
| D2 RANGE/ATR (breakout) | < 0.75 | 148 | −0.0987 | 0.0777 | −0.38 | −14.6 |
| D2 RANGE/ATR (breakout) | 0.75-1.25 | 537 | −0.0613 | 0.0363 | +0.22 | −32.9 |
| D2 RANGE/ATR (breakout) | > 1.25 | 815 | −0.0691 | 0.0304 | +0.00 | −56.3 |
| D2 BODY/RANGE | < 0.5 | 253 | −0.0309 | 0.0536 | +0.72 | −7.8 |
| D2 BODY/RANGE | >= 0.5 | 1246 | −0.0765 | 0.0246 | −0.29 | −95.3 |
| D2 BODY/RANGE | n/a | 1 | −0.7597 | — | — | −0.8 |
| D2 CLOSE LOCATION | < 0.7 | 312 | −0.0938 | 0.0481 | −0.51 | −29.3 |
| D2 CLOSE LOCATION | >= 0.7 | 1187 | −0.0622 | 0.0253 | +0.28 | −73.8 |
| D2 CLOSE LOCATION | n/a | 1 | −0.7597 | — | — | −0.8 |
| D2 CLOSE BEYOND TRIGGER/ATR | < 0.25 | 549 | −0.0562 | 0.0363 | +0.36 | −30.8 |
| D2 CLOSE BEYOND TRIGGER/ATR | 0.25-0.5 | 404 | −0.0953 | 0.0375 | −0.70 | −38.5 |
| D2 CLOSE BEYOND TRIGGER/ATR | > 0.5 | 547 | −0.0631 | 0.0408 | +0.15 | −34.5 |
| D2 3-CANDLE GAP | yes | 593 | −0.0262 | 0.0364 | +1.18 | −15.5 |
| D2 3-CANDLE GAP | no | 907 | −0.0974 | 0.0283 | −0.99 | −88.3 |
| D3 12-BAR RANGE/ATR (compression) | < 2.0 | 81 | +0.0804 | 0.1380 | +1.08 | +6.5 |
| D3 12-BAR RANGE/ATR (compression) | 2.0-3.5 | 967 | −0.0908 | 0.0284 | −0.76 | −87.8 |
| D3 12-BAR RANGE/ATR (compression) | > 3.5 | 452 | −0.0500 | 0.0346 | +0.56 | −22.6 |
| D3 ATR / 1-DAY AVG (breakout) | < 0.8 | 444 | −0.1053 | 0.0475 | −0.76 | −46.7 |
| D3 ATR / 1-DAY AVG (breakout) | 0.8-1.25 | 762 | −0.0522 | 0.0298 | +0.57 | −39.7 |
| D3 ATR / 1-DAY AVG (breakout) | > 1.25 | 294 | −0.0591 | 0.0438 | +0.23 | −17.4 |
| D5 1H vs TRADE | aligned | 456 | −0.0807 | 0.0392 | −0.29 | −36.8 |
| D5 1H vs TRADE | neutral | 630 | −0.0615 | 0.0340 | +0.23 | −38.7 |
| D5 1H vs TRADE | against | 414 | −0.0684 | 0.0450 | +0.02 | −28.3 |
| D5 15M vs TRADE | aligned | 471 | −0.1227 | 0.0372 | −1.44 | −57.8 |
| D5 15M vs TRADE | neutral | 585 | −0.0583 | 0.0375 | +0.29 | −34.1 |
| D5 15M vs TRADE | against | 444 | −0.0268 | 0.0412 | +1.03 | −11.9 |
| D5 5M STRUCTURE vs TRADE | aligned | 605 | −0.0804 | 0.0355 | −0.31 | −48.6 |
| D5 5M STRUCTURE vs TRADE | neutral | 603 | −0.0660 | 0.0375 | +0.09 | −39.8 |
| D5 5M STRUCTURE vs TRADE | against | 292 | −0.0528 | 0.0423 | +0.39 | −15.4 |
| D5 VOLATILITY (signal bar) | LOW < 0.8 | 424 | −0.1104 | 0.0490 | −0.84 | −46.8 |
| D5 VOLATILITY (signal bar) | NORMAL 0.8-1.25 | 764 | −0.0557 | 0.0300 | +0.45 | −42.5 |
| D5 VOLATILITY (signal bar) | HIGH > 1.25 | 312 | −0.0464 | 0.0413 | +0.55 | −14.5 |
| D5 SIDE | BUY | 811 | −0.0697 | 0.0286 | −0.02 | −56.6 |
| D5 SIDE | SELL | 689 | −0.0686 | 0.0352 | +0.02 | −47.3 |
| TRADE ORIGIN | PIVOT | 1359 | −0.0723 | 0.0237 | −0.13 | −98.2 |
| TRADE ORIGIN | MEMORY | 141 | −0.0398 | 0.0658 | +0.45 | −5.6 |

## 9. FACT summary (OOS)

1. **B0 has no gross edge on the untouched OOS either:**
   - gross −0.017 R / trade, net −0.069 R / trade, PF 0.81, t ≈ −3.1;
   - avg cost 0.052 R / trade;
   - negative on both sides, both halves, and at every cost level.
2. **Every variant is net- and gross-negative on OOS.** None meets net expectancy ≥ 0, PF ≥ 1.0, or net ≥ 0 at spread 0.75.
3. **Relative to B0:**

   | Variant | ΔR | z |
   |---|---|---|
   | T1 | −7.6 | −0.51 |
   | T2 | +64.1 | +1.91 (fewer trades) |
   | T3 | +9.7 | +1.52 |
   | T4 | +18.2 | +1.14 |
   | T5 | −1.4 | −0.14 |

   - T5's DEV and VAL relative gain does **not** hold on OOS.
   - T3's ΔR is positive in all three segments (+26.2 / +5.4 / +9.7 R). It is a small effect and does not pass rule 4 on OOS (OOS has no rule 4). Its own expectancy stays negative.
4. **Final classification (research/40):** all six REJECT. Nothing progressed from DEV+VAL, and OOS shows no absolute edge for any variant.
