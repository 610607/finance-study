"""Figures for Chapter 53 (实际经济周期).

Style as in fig_ch52.py (docs/STYLE.md §7): bold "(a) …" titles that state the point, direct labels in the colour of
their series, no legends. Output is OUTPUT throughout; hours AMBER, investment PRICE, consumption MONEY, capital FISCAL
and technology MUTED (dashed). No recessions are shaded (the chapter uses no dating of recessions).
All numbers come from checks/check_ch53.py: the BEA's quarterly series, Fernald's hours and statsmodels' HP filter
(cycles()), the model solved with linearsolve (irf()), Fernald's quarterly TFP (tfp()).
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "checks"))
import check_ch53 as C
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

DASH = dict(dashes=(4, 2))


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


def _years(index) -> np.ndarray:
    """The middle of each quarter, in years."""
    return np.array([d.year + (d.month - 1) / 12 + 1.5 / 12 for d in index])


@figure("rbc_cycles")
def rbc_cycles():
    """The cyclical components (per cent) of the logs of US quarterly series, 1954Q1-2019Q4, HP filter λ = 1600:
    (a) real GDP and hours of the nonfarm business sector; (b) real gross private domestic investment and real
    personal consumption expenditures."""
    c = C.cycles(*C.FULL)
    x = _years(c.index)
    assert c["h"].std(ddof=0) > c["y"].std(ddof=0) and c["c"].std(ddof=0) < c["y"].std(ddof=0) < c["i"].std(ddof=0)
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(FIG_W, 4.3), sharex=True)
    fig.subplots_adjust(left=0.085, right=0.965, top=0.94, bottom=0.07, hspace=0.32)

    _grid(a1, "y")
    a1.axhline(0, color=MUTED, lw=0.7, zorder=2)
    a1.plot(x, c["h"], color=AMBER, lw=1.2, zorder=3)
    a1.plot(x, c["y"], color=OUTPUT, lw=1.6, zorder=4)
    _text(a1, 1956.5, 4.6, T("工时", "hours"), AMBER)
    _text(a1, 1964.5, 3.5, T("实际 GDP", "real GDP"), OUTPUT)
    a1.set_ylim(-6, 5.5)
    a1.set_ylabel("%")
    _title(a1, T("(a) 工时与产出一起起落，波动还大一些", "(a) Hours move with output, and a little more"))

    _grid(a2, "y")
    a2.axhline(0, color=MUTED, lw=0.7, zorder=2)
    a2.plot(x, c["i"], color=PRICE, lw=1.2, zorder=3)
    a2.plot(x, c["c"], color=MONEY, lw=1.6, zorder=4)
    _text(a2, 1955.5, 16.0, T("私人国内总投资", "investment"), PRICE)
    _text(a2, 1992.5, -7.5, T("全部个人消费", "consumption"), MONEY)
    a2.set_ylim(-25, 18)
    a2.set_xlim(1954, 2020)
    a2.set_xticks(range(1955, 2021, 5))
    a2.set_ylabel("%")
    _title(a2, T("(b) 投资的波动远大于产出，消费小于产出", "(b) Investment swings far more than output, consumption less"))
    return fig


@figure("rbc_irf")
def rbc_irf():
    """The model's responses to technology 1 % above its mean (per cent deviations from the steady state, by quarter):
    (a) output, hours, consumption and capital; (b) investment and technology."""
    ir = C.irf()
    q = np.arange(len(ir)) - 1                       # quarter 0 is the quarter of the shock
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(FIG_W, 2.8))
    fig.subplots_adjust(left=0.105, right=0.985, top=0.89, bottom=0.15, wspace=0.28)

    _grid(a1)
    a1.axhline(0, color=MUTED, lw=0.7, zorder=2)
    for k, color in (("y", OUTPUT), ("l", AMBER), ("c", MONEY), ("k", FISCAL)):
        a1.plot(q, ir[k], color=color, lw=1.8 if k == "y" else 1.5, zorder=4)
    a1.plot(q, ir["z"], color=MUTED, lw=1.1, zorder=3, **DASH)
    kq, cq = int(ir["k"].idxmax()) - 1, int(ir["c"].idxmax()) - 1
    assert (kq, cq) == (17, 12)
    _text(a1, 1.5, ir["y"][1] + 0.02, T("产出", "output"), OUTPUT, va="bottom")
    _text(a1, 9.0, ir["l"][10] - 0.1, T("工时", "hours"), AMBER, va="top")
    _text(a1, 24, ir["c"][25] + 0.06, T("消费", "consumption"), MONEY, va="bottom")
    _text(a1, 30, ir["k"][31] + 0.06, T("资本", "capital"), FISCAL, va="bottom")
    _text(a1, 30, ir["z"][31] - 0.06, T("技术", "technology"), MUTED, va="top", weight="normal")
    a1.set_xlim(-1, 40)
    a1.set_xticks(range(0, 41, 8))
    a1.set_ylim(-0.25, 1.75)
    a1.set_xlabel(T("季度", "quarters"))
    a1.set_ylabel("%")
    _title(a1, T("(a) 产出先跳后落，资本与消费慢慢上升", "(a) Output jumps, capital and consumption build up"))

    _grid(a2)
    a2.axhline(0, color=MUTED, lw=0.7, zorder=2)
    a2.plot(q, ir["i"], color=PRICE, lw=1.8, zorder=4)
    a2.plot(q, ir["z"], color=MUTED, lw=1.1, zorder=3, **DASH)
    _text(a2, 2.0, ir["i"][1] - 0.1, T("投资", "investment"), PRICE, va="center")
    _text(a2, 30, ir["z"][31] + 0.3, T("技术", "technology"), MUTED, va="bottom", weight="normal")
    a2.set_xlim(-1, 40)
    a2.set_xticks(range(0, 41, 8))
    a2.set_ylim(-1.2, 5.8)
    a2.set_xlabel(T("季度", "quarters"))
    a2.set_ylabel("%")
    _title(a2, T("(b) 投资的反应最大", "(b) Investment responds most"))
    return fig


@figure("rbc_tfp")
def rbc_tfp():
    """Fernald's quarterly series, 1954:Q1-2019:Q4 (annual rates, per cent): (a) TFP growth against output growth;
    (b) utilization-adjusted TFP growth against output growth; one point a quarter."""
    d = C.tfp()
    r1, r2 = d["dtfp"].corr(d["dY"]), d["dtfp_util"].corr(d["dY"])
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(FIG_W, 2.9), sharey=True)
    fig.subplots_adjust(left=0.085, right=0.985, top=0.89, bottom=0.15, wspace=0.10)
    lim = (-14, 18)
    for ax, col, color, title, r in (
            (a1, "dtfp", PRICE, T("(a) 未经调整：同产出一起起落", "(a) Unadjusted: moves with output"), r1),
            (a2, "dtfp_util", MONEY, T("(b) 扣除利用率：几乎不相关", "(b) Utilization-adjusted: barely related"), r2)):
        _grid(ax)
        ax.axhline(0, color=MUTED, lw=0.7, zorder=2)
        ax.axvline(0, color=MUTED, lw=0.7, zorder=2)
        ax.plot(d["dY"], d[col], ls="none", marker="o", ms=3.0, mfc=color, mec="white", mew=0.3, alpha=0.75,
                zorder=4)
        _text(ax, lim[0] + 1.5, lim[1] - 2.0, T(f"相关系数 {r:.2f}", f"correlation {r:.2f}"), color, va="top")
        ax.set_xlim(*lim)
        ax.set_ylim(*lim)
        ax.set_xlabel(T("产出增长（年率，%）", "output growth (annual rate, %)"))
        _title(ax, title)
    a1.set_ylabel(T("全要素生产率增长（年率，%）", "TFP growth (annual rate, %)"))
    assert round(r1, 2) == 0.84 and round(r2, 2) == 0.11
    assert d[["dY", "dtfp", "dtfp_util"]].abs().max().max() < 18
    return fig
