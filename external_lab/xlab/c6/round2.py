"""Cycle 6 Round 2 (CYCLE6_ROUND2_ADDENDUM.md): F session drift, G daily range-extension reversal.
python -m xlab.c6.round2 --step 1   (DEV baselines + benchmarks)"""
from __future__ import annotations

import bisect
import json
import random
import sys

from ..config import fmt_utc
from ..pine.clock import ny_fields, trading_day_keys
from ..wf.core import metrics
from .bars import last_known
from .data import load
from .run import DEV, FWD, OUT, summarize
from .sim import Signal, Sim, one_slot, simulate_all


def _atr1h(D, j):
    H = D.tf["1H"]
    k = last_known(H, D.ctx5.time[j] + 300_000)
    return H.atr[k] if k >= 14 else float("nan")


def family_F(D, which, p=None):
    p = {"stop_atr": 2.5, **(p or {})}
    c = D.ctx5
    nym = ny_fields(c.time)[0]
    day, _ = trading_day_keys(c.time)
    sigs = []
    seen = set()
    for j in range(1, c.n):
        if which == "F1":
            ok = day[j] != day[j - 1]                              # first M5 bar of a feed day (18:00 NY open)
            d, exit_min = 1, 480
        else:
            ok = 480 <= nym[j] < 1020 and (day[j], "F2") not in seen
            d, exit_min = -1, 960
        if not ok:
            continue
        seen.add((day[j], which))
        a = _atr1h(D, j - 1)
        if a != a:
            continue
        # entry at the open of bar j (decision at the close of bar j-1); stop from that open
        stop = c.open[j] - d * p["stop_atr"] * a
        sigs.append(Signal(j - 1, d, stop, 0.0, 0.0, "", 0, "", exit_min, tag=which))
    return sigs


def family_G(D, p=None):
    p = {"ext": 2.0, "zone": 0.10, "stop_atr": 0.5, "R": 2.0, "max_bars": 24, **(p or {})}
    H, DD = D.tf["1H"], D.tf["D"]
    hday, _ = trading_day_keys(H.time)
    dday, _ = trading_day_keys(DD.time)
    dpos = {k: i for i, k in enumerate(dday)}
    sigs = []
    cur, dh, dl, fired = None, None, None, False
    for k in range(H.n):
        if hday[k] != cur:
            cur, dh, dl, fired = hday[k], H.high[k], H.low[k], False
        else:
            dh, dl = max(dh, H.high[k]), min(dl, H.low[k])
        i = dpos.get(cur)
        if fired or i is None or i < 20 or H.atr[k] != H.atr[k]:
            continue
        adr = sum(DD.high[i - 20:i]) / 20 - sum(DD.low[i - 20:i]) / 20
        rg = dh - dl
        if rg < p["ext"] * adr or rg <= 0:
            continue
        pos = (H.close[k] - dl) / rg
        a = H.atr[k]
        if pos >= 1 - p["zone"]:
            sigs.append(Signal(H.last5[k], -1, dh + p["stop_atr"] * a, p["R"], 0, "", p["max_bars"], "1H", 1020, tag="G"))
            fired = True
        elif pos <= p["zone"]:
            sigs.append(Signal(H.last5[k], 1, dl - p["stop_atr"] * a, p["R"], 0, "", p["max_bars"], "1H", 1020, tag="G"))
            fired = True
    return sigs


def bench(D, S, sigs, T, w, side="rand", hold_from=None, seeds=20):
    """Random entry times (any M5 bar in the window for F; any 1H close for G), 3 x the family's trades per year,
    same exits / stop distance in ATR(1H); side = 'long' | 'short' | 'rand' (family mix) | 'ma'."""
    c = D.ctx5
    t5 = c.time
    tpl = sigs[0]
    ratios = [abs(c.open[s.dec5 + 1] - s.stop) / _atr1h(D, s.dec5) for s in sigs[:3000] if s.dec5 + 1 < c.n]
    ratios = [r for r in ratios if r == r]
    if tpl.tag == "G":
        H = D.tf["1H"]
        pool = [H.last5[k] for k in range(H.n) if w[0] <= t5[H.last5[k]] <= w[1]]
    else:
        pool = [j for j in range(1, c.n - 1) if w[0] <= t5[j] <= w[1]]
    hold = None
    if tpl.tag in ("F1", "F2"):
        hs = sorted(o.exit - o.fill for o in T)
        hold = hs[len(hs) // 2]
    cnt = {}
    for o in T:
        y = fmt_utc(t5[o.sig])[:4]
        cnt[y] = cnt.get(y, 0) + 1
    by_y = {}
    for j in pool:
        by_y.setdefault(fmt_utc(t5[j])[:4], []).append(j)
    ls = sum(o.dir == 1 for o in T) / len(T)
    Hh = D.tf["4H"]
    from ..pine import ta
    sma = ta.sma(Hh.close, 50)
    out = []
    for sd in range(seeds):
        rnd = random.Random(sd * 7919 + 3)
        ss = []
        for y, js in by_y.items():
            for j in sorted(rnd.sample(js, min(len(js), 3 * cnt.get(y, 0)))):
                a = _atr1h(D, j)
                if a != a:
                    continue
                if side == "long":
                    d = 1
                elif side == "short":
                    d = -1
                elif side == "ma":
                    h = last_known(Hh, t5[j] + 300_000)
                    if h < 50:
                        continue
                    d = 1 if Hh.close[h] > sma[h] else -1
                else:
                    d = 1 if rnd.random() < ls else -1
                stop = c.open[j + 1] - d * rnd.choice(ratios) * a
                if hold:
                    ss.append(Signal(j, d, stop, 0.0, 0, "", hold, "5M", -1, "bench"))
                else:
                    ss.append(Signal(j, d, stop, tpl.tgt_R, 0, "", tpl.max_bars, tpl.bars_tf, tpl.ny_exit, "bench"))
        out.append(one_slot(simulate_all(S, ss)))
    g = sorted(metrics(r)["gross_exp"] for r in out if r)
    n = sorted(metrics(r)["net_exp"] for r in out if r)
    return {"gross_median": g[len(g) // 2], "net_median": n[len(n) // 2], "gross_p90": g[int(0.9 * len(g))], "hold_m5": hold}


def step1():
    D = load()
    S = Sim(D)
    res = {}
    runs = {"F1": family_F(D, "F1"), "F2": family_F(D, "F2"), "G": family_G(D)}
    for fid, sigs in runs.items():
        T = one_slot(simulate_all(S, sigs), D.ctx5.time, *DEV)
        m = summarize(T, D, D.spr5)
        b = {"RAND": bench(D, S, sigs, T, DEV, "rand"), "LONG": bench(D, S, sigs, T, DEV, "long"),
             "SHORT": bench(D, S, sigs, T, DEV, "short"), "MA": bench(D, S, sigs, T, DEV, "ma")}
        ref = {"F1": "LONG", "F2": "SHORT", "G": "RAND"}[fid]
        keep = m["n"] >= 100 and m["gross_exp"] >= 0.05 and m["gross_exp"] - b["RAND"]["gross_median"] >= 0.03 \
            and m["gross_exp"] - b[ref]["gross_median"] >= 0.03
        res[fid] = {"metrics": m, "bench": b, "decision": "RETAIN" if keep else "ABANDON"}
        print(f"{fid:3s} n={m['n']:4d} gross={m['gross_exp']:+.3f} net={m['net_exp']:+.3f} pf={m['pf']:.2f} st={m['net_stress']:+.3f} "
              f"hi={m['net_high']:+.3f} | " + " ".join(f"{k} g={v['gross_median']:+.3f}" for k, v in b.items()) +
              f" -> {res[fid]['decision']}  years={ {y: round(v['net_exp'], 3) for y, v in m['years'].items()} }", flush=True)
    (OUT / "round2_step1_dev.json").write_text(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    {"1": step1}[sys.argv[sys.argv.index("--step") + 1]]()
