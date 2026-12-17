"""Figures for Chapter 71 (异质性与不平等).

Style as in fig_ch70.py (docs/STYLE.md §7): bold titles that state the point, direct labels in the colour of their
series, no legends. The first series of a panel is ACCENT; the second is AMBER, dashed (4, 2) with squares. Reference
lines (zero) are MUTED and dotted.
All numbers come from checks/check_ch71.py: shares_panel() (the direct effect's share by eq. (8) of Kaplan, Moll and
Violante with the parameters of Example 71.1, their HANK's 20 per cent, and the one-asset HANK of sequence-jacobian
solved there), quarters_panel() (the same model's quarterly consumption response and its four parts) and top10_panel()
(Piketty's table S9.4, snapshot heterogeneity_top10). Every title is asserted against the numbers it describes.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "checks"))
import check_ch71 as C
from style import ACCENT, AMBER, FIG_W, FISCAL, INSTIT, LIGHT, MUTED, OUTPUT, T, clean_axes, figure, halo, tint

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


def _pct(v: float) -> str:
    """A share as the chapter writes it: whole per cents, one decimal below ten."""
    return f"{v:.1f}%" if v < 10 else f"{v:.0f}%"


@figure("het_hank")
def het_hank():
    """(a) The direct effect's share of the consumption response: RANK and TANK at impact (ACCENT), Kaplan, Moll and
    Violante's HANK and the one-asset HANK of sequence-jacobian over the first year (AMBER). (b) The one-asset HANK's
    change of consumption by quarter (percentage points of steady-state consumption): the total (ACCENT), the direct
    effect (AMBER dashed with squares), wages (OUTPUT), taxes (FISCAL) and profits (INSTIT), with zero (dotted)."""
    a, b = C.shares_panel(), C.quarters_panel()
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(FIG_W, 4.6), gridspec_kw=dict(hspace=0.58, height_ratios=[1, 1.45]))
    fig.subplots_adjust(left=0.16, right=0.88, top=0.94, bottom=0.08)
    # (a) the shares
    _grid(a1, axis="x")
    share, labels, impact = a["share"], a["labels"], a["impact"]
    y = np.arange(len(share))[::-1]
    names = [T("RANK", "RANK"), T("TANK（$\\Lambda=0.3$）", "TANK ($\\Lambda=0.3$)"),
             T("HANK（KMV）", "HANK (KMV)"), T("HANK（SSJ）", "HANK (SSJ)")]
    assert labels == ["RANK", "TANK", "HANK (KMV)", "HANK (SSJ)"] and impact == [True, True, False, False]
    for yi, v, now in zip(y, share, impact):
        col = ACCENT if now else AMBER
        a1.barh(yi, v, height=0.62, color=col, zorder=3)
        when = T("冲击当时", "at impact") if now else T("第一年", "first year")
        _text(a1, v + 1.5, yi, f"{_pct(v)}  {when}", col)
    a1.set_yticks(y)
    a1.set_yticklabels(names)
    a1.tick_params(axis="y", length=0)
    a1.set_xlim(0, 130)
    a1.set_xticks(range(0, 101, 20))
    a1.set_ylim(-0.6, len(share) - 0.4)
    a1.set_xlabel(T("直接效应占消费反应的份额，%", "direct effect, % of the consumption response"))
    _title(a1, T(f"(a) 直接效应的份额：RANK 冲击当时 {share[0]:.0f}%，Kaplan 等人的 HANK 第一年 {share[2]:.0f}%",
                 f"(a) The direct effect: {share[0]:.0f}% in RANK at impact, {share[2]:.0f}% in Kaplan et al.'s HANK in "
                 f"the first year"))
    assert round(share[0]) == 99 and share[2] == 20 and round(share[1], 1) == 69.3 and round(share[3], 1) == 4.6
    assert share == sorted(share, reverse=True) and share[0] + 1.5 < 105
    # (b) the quarters
    _grid(a2)
    a2.axhline(0, **DOT)
    q = b["q"]
    a2.plot(q, b["total"], color=ACCENT, lw=1.6, zorder=6)
    a2.plot(q, b["r"], lw=1.3, ms=3.0, mec="white", mew=0.4, zorder=5, **SECOND)
    lines = (("w", OUTPUT, T("工资", "wages")), ("Tax", FISCAL, T("税", "taxes")), ("Div", INSTIT, T("利润", "profits")))
    for k, col, _ in lines:
        a2.plot(q, b[k], color=col, lw=1.1, zorder=4)
    _text(a2, q[1] + 0.25, b["total"][1] + 0.012, T("总反应", "total"), ACCENT)
    # the end labels, placed by hand and kept apart (asserted below)
    ends = {"w": 0.042, "Tax": 0.019, "Div": -0.015, "r": -0.041}
    for k, col, s in (*lines, ("r", AMBER, T("直接效应", "direct effect"))):
        _text(a2, q[-1] + 0.35, ends[k], s, col, clip_on=False)
        assert abs(ends[k] - b[k][-1]) < 0.01, k
    v = sorted(ends.values())
    assert min(np.diff(v)) > 0.02 and abs(b["total"][-1]) < 1e-3
    a2.set_xlim(-0.3, q[-1] + 0.2)
    a2.set_xticks(q)
    a2.set_ylim(-0.07, 0.21)
    a2.set_xlabel(T("冲击以后的季度（0 = 当季）", "quarters after the shock (0 = impact)"))
    a2.set_ylabel(T("百分点", "points"))
    t0, r0 = b["total"][0], b["r"][0]
    _title(a2, T(f"(b) 当季消费比稳态高 {t0:.2f}%，利率本身只贡献 {r0:.2f} 个百分点",
                 f"(b) Consumption rises {t0:.2f}% at impact; the rate itself adds only {r0:.2f} points"))
    assert round(t0, 2) == 0.19 and round(r0, 2) == 0.05 and r0 < b["w"][0] and r0 < b["Tax"][0]
    assert max(b["total"]) < 0.21 and min(min(b[k]) for k in ("r", "w", "Tax", "Div")) > -0.07
    return fig


@figure("het_top10")
def het_top10():
    """The top decile's share of income, decade averages, 1900-2010: the United States (ACCENT), the United Kingdom
    (AMBER dashed with squares) and France (a light tint of ACCENT, thin: a third series of the same quantity takes a
    shade of the first colour, STYLE §7.1). A single panel: no title (STYLE §7.1); the numbers the text gives are
    asserted."""
    light = tint(ACCENT, 0.5)
    d = C.top10_panel()
    ys, us, uk, fr = np.array(d["years"]), d["us"], d["uk"], d["fr"]
    fig, ax = plt.subplots(figsize=(FIG_W, 2.9))
    fig.subplots_adjust(left=0.09, right=0.86, top=0.96, bottom=0.12)
    _grid(ax)
    ax.plot(ys, us, color=ACCENT, lw=1.5, marker="o", ms=3.0, mec="white", mew=0.4, zorder=6)
    ax.plot(ys, uk, lw=1.3, ms=3.0, mec="white", mew=0.4, zorder=5, **SECOND)
    ax.plot(ys, fr, color=light, lw=1.1, zorder=4)
    for s, v, col in ((T("美国", "United States"), us[-1], ACCENT), (T("英国", "United Kingdom"), uk[-1], AMBER),
                      (T("法国", "France"), fr[-1], light)):
        _text(ax, ys[-1] + 2.5, v, s, col, clip_on=False)
    ax.set_xlim(1896, 2014)
    ax.set_xticks(range(1900, 2011, 10))
    ax.tick_params(axis="x", labelsize=7.6)
    ax.set_ylim(25, 50)
    ax.set_ylabel("%")
    k70 = list(ys).index(1970)
    assert round(us[k70], 1) == 33.4 and round(us[-1], 1) == 47.9 and ys[-1] == 2010
    assert us[-1] - uk[-1] > 3 and uk[-1] - fr[-1] > 3            # the end labels stay apart
    assert max(us.max(), uk.max(), fr.max()) < 50 and min(us.min(), uk.min(), fr.min()) > 25
    return fig
