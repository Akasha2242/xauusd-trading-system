"""Cycle 6: deterministic higher-timeframe bars aggregated from the existing OANDA M5 MID cache (no new feed).

Alignment:
  15M / 30M / 1H : UTC-aligned buckets (OANDA's 17:00 New York session open is on the hour in both DST regimes).
  4H             : 4-hour blocks counted from the feed-day open (17:00 New York), DST-aware.
  D              : the feed trading day (17:00 New York boundary), identical to the existing nyKey.
A bar exists only if at least one M5 bar exists in its bucket (no fill). A bar is KNOWN (`known_at`) when the next
bucket's first M5 bar opens (strictly causal even if M5 bars are missing at the end of a bucket); HTF information
is attached to lower-TF decisions only through `last_known`.
"""
from __future__ import annotations

import bisect
from dataclasses import dataclass, field

from ..pine import ta
from ..pine.clock import ny_fields, trading_day_keys

BAR5 = 300_000
TF_MS = {"5M": 300_000, "15M": 900_000, "30M": 1_800_000, "1H": 3_600_000}


@dataclass
class TFBars:
    tf: str
    time: list          # bucket open time (ms)
    open: list
    high: list
    low: list
    close: list
    first5: list        # index of the first M5 bar in the bucket
    last5: list         # index of the last M5 bar in the bucket
    known_at: list      # close time of the last M5 bar (ms): the bar is complete & usable from then on
    spread_open: list = field(default_factory=list)   # ask-bid at the first M5 open (for REAL cost)
    atr: list = field(default_factory=list)

    @property
    def n(self):
        return len(self.time)


def bucket_keys(t5, tf):
    if tf in TF_MS:
        s = TF_MS[tf]
        return [t - t % s for t in t5]
    nyMin, _, _ = ny_fields(t5)
    day, _ = trading_day_keys(t5)
    if tf == "D":
        return list(day)
    if tf == "4H":
        # 4-hour blocks counted from the 17:00 New York feed-day open (nyMin = minutes since NY midnight)
        return [(k, ((m - 1020) % 1440) // 240) for m, k in zip(nyMin, day)]
    raise ValueError(tf)


def aggregate(t5, o5, h5, l5, c5, tf, spr5=None, atr_len=14):
    keys = bucket_keys(t5, tf)
    T, O, H, L, C, F, La, K, S = [], [], [], [], [], [], [], [], []
    for i, k in enumerate(keys):
        if i == 0 or k != keys[i - 1]:
            T.append(t5[i])
            O.append(o5[i])
            H.append(h5[i])
            L.append(l5[i])
            C.append(c5[i])
            F.append(i)
            La.append(i)
            S.append(spr5[i] if spr5 is not None else float("nan"))
        else:
            H[-1] = max(H[-1], h5[i])
            L[-1] = min(L[-1], l5[i])
            C[-1] = c5[i]
            La[-1] = i
    # strictly causal: a bucket is known to be complete only when the NEXT bucket's first M5 bar opens
    # (if M5 bars are missing at the end of a bucket, its last M5 close would be too early)
    K = [t5[F[k + 1]] for k in range(len(F) - 1)] + [t5[La[-1]] + BAR5]
    b = TFBars(tf, T, O, H, L, C, F, La, K, S)
    b.atr = ta.atr(H, L, C, atr_len)
    return b


def last_known(htf: TFBars, t_ms):
    """Index of the latest HTF bar complete at time t_ms (known_at <= t_ms), or -1."""
    return bisect.bisect_right(htf.known_at, t_ms) - 1
