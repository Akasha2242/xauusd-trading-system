"""Cycle 6 benchmarks (CYCLE6_PROTOCOL.md §5): RAND, LONG and MA, using the family's own exit rules.

Entry times are drawn uniformly from the family's eligible execution bars (the session window for Family C),
3 x the family's trade count per year; stop distance in ATR units is drawn from the family's own signals;
exits (R target / trail / bar cap / session exit) are copied from a family signal. One-slot ledger."""
from __future__ import annotations

import random

import bisect

from ..config import fmt_utc
from ..pine import ta
from ..pine.clock import ny_fields
from .families import CTX
from .sim import Signal, one_slot, simulate_all


def _templates(D, sigs, xtf):
    X = D.tf[xtf]
    atr_at = {j: X.atr[k] for k, j in enumerate(X.last5)}
    if sigs and sigs[0].tag == "E":
        C = D.tf[CTX[xtf]]
        atr_at = {j: C.atr[k] for k, j in enumerate(C.last5)}
    ratios = []
    for s in sigs:
        a = atr_at.get(s.dec5)
        if a and a == a and a > 0:
            ratios.append(abs(D.ctx5.close[s.dec5] - s.stop) / a)
    return ratios, atr_at


def benchmark(D, fam, xtf, sigs, traded, w0, w1, kind="RAND", seeds=20):
    """traded: the family's one-slot trades in [w0, w1] (for counts per year and side mix)."""
    if not traded:
        return []
    ratios, atr_at = _templates(D, sigs, xtf)
    tpl = sigs[0]
    t5 = D.ctx5.time
    tf = CTX[xtf] if tpl.tag == "E" else xtf
    B = D.tf[tf]
    nym = ny_fields(B.time)[0]
    elig = [k for k in range(B.n) if w0 <= t5[B.last5[k]] <= w1 and B.atr[k] == B.atr[k]
            and (tpl.tag != "C" or 180 <= nym[k] <= 719)]
    by_year = {}
    for k in elig:
        by_year.setdefault(fmt_utc(t5[B.last5[k]])[:4], []).append(k)
    cnt = {}
    for o in traded:
        y = fmt_utc(t5[o.sig])[:4]
        cnt[y] = cnt.get(y, 0) + 1
    long_share = sum(1 for o in traded if o.dir == 1) / len(traded)
    sma = ta.sma(D.tf[CTX[xtf]].close, 50)
    Cc = D.tf[CTX[xtf]]
    res = []
    for seed in range(seeds):
        rnd = random.Random(1000 * seed + 7)
        ss = []
        for y, ks in by_year.items():
            m = min(len(ks), 3 * cnt.get(y, 0))
            for k in sorted(rnd.sample(ks, m)):
                j = B.last5[k]
                if kind == "LONG":
                    d = 1
                elif kind == "MA":
                    c = bisect.bisect_right(Cc.known_at, t5[j] + 300_000) - 1
                    if c < 50 or sma[c] != sma[c]:
                        continue
                    d = 1 if Cc.close[c] > sma[c] else -1
                else:
                    d = 1 if rnd.random() < long_share else -1
                a = B.atr[k]
                stop = D.ctx5.close[j] - d * rnd.choice(ratios) * a
                ss.append(Signal(j, d, stop, tpl.tgt_R, tpl.trail_k, tpl.trail_tf, tpl.max_bars, tpl.bars_tf, tpl.ny_exit, "bench"))
        res.append(one_slot(simulate_all(Bench.sim, ss)))
    return res


class Bench:
    sim = None
