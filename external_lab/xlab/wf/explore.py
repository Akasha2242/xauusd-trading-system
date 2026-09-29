"""research/56 Phase E: one-factor-at-a-time exploration on DEV ONLY. Every experiment is logged.

python -m xlab.wf.explore  -> results/cycle5/phaseE.json + phaseE_log.csv
"""
from __future__ import annotations

import csv
import json
import sys

from ..config import results_dir
from ..research import _windows
from ..v4.features import signal_bars
from .core import all_features, build, load_bars, metrics, paired_gross_z, paired_z
from .sim import ExitModel as X, greedy, outcomes

OUT = results_dir() / "cycle5"

# (id, family, hypothesis, engine, exit model, filter name, side)
FILTERS = {
    "none": lambda f: True,
    "trend20": lambda f: f["d20"] == 1,                 # trade with the 20-day trend (new)
    "cost10": lambda f: f["cost_share"] <= 0.10,        # risk >= 10 x 0.50 spread (as v4 A3; used with new exits)
    "zone_narrow": lambda f: f["zone_w"] <= 1.0,        # entry zone <= 1 ATR wide (new)
    "h1_with": lambda f: f["h1"] == 1,                  # 1H structure aligned (bucket seen; used with new exits)
}
SIDES = {"both": 0, "long": 1, "short": -1}

B = X()
EXPS = [
    ("C0", "CONTROL", "B0 (v3.1.2 engine, frozen exit)", "G0", B, "none", "both"),
    # ---- X: exits / management (G0 signals, no filter)
    ("X01", "X", "Nearest target (TP1) is hit more often than the final target; realised R may rise", "G0", X(target="tp1"), "none", "both"),
    ("X02", "X", "Thesis exits cut trades that later recover (walk-away +0.04 R); hold to stop / target", "G0", X(thesis=False), "none", "both"),
    ("X03", "X", "Fixed 1.0R target with thesis exit", "G0", X(target="R", k=1.0), "none", "both"),
    ("X04", "X", "Fixed 1.5R target with thesis exit", "G0", X(target="R", k=1.5), "none", "both"),
    ("X05", "X", "Fixed 2.0R target with thesis exit", "G0", X(target="R", k=2.0), "none", "both"),
    ("X06", "X", "Fixed 3.0R target with thesis exit", "G0", X(target="R", k=3.0), "none", "both"),
    ("X07", "X", "Fixed 1.0R, no thesis exit", "G0", X(target="R", k=1.0, thesis=False), "none", "both"),
    ("X08", "X", "Fixed 1.5R, no thesis exit", "G0", X(target="R", k=1.5, thesis=False), "none", "both"),
    ("X09", "X", "Fixed 2.0R, no thesis exit", "G0", X(target="R", k=2.0, thesis=False), "none", "both"),
    ("X10", "X", "Fixed 3.0R, no thesis exit", "G0", X(target="R", k=3.0, thesis=False), "none", "both"),
    ("X11", "X", "Break-even after +1R protects winners", "G0", X(be_at=1.0), "none", "both"),
    ("X12", "X", "Break-even after +0.5R", "G0", X(be_at=0.5), "none", "both"),
    ("X13", "X", "Trend capture: no target, no thesis, 1.5 ATR close trail after +1R", "G0", X(target="none", thesis=False, trail_at=1.0, trail_k=1.5), "none", "both"),
    ("X14", "X", "Trend capture: no target, no thesis, 3 ATR trail after +1R", "G0", X(target="none", thesis=False, trail_at=1.0, trail_k=3.0), "none", "both"),
    ("X15", "X", "Trend capture: no target, no thesis, 6 ATR trail after +1R", "G0", X(target="none", thesis=False, trail_at=1.0, trail_k=6.0), "none", "both"),
    ("X16", "X", "Structural target + 3 ATR trail after +1R", "G0", X(trail_at=1.0, trail_k=3.0), "none", "both"),
    ("X17", "X", "Time decay: exit after 12 bars (1 h)", "G0", X(max_bars=12), "none", "both"),
    ("X18", "X", "Time decay: exit after 48 bars (4 h)", "G0", X(max_bars=48), "none", "both"),
    ("X19", "X", "Partial 50% at 1R, rest structural", "G0", X(partial_R=1.0), "none", "both"),
    ("X20", "X", "Partial 50% at 1R, rest 3 ATR trail no target / no thesis", "G0", X(target="none", thesis=False, trail_at=1.0, trail_k=3.0, partial_R=1.0), "none", "both"),
    # ---- G: engine scale (frozen exit)
    ("G01", "G", "Larger structure (pivots 5/5): larger R, cost share falls", "G5", B, "none", "both"),
    ("G02", "G", "Larger structure (pivots 8/8)", "G8", B, "none", "both"),
    ("G03", "G", "ATR-scaled distances (trigger/zone/entry/reclaim) remove the fixed-USD regime bias", "GA", B, "none", "both"),
    ("G04", "G", "Pivots 8/8 + 2R, no thesis", "G8", X(target="R", k=2.0, thesis=False), "none", "both"),
    ("G05", "G", "Pivots 8/8 + trend capture 3 ATR", "G8", X(target="none", thesis=False, trail_at=1.0, trail_k=3.0), "none", "both"),
    # ---- S: side
    ("S01", "S", "Long only (secular gold up-drift)", "G0", B, "none", "long"),
    ("S02", "S", "Short only", "G0", B, "none", "short"),
    ("S03", "S", "Long only + trend capture 3 ATR", "G0", X(target="none", thesis=False, trail_at=1.0, trail_k=3.0), "none", "long"),
    # ---- F: regime / geometry filters with NEW exits (the frozen-exit versions were v4)
    ("F01", "F", "With 20-day trend (new regime), frozen exit", "G0", B, "trend20", "both"),
    ("F02", "F", "With 20-day trend + trend capture 3 ATR", "G0", X(target="none", thesis=False, trail_at=1.0, trail_k=3.0), "trend20", "both"),
    ("F03", "F", "Risk >= 10 x spread + 2R no thesis", "G0", X(target="R", k=2.0, thesis=False), "cost10", "both"),
    ("F04", "F", "Risk >= 10 x spread + trend capture 3 ATR", "G0", X(target="none", thesis=False, trail_at=1.0, trail_k=3.0), "cost10", "both"),
    ("F05", "F", "Narrow zone (<= 1 ATR), frozen exit", "G0", B, "zone_narrow", "both"),
    ("F06", "F", "1H aligned + trend capture 3 ATR", "G0", X(target="none", thesis=False, trail_at=1.0, trail_k=3.0), "h1_with", "both"),
]


def run(extra=None, tag="phaseE"):
    seg, W = _windows()
    w = W["DEV"]
    bars, sem, spr = load_bars()
    cache = {}

    def eng(g):
        if g not in cache:
            ctx, tr = build(bars, sem, g)
            cache[g] = (ctx, tr, all_features(ctx, tr), signal_bars(tr), {})
        return cache[g]

    rows = []
    ctrl = None
    for eid, fam, hyp, g, xm, flt, side in EXPS + (extra or []):
        ctx, tr, F, sb, oc = eng(g)
        if xm.key() not in oc:
            oc[xm.key()] = outcomes(ctx, tr, sb, xm)
        O = oc[xm.key()]
        sd = SIDES[side]
        take = (lambda i, F=F, flt=flt, sd=sd: FILTERS[flt](F[i]) and (sd == 0 or F[i]["dir"] == sd))
        T = greedy(O, take, w[0], w[1], ctx.time)
        m = metrics(T, "BASE", spr)
        if eid == "C0":
            ctrl = T
            m0 = m
        dR, z = paired_z(T, ctrl)
        dG, zg = paired_gross_z(T, ctrl)
        yrs = {}
        for o in T:
            if o.gross == o.gross:
                y = F[o.sig]["year"]
                yrs.setdefault(y, []).append(o.net())
        ys = {y: round(sum(v) / len(v), 4) for y, v in sorted(yrs.items())}
        ms, mh = metrics(T, "STRESS"), metrics(T, "HIGH")
        dgexp = m["gross_exp"] - m0["gross_exp"]
        cls = ("CANDIDATE" if (m["net_exp"] > 0 and dgexp > 0 and zg >= 2) else
               "RETAIN" if (dgexp > 0 and zg >= 2) else "REJECT")
        if eid == "C0":
            cls = "CONTROL"
        rows.append({"id": eid, "family": fam, "hypothesis": hyp, "engine": g, "exit": str(xm.key()), "filter": flt,
                     "side": side, "dev_window": "2020-01-05..2023-12-31", "n": m["n"], "buy_n": m["buy_n"],
                     "sell_n": m["sell_n"], "gross_exp": m["gross_exp"], "net_exp": m["net_exp"], "total_net": m["total_net"],
                     "pf": m["pf"], "win_pct": m["win_pct"], "avg_win": m["avg_win"], "avg_loss": m["avg_loss"],
                     "max_dd": m["max_dd"], "buy_exp": m["buy_exp"], "sell_exp": m["sell_exp"], "avg_cost": m["avg_cost"],
                     "net_stress": ms["net_exp"], "net_high": mh["net_exp"], "net_real": m["net_real"],
                     "years": ys, "dR_vs_C0": dR, "z_net_vs_C0": z, "dGrossExp_vs_C0": dgexp, "z_gross_vs_C0": zg,
                     "max_consec_losses": m["max_consec_losses"], "decision": cls})
        print(f"{eid:4s} {g} n={m['n']:5d} gross={m['gross_exp']:+.4f} net={m['net_exp']:+.4f} pf={m['pf']:.2f} "
              f"zg={zg:+.2f} {cls}", flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{tag}.json").write_text(json.dumps(rows, indent=1, default=str))
    with open(OUT / f"{tag}_log.csv", "w", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        wr.writeheader()
        for r in rows:
            wr.writerow({k: (round(v, 5) if isinstance(v, float) else v) for k, v in r.items()})
    return rows


if __name__ == "__main__":
    run()
