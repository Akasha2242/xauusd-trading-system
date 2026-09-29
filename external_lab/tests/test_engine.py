import math

from helpers import NA, Harness, flat, inject_buy_setup, mk_ctx
from xlab.engine.constants import SRC_MEM, SRC_PDH, SRC_PIV, ST_BUY_ARMED, ST_BUY_INV, ST_BUY_RTC
from xlab.engine.core import Pivot, f_cluster, f_invFresh, f_target


def _ctx_with(tail, n_flat=25):
    return mk_ctx(flat(n_flat) + tail)


def _lock_res(e, level=101.0, lock_bar=20):
    e.resLevel = level
    e.resBuf = 0.5
    e.resLockBar = lock_bar
    e.resSrc = SRC_PIV
    e.resZoneBot = level
    e.rebuildPending = False


def test_fresh_close_breakout():
    h = Harness(_ctx_with([(100, 102, 99.9, 101.8)]))
    h.run_to(24)
    _lock_res(h.e)
    e = h.step()
    assert e.evBuyConf and e.setDir == 1 and e.setTrig == 101.5
    assert e.setZoneTop == 102.5 and e.setZoneBot == 100.0     # trig + 1.0 / level - 1.0 (USD tolerance)
    assert math.isnan(e.resLevel)                               # consumed level


def test_wick_is_not_breakout():
    h = Harness(_ctx_with([(100, 102, 99.9, 101.4)]))
    h.run_to(24)
    _lock_res(h.e)
    e = h.step()
    assert not e.evBuyConf and e.setDir == 0
    assert e.state == ST_BUY_ARMED


def test_breakout_requires_previous_close_on_near_side():
    # previous close (101.6) already beyond the trigger -> not a FRESH breakout
    h = Harness(_ctx_with([(100, 101.7, 99.9, 101.6), (101.6, 102, 101.5, 101.9)], n_flat=24))
    h.run_to(24)
    _lock_res(h.e, lock_bar=20)
    e = h.step()
    assert not e.evBuyConf


def test_breakout_not_on_lock_bar():
    h = Harness(_ctx_with([(100, 102, 99.9, 101.8)]))
    h.run_to(24)
    _lock_res(h.e, lock_bar=25)       # locked on the same bar -> lockBar < bar_index fails
    e = h.step()
    assert not e.evBuyConf


def _setup_harness(tail, **kw):
    h = Harness(_ctx_with(tail), **kw)
    h.run_to(24)
    inject_buy_setup(h.e, conf_bar=24)
    return h


def test_move_away_required_before_retest():
    # bar A touches the zone (low 102.4 <= 102.5) without reaching away (102.75) -> not a retest
    h = _setup_harness([(102.6, 102.7, 102.4, 102.5), (102.6, 103.0, 102.8, 102.9), (102.9, 103.0, 102.3, 102.0)])
    e = h.step()
    assert not e.setHit and not e.setMoved
    e = h.step()
    assert e.setMoved and not e.setHit
    e = h.step()
    assert e.evBuyHit and e.evBuyRtc and e.evBuyRtcPlan


def test_close_rejection_waits_for_close_beyond_level():
    # hit bar closes below the level (100.8 < 101, within reclaim) -> hit, no RTC; next bar rejects
    tail = [(102.6, 103.0, 102.8, 102.9), (102.9, 103.0, 100.5, 100.8), (100.8, 102.4, 100.7, 101.6)]
    h = _setup_harness(tail)
    h.step()
    e = h.step()
    assert e.evBuyHit and not e.evBuyRtc
    e = h.step()
    assert e.evBuyRtc and e.setRtcClose == 101.6


def test_touch_variant_confirms_on_touch():
    tail = [(102.6, 103.0, 102.8, 102.9), (102.9, 103.0, 100.5, 100.8)]
    h = _setup_harness(tail, touch=True)
    h.step()
    e = h.step()
    assert e.evBuyHit and e.evBuyRtc and e.setRtcClose == 100.8


def test_same_bar_move_away_and_touch_not_counted():
    # reaches away AND touches the zone on one bar, open below away level, no 1M -> unknown, no hit
    h = _setup_harness([(102.6, 103.0, 102.3, 102.9)])
    e = h.step()
    assert e.setMoved and not e.setHit and e.evUnknown


def test_tp1_without_retest_not_chased():
    h = _setup_harness([(102.6, 103.0, 102.8, 102.9), (102.9, 106.2, 102.8, 106.0)])
    h.step()
    e = h.step()
    assert e.setDir == 0 and "NOT CHASED" in e.evResetWhy and e.rebuildPending


def test_expiry_pre_rtc_only():
    h = _setup_harness([(102.6, 102.7, 102.6, 102.65)] * 40)
    h.e.setConfBar = h.i - 35    # next step has age 36
    e = h.step()
    assert e.setDir == 0 and e.evResetWhy == "SETUP EXPIRED"
    # after RTC the setup does not expire
    h2 = _setup_harness([(102.6, 102.7, 102.6, 102.65)] * 3)
    h2.e.setConfBar = h2.i - 35
    h2.e.setMoved = h2.e.setHit = h2.e.setRtc = True
    h2.e.setRtcClose = 102.0
    e2 = h2.step()
    assert e2.setDir == 1


def test_invalidation_close_beyond_stop():
    h = _setup_harness([(102.6, 103.0, 102.8, 102.9), (102.9, 103.0, 97.5, 97.9)])
    h.step()
    e = h.step()
    assert e.evBuyInv and e.state == ST_BUY_INV and e.setDir == 0


def test_reclaim_invalidation():
    # close more than reclaim (1.0) back through the level: 101 - 1.2 = 99.8
    h = _setup_harness([(102.6, 103.0, 102.8, 102.9), (102.9, 103.0, 99.7, 99.8)])
    h.step()
    e = h.step()
    assert e.evBuyInv and "CLOSED BACK THROUGH" in e.lastEvent


def test_plan_invalid_without_structural_stop():
    h = _setup_harness([(102.6, 103.0, 102.8, 102.9), (102.9, 103.0, 102.3, 102.0)])
    h.e.setInv = NA
    h.step()
    e = h.step()
    assert e.evBuyRtc and not e.evBuyRtcPlan and e.planGap == "NO VALID STRUCTURAL STOP"


def test_calendar_level_adoption_na_safe_once():
    ctx = _ctx_with([(100, 100.5, 99.5, 100)] * 3)
    ctx.pdH[25] = 103.0
    ctx.pdH[26] = 103.0
    h = Harness(ctx, cal=True)
    h.run_to(24)
    h.e.resLevel = NA
    e = h.step()
    assert e.resLevel == 103.0 and e.resSrc == SRC_PDH and e.usedPDH == 103.0 and e.adPDH == 1
    e.resLevel = NA
    e = h.step()                       # same value is never adopted twice
    assert math.isnan(e.resLevel) and e.adPDH == 1


def test_calendar_not_adopted_by_base_engine():
    ctx = _ctx_with([(100, 100.5, 99.5, 100)])
    ctx.pdH[25] = 103.0
    h = Harness(ctx)
    h.run_to(25)
    assert math.isnan(h.e.resLevel)


def test_level_memory_flip_and_adoption():
    tail = [(100, 102, 99.9, 101.8)] + [(101.8, 102.2, 101.6, 102.0)] * 3
    h = Harness(_ctx_with(tail))
    h.run_to(24)
    _lock_res(h.e)
    e = h.step()
    assert e.evBuyConf and len(e.mem) == 1
    m = e.mem[0]
    assert m.price == 101.0 and m.origRole == -1 and m.role == 1 and m.breakBar == 25
    # end the setup, clear the support; an idle bar above the flipped level adopts it as support
    e.setDir = 0
    e.supLevel = NA
    e = h.step()
    assert e.evMemAdopt and e.supLevel == 101.0 and e.supSrc == SRC_MEM and e.mem[0].adopted


def test_memory_retired_when_broken_again():
    tail = [(100, 102, 99.9, 101.8), (101.8, 101.9, 100.0, 100.2)]
    h = Harness(_ctx_with(tail))
    h.run_to(24)
    _lock_res(h.e)
    h.step()
    e = h.step()                        # close 100.2 < 101 - 0.5 -> flipped support broken again
    assert not e.mem[0].active


class _P:
    def __init__(self, price, bar, conf, broken=None):
        self.price, self.bar, self.confBar, self.brokenBar = price, bar, conf, broken


def test_cluster_chain_merge_bounded():
    arr = [_P(100.0, 10, 13), _P(100.2, 20, 23), _P(100.4, 30, 33), _P(101.5, 40, 43), _P(100.3, 50, 53, broken=60)]
    top, bot, n = f_cluster(arr, 100.0, 0.25, 0.8, 288, 100)
    assert (top, bot, n) == (100.4, 100.0, 3)       # chain 100 -> 100.2 -> 100.4; 101.5 too far; broken ignored
    top, bot, n = f_cluster(arr, 100.0, 0.25, 0.3, 288, 100)
    assert (top, bot) == (100.2, 100.0)             # width cap 0.3


def test_invalidation_and_target_search():
    minPL = [Pivot(97.0, 5, 7, -1), Pivot(98.0, 60, 62, -1), Pivot(99.5, 70, 72, -1)]
    # most recent intact low BELOW the zone bottom (100): 99.5
    assert f_invFresh(minPL, 100.0, 1, 48, 80) == 99.5
    minPL[2].brokenBar = 75
    assert f_invFresh(minPL, 100.0, 1, 48, 80) == 98.0
    # too old stops the search
    assert math.isnan(f_invFresh(minPL[:1], 100.0, 1, 48, 80))
    majPH = [Pivot(105.0, 50, 53, 1), Pivot(104.0, 60, 63, 1), Pivot(103.0, 70, 80, 1)]
    # nearest above 102.75, confirmed before the current bar (confBar < bar_index)
    assert f_target(majPH, 102.75, 1, True, 288, 80) == 104.0
    assert f_target(majPH, 102.75, 1, True, 288, 81) == 103.0


def test_mark_broken_matches_naive():
    from helpers import random_walk
    from xlab.engine.core import PivotStore
    rw = random_walk(1500, seed=3)
    ctx = mk_ctx([x[0] for x in rw])
    pv = PivotStore(200)
    naive = {"majPH": [], "majPL": [], "minPH": [], "minPL": []}
    for i in range(ctx.n):
        pv.step(ctx, i)
    # recompute naively
    from xlab.engine.core import Pivot as PV
    store = {k: [] for k in naive}
    for i in range(ctx.n):
        for arrn, src, kind, rr in (("minPH", ctx.mph, 1, 2), ("minPL", ctx.mpl, -1, 2), ("majPH", ctx.ph5, 1, 3), ("majPL", ctx.pl5, -1, 3)):
            if not math.isnan(src[i]):
                store[arrn].append(PV(src[i], i - rr, i, kind))
                if len(store[arrn]) > 200:
                    store[arrn].pop(0)
        for arr in store.values():
            for p in arr:
                if p.brokenBar is None and ((p.kind == 1 and ctx.close[i] > p.price + 0.5) or (p.kind == -1 and ctx.close[i] < p.price - 0.5)):
                    p.brokenBar = i
    for k in store:
        a = [(p.price, p.bar, p.brokenBar) for p in getattr(pv, k)]
        b = [(p.price, p.bar, p.brokenBar) for p in store[k]]
        assert a == b


def test_no_plan_rtc_holds_until_invalidation_or_target():
    """Real-data finding (research/36 §6): an RTC whose plan is invalid (here: no TP1) leaves a setup that
    cannot expire (expiry applies before RTC only) and has no final target, so it ends ONLY on
    invalidation. While price trends away from the level no new setup can form. This is the Pine logic
    (DEEP LAB, PHASE2, v2.2 all share `age >= iExpiry and (iCompat or not setRtc)`), ported unchanged."""
    rising = [(103.0 + k * 0.5, 103.3 + k * 0.5, 102.9 + k * 0.5, 103.2 + k * 0.5) for k in range(300)]
    h = _setup_harness(rising)
    h.e.setTp1 = float("nan")
    h.e.setTp2 = float("nan")
    h.e.setMoved = h.e.setHit = h.e.setRtc = True
    h.e.setRtcClose = 103.0
    for _ in range(299):
        e = h.step()
        assert not (e.evBuyConf or e.evSellConf)
    assert e.setDir == 1 and e.setRtc and e.state == ST_BUY_RTC     # still held after ~300 bars (> expiry 36)


def test_h1a_releases_no_plan_rtc_setup():
    """research/43 H1a: an RTC without a valid plan resets the setup at that bar's close (frozen B0 keeps it)."""
    bars = [(102.6, 102.7, 102.4, 102.65)] * 3   # low touches the zone top 102.5, close back above the level
    for h1, alive in ((None, True), ("reset", False)):
        h = _setup_harness(bars, h1=h1)
        h.e.setTp1 = float("nan")
        h.e.setTp2 = float("nan")
        h.e.setMoved = h.e.setHit = True
        e = h.step()   # zone touched + close back above the level -> RTC, no TP1 -> no plan
        assert e.evBuyRtcNoPlan
        assert (e.setDir == 1) == alive
