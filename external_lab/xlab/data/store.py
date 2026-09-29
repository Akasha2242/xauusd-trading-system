"""Local candle cache: one parquet file per instrument / granularity / calendar month (UTC).

A month file is final once the month is over and all its candles were complete at download time;
the manifest (data_manifest.json, committed) records rows, first/last time and a SHA-256 per file so a
re-download can be verified bit-for-bit. No interpolation, no forward fill: absent candles stay absent.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from ..config import LAB_ROOT, cache_dir
from .oanda import OandaClient

COLS = ["time", "volume", "complete"] + [f"{c}_{f}" for c in ("bid", "mid", "ask") for f in ("o", "h", "l", "c")]
MANIFEST = LAB_ROOT / "data_manifest.json"


def month_starts(start_ms, end_ms):
    d = datetime.fromtimestamp(start_ms / 1000, tz=timezone.utc).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    out = []
    while int(d.timestamp() * 1000) < end_ms:
        nxt = (d.replace(year=d.year + 1, month=1) if d.month == 12 else d.replace(month=d.month + 1))
        out.append((d.strftime("%Y-%m"), int(d.timestamp() * 1000), int(nxt.timestamp() * 1000)))
        d = nxt
    return out


def path_for(cfg, gran, ym):
    return cache_dir(cfg) / cfg["data"]["instrument"] / gran / f"{ym}.parquet"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def download(cfg, start_ms, end_ms, grans=None, force=False, log=print):
    cli = OandaClient(cfg["data"]["host"])
    inst = cfg["data"]["instrument"]
    now_ms = int(datetime.now(tz=timezone.utc).timestamp() * 1000)
    manifest = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {"files": {}}
    for gran in grans or cfg["data"]["granularities"]:
        for ym, a, b in month_starts(start_ms, end_ms):
            p = path_for(cfg, gran, ym)
            final_month = b <= now_ms
            rel = str(p.relative_to(cache_dir(cfg)))
            if p.exists() and not force and final_month and manifest["files"].get(rel, {}).get("final"):
                continue
            rows = cli.candles(inst, gran, a, min(b, end_ms), page=cfg["data"].get("page_size", 5000))
            df = pd.DataFrame(rows, columns=COLS)
            p.parent.mkdir(parents=True, exist_ok=True)
            df.to_parquet(p, index=False)
            manifest["files"][rel] = {"rows": int(len(df)), "first": int(df["time"].min()) if len(df) else None,
                                      "last": int(df["time"].max()) if len(df) else None, "sha256": sha256(p),
                                      "final": bool(final_month and b <= end_ms),
                                      "downloaded_utc": datetime.now(tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
            MANIFEST.write_text(json.dumps(manifest, indent=1, sort_keys=True))
            log(f"cached {rel}: {len(df)} candles")
    return manifest


def load(cfg, gran, start_ms=None, end_ms=None):
    """All cached candles (all components) of one granularity, sorted, as a DataFrame."""
    base = cache_dir(cfg) / cfg["data"]["instrument"] / gran
    files = sorted(base.glob("*.parquet"))
    if not files:
        raise FileNotFoundError(f"no cached {gran} candles under {base} — run `xlab download` first")
    df = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
    df = df.sort_values("time", kind="stable").reset_index(drop=True)
    if start_ms is not None:
        df = df[df["time"] >= start_ms]
    if end_ms is not None:
        df = df[df["time"] < end_ms]
    return df.reset_index(drop=True)


def component_frame(df, comp):
    out = df[["time", f"{comp}_o", f"{comp}_h", f"{comp}_l", f"{comp}_c", "volume"]].copy()
    out.columns = ["time", "o", "h", "l", "c", "volume"]
    return out
