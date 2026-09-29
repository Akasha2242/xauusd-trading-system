import math

import pytest

from helpers import NA, T_BASE, fake_trace, flat, mk_ctx
from xlab.config import Costs, parse_utc
from xlab.engine.constants import EX_AMBIG, EX_ENGINE, EX_GAPSTOP, EX_STOP, EX_TARGET, EX_THESIS, EX_TIME
from xlab.ledger.ledger import run_ledgers

BAR = 300_000
WIN = (0, 2**62)


def _run(tail, signals=(20,), m1=None, t0=T_BASE, costs=Costs(), window=WIN, **kw):
    ohlc = flat(20) + [(100.0, 101.2, 99.9, 101.0)] + tail
    ctx = mk_ctx(ohlc, t0, m1)
    tr = fake_trace(ctx.n, set(signals), stop=98.0, target=106.0, rtc_close=101.0, **kw)
    return run_ledgers(ctx, {"B": tr, "T": tr, "C": tr}, window[0], window[1], costs)


def test_next_open_entry_and_target_exit():
    run = _run([(101.2, 101.5, 100.9, 101.3), (101.3, 106.5, 101.2, 106.2)])
    (r,) = run.ledgers["B0"].recs
    assert r.fillBar == 21 and r.fillPx == 101.2 and r.fillTime == T_BASE + 21 * BAR
    assert r.code == EX_TARGET and r.exitPx == 106.0
    risk = 101.2 - 98.0
    assert r.risk == pytest.approx(risk)
    assert r.gross == pytest.approx((106.0 - 101.2) / risk)
    assert r.net == pytest.approx(r.gross - 0.50 / risk)


def _amb(m1):
    return _run([(101.2, 101.5, 100.9, 101.3), (101.3, 106.5, 97.5, 100.0)], m1=m1)


def test_same_bar_stop_first_by_1m():
    run = _amb({22: [(101.5, 101.0), (101.2, 97.8), (104.0, 99.0), (106.2, 103.0), (104.0, 100.0)]})
    r = run.ledgers["B0"].recs[0]
    assert r.code == EX_STOP and r.exitPx == 98.0


def test_same_bar_target_first_by_1m():
    run = _amb({22: [(101.5, 101.0), (106.2, 101.0), (104.0, 99.0), (101.0, 97.5), (101.0, 99.0)]})
    r = run.ledgers["B0"].recs[0]
    assert r.code == EX_TARGET and r.exitPx == 106.0


def test_same_minute_is_ambiguous_scored_as_stop():
    run = _amb({22: [(106.2, 97.8), (101.0, 99.0)]})
    r = run.ledgers["B0"].recs[0]
    assert r.code == EX_AMBIG and r.exitPx == 98.0
    assert r.net == pytest.approx((98.0 - 101.2) / 3.2 - 0.5 / 3.2)


def test_no_1m_is_ambiguous():
    r = _amb(None).ledgers["B0"].recs[0]
    assert r.code == EX_AMBIG


def test_open_beyond_stop_fills_at_open():
    run = _run([(101.2, 101.5, 100.9, 101.3), (97.5, 106.5, 97.0, 100.0)])
    r = run.ledgers["B0"].recs[0]
    assert r.code == EX_STOP and r.exitPx == 97.5


def test_gap_through_stop_excluded():
    run = _run([(97.9, 101.5, 97.5, 101.3)])
    r = run.ledgers["B0"].recs[0]
    assert r.code == EX_GAPSTOP and math.isnan(r.net)


def test_thesis_exit_next_open():
    tail = [(101.2, 101.5, 100.9, 101.3), (101.3, 101.6, 101.0, 101.4), (101.4, 101.5, 100.2, 100.3), (100.1, 100.4, 99.9, 100.2)]
    run = _run(tail, inv_bar=23)
    r = run.ledgers["B0"].recs[0]
    assert r.code == EX_THESIS and r.exitBar == 24 and r.exitPx == 100.1
    # two non-limit fills: slippage charged twice
    run2 = _run(tail, inv_bar=23, costs=Costs(0.5, 0.1))
    r2 = run2.ledgers["B0"].recs[0]
    assert r2.net == pytest.approx(r2.gross - (0.5 + 0.2) / r2.risk)


def test_engine_end_exit_next_open():
    tail = [(101.2, 101.5, 100.9, 101.3), (101.3, 101.6, 101.0, 101.4), (101.4, 101.5, 101.2, 101.3), (101.3, 101.4, 101.1, 101.2)]
    run = _run(tail, active_until=23)
    r = run.ledgers["B0"].recs[0]
    assert r.code == EX_ENGINE and r.exitBar == 24


def test_one_trade_slot_busy_skip():
    tail = [(101.2, 101.5, 100.9, 101.3), (101.3, 101.6, 101.0, 101.4), (101.4, 101.6, 101.0, 101.4)]
    run = _run(tail, signals=(20, 22))
    L = run.ledgers["B0"]
    assert L.skipBusy == 1 and len(L.recs) == 0 and run.open_at_end["B0"]


def test_window_gates_signals_only():
    t_sig = T_BASE + 20 * BAR
    run = _run([(101.2, 101.5, 100.9, 101.3)], window=(t_sig + 1, 2**62))
    assert run.ledgers["B0"].signals == 0 and not run.open_at_end["B0"]
    run2 = _run([(101.2, 101.5, 100.9, 101.3)], window=(t_sig, t_sig))
    assert run2.open_at_end["B0"]


def test_rollover_filter_t3():
    # signal bar opens 20:30 UTC = 16:30 New York (EDT) -> T3 skips it, B0 takes it
    t0 = parse_utc("2026-09-01T20:30:00Z") - 20 * BAR
    run = _run([(101.2, 101.5, 100.9, 101.3), (101.3, 106.5, 101.2, 106.2)], t0=t0)
    assert len(run.ledgers["B0"].recs) == 1
    assert len(run.ledgers["T3"].recs) == 0 and run.ledgers["T3"].skipRoll == 1
    assert run.ledgers["B0"].recs[0].sess == 0


def test_time_stop_t4():
    # entry bar e = 21; bars e..e+5 never reach +0.5R (1.6); exit at open of e+6 = 27 with code TIME
    tail = [(101.2, 101.5, 100.9, 101.3)] + [(101.3, 101.8, 101.0, 101.3)] * 5 + [(101.25, 101.4, 101.0, 101.2)] * 2
    run = _run(tail)
    t4 = run.ledgers["T4"].recs
    assert len(t4) == 1 and t4[0].code == EX_TIME and t4[0].exitBar == 27 and t4[0].exitPx == 101.25
    assert run.open_at_end["B0"] and len(run.ledgers["B0"].recs) == 0
    # enough MFE -> no time exit
    tail2 = [(101.2, 101.5, 100.9, 101.3), (101.3, 103.0, 101.0, 101.3)] + [(101.3, 101.8, 101.0, 101.3)] * 6
    assert len(_run(tail2).ledgers["T4"].recs) == 0


def test_t2_continuation_taken_and_failed():
    ok = _run([(101.0, 101.5, 100.9, 101.4), (101.5, 106.5, 101.3, 106.2)])
    rec = ok.ledgers["T2"].recs[0]
    assert rec.fillBar == 22 and rec.fillPx == 101.5 and rec.key == 20 * 2 + 1 and rec.code == EX_TARGET
    bad = _run([(101.0, 101.5, 100.5, 100.9), (101.5, 106.5, 101.3, 106.2)])
    assert bad.ledgers["T2"].contFail == 1 and len(bad.ledgers["T2"].recs) == 0
    # TP1 touched on t+1 -> no continuation entry
    tp = _run([(101.0, 106.1, 100.9, 101.4)])
    assert tp.ledgers["T2"].contFail == 1
