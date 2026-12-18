"""Check Appendix A (数学工具) of zh/appendices.tex: every number, every pointer and every claim about the chapters.

    python3 checks/check_appA.py

Inputs
  zh/appendices.tex             Appendix A is the part from \\chapter{数学工具} to \\chapter{符号与数据来源}
  data/snapshots/appA_facts     Cochrane's account of the Blanchard-Kahn method (The Fiscal Theory of the Price Level,
                                the author's shortened manuscript, p. 579 = PDF p. 255) and the Econometric Society's
                                page of Blanchard and Kahn (1980); data/fetch/appendixA.py finds each quotation on its
                                page and runs this script last
  zh/ch...                      the chapters the appendix points to: their equations as printed, the words it repeats
                                (tell), and the chapter where each tool is first used

This script

1. checks each number of the text with said(): the phrase is in the text and each number is a teaching input or a
   result computed here, with NumPy and SciPy, linearsolve 3.6.3 (the example of the Taylor principle, Klein's method;
   where the library refuses to solve, its own matrices a and b go to scipy.linalg.eigvals, as Chapter 55 does) and
   statsmodels 0.14.5 (VARProcess.orth_ma_rep for the impulse responses); every Arabic number of the text must lie in a
   phrase said() read (coverage()); every chain a = b of plain arithmetic in the text's math holds (arithmetic());
2. checks the appendix's own key equations as printed, and numerically what the text says of them;
3. checks the equations of the chapters it names (as printed there), the words of the chapters it repeats, and each
   claim that a tool is first used in a given chapter (the first chapter, in the book's order, where it appears);
4. checks the forms of the pointers (\\chref{..}的, 讲过, or in brackets), that each equation named next to a chapter
   is that chapter's, the bold terms (each bold once, at its first use), the bibliography items and the anchors.

Set APPA_TEX to a scratch copy of zh/appendices.tex to run the checks on it (mutation tests).
"""
from __future__ import annotations

import math
import os
import re
import sys
import warnings
from functools import lru_cache
from importlib.metadata import version as dist_version
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.linalg as sla
from scipy.optimize import minimize_scalar

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, anchors, load_snapshot, quoted  # noqa: E402

import linearsolve as ls  # noqa: E402
from statsmodels.tsa.vector_ar.var_model import VARProcess  # noqa: E402

TEX = Path(os.environ.get("APPA_TEX", ROOT / "zh" / "appendices.tex"))
BIB = ROOT / "references_zh.tex"
FETCH = "data/fetch/appendixA.py"
START, STOP = "\\chapter{数学工具}\\label{app:math}", "\\chapter{符号与数据来源}"
SECTIONS = [("对数与增长率", "sec:math-logs"), ("差分方程与稳定性", "sec:math-difference"),
            ("跨期最优化与欧拉方程", "sec:math-euler"), ("对数线性化", "sec:math-loglin"),
            ("理性预期模型的解", "sec:math-re"), ("向量自回归入门", "sec:math-var")]


# ---------------------------------------------------------------------------------------------------
# 1. The text
def raw() -> str:
    t = TEX.read_text(encoding="utf-8")
    assert t.count(START) == 1 and t.count(STOP) == 1 and t.index(START) < t.index(STOP)
    return t[t.index(START):t.index(STOP)]


def tex_text() -> str:
    """Appendix A without its comment lines."""
    return "\n".join(l for l in raw().splitlines() if not l.lstrip().startswith("%"))


def body() -> str:
    """The text without the headings (for first uses)."""
    return re.sub(r"\\(?:chapter|section)\{[^}]*\}", "", tex_text())


@lru_cache(maxsize=None)
def chapters() -> dict[int, str]:
    """The chapters, by number, without their comment lines."""
    out = {}
    for f in sorted((ROOT / "zh").glob("ch*.tex")):
        n = int(re.match(r"ch(\d+)_", f.name).group(1))
        out[n] = "\n".join(l for l in f.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("%"))
    return out


@lru_cache(maxsize=None)
def chapter_label() -> dict[str, int]:
    """ch:slug -> chapter number."""
    out = {}
    for n, t in chapters().items():
        m = re.search(r"\\label\{(ch:[a-z0-9]+)\}", t)
        out[m.group(1)] = n
    return out


DISPLAY = re.compile(r"\\begin\{(equation|align|keyeq|gather)\*?\}(.*?)\\end\{\1\*?\}", re.S)


@lru_cache(maxsize=None)
def equations() -> list[tuple[int, list[str], str]]:
    """Every displayed equation of the chapters, in the book's order: (chapter, labels, body without labels)."""
    out = []
    for n, t in chapters().items():
        for m in DISPLAY.finditer(t):
            labels = re.findall(r"\\label\{([^}]+)\}", m.group(2))
            out.append((n, labels, " ".join(re.sub(r"\\label\{[^}]+\}", "", m.group(2)).split())))
    return out


def eq(label: str) -> tuple[int, str]:
    hits = [(n, b) for n, labs, b in equations() if label in labs]
    assert len(hits) == 1, label
    return hits[0]


def first_eq(pattern: str) -> str:
    """The label of the first displayed equation of the book whose body matches."""
    for n, labs, b in equations():
        if re.search(pattern, b):
            assert labs, (n, b[:60])
            return labs[0]
    raise AssertionError(pattern)


def first_chapter(words: str) -> int:
    return min(n for n, t in chapters().items() if words in t)


# ---------------------------------------------------------------------------------------------------
# 2. Numbers: said() and the parts of the text it does not read
AMOUNT = re.compile(r"(\d[\d,]*(?:\.\d+)?)")
MASKS = [re.compile(r"\\(?:label|cite|chref|secref|figref|tabref|exref|eqref|ref|url)\{[^}]*\}"),
         re.compile(r"_\{[^}]*\}|_\d"),
         re.compile(r"\^\{[^}]*\}|\^\d")]
COVERED: list[str] = []


def mask(s: str) -> str:
    for p in MASKS:
        s = p.sub(lambda m: " " * len(m.group(0)), s)
    return s


def figure(s: str) -> float:
    return float(s.replace(",", ""))


def say(*phrases: str) -> None:
    t = tex_text()
    for s in phrases:
        assert s in t, f"not in the text: {s!r}"


def said(phrase: str, *values: float | None, slack: float = 0.0) -> None:
    """The phrase is in the text, and each number it prints is the value given, within half a unit of its last digit
    (plus slack). None skips a number (one checked by an assertion)."""
    say(phrase)
    found = AMOUNT.findall(mask(phrase))
    assert len(found) == len(values), f"{phrase!r}: {len(found)} numbers {found}, {len(values)} values"
    for digits, v in zip(found, values):
        if v is None:
            continue
        decimals = len(digits.split(".")[1]) if "." in digits else 0
        tol = 0.5 * 10 ** -decimals + slack
        quoted(f"{phrase[:50]!r}: {digits}", abs(float(v)), figure(digits), tol=tol + 1e-9)
    COVERED.append(phrase)


def told(n: int, words: str) -> list[float]:
    """The numbers chapter n prints in the words (its own script checks them)."""
    assert words in chapters()[n], (n, words)
    return [figure(x) for x in AMOUNT.findall(mask(words))]


def tell(n: int, words: str, before: str = "", after: str = "", pre: tuple = (), post: tuple = ()) -> None:
    """The text repeats words of chapter n, with the numbers that chapter prints."""
    said(before + words + after, *pre, *told(n, words), *post)


def coverage() -> None:
    t = tex_text()
    m = mask(t)
    covered = bytearray(len(t))
    for s in set(COVERED):
        k = t.find(s)
        while k >= 0:
            covered[k:k + len(s)] = b"\x01" * len(s)
            k = t.find(s, k + 1)
    runs_ = list(re.finditer(r"\d+", m))
    bad = [(r.group(), t[max(0, r.start() - 25):r.end() + 10].replace("\n", " ")) for r in runs_
           if not all(covered[r.start():r.end()])]
    for b in bad[:80]:
        print("    not read:", b)
    assert not bad, f"{len(bad)} numbers of the text not read by said()"
    print(f"ok all {len(runs_)} numbers of the text are read by said() ({len(set(COVERED))} phrases)")


N_CHAINS = 9


def arithmetic() -> None:
    """Every chain a = b (or a < b, a > b) of the text's inline math whose parts are plain arithmetic holds, to the
    rounding of the printed result; a per cent sign divides by 100."""
    n = 0
    for m in re.finditer(r"\$([^$]*)\$", tex_text()):
        parts = re.split(r"(=|\\approx|<|>)", m.group(1))
        vals = []
        for part in parts[::2]:
            e = (part.replace("\\times", "*").replace("\\%", "*0.01").replace("^{", "**(").replace("}", ")")
                 .replace("\\,", "").strip())
            vals.append((e, eval(e)) if re.fullmatch(r"[\d.+\-*/() ]+", e) and re.search(r"\d", e) else None)  # noqa: S307
        for (a, b, op) in zip(vals, vals[1:], parts[1::2]):
            if a is None or b is None:
                continue
            (_, v1), (e2, v2) = a, b
            if op == "<":
                assert v1 < v2, m.group(1)
            elif op == ">":
                assert v1 > v2, m.group(1)
            else:
                g = re.fullmatch(r"-?\d+(?:\.(\d+))?(\*0\.01)?", e2)
                assert g, m.group(1)
                decimals = len(g.group(1) or "") + (2 if g.group(2) else 0)
                assert abs(v1 - v2) <= 0.5 * 10 ** -decimals + 1e-9, m.group(1)
            n += 1
    assert n == N_CHAINS, n
    print(f"ok {n} chains of plain arithmetic in the math")


def enumerators() -> None:
    """The (1), (2), (3) of the examples."""
    for k in (1, 2, 3):
        said(f"（{k}）", k)


# ---------------------------------------------------------------------------------------------------
# 3. The snapshot
@lru_cache(maxsize=None)
def snapshot() -> tuple[pd.DataFrame, dict]:
    df, m = load_snapshot("appA_facts", dtype=str, keep_default_na=False)
    assert m["used_in"] == ["A"] and m["fetch"] == FETCH
    assert "@" not in str(m) + df.to_csv()
    return df, m


def has(rid: str, *words: str) -> None:
    q = snapshot()[0].set_index("id").loc[rid, "quote"]
    for w in words:
        assert w in q, (rid, w)


# ---------------------------------------------------------------------------------------------------
# Words generated from the numbers (so that a changed direction or rank is caught)
def than1(x: float) -> str:
    return "大于" if x > 1 else "小于"


def circle(lam: float) -> str:
    return "在单位圆外" if abs(lam) >= 1 else "在单位圆内"


def rise(x: float, up: str = "升", down: str = "降") -> str:
    return up if x > 0 else down


def share(x: float) -> str:
    """A fraction in words."""
    words = {1 / 2: "一半", 1 / 3: "三分之一", 1 / 4: "四分之一", 2 / 3: "三分之二"}
    k = min(words, key=lambda w: abs(w - x))
    assert abs(k - x) < 0.05, x
    return words[k]


CN = "零一二三四五六七八九"


def label_of(n: int) -> str:
    return next(lab for lab, k in chapter_label().items() if k == n)


# ---------------------------------------------------------------------------------------------------
# 4. The sections
def KEYEQ(label: str) -> str:
    """An equation of the appendix as printed, whitespace collapsed."""
    m = [b for b in DISPLAY.finditer(tex_text()) if f"\\label{{{label}}}" in b.group(2)]
    assert len(m) == 1, label
    return " ".join(re.sub(r"\\label\{[^}]+\}", "", m[0].group(2)).split())


def intro():
    t = tex_text()
    heads = re.findall(r"\\section\{([^}]*)\}\\label\{([^}]*)\}", t)
    assert heads == SECTIONS, heads
    assert len(re.findall(r"\\section", t)) == 6 and "\\chapterstub" not in t
    say("正文反复用到的数学工具有六样，本附录一节讲一样。", "例题里的数字都是教学假设，结果是本书的计算。",
        "并注明正文从哪一章开始用它。")
    # each example is labelled and solved
    exs = re.findall(r"\\begin\{example\}\{[^}]*\}\\label\{(ex:math-[a-z]+)\}(.*?)\\end\{example\}", t, re.S)
    assert [e for e, _ in exs] == ["ex:math-logs", "ex:math-difference", "ex:math-euler", "ex:math-loglin",
                                   "ex:math-re", "ex:math-var"]
    assert all(b.count("\\solution") == 1 for _, b in exs)
    print("ok six sections, six examples")


def logs():
    assert KEYEQ("eq:math-logs") == ("\\begin{gathered} \\ln(1+g)\\approx g,\\qquad Z=XY\\ \\Rightarrow\\ g_Z\\approx "
                                     "g_X+g_Y,\\qquad Z=\\frac{X}{Y}\\ \\Rightarrow\\ g_Z\\approx g_X-g_Y,\\\\ "
                                     "T_2=\\frac{\\ln 2}{\\ln(1+g)}\\approx\\frac{0.693}{g} . \\end{gathered}")
    said("\\approx\\frac{0.693}{g}", math.log(2))
    said("增长率是 $g=X_t/X_{t-1}-1$", 1)
    said("$\\Delta\\ln X_t=\\ln X_t-\\ln X_{t-1}=\\ln(1+g)$", 1)
    said("$g$ 不大时，$\\ln(1+g)$ 约等于 $g$", 1)
    said("\\ln(1+g)\\approx g,\\qquad Z=XY", 1)
    said("T_2=\\frac{\\ln 2}{\\ln(1+g)}", 2, 1)
    # the error of ln(1+g) ≈ g is about g²/2
    for g in (0.01, 0.02, 0.05):
        assert abs((g - math.log1p(g)) - g * g / 2) < g ** 3 / 2
    said("误差约是 $g^{2}/2$", 2)
    # products and ratios: exact in logs, approximate in rates
    gx, gy = 0.03, 0.05
    assert math.isclose(math.log((1 + gx) * (1 + gy)), math.log1p(gx) + math.log1p(gy))
    assert math.isclose((1 + gx) * (1 + gy) - 1 - (gx + gy), gx * gy)
    say("按对数差算，这两条都是精确的，$\\Delta\\ln Z=\\Delta\\ln X+\\Delta\\ln Y$。")
    # the chapters' equations
    n, b = eq("eq:accounts-deflator")
    assert n == 2 and "1+g^{\\text{名义}}=\\bigl(1+g^{\\text{实际}}\\bigr)(1+\\pi)" in b
    first = first_eq(r"1\+g")
    say(f"正文最早的例子是\\chref{{{label_of(eq(first)[0])}}}的式~\\eqref{{{first}}}，它是名义增长率、实际增长率与通胀之间的精确关系。")
    n, b = eq("eq:prices-fisher")
    assert n == 3 and "i_t\\approx r_t+\\E_t\\pi_{t+1}" in b
    say("费雪方程的近似 $i_t\\approx r_t+\\E_t\\pi_{t+1}$ 见\\chref{ch:prices}的式~\\eqref{eq:prices-fisher}。")
    n, b = eq("eq:external-ppp")
    assert n == 5 and "\\Delta\\ln e=\\pi-\\pi^{f}" in b
    n, b = eq("eq:silver-qty")
    assert n == 13 and "g_P\\approx g_M+g_V-g_Y" in b
    n, b = eq("eq:meso-debt")
    assert n == 6 and "T_2=\\frac{\\ln 2}{\\ln(1+i)}" in b
    first = first_eq(r"\\ln ?2")
    say(f"翻一番的期数最早出现在\\chref{{{label_of(eq(first)[0])}}}的式~\\eqref{{{first}}}。")
    n, b = eq("eq:songming-avg")
    assert n == 12 and "\\bar g_X=\\left(\\frac{X_T}{X_0}\\right)^{1/T}-1" in b
    # hyperinflation chapters
    assert chapter_label()["ch:weimar"] == 26 and chapter_label()["ch:hyperinflation"] == 52
    # the example
    said("（1）名义利率 5\\%、通胀 3\\%", 1, 5, 3)
    said("（2）名义利率 60\\%、通胀 50\\% 呢？", 2, 60, 50)
    said("（3）每年增长 3\\%", 3, 3)
    said("（1）近似是 $5\\%-3\\%=2\\%$，精确是 $1.05/1.03-1=1.94\\%$", 1, 5, 3, 2, 1.05, 1.03, 1, 100 * (1.05 / 1.03 - 1))
    over = 0.10 / (1.6 / 1.5 - 1) - 1
    said(f"（2）近似是 10\\%，精确是 $1.6/1.5-1=6.67\\%$，近似多算了{share(over)}。", 2, 60 - 50, 1.6, 1.5, 1,
         100 * (1.6 / 1.5 - 1))
    assert abs(1.05 / 1.03 - 1 - 0.02) < 0.001                                         # 差得很少
    said("（3）精确是 $\\ln2/\\ln1.03=23.4$ 年，近似是 $0.693/0.03=23.1$ 年。", 3, 2, 1.03,
         math.log(2) / math.log(1.03), 0.693, 0.03, 0.693 / 0.03)
    print("ok 1 logs and growth rates")


def difference():
    assert KEYEQ("eq:math-difference") == ("x_{t+1}=a\\,x_t+c,\\qquad \\bar x=\\frac{c}{1-a}\\quad(a\\ne1),\\qquad "
                                           "x_t-\\bar x=a^{t}\\,(x_0-\\bar x) .")
    # the fixed point and the distance: iterate
    for a, c, x0 in ((0.9, 1.0, 0.0), (-0.5, 3.0, 10.0), (1.2, -1.0, 6.0)):
        xbar, x = c / (1 - a), x0
        for t in range(1, 30):
            x = a * x + c
            assert math.isclose(x - xbar, a ** t * (x0 - xbar), rel_tol=1e-9, abs_tol=1e-9)
    said("$|a|<1$ 时距离越来越小，不动点是稳定的；$|a|>1$ 时距离越来越大，不动点不稳定。$a$ 是负数时，距离正负交替。", 1, 1)
    said("\\bar x=\\frac{c}{1-a}\\quad(a\\ne1)", 1, 1)
    said("距离缩小一半要 $\\ln2/(-\\ln|a|)$ 期", 2)
    # the chapters
    n, b = eq("eq:meso-debt")
    assert "D_{t+1}=(1+i)\\,D_t-x_{t+1}" in b and "\\bar D=\\frac{\\bar x}{i}" in b
    first = first_eq(r"[A-Za-z]_\{t\+1\}=")
    n, b = eq(first)
    assert b == "K_{t+1}=K_t+I_t-D_t,"
    said(f"最早的是\\chref{{{label_of(n)}}}的式~\\eqref{{{first}}}，资本存量逐期累积，$a=1$，没有不动点。", 1)
    first = first_eq(r"_\{t\+1\}=.*(\\bar|\^\{\*\})")
    said(f"最早有不动点的是\\chref{{{label_of(eq(first)[0])}}}的式~\\eqref{{{first}}}，那里 $a=1+i$，{than1(1 + 1 / 3)} 1，",
         1, 1)
    # D̄ = x̄/i is the fixed point c/(1-a) with a = 1+i and c = -x̄
    i, xb = 1 / 3, 1.0
    assert math.isclose(-xb / (1 - (1 + i)), xb / i)
    n, b = eq("eq:africa-store")
    assert n == 14 and "S_{t+1}=(1-\\delta)\\,S_t+I-G_t" in b and "S^{*}=\\frac{I-G}{\\delta}" in b
    said(f"$a=1-\\delta$，{than1(1 - 0.1)} 1，库存趋向 $S^{{*}}$", 1, 1)
    n, b = eq("eq:bullion-hume")
    assert n == 19 and "x_{t+1}=(1-\\kappa)\\,x_{t}" in b
    said("属于 $c=0$ 的情形", 0)
    tell(25, "满足 $g_{t+1}=(1-\\beta\\kappa)\\,g_t$", "\\chref{ch:wicksell}讲过，利差", "，这也是 $c=0$ 的情形。",
         post=(0,))
    say("\\chref{ch:wicksell}讲过，利差满足")
    assert "利差 $g_t=r^{n}-i_t$ 满足 $g_{t+1}=(1-\\beta\\kappa)\\,g_t$" in chapters()[25]
    n, b = eq("eq:budget-dynamics")
    assert n == 50 and b.startswith("b_{t+1}=\\frac{1+r}{1+g}\\,b_t-s_t")
    said("里 $a=(1+r)/(1+g)$", 1, 1)
    stable = lambda r, g: "稳定" if (1 + r) / (1 + g) < 1 else "不稳定"  # noqa: E731
    say(f"$r<g$ 时{stable(0.01, 0.03)}，$r>g$ 时{stable(0.03, 0.01)}。")
    n, b = eq("eq:silver-debt")
    assert n == 13 and b.startswith("d_{t+1}=\\frac{1+r}{1+g}\\,d_t-ps")
    n, b = eq("eq:medieval-dynamics")
    assert n == 11 and "y_{t+1}=\\Big(\\frac{\\rho}{\\gamma}\\Big)^{\\alpha}y_t^{\\,1-\\alpha}" in b
    # in logs: ln y(t+1) = α ln(ρ/γ) + (1-α) ln y(t)
    al, rg, y = 0.4, 2.0, 0.7
    assert math.isclose(math.log(rg ** al * y ** (1 - al)), al * math.log(rg) + (1 - al) * math.log(y))
    said("取对数以后正好是线性的，$a=1-\\alpha$", 1)
    n, b = eq("eq:solow-speed")
    assert n == 40 and "\\lambda\\approx(1-\\alpha)(n+g+\\delta)" in b
    told(40, "在稳态附近把式~\\eqref{eq:solow-accumulation}线性化")
    tell(40, "$\\ln 2/\\lambda$", "这是式~\\eqref{eq:solow-speed}，半衰期是 ", "。")
    # the example: b(t+1) = (1+r)/(1+g) b(t) - s(t), s = -2%
    s, b0 = -0.02, 0.60
    a1 = 1.01 / 1.03
    bbar1 = -s / (1 - a1)
    half = math.log(2) / -math.log(a1)
    b35 = bbar1 + (b0 - bbar1) * a1 ** 35
    a2 = 1.03 / 1.01
    bbar2 = -s / (1 - a2)
    b30 = bbar2 + (b0 - bbar2) * a2 ** 30
    sstar = (0.03 - 0.01) / 1.01 * b0
    # the same by iterating the chapter's equation
    x = b0
    for _ in range(35):
        x = a1 * x - s
    assert math.isclose(x, b35)
    said("政府每年的基本赤字是 GDP 的 2\\%，即式~\\eqref{eq:budget-dynamics}里 $s_t=-2\\%$。债务率从 60\\% 起步",
         2, 2, 60)
    said("（1）实际利率 1\\%、增长率 3\\%", 1, 1, 3)
    said("（2）利率与增长率对调，30 年后债务率是多少？", 2, 30)
    said("（3）在（2）的情形下，要把债务率稳在 60\\%", 3, 2, 60)
    said(f"（1）$a=1.01/1.03$，{than1(a1)} 1。不动点是 $\\bar b=0.02/(1-a)=103\\%$。", 1, 1.01, 1.03, 1, 0.02, 1, 100 * bbar1)
    said(f"半衰期是 $\\ln2/\\ln(1.03/1.01)=35.3$ 年，35 年后债务率约是 81\\%，差不多走完{share((b35 - b0) / (bbar1 - b0))}的路。",
         2, 1.03, 1.01, half, 35, 100 * b35)
    assert 0.45 < (b35 - b0) / (bbar1 - b0) < 0.55 and int(half) == 35
    said(f"（2）$a=1.03/1.01$，{than1(a2)} 1，不动点是 $-101\\%$，不稳定。", 2, 1.03, 1.01, 1, 100 * bbar2)
    said("30 年后约是 189\\%", 30, 100 * b30)
    said("（3）按式~\\eqref{eq:budget-dynamics}的第二式，$s^{*}=(0.03-0.01)/1.01\\times60\\%=1.19\\%$。", 3,
         0.03, 0.01, 1.01, 60, 100 * sstar)
    assert "s^{*}=\\frac{r-g}{1+g}\\,b" in eq("eq:budget-dynamics")[1].split("\\qquad")[1]
    said("从 2\\% 的赤字变成 1.19\\% 的盈余，要收紧 3.19 个百分点。", 2, 100 * sstar, 100 * (sstar - s))
    print("ok 2 difference equations")


def crra(sigma: float, W: float = 100.0, r: float = 0.05, delta: float = 0.01) -> tuple[float, float]:
    """The two-period problem solved numerically (SciPy), not from the Euler equation."""
    u = (lambda c: math.log(c)) if sigma == 1 else (lambda c: c ** (1 - sigma) / (1 - sigma))
    res = minimize_scalar(lambda c1: -(u(c1) + u((W - c1) * (1 + r)) / (1 + delta)), bounds=(1, W - 1),
                          method="bounded", options={"xatol": 1e-10})
    c1 = res.x
    return c1, (W - c1) * (1 + r)


def euler():
    assert KEYEQ("eq:math-euler") == ("\\max_{c_1,c_2}\\ u(c_1)+\\frac{u(c_2)}{1+\\delta}\\quad\\text{使得}\\quad "
                                      "c_1+\\frac{c_2}{1+r}=W\\qquad\\Longrightarrow\\qquad u'(c_1)=\\frac{1+r}{1+\\delta}"
                                      "\\,u'(c_2) .")
    said("\\frac{u(c_2)}{1+\\delta}\\quad", 1)
    said("\\quad c_1+\\frac{c_2}{1+r}=W", 1)
    said("u'(c_1)=\\frac{1+r}{1+\\delta}\\,u'(c_2)", 1, 1)
    # the chapters
    n, b = eq("eq:consumption-euler")
    assert n == 39 and b == "E_t\\,u'(c_{t+1})=\\frac{1+\\delta}{1+r}\\,u'(c_t)."
    assert first_chapter("欧拉方程") == 39
    say(f"正文最早用到它，是\\chref{{{label_of(first_chapter('欧拉方程'))}}}的式~\\eqref{{eq:consumption-euler}}，那里明天的边际效用取期望，"
        "等于今天的乘以 $(1+\\delta)/(1+r)$。")
    COVERED.append("$(1+\\delta)/(1+r)$")
    n, b = eq("eq:rbc-foc")
    assert n == 53 and "\\beta\\,E_t\\bigl[u_1(c_{t+1},1-l_{t+1})\\,(1+r_{t+1}-\\delta)\\bigr]" in b
    tell(53, "回报 $1+r-\\delta$ 由资本的边际产品决定，$\\delta$ 是折旧率，时间偏好由 $\\beta$ 表示",
         "\\chref{ch:rbc}的式~\\eqref{eq:rbc-foc}里，", "。")
    n, b = eq("eq:budget-ricardo")
    assert n == 50 and b.startswith("c_1+\\frac{c_2}{1+r}=y_1+\\frac{y_2}{1+r}-\\Bigl(G_1+\\frac{G_2}{1+r}\\Bigr)")
    tell(56, "$g=\\dot C/C=(r-\\rho)/\\sigma$", "\\chref{ch:endogenous}的 ", " 是它在连续时间里的样子")
    assert "它就是\\chref{ch:consumption}的欧拉方程在连续时间里的样子" in chapters()[56]
    told(55, "$\\sigma$ 就是跨期替代弹性\\cite{cgg1999}")
    said("明天多得 $1+r$ 单位", 1)
    said("常用的效用函数是 $u(c)=c^{1-\\sigma}/(1-\\sigma)$，$\\sigma=1$ 时就是 $\\ln c$", 1, 1)
    said("$c_2/c_1=[(1+r)/(1+\\delta)]^{1/\\sigma}$", 1, 1)
    said("$(r-\\delta)/\\sigma$（本书的推导）。$1/\\sigma$ 叫", 1)
    said("与这里的 $\\sigma$ 互为倒数")
    said("u(c_1)+u(c_2)/(1+\\delta)+\\mu\\,[W-c_1-c_2/(1+r)]$", 1, 1)
    said("$u'(c_2)/(1+\\delta)=\\mu/(1+r)$", 1, 1)
    # the example, solved two ways
    W, r, d = 100.0, 0.05, 0.01
    for sigma in (2.0, 1.0):
        ratio = ((1 + r) / (1 + d)) ** (1 / sigma)
        c1 = W / (1 + ratio / (1 + r))
        n1, n2 = crra(sigma)
        assert abs(n1 - c1) < 1e-5 and abs(n2 - ratio * c1) < 1e-5, sigma
    r2 = (1.05 / 1.01) ** 0.5
    c1a = 100 / (1 + r2 / 1.05)
    r1 = 1.05 / 1.01
    c1b = 100 / (1 + r1 / 1.05)
    said("$W=100$，$r=5\\%$，$\\delta=1\\%$（教学假设）。（1）$\\sigma=2$ 时", W, 5, 1, 1, 2)
    said("（2）对数效用（$\\sigma=1$）呢？", 2, 1)
    said("（1）$c_2/c_1=(1.05/1.01)^{1/2}=1.0196$，增长约 2\\%，与 $(r-\\delta)/\\sigma$ 相近。", 1, 1.05, 1.01, r2,
         100 * (r2 - 1))
    assert abs((r2 - 1) - (0.05 - 0.01) / 2) < 0.001
    said("代入约束，$c_1=100/(1+1.0196/1.05)=50.73$，$c_2=51.73$。", 100, 1, r2, 1.05, c1a, c1a * r2)
    said("（2）$c_2/c_1=1.05/1.01=1.0396$，$c_1=50.25$，$c_2=52.24$。", 2, 1.05, 1.01, r1, c1b, c1b * r1)
    say(f"替代弹性越大，消费越往{rise(c1a - c1b, '后', '前')}挪。")
    print("ok 3 the Euler equation")


def loglin():
    assert KEYEQ("eq:math-loglin") == ("\\begin{gathered} \\hat x_t=\\ln\\frac{X_t}{\\bar X}\\approx\\frac{X_t-\\bar X}"
                                       "{\\bar X},\\qquad Z=X^{a}Y^{b}\\ \\Rightarrow\\ \\hat z_t=a\\,\\hat x_t+b\\,\\hat y_t,"
                                       "\\\\ Z=X+Y\\ \\Rightarrow\\ \\hat z_t\\approx\\frac{\\bar X}{\\bar Z}\\,\\hat x_t+"
                                       "\\frac{\\bar Y}{\\bar Z}\\,\\hat y_t . \\end{gathered}")
    # products and powers are exact in logs
    X, Y, Xb, Yb, a, b = 1.3, 0.8, 1.0, 1.1, 0.3, 0.7
    assert math.isclose(math.log((X ** a * Y ** b) / (Xb ** a * Yb ** b)), a * math.log(X / Xb) + b * math.log(Y / Yb))
    say("乘积与幂取对数以后是精确的；和要按稳态时的比重加权，这一步才是近似（本书的推导）。")
    # the Euler equation in logs, around β(1+r̄) = 1: exact log change is ln β + ln(1+r), approx r - r̄
    beta = 1 / 1.01
    for rr in (0.012, 0.008):
        exact = math.log(beta * (1 + rr))
        assert abs(exact - (rr - 0.01)) < 1e-4
    said("它的多期形式是 $C_{t+1}/C_t=\\beta(1+r_{t+1})$，稳态时 $\\beta(1+\\bar r)=1$", 1, 1, 1)
    said("用 $\\ln(1+r)\\approx r$", 1)
    said("得 $\\hat y_t=\\E_t\\hat y_{t+1}-(i_t-\\E_t\\pi_{t+1}-\\bar r)/\\sigma$")
    n, b = eq("eq:consensus-is")
    assert n == 55 and "y_t&=-\\sigma\\,[\\,i_t-\\E_t\\pi_{t+1}\\,]+\\E_t y_{t+1}+d_t" in b
    said("只是那里的 $\\sigma$ 是这里的 $1/\\sigma$", 1)
    # the chapters
    assert first_chapter("线性化") == 40
    assert "在稳态附近把式~\\eqref{eq:solow-accumulation}线性化" in chapters()[40]
    say(f"正文第一次线性化，是\\chref{{{label_of(first_chapter('线性化'))}}}的式~\\eqref{{eq:solow-speed}}。")
    tell(53, "模型按变量的对数写出，解出的是对数偏离稳态的线性规则", "\\chref{ch:rbc}讲过，", "。")
    told(54, "各变量都取对数\\cite{king2000}")
    say("\\chref{ch:newkeynesian}的 King 的设定也是各变量都取对数\\cite{king2000}。")
    tell(55, "式~\\eqref{eq:consensus-is}由家庭储蓄决策的消费欧拉方程对数线性化而来\\cite{cgg1999}", "\\chref{ch:consensus}讲过，")
    n, b = eq("eq:zlb-model")
    assert n == 66 and "i_t\\ge 0" in b
    said("\\chref{ch:zlb}的模型把下限写成单独的约束 $i_t\\ge 0$。", 0)
    # the example
    cy, iy = 0.75, 0.25
    ap1 = cy * math.log(1.1) + iy * math.log(1.2)
    ex1 = math.log(cy * 1.1 + iy * 1.2)
    ap2 = cy * math.log(1.01) + iy * math.log(1.02)
    ex2 = math.log(cy * 1.01 + iy * 1.02)
    ratio = (ex1 - ap1) / (ex2 - ap2)
    said("稳态时消费占产出的 75\\%，投资占 25\\%", 100 * cy, 100 * iy)
    said("（1）消费比稳态高 10\\%，投资高 20\\%", 1, 10, 20)
    said("（2）偏离都小十倍，消费高 1\\%、投资高 2\\% 呢？", 2, 1, 2)
    said("（1）近似是 $0.75\\ln1.1+0.25\\ln1.2=0.1171$。", 1, cy, 1.1, iy, 1.2, ap1)
    said("精确是 $\\ln(0.75\\times1.1+0.25\\times1.2)=\\ln1.125=0.1178$。", cy, 1.1, iy, 1.2, cy * 1.1 + iy * 1.2, ex1)
    said("（2）近似是 0.012413，精确是 0.012423。", 2, ap2, ex2)
    said("偏离小了十倍，误差小了约 80 倍", ratio, slack=1.0)
    print(f"ok 4 log-linearization (the errors fall {ratio:.1f}-fold)")


# --- the rational-expectations example, solved with linearsolve
VARS = ["v", "pi"]
RHO = 0.5


def re_model(phi: float):
    def equations(fwd, cur, par):
        return np.array([fwd.v - par.rho * cur.v, fwd.pi - par.phi * cur.pi - cur.v])
    m = ls.model(equations=equations, variables=VARS, shock_names=["e_v"], parameters=pd.Series(dict(rho=RHO, phi=phi)),
                 n_states=1, n_exo_states=1)
    m.set_ss(pd.Series(0.0, index=VARS))
    return m


def outside(phi: float) -> int:
    """The generalized eigenvalues of linearsolve's matrices whose modulus is not below 1."""
    m = re_model(phi)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        m.linear_approximation()
    lam = sla.eigvals(m.b, m.a)
    return int(np.sum(~(np.abs(lam) < 1)))


def solve(phi: float):
    """linearsolve's solution, or None where it exits (the stable solution is not unique)."""
    m = re_model(phi)
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            m.approximate_and_solve(log_linear=False)
    except SystemExit as e:
        assert "Invertibility condition violated" in str(e), e
        return None
    return m


def rational():
    assert KEYEQ("eq:math-forward") == ("x_t=a\\,\\E_t x_{t+1}+b\\,z_t\\quad(|a|<1)\\qquad\\Longrightarrow\\qquad "
                                        "x_t=b\\sum_{j=0}^{\\infty}a^{j}\\,\\E_t z_{t+j} .")
    # the forward sum with an AR(1) shock is b z/(1 - aρ), and the guess ψ solves ψ = aψρ + b
    for a, b, rho in ((0.9, 1.0, 0.5), (0.99, 2.0, 0.9)):
        s = b * sum((a * rho) ** j for j in range(5000))
        assert math.isclose(s, b / (1 - a * rho), rel_tol=1e-9)
        psi = b / (1 - a * rho)
        assert math.isclose(psi, a * psi * rho + b)
    said("x_t=a\\,\\E_t x_{t+1}+b\\,z_t\\quad(|a|<1)", 1)
    said("和就是 $x_t=b\\,z_t/(1-a\\rho)$", 1)
    said("（本书的推导）。这一步还要假定")
    # the chapters' present values
    assert first_chapter("现值") == 3
    n, b = eq("eq:prices-bond")
    assert n == 3 and b.startswith("P=\\sum_{t=1}^{T}\\frac{C}{(1+i)^{t}}+\\frac{F}{(1+i)^{T}}")
    n, b = eq("eq:budget-dynamics")
    assert "b_t=\\sum_{j=0}^{\\infty}\\Bigl(\\frac{1+g}{1+r}\\Bigr)^{j+1}s_{t+j}" in b.split("\\qquad")[2]
    say("\\chref{ch:budget}的式~\\eqref{eq:budget-dynamics}的第三式说，债务等于未来基本盈余的现值。")
    n, b = eq("eq:fiscaldominance-valuation")
    assert n == 75 and b == "\\frac{B_{t-1}}{P_t}=\\E_t\\sum_{j=0}^{\\infty}\\beta^{j}s_{t+j} ."
    n, b = eq("eq:assetprices-pv")
    assert n == 82 and "P_t=\\sum_{k=1}^{\\infty}\\frac{\\E_t D_{t+k}}{(1+R)^{k}}" in b
    n, b = eq("eq:assetprices-gordon")
    assert n == 82 and "P_t=\\frac{D_{t+1}}{R-g}" in b
    n, b = eq("eq:merc-gordon")
    assert n == 16 and b == "P=\\frac{d}{r-g} ." and "这叫戈登公式（Gordon formula）" in chapters()[16]
    # Gordon: the present value of dividends growing at g is D/(R-g)
    R_, g_, D1 = 0.06, 0.02, 1.0
    assert math.isclose(sum(D1 * (1 + g_) ** (k - 1) / (1 + R_) ** k for k in range(1, 6000)), D1 / (R_ - g_),
                        rel_tol=1e-9)
    n, b = eq("eq:ratex-psi")
    assert n == 48 and b.startswith("\\psi=") and "(1-\\psi)" in b.split("=", 1)[1]
    said("\\chref{ch:ratex}的式~\\eqref{eq:ratex-psi}里，$\\psi$ 出现在等号两边")
    # Cochrane on Blanchard and Kahn
    has("co_p579", "579")
    has("co_standard", "the standard solution method for the discrete time linear models",
        "introduced by Blanchard and Kahn (1980)")
    has("co_method", "eigenvalue-decompose the matrix A", "solve unstable eigenvalues forward",
        "stable eigenvalues backward")
    has("co_unique", "With as many forward-looking eigenvalues as there are expectational errors")
    has("co_unique2", "we obtain a unique solution")
    year = int(re.search(r"\((\d{4})\)", snapshot()[0].set_index("id").loc["co_standard", "quote"]).group(1))
    said("按 Cochrane，离散时间线性模型的标准解法是 Blanchard 与 Kahn 1980 年提出的", year)
    say("做法是把矩阵 $A$ 按特征值分解，不稳定的特征值向前解，稳定的向后解\\cite{cochrane2023}。",
        "他说，向前看的特征值与预期误差一样多，解就是唯一的\\cite{cochrane2023}。")
    # Chapter 55 and Chapter 75
    assert first_chapter("特征值") == 55
    n, b = eq("eq:consensus-principle")
    assert n == 55 and "\\gamma_\\pi+\\frac{1-\\beta}{\\phi}\\,\\gamma_y>1" in b
    say(f"正文最早数特征值，是在核对\\chref{{{label_of(first_chapter('特征值'))}}}的式~\\eqref{{eq:consensus-principle}}的时候，那是泰勒原则的条件。")
    tell(55, "线性模型的稳定解要唯一，模不小于 1 的广义特征值就要与非前定的变量一样多", "那一章讲过，", "。")
    told(55, "稳定的解不止一个")
    told(55, "只凭预期本身，通胀与产出就可能波动起来")
    told(75, "照 Leeper 的分法，参数空间有四个区域")
    told(75, "区域 III 两家都被动，物价水平不确定")
    told(75, "区域 IV 两家都主动")
    told(75, "结果是两个不稳定的根")
    told(75, "唯一的鞍点路径均衡的一个充分条件，是一个根在单位圆内、一个在单位圆外")
    # one non-predetermined variable: region III (both passive) has no root outside the unit circle, IV has two
    few = lambda unstable: "少" if unstable < 1 else "多"  # noqa: E731
    say("\\chref{ch:fiscaldominance}讲过 Leeper 的四个区域\\cite{leeper1991}。区域 III 两家都被动，物价水平不确定，"
        f"是{few(0)}了的例子；区域 IV 两家都主动，结果是两个不稳定的根，是{few(2)}了的例子（本书的解读）。")
    # Leeper's regions: III has both roots inside the unit circle, IV both outside (Chapter 75's definitions)
    t75 = chapters()[75]
    assert "区域 I 是$|\\alpha\\beta|>1$且$|\\beta^{-1}-\\gamma|<1$" in t75
    assert "区域 II 反过来，$|\\alpha\\beta|<1$且$|\\beta^{-1}-\\gamma|>1$" in t75
    said("本书用的 linearsolve 按 Klein（2000）的方法求解", 2000)
    src = Path(ls.__file__).read_text(encoding="utf-8")
    assert dist_version("linearsolve") == "3.6.3"
    assert "Verify that there are exactly n_states stable (inside the unit circle) eigenvalues" in src
    assert "based on Klein (2000)" in src
    # the example
    m = solve(1.5)
    psi = -1 / (1.5 - RHO)
    assert m is not None and m.stab == 0 and math.isclose(m.f[0, 0], psi) and math.isclose(m.p[0, 0], RHO)
    assert outside(1.5) == 1 and outside(0.8) == 0 and solve(0.8) is None
    assert sorted(np.round(np.abs(sla.eigvals(*_ab(1.5))), 9)) == [0.5, 1.5]
    said("规则的冲击 $v_{t+1}=0.5\\,v_t+\\varepsilon_{t+1}$（教学模型）", RHO)
    said("$\\E_t\\pi_{t+1}=\\phi\\,\\pi_t+v_t$。（1）$\\phi=1.5$ 时", 1, 1.5)
    said("（2）为什么解是唯一的？（3）$\\phi=0.8$ 呢？", 2, 3, 0.8)
    said("（1）设 $\\pi_t=\\psi v_t$，代入得 $0.5\\,\\psi=1.5\\,\\psi+1$，$\\psi=-1$。", 1, RHO, 1.5, 1, psi)
    said(f"规则的冲击 $v_t$ 每高 1 个百分点，通胀就{rise(psi, '高', '低')} 1 个百分点。", 1, -psi)
    said(f"（2）$\\pi$ 是非前定变量，方程的特征值是 1.5，{circle(1.5)}，一个对一个。", 2, 1.5)
    said("只要 $\\E_t w_{t+1}=1.5\\,w_t$", 1.5)
    said("所以稳定的解只有（1）这一个。", 1)
    said(f"（3）特征值 0.8 {circle(0.8)}，模不小于 1 的一个也没有。", 3, 0.8, 1)
    said("$w_{t+1}=0.8\\,w_t+\\eta_{t+1}$", 0.8)
    said("\\chref{ch:consensus}的泰勒原则就是 $\\phi>1$。", 1)
    said("模不小于 1 的广义特征值", 1)
    print("ok 5 rational expectations (linearsolve: unique at φ = 1.5, refused at φ = 0.8)")


def _ab(phi: float):
    m = re_model(phi)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        m.linear_approximation()
    return m.b, m.a


# --- the VAR example, with statsmodels
A1 = np.array([[0.8, -0.2], [0.4, 0.6]])
SIGMA = np.array([[1.0, 0.2], [0.2, 0.25]])


def irf(rate_first: bool, h: int = 6) -> np.ndarray:
    """The responses of (y, i) to a rate shock that raises i by 1 on impact, for 0..h periods."""
    if rate_first:
        P = np.array([[0, 1], [1, 0]])
        o = VARProcess(np.array([P @ A1 @ P]), np.zeros(2), P @ SIGMA @ P).orth_ma_rep(h)
        return o[:, ::-1, 0] / o[0, 0, 0]
    o = VARProcess(np.array([A1]), np.zeros(2), SIGMA).orth_ma_rep(h)
    return o[:, :, 1] / o[0, 1, 1]


def var():
    assert KEYEQ("eq:math-var") == ("X_t=c+A_1X_{t-1}+\\cdots+A_pX_{t-p}+u_t,\\qquad u_t=B\\,\\varepsilon_t,\\qquad "
                                    "\\Psi_h=A_1^{\\,h}B\\quad(p=1) .")
    said("\\Psi_h=A_1^{\\,h}B\\quad(p=1)", 1)
    assert dist_version("statsmodels") == "0.14.5"
    # counting: n(n+1)/2 moments, n² unknowns, n(n-1)/2 restrictions
    for n in range(1, 8):
        assert n * (n + 1) // 2 + n * (n - 1) // 2 == n * n
    said("它有 $n(n+1)/2$ 个不同的元素，$B$ 却有 $n^{2}$ 个，还差 $n(n-1)/2$ 条假定", 1, 2, 1, 2)
    t = tex_text()
    moments = re.search(r"它有 \$([^$]+)\$ 个不同的元素", t).group(1).replace("n(", "n*(")
    missing = re.search(r"还差 \$([^$]+)\$ 条假定", t).group(1).replace("n(", "n*(")
    for n in range(1, 8):
        assert eval(moments, {"n": n}) == n * (n + 1) / 2 and eval(missing, {"n": n}) == n * n - n * (n + 1) / 2  # noqa: S307
    said("$\\varepsilon_t$ 是互不相关、方差为 1 的结构冲击", 1)
    # Ψ_h = A^h B for a VAR(1)
    B = np.linalg.cholesky(SIGMA)
    o = VARProcess(np.array([A1]), np.zeros(2), SIGMA).orth_ma_rep(5)
    for h in range(6):
        assert np.allclose(o[h], np.linalg.matrix_power(A1, h) @ B)
    # the chapters
    assert first_chapter("向量自回归") == 46
    told(46, "时间序列模型与向量自回归也没有更好，远期汇率的预测也不比随机游走强\\cite{meeserogoff1983}")
    say(f"向量自回归最早出现在 Meese 与 Rogoff 对汇率预测的比较里（\\chref{{{label_of(first_chapter('向量自回归'))}}}），它也没有胜过随机游走"
        "\\cite{meeserogoff1983}。")
    tell(80, "Sims 1986 年假定，利率只能滞后地影响私人投资\\cite{sims2011}", "\\chref{ch:evidence}讲过，", "。")
    told(80, "Ramey 说，这种按时间先后排序的假定，不像乍看那样无害\\cite{ramey2016}")
    told(80, "叫\\textbf{脉冲响应}（impulse response）")
    told(47, "他用向量自回归分解制造业增长的波动")
    say("\\chref{ch:oil}讲过，Hutchison 用向量自回归分解制造业增长的波动\\cite{hutchison1990}。")
    told(80, "Sims 1980 年把这样的模型写成向量自回归\\cite{sims2011}")
    # the example
    lam = np.abs(np.linalg.eigvals(A1))
    y_first, i_first = irf(False), irf(True)
    assert np.allclose(y_first[0], [0, 1]) and np.isclose(i_first[0, 1], 1)
    said("$A_1=\\begin{pmatrix}0.8&-0.2\\\\0.4&0.6\\end{pmatrix}$", *A1.ravel())
    said("预测误差的方差是 1 与 0.25，协方差是 0.2", SIGMA[0, 0], SIGMA[1, 1], SIGMA[0, 1])
    said(f"$A_1$ 的特征值的模是 0.75，{than1(lam.max())} 1，这个体系是稳定的。", lam.max(), 1)
    assert np.allclose(lam, lam[0]) and lam[0] < 1
    said("利率冲击使 $i$ 当期升 1 个百分点", 1)
    said(f"（1）$y$ 当期不动。下一期产出缺口{rise(y_first[1, 0])} 0.2，第二期与第三期{rise(y_first[2, 0])} 0.28，以后逐渐回到零。", 1,
         y_first[1, 0], y_first[2, 0])
    assert np.isclose(y_first[2, 0], y_first[3, 0]) and y_first[1:, 0].max() < 0
    assert abs(VARProcess(np.array([A1]), np.zeros(2), SIGMA).orth_ma_rep(60)[60, 0, 1]) < 1e-6   # 逐渐回到零
    said(f"当期 $y$ {rise(i_first[0, 0])} $0.2/0.25=0.8$", SIGMA[0, 1], SIGMA[1, 1], i_first[0, 0])
    turn = int(np.argmax(i_first[:, 0] < 0))
    said(f"下一期仍{rise(i_first[1, 0], '高', '低')} 0.44，第二期{rise(i_first[2, 0], '高', '低')} 0.17，"
         f"第{CN[turn]}期才转为负。", i_first[1, 0], i_first[2, 0])
    assert i_first[1, 0] > 0 and i_first[2, 0] > 0 and i_first[3, 0] < 0
    assert y_first[1, 0] < 0 < i_first[1, 0]                                         # 连方向都变了
    print("ok 6 vector autoregressions (statsmodels)")


# ---------------------------------------------------------------------------------------------------
# 5. Words, pointers, labels, the bibliography
WORDS = {"六样": 6, "十倍": 10}


def wordnums():
    assert len(SECTIONS) == WORDS["六样"]
    assert math.isclose(0.10 / 0.01, WORDS["十倍"])                    # 10% → 1%, 20% → 2%
    say("偏离都小十倍", "偏离小了十倍")
    print("ok number words")


TERMS = [("不动点", "fixed point"), ("拉格朗日乘子", "Lagrange multiplier"), ("欧拉方程", "Euler equation"),
         ("跨期替代弹性", "elasticity of intertemporal substitution"), ("对数线性化", "log-linearization"),
         ("待定系数法", "method of undetermined coefficients"), ("前定变量", "predetermined variable"),
         ("非前定变量", "non-predetermined variable"), ("向量自回归", "vector autoregression，VAR")]


def terms():
    t = body()
    for zh, en in TERMS:
        bold = f"\\textbf{{{zh}}}（{en}）"
        assert t.count(bold) == 1, zh
        first = t.index(zh)
        assert first == t.index(bold) + len("\\textbf{"), (zh, t[max(0, first - 20):first + 10])
    assert len(re.findall(r"\\textbf\{", t)) == len(TERMS)
    print(f"ok {len(TERMS)} terms in bold at their first use")


POINTER = re.compile(r"\\chref\{(ch:[a-z0-9]+)\}")


def pointers():
    """\\chref{..} is followed by 的 or 讲过, or stands in brackets; an equation named in a sentence with chapters is
    one of theirs."""
    t = tex_text()
    for m in POINTER.finditer(t):
        after, before = t[m.end():m.end() + 2], t[max(0, m.start() - 1):m.start()]
        ok = after.startswith("的") or after == "讲过" or (before in "（、" and after[:1] in "）、")
        assert ok, t[m.start() - 10:m.end() + 6]
        assert m.group(1) in chapter_label(), m.group(1)
    own = set(re.findall(r"\\label\{([^}]+)\}", t))
    for s in re.split(r"(?<=[。？])", t):
        chs = {chapter_label()[c] for c in POINTER.findall(s)}
        for e in re.findall(r"\\eqref\{([^}]+)\}", s):
            if e in own:
                continue
            n, _ = eq(e)
            assert n in chs or e == "eq:budget-dynamics", (e, s[:60])
    # eq:budget-dynamics in the debt example stands without its chapter, named in the section before
    assert "\\chref{ch:budget}的式~\\eqref{eq:budget-dynamics}里" in t
    for e in re.findall(r"\\(?:sec|ex)ref\{([^}]+)\}", t):
        assert e in own, e
    print("ok pointers")


def labels():
    t = tex_text()
    labs = re.findall(r"\\label\{([^}]+)\}", t)
    assert len(labs) == len(set(labs)) == 1 + 6 + 6 + 6, labs
    assert all(re.fullmatch(r"(app:math|sec:math-[a-z]+|eq:math-[a-z]+|ex:math-[a-z]+)", lab) for lab in labs)
    whole = "\n".join(chapters().values())
    for lab in labs:
        assert f"\\label{{{lab}}}" not in whole, lab
    assert "“" not in t and "”" not in t                          # nothing is quoted word for word
    print("ok labels; nothing quoted")


def bib():
    text = BIB.read_text(encoding="utf-8")
    items = {m.group(1): m.group(2) for m in re.finditer(r"\\bibitem\{([^}]+)\}(.*)", text)}
    start = text.index("% ---- 附录 A")
    block = text[start:text.index("\\end{thebibliography}")]
    assert re.findall(r"\\bibitem\{([^}]+)\}", block) == ["blanchardkahn1980"]
    m = snapshot()[1]
    unesc = lambda s: re.sub(r"\\([$%&_#~])", r"\1", s)  # noqa: E731
    es, co = m["sources"]["es_bk80_appA"], m["sources"]["cochrane23_75"]
    bk = items["blanchardkahn1980"]
    assert es["url"] in unesc(bk) and es["sha256"] in bk and "正文本书没有取得" in bk
    has("es_title", "The Solution of Linear Difference Models under Rational Expectations")
    has("es_issue", "1980", "Volume 48", "Issue 5")
    has("es_pages", "1305-1312")
    has("es_authors", "Charles M. Kahn", "Olivier Jean Blanchard")
    assert "\\emph{Econometrica}, 1980, 48(5): 1305--1312" in bk and "Kahn、Blanchard 的次序" in bk
    c = items["cochrane2023"]
    assert co["url"] in unesc(c) and co["sha256"] in c
    assert "附录 A 另用第 579 页（PDF 第 255 页）" in c
    assert "附录 A 另用同一版的 \\texttt{tsa.vector\\_ar.var\\_model.VARProcess}" in items["statsmodels"]
    assert "0.14.5" in items["statsmodels"] and "linearsolve 3.6.3" in items["linearsolve"]
    assert "附录 A 用同一版求解一个两变量的教学模型" in items["linearsolve"]
    cited = {k.strip() for cc in re.findall(r"\\cite\{([^}]+)\}", tex_text()) for k in cc.split(",")}
    assert cited <= set(items), sorted(cited - set(items))
    assert cited == {"promer1990", "cgg1999", "king2000", "cochrane2023", "blanchardkahn1980", "leeper1991",
                     "linearsolve", "klein2000", "sims2011", "ramey2016", "hutchison1990", "meeserogoff1983"}, cited
    print("ok bibliography")


def main() -> None:
    intro()
    logs()
    difference()
    euler()
    loglin()
    rational()
    var()
    enumerators()
    wordnums()
    terms()
    pointers()
    labels()
    bib()
    df, _ = snapshot()
    anchors(TEX, df["id"], Path(__file__))
    coverage()
    arithmetic()
    print("Appendix A: all checks passed")


if __name__ == "__main__":
    main()
