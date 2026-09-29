"""Static regression checks for the next live indicator (research/41). No Pine compiler exists in this
environment, so these checks pin what CAN be verified statically:

* the A+E structure engine, its helpers and the F-06 trade-plan block are byte-identical to v2.2
  (which research/24-27 audited as equal to the PHASE2 A+E engine = the tested B0);
* every engine input keeps its default; the ONLY behaviour change is the retest-mode DEFAULT
  (TOUCH -> 5M CLOSE REJECTION), mandated by the failed T1 live-default clause (research/40);
* every other changed line lies in the header, the version labels or the display-only UI section;
* no strategy / order / broker code, the same request.* calls, balanced brackets, no tabs;
* the Pine source-of-truth research files are unchanged in git.
"""
import difflib
import re
import subprocess

import pytest

from xlab.config import REPO_ROOT

V22 = REPO_ROOT / "XAUUSD_5M_Structure_Zones_v2_2_RESEARCHED.pine.txt"
V23 = REPO_ROOT / "XAUUSD_5M_Structure_Zones_v2_3_LIVE.pine.txt"
V30 = REPO_ROOT / "XAUUSD_5M_Structure_Zones_v3_0_LIVE.pine.txt"
PROTECTED = ["XAUUSD_5M_Research_Strategy_v2_PHASE2.pine", "XAUUSD_5M_Research_Strategy_v2_3_DEEP_LAB.pine",
             "XAUUSD_5M_Structure_Zones_v2_2_RESEARCHED.pine.txt", "XAUUSD_5M_Research_Strategy_v1_1_FIXED.pine",
             "XAUUSD_5M_Structure_Zones_v2_1_CLEAN.pine.txt"]


def _lines(p):
    raw = p.read_bytes().decode("utf-8")
    return raw, raw.replace("\r\n", "\n").split("\n")


def _section(lines, start_marker, end_marker):
    a = next(i for i, l in enumerate(lines) if start_marker in l)
    b = next(i for i, l in enumerate(lines) if end_marker in l and i > a)
    return lines[a:b + 1]


def test_file_format():
    raw, lines = _lines(V23)
    assert lines[0] == "//@version=6"
    assert "\r\n" in raw and "\t" not in raw
    assert 'indicator("XAUUSD 5M Structure Zones v2.3 LIVE"' in raw


def test_v30_engine_and_inputs_identical_to_v23():
    """research/44: no variant validated -> v3.0 keeps the v2.3 engine; only header / labels / status text differ."""
    _, a = _lines(V23)
    raw, b = _lines(V30)
    assert raw.split("\n")[0].strip() == "//@version=6" and "\r\n" in raw and "\t" not in raw
    ind_a = next(i for i, l in enumerate(a) if l.startswith("indicator("))
    ind_b = next(i for i, l in enumerate(b) if l.startswith("indicator("))
    body_a, body_b = a[ind_a + 1:], b[ind_b + 1:]
    diff = [(x, y) for x, y in zip(body_a, body_b) if x != y]
    assert len(body_a) == len(body_b) and len(diff) == 4
    for x, y in diff:
        assert x.lstrip().startswith(("table.cell(dash", "f_row(dash")) and y.lstrip().startswith(("table.cell(dash", "f_row(dash"))


def test_engine_block_byte_identical_to_v22():
    _, a = _lines(V22)
    _, b = _lines(V23)
    for s, e in (("// [v2] A + E HELPERS", "// ENGINE - COMPLETED 5M BARS ONLY"),
                 ("// ENGINE - COMPLETED 5M BARS ONLY", "bool evSellRtcNoPlan"),
                 ("// SHARED PIVOT", "var array<MLvl> memLv") if any("// SHARED PIVOT" in l for l in a) else
                 ("var array<Pivot> majPH", "var array<MLvl> memLv")):
        assert _section(a, s, e) == _section(b, s, e), (s, e)


def test_only_the_retest_default_changes_among_engine_inputs():
    _, a = _lines(V22)
    _, b = _lines(V23)
    grp = re.compile(r"group = G_(STR|TRG|RZ|EZ|TGT|VOL)\b")
    ia = [l for l in a if "input." in l and grp.search(l)]
    ib = [l for l in b if "input." in l and grp.search(l)]
    ra = [l for l in ia if "iRetestMode" not in l]
    rb = [l for l in ib if "iRetestMode" not in l]
    assert ra == rb and len(ra) > 30
    rm = [l for l in ib if l.startswith("string iRetestMode")]
    assert len(rm) == 1 and "input.string(RT_REJ," in rm[0]
    assert any('const string RT_REJ ' in l and "DEFAULT" in l for l in b)
    assert any('const string RT_TOUCH ' in l and "REJECTED" in l for l in b)
    # the rule that uses the mode is unchanged: TOUCH confirms on the hit bar, otherwise a close rejection
    assert sum("else if iRetestMode == RT_TOUCH or rejClose" in l for l in b) == 1


def test_changed_lines_are_header_labels_or_display_only():
    _, a = _lines(V22)
    _, b = _lines(V23)
    ui_start_a = next(i for i, l in enumerate(a) if "[v2.1] USER-INTERFACE VALUES" in l)
    ind_a = next(i for i, l in enumerate(a) if l.startswith("indicator("))
    allowed_a = set(range(0, ind_a + 1)) | {i for i, l in enumerate(a) if "const string RT_" in l or "iRetestMode = input" in l
                                            or "tooltip = \"CLOSED-CANDLE REJECTION" in l} | set(range(ui_start_a, len(a)))
    sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        for i in range(i1, i2):
            assert i in allowed_a, ("changed v2.2 line outside allowed regions", i + 1, a[i])
        if tag == "insert":
            # an insertion must sit inside an allowed region (anchor = the v2.2 line before it)
            assert (i1 - 1) in allowed_a or i1 in allowed_a, ("insertion outside allowed regions", j1 + 1, b[j1])
        for j in range(j1, j2):
            s = b[j]
            assert not re.search(r"strategy\.|request\.|alertcondition\(|\bstate\s*:=|\bsetDir\s*:=|\bsetRtc\s*:=", s), s
            assert not re.search(r"(?i)win (probability|chance)|confidence\s*%|probability of", s), s


def test_no_strategy_or_broker_code_and_same_requests():
    raw_a, _ = _lines(V22)
    raw_b, _ = _lines(V23)
    code_b = _strip(raw_b.replace("\r\n", "\n"))            # code only (comments and string literals removed)
    assert "strategy(" not in code_b and "strategy." not in code_b
    assert not re.search(r"(?i)webhook|broker\.|order\.", code_b)
    for fn in ("request.security(", "request.security_lower_tf(", "request.seed("):
        assert raw_a.count(fn) == raw_b.count(fn), fn


def _strip(code):
    out = []
    for l in code.split("\n"):
        l = re.sub(r'"(?:[^"\\]|\\.)*"', '""', l)
        l = re.sub(r"'(?:[^'\\]|\\.)*'", "''", l)
        l = l.split("//")[0]
        out.append(l)
    return "\n".join(out)


def test_brackets_balanced_and_indentation():
    raw, lines = _lines(V23)
    code = _strip(raw.replace("\r\n", "\n"))
    for o, c in ("()", "[]"):
        assert code.count(o) == code.count(c), o
    for l in lines:
        ind = len(l) - len(l.lstrip(" "))
        if l.strip() and not l.lstrip().startswith("//"):
            assert ind % 4 == 0 or ind % 4 == 1, repr(l[:60])     # 4-space blocks; 5/9-space continuations


def test_new_display_identifiers_declared_before_use():
    _, b = _lines(V23)
    decl = next(i for i, l in enumerate(b) if l.startswith("int    uiHeldBars"))
    uses = [i for i, l in enumerate(b) if "uiHeldBars" in l and i != decl]
    fdef = next(i for i, l in enumerate(b) if l.startswith("f_uiStatus()"))
    assert decl < fdef and all(u > decl for u in uses)
    assert next(i for i, l in enumerate(b) if l.startswith("bool touchEntry")) < min(i for i, l in enumerate(b) if "if touchEntry" in l)


@pytest.mark.parametrize("name", PROTECTED)
def test_source_of_truth_files_unchanged(name):
    r = subprocess.run(["git", "diff", "--quiet", "HEAD", "--", name], cwd=REPO_ROOT)
    assert r.returncode == 0, f"{name} modified"
