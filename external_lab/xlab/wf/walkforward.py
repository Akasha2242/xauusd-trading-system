"""research/56 Phase W: nested chronological walk-forward over a FROZEN grid (built from Phase E RETAIN factors).

  python -m xlab.wf.walkforward --stage grid   -> results/cycle5/wf_grid.json (commit before running)
  python -m xlab.wf.walkforward --stage run    -> results/cycle5/wf_results.json (refused unless the grid is committed)

Folds: test W1 = 2024, W2 = 2025, W3 = 2026-01-01..2026-08-31; training = 2020-01-05 .. test start (expanding).
Selection per fold (fixed in research/56 §2): among configs with >= 150 training trades, maximise
training BASE net expectancy - 1 SE; if the best lower bound <= 0 the fold is FLAT (no trades).
"""
from __future__ import annotations

import json
import sys

from ..cli import _tracked_and_clean
from ..config import parse_utc, results_dir
from ..v4.features import signal_bars
from .core import all_features, build, load_bars, metrics
from .explore import FILTERS, SIDES
from .sim import ExitModel as X, greedy, outcomes

OUT = results_dir() / "cycle5"
T_START = "2020-01-05T23:00:00Z"
FOLDS = [("W1", "2024-01-01T00:00:00Z", "2025-01-01T00:00:00Z"),
         ("W2", "2025-01-01T00:00:00Z", "2026-01-01T00:00:00Z"),
         ("W3", "2026-01-01T00:00:00Z", "2026-08-31T00:00:00Z")]
MIN_TRAIN = 150

TC = dict(target="none", thesis=False)
EXITS = {
    "C0": X(), "X01": X(target="tp1"), "X03": X(target="R", k=1.0), "X07": X(target="R", k=1.0, thesis=False),
    "X11": X(be_at=1.0), "X12": X(be_at=0.5), "X28": X(be_at=0.25),
    "X14": X(trail_at=1.0, trail_k=3.0, **TC), "X15": X(trail_at=1.0, trail_k=6.0, **TC),
    "X24": X(trail_at=1.0, trail_k=2.0, **TC), "X25": X(trail_at=1.0, trail_k=4.0, **TC),
    "X26": X(trail_at=0.5, trail_k=3.0, **TC), "X27": X(trail_at=2.0, trail_k=3.0, **TC),
    "X16": X(trail_at=1.0, trail_k=3.0), "X17": X(max_bars=12), "X18": X(max_bars=48), "X21": X(max_bars=6),
    "X22": X(max_bars=24), "X23": X(target="R", k=1.0, max_bars=12),
    "X20": X(trail_at=1.0, trail_k=3.0, partial_R=1.0, **TC), "X29": X(target="R", k=0.75),
    "G04x": X(target="R", k=2.0, thesis=False), "G08x": X(target="R", k=3.0, thesis=False),
}


def grid():
    g = [{"id": f"{e}", "engine": "G0", "exit": e, "filter": "none", "side": "both"} for e in
         ["C0", "X01", "X03", "X07", "X11", "X12", "X28", "X14", "X15", "X24", "X25", "X26", "X27", "X16", "X17",
          "X18", "X21", "X22", "X23", "X20", "X29"]]
    for e in ["X14", "X24", "X25", "X17", "X26", "X21"]:
        g.append({"id": f"T20_{e}", "engine": "G0", "exit": e, "filter": "trend20", "side": "both"})
    g += [{"id": "T20L_X14", "engine": "G0", "exit": "X14", "filter": "trend20", "side": "long"},
          {"id": "T20S_X14", "engine": "G0", "exit": "X14", "filter": "trend20", "side": "short"},
          {"id": "S_C0", "engine": "G0", "exit": "C0", "filter": "none", "side": "short"},
          {"id": "L_X14", "engine": "G0", "exit": "X14", "filter": "none", "side": "long"},
          {"id": "K10_X14", "engine": "G0", "exit": "X14", "filter": "cost10", "side": "both"},
          {"id": "ZN_C0", "engine": "G0", "exit": "C0", "filter": "zone_narrow", "side": "both"},
          {"id": "H1_X14", "engine": "G0", "exit": "X14", "filter": "h1_with", "side": "both"},
          {"id": "G8_2R", "engine": "G8", "exit": "G04x", "filter": "none", "side": "both"},
          {"id": "G8_3R", "engine": "G8", "exit": "G08x", "filter": "none", "side": "both"},
          {"id": "G8_T20_X14", "engine": "G8", "exit": "X14", "filter": "trend20", "side": "both"}]
    return g


def trades_for(cfg, E, w0, w1):
    ctx, tr, F, sb, oc = E[cfg["engine"]]
    xm = EXITS[cfg["exit"]]
    if xm.key() not in oc:
        oc[xm.key()] = outcomes(ctx, tr, sb, xm)
    flt, sd = FILTERS[cfg["filter"]], SIDES[cfg["side"]]
    return greedy(oc[xm.key()], lambda i: flt(F[i]) and (sd == 0 or F[i]["dir"] == sd), w0, w1 - 1, ctx.time)


def main(stage):
    OUT.mkdir(parents=True, exist_ok=True)
    gp = OUT / "wf_grid.json"
    if stage == "grid":
        gp.write_text(json.dumps({"folds": FOLDS, "train_start": T_START, "min_train": MIN_TRAIN,
                                  "selection": "max(train BASE net exp - 1 SE) among n_train >= 150; FLAT if <= 0",
                                  "exits": {k: v.key() for k, v in EXITS.items()}, "grid": grid()}, indent=1))
        print("grid", len(grid()))
        return
    if not gp.exists() or not _tracked_and_clean(gp):
        sys.exit("REFUSED: wf_grid.json must be committed before the walk-forward run")
    G = json.loads(gp.read_text())["grid"]
    bars, sem, spr = load_bars()
    E = {}
    for g in sorted({c["engine"] for c in G}):
        ctx, tr = build(bars, sem, g)
        E[g] = (ctx, tr, all_features(ctx, tr), signal_bars(tr), {})
    t0 = parse_utc(T_START)
    res = {"folds": {}, "stability_map": {}}
    fwd = []
    for fid, a, b in FOLDS:
        a_ms, b_ms = parse_utc(a), parse_utc(b)
        best, table = None, []
        for c in G:
            ctxc = E[c["engine"]][0]
            # strict: a training trade must have EXITED before the test block starts (no test-period outcome leaks)
            m = metrics([o for o in trades_for(c, E, t0, a_ms) if ctxc.time[o.exit] < a_ms])
            lb = m.get("lb", float("-inf")) if m["n"] >= MIN_TRAIN else float("-inf")
            table.append({"id": c["id"], "train_n": m["n"], "train_net": m.get("net_exp"), "train_gross": m.get("gross_exp"), "train_lb": lb})
            if m["n"] >= MIN_TRAIN and (best is None or lb > best[1]):
                best = (c, lb)
        sel = best[0] if best and best[1] > 0 else None
        test = trades_for(sel, E, a_ms, b_ms) if sel else []
        fwd += test
        res["folds"][fid] = {"test": [a, b], "selected": sel["id"] if sel else "FLAT", "best_train_lb": best[1] if best else None,
                             "best_train_id": best[0]["id"] if best else None,
                             "test_metrics": metrics(test, "BASE", spr) if test else {"n": 0},
                             "train_table": sorted(table, key=lambda r: -r["train_lb"])[:10]}
        print(fid, "selected", res["folds"][fid]["selected"], "best lb", best[1] if best else None, flush=True)
        for c in G:
            t = trades_for(c, E, a_ms, b_ms)
            m = metrics(t, "BASE", spr)
            res["stability_map"].setdefault(c["id"], {})[fid] = {k: m.get(k) for k in ("n", "gross_exp", "net_exp", "pf", "buy_exp", "sell_exp", "net_real")} | {"net_stress": metrics(t, "STRESS").get("net_exp")}
    res["forward_aggregate"] = {c: metrics(fwd, c, spr) for c in ("BASE", "STRESS", "HIGH")} if fwd else {"n": 0}
    agg = res["forward_aggregate"]
    ok = bool(fwd) and agg["BASE"]["n"] >= 150 and agg["BASE"]["net_exp"] > 0 and agg["STRESS"]["net_exp"] > 0 and agg["BASE"]["pf"] >= 1.10 \
        and all(f["selected"] == "FLAT" or f["test_metrics"].get("net_exp", 0) >= 0 for f in res["folds"].values()) \
        and agg["BASE"]["buy_exp"] >= -0.05 and agg["BASE"]["sell_exp"] >= -0.05
    res["robust_edge_criterion"] = ok
    # pooled 2024-01..2026-08 fixed-config forward (descriptive)
    pooled = {}
    for c in G:
        t = trades_for(c, E, parse_utc(FOLDS[0][1]), parse_utc(FOLDS[-1][2]))
        m = metrics(t, "BASE", spr)
        pooled[c["id"]] = {k: m.get(k) for k in ("n", "gross_exp", "net_exp", "pf", "max_dd", "buy_exp", "sell_exp", "net_real")} | \
            {"net_stress": metrics(t, "STRESS").get("net_exp"), "net_high": metrics(t, "HIGH").get("net_exp")}
    res["fixed_config_2024_2026"] = pooled
    (OUT / "wf_results.json").write_text(json.dumps(res, indent=1, default=str))
    print("robust edge criterion:", ok)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--stage") + 1])
