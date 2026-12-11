"""Figures for Chapter 48 (理性预期与卢卡斯批判).

Style as in fig_ch47.py (docs/STYLE.md §7): bold "(a) …" titles that state the point, direct labels in the colour of
their series, no legends. The teaching examples use MONEY for the first series and AMBER (dashed, squares) for the
second; Lucas's estimates are OUTPUT with the two volatile price countries in PRICE, the teaching curve AMBER dashed;
reference lines MUTED. All numbers come from checks/check_ch48.py: the cobweb of ex:ratex-cobweb (cobweb(), EX), the
fixed point of eq:ratex-psi (psi(), PSI), Lucas's Tables 1 and 2 (lucas73()) and the simulation of eq:ratex-lucas76
(simulation(), SIM). The Chinese names of the countries are the book's translation.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "checks"))
import check_ch48 as C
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


def _num(v, fmt="{:.2f}"):
    return fmt.format(v).replace("-", "−")


# ---------------------------------------------------------------------------------------------------
@figure("ratex_cobweb")
def ratex_cobweb():
    """ex:ratex-cobweb: prices of periods 0-8 after a bad harvest in period 1 (u_1 = -1, a = 1, c = 0.8), with the last
    price as the expectation (naive) and with rational expectations."""
    N = 8
    P, R = C.cobweb(N), C.cobweb(N, rational=True)
    t = np.arange(N + 1)
    fig, ax = plt.subplots(figsize=(FIG_W, 2.5))
    fig.subplots_adjust(left=0.095, right=0.985, top=0.89, bottom=0.17)
    _grid(ax, "y")
    ax.axhline(0, color=MUTED, lw=0.8, zorder=2)
    ax.axvline(1, color=MUTED, lw=0.8, ls=(0, (3, 2)), zorder=2)
    ax.plot(t, P, color=MONEY, lw=2.0, zorder=4, **DOT)
    ax.plot(t, R, color=AMBER, lw=2.0, zorder=3, **SQUARE, **DASH)
    assert np.isclose(P[1], 1) and np.isclose(P[2], -0.8) and np.allclose(R[2:], 0)
    for k in (1, 2, 3, 4):
        _text(ax, k + 0.12, P[k] + (0.09 if P[k] > 0 else -0.09), _num(P[k], "{:.3g}"), MONEY, weight="bold",
              va="bottom" if P[k] > 0 else "top", size=7.6)
    _text(ax, 1.1, -0.95, T("第 1 期歉收", "bad harvest in period 1"), MUTED, size=7.6)
    _text(ax, 8.0, 0.92, T("按上一期的价格预期：一高一低，逐期收敛", "last price as the forecast: up, down, converging"),
          MONEY, ha="right", weight="bold")
    _text(ax, 8.0, -0.64, T("理性预期：第 2 期回到均衡", "rational: back in period 2"), AMBER, ha="right", weight="bold")
    ax.set_xlim(-0.3, N + 0.3)
    ax.set_xticks(range(0, N + 1))
    ax.set_xlabel(T("期", "period"))
    ax.set_ylim(-1.05, 1.25)
    ax.set_yticks([-1, -0.5, 0, 0.5, 1])
    ax.set_ylabel(T("价格（偏离均衡）", "price (from equilibrium)"))
    _title(ax, T("按上一期的价格下注，每期都猜错", "Forecasting with the last price is wrong every period"))
    return fig


@figure("ratex_lucas73")
def ratex_lucas73():
    """Lucas (1973): the estimate of pi (the book's psi) with one standard error against the variance of the growth of
    nominal GNP, eighteen countries, log x axis; the curve of eq:ratex-psi with gamma = 5, tau^2 = 0.0001."""
    D = C.lucas73()
    vol = D.index.isin(C.VOLATILE)
    fig, ax = plt.subplots(figsize=(FIG_W, 2.9))
    fig.subplots_adjust(left=0.085, right=0.985, top=0.90, bottom=0.16)
    _grid(ax)
    ax.set_xscale("log")
    xs = np.geomspace(1e-4, 0.06, 80)
    ax.plot(xs, [C.psi(x) for x in xs], color=AMBER, lw=1.6, zorder=3, **DASH)
    for mask_, col in ((~vol, OUTPUT), (vol, PRICE)):
        d = D[mask_]
        ax.errorbar(d["var_dx"], d["pi"], yerr=d["pi_se"], fmt="none", ecolor=col, elinewidth=0.9, alpha=0.6,
                    zorder=3)
        ax.plot(d["var_dx"], d["pi"], ls="none", color=col, zorder=5, **DOT)
    names = {"United States": T("美国", "United States"), "Argentina": T("阿根廷", "Argentina"),
             "Paraguay": T("巴拉圭", "Paraguay"), "United Kingdom": T("英国", "United Kingdom"),
             "Sweden": T("瑞典", "Sweden"), "Honduras": T("洪都拉斯", "Honduras")}
    place = {"United States": (1.08, 0.03, "left"), "Argentina": (0.92, -0.03, "right"),
             "Paraguay": (0.92, 0.06, "right"), "United Kingdom": (1.1, 0.0, "left"), "Sweden": (1.1, -0.03, "left"),
             "Honduras": (1.08, 0.04, "left")}
    for c, (fx, dy, ha) in place.items():
        _text(ax, D.loc[c, "var_dx"] * fx, D.loc[c, "pi"] + dy, names[c], PRICE if c in C.VOLATILE else INK, ha=ha,
              size=7.4)
    _text(ax, 0.0024, 0.47, T("理论值：γ = 5，τ² = 0.0001", "model: γ = 5, τ² = 0.0001"), AMBER, ha="left",
          weight="bold", size=7.4)
    _text(ax, 1.15e-4, 1.06, T("16 个物价稳定的国家", "16 stable price countries"), OUTPUT, weight="bold", va="top")
    _text(ax, 0.058, 0.30, T("两个物价\n波动大的国家", "the two volatile\nprice countries"), PRICE, ha="right",
          weight="bold", va="bottom")
    ax.set_xlim(1e-4, 0.06)
    ax.set_ylim(-0.12, 1.1)
    ax.xaxis.set_major_locator(mticker.FixedLocator([1e-4, 1e-3, 1e-2]))
    ax.xaxis.set_major_formatter(mticker.FixedFormatter(["0.0001", "0.001", "0.01"]))
    ax.set_xlabel(T("名义 GNP 增长的方差（对数刻度）", "variance of nominal GNP growth (log scale)"))
    ax.set_ylabel(T("ψ 的估计值", "estimate of ψ"))
    _title(ax, T("需求越不稳，名义需求落在产出上的比例越小", "The less stable demand, the smaller the share on output"))
    return fig


@figure("ratex_critique")
def ratex_critique():
    """The simulation of eq:ratex-lucas76: output gap against inflation, 30 years at mean inflation 2 (dots) and 30 at
    8 (squares); the OLS line of the first 30 years, solid over their range and dashed beyond."""
    S, sim = C.SIM, C.simulation()
    n = S["n"]
    pi, y = sim["pi"], sim["y"]
    fig, ax = plt.subplots(figsize=(FIG_W, 2.9))
    fig.subplots_adjust(left=0.085, right=0.985, top=0.90, bottom=0.16)
    _grid(ax)
    ax.axhline(0, color=MUTED, lw=0.8, zorder=2)
    ax.plot(pi[:n], y[:n], ls="none", color=MONEY, zorder=5, **DOT)
    ax.plot(pi[n:], y[n:], ls="none", color=AMBER, zorder=5, **SQUARE)
    lo, hi = pi[:n].min(), pi[:n].max()
    xs_in, xs_out = np.array([lo, hi]), np.array([hi, 12.0])
    ax.plot(xs_in, sim["a"] + sim["b"] * xs_in, color=INK, lw=1.5, zorder=4)
    ax.plot(xs_out, sim["a"] + sim["b"] * xs_out, color=INK, lw=1.2, zorder=4, **DASH)
    p8 = S["pibar"][1]
    ax.plot([p8], [sim["predicted"]], ls="none", marker="D", ms=5, color=INK, mec="white", mew=0.6, zorder=6)
    ax.plot([p8], [sim["actual"]], ls="none", marker="D", ms=5, color=AMBER, mec="white", mew=0.6, zorder=6)
    _text(ax, p8 - 0.25, sim["predicted"] + 0.15, T(f"外推：{sim['predicted']:.1f}", f"extrapolated: {sim['predicted']:.1f}"),
          INK, ha="right", va="bottom", weight="bold")
    _text(ax, p8 + 0.25, -1.3, T(f"后 30 年的平均：{sim['actual']:.1f}", f"mean of the last 30: {sim['actual']:.1f}"),
          AMBER, va="top", weight="bold")
    ax.plot([p8, p8], [sim["actual"] - 0.12, -1.25], color=AMBER, lw=0.8, zorder=3)
    _text(ax, lo - 0.2, 2.3, T("前 30 年（平均通胀 2%）", "first 30 years (mean 2%)"), MONEY, weight="bold")
    _text(ax, 12.2, -2.2, T("后 30 年（平均通胀 8%）", "last 30 years (mean 8%)"), AMBER, ha="right", weight="bold")
    _text(ax, -2.7, 1.3, T(f"前 30 年的回归：y = {_num(sim['a'])} + {sim['b']:.2f} π",
                           f"fit, first 30 years: y = {_num(sim['a'])} + {sim['b']:.2f} π"), INK, size=7.4)
    assert pi.min() > -3 and pi.max() < 13 and np.abs(y).max() < 3.4
    ax.set_xlim(-3, 13)
    ax.set_ylim(-3.4, 4.6)
    ax.set_xlabel(T("通胀（%）", "inflation (%)"))
    ax.set_ylabel(T("产出缺口（%）", "output gap (%)"))
    _title(ax, T("样本期里稳定的交替，政策一变就不见了", "A stable trade-off in the sample, gone when policy changes"))
    return fig
