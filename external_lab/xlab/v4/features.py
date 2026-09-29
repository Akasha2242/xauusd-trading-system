"""research/50 §4: signal-time features of every B0 signal (the RTC bar i with a valid plan).

Every feature reads bars <= i only: the engine's frozen setup (Snap), the context series at i, and the
confirmed-pivot channel state after i. Nothing here reads a trade outcome.
"""
from __future__ import annotations

import math

from ..engine.constants import SRC_MEM
from ..ledger.ledger import f_align, f_sessB
from ..pine.ta import isna
from .channel import channel_series

NA = float("nan")
BASE_SPREAD = 0.50


def signal_bars(tr):
    """Bars where the engine emits a BUY / SELL signal with a valid plan (what the B0 ledger reads)."""
    return [i for i in range(tr.n) if tr.buyPlan[i] or tr.sellPlan[i]]


def features(ctx, tr, bars=None, chan=None):
    """-> {signal bar: feature dict}. `chan` = channel_series(ctx) (computed if omitted)."""
    cd, clo, cw = chan if chan is not None else channel_series(ctx)
    out = {}
    H, L = ctx.high, ctx.low
    for i in (bars if bars is not None else signal_bars(tr)):
        s = tr.snaps[i]
        d = 1 if tr.buyPlan[i] else -1
        C = ctx.close[i]
        S = s.stop
        T = s.tp1 if isna(s.tp2) else s.tp2
        T1 = s.tp1
        zNear = s.zTop if d == 1 else s.zBot
        risk = d * (C - S)
        rr = d * (T - C) / risk if (risk > 0 and not isna(T)) else NA
        b = s.confBar if s.confBar is not None else i
        fav = max(H[b:i + 1]) if d == 1 else min(L[b:i + 1])
        den = d * (T1 - zNear)
        prog = d * (fav - zNear) / den if (not isna(T1) and den > 0) else NA
        rg = H[i] - L[i]
        rtc_loc = ((C - L[i]) / rg if d == 1 else (H[i] - C) / rg) if rg > 0 else 0.5
        a = ctx.atr[i]
        adv = L[i] if d == 1 else H[i]
        depth = d * (s.level - adv) / a if a > 0 else NA
        aa = ctx.atrAvg1[i]
        vol = ctx.atr1[i] / aa if aa > 0 else NA
        sess = f_sessB(ctx.nyMin[i], ctx.lab)
        h1c, m15c = ctx.h1Code[i], ctx.m15Code[i]
        ch_dir = d * cd[i]
        if cd[i] != 0 and cw[i] > 0:
            up = clo[i] + cw[i]
            ch_pos = (C - clo[i]) / cw[i] if d == 1 else (up - C) / cw[i]
        else:
            ch_pos = NA
        out[i] = {
            "bar": i, "time": ctx.time[i], "dir": d,
            "rr": rr, "risk_usd": risk, "cost_share": (BASE_SPREAD / risk) if risk > 0 else NA,
            "tests": s.tests, "lvl_age": s.setAge, "members": s.members, "mem": 1 if s.src == SRC_MEM else 0,
            "bo_rng": s.rng, "bo_body": s.body, "bo_loc": s.loc, "bo_beyond": s.beyond,
            "bo_to_rtc": i - b, "prog": prog, "rtc_loc": rtc_loc, "depth": depth, "vol": vol,
            "sess": sess, "sess_active": 1 if sess in (2, 3, 4) else 0,
            "h1": f_align(d, h1c) if h1c is not None else 0, "m15": f_align(d, m15c) if m15c is not None else 0,
            "s5": f_align(d, s.s5), "ch_dir": ch_dir, "ch_pos": ch_pos,
        }
    return out


def ok(x, thr, ge=True):
    return (not isna(x)) and (x >= thr if ge else x <= thr)


# research/50 §5: single candidates. Each predicate reads ONE feature dict (signal-time only).
SINGLES = {
    "A1": lambda f: ok(f["rr"], 1.0),
    "A2": lambda f: ok(f["rr"], 1.5),
    "A3": lambda f: ok(f["risk_usd"], 5.00),
    "B1": lambda f: f["tests"] == 0,
    "B2": lambda f: f["tests"] >= 1,
    "B3": lambda f: f["lvl_age"] <= 72,
    "B4": lambda f: f["members"] >= 2,
    "C1": lambda f: f["bo_to_rtc"] <= 12,
    "C2": lambda f: ok(f["prog"], 0.50, ge=False),
    "C3": lambda f: ok(f["rtc_loc"], 0.60),
    "C4": lambda f: ok(f["depth"], 0.25, ge=False),
    "D1": lambda f: ok(f["vol"], 1.0),
    "D2": lambda f: f["ch_dir"] >= 0,
    "D3": lambda f: math.isnan(f["ch_pos"]) or f["ch_pos"] <= 0.75,
    "D4": lambda f: (f["h1"] >= 0) if f["dir"] == 1 else (f["h1"] == 1),
}
FAMILY = {k: k[0] for k in list(SINGLES) + ["E1", "E2", "E3"]}
ALL_SINGLES = list(SINGLES) + ["E1", "E2", "E3"]
