"""v4 LIVE engine parity with v3.1.2 (static proof by construction; research/v4_live_indicator/ENGINE_PARITY_REPORT.md).

1. v3.1.2 is unchanged (SHA-256).
2. The v3.1.2 engine blocks (lines 66-172 and 302-1257: constants, UDTs, helpers, series, HTF context,
   persistent state, the completed-bar state machine, F-06 plan validity) appear in v4 byte-for-byte,
   contiguous and in the same order, and nothing is inserted between block B's lines.
3. Every input the engine blocks read has the same type, default, options and bounds (only the
   settings group may differ); the only derived one is the UI selector iUiMode.
4. The v4 display layer (everything after block B) never assigns an engine variable or UDT field,
   never mutates an engine array, calls no request.*, uses no lookahead and no negative offsets.
Because Pine evaluates top-down and the engine's per-bar state depends only on the engine blocks,
the inputs and the bar data, identical blocks + identical inputs + a read-only display layer imply
identical engine events (ARMED, breakout, move-away, ready, zone hit, RTC, plan, invalidation,
expiry, targets, resets) on every bar.
"""
import hashlib
import re

from xlab.config import REPO_ROOT

V312 = REPO_ROOT / "XAUUSD_5M_Structure_Zones_v3_1_2_CHANNEL_LIVE.pine.txt"
V4 = REPO_ROOT / "XAUUSD_5M_Structure_Zones_v4_LIVE.pine.txt"
V312_SHA = "e011eb1239ce06725317d26845422383530312316233717aa486e8b83777ba32"
A = (66, 172)
B = (302, 1257)
INPUTS = (173, 301)


def _lines(p):
    return p.read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n")


def _block_pos(big, small):
    n = len(small)
    for i in range(len(big) - n + 1):
        if big[i] == small[0] and big[i:i + n] == small:
            return i
    return -1


def _decls(lines, lo=0, hi=None):
    out = {}
    hi = len(lines) if hi is None else hi
    i = lo
    while i < hi:
        m = re.match(r"^\w+\s+(\w+)\s*=\s*input\.\w+\(", lines[i])
        if m:
            j = i + 1
            while j < hi and lines[j].startswith("     ") and not re.match(r"^\w", lines[j]):
                j += 1
            out.setdefault(m.group(1), []).append("\n".join(lines[i:j]))
            i = j
        else:
            i += 1
    return out


def _engine():
    L = _lines(V312)
    return L, L[A[0] - 1:A[1]], L[B[0] - 1:B[1]]


def test_v312_unchanged_and_v4_is_crlf():
    assert hashlib.sha256(V312.read_bytes()).hexdigest() == V312_SHA
    raw = V4.read_bytes().decode("utf-8")
    assert raw.startswith("//@version=6") and "\r\n" in raw and "\t" not in raw
    assert 'indicator("XAUUSD 5M Structure Zones v4 LIVE"' in raw


def test_engine_blocks_verbatim_and_in_order():
    _, ea, eb = _engine()
    V = _lines(V4)
    ia, ib = _block_pos(V, ea), _block_pos(V, eb)
    assert ia >= 0 and ib > ia, "engine block missing or reordered"
    # nothing after block B redefines the engine: block B is the last engine code before the display layer
    tail = "\n".join(V[ib + len(eb):])
    assert "[v4] DISPLAY / UI / ALERT LAYER" in tail


def test_engine_inputs_identical_except_group():
    L, ea, eb = _engine()
    eng = "\n".join(ea + eb)
    old = _decls(L, INPUTS[0] - 1, INPUTS[1])
    used = [n for n in old if re.search(r"\b" + n + r"\b", eng)]
    V = _lines(V4)
    new = _decls(V)
    norm = lambda s: re.sub(r"group\s*=\s*G_\w+", "group = G", s)
    checked = 0
    for n in used:
        if n == "iUiMode":
            continue
        assert n in new and len(new[n]) == 1, n
        assert norm(new[n][0]) == norm(old[n][0]), n
        checked += 1
    assert checked == len(used) - 1 >= 45
    # the one derived selector: LIVE CLEAN -> the compact (display) path; never read by the state machine
    raw = "\n".join(V)
    assert re.search(r"^string iUiMode\s*=\s*iView == DM_LIVE \? UI_COMPACT : UI_DEBUG", raw, re.M)
    assert re.search(r'^string iView = input\.string\(DM_LIVE,', raw, re.M)
    sm = "\n".join(L[817:1257])          # 'if barstate.isconfirmed' state machine + F-06
    assert "compact" not in sm and "iUiMode" not in sm and "iDisplayMode" not in sm
    # default retest mode is still 5M CLOSE REJECTION
    assert re.search(r"^string iRetestMode = input\.string\(RT_REJ,", raw, re.M)


def _engine_names(ea, eb):
    names = set()
    for x in ea + eb:
        m = re.match(r"^(?:var\s+)?(?:[A-Za-z_][\w<>.]*\s+)?([A-Za-z_]\w*)\s*=(?!=)", x)
        if m and not x.startswith(" "):
            names.add(m.group(1))
        m2 = re.match(r"^\[([\w\s,]+)\]\s*=", x)
        if m2:
            names.update(s.strip() for s in m2.group(1).split(","))
    return names


def _display(V, eb):
    ib = _block_pos(V, eb)
    return V[ib + len(eb):]


def _code(lines):
    return [re.sub(r"'(?:[^'\\]|\\.)*'", "''", re.sub(r'"(?:[^"\\]|\\.)*"', '""', x)).split("//")[0] for x in lines]


def test_display_layer_is_read_only():
    _, ea, eb = _engine()
    V = _lines(V4)
    D = _code(_display(V, eb))
    code = "\n".join(D)
    eng = _engine_names(ea, eb)
    assert {"state", "setDir", "setTrig", "setZoneTop", "setInv", "setTp1", "setRtc", "resLevel", "supLevel", "majPH", "memLv", "resM"} <= eng
    assigned = set(re.findall(r"(?m)^\s*([A-Za-z_]\w*)\s*(?::=|\+=|-=|\*=|/=)", code))
    assert not (assigned & eng), assigned & eng
    # no UDT field writes and no mutation of engine arrays / objects from the display layer
    assert not re.search(r"\b\w+\.\w+\s*:=", code)
    arr = "majPH|majPL|minPH|minPL|memLv"
    assert not re.search(r"array\.(push|pop|shift|unshift|set|clear|remove|insert|sort|reverse|fill|concat)\(\s*(" + arr + r")\b", code)
    assert not re.search(r"\b(" + arr + r")\.(push|pop|shift|unshift|set|clear|remove|insert|sort|reverse|fill|concat)\(", code)
    assert "request." not in code and "lookahead" not in code
    assert not re.search(r"\[\s*-", code)
    # the engine block is not re-declared (no shadowing var of an engine name at top level)
    redecl = {m for m in re.findall(r"(?m)^(?:var\s+)?[A-Za-z_][\w<>.]*\s+([A-Za-z_]\w*)\s*=(?!=)", code)} & eng
    assert not redecl, redecl


def test_engine_events_only_assigned_by_the_engine():
    _, ea, eb = _engine()
    V = _lines(V4)
    events = ["evBuyArmed", "evSellArmed", "evBuyConf", "evSellConf", "evBuyMoved", "evSellMoved", "evBuyReady",
              "evSellReady", "evBuyHit", "evSellHit", "evBuyRtc", "evSellRtc", "evBuyInv", "evSellInv", "evExpired",
              "evBuyNotChased", "evSellNotChased", "evBuyRtcPlan", "evSellRtcPlan", "evBuyRtcNoPlan", "evSellRtcNoPlan"]
    D = "\n".join(_code(_display(V, eb)))
    for e in events:
        assert re.search(r"\b" + e + r"\b", "\n".join(eb)), e
        assert not re.search(r"(?m)^\s*" + e + r"\s*:=", D), e


def test_retained_display_blocks_and_channel_unchanged():
    L = _lines(V312)
    V = _lines(V4)
    for a, b in ((1941, 2092), (2217, 2338), (1259, 1363), (1630, 1655)):
        assert _block_pos(V, L[a - 1:b]) >= 0, (a, b)
    raw = "\n".join(V)
    assert 'input.bool(true,  "Show Structural Channel"' in raw


def test_live_ui_contract():
    raw = V4.read_bytes().decode("utf-8")
    for s in ("BREAKOUT TRIGGER", "RETEST ZONE", "WAIT FOR COMPLETED 5M REJECTION — DO NOT ENTER YET", "ZONE HIT",
              "NEXT 5M OPEN / LIVE MARKET", "DO NOT CHASE", "OLD SIGNAL", "TP1 REACHED — DO NOT CHASE",
              "SETUP INVALID", "NO TRADE — ", "POTENTIAL ", "BUY WATCH", "SELL WATCH", "MANUAL ESTIMATE — NOT BROKER DATA",
              "Research status: signal profitability not validated."):
        assert s in raw, s
    assert not re.search(r"\d+\s*%\s*(confidence|probability|win)", raw, re.I)
    titles = re.findall(r'alertcondition\([^,]+,\s*"([^"]+)"', raw)
    assert len(titles) == len(set(titles)) and {"BUY CONFIRMED", "SELL CONFIRMED", "SETUP INVALIDATED",
                                                 "BUY ZONE HIT — WAIT FOR 5M CLOSE", "SELL ZONE HIT — WAIT FOR 5M CLOSE"} <= set(titles)
    assert "strategy." not in raw
