"""Figures for Chapter 63 (另一条线：明斯基、存量–流量一致模型与 MMT).

Style as in fig_ch62.py (docs/STYLE.md §7): bold titles that state the point, direct labels in the colour of their
series, no legends. The colours follow style.py: the first series of a panel ACCENT, the second AMBER, dashed (4, 2),
with squares: the debt path at 12% in minsky_ponzi (b) and the government's purchases in minsky_sfc (b). The sector
balances keep the colours of Chapter 2 (private OUTPUT, government FISCAL, rest of the world EXTERNAL dashed). All
numbers come from checks/check_ch63.py (ponzi_panel(), sfc_panel(), balances_panel(), godley_points()): the book's
example of Minsky's classes, Godley and Lavoie's model simulated by the book, the BEA's national accounts and Godley's
report of 1999. Every title is asserted against the series it describes.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "checks"))
import check_ch63 as C
from style import (
    ACCENT,
    AMBER,
    EXTERNAL,
    FIG_W,
    FISCAL,
    INK,
    LIGHT,
    MUTED,
    OUTPUT,
    SHADE,
    T,
    clean_axes,
    figure,
    halo,
)

SECOND = dict(color=AMBER, dashes=(4, 2), marker="s")


def _title(ax, s, size=9.0):
    ax.set_title(s, fontsize=size, weight="bold", loc="left", pad=4)


def _grid(ax, axis="both"):
    clean_axes(ax)
    ax.grid(True, axis=axis, color=LIGHT, lw=0.6, zorder=0)
    ax.set_axisbelow(True)


def _text(ax, x, y, s, color, ha="left", va="center", weight="bold", size=7.8, **kw):
    lab = ax.text(x, y, s, color=color, fontsize=size, ha=ha, va=va, weight=weight, linespacing=1.3, zorder=8, **kw)
    halo(lab, 2.0)
    return lab


@figure("minsky_ponzi")
def minsky_ponzi():
    """(a) The plane of the interest rate i and the ratio F/D of cash flow to debt, cut by the lines F/D = i and
    F/D = i + a into the Ponzi, speculative and hedge regions; the firm of the example (F/D = 10%) at 4, 8 and 12%.
    (b) Its debt for ten years at the three rates (the last equation of eq:minsky-classes): 4% and 8% ACCENT, 12% AMBER
    dashed with squares."""
    p = C.ponzi_panel()
    rates, fd, a = p["rates"], 100 * p["F_D"], 100 * p["a"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(FIG_W, 2.9), gridspec_kw={"width_ratios": [1, 1.15]})
    fig.subplots_adjust(left=0.08, right=0.98, top=0.87, bottom=0.16, wspace=0.3)

    clean_axes(a1)
    x = np.linspace(0, 16, 50)
    a1.fill_between(x, 0, x, color=SHADE, lw=0, zorder=1)
    a1.fill_between(x, x, x + a, color=LIGHT, lw=0, zorder=1)
    a1.plot(x, x, color=MUTED, lw=0.9, zorder=3)
    a1.plot(x, x + a, color=MUTED, lw=0.9, zorder=3)
    _text(a1, 13.0, 4.0, T("庞氏", "Ponzi"), MUTED, size=7.8)
    _text(a1, 15.6, 17.0, T("投机", "specul-\native"), MUTED, ha="right", size=7.8)
    _text(a1, 1.0, 16.5, T("对冲", "hedge"), MUTED, size=7.8)
    # the two lines are labelled along their slope (an angle in data coordinates)
    _text(a1, 8.8, 8.8 + a + 0.5, "$F/D=i+a$", MUTED, ha="left", va="bottom", weight="normal", size=7.6, rotation=45,
          rotation_mode="anchor", transform_rotates_text=True)
    _text(a1, 4.8, 4.8 - 0.5, "$F/D=i$", MUTED, ha="left", va="top", weight="normal", size=7.6, rotation=45,
          rotation_mode="anchor", transform_rotates_text=True)
    for i in rates:
        a1.plot([100 * i], [fd], ls="none", marker="o", ms=5.0, mfc=ACCENT, mec="white", mew=0.6, zorder=6)
        _text(a1, 100 * i, fd - 1.4, f"{100 * i:g}%", ACCENT, ha="center", va="top", size=7.6)
    a1.set_xlim(0, 16)
    a1.set_ylim(0, 22)
    a1.set_xticks([0, 4, 8, 12, 16])
    a1.set_xlabel(T("利率 $i$，%", "interest rate $i$, %"))
    a1.set_ylabel(T("现金流 / 债务 $F/D$，%", "cash flow / debt $F/D$, %"))
    _title(a1, T("(a) 利率越高，同一点越往庞氏走", "(a) Higher rates move the firm toward Ponzi"))
    assert [p["classes"][i] for i in rates] == ["对冲", "投机", "庞氏"]
    assert fd >= 100 * rates[0] + a and 100 * rates[1] <= fd < 100 * rates[1] + a and fd < 100 * rates[2]

    _grid(a2)
    yrs = np.arange(len(p["paths"][rates[0]]))
    names = {0.04: T("4%（对冲）", "4% (hedge)"), 0.08: T("8%（投机）", "8% (speculative)"),
             0.12: T("12%（庞氏）", "12% (Ponzi)")}
    for i in rates:
        d = p["paths"][i]
        if i == rates[2]:
            a2.plot(yrs, d, lw=1.3, ms=3.0, mec="white", mew=0.4, zorder=5, **SECOND)
            _text(a2, 10.4, d[-1], names[i], AMBER, size=7.6)
        else:
            a2.plot(yrs, d, color=ACCENT, lw=1.6 if i == rates[0] else 1.1, zorder=4)
            _text(a2, 10.4, d[-1], names[i], ACCENT, size=7.6)
    a2.axhline(100, color=MUTED, lw=0.6, dashes=(1, 2), zorder=2)
    a2.set_xlim(0, 14.6)
    a2.set_ylim(0, 150)
    a2.set_xticks([0, 2, 4, 6, 8, 10])
    a2.set_xlabel(T("年", "years"))
    a2.set_ylabel(T("债务，期初 = 100", "debt, start = 100"))
    _title(a2, T("(b) 庞氏单位的债务越滚越大", "(b) A Ponzi unit's debt keeps growing"))
    d4, d8, d12 = (p["paths"][i] for i in rates)
    assert np.all(np.diff(d4) < 0) and np.all(np.diff(d8) < 0) and np.all(np.diff(d12) > 0)
    assert d12[-1] < 150 and d4[-1] > 0
    return fig


@figure("minsky_balances")
def minsky_balances():
    """Net lending (+) or borrowing (-) of the US private sector, the government and the rest of the world (dashed), per
    cent of GDP, 1990-2012 (Chapter 2's colours); Godley's 1999Q1 private deficit and public surplus as open circles."""
    b = C.balances_panel()
    g = C.godley_points()
    yrs = np.array(b.index, dtype=float)
    fig, ax = plt.subplots(figsize=(FIG_W, 2.8))
    fig.subplots_adjust(left=0.09, right=0.98, top=0.89, bottom=0.12)
    _grid(ax)
    ax.axhline(0, color=INK, lw=0.7, zorder=2)
    ax.plot(yrs, b.rest_of_world, color=EXTERNAL, lw=1.6, dashes=(4, 2), zorder=3)
    ax.plot(yrs, b.government, color=FISCAL, lw=1.8, zorder=4)
    ax.plot(yrs, b.private, color=OUTPUT, lw=1.8, zorder=5)
    for col, c in (("private", OUTPUT), ("government", FISCAL)):
        ax.plot([g["year"]], [g[col]], ls="none", marker="o", ms=5.4, mfc="white", mec=c, mew=1.3, zorder=6)
    _text(ax, g["year"] - 0.5, g["private"] - 0.2, T(f"戈德利：{g['private']:+.1f}", f"Godley: {g['private']:+.1f}").replace("-", "\u2212"), OUTPUT, ha="right", size=7.6)
    _text(ax, g["year"] - 0.5, g["government"] + 2.0, T(f"戈德利：{g['government']:+.1f}", f"Godley: {g['government']:+.1f}"), FISCAL, ha="right", size=7.6)
    _text(ax, 1990.3, 7.6, T("私人部门", "private sector"), OUTPUT, size=7.8)
    _text(ax, 1990.3, -8.3, T("政府", "government"), FISCAL, size=7.8)
    _text(ax, 2004.0, 7.2, T("国外", "rest of the world"), EXTERNAL, ha="center", size=7.8)
    y0 = int(b.private.idxmin())
    ax.plot([y0], [b.private.min()], ls="none", marker="o", ms=4.2, color=OUTPUT, mec="white", mew=0.6, zorder=6)
    _text(ax, y0 + 0.2, b.private.min() - 0.6, f"{b.private.min():+.1f}".replace("-", "\u2212"), OUTPUT, va="top",
          weight="normal", size=7.6)
    ax.set_xlim(1989.5, 2012.6)
    ax.set_ylim(-14.5, 12)
    ax.set_xticks([1990, 1994, 1998, 2002, 2006, 2010])
    ax.set_ylabel(T("占 GDP 的 %", "% of GDP"))
    _title(ax, T("私人部门的赤字 2000 年最深，政府的余额反向变化",
                 "The private deficit was deepest in 2000; the government's balance moved the other way"))
    assert y0 == 2000 and b.government.idxmax() == 2000
    d = b.diff().loc[1998:2003]
    assert (np.sign(d.private) == -np.sign(d.government)).all()            # the two move in opposite directions
    assert b.private.max() < 12 and b.government.min() > -14.5
    assert abs(b.private.loc[1999] - g["private"]) > 2                       # the annual data differ from Godley's
    return fig


@figure("minsky_sfc")
def minsky_sfc():
    """Godley and Lavoie's model after the nominal rate is raised from 3 to 10% (period 0 is the year of the rise):
    (a) the real deficit over real GDP, % (the new steady state dotted); (b) the debt ratio (ACCENT) and government
    purchases over GDP (AMBER dashed, squares), %."""
    s = C.sfc_panel()
    t = s["t"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(FIG_W, 2.9))
    fig.subplots_adjust(left=0.08, right=0.98, top=0.87, bottom=0.16, wspace=0.28)

    _grid(a1)
    a1.axhline(s["dgdy_new"], color=MUTED, lw=0.8, dashes=(1, 2), zorder=2)
    a1.plot(t, s["dgdy"], color=ACCENT, lw=1.6, zorder=5)
    k = int(np.argmax(s["dgdy"]))
    _text(a1, t[k] + 1.2, s["dgdy"][k], f"{s['dgdy'][k]:.1f}", ACCENT, size=7.6)
    _text(a1, 40, s["dgdy_new"] + 0.4, T(f"新稳态 {s['dgdy_new']:.1f}", f"new steady state {s['dgdy_new']:.1f}"),
          MUTED, ha="right", va="bottom", weight="normal", size=7.6)
    a1.set_xlim(0, 41)
    a1.set_ylim(0, 13)
    a1.set_xticks([0, 10, 20, 30, 40])
    a1.set_xlabel(T("提高利率以后的年数", "years after the rise"))
    a1.set_ylabel(T("实际赤字 / 实际 GDP，%", "real deficit / real GDP, %"))
    _title(a1, T("(a) 赤字先跳升，再回落", "(a) The deficit jumps, then falls back"))
    assert k == 1 and all(np.diff(s["dgdy"][1:]) < 0) and s["dgdy"][k] < 13

    _grid(a2)
    a2.plot(t, s["gy"], lw=1.3, ms=3.0, mec="white", mew=0.4, markevery=4, zorder=4, **SECOND)
    a2.plot(t, s["gdy"], color=ACCENT, lw=1.6, zorder=5)
    a2.axhline(s["gdy_new"], color=MUTED, lw=0.8, dashes=(1, 2), zorder=2)
    _text(a2, 40, s["gdy"][-1] - 3, T(f"债务 / GDP，{s['gdy'][-1]:.1f}", f"debt / GDP, {s['gdy'][-1]:.1f}"), ACCENT,
          ha="right", va="top", size=7.6)
    _text(a2, 40, s["gy"][-1] + 3, T("政府购买 / GDP", "purchases / GDP"), AMBER, ha="right", va="bottom", size=7.6)
    _text(a2, 1.2, s["gdy"][0], f"{s['gdy'][0]:.1f}", ACCENT, va="bottom", size=7.6)
    a2.set_xlim(0, 41)
    a2.set_ylim(0, 105)
    a2.set_xticks([0, 10, 20, 30, 40])
    a2.set_xlabel(T("提高利率以后的年数", "years after the rise"))
    a2.set_ylabel("%")
    _title(a2, T("(b) 债务率收敛，不发散", "(b) The debt ratio converges"))
    assert all(np.diff(s["gdy"]) > 0) and abs(s["gdy"][-1] - s["gdy_new"]) < 0.05 and s["gdy"].max() < 105
    assert s["gy"][-1] < s["gy"][0] < s["gy"][1]
    return fig
