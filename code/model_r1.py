#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Connectable Demand Gap model. Run: python3 model_r1.py
Writes data/results_r1.json. Figures: figures_r1.py. Sobol: run_sobol.py.
All inputs: params_r1.py (each tagged with its source). Outputs are MODEL RESULTS.
"""
import json, os
import numpy as np
from scipy.stats import beta as Beta, norm
import params_r1 as P
import engine as E

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")
ISOS = list(P.SHARES)
SEED = 20261216
N = 100_000
EF_GAS = 52.91   # kg CO2/MMBtu (EIA coefficient, V)


# ------------------------------------------------------------------ sampling helpers
def U(rng, lohi, n):
    return rng.uniform(lohi[0], lohi[1], n)


def shares_from_t(t):
    """t in [0,1]: 0 = EPRI Low, 0.5 = Medium, 1 = High (piecewise-linear), renormalised."""
    t = np.atleast_1d(t)[:, None]
    lo = np.array([P.SHARES[k][0] for k in ISOS])[None, :]
    md = np.array([P.SHARES[k][1] for k in ISOS])[None, :]
    hi = np.array([P.SHARES[k][2] for k in ISOS])[None, :]
    s = np.where(t < 0.5, lo + (md - lo) * (t / 0.5), md + (hi - md) * ((t - 0.5) / 0.5))
    return s / s.sum(axis=1, keepdims=True)


def queue_curve(u_c, u3, u5, iso, variant="count"):
    """Beta-posterior draws of final completion c and time-bounded completion p3, p5 for one ISO,
    then the lognormal time-to-COD (median m, log-sd s) that passes through both points:
    P(COD <= t) = c * Phi((ln t - ln m)/s)."""
    q = P.QUEUE[iso]
    k3, k5 = q["k3"] / q["cov"], q["k5"] / q["cov"]      # undated operational projects
    c = Beta.ppf(u_c, q["kop"] + 1, q["n"] - q["kop"] + 1)
    p3 = Beta.ppf(u3, k3 + 1, q["n"] - k3 + 1)
    p5 = Beta.ppf(u5, k5 + 1, q["n"] - k5 + 1)
    if variant != "count":
        p5c = (k5 / q["n"])
        f = (P.P5_CAPACITY[iso] if variant == "capacity" else P.P5_GAS[iso]) / p5c
        c, p3, p5 = np.minimum(c * f, 0.999), p3 * f, p5 * f
    r3, r5 = np.clip(p3 / c, 1e-4, 0.999), np.clip(p5 / c, 1e-4, 0.999)
    z3, z5 = norm.ppf(r3), norm.ppf(r5)
    s = np.log(5 / 3) / np.maximum(z5 - z3, 1e-3)
    m = np.exp(np.log(5) - s * z5)
    return c, m, s


# ------------------------------------------------------------------ core model
def run(u, scen="Central", variant="count", channels="series", flex=0.0, ercot_share=None,
        queue_override=None, advance=None):
    """u: dict of uniform(0,1) arrays (same length). Returns dict of arrays."""
    n = len(u["D2024"])
    lohi = lambda k: P.DEMAND[k] if k != "D2030" else P.DEMAND["D2030"][scen]
    D24 = P.DEMAND["D2024"][0] + u["D2024"] * (P.DEMAND["D2024"][1] - P.DEMAND["D2024"][0])
    lo, hi = P.DEMAND["D2030"][scen]
    D30 = lo + u["D2030"] * (hi - lo)
    g1 = (D30 / D24) ** (1 / 6) - 1
    g2 = P.DEMAND["g_2030_2035"][0] + u["g2"] * np.diff(P.DEMAND["g_2030_2035"])[0]
    LF = P.LOAD_FACTOR[0] + u["LF"] * np.diff(P.LOAD_FACTOR)[0]
    PRM = P.PRM[0] + u["PRM"] * np.diff(P.PRM)[0]
    years, D = E.demand_path(D24, g1, g2)
    inc = E.firm_need_increments(D, LF, PRM)                       # national UCAP increments (n, yrs)
    sh = shares_from_t(u["share_t"])
    if ercot_share is not None:                                    # sensitivity: re-weight ERCOT
        j = ISOS.index("ERCOT"); rest = 1 - sh[:, j:j + 1]
        sh = sh * ((1 - ercot_share) / rest); sh[:, j] = ercot_share
    adv = advance or P.ADVANCE_YEARS
    a = adv[0] + u["a"] * (adv[1] - adv[0])
    h = P.HEADROOM[0] + u["h"] * np.diff(P.HEADROOM)[0]
    mL = P.LOAD_LEAD_MEDIAN[0] + u["mL"] * np.diff(P.LOAD_LEAD_MEDIAN)[0]
    sL = P.LOAD_LEAD_SIGMA[0] + u["sL"] * np.diff(P.LOAD_LEAD_SIGMA)[0]
    out = dict(years=years, D=D, g1=g1, LF=LF, PRM=PRM, shares=sh)
    for H in (2030, 2035):
        gap_tot = np.zeros(n); need_tot = np.zeros(n); per = {}
        mask = (years <= H)[None, :]
        t = (H - years[None, :]) + a[:, None]
        FL = E.lognorm_cdf(t, mL[:, None], sL[:, None])
        for i, iso in enumerate(ISOS):
            src = queue_override or iso
            c, m, s = queue_curve(u[f"c_{iso}"], u[f"p3_{iso}"], u[f"p5_{iso}"], src, variant)
            S = c[:, None] * E.lognorm_cdf(t, m[:, None], s[:, None])
            sup = h[:, None] + (1 - h[:, None]) * S
            sup = flex + (1 - flex) * sup
            if channels == "supply":
                Pserv = sup
            elif channels == "load":
                Pserv = FL
            else:
                Pserv = FL * sup
            Pserv = np.where(mask, Pserv, 0.0)
            inc_i = inc * sh[:, i:i + 1] * mask
            gap = np.sum(inc_i * (1 - Pserv), axis=1); need = np.sum(inc_i, axis=1)
            per[iso] = dict(gap=gap, need=need)
            gap_tot += gap; need_tot += need
        out[H] = dict(gap=gap_tot, need=need_tot, per=per)
    return out


def draw_u(n, rng):
    keys = ["D2024", "D2030", "g2", "LF", "PRM", "share_t", "a", "h", "mL", "sL"]
    for iso in ISOS:
        keys += [f"c_{iso}", f"p3_{iso}", f"p5_{iso}"]
    return {k: rng.uniform(0, 1, n) for k in keys}


# ------------------------------------------------------------------ bypass (firm-service)
def bypass(rng, n, cdg_by_iso, need_LF, need_PRM, H, hybrid=None, clean=None):
    """Firm-service configurations for the national gap (UCAP GW). Returns dict of arrays.
    clean: dict iso -> dict(design -> (clean_frac, pv_cf, pv_direct, battery))."""
    wacc = U(rng, P.WACC, n)
    g = {k: U(rng, v, n) for k, v in P.GAS.items() if isinstance(v, tuple)}
    hr = g["hr"]; co2_gas = hr * EF_GAS                               # g/kWh, operational
    npa_gas = (need_PRM / need_LF) / g["elcc"]                        # kW nameplate per kW average load
    fixed_gas = (E.crf(wacc, g["life"]) * g["capex"] + g["fom"]) * npa_gas / 8.76   # $/MWh
    lcofs_gas = fixed_gas + hr * g["fuel"]
    res = dict(lcofs_gas=lcofs_gas, co2_gas_op=co2_gas, co2_gas_lca=co2_gas + P.GAS["upstream"])
    # hybrid designs (national value = CDG-weighted ISO mix)
    pv_lcoe = U(rng, P.PV["lcoe"], n)
    bcap = U(rng, P.BESS["capex_kwh"], n); bom = U(rng, P.BESS["om_kwh"], n); blife = U(rng, P.BESS["life"], n)
    tot = sum(cdg_by_iso.values())
    for (s_pv, b) in P.HYBRID_DESIGNS:
        key = f"pv{s_pv}_b{b}"
        cost = np.zeros(n); op = np.zeros(n); lca = np.zeros(n)
        for iso, gap in cdg_by_iso.items():
            w = np.where(tot > 0, gap / np.maximum(tot, 1e-12), 0)
            site = iso if iso in clean else "PJM"                      # 'Other' -> PJM-site proxy
            cf, pvd, bat, cl = clean[site][key]
            pv_cost = pv_lcoe * s_pv * cf                              # $/MWh delivered (all PV output paid)
            b_cost = (E.crf(wacc, blife) * bcap * P.BESS["hours"] + bom * P.BESS["hours"]) * b / 8.76
            c_iso = fixed_gas + hr * g["fuel"] * (1 - cl) + pv_cost + b_cost
            op_iso = co2_gas * (1 - cl)
            lca_iso = (co2_gas + P.GAS["upstream"]) * (1 - cl) + P.PV["lca"] * (pvd + bat) + P.BESS["lca"] * bat
            cost += w * c_iso; op += w * op_iso; lca += w * lca_iso
        res[f"lcofs_{key}"] = cost; res[f"co2op_{key}"] = op; res[f"co2lca_{key}"] = lca
        res[f"abate_{key}"] = (cost - lcofs_gas) / np.maximum((co2_gas - op) / 1000.0, 1e-9)  # $/t CO2
    # SMR (islanded, no resale of surplus)
    npa_smr = (need_PRM / need_LF) / P.SMR["elcc"]
    res["lcofs_smr"] = U(rng, P.SMR["lcoe_rng"], n) * P.SMR["cf_ref"] * npa_smr
    # deployment ceilings (nameplate -> UCAP)
    ceil_gas = U(rng, P.CEIL[H]["gas"], n) * g["elcc"]
    ceil_smr = U(rng, P.CEIL[H]["smr"], n) * P.SMR["elcc"]
    gap = tot
    smr_used = np.minimum(gap, ceil_smr)
    gas_used = np.minimum(gap - smr_used, ceil_gas)
    res.update(served_smr=smr_used, served_gas=gas_used, residual=np.maximum(gap - smr_used - gas_used, 0),
               gas_nameplate_needed=(gap - smr_used) / g["elcc"])
    return res


def summ(a):
    a = np.asarray(a, dtype=float)
    p = np.nanpercentile(a, [10, 50, 90])
    return dict(p10=round(float(p[0]), 2), p50=round(float(p[1]), 2), p90=round(float(p[2]), 2))


def clean_table():
    import hourly_balance as HB
    out = {}
    for iso in HB.ISOS:
        cf = float(HB.PV[iso].mean())
        out[iso] = {}
        for (s, b) in P.HYBRID_DESIGNS:
            d = HB.dispatch(s, b, iso=iso, rte=0.89)
            out[iso][f"pv{s}_b{b}"] = (cf, d["pv_direct"], d["battery"], d["clean"])
    return out


def main():
    rng = np.random.default_rng(SEED)
    u = draw_u(N, rng)
    base = run(u)
    results = {"meta": dict(n_mc=N, seed=SEED, note="Model outputs from cited public inputs; see params_r1.py tags.")}
    results["demand"] = {s: {} for s in P.DEMAND["D2030"]}
    for s in P.DEMAND["D2030"]:
        r = run(u, scen=s)
        yi = list(r["years"])
        results["demand"][s] = dict(D2024=summ(r["D"][:, 0]), D2030=summ(r["D"][:, yi.index(2030)]),
                                    D2035=summ(r["D"][:, yi.index(2035)]), cagr_2024_2030=summ(100 * r["g1"]),
                                    need2030=summ(r[2030]["need"]), cdg2030=summ(r[2030]["gap"]),
                                    need2035=summ(r[2035]["need"]), cdg2035=summ(r[2035]["gap"]))
    for H in (2030, 2035):
        b = base[H]
        results[f"cdg_{H}"] = dict(
            national=summ(b["gap"]), need=summ(b["need"]), pct=summ(100 * b["gap"] / b["need"]),
            served_share_rho_eff=summ(1 - b["gap"] / b["need"]),
            by_iso={k: dict(gap=summ(v["gap"]), need=summ(v["need"]),
                            pct=summ(100 * v["gap"] / np.maximum(v["need"], 1e-9))) for k, v in b["per"].items()})
    # structural variants (same draws)
    variants = {
        "series_count (central)": dict(),
        "supply_only": dict(channels="supply"),
        "load_only": dict(channels="load"),
        "capacity_weighted": dict(variant="capacity"),
        "gas_only_supply": dict(variant="gas"),
        "ercot_share_0.30": dict(ercot_share=0.30),
        "policy_queue_reform_ERCOT_benchmark": dict(queue_override="ERCOT"),
        "policy_flex_50pct": dict(flex=0.5),
        "policy_flex_100pct": dict(flex=1.0),
        "policy_reform+flex100": dict(queue_override="ERCOT", flex=1.0),
        "policy_anticipatory_3to5yr": dict(advance=(3.0, 5.0)),
        "policy_anticipatory+flex100": dict(advance=(3.0, 5.0), flex=1.0),
        "load_only_anticipatory": dict(channels="load", advance=(3.0, 5.0)),
    }
    results["variants"] = {}
    for name, kw in variants.items():
        r = run(u, **kw)
        results["variants"][name] = {H: dict(cdg=summ(r[H]["gap"]), pct=summ(100 * r[H]["gap"] / r[H]["need"]))
                                     for H in (2030, 2035)}
    # queue curves (for reporting)
    results["queue_fit"] = {}
    for iso in ISOS:
        c, m, s = queue_curve(u[f"c_{iso}"], u[f"p3_{iso}"], u[f"p5_{iso}"], iso)
        results["queue_fit"][iso] = dict(c=summ(c), median_yr=summ(m), sigma=summ(s),
                                         p5_obs=round(P.QUEUE[iso]["k5"] / P.QUEUE[iso]["cov"] / P.QUEUE[iso]["n"], 3))
    # bypass
    clean = clean_table()
    results["hybrid_clean"] = {iso: {k: dict(pv_cf=round(v[0], 3), clean=round(v[3], 3)) for k, v in d.items()}
                               for iso, d in clean.items()}
    for H in (2030, 2035):
        cdg_iso = {k: v["gap"] for k, v in base[H]["per"].items()}
        bp = bypass(np.random.default_rng(SEED + H), N, cdg_iso, base["LF"], base["PRM"], H, clean=clean)
        gap = base[H]["gap"]
        results[f"bypass_{H}"] = {k: summ(v) for k, v in bp.items()}
        results[f"bypass_{H}"]["residual_pct_of_gap"] = summ(100 * bp["residual"] / np.maximum(gap, 1e-9))
        results[f"bypass_{H}"]["residual_pct_of_need"] = summ(100 * bp["residual"] / base[H]["need"])
    for name, kw in (("load_only", dict(channels="load")), ("supply_only", dict(channels="supply")),
                     ("policy_anticipatory+flex100", dict(advance=(3.0, 5.0), flex=1.0))):
        rv = run(u, **kw)
        for H in (2030, 2035):
            cdg_iso = {k: v["gap"] for k, v in rv[H]["per"].items()}
            bp = bypass(np.random.default_rng(SEED + H), N, cdg_iso, rv["LF"], rv["PRM"], H, clean=clean)
            results.setdefault("bypass_variants", {})[f"{name}_{H}"] = dict(
                served_gas=summ(bp["served_gas"]), served_smr=summ(bp["served_smr"]), residual=summ(bp["residual"]),
                residual_pct_of_need=summ(100 * bp["residual"] / rv[H]["need"]),
                gas_nameplate_needed=summ(bp["gas_nameplate_needed"]))
    # hourly firmness check: share of days on which gas must reach full load
    import hourly_balance as HB
    results["firmness_check"] = HB.firmness_table([(2.0, 1.0), (3.0, 1.5), (6.0, 4.0)])
    # validation (PJM, peak growth before reserve margin vs PJM 2026 large-load adjustments)
    for H, pjm_fc in ((2030, 39.0), (2035, 69.0)):
        peak = base[H]["per"]["PJM"]["need"] / base["PRM"]
        results.setdefault("validation", {})[f"PJM_{H}"] = dict(
            model_peak_growth_GW=summ(peak), pjm_large_load_adjustment_GW=pjm_fc,
            note="PJM Jan-2026 forecast, LAS 23 Jan 2026 slide 27 (chart read, all large loads)")
    yi = list(base["years"])
    results["validation"]["national_2030_TWh_vs_benchmarks"] = dict(
        model_central=summ(base["D"][:, yi.index(2030)]), IEA_2030_US_S=P.DEMAND["IEA_2030_US"],
        EPRI_2030=[383, 596, 793], LBNL_2030=[521, 649, 843])
    os.makedirs(DATA, exist_ok=True)
    json.dump(results, open(os.path.join(DATA, "results_r1.json"), "w"), indent=1)
    return results, base, u


if __name__ == "__main__":
    import time
    t = time.time()
    r, _, _ = main()
    print(json.dumps({k: r[k] for k in ("cdg_2030", "cdg_2035")}, indent=1)[:3000])
    print(json.dumps(r["variants"], indent=0)[:2500])
    print(json.dumps(r["queue_fit"], indent=0))
    print(json.dumps(r["bypass_2030"], indent=0)[:2500])
    print(json.dumps(r["validation"], indent=0))
    print("sec", round(time.time() - t, 1))
