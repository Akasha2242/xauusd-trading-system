"""DEV / VAL / OOS research runs and machine-readable outputs (research/23 + research/30 protocol).

stage "devval": DEV and VAL windows, DEV+VAL = union of the two segment runs, pre-registered rules,
                written decision (results/decision_devval.json) — must be committed before OOS.
stage "oos":    OOS window once; confirmation of PROGRESS candidates; final PASS / HOLD / REJECT.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

from . import pipeline
from .analysis import diagnostics, rules, stats
from .config import Costs, PineSemantics, load_config, parse_utc, results_dir
from .engine.constants import VARIANTS
from .trace import trace


def _windows():
    p = results_dir() / "segments.json"
    if not p.exists():
        raise SystemExit("segments not frozen: run `xlab segments` first")
    seg = json.loads(p.read_text())
    w = {}
    for k in ("dev", "val", "oos"):
        a, b = seg[k]
        w[k.upper()] = (parse_utc(a), parse_utc(b) - 1)   # Pine: time <= end
    return seg, w


def _write_rows(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("")
        return
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        for r in rows:
            w.writerow(r)


def segment_outputs(name, run, costs, outdir: Path):
    """Metric table, paired table, traces, buckets and walk-away for one segment run."""
    tab = pipeline.variant_table(run, costs)
    (outdir / f"{name}_variants.json").write_text(pipeline.dumps(tab))
    for v in VARIANTS:
        recs = run.ledgers[v].recs
        trace.write_csv(recs, outdir / "traces" / f"{name}_{v}.csv")
        _write_rows(outdir / "buckets" / f"{name}_{v}_buckets.csv", diagnostics.buckets(recs))
        _write_rows(outdir / "walkaway" / f"{name}_{v}_walkaway.csv", diagnostics.walkaway(recs))
    return tab


def run(cfg, stage, component, log=print):
    seg, W = _windows()
    costs = Costs(cfg["costs"]["spread"], cfg["costs"]["slippage"])
    out = results_dir() / "research"
    out.mkdir(parents=True, exist_ok=True)
    bars = pipeline.bars_from_cache(cfg, component, parse_utc(cfg["data"]["start_utc"]), parse_utc(cfg["data"]["end_utc"]))
    log(f"bars {len(bars)} ({component}); running engines")
    ctx, traces = pipeline.engine_pass(bars, PineSemantics(**json.loads((results_dir() / "pine_semantics.json").read_text()))
                                       if (results_dir() / "pine_semantics.json").exists() else None,
                                       progress=lambda i, n: log(f"engine {i}/{n}"))
    if stage == "devval":
        runs = {k: pipeline.window_run(ctx, traces, *W[k], costs) for k in ("DEV", "VAL")}
        tabs = {k: segment_outputs(k, runs[k], costs, out) for k in runs}
        dv = {v: runs["DEV"].ledgers[v].recs + runs["VAL"].ledgers[v].recs for v in VARIANTS}
        m = {k: {v: stats.metrics(runs[k].ledgers[v].recs, costs) for v in VARIANTS} for k in runs}
        m["DEVVAL"] = {v: stats.metrics(dv[v], costs) for v in VARIANTS}
        sdb = {k: m[k]["B0"].sd for k in m}
        p = {k: {v: stats.paired(runs[k].ledgers[v].recs, runs[k].ledgers["B0"].recs, sdb[k]) for v in VARIANTS[1:]} for k in runs}
        p["DEVVAL"] = {v: stats.paired(dv[v], dv["B0"], sdb["DEVVAL"]) for v in VARIANTS[1:]}
        dec = {"B0": rules.evaluate_b0(m["DEV"]["B0"], m["VAL"]["B0"], m["DEVVAL"]["B0"], dv["B0"])}
        for v in VARIANTS[1:]:
            dec[v] = rules.evaluate_candidate(v, m["DEV"][v], m["VAL"][v], m["DEVVAL"][v], m["DEV"]["B0"], m["VAL"]["B0"],
                                              m["DEVVAL"]["B0"], p["DEV"][v], p["VAL"][v], p["DEVVAL"][v], dv[v], dv["B0"])
        summary = {"segments": seg, "component": component,
                   "metrics": {k: {v: m[k][v].dict() for v in VARIANTS} for k in m},
                   "paired": {k: {v: p[k][v].dict() for v in VARIANTS[1:]} for k in p},
                   "decisions": {v: dec[v].__dict__ for v in dec}}
        (out / "devval_summary.json").write_text(pipeline.dumps(summary))
        (results_dir() / "decision_devval.json").write_text(pipeline.dumps(
            {v: {"stage": dec[v].stage, "reject_reasons": dec[v].reject_reasons, "rules": dec[v].rules,
                 "t1_live_touch_allowed": dec[v].t1_live_touch_allowed} for v in dec}))
        log("DEV+VAL decision written: results/decision_devval.json — commit it before running OOS")
        return summary
    runs = {"OOS": pipeline.window_run(ctx, traces, *W["OOS"], costs)}
    segment_outputs("OOS", runs["OOS"], costs, out)
    mo = {v: stats.metrics(runs["OOS"].ledgers[v].recs, costs) for v in VARIANTS}
    po = {v: stats.paired(runs["OOS"].ledgers[v].recs, runs["OOS"].ledgers["B0"].recs, mo["B0"].sd) for v in VARIANTS[1:]}
    dv = json.loads((results_dir() / "decision_devval.json").read_text())
    final = {}
    for v in VARIANTS:
        d = rules.Decision(variant=v, stage=dv[v]["stage"], final=("REJECT" if dv[v]["stage"] == "REJECT" else "HOLD"))
        rules.confirm_oos(d, mo[v], po.get(v))
        final[v] = {"devval_stage": d.stage, "final": d.final, "oos_checks": d.oos}
    summary = {"component": component, "metrics": {v: mo[v].dict() for v in VARIANTS},
               "paired": {v: po[v].dict() for v in po}, "final": final}
    (out / "oos_summary.json").write_text(pipeline.dumps(summary))
    return summary
