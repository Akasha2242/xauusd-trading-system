"""research/45 final geometry tests: A1-A3 (floored hard stop on B0 signals) and B1-B3 (sweep + retest).
Stages: dev -> val -> decision -> oos (PROGRESS variants only). Run: python -m xlab.final --stage <s>."""
from __future__ import annotations

import json
import math
import sys

from . import pipeline
from .analysis import rules, stats
from .cli import _tracked_and_clean
from .config import Costs, load_config, parse_utc, results_dir
from .engine.core import PivotStore
from .ledger.ledger import run_ledgers
from .nextgen import _nearest_opposite, _row, run_fixed
from .research import COST_SCEN, _windows, frozen_semantics, restate

Z_PASS = 2.8
A_FLOORS = {"A1": (0.5, 0.0), "A2": (1.0, 0.0), "A3": (1.0, 10 * 0.50)}   # (x ATR, USD)
B_VARIANTS = ["B1", "B2", "B3"]


def stop_fn_for(ctx, tr, k_atr, usd):
    def f(i, d):
        c = ctx.close[i]
        s = d * (c - tr.setInv[i])
        return c - d * max(s, k_atr * ctx.atr[i], usd)
    return f


def sweep_retest_signals(ctx):
    pv = PivotStore(ctx.params.pivot_memory)
    used = set()
    cands = []                 # active candidates: dict(d, L, ext, k)
    out = {v: {} for v in B_VARIANTS}
    for i in range(ctx.n):
        pv.step(ctx, i)
        h, l, c, a = ctx.high[i], ctx.low[i], ctx.close[i], ctx.atr[i]
        keep = []
        for cd in cands:       # confirmation on bars k+1 .. k+6
            d, L, ext, k, ck = cd["d"], cd["L"], cd["ext"], cd["k"], cd["ck"]
            if (d == -1 and c > ext) or (d == 1 and c < ext):
                continue       # closed beyond the sweep extreme -> dead
            fired = []
            if cd["retest"]:
                if (h >= L - 0.25 * a and c < L) if d == -1 else (l <= L + 0.25 * a and c > L):
                    fired = ["B1", "B2"]
            elif i == k + 1 and d * (c - ck) > 0:
                fired = ["B3"]
            if fired:
                stop0 = ext + 0.50 if d == -1 else ext - 0.50
                dist = max(d * (c - stop0), 1.0 * a)
                stop = c - d * dist
                if dist > 0:
                    for v in fired:
                        if v == "B2":
                            out[v][i] = (d, stop, c + d * 2 * dist)
                        else:
                            t = _nearest_opposite(pv.majPL if d == -1 else pv.majPH, c, d, i)
                            if not math.isnan(t) and d * (t - c) >= dist:
                                out[v][i] = (d, stop, t)
                continue
            if i < k + (6 if cd["retest"] else 1):
                keep.append(cd)
        cands = keep
        bear = [p for p in pv._intact[id(pv.majPH)] if p.confBar < i and i - p.bar <= 288 and (p.bar, 1) not in used
                and h > p.price and c < p.price]
        bull = [p for p in pv._intact[id(pv.majPL)] if p.confBar < i and i - p.bar <= 288 and (p.bar, -1) not in used
                and l < p.price and c > p.price]
        if bear and not bull:
            used.update((p.bar, 1) for p in bear)
            L, d, ext = max(p.price for p in bear), -1, h
        elif bull and not bear:
            used.update((p.bar, -1) for p in bull)
            L, d, ext = min(p.price for p in bull), 1, l
        else:
            continue
        for rt in (True, False):
            cands.append({"d": d, "L": L, "ext": ext, "k": i, "ck": c, "retest": rt})
    return out


def segment(ctx, tr, sw, w, costs):
    R = {"B0": run_ledgers(ctx, tr, w[0], w[1], costs, variants=("B0",)).ledgers["B0"].recs}
    for v, (ka, usd) in A_FLOORS.items():
        R[v] = run_ledgers(ctx, tr, w[0], w[1], costs, variants=("B0",), stop_fn=stop_fn_for(ctx, tr["B"], ka, usd)).ledgers["B0"].recs
    for v in B_VARIANTS:
        R[v] = run_fixed(ctx, sw[v], w[0], w[1], costs)
    return R


def summ(R, costs):
    m = {v: stats.metrics(r, costs) for v, r in R.items()}
    p = {v: stats.paired(R[v], R["B0"], m["B0"].sd).dict() for v in A_FLOORS}
    cs = {nm: {v: stats.metrics(restate(r, sp, sl), Costs(sp, sl)).net_exp for v, r in R.items()} for nm, sp, sl in COST_SCEN}
    return {"metrics": {v: _row(x) for v, x in m.items()}, "paired_vs_B0": p, "cost_net_exp": cs}


def main(stage):
    cfg = load_config()
    out = results_dir() / "final"
    out.mkdir(parents=True, exist_ok=True)
    need = {"val": ["DEV.json"], "decision": ["DEV.json", "VAL.json"], "oos": ["decision.json"]}.get(stage, [])
    for f in need:
        if not (out / f).exists() or not _tracked_and_clean(out / f):
            sys.exit(f"REFUSED: {f} must be committed first")
    if stage == "oos" and (out / "OOS.json").exists():
        sys.exit("REFUSED: OOS already run")
    seg, W = _windows()
    costs = Costs(0.50, 0.00)
    comp, sem = frozen_semantics()
    bars = pipeline.bars_from_cache(cfg, comp, parse_utc(cfg["data"]["start_utc"]), parse_utc(cfg["data"]["end_utc"]))
    ctx, tr = pipeline.engine_pass(bars, sem, with_htf=False, names=("B",))
    sw = sweep_retest_signals(ctx)
    if stage in ("dev", "val"):
        k = stage.upper()
        (out / f"{k}.json").write_text(pipeline.dumps(summ(segment(ctx, tr, sw, W[k], costs), costs)))
        return
    if stage == "decision":
        S = {k: segment(ctx, tr, sw, W[k], costs) for k in ("DEV", "VAL")}
        for k in S:
            if json.loads(pipeline.dumps(summ(S[k], costs))) != json.loads((out / f"{k}.json").read_text()):
                sys.exit(f"REFUSED: re-derived {k} differs from committed")
        dv = {v: S["DEV"][v] + S["VAL"][v] for v in S["DEV"]}
        M = {k: {v: stats.metrics(r, costs) for v, r in S[k].items()} for k in S}
        M["DV"] = {v: stats.metrics(r, costs) for v, r in dv.items()}
        sd = {k: M[k]["B0"].sd for k in M}
        P = {k: {v: stats.paired(S[k][v], S[k]["B0"], sd[k]) for v in A_FLOORS} for k in S}
        P["DV"] = {v: stats.paired(dv[v], dv["B0"], sd["DV"]) for v in A_FLOORS}
        dec = {}
        for v in A_FLOORS:
            d = rules.evaluate_candidate(v, M["DEV"][v], M["VAL"][v], M["DV"][v], M["DEV"]["B0"], M["VAL"]["B0"], M["DV"]["B0"],
                                         P["DEV"][v], P["VAL"][v], P["DV"][v], dv[v], dv["B0"], z_pass=Z_PASS)
            dec[v] = {"stage": d.stage, "reject_reasons": d.reject_reasons, "rules": d.rules}
        for v in B_VARIANTS:
            d = rules.evaluate_b0(M["DEV"][v], M["VAL"][v], M["DV"][v], dv[v])
            dec[v] = {"stage": d.stage, "reject_reasons": d.reject_reasons, "rules": d.rules}
        prog = [v for v in dec if dec[v]["stage"] == "PROGRESS"]
        (out / "decision.json").write_text(pipeline.dumps({"decisions": dec, "progress": prog,
                                                           "devval_metrics": {v: _row(x) for v, x in M["DV"].items()},
                                                           "devval_paired": {v: P["DV"][v].dict() for v in A_FLOORS}}))
        return
    dec = json.loads((out / "decision.json").read_text())
    if not dec["progress"]:
        (out / "OOS.json").write_text(json.dumps({"run": False, "reason": "no PROGRESS variant (research/45: OOS only for PROGRESS)"}))
        return
    R = segment(ctx, tr, sw, W["OOS"], costs)
    s = summ(R, costs)
    fin = {}
    for v in dec["progress"]:
        d = rules.Decision(variant=v, stage="PROGRESS")
        rules.confirm_oos(d, stats.metrics(R[v], costs), stats.paired(R[v], R["B0"]) if v in A_FLOORS else None)
        fin[v] = {"final": d.final, "oos_checks": d.oos}
    s["final"] = fin
    (out / "OOS.json").write_text(pipeline.dumps(s))


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--stage") + 1])
