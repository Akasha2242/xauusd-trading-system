"""research/50 v4 profitability cycle: gated stages.

  python -m xlab.v4 --stage baseline   S0: data + B0 reproduction (PARITY / DEV / VAL / W3 vs committed traces)
  python -m xlab.v4 --stage dev        S1: fit E on DEV (frozen), run 18 singles on DEV, DEV screen
  python -m xlab.v4 --stage val        S2: DEV survivors on VAL; PROMISING flags        (needs DEV committed)
  python -m xlab.v4 --stage combos     S3: K1 / K2 (at most two rounds)                (needs VAL committed)
  python -m xlab.v4 --stage decision   S4: research/23 §6 PROGRESS (z 3.0) + lock      (needs combos committed)
  python -m xlab.v4 --stage w3         S5: W3 once                                       (needs decision committed)
  python -m xlab.v4 --stage h          S6: pristine pre-2020 holdout once               (needs W3 PASS committed)

Nothing here changes the engine: candidates only decide whether a B0 signal is TAKEN (ledger sig_filter).
"""
from __future__ import annotations

import csv
import json
import math
import sys
from pathlib import Path

from .. import pipeline
from ..analysis import rules, stats
from ..cli import _tracked_and_clean
from ..config import Costs, LedgerOpts, fmt_utc, load_config, parse_utc, results_dir
from ..engine.constants import K_BASE
from ..ledger.ledger import Led, f_led, f_open, mk_rec, run_ledgers
from ..pine.ta import isna
from ..research import COST_SCEN, _windows, frozen_semantics, restate
from ..trace import trace
from . import model as emodel
from .channel import channel_series
from .features import ALL_SINGLES, FAMILY, SINGLES, features, signal_bars

Z_PASS = 3.0
BASE = Costs(0.50, 0.00)
H_START = "2016-01-04T00:00:00Z"
H_END = "2020-01-01T00:00:00Z"
H_WARM = "2015-11-01T00:00:00Z"
OUT = results_dir() / "v4"


def log(msg):
    import time
    print(time.strftime("%H:%M:%S"), msg, flush=True)


# ------------------------------------------------------------------------------------------ build
def build(cfg, start_utc=None, end_utc=None):
    from ..data import store
    comp, sem = frozen_semantics()
    a = parse_utc(start_utc or cfg["data"]["start_utc"])
    b = parse_utc(end_utc or cfg["data"]["end_utc"])
    bars = pipeline.bars_from_cache(cfg, comp, a, b)
    log(f"bars {len(bars.time)}; engine pass ...")
    ctx, tr = pipeline.engine_pass(bars, sem, with_htf=True, names=("B",))
    tr = tr["B"]
    m5 = store.load(cfg, "M5", a, b)
    assert m5["time"].astype("int64").tolist() == list(ctx.time), "spread frame misaligned"
    spr = (m5["ask_o"] - m5["bid_o"]).tolist()
    chan = channel_series(ctx)
    F = features(ctx, tr, chan=chan)
    log(f"signals {len(F)}")
    return ctx, tr, F, spr


def independent(ctx, tr, bars, costs=BASE):
    """Each signal's outcome as if the slot were free (identical exit rules to f_led). E training label."""
    lc = ctx.lab
    opts = LedgerOpts()
    out = {}
    for i in bars:
        d = 1 if tr.buyPlan[i] else -1
        tp1, tp2 = tr.setTp1[i], tr.setTp2[i]
        fT = tp1 if isna(tp2) else tp2
        if isna(fT) or not (d * (tr.setRtcClose[i] - tr.setInv[i]) + costs.spread > 0):
            continue
        l = Led("IND", K_BASE)
        f_open(l, d, tr.setInv[i], fT, mk_rec(ctx, tr, i, d))
        j = i + 1
        while l.phase != 0 and j < ctx.n:
            f_led(l, ctx, tr, j, False, False, costs, opts, lc)
            j += 1
        if l.recs:
            out[i] = l.recs[0]
    return out


def predicate(cid, comps, emod):
    preds = dict(SINGLES)
    if emod is not None:
        preds.update(emodel.predicates(emod))
    fs = [preds[c] for c in comps]
    return lambda f: all(p(f) for p in fs)


def run_cand(ctx, tr, F, w, pred, costs=BASE):
    flt = None if pred is None else (lambda i, d: pred(F[i]))
    return run_ledgers(ctx, {"B": tr}, w[0], w[1], costs, variants=("B0",), sig_filter=flt).ledgers["B0"]


# ------------------------------------------------------------------------------------------ metrics
def real_net(r, spr):
    if isna(r.net) or r.exitBar is None:
        return math.nan
    c = (spr[r.fillBar] + spr[r.exitBar]) / 2.0
    return r.gross - c / r.risk


def row(recs, spr, b0=None, sd_b=None):
    m = stats.metrics(recs, BASE)
    rs = stats.valid(recs)
    reals = [real_net(r, spr) for r in rs] if spr is not None else []
    reals = [x for x in reals if x == x]
    d = {k: getattr(m, k) for k in ("n", "buy_n", "sell_n", "gross_exp", "net_exp", "total_gross", "total_net", "net_pf",
                                    "gross_pf", "win_pct", "avg_win", "avg_loss", "max_dd", "se", "t_approx", "half1_exp",
                                    "half2_exp", "avg_cost", "net_075", "net_100_010", "breakeven_spread", "exp_wo_best5",
                                    "ambiguous", "buy_exp", "sell_exp", "buy_se", "sell_se")}
    d["net_real"] = sum(reals) / len(reals) if reals else math.nan
    d["real_spread_mean"] = (sum((spr[r.fillBar] + spr[r.exitBar]) / 2 for r in rs if r.exitBar is not None) / len(rs)) if (rs and spr is not None) else math.nan
    if b0 is not None:
        p = stats.paired(recs, b0, sd_b)
        d.update({"dR": p.dR, "dExp": p.dExp, "se_dR": p.se, "z_dR": p.z, "introduced": p.nI, "removed": p.nR,
                  "changed_common": p.nC, "dR_wo_best5": stats.dr_without_best5(p)})
    return d


def year_slices(recs):
    ys = {}
    for r in stats.valid(recs):
        y = fmt_utc(r.sigTime)[:4]
        ys.setdefault(y, []).append(r.net)
    return {y: {"n": len(v), "net_exp": sum(v) / len(v)} for y, v in sorted(ys.items())}


def dumps(o):
    return pipeline.dumps(o)


def need(files):
    for f in files:
        p = OUT / f
        if not p.exists() or not _tracked_and_clean(p):
            sys.exit(f"REFUSED: {f} must be written AND committed first (research/50 §8)")


def write(name, obj):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(dumps(obj))
    log(f"wrote results/v4/{name}")


def write_csv(name, rows_):
    keys = []
    for r in rows_:
        for k in r:
            if k not in keys:
                keys.append(k)
    with open(OUT / name, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        for r in rows_:
            w.writerow({k: (round(v, 6) if isinstance(v, float) and v == v and not math.isinf(v) else v) for k, v in r.items()})


# ------------------------------------------------------------------------------------------ stages
def stage_baseline(cfg):
    seg, W = _windows()
    ctx, tr, F, spr = build(cfg)
    pw = (parse_utc(cfg["parity"]["window_start_utc"]), parse_utc(cfg["parity"]["window_end_utc"]))
    rd = results_dir
    out = {"checks": {}, "metrics": {}}
    ref = json.loads((rd() / "parity" / "parity_reference.json").read_text())
    # parity month at the frozen chart data end (research/36)
    L = run_ledgers(ctx, {"B": tr}, pw[0], pw[1], BASE, variants=("B0",), data_end_ms=parse_utc(ref["data_end_utc"]))
    pm = stats.metrics(L.ledgers["B0"].recs, BASE)
    pc = {"n": pm.n, "net": round(pm.total_net, 3), "gross": round(pm.total_gross, 3)}
    out["checks"]["PARITY 109 / -4.680 / +0.237"] = pc == {"n": 109, "net": -4.68, "gross": 0.237}
    out["metrics"]["PARITY"] = pc
    ref = {"DEV": "DEV_B0.csv", "VAL": "VAL_B0.csv", "OOS": "OOS_B0.csv"}
    for k, f in ref.items():
        led = run_cand(ctx, tr, F, W[k], None)
        mine = [{kk: str(v) for kk, v in r.items()} for r in trace.rows(led.recs)]
        comm = trace.read_csv(rd() / "research" / "traces" / f)
        same = mine == [{kk: v for kk, v in r.items()} for r in comm]
        if not same:
            # tolerate only float string formatting differences
            def norm(rows_):
                return [{kk: (round(float(v), 4) if v not in ("",) and kk in ("level", "trigger", "zone_bot", "zone_top", "stop", "tp1", "tp2", "target", "fill_price", "exit_price", "risk", "gross_r", "net_r") else v) for kk, v in r.items()} for r in rows_]
            same = norm(mine) == norm(comm)
        m = stats.metrics(led.recs, BASE)
        out["metrics"][k] = {"n": m.n, "net_total": m.total_net, "gross_total": m.total_gross, "net_exp": m.net_exp,
                             "gross_exp": m.gross_exp, "net_pf": m.net_pf}
        out["checks"][f"{k} trace identical to committed {f}"] = same
        # independent outcomes equal the ledger outcome for every taken trade (label consistency)
        ind = independent(ctx, tr, [r.sigBar for r in led.recs])
        out["checks"][f"{k} independent outcome == ledger outcome"] = all(
            (isna(r.net) and (r.sigBar not in ind or isna(ind[r.sigBar].net))) or
            (r.sigBar in ind and abs(ind[r.sigBar].net - r.net) < 1e-12 and ind[r.sigBar].code == r.code) for r in led.recs)
    ok_all = all(out["checks"].values())
    out["baseline_ok"] = ok_all
    # spread distribution by year (descriptive)
    ys = {}
    for i, t in enumerate(ctx.time):
        ys.setdefault(fmt_utc(t)[:4], []).append(spr[i])
    out["spread_by_year"] = {y: {"median": sorted(v)[len(v) // 2], "p90": sorted(v)[int(0.9 * len(v))]} for y, v in ys.items()}
    write("S0_baseline.json", out)
    if not ok_all:
        sys.exit("BASELINE NOT REPRODUCED — debug before any candidate run")


def fit_e(ctx, tr, F, W):
    bars = [i for i in sorted(F) if W["DEV"][0] <= ctx.time[i] <= W["DEV"][1]]
    ind = independent(ctx, tr, bars)
    Xs, ys = [], []
    for i in bars:
        r = ind.get(i)
        if r is None or isna(r.net):
            continue
        Xs.append(emodel.raw_vector(F[i]))
        ys.append(r.net)
    return emodel.fit(Xs, ys)


def screen(dev_row, b0_row):
    c = {
        "N_DEV >= 200": dev_row["n"] >= 200,
        "dNetExp >= +0.03": dev_row["net_exp"] - b0_row["net_exp"] >= 0.03,
        "dGrossExp >= +0.03": dev_row["gross_exp"] - b0_row["gross_exp"] >= 0.03,
        "zDev >= 2.0": (dev_row["z_dR"] == dev_row["z_dR"]) and dev_row["z_dR"] >= 2.0,
    }
    return c, all(c.values())


def stage_dev(cfg):
    need(["S0_baseline.json"])
    if not json.loads((OUT / "S0_baseline.json").read_text())["baseline_ok"]:
        sys.exit("REFUSED: baseline not reproduced")
    seg, W = _windows()
    ctx, tr, F, spr = build(cfg)
    em = fit_e(ctx, tr, F, W)
    write("E_model.json", em)
    b0 = run_cand(ctx, tr, F, W["DEV"], None).recs
    sdb = stats.metrics(b0, BASE).sd
    res = {"B0": row(b0, spr)}
    rows_ = [{"variant": "B0", **res["B0"]}]
    for c in ALL_SINGLES:
        led = run_cand(ctx, tr, F, W["DEV"], predicate(c, [c], em))
        r = row(led.recs, spr, b0, sdb)
        chk, ok = screen(r, res["B0"])
        r.update({"filtered_signals": led.filtered, "skip_busy": led.skipBusy, "screen": chk, "dev_survivor": ok})
        res[c] = r
        rows_.append({"variant": c, **{k: v for k, v in r.items() if k != "screen"}})
        log(f"DEV {c}: n {r['n']} net {r['net_exp']:.4f} gross {r['gross_exp']:.4f} z {r['z_dR']:.2f} -> {'SURVIVE' if ok else 'drop'}")
    res["_survivors"] = [c for c in ALL_SINGLES if res[c]["dev_survivor"]]
    write("DEV.json", res)
    write_csv("DEV_metrics.csv", rows_)


def pooled(ctx, tr, F, W, comps, em):
    pr = predicate("x", comps, em) if comps else None
    return {k: run_cand(ctx, tr, F, W[k], pr).recs for k in ("DEV", "VAL")}


def stage_val(cfg):
    need(["DEV.json", "E_model.json"])
    dev = json.loads((OUT / "DEV.json").read_text())
    em = json.loads((OUT / "E_model.json").read_text())
    seg, W = _windows()
    ctx, tr, F, spr = build(cfg)
    b0 = run_cand(ctx, tr, F, W["VAL"], None).recs
    sdb = stats.metrics(b0, BASE).sd
    res = {"B0": row(b0, spr)}
    rows_ = [{"variant": "B0", **res["B0"]}]
    for c in dev["_survivors"]:
        led = run_cand(ctx, tr, F, W["VAL"], predicate(c, [c], em))
        r = row(led.recs, spr, b0, sdb)
        pc = {"dR_VAL > 0": r["dR"] > 0, "dNetExp_VAL >= +0.03": r["net_exp"] - res["B0"]["net_exp"] >= 0.03,
              "dGrossExp_VAL > 0": r["gross_exp"] - res["B0"]["gross_exp"] > 0, "N_VAL >= 80": r["n"] >= 80}
        r.update({"promising_checks": pc, "promising": all(pc.values())})
        res[c] = r
        rows_.append({"variant": c, **{k: v for k, v in r.items() if k != "promising_checks"}})
        log(f"VAL {c}: n {r['n']} net {r['net_exp']:.4f} gross {r['gross_exp']:.4f} dR {r['dR']:.1f} -> {'PROMISING' if r['promising'] else '-'}")
    res["_promising"] = [c for c in dev["_survivors"] if res[c]["promising"]]
    write("VAL.json", res)
    write_csv("VAL_metrics.csv", rows_)


def evaluate(ctx, tr, F, W, comps, em, b0s):
    R = pooled(ctx, tr, F, W, comps, em)
    dv = R["DEV"] + R["VAL"]
    bdv = b0s["DEV"] + b0s["VAL"]
    M = {k: stats.metrics(R[k], BASE) for k in R}
    M["DV"] = stats.metrics(dv, BASE)
    B = {k: stats.metrics(b0s[k], BASE) for k in b0s}
    B["DV"] = stats.metrics(bdv, BASE)
    P = {k: stats.paired(R[k], b0s[k], B[k].sd) for k in ("DEV", "VAL")}
    P["DV"] = stats.paired(dv, bdv, B["DV"].sd)
    d = rules.evaluate_candidate("+".join(comps), M["DEV"], M["VAL"], M["DV"], B["DEV"], B["VAL"], B["DV"],
                                 P["DEV"], P["VAL"], P["DV"], dv, bdv, z_pass=Z_PASS)
    return d, R, M, P


def stage_combos(cfg):
    need(["VAL.json"])
    dev = json.loads((OUT / "DEV.json").read_text())
    val = json.loads((OUT / "VAL.json").read_text())
    em = json.loads((OUT / "E_model.json").read_text())
    seg, W = _windows()
    prom = val["_promising"]
    out = {"promising": prom, "rounds": []}
    fams = {}
    ctx = tr = F = spr = None
    if prom:
        ctx, tr, F, spr = build(cfg)
        b0s = pooled(ctx, tr, F, W, [], em)
        for c in prom:
            if FAMILY[c] in "ABCD":
                recs = pooled(ctx, tr, F, W, [c], em)
                ne = stats.metrics(recs["DEV"] + recs["VAL"], BASE).net_exp
                if FAMILY[c] not in fams or ne > fams[FAMILY[c]][1]:
                    fams[FAMILY[c]] = (c, ne)
    out["best_per_family"] = {k: v[0] for k, v in fams.items()}
    if len(fams) < 2:
        out["K1"] = "not run: fewer than 2 of families A-D are PROMISING (research/50 §6.4)"
        write("combos.json", out)
        return
    k1 = sorted(v[0] for v in fams.values())
    d1, R1, M1, P1 = evaluate(ctx, tr, F, W, k1, em, b0s)
    out["rounds"].append({"id": "K1", "components": k1, "stage": d1.stage, "reject_reasons": d1.reject_reasons,
                          "rules": d1.rules, "DEV": row(R1["DEV"], spr, b0s["DEV"]), "VAL": row(R1["VAL"], spr, b0s["VAL"]),
                          "DV_net_exp": M1["DV"].net_exp})
    log(f"K1 {k1}: {d1.stage}")
    if d1.stage != "PROGRESS":
        if "E2" in prom:
            k2 = k1 + ["E2"]
            why = "K1 AND E2 (E PROMISING)"
        else:
            best = None
            for drop in k1:
                sub = [c for c in k1 if c != drop]
                if not sub:
                    continue
                ne = stats.metrics(run_cand(ctx, tr, F, W["DEV"], predicate("x", sub, em)).recs, BASE).net_exp
                if best is None or ne > best[1]:
                    best = (sub, ne)
            k2 = best[0]
            why = "leave-one-family-out subset of K1 with the highest DEV net expectancy (DEV-only choice)"
        if len(k2) >= 2:
            d2, R2, M2, P2 = evaluate(ctx, tr, F, W, k2, em, b0s)
            out["rounds"].append({"id": "K2", "components": k2, "why": why, "stage": d2.stage,
                                  "reject_reasons": d2.reject_reasons, "rules": d2.rules,
                                  "DEV": row(R2["DEV"], spr, b0s["DEV"]), "VAL": row(R2["VAL"], spr, b0s["VAL"]),
                                  "DV_net_exp": M2["DV"].net_exp})
            log(f"K2 {k2}: {d2.stage}")
    write("combos.json", out)


def stage_decision(cfg):
    need(["DEV.json", "VAL.json", "combos.json"])
    dev = json.loads((OUT / "DEV.json").read_text())
    em = json.loads((OUT / "E_model.json").read_text())
    comb = json.loads((OUT / "combos.json").read_text())
    seg, W = _windows()
    cands = {c: [c] for c in dev["_survivors"]}
    for r in comb.get("rounds", []):
        cands[r["id"]] = r["components"]
    dec = {}
    if cands:
        ctx, tr, F, spr = build(cfg)
        b0s = pooled(ctx, tr, F, W, [], em)
        for cid, comps in cands.items():
            d, R, M, P = evaluate(ctx, tr, F, W, comps, em, b0s)
            dec[cid] = {"components": comps, "stage": d.stage, "reject_reasons": d.reject_reasons, "rules": d.rules,
                        "notes": d.notes, "DV": row(R["DEV"] + R["VAL"], spr, b0s["DEV"] + b0s["VAL"]),
                        "DV_z": P["DV"].z}
            log(f"decision {cid}: {d.stage} {d.reject_reasons}")
    prog = [c for c in dec if dec[c]["stage"] == "PROGRESS"]
    out = {"z_pass": Z_PASS, "decisions": dec, "progress": prog}
    if prog:
        best = max(prog, key=lambda c: (dec[c]["DV"]["net_exp"], -len(dec[c]["components"])))
        write("lock.json", {"locked": best, "components": dec[best]["components"], "DV": dec[best]["DV"],
                            "note": "research/50 §6.6: locked before W3; committed before stage w3"})
        out["locked"] = best
    else:
        out["locked"] = None
        out["stop"] = "no PROGRESS candidate: STOP (research/50 §6.6). v3.1.2 stays live; H is not touched."
    write("decision.json", out)


def stage_w3(cfg):
    need(["decision.json"])
    if (OUT / "W3.json").exists():
        sys.exit("REFUSED: W3 already run once")
    dec = json.loads((OUT / "decision.json").read_text())
    em = json.loads((OUT / "E_model.json").read_text())
    seg, W = _windows()
    ctx, tr, F, spr = build(cfg)
    if dec["locked"]:
        need(["lock.json"])
        cid = dec["locked"]
        comps = dec["decisions"][cid]["components"]
        mode = "CONFIRMATION"
    else:
        val = json.loads((OUT / "VAL.json").read_text())
        dev = json.loads((OUT / "DEV.json").read_text())
        pool = val.get("_promising") or dev["_survivors"]
        if not pool:
            write("W3.json", {"run": False, "reason": "no DEV survivor: nothing to describe; W3 not used"})
            return
        # best = highest pooled DEV+VAL net expectancy (VAL only exists for DEV survivors)
        def dv(c):
            a, b = dev[c], val.get(c)
            return (a["total_net"] + b["total_net"]) / max(1, a["n"] + b["n"]) if b else a["net_exp"]
        cid = max(pool, key=dv)
        comps = [cid]
        mode = "DESCRIPTIVE ONLY (no locked candidate)"
    b0 = run_cand(ctx, tr, F, W["OOS"], None).recs
    led = run_cand(ctx, tr, F, W["OOS"], predicate(cid, comps, em))
    m = stats.metrics(led.recs, BASE)
    p = stats.paired(led.recs, b0)
    r = row(led.recs, spr, b0)
    chk = {">= 100 trades": m.n >= 100, "net exp >= 0": rules.ge(m.net_exp, 0), "net PF >= 1.0": rules.ge(m.net_pf, 1.0),
           "dR vs B0 >= 0": p.dR >= 0, "neither side < -0.10": rules.ge(m.buy_exp, -0.10) and rules.ge(m.sell_exp, -0.10),
           "net exp at 0.75 >= 0": rules.ge(m.net_075, 0)}
    allrecs = run_cand(ctx, tr, F, W["DEV"], predicate(cid, comps, em)).recs + \
        run_cand(ctx, tr, F, W["VAL"], predicate(cid, comps, em)).recs + led.recs
    ys = year_slices(allrecs)
    elig = {y: v for y, v in ys.items() if y in ("2020", "2021", "2022", "2023", "2024", "2025") and v["n"] >= 30}
    chk["year slices: net >= 0 in >= 4 of 6 (2020-2025, n >= 30)"] = sum(1 for v in elig.values() if v["net_exp"] >= 0) >= 4
    passed = all(chk.values()) if mode == "CONFIRMATION" else None
    write("W3.json", {"mode": mode, "candidate": cid, "components": comps, "metrics": r, "B0": row(b0, spr),
                      "checks": chk, "pass": passed, "year_slices": ys})


def stage_h(cfg):
    need(["W3.json", "lock.json"])
    w3 = json.loads((OUT / "W3.json").read_text())
    if w3.get("pass") is not True:
        sys.exit("REFUSED: H runs only after a W3 PASS (research/50 §6.7)")
    if (OUT / "H.json").exists():
        sys.exit("REFUSED: H already run once")
    lock = json.loads((OUT / "lock.json").read_text())
    em = json.loads((OUT / "E_model.json").read_text())
    ctx, tr, F, spr = build(cfg, H_WARM, H_END)
    w = (parse_utc(H_START), parse_utc(H_END) - 1)
    b0 = run_cand(ctx, tr, F, w, None).recs
    led = run_cand(ctx, tr, F, w, predicate(lock["locked"], lock["components"], em))
    m = stats.metrics(led.recs, BASE)
    p = stats.paired(led.recs, b0)
    chk = {">= 100 trades": m.n >= 100, "gross exp > 0": rules.ge(m.gross_exp, 1e-12), "net exp >= 0": rules.ge(m.net_exp, 0),
           "net PF >= 1.0": rules.ge(m.net_pf, 1.0), "dR vs B0 >= 0": p.dR >= 0,
           "neither side < -0.10": rules.ge(m.buy_exp, -0.10) and rules.ge(m.sell_exp, -0.10),
           "net exp at 0.75 >= 0": rules.ge(m.net_075, 0), "halves >= 0": m.half1_sum >= 0 and m.half2_sum >= 0}
    cls = ("INCONCLUSIVE" if m.n < 100 else
           "RESEARCH-VALIDATED ON A PRISTINE BACKWARD HOLDOUT, NOT FORWARD-VALIDATED" if all(chk.values()) else "REJECT")
    write("H.json", {"window": [H_START, H_END], "engine_warm_from": H_WARM, "candidate": lock["locked"],
                     "metrics": row(led.recs, spr, b0), "B0": row(b0, spr), "checks": chk, "classification": cls,
                     "year_slices": year_slices(led.recs)})


STAGES = {"baseline": stage_baseline, "dev": stage_dev, "val": stage_val, "combos": stage_combos,
          "decision": stage_decision, "w3": stage_w3, "h": stage_h}


def main(argv=None):
    argv = argv if argv is not None else sys.argv[1:]
    st = argv[argv.index("--stage") + 1]
    STAGES[st](load_config())
