#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Hourly energy balance for a behind-the-meter (BTM) hybrid that serves a FLAT data-center
load firmly: PV (single-axis) + Li-ion battery + gas backup sized to the full load.

Purpose: a consistent definition of firm-equivalent supply and an explicit
energy balance (solar+storage cannot serve a continuous load alone; storage needs charging
energy). Here every configuration delivers the same service -- 1 MW average load, every hour
-- and only the ENERGY MIX differs. Firmness is provided by gas (or SMR) capacity sized to peak.

Input: data/pvgis/pv_hourly.npz (kW per kWp, PVGIS-NSRDB 2011-2015, fetched by fetch_pvgis.py).
"""
import os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PV = np.load(os.path.join(HERE, "..", "data", "pvgis", "pv_hourly.npz"))
ISOS = list(PV.files)


def dispatch(pv_kwp_per_kw, batt_kw_per_kw, hours=4.0, rte=0.86, pv=None, iso="PJM", load=1.0):
    """Greedy dispatch: PV -> load; surplus PV -> battery; deficit <- battery <- gas.
    Returns dict of energy shares (per unit load energy). Round-trip efficiency split
    symmetrically (sqrt) between charge and discharge."""
    p = (PV[iso] if pv is None else pv).astype(np.float64) * pv_kwp_per_kw
    emax = batt_kw_per_kw * hours
    pmax = batt_kw_per_kw
    eta = np.sqrt(rte)
    soc = 0.5 * emax
    pv_direct = batt_out = gas = curtail = 0.0
    for x in p:
        direct = min(x, load)
        pv_direct += direct
        surplus = x - direct
        deficit = load - direct
        if surplus > 0:
            ch = min(surplus, pmax, (emax - soc) / eta)
            soc += ch * eta
            curtail += surplus - ch
        if deficit > 0:
            dis = min(deficit, pmax, soc * eta)
            soc -= dis / eta
            batt_out += dis
            gas += deficit - dis
    n = p.size
    E = load * n
    return dict(pv_direct=pv_direct / E, battery=batt_out / E, gas=gas / E,
                clean=(pv_direct + batt_out) / E, curtailed=curtail / E, hours=n)


def firmness_table(designs, rte=0.89):
    """Share of days on which the dispatchable unit must deliver >= 99 % of load in some hour."""
    out = {}
    for iso in ISOS:
        out[iso] = {}
        for s, b in designs:
            p = PV[iso].astype(np.float64) * s
            emax, eta, soc = b * 4.0, np.sqrt(rte), b * 2.0
            gas = np.zeros(p.size)
            for i, x in enumerate(p):
                d = min(x, 1.0); sur = x - d; de = 1.0 - d
                if sur > 0:
                    soc += min(sur, b, (emax - soc) / eta) * eta
                if de > 0:
                    dis = min(de, b, soc * eta); soc -= dis / eta; gas[i] = de - dis
            days = gas.reshape(-1, 24).max(axis=1)
            out[iso][f"pv{s}_b{b}"] = dict(max_gas=round(float(gas.max()), 3),
                                           days_full_gas_pct=round(100 * float((days >= 0.99).mean()), 1))
    return out


def clean_fraction_table(pv_grid=(0.0, 1.0, 1.5, 2.0, 2.5, 3.0), batt_grid=(0.0, 0.5, 1.0, 1.5)):
    out = {}
    for iso in ISOS:
        out[iso] = {}
        for s in pv_grid:
            for b in batt_grid:
                if s == 0 and b > 0:
                    continue
                out[iso][(s, b)] = dispatch(s, b, iso=iso)
    return out


if __name__ == "__main__":
    import json, time
    t = time.time()
    tab = clean_fraction_table()
    res = {iso: {f"pv{s}_b{b}": {k: round(v, 4) for k, v in d.items()} for (s, b), d in t_.items()}
           for iso, t_ in tab.items()}
    os.makedirs(os.path.join(HERE, "..", "data"), exist_ok=True)
    json.dump(res, open(os.path.join(HERE, "..", "data", "hybrid_clean_fraction.json"), "w"), indent=1)
    for iso in ISOS:
        print(iso, {k: round(v["clean"], 3) for k, v in res[iso].items() if k in ("pv1.0_b0.0", "pv2.0_b1.0", "pv3.0_b1.5")})
    print("sec", round(time.time() - t, 1))
