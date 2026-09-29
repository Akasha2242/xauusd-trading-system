"""Cycle 5 figure: cumulative net R (BASE) of CONTROL (B0) and the post-hoc L_X14, 2020-01 .. 2026-08."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from datetime import datetime, timezone

from ..config import REPO_ROOT, parse_utc
from ..v4.features import signal_bars
from .core import all_features, build, load_bars
from .sim import ExitModel as X, greedy, outcomes

A, B = parse_utc("2020-01-05T23:00:00Z"), parse_utc("2026-08-31T00:00:00Z")


def main():
    bars, sem, spr = load_bars()
    ctx, tr = build(bars, sem, "G0")
    F = all_features(ctx, tr)
    sb = signal_bars(tr)
    fig, ax = plt.subplots(figsize=(10, 4.8))
    for lab, m, f, c in (("CONTROL B0 (v3.1.2 engine)", X(), lambda i: True, "#555555"),
                         ("L_X14 long only + 3 ATR trail (post-hoc)", X(target="none", thesis=False, trail_at=1.0, trail_k=3.0),
                          lambda i: F[i]["dir"] == 1, "#1f77b4")):
        T = greedy(outcomes(ctx, tr, sb, m), f, A, B - 1, ctx.time)
        xs, ys, s = [], [], 0.0
        for o in T:
            if o.gross == o.gross:
                s += o.net()
                xs.append(datetime.fromtimestamp(ctx.time[o.exit] / 1000, tz=timezone.utc))
                ys.append(s)
        ax.plot(xs, ys, label=lab, color=c, lw=1.4)
    ax.axvline(datetime(2024, 1, 1, tzinfo=timezone.utc), color="#999999", ls="--", lw=0.8)
    ax.text(datetime(2024, 1, 20, tzinfo=timezone.utc), ax.get_ylim()[0] * 0.9, "walk-forward test folds ->", fontsize=8, color="#555555")
    ax.axhline(0, color="#bbbbbb", lw=0.6)
    ax.set_ylabel("cumulative net R (spread 0.50)")
    ax.set_title("XAUUSD 5M structure engine: no configuration survives; long-trend result is regime-dependent")
    ax.legend(frameon=False, fontsize=9)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    out = REPO_ROOT / "research" / "cycle5" / "cumulative_net_R.png"
    fig.savefig(out, dpi=130)
    print(out)


if __name__ == "__main__":
    main()
