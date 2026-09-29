"""High-level pipeline: cached candles -> Bars -> Context -> engines -> ledgers -> metric tables."""
from __future__ import annotations

import json
from dataclasses import asdict

from .analysis import diagnostics, stats
from .config import Costs, EngineParams, LabConst, PineSemantics, parse_utc
from .engine.constants import VARIANTS
from .engine.context import Bars, build_context
from .engine.run import run_engines
from .ledger.ledger import run_ledgers


def bars_from_cache(cfg, component, start_ms=None, end_ms=None, with_m1=True):
    from .data import store
    m5 = store.load(cfg, "M5", start_ms, end_ms)
    m1 = store.load(cfg, "M1", start_ms, end_ms) if with_m1 else None
    return Bars.from_frames(store.component_frame(m5, component),
                            store.component_frame(m1, component) if m1 is not None else None, component)


def engine_pass(bars: Bars, sem: PineSemantics | None = None, with_htf=True, progress=None, names=("B", "T", "C"),
                modes=None, h1=None):
    """Context + engines. Engines only READ the shared pivot store, so running a subset of them
    (e.g. names=("B",) for B0 parity) gives eB exactly the same trace as the full three-engine run."""
    ctx = build_context(bars, EngineParams(), LabConst(), sem or PineSemantics(), with_htf=with_htf)
    traces = run_engines(ctx, names=names, progress=progress, modes=modes, h1=h1)
    return ctx, traces


def variant_table(run, costs: Costs):
    """MAIN metrics per variant + paired comparison vs B0 (DEEP LAB MAIN table)."""
    L = run.ledgers
    m = {v: stats.metrics(L[v].recs, costs) for v in L}
    sdB = m["B0"].sd
    if len(L) == 1:
        return {"B0": {"metrics": m["B0"].dict(), "paired": None, "skip_busy": L["B0"].skipBusy,
                       "signals": L["B0"].signals, "open_at_end": run.open_at_end["B0"]}}
    out = {}
    for v in L:
        p = stats.paired(L[v].recs, L["B0"].recs, sdB) if v != "B0" else None
        out[v] = {"metrics": m[v].dict(), "paired": p.dict() if p else None,
                  "skip_busy": L[v].skipBusy, "signals": L[v].signals, "open_at_end": run.open_at_end[v],
                  "t2": {"candidates": L[v].contCand, "cont_failed": L[v].contFail} if v == "T2" else None,
                  "t3_skip_roll": L[v].skipRoll if v == "T3" else None,
                  "t4_time_exits": L[v].timeExits if v == "T4" else None}
    if "T3" in L and "T4" in L:
        out["knock_on"] = diagnostics.knockon(stats.paired(L["T3"].recs, L["B0"].recs, sdB),
                                              stats.paired(L["T4"].recs, L["B0"].recs, sdB), L["T3"], L["T4"])
    return out


def window_run(ctx, traces, start_ms, end_ms, costs: Costs | None = None, data_end_ms=None,
               variants=tuple(VARIANTS)):
    return run_ledgers(ctx, traces, start_ms, end_ms, costs or Costs(), variants=variants,
                       data_end_ms=data_end_ms)


def parity_summary(run):
    return parity_summary_v(run, "B0")


def parity_summary_v(run, v):
    m = stats.metrics(run.ledgers[v].recs, run.costs)
    return {"trades": m.n, "net_r": round(m.total_net, 4), "gross_r": round(m.total_gross, 4),
            "net_exp": round(m.net_exp, 4) if m.n else None, "gross_exp": round(m.gross_exp, 4) if m.n else None,
            "net_pf": round(m.net_pf, 4) if m.n and m.net_pf == m.net_pf else None,
            "entered": len(run.ledgers[v].recs), "open_at_end": run.open_at_end[v],
            "ambiguous": m.ambiguous, "skip_busy": run.ledgers[v].skipBusy}


def dumps(obj):
    def default(o):
        if hasattr(o, "__dataclass_fields__"):
            return asdict(o)
        if isinstance(o, float) and o != o:
            return None
        return str(o)
    return json.dumps(obj, indent=1, default=default, allow_nan=True)
