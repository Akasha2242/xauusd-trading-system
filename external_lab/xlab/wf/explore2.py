"""research/56 Phase E round 2 (DEV only): neighbourhood checks around round-1 RETAIN regions. Logged."""
from .explore import EXPS, run
from .sim import ExitModel as X

TC = dict(target="none", thesis=False, trail_at=1.0)
EXTRA = [
    ("X21", "X", "Time decay 6 bars (neighbour of X17)", "G0", X(max_bars=6), "none", "both"),
    ("X22", "X", "Time decay 24 bars (neighbour of X17/X18)", "G0", X(max_bars=24), "none", "both"),
    ("X23", "X", "1R target + 12-bar time exit", "G0", X(target="R", k=1.0, max_bars=12), "none", "both"),
    ("X24", "X", "Trend capture 2 ATR (neighbour of X14)", "G0", X(trail_k=2.0, **TC), "none", "both"),
    ("X25", "X", "Trend capture 4 ATR (neighbour of X14)", "G0", X(trail_k=4.0, **TC), "none", "both"),
    ("X26", "X", "Trend capture 3 ATR, activation 0.5R", "G0", X(target="none", thesis=False, trail_at=0.5, trail_k=3.0), "none", "both"),
    ("X27", "X", "Trend capture 3 ATR, activation 2R", "G0", X(target="none", thesis=False, trail_at=2.0, trail_k=3.0), "none", "both"),
    ("X28", "X", "Break-even 0.25R (neighbour of X12)", "G0", X(be_at=0.25), "none", "both"),
    ("X29", "X", "0.75R target with thesis (neighbour of X03)", "G0", X(target="R", k=0.75), "none", "both"),
    ("F07", "F", "20-day trend + 2 ATR trail (neighbour of F02)", "G0", X(trail_k=2.0, **TC), "trend20", "both"),
    ("F08", "F", "20-day trend + 4 ATR trail (neighbour of F02)", "G0", X(trail_k=4.0, **TC), "trend20", "both"),
    ("F09", "F", "20-day trend + 12-bar time exit", "G0", X(max_bars=12), "trend20", "both"),
    ("F10", "F", "20-day trend + long only + 3 ATR trail", "G0", X(trail_k=3.0, **TC), "trend20", "long"),
    ("F11", "F", "20-day trend + short only + 3 ATR trail", "G0", X(trail_k=3.0, **TC), "trend20", "short"),
    ("G06", "G", "Pivots 5/5 + 2R no thesis (neighbour of G04)", "G5", X(target="R", k=2.0, thesis=False), "none", "both"),
    ("G07", "G", "Pivots 8/8 + 1.5R no thesis (neighbour of G04)", "G8", X(target="R", k=1.5, thesis=False), "none", "both"),
    ("G08", "G", "Pivots 8/8 + 3R no thesis (neighbour of G04)", "G8", X(target="R", k=3.0, thesis=False), "none", "both"),
    ("G09", "G", "Pivots 8/8 + 20-day trend + 3 ATR trail", "G8", X(trail_k=3.0, **TC), "trend20", "both"),
]

if __name__ == "__main__":
    run(extra=EXTRA, tag="phaseE2")
