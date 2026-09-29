"""Cycle 6 step 3: expanding walk-forward for the retained family (E_15M). Grid = DEV-best (E6: 60-bar cap)
and its immediate neighbours, frozen in results/cycle6/step3_wf_grid.json BEFORE the run.
  python -m xlab.c6.wf --stage grid | run
"""
import json
import sys

from ..cli import _tracked_and_clean
from ..config import parse_utc
from ..wf.core import metrics
from .bench import Bench
from .data import load
from .families import FAMILIES
from .run import FWD, OUT, bench_summary, summarize
from .sim import Sim, one_slot, simulate_all

T0 = parse_utc("2020-01-06T00:00:00Z")
FOLDS = [("W1", "2024-01-01T00:00:00Z", "2025-01-01T00:00:00Z"), ("W2", "2025-01-01T00:00:00Z", "2026-01-01T00:00:00Z"),
         ("W3", "2026-01-01T00:00:00Z", "2026-09-29T15:00:00Z")]
GRID = {"G_max30": {"max_bars": 30}, "G_max60": {"max_bars": 60}, "G_max90": {"max_bars": 90},
        "G_max60_trail2": {"max_bars": 60, "trail": 2.0}, "G_max60_trail4": {"max_bars": 60, "trail": 4.0},
        "G_max60_don10": {"max_bars": 60, "don": 10}, "G_max60_don30": {"max_bars": 60, "don": 30}}
DEV_FROZEN = "G_max60"


def main(stage):
    gp = OUT / "step3_wf_grid.json"
    if stage == "grid":
        gp.write_text(json.dumps({"family": "E", "xtf": "15M", "grid": GRID, "dev_frozen": DEV_FROZEN, "folds": FOLDS,
                                  "selection": "max(train net - 1 SE), n_train >= 60; FLAT if <= 0"}, indent=1))
        return
    if not gp.exists() or not _tracked_and_clean(gp):
        sys.exit("REFUSED: commit step3_wf_grid.json first")
    D = load()
    S = Sim(D)
    Bench.sim = S
    t5 = D.ctx5.time
    outs = {g: simulate_all(S, FAMILIES["E"](D, "15M", p)) for g, p in GRID.items()}
    res = {"folds": {}, "fixed": {}}
    fwd = []
    for fid, a, b in FOLDS:
        a_ms, b_ms = parse_utc(a), parse_utc(b)
        best, table = None, []
        for g, O in outs.items():
            tr = [o for o in one_slot(O, t5, T0, a_ms - 1) if t5[o.exit] < a_ms]
            m = metrics(tr)
            lb = m.get("lb", -9) if m["n"] >= 60 else -9
            table.append({"id": g, "n": m["n"], "net": m.get("net_exp"), "gross": m.get("gross_exp"), "lb": lb})
            if best is None or lb > best[1]:
                best = (g, lb)
        sel = best[0] if best[1] > 0 else None
        te = one_slot(outs[sel], t5, a_ms, b_ms - 1) if sel else []
        fwd += te
        res["folds"][fid] = {"selected": sel or "FLAT", "best": best, "train": table, "test": summarize(te, D, D.spr5) if te else {"n": 0}}
        print(fid, "->", sel or "FLAT", "best", best, flush=True)
        for g, O in outs.items():
            res["fixed"].setdefault(g, {})[fid] = summarize(one_slot(O, t5, a_ms, b_ms - 1), D, D.spr5)
    res["forward_aggregate"] = summarize(fwd, D, D.spr5) if fwd else {"n": 0}
    fz = one_slot(outs[DEV_FROZEN], t5, *FWD)
    res["dev_frozen_forward"] = {"config": DEV_FROZEN, "metrics": summarize(fz, D, D.spr5),
                                 "bench": bench_summary(D, "E", "15M", FAMILIES["E"](D, "15M", GRID[DEV_FROZEN]), fz, FWD)}
    (OUT / "step3_wf_results.json").write_text(json.dumps(res, indent=1, default=str))
    m = res["dev_frozen_forward"]["metrics"]
    b = res["dev_frozen_forward"]["bench"]
    print("DEV-frozen forward:", {k: round(m[k], 4) for k in ("n", "gross_exp", "net_exp", "net_stress", "net_high", "pf", "buy_exp", "sell_exp", "net_real")})
    print("bench net medians:", {k: round(v["net_median"], 4) for k, v in b.items()})
    print("years:", m["years"])


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--stage") + 1])
