"""Figures for Chapter 67 (安倍经济学与收益率曲线控制).

Style as in fig_ch66.py (docs/STYLE.md §7): bold titles that state the point, direct labels in the colour of their
series, no legends. The first series of a panel is ACCENT; in abe_ycc (b) the second, the banknotes, is AMBER, dashed
(4, 2), with squares. The ranges the Bank of Japan stated or described for the 10-year yield are grey bands (SHADE);
reference lines (zero, 1.0 per cent, the 2 per cent target) are MUTED and dotted.
All numbers come from checks/check_ch67.py (ycc_panel(), prices_panel(), measures()): the Ministry of Finance's yields
(snapshot mof_jgb_curves), the Bank of Japan's time-series data and the BIS's consumer prices (snapshot
abenomics_data). Every title is asserted against the numbers it describes.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "checks"))
import check_ch67 as C
from style import ACCENT, AMBER, FIG_W, LIGHT, MUTED, SHADE, T, clean_axes, figure, halo

SECOND = dict(color=AMBER, dashes=(4, 2), marker="s")
START, END = pd.Timestamp("2012-01-01"), pd.Timestamp("2027-01-01")
YEARS = [pd.Timestamp(f"{y}-01-01") for y in range(2012, 2027, 2)]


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


def _mid(p: pd.Period) -> pd.Timestamp:
    """The middle of a month, where a monthly value is drawn."""
    return p.to_timestamp() + pd.Timedelta(days=14)


def _years(ax):
    ax.set_xlim(START, END)
    ax.set_xticks(YEARS)
    ax.set_xticklabels([str(t.year) for t in YEARS])


@figure("abe_ycc")
def abe_ycc():
    """(a) The 10-year yield by day, per cent, with the ranges around zero the Bank of Japan stated or described (grey)
    and the 1.0 per cent of July 2023 to March 2024 (dotted). (b) The JGBs the Bank holds (ACCENT) and the banknotes
    (AMBER dashed with squares), end of month, trillion yen."""
    p = C.ycc_panel()
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(FIG_W, 4.9), sharex=True, gridspec_kw=dict(hspace=0.32))
    fig.subplots_adjust(left=0.10, right=0.83, top=0.94, bottom=0.06)
    for ax in (a1, a2):
        _grid(ax)
    # (a) the yield, the bands and the reference
    days, ten = p["days"], p["ten"]
    a1.axhline(0, color=MUTED, lw=0.7, dashes=(1, 2), zorder=2)
    for first, last, w in p["bands"]:
        a1.fill_between([first, last + pd.Timedelta(days=1)], -w, w, color=SHADE, lw=0, zorder=1)
    r0, r1, ref = p["reference"]
    a1.plot([r0, r1], [ref, ref], color=MUTED, lw=0.9, dashes=(1, 2), zorder=3)
    a1.plot(days, ten, color=ACCENT, lw=0.9, zorder=5)
    s16 = p["bands"][0][0]
    _text(a1, pd.Timestamp("2017-03-01"), 0.62, T("灰色：日本银行\n说明的波动范围", "grey: the ranges the\nBank described"),
          MUTED, va="bottom", weight="normal", size=7.9)
    _text(a1, r0 - pd.Timedelta(days=40), ref + 0.12, f"{ref:.1f}%", MUTED, ha="right", va="bottom", weight="normal",
          size=7.9)
    _text(a1, END + pd.Timedelta(days=40), ten[-1], T("10 年期", "10-year"), ACCENT, clip_on=False)
    a1.set_ylim(-0.6, 3.6)
    a1.set_ylabel(T("收益率，%", "yield, %"))
    during = ten[(days >= s16) & (days <= r1)]
    after = ten[days > r1]
    _title(a1, T("(a) 控制的七年半里一直低于 1%，退出以后升过 3%",
                 "(a) Below 1% in the seven and a half years of control, above 3% after the exit"))
    assert during.max() < 1 < 3 < after.max() < 3.6 and ten.min() > -0.6, (during.max(), after.max(), ten.min())
    assert 7.4 < (r1 - s16).days / 365.25 < 7.6
    # the label of the bands sits above the yield of 2017-2018 and below the 1.0 per cent line
    w17 = ten[(days >= pd.Timestamp("2017-03-01")) & (days <= pd.Timestamp("2019-06-30"))]
    assert w17.max() < 0.2 and ten[days.year < 2016].max() < 1.0
    # (b) the JGBs and the banknotes
    t = [_mid(m) for m in p["months"]]
    a2.plot(t, p["jgb"], color=ACCENT, lw=1.6, zorder=5)
    a2.plot(t, p["banknotes"], lw=1.2, ms=2.6, mec="white", mew=0.4, markevery=12, zorder=4, **SECOND)
    _text(a2, END + pd.Timedelta(days=40), p["jgb"][-1], T("所持国债", "JGBs held"), ACCENT, clip_on=False)
    _text(a2, END + pd.Timedelta(days=40), p["banknotes"][-1], T("银行券", "banknotes"), AMBER, clip_on=False)
    a2.set_ylim(0, 650)
    a2.set_ylabel(T("万亿日元", "trillion yen"))
    ratio = p["jgb"] / p["banknotes"]
    r12 = ratio[p["months"] == pd.Period("2012-12", "M")][0]
    _title(a2, T("(b) 所持国债从与银行券相当，升到它的约五倍",
                 "(b) The JGBs held rose from about the banknotes to about five times them"))
    assert 0.95 < r12 < 1.1 and 4.9 < ratio.max() < 5.0 and p["jgb"].max() < 650
    assert p["jgb"][-1] - p["banknotes"][-1] > 300                   # the two end labels are far apart
    _years(a2)
    return fig


@figure("abe_prices")
def abe_prices():
    """(a) The consumer prices (all items), year-on-year, per cent, with the 2 per cent target (dotted) and the year of
    the tax increase (grey). (b) Yen per dollar, monthly average of 17:00 in Tokyo."""
    q = C.prices_panel()
    m = C.measures()
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(FIG_W, 4.6), sharex=True, gridspec_kw=dict(hspace=0.32))
    fig.subplots_adjust(left=0.10, right=0.95, top=0.94, bottom=0.06)
    for ax in (a1, a2):
        _grid(ax)
    # (a) consumer prices
    months, cpi, target = q["cpi_months"], q["cpi"], q["target"]
    a1.axvspan(pd.Timestamp("2014-04-01"), pd.Timestamp("2015-04-01"), color=SHADE, lw=0, zorder=1)
    a1.axhline(target, color=MUTED, lw=0.8, dashes=(1, 2), zorder=2)
    a1.axhline(0, color=MUTED, lw=0.6, dashes=(1, 2), zorder=2)
    a1.plot([_mid(x) for x in months], cpi, color=ACCENT, lw=1.4, zorder=5)
    _text(a1, pd.Timestamp("2015-06-01"), 4.2, T("灰色：2014 年 4 月加税后的一年", "grey: the year after the tax rise of April 2014"),
          MUTED, va="center", weight="normal", size=7.6)
    _text(a1, pd.Timestamp("2018-01-01"), target + 0.12, T(f"{target:.0f}% 的目标", f"the {target:.0f}% target"), MUTED,
          va="bottom", weight="normal", size=7.6)
    a1.set_ylim(-1.5, 4.8)
    a1.set_ylabel(T("同比，%", "year on year, %"))
    _title(a1, T("(a) 2022 年 4 月以前，只有加税后的一年在 2% 以上",
                 "(a) Before April 2022, only the year after the tax rise was at 2% or more"))
    before = cpi[months < pd.Period("2022-04", "M")]
    high = [str(x) for x, v in zip(months, cpi) if v >= target and x < pd.Period("2022-04", "M")]
    assert high == [str(x) for x in pd.period_range("2014-04", "2015-03", freq="M")] == m["cpi_before"], high
    assert cpi.max() < 4.8 and cpi.min() > -1.5 and before.size > 0
    w = cpi[(months >= pd.Period("2017-06", "M")) & (months <= pd.Period("2020-06", "M"))]
    assert w.max() < target                                           # the label of the target is clear of the line
    w = cpi[(months >= pd.Period("2015-05", "M")) & (months <= pd.Period("2020-12", "M"))]
    assert w.max() < 3.6                                              # the label of the grey band is clear of the line
    # (b) the yen
    ym, yen = q["yen_months"], q["yen"]
    t = [_mid(x) for x in ym]
    a2.plot(t, yen, color=ACCENT, lw=1.4, zorder=5)
    lo = int(np.flatnonzero(ym == pd.Period("2012-11", "M"))[0])
    hi = int(np.argmax(yen))
    for i in (lo, hi):
        a2.plot([t[i]], [yen[i]], ls="none", marker="o", ms=4.0, color=ACCENT, mec="white", mew=0.5, zorder=6)
    _text(a2, t[lo] + pd.Timedelta(days=75), yen[lo] - 1, T(f"2012 年 11 月 {yen[lo]:.0f}", f"Nov 2012: {yen[lo]:.0f}"),
          ACCENT, va="center", size=7.6)
    _text(a2, t[hi] - pd.Timedelta(days=60), yen[hi] + 2, T(f"2026 年 7 月 {yen[hi]:.0f}", f"Jul 2026: {yen[hi]:.0f}"),
          ACCENT, ha="right", va="bottom", size=7.6)
    a2.set_ylim(70, 180)
    a2.set_ylabel(T("日元每美元", "yen per dollar"))
    _title(a2, T(f"(b) 一美元从 {yen[lo]:.0f} 日元升到最多 {yen[hi]:.0f} 日元",
                 f"(b) A dollar rose from {yen[lo]:.0f} yen to as much as {yen[hi]:.0f}"))
    assert round(yen[lo]) == round(m["yen_2012"]) == 81 and round(yen[hi]) == round(m["yen_peak"][1]) == 162
    w = yen[(ym >= pd.Period("2013-02", "M")) & (ym <= pd.Period("2016-06", "M"))]
    assert w.min() > yen[lo] + 6                                      # the label of November 2012 is clear of the line
    assert str(ym[hi]) == m["yen_peak"][0] == "2026-07" and yen.min() > 70 and yen.max() + 2 < 172
    _years(a2)
    return fig
