"""Cycle 6 Stage 2: cost-to-risk by execution timeframe (5M / 15M / 30M / 1H, plus 4H for reference).

For every bar: ATR(14); structural stop distance = close - latest CONFIRMED pivot low (3/3, same TF) below the
close (long side; the short side mirrors it); a 1.5 x ATR stop. Costs in R = cost / stop distance for
BASE 0.50, STRESS 0.75, HIGH 1.00 + 2 x 0.10 (market entry + market exit), and the actual OANDA ask-bid.
Descriptive only: no trade outcome is computed. Data 2020-01 .. 2026-09 (previously exposed)."""
import json
import math

from ..config import fmt_utc, results_dir
from ..pine import ta
from .data import load


def q(xs, p):
    xs = sorted(x for x in xs if x == x and not math.isinf(x))
    return xs[min(len(xs) - 1, int(p * len(xs)))] if xs else float("nan")


def main():
    D = load()
    out = {}
    for tf in ("5M", "15M", "30M", "1H", "4H"):
        b = D.tf[tf]
        pl = ta.pivotlow(b.low, 3, 3)
        ph = ta.pivothigh(b.high, 3, 3)
        last_l = last_h = float("nan")
        rows = []
        for i in range(b.n):
            if pl[i] == pl[i]:
                last_l = pl[i]
            if ph[i] == ph[i]:
                last_h = ph[i]
            a = b.atr[i]
            if not (a == a and a > 0):
                continue
            sl = b.close[i] - last_l if (last_l == last_l and last_l < b.close[i]) else float("nan")
            ss = last_h - b.close[i] if (last_h == last_h and last_h > b.close[i]) else float("nan")
            rows.append((fmt_utc(b.time[i])[:4], a, sl, ss, b.close[i], b.spread_open[i]))
        res = {"bars": b.n, "first": fmt_utc(b.time[0]), "last": fmt_utc(b.time[-1]), "by_year": {}}
        for y in sorted({r[0] for r in rows}) + ["ALL"]:
            R = [r for r in rows if y == "ALL" or r[0] == y]
            st = [x for r in R for x in (r[2], r[3]) if x == x]
            atr = [r[1] for r in R]
            s15 = [1.5 * a for a in atr]
            rs = [r[5] for r in R]
            res["by_year"][y] = {
                "atr_median": q(atr, .5), "atr_p25": q(atr, .25), "atr_p75": q(atr, .75),
                "atr_pct_of_price": 100 * q([r[1] / r[4] for r in R], .5),
                "struct_stop_median": q(st, .5), "struct_stop_p25": q(st, .25),
                "struct_stop_in_atr_median": q([x / r[1] for r in R for x in (r[2], r[3]) if x == x], .5),
                "base_R_struct_median": q([0.50 / x for x in st], .5), "stress_R_struct_median": q([0.75 / x for x in st], .5),
                "high_R_struct_median": q([1.20 / x for x in st], .5), "base_R_struct_p75": q([0.50 / x for x in st], .75),
                "base_R_1p5atr_median": q([0.50 / x for x in s15], .5), "stress_R_1p5atr_median": q([0.75 / x for x in s15], .5),
                "high_R_1p5atr_median": q([1.20 / x for x in s15], .5),
                "real_spread_median": q(rs, .5), "real_R_1p5atr_median": q([r[5] / (1.5 * r[1]) for r in R], .5),
                "spread_pct_of_struct_stop_median": 100 * q([0.50 / x for x in st], .5),
            }
        out[tf] = res
        a = res["by_year"]["ALL"]
        print(f"{tf:4s} bars={b.n:6d} ATR med {a['atr_median']:.2f}  struct stop med {a['struct_stop_median']:.2f} "
              f"({a['struct_stop_in_atr_median']:.2f} ATR)  0.50 in R: struct {a['base_R_struct_median']:.3f} "
              f"1.5ATR {a['base_R_1p5atr_median']:.3f} | 0.75: {a['stress_R_1p5atr_median']:.3f} | 1.00+0.10x2: "
              f"{a['high_R_1p5atr_median']:.3f} | real {a['real_R_1p5atr_median']:.3f}", flush=True)
    p = results_dir() / "cycle6"
    p.mkdir(parents=True, exist_ok=True)
    (p / "stage2_cost_to_risk.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
