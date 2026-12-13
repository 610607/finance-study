"""Figures for Chapter 52 (恶性通胀怎样开始、怎样结束).

Style as in fig_ch51.py (docs/STYLE.md §7): bold "(a) …" titles that state the point, direct labels in the colour of
their series, no legends. The countries keep one colour: Bolivia FISCAL, Israel MONEY, Argentina PRICE, Brazil OUTPUT,
Peru AMBER (dashed), Nicaragua MUTED; Zimbabwe PRICE and Venezuela MONEY in panel (b). Inflation is drawn on log(1 + π)
with the ticks labelled in per cent. In Cagan's model the seigniorage curve is FISCAL and the deficit MUTED; the paths
of expected inflation are MONEY for β = 0.1 (solid) and AMBER for β = 0.3 (dashed).
All numbers come from checks/check_ch52.py: the IMF's WEO (cpi()), the World Bank's deflator for Argentina
(deflator()), IBGE's IPCA (ipca()), and Cagan's model (seigniorage(), steady() with scipy.optimize.brentq, paths()
with scipy.integrate.solve_ivp).
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "checks"))
import check_ch52 as C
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

DOT = dict(marker="o", ms=4.6, mec="white", mew=0.6)
DASH = dict(dashes=(4, 2))
COUNTRY = {"BOL": (FISCAL, T("玻利维亚", "Bolivia")), "ISR": (MONEY, T("以色列", "Israel")),
           "ARG": (PRICE, T("阿根廷（平减指数）", "Argentina (deflator)")), "BRA": (OUTPUT, T("巴西", "Brazil")),
           "PER": (AMBER, T("秘鲁", "Peru")), "NIC": (MUTED, T("尼加拉瓜", "Nicaragua")),
           "ZWE": (PRICE, T("津巴布韦", "Zimbabwe")), "VEN": (MONEY, T("委内瑞拉", "Venezuela"))}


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


def _pct(v: float) -> str:
    """A tick label in per cent: '10%', '1,000%', '10⁵%'."""
    if v < 1e5:
        return f"{v:,.0f}%"
    sup = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")
    return f"10{str(int(round(np.log10(v)))).translate(sup)}%"


def _log_axis(ax, ticks, lo=0.95, hi=None):
    """The vertical axis on log(1 + π), labelled in per cent."""
    ax.set_yscale("log")
    ax.set_yticks([1 + t / 100 for t in ticks])
    ax.set_yticklabels([_pct(t) for t in ticks])
    ax.minorticks_off()
    ax.set_ylim(lo, hi)


def _series(cc: str, years) -> np.ndarray:
    """Annual inflation, per cent: the WEO's consumer prices; Argentina's GDP deflator (the WEO starts in 1998)."""
    if cc == "ARG":
        return np.array([C.deflator()[y] for y in years], dtype=float)
    return np.array([C.cpi(cc, y) for y in years], dtype=float)


def _line(ax, x, y, cc, lw=1.8):
    color, _ = COUNTRY[cc]
    thin = color == MUTED
    ax.plot(x, 1 + y / 100, color=color, lw=1.1 if thin else lw, zorder=3 if thin else 4,
            **(DASH if cc == "PER" else {}))


# ---------------------------------------------------------------------------------------------------
@figure("hyper_peaks")
def hyper_peaks():
    """Annual inflation on log(1 + π): (a) Bolivia, Israel, Argentina (GDP deflator), Brazil, Peru and Nicaragua,
    1980-1996; (b) Zimbabwe and Venezuela, 2000-2022."""
    ya = np.arange(1980, 1997)
    first = {}                                     # the first year from which inflation stays below 100% for good
    for cc in ("BOL", "ISR", "ARG", "BRA", "PER", "NIC"):
        v = _series(cc, ya)
        first[cc] = next(int(y) for k, y in enumerate(ya) if (v[k:] < 100).all())
    assert first["BOL"] == 1987 and first["ISR"] == 1986
    assert all(1990 <= first[cc] <= 1995 for cc in ("ARG", "BRA", "PER", "NIC")), first
    yb = np.arange(2000, 2023)
    assert int(yb[np.argmax(_series("ZWE", yb))]) == 2008 and int(yb[np.argmax(_series("VEN", yb))]) == 2018

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(FIG_W, 3.0), gridspec_kw=dict(width_ratios=(1.3, 1)))
    fig.subplots_adjust(left=0.105, right=0.99, top=0.89, bottom=0.09, wspace=0.22)

    _grid(a1, "y")
    for cc in ("NIC", "PER", "BRA", "ARG", "ISR", "BOL"):
        x = ya[1:] if cc == "ISR" else ya          # the WEO's Israel of 1980 is out of line with the World Bank's
        _line(a1, x, _series(cc, x), cc)
    for cc, x, y, ha in (("BOL", 1985.3, 11749.6 * 1.25, "left"), ("NIC", 1986.6, 13109.5 * 1.6, "right"),
                         ("PER", 1990.4, 7481.7 * 1.25, "left"), ("BRA", 1993.4, 2075.8 * 2.3, "left"),
                         ("ARG", 1980.2, 2600, "left"), ("ISR", 1980.2, 116.8 * 2.3, "left")):
        color, name = COUNTRY[cc]
        name = T("阿根廷\n（平减指数）", "Argentina\n(deflator)") if cc == "ARG" else name
        _text(a1, x, 1 + y / 100, name, color, ha=ha, weight="normal" if color == MUTED else "bold", size=7.6)
    a1.set_xlim(1979.5, 1996.5)
    a1.set_xticks(range(1980, 1997, 5))
    _log_axis(a1, (10, 100, 1000, 10000), hi=1 + 40000 / 100)
    _title(a1, T("(a) 玻利维亚与以色列先降下来", "(a) Bolivia and Israel came down first"))

    _grid(a2, "y")
    for cc in ("VEN", "ZWE"):
        _line(a2, yb, _series(cc, yb), cc)
    for cc, yr, dx, ha in (("ZWE", 2008, 0.7, "left"), ("VEN", 2018, -0.7, "right")):
        color, name = COUNTRY[cc]
        v = C.cpi(cc, yr)
        a2.plot([yr], [1 + v / 100], ls="none", color=color, zorder=6, **DOT)
        _text(a2, yr + dx, 1 + v / 100, T(f"{name} {yr} 年\n{v:,.0f}%", f"{name} {yr}\n{v:,.0f}%"), color, ha=ha,
              weight="bold", size=7.6)
    a2.set_xlim(1999.5, 2022.5)
    a2.set_xticks(range(2000, 2023, 5))
    _log_axis(a2, (10, 1000, 1e5, 1e7, 1e9), hi=1 + 1e9 / 100)
    _title(a2, T("(b) 2008 与 2018 年的两个高峰", "(b) Two peaks: 2008 and 2018"))
    return fig


@figure("hyper_cagan")
def hyper_cagan():
    """Cagan's model with Germany's α = 5.46 and exp(γ) = 1: (a) steady-state seigniorage S(π) = π exp(−απ) against
    monthly inflation as a simple rate, the deficit of 4% and its two steady states, the maximum at π = 1/α; (b) the
    paths of expected inflation of the deeper box for β = 0.1 and 0.3 from 30% and 70% a month."""
    E = C.example()
    a, d = E["a"], C.DEFICIT
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(FIG_W, 2.8))
    fig.subplots_adjust(left=0.075, right=0.985, top=0.89, bottom=0.15, wspace=0.26)

    _grid(a1)
    p = np.linspace(0, np.log1p(1.3), 400)
    a1.plot(C.simple(p), 100 * C.seigniorage(p, a), color=FISCAL, lw=2.0, zorder=4)
    a1.axhline(100 * d, color=MUTED, lw=1.0, ls=(0, (3, 2)), zorder=3)
    for q, dy, va in ((E["lo"], -0.45, "top"), (E["hi"], 0.3, "bottom")):
        a1.plot([C.simple(q)], [100 * d], ls="none", color=FISCAL, zorder=6, **DOT)
        _text(a1, C.simple(q) + 2.5, 100 * d + dy, f"{C.simple(q):.1f}%", FISCAL, va=va, size=7.6)
    top = C.simple(E["top"])
    a1.plot([top], [100 * E["smax"]], ls="none", color=INK, zorder=6, **DOT)
    _text(a1, top + 3, 100 * E["smax"] + 0.15, T(f"最高 {100 * E['smax']:.2f}%（月通胀 {top:.1f}%）",
                                                    f"maximum {100 * E['smax']:.2f}% (at {top:.1f}%)"),
          INK, va="bottom", size=7.6)
    _text(a1, 128, 100 * d + 0.25, T("赤字 4%", "deficit 4%"), MUTED, ha="right", va="bottom", weight="bold", size=7.6)
    _text(a1, 60, 1.2, T("铸币税 S(π)", "seigniorage S(π)"), FISCAL, weight="bold")
    a1.set_xlim(0, 130)
    a1.set_ylim(0, 8.2)
    a1.set_xlabel(T("月通胀（%）", "monthly inflation (%)"))
    a1.set_ylabel("%")
    _title(a1, T("(a) 同一个 4% 的赤字，两个稳态", "(a) One deficit of 4%, two steady states"))

    _grid(a2)
    P = C.paths()
    lo, hi = C.simple(E["lo"]), C.simple(E["hi"])
    for (b, s), (t, y) in P.items():
        color, style = (MONEY, {}) if b == C.BETAS[0] else (AMBER, DASH)
        a2.plot(t, y, color=color, lw=1.9 if b == C.BETAS[0] else 1.6, zorder=4, **style)
        a2.plot([0], [100 * s], ls="none", color=INK, zorder=6, **DOT)
    a2.axhline(lo, color=MUTED, lw=0.7, ls=(0, (1, 1.5)), zorder=2)
    a2.axhline(hi, color=MUTED, lw=0.7, ls=(0, (1, 1.5)), zorder=2)
    _text(a2, 47.5, lo + 1.2, f"{lo:.1f}%", MUTED, ha="right", va="bottom", size=7.6)
    _text(a2, 47.5, hi + 1.2, f"{hi:.1f}%", MUTED, ha="right", va="bottom", size=7.6)
    _text(a2, 9, 18, T("β = 0.1", "β = 0.1"), MONEY, weight="bold")
    _text(a2, 5.5, 85, T("β = 0.1：一路上升 ↑", "β = 0.1: explodes ↑"), MONEY, weight="bold", size=7.6)
    _text(a2, 9, 63, T("β = 0.3", "β = 0.3"), AMBER, weight="bold")
    a2.set_xlim(0, 48)
    a2.set_xticks(range(0, 49, 12))
    a2.set_ylim(0, 92)
    a2.set_xlabel(T("月", "months"))
    a2.set_ylabel(T("预期月通胀（%）", "expected monthly inflation (%)"))
    _title(a2, T("(b) 预期调整得快，高的稳态反而稳定", "(b) Fast expectations make the high state stable"))
    return fig


@figure("hyper_brazil")
def hyper_brazil():
    """IBGE's IPCA, monthly change, January 1980 to December 1996, on log(1 + π); the Cruzado plan (end of February
    1986), the Collor plan (March 1990) and the Real plan (announced 28 February 1994, the real issued 1 July 1994)."""
    s = C.ipca().loc["198001":"199612"].astype(float)
    x = np.array([int(k[:4]) + (int(k[4:]) - 0.5) / 12 for k in s.index])
    assert s.loc["198701":"198712"].max() > 10 and s.loc["199005":"199012"].max() > 10   # back after Cruzado and Collor
    assert s.loc["199408":"199612"].max() < 5                                           # not after the Real
    fig, ax = plt.subplots(figsize=(FIG_W, 2.5))
    fig.subplots_adjust(left=0.085, right=0.99, top=0.88, bottom=0.11)
    _grid(ax, "y")
    for when, name, side in ((1986 + 2 / 12, T("克鲁扎多", "Cruzado"), -1), (1990 + 2.5 / 12, T("科洛尔", "Collor"), 1),
                             (1994 + 2 / 12, T("雷亚尔计划宣布", "Real announced"), -1),
                             (1994 + 6 / 12, T("雷亚尔发行", "real issued"), 1)):
        ax.axvline(when, color=MUTED, lw=0.8, ls=(0, (3, 2)), zorder=2)
        _text(ax, when + 0.12 * side, 1 + 70 / 100, name, MUTED, ha="left" if side > 0 else "right", size=7.6)
    ax.plot(x, 1 + s.values / 100, color=OUTPUT, lw=1.6, zorder=4)
    ax.set_xlim(1980, 1997)
    ax.set_xticks(range(1980, 1997, 2))
    _log_axis(ax, (0, 10, 20, 50, 100), lo=0.99, hi=1 + 110 / 100)
    _title(ax, T("前两次计划以后月通胀又回到 10% 以上，雷亚尔计划以后没有",
                 "Monthly inflation came back above 10% after the first two plans, not after the Real"))
    return fig
