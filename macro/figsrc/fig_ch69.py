"""Figures for Chapter 69 (欧债危机).

Style as in fig_ch68.py (docs/STYLE.md §7): bold titles that state the point, direct labels in the colour of their
series, no legends. The first series of a panel is ACCENT; the second is AMBER, dashed (4, 2) with squares, or, for
bars, AMBER with hatching. Reference lines (zero, the months of July and September 2012) are MUTED and dotted.
All numbers come from checks/check_ch69.py: yields_panel() and spreads_panel() (Eurostat's convergence yields, snapshot
eurocrisis_yields), balances_panel() and unemployment_panel() (AMECO, snapshot eurocrisis_ameco). Every title is
asserted against the numbers it describes.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "checks"))
import check_ch69 as C
from style import ACCENT, AMBER, FIG_W, LIGHT, MUTED, T, clean_axes, figure, halo

SECOND = dict(color=AMBER, dashes=(4, 2), marker="s")
DOT = dict(color=MUTED, lw=0.8, dashes=(1, 2), zorder=2)
NAMES = {"GRC": ("希腊", "Greece"), "PRT": ("葡萄牙", "Portugal"), "ESP": ("西班牙", "Spain"), "IRL": ("爱尔兰", "Ireland"),
         "ITA": ("意大利", "Italy"), "DEU": ("德国", "Germany")}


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


def _num(v: float, fmt: str = ".1f") -> str:
    """A number with a true minus sign."""
    return format(v, fmt).replace("-", "\u2212")


def _x(month: str) -> float:
    """'2012-07' -> 2012.5: the middle of the month on a scale of years."""
    y, m = int(month[:4]), int(month[5:])
    return y + (m - 0.5) / 12


@figure("euro_yields")
def euro_yields():
    """(a) The ten-year yields of Greece (ACCENT) and Germany (AMBER dashed with squares), monthly, January 2007 to
    November 2026, with Greece's gap of July 2015. (b) The spreads of Spain (ACCENT) and Italy (AMBER dashed with
    squares) over Germany, points, January 2010 to December 2014, with July and September 2012 (dotted)."""
    a, b = C.yields_panel(), C.spreads_panel()
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(FIG_W, 4.62), gridspec_kw=dict(hspace=0.48))
    fig.subplots_adjust(left=0.10, right=0.86, top=0.94, bottom=0.07)
    for ax in (a1, a2):
        _grid(ax)
    # (a) Greece and Germany
    x = np.array([_x(m) for m in a["months"]])
    gr, de = a["greece"], a["germany"]
    a1.plot(x, gr, color=ACCENT, lw=1.4, zorder=5)
    a1.plot(x, de, lw=1.2, ms=2.8, mec="white", mew=0.4, markevery=24, zorder=4, **SECOND)
    k = int(np.nanargmax(gr))
    a1.plot([x[k]], [gr[k]], ls="none", marker="o", ms=4.2, color=ACCENT, mec="white", mew=0.5, zorder=6)
    _text(a1, x[k] + 0.4, gr[k], T(f"{a['months'][k][:4]} 年 {int(a['months'][k][5:])} 月 {gr[k]:.1f}%",
                                   f"{gr[k]:.1f}% in {a['months'][k]}"), ACCENT, size=7.8)
    _text(a1, x[-1] + 0.4, gr[-1] + 1.2, T("希腊", "Greece"), ACCENT, clip_on=False)
    _text(a1, x[-1] + 0.4, de[-1] - 1.4, T("德国", "Germany"), AMBER, clip_on=False)
    a1.set_xlim(2007, 2027)
    a1.set_xticks(range(2007, 2028, 4))
    a1.axhline(0, **DOT)
    a1.set_ylim(-2, 32)
    a1.set_ylabel(T("十年期收益率，%", "ten-year yield, %"))
    last = a["months"][-1]
    _title(a1, T(f"(a) 希腊的收益率 2012 年 2 月最高，{gr[k]:.1f}%；{last[:4]} 年 {int(last[5:])} 月是 {gr[-1]:.1f}%",
                 f"(a) Greece's yield peaked at {gr[k]:.1f}% in February 2012; {gr[-1]:.1f}% in {last}"))
    assert a["months"][k] == "2012-02" and round(gr[k], 1) == 29.2 and round(gr[-1], 1) == 4.2 and last == "2026-11"
    assert np.isnan(gr[a["months"].index("2015-07")]) and np.nanmax(gr) < 32 and -2 < np.nanmin(de) < 0
    assert abs(gr[-1] - de[-1]) < 1.5            # the end labels are placed apart by hand: above and below
    # (b) the spreads of Spain and Italy
    xb = np.array([_x(m) for m in b["months"]])
    es, it = b["spain"], b["italy"]
    for mk in b["marks"]:
        a2.axvline(_x(mk), **DOT)
    a2.plot(xb, es, color=ACCENT, lw=1.4, zorder=5)
    a2.plot(xb, it, lw=1.2, ms=2.8, mec="white", mew=0.4, markevery=6, zorder=4, **SECOND)
    m7, m9 = (_x(mk) for mk in b["marks"])
    _text(a2, m7 - 0.06, 0.35, T("7 月，伦敦演讲", "July: London"), MUTED, ha="right", weight="normal", size=7.6)
    _text(a2, m9 + 0.06, 0.35, T("9 月，直接货币交易", "September: OMT"), MUTED, ha="left", weight="normal", size=7.6)
    _text(a2, xb[-1] + 0.08, es[-1] - 0.25, T("西班牙", "Spain"), ACCENT, clip_on=False)
    _text(a2, xb[-1] + 0.08, it[-1] + 0.25, T("意大利", "Italy"), AMBER, clip_on=False)
    a2.set_xlim(2010, 2015)
    a2.set_xticks(range(2010, 2016))
    a2.set_ylim(0, 6.5)
    a2.set_ylabel(T("对德国的利差，百分点", "spread over Germany, points"))
    i7 = b["months"].index("2012-07")
    _title(a2, T(f"(b) 西班牙的利差 2012 年 7 月最高，{es[i7]:.2f} 点；2014 年底不到 {1.5:g} 点",
                 f"(b) Spain's spread peaked at {es[i7]:.2f} points in July 2012; below {1.5:g} by end-2014"))
    assert int(np.argmax(es)) == i7 and round(es[i7], 2) == 5.55 and es[-1] < 1.5 and it[-1] < 1.5
    assert it[-1] > es[-1] and max(es.max(), it.max()) < 6.5 and min(es.min(), it.min()) > 0.5
    return fig


@figure("euro_balances")
def euro_balances():
    """(a) The current account of 2007 split into government net lending (ACCENT) and the rest of the economy (AMBER,
    hatched), per cent of GDP, for Greece, Portugal, Spain, Ireland, Italy and Germany. (b) The unemployment rates of
    Greece (ACCENT) and Spain (AMBER dashed with squares), 2000-2025."""
    c, u = C.balances_panel(), C.unemployment_panel()
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(FIG_W, 4.62), gridspec_kw=dict(hspace=0.50))
    fig.subplots_adjust(left=0.10, right=0.86, top=0.94, bottom=0.07)
    _grid(a1)
    _grid(a2)
    # (a) the balances of 2007
    k = np.arange(len(c["countries"]))
    gov, rest = c["gov"], c["rest"]
    a1.axhline(0, color=MUTED, lw=0.7, zorder=2)
    a1.bar(k - 0.19, gov, width=0.36, color=ACCENT, zorder=3)
    a1.bar(k + 0.19, rest, width=0.36, color=AMBER, hatch="////", edgecolor="white", lw=0, zorder=3)
    for i in range(len(k)):
        for xx, v, colour in ((k[i] - 0.19, gov[i], ACCENT), (k[i] + 0.19, rest[i], AMBER)):
            off = 0.35 if v >= 0 else -0.35
            _text(a1, xx, v + off, _num(round(v, 1) + 0.0), colour, ha="center",          # no "−0.0"
                  va="bottom" if v >= 0 else "top", size=7.4)
    _text(a1, -0.45, 8.0, T("蓝色：政府", "blue: government"), ACCENT, size=7.8)
    _text(a1, -0.45, 6.0, T("琥珀色：其余部门", "amber: the rest"), AMBER, size=7.8)
    a1.set_xticks(k)
    a1.set_xticklabels([T(*NAMES[n]) for n in c["countries"]])
    a1.set_xlim(-0.6, len(k) - 0.4)
    a1.set_ylim(-14.5, 9.5)
    a1.set_ylabel(T("占 GDP 的 %", "% of GDP"))
    i_es, i_gr = c["countries"].index("ESP"), c["countries"].index("GRC")
    _title(a1, T("(a) 2007 年西班牙向外借钱的是其余部门，希腊的政府占约一半",
                 "(a) In 2007 Spain's borrowing abroad was by the rest; Greece's government took about half"))
    assert gov[i_es] > 0 and rest[i_es] < c["ca"][i_es] < 0 and 0.45 < gov[i_gr] / c["ca"][i_gr] < 0.5
    assert rest.min() - 1.6 > -14.5 and max(gov.max(), rest.max()) + 1.6 < 9.5
    # the two labels of the colours sit above Greece's and Portugal's bars (all below zero) and above Spain's
    # government bar and its number
    assert max(gov[:2].max(), rest[:2].max()) < 0 and gov[i_es] + 0.35 + 1.0 < 6.0 - 0.6
    # (b) unemployment
    ys, gr, es = u["years"], u["greece"], u["spain"]
    a2.plot(ys, gr, color=ACCENT, lw=1.6, zorder=5)
    a2.plot(ys, es, lw=1.3, ms=3.0, mec="white", mew=0.4, zorder=4, **SECOND)
    j = ys.index(2013)
    for v, colour in ((gr[j], ACCENT), (es[j], AMBER)):              # the values are in the title
        a2.plot([2013], [v], ls="none", marker="o", ms=4.2, color=colour, mec="white", mew=0.5, zorder=6)
    _text(a2, ys[-1] + 0.4, gr[-1] - 1.2, T("希腊", "Greece"), ACCENT, clip_on=False)
    _text(a2, ys[-1] + 0.4, es[-1] + 1.2, T("西班牙", "Spain"), AMBER, clip_on=False)
    a2.set_xlim(2000, 2025)
    a2.set_xticks(range(2000, 2026, 5))
    a2.set_ylim(0, 32)
    a2.set_ylabel(T("失业率，%", "unemployment rate, %"))
    _title(a2, T(f"(b) 失业率 2013 年最高：希腊 {gr[j]:.1f}%，西班牙 {es[j]:.1f}%",
                 f"(b) Unemployment peaked in 2013: Greece {gr[j]:.1f}%, Spain {es[j]:.1f}%"))
    assert int(np.argmax(gr)) == j and int(np.argmax(es)) == j and round(gr[j], 1) == 27.8 and round(es[j], 1) == 26.1
    assert es[-1] - gr[-1] > 1.0 and max(gr.max(), es.max()) + 2.5 < 32         # the end labels are apart
    return fig
