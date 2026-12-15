"""Figures for Chapter 58 (日本：泡沫与失去的年代).

Style as in fig_ch57.py (docs/STYLE.md §7): bold "(a) …" titles that state the point, direct labels in the colour of
their series, no legends. The colours follow style.py: the yen EXTERNAL, the discount rate MONEY, land prices PRICE,
the banks' losses MONEY, the corporations' balance and real GDP OUTPUT. The second series of a panel is AMBER, dashed
(4, 2), with squares: all urban land in jb_bubble, all banks in jb_banks, the government in jb_balance, Sweden in
jb_balance. All numbers come from checks/check_ch58.py (bubble_panels(), bank_panels(), balance_panels()): the Bank of
Japan's FXERM07 and MADR1M, the land price index that the BIS reproduces, the FSA's table 5, the Bank of Japan's flow
of funds and AMECO's OVGD. Every title is asserted against the whole series it describes.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "checks"))
import check_ch58 as C
from style import (
    AMBER,
    EXTERNAL,
    FIG_W,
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


def _months(index, end=False):
    """'YYYY-MM' as decimal years: the middle of the month for averages, its end for end-of-month values."""
    y = np.array([int(s[:4]) for s in index])
    m = np.array([int(s[5:7]) for s in index])
    return y + (m if end else m - 0.5) / 12


def _halves(index):
    """'YYYY-Q1' (end of March) and 'YYYY-Q3' (end of September) as decimal years."""
    return np.array([int(s[:4]) + (0.25 if s.endswith("Q1") else 0.75) for s in index])


@figure("jb_bubble")
def jb_bubble():
    """(a) The yen per dollar, monthly average, 1980-2000 (FXERM07). (b) The official discount rate at the end of each
    month, 1980-2000 (MADR1M). (c) The urban land price index of commercial land, end of March and September,
    1980-2025, September 1985 = 100: the six largest cities and all urban land."""
    d = C.bubble_panels()
    fx, odr, land = d["fx"], d["odr"], d["land"]
    fig, (a1, a2, a3) = plt.subplots(1, 3, figsize=(FIG_W, 2.75))
    fig.subplots_adjust(left=0.088, right=0.975, top=0.87, bottom=0.12, wspace=0.40)
    plaza = 1985 + 8.7 / 12                               # 22 September 1985

    _grid(a1)
    a1.plot(_months(fx.index), fx.values, color=EXTERNAL, lw=1.6, zorder=4)
    a1.axvline(plaza, color=MUTED, lw=0.8, dashes=(1, 2), zorder=2)
    _text(a1, plaza + 0.4, 262, T("广场协议", "Plaza"), MUTED, weight="normal", size=7.6)
    a1.set_xlim(1980, 2001)
    a1.set_ylim(70, 290)
    a1.set_xticks([1980, 1990, 2000])
    a1.set_ylabel(T("日元/美元", "yen per dollar"))
    rise = fx.loc["1985-09"] / fx.loc["1987-02"] - 1
    _title(a1, size=8.6, s=T(f"(a) 日元一年半升值 {100 * rise:.0f}%", f"(a) Yen up {100 * rise:.0f}% in 1½ years"))
    assert round(100 * rise) == 54 and fx.loc["1985-01":"1985-08"].min() > 230

    _grid(a2)
    a2.step(_months(odr.index, end=True), odr.values, where="post", color=MONEY, lw=1.6, zorder=4)
    low = odr.loc["1987-01":"1989-12"]
    run = low[low == 2.5]
    assert list(run.index) == [f"{y}-{m:02d}" for y in (1987, 1988, 1989) for m in range(1, 13)
                               if "1987-02" <= f"{y}-{m:02d}" <= "1989-04"], run.index
    assert len(run) == 27                                  # two years and three months: 两年多
    x0, x1 = _months(["1987-02"], end=True)[0], _months(["1989-04"], end=True)[0] + 1 / 12
    a2.plot([x0, x1], [2.5, 2.5], color=MONEY, lw=3.2, solid_capstyle="butt", zorder=5)
    _text(a2, (x0 + x1) / 2, 1.6, "2.5%", MONEY, ha="center", va="top", size=7.6)
    a2.set_xlim(1980, 2001)
    a2.set_ylim(0, 10)
    a2.set_xticks([1980, 1990, 2000])
    a2.set_ylabel("%")
    _title(a2, size=8.6, s=T("(b) 2.5% 维持了两年多", "(b) 2.5% for over two years"))

    _grid(a3)
    xs = _halves(land.index)
    a3.plot(xs, land["six_cities"], color=PRICE, lw=1.7, zorder=4)
    a3.plot(xs, land["all_urban"], lw=1.5, ms=2.8, mec="white", mew=0.4, markevery=6, zorder=4, **SECOND)
    a3.axhline(100, color=MUTED, lw=0.6, dashes=(1, 2), zorder=2)
    _text(a3, 1994, 330, T("六大城市", "six cities"), PRICE, size=7.6)
    _text(a3, 2000, 165, T("全国城市", "all urban"), AMBER, size=7.6)
    a3.set_xlim(1980, 2026)
    a3.set_ylim(0, 400)
    a3.set_xticks([1980, 2000, 2020])
    a3.set_ylabel(T("1985 年 9 月 = 100", "Sept 1985 = 100"))
    peak = land["six_cities"].max() / 100
    _title(a3, size=8.6, s=T(f"(c) 六大城市 5 年涨到 {peak:.1f} 倍", f"(c) Six cities: ×{peak:.1f} in five years"))
    assert land["six_cities"].idxmax() == "1990-Q3" and round(peak, 1) == 3.7   # the whole series, 1980-2025
    return fig


@figure("jb_banks")
def jb_banks():
    """(a) The losses of all banks on the disposal of bad loans, FY1992-2005 (FY1992-1994 the city, long-term credit
    and trust banks only). (b) Risk management loans at the end of March, 1993-2006: the major banks, and all banks
    from March 1996 (before that the table has the major banks only)."""
    d = C.bank_panels()
    loss, major, allb = d["losses"], d["risk_major"], d["risk_all"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(FIG_W, 2.85))
    fig.subplots_adjust(left=0.075, right=0.98, top=0.87, bottom=0.12, wspace=0.27)

    _grid(a1, axis="y")
    yrs = loss.index.to_numpy()
    colors = [tint(MONEY, 0.45) if y <= 1994 else MONEY for y in yrs]
    a1.bar(yrs, loss.values, width=0.72, color=colors, zorder=3)
    _text(a1, 1990.4, 6.2, T("1992—1994\n只含主要\n银行", "1992–94:\nmajor\nbanks"), MONEY, va="bottom",
          weight="normal", size=7.6)
    a1.set_xlim(1990.2, 2006)
    a1.set_ylim(0, 15)
    a1.set_xticks([1992, 1995, 1998, 2001, 2004])
    a1.set_xlabel(T("财年", "fiscal year"))
    a1.set_ylabel(T("万亿日元", "trillion yen"))
    total = loss.sum()
    _title(a1, T(f"(a) 14 个财年累计损失 {total:.1f} 万亿日元", f"(a) Losses: ¥{total:.1f} trillion in 14 years"))
    assert len(loss) == 14 and f"{total:.1f}" == "96.8" and (loss > 0).all()
    assert (np.array([y for y, c in zip(yrs, colors) if c != MONEY]) == [1992, 1993, 1994]).all()

    _grid(a2)
    a2.plot(major.index, major.values, color=MONEY, lw=1.8, marker="o", ms=3.0, mec="white", mew=0.4, zorder=4)
    later = allb.loc[1996:]
    assert (allb.loc[:1995] == major.loc[:1995]).all()     # before March 1996 the table has the majors only
    a2.plot(later.index, later.values, lw=1.6, ms=3.0, mec="white", mew=0.4, zorder=4, **SECOND)
    for x in (1996, 1998):
        a2.axvline(x, color=MUTED, lw=0.8, dashes=(1, 2), zorder=2)
    _text(a2, 2003.2, allb.loc[2003] + 2.0, T("全国银行", "all banks"), AMBER, va="bottom", size=7.6)
    _text(a2, 1999.4, 17.0, T("主要银行", "major banks"), MONEY, va="top", size=7.6)
    a2.set_xlim(1992.5, 2006.5)
    a2.set_ylim(0, 47)
    a2.set_xticks([1993, 1996, 1998, 2002, 2006])
    a2.set_xlabel(T("3 月末", "end of March"))
    a2.set_ylabel(T("万亿日元", "trillion yen"))
    _title(a2, T("(b) 风险管理债权 2002 年 3 月见顶", "(b) Risk loans peaked in March 2002"))
    assert allb.idxmax() == 2002 and major.idxmax() == 2002 and f"{allb.max():.1f}" == "42.0"
    return fig


@figure("jb_balance")
def jb_balance():
    """(a) The financial surplus (+) or deficit (-) of private non-financial corporations and of general government,
    trillion yen, FY1981-2025, with the break between the 1993 SNA and the 2008 SNA after FY2004. (b) Real GDP of
    Japan and Sweden, 1985-2005, 1990 = 100 (AMECO OVGD)."""
    d = C.balance_panels()
    corp, gov, jpn, swe = d["corporations"], d["government"], d["jpn"], d["swe"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(FIG_W, 2.85), gridspec_kw=dict(width_ratios=[1.25, 1]))
    fig.subplots_adjust(left=0.09, right=0.98, top=0.87, bottom=0.12, wspace=0.27)

    _grid(a1)
    a1.axhline(0, color=INK, lw=0.7, zorder=2)
    a1.axvline(2004.5, color=MUTED, lw=0.8, dashes=(1, 2), zorder=2)
    a1.axvspan(1997.5, 2004.5, color=tint(OUTPUT, 0.12), lw=0, zorder=1)
    a1.plot(corp.index, corp.values, color=OUTPUT, lw=1.8, zorder=4)
    a1.plot(gov.index, gov.values, lw=1.5, ms=2.8, mec="white", mew=0.4, markevery=4, zorder=4, **SECOND)
    _text(a1, 1983, -24, T("企业", "corporations"), OUTPUT, size=7.6)
    _text(a1, 2008.5, -53, T("政府", "government"), AMBER, size=7.6)      # below the line of FY2009-2011
    assert gov.loc[2008:2012].min() > -45 and gov.loc[2008:2012].idxmin() != 2008
    _text(a1, 2005.0, 52, T("统计基准\n变更", "SNA\nbreak"), MUTED, va="top", weight="normal", size=7.6)
    a1.set_xlim(1980, 2026)
    a1.set_ylim(-60, 55)
    a1.set_xticks([1980, 1990, 2000, 2010, 2020])
    a1.set_xlabel(T("财年", "fiscal year"))
    a1.set_ylabel(T("万亿日元", "trillion yen"))
    _title(a1, T("(a) 企业 1994 财年起多为盈余", "(a) Corporations mostly in surplus from FY1994"))
    assert (corp.loc[1998:2004] > 0).all() and corp.loc[1997] < 0 and corp.loc[2005] < 0
    assert (corp.loc[1981:1993] < 0).all() and (gov.loc[1992:] < 0).all()
    assert corp.loc[1994] > 0 and (corp.loc[1994:] > 0).mean() > 0.75                 # 1994 财年起多为盈余

    _grid(a2)
    a2.axhline(100, color=MUTED, lw=0.6, dashes=(1, 2), zorder=2)
    a2.plot(jpn.index, jpn.values, color=OUTPUT, lw=1.8, zorder=4)
    a2.plot(swe.index, swe.values, lw=1.6, ms=3.0, mec="white", mew=0.4, markevery=2, zorder=4, **SECOND)
    _text(a2, 2001.5, jpn.loc[2002] - 3.0, T("日本", "Japan"), OUTPUT, va="top", size=7.6)
    _text(a2, 1993, swe.loc[1993] - 2.0, T("瑞典", "Sweden"), AMBER, ha="center", va="top", size=7.6)
    a2.set_xlim(1984.5, 2005.5)
    a2.set_ylim(75, 145)
    a2.set_xticks([1985, 1990, 1995, 2000, 2005])
    a2.set_ylabel(T("1990 年 = 100", "1990 = 100"))
    _title(a2, T("(b) 1990 年以后，瑞典先跌后快涨", "(b) After 1990, Sweden fell, then grew faster"))
    assert swe.loc[1991:1993].max() < 100 < jpn.loc[1991:1993].min()
    assert swe.loc[1995] > 100 and swe.loc[2005] > jpn.loc[2005] and swe.loc[2005] / swe.loc[1993] > jpn.loc[2005] / jpn.loc[1993]
    return fig
