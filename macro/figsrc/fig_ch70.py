"""Figures for Chapter 70 (长期停滞、中性利率与低利率下的债务).

Style as in fig_ch69.py (docs/STYLE.md §7): bold titles that state the point, direct labels in the colour of their
series, no legends. The first series of a panel is ACCENT; the second is AMBER, dashed (4, 2) with squares. Reference
lines (zero, the fourth quarter of 2007) are MUTED and dotted.
All numbers come from checks/check_ch70.py: rstar_panel() and parts_panel() (the New York Fed's Holston-Laubach-Williams
estimates, snapshots stagnation_hlw and stagnation_hlwpar), us_rg_panel() (H.15's ten-year yield, snapshot
stagnation_us, and the BEA's GDP, bea_nipa_annual) and japan_rg_panel() (the Ministry of Finance's ten-year yield,
mof_jgb_curves, and AMECO's GDP, stagnation_japan). Every title is asserted against the numbers it describes.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "checks"))
import check_ch70 as C
from style import ACCENT, AMBER, FIG_W, LIGHT, MUTED, T, clean_axes, figure, halo

SECOND = dict(color=AMBER, dashes=(4, 2), marker="s")
DOT = dict(color=MUTED, lw=0.8, dashes=(1, 2), zorder=2)


def _title(ax, s, size=9.0):
    ax.set_title(s, fontsize=size, weight="bold", loc="left", pad=4)


def _grid(ax, axis="y"):
    clean_axes(ax)
    ax.grid(True, axis=axis, color=LIGHT, lw=0.6, zorder=0)
    ax.set_axisbelow(True)


def _text(ax, x, y, s, color, ha="left", va="center", weight="bold", size=7.8, **kw):
    lab = ax.text(x, y, s, color=color, fontsize=size, ha=ha, va=va, weight=weight, linespacing=1.3, zorder=8, **kw)
    halo(lab, 2.0)
    return lab


def _num(v: float, fmt: str = ".1f") -> str:
    """A number with a true minus sign."""
    return format(v, fmt).replace("-", "\u2212")


@figure("stag_rstar")
def stag_rstar():
    """(a) r* of the United States (ACCENT) and of the euro area (AMBER dashed with squares, from 1972Q1), quarterly,
    1961Q1-2026Q3. (b) The US r* split into the trend-growth part c g (ACCENT) and the other determinants z (AMBER
    dashed with squares), with the fourth quarter of 2007 (dotted)."""
    a, b = C.rstar_panel(), C.parts_panel()
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(FIG_W, 4.62), gridspec_kw=dict(hspace=0.50))
    fig.subplots_adjust(left=0.10, right=0.86, top=0.94, bottom=0.07)
    for ax in (a1, a2):
        _grid(ax)
        ax.axhline(0, **DOT)
    # (a) the United States and the euro area
    x, us, ea = a["x"], a["us"], a["ea"]
    a1.plot(x, us, color=ACCENT, lw=1.4, zorder=5)
    a1.plot(x, ea, lw=1.2, ms=2.8, mec="white", mew=0.4, markevery=(44, 24), zorder=4, **SECOND)
    q0, q1 = a["quarters"].index("1961Q1"), len(x) - 1
    for k in (q0, q1):
        a1.plot([x[k]], [us[k]], ls="none", marker="o", ms=4.2, color=ACCENT, mec="white", mew=0.5, zorder=6)
    _text(a1, x[-1] + 0.6, us[-1] + 0.45, T("美国", "United States"), ACCENT, clip_on=False)
    _text(a1, x[-1] + 0.6, ea[-1] - 0.45, T("欧元区", "euro area"), AMBER, clip_on=False)
    a1.set_xlim(1960, 2027)
    a1.set_xticks(range(1960, 2030, 10))
    a1.set_ylim(-1, 7)
    a1.set_ylabel(T("$r^{*}$，%", "$r^{*}$, %"))
    _title(a1, T(f"(a) 美国的 $r^{{*}}$ 从 1961 年第 1 季的 {us[q0]:.1f}% 降到 2026 年第 3 季的 {us[q1]:.1f}%",
                 f"(a) The US $r^{{*}}$ fell from {us[q0]:.1f}% in 1961Q1 to {us[q1]:.1f}% in 2026Q3"))
    assert a["quarters"][q1] == "2026Q3" and round(us[q0], 1) == 5.4 and round(us[q1], 1) == 1.1
    assert np.nanmax(us) < 7 and np.nanmax(ea) < 7 and min(np.nanmin(us), np.nanmin(ea)) > -1
    assert us[-1] - ea[-1] > 0.6                       # the end labels are placed apart by hand: above and below
    # (b) the parts of the US r*
    xb, tr, z = b["x"], b["trend"], b["z"]
    k7 = b["quarters"].index("2007Q4")
    a2.axvline(xb[k7], **DOT)
    a2.plot(xb, tr, color=ACCENT, lw=1.4, zorder=5)
    a2.plot(xb, z, lw=1.2, ms=2.8, mec="white", mew=0.4, markevery=(4, 24), zorder=4, **SECOND)
    _text(a2, xb[k7] - 0.6, -2.6, T("2007 年第 4 季", "2007Q4"), MUTED, ha="right", weight="normal", size=7.6)
    _text(a2, xb[-1] + 0.6, tr[-1], T("趋势增长\n部分 $c\\gamma$", "trend part\n$c\\gamma$"), ACCENT, clip_on=False)
    _text(a2, xb[-1] + 0.6, z[-1], T("其他因素 $z$", "other, $z$"), AMBER, clip_on=False)
    a2.set_xlim(1960, 2027)
    a2.set_xticks(range(1960, 2030, 10))
    a2.set_ylim(-3, 7)
    a2.set_ylabel(T("百分点", "points"))
    dz, dt = z[-1] - z[k7], tr[-1] - tr[k7]
    _title(a2, T(f"(b) 2007 年第 4 季以后，$z$ 降了 {abs(dz):.2f} 点，趋势增长的部分只降了 {abs(dt):.2f} 点",
                 f"(b) Since 2007Q4, $z$ fell {abs(dz):.2f} points, the trend part only {abs(dt):.2f}"))
    assert dz < 0 and dt < 0 and abs(dz) > 4 * abs(dt) and round(abs(dz), 2) == 1.26 and round(abs(dt), 2) == 0.27
    assert tr.max() < 7 and z.min() > -3 and tr[-1] - z[-1] > 3
    return fig


@figure("stag_rg")
def stag_rg():
    """(a) The US ten-year yield (ACCENT; annual mean of H.15's months) and nominal GDP growth (AMBER dashed with
    squares; the BEA), 1954-2025. (b) Japan's ten-year yield (ACCENT; annual mean of month-ends) and nominal GDP growth
    (AMBER dashed with squares; AMECO), 1987-2025."""
    u, j = C.us_rg_panel(), C.japan_rg_panel()
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(FIG_W, 4.62), gridspec_kw=dict(hspace=0.50))
    fig.subplots_adjust(left=0.10, right=0.86, top=0.94, bottom=0.07)
    for ax in (a1, a2):
        _grid(ax)
        ax.axhline(0, **DOT)
    # (a) the United States
    ys, r, g = u["years"], u["r"], u["g"]
    a1.plot(ys, r, color=ACCENT, lw=1.4, zorder=5)
    a1.plot(ys, g, lw=1.2, ms=2.6, mec="white", mew=0.4, markevery=4, zorder=4, **SECOND)
    _text(a1, ys[-1] + 1.0, r[-1] - 1.4, T("十年期利率", "10-year yield"), ACCENT, clip_on=False)
    _text(a1, ys[-1] + 1.0, g[-1] + 1.4, T("名义增长", "nominal growth"), AMBER, clip_on=False)
    a1.set_xlim(1953, 2026)
    a1.set_xticks(range(1960, 2030, 10))
    a1.set_ylim(-4, 16)
    a1.set_ylabel("%")
    n_below, n = int(np.sum(r < g)), len(ys)
    _title(a1, T(f"(a) 美国：{n} 年里有 {n_below} 年，十年期利率低于名义增长率",
                 f"(a) United States: the 10-year yield was below nominal growth in {n_below} of {n} years"))
    assert (ys[0], ys[-1], n, n_below) == (1954, 2025, 72, 44)
    assert r.max() < 16 and g.max() < 16 and g.min() > -4 and g[-1] > r[-1]
    # (b) Japan
    yj, rj, gj = j["years"], j["r"], j["g"]
    a2.plot(yj, rj, color=ACCENT, lw=1.4, zorder=5)
    a2.plot(yj, gj, lw=1.2, ms=2.6, mec="white", mew=0.4, markevery=2, zorder=4, **SECOND)
    _text(a2, yj[-1] + 0.6, rj[-1] - 0.8, T("十年期利率", "10-year yield"), ACCENT, clip_on=False)
    _text(a2, yj[-1] + 0.6, gj[-1] + 0.8, T("名义增长", "nominal growth"), AMBER, clip_on=False)
    a2.set_xlim(1986, 2026)
    a2.set_xticks(range(1990, 2030, 5))
    a2.set_ylim(-7, 10)
    a2.set_ylabel("%")
    sel = [i for i, y in enumerate(yj) if 1992 <= y <= 2012]
    k = int(np.sum(rj[sel] > gj[sel]))
    _title(a2, T(f"(b) 日本：1992—2012 年的 {len(sel)} 年里，有 {k} 年利率高于名义增长率",
                 f"(b) Japan: the yield exceeded nominal growth in {k} of the {len(sel)} years 1992-2012"))
    assert (yj[0], yj[-1], len(sel), k) == (1987, 2025, 21, 19)
    assert rj.max() < 10 and gj.max() < 10 and gj.min() > -7 and gj[-1] - rj[-1] > 2
    return fig
