"""Pine v6 built-in series functions used by the DEEP LAB script, reproduced bar-exactly.

All functions take/return plain Python lists (fast scalar access in the engine loop).
na is represented by float('nan').
"""
from __future__ import annotations

import math

NA = float("nan")


def isna(x) -> bool:
    return x is None or x != x


def nz(x, repl=0.0):
    return repl if isna(x) else x


def true_range(high, low, close):
    """ta.tr(true) as used by ta.atr: bar 0 (no previous close) -> high - low."""
    n = len(high)
    out = [NA] * n
    for i in range(n):
        if i == 0:
            out[i] = high[i] - low[i]
        else:
            pc = close[i - 1]
            out[i] = max(max(high[i] - low[i], abs(high[i] - pc)), abs(low[i] - pc))
    return out


def rma(src, length):
    """ta.rma: seeded with ta.sma(src, length) at the first bar with `length` values, then
    alpha = 1/length recursion  sum := alpha * src + (1 - alpha) * sum[1]."""
    n = len(src)
    out = [NA] * n
    alpha = 1.0 / length
    prev = NA
    for i in range(n):
        if isna(prev):
            if i >= length - 1:
                window = src[i - length + 1:i + 1]
                if not any(isna(v) for v in window):
                    # Pine's ta.sma accumulates sum/length
                    s = 0.0
                    for v in window:
                        s += v
                    prev = s / length
                    out[i] = prev
        else:
            prev = alpha * src[i] + (1 - alpha) * prev
            out[i] = prev
    return out


def atr(high, low, close, length=14):
    return rma(true_range(high, low, close), length)


def sma(src, length):
    """ta.sma: arithmetic mean of the last `length` values; na until `length` non-na values exist
    in the window (a window containing na gives na)."""
    n = len(src)
    out = [NA] * n
    for i in range(length - 1, n):
        window = src[i - length + 1:i + 1]
        bad = False
        s = 0.0
        for v in window:
            if isna(v):
                bad = True
                break
            s += v
        out[i] = NA if bad else s / length
    return out


def sma_fast(src, length):
    """Same as sma() but O(n) with a running sum (re-anchored after na)."""
    n = len(src)
    out = [NA] * n
    s = 0.0
    cnt = 0  # consecutive non-na values
    for i in range(n):
        v = src[i]
        if isna(v):
            s = 0.0
            cnt = 0
            continue
        s += v
        cnt += 1
        if cnt > length:
            s -= src[i - length]
        if cnt >= length:
            out[i] = s / length
    return out


def highest(src, length):
    """ta.highest(src, length): max over the current and previous length-1 bars."""
    n = len(src)
    out = [NA] * n
    for i in range(length - 1, n):
        out[i] = max(src[i - length + 1:i + 1])
    return out


def lowest(src, length):
    n = len(src)
    out = [NA] * n
    for i in range(length - 1, n):
        out[i] = min(src[i - length + 1:i + 1])
    return out


def shift(src, k):
    """src[k] (history reference): value k bars ago, na before the series start."""
    n = len(src)
    return [NA] * min(k, n) + list(src[:max(n - k, 0)])


def pivothigh(src, left, right, left_strict=True, right_strict=False):
    """ta.pivothigh(src, left, right): at bar i returns src[i-right] if it is a pivot high, else na.

    left_strict:  every one of the `left` bars before the candidate must be strictly lower
                  (otherwise lower-or-equal is enough).
    right_strict: every one of the `right` bars after the candidate must be strictly lower.
    """
    n = len(src)
    out = [NA] * n
    for i in range(left + right, n):
        c = i - right
        p = src[c]
        ok = True
        for j in range(c - left, c):
            v = src[j]
            if (v >= p) if left_strict else (v > p):
                ok = False
                break
        if ok:
            for j in range(c + 1, i + 1):
                v = src[j]
                if (v >= p) if right_strict else (v > p):
                    ok = False
                    break
        if ok:
            out[i] = p
    return out


def pivotlow(src, left, right, left_strict=True, right_strict=False):
    n = len(src)
    out = [NA] * n
    for i in range(left + right, n):
        c = i - right
        p = src[c]
        ok = True
        for j in range(c - left, c):
            v = src[j]
            if (v <= p) if left_strict else (v < p):
                ok = False
                break
        if ok:
            for j in range(c + 1, i + 1):
                v = src[j]
                if (v <= p) if right_strict else (v < p):
                    ok = False
                    break
        if ok:
            out[i] = p
    return out


def isfinite(x) -> bool:
    return x is not None and not math.isnan(x)
