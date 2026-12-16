#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Variance-based global sensitivity (Sobol indices) without external dependencies.
Sampling: Saltelli (2002/2010) A, B, AB_i matrices from a scrambled Sobol' sequence
(scipy.stats.qmc). Estimators: first-order S_i -- Saltelli et al. (2010, Comput. Phys.
Commun. 181:259, Table 2 (b)); total S_Ti -- Jansen (1999). Confidence intervals by
bootstrap over the N base rows. Validated on the Ishigami function (analytical indices)
in __main__ -- two sample sizes must agree with the analytical values (tolerance check).
Inputs are passed through user-supplied inverse-CDF transforms, so any marginal works.
"""
import numpy as np
from scipy.stats import qmc


def saltelli_matrices(d, n, seed=0):
    eng = qmc.Sobol(d=2 * d, scramble=True, seed=seed)
    U = eng.random(n)
    A, B = U[:, :d], U[:, d:]
    ABs = []
    for i in range(d):
        AB = A.copy(); AB[:, i] = B[:, i]; ABs.append(AB)
    return A, B, ABs


def sobol_indices(model, transforms, n=2 ** 13, seed=0, n_boot=200, groups=None):
    """model: f(X)->y (vectorised, X shape (m,d) in PHYSICAL units).
    transforms: list of d functions u->x (inverse CDFs).
    groups: optional list of lists of column indices to treat as one factor
    (grouped Sobol: all columns of a group are swapped together)."""
    d = len(transforms)
    if groups is None:
        groups = [[i] for i in range(d)]
    eng = qmc.Sobol(d=2 * d, scramble=True, seed=seed)
    U = eng.random(n)
    UA, UB = U[:, :d], U[:, d:]
    tx = lambda Uu: np.column_stack([transforms[j](Uu[:, j]) for j in range(d)])
    yA, yB = model(tx(UA)), model(tx(UB))
    yAB = []
    for g in groups:
        UAB = UA.copy(); UAB[:, g] = UB[:, g]
        yAB.append(model(tx(UAB)))
    rng = np.random.default_rng(seed + 1)

    def est(idx):
        a, b = yA[idx], yB[idx]
        V = np.var(np.concatenate([a, b]), ddof=1)
        S, ST = [], []
        for yab in yAB:
            ab = yab[idx]
            S.append(np.mean(b * (ab - a)) / V)          # Saltelli 2010
            ST.append(0.5 * np.mean((a - ab) ** 2) / V)  # Jansen 1999
        return np.array(S), np.array(ST)

    S, ST = est(np.arange(n))
    bs = [est(rng.integers(0, n, n)) for _ in range(n_boot)]
    Sci = np.percentile([b[0] for b in bs], [2.5, 97.5], axis=0)
    STci = np.percentile([b[1] for b in bs], [2.5, 97.5], axis=0)
    return dict(S1=S, ST=ST, S1_ci=Sci, ST_ci=STci, n_evals=n * (len(groups) + 2))


def _ishigami(X, a=7.0, b=0.1):
    return np.sin(X[:, 0]) + a * np.sin(X[:, 1]) ** 2 + b * X[:, 2] ** 4 * np.sin(X[:, 0])


def ishigami_check():
    a, b = 7.0, 0.1
    V = a ** 2 / 8 + b * np.pi ** 4 / 5 + b ** 2 * np.pi ** 8 / 18 + 0.5
    V1 = 0.5 * (1 + b * np.pi ** 4 / 5) ** 2
    V2 = a ** 2 / 8
    V13 = b ** 2 * np.pi ** 8 * (1 / 18 - 1 / 50)
    exact_S = np.array([V1 / V, V2 / V, 0.0])
    exact_ST = np.array([(V1 + V13) / V, V2 / V, V13 / V])
    tf = [lambda u: -np.pi + 2 * np.pi * u] * 3
    out = {}
    for n in (2 ** 12, 2 ** 15):
        r = sobol_indices(_ishigami, tf, n=n, seed=7, n_boot=100)
        out[n] = (r["S1"], r["ST"])
    errS = max(np.max(np.abs(out[n][0] - exact_S)) for n in out)
    errT = max(np.max(np.abs(out[n][1] - exact_ST)) for n in out)
    return exact_S, exact_ST, out, errS, errT


if __name__ == "__main__":
    eS, eT, out, errS, errT = ishigami_check()
    print("exact S1", np.round(eS, 4), "ST", np.round(eT, 4))
    for n, (s, t) in out.items():
        print(n, "S1", np.round(s, 4), "ST", np.round(t, 4))
    print("max |err| S1 %.4f  ST %.4f" % (errS, errT))
    assert errS < 0.03 and errT < 0.03, "Sobol estimator failed Ishigami validation"
    print("ISHIGAMI VALIDATION PASSED")
