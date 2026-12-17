"""Figures for Chapter 76 (货币等级、制裁与去美元化之争).

Style as in fig_ch75.py (docs/STYLE.md §7): bold titles that state the point, direct labels in the colour of their
series, no legends; a single-panel figure has no title. The colours follow their meaning (STYLE §7): the currencies of
hi_fx are MONEY; the foreign official holdings of hi_custody are EXTERNAL, a single series (AMBER is too close to
EXTERNAL to stand beside it). The second series of a panel is AMBER, dashed (4, 2) with squares; a third series of the same unit is a
light tint of the first colour, thin (STYLE §7.1).
Reference lines are MUTED and dotted.
All numbers come from checks/check_ch76.py: fx_panel() (BIS Triennial Survey, snapshot hierarchy76_fx) and
custody_panel() (H.4.1, snapshot hierarchy76_custody). Every title is asserted against the numbers it describes.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "checks"))
import check_ch76 as C
from style import AMBER, EXTERNAL, FIG_W, LIGHT, MONEY, MUTED, T, ZH, clean_axes, figure, halo, tint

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


@figure("hi_fx")
def hi_fx():
    """The share (%) of the foreign exchange turnover in which each currency is on one side, the BIS Triennial Surveys
    of April 2001-2025. (a) The US dollar (MONEY), the euro (AMBER dashed with squares) and the yen (a light tint of
    MONEY, thin). (b) The renminbi (MONEY) and the rouble (AMBER dashed with squares)."""
    a = C.fx_panel()
    yr = a["years"]
    lf = tint(MONEY, 0.5)
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(FIG_W, 4.5), gridspec_kw=dict(hspace=0.55))
    fig.subplots_adjust(left=0.09, right=0.86, top=0.94, bottom=0.07)
    # (a) the dollar, the euro and the yen
    _grid(a1)
    a1.plot(yr, a["JPY"], color=lf, lw=1.0, marker="o", ms=2.4, mec="white", mew=0.3, zorder=4)
    a1.plot(yr, a["EUR"], lw=1.3, ms=3.0, mec="white", mew=0.3, zorder=5, **SECOND)
    a1.plot(yr, a["USD"], color=MONEY, lw=1.6, marker="o", ms=3.0, mec="white", mew=0.3, zorder=6)
    _text(a1, 2025.8, a["USD"][-1], T("美元", "US dollar"), MONEY, clip_on=False)
    _text(a1, 2025.8, a["EUR"][-1], T("欧元", "euro"), AMBER, clip_on=False)
    _text(a1, 2025.8, a["JPY"][-1], T("日元", "yen"), lf, clip_on=False)
    assert a["EUR"][-1] - a["JPY"][-1] > 10 and a["USD"][-1] - a["EUR"][-1] > 50
    a1.set_xlim(2000, 2025.5)
    a1.set_xticks(range(2001, 2026, 6))
    a1.set_ylim(0, 100)
    a1.set_yticks(range(0, 101, 20))
    a1.set_ylabel(T("%", "%"))
    usd, eur = a["USD"][-1], a["EUR"][-1]
    assert (round(usd, 1), round(eur, 1)) == (89.1, 28.5) and max(a["USD"].max(), a["EUR"].max()) < 100
    _title(a1, T(f"(a) 2025 年，美元出现在 {usd:.1f}% 的成交里，欧元 {eur:.1f}%",
                 f"(a) In 2025 the dollar was on one side of {usd:.1f}% of trades, the euro {eur:.1f}%"))
    # (b) the renminbi and the rouble
    _grid(a2)
    a2.plot(yr, a["RUB"], lw=1.3, ms=3.0, mec="white", mew=0.3, zorder=5, **SECOND)
    a2.plot(yr, a["CNY"], color=MONEY, lw=1.6, marker="o", ms=3.0, mec="white", mew=0.3, zorder=6)
    _text(a2, 2025.8, a["CNY"][-1], T("人民币", "renminbi"), MONEY, clip_on=False)
    _text(a2, 2025.8, a["RUB"][-1] + 0.4, T("卢布", "rouble"), AMBER, clip_on=False)
    assert a["CNY"][-1] - (a["RUB"][-1] + 0.4) > 3
    a2.set_xlim(2000, 2025.5)
    a2.set_xticks(range(2001, 2026, 6))
    a2.set_ylim(0, 10)
    a2.set_yticks(range(0, 11, 2))
    a2.set_ylabel(T("%", "%"))
    cny, rub = a["CNY"][-1], a["RUB"][-1]
    assert round(cny, 1) == 8.6 and rub < 0.1 and max(a["CNY"].max(), a["RUB"].max()) < 10
    _title(a2, T(f"(b) 人民币升到 {cny:.1f}%，卢布不到 0.1%",
                 f"(b) The renminbi rose to {cny:.1f}%, the rouble fell below 0.1%"))
    return fig


@figure("hi_custody")
def hi_custody():
    """Marketable Treasuries held in custody at the New York Fed for foreign official and international accounts,
    trillions of dollars, every Wednesday from 4 July 2007 to 9 December 2026 (EXTERNAL), with the peak of 10 March
    2021 marked and a dotted line at 28 February 2022. A single panel: no title."""
    b = C.custody_panel()
    x = np.array([C.day_value(d) for d in b["days"]])
    y = b["tn"]
    fig, ax = plt.subplots(figsize=(FIG_W, 2.8))
    fig.subplots_adjust(left=0.09, right=0.93, top=0.96, bottom=0.12)
    _grid(ax)
    xe = C.day_value(b["event"])
    ax.axvline(xe, **DOT)
    _text(ax, xe - 0.15, 1.25, T("2022 年 2 月 28 日", "28 Feb 2022"), MUTED, ha="right", weight="normal", size=7.6)
    ax.plot(x, y, color=EXTERNAL, lw=1.4, zorder=6)
    k = b["days"].index(b["peak"])
    ax.plot([x[k]], [y[k]], ls="none", marker="o", ms=3.6, color=EXTERNAL, mec="white", mew=0.5, zorder=7)
    _text(ax, x[k] - 0.3, y[k] + 0.02, T(f"2021 年 3 月 10 日\n{y[k]:.2f}", f"10 Mar 2021\n{y[k]:.2f}"), EXTERNAL,
          ha="right", va="bottom")
    _text(ax, x[-1] + 0.2, y[-1], T(f"{y[-1]:.2f}", f"{y[-1]:.2f}"), EXTERNAL, clip_on=False)
    assert b["peak"] == "2021-03-10" and round(y[k], 2) == 3.14 and round(y[-1], 2) == 2.52
    ax.set_xlim(2007, 2027)
    ax.set_xticks(range(2008, 2027, 3))
    ax.set_ylim(1.0, 3.6)
    ax.set_yticks([1.0, 1.5, 2.0, 2.5, 3.0, 3.5])
    ax.set_ylabel(T("万亿美元", "$ trillion"))
    assert y.min() > 1.0 and y.max() < 3.3
    # the date label sits below the series, which stays above 1.9 after 2018
    assert y[x > 2018].min() > 1.9
    return fig
