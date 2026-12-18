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
2. checks the two tables of letters with several meanings the same way: tab:app-symbols-reuse (the letters with a
   convention, which comes first and is the meaning the first table gives the letter in its place) and
   tab:app-symbols-free (letters without one); the chapters in brackets are generated from the defining phrases, the
   uses are in the order of the chapters; then the counts the text gives, the stars and the notation examples
   (the slope of the Phillips curve and the elasticity of intertemporal substitution under two letters);
3. checks the statements of the chapters that point to the appendix (\\appref{app:symbols}, 附录 B);
4. computes the data section from the metadata: the counts of snapshots, documents, rows and formats, the largest
   host of documents, the three tables of providers (international institutions, the official bodies of single
   countries, scholars; each snapshot of a data series in exactly one group, the counts and the chapters generated;
   the snapshots that draw on several providers filed by the address of their metadata), the snapshots kept out of
   the repository (their licence, .gitignore and fetch script), and that data/SOURCES.md lists every snapshot;
5. checks that every number and every Chinese word of the text is in a phrase the script reads (coverage), and the
   pointers (a chapter only as \\chref{..}的, 讲过, （\\chref{..}） or in a list), labels and banned words.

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
def cn(n: int) -> str:
    """0 to 99 in Chinese numerals, as the text writes counts (十四, 十八, 二十一)."""
    d = "零一二三四五六七八九"
    assert 0 <= n < 100
    if n < 10:
        return d[n]
    return ("" if n < 20 else d[n // 10]) + "十" + ("" if n % 10 == 0 else d[n % 10])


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
    """Chapter n (or "A", Appendix A) has the phrase, and the phrase holds the key word. A phrase without a key word
    is a formula that anchors the letter; it goes with a worded phrase of the same chapter."""
    src = appendix_a() if n == "A" else chapters()[n]
    assert phrase in src, (n, phrase)
    assert key in phrase, (n, key, phrase)
    assert key or "=" in phrase, (n, phrase)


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
     [(4, "式中的 $M$ 是货币存量，与全书的记号相同", "货币存量"), (8, "$V$ 是流通速度", "流通速度"),
      (13, "设 $M$ 为货币存量", "货币存量"), (13, "$V$ 为货币的流通速度", "流通速度")]),
    ("$e$", "名义汇率，即一单位外币折合多少本币；$e$ 上升就是本币贬值",
     [(1, "$e$ 是一单位外币折合多少本币，$e$ 上升表示本币贬值", "一单位外币折合多少本币"),
      (1, "$e$ 上升表示本币贬值", "本币贬值"),
      (5, "一单位外币折合多少本币，记作名义汇率 $e$", "一单位外币折合多少本币"),
      (5, "$e$ 上升，一单位外币要用更多的本币来买，就是本币贬值", "本币贬值")]),
    ("$q$", "实际汇率 $q=eP^{f}/P$；$q$ 上升叫实际贬值",
     [(5, "实际汇率 $q=eP^{f}/P$", "实际汇率"), (5, "$q$ 上升叫实际贬值", "上升叫实际贬值")]),
    ("$P^{f}$，$i^{f}$", "外国的价格水平与利率；外国的变量都加上标 f",
     [(5, "外国的变量都加上标 f，如这里的 $P^{f}$ 与后面的利率 $i^{f}$", "外国的变量都加上标 f")]),
    ("$r^{*}$", "中性利率", [(5, "星号留给中性利率 $r^{*}$", "中性利率"),
                             (25, "今天的中央银行讲的\\textbf{中性利率} $r^{*}$", "中性利率"),
                             (70, "今天的中央银行讲的中性利率$r^{*}$", "中性利率")]),
    ("$g$", "GDP 的增长率；与利率 $r$ 一起，可以都用名义的，也可以都用实际的",
     [(50, "$r$ 与 $g$ 是利率与 GDP 的增长率，可以都用名义的，也可以都用实际的", "可以都用名义的，也可以都用实际的")]),
    ("$b$，$s$", "债务与 GDP 之比；基本盈余（税收减去不含利息的支出）与 GDP 之比",
     [(50, "记 $b$ 为债务与 GDP 之比", "债务与 GDP 之比"),
      (70, "$s$ 是基本盈余（税收减去不含利息的支出）与 GDP 之比", "基本盈余（税收减去不含利息的支出）与 GDP 之比")]),
    ("$u$，$u^{n}$", "失业率；自然失业率", [(44, "$u_t$记失业率，$u^{n}$记自然失业率", "自然失业率")]),
    ("$y$", "产出缺口",
     [(48, "$y_t$ 是产出缺口", "产出缺口"),
      (54, "于是缺口 $y_t=m_t-P_t$", "缺口"), (55, "本书把产出缺口记作 $y$", "产出缺口"),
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
# 3. Letters with several meanings: (letter, [(meaning, defs)]). defs is "约定" for the convention of the first table
#    (the meaning in the same place of the row: $s$ of "$b$，$s$" takes the second meaning), or the defining phrases
#    [(chapter or "A", phrase, key)]; the chapters in brackets are generated from them.
CONV = "约定"
REUSE_CONV = [
    ("$Y$", [("实际产出", CONV),
             ("名义 GDP", [(2, "其中 $Y_t$ 是名义 GDP", "名义 GDP")]),
             ("工业生产相对于趋势的月增长率", [(28, "被解释变量$Y_t$是工业生产相对于指数趋势的月增长率", "工业生产")])]),
    ("$C$", [("消费", CONV),
             ("公众手中的通货", [(4, "$C$ 是公众手中的通货", "公众手中的通货")]),
             ("运出的钱币", [(9, "运出的钱币记作 $C$", "运出的钱币")]),
             ("在公众手里流通的银行券", [(23, "银行券要么在公众手里流通，记作 $C$", "在公众手里流通")]),
             ("每增加一单位产出所需的资本", [(40, "$C$是技术等条件要求的每增加一单位产出所需的资本", "每增加一单位产出所需的资本")]),
             ("国内信贷", [(61, "$C_t$是国内信贷", "国内信贷")])]),
    ("$\\pi$", [("通胀率", CONV),
                ("溢价，即金块的市价超过铸币厂价格的比例",
                 [(19, "本章的 $\\pi$ 专指溢价", "溢价"), (19, "设 $\\pi$ 为金块的市价超过铸币厂", "金块的市价超过铸币厂")]),
                ("正常的利润率", [(24, "$\\pi$ 为正常的利润率", "正常的利润率")]),
                ("物价按超额需求上涨的速度", [(46, "多恩布什设物价按商品的超额需求上涨，速度是 $\\pi$", "速度")]),
                ("预期的贬值率", [(60, "设预期的贬值率是$\\pi=", "预期的贬值率")])]),
    ("$i$", [("名义利率", CONV),
             ("投资", [(53, "$i$ 是投资", "投资")])]),
    ("$r$", [("实际利率", CONV),
             ("名义的或不分名义与实际的利率、收益率",
              [(10, "年利率为 $r$", "利率"), (13, "$r$ 为（名义）利率", "名义"), (15, "（名义）收益率为 $r$", "收益率"),
               (16, "按收益率 $r$ 贴现", "收益率"), (32, "主要取决于利率$r$", "利率"),
               (50, "$r$ 与 $g$ 是利率与 GDP 的增长率，可以都用名义的，也可以都用实际的", "名义"),
               (69, "名义利率$r=4\\%$", "名义"),
               (70, "$r$ 是利率，$g$ 是 GDP 的增长率，两者口径要一致，本章都用名义的", "名义")]),
             ("资本的回报率、利润率或收益率",
              [(11, "资本的回报率 $r$", "资本的回报率"), (18, "资本的利润率为 $r$", "利润率"),
               (42, "$r$是资本的实际回报", "回报"), (71, "$r$是资本的收益率", "收益率")]),
             ("国民收入每年增长的百分比", [(34, "$r$是国民收入每年增长的百分比，不是利率", "国民收入每年增长的百分比")]),
             ("资本与劳动之比", [(40, "索洛自己的写法是$\\dot r=sF(r,1)-nr$，$r$是资本与劳动之比", "资本与劳动之比")]),
             ("资本成本", [(48, "$r$ 是资本成本", "资本成本")]),
             ("资本的租金率", [(53, "$r$ 是资本的租金率", "资本的租金率")]),
             ("贴现率", [(57, "$r$ 是贴现率", "贴现率")])]),
    ("$M$", [("货币存量", CONV),
             ("进口", [(9, "进口货物 $M$", "进口"), (24, "$M$ 为进口", "进口")])]),
    ("$e$", [("名义汇率", CONV),
             ("支出函数", [(3, "设消费者的支出函数为 $e(\\mathbf p,u)$", "支出函数")]),
             ("出口", [(31, "$e_i$是出口", "出口")]),
             ("债务率变化里其余的一切", [(50, "$e_t$ 是其余的一切", "其余的一切")]),
             ("政策意外", [(80, "$e$是与$u$无关的政策意外", "政策意外")])]),
    ("$q$", [("实际汇率", CONV),
             ("资本品的价格", [(39, "资本品的价格为$q$", "资本品的价格")]),
             ("托宾的 $q$，即市场估值与正常重置成本之比", [(39, "他把市场估值与正常重置成本之比记作$q$", "市场估值与正常重置成本之比")]),
             ("现有产品的质量", [(56, "$q$ 是现有产品的质量", "现有产品的质量")])]),
    ("$g$", [("GDP 的增长率", CONV),
             ("股息、利润或生产率的增长率",
              [(16, "如果股息每年按 $g$ 增长", "股息"), (38, "$g$是生产率的增长率", "生产率的增长率"),
               (58, "利润的预期增长率记作 $g$", "利润"), (62, "$g$是利润的预期增长率", "利润")]),
             ("利差", [(25, "利差 $g_t=r^{n}-i_t$", "利差")])]),
    ("$s$", [("基本盈余与 GDP 之比", CONV),
             ("地租", [(11, "本章的 $s$ 指地租", "地租")]),
             ("储蓄占收入的比例", [(40, "$s$是储蓄占收入的比例", "储蓄占收入的比例"), (79, "总储蓄率为$s$", "储蓄")]),
             ("投资率", [(56, "$s$ 是外生、不变的投资率", "投资率")]),
             ("扣除折旧以后的储蓄率", [(71, "$s$是扣除折旧以后的储蓄率", "扣除折旧以后的储蓄率")])]),
    ("$u$", [("失业率", CONV),
             ("效用", [(3, "达到效用 $u$ 所需的最低支出", "效用"), (53, "$u_1$ 与 $u_2$ 是效用对它的两个自变量", "效用"),
                      ("A", "常用的效用函数是 $u(c)=", "效用")]),
             ("随机的扰动或冲击",
              [(45, "$v$与$u$是随机扰动", "扰动"), (48, "$u_t$ 是供给的扰动", "扰动"),
               (60, "$u$是均值为零、前后独立的需求冲击", "冲击"), (62, "$u_t$是需求冲击", "冲击"), (80, "别的冲击$u$", "冲击")])]),
    ("$y$", [("产出缺口", CONV),
             ("实际 GDP 或产出的水平",
              [(2, "$y_t$ 是实际 GDP", "实际 GDP"), (53, "产出 $y_t$ 可以用于消费", "产出"), (63, "$y$是产出的水平", "产出的水平")]),
             ("每人或每个劳动者的产出",
              [(11, "每个劳动者的产出是 $y=Y/L", "每个劳动者的产出"), (21, "每人的收入是 $y=", "每人"),
               (40, "用每个工人的量来写，$k=K/L$，$y=Y/L$", "每个"), (83, "$y$ 是每个劳动者的产出", "每个劳动者的产出")]),
             ("债券的当期收益率",
              [(20, "最简单的就是当期收益率", "当期收益率"), (20, "y=\\frac{c}{P}\\times100", "")]),
             ("工资变动率", [(38, "$y$是工资变动率", "工资变动率")]),
             ("收入", [(39, "弗里德曼把测得的收入$y$", "收入"), (41, "总收入为$y$时", "收入"), (43, "每个人的收入$y=", "收入"),
                      (50, "收入是 $y_1$、$y_2$", "收入")])]),
]
REUSE_FREE = [
    ("$\\alpha$", [("土地在产出里的份额",
                    [(11, "土地得到 $\\alpha$", "土地"), (21, "$\\alpha$ 是土地在产出里的份额", "土地在产出里的份额")]),
                   ("铸币的法定升水", [(15, "叫作这种铸币的\\textbf{法定升水}", "法定升水")]),
                   ("资本的份额",
                    [(40, "$\\alpha$是资本的份额", "资本的份额"), (42, "$\\alpha$是资本的份额", "资本的份额"),
                     (53, "资本在收入中的份额约为 0.35，用来定生产函数的 $\\alpha$", "份额"),
                     (56, "在资本份额为 $\\alpha$ 的索洛模型里", "份额"), (83, "资本份额 $\\alpha$ 取 1/3", "份额")]),
                   ("失业对通胀的影响",
                    [(44, "$\\alpha>0$记失业对通胀的影响", "失业对通胀的影响"), (49, "$\\alpha$ 仍记失业对通胀的影响", "失业对通胀的影响")]),
                   ("实际货币需求对预期通胀的反应", [(52, "$\\alpha$ 就是实际货币需求的对数对预期通胀的斜率", "实际货币需求")]),
                   ("失业的人找到工作的比率", [(57, "失业的人找到工作的比率是 $\\alpha(\\theta)", "失业的人找到工作的比率")]),
                   ("利率对通胀的反应", [(75, "$\\alpha$量的是利率对通胀反应多强", "利率对通胀")])]),
    ("$\\beta$", [("人口对收入的反应", [(21, "人口对收入的反应可强可弱，$L_{t+1}/L_t=(y_t/\\bar y)^{\\beta}$", "人口对收入的反应")]),
                  ("物价上涨时银行提高利率的幅度", [(25, "物价每涨 1\\%，银行就把利率提高 $\\beta$ 个百分点", "提高")]),
                  ("适应性预期每月修正的比例", [(52, "预期每月按实际通胀与预期之差的一个比例 $\\beta$ 修正", "修正")]),
                  ("贴现因子", [(53, "用来定贴现因子 $\\beta$", "贴现因子"), (54, "$\\beta$ 是通常的市场贴现因子", "贴现因子"),
                               (56, "$\\beta$ 是贴现因子", "贴现因子"), (68, "$\\beta$是贴现因子", "贴现因子"),
                               (73, "$\\beta$是贴现因子", "贴现因子"), (75, "$\\beta$是家庭的贴现因子", "贴现因子")]),
                  ("工人的相对谈判力", [(57, "工人的相对谈判力是 $\\beta$", "工人的相对谈判力")]),
                  ("资本与产出之比", [(71, "$\\beta$是资本与产出之比", "资本与产出之比")])]),
    ("$\\delta$", [("库存的损耗率",
                    [(8, "库存记为 $S$，它每年坏掉的比例，即损耗率，记为 $\\delta$", "损耗"),
                     (14, "库存每年损耗比例 $\\delta$", "损耗"), ("A", "$\\delta$ 是每年损耗的比例", "损耗")]),
                   ("急着卖资产时打的折扣", [(28, "按账面价值打一个折扣$\\delta$出手", "折扣")]),
                   ("时间偏好率", [(39, "$\\delta$是主观的时间偏好率", "时间偏好率"), ("A", "时间偏好率是 $\\delta$", "时间偏好率")]),
                   ("折旧率", [(40, "再设资本每年有比例$\\delta$磨损报废，即折旧", "折旧"), (53, "$\\delta$ 是折旧率", "折旧率"),
                             (56, "$\\delta$ 是折旧率", "折旧率")]),
                   ("需求对本国商品相对价格的系数", [(46, "需求随本国商品变便宜（$e-p$ 上升）而增加，系数是 $\\delta$", "系数")]),
                   ("名义需求增长的均值", [(48, "它的增长 $\\Delta x_t$ 各期独立，服从正态分布，均值为 $\\delta$", "均值")]),
                   ("每天的波幅", [(72, "$\\delta$是每天的波幅", "每天的波幅")])]),
    ("$\\sigma$", [("标准差，$\\sigma^{2}$ 是方差",
                    [(45, "实体扰动的方差$\\sigma^{2}_{u}=1$", "方差"), (48, "误差的方差为 $\\sigma^{2}$", "方差"),
                     (49, "供给冲击的标准差 $\\sigma$", "标准差"), (53, "冲击的标准差 $\\sigma$", "标准差"),
                     (62, "$\\sigma_e$是冲击的标准差", "标准差"), (80, "$u$与$e$的方差是$\\sigma_u^2$与$\\sigma_e^2$", "方差")]),
                   ("需求对利率的系数", [(46, "随利率上升而减少，系数是 $\\sigma$", "利率")]),
                   ("跨期替代弹性", [(55, "$\\sigma$ 就是跨期替代弹性", "跨期替代弹性"), (71, "跨期替代弹性$\\sigma$", "跨期替代弹性"),
                                (73, "\\textbf{跨期替代弹性}（intertemporal elasticity of substitution）$\\sigma$", "跨期替代弹性")]),
                   ("效用函数的参数", [(68, "$\\gamma$与$\\sigma$是效用函数的参数", "效用函数的参数")]),
                   ("出口与进口共同的需求弹性", [(78, "$\\sigma>1$是出口与进口共同的需求弹性", "出口与进口共同的需求弹性")]),
                   ("报告的增长率多出的比例", [(81, "报告的增长率是未经操纵的增长率的 $1+\\sigma$ 倍", "报告的增长率")]),
                   ("效用函数 $c^{1-\\sigma}/(1-\\sigma)$ 的参数，跨期替代弹性是 $1/\\sigma$",
                    [("A", "常用的效用函数是 $u(c)=c^{1-\\sigma}/(1-\\sigma)$", "效用函数"),
                     ("A", "$1/\\sigma$ 叫\\textbf{跨期替代弹性}", "跨期替代弹性")])]),
    ("$\\kappa$", [("每年纠正的比例", [(19, "$\\kappa$ 是每年纠正的比例", "每年纠正的比例")]),
                   ("物价对利差的反应", [(25, "市场利率每比自然利率低 1 个百分点，物价每年就涨 $\\kappa$\\%", "物价")]),
                   ("资本对利差的敏感程度", [(37, "$\\kappa$越大，资本对利差越敏感", "资本对利差")]),
                   ("货币规则对上期产出缺口的反应",
                    [(48, "\\Delta m_t=\\mu+\\kappa\\,y_{t-1}+\\varepsilon_t", ""), (48, "$\\kappa<0$ 是逆周期的规则", "规则")]),
                   ("通胀对产出缺口的系数", [(62, "\\pi_t=\\kappa\\, y_t+\\varepsilon_t", ""), (62, "$y_t$是产出缺口", "产出缺口")]),
                   ("参考的逆周期缓冲", [(65, "参考的缓冲$\\kappa$", "缓冲")]),
                   ("菲利普斯曲线里边际成本的系数", [(68, "$\\kappa$是菲利普斯曲线里边际成本的系数", "菲利普斯曲线里边际成本的系数")]),
                   ("估计的通胀方程的系数", [(74, "他们估计的方程是（系数他们记作$\\beta$，本书改记$\\kappa$", "系数")]),
                   ("平均的成本节省", [(79, "$\\kappa$是平均的成本节省", "平均的成本节省")])]),
    ("$\\phi$", [("通胀风险溢价", [(3, "$\\phi^{(n)}_t$ 是\\textbf{通胀风险溢价}", "通胀风险溢价")]),
                 ("兑换的补贴率", [(17, "$\\phi$ 是兑换的补贴率", "兑换的补贴率")]),
                 ("闲暇的权重", [(53, "用来定闲暇的权重 $\\phi$", "闲暇的权重")]),
                 ("菲利普斯曲线的斜率",
                  [(54, "\\pi_t=\\beta\\,\\E_t\\pi_{t+1}+\\phi\\,y_t", ""), (54, "这就是\\textbf{新凯恩斯菲利普斯曲线}", "菲利普斯曲线"),
                   (55, "菲利普斯曲线的斜率 $\\kappa$ 记作 $\\phi$", "菲利普斯曲线的斜率"), (66, "斜率$\\kappa$记作$\\phi$", "斜率")]),
                 ("知识存量对研究的外部回报",
                  [(56, "\\frac{\\dot A}{A}=\\xi\\,\\frac{L_A^{\\lambda}}{A^{1-\\phi}}", ""),
                   (56, "$\\phi>0$ 是正的外部回报的情形", "外部回报")]),
                 ("岗位消失的比率", [(57, "岗位按 $\\phi$ 消失", "消失")]),
                 ("需求冲击被抵消的比例", [(62, "需求冲击只抵消比例$\\phi$", "需求冲击")]),
                 ("在 A 部门工作的人的比例", [(73, "比例为$\\phi$的人在 A 部门工作", "A 部门工作")]),
                 ("出口商成本里本国投入的份额", [(78, "$\\phi$是出口商的生产成本里本国投入（如劳动）的份额", "本国投入")]),
                 ("利率规则里通胀的系数", [("A", "利率规则 $i_t=\\bar r+\\phi\\,\\pi_t+v_t$", "利率规则")])]),
]
REUSE = REUSE_CONV + REUSE_FREE


def where_of(defs) -> tuple[list[int], bool]:
    """The chapters of the defining phrases, and whether Appendix A is among them."""
    return sorted({n for n, _, _ in defs if n != "A"}), any(n == "A" for n, _, _ in defs)


def where_text(defs) -> str:
    if defs == CONV:
        return "（约定）"
    ns, app = where_of(defs)
    if not ns:
        return "（附录 A）"
    return f"（{chap_list(ns)}{'与附录 A' if app else ''}）"


def convention_of(letter: str) -> str:
    """The meaning the first table gives the letter: the part of the meaning cell in the letter's place."""
    hits = [(s.split("，"), m) for s, m, _ in SYMBOLS if letter in s.split("，")]
    assert len(hits) == 1, (letter, hits)
    syms, m = hits[0]
    parts = re.sub(r"（[^）]*）", "", m).split("；")
    return parts[syms.index(letter)] if len(parts) == len(syms) else parts[0]


def reuse_row(letter: str, uses) -> str:
    return f"{letter} & {'；'.join(m + where_text(d) for m, d in uses)} \\\\"


def check_reuse() -> None:
    n_def = 0
    for group, label in ((REUSE_CONV, "tab:app-symbols-reuse"), (REUSE_FREE, "tab:app-symbols-free")):
        body = table(label)
        for letter, uses in group:
            keys = []
            for i, (meaning, defs) in enumerate(uses):
                if defs == CONV:
                    # the convention is the first use, and it is the meaning of the first table
                    assert group is REUSE_CONV and i == 0, letter
                    assert convention_of(letter).startswith(meaning), (letter, meaning, convention_of(letter))
                    continue
                assert defs and all(k in meaning for _, _, k in defs), (letter, meaning)
                for n, phrase, key in defs:
                    defined(n, phrase, key)
                    n_def += 1
                ns, _ = where_of(defs)
                keys.append(ns[0] if ns else 1000)
            # the uses are in the order of the chapters, those of Appendix A alone last
            assert keys == sorted(keys), f"{letter}: the uses are not in the order of the chapters"
            if group is REUSE_FREE:
                # no convention: the letter is not in the first table
                assert not any(letter in s.split("，") for s, _, _ in SYMBOLS), letter
                assert all(d != CONV for _, d in uses), letter
            assert reuse_row(letter, uses) in body, (label, letter)
            say(reuse_row(letter, uses))
        rows = re.findall(r"^(\$[^$]+\$) & ", body, re.M)
        assert rows == [l for l, _ in group], (label, rows)
        assert len(re.findall(r"\\\\$", body, re.M)) == len(group), label
    # the letters with a convention take them in the order of the first table
    order = [l for s, _, _ in SYMBOLS for l in s.split("，")]
    assert [order.index(l) for l, _ in REUSE_CONV] == sorted(order.index(l) for l, _ in REUSE_CONV)
    say(f"下面两表举出其中的{cn(len(REUSE))}个，各种用法按章的顺序排",
        f"前一表的{cn(len(REUSE_CONV))}个字母有全书的约定，先写约定，再写别处的用法",
        f"后一表的{cn(len(REUSE_FREE))}个没有全书的约定",
        "表里只举出一部分用法，括号里的章也未必列全")
    print(f"ok the letters with several meanings: {len(REUSE_CONV)} with a convention and {len(REUSE_FREE)} without, "
          f"{n_def} defining phrases")


def at(n: int | str, *phrases: str) -> str:
    """The \\chref of chapter n (the \\appref of Appendix A for "A"), after checking that it holds each phrase: the
    chapter a sentence of the appendix names is the chapter whose words were checked."""
    src = appendix_a() if n == "A" else chapters()[n]
    for s in phrases:
        assert s in src, (n, s)
    return "\\appref{app:math}" if n == "A" else f"\\chref{{{L(n)}}}"


def check_notation() -> None:
    """The examples of the two ways of handling an author's notation, and the same quantity under two letters."""
    # Chapter 55: Taylor's r and p become i and pi
    t55 = chapters()[55]
    k = t55.index("本书把他的 $r$ 记作 $i$")
    assert "taylor1993" in t55[k - 120:k]
    taylor = re.search(r"本书把他的 (\$r\$) 记作 (\$i\$)、(\$p\$) 记作 (\$\\pi\$)", t55)
    c55 = at(55, taylor.group(0), "泰勒规则")
    say(f"比如{c55}的泰勒规则，把泰勒原文的 {taylor.group(1)} 记作 {taylor.group(2)}、{taylor.group(3)} 记作 {taylor.group(4)}")
    # Chapter 46: Dornbusch's r and r* become i and i^f
    dorn = "多恩布什用 $r$ 与 $r^{*}$ 表示本国与世界的利率，本书的 $r^{*}$ 留给中性利率，所以改写成 $i$ 与 $i^{f}$"
    old, new = re.fullmatch(r"多恩布什用 (.+?) 表示本国与世界的利率，.*改写成 (.+)", dorn).groups()
    say(f"{at(46, dorn, '超调')}的汇率超调模型，把多恩布什原文的 {old} 改写成 {new}")
    # Chapter 53 keeps the Academy's notation
    rbc = "这里照科学院的记号，$i$ 是投资，$r$ 是资本的租金率"
    c53 = at(53, rbc, "瑞典皇家科学院在为 2004 年的奖发布的科学背景")
    say(f"比如{c53}的模型，照瑞典皇家科学院为 2004 年诺贝尔奖发布的科学背景的记号，{rbc.split('，', 1)[1]}")
    # the slope of the Phillips curve: King's phi in Chapter 54; Woodford (2001) in Chapter 55 and Eggertsson and
    # Woodford in Chapter 66 renamed kappa to phi; Chapter 62's simple model keeps kappa
    s55, s66 = "菲利普斯曲线的斜率 $\\kappa$ 记作 $\\phi$", "斜率$\\kappa$记作$\\phi$"
    k = t55.index(s55)
    assert "woodford2001" in t55[k - 300:k]
    t66 = chapters()[66]
    k = t66.index(s66)
    assert "Eggertsson 与 Woodford" in t66[k - 200:k]
    c54 = at(54, "\\pi_t=\\beta\\,\\E_t\\pi_{t+1}+\\phi\\,y_t", "King 说，它把参数 $\\phi$")
    say(f"菲利普斯曲线的斜率，{c54}的 King 模型记作 $\\phi$",
        f"{at(55, s55)}与{at(66, s66)}的模型，把 Woodford 等人的 $\\kappa$ 也改记作 $\\phi$")
    c62 = at(62, "\\pi_t=\\kappa\\, y_t+\\varepsilon_t", "$y_t$是产出缺口")
    say(f"{c62}的简单模型里，通胀对产出缺口的系数却记作 $\\kappa$")
    # the elasticity of intertemporal substitution: sigma in Chapters 55, 71 and 73; 1/sigma in Appendix A and Chapter 56
    ies = [at(55, "$\\sigma$ 就是跨期替代弹性"), at(71, "跨期替代弹性$\\sigma$"),
           at(73, "\\textbf{跨期替代弹性}（intertemporal elasticity of substitution）$\\sigma$")]
    say(f"跨期替代弹性，{ies[0]}、{ies[1]}与{ies[2]}的模型记作 $\\sigma$")
    cA = at("A", "$1/\\sigma$ 叫\\textbf{跨期替代弹性}")
    say(f"{cA}的效用函数里，它是 $1/\\sigma$")
    # Chapter 56's consumption growth has the form of Appendix A's, which Appendix A calls the same Euler equation
    a = appendix_a()
    g56 = "$g=\\dot C/C=(r-\\rho)/\\sigma$"
    k56 = a.index(f"\\chref{{{L(56)}}}的 {g56}")
    assert "就是这个欧拉方程在连续时间里的样子" in a[k56:k56 + 200]
    gA = re.search(r"取对数，消费的增长率约是 (\$\(r-\\delta\)/\\sigma\$)", a).group(1)
    say(f"{at(56, g56)}的 {g56} 与{cA}的消费增长率 {gA} 同形，跨期替代弹性也是 $1/\\sigma$")
    print("ok the notation examples (Chapters 46, 53, 54, 55, 56, 62, 66, 71, 73 and Appendix A)")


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
    c74 = at(74, "长期通胀预期他们记作$\\pi^{*}$，本书改记$\\pi^{L}$")
    say("星号留给中性利率 $r^{*}$", f"为了不与它混淆，外国的变量用上标 f，{c74}的长期通胀预期记作 $\\pi^{{L}}$")
    # Chapter 66: the natural rate of Eggertsson and Woodford, moved by the demand shock and negative in the trap
    c66 = at(66, "$r^{*}_t$是自然利率", "需求冲击$d_t$写成了$\\sigma r^{*}_t$", "$r^{*}_L$是每季$-0.5\\%$")
    say(f"{c66}的模型里，$r^{{*}}_t$ 是随需求冲击变动的自然利率，可以是负的")
    t40 = chapters()[40]
    k = t40.index("人均产出不再变化，这就是稳态")
    assert "k^{*}=" in t40[k:k + 60]
    c13, c40, c70 = at(13, "可持续水平 $D^{*}=PS/(r-g)$"), at(40, "这就是稳态"), at(70, "保持债务率不变的基本盈余$s^{*}=")
    say(f"别的带星号的量，如{c13}的可持续债务 $D^{{*}}$、{c40}的稳态资本 $k^{{*}}$、"
        f"{c70}的保持债务率不变的基本盈余 $s^{{*}}$，是各章在用到时说明的记号")
    # Chapter 21 compares Britain with India, India = 100, and stars India's values
    c21 = at(21, "以印度 $=100$，记英国的白银工资为 $W/W^{*}$")
    say(f"{c21}的英印比较里，带星号的是印度的量，如印度的白银工资 $W^{{*}}$")
    print("ok the stars (Chapters 5, 13, 21, 40, 66, 70, 74)")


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
    ("bis", "国际清算银行", "汇率与外汇成交额，政策利率与央行资产，信贷与信贷缺口，房地产价格，消费物价，日本的政府债务",
     lambda n, h: h in ("stats.bis.org", "data.bis.org"),
     ["exchange rate", "turnover", "policy rate", "central bank total assets", "credit", "property price", "land price",
      "consumer price", "general government"]),
    ("wb", "世界银行", "世界发展指标的通胀、汇率、国际收支、价格水平、GDP、增长与外债，商品价格里的原油",
     lambda n, h: h in ("api.worldbank.org", "worldbank.org"),
     ["World Development Indicators", "inflation", "exchange rate", "current account", "Price levels", "GDP", "GDP growth",
      "external debt", "crude-oil"]),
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
     "利率、美元指数、工业生产、美联储的资产与托管证券、商业票据，中性利率的估计、预期通胀、期限溢价与全要素生产率",
     lambda n, h: h in ("federalreserve.gov", "newyorkfed.org", "frbsf.org", "clevelandfed.org"),
     ["interest rate", "dollar index", "Industrial production", "Federal Reserve's assets", "custody", "commercial paper",
      "natural rate of interest", "expected inflation", "risk premium", "total factor productivity"]),
    ("fred", "圣路易斯联储的经济数据库 FRED", "美国的物价、利率、货币、美联储的资产负债表、经常账户与国际投资头寸",
     lambda n, h: h == "fred.stlouisfed.org", ["price", "rates", "monetary base", "balance sheet", "current-account", "international investment position"]),
    ("fraser", "圣路易斯联储的历史文献库 FRASER", "扫描本里的利率、准备金、汇率与帝国银行的账",
     lambda n, h: h == "fraser.stlouisfed.org", ["rates", "reserve", "yen", "Reichsbank"]),
    ("usgov", "美国政府出版物", "《总统经济报告》的表，人口普查局的历史统计与贸易，财政部的关税收入与通胀保值债券；第 38 章的一份兼用加拿大统计局的数据",
     lambda n, h: h in ("govinfo.gov", "www2.census.gov", "census.gov", "api.fiscaldata.treasury.gov")
     or n == "menu_us_canada_1946_1969",
     ["Economic Report of the President", "Historical Statistics", "trade", "customs", "TIPS"]),
    # (menu_us_canada_1946_1969, Chapter 38, is the Economic Report of the President with Statistics Canada)
    ("japan", "日本银行、财务省、内阁府、总务省与金融厅",
     "利率、国债收益率与持有者、日本银行的账及其承购与卖出的国债、日元对美元的汇率、物价、储蓄率、失业、资金循环与不良贷款",
     lambda n, h: h in ("boj.or.jp", "stat-search.boj.or.jp", "mof.go.jp", "esri.cao.go.jp", "e-stat.go.jp", "fsa.go.jp"),
     ["discount rate", "bond yields", "holders", "Bank of Japan's accounts", "underwritten by the Bank of Japan",
      "sold by it", "yen-dollar rate", "Price Index", "saving rate", "unemployment", "Financial surplus",
      "non-performing loans"]),
    ("othercb", "其他国家的央行与官方机构",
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


# snapshots that draw on several providers: (name, the group they are filed under, another provider they name)
MULTI = [("inflation21_series", "bis", "Eurostat"), ("pandemic_series", "bea", "Eurostat"),
         ("abenomics_data", "japan", "(BIS)"), ("depressionus_annual", "usgov", "Federal Reserve Bulletin")]

# the second table: data put together by scholars (and the catch-all of papers' data)
SCHOLARS = ("maddison", "pwt", "ucdavis", "shiller", "papers")
# the first table: international institutions; the second: the official bodies of single countries
INTL = ("bis", "wb", "imf", "un", "eu")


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
    assert set(SCHOLARS) <= {r[0] for r in out} and set(INTL) <= {r[0] for r in out}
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
    assert SNAPS == ROOT / "data" / "snapshots" and (ROOT / "data" / "fetch").is_dir() and (ROOT / "checks").is_dir()
    assert len(list((ROOT / "checks").glob("check_ch*.py"))) >= 80
    say("全书引用的数据与史料，下载时都存一份副本，叫\\textbf{数据快照}（snapshot），放在仓库的 \\texttt{data/snapshots}",
        "取数脚本放在 \\texttt{data/fetch}，各章的校验脚本放在 \\texttt{checks}，读快照，核对正文里的数")
    say(f"快照分两类，数据序列 {len(data)} 份，史料 {len(facts)} 份",
        "每份快照旁有一个\\textbf{元数据}（metadata）文件，记着来源、网址、下载日期、许可条款与用在哪几章")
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
        f"每份文件记着网址与格式，{hashed:,} 份还记着整个文件的 SHA-256 \\textbf{{校验值}}（hash）",
        "校验值由文件的全部内容算出，文件改动一个字节，校验值就对不上")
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
    for label, rows_ in (("tab:app-sources", [r for r in out if r[0] in INTL]),
                         ("tab:app-sources-national", [r for r in out if r[0] not in SCHOLARS + INTL]),
                         ("tab:app-sources-scholars", [r for r in out if r[0] in SCHOLARS])):
        body = table(label)
        for r in rows_:
            assert row_tex(r) in body, (label, r[1])
            say(row_tex(r))
        assert len(re.findall(r"\\\\$", body, re.M)) == len(rows_), label
    say(f"数据序列按提供者分成{cn(len(out))}组，列在三张表里",
        f"国际机构{cn(len(INTL))}组，各国官方机构{cn(len(out) - len(INTL) - len(SCHOLARS))}组，"
        f"学者整理的数据{cn(len(SCHOLARS))}组")
    # the snapshots that draw on several providers are filed under one, as a rule by the address of their metadata
    for n, key, other in MULTI:
        d = snapshots()[n]
        assert family_of(n) == key and other in d["source"] + " " + d["title"], (n, key, other)
        assert [k for k, _, _, p, _ in FAMILIES if p("", host(str(d["url"])))][0] == key, n
    say("兼用几家数据的快照只归入一组，一般按元数据所记的网址归组", "最后一栏是用到它们的章",
        "提供者 & 内容 & 份数 & 章 \\\\\\midrule")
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
    for n in names:
        lic = snaps[n]["license"]
        assert ("prohibited" in lic or "do not circulate" in lic) and ".gitignore" in lic, n
        assert (ROOT / snaps[n]["fetch"]).exists() and snaps[n]["fetch"].startswith("data/fetch/"), n
    say("许可不准转发的数据，仓库里只留元数据与取数脚本，用的时候由脚本取回")
    # the chapters named are those the two snapshots are used in
    (coins,), (shares,) = snaps["darley2014_coin_finds"]["used_in"], snaps["fgr2009_1720_shares"]["used_in"]
    say(f"现在有{'两' if len(names) == 2 else cn(len(names))}份，即\\chref{{{L(coins)}}}的印度出土的罗马与早期拜占庭钱币，与\\chref{{{L(shares)}}}的伦敦与巴黎的逐日股价")
    # data/SOURCES.md lists every snapshot in its table of sources in use
    s = SOURCES_MD.read_text(encoding="utf-8")
    in_use = s.split("\n## Planned")[0]
    missing = [n for n in snaps if f"`{n}`" not in in_use]
    assert not missing, f"{len(missing)} snapshots not in data/SOURCES.md: {missing[:10]}"
    assert "| Source | Provider | Link | What it covers | Snapshots | Chapters |" in in_use
    md_rows = [l for l in in_use.splitlines() if l.startswith("|") and not l.startswith("|---")][1:]
    assert md_rows and all(len(c := [x.strip() for x in l.strip().strip("|").split(" | ")]) == 6 and all(c)
                           for l in md_rows)
    say("\\texttt{data/SOURCES.md} 列出全部快照，每行写明来源、提供者、内容与用在哪几章")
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
    # every Chinese character outside the commands' arguments is in a phrase the script reads
    words = [(m.group(), t[max(0, m.start() - 15):m.end() + 15].replace("\n", " ")) for m in re.finditer(r"[\u4e00-\u9fff]+", masked)
             if not all(covered[m.start():m.end()])]
    for w in words[:40]:
        print("    not read:", w)
    assert not words, f"{len(words)} runs of words of the text not read"
    runs = list(re.finditer(r"\d+", masked))
    bad = [(r.group(), t[max(0, r.start() - 25):r.end() + 10].replace("\n", " ")) for r in runs
           if not all(covered[r.start():r.end()])]
    # what may stand unread: the size of SHA-256, the year of the Nobel prize, the column widths
    allowed = {"256", "2004", "0", "24", "2"}
    bad = [b for b in bad if not (b[0] in allowed and ("SHA-256" in b[1] or "诺贝尔奖" in b[1] or "linewidth" in b[1]))]
    for b in bad[:60]:
        print("    not read:", b)
    assert not bad, f"{len(bad)} numbers of the text not read"
    print(f"ok all {len(runs)} numbers and every word of the text are read ({len(set(COVERED))} phrases)")


def check_pointers() -> None:
    t = tex_text()
    labels = {m for c in chapters().values() for m in re.findall(r"\\label\{(ch:[a-z0-9]+)\}", c)}
    for m in re.finditer(r"\\chref\{([^}]+)\}", t):
        assert m.group(1) in labels, m.group(1)
        after = t[m.end():m.end() + 10]
        assert after.startswith(("的", "与\\chref", "、\\chref", "讲过")) or t[m.start() - 1] == "（", (m.group(1), after)
    for lab in re.findall(r"\\appref\{([^}]+)\}", t):
        assert lab in ("app:math",), lab
    assert "“" not in t and "”" not in t
    for bad in ("报告说", "论文说", "网页说", "数据显示", "公告说"):
        assert bad not in t
    for sec, lab in [("记号约定", "sec:symbols-conventions"), ("同一个字母的几种用法", "sec:symbols-reuse"),
                     ("数据来源", "sec:symbols-data")]:
        say(f"\\section{{{sec}}}\\label{{{lab}}}")
    say(START)
    print("ok pointers, labels and words")


def main() -> None:
    check_symbols()
    check_reuse()
    check_notation()
    check_stars()
    check_pointers_in()
    check_data()
    check_pointers()
    say("\\caption{全书的主要符号}\\label{tab:app-symbols}",
        "\\caption{有全书约定的字母在别处的意思}\\label{tab:app-symbols-reuse}",
        "\\caption{没有全书约定的字母在各章里的意思}\\label{tab:app-symbols-free}",
        "\\caption{国际机构提供的数据序列}\\label{tab:app-sources}",
        "\\caption{各国官方机构提供的数据序列}\\label{tab:app-sources-national}",
        "\\caption{学者整理的数据序列}\\label{tab:app-sources-scholars}")
    # the prose around the tables, and their heads
    say("全书尽量让同一个字母在各章里意思一样", "符号 & 含义 & 说明见 \\\\\\midrule",
        "原作者的记号与本书不同时，正文有两种处理", "一种是改成本书的记号，并注明原来的写法",
        "另一种是照录原来的记号，再说明它与本书的不同",
        "字母有限，有些字母在不同的章里意思不同", "读哪一章，仍以那一章的说明为准",
        "字母 & 意思（括号里是章） \\\\\\midrule", "也要留意同一个量换了字母")
    say("本附录分两部分", "前两节讲全书的记号，先讲全书的约定，再讲同一个字母在不同章里的几种意思", "后一节讲全书的数据从哪里来，怎样保存，怎样核对",
        "下表列出这些约定，最后一栏是正文说明它的章", "约定也有例外，下一节举出一些")
    coverage()
    print("Appendix B: all checks passed")


if __name__ == "__main__":
    main()
