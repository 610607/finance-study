"""Figures for Chapter 56 (内生增长).

Style as in fig_ch55.py (docs/STYLE.md §7): bold "(a) …" titles that state the point, direct labels in the colour of
their series, no legends. Growth rates and the level of knowledge are real activity, so the first series of
endo_romer and endo_jones is OUTPUT (the colour semantics of style.py), as are the TFP bars of endo_ideas; the
effective researchers of endo_ideas stay INK. The second series of a panel is AMBER, dashed (4, 2), with squares:
Romer's planner in endo_romer, the fully endogenous case in endo_jones and research productivity in endo_ideas.
All numbers come from checks/check_ch56.py: Romer's (13) and (14) (romer_curve()), Jones's growth rate of knowledge
after the share of researchers doubles, integrated with SciPy's solve_ivp (jones_path()), and the book's measures of
research on the BEA's and Fernald's data (ideas_annual(), ideas_decades()).
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "checks"))
import check_ch56 as C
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


def _pct(v: float, d: int = 1) -> str:
    return f"{100 * v:.{d}f}%"


@figure("endo_romer")
def endo_romer():
    """Romer (1990): the equilibrium growth rate (13) and the planner's (14) against ξH, 0 where negative; the
    example's economy (ξH = 0.12) and two such economies integrated (ξH = 0.24)."""
    c = C.romer_curve()
    fig, ax = plt.subplots(figsize=(FIG_W, 2.9))
    fig.subplots_adjust(left=0.09, right=0.97, top=0.88, bottom=0.15)
    _grid(ax)
    x = c["xiH"].to_numpy()
    ax.plot(x, 100 * c["g"], color=OUTPUT, lw=1.9, zorder=4)
    ax.plot(x, 100 * c["sp"], lw=1.9, zorder=4, **{k: v for k, v in SECOND.items() if k != "marker"})
    pts = (C.R_XIH, 2 * C.R_XIH)
    for xx, word, side in zip(pts, (T("例子", "example"), T("一体化以后", "integrated")), (1, -1)):
        ax.axvline(xx, color=MUTED, lw=0.8, dashes=(1, 2), zorder=2)
        _text(ax, xx + side * 0.003, 21.0, word, MUTED, ha="left" if side > 0 else "right", weight="normal", size=7.6)
        g, sp = C.romer_g(xx), C.romer_sp(xx)
        ax.plot([xx], [100 * g], color=OUTPUT, marker="o", ms=4.6, mec="white", mew=0.5, ls="none", zorder=6)
        ax.plot([xx], [100 * sp], color=AMBER, marker="s", ms=4.4, mec="white", mew=0.5, ls="none", zorder=6)
        _text(ax, xx - 0.004, 100 * g + 0.5, _pct(g), OUTPUT, ha="right", va="bottom", size=7.6)
        _text(ax, xx - 0.004, 100 * sp + 0.6, _pct(sp), AMBER, ha="right", va="bottom", size=7.6)
    _text(ax, 0.205, 100 * C.romer_g(0.205) - 1.6, T("均衡，式 (13)", "equilibrium, (13)"), OUTPUT, va="top")
    _text(ax, 0.160, 100 * C.romer_sp(0.160) + 1.2, T("计划者，式 (14)", "planner, (14)"), AMBER, ha="right",
          va="bottom")
    lr = C.Lam() * C.R_RHO
    ax.plot([lr], [0], color=OUTPUT, marker="o", ms=4.0, mec="white", mew=0.5, ls="none", zorder=6, clip_on=False)
    note = ax.annotate(T("均衡从这里开始增长", "equilibrium growth starts here"), xy=(lr, 0.15), xytext=(0.135, 0.8),
                       fontsize=7.6, color=OUTPUT, ha="left", va="center",
                       arrowprops=dict(arrowstyle="-", color=OUTPUT, lw=0.7, shrinkA=1, shrinkB=2), zorder=8)
    halo(note, 2.0)
    ax.set_xlim(0, 0.25)
    ax.set_ylim(0, 23)
    ax.set_xlabel(T("$\\xi H$：全部人力资本做研究时知识的增长率", "$\\xi H$: growth of knowledge if all human capital "
                    "did research"))
    ax.set_ylabel(T("增长率（%）", "growth rate (%)"))
    _title(ax, T("计划者的增长率总比均衡高，人力资本太少时均衡没有增长",
                 "The planner always grows faster; with too little human capital there is no growth"))
    assert C.romer_g(lr) == 0 or abs(C.romer_g(lr)) < 1e-12
    return fig


@figure("endo_jones")
def endo_jones():
    """The share of researchers doubles in year 0: (a) the growth rate of knowledge, (b) the level of knowledge relative
    to the old path (log scale), semi-endogenous (λ = 1, φ = 0.5, n = 1 %) and fully endogenous (φ = 1, n = 0); both
    grew at 2 % before."""
    T_END = 300
    semi, g = C.jones_path()
    full, _ = C.jones_path(phi=1.0, n=0.0, g0=C.FULL_G0)
    t = np.linspace(0, T_END, 601)
    every = 50
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(FIG_W, 2.9))
    fig.subplots_adjust(left=0.085, right=0.975, top=0.88, bottom=0.15, wspace=0.28)

    _grid(a1)
    a1.plot(np.r_[-30, 0], [100 * g] * 2, color=MUTED, lw=1.4, zorder=3)
    a1.plot(t, 100 * semi(t)[0], color=OUTPUT, lw=1.9, marker="o", ms=3.4, mec="white", mew=0.4, markevery=every,
            zorder=4)
    a1.plot(t, 100 * full(t)[0], lw=1.9, ms=3.4, mec="white", mew=0.4, markevery=every, zorder=4, **SECOND)
    a1.axhline(100 * g, color=MUTED, lw=0.8, dashes=(1, 2), zorder=2)
    _text(a1, 150, 100 * semi(150)[0] + 0.12, T("半内生", "semi-endogenous"), OUTPUT, va="bottom")
    _text(a1, 150, 100 * full(150)[0] - 0.12, T("完全内生", "fully endogenous"), AMBER, va="top")
    hl = C.jones_halflife()
    a1.plot([hl], [100 * semi(hl)[0]], color=OUTPUT, marker="o", ms=4.6, mec="white", mew=0.5, zorder=6)
    _text(a1, hl + 8, 100 * semi(hl)[0] + 0.05, T(f"{hl:.1f} 年后\n高出的部分减半", f"half the excess\ngone after {hl:.1f} years"),
          OUTPUT, weight="normal", size=7.6, va="bottom")
    _text(a1, 300, 100 * g - 0.12, T("原来的 2%", "old rate 2%"), MUTED, ha="right", va="top", weight="normal",
          size=7.6)
    a1.set_xlim(-30, T_END)
    a1.set_ylim(1.5, 4.5)
    a1.set_xlabel(T("年", "years"))
    a1.set_ylabel(T("知识的增长率（%）", "growth of knowledge (%)"))
    _title(a1, T("(a) 半内生：增长率回到 2%", "(a) Semi-endogenous: growth returns to 2%"))

    _grid(a2)
    lv_semi = np.exp(semi(t)[1])
    lv_full = np.exp(full(t)[1])
    a2.plot(t, lv_semi, color=OUTPUT, lw=1.9, marker="o", ms=3.4, mec="white", mew=0.4, markevery=every, zorder=4)
    a2.plot(t, lv_full, lw=1.9, ms=3.4, mec="white", mew=0.4, markevery=every, zorder=4, **SECOND)
    limit = 2 ** (C.J_LAMBDA / (1 - C.J_PHI))
    a2.axhline(limit, color=MUTED, lw=0.8, dashes=(1, 2), zorder=2)
    a2.set_yscale("log")
    a2.set_xlim(0, T_END)
    a2.set_ylim(0.8, 600)
    a2.set_yticks([1, 4, 10, 100])
    a2.set_yticklabels(["1", "4", "10", "100"])
    a2.minorticks_off()
    _text(a2, 160, limit * 1.25, T(f"半内生趋于 {limit:.0f} 倍", f"semi-endogenous: toward {limit:.0f}×"), OUTPUT,
          va="bottom")
    _text(a2, 190, 85, T("完全内生\n没有上限", "fully endogenous:\nno limit"), AMBER, ha="right")
    a2.set_xlabel(T("年", "years"))
    a2.set_ylabel(T("相对原路径的倍数", "relative to the old path"))
    _title(a2, T("(b) 水平：一个是 4 倍，一个无界", "(b) Level: 4 times, or without bound"))
    assert abs(lv_full[-1] - math.exp(C.FULL_G0 * T_END)) / lv_full[-1] < 1e-6 and lv_semi[-1] < limit
    return fig


@figure("endo_ideas")
def endo_ideas():
    """US research and TFP, 1950-2019: (a) effective researchers (R&D / nominal GDP per person, millions), (b) TFP
    growth (decade means, bars) and research productivity (1950s = 1, log scale)."""
    a, d = C.ideas_annual(), C.ideas_decades()
    a = a.loc[C.DEC0:C.DEC1]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(FIG_W, 2.9))
    fig.subplots_adjust(left=0.075, right=0.92, top=0.88, bottom=0.13, wspace=0.34)

    _grid(a1)
    a1.plot(a.index, a["eff"], color=INK, lw=1.9, zorder=4)
    for dec in (1950, 2010):
        v = d.loc[dec, "eff"]
        a1.plot([dec, dec + 9], [v, v], color=MUTED, lw=1.2, zorder=3)
    _text(a1, 1961, d.loc[1950, "eff"], T(f"1950 年代平均 {d.loc[1950, 'eff']:.2f}",
                                          f"1950s mean {d.loc[1950, 'eff']:.2f}"), MUTED, weight="normal", size=7.6)
    _text(a1, 2009, d.loc[2010, "eff"] + 0.35, T(f"2010 年代平均 {d.loc[2010, 'eff']:.2f}",
                                                 f"2010s mean {d.loc[2010, 'eff']:.2f}"), MUTED, ha="right",
          weight="normal", size=7.6, va="bottom")
    a1.set_xlim(1948, 2021)
    a1.set_ylim(0, 11)
    a1.set_xticks(range(1950, 2021, 10))
    a1.set_xticklabels([f"{y}" if y % 20 == 10 or y == 1950 else "" for y in range(1950, 2021, 10)])
    a1.set_ylabel(T("百万人", "millions"))
    _title(a1, T(f"(a) 有效研究人员增加到 {d.loc[2010, 'eff'] / d.loc[1950, 'eff']:.1f} 倍",
                 f"(a) Effective researchers up {d.loc[2010, 'eff'] / d.loc[1950, 'eff']:.1f} times"))

    _grid(a2, axis="y")
    x = d.index + 5
    a2.bar(x, d["tfp"], width=7, color=OUTPUT, alpha=0.75, zorder=3)
    for xx, v in zip(x, d["tfp"]):
        _text(a2, xx, v + 0.05, f"{v:.1f}", OUTPUT, ha="center", va="bottom", size=7.6)
    a2.set_ylim(0, 4.0)
    a2.set_ylabel(T("全要素生产率增长（%）", "TFP growth (%)"), color=OUTPUT)
    a2.set_xlim(1950, 2020)
    a2.set_xticks(x)
    a2.set_xticklabels([T(f"{y % 100:02d}", f"{y % 100:02d}s") for y in d.index])
    a2.set_xlabel(T("年代", "decade"))
    b2 = a2.twinx()
    b2.plot(x, d["prod"], lw=1.9, ms=4.0, mec="white", mew=0.5, zorder=5, **SECOND)
    b2.set_yscale("log")
    b2.set_ylim(0.03, 1.3)
    b2.set_yticks([0.1, 0.2, 0.5, 1])
    b2.set_yticklabels(["0.1", "0.2", "0.5", "1"])
    b2.minorticks_off()
    b2.spines[["top"]].set_visible(False)
    b2.set_ylabel(T("研究生产率（1950 年代 = 1）", "research productivity (1950s = 1)"), color=AMBER)
    _text(b2, x[-1], d["prod"].iloc[-1] * 1.2, f"{d['prod'].iloc[-1]:.2f}", AMBER, ha="center", va="bottom", size=7.6)
    _text(b2, x[2] + 1.5, d["prod"].iloc[2] * 1.15, T("研究生产率", "research\nproductivity"), AMBER, va="bottom")
    _title(a2, T("(b) 增长没有加快，研究生产率下降", "(b) Growth did not speed up; research productivity fell"))
    assert d["tfp"].iloc[-1] < d["tfp"].iloc[0] and d["prod"].iloc[-1] < 0.1
    return fig
