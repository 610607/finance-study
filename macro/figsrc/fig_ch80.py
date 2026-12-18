"""Figures for Chapter 80 (怎样判断一个宏观理论是对的).

Style as in fig_ch79.py (docs/STYLE.md §7): bold titles that state the point, direct labels in the colour of their
series, no legends. Output and unemployment are real quantities, OUTPUT (bluish green); the true effect of a rise of the
rate is the second series, AMBER, dashed (4, 2) with squares; the simulated observations and the six dates of Romer and
Romer are MUTED grey.
All numbers come from checks/check_ch80.py: sim_panel() (the model of ex:evidence-ols, drawn by
numpy.random.default_rng and fitted by scipy.stats.linregress) and romer_panel() (Table B-33 of the Economic Report of
the President, 2000, and the six dates of Romer and Romer 1989). Every title is asserted against the numbers it
describes; the single panel of fig:ev_romer has no title.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "checks"))
import check_ch80 as C
from style import AMBER, FIG_W, LIGHT, MUTED, OUTPUT, T, clean_axes, figure, halo

MONTH_EN = {1: "Jan", 2: "Feb", 3: "Mar", 4: "Apr", 5: "May", 6: "Jun", 7: "Jul", 8: "Aug", 9: "Sep", 10: "Oct", 11: "Nov",
            12: "Dec"}


def _title(ax, s, size=9.0):
    ax.set_title(s, fontsize=size, weight="bold", loc="left", pad=4)


def _grid(ax, axis="y"):
    clean_axes(ax)
    ax.grid(True, axis=axis, color=LIGHT, lw=0.6, zorder=0)
    ax.set_axisbelow(True)


def _text(ax, x, y, s, color, ha="left", va="center", weight="bold", size=7.8, **kw):
    lab = ax.text(x, y, s, color=color, fontsize=size, ha=ha, va=va, weight=weight, zorder=8, **kw)
    halo(lab, 2.0)
    return lab


@figure("ev_sim")
def ev_sim():
    """ex:evidence-ols simulated: 400 draws with b = 0.5, a = 1, sigma_u = sigma_e = 1. (a) The output gap against the
    rate (grey points) with its regression line (OUTPUT), nearly flat, and the true effect of the rate, slope -0.5
    (AMBER, dashed with squares); (b) the output gap against the policy surprise e with its regression line (OUTPUT),
    slope near -0.5."""
    p = C.sim_panel()
    b = p["b"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(FIG_W, 2.75), gridspec_kw=dict(wspace=0.3))
    fig.subplots_adjust(left=0.08, right=0.98, top=0.88, bottom=0.17)
    xs = np.array([-5.0, 5.0])
    for ax, x, s, c, name in ((a1, p["i"], p["slope_i"], p["icept_i"], T("利率 $i$", "rate $i$")),
                              (a2, p["e"], p["slope_e"], p["icept_e"], T("政策意外 $e$", "policy surprise $e$"))):
        _grid(ax, "both")
        ax.scatter(x, p["y"], s=5, color=MUTED, alpha=0.45, lw=0, zorder=3)
        ax.plot(xs, c + s * xs, color=OUTPUT, lw=1.6, zorder=6)
        ax.set_xlim(-5, 5)
        ax.set_ylim(-4, 4)
        ax.set_xticks(range(-4, 5, 2))
        ax.set_yticks(range(-4, 5, 2))
        ax.set_xlabel(name)
    a1.set_ylabel(T("产出缺口 $y$", "output gap $y$"))
    tx = np.linspace(-3.2, 3.2, 5)
    a1.plot(tx, -b * tx, color=AMBER, lw=1.3, dashes=(4, 2), marker="s", ms=2.8, mec="white", mew=0.3, zorder=5)
    _text(a1, 4.8, p["icept_i"] + p["slope_i"] * 4.8 + 0.55, T("回归线", "regression line"), OUTPUT, ha="right")
    _text(a1, 3.3, -b * 3.3 - 0.75, T("真实作用", "true effect"), AMBER, ha="right")
    _text(a2, 4.8, p["icept_e"] + p["slope_e"] * 4.8 + 0.6, T("回归线", "regression line"), OUTPUT, ha="right")
    si, se = p["slope_i"], p["slope_e"]
    assert abs(si) < 0.1 and abs(se + b) < 0.1 and (round(si, 2), round(se, 2)) == (0.01, -0.53)
    _title(a1, T(f"(a) 对利率回归：斜率 {si:.2f}", f"(a) On the rate: slope {si:.2f}"))
    _title(a2, T(f"(b) 对政策意外回归：斜率 {se:.2f}".replace("-", "−"),
                 f"(b) On the surprise: slope {se:.2f}".replace("-", "−")))
    return fig


@figure("ev_romer")
def ev_romer():
    """The civilian unemployment rate of the United States (%, annual averages, persons 16 and over), 1947-1999
    (OUTPUT), and the six dates of Romer and Romer (1989) as grey vertical lines, each labelled with its year and
    month at the foot of the panel."""
    r = C.romer_panel()
    fig, ax = plt.subplots(figsize=(FIG_W, 2.8))
    fig.subplots_adjust(left=0.08, right=0.96, top=0.95, bottom=0.11)
    _grid(ax)
    for x in r["dates"]:
        ax.axvline(x, color=MUTED, lw=0.7, zorder=2)
    ax.plot(r["years"], r["rate"], color=OUTPUT, lw=1.6, zorder=6)
    ax.set_xlim(1946, 2000)
    ax.set_xticks(range(1950, 2001, 10))
    ax.set_ylim(0, 11)
    ax.set_yticks(range(0, 11, 2))
    ax.set_ylabel("%")
    # each date at the foot of its line, on its left; October 1979 on the right, clear of August 1978
    F = C.facts()
    labels = []
    for (rid, k, name), x in zip(C.DATES, r["dates"]):
        y_, m_ = int(F[rid][k]), C.MONTHS[name]
        right = y_ == 1979
        labels.append(_text(ax, x + (0.35 if right else -0.35), 0.3, T(f"{y_} 年 {m_} 月", f"{MONTH_EN[m_]} {y_}"), MUTED,
                            ha="left" if right else "right", va="bottom", weight="normal", size=7.5, rotation=90))
    hi = int(r["years"][np.argmax(r["rate"])])
    assert hi == 1982 and r["rate"].max() == 9.7 and len(r["dates"]) == 6
    _text(ax, hi + 0.8, r["rate"].max() + 0.2, T(f"{hi} 年 {r['rate'].max():.1f}%", f"{hi}: {r['rate'].max():.1f}%"),
          OUTPUT, va="bottom", size=7.6)
    # the labels stay below the line and clear of each other and of the other dates' lines
    fig.canvas.draw()
    rend = fig.canvas.get_renderer()
    boxes = [lab.get_window_extent(rend).transformed(ax.transData.inverted()) for lab in labels]
    for bx in boxes:
        xs_ = np.linspace(max(bx.x0, 1947), bx.x1, 20)
        assert np.interp(xs_, r["years"], r["rate"]).min() > bx.y1 + 0.2, bx
        assert not any(bx.x0 < x < bx.x1 for x in r["dates"]), bx
    assert all(b1.x1 < b2.x0 for b1, b2 in zip(sorted(boxes, key=lambda b: b.x0), sorted(boxes, key=lambda b: b.x0)[1:]))
    assert min(bx.x0 for bx in boxes) > 1946
    return fig
