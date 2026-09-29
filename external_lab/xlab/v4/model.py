"""research/50 §5 Family E: interpretable setup-quality score, fitted on DEV only and then frozen.

E1 / E2: ridge regression of winsorised independent net R on standardised signal-time features;
         lambda from {1, 10, 100, 1000} by 4-fold blocked chronological CV inside DEV (minimum MSE).
E3:      unit-weight score, sum of sign(rho_j) * z_j over features with DEV univariate |t| >= 2.
Tiers:   DEV in-sample 33rd / 67th percentiles of the score. No probability is ever produced.
"""
from __future__ import annotations

import math

import numpy as np

LAMBDAS = [1.0, 10.0, 100.0, 1000.0]
Y_LO, Y_HI = -1.5, 3.0
FEATURES = ["log_rr", "cost_share", "tests", "log_age", "members", "mem", "bo_rng", "bo_body", "bo_loc", "bo_beyond",
            "log_bo_to_rtc", "prog", "rtc_loc", "depth", "vol", "sess_active", "h1", "m15", "s5", "ch_dir", "ch_pos",
            "buy"]


def _clip(x, lo, hi):
    return x if math.isnan(x) else min(max(x, lo), hi)


def raw_vector(f):
    """research/50 §5 E feature transforms (NaN kept; replaced by the DEV median later)."""
    rr = f["rr"]
    return [
        math.log(_clip(rr, 0.1, 10.0)) if not math.isnan(rr) else math.nan,
        f["cost_share"], float(min(f["tests"], 3)), math.log1p(f["lvl_age"]), float(min(f["members"], 4)), float(f["mem"]),
        f["bo_rng"], f["bo_body"], f["bo_loc"], f["bo_beyond"], math.log1p(f["bo_to_rtc"]), _clip(f["prog"], 0.0, 1.0),
        f["rtc_loc"], _clip(f["depth"], -2.0, 2.0), _clip(f["vol"], 0.0, 3.0), float(f["sess_active"]), float(f["h1"]),
        float(f["m15"]), float(f["s5"]), float(f["ch_dir"]), 0.5 if math.isnan(f["ch_pos"]) else f["ch_pos"],
        1.0 if f["dir"] == 1 else 0.0,
    ]


def _prep(X, med=None, mu=None, sd=None):
    X = np.array(X, dtype=float)
    if med is None:
        med = np.nanmedian(X, axis=0)
        med = np.where(np.isnan(med), 0.0, med)
    X = np.where(np.isnan(X), med, X)
    if mu is None:
        mu = X.mean(axis=0)
        sd = X.std(axis=0, ddof=1)
        sd = np.where(sd > 0, sd, 1.0)
    return (X - mu) / sd, med, mu, sd


def _ridge(Z, y, lam):
    n, k = Z.shape
    b0 = y.mean()
    beta = np.linalg.solve(Z.T @ Z + lam * np.eye(k), Z.T @ (y - b0))
    return b0, beta


def fit(rows_X, y_net):
    """rows_X: list of raw vectors (DEV signals, chronological); y_net: independent net R at BASE cost."""
    X = np.array(rows_X, dtype=float)
    y = np.clip(np.array(y_net, dtype=float), Y_LO, Y_HI)
    n = len(y)
    folds = np.array_split(np.arange(n), 4)
    cv = {}
    for lam in LAMBDAS:
        err = []
        for k in range(4):
            te = folds[k]
            trn = np.concatenate([folds[j] for j in range(4) if j != k])
            Ztr, med, mu, sd = _prep(X[trn])
            Zte, *_ = _prep(X[te], med, mu, sd)
            b0, beta = _ridge(Ztr, y[trn], lam)
            err.append(float(np.mean((y[te] - (b0 + Zte @ beta)) ** 2)))
        cv[lam] = float(np.mean(err))
    lam = min(LAMBDAS, key=lambda l: (cv[l], l))
    Z, med, mu, sd = _prep(X)
    b0, beta = _ridge(Z, y, lam)
    s1 = b0 + Z @ beta
    # E3 unit weights
    uw = []
    for j in range(Z.shape[1]):
        zj = Z[:, j]
        if np.std(zj) == 0:
            uw.append(0.0)
            continue
        r = float(np.corrcoef(zj, y)[0, 1])
        t = r * math.sqrt((n - 2) / max(1e-12, 1 - r * r))
        uw.append(float(np.sign(r)) if abs(t) >= 2.0 else 0.0)
    uw = np.array(uw)
    s3 = Z @ uw
    return {
        "features": FEATURES, "n_train": int(n), "lambda": lam, "cv_mse": {str(k): v for k, v in cv.items()},
        "median": med.tolist(), "mean": mu.tolist(), "sd": sd.tolist(), "intercept": float(b0), "beta": beta.tolist(),
        "e1_cut_A": float(np.percentile(s1, 67)), "e1_cut_B": float(np.percentile(s1, 33)),
        "unit_weights": uw.tolist(), "e3_cut_A": float(np.percentile(s3, 67)) if np.any(uw != 0) else None,
        "y_winsor": [Y_LO, Y_HI],
    }


def score(model, raw):
    x = np.array(raw, dtype=float)
    med, mu, sd = (np.array(model[k]) for k in ("median", "mean", "sd"))
    x = np.where(np.isnan(x), med, x)
    z = (x - mu) / sd
    return float(model["intercept"] + z @ np.array(model["beta"])), float(z @ np.array(model["unit_weights"]))


def tier(model, s1):
    return "A" if s1 >= model["e1_cut_A"] else ("B" if s1 >= model["e1_cut_B"] else "C")


def predicates(model):
    def e1(f):
        return score(model, raw_vector(f))[0] >= model["e1_cut_A"]

    def e2(f):
        return score(model, raw_vector(f))[0] >= model["e1_cut_B"]

    def e3(f):
        return model["e3_cut_A"] is not None and score(model, raw_vector(f))[1] >= model["e3_cut_A"]
    return {"E1": e1, "E2": e2, "E3": e3}
