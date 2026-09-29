"""D1-D5 descriptive buckets (DEEP LAB f_bIdx, fixed a-priori boundaries) and D4 walk-away summary.
Descriptive only: never a filter (research/30 §12)."""
from __future__ import annotations

import math

from ..engine.constants import EX_AMBIG, EX_ENGINE, EX_STOP, EX_TARGET, EX_THESIS, EX_TIME
from ..pine.ta import isna
from .stats import valid

DIMS = [
    ("D1 SESSION (NY, signal bar)", ["ROLLOVER 16:30-18:29", "ASIA 20:00-23:59", "LONDON 02:00-04:59",
                                      "NEW YORK 07:00-09:59", "LONDON CLOSE 10:00-11:59", "OTHER"]),
    ("D2 RANGE/ATR (breakout)", ["< 0.75", "0.75-1.25", "> 1.25", "n/a"]),
    ("D2 BODY/RANGE", ["< 0.5", ">= 0.5", "n/a"]),
    ("D2 CLOSE LOCATION", ["< 0.7", ">= 0.7", "n/a"]),
    ("D2 CLOSE BEYOND TRIGGER/ATR", ["< 0.25", "0.25-0.5", "> 0.5", "n/a"]),
    ("D2 3-CANDLE GAP", ["yes", "no"]),
    ("D3 12-BAR RANGE/ATR (compression)", ["< 2.0", "2.0-3.5", "> 3.5", "n/a"]),
    ("D3 ATR / 1-DAY AVG (breakout)", ["< 0.8", "0.8-1.25", "> 1.25", "n/a"]),
    ("D5 1H vs TRADE", ["aligned", "neutral", "against"]),
    ("D5 15M vs TRADE", ["aligned", "neutral", "against"]),
    ("D5 5M STRUCTURE vs TRADE", ["aligned", "neutral", "against"]),
    ("D5 VOLATILITY (signal bar)", ["LOW < 0.8", "NORMAL 0.8-1.25", "HIGH > 1.25", "n/a"]),
    ("D5 SIDE", ["BUY", "SELL"]),
    ("TRADE ORIGIN", ["PIVOT", "MEMORY", "PDH", "PDL", "PWH", "PWL", "ASIA HIGH", "ASIA LOW"]),
]


def b_idx(r, dim):
    if dim == 0:
        return r.sess
    if dim == 1:
        return 3 if isna(r.rng) else 0 if r.rng < 0.75 else 1 if r.rng <= 1.25 else 2
    if dim == 2:
        return 2 if isna(r.body) else 0 if r.body < 0.5 else 1
    if dim == 3:
        return 2 if isna(r.loc) else 0 if r.loc < 0.7 else 1
    if dim == 4:
        return 3 if isna(r.beyond) else 0 if r.beyond < 0.25 else 1 if r.beyond <= 0.5 else 2
    if dim == 5:
        return 0 if r.gap else 1
    if dim == 6:
        return 3 if isna(r.cr) else 0 if r.cr < 2.0 else 1 if r.cr <= 3.5 else 2
    if dim == 7:
        return 3 if isna(r.vrB) else 0 if r.vrB < 0.8 else 1 if r.vrB <= 1.25 else 2
    if dim == 8:
        return 0 if r.h1 == 1 else 1 if r.h1 == 0 else 2
    if dim == 9:
        return 0 if r.m15 == 1 else 1 if r.m15 == 0 else 2
    if dim == 10:
        return 0 if r.s5 == 1 else 1 if r.s5 == 0 else 2
    if dim == 11:
        return 3 if isna(r.vrS) else 0 if r.vrS < 0.8 else 1 if r.vrS <= 1.25 else 2
    if dim == 12:
        return 0 if r.dir == 1 else 1
    return max(0, min(r.src, 7))


def buckets(recs, sides=("ALL", "BUY", "SELL")):
    """rows: dimension, bucket, side, n, net exp, SE, PF, win %, sum R, diff vs segment exp / SE."""
    rs = valid(recs)
    rows = []
    for side in sides:
        sel = [r for r in rs if side == "ALL" or (side == "BUY" and r.dir == 1) or (side == "SELL" and r.dir != 1)]
        seg_exp = (sum(r.net for r in sel) / len(sel)) if sel else float("nan")
        for dm, (dname, labels) in enumerate(DIMS):
            cells = {}
            for r in sel:
                cells.setdefault(b_idx(r, dm), []).append(r.net)
            for bi, lab in enumerate(labels):
                xs = cells.get(bi, [])
                n = len(xs)
                if n == 0 and lab == "n/a":
                    continue
                mean = sum(xs) / n if n else float("nan")
                sd = math.sqrt(sum((x - mean) ** 2 for x in xs) / (n - 1)) if n > 1 else float("nan")
                se = sd / math.sqrt(n) if n > 1 else float("nan")
                pos = sum(x for x in xs if x > 0)
                neg = -sum(x for x in xs if not x > 0)
                rows.append({"side": side, "dimension": dname, "bucket": lab, "n": n, "net_exp": mean, "se": se,
                             "pf": pos / neg if neg > 0 else float("nan"),
                             "win_pct": 100.0 * sum(1 for x in xs if x > 0) / n if n else float("nan"),
                             "sum_r": sum(xs),
                             "z_vs_segment": ((mean - seg_exp) / se) if (n > 1 and se and se > 0) else float("nan")})
    return rows


WA_TYPES = [("TARGET", EX_TARGET), ("STOP", EX_STOP), ("THESIS", EX_THESIS), ("AMBIGUOUS", EX_AMBIG),
            ("TIME", EX_TIME), ("ENGINE END", EX_ENGINE), ("ALL", 0)]


def walkaway(recs):
    rs = valid(recs)
    out = []
    for nm, cd in WA_TYPES:
        sel = [r for r in rs if cd == 0 or r.code == cd]
        done = [r for r in sel if r.waDone]
        row = {"exit_type": nm, "n": len(sel), "done": len(done), "pending": len(sel) - len(done)}
        for k in ("wa1", "wa3", "wa6", "wa12"):
            xs = [getattr(r, k) for r in sel if not isna(getattr(r, k))]
            row[k] = sum(xs) / len(xs) if xs else float("nan")
        w12 = [r for r in sel if not isna(r.wa12)]
        row["best12"] = sum(r.pBest for r in w12) / len(w12) if w12 else float("nan")
        row["worst12"] = sum(r.pWorst for r in w12) / len(w12) if w12 else float("nan")
        loss_type = cd in (EX_STOP, EX_THESIS, EX_AMBIG, EX_TIME)
        row["target_later_pct"] = (100.0 * sum(r.tgtAfter for r in done) / len(done)) if (done and (loss_type or cd == 0)) else float("nan")
        row["stop_later_pct"] = (100.0 * sum(r.stopAfter for r in done) / len(done)) if (done and cd in (EX_TARGET, 0)) else float("nan")
        out.append(row)
    return out


def knockon(pT3, pT4, led3, led4):
    """Knock-on separation (research/30 §0/§4/§6)."""
    return {
        "T3": {"direct_removed_n": pT3.nRR, "direct_removed_sumR": pT3.sRR,
               "knockon_removed_n": pT3.nR - pT3.nRR, "knockon_removed_sumR": pT3.sR - pT3.sRR,
               "knockon_introduced_n": pT3.nI, "knockon_introduced_sumR": pT3.sI,
               "signals_skipped_in_window": led3.skipRoll},
        "T4": {"direct_time_exits_common_n": pT4.nT, "direct_time_exits_common_dR": pT4.sT,
               "knockon_introduced_n": pT4.nI, "knockon_introduced_sumR": pT4.sI,
               "knockon_removed_n": pT4.nR, "knockon_removed_sumR": pT4.sR, "all_time_exits": led4.timeExits},
    }
