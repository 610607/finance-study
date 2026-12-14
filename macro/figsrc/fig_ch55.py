"""Figures for Chapter 55 (新共识：三方程模型、泰勒规则与通胀目标制).

Style as in fig_ch54.py (docs/STYLE.md §7): bold "(a) …" titles that state the point, direct labels in the colour of
their series, no legends. In cons_taylor the observed federal funds rate is INK, the rule on the fitted trend AMBER
(dashed, squares) and the rule on Taylor's 2.2 % trend MUTED. In cons_irf the output gap is OUTPUT, inflation PRICE and
the nominal rate MONEY. In cons_it each country keeps one colour in panel (a); Chile is PRICE in panel (b).
All numbers come from checks/check_ch55.py: Taylor's rule on the BEA's and the Board's data (taylor_frame()), the
three-equation model solved with linearsolve (irf()), the WDI's consumer price inflation (wdi()) and the dates of
adoption of Hammond (2012) and Pérez Caldentey (2009) (adoptions()).
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "checks"))
import check_ch55 as C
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


def _title(ax, s):
    ax.set_title(s, fontsize=9.0, weight="bold", loc="left", pad=4)


def _grid(ax, axis="both"):
    clean_axes(ax)
    ax.grid(True, axis=axis, color=LIGHT, lw=0.6, zorder=0)
    ax.set_axisbelow(True)


def _text(ax, x, y, s, color, ha="left", va="center", weight="bold", size=7.8):
    lab = ax.text(x, y, s, color=color, fontsize=size, ha=ha, va=va, weight=weight, linespacing=1.3, zorder=8)
    halo(lab, 2.0)
    return lab


@figure("cons_taylor")
def cons_taylor():
    """The federal funds rate (quarterly mean) and Taylor's rule on today's data, 1987Q1-1992Q3, for the trend fitted
    over 1984Q1-1992Q3 and for Taylor's 2.2 % a year."""
    f = C.taylor_frame()
    x = np.array([q.year + (q.quarter - 1) / 4 for q in f.index])
    fig, ax = plt.subplots(figsize=(FIG_W, 2.9))
    fig.subplots_adjust(left=0.085, right=0.985, top=0.97, bottom=0.14)
    _grid(ax)
    # STYLE.md §7.1: the observed series INK, solid with dots; the second series AMBER, dashed with squares; the third
    # a lighter tone (MUTED)
    ax.plot(x, f["ruleA"], color=MUTED, lw=1.3, marker="o", ms=3.0, mec="white", mew=0.5, zorder=3)
    ax.plot(x, f["ruleB"], color=AMBER, lw=1.6, dashes=(4, 2), marker="s", ms=3.6, mec="white", mew=0.5, zorder=4)
    ax.plot(x, f["ff"], color=INK, lw=2.0, marker="o", ms=3.8, mec="white", mew=0.5, zorder=5)
    _text(ax, 1989.05, 9.95, T("联邦基金利率", "federal funds rate"), INK, va="bottom")
    _text(ax, 1989.85, 7.0, T("规则：拟合的趋势", "rule, fitted trend"), AMBER, va="top")
    _text(ax, 1991.12, 6.62, T("规则：2.2% 的趋势", "rule, 2.2% trend"), MUTED, va="bottom")
    last = f.iloc[-1]
    corr_a, corr_b = C.fit("ruleA")[1], C.fit("ruleB")[1]
    below = float((f["ruleB"] - f["ff"]).mean())
    note = T(f"与实际的相关系数：拟合趋势 {corr_b:.2f}，2.2% 的趋势 {corr_a:.2f}\n"
             f"拟合趋势下的规则平均比实际低 {-below:.1f} 个百分点",
             f"Correlation with the actual rate: fitted trend {corr_b:.2f}, 2.2% trend {corr_a:.2f}\n"
             f"the rule on the fitted trend is {-below:.1f} points below on average")
    _text(ax, 1987.0, 2.55, note, INK, weight="normal", va="center", size=7.6)
    _text(ax, x[-1] - 0.05, last["ruleA"] + 0.25, f"{last['ruleA']:.2f}", MUTED, ha="right", va="bottom", size=7.6)
    _text(ax, x[-1] + 0.08, last["ruleB"] + 0.1, f"{last['ruleB']:.2f}", AMBER, va="bottom", size=7.6)
    _text(ax, x[-1] + 0.08, last["ff"] - 0.15, f"{last['ff']:.2f}", INK, va="top", size=7.6)
    ax.set_xlim(1986.8, 1993.0)
    ax.set_xticks(range(1987, 1993))
    ax.set_ylim(1.5, 10.6)
    ax.set_ylabel("%")
    assert (f["ff"] > f["ruleB"]).loc["1987Q1":"1987Q4"].all() and last["ruleA"] > last["ruleB"] > last["ff"]
    assert f["ruleA"].iloc[-1] - f["ff"].iloc[-1] > 1.5 and abs(f["ruleB"].iloc[-1] - f["ff"].iloc[-1]) < 0.2
    return fig


SERIES = (("y", OUTPUT, T("产出缺口", "output gap")), ("pi", PRICE, T("通胀", "inflation")),
          ("i", MONEY, T("名义利率", "nominal rate")))


@figure("cons_irf")
def cons_irf():
    """The three-equation model with Taylor's coefficients: (a) a demand shock of 1 in quarter 1, (b) a cost shock of
    1 point at an annual rate; the output gap (%), inflation and the nominal rate (annual rates, points), by quarter."""
    r = C.irf(*C.VARIANTS["taylor"])
    q = np.arange(C.HORIZON)
    fig, axes = plt.subplots(1, 2, figsize=(FIG_W, 2.9), sharey=True)
    fig.subplots_adjust(left=0.095, right=0.985, top=0.88, bottom=0.15, wspace=0.10)
    marks = {"y": dict(marker="o"), "pi": dict(marker="s", dashes=(4, 2)), "i": dict(marker="^")}
    places = {"e_d": {"y": (1.35, 1.36, "left"), "pi": (2.2, 0.47, "left"), "i": (1.35, 1.86, "left")},
              "e_e": {"y": (1.35, -0.72, "left"), "pi": (1.35, 1.52, "left"), "i": (1.35, 2.14, "left")}}
    for ax, k in zip(axes, ("e_d", "e_e")):
        _grid(ax)
        ax.axhline(0, color=MUTED, lw=0.7, zorder=2)
        for col, color, name in SERIES:
            ax.plot(q, r[k][col], color=color, lw=1.8, ms=3.4, mec="white", mew=0.4, zorder=4, **marks[col])
            x, y, ha = places[k][col]
            _text(ax, x, y, f"{name} {r[k][col][1]:.2f}".replace("-", "−"), color, ha=ha, va="center")
        ax.set_xlim(-0.3, 12.3)
        ax.set_xticks(range(0, 13, 2))
        ax.set_ylim(-1.0, 2.4)
        ax.set_xlabel(T("季度", "quarters"))
    axes[0].set_ylabel(T("% 或百分点", "% or points"))
    d, e = r["e_d"].iloc[1], r["e_e"].iloc[1]
    assert d["y"] > 0 and d["pi"] > 0 and d["i"] > d["pi"] and e["y"] < 0 < e["pi"] < e["i"]
    _title(axes[0], T("(a) 需求冲击：产出与通胀同升", "(a) Demand shock: output and inflation rise together"))
    _title(axes[1], T("(b) 成本冲击：通胀升，产出降", "(b) Cost shock: inflation up, output down"))
    return fig


COUNTRY = {"NZL": (T("新西兰", "New Zealand"), INK), "CAN": (T("加拿大", "Canada"), MONEY),
           "GBR": (T("英国", "United Kingdom"), FISCAL), "SWE": (T("瑞典", "Sweden"), OUTPUT)}


@figure("cons_it")
def cons_it():
    """Consumer price inflation 1985-2007 (WDI): (a) New Zealand, Canada, the United Kingdom and Sweden, (b) Chile;
    vertical lines at the dates of adoption (Hammond) and at Chile's first target range (Pérez Caldentey)."""
    w = C.wdi()
    ad = C.adoptions()
    years = w.index.to_numpy()
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(FIG_W, 3.0), gridspec_kw=dict(width_ratios=[1.25, 1]))
    fig.subplots_adjust(left=0.09, right=0.97, top=0.88, bottom=0.13, wspace=0.22)

    _grid(a1)
    a1.axhline(0, color=MUTED, lw=0.7, zorder=2)
    for c in C.EARLY:
        name, color = COUNTRY[c]
        a1.plot(years, w[c], color=color, lw=1.6, marker="o", ms=2.6, mec="white", mew=0.4, zorder=4)
        y0, m0 = ad[c]
        a1.axvline(y0 + (m0 - 1) / 12, color=color, lw=0.8, dashes=(1, 2), zorder=3)
    labels = {"NZL": (1985.6, 16.6, "left"), "SWE": (1990.3, 11.0, "left"), "GBR": (1988.6, 8.9, "right"),
              "CAN": (1991.9, 6.3, "left")}
    for c, (x, y, ha) in labels.items():
        name, color = COUNTRY[c]
        _text(a1, x, y, name, color, ha=ha)
    lo, hi = C.CALM
    calm = w.loc[lo:hi, list(C.EARLY)]
    a1.axvspan(lo - 0.5, hi + 0.5, color=LIGHT, alpha=0.5, zorder=1, lw=0)
    vmin, vmax = (f"{v:.1f}".replace("-", "−") for v in (calm.min().min(), calm.max().max()))
    _text(a1, (lo + hi) / 2, 12.6, T(f"{lo}—{hi} 年\n都在 {vmin}% 与 {vmax}% 之间",
                                     f"{lo}–{hi}: all between\n{vmin}% and {vmax}%"),
          MUTED, ha="center", weight="normal", size=7.6)
    a1.set_xlim(1984.5, 2007.5)
    a1.set_xticks(range(1985, 2008, 5))
    a1.set_ylim(-1.5, 18)
    a1.set_ylabel("%")
    _title(a1, T(f"(a) {lo} 年以后，四国通胀都低而稳", f"(a) From {lo}, inflation low and steady in all four"))

    _grid(a2)
    a2.axhline(0, color=MUTED, lw=0.7, zorder=2)
    a2.plot(years, w["CHL"], color=PRICE, lw=2.0, marker="o", ms=3.0, mec="white", mew=0.4, zorder=4)
    for key, txt, y in (("CHL_range", T("第一个目标区间", "first target range"), 31.5),
                        ("CHL", T("正式采用", "formal adoption"), 31.5)):
        y0, m0 = ad[key]
        x = y0 + (m0 - 1) / 12
        a2.axvline(x, color=PRICE, lw=0.8, dashes=(1, 2), zorder=3)
        when = T(f"{y0} 年 {m0} 月", f"{C.MONTHS[m0 - 1][:3]}. {y0}")
        _text(a2, x + 0.3, y, f"{txt}\n{when}", PRICE, va="top", weight="normal", size=7.6)
    for yr, dx, dy, ha, va in ((1990, -0.45, 0.0, "right", "center"), (1999, 0.0, -1.2, "center", "top")):
        v = w.loc[yr, "CHL"]
        _text(a2, yr + dx, v + dy, f"{v:.1f}", PRICE, ha=ha, va=va, size=7.6)
    a2.set_xlim(1984.5, 2007.5)
    a2.set_xticks(range(1985, 2008, 5))
    a2.set_ylim(-1.5, 33)
    _title(a2, T("(b) 智利：先有区间，九年后才正式采用", "(b) Chile: target ranges first, formal adoption later"))
    assert w.loc[1990, "CHL"] > 20 and w.loc[1999, "CHL"] < 4 and ad["CHL"][0] - ad["CHL_range"][0] == 9
    return fig
