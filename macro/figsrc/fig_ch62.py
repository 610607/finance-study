"""Figures for Chapter 62 (全球失衡与大缓和).

Style as in fig_ch61.py (docs/STYLE.md §7): bold "(a) …" titles that state the point, direct labels in the colour of
their series, no legends. The colours follow style.py: the first series of a panel ACCENT, the second AMBER, dashed
(4, 2), with squares: quarterly inflation in mod_vol (a), the inner Taylor curve in mod_vol (b), the sum of the five
surplus economies in mod_imb (a) and the 10-year yield in mod_imb (b). All numbers come from checks/check_ch62.py
(vol_panel(), taylor_panel(), imbalance_panel(), rates_panel(), bubble_panel()): the BEA's national accounts, the
book's Taylor-curve model, the World Development Indicators, H.15 and Shiller's data. Every title is asserted against
the series it describes.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "checks"))
import check_ch62 as C
from style import (
    ACCENT,
    AMBER,
    FIG_W,
    LIGHT,
    MUTED,
    OUTPUT,
    PRICE,
    SHADE,
    T,
    clean_axes,
    figure,
    halo,
)

SECOND = dict(color=AMBER, dashes=(4, 2), marker="s")


def _title(ax, s, size=9.0):
    ax.set_title(s, fontsize=size, weight="bold", loc="left", pad=4)


def _grid(ax, axis="both"):
    clean_axes(ax)
    ax.grid(True, axis=axis, color=LIGHT, lw=0.6, zorder=0)
    ax.set_axisbelow(True)


def _text(ax, x, y, s, color, ha="left", va="center", weight="bold", size=7.8, **kw):
    lab = ax.text(x, y, s, color=color, fontsize=size, ha=ha, va=va, weight=weight, linespacing=1.3, zorder=8, **kw)
    halo(lab, 2.0)
    return lab


def _years(idx: pd.DatetimeIndex) -> np.ndarray:
    """Dates as decimal years (the first day of the month)."""
    return np.asarray(idx.year + (idx.month - 1) / 12, dtype=float)


@figure("mod_vol")
def mod_vol():
    """(a) The standard deviation of the last 20 quarters of real GDP growth (ACCENT) and of quarterly inflation (AMBER
    dashed, squares), both at annual rates, 1952-2007, with a line at 1984Q1. (b) The Taylor curves of the book's model
    for shocks of 2 (ACCENT) and of 1 (AMBER dashed), the starting point A and the points after the three changes."""
    v = C.vol_panel()
    g, p, brk = v["growth"], v["inflation"], v["break"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(FIG_W, 2.9), gridspec_kw={"width_ratios": [1.45, 1]})
    fig.subplots_adjust(left=0.08, right=0.98, top=0.87, bottom=0.16, wspace=0.32)

    _grid(a1)
    x0 = _years(pd.DatetimeIndex([brk]))[0]
    a1.axvline(x0, color=MUTED, lw=0.8, dashes=(1, 2), zorder=2)
    a1.plot(_years(p.index), p.to_numpy(), lw=1.2, ms=2.4, mec="white", mew=0.4, markevery=16, zorder=4, **SECOND)
    a1.plot(_years(g.index), g.to_numpy(), color=ACCENT, lw=1.6, zorder=5)
    _text(a1, x0 + 0.6, 6.6, "1984", MUTED, weight="normal", size=7.6)
    _text(a1, 1956, 6.0, T("产出增长", "output growth"), ACCENT, size=7.6)
    _text(a1, 1957.2, 2.15, T("通胀", "inflation"), AMBER, size=7.6)
    a1.set_xlim(1950, 2008.5)
    a1.set_ylim(0, 7.2)
    a1.set_xticks([1950, 1960, 1970, 1980, 1990, 2000])
    a1.set_ylabel(T("前 20 个季度的标准差，百分点", "s.d. of the last 20 quarters, pp"))
    _title(a1, T("(a) 1984 年以后，两种波动都小了", "(a) After 1984 both are calmer"))
    for s in (g, p):
        assert s[brk:].mean() < 0.6 * s[:brk].mean()
    assert g.index[0].year == 1952 and g.index[-1] == pd.Timestamp("2007-10-01") and max(g.max(), p.max()) < 7.2
    assert g[g.index.year < 1960].max() > 5.5 and p[(p.index.year >= 1988) & (p.index.year <= 1993)].max() < 2.5

    d = C.taylor_panel()
    k, (s1, s2), pts = d["kappa"], d["curves"], d["points"]
    _grid(a2)
    for s, kw in ((s1, dict(color=ACCENT)), (s2, SECOND)):
        ys = np.linspace(0, s / k, 9)
        line = dict(kw)
        if "marker" in line:
            line.update(ms=2.6, mec="white", mew=0.4, markevery=2)
        a2.plot(ys, s - k * ys, lw=1.3, zorder=4, **line)
    for name, (sp, sy) in pts.items():
        a2.plot([sy], [sp], ls="none", marker="o", ms=4.6, mfc="white" if name == "A" else ACCENT, mec=ACCENT, mew=1.2,
                zorder=6)
    place = {"A": (0.12, 0.10, "left", "bottom"), "1": (0.1, 0.08, "left", "bottom"), "2": (0.12, -0.1, "left", "top"),
             "3": (-0.12, -0.08, "right", "top")}
    for name, (sp, sy) in pts.items():
        dx, dy, ha, va = place[name]
        _text(a2, sy + dx, sp + dy, name, ACCENT, ha=ha, va=va, size=7.8)
    for name in ("1", "2", "3"):
        (sp0, sy0), (sp1, sy1) = pts["A"], pts[name]
        a2.annotate("", xy=(sy1, sp1), xytext=(sy0, sp0), zorder=5,
                    arrowprops=dict(arrowstyle="-|>", color=MUTED, lw=0.7, shrinkA=4, shrinkB=4, mutation_scale=7))
    _text(a2, 0.15, s1 + 0.12, T("冲击 = 2", "shocks = 2"), ACCENT, va="bottom", size=7.6)
    _text(a2, s2 / k + 0.1, 0.1, T("冲击 = 1", "shocks = 1"), AMBER, va="bottom", size=7.6)
    a2.set_xlim(0, 4.2)
    a2.set_ylim(0, 2.6)
    a2.set_xlabel(T("产出缺口的标准差", "s.d. of the output gap"))
    a2.set_ylabel(T("通胀的标准差", "s.d. of inflation"))
    falls = [n for n in ("1", "2", "3") if pts[n][0] < pts["A"][0] and pts[n][1] < pts["A"][1]]
    _title(a2, T("(b) 2、3 让两种波动都变小", "(b) 2 and 3 lower both"))
    assert falls == ["2", "3"] and pts["1"][0] < pts["A"][0] < pts["A"][1] < pts["1"][1]
    assert max(sy for _, sy in pts.values()) < 4.2 and s1 < 2.6
    return fig


@figure("mod_imb")
def mod_imb():
    """(a) Current accounts in billions of US dollars, 1990-2007: the United States (ACCENT), the sum of China, Germany,
    Japan, Saudi Arabia and Russia (AMBER dashed, squares; from 1996), China and Germany (thin). (b) The federal funds
    rate (ACCENT) and the 10-year Treasury yield (AMBER dashed, squares), monthly, 2000-2007; June 2004 to June 2005
    shaded."""
    im = C.imbalance_panel()
    r = C.rates_panel()
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(FIG_W, 2.9))
    fig.subplots_adjust(left=0.1, right=0.98, top=0.87, bottom=0.16, wspace=0.3)

    _grid(a1)
    yrs = np.array(im.index, dtype=float)
    a1.axhline(0, color=MUTED, lw=0.6, zorder=2)
    a1.plot(yrs, im["CHN"], color=PRICE, lw=0.9, zorder=3)
    a1.plot(yrs, im["DEU"], color=OUTPUT, lw=0.9, zorder=3)
    five = im["five"].dropna()
    a1.plot(np.array(five.index, dtype=float), five, lw=1.3, ms=3.0, mec="white", mew=0.4, zorder=4, **SECOND)
    a1.plot(yrs, im["USA"], color=ACCENT, lw=1.7, zorder=5)
    _text(a1, 1990.3, -150, T("美国", "United States"), ACCENT, va="top", size=7.6)
    _text(a1, 2003.4, 560, T("五个顺差经济体", "five surplus economies"), AMBER, ha="right", size=7.6)
    _text(a1, 2007.4, im.loc[2007, "CHN"] + 25, T("中国", "China"), PRICE, ha="right", va="bottom", size=7.6)
    _text(a1, 2007.4, im.loc[2007, "DEU"] - 115, T("德国", "Germany"), OUTPUT, ha="right", va="top", size=7.6)
    a1.set_xlim(1989.5, 2007.8)
    a1.set_ylim(-900, 1050)
    a1.set_xticks([1990, 1995, 2000, 2005])
    a1.set_ylabel(T("经常账户，十亿美元", "current account, $ bn"))
    # both widen from 1996 to their peaks (the US deficit in 2006, the five surpluses in 2007)
    _title(a1, T("(a) 美国的逆差扩大，五国的顺差也扩大", "(a) The US deficit and the five surpluses widen"))
    assert -im.loc[2006, "USA"] > 4 * -im.loc[1996, "USA"] and five.loc[2007] > 4 * five.loc[1996]
    assert five.index[0] == 1996
    assert im["USA"].min() > -900 and im["five"].max() < 1050 and im.loc[2007, "CHN"] > im.loc[2007, "DEU"] + 100

    _grid(a2)
    x = _years(r.index)
    a2.axvspan(2004 + 5 / 12, 2005 + 5 / 12, color=SHADE, lw=0, zorder=1)
    a2.plot(x, r["gs10"], lw=1.2, ms=2.4, mec="white", mew=0.4, markevery=6, zorder=4, **SECOND)
    a2.plot(x, r["ff"], color=ACCENT, lw=1.6, zorder=5)
    _text(a2, 2000.9, 0.45, T("联邦基金利率", "federal funds rate"), ACCENT, size=7.6)
    _text(a2, 2000.2, 6.9, T("十年期国债", "10-year Treasury"), AMBER, va="bottom", size=7.6)
    a2.set_xlim(2000, 2008)
    a2.set_ylim(0, 7.8)
    a2.set_xticks([2000, 2002, 2004, 2006])
    a2.set_ylabel("%")
    up = C.rate("ff", "2005-06") - C.rate("ff", "2004-06")
    down = C.rate("gs10", "2005-06") - C.rate("gs10", "2004-06")
    _title(a2, T("(b) 阴影里短期利率升，长期利率降", "(b) Short rates up, long rates down"))
    assert up > 1.5 and down < -0.5 and r["ff"].max() < 7.8 and r["gs10"].max() < 6.9
    return fig


@figure("mod_bubble")
def mod_bubble():
    """(a) Shiller's cyclically adjusted price-earnings ratio, monthly, 1950-2007 (ACCENT), and its mean of 1881-1995
    (dashed). (b) Shiller's real home price index, 1950-2007 (annual to 1952, monthly from 1953), and its maximum before
    1997 (dashed)."""
    b = C.bubble_panel()
    cape, mean_, house, before = b["cape"], b["cape_mean"], b["house"], b["house_before"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(FIG_W, 2.8))
    fig.subplots_adjust(left=0.08, right=0.98, top=0.87, bottom=0.16, wspace=0.28)

    _grid(a1)
    a1.axhline(mean_, color=MUTED, lw=0.9, dashes=(4, 2), zorder=3)
    a1.plot(_years(cape.index), cape.to_numpy(), color=ACCENT, lw=1.3, zorder=5)
    top = cape.idxmax()
    _text(a1, _years(pd.DatetimeIndex([top]))[0] - 0.8, cape.max(), f"{cape.max():.1f}", ACCENT, ha="right", size=7.6)
    _text(a1, 2007.8, mean_ - 1.2, T(f"1881—1995 年\n平均 {mean_:.1f}", f"1881-1995\nmean {mean_:.1f}"), MUTED,
          ha="right", va="top", weight="normal", size=7.6)
    assert cape[pd.Timestamp("1996-01-01"):].min() > mean_ + 5
    a1.set_xlim(1950, 2008.5)
    a1.set_ylim(0, 48)
    a1.set_xticks([1950, 1960, 1970, 1980, 1990, 2000])
    a1.set_ylabel(T("经周期调整的市盈率", "CAPE"))
    _title(a1, T(f"(a) 1999 年 12 月，市盈率到了 {cape.max():.1f}", f"(a) The CAPE reached {cape.max():.1f}"))
    assert top == pd.Timestamp("1999-12-01") and round(cape.max(), 1) == 44.2 and round(mean_, 1) == 14.8
    assert cape.max() < 48 and cape.min() > mean_ - 9

    _grid(a2)
    a2.axhline(before, color=MUTED, lw=0.9, dashes=(4, 2), zorder=3)
    a2.plot(house.index.to_numpy(dtype=float), house.to_numpy(), color=ACCENT, lw=1.3, zorder=5)
    _text(a2, 1951, before + 4, T("1997 年以前的最高值", "highest before 1997"), MUTED, va="bottom", weight="normal",
          size=7.6)
    a2.set_xlim(1950, 2008.5)
    a2.set_ylim(60, 210)
    a2.set_xticks([1950, 1960, 1970, 1980, 1990, 2000])
    a2.set_ylabel(T("实际房价指数，1890 = 100", "real home prices, 1890 = 100"))
    rise = house.max() / before - 1
    _title(a2, T("(b) 2005 年的房价高出近五成", "(b) Home prices half again higher"))
    assert 0.45 < rise < 0.5 and house.idxmax() > 2005.9 and house.min() > 60 and house.max() < 210
    return fig
