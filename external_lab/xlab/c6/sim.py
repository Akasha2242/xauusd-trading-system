"""Cycle 6 trade simulator (research/cycle6/CYCLE6_PROTOCOL.md §3).

A Signal is decided at the close of M5 bar `dec5` (the last M5 bar of a completed execution / context bar).
Entry: market at the open of M5 bar dec5 + 1. The trade path is walked on M5 bars: stop / target intrabar
(open beyond -> fill at the open; same M5 bar -> M1 order; unresolved -> stop). Management (trail, bar-count
and session time exits) is evaluated at the close of the relevant timeframe's bars, effective from the next
M5 bar. Stops never loosen. Gap-through-stop entries are excluded (gross = NaN).
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from ..engine.constants import EX_AMBIG, EX_GAPSTOP, EX_STOP, EX_TARGET, EX_TIME
from ..engine.core import f_orderAdvFav
from ..wf.sim import Out

NA = float("nan")


@dataclass(frozen=True)
class Signal:
    dec5: int                 # M5 index at whose close the signal is known
    d: int                    # +1 long, -1 short
    stop: float               # initial stop price
    tgt_R: float = 2.0        # fixed R target (0 = none)
    trail_k: float = 0.0      # close-based chandelier trail in ATR of the trail TF (0 = off)
    trail_tf: str = ""        # TF whose closes / ATR drive the trail
    max_bars: int = 96        # time exit after this many completed bars of `bars_tf` (0 = off)
    bars_tf: str = ""         # TF whose bars count toward max_bars
    ny_exit: int = -1         # NY minute-of-day of a session exit (e.g. 960 = 16:00); -1 = off
    tag: str = ""


class Sim:
    def __init__(self, D):
        self.D = D
        c = D.ctx5
        self.o, self.h, self.l, self.c, self.t = c.open, c.high, c.low, c.close, c.time
        self.n = c.n
        from ..pine.clock import ny_fields
        self.nymin = ny_fields(c.time)[0]
        # for each TF: flag "M5 bar j is the last M5 bar of a TF bar" and that TF bar's index
        self.endof = {}
        for tf, b in D.tf.items():
            m = {}
            for k, j in enumerate(b.last5):
                m[j] = k
            self.endof[tf] = m

    def run(self, s: Signal):
        j0 = s.dec5 + 1
        if j0 >= self.n:
            return None
        o, h, l, C = self.o, self.h, self.l, self.c
        d = s.d
        entry = o[j0]
        risk = d * (entry - s.stop)
        if not risk > 0:
            return Out(s.dec5, d, j0, j0, EX_GAPSTOP, NA, NA, 0.0)
        tgt = entry + d * s.tgt_R * risk if s.tgt_R else NA
        stop = s.stop
        best = None
        held = 0
        pend = 0
        mfe = 0.0
        ctx = self.D.ctx5
        trail_end = self.endof.get(s.trail_tf, {})
        count_end = self.endof.get(s.bars_tf, {})
        trail_b = self.D.tf.get(s.trail_tf)
        j = j0
        while j < self.n:
            if pend:
                return Out(s.dec5, d, j0, j, pend, d * (o[j] - entry) / risk, risk, 2.0, mfe / risk)
            hi, lo, op = h[j], l[j], o[j]
            fav, adv = (hi, lo) if d == 1 else (lo, hi)
            sh = d * (adv - stop) <= 0
            th = (tgt == tgt) and d * (fav - tgt) >= 0
            obs = d * (op - stop) <= 0
            obt = (tgt == tgt) and d * (op - tgt) >= 0
            code = 0
            if sh and th:
                if obs:
                    ordr = 1
                elif obt:
                    ordr = -1
                elif ctx.m1_count[j] > 1:
                    hs, ls = ctx.ltf(j)
                    ordr = f_orderAdvFav(hs, ls, d, stop, tgt)
                else:
                    ordr = 0
                code, px = ((EX_STOP, op if obs else stop) if ordr == 1 else
                            (EX_TARGET, op if obt else tgt) if ordr == -1 else (EX_AMBIG, stop))
            elif sh:
                code, px = EX_STOP, (op if obs else stop)
            elif th:
                code, px = EX_TARGET, (op if obt else tgt)
            if code:
                return Out(s.dec5, d, j0, j, code, d * (px - entry) / risk, risk, 1.0 if code == EX_TARGET else 2.0, mfe / risk)
            mfe = max(mfe, d * (fav - entry))
            if s.ny_exit >= 0 and self.nymin[j] + 5 >= s.ny_exit and self.nymin[j] < 1020:
                pend = EX_TIME
            if j in count_end:
                held += 1
                if s.max_bars and held >= s.max_bars:
                    pend = EX_TIME
            if s.trail_k and j in trail_end:
                kb = trail_end[j]
                cl = trail_b.close[kb]
                best = cl if best is None else (max(best, cl) if d == 1 else min(best, cl))
                ts = best - d * s.trail_k * trail_b.atr[kb]
                stop = max(stop, ts) if d == 1 else min(stop, ts)
            j += 1
        return None


def simulate_all(sim: Sim, signals):
    out = []
    for s in signals:
        r = sim.run(s)
        if r is not None:
            out.append(r)
    return out


def one_slot(outs, t5=None, w0=None, w1=None):
    """Greedy one-position ledger: take a signal only if its decision bar is at/after the previous exit bar.
    Window by decision time (M5 bar open time of dec5) if given."""
    busy = -1
    res = []
    for o in sorted(outs, key=lambda x: x.sig):
        if t5 is not None and ((w0 is not None and t5[o.sig] < w0) or (w1 is not None and t5[o.sig] > w1)):
            continue
        if o.sig < busy:
            continue
        res.append(o)
        busy = o.exit
    return res
