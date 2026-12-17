"""Figures for Chapter 73 (疫情冲击与财政应对).

Style as in fig_ch72.py (docs/STYLE.md §7): bold titles that state the point, direct labels in the colour of their
series, no legends. Income is MONEY, the saving rate PRICE, short-time work OUTPUT (the labour market, as the real economy); the second series of a panel is
AMBER, dashed (4, 2) with squares; a third series of the same unit is a light tint of the first colour, thin
(STYLE §7.1). Reference lines are MUTED and dotted.
All numbers come from checks/check_ch73.py: income_panel() and saving_panel() (BEA, NIPA table 2.6, snapshot
pandemic_series), unemployment_panel() (Eurostat, une_rt_m) and kurzarbeit_panel() (Statistik der Bundesagentur für
Arbeit). Every title is asserted against the numbers it describes.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "checks"))
import check_ch73 as C
from style import AMBER, FIG_W, LIGHT, MONEY, MUTED, OUTPUT, PRICE, T, clean_axes, figure, halo, tint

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


@figure("pan_us")
def pan_us():
    """(a) Personal income (MONEY), wages and salaries (AMBER dashed with squares) and government social benefits to
    persons (a light tint of MONEY, thin), trillions of dollars at annual rates, January 2019 to December 2023.
    (b) The personal saving rate (PRICE), with a dotted line at its value of February 2020."""
    a, b = C.income_panel(), C.saving_panel()
    light = tint(MONEY, 0.5)
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(FIG_W, 4.6), gridspec_kw=dict(hspace=0.5))
    fig.subplots_adjust(left=0.09, right=0.84, top=0.94, bottom=0.07)
    # (a) income and its parts
    _grid(a1)
    x = np.array([C.month_value(m) for m in a["months"]])
    inc, wag, ben = a["income"], a["wages"], a["benefits"]
    a1.plot(x, inc, color=MONEY, lw=1.6, zorder=6)
    a1.plot(x, wag, lw=1.3, ms=2.0, mec="white", mew=0.3, markevery=3, zorder=5, **SECOND)
    a1.plot(x, ben, color=light, lw=1.1, zorder=4)
    for s, v, col in ((T("个人收入", "personal income"), inc[-1], MONEY), (T("工资", "wages"), wag[-1], AMBER),
                      (T("社会福利", "social benefits"), ben[-1], light)):
        _text(a1, x[-1] + 0.15, v, s, col, clip_on=False)
    a1.set_xlim(2019, 2024)
    a1.set_xticks(range(2019, 2025))
    a1.set_ylim(0, 27)
    a1.set_yticks(range(0, 26, 5))
    a1.set_ylabel(T("万亿美元，折年率", "$ trillion, annual rate"))
    feb, apr = a["months"].index("2020-02"), a["months"].index("2020-04")
    wfall = -C.growth(wag[feb], wag[apr])
    assert round(wfall, 1) == 10.5 and 1.95 < ben[apr] / ben[feb] < 2.1 and inc[apr] > inc[feb]
    _title(a1, T(f"(a) 2020 年 4 月，工资少了 {wfall:.1f}%，福利翻了一番，收入反而多了",
                 f"(a) In April 2020 wages fell {wfall:.1f}%, benefits doubled and income rose"))
    assert inc.max() < 27 and inc[-1] - wag[-1] > 3 and wag[-1] - ben[-1] > 3     # the end labels stay apart
    # (b) the saving rate
    _grid(a2)
    xs = np.array([C.month_value(m) for m in b["months"]])
    r = b["rate"]
    a2.axhline(b["feb2020"], **DOT)
    _text(a2, 2022.1, b["feb2020"] + 1.2, T("2020 年 2 月 7.5%", "February 2020, 7.5%"), MUTED, weight="normal",
          size=7.6, va="bottom")
    assert r[b["months"].index("2022-01"):b["months"].index("2023-12") + 1].max() < b["feb2020"]   # the label is clear
    a2.plot(xs, r, color=PRICE, lw=1.5, zorder=6)
    k, j = int(np.argmax(r)), int(np.argmin(r))
    for i, dy in ((k, 2.4), (j, -2.6)):
        a2.plot([xs[i]], [r[i]], ls="none", marker="o", ms=3.6, color=PRICE, mec="white", mew=0.5, zorder=7)
        _text(a2, xs[i], r[i] + dy, f"{r[i]:.1f}", PRICE, ha="center")
    a2.set_xlim(2019, 2024)
    a2.set_xticks(range(2019, 2025))
    a2.set_ylim(-2, 37)
    a2.set_yticks(range(0, 36, 10))
    a2.set_ylabel(T("占可支配收入的 %", "% of disposable income"))
    assert b["months"][k] == "2020-04" and b["months"][j] == "2022-06" and b["feb2020"] == 7.5
    _title(a2, T(f"(b) 储蓄率 2020 年 4 月升到 {r[k]:.1f}%，2022 年 6 月降到 {r[j]:.1f}%",
                 f"(b) The saving rate rose to {r[k]:.1f}% in April 2020 and fell to {r[j]:.1f}% in June 2022"))
    assert r.max() + 2.4 < 37 and r.min() - 2.6 > -2
    return fig


@figure("pan_jobs")
def pan_jobs():
    """(a) The unemployment rates of the United States (MONEY) and Germany (AMBER dashed with squares), seasonally
    adjusted, January 2019 to December 2023. (b) Short-time workers in Germany, all kinds, millions, January 2008 to
    May 2026 (OUTPUT), with dotted lines at May 2009 and April 2020."""
    a, b = C.unemployment_panel(), C.kurzarbeit_panel()
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(FIG_W, 4.6), gridspec_kw=dict(hspace=0.5))
    fig.subplots_adjust(left=0.09, right=0.84, top=0.94, bottom=0.07)
    # (a) unemployment
    _grid(a1)
    x = np.array([C.month_value(m) for m in a["months"]])
    us, de = a["us"], a["de"]
    a1.plot(x, us, color=MONEY, lw=1.6, zorder=6)
    a1.plot(x, de, lw=1.3, ms=2.0, mec="white", mew=0.3, markevery=3, zorder=5, **SECOND)
    _text(a1, x[-1] + 0.15, us[-1] + 0.9, T("美国", "United States"), MONEY, clip_on=False)
    _text(a1, x[-1] + 0.15, de[-1] - 0.9, T("德国", "Germany"), AMBER, clip_on=False)
    a1.set_xlim(2019, 2024)
    a1.set_xticks(range(2019, 2025))
    a1.set_ylim(0, 16.5)
    a1.set_yticks(range(0, 16, 5))
    a1.set_ylabel(T("劳动力的 %", "% of labour force"))
    feb = a["months"].index("2020-02")
    after = slice(feb + 1, None)
    rise_us, rise_de = us[after].max() - us[feb], de[after].max() - de[feb]
    assert round(rise_us, 1) == 11.3 and round(rise_de, 1) == 0.6 and a["months"][feb + 1 + int(np.argmax(us[after]))] == "2020-04"
    _title(a1, T(f"(a) 美国的失业率升了 {rise_us:.1f} 个百分点，德国最多升了 {rise_de:.1f} 个",
                 f"(a) US unemployment rose {rise_us:.1f} points, Germany's at most {rise_de:.1f}"))
    assert abs((us[-1] + 0.9) - (de[-1] - 0.9)) > 1.2                       # the end labels stay apart
    # (b) short-time work
    _grid(a2)
    xk = np.array([C.month_value(m) for m in b["months"]])
    w = b["workers"]
    for m in b["marks"]:
        a2.axvline(C.month_value(m), **DOT)
    a2.plot(xk, w, color=OUTPUT, lw=1.5, zorder=6)
    i09, i20 = b["months"].index("2009-05"), b["months"].index("2020-04")
    for i, s in ((i09, T(f"2009 年 5 月\n{w[i09]:.2f}", f"May 2009\n{w[i09]:.2f}")),
                 (i20, T(f"2020 年 4 月\n{w[i20]:.2f}", f"April 2020\n{w[i20]:.2f}"))):
        a2.plot([xk[i]], [w[i]], ls="none", marker="o", ms=3.6, color=OUTPUT, mec="white", mew=0.5, zorder=7)
        _text(a2, xk[i] + 0.35, w[i] + (0.3 if i == i09 else -0.2), s, OUTPUT, va="bottom" if i == i09 else "top")
    a2.set_xlim(2007.6, 2026.6)
    a2.set_xticks(range(2008, 2027, 3))
    a2.set_ylim(0, 6.6)
    a2.set_yticks(range(0, 7, 2))
    a2.set_ylabel(T("百万人", "millions"))
    ratio = w[i20] / w[i09]
    assert int(np.argmax(w)) == i20 and int(np.argmax(w[:b["months"].index("2019-12") + 1])) == i09
    assert round(ratio, 1) == 4.1 and round(w[i20] * 100, 1) == 600.7
    _title(a2, T(f"(b) 德国 2020 年 4 月有 {w[i20] * 100:.1f} 万人领短时工作津贴，是 2009 年高峰的 {ratio:.1f} 倍",
                 f"(b) {w[i20]:.2f} million German workers on short-time work in April 2020, {ratio:.1f} times the "
                 f"2009 peak"))
    assert w.max() < 6.6
    return fig
