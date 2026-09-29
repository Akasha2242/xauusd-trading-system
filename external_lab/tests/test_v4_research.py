"""research/50 (v4 cycle): signal filters on the unchanged B0 engine, signal-time features, channel port,
independent outcomes, Family E model, cost model, stage gating."""
import math

import pytest

from helpers import NA, T_BASE, fake_trace, flat, mk_bars, mk_ctx, random_walk
from xlab.config import Costs, EngineParams, LabConst, PineSemantics
from xlab.engine.context import build_context
from xlab.engine.run import run_engines
from xlab.ledger.ledger import run_ledgers
from xlab.v4 import model as emodel
from xlab.v4.channel import ChannelState, channel_series
from xlab.v4.features import SINGLES, features, signal_bars
from xlab.v4.stages import independent, need, real_net, row

WIN = (0, 2**62)


@pytest.fixture(scope="module")
def rw_run():
    rw = random_walk(6000, seed=21)
    bars = mk_bars([x[0] for x in rw], m1={k: x[1] for k, x in enumerate(rw)})
    ctx = build_context(bars, EngineParams(), LabConst(), PineSemantics(), with_htf=True)
    tr = run_engines(ctx, names=("B",))
    return rw, bars, ctx, tr


def _key(recs):
    return [(r.key, r.code, r.fillBar, r.exitBar, None if r.net != r.net else round(r.net, 12)) for r in recs]


def test_filter_none_and_always_true_equal_b0(rw_run):
    _, _, ctx, tr = rw_run
    a = run_ledgers(ctx, tr, *WIN, Costs(), variants=("B0",)).ledgers["B0"]
    b = run_ledgers(ctx, tr, *WIN, Costs(), variants=("B0",), sig_filter=lambda i, d: True).ledgers["B0"]
    assert len(a.recs) > 10 and _key(a.recs) == _key(b.recs) and b.filtered == 0


def test_filter_all_false_takes_nothing(rw_run):
    _, _, ctx, tr = rw_run
    L = run_ledgers(ctx, tr, *WIN, Costs(), variants=("B0",), sig_filter=lambda i, d: False).ledgers["B0"]
    assert L.recs == [] and L.filtered == L.signals > 0 and L.skipBusy == 0


def test_rejected_signal_frees_the_slot():
    # signal 20 opens a trade that is still open at signal 22 (busy skip in B0); rejecting 20 lets 22 be taken
    tail = [(101.2, 101.5, 100.9, 101.3), (101.3, 101.6, 101.0, 101.2), (101.2, 101.4, 101.0, 101.1),
            (101.1, 106.5, 101.0, 106.2)]
    ctx = mk_ctx(flat(20) + [(100.0, 101.2, 99.9, 101.0)] + tail)
    tr = fake_trace(ctx.n, {20, 22}, stop=98.0, target=106.0, rtc_close=101.0)
    b0 = run_ledgers(ctx, {"B": tr}, *WIN, Costs(), variants=("B0",)).ledgers["B0"]
    assert [r.sigBar for r in b0.recs] == [20] and b0.skipBusy == 1
    f = run_ledgers(ctx, {"B": tr}, *WIN, Costs(), variants=("B0",), sig_filter=lambda i, d: i != 20).ledgers["B0"]
    assert [r.sigBar for r in f.recs] == [22] and f.filtered == 1 and f.skipBusy == 0
    assert f.recs[0].fillBar == 23


def test_independent_outcome_equals_ledger_for_taken_trades(rw_run):
    _, _, ctx, tr = rw_run
    L = run_ledgers(ctx, tr, *WIN, Costs(), variants=("B0",)).ledgers["B0"]
    ind = independent(ctx, tr["B"], signal_bars(tr["B"]))
    assert len(ind) >= len(L.recs)
    for r in L.recs:
        o = ind[r.sigBar]
        assert o.code == r.code and o.exitBar == r.exitBar
        assert (r.net != r.net and o.net != o.net) or o.net == pytest.approx(r.net, abs=1e-12)


def _eq(a, b):
    return all((x == y) or (isinstance(x, float) and math.isnan(x) and math.isnan(y)) for x, y in zip(a.values(), b.values()))


def test_features_use_no_future_bars(rw_run):
    rw, bars, ctx, tr = rw_run
    F = features(ctx, tr["B"])
    sigs = sorted(F)
    assert len(sigs) > 10
    for i in sigs[2::max(1, len(sigs) // 6)][:6]:
        cut = bars.slice_until(bars.time[i] + 300_000)          # data ends right after signal bar i closes
        c2 = build_context(cut, EngineParams(), LabConst(), PineSemantics(), with_htf=True)
        t2 = run_engines(c2, names=("B",))
        f2 = features(c2, t2["B"], bars=[i])
        assert c2.n == i + 1 and _eq(F[i], f2[i]), i


def test_feature_definitions_on_a_known_setup(rw_run):
    _, _, ctx, tr = rw_run
    t = tr["B"]
    F = features(ctx, t)
    for i, f in list(F.items())[:25]:
        s = t.snaps[i]
        d = f["dir"]
        T = s.tp1 if math.isnan(s.tp2) else s.tp2
        assert f["risk_usd"] == pytest.approx(d * (ctx.close[i] - s.stop)) and f["risk_usd"] > 0
        assert f["rr"] == pytest.approx(d * (T - ctx.close[i]) / f["risk_usd"])
        assert f["bo_to_rtc"] == i - s.confBar >= 1
        assert f["tests"] == s.tests and f["lvl_age"] == s.setAge and f["members"] == s.members
        assert 0.0 <= f["rtc_loc"] <= 1.0
        zNear = s.zTop if d == 1 else s.zBot
        fav = max(ctx.high[s.confBar:i + 1]) if d == 1 else min(ctx.low[s.confBar:i + 1])
        assert f["prog"] == pytest.approx(d * (fav - zNear) / (d * (s.tp1 - zNear)))
        assert f["prog"] < 1.0      # the engine resets when TP1 is touched before the retest


def test_single_thresholds_and_asymmetry():
    base = {"rr": 1.0, "risk_usd": 5.0, "tests": 0, "lvl_age": 72, "members": 2, "bo_to_rtc": 12, "prog": 0.5,
            "rtc_loc": 0.6, "depth": 0.25, "vol": 1.0, "ch_dir": 0, "ch_pos": 0.75, "dir": 1, "h1": 0}
    for k in ("A1", "A3", "B1", "B3", "B4", "C1", "C2", "C3", "C4", "D1", "D2", "D3", "D4"):
        assert SINGLES[k](base), k
    assert not SINGLES["A2"](base) and SINGLES["A2"]({**base, "rr": 1.5})
    assert not SINGLES["B2"](base) and SINGLES["B2"]({**base, "tests": 1})
    assert not SINGLES["A1"]({**base, "rr": NA})               # NA never passes a threshold
    assert SINGLES["D3"]({**base, "ch_pos": NA}) and not SINGLES["D3"]({**base, "ch_pos": 0.76})
    assert not SINGLES["D2"]({**base, "ch_dir": -1})
    # D4 asymmetric: BUY allowed unless the 1H is against; SELL only when the 1H is aligned
    assert SINGLES["D4"]({**base, "dir": 1, "h1": 0}) and not SINGLES["D4"]({**base, "dir": 1, "h1": -1})
    assert not SINGLES["D4"]({**base, "dir": -1, "h1": 0}) and SINGLES["D4"]({**base, "dir": -1, "h1": 1})


def test_channel_port_up_channel_and_break():
    st = ChannelState()
    nan = float("nan")
    # pivots (anchor = i - 3): L 100 @7, H 110 @12, L 102 @17, H 113 @22
    seq = {10: (nan, 100.0), 15: (110.0, nan), 20: (nan, 102.0), 25: (113.0, nan)}
    for i in range(0, 26):
        ph, pl = seq.get(i, (nan, nan))
        st.step(i, ph, pl, 105.0, 3)
    assert st.dir == 1 and st.x0 == 7
    m = (102.0 - 100.0) / (17 - 7)
    assert st.M == pytest.approx(m)
    w = max(110.0 - (100.0 + m * (12 - 7)), 113.0 - (100.0 + m * (22 - 7)))
    assert st.W == pytest.approx(w) and st.B == pytest.approx(100.0)
    lo = st.lo(26)
    st.step(26, nan, nan, lo + 1.25 * w + 0.01, 3)            # a close > 25 % of the width above -> replaced
    assert st.dir == 0


def test_channel_series_is_causal(rw_run):
    rw, bars, ctx, _ = rw_run
    full = channel_series(ctx)
    k = 3000
    c2 = build_context(bars.slice_until(bars.time[k] + 300_000), EngineParams(), LabConst(), PineSemantics(), with_htf=False)
    part = channel_series(c2)
    for a, b in zip(full, part):
        assert all((x == y) or (isinstance(x, float) and math.isnan(x) and math.isnan(y)) for x, y in zip(a[:k + 1], b))


def test_e_model_fit_frozen_and_tiers():
    import random
    rnd = random.Random(5)
    rows, ys = [], []
    for k in range(600):
        f = {"rr": math.exp(rnd.uniform(-1, 1.5)), "cost_share": rnd.uniform(0.02, 0.3), "tests": rnd.randint(0, 4),
             "lvl_age": rnd.randint(0, 300), "members": rnd.randint(1, 5), "mem": rnd.randint(0, 1),
             "bo_rng": rnd.uniform(0.3, 3), "bo_body": rnd.random(), "bo_loc": rnd.random(), "bo_beyond": rnd.uniform(0, 1),
             "bo_to_rtc": rnd.randint(1, 36), "prog": rnd.random(), "rtc_loc": rnd.random(), "depth": rnd.uniform(-1, 1),
             "vol": rnd.uniform(0.5, 2), "sess_active": rnd.randint(0, 1), "h1": rnd.choice((-1, 0, 1)),
             "m15": rnd.choice((-1, 0, 1)), "s5": rnd.choice((-1, 0, 1)), "ch_dir": rnd.choice((-1, 0, 1)),
             "ch_pos": NA if rnd.random() < 0.3 else rnd.random(), "dir": rnd.choice((1, -1))}
        rows.append(f)
        ys.append(0.6 * f["rtc_loc"] - 0.3 + rnd.gauss(0, 0.3))
    m = emodel.fit([emodel.raw_vector(f) for f in rows], ys)
    m2 = emodel.fit([emodel.raw_vector(f) for f in rows], ys)
    assert m == m2                                          # deterministic
    j = emodel.FEATURES.index("rtc_loc")
    assert m["beta"][j] == max(m["beta"]) > 0 and m["unit_weights"][j] == 1.0
    assert m["lambda"] in emodel.LAMBDAS and m["e1_cut_A"] > m["e1_cut_B"]
    P = emodel.predicates(m)
    a = sum(P["E1"](f) for f in rows)
    b = sum(P["E2"](f) for f in rows)
    assert all(P["E2"](f) for f in rows if P["E1"](f))        # tier A is a subset of A + B
    assert abs(a / 600 - 0.33) < 0.02 and abs(b / 600 - 0.67) < 0.02
    assert {emodel.tier(m, emodel.score(m, emodel.raw_vector(f))[0]) for f in rows} == {"A", "B", "C"}


def test_real_cost_and_row():
    ctx = mk_ctx(flat(20) + [(100.0, 101.2, 99.9, 101.0), (101.2, 101.5, 100.9, 101.3), (101.3, 106.5, 101.2, 106.2)])
    tr = fake_trace(ctx.n, {20}, stop=98.0, target=106.0, rtc_close=101.0)
    (r,) = run_ledgers(ctx, {"B": tr}, *WIN, Costs(), variants=("B0",)).ledgers["B0"].recs
    spr = [0.4] * ctx.n
    spr[22] = 0.8
    assert real_net(r, spr) == pytest.approx(r.gross - 0.6 / r.risk)
    d = row([r], spr, [r])
    assert d["n"] == 1 and d["dR"] == 0 and d["net_real"] == pytest.approx(real_net(r, spr))


def test_stage_gating_refuses_uncommitted(tmp_path, monkeypatch):
    import xlab.v4.stages as st
    monkeypatch.setattr(st, "OUT", tmp_path)
    with pytest.raises(SystemExit):
        need(["DEV.json"])
    (tmp_path / "DEV.json").write_text("{}")
    with pytest.raises(SystemExit):                          # exists but not committed
        need(["DEV.json"])
