"""research/56 POST-HOC (descriptive; cannot change the Phase W classification): is the long-only trend-capture
result (L_X14) a structure edge or gold beta? Break tests: per-year stability incl. DEV, random-entry long
benchmark with the identical exit and matched risk (in ATR), and a buy-and-hold reference."""
import json
import random

from ..config import fmt_utc, parse_utc, results_dir
from ..v4.features import signal_bars
from .core import all_features, build, load_bars, metrics
from .sim import ExitModel as X, Out, _leg, greedy, outcomes

M = X(target="none", thesis=False, trail_at=1.0, trail_k=3.0)
A, B = parse_utc("2020-01-05T23:00:00Z"), parse_utc("2026-08-31T00:00:00Z")


def main():
    bars, sem, spr = load_bars()
    ctx, tr = build(bars, sem, "G0")
    F = all_features(ctx, tr)
    sb = signal_bars(tr)
    O = outcomes(ctx, tr, sb, M)
    res = {}
    T = greedy(O, lambda i: F[i]["dir"] == 1, A, B - 1, ctx.time)
    yrs = {}
    for o in T:
        yrs.setdefault(fmt_utc(ctx.time[o.sig])[:4], []).append(o)
    res["L_X14_by_year"] = {y: {k: metrics(v, "BASE", spr)[k] for k in ("n", "gross_exp", "net_exp", "pf")} |
                            {"net_stress": metrics(v, "STRESS")["net_exp"]} for y, v in sorted(yrs.items())}
    # random-entry benchmark: same number of long entries per year at random bars, risk drawn from L_X14's
    # risk/ATR distribution, identical exit; one-slot greedy
    ratios = [o.risk / ctx.atr[o.fill] for o in T if o.gross == o.gross and ctx.atr[o.fill] > 0]
    bench = {}
    for seed in range(20):
        rnd = random.Random(seed)
        outs = {}
        for y, v in yrs.items():
            idx = [i for i in range(ctx.n - 1) if fmt_utc(ctx.time[i])[:4] == y and A <= ctx.time[i] < B]
            for i in sorted(rnd.sample(idx, min(len(idx), 3 * len(v)))):
                stop0 = ctx.open[i + 1] - rnd.choice(ratios) * ctx.atr[i]
                a = _leg(ctx, tr, i, 1, stop0, float("nan"), M)
                if a:
                    outs[i] = Out(i, 1, a[0], a[1], a[2], a[3], a[4], a[5], a[6])
        G = greedy(outs, lambda i: True)
        by = {}
        for o in G:
            by.setdefault(fmt_utc(ctx.time[o.sig])[:4], []).append(o)
        bench[seed] = {"all": metrics(G, "BASE")["net_exp"], "gross": metrics(G, "BASE")["gross_exp"], "n": len(G),
                       "2024_26": metrics([o for o in G if ctx.time[o.sig] >= parse_utc("2024-01-01T00:00:00Z")], "BASE")["net_exp"],
                       "2020_23": metrics([o for o in G if ctx.time[o.sig] < parse_utc("2024-01-01T00:00:00Z")], "BASE")["net_exp"]}
    res["random_long_benchmark"] = bench
    Lr = [o for o in T if ctx.time[o.sig] >= parse_utc("2024-01-01T00:00:00Z")]
    res["L_X14_2024_26"] = metrics(Lr, "BASE", spr)
    res["L_X14_2020_23"] = metrics([o for o in T if ctx.time[o.sig] < parse_utc("2024-01-01T00:00:00Z")], "BASE", spr)
    i0 = next(i for i in range(ctx.n) if ctx.time[i] >= A)
    i1 = next(i for i in range(ctx.n) if ctx.time[i] >= parse_utc("2024-01-01T00:00:00Z"))
    res["buy_hold"] = {"2020_23_pct": 100 * (ctx.close[i1] / ctx.close[i0] - 1),
                       "2024_26_pct": 100 * (ctx.close[ctx.n - 1] / ctx.close[i1] - 1)}
    (results_dir() / "cycle5" / "posthoc_long_trend.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(res["L_X14_by_year"], indent=0))
    b = list(bench.values())
    for k in ("all", "gross", "2020_23", "2024_26"):
        xs = sorted(x[k] for x in b)
        print(k, "random median", round(xs[10], 4), "range", round(xs[0], 4), round(xs[-1], 4))
    print("L_X14 2024-26", round(res["L_X14_2024_26"]["net_exp"], 4), "2020-23", round(res["L_X14_2020_23"]["net_exp"], 4))
    print(res["buy_hold"])


if __name__ == "__main__":
    main()
