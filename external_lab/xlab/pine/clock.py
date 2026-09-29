"""Time helpers: bar open times (epoch ms, UTC) -> New York clock (IANA America/New_York, DST-aware).

Pine: hour(time, "America/New_York"), minute(...), year/month/dayofmonth(...).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

NYTZ = "America/New_York"


def ny_fields(times_ms):
    """Return (ny_minute_of_day, ny_date_key yyyymmdd, ny_weekday Mon=0) lists for bar open times."""
    idx = pd.to_datetime(np.asarray(times_ms, dtype="int64"), unit="ms", utc=True).tz_convert(NYTZ)
    minute = (idx.hour * 60 + idx.minute).astype(int).tolist()
    key = (idx.year * 10000 + idx.month * 100 + idx.day).astype(int).tolist()
    wd = idx.weekday.astype(int).tolist()
    return minute, key, wd


def trading_day_keys(times_ms, boundary_hour_ny=17):
    """Feed trading-day key for each bar: the OANDA / TradingView daily session runs
    17:00 New York -> 17:00 New York; a bar belongs to the trading day that ENDS at the next
    17:00 NY boundary. Implemented as the NY calendar date of (bar open + (24 - 17) hours)."""
    idx = pd.to_datetime(np.asarray(times_ms, dtype="int64"), unit="ms", utc=True).tz_convert(NYTZ)
    shifted = idx + pd.Timedelta(hours=24 - boundary_hour_ny)
    day = (shifted.year * 10000 + shifted.month * 100 + shifted.day).astype(int).tolist()
    iso = shifted.isocalendar()
    week = (iso["year"].astype(int) * 100 + iso["week"].astype(int)).tolist()
    return day, week
