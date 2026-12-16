#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Figures (house style pro_style.py). Reads data/results_r1.json and
data/sobol_r1.json; re-samples only where full distributions are needed (fixed seed)."""
import json, os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.stats import norm

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..", "..", "_templates")))
import pro_style
pro_style.apply()
C = pro_style.PALETTE
import params_r1 as P
import model_r1 as M
import hourly_balance as HB

FIG = os.path.join(HERE, "..", "figures")
os.makedirs(FIG, exist_ok=True)
R = json.load(open(os.path.join(M.DATA, "results_r1.json")))
SOB = json.load(open(os.path.join(M.DATA, "sobol_r1.json")))
ISOS = M.ISOS
ICOL = dict(zip(ISOS, C))


def save(fig, name):
    for ext in ("pdf", "png"):
        fig.savefig(os.path.join(FIG, f"{name}.{ext}"))
    plt.close(fig)
    print("wrote", name)


def p(d):
    return d["p50"], d["p10"], d["p90"]


# ---------------------------------------------------------------- Fig 2: queue completion curves
def fig_queue():
    fig, ax = plt.subplots(figsize=(6.6, 3.9))
    t = np.linspace(0.05, 10, 200)
    for iso in ISOS:
        q = P.QUEUE[iso]
        c, m, s = M.queue_curve(np.array([0.5]), np.array([0.5]), np.array([0.5]), iso)
        y = 100 * c[0] * norm.cdf((np.log(t) - np.log(m[0])) / s[0])
        lab = iso if iso != "Other" else "All US (used for Other)"
        ax.plot(t, y, color=ICOL[iso], label=lab)
        ax.plot([3, 5], [100 * q["k3"] / q["cov"] / q["n"], 100 * q["k5"] / q["cov"] / q["n"]], "o", color=ICOL[iso], ms=5)
        ax.plot([9.8], [100 * q["kop"] / q["n"]], "_", color=ICOL[iso], ms=12, mew=2)
    ax.set_xlabel("Years since interconnection request")
    ax.set_ylabel("Requests in commercial operation (%)")
    ax.set_xlim(0, 10.2); ax.set_ylim(0, 32)
    ax.legend(ncol=2, loc="upper left")
    ax.text(9.6, 20.0, "horizontal ticks at 10 yr:\nshare operational by end-2025", ha="right", va="top", fontsize=8, color="#444")
    save(fig, "Fig2_queue_completion")


# ---------------------------------------------------------------- Fig 3: demand scenarios + benchmarks
def fig_demand():
    rng = np.random.default_rng(M.SEED)
    u = M.draw_u(20000, rng)
    fig, ax = plt.subplots(figsize=(6.6, 3.9))
    for scen, col in (("Low", C[5]), ("Central", C[0]), ("High", C[1])):
        r = M.run(u, scen=scen)
        q = np.percentile(r["D"], [10, 50, 90], axis=0)
        ax.plot(r["years"], q[1], color=col, label=f"{scen} envelope")
        ax.fill_between(r["years"], q[0], q[2], color=col, alpha=0.15, lw=0)
    ax.plot([2030] * 3, [521, 649, 843], "s", color="k", ms=5, label="LBNL 2025 Update (2030)")
    ax.plot([2030.25] * 3, [383, 596, 793], "^", color="#555", ms=5, label="EPRI 2026 (2030)")
    ax.plot([2029.75], [P.DEMAND["IEA_2030_US"]], "D", color=C[3], ms=5, label="IEA (2025), as cited by LBNL")
    ax.plot([2023, 2024], [176, 192], "o", color="k", mfc="white", ms=5, label="LBNL estimates (2023, 2024)")
    ax.set_xlabel("Year"); ax.set_ylabel("US data-center electricity (TWh yr$^{-1}$)")
    ax.legend(loc="upper left", fontsize=8)
    save(fig, "Fig3_demand_envelope")


# ---------------------------------------------------------------- Fig 4: CDG by ISO x channel
def fig_cdg_iso():
    rng = np.random.default_rng(M.SEED)
    u = M.draw_u(20000, rng)
    runs = {"Load connection only": M.run(u, channels="load"),
            "Supply adequacy only": M.run(u, channels="supply"),
            "Both channels (series)": M.run(u)}
    fig, axs = plt.subplots(1, 2, figsize=(8.4, 3.8), sharey=True)
    w = 0.26
    for ax, H in zip(axs, (2030, 2035)):
        x = np.arange(len(ISOS))
        for j, (lab, r) in enumerate(runs.items()):
            vals = [r[H]["per"][iso]["gap"] for iso in ISOS]
            med = [np.median(v) for v in vals]
            lo = [np.median(v) - np.percentile(v, 10) for v in vals]
            hi = [np.percentile(v, 90) - np.median(v) for v in vals]
            ax.bar(x + (j - 1) * w, med, w, yerr=[lo, hi], capsize=2, color=C[[2, 3, 1][j]], label=lab,
                   error_kw=dict(lw=0.8, ecolor="#555"))
        need = [np.median(runs["Both channels (series)"][H]["per"][iso]["need"]) for iso in ISOS]
        ax.plot(x, need, "_", color="k", ms=16, mew=1.6, label="Firm need (UCAP)")
        ax.set_xticks(x); ax.set_xticklabels(ISOS, rotation=35, ha="right", fontsize=8.5)
        ax.set_title(f"{H}")
    axs[0].set_ylabel("Connectable Demand Gap (GW UCAP)")
    axs[0].legend(loc="upper right", fontsize=7.5)
    save(fig, "Fig4_cdg_by_iso")


# ---------------------------------------------------------------- Fig 5: hourly firmness + cost-carbon
def fig_firm_service():
    iso = "PJM"; s, b = 2.0, 1.0
    pv = HB.PV[iso].astype(float) * s
    emax, eta, soc = b * 4, np.sqrt(0.89), b * 2
    rows = []
    for x in pv:
        d = min(x, 1.0); sur = x - d; de = 1.0 - d; ch = dis = 0.0
        if sur > 0:
            ch = min(sur, b, (emax - soc) / eta); soc += ch * eta
        if de > 0:
            dis = min(de, b, soc * eta); soc -= dis / eta
        rows.append((d, dis, de - dis))
    rows = np.array(rows)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(9.6, 4.0), gridspec_kw=dict(width_ratios=[1.2, 1], wspace=0.38))
    for lab, start in (("January", 24 * 7), ("July", 24 * 188)):
        pass
    st = 24 * 188
    h = np.arange(168)
    seg = rows[st:st + 168]
    a1.stackplot(h, seg[:, 0], seg[:, 1], seg[:, 2], colors=[C[3], C[2], C[6]],
                 labels=["PV direct", "Battery discharge", "Gas (dispatchable)"], alpha=0.9)
    a1.set_xlim(0, 167); a1.set_ylim(0, 1.05)
    a1.set_xlabel("Hour of week (PJM site, July)")
    a1.set_ylabel("Share of flat load")
    a1.legend(loc="upper center", bbox_to_anchor=(0.5, -0.17), fontsize=7.5, ncol=3)
    a1.set_title("(a) PV 2x + 4-h battery 1x + gas", loc="left")
    b30 = R["bypass_2030"]
    pts = [("Gas only", "lcofs_gas", "co2_gas_op", "co2_gas_lca", C[6]),
           ("PV 1x", "lcofs_pv1.0_b0.0", "co2op_pv1.0_b0.0", "co2lca_pv1.0_b0.0", C[3]),
           ("PV 2x + BESS 1x", "lcofs_pv2.0_b1.0", "co2op_pv2.0_b1.0", "co2lca_pv2.0_b1.0", C[2]),
           ("PV 3x + BESS 1.5x", "lcofs_pv3.0_b1.5", "co2op_pv3.0_b1.5", "co2lca_pv3.0_b1.5", C[0]),
           ("SMR", "lcofs_smr", None, None, C[4])]
    for lab, kc, kop, klca, col in pts:
        cm, cl, ch = p(b30[kc])
        if kop:
            om, ol, oh = p(b30[kop]); lm = b30[klca]["p50"]
        else:
            om, ol, oh, lm = 0.0, 0.0, 0.0, P.SMR["lca"]
        a2.errorbar(om, cm, xerr=[[om - ol], [oh - om]], yerr=[[cm - cl], [ch - cm]], fmt="o", color=col,
                    capsize=2, lw=0.9, label=lab)
        a2.plot(lm, cm, marker="o", mfc="white", color=col, ms=5)
    a2.set_xlabel("CO$_2$ intensity (g kWh$^{-1}$)")
    a2.set_ylabel("Cost of firm service (US\\$ MWh$^{-1}$)")
    a2.set_title("(b) Cost and carbon, 2030", loc="left")
    a2.legend(fontsize=7.5, loc="upper right")
    save(fig, "Fig5_firm_service")


# ---------------------------------------------------------------- Fig 6: closure by structure / policy
def fig_closure():
    cases = [("Both\nchannels", "bypass_2030", "bypass_2035", R["cdg_2030"]["need"], R["cdg_2035"]["need"]),
             ("Load\nonly", "load_only_2030", "load_only_2035", None, None),
             ("Supply\nonly", "supply_only_2030", "supply_only_2035", None, None),
             ("Anticip. +\nflexible", "policy_anticipatory+flex100_2030", "policy_anticipatory+flex100_2035",
              None, None)]
    fig, axs = plt.subplots(1, 2, figsize=(7.8, 3.8), sharey=True)
    for ax, H in zip(axs, (2030, 2035)):
        for i, (lab, k30, k35, _, _) in enumerate(cases):
            src = R[f"bypass_{H}"] if lab.startswith("Both") else R["bypass_variants"][k30 if H == 2030 else k35]
            gas, smr, res = src["served_gas"]["p50"], src["served_smr"]["p50"], src["residual"]["p50"]
            ax.bar(i, gas, color=C[6], label="BTM gas (firm)" if i == 0 else None)
            ax.bar(i, smr, bottom=gas, color=C[4], label="SMR" if i == 0 else None)
            ax.bar(i, res, bottom=gas + smr, color=C[1], alpha=0.85, label="Unserved" if i == 0 else None)
        ax.set_xticks(range(len(cases))); ax.set_xticklabels([c[0] for c in cases], fontsize=8)
        ax.set_title(f"{H} (medians)")
    axs[0].set_ylabel("Connectable Demand Gap closure (GW UCAP)")
    axs[0].legend(loc="upper right", fontsize=8)
    save(fig, "Fig6_closure_policy")


# ---------------------------------------------------------------- Fig 7: Sobol total indices
def fig_sobol():
    outs = [("load_2030", "Load channel\n2030"), ("supply_2030", "Supply channel\n2030"),
            ("series_2030", "Both channels\n2030"), ("series_2035", "Both channels\n2035"),
            ("residual_2030_series", "Unserved after\nbypass, 2030")]
    names = list(SOB[outs[0][0]]["ST"].keys())
    M_ = np.array([[SOB[o]["ST"][n] for o, _ in outs] for n in names])
    keep = M_.max(axis=1) >= 0.01
    names = [n for n, k in zip(names, keep) if k]; M_ = M_[keep]
    fig, ax = plt.subplots(figsize=(6.8, 0.36 * len(names) + 1.4))
    im = ax.imshow(M_, cmap="Blues", vmin=0, vmax=1, aspect="auto")
    ax.set_xticks(range(len(outs))); ax.set_xticklabels([o[1] for o in outs], fontsize=8)
    ax.set_yticks(range(len(names))); ax.set_yticklabels(names, fontsize=8.5)
    ax.grid(False)
    for i in range(M_.shape[0]):
        for j in range(M_.shape[1]):
            ax.text(j, i, f"{M_[i, j]:.2f}", ha="center", va="center", fontsize=8,
                    color="white" if M_[i, j] > 0.5 else "#222")
    cb = fig.colorbar(im, ax=ax, fraction=0.04, pad=0.02); cb.set_label("Total Sobol index $S_T$")
    save(fig, "Fig7_sobol")


if __name__ == "__main__":
    fig_queue(); fig_demand(); fig_cdg_iso(); fig_firm_service(); fig_closure(); fig_sobol()
