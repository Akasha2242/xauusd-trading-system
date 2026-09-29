"""Parity gate on the TradingView reference month (research/35 Part A procedure, research/36 results).

Registered unknowns only: feed component (bid / mid / ask), pivot tie rule, chart data end.
Warm-up is a STATE-CONVERGENCE check: the engine is started at `window start - W days` for a list of W
and at the dataset start; the counting window never changes. No engine input, constant, cost or rule
is varied.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict

from . import pipeline
from .analysis import stats
from .config import Costs, PineSemantics, fmt_utc, parse_utc, results_dir
from .trace import trace

BAR_MS = 300_000
DAY_MS = 86_400_000
WARMUP_DAYS = [0, 1, 2, 3, 5, 7, 10, 14, 21, 30, 45, 60, 90, 120, 180, 365]
SEMS = {"LsRn": PineSemantics(True, False), "LsRs": PineSemantics(True, True),
        "LnRn": PineSemantics(False, False), "LnRs": PineSemantics(False, True)}
DEFAULT_SEM = "LsRn"


def iso(ms):
    return fmt_utc(ms, with_seconds=False).replace(" ", "T") + "Z"


def fingerprint(recs):
    """Every trace column that can differ, rounded to the feed's 3 decimals / 1e-6 R.
    Signal TIME, not r.key: the key is built from bar_index, which depends on where the loaded data starts."""
    out = []
    for r in recs:
        out.append((r.sigTime, r.dir, r.src, round(r.level, 3), round(r.stop, 3), round(r.target, 3),
                    r.fillTime, round(r.fillPx, 3), r.code, r.exitTime, round(r.exitPx, 3),
                    None if r.net != r.net else round(r.net, 6)))
    return out


def fp_hash(fp):
    return hashlib.sha256(json.dumps(fp, default=str).encode()).hexdigest()[:16]


def summary(run):
    s = pipeline.parity_summary(run)
    return s


def _within(s, n_ref, r_ref, tol_n, tol_r):
    return abs(s["trades"] - n_ref) <= tol_n and abs(s["net_r"] - r_ref) <= tol_r


def sweep(cfg, components=None, sem_names=None, warmups=None, log=print):
    pc = cfg["parity"]
    costs = Costs(cfg["costs"]["spread"], cfg["costs"]["slippage"])
    w0, w1 = parse_utc(pc["window_start_utc"]), parse_utc(pc["window_end_utc"])
    alt0 = parse_utc(pc["alt_window_start_utc"])
    e_min, e_max = parse_utc(pc["tv_data_end_min_utc"]), parse_utc(pc["tv_data_end_max_utc"])
    ends = list(range(e_min, e_max + 1, BAR_MS))
    ds0 = parse_utc(cfg["data"]["start_utc"])
    comps = components or cfg["data"]["components"]
    sems = sem_names or list(SEMS)
    wlist = (warmups if warmups is not None else WARMUP_DAYS) + ["dataset"]
    rows = []
    traces_out = {}
    for comp in comps:
        full = pipeline.bars_from_cache(cfg, comp, ds0, e_max + BAR_MS)
        full = full.slice_until(e_max)
        for sn in sems:
            ref_fp = None
            per_w = []
            for W in wlist:
                start = ds0 if W == "dataset" else w0 - W * DAY_MS
                bars = full.slice_from(start)
                ctx, trs = pipeline.engine_pass(bars, SEMS[sn], with_htf=False, names=("B",))
                for end in ends:
                    rm = pipeline.window_run(ctx, trs, w0, w1, costs, data_end_ms=end, variants=("B0",))
                    ra = pipeline.window_run(ctx, trs, alt0, w1, costs, data_end_ms=end, variants=("B0",))
                    sm, sa = summary(rm), summary(ra)
                    fpm = fingerprint(rm.ledgers["B0"].recs)
                    row = {"component": comp, "tie": sn, "warmup_days": W, "engine_start_utc": iso(bars.time[0]),
                           "data_end_utc": iso(end), "main": sm, "alt": sa, "main_fp": fp_hash(fpm),
                           "main_within_tol": _within(sm, pc["ref_trades"], pc["ref_net_r"], pc["tol_trades"], pc["tol_net_r"]),
                           "alt_within_tol": _within(sa, pc["alt_ref_trades"], pc["alt_ref_net_r"], pc["tol_trades"], pc["tol_net_r"]),
                           "main_exact": sm["trades"] == pc["ref_trades"] and round(sm["net_r"], 2) == pc["ref_net_r"]
                           and round(sm["gross_r"], 2) == pc["ref_gross_r"],
                           "alt_exact": sa["trades"] == pc["alt_ref_trades"] and round(sa["net_r"], 2) == pc["alt_ref_net_r"]
                           and round(sa["gross_r"], 2) == pc["alt_ref_gross_r"]}
                    row["consistent"] = row["main_within_tol"] and row["alt_within_tol"]
                    rows.append(row)
                    if end == ends[-1]:
                        per_w.append((W, fpm, rm))
                log(f"{comp} {sn} W={W}: main {rows[-1]['main']['trades']} / {rows[-1]['main']['net_r']:+.2f} "
                    f"alt {rows[-1]['alt']['trades']} / {rows[-1]['alt']['net_r']:+.2f} (end {iso(ends[-1])})")
            # convergence: first W from which every longer warm-up gives the dataset-start trace
            ref_fp = per_w[-1][1]
            conv = None
            for k in range(len(per_w)):
                if all(fp == ref_fp for _, fp, _ in per_w[k:]):
                    conv = per_w[k][0]
                    break
            traces_out[(comp, sn)] = {"converged_from_warmup_days": conv, "dataset_run": per_w[-1][2],
                                      "per_warmup_equal_to_dataset": {str(W): fp == ref_fp for W, fp, _ in per_w}}
    return rows, traces_out


def decide(cfg, rows):
    """research/35 Part A §2.5 feed decision on the sweep rows (default tie rule first)."""
    pc = cfg["parity"]
    out = {"rule": "research/35 Part A §2.5", "per_feed": {}}
    for comp in sorted({r["component"] for r in rows}):
        rs = [r for r in rows if r["component"] == comp and r["warmup_days"] == "dataset"]
        best = None
        for r in rs:
            m, a = r["main"], r["alt"]
            D = (abs(m["trades"] - pc["ref_trades"]) + abs(m["net_r"] - pc["ref_net_r"]) / 0.30
                 + abs(m["gross_r"] - pc["ref_gross_r"]) / 0.30 + abs(a["trades"] - pc["alt_ref_trades"])
                 + abs(a["net_r"] - pc["alt_ref_net_r"]) / 0.30 + abs(a["gross_r"] - pc["alt_ref_gross_r"]) / 0.30)
            if best is None or D < best["D"]:
                best = {"D": round(D, 4), "tie": r["tie"], "data_end_utc": r["data_end_utc"], "main": m, "alt": a}
        out["per_feed"][comp] = {
            "consistent_any": any(r["consistent"] for r in rs),
            "consistent_default_tie": any(r["consistent"] for r in rs if r["tie"] == DEFAULT_SEM),
            "consistent_ties": sorted({r["tie"] for r in rs if r["consistent"]}),
            "main_exact_any": any(r["main_exact"] for r in rs),
            "alt_exact_any": any(r["alt_exact"] for r in rs),
            "best": best}
    cons = [c for c, v in out["per_feed"].items() if v["consistent_any"]]
    if len(cons) == 1:
        out["selected"], out["branch"] = cons[0], "a: exactly one feed consistent"
    elif len(cons) > 1:
        out["selected"] = "mid" if "mid" in cons else min(cons, key=lambda c: out["per_feed"][c]["best"]["D"])
        out["branch"] = "b: several feeds consistent"
    else:
        out["selected"], out["branch"] = "mid", "c: no feed consistent -> documentary prior (FEED-LIMITED)"
    sel = out["per_feed"][out["selected"]]
    ties = sel["consistent_ties"]
    out["tie"] = DEFAULT_SEM if (DEFAULT_SEM in ties or not ties or len(ties) > 1) else ties[0]
    out["tie_reason"] = ("default kept: all tie rules consistent on the parity month" if len(ties) == len(SEMS)
                         else "default kept (Part A §2.3)" if DEFAULT_SEM in ties or len(ties) != 1
                         else "only consistent tie rule")
    return out


def finalize(cfg, dec, log=print, regression_warmup_days=90):
    """Freeze the parity-selected semantics and write the B0 reference traces + feed diffs."""
    pc = cfg["parity"]
    costs = Costs(cfg["costs"]["spread"], cfg["costs"]["slippage"])
    out = results_dir() / "parity"
    comp, tie = dec["selected"], dec["tie"]
    sem = SEMS[tie]
    w0, w1 = parse_utc(pc["window_start_utc"]), parse_utc(pc["window_end_utc"])
    alt0 = parse_utc(pc["alt_window_start_utc"])
    end = parse_utc(pc["tv_data_end_max_utc"])
    ds0 = parse_utc(cfg["data"]["start_utc"])
    runs = {}
    for c in cfg["data"]["components"]:
        bars = pipeline.bars_from_cache(cfg, c, ds0, end + BAR_MS).slice_until(end)
        ctx, trs = pipeline.engine_pass(bars, sem, with_htf=True)       # full run: all engines + HTF context
        runs[c] = {"main": pipeline.window_run(ctx, trs, w0, w1, costs, data_end_ms=end),
                   "alt": pipeline.window_run(ctx, trs, alt0, w1, costs, data_end_ms=end)}
        for k in ("main", "alt"):
            recs = runs[c][k].ledgers["B0"].recs
            trace.write_csv(recs, out / "traces" / f"B0_{k}_{c}.csv")
            trace.write_json(recs, out / "traces" / f"B0_{k}_{c}.json",
                             meta={"component": c, "tie": tie, "window": k, "engine_start_utc": iso(ds0),
                                   "data_end_utc": iso(end)})
        log(f"{c}: traces written")
    diffs = {}
    for c in cfg["data"]["components"]:
        if c == comp:
            continue
        rep = trace.diff(trace.rows(runs[comp]["main"].ledgers["B0"].recs), trace.rows(runs[c]["main"].ledgers["B0"].recs),
                         a_name=comp, b_name=c)
        diffs[f"{comp}_vs_{c}"] = {k: (len(v) if isinstance(v, list) else v) for k, v in rep.items() if k != "first_difference"}
        diffs[f"{comp}_vs_{c}"]["first_difference"] = rep["first_difference"]
        (out / f"feed_diff_main_{comp}_vs_{c}.txt").write_text(trace.format_diff(rep) + "\n")
    (out / "feed_diffs.json").write_text(json.dumps(diffs, indent=1, default=str))
    sm = summary(runs[comp]["main"])
    sa = summary(runs[comp]["alt"])
    fpm = fingerprint(runs[comp]["main"].ledgers["B0"].recs)
    fpa = fingerprint(runs[comp]["alt"].ledgers["B0"].recs)
    semj = {"pivot_left_strict": sem.pivot_left_strict, "pivot_right_strict": sem.pivot_right_strict}
    (results_dir() / "pine_semantics.json").write_text(json.dumps(semj, indent=1))
    ref = {
        "component": comp, "tie": tie, "pine_semantics": semj, "decision": dec,
        "engine_start_utc": iso(ds0), "regression_engine_start_utc": iso(w0 - regression_warmup_days * DAY_MS),
        "data_end_utc": iso(end), "window_utc": [pc["window_start_utc"], pc["window_end_utc"]],
        "alt_window_utc": [pc["alt_window_start_utc"], pc["window_end_utc"]],
        "tradingview_reference": {"main": {"trades": pc["ref_trades"], "net_r": pc["ref_net_r"], "gross_r": pc["ref_gross_r"],
                                           "net_pf": pc["ref_net_pf"]},
                                  "alt": {"trades": pc["alt_ref_trades"], "net_r": pc["alt_ref_net_r"],
                                          "gross_r": pc["alt_ref_gross_r"], "net_pf": pc["alt_ref_net_pf"]}},
        "b0": sm, "b0_alt": sa, "b0_trace_sha": fp_hash(fpm), "b0_alt_trace_sha": fp_hash(fpa),
        "match_at_reported_rounding": {
            "main": {"trades": sm["trades"] == pc["ref_trades"], "net_r": round(sm["net_r"], 2) == pc["ref_net_r"],
                     "gross_r": round(sm["gross_r"], 2) == pc["ref_gross_r"], "net_pf": round(sm["net_pf"], 2) == pc["ref_net_pf"]},
            "alt": {"trades": sa["trades"] == pc["alt_ref_trades"], "net_r": round(sa["net_r"], 2) == pc["alt_ref_net_r"],
                    "gross_r": round(sa["gross_r"], 2) == pc["alt_ref_gross_r"], "net_pf": round(sa["net_pf"], 2) == pc["alt_ref_net_pf"]}},
        "all_variants_main": {v: pipeline.parity_summary_v(runs[comp]["main"], v) for v in runs[comp]["main"].ledgers},
    }
    (out / "parity_reference.json").write_text(json.dumps(ref, indent=1, default=str))
    log(f"frozen: {comp} / {tie}; wrote pine_semantics.json and parity/parity_reference.json")
    return ref, runs


def run(cfg, log=print, components=None, sem_names=None, warmups=None):
    out = results_dir() / "parity"
    out.mkdir(parents=True, exist_ok=True)
    rows, conv = sweep(cfg, components, sem_names, warmups, log)
    (out / "parity_sweep.json").write_text(json.dumps(rows, indent=1))
    cv = {}
    for (comp, sn), c in conv.items():
        cv[f"{comp}|{sn}"] = {"converged_from_warmup_days": c["converged_from_warmup_days"],
                              "per_warmup_equal_to_dataset": c["per_warmup_equal_to_dataset"]}
        trace.write_csv(c["dataset_run"].ledgers["B0"].recs, out / "traces" / f"B0_{comp}_{sn}_dataset_end1310.csv")
    (out / "warmup_convergence.json").write_text(json.dumps(cv, indent=1))
    log(f"wrote {out/'parity_sweep.json'} and {out/'warmup_convergence.json'}")
    return rows, conv
