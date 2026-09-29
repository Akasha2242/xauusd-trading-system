"""Pre-registered decision rules: research/23 §6 (with z threshold 2.6 from research/30 §0) and the
variant-specific clauses of research/30 §2-§7. Thresholds are constants copied from the documents;
they must never be edited after results are seen.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from ..pine.ta import isna
from .stats import Metrics, Paired, dr_without_best5, valid

Z_PASS = 2.6          # research/30 §0 (5 trade-changing variants)
MIN_DEVVAL_N = 300    # research/23 §3.5 / §6 rule 1
MIN_OOS_N = 100
T1_Z_FLOOR = -1.0     # research/30 §2


def _ok(x):
    return x is not None and not isna(x)


def ge(x, thr):
    return _ok(x) and x >= thr


def halves_delta(v_recs, b_recs):
    """Chronological halves of the candidate's DEV+VAL trades (trade-count halves, as f_stats),
    and ΔR vs B0 in the same two time spans (B0 trades assigned by signal bar)."""
    vb = valid(v_recs)
    bb = valid(b_recs)
    n = len(vb)
    if n < 2:
        return None
    h = n // 2
    split_bar = vb[h].sigBar
    v1 = sum(r.net for r in vb if r.sigBar < split_bar)
    v2 = sum(r.net for r in vb if r.sigBar >= split_bar)
    b1 = sum(r.net for r in bb if r.sigBar < split_bar)
    b2 = sum(r.net for r in bb if r.sigBar >= split_bar)
    return {"split_bar": split_bar, "v_half1": v1, "v_half2": v2, "dR_half1": v1 - b1, "dR_half2": v2 - b2}


def side_delta(v_recs, b_recs):
    vb = valid(v_recs)
    bb = valid(b_recs)
    out = {}
    for d, nm in ((1, "BUY"), (-1, "SELL")):
        vs = [r.net for r in vb if r.dir == d]
        bs = [r.net for r in bb if r.dir == d]
        out[nm] = {"v_n": len(vs), "b_n": len(bs), "dR": sum(vs) - sum(bs),
                   "v_exp": (sum(vs) / len(vs)) if vs else float("nan"),
                   "b_exp": (sum(bs) / len(bs)) if bs else float("nan")}
    return out


@dataclass
class Decision:
    variant: str
    stage: str                   # PROGRESS / HOLD / REJECT after DEV+VAL
    final: str = "HOLD"          # PASS / HOLD / REJECT after OOS
    rules: dict = field(default_factory=dict)
    reject_reasons: list = field(default_factory=list)
    notes: list = field(default_factory=list)
    oos: dict = field(default_factory=dict)
    t1_live_touch_allowed: bool | None = None


def evaluate_candidate(variant, m_dev: Metrics, m_val: Metrics, m_dv: Metrics, b_dev: Metrics, b_val: Metrics,
                       b_dv: Metrics, p_dev: Paired, p_val: Paired, p_dv: Paired, v_dv_recs, b_dv_recs,
                       z_pass: float = Z_PASS) -> Decision:
    R = {}
    R["1 trade count >= 300 (cand & B0, DEV+VAL)"] = m_dv.n >= MIN_DEVVAL_N and b_dv.n >= MIN_DEVVAL_N
    R["2 net exp >= +0.05 DEV+VAL, >= 0 DEV and VAL"] = ge(m_dv.net_exp, 0.05) and ge(m_dev.net_exp, 0) and ge(m_val.net_exp, 0)
    R["3 net PF >= 1.10 DEV+VAL"] = ge(m_dv.net_pf, 1.10)
    R[f"4 dR > 0 in DEV and VAL, z >= {z_pass} DEV+VAL"] = p_dev.dR > 0 and p_val.dR > 0 and ge(p_dv.z, z_pass)
    R["5 gross exp >= 2 x avg cost"] = _ok(m_dv.gross_exp) and _ok(m_dv.avg_cost) and m_dv.gross_exp >= 2 * m_dv.avg_cost
    R["6 cost stress (0.75 >= 0; 1.00+0.10 >= -0.02; breakeven spread >= 0.80)"] = (
        ge(m_dv.net_075, 0) and ge(m_dv.net_100_010, -0.02) and ge(m_dv.breakeven_spread, 0.80))
    R["7 DD <= 1.1 x B0 DD and total net >= 2 x DD"] = (m_dv.max_dd <= 1.1 * b_dv.max_dd and m_dv.total_net >= 2 * m_dv.max_dd)
    hv = halves_delta(v_dv_recs, b_dv_recs)
    R["8 halves net >= 0 and dR >= 0 in both halves"] = bool(hv) and hv["v_half1"] >= 0 and hv["v_half2"] >= 0 and hv["dR_half1"] >= 0 and hv["dR_half2"] >= 0
    dr5 = dr_without_best5(p_dv)
    R["9 exp w/o best 5 >= 0 and dR > 0 after removing 5 largest positive diffs"] = ge(m_dv.exp_wo_best5, 0) and dr5 > 0
    sd = side_delta(v_dv_recs, b_dv_recs)
    n = max(m_dv.n, 1)
    side_ok = ge(m_dv.buy_exp, -0.05) and ge(m_dv.sell_exp, -0.05) and m_dv.buy_n >= 0.3 * n and m_dv.sell_n >= 0.3 * n
    worse_ok = True
    for nm, se_b in (("BUY", b_dv.buy_se), ("SELL", b_dv.sell_se)):
        s = sd[nm]
        if s["dR"] < 0:
            dexp = s["v_exp"] - s["b_exp"]
            if not (_ok(dexp) and _ok(se_b) and -dexp < se_b):
                worse_ok = False
    R["10 BUY/SELL stability"] = side_ok and worse_ok
    R["11 pessimistic (AMBIG = stop) net exp >= 0"] = ge(m_dv.net_exp, 0)
    R["12 fill-model sensitivity"] = None   # N/A: see research/40 (primary ledger already M1-ordered)

    rej = []
    if p_dv.dR < 0:
        rej.append("dR vs B0 < 0 in DEV+VAL")
    if not (_ok(m_dv.gross_exp) and m_dv.gross_exp > 0):
        rej.append("gross expectancy <= 0 in DEV+VAL")
    if p_dv.dR > 0 and dr5 <= 0:
        rej.append("improvement disappears after removing its 5 largest positive per-trade differences")
    for a, b, se_b in (("BUY", "SELL", b_dv.sell_se), ("SELL", "BUY", b_dv.buy_se)):
        if p_dv.dR > 0 and sd[a]["dR"] > 0 and sd[b]["dR"] < 0:
            dexp = sd[b]["v_exp"] - sd[b]["b_exp"]
            if _ok(dexp) and _ok(se_b) and -dexp > se_b:
                rej.append(f"improvement confined to {a} while {b} worsens by more than 1 SE")

    notes = []
    if variant == "T3":
        R["T3 net exp at 1.00+0.10 improves vs B0"] = _ok(m_dv.net_100_010) and _ok(b_dv.net_100_010) and m_dv.net_100_010 > b_dv.net_100_010
        R["T3 no side worse by more than 1 SE"] = worse_ok
    t1_allowed = None
    if variant == "T1":
        t1_allowed = (p_dev.dR >= 0 and p_val.dR >= 0 and _ok(p_dv.z) and p_dv.z > T1_Z_FLOOR
                      and _ok(m_dv.net_075) and _ok(b_dv.net_075) and m_dv.net_075 >= b_dv.net_075)
        notes.append("research/30 §2: TOUCH may remain the live default only if dR(T1-B0) >= 0 in DEV and VAL, "
                     "z > -1.0 and net exp at spread 0.75 is not worse than B0; otherwise revert to 5M close rejection.")

    progress_rules = [v for v in R.values() if v is not None]
    if rej:
        stage = "REJECT"
    elif all(progress_rules):
        stage = "PROGRESS"
    else:
        stage = "HOLD"
    if m_dv.n < MIN_DEVVAL_N or b_dv.n < MIN_DEVVAL_N:
        notes.append("insufficient trade count -> HOLD unless a REJECT condition applies")
    d = Decision(variant=variant, stage=stage, final=("REJECT" if stage == "REJECT" else "HOLD"), rules=R,
                 reject_reasons=rej, notes=notes, t1_live_touch_allowed=t1_allowed)
    d.notes.append(f"halves: {hv}")
    d.notes.append(f"sides: {sd}")
    d.notes.append(f"dR without best-5 positive diffs (introduced/common): {dr5:.3f}")
    return d


def confirm_oos(d: Decision, m_oos: Metrics, p_oos: Paired):
    """research/23 §6 OOS confirmation (run once, after the written DEV+VAL decision)."""
    chk = {
        ">= 100 trades": m_oos.n >= MIN_OOS_N,
        "net exp >= 0": ge(m_oos.net_exp, 0),
        "net PF >= 1.0": ge(m_oos.net_pf, 1.0),
        "dR vs B0 >= 0": p_oos is None or p_oos.dR >= 0,
        "neither side < -0.10": ge(m_oos.buy_exp, -0.10) and ge(m_oos.sell_exp, -0.10),
        "net exp at spread 0.75 >= 0": ge(m_oos.net_075, 0),
    }
    d.oos = chk
    if d.stage == "PROGRESS":
        d.final = "PASS" if all(chk.values()) else "REJECT"
    return d


def absolute_checks(m: Metrics) -> dict:
    """The absolute research/23 §6 conditions applied to ONE segment alone (DEV or VAL). Descriptive:
    reported so DEV and VAL can be read independently; the registered decision is evaluate_candidate /
    evaluate_b0, whose DEV-and-VAL clauses (rules 2 and 4) are checked per segment there."""
    n = max(m.n, 1)
    return {"trades": m.n, "net_exp >= 0": ge(m.net_exp, 0), "net_exp >= +0.05": ge(m.net_exp, 0.05),
            "net PF >= 1.10": ge(m.net_pf, 1.10), "gross_exp > 0": ge(m.gross_exp, 1e-12),
            "gross >= 2 x cost": _ok(m.gross_exp) and _ok(m.avg_cost) and m.gross_exp >= 2 * m.avg_cost,
            "cost stress (0.75 >= 0, 1.00+0.10 >= -0.02, BE >= 0.80)": ge(m.net_075, 0) and ge(m.net_100_010, -0.02) and ge(m.breakeven_spread, 0.80),
            "total net >= 2 x DD": m.total_net >= 2 * m.max_dd,
            "halves >= 0": m.half1_sum >= 0 and m.half2_sum >= 0, "exp w/o best 5 >= 0": ge(m.exp_wo_best5, 0),
            "sides >= -0.05 and >= 30 %": ge(m.buy_exp, -0.05) and ge(m.sell_exp, -0.05) and m.buy_n >= 0.3 * n and m.sell_n >= 0.3 * n}


def evaluate_b0(m_dev: Metrics, m_val: Metrics, m_dv: Metrics, b_dv_recs) -> Decision:
    """B0 has no registered pass/fail (research/30 §1). Its status as a stand-alone strategy is read
    from the ABSOLUTE rules of research/23 §6 (1, 2, 3, 5, 6, 7b, 8a, 9a, 10 side-level, 11) and the
    CONTROL clause (gross expectancy <= 0 over DEV+VAL -> no gross edge). Relative rules are N/A."""
    R = {}
    R["1 trade count >= 300"] = m_dv.n >= MIN_DEVVAL_N
    R["2 net exp >= +0.05 DEV+VAL, >= 0 DEV and VAL"] = ge(m_dv.net_exp, 0.05) and ge(m_dev.net_exp, 0) and ge(m_val.net_exp, 0)
    R["3 net PF >= 1.10"] = ge(m_dv.net_pf, 1.10)
    R["5 gross exp >= 2 x avg cost"] = _ok(m_dv.gross_exp) and m_dv.gross_exp >= 2 * m_dv.avg_cost
    R["6 cost stress"] = ge(m_dv.net_075, 0) and ge(m_dv.net_100_010, -0.02) and ge(m_dv.breakeven_spread, 0.80)
    R["7b total net >= 2 x DD"] = m_dv.total_net >= 2 * m_dv.max_dd
    R["8a halves net >= 0"] = m_dv.half1_sum >= 0 and m_dv.half2_sum >= 0
    R["9a exp w/o best 5 >= 0"] = ge(m_dv.exp_wo_best5, 0)
    n = max(m_dv.n, 1)
    R["10 sides >= -0.05 and >= 30 %"] = ge(m_dv.buy_exp, -0.05) and ge(m_dv.sell_exp, -0.05) and m_dv.buy_n >= 0.3 * n and m_dv.sell_n >= 0.3 * n
    R["11 pessimistic net exp >= 0"] = ge(m_dv.net_exp, 0)
    rej = []
    if not (_ok(m_dv.gross_exp) and m_dv.gross_exp > 0):
        rej.append("CONTROL clause: gross expectancy <= 0 over DEV+VAL -> the base logic has no gross edge")
    stage = "REJECT" if rej else ("PROGRESS" if all(R.values()) else "HOLD")
    return Decision(variant="B0", stage=stage, final=("REJECT" if stage == "REJECT" else "HOLD"), rules=R,
                    reject_reasons=rej,
                    notes=["B0 is the reference; its PASS/HOLD/REJECT refers to B0 as a stand-alone strategy under "
                           "the absolute research/23 §6 rules (relative rules N/A)."])
