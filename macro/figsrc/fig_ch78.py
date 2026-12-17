"""Figures for Chapter 78 (关税、碎片化与供给冲击).

Style as in fig_ch76.py (docs/STYLE.md §7): bold titles that state the point, direct labels in the colour of their
series, no legends; a single-panel figure has no title. The colours follow their meaning (STYLE §7): the effective tariff
rate of fr_tariff (a) is a tax, FISCAL; the dollar index of fr_tariff (b) and the import shares of fr_shares are
EXTERNAL. AMBER is too close to EXTERNAL to stand beside it, so the second series of fr_shares (Mexico) is a dark shade
of EXTERNAL, dashed (4, 2) with squares, and the third (Vietnam) a light tint of EXTERNAL, thin and dash-dotted
(STYLE §7.1). Reference lines are MUTED and dotted.
All numbers come from checks/check_ch78.py: tariff_panel() (customs duties of the Monthly Treasury Statement over the
Census Bureau's imports), dollar_panel() (G.5) and shares_panel() (Census Bureau). Every title is asserted against the
numbers it describes.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "checks"))
import check_ch78 as C
from style import EXTERNAL, FIG_W, FISCAL, LIGHT, MUTED, T, clean_axes, figure, halo, tint

DOT = dict(color=MUTED, lw=0.8, dashes=(1, 2), zorder=2)
DARK = tuple(0.62 * np.array(tint(EXTERNAL, 1.0)))                    # a dark shade of EXTERNAL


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


def _events(ax, xs, y, labels, va="top"):
    for x, lab, ha, dx in zip(xs, labels, ("right", "left"), (-0.06, 0.06)):
        ax.axvline(x, **DOT)
        _text(ax, x + dx, y, lab, MUTED, ha=ha, va=va, weight="normal", size=7.6, clip_on=False)


@figure("fr_tariff")
def fr_tariff():
    """(a) The book's effective tariff rate (%): the gross customs receipts of each month over the imports of goods of
    the month, October 2016 to October 2026 (FISCAL). (b) The nominal broad dollar index, monthly averages, January
    2016 to November 2026 (EXTERNAL). Dotted lines at April 2025 (Executive Order 14257) and February 2026 (the Supreme
    Court's judgment)."""
    a, b = C.tariff_panel(), C.dollar_panel()
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(FIG_W, 4.5), gridspec_kw=dict(hspace=0.55))
    fig.subplots_adjust(left=0.09, right=0.95, top=0.94, bottom=0.07)
    ev = T(("2025 年 4 月\n行政令", "2026 年 2 月\n判决"), ("Apr 2025\norder", "Feb 2026\njudgment"))
    # (a) the effective tariff rate
    _grid(a1)
    x, y = a["x"], a["y"]
    a1.plot(x, y, color=FISCAL, lw=1.4, zorder=6)
    k = a["months"].index(a["peak"])
    a1.plot([x[k]], [y[k]], ls="none", marker="o", ms=3.6, color=FISCAL, mec="white", mew=0.5, zorder=7)
    lab = a1.annotate(T(f"2025 年 11 月 {y[k]:.1f}", f"Nov 2025 {y[k]:.1f}"), xy=(x[k], y[k]), xytext=(2024.95, 10.0),
                      color=FISCAL, fontsize=7.8, weight="bold", ha="right", va="center", zorder=8,
                      arrowprops=dict(arrowstyle="-", color=FISCAL, lw=0.6, shrinkA=1, shrinkB=2))
    halo(lab, 2.0)
    _events(a1, a["events"], 14.8, ev)
    a1.set_xlim(2016.5, 2027)
    a1.set_xticks(range(2017, 2027, 1))
    a1.set_xticklabels([str(v) if v % 2 == 1 else "" for v in range(2017, 2027)])
    a1.set_ylim(0, 15)
    a1.set_yticks(range(0, 16, 3))
    a1.set_ylabel(T("%", "%"))
    r24, peak = C.rate_year(2024), y[k]
    assert a["peak"] == "2025-11" and (round(peak, 1), round(r24, 1)) == (12.2, 2.6) and y.max() < 14.0
    assert y[x < 2025].max() < 4.0                                        # the labels of the dotted lines sit above
    _title(a1, T(f"(a) 实际关税率：2024 年 {r24:.1f}%，2025 年 11 月升到 {peak:.1f}%",
                 f"(a) Effective tariff rate: {r24:.1f}% in 2024, {peak:.1f}% in November 2025"))
    # (b) the dollar
    _grid(a2)
    x2, y2 = b["x"], b["y"]
    a2.plot(x2, y2, color=EXTERNAL, lw=1.4, zorder=6)
    d = C.dollar()
    i25, i9 = b["months"].index("2025-01"), b["months"].index("2025-09")
    a2.plot([x2[i25], x2[i9]], [y2[i25], y2[i9]], ls="none", marker="o", ms=3.4, color=EXTERNAL, mec="white", mew=0.5,
            zorder=7)
    _text(a2, x2[i25] - 0.25, y2[i25] + 0.6, T(f"2025 年 1 月 {y2[i25]:.1f}", f"Jan 2025 {y2[i25]:.1f}"), EXTERNAL,
          ha="right", va="bottom")
    lab = a2.annotate(T(f"9 月 {y2[i9]:.1f}", f"Sep {y2[i9]:.1f}"), xy=(x2[i9], y2[i9]), xytext=(2024.9, 114.0),
                      color=EXTERNAL, fontsize=7.8, weight="bold", ha="right", va="center", zorder=8,
                      arrowprops=dict(arrowstyle="-", color=EXTERNAL, lw=0.6, shrinkA=1, shrinkB=2))
    halo(lab, 2.0)
    _events(a2, b["events"], 105.6, ev, va="bottom")
    assert y2[(x2 > 2023.9) & (x2 < 2027)].min() > 112                   # the labels of the dotted lines sit below
    a2.set_xlim(2016, 2027)
    a2.set_xticks(range(2016, 2028, 2))
    a2.set_ylim(105, 135)
    a2.set_yticks(range(105, 136, 5))
    a2.set_ylabel(T("指数", "index"))
    fall = -C.change(d["2025-01"], d["2025-09"])
    assert round(fall, 1) == 6.8 and y2.min() > 105 and y2.max() < 131 and y2.argmax() == i25
    _title(a2, T(f"(b) 广义美元指数：2025 年 1 月到 9 月跌了 {fall:.1f}%",
                 f"(b) Broad dollar index: down {fall:.1f}% from January to September 2025"))
    return fig


@figure("fr_shares")
def fr_shares():
    """The shares (%) of China (EXTERNAL), Mexico (a dark shade of EXTERNAL, dashed with squares) and Vietnam (a light
    tint of EXTERNAL, thin, dash-dotted) in U.S. imports of goods, 2016-2025 and January to October 2026. A single
    panel: no title."""
    c = C.shares_panel()
    yr = c["years"]
    lf = tint(EXTERNAL, 0.55)
    fig, ax = plt.subplots(figsize=(FIG_W, 2.8))
    fig.subplots_adjust(left=0.09, right=0.86, top=0.96, bottom=0.12)
    _grid(ax)
    ax.plot(yr, c["Vietnam"], color=lf, lw=1.1, dashes=(5, 1.5, 1, 1.5), marker="o", ms=2.4, mec="white", mew=0.3,
            zorder=4)
    ax.plot(yr, c["Mexico"], color=DARK, lw=1.3, dashes=(4, 2), marker="s", ms=3.0, mec="white", mew=0.3, zorder=5)
    ax.plot(yr, c["China"], color=EXTERNAL, lw=1.6, marker="o", ms=3.0, mec="white", mew=0.3, zorder=6)
    for p, col, lab in (("China", EXTERNAL, T("中国", "China")), ("Mexico", DARK, T("墨西哥", "Mexico")),
                        ("Vietnam", lf, T("越南", "Vietnam"))):
        _text(ax, 2026.35, c[p][-1] + (0.9 if p == "China" else -0.9 if p == "Vietnam" else 0), lab, col,
              clip_on=False)
    assert (c["China"][-1] + 0.9) - (c["Vietnam"][-1] - 0.9) > 1.8          # the two labels do not touch
    ax.set_xlim(2015.6, 2026.3)
    ax.set_xticks(range(2016, 2027, 2))
    ax.set_xticklabels([T(f"{v}", f"{v}") if v < 2026 else T("2026\n1—10 月", "2026\nJan–Oct") for v in
                        range(2016, 2027, 2)])
    ax.set_ylim(0, 25)
    ax.set_yticks(range(0, 26, 5))
    ax.set_ylabel(T("%", "%"))
    assert c["China"].max() < 25 and c["Vietnam"].min() > 0
    return fig
