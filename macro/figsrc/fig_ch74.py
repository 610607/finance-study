"""Figures for Chapter 74 (2021—2023 年通胀).

Style as in fig_ch73.py (docs/STYLE.md §7): bold titles that state the point, direct labels in the colour of their
series, no legends; a single-panel figure has no title. Prices are PRICE, policy rates MONEY; the second series of a
panel is AMBER, dashed (4, 2) with squares; a third series of the same unit is a light tint of the first colour, thin
(STYLE §7.1). Reference lines are MUTED and dotted.
All numbers come from checks/check_ch74.py: world_panel() (BIS, WS_LONG_CPI and WS_CBPOL, snapshot inflation21_series),
bb_panel() (the book's run of Bernanke and Blanchard's equations 3-6) and ppi_panel() (Eurostat, sts_inppd_m and
prc_hicp_manr). Every title is asserted against the numbers it describes.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "checks"))
import check_ch74 as C
from style import AMBER, FIG_W, LIGHT, MONEY, MUTED, PRICE, T, clean_axes, figure, halo, tint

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


def _month_cn(m: str) -> str:
    return f"{int(m[:4])} 年 {int(m[5:])} 月"


@figure("infl_world")
def infl_world():
    """(a) Consumer price inflation, year on year: the United States (PRICE), the euro area (AMBER dashed with squares)
    and Brazil (a light tint of PRICE, thin), monthly from January 2019. (b) Policy rates, end of month: the United
    States (MONEY; the midpoint of the target range), the euro area (AMBER dashed) and Brazil (a light tint of MONEY)."""
    a = C.world_panel()
    lp, lm = tint(PRICE, 0.5), tint(MONEY, 0.5)
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(FIG_W, 4.6), gridspec_kw=dict(hspace=0.5))
    fig.subplots_adjust(left=0.09, right=0.86, top=0.94, bottom=0.07)
    names = {"US": T("美国", "United States"), "XM": T("欧元区", "euro area"), "BR": T("巴西", "Brazil")}
    # (a) consumer prices
    _grid(a1)
    p = {c: (np.array([C.month_value(m) for m in a["cpi_months"][c]]), a["cpi"][c]) for c in ("US", "XM", "BR")}
    a1.axhline(0, color=MUTED, lw=0.6, zorder=2)
    a1.plot(*p["BR"], color=lp, lw=1.0, zorder=4)
    a1.plot(*p["XM"], lw=1.3, ms=2.0, mec="white", mew=0.3, markevery=3, zorder=5, **SECOND)
    a1.plot(*p["US"], color=PRICE, lw=1.6, zorder=6)
    # the end labels, spread apart (the last values lie within a point of one another)
    ends = {"BR": p["BR"][1][-1] + 2.4, "XM": p["XM"][1][-1], "US": p["US"][1][-1] - 2.2}
    for c, col in (("US", PRICE), ("XM", AMBER), ("BR", lp)):
        _text(a1, 2027.0, ends[c], names[c], col, clip_on=False)
    assert ends["BR"] - ends["XM"] > 2.2 and ends["XM"] - ends["US"] > 2.2
    a1.set_xlim(2019, 2027)
    a1.set_xticks(range(2019, 2028, 2))
    a1.set_ylim(-2, 14.5)
    a1.set_yticks(range(0, 15, 4))
    a1.set_ylabel(T("同比，%", "% year on year"))
    pk = a["peaks"]
    assert [pk[c][0] for c in ("BR", "US", "XM")] == ["2022-04", "2022-06", "2022-10"]
    assert all(max(v.max() for _, v in [p[c]]) < 14.5 for c in p) and min(p[c][1].min() for c in p) > -2
    _title(a1, T(f"(a) 巴西 2022 年 4 月见顶 {pk['BR'][1]:.1f}%，美国 6 月 {pk['US'][1]:.1f}%，"
                 f"欧元区 10 月 {pk['XM'][1]:.1f}%",
                 f"(a) Peaks in 2022: Brazil {pk['BR'][1]:.1f}% in April, the US {pk['US'][1]:.1f}% in June, "
                 f"the euro area {pk['XM'][1]:.1f}% in October"))
    # (b) policy rates
    _grid(a2)
    r = {c: (np.array([C.month_value(m) for m in a["rate_months"][c]]), a["rate"][c]) for c in ("US", "XM", "BR")}
    a2.plot(*r["BR"], color=lm, lw=1.0, zorder=4)
    a2.plot(*r["XM"], lw=1.3, ms=2.0, mec="white", mew=0.3, markevery=3, zorder=5, **SECOND)
    a2.plot(*r["US"], color=MONEY, lw=1.6, zorder=6)
    ends = {"BR": r["BR"][1][-1], "US": r["US"][1][-1] + 1.3, "XM": r["XM"][1][-1] - 1.3}
    for c, col in (("US", MONEY), ("XM", AMBER), ("BR", lm)):
        _text(a2, 2027.0, ends[c], names[c], col, clip_on=False)
    assert ends["BR"] - ends["US"] > 2.2 and ends["US"] - ends["XM"] > 2.2
    # the first hikes
    fh = a["first_hike"]
    for c, col in (("BR", lm), ("US", MONEY), ("XM", AMBER)):
        i = a["rate_months"][c].index(fh[c])
        a2.plot([r[c][0][i]], [r[c][1][i]], ls="none", marker="o", ms=3.6, color=col, mec="white", mew=0.5, zorder=7)
    a2.set_xlim(2019, 2027)
    a2.set_xticks(range(2019, 2028, 2))
    a2.set_ylim(-1, 16.5)
    a2.set_yticks(range(0, 17, 4))
    a2.set_ylabel(T("%", "%"))
    assert fh == {"BR": "2021-03", "US": "2022-03", "XM": "2022-07"}
    assert max(r[c][1].max() for c in r) < 16.5 and min(r[c][1].min() for c in r) >= 0
    _title(a2, T("(b) 巴西 2021 年 3 月先加息，美国 2022 年 3 月、欧元区 7 月才动（圆点）",
                 "(b) Brazil raised rates in March 2021; the US in March and the euro area in July 2022 (dots)"))
    return fig


@figure("infl_bb")
def infl_bb():
    """Inflation after a permanent price shock of one unit in period 1, weak feedback (PRICE) and strong feedback (AMBER
    dashed with squares), periods 1-40, with dotted lines at the two long-run values. A single panel: no title."""
    b = C.bb_panel()
    fig, ax = plt.subplots(figsize=(FIG_W, 2.6))
    fig.subplots_adjust(left=0.09, right=0.80, top=0.95, bottom=0.17)
    _grid(ax)
    t, w, s = b["t"], b["weak"], b["strong"]
    for v in (b["lim_weak"], b["lim_strong"]):
        ax.axhline(v, **DOT)
    ax.plot(t, s, lw=1.3, ms=2.4, mec="white", mew=0.3, zorder=5, **SECOND)
    ax.plot(t, w, color=PRICE, lw=1.6, marker="o", ms=2.4, mec="white", mew=0.3, zorder=6)
    _text(ax, 3.4, 0.17, T("弱反馈", "weak feedback"), PRICE, va="bottom")
    _text(ax, 6.0, s[4] + 0.08, T("强反馈", "strong feedback"), AMBER, va="bottom")
    _text(ax, 41.0, b["lim_strong"], T(f"长期 {b['lim_strong']:.3f}", f"long run {b['lim_strong']:.3f}"), MUTED,
          weight="normal", clip_on=False)
    _text(ax, 41.0, b["lim_weak"], T(f"长期 {b['lim_weak']:.3f}", f"long run {b['lim_weak']:.3f}"), MUTED,
          weight="normal", clip_on=False)
    assert round(b["lim_weak"], 3) == 0.069 and round(b["lim_strong"], 3) == 0.342
    assert b["lim_strong"] - b["lim_weak"] > 0.2                            # the two labels stay apart
    assert w[3] < 0.1 and s[3] > 0.5 and s[4] + 0.08 < 0.75                  # the series labels are clear
    ax.set_xlim(0, 40.5)
    ax.set_xticks([1, 10, 20, 30, 40])
    ax.set_ylim(0, 1.08)
    ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    ax.set_xlabel(T("期", "period"))
    ax.set_ylabel(T("通胀（冲击 = 1）", "inflation (shock = 1)"))
    assert w[0] == s[0] == 1 and w.max() <= 1 and s.max() <= 1
    return fig


@figure("infl_ppi")
def infl_ppi():
    """(a) HICP inflation (PRICE) and the domestic producer prices of industry (AMBER dashed with squares), euro area,
    year on year, January 2019 to December 2025. (b) The correlation of this month's HICP inflation with the producer
    price inflation of k months before, all items (PRICE) and core (AMBER dashed), with dotted lines at the best k."""
    c = C.ppi_panel()
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(FIG_W, 4.6), gridspec_kw=dict(hspace=0.55))
    fig.subplots_adjust(left=0.09, right=0.95, top=0.94, bottom=0.09)
    # (a) the two prices
    _grid(a1)
    x = np.array([C.month_value(m) for m in c["months"]])
    h, p = c["hicp"], c["ppi"]
    a1.axhline(0, color=MUTED, lw=0.6, zorder=2)
    a1.plot(x, p, lw=1.3, ms=2.0, mec="white", mew=0.3, markevery=3, zorder=5, **SECOND)
    a1.plot(x, h, color=PRICE, lw=1.6, zorder=6)
    (mp, vp), (mh, vh) = c["ppi_peak"], c["hicp_peak"]
    ip, ih = c["months"].index(mp), c["months"].index(mh)
    a1.plot([x[ip]], [vp], ls="none", marker="o", ms=3.6, color=AMBER, mec="white", mew=0.5, zorder=7)
    a1.plot([x[ih]], [vh], ls="none", marker="o", ms=3.6, color=PRICE, mec="white", mew=0.5, zorder=7)
    _text(a1, x[ip] + 0.25, vp, T("出厂价格", "producer prices"), AMBER)
    _text(a1, 2023.5, 8.0, "HICP", PRICE, va="bottom")
    a1.set_xlim(2019, 2026)
    a1.set_xticks(range(2019, 2027))
    a1.set_ylim(-15, 46)
    a1.set_yticks(range(-10, 41, 10))
    a1.set_ylabel(T("同比，%", "% year on year"))
    assert (mp, round(vp, 1), mh, round(vh, 1)) == ("2022-08", 40.1, "2022-10", 10.6)
    sl = slice(c["months"].index("2023-06"), c["months"].index("2024-03"))
    assert p.min() > -15 and p.max() < 46 and p[sl].max() < 4 and h[sl].max() < 7    # the HICP label is clear
    _title(a1, T(f"(a) 出厂价格 2022 年 8 月涨了 {vp:.1f}%，HICP 10 月才见顶，{vh:.1f}%",
                 f"(a) Producer prices rose {vp:.1f}% in August 2022; HICP peaked in October at {vh:.1f}%"))
    # (b) the correlations by lag
    _grid(a2)
    k, ch, cc = c["k"], c["corr_hicp"], c["corr_core"]
    bh, bc = c["best_hicp"], c["best_core"]
    for b_ in (bh, bc):
        a2.axvline(b_, **DOT)
    a2.plot(k, cc, lw=1.3, ms=2.6, mec="white", mew=0.3, zorder=5, **SECOND)
    a2.plot(k, ch, color=PRICE, lw=1.6, marker="o", ms=2.6, mec="white", mew=0.3, zorder=6)
    _text(a2, 0.3, ch[0] + 0.07, T("总指数", "all items"), PRICE, va="bottom")
    _text(a2, 0.3, cc[0] - 0.06, T("核心", "core"), AMBER, va="top")
    a2.set_xlim(-0.3, 12.3)
    a2.set_xticks(range(0, 13, 2))
    a2.set_ylim(0.1, 1.05)
    a2.set_yticks([0.2, 0.4, 0.6, 0.8, 1.0])
    a2.set_xlabel(T("出厂价格领先的月数 k", "months k by which producer prices lead"))
    a2.set_ylabel(T("相关系数", "correlation"))
    assert (bh, bc) == (5, 10) and round(ch[bh], 2) == 0.91 and round(cc[bc], 2) == 0.81
    assert ch[0] + 0.07 < 1.05 and cc[0] - 0.06 > 0.15 and ch.min() > 0.1 and cc.min() > 0.1
    _title(a2, T(f"(b) 总指数在 k = {bh} 时相关最高（{ch[bh]:.2f}），核心在 k = {bc} 时（{cc[bc]:.2f}）",
                 f"(b) All items correlate best at k = {bh} ({ch[bh]:.2f}), core at k = {bc} ({cc[bc]:.2f})"))
    return fig
