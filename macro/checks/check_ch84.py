"""Chapter 84 (展望：下一场“解释不了的危机”会从哪里来): every number and every quotation in zh/ch84_outlook.tex.

    python3 checks/check_ch84.py

Inputs:
  outlook84_facts  quotations of the chapter's sources with their page: Bernanke's testimony of 28 March 2007; Borio
                   and Drehmann (BIS Quarterly Review, March 2009); Rose and Spiegel (FRBSF Working Paper 2009-17);
                   Haldane and Turrell (Bank of England Staff Working Paper 696, 2017); Giannone, Reichlin and Small
                   (FEDS 2005-42); Maliar, Maliar and Winant (JME 2021); the NGFS's overview of Phase V, its scenarios
                   portal and its Phase V page with the notice to users; Kotz, Levermann and Wenz (Nature 2024), their
                   retraction note and the two Matters Arising. data/fetch/outlook84.py fetches the documents and
                   checks each quotation (a PDF's on its page)
  PENDING          rows of outlook84_facts the review of 2026-12-18 needs and the snapshot does not hold yet (the
                   editor moves them into the snapshot); they are read like the snapshot's rows
  outlook84_wpp    the United Nations' World Population Prospects 2024: China, India and Sub-Saharan Africa, the
                   population and the total fertility rate of the medium variant and of the other variants
  zh/...           the statements of other chapters that this chapter repeats (told(), EVENTS); the chapters that
                   point here (POINTERS)

This script

1. reads the numbers of every row of outlook84_facts from its quotation by the rules of READINGS (or every figure)
   and compares them with the value column;
2. checks that the text quotes nothing word for word (no “…” outside the chapter's title);
3. checks each number of the text with said(): the phrase is in the text and each number is the value of a row, a
   number of the data snapshot, a number another chapter prints or a result of the book's arithmetic; every Arabic
   number of the text must lie in a phrase said() read (coverage()); every chain a = b of plain arithmetic in the
   text's math holds (arithmetic());
4. checks the United Nations' variants (the medium against the median, the high and low variants' fertility, the
   widths of the intervals, the peaks), the debt example, the counts of the NGFS's scenarios, the data of the figure
   (figsrc/fig_ch84.py imports it from here), the life dates, what other chapters tell and the bibliography block;
5. lists the rows no "% 据:" anchor of the text names (common.anchors).

The chapter estimates nothing: the differences, widths and peaks are taken with pandas from the published series;
the debt example iterates Chapter 50's equation.

Set CH84_TEX to a scratch copy of the chapter to run the checks on it (mutation tests).
"""
from __future__ import annotations
import datetime as dt
import os
import re
import unicodedata
from fractions import Fraction
from functools import lru_cache
from pathlib import Path

import pandas as pd

from common import ROOT, anchors, load_snapshot, quoted

TEX = Path(os.environ.get("CH84_TEX", ROOT / "zh" / "ch84_outlook.tex"))   # a scratch copy for mutation tests
GUIDE = "站在 2026 年，我们已经能看到哪些裂缝？什么样的证据会告诉我们哪条裂缝真的在扩大？"   # Chapter 83's last words
TITLE = "\\chapter{展望：下一场“解释不了的危机”会从哪里来}\\label{ch:outlook}"
LAST = "伯南克 2007 年说，影响看来很可能被控制住。下一次听到这样的话，可以先问一句：说话的人看的是哪几个数，什么样的数会让他改口？"
FETCH = "data/fetch/outlook84.py"
SNAP, WPP = "outlook84_facts", "outlook84_wpp"
RETRIEVED = "2026-12-18"
# the numbers some quotations write in words
WORDS = {"one": 1, "two": 2, "three": 3, "sixty": 60}
SSA, CHN, IND = "Sub-Saharan Africa", "China", "India"
YI = 1e5                                    # thousands per 亿
EDITION = 2024                              # World Population Prospects 2024 (asserted in wpp())


# ---------------------------------------------------------------------------------------------------
# Loaders
def num(s: str) -> float:
    """A number of the value column: '7', '-2.0', '03' or a number in words ('three')."""
    if s in WORDS:
        return float(WORDS[s])
    return float(Fraction(s)) if "/" in s else float(s)


# Rows the review of 2026-12-18 needs and the snapshot does not hold yet. Each quotation was copied from the cached
# document and found on the PDF page its juan gives (pdftotext with and without -layout, normalized as
# data/fetch/verify_web_quotes.py does) or on the web page; the reviewer could not edit the snapshot. The editor moves
# them into outlook84_facts.csv (dynasty 世界, the year of the document), runs data/fetch/outlook84.py, brings the
# bibliography's page lists up to date (page_list() then sees them: Borio and Drehmann p. 43, Rose and Spiegel p. 2),
# empties this table and sets N_QUOTED to 48 (bd_twenty has values). A row that is in both stops the check (the ids
# must be unique).
PENDING: dict[str, dict[str, str]] = {}


@lru_cache(maxsize=None)
def _snapshot() -> pd.DataFrame:
    """The rows of outlook84_facts as the snapshot holds them."""
    df, m = load_snapshot(SNAP, dtype=str, keep_default_na=False)
    assert m["used_in"] == [84] and m["fetch"] == FETCH and m["retrieved"] == RETRIEVED
    return df.assign(snapshot=SNAP)


@lru_cache(maxsize=None)
def _rows() -> pd.DataFrame:
    """The rows of outlook84_facts and the rows PENDING."""
    df = _snapshot()
    extra = pd.DataFrame([{c: "" for c in df.columns} | {"id": k, "dynasty": "世界", "snapshot": "PENDING"} | r
                          for k, r in PENDING.items()], columns=df.columns)
    out = pd.concat([df, extra], ignore_index=True)
    assert out["id"].is_unique, out["id"][out["id"].duplicated()].tolist()
    return out


def _own() -> pd.DataFrame:
    """The rows the bibliography's page lists follow: the snapshot's."""
    return _snapshot()


@lru_cache(maxsize=None)
def meta() -> dict:
    return load_snapshot(SNAP)[1]


@lru_cache(maxsize=None)
def facts() -> dict[str, list[float]]:
    """id -> the numbers of the value column (several are separated by ';')."""
    return {r.id: [num(x) for x in r.value.split(";")] for r in _rows().itertuples() if r.value}


def years() -> dict[str, int]:
    return {r.id: int(r.year) for r in _rows().itertuples() if r.year.isdigit()}


@lru_cache(maxsize=None)
def quotes() -> dict[str, str]:
    """id -> the quotation, with the line breaks of the source joined."""
    return {r.id: " ".join(r.quote.split()) for r in _rows().itertuples()}


def has(rid: str, *words: str) -> None:
    """Each of the words is in the quotation of row rid."""
    for w in words:
        assert w in quotes()[rid], (rid, w)


# the countries the debate names, in the source's order
COUNTRY = {"Germany": "德国", "the Netherlands": "荷兰", "Switzerland": "瑞士", "Canada": "加拿大", "Finland": "芬兰",
           "Norway": "挪威", "New Zealand": "新西兰"}


def countries(rid: str) -> str:
    """The countries a quotation names, in its order, written '甲、乙与丙'."""
    q = quotes()[rid]
    found = sorted((q.index(en), zh) for en, zh in COUNTRY.items() if en in q)
    names = [zh for _, zh in found]
    return "、".join(names[:-1]) + "与" + names[-1]


def word(rid: str, name: str) -> float:
    """The number the quotation of row rid writes in words."""
    has(rid, name)
    return float(WORDS[name])


def chapter(name: str) -> str:
    """Another chapter's text without its comment lines."""
    t = (ROOT / "zh" / f"{name}.tex").read_text(encoding="utf-8")
    return "\n".join(l for l in t.splitlines() if not l.lstrip().startswith("%"))


def version(key: str) -> str:
    return meta()["sources"][key]["version"]


def told(ch: str, words: str) -> list[float]:
    """The numbers another chapter prints in the words (its own script checks them)."""
    assert words in chapter(ch), (ch, words)
    return [figure(x) for x in AMOUNT.findall(mask(words))]


# ---------------------------------------------------------------------------------------------------
# The United Nations' variants
@lru_cache(maxsize=None)
def wpp() -> pd.DataFrame:
    """location, variant, year, pop (thousands), tfr."""
    df, m = load_snapshot(WPP)
    assert m["used_in"] == [84] and m["fetch"] == FETCH and m["citation"] == "unwpp2024" and m["retrieved"] == RETRIEVED
    assert set(df["location"]) == {CHN, IND, SSA}
    assert set(df["variant"]) == {"Medium", "Median PI", "Lower 80 PI", "Upper 80 PI", "Lower 95 PI", "Upper 95 PI",
                                  "Low", "High", "Constant fertility"}
    assert len(df) == 3 * (78 + 8 * 77)
    assert f"World Population Prospects {EDITION}" in m["title"], m["title"]
    return df


def series(loc: str, variant: str, col: str = "pop") -> pd.Series:
    d = wpp()
    return d[(d["location"] == loc) & (d["variant"] == variant)].set_index("year")[col]


def pop(loc: str, variant: str, y: int) -> float:
    """The population in 亿 (hundreds of millions)."""
    return float(series(loc, variant).loc[y]) / YI


def tfr(loc: str, variant: str, y: int) -> float:
    return float(series(loc, variant, "tfr").loc[y])


@lru_cache(maxsize=None)
def variants() -> dict:
    """The readings of the variants that the text states."""
    out = {}
    for loc in (CHN, IND, SSA):
        med = series(loc, "Medium").loc[2024:]
        out[(loc, "median")] = float((med - series(loc, "Median PI")).abs().max())     # thousands
        for v, sign in (("High", 1), ("Low", -1)):
            d = (series(loc, v, "tfr") - series(loc, "Medium", "tfr").loc[2024:]) * sign
            out[(loc, v)] = (d.loc[2024:2028], d.loc[2029:2033], d.loc[2034:])
    return out


@lru_cache(maxsize=None)
def CONSTANT_YEAR() -> int:
    """The year whose total fertility rate the constant-fertility variant holds: for China and India the one rate of
    the variant is the medium variant's rate of that year (the first of the snapshot's medium series), as the
    snapshot's notes say."""
    found = set()
    for loc in (CHN, IND):
        rates = set(series(loc, "Constant fertility", "tfr"))
        assert len(rates) == 1, loc
        med = series(loc, "Medium", "tfr")
        found |= {int(y) for y, v in med.items() if v == next(iter(rates))}
    assert len(found) == 1, found
    y = found.pop()
    assert y == int(series(CHN, "Medium").index.min())
    assert f"each country's total fertility rate held at its level of {y}" in load_snapshot(WPP)[1]["series"]
    return y


def width(loc: str, y: int = 2100) -> float:
    return pop(loc, "Upper 95 PI", y) - pop(loc, "Lower 95 PI", y)


# ---------------------------------------------------------------------------------------------------
# The debt example: Chapter 50's b_{t+1} = (1+r)/(1+g) b_t - s_t with a primary deficit of 3% (s = -0.03)
B0, DEFICIT, R_ = Fraction(1), Fraction(3, 100), Fraction(4, 100)
GROWTH = (Fraction(5, 100), Fraction(4, 100), Fraction(3, 100))


def debt(g: Fraction, n: int) -> float:
    b = B0
    for _ in range(n):
        b = (1 + R_) / (1 + g) * b + DEFICIT
    return float(b) * 100


def limit(g: Fraction) -> float:
    """The fixed point b = (1+r)/(1+g) b + d, for g > r: d (1+g)/(g-r)."""
    assert g > R_
    return float(DEFICIT * (1 + g) / (g - R_)) * 100


# ---------------------------------------------------------------------------------------------------
# 1. Readings of the quotations
FIGURES = re.compile(r"((?<![\w)%.,])[-−])?(\d[\d,]*(?:\.\d+)?|\.\d+)")


def figure(s: str) -> float:
    """'7,170', '.27', '-0.4', '−0.75' and full-width digits."""
    return float(unicodedata.normalize("NFKC", s).replace(",", "").replace("−", "-"))


HOW = {"num": figure, "word": lambda s: float(WORDS[s])}
# id -> [(phrase, how)], in order. A phrase 'context|word' is searched from the end of the previous match and read from
# `word`.
READINGS: dict[str, list[tuple[str, str]]] = {
    "bd_three": [("the |three", "word")],
    "bd_false": [("|three", "word")],
    "rs_sixty": [("over |sixty", "word")],
    "bd_twenty": [("every |20", "num"), ("between |one", "word"), ("and |three", "word")],
}


@lru_cache(maxsize=None)
def ALL() -> tuple[str, ...]:
    """The rows that read every figure they print: the rows with values and quotations that READINGS does not name."""
    return tuple(r.id for r in _rows().itertuples() if r.value and r.quote and r.id not in READINGS)


def read_rule(rid: str, text: str) -> list[float]:
    got, pos = [], 0
    for phrase, how in READINGS[rid]:
        context, _, word_ = phrase.rpartition("|")
        k = text.find(context + word_, pos)
        assert k >= 0, f"{rid}: {phrase!r} not found (in order)"
        pos = k + len(context + word_)
        got.append(HOW[how](word_))
    return got


def read_text(rid: str, text: str) -> list[float]:
    """The numbers of a quotation, by READINGS or ALL, or none."""
    if rid in READINGS:
        return read_rule(rid, text)
    return [(-1 if sign else 1) * figure(n.rstrip(",")) for sign, n in
            FIGURES.findall(unicodedata.normalize("NFKC", text))]


N_QUOTED = 49 + sum(1 for r in PENDING.values() if r["value"])
# printed page = PDF page + offset
OFFSETS = {"bd09_84": 28, "rs09_84": -2, "ht17_84": -1, "grs05_84": -2, "mmw21_84": 75, "ngfsov_84": 0}
WEB = ("bern07_84", "ngfsportal_84", "ngfsv_84", "kotz24_84", "kotzret_84", "bhh25_84", "schotz25_84")
# the covers and abstract pages that print no page number
UNNUMBERED = {("rs09_84", 1), ("rs09_84", 2), ("ht17_84", 1), ("grs05_84", 1), ("grs05_84", 2), ("ngfsov_84", 1)}
# rows without values whose quotations print figures that are not numbers of the story (none are read)
NO_VALUES: tuple[str, ...] = ()


def check_readings(df: pd.DataFrame) -> None:
    src = meta()["sources"]
    n = 0
    bad_rows = []
    for r in df.itertuples():
        assert "@" not in r.quote + r.note, f"{r.id}: an e-mail address"
        assert r.quote, f"{r.id}: no quotation"
        for bad in ("We thank", "wish to thank", "would like to thank", "thank the", "grateful", "Tel.", "Fax", "Phone",
                    "Acknowledg", "ACKNOWLEDG", "Contact", "CONTACT", "email", "e-mail", "Email", "Department of Econ",
                    "Correspondence", "Reprint", "reprint", "Corresponding", "Twitter", "dedicated to the memory",
                    "Dedicat", "Avenue", "Boulevard", "Street", "born in", "Born in", "homepage", "University",
                    "NBER", "research assistance", "Prepared for", "Received", "Accepted", "Affiliation", "Author"):
            assert bad not in r.quote, (r.id, bad)                       # no contact, affiliation or thanks line
        vals = [num(x) for x in r.value.split(";")] if r.value else []
        got = read_text(r.id, " ".join(r.quote.split())) if (r.id in READINGS or r.id in ALL()) else []
        n += bool(vals)
        if [round(g, 6) for g in got] != [round(v, 6) for v in vals]:
            bad_rows.append(f"{r.id}: read {got}, value column {vals}")
        if not vals:                                                    # a row without values prints no figure
            if FIGURES.findall(unicodedata.normalize("NFKC", " ".join(r.quote.split()))) and r.id not in NO_VALUES:
                bad_rows.append(f"{r.id}: prints {FIGURES.findall(r.quote)} but has no values")
    for b in bad_rows:
        print("   ", b)
    assert not bad_rows, f"{len(bad_rows)} rows read otherwise"
    quoted("rows with values, each read from its quotation", n, N_QUOTED)
    assert set(READINGS) <= set(df["id"]) and set(NO_VALUES) <= set(df["id"])
    assert set(src) == set(df["file"]), sorted(set(src) ^ set(df["file"]))
    assert set(OFFSETS) | set(WEB) == set(src)
    assert all(s.get("user_agent") == "curl/8.5.0" for s in src.values())
    assert all(s["retrieved"] == RETRIEVED for s in src.values())
    for r in df.itertuples():
        fmt = src[r.file]["format"]
        if r.file in WEB:
            assert r.juan == "web page" and fmt == "html", (r.id, r.juan)
            continue
        assert fmt == "pdf", r.id
        u = re.fullmatch(r"unnumbered \(PDF p\. (\d+)\)", r.juan)
        if u:
            assert (r.file, int(u.group(1))) in UNNUMBERED, (r.id, r.juan)
            continue
        g = re.fullmatch(r"p\. (-?\d+) \(PDF p\. (\d+)\)", r.juan)
        assert g, (r.id, r.juan)
        printed, pdf = int(g.group(1)), int(g.group(2))
        assert printed == pdf + OFFSETS[r.file], (r.id, r.juan)
    # the versions
    for key, words in (("bern07_84", "March 28, 2007"), ("bern07_84", "Joint Economic Committee"),
                       ("bd09_84", "BIS Quarterly Review, March 2009, pp. 29-46"), ("bd09_84", "printed page = PDF page + 28"),
                       ("rs09_84", "Working Paper 2009-17, July 2009"), ("rs09_84", "printed page = PDF page - 2"),
                       ("ht17_84", "Staff Working Paper No. 696, November 2017"), ("ht17_84", "PDF page - 1"),
                       ("grs05_84", "Finance and Economics Discussion Series 2005-42"), ("grs05_84", "PDF page - 2"),
                       ("mmw21_84", "Journal of Monetary Economics 122 (2021), 76-101"), ("mmw21_84", "PDF page + 75"),
                       ("ngfsov_84", "Phase V: High-level overview', November 2024"), ("ngfsv_84", "24th of September 2026"),
                       ("kotz24_84", "Nature 628 (2024), 551-557"), ("kotz24_84", "retracted 3 December 2025"),
                       ("kotz24_84", "Creative Commons Attribution 4.0"), ("kotzret_84", "Creative Commons Attribution 4.0"),
                       ("kotzret_84", "Nature 648 (2025), 764"), ("bhh25_84", "Nature 644 (2025), E7"),
                       ("schotz25_84", "Nature 644 (2025), E27")):
        assert words in version(key), (key, words)
    print(f"ok {len(df)} rows; {len(READINGS)} read by rules, {len(ALL())} read whole")
    if PENDING:
        print(f"    PENDING ({len(PENDING)} rows the editor is to add to {SNAP}): " + ", ".join(PENDING))


# ---------------------------------------------------------------------------------------------------
# 2. The quotations of the text (the chapter has none)
def tex_text() -> str:
    return "\n".join(l for l in TEX.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("%"))


def check_text() -> None:
    """The chapter's question is in the guide and ends the opening; the chapter quotes nothing word for word (the
    curly quotes of the title are the title's)."""
    t = tex_text().rstrip()
    assert t.endswith(LAST), "the last words"
    assert t.count(GUIDE) == 2 and "\\guidequestion{" + GUIDE in t
    assert "能做的是一个小一些的问题。" + GUIDE in t
    assert t.count(TITLE) == 1
    rest = t.replace(TITLE, "")
    assert "“" not in rest and "”" not in rest
    print("ok the chapter quotes nothing word for word")


# ---------------------------------------------------------------------------------------------------
# 3. Numbers: said() and the parts of the text it does not read
AMOUNT = re.compile(r"(\d[\d,]*(?:\.\d+)?)")
# what is not a number of the story: labels, citations, cross-references, the sub- and superscripts of the math
MASKS = [re.compile(r"\\(?:label|cite|chref|secref|figref|tabref|exref|eqref|ref|nameref|url|fig)\{[^}]*\}"),
         re.compile(r"_\{[^}]*\}|_\d"),
         re.compile(r"\^\{[^}]*\}|\^\d"),
         re.compile(r"\{(?:fig|tab):[^}]*\}")]
COVERED: list[str] = []                    # the phrases said() has read


def mask(s: str) -> str:
    """The string with the parts that print no number of the story blanked out (same length)."""
    for p in MASKS:
        s = p.sub(lambda m: " " * len(m.group(0)), s)
    return s


def say(*phrases: str) -> None:
    """The phrases are in the text."""
    t = tex_text()
    for s in phrases:
        assert s in t, f"not in the text: {s!r}"


def said(phrase: str, *values: float | None, slack: float = 0.0) -> None:
    """The phrase is in the text, and each number it prints (a minus sign not read) is the value given, within half a
    unit of its last digit (plus `slack`). None skips a number (one checked by an assertion)."""
    say(phrase)
    found = AMOUNT.findall(mask(phrase))
    assert len(found) == len(values), f"{phrase!r}: {len(found)} numbers {found}, {len(values)} values"
    for digits, v in zip(found, values):
        if v is None:
            continue
        decimals = len(digits.split(".")[1]) if "." in digits else 0
        tol = 0.5 * 10 ** -decimals + slack
        quoted(f"{phrase[:60]!r}: {digits}", abs(float(v)), figure(digits), tol=tol + 1e-9)
    COVERED.append(phrase)


def tell(ch: str, words: str, before: str = "", after: str = "", pre: tuple = (), post: tuple = ()) -> None:
    """The text repeats words of another chapter, with the numbers that chapter prints (pre and post: the numbers of
    `before` and `after`)."""
    said(before + words + after, *pre, *told(ch, words), *post)


def coverage() -> None:
    """Every Arabic number of the text lies inside a phrase read by said()."""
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
    for b in bad[:150]:
        print("    not read:", b)
    assert not bad, f"{len(bad)} numbers of the text not read by said()"
    print(f"ok all {len(runs_)} numbers of the text are read by said() ({len(set(COVERED))} phrases)")


N_CHAINS = 1


def arithmetic() -> None:
    """Every chain a = b (or a < b, a > b) of the text's inline math whose parts are plain arithmetic holds, to the
    rounding of the printed result; a per cent sign divides by 100."""
    n = 0
    for m in re.finditer(r"\$([^$]*)\$", tex_text()):
        parts = re.split(r"(=|\\approx|<|>)", m.group(1))
        vals = []
        for part in parts[::2]:
            e = part.replace("\\times", "*").replace("\\%", "*0.01").replace("^{", "**(").replace("}", ")").strip()
            vals.append((e, eval(e)) if re.fullmatch(r"[\d.+\-*/() ]+", e) and re.search(r"\d", e) else None)  # noqa: S307
        ops = parts[1::2]
        for (a, b, op) in zip(vals, vals[1:], ops):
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


# ---------------------------------------------------------------------------------------------------
# 4. The text, section by section
def guide(F, Y, Q):
    plan = (ROOT / "docs" / "PLAN.md").read_text(encoding="utf-8")
    for goal in ("区分预测与情景分析，并说明历史上的宏观预测为什么常常失败",
                 "对债务与财政—货币边界、国际货币体系、人口、AI、气候与碎片化，分别写出有出处的情景与区分信号",
                 "概括宏观方法的新方向：异质主体、基于主体的模型、实时预测与深度学习求解",
                 "建立一份读完全书后可以持续跟踪的观察清单"):
        say(f"\\item {goal}{'。' if goal.startswith('建立') else '；'}")
    assert "第 84 章　展望" in plan or "ch:outlook" in plan or "展望" in plan
    say("\\guideprereq{\\chref{ch:stagnation}\\enspace\\nameref{ch:stagnation}；\\chref{ch:fiscaldominance}\\enspace"
        "\\nameref{ch:fiscaldominance}；\\chref{ch:demography}\\enspace\\nameref{ch:demography}；\\chref{ch:evidence}"
        "\\enspace\\nameref{ch:evidence}}")
    said("\\guidequestion{" + GUIDE, 2026)


def opening(F, Y, Q):
    d = F["be_date"]
    has("be_jec", "Joint Economic Committee"), has("be_chair", "Chairman Ben S. Bernanke")
    said("2007 年 3 月 28 日，美联储主席伯南克（Ben Bernanke，1953— ）在国会的联合经济委员会作证", d[1], 3, d[0],
         *told("ch62_moderation", "伯南克（Ben Bernanke，1953— ）"))
    assert "March" in Q["be_date"]
    tell("ch64_gfc", "次级贷款借给信用弱的借款人", "\\chref{ch:gfc}讲过，", "。")
    has("be_delinq", "variable-interest-rate loans to subprime borrowers"), has("be_10", "a bit less than 10 percent")
    say("伯南克说，给次级借款人的浮动利率贷款，略少于全部未偿住房抵押贷款的一成")
    has("be_climbed", "climbed sharply in recent months")
    say("这类贷款的拖欠率，最近几个月急升")
    has("be_flat", "flattening in home prices", "little home equity", "has contributed to the increase")
    say("房价走平，房屋净值少的借款人更难再融资，这是拖欠增加的一个原因")
    has("be_contained", "seems likely to be contained"), has("be_juncture", "At this juncture")
    say("他的判断是，就目前看，次级市场的问题对整个经济与金融市场的影响，看来很可能被控制住")
    has("be_prime", "prime borrowers", "fixed-rate mortgages to all classes of borrowers", "continue to perform well")
    say("给优质借款人的贷款，以及各类借款人的固定利率贷款，表现仍然良好")
    has("be_risks", "This forecast", "a number of risks")
    say("他也说，他对经济的展望面临若干风险")
    has("be_downside", "To the downside", "more severe than we currently expect", "perhaps exacerbated")
    say("往坏处看，住房的调整可能比预想的更严重，次级市场的问题也许会让它雪上加霜")
    say("后来的事，是\\chref{ch:gfc}的题目。")
    tell("ch64_gfc", "2007 年 8 月 9 日，法国巴黎银行暂停了三只投资基金的赎回", "那一章讲过，")
    tell("ch64_gfc", "2008 年 9 月 15 日，星期一，投资银行雷曼兄弟按美国破产法第 11 章申请破产保护", "那一章也讲过，")
    days = (dt.date(2008, 9, 15) - dt.date(int(d[1]), 3, int(d[0]))).days
    span = "不到一年半" if 365 < days < 365 * 1.5 else "?"
    say(f"离那次作证，{span}（本书的计算）。")
    say("下一场危机什么时候来，谁也说不准（本书的解读）")
    has("bd_timing", "precise timing", "impossible to predict"), has("bd_longer", "the longer the imbalance persists")
    say("主张危机可以预警的 Borio 与 Drehmann 也说，失衡什么时候逆转，精确的时间点无法预料")
    say("他们也说，失衡持续得越久，逆转的可能越大")
    said("能做的是一个小一些的问题。站在 2026 年", 2026)


def forecast(F, Y, Q):
    say("\\section{预测与情景}", "\\textbf{预测}（forecast）给出最可能的路径，再给一个误差的范围（本书的概括）")
    assert dt.date(2026, 12, 9).weekday() == 2                                  # 星期三
    tell("ch80_evidence", "2026 年 12 月 9 日", "\\chref{ch:evidence}讲过，", "是星期三（本书的核对）")
    assert "2026 年 12 月 9 日" in chapter("ch80_evidence") and "《经济预测摘要》" in chapter("ch80_evidence")
    tell("ch80_evidence", "2029 年失业率的中位预测是 4.2\\%", "这天美联储的《经济预测摘要》里，")
    tell("ch80_evidence", "按 2006—2025 年预测的均方根误差，误差是正负 2.0 个百分点")
    tell("ch80_evidence", "按摘要的说明，在一定的假定下，实际结果落在这样的区间里的概率约是 70\\%")
    say("联合国的人口展望也给概率")
    tell("ch79_demography", "联合国人口司的《世界人口展望》2024 年版，给出各国 1950—2100 年的人口", "\\chref{ch:demography}讲过，", "。")
    tell("ch79_demography", "2024 年以后的数是预测，本书用它的中位方案（本书的设定）")
    said("同一版还按模型算了\\textbf{预测区间}（prediction interval）：实际值按模型有 95\\% 的可能落在其中（本书的解释）",
         int(re.search(r"\d+", "Upper 95 PI").group()))
    same = max(variants()[(loc, "median")] for loc in (CHN, IND, SSA))
    assert same <= 0.0011                                                       # within one person (thousands)
    rel = "就是" if same <= 0.0011 else "不同于"                                  # generated from the data
    say(f"中位方案{rel}这个区间的中位数（本书的核对）")
    said("实际值按模型有 95\\% 的可能落在其中（本书的解释）。中位方案就是这个区间的中位数（本书的核对）\\cite{unwpp2024}。"
         "2100 年，撒哈拉以南非洲人口的这个区间是 27.3 亿到 44.9 亿", 95, 2100, pop(SSA, "Lower 95 PI", 2100),
         pop(SSA, "Upper 95 PI", 2100))
    said("。中位数是 33.5 亿", pop(SSA, "Median PI", 2100))
    say("\\textbf{情景}（scenario）不说哪条路更可能，只说假定成立时会怎样（本书的概括）")
    has("ng_network", "Network for Greening the Financial System")
    say("中央银行与监管机构绿色金融网络（NGFS）是各国央行与监管者为气候风险组成的网络（本书的解释）")
    has("ng_neither", "neither predictions nor forecasts")
    say("按它的说法，情景既不是预言，也不是预测")
    say("它的长期情景分为有序、无序、温室世界、太少太迟四类，共七个（本书的整理）")
    say("联合国的人口展望里也有情景。")
    hi = {loc: variants()[(loc, "High")] for loc in (CHN, IND, SSA)}
    lo = {loc: variants()[(loc, "Low")] for loc in (CHN, IND, SSA)}
    first = 2034
    for loc in (CHN, IND, SSA):
        tol = 0.01 if loc == SSA else 0.0002                                   # a region; the countries to the digits
        for d in (hi[loc], lo[loc]):
            assert (d[2] - 0.5).abs().max() < tol and (d[1] - 0.5).abs().min() > 0.05     # half a child from 2034
            assert int(d[2].index.min()) == first
    said("高方案的总和生育率，2034 年以后比中位方案多约半个孩子，低方案少约半个（本书的计算）", first)
    h, up = pop(SSA, "High", 2100), pop(SSA, "Upper 95 PI", 2100)
    side = "之上" if h > up else "之下"
    said(f"2100 年，撒哈拉以南非洲的高方案是 46.1 亿，在 95\\% 区间的上限{side}（本书的计算）", 2100, h, 95)
    held = CONSTANT_YEAR()
    cf = pop(SSA, "Constant fertility", 2100)
    said("若各国的生育率一直停在 2023 年的水平，它会有 93.4 亿人", held, cf)
    far = "远在" if cf > 1.5 * up else "?"
    say(f"这{far}区间之外。情景问的是若这样会怎样，不是最可能怎样（本书的解读）。\\figref{{fig:outlook_wpp}}把两种东西画在一起。")
    said("\\fig{outlook_wpp}{预测与情景：联合国对人口的展望，2024—2100 年，亿人。(a) 撒哈拉以南非洲。(b) 中国。"
         "绿色实线是中位方案，深浅两层绿色的带是 80\\% 与 95\\% 的预测区间。琥珀色虚线是高方案与低方案，灰色点线是生育率不变的方案。"
         "数据：联合国《世界人口展望》2024 年版，2026 年 12 月 17 日与 18 日下载。}",
         2024, 2100, 80, 95, 2024, 2026, 12, 17, 18)
    assert meta()["retrieved"] == "2026-12-18"
    assert load_snapshot(WPP)[1]["documents"]["wppmed84"]["retrieved"] == "2026-12-17"
    say("\\begin{compare}{预测与情景}{预测}{情景}", "\\cmprow{回答的问题}{最可能怎样，误差多大}{若假定成立，会怎样}")
    said("\\cmprow{给不给概率}{给：美联储的区间约 70\\%，联合国的区间 95\\%}{不给：NGFS 说情景既不是预言也不是预测",
         *told("ch80_evidence", "概率约是 70\\%"), 95)
    say("\\cmprow{例子}{《经济预测摘要》，联合国的预测区间}{联合国的高、低方案，NGFS 的七个情景}",
        "\\cmprow{怎样出错}{结构变了，结果落到区间以外}{假定本身错了，算出的路也跟着错}",
        "\\cmpsum{预测押在一条路上，情景照亮几条路；读到一个关于将来的数，先问它是哪一种（本书的概括）。}")


def failures(F, Y, Q):
    say("\\section{预测为什么常常失败}", "预测多半是外推，把过去的关系延伸到将来（本书的解释）。结构一变，外推就错（本书的解读）。")
    tell("ch70_stagnation", "1938 年 12 月 28 日，汉森（Alvin H. Hansen，1887—1975）在美国经济学会年会上作会长演说",
         "\\chref{ch:stagnation}讲过，")
    tell("ch70_stagnation", "按伯南克的概括，汉森认为人口增长与技术进步看来放慢了，企业没有多少理由投资新的资本品")
    tell("ch70_stagnation", "伯南克说，汉森错得很明显，他没有料到战后的繁荣，包括人口的迅速增长与技术的迅速进步")
    say("平静也会被外推（本书的解读）。")
    a, b = "2004 年 2 月 20 日，美联储理事伯南克", "在华盛顿的东部经济学会会议上讲话"
    told("ch62_moderation", "在华盛顿的东部经济学会会议上讲话")
    assert "2004 年 2 月 20 日，美联储理事伯南克（" in chapter("ch62_moderation")
    said(f"\\chref{{ch:moderation}}讲过，{a}{b}", 2004, 2, 20)
    tell("ch62_moderation", "他引 Blanchard 与 Simon 2001 年的研究说，1980 年代中期以来，美国季度产出增长的标准差降了一半")
    told("ch62_moderation", "有人把产出与通胀波动的这次下降叫作"), told("ch62_moderation", "（Great Moderation）")
    say("有人把产出与通胀波动的这次下降叫作大缓和（Great Moderation）。")
    tell("ch62_moderation", "Stock 与 Watson 也说，四季度增长率方差的下降几乎全部来自预测误差方差的下降", "那一章也讲过，")
    say("年后，伯南克就在国会作了那次证（本书的计算）")
    say("通胀也一样。")
    said("2021—2023 年的通胀是\\chref{ch:inflation21}的题目", *told("ch74_inflation21", "\\chapter{2021—2023 年通胀}")[:2])
    tell("ch74_inflation21", "与布兰查德（Olivier Blanchard，1948 年生）后来回顾了这一段", "那一章讲过，伯南克")
    tell("ch74_inflation21", "他们说，央行的人与多数外部的经济学家，都没有预见到 2021 年开始的通胀猛涨")
    say("政策本身也会改变关系（本书的解读）。")
    told("ch48_ratex", "按诺贝尔奖新闻稿的说法，这就是后来所说的")
    told("ch48_ratex", "卢卡斯批判”，计量分析里一向看作结构性的关系，其实受过去的政策影响")
    say("\\chref{ch:ratex}讲过，按诺贝尔奖新闻稿的说法，这就是后来所说的卢卡斯批判，计量分析里一向看作结构性的关系，其实受过去的政策影响。")
    say("政策一变，按旧数据估出的关系就可能失效（本书的解读）。")
    say("\\begin{compare}{外推与结构变化}{外推}{结构变化}", "\\cmprow{假定}{过去的关系将来照旧}{关系本身会变}")
    said("\\cmprow{汉森，1938 年}{人口增长与技术进步看来放慢了}{战后的繁荣，人口迅速增长，技术迅速进步}",
         *told("ch70_stagnation", "1938 年 12 月 28 日")[:1])
    said("\\cmprow{大缓和}{产出增长的标准差降了一半}{2007—2008 年的金融危机}", 2007, 2008)
    assert "2007—2008 年" in chapter("ch64_gfc")
    said("\\cmprow{伯南克，2007 年}{次级市场的问题看来很可能被控制住", F["be_date"][1])
    said("}{2008 年 9 月雷曼兄弟破产}", *told("ch64_gfc", "2008 年 9 月 15 日")[:2])
    fomc = "通胀上升了，主要反映暂时的因素"                                      # Chapter 74's words, retold
    told("ch74_inflation21", "FOMC 在声明里说，" + fomc)
    assert "2021 年 4 月 28 日，FOMC 在声明里说" in chapter("ch74_inflation21")
    said(f"\\cmprow{{2021 年}}{{美联储说，{fomc}}}{{疫情以后的通胀猛涨}}", 2021)
    say("\\cmpsum{结构不变时，外推最准；最需要预测的，恰恰是结构在变的时候（本书的解读）。}")


def cracks(F, Y, Q):
    say("\\section{六条裂缝}", "下面把六条裂缝排开（本书的设定）。每一条先说今天看到了什么，再给一个情景，最后说什么信号能把情景分开（本书的设定）。")
    say("\\tabref{tab:outlook-watch}把它们汇成一份观察清单。")
    assert "label{eq:budget-dynamics}" in chapter("ch50_budget")
    say("\\textbf{债务与财政—货币的边界。}按\\chref{ch:budget}的式~\\eqref{eq:budget-dynamics}，债务率往哪里走，看$r-g$与基本盈余（本书的概括）。",
        "$r-g$是利率减去增长率。")
    tell("ch70_stagnation", "十年期利率仍低于增长率，但差距 2025 年缩小到约 0.7 个百分点（本书的计算）", "美国的情形，\\chref{ch:stagnation}讲过：")
    tell("ch75_fiscaldominance", "2026 年，日本的十年期收益率一度升到 3\\% 以上", "\\chref{ch:fiscaldominance}讲过，")
    say("若利率升到增长率以上，同样的赤字会让债务越滚越大（本书的解读）。例~\\ref{ex:outlook-debt}算这一点。",
        "要看的信号是$r-g$的符号，以及长期利率里的期限溢价（\\chref{ch:assetprices}）。")
    assert "期限溢价" in chapter("ch82_assetprices")
    # the example
    said("设今天的债务是 GDP 的 100\\%，每年的基本赤字是 GDP 的 3\\%，名义利率是 4\\%（本书的教学输入）", float(B0) * 100,
         float(DEFICIT) * 100, float(R_) * 100)
    said("名义增长率分别取 5\\%、4\\% 与 3\\%，十年后与三十年后的债务率各是多少？", *(float(g) * 100 for g in GROWTH))
    said("\\solution 每年按$b_{t+1}=\\frac{1+r}{1+g}b_t+0.03$往下算（本书的计算）", 1, 1, float(DEFICIT))
    g5, g4, g3 = GROWTH
    said("增长率 5\\% 时，十年后是 119.6\\%，三十年后是 153.7\\%", 5, debt(g5, 10), debt(g5, 30))
    said("增长率 4\\% 时，分别是 130.0\\% 与 190.0\\%", 4, debt(g4, 10), debt(g4, 30))
    said("增长率 3\\% 时，分别是 141.5\\% 与 237.5\\%", 3, debt(g3, 10), debt(g3, 30))
    rising = "也在升" if debt(g5, 10) > 100 and debt(g5, 30) > debt(g5, 10) else "?"
    say(f"即使利率低于增长率，赤字不停，债务率{rising}。")
    said("它最后趋向$(1+g)\\times0.03/(g-r)$，增长率 5\\% 时是 315\\%（本书的推导）", 1, float(DEFICIT), 5, limit(g5))
    fixed = DEFICIT * (1 + g5) / (g5 - R_)                                         # the fixed point, exactly
    assert (1 + R_) / (1 + g5) * fixed + DEFICIT == fixed and debt(g5, 30) < limit(g5)
    say("差别不在第一年，在几十年的累积（本书的解读）。")
    assert debt(g3, 1) - debt(g5, 1) < 2 and debt(g3, 30) - debt(g5, 30) > 80
    # the international monetary system
    tell("ch76_hierarchy", "按 Bertaut 等人的统计，美元在储备里的份额 2022 年以后大体没变", "\\textbf{国际货币体系。}\\chref{ch:hierarchy}讲过，")
    tell("ch76_hierarchy", "2025 年 4 月，美元仍出现在 89.1\\% 的外汇成交里", "那一章也讲过，")
    tell("ch76_hierarchy", "2022 年俄罗斯中央银行的资产被冻结", "若各国因 ", "而换掉美元，这两个数会先动（本书的解读）。")
    say("要看的信号是美元在储备与成交里的份额（本书的设定）。")
    # population
    tell("ch79_demography", "日本的人口 2009 年最多，韩国是 2020 年，中国是 2021 年（本书的计算）",
         "\\textbf{人口。}\\chref{ch:demography}讲过，按联合国 2024 年版，", pre=(EDITION,))
    assert "按联合国 2024 年版" in chapter("ch79_demography")
    told("ch79_demography", "古德哈特（Charles Goodhart，1936 年生）与 Pradhan")
    tell("ch79_demography", "储蓄会比投资降得多，实际利率上升，通胀与工资都会加快",
         "那一章也讲过，古德哈特（Charles Goodhart，1936 年生）与 Pradhan 说，", "。",
         pre=tuple(told("ch79_demography", "古德哈特（Charles Goodhart，1936 年生）")))
    told("ch79_demography", "另一方说会压低（本书的概括）。Auclert 等人说")
    tell("ch79_demography", "Auclert 等人说，财富与 GDP 之比上升，回报率下降，不会有人口大逆转", "通胀与工资都会加快。",
         "。人口老化推高还是压低利率")
    say("人口老化推高还是压低利率，两种情景要靠实际利率与储蓄率来分（本书的解读）。")


def case(F, Y, Q):
    said("\\begin{case}{中国、印度与撒哈拉以南非洲 · 2024—2100 · 人口的情景}", 2024, 2100)
    say("三个地区站在人口转变的不同阶段（本书的解读）。")
    said("按联合国 2024 年版的中位方案，中国 2024 年有 14.2 亿人", 2024, 2024, pop(CHN, "Medium", 2024))
    tell("ch79_demography", "到 2100 年，中国只剩约 6.3 亿，不到 2021 年的一半（本书的计算）", "\\chref{ch:demography}讲过，")
    assert abs(pop(CHN, "Medium", 2100) - told("ch79_demography", "只剩约 6.3 亿")[0]) < 0.05
    said("95\\% 区间是 4.0 亿到 8.9 亿", 95, pop(CHN, "Lower 95 PI", 2100), pop(CHN, "Upper 95 PI", 2100))
    cf = pop(CHN, "Constant fertility", 2100)
    less = "还少" if cf < pop(CHN, "Medium", 2100) else "还多"
    said(f"若生育率一直停在 2023 年的水平，是 5.3 亿，比中位方案{less}（本书的计算）", CONSTANT_YEAR(), cf)
    said("中国 2023 年的总和生育率是 1.0，中位方案里 2100 年回升到 1.35（本书的计算）", 2023, tfr(CHN, "Medium", 2023), 2100,
         tfr(CHN, "Medium", 2100))
    assert tfr(CHN, "Medium", 2100) > tfr(CHN, "Medium", 2023)                   # 回升
    m = series(IND, "Medium")
    said("印度 2024 年有 14.5 亿人", 2024, pop(IND, "Medium", 2024))
    said("中位方案里，它的人口 2061 年最多，约 17.0 亿，2100 年降到 15.1 亿（本书的计算）", int(m.idxmax()), float(m.max()) / YI, 2100,
         pop(IND, "Medium", 2100))
    s = series(SSA, "Medium")
    growing = "还在增长" if s.loc[2100] > s.loc[2099] and s.idxmax() == 2100 else "?"
    said(f"撒哈拉以南非洲 2024 年有 12.4 亿人，到 2100 年{growing}", 2024, pop(SSA, "Medium", 2024), 2100)
    said("中位方案的 2100 年是 33.5 亿（本书的计算）", 2100, pop(SSA, "Medium", 2100))
    say("三地的不确定性不一样大（本书的解读）。")
    said("中国在 2100 年的 95\\% 区间，上下限相差 4.9 亿；撒哈拉以南非洲相差 17.6 亿（本书的计算）", 2100, 95, width(CHN), width(SSA))
    fewer = "少" if pop(CHN, "High", 2100) < pop(CHN, "Medium", 2024) else "多"
    said(f"即使在高方案里，中国 2100 年的人口也比 2024 年{fewer}（本书的计算）", 2100, 2024)
    say("撒哈拉以南非洲有多少人，要看生育率降得多快（本书的解读）。")


def ai(F, Y, Q):
    tell("ch79_demography", "Acemoglu 估计 10 年里全要素生产率至多提高 0.66\\%", "\\textbf{AI。}\\chref{ch:demography}讲过，")
    told("ch79_demography", "阿吉翁（Philippe Aghion，1956 年生）与 Bunel")
    tell("ch79_demography", "估计 AI 会让今后 10 年的总生产率每年多增长 0.8 到 1.3 个百分点",
         "那一章也讲过，阿吉翁（Philippe Aghion，1956 年生）与 Bunel ",
         pre=tuple(told("ch79_demography", "阿吉翁（Philippe Aghion，1956 年生）")))
    tell("ch79_demography", "他们说，这种提高是暂时的")
    ac = told("ch79_demography", "Acemoglu 估计 10 年里全要素生产率至多提高 0.66\\%")        # 10 years, cumulative
    assert "总生产率每年多增长" in chapter("ch79_demography")
    said("两个估计的口径不同，前者是全要素生产率 10 年里的累计，后者是总生产率每年的增长（本书的解读）", ac[0])
    say("要看的信号是生产率的增长（本书的设定）。")
    tell("ch56_endogenous", "按 Fernald 的序列，美国 2020—2025 年全要素生产率的增长平均每年 1.1\\%，仍低于 1950 年代", "\\chref{ch:endogenous}讲过，")


def climate(F, Y, Q):
    has("ng_overview", "High-level overview"), has("ng_phasev", "Phase V")
    said("\\textbf{气候。}NGFS 2024 年 11 月发布了第五版长期情景", F["ng_nov"][0], 11)
    has("ng_nov", "November")
    has("ng_newdf", "new damage function")
    say("它换了一个新的\\textbf{损失函数}（damage function），即气候变化与 GDP 损失之间的关系（本书的解释）")
    has("ng_kotz", "proposed by Kotz et al.")
    said("新函数来自 Kotz、Levermann 与 Wenz 2024 年发表在《自然》上的论文", F["ng_kotz"][0])
    assert "Nature" in version("kotz24_84")
    L = F["ng_loss"]
    has("ng_loss", "for Phase IV scenarios"), has("ng_phasevloss", "in Phase V")
    has("ng_chronic", "(chronic) physical risk", "significantly increased")
    say("按 NGFS，新函数让慢性物理风险造成的产出损失大大增加")
    say("物理风险是气候变化本身带来的风险，慢性的指气温、降水这类逐渐的变化（本书的解释）。")
    # the two ends of Phase IV are two scenarios, as the footnote names them (the portal's names)
    has("ng_loss", f"{L[0]:g}% (Net Zero 2050)", f"{L[2]:g}% (Current Policies)")
    assert Q["ng_nz"] == "Net Zero 2050" and Q["ng_cp"] == "Current Policies"
    said(f"第四版里，2050 年全球 GDP 的损失从净零 2050 情景的 {L[0]:g}\\% 到现行政策情景的 {L[2]:g}\\%", L[1],
         F["ng_nz"][0], L[0], L[2])
    said("第五版升到 7\\% 到 15\\%", L[4], L[5])
    has("ng_wide", "wide confidence interval", "high uncertainty")
    say("NGFS 也说，损失的预测有很宽的置信区间，不确定性很高")
    assert L[4] > L[0] and L[5] > L[2]                                          # 升到
    assert L[1] == L[3] == F["ng_phasevloss"][0] == 2050
    has("ng_baseline", "interpreted against a baseline without climate change")
    has("ng_growth", "all scenarios foresee growth compared to current levels")
    say("NGFS 说，这些损失要对照没有气候变化的基准来读，各情景都预计全球产出比现在的水平有增长")
    say("损失函数后来出了问题。")
    has("ma_bhh_pub", "August"), has("ma_sc_pub", "August")
    said("2025 年 8 月，《自然》登了两篇商榷", F["ma_bhh_pub"][1], 8)
    assert F["ma_bhh_pub"][1] == F["ma_sc_pub"][1] == 2025
    has("ma_uzbek", "Uzbekistan", "substantially bias", "underlying GDP dataset", "predicted impacts of climate change")
    say("Bearpark、Hogan 与 Hsiang 说，原文所用的 GDP 数据里乌兹别克斯坦一国的异常，在很大程度上扭曲了原文预测的气候变化影响")
    has("ma_spatial", "underestimates uncertainty", "spatial correlations on the subnational level")
    say("Schötz 说，原文没有算进各国国内地区之间的空间相关，低估了不确定性")
    has("ma_insig", "statistically insignificant when properly corrected")
    say("他说，正确修正以后，结果在统计上不显著")
    k = F["kl_retracted"]
    has("kl_retracted", "December")
    said("2025 年 12 月 3 日，论文撤稿", k[1], 12, k[0])
    has("kr_retracted", "The authors have retracted this paper"), has("kr_uzbek", "removal of one country, Uzbekistan")
    said("按作者的撤稿说明，乌兹别克斯坦 1995—1999 年的经济数据有误，去掉这一个国家，结果就会变", *F["kr_1995"])
    has("kr_1995", "inaccuracies")
    r = F["kr_range"]
    has("kr_corrected", "corrected the data from Uzbekistan"), has("kr_spatial", "spatial auto-correlation")
    assert F["kr_corrected"] == F["kr_1995"]
    say("作者改正了这几年的数据，也考虑了空间相关")
    has("kr_range", "by mid-century", "discrepancies", "increased uncertainty range")
    wider = "变宽" if r[3] - r[2] > r[1] - r[0] else "变窄"                       # generated from the ranges
    say(f"改正以后，到本世纪中叶的损失估计有了出入，不确定范围{wider}")
    said("原来的范围是 11\\%—29\\%", r[0], r[1])
    said("改正后是 6\\%—31\\%", r[2], r[3])
    dv = F["kr_diverge"]
    has("kr_diverge", "a lower probability", "diverging across emission scenarios")
    fell = "降到" if dv[2] < dv[1] else "升到"
    said(f"到 2050 年各排放情景的损失彼此分开的概率，也从 99\\% {fell} 90\\%", dv[0], dv[1], dv[2])
    has("kr_substantial", "too substantial for a correction"), has("kr_resubmit", "revised version", "peer review")
    say("作者说，这些改动太大，不是一次更正能处理的，所以撤稿", "他们打算把修改后的论文再投去同行评审")
    has("nv_retracted", "has now been retracted"), has("nv_aware", "Users should be aware")
    say("NGFS 随后在网页上提醒用户，解读第五版时要注意这次撤稿")
    has("nv_tipping", "It cannot be excluded", "tipping points")
    say("它也说，不能排除气候变化的经济影响比情景里更严重，比如到了某些临界点")
    has("nv_next", "next release of long-term scenarios", "to be published end of", "updated methodology will be used")
    said("它还说，下一版长期情景定在 2026 年底发布，要用更新的方法", F["nv_next"][0])
    say("要看的信号，首先是损失函数本身的证据（本书的解读）。")
    tell("ch78_fragmentation", "把世界贸易体系分裂成几个互相隔开的贸易集团，叫", "\\textbf{碎片化。}\\chref{ch:fragmentation}讲过，",
         "碎片化。那一章也讲过美国的实际关税率。")
    assert "\\textbf{碎片化}（fragmentation" in chapter("ch78_fragmentation") and "实际关税率 2024 年是 2.6" in chapter("ch78_fragmentation")
    tell("ch78_fragmentation", "按关税收入除以进口额，2025 年是 8.0\\%，2024 年是 2.6\\%（本书的计算）", "那一章也讲过美国的实际关税率。")
    tell("ch78_fragmentation", "按 Gopinath 与 Neiman，关税对美国进口价格的传递率 2018—2019 年是 80\\%，2025 年是 94\\%。"
         "后者较高很可能是因为能研究的时间较短。", "那一章还讲过，")
    say("要看的信号是实际关税率与进口价格（本书的设定）。")


def table(F, Y, Q):
    say("\\caption{观察清单：六条裂缝}\\label{tab:outlook-watch}", "裂缝 & 今天看到的 & 一个情景 & 要看的信号 \\\\")
    rg = told("ch70_stagnation", "差距 2025 年缩小到约 0.7 个百分点")
    jp = told("ch75_fiscaldominance", "2026 年，日本的十年期收益率一度升到 3\\% 以上")
    said("债务与边界 & 美国$r-g$的差距 2025 年约 0.7 个百分点；日本十年期收益率 2026 年一度超过 3\\% & 利率高于增长率，赤字让债务越滚越大 & $r-g$的符号，期限溢价 \\\\",
         *rg, *jp)
    said("国际货币 & 2025 年美元出现在 89.1\\% 的外汇成交里 & 冻结储备促使各国换掉美元 & 美元在储备与成交里的份额 \\\\",
         *told("ch76_hierarchy", "2025 年 4 月，美元仍出现在 89.1\\%")[::2])
    say("人口 & 日本、韩国、中国的人口已过高点 & 储蓄比投资降得多，实际利率上升 & 实际利率，储蓄率 \\\\")
    for y in told("ch79_demography", "日本的人口 2009 年最多，韩国是 2020 年，中国是 2021 年"):
        assert y < 2026                                                         # 已过高点
    said("AI & Acemoglu 估计 10 年里至多 0.66\\%；阿吉翁与 Bunel 估计每年多 0.8 至 1.3 个百分点 & 生产率的增长一时加快 & 全要素生产率的增长 \\\\",
         *told("ch79_demography", "Acemoglu 估计 10 年里全要素生产率至多提高 0.66\\%"),
         *told("ch79_demography", "每年多增长 0.8 到 1.3 个百分点"))
    say("气候 & NGFS 第五版的损失函数来自已撤稿的论文 & 有序、无序、温室世界、太少太迟 & 损失函数的证据 \\\\")
    said("碎片化 & 美国实际关税率 2025 年是 8.0\\% & 关税的传递推高进口价格 & 实际关税率，进口价格 \\\\",
         *told("ch78_fragmentation", "2025 年是 8.0\\%"))
    said("\\datasource{本章与第 70、75、76、78、79 章所引的史料与数据，以及 NGFS 的情景与撤稿说明。各格的出处见正文。}",
         70, 75, 76, 78, 79)
    rows = re.findall(r"^(\S+) & ", tex_text()[tex_text().index("\\label{tab:outlook-watch}"):tex_text().index("\\end{tabularx}")],
                      re.MULTILINE)
    assert rows == ["裂缝", "债务与边界", "国际货币", "人口", "AI", "气候", "碎片化"], rows


def methods(F, Y, Q):
    say("\\section{宏观方法的新方向}", "模型也在变（本书的概括）。")
    tell("ch71_heterogeneity", "Kaplan、Moll 与 Violante 把利率下调以后消费当时的反应分成两部分", "\\chref{ch:heterogeneity}讲过，")
    tell("ch71_heterogeneity", "在他们的 HANK 模型里，间接效应占消费反应的 80\\%，直接效应只占 20\\%")
    say("只有一个代表性家庭的模型，看不到这一点（本书的解读）。")
    say("\\textbf{基于主体的模型}（agent-based model）走得更远：不解出均衡，而是让许多按简单规则行动的主体相互作用，看总体会怎样（本书的解释）。")
    has("ht_swp", "Staff Working Paper"), has("ht_complement", "complementary to existing approaches")
    said("Haldane 与 Turrell 2017 年在英格兰银行的工作论文里说，这类模型与现有的办法互补", F["ht_nov"][0])
    has("ht_suited", "complexity, heterogeneity, networks, and heuristics")
    say("它们适合回答复杂性、异质性、网络与经验法则起重要作用的宏观问题")
    has("ht_housing", "UK housing market model developed at the Bank of England")
    say("他们举了英格兰银行的英国住房市场模型")
    has("ht_agents", "renters, first-time buyers, owner-occupiers, sellers, and buy-to-let landlords")
    say("模型里有租房的人、首次购房的人、自住的房主、卖房的人与买房出租的人")
    has("ht_bank", "a mortgage lender", "a central bank")
    say("还有一家发放抵押贷款的银行与一家中央银行")
    has("ht_endog", "arise endogenously")
    say("房价的周期在模型里内生地出现")
    has("ht_15", "no more than 15% of new mortgages", "loan-to-income"), has("ht_dampen", "dampen boom and bust cycles")
    said("按他们的例子，在模型里规定新发放的抵押贷款中，贷款收入比达到某个倍数的不超过 15\\%，能平抑房价的大起大落", F["ht_15"][0])
    say("\\textbf{实时预测}（nowcasting）问的是当下：本季度的 GDP 还没公布，能不能先估出来（本书的解释）。")
    has("gr_feds", "Finance and Economics Discussion Series"), has("gr_formal", "formalizes the process of updating")
    said("Giannone、Reichlin 与 Small 2005 年在美联储的工作论文里，把新数据公布时怎样更新估计写成了公式", F["gr_2005"][0])
    has("gr_news", "the change that the release of block j induces in the current estimates")
    say("每公布一组数据，当前的估计就跟着变，这个变动他们叫作新闻")
    has("gr_philly", "Philadelphia surveys have a large marginal impact", "larger than that of the Employment Report")
    say("他们发现，费城联储的调查对产出与通胀的实时预测影响很大，比就业报告还大")
    has("gr_timely", "control for timeliness of the releases", "hard data", "sizeable")
    say("他们也说，扣除公布早晚的影响以后，硬数据的作用变得相当大", "硬数据指生产、就业这类统计，与问卷调查相对（本书的解释）。")
    has("mm_regression", "nonlinear regression"), has("mm_sgd", "stochastic gradient descent", "simulated data")
    said("\\textbf{深度学习}（deep learning）也进了求解（本书的概括）。Maliar、Maliar 与 Winant 2021 年把动态经济模型改写成非线性回归，用随机梯度下降，在模拟的数据上估出决策函数",
         2021)
    assert "(2021)" in version("mmw21_84")
    has("mm_ks", "tractable in large-scale problems")
    said("他们说，这个方法在大规模问题上也可行，比如异质家庭的 Krusell 与 Smith（1998）模型", F["mm_ks"][0])
    has("mm_tf", "TensorFlow code")
    say("他们提供了 TensorFlow 的代码", "新方法仍要过\\chref{ch:evidence}的检验（本书的解读）。")


def debate(F, Y, Q):
    say("\\section{争论：危机能不能事先看出来}")
    said("2009 年，危机还没有过去，两篇研究给了相反的回答（本书的概括）", F["bd_qr"][0])
    assert F["rs_july"][0] == F["bd_qr"][0]
    say("一方说，危机前的失衡看得出来（本书的概括）。")
    has("bd_qr", "March")
    said("Borio 与 Drehmann 2009 年 3 月在国际清算银行的《季度评论》上说，信贷与资产价格异常强劲的上涨，历来常在银行危机之前",
         F["bd_qr"][0], 3)
    has("bd_precede", "unusually strong increases", "have tended to precede")
    has("bd_trends", "deviations of variables from their trends"), has("bd_credit", "private sector debt to GDP")
    say("他们看两个缺口：私人部门的债务与 GDP 之比、资产价格，各自偏离趋势有多远")
    has("bd_onesided", "only information that is available at the time")
    say("趋势只用当时已有的数据来算")
    has("bd_signal", "exceed certain thresholds"), has("bd_both", "both critical thresholds")
    say("两个缺口都超过各自的门槛，就发出信号")
    has("bd_18", "18 industrial countries")
    said("他们用 18 个工业国 1980—2003 年的数据定门槛，再看 2004—2008 年", F["bd_18"][0], *F["bd_1980"], *F["bd_2004"])
    has("bd_insample", "of the crises are predicted")
    said("在样本内，三年之内，69\\% 到 77\\% 的危机被提前预示", *F["bd_insample"])
    has("bd_twenty", "for every 20 signals issued", "incorrectly point to a crisis")
    said("这时每发出 20 个信号，有 1 到 3 个错报了危机", *F["bd_twenty"])
    has("bd_def1", "inject capital in more than one large bank", "more than one large bank failed")
    say("银行危机有两种定义：第一种要政府给不止一家大银行注资，或有不止一家大银行倒闭")
    has("bd_def2full", "at least two of the following policy operations", "wholesale guarantees", "buy assets",
        "inject capital")
    say("第二种只要政府在担保、购买资产与注资里至少做了两项")
    has("bd_broad", "may be too narrow", "too broad")
    say("他们说，第一种也许太窄，第二种也许太宽")
    has("bd_broadwhy", "only announced as a precaution", "in response to policies adopted in other countries")
    say("第二种可能把只是预防性宣布、或是跟着别国政策采取的措施也算进去")
    has("bd_equityfail", "exclusively on credit and equity prices fail to issue warning signals")
    say("在样本外，只用信贷与股价的指标没有发出警告")
    has("bd_property", "incorporates property prices", "several countries, including the United States")
    say("加上房地产价格的指标，为包括美国在内的好几个国家发出了信号")
    has("bd_far", "encouraging, although far from perfect")
    say("他们说，这个结果令人鼓舞，但远非完美")
    has("bd_lowest", "lowest threshold for property prices", "performs best")
    said("房地产价格缺口的门槛取最低的 15\\% 时，表现最好", F["bd_lowest"][0])
    has("bd_half", "lower bound predicts over 50% of the crises, regardless of the definition")
    say("这时不论用哪种定义，它都预示了一半以上的危机")
    has("bd_noise", "Inevitably", "small sample", "noise-to-signal ratios increase substantially", "in-sample estimates")
    say("他们也说，样本外错报与报对之比，比样本内高了许多，这在所难免，样本小是原因之一")
    say("另一方说，看不出来（本书的概括）。")
    has("rs_wp", "Working Paper"), has("rs_july", "July")
    has("rs_107", "107 countries"), has("rs_sixty", "potential causes")
    said("Rose 与 Spiegel 2009 年 7 月在旧金山联储的工作论文里，用 107 个国家的数据，检验了 60 多个可能的原因",
         F["rs_july"][0], 7, F["rs_107"][0], word("rs_sixty", "sixty"))
    has("rs_unable", "unable to link most of the commonly-cited causes")
    say("他们说，常被提到的原因，多数与危机在各国的轻重联系不上")
    has("rs_onlyone", "only one variable", "equity market run-up prior to the crisis", "robust predictor of crisis severity")
    say("他们发现，稳健地预示危机轻重的，只有危机前股市的涨幅")
    has("rs_realestate", "surprising", "equally plausible variables", "fail to perform well", "real estate price appreciation")
    say("同样说得通的其他变量，比如房地产价格涨了多少，却表现不好，这让他们意外")
    has("rs_negative", "negative finding in the cross-section"), has("rs_skeptical", "skeptical of the accuracy")
    has("rs_timing", "must also predict their timing")
    say("横截面上的这个否定结果，让他们怀疑预警系统的准确，何况预警系统还得预测危机的时间")
    has("rs_warning", "our paper provides an early warning", "unlikely to predict future crises accurately")
    has("rs_caveat", "only early evidence")
    say("他们说明，所用的数据只是这场危机表现的早期证据", "带着这个限定，他们的结论是")
    say("他们的结论是，这篇论文本身就是一个预警：靠模型的预警系统，不大可能准确预测将来的危机")
    say("两方各有回应。Borio 与 Drehmann 在同一篇文章里也说，样本外的表现并非完全成功")
    has("bd_unqualified", "not an unqualified success")
    missed, swiss = countries("bd_missed"), countries("bd_swiss")             # the names, from the quotations
    assert F["bd_missed"] == [1, 2] and F["bd_swiss"] == [2]
    say(f"门槛取最低一档时，两种定义下都漏掉了{missed}，第二种定义下还漏掉了{swiss}")
    say("门槛取最低一档时，两种定义下都漏掉了德国与荷兰，第二种定义下还漏掉了瑞士与加拿大")
    has("bd_international", "losses on their international"), has("bd_noimbalance", "in the absence of clear signs")
    say("那里的银行亏在国外的资产上，国内没有明显的失衡")
    has("bd_addressed", "BIS international banking statistics", "can be addressed, although not fully resolved")
    say("他们用国际清算银行的国际银行统计，说明这个局限可以处理，但不能完全解决")
    has("bd_crossrisk", "failed to predict crises", "considerably higher than that of their domestic ones",
        "partly helps to explain")
    say("按他们的计算，漏报的那几个银行体系，在国外的债权风险比国内的高得多，这能部分解释那里的困境")
    has("bd_def2", "Using definition 2"), has("bd_false", "false positive signals", "Finland, Norway and New Zealand")
    say("按第二种定义，指标也错报了芬兰、挪威与新西兰")
    q = Q["bd_false"]                                                          # the latter two: Norway, New Zealand
    assert q.index("Norway") < q.index("New Zealand") and q.endswith("Norway and New Zealand")
    has("bd_latter", "The latter two countries", "already taken extra policy measures", "enhance financial stability",
        "without meeting the criteria of our definitions")
    say("他们说，后两国已采取了额外的政策措施来加强金融稳定，只是没有达到他们定义的标准")
    has("bd_judgment", "critical role of judgment"), has("bd_uncomfortable", "uncomfortably large")
    say("他们也说，判断的作用很关键，对有些人来说也许大得令人不安")
    has("rs_spring", "early Spring of 2009", "may not adequately capture")
    said("Rose 与 Spiegel 在同一篇论文里也说，他们关于危机表现的数据是 2009 年早春收集的，可能没有充分反映危机的全貌",
         F["rs_spring"][0])
    has("rs_measure", "seems to be explaining")
    said("不过问题看来在于解释 2008 年的危机，而不在于量度它", F["rs_measure"][0])
    has("rs_contagion", "spreads contagiously", "common shock")
    say("他们也说，危机若是从国外传来或出自共同的冲击，只看各国自身的特征就不合适")
    has("rs_unrelated", "seems unrelated to national fundamentals")
    say("不过他们认为，即使这样，危机的轻重看来也与各国的基本面无关")
    say("两方问的也不完全是同一件事（本书的解读）。")
    said("Borio 与 Drehmann 问的是 18 个工业国会不会出银行危机，Rose 与 Spiegel 问的是 107 个国家在同一场危机里伤得多重",
         F["bd_18"][0], F["rs_107"][0])
    say("危机能不能事先看出来，至今没有定论。")


def sources_box(F, Y, Q):
    said("伯南克 2007 年的证词，本章用美联储网站上的文本", F["be_date"][1])
    said("联合国的预测区间与各种方案，本章从《世界人口展望》2024 年版的另一组标准文件取", 2024)
    same = max(variants()[(loc, "median")] for loc in (CHN, IND, SSA))
    said("中位方案与区间的中位数几乎相同，最多差 1 人（本书的核对）", round(same * 1000))
    # the high and low variants of each country: 0.25 in 2024-2028, 0.4 in 2029-2033 (the aggregate within 0.001)
    for loc in (CHN, IND, SSA):
        tol = 0.001 if loc == SSA else 0.0002
        for d in (variants()[(loc, "High")], variants()[(loc, "Low")]):
            assert (d[0] - 0.25).abs().max() < tol and (d[1] - 0.4).abs().max() < tol
    said("总和生育率的高、低方案，2024—2028 年与中位方案差 0.25，2029—2033 年差 0.4（本书的核对）", 2024, 2028, 0.25, 2029,
         2033, 0.4)
    u = F["nv_updated"]
    has("nv_updated", "September")
    said("NGFS 的数，本章取自 2024 年 11 月的概览与网站上的提醒，提醒页注明 2026 年 9 月 24 日更新", F["ng_nov"][0], 11, u[1], 9, u[0])
    has("ma_62", "roughly 62%", "central estimate"), has("ma_rcp", "Representative Concentration Pathway 8.5")
    has("ma_3x", "roughly 3 times larger")
    has("ma_hold", "if historical relationships continue to hold"), has("ma_62", "(central estimate)")
    said("按 Bearpark 等人的转述，原文的中心估计是，若历史上的关系继续成立，2100 年全球 GDP 在高排放的 RCP8.5 情景下约低 62\\%",
         F["ma_62"][1], F["ma_rcp"][0], F["ma_62"][0])
    said("他们说，这约是此前类似估计的 3 倍", F["ma_3x"][0])
    L = F["ng_loss"]
    said("这与 NGFS 2050 年的 7\\% 到 15\\% 口径不同，本章不比较两者（本书的解读）", L[3], L[4], L[5])
    said("Rose 与 Spiegel 的那篇，本章用的是旧金山联储 2009 年 7 月的工作论文", F["rs_july"][0], 7)
    has("gr_2005", "September")
    said("Giannone、Reichlin 与 Small 的那篇，本章用的是美联储 2005 年 9 月的版本", F["gr_2005"][0], 9)
    said("本章的数字截至 2026 年 12 月 18 日", 2026, 12, 18)
    assert RETRIEVED == "2026-12-18"


def legacy(F, Y, Q):
    say("\\section{今天还剩什么}")
    said("\\textbf{开头的问题。}伯南克 2007 年的判断错了，可他在同一次作证里列出的下行风险，后来正是发生的事（本书的解读）",
         F["be_date"][1])
    say("一个有用的展望，不在于押对一条路，而在于写下几条路，并说清什么信号会把它们分开（本书的概括）")
    say("\\textbf{一份清单。}\\tabref{tab:outlook-watch}的六行，每一行都写了要看的信号（本书的设定）。数会变，清单要定期更新（本书的解读）。",
        "$r-g$的符号、美元的份额、实际利率、生产率、损失函数的证据与实际关税率，就是要跟踪的东西。")
    say("\\textbf{争论也还在。}危机能不能事先看出来，两方各有证据，至今没有定论（本书的概括）。气候损失有多大，也还要等新的证据（本书的解读）。"
        "第五版所用的论文已经撤稿，NGFS 的下一版要换用新的方法。")
    signals = re.findall(r"& ([^&]*) \\\\$", tex_text()[tex_text().index("\\midrule"):tex_text().index("\\bottomrule")],
                         re.MULTILINE)
    assert len(signals) == 6 and all(signals), signals                          # every row names its signal


def takeaways(F, Y, Q):
    say("\\item 预测给出最可能的路径与误差范围，情景只说假定成立时会怎样；NGFS 说，情景既不是预言，也不是预测。")
    said("\\item 联合国 2024 年版里，撒哈拉以南非洲 2100 年人口的 95\\% 区间是 27.3 亿到 44.9 亿。生育率不变的方案是 93.4 亿，远在区间之外（本书的计算）。",
         2024, 2100, 95, pop(SSA, "Lower 95 PI", 2100), pop(SSA, "Upper 95 PI", 2100), pop(SSA, "Constant fertility", 2100))
    say("\\item 外推在结构变化时失败：汉森没有料到战后的繁荣，大缓和之后是金融危机，多数经济学家没有预见到 2021 年的通胀猛涨。")
    COVERED.append("多数经济学家没有预见到 2021 年的通胀猛涨")
    k = F["kl_retracted"]
    said("\\item NGFS 第五版的气候损失来自 Kotz 等人的论文，它在 2025 年 12 月 3 日撤稿；去掉乌兹别克斯坦一个国家，结果就会变。", k[1], 12, k[0])
    say("\\item Borio 与 Drehmann 说信贷与资产价格的缺口能预示银行危机，但远非完美。Rose 与 Spiegel 怀疑预警系统的准确。至今没有定论。")


def selfcheck(F, Y, Q):
    say("\\item 预测与情景有什么不同？各举一个本章的例子。")
    said("\\item 按例~\\ref{ex:outlook-debt}，利率 4\\%、增长率 5\\% 时，债务率为什么还在升？", float(R_) * 100, 5)
    say("\\item NGFS 第五版的气候损失，为什么比第四版高得多？后来出了什么事？", "\\item Borio 与 Drehmann 的指标漏掉了哪些国家？为什么？")
    said("\\item 汉森 1938 年的判断错在哪里？", 1938)


def answers(F, Y, Q):
    say("\\item 预测给出最可能的路径与误差，比如《经济预测摘要》；情景只说假定成立时会怎样，比如联合国的高、低方案与 NGFS 的情景（本书的概括）。")
    said("\\item 每年还有 3\\% 的基本赤字；债务率趋向$1.05\\times0.03/0.01=315\\%$（本书的推导）", float(DEFICIT) * 100,
         1 + float(GROWTH[0]), float(DEFICIT), float(GROWTH[0] - R_), limit(GROWTH[0]))
    k = F["kl_retracted"]
    said("\\item 换了 Kotz 等人的损失函数", )
    said("；这篇论文 2025 年 12 月 3 日撤稿", k[1], 12, k[0])
    say(f"\\item {countries('bd_missed')}，按第二种定义还有{countries('bd_swiss')}；那里的银行亏在国外的资产上，国内没有明显的失衡")
    say("\\item 他没有料到战后的繁荣，包括人口的迅速增长与技术的迅速进步（\\chref{ch:stagnation}）。")


def ending(F, Y, Q):
    said(LAST, F["be_date"][1])


# the numbers the text writes in Chinese words: (before, words, after) with the value, kept apart from said()'s phrases
CN = {"一成": 0.1, "三": 3, "四": 4, "七": 7, "六": 6, "两": 2, "半个": 0.5}


def wordnums(F, Y, Q):
    # the NGFS's four categories and seven scenarios, as the portal names them
    cats = {"ng_orderly": ("Orderly", "有序"), "ng_disorderly": ("Disorderly", "无序"),
            "ng_hothouse": ("Hot house world", "温室世界"), "ng_toolate": ("Too little, too late", "太少太迟")}
    scen = {"ng_nz": "Net Zero 2050", "ng_ld": "Low Demand", "ng_b2": "Below 2°C", "ng_dt": "Delayed Transition",
            "ng_ndc": "NDCs", "ng_fw": "Fragmented World", "ng_cp": "Current Policies"}
    for rid, (en, _) in cats.items():
        has(rid, en)
    for rid, en in scen.items():
        assert Q[rid] == en, rid
    names = "、".join(zh for _, zh in cats.values())
    say(f"分为{names}四类", f"& {names} &")
    t = tex_text()
    rows = len(re.findall(r"^\S+ & .* \\\\$", t[t.index("\\midrule"):t.index("\\bottomrule")], re.MULTILINE))
    arising = [k for k in meta()["sources"] if "Matters Arising" in version(k)]
    definitions = max(F["bd_broad"])
    assert F["bd_broad"] == [1, 2]
    half = float(variants()[(CHN, "High")][2].mean())
    for before, w, after, v in (
            ("略少于全部未偿住房抵押贷款的", "一成", "", F["be_10"][0] / 100),
            ("太少太迟", "四", "类", len(cats)),
            ("四类，共", "七", "个", len(scen)),
            ("NGFS 的", "七", "个情景", len(scen)),
            ("", "三", "年后，伯南克就在国会", F["be_date"][1] - 2004),
            ("下面把", "六", "条裂缝排开", rows),
            ("观察清单：", "六", "条裂缝", rows),
            ("的", "六", "行，每一行", rows),
            ("比中位方案多约", "半个", "孩子", round(half, 2)),
            ("《自然》登了", "两", "篇商榷", len(arising)),
            ("在样本内，", "三", "年之内", word("bd_three", "three")),
            ("银行危机有", "两", "种定义", definitions),
            ("里至少做了", "两", "项", word("bd_def2full", "two")),
            ("他们说，后", "两", "国已采取", word("bd_latter", "two"))):
        say(before + w + after)
        assert abs(CN[w] - v) < 1e-9, (w, CN[w], v)
    false = countries("bd_false")                                              # the false positives, from the quotation
    say("错报了" + false)
    assert len(re.split("、|与", false)) == word("bd_false", "three")


# the hedges of the sources, kept in every sentence of the text that carries the anchor: (row, English, Chinese, anchor)
HEDGES = (("be_contained", "seems likely", "看来很可能", "被控制住"),
          ("be_downside", "could", "可能", "往坏处看"), ("be_downside", "perhaps", "也许", "往坏处看"),
          ("bd_precede", "have tended to", "常在", "异常强劲的上涨"), ("bd_broad", "may be", "也许", "太窄"), ("bd_broadwhy", "may include", "可能", "预防性宣布"),
          ("ng_wide", "wide", "很宽", "置信区间"), ("rs_caveat", "only early", "只是", "早期证据"),
          ("bd_uncomfortable", "may be", "也许", "大得令人不安"), ("rs_spring", "may not adequately", "可能没有充分", "早春收集"),
          ("rs_measure", "seems", "看来", "解释 2008 年的危机"), ("rs_unrelated", "seems", "看来", "基本面无关"),
          ("rs_warning", "unlikely", "不大可能", "靠模型的预警系统"), ("nv_tipping", "cannot be excluded", "不能排除", "临界点"),
          ("ma_62", "roughly", "约低", "高排放"), ("ma_3x", "roughly", "约是此前", "此前类似估计"),
          ("ma_hold", "if historical relationships continue to hold", "若历史上的关系继续成立", "高排放"),
          ("be_10", "a bit less than", "略少于", "全部未偿住房抵押贷款"))


# words of the sources the text keeps (a sentence with the anchor keeps the Chinese words): negations, signs, terms
KEPT = (("be_juncture", "At this juncture", "就目前看", "次级市场的问题对整个经济"),
        ("be_climbed", "sharply", "急升", "这类贷款的拖欠率"), ("be_prime", "continue to perform well", "仍然良好", "固定利率贷款"),
        ("bd_timing", "precise", "精确的", "失衡什么时候逆转"), ("bd_timing", "impossible", "无法预料", "失衡什么时候逆转"),
        ("bd_longer", "the longer", "越久", "逆转的可能"), ("bd_longer", "the higher", "越大", "逆转的可能"), ("bd_onesided", "only information", "只用当时已有", "趋势只用"),
        ("bd_both", "both", "都超过", "各自的门槛"), ("bd_equityfail", "exclusively", "只用信贷与股价", "没有发出警告"),
        ("bd_equityfail", "fail", "没有发出警告", "只用信贷与股价"), ("bd_far", "far from perfect", "远非完美", "令人鼓舞"),
        ("bd_lowest", "performs best", "表现最好", "门槛取最低的"), ("bd_half", "regardless of the definition", "不论用哪种定义", "一半以上"),
        ("bd_half", "over", "以上", "不论用哪种定义"), ("bd_unqualified", "not an unqualified", "并非完全成功", "样本外的表现"),
        ("bd_judgment", "critical", "很关键", "判断的作用"), ("bd_uncomfortable", "for some", "对有些人来说", "大得令人不安"),
        ("rs_unable", "unable", "联系不上", "常被提到的原因"), ("rs_unable", "most", "多数", "常被提到的原因"),
        ("rs_skeptical", "skeptical", "怀疑", "否定结果"), ("rs_timing", "also", "还得", "危机的时间"),
        ("rs_sixty", "over", "多个", "可能的原因"), ("rs_contagion", "inappropriate", "不合适", "共同的冲击"),
        ("ht_complement", "complementary", "互补", "现有的办法"), ("ht_15", "no more than", "不超过", "贷款收入比"),
        ("ht_endog", "endogenously", "内生", "房价的周期"), ("gr_philly", "larger than", "还大", "费城联储"),
        ("ma_uzbek", "substantially", "在很大程度上", "乌兹别克斯坦一国"), ("ma_spatial", "underestimates", "低估", "地区之间的空间相关"),
        ("ma_insig", "insignificant", "不显著", "正确修正以后"), ("ma_insig", "properly corrected", "正确修正以后", "不显著"),
        ("kr_uzbek", "one country", "这一个国家", "乌兹别克斯坦 1995"), ("kr_1995", "inaccuracies", "有误", "1995"),
        ("kr_range", "increased", "变宽", "本世纪中叶"),
        ("kr_substantial", "too substantial", "改动太大", "一次更正"), ("kr_spatial", "also", "也考虑了", "作者改正了"), ("ng_neither", "neither", "既不是预言", "按它的说法"),
        ("ng_neither", "nor forecasts", "也不是预测", "按它的说法"), ("nv_aware", "aware", "要注意", "解读第五版"),
        ("nv_tipping", "more severe", "更严重", "临界点"), ("mm_ks", "tractable", "可行", "大规模问题"),
        ("ht_dampen", "dampen", "平抑", "贷款收入比"),
        # added in the review of 2026-12-18
        ("be_flat", "contributed to", "一个原因", "更难再融资"),
        ("bd_twenty", "incorrectly", "错报了危机", "每发出"), ("bd_def2full", "at least two", "至少", "购买资产与注资"),
        ("bd_noise", "increase substantially", "高了许多", "错报与报对之比"), ("bd_noise", "small sample", "样本小", "错报与报对之比"),
        ("bd_noise", "Inevitably", "在所难免", "错报与报对之比"), ("rs_onlyone", "only one", "只有", "股市的涨幅"),
        ("rs_onlyone", "robust", "稳健", "股市的涨幅"), ("rs_realestate", "surprising", "意外", "房地产价格涨了多少"),
        ("rs_realestate", "fail to perform well", "表现不好", "房地产价格涨了多少"),
        ("bd_addressed", "not fully resolved", "不能完全解决", "国际银行统计"),
        ("bd_crossrisk", "considerably higher", "高得多", "债权风险"), ("bd_crossrisk", "partly", "部分解释", "债权风险"),
        ("bd_crossrisk", "failed to predict", "漏报的", "债权风险"),
        ("bd_latter", "already taken", "已采取了", "国已采取"), ("bd_latter", "without meeting", "没有达到", "国已采取"),
        ("gr_timely", "control for timeliness", "扣除公布早晚", "硬数据的作用"), ("gr_timely", "sizeable", "相当大", "硬数据的作用"),
        ("ng_chronic", "(chronic) physical risk", "慢性物理风险", "新函数让"), ("ng_chronic", "significantly increased", "大大增加", "新函数让"),
        ("ng_baseline", "without climate change", "没有气候变化的基准", "这些损失要对照"),
        ("ng_growth", "all scenarios", "各情景都", "比现在的水平"), ("ng_growth", "foresee growth", "有增长", "比现在的水平"),
        ("ng_loss", "Net Zero 2050", "净零 2050", "第四版里"), ("ng_loss", "Current Policies", "现行政策", "第四版里"),
        ("ma_62", "central estimate", "中心估计", "高排放"), ("ht_housing", "model", "在模型里", "贷款收入比"),
        ("nv_next", "to be published", "定在", "下一版长期情景"),
        ("bd_far", "far from perfect", "远非完美", "缺口能预示银行危机"),
        ("ma_uzbek", "predicted impacts of climate change", "原文预测的气候变化影响", "乌兹别克斯坦一国"),
        ("ma_spatial", "subnational", "国内地区之间", "低估了不确定性"))


def hedges(F, Y, Q):
    sentences = re.split(r"(?<=[。？！])|\n", tex_text())
    bad = []
    for rid, en, zh, anchor in HEDGES + KEPT:
        has(rid, en)
        hits = [s for s in sentences if anchor in s]
        if not hits:
            bad.append((rid, anchor, "no sentence"))
        bad += [(rid, zh, s) for s in hits if zh not in s]
    for b in bad:
        print("   ", b)
    assert not bad, f"{len(bad)} hedges or words lost"
    print(f"ok {len(HEDGES)} hedges and {len(KEPT)} other words of the sources kept")


def headings(F, Y, Q):
    for s in ("预测与情景", "预测为什么常常失败", "六条裂缝", "宏观方法的新方向", "争论：危机能不能事先看出来", "今天还剩什么"):
        say(f"\\section{{{s}}}")


# ---------------------------------------------------------------------------------------------------
# 5. The figure (figsrc/fig_ch84.py imports this)
@lru_cache(maxsize=None)
def wpp_figure() -> dict:
    """For Sub-Saharan Africa and China, 2024-2100, in 亿: the medium variant, the bounds of the 80 and 95 per cent
    intervals, the high and low variants and the constant-fertility variant."""
    out = {}
    for loc in (SSA, CHN):
        d = {v: series(loc, v).loc[2024:2100] / YI for v in ("Medium", "Lower 80 PI", "Upper 80 PI", "Lower 95 PI",
                                                               "Upper 95 PI", "High", "Low", "Constant fertility")}
        out[loc] = d
    return out


def figures_data() -> None:
    d = wpp_figure()
    for loc, s in d.items():
        assert all(len(v) == 77 for v in s.values()), loc
        assert (s["Lower 95 PI"] <= s["Lower 80 PI"]).all() and (s["Lower 80 PI"] <= s["Medium"] + 1e-6).all()
        assert (s["Medium"] <= s["Upper 80 PI"] + 1e-6).all() and (s["Upper 80 PI"] <= s["Upper 95 PI"]).all()
    assert d[SSA]["Constant fertility"].max() < 100 and d[CHN]["High"].max() < 16
    print(f"ok the data of the figure: {len(d)} panels of {len(d[SSA]['Medium'])} years")


# ---------------------------------------------------------------------------------------------------
# 6. The book
# what other chapters tell: (words of this chapter, chapter where it is told, words there)
EVENTS = [(GUIDE, "ch83_longarcs", GUIDE),
          ("伯南克（Ben Bernanke，1953— ）", "ch62_moderation", "伯南克（Ben Bernanke，1953— ）"),
          ("汉森（Alvin H. Hansen，1887—1975）", "ch70_stagnation", "汉森（Alvin H. Hansen，1887—1975）"),
          ("布兰查德（Olivier Blanchard，1948 年生）", "ch74_inflation21", "布兰查德（Olivier Blanchard，1948 年生）"),
          ("古德哈特（Charles Goodhart，1936 年生）", "ch79_demography", "古德哈特（Charles Goodhart，1936 年生）"),
          ("阿吉翁（Philippe Aghion，1956 年生）", "ch79_demography", "阿吉翁（Philippe Aghion，1956 年生）"),
          ("《经济预测摘要》", "ch80_evidence", "《经济预测摘要》"),
          ("期限溢价", "ch82_assetprices", "\\textbf{期限溢价回来了。}"), ("期限溢价", "ch03_prices", "\\textbf{期限溢价}（term premium）")]
# the chapters this chapter names, with their files
LATER = {"ch:stagnation": "ch70_stagnation", "ch:fiscaldominance": "ch75_fiscaldominance", "ch:demography": "ch79_demography",
         "ch:evidence": "ch80_evidence", "ch:gfc": "ch64_gfc", "ch:moderation": "ch62_moderation",
         "ch:inflation21": "ch74_inflation21", "ch:ratex": "ch48_ratex", "ch:budget": "ch50_budget",
         "ch:assetprices": "ch82_assetprices", "ch:hierarchy": "ch76_hierarchy", "ch:endogenous": "ch56_endogenous",
         "ch:fragmentation": "ch78_fragmentation", "ch:heterogeneity": "ch71_heterogeneity"}
# the chapters that point here
POINTERS = ("parts",)
# the persons of this chapter with their dates: their first mention (as a person) gives them
PERSONS = (("伯南克", "伯南克（Ben Bernanke，1953— ）"), ("汉森", "汉森（Alvin H. Hansen，1887—1975）"),
           ("布兰查德", "布兰查德（Olivier Blanchard，1948 年生）"), ("古德哈特", "古德哈特（Charles Goodhart，1936 年生）"),
           ("阿吉翁", "阿吉翁（Philippe Aghion，1956 年生）"))


def book(F, Q):
    """Life dates and what other chapters tell."""
    t = tex_text()
    for here, ch, there_ in EVENTS:
        assert here in t, here
        assert there_ in chapter(ch), (ch, there_)
    assert chapter("ch83_longarcs").rstrip().endswith(GUIDE)
    named = set(re.findall(r"\\chref\{(ch:[^}]+)\}", t)) | set(re.findall(r"\\nameref\{(ch:[^}]+)\}", t))
    assert named == set(LATER), sorted(named ^ set(LATER))
    for label, ch in LATER.items():
        assert f"\\label{{{label}}}" in (ROOT / "zh" / f"{ch}.tex").read_text(encoding="utf-8"), (label, ch)
    for ch in POINTERS:
        assert re.search(r"\\(?:chref|ref|nameref)\{ch:outlook\}", chapter(ch)), ch
    body = t[t.index("\\end{chapterguide}"):]
    body = re.sub(r"\\begin\{deeper\}\[史料说明\].*?\\end\{deeper\}", "", body, flags=re.DOTALL)
    body = re.sub(r"\\(?:sub)*section\{[^}]*\}", lambda m_: " " * len(m_.group(0)), body)
    for name, words in PERSONS:
        assert body.count(words) == 1, name
        assert body.index(name) == body.index(words), name             # the first mention gives the dates
    # the Latin-script authors carry no dates
    for name in ("Borio", "Drehmann", "Rose", "Spiegel", "Haldane", "Turrell", "Giannone", "Reichlin", "Small", "Maliar",
                 "Winant", "Kotz", "Levermann", "Wenz", "Bearpark", "Hogan", "Hsiang", "Schötz", "Acemoglu", "Bunel",
                 "Pradhan", "Bertaut", "Gopinath", "Neiman", "Kaplan", "Moll", "Violante", "Fernald", "Stock", "Watson",
                 "Simon", "Krusell", "Smith", "Auclert"):
        assert name in t, name
        assert not re.search(re.escape(name) + r"（[^）]*(?:年生|\d{4}—\d{4}|生卒年)", t), name
    print(f"ok {len(EVENTS)} statements of other chapters, {len(LATER)} other chapters named, {len(POINTERS)} chapters "
          f"point here, {len(PERSONS)} persons first named with their dates")


# the bibliography item of each document of the snapshots
ITEM_OF = {"bern07_84": "bernanke2007jec", "bd09_84": "bd2009", "rs09_84": "rs2009", "ht17_84": "ht2017",
           "grs05_84": "grs2005", "mmw21_84": "mmw2021", "ngfsov_84": "ngfs2024", "ngfsportal_84": "ngfs2026",
           "ngfsv_84": "ngfs2026", "kotz24_84": "klw2024", "kotzret_84": "klw2025", "bhh25_84": "bhh2025",
           "schotz25_84": "schotz2025"}
DATA_OF = {WPP: "unwpp2024"}
# the works of other chapters' blocks this chapter cites, with what this chapter uses of them
OTHERS = {"loc28": "第 84 章", "unwpp2024": "第 84 章"}
OWN = set(ITEM_OF.values())


def runs(ps, fmt=str) -> str:
    """'2、7、8、25、26' from page numbers: ranges joined by '—', two neighbours by '、'."""
    keys = sorted(set(ps))
    out, rs = [], []
    for p in keys:
        if rs and p == rs[-1][1] + 1:
            rs[-1][1] = p
        else:
            rs.append([p, p])
    for a, b in rs:
        out.append(fmt(a) if a == b else f"{fmt(a)}{'、' if b == a + 1 else '—'}{fmt(b)}")
    return "、".join(out)


def pages(src: str, which: int, pat: str = r"p\. (-?\d+) \(PDF p\. (\d+)\)") -> list[int]:
    """The printed (which=1) or PDF (which=2) pages of the rows of a PDF."""
    ps = []
    for r in _own().itertuples():
        if r.file != src:
            continue
        m_ = re.fullmatch(pat, r.juan)
        if m_:
            ps.append(int(m_.group(which)))
    return ps


def unnumbered(src: str) -> list[int]:
    return [int(m_.group(1)) for r in _own().itertuples() if r.file == src
            for m_ in [re.fullmatch(r"unnumbered \(PDF p\. (\d+)\)", r.juan)] if m_]


def page_list(src: str) -> str:
    """What the bibliography says of the pages of a document."""
    front = unnumbered(src)
    head = f"不编页码的 PDF 第 {runs(front)} 页与" if front else ""
    printed, pdf = pages(src, 1), pages(src, 2)
    off = OFFSETS[src]
    if off == 0:
        return f"{head}第 {runs(printed)} 页（印刷页码与 PDF 页码相同）"
    return f"{head}第 {runs(printed)} 页（PDF 第 {runs(pdf)} 页；印刷页码 = PDF 页码 {'+' if off >= 0 else '−'} {abs(off)}）"


BIB = Path(os.environ.get("CH84_BIB", ROOT / "references_zh.tex"))


@lru_cache(maxsize=None)
def block() -> tuple[str, dict[str, str], dict[str, str]]:
    """The bibliography block of Chapter 84, its items and all items of the bibliography."""
    bib = BIB.read_text(encoding="utf-8")
    start = bib.index("% ---- 第 84 章")
    following = re.search(r"^% ---- (?:第 \d+ 章|附录)", bib[start + 1:], re.MULTILINE)
    end = start + 1 + following.start() if following else bib.index("\\end{thebibliography}")
    text = bib[start:end]
    assert bib.index("% ---- 第 83 章") < start
    items = {m_.group(1): m_.group(2) for m_ in re.finditer(r"\\bibitem\{([^}]+)\}(.*)", text)}
    allitems = {m_.group(1): m_.group(2) for m_ in re.finditer(r"\\bibitem\{([^}]+)\}(.*)", bib)}
    keys = re.findall(r"\\bibitem\{([^}]+)\}", bib)
    assert len(keys) == len(set(keys)), "a key is used twice"
    for k, body in items.items():
        assert not re.search(r"(?<!\\)%", body), k                     # a % in a URL must be written \%
        assert body.count("（") == body.count("）") and body.count("{") == body.count("}"), k
    return text, items, allitems


def unescape(s: str) -> str:
    return re.sub(r"\\([$%&_#~])", r"\1", re.sub(r"\\url\{([^}]*)\}", r"\1", s)).replace("--", "-")


def witnesses(F, Q):
    """The licences and the bibliography block of the chapter."""
    m = meta()
    lic = m["license"]
    for words in ("row frb_public of latamdebt_facts", "row bb_excerpts of digitalmoney77_facts", "© Bank of England 2017",
                  "© 2021 Elsevier B.V. All rights reserved.", "© NGFS", "©2026 Banque de France",
                  "Creative Commons Attribution 4.0 International License", "© 2026 Springer Nature Limited",
                  "no figure, table or number series of the scenarios is reproduced"):
        assert words in lic, words
    assert "@" not in str(m)
    for words in ("each PDF quotation was found on the one PDF page its juan column gives", "printed page = PDF page + 28",
                  "printed page = PDF page + 75"):
        assert words in m["notes"], words
    wm = load_snapshot(WPP)[1]
    for words in ("each country's total fertility rate held at its level of 2023", "half a child below or above"):
        assert words in wm["series"], words
    text, items, allitems = block()
    assert FETCH in unescape(text)
    for name in ("outlook84\\_facts", "outlook84\\_wpp"):
        assert name in text, name
    assert f"共 {len(items)} 条" in text
    assert set(items) == OWN, sorted(set(items) ^ OWN)
    for key in OWN - {"klw2024", "klw2025"}:
        assert "只短引" in items[key], key
    for key in ("klw2024", "klw2025"):
        assert "知识共享署名 4.0 国际许可（CC BY 4.0）" in items[key], key
    for key in ("bd2009", "rs2009", "ht2017", "grs2005", "mmw2021"):
        assert "致谢与所属机构不引" in items[key], key
    d, k = F["kl_published"], F["kl_retracted"]
    has("kl_published", "April"), has("rs_severity", "do not account for")
    assert f"{d[1]:.0f} 年 4 月 {d[0]:.0f} 日发表，{k[1]:.0f} 年 12 月 {k[0]:.0f} 日撤稿" in items["klw2024"]
    # every document is named by its URL and SHA-256
    for key, s in m["sources"].items():
        body = allitems[ITEM_OF[key]]
        assert unescape(s["url"]) in unescape(body), key
        assert s["sha256"] in body, key
    for name, item in DATA_OF.items():
        for key, s in load_snapshot(name)[1]["documents"].items():
            body = allitems[item]
            assert unescape(s["url"]) in unescape(body), key
            assert s["sha256"] in body, key
    # the pages of each PDF, as the snapshot's rows have them
    for src in OFFSETS:
        want = page_list(src)
        assert want in allitems[ITEM_OF[src]], (src, want)
    # the other chapters' items say what this chapter uses
    for item, words in OTHERS.items():
        assert words in allitems[item], item
    cited = {k.strip() for c in re.findall(r"\\cite\{([^}]+)\}", tex_text()) for k in c.split(",")}
    assert cited <= set(allitems), sorted(cited - set(allitems))
    own = set(items)
    others = cited - own
    assert others == set(OTHERS), sorted(others ^ set(OTHERS))
    assert own <= cited, sorted(own - cited)
    print(f"ok {len(cited)} works cited, {len(items)} in the bibliography block of Chapter 84")


MARKERS = {"本书的解读": 23, "本书的计算": 16, "本书的概括": 12, "本书的解释": 8, "本书的设定": 7, "本书的核对": 4,
           "本书的整理": 1, "本书的推导": 2, "本书的教学输入": 1}
KEY_TERMS = (("预测", "forecast"), ("预测区间", "prediction interval"), ("情景", "scenario"), ("损失函数", "damage function"),
             ("基于主体的模型", "agent-based model"), ("实时预测", "nowcasting"), ("深度学习", "deep learning"))


def counts() -> None:
    """The editor's limits: “不能” at most about ten; the forbidden words; the debate left open; the boxes."""
    t = tex_text()
    main_ = re.sub(r"\\begin\{deeper\}\[史料说明\].*?\\end\{deeper\}", "", t, flags=re.DOTALL)
    n = t.count("不能")
    print(f"ok “不能” {n} times")
    assert n <= 10, n
    for words in ("没能取得", "没有取得", "没有读到", "没有读", "无法访问", "只读到", "查不到", "没有查到", "没有查清"):
        assert words not in main_, words                                      # only in the 史料说明
    for bad in ("这一节回答", "不是因为", "详见", "\\textsc", "\\underline", "\\clearpage", "值得注意", "如前所述"):
        assert bad not in t, bad
    assert not re.search(r"(?<![意看])见\\(?:chref|secref|figref|tabref|exref|eqref)", t)
    assert "图~\\ref" not in t                                   # figures by \figref
    # pointers to other chapters only as "X 是\chref{…}的题目", "\chref{…}讲过" or "\chref{…}的…"
    for m_ in re.finditer(r"\\chref\{[^}]+\}", main_):
        after = main_[m_.end():m_.end() + 8]
        before = main_[max(0, m_.start() - 12):m_.start()]
        ok = (after.startswith("讲过") or after.startswith("的") or after.startswith("\\enspace") or after.startswith("）")
              or after.startswith("，本书") or "是" in before[-2:])
        assert ok, main_[max(0, m_.start() - 20):m_.end() + 12]
    for box in re.findall(r"\\begin\{compare\}.*?\\end\{compare\}", t, flags=re.DOTALL):
        assert "\\chref" not in box, box[:60]
    # documents are not the subjects of sentences: the author is named
    for bad in ("报告说", "演讲说", "演说说", "论文说", "书里说", "表说", "表注说", "注说", "网页说", "网站说", "备忘录说",
                "新闻稿说", "记录说", "讲话说", "摘要说", "讲稿说", "综述说", "文档说", "工作簿说", "脚注说", "手册说",
                "声明说", "信说", "评述说", "公报说", "序言说", "法令说", "决定说", "通知说", "文章说", "统计说", "计划说",
                "数据显示", "调查显示", "正文说", "演讲里写", "条约说", "年报说", "报告提出", "法令要求", "报告用",
                "幻灯片说", "证词说", "数据就是", "方案说", "调查说", "指引说", "专栏说", "工作论文说", "纪要说",
                "检讨说", "问答说", "图注说", "回应说", "评论说明", "表里说", "记者会说", "模型显示", "博客说",
                "工作簿给", "论文估计", "图显示", "统计量表明", "公告说", "文件说", "解读说", "附注说", "报道说",
                "摘要显示", "报告显示", "框架说", "回顾说", "意见说", "结论说", "页面说", "简报说", "附件说",
                "前言说", "短文说", "序列显示", "预测显示", "研究显示", "研究表明", "模型表明", "模型证实", "回归显示",
                "结果显示", "文章的结论是", "档案显示", "季度评论说", "附录说", "导言说", "专刊说", "式说", "概览说",
                "说明说", "提醒说", "撤稿说明说"):
        assert bad not in t, bad
    for bad in ("的一方可以说", "一方可以回应", "可以这样回应"):
        assert bad not in t, bad
    frame = re.compile(r"按[^，。；“”]{0,40}?的(?:说法|转述|解释|估计|叙述|描述|判断|概括|统计|数|记录|计算|整理|表|指数|数据库|定义|分类|综述|数据|区分|说明|模型|汇率|大事记|写法|口径|年表|设定|参数|预计|序列|工作簿|审计|数字|规定|名单|分法|框架|回顾|年报|解读|汇总|估算|问答|进展报告|白皮书|看法|讲稿|新闻稿|报告|列举|档案|基准|预测|日度数据|结果|月平均|研究|撤稿说明|例子|中位方案)")
    for s in re.split(r"(?<=[。？！])|\n", main_):
        assert len(frame.findall(s)) <= 1, s
    # the debate is left open, each side with its own reply
    part = main_[main_.index("\\section{争论"):main_.index("\\section{今天还剩什么}")]
    assert re.search(r"至今没有定论。\s*$", part.rstrip()), part[-120:]
    assert "两方各有回应" in part and "Borio 与 Drehmann 在同一篇文章里也说" in part and "Rose 与 Spiegel 在同一篇论文里也说" in part
    assert "一方说" in part and "另一方说" in part and "已经" not in part
    for words, k in MARKERS.items():
        assert t.count(words) == k, (words, t.count(words))
    for s in re.split(r"(?<=[。？！])|\n", main_):
        if s.startswith("\\guideprereq{"):
            continue
        if s.startswith("\\cmprow{"):
            assert all(cell.count("；") <= 1 for cell in s.split("}{")), s
            continue
        assert s.count("；") <= 1, s
    assert t.count("\\begin{compare}") == 2 and t.count("\\begin{case}") == 1 and t.count("\\begin{pitfall}") == 0
    assert t.count("\\cmpsum{") == 2
    raw = TEX.read_text(encoding="utf-8")
    assert len(re.findall(r"\\end\{compare\}\n% 据: ", raw)) == 2 and len(re.findall(r"\\end\{case\}\n", raw)) == 1
    # the compare boxes come after the terms and facts they use
    assert t.index("\\textbf{预测区间}") < t.index("\\begin{compare}{预测与情景}")
    assert t.index("\\textbf{情景}") < t.index("\\begin{compare}{预测与情景}")
    assert t.index("大缓和（Great Moderation）") < t.index("\\begin{compare}{外推与结构变化}")
    assert t.count("\\begin{deeper}[史料说明]") == 1 and t.count("\\begin{deeper}") == 1
    assert t.count("\\begin{keyeq}") == 0 and t.count("\\begin{equation}") == 0 and t.count("\\begin{align}") == 0
    assert t.count("\\begin{example}") == 1 and t.count("\\fig{") == 1 and t.count("\\begin{table}") == 1
    assert "{fig:outlook_wpp}" in t and "\\figref{fig:outlook_wpp}" in t
    assert "\\label{tab:outlook-watch}" in t and t.count("\\tabref{tab:outlook-watch}") == 2
    assert "\\label{ex:outlook-debt}" in t and t.count("\\ref{ex:outlook-debt}") == 2
    assert "\\eqref{eq:budget-dynamics}" in t
    body = t[t.index("\\end{chapterguide}"):]
    body = re.sub(r"\\(?:sub)*section\{[^}]*\}", lambda m_: " " * len(m_.group(0)), body)
    for term, en in KEY_TERMS:
        bold = f"\\textbf{{{term}}}（{en}）"
        assert t.count(bold) == 1, bold
        assert body.index(term) == body.index(bold) + len("\\textbf{"), term
    # the colours of the caption (STYLE §7): population is OUTPUT (green), the second series AMBER, references grey
    for words in ("绿色实线是中位方案", "深浅两层绿色的带", "琥珀色虚线是高方案与低方案", "灰色点线是生育率不变的方案"):
        assert words in t, words
    for bad in ("蓝色", "紫色", "橙色", "红色"):
        assert bad not in t, bad
    # institutions and terms explained at their first use
    for unit, words in (("NGFS", "是各国央行与监管者为气候风险组成的网络"), ("$r-g$", "$r-g$是利率减去增长率"),
                        ("损失函数", "即气候变化与 GDP 损失之间的关系"), ("基于主体的模型", "不解出均衡"),
                        ("实时预测", "本季度的 GDP 还没公布"), ("预测区间", "实际值按模型有 95"),
                        ("物理风险", "物理风险是气候变化本身带来的风险"), ("硬数据", "硬数据指生产、就业这类统计"),
                        ("碎片化", "把世界贸易体系分裂成几个互相隔开的贸易集团"), ("实际关税率", "按关税收入除以进口额")):
        assert words in body and body.index(words) <= body.index(unit) + 300, unit      # the guide only names them
    print("ok " + "，".join(f"{w_} {t.count(w_)}" for w_ in MARKERS))


def main() -> None:
    df = _rows()
    F, Y, Q = facts(), years(), quotes()
    check_readings(df)
    check_text()
    for part in (guide, opening, forecast, failures, cracks, case, ai, climate, table, methods, debate, sources_box,
                 legacy, takeaways, selfcheck, answers, ending, headings, wordnums, hedges):
        part(F, Y, Q)
    arithmetic()
    figures_data()
    book(F, Q)
    witnesses(F, Q)
    counts()
    coverage()
    anchors(str(TEX), set(df["id"]), script=Path(__file__))


if __name__ == "__main__":
    main()
