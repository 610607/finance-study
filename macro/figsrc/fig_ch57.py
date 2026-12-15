"""Figures for Chapter 57 (劳动市场与失业).

Style as in fig_ch56.py (docs/STYLE.md §7): bold "(a) …" titles that state the point, direct labels in the colour of
their series, no legends. Unemployment and vacancies are real activity, so the first series of a panel is OUTPUT (the
colour semantics of style.py); the second series of a panel is AMBER, dashed (4, 2), with squares: the Beveridge curve
after matching efficiency falls in lab_dmp, Germany in lab_europe and lab_spain. The United States, the reference of
lab_europe, stays MUTED. All numbers come from checks/check_ch57.py: the matching model of ex:labor-dmp (steady(),
beveridge_u(), with SciPy's brentq), the ONS's quarters (uk()), AMECO's rates and the book's AR(1) and ADF tests
(ameco(), persistence()), and Eurostat's shares with their flags (temp()).
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "checks"))
import check_ch57 as C
from style import (
    AMBER,
    FIG_W,
    INK,
    LIGHT,
    MUTED,
    OUTPUT,
    T,
    clean_axes,
    figure,
    halo,
)

SECOND = dict(color=AMBER, dashes=(4, 2), marker="s")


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


def _dot(ax, x, y, color, marker="o", size=4.8):
    ax.plot([x], [y], color=color, marker=marker, ms=size, mec="white", mew=0.5, ls="none", zorder=7)


@figure("lab_dmp")
def lab_dmp():
    """(a) The model of ex:labor-dmp in the (u, v) plane: the Beveridge curve (5) before and after A falls by 20 %, the
    job-creation lines v = θu of the base and of productivity 5 % lower, and the three equilibria. (b) The ONS's
    quarters 2001Q2-2025Q4: the unemployment rate (MGSX) against vacancies (AP2Y, thousands)."""
    b = C.steady()
    sp = C.steady(p=1 - C.P_DROP)
    a_low = (1 - C.A_DROP) * C.BASE["A"]
    sa = C.steady(A=a_low)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(FIG_W, 3.0))
    fig.subplots_adjust(left=0.085, right=0.975, top=0.88, bottom=0.15, wspace=0.27)

    _grid(a1)
    vs = np.linspace(0.035, 0.12, 120)
    u0 = np.array([C.beveridge_u(v, C.BASE["A"]) for v in vs])
    u1 = np.array([C.beveridge_u(v, a_low) for v in vs])
    a1.plot(100 * u0, 100 * vs, color=OUTPUT, lw=1.9, zorder=4)
    a1.plot(100 * u1, 100 * vs, lw=1.9, ms=3.4, mec="white", mew=0.4, markevery=20, zorder=4, **SECOND)
    us = np.linspace(0, 0.11, 50)
    for s, color, dash in ((b, INK, None), (sp, MUTED, (2, 2))):
        kw = dict(color=color, lw=1.1, zorder=3)
        if dash:
            kw["dashes"] = dash
        a1.plot(100 * us, 100 * s["theta"] * us, **kw)
    _dot(a1, 100 * b["u"], 100 * b["v"], OUTPUT)
    _dot(a1, 100 * sp["u"], 100 * sp["v"], OUTPUT)
    _dot(a1, 100 * sa["u"], 100 * sa["v"], AMBER, marker="s", size=4.6)
    _text(a1, 100 * b["u"] - 0.15, 100 * b["v"] + 0.15, T("基准", "base"), OUTPUT, ha="right", va="bottom", size=7.6)
    _text(a1, 100 * sp["u"] + 0.15, 100 * sp["v"] - 0.2, T("生产率降 5%", "productivity −5%"), OUTPUT, va="top",
          size=7.6)
    _text(a1, 100 * sa["u"] + 0.2, 100 * sa["v"] + 0.1, T("匹配效率降 20%", "matching efficiency −20%"), AMBER,
          va="bottom", size=7.6)
    _text(a1, 5.15, 6.3, T("岗位创造线\n$v=\\theta u$", "job creation\n$v=\\theta u$"), INK, va="bottom",
          weight="normal", size=7.6)
    _text(a1, 100 * C.beveridge_u(0.05, C.BASE["A"]) + 0.15, 5.0, T("贝弗里奇曲线", "Beveridge curve"), OUTPUT,
          va="center", size=7.6)
    a1.set_xlim(5, 10.5)
    a1.set_ylim(4, 11)
    a1.set_xlabel(T("失业率 $u$（%）", "unemployment rate $u$ (%)"))
    a1.set_ylabel(T("空缺率 $v$（%）", "vacancy rate $v$ (%)"))
    _title(a1, T("(a) 生产率降沿曲线走，匹配变差曲线外移", "(a) Productivity moves along, matching shifts"))
    assert sp["theta"] < b["theta"] and sp["u"] > b["u"] and sp["v"] < b["v"] and sa["v"] > b["v"]

    _grid(a2)
    q, _ = C.uk()
    a2.plot(q["rate"], q["vacancies"], color=OUTPUT, lw=0.9, alpha=0.45, marker="o", ms=2.0, mec="white", mew=0.3,
            zorder=3)
    crisis = q.loc["2008Q1":"2009Q4"]
    a2.plot(crisis["rate"], crisis["vacancies"], color=OUTPUT, lw=2.0, marker="o", ms=3.0, mec="white", mew=0.4,
            zorder=4)
    # (dx, dy, ha, va, leader): a leader line where the label sits away from a crowded point
    marks = {"2001Q2": (-0.25, -75, "right", "top", True), "2008Q1": (-0.45, 50, "right", "bottom", True),
             "2009Q4": (-0.1, -40, "right", "top", False), "2022Q2": (0.15, 0, "left", "center", False),
             "2025Q4": (0.15, 25, "left", "bottom", False)}
    for per, (dx, dy, ha, va, leader) in marks.items():
        x, y = q.loc[per, "rate"], q.loc[per, "vacancies"]
        _dot(a2, x, y, INK, size=4.0)
        lab = _text(a2, x + dx, y + dy, per.replace("Q", T(" 年第 ", "Q")) + T(" 季", ""), INK, ha=ha, va=va,
                    weight="normal", size=7.6)
        if leader:
            a2.annotate("", xy=(x, y), xytext=(x + dx, y + dy), zorder=6,
                        arrowprops=dict(arrowstyle="-", color=INK, lw=0.6, shrinkA=0, shrinkB=2.5))
    a2.set_xlim(3.3, 8.7)
    a2.set_ylim(300, 1400)
    a2.set_xlabel(T("失业率（%）", "unemployment rate (%)"))
    a2.set_ylabel(T("空缺（千个）", "vacancies (thousands)"))
    _title(a2, T("(b) 英国：2008—2009 年沿曲线下滑", "(b) UK: down the curve in 2008–2009"))
    assert q["vacancies"].idxmax() == "2022Q2"
    return fig


@figure("lab_europe")
def lab_europe():
    """(a) AMECO's unemployment rates of the United States, France and Germany, 1960-2025. (b) The AR(1) coefficient of
    each country's rate, 1960-2025 (the United Kingdom from 1971), with the p-value of the ADF test."""
    a = C.ameco()
    p = C.persistence()
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(FIG_W, 3.0), gridspec_kw=dict(width_ratios=[1.15, 1]))
    fig.subplots_adjust(left=0.075, right=0.975, top=0.88, bottom=0.15, wspace=0.3)

    _grid(a1)
    yrs = a.index
    a1.plot(yrs, a["USA"], color=MUTED, lw=1.5, zorder=3)
    a1.plot(yrs, a["FRA"], color=OUTPUT, lw=1.9, zorder=4)
    a1.plot(yrs, a["DEU"], lw=1.9, ms=3.2, mec="white", mew=0.4, markevery=5, zorder=4, **SECOND)
    _text(a1, 1960.5, a.loc[1961, "USA"] + 0.5, T("美国", "US"), MUTED, va="bottom")
    _text(a1, 1987, a.loc[1987, "FRA"] + 0.9, T("法国", "France"), OUTPUT, va="bottom")
    _text(a1, 2006, a.loc[2005, "DEU"] + 0.6, T("德国", "Germany"), AMBER, va="bottom")
    a1.set_xlim(1960, 2025)
    a1.set_ylim(0, 13)
    a1.set_xticks(range(1960, 2030, 10))
    a1.set_xticklabels([str(y) if y % 20 == 0 else "" for y in range(1960, 2030, 10)])
    a1.set_ylabel(T("失业率（%）", "unemployment rate (%)"))
    _title(a1, T("(a) 1975 年后，法、德的失业再没回到 1960 年代", "(a) After 1975, France and Germany never back to the 1960s"))
    for c in ("FRA", "DEU"):                             # the title against the whole series
        assert a.loc[1975:, c].min() > a.loc[1960:1969, c].max(), c

    _grid(a2, axis="x")
    names = {"USA": T("美国", "US"), "GBR": T("英国", "UK"), "FRA": T("法国", "France"), "DEU": T("德国", "Germany"),
             "ESP": T("西班牙", "Spain"), "ITA": T("意大利", "Italy"), "SWE": T("瑞典", "Sweden"),
             "JPN": T("日本", "Japan")}
    order = list(p.sort_values("ar").index)
    y = np.arange(len(order))
    colors = [MUTED if c == "USA" else OUTPUT for c in order]
    a2.barh(y, p.loc[order, "ar"], color=colors, height=0.62, alpha=0.85, zorder=3)
    for yy, c in zip(y, order):
        ar, pv = p.loc[c, "ar"], p.loc[c, "p"]
        ps = "<0.01" if pv < 0.01 else f"={pv:.2f}"     # as the text says: below 0.01
        _text(a2, ar + 0.006, yy, T(f"{ar:.2f}（$p${ps}）", f"{ar:.2f} ($p${ps})"), colors[list(order).index(c)],
              weight="normal", size=7.6)
    a2.set_yticks(y)
    a2.set_yticklabels([names[c] for c in order], fontsize=7.6)
    a2.set_xlim(0.6, 1.17)
    a2.axvline(1.0, color=INK, lw=0.8, dashes=(1, 2), zorder=2)
    a2.set_xticks([0.6, 0.7, 0.8, 0.9, 1.0])
    a2.set_xlabel(T("一阶自回归系数", "AR(1) coefficient"))
    _title(a2, T("(b) 5% 水平上只有美国拒绝单位根", "(b) At 5%, only the US rejects a unit root"))
    assert order[0] == "USA" and p.loc["USA", "p"] < 0.01 and (p.drop(index="USA")["p"] > 0.05).all()
    return fig


@figure("lab_spain")
def lab_spain():
    """(a) Eurostat's share of temporary employees aged 15-64 in Spain and Germany, 1995-2025, the flagged years marked
    (b: break in series, d: definition differs). (b) AMECO's unemployment rates of Spain and Germany, 1995-2025."""
    tp = C.temp()
    a = C.ameco().loc[1995:2025]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(FIG_W, 3.0))
    fig.subplots_adjust(left=0.075, right=0.975, top=0.88, bottom=0.15, wspace=0.27)

    _grid(a1)
    es, de = tp.loc["ES"], tp.loc["DE"]
    a1.plot(es.index, es["share"], color=OUTPUT, lw=1.9, zorder=4)
    a1.plot(de.index, de["share"], lw=1.9, ms=3.2, mec="white", mew=0.4, markevery=5, zorder=4, **SECOND)
    for s, color in ((es, OUTPUT), (de, AMBER)):
        f = s[s["flag"] != ""]
        a1.plot(f.index, f["share"], ls="none", marker="o", ms=4.6, mfc="white", mec=color, mew=1.0, zorder=6)
        for yr, row in f.iterrows():
            _text(a1, yr, row["share"] + (1.3 if color == OUTPUT else -1.3), row["flag"], color,
                  ha="center", va="bottom" if color == OUTPUT else "top", weight="normal", size=7.6)
    _text(a1, 1996, es.loc[1996, "share"] - 2.2, T("西班牙", "Spain"), OUTPUT, va="top")
    _text(a1, 1996, de.loc[1996, "share"] - 1.6, T("德国", "Germany"), AMBER, va="top")
    a1.axvline(2021.5, color=MUTED, lw=0.8, dashes=(1, 2), zorder=2)
    _text(a1, 2021.2, 37, T("2021 年\n法令", "2021\ndecree"), MUTED, ha="right", weight="normal", size=7.6)
    a1.set_xlim(1994, 2026)
    a1.set_ylim(0, 40)
    a1.set_ylabel(T("临时合同占雇员（%）", "temporary, % of employees"))
    _title(a1, T("(a) 西班牙的临时合同多得多", "(a) Spain: far more temporary contracts"))

    _grid(a2)
    a2.plot(a.index, a["ESP"], color=OUTPUT, lw=1.9, zorder=4)
    a2.plot(a.index, a["DEU"], lw=1.9, ms=3.2, mec="white", mew=0.4, markevery=5, zorder=4, **SECOND)
    a2.axvspan(2008, 2009.99, color=LIGHT, zorder=1)
    _text(a2, 2016.5, a.loc[2016, "ESP"] + 1.4, T("西班牙", "Spain"), OUTPUT, va="bottom")
    _text(a2, 2013, a.loc[2013, "DEU"] - 1.0, T("德国", "Germany"), AMBER, va="top")
    a2.set_xlim(1994, 2026)
    a2.set_ylim(0, 28)
    a2.set_ylabel(T("失业率（%）", "unemployment rate (%)"))
    _title(a2, T("(b) 2008 年起西班牙失业猛升，德国没有", "(b) From 2008, Spain's rate soared, Germany's did not"))
    assert (a.loc[2007:2013, "ESP"].diff().dropna() > 0).all() and a.loc[2013, "ESP"] > 3 * a.loc[2007, "ESP"]
    assert a.loc[2008:, "DEU"].max() < a.loc[2007, "DEU"]
    return fig
