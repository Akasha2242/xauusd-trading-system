"""Run the shared pivot step and the three A+E engines over all bars and record what the ledgers read.

Engines are window-independent (the Pine script runs them on every loaded bar); only the ledgers
are gated by the backtest window. So the engines run once per dataset and the ledgers are replayed
per window (parity month, DEV, VAL, OOS) from this trace.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from ..pine.ta import isna
from .constants import S_RANGE
from .context import Context, f_classify
from .core import Engine, PivotStore

NA = float("nan")


@dataclass
class Snap:
    """Frozen setup fields copied into a trade record at the signal bar (f_mkRec)."""
    src: int
    rng: float
    body: float
    loc: float
    beyond: float
    gap: bool
    cr: float
    vrB: float
    s5: int
    stop: float
    tp1: float
    tp2: float
    level: float
    trig: float
    zTop: float
    zBot: float
    rtcClose: float
    clustered: bool
    members: int
    setAge: int
    # research/50 (v4) signal-time features: copies of engine state, read-only (engine behaviour unchanged)
    confBar: int | None = None
    tests: int = 0
    holds: int = 0


@dataclass
class EngineTrace:
    name: str
    n: int
    buyPlan: list = field(default_factory=list)
    sellPlan: list = field(default_factory=list)
    buyInv: list = field(default_factory=list)
    sellInv: list = field(default_factory=list)
    setDir: list = field(default_factory=list)
    setRtc: list = field(default_factory=list)
    setRtcBar: list = field(default_factory=list)
    setInv: list = field(default_factory=list)
    setTp1: list = field(default_factory=list)
    setTp2: list = field(default_factory=list)
    setRtcClose: list = field(default_factory=list)
    snaps: dict = field(default_factory=dict)        # bar -> Snap (signal bars only)
    counters: dict = field(default_factory=dict)
    events: dict = field(default_factory=dict)       # descriptive event counts
    confs: list = field(default_factory=list)         # (bar, origin, dir) of every breakout confirmation
    rtcNoPlan: list = field(default_factory=list)     # bars with an RTC that had NO valid trade plan
    adopts: list = field(default_factory=list)        # (bar, origin) calendar adoptions (eC only)


def _s5(pv: PivotStore, close):
    nH, nL = len(pv.majPH), len(pv.majPL)
    if nH >= 2 and nL >= 2:
        return f_classify(pv.majPH[-1].price, pv.majPH[-2].price, pv.majPL[-1].price, pv.majPL[-2].price, close)
    return S_RANGE


def run_engines(ctx: Context, names=("B", "T", "C"), progress=None, modes=None, h1=None):
    """modes: optional {engine name: PHASE2 mode code} for secondary diagnostics (CONTROL / A / E runs of
    the close-rejection engine). The DEEP LAB engines eB / eT / eC always run M_AE."""
    pv = PivotStore(ctx.params.pivot_memory)
    cfg = {"B": dict(touch=False, cal=False), "T": dict(touch=True, cal=False), "C": dict(touch=False, cal=True)}
    modes = modes or {}
    h1 = h1 or {}
    engines = [Engine(nm, ctx, pv, **cfg.get(nm, cfg["B"]), **({"mode": modes[nm]} if nm in modes else {}),
                      **({"h1": h1[nm]} if nm in h1 else {})) for nm in names]
    traces = {nm: EngineTrace(nm, ctx.n) for nm in names}
    evc = {nm: {"conf": 0, "rtc": 0, "rtcPlan": 0, "rtcNoPlan": 0, "inv": 0, "memAdopt": 0, "clust": 0} for nm in names}
    n = ctx.n
    for i in range(n):
        for e in engines:
            e.reset_events()
        pv.step(ctx, i)
        for e in engines:
            e.step(i)
        for e in engines:
            e.plan()
        for e in engines:
            e.bo_diag(i)
        s5 = None
        for e in engines:
            tr = traces[e.name]
            tr.buyPlan.append(e.evBuyRtcPlan)
            tr.sellPlan.append(e.evSellRtcPlan)
            tr.buyInv.append(e.evBuyInv)
            tr.sellInv.append(e.evSellInv)
            tr.setDir.append(e.setDir)
            tr.setRtc.append(e.setRtc)
            tr.setRtcBar.append(e.setRtcBar)
            tr.setInv.append(e.setInv)
            tr.setTp1.append(e.setTp1)
            tr.setTp2.append(e.setTp2)
            tr.setRtcClose.append(e.setRtcClose)
            c = evc[e.name]
            c["conf"] += e.evBuyConf or e.evSellConf
            c["rtc"] += e.evBuyRtc or e.evSellRtc
            c["rtcPlan"] += e.evBuyRtcPlan or e.evSellRtcPlan
            c["rtcNoPlan"] += e.evBuyRtcNoPlan or e.evSellRtcNoPlan
            c["inv"] += e.evBuyInv or e.evSellInv
            c["memAdopt"] += e.evMemAdopt
            c["clust"] += e.evClustChanged
            if e.evBuyConf or e.evSellConf:
                tr.confs.append((i, e.setSrc, e.setDir))
            if e.evBuyRtcNoPlan or e.evSellRtcNoPlan:
                tr.rtcNoPlan.append(i)
            if e.evBuyRtcPlan or e.evSellRtcPlan:
                if s5 is None:
                    s5 = _s5(pv, ctx.close[i])
                tr.snaps[i] = Snap(src=e.setSrc, rng=e.bRng, body=e.bBody, loc=e.bLoc, beyond=e.bBeyond, gap=e.bGap,
                                   cr=e.bCR, vrB=e.bVR, s5=s5, stop=e.setInv, tp1=e.setTp1, tp2=e.setTp2,
                                   level=e.setLevel, trig=e.setTrig, zTop=e.setZoneTop, zBot=e.setZoneBot,
                                   rtcClose=e.setRtcClose, clustered=e.setClust, members=e.setMembers,
                                   setAge=e.setAge, confBar=e.setConfBar, tests=e.setTests, holds=e.setHolds)
        if progress and i % 50000 == 0:
            progress(i, n)
    for e in engines:
        traces[e.name].counters = {"adPDH": e.adPDH, "adPDL": e.adPDL, "adPWH": e.adPWH, "adPWL": e.adPWL,
                                   "adASH": e.adASH, "adASL": e.adASL}
        traces[e.name].events = evc[e.name]
        traces[e.name].adopts = list(e.adoptLog)
    return traces
