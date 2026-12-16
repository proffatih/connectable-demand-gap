#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Methodology flowchart (academic, legible at column width):
public inputs -> 4 model stages -> outputs, wrapped in a Monte-Carlo layer.
Original matplotlib primitives. Larger fonts + shorter labels + taller canvas
so text stays readable when placed at \\linewidth."""
import os
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Circle

HERE = os.path.dirname(os.path.abspath(__file__))
FIGDIR = os.path.abspath(os.path.join(HERE, "..", "figures"))
CB = dict(blue="#0072B2", orange="#E69F00", green="#009E73", vermillion="#D55E00",
          grey="#7a7a7a", ink="#12233b", band="#eef3f7")
plt.rcParams.update({"font.family": "DejaVu Sans"})

# taller aspect (~1.65) -> less down-scaling at \linewidth -> larger effective text
fig = plt.figure(figsize=(8.0, 4.85), dpi=300)
ax = fig.add_axes([0, 0, 1, 1]); ax.axis("off")
ax.set_xlim(0, 100); ax.set_ylim(0, 100)

def stage(cx, cy, w, h, num, title, body, col):
    title_fs, body_fs = 12.0, 9.8
    ax.add_patch(FancyBboxPatch((cx-w/2, cy-h/2), w, h, boxstyle="round,pad=0.3,rounding_size=1.6",
                 fc="white", ec=col, lw=2.4, zorder=3))
    ax.add_patch(Circle((cx-w/2+4.2, cy+h/2-4.4), 2.6, fc=col, ec="white", lw=1.5, zorder=4))
    ax.text(cx-w/2+4.2, cy+h/2-4.4, num, ha="center", va="center", fontsize=12.5, fontweight="bold", color="white", zorder=5)
    ax.text(cx, cy+3.0, title, ha="center", va="center", fontsize=title_fs, fontweight="bold", color=col, zorder=4)
    ax.text(cx, cy-6.0, body, ha="center", va="center", fontsize=body_fs, color=CB["ink"], zorder=4)

def inbox(cx, cy, w, h, title, body, col):
    ax.add_patch(FancyBboxPatch((cx-w/2, cy-h/2), w, h, boxstyle="round,pad=0.3,rounding_size=1.3",
                 fc=CB["band"], ec=col, lw=2.0, zorder=3))
    ax.text(cx, cy+2.6, title, ha="center", va="center", fontsize=10.0, fontweight="bold", color=col, zorder=4)
    ax.text(cx, cy-3.2, body, ha="center", va="center", fontsize=8.0, color=CB["ink"], zorder=4)

def down(x, y0, y1, c=CB["grey"], lw=2.4):
    ax.add_patch(FancyArrowPatch((x, y0), (x, y1), arrowstyle="-|>", mutation_scale=18, lw=lw, color=c, zorder=2))
def rightA(x0, x1, y, c=CB["ink"]):
    ax.add_patch(FancyArrowPatch((x0, y), (x1, y), arrowstyle="-|>", mutation_scale=22, lw=3.0, color=c, zorder=2))

SX = [12, 31, 50, 69, 88]; SY = 52; SW, SH = 15.5, 30

# inputs (above stages)
inbox(12, 88, 17, 15, "Demand", "LBNL 2025 · EPRI 2026", CB["blue"])
inbox(31, 88, 17, 15, "Queues & loads", "LBNL QU 2026 · utilities", CB["vermillion"])
inbox(69, 88, 17, 15, "Hourly PV", "PVGIS-NSRDB", CB["green"])
inbox(88, 88, 17, 15, "Cost & firmness", "Lazard · PJM ELCC", CB["ink"])
down(12, 80.5, 74.2); down(31, 80.5, 74.2); down(69, 80.5, 74.2); down(88, 80.5, 74.2)

# Monte-Carlo wrapper
ax.add_patch(FancyBboxPatch((3.5, 33.5), 93, 40, boxstyle="round,pad=0.3,rounding_size=1.6",
             fc="none", ec=CB["grey"], lw=1.6, ls=(0, (6, 4)), zorder=1))
ax.text(50, 70.4, "Monte Carlo (N = 100,000; Beta posteriors for queue counts)  ·  grouped Sobol indices  ·  policy cases",
        ha="center", va="center", fontsize=10.5, style="italic", color=CB["grey"], zorder=4)

# stages
stage(SX[0], SY, SW, SH, "1", "Demand", "calibrated\nscenarios", CB["blue"])
stage(SX[1], SY, SW, SH, "2", "Two\nchannels", "load lead time\n× supply queue", CB["vermillion"])
stage(SX[2], SY, SW, SH, "3", "CDG", "stock-flow of\nincrements", CB["orange"])
stage(SX[3], SY, SW, SH, "4", "Firm\nservice", "hourly balance\ncost & CO$_2$", CB["green"])
stage(SX[4], SY, SW, SH, "5", "Ceilings", "gas & SMR\n→ unserved", CB["ink"])
for i in range(4):
    rightA(SX[i]+SW/2, SX[i+1]-SW/2, SY)

# outputs
down(50, 37, 25.5, CB["ink"]); down(69, 37, 25.5, CB["ink"]); down(88, 37, 25.5, CB["ink"])
ax.add_patch(FancyBboxPatch((6, 8), 88, 16, boxstyle="round,pad=0.3,rounding_size=1.6",
             fc="white", ec=CB["ink"], lw=2.4, zorder=3))
ax.text(50, 19.5, "Outputs", ha="center", va="center", fontsize=13.5, fontweight="bold", color=CB["ink"], zorder=4)
ax.text(50, 12.0, "CDG by ISO and channel (2030, 2035)  ·  cost & CO$_2$ of firm service\nunserved gap after bypass  ·  policy levers  ·  sensitivity indices",
        ha="center", va="center", fontsize=10.5, color=CB["ink"], zorder=4)

fig.savefig(os.path.join(FIGDIR, "Fig1_framework.png"), dpi=300, facecolor="white", bbox_inches="tight", pad_inches=0.1)
fig.savefig(os.path.join(FIGDIR, "Fig1_framework.pdf"), dpi=300, facecolor="white", bbox_inches="tight", pad_inches=0.1)
print("wrote Fig1_framework.png (academic, legible)")
