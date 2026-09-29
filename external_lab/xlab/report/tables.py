"""Markdown tables rendered from the committed research outputs (results/research/*), so the research
reports quote the machine-readable files instead of hand-typed numbers."""
from __future__ import annotations

import csv
import json
import math

from ..config import results_dir
from ..engine.constants import VARIANT_NAMES, VARIANTS


def _n(x, nd=3, sign=False):
    if x in ("", None):
        return "—"
    try:
        v = float(x)
    except (TypeError, ValueError):
        return str(x)
    if math.isnan(v):
        return "—"
    if math.isinf(v):
        return "∞"
    s = f"{v:+.{nd}f}" if sign else f"{v:.{nd}f}"
    return s.replace("-", "−")


def _rows(name):
    p = results_dir() / "research" / name
    return list(csv.DictReader(open(p))) if p.exists() else []


def md(header, rows):
    out = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    out += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(out)


def metrics_table(seg):
    R = _rows(f"{seg}_metrics.csv")
    head = ["Variant", "Trades (B / S)", "Net exp", "Gross exp", "Net ΣR", "Gross ΣR", "Net PF", "Max DD R",
            "Win %", "Avg win / loss", "Halves exp", "SE", "t"]
    rows = []
    for r in R:
        rows.append([f"{r['variant']} {VARIANT_NAMES[r['variant']].split(' ', 1)[1]}",
                     f"{r['trades']} ({r['buy_n']} / {r['sell_n']})", _n(r["net_exp"], 4, True), _n(r["gross_exp"], 4, True),
                     _n(r["net_total"], 1, True), _n(r["gross_total"], 1, True), _n(r["net_pf"], 3), _n(r["max_dd_r"], 1),
                     _n(r["win_pct"], 1), f"{_n(r['avg_win'], 3, True)} / {_n(r['avg_loss'], 3, True)}",
                     f"{_n(r['half1_exp'], 3, True)} / {_n(r['half2_exp'], 3, True)}", _n(r["se"], 4), _n(r["t_approx"], 2, True)])
    return md(head, rows)


def paired_table(seg):
    R = _rows(f"{seg}_metrics.csv")
    head = ["Variant", "ΔR vs B0", "Δ exp", "SEΔ", "zΔ", "Introduced (n / ΣR)", "Removed (n / ΣR)", "Changed common (n / ΔR)",
            "ΔR w/o best-5 diffs"]
    rows = []
    for r in R:
        if r["variant"] == "B0":
            continue
        rows.append([r["variant"], _n(r["dR_vs_B0"], 1, True), _n(r["dExp_vs_B0"], 4, True), _n(r["se_dR"], 1),
                     _n(r["z_dR"], 2, True), f"{r['introduced_n']} / {_n(r['introduced_sumR'], 1, True)}",
                     f"{r['removed_n']} / {_n(r['removed_sumR'], 1, True)}",
                     f"{r['changed_common_n']} / {_n(r['changed_common_dR'], 1, True)}", _n(r["dR_wo_best5_pos_diffs"], 1, True)])
    return md(head, rows)


def side_table(seg):
    R = _rows(f"{seg}_metrics.csv")
    head = ["Variant", "BUY n / exp (SE)", "SELL n / exp (SE)", "Exp w/o best 5", "AMBIG (n / upper-bound exp)"]
    return md(head, [[r["variant"], f"{r['buy_n']} / {_n(r['buy_exp'], 4, True)} ({_n(r['buy_se'], 4)})",
                      f"{r['sell_n']} / {_n(r['sell_exp'], 4, True)} ({_n(r['sell_se'], 4)})", _n(r["exp_wo_best5"], 4, True),
                      f"{r['ambiguous']} / {_n(r['ambig_upper_exp'], 4, True)}"] for r in R])


def cost_table(seg):
    R = _rows(f"{seg}_cost_stress.csv")
    head = ["Variant"] + [c for c in dict.fromkeys(r["cost"] for r in R)]
    by = {}
    for r in R:
        cell = f"{_n(r['net_exp'], 4, True)} (ΣR {_n(r['net_total'], 1, True)}, PF {_n(r['net_pf'], 3)})"
        if r["variant"] != "B0":
            cell += f"; ΔR {_n(r['dR_vs_B0'], 1, True)}, z {_n(r['z_dR'], 2, True)}"
        by.setdefault(r["variant"], []).append(cell)
    return md(head, [[v] + by[v] for v in VARIANTS if v in by])


def breakeven_table(seg):
    R = _rows(f"{seg}_metrics.csv")
    head = ["Variant", "Avg cost / trade (R)", "Net exp @0.75", "Net exp @1.00+0.10", "Breakeven spread"]
    return md(head, [[r["variant"], _n(r["avg_cost"], 4), _n(r["net_exp_075"], 4, True), _n(r["net_exp_100_010"], 4, True),
                      _n(r["breakeven_spread"], 3, True)] for r in R])


def walkaway_table(seg, v="B0"):
    R = _rows(f"walkaway/{seg}_{v}_walkaway.csv")
    head = ["Exit", "n (done)", "WA1", "WA3", "WA6", "WA12", "Post MFE12", "Post MAE12", "Target later %", "Stop later %"]
    return md(head, [[r["exit_type"], f"{r['n']} ({r['done']})", _n(r["wa1"], 3, True), _n(r["wa3"], 3, True),
                      _n(r["wa6"], 3, True), _n(r["wa12"], 3, True), _n(r["best12"], 3), _n(r["worst12"], 3),
                      _n(r["target_later_pct"], 1), _n(r["stop_later_pct"], 1)] for r in R if r["n"] != "0"])


def bucket_table(seg, v="B0", side="ALL"):
    R = [r for r in _rows(f"buckets/{seg}_{v}_buckets.csv") if r["side"] == side]
    head = ["Dimension", "Bucket", "n", "Net exp", "SE", "z vs segment", "ΣR"]
    return md(head, [[r["dimension"], r["bucket"], r["n"], _n(r["net_exp"], 4, True), _n(r["se"], 4),
                      _n(r["z_vs_segment"], 2, True), _n(r["sum_r"], 1, True)] for r in R if r["n"] != "0"])


def reports(seg):
    p = results_dir() / "research" / f"{seg}_summary.json"
    if not p.exists():
        p = results_dir() / "research" / f"{seg}_variants.json"
        return json.loads(p.read_text())["reports"]
    return json.loads(p.read_text())["reports"]


def all_tables(seg):
    return {"metrics": metrics_table(seg), "paired": paired_table(seg), "sides": side_table(seg), "cost": cost_table(seg),
            "breakeven": breakeven_table(seg), "walkaway": walkaway_table(seg), "buckets": bucket_table(seg)}
