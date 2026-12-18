"""Figures for Chapter 83 (综合复盘：三条长弧).

Style as in fig_ch82.py (docs/STYLE.md §7): direct labels in the colour of their series, no legends; a single-panel
figure has no title. GDP per head is OUTPUT: Japan, the first series, solid OUTPUT; Argentina, the second, AMBER dashed
(4, 2) with squares; China, a third series of the same quantity, a tint of OUTPUT (its years before 1950 are single
estimates, drawn as dots joined by a thin line). Prices are PRICE. Reference lines are MUTED and dotted.
All numbers come from checks/check_ch83.py: rel_figure() (Maddison Project Database 2023, snapshot
maddison2023_longarcs) and arg_figure_data() (INDEC's consumer prices, snapshot longarcs83_cpi). The panel titles of
fig:longarcs_arg are asserted against the numbers they describe.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "checks"))
import check_ch83 as C
from style import AMBER, FIG_W, LIGHT, MUTED, OUTPUT, PRICE, T, clean_axes, figure, halo, tint

SECOND = dict(color=AMBER, dashes=(4, 2), marker="s")
THIRD = tint(OUTPUT, 0.5)
DOT = dict(color=MUTED, lw=0.8, dashes=(1, 2), zorder=2)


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


def _month(m: str) -> float:
    """The middle of a month 'YYYY-MM', in years."""
    return int(m[:4]) + (int(m[5:7]) - 0.5) / 12


def _isolated(y: np.ndarray) -> np.ndarray:
    """The points with no neighbour on either side (a line through them would not be drawn)."""
    ok = ~np.isnan(y)
    prev = np.r_[False, ok[:-1]]
    nxt = np.r_[ok[1:], False]
    return ok & ~prev & ~nxt


@figure("longarcs_rel")
def longarcs_rel():
    """GDP per head of Japan (OUTPUT), Argentina (AMBER dashed with squares) and China (a tint of OUTPUT) as a
    percentage of that of the United States, 1870-2022. China before 1950: dots joined by a thin line. Dotted lines
    at 1966 and 2020, the years Japan and China passed Argentina. A single panel: no title."""
    d = C.rel_figure()
    x = d["years"].astype(float)
    jpn, arg, chn = d["JPN"], d["ARG"], d["CHN"]
    fig, ax = plt.subplots(figsize=(FIG_W, 3.2))
    fig.subplots_adjust(left=0.08, right=0.97, top=0.96, bottom=0.11)
    _grid(ax)
    top = 100
    for yr in d["passed"]:
        ax.axvline(yr, **DOT)
    _text(ax, d["passed"][0] - 1.5, 95, T("1966 年，日本超过阿根廷", "1966: Japan passes Argentina"), MUTED, ha="right",
          va="top", weight="normal", size=7.6)
    _text(ax, d["passed"][1] - 1.5, 95, T("2020 年，中国\n超过阿根廷", "2020: China\npasses Argentina"), MUTED,
          ha="right", va="top", weight="normal", size=7.6)
    # Argentina: dashed with squares (missing years 1871-1874 are skipped by a break in the line)
    ax.plot(x, arg, lw=1.2, ms=2.0, mec="white", mew=0.3, markevery=6, zorder=5, **SECOND)
    ax.plot(x, jpn, color=OUTPUT, lw=1.6, zorder=6)
    # the isolated years before the gaps of the 1870s and 1880s (Japan 1870 and 1874, Argentina 1870) as dots
    for y_, col in ((jpn, OUTPUT), (arg, AMBER)):
        lone = _isolated(y_)
        ax.plot(x[lone], y_[lone], ls="none", marker="o", ms=2.8, color=col, mec="white", mew=0.3, zorder=6)
    assert list(x[_isolated(jpn)]) == [1870, 1874] and list(x[_isolated(arg)]) == [1870]
    # China: the single estimates before 1950 as dots joined by a thin line, then the annual series
    early = d["chn_dots"]
    ax.plot(early.index.astype(float), early.values, color=THIRD, lw=0.8, marker="o", ms=2.6, mec="white", mew=0.3,
            zorder=4)
    ax.plot([early.index[-1], 1950], [early.values[-1], chn[list(d["years"]).index(1950)]], color=THIRD, lw=0.8, zorder=4)
    late = d["years"] >= 1950
    ax.plot(x[late], chn[late], color=THIRD, lw=1.6, zorder=4)
    # the series labels
    k = list(d["years"]).index
    _text(ax, 1905, arg[k(1905)] + 9, T("阿根廷", "Argentina"), AMBER, ha="center", va="bottom")
    _text(ax, 1925, jpn[k(1925)] - 5, T("日本", "Japan"), OUTPUT, ha="center", va="top")
    _text(ax, 1985, chn[k(1985)] + 5, T("中国", "China"), THIRD, ha="center", va="bottom")
    assert arg[k(1905)] + 9 + 8 < 95 and jpn[k(1925)] - 5 - 6 > 0 and chn[k(1985)] + 5 + 6 < arg[k(1985)]
    assert np.nanmax(arg[(x > 1900) & (x < 1910)]) < arg[k(1905)] + 9                  # the label stays above the line
    ax.set_xlim(1868, 2024)
    ax.set_xticks(range(1870, 2030, 20))
    ax.set_ylim(0, top)
    ax.set_yticks(range(0, 101, 20))
    ax.set_ylabel(T("美国 = 100", "United States = 100"))
    assert np.nanmax([np.nanmax(jpn), np.nanmax(arg), np.nanmax(chn)]) < top and np.nanmin(chn) > 0
    return fig


@figure("longarcs_arg")
def longarcs_arg():
    """(a) The twelve-month change of Argentina's national CPI, December 2017 to November 2026; (b) the monthly change,
    January 2017 to November 2026; both PRICE. Dotted lines at December 2023 and April 2025."""
    a = C.arg_figure_data()
    yoy, mom = a["yoy"], a["mom"]
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(FIG_W, 4.4), gridspec_kw=dict(hspace=0.55))
    fig.subplots_adjust(left=0.09, right=0.97, top=0.93, bottom=0.07)
    xy = np.array([_month(m) for m in yoy.index])
    xm = np.array([_month(m) for m in mom.index])
    names = {"2023-12": T("比索贬值", "devaluation"), "2025-04": T("取消购汇管制", "controls lifted")}
    for ax, x, s, top, step in ((a1, xy, yoy, 320, 50), (a2, xm, mom, 30, 5)):
        _grid(ax)
        for m in a["events"]:
            ax.axvline(_month(m), **DOT)
        ax.plot(x, s.to_numpy(), color=PRICE, lw=1.4, zorder=6)
        ax.set_xlim(2016.8, 2027.2)
        ax.set_xticks(range(2017, 2028, 1))
        ax.set_xticklabels([str(y) if y % 2 == 1 else "" for y in range(2017, 2028)])
        ax.set_ylim(0, top)
        ax.set_yticks(range(0, top + 1, step))
        ax.set_ylabel(T("%", "%"))
        assert s.max() < top and s.min() > -1
    # the devaluation labelled to the left of its line, the end of the controls to the right of its line
    _text(a1, _month("2023-12") - 0.12, 300, names["2023-12"], MUTED, ha="right", va="top", weight="normal", size=7.6)
    _text(a1, _month("2025-04") + 0.12, 300, names["2025-04"], MUTED, va="top", weight="normal", size=7.6)
    # the event labels stay clear of the line
    assert yoy["2022-06":"2023-12"].max() < 300 - 30 and yoy["2025-04":"2026-11"].max() < 300 - 30
    pk, pv = yoy.idxmax(), yoy.max()
    mk, mv = mom.idxmax(), mom.max()
    assert (pk, round(pv, 1)) == ("2024-04", 289.4) and (mk, round(mv, 1)) == ("2023-12", 25.5)
    _title(a1, T(f"(a) 年涨幅 {int(pk[:4])} 年 {int(pk[5:])} 月最高，{pv:.1f}%",
                 f"(a) Twelve-month change: highest in April {pk[:4]}, {pv:.1f}%"))
    _title(a2, T(f"(b) 月涨幅 {int(mk[:4])} 年 {int(mk[5:])} 月最高，{mv:.1f}%",
                 f"(b) Monthly change: highest in December {mk[:4]}, {mv:.1f}%"))
    return fig
