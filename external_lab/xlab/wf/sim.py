"""Cycle 5 (research/56): per-signal trade simulation under alternative exit / management models, and the
one-slot greedy ledger.

With ExitModel() (the defaults) the simulation is IDENTICAL to the B0 ledger f_led: next-open fill, hard stop =
setInv, limit = final structural target, same-bar stop+target ordered by 1M (unresolved = AMBIG = stop),
thesis / engine-end exits at the next open, gap-through-stop entries excluded. Tests pin this equality.

Management rules (break-even, trailing) are evaluated on a completed bar's close and take effect from the NEXT
bar; stops never loosen. R-multiple targets are placed at the fill. Partial = two half legs.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from ..engine.constants import EX_AMBIG, EX_ENGINE, EX_GAPSTOP, EX_STOP, EX_TARGET, EX_THESIS, EX_TIME
from ..engine.core import f_orderAdvFav
from ..pine.ta import isna

NA = float("nan")
MAX_HOLD_CAP = 5760          # 20 trading days: safety cap -> time exit (reported)


@dataclass(frozen=True)
class ExitModel:
    target: str = "final"        # "final" (TP2 else TP1) | "tp1" | "R" | "none"
    k: float = 0.0               # R multiple when target == "R"
    thesis: bool = True          # exit at next open on engine invalidation / engine end
    be_at: float = 0.0           # move stop to entry once MFE >= be_at R (0 = off)
    trail_at: float = 0.0        # activate close-based ATR trail once MFE >= trail_at R (0 = off)
    trail_k: float = 0.0         # trail distance in ATR (from the highest / lowest close since entry)
    max_bars: int = 0            # time exit at the next open after max_bars bars in the trade (0 = off)
    partial_R: float = 0.0       # > 0: half the position exits at partial_R (limit); the other half uses this model

    def key(self):
        return (self.target, self.k, self.thesis, self.be_at, self.trail_at, self.trail_k, self.max_bars, self.partial_R)


@dataclass
class Out:
    sig: int
    dir: int
    fill: int
    exit: int
    code: int
    gross: float                 # R (NaN for gap-excluded entries)
    risk: float
    nl: float                    # weighted count of non-limit fills (entry + non-limit exit), for slippage
    mfe: float = NA

    def net(self, spread=0.50, slip=0.0):
        return self.gross - (spread + slip * self.nl) / self.risk if self.gross == self.gross else NA


def _leg(ctx, tr, i, d, stop0, tgt_final, m: ExitModel, delay=0):
    """One leg. Returns (fill, exit, code, gross, risk, nl, mfeR)."""
    n = ctx.n
    j = i + 1 + delay
    if j >= n:
        return None
    op = ctx.open
    entry = op[j]
    risk = d * (entry - stop0)
    if not risk > 0:
        return (j, j, EX_GAPSTOP, NA, NA, 0.0, NA)
    if m.target == "final":
        tgt = tgt_final
    elif m.target == "tp1":
        tgt = tr.setTp1[i]
    elif m.target == "R":
        tgt = entry + d * m.k * risk
    else:
        tgt = NA
    stop = stop0
    mfe = 0.0
    best_close = entry
    pend = 0
    H, L, C, A = ctx.high, ctx.low, ctx.close, ctx.atr
    k = j
    while k < n:
        if pend:
            px = op[k]
            return (j, k, pend, d * (px - entry) / risk, risk, 2.0, mfe / risk)
        hi, lo, o = H[k], L[k], op[k]
        fav, adv = (hi, lo) if d == 1 else (lo, hi)
        stopHit = d * (adv - stop) <= 0
        tgtHit = (not isna(tgt)) and d * (fav - tgt) >= 0
        obs = d * (o - stop) <= 0
        obt = (not isna(tgt)) and d * (o - tgt) >= 0
        code = 0
        if stopHit and tgtHit:
            if obs:
                ordr = 1
            elif obt:
                ordr = -1
            elif ctx.m1_count[k] > 1:
                hs, ls = ctx.ltf(k)
                ordr = f_orderAdvFav(hs, ls, d, stop, tgt)
            else:
                ordr = 0
            if ordr == 1:
                code, px = EX_STOP, (o if obs else stop)
            elif ordr == -1:
                code, px = EX_TARGET, (o if obt else tgt)
            else:
                code, px = EX_AMBIG, stop
        elif stopHit:
            code, px = EX_STOP, (o if obs else stop)
        elif tgtHit:
            code, px = EX_TARGET, (o if obt else tgt)
        if code:
            nl = 1.0 if (code == EX_TARGET) else 2.0
            return (j, k, code, d * (px - entry) / risk, risk, nl, mfe / risk)
        mfe = max(mfe, d * (fav - entry))
        if m.thesis:
            thesisFail = (d == 1 and tr.buyInv[k]) or (d == -1 and tr.sellInv[k])
            engineGone = tr.setDir[k] == 0 and not thesisFail
            if thesisFail or engineGone:
                pend = EX_THESIS if thesisFail else EX_ENGINE
                k += 1
                continue
        if (m.max_bars and k - j + 1 >= m.max_bars) or k - j + 1 >= MAX_HOLD_CAP:
            pend = EX_TIME
            k += 1
            continue
        # management at this close, effective next bar (never loosen)
        best_close = max(best_close, C[k]) if d == 1 else min(best_close, C[k])
        if m.be_at and mfe >= m.be_at * risk:
            stop = max(stop, entry) if d == 1 else min(stop, entry)
        if m.trail_at and mfe >= m.trail_at * risk:
            ts = best_close - d * m.trail_k * A[k]
            stop = max(stop, ts) if d == 1 else min(stop, ts)
        k += 1
    return None                  # open at data end: not booked


def simulate(ctx, tr, i, m: ExitModel, delay=0):
    """Outcome of the signal at bar i under exit model m, as if the slot were free."""
    d = 1 if tr.buyPlan[i] else -1
    tp1, tp2 = tr.setTp1[i], tr.setTp2[i]
    fT = tp1 if isna(tp2) else tp2
    stop0 = tr.setInv[i]
    if isna(fT) or not (d * (tr.setRtcClose[i] - stop0) + 0.50 > 0):
        return None
    a = _leg(ctx, tr, i, d, stop0, fT, m, delay)
    if a is None:
        return None
    if not m.partial_R or a[2] == EX_GAPSTOP:
        return Out(i, d, a[0], a[1], a[2], a[3], a[4], a[5], a[6])
    mp = ExitModel(target="R", k=m.partial_R, thesis=m.thesis, max_bars=m.max_bars)
    b = _leg(ctx, tr, i, d, stop0, fT, mp, delay)
    if b is None:
        return None
    return Out(i, d, a[0], max(a[1], b[1]), a[2], 0.5 * a[3] + 0.5 * b[3], a[4], 0.5 * a[5] + 0.5 * b[5], max(a[6], b[6]))


def outcomes(ctx, tr, bars, m: ExitModel, delay=0):
    res = {}
    for i in bars:
        o = simulate(ctx, tr, i, m, delay)
        if o is not None:
            res[i] = o
    return res


def greedy(outs: dict, take, w0=None, w1=None, time=None):
    """One-slot ledger over precomputed outcomes: a signal is taken if `take(i)` is true, it is inside the
    window (signal bar open time in [w0, w1]) and the previous trade has exited (signal bar >= exit bar)."""
    busy_until = -1
    booked = []
    for i in sorted(outs):
        if time is not None and ((w0 is not None and time[i] < w0) or (w1 is not None and time[i] > w1)):
            continue
        if not take(i):
            continue
        if i < busy_until:
            continue
        o = outs[i]
        busy_until = o.exit
        booked.append(o)
    return booked
