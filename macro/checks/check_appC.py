"""Check Appendix C (对照与案例索引, zh/app_index.tex): what its introduction says about the boxes holds for every box.

    python3 checks/check_appC.py

The lists themselves are collected by LaTeX (\\listofcomparisons, \\listofcases) from the chapters. This script checks
that every comparison box of the chapters has its one-line summary (\\cmpsum), that every case box is titled
地点 · 年代 · 主题 with a year or a span of years in the middle, and the words of the introduction.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT  # noqa: E402

TEX = ROOT / "zh" / "app_index.tex"
# a year, a span of years, a century, a regnal year, or 年代不详 (Chapter 10's undated letter)
YEARS = re.compile(r"(?:公元前 |公元 )?\d{1,4}(?:—\d{1,4})?(?: 年| 世纪中期)?|年代不详|拉美西斯三世第 \d+ 年")


def main() -> None:
    t = TEX.read_text(encoding="utf-8")
    for w in ("本书的对照框与案例框，按出现的顺序列在下面，条目由排版程序从各章收集",
              "对照框把两个容易混淆的概念、制度或经验并排，逐行比较，框末用一句话总结",
              "案例框的题目写着地点、年代与主题"):
        assert w in t, w
    assert "“" not in t and "”" not in t
    assert "\\listofcomparisons" in t and "\\listofcases" in t
    n_cmp = n_case = 0
    for f in sorted((ROOT / "zh").glob("ch*.tex")):
        s = f.read_text(encoding="utf-8")
        for m in re.finditer(r"\\begin\{compare\}(.*?)\\end\{compare\}", s, re.S):
            n_cmp += 1
            assert "\\cmpsum" in m.group(1), (f.name, m.group(1)[:60])
        for m in re.finditer(r"\\begin\{case\}\{([^}]*)\}", s):
            n_case += 1
            parts = m.group(1).split(" · ")
            assert len(parts) == 3 and all(parts), (f.name, m.group(1))
            assert YEARS.fullmatch(parts[1]), (f.name, parts[1])
    print(f"ok {n_cmp} comparison boxes, each with its one-line summary; {n_case} case boxes titled 地点 · 年代 · 主题")
    print("Appendix C: all checks passed")


if __name__ == "__main__":
    main()
