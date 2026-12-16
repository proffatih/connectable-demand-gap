#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Connectable Demand Gap -- model engine (parameter-agnostic). All numbers live in params_r1.py.

Structure:
 1. Demand: scenario paths calibrated to published anchors (CAGR derived, not chosen).
 2. Firm need: annual increments dNeed_y = dD_y / (8760 LF) * PRM.
 3. Connectable share rho is ESTIMATED as a stock-flow of annual increments through two channels:
      load channel   : large-load service request filed a years ahead, lead time L ~ LogN(mL, sL)
      supply channel : share (1-h) of the increment needs NEW accredited supply through the
                       generator queue: completion c (Beta) x duration G ~ LogN(mG, sG)
      P(served by H | increment in year y) = F_L(H-y+a) * [h + (1-h) c F_G(H-y+a)]
    CDG_i(H) = sum_y dNeed_{i,y} * (1 - P).
 4. Bypass = FIRM-SERVICE configurations, each delivering the same flat load in every hour:
    firmness is provided by dispatchable capacity sized to peak x reserve factor / accreditation;
    PV+battery change only the energy mix (hourly balance, hourly_balance.py). Levelised cost of
    firm service (LCOFS, $/MWh delivered) = annualised capex + FOM + fuel/VOM over delivered MWh.
 5. Deployment ceilings per horizon; residual unserved gap reported for both horizons.
 6. Policy cases are explicit parameter shifts; Sobol global sensitivity.
"""
import numpy as np
from scipy.stats import norm

HOURS = 8760.0


def crf(r, n):
    return r * (1 + r) ** n / ((1 + r) ** n - 1)


def lognorm_cdf(t, median, sigma):
    t = np.maximum(np.asarray(t, dtype=float), 1e-9)
    return norm.cdf((np.log(t) - np.log(median)) / sigma)


# ------------------------------------------------------------------ demand
def demand_path(D0, g1, g2, y0=2024, y_mid=2030, y_end=2035):
    """Annual demand (TWh) y0..y_end; CAGR g1 to y_mid, g2 after. Vectorised over draws."""
    years = np.arange(y0, y_end + 1)
    D0 = np.atleast_1d(D0)[:, None]; g1 = np.atleast_1d(g1)[:, None]; g2 = np.atleast_1d(g2)[:, None]
    k1 = np.minimum(years - y0, y_mid - y0)[None, :]
    k2 = np.maximum(years - y_mid, 0)[None, :]
    return years, D0 * (1 + g1) ** k1 * (1 + g2) ** k2


def firm_need_increments(D, LF, PRM):
    """GW of firm need added each year (first column = 0)."""
    peak = D * 1000.0 / HOURS / np.atleast_1d(LF)[:, None]
    inc = np.diff(peak, axis=1, prepend=peak[:, :1])
    return np.maximum(inc, 0) * np.atleast_1d(PRM)[:, None]


# ------------------------------------------------------------------ connectable share
def served_prob(H, years, a, mL, sL, h, c, mG, sG):
    """P(increment arising in year y is served by horizon H). Arrays broadcast (draws, years)."""
    a = np.atleast_1d(a)[:, None]
    t = (H - years[None, :]) + a          # time available since request
    FL = lognorm_cdf(t, np.atleast_1d(mL)[:, None], np.atleast_1d(sL)[:, None])
    FG = lognorm_cdf(t, np.atleast_1d(mG)[:, None], np.atleast_1d(sG)[:, None])
    h = np.atleast_1d(h)[:, None]; c = np.atleast_1d(c)[:, None]
    P = FL * (h + (1 - h) * c * FG)
    return np.where(years[None, :] <= H, P, 0.0)


def cdg(H, years, inc_iso, share, a, mL, sL, h, c, mG, sG):
    """inc_iso: national increments (draws, years) x ISO share. Returns CDG (draws,), need (draws,)."""
    mask = (years <= H)[None, :]
    inc = inc_iso * share
    P = served_prob(H, years, a, mL, sL, h, c, mG, sG)
    need = np.sum(inc * mask, axis=1)
    gap = np.sum(inc * mask * (1 - P), axis=1)
    return gap, need


# ------------------------------------------------------------------ firm-service bypass
def lcofs_dispatchable(capex_kw, fom_kw_yr, vom_mwh, hr_mmbtu_mwh, fuel_usd_mmbtu, wacc, life,
                       nameplate_per_avg, energy_share=1.0):
    """$ per MWh of flat load delivered. nameplate_per_avg = installed kW per kW of AVERAGE load
    (peak/avg x redundancy). energy_share = share of load energy produced by this unit."""
    fixed = (crf(wacc, life) * capex_kw + fom_kw_yr) * nameplate_per_avg      # $/yr per kW-avg
    var = (vom_mwh + hr_mmbtu_mwh * fuel_usd_mmbtu) * energy_share * HOURS / 1000.0  # $/yr per kW-avg
    return (fixed + var) / (HOURS / 1000.0)


def lcofs_storage_pv(pv_capex_kw, pv_fom, pv_life, b_capex_kwh, b_fom_kw, b_life, b_hours, wacc,
                     pv_kwp_per_kw, b_kw_per_kw):
    fixed = (crf(wacc, pv_life) * pv_capex_kw + pv_fom) * pv_kwp_per_kw \
        + (crf(wacc, b_life) * b_capex_kwh * b_hours + b_fom_kw) * b_kw_per_kw
    return fixed / (HOURS / 1000.0)


def co2_per_mwh(gas_share, hr, ef_kg_mmbtu=53.06, upstream_g_kwh=0.0, clean_lc_g_kwh=0.0):
    """g CO2(e) per kWh delivered. Operational: hr [MMBtu/MWh] x EF [kg/MMBtu] = kg/MWh = g/kWh."""
    return gas_share * (hr * ef_kg_mmbtu + upstream_g_kwh) + (1 - gas_share) * clean_lc_g_kwh


def merit_fill(gap, options, order):
    """options[k] = dict(ceiling=(draws,), cost=(draws,), co2=(draws,), shares_gas=bool).
    Options in `order` fill the gap; options flagged shares_gas draw on one common gas-equipment
    ceiling (hybrid PV+BESS still needs firm gas capacity). Returns used GW per option and residual."""
    rem = gap.copy()
    used = {}
    gas_left = None
    for k in order:
        o = options[k]
        cap = o["ceiling"]
        if o.get("shares_gas"):
            if gas_left is None:
                gas_left = o["gas_pool"].copy()
            cap = np.minimum(cap, gas_left)
        take = np.clip(np.minimum(rem, cap), 0, None)
        used[k] = take
        rem = rem - take
        if o.get("shares_gas"):
            gas_left = gas_left - take
    served = sum(used.values())
    wavg = lambda key: np.where(served > 0, sum(used[k] * options[k][key] for k in order) /
                                np.maximum(served, 1e-12), np.nan)
    return used, np.maximum(rem, 0), wavg("cost"), wavg("co2")
