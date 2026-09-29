"""Synthetic-bar helpers for unit tests."""
from __future__ import annotations

import random

from xlab.config import EngineParams, LabConst, PineSemantics, parse_utc
from xlab.engine.context import Bars, build_context
from xlab.engine.core import Engine, PivotStore
from xlab.engine.run import EngineTrace, Snap

NA = float("nan")
BAR = 300_000
# Tuesday 2026-09-01 12:00 UTC = 08:00 New York (EDT)
T_BASE = parse_utc("2026-09-01T12:00:00Z")


def flat(n, px=100.0, rng=0.5):
    return [(px, px + rng, px - rng, px) for _ in range(n)]


def mk_bars(ohlc, t0=T_BASE, m1=None):
    """ohlc: list of (o, h, l, c). m1: optional dict bar_index -> list of (h, l) minute bars."""
    t = [t0 + k * BAR for k in range(len(ohlc))]
    b = Bars(time=t, open=[x[0] for x in ohlc], high=[x[1] for x in ohlc], low=[x[2] for x in ohlc],
             close=[x[3] for x in ohlc], component="test")
    if m1:
        for k in sorted(m1):
            for j, (h, l) in enumerate(m1[k]):
                b.m1_time.append(t[k] + j * 60_000)
                b.m1_high.append(h)
                b.m1_low.append(l)
    return b


def mk_ctx(ohlc, t0=T_BASE, m1=None, sem=None):
    return build_context(mk_bars(ohlc, t0, m1), EngineParams(), LabConst(), sem or PineSemantics(), with_htf=False)


class Harness:
    """Steps the shared pivot store + engines bar by bar; state can be injected between bars."""

    def __init__(self, ctx, **kw):
        self.ctx = ctx
        self.pv = PivotStore(ctx.params.pivot_memory)
        self.e = Engine("X", ctx, self.pv, **kw)
        self.i = -1

    def step(self):
        self.i += 1
        self.e.reset_events()
        self.pv.step(self.ctx, self.i)
        self.e.step(self.i)
        self.e.plan()
        self.e.bo_diag(self.i)
        return self.e

    def run_to(self, k):
        while self.i < k:
            self.step()
        return self.e


def inject_buy_setup(e, conf_bar, level=101.0, trig=101.5, zone_top=102.5, zone_bot=100.0, inv=98.0,
                     tp1=106.0, tp2=NA, move=0.25, reclaim=1.0):
    e.setDir = 1
    e.setLevel = level
    e.setTrig = trig
    e.setConfBar = conf_bar
    e.setZoneTop = zone_top
    e.setZoneBot = zone_bot
    e.setInv = inv
    e.setTp1 = tp1
    e.setTp2 = tp2
    e.setMoveDist = move
    e.setReclaim = reclaim
    e.setMoved = False
    e.setHit = False
    e.setRtc = False
    e.setReady = False
    e.rebuildPending = False


def fake_trace(n, signals, stop, target, rtc_close=None, active_until=None, inv_bar=None):
    """EngineTrace with BUY plan signals at the given bars; setup stays active (setDir=1) until
    active_until (exclusive) so the ledger sees no engine end; optional thesis-invalidation bar."""
    tr = EngineTrace("B", n)
    act = n if active_until is None else active_until
    last_sig = None
    for i in range(n):
        if i in signals:
            last_sig = i
        tr.buyPlan.append(i in signals)
        tr.sellPlan.append(False)
        tr.buyInv.append(inv_bar is not None and i == inv_bar)
        tr.sellInv.append(False)
        alive = i < act and (inv_bar is None or i < inv_bar)
        tr.setDir.append(1 if alive else 0)
        tr.setRtc.append(alive)
        tr.setRtcBar.append(last_sig if alive else None)
        tr.setInv.append(stop if alive else NA)
        tr.setTp1.append(target if alive else NA)
        tr.setTp2.append(NA)
        tr.setRtcClose.append(rtc_close if alive else NA)
    for s in signals:
        tr.snaps[s] = Snap(src=0, rng=NA, body=NA, loc=NA, beyond=NA, gap=False, cr=NA, vrB=NA, s5=0, stop=stop,
                           tp1=target, tp2=NA, level=101.0, trig=101.5, zTop=102.5, zBot=100.0,
                           rtcClose=rtc_close, clustered=False, members=1, setAge=5)
    return tr


def random_walk(n, seed=7, px=2000.0, vol=1.2):
    rnd = random.Random(seed)
    out = []
    c = px
    for _ in range(n):
        o = round(c, 3)
        path = [o]
        for _ in range(5):
            path.append(round(path[-1] + rnd.gauss(0, vol / 2), 3))
        c = path[-1]
        # one minute bar per path segment; wicks extend each minute a little
        mins = []
        for j in range(5):
            a, b = path[j], path[j + 1]
            mins.append((round(max(a, b) + abs(rnd.gauss(0, 0.1)), 3), round(min(a, b) - abs(rnd.gauss(0, 0.1)), 3)))
        h = max(m[0] for m in mins)
        l = min(m[1] for m in mins)
        out.append(((o, h, l, c), mins))
    return out
