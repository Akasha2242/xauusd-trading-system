"""Data integrity checks (reported, never silently repaired).

* duplicates (same timestamp), ordering, alignment to the granularity grid;
* OHLC sanity per component (low <= open/close <= high), bid <= mid <= ask;
* missing candles inside the expected XAU/USD schedule (Sun 18:00 -> Fri 17:00 New York with the
  daily 17:00-18:00 NY break) — classified by gap length; nothing is interpolated;
* M1 -> M5 consistency (M5 high/low equal the max/min of the M1 candles inside it);
* bid/ask spread statistics (descriptive, for the cost-realism discussion).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

NYTZ = "America/New_York"


def expected_open(ts_utc: pd.DatetimeIndex):
    ny = ts_utc.tz_convert(NYTZ)
    wd = ny.weekday  # Mon=0 ... Sun=6
    mins = ny.hour * 60 + ny.minute
    closed = (wd == 5) | ((wd == 4) & (mins >= 17 * 60)) | ((wd == 6) & (mins < 18 * 60)) | ((mins >= 17 * 60) & (mins < 18 * 60))
    return ~np.asarray(closed)


def check(df: pd.DataFrame, gran_min: int, label: str):
    rep = {"label": label, "rows": int(len(df))}
    t = df["time"].to_numpy(dtype="int64")
    rep["first_utc"] = str(pd.to_datetime(t[0], unit="ms", utc=True)) if len(t) else None
    rep["last_utc"] = str(pd.to_datetime(t[-1], unit="ms", utc=True)) if len(t) else None
    rep["duplicates"] = int(pd.Series(t).duplicated().sum())
    rep["non_monotonic"] = int((np.diff(t) <= 0).sum()) if len(t) > 1 else 0
    step = gran_min * 60_000
    rep["off_grid"] = int((t % step != 0).sum())
    rep["incomplete"] = int((~df["complete"].astype(bool)).sum()) if "complete" in df else 0
    bad = {}
    for comp in ("bid", "mid", "ask"):
        o, h, l, c = (df[f"{comp}_{f}"].to_numpy() for f in "ohlc")
        bad[comp] = int(((l > np.minimum(o, c)) | (h < np.maximum(o, c)) | (l > h)).sum())
    rep["ohlc_violations"] = bad
    rep["bid_gt_ask_close"] = int((df["bid_c"] > df["ask_c"]).sum())
    rep["mid_outside_bidask_close"] = int(((df["mid_c"] < df["bid_c"] - 1e-9) | (df["mid_c"] > df["ask_c"] + 1e-9)).sum())
    # missing candles inside the expected schedule (all arithmetic in epoch ms; pandas 3 stores
    # datetimes in ms / us units, so DatetimeIndex.asi8 is NOT nanoseconds and is never used here)
    grid = np.arange(t[0] - t[0] % step, t[-1] + 1, step, dtype="int64")
    grid_open = expected_open(pd.to_datetime(grid, unit="ms", utc=True))
    exp_ms = grid[grid_open]
    missing = np.setdiff1d(exp_ms, t, assume_unique=True)
    have_open = expected_open(pd.to_datetime(t, unit="ms", utc=True))
    rep["expected_slots"] = int(len(exp_ms))
    rep["missing_in_schedule"] = int(len(missing))
    rep["coverage_pct_of_schedule"] = float(100.0 * (len(exp_ms) - len(missing)) / max(len(exp_ms), 1))
    # candles that exist although the schedule says closed (weekend / daily 17:00-18:00 NY break)
    outside = t[~have_open]
    rep["bars_outside_schedule"] = int(len(outside))
    ny_out = pd.to_datetime(outside, unit="ms", utc=True).tz_convert(NYTZ)
    rep["bars_outside_schedule_by_ny_hour"] = {int(h): int(c) for h, c in pd.Series(ny_out.hour).value_counts().sort_index().items()}
    # group consecutive missing slots into gaps (consecutive = next expected slot, so a gap spanning the
    # daily break or a weekend is one gap)
    gaps = []
    if len(missing):
        pos = np.searchsorted(exp_ms, missing)
        brk = np.flatnonzero(np.diff(pos) != 1) + 1
        for seg in np.split(np.arange(len(missing)), brk):
            gaps.append((int(missing[seg[0]]), int(len(seg))))
    lens = np.array([g[1] for g in gaps]) if gaps else np.array([], dtype=int)
    per_hour = 60 // gran_min
    rep["gap_count"] = len(gaps)
    rep["gaps_by_length"] = {"1 slot": int((lens == 1).sum()), "2-5": int(((lens >= 2) & (lens <= 5)).sum()),
                             f"6-{per_hour - 1}": int(((lens >= 6) & (lens < per_hour)).sum()),
                             ">= 1h (holiday / closure)": int((lens >= per_hour).sum())}
    rep["largest_gaps"] = [{"start_utc": str(pd.to_datetime(s, unit="ms", utc=True)),
                            "start_ny": str(pd.to_datetime(s, unit="ms", utc=True).tz_convert(NYTZ)), "slots": n,
                            "hours": round(n * gran_min / 60, 2)}
                           for s, n in sorted(gaps, key=lambda g: -g[1])[:25]]
    yrs_exp = pd.to_datetime(exp_ms, unit="ms", utc=True).year
    yrs_have = pd.to_datetime(t, unit="ms", utc=True).year
    rep["per_year"] = {str(y): {"bars": int((yrs_have == y).sum()), "expected": int((yrs_exp == y).sum()),
                                "missing": int((pd.to_datetime(missing, unit="ms", utc=True).year == y).sum())}
                       for y in sorted(set(yrs_exp))}
    sp = (df["ask_c"] - df["bid_c"]).to_numpy()
    years = pd.to_datetime(t, unit="ms", utc=True).year
    rep["spread_close"] = {str(y): {"median": float(np.median(sp[years == y])), "p90": float(np.percentile(sp[years == y], 90)),
                                    "mean": float(sp[years == y].mean())} for y in sorted(set(years))}
    return rep


def m1_vs_m5(m1: pd.DataFrame, m5: pd.DataFrame, comp: str):
    """Share of M5 candles whose high/low equals the max/min of the M1 candles inside them."""
    k = (m1["time"] // 300_000) * 300_000
    agg = m1.groupby(k).agg(h=(f"{comp}_h", "max"), l=(f"{comp}_l", "min"), n=("time", "size"))
    j = m5.set_index("time")[[f"{comp}_h", f"{comp}_l"]].join(agg, how="left")
    has = j["n"].notna()
    eqh = (np.abs(j[f"{comp}_h"] - j["h"]) < 1e-9) & has
    eql = (np.abs(j[f"{comp}_l"] - j["l"]) < 1e-9) & has
    return {"component": comp, "m5_rows": int(len(j)), "m5_without_m1": int((~has).sum()),
            "m1_count_hist": {int(a): int(b) for a, b in j["n"].fillna(0).astype(int).value_counts().sort_index().items()},
            "high_equal_pct": float(100 * eqh.sum() / max(has.sum(), 1)),
            "low_equal_pct": float(100 * eql.sum() / max(has.sum(), 1))}
