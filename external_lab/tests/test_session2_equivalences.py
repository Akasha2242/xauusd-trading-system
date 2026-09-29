"""Session 2: the speed-ups used by the parity sweep and the research runs are EXACT equivalences."""
from helpers import BAR, T_BASE, mk_bars, random_walk

from xlab import pipeline
from xlab.config import Costs, EngineParams, LabConst, PineSemantics
from xlab.engine.context import build_context
from xlab.engine.run import run_engines
from xlab.ledger.ledger import run_ledgers
from xlab.parity import fingerprint


def _bars(n=6000, seed=5):
    rw = random_walk(n, seed=seed)
    return mk_bars([x[0] for x in rw], m1={k: x[1] for k, x in enumerate(rw)})


def _fp(run):
    return {v: fingerprint(run.ledgers[v].recs) for v in run.ledgers}


def test_data_end_equals_truncated_dataset():
    bars = _bars()
    ctx = build_context(bars, EngineParams(), LabConst(), PineSemantics(), with_htf=False)
    tr = run_engines(ctx)
    end = T_BASE + 4500 * BAR + 2 * 60_000          # mid-bar data end: bar 4499 is the last confirmed bar
    a = run_ledgers(ctx, tr, T_BASE + 1000 * BAR, T_BASE + 5000 * BAR, Costs(), data_end_ms=end)
    sub = bars.slice_until(end)
    assert len(sub) == 4500
    ctx2 = build_context(sub, EngineParams(), LabConst(), PineSemantics(), with_htf=False)
    tr2 = run_engines(ctx2)
    b = run_ledgers(ctx2, tr2, T_BASE + 1000 * BAR, T_BASE + 5000 * BAR, Costs())
    assert _fp(a) == _fp(b)
    assert a.open_at_end == b.open_at_end
    assert sum(len(v) for v in _fp(a).values()) > 10


def test_ledger_window_start_skip_is_exact():
    """Ledgers are flat before the first in-window signal: starting the loop at the window is exact.
    Compared against a replay that starts at bar 0 (window gating only)."""
    bars = _bars(seed=9)
    ctx = build_context(bars, EngineParams(), LabConst(), PineSemantics(), with_htf=False)
    tr = run_engines(ctx)
    w0, w1 = T_BASE + 2000 * BAR, T_BASE + 5000 * BAR
    fast = run_ledgers(ctx, tr, w0, w1, Costs())
    # reference: shift the window start by one bar earlier than any bar in the loop would make no
    # difference; emulate the old full loop by calling f_led manually from bar 0
    from xlab.config import LedgerOpts
    from xlab.engine.constants import K_ROLL, VARIANT_ENGINE, VARIANT_KIND
    from xlab.ledger.ledger import Led, f_led, f_wa_all
    leds = {v: Led(v, VARIANT_KIND[v]) for v in fast.ledgers}
    for i in range(ctx.n):
        inWin = w0 <= ctx.time[i] <= w1
        for v, l in leds.items():
            t = tr[VARIANT_ENGINE[v]]
            sL, sS = t.buyPlan[i] and inWin, t.sellPlan[i] and inWin
            if l.kind == K_ROLL:
                if (sL or sS) and ctx.isRoll[i]:
                    l.skipRoll += 1
                sL, sS = sL and not ctx.isRoll[i], sS and not ctx.isRoll[i]
            f_led(l, ctx, t, i, sL, sS, Costs(), LedgerOpts(), ctx.lab)
    for v in leds:
        f_wa_all(leds[v].recs, ctx)
    assert {v: fingerprint(leds[v].recs) for v in leds} == _fp(fast)
    for v in leds:
        assert [(r.wa12, r.tgtAfter, r.stopAfter) for r in leds[v].recs] == \
               [(r.wa12, r.tgtAfter, r.stopAfter) for r in fast.ledgers[v].recs]


def test_single_engine_run_equals_three_engine_run():
    """Engines only read the shared pivot store: eB alone gives the same trace as eB beside eT and eC."""
    bars = _bars(seed=13)
    ctx = build_context(bars, EngineParams(), LabConst(), PineSemantics(), with_htf=False)
    full = run_engines(ctx)
    only = run_engines(ctx, names=("B",))
    for f in ("buyPlan", "sellPlan", "buyInv", "sellInv", "setDir", "setRtcBar"):
        assert getattr(full["B"], f) == getattr(only["B"], f)
    a = pipeline.window_run(ctx, full, 0, 2**62, Costs(), variants=("B0",))
    b = pipeline.window_run(ctx, only, 0, 2**62, Costs(), variants=("B0",))
    assert _fp(a) == _fp(b)
