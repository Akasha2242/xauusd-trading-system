"""Cycle 6 runner. python -m xlab.c6.run --step 1  (DEV baselines; CYCLE6_PROTOCOL.md ยง6 step 1)."""
from __future__ import annotations

import json
import math
import sys

from ..config import fmt_utc, parse_utc, results_dir
from ..wf.core import max_dd, metrics
from .bench import Bench, benchmark
from .data import load
from .families import FAMILIES, RUNS
from .sim import Sim, one_slot, simulate_all

OUT = results_dir() / "cycle6"
DEV = (parse_utc("2020-01-06T00:00:00Z"), parse_utc("2024-01-01T00:00:00Z") - 1)
FWD = (parse_utc("2024-01-01T00:00:00Z"), parse_utc("2026-09-29T15:00:00Z"))


def summarize(T, D, spr):
    m = metrics(T, "BASE", spr)
    if m["n"] == 0:
        return m
    m["net_stress"] = metrics(T, "STRESS")["net_exp"]
    m["net_high"] = metrics(T, "HIGH")["net_exp"]
    t5 = D.ctx5.time
    ys = {}
    for o in T:
        if o.gross == o.gross:
            ys.setdefault(fmt_utc(t5[o.sig])[:4], []).append(o.net())
    m["years"] = {y: {"n": len(v), "net_exp": sum(v) / len(v)} for y, v in sorted(ys.items())}
    nets = sorted(o.net() for o in T if o.gross == o.gross)
    m["R_quantiles"] = {q: nets[min(len(nets) - 1, int(q * len(nets)))] for q in (0.05, 0.25, 0.5, 0.75, 0.95)}
    eq, peak, dd = 10_000.0, 10_000.0, 0.0
    for x in (o.net() for o in T if o.gross == o.gross):
        eq *= 1 + 0.005 * x
        peak = max(peak, eq)
        dd = max(dd, 1 - eq / peak)
    m["usd_final_10k_0p5pct"] = eq
    m["max_dd_pct"] = 100 * dd
    return m


def bench_summary(D, fam, xtf, sigs, T, w):
    out = {}
    for kind in ("RAND", "LONG", "MA"):
        runs = benchmark(D, fam, xtf, sigs, T, w[0], w[1], kind)
        g = sorted(metrics(r)["gross_exp"] for r in runs if r)
        nn = sorted(metrics(r)["net_exp"] for r in runs if r)
        out[kind] = {"gross_median": g[len(g) // 2] if g else math.nan, "net_median": nn[len(nn) // 2] if nn else math.nan,
                     "net_p90": nn[int(0.9 * len(nn))] if nn else math.nan, "n_median": sorted(len(r) for r in runs)[len(runs) // 2]}
    return out


def step1():
    D = load()
    S = Sim(D)
    Bench.sim = S
    res = {}
    for fam, xtf in RUNS:
        sigs = FAMILIES[fam](D, xtf)
        outs = simulate_all(S, sigs)
        T = one_slot(outs, D.ctx5.time, *DEV)
        m = summarize(T, D, D.spr5)
        b = bench_summary(D, fam, xtf, sigs, T, DEV) if m["n"] else {}
        keep = (m["n"] >= 100 and m["gross_exp"] >= 0.05 and b and m["gross_exp"] - b["RAND"]["gross_median"] >= 0.03)
        res[f"{fam}_{xtf}"] = {"metrics": m, "bench": b, "signals_total": len(sigs), "decision": "RETAIN" if keep else "ABANDON"}
        print(f"{fam} {xtf:3s} n={m['n']:4d} gross={m.get('gross_exp', 0):+.3f} net={m.get('net_exp', 0):+.3f} "
              f"pf={m.get('pf', 0):.2f} stress={m.get('net_stress', 0):+.3f} L/S={m.get('buy_exp', 0):+.3f}/{m.get('sell_exp', 0):+.3f} "
              f"| RAND g={b.get('RAND', {}).get('gross_median', 0):+.3f} LONG g={b.get('LONG', {}).get('gross_median', 0):+.3f} "
              f"MA g={b.get('MA', {}).get('gross_median', 0):+.3f} -> {res[f'{fam}_{xtf}']['decision']}", flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "step1_dev_baselines.json").write_text(json.dumps(res, indent=1, default=str))


# research/cycle6 protocol ง6 step 2: <= 8 variants of the only retained run (E_15M), DEV only
STEP2 = {"E0": {}, "E1_trail2": {"trail": 2.0}, "E2_trail4": {"trail": 4.0}, "E3_don10": {"don": 10},
         "E4_don40": {"don": 40}, "E5_3R_no_trail": {"R": 3.0}, "E6_max60": {"max_bars": 60},
         "E7_gate_trend4h": {"gate": "trend4h"}, "E8_gate_compress": {"gate": "compress"}}


def step2():
    D = load()
    S = Sim(D)
    Bench.sim = S
    res = {}
    for vid, p in STEP2.items():
        sigs = FAMILIES["E"](D, "15M", p)
        T = one_slot(simulate_all(S, sigs), D.ctx5.time, *DEV)
        m = summarize(T, D, D.spr5)
        b = bench_summary(D, "E", "15M", sigs, T, DEV) if m["n"] else {}
        res[vid] = {"params": p, "metrics": m, "bench": b}
        print(f"{vid:18s} n={m['n']:4d} gross={m['gross_exp']:+.3f} net={m['net_exp']:+.3f} pf={m['pf']:.2f} "
              f"st={m['net_stress']:+.3f} hi={m['net_high']:+.3f} L/S={m['buy_exp']:+.3f}/{m['sell_exp']:+.3f} "
              f"| RAND n={b['RAND']['net_median']:+.3f} LONG n={b['LONG']['net_median']:+.3f} MA n={b['MA']['net_median']:+.3f}", flush=True)
    (OUT / "step2_E15M_dev_variants.json").write_text(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    {"1": step1, "2": step2}[sys.argv[sys.argv.index("--step") + 1]]()
