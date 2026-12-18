"""Figures for Chapter 81 (宏观数据可信吗).

Style as in fig_ch80.py (docs/STYLE.md §7): direct labels in the colour of their bars, no legends. The estimates and the
figures that stood (the 8% group, the revised deficits) are OUTPUT (bluish green); what was published at the time and
then corrected is MUTED grey; the one quantity singled out, the published Soviet figure and the Greek military
expenditure, is AMBER, hatched.
All numbers come from checks/check_ch81.py: soviet() (table 1 of Harrison 2003, the nine estimates for 1980 as % of
GNP) and greece() (the summary and table 1 of the European Commission's report of January 2010). The single panel of
fig:dr_soviet has no title; the titles of fig:dr_greece are asserted against the numbers they describe.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "checks"))
import check_ch81 as C
from style import AMBER, FIG_W, INK, LIGHT, MUTED, OUTPUT, T, clean_axes, figure, halo, tint

HATCH = "////"
LABEL = {"t_diahi": T("美国国防情报局（高）", "US DIA (high)"), "t_leehi": T("William T. Lee（高）", "William T. Lee (high)"),
         "t_dialo": T("美国国防情报局（低）", "US DIA (low)"), "t_cia": T("美国中央情报局", "US CIA"),
         "t_leelo": T("William T. Lee（低）", "William T. Lee (low)"), "t_stein": T("Dmitri Steinberg", "Dmitri Steinberg"),
         "t_b1989": T("苏联预算，1989 年的口径", "USSR budget, 1989 basis"),
         "t_sipri": T("斯德哥尔摩国际和平研究所", "SIPRI"),
         "t_contemp": T("苏联预算，当时公布的口径", "USSR budget, as published")}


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


def _bar_style(kind):
    """The look of one bar: corrected or high (grey), standing (green), singled out (amber, hatched)."""
    if kind == "amber":
        return dict(color=tint(AMBER, 0.15), ec=AMBER, lw=0.8, hatch=HATCH)
    return dict(color={"grey": MUTED, "green": OUTPUT}[kind], lw=0)


@figure("dr_soviet")
def dr_soviet():
    """Table 1 of Harrison (2003): the nine estimates of Soviet military spending in 1980, % of GNP, top to bottom as he
    prints them. Grey: the six between 13 and 17 per cent; green: the two at about 8 per cent; amber, hatched: the
    figure published at the time."""
    sv = C.soviet()
    ids, gnp, group = sv["ids"], sv["gnp"], sv["group"]
    kind = {"high": "grey", "eight": "green", "published": "amber"}
    col = {"grey": MUTED, "green": OUTPUT, "amber": AMBER}
    fig, ax = plt.subplots(figsize=(FIG_W, 2.85))
    fig.subplots_adjust(left=0.33, right=0.97, top=0.97, bottom=0.15)
    _grid(ax, "x")
    y = np.arange(len(ids))[::-1]
    for yi, rid in zip(y, ids):
        k = kind[group[rid]]
        ax.barh(yi, gnp[rid], height=0.66, zorder=3, **_bar_style(k))
        _text(ax, gnp[rid] + 0.25, yi, f"{gnp[rid]:.1f}", col[k])
    ax.set_yticks(y)
    ax.set_yticklabels([LABEL[r] for r in ids])
    for lab, rid in zip(ax.get_yticklabels(), ids):
        lab.set_color(col[kind[group[rid]]] if group[rid] != "high" else INK)
    ax.tick_params(axis="y", length=0)
    ax.set_xlim(0, 20)
    ax.set_xticks(range(0, 21, 5))
    ax.set_xlabel(T("占国民生产总值的百分比", "per cent of GNP"))
    ax.set_ylim(-0.6, len(ids) - 0.4)
    assert [gnp[r] for r in ids] == sorted(gnp.values(), reverse=True)
    assert sum(k == "high" for k in group.values()) == 6 and group["t_contemp"] == "published"
    return fig


@figure("dr_greece")
def dr_greece():
    """(a) The revision of 2004: for each year 2000-2003, the deficit notified in March 2004 (grey), the military
    expenditure the September notification added (amber, hatched) and the rest of the revision (green); the three add
    up to the deficit notified in September. (b) The revision of 21 October 2009: the deficits of 2008 and the planned
    deficit of 2009, as reported before (grey) and on 21 October (green)."""
    g = C.greece()
    yrs, march, mil, rest, sept, rev = g["years"], g["march"], g["mil"], g["rest"], g["sept"], g["rev"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(FIG_W, 2.9), gridspec_kw=dict(width_ratios=[1.75, 1], wspace=0.28))
    fig.subplots_adjust(left=0.08, right=0.98, top=0.88, bottom=0.12)
    for ax in (a1, a2):
        _grid(ax, "y")
    x = np.arange(len(yrs))
    a1.bar(x, march, 0.6, zorder=3, **_bar_style("grey"))
    a1.bar(x, mil, 0.6, bottom=march, zorder=3, **_bar_style("amber"))
    a1.bar(x, rest, 0.6, bottom=np.add(march, mil), zorder=3, **_bar_style("green"))
    for xi, s in zip(x, sept):
        _text(a1, xi, s + 0.25, f"{s:.1f}", INK, ha="center", va="bottom")
    j = len(yrs) - 1                                    # the labels sit beside the last bar, each level with its part
    _text(a1, j + 0.36, march[j] / 2, T("3 月", "March"), MUTED)
    _text(a1, j + 0.36, march[j] + mil[j] / 2, T("军费", "military"), AMBER)
    _text(a1, j + 0.36, march[j] + mil[j] + rest[j] / 2, T("其余", "rest"), OUTPUT)
    a1.set_xticks(x)
    a1.set_xticklabels([str(v) for v in yrs])
    a1.set_xlim(-0.5, len(yrs) - 0.5 + 0.65)
    a1.set_ylim(0, 14)
    a1.set_yticks(range(0, 15, 2))
    a1.set_ylabel(T("占 GDP 的百分比", "% of GDP"))
    assert min(rev) > 2 and all(abs(s - (m + x_ + r)) < 1e-9 for s, m, x_, r in zip(sept, march, mil, rest))
    _title(a1, T("(a) 2004 年：每年上调两个百分点以上", "(a) 2004: each year up by over two points"))
    xb = np.arange(len(g["b_years"]))
    w = 0.36
    a2.bar(xb - w / 2, g["b_before"], w, zorder=3, **_bar_style("grey"))
    a2.bar(xb + w / 2, g["b_after"], w, zorder=3, **_bar_style("green"))
    for xi, b, a in zip(xb, g["b_before"], g["b_after"]):
        _text(a2, xi - w / 2, b + 0.25, f"{b:.1f}", MUTED, ha="center", va="bottom")
        _text(a2, xi + w / 2, a + 0.25, f"{a:.1f}", OUTPUT, ha="center", va="bottom")
    a2.set_xticks(xb)
    a2.set_xticklabels([str(v) for v in g["b_years"]])
    a2.set_xlim(-0.6, len(xb) - 0.4)
    a2.set_ylim(0, 14)
    a2.set_yticks(range(0, 15, 2))
    _text(a2, xb[0] - w / 2 - 0.05, 10.6, T("此前", "before"), MUTED, ha="left")
    _text(a2, xb[0] - w / 2 - 0.05, 9.4, T("21 日", "21 Oct"), OUTPUT, ha="left")
    ratio = g["b_after"][1] / g["b_before"][1]
    assert 3 < ratio < 3.5
    _title(a2, T("(b) 2009 年：计划赤字改为三倍多", "(b) 2009: the plan more than tripled"))
    return fig
