"""Figures for Chapter 51 (拉美债务危机与“失去的十年”).

Style as in fig_ch50.py (docs/STYLE.md §7): bold "(a) …" titles that state the point, direct labels in the colour of
their series, no legends. Interest rates are MONEY (the federal funds rate, the second series, AMBER dashed; the real
rate INK); the countries keep one colour in both data figures: Argentina PRICE, Brazil OUTPUT, Mexico AMBER (dashed),
Chile FISCAL, Korea MONEY, Peru and Venezuela MUTED. The debt of the buyback model is FISCAL, its marginal value AMBER.
All numbers come from checks/check_ch51.py: H.15 (rates()), the American inflation of Chapter 49's snapshot
(real_rate()), the World Bank's archive of April 1999 (arc()) and current WDI (index80(), wdi()), and the buyback model
whose expected repayment is integrated with scipy.integrate.quad (value(), marginal()).
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "checks"))
import check_ch51 as C
from style import (
    AMBER,
    FIG_W,
    FISCAL,
    INK,
    LIGHT,
    MONEY,
    MUTED,
    OUTPUT,
    PRICE,
    T,
    clean_axes,
    figure,
    halo,
)

DOT = dict(marker="o", ms=4.6, mec="white", mew=0.6)
DASH = dict(dashes=(4, 2))
COUNTRY = {"ARG": (PRICE, T("阿根廷", "Argentina")), "BRA": (OUTPUT, T("巴西", "Brazil")),
           "MEX": (AMBER, T("墨西哥", "Mexico")), "CHL": (FISCAL, T("智利", "Chile")), "KOR": (MONEY, T("韩国", "Korea")),
           "PER": (MUTED, T("秘鲁", "Peru")), "VEN": (MUTED, T("委内瑞拉", "Venezuela"))}


def _title(ax, s):
    ax.set_title(s, fontsize=9.0, weight="bold", loc="left", pad=4)


def _grid(ax, axis="both"):
    clean_axes(ax)
    ax.grid(True, axis=axis, color=LIGHT, lw=0.6, zorder=0)
    ax.set_axisbelow(True)


def _text(ax, x, y, s, color, ha="left", va="center", weight="normal", size=7.8):
    lab = ax.text(x, y, s, color=color, fontsize=size, ha=ha, va=va, weight=weight, linespacing=1.3, zorder=8)
    halo(lab, 2.0)
    return lab


def _line(ax, x, y, cc, lw=1.8):
    color, _ = COUNTRY[cc]
    thin = color == MUTED
    ax.plot(x, y, color=color, lw=1.1 if thin else lw, zorder=3 if thin else 4, **(DASH if cc == "MEX" else {}))


def _labels(ax, x, ends, gap):
    """Labels at the right end of the lines, neighbours pushed apart symmetrically until they are `gap` (in data
    units) apart."""
    order = sorted(ends, key=ends.get)
    ys = {cc: ends[cc] for cc in order}
    for _ in range(200):
        moved = False
        for lo_, hi_ in zip(order, order[1:]):
            short = gap - (ys[hi_] - ys[lo_])
            if short > 1e-9:
                ys[lo_] -= short / 2
                ys[hi_] += short / 2
                moved = True
        if not moved:
            break
    for cc in order:
        color, name = COUNTRY[cc]
        _text(ax, x, ys[cc], f"{name} {ends[cc]:.1f}", color, size=7.6, weight="normal" if color == MUTED else "bold")


# ---------------------------------------------------------------------------------------------------
@figure("latamdebt_rates")
def latamdebt_rates():
    """(a) H.15, 1971-1992: the 6-month eurodollar deposit rate, the federal funds rate (annual averages) and the
    eurodollar rate less the American consumer price inflation; (b) the archive of April 1999: the debt service in
    percent of exports of goods, services and primary income, Argentina, Brazil, Chile, Mexico and Korea, 1979-1990."""
    R, rr = C.rates(), C.real_rate()
    yrs = R.index.values
    assert rr.loc[1971:1980].max() < 3.1 and rr.loc[1981:1984].min() > 6
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(FIG_W, 2.8))
    fig.subplots_adjust(left=0.07, right=0.99, top=0.89, bottom=0.11, wspace=0.24)

    _grid(a1, "y")
    a1.axhline(0, color=MUTED, lw=0.7, zorder=2)
    a1.plot(yrs, R["eurodollar6m_pct"], color=MONEY, lw=2.0, zorder=5)
    a1.plot(yrs, R["fedfunds_pct"], color=AMBER, lw=1.6, zorder=4, **DASH)
    a1.plot(yrs, rr.values, color=INK, lw=1.3, zorder=4)
    peak = R.loc[1981, "eurodollar6m_pct"]
    a1.plot([1981], [peak], ls="none", color=MONEY, zorder=6, **DOT)
    _text(a1, 1981.6, peak + 0.3, f"{peak:.2f}", MONEY, va="bottom", size=7.6)
    _text(a1, 1971.3, 13.6, T("欧洲美元利率\n（六个月）", "eurodollar rate\n(6 months)"), MONEY, va="bottom",
          weight="bold")
    _text(a1, 1985.6, 10.9, T("联邦基金利率", "federal funds"), AMBER, weight="bold")
    _text(a1, 1971.3, -2.4, T("扣除美国通胀以后", "less US inflation"), INK, weight="bold")
    a1.set_xlim(1970.5, 1992.5)
    a1.set_xticks(range(1971, 1993, 5))
    a1.set_ylim(-4, 19)
    a1.set_ylabel("%")
    _title(a1, T("(a) 1981 年以后，实际利率升到 6% 以上", "(a) From 1981 the real rate is above 6%"))

    _grid(a2, "y")
    t = np.arange(C.TDS_FROM, 1991)
    a2.axvline(1982, color=MUTED, lw=0.8, ls=(0, (3, 2)), zorder=2)
    ends = {}
    for cc in ("ARG", "BRA", "CHL", "MEX", "KOR"):
        v = [C.arc(C.TDS, cc, y) for y in t]
        _line(a2, t, v, cc)
        ends[cc] = v[-1]
    la = [C.arc(C.TDS, cc, 1982) for cc in ("ARG", "BRA", "CHL", "MEX")]
    assert min(la) / C.arc(C.TDS, "KOR", 1982) > 2
    _labels(a2, 1990.4, ends, 6.0)
    _text(a2, 1982.3, 92, T("1982 年", "1982"), MUTED, size=7.6)
    a2.set_xlim(1978.5, 1995.8)
    a2.set_xticks(range(1980, 1991, 5))
    a2.set_ylim(0, 100)
    a2.set_ylabel(T("占出口的百分比", "percent of exports"))
    _title(a2, T("(b) 1982 年，拉美偿债率是韩国两倍多", "(b) 1982: Latin debt service over twice Korea's"))
    return fig


@figure("latamdebt_lost")
def latamdebt_lost():
    """World Development Indicators, 1975-1990: (a) GDP per capita in constant 2015 dollars, 1980 = 100, six Latin
    American countries and Korea (Korea leaves the panel after 1984; its 1990 value is written); (b) gross capital
    formation in percent of GDP, Argentina, Brazil, Mexico and Korea."""
    yrs = np.arange(1975, 1991)
    latin = ("ARG", "BRA", "MEX", "PER", "VEN", "CHL")
    assert sum(C.index80(cc, 1990) < 100 for cc in latin) == 5 and C.index80("CHL", 1990) > 100
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(FIG_W, 2.8))
    fig.subplots_adjust(left=0.085, right=0.99, top=0.89, bottom=0.11, wspace=0.25)

    _grid(a1, "y")
    ends = {}
    for cc in latin:
        v = [C.index80(cc, y) for y in yrs]
        _line(a1, yrs, v, cc)
        ends[cc] = v[-1]
    kor = [C.index80("KOR", y) for y in yrs]
    _line(a1, yrs, kor, "KOR")
    _labels(a1, 1990.4, ends, 4.3)
    _text(a1, 1984.6, 127, T(f"韩国（1990 年 {kor[-1]:.1f}）↑", f"Korea (1990: {kor[-1]:.1f}) ↑"), MONEY,
          weight="bold", size=7.6)
    a1.set_xlim(1974.5, 1997.5)
    a1.set_xticks(range(1975, 1991, 5))
    a1.set_ylim(60, 132)
    a1.set_ylabel(T("1980 年 = 100", "1980 = 100"))
    _title(a1, T("(a) 1990 年，五个拉美国家低于 1980 年", "(a) 1990: five of six below 1980"))

    _grid(a2, "y")
    ends = {}
    for cc in ("ARG", "BRA", "MEX", "KOR"):
        v = [C.wdi(C.GCF, cc, y) for y in yrs]
        _line(a2, yrs, v, cc)
        ends[cc] = v[-1]
    assert min(C.wdi(C.GCF, "KOR", y) for y in range(1980, 1991)) > 30
    _labels(a2, 1990.4, ends, 2.2)
    a2.set_xlim(1974.5, 1996.5)
    a2.set_xticks(range(1975, 1991, 5))
    a2.set_ylim(10, 44)
    a2.set_ylabel(T("占 GDP 的百分比", "percent of GDP"))
    _title(a2, T("(b) 拉美的投资率掉了下来", "(b) Latin investment fell"))
    return fig


@figure("latamdebt_overhang")
def latamdebt_overhang():
    """The buyback model of ex:latamdebt-buyback (Y uniform on [0, 100]): (a) the face value D and the creditors'
    expected repayment v(D); (b) the price v(D)/D (the average value) and the marginal value v'(D), the face values 80
    and 40 marked."""
    D = np.linspace(0.5, C.TOP, 200)
    v = np.array([C.value(d) for d in D])
    hi, lo = C.BUY["D"], C.BUY["after"]
    vh, vl = C.value(hi), C.value(lo)
    assert np.isclose((vh - vl) / vh, 1 / 3)                                      # half the face value, a third less
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(FIG_W, 2.8))
    fig.subplots_adjust(left=0.07, right=0.975, top=0.89, bottom=0.14, wspace=0.24)

    _grid(a1)
    a1.plot([0, C.TOP], [0, C.TOP], color=MUTED, lw=1.0, ls=(0, (3, 2)), zorder=2)
    a1.plot(D, v, color=FISCAL, lw=2.0, zorder=4)
    for d, val, dx, dy, ha, va in ((hi, vh, 0, 3.5, "center", "bottom"), (lo, vl, 2.5, -2.5, "left", "top")):
        a1.plot([d], [val], ls="none", color=FISCAL, zorder=6, **DOT)
        a1.plot([d, d], [0, val], color=FISCAL, lw=0.6, ls=(0, (1, 1.5)), zorder=3)
        _text(a1, d + dx, val + dy, f"({d:.0f}, {val:.0f})", FISCAL, ha=ha, va=va, size=7.6)
    _text(a1, 62, 74, T("面值", "face value"), MUTED, weight="bold")
    _text(a1, 64, 29, T("预期收回 v(D)", "expected repayment v(D)"), FISCAL, weight="bold")
    a1.set_xlim(0, C.TOP)
    a1.set_ylim(0, 85)
    a1.set_xlabel(T("面值 D", "face value D"))
    _title(a1, T("(a) 面值减半，预期收回只少三分之一", "(a) Half the face value, a third less repaid"))

    _grid(a2)
    avg = v / D
    mar = np.array([C.marginal(d) for d in D[(D > 1) & (D < C.TOP - 1)]])
    Dm = D[(D > 1) & (D < C.TOP - 1)]
    assert (avg[(D > 1) & (D < C.TOP - 1)] > mar).all()
    a2.plot(D, avg, color=FISCAL, lw=2.0, zorder=4)
    a2.plot(Dm, mar, color=AMBER, lw=1.8, zorder=4, **DASH)
    for d in (hi, lo):
        for y, color in ((C.value(d) / d, FISCAL), (C.marginal(d), AMBER)):
            a2.plot([d], [y], ls="none", color=color, zorder=6, **DOT)
            _text(a2, d + 2.2, y + 0.035, f"{y:.2f}", color, va="bottom", size=7.6)
    _text(a2, 34, 0.93, T("价格 v(D)/D（平均价值）", "price v(D)/D (average)"), FISCAL, weight="bold")
    _text(a2, 17, 0.45, T("边际价值 v′(D)", "marginal value v′(D)"), AMBER, weight="bold")
    a2.set_xlim(0, C.TOP)
    a2.set_ylim(0, 1.05)
    a2.set_xlabel(T("面值 D", "face value D"))
    _title(a2, T("(b) 回购按价格付钱，换来的是边际价值", "(b) A buyback pays the price for the marginal value"))
    return fig
