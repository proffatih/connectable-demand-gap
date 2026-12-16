#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Grouped Sobol indices of the CDG (three channel structures, 2030 and 2035) and of the
2030 unserved residual after bypass. Two base sample sizes are run; indices are reported only
if they agree (convergence check). Output: data/sobol_r1.json"""
import json, os
import numpy as np
import params_r1 as P
import model_r1 as M
import sobol as S

KEYS = list(M.draw_u(1, np.random.default_rng(0)).keys()) + ["ceil_gas", "elcc_gas", "ceil_smr"]
GROUPS_NAMED = {
    "2024 baseline demand": ["D2024"],
    "2030 demand level": ["D2030"],
    "2030-35 growth": ["g2"],
    "Load factor": ["LF"],
    "Reserve margin": ["PRM"],
    "ISO allocation": ["share_t"],
    "Queue statistics (Beta posteriors)": [k for k in KEYS if k.startswith(("c_", "p3_", "p5_"))],
    "Request lead (advance)": ["a"],
    "Existing headroom h": ["h"],
    "Load lead-time median": ["mL"],
    "Load lead-time spread": ["sL"],
    "BTM gas ceiling": ["ceil_gas"],
    "Gas accreditation (ELCC)": ["elcc_gas"],
    "SMR ceiling": ["ceil_smr"],
}
GROUPS = [[KEYS.index(k) for k in v] for v in GROUPS_NAMED.values()]
OUTS = ["series_2030", "series_2035", "supply_2030", "supply_2035", "load_2030", "load_2035",
        "residual_2030_series", "residual_2030_load"]


_MEMO = {}


def evaluate(X):
    key = hash(X.tobytes())
    if key in _MEMO:
        return _MEMO[key]
    u = {k: X[:, i] for i, k in enumerate(KEYS)}
    res = {}
    for ch in ("series", "supply", "load"):
        r = M.run(u, channels=ch)
        for H in (2030, 2035):
            res[f"{ch}_{H}"] = r[H]["gap"]
        if ch in ("series", "load"):
            gl, gh = P.CEIL[2030]["gas"]; el, eh = P.GAS["elcc"]; sl, shh = P.CEIL[2030]["smr"]
            cap = (gl + u["ceil_gas"] * (gh - gl)) * (el + u["elcc_gas"] * (eh - el)) \
                + (sl + u["ceil_smr"] * (shh - sl)) * P.SMR["elcc"]
            res[f"residual_2030_{ch}"] = np.maximum(r[2030]["gap"] - cap, 0)
    _MEMO[key] = res
    return res


def main():
    tf = [lambda x: x] * len(KEYS)
    cache = {}
    out = {}
    for n in (2 ** 12, 2 ** 14):
        for o in OUTS:
            model = (lambda X, o=o: evaluate(X)[o])
            r = S.sobol_indices(model, tf, n=n, seed=11, n_boot=200, groups=GROUPS)
            cache[(n, o)] = r
    names = list(GROUPS_NAMED)
    for o in OUTS:
        a, b = cache[(2 ** 12, o)], cache[(2 ** 14, o)]
        agree = float(max(np.max(np.abs(a["S1"] - b["S1"])), np.max(np.abs(a["ST"] - b["ST"]))))
        out[o] = dict(max_abs_diff_n4096_vs_n16384=round(agree, 4),
                      S1={nm: round(float(v), 4) for nm, v in zip(names, b["S1"])},
                      ST={nm: round(float(v), 4) for nm, v in zip(names, b["ST"])},
                      ST_ci95={nm: [round(float(lo), 4), round(float(hi), 4)]
                               for nm, lo, hi in zip(names, b["ST_ci"][0], b["ST_ci"][1])},
                      n_evals=b["n_evals"])
    json.dump(out, open(os.path.join(M.DATA, "sobol_r1.json"), "w"), indent=1)
    return out


if __name__ == "__main__":
    import time
    t = time.time()
    out = main()
    for o, d in out.items():
        top = sorted(d["ST"].items(), key=lambda x: -x[1])[:5]
        print(o, "conv", d["max_abs_diff_n4096_vs_n16384"], [(k, v) for k, v in top])
    print("sec", round(time.time() - t, 1))
