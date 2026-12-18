"""Figures for Chapter 84 (展望：下一场“解释不了的危机”会从哪里来).

Style as in fig_ch79.py (docs/STYLE.md §7): bold titles that state the point, direct labels in the colour of their
series, no legends. Population is a real quantity, OUTPUT (bluish green): the medium variant a solid line, the 80 and 95
per cent prediction intervals two tints of OUTPUT (the inner, 80 per cent, darker); the upper bound of the 95 per cent
interval is labelled in OUTPUT, not bold. The high and low variants, the second series,
are AMBER, dashed (4, 2); the constant-fertility variant, a reference, is a MUTED dotted line.
All numbers come from checks/check_ch84.py: wpp_figure() (World Population Prospects 2024). Every title is asserted
against the numbers it describes.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "checks"))
import check_ch84 as C
from style import AMBER, FIG_W, LIGHT, MUTED, OUTPUT, T, clean_axes, figure, halo, tint

BAND80, BAND95 = tint(OUTPUT, 0.42), tint(OUTPUT, 0.18)            # the inner band darker
MEDIAN = dict(color=OUTPUT, lw=1.6, zorder=6)
HIGHLOW = dict(color=AMBER, lw=1.2, dashes=(4, 2), zorder=5)
CONSTANT = dict(color=MUTED, lw=1.1, dashes=(1, 1.6), zorder=4)


def _title(ax, s, size=9.0):
    ax.set_title(s, fontsize=size, weight="bold", loc="left", pad=4)


def _text(ax, x, y, s, color, ha="left", va="center", weight="bold", size=7.8, **kw):
    lab = ax.text(x, y, s, color=color, fontsize=size, ha=ha, va=va, weight=weight, zorder=8, **kw)
    halo(lab, 2.0)
    return lab


def _panel(ax, s):
    clean_axes(ax)
    ax.grid(True, axis="y", color=LIGHT, lw=0.6, zorder=0)
    ax.set_axisbelow(True)
    yr = s["Medium"].index
    ax.fill_between(yr, s["Lower 95 PI"], s["Upper 95 PI"], color=BAND95, lw=0, zorder=1)
    ax.fill_between(yr, s["Lower 80 PI"], s["Upper 80 PI"], color=BAND80, lw=0, zorder=2)
    ax.plot(yr, s["Constant fertility"], **CONSTANT)
    ax.plot(yr, s["High"], **HIGHLOW)
    ax.plot(yr, s["Low"], **HIGHLOW)
    ax.plot(yr, s["Medium"], **MEDIAN)
    ax.set_xlim(2024, 2100)
    ax.set_xticks([2024, 2040, 2060, 2080, 2100])
    ax.set_ylabel(T("亿人", "hundred million"))


@figure("outlook_wpp")
def outlook_wpp():
    """The United Nations' projections of population, 2024-2100, in 亿 (hundreds of millions): (a) Sub-Saharan Africa,
    (b) China. The medium variant (OUTPUT), the 80 and 95 per cent prediction intervals (two tints of OUTPUT), the high
    and low variants (AMBER, dashed) and the constant-fertility variant (MUTED, dotted)."""
    d = C.wpp_figure()
    a, c = d[C.SSA], d[C.CHN]
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(FIG_W, 4.5), gridspec_kw=dict(hspace=0.5))
    fig.subplots_adjust(left=0.09, right=0.84, top=0.94, bottom=0.06)
    _panel(a1, a)
    _panel(a2, c)
    y = 2100
    # (a) Sub-Saharan Africa: the labels at the right end
    end = {k: float(v.loc[y]) for k, v in a.items()}
    place = {"Constant fertility": end["Constant fertility"], "High": end["High"] + 2.5, "Upper 95 PI": end["Upper 95 PI"] - 3.0,
             "Medium": end["Medium"], "Low": end["Low"] - 1.5}
    ys = sorted(place.values())
    assert min(b - a_ for a_, b in zip(ys, ys[1:])) > 6.5                     # the labels do not touch
    _text(a1, y + 1, place["Constant fertility"], T(f"生育率不变 {end['Constant fertility']:.1f}", "constant fertility"), MUTED,
          clip_on=False)
    _text(a1, y + 1, place["High"], T(f"高方案 {end['High']:.1f}", "high"), AMBER, clip_on=False)
    _text(a1, y + 1, place["Upper 95 PI"], T(f"95% 上限 {end['Upper 95 PI']:.1f}", "upper 95%"), OUTPUT, weight="normal", clip_on=False)
    _text(a1, y + 1, place["Medium"], T(f"中位 {end['Medium']:.1f}", "median"), OUTPUT, clip_on=False)
    _text(a1, y + 1, place["Low"], T(f"低方案 {end['Low']:.1f}", "low"), AMBER, clip_on=False)
    a1.set_ylim(0, 100)
    a1.set_yticks(range(0, 101, 20))
    assert max(v.max() for v in a.values()) < 100
    lo95, hi95, cf = end["Lower 95 PI"], end["Upper 95 PI"], end["Constant fertility"]
    assert (round(lo95, 1), round(hi95, 1), round(cf, 1)) == (27.3, 44.9, 93.4) and cf > 2 * hi95
    _title(a1, T(f"(a) 撒哈拉以南非洲：2100 年的 95% 区间 {lo95:.1f} 亿—{hi95:.1f} 亿，生育率不变时 {cf:.1f} 亿",
                 f"(a) Sub-Saharan Africa: 95% interval {lo95:.1f}-{hi95:.1f} in 2100, constant fertility {cf:.1f}"))
    # (b) China
    end = {k: float(v.loc[y]) for k, v in c.items()}
    place = {"High": end["High"] + 0.25, "Upper 95 PI": end["Upper 95 PI"] - 0.25, "Medium": end["Medium"] + 0.35,
             "Constant fertility": end["Constant fertility"] - 0.25, "Low": end["Low"] - 0.55}
    ys = sorted(place.values())
    assert min(b - a_ for a_, b in zip(ys, ys[1:])) > 1.1, ys
    _text(a2, y + 1, place["High"], T(f"高方案 {end['High']:.1f}", "high"), AMBER, clip_on=False)
    _text(a2, y + 1, place["Upper 95 PI"], T(f"95% 上限 {end['Upper 95 PI']:.1f}", "upper 95%"), OUTPUT, weight="normal", clip_on=False)
    _text(a2, y + 1, place["Medium"], T(f"中位 {end['Medium']:.1f}", "median"), OUTPUT, clip_on=False)
    _text(a2, y + 1, place["Constant fertility"], T(f"生育率不变 {end['Constant fertility']:.1f}", "constant fertility"),
          MUTED, clip_on=False)
    _text(a2, y + 1, place["Low"], T(f"低方案 {end['Low']:.1f}", "low"), AMBER, clip_on=False)
    a2.set_ylim(0, 16)
    a2.set_yticks(range(0, 17, 4))
    assert max(v.max() for v in c.values()) < 16
    start, med, hi = float(c["Medium"].loc[2024]), end["Medium"], end["High"]
    assert (round(start, 1), round(med, 1), round(hi, 1)) == (14.2, 6.3, 9.5) and hi < start
    _title(a2, T(f"(b) 中国：2024 年 {start:.1f} 亿，2100 年中位 {med:.1f} 亿，高方案也只有 {hi:.1f} 亿",
                 f"(b) China: {start:.1f} in 2024; in 2100 median {med:.1f}, high only {hi:.1f}"))
    return fig
