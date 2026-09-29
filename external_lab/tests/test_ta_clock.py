import math

from xlab.config import parse_utc
from xlab.pine import ta
from xlab.pine.clock import ny_fields, trading_day_keys
from xlab.analysis.segments import nearest_sunday_utc, warmup_end


def test_pivot_basic_and_confirmation_timing():
    h = [1, 2, 3, 9, 3, 2, 1, 0]
    ph = ta.pivothigh(h, 3, 3)
    # the pivot at index 3 becomes known only at index 6 (confBar = pivot bar + right bars)
    assert ph[6] == 9
    assert all(math.isnan(x) for k, x in enumerate(ph) if k != 6)


def test_pivot_tie_semantics():
    h = [0, 1, 2, 5, 5, 2, 1, 0, 0]
    # left strict / right non-strict: the FIRST of two equal highs is the pivot (known at 3+3 = 6)
    a = ta.pivothigh(h, 3, 3, left_strict=True, right_strict=False)
    assert a[6] == 5 and math.isnan(a[7])
    # left non-strict / right strict: the SECOND one is the pivot (known at 4+3 = 7)
    b = ta.pivothigh(h, 3, 3, left_strict=False, right_strict=True)
    assert math.isnan(b[6]) and b[7] == 5
    # strict both sides: no pivot
    c = ta.pivothigh(h, 3, 3, left_strict=True, right_strict=True)
    assert all(math.isnan(x) for x in c)


def test_pivotlow_mirror():
    l = [9, 8, 7, 1, 7, 8, 9]
    assert ta.pivotlow(l, 3, 3)[6] == 1


def test_atr_seed_and_rma():
    H = [10 + k for k in range(20)]
    L = [9 + k for k in range(20)]
    C = [9.5 + k for k in range(20)]
    a = ta.atr(H, L, C, 14)
    assert all(math.isnan(x) for x in a[:13])
    tr = ta.true_range(H, L, C)
    assert tr[0] == 1.0 and tr[1] == max(1.0, abs(11 - 9.5), abs(10 - 9.5))
    assert abs(a[13] - sum(tr[:14]) / 14) < 1e-12
    assert abs(a[14] - (a[13] * 13 + tr[14]) / 14) < 1e-12


def test_highest_lowest_shift_sma():
    x = [3, 1, 4, 1, 5, 9, 2, 6]
    assert ta.highest(x, 3)[4] == 5 and ta.lowest(x, 3)[4] == 1
    assert math.isnan(ta.shift(x, 2)[1]) and ta.shift(x, 2)[3] == 1
    assert ta.sma_fast(x, 4)[3] == sum(x[:4]) / 4
    assert ta.sma_fast(x, 4) [7] == ta.sma(x, 4)[7]


def test_new_york_clock_dst():
    # summer (EDT, UTC-4): 20:30 UTC = 16:30 NY; winter (EST, UTC-5): 21:30 UTC = 16:30 NY
    s = parse_utc("2026-07-15T20:30:00Z")
    w = parse_utc("2026-01-15T21:30:00Z")
    m, k, wd = ny_fields([s, w])
    assert m == [990, 990]
    assert k == [20260715, 20260115]
    # DST switch weekend 2026-03-08: Friday 21:55 UTC (EST) = 16:55 NY; Monday 20:55 UTC (EDT) = 16:55 NY
    m2, _, _ = ny_fields([parse_utc("2026-03-06T21:55:00Z"), parse_utc("2026-03-09T20:55:00Z")])
    assert m2 == [1015, 1015]


def test_trading_day_boundary_17_ny():
    t = [parse_utc("2026-09-01T20:55:00Z"),   # 16:55 NY Tue -> trading day Tue
         parse_utc("2026-09-01T22:00:00Z"),   # 18:00 NY Tue -> trading day Wed
         parse_utc("2026-09-06T22:00:00Z"),   # Sun 18:00 NY -> Mon, new week
         parse_utc("2026-09-04T20:55:00Z")]   # Fri 16:55 NY -> Fri, old week
    d, w = trading_day_keys(t)
    assert d == [20260901, 20260902, 20260907, 20260904]
    assert w[2] != w[3] and w[0] == w[1] == w[3]


def test_nearest_sunday_rounding():
    # Wed 2024-05-15 12:00 -> nearest Sunday 00:00 is 2024-05-12 (3.5 d) vs 2024-05-19 (3.5 d) -> tie -> earlier
    assert nearest_sunday_utc(parse_utc("2024-05-15T12:00:00Z")) == parse_utc("2024-05-12T00:00:00Z")
    assert nearest_sunday_utc(parse_utc("2024-05-16T00:00:00Z")) == parse_utc("2024-05-19T00:00:00Z")
    assert nearest_sunday_utc(parse_utc("2024-05-12T00:00:00Z")) == parse_utc("2024-05-12T00:00:00Z")


def test_warmup_two_trading_days():
    base = parse_utc("2026-09-01T12:00:00Z")   # Tue 08:00 NY
    t = [base + k * 3_600_000 for k in range(60)]
    t0 = warmup_end(t, 2)
    # trading days: Tue (until 17:00 NY = 21:00 UTC), Wed, then Thu starts 2026-09-02 21:00 UTC
    assert t0 == parse_utc("2026-09-02T21:00:00Z")
