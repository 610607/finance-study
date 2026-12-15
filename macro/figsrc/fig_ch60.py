"""Figures for Chapter 60 (欧元的诞生).

Style as in fig_ch59.py (docs/STYLE.md §7): bold "(a) …" titles that state the point, direct labels in the colour of
their series, no legends. The colours follow style.py: the curve of the model ACCENT, the expected devaluation PRICE,
the pound ACCENT, the lira PRICE and the peseta OUTPUT; the second series of a panel is AMBER, dashed (4, 2), with
squares: the French franc in euro_fx, the member states outside the first eleven in euro_converge. All numbers come
from checks/check_ch60.py (model_panels(), fx_panels(), converge_panels()): the book's calculation of Obstfeld's
model, the BIS Data Portal's daily rates and Table A of the EMI's Convergence Report. Every title is asserted against
the series it describes.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "checks"))
import check_ch60 as C
from style import (
    ACCENT,
    AMBER,
    FIG_W,
    INK,
    LIGHT,
    MUTED,
    OUTPUT,
    PRICE,
    ZH,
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


def _text(ax, x, y, s, color, ha="left", va="center", weight="bold", size=7.8):
    lab = ax.text(x, y, s, color=color, fontsize=size, ha=ha, va=va, weight=weight, linespacing=1.3, zorder=8)
    halo(lab, 2.0)
    return lab


@figure("euro_model")
def euro_model():
    """(a) The left side of eq:euro-threshold (right), √λ[αδ(ū) + ū + ỹ], against the threshold ū the market believes,
    and the line √(2c) = 0.03: the two crossings are the equilibrium thresholds. (b) The expected devaluation δ(ū) in
    per cent, with squares at the two equilibria."""
    d = C.model_panels()
    u, cv, dl = np.array(d["u"]), np.array(d["curve"]), np.array(d["delta"])
    mu, r2c, good, bad = d["mu"], d["root2c"], d["good"], d["bad"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(FIG_W, 2.75))
    fig.subplots_adjust(left=0.105, right=0.98, top=0.87, bottom=0.17, wspace=0.32)
    ticks = [-0.03, -0.02, -0.01, 0, 0.01, 0.02, 0.03]
    tl = ["−0.03", "−0.02", "−0.01", "0", "0.01", "0.02", "0.03"]

    _grid(a1)
    a1.plot(u, cv, color=ACCENT, lw=1.8, zorder=4)
    a1.axhline(r2c, color=MUTED, lw=0.9, dashes=(4, 2), zorder=3)
    cg, cb = C.curve(good), C.curve(bad)
    a1.plot([bad, good], [cb, cg], ls="none", marker="o", ms=4.5, color=ACCENT, mec="white", mew=0.6, zorder=6)
    _text(a1, 0.012, r2c - 0.0012, r"$\sqrt{2c}=0.03$", MUTED, va="top", weight="normal", size=7.6)
    _text(a1, bad + 0.001, cb + 0.0009, T("坏的门槛", "bad"), ACCENT, va="bottom", size=7.6)
    _text(a1, good - 0.001, cg + 0.0009, T("好的门槛", "good"), ACCENT, ha="right", va="bottom", size=7.6)
    a1.set_xlim(-mu, mu)
    a1.set_ylim(0.022, 0.046)
    a1.set_xticks(ticks)
    a1.set_xticklabels(tl)
    a1.set_xlabel(T(r"市场相信的门槛 $\bar u$", r"threshold $\bar u$ the market believes"))
    a1.set_ylabel(T("门槛式的左边", "left side of the condition"))
    _title(a1, T("(a) 曲线两次穿过横线", "(a) The curve crosses the line twice"))
    assert abs(cg - r2c) < 1e-9 and abs(cb - r2c) < 1e-9 and cv.min() < r2c < cv[0] and cv[-1] > r2c
    assert bad < d["good"] and (cv[(u > bad) & (u < good)] < r2c).all()

    _grid(a2)
    a2.plot(u, dl, color=PRICE, lw=1.8, zorder=4)
    dg, db = d["dgood"], d["dbad"]
    a2.plot([bad, good], [db, dg], ls="none", marker="s", ms=4.8, color=PRICE, mec="white", mew=0.6, zorder=6)
    a2.plot([bad, bad], [0, db], color=MUTED, lw=0.8, dashes=(1, 2), zorder=3)
    a2.plot([good, good], [0, dg], color=MUTED, lw=0.8, dashes=(1, 2), zorder=3)
    _text(a2, bad + 0.0015, db + 0.15, f"{db:.2f}%", PRICE, va="bottom", size=7.6)
    _text(a2, good + 0.0015, dg + 0.15, f"{dg:.2f}%", PRICE, va="bottom", size=7.6)
    a2.set_xlim(-mu, mu)
    a2.set_ylim(0, 7.2)
    a2.set_xticks(ticks)
    a2.set_xticklabels(tl)
    a2.set_xlabel(T(r"市场相信的门槛 $\bar u$", r"threshold $\bar u$ the market believes"))
    a2.set_ylabel(T("预期贬值率，%", "expected devaluation, %"))
    _title(a2, T(f"(b) 两个均衡：{dg:.1f}% 与 {db:.1f}%", f"(b) Two equilibria: {dg:.1f}% and {db:.1f}%"))
    assert round(dg, 1) == 1.2 and round(db, 1) == 4.6 and dl[0] > db > dg > dl[-1]
    return fig


NAMES = {"gbp": T("英镑", "pound"), "frf": T("法国法郎", "French franc"), "itl": T("里拉", "lira"),
         "esp": T("比塞塔", "peseta")}


@figure("euro_fx")
def euro_fx():
    """Units of each currency per Deutsche Mark, daily, January 1992 to December 1993, 31 July 1992 = 100 (BIS Data
    Portal, rates against the US dollar; the euro series converted back at the fixed conversion rates): the pound
    ACCENT, the French franc AMBER dashed with squares, the lira PRICE dash-dot, the peseta OUTPUT. The vertical lines
    are 16 September 1992 and 2 August 1993."""
    d = C.fx_panels()
    fig, ax = plt.subplots(figsize=(FIG_W, 2.9))
    fig.subplots_adjust(left=0.085, right=0.83, top=0.9, bottom=0.12)
    _grid(ax)
    ax.axhline(100, color=MUTED, lw=0.6, dashes=(1, 2), zorder=2)
    for day in ("1992-09-16", "1993-08-02"):
        ax.axvline(pd.Timestamp(day), color=MUTED, lw=0.8, dashes=(1, 2), zorder=2)
    ax.plot(d["gbp"].index, d["gbp"].values, color=ACCENT, lw=1.6, zorder=5)
    ax.plot(d["frf"].index, d["frf"].values, lw=1.4, ms=2.6, mec="white", mew=0.4, markevery=30, zorder=6, **SECOND)
    ax.plot(d["itl"].index, d["itl"].values, color=PRICE, lw=1.4, dashes=(5, 1.5, 1, 1.5), zorder=4)
    ax.plot(d["esp"].index, d["esp"].values, color=OUTPUT, lw=1.1, zorder=4)
    end = d["gbp"].index.max()
    ends = {}
    for cur, color, dy in (("gbp", ACCENT, 0.0), ("frf", AMBER, 0.0), ("itl", PRICE, 1.6), ("esp", OUTPUT, -1.6)):
        ends[cur] = float(d[cur].iloc[-1]) + dy        # the lira and the peseta end close together: one up, one down
        _text(ax, end + pd.Timedelta(days=12), ends[cur], NAMES[cur], color, size=7.6)
    _text(ax, pd.Timestamp("1992-09-20"), 133.5, T("1992.9.16", "16 Sep 92"), MUTED, va="top", weight="normal",
          size=7.6)
    _text(ax, pd.Timestamp("1993-08-06"), 133.5, T("1993.8.2", "2 Aug 93"), MUTED, va="top", weight="normal",
          size=7.6)
    ax.set_xlim(pd.Timestamp("1992-01-01"), pd.Timestamp("1993-12-31"))
    ax.set_ylim(94, 135)
    ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=(1, 4, 7, 10)))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%y.%m" if ZH else "%b %y"))
    ax.set_ylabel(T("1 马克合多少本币，1992.7.31 = 100", "per mark, 31 Jul 1992 = 100"))
    jul, dec = pd.Timestamp("1992-07-31"), pd.Timestamp("1992-12-31")
    up = {c: d[c].loc[dec] - 100 for c in d}
    _title(ax, T(f"到 1992 年底，1 马克合的英镑、里拉与比塞塔多了 {up['esp']:.0f}%—{up['itl']:.0f}%，法郎多了不到 1%",
                 f"By end-1992 a mark bought {up['esp']:.0f}-{up['itl']:.0f}% more pounds, lire and pesetas, "
                 f"under 1% more francs"))
    assert round(up["gbp"]) == 16 and round(up["itl"]) == 21 and round(up["esp"]) == 11 and 0 < up["frf"] < 1
    assert all(abs(d[c].loc[jul] - 100) < 1e-9 for c in d)
    assert max(s.max() for s in d.values()) < 133 and min(s.min() for s in d.values()) > 94
    labels = sorted(ends.values())
    assert all(b - a > 2.5 for a, b in zip(labels, labels[1:]))                 # the end labels do not collide
    return fig


ZH_NAMES = {"Belgium": ("比利时", "Belgium"), "Denmark": ("丹麦", "Denmark"), "Germany": ("德国", "Germany"),
            "Greece": ("希腊", "Greece"), "Spain": ("西班牙", "Spain"), "France": ("法国", "France"),
            "Ireland": ("爱尔兰", "Ireland"), "Italy": ("意大利", "Italy"), "Luxembourg": ("卢森堡", "Luxembourg"),
            "Netherlands": ("荷兰", "Netherlands"), "Austria": ("奥地利", "Austria"), "Portugal": ("葡萄牙", "Portugal"),
            "Finland": ("芬兰", "Finland"), "Sweden": ("瑞典", "Sweden"), "United Kingdom": ("英国", "UK")}


def _name(c):
    return T(*ZH_NAMES[c])


@figure("euro_converge")
def euro_converge():
    """Table A of the Convergence Report. (a) HICP inflation (February 1997 - January 1998) and the long-term interest
    rate, with the reference values 2.7 and 7.8 per cent. (b) The general government deficit and gross debt of 1997 in
    per cent of GDP, with the reference values 3 and 60 per cent. Solid dots: the eleven that adopted the euro in 1999;
    hollow AMBER squares: the other four."""
    d = C.converge_panels()
    first = set(d["first11"])
    ins = [c for c in d["countries"] if c in first]
    outs = [c for c in d["countries"] if c not in first]
    assert len(ins) == 11 and len(outs) == 4
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(FIG_W, 2.9))
    fig.subplots_adjust(left=0.085, right=0.98, top=0.87, bottom=0.16, wspace=0.27)

    def dots(ax, x, y):
        ax.plot(x[ins], y[ins], ls="none", marker="o", ms=4.6, color=ACCENT, mec="white", mew=0.5, zorder=5)
        ax.plot(x[outs], y[outs], ls="none", marker="s", ms=4.6, mfc="white", mec=AMBER, mew=1.3, zorder=6)

    hicp, rate = d["hicp"], d["long_rate"]
    _grid(a1)
    a1.axvline(d["ref_hicp"], color=MUTED, lw=0.9, dashes=(4, 2), zorder=3)
    a1.axhline(d["ref_rate"], color=MUTED, lw=0.9, dashes=(4, 2), zorder=3)
    dots(a1, hicp, rate)
    _text(a1, hicp["Greece"] - 0.15, rate["Greece"], _name("Greece"), AMBER, ha="right", size=7.6)
    _text(a1, hicp["United Kingdom"] + 0.12, rate["United Kingdom"] + 0.1, _name("United Kingdom"), AMBER,
          va="bottom", size=7.6)
    _text(a1, 2.8, 5.15, T("参考值 2.7%", "ref. 2.7%"), MUTED, va="bottom", weight="normal", size=7.6)
    _text(a1, 0.85, 7.9, T("参考值 7.8%", "ref. 7.8%"), MUTED, va="bottom", weight="normal", size=7.6)
    _text(a1, 3.3, 6.4, T("实心点：首批 11 国\n空心方块：其余四国", "dots: the first eleven\nsquares: the other four"),
          INK, va="center", weight="normal", size=7.6)
    a1.set_xlim(0.8, 5.8)
    a1.set_ylim(5.0, 10.4)
    a1.set_xlabel(T("通胀，%", "inflation, %"))
    a1.set_ylabel(T("长期利率，%", "long-term rate, %"))
    over = [c for c in d["countries"] if hicp[c] > d["ref_hicp"] or rate[c] > d["ref_rate"]]
    _title(a1, T("(a) 只有希腊两项都超标", "(a) Only Greece fails both"))
    assert over == ["Greece"] and hicp["Greece"] > d["ref_hicp"] and rate["Greece"] > d["ref_rate"]

    deficit, debt = -d["balance"], d["debt"]
    _grid(a2)
    a2.axvline(d["ref_def"], color=MUTED, lw=0.9, dashes=(4, 2), zorder=3)
    a2.axhline(d["ref_debt"], color=MUTED, lw=0.9, dashes=(4, 2), zorder=3)
    dots(a2, deficit, debt)
    for c, dx, dy, ha in (("Italy", 0.2, 3.0, "left"), ("Belgium", -0.2, 3.0, "right"), ("Greece", -0.2, 0, "right"),
                          ("Luxembourg", 0.2, 0, "left"), ("United Kingdom", 0.2, -4.5, "left")):
        color = ACCENT if c in first else AMBER
        _text(a2, deficit[c] + dx, debt[c] + dy, _name(c), color, ha=ha, size=7.6)
    _text(a2, 3.1, 8, "3%", MUTED, va="bottom", weight="normal", size=7.6)
    _text(a2, -1.9, 61.5, "60%", MUTED, va="bottom", weight="normal", size=7.6)
    a2.set_xlim(-2.0, 4.6)
    a2.set_ylim(0, 135)
    a2.set_xlabel(T("赤字，占 GDP 的 %（负数是盈余）", "deficit, % of GDP (negative: surplus)"))
    a2.set_ylabel(T("债务，占 GDP 的 %", "debt, % of GDP"))
    _title(a2, T("(b) 债务过 120% 的两国也在首批", "(b) Both debts above 120% are in"))
    big = sorted(c for c in d["countries"] if debt[c] > 120)
    assert big == ["Belgium", "Italy"] and set(big) <= first and debt.max() < 135 and deficit.max() < 4.6
    assert deficit.min() > -2.0
    return fig
