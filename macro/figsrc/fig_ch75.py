"""Figures for Chapter 75 (财政主导与财政价格理论).

Style as in fig_ch74.py (docs/STYLE.md §7): bold titles that state the point, direct labels in the colour of their
series, no legends; a single-panel figure has no title. Government debt and government bond yields are FISCAL; the
second series of a panel (the policy rate too) is AMBER, dashed (4, 2) with squares; a third series of the same unit is
a light tint of the first colour, thin (STYLE §7.1). Reference lines are MUTED and dotted.
All numbers come from checks/check_ch75.py: gilt_panel() (Bank of England Database, snapshot fiscal75_gilts),
debt_panel() (AMECO, snapshot fiscal75_ameco) and yields_panel() (Ministry of Finance, Japan, fiscal75_jgb; H.15,
stagnation_us; BIS, inflation21_series). Every title is asserted against the numbers it describes.
"""
from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "checks"))
import check_ch75 as C
from style import AMBER, FIG_W, FISCAL, LIGHT, MUTED, T, ZH, clean_axes, figure, halo, tint

SECOND = dict(color=AMBER, dashes=(4, 2), marker="s")
DOT = dict(color=MUTED, lw=0.8, dashes=(1, 2), zorder=2)


def _title(ax, s, size=9.0):
    ax.set_title(s, fontsize=size, weight="bold", loc="left", pad=4)


def _grid(ax, axis="y"):
    clean_axes(ax)
    ax.grid(True, axis=axis, color=LIGHT, lw=0.6, zorder=0)
    ax.set_axisbelow(True)


def _text(ax, x, y, s, color, ha="left", va="center", weight="bold", size=7.8, linespacing=1.3, **kw):
    lab = ax.text(x, y, s, color=color, fontsize=size, ha=ha, va=va, weight=weight, linespacing=linespacing, zorder=8,
                  **kw)
    halo(lab, 2.0)
    return lab


def _day(d: str, start: str = "2022-09-01") -> int:
    return (dt.date.fromisoformat(d) - dt.date.fromisoformat(start)).days


@figure("fd_gilt")
def fd_gilt():
    """The 10-year (FISCAL) and 20-year (AMBER dashed with squares) par yields of gilts, every business day from 1
    September to 30 December 2022, with dotted lines at the Growth Plan (23 September), the first and last days of the
    Bank of England's purchases (28 September, 14 October) and Truss's resignation (20 October). A single panel: no
    title."""
    a = C.gilt_panel()
    x = np.array([_day(d) for d in a["days"]])
    g10, g20 = a["gilt10"], a["gilt20"]
    fig, ax = plt.subplots(figsize=(FIG_W, 2.9))
    fig.subplots_adjust(left=0.09, right=0.97, top=0.96, bottom=0.12)
    _grid(ax)
    names = {"增长计划": T("增长计划", "Growth Plan"), "开始买进": T("开始买进", "purchases begin"),
             "买进结束": T("买进结束", "purchases end"), "特拉斯辞职": T("特拉斯辞职", "Truss resigns")}
    low = 2.75
    for d, s in a["events"]:
        xd = _day(d)
        ax.axvline(xd, **DOT)
        lab = names[s] if not ZH else "\n".join(s)                 # Chinese labels stand upright, one character a line
        _text(ax, xd + 0.8, low + 0.05, lab, MUTED, va="bottom", weight="normal", size=7.6,
              rotation=0 if ZH else 90, linespacing=1.0)
        # the labels sit below the lines: from 22 September to 25 October both yields stay above 3.9
    i0, i1 = a["days"].index("2022-09-22"), a["days"].index("2022-10-25")
    assert min(g10[i0 + 1:i1].min(), g20[i0 + 1:i1].min()) > 3.75
    ax.plot(x, g20, lw=1.3, ms=2.0, mec="white", mew=0.3, markevery=2, zorder=5, **SECOND)
    ax.plot(x, g10, color=FISCAL, lw=1.6, zorder=6)
    # the series labels in late November, where the twenty-year yield lies above the ten-year
    k = a["days"].index("2022-11-21")
    _text(ax, x[k], g20[k] + 0.22, T("二十年期", "20-year"), AMBER, va="bottom")
    _text(ax, x[k], g10[k] - 0.22, T("十年期", "10-year"), FISCAL, va="top")
    win = slice(k - 2, k + 8)
    assert (g20[win] > g10[win]).all() and g20[win].max() < g20[k] + 0.2 and g10[win].min() > g10[k] - 0.2
    ticks = ["2022-09-01", "2022-10-01", "2022-11-01", "2022-12-01"]
    ax.set_xticks([_day(d) for d in ticks])
    ax.set_xticklabels([T(f"{int(d[5:7])} 月 1 日", dt.date.fromisoformat(d).strftime("1 %b")) for d in ticks])
    ax.set_xlim(-2, _day("2022-12-30") + 2)
    ax.set_ylim(low, 5.0)
    ax.set_yticks([3.0, 3.5, 4.0, 4.5, 5.0])
    ax.set_ylabel(T("%", "%"))
    assert g10.min() > low + 0.25 and max(g10.max(), g20.max()) < 5.0
    # the label columns (four or five characters of 7.6 pt) stay below the yields of their days
    assert low + 0.05 + 5 * 7.6 / 72 * (5.0 - low) / (2.9 * 0.84) < 3.75
    return fig


@figure("fd_debt")
def fd_debt():
    """(a) Gross government debt and (b) interest paid, per cent of GDP, 2000-2025: Japan (FISCAL), the United States
    (AMBER dashed with squares) and the United Kingdom (a light tint of FISCAL, thin). Japan's interest of 2025 is
    missing in the AMECO vintage."""
    b = C.debt_panel()
    yr = b["years"]
    lf = tint(FISCAL, 0.5)
    names = {"JPN": T("日本", "Japan"), "USA": T("美国", "United States"), "GBR": T("英国", "United Kingdom")}
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(FIG_W, 4.6), gridspec_kw=dict(hspace=0.5))
    fig.subplots_adjust(left=0.09, right=0.84, top=0.94, bottom=0.07)
    # (a) debt
    _grid(a1)
    a1.plot(yr, b["debt_GBR"], color=lf, lw=1.0, zorder=4)
    a1.plot(yr, b["debt_USA"], lw=1.3, ms=2.2, mec="white", mew=0.3, markevery=2, zorder=5, **SECOND)
    a1.plot(yr, b["debt_JPN"], color=FISCAL, lw=1.6, zorder=6)
    ends = {c: b[f"debt_{c}"][-1] for c in ("JPN", "USA", "GBR")}
    shown = {"JPN": ends["JPN"], "USA": ends["USA"] + 6, "GBR": ends["GBR"] - 6}
    for c, col in (("JPN", FISCAL), ("USA", AMBER), ("GBR", lf)):
        _text(a1, 2025.8, shown[c], names[c], col, clip_on=False)
    assert shown["USA"] - shown["GBR"] > 22 and shown["JPN"] - shown["USA"] > 22
    a1.set_xlim(2000, 2025.5)
    a1.set_xticks(range(2000, 2026, 5))
    a1.set_ylim(0, 260)
    a1.set_yticks(range(0, 261, 50))
    a1.set_ylabel(T("占 GDP 的 %", "% of GDP"))
    assert max(b[f"debt_{c}"].max() for c in ("JPN", "USA", "GBR")) < 260
    jp, us, gb = (C.am(c, 2025, "debt") for c in ("JPN", "USA", "GBR"))
    assert (round(jp, 1), round(us, 1), round(gb, 1)) == (205.7, 124.8, 102.0)
    _title(a1, T(f"(a) 2025 年，日本的债务是 GDP 的 {jp:.1f}%，美国 {us:.1f}%，英国 {gb:.1f}%",
                 f"(a) Debt in 2025: Japan {jp:.1f}% of GDP, the US {us:.1f}%, the UK {gb:.1f}%"))
    # (b) interest
    _grid(a2)
    a2.plot(yr, b["int_GBR"], color=lf, lw=1.0, zorder=4)
    a2.plot(yr, b["int_USA"], lw=1.3, ms=2.2, mec="white", mew=0.3, markevery=2, zorder=5, **SECOND)
    a2.plot(yr, b["int_JPN"], color=FISCAL, lw=1.6, zorder=6)
    j24 = b["int_JPN"][-2]
    _text(a2, 2025.8, b["int_USA"][-1], names["USA"], AMBER, clip_on=False)
    _text(a2, 2025.8, b["int_GBR"][-1] - 0.25, names["GBR"], lf, clip_on=False)
    _text(a2, 2024.8, j24, names["JPN"], FISCAL, clip_on=False)
    assert b["int_USA"][-1] - (b["int_GBR"][-1] - 0.25) > 0.55 and (b["int_GBR"][-1] - 0.25) - j24 > 0.55
    a2.set_xlim(2000, 2025.5)
    a2.set_xticks(range(2000, 2026, 5))
    a2.set_ylim(0, 5.5)
    a2.set_yticks(range(0, 6))
    a2.set_ylabel(T("占 GDP 的 %", "% of GDP"))
    us25, jp24 = C.am("USA", 2025, "interest"), C.am("JPN", 2024, "interest")
    assert np.nanmax(np.concatenate([b["int_USA"], b["int_GBR"], b["int_JPN"]])) < 5.5
    assert (round(us25, 1), round(jp24, 1)) == (4.8, 1.2) and np.isnan(b["int_JPN"][-1])
    _title(a2, T(f"(b) 美国的利息 2025 年是 GDP 的 {us25:.1f}%，日本 2024 年只有 {jp24:.1f}%",
                 f"(b) Interest: the US {us25:.1f}% of GDP in 2025, Japan only {jp24:.1f}% in 2024"))
    return fig


@figure("fd_yields")
def fd_yields():
    """(a) The 10-year (FISCAL) and 30-year (AMBER dashed with squares) JGB yields, every business day from 4 January
    2024 to 30 November 2026. (b) The 10-year Treasury yield (FISCAL, monthly mean, H.15) and the midpoint of the target
    range of the federal funds rate (AMBER dashed with squares, end of month, BIS), January 2019 to November 2026."""
    c = C.yields_panel()
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(FIG_W, 4.6), gridspec_kw=dict(hspace=0.5))
    fig.subplots_adjust(left=0.09, right=0.86, top=0.94, bottom=0.07)
    # (a) Japan
    _grid(a1)
    x = np.array([C.day_value(d) for d in c["days"]])
    j10, j30 = c["jgb10"], c["jgb30"]
    a1.plot(x, j30, lw=1.2, ms=1.8, mec="white", mew=0.2, markevery=40, zorder=5, **SECOND)
    a1.plot(x, j10, color=FISCAL, lw=1.4, zorder=6)
    _text(a1, x[-1] + 0.06, j30[-1], T("三十年期", "30-year"), AMBER, clip_on=False)
    _text(a1, x[-1] + 0.06, j10[-1], T("十年期", "10-year"), FISCAL, clip_on=False)
    assert j30[-1] - j10[-1] > 0.6
    i10, i30 = int(np.argmax(j10)), int(np.argmax(j30))
    for i, arr, col in ((i10, j10, FISCAL), (i30, j30, AMBER)):
        a1.plot([x[i]], [arr[i]], ls="none", marker="o", ms=3.6, color=col, mec="white", mew=0.5, zorder=7)
    a1.set_xlim(2024, 2027)
    a1.set_xticks([2024, 2025, 2026, 2027])
    a1.set_ylim(0, 4.6)
    a1.set_yticks(range(0, 5))
    a1.set_ylabel(T("%", "%"))
    assert (c["days"][i10], c["days"][i30]) == ("2026-10-07", "2026-10-06") and j30.max() < 4.6
    _title(a1, T(f"(a) 日本：十年期 2026 年 10 月 7 日最高，{j10[i10]:.2f}%；三十年期 10 月 6 日，{j30[i30]:.2f}%",
                 f"(a) Japan: peaks of {j10[i10]:.2f}% (10-year) and {j30[i30]:.2f}% (30-year), October 2026"))
    # (b) the United States
    _grid(a2)
    m = np.array([C.month_value(k) for k in c["months"]])
    g, ff = c["gs10"], c["ff"]
    a2.plot(m, ff, lw=1.2, ms=2.4, mec="white", mew=0.3, markevery=6, drawstyle="steps-post", zorder=5, **SECOND)
    a2.plot(m, g, color=FISCAL, lw=1.6, zorder=6)
    _text(a2, m[-1] + 0.15, g[-1] + 0.25, T("十年期国债", "10-year"), FISCAL, clip_on=False)
    _text(a2, m[-1] + 0.15, ff[-1] - 0.25, T("联邦基金利率\n（中点）", "federal funds\n(midpoint)"), AMBER,
          clip_on=False)
    assert (g[-1] + 0.25) - (ff[-1] - 0.25) > 1.0
    k = int(np.argmax(g))
    a2.plot([m[k]], [g[k]], ls="none", marker="o", ms=3.6, color=FISCAL, mec="white", mew=0.5, zorder=7)
    a2.set_xlim(2019, 2027)
    a2.set_xticks(range(2019, 2028, 2))
    a2.set_ylim(0, 6)
    a2.set_yticks(range(0, 7, 2))
    a2.set_ylabel(T("%", "%"))
    assert c["months"][k] == "2026-10" and round(g[k], 2) == 5.13 and max(g.max(), ff.max()) < 6 and ff.min() >= 0
    _title(a2, T(f"(b) 美国：十年期 2026 年 10 月平均 {g[k]:.2f}%，是 2019 年以来最高",
                 f"(b) The US: the 10-year averaged {g[k]:.2f}% in October 2026, the highest since 2019"))
    return fig
