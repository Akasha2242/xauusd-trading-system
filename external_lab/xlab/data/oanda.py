"""OANDA v20 REST candle downloader (read-only market data; no account or order endpoints are used).

* GET /v3/instruments/{instrument}/candles?price=BAM&granularity=...&from=...&count=5000
* bid / ask / mid in one request (price=BAM); UTC RFC3339 timestamps; only complete candles are cached.
* Pagination by `from` cursor (includeFirst=false after the first page); per-month cache files.
* Retries with exponential backoff on 429 / 5xx / connection errors.
* The token is read ONLY from the environment variable OANDA_API_TOKEN and is never written, printed
  or logged (errors are masked).
"""
from __future__ import annotations

import os
import time
from datetime import datetime, timezone

import requests

API_PATH = "/v3/instruments/{instrument}/candles"


class OandaError(RuntimeError):
    pass


def _token():
    tok = os.environ.get("OANDA_API_TOKEN", "").strip().strip("<>").strip()
    if not tok:
        raise OandaError("OANDA_API_TOKEN is not set in the environment")
    return tok


def _mask(s: str) -> str:
    tok = os.environ.get("OANDA_API_TOKEN", "").strip().strip("<>").strip()
    return s.replace(tok, "***") if tok else s


def iso(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000000000Z")


def parse_time(s: str) -> int:
    # "2026-09-29T12:05:00.000000000Z" -> epoch ms
    base = s[:19]
    dt = datetime.strptime(base, "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc)
    return int(dt.timestamp() * 1000)


def parse_candles(payload: dict):
    """-> list of dict rows: time(ms), volume, complete, {bid,mid,ask}_{o,h,l,c} (floats)."""
    out = []
    for c in payload.get("candles", []):
        row = {"time": parse_time(c["time"]), "volume": int(c.get("volume", 0)), "complete": bool(c.get("complete", False))}
        for comp in ("bid", "mid", "ask"):
            q = c.get(comp)
            for f in ("o", "h", "l", "c"):
                row[f"{comp}_{f}"] = float(q[f]) if q else float("nan")
        out.append(row)
    return out


class OandaClient:
    def __init__(self, host: str, session: requests.Session | None = None, max_retries=6, pause=0.05):
        self.host = host.rstrip("/")
        self.s = session or requests.Session()
        self.max_retries = max_retries
        self.pause = pause

    def _get(self, url, params):
        headers = {"Authorization": "Bearer " + _token(), "Accept-Datetime-Format": "RFC3339"}
        delay = 1.0
        for attempt in range(self.max_retries + 1):
            try:
                r = self.s.get(url, params=params, headers=headers, timeout=60)
            except requests.RequestException as ex:  # network
                if attempt == self.max_retries:
                    raise OandaError(_mask(f"network error: {ex}")) from None
                time.sleep(delay)
                delay *= 2
                continue
            if r.status_code == 200:
                return r.json()
            if r.status_code in (429, 500, 502, 503, 504) and attempt < self.max_retries:
                time.sleep(delay)
                delay *= 2
                continue
            raise OandaError(_mask(f"HTTP {r.status_code}: {r.text[:300]}"))
        raise OandaError("unreachable")

    def candles(self, instrument, granularity, start_ms, end_ms, page=5000, log=None):
        """All COMPLETE candles with start_ms <= time < end_ms (paginated)."""
        url = self.host + API_PATH.format(instrument=instrument)
        cursor = start_ms
        first = True
        rows = []
        while cursor < end_ms:
            params = {"price": "BAM", "granularity": granularity, "from": iso(cursor), "count": page,
                      "includeFirst": "true" if first else "false"}
            data = self._get(url, params)
            batch = parse_candles(data)
            if not batch:
                break
            for r in batch:
                if start_ms <= r["time"] < end_ms and r["complete"]:
                    rows.append(r)
            last = batch[-1]["time"]
            if last <= cursor and not first:
                break
            cursor = last
            first = False
            if log:
                log(f"{instrument} {granularity} -> {iso(last)[:16]} ({len(rows)} rows)")
            # Stop only when past the requested end or at the present (an incomplete candle = the live
            # candle). A short page is NOT an end marker: with includeFirst=false OANDA returns count-1
            # candles, so the former `len(batch) < page` test truncated every month after 2 pages.
            if last >= end_ms or not batch[-1]["complete"]:
                break
            time.sleep(self.pause)
        return rows
