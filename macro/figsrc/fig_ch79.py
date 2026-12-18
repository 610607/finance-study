"""Figures for Chapter 79 (人口、AI 与长期增长).

Style as in fig_ch78.py (docs/STYLE.md §7): bold titles that state the point, direct labels in the colour of their
series, no legends. Population and the life-cycle model are real quantities, OUTPUT (bluish green); the second series is
AMBER, dashed (4, 2) with squares, the third a light tint of OUTPUT, thin and dash-dotted (STYLE §7.1), and the World a
MUTED dotted line. The grey vertical line marks 2024, where the projections of the medium variant begin.
All numbers come from checks/check_ch79.py: pop_panel() (World Population Prospects 2024) and life_panel() (the
life-cycle model of Chapter 39, integrated with scipy.integrate.quad). Every title is asserted against the numbers it
describes.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "checks"))
import check_ch79 as C
from style import AMBER, FIG_W, LIGHT, MUTED, OUTPUT, T, clean_axes, figure, halo, tint

LIGHT_OUTPUT = tint(OUTPUT, 0.5)
STYLES = {"日本": dict(color=OUTPUT, lw=1.6, zorder=6),
          "中国": dict(color=AMBER, lw=1.3, dashes=(4, 2), marker="s", ms=2.8, mec="white", mew=0.3, zorder=5),
          "韩国": dict(color=LIGHT_OUTPUT, lw=1.1, dashes=(5, 1.5, 1, 1.5), zorder=4),
          "世界": dict(color=MUTED, lw=1.0, dashes=(1, 1.6), zorder=3)}
NAMES = {"日本": T("日本", "Japan"), "中国": T("中国", "China"), "韩国": T("韩国", "Korea"), "世界": T("世界", "World")}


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


@figure("dg_pop")
def dg_pop():
    """(a) The share (%) of the population aged 65 and over and (b) the total dependency ratio (those aged 0-14 and 65+
    per hundred aged 15-64) of Japan (OUTPUT), China (AMBER, dashed with squares), Korea (a light tint of OUTPUT,
    dash-dotted) and the World (MUTED, dotted), 1950-2100; the projections of the medium variant from 2024 (grey
    vertical line). The lines are labelled in panel (a); panel (b) draws them the same way."""
    a = C.pop_panel()
    yr = a["years"]
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(FIG_W, 4.5), gridspec_kw=dict(hspace=0.5))
    fig.subplots_adjust(left=0.09, right=0.9, top=0.94, bottom=0.07)
    for ax, key in ((a1, "share"), (a2, "dep")):
        _grid(ax)
        ax.axvline(a["split"], color=MUTED, lw=0.7, zorder=2)
        for k in ("世界", "韩国", "中国", "日本"):
            st = dict(STYLES[k])
            if "marker" in st:
                st["markevery"] = 10
            ax.plot(yr, a[k][key], **st)
        ax.set_xlim(1950, 2100)
        ax.set_xticks(range(1950, 2101, 25))
    # (a) the share aged 65 and over, labelled at the right end
    ends = {k: a[k]["share"][-1] for k in ("日本", "中国", "韩国", "世界")}
    place = {"中国": ends["中国"] + 2.6, "韩国": ends["韩国"] - 2.6, "日本": ends["日本"] - 0.6, "世界": ends["世界"]}
    ys = sorted(place.values())
    assert min(np.diff(ys)) > 4.0 and place["中国"] > place["韩国"]          # the labels do not touch
    for k, y in place.items():
        _text(a1, 2102, y, NAMES[k], STYLES[k]["color"] if k != "韩国" else tint(OUTPUT, 0.7), clip_on=False)
    _text(a1, a["split"] + 1.5, 52, T("2024 年以后为预测", "projections from 2024"), MUTED, weight="normal", size=7.6)
    a1.set_ylim(0, 55)
    a1.set_yticks(range(0, 56, 10))
    a1.set_ylabel("%")
    j50, k50 = a["日本"]["share"][2050 - 1950], a["韩国"]["share"][2050 - 1950]
    assert (round(j50, 1), round(k50, 1)) == (37.5, 39.7) and max(v["share"].max() for k, v in a.items()
                                                                  if k in C.LOCS) < 50
    _title(a1, T(f"(a) 65 岁及以上的比重：2050 年日本 {j50:.1f}%，韩国 {k50:.1f}%",
                 f"(a) Share aged 65 and over: Japan {j50:.1f}%, Korea {k50:.1f}% in 2050"))
    # (b) the total dependency ratio
    dj = a["日本"]["dep"]
    lo = int(yr[np.argmin(dj)])
    a2.plot([lo], [dj.min()], ls="none", marker="o", ms=3.4, color=OUTPUT, mec="white", mew=0.5, zorder=7)
    _text(a2, lo, dj.min() - 7, T(f"{lo} 年 {dj.min():.1f}", f"{lo}: {dj.min():.1f}"), OUTPUT, ha="center", va="top")
    a2.set_ylim(0, 140)
    a2.set_yticks(range(0, 141, 20))
    a2.set_ylabel(T("每百人", "per 100"))
    assert lo == 1992 and round(dj.min(), 1) == 42.9 and round(dj[2050 - 1950], 1) == 95.0
    assert max(v["dep"].max() for k, v in a.items() if k in C.LOCS) < 140
    _title(a2, T(f"(b) 总抚养比：日本 {lo} 年最低，{dj.min():.1f}；2050 年 {dj[2050 - 1950]:.1f}",
                 f"(b) Total dependency ratio: Japan's low {dj.min():.1f} in {lo}; {dj[2050 - 1950]:.1f} in 2050"))
    return fig


@figure("dg_life")
def dg_life():
    """The life-cycle model of Chapter 39 (work 40 years, interest zero, no pension) against population growth from 0
    to 4%: (a) the saving rate (%), (b) the ratio of wealth to labour income; a life of 50 years (OUTPUT) and of 55 years
    (AMBER, dashed with squares)."""
    b = C.life_panel()
    n = b["n"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(FIG_W, 2.6), gridspec_kw=dict(wspace=0.32))
    fig.subplots_adjust(left=0.08, right=0.97, top=0.88, bottom=0.17)
    st = {50: dict(color=OUTPUT, lw=1.6, zorder=6),
          55: dict(color=AMBER, lw=1.3, dashes=(4, 2), marker="s", ms=2.8, mec="white", mew=0.3, markevery=5, zorder=5)}
    lab = {50: T("一生 50 年", "life of 50 years"), 55: T("一生 55 年", "life of 55 years")}
    for ax, key in ((a1, "s"), (a2, "W")):
        _grid(ax)
        for L in (50, 55):
            ax.plot(n, b[L][key], **st[L])
        ax.set_xlim(0, 4)
        ax.set_xticks(range(0, 5))
        ax.set_xlabel(T("人口增长率，%", "population growth, %"))
    i2 = int(np.argmin(abs(n - 2)))
    s50, s55 = b[50]["s"][i2], b[55]["s"][i2]
    _text(a1, 2.6, b[55]["s"][26] + 2.2, lab[55], AMBER, ha="right")
    _text(a1, 2.6, b[50]["s"][26] - 2.2, lab[50], OUTPUT, ha="left")
    a1.set_ylim(0, 20)
    a1.set_yticks(range(0, 21, 5))
    a1.set_ylabel("%")
    assert (round(s50, 1), round(s55, 1)) == (8.2, 11.9) and b[55]["s"].max() < 20
    _title(a1, T(f"(a) 储蓄率：增长 2% 时 {s50:.1f}% 与 {s55:.1f}%",
                 f"(a) Saving rate: {s50:.1f}% and {s55:.1f}% at 2%"))
    w50, w55 = b[50]["W"][0], b[55]["W"][0]
    _text(a2, 2.2, b[55]["W"][22] + 0.55, lab[55], AMBER)
    _text(a2, 1.8, b[50]["W"][18] - 0.55, lab[50], OUTPUT, ha="right")
    a2.set_ylim(2, 8)
    a2.set_yticks(range(2, 9))
    assert (round(w50, 1), round(w55, 1)) == (5.0, 7.5) and b[50]["W"].min() > 3
    _title(a2, T(f"(b) 财富收入比：零增长时 {w50:.0f} 与 {w55:.1f}",
                 f"(b) Wealth-income ratio: {w50:.0f} and {w55:.1f} at zero growth"))
    return fig
