"""Cycle 6: HTF aggregation, anti-lookahead (truncation invariance) for every family, simulator semantics."""
import pytest

from helpers import mk_bars, random_walk
from xlab.c6.bars import aggregate, last_known
from xlab.c6.data import from_bars
from xlab.c6.families import FAMILIES, RUNS
from xlab.c6.sim import Signal, Sim, one_slot, simulate_all
from xlab.engine.constants import EX_STOP, EX_TARGET, EX_TIME

T0 = 1_780_000_000_000 - (1_780_000_000_000 % 3_600_000)   # an hour boundary (2026-05)


@pytest.fixture(scope="module")
def rw():
    w = random_walk(24000, seed=5, px=2000.0, vol=1.5)
    bars = mk_bars([x[0] for x in w], t0=T0, m1={k: x[1] for k, x in enumerate(w)})
    return bars, from_bars(bars)


def test_aggregation_matches_m5(rw):
    bars, D = rw
    H = D.tf["1H"]
    for k in range(5, 40):
        a, b = H.first5[k], H.last5[k]
        assert H.high[k] == max(bars.high[a:b + 1]) and H.low[k] == min(bars.low[a:b + 1])
        assert H.open[k] == bars.open[a] and H.close[k] == bars.close[b]
        assert H.time[k] % 3_600_000 == 0 and H.known_at[k] == bars.time[H.first5[k + 1]] >= bars.time[b] + 300_000
    assert last_known(H, H.known_at[10] - 1) == 9 and last_known(H, H.known_at[10]) == 10


def test_4h_blocks_start_at_feed_day_open(rw):
    _, D = rw
    from xlab.pine.clock import ny_fields
    m = ny_fields(D.tf["4H"].time)[0]
    assert all(((x - 1020) % 240) == 0 for x in m[1:50])


@pytest.mark.parametrize("fam,xtf", RUNS)
def test_family_signals_use_no_future_bars(rw, fam, xtf):
    bars, D = rw
    full = FAMILIES[fam](D, xtf)
    assert len(full) > 3, (fam, xtf)
    cut_t = bars.time[16000]
    Dc = from_bars(bars.slice_until(cut_t))
    part = FAMILIES[fam](Dc, xtf)
    # every signal decided on data up to the cut must be identical with or without the later data
    fa = [s for s in full if s.dec5 < 16000 - 1]
    pa = [s for s in part if s.dec5 < 16000 - 1]
    assert fa == pa, (fam, xtf)


def test_sim_target_stop_and_time(rw):
    bars, D = rw
    S = Sim(D)
    j = 500
    e = bars.open[j + 1]
    o = S.run(Signal(j, 1, e - 1000.0, 0.0, 0, "", 3, "15M"))       # far stop, no target -> time exit
    assert o.code == EX_TIME and o.fill == j + 1
    o2 = S.run(Signal(j, 1, e - 5.0, 0.01))                           # tiny target -> target hit quickly
    assert o2.code in (EX_TARGET, EX_STOP) and o2.risk == pytest.approx(5.0)
    if o2.code == EX_TARGET:
        assert o2.gross == pytest.approx(0.01) or o2.gross > 0.01 - 1e-9


def test_one_slot(rw):
    bars, D = rw
    S = Sim(D)
    outs = simulate_all(S, [Signal(100 + 10 * i, 1, bars.open[101 + 10 * i] - 50.0, 0.0, 0, "", 8, "15M") for i in range(20)])
    taken = one_slot(outs)
    for a, b in zip(taken, taken[1:]):
        assert b.sig >= a.exit


@pytest.mark.parametrize("which", ["F1", "F2", "G"])
def test_round2_signals_use_no_future_bars(rw, which):
    from xlab.c6.round2 import family_F, family_G
    bars, D = rw
    gen = (lambda d: family_G(d, {"ext": 1.1, "zone": 0.25})) if which == "G" else (lambda d: family_F(d, which))
    full = gen(D)
    assert len(full) > 3
    Dc = from_bars(bars.slice_until(bars.time[16000]))
    assert [s for s in full if s.dec5 < 15999] == [s for s in gen(Dc) if s.dec5 < 15999]
