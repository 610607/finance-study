"""Figures for Chapter 66 (零利率下限、量化宽松与前瞻指引).

Style as in fig_ch65.py (docs/STYLE.md §7): bold titles that state the point, direct labels in the colour of their
series, no legends. In zlb_model the first series of a panel is ACCENT and the second AMBER, dashed (4, 2), with squares
(inflation). zlb_policy shows five central banks in one panel, as fig_ch61.py shows six currencies: the Federal Reserve
ACCENT, the ECB AMBER dashed with squares, the others in the palette's other hues. Reference lines are MUTED and dotted.
All numbers come from checks/check_ch66.py (model_panel(), policy_panel()): the book's calculation of Eggertsson and
Woodford's model and the BIS's policy rates and central bank total assets. Every title is asserted against the numbers
it describes.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "checks"))
import check_ch66 as C
from style import ACCENT, AMBER, FIG_W, FISCAL, LIGHT, MUTED, OUTPUT, PRICE, T, clean_axes, figure, halo

SECOND = dict(color=AMBER, dashes=(4, 2), marker="s")
NAMES = {"US": T("美联储", "Federal Reserve"), "XM": T("欧洲央行", "ECB"), "JP": T("日本银行", "Bank of Japan"),
         "GB": T("英格兰银行", "Bank of England"), "CH": T("瑞士国家银行", "Swiss National Bank")}
STYLE = {"US": dict(color=ACCENT, lw=1.6), "XM": dict(lw=1.2, ms=2.4, mec="white", mew=0.4, **SECOND),
         "JP": dict(color=PRICE, lw=1.2), "GB": dict(color=OUTPUT, lw=1.2), "CH": dict(color=FISCAL, lw=1.2)}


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


@figure("zlb_model")
def zlb_model():
    """(a) The gap (ACCENT) and the annual inflation (AMBER dashed with squares) in the trap, per cent, against the k
    quarters the nominal rate stays at zero after the natural rate returns. (b) The effect on today's gap of a cut of
    one point (annual) in a single quarter h quarters ahead."""
    p = C.model_panel()
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(FIG_W, 2.9), gridspec_kw=dict(wspace=0.32))
    fig.subplots_adjust(left=0.09, right=0.975, top=0.86, bottom=0.15)
    _grid(a1)
    a1.axhline(0, color=MUTED, lw=0.7, dashes=(1, 2), zorder=2)
    a1.plot(p["k"], p["gap"], color=ACCENT, lw=1.7, marker="o", ms=3.6, mec="white", mew=0.5, zorder=5)
    a1.plot(p["k"], p["infl"], lw=1.3, ms=3.4, mec="white", mew=0.5, zorder=4, **SECOND)
    a1.set_xlim(-0.3, 8.3)
    a1.set_ylim(-17, 24)
    a1.set_xticks(range(0, 9))
    a1.set_xlabel(T("多停留的季度数 $k$", "extra quarters at zero, $k$"))
    a1.set_ylabel(T("百分比", "per cent"))
    # inflation lies above the gap left of k = 4: its label goes above-left, the gap's below-right
    _text(a1, 0.0, 1.5, f"{T('通胀（年率）', 'inflation (annual)')}\n{T('k=0 时', 'at k=0')} {p['infl'][0]:.1f}%".replace("-", "−"),
          AMBER, va="bottom", size=7.6)
    _text(a1, 4.6, -5.5, f"{T('产出缺口', 'output gap')}\n{T('k=0 时', 'at k=0')} {p['gap'][0]:.1f}%".replace("-", "−"),
          ACCENT, va="top", size=7.6)
    _title(a1, T("(a) 多停留四个季度，陷阱就消失了", "(a) Four more quarters at zero end the slump"))
    assert p["gap"][3] < 0 < p["gap"][4] < 0.1 and p["infl"][3] < 0 < p["infl"][4]
    assert p["infl"][2] < 1.5 and p["gap"][5] > -5.5 and p["gap"].min() > -17 and p["gap"].max() < 24 and p["infl"].max() < 24
    _grid(a2)
    a2.plot(p["h"], p["effect"], color=ACCENT, lw=1.7, zorder=5)
    for h in (0, 20, 40):
        a2.plot([h], [p["effect"][h]], ls="none", marker="o", ms=4.2, color=ACCENT, mec="white", mew=0.5, zorder=6)
    _text(a2, 1.5, p["effect"][0] + 0.25, f"{p['effect'][0] + 1e-9:.2f}%", ACCENT, va="bottom", size=7.6)
    _text(a2, 20, p["effect"][20] + 0.25, f"{p['effect'][20]:.2f}%", ACCENT, ha="center", va="bottom", size=7.6)
    _text(a2, 39, p["effect"][40], f"{p['effect'][40]:.1f}%", ACCENT, ha="right", va="center", size=7.6)
    a2.set_xlim(-1, 41)
    a2.set_ylim(0, 3.5)
    a2.set_xticks(range(0, 41, 10))
    a2.set_xlabel(T("降息的季度离今天多远", "quarters ahead of the cut"))
    a2.set_ylabel(T("今天的缺口，%", "today's gap, %"))
    _title(a2, T("(b) 承诺得越远，今天的效果越大", "(b) The further the promise, the larger today's effect"))
    assert np.all(np.diff(p["effect"]) > 0) and p["effect"][-1] < 3.5
    return fig


@figure("zlb_policy")
def zlb_policy():
    """(a) The policy rates of five central banks, end of month, per cent, from January 2006 (the Bank of Japan's gaps
    left empty). (b) Their total assets, per cent of GDP, quarterly."""
    d = C.policy_panel()
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(FIG_W, 4.4), sharex=True, gridspec_kw=dict(hspace=0.3))
    fig.subplots_adjust(left=0.09, right=0.82, top=0.94, bottom=0.07)
    for ax in (a1, a2):
        _grid(ax)
    a1.axhline(0, color=MUTED, lw=0.7, dashes=(1, 2), zorder=2)
    a1.axhline(1, color=MUTED, lw=0.6, dashes=(1, 2), zorder=2)
    end = pd.Timestamp("2026-12-31")
    ends_r, ends_a = {}, {}
    for c in C.COUNTRIES:
        idx, v = d["rates"][c]
        t = idx.to_timestamp() + pd.Timedelta(days=14)
        kw = dict(STYLE[c])
        if "marker" in kw:
            kw["markevery"] = 12
        a1.plot(t, v, zorder=5 if c == "US" else 4, **kw)
        ends_r[c] = v[-1]
        qi, a = d["assets"][c]
        tq = qi.to_timestamp() + pd.Timedelta(days=45)
        kw = dict(STYLE[c])
        if "marker" in kw:
            kw["markevery"] = 4
        a2.plot(tq, a, zorder=5 if c == "US" else 4, **kw)
        ends_a[c] = a[-1]
    for ax, ends, gap in ((a1, ends_r, 0.72), (a2, ends_a, 12.0)):
        for c, y in _spread(ends, gap).items():
            _text(ax, end + pd.Timedelta(days=60), y, NAMES[c], STYLE[c]["color"], size=7.6, clip_on=False)
    _text(a1, pd.Timestamp("2014-01-01"), 1.12, "1%", MUTED, va="bottom", weight="normal", size=7.6)
    a1.set_ylim(-1.2, 6.2)
    a1.set_ylabel(T("政策利率，%", "policy rate, %"))
    _title(a1, T("(a) 2009 年年中都已在 1% 或更低，两家后来降到零以下", "(a) All at 1% or below by mid-2009; two went below zero"))
    a2.set_ylim(0, 150)
    a2.set_ylabel(T("总资产占 GDP，%", "total assets, % of GDP"))
    ratio = min(r for _, r in C.measures()["ratios"].values())
    floor = int(ratio * 10) / 10
    _title(a2, T(f"(b) 总资产占 GDP 的比例，都在 2006 年底的 {floor:.1f} 倍以上",
                 f"(b) Each ratio is now over {floor:.1f} times its level at the end of 2006"))
    a2.set_xlim(pd.Timestamp("2005-10-01"), end)
    a2.set_xticks([pd.Timestamp(f"{y}-01-01") for y in range(2006, 2027, 4)])
    a2.set_xticklabels([str(y) for y in range(2006, 2027, 4)])
    # the titles
    m = C.measures()
    assert max(m["first1"].values()) <= "2009-06" and m["japan_max"] <= 1
    for c in ("XM", "US", "GB", "CH", "JP"):                       # the "1%" label in 2014 is clear of every line
        idx, v = d["rates"][c]
        w = v[(idx >= pd.Period("2013-10", "M")) & (idx <= pd.Period("2015-06", "M"))]
        assert np.all(np.isnan(w) | (w < 0.9)), c
    neg = sorted(c for c in C.COUNTRIES if np.nanmin(d["rates"][c][1]) < 0)
    assert neg == ["CH", "JP"], neg
    assert all(np.nanmax(v) < 6.2 for _, v in d["rates"].values()) and all(np.nanmin(v) > -1.2 for _, v in d["rates"].values())
    assert all(a.max() < 150 for _, a in d["assets"].values()) and floor == 2.8 <= ratio
    return fig
