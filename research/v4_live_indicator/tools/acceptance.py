"""v4 LIVE acceptance walk-through on real OANDA MID data (display semantics, not a backtest).

The research engine port (external_lab xlab.engine.core = the tested B0 engine = the v3.1.2 / v4 engine) is
stepped bar by bar. On every completed bar the v4 display rules (f_v4Status / f_v4Tag / execution reference /
TP1 / stale / chase — ported 1:1 from XAUUSD_5M_Structure_Zones_v4_LIVE.pine.txt, historical bars only) are
evaluated, UI invariants are checked on EVERY bar, and one example per acceptance case A-I is rendered.

Run (from the repo root):  external_lab/.venv/Scripts/python research/v4_live_indicator/tools/acceptance.py
Outputs: research/v4_live_indicator/test_results/acceptance.json, examples/case_*.png
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "external_lab"))

from xlab import pipeline                                  # noqa: E402
from xlab.config import EngineParams, LabConst, fmt_utc, load_config, parse_utc   # noqa: E402
from xlab.engine.constants import ST_BUY_ARMED, ST_BUY_RETEST, ST_RANGE, ST_SELL_ARMED, ST_SELL_RETEST  # noqa: E402
from xlab.engine.context import build_context              # noqa: E402
from xlab.engine.core import Engine, PivotStore            # noqa: E402
from xlab.research import frozen_semantics                 # noqa: E402

OUT = ROOT / "research" / "v4_live_indicator"
NA = float("nan")
STALE, CHASE_PCT, CHASE_ATR, END_SHOW = 12, 50.0, 1.0, 6
START, END = "2026-03-01T00:00:00Z", "2026-09-29T15:00:00Z"   # warm-up well beyond the 3-day convergence (research/36)
SHOW_FROM = parse_utc("2026-04-01T00:00:00Z")


def isna(x):
    return x is None or (isinstance(x, float) and math.isnan(x))


def f_rr(d, e, inv, tp):
    if isna(e) or isna(inv) or isna(tp):
        return NA
    risk = d * (e - inv)
    return d * (tp - e) / risk if risk > 0 else NA


def main():
    cfg = load_config()
    comp, sem = frozen_semantics()
    bars = pipeline.bars_from_cache(cfg, comp, parse_utc(START), parse_utc(END))
    ctx = build_context(bars, EngineParams(), LabConst(), sem, with_htf=False)
    pv = PivotStore(ctx.params.pivot_memory)
    e = Engine("B", ctx, pv)
    # display-layer state (ported from the v4 file)
    exec_ref = NA
    tp1hit = False
    end_txt, end_bar = "", None
    prev_setdir = 0
    rows = []
    for i in range(ctx.n):
        e.reset_events()
        pv.step(ctx, i)
        e.step(i)
        e.plan()
        d = e.setDir
        C, O, H, L = ctx.close[i], ctx.open[i], ctx.high[i], ctx.low[i]
        # uiEndTxt
        why = e.evResetWhy
        if e.evBuyInv or e.evSellInv:
            end_txt, end_bar = "INVALIDATED", i
        elif why and "NOT CHASED" in why:
            end_txt, end_bar = "MISSED — DO NOT CHASE", i
        elif why == "SETUP EXPIRED":
            end_txt, end_bar = "EXPIRED", i
        elif prev_setdir != 0 and d == 0:
            end_txt, end_bar = ("OUTCOME UNKNOWN (SAME BAR)" if "INTRABAR ORDER UNKNOWN" in e.lastEvent else
                                "FINAL TARGET REACHED" if "FINAL TARGET REACHED" in e.lastEvent else "SETUP ENDED"), i
        # uiTp1Hit (completed bars, after the RTC bar)
        if d == 0 or not e.setRtc:
            tp1hit = False
        elif i > e.setRtcBar and not isna(e.setTp1) and d * ((H if d == 1 else L) - e.setTp1) >= 0:
            tp1hit = True
        # v4Exec: the open of the first bar after the RTC bar
        if d == 0 or not e.setRtc:
            exec_ref = NA
        elif isna(exec_ref) and e.setRtcBar is not None and i > e.setRtcBar:
            exec_ref = O
        valid = d != 0 and e.setRtc and e.tradePlanValid
        pot = (e.setZoneTop + e.setZoneBot) / 2 if d != 0 and not e.setRtc else NA
        entry = (e.setRtcClose if isna(exec_ref) else exec_ref) if d != 0 and e.setRtc else NA
        ref = entry if e.setRtc else pot
        age = i - e.setRtcBar if d != 0 and e.setRtc and e.setRtcBar is not None else None
        prog = (d * (C - entry) / (d * (e.setTp1 - entry)) * 100) if valid and not isna(entry) and not isna(e.setTp1) and d * (e.setTp1 - entry) > 0 else NA
        ext = d * (C - entry) / ctx.atr[i] if valid and not isna(entry) and ctx.atr[i] > 0 else NA
        beyond = d != 0 and not isna(e.setInv) and d * (C - e.setInv) <= 0
        chase = valid and not tp1hit and ((not isna(prog) and prog >= CHASE_PCT) or (not isna(ext) and ext >= CHASE_ATR))
        old = valid and (age or 0) > STALE
        go = valid and not tp1hit and not beyond and not chase and not old
        side = "BUY" if d == 1 else "SELL" if d == -1 else ""
        # f_v4Status (historical bars: no live touch)
        if d == 0:
            if end_bar is not None and i - end_bar <= END_SHOW and end_txt:
                hd, ac = end_txt, "NO ACTIVE ENTRY — WAIT FOR THE NEXT SETUP"
            elif e.state == ST_BUY_ARMED:
                hd, ac = "BUY WATCH", "NOT AN ENTRY"
            elif e.state == ST_SELL_ARMED:
                hd, ac = "SELL WATCH", "NOT AN ENTRY"
            else:
                hd, ac = "WAIT", "NO ACTIVE ENTRY"
        elif e.setRtc:
            if not e.tradePlanValid:
                hd, ac = side + " — NO TRADE", "NO TRADE — " + e.planGap
            else:
                hd = side + " CONFIRMED"
                ac = ("TP1 REACHED — DO NOT CHASE" if tp1hit else "SETUP INVALID — PRICE AT / BEYOND SL — DO NOT ENTER" if beyond else
                      "DO NOT CHASE" if chase else "OLD SIGNAL — DO NOT CHASE" if old else
                      "ENTRY: NEXT 5M OPEN / LIVE MARKET" if isna(exec_ref) else "ENTRY REFERENCE (5M OPEN AFTER CONFIRMATION)")
        else:
            hd = side + " SETUP"
            ac = ("SETUP FAILING — DO NOT ENTER" if beyond else
                  "WAIT FOR COMPLETED 5M REJECTION — DO NOT ENTER YET" if e.setHit else
                  "DO NOT ENTER YET — wait for a zone touch + 5M close" if e.state in (ST_BUY_RETEST, ST_SELL_RETEST) else
                  "DO NOT ENTER YET — wait for price to return to the zone" if e.setMoved else
                  "DO NOT ENTER — price must first reach the move-away level, then return")
        warn = ((d == 0 and hd not in ("WAIT", "BUY WATCH", "SELL WATCH")) or (d != 0 and not e.setRtc) or
                (e.setRtc and not e.tradePlanValid) or (valid and not go))
        rows.append(dict(i=i, t=ctx.time[i], d=d, warn=warn, atr=ctx.atr[i], state=e.state, moved=e.setMoved, hit=e.setHit, rtc=e.setRtc, valid=valid,
                         trig=e.setTrig, zt=e.setZoneTop, zb=e.setZoneBot, sl=e.setInv, tp1=e.setTp1, tp2=e.setTp2, conf=e.setConfBar,
                         rtcbar=e.setRtcBar, rtcclose=e.setRtcClose, exec=exec_ref, pot=pot, r1=f_rr(d, ref, e.setInv, e.setTp1),
                         r2=f_rr(d, ref, e.setInv, e.setTp2), hd=hd, ac=ac, go=go, tp1hit=tp1hit, chase=chase, old=old,
                         buytrig=(e.resLevel + e.resBuf) if d == 0 and not isna(e.resLevel) else NA,
                         selltrig=(e.supLevel - e.supBuf) if d == 0 and not isna(e.supLevel) else NA,
                         evconf=e.evBuyConf or e.evSellConf, evhit=e.evBuyHit or e.evSellHit, evrtc=e.evBuyRtc or e.evSellRtc,
                         evinv=e.evBuyInv or e.evSellInv, C=C, O=O, H=H, L=L))
        prev_setdir = d
    return ctx, rows


def invariants(rows):
    bad = {k: 0 for k in ("confirmed_only_when_rtc_and_valid", "no_entry_wording_before_rtc", "tp1_hit_never_invites_entry",
                          "trigger_locked_for_setup", "potential_values_frozen", "exec_ref_is_next_open", "zone_hit_never_confirmed")}
    n = len(rows)
    for k, r in enumerate(rows):
        if ("CONFIRMED" in r["hd"] and "BREAKOUT" not in r["hd"]) != (r["d"] != 0 and r["rtc"] and r["valid"]):
            bad["confirmed_only_when_rtc_and_valid"] += 1
        if r["d"] != 0 and not r["rtc"] and ("ENTRY:" in r["ac"] or "ENTRY REFERENCE" in r["ac"] or r["go"]):
            bad["no_entry_wording_before_rtc"] += 1
        if r["tp1hit"] and (r["go"] or r["ac"].startswith("ENTRY")):
            bad["tp1_hit_never_invites_entry"] += 1
        if r["hit"] and not r["rtc"] and "CONFIRMED" in r["hd"]:
            bad["zone_hit_never_confirmed"] += 1
        if k > 0:
            p = rows[k - 1]
            same = r["d"] != 0 and p["d"] == r["d"] and p["conf"] == r["conf"]
            if same and (p["trig"] != r["trig"] or p["zt"] != r["zt"] or p["zb"] != r["zb"]):
                bad["trigger_locked_for_setup"] += 1
            if same and not r["rtc"] and not p["rtc"]:
                for f in ("pot", "sl", "tp1", "tp2", "r1", "r2"):
                    a, b = p[f], r[f]
                    if not ((isna(a) and isna(b)) or a == b):
                        bad["potential_values_frozen"] += 1
                        break
            if r["rtc"] and r["rtcbar"] is not None and r["i"] == r["rtcbar"] + 1 and r["exec"] != r["O"]:
                bad["exec_ref_is_next_open"] += 1
    return {"bars_checked": n, "violations": bad, "all_pass": all(v == 0 for v in bad.values())}


def pick_cases(rows):
    """First example of each acceptance case after SHOW_FROM (display-state based)."""
    cases = {}
    for k, r in enumerate(rows):
        if r["t"] < SHOW_FROM:
            continue
        c = None
        if r["d"] == 0 and r["hd"] == "WAIT" and not isna(r["buytrig"]) and not isna(r["selltrig"]):
            c = "A_idle"
        elif r["evconf"] and not r["moved"]:
            c = "B_breakout"
        elif r["d"] != 0 and r["moved"] and not r["hit"] and not r["rtc"] and r["state"] not in (ST_BUY_RETEST, ST_SELL_RETEST):
            c = "C_move_away"
        elif r["d"] != 0 and r["state"] in (ST_BUY_RETEST, ST_SELL_RETEST):
            c = "D_approaching_zone"
        elif r["evhit"] and not r["evrtc"]:
            c = "E_zone_hit"
        elif r["evrtc"] and r["valid"]:
            c = "F_confirmed"
        elif r["evinv"]:
            c = "G_invalidated"
        elif r["old"] or r["chase"]:
            c = "H_stale_or_chase"
        elif r["tp1hit"] and r["valid"]:
            c = "I_tp1_hit"
        if c and c not in cases:
            cases[c] = k
    return cases


def render(ctx, rows, cases):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    ex = OUT / "examples"
    ex.mkdir(parents=True, exist_ok=True)
    out = {}
    for name, k in sorted(cases.items()):
        r = rows[k]
        lo, hi = max(0, k - 60), min(len(rows), k + 12)
        fig, ax = plt.subplots(figsize=(11, 5.2), facecolor="#131722")
        ax.set_facecolor("#131722")
        for j in range(lo, hi):
            q = rows[j]
            col = "#089981" if q["C"] >= q["O"] else "#F23645"
            ax.plot([j, j], [q["L"], q["H"]], color=col, lw=0.8)
            ax.add_patch(Rectangle((j - 0.3, min(q["O"], q["C"])), 0.6, max(abs(q["C"] - q["O"]), 0.01), color=col))
        xr = hi + 2
        dc = "#089981" if r["d"] == 1 else "#F23645" if r["d"] == -1 else "#9598A1"
        lab = []
        if r["d"] == 0:
            for v, t, c in ((r["buytrig"], "BUY WATCH — breakout ABOVE", "#089981"), (r["selltrig"], "SELL WATCH — breakout BELOW", "#F23645")):
                if not isna(v):
                    ax.hlines(v, lo, xr, colors=c, linestyles="dashed", lw=1.4)
                    lab.append((v, f"{t} {v:.2f}", c))
        else:
            pre = not r["rtc"]
            ax.add_patch(Rectangle((r["conf"], r["zb"]), xr - r["conf"], r["zt"] - r["zb"], facecolor=dc, alpha=0.18,
                                   edgecolor="#F7A600" if (r["hit"] and pre) else dc, lw=1.5))
            ax.text(r["conf"] + 0.5, r["zb"] - 0.15 * r["atr"], f"{'BUY' if r['d'] == 1 else 'SELL'} RETEST ZONE {r['zb']:.2f} – {r['zt']:.2f}",
                    color=dc, fontsize=8, va="center")
            ax.hlines(r["trig"], r["conf"], xr, colors=dc, linestyles="dashed", lw=0.9, alpha=0.7)
            if pre:
                lab.append((r["trig"], f"BREAKOUT TRIGGER [locked] {r['trig']:.2f} (NOT an entry)", dc))
            pf = "POTENTIAL " if pre else ""
            for v, t, c, ls in ((r["sl"], pf + "SL", "#D1D4DC", ":" if pre else "-"), (r["tp1"], pf + "TP1", dc, ":" if pre else "-"),
                                (r["tp2"], pf + "TP2", dc, ":" if pre else "-")):
                if not isna(v):
                    ax.hlines(v, r["conf"], xr, colors=c, linestyles=ls, lw=1.2)
                    extra = f"  (1 : {r['r1']:.1f})" if t.endswith("TP1") and not isna(r["r1"]) else f"  (1 : {r['r2']:.1f})" if t.endswith("TP2") and not isna(r["r2"]) else ""
                    lab.append((v, f"{t} {v:.2f}{extra}", c))
            if r["rtc"]:
                ent = r["rtcclose"] if isna(r["exec"]) else r["exec"]
                ax.hlines(ent, r["rtcbar"], xr, colors="white", lw=1.6)
                lab.append((ent, ("ENTRY REF " if isna(r["exec"]) else "ENTRY ") + f"{ent:.2f}", "white"))
        # same rule as f_lplace in the Pine file: labels closer than 0.25 ATR are merged into one
        lab.sort(key=lambda z: z[0])
        groups = []
        for v, t, c in lab:
            if groups and v - groups[-1][0] < 0.25 * r["atr"]:
                groups[-1][1] = t + "   ·   " + groups[-1][1]
            else:
                groups.append([v, t, c])
        for v, t, c in groups:
            ax.text(xr + 0.5, v, t, color=c, fontsize=7.5, va="center")
        ax.axvline(k, color="#9598A1", lw=0.6, ls=":")
        warn = r["warn"]
        ax.text(0.01, 0.98, f"XAUUSD 5M · v4 LIVE    {fmt_utc(r['t'])} UTC\n{r['hd']}\n{r['ac']}", transform=ax.transAxes, va="top",
                fontsize=9.5, color="black" if warn else "white", family="monospace",
                bbox=dict(boxstyle="round", facecolor="#F7A600" if warn else dc, alpha=0.95))
        ax.set_xlim(lo - 1, xr + 30)
        ax.tick_params(colors="#9598A1")
        for s in ax.spines.values():
            s.set_color("#2A2E39")
        ax.set_title(f"Acceptance case {name.replace('_', ' ')} — illustrative render of v4 display rules on real OANDA MID data "
                     f"(research engine port; NOT a TradingView screenshot)", color="#D1D4DC", fontsize=8.5)
        fig.tight_layout()
        p = ex / f"case_{name}.png"
        fig.savefig(p, dpi=110, facecolor="#131722")
        plt.close(fig)
        out[name] = {"bar_utc": fmt_utc(r["t"]), "headline": r["hd"], "action": r["ac"], "file": str(p.relative_to(ROOT)).replace("\\", "/")}
    return out


if __name__ == "__main__":
    ctx, rows = main()
    inv = invariants(rows)
    cases = pick_cases(rows)
    ex = render(ctx, rows, cases)
    res = {"window": [START, END], "invariants": inv, "cases": ex,
           "missing_cases": sorted({"A_idle", "B_breakout", "C_move_away", "D_approaching_zone", "E_zone_hit", "F_confirmed",
                                    "G_invalidated", "H_stale_or_chase", "I_tp1_hit"} - set(ex))}
    (OUT / "test_results").mkdir(parents=True, exist_ok=True)
    (OUT / "test_results" / "acceptance.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(res, indent=1, default=str))
