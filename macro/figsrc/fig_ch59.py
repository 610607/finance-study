"""Figures for Chapter 59 (苏联解体与转轨：休克疗法与双轨渐进).

Style as in fig_ch58.py (docs/STYLE.md §7): bold "(a) …" titles that state the point, direct labels in the colour of
their series, no legends. The colours follow style.py: inflation PRICE, the official exchange rate ACCENT (EXTERNAL is
too close to AMBER, the colour of the parallel rate), the firm's profit and output OUTPUT, China PRICE and India MUTED
in tr_output. The second series of a panel is AMBER, dashed (4, 2), with squares: the parallel exchange rate in
tr_poland, the buyers in tr_dualtrack, Russia in tr_output. All numbers come from checks/check_ch59.py
(poland_panels(), dual_panels(), output_panels()): Lipton and Sachs's Table 4, the dual-track example
(ex:transition-dualtrack) and Penn World Table 10.01. Every title is asserted against the series it
describes.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import FixedLocator, NullLocator

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "checks"))
import check_ch59 as C
from style import (
    ACCENT,
    AMBER,
    FIG_W,
    INK,
    LIGHT,
    MUTED,
    OUTPUT,
    PRICE,
    T,
    clean_axes,
    figure,
    halo,
    tint,
)

SECOND = dict(color=AMBER, dashes=(4, 2), marker="s")


def _title(ax, s, size=9.0):
    ax.set_title(s, fontsize=size, weight="bold", loc="left", pad=4)


def _grid(ax, axis="both"):
    clean_axes(ax)
    ax.grid(True, axis=axis, color=LIGHT, lw=0.6, zorder=0)
    ax.set_axisbelow(True)


def _text(ax, x, y, s, color, ha="left", va="center", weight="bold", size=7.8):
    lab = ax.text(x, y, s, color=color, fontsize=size, ha=ha, va=va, weight=weight, linespacing=1.3, zorder=8)
    halo(lab, 2.0)
    return lab


@figure("tr_poland")
def tr_poland():
    """(a) The monthly rate of inflation, January 1989 to March 1990 (Table 4, average price level over the previous
    month's): 1989 light, 1990 dark. (b) The official exchange rate (zlotys per dollar) and the parallel rate (official
    times the table's ratio of the parallel to the official rate), log scale."""
    d = C.poland_panels()
    infl, off, par = np.array(d["inflation"]), np.array(d["official"]), np.array(d["parallel"])
    n = len(infl)
    assert n == 15 and d["months"][0] == "1989-01" and d["months"][-1] == "1990-03"
    xs = np.arange(n)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(FIG_W, 2.75))
    fig.subplots_adjust(left=0.075, right=0.98, top=0.87, bottom=0.17, wspace=0.27)
    ticks = [0, 3, 6, 9, 12, 14]
    labels = [T("89.1", "Jan 89"), T("4", "Apr"), T("7", "Jul"), T("10", "Oct"), T("90.1", "Jan 90"), T("3", "Mar")]

    _grid(a1, axis="y")
    colors = [tint(PRICE, 0.45)] * 12 + [PRICE] * 3
    a1.bar(xs, infl, width=0.72, color=colors, zorder=3)
    jan, mar = infl[12], infl[14]
    _text(a1, 12, jan + 2.5, f"{jan:.1f}", PRICE, ha="center", va="bottom", size=7.6)
    _text(a1, 14, mar + 2.5, f"{mar:.1f}", PRICE, ha="center", va="bottom", size=7.6)
    _text(a1, 0.2, 70, T("浅色：1989 年\n深色：1990 年", "light: 1989\ndark: 1990"), PRICE, va="top", weight="normal",
          size=7.6)
    a1.set_xlim(-0.7, n - 0.3)
    a1.set_ylim(0, 92)
    a1.set_xticks(ticks)
    a1.set_xticklabels(labels)
    a1.set_xlabel(T("月", "month"))
    a1.set_ylabel(T("比上月，%", "% over previous month"))
    _title(a1, T(f"(a) 1 月 {jan:.1f}%，3 月降到 {mar:.1f}%", f"(a) January {jan:.1f}%, March {mar:.1f}%"))
    assert infl.argmax() == 12 and mar == infl[12:].min() and mar < infl[:12].min()

    _grid(a2)
    a2.set_yscale("log")
    a2.plot(xs, off, color=ACCENT, lw=1.8, marker="o", ms=2.8, mec="white", mew=0.4, zorder=4)
    a2.plot(xs, par, lw=1.5, ms=2.8, mec="white", mew=0.4, zorder=5, **SECOND)
    _text(a2, 4.6, off[4] * 0.72, T("官方汇率", "official"), ACCENT, va="top", size=7.6)
    _text(a2, 1.2, par[1] * 1.28, T("平行汇率", "parallel"), AMBER, va="bottom", size=7.6)
    a2.set_xlim(-0.7, n - 0.3)
    a2.set_ylim(300, 20000)
    a2.yaxis.set_major_locator(FixedLocator([500, 1000, 2000, 5000, 10000]))
    a2.yaxis.set_minor_locator(NullLocator())
    a2.set_yticklabels(["500", "1,000", "2,000", "5,000", "10,000"])
    a2.set_xticks(ticks)
    a2.set_xticklabels(labels)
    a2.set_xlabel(T("月", "month"))
    a2.set_ylabel(T("兹罗提/美元", "zlotys per dollar"))
    _title(a2, T("(b) 1990 年两种汇率合一", "(b) The two rates merged in 1990"))
    assert (par[12:] == off[12:]).all() and (par[:12] > off[:12]).all()
    assert len(set(off[12:])) == 1 and off[0] < off[11] < off[12]                 # 1 月起固定
    return fig


@figure("tr_dualtrack")
def tr_dualtrack():
    """(a) The market of ex:transition-dualtrack: demand p = 10 - x, marginal cost x, the plan (x̄ = 4 at p̄ = 2) and the
    market price p = 5; the shaded rectangle is (p - p̄) x̄, the dark triangle the surplus of the units from 4 to 5.
    (b) The firm's profit and the buyers' surplus under the plan alone, the dual track and full liberalization."""
    d = C.dual_panels()
    A, xb, pb, p, x = d["A"], d["xbar"], d["pbar"], d["p"], d["x"]
    bars = d["bars"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(FIG_W, 2.85), gridspec_kw=dict(width_ratios=[1, 1.1]))
    fig.subplots_adjust(left=0.10, right=0.98, top=0.87, bottom=0.15, wspace=0.27)

    clean_axes(a1)
    q = np.linspace(0, 9, 200)
    a1.plot(q, A - q, color=INK, lw=1.6, zorder=4)
    a1.plot(q, q, color=OUTPUT, lw=1.6, zorder=4)
    a1.fill_between([0, xb], pb, p, color=tint(AMBER, 0.55), lw=0, zorder=2)
    tq = np.linspace(xb, x, 30)
    a1.fill_between(tq, tq, A - tq, color=OUTPUT, alpha=0.85, lw=0, zorder=3)
    a1.plot([0, x], [p, p], color=MUTED, lw=0.8, dashes=(1, 2), zorder=3)
    a1.plot([xb, xb], [0, A - xb], color=MUTED, lw=0.8, dashes=(1, 2), zorder=3)
    a1.plot([x, x], [0, p], color=MUTED, lw=0.8, dashes=(1, 2), zorder=3)
    a1.plot([0, xb], [pb, pb], color=MUTED, lw=0.8, dashes=(1, 2), zorder=3)
    _text(a1, 1.4, A - 1.4 + 0.45, T("需求", "demand"), INK, va="bottom", size=7.6)
    _text(a1, 7.6, 7.6 - 0.5, T("边际成本", "marginal\ncost"), OUTPUT, ha="left", va="top", size=7.6)
    _text(a1, xb / 2, (pb + p) / 2, T("少付 12", "rebate 12"), AMBER, ha="center", size=7.6)
    a1.annotate(T("多得 1", "gain 1"), xy=(4.75, 5.0), xytext=(6.1, 1.3), fontsize=7.6, color=OUTPUT, weight="bold",
                arrowprops=dict(arrowstyle="-", color=OUTPUT, lw=0.7), zorder=8)
    a1.set_xlim(0, 9)
    a1.set_ylim(0, 10.5)
    a1.set_xticks([0, xb, x, 8])
    a1.set_xticklabels(["0", r"$\bar x=4$", "5", "8"])
    a1.set_yticks([0, pb, p, A])
    a1.set_yticklabels(["0", r"$\bar p=2$", r"$p=5$", "10"])
    a1.set_xlabel(T("数量", "quantity"))
    a1.set_ylabel(T("价格", "price"))
    rebate = (p - pb) * xb
    tri = C.quad(lambda s: (A - s) - s, xb, x)[0]
    _title(a1, T(f"(a) 计划内少付 {rebate:.0f}，增产多得 {tri:.0f}", f"(a) Rebate {rebate:.0f}, gain {tri:.0f}"))
    assert rebate == 12 and abs(tri - 1) < 1e-9

    _grid(a2, axis="y")
    names = [("plan", T("只有计划", "plan")), ("dual", T("双轨", "dual track")), ("full", T("完全放开", "liberalized"))]
    k = np.arange(3)
    prof = np.array([bars[n][0] for n, _ in names])
    surp = np.array([bars[n][1] for n, _ in names])
    a2.bar(k - 0.19, prof, width=0.36, color=OUTPUT, zorder=3)
    a2.bar(k + 0.19, surp, width=0.36, color=AMBER, hatch="////", edgecolor="white", lw=0, zorder=3)
    for i in range(3):
        _text(a2, k[i] - 0.19, prof[i] + 0.6, f"{prof[i]:g}", OUTPUT, ha="center", va="bottom", size=7.6)
        _text(a2, k[i] + 0.19, surp[i] + 0.6, f"{surp[i]:g}", AMBER, ha="center", va="bottom", size=7.6)
    _text(a2, -0.42, 30.5, T("企业利润", "profit"), OUTPUT, va="bottom", size=7.6)
    _text(a2, 0.55, 30.5, T("买方剩余", "buyers"), AMBER, va="bottom", size=7.6)
    a2.set_xticks(k)
    a2.set_xticklabels([s for _, s in names])
    a2.set_xlim(-0.6, 2.6)
    a2.set_ylim(0, 34)
    _title(a2, T("(b) 双轨下两方都多得", "(b) Under the dual track both gain"))
    assert prof[1] > prof[0] and surp[1] > surp[0] and surp[2] < surp[0] and prof[2] > prof[1]
    return fig


@figure("tr_output")
def tr_output():
    """GDP per head of Poland, Russia, China and India, 1985-2010, 1990 = 100 (Penn World Table 10.01, rgdpna/pop;
    Russia from 1990), log scale: Poland solid, Russia dashed (AMBER, squares), China dash-dot, India thin."""
    d = C.output_panels()
    pol, rus, chn, ind = d["POL"], d["RUS"], d["CHN"], d["IND"]
    fig, ax = plt.subplots(figsize=(FIG_W, 2.8))
    fig.subplots_adjust(left=0.085, right=0.86, top=0.9, bottom=0.12)
    _grid(ax)
    ax.set_yscale("log")
    ax.axhline(100, color=MUTED, lw=0.6, dashes=(1, 2), zorder=2)
    ax.plot(pol.index, pol.values, color=OUTPUT, lw=1.9, zorder=5)
    ax.plot(rus.index, rus.values, lw=1.6, ms=3.0, mec="white", mew=0.4, markevery=2, zorder=5, **SECOND)
    ax.plot(chn.index, chn.values, color=PRICE, lw=1.5, dashes=(5, 1.5, 1, 1.5), zorder=4)
    ax.plot(ind.index, ind.values, color=MUTED, lw=0.9, zorder=4)
    ends = {}
    for s, name, color, dy in ((pol, T("波兰", "Poland"), OUTPUT, 0.93), (rus, T("俄罗斯", "Russia"), AMBER, 1.0),
                               (chn, T("中国", "China"), PRICE, 1.0), (ind, T("印度", "India"), MUTED, 1.05)):
        ends[name] = s.loc[2010] * dy                 # Poland and India end close together: one below, one above
        _text(ax, 2010.4, ends[name], name, color, size=7.6)
    ax.set_xlim(1985, 2010)
    ax.set_ylim(50, 450)
    ax.yaxis.set_major_locator(FixedLocator([60, 100, 200, 400]))
    ax.yaxis.set_minor_locator(NullLocator())
    ax.set_yticklabels(["60", "100", "200", "400"])
    ax.set_xticks([1985, 1990, 1994, 2000, 2006, 2010])
    ax.set_ylabel(T("1990 年 = 100（对数坐标）", "1990 = 100 (log scale)"))
    back_p = next(y for y in range(1991, 2011) if pol.loc[y] > 100)
    back_r = next(y for y in range(1991, 2011) if rus.loc[y] >= 100)
    _title(ax, T(f"波兰 {back_p} 年、俄罗斯 {back_r} 年才回到 1990 年的水平",
                 f"Poland regained 1990 in {back_p}, Russia in {back_r}"))
    assert (back_p, back_r) == (1994, 2006)
    assert rus.index[0] == 1990 and rus.min() > 50 and chn.max() < 450 and pol.loc[1991:1993].max() < 100
    assert min(s.min() for s in (pol, chn, ind)) > 50
    labels = sorted(ends.values())
    assert all(b / a > 1.12 for a, b in zip(labels, labels[1:]))                 # the end labels do not collide
    return fig
