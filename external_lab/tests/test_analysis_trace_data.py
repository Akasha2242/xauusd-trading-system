import json
import math

import pytest

from helpers import T_BASE, mk_ctx, random_walk
from xlab.analysis import rules, stats
from xlab.config import Costs
from xlab.data import oanda
from xlab.engine.constants import EX_AMBIG, EX_STOP, EX_TARGET
from xlab.ledger.ledger import TRec
from xlab.trace import trace

NA = float("nan")


def rec(key, net, gross=None, code=EX_STOP, d=1, risk=4.0, sess=3, sig=None):
    r = TRec(key=key, sigBar=key // 2 if sig is None else sig, sigTime=T_BASE + key * 150_000, dir=d, src=0, sess=sess,
             rng=NA, body=NA, loc=NA, beyond=NA, gap=False, cr=NA, vrB=NA, vrS=NA, h1=0, m15=0, s5=0,
             stop=96.0, target=110.0, tp1=110.0, tp2=NA, level=100.0, trig=100.5, zTop=101.5, zBot=99.0)
    r.net = net
    r.gross = net + 0.5 / risk if gross is None else gross
    r.risk = risk
    r.code = code
    r.fillPx = 100.0
    return r


def test_metrics_match_deeplab_definitions():
    rs = [rec(2, 1.0, code=EX_TARGET), rec(4, -0.5), rec(6, -0.25), rec(8, 2.0, code=EX_TARGET), rec(10, -1.0, d=-1)]
    m = stats.metrics(rs, Costs())
    assert m.n == 5 and m.total_net == pytest.approx(1.25)
    assert m.net_pf == pytest.approx(3.0 / 1.75)
    assert m.max_dd == pytest.approx(1.0)      # peak 2.25 -> 1.25
    assert m.half1_exp == pytest.approx(0.25) and m.half2_exp == pytest.approx(0.25)
    assert m.buy_n == 4 and m.sell_n == 1
    # cost stress recomputed per trade from its own 1R
    assert m.net_075 == pytest.approx(sum(r.gross - (0.75 + 0.0 * (1 if r.code == EX_TARGET else 2)) / r.risk for r in rs) / 5)
    assert m.net_100_010 == pytest.approx(sum(r.gross - (1.0 + 0.1 * (1 if r.code == EX_TARGET else 2)) / r.risk for r in rs) / 5)
    # breakeven spread sets mean net to zero
    be = m.breakeven_spread
    assert sum(r.gross - be / r.risk for r in rs) == pytest.approx(0.0, abs=1e-9)


def test_paired_decomposition_identity():
    b = [rec(2, 1.0), rec(4, -0.5), rec(6, -1.0), rec(8, 0.3)]
    v = [rec(2, 1.0), rec(4, -0.2), rec(8, 0.3), rec(12, 0.7)]
    p = stats.paired(v, b)
    assert (p.nI, p.nR, p.nC) == (1, 1, 1)
    # ΣR(exp) − ΣR(ctl) = introduced − removed + Δcommon
    assert p.dR == pytest.approx(p.sI - p.sR + p.sC)
    sd = stats._sd([r.net for r in b])
    assert p.z == pytest.approx(p.dR / (sd * math.sqrt(3)))
    assert stats.dr_without_best5(p) == pytest.approx(p.dR - 0.7 - 0.3)


def test_ambiguous_upper_bound():
    r = rec(2, -1.125, gross=-1.0, code=EX_AMBIG)
    m = stats.metrics([r], Costs())
    assert m.ambiguous == 1 and m.ambig_upper_exp == pytest.approx((110.0 - 100.0) / 4.0 - 0.5 / 4.0)


def test_rules_reject_negative_delta_and_no_gross_edge():
    b = [rec(2 * k, -0.1, gross=-0.05, sig=k) for k in range(1, 400)]
    v = [rec(2 * k, -0.2, gross=-0.1, sig=k) for k in range(1, 400)]
    mb = stats.metrics(b, Costs())
    mv = stats.metrics(v, Costs())
    p = stats.paired(v, b)
    d = rules.evaluate_candidate("T4", mv, mv, mv, mb, mb, mb, p, p, p, v, b)
    assert d.stage == "REJECT" and any("dR" in x for x in d.reject_reasons)
    d0 = rules.evaluate_b0(mb, mb, mb, b)
    assert d0.stage == "REJECT"


def test_rules_t1_live_default_clause():
    b = [rec(2 * k, 0.1, gross=0.2, sig=k) for k in range(1, 400)]
    v = [rec(2 * k, 0.1, gross=0.2, sig=k) for k in range(1, 400)]
    mb = stats.metrics(b, Costs())
    p = stats.paired(v, b)
    d = rules.evaluate_candidate("T1", mb, mb, mb, mb, mb, mb, p, p, p, v, b)
    assert d.t1_live_touch_allowed is True     # identical to B0: dR = 0, z = 0
    v2 = [rec(2 * k, 0.05, gross=0.15, sig=k) for k in range(1, 400)]
    p2 = stats.paired(v2, b)
    d2 = rules.evaluate_candidate("T1", stats.metrics(v2, Costs()), stats.metrics(v2, Costs()), stats.metrics(v2, Costs()),
                                  mb, mb, mb, p2, p2, p2, v2, b)
    assert d2.t1_live_touch_allowed is False and d2.stage == "REJECT"


def test_oos_confirmation():
    d = rules.Decision(variant="T3", stage="PROGRESS")
    m = stats.metrics([rec(2 * k, 0.2, gross=0.3, sig=k, d=1 if k % 2 else -1) for k in range(1, 150)], Costs())
    rules.confirm_oos(d, m, None)
    assert d.final == "PASS"
    d2 = rules.Decision(variant="T3", stage="HOLD")
    rules.confirm_oos(d2, m, None)
    assert d2.final == "HOLD"


def test_trace_diff_first_difference():
    a = [rec(2, 1.0, code=EX_TARGET), rec(4, -0.5), rec(6, -1.0)]
    for i, r in enumerate(a):
        r.fillTime = T_BASE + (i + 1) * 300_000
    b = [rec(2, 1.0, code=EX_TARGET), rec(4, -0.5), rec(8, 0.2)]
    for i, r in enumerate(b):
        r.fillTime = T_BASE + (i + 1) * 300_000
    b[1].stop = 95.0
    rep = trace.diff(trace.rows(a), trace.rows(b))
    assert not rep["identical"]
    assert rep["first_difference"]["categories"][0] == "plan"
    assert len(rep["missing_in_B"]) == 1 and len(rep["extra_in_B"]) == 1
    assert trace.diff(trace.rows(a), trace.rows(a))["identical"]


def test_oanda_parse_and_pagination(monkeypatch):
    monkeypatch.setenv("OANDA_API_TOKEN", "test-token-123")

    def cndl(t, complete=True):
        q = {"o": "2000.100", "h": "2001.000", "l": "1999.500", "c": "2000.500"}
        return {"time": t, "complete": complete, "volume": 10, "bid": q, "mid": q, "ask": q}

    pages = [
        {"candles": [cndl("2026-09-01T00:00:00.000000000Z"), cndl("2026-09-01T00:05:00.000000000Z")]},
        {"candles": [cndl("2026-09-01T00:10:00.000000000Z"), cndl("2026-09-01T00:15:00.000000000Z", complete=False)]},
    ]
    calls = []

    class Resp:
        def __init__(self, d):
            self.status_code, self._d, self.text = 200, d, ""

        def json(self):
            return self._d

    class Sess:
        def get(self, url, params, headers, timeout):
            calls.append(params)
            assert headers["Authorization"] == "Bearer test-token-123"
            return Resp(pages[len(calls) - 1] if len(calls) <= len(pages) else {"candles": []})

    cli = oanda.OandaClient("https://example.invalid", session=Sess(), pause=0)
    start = oanda.parse_time("2026-09-01T00:00:00Z")
    rows = cli.candles("XAU_USD", "M5", start, start + 3_600_000, page=2)
    assert [r["time"] - start for r in rows] == [0, 300_000, 600_000]      # incomplete candle dropped
    assert calls[0]["includeFirst"] == "true" and calls[1]["includeFirst"] == "false"
    assert rows[0]["bid_h"] == 2001.0


def test_oanda_pagination_short_pages_continue(monkeypatch):
    """Regression (real OANDA behaviour, session 2): with includeFirst=false OANDA returns count-1
    candles. A short page must NOT end the download; only the requested end or the live candle does."""
    monkeypatch.setenv("OANDA_API_TOKEN", "test-token-123")
    step = 60_000
    start = oanda.parse_time("2026-09-01T00:00:00Z")

    def cndl(ms, complete=True):
        q = {"o": "1", "h": "1", "l": "1", "c": "1"}
        return {"time": oanda.iso(ms), "complete": complete, "volume": 1, "bid": q, "mid": q, "ask": q}

    class Resp:
        def __init__(self, d):
            self.status_code, self._d, self.text = 200, d, ""

        def json(self):
            return self._d

    class Sess:
        def get(self, url, params, headers, timeout):
            t0 = oanda.parse_time(params["from"])
            k0 = 0 if params["includeFirst"] == "true" else 1
            n = params["count"] - k0            # OANDA: count-1 candles when includeFirst=false
            return Resp({"candles": [cndl(t0 + (k0 + k) * step) for k in range(n)]})

    cli = oanda.OandaClient("https://example.invalid", session=Sess(), pause=0)
    rows = cli.candles("XAU_USD", "M1", start, start + 30 * step, page=5)
    assert [(r["time"] - start) // step for r in rows] == list(range(30))


def test_token_masked_in_errors(monkeypatch):
    monkeypatch.setenv("OANDA_API_TOKEN", "secret-abc")
    assert "secret-abc" not in oanda._mask("bad secret-abc here")


def test_full_pipeline_smoke_and_determinism():
    from xlab.config import EngineParams, LabConst, PineSemantics
    from xlab.engine.context import build_context
    from xlab.engine.run import run_engines
    from xlab.ledger.ledger import run_ledgers
    from helpers import mk_bars
    rw = random_walk(4000, seed=11)
    m1 = {k: x[1] for k, x in enumerate(rw)}
    bars = mk_bars([x[0] for x in rw], m1=m1)
    outs = []
    for _ in range(2):
        ctx = build_context(bars, EngineParams(), LabConst(), PineSemantics(), with_htf=True)
        tr = run_engines(ctx)
        run = run_ledgers(ctx, tr, 0, 2**62, Costs())
        outs.append({v: [(r.key, r.code, round(r.net, 9) if r.net == r.net else None) for r in run.ledgers[v].recs] for v in run.ledgers})
    assert outs[0] == outs[1]
    b0 = run.ledgers["B0"].recs
    assert len(b0) > 5
    # invariants: chronological keys, one trade at a time, net <= gross, stop on the correct side
    keys = [r.key for r in b0]
    assert keys == sorted(keys)
    for a, b in zip(b0, b0[1:]):
        assert b.fillBar >= a.exitBar + 1      # next trade fills only after the previous one was booked
    for r in b0:
        if r.net == r.net:
            assert r.net < r.gross and r.dir * (r.fillPx - r.stop) > 0
