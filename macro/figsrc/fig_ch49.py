"""Figures for Chapter 49 (规则、可信度与沃尔克反通胀).

Style as in fig_ch48.py (docs/STYLE.md §7): bold "(a) …" titles that state the point, direct labels in the colour of
their series, no legends. The policy-maker's best response is MONEY, the 45-degree line and reference lines MUTED;
inflation is PRICE, interest rates MONEY; the second series of a panel (unemployment, the ten-year yield) is AMBER
(dashed, squares), as STYLE §7.1 asks.
All numbers come from checks/check_ch49.py: the three points of ex:credibility-bias (points(), best(), unemployment(),
EX), the expected loss and the responses of ex:credibility-rogoff (expected_loss(), responses(), optimum()), the
Economic Report of the President of 2000 (erp()) and the World Development Indicators (wdi()). The Chinese names of the
countries are the book's translation.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
from matplotlib.patches import Circle

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "checks"))
import check_ch49 as C
from style import (
    AMBER,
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

DOT = dict(marker="o", ms=4.6, mec="white", mew=0.6)
SQUARE = dict(marker="s", ms=4.4, mec="white", mew=0.6)
DASH = dict(dashes=(4, 2))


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


def _point(ax, x, y, name, color=INK):
    ax.plot([x], [y], ls="none", color=color, zorder=6, marker="o", ms=5.4, mec="white", mew=0.7)


# ---------------------------------------------------------------------------------------------------
@figure("credibility_bias")
def credibility_bias():
    """ex:credibility-bias (alpha = 0.5, u^n = 6, k u^n = 4, chi = 1): (a) the best response eq:credibility-best against
    expected inflation, the 45-degree line, the points D, R and C; (b) the short-run Phillips curves
    eq:credibility-phillips for expected inflation 0 and 4, and the circles of equal loss through D, R and C, centred
    at u = k u^n, pi = 0 (chi = 1, so the curves of equal loss are circles)."""
    E, P = C.EX, C.points()
    (pD, uD, LD), (pR, uR, LR), (pC, uC, LC) = P["D"], P["R"], P["C"]
    assert np.isclose(C.best(pD), pD) and np.isclose(C.best(0.0), pC) and np.isclose(E["chi"], 1)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(FIG_W, 2.85))
    fig.subplots_adjust(left=0.075, right=0.99, top=0.89, bottom=0.15, wspace=0.26)

    # (a) the best response and rational expectations
    _grid(a1)
    xs = np.array([-0.5, 7.0])
    a1.plot(xs, xs, color=MUTED, lw=1.0, ls=(0, (3, 2)), zorder=2)
    a1.plot(xs, [C.best(x) for x in xs], color=MONEY, lw=2.0, zorder=4)
    _point(a1, pD, pD, "D")
    _point(a1, 0.0, pR, "R")
    _point(a1, 0.0, pC, "C", MONEY)
    _text(a1, pD + 0.2, pD - 0.15, f"D ({pD:g}, {pD:g})", INK, va="top", weight="bold")
    _text(a1, 0.2, pR - 0.15, "R", INK, va="top", weight="bold")
    _text(a1, -0.35, pC + 0.9, f"C ({pC:g})", MONEY, va="bottom", weight="bold")
    _text(a1, 6.9, 6.35, T("45 度线：预期 = 实际", "45°: expected = actual"), MUTED, ha="right", va="bottom", size=7.6)
    _text(a1, 6.9, C.best(6.9) - 0.4, T("决策者的最优反应", "best response"), MONEY, ha="right", va="top",
          weight="bold")
    a1.set_xlim(-0.5, 7)
    a1.set_ylim(-0.5, 7)
    a1.set_xticks(range(0, 7, 2))
    a1.set_yticks(range(0, 7, 2))
    a1.set_aspect("equal", adjustable="box")
    a1.set_xlabel(T("公众预期的通胀 πᵉ（%）", "expected inflation πᵉ (%)"))
    a1.set_ylabel(T("决策者选的通胀 π（%）", "inflation chosen π (%)"))
    _title(a1, T("(a) 预期与选择在 D 点相合", "(a) Expectation and choice meet at D"))

    # (b) Phillips curves and circles of equal loss
    _grid(a2)
    target = C.k_of() * E["un"]
    us = np.array([2.5, 8.5])
    for pe, col in ((0.0, AMBER), (pD, PRICE)):
        a2.plot(us, [pe - E["alpha"] * (x - E["un"]) for x in us], color=col, lw=1.8, zorder=4,
                **(DASH if pe == 0 else {}))
    for L in (LD, LR, LC):
        a2.add_patch(Circle((target, 0.0), np.sqrt(L), fill=False, ec=MUTED, lw=0.9, ls=(0, (2, 2)), zorder=3))
    assert np.isclose(C.loss(uD, pD), LD) and np.isclose(C.loss(uR, pR), LR) and np.isclose(C.loss(uC, pC), LC)
    a2.plot([target], [0.0], ls="none", marker="+", ms=7, color=MUTED, mew=1.2, zorder=5)
    _point(a2, uD, pD, "D")
    _point(a2, uR, pR, "R")
    _point(a2, uC, pC, "C", MONEY)
    _text(a2, uD + 0.2, pD + 0.1, T(f"D：损失 {LD:g}", f"D: loss {LD:g}"), INK, va="bottom", weight="bold")
    _text(a2, uR + 0.2, pR - 0.15, T(f"R：损失 {LR:g}", f"R: loss {LR:g}"), INK, va="top", weight="bold")
    _text(a2, uC - 0.15, pC + 0.45, T(f"C：损失 {LC:g}", f"C: loss {LC:g}"), MONEY, ha="center", va="bottom",
          weight="bold")
    _text(a2, 8.45, pD - E["alpha"] * (8.45 - E["un"]) + 0.3, T("πᵉ = 4", "πᵉ = 4"), PRICE, ha="right", va="bottom",
          weight="bold")
    _text(a2, 8.45, -E["alpha"] * (8.45 - E["un"]) - 0.3, T("πᵉ = 0", "πᵉ = 0"), AMBER, ha="right", va="top",
          weight="bold")
    a2.set_xlim(2.5, 8.5)
    a2.set_ylim(-2, 5.5)
    a2.set_xticks(range(3, 9))
    a2.set_aspect("equal", adjustable="box")
    a2.set_xlabel(T("失业率 u（%）", "unemployment u (%)"))
    a2.set_ylabel(T("通胀 π（%）", "inflation π (%)"))
    _title(a2, T("(b) D 的损失圆最大", "(b) D lies on the largest circle"))
    return fig


@figure("credibility_rogoff")
def credibility_rogoff():
    """ex:credibility-rogoff (sigma = 1): (a) the expected loss eq:credibility-rogoff against chi' on a log axis, chi' = 1
    and the optimum marked, the strict rule (chi' -> infinity) dotted; (b) the change of inflation and of
    unemployment for a supply shock of 1 point, eq:credibility-shock, their limits 0 and 1/alpha dotted."""
    xs = np.geomspace(0.3, 300, 120)
    EL = np.array([C.expected_loss(x) for x in xs])
    x0, L0 = C.optimum()
    rule = C.expected_loss(np.inf)
    one = C.expected_loss(1.0)
    R = np.array([C.responses(x) for x in xs])
    r0, r1 = C.responses(x0), C.responses(1.0)
    assert np.isclose(rule, 8) and np.isclose(one, 20.8) and EL.min() >= L0 - 1e-9
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(FIG_W, 2.7), sharex=True)
    fig.subplots_adjust(left=0.075, right=0.99, top=0.89, bottom=0.16, wspace=0.24)
    for ax in (a1, a2):
        _grid(ax, "y")
        ax.set_xscale("log")
        ax.axvline(1.0, color=MUTED, lw=0.8, ls=(0, (3, 2)), zorder=2)
        ax.axvline(x0, color=MUTED, lw=0.8, ls=(0, (3, 2)), zorder=2)
        ax.set_xlim(0.3, 300)
        ax.xaxis.set_major_locator(mticker.FixedLocator([1, 10, 100]))
        ax.xaxis.set_major_formatter(mticker.FixedFormatter(["1", "10", "100"]))
        ax.xaxis.set_minor_formatter(mticker.NullFormatter())
        ax.set_xlabel(T("行长的通胀权重 χ′（对数刻度）", "the governor's weight χ′ (log scale)"))

    a1.axhline(rule, color=INK, lw=1.0, ls=":", zorder=2)
    a1.plot(xs, EL, color=MONEY, lw=2.0, zorder=4)
    a1.plot([1.0], [one], ls="none", color=MONEY, zorder=6, **DOT)
    a1.plot([x0], [L0], ls="none", color=INK, zorder=6, marker="o", ms=5.4, mec="white", mew=0.7)
    _text(a1, 1.12, one, T(f"与社会相同：{one:.1f}", f"as society: {one:.1f}"), MONEY, weight="bold")
    _text(a1, x0, L0 - 1.3, T(f"最优：χ′ ≈ {x0:.1f}，{L0:.2f}", f"best: χ′ ≈ {x0:.1f}, {L0:.2f}"), INK,
          ha="center", va="top", weight="bold")
    _text(a1, 290, rule + 0.5, T(f"零通胀规则：{rule:g}", f"zero-inflation rule: {rule:g}"), INK, ha="right",
          va="bottom", size=7.6)
    a1.set_ylim(0, 40)
    a1.set_yticks([0, 10, 20, 30, 40])
    a1.set_ylabel(T("社会的期望损失", "expected loss of society"))
    _title(a1, T("(a) 损失在 χ′ 有限处最小", "(a) The loss is least at a finite χ′"))

    lim_u = 1 / C.EX["alpha"]
    a2.axhline(0, color=MUTED, lw=0.8, ls=":", zorder=2)
    a2.axhline(lim_u, color=MUTED, lw=0.8, ls=":", zorder=2)
    a2.plot(xs, R[:, 0], color=PRICE, lw=2.0, zorder=4)
    a2.plot(xs, R[:, 1], color=AMBER, lw=2.0, zorder=4, **DASH)
    a2.plot([1.0, x0], [r1[0], r0[0]], ls="none", color=PRICE, zorder=6, **DOT)
    a2.plot([1.0, x0], [r1[1], r0[1]], ls="none", color=AMBER, zorder=6, **SQUARE)
    _text(a2, 0.33, R[0, 0] - 0.08, T("通胀", "inflation"), PRICE, va="top", weight="bold")
    _text(a2, 0.33, R[0, 1] + 0.1, T("失业", "unemployment"), AMBER, va="bottom", weight="bold")
    _text(a2, x0 * 1.12, r0[0] + 0.02, f"{r0[0]:.2f}", PRICE, va="bottom", size=7.6)
    _text(a2, x0 * 1.12, r0[1] - 0.04, f"{r0[1]:.2f}", AMBER, va="top", size=7.6)
    _text(a2, 290, lim_u - 0.06, T(f"趋于 {lim_u:g}", f"tends to {lim_u:g}"), AMBER, ha="right", va="top", size=7.6)
    _text(a2, 290, 0.06, T("趋于 0", "tends to 0"), PRICE, ha="right", va="bottom", size=7.6)
    a2.set_ylim(-0.1, 2.2)
    a2.set_yticks([0, 0.5, 1, 1.5, 2])
    a2.set_ylabel(T("每 1 个百分点冲击的变化", "change per point of shock"))
    _title(a2, T("(b) 越保守，失业承担越多", "(b) More conservative: unemployment moves more"))
    return fig


@figure("credibility_volcker")
def credibility_volcker():
    """ERP 2000: (a) the change of the CPI (annual average, B-62) and unemployment (B-40), 1977-1985; (b) the federal
    funds rate and the yield of ten-year Treasuries (B-71). The 1983 inflation and the 1984 yield are marked."""
    V = C.erp()
    yrs = V.index.values
    assert list(yrs) == list(range(1977, 1986))
    assert V.loc[1983, "cpi_year_pct"] == 3.2 and V.loc[1984, "tsy10_pct"] > 12
    assert (V.loc[1983:1985, "tsy10_pct"] > V.loc[1983:1985, "fedfunds_pct"]).all()
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(FIG_W, 2.7), sharex=True, sharey=True)
    fig.subplots_adjust(left=0.07, right=0.99, top=0.89, bottom=0.12, wspace=0.12)
    for ax in (a1, a2):
        _grid(ax, "y")
        ax.set_xlim(1976.6, 1985.4)
        ax.set_xticks(range(1977, 1986, 2))
        ax.set_ylim(0, 18)
        ax.set_yticks(range(0, 19, 3))
    a1.plot(yrs, V["cpi_year_pct"], color=PRICE, lw=2.0, zorder=4, **DOT)
    a1.plot(yrs, V["unemp_pct"], color=AMBER, lw=2.0, zorder=4, **SQUARE, **DASH)
    _text(a1, 1980, V.loc[1980, "cpi_year_pct"] + 0.5, f"{V.loc[1980, 'cpi_year_pct']:.1f}", PRICE, ha="center",
          va="bottom", weight="bold")
    _text(a1, 1983, V.loc[1983, "cpi_year_pct"] - 0.6, f"{V.loc[1983, 'cpi_year_pct']:.1f}", PRICE, ha="center",
          va="top", weight="bold")
    _text(a1, 1982, V.loc[1982, "unemp_pct"] + 0.6, f"{V.loc[1982, 'unemp_pct']:.1f}", AMBER, ha="center",
          va="bottom", weight="bold")
    _text(a1, 1977.0, 9.0, T("消费物价涨幅", "CPI inflation"), PRICE, weight="bold")
    _text(a1, 1985.2, 9.0, T("失业率", "unemployment"), AMBER, ha="right", weight="bold")
    a1.set_ylabel("%")
    _title(a1, T("(a) 通胀降下来，失业升上去", "(a) Inflation down, unemployment up"))
    a2.plot(yrs, V["fedfunds_pct"], color=MONEY, lw=2.0, zorder=4, **DOT)
    a2.plot(yrs, V["tsy10_pct"], color=AMBER, lw=2.0, zorder=4, **SQUARE, **DASH)
    _text(a2, 1981, V.loc[1981, "fedfunds_pct"] + 0.5, f"{V.loc[1981, 'fedfunds_pct']:.1f}", MONEY, ha="center",
          va="bottom", weight="bold")
    _text(a2, 1984, V.loc[1984, "tsy10_pct"] + 0.6, f"{V.loc[1984, 'tsy10_pct']:.1f}", AMBER, ha="center",
          va="bottom", weight="bold")
    _text(a2, 1977.0, 3.2, T("联邦基金利率", "federal funds rate"), MONEY, weight="bold")
    _text(a2, 1985.2, 6.0, T("十年期国债收益率", "ten-year Treasury yield"), AMBER, ha="right", weight="bold")
    _title(a2, T("(b) 长期利率迟迟不降", "(b) Long rates stay up"))
    return fig


@figure("credibility_wdi")
def credibility_wdi():
    """World Development Indicators, FP.CPI.TOTL.ZG, 1960-1995: (a) West Germany and the United States; (b) New Zealand,
    the first Policy Targets Agreement (1990) marked, the band of 0-2 per cent from 1993 (the deferred date)."""
    W = C.wdi()
    yrs = W.index.values
    lower = int((W["DEU"] < W["USA"]).sum())
    assert lower > len(W) / 2 and not (0 <= W.loc[1995, "NZL"] <= 2) and (W.loc[1993:1994, "NZL"].between(0, 2)).all()
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(FIG_W, 2.7), sharey=True)
    fig.subplots_adjust(left=0.07, right=0.99, top=0.89, bottom=0.12, wspace=0.10)
    for ax in (a1, a2):
        _grid(ax, "y")
        ax.axhline(0, color=MUTED, lw=0.7, zorder=2)
        ax.set_xlim(1959, 1996.5)
        ax.set_xticks(range(1960, 1996, 10))
        ax.set_ylim(-1, 18)
        ax.set_yticks(range(0, 19, 3))
    a1.plot(yrs, W["DEU"], color=PRICE, lw=2.0, zorder=4)
    a1.plot(yrs, W["USA"], color=AMBER, lw=2.0, zorder=3, **DASH)
    _text(a1, 1981.2, W.loc[1980, "USA"] + 0.4, T("美国", "United States"), AMBER, va="bottom", weight="bold")
    _text(a1, 1984, 6.6, T("联邦德国", "West Germany"), PRICE, ha="left", weight="bold")
    _text(a1, 1960.5, 16.5, T(f"36 年里 {lower} 年低于美国", f"lower in {lower} of 36 years"), PRICE, va="top",
          size=7.6)
    a1.set_ylabel("%")
    _title(a1, T("(a) 联邦德国多数年份更低", "(a) West Germany lower in most years"))
    a2.fill_between([1993, 1996.5], 0, 2, color=tint(OUTPUT, 0.28), lw=0, zorder=1)
    a2.axvline(1990, color=MUTED, lw=0.8, ls=(0, (3, 2)), zorder=2)
    a2.plot(yrs, W["NZL"], color=PRICE, lw=2.0, zorder=4)
    a2.plot([1995], [W.loc[1995, "NZL"]], ls="none", color=PRICE, zorder=6, **DOT)
    _text(a2, 1990.5, 17.5, T("1990 年\n第一份\n协议", "1990:\nfirst\nPTA"), MUTED, ha="left", va="top", size=7.6)
    _text(a2, 1992.8, 2.5, T("0—2%", "0–2%"), OUTPUT, ha="right", va="bottom", weight="bold", size=7.6)
    _text(a2, 1995.2, W.loc[1995, "NZL"] + 0.6, f"{W.loc[1995, 'NZL']:.1f}", PRICE, ha="center", va="bottom",
          size=7.6)
    _text(a2, 1975.5, W.loc[1980, "NZL"] + 0.3, T("新西兰", "New Zealand"), PRICE, ha="right", weight="bold")
    _title(a2, T("(b) 新西兰：签协议后降进目标区间", "(b) New Zealand: into the band after 1990"))
    return fig
