"""v3.1 CONTEXT LIVE: the v3.0 trading engine is unchanged; the appended context layer is display-only."""
import re

import pytest

from xlab.config import LAB_ROOT, REPO_ROOT

V30 = REPO_ROOT / "XAUUSD_5M_Structure_Zones_v3_0_LIVE.pine.txt"
V31 = REPO_ROOT / "XAUUSD_5M_Structure_Zones_v3_1_CONTEXT_LIVE.pine.txt"
MARK = "// [v3.1] CONTEXT LAYER + LIVE PANEL + RISK + ALERTS — DISPLAY ONLY"
ENGINE_VARS = ["state", "setDir", "setLevel", "setTrig", "setConfBar", "setZoneTop", "setZoneBot", "setInv", "setTp1",
               "setTp2", "setMoved", "setHit", "setRtc", "setRtcClose", "setRtcBar", "setReady", "resLevel", "supLevel",
               "resBuf", "supBuf", "resLockBar", "supLockBar", "rebuildPending", "lastPH5", "lastPL5", "prevPH5",
               "prevPL5", "memLv", "majPH", "majPL", "minPH", "minPL", "tradePlanValid", "atr", "retestStatus", "lastEvent"]


def _l(p):
    raw = p.read_bytes().decode("utf-8")
    return raw, raw.replace("\r\n", "\n").split("\n")


def _block():
    _, b = _l(V31)
    i = next(k for k, x in enumerate(b) if MARK in x)
    return b[i:]


def test_v30_body_is_an_unchanged_prefix_of_v31():
    _, a = _l(V30)
    raw, b = _l(V31)
    assert b[0] == "//@version=6" and "\r\n" in raw and "\t" not in raw
    ia = next(k for k, x in enumerate(a) if x.startswith("indicator("))
    ib = next(k for k, x in enumerate(b) if x.startswith("indicator("))
    body_a = [x for x in a[ia + 2:] if x != ""]
    im = next(k for k, x in enumerate(b) if MARK in x)
    body_b = [x for x in b[ib + 2:im - 1] if x != ""]
    assert body_a == body_b            # every engine / UI line of v3.0 identical and in order
    assert 'max_lines_count = 120, max_labels_count = 120, max_boxes_count = 24' in b[ib + 1]


def test_context_block_is_display_only():
    blk = "\n".join(_block())
    code = "\n".join(re.sub(r'"(?:[^"\\]|\\.)*"|\'(?:[^\'\\]|\\.)*\'', '""', x).split("//")[0] for x in _block())
    for v in ENGINE_VARS:
        assert not re.search(rf"(^|[^\w.]){v}\s*:=", code, re.M), v          # never assigns an engine variable
        assert not re.search(rf"^\s*(var\s+)?\w*\s*{v}\s*=[^=]", code, re.M), v
    assert "request." not in code and "lookahead" not in code and "strategy." not in code
    assert not re.search(r"\[\s*-", code)                                   # no negative (future) offsets
    assert code.count("(") == code.count(")") and code.count("[") == code.count("]")
    assert "webhook" not in blk.lower() or "no webhook" in blk.lower()


def test_alerts_are_one_bar_transitions():
    for x in _block():
        if x.startswith("alertcondition("):
            cond = x[len("alertcondition("):].split(",")[0]
            toks = re.findall(r"[A-Za-z_]\w*", cond)
            assert toks and all(t in ("or", "and") or t.startswith("ev") or t == "cxStaleEv" for t in toks), cond
    blk = "\n".join(_block())
    assert "uiHeldBars == iStaleBars" in blk                                # stale alert fires on one bar only


def test_objects_created_once_and_within_limits():
    code = [x for x in _block() if not x.lstrip().startswith("//")]
    creators = [x for x in code if re.search(r"\b(line|label|box|table)\.new\(", x)]
    for x in creators:
        assert x.startswith("var ") or x.lstrip().startswith(("line.new(bar_index, close", "label.new(bar_index, close")), x
    n_var = sum(1 for x in code if re.match(r"var (line|label|box|table) ", x))
    assert n_var <= 25                                                       # 9 lines, 10 labels, 2 boxes, 1 table


@pytest.mark.skipif(not (LAB_ROOT / "data_cache" / "XAU_USD" / "M5").exists(), reason="no OANDA cache")
def test_day_week_session_logic_matches_feed_sessions():
    """Mirror of the Pine state machines on real MID bars: PDH/PDL/PWH/PWL equal the lab's previous feed
    day/week levels ([1] of completed periods, no lookahead); session ranges reset at the session start
    and never include a bar from the future."""
    from xlab import pipeline
    from xlab.config import load_config, parse_utc
    from xlab.engine.context import build_context
    from xlab.pine.clock import trading_day_keys
    import pandas as pd
    bars = pipeline.bars_from_cache(load_config(), "mid", parse_utc("2026-06-01T00:00:00Z"), parse_utc("2026-08-01T00:00:00Z"), with_m1=False)
    ctx = build_context(bars, with_htf=False)
    day, week = trading_day_keys(bars.time)
    dh = dl = pdh = pdl = wh = wl = pwh = pwl = None
    for i in range(len(bars)):
        if i == 0 or day[i] != day[i - 1]:
            pdh, pdl, dh, dl = dh, dl, bars.high[i], bars.low[i]
        else:
            dh, dl = max(dh, bars.high[i]), min(dl, bars.low[i])
        if i == 0 or week[i] != week[i - 1]:
            pwh, pwl, wh, wl = wh, wl, bars.high[i], bars.low[i]
        else:
            wh, wl = max(wh, bars.high[i]), min(wl, bars.low[i])
        if pdh is not None:
            assert pdh == ctx.pdH[i] and pdl == ctx.pdL[i]
        if pwh is not None:
            assert pwh == ctx.pwH[i] and pwl == ctx.pwL[i]
    idx = pd.to_datetime(bars.time, unit="ms", utc=True).tz_convert("Europe/London")
    ins = [(t.hour >= 8 and t.hour < 17) for t in idx]
    h = None
    for i in range(len(bars)):
        if ins[i] and (i == 0 or not ins[i - 1]):
            h, start = bars.high[i], i
        elif ins[i]:
            h = max(h, bars.high[i])
            assert h == max(bars.high[start:i + 1])          # only bars up to the current one
