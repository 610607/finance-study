"""Figures for Chapter 82 (从宏观到资产价格).

Style as in fig_ch75.py (docs/STYLE.md §7): direct labels in the colour of their series, no legends; a single-panel
figure has no title. Interest rates are MONEY; the second series of a panel, the risk-neutral yield, is AMBER, dashed
(4, 2) with squares; the term premium, the gap between the two, is a light tint of MONEY. Reference lines are MUTED and
dotted.
All numbers come from checks/check_ch82.py: taper() (the New York Fed's ACM data, every business day of May to September
2013, snapshot assetprices82_acmd) and monthly() (the same, end of each month, June 1961 to November 2026,
assetprices82_acm). The titles of fig:ap_acm are asserted against the numbers they describe.
"""
from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "checks"))
import check_ch82 as C
from style import AMBER, FIG_W, LIGHT, MONEY, MUTED, T, clean_axes, figure, halo, tint

SECOND = dict(color=AMBER, dashes=(4, 2), marker="s")
DOT = dict(color=MUTED, lw=0.8, dashes=(1, 2), zorder=2)
FILL = tint(MONEY, 0.22)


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


def _day(d: str, start: str = "2013-05-01") -> int:
    return (dt.date.fromisoformat(d) - dt.date.fromisoformat(start)).days


def _year(d: str) -> float:
    """The middle of the month of an ISO date, in years."""
    return int(d[:4]) + (int(d[5:7]) - 0.5) / 12


@figure("ap_taper")
def ap_taper():
    """The ACM fitted 10-year yield (MONEY) and its risk-neutral part (AMBER dashed with squares), every business day
    from 1 May to 30 September 2013; the term premium between them is shaded in a tint of MONEY. Dotted lines mark
    Bernanke's testimony (22 May) and the press conference (19 June). A single panel: no title."""
    a = C.taper()
    x = np.array([_day(d) for d in a["days"]])
    y, rny = a["y10"], a["rny10"]
    fig, ax = plt.subplots(figsize=(FIG_W, 2.9))
    fig.subplots_adjust(left=0.09, right=0.97, top=0.96, bottom=0.12)
    _grid(ax)
    top = 3.4
    names = {"testimony": T("伯南克作证", "testimony"), "press": T("记者会", "press conference")}
    for d, s in a["events"]:
        xd = _day(d)
        ax.axvline(xd, **DOT)
        _text(ax, xd + 1.2, top - 0.06, names[s], MUTED, va="top", weight="normal", size=7.6)
    # the event labels stay above the yield of their days and the weeks after them
    i0, i1 = a["days"].index("2013-05-22"), a["days"].index("2013-07-03")
    assert y[i0:i1].max() < top - 0.06 - 0.2
    ax.fill_between(x, rny, y, color=FILL, lw=0, zorder=3)
    ax.plot(x, rny, lw=1.3, ms=2.0, mec="white", mew=0.3, markevery=4, zorder=5, **SECOND)
    ax.plot(x, y, color=MONEY, lw=1.6, zorder=6)
    assert (y - rny > 0.2).all()                                             # the premium is positive every day
    # the series labels in late July, where both lines run flat
    k = a["days"].index("2013-07-23")
    win = slice(k - 5, k + 6)
    hi, lo = y[win].max() + 0.1, rny[win].min() - 0.1
    _text(ax, x[k], hi, T("10 年期收益率", "10-year yield"), MONEY, va="bottom", ha="center")
    _text(ax, x[k], lo, T("风险中性收益率", "risk-neutral yield"), AMBER, va="top", ha="center")
    _text(ax, x[k], (y[k] + rny[k]) / 2, T("期限溢价", "term premium"), MONEY, ha="center", weight="normal", size=7.6)
    assert (y[win] - rny[win]).min() > 1.0 and lo - 0.15 > 1.0                    # room in between and below
    ticks = ["2013-05-01", "2013-06-01", "2013-07-01", "2013-08-01", "2013-09-01", "2013-10-01"]
    ax.set_xticks([_day(d) for d in ticks])
    ax.set_xticklabels([T(f"{int(d[5:7])} 月 1 日", dt.date.fromisoformat(d).strftime("1 %b")) for d in ticks])
    ax.set_xlim(-2, _day("2013-10-01") + 1)
    ax.set_ylim(1.0, top)
    ax.set_yticks([1.0, 1.5, 2.0, 2.5, 3.0])
    ax.set_ylabel(T("%", "%"))
    assert rny.min() > 1.0 and y.max() < top - 0.2
    return fig


@figure("ap_acm")
def ap_acm():
    """(a) The ACM fitted 10-year yield (MONEY) and the risk-neutral yield (AMBER dashed with squares), end of each
    month, June 1961 to November 2026. (b) The term premium (MONEY), with a dotted line at zero."""
    m = C.monthly()
    x = np.array([_year(d) for d in m["dates"]])
    y, rny, tp = m["y10"], m["rny10"], m["tp10"]
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(FIG_W, 4.6), gridspec_kw=dict(hspace=0.5))
    fig.subplots_adjust(left=0.09, right=0.97, top=0.94, bottom=0.07)
    # (a) the yield and its risk-neutral part
    _grid(a1)
    a1.plot(x, rny, lw=1.1, ms=1.8, mec="white", mew=0.2, markevery=24, zorder=5, **SECOND)
    a1.plot(x, y, color=MONEY, lw=1.3, zorder=6)
    ymd, ymax, tp_at = m["ymax"]
    ky = m["dates"].index(ymd)
    a1.plot([x[ky]], [ymax], ls="none", marker="o", ms=3.6, color=MONEY, mec="white", mew=0.5, zorder=7)
    # the series labels over the 1990s, above and below both lines
    near = (x > 1990) & (x < 1999)
    hi, lo = y[near].max() + 0.8, rny[near].min() - 0.8
    _text(a1, 1990, hi, T("拟合的收益率", "fitted yield"), MONEY, va="bottom")
    _text(a1, 1990, lo, T("风险中性收益率", "risk-neutral yield"), AMBER, va="top")
    assert hi + 1.2 < 16 and lo - 1.2 > 0
    assert y[(x > 1989) & (x < 2000)].max() < hi and rny[(x > 1989) & (x < 2000)].min() > lo
    a1.set_xlim(1960, 2028)
    a1.set_xticks(range(1960, 2030, 10))
    a1.set_ylim(0, 16)
    a1.set_yticks(range(0, 17, 4))
    a1.set_ylabel(T("%", "%"))
    assert ymd == "1981-09-30" and y.max() < 16 and min(y.min(), rny.min()) > 0
    _title(a1, T(f"(a) 收益率 1981 年 9 月最高，{ymax:.1f}%，其中期限溢价 {tp_at:.1f} 个百分点",
                 f"(a) The yield peaked at {ymax:.1f}% in September 1981; {tp_at:.1f} points were term premium"))
    # (b) the term premium
    _grid(a2)
    a2.axhline(0, **DOT)
    a2.fill_between(x, 0, tp, color=FILL, lw=0, zorder=3)
    a2.plot(x, tp, color=MONEY, lw=1.2, zorder=6)
    (hd, hi), (ld, lo, _) = m["tpmax"], m["tpmin"]
    for d, v in ((hd, hi), (ld, lo)):
        a2.plot([x[m["dates"].index(d)]], [v], ls="none", marker="o", ms=3.6, color=MONEY, mec="white", mew=0.5,
                zorder=7)
    a2.set_xlim(1960, 2028)
    a2.set_xticks(range(1960, 2030, 10))
    a2.set_ylim(-2, 6)
    a2.set_yticks(range(-2, 7, 2))
    a2.set_ylabel(T("百分点", "points"))
    assert (hd, ld) == ("1984-05-31", "2020-07-31") and -2 < tp.min() and tp.max() < 6
    _title(a2, T(f"(b) 期限溢价 1984 年 5 月最高，{hi:.1f}；2020 年 7 月最低，{lo:.1f}".replace("-", "−"),
                 f"(b) Term premium: {hi:.1f} in May 1984, {lo:.1f} in July 2020".replace("-", "−")))
    return fig
