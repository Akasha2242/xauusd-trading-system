"""Cycle 6 data: M5 MID (signal feed, unchanged), M1 MID (intrabar ordering only), M5 ask-bid (REAL cost),
and deterministic 15M / 30M / 1H / 4H / D aggregates."""
from __future__ import annotations

from dataclasses import dataclass

from .. import pipeline
from ..config import EngineParams, LabConst, load_config, parse_utc
from ..engine.context import build_context
from ..research import frozen_semantics
from .bars import aggregate

TFS = ("5M", "15M", "30M", "1H", "4H", "D")


@dataclass
class Data:
    ctx5: object          # existing Context on M5 MID (time/open/high/low/close/atr, ltf() 1M arrays)
    spr5: list
    tf: dict              # tf -> TFBars


def load(start=None, end=None, tfs=TFS):
    from ..data import store
    cfg = load_config()
    comp, sem = frozen_semantics()
    a = parse_utc(start or cfg["data"]["start_utc"])
    b = parse_utc(end or cfg["data"]["end_utc"])
    bars = pipeline.bars_from_cache(cfg, comp, a, b)
    m5 = store.load(cfg, "M5", a, b)
    assert m5["time"].astype("int64").tolist() == list(bars.time)
    spr = (m5["ask_o"] - m5["bid_o"]).tolist()
    ctx5 = build_context(bars, EngineParams(), LabConst(), sem, with_htf=False)
    T = {}
    for tf in tfs:
        T[tf] = aggregate(bars.time, bars.open, bars.high, bars.low, bars.close, tf, spr)
    return Data(ctx5, spr, T)


def from_bars(bars, spr=None, sem=None, tfs=TFS):
    """Data from an in-memory Bars object (tests / holdout)."""
    from ..config import PineSemantics
    spr = spr if spr is not None else [0.5] * len(bars.time)
    ctx5 = build_context(bars, EngineParams(), LabConst(), sem or PineSemantics(), with_htf=False)
    return Data(ctx5, spr, {tf: aggregate(bars.time, bars.open, bars.high, bars.low, bars.close, tf, spr) for tf in tfs})
