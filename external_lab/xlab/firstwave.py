"""Secondary parity diagnostic: first-wave CONTROL / A / E (and PHASE2 A+E all-history) aggregates.

Those TradingView runs used the default window 1970 -> 2099 ("all loaded bars"), so the engine started
COLD at the chart's first loaded bar S, which was not recorded, and the chart's data end E is known only
approximately (first-wave report "~2026-09-28/29"). This module searches (S, E) on a grid and reports
where ALL first-wave aggregates are reproduced at once. It is descriptive only (research/36): it
cannot select anything, because the feed and semantics are fixed by the primary gate.

A trade is booked by data end E exactly when its exit bar closed by E (the ledgers are causal), so one
ledger run per (S, mode) gives the aggregates for every E.
"""
from __future__ import annotations

import json
from concurrent.futures import ProcessPoolExecutor

from . import pipeline
from .analysis import stats
from .config import Costs, PineSemantics, load_config, parse_utc, results_dir
from .engine.constants import M_A, M_AE, M_CTRL, M_E
from .ledger.ledger import run_ledgers

BAR_MS = 300_000
MODES = {"CONTROL": M_CTRL, "A": M_A, "E": M_E, "AE": M_AE}
REF = {  # research/22 §1 (first wave, v2 EXPERIMENTS) and research/33 (PHASE2 A+E all-history)
    "CONTROL": {"trades": 104, "net_r": -5.61, "gross_r": -1.09},
    "A": {"trades": 107, "net_r": -3.90, "gross_r": 0.75},
    "E": {"trades": 103, "net_r": -4.74, "gross_r": -0.28},
    "AE": {"trades": 106, "net_r": -3.02, "gross_r": None},
}

_BARS = None


def _init(comp, sem, s_min, e_max):
    global _BARS
    cfg = load_config()
    _BARS = pipeline.bars_from_cache(cfg, comp, s_min, e_max + BAR_MS).slice_until(e_max)
    _BARS = (_BARS, sem)


def _one(args):
    s, ends = args
    bars, sem = _BARS
    b = bars.slice_from(s)
    ctx, tr = pipeline.engine_pass(b, sem, with_htf=False, names=tuple(MODES), modes=MODES)
    out = {}
    for nm in MODES:
        run = run_ledgers(ctx, {"B": tr[nm]}, 0, 2**62, Costs(0.50, 0.00), variants=("B0",))
        recs = run.ledgers["B0"].recs
        per_end = {}
        for e in ends:
            rs = [r for r in recs if r.exitTime is not None and r.exitTime + BAR_MS <= e]
            m = stats.metrics(rs, Costs(0.50, 0.00))
            per_end[e] = (m.n, round(m.total_net, 4), round(m.total_gross, 4))
        out[nm] = per_end
    return s, out


def search(comp="mid", sem=None, s_from="2026-08-17T00:00:00Z", s_to="2026-09-08T00:00:00Z", step_min=30,
           e_from="2026-09-25T00:00:00Z", e_to="2026-09-29T13:10:00Z", e_step_min=60, workers=3, log=print):
    sem = sem or PineSemantics()
    s0, s1 = parse_utc(s_from), parse_utc(s_to)
    e0, e1 = parse_utc(e_from), parse_utc(e_to)
    ends = list(range(e0, e1 + 1, e_step_min * 60_000))
    starts = list(range(s0, s1 + 1, step_min * 60_000))
    res = {}
    with ProcessPoolExecutor(workers, initializer=_init, initargs=(comp, sem, s0, e1)) as ex:
        for k, (s, out) in enumerate(ex.map(_one, [(s, ends) for s in starts], chunksize=4)):
            res[s] = out
            if k % 50 == 0:
                log(f"firstwave {k}/{len(starts)}")
    return res, ends


def score(res, ends):
    """Per (S, E): which modes reproduce the reported aggregates exactly at 2-decimal rounding."""
    hits = []
    for s, out in res.items():
        for e in ends:
            ok = {}
            for nm, ref in REF.items():
                n, net, gross = out[nm][e]
                ok[nm] = (n == ref["trades"] and round(net, 2) == ref["net_r"]
                          and (ref["gross_r"] is None or round(gross, 2) == ref["gross_r"]))
            k = sum(ok[x] for x in ("CONTROL", "A", "E"))
            if k >= 2 or ok["AE"]:
                hits.append({"start": s, "end": e, "match": ok, "values": {nm: out[nm][e] for nm in REF}})
    return hits


def main():
    import time
    from .config import fmt_utc
    log = lambda m: print(time.strftime("%H:%M:%S"), m, flush=True)
    res, ends = search(log=log)
    hits = score(res, ends)
    for h in hits:
        h["start_utc"], h["end_utc"] = fmt_utc(h.pop("start")), fmt_utc(h.pop("end"))
    out = results_dir() / "parity" / "firstwave_search.json"
    out.write_text(json.dumps({"reference": REF, "grid": {"start_step_min": 30, "end_step_min": 60},
                               "hits_2plus_of_CONTROL_A_E_or_AE": hits}, indent=1))
    log(f"{len(hits)} hits; wrote {out}")


if __name__ == "__main__":
    main()


REF_DETAIL = {  # research/22 §1 table (first wave, R ledger): trades, net exp, gross exp, net sum, gross sum, PF, DD,
    # BUY/SELL net exp, halves, exp w/o best 5, introduced/removed/common vs CONTROL
    "CONTROL": {"trades": 104, "net_exp": -0.054, "gross_exp": -0.010, "net_r": -5.61, "gross_r": -1.09, "net_pf": 0.84,
                "max_dd": 12.59, "buy_exp": -0.023, "sell_exp": -0.079},
    "A": {"trades": 107, "net_exp": -0.036, "gross_exp": 0.007, "net_r": -3.90, "gross_r": 0.75, "net_pf": 0.89, "max_dd": 10.91,
          "buy_exp": -0.030, "sell_exp": -0.041, "half1": 0.002, "half2": -0.074, "wo_best5": -0.185, "iRC": (11, 8, 96)},
    "E": {"trades": 103, "net_exp": -0.046, "gross_exp": -0.003, "net_r": -4.74, "gross_r": -0.28, "net_pf": 0.87, "max_dd": 12.69,
          "buy_exp": -0.002, "sell_exp": -0.080, "half1": 0.007, "half2": -0.098, "wo_best5": -0.200, "iRC": (4, 5, 99)},
    "AE": {"trades": 106, "net_r": -3.02},
}


def detail(comp="mid", start="2026-08-30T22:00:00Z", end="2026-09-28T13:00:00Z", sem=None):
    """Every first-wave table value at one (chart start, data end), next to the reported value."""
    cfg = load_config()
    s, e = parse_utc(start), parse_utc(end)
    bars = pipeline.bars_from_cache(cfg, comp, s, e + BAR_MS).slice_until(e)
    ctx, tr = pipeline.engine_pass(bars, sem or PineSemantics(), with_htf=False, names=tuple(MODES), modes=MODES)
    runs = {nm: run_ledgers(ctx, {"B": tr[nm]}, 0, 2**62, Costs(0.50, 0.00), variants=("B0",)).ledgers["B0"].recs
            for nm in MODES}
    out = {}
    for nm, recs in runs.items():
        m = stats.metrics(recs, Costs(0.50, 0.00))
        got = {"trades": m.n, "net_exp": m.net_exp, "gross_exp": m.gross_exp, "net_r": m.total_net, "gross_r": m.total_gross,
               "net_pf": m.net_pf, "max_dd": m.max_dd, "buy_exp": m.buy_exp, "sell_exp": m.sell_exp,
               "half1": m.half1_exp, "half2": m.half2_exp, "wo_best5": m.exp_wo_best5}
        if nm != "CONTROL":
            p = stats.paired(recs, runs["CONTROL"])
            got["iRC"] = (p.nI, p.nR, p.nCommon)
        ref = REF_DETAIL[nm]
        rows = {}
        for k, rv in ref.items():
            gv = got[k]
            if isinstance(rv, tuple):
                ok = tuple(gv) == rv
            else:
                nd = 0 if k == "trades" else len(str(rv).split(".")[1]) if "." in str(rv) else 0
                ok = round(gv, nd) == rv
            rows[k] = {"reported": rv, "external": gv if isinstance(gv, tuple) else round(gv, 5), "match": ok}
        out[nm] = rows
    return out


def residual(out_path=None):
    """Joint single-trade residual test (research/36 §7): the interval of delta such that adding delta to
    every reported net / gross total (and subtracting it from every max DD) rounds to all reported values."""
    from .config import results_dir as _rd
    cfg = load_config()
    obs = []
    fw = detail(end="2026-09-28T13:00:00Z")
    for nm, m in fw.items():
        for k in ("net_r", "gross_r", "max_dd"):
            if k in m and m[k]["reported"] is not None:
                obs.append((f"first-wave {nm} {k}", m[k]["external"], m[k]["reported"], -1 if k == "max_dd" else 1))
    e = parse_utc("2026-09-29T13:10:00Z")
    bars = pipeline.bars_from_cache(cfg, "mid", parse_utc("2026-07-01T00:00:00Z"), e + BAR_MS).slice_until(e)
    ctx, tr = pipeline.engine_pass(bars, PineSemantics(), with_htf=False, names=("B",))
    pc = cfg["parity"]
    for nm, s, ref in (("B0 main", pc["window_start_utc"], (pc["ref_net_r"], pc["ref_gross_r"])),
                       ("B0 alt", pc["alt_window_start_utc"], (pc["alt_ref_net_r"], pc["alt_ref_gross_r"]))):
        r = pipeline.window_run(ctx, tr, parse_utc(s), parse_utc(pc["window_end_utc"]), Costs(), variants=("B0",))
        m = stats.metrics(r.ledgers["B0"].recs, Costs())
        obs += [(nm + " net_r", m.total_net, ref[0], 1), (nm + " gross_r", m.total_gross, ref[1], 1)]
    lo, hi, rows = -1.0, 1.0, []
    for name, v, rep, sg in obs:
        d1, d2 = sorted(((rep - 0.005 - v) * sg, (rep + 0.005 - v) * sg))
        lo, hi = max(lo, d1), min(hi, d2)
        rows.append({"observation": name, "external": round(v, 5), "reported": rep, "delta_lo": round(d1, 4), "delta_hi": round(d2, 4)})
    res = {"observations": rows, "joint_delta_R": [round(lo, 4), round(hi, 4)], "nonempty": lo <= hi}
    (out_path or (_rd() / "parity" / "residual_delta.json")).write_text(json.dumps(res, indent=1))
    return res
