"""Figures for Chapter 65 (金融摩擦与宏观审慎).

Style as in fig_ch64.py (docs/STYLE.md §7): bold titles that state the point, direct labels in the colour of their
series, no legends. The colours follow style.py: the first series of a panel ACCENT, the second AMBER, dashed (4, 2),
with squares (the losses without the fire sale in frictions_loop, Spain in frictions_gap). Reference lines are MUTED and
dotted. All numbers come from checks/check_ch65.py (loop_panel(), basel_panel(), gap_panel()): the book's example of the
collateral constraint, the GHOS press release of 12 September 2010 and the BIS's credit-to-GDP gaps. Every title is
asserted against the numbers it describes.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "checks"))
import check_ch65 as C
from style import ACCENT, AMBER, FIG_W, LIGHT, MUTED, T, clean_axes, figure, halo, tint

SECOND = dict(color=AMBER, dashes=(4, 2), marker="s")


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


def _quarter(qs) -> list[pd.Timestamp]:
    """The middle of each quarter ('2007-Q3'), for plotting."""
    return [pd.Period(x.replace("-", ""), freq="Q").start_time + pd.Timedelta(days=45) for x in qs]


@figure("frictions_loop")
def frictions_loop():
    """(a) The final fall of the asset price and (b) of the borrower's net worth, per cent, against the loan-to-value
    ratio m: with the fire sale ACCENT, without it AMBER dashed with squares. A dotted line at m = 0.8 (the example);
    beyond about 0.88 no solution keeps net worth positive."""
    p = C.loop_panel()
    m, here, th = p["m"], p["here"], p["threshold"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(FIG_W, 2.8), gridspec_kw=dict(wspace=0.3))
    fig.subplots_adjust(left=0.09, right=0.975, top=0.86, bottom=0.15)
    for ax, y, y0, top in ((a1, p["pfall"], p["pfall0"], 10), (a2, p["nfall"], p["nfall0"], 100)):
        _grid(ax)
        ax.plot(m, y, color=ACCENT, lw=1.7, zorder=5)
        ax.plot(m, y0, lw=1.2, ms=2.8, mec="white", mew=0.4, markevery=12, zorder=4, **SECOND)
        ax.axvline(p["m0"], color=MUTED, lw=0.7, dashes=(1, 2), zorder=2)
        ax.axvline(th, color=MUTED, lw=0.7, zorder=2)
        ax.set_xlim(0.3, 0.9)
        ax.set_ylim(0, top)
        ax.set_xticks([0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9])
        ax.set_xlabel(T("抵押率 $m$", "loan-to-value ratio $m$"))
        assert y.max() < top and y0.max() < top
    a1.set_ylabel(T("百分比", "per cent"))
    _text(a1, 0.32, p["pfall"][0] + 1.2, T("计入被迫出售", "with the fire sale"), ACCENT, size=7.6, va="bottom")
    _text(a1, 0.32, p["pfall0"][0] - 0.5, T("不计被迫出售", "without it"), AMBER, size=7.6, va="top")
    _text(a1, p["m0"] - 0.01, 7.2, f"$m$ = {p['m0']:.1f}", MUTED, ha="right", weight="normal", size=7.6)
    _text(a1, th - 0.005, 9.8, f"≈{th:.2f}", MUTED, ha="right", va="top", weight="normal", size=7.6)
    _title(a1, T("(a) 被迫出售让价格多跌", "(a) The fire sale deepens the price fall"))
    i = int(np.argmin(abs(m - 0.5)))
    _text(a2, p["m0"] + 0.01, here["nfall1"] - 1.5, f"{here['nfall1']:.0f}%", AMBER, va="top", size=7.6)
    _text(a2, p["m0"] - 0.01, here["nfall"] + 4, f"{here['nfall']:.0f}%", ACCENT, ha="right", va="bottom", size=7.6)
    a2.set_ylabel(T("百分比", "per cent"))
    _title(a2, T("(b) 抵押率越高，净值跌得越多", "(b) The higher the ratio, the larger the loss"))
    # the titles: the fire sale adds to the fall everywhere; the loss of net worth rises with m
    assert np.all(p["pfall"] > p["pfall0"]) and np.all(np.diff(p["nfall"]) > 0)
    assert p["nfall"][i] < 10 < here["nfall"] < 20 and p["nfall"][-1] > 60
    return fig


@figure("frictions_basel")
def frictions_basel():
    """The capital requirements announced on 12 September 2010, per cent of risk-weighted assets, stacked: before,
    common equity 2 and other Tier 1 2; Basel III, common equity 4.5, other Tier 1 1.5, the conservation buffer 2.5 and
    the countercyclical buffer 0-2.5 (hatched)."""
    b = C.basel_panel()
    old, new = b["old"], b["new"]
    layers = [("ce", T("普通股权益", "common equity"), ACCENT, None),
              ("at1", T("其他一级资本", "other Tier 1"), tint(ACCENT, 0.45), None),
              ("ccb", T("资本留存缓冲", "conservation buffer"), AMBER, None),
              ("ccyb", T("逆周期缓冲", "countercyclical buffer"), "white", "////")]
    fig, ax = plt.subplots(figsize=(FIG_W, 2.9))
    fig.subplots_adjust(left=0.09, right=0.975, top=0.89, bottom=0.11)
    _grid(ax)
    x = {"old": 0, "new": 1}
    w = 0.42
    for col, vals in (("old", old), ("new", new)):
        base = 0.0
        for key, name, colour, hatch in layers:
            if key not in vals:
                continue
            v = vals[key]
            ax.bar(x[col], v, w, bottom=base, color=colour, ec=AMBER if hatch else "white", lw=0.8 if hatch else 0.6,
                   hatch=hatch, zorder=3)
            if col == "new":
                _text(ax, x[col] + w / 2 + 0.04, base + v / 2, f"{name} {'0—' if hatch else ''}{v:g}%",
                      AMBER if hatch else colour, size=7.6)
            else:
                ax.text(x[col], base + v / 2, f"{v:g}%", color="white", fontsize=7.6, ha="center", va="center",
                        weight="bold", zorder=6)
            base += v
        ax.text(x[col], base + 0.25, f"{T('最多', 'at most')} {base:g}%" if col == "new" else f"{base:g}%",
                color=MUTED, fontsize=7.6, ha="center", va="bottom")
    ax.set_xticks([0, 1])
    ax.set_xticklabels([T("此前的最低要求", "the earlier minimum"), T("巴塞尔协议 III", "Basel III")])
    ax.set_xlim(-0.5, 2.2)
    ax.set_ylim(0, 12.5)
    ax.set_ylabel(T("占风险加权资产的百分比", "per cent of risk-weighted assets"))
    _title(ax, T("最低要求提高了，上面又加了两层缓冲", "Higher minimums, and two buffers on top"))
    assert new["ce"] > old["ce"] and new["ce"] + new["at1"] > old["ce"] + old["at1"]
    assert sum(new.values()) < 12.5
    return fig


@figure("frictions_gap")
def frictions_gap():
    """(a) The credit-to-GDP gaps of the United States (ACCENT) and Spain (AMBER dashed with squares), quarterly,
    1990-2026, percentage points, with dotted lines at 2 and 10. (b) The reference buffers of the guidance."""
    g = C.gap_panel()
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(FIG_W, 4.2), sharex=True, gridspec_kw=dict(hspace=0.32,
                                                                                           height_ratios=(1.6, 1)))
    fig.subplots_adjust(left=0.09, right=0.975, top=0.93, bottom=0.07)
    names = {"US": (T("美国", "United States"), ACCENT), "ES": (T("西班牙", "Spain"), AMBER)}
    for c, (name, colour) in names.items():
        s, b = g[c]["gap"], g[c]["buffer"]
        t = _quarter(s.index)
        style = dict(color=ACCENT, lw=1.5) if c == "US" else dict(lw=1.2, ms=2.6, mec="white", mew=0.4,
                                                                    markevery=8, **SECOND)
        a1.plot(t, s.to_numpy(), zorder=5 if c == "US" else 4, **style)
        a2.plot(t, b.to_numpy(), zorder=5 if c == "US" else 4, **style)
    for ax in (a1, a2):
        _grid(ax)
    for level in (g["low"], g["high"]):
        a1.axhline(level, color=MUTED, lw=0.8, dashes=(1, 2), zorder=2)
    a1.axhline(0, color=MUTED, lw=0.6, zorder=2)
    es, us = g["ES"]["gap"], g["US"]["gap"]
    _text(a1, pd.Timestamp("2008-10-01"), es.max(), T("西班牙", "Spain"), AMBER, size=7.6)
    _text(a1, pd.Timestamp("2016-01-01"), -19, T("美国", "United States"), ACCENT, va="top", size=7.6)
    _text(a1, pd.Timestamp("2026-09-01"), g["high"] + 1.5, "10", MUTED, ha="right", va="bottom", weight="normal",
          size=7.6)
    _text(a1, pd.Timestamp("2026-09-01"), g["low"] - 1.5, "2", MUTED, ha="right", va="top", weight="normal",
          size=7.6)
    a1.set_ylim(-60, 55)
    a1.set_ylabel(T("百分点", "percentage points"))
    _title(a1, T("(a) 危机前，西班牙的缺口远在 10 以上", "(a) Before the crisis Spain's gap was far above 10"))
    a2.set_ylim(0, 3)
    a2.set_yticks([0, 1, 2, g["top"]])
    a2.set_yticklabels(["0", "1", "2", f"{g['top']:g}"])
    a2.set_ylabel(T("参考缓冲，%", "reference buffer, %"))
    _title(a2, T("(b) 两国的参考缓冲在危机前都到了 2.5%", "(b) Both reference buffers reached 2.5% before the crisis"))
    a2.set_xlim(pd.Timestamp("1989-10-01"), pd.Timestamp("2026-12-31"))
    a2.set_xticks([pd.Timestamp(f"{y}-01-01") for y in range(1990, 2030, 5)])
    a2.set_xticklabels([str(y) for y in range(1990, 2030, 5)])
    # the titles
    pre = slice("1995-Q1", "2007-Q4")
    assert es[pre].max() > 4 * g["high"] and es.max() < 55 and es.min() > -60 and us.min() > -60
    assert all(g[c]["buffer"][pre].max() == g["top"] for c in ("US", "ES"))
    return fig
