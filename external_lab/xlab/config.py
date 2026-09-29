"""Configuration loading (config/lab.toml) and the frozen engine / lab constants."""
from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

LAB_ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT = LAB_ROOT.parent
DEFAULT_CONFIG = LAB_ROOT / "config" / "lab.toml"

MODE_USD = "FIXED USD"
MODE_ATR = "ATR BASED"


@dataclass(frozen=True)
class EngineParams:
    """ENGINE inputs of the DEEP LAB file (defaults identical to the FIXED indicator). Frozen."""
    compat: bool = False          # const iCompat
    show_targets: bool = True     # const iShowTargets
    disable_outside: bool = True  # symbol/TF gate (always XAUUSD 5M here -> sigAllowed = True)
    p5l: int = 3
    p5r: int = 3
    min_l: int = 2
    min_r: int = 2
    min_swing_atr: float = 1.5
    min_shift_atr: float = 1.0
    pivot_memory: int = 200
    trig_mode: str = MODE_USD
    trig_usd: float = 0.5
    trig_atr: float = 0.1
    arm_mode: str = MODE_ATR
    arm_usd: float = 3.0
    arm_atr: float = 0.5
    range_max_atr: float = 6.0
    zone_mode: str = MODE_USD
    zone_usd: float = 5.0
    zone_atr: float = 0.8
    ent_mode: str = MODE_USD
    ent_usd: float = 1.0
    ent_atr: float = 0.15
    move_mode: str = MODE_ATR
    move_usd: float = 2.0
    move_atr: float = 0.25
    rec_mode: str = MODE_USD
    rec_usd: float = 1.0
    rec_atr: float = 0.2
    expiry: int = 36
    use_1m: bool = False
    allow_proj: bool = True
    max_tgt_age: int = 288
    max_inv_age: int = 48
    inv_buf_atr: float = 0.0
    atr_len: int = 14


@dataclass(frozen=True)
class LabConst:
    """LAB CONSTANTS of the DEEP LAB file (research/30 — frozen; not inputs)."""
    rearm_atr: float = 1.0
    test_ttl: int = 20
    mem_max_bars: int = 288
    mem_cap: int = 30
    clust_tol_atr: float = 0.25
    clust_maxw_atr: float = 0.80
    roll_from: int = 990      # 16:30 New York
    roll_to: int = 1109       # 18:29 New York (inclusive)
    ts_bars: int = 5          # T4: checked at the close of e+5
    ts_mfe_r: float = 0.5
    z_pass: float = 2.6


@dataclass(frozen=True)
class Costs:
    spread: float = 0.50
    slippage: float = 0.00


@dataclass(frozen=True)
class LedgerOpts:
    ltf_amb: bool = True       # "Ledger: use 1M data to order same-bar stop/target" (ON)


@dataclass
class PineSemantics:
    """Pine built-in semantics that cannot be read from the script itself.

    pivot_left_strict / pivot_right_strict: tie handling of ta.pivothigh / ta.pivotlow.
    The default (left strict, right non-strict) is the documented TradingView behaviour
    as far as it is known; the parity gate reports every combination (research/36).
    """
    pivot_left_strict: bool = True
    pivot_right_strict: bool = False


def parse_utc(s: str) -> int:
    """ISO-8601 UTC string -> epoch milliseconds."""
    dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return int(dt.timestamp() * 1000)


def fmt_utc(ms: int | None, with_seconds: bool = False) -> str:
    if ms is None:
        return ""
    dt = datetime.fromtimestamp(ms / 1000, tz=timezone.utc)
    return dt.strftime("%Y-%m-%d %H:%M:%S" if with_seconds else "%Y-%m-%d %H:%M")


def load_config(path: str | os.PathLike | None = None) -> dict:
    p = Path(path) if path else DEFAULT_CONFIG
    with open(p, "rb") as fh:
        return tomllib.load(fh)


def cache_dir(cfg: dict) -> Path:
    d = Path(cfg["data"]["cache_dir"])
    return d if d.is_absolute() else LAB_ROOT / d


def results_dir() -> Path:
    d = LAB_ROOT / "results"
    d.mkdir(parents=True, exist_ok=True)
    return d
