"""Command-line runner.

  xlab download       cache OANDA M5 + M1 (bid/mid/ask) for [data.start_utc, data.end_utc)
  xlab integrity      data integrity report (duplicates, gaps, OHLC, M1 vs M5, spreads)
  xlab parity         automated parity gate on the reference month (feeds x pivot tie rules x data end)
  xlab segments       compute and freeze DEV / VAL / OOS boundaries (research/23 §3)
  xlab research --stage devval   DEV and VAL runs + written DEV+VAL decision
  xlab research --stage oos      OOS run (refused unless the DEV+VAL decision file is committed)
  xlab trace-diff A.csv B.csv    automated trade-trace diff
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time

from .config import Costs, PineSemantics, load_config, parse_utc, results_dir

BAR_MS = 300_000


def _log(msg):
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def cmd_download(cfg, args):
    from .data import store
    a = parse_utc(args.start or cfg["data"]["start_utc"])
    b = parse_utc(args.end or cfg["data"]["end_utc"])
    store.download(cfg, a, b, grans=args.gran or None, force=args.force, log=_log)


def cmd_integrity(cfg, args):
    from .data import integrity, store
    rep = {}
    m5 = store.load(cfg, "M5")
    rep["M5"] = integrity.check(m5, 5, "M5")
    m1 = store.load(cfg, "M1")
    rep["M1"] = integrity.check(m1, 1, "M1")
    rep["M1_vs_M5"] = [integrity.m1_vs_m5(m1, m5, c) for c in ("bid", "mid", "ask")]
    out = results_dir() / "data_integrity.json"
    out.write_text(json.dumps(rep, indent=1))
    _log(f"wrote {out}")


def cmd_parity(cfg, args):
    """Parity gate: B0 on the reference window for each feed component and each pivot tie rule, with
    the chart's data end swept across the window in which the verified TradingView runs were made."""
    from . import pipeline
    from .trace import trace
    pc = cfg["parity"]
    w0, w1 = parse_utc(pc["window_start_utc"]), parse_utc(pc["window_end_utc"])
    alt0 = parse_utc(pc["alt_window_start_utc"])
    e_min, e_max = parse_utc(pc["tv_data_end_min_utc"]), parse_utc(pc["tv_data_end_max_utc"])
    warm = parse_utc(args.engine_start) if args.engine_start else parse_utc(cfg["data"]["start_utc"])
    comps = args.components or cfg["data"]["components"]
    sems = [PineSemantics(True, False), PineSemantics(True, True), PineSemantics(False, False), PineSemantics(False, True)]
    ends = list(range(e_min, e_max + 1, BAR_MS))
    out = []
    for comp in comps:
        full = pipeline.bars_from_cache(cfg, comp, warm, e_max + BAR_MS)
        for sem in sems:
            tag = f"{comp}|L{'s' if sem.pivot_left_strict else 'n'}R{'s' if sem.pivot_right_strict else 'n'}"
            bars = full.slice_until(e_max)
            ctx, traces = pipeline.engine_pass(bars, sem, with_htf=False)
            for end in ends:
                # engines are causal: truncating the data only removes bars; re-running the ledgers on
                # the truncated context is equivalent to a chart whose last confirmed bar ends at `end`.
                sub = _truncate(ctx, traces, end)
                r = pipeline.window_run(sub[0], sub[1], w0, w1, Costs(cfg["costs"]["spread"], cfg["costs"]["slippage"]))
                ra = pipeline.window_run(sub[0], sub[1], alt0, w1, Costs(cfg["costs"]["spread"], cfg["costs"]["slippage"]))
                s, sa = pipeline.parity_summary(r), pipeline.parity_summary(ra)
                ok = (abs(s["trades"] - pc["ref_trades"]) <= pc["tol_trades"] and abs(s["net_r"] - pc["ref_net_r"]) <= pc["tol_net_r"])
                out.append({"variant": tag, "data_end_utc": _iso(end), "main": s, "alt": sa, "within_tolerance": ok,
                            "exact": s["trades"] == pc["ref_trades"] and round(s["net_r"], 2) == pc["ref_net_r"]
                            and round(s["gross_r"], 2) == pc["ref_gross_r"],
                            "alt_exact": sa["trades"] == pc["alt_ref_trades"] and round(sa["net_r"], 2) == pc["alt_ref_net_r"]})
                if args.trace and end == ends[-1]:
                    trace.write_csv(r.ledgers["B0"].recs, results_dir() / "parity" / f"trace_B0_{comp}_{tag.split('|')[1]}.csv")
            _log(f"{tag}: done")
    p = results_dir() / "parity" / "parity_sweep.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(out, indent=1))
    _log(f"wrote {p}")


def _iso(ms):
    from datetime import datetime, timezone
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _truncate(ctx, traces, end_ms):
    """Context/traces restricted to bars that closed at or before end_ms (causal truncation)."""
    import bisect
    import copy
    n = bisect.bisect_right(ctx.time, end_ms - BAR_MS)
    c2 = copy.copy(ctx)
    for f in ("time", "open", "high", "low", "close", "close1", "atr", "ph5", "pl5", "winLow", "winHigh", "mph", "mpl",
              "m1_start", "m1_count", "nyMin", "nyKey", "isRoll", "pdH", "pdL", "pwH", "pwL", "asHv", "asLv", "atr1",
              "hi2", "lo2", "cr12", "atrAvg1", "h1Code", "m15Code"):
        setattr(c2, f, getattr(ctx, f)[:n])
    c2.n = n
    t2 = {}
    for k, tr in traces.items():
        t = copy.copy(tr)
        for f in ("buyPlan", "sellPlan", "buyInv", "sellInv", "setDir", "setRtc", "setRtcBar", "setInv", "setTp1",
                  "setTp2", "setRtcClose"):
            setattr(t, f, getattr(tr, f)[:n])
        t.n = n
        t2[k] = t
    return c2, t2


def cmd_segments(cfg, args):
    from .analysis.segments import make_segments
    from .data import store
    m5 = store.load(cfg, "M5", parse_utc(cfg["data"]["start_utc"]), parse_utc(cfg["segments"]["p_end_utc"]))
    sc = cfg["segments"]
    seg = make_segments(m5["time"].astype("int64").tolist(), sc["p_end_utc"], sc["dev_share"], sc["val_share"],
                        sc["warmup_trading_days"])
    p = results_dir() / "segments.json"
    if p.exists() and not args.force:
        _log(f"{p} already frozen; not overwritten")
        print(p.read_text())
        return
    p.write_text(seg.to_json())
    _log(f"wrote {p}")
    print(seg.to_json())


def _tracked_and_clean(path):
    try:
        rel = str(path)
        tracked = subprocess.run(["git", "ls-files", "--error-unmatch", rel], capture_output=True).returncode == 0
        dirty = subprocess.run(["git", "diff", "--quiet", "HEAD", "--", rel]).returncode != 0
        return tracked and not dirty
    except FileNotFoundError:
        return False


def cmd_research(cfg, args):
    from . import research
    if args.stage == "oos":
        dec = results_dir() / "decision_devval.json"
        if not dec.exists() or not _tracked_and_clean(dec):
            sys.exit("REFUSED: OOS may run only after the DEV+VAL decision (results/decision_devval.json) is written "
                     "and committed (research/23 §6).")
    research.run(cfg, args.stage, component=args.component, log=_log)


def cmd_trace_diff(cfg, args):
    from .trace import trace
    rep = trace.diff(trace.read_csv(args.a), trace.read_csv(args.b), a_name="A", b_name="B")
    print(trace.format_diff(rep))
    if args.json:
        with open(args.json, "w") as fh:
            json.dump(rep, fh, indent=1, default=str)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="xlab")
    ap.add_argument("--config", default=None)
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("download")
    d.add_argument("--start")
    d.add_argument("--end")
    d.add_argument("--gran", action="append")
    d.add_argument("--force", action="store_true")
    sub.add_parser("integrity")
    pp = sub.add_parser("parity")
    pp.add_argument("--components", nargs="*")
    pp.add_argument("--engine-start", help="engine warm-up start (UTC); default = dataset start")
    pp.add_argument("--trace", action="store_true")
    s = sub.add_parser("segments")
    s.add_argument("--force", action="store_true")
    r = sub.add_parser("research")
    r.add_argument("--stage", choices=["devval", "oos"], required=True)
    r.add_argument("--component", required=True, help="feed component fixed by the parity gate")
    t = sub.add_parser("trace-diff")
    t.add_argument("a")
    t.add_argument("b")
    t.add_argument("--json")
    args = ap.parse_args(argv)
    cfg = load_config(args.config)
    {"download": cmd_download, "integrity": cmd_integrity, "parity": cmd_parity, "segments": cmd_segments,
     "research": cmd_research, "trace-diff": cmd_trace_diff}[args.cmd](cfg, args)


if __name__ == "__main__":
    main()
