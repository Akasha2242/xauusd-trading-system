"""Real-market-data regressions (session 2). Active once the OANDA cache exists and the parity gate has
frozen the feed component / pivot tie rule (results/pine_semantics.json + results/parity/parity_reference.json).

* Parity month: B0 on MID reproduces the verified TradingView run (109 trades, -4.68 R net, +0.24 R gross,
  PF 0.87) and the second observation (start 23:30: 103 trades, gross -1.16, PF 0.84).
* First-wave all-history runs (research/22): CONTROL / A / E / A+E from the chart start found in research/36.
* Warm-up: the engine state has converged 90 days before the window (research/36 shows >= 3 days suffices),
  so the fast regression start gives exactly the frozen dataset-start trace.
"""
import json

import pytest

from xlab.config import LAB_ROOT, Costs, PineSemantics, load_config, parse_utc

REF = LAB_ROOT / "results" / "parity" / "parity_reference.json"
CACHE = LAB_ROOT / "data_cache" / "XAU_USD" / "M5"
needs = pytest.mark.skipif(not (REF.exists() and CACHE.exists()),
                           reason="parity reference / OANDA cache not available")


def _b0(start_key):
    from xlab import parity, pipeline
    cfg = load_config()
    ref = json.loads(REF.read_text())
    sem = PineSemantics(**ref["pine_semantics"])
    end = parse_utc(ref["data_end_utc"])
    bars = pipeline.bars_from_cache(cfg, ref["component"], parse_utc(ref["regression_engine_start_utc"]), end + 300_000)
    bars = bars.slice_until(end)
    ctx, traces = pipeline.engine_pass(bars, sem, with_htf=False, names=("B",))
    run = pipeline.window_run(ctx, traces, parse_utc(cfg["parity"][start_key]), parse_utc(cfg["parity"]["window_end_utc"]),
                              Costs(0.50, 0.00), variants=("B0",))
    return ref, pipeline.parity_summary(run), parity.fp_hash(parity.fingerprint(run.ledgers["B0"].recs))


@needs
def test_parity_month_b0_regression():
    ref, s, fp = _b0("window_start_utc")
    assert ref["component"] == "mid" and ref["tie"] == "LsRn"
    assert s["trades"] == ref["b0"]["trades"] == 109
    assert abs(s["net_r"] - ref["b0"]["net_r"]) < 1e-6 and round(s["net_r"], 2) == -4.68
    assert abs(s["gross_r"] - ref["b0"]["gross_r"]) < 1e-6 and round(s["gross_r"], 2) == 0.24
    assert round(s["net_pf"], 2) == 0.87
    assert fp == ref["b0_trace_sha"]          # every trace column, not only the aggregates


@needs
def test_parity_second_observation_regression():
    ref, s, fp = _b0("alt_window_start_utc")
    assert s["trades"] == 103 and round(s["gross_r"], 2) == -1.16 and round(s["net_pf"], 2) == 0.84
    assert abs(s["net_r"] - ref["b0_alt"]["net_r"]) < 1e-6     # -5.878 (TradingView -5.87: residual, research/36)
    assert fp == ref["b0_alt_trace_sha"]


@needs
def test_first_wave_all_history_regression():
    from xlab import firstwave
    d = firstwave.detail(comp="mid", start="2026-08-30T22:00:00Z", end="2026-09-28T13:00:00Z")
    assert [d[m]["trades"]["external"] for m in ("CONTROL", "A", "E", "AE")] == [104, 107, 103, 106]
    for m, k in (("A", "net_r"), ("A", "gross_r"), ("E", "net_r"), ("E", "gross_r"), ("AE", "net_r"), ("CONTROL", "gross_r"),
                 ("A", "iRC"), ("E", "iRC"), ("A", "wo_best5"), ("E", "wo_best5")):
        assert d[m][k]["match"], (m, k, d[m][k])
