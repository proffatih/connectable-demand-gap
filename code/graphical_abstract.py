#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Graphical abstract (house style). All numbers are read from data/results_r1.json."""
import json, os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..", "..", "_templates")))
import pro_style
pro_style.apply()
C = pro_style.PALETTE
R = json.load(open(os.path.join(HERE, "..", "data", "results_r1.json")))
OUT = os.path.join(HERE, "..", "figures")
V = R["variants"]


def med(d):
    return d["p50"]


fig, axes = plt.subplots(1, 3, figsize=(13.0, 4.6), gridspec_kw=dict(wspace=0.42))

# (1) firm need vs gap, 2030, two cases
a = axes[0]
need = med(R["cdg_2030"]["need"])
load = med(V["load_only"]["2030"]["cdg"]); ser = med(V["series_count (central)"]["2030"]["cdg"])
bars = [("Firm need", need, C[6]), ("Gap: load\nchannel", load, C[2]), ("Gap: both\nchannels", ser, C[1])]
for i, (lab, v, col) in enumerate(bars):
    a.bar(i, v, color=col, width=0.62)
    a.text(i, v + 1.2, f"{v:.0f} GW", ha="center", fontsize=11)
a.set_xticks(range(3)); a.set_xticklabels([b[0] for b in bars], fontsize=10)
a.set_ylabel("GW of firm capacity (UCAP), 2030"); a.set_ylim(0, need * 1.2)
a.set_title("1  Not in service by 2030", loc="left", fontsize=12)

# (2) firm service options: cost vs operational CO2
a = axes[1]
b = R["bypass_2030"]
opts = [("Gas", "lcofs_gas", "co2_gas_op", C[6]), ("Gas+PV", "lcofs_pv1.0_b0.0", "co2op_pv1.0_b0.0", C[3]),
        ("Gas+PV2x+BESS", "lcofs_pv2.0_b1.0", "co2op_pv2.0_b1.0", C[2]),
        ("Gas+PV3x+BESS", "lcofs_pv3.0_b1.5", "co2op_pv3.0_b1.5", C[0])]
for lab, kc, ke, col in opts:
    x, y = med(b[ke]), med(b[kc])
    a.scatter(x, y, s=70, color=col, zorder=3)
    a.annotate(lab, (x, y), textcoords="offset points", xytext=(6, 6), fontsize=9.5)
a.set_xlabel("Operational CO$_2$ (g kWh$^{-1}$)"); a.set_ylabel("Cost of firm service (US\\$ MWh$^{-1}$)")
a.set_xlim(230, 640); a.set_ylim(55, 130)
a.set_title("2  Gas capacity stays; PV+BESS cut energy", loc="left", fontsize=12)

# (3) policy cases, 2030 series gap % of need
a = axes[2]
cases = [("Central", "series_count (central)"), ("Queue\nreform", "policy_queue_reform_ERCOT_benchmark"),
         ("Flexible\nconnection", "policy_flex_100pct"), ("Anticipatory\n+ flexible", "policy_anticipatory+flex100")]
vals = [med(V[k]["2030"]["pct"]) for _, k in cases]
cols = [C[1], C[1], C[2], C[0]]
for i, v in enumerate(vals):
    a.bar(i, v, color=cols[i], width=0.62)
    a.text(i, v + 2, f"{v:.0f}%", ha="center", fontsize=11)
a.set_xticks(range(len(cases))); a.set_xticklabels([c[0] for c in cases], fontsize=9.5)
a.set_ylabel("2030 gap, % of firm need"); a.set_ylim(0, 105)
a.set_title("3  Levers that act on lead times", loc="left", fontsize=12)

fig.subplots_adjust(left=0.06, right=0.985, top=0.88, bottom=0.17)
for ext, kw in (("pdf", {}), ("png", dict(dpi=300))):
    fig.savefig(os.path.join(OUT, f"graphical_abstract.{ext}"), **kw)
print("wrote graphical_abstract")
