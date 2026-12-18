"""Check Appendix C (对照与案例索引, zh/app_index.tex): what its introduction says about the boxes holds for every box.

    python3 checks/check_appC.py

The lists themselves are collected by LaTeX (\\listofcomparisons, \\listofcases) from the chapters. This script checks
that the indexed boxes stand only in the chapters; that every comparison box sets two things side by side row by row
(at least two \\cmprow) and ends with its one-line summary (exactly one \\cmpsum, the last row); that every case box is
titled 地点 · 年代 · 主题 with a year, an ascending span of years, a century or a regnal year in the middle and no
number in the place; and the words of the introduction.

Set APPC_TEX to a scratch copy of zh/app_index.tex to run the checks on it (mutation tests).
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT  # noqa: E402

TEX = Path(os.environ.get("APPC_TEX", ROOT / "zh" / "app_index.tex"))
# a year (three or four digits, 年 optional), an ascending span of such years, a year of the first centuries with 公元 or
# 公元前, a century, a regnal year, or 年代不详 (Chapter 10's undated letter)
YEARS = re.compile(r"(?P<a>\d{3,4})(?:—(?P<b>\d{3,4}))?(?: 年)?|公元前 \d{1,4} 年|公元 \d{1,3} 年|\d{1,2} 世纪中期"
                   r"|年代不详|拉美西斯三世第 \d{1,2} 年")
INTRO = ("本书的对照框与案例框，按出现的顺序列在下面，条目由排版程序从各章收集",
         "对照框把两个容易混淆的概念、制度或经验并排，逐行比较，框末用一句话总结",
         "复习时可以挑出一对，回到原处重读两栏，再试着用自己的话说出那一句话",
         "案例框的题目写着地点、年代与主题，可以按地区和时代挑出几个，比较不同制度下同一个问题的答案")


def uncommented(s: str) -> str:
    return "\n".join(l for l in s.splitlines() if not l.lstrip().startswith("%"))


def after_group(s: str, k: int) -> int:
    """The index just after the brace group that opens at or after k."""
    i, depth = s.index("{", k), 0
    for j in range(i, len(s)):
        depth += {"{": 1, "}": -1}.get(s[j], 0)
        if depth == 0:
            return j + 1
    raise AssertionError("unbalanced braces")


def main() -> None:
    t = TEX.read_text(encoding="utf-8")
    body = uncommented(t)
    for w in INTRO:
        assert w in body, w
    # the introduction is these four sentences and nothing else
    intro = body[body.index("\\label{nav:compare}") + len("\\label{nav:compare}"):body.index("\\section*{对照}")]
    assert re.sub(r"\s", "", intro) == "。".join(INTRO) + "。", intro
    assert "“" not in t and "”" not in t
    for bad in ("报告说", "论文说", "网页说", "数据显示", "公告说"):
        assert bad not in t, bad
    assert "\\section*{对照}\n\\begingroup\\small\n\\listofcomparisons" in body
    assert "\\section*{案例}\n\\begingroup\\small\n\\listofcases" in body
    # the indexed boxes stand only in the chapters (the front matter uses the unindexed compare*)
    for f in sorted((ROOT / "zh").glob("*.tex")):
        if not re.match(r"ch\d+_", f.name):
            s = f.read_text(encoding="utf-8")
            assert not re.search(r"\\begin\{(?:compare|case)\}", s), f.name
    n_cmp = n_case = 0
    for f in sorted((ROOT / "zh").glob("ch*.tex")):
        s = uncommented(f.read_text(encoding="utf-8"))
        for m in re.finditer(r"\\begin\{compare\}(.*?)\\end\{compare\}", s, re.S):
            n_cmp += 1
            b = m.group(1)
            assert b.count("\\cmprow") >= 2, (f.name, b[:60])
            assert b.count("\\cmpsum") == 1, (f.name, b[:60])
            assert not b[after_group(b, b.index("\\cmpsum")):].strip(), (f.name, "the summary is not the last row", b[:60])
        for m in re.finditer(r"\\begin\{case\}\{([^}]*)\}", s):
            n_case += 1
            parts = m.group(1).split(" · ")
            assert len(parts) == 3 and all(p.strip() == p and p for p in parts), (f.name, m.group(1))
            y = YEARS.fullmatch(parts[1])
            assert y, (f.name, parts[1])
            if y.group("b"):
                assert int(y.group("a")) < int(y.group("b")), (f.name, parts[1])
            assert not re.search(r"\d", parts[0]), (f.name, parts[0])
    assert n_cmp and n_case
    print(f"ok {n_cmp} comparison boxes, each with its rows and its one-line summary last; "
          f"{n_case} case boxes titled 地点 · 年代 · 主题")
    print("Appendix C: all checks passed")


if __name__ == "__main__":
    main()
