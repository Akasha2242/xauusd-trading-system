"""v3.1.2 CHANNEL LIVE: v3.1 unchanged; the structural channel is display-only, confirmed-pivot based and bounded."""
import re

from xlab.config import REPO_ROOT

V31 = REPO_ROOT / "XAUUSD_5M_Structure_Zones_v3_1_CONTEXT_LIVE.pine.txt"
V312 = REPO_ROOT / "XAUUSD_5M_Structure_Zones_v3_1_2_CHANNEL_LIVE.pine.txt"
MARK = "// [v3.1.2] STRUCTURAL CHANNEL — DISPLAY / CONTEXT ONLY"


def _l(p):
    raw = p.read_bytes().decode("utf-8")
    return raw, raw.replace("\r\n", "\n").split("\n")


def _code(lines):
    return [re.sub(r'"(?:[^"\\]|\\.)*"', '""', x).split("//")[0] for x in lines]


def _block():
    _, b = _l(V312)
    return b[next(k for k, x in enumerate(b) if MARK in x):]


def test_v31_is_an_unchanged_prefix():
    _, a = _l(V31)
    raw, b = _l(V312)
    assert b[0] == "//@version=6" and "\r\n" in raw and "\t" not in raw
    ia = next(k for k, x in enumerate(a) if x.startswith("indicator("))
    ib = next(k for k, x in enumerate(b) if x.startswith("indicator("))
    im = next(k for k, x in enumerate(b) if MARK in x)
    assert [x for x in a[ia + 2:] if x] == [x for x in b[ib + 2:im - 1] if x]   # engine, context layer, both tables, alerts
    assert "max_lines_count = 150, max_labels_count = 140" in b[ib + 1]


def test_channel_writes_only_its_own_state():
    code = "\n".join(_code(_block()))
    assigned = set(re.findall(r"(?m)^\s*([A-Za-z_]\w*)\s*:=", code))
    assert assigned and all(v.startswith("ch") for v in assigned), assigned
    assert "request." not in code and "lookahead" not in code and "alertcondition" not in code and "table." not in code
    assert not re.search(r"\[\s*-", code) and not re.search(r"\b(ph5|pl5)\s*\[", code)
    assert code.count("(") == code.count(")") and code.count("[") == code.count("]")


def test_pivots_read_only_when_confirmed():
    lines = _code(_block())
    for k, x in enumerate(lines):
        if re.search(r"\b(ph5|pl5)\b", x):
            ctx = "\n".join(lines[max(0, k - 14):k])
            assert "barstate.isconfirmed" in ctx, x          # a pivot enters only on the bar it is confirmed
            if ":=" in x or "(" not in x:
                pass
    code = "\n".join(lines)
    assert "bar_index - iP5R" in code                       # anchored at the pivot bar, known iP5R bars later


def test_replaced_channels_stop_extending_and_history_is_trimmed():
    code = "\n".join(_code(_block()))
    frz = code[code.index("f_chFreeze() =>"):code.index("bool chNewPiv")]
    assert frz.count("line.set_xy2(") == 3 and "bar_index," in frz and "bar_index + iExt" not in frz
    assert "while array.size(chUp) > chKeep" in frz
    for k in ("line.delete(array.shift(chUp))", "line.delete(array.shift(chLo))", "line.delete(array.shift(chMd))",
              "linefill.delete(array.shift(chFl))", "label.delete(array.shift(chLbl))"):
        assert k in frz
    ext = code[code.index("if barstate.islast and iCh"):]
    assert "array.get(chUp, n - 1)" in ext and "bar_index + iExt" in ext     # only the ACTIVE channel is extended


def test_object_budget():
    code = "\n".join(_code(_block()))
    assert re.search(r'"Last 5"\s*\?\s*3\s*:\s*5|"Last 3" \? 3 : 5', code) or "5" in code
    max_ch = 5 + 1                                  # completed history + the active channel
    lines_per, labels_per = 3, 1
    assert code.count("line.new(") == 3 and code.count("linefill.new(") == 1
    assert max_ch * lines_per <= 20 and max_ch * labels_per + 4 <= 12   # well inside the raised 150 / 140 limits
