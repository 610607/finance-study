"""Figures for Chapter 72 (中国：信贷、资本管制与有管理的汇率).

Style as in fig_ch71.py (docs/STYLE.md §7): bold titles that state the point, direct labels in the colour of their
series, no legends. Credit is MONEY, house prices PRICE, the exchange rate EXTERNAL; the second series of a panel is
AMBER, dashed (4, 2) with squares; a third series of the same quantity is a light tint of the first colour, thin
(STYLE §7.1). Reference lines are MUTED and dotted.
All numbers come from checks/check_ch72.py: credit_panel() and prices_panel() (BIS total credit statistics and selected
residential property prices, snapshots bis_china_credit and bis_china_spp), monthly_panel() (Chapter 5's bis_fx) and
daily_panel() (bis_cny_daily, with the two central parities of the text). Every title is asserted against the
numbers it describes.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "checks"))
import check_ch72 as C
from style import AMBER, EXTERNAL, FIG_W, LIGHT, MONEY, MUTED, PRICE, T, clean_axes, figure, halo, tint

SECOND = dict(color=AMBER, dashes=(4, 2), marker="s")
DOT = dict(color=MUTED, lw=0.8, dashes=(1, 2), zorder=2)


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


def _month(m: str) -> float:
    y, k = m.split("-")
    return int(y) + (int(k) - 1) / 12


@figure("chn_credit")
def chn_credit():
    """(a) Credit to households (MONEY), non-financial firms (AMBER dashed with squares) and the government (a light
    tint of MONEY, thin), per cent of GDP, 2007-Q1 to 2026-Q2. (b) Real (PRICE) and nominal (AMBER dashed with squares)
    house prices, 2010 = 100, 2005-Q2 to 2026-Q2."""
    a, b = C.credit_panel(), C.prices_panel()
    light = tint(MONEY, 0.5)
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(FIG_W, 4.6), gridspec_kw=dict(hspace=0.5))
    fig.subplots_adjust(left=0.09, right=0.84, top=0.94, bottom=0.07)
    # (a) credit
    _grid(a1)
    x = np.array([C.quarter_value(q) for q in a["q"]])
    hh, nfc, gov = a["household"], a["corporate"], a["government"]
    a1.plot(x, hh, color=MONEY, lw=1.6, zorder=6)
    a1.plot(x, nfc, lw=1.3, ms=2.2, mec="white", mew=0.3, markevery=4, zorder=5, **SECOND)
    a1.plot(x, gov, color=light, lw=1.1, zorder=4)
    for s, v, col in ((T("非金融企业", "firms"), nfc[-1], AMBER), (T("政府", "government"), gov[-1], light),
                      (T("家庭", "households"), hh[-1], MONEY)):
        _text(a1, x[-1] + 0.5, v, s, col, clip_on=False)
    a1.set_xlim(2006.6, 2026.6)
    a1.set_xticks(range(2007, 2027, 3))
    a1.set_ylim(0, 165)
    a1.set_yticks(range(0, 161, 40))
    a1.set_ylabel(T("占 GDP 的 %", "% of GDP"))
    k_nfc, k_hh = int(np.argmax(nfc)), int(np.argmax(hh))
    assert a["q"][k_nfc] == "2016-Q1" and a["q"][k_hh] == "2024-Q1" and int(np.argmax(gov)) == len(gov) - 1
    _title(a1, T("(a) 企业债务 2016 年见顶，家庭的 2024 年见顶，政府的仍在上升",
                 "(a) Firms' debt peaked in 2016, households' in 2024; the government's is still rising"))
    assert nfc[-1] - gov[-1] > 20 and gov[-1] - hh[-1] > 20                 # the end labels stay apart
    assert max(nfc.max(), gov.max(), hh.max()) < 165
    # (b) house prices
    _grid(a2)
    xq = np.array([C.quarter_value(q) for q in b["q"]])
    real, nom = b["real"], b["nominal"]
    a2.plot(xq, real, color=PRICE, lw=1.6, zorder=6)
    a2.plot(xq, nom, lw=1.3, ms=2.2, mec="white", mew=0.3, markevery=4, zorder=5, **SECOND)
    for s, v, col in ((T("名义", "nominal"), nom[-1], AMBER), (T("实际", "real"), real[-1], PRICE)):
        _text(a2, xq[-1] + 0.5, v, s, col, clip_on=False)
    k = int(np.argmax(real))
    a2.plot([xq[k]], [real[k]], ls="none", marker="o", ms=3.6, color=PRICE, mec="white", mew=0.5, zorder=7)
    a2.set_xlim(2005.6, 2026.6)
    a2.set_xticks(range(2006, 2027, 4))
    a2.set_ylim(60, 160)
    a2.set_ylabel(T("2010 年 = 100", "2010 = 100"))
    fall = -C.growth(real[k], real[-1])
    assert b["q"][k] == "2021-Q3" and round(fall) == 25 and int(np.argmax(nom)) == k
    _title(a2, T(f"(b) 实际房价 2021 年第三季度见顶，此后跌了 {fall:.0f}%",
                 f"(b) Real house prices peaked in 2021 Q3 and have fallen {fall:.0f}% since"))
    assert nom[-1] - real[-1] > 15 and nom.max() < 160 and min(real.min(), nom.min()) > 60
    return fig


@figure("chn_fx")
def chn_fx():
    """(a) Renminbi per US dollar, monthly averages, January 1994 to September 2026 (EXTERNAL), with dotted lines at
    July 2005 and August 2015. (b) Daily averages, 3 to 31 August 2015 (EXTERNAL), with dotted lines at the central
    parity of 10 August (6.11, as Yi Gang gave it) and the parity of 11 August (6.2298)."""
    a, b = C.monthly_panel(), C.daily_panel()
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(FIG_W, 4.6), gridspec_kw=dict(hspace=0.5))
    fig.subplots_adjust(left=0.09, right=0.84, top=0.94, bottom=0.07)
    # (a) the months
    _grid(a1)
    x = np.array([_month(m) for m in a["months"]])
    r = a["rate"]
    for m in ("2005-07", "2015-08"):
        a1.axvline(_month(m), **DOT)
    _text(a1, _month("2005-07") + 0.3, 8.85, T("2005 年 7 月", "July 2005"), MUTED, weight="normal", size=7.6)
    _text(a1, _month("2015-08") + 0.3, 8.85, T("2015 年 8 月", "August 2015"), MUTED, weight="normal", size=7.6)
    a1.plot(x, r, color=EXTERNAL, lw=1.5, zorder=6)
    k = int(np.argmin(r))
    a1.plot([x[k]], [r[k]], ls="none", marker="o", ms=3.6, color=EXTERNAL, mec="white", mew=0.5, zorder=7)
    _text(a1, x[k], r[k] - 0.22, f"{r[k]:.2f}", EXTERNAL, ha="center")
    a1.set_xlim(1993.5, 2027)
    a1.set_xticks(range(1995, 2026, 5))
    a1.set_ylim(5.6, 9.1)
    a1.set_ylabel(T("元/美元", "yuan per dollar"))
    assert a["months"][k] == "2014-01" and round(r[k], 2) == 6.05
    assert r[a["months"].index("2005-06")] > 8.27 and r.max() < 8.85 - 0.08
    _title(a1, T(f"(a) 人民币 2005 年起升值，2014 年 1 月最强，一美元 {r[k]:.2f} 元",
                 f"(a) The renminbi rose from 2005 and was strongest in January 2014, {r[k]:.2f} per dollar"))
    # (b) the days of August 2015
    _grid(a2)
    days = np.array([int(d[-2:]) for d in b["days"]])
    rd = b["rate"]
    for v, s in ((b["parity10"], T("8 月 10 日的中间价 6.11", "parity of 10 August, 6.11")),
                 (b["parity11"], T("8 月 11 日的中间价 6.2298", "parity of 11 August, 6.2298"))):
        a2.axhline(v, **DOT)
        _text(a2, 20.5, v + 0.012, s, MUTED, weight="normal", size=7.6, va="bottom")
    a2.plot(days, rd, color=EXTERNAL, lw=1.5, marker="o", ms=3.0, mec="white", mew=0.4, zorder=6)
    a2.set_xlim(2, 32)
    a2.set_xticks([3, 10, 13, 17, 24, 31])
    a2.set_ylim(6.05, 6.45)
    a2.set_xlabel(T("2015 年 8 月的交易日", "trading days of August 2015"))
    a2.set_ylabel(T("元/美元", "yuan per dollar"))
    d10, d13 = rd[b["days"].index("2015-08-10")], rd[b["days"].index("2015-08-13")]
    assert round(d10, 2) == 6.21 and round(d13, 2) == 6.40
    assert rd.max() < 6.45 and rd.min() > b["parity10"] + 0.05
    _title(a2, T(f"(b) 8 月 10 日到 13 日，一美元从 {d10:.2f} 元升到 {d13:.2f} 元",
                 f"(b) From 10 to 13 August the dollar rose from {d10:.2f} to {d13:.2f} yuan"))
    return fig
