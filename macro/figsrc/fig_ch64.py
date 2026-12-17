"""Figures for Chapter 64 (2008 年金融危机).

Style as in fig_ch63.py (docs/STYLE.md §7): bold titles that state the point, direct labels in the colour of their
series, no legends. The colours follow style.py: the first series of a panel ACCENT, the second AMBER, dashed (4, 2),
with squares (the financial companies' commercial paper in gfc_runs (a)). The stacked groups of gfc_fed take the
palette's distinct colours, each labelled in its own colour. All numbers come from checks/check_ch64.py (home_panel(),
runs_panel(), fed_panel()): Shiller's real home price index, the Federal Reserve Board's commercial paper, H.15 and
H.4.1. Every title is asserted against the series it describes.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "checks"))
import check_ch64 as C
from style import (
    ACCENT,
    AMBER,
    FIG_W,
    FISCAL,
    INSTIT,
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


def _grid(ax, axis="y"):
    clean_axes(ax)
    ax.grid(True, axis=axis, color=LIGHT, lw=0.6, zorder=0)
    ax.set_axisbelow(True)


def _text(ax, x, y, s, color, ha="left", va="center", weight="bold", size=7.8, **kw):
    lab = ax.text(x, y, s, color=color, fontsize=size, ha=ha, va=va, weight=weight, linespacing=1.3, zorder=8, **kw)
    halo(lab, 2.0)
    return lab


def _years(ax, years):
    ax.set_xticks([pd.Timestamp(f"{y}-01-01") for y in years])
    ax.set_xticklabels([str(y) for y in years])


def _month(p: pd.Period) -> pd.Timestamp:
    """The middle of a month, for plotting."""
    return p.start_time + pd.Timedelta(days=14)


@figure("gfc_home")
def gfc_home():
    """Shiller's real home price index, monthly, 1990-2012 (1890 = 100): the peak of December 2005, the trough of
    February 2012 and the month of 1999 at the trough's level, joined by a dotted line."""
    h = C.home_panel()
    s = h["index"]
    t = [_month(p) for p in s.index]
    fig, ax = plt.subplots(figsize=(FIG_W, 2.6))
    fig.subplots_adjust(left=0.09, right=0.98, top=0.89, bottom=0.11)
    _grid(ax)
    ax.plot(t, s.to_numpy(), color=ACCENT, lw=1.7, zorder=4)
    pk, tr, lv = h["peak"], h["trough"], h["level"]
    fall = 100 * (1 - s[tr] / s[pk])
    ax.plot([_month(lv), _month(tr)], [s[tr], s[tr]], color=MUTED, lw=0.8, dashes=(1, 2), zorder=2)
    for p in (pk, tr):
        ax.plot([_month(p)], [s[p]], ls="none", marker="o", ms=4.6, color=ACCENT, mec="white", mew=0.6, zorder=6)
    _text(ax, _month(pk) - pd.Timedelta(days=60), s[pk] + 2, T(f"2005 年 12 月：{s[pk]:.1f}", f"Dec 2005: {s[pk]:.1f}"),
          ACCENT, ha="right", va="bottom", size=7.6)
    _text(ax, _month(tr), s[tr] - 4, T(f"2012 年 2 月：{s[tr]:.1f}（−{fall:.1f}%）",
                                         f"Feb 2012: {s[tr]:.1f} (−{fall:.1f}%)"),
          ACCENT, ha="right", va="top", size=7.6)
    ax.plot([_month(lv)], [s[tr]], ls="none", marker="o", ms=4.0, mfc="white", mec=MUTED, mew=0.9, zorder=6)
    _text(ax, pd.Timestamp("2004-07-01"), s[tr] + 2, T("与 1999 年 10 月前后相当", "as around Oct 1999"), MUTED,
          ha="center", va="bottom", weight="normal", size=7.6)
    ax.set_xlim(pd.Timestamp("1989-10-01"), pd.Timestamp("2013-03-01"))
    ax.set_ylim(90, 212)
    _years(ax, [1990, 1995, 2000, 2005, 2010])
    ax.set_ylabel(T("指数，1890 年 = 100", "index, 1890 = 100"))
    _title(ax, T("实际房价 2005 年底见顶，此后六年跌掉三分之一以上",
                 "Real home prices peaked at the end of 2005 and lost over a third in six years"))
    months = (tr - pk).n
    assert pk.year == 2005 and pk.month == 12 and fall > 100 / 3 and 6 * 12 <= months < 7 * 12
    assert s.max() < 212 and s.min() > 90
    return fig


@figure("gfc_runs")
def gfc_runs():
    """(a) US commercial paper outstanding, weekly, billions of dollars: asset-backed ACCENT, financial companies AMBER
    dashed with squares. (b) The three-month eurodollar deposit rate less the three-month Treasury bill rate, daily,
    percentage points. Dotted lines at 9 August 2007 and 15 September 2008."""
    r = C.runs_panel()
    c, s = r["cp"], r["spread"]
    e1, e2 = r["events"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(FIG_W, 2.9), gridspec_kw=dict(wspace=0.3))
    fig.subplots_adjust(left=0.1, right=0.975, top=0.86, bottom=0.1)

    _grid(a1)
    a1.plot(c.index, c.abcp, color=ACCENT, lw=1.6, zorder=5)
    a1.plot(c.index, c.financial, lw=1.2, ms=2.8, mec="white", mew=0.4, markevery=13, zorder=4, **SECOND)
    _text(a1, pd.Timestamp("2006-02-01"), c.abcp.iloc[0] + 160, T("资产支持", "asset-backed"), ACCENT, size=7.6)
    _text(a1, pd.Timestamp("2009-12-31"), c.financial.iloc[-1] + 90, T("金融公司", "financial"), AMBER, ha="right",
          size=7.6)
    for e in (e1, e2):
        a1.axvline(e, color=MUTED, lw=0.7, dashes=(1, 2), zorder=2)
    a1.set_xlim(pd.Timestamp("2006-01-01"), pd.Timestamp("2010-01-15"))
    a1.set_ylim(0, 1400)
    _years(a1, [2006, 2007, 2008, 2009])
    a1.set_ylabel(T("十亿美元", "billion dollars"))
    _title(a1, T("(a) 资产支持商业票据 2007 年 8 月起缩水", "(a) Asset-backed paper shrank from August 2007"))
    peak = c.abcp.idxmax()
    assert e1 - pd.Timedelta(days=7) <= peak < e1 and c.abcp[e1:].max() < c.abcp.max()
    assert c.abcp.iloc[-1] < 0.4 * c.abcp.max() and c.abcp.max() < 1400

    _grid(a2)
    a2.plot(s.index, s.to_numpy(), color=ACCENT, lw=1.0, zorder=4)
    for e, lab in ((e1, T("法国巴黎银行", "BNP Paribas")), (e2, T("雷曼兄弟", "Lehman"))):
        a2.axvline(e, color=MUTED, lw=0.7, dashes=(1, 2), zorder=2)
        _text(a2, e - pd.Timedelta(days=20), 5.9, lab, MUTED, ha="right", va="top", weight="normal", size=7.6)
    top = s.idxmax()
    _text(a2, top + pd.Timedelta(days=30), s.max(), f"{s.max():.2f}", ACCENT, size=7.6)
    a2.set_xlim(pd.Timestamp("2006-01-01"), pd.Timestamp("2010-01-15"))
    a2.set_ylim(0, 6.2)
    _years(a2, [2006, 2007, 2008, 2009])
    a2.set_ylabel(T("百分点", "percentage points"))
    _title(a2, T("(b) 雷曼兄弟倒下后，利差过了 5 个百分点", "(b) After Lehman the spread passed 5 points"))
    assert s.max() > 5 and top > e2 and s.max() < 5.9
    return fig


@figure("gfc_fed")
def gfc_fed():
    """The Federal Reserve's assets, Wednesdays, 2007-2010, billions of dollars, stacked in the book's seven groups
    (from the bottom: Treasuries, agency debt and MBS, lending to depository institutions, facilities for markets,
    rescues, swaps with foreign central banks, other)."""
    p = C.fed_panel()
    t = p.index
    colours = {"treasury": ACCENT, "agency_mbs": tint(ACCENT, 0.5), "bank": OUTPUT, "market": AMBER, "rescue": PRICE,
               "swaps": FISCAL, "other": tint(INSTIT, 0.35)}
    names = {"treasury": T("国债", "Treasuries"), "agency_mbs": T("机构债与抵押贷款支持证券", "agency debt and MBS"),
             "bank": T("对存款机构的贷款", "lending to banks"), "market": T("支持市场的便利", "facilities for markets"),
             "rescue": T("救助", "rescues"), "swaps": T("美元互换", "dollar swaps"), "other": T("其他", "other")}
    fig, ax = plt.subplots(figsize=(FIG_W, 3.1))
    fig.subplots_adjust(left=0.1, right=0.975, top=0.9, bottom=0.09)
    _grid(ax)
    base = np.zeros(len(t))
    mid = {}
    for g in C.FED_ORDER:
        top = base + p[g].to_numpy()
        ax.fill_between(t, base, top, color=colours[g], lw=0, zorder=2)
        mid[g] = pd.Series((base + top) / 2, index=t)
        base = top
    d = pd.Timestamp("2008-12-17")
    # labels in their bands, or beside them with a leader line
    _text(ax, pd.Timestamp("2007-02-01"), mid["treasury"][pd.Timestamp("2007-02-07")], names["treasury"], "white",
          size=7.6).set_path_effects([])
    _text(ax, pd.Timestamp("2010-12-25"), mid["agency_mbs"].iloc[-1], names["agency_mbs"], "white", ha="right",
          size=7.6).set_path_effects([])
    for g, x, y, ha in (("bank", "2008-02-01", 1150, "right"), ("market", "2008-02-01", 1500, "right"),
                        ("rescue", "2008-02-01", 1850, "right"), ("swaps", "2008-02-01", 2200, "right"),
                        ("other", "2009-06-01", 2500, "left")):
        x = pd.Timestamp(x)
        at = d if g != "other" else pd.Timestamp("2009-03-04")
        ax.annotate("", (at, mid[g][at]), xytext=(x + pd.Timedelta(days=12 if ha == "right" else -12), y),
                    arrowprops=dict(arrowstyle="-", color=colours[g] if g != "other" else INSTIT, lw=0.6), zorder=7)
        _text(ax, x, y, names[g], colours[g] if g != "other" else INSTIT, ha=ha, size=7.6)
    ax.text(d, p.loc[d].sum() + 40, f"{p.loc[d].sum():,.0f}", color=MUTED, fontsize=7.6, ha="center", va="bottom")
    ax.set_xlim(pd.Timestamp("2007-01-01"), pd.Timestamp("2011-01-05"))
    ax.set_ylim(0, 2700)
    _years(ax, [2007, 2008, 2009, 2010])
    ax.set_ylabel(T("十亿美元", "billion dollars"))
    _title(ax, T("2008 年秋天扩张的是放款，2010 年底的大头是证券",
                 "In the autumn of 2008 the lending grew; by the end of 2010 securities made up most"))
    f = C.fed()
    d0 = pd.Timestamp("2008-09-03")
    lend = sum(f[g][d] - f[g][d0] for g in ("bank", "market", "rescue", "swaps"))
    assert lend > 0.9 * (f.total[d] - f.total[d0])
    assert (f.treasury + f.agency_mbs).iloc[-1] > 0.85 * f.total.iloc[-1]
    assert p.sum(axis=1).max() < 2700
    return fig
