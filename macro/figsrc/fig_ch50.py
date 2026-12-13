"""Figures for Chapter 50 (政府预算约束：李嘉图等价与不愉快的算术).

Style as in fig_ch49.py (docs/STYLE.md §7): bold "(a) …" titles that state the point, direct labels in the colour of
their series, no legends. Debt is FISCAL, inflation PRICE, interest rates MONEY; the second series of a panel (the loose
policy, the growth of GDP, the surplus term) is AMBER (dashed, squares), as STYLE §7.1 asks; the second solution of
the tight policy and the reference lines are MUTED.
All numbers come from checks/check_ch50.py: Sargent and Wallace's example solved with scipy.optimize.fsolve (sw()),
the decomposition of the American debt of ex:budget-us (us(), decomposition()) and AMECO's Italian series (italy()).
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "checks"))
import check_ch50 as C
from style import (
    AMBER,
    FIG_W,
    FISCAL,
    INK,
    LIGHT,
    MONEY,
    MUTED,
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


# ---------------------------------------------------------------------------------------------------
@figure("budget_sw")
def budget_sw():
    """Sargent and Wallace (1981), the example of their second section, solved with scipy.optimize.fsolve: (a) the
    inflation p(t+1)/p(t) - 1 of periods 1-10 under the tight (theta = .106) and the loose (theta = .120) policy, the
    second solution of the tight policy dotted; (b) the real debt per capita b(t)."""
    S = C.sw()
    t = np.arange(1, C.SW["T"] + 1)
    tight, loose, other = S["tight"], S["loose"], S["tight2"]
    assert (tight["x"] > loose["x"]).all() and tight["b"][-1] > loose["b"][-1]
    assert round(tight["b"][-1], 4) == C.table("sw_tbtable")[-1] and round(loose["b"][-1], 4) == C.table("sw_lbtable")[-1]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(FIG_W, 2.7))
    fig.subplots_adjust(left=0.075, right=0.99, top=0.89, bottom=0.15, wspace=0.26)
    for ax in (a1, a2):
        _grid(ax, "y")
        ax.set_xlim(0.5, 10.6)
        ax.set_xticks(range(1, 11))
        ax.set_xlabel(T("期 t", "period t"))
    a2.set_xlim(0.5, 11.9)

    pi = lambda s: 100 * (s["x"] - 1)                                               # noqa: E731
    a1.plot(t, pi(other), color=MUTED, lw=1.1, ls=(0, (1, 1.6)), zorder=3)
    a1.plot(t, pi(tight), color=PRICE, lw=2.0, zorder=5, **DOT)
    a1.plot(t, pi(loose), color=AMBER, lw=2.0, zorder=4, **SQUARE, **DASH)
    _text(a1, 1.0, pi(tight)[0] + 0.25, T("紧：θ = 10.6%", "tight: θ = 10.6%"), PRICE, va="bottom", weight="bold")
    _text(a1, 5.8, 6.6, T("松：θ = 12.0%", "loose: θ = 12.0%"), AMBER, ha="right", weight="bold")
    _text(a1, 1.0, pi(other)[0] - 0.3, T("紧的政策的\n另一个均衡", "tight: another\nequilibrium"), MUTED,
          va="top", size=7.6)
    _text(a1, 10.4, pi(tight)[-1] + 0.25, f"{pi(tight)[-1]:.2f}", PRICE, ha="right", va="bottom", size=7.6)
    _text(a1, 10.0, pi(loose)[-1] - 0.3, f"{pi(loose)[-1]:.2f}", AMBER, ha="center", va="top", size=7.6)
    a1.set_ylim(4.5, 9.5)
    a1.set_ylabel(T("通胀率（%）", "inflation (%)"))
    _title(a1, T("(a) 紧的政策每一期的通胀都更高", "(a) Tight money: higher inflation throughout"))

    a2.plot(t, other["b"], color=MUTED, lw=1.1, ls=(0, (1, 1.6)), zorder=3)
    a2.plot(t, tight["b"], color=FISCAL, lw=2.0, zorder=5, **DOT)
    a2.plot(t, loose["b"], color=AMBER, lw=2.0, zorder=4, **SQUARE, **DASH)
    _text(a2, 10.25, tight["b"][-1] + 0.006, f"{tight['b'][-1]:.4f}", FISCAL, size=7.6)
    _text(a2, 10.25, loose["b"][-1] - 0.006, f"{loose['b'][-1]:.4f}", AMBER, size=7.6)
    _text(a2, 4.6, 0.28, T("紧的政策", "tight"), FISCAL, ha="right", weight="bold")
    _text(a2, 6.2, 0.21, T("松的政策", "loose"), AMBER, weight="bold")
    a2.set_ylim(0, 0.52)
    a2.set_ylabel(T("人均实际债务", "real debt per capita"))
    _title(a2, T("(b) 紧的政策第 10 期的债务更多", "(b) More debt at period 10"))
    return fig


@figure("budget_us")
def budget_us():
    """ERP 2000: (a) the federal debt held by the public as percent of GDP (B-77), fiscal years 1946-1985; (b) the
    cumulative decomposition of ex:budget-us, 1947-1974: the change of the ratio, the primary-surplus term and the
    i - g term (the residual is the difference)."""
    U, X = C.us(), C.decomposition()
    y0, y1 = C.DECOMP
    cum = 100 * X[["change", "primary", "ig"]].cumsum()
    assert U["debt_public_pct_gdp"].idxmin() == y1 and cum.loc[y1, "ig"] < cum.loc[y1, "primary"] < 0
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(FIG_W, 2.7))
    fig.subplots_adjust(left=0.085, right=0.99, top=0.89, bottom=0.12, wspace=0.27)

    _grid(a1, "y")
    yrs = U.index.values
    a1.axvspan(y0, y1, color=tint(FISCAL, 0.07), lw=0, zorder=1)
    a1.plot(yrs, U["debt_public_pct_gdp"], color=FISCAL, lw=2.0, zorder=4)
    for y, va, dy in ((y0, "bottom", 3), (y1, "top", -3), (1985, "bottom", 3)):
        v = U.loc[y, "debt_public_pct_gdp"]
        a1.plot([y], [v], ls="none", color=FISCAL, zorder=6, **DOT)
        _text(a1, y + (0.8 if y == y0 else 0), v + dy, f"{v:.1f}", FISCAL, ha="left" if y == y0 else "center", va=va,
              size=7.6)
    _text(a1, (y0 + y1) / 2, 75, T(f"{y0}—{y1}\n例题的时期", f"{y0}–{y1}:\nthe example"), FISCAL, ha="center",
          size=7.6)
    a1.set_xlim(1944.5, 1986.5)
    a1.set_xticks(range(1950, 1990, 10))
    a1.set_ylim(0, 120)
    a1.set_ylabel(T("占 GDP 的百分比", "percent of GDP"))
    _title(a1, T("(a) 到 1974 年，债务率总体下降", "(a) Overall, the ratio fell until 1974"))

    _grid(a2, "y")
    a2.axhline(0, color=MUTED, lw=0.7, zorder=2)
    cy = cum.index.values
    a2.plot(cy, cum["change"], color=INK, lw=1.4, zorder=5)
    a2.plot(cy, cum["ig"], color=MONEY, lw=2.0, zorder=4)
    a2.plot(cy, cum["primary"], color=AMBER, lw=2.0, zorder=4, **DASH)
    for col, color in (("change", INK), ("ig", MONEY), ("primary", AMBER)):
        v = cum.loc[y1, col]
        _text(a2, y1 + 0.6, v, f"{v:.1f}".replace("-", "−"), color, size=7.6)
    _text(a2, 1948.5, -66, T("实际的变化", "actual change"), INK, va="top", weight="bold")
    _text(a2, 1962, cum.loc[1962, "ig"] + 4, T("i − g 一项", "i − g term"), MONEY, va="bottom", weight="bold")
    _text(a2, 1956, -13, T("基本盈余一项", "primary surplus"), AMBER, va="bottom", weight="bold")
    a2.set_xlim(1946, 1979)
    a2.set_xticks(range(1950, 1980, 10))
    a2.set_ylim(-95, 5)
    a2.set_ylabel(T("累计，百分点", "cumulative, points"))
    _title(a2, T("(b) 大部分来自利率低于增长", "(b) Most of it: interest below growth"))
    return fig


@figure("budget_italy")
def budget_italy():
    """AMECO, Italy 1970-1998: (a) general government debt, percent of GDP (UDGG), 1981 and 1994 marked; (b) the
    nominal long-term interest rate (ILN) and the growth of nominal GDP (from UVGD), the years in which the rate
    exceeds growth tinted."""
    I = C.italy()
    yrs = I.index.values
    above = I["long_rate_pct"] > I["g_pct"]
    assert not above.loc[:1981].any() and list(I.index[~above & (I.index > 1981)]) == [1988]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(FIG_W, 2.7), sharex=True)
    fig.subplots_adjust(left=0.085, right=0.99, top=0.89, bottom=0.12, wspace=0.27)
    for ax in (a1, a2):
        _grid(ax, "y")
        ax.axvline(1981, color=MUTED, lw=0.8, ls=(0, (3, 2)), zorder=2)
        ax.set_xlim(1969, 1999)
        ax.set_xticks(range(1970, 2000, 10))

    a1.plot(yrs, I["debt_pct_gdp"], color=FISCAL, lw=2.0, zorder=4)
    for y, dx, ha in ((1981, 0.6, "left"), (1994, -0.6, "right")):
        v = I.loc[y, "debt_pct_gdp"]
        a1.plot([y], [v], ls="none", color=FISCAL, zorder=6, **DOT)
        _text(a1, y + dx, v + 3, f"{v:.1f}", FISCAL, ha=ha, va="bottom", size=7.6)
    _text(a1, 1981.5, 20, T("1981 年\n离婚", "1981:\ndivorce"), MUTED, size=7.6)
    a1.set_ylim(0, 130)
    a1.set_ylabel(T("占 GDP 的百分比", "percent of GDP"))
    _title(a1, T("(a) 离婚以后，债务率翻了一番", "(a) After the divorce the ratio doubled"))

    for y in I.index[above]:
        a2.axvspan(y - 0.5, y + 0.5, color=tint(MONEY, 0.08), lw=0, zorder=1)
    a2.plot(yrs, I["long_rate_pct"], color=MONEY, lw=2.0, zorder=5)
    a2.plot(yrs, I["g_pct"], color=AMBER, lw=2.0, zorder=4, **DASH)
    _text(a2, 1975.6, I.loc[1975, "long_rate_pct"] - 1.2, T("长期国债收益率", "long-term yield"), MONEY, va="top",
          weight="bold")
    _text(a2, 1969.4, 29.5, T("名义 GDP 增长率", "nominal GDP growth"), AMBER, weight="bold")
    _text(a2, 1990, 29.5, T("浅色：收益率高于增长率", "shaded: yield above growth"), MONEY, ha="center", size=7.6)
    a2.set_ylim(0, 32)
    a2.set_yticks(range(0, 31, 5))
    a2.set_ylabel("%")
    _title(a2, T("(b) 1982 年以后收益率高于增长", "(b) From 1982 the yield exceeds growth"))
    return fig
