"""Metrics: port of the DEEP LAB f_stats / f_pair plus the research/23 §5 metric set."""
from __future__ import annotations

import math
from dataclasses import asdict, dataclass

from ..engine.constants import EX_AMBIG, EX_TARGET, EX_TIME
from ..pine.ta import isna

NA = float("nan")


def valid(recs):
    """Trades with a valid R (gap-excluded entries have net = na)."""
    return [r for r in recs if not isna(r.net)]


def _mean(xs):
    return sum(xs) / len(xs) if xs else NA


def _sd(xs):
    n = len(xs)
    if n < 2:
        return NA
    m = sum(xs) / n
    sq = sum(x * x for x in xs)
    return math.sqrt(max(sq / n - m * m, 0.0) * n / (n - 1))


def net_at(r, spread, slip):
    nl = 1.0 if r.code == EX_TARGET else 2.0
    return r.gross - (spread + slip * nl) / r.risk


def max_dd(xs):
    cum = peak = mdd = 0.0
    for x in xs:
        cum += x
        peak = max(peak, cum)
        mdd = max(mdd, peak - cum)
    return mdd


def breakeven_spread(rs, slip):
    """Spread s at which mean net R = 0:  sum(gross - (s + slip*nl)/risk) = 0."""
    if not rs:
        return NA
    a = sum(r.gross - slip * (1.0 if r.code == EX_TARGET else 2.0) / r.risk for r in rs)
    b = sum(1.0 / r.risk for r in rs)
    return a / b if b > 0 else NA


@dataclass
class Metrics:
    n: int
    entered: int
    net_exp: float
    gross_exp: float
    net_pf: float
    gross_pf: float
    total_net: float
    total_gross: float
    max_dd: float
    win_pct: float
    avg_win: float
    avg_loss: float
    buy_n: int
    sell_n: int
    buy_exp: float
    sell_exp: float
    buy_se: float
    sell_se: float
    half1_exp: float
    half2_exp: float
    half1_sum: float
    half2_sum: float
    exp_wo_best5: float
    sd: float
    se: float
    t_approx: float
    net_075: float
    net_100_010: float
    breakeven_spread: float
    avg_cost: float
    ambiguous: int
    ambig_upper_exp: float
    time_exits: int

    def dict(self):
        return asdict(self)


def metrics(recs, costs, entered=None) -> Metrics:
    """f_stats (DEEP LAB) + research/23 §5 metrics for one ledger's records (chronological)."""
    rs = valid(recs)
    xs = [r.net for r in rs]
    gs = [r.gross for r in rs]
    n = len(rs)
    wins = [x for x in xs if x > 0]
    losses = [x for x in xs if not x > 0]
    gW = sum(wins)
    gL = -sum(losses)
    gpos = sum(g for g in gs if g > 0)
    gneg = -sum(g for g in gs if not g > 0)
    buys = [r.net for r in rs if r.dir == 1]
    sells = [r.net for r in rs if r.dir != 1]
    h = n // 2
    x5 = NA
    if n > 5:
        top = sum(sorted(xs)[-5:])
        x5 = (sum(xs) - top) / (n - 5)
    sd = _sd(xs)
    mean = _mean(xs)
    amb = [r for r in rs if r.code == EX_AMBIG]
    # upper bound: ambiguous trades scored as the target instead of the stop
    upper = NA
    if n:
        tot = 0.0
        for r in rs:
            if r.code == EX_AMBIG:
                g = r.dir * (r.target - r.fillPx) / r.risk
                tot += g - (costs.spread + costs.slippage * 1) / r.risk
            else:
                tot += r.net
        upper = tot / n
    return Metrics(
        n=n, entered=len(recs) if entered is None else entered,
        net_exp=mean, gross_exp=_mean(gs),
        # PF: na (as Pine) when there are no trades; +inf when there are winners but no losers
        net_pf=(gW / gL if gL > 0 else (math.inf if gW > 0 else NA)),
        gross_pf=(gpos / gneg if gneg > 0 else (math.inf if gpos > 0 else NA)),
        total_net=sum(xs), total_gross=sum(gs), max_dd=max_dd(xs),
        win_pct=(100.0 * len(wins) / n if n else NA), avg_win=_mean(wins), avg_loss=_mean(losses),
        buy_n=len(buys), sell_n=len(sells), buy_exp=_mean(buys), sell_exp=_mean(sells),
        buy_se=(_sd(buys) / math.sqrt(len(buys)) if len(buys) > 1 else NA),
        sell_se=(_sd(sells) / math.sqrt(len(sells)) if len(sells) > 1 else NA),
        half1_exp=(sum(xs[:h]) / h if h > 0 else NA), half2_exp=(sum(xs[h:]) / (n - h) if n - h > 0 else NA),
        half1_sum=sum(xs[:h]), half2_sum=sum(xs[h:]),
        exp_wo_best5=x5, sd=sd, se=(sd / math.sqrt(n) if n > 1 else NA),
        t_approx=(mean / (sd / math.sqrt(n)) if n > 1 and sd and sd > 0 else NA),
        net_075=(_mean([net_at(r, 0.75, costs.slippage) for r in rs]) if n else NA),
        net_100_010=(_mean([net_at(r, 1.00, 0.10) for r in rs]) if n else NA),
        breakeven_spread=breakeven_spread(rs, costs.slippage),
        avg_cost=(_mean([g - x for g, x in zip(gs, xs)]) if n else NA),
        ambiguous=len(amb), ambig_upper_exp=upper,
        time_exits=sum(1 for r in rs if r.code == EX_TIME),
    )


@dataclass
class Paired:
    dR: float
    nI: int
    sI: float
    nR: int
    sR: float
    nC: int
    sC: float
    nCommon: int
    se: float
    z: float
    nRR: int      # removed, B0 signal in the rollover window (T3 direct)
    sRR: float
    nT: int       # common, variant exit = TIME (T4 direct)
    sT: float
    dExp: float
    diffs: list   # per-trade positive-difference candidates: (kind, key, value)

    def dict(self):
        d = asdict(self)
        d.pop("diffs")
        return d


def paired(v_recs, b_recs, sd_b=None) -> Paired:
    """f_pair: trades matched by key (RTC bar * 2 + side). SEΔ = SD(B0) * sqrt(nI + nR + nC)."""
    vb = valid(v_recs)
    bb = valid(b_recs)
    bmap = {r.key: r for r in bb}
    vkeys = {r.key for r in vb}
    sd_b = _sd([r.net for r in bb]) if sd_b is None else sd_b
    nI = nC = nT = nCommon = 0
    sI = sC = sT = 0.0
    diffs = []
    for r in vb:
        c = bmap.get(r.key)
        if c is None:
            nI += 1
            sI += r.net
            diffs.append(("introduced", r.key, r.net))
        else:
            nCommon += 1
            if r.code != c.code or abs(r.net - c.net) > 1e-9:
                nC += 1
                sC += r.net - c.net
                diffs.append(("common", r.key, r.net - c.net))
                if r.code == EX_TIME:
                    nT += 1
                    sT += r.net - c.net
    nR = nRR = 0
    sR = sRR = 0.0
    for r in bb:
        if r.key not in vkeys:
            nR += 1
            sR += r.net
            diffs.append(("removed", r.key, -r.net))
            if r.sess == 0:
                nRR += 1
                sRR += r.net
    dR = sum(r.net for r in vb) - sum(r.net for r in bb)
    se = sd_b * math.sqrt(nI + nR + nC) if not isna(sd_b) else NA
    if nI + nR + nC == 0:
        z = 0.0          # identical trade lists: no difference (Pine shows "—")
    else:
        z = dR / se if (not isna(se) and se > 0) else NA
    dExp = (_mean([r.net for r in vb]) - _mean([r.net for r in bb])) if vb and bb else NA
    return Paired(dR=dR, nI=nI, sI=sI, nR=nR, sR=sR, nC=nC, sC=sC, nCommon=nCommon, se=se, z=z,
                  nRR=nRR, sRR=sRR, nT=nT, sT=sT, dExp=dExp, diffs=diffs)


def dr_without_best5(p: Paired, include_removed=False):
    """ΔR after removing the 5 largest positive per-trade differences.
    research/23 §6 rule 9 names 'introduced trades or Δcommon'; include_removed=True is reported
    descriptively only."""
    kinds = {"introduced", "common"} | ({"removed"} if include_removed else set())
    pos = sorted((v for k, _, v in p.diffs if k in kinds and v > 0), reverse=True)
    return p.dR - sum(pos[:5])
