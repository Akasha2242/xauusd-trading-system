"""Parity-month regression (activated once the OANDA cache exists and the parity gate has fixed the
feed component / pivot tie rule in results/pine_semantics.json + results/parity/parity_reference.json)."""
import json

import pytest

from xlab.config import LAB_ROOT, Costs, PineSemantics, load_config, parse_utc

REF = LAB_ROOT / "results" / "parity" / "parity_reference.json"


@pytest.mark.skipif(not REF.exists(), reason="parity reference not established yet (needs OANDA data)")
def test_parity_month_b0_regression():
    from xlab import pipeline
    cfg = load_config()
    ref = json.loads(REF.read_text())
    sem = PineSemantics(**ref["pine_semantics"])
    bars = pipeline.bars_from_cache(cfg, ref["component"], parse_utc(ref["engine_start_utc"]), parse_utc(ref["data_end_utc"]))
    bars = bars.slice_until(parse_utc(ref["data_end_utc"]))
    ctx, traces = pipeline.engine_pass(bars, sem, with_htf=False)
    run = pipeline.window_run(ctx, traces, parse_utc(cfg["parity"]["window_start_utc"]),
                              parse_utc(cfg["parity"]["window_end_utc"]), Costs(0.50, 0.00))
    s = pipeline.parity_summary(run)
    assert s["trades"] == ref["b0"]["trades"]
    assert abs(s["net_r"] - ref["b0"]["net_r"]) < 1e-6
    assert abs(s["gross_r"] - ref["b0"]["gross_r"]) < 1e-6
