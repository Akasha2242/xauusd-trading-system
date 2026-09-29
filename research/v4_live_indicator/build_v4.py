"""Assemble XAUUSD_5M_Structure_Zones_v4_LIVE.pine.txt from v3.1.2 + the v4 source parts.

ENGINE PARITY BY CONSTRUCTION
  * v3.1.2 lines 66-172  (constants, UDTs)                                  -> copied byte-for-byte
  * v3.1.2 lines 302-1257 (helpers, series, HTF, state, ENGINE, F-06 plan)   -> copied byte-for-byte
  * every v3.1.2 input referenced by those lines (except the UI selector iUiMode, now derived from
    the single "Display mode" input) is copied from v3.1.2 with ONLY `group = ...` replaced
  * display blocks marked //@@V312 a-b are copied from v3.1.2; DISPLAY_REPLACE lists the only
    changed display lines (logged in CHANGELOG.md)
Run:  python research/v4_live_indicator/build_v4.py
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = Path(__file__).resolve().parent / "src"
V312 = ROOT / "XAUUSD_5M_Structure_Zones_v3_1_2_CHANNEL_LIVE.pine.txt"
OUT = ROOT / "XAUUSD_5M_Structure_Zones_v4_LIVE.pine.txt"
V312_SHA256 = "e011eb1239ce06725317d26845422383530312316233717aa486e8b83777ba32"

ENGINE_A = (66, 172)
ENGINE_B = (302, 1257)
INPUT_SECTION = (173, 301)

# display-only lines of v3.1.2 that v4 changes when it re-uses a display block (1-based line numbers)
DISPLAY_REPLACE = {
    1368: "bool showHist = iView == DM_AUDIT or iHistMarkers   // [v4] historical markers: AUDIT, or on request in LIVE",
    1376: 'plot(iShowEma ? ema : na, "EMA20", color = color.new(#F7C948, 20), linewidth = 1)   // [v4] EMA off by default',
    1723: "if barstate.islast and not compact   // [v4] AUDIT / DEBUG dashboard",
    1727: '    table.cell(dash, 0, r, "XAUUSD 5M STRUCTURE ENGINE — v4 LIVE — AUDIT / DEBUG", text_color = C_TXT, text_size = ts, text_halign = text.align_center)',
}


def v312_lines():
    raw = V312.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == V312_SHA256, "v3.1.2 changed — refusing to build"
    return raw.decode("utf-8").replace("\r\n", "\n").split("\n")


def input_decls(L):
    """name -> list of source lines (declaration + continuation lines) from the v3.1.2 input section."""
    out = {}
    a, b = INPUT_SECTION
    i = a - 1
    while i < b:
        m = re.match(r"^\w+\s+(\w+)\s*=\s*input\.\w+\(", L[i])
        if m:
            j = i + 1
            while j < b and L[j].startswith("     ") and not re.match(r"^\w", L[j]):
                j += 1
            out[m.group(1)] = L[i:j]
            i = j
        else:
            i += 1
    return out


def expand(text, L, decls):
    res = []
    for line in text.split("\n"):
        m = re.match(r"^//@@V312 (\d+)-(\d+)$", line.strip())
        k = re.match(r"^//@@INPUT (\w+) (\w+)$", line.strip())
        if m:
            a, b = int(m.group(1)), int(m.group(2))
            for n in range(a, b + 1):
                res.append(DISPLAY_REPLACE.get(n, L[n - 1]))
        elif k:
            name, grp = k.group(1), k.group(2)
            src = decls[name]
            joined = "\n".join(src)
            new, cnt = re.subn(r"group\s*=\s*G_\w+", "group = " + grp, joined)
            assert cnt == 1, name
            res.extend(new.split("\n"))
        else:
            res.append(line)
    return "\n".join(res)


def build():
    L = v312_lines()
    decls = input_decls(L)
    header = (SRC / "00_header.pine").read_text(encoding="utf-8").rstrip("\n")
    inputs = expand((SRC / "10_inputs.pine").read_text(encoding="utf-8"), L, decls).rstrip("\n")
    display = expand((SRC / "30_display.pine").read_text(encoding="utf-8"), L, decls).rstrip("\n")
    parts = [header, "\n".join(L[ENGINE_A[0] - 1:ENGINE_A[1]]), inputs,
             "\n".join(L[ENGINE_B[0] - 1:ENGINE_B[1]]), display]
    body = "\n\n".join(parts) + "\n"
    assert "\t" not in body
    OUT.write_bytes(body.replace("\n", "\r\n").encode("utf-8"))
    print(f"wrote {OUT.name}: {body.count(chr(10))} lines, sha256 {hashlib.sha256(OUT.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    build()
