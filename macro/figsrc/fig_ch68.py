"""Figures for Chapter 68 (财政乘数与紧缩之争).

Style as in fig_ch67.py (docs/STYLE.md §7): bold titles that state the point, direct labels in the colour of their
series, no legends. The first series of a panel is ACCENT; the second is AMBER, dashed (4, 2) with squares, or, for
bars, AMBER with hatching. Reference lines (the 1.05 of the Taylor rule, zero, 100) are MUTED and dotted.
All numbers come from checks/check_ch68.py: zlb_panel() (Christiano, Eichenbaum and Rebelo's equation (3.8) with
their baseline parameters), critical_panel() (Boussard, de Castro and Salto's Table 3, 2011), growth_panel()
(Herndon, Ash and Pollin's data, snapshot multipliers_hap) and greece_panel() (AMECO and the European Commission's
programme table, snapshots multipliers_ameco and multipliers_facts). Every title is asserted against the numbers it
describes.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "checks"))
import check_ch68 as C
from style import ACCENT, AMBER, FIG_W, LIGHT, MUTED, T, clean_axes, figure, halo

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


def _num(v: float, fmt: str = ".1f") -> str:
    """A number with a true minus sign."""
    return format(v, fmt).replace("-", "\u2212")


@figure("mult_zlb")
def mult_zlb():
    """(a) The government-spending multiplier of the simple model against p, the probability that the zero lower
    bound lasts another period, with the 1.05 of the Taylor rule (dotted) and the baseline p = 0.8. (b) The change of
    the debt ratio in the year of a cut of 1 per cent of GDP, against the multiplier: Greece (ACCENT) and Germany
    (AMBER dashed with squares), with zero (dotted) and the critical multipliers."""
    z, c = C.zlb_panel(), C.critical_panel()
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(FIG_W, 4.62), gridspec_kw=dict(hspace=0.45))
    fig.subplots_adjust(left=0.10, right=0.86, top=0.94, bottom=0.08)
    for ax in (a1, a2):
        _grid(ax)
    # (a) the multiplier at the zero lower bound
    p, m, taylor = z["p"], z["multiplier"], z["taylor"]
    a1.axhline(taylor, **DOT)
    a1.plot(p, m, color=ACCENT, lw=1.6, zorder=5)
    pb, mb = z["bench"]
    a1.plot([pb], [mb], ls="none", marker="o", ms=4.2, color=ACCENT, mec="white", mew=0.5, zorder=6)
    _text(a1, pb - 0.0012, mb + 0.25, T(f"基准 $p={pb:g}$：{mb:.1f}", f"baseline $p={pb:g}$: {mb:.1f}"), ACCENT,
          ha="right", va="bottom", size=7.8)
    _text(a1, p[0] + 0.001, taylor + 0.15, T(f"泰勒规则下 {taylor:.2f}", f"under the Taylor rule: {taylor:.2f}"), MUTED,
          va="bottom", weight="normal", size=7.8)
    _text(a1, p[-1] + 0.0008, m[-1], T("零下限时", "at the zero\nlower bound"), ACCENT, clip_on=False)
    a1.set_xlim(p[0], p[-1])
    a1.set_ylim(0, 7.5)
    a1.set_xlabel(T("零下限每期延续的概率 $p$", "probability $p$ that the bound lasts another period"))
    a1.set_ylabel(T("乘数", "multiplier"))
    _title(a1, T(f"(a) 零下限越可能延续，乘数越大，从 {m[0]:.1f} 升到 {m[-1]:.1f}",
                 f"(a) The likelier the bound lasts, the larger the multiplier: {m[0]:.1f} to {m[-1]:.1f}"))
    assert round(m[0], 1) == 1.8 and round(m[-1], 1) == 6.7 and np.all(np.diff(m) > 0) and m.max() < 7.5
    assert m.min() > taylor + 0.5                                     # the line stays clear of the Taylor label
    assert round(mb, 1) == 3.7 and p[-1] < C.p_star()
    # (b) the debt ratio after a cut
    ms = c["m"]
    a2.axhline(0, **DOT)
    a2.plot(ms, c["greece"], color=ACCENT, lw=1.6, zorder=5)
    a2.plot(ms, c["germany"], lw=1.3, ms=3.0, mec="white", mew=0.4, markevery=10, zorder=4, **SECOND)
    # Greece's label above the axis to the left of its point (the line is below zero there), Germany's below the
    # axis to the right of its point (both lines are above zero there)
    for key, colour, dx, dy, ha, va in (("greece", ACCENT, -0.04, 0.3, "right", "bottom"),
                                        ("germany", AMBER, 0.04, -0.3, "left", "top")):
        k = c[key + "_critical"]
        a2.plot([k], [0], ls="none", marker="o", ms=4.2, color=colour, mec="white", mew=0.5, zorder=6)
        _text(a2, k + dx, dy, T(f"临界 {k:.2f}", f"critical {k:.2f}"), colour, ha=ha, va=va, size=7.8)
    _text(a2, ms[-1] + 0.04, c["greece"][-1], T("希腊", "Greece"), ACCENT, clip_on=False)
    _text(a2, ms[-1] + 0.04, c["germany"][-1], T("德国", "Germany"), AMBER, clip_on=False)
    a2.set_xlim(0, 2)
    a2.set_ylim(-1.5, 3.6)
    a2.set_xlabel(T("乘数", "multiplier"))
    a2.set_ylabel(T("债务率的变化，百分点", "change of the debt ratio, points"))
    g, d = c["greece_critical"], c["germany_critical"]
    _title(a2, T("(b) 乘数一过临界值，紧缩当年债务率反而上升；希腊的临界值更低",
                 "(b) Above the critical multiplier, a cut raises the debt ratio; Greece's is lower"))
    assert round(g, 2) == 0.48 and round(d, 2) == 0.74 and g < d
    assert np.all(c["greece"][ms > g] > 0) and np.all(c["greece"][ms < g] < 0)
    assert np.all(c["germany"][ms > d] > 0) and np.all(c["germany"][ms < d] < 0)
    assert c["greece"][-1] - c["germany"][-1] > 1.0 and c["greece"].max() < 3.6   # the end labels are apart
    return fig


@figure("mult_debt")
def mult_debt():
    """(a) Mean real growth by public debt to GDP, 20 advanced economies, 1946-2009: all country-years (ACCENT) and
    Reinhart and Rogoff's way with the four problems (AMBER, hatched). (b) Greece's real GDP, 2009 = 100: AMECO
    (ACCENT, 2005-2025) and the programme of May 2010 (AMBER dashed with squares, 2009-2014), with 100 (dotted)."""
    g, q = C.growth_panel(), C.greece_panel()
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(FIG_W, 4.62), gridspec_kw=dict(hspace=0.45))
    fig.subplots_adjust(left=0.10, right=0.86, top=0.94, bottom=0.06)
    _grid(a1)
    _grid(a2)
    # (a) growth by debt group
    k = np.arange(4)
    cor, rr = g["corrected"], g["rr"]
    a1.axhline(0, color=MUTED, lw=0.7, zorder=2)
    a1.bar(k - 0.19, cor, width=0.36, color=ACCENT, zorder=3)
    a1.bar(k + 0.19, rr, width=0.36, color=AMBER, hatch="////", edgecolor="white", lw=0, zorder=3)
    for i in range(4):
        _text(a1, k[i] - 0.19, cor[i] + 0.12, _num(cor[i]), ACCENT, ha="center", va="bottom", size=7.8)
        _text(a1, k[i] + 0.19, max(rr[i], 0) + 0.12, _num(rr[i]), AMBER, ha="center", va="bottom", size=7.8)
    _text(a1, 0.62, 5.2, T("蓝色：全部数据", "blue: all the data"), ACCENT, va="bottom", size=7.8)
    _text(a1, 0.62, 4.55, T("琥珀色：Reinhart 与罗戈夫的算法", "amber: Reinhart and Rogoff's way"), AMBER, va="bottom",
          size=7.8)
    a1.set_xticks(k)
    a1.set_xticklabels([T("30% 以下", "below 30%"), "30%—60%", "60%—90%", T("90% 以上", "above 90%")])
    a1.set_xlim(-0.6, 3.6)
    a1.set_ylim(-0.6, 6.0)
    a1.set_xlabel(T("当年公共债务与 GDP 之比", "public debt to GDP in the year"))
    a1.set_ylabel(T("平均实际增长，%", "mean real growth, %"))
    _title(a1, T(f"(a) 用全部数据，90% 以上一组的平均增长是 {cor[3]:.1f}%，不是负数",
                 f"(a) With all the data, growth above 90% averages {cor[3]:.1f}%, not below zero"))
    assert round(cor[3], 1) == 2.2 and rr[3] < 0 and max(cor.max(), rr.max()) + 0.6 < 6.0
    # the two labels of the colours sit above the bars (and their numbers) of 30%-60% and 60%-90%
    assert max(cor[1:3].max(), rr[1:3].max()) + 0.12 + 0.45 < 4.55
    # (b) Greece: the programme and the outcome
    ys, ameco = q["years"], q["ameco"]
    py, prog = q["prog_years"], q["programme"]
    a2.axhline(100, **DOT)
    a2.plot(ys, ameco, color=ACCENT, lw=1.6, zorder=5)
    a2.plot(py, prog, lw=1.3, ms=3.2, mec="white", mew=0.4, zorder=4, **SECOND)
    i13, j13 = ys.index(2013), py.index(2013)
    for v, colour in ((ameco[i13], ACCENT), (prog[j13], AMBER)):
        a2.plot([2013], [v], ls="none", marker="o", ms=4.2, color=colour, mec="white", mew=0.5, zorder=6)
    _text(a2, 2013, ameco[i13] - 2.2, T(f"2013 年 {ameco[i13]:.1f}", f"2013: {ameco[i13]:.1f}"), ACCENT, ha="center",
          va="top", size=7.8)
    _text(a2, 2013.3, prog[j13] - 1.6, T(f"2013 年 {prog[j13]:.1f}", f"2013: {prog[j13]:.1f}"), AMBER, ha="left",
          va="top", size=7.8)
    _text(a2, py[-1] + 0.4, prog[-1], T("2010 年 5 月的方案", "the programme\nof May 2010"), AMBER)
    _text(a2, ys[-1] + 0.4, ameco[-1], "AMECO", ACCENT, clip_on=False)
    a2.set_xlim(2005, 2025)
    a2.set_xticks(range(2005, 2026, 5))
    a2.set_ylim(65, 112)
    a2.set_ylabel(T("2009 年 = 100", "2009 = 100"))
    fall, planned = 100 - ameco[i13], 100 - prog[j13]
    _title(a2, T(f"(b) 方案预测 2013 年比 2009 年低 {planned:.1f}%，实际低了约 {fall:.0f}%",
                 f"(b) The programme put 2013 {planned:.1f}% below 2009; it was about {fall:.0f}% below"))
    assert round(planned, 1) == 3.5 and round(fall) == 24 and ameco.min() > 65 and ameco.max() < 112
    assert prog[-1] - ameco[ys.index(py[-1])] > 15                    # the label of the programme is clear of AMECO
    return fig
