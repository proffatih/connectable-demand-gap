#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Write manuscript/numbers.tex: every model number quoted in the text is a LaTeX macro read from
data/results_r1.json and data/sobol_r1.json, so text and code cannot drift apart."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(HERE, "..", "data", "results_r1.json")))
S = json.load(open(os.path.join(HERE, "..", "data", "sobol_r1.json")))
out = []


def m(name, val, nd=0):
    v = f"{val:,.{nd}f}" if isinstance(val, (int, float)) else str(val)
    out.append(f"\\newcommand{{\\{name}}}{{{v}}}")


def trio(prefix, d, nd=0):
    m(prefix, d["p50"], nd); m(prefix + "Lo", d["p10"], nd); m(prefix + "Hi", d["p90"], nd)


L = lambda s: s.replace("_", "").replace(".", "").replace("0", "Z").replace("1", "O").replace("2", "T") \
    .replace("3", "Th").replace("4", "F").replace("5", "Fi").replace("6", "S").replace("7", "Se") \
    .replace("8", "E").replace("9", "N")

# demand
for sc, key in (("Low", "Low"), ("Central", "Cen"), ("High", "High")):
    d = R["demand"][sc]
    trio(f"Dem{key}Thirty", d["D2030"]); trio(f"Dem{key}ThirtyFive", d["D2035"]); trio(f"Cagr{key}", d["cagr_2024_2030"], 1)
    trio(f"Need{key}Thirty", d["need2030"], 1); trio(f"Need{key}ThirtyFive", d["need2035"], 1)
trio("DemTwentyFour", R["demand"]["Central"]["D2024"])
# CDG central (series)
for H, k in (("2030", "Thirty"), ("2035", "ThirtyFive")):
    c = R[f"cdg_{H}"]
    trio(f"Cdg{k}", c["national"], 1); trio(f"Need{k}", c["need"], 1); trio(f"CdgPct{k}", c["pct"])
    for iso, v in c["by_iso"].items():
        trio(f"Cdg{k}{L(iso)}", v["gap"], 1); trio(f"CdgPct{k}{L(iso)}", v["pct"])
        trio(f"Need{k}{L(iso)}", v["need"], 1)
# variants
VN = {"series_count (central)": "Series", "supply_only": "Supply", "load_only": "Load",
      "capacity_weighted": "CapW", "gas_only_supply": "GasQ", "ercot_share_0.30": "ErcotSh",
      "policy_queue_reform_ERCOT_benchmark": "Reform", "policy_flex_50pct": "FlexHalf",
      "policy_flex_100pct": "Flex", "policy_reform+flex100": "ReformFlex",
      "policy_anticipatory_3to5yr": "Antic", "policy_anticipatory+flex100": "AnticFlex",
      "load_only_anticipatory": "LoadAntic"}
for name, v in R["variants"].items():
    for H, k in (("2030", "Thirty"), ("2035", "ThirtyFive")):
        trio(f"Var{VN[name]}{k}", v[H]["cdg"], 1); trio(f"Var{VN[name]}Pct{k}", v[H]["pct"])
# queue fits
for iso, q in R["queue_fit"].items():
    trio(f"Qc{L(iso)}", {k: 100 * v for k, v in q["c"].items()}, 0)
    trio(f"Qmed{L(iso)}", q["median_yr"], 1)
    m(f"Qpfive{L(iso)}", 100 * q["p5_obs"], 1)
    m(f"Qsig{L(iso)}", q["sigma"]["p50"], 2)
# bypass 2030/2035 central
for H, k in (("2030", "Thirty"), ("2035", "ThirtyFive")):
    b = R[f"bypass_{H}"]
    for key, nm, nd in (("lcofs_gas", "LcGas", 0), ("co2_gas_op", "CoGasOp", 0), ("co2_gas_lca", "CoGasLca", 0),
                        ("lcofs_pv1.0_b0.0", "LcPvOne", 0), ("co2op_pv1.0_b0.0", "CoPvOne", 0),
                        ("co2lca_pv1.0_b0.0", "CoLcaPvOne", 0), ("abate_pv1.0_b0.0", "AbPvOne", 0),
                        ("lcofs_pv2.0_b1.0", "LcPvTwo", 0), ("co2op_pv2.0_b1.0", "CoPvTwo", 0),
                        ("co2lca_pv2.0_b1.0", "CoLcaPvTwo", 0), ("abate_pv2.0_b1.0", "AbPvTwo", 0),
                        ("lcofs_pv3.0_b1.5", "LcPvThree", 0), ("co2op_pv3.0_b1.5", "CoPvThree", 0),
                        ("co2lca_pv3.0_b1.5", "CoLcaPvThree", 0), ("abate_pv3.0_b1.5", "AbPvThree", 0),
                        ("lcofs_smr", "LcSmr", 0), ("served_gas", "SrvGas", 1), ("served_smr", "SrvSmr", 1),
                        ("residual", "Resid", 1), ("gas_nameplate_needed", "GasNp", 0),
                        ("residual_pct_of_gap", "ResidPctGap", 0), ("residual_pct_of_need", "ResidPctNeed", 0)):
        trio(f"{nm}{k}", b[key], nd)
BV = {"load_only": "Load", "supply_only": "Supply", "policy_anticipatory+flex100": "AnticFlex"}
for key, v in R["bypass_variants"].items():
    name, H = key.rsplit("_", 1); k = "Thirty" if H == "2030" else "ThirtyFive"
    trio(f"Resid{BV[name]}{k}", v["residual"], 1); trio(f"ResidPctNeed{BV[name]}{k}", v["residual_pct_of_need"])
    trio(f"SrvGas{BV[name]}{k}", v["served_gas"], 1); trio(f"GasNp{BV[name]}{k}", v["gas_nameplate_needed"])
# hybrid clean fractions and firmness
for iso, d in R["hybrid_clean"].items():
    for des, nm in (("pv1.0_b0.0", "One"), ("pv2.0_b1.0", "Two"), ("pv3.0_b1.5", "Three")):
        m(f"Clean{nm}{L(iso)}", 100 * d[des]["clean"])
    m(f"PvCf{L(iso)}", 100 * d["pv1.0_b0.0"]["pv_cf"], 1)
fc = R["firmness_check"]
m("FirmDaysExtremeMin", min(v["pv6.0_b4.0"]["days_full_gas_pct"] for v in fc.values()))
m("FirmDaysExtremeMax", max(v["pv6.0_b4.0"]["days_full_gas_pct"] for v in fc.values()))
m("FirmDaysTypical", min(v["pv3.0_b1.5"]["days_full_gas_pct"] for v in fc.values()))
# validation
for H, k in (("2030", "Thirty"), ("2035", "ThirtyFive")):
    trio(f"PjmPeak{k}", R["validation"][f"PJM_{H}"]["model_peak_growth_GW"], 1)
# Sobol
SN = {"2030 demand level": "Dem", "Existing headroom h": "Head", "Request lead (advance)": "Adv",
      "Load lead-time median": "LoadLead", "BTM gas ceiling": "GasCeil", "2030-35 growth": "GrowLate",
      "Queue statistics (Beta posteriors)": "Queue", "Load factor": "LF", "Reserve margin": "PRM"}
ON = {"series_2030": "SerThirty", "series_2035": "SerThirtyFive", "supply_2030": "SupThirty",
      "load_2030": "LoadThirty", "residual_2030_series": "ResThirty"}
for o, on in ON.items():
    for f, fn in SN.items():
        m(f"ST{on}{fn}", S[o]["ST"][f], 2)
m("SobolConv", max(v["max_abs_diff_n4096_vs_n16384"] for v in S.values()), 4)
m("NMC", R["meta"]["n_mc"])
os.makedirs(os.path.join(HERE, "..", "manuscript"), exist_ok=True)
open(os.path.join(HERE, "..", "manuscript", "numbers.tex"), "w").write("\n".join(out) + "\n")
print(len(out), "macros")
