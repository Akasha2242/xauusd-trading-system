"""Cycle 5 (research/56): exit-model simulator, greedy one-slot ledger, management semantics, causality."""
import math

import pytest

from helpers import NA, fake_trace, flat, mk_bars, mk_ctx, random_walk
from xlab.config import Costs, EngineParams, LabConst, PineSemantics
from xlab.engine.constants import EX_STOP, EX_TARGET, EX_TIME
from xlab.engine.context import build_context
from xlab.engine.run import run_engines
from xlab.ledger.ledger import run_ledgers
from xlab.v4.features import signal_bars
from xlab.wf.core import day_trend, metrics
from xlab.wf.sim import ExitModel as X, greedy, outcomes, simulate

WIN = (0, 2**62)


@pytest.fixture(scope="module")
def rw():
    w = random_walk(6000, seed=33)
    bars = mk_bars([x[0] for x in w], m1={k: x[1] for k, x in enumerate(w)})
    ctx = build_context(bars, EngineParams(), LabConst(), PineSemantics(), with_htf=True)
    tr = run_engines(ctx, names=("B",))
    return bars, ctx, tr


def test_default_exit_model_reproduces_b0_ledger_exactly(rw):
    _, ctx, tr = rw
    L = run_ledgers(ctx, tr, *WIN, Costs(), variants=("B0",)).ledgers["B0"].recs
    G = greedy(outcomes(ctx, tr["B"], signal_bars(tr["B"]), X()), lambda i: True)
    assert len(L) > 10
    assert [(r.sigBar, r.fillBar, r.exitBar, r.code) for r in L] == [(o.sig, o.fill, o.exit, o.code) for o in G]
    for r, o in zip(L, G):
        assert (r.net != r.net and o.gross != o.gross) or o.net() == pytest.approx(r.net, abs=1e-12)


def test_greedy_filter_equals_ledger_sig_filter(rw):
    _, ctx, tr = rw
    f = lambda i: i % 3 != 0
    L = run_ledgers(ctx, tr, *WIN, Costs(), variants=("B0",), sig_filter=lambda i, d: f(i)).ledgers["B0"].recs
    G = greedy(outcomes(ctx, tr["B"], signal_bars(tr["B"]), X()), f)
    assert [(r.sigBar, r.exitBar) for r in L] == [(o.sig, o.exit) for o in G]


def _ctx_tr(tail, **kw):
    ctx = mk_ctx(flat(20) + [(100.0, 101.2, 99.9, 101.0)] + tail)
    tr = fake_trace(ctx.n, {20}, stop=98.0, target=106.0, rtc_close=101.0, **kw)
    return ctx, tr["B"] if isinstance(tr, dict) else tr


def test_r_multiple_target_set_at_fill():
    ctx, tr = _ctx_tr([(101.0, 101.5, 100.8, 101.3), (101.3, 104.2, 101.2, 104.0)])
    o = simulate(ctx, tr, 20, X(target="R", k=1.0))       # fill 101.0, risk 3.0 -> target 104.0
    assert o.code == EX_TARGET and o.gross == pytest.approx(1.0) and o.nl == 1.0


def test_break_even_takes_effect_next_bar_and_never_loosens():
    # bar 21 fill 101, MFE reaches +1R (104) at bar 22 close; bar 23 trades back to 100.5 -> exit at entry (BE)
    ctx, tr = _ctx_tr([(101.0, 101.5, 100.8, 101.3), (101.3, 104.1, 101.2, 103.5), (103.5, 103.6, 100.5, 100.7)])
    o = simulate(ctx, tr, 20, X(target="none", thesis=False, be_at=1.0))
    assert o.code == EX_STOP and o.gross == pytest.approx(0.0) and o.exit == 23
    # same bar that sets the MFE cannot use the new stop: a dip below entry on bar 22 itself is not a BE exit
    ctx2, tr2 = _ctx_tr([(101.0, 101.5, 100.8, 101.3), (101.3, 104.1, 100.9, 103.5), (103.5, 103.6, 103.0, 103.2), (103.2, 103.4, 103.0, 103.1)])
    o2 = simulate(ctx2, tr2, 20, X(target="none", thesis=False, be_at=1.0, max_bars=3))
    assert o2.code == EX_TIME


def test_trailing_stop_uses_closes_and_only_tightens():
    tail = [(101.0, 101.5, 100.8, 101.3), (101.3, 105.0, 101.2, 104.8), (104.8, 105.5, 104.5, 105.2),
            (105.2, 105.3, 103.0, 103.5), (103.5, 103.6, 90.0, 91.0)]
    ctx, tr = _ctx_tr(tail)
    o = simulate(ctx, tr, 20, X(target="none", thesis=False, trail_at=1.0, trail_k=1.0))
    a = ctx.atr
    ts = max(104.8 - a[22], 105.2 - a[23])     # trail from the best close, never loosened by bar 24's lower close
    assert o.code == EX_STOP and o.exit >= 24
    px = 101.0 + o.gross * o.risk
    assert px == pytest.approx(ts) or px == pytest.approx(ctx.open[o.exit])


def test_partial_cost_counts_spread_once():
    ctx, tr = _ctx_tr([(101.0, 101.5, 100.8, 101.3), (101.3, 106.5, 101.2, 106.2)])
    o = simulate(ctx, tr, 20, X(partial_R=1.0))
    full = simulate(ctx, tr, 20, X())
    one = simulate(ctx, tr, 20, X(target="R", k=1.0))
    assert o.gross == pytest.approx(0.5 * full.gross + 0.5 * one.gross)
    assert o.net(0.5, 0) == pytest.approx(o.gross - 0.5 / o.risk)


def test_entry_delay_fills_one_bar_later():
    ctx, tr = _ctx_tr([(101.0, 101.5, 100.8, 101.3), (101.3, 101.6, 101.1, 101.4), (101.4, 106.5, 101.2, 106.2)])
    assert simulate(ctx, tr, 20, X(), delay=1).fill == simulate(ctx, tr, 20, X()).fill + 1


def test_day_trend_uses_completed_days_only(rw):
    bars, ctx, _ = rw
    full = day_trend(ctx)
    k = 4500
    c2 = build_context(bars.slice_until(bars.time[k] + 300_000), EngineParams(), LabConst(), PineSemantics(), with_htf=False)
    assert day_trend(c2) == full[:k + 1]


def test_metrics_costs():
    ctx, tr = _ctx_tr([(101.0, 101.5, 100.8, 101.3), (101.3, 106.5, 101.2, 106.2)])
    o = simulate(ctx, tr, 20, X())
    m = metrics([o], "HIGH")
    assert m["net_exp"] == pytest.approx(o.gross - (1.0 + 0.10 * 1) / o.risk)
