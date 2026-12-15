"""Figures for Chapter 61 (新兴市场的货币危机).

Style as in fig_ch60.py (docs/STYLE.md §7): bold "(a) …" titles that state the point, direct labels in the colour of
their series, no legends. The colours follow style.py: the path of the model ACCENT, the second series of a panel AMBER,
dashed (4, 2), with squares: the smooth run-down of the reserves in em_model (a), the Hong Kong dollar in em_fx (a) and
Mexico (another crisis, another year) in em_fx (b). All numbers come from checks/check_ch61.py (model_panels(),
fx_panels(), ratio_panels()): the book's calculation of the two examples, the BIS Data Portal's daily rates and Table 5
of Radelet and Sachs (1998). Every title is asserted against the series it describes.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "checks"))
import check_ch61 as C
from style import (
    ACCENT,
    AMBER,
    CASE,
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

SECOND = dict(color=AMBER, dashes=(4, 2), marker="s")


def _title(ax, s, size=9.0):
    ax.set_title(s, fontsize=size, weight="bold", loc="left", pad=4)


def _grid(ax, axis="both"):
    clean_axes(ax)
    ax.grid(True, axis=axis, color=LIGHT, lw=0.6, zorder=0)
    ax.set_axisbelow(True)


def _text(ax, x, y, s, color, ha="left", va="center", weight="bold", size=7.8, **kw):
    lab = ax.text(x, y, s, color=color, fontsize=size, ha=ha, va=va, weight=weight, linespacing=1.3, zorder=8, **kw)
    halo(lab, 2.0)
    return lab


def _spread(ys: dict, gap: float) -> dict:
    """Label heights at least `gap` apart, each as close to its series' end as the gap allows."""
    keys = sorted(ys, key=ys.get)
    out = {k: ys[k] for k in keys}
    for _ in range(200):
        moved = False
        for a, b in zip(keys, keys[1:]):
            if out[b] - out[a] < gap - 1e-9:
                d = (gap - (out[b] - out[a])) / 2
                out[a] -= d
                out[b] += d
                moved = True
        if not moved:
            break
    return out


@figure("em_model")
def em_model():
    """(a) The first-generation example: reserves as a share of money, the smooth run-down to T̂ (AMBER dashed, squares)
    and the path with the attack at T_a (ACCENT). (b) Krugman's example: the investment that takes place against the
    investment lenders expect, with the 45-degree line and the three equilibria (the middle one hollow: unstable)."""
    d = C.model_panels()
    t, att, smo = np.array(d["t"]), np.array(d["attack"]), np.array(d["smooth"])
    ta, th, share = d["t_attack"], d["t_hat"], d["share_at_attack"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(FIG_W, 2.85))
    fig.subplots_adjust(left=0.085, right=0.98, top=0.87, bottom=0.16, wspace=0.3)

    _grid(a1)
    a1.plot(t, smo, lw=1.4, ms=3.0, mec="white", mew=0.4, markevery=40, zorder=4, **SECOND)
    a1.plot(t, att, color=ACCENT, lw=1.8, zorder=5)
    for x in (ta, th):
        a1.axvline(x, color=MUTED, lw=0.8, dashes=(1, 2), zorder=2)
    _text(a1, ta - 0.08, 44, rf"$T_{{\rm a}}={ta:.2f}$", MUTED, ha="right", weight="normal", size=7.6)
    _text(a1, th + 0.08, 44, rf"$\hat T={th:.2f}$", MUTED, weight="normal", size=7.6)
    _text(a1, 0.25, 30, T("有攻击", "with attack"), ACCENT, size=7.6)
    _text(a1, 3.55, 9.5, T("没有攻击", "no attack"), AMBER, size=7.6)
    a1.set_xlim(0, 5)
    a1.set_ylim(0, 52)
    a1.set_xlabel(T("年", "years"))
    a1.set_ylabel(T("储备占货币的 %", "reserves, % of money"))
    _title(a1, T(f"(a) 储备还占货币的 {share:.1f}% 时，攻击就来了", f"(a) The attack comes with {share:.1f}% left"))
    assert round(share, 1) == 9.5 and abs(att[0] - 50) < 1e-9 and abs(smo[0] - 50) < 1e-9
    assert att[t >= ta].max() == 0 and smo[t < th].min() > 0 and smo[t >= th].max() == 0

    I, act, eq = np.array(d["I"]), np.array(d["actual"]), d["equilibria"]
    _grid(a2)
    a2.plot([0, 42], [0, 42], color=MUTED, lw=0.9, zorder=3)
    a2.plot(I, act, color=ACCENT, lw=1.8, zorder=5)
    for k, x in enumerate(eq):
        mid = k == 1
        a2.plot([x], [x], ls="none", marker="o", ms=5.0, mfc="white" if mid else ACCENT, mec=ACCENT, mew=1.3,
                zorder=6)
    _text(a2, eq[0] + 1.2, eq[0] + 2.0, "L", ACCENT, va="bottom", size=7.8)
    _text(a2, eq[1] + 1.2, eq[1] - 1.5, T("中间", "middle"), ACCENT, va="top", size=7.6)
    _text(a2, eq[2] - 1.2, eq[2] + 0.8, "H", ACCENT, ha="right", va="bottom", size=7.8)
    _text(a2, 9, 14.5, T("45 度线", "45° line"), MUTED, weight="normal", size=7.6, rotation=38)
    a2.set_xlim(-1, 42)
    a2.set_ylim(-1, 44)
    a2.set_xlabel(T("贷款人预期的投资", "investment lenders expect"))
    a2.set_ylabel(T("实际的投资", "investment that takes place"))
    _title(a2, T("(b) 实际投资三次等于预期", "(b) Three equilibria"))
    assert len(eq) == 3 and eq[0] == 0 and eq[2] == d["imax"] and abs(eq[1] - 100 / 3) < 1e-9
    assert all(abs(np.interp(x, I, act) - x) < 1e-6 for x in eq)
    return fig


NAMES = {"mx": T("墨西哥", "Mexico"), "th": T("泰国", "Thailand"), "id": T("印度尼西亚", "Indonesia"),
         "kr": T("韩国", "Korea"), "ru": T("俄罗斯", "Russia"), "ar": T("阿根廷", "Argentina"),
         "hk": T("香港", "Hong Kong"), "my": T("马来西亚", "Malaysia"), "ph": T("菲律宾", "Philippines")}
STYLE = {"th": dict(color=ACCENT), "id": dict(color=PRICE), "kr": dict(color=OUTPUT), "mx": dict(color=FISCAL),
         "ru": dict(color=CASE), "ar": dict(color=MONEY, dashes=(5, 1.5, 1, 1.5))}


@figure("em_fx")
def em_fx():
    """(a) The dollar value of each currency in the year after its starting day, the starting day = 100, by calendar day:
    six crises in colour, the Hong Kong dollar AMBER dashed with squares. (b) Short-term debt to foreign banks over
    reserves (Radelet and Sachs, Table 5) against the largest fall of the dollar value in the following year: the five
    Asian economies from 30 June 1997 (dots), Mexico from 19 December 1994 (AMBER square)."""
    d = C.fx_panels()
    pts = C.ratio_panels()
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(FIG_W, 3.0), gridspec_kw={"width_ratios": [1.5, 1]})
    fig.subplots_adjust(left=0.09, right=0.98, top=0.88, bottom=0.15, wspace=0.55)

    _grid(a1)
    a1.axhline(100, color=MUTED, lw=0.6, dashes=(1, 2), zorder=2)
    for c, kw in STYLE.items():
        a1.plot(d[c]["day"], d[c]["index"], lw=1.2, zorder=4, **kw)
    a1.plot(d["hk"]["day"], d["hk"]["index"], lw=1.3, ms=2.6, mec="white", mew=0.4, markevery=25, zorder=6, **SECOND)
    ends = {c: d[c]["index"][-1] for c in [*STYLE, "hk"]}
    ys = _spread(ends, 7.0)
    for c, y in ys.items():
        color = STYLE[c]["color"] if c in STYLE else AMBER
        _text(a1, 372, y, NAMES[c], color, size=7.6, clip_on=False)
    a1.set_xlim(0, 365)
    a1.set_ylim(0, 108)
    a1.set_xticks([0, 90, 180, 270, 360])
    a1.set_xlabel(T("起算以后的天数", "days after the start"))
    a1.set_ylabel(T("美元价值，起算日 = 100", "dollar value, start = 100"))
    worst = {c: 100 - min(d[c]["index"]) for c in STYLE}
    lo, hi = min(worst.values()), max(worst.values())
    _title(a1, T(f"(a) 港元守住了，其余一年内最多跌去 {lo:.0f}%—{hi:.0f}%",
                 f"(a) The HK dollar held; the others lost up to {lo:.0f}-{hi:.0f}%"))
    assert round(lo) == 47 and round(hi) == 83 and min(worst, key=worst.get) == "kr" and max(worst, key=worst.get) == "id"
    assert 99 < min(d["hk"]["index"]) and max(d["hk"]["index"]) < 101 and max(max(v["index"]) for v in d.values()) < 108
    labels = sorted(ys.values())
    assert all(b - a > 6.9 for a, b in zip(labels, labels[1:])) and labels[0] > 3

    _grid(a2)
    a2.axvline(1, color=MUTED, lw=0.8, dashes=(1, 2), zorder=2)
    for c, ratio, fall in pts:
        if c == "mx":
            a2.plot([ratio], [fall], ls="none", marker="s", ms=5.0, mfc="white", mec=AMBER, mew=1.3, zorder=6)
        else:
            a2.plot([ratio], [fall], ls="none", marker="o", ms=4.8, color=ACCENT, mec="white", mew=0.5, zorder=6)
    place = {"kr": (0.15, -3.0, "left", "top"), "id": (0.15, 0, "left", "center"), "th": (-0.12, 3.0, "right", "bottom"),
             "my": (-0.55, 21.0, "left", "bottom"), "ph": (0.0, -3.5, "center", "top"), "mx": (0.1, 4.0, "right", "bottom")}
    for c, ratio, fall in pts:
        dx, dy, ha, va = place[c]
        _text(a2, ratio + dx, fall + dy, NAMES[c], AMBER if c == "mx" else ACCENT, ha=ha, va=va, size=7.6)
        if c == "my":      # the label sits above, clear of Thailand's dot; a leader line joins it to its dot
            a2.plot([ratio - 0.02, ratio - 0.17], [fall + 2.0, fall + dy - 0.8], color=ACCENT, lw=0.6, zorder=5)
    _text(a2, 1.08, 8, T("1 倍", "1×"), MUTED, weight="normal", size=7.6)
    a2.set_xlim(0, 5.6)
    a2.set_ylim(0, 95)
    a2.set_xlabel(T("短期外债 ÷ 储备", "short-term debt ÷ reserves"))
    a2.set_ylabel(T("一年内最大跌幅，%", "largest fall in a year, %"))
    _title(a2, T("(b) 短期外债多于储备的跌得深", "(b) Above one, deeper falls"))
    over = [f for _, r, f in pts if r > 1]
    under = [f for _, r, f in pts if r < 1]
    assert len(over) == 4 and len(under) == 2 and min(over) > max(under)
    assert max(r for _, r, _ in pts) < 5.6 and max(f for _, _, f in pts) < 90
    return fig
