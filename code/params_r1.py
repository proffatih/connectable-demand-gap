#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Every numeric input, with its source tag (listed in Supplementary Table S1).
(V = read in primary document; V-derived = computed from a primary data file; S = secondary
outlet quoting a blocked primary; A = declared modelling ASSUMPTION, varied in the Sobol analysis).
"""

# ---------------------------------------------------------------- 1. demand (TWh/yr, US data centers)
DEMAND = dict(
    D2024=(177.0, 192.0),            # V: EPRI 2026 p.5 (177-192); LBNL-2001758 p.8 (192)
    D2030={                           # V: EPRI 2026 p.17 (383/596/793); LBNL-2001758 Table 2 (521 / 649 / 843)
        "Low": (383.0, 521.0),        #    Low  = [EPRI Low, LBNL compounded low]
        "Central": (596.0, 649.0),    #    Central = [EPRI Medium, LBNL Reference]
        "High": (793.0, 843.0)},      #    High = [EPRI High, LBNL compounded high]
    IEA_2030_US=430.0,                # S: IEA (2025) as quoted by LBNL-2001758 p.11 -- external benchmark only
    g_2030_2035=(0.05, 0.121),        # A (upper bound V-derived: PJM 2026 load forecast large-load adjustment
                                      #    39 GW (2030) -> 69 GW (2035) = 12.1 %/yr, slide 27); lower bound A
)
LOAD_FACTOR = (0.88, 0.94)            # V: EPRI 2026 p.14 -- hyperscale load at 88-94 % of realised peak
PRM = (1.114, 1.174)                  # V centre 1.144: PJM 2027/28 BRA cleared reserve margin 14.4 %; +/-3 pp A

# ---------------------------------------------------------------- 2. ISO shares of 2024->2030 DC growth
# V-derived: EPRI 2026 Table 2 (state nominal IT capacity) mapped to ISOs; Low / Medium / High scenarios
SHARES = {
    #          Low    Medium  High
    "PJM":   (0.434, 0.441, 0.423),
    "ERCOT": (0.082, 0.120, 0.145),
    "MISO":  (0.181, 0.164, 0.162),
    "SPP":   (0.019, 0.011, 0.009),
    "CAISO": (0.010, 0.014, 0.017),
    "Other": (0.274, 0.249, 0.244),   # NYISO + ISO-NE + Southeast + West
}
ERCOT_SHARE_SENS = (0.12, 0.30)       # S/V: ERCOT & Oncor large-load queues imply higher share (sensitivity)

# ---------------------------------------------------------------- 3. supply channel: generator queue
# V-derived from LBNL Queued Up data file through 2025 (CC BY 4.0), cohort of requests 2010-2020:
# n requests, k3 = reached COD within 3 yr, k5 = within 5 yr (among operational projects WITH a
# valid on_date), kop = operational at any time, cov = share of operational projects with a valid
# on_date. The model scales k3, k5 by 1/cov so that time-bounded and final completion refer to the
# same set of projects. 'Other' uses the all-US row (cov 0.73).
QUEUE = {
    "PJM":   dict(n=4353, k3=288, k5=478, kop=718, cov=1.00),
    "ERCOT": dict(n=1199, k3=86,  k5=259, kop=345, cov=0.99),
    "MISO":  dict(n=1713, k3=81,  k5=191, kop=226, cov=0.98),
    "SPP":   dict(n=1130, k3=64,  k5=122, kop=176, cov=0.99),
    "CAISO": dict(n=1368, k3=16,  k5=51,  kop=141, cov=0.97),
    "Other": dict(n=16110, k3=657, k5=1337, kop=2645, cov=0.73),
}
# capacity-weighted lower bounds of p(<=5 yr) (V-derived), used in a structural variant
P5_CAPACITY = {"PJM": 0.053, "ERCOT": 0.193, "MISO": 0.113, "SPP": 0.081, "CAISO": 0.009, "Other": 0.061}
# gas-only count-based p(<=5 yr) (V-derived, scaled) -- structural variant 'gas supply'
P5_GAS = {"PJM": 0.307, "ERCOT": 0.298, "MISO": 0.215, "SPP": 0.283, "CAISO": 0.118, "Other": 0.269}

ADVANCE_YEARS = (1.0, 3.0)            # A anchored by V: DC build+ramp 12-24 months (NLR 2026 p.iv);
                                      #   PJM minimum 36-month ramp (PJM LAS 23 Jan 2026 slide 25)
HEADROOM = (0.0, 0.25)                # A: share of new DC peak met by existing accredited surplus (PJM
                                      #   2027/28 BRA cleared at the price cap, reserve 14.4 % -> little surplus)

# ---------------------------------------------------------------- 4. load channel: large-load service
LOAD_LEAD_MEDIAN = (3.0, 5.0)         # V: utility reinforcement 3-5 yr (NLR/TP-6A40-96783 p.iv); Dominion:
                                      #   study 9-12 months + energisation ~3 yr after equipment order (letter to PJM)
LOAD_LEAD_SIGMA = (0.2, 0.5)          # A (log-sd of lead time)

# ---------------------------------------------------------------- 5. bypass: firm-service configurations
WACC = (0.07, 0.09)                   # A
GAS = dict(                           # simple-cycle / aeroderivative class (what is available before 2030)
    capex=(1100.0, 1650.0),           # V: Lazard LCOE+ 2026 p.28, gas peaking $/kW
    fom=(10.0, 17.0),                 # V: Lazard 2026 p.28, $/kW-yr
    hr=(10.275, 11.175),              # V: Lazard 2026 p.28, MMBtu/MWh
    fuel=(3.0, 4.5),                  # A centred on V: Lazard 2026 gas price $3.45/MMBtu
    life=(20.0, 30.0),                # A
    elcc=(0.61, 0.77),                # V: PJM 2027/28 ELCC gas CT 61 %, CT dual-fuel 77 %
    co2_op=(468.0, 581.0),            # V-derived (reference only; the model uses hr x 52.91): EIA EPA Table 8.2: recip 468, SCGT 581 g/kWh
    upstream=71.0,                    # V: NREL 2021 LCA update, non-combustion gas 71 g/kWh (life-cycle variant)
)
PV = dict(lcoe=(40.0, 98.0),          # V: Lazard 2026 p.7, utility PV unsubsidised $/MWh (applied to all PV output)
          lca=43.0)                   # V: NREL 2021 LCA, PV 43 g/kWh
BESS = dict(capex_kwh=(270.0, 365.0), # V: Lazard 2026 p.38, 4-h BESS $/kWh
            om_kwh=(3.75, 7.75),      # V: Lazard 2026 p.38, $/kWh-yr
            rte=(0.86, 0.92),         # V: Lazard 2026 p.38
            life=(15.0, 20.0),        # A
            lca=33.0, hours=4.0)      # V: NREL 2021, 33 g/kWh delivered excl. charging
SMR = dict(lcoe=214.0, lcoe_rng=(180.0, 260.0),  # V: Lazard 2026 illustrative SMR $214/MWh; range A
           cf_ref=0.90, elcc=0.95, lca=13.0)     # A (cf_ref); V: PJM nuclear ELCC 95 %; NREL nuclear 13 g/kWh
# deployment ceilings, GW NAMEPLATE available to data centers by the horizon
CEIL = {
    2030: dict(gas=(16.0, 32.0),      # lower V-derived: GE Vernova ~20 % of 20-24 GW/yr deliveries to DCs,
                                      #   2026-2029 (2Q-2026 call); upper A (other OEMs, aeroderivatives, recips)
               smr=(0.0, 0.4)),       # V/S: Natrium 345 MWe + Hermes-2 50 MW targets 2030; no US SMR licensed
    2035: dict(gas=(43.0, 86.0),      # lower V-derived: + 2030-34 at 24-30 GW/yr x 20 %; upper A (x2)
               smr=(0.4, 1.5)),       # S/A: + Kairos 500 MW (2035), Clinch River 300, Cascade 320 (COD unverified)
}
# hybrid design for the BTM PV+BESS+gas configuration (kWp PV and kW battery per kW of average load)
HYBRID_DESIGNS = [(1.0, 0.0), (2.0, 1.0), (3.0, 1.5)]

# ---------------------------------------------------------------- 6. policy cases
FLEX = dict(curtail_share=(0.0025, 0.01),   # V: Norris et al. 2025 (NI R 25-01): 76 GW @0.25 %, 98 @0.5 %, 126 @1 %
            headroom_gw=(76.0, 126.0),
            hours=(85.0, 366.0))
SCC_USD_T = 190.0                     # carbon price for abatement comparison -- verify source before use
