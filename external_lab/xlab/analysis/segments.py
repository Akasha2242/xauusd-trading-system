"""research/23 §3 segment construction (fixed before any evaluation).

P = [T0, 2026-08-31 00:00 UTC). T0 = first loaded bar + 2 trading days of warm-up
(trading day = the feed's 17:00 New York -> 17:00 New York session; T0 = open of the first bar of the
third trading day in the dataset). P is split by calendar time 60 / 20 / 20 %; both inner boundaries
are rounded to the nearest Sunday 00:00 UTC (ties -> the earlier Sunday).
Segment windows gate SIGNALS only (engine warm-up runs on every bar), exactly like the Pine inputs
Backtest start / Backtest end. A window [a, b) is applied as time >= a and time <= b - 1 ms.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone

from ..config import fmt_utc, parse_utc
from ..pine.clock import trading_day_keys

DAY_MS = 86_400_000
WEEK_MS = 7 * DAY_MS


def nearest_sunday_utc(ms: int) -> int:
    dt = datetime.fromtimestamp(ms / 1000, tz=timezone.utc)
    midnight = dt.replace(hour=0, minute=0, second=0, microsecond=0)
    # Python weekday: Monday=0 ... Sunday=6
    back = (midnight.weekday() + 1) % 7
    prev_sun = midnight - timedelta(days=back)
    next_sun = prev_sun + timedelta(days=7)
    a = int(prev_sun.timestamp() * 1000)
    b = int(next_sun.timestamp() * 1000)
    return a if (ms - a) <= (b - ms) else b


def warmup_end(times_ms, trading_days=2) -> int:
    days, _weeks = trading_day_keys(times_ms)
    seen = []
    for t, k in zip(times_ms, days):
        if not seen or seen[-1] != k:
            seen.append(k)
            if len(seen) == trading_days + 1:
                return t
    raise ValueError("dataset shorter than the warm-up")


@dataclass
class Segments:
    first_bar_utc: str
    t0_utc: str
    p_end_utc: str
    dev: tuple
    val: tuple
    oos: tuple
    raw_b1_utc: str
    raw_b2_utc: str
    rule: str

    def windows_ms(self):
        return {k: (parse_utc(a), parse_utc(b)) for k, (a, b) in
                (("DEV", self.dev), ("VAL", self.val), ("OOS", self.oos))}

    def to_json(self):
        return json.dumps(asdict(self), indent=2)


def make_segments(times_ms, p_end_utc="2026-08-31T00:00:00Z", dev=0.6, val=0.2, warmup_days=2) -> Segments:
    t0 = warmup_end(times_ms, warmup_days)
    pe = parse_utc(p_end_utc)
    span = pe - t0
    raw1 = t0 + int(round(dev * span))
    raw2 = t0 + int(round((dev + val) * span))
    b1 = nearest_sunday_utc(raw1)
    b2 = nearest_sunday_utc(raw2)
    iso = lambda ms: datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return Segments(first_bar_utc=iso(times_ms[0]), t0_utc=iso(t0), p_end_utc=iso(pe),
                    dev=(iso(t0), iso(b1)), val=(iso(b1), iso(b2)), oos=(iso(b2), iso(pe)),
                    raw_b1_utc=iso(raw1), raw_b2_utc=iso(raw2),
                    rule="research/23 §3: 60/20/20 of P by calendar time, inner boundaries rounded to the nearest Sunday 00:00 UTC")
