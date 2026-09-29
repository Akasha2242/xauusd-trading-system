"""Command-line runner.

  xlab download       cache OANDA M5 + M1 (bid/mid/ask) for [data.start_utc, data.end_utc)
  xlab integrity      data integrity report (duplicates, gaps, OHLC, M1 vs M5, spreads)
  xlab parity         automated parity gate on the reference month (feeds x pivot tie rules x data end)
  xlab segments       compute and freeze DEV / VAL / OOS boundaries (research/23 §3)
  xlab research --stage dev      DEV run (segment 1)
  xlab research --stage val      VAL run (refused until the DEV outputs are committed)
  xlab research --stage devval   re-derive DEV + VAL (must equal the committed files), pool, written decision
  xlab research --stage oos      OOS run ONCE (refused unless decision_devval.json is committed; no re-run)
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
    """Parity gate (research/35 Part A): sweep feeds x pivot tie rules x warm-ups x data ends, apply the
    registered feed decision, freeze the selected semantics, write reference traces and feed diffs."""
    from . import parity
    rows, _conv = parity.run(cfg, log=_log, components=args.components or None)
    dec = parity.decide(cfg, rows)
    (results_dir() / "parity" / "feed_decision.json").write_text(json.dumps(dec, indent=1, default=str))
    _log(f"feed decision: {dec['selected']} / {dec['tie']} ({dec['branch']})")
    parity.finalize(cfg, dec, log=_log)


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
    _segments_lock(cfg, seg, p)


def _segments_lock(cfg, seg, path):
    """Lock record: SHA-256 of segments.json and B0 SIGNAL counts per segment taken from the engine trace
    only (plan-valid RTC events). No ledger is run and no R of any kind is computed here."""
    import hashlib
    from . import pipeline
    from .research import frozen_semantics
    comp, sem = frozen_semantics()
    bars = pipeline.bars_from_cache(cfg, comp, parse_utc(cfg["data"]["start_utc"]), parse_utc(cfg["data"]["end_utc"]),
                                    with_m1=False)
    ctx, tr = pipeline.engine_pass(bars, sem, with_htf=False, names=("B",))
    counts = {}
    for k in ("dev", "val", "oos"):
        a, b = parse_utc(seg.__dict__[k][0]), parse_utc(seg.__dict__[k][1])
        counts[k.upper()] = sum(1 for i in range(ctx.n) if a <= ctx.time[i] < b and (tr["B"].buyPlan[i] or tr["B"].sellPlan[i]))
    sc = cfg["segments"]
    lock = {"segments_sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "component": comp,
            "pine_semantics": sem.__dict__, "b0_signal_counts_engine_only": counts,
            "devval_signals": counts["DEV"] + counts["VAL"], "min_devval_b0_trades": sc["min_devval_b0_trades"],
            "min_oos_b0_trades": sc["min_oos_b0_trades"],
            "note": "signal counts are engine events (RTC + valid plan) in each window; B0 trades <= signals. "
                    "No ledger, R, or performance figure was computed when the segments were locked."}
    (results_dir() / "segments_lock.json").write_text(json.dumps(lock, indent=1))
    _log(f"wrote segments_lock.json: {counts}")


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
    rd = results_dir() / "research"
    need = {"val": [rd / "DEV_metrics.csv", rd / "DEV_summary.json"],
            "devval": [rd / "DEV_metrics.csv", rd / "DEV_summary.json", rd / "VAL_metrics.csv", rd / "VAL_summary.json"],
            "oos": [results_dir() / "decision_devval.json"]}.get(args.stage, [])
    for f in need:
        if not f.exists() or not _tracked_and_clean(f):
            sys.exit(f"REFUSED: stage {args.stage!r} needs {f.name} written AND committed first "
                     "(run order DEV -> VAL -> DEV+VAL decision -> OOS once; research/23 §6).")
    if args.stage == "oos" and (rd / "oos_summary.json").exists():
        sys.exit("REFUSED: OOS has already been run once (research/23 §6: no re-run).")
    research.run(cfg, args.stage, component=args.component, log=_log)


def cmd_nextgen(cfg, args):
    """research/43 stages: dev -> val -> decision -> oos (each refuses until the previous output is committed)."""
    from . import nextgen
    d = results_dir() / "nextgen"
    need = {"val": [d / "DEV.json"], "decision": [d / "DEV.json", d / "VAL.json"], "oos": [d / "decision.json"]}.get(args.stage, [])
    for f in need:
        if not f.exists() or not _tracked_and_clean(f):
            sys.exit(f"REFUSED: {f.name} must be written and committed first")
    if args.stage == "oos" and (d / "OOS.json").exists():
        sys.exit("REFUSED: nextgen OOS already run once")
    r = nextgen.run(cfg, args.stage, log=_log)
    print(json.dumps(r if isinstance(r, dict) else {}, default=str, indent=1)[:4000])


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
    s = sub.add_parser("segments")
    s.add_argument("--force", action="store_true")
    r = sub.add_parser("research")
    r.add_argument("--stage", choices=["dev", "val", "devval", "oos"], required=True)
    r.add_argument("--component", default=None, help="optional; must equal the parity-frozen component")
    ng = sub.add_parser("nextgen")
    ng.add_argument("--stage", choices=["dev", "val", "decision", "oos"], required=True)
    t = sub.add_parser("trace-diff")
    t.add_argument("a")
    t.add_argument("b")
    t.add_argument("--json")
    args = ap.parse_args(argv)
    cfg = load_config(args.config)
    {"download": cmd_download, "integrity": cmd_integrity, "parity": cmd_parity, "segments": cmd_segments,
     "research": cmd_research, "nextgen": cmd_nextgen, "trace-diff": cmd_trace_diff}[args.cmd](cfg, args)


if __name__ == "__main__":
    main()
