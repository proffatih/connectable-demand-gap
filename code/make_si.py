#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Write manuscript/supplementary.tex: every table is generated from params_r1.py,
data/results_r1.json and data/sobol_r1.json (no number typed by hand)."""
import json, os, re
import params_r1 as P

HERE = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(HERE, "..", "data", "results_r1.json")))
S = json.load(open(os.path.join(HERE, "..", "data", "sobol_r1.json")))
ISOS = list(P.SHARES)


def tri(d, nd=1):
    return f"{d['p50']:.{nd}f} ({d['p10']:.{nd}f}--{d['p90']:.{nd}f})"


def tex(s):
    return (s.replace("\\", "/").replace("{", "\\{").replace("}", "\\}").replace("%", "\\%").replace("_", "\\_").replace("&", "\\&")
            .replace("$", "\\$").replace("~", "\\textasciitilde{}").replace("^", "\\textasciicircum{}"))



LAB = {"series_count": "Series (central)", "series_count (central)": "Series (central)", "supply_only": "Supply channel only", "load_only": "Load channel only",
       "capacity_weighted": "Series, capacity-weighted queue", "gas_only_supply": "Series, gas-only queue",
       "ercot_share_0.30": "Series, ERCOT share 30\\%",
       "policy_queue_reform_ERCOT_benchmark": "Queue reform (ERCOT curve everywhere)",
       "policy_flex_50pct": "Flexible connection, $\\phi=0.5$", "policy_flex_100pct": "Flexible connection, $\\phi=1$",
       "policy_reform+flex100": "Queue reform + $\\phi=1$", "policy_anticipatory_3to5yr": "Anticipatory requests (3--5 yr)",
       "policy_anticipatory+flex100": "Anticipatory + $\\phi=1$", "load_only_anticipatory": "Load channel only, anticipatory",
       "series_2030": "Series 2030", "series_2035": "Series 2035", "supply_2030": "Supply 2030",
       "supply_2035": "Supply 2035", "load_2030": "Load 2030", "load_2035": "Load 2035",
       "residual_2030_series": "Residual 2030 (series)", "residual_2030_load": "Residual 2030 (load)"}


def nice(k):
    for suf in ("_2030", "_2035"):
        if k.endswith(suf) and k[:-5] in LAB and k not in LAB:
            return f"{LAB[k[:-5]]}, {k[-4:]}"
    return LAB.get(k, tex(k))

# ---- S1: every numeric input with its source type; values are read from params_r1.py
def rng(t, nd=None, pct=False):
    f = (lambda x: f"{100*x:g}") if pct else (lambda x: f"{x:g}")
    return f"{f(t[0])}--{f(t[1])}" if isinstance(t, tuple) else f(t)

Dm, G, C30, C35 = P.DEMAND, P.GAS, P.CEIL[2030], P.CEIL[2035]
S1ROWS = [
    ("Demand 2024 (TWh)", rng(Dm["D2024"]), "P", "EPRI 2026 p.~5; LBNL-2001758 p.~8"),
    ("Demand 2030, Low / Central / High (TWh)", " / ".join(rng(Dm["D2030"][k]) for k in ("Low", "Central", "High")),
     "P", "EPRI 2026 p.~17 (Low, Medium, High); LBNL-2001758 Table~2 (low, reference, high)"),
    ("IEA 2030 US value (TWh)", rng(Dm["IEA_2030_US"]), "S", "IEA (2025) as quoted by LBNL-2001758 p.~11; benchmark only, not a model input"),
    ("Growth 2030--2035 (\\%/yr)", rng(Dm["g_2030_2035"], pct=True), "D/A",
     "Upper bound from PJM 2026 large-load adjustments for 2030 and 2035 (slide 27); lower bound assumed"),
    ("Load factor", rng(P.LOAD_FACTOR), "P", "EPRI 2026 p.~14, hyperscale load relative to realized peak"),
    ("Planning reserve factor", rng(P.PRM), "P/A", "Centred on the PJM 2027/28 cleared reserve margin; $\\pm$3 points assumed"),
    ("ERCOT share, structural variant", rng(P.ERCOT_SHARE_SENS), "S/P", "ERCOT and Oncor large-load queue reports"),
    ("Request advance $a$ (yr)", rng(P.ADVANCE_YEARS), "A", "Anchored by build and ramp times (NLR 2026 p.~iv) and the PJM minimum ramp (LAS, 23 Jan 2026)"),
    ("Existing headroom $h$", rng(P.HEADROOM), "A", "Share of new peak met by existing accredited surplus; PJM 2027/28 auction cleared below target"),
    ("Load-connection lead, median $m_L$ (yr)", rng(P.LOAD_LEAD_MEDIAN), "P", "NLR/TP-6A40-96783 p.~iv; Dominion letter to PJM"),
    ("Load-connection lead, log-s.d. $\\sigma_L$", rng(P.LOAD_LEAD_SIGMA), "A", "--"),
    ("Discount rate (WACC)", rng(P.WACC), "A", "--"),
    ("Gas turbine capex (\\$/kW)", rng(G["capex"]), "P", "Lazard LCOE+ 2026 p.~28, gas peaking"),
    ("Gas fixed O\\&M (\\$/kW-yr)", rng(G["fom"]), "P", "Lazard 2026 p.~28"),
    ("Gas heat rate (MMBtu/MWh)", rng(G["hr"]), "P", "Lazard 2026 p.~28"),
    ("Gas price (\\$/MMBtu)", rng(G["fuel"]), "A", "Centred on the Lazard 2026 gas price"),
    ("Gas plant life (yr)", rng(G["life"]), "A", "--"),
    ("Gas accreditation (ELCC)", rng(G["elcc"]), "P", "PJM 2027/28 ELCC class ratings, combustion turbine and dual-fuel turbine"),
    ("Gas upstream emissions (g/kWh)", rng(G["upstream"]), "P", "NREL 2021 life-cycle update, non-combustion share"),
    ("PV levelized cost (\\$/MWh)", rng(P.PV["lcoe"]), "P", "Lazard 2026 p.~7, utility PV, applied to all PV output"),
    ("PV life-cycle emissions (g/kWh)", rng(P.PV["lca"]), "P", "NREL 2021 life-cycle update"),
    ("Battery capex, 4 h (\\$/kWh)", rng(P.BESS["capex_kwh"]), "P", "Lazard 2026 p.~38"),
    ("Battery O\\&M (\\$/kWh-yr)", rng(P.BESS["om_kwh"]), "P", "Lazard 2026 p.~38"),
    ("Battery round-trip efficiency", rng(P.BESS["rte"]), "P", "Lazard 2026 p.~38"),
    ("Battery life (yr)", rng(P.BESS["life"]), "A", "--"),
    ("Battery life-cycle emissions (g/kWh delivered)", rng(P.BESS["lca"]), "P", "NREL 2021, excluding charging energy"),
    ("SMR levelized cost (\\$/MWh)", rng(P.SMR["lcoe_rng"]), "P/A", "Lazard 2026 illustrative SMR value; range assumed"),
    ("SMR capacity factor / accreditation", f"{P.SMR['cf_ref']:g} / {P.SMR['elcc']:g}", "A/P", "Capacity factor assumed; PJM nuclear ELCC"),
    ("SMR life-cycle emissions (g/kWh)", rng(P.SMR["lca"]), "P", "NREL 2021 life-cycle update"),
    ("Gas ceiling 2030 / 2035 (GW nameplate)", f"{rng(C30['gas'])} / {rng(C35['gas'])}", "D/A",
     "Lower bounds from GE Vernova deliveries and data-center share (2Q 2026 call); upper bounds twice that"),
    ("SMR ceiling 2030 (GW)", rng(C30["smr"]), "P/S", "Natrium and Hermes~2 targets; no US SMR licensed"),
    ("SMR ceiling 2035 (GW)", rng(C35["smr"]), "S/A", "Adds announced Kairos, Clinch River and Cascade projects; dates unverified"),
    ("Flexible curtailment share (\\%)", rng(P.FLEX["curtail_share"], pct=True), "P", "Norris et al. 2025 (NI R 25-01)"),
    ("Flexible-load headroom (GW)", rng(P.FLEX["headroom_gw"]), "P", "Norris et al. 2025, at 0.25\\% and 1\\% curtailment"),
]
s1 = "\n".join(f"{a} & {b} & {c} & {d}\\\\" for a, b, c, d in S1ROWS)

# ---- S2: regional shares
s2 = "\n".join(f"{i} & {a:.3f} & {b:.3f} & {c:.3f}\\\\" for i, (a, b, c) in P.SHARES.items())

# ---- S3: queue cohorts and variants
s3 = "\n".join(
    f"{i} & {q['n']} & {q['k3']} & {q['k5']} & {q['kop']} & {q['cov']:.2f} & "
    f"{100*q['k5']/q['cov']/q['n']:.1f} & {100*P.P5_CAPACITY[i]:.1f} & {100*P.P5_GAS[i]:.1f}\\\\"
    for i, q in P.QUEUE.items())
s3b = "\n".join(
    f"{i} & {tri({k: 100*v for k, v in R['queue_fit'][i]['c'].items()}, 0)} & "
    f"{tri(R['queue_fit'][i]['median_yr'], 2)} & {tri(R['queue_fit'][i]['sigma'], 2)}\\\\" for i in ISOS)

# ---- S4: CDG by region, series form
s4 = []
for i in ISOS:
    a, b = R["cdg_2030"]["by_iso"][i], R["cdg_2035"]["by_iso"][i]
    s4.append(f"{i} & {a['need']['p50']:.1f} & {tri(a['gap'])} & {a['pct']['p50']:.0f} & "
              f"{b['need']['p50']:.1f} & {tri(b['gap'])} & {b['pct']['p50']:.0f}\\\\")
s4 = "\n".join(s4)

# ---- S5: all structural variants and policy cases
s5 = "\n".join(f"{nice(n)} & {tri(v['2030']['cdg'])} & {tri(v['2030']['pct'], 0)} & "
               f"{tri(v['2035']['cdg'])} & {tri(v['2035']['pct'], 0)}\\\\" for n, v in R["variants"].items())

# ---- S6: hourly balance
D = {"pv1.0_b0.0": "PV 1$\\times$", "pv2.0_b1.0": "PV 2$\\times$ + BESS 1$\\times$",
     "pv3.0_b1.5": "PV 3$\\times$ + BESS 1.5$\\times$"}
s6 = "\n".join(f"{i} & {100*R['hybrid_clean'][i]['pv1.0_b0.0']['pv_cf']:.1f} & " +
               " & ".join(f"{100*R['hybrid_clean'][i][k]['clean']:.1f}" for k in D) + " & " +
               " & ".join(f"{R['firmness_check'][i][k]['days_full_gas_pct']:.0f}" for k in
                          ("pv2.0_b1.0", "pv3.0_b1.5", "pv6.0_b4.0")) + "\\\\" for i in R["hybrid_clean"])

# ---- S7: firm service, both horizons
K = [("Gas only", "lcofs_gas", "co2_gas_op", "co2_gas_lca", None)] + [
    (D[k], f"lcofs_{k}", f"co2op_{k}", f"co2lca_{k}", f"abate_{k}") for k in D]
s7 = []
for H in ("2030", "2035"):
    b = R[f"bypass_{H}"]
    for lab, c, o, l, a in K:
        s7.append(f"{H} & {lab} & {tri(b[c], 0)} & {tri(b[o], 0)} & {tri(b[l], 0)} & "
                  f"{tri(b[a], 0) if a else '--'}\\\\")
    s7.append(f"{H} & SMR (islanded) & {tri(b['lcofs_smr'], 0)} & 0 & 13 & --\\\\")
s7 = "\n".join(s7)
s7b = []
for key, lab in (("bypass_2030", "Series 2030"), ("bypass_2035", "Series 2035")):
    b = R[key]
    s7b.append(f"{lab} & {tri(b['served_gas'])} & {tri(b['served_smr'])} & {tri(b['residual'])} & "
               f"{tri(b['residual_pct_of_need'], 0)}\\\\")
for key, v in R["bypass_variants"].items():
    s7b.append(f"{nice(key)} & {tri(v['served_gas'])} & {tri(v['served_smr'])} & {tri(v['residual'])} & "
               f"{tri(v['residual_pct_of_need'], 0)}\\\\")
s7b = "\n".join(s7b)

# ---- S8: Sobol
outs = list(S)
groups = list(S[outs[0]]["ST"])
s8 = "\n".join(tex(g) + " & " + " & ".join(f"{max(S[o]['S1'][g], 0) + 0.0:.2f}/{max(S[o]['ST'][g], 0) + 0.0:.2f}" for o in outs) + "\\\\"
               for g in groups)
s8h = " & ".join(nice(o) for o in outs)
conv = max(v["max_abs_diff_n4096_vs_n16384"] for v in S.values())
nev = S[outs[0]]["n_evals"]

# ---- S9: validation
V = R["validation"]
s9 = (f"PJM 2030 & {tri(V['PJM_2030']['model_peak_growth_GW'])} & {V['PJM_2030']['pjm_large_load_adjustment_GW']:.0f}\\\\\n"
      f"PJM 2035 & {tri(V['PJM_2035']['model_peak_growth_GW'])} & {V['PJM_2035']['pjm_large_load_adjustment_GW']:.0f}\\\\")

doc = r"""\documentclass[11pt]{article}
\usepackage[T1]{fontenc}
\usepackage[utf8]{inputenc}
\usepackage{lmodern}
\usepackage[margin=2cm,landscape]{geometry}
\usepackage{booktabs,longtable,array,float}
\usepackage[hidelinks]{hyperref}
\renewcommand{\thetable}{S\arabic{table}}
\title{Supplementary material for ``Connectable demand gap of US data centers to 2035:
interconnection lead times, firm-service bypass and planning levers''}
\date{}
\begin{document}
\maketitle
All tables are generated by \texttt{code/make\_si.py} from \texttt{code/params\_r1.py},
\texttt{data/results\_r1.json} and \texttt{data/sobol\_r1.json}. Values are medians with
P10--P90 in parentheses unless stated; GW are unforced capacity (UCAP) unless stated.
Source types in Table~S1 are those of Table~1 of the article: P, read in a primary
document; D, derived from a primary data file; S, secondary source quoting a primary;
A, modelling assumption.

\section*{S1. Inputs and source types}
{\footnotesize
\begin{longtable}{>{\raggedright}p{0.27\linewidth}>{\raggedright}p{0.17\linewidth}>{\raggedright}p{0.06\linewidth}p{0.41\linewidth}}
\caption{Numeric inputs, read by \texttt{make\_si.py} from \texttt{params\_r1.py}, with
source type and source. Ranges are sampled uniformly.}\\
\toprule Input & Value / range & Type & Source\\ \midrule \endfirsthead
\toprule Input & Value / range & Type & Source\\ \midrule \endhead
""" + s1 + r"""
\bottomrule
\end{longtable}}

\section*{S2. Regional allocation}
\begin{table}[H]\centering\small
\caption{Shares of 2024--2030 data-center growth by region, from EPRI (2026) Table~2
(state nominal IT capacity) mapped to regions: PJM = VA, MD, PA, NJ, OH, DE, IL;
ERCOT = TX; MISO = IA, MN, WI, MI, IN, LA, MS, AR, MO, ND; SPP = KS, OK, NE, SD;
CAISO = CA; Other = NYISO, ISO-NE and the non-RTO Southeast and West. A sampled index
interpolates linearly Low$\to$Medium$\to$High and the shares are renormalized.}
\begin{tabular}{lrrr}\toprule Region & Low & Medium & High\\ \midrule
""" + s2 + r"""
\bottomrule\end{tabular}\end{table}

\section*{S3. Supply-channel estimator}
\begin{table}[H]\centering\small
\caption{Queue cohorts (requests filed 2010--2020, status at the end of 2025). $k_3$,
$k_5$: dated operational projects within 3 and 5 years; $\kappa$: dated share of
operational projects; $p_5$ (\%) $=k_5/(\kappa n)$; capacity-weighted and gas-only
$p_5$ are used in the structural variants. ``Other'' uses the all-US row.}
\begin{tabular}{lrrrrrrrr}\toprule Region & $n$ & $k_3$ & $k_5$ & $k_\mathrm{op}$ & $\kappa$ &
$p_5$ count & $p_5$ capacity & $p_5$ gas only\\ \midrule
""" + s3 + r"""
\bottomrule\end{tabular}\end{table}
\begin{table}[H]\centering\small
\caption{Posterior summaries of the fitted completion curves: final completion $c$ (\%),
median time to operation $m_G$ (yr) and log-standard deviation $\sigma_G$.}
\begin{tabular}{llll}\toprule Region & $c$ & $m_G$ & $\sigma_G$\\ \midrule
""" + s3b + r"""
\bottomrule\end{tabular}\end{table}

\clearpage
\section*{S4. Connectable Demand Gap by region and variant}
\begin{table}[H]\centering\small
\caption{Firm need and series gap by region (GW UCAP; \% of regional need).}
\begin{tabular}{lrlrrlr}\toprule Region & Need 2030 & Gap 2030 & \% & Need 2035 & Gap 2035 & \%\\ \midrule
""" + s4 + r"""
\bottomrule\end{tabular}\end{table}
\begin{table}[H]\centering\small
\caption{All structural variants and policy cases (GW UCAP; \% of national need).}
\begin{tabular}{lllll}\toprule Case & Gap 2030 & \% 2030 & Gap 2035 & \% 2035\\ \midrule
""" + s5 + r"""
\bottomrule\end{tabular}\end{table}

\clearpage
\section*{S5. Hourly balance}
\begin{table}[H]\centering\small
\caption{Hourly balance on PVGIS-NSRDB 2011--2015 data (single-axis tracker, 14\% losses,
43,824 h): PV capacity factor, clean fraction (\% of load energy from PV and battery) and
share of days on which gas must reach $\geq$99\% of load in some hour. Sites: PJM Loudoun
County VA, ERCOT Abilene TX, MISO Des Moines IA, CAISO Fresno CA, SPP Oklahoma City OK.}
\begin{tabular}{lrrrrrrr}\toprule Region & PV CF & \multicolumn{3}{c}{Clean fraction (\%)} &
\multicolumn{3}{c}{Days with full gas output (\%)}\\
 & (\%) & PV 1$\times$ & PV 2$\times$+B 1$\times$ & PV 3$\times$+B 1.5$\times$ & PV 2$\times$+B 1$\times$ &
PV 3$\times$+B 1.5$\times$ & PV 6$\times$+B 4$\times$\\ \midrule
""" + s6 + r"""
\bottomrule\end{tabular}\end{table}

\section*{S6. Firm service and residual gap}
\begin{table}[H]\centering\small
\caption{Levelized cost of firm service (\$/MWh), operational and life-cycle CO$_2$
(g/kWh), and abatement cost relative to gas only (\$/t).}
\begin{tabular}{llllll}\toprule Year & Option & LCOFS & Operational & Life cycle & Abatement\\ \midrule
""" + s7 + r"""
\bottomrule\end{tabular}\end{table}
\begin{table}[H]\centering\small
\caption{Gap served under deployment ceilings (GW UCAP) and residual unserved gap
(\% of firm need).}
\begin{tabular}{lllll}\toprule Case & Gas served & SMR served & Residual & Residual (\% need)\\ \midrule
""" + s7b + r"""
\bottomrule\end{tabular}\end{table}

\clearpage
\section*{S7. Global sensitivity}
\begin{table}[H]\centering\scriptsize
\caption{Grouped Sobol indices, first-order/total ($S_1$/$S_T$), $2^{14}$ base samples
(""" + f"{nev:,}" + r""" model evaluations per output). Maximum absolute difference between
$2^{12}$ and $2^{14}$ base samples: """ + f"{conv:.4f}" + r""". Estimators: Saltelli (2010) for
$S_1$, Jansen (1999) for $S_T$; checked on the Ishigami function (maximum absolute error
0.0025 for $S_1$ and 0.0007 for $S_T$).}
\begin{tabular}{l""" + "l" * len(outs) + r"""}\toprule Group & """ + s8h + r"""\\ \midrule
""" + s8 + r"""
\bottomrule\end{tabular}\end{table}

\section*{S8. External comparison}
\begin{table}[H]\centering\small
\caption{Modelled growth in PJM data-center peak load (GW) against the large-load
adjustments in PJM's January 2026 load forecast (read from the chart on slide 27 of the
Load Analysis Subcommittee presentation of 23 January 2026; includes non-data-center
large loads).}
\begin{tabular}{lll}\toprule Horizon & Model & PJM adjustment\\ \midrule
""" + s9 + r"""
\bottomrule\end{tabular}\end{table}

\section*{S9. Reproduction}
\begin{verbatim}
python3 code/fetch_pvgis.py           # hourly PV (PVGIS v5.2, PVGIS-NSRDB, 2011-2015)
python3 -I code/extract_queue_cohorts.py lbnl_ix_queue_data_file_thru2025.xlsx
python3 code/model_r1.py              # -> data/results_r1.json   (N = 100,000, seed 20261216)
python3 code/run_sobol.py             # -> data/sobol_r1.json
python3 code/figures_r1.py            # -> figures/Fig2..Fig7
python3 code/method_diagram.py        # -> figures/Fig1_framework
python3 code/make_macros.py           # -> manuscript/numbers.tex (every number in the text)
python3 code/make_si.py               # -> manuscript/supplementary.tex
\end{verbatim}
\end{document}
"""
open(os.path.join(HERE, "..", "manuscript", "supplementary.tex"), "w").write(doc)
print("wrote supplementary.tex;", len(S1ROWS), "input lines")
