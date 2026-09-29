"""research/43 next-generation tests: H1 (no-plan lock release) and S1 / S2 (liquidity-sweep reversal).

Stages mirror the frozen protocol: dev -> val -> decision (committed) -> oos (once). Engine, costs, feed,
semantics and segments are the frozen ones (research/35-40).
"""
from __future__ import annotations

import json
import math

from . import pipeline
from .analysis import rules, stats
from .config import Costs, fmt_utc, parse_utc, results_dir
from .engine.constants import EX_AMBIG, EX_GAPSTOP, EX_STOP, EX_TARGET, EX_TIME, SRC_PIV
from .engine.core import PivotStore, f_orderAdvFav
from .ledger.ledger import TRec, run_ledgers
from .research import COST_SCEN, _windows, frozen_semantics, restate

NA = float("nan")
Z_PASS = 2.8
MAX_HOLD = 288
BUF = 0.50                 # engine trigger buffer (USD)
TGT_AGE = 288
ENGINE_VARIANTS = {"B0": None, "H1a": "reset", "H1b": "expiry"}
SWEEP_VARIANTS = ["S1-STR", "S1-2R", "S2-STR", "S2-2R"]


# ------------------------------------------------------------------------------------------ sweeps
def _nearest_opposite(arr, px, d, i):
    """Nearest intact confirmed major pivot beyond px on the target side (engine fresh-target rule)."""
    best = NA
    for p in arr:
        if p.brokenBar is None and (i - p.bar) <= TGT_AGE and p.confBar < i:
            ok = p.price < px if d == -1 else p.price > px
            if ok and (math.isnan(best) or (p.price > best if d == -1 else p.price < best)):
                best = p.price
    return best


def sweep_signals(ctx):
    """-> {variant: {bar: (dir, stop, target, level_src)}} for S1 / S2 x STR / 2R."""
    pv = PivotStore(ctx.params.pivot_memory)
    used_piv = set()
    used_cal = set()
    out = {v: {} for v in SWEEP_VARIANTS}
    for i in range(ctx.n):
        pv.step(ctx, i)
        h, l, c = ctx.high[i], ctx.low[i], ctx.close[i]
        cand = {}
        # S1: intact confirmed major pivots, each swept once
        bear = [p for p in pv._intact[id(pv.majPH)] if p.confBar < i and i - p.bar <= TGT_AGE and (p.bar, p.kind) not in used_piv
                and h > p.price and c < p.price]
        bull = [p for p in pv._intact[id(pv.majPL)] if p.confBar < i and i - p.bar <= TGT_AGE and (p.bar, p.kind) not in used_piv
                and l < p.price and c > p.price]
        if bear and not bull:
            used_piv.update((p.bar, p.kind) for p in bear)
            cand["S1"] = (-1, max(p.price for p in bear))
        elif bull and not bear:
            used_piv.update((p.bar, p.kind) for p in bull)
            cand["S1"] = (1, min(p.price for p in bull))
        # S2: PDH / PDL / Asian high / low, each value swept once
        hs = [x for x in (ctx.pdH[i], ctx.asHv[i]) if not math.isnan(x) and ("H", x) not in used_cal and h > x and c < x]
        ls = [x for x in (ctx.pdL[i], ctx.asLv[i]) if not math.isnan(x) and ("L", x) not in used_cal and l < x and c > x]
        if hs and not ls:
            used_cal.update(("H", x) for x in hs)
            cand["S2"] = (-1, max(hs))
        elif ls and not hs:
            used_cal.update(("L", x) for x in ls)
            cand["S2"] = (1, min(ls))
        for fam, (d, lvl) in cand.items():
            stop = h + BUF if d == -1 else l - BUF
            rr = d * (c - stop)
            if not rr > 0:
                continue
            out[fam + "-2R"][i] = (d, stop, c + d * 2 * rr)
            t = _nearest_opposite(pv.majPL if d == -1 else pv.majPH, c, d, i)
            if not math.isnan(t) and d * (t - c) >= rr:
                out[fam + "-STR"][i] = (d, stop, t)
    return out


def run_fixed(ctx, sig, w0, w1, costs):
    """One-trade-at-a-time ledger for fixed stop / target signals (same fills and costs as f_led)."""
    import bisect
    recs = []
    phase, d, stop, tgt, entry, risk, eb, rec = 0, 0, NA, NA, NA, NA, None, None
    pend = 0
    T = ctx.time
    for i in range(bisect.bisect_left(T, w0), ctx.n):
        op, hi, lo = ctx.open[i], ctx.high[i], ctx.low[i]
        code, px = 0, NA
        if phase == 3:
            code, px = pend, op
        if phase == 1:
            entry, eb, phase = op, i, 2
            risk = d * (entry - stop)
            rec.fillTime, rec.fillPx, rec.fillBar = T[i], op, i
            if risk <= 0:
                code, px = EX_GAPSTOP, op
        if phase == 2 and code == 0:
            fav, adv = (hi, lo) if d == 1 else (lo, hi)
            sh, th = d * (adv - stop) <= 0, d * (fav - tgt) >= 0
            obs, obt = d * (op - stop) <= 0, d * (op - tgt) >= 0
            if sh and th:
                o = 1 if obs else -1 if obt else (f_orderAdvFav(*ctx.ltf(i), d, stop, tgt) if ctx.m1_count[i] > 1 else 0)
                code, px = (EX_STOP, op if obs else stop) if o == 1 else (EX_TARGET, op if obt else tgt) if o == -1 else (EX_AMBIG, stop)
            elif sh:
                code, px = EX_STOP, op if obs else stop
            elif th:
                code, px = EX_TARGET, op if obt else tgt
            elif i - eb >= MAX_HOLD - 1:
                pend, phase = EX_TIME, 3
        if code:
            rec.code, rec.exitBar, rec.exitPx, rec.exitTime = code, i, px, T[i]
            if code != EX_GAPSTOP and risk > 0:
                rec.gross = d * (px - entry) / risk
                rec.net = rec.gross - (costs.spread + costs.slippage * (1 if code == EX_TARGET else 2)) / risk
                rec.risk = risk
            recs.append(rec)
            phase, rec = 0, None
        if phase == 0 and i in sig and w0 <= T[i] <= w1:
            dd, st, tg = sig[i]
            phase, d, stop, tgt = 1, dd, st, tg
            rec = TRec(key=i * 2 + (1 if dd == 1 else 0), sigBar=i, sigTime=T[i], dir=dd, src=SRC_PIV, sess=0, rng=NA,
                       body=NA, loc=NA, beyond=NA, gap=False, cr=NA, vrB=NA, vrS=NA, h1=0, m15=0, s5=0, stop=st, target=tg,
                       tp1=tg, tp2=NA, level=NA, trig=NA, zTop=NA, zBot=NA, entrySigBar=i)
    return recs


# ------------------------------------------------------------------------------------------ runner
def build(cfg, log=print):
    comp, sem = frozen_semantics()
    bars = pipeline.bars_from_cache(cfg, comp, parse_utc(cfg["data"]["start_utc"]), parse_utc(cfg["data"]["end_utc"]))
    ctx, tr = pipeline.engine_pass(bars, sem, with_htf=False, names=("B", "Ha", "Hb"), h1={"Ha": "reset", "Hb": "expiry"}, progress=lambda i, n: log(f"engine {i}/{n}"))
    log("sweeps")
    sw = sweep_signals(ctx)
    return ctx, tr, sw


def segment(ctx, tr, sw, w, costs):
    out = {}
    for v, eng in (("B0", "B"), ("H1a", "Ha"), ("H1b", "Hb")):
        out[v] = run_ledgers(ctx, {"B": tr[eng]}, w[0], w[1], costs, variants=("B0",)).ledgers["B0"].recs
    for v in SWEEP_VARIANTS:
        out[v] = run_fixed(ctx, sw[v], w[0], w[1], costs)
    return out


def summarize(recs_by_v, costs):
    m = {v: stats.metrics(r, costs) for v, r in recs_by_v.items()}
    p = {v: stats.paired(recs_by_v[v], recs_by_v["B0"], m["B0"].sd).dict() for v in ("H1a", "H1b")}
    cs = {}
    for nm, sp, sl in COST_SCEN:
        cs[nm] = {v: stats.metrics(restate(r, sp, sl), Costs(sp, sl)).net_exp for v, r in recs_by_v.items()}
    return m, p, cs


def _row(m):
    return {k: getattr(m, k) for k in ("n", "net_exp", "gross_exp", "total_net", "net_pf", "max_dd", "win_pct", "buy_n",
                                       "sell_n", "buy_exp", "sell_exp", "half1_exp", "half2_exp", "net_075", "net_100_010",
                                       "breakeven_spread", "avg_cost", "se")}


def run(cfg, stage, log=print):
    seg, W = _windows()
    costs = Costs(cfg["costs"]["spread"], cfg["costs"]["slippage"])
    out = results_dir() / "nextgen"
    out.mkdir(parents=True, exist_ok=True)
    ctx, tr, sw = build(cfg, log)
    if stage in ("dev", "val"):
        k = stage.upper()
        R = segment(ctx, tr, sw, W[k], costs)
        m, p, cs = summarize(R, costs)
        (out / f"{k}.json").write_text(pipeline.dumps({"metrics": {v: _row(x) for v, x in m.items()}, "paired_vs_B0": p,
                                                       "cost_net_exp": cs}))
        return m, p
    if stage == "decision":
        segs = {k: segment(ctx, tr, sw, W[k], costs) for k in ("DEV", "VAL")}
        for k in segs:   # must equal the committed stage outputs
            m, p, cs = summarize(segs[k], costs)
            cur = json.loads(pipeline.dumps({"metrics": {v: _row(x) for v, x in m.items()}, "paired_vs_B0": p, "cost_net_exp": cs}))
            if cur != json.loads((out / f"{k}.json").read_text()):
                raise SystemExit(f"REFUSED: re-derived {k} differs from committed nextgen/{k}.json")
        dv = {v: segs["DEV"][v] + segs["VAL"][v] for v in segs["DEV"]}
        M = {k: {v: stats.metrics(r, costs) for v, r in segs[k].items()} for k in segs}
        M["DEVVAL"] = {v: stats.metrics(r, costs) for v, r in dv.items()}
        sd = {k: M[k]["B0"].sd for k in M}
        P = {k: {v: stats.paired(segs[k][v], segs[k]["B0"], sd[k]) for v in ("H1a", "H1b")} for k in segs}
        P["DEVVAL"] = {v: stats.paired(dv[v], dv["B0"], sd["DEVVAL"]) for v in ("H1a", "H1b")}
        dec = {}
        for v in ("H1a", "H1b"):
            d = rules.evaluate_candidate(v, M["DEV"][v], M["VAL"][v], M["DEVVAL"][v], M["DEV"]["B0"], M["VAL"]["B0"],
                                         M["DEVVAL"]["B0"], P["DEV"][v], P["VAL"][v], P["DEVVAL"][v], dv[v], dv["B0"],
                                         z_pass=Z_PASS)
            live = (P["DEV"][v].dR >= 0 and P["VAL"][v].dR >= 0 and P["DEVVAL"][v].z > -1.0
                    and M["DEVVAL"][v].net_075 >= M["DEVVAL"]["B0"].net_075)
            dec[v] = {"stage": d.stage, "reject_reasons": d.reject_reasons, "rules": d.rules, "live_adoption_clause": live}
        for v in SWEEP_VARIANTS:
            d = rules.evaluate_b0(M["DEV"][v], M["VAL"][v], M["DEVVAL"][v], dv[v])
            dec[v] = {"stage": d.stage, "reject_reasons": d.reject_reasons, "rules": d.rules,
                      "promising": M["DEV"][v].net_exp > 0 and M["VAL"][v].net_exp > 0}
        prom = [v for v in dec if dec[v].get("promising") or (v.startswith("H1") and M["DEV"][v].net_exp > 0 and M["VAL"][v].net_exp > 0)]
        prog = [v for v in dec if dec[v]["stage"] == "PROGRESS"]
        sel = max(prog, key=lambda v: M["DEVVAL"][v].net_exp) if prog else None
        h1_live = "H1a" if dec["H1a"]["live_adoption_clause"] else ("H1b" if dec["H1b"]["live_adoption_clause"] else None)
        res = {"meta": {"z_pass": Z_PASS, "segments": seg}, "decisions": dec, "promising": prom,
               "combination_round": "run" if len(prom) >= 2 else "not run (< 2 promising variants)",
               "progress": prog, "selected_for_oos_confirmation": sel, "live_engine_h1": h1_live,
               "devval_metrics": {v: _row(x) for v, x in M["DEVVAL"].items()},
               "devval_paired": {v: P["DEVVAL"][v].dict() for v in ("H1a", "H1b")}}
        (out / "decision.json").write_text(pipeline.dumps(res))
        return res
    R = segment(ctx, tr, sw, W["OOS"], costs)
    m, p, cs = summarize(R, costs)
    dec = json.loads((out / "decision.json").read_text())
    final = {}
    for v in R:
        if v == "B0":
            continue
        d = rules.Decision(variant=v, stage=dec["decisions"][v]["stage"],
                           final="REJECT" if dec["decisions"][v]["stage"] == "REJECT" else "HOLD")
        rules.confirm_oos(d, m[v], stats.paired(R[v], R["B0"], m["B0"].sd) if v.startswith("H1") else None)
        final[v] = {"devval_stage": d.stage, "final": d.final, "oos_checks": d.oos}
    (out / "OOS.json").write_text(pipeline.dumps({"metrics": {v: _row(x) for v, x in m.items()}, "paired_vs_B0": p,
                                                  "cost_net_exp": cs, "final": final}))
    return final
