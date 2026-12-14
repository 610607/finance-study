"""Figures for Chapter 54 (新凯恩斯：名义刚性).

Style as in fig_ch53.py (docs/STYLE.md §7): bold "(a) …" titles that state the point, direct labels in the colour of
their series, no legends. The euro area is MONEY and the United States PRICE in the other figures; in nk_taylor the observed series is INK,
the 3-quarter contracts AMBER (dashed, squares) and the 2-quarter contracts MUTED.
All numbers come from checks/check_ch54.py: Table 2 of Taylor (1980) and statsmodels' arma2ma (taylor_table(),
taylor_ma()), King's model solved with linearsolve (irf()), Table 3 of Dhyne et al. and Table 9 of Fabiani et al.
(table3(), table9()).
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "checks"))
import check_ch54 as C
from style import (
    AMBER,
    FIG_W,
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


@figure("nk_taylor")
def nk_taylor():
    """Taylor (1980), Table 2: the moving-average weights of US unemployment, lags 0-10, observed (males 20 and over,
    1954:1-1976:4) and implied by staggered contracts of 3 and 2 quarters."""
    tb = C.taylor_table()
    q = np.arange(len(tb))
    assert int(tb["obs"].idxmax()) == int(tb["n3"].idxmax()) == 2 and int(tb["n2"].idxmax()) == 1
    fig, ax = plt.subplots(figsize=(FIG_W, 2.7))
    fig.subplots_adjust(left=0.085, right=0.985, top=0.90, bottom=0.15)
    _grid(ax)
    # STYLE.md §7.1: the observed series INK, solid with dots; the second series AMBER, dashed with squares; the third
    # a lighter tone (MUTED)
    ax.plot(q, tb["n2"], color=MUTED, lw=1.2, marker="o", ms=3.0, mec="white", mew=0.5, zorder=3)
    ax.plot(q, tb["n3"], color=AMBER, lw=1.4, dashes=(4, 2), marker="s", ms=3.4, mec="white", mew=0.5, zorder=4)
    ax.plot(q, tb["obs"], color=INK, lw=1.9, marker="o", ms=3.4, mec="white", mew=0.5, zorder=5)
    _text(ax, 4.55, tb["obs"][4] + 0.06, T("观察值", "observed"), INK, va="bottom")
    _text(ax, 3.25, tb["n3"][3] + 0.02, T("3 个季度的合同", "3-quarter contracts"), AMBER, va="bottom")
    _text(ax, 2.75, 0.62, T("2 个季度的合同", "2-quarter contracts"), MUTED, ha="right")
    ax.set_xlim(-0.3, 10.3)
    ax.set_xticks(range(0, 11))
    ax.set_ylim(0, 2.15)
    ax.set_xlabel(T("冲击以后的季度", "quarters after the shock"))
    ax.set_ylabel(T("权重", "weight"))
    assert tb["n3"][3] < tb["obs"][3] and tb["n3"][10] < tb["obs"][10] and tb["n2"][10] < tb["n3"][10]
    _title(ax, T("3 个季度的合同也先升后降，两种合同都比观察值衰减得快",
                 "Three-quarter contracts also rise and then fall; both kinds die out faster than observed"))
    return fig


H_COLOR = {1.0: MONEY, 0.3: AMBER, 0.1: PRICE}


@figure("nk_irf")
def nk_irf():
    """King's model, the euro area's η: (a) the output gap and (b) the price level after nominal income rises 1 %
    for good in quarter 1, for h = 1, 0.3 and 0.1 (per cent of the old path, by quarter)."""
    paths = {h: C.irf(h) for h in C.HS}
    q = np.arange(C.HORIZON)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(FIG_W, 2.8))
    fig.subplots_adjust(left=0.085, right=0.985, top=0.89, bottom=0.15, wspace=0.26)

    _grid(a1)
    a1.axhline(0, color=MUTED, lw=0.7, zorder=2)
    for h, ir in paths.items():
        a1.plot(q, ir["y"], color=H_COLOR[h], lw=1.7, marker="o", ms=2.8, mec="white", mew=0.4, zorder=4)
    for h, yl in ((1.0, -0.01), (0.3, 0.075), (0.1, 0.16)):
        _text(a1, 12.35, yl, f"$h={h:g}$", H_COLOR[h])
    a1.set_xlim(-0.3, 14.6)
    a1.set_xticks(range(0, 13, 2))
    a1.set_ylim(-0.05, 1.05)
    a1.set_xlabel(T("季度", "quarters"))
    a1.set_ylabel("%")
    _title(a1, T("(a) 产出缺口：$h$ 越小，效应越持久", "(a) Output gap: the smaller h, the longer it lasts"))

    _grid(a2)
    a2.axhline(C.SHOCK, color=MUTED, lw=0.8, zorder=2, dashes=(4, 2))
    for h, ir in paths.items():
        a2.plot(q, ir["P"], color=H_COLOR[h], lw=1.7, marker="o", ms=2.8, mec="white", mew=0.4, zorder=4)
    _text(a2, 0.2, C.SHOCK + 0.03, T("名义收入", "nominal income"), MUTED, va="bottom", weight="normal")
    for h, yl in ((1.0, 1.05), (0.3, 0.94), (0.1, 0.84)):
        _text(a2, 12.35, yl, f"$h={h:g}$", H_COLOR[h])
    a2.set_xlim(-0.3, 14.6)
    a2.set_xticks(range(0, 13, 2))
    a2.set_ylim(-0.05, 1.12)
    a2.set_xlabel(T("季度", "quarters"))
    a2.set_ylabel("%")
    _title(a2, T("(b) 价格水平：逐步涨足 1%", "(b) Price level: catches up step by step"))
    assert paths[0.1]["P"].iloc[-1] < paths[0.3]["P"].iloc[-1] < paths[1.0]["P"].iloc[-1] < C.SHOCK
    return fig


KINDS = {"unprocessed": T("未加工食品", "unprocessed food"), "processed": T("加工食品", "processed food"),
         "energy": T("能源", "energy"), "neig": T("非能源工业品", "non-energy industrial goods"),
         "services": T("服务", "services"), "total": T("全部", "all")}
THEORIES = {"implicit": T("隐含合同", "implicit contracts"), "explicit": T("明确合同", "explicit contracts"),
            "cost": T("按成本定价", "cost-based pricing"), "coord": T("协调失败", "coordination failure"),
            "quality": T("以价格判断质量", "judging quality by price"), "temp": T("临时冲击", "temporary shocks"),
            "nonprice": T("改变非价格因素", "change non-price factors"), "menu": T("菜单成本", "menu costs"),
            "info": T("信息成本", "costly information"), "thresh": T("价格门槛", "pricing thresholds")}


@figure("nk_micro")
def nk_micro():
    """(a) The monthly frequency of price changes by product type, the euro area and the US (Dhyne et al., Table 3,
    the 50 products); (b) the euro area's mean scores of ten theories of price stickiness (Fabiani et al., Table 9;
    1 = unimportant, 4 = very important)."""
    t3, t9 = C.table3(), C.table9()
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(FIG_W, 5.0), gridspec_kw=dict(height_ratios=[1, 1.35]))
    fig.subplots_adjust(left=0.215, right=0.975, top=0.95, bottom=0.07, hspace=0.42)

    _grid(a1, "x")
    y = np.arange(len(t3))[::-1]
    bh = 0.38
    a1.barh(y + bh / 2, t3["euro"], height=bh, color=MONEY, zorder=3)
    a1.barh(y - bh / 2, t3["us"], height=bh, color=PRICE, zorder=3)
    for yy, (e, u) in zip(y, t3[["euro", "us"]].to_numpy()):
        a1.text(e + 1.0, yy + bh / 2, f"{e:.1f}", color=MONEY, fontsize=7.0, va="center", zorder=5)
        a1.text(u + 1.0, yy - bh / 2, f"{u:.1f}", color=PRICE, fontsize=7.0, va="center", zorder=5)
    a1.set_yticks(y, [KINDS[k] for k in t3.index])
    a1.tick_params(axis="y", length=0)
    _text(a1, 62, y[0] + 0.32, T("欧元区", "euro area"), MONEY)
    _text(a1, 62, y[0] - 0.32, T("美国", "United States"), PRICE)
    a1.set_xlim(0, 92)
    a1.set_xlabel(T("每月调价的频率（%）", "monthly frequency of price changes (%)"))
    _title(a1, T("(a) 除能源以外，各类价格都是美国调得更勤", "(a) Except for energy, US prices change more often"))

    _grid(a2, "x")
    y = np.arange(len(t9))[::-1]
    colors = [MONEY if k in ("implicit", "explicit", "coord") else PRICE if k in ("menu", "info") else MUTED
              for k in t9.index]
    a2.barh(y, t9.to_numpy() - 1, left=1, height=0.62, color=colors, zorder=3)
    for yy, v, c in zip(y, t9.to_numpy(), colors):
        a2.text(v + 0.03, yy, f"{v:.1f}", color=c, fontsize=7.0, va="center", zorder=5)
    a2.set_yticks(y, [THEORIES[k] for k in t9.index])
    a2.tick_params(axis="y", length=0)
    a2.set_xlim(1, 3.2)
    a2.set_xticks([1, 1.5, 2, 2.5, 3])
    a2.set_xlabel(T("平均得分（1 = 不重要，4 = 很重要）", "mean score (1 = unimportant, 4 = very important)"))
    _title(a2, T("(b) 企业把合同与协调失败排在前面，菜单成本排在后面",
                 "(b) Firms rank contracts and coordination first, menu costs near the bottom"))
    assert t9.idxmax() == "implicit" and t9["menu"] == t9.min()
    return fig
