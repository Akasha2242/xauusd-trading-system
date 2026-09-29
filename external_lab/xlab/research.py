"""DEV / VAL / OOS research runs and machine-readable outputs (research/23 + research/30 protocol).

stage "devval": DEV and VAL windows (independent runs), DEV+VAL = union of the two segment runs,
                pre-registered rules, written decision (results/decision_devval.json) — must be
                committed before OOS.
stage "oos":    OOS window once; confirmation of PROGRESS candidates; final PASS / HOLD / REJECT.

The feed component and Pine semantics are the ones frozen by the parity gate
(results/parity/parity_reference.json, results/pine_semantics.json); nothing is re-selected here.
"""
from __future__ import annotations

import csv
import json
import math
from dataclasses import replace
from pathlib import Path

from . import pipeline
from .analysis import diagnostics, rules, stats
from .config import Costs, PineSemantics, fmt_utc, parse_utc, results_dir
from .engine.constants import EX_TIME, SRC_NAMES, VARIANT_NAMES, VARIANTS
from .trace import trace

COST_SCEN = [("BASE 0.50/0.00", 0.50, 0.00), ("STRESS 0.75/0.00", 0.75, 0.00), ("HIGHER 1.00/0.10", 1.00, 0.10)]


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


def frozen_semantics():
    ref = results_dir() / "parity" / "parity_reference.json"
    if not ref.exists():
        raise SystemExit("parity gate not frozen: results/parity/parity_reference.json missing")
    r = json.loads(ref.read_text())
    return r["component"], PineSemantics(**r["pine_semantics"])


def _write_rows(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("")
        return
    keys = list(rows[0].keys())
    for r in rows[1:]:
        for k in r:
            if k not in keys:
                keys.append(k)
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: _fmt(v) for k, v in r.items()})


def _fmt(v):
    if isinstance(v, float):
        if math.isnan(v):
            return ""
        if math.isinf(v):
            return "inf"
        return round(v, 6)
    return v


def restate(recs, spread, slip):
    """Same trades, net R recomputed at another cost assumption (costs never change which trades exist:
    the plan gate d*(rtcClose - inv) + spread > 0 is always true for a valid plan)."""
    out = []
    for r in recs:
        if r.net == r.net:
            out.append(replace(r, net=stats.net_at(r, spread, slip)))
        else:
            out.append(r)
    return out


def metric_row(seg, v, m: stats.Metrics, p: stats.Paired | None, extra=None):
    row = {"segment": seg, "variant": v, "name": VARIANT_NAMES[v], "trades": m.n, "buy_n": m.buy_n, "sell_n": m.sell_n,
           "net_exp": m.net_exp, "gross_exp": m.gross_exp, "net_total": m.total_net, "gross_total": m.total_gross,
           "net_pf": m.net_pf, "gross_pf": m.gross_pf, "max_dd_r": m.max_dd, "win_pct": m.win_pct,
           "avg_win": m.avg_win, "avg_loss": m.avg_loss, "sd": m.sd, "se": m.se, "t_approx": m.t_approx,
           "half1_exp": m.half1_exp, "half2_exp": m.half2_exp, "exp_wo_best5": m.exp_wo_best5,
           "buy_exp": m.buy_exp, "sell_exp": m.sell_exp, "buy_se": m.buy_se, "sell_se": m.sell_se,
           "net_exp_075": m.net_075, "net_exp_100_010": m.net_100_010, "breakeven_spread": m.breakeven_spread,
           "avg_cost": m.avg_cost, "ambiguous": m.ambiguous, "ambig_upper_exp": m.ambig_upper_exp,
           "time_exits": m.time_exits}
    if p is not None:
        row.update({"dR_vs_B0": p.dR, "dExp_vs_B0": p.dExp, "introduced_n": p.nI, "introduced_sumR": p.sI,
                    "removed_n": p.nR, "removed_sumR": p.sR, "changed_common_n": p.nC, "changed_common_dR": p.sC,
                    "common_n": p.nCommon, "se_dR": p.se, "z_dR": p.z,
                    "dR_wo_best5_pos_diffs": stats.dr_without_best5(p),
                    "dR_wo_best5_incl_removed": stats.dr_without_best5(p, include_removed=True)})
    else:
        row.update({"dR_vs_B0": "", "dExp_vs_B0": "", "z_dR": ""})
    if extra:
        row.update(extra)
    return row


def cost_rows(seg, recs_by_v):
    rows = []
    for nm, sp, sl in COST_SCEN:
        R = {v: restate(recs_by_v[v], sp, sl) for v in VARIANTS}
        c = Costs(sp, sl)
        mb = stats.metrics(R["B0"], c)
        for v in VARIANTS:
            m = stats.metrics(R[v], c)
            p = stats.paired(R[v], R["B0"], mb.sd) if v != "B0" else None
            rows.append({"segment": seg, "cost": nm, "spread": sp, "slippage": sl, "variant": v, "trades": m.n,
                         "net_exp": m.net_exp, "net_total": m.total_net, "net_pf": m.net_pf, "max_dd_r": m.max_dd,
                         "dR_vs_B0": p.dR if p else "", "dExp_vs_B0": p.dExp if p else "", "se_dR": p.se if p else "",
                         "z_dR": p.z if p else ""})
    return rows


def variant_reports(seg, recs_by_v, b0_recs, tr, ctx, W):
    """research/30 per-variant reporting requirements (T2 §3, T4 §6, T5 §7) + knock-on."""
    out = {}
    bb = stats.valid(b0_recs)
    nb = len(bb)
    p2 = stats.paired(recs_by_v["T2"], b0_recs)
    out["T2"] = {"b0_trades": nb, "b0_signals_removed_n": p2.nR, "b0_signals_removed_share": (p2.nR / nb) if nb else None,
                 "removed_net_sumR_in_B0": p2.sR}
    bmap = {r.key: r for r in bb}
    te = [r for r in stats.valid(recs_by_v["T4"]) if r.code == EX_TIME]
    out["T4"] = {"time_exits_n": len(te), "time_exits_net_sumR": sum(r.net for r in te),
                 "b0_net_on_same_trades": sum(bmap[r.key].net for r in te if r.key in bmap),
                 "time_exits_without_b0_counterpart": sum(1 for r in te if r.key not in bmap)}
    a, b = W
    t5 = stats.valid(recs_by_v["T5"])
    by_origin = {}
    for r in t5:
        k = SRC_NAMES[r.src]
        d = by_origin.setdefault(k, {"n": 0, "sumR": 0.0})
        d["n"] += 1
        d["sumR"] += r.net
    for d in by_origin.values():
        d["exp"] = d["sumR"] / d["n"] if d["n"] else None
    confs = {}
    for i, src, _d in tr["C"].confs:
        if a <= ctx.time[i] <= b:
            confs[SRC_NAMES[src]] = confs.get(SRC_NAMES[src], 0) + 1
    ad = {}
    for i, src in tr["C"].adopts:
        if a <= ctx.time[i] <= b:
            ad[SRC_NAMES[src]] = ad.get(SRC_NAMES[src], 0) + 1
    out["T5"] = {"adoptions_by_origin": ad, "breakouts_by_origin": confs, "trades_by_origin": by_origin}
    # engine no-plan RTC holds inside the window (descriptive; research/36 §lock-ups)
    out["engine_B_rtc_no_plan_in_window"] = sum(1 for i in tr["B"].rtcNoPlan if a <= ctx.time[i] <= b)
    return out


def lockup_stats(ctx, tr, W):
    """Bars inside the window during which engine eB held an RTC-confirmed setup that produced no trade plan
    (it can end only by invalidation or its final target, so no new setup can form meanwhile)."""
    a, b = W
    t = tr["B"]
    held = 0
    runs = []
    s = None
    noplan = False
    for i in range(ctx.n):
        inside = a <= ctx.time[i] <= b
        on = t.setRtc[i] and t.setDir[i] != 0
        if on and s is None:
            s = i
            noplan = not (t.buyPlan[i] or t.sellPlan[i])
        if (not on) and s is not None:
            if noplan:
                runs.append((s, i - 1))
            s = None
        if on and noplan and inside:
            held += 1
    if s is not None and noplan:
        runs.append((s, ctx.n - 1))
    inwin = [(x, y) for x, y in runs if ctx.time[y] >= a and ctx.time[x] <= b]
    longest = sorted(inwin, key=lambda r: -(r[1] - r[0]))[:5]
    nbars = sum(1 for i in range(ctx.n) if a <= ctx.time[i] <= b)
    return {"bars_in_window": nbars, "bars_held_by_no_plan_rtc": held,
            "share_pct": 100.0 * held / nbars if nbars else None, "episodes": len(inwin),
            "longest": [{"from": fmt_utc(ctx.time[x]), "to": fmt_utc(ctx.time[y]), "bars": y - x + 1} for x, y in longest]}


def segment_outputs(name, run, costs, outdir: Path, ctx, tr, W):
    """Metric tables, paired table, cost stress, traces, buckets, walk-away for one segment run."""
    tab = pipeline.variant_table(run, costs)
    recs = {v: run.ledgers[v].recs for v in VARIANTS}
    rep = variant_reports(name, recs, recs["B0"], tr, ctx, W)
    rep["lockups"] = lockup_stats(ctx, tr, W)
    tab["reports"] = rep
    (outdir / f"{name}_variants.json").write_text(pipeline.dumps(tab))
    for v in VARIANTS:
        trace.write_csv(recs[v], outdir / "traces" / f"{name}_{v}.csv")
        _write_rows(outdir / "buckets" / f"{name}_{v}_buckets.csv", diagnostics.buckets(recs[v]))
        _write_rows(outdir / "walkaway" / f"{name}_{v}_walkaway.csv", diagnostics.walkaway(recs[v]))
    _write_rows(outdir / f"{name}_cost_stress.csv", cost_rows(name, recs))
    return tab, rep


def _rows_for(seg, M, P):
    return [metric_row(seg, v, M[v], P.get(v)) for v in VARIANTS]


def gate12(dev_recs, val_recs):
    """research/30 §12 descriptive-to-rule gate, evaluated on DEV and VAL separately (never a filter)."""
    bd = {(r["side"], r["dimension"], r["bucket"]): r for r in diagnostics.buckets(dev_recs)}
    bv = {(r["side"], r["dimension"], r["bucket"]): r for r in diagnostics.buckets(val_recs)}
    out = []
    for k in bd:
        a, b = bd[k], bv.get(k)
        if b is None:
            continue
        za, zb = a["z_vs_segment"], b["z_vs_segment"]
        ok = (a["n"] >= 30 and b["n"] >= 30 and za == za and zb == zb and abs(za) > 2 and abs(zb) > 2
              and (za > 0) == (zb > 0))
        out.append({"side": k[0], "dimension": k[1], "bucket": k[2], "dev_n": a["n"], "dev_exp": a["net_exp"],
                    "dev_z": za, "val_n": b["n"], "val_exp": b["net_exp"], "val_z": zb, "meets_s12_gate": ok})
    return out


def run(cfg, stage, component=None, log=print):
    seg, W = _windows()
    comp, sem = frozen_semantics()
    if component and component != comp:
        raise SystemExit(f"REFUSED: component {component!r} differs from the parity-frozen component {comp!r} "
                         "(research/34 §4 #14: no re-selection on long history)")
    costs = Costs(cfg["costs"]["spread"], cfg["costs"]["slippage"])
    out = results_dir() / "research"
    out.mkdir(parents=True, exist_ok=True)
    bars = pipeline.bars_from_cache(cfg, comp, parse_utc(cfg["data"]["start_utc"]), parse_utc(cfg["data"]["end_utc"]))
    log(f"bars {len(bars)} ({comp}, {sem}); running engines")
    ctx, traces = pipeline.engine_pass(bars, sem, progress=lambda i, n: log(f"engine {i}/{n}"))
    meta = {"component": comp, "pine_semantics": sem.__dict__, "engine_start_utc": fmt_utc(bars.time[0]),
            "data_last_bar_utc": fmt_utc(bars.time[-1]), "segments": seg, "costs": costs.__dict__}
    if stage in ("dev", "val"):
        k = stage.upper()
        r = pipeline.window_run(ctx, traces, *W[k], costs)
        _t, rep = segment_outputs(k, r, costs, out, ctx, traces, W[k])
        mk = {v: stats.metrics(r.ledgers[v].recs, costs) for v in VARIANTS}
        pk = {v: stats.paired(r.ledgers[v].recs, r.ledgers["B0"].recs, mk["B0"].sd) for v in VARIANTS[1:]}
        _write_rows(out / f"{k}_metrics.csv", _rows_for(k, mk, pk))
        (out / f"{k}_summary.json").write_text(pipeline.dumps(
            {"meta": meta, "metrics": {v: mk[v].dict() for v in VARIANTS}, "paired": {v: pk[v].dict() for v in pk},
             "reports": rep, "absolute_checks_this_segment_alone": {v: rules.absolute_checks(mk[v]) for v in VARIANTS}}))
        log(f"{k} written: results/research/{k}_* — commit before the next stage")
        return mk
    if stage == "devval":
        runs = {k: pipeline.window_run(ctx, traces, *W[k], costs) for k in ("DEV", "VAL")}
        reps = {}
        for k in runs:
            committed = (out / f"{k}_metrics.csv").read_text()
            mk = {v: stats.metrics(runs[k].ledgers[v].recs, costs) for v in VARIANTS}
            pk = {v: stats.paired(runs[k].ledgers[v].recs, runs[k].ledgers["B0"].recs, mk["B0"].sd) for v in VARIANTS[1:]}
            _write_rows(out / f"{k}_metrics.csv", _rows_for(k, mk, pk))
            if (out / f"{k}_metrics.csv").read_text() != committed:
                raise SystemExit(f"REFUSED: re-derived {k} results differ from the committed {k}_metrics.csv")
            reps[k] = json.loads((out / f"{k}_summary.json").read_text())["reports"]
        dv = {v: runs["DEV"].ledgers[v].recs + runs["VAL"].ledgers[v].recs for v in VARIANTS}
        m = {k: {v: stats.metrics(runs[k].ledgers[v].recs, costs) for v in VARIANTS} for k in runs}
        m["DEVVAL"] = {v: stats.metrics(dv[v], costs) for v in VARIANTS}
        sdb = {k: m[k]["B0"].sd for k in m}
        p = {k: {v: stats.paired(runs[k].ledgers[v].recs, runs[k].ledgers["B0"].recs, sdb[k]) for v in VARIANTS[1:]} for k in runs}
        p["DEVVAL"] = {v: stats.paired(dv[v], dv["B0"], sdb["DEVVAL"]) for v in VARIANTS[1:]}
        _write_rows(out / "DEVVAL_metrics.csv", _rows_for("DEVVAL", m["DEVVAL"], p["DEVVAL"]))
        _write_rows(out / "DEVVAL_cost_stress.csv", cost_rows("DEVVAL", dv))
        _write_rows(out / "DEVVAL_s12_gate_B0.csv", gate12(runs["DEV"].ledgers["B0"].recs, runs["VAL"].ledgers["B0"].recs))
        dec = {"B0": rules.evaluate_b0(m["DEV"]["B0"], m["VAL"]["B0"], m["DEVVAL"]["B0"], dv["B0"])}
        for v in VARIANTS[1:]:
            dec[v] = rules.evaluate_candidate(v, m["DEV"][v], m["VAL"][v], m["DEVVAL"][v], m["DEV"]["B0"], m["VAL"]["B0"],
                                              m["DEVVAL"]["B0"], p["DEV"][v], p["VAL"][v], p["DEVVAL"][v], dv[v], dv["B0"])
        indep = {k: {v: rules.absolute_checks(m[k][v]) for v in VARIANTS} for k in ("DEV", "VAL")}
        summary = {"meta": meta, "metrics": {k: {v: m[k][v].dict() for v in VARIANTS} for k in m},
                   "paired": {k: {v: p[k][v].dict() for v in VARIANTS[1:]} for k in p},
                   "reports": reps, "independent_segment_absolute_checks": indep,
                   "decisions": {v: dec[v].__dict__ for v in dec}}
        (out / "devval_summary.json").write_text(pipeline.dumps(summary))
        (results_dir() / "decision_devval.json").write_text(pipeline.dumps(
            {"meta": meta, "decisions": {v: {"stage": dec[v].stage, "reject_reasons": dec[v].reject_reasons,
                                              "rules": dec[v].rules, "t1_live_touch_allowed": dec[v].t1_live_touch_allowed,
                                              "notes": dec[v].notes[:1]} for v in dec}}))
        log("DEV+VAL decision written: results/decision_devval.json — commit it before running OOS")
        return summary
    runs = {"OOS": pipeline.window_run(ctx, traces, *W["OOS"], costs)}
    _t, rep = segment_outputs("OOS", runs["OOS"], costs, out, ctx, traces, W["OOS"])
    mo = {v: stats.metrics(runs["OOS"].ledgers[v].recs, costs) for v in VARIANTS}
    po = {v: stats.paired(runs["OOS"].ledgers[v].recs, runs["OOS"].ledgers["B0"].recs, mo["B0"].sd) for v in VARIANTS[1:]}
    _write_rows(out / "OOS_metrics.csv", _rows_for("OOS", mo, po))
    dvj = json.loads((results_dir() / "decision_devval.json").read_text())["decisions"]
    final = {}
    for v in VARIANTS:
        d = rules.Decision(variant=v, stage=dvj[v]["stage"], final=("REJECT" if dvj[v]["stage"] == "REJECT" else "HOLD"))
        rules.confirm_oos(d, mo[v], po.get(v))
        final[v] = {"devval_stage": d.stage, "final": d.final, "oos_checks": d.oos,
                    "devval_reject_reasons": dvj[v]["reject_reasons"],
                    "t1_live_touch_allowed": dvj[v].get("t1_live_touch_allowed")}
    summary = {"meta": meta, "metrics": {v: mo[v].dict() for v in VARIANTS}, "paired": {v: po[v].dict() for v in po},
               "reports": rep, "final": final}
    (out / "oos_summary.json").write_text(pipeline.dumps(summary))
    (results_dir() / "final_decisions.json").write_text(pipeline.dumps(final))
    _write_rows(results_dir() / "final_decisions.csv",
                [{"variant": v, "name": VARIANT_NAMES[v], "devval_stage": final[v]["devval_stage"], "final": final[v]["final"],
                  "t1_live_touch_allowed": final[v]["t1_live_touch_allowed"] if v == "T1" else "",
                  "devval_reject_reasons": "; ".join(final[v]["devval_reject_reasons"])} for v in VARIANTS])
    return summary
