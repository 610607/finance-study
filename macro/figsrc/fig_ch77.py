"""Figures for Chapter 77 (数字货币：加密资产、稳定币与央行数字货币).

Style as in fig_ch76.py (docs/STYLE.md §7): direct labels in the colour of their series, no legends; a single-panel
figure has no title. The colours follow their meaning (STYLE §7): the stablecoins are a stock of money, MONEY blue.
Reference lines are MUTED and dotted.
All numbers come from checks/check_ch77.py: stable_panel() (the totals the Federal Reserve's Financial Stability
Reports print in their text, snapshot digitalmoney77_facts). Every label is asserted against the numbers it shows.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "checks"))
import check_ch77 as C
from style import FIG_W, LIGHT, MONEY, MUTED, T, clean_axes, figure, halo

DOT = dict(color=MUTED, lw=0.8, dashes=(1, 2), zorder=2)
TOP = 3550                                  # the top of the labels of the dotted lines


def _grid(ax, axis="y"):
    clean_axes(ax)
    ax.grid(True, axis=axis, color=LIGHT, lw=0.6, zorder=0)
    ax.set_axisbelow(True)


def _text(ax, x, y, s, color, ha="left", va="center", weight="bold", size=7.8, linespacing=1.3, **kw):
    lab = ax.text(x, y, s, color=color, fontsize=size, ha=ha, va=va, weight=weight, linespacing=linespacing, zorder=8,
                  **kw)
    halo(lab, 2.0)
    return lab


@figure("dm_stable")
def dm_stable():
    """The total market capitalization of stablecoins, 100 million dollars (亿美元), as eleven Financial Stability
    Reports print it in their text, October 2021 to November 2026 (MONEY, with markers); dotted lines at May 2022
    (TerraUSD) and July 2025 (the GENIUS Act). A single panel: no title."""
    p = C.stable_panel()
    x, y = p["x"], p["y"]
    fig, ax = plt.subplots(figsize=(FIG_W, 2.8))
    fig.subplots_adjust(left=0.10, right=0.93, top=0.96, bottom=0.12)
    _grid(ax)
    terra, genius = p["events"]
    for xe, zh, en, side in ((terra, "2022 年 5 月\nTerraUSD 崩溃", "May 2022\nTerraUSD collapses", 1),
                             (genius, "2025 年 7 月\nGENIUS 法签署", "July 2025\nGENIUS Act", -1)):
        ax.axvline(xe, **DOT)
        _text(ax, xe + side * 0.06, TOP, T(zh, en), MUTED, ha="left" if side > 0 else "right", va="top",
              weight="normal", size=7.6)
    ax.plot(x, y, color=MONEY, lw=1.6, marker="o", ms=3.4, mec="white", mew=0.4, zorder=6)
    (y0, m0), (y1, m1) = p["dates"][0], p["dates"][-1]
    _text(ax, x[0], y[0] - 180, T(f"{y0} 年 {m0} 月\n{y[0]:,.0f}", f"{m0}/{y0}\n{y[0]:,.0f}"), MONEY, ha="left", va="top")
    k = int(y.argmax())
    _text(ax, x[k], y[k] + 120, T(f"{y[k]:,.0f}", f"{y[k]:,.0f}"), MONEY, ha="center", va="bottom")
    _text(ax, x[-1], y[-1] - 180, T(f"{y1} 年 {m1} 月\n{y[-1]:,.0f}", f"{m1}/{y1}\n{y[-1]:,.0f}"), MONEY, ha="right",
          va="top")
    assert (y0, m0, y[0]) == (2021, 10, 1300) and (y1, m1, y[-1]) == (2026, 11, 3100) and y[k] == 3200
    # the event labels (two lines, about 450 high) sit above the series where they stand
    assert y[(x > terra) & (x < terra + 0.9)].max() < TOP - 450 and y[(x < genius) & (x > genius - 0.9)].max() < TOP - 450
    assert y[k] + 120 + 220 < 3600
    ax.set_xlim(2021.5, 2027.1)
    ax.set_xticks(range(2022, 2027))
    ax.set_ylim(0, 3600)
    ax.set_yticks(range(0, 3501, 500))
    ax.set_ylabel(T("亿美元", "$100 million"))
    return fig
