"""Exact port of the DEEP LAB R ledgers (f_mkRec, f_open, f_led, f_wa) for B0 and T1-T5.

Execution rules (PHASE2 ledger, research/30 §0):
  * signal at the completed bar's close; market entry at the NEXT bar open; 1R = |fill - stop|;
  * hard stop = setInv; limit = final target (TP2 if it exists, else TP1);
  * same-bar stop + target: open beyond one of them decides; else 1M ordering; else AMBIG = stop;
  * thesis (engine invalidation) / engine-end exit at the next open;
  * gap-through-stop entries (risk <= 0) are excluded from R;
  * net R = gross - (spread + slippage * n_non_limit_fills) / 1R, n = 1 for a target exit else 2;
  * one trade at a time; signals while busy are skipped and counted.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from ..config import Costs, LabConst, LedgerOpts
from ..engine.constants import (EX_AMBIG, EX_ENGINE, EX_GAPSTOP, EX_STOP, EX_TARGET, EX_THESIS, EX_TIME,
                                K_CONT, K_ROLL, K_TIME, S_BEAR, S_BULL, VARIANT_ENGINE, VARIANT_KIND)
from ..engine.context import Context
from ..engine.core import f_orderAdvFav
from ..engine.run import EngineTrace
from ..pine.ta import isna

NA = float("nan")
BAR_MS = 300_000


def f_sessB(m, lc: LabConst):
    if m >= lc.roll_from and m <= lc.roll_to:
        return 0
    if m >= 1200:
        return 1
    if 120 <= m <= 299:
        return 2
    if 420 <= m <= 599:
        return 3
    if 600 <= m <= 719:
        return 4
    return 5


def f_align(d, code):
    if code == S_BULL:
        return 1 if d == 1 else -1
    if code == S_BEAR:
        return 1 if d == -1 else -1
    return 0


@dataclass
class TRec:
    key: int
    sigBar: int
    sigTime: int
    dir: int
    src: int
    sess: int
    rng: float
    body: float
    loc: float
    beyond: float
    gap: bool
    cr: float
    vrB: float
    vrS: float
    h1: int
    m15: int
    s5: int
    stop: float
    target: float
    tp1: float
    tp2: float
    level: float
    trig: float
    zTop: float
    zBot: float
    rtcClose: float = NA
    clustered: bool = False
    members: int = 1
    entrySigBar: int = -1        # bar whose close produced the order (T2: t+1)
    fillBar: int = -1
    fillTime: int | None = None
    fillPx: float = NA
    exitTime: int | None = None
    code: int = 0
    net: float = NA
    gross: float = NA
    risk: float = NA
    exitBar: int | None = None
    exitPx: float = NA
    mfeR: float = NA             # descriptive (max favourable excursion before exit, R)
    # D4 walk-away
    wa1: float = NA
    wa3: float = NA
    wa6: float = NA
    wa12: float = NA
    pBest: float = 0.0
    pWorst: float = 0.0
    tgtAfter: bool = False
    stopAfter: bool = False
    waDone: bool = False


@dataclass
class Led:
    name: str
    kind: int
    phase: int = 0              # 0 flat, 1 entry ordered, 2 open, 3 market exit ordered
    dir: int = 0
    stop: float = NA
    target: float = NA
    entry: float = NA
    risk: float = NA
    entryBar: int | None = None
    pendEx: int = 0
    mfe: float = 0.0
    rec: TRec | None = None
    recs: list = field(default_factory=list)
    skipBusy: int = 0
    skipRoll: int = 0
    contCand: int = 0
    contFail: int = 0
    timeExits: int = 0
    candBar: int | None = None
    candDir: int = 0
    candClose: float = NA
    candSetBar: int | None = None
    candRec: TRec | None = None
    signals: int = 0            # gated signals seen by this ledger (after the T3 filter)
    stop_fn: object = None      # research/45 Family A: optional hard-stop override (i, d0) -> stop
    sig_filter: object = None   # research/50 (v4): optional (i, d0) -> bool; False = signal NOT taken (slot stays free)
    filtered: int = 0


def mk_rec(ctx: Context, tr: EngineTrace, i: int, d0: int) -> TRec:
    """f_mkRec on signal bar i from the engine's frozen setup."""
    s = tr.snaps[i]
    aa = ctx.atrAvg1[i]
    a1 = ctx.atr1[i]
    h1c = ctx.h1Code[i]
    m15c = ctx.m15Code[i]
    return TRec(key=i * 2 + (1 if d0 == 1 else 0), sigBar=i, sigTime=ctx.time[i], dir=d0, src=s.src,
                sess=f_sessB(ctx.nyMin[i], ctx.lab), rng=s.rng, body=s.body, loc=s.loc, beyond=s.beyond, gap=s.gap,
                cr=s.cr, vrB=s.vrB, vrS=(a1 / aa if aa > 0 else NA),
                h1=f_align(d0, h1c) if h1c is not None else 0, m15=f_align(d0, m15c) if m15c is not None else 0,
                s5=f_align(d0, s.s5), stop=s.stop, target=(s.tp1 if isna(s.tp2) else s.tp2),
                tp1=s.tp1, tp2=s.tp2, level=s.level, trig=s.trig, zTop=s.zTop, zBot=s.zBot,
                rtcClose=s.rtcClose, clustered=s.clustered, members=s.members, entrySigBar=i)


def f_open(l: Led, d0, stp, tgt, r: TRec):
    l.phase = 1
    l.dir = d0
    l.stop = stp
    l.target = tgt
    l.rec = r


def f_led(l: Led, ctx: Context, tr: EngineTrace, i: int, sigL: bool, sigS: bool, costs: Costs,
          opts: LedgerOpts, lc: LabConst):
    """One ledger step on completed bar i (identical rules to the Pine f_led)."""
    op, hi, lo, cl = ctx.open[i], ctx.high[i], ctx.low[i], ctx.close[i]
    code = 0
    px = NA
    if l.phase == 3:
        code = l.pendEx
        px = op
    if l.phase == 1:
        l.entry = op
        l.entryBar = i
        l.risk = l.dir * (l.entry - l.stop)
        l.mfe = 0.0
        l.phase = 2
        if l.rec is not None:
            l.rec.fillTime = ctx.time[i]
            l.rec.fillPx = op
            l.rec.fillBar = i
        if l.risk <= 0:
            code = EX_GAPSTOP
            px = op
    if l.phase == 2 and code == 0:
        favX = hi if l.dir == 1 else lo
        advX = lo if l.dir == 1 else hi
        stopHit = l.dir * (advX - l.stop) <= 0
        tgtHit = l.dir * (favX - l.target) >= 0
        openBeyondStop = l.dir * (op - l.stop) <= 0
        openBeyondTgt = l.dir * (op - l.target) >= 0
        if stopHit and tgtHit:
            if openBeyondStop:
                ordr = 1
            elif openBeyondTgt:
                ordr = -1
            elif opts.ltf_amb and ctx.m1_count[i] > 1:
                hs, ls = ctx.ltf(i)
                ordr = f_orderAdvFav(hs, ls, l.dir, l.stop, l.target)
            else:
                ordr = 0
            if ordr == 1:
                code = EX_STOP
                px = op if openBeyondStop else l.stop
            elif ordr == -1:
                code = EX_TARGET
                px = op if openBeyondTgt else l.target
            else:
                code = EX_AMBIG
                px = l.stop
        elif stopHit:
            code = EX_STOP
            px = op if openBeyondStop else l.stop
        elif tgtHit:
            code = EX_TARGET
            px = op if openBeyondTgt else l.target
        else:
            l.mfe = max(l.mfe, l.dir * (favX - l.entry))
            thesisFail = (l.dir == 1 and tr.buyInv[i]) or (l.dir == -1 and tr.sellInv[i])
            engineGone = tr.setDir[i] == 0 and not thesisFail
            if thesisFail or engineGone:
                l.pendEx = EX_THESIS if thesisFail else EX_ENGINE
                l.phase = 3
            elif l.kind == K_TIME and i - l.entryBar == lc.ts_bars and l.mfe < lc.ts_mfe_r * l.risk:
                l.pendEx = EX_TIME
                l.phase = 3
                l.timeExits += 1
    if code != 0:
        r = l.rec
        if r is not None:
            r.code = code
            r.exitBar = i
            r.exitPx = px
            r.exitTime = ctx.time[i]
            if code != EX_GAPSTOP and l.risk > 0:
                g = l.dir * (px - l.entry) / l.risk
                r.gross = g
                r.net = g - (costs.spread + costs.slippage * (1 if code == EX_TARGET else 2)) / l.risk
                r.risk = l.risk
                r.mfeR = l.mfe / l.risk
            else:
                r.waDone = True
            l.recs.append(r)
        l.phase = 0
        l.dir = 0
        l.stop = NA
        l.target = NA
        l.pendEx = 0
        l.rec = None
    if l.kind == K_CONT:
        # T2: evaluate the candidate from bar t at the close of t+1
        if l.candBar is not None and i == l.candBar + 1:
            dC = l.candDir
            alive = tr.setDir[i] == dC and tr.setRtc[i] and tr.setRtcBar[i] == l.candSetBar
            past = alive and dC * (cl - l.candClose) > 0
            tp1 = tr.setTp1[i]
            noTp1 = alive and (not isna(tp1)) and dC * ((hi if dC == 1 else lo) - tp1) < 0
            inv = tr.setInv[i]
            okStop = alive and (not isna(inv)) and dC * (cl - inv) > 0
            if alive and past and noTp1 and okStop:
                if l.phase == 0:
                    rc = l.candRec
                    rc.sess = f_sessB(ctx.nyMin[i], lc)
                    rc.entrySigBar = i
                    tp2 = tr.setTp2[i]
                    f_open(l, dC, inv, tp1 if isna(tp2) else tp2, rc)
                else:
                    l.skipBusy += 1
            else:
                l.contFail += 1
            l.candBar = None
        if sigL or sigS:
            l.signals += 1
            d1 = 1 if sigL else -1
            tp1, tp2 = tr.setTp1[i], tr.setTp2[i]
            f1 = tp1 if isna(tp2) else tp2
            p1 = d1 * (tr.setRtcClose[i] - tr.setInv[i]) + costs.spread
            if (not isna(f1)) and p1 > 0:
                l.contCand += 1
                l.candBar = i
                l.candDir = d1
                l.candClose = cl
                l.candSetBar = tr.setRtcBar[i]
                l.candRec = mk_rec(ctx, tr, i, d1)
    elif sigL or sigS:
        l.signals += 1
        if l.sig_filter is not None and not l.sig_filter(i, 1 if sigL else -1):
            l.filtered += 1
        elif l.phase != 0:
            l.skipBusy += 1
        else:
            d0 = 1 if sigL else -1
            tp1, tp2 = tr.setTp1[i], tr.setTp2[i]
            fT = tp1 if isna(tp2) else tp2
            plannedStop = d0 * (tr.setRtcClose[i] - tr.setInv[i]) + costs.spread
            if (not isna(fT)) and plannedStop > 0:
                f_open(l, d0, tr.setInv[i] if l.stop_fn is None else l.stop_fn(i, d0), fT, mk_rec(ctx, tr, i, d0))


def f_wa_all(recs, ctx: Context, n_end: int | None = None):
    """D4 walk-away for booked records (bars AFTER the exit; analysis only)."""
    n = ctx.n if n_end is None else n_end
    for r in recs:
        if r.waDone or r.exitBar is None or isna(r.risk) or not (r.risk > 0):
            continue
        d = r.dir
        for k in range(1, 49):
            j = r.exitBar + k
            if j >= n:
                break
            fv = ctx.high[j] if d == 1 else ctx.low[j]
            av = ctx.low[j] if d == 1 else ctx.high[j]
            if k <= 12:
                r.pBest = max(r.pBest, d * (fv - r.exitPx) / r.risk)
                r.pWorst = max(r.pWorst, d * (r.exitPx - av) / r.risk)
            if k == 1:
                r.wa1 = d * (ctx.close[j] - r.exitPx) / r.risk
            if k == 3:
                r.wa3 = d * (ctx.close[j] - r.exitPx) / r.risk
            if k == 6:
                r.wa6 = d * (ctx.close[j] - r.exitPx) / r.risk
            if k == 12:
                r.wa12 = d * (ctx.close[j] - r.exitPx) / r.risk
            if not isna(r.target) and d * (fv - r.target) >= 0:
                r.tgtAfter = True
            if not isna(r.stop) and d * (av - r.stop) <= 0:
                r.stopAfter = True
            if k >= 48:
                r.waDone = True


@dataclass
class LedgerRun:
    window: tuple
    costs: Costs
    ledgers: dict            # variant -> Led
    open_at_end: dict        # variant -> bool (a trade still open when data ended; not booked)


def run_ledgers(ctx: Context, traces: dict, start_ms: int, end_ms: int, costs: Costs | None = None,
                opts: LedgerOpts | None = None, variants=("B0", "T1", "T2", "T3", "T4", "T5"),
                data_end_ms: int | None = None, stop_fn=None, sig_filter=None) -> LedgerRun:
    """Replay the six ledgers over all bars; signals are taken only when the signal bar's OPEN time
    is inside [start_ms, end_ms] (Pine: inWin = time >= iStartT and time <= iEndT).

    data_end_ms: optional chart data end. Only bars that CLOSED at or before it are processed, like a
    chart whose last confirmed bar ends there (the realtime bar is never processed). Engines are
    causal, so this is identical to truncating the data and re-running everything.

    The loop starts at the first bar whose open time is >= start_ms. That is exact: every ledger is
    flat (phase 0, no candidate) until its first in-window signal, and no ledger reads earlier bars."""
    import bisect
    costs = costs or Costs()
    opts = opts or LedgerOpts()
    lc = ctx.lab
    leds = {v: Led(v, VARIANT_KIND[v], stop_fn=stop_fn, sig_filter=sig_filter) for v in variants}
    T = ctx.time
    n_end = ctx.n if data_end_ms is None else bisect.bisect_right(T, data_end_ms - BAR_MS)
    i0 = bisect.bisect_left(T, start_ms)
    for i in range(i0, n_end):
        inWin = T[i] >= start_ms and T[i] <= end_ms
        for v in variants:
            l = leds[v]
            tr = traces[VARIANT_ENGINE[v]]
            sL = tr.buyPlan[i] and inWin
            sS = tr.sellPlan[i] and inWin
            if l.kind == K_ROLL:
                roll = ctx.isRoll[i]
                if (sL or sS) and roll:
                    l.skipRoll += 1
                sL = sL and not roll
                sS = sS and not roll
            f_led(l, ctx, tr, i, sL, sS, costs, opts, lc)
    for v in variants:
        f_wa_all(leds[v].recs, ctx, n_end)
    return LedgerRun(window=(start_ms, end_ms), costs=costs, ledgers=leds,
                     open_at_end={v: leds[v].phase != 0 for v in variants})
