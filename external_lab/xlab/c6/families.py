"""Cycle 6 family signal generators (CYCLE6_PROTOCOL.md §4). Every rule reads only completed bars:
X-bar k is complete at X.known_at[k]; the context bar used for X-bar k is the latest C bar with
C.known_at <= X.known_at[k]; pivots are used only from their confirmation bar."""
from __future__ import annotations

import bisect
import math

from ..pine import ta
from ..pine.clock import ny_fields, trading_day_keys
from .bars import last_known
from .sim import Signal

CTX = {"15M": "1H", "30M": "1H", "1H": "4H"}
BARS_PER_DAY = {"15M": 92, "30M": 46, "1H": 23}


def ema(xs, n):
    a = 2.0 / (n + 1)
    out = []
    e = None
    for x in xs:
        e = x if e is None else e + a * (x - e)
        out.append(e)
    return out


def cmap(X, C):
    return [last_known(C, t) for t in X.known_at]


# ------------------------------------------------------------------ A: HTF breakout -> pullback -> continuation
def family_A(D, xtf, p=None):
    p = {"pull_atr": 0.25, "cancel_atr": 0.5, "window": 24, "stop_atr": 1.0, "R": 2.0, "max_bars": 96, **(p or {})}
    X, C = D.tf[xtf], D.tf[CTX[xtf]]
    ph = ta.pivothigh(C.high, 3, 3)
    pl = ta.pivotlow(C.low, 3, 3)
    events = []                     # (known_at, dir, level, atr, expiry_known_at)
    lastH = lastL = math.nan
    for m in range(C.n):
        if ph[m] == ph[m]:
            lastH = ph[m]
        if pl[m] == pl[m]:
            lastL = pl[m]
        exp_t = C.known_at[min(m + p["window"], C.n - 1)]
        if lastH == lastH and C.close[m] > lastH:
            events.append((C.known_at[m], 1, lastH, C.atr[m], exp_t))
            lastH = math.nan
        if lastL == lastL and C.close[m] < lastL:
            events.append((C.known_at[m], -1, lastL, C.atr[m], exp_t))
            lastL = math.nan
    sigs = []
    act = {1: None, -1: None}
    ei = 0
    for k in range(1, X.n):
        while ei < len(events) and events[ei][0] <= X.time[k]:
            t, d, lv, a, ex = events[ei]
            act[d] = {"lv": lv, "a": a, "exp": ex, "pulled": None}
            ei += 1
        for d in (1, -1):
            s = act[d]
            if s is None:
                continue
            if X.known_at[k] > s["exp"]:        # the whole setup (pullback + confirmation) lives 24 C-bars
                act[d] = None
                continue
            lv, a = s["lv"], s["a"]
            if d * (X.close[k] - lv) < -p["cancel_atr"] * a:
                act[d] = None
                continue
            if s["pulled"] is None:
                if d * ((X.low[k] if d == 1 else X.high[k]) - lv) <= p["pull_atr"] * a:
                    s["pulled"] = k
                continue
            if k > s["pulled"] and d * (X.close[k] - (X.high[k - 1] if d == 1 else X.low[k - 1])) > 0:
                sigs.append(Signal(X.last5[k], d, lv - d * p["stop_atr"] * a, p["R"], 0.0, "", p["max_bars"], xtf, tag="A"))
                act[d] = None
    return sigs


# ------------------------------------------------------------------ B: HTF trend + consolidation -> expansion
def family_B(D, xtf, p=None):
    p = {"box": 16, "box_atr": 1.5, "ema": 50, "slope": 5, "min_stop_atrx": 1.0, "R": 2.0, "max_bars": 96, **(p or {})}
    X, C = D.tf[xtf], D.tf[CTX[xtf]]
    e = ema(C.close, p["ema"])
    cm = cmap(X, C)
    sigs = []
    n = p["box"]
    for k in range(n, X.n):
        c = cm[k]
        if c < p["slope"] + p["ema"]:
            continue
        up = C.close[c] > e[c] and e[c] > e[c - p["slope"]]
        dn = C.close[c] < e[c] and e[c] < e[c - p["slope"]]
        if not (up or dn):
            continue
        bh = max(X.high[k - n:k])
        bl = min(X.low[k - n:k])
        if bh - bl > p["box_atr"] * C.atr[c]:
            continue
        ax = X.atr[k]
        if up and X.close[k] > bh:
            sigs.append(Signal(X.last5[k], 1, min(bl, X.close[k] - p["min_stop_atrx"] * ax), p["R"], 0, "", p["max_bars"], xtf, tag="B"))
        elif dn and X.close[k] < bl:
            sigs.append(Signal(X.last5[k], -1, max(bh, X.close[k] + p["min_stop_atrx"] * ax), p["R"], 0, "", p["max_bars"], xtf, tag="B"))
    return sigs


# ------------------------------------------------------------------ C: Asian range -> London / NY expansion
def asian_ranges(D):
    c = D.ctx5
    nym = ny_fields(c.time)[0]
    day, _ = trading_day_keys(c.time)
    rng = {}
    for j in range(c.n):
        m = nym[j]
        if m >= 1140 or m < 180:            # 19:00 .. 02:59 New York
            r = rng.setdefault(day[j], [c.high[j], c.low[j], j])
            r[0] = max(r[0], c.high[j])
            r[1] = min(r[1], c.low[j])
            r[2] = j                        # last M5 bar of the range (known at its close)
    return rng


def family_C(D, xtf, p=None):
    p = {"R": 2.0, "max_bars": 96, "stop": "mid", **(p or {})}
    X = D.tf[xtf]
    rng = asian_ranges(D)
    nym = ny_fields(X.time)[0]
    day, _ = trading_day_keys(X.time)
    done = set()
    sigs = []
    for k in range(X.n):
        m = nym[k]
        if not (180 <= m <= 719) or day[k] in done or day[k] not in rng:
            continue
        hi, lo, last = rng[day[k]]
        if X.first5[k] <= last:
            continue
        mid = (hi + lo) / 2
        if X.close[k] > hi:
            d, stop = 1, (mid if p["stop"] == "mid" else lo)
        elif X.close[k] < lo:
            d, stop = -1, (mid if p["stop"] == "mid" else hi)
        else:
            continue
        done.add(day[k])
        sigs.append(Signal(X.last5[k], d, stop, p["R"], 0, "", p["max_bars"], xtf, ny_exit=960, tag="C"))
    return sigs


# ------------------------------------------------------------------ D: volatility compression -> expansion
def family_D(D, xtf, p=None):
    p = {"pct": 0.20, "days": 30, "don": 12, "stop_atr": 1.5, "R": 2.0, "max_bars": 96, **(p or {})}
    X = D.tf[xtf]
    W = p["days"] * BARS_PER_DAY[xtf]
    win = []
    vals = []
    comp = [False] * X.n
    for k in range(X.n):
        a = X.atr[k]
        if a == a:
            if len(vals) >= W // 2:
                r = bisect.bisect_right(win, a) / len(win)
                comp[k] = r <= p["pct"]
            bisect.insort(win, a)
            vals.append(a)
            if len(vals) > W:
                old = vals[-W - 1]
                del win[bisect.bisect_left(win, old)]
    sigs = []
    n = p["don"]
    for k in range(n + 1, X.n):
        if not comp[k - 1]:
            continue
        dh, dl = max(X.high[k - n:k]), min(X.low[k - n:k])
        a = X.atr[k]
        if X.close[k] > dh:
            sigs.append(Signal(X.last5[k], 1, X.close[k] - p["stop_atr"] * a, p["R"], 0, "", p["max_bars"], xtf, tag="D"))
        elif X.close[k] < dl:
            sigs.append(Signal(X.last5[k], -1, X.close[k] + p["stop_atr"] * a, p["R"], 0, "", p["max_bars"], xtf, tag="D"))
    return sigs


# ------------------------------------------------------------------ E: HTF Donchian momentum + chandelier trail
def family_E(D, xtf, p=None):
    """gate: None | "trend4h" (4H close vs EMA50(4H), rising/falling over 5 bars, agrees with the breakout)
             | "compress" (context ATR at or below its trailing 30-feed-day median at the breakout bar)."""
    p = {"don": 20, "stop_atr": 2.0, "trail": 3.0, "max_bars": 30, "R": 0.0, "gate": None, **(p or {})}
    C = D.tf[CTX[xtf]]
    ctf = CTX[xtf]
    gate_ok = [True] * C.n
    if p["gate"] == "trend4h":
        H4 = D.tf["4H"]
        e = ema(H4.close, 50)
        for m in range(C.n):
            h = last_known(H4, C.known_at[m])
            gate_ok[m] = h >= 55 and ((H4.close[h] > e[h] and e[h] > e[h - 5]) - (H4.close[h] < e[h] and e[h] < e[h - 5]))
    elif p["gate"] == "compress":
        W = 30 * {"1H": 23, "4H": 6}[ctf]
        win, vals = [], []
        for m in range(C.n):
            a = C.atr[m]
            gate_ok[m] = bool(win) and len(vals) >= W // 2 and a <= win[len(win) // 2]
            if a == a:
                bisect.insort(win, a)
                vals.append(a)
                if len(vals) > W:
                    del win[bisect.bisect_left(win, vals[-W - 1])]
    sigs = []
    n = p["don"]
    for m in range(n, C.n):
        dh, dl = max(C.high[m - n:m]), min(C.low[m - n:m])
        a = C.atr[m]
        g = gate_ok[m]
        tr_k = 0.0 if p["R"] else p["trail"]
        if C.close[m] > dh and (g is True or g == 1):
            sigs.append(Signal(C.last5[m], 1, C.close[m] - p["stop_atr"] * a, p["R"], tr_k, ctf, p["max_bars"], ctf, tag="E"))
        elif C.close[m] < dl and (g is True or g == -1):
            sigs.append(Signal(C.last5[m], -1, C.close[m] + p["stop_atr"] * a, p["R"], tr_k, ctf, p["max_bars"], ctf, tag="E"))
    return sigs


FAMILIES = {"A": family_A, "B": family_B, "C": family_C, "D": family_D, "E": family_E}
# pre-registered execution TFs (C uses 15M and 30M; protocol §4)
RUNS = [("A", "15M"), ("A", "1H"), ("B", "15M"), ("B", "1H"), ("C", "15M"), ("C", "30M"),
        ("D", "15M"), ("D", "1H"), ("E", "15M"), ("E", "1H")]
