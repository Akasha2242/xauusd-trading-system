"""Cycle 6 charts + EXPERIMENT_LOG.csv from the committed machine-readable results."""
import csv
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from ..config import REPO_ROOT, results_dir

R = results_dir() / "cycle6"
DST = REPO_ROOT / "research" / "cycle6"


def charts():
    c = json.loads((R / "stage2_cost_to_risk.json").read_text())
    s1 = json.loads((R / "step1_dev_baselines.json").read_text())
    r2 = json.loads((R / "round2_step1_dev.json").read_text())
    w = json.loads((R / "step3_wf_results.json").read_text())
    fig, ax = plt.subplots(1, 3, figsize=(15, 4.4))
    tfs = ["5M", "15M", "30M", "1H", "4H"]
    x = range(len(tfs))
    for off, key, lab, col in ((-0.27, "base_R_1p5atr_median", "0.50 spread", "#4c78a8"),
                               (0.0, "stress_R_1p5atr_median", "0.75 spread", "#f58518"),
                               (0.27, "high_R_1p5atr_median", "1.00 + 2 x 0.10", "#e45756")):
        ax[0].bar([i + off for i in x], [c[t]["by_year"]["2023"][key] for t in tfs], 0.26, label=lab, color=col)
    ax[0].set_xticks(list(x), tfs)
    ax[0].set_ylabel("cost in R (stop = 1.5 ATR), 2023 medians")
    ax[0].set_title("Stage 2: cost-to-risk by execution TF")
    ax[0].legend(frameon=False, fontsize=8)
    runs = list(s1) + ["F1_sess", "F2_sess", "G_1H"]
    g = [s1[k]["metrics"]["gross_exp"] for k in s1] + [r2[k]["metrics"]["gross_exp"] for k in ("F1", "F2", "G")]
    rb = [s1[k]["bench"]["RAND"]["gross_median"] for k in s1] + [r2[k]["bench"]["RAND"]["gross_median"] for k in ("F1", "F2", "G")]
    xx = range(len(runs))
    ax[1].bar([i - 0.2 for i in xx], g, 0.4, label="family gross R/trade", color="#4c78a8")
    ax[1].bar([i + 0.2 for i in xx], rb, 0.4, label="RAND benchmark (median)", color="#bab0ac")
    ax[1].axhline(0.05, color="#e45756", lw=0.8, ls="--", label="retain threshold 0.05")
    ax[1].set_xticks(list(xx), runs, rotation=60, fontsize=8)
    ax[1].set_title("DEV baselines (2020-2023): gross vs random entries")
    ax[1].legend(frameon=False, fontsize=8)
    fz = w["dev_frozen_forward"]
    labs = ["E_15M\n(frozen)", "RAND", "LONG", "MA"]
    vals = [fz["metrics"]["net_exp"]] + [fz["bench"][k]["net_median"] for k in ("RAND", "LONG", "MA")]
    ax[2].bar(labs, vals, color=["#4c78a8", "#bab0ac", "#bab0ac", "#bab0ac"])
    ax[2].set_title("Only retained run, 2024-01..2026-09: net R/trade\nvs same-exit benchmarks (walk-forward itself: FLAT)")
    for a in ax:
        a.spines[["top", "right"]].set_visible(False)
        a.axhline(0, color="#999999", lw=0.6)
    fig.tight_layout()
    fig.savefig(DST / "cycle6_summary.png", dpi=120)


def log():
    rows = []
    c = json.loads((R / "stage2_cost_to_risk.json").read_text())
    for tf, v in c.items():
        a = v["by_year"]["ALL"]
        rows.append({"id": f"S2_{tf}", "stage": "2 cost-to-risk", "hypothesis": "higher TF lowers cost in R",
                     "result": f"ATR {a['atr_median']:.2f}; struct stop {a['struct_stop_median']:.2f}; 0.50/0.75/HIGH in R at 1.5 ATR: "
                               f"{a['base_R_1p5atr_median']:.3f}/{a['stress_R_1p5atr_median']:.3f}/{a['high_R_1p5atr_median']:.3f}", "decision": "descriptive"})
    def add(idk, stage, hyp, m, b, dec):
        rows.append({"id": idk, "stage": stage, "hypothesis": hyp, "data": "DEV 2020-01-06..2023-12-31" if "DEV" in stage else "FWD 2024-01..2026-09",
                     "n": m.get("n"), "long_n": m.get("buy_n"), "short_n": m.get("sell_n"), "gross_exp": m.get("gross_exp"), "net_exp": m.get("net_exp"),
                     "net_stress": m.get("net_stress"), "net_high": m.get("net_high"), "net_real": m.get("net_real"), "pf": m.get("pf"),
                     "max_dd_R": m.get("max_dd"), "max_dd_pct": m.get("max_dd_pct"), "long_exp": m.get("buy_exp"), "short_exp": m.get("sell_exp"),
                     "years_net": json.dumps({y: round(v["net_exp"], 3) for y, v in m.get("years", {}).items()}),
                     "bench_gross_medians": json.dumps({k: round(v["gross_median"], 3) for k, v in (b or {}).items()}),
                     "bench_net_medians": json.dumps({k: round(v["net_median"], 3) for k, v in (b or {}).items()}), "decision": dec})
    hyp = {"A": "HTF breakout -> pullback -> continuation", "B": "HTF trend + consolidation -> expansion",
           "C": "Asian range -> London/NY expansion", "D": "volatility compression -> expansion", "E": "HTF Donchian momentum + trail"}
    for k, v in json.loads((R / "step1_dev_baselines.json").read_text()).items():
        add(f"R1_{k}", "step1 DEV baseline", hyp[k[0]], v["metrics"], v["bench"], v["decision"])
    for k, v in json.loads((R / "step2_E15M_dev_variants.json").read_text()).items():
        add(f"R1_E15M_{k}", "step2 DEV variant", f"E_15M {v['params']}", v["metrics"], v["bench"], "input to frozen grid")
    w = json.loads((R / "step3_wf_results.json").read_text())
    for f, v in w["folds"].items():
        rows.append({"id": f"R1_WF_{f}", "stage": "step3 walk-forward", "hypothesis": "registered selection", "decision":
                     f"{v['selected']} (best train lower bound {v['best'][0]} {v['best'][1]:.3f})"})
    add("R1_E15M_frozen_fwd", "step3 FWD (DEV-frozen config)", "E_15M max60, unchanged", w["dev_frozen_forward"]["metrics"],
        w["dev_frozen_forward"]["bench"], "FAILS gate 2: below RAND/LONG/MA")
    h2 = {"F1": "overnight long 18:00->08:00 NY", "F2": "US-session short 08:00->16:00 NY", "G": "daily range-extension reversal"}
    for k, v in json.loads((R / "round2_step1_dev.json").read_text()).items():
        add(f"R2_{k}", "round2 step1 DEV baseline", h2[k], v["metrics"], v["bench"], v["decision"])
    keys = []
    for r in rows:
        for k in r:
            if k not in keys:
                keys.append(k)
    with open(DST / "EXPERIMENT_LOG.csv", "w", newline="", encoding="utf-8") as fh:
        wr = csv.DictWriter(fh, fieldnames=keys)
        wr.writeheader()
        for r in rows:
            wr.writerow({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()})
    print(len(rows), "log rows")


if __name__ == "__main__":
    charts()
    log()
