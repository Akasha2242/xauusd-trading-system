"""Trade trace export (CSV / JSON) and the automated trace-diff tool.

Trace columns follow the DEEP LAB / PHASE2 TRADE TRACE page (research/33 §7) plus exact timestamps.
The diff aligns two traces by signal time + side and reports the FIRST differing signal and every
missing / extra trade, different level, plan (stop/TP1/TP2/zone), fill, exit and R.
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

from ..config import fmt_utc
from ..engine.constants import EX_NAMES, SRC_NAMES

BAR_MS = 300_000
COLS = ["trade", "signal_bar_open_utc", "signal_close_utc", "side", "origin", "level", "trigger", "zone_bot",
        "zone_top", "stop", "tp1", "tp2", "target", "fill_utc", "fill_price", "exit_type", "exit_utc", "exit_price",
        "risk", "gross_r", "net_r", "session", "key"]


def _f(x, nd=3):
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return ""
    return round(float(x), nd)


def rows(recs):
    out = []
    for k, r in enumerate(recs, 1):
        out.append({
            "trade": k,
            "signal_bar_open_utc": fmt_utc(r.sigTime),
            "signal_close_utc": fmt_utc(r.sigTime + BAR_MS),
            "side": "BUY" if r.dir == 1 else "SELL",
            "origin": SRC_NAMES.get(r.src, "?"),
            "level": _f(r.level), "trigger": _f(r.trig), "zone_bot": _f(r.zBot), "zone_top": _f(r.zTop),
            "stop": _f(r.stop), "tp1": _f(r.tp1), "tp2": _f(r.tp2), "target": _f(r.target),
            "fill_utc": fmt_utc(r.fillTime), "fill_price": _f(r.fillPx),
            "exit_type": EX_NAMES.get(r.code, "?"), "exit_utc": fmt_utc(r.exitTime), "exit_price": _f(r.exitPx),
            "risk": _f(r.risk), "gross_r": _f(r.gross, 4), "net_r": _f(r.net, 4),
            "session": r.sess, "key": r.key,
        })
    return out


def write_csv(recs, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLS)
        w.writeheader()
        for row in rows(recs):
            w.writerow(row)


def write_json(recs, path, meta=None):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as fh:
        json.dump({"meta": meta or {}, "trades": rows(recs)}, fh, indent=1)


def read_csv(path):
    with open(path) as fh:
        return list(csv.DictReader(fh))


def _num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def diff(a_rows, b_rows, price_tol=0.0015, r_tol=0.005, a_name="A", b_name="B"):
    """Compare two traces (lists of dict rows with the COLS names; TradingView exports can be mapped to
    the same columns). Returns a report dict with the first differing signal and categorized lists."""
    def key(r):
        return (r["signal_bar_open_utc"], r["side"])
    amap = {key(r): r for r in a_rows}
    bmap = {key(r): r for r in b_rows}
    allk = sorted(set(amap) | set(bmap))
    rep = {"missing_in_" + b_name: [], "extra_in_" + b_name: [], "level": [], "plan": [], "fill": [], "exit": [], "r": []}
    first = None
    for k in allk:
        ra, rb = amap.get(k), bmap.get(k)
        cats = []
        if rb is None:
            rep["missing_in_" + b_name].append(k)
            cats.append("missing")
        elif ra is None:
            rep["extra_in_" + b_name].append(k)
            cats.append("extra")
        else:
            def neq(f, tol=price_tol):
                x, y = _num(ra.get(f)), _num(rb.get(f))
                if x is None and y is None:
                    return False
                if x is None or y is None:
                    return True
                return abs(x - y) > tol
            if neq("level") or neq("trigger") or ra.get("origin") != rb.get("origin"):
                rep["level"].append(k)
                cats.append("level")
            if any(neq(f) for f in ("stop", "tp1", "tp2", "zone_bot", "zone_top")):
                rep["plan"].append(k)
                cats.append("plan")
            if ra.get("fill_utc") != rb.get("fill_utc") or neq("fill_price"):
                rep["fill"].append(k)
                cats.append("fill")
            if ra.get("exit_type") != rb.get("exit_type") or ra.get("exit_utc") != rb.get("exit_utc") or neq("exit_price"):
                rep["exit"].append(k)
                cats.append("exit")
            if neq("gross_r", r_tol) or neq("net_r", r_tol):
                rep["r"].append(k)
                cats.append("R")
        if cats and first is None:
            first = {"signal": k, "categories": cats, a_name: ra, b_name: rb}
    rep["first_difference"] = first
    rep["n_" + a_name] = len(a_rows)
    rep["n_" + b_name] = len(b_rows)
    rep["identical"] = first is None
    return rep


def format_diff(rep):
    lines = []
    keys = [k for k in rep if k.startswith("n_")]
    lines.append("trace diff: " + ", ".join(f"{k[2:]}={rep[k]}" for k in keys))
    if rep["identical"]:
        lines.append("IDENTICAL (within tolerance)")
        return "\n".join(lines)
    fd = rep["first_difference"]
    lines.append(f"FIRST DIFFERENCE at signal {fd['signal'][0]} {fd['signal'][1]}: {', '.join(fd['categories'])}")
    for k, v in rep.items():
        if isinstance(v, list) and v:
            lines.append(f"  {k}: {len(v)}  e.g. {v[:5]}")
    return "\n".join(lines)
