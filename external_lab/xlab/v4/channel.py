"""Exact port of the v3.1.2 STRUCTURAL CHANNEL state (XAUUSD_5M_Structure_Zones_v3_1_2_CHANNEL_LIVE.pine.txt,
block "[v3.1.2] STRUCTURAL CHANNEL — DISPLAY / CONTEXT ONLY"), without the drawing objects.

Only CONFIRMED major 5M pivots enter, on the bar they confirm (ph5 / pl5), anchored iP5R bars back.
The state after bar i uses bars <= i only. Computed independently of the display toggle (research/50 §4 F15).
"""
from __future__ import annotations

import math

NA = float("nan")


class ChannelState:
    __slots__ = ("L1", "L2", "Lb1", "Lb2", "H1", "H2", "Hb1", "Hb2", "dir", "x0", "B", "M", "W")

    def __init__(self):
        self.L1 = self.L2 = self.H1 = self.H2 = NA
        self.Lb1 = self.Lb2 = self.Hb1 = self.Hb2 = None
        self.dir = 0
        self.x0 = None
        self.B = self.M = self.W = NA

    def lo(self, x):
        return self.B + self.M * (x - self.x0)

    def step(self, i, ph5, pl5, close, p5r):
        new = False
        if not math.isnan(pl5):
            self.L1, self.Lb1 = self.L2, self.Lb2
            self.L2, self.Lb2 = pl5, i - p5r
            new = True
        if not math.isnan(ph5):
            self.H1, self.Hb1 = self.H2, self.Hb2
            self.H2, self.Hb2 = ph5, i - p5r
            new = True
        full = (not math.isnan(self.L1)) and (not math.isnan(self.H1)) and self.Lb1 is not None and self.Hb1 is not None \
            and self.Lb2 > self.Lb1 and self.Hb2 > self.Hb1
        upC = full and self.L2 > self.L1 and self.H2 > self.H1
        dnC = full and self.L2 < self.L1 and self.H2 < self.H1
        broke = self.dir != 0 and (close > self.lo(i) + 1.25 * self.W or close < self.lo(i) - 0.25 * self.W)
        if new and (upC or dnC):
            x0 = self.Lb1 if upC else self.Hb1
            m = (self.L2 - self.L1) / (self.Lb2 - self.Lb1) if upC else (self.H2 - self.H1) / (self.Hb2 - self.Hb1)
            y0 = self.L1 if upC else self.H1
            if upC:
                w = max(self.H1 - (y0 + m * (self.Hb1 - x0)), self.H2 - (y0 + m * (self.Hb2 - x0)))
            else:
                w = max((y0 + m * (self.Lb1 - x0)) - self.L1, (y0 + m * (self.Lb2 - x0)) - self.L2)
            if w > 0:
                self.dir = 1 if upC else -1
                self.x0 = x0
                self.M = m
                self.B = y0 if upC else y0 - w
                self.W = w
            else:
                self.dir = 0
        elif (new and not (upC or dnC)) or broke:
            self.dir = 0


def channel_series(ctx):
    """-> (dir, lower, width) per bar, the channel state after each confirmed bar."""
    st = ChannelState()
    p5r = ctx.params.p5r
    n = ctx.n
    cd = [0] * n
    lo = [NA] * n
    wd = [NA] * n
    for i in range(n):
        st.step(i, ctx.ph5[i], ctx.pl5[i], ctx.close[i], p5r)
        if st.dir != 0:
            cd[i] = st.dir
            lo[i] = st.lo(i)
            wd[i] = st.W
    return cd, lo, wd
