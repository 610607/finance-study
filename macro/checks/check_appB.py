"""Check Appendix B (符号与数据来源) of zh/appendices.tex: every symbol against the chapters that define it, every count
of the data section against the snapshots' metadata, and the data-sources table against data/SOURCES.md.

    python3 checks/check_appB.py

Inputs
  zh/appendices.tex          Appendix B is the part from \\chapter{符号与数据来源} to the end of the file
  zh/ch...                   the chapters: each meaning the tables give is a chapter's own words (the phrase that
                             defines the symbol there), and each chapter that points to the appendix agrees with it
  data/snapshots/*.json      the metadata of every snapshot: source, url, retrieved, licence, used_in; the documents of
                             the historical snapshots (*_facts) with their url, format and SHA-256
  data/snapshots/*_facts.csv the rows of the historical snapshots
  data/SOURCES.md            the table of sources in use, which must list every snapshot
  ../.gitignore              the snapshots whose licence forbids redistribution

This script

1. checks the table of symbols (tab:app-symbols): each row, its meaning and the chapters named in its last column are
   generated from SYMBOLS, whose phrases must stand in those chapters and contain the row's key words;
2. checks the table of letters with several meanings (tab:app-symbols-reuse) the same way, the conventions against
   the first table, the counts of rows the text gives, and the notation examples of the text;
3. checks the statements of the chapters that point to the appendix (\\appref{app:symbols}, 附录 B);
4. computes the data section from the metadata: the counts of snapshots, documents, rows and formats, the largest
   host of documents, the table of providers (each snapshot of a data series in exactly one group, the counts and the
   chapters generated), the snapshots kept out of the repository, and that data/SOURCES.md lists every snapshot;
5. checks that every number of the text is read (coverage), and the pointers and labels.

Set APPB_TEX to a scratch copy of zh/appendices.tex to run the checks on it (mutation tests).
"""
from __future__ import annotations

import csv
import json
import os
import re
import sys
from collections import Counter
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT  # noqa: E402

TEX = Path(os.environ.get("APPB_TEX", ROOT / "zh" / "appendices.tex"))
START = "\\chapter{符号与数据来源}\\label{app:symbols}"
MATH_START, MATH_STOP = "\\chapter{数学工具}\\label{app:math}", "\\chapter{符号与数据来源}"
SNAPS = ROOT / "data" / "snapshots"
SOURCES_MD = ROOT / "data" / "SOURCES.md"
GITIGNORE = ROOT.parent / ".gitignore"
CN = dict(enumerate("零一二三四五六七八九十", 0)) | {11: "十一", 12: "十二", 13: "十三", 14: "十四", 15: "十五"}


# ---------------------------------------------------------------------------------------------------
# 1. The text
def raw() -> str:
    t = TEX.read_text(encoding="utf-8")
    assert t.count(START) == 1
    return t[t.index(START):]


def tex_text() -> str:
    """Appendix B without its comment lines."""
    return "\n".join(l for l in raw().splitlines() if not l.lstrip().startswith("%"))


def appendix_a() -> str:
    t = TEX.read_text(encoding="utf-8")
    return t[t.index(MATH_START):t.index(MATH_STOP)]


@lru_cache(maxsize=None)
def chapters() -> dict[int, str]:
    """The chapters, by number, without their comment lines."""
    out = {}
    for f in sorted((ROOT / "zh").glob("ch*.tex")):
        n = int(re.match(r"ch(\d+)_", f.name).group(1))
        out[n] = "\n".join(l for l in f.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("%"))
    return out


COVERED: list[str] = []


@lru_cache(maxsize=None)
def L(n: int) -> str:
    """The label of chapter n (ch:slug)."""
    return re.search(r"\\label\{(ch:[a-z0-9]+)\}", chapters()[n]).group(1)


def say(*phrases: str) -> None:
    t = tex_text()
    for s in phrases:
        assert s in t, f"not in the text: {s!r}"
        COVERED.append(s)


def defined(n: int | str, phrase: str, key: str) -> None:
    """Chapter n (or "A", Appendix A) has the phrase, and the phrase holds the key word."""
    src = appendix_a() if n == "A" else chapters()[n]
    assert phrase in src, (n, phrase)
    assert key in phrase, (n, key, phrase)


def chap_list(ns: list[int]) -> str:
    """第 3、5、70 章 (the numbers as the tables print them)."""
    return "第 " + "、".join(str(n) for n in ns) + " 章"


def ranges(ns: list[int]) -> str:
    """3—5、29、30、33: runs of three or more chapters as a range."""
    out, i = [], 0
    while i < len(ns):
        j = i
        while j + 1 < len(ns) and ns[j + 1] == ns[j] + 1:
            j += 1
        if j - i >= 2:
            out.append(f"{ns[i]}—{ns[j]}")
        else:
            out.extend(str(x) for x in ns[i:j + 1])
        i = j + 1
    return "、".join(out)


# ---------------------------------------------------------------------------------------------------
# 2. The table of symbols: symbol cell, meaning cell, and the defining phrases (chapter, phrase, key word of the meaning)
SYMBOLS = [
    ("$Y$", "实际产出", [(8, "$Y$ 是实际产出", "实际产出"), (13, "$Y$ 为实际产出", "实际产出")]),
    ("$C$，$I$，$G$", "消费；投资；政府购买的货物与服务",
     [(2, "$C$ 是消费。$I$ 是投资", "消费"), (2, "$G$ 是政府购买的货物与服务", "政府购买的货物与服务")]),
    ("$\\mathit{EX}$，$\\mathit{IM}$", "出口；进口（$M$ 留给货币存量）",
     [(2, "出口记作 $\\mathit{EX}$，进口记作 $\\mathit{IM}$，把 $M$ 留给货币存量", "留给货币存量")]),
    ("$P$，$\\pi$", "价格水平；通胀率", [(3, "价格水平记作 $P$，通胀率记作 $\\pi$", "通胀率")]),
    ("$i$，$r$", "名义利率；实际利率", [(3, "名义利率记作 $i$，实际利率记作 $r$", "实际利率")]),
    ("$\\E_t$", "以第 $t$ 期的信息为条件的期望", [(3, "$\\E_t$ 是以第 $t$ 期的信息为条件的期望", "以第 $t$ 期的信息为条件的期望")]),
    ("$M$，$V$", "货币存量；流通速度",
     [(4, "式中的 $M$ 是货币存量，与全书的记号相同", "货币存量"), (8, "$V$ 是流通速度", "流通速度")]),
    ("$e$", "名义汇率，即一单位外币折合多少本币；$e$ 上升就是本币贬值",
     [(5, "一单位外币折合多少本币，记作名义汇率 $e$", "一单位外币折合多少本币"),
      (5, "$e$ 上升，一单位外币要用更多的本币来买，就是本币贬值", "本币贬值")]),
    ("$q$", "实际汇率 $q=eP^{f}/P$；$q$ 上升叫实际贬值",
     [(5, "实际汇率 $q=eP^{f}/P$", "实际汇率"), (5, "$q$ 上升叫实际贬值", "上升叫实际贬值")]),
    ("$P^{f}$，$i^{f}$", "外国的价格水平与利率；外国的变量都加上标 f",
     [(5, "外国的变量都加上标 f，如这里的 $P^{f}$ 与后面的利率 $i^{f}$", "外国的变量都加上标 f")]),
    ("$r^{*}$", "中性利率", [(5, "星号留给中性利率 $r^{*}$", "中性利率"), (70, "今天的中央银行讲的中性利率$r^{*}$", "中性利率")]),
    ("$g$", "GDP 的增长率；与利率 $r$ 一起，可以都用名义的，也可以都用实际的",
     [(50, "$r$ 与 $g$ 是利率与 GDP 的增长率，可以都用名义的，也可以都用实际的", "可以都用名义的，也可以都用实际的")]),
    ("$b$，$s$", "债务与 GDP 之比；基本盈余（税收减去不含利息的支出）与 GDP 之比",
     [(50, "记 $b$ 为债务与 GDP 之比", "债务与 GDP 之比"),
      (70, "$s$ 是基本盈余（税收减去不含利息的支出）与 GDP 之比", "基本盈余（税收减去不含利息的支出）与 GDP 之比")]),
    ("$u$，$u^{n}$", "失业率；自然失业率", [(44, "$u_t$记失业率，$u^{n}$记自然失业率", "自然失业率")]),
    ("$y$", "产出缺口",
     [(54, "于是缺口 $y_t=m_t-P_t$", "缺口"), (55, "本书把产出缺口记作 $y$", "产出缺口"),
      (57, "本书的 $y$ 是产出缺口", "产出缺口"), (66, "$y$是产出缺口", "产出缺口")]),
]


def check_symbols() -> None:
    for sym, meaning, defs in SYMBOLS:
        for n, phrase, key in defs:
            defined(n, phrase, key)
            assert key in meaning or key.replace("缺口", "产出缺口") in meaning, (sym, key)
        ns = sorted({n for n, _, _ in defs})
        say(f"{sym} & {meaning} & {chap_list(ns)} \\\\")
    rows = re.findall(r"^(.+?) & .+? & 第 [\d、]+ 章 \\\\$", table("tab:app-symbols"), re.M)
    assert rows == [s for s, _, _ in SYMBOLS], rows
    print(f"ok the table of symbols: {len(SYMBOLS)} rows, each meaning a chapter's own words")


def table(label: str) -> str:
    t = tex_text()
    k = t.index(f"\\label{{{label}}}")
    return t[k:t.index("\\end{table}", k)]


# ---------------------------------------------------------------------------------------------------
# 3. Letters with several meanings: (letter, [(meaning, where, [(chapter or "A", phrase, key)])]); where is "约定" for the
#    convention of the first table, or the chapters
REUSE = [
    ("$\\pi$", [("通胀率", "约定", []),
                ("溢价，即金块的市价超过铸币厂价格的比例", [19],
                 [(19, "本章的 $\\pi$ 专指溢价", "溢价"), (19, "设 $\\pi$ 为金块的市价超过铸币厂", "金块的市价超过铸币厂")]),
                ("正常的利润率", [24], [(24, "$\\pi$ 为正常的利润率", "正常的利润率")])]),
    ("$r$", [("实际利率", "约定", []),
             ("国民收入每年增长的百分比", [34], [(34, "$r$是国民收入每年增长的百分比，不是利率", "国民收入每年增长的百分比")]),
             ("资本的实际回报", [42], [(42, "$r$是资本的实际回报", "资本的实际回报")]),
             ("资本的租金率", [53], [(53, "$r$ 是资本的租金率", "资本的租金率")])]),
    ("$e$", [("名义汇率", "约定", []),
             ("技术冲击", [57], [(57, "$e$ 是技术冲击", "技术冲击")]),
             ("与失业无关的政策意外", [80], [(80, "$e$是与$u$无关的政策意外", "政策意外")])]),
    ("$s$", [("基本盈余与 GDP 之比", "约定", []),
             ("地租", [11], [(11, "本章的 $s$ 指地租", "地租")]),
             ("储蓄占收入的比例", [40], [(40, "$s$是储蓄占收入的比例", "储蓄占收入的比例")]),
             ("投资率", [56], [(56, "$s$ 是外生、不变的投资率", "投资率")]),
             ("扣除折旧以后的储蓄率", [71], [(71, "$s$是扣除折旧以后的储蓄率", "扣除折旧以后的储蓄率")])]),
    ("$y$", [("产出缺口", "约定", []),
             ("工资变动率", [38], [(38, "$y$是工资变动率", "工资变动率")]),
             ("产出的水平", [63], [(63, "$y$是产出的水平", "产出的水平")]),
             ("每个劳动者的产出", [83], [(83, "$y$ 是每个劳动者的产出", "每个劳动者的产出")])]),
    ("$\\alpha$", [("土地在产出里的份额", [11, 21],
                    [(11, "土地得到 $\\alpha$", "土地"), (21, "$\\alpha$ 是土地在产出里的份额", "土地在产出里的份额")]),
                   ("资本的份额", [40, 42], [(40, "$\\alpha$是资本的份额", "资本的份额"), (42, "$\\alpha$是资本的份额", "资本的份额")]),
                   ("失业对通胀的影响", [44], [(44, "$\\alpha>0$记失业对通胀的影响", "失业对通胀的影响")])]),
    ("$\\beta$", [("人口对收入的反应", [21], [(21, "人口对收入的反应可强可弱，$L_{t+1}/L_t=(y_t/\\bar y)^{\\beta}$", "人口对收入的反应")]),
                  ("贴现因子", [54, 56, 75], [(54, "$\\beta$ 是通常的市场贴现因子", "贴现因子"), (56, "$\\beta$ 是贴现因子", "贴现因子"),
                                              (75, "$\\beta$是家庭的贴现因子", "贴现因子")]),
                  ("资本与产出之比", [71], [(71, "$\\beta$是资本与产出之比", "资本与产出之比")])]),
    ("$\\delta$", [("库存的损耗率", [8], [(8, "库存记为 $S$，它每年坏掉的比例，即损耗率，记为 $\\delta$", "损耗率")]),
                   ("时间偏好率", [39], [(39, "$\\delta$是主观的时间偏好率", "时间偏好率")]),
                   ("折旧率", [53, 56], [(53, "$\\delta$ 是折旧率", "折旧率"), (56, "$\\delta$ 是折旧率", "折旧率")]),
                   ("每天的波幅", [72], [(72, "$\\delta$是每天的波幅", "每天的波幅")])]),
    ("$\\sigma$", [("供给冲击的标准差", [49], [(49, "供给冲击的标准差 $\\sigma$", "供给冲击的标准差")]),
                   ("跨期替代弹性", [55], [(55, "$\\sigma$ 就是跨期替代弹性", "跨期替代弹性")]),
                   ("效用函数的参数", [68], [(68, "$\\gamma$与$\\sigma$是效用函数的参数", "效用函数的参数")]),
                   ("效用函数 $c^{1-\\sigma}/(1-\\sigma)$ 的参数，跨期替代弹性是 $1/\\sigma$", "A",
                    [("A", "常用的效用函数是 $u(c)=c^{1-\\sigma}/(1-\\sigma)$", "效用函数"),
                     ("A", "$1/\\sigma$ 叫\\textbf{跨期替代弹性}", "跨期替代弹性")])]),
    ("$\\kappa$", [("资本对利差的敏感程度", [37], [(37, "$\\kappa$越大，资本对利差越敏感", "资本对利差")]),
                   ("菲利普斯曲线里边际成本的系数", [68], [(68, "$\\kappa$是菲利普斯曲线里边际成本的系数", "菲利普斯曲线里边际成本的系数")])]),
    ("$\\phi$", [("菲利普斯曲线的斜率", [55, 66],
                  [(55, "菲利普斯曲线的斜率 $\\kappa$ 记作 $\\phi$", "菲利普斯曲线的斜率"), (66, "斜率$\\kappa$记作$\\phi$", "斜率")]),
                 ("岗位消失的比率", [57], [(57, "岗位按 $\\phi$ 消失", "消失")]),
                 ("利率规则里通胀的系数", "A", [("A", "利率规则 $i_t=\\bar r+\\phi\\,\\pi_t+v_t$", "利率规则")])]),
]


def where_text(where) -> str:
    if where == "约定":
        return "（约定）"
    if where == "A":
        return "（附录 A）"
    return f"（{chap_list(where)}）"


def check_reuse() -> None:
    conv = {s: m for s, m, _ in SYMBOLS}
    n_conv = 0
    for letter, uses in REUSE:
        cells = []
        chs = []
        for meaning, where, defs in uses:
            cells.append(meaning + where_text(where))
            for n, phrase, key in defs:
                defined(n, phrase, key)
                assert key in meaning, (letter, key, meaning)
            if where == "约定":
                # the convention is the meaning the first table gives the letter
                hit = [m for s, m in conv.items() if letter in s.split("，")]
                assert hit and meaning in re.sub(r"（[^）]*）", "", hit[0]), (letter, meaning, hit)
                assert not defs
            elif where != "A":
                assert sorted({n for n, _, _ in defs}) == where, (letter, meaning)
                chs.append(min(where))
        assert chs == sorted(chs), f"{letter}: the uses are not in the order of the chapters"
        if uses[0][1] == "约定":
            n_conv += 1
        assert all(w != "约定" for _, w, _ in uses[1:])
        say(f"{letter} & {'；'.join(cells)} \\\\")
    rows = re.findall(r"^(\$[^$]+\$) & ", table("tab:app-symbols-reuse"), re.M)
    assert rows == [l for l, _ in REUSE], rows
    # the letters with a convention come first
    flags = [u[0][1] == "约定" for _, u in REUSE]
    assert flags == sorted(flags, reverse=True)
    say(f"下表举出其中的{CN[len(REUSE)]}个，各种用法按章的顺序排",
        f"前{CN[n_conv]}个字母有全书的约定，表里先写约定，再写别处的用法",
        f"后{CN[len(REUSE) - n_conv]}个没有全书的约定")
    print(f"ok the letters with several meanings: {len(REUSE)} rows ({n_conv} with a convention), "
          f"{sum(len(d) for _, u in REUSE for _, _, d in u)} defining phrases")


def check_notation() -> None:
    """The examples of the two ways of handling an author's notation, and the same quantity under two letters."""
    defined(55, "本书把他的 $r$ 记作 $i$、$p$ 记作 $\\pi$", "记作")
    t55 = chapters()[55]
    k = t55.index("本书把他的 $r$ 记作 $i$")
    assert "taylor1993" in t55[k - 120:k] and "泰勒规则" in t55
    say(f"比如\\chref{{{L(55)}}}的泰勒规则，把泰勒原文的 $r$ 记作 $i$、$p$ 记作 $\\pi$")
    defined(46, "多恩布什用 $r$ 与 $r^{*}$ 表示本国与世界的利率，本书的 $r^{*}$ 留给中性利率，所以改写成 $i$ 与 $i^{f}$", "改写成")
    assert "超调" in chapters()[46]
    say(f"\\chref{{{L(46)}}}的汇率超调模型，把多恩布什原文的 $r^{{*}}$ 改写成 $i^{{f}}$")
    defined(53, "这里照科学院的记号，$i$ 是投资，$r$ 是资本的租金率", "照科学院的记号")
    assert "瑞典皇家科学院在为 2004 年的奖发布的科学背景" in chapters()[53]
    say(f"比如\\chref{{{L(53)}}}的模型，照瑞典皇家科学院为 2004 年诺贝尔奖发布的科学背景的记号，$i$ 是投资，$r$ 是资本的租金率")
    # the slope: Woodford (2001) in Chapter 55, Eggertsson and Woodford in Chapter 66
    k = t55.index("菲利普斯曲线的斜率 $\\kappa$ 记作 $\\phi$")
    assert "woodford2001" in t55[k - 300:k]
    t66 = chapters()[66]
    k = t66.index("斜率$\\kappa$记作$\\phi$")
    assert "Eggertsson 与 Woodford" in t66[k - 200:k]
    say(f"菲利普斯曲线的斜率，Woodford 等人记作 $\\kappa$，\\chref{{{L(55)}}}与\\chref{{{L(66)}}}的模型都改记作 $\\phi$")
    say(f"跨期替代弹性在\\chref{{{L(55)}}}的模型里是 $\\sigma$，在\\appref{{app:math}}是 $1/\\sigma$")
    print("ok the notation examples (Chapters 46, 53, 55, 66 and Appendix A)")


# ---------------------------------------------------------------------------------------------------
# 4. The chapters that point to the appendix: (chapter, their words, the symbol of the first table, key in its meaning)
POINTERS = [
    (2, "进口记作 $\\mathit{IM}$，把 $M$ 留给货币存量，也就是某一时点上有多少货币（\\appref{app:symbols}）", "$M$", "货币存量"),
    (3, "沿用全书的记号（\\appref{app:symbols}），价格水平记作 $P$，通胀率记作 $\\pi$，名义利率记作 $i$，实际利率记作 $r$", "$i$", "名义利率"),
    (4, "式中的 $M$ 是货币存量，与全书的记号相同（\\appref{app:symbols}）", "$M$", "货币存量"),
    (5, "就是本币贬值（\\appref{app:symbols}）", "$e$", "本币贬值"),
    (11, "本章的 $s$ 指地租，与\\appref{app:symbols}中表示基本盈余的 $s$ 无关", "$s$", "基本盈余"),
    (12, "$M$ 是流通中的纸币面额（\\appref{app:symbols}的货币存量 $M$）", "$M$", "货币存量"),
    (13, "\\appref{app:symbols}用 $b$、$s$ 表示债务与基本盈余对 GDP 之比", "$b$", "债务与 GDP 之比"),
    (17, "\\appref{app:symbols}对汇率的约定（一单位外币折合多少本币）", "$e$", "一单位外币折合多少本币"),
    (19, "本章的 $\\pi$ 专指溢价，不是\\appref{app:symbols}里的通胀率", "$\\pi$", "通胀率"),
    (53, "与全书的名义利率 $i$、实际利率 $r$ 不同（\\appref{app:symbols}）", "$r$", "实际利率"),
    (61, "本书按附录 B 改记为$i^{f}$与$T_{\\mathrm a}$", "$i^{f}$", "外国的价格水平与利率"),
    (10, "这里的 $E$ 与本书的汇率 $e$（一单位外币折合多少本币，\\appref{app:symbols}）方向相反", "$e$", "一单位外币折合多少本币"),
    (61, "把实际汇率记作$p$，本书按附录 B 改记为$Y$与$q$", "$q$", "实际汇率"),
    (65, "（不是附录 B 里的实际汇率$q$）", "$q$", "实际汇率"),
    (73, "因为附录 B 里的$e$是汇率", "$e$", "汇率"),
    (74, "长期通胀预期他们记作$\\pi^{*}$，本书改记$\\pi^{L}$，因为附录 B 里星号留给中性利率", "$r^{*}$", "中性利率"),
]
# "附录 B" of other works (Sargent and Wallace's appendix in Chapter 50)
ELSEWHERE = [(50, "附录 B 的解法是试不同的第 10 期债务"), (50, "附录 B 的表 B2")]


def check_stars() -> None:
    """r* is the neutral rate; the foreign variables and the long-run expectations use other marks; other stars."""
    defined(5, "不用星号，是因为星号留给中性利率 $r^{*}$", "中性利率")
    defined(74, "长期通胀预期他们记作$\\pi^{*}$，本书改记$\\pi^{L}$", "长期通胀预期")
    say(f"$r^{{*}}$ 专指中性利率。为了不与它混淆，外国的变量用上标 f，\\chref{{{L(74)}}}的长期通胀预期记作 $\\pi^{{L}}$")
    defined(13, "可持续水平 $D^{*}=PS/(r-g)$", "可持续")
    t40 = chapters()[40]
    k = t40.index("人均产出不再变化，这就是稳态")
    assert "k^{*}=" in t40[k:k + 60]
    defined(70, "保持债务率不变的基本盈余$s^{*}=", "保持债务率不变的基本盈余")
    say(f"别的带星号的量，如\\chref{{{L(13)}}}的可持续债务 $D^{{*}}$、\\chref{{{L(40)}}}的稳态资本 $k^{{*}}$、"
        f"\\chref{{{L(70)}}}的保持债务率不变的基本盈余 $s^{{*}}$，是各章在用到时说明的记号")
    print("ok the stars (Chapters 5, 13, 40, 70, 74)")


def check_pointers_in() -> None:
    n_ref = sum(len(re.findall(r"\\appref\{app:symbols\}|附录 B", t)) for t in chapters().values())
    for n, words in ELSEWHERE:
        assert words in chapters()[n], (n, words)
    assert n_ref == len(POINTERS) + len(ELSEWHERE), f"{n_ref} pointers to Appendix B in the chapters, {len(POINTERS)} listed"
    for n, words, sym, key in POINTERS:
        assert words in chapters()[n], (n, words)
        meaning = [m for s, m, _ in SYMBOLS if sym in s.split("，")]
        assert meaning and key in meaning[0], (n, sym, key)
    print(f"ok the {len(POINTERS)} pointers of the chapters to this appendix agree with the table")


# ---------------------------------------------------------------------------------------------------
# 5. The data section
@lru_cache(maxsize=None)
def snapshots() -> dict[str, dict]:
    return {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted(SNAPS.glob("*.json"))}


def is_facts(name: str) -> bool:
    return name.endswith("_facts")


def host(url: str) -> str:
    h = urlparse(url).netloc.lower()
    return h[4:] if h.startswith("www.") else h


def documents(d: dict) -> list[dict]:
    src = d.get("sources") or {}
    return list(src.values()) if isinstance(src, dict) else list(src)


def chapters_of(names: list[str]) -> list[int]:
    return sorted({int(x) for n in names for x in snapshots()[n]["used_in"] if str(x).isdigit()})


# Providers of the data series: key, provider, content, predicate on (name, host), English words of their titles
FAMILIES = [
    ("bis", "国际清算银行", "汇率与外汇成交额，政策利率与央行资产，信贷与信贷缺口，房地产价格，日本的政府债务",
     lambda n, h: h in ("stats.bis.org", "data.bis.org"),
     ["exchange rate", "turnover", "policy rate", "central bank total assets", "credit", "property price", "land price",
      "general government"]),
    ("wb", "世界银行", "世界发展指标的通胀、汇率、国际收支与价格水平，商品价格里的原油",
     lambda n, h: h in ("api.worldbank.org", "worldbank.org"),
     ["World Development Indicators", "inflation", "exchange rate", "current account", "Price levels", "crude-oil"]),
    ("imf", "国际货币基金组织", "《世界经济展望》数据库的通胀", lambda n, h: h == "imf.org", ["World Economic Outlook", "inflation"]),
    ("un", "联合国", "《世界人口展望》2024 年版的人口与生育率", lambda n, h: h == "population.un.org",
     ["World Population Prospect", "population", "fertility"]),
    ("eu", "欧盟委员会与欧洲央行网站", "宏观经济数据库 AMECO 的产出、债务、经常账户与失业，欧盟统计局的临时雇员，欧洲货币局的趋同报告，十年期国债收益率",
     lambda n, h: h in ("ec.europa.eu", "ecb.europa.eu"),
     ["AMECO", "debt", "current account", "unemployment", "Temporary employees", "European Monetary Institute",
      "Ten-year government bond yields"]),
    ("maddison", "麦迪逊项目数据库 2023", "各国的人均 GDP 与人口", lambda n, h: n.startswith("maddison2023_"),
     ["Maddison Project Database 2023", "GDP per head", "population"]),
    ("pwt", "宾州世界表 10.01", "各国的实际 GDP、人口与投资", lambda n, h: n.startswith("pwt1001_") or n == "oil_pwt",
     ["Penn World Table 10.01", "real GDP", "population", "investment"]),
    ("boe", "英格兰银行", "《英国千年宏观数据》的物价、工资、利率、产出、货币、债务与人口，金边债券的收益率",
     lambda n, h: h == "bankofengland.co.uk", ["millennium", "Bank Rate", "price", "wage", "coin in circulation", "debt", "population", "yields"]),
    ("riksbank", "瑞典国家银行", "瑞典历史货币与金融统计的物价、贴现率、债券收益率与银行券", lambda n, h: h == "riksbank.se",
     ["consumer price index", "discount rate", "long-term government bonds", "notes"]),
    ("ucdavis", "加州大学戴维斯分校的全球价格与收入史小组、Clark 的英格兰数据",
     "各地的工资、物价、米价与银价，福利比率；英格兰按十年的人口、地租、工资与收入",
     lambda n, h: h in ("gpih.ucdavis.edu", "faculty.econ.ucdavis.edu"),
     ["wages", "price", "rice", "silver", "Welfare ratios", "population", "land rents", "income"]),
    ("shiller", "席勒公开的数据", "美国的实际房价指数与股市数据", lambda n, h: h == "econ.yale.edu", ["home price", "stock market"]),
    ("bea", "美国经济分析局", "美国的国民账户", lambda n, h: h == "apps.bea.gov", ["national accounts", "GDP"]),
    ("fed", "美联储理事会与纽约、旧金山、克利夫兰联储",
     "利率、美元指数、工业生产、美联储的资产与托管证券、商业票据，中性利率的估计、期限溢价与全要素生产率",
     lambda n, h: h in ("federalreserve.gov", "newyorkfed.org", "frbsf.org", "clevelandfed.org"),
     ["interest rate", "dollar index", "Industrial production", "Federal Reserve's assets", "custody", "commercial paper",
      "natural rate of interest", "risk premium", "total factor productivity"]),
    ("fred", "圣路易斯联储的经济数据库 FRED", "美国的物价、利率、货币、美联储的资产负债表、经常账户与国际投资头寸",
     lambda n, h: h == "fred.stlouisfed.org", ["price", "rates", "monetary base", "balance sheet", "current-account", "international investment position"]),
    ("fraser", "圣路易斯联储的历史文献库 FRASER", "扫描本里的利率、准备金、汇率与帝国银行的账",
     lambda n, h: h == "fraser.stlouisfed.org", ["rates", "reserve", "yen", "Reichsbank"]),
    ("usgov", "美国政府出版物", "《总统经济报告》的表，人口普查局的历史统计与贸易，财政部的关税收入与通胀保值债券；第 38 章的一份兼用加拿大统计局的数据",
     lambda n, h: h in ("govinfo.gov", "www2.census.gov", "census.gov", "api.fiscaldata.treasury.gov")
     or n == "menu_us_canada_1946_1969",
     ["Economic Report of the President", "Historical Statistics", "trade", "customs", "TIPS"]),
    # (menu_us_canada_1946_1969, Chapter 38, is the Economic Report of the President with Statistics Canada)
    ("japan", "日本银行、财务省、内阁府、总务省与金融厅", "利率、国债收益率与持有者、物价、储蓄率、失业、资金循环与不良贷款",
     lambda n, h: h in ("boj.or.jp", "stat-search.boj.or.jp", "mof.go.jp", "esri.cao.go.jp", "e-stat.go.jp", "fsa.go.jp"),
     ["discount rate", "bond yields", "holders", "Price Index", "saving rate", "unemployment", "Financial surplus",
      "non-performing loans"]),
    ("othercb", "其他国家的央行与统计机构",
     "中国人民银行的资产负债表；秘鲁、俄罗斯、斯里兰卡、加拿大、新加坡、巴西、阿根廷与英国各一份",
     lambda n, h: h in ("pbc.gov.cn", "estadisticas.bcrp.gob.pe", "cbr.ru", "cbsl.gov.lk", "www150.statcan.gc.ca",
                        "data.gov.sg", "apisidra.ibge.gov.br", "indec.gob.ar", "ons.gov.uk"),
     ["People's Bank of China", "Peru", "Russian rouble", "Sri Lanka", "Canada", "Singapore", "Brazil", "Argentina",
      "United Kingdom"]),
    ("papers", "论文、书与史籍里的表", "从公元前巴比伦的物价到战后发达国家的债务与增长，取自作者公开的数据或按页面读出",
     lambda n, h: True,
     ["Babylon", "postwar", "advanced economies", "debt", "growth"]),
]


def family_of(name: str) -> str:
    d = snapshots()[name]
    hits = [k for k, _, _, p, _ in FAMILIES if p(name, host(str(d["url"])))]
    return hits[0]


# the second table: data put together by scholars (and the catch-all of papers' data)
SCHOLARS = ("maddison", "pwt", "ucdavis", "shiller", "papers")


def family_rows() -> list[tuple[str, str, str, int, str]]:
    """(key, provider, content, number of series, chapters), in the order of FAMILIES."""
    data = [n for n in snapshots() if not is_facts(n)]
    groups: dict[str, list[str]] = {}
    for n in data:
        groups.setdefault(family_of(n), []).append(n)
    out = []
    for key, prov, content, _, words in FAMILIES:
        names = groups.get(key, [])
        assert names, key
        text = " ".join(snapshots()[n]["title"] + " " + snapshots()[n]["source"] for n in names).lower()
        for w in words:
            assert w.lower() in text, (key, w)
        out.append((key, prov, content, len(names), ranges(chapters_of(names))))
    assert sum(r[3] for r in out) == len(data)
    assert set(SCHOLARS) <= {r[0] for r in out}
    m = snapshots()["menu_us_canada_1946_1969"]
    assert m["used_in"] == [38] and "Statistics Canada" in m["source"] and family_of("menu_us_canada_1946_1969") == "usgov"
    return out


def row_tex(r: tuple[str, str, str, int, str]) -> str:
    return f"{r[1]} & {r[2]} & {r[3]} & {r[4]} \\\\"


def check_data() -> None:
    snaps = snapshots()
    for n, d in snaps.items():
        for k in ("title", "source", "url", "retrieved", "license", "used_in"):
            assert d.get(k), (n, k)
    facts = [n for n in snaps if is_facts(n)]
    data = [n for n in snaps if not is_facts(n)]
    say(f"快照分两类，数据序列 {len(data)} 份，史料 {len(facts)} 份",
        "每份快照旁有一个元数据文件，记着来源、网址、下载日期、许可条款与用在哪几章")
    docs = [x for n in facts for x in documents(snaps[n])]
    assert all(documents(snaps[n]) == [] for n in data)
    for x in docs:
        assert x.get("url") and x.get("format"), x
    hashed = sum(bool(re.fullmatch(r"[0-9a-f]{64}", x.get("sha256", ""))) for x in docs)
    # the others are read on page images, most with the SHA-256 of each page in their version note
    assert all(x["format"] == "image" for x in docs if not re.fullmatch(r"[0-9a-f]{64}", x.get("sha256", "")))
    rows = 0
    for n in facts:
        with open(SNAPS / f"{n}.csv", encoding="utf-8") as fh:
            rows += sum(1 for _ in csv.DictReader(fh))
    say(f"史料快照摘录文件里的句子与数，共 {len(docs):,} 份文件、{rows:,} 行",
        f"每份文件记着网址与格式，{hashed:,} 份还记着整个文件的 SHA-256 校验值，文件一改，校验值就对不上")
    fmt = Counter(x["format"] for x in docs)
    say(f"其中 {fmt['pdf']} 份是 PDF，{fmt['html']} 份是网页，{fmt['image']} 份按页面图像读出")
    hosts = Counter(host(x["url"]) for x in docs)
    top, n_top = hosts.most_common(1)[0]
    assert top == "id.loc.gov"
    assert all("/authorities/names/" in x["url"] for x in docs if host(x["url"]) == top)
    # each of these records is quoted in a row (its heading, the life dates, or that it gives none)
    loc_keys = {k for n in facts for k, x in (snaps[n].get("sources") or {}).items() if host(x["url"]) == top}
    quoted_keys: set[str] = set()
    for n in facts:
        with open(SNAPS / f"{n}.csv", encoding="utf-8") as fh:
            quoted_keys |= {r.get("file") for r in csv.DictReader(fh)}
    assert loc_keys <= quoted_keys, sorted(loc_keys - quoted_keys)[:5]
    say(f"文件最多的是美国国会图书馆的人名规范档，共 {n_top} 份，用来核对书中人物的名字与生卒年")
    # the table of providers
    out = family_rows()
    for label, rows_ in (("tab:app-sources", [r for r in out if r[0] not in SCHOLARS]),
                         ("tab:app-sources-scholars", [r for r in out if r[0] in SCHOLARS])):
        body = table(label)
        for r in rows_:
            assert row_tex(r) in body, (label, r[1])
            say(row_tex(r))
        assert len(re.findall(r"\\\\$", body, re.M)) == len(rows_), label
    say(f"数据序列按提供者分组，分成两表", f"前一表是国际机构与各国官方机构，共{CN[len(out) - len(SCHOLARS)]}组",
        f"后一表是学者整理的数据，共{CN[len(SCHOLARS)]}组")
    print(f"ok the data: {len(data)} series in {len(out)} groups of providers, {len(facts)} historical snapshots of "
          f"{len(docs):,} documents and {rows:,} rows")
    # kept out of the repository
    ign = [l.strip() for l in GITIGNORE.read_text(encoding="utf-8").splitlines()
           if re.fullmatch(r"macro/data/snapshots/\w+\.csv", l.strip())]
    names = [Path(l).stem for l in ign]
    assert names == ["fgr2009_1720_shares", "darley2014_coin_finds"], names
    for n in names:
        assert (SNAPS / f"{n}.json").exists() and snaps[n].get("fetch")
    assert snaps["darley2014_coin_finds"]["used_in"] == [9] and "coins found in India" in snaps["darley2014_coin_finds"]["title"]
    assert "Roman and early Byzantine" in snaps["darley2014_coin_finds"]["title"]
    assert snaps["fgr2009_1720_shares"]["used_in"] == [16]
    assert "Daily share prices in London and Paris" in snaps["fgr2009_1720_shares"]["title"]
    say(f"现在有{'两' if len(names) == 2 else CN[len(names)]}份，即\\chref{{{L(9)}}}的印度出土的罗马与早期拜占庭钱币，与\\chref{{{L(16)}}}的伦敦与巴黎的逐日股价")
    # data/SOURCES.md lists every snapshot in its table of sources in use
    s = SOURCES_MD.read_text(encoding="utf-8")
    in_use = s.split("\n## Planned")[0]
    missing = [n for n in snaps if f"`{n}`" not in in_use]
    assert not missing, f"{len(missing)} snapshots not in data/SOURCES.md: {missing[:10]}"
    say("\\texttt{data/SOURCES.md} 逐份列出全部快照，与本附录一致")
    print(f"ok data/SOURCES.md lists all {len(snaps)} snapshots; {len(names)} kept out of the repository")


# ---------------------------------------------------------------------------------------------------
# 6. Coverage, pointers and labels
def coverage() -> None:
    t = tex_text()
    masked = re.sub(r"\\(?:label|cite|chref|appref|secref|tabref|ref|texttt)\{[^}]*\}", lambda m: " " * len(m.group(0)), t)
    masked = re.sub(r"[_^]\{[^}]*\}|[_^]\d", lambda m: " " * len(m.group(0)), masked)
    covered = bytearray(len(t))
    for s in set(COVERED):
        k = t.find(s)
        while k >= 0:
            covered[k:k + len(s)] = b"\x01" * len(s)
            k = t.find(s, k + 1)
    runs = list(re.finditer(r"\d+", masked))
    bad = [(r.group(), t[max(0, r.start() - 25):r.end() + 10].replace("\n", " ")) for r in runs
           if not all(covered[r.start():r.end()])]
    # what may stand unread: the size of SHA-256, the year of the Nobel prize, the column widths
    allowed = {"256", "2004", "0", "24", "2"}
    bad = [b for b in bad if not (b[0] in allowed and ("SHA-256" in b[1] or "诺贝尔奖" in b[1] or "linewidth" in b[1]))]
    for b in bad[:60]:
        print("    not read:", b)
    assert not bad, f"{len(bad)} numbers of the text not read"
    print(f"ok all {len(runs)} numbers of the text are read ({len(set(COVERED))} phrases)")


def check_pointers() -> None:
    t = tex_text()
    labels = {m for c in chapters().values() for m in re.findall(r"\\label\{(ch:[a-z0-9]+)\}", c)}
    for m in re.finditer(r"\\chref\{([^}]+)\}", t):
        assert m.group(1) in labels, m.group(1)
        after = t[m.end():m.end() + 10]
        assert after.startswith(("的", "与\\chref", "讲过")) or t[m.start() - 1] == "（", (m.group(1), after)
    for lab in re.findall(r"\\appref\{([^}]+)\}", t):
        assert lab in ("app:math",), lab
    assert "“" not in t and "”" not in t
    for bad in ("报告说", "论文说", "网页说", "数据显示", "公告说"):
        assert bad not in t
    for sec, lab in [("记号约定", "sec:symbols-conventions"), ("同一个字母的几种用法", "sec:symbols-reuse"),
                     ("数据来源", "sec:symbols-data")]:
        assert f"\\section{{{sec}}}\\label{{{lab}}}" in t, lab
    print("ok pointers, labels and words")


def main() -> None:
    check_symbols()
    check_reuse()
    check_notation()
    check_stars()
    check_pointers_in()
    check_data()
    check_pointers()
    say("本附录分两部分", "前两节讲全书的记号，先讲全书的约定，再讲同一个字母在不同章里的几种意思", "后一节讲全书的数据从哪里来")
    coverage()
    print("Appendix B: all checks passed")


if __name__ == "__main__":
    main()
