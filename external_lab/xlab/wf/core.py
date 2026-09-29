"""Cycle 5 helpers: engine builds (frozen B0 or scale variants), extra regime features, metrics on Out lists."""
from __future__ import annotations

import math
from dataclasses import replace

from .. import pipeline
from ..config import EngineParams, LabConst, fmt_utc, load_config, parse_utc
from ..engine.context import build_context
from ..engine.run import run_engines
from ..research import frozen_semantics
from ..v4.channel import channel_series
from ..v4.features import features, signal_bars

NA = float("nan")
COSTS = {"BASE": (0.50, 0.0), "STRESS": (0.75, 0.0), "HIGH": (1.00, 0.10)}

# research/56 family G: engine scale variants (G0 = frozen B0)
ENGINES = {
    "G0": {},
    "G5": {"p5l": 5, "p5r": 5},
    "G8": {"p5l": 8, "p5r": 8},
    "GA": {"trig_mode": "ATR BASED", "zone_mode": "ATR BASED", "ent_mode": "ATR BASED", "rec_mode": "ATR BASED"},
}


def load_bars(cfg=None, start=None, end=None):
    from ..data import store
    cfg = cfg or load_config()
    comp, sem = frozen_semantics()
    a = parse_utc(start or cfg["data"]["start_utc"])
    b = parse_utc(end or cfg["data"]["end_utc"])
    bars = pipeline.bars_from_cache(cfg, comp, a, b)
    m5 = store.load(cfg, "M5", a, b)
    spr = (m5["ask_o"] - m5["bid_o"]).tolist()
    assert m5["time"].astype("int64").tolist() == list(bars.time)
    return bars, sem, spr


def build(bars, sem, engine="G0"):
    params = replace(EngineParams(), **ENGINES[engine])
    ctx = build_context(bars, params, LabConst(), sem, with_htf=True)
    tr = run_engines(ctx, names=("B",))["B"]
    return ctx, tr


def day_trend(ctx, n_days=20):
    """+1 / -1 / 0: signal close vs the SMA of the last n_days COMPLETED feed-day closes (bars <= i only)."""
    out = [0] * ctx.n
    closes = []
    key = ctx.nyKey
    for i in range(ctx.n):
        if i > 0 and key[i] != key[i - 1]:
            closes.append(ctx.close[i - 1])         # the previous feed day just completed
        if len(closes) >= n_days:
            sma = sum(closes[-n_days:]) / n_days
            out[i] = 1 if ctx.close[i] > sma else (-1 if ctx.close[i] < sma else 0)
    return out


def all_features(ctx, tr):
    F = features(ctx, tr, chan=channel_series(ctx))
    dt = day_trend(ctx)
    for i, f in F.items():
        f["d20"] = f["dir"] * dt[i]                   # +1 = trade with the 20-day trend
        f["zone_w"] = (tr.snaps[i].zTop - tr.snaps[i].zBot) / ctx.atr[i] if ctx.atr[i] > 0 else NA
        f["year"] = fmt_utc(ctx.time[i])[:4]
    return F


def _sd(xs):
    n = len(xs)
    if n < 2:
        return NA
    m = sum(xs) / n
    return math.sqrt(max(sum((x - m) ** 2 for x in xs) / (n - 1), 0.0))


def max_dd(xs):
    c = p = d = 0.0
    for x in xs:
        c += x
        p = max(p, c)
        d = max(d, p - c)
    return d


def metrics(outs, cost="BASE", spr=None):
    v = [o for o in outs if o.gross == o.gross]
    n = len(v)
    if n == 0:
        return {"n": 0}
    sp, sl = COSTS[cost]
    net = [o.net(sp, sl) for o in v]
    g = [o.gross for o in v]
    wins = [x for x in net if x > 0]
    loss = [x for x in net if x <= 0]
    sd = _sd(net)
    m = sum(net) / n
    h = n // 2
    buy = [x for x, o in zip(net, v) if o.dir == 1]
    sell = [x for x, o in zip(net, v) if o.dir != 1]
    streak = cur = 0
    for x in net:
        cur = cur + 1 if x <= 0 else 0
        streak = max(streak, cur)
    d = {"n": n, "buy_n": len(buy), "sell_n": len(sell), "gross_exp": sum(g) / n, "net_exp": m,
         "total_gross": sum(g), "total_net": sum(net),
         "pf": (sum(wins) / -sum(loss)) if sum(loss) < 0 else math.inf, "win_pct": 100 * len(wins) / n,
         "avg_win": sum(wins) / len(wins) if wins else NA, "avg_loss": sum(loss) / len(loss) if loss else NA,
         "max_dd": max_dd(net), "se": sd / math.sqrt(n) if n > 1 else NA, "lb": m - (sd / math.sqrt(n) if n > 1 else 0),
         "half1": sum(net[:h]) / h if h else NA, "half2": sum(net[h:]) / (n - h),
         "buy_exp": sum(buy) / len(buy) if buy else NA, "sell_exp": sum(sell) / len(sell) if sell else NA,
         "avg_cost": sum(gg - x for gg, x in zip(g, net)) / n, "max_consec_losses": streak,
         "worst": min(net), "best": max(net)}
    if spr is not None:
        rn = [o.gross - (spr[o.fill] + spr[o.exit]) / 2 / o.risk for o in v]
        d["net_real"] = sum(rn) / n
    return d


def paired_z(outs, ctrl):
    """research/23 approximate paired statistic vs CONTROL (matched by signal bar): SE = SD(ctrl) sqrt(changed)."""
    a = {o.sig: o.net() for o in outs if o.gross == o.gross}
    b = {o.sig: o.net() for o in ctrl if o.gross == o.gross}
    dR = sum(a.values()) - sum(b.values())
    ch = sum(1 for k in set(a) | set(b) if (k not in a) or (k not in b) or abs(a[k] - b[k]) > 1e-12)
    sd = _sd(list(b.values()))
    se = sd * math.sqrt(ch) if ch else NA
    return dR, (dR / se if ch and se > 0 else 0.0)


def paired_gross_z(outs, ctrl):
    a = {o.sig: o.gross for o in outs if o.gross == o.gross}
    b = {o.sig: o.gross for o in ctrl if o.gross == o.gross}
    dG = sum(a.values()) - sum(b.values())
    ch = sum(1 for k in set(a) | set(b) if (k not in a) or (k not in b) or abs(a[k] - b[k]) > 1e-12)
    sd = _sd(list(b.values()))
    return dG, (dG / (sd * math.sqrt(ch)) if ch and sd > 0 else 0.0)
