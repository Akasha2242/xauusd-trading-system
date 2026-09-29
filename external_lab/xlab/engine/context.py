"""Per-bar series context = everything the DEEP LAB script computes as series outside the engines.

Built once per dataset (and per Pine-semantics choice); read by the three engines and the ledgers.
Every field is computed exactly as the Pine script does on a confirmed historical bar.
"""
from __future__ import annotations

import bisect
from dataclasses import dataclass, field

import numpy as np

from ..config import EngineParams, LabConst, PineSemantics
from ..pine import ta
from ..pine.clock import ny_fields, trading_day_keys
from .constants import S_BEAR, S_BULL, S_RANGE, S_TRANS

NA = float("nan")
BAR_MS = 5 * 60 * 1000


@dataclass
class Bars:
    """5M chart bars (+ optional 1M intrabars) of ONE price component (bid / mid / ask)."""
    time: list          # bar open time, epoch ms UTC
    open: list
    high: list
    low: list
    close: list
    m1_time: list = field(default_factory=list)
    m1_high: list = field(default_factory=list)
    m1_low: list = field(default_factory=list)
    component: str = "?"

    def __len__(self):
        return len(self.time)

    @classmethod
    def from_frames(cls, m5, m1=None, component="mid"):
        """m5 / m1: pandas DataFrames with columns time (ms), o, h, l, c for one component."""
        b = cls(time=m5["time"].astype("int64").tolist(), open=m5["o"].astype(float).tolist(),
                high=m5["h"].astype(float).tolist(), low=m5["l"].astype(float).tolist(),
                close=m5["c"].astype(float).tolist(), component=component)
        if m1 is not None and len(m1):
            b.m1_time = m1["time"].astype("int64").tolist()
            b.m1_high = m1["h"].astype(float).tolist()
            b.m1_low = m1["l"].astype(float).tolist()
        return b

    def slice_until(self, end_ms_exclusive):
        """Bars whose OPEN time < end (the realtime/unconfirmed bar is never processed in Pine)."""
        n = bisect.bisect_left(self.time, end_ms_exclusive)
        # a bar is confirmed only if it CLOSED before the data end
        while n > 0 and self.time[n - 1] + BAR_MS > end_ms_exclusive:
            n -= 1
        m = bisect.bisect_left(self.m1_time, self.time[n - 1] + BAR_MS) if (self.m1_time and n) else 0
        return Bars(self.time[:n], self.open[:n], self.high[:n], self.low[:n], self.close[:n],
                    self.m1_time[:m], self.m1_high[:m], self.m1_low[:m], self.component)

    def slice_from(self, start_ms):
        n0 = bisect.bisect_left(self.time, start_ms)
        m0 = bisect.bisect_left(self.m1_time, start_ms) if self.m1_time else 0
        return Bars(self.time[n0:], self.open[n0:], self.high[n0:], self.low[n0:], self.close[n0:],
                    self.m1_time[m0:], self.m1_high[m0:], self.m1_low[m0:], self.component)


def f_classify(lastPH, prevPH, lastPL, prevPL, c):
    code = S_RANGE
    if not (ta.isna(lastPH) or ta.isna(prevPH) or ta.isna(lastPL) or ta.isna(prevPL)):
        hh = lastPH > prevPH
        hl = lastPL > prevPL
        if hh and hl:
            code = S_BULL
        elif (not hh) and (not hl):
            code = S_BEAR
        else:
            code = S_RANGE if (c <= lastPH and c >= lastPL) else S_TRANS
    return code


def _htf_codes(bars: Bars, period_ms: int, sem: PineSemantics):
    """request.security(tickerid, <HTF>, f_htfStructure(2, 2), lookahead_on) for every chart bar.

    f_htfStructure returns [code[1], ...]; with lookahead_on on history a chart bar inside HTF bar k
    receives the value computed on HTF bar k, i.e. code of HTF bar k-1 (completed information only).
    HTF bars are aligned on UTC multiples of the period (whole hours / quarter hours; the feed's
    17:00 New York session start is on the hour, so the alignment is identical)."""
    t = np.asarray(bars.time, dtype="int64")
    hk = t // period_ms
    # group consecutive chart bars into HTF bars
    starts = np.flatnonzero(np.r_[True, hk[1:] != hk[:-1]])
    ends = np.r_[starts[1:], len(t)]
    H = np.asarray(bars.high)
    L = np.asarray(bars.low)
    C = np.asarray(bars.close)
    hh = [float(H[s:e].max()) for s, e in zip(starts, ends)]
    ll = [float(L[s:e].min()) for s, e in zip(starts, ends)]
    cc = [float(C[e - 1]) for e in ends]
    ph = ta.pivothigh(hh, 2, 2, sem.pivot_left_strict, sem.pivot_right_strict)
    pl = ta.pivotlow(ll, 2, 2, sem.pivot_left_strict, sem.pivot_right_strict)
    lastPH = prevPH = lastPL = prevPL = NA
    codes = []
    for k in range(len(hh)):
        if not ta.isna(ph[k]):
            prevPH = lastPH
            lastPH = ph[k]
        if not ta.isna(pl[k]):
            prevPL = lastPL
            lastPL = pl[k]
        codes.append(f_classify(lastPH, prevPH, lastPL, prevPL, cc[k]))
    out = [S_RANGE] * len(t)
    grp = np.zeros(len(t), dtype=int)
    for g, (s, e) in enumerate(zip(starts, ends)):
        grp[s:e] = g
    for i in range(len(t)):
        g = grp[i]
        # na (first HTF bar) -> f_align(na) = neutral; represented as S_RANGE (neutral) here
        out[i] = codes[g - 1] if g >= 1 else None
    return out


@dataclass
class Context:
    n: int
    time: list
    open: list
    high: list
    low: list
    close: list
    close1: list
    atr: list
    ph5: list
    pl5: list
    winLow: list
    winHigh: list
    mph: list
    mpl: list
    m1_start: list
    m1_count: list
    m1_high: list
    m1_low: list
    nyMin: list
    nyKey: list
    isRoll: list
    pdH: list
    pdL: list
    pwH: list
    pwL: list
    asHv: list
    asLv: list
    atr1: list
    hi2: list
    lo2: list
    cr12: list
    atrAvg1: list
    h1Code: list
    m15Code: list
    params: EngineParams
    lab: LabConst
    sem: PineSemantics

    def ltf(self, i):
        """request.security_lower_tf(tickerid, "1", [high, low]) arrays for chart bar i."""
        s = self.m1_start[i]
        c = self.m1_count[i]
        return self.m1_high[s:s + c], self.m1_low[s:s + c]


def build_context(bars: Bars, params: EngineParams | None = None, lab: LabConst | None = None,
                  sem: PineSemantics | None = None, with_htf: bool = True) -> Context:
    p = params or EngineParams()
    lc = lab or LabConst()
    sm = sem or PineSemantics()
    n = len(bars)
    H, L, C, O, T = bars.high, bars.low, bars.close, bars.open, bars.time

    atr = ta.atr(H, L, C, p.atr_len)
    ph5 = ta.pivothigh(H, p.p5l, p.p5r, sm.pivot_left_strict, sm.pivot_right_strict)
    pl5 = ta.pivotlow(L, p.p5l, p.p5r, sm.pivot_left_strict, sm.pivot_right_strict)
    winLow = ta.lowest(L, p.p5l + p.p5r + 1)
    winHigh = ta.highest(H, p.p5l + p.p5r + 1)
    mph = ta.pivothigh(H, p.min_l, p.min_r, sm.pivot_left_strict, sm.pivot_right_strict)
    mpl = ta.pivotlow(L, p.min_l, p.min_r, sm.pivot_left_strict, sm.pivot_right_strict)
    close1 = ta.shift(C, 1)

    # 1M intrabars inside each 5M bar: open time in [t, t + 5 min)
    if bars.m1_time:
        mt = np.asarray(bars.m1_time, dtype="int64")
        tt = np.asarray(T, dtype="int64")
        lo_idx = np.searchsorted(mt, tt, side="left")
        hi_idx = np.searchsorted(mt, tt + BAR_MS, side="left")
        m1_start = lo_idx.tolist()
        m1_count = (hi_idx - lo_idx).tolist()
    else:
        m1_start = [0] * n
        m1_count = [0] * n

    nyMin, nyKey, _wd = ny_fields(T)
    isRoll = [(m >= lc.roll_from and m <= lc.roll_to) for m in nyMin]

    # T5 previous day / week high-low of the FEED sessions (17:00 New York boundary), [1] + lookahead_on
    dayKey, weekKey = trading_day_keys(T)
    pdH, pdL = _prev_period_hl(dayKey, H, L)
    pwH, pwL = _prev_period_hl(weekKey, H, L)

    # T5 Asian range (20:00-23:59 NY), final at the first bar >= 00:00 NY, valid that NY date outside the window
    asRunH = asRunL = asH = asL = NA
    asKey = None
    prevAsia = False
    asHv = [NA] * n
    asLv = [NA] * n
    for i in range(n):
        nyAsia = nyMin[i] >= 1200
        if nyAsia:
            if not prevAsia:
                asRunH = H[i]
                asRunL = L[i]
            else:
                asRunH = max(asRunH, H[i])
                asRunL = min(asRunL, L[i])
        elif prevAsia:
            asH = asRunH
            asL = asRunL
            asKey = nyKey[i]
        prevAsia = nyAsia
        if asKey is not None and nyKey[i] == asKey and not nyAsia:
            asHv[i] = asH
            asLv[i] = asL

    # D2 / D3 inputs (previous completed bars only)
    atr1 = ta.shift(atr, 1)
    hi2 = ta.shift(H, 2)
    lo2 = ta.shift(L, 2)
    h12 = ta.shift(ta.highest(H, 12), 1)
    l12 = ta.shift(ta.lowest(L, 12), 1)
    cr12 = [a - b for a, b in zip(h12, l12)]
    atrAvg1 = ta.shift(ta.sma_fast(atr, 288), 1)

    if with_htf and n:
        h1Code = _htf_codes(bars, 60 * 60 * 1000, sm)
        m15Code = _htf_codes(bars, 15 * 60 * 1000, sm)
    else:
        h1Code = [None] * n
        m15Code = [None] * n

    return Context(n=n, time=T, open=O, high=H, low=L, close=C, close1=close1, atr=atr, ph5=ph5, pl5=pl5,
                   winLow=winLow, winHigh=winHigh, mph=mph, mpl=mpl, m1_start=m1_start, m1_count=m1_count,
                   m1_high=bars.m1_high, m1_low=bars.m1_low, nyMin=nyMin, nyKey=nyKey, isRoll=isRoll,
                   pdH=pdH, pdL=pdL, pwH=pwH, pwL=pwL, asHv=asHv, asLv=asLv, atr1=atr1, hi2=hi2, lo2=lo2,
                   cr12=cr12, atrAvg1=atrAvg1, h1Code=h1Code, m15Code=m15Code, params=p, lab=lc, sem=sm)


def _prev_period_hl(keys, H, L):
    """[high[1], low[1]] of the period series with lookahead_on: the previous COMPLETED period."""
    n = len(keys)
    outH = [NA] * n
    outL = [NA] * n
    prevH = prevL = NA
    curH = curL = NA
    cur = None
    for i in range(n):
        k = keys[i]
        if k != cur:
            if cur is not None:
                prevH, prevL = curH, curL
            cur = k
            curH, curL = H[i], L[i]
        else:
            curH = max(curH, H[i])
            curL = min(curL, L[i])
        outH[i] = prevH
        outL[i] = prevL
    return outH, outL
