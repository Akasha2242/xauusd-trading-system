"""research/56 Phase R battery, applied POST-HOC and DESCRIPTIVELY to L_X14 (long only + 3 ATR close trail after
+1R, no target, no thesis exit). L_X14 did NOT pass Phase W; nothing here can promote it."""
import json
import math
import random

from ..config import fmt_utc, parse_utc, results_dir
from ..v4.features import signal_bars
from .core import all_features, build, load_bars, max_dd, metrics
from .sim import ExitModel as X, greedy, outcomes

TC = dict(target="none", thesis=False)
BASE_M = X(trail_at=1.0, trail_k=3.0, **TC)
A = parse_utc("2024-01-01T00:00:00Z")
B = parse_utc("2026-08-31T00:00:00Z")
A0 = parse_utc("2020-01-05T23:00:00Z")


def main():
    bars, sem, spr = load_bars()
    ctx, tr = build(bars, sem, "G0")
    F = all_features(ctx, tr)
    sb = signal_bars(tr)
    longf = lambda i: F[i]["dir"] == 1
    O = outcomes(ctx, tr, sb, BASE_M)
    T = greedy(O, longf, A, B - 1, ctx.time)
    R = {"window": "2024-01-01..2026-08-31 (previously exposed)"}
    R["base"] = {c: metrics(T, c, spr) for c in ("BASE", "STRESS", "HIGH")}
    R["worse_fill_5pct_R"] = sum(o.net() - 0.05 for o in T) / len(T)
    Od = outcomes(ctx, tr, sb, BASE_M, delay=1)
    R["one_bar_delay"] = metrics(greedy(Od, longf, A, B - 1, ctx.time), "BASE")
    # missed trades (Monte Carlo)
    for p in (0.10, 0.20):
        xs = []
        for s in range(200):
            rnd = random.Random(s)
            keep = {i for i in sb if rnd.random() > p}
            xs.append(metrics(greedy(O, lambda i: longf(i) and i in keep, A, B - 1, ctx.time))["net_exp"])
        xs.sort()
        R[f"missed_{int(p*100)}pct"] = {"median": xs[100], "p05": xs[10], "p95": xs[190], "share_negative": sum(x < 0 for x in xs) / 200}
    # parameter perturbation (neighbours)
    per = {}
    for nm, m in {"k2": X(trail_at=1.0, trail_k=2.0, **TC), "k4": X(trail_at=1.0, trail_k=4.0, **TC),
                  "k6": X(trail_at=1.0, trail_k=6.0, **TC), "act0.5": X(trail_at=0.5, trail_k=3.0, **TC),
                  "act2": X(trail_at=2.0, trail_k=3.0, **TC), "with_thesis": X(trail_at=1.0, trail_k=3.0, target="none"),
                  "with_struct_target": X(trail_at=1.0, trail_k=3.0)}.items():
        per[nm] = {k: metrics(greedy(outcomes(ctx, tr, sb, m), longf, A, B - 1, ctx.time), "BASE")[k] for k in ("n", "net_exp", "pf")}
    R["perturbation"] = per
    # component removal
    R["remove_long_only"] = {k: metrics(greedy(O, lambda i: True, A, B - 1, ctx.time), "BASE")[k] for k in ("n", "net_exp", "pf", "buy_exp", "sell_exp")}
    R["remove_trail_exit(B0 exit, long)"] = {k: metrics(greedy(outcomes(ctx, tr, sb, X()), longf, A, B - 1, ctx.time), "BASE")[k] for k in ("n", "net_exp", "pf")}
    # by session / volatility tercile / year
    def split(key):
        d = {}
        for o in T:
            d.setdefault(key(o), []).append(o)
        return {k: {"n": len(v), "net_exp": metrics(v)["net_exp"]} for k, v in sorted(d.items(), key=lambda kv: str(kv[0]))}
    R["by_session"] = split(lambda o: ["ROLL", "ASIA", "LONDON", "NY", "LCLOSE", "OTHER"][F[o.sig]["sess"]])
    vs = sorted(F[o.sig]["vol"] for o in T if F[o.sig]["vol"] == F[o.sig]["vol"])
    t1, t2 = vs[len(vs) // 3], vs[2 * len(vs) // 3]
    R["by_vol_tercile"] = split(lambda o: "LOW" if F[o.sig]["vol"] < t1 else ("MID" if F[o.sig]["vol"] < t2 else "HIGH"))
    R["by_half_year"] = split(lambda o: fmt_utc(ctx.time[o.sig])[:4] + ("H1" if int(fmt_utc(ctx.time[o.sig])[5:7]) <= 6 else "H2"))
    # bootstrap CI of expectancy and MC reshuffle DD
    nets = [o.net() for o in T]
    rnd = random.Random(1)
    bs = sorted(sum(rnd.choice(nets) for _ in nets) / len(nets) for _ in range(2000))
    R["bootstrap_net_exp_ci90"] = [bs[100], bs[1900]]
    R["bootstrap_share_le_0"] = sum(x <= 0 for x in bs) / 2000
    dds = []
    for s in range(1000):
        x = nets[:]
        random.Random(s).shuffle(x)
        dds.append(max_dd(x))
    dds.sort()
    R["reshuffle_maxdd"] = {"actual": max_dd(nets), "median": dds[500], "p95": dds[950]}
    # alternative start dates of the same fixed config
    R["alt_start"] = {s: metrics(greedy(O, longf, parse_utc(s), B - 1, ctx.time), "BASE")["net_exp"] for s in
                      ("2020-01-05T23:00:00Z", "2022-01-01T00:00:00Z", "2023-01-01T00:00:00Z", "2024-01-01T00:00:00Z", "2025-01-01T00:00:00Z")}
    # warm-up sensitivity: engine started 2022-01-01 instead of 2020
    from .core import load_bars as lb
    b2, sem2, spr2 = lb(start="2022-01-01T00:00:00Z")
    c2, t2_ = build(b2, sem2, "G0")
    F2 = all_features(c2, t2_)
    T2 = greedy(outcomes(c2, t2_, signal_bars(t2_), BASE_M), lambda i: F2[i]["dir"] == 1, A, B - 1, c2.time)
    R["warmup_2022_start"] = {"n": len(T2), "net_exp": metrics(T2)["net_exp"],
                              "identical_trades": [(c2.time[o.sig], round(o.gross, 9)) for o in T2] == [(ctx.time[o.sig], round(o.gross, 9)) for o in T]}
    R["full_2020_2026"] = metrics(greedy(O, longf, A0, B - 1, ctx.time), "BASE", spr)
    (results_dir() / "cycle5" / "posthoc_robustness_L_X14.json").write_text(json.dumps(R, indent=1, default=str))
    for k, v in R.items():
        print(k, v if not isinstance(v, dict) or len(str(v)) < 400 else {kk: (vv if not isinstance(vv, dict) else {a: (round(b, 4) if isinstance(b, float) else b) for a, b in list(vv.items())[:8]}) for kk, vv in v.items()})


if __name__ == "__main__":
    main()
