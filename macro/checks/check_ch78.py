"""Chapter 78 (关税、碎片化与供给冲击): every number and every quotation in zh/ch78_fragmentation.tex.

    python3 checks/check_ch78.py

Inputs:
  fragmentation78_facts     quotations of the chapter's sources with their page: Executive Orders 14257 (2 April 2025)
                            and 14266 (9 April 2025) and Proclamation 11012 (20 February 2026) in the Federal Register;
                            the Supreme Court's slip opinion in Learning Resources, Inc. v. Trump (20 February 2026);
                            the speeches of Powell (22 August 2025), Waller (17 July 2025) and Barr (9 October 2025) and
                            the Board's biographies of Waller and Barr; Nelson's FEDS paper 2025-037; Amiti, Redding and
                            Weinstein's CEP Discussion Paper 1603 (2019); Gopinath and Neiman's BFI Working Paper
                            2025-151; Alfaro and Chor's Jackson Hole paper (2023); the WTO's World Trade Report 2023
                            (section A); the Council of Economic Advisers' note of July 2025; Lagarde's speech of 30
                            September 2025; the statistical communique of China's National Bureau of Statistics for
                            2025; the Library of Congress's records of Waller, Kavanaugh and Barr.
  fragmentation78_trade     U.S. trade in goods with the world, China, Mexico and Vietnam (Census Bureau), monthly and
                            annual, 2016 to October 2026
  fragmentation78_customs   customs duties of the Monthly Treasury Statement (table 4), gross, refunds and net,
                            October 2016 to November 2026
  fragmentation78_dollar    the Federal Reserve's nominal broad dollar index, monthly, January 2016 to November 2026
                            data/fetch/fragmentation78.py fetches the documents, builds the three data snapshots and
                            checks each quotation (a PDF's on its page)
  zh/...                    the statements of other chapters that this chapter repeats (EVENTS, told()); the chapters
                            that point here (POINTERS)

This script

1. reads the numbers of every row of fragmentation78_facts from its quotation by the rules of READINGS (or every
   figure, ALL) and compares them with the value column;
2. checks that the text quotes nothing word for word (no “…”, except the goal of the guide that Chapters 47 and 55
   repeat);
3. checks each number of the text with said(): the phrase is in the text and each number is the value of a row, a
   number another chapter prints, a number of the data snapshots or a result of the book's examples; every Arabic
   number of the text must lie in a phrase said() read (coverage()); every chain a = b of plain arithmetic in the
   text's math holds (arithmetic());
4. checks the three examples (the pass-through of the tariffs on China; a tariff in the model of Chapter 37; a tariff
   at once and in steps), the data of the figures (figsrc/fig_ch78.py imports them from here), the dates, the life
   dates, what other chapters tell, the licences and the bibliography block;
5. lists the rows no "% 据:" anchor of the text names (common.anchors).

Set CH78_TEX to a scratch copy of the chapter to run the checks on it (mutation tests).
"""
from __future__ import annotations
import datetime as dt
import os
import re
import unicodedata
from fractions import Fraction
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from common import ROOT, anchors, load_snapshot, quoted

TEX = Path(os.environ.get("CH78_TEX", ROOT / "zh" / "ch78_fragmentation.tex"))   # a scratch copy for mutation tests
GUIDE = "全球分工倒退时，通胀与增长会怎样？"                                     # Chapter 77's last words
NEXT = "老龄化会推高还是压低通胀与利率？AI 能不能扭转生产率的放缓？"             # Chapter 79's guide question
GOAL = "讨论供给冲击频繁时，货币政策“看穿冲击”的条件。"                        # Chapters 47 and 55 repeat it
FETCH = "data/fetch/fragmentation78.py"
SNAP = "fragmentation78_facts"
MONTHS = {"January": 1, "February": 2, "March": 3, "April": 4, "May": 5, "June": 6, "July": 7, "August": 8,
          "September": 9, "October": 10, "November": 11, "December": 12}
# the numbers some quotations write in words
WORDS = {"two": 2, "four": 4, "five": 5, "six": 6, "one hundred": 100, "one-third": Fraction(1, 3),
         "three-tenths": Fraction(3, 10)}


# ---------------------------------------------------------------------------------------------------
# Loaders
def num(s: str) -> float:
    """A number of the value column: '7', '-19.5' or a fraction '1/3'."""
    return float(Fraction(s)) if "/" in s else float(s)


@lru_cache(maxsize=None)
def _rows() -> pd.DataFrame:
    """The rows of fragmentation78_facts."""
    df, m = load_snapshot(SNAP, dtype=str, keep_default_na=False)
    assert m["used_in"] == [78] and m["fetch"] == FETCH and m["retrieved"] == "2026-12-17"
    out = df.assign(snapshot=SNAP)
    assert out["id"].is_unique, out["id"][out["id"].duplicated()].tolist()
    return out


def _own() -> pd.DataFrame:
    return _rows()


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


def month(rid: str, name: str) -> int:
    """The number of the month the quotation of row rid names in words."""
    has(rid, name)
    return MONTHS[name]


def word(rid: str, name: str) -> float:
    """The number the quotation of row rid writes in words."""
    has(rid, name)
    return float(WORDS[name])


@lru_cache(maxsize=None)
def _notes() -> dict[str, str]:
    return {r.id: r.note for r in _rows().itertuples()}


def note(rid: str) -> str:
    return _notes()[rid]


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
# The data: trade in goods, customs duties, the dollar
def _data(name: str) -> tuple[pd.DataFrame, dict]:
    df, m = load_snapshot(name)
    assert m["used_in"] == [78] and m["fetch"] == FETCH and m["retrieved"] == "2026-12-17", name
    assert "@" not in str(m)
    return df, m


@lru_cache(maxsize=None)
def trade() -> pd.DataFrame:
    """partner, year, month ('1'...'12' or 'total'), exports, imports (millions of dollars)."""
    df, m = _data("fragmentation78_trade")
    assert "millions of U.S. dollars on a nominal basis, not seasonally adjusted" in m["series"]
    assert "The year 2026 runs from January to October" in m["notes"]
    df = df.astype({"partner": str, "month": str})
    assert set(df["partner"]) == {"World", "China", "Mexico", "Vietnam"}
    assert sorted(set(df["year"])) == list(range(2016, 2027))
    for (p, y), g in df.groupby(["partner", "year"]):
        months = g[g["month"] != "total"]
        assert len(months) == (10 if y == 2026 else 12) and (g["month"] == "total").sum() == 1, (p, y)
        for col in ("exports", "imports"):                            # details may not equal totals: within 1
            assert abs(months[col].sum() - g.loc[g["month"] == "total", col].iloc[0]) < 1.0, (p, y, col)
    return df


def total(partner: str, year: int, col: str = "imports") -> float:
    """The TOTAL row of the year (January to October for 2026), millions of dollars."""
    df = trade()
    r = df[(df["partner"] == partner) & (df["year"] == year) & (df["month"] == "total")]
    assert len(r) == 1, (partner, year)
    return float(r[col].iloc[0])


def share(partner: str, year: int) -> float:
    """The partner's share (%) of U.S. imports of goods."""
    return 100 * total(partner, year) / total("World", year)


def deficit(partner: str, year: int) -> float:
    """The U.S. deficit in goods with the partner, 100 million dollars (亿美元)."""
    return (total(partner, year) - total(partner, year, "exports")) / 100


@lru_cache(maxsize=None)
def world_imports() -> pd.Series:
    """'YYYY-MM' -> U.S. imports of goods from the world in the month, millions of dollars."""
    df = trade()
    w = df[(df["partner"] == "World") & (df["month"] != "total")]
    return pd.Series(w["imports"].to_numpy(), index=[f"{y}-{int(m):02d}" for y, m in zip(w["year"], w["month"])])


@lru_cache(maxsize=None)
def customs() -> pd.DataFrame:
    """'YYYY-MM' -> gross receipts, refunds and net receipts of customs duties (dollars)."""
    df, m = _data("fragmentation78_customs")
    assert "Customs Duties" in m["source"] and "table 4" in m["source"]
    assert "Refunds are reported separately and the net is gross less refunds" in m["notes"]
    df = df.set_index("month")
    assert df.index[0] == "2016-10" and df.index[-1] == "2026-11" and len(df) == 122
    assert (abs(df["gross"] - df["refund"] - df["net"]) < 0.01).all()
    return df


def receipts(year: int) -> float:
    """Gross customs receipts in the calendar year, 100 million dollars."""
    c = customs()
    return float(c.loc[[f"{year}-{m:02d}" for m in range(1, 13)], "gross"].sum()) / 1e8


def rate_year(year: int) -> float:
    """The book's effective tariff rate of a calendar year (%): gross receipts over imports from the world."""
    return 100 * receipts(year) * 1e8 / (total("World", year) * 1e6)


def rate_month(ym: str) -> float:
    """The book's effective tariff rate of a month (%)."""
    return 100 * float(customs().loc[ym, "gross"]) / (float(world_imports()[ym]) * 1e6)


def refunds(year: int, months: range) -> float:
    """Refunds of customs duties over the months, 100 million dollars."""
    return float(customs().loc[[f"{year}-{m:02d}" for m in months], "refund"].sum()) / 1e8


@lru_cache(maxsize=None)
def dollar() -> pd.Series:
    """'YYYY-MM' -> the nominal broad dollar index, monthly average."""
    df, m = _data("fragmentation78_dollar")
    assert "JRXWTFB_N.M" in m["series"] and "A higher index is a stronger dollar" in m["notes"]
    s = df.set_index("month")["broad"]
    assert s.index[0] == "2016-01" and s.index[-1] == "2026-11" and len(s) == 131
    return s


def change(a: float, b: float) -> float:
    return 100 * (b / a - 1)


def mid(ym: str) -> float:
    """'2025-04' -> the fractional year at the middle of the month."""
    y, m = map(int, ym.split("-"))
    return y + (m - 0.5) / 12


# ---------------------------------------------------------------------------------------------------
# 1. Readings of the quotations
FIGURES = re.compile(r"((?<![\w)%.,])[-−])?(\d[\d,]*(?:\.\d+)?|\.\d+)")


def figure(s: str) -> float:
    """'7,170', '.27', '-0.4', '−0.75' and full-width digits."""
    return float(unicodedata.normalize("NFKC", s).replace(",", "").replace("−", "-"))


HOW = {"num": figure, "word": lambda s: float(WORDS[s])}
# id -> [(phrase, how)], in order. A phrase 'context|word' is searched from the end of the previous match and read from
# `word`. The rows that write numbers in words, and the rows whose quotation prints a heading number of the tariff
# schedule (9903.01.63) that is not a number of the story.
READINGS: dict[str, list[tuple[str, str]]] = {
    "arw_waves": [("2018", "num"), ("in |six", "word")],
    "sco_two": [("plaintiffs—|two", "word")],
    "sco_vos": [("plaintiffs—|five", "word"), ("and |12", "num")],
    "gn_others": [("by |two", "word")],
    "ac_vn2": [("a |two", "word")],
    "ac_upstream": [("past |five", "word")],
    "pw_four": [("than |four", "word")],
    "wl_third": [("about |one-third", "word")],
    "wl_03": [("about |10", "num"), ("inflation |three-tenths", "word")],
    "gn_100yr": [("In |2025", "num"), ("over |one hundred", "word")],
    "eo66_84del": [("deleting ‘‘|84", "num")],
}


@lru_cache(maxsize=None)
def ALL() -> tuple[str, ...]:
    """The rows that read every figure they print: the rows with values that READINGS does not name."""
    return tuple(r.id for r in _own().itertuples() if r.value and r.id not in READINGS)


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


N_QUOTED = 120
# printed page = PDF page + offset
OFFSETS = {"eo14257_78": 15040, "eo14266_78": 15624, "p11012_78": 9338, "nelson_78": -2, "arw_78": -2, "gn_78": -1,
           "ac_78": -1, "cea_78": -1, "wto_78": 15}
# the slip opinion: each part is paged from 1; PDF page = page of the part + offset
PARTS = {"syllabus": 0, "opinion of the Court": 6, "opinion of ROBERTS, C. J., Part III": 6, "KAVANAUGH, J., dissenting": 107}
WEB = ("powell_78", "waller_78", "barr_78", "wallerbio_78", "barrbio_78", "lagarde_78", "cnstat_78")
RECORDS = ("loc_waller78", "loc_kavanaugh78", "loc_barr78")
UNNUMBERED = {("nelson_78", 1), ("nelson_78", 2), ("arw_78", 1), ("arw_78", 2), ("gn_78", 1), ("ac_78", 1),
              ("cea_78", 1)}


def check_readings(df: pd.DataFrame) -> None:
    src = meta()["sources"]
    n = 0
    bad_rows = []
    for r in df.itertuples():
        assert r.quote, f"{r.id}: no quotation"
        assert "@" not in r.quote + r.note, f"{r.id}: an e-mail address"
        for bad in ("We thank", "wish to thank", "would like to thank", "grateful", "Tel.", "Fax", "Phone", "Acknowledg",
                    "ACKNOWLEDG", "Contact", "CONTACT", "email", "e-mail", "Email", "Department of Econ",
                    "Correspondence", "Reprint", "reprint", "Corresponding", "media@", "Twitter", "enquiries",
                    "dedicat", "Dedicat", "Spokesperson", "Press Office", "Media Relations", "Press and Public",
                    "Avenue", "Boulevard", "Street", "PROD", "VerDate", "Jkt", "lotter", "b. Feb", "Washington, D.C.",
                    "married", "children", "wife", "NOTICE", "pio"):
            assert bad not in r.quote, (r.id, bad)                       # no contact, affiliation or printing line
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
    assert set(OFFSETS) | {"scotus_78"} | set(WEB) | set(RECORDS) == set(src)
    assert all(s.get("user_agent") == "curl/8.5.0" and s["retrieved"] == "2026-12-17" for s in src.values())
    assert not any(s.get("columns") for s in src.values())
    # printed pages against PDF pages; the web pages and the records
    for r in df.itertuples():
        fmt = src[r.file]["format"]
        if r.file in WEB:
            assert r.juan == "web page" and fmt == "html", (r.id, r.juan)
            continue
        if r.file in RECORDS:
            assert r.juan == "authority record" and fmt == "json", (r.id, r.juan)
            continue
        assert fmt == "pdf", r.id
        u = re.fullmatch(r"unnumbered \(PDF p\. (\d+)\)", r.juan)
        if u:
            assert (r.file, int(u.group(1))) in UNNUMBERED, (r.id, r.juan)
            continue
        if r.file == "scotus_78":
            s = re.fullmatch(r"(.+), p\. (\d+) \(PDF p\. (\d+)\)", r.juan)
            assert s and s.group(1) in PARTS, (r.id, r.juan)
            assert int(s.group(3)) == int(s.group(2)) + PARTS[s.group(1)], (r.id, r.juan)
            continue
        g = re.fullmatch(r"p\. (-?\d+) \(PDF p\. (\d+)\)", r.juan)
        assert g, (r.id, r.juan)
        printed, pdf = int(g.group(1)), int(g.group(2))
        assert printed == pdf + OFFSETS[r.file], (r.id, r.juan)
        assert not any(f == r.file and pdf <= p_ for f, p_ in UNNUMBERED), r.id    # past the unnumbered front pages
    # the versions
    for key, words in (("eo14257_78", "Executive Order 14257 of April 2, 2025"),
                       ("eo14257_78", "printed page = PDF page + 15040"),
                       ("eo14266_78", "Executive Order 14266 of April 9, 2025"),
                       ("eo14266_78", "printed page = PDF page + 15624"),
                       ("p11012_78", "Proclamation 11012 of February 20, 2026"),
                       ("p11012_78", "printed page = PDF page + 9338"),
                       ("scotus_78", "Learning Resources, Inc. v. Trump, No. 24-1287"),
                       ("scotus_78", "decided February 20, 2026, slip opinion"),
                       ("scotus_78", "each paged from 1"),
                       ("powell_78", "Jackson Hole, Wyoming, August 22, 2025"),
                       ("waller_78", "'The Case for Cutting Now', speech at the Money Marketeers of New York University, July 17, 2025"),
                       ("barr_78", "'The Economic Outlook and Monetary Policy', speech at the Economic Club of Minnesota, October 9, 2025"),
                       ("wallerbio_78", "biography of Christopher J. Waller"),
                       ("barrbio_78", "biography of Michael S. Barr"),
                       ("nelson_78", "Edward Nelson, 'A Look Back at \"Look Through\"'"),
                       ("nelson_78", "Finance and Economics Discussion Series 2025-037"), ("nelson_78", "May 2025"),
                       ("nelson_78", "two pages unnumbered, then printed page = PDF page - 2"),
                       ("arw_78", "Mary Amiti, Stephen J. Redding and David Weinstein"),
                       ("arw_78", "CEP Discussion Paper No 1603"), ("arw_78", "March 2019"),
                       ("arw_78", "two pages unnumbered, then printed page = PDF page - 2"),
                       ("gn_78", "Gita Gopinath and Brent Neiman, 'The Incidence of Tariffs: Rates and Reality'"),
                       ("gn_78", "Working Paper 2025-151"), ("gn_78", "December 2025"),
                       ("gn_78", "the cover unnumbered, then printed page = PDF page - 1"),
                       ("ac_78", "Laura Alfaro and Davin Chor"), ("ac_78", "24-26 August 2023"),
                       ("ac_78", "the title page unnumbered, then printed page = PDF page - 1"),
                       ("wto_78", "World Trade Report 2023"), ("wto_78", "printed page = PDF page + 15"),
                       ("cea_78", "The Council of Economic Advisers"), ("cea_78", "July 2025"),
                       ("cea_78", "the cover unnumbered, then printed page = PDF page - 1"),
                       ("lagarde_78", "Bank of Finland's 4th International Monetary Policy Conference, Helsinki, 30 September 2025"),
                       ("cnstat_78", "《中华人民共和国 2025 年国民经济和社会发展统计公报》，2026 年 2 月 28 日"),
                       ("loc_waller78", "'Waller, Christopher, 1959-' (n92058852)"),
                       ("loc_kavanaugh78", "'Kavanaugh, Brett, 1965-' (no2006002148)"),
                       ("loc_barr78", "'Barr, Michael S.' (n2007048686)")):
        assert words in version(key), (key, words)
    print(f"ok {len(df)} rows; {len(READINGS)} read by rules, {len(ALL())} read whole")


# rows without values whose quotations print figures that are not numbers of the story (none are read)
NO_VALUES: tuple[str, ...] = ("eo66_cnhead", "sc_roberts")   # the heading 9903.01.63; the parts of the opinion


# ---------------------------------------------------------------------------------------------------
# 2. The quotations of the text (the chapter has none but the goal of the guide)
def tex_text() -> str:
    return "\n".join(l for l in TEX.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("%"))


def check_text() -> None:
    """The chapter's question is in the guide, ends the opening and opens the last section, and the last words are
    Chapter 79's question; the chapter quotes nothing word for word: its only quotation marks are the goal of the
    guide, which Chapters 47 and 55 repeat."""
    t = tex_text().rstrip()
    assert t.endswith(NEXT), "the last words are not Chapter 79's question"
    assert t.count(GUIDE) == 3 and "\\guidequestion{" + GUIDE in t and "（本书的解读）。" + GUIDE in t
    assert "\\textbf{开头的问题。}" + GUIDE in t
    assert t.count("\\item " + GOAL) == 1
    rest = t.replace(GOAL, "")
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


N_CHAINS = 12


def arithmetic() -> None:
    """Every chain a = b (or a < b, a > b) of the text's inline math whose parts are plain arithmetic holds, to the
    rounding of the printed result; a per cent sign divides by 100."""
    n = 0
    for m in re.finditer(r"\$([^$]*)\$", tex_text()):
        parts = re.split(r"(=|\\approx|<|>)", m.group(1))
        vals = []
        for part in parts[::2]:
            e = part.replace("\\times", "*").replace("\\%", "*0.01").strip()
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
# 4. The examples
def china() -> dict[str, float]:
    """The example of the tariffs on China (Gopinath and Neiman): the tariff change dt (pp) and the change dp of the
    ex-tariff price (%) over the 12 months through September 2025; the pass-through (dp + dt)/dt; the rise of the
    tariff-inclusive price; the share borne by the exporters; Gamma + Phi by the key equation 1/(1 + Gamma + Phi)."""
    F = facts()
    dt_, dp = F["gn_cn28"][0], -F["gn_cn25"][0]
    pt = (dp + dt_) / dt_
    return {"dt": dt_, "dp": dp, "pt": pt, "rise": dt_ + dp, "borne": 100 * -dp / dt_, "gp": 1 / round(pt, 2) - 1,
            "raw": F["gn_cn28"][3]}


def example_china(F, Y) -> None:
    x = china()
    has("gn_cn12", "12-month change through September 2025"), has("gn_cn25", "declined by 2.5 percent")
    has("gn_raw", "Raw Price"), has("gn_cn28", "China 28.0")
    c = F["gn_cn12"]
    said("按 Gopinath 与 Neiman，到 2025 年 9 月的 12 个月里，美国对中国商品的关税率提高了 28.0 个百分点", c[2],
         month("gn_cn12", "September"), c[1], x["dt"])
    said("同期，从中国进口的不含税价格跌了 2.5\\%", -x["dp"])
    say("他们的传递率是不含税价格的变化加关税的变化，再除以关税的变化")
    has("gn_eq3", "tariff-inclusive pass-through")
    said("（1）传递率是多少？（2）含税价格涨了多少？关税里约有多大比例由中国的出口商降价承担？（3）按式~\\eqref{eq:fragmentation-pass}，"
         "$\\Gamma+\\Phi$约是多少？", 1, 2, 3)
    said("（1）$(-2.5+28.0)/28.0\\approx0.91$（本书的计算）", 1, -x["dp"], x["dt"], x["dt"], x["pt"])
    assert round(x["pt"], 2) == x["raw"]
    said("他们表 1 里中国的原始价格传递率也是 0.91", 1, x["raw"])
    said("（2）含税价格涨了约$28.0\\%-2.5\\%=25.5\\%$，出口商承担了约$2.5/28.0\\approx9\\%$（本书的计算）", 2, x["dt"],
         -x["dp"], x["rise"], -x["dp"], x["dt"], x["borne"])
    said("（3）$1/(1+\\Gamma+\\Phi)\\approx0.91$，$\\Gamma+\\Phi\\approx0.1$（本书的推导）", 3, 1, 1, x["pt"], x["gp"])
    said("他们自己说，表 1 的算法是粗略的", F["gn_crude"][0])
    print(f"ok China: pass-through {x['pt']:.3f}, borne by the exporters {x['borne']:.1f}%, Gamma + Phi {x['gp']:.3f}")


def mundell() -> dict[str, float]:
    """The example of Chapter 37 (ex:mundell-fiscal) with a tariff that cuts imports by 4 at given income and exchange
    rate: NX = x e - m Y + 4. Floating: Y from the LM, e from the IS; pegged at e = 1: Y from the IS, M from the LM."""
    a, c, I0, b, k, h, M, P, m, x, i_f, tar = 26, 0.6, 14, 2, 0.2, 4, 10, 1, 0.4, 36, 2, 4
    A = a + I0
    Y_float = (M / P + h * i_f) / k
    e_float = ((1 - c + m) * Y_float - A - tar + b * i_f) / x
    nx_float = x * e_float - m * Y_float + tar
    Y_peg = (A + x * 1 + tar - b * i_f) / (1 - c + m)
    nx_peg = x * 1 - m * Y_peg + tar
    M_peg = P * (k * Y_peg - h * i_f)
    return {"Y_float": Y_float, "e_float": e_float, "nx_float": nx_float, "appreciation": 100 * (1 - e_float),
            "Y_peg": Y_peg, "nx_peg": nx_peg, "M_peg": M_peg, "A": A, "lhs": (1 - c + m) * Y_float}


def example_mundell(F, Y) -> None:
    x = mundell()
    # the numbers of Chapter 37's example
    told("ch37_mundell", "接\\exref{ex:islm-equilibrium}，$a=26$，$c=0.6$，$I=14-2i$，$k=0.2$，$h=4$，$M=10$，$P=1$")
    told("ch37_mundell", "再设$m=0.4$，$x=36$，$i^{f}=2$，汇率起初$e=1$")
    told("ch37_mundell", "（1）验证起初$Y=90$，净出口为 0")
    said("接\\chref{ch:mundell}的\\exref{ex:mundell-fiscal}：$a=26$，$c=0.6$，$I=14-2i$，$k=0.2$，$h=4$，$M=10$，$P=1$，"
         "$m=0.4$，$x=36$，$i^{f}=2$", 26, 0.6, 14, 2, 0.2, 4, 10, 1, 0.4, 36, 2)
    said("起初$e=1$，$Y=90$，净出口为 0", 1, 90, 0)
    said("设关税让同样的收入与汇率下的进口少了 4，净出口写成$\\mathit{NX}=x\\,e-mY+4$，物价不变（本书的设定）", 4, 4)
    said("（1）浮动汇率下，收入、汇率与净出口各是多少？（2）钉住$\\bar e=1$呢？", 1, 2, 1)
    assert x["Y_float"] == 90 and x["A"] == 40 and x["lhs"] == 72
    said("（1）$M=10$不变，收入仍是$Y=(10+4\\times2)/0.2=90$（本书的计算）", 1, 10, 10, 4, 2, 0.2, x["Y_float"])
    said("IS 是$0.8\\times90=40+36e+4-4$，$e=32/36\\approx0.89$，本币升值约 11\\%（本书的计算）", 0.8, x["Y_float"], x["A"],
         36, 4, 4, 36 * x["e_float"], 36, x["e_float"], x["appreciation"])
    assert abs(x["nx_float"]) < 1e-12
    said("净出口$32+4-36=0$，没有变（本书的计算）", 36 * x["e_float"], 4, 0.4 * x["Y_float"], x["nx_float"])
    said("（2）$0.8Y=40+36+4-4=76$，$Y=95$（本书的计算）", 2, 0.8, x["A"], 36, 4, 4, 0.8 * x["Y_peg"], x["Y_peg"])
    said("净出口$36+4-38=2$，货币从 10 增加到$0.2\\times95-8=11$（本书的计算）", 36, 4, 0.4 * x["Y_peg"], x["nx_peg"], 10,
         0.2, x["Y_peg"], 8, x["M_peg"])
    assert all(abs(x[k] - v) < 1e-9 for k, v in (("Y_peg", 95), ("nx_peg", 2), ("M_peg", 11)))
    print(f"ok the model of Chapter 37: floating Y {x['Y_float']:.0f}, e {x['e_float']:.3f}; pegged Y {x['Y_peg']:.0f}, "
          f"NX {x['nx_peg']:.0f}, M {x['M_peg']:.0f}")


def steps(level: float = 1.2, n: int = 12) -> dict[str, float]:
    """A tariff that raises the price level by `level` per cent, at once in month 1 or in n equal monthly steps: the
    excess (pp) of 12-month inflation over the target in each month, its peak, the months above target and the sum."""
    path_once = np.r_[np.full(n, level), 0.0]                         # months 1..13
    p = np.r_[np.cumsum(np.full(n, level / n)), np.full(2 * n, level)]   # the price level (per cent above), months 1..
    excess = np.array([p[k] - (p[k - 12] if k >= 12 else 0.0) for k in range(len(p))])
    above = np.flatnonzero(excess > 1e-9)
    return {"once_months": int((path_once > 0).sum()), "once_peak": float(path_once.max()),
            "steps_peak": float(excess.max()), "steps_peak_month": int(excess.argmax()) + 1,
            "steps_last": int(above[-1]) + 1, "steps_months": int(len(above)), "step": level / n,
            "once_sum": float(path_once.sum()), "steps_sum": float(excess.sum()),
            "up": float(excess[:n].sum()), "down": float(excess[n:].sum())}


def example_steps(F, Y) -> None:
    x = steps()
    said("关税最后让物价水平高出 1.2\\%（本书的设定）", 1.2)
    said("12 个月通胀按过去 12 个月的累计涨幅算，只看高出目标的部分（本书的设定）", 12, 12)
    said("（1）1.2\\% 若在第 1 个月一次到位，12 个月通胀高出目标几个月、最多多少？", 1, 1.2, 1, 12)
    said("（2）若分 12 个月，每月 0.1\\% 呢？", 2, 12, x["step"])
    said("（3）两种情形下，各月高出的部分加起来各是多少？", 3)
    assert x["once_months"] == 12 and x["once_peak"] == 1.2
    said("（1）第 1—12 个月都高出 1.2 个百分点，第 13 个月回到目标（本书的计算）", 1, 1, x["once_months"], x["once_peak"],
         x["once_months"] + 1)
    said("（2）第$k$个月高出$0.1k$，到第 12 个月最高，1.2 个百分点（本书的计算）", 2, x["step"], x["steps_peak_month"],
         x["steps_peak"])
    assert x["steps_last"] == 23 and x["steps_months"] == 23
    said("此后每月少 0.1，到第 24 个月才回到目标，共高出 23 个月（本书的计算）", x["step"], x["steps_last"] + 1,
         x["steps_months"])
    assert abs(x["once_sum"] - 14.4) < 1e-9 and abs(x["steps_sum"] - 14.4) < 1e-9
    assert abs(x["up"] - 0.1 * 78) < 1e-9 and abs(x["down"] - 0.1 * 66) < 1e-9
    said("（3）都是$12\\times1.2=14.4$个百分点·月：分步时是$0.1\\times(78+66)=14.4$（本书的计算）", 3, 12, 1.2,
         x["once_sum"], x["step"], x["up"] / x["step"], x["down"] / x["step"], x["steps_sum"])
    assert x["steps_months"] / x["once_months"] < 2
    say("分步加税没有让物价多涨，却让 12 个月通胀高出目标的时间几乎翻了一倍（本书的解读）")
    said("分步加税没有让物价多涨，却让 12 个月通胀高出目标的时间几乎翻了一倍（本书的解读）", 12)
    print(f"ok in steps: {x['steps_months']} months above target against {x['once_months']}, the same sum "
          f"{x['steps_sum']:.1f}")


# ---------------------------------------------------------------------------------------------------
# 5. The text, section by section
def guide(F, Y, Q):
    plan = (ROOT / "docs" / "PLAN.md").read_text(encoding="utf-8")
    assert "回顾 2018—2019 年与 2025 年美国关税的实证研究" in plan
    said("回顾 2018—2019 年与 2025 年美国关税的实证研究", F["gn_8094"][1], F["gn_8094"][2], F["gn_8094"][4])
    say("用开放经济模型分析关税的价格与汇率效应", "概括关于地缘经济碎片化成本的估计", GOAL)


def opening(F, Y, Q):
    e = F["eo_date"]
    assert dt.date(int(e[2]), 4, int(e[1])).weekday() == 2                       # a Wednesday
    said("2025 年 4 月 2 日是星期三（本书的核对）", e[2], month("eo_date", "April"), e[1])
    said("美国总统特朗普（Donald Trump，1946 年生）签署了第 14257 号行政令", *told("ch75_fiscaldominance", "特朗普（Donald Trump，1946 年生）"),
         e[0])
    has("eo_threat", "unusual and extraordinary threat to the national security and economy", "as indicated by")
    has("eo_threat", "find that underlying conditions, including a lack of reciprocity", "non-tariff barriers",
        "economic policies that suppress domestic wages and consumption, as indicated by")
    # the threat is the conditions the order lists; the deficits only indicate them (p. 15041)
    say("大而持久的年度货物贸易逆差，被当作这些情况的表现")
    assert "按行政令，大而持久的年度货物贸易逆差" not in tex_text()
    has("eo_emergency", "declare a national emergency")
    t = F["eo_12tn"]
    said("按行政令，美国的货物贸易逆差过去 5 年涨了 40\\% 以上", t[1], t[0])
    said("2024 年，逆差达到 1.2 万亿美元", t[3], t[2])
    has("eo_12tn", "over 40 percent")
    said("从 4 月 5 日起，除行政令另有规定的以外，进口商品加征 10\\% 的从价关税", month("eo_apr5", "April"),
         F["eo_apr5"][-2], F["eo_10pc"][0])
    has("eo_10pc", "Except as otherwise provided in this order", "all articles imported", "consistent with law")
    assert "一律" not in tex_text()
    said("从 4 月 9 日起，附件一所列的贸易伙伴改按各自的税率征收", month("eo_apr9", "April"), F["eo_apr9"][-2])
    has("eo_apr9", "Annex I")
    said("中国是 34\\%，越南是 46\\%", F["eo_cn34"][0], F["eo_vn46"][0])
    said("欧盟是 20\\%，日本是 24\\%", F["eo_eu20"][0], F["eo_jp24"][0])
    has("eo_annex2", "Annex II", "copper", "pharmaceuticals", "semiconductors", "lumber", "certain critical minerals",
        "energy")
    d = F["eo66_date"]
    said("按 4 月 9 日的第 14266 号行政令，总统在 4 月 8 日的一道行政令里提高了对中国商品的税率，理由是中国宣布要报复",
         month("eo66_date", "April"), d[1], d[0], month("eo66_84", "April"), F["eo66_84"][2])
    has("eo66_raise", "to raise the applicable ad valorem duty rate"), has("eo66_retaliate", "would retaliate")
    s = F["sco_84"]
    said("按最高法院后来的多数意见，这次从 34\\% 提到了 84\\%", s[0], s[1])
    assert s[0] == F["eo_cn34"][0]
    c = F["eo66_84"]
    said("按第 14266 号行政令，4 月 9 日，中国的国务院关税税则委员会宣布，对原产美国的全部商品加征 84\\% 的关税", d[0],
         month("eo66_84", "April"), c[0], c[4])
    has("eo66_84", "State Council Tariff Commission of the PRC", "in response to the Executive Order dated April 8, 2025")
    said("按同一道行政令，对中国商品的税率从 84\\% 改为 125\\%", F["eo66_84del"][0], F["eo66_125"][0])
    has("eo66_cnhead", "articles the product of China")
    g = F["sco_20"]
    said("此前，总统已以毒品走私为由，对多数中国商品加征了 10\\% 的关税，一个月后提到 20\\%", g[0], g[1])
    has("sco_20", "One month after", "drug trafficking")
    assert F["eo66_125"][0] + g[1] == F["sco_145"][0]
    said("按多数意见，两者合计，多数中国商品的税率达到了 145\\%", F["sco_145"][0])
    has("sco_145", "on most Chinese goods")
    said("按第 14266 号行政令，75 个以上的贸易伙伴来找美国商量", d[0], F["eo66_75"][0])
    has("eo66_75", "more than 75")
    said("于是，从 4 月 10 日起，各国的单独税率暂停 90 天，中国除外，期间只按 10\\% 加征", month("eo66_apr10", "April"),
         F["eo66_apr10"][-2], F["eo66_suspend"][0], F["eo66_10"][0])
    has("eo66_suspend", "except with respect to the PRC")
    said("按 Gopinath 与 Neiman 2025 年 12 月的论文，这一年美国进口的法定关税率，升到了 100 多年来没有见过的水平",
         F["gn_100yr"][0], 12, F["gn_100yr"][1])
    assert "December 2025" in version("gn_78")
    lg = F["lg_date"]
    said("9 月 30 日，欧洲央行行长拉加德（Christine Lagarde，1956 年生）在赫尔辛基演讲", month("lg_date", "September"), lg[0],
         *told("ch74_inflation21", "拉加德（Christine Lagarde，1956 年生）"))
    has("lg_date", "Helsinki"), has("lg_who", "President of the ECB")
    said("她说，欧元区面对的是 1930 年代斯穆特—霍利以来最高的关税，加关税的是它最大的贸易伙伴", F["lg_smoot"][0])
    has("lg_smoot", "largest trading partner")
    told("ch47_oil", "需求与预期都不变，物价也会多涨一截")
    say("\\chref{ch:oil}讲过，需求与预期都不变，物价也会多涨一截。")


def world(F, Y, Q):
    b = F["bb_office"]
    said("美联储理事巴尔（Michael S. Barr，生卒年未详）2022 年 7 月 19 日就任", b[1], month("bb_office", "July"), b[0])
    r = F["br_date"]
    said("2025 年 10 月 9 日，他说自己看关税收入与进口额之比", r[1], month("br_date", "October"), r[0])
    has("br_effective", "tariff collections relative to imports", "real effective tariff rate")
    said("按他的说法，这衡量货物入境时实际交的税率，8 月升到约 11\\%", month("br_11", "August"), F["br_11"][0])
    r24, r25 = rate_year(2024), rate_year(2025)
    said("实际关税率 2024 年是 2.6\\%，2025 年是 8.0\\%（本书的计算）", 2024, r24, 2025, r25)
    aug = rate_month("2025-08")
    said("2025 年 8 月是 11.5\\%，与巴尔说的约 11\\% 相近（本书的核对）", 2025, 8, aug, F["br_11"][0])
    assert abs(aug - F["br_11"][0]) < 1                     # close; his data are not named (史料说明)
    assert "与巴尔说的相合" not in tex_text()
    rates = {ym: rate_month(ym) for ym in customs().index if ym in world_imports().index}
    assert max(rates, key=rates.get) == "2025-11"
    said("11 月最高，是 12.2\\%（\\figref{fig:fr_tariff}；本书的计算）", 11, rates["2025-11"])
    said("2025 年收到的关税是 2,738 亿美元，2024 年是 861 亿美元（本书的计算）", 2025, receipts(2025), 2024, receipts(2024))
    # the caption of fig:fr_tariff
    said("（a）实际关税率，即每月的关税收入（未减退款）除以当月的货物进口额，2016 年 10 月至 2026 年 10 月，\\%（紫色）",
         2016, 10, 2026, 10)
    said("（b）美联储的名义广义美元指数，月平均，2016 年 1 月至 2026 年 11 月（橙色），指数上升表示美元升值", 2016, 1, 2026, 11)
    said("两条灰色点线：2025 年 4 月，第 14257 号行政令；2026 年 2 月，最高法院的判决", 2025, 4, F["eo_date"][0], 2026, 2)
    said("数据：财政部《月度国库报表》表 4，普查局的货物贸易，美联储 G.5 统计", 4, 5)
    has("gn_actualdef", "we divide the tariff revenues")
    say("Gopinath 与 Neiman 的实际税率，是每个出口国、每种十位税号商品上收到的关税除以进口额")
    has("gn_actualdef", "exporter-HTS10")
    g = F["gn_27"]
    said("按他们的数，2025 年 9 月末按贸易额加权的平均法定税率约 27\\%，实际税率只有 14.1\\%", g[0],
         month("gn_27", "September"), g[1], F["gn_141"][0])
    has("gn_27", "At the end of September", "tradeweighted average statutory rate"), has("gn_141", "by the end of September")
    has("gn_lags", "Shipment lags", "exemptions"), has("gn_reasons", "evasion and heterogeneous enforcement")
    has("gn_catchup", "Probably not")
    said("他们说，9 月的法定税率是至少 1930 年代后期以来最高的，那时进口支出与 GDP 之比还不到今天的一半", 9, F["gn_1930s"][0])
    has("gn_1930s", "since at least the late 1930s", "less than half")
    # the conclusion of the paper (p. 31): not nearly as large as announced, but still historically large
    say("他们在全文的结尾说，实际税率远没有政策宣布的那么高，按历史看却仍然很高，正在改变美国的贸易格局")
    has("gn_concl", "not nearly as large as policy announcements suggest", "still historically large",
        "reshaping U.S. trade patterns")
    assert note("gn_concl").startswith("section 9")
    assert "即使只算实际交的" not in tex_text()
    # the dollar
    told("ch05_external", "一国与许多贸易伙伴之间的汇率，按贸易权重加权平均，叫")
    d = dollar()
    said("2025 年 1 月，指数是 128.8，9 月跌到 120.0，跌了 6.8\\%（本书的计算）", 2025, 1, d["2025-01"], 9, d["2025-09"],
         -change(d["2025-01"], d["2025-09"]))
    said("2018 年也加过关税，那一年指数从 1 月的 108.4 升到 12 月的 116.2，升了 7.2\\%（本书的计算）", 2018, 1, d["2018-01"], 12,
         d["2018-12"], change(d["2018-01"], d["2018-12"]))
    # the deficits
    w24, w25 = deficit("World", 2024), deficit("World", 2025)
    assert round(w24 / 1e4, 1) == F["eo_12tn"][2]
    said("按普查局的数，2024 年美国的货物贸易逆差是 12,009 亿美元，与行政令里的 1.2 万亿美元相合（本书的核对）", 2024, w24,
         F["eo_12tn"][2])
    assert w25 > w24
    said("2025 年是 12,346 亿美元，还多了一点（本书的计算）", 2025, w25)
    said("对中国的逆差从 2,970 亿美元降到 2,027 亿美元（本书的计算）", deficit("China", 2024), deficit("China", 2025))
    said("对越南从 1,232 亿美元升到 1,783 亿美元（本书的计算）", deficit("Vietnam", 2024), deficit("Vietnam", 2025))
    said("对墨西哥从 1,686 亿美元升到 1,970 亿美元（本书的计算）", deficit("Mexico", 2024), deficit("Mexico", 2025))
    # the shares
    said("中国在美国货物进口里的份额，2017 年是 21.6\\%，2024 年降到 13.5\\%，2025 年只剩 9.0\\%（\\figref{fig:fr_shares}；本书的计算）",
         2017, share("China", 2017), 2024, share("China", 2024), 2025, share("China", 2025))
    said("2026 年头 10 个月是 7.9\\%（本书的计算）", 2026, 10, share("China", 2026))
    said("同一时期，墨西哥从 13.4\\% 升到 17.4\\%（本书的计算）", share("Mexico", 2017), share("Mexico", 2026))
    said("越南从 2.0\\% 升到 7.7\\%（本书的计算）", share("Vietnam", 2017), share("Vietnam", 2026))
    v26, c26 = deficit("Vietnam", 2026), deficit("China", 2026)
    assert v26 > c26
    said("2026 年头 10 个月，美国对越南的逆差是 2,255 亿美元，超过了对中国的 1,521 亿美元（本书的计算）", 2026, 10, v26, c26)
    said("中国、墨西哥与越南在美国货物进口里的份额，2016—2025 年按全年，2026 年按 1—10 月，\\%", 2016, 2025, 2026, 1, 10)
    # China's exports
    e, us, asean, eu = F["cn_exp"], F["cn_us"], F["cn_asean"], F["cn_eu"]
    said("按国家统计局的统计公报，2025 年中国的货物出口 269,890 亿元，增长 6.1\\%", Y["cn_table"], e[0], e[1])
    said("对美国出口 30,067 亿元，下降 19.5\\%，占全部出口的 11.1\\%", us[0], us[1], us[2])
    assert us[1] < 0
    said("对东盟出口增长 14.0\\%，占 17.6\\%", asean[1], asean[2])
    said("对欧盟增长 9.0\\%，占 14.8\\%", eu[1], eu[2])
    has("cn_exp", "出口 269890 亿元"), has("gn_asean", "Vietnam")
    told("ch16_mercantilism", "对某一国的双边逆差仍然常被说成损失")
    say("\\chref{ch:mercantilism}讲过，对某一国的双边逆差仍然常被说成损失。")
    say("按\\chref{ch:external}的式~\\eqref{eq:external-sectors}，私人部门的储蓄减投资、政府的收支差与国外部门的净借出，三者相加为零。")
    told("ch05_external", "\\underbrace{(S-I)}_{\\text{私人部门}}+\\underbrace{(T-G)}_{\\text{政府}}+\\underbrace{(-\\mathit{CA})}_{\\text{国外}}=0")
    told("ch05_external", "没有说谁是因、谁是果")
    # a tariff's revenue is part of T - G: the identity binds both domestic balances, not saving and investment alone
    say("关税若不改变私人部门的储蓄减投资与政府的收支差，总的逆差就难变")


def prices(F, Y, Q):
    said("Gopinath 与 Neiman 说，按法律，美国的进口商要向海关与边境保护局交全部关税，一般在货物进入美国后 10 天内",
         F["gn_importer"][0])
    has("gn_importer", "Legally", "full responsibility", "Customs and Border Protection")
    say("税负最后落在谁身上，叫税的\\textbf{归宿}（incidence；本书的解读）")
    has("gn_weaker", "a higher value of e implies a weaker U.S. dollar")
    said("dp^{F}+d\\tau=\\frac{1}{1+\\Gamma+\\Phi}\\,d\\tau+\\frac{\\phi}{1+\\Gamma+\\Phi}\\,de .", 1, 1, 1)
    has("gn_eq1", "tariff-inclusive dollar import price")
    has("gn_Phi", "Φ, captures the sensitivity of the marginal cost"), has("gn_Gamma", "Γ, captures the sensitivity of the exporter’s markup")
    said("规模报酬递减时，定价高、卖得少，边际成本就降，$\\Phi>0$", F["gn_drs"][0])
    has("gn_drs", "decreasing returns to scale")
    g = F["gn_full"]
    said("两者都为 0 时，传递率是 100\\%，关税的价格归宿全在进口一方", g[0], g[1])
    has("gn_full", "Γ = Φ = 0", "borne by the importer")
    has("gn_inelastic", "the more inelastic the exporter’s supply is relative to demand")
    assert "This channel captures the familiar view" in note("gn_inelastic")         # the Φ channel, not Γ = Φ = 0
    t_ = tex_text()
    assert t_.index("这一项体现了人们熟悉的看法") < t_.index("$\\Gamma$衡量出口商的加成")
    p = F["gn_phidef"]
    said("$\\phi$是出口商的生产成本里本国投入（如劳动）的份额，在 0 与 1 之间，它只影响汇率的传递", p[0], p[1])
    has("gn_phidef", "share of domestic inputs (such as labor)"), has("gn_dollarin", "rigidly priced in dollars")
    has("gn_identical", "in identical ways"), has("gn_wages", "such as wages, are unchanged")
    s, e = F["gn_seven"], F["gn_8094"]
    said("他们说，表里 7 个出口国或地区的传递率都高，有的超过 100\\%", s[0], s[1])
    said("他们首选的方法估计，传递率 2018—2019 年是 80\\%，2025 年是 94\\%", e[1], e[2], e[0], e[4], e[3])
    has("gn_8094", "although the higher")
    has("gn_notdrop", "largely borne by the United States", "not dropped their prices")
    # Keynes
    k = told("ch29_depressionworld", "英镑要贬值得比 25\\% 多得多，生活费用才会上涨 10\\%")
    said("\\chref{ch:depressionworld}讲过凯恩斯（John Maynard Keynes，1883—1946）1931 年的估计，英镑要贬值得比 25\\% 多得多，"
         "生活费用才会上涨 10\\%", *told("ch16_mercantilism", "凯恩斯（John Maynard Keynes，1883—1946）"), 1931, *k)
    told("ch29_depressionworld", "\\begin{example}{贬值会让生活费用涨多少}")
    say("\\Delta\\ln P\\approx \\omega\\,\\theta\\,\\Delta\\tau .")    # omega as in eq:oil-tot; s is the primary surplus (App. B)
    told("ch47_oil", "$\\omega$ 是净石油进口占国民生产总值的比例")
    # Waller
    wb = F["wb_office"]
    said("美联储理事沃勒（Christopher J. Waller，1959 年生）2020 年 12 月 18 日就任", F["loc_waller"][0], wb[1],
         month("wb_office", "December"), wb[0])
    has("wb_stl", "director of research at the Federal Reserve Bank of St. Louis")
    has("loc_waller_nd", "Research Director, Federal Reserve Bank of St. Louis")
    w = F["wl_date"]
    said("2025 年 7 月 17 日他在纽约说，他一直假定消费者大约承担关税带来的涨价的三分之一", w[1], month("wl_date", "July"), w[0])
    has("wl_venue", "New York, New York"), has("wl_third", "about one-third", "split between foreign suppliers")
    third, pp = F["wl_third"][0], F["wl_03"]
    assert abs(third - 1 / 3) < 1e-12
    said("关税若永久提高约 10\\%，他预计当年的 PCE 通胀会高出 0.3 个百分点，此后一年左右消退", pp[0], pp[1])
    has("wl_03", "permanent increase", "this year")
    s_ = pp[1] / (third * pp[0])
    said("按式~\\eqref{eq:fragmentation-cpi}，$0.3=\\omega\\times\\tfrac{1}{3}\\times10$，他的数相当于进口品约占消费的 9\\%（本书的推导）",
         pp[1], 1, 3, pp[0], 100 * s_)
    # Powell
    pw = F["pw_date"]
    said("到 2025 年 8 月，涨价已经看得见（本书的概括）", pw[1], month("pw_date", "August"))
    said("8 月 22 日，美联储主席鲍威尔（Jerome H. Powell，1953 年生）在堪萨斯城联储办的杰克逊霍尔研讨会上讲话", 8, pw[0],
         *told("ch63_minsky", "鲍威尔（Jerome H. Powell，1953 年生）"))
    has("pw_venue", "Federal Reserve Bank of Kansas City, Jackson Hole")
    c = F["pw_pce"]
    said("他说，截至 7 月的 12 个月里，PCE 价格涨了 2.6\\%，不含食品与能源的核心 PCE 涨了 2.9\\%", month("pw_pce", "July"),
         c[1], c[0], c[2])
    gd = F["pw_goods"]
    said("核心里的商品价格涨了 1.1\\%，2024 年还在小幅下降", gd[0], gd[2])
    has("pw_goods", "modest decline"), has("pw_visible", "clearly visible")
    said("巴尔 10 月说，美联储的研究人员等认为，4 月以来通胀的上升多半来自那时生效的大幅加税", month("br_date", "October"),
         month("br_owed", "April"))
    has("br_owed", "owed largely"), has("br_inventory", "inventories built up", "compressed profit margins")
    has("br_margins", "Many importers, and firms affected by imports", "waiting as long as possible")
    has("br_normal", "gradual, but longer")
    say("他说，提前囤积的存货可能帮着减轻了最初的冲击，被压缩的利润也起了作用", "他说，很多进口商与受进口影响的企业表示")


def dollar_section(F, Y, Q):
    has("gn_dollar", "most models predict", "appreciation of the U.S. dollar")
    has("gn_eq5", "matched with an equal decline in the dollar value of exports"), has("gn_appr", "caused by an appreciation")
    said("\\frac{de}{d\\tau}=-\\frac{\\sigma+\\Gamma+\\Phi}{\\phi\\,(\\sigma-1)+\\sigma+\\Gamma+\\Phi}<0 ,", 1, 0)
    said("$\\sigma>1$是出口与进口共同的需求弹性", F["gn_sigma"][0])
    has("gn_fn30", "fixed aggregate price level")
    p = F["gn_phi0"]
    said("$\\phi=0$时，出口商的成本全部以美元计，汇率的传递为 0，美元与关税一比一地升值", p[0], p[1])
    has("gn_onetoone", "on-to-one"), has("gn_phiup", "extent of dollar appreciation declines")
    sigma, phi = 3, 0.5
    dedt = -sigma / (phi * (sigma - 1) + sigma)
    assert F["gn_gamma0"][0] == 0
    said("取$\\Gamma=\\Phi=0$，$\\sigma=3$，$\\phi=0.5$，式~\\eqref{eq:fragmentation-dollar}是$-3/(0.5\\times2+3)=-0.75$（本书的设定与计算）",
         0, sigma, phi, sigma, phi, sigma - 1, sigma, dedt)
    said("关税提高 1 个百分点，美元升值约 0.75\\%（本书的解读）", 1, -dedt)
    told("ch37_mundell", "浮动时，收入由 LM 一个方程决定，财政政策只改变汇率。")
    say("那里讲过，浮动时，收入由 LM 一个方程决定，财政政策只改变汇率。")
    g = F["gn_8pp"]
    has("gn_close0", "close to 0")
    said("Gopinath 与 Neiman 说，那时汇率对美国进口价格的传递接近 0", F["gn_close0"][0])
    said("从 2018 年初到 2020 年末，对中国商品的实际关税提高了约 8 个百分点，与美元对人民币的升值大致相当", g[0], g[1], g[2])
    has("gn_8pp", "roughly the same magnitude")
    said("2018—2019 年，汇率的走向与理论相合（本书的概括）", F["gn_weakened"][0], F["gn_weakened"][1])
    has("gn_weakened", "moved in the predicted direction")
    said("2025 年却不是这样，美元走弱了", F["gn_weaken25"][0])
    has("gn_disconnect", "defied theory, even qualitatively"), has("gn_otherforces", "more forcefully")
    said("比如，4 月宣布关税时，不确定性大增，人们预期美国经济会放缓，这促使美联储更快降息，美元因此贬值",
         month("gn_uncert", "April"))
    has("gn_uncert", "prompting the Fed to cut interest rates faster")
    say("他们说，一种可能是要换用更丰富的理论")                  # section 8.3, before 'More likely, we believe'
    say("外国投资者开始比过去更多地对冲手里的美元")             # 'to a greater extent than in the past', p. 31
    has("gn_uncert", "large surge in uncertainty"), has("gn_hedge", "hedging their dollar")
    has("gn_richer", "richer theories", "directly cause the importer's currency to weaken")
    has("gn_hedge2", "to a greater extent than in the past")
    has("lg_reeval", "re-evaluation of the country's position"), has("lg_safe", "ultimate safe-haven currency")
    has("lg_depr", "depreciation of the euro against the dollar")
    said("欧元反而大幅升值，2025 年初以来对美元升了 13\\%", F["lg_date"][1], F["lg_euro13"][0])
    has("lg_euro13", "Since the start of this year")
    t_ = tex_text()
    assert t_.index("人们原本预期关税会让欧元对美元贬值") < t_.index("她说，这是因为美国加关税")
    say("Gopinath 与 Neiman 的模型与\\chref{ch:mundell}的浮动汇率模型都说，关税会让美元升值（本书的概括）")
    has("lg_contained", "contained imported inflation", "additional drag on growth")
    e = F["gn_8094"]
    said("\\cmprow{美国的实证}{2018—2019 年 80\\%，2025 年 94\\%\\cite{gn2025}}{两个时期都低\\cite{gn2025}}", e[1], e[2], e[0],
         e[4], e[3])
    has("gn_erpt", "low across both periods")
    said("\\cmprow{进口价格}{传递率$1/(1+\\Gamma+\\Phi)$\\cite{gn2025}}{传递率$\\phi/(1+\\Gamma+\\Phi)$\\cite{gn2025}}", 1, 1, 1)
    told("ch29_depressionworld", "对限制进口的作用与同样税率的关税一样大")
    said("\\cmpsum{$\\phi<1$时，关税比同幅度的贬值更多地抬高进口价格；凯恩斯说贬值对限制进口的作用与同样税率的关税一样大"
         "\\cite{keynes1931}，按式~\\eqref{eq:fragmentation-pass}只在$\\phi=1$时成立（本书的推导）。}", 1, 1)


def reroute(F, Y, Q):
    w = F["arw_283"]
    said("上一轮加关税在 2018 年（本书的概括）", Y["arw_283"])
    said("按 Amiti、Redding 与 Weinstein 2019 年的论文，那一年美国分六波加关税，涉及约 2,830 亿美元的进口", 2019, 10 * w[0])
    assert "March 2019" in version("arw_78") and F["arw_waves"] == [2018, 6]
    a12 = F["arw_12pc"]
    said("这约占全部进口的 12\\%，税率在 10\\% 到 50\\% 之间", a12[1], w[1], w[2])
    assert a12[0] == w[0]
    r = F["arw_121"]
    said("贸易伙伴，特别是中国，对约 1,210 亿美元的美国出口加了平均 16\\% 的关税", 10 * r[1], r[0])
    has("arw_complete", "complete passthrough"), has("arw_incidence", "full incidence of the tariff has fallen on domestic consumers")
    b = F["arw_3bn"]
    said("到 2018 年底，美国的消费者与进口企业每月多付约 30 亿美元的税，另有约 14 亿美元的无谓损失", F["arw_end2018"][0],
         10 * b[0], 10 * b[1])
    has("arw_3bn", "U.S. consumers and the firms that import foreign goods")
    has("arw_insuff", "insufficient to compensate")
    said("关税若维持下去，每年约有 1,650 亿美元的贸易会继续改道", 10 * F["arw_165"][0])
    a = F["ac_216"]
    said("Alfaro 与 Chor 2023 年 8 月说，中国在美国进口里的份额 2017 年最高，是 21.6\\%，2022 年降到 16.5\\%", 2023, 8, a[1],
         a[0], a[3], a[2])
    assert "24-26 August 2023" in version("ac_78")
    sh = {y: share("China", y) for y in range(2016, 2027)}
    assert max(sh, key=sh.get) == 2017 and round(sh[2017], 1) == a[0]
    said("本书按普查局现在的数，算出 2017 年也是 21.6\\%（本书的核对）", 2017, sh[2017])
    has("ac_great", "great reallocation"), has("ac_product", "systematically correlated")
    has("ac_policy", "intentional government policies")
    # the case box
    said("\\begin{case}{越南与墨西哥 · 2017—2026 · 接过中国的份额}", 2017, 2026)
    has("ac_vnmx", "electronics, apparel and textiles", "automobile parts", "as well as glass, iron, and steel products")
    say("墨西哥在汽车零件以及玻璃与钢铁制品上扩大")
    p = F["ac_product"]
    said("按 Alfaro 与 Chor，2017—2022 年越南在美国进口里的份额约升了两个百分点", p[0], p[1])
    assert F["ac_vn2"][0] == 2
    v17, v22, v26 = share("Vietnam", 2017), share("Vietnam", 2022), share("Vietnam", 2026)
    said("本书按普查局的数算出，是从 2.0\\% 升到 3.9\\%，2026 年头 10 个月又升到 7.7\\%（本书的计算）", v17, v22, 2026, 10, v26)
    assert abs(round(v22, 1) - round(v17, 1) - F["ac_vn2"][0]) < 0.5
    has("ac_mexico", "friendshoring or nearshoring alternatives, such as Mexico")
    said("按 4 月的行政令，越南的税率是 46\\%，比中国的 34\\% 还高", 4, F["eo_vn46"][0], F["eo_cn34"][0])
    pr = F["pr_date"]
    said("2026 年 2 月的附加税，也不加在按美墨加协定免税进口的加拿大与墨西哥货物上", pr[2], month("pr_date", "February"))
    say("按同一道行政令，符合美墨加协定的加拿大与墨西哥货物，仍按协定的优惠条件进口")       # EO 14257 sec. 3(d)
    has("eo_usmca", "(USMCA), continue to be eligible to enter the U.S. market under these preferential terms")
    say("近岸外包是把生产挪到邻近的国家，友岸外包是挪到友好的国家（本书的解读）",
        "中国加一指在中国之外再设一处供货的地方，以求供应链稳健（本书的解读）")
    has("pr_usmca", "entered free of duty as a good of Canada or Mexico")
    has("gn_plus1", "“China+1” strategy"), has("gn_routed", "simply routed through")
    has("ac_unitval", "rising unit values"), has("ac_indirect", "indirectly connected to China")
    has("ac_fdi", "trade and FDI in both Vietnam and Mexico")
    j = F["eo_jobs"]
    said("按第 14257 号行政令，1997—2024 年美国失去了约 500 万个制造业岗位", F["eo_date"][0], j[0], j[1], 100 * j[2])
    has("eo_jobs", "around 5 million")
    said("制造业如今只占 GDP 的 11\\%", F["eo_11pc"][0])
    said("Alfaro 与 Chor 说，美国进口品的上游度在过去 5 年略有上升，这提示更多的最后加工环节如今在美国境内做",
         F["ac_upstream"][0])
    has("ac_upstream", "which suggests")
    has("ac_dynamic", "dynamic gains from reshoring"), has("ac_static", "static welfare losses")
    told("ch42_eastasia", "研究组看不出扶持特定产业的影响，却看好与出口推动相关的干预")
    said("\\chref{ch:eastasia}讲过，世界银行 1993 年的研究组看不出扶持特定产业的影响，却看好与出口推动相关的干预",
         *told("ch42_eastasia", "世界银行 1993 年的判断"))


def court(F, Y, Q):
    d = F["sc_date"]
    said("2026 年 2 月 20 日，最高法院就两起案件作出判决", d[5], month("sc_date", "February"), d[4])
    has("sc_date", "Decided February 20, 2026")
    assert "together with No. 25-250, Trump v. V.O.S. Selections, Inc." in version("scotus_78")
    has("sco_decide", "We decide whether the International Emergency Economic Powers Act (IEEPA) authorizes")
    said("这部法律 1977 年制定，给总统应对重大外国威胁的经济工具", F["sc_1977"][0])
    has("sc_1977", "significant foreign threats")
    v = F["sco_vos"]
    assert F["sco_two"] == [2] and v[0] == 5
    said("一起案件的原告是两家小企业，另一起是五家小企业与 12 个州", v[1])
    has("sco_art1", "Article I, Section 8"), has("sco_clause", "The first Clause", "lay and collect Taxes, Duties, Imposts and Excises")
    has("sco_novest", "did not vest any part of the taxing power in the Executive Branch")
    has("sco_tax", "cannot identify any statute in which the power to regulate includes the power to tax")
    # the majority (Parts I, II-A-1, II-B): IEEPA's list of powers names no tariffs (II-B, p. 14) and its terms do not
    # authorize tariffs (II-B, p. 20). Part III (p. 20) speaks for three Justices only: the Chief Justice's own words.
    has("sco_noref", "tariffs or duties"), has("sco_hold", "not authorize")
    has("sco_econ", "We claim no special competence")
    juan = dict(zip(_rows()["id"], _rows()["juan"]))
    assert juan["sco_econ"].startswith("opinion of ROBERTS, C. J., Part III,"), juan["sco_econ"]   # a plurality, not the Court
    assert all(juan[i].startswith("opinion of the Court,") for i in ("sco_noref", "sco_hold", "sco_tax"))
    has("sco_noref", "Absent from this lengthy list of powers"), has("sco_hold", "So too here; the terms of IEEPA")
    say("这部法律列出的一长串权力里，也没有一项提到关税", "按多数意见，这部法律的条文不授权加征关税",
        "罗伯茨在第三部分里写道，法院对经济与外交并无特别的专长", "按提要，这一部分只有两位大法官加入，不是多数意见",
        "第一部分与第二部分的两节是多数意见，有五位大法官加入")
    assert "法院在多数意见里说" not in tex_text()
    has("sc_roberts", "Parts I, II–A–1, and II–B")
    has("sc_roberts", "ROBERTS, C. J.", "SOTOMAYOR, KAGAN, GORSUCH, BARRETT, and JACKSON, JJ., joined")
    assert len(re.findall(r"[A-Z]{4,}", quotes()["sc_roberts"].split("in which ")[1])) == 5      # five justices joined
    has("sc_roberts", "an opinion with respect to Parts II–A–2 and III, in which GORSUCH and BARRETT, JJ., joined.")
    assert len(re.findall(r"[A-Z]{4,}", quotes()["sc_roberts"].split("in which ")[2])) == 2      # two joined Part III
    said("按判决书前的提要，首席大法官罗伯茨（John G. Roberts Jr.，1955 年生）执笔", *told("ch75_fiscaldominance",
                                                                          "罗伯茨（John G. Roberts Jr.，1955 年生）"))
    has("sc_syllabus", "no part of the opinion of the Court", "Reporter of Decisions")
    has("sc_dissent", "KAVANAUGH, J., filed a dissenting opinion, in which THOMAS and ALITO, JJ., joined.")
    said("按提要，大法官卡瓦诺（Brett Kavanaugh，1965 年生）写了反对意见，有两位大法官加入", F["loc_kav"][0])
    has("loc_kav_court", "Supreme Court Justices")
    has("sc_refund", "refund billions of dollars", "passed on costs to consumers")
    has("sc_mess", "As was acknowledged at oral argument", "“mess.”")
    has("sc_silent", "says nothing today about whether, and if so how"), has("sc_wise", "may or may not be wise policy")
    has("sc_wise", "as a matter of text, history, and precedent, they are clearly lawful")
    has("sc_concl", "statutory text, longstanding historical practice, and relevant Supreme Court precedents",
        "I would conclude", "during declared national emergencies")
    say("他写道，多数意见对政府该不该、又该怎样退还向进口商收的几十亿美元，什么也没说",
        "他认为，按法律的条文、历来的做法与最高法院的先例，这部法律授权总统在宣布的国家紧急状态里以加征关税来管理进口",
        "也许不是，但按条文、历史与先例，它们显然合法")         # the dissent, pp. 6 and 63
    has("sc_other", "might not prevent", "most if not all of these same sorts of tariffs under other statutory authorities")
    say("他也写道，判决也许挡不住总统依据别的法律")
    s = F["sc_s122"]
    said("他举的第一个例子是 1974 年贸易法第 122 条，它允许总统加征临时的进口附加税，应对大而严重的国际收支逆差", s[1], s[0])
    has("sc_s122", "temporary import surcharge", "large and serious United States balance-of-payments deficits")
    assert "first example" in note("sc_s122")
    has("sc_restrict", "not likely to greatly restrict")
    say("所以，按他的说法，判决多半不会大大限制总统今后加关税的权力")
    pr = F["pr_date"]
    said("同一天，特朗普签署了第 11012 号公告，依据的正是第 122 条", pr[0], F["pr_122"][0])
    assert pr[1:] == [20, 2026] and F["sc_date"][4:] == [20, 2026]
    pp = F["pr_primary"]
    said("他在公告里说，顾问告诉他，美国的初次收入 2024 年变成逆差，这至少是 1960 年以来的第一次", pp[1], pp[0])
    assert "As my advisors have also informed me" in note("pr_primary")
    told("ch05_external", "\\textbf{初次收入}（跨国的工资、利息、股息与利润）")
    told("ch05_external", "\\textbf{经常账户}（$\\mathit{CA}$）记录货物与服务的进出口、\\textbf{初次收入}")
    told("ch05_external", "\\textbf{二次收入}（侨汇、援助等没有对价的转移）")
    say("\\chref{ch:external}讲过，经常账户记录货物与服务的进出口、初次收入与二次收入。初次收入是跨国的工资、利息、股息与利润，"
        "二次收入是侨汇、援助等没有对价的转移。")
    told("ch05_external", "可是 1999—2023 年，美国的初次收入每年都是顺差。")
    said("那里也讲过，1999—2023 年，美国的初次收入每年都是顺差，到 2024 年才变成逆差，为 687 亿美元",
         *told("ch05_external", "1999—2023 年"), *told("ch05_external", "到 2024 年，初次收入才变成逆差，为 687 亿美元"))
    c = F["pr_ca4"]
    said("按顾问的说法，2024 年美国的经常账户逆差占 GDP 的 4.0\\%", c[0], c[1])
    n = F["pr_niip"]
    said("按公告引的美国经济分析局的数，2024 年末，美国的净国际投资头寸是 GDP 的负 90\\%", n[0], n[1])
    assert Y["pr_niip"] == n[0]
    has("pr_niip", "According to the BEA, at the end of 2024", "as a share of GDP, was negative 90 percent")
    said("2010—2020 年，它平均是负 41\\%", n[3], n[4], n[2])
    told("ch05_external", "对外金融资产 $A$、对外负债 $L$ 与两者之差，即净头寸")
    say("\\chref{ch:external}讲过，净头寸是对外金融资产减对外负债。")
    f, t = F["pr_feb24"], F["pr_10"]
    said("按公告，从 2 月 24 日起，对进口商品加征 150 天的 10\\% 临时附加税", month("pr_feb24", "February"), f[0], t[0], t[1])
    m = F["pr_15"]
    said("按公告的转述，第 122 条最多允许 15\\%，最长 150 天，除非国会立法延长", F["pr_122"][0], m[1], m[0])
    has("pr_15", "unless extended by an Act of the Congress")
    say("临时附加税，列明的例外不加", "例外包括部分关键矿产、能源、药品、部分电子产品与乘用车等")   # paragraph 14 (a)-(m)
    has("pr_exempt", "shall not apply to the following products"), has("pr_minerals", "certain critical minerals")
    has("pr_energy", "energy and energy products")
    has("pr_pharma", "pharmaceuticals", "certain electronics", "passenger vehicles")
    assert "the exceptions" in note("pr_usmca")
    j = F["pr_jul24"]
    said("按公告，附加税定在 2026 年 7 月 24 日到期", j[1], month("pr_jul24", "July"), j[0])
    mar, octo, r24 = rate_month("2026-03"), rate_month("2026-10"), rate_year(2024)
    assert rate_month("2026-02") > mar and octo > 2 * r24
    said("实际关税率在 2026 年 3 月降到 7.9\\%，10 月是 6.7\\%，仍是 2024 年的两倍多（本书的计算）", 2026, 3, mar, 10, octo, 2024)
    net = customs()["net"]
    assert all(net[f"2026-{k:02d}"] < 0 for k in (5, 6, 7)) and net["2026-04"] > 0 and net["2026-08"] > 0
    said("按月度国库报表，2026 年 5—9 月的关税退款合计 1,344 亿美元，5—7 月的净关税收入是负的（本书的计算）", 2026, 5, 9,
         refunds(2026, range(5, 10)), 5, 7)


def cost(F, Y, Q):
    say("把世界贸易体系分裂成几个互相隔开的贸易集团，叫\\textbf{碎片化}（fragmentation；本书的概括）")
    has("wto_5pc", "splitting the world trade system into separate trade blocs", "double-digit losses")
    said("世界贸易组织 2023 年估计，这样的代价约是全球实际收入的 5\\%", Y["wto_5pc"], F["wto_5pc"][0])
    has("wto_resilient", "limit access to key resources and technologies")
    said("这让人想起普雷维什（Raúl Prebisch，1901—1986）的问题（本书的解读）", *told("ch41_development", "普雷维什（Raúl Prebisch，1901—1986）"))
    told("ch41_development", "普雷维什的问题以新的形式回来。初级产品出口国的收入随价格起落")
    say("\\chref{ch:development}讲过，普雷维什的问题以新的形式回来，初级产品出口国的收入随价格起落。")
    said("2025 年的附件二豁免了铜、部分关键矿产与能源，这些多是初级产品（本书的解读）", Y["eo_annex2"])
    l = F["lg_13"]
    said("拉加德说，一年前，多数人会以为美国关税从 1.5\\% 升到 13\\% 会是对欧元区经济的重大不利冲击", l[0], l[1])
    has("lg_13", "A year ago", "major adverse shock")
    s = F["lg_07"]
    said("她说，关税与不确定性对 2025—2027 年增长的累计影响约是 0.7 个百分点", s[1], s[2], s[0])
    said("这是与欧洲央行上一年 12 月的预测相比", 12)
    has("lg_07", "compared with our projections last December")
    x = F["lg_10pc"]
    said("她在脚注里说，美国约占欧元区出口的 10\\%", x[0])
    assert note("lg_10pc").startswith("footnote")
    said("新关税预计让欧元区对美国的出口减少约 9\\%，相当于总出口减少 0.9\\%", x[1], x[2])
    assert abs(x[0] / 100 * x[1] - x[2]) < 0.05
    said("她说，按欧洲央行工作人员的分析，欧元区内部的贸易只要增加 2\\%，就足以抵消对美国出口的损失", F["lg_2pc"][0])
    assert "Staff analysis" in note("lg_2pc") and "steel and aluminium" in note("lg_26bn")
    say("她说，增长受的这些影响，因为欧元区自己的应对而相对温和")
    say("她说，欧洲央行的工作人员还分析了直接影响物价的情景", "会让通胀偏低", "会让通胀偏高",
        "她说，在合理的假设下，两种情景的影响都有限")
    assert "staff scenarios" in note("lg_china") and "staff scenarios" in note("lg_bottle")
    said("欧盟曾宣布对约 260 亿欧元的美国商品加征反制关税，7 月达成协议后暂停", 10 * F["lg_26bn"][0], month("lg_26bn", "July"))
    has("lg_little", "little inflationary impact"), has("lg_china", "Chinese export prices being lowered further")
    has("lg_little", "relatively moderate thanks to the domestic response")
    has("lg_china", "Staff have also examined scenarios that would affect prices more directly")
    has("lg_limited", "In both cases", "limited under reasonable assumptions")
    has("lg_bottle", "more pronounced bottlenecks")
    has("ac_europe", "its share in Europe’s imports has risen")
    said("按国家统计局的数，2025 年中国对东盟与欧盟的出口都在增长，对美国的下降（本书的概括）", Y["cn_table"])
    assert F["cn_asean"][1] > 0 and F["cn_eu"][1] > 0 and F["cn_us"][1] < 0


def lookthrough(F, Y, Q):
    say("对物价水平的这种一次性上移不加理会，同时不让它变成持续的通胀，央行界叫\\textbf{看穿}（look through；本书的概括）")
    n = F["ne_date"]
    said("Nelson 2025 年 5 月在美联储理事会的工作论文里回顾了它的历史", n[1], month("ne_date", "May"))
    a = F["ne_1973"]
    said("他说，看穿的要点在 1973—1974 年就在美国公开讨论过，那时人们在考虑怎样应对第一次石油冲击", a[0], a[1])
    has("ne_accommodate", "sizable share of consumer prices", "accommodate the initial price rise")
    has("ne_insulate", "inflation expectations, are insulated from the shock")
    has("ne_1973", "first oil shock")
    said("萨缪尔森（Paul A. Samuelson，1915—2009）说这个想法来自托宾（James Tobin，1918—2002）",
         *told("ch70_stagnation", "萨缪尔森（Paul A. Samuelson，1915—2009）"),
         *told("ch71_heterogeneity", "托宾（James Tobin，1918—2002）"))
    has("ne_samuelson", "Paul Samuelson, citing James Tobin as the source of the idea")
    has("ne_output", "limiting the decline in U.S. real output and employment")
    said("按 Nelson，1970 年代，特别是在澳大利亚，决策者讨论过并赞成允许价格冲击的第一轮效应，即物价水平的一次上移", F["ne_aus"][0])
    assert "endorsed" in note("ne_rounds")
    say("据他的转述，萨缪尔森", "Nelson 说，萨缪尔森主张")
    assert note("ne_pricelevel").startswith("footnote") and note("ne_permanent").startswith("footnote")
    say("他在脚注里说，这类冲击常常是永久的变化")
    has("ne_aus", "particularly in Australia"), has("ne_rounds", "“first-round” effect", "second-rou")
    has("ne_deval", "exchange-rate devaluations or depreciations")
    has("ne_incomespol", "managed directly by incomes policy"), has("ne_separate", "largely separate")
    has("ne_incomes", "nonmonetary policies")
    z = F["ne_nz"]
    said("到新西兰在 1989—1990 年将要成为第一个实行通胀目标的国家时，想法已经变了", z[0], z[1])
    has("ne_established", "had a special role in preventing the pass-through")
    t = F["ne_term"]
    said("按 Nelson，这个做法从 1970 年代中期到 1990 年代初在几个国家的价格冲击里逐步成形，看穿这个说法到这段时期的末尾才出现",
         t[0], t[1])
    has("ne_term", "from the mid-1970s to the early 1990s", "emerging at the end of this period")
    has("ne_gst", "GST increases"), has("ne_four", "the United Kingdom, Canada, New Zealand, and Australia")
    has("ne_open", "greater openness", "broad-based national sales taxes"), has("ne_permanent", "permanent changes")
    has("ne_pricelevel", "“price-level shocks” may better describe")
    told("ch47_oil", "\\pi_t=\\pi^{e}_t-\\alpha\\,(u_t-u^{n})+\\varepsilon_t .\\label{eq:oil-curve}")
    told("ch47_oil", "冲击要么换成更多的失业，要么换成永久更高的通胀")
    say("\\chref{ch:oil}讲过，冲击要么换成更多的失业，要么换成永久更高的通胀。")
    tay = told("ch55_consensus", "1990 年 8 月 2 日伊拉克入侵科威特")
    told("ch55_consensus", "为抵消油价造成的物价上升而加息并不合适")
    told("ch55_consensus", "当时的分析认为它是暂时的")                                 # Taylor's condition
    told("ch55_consensus", "可价格的上升若是暂时的，很快就会消失，加息就不合适")
    said("\\chref{ch:consensus}讲过，泰勒（John B. Taylor，1946 年生）分析 1990 年的油价冲击",
         *told("ch55_consensus", "泰勒（John B. Taylor，1946 年生）"), tay[0])
    say("价格的上升若是暂时的，加息就不合适，当时的分析认为它是暂时的。")
    say("他的结论是，为抵消油价造成的物价上升而加息并不合适。")
    said("\\chref{ch:inflation21}讲过伯南克（Ben Bernanke，1953— ）与布兰查德（Olivier Blanchard，1948 年生）的模型",
         *told("ch74_inflation21", "伯南克（Ben Bernanke，1953— ）"), *told("ch70_stagnation", "布兰查德（Olivier Blanchard，1948 年生）"))
    told("ch74_inflation21", "他们说，弱反馈时，央行可以看穿暂时的供给冲击，这个传统的看法站得住")
    told("ch74_inflation21", "强反馈时，追补更强，价格与工资的螺旋在起作用，一次只持续一期的通胀冲击，长期作用也不可忽视了")
    say("他们说，弱反馈时，央行可以看穿暂时的供给冲击，这个传统的看法站得住。强反馈时，追补更强，价格与工资的螺旋在起作用，"
        "一次只持续一期的通胀冲击，长期作用也不可忽视了。")
    has("pw_allatonce", "\"one-time\" does not mean \"all at once.\"")
    has("br_steps", "nothing \"one-time\" or predictable", "ratcheted upward")


def debate(F, Y, Q):
    c = F["cea_july"]
    said("经济顾问委员会 2025 年 7 月说，进口商品的价格当年不但下降了，而且从 2 月起比全部商品的价格降得更快", c[0],
         month("cea_july", "July"), month("cea_find", "February"))
    a, b = F["cea_04"], F["cea_01"]
    said("按委员会的计算，2024 年 12 月到 2025 年 5 月，PCE 里的商品价格涨了 0.4\\%，其中进口的部分跌了 0.1\\%", a[1],
         month("cea_04", "December"), a[2], month("cea_04", "May"), a[0], b[0])
    has("cea_01", "fell by 0.1 percent"), has("cea_contra", "contradict claims")
    said("Gopinath 与 Neiman 说，2025 年关税对美国进口价格的传递几乎是 100\\%", Y["gn_100pc"], F["gn_100pc"][0])
    has("gn_100pc", "almost 100 percent"), has("gn_nooffset", "no evidence")
    said("Amiti、Redding 与 Weinstein 也说，到他们写作时为止，2018 年关税的归宿全落在国内的消费者身上", Y["arw_incidence"])
    has("arw_incidence", "so far")
    # the Council's method note (pp. 1-2) and its reply to the energy caveat (pp. 3-4)
    say("委员会说明，PCE 的各类商品价格不分进口与国产，进口部分是按各类商品的进口比重加权得到的",
        "委员会接着说，若是这个原因，正说明关税远不是通胀的首要因素",
        "委员会还说，不含食品与能源的核心商品里，进口部分同期的涨幅也低于全部")
    for bad in ("按报告", "通缩力量", "今年"):
        assert bad not in tex_text(), bad
    has("cea_counter", "does not identify the counterfactual"), has("cea_energy", "weighted more heavily", "contribute")
    has("cea_ifenergy", "if the lower inflation in imported goods")
    has("cea_firstorder", "due to greater energy intensity", "very much not a first-order consideration for inflation")
    has("cea_core", "imported core goods (which exclude food and energy price)", "by less than overall core goods")
    has("cea_weights", "does not distinguish category-level price indices between imported and domestic goods",
        "import intensive categories will have more weight in the import component")
    said("委员会说，进口商品与全部商品的价格从 2023 年末就开始分开，当年到那时没有明显的趋势断点", F["cea_2023"][0])
    has("cea_2023", "towards the end of 2023"), has("cea_nobreak", "no clear trend break so far this year")
    said("按委员会的分析，到 5 月为止，关税看来没有削弱进口商品压低通胀的力量", month("cea_impulse", "May"))
    has("cea_impulse", "suggests", "disinflationary impulse")
    has("gn_miss", "may miss some important examples"), has("gn_japan", "Japanese automakers cut prices")
    assert note("gn_miss").startswith("footnote 3") and "International Monetary Fund (2025)" in note("gn_japan")
    say("Gopinath 与 Neiman 在同一篇论文的脚注里也说")
    said("据他们引的国际货币基金组织 2025 年的研究，日本的汽车厂商卖到美国的价格，相对卖到别处的价格降了", 2025)
    has("wl_oneoff", "one-off increases in the price level"), has("wl_standard", "as long as inflation expectations are anchored, which they are")
    has("wl_nelson", "Edward Nelson"), has("wl_research", "avoid needlessly tightening policy")
    assert note("wl_nelson").startswith("footnote 8") and note("wl_market").startswith("footnote 11")
    say("他在脚注里引了 Nelson 的论文", "他在脚注里说，他认为调查的通胀预期不可靠")
    has("wl_cant", "In the absence of an unanchoring of inflation expectations and an acceleration of wage growth",
        "which we have not seen", "won't and can't permanently increase the inflation rate")
    has("br_skeptical", "skeptical of assurances"), has("br_principle", "in principle")
    said("他说，对未来通胀的预期会推动通胀一轮轮升级，2021 年涨价开始以后就是这样", F["br_2021"][0])
    has("wl_larger", "larger effect on inflation than I expect")
    m = F["wl_mistake"]
    said("他也已经自问，会不会犯他与美联储制定货币政策的联邦公开市场委员会的同事 2021—2022 年犯过的那种错，即以为通胀的上升只是暂时的",
         m[0], m[1])
    has("wl_mistake", "my FOMC colleagues and I", "only transitory")
    has("wl_2021", "no pandemic", "slow and slowing"), has("wl_market", "unreliable", "firmly anchored")
    has("br_softer", "softer labor market", "could help"), has("br_chains", "second-round effe"), has("br_anchored", "well anchored")
    say("巴尔在同一次讲话里也说", "这可能有助于压住通胀")          # Barr's points come after Waller's: not marked 已经
    said("近期的预期从 4 月的高点回落了，却仍高于前一年", month("br_near", "April"))
    has("pw_base", "one-time shift in the price level"), has("pw_evolve", "continue to evolve")
    has("pw_wage", "One possibility", "demand and get higher wages")
    has("pw_nottight", "not particularly tight and faces increasing downside risks")
    say("他说，一种可能是工人因物价上涨、实际收入下降而要求并拿到更高的工资", "他说，另一种可能是通胀预期上升",
        "市场与调查的长期通胀预期指标看来却仍然锚定得很好", "他也说，预期的稳定不可视为理所当然")
    has("pw_expect", "inflation expectations could move up"), has("pw_notallow", "ongoing inflation problem")
    has("pw_anchored", "longer-term inflation expectations", "market- and survey-based measures", "well anchored")
    has("pw_granted", "we cannot take the stability of inflation expectations for granted")
    assert word("pw_four", "four") == F["pw_four"][0] == 4


def sources_box(F, Y, Q):
    said("分子是财政部《月度国库报表》表 4 里每月的关税总收入，没有减去退款", 4)
    said("关税在货物入境后约 10 天内交纳，月度的比值因此与当月的进口差几天（本书的解读）", F["gn_importer"][0])
    said("普查局会修订过去的数，本书用 2026 年 12 月 17 日下载的数", 2026, 12, 17)
    assert meta()["retrieved"] == "2026-12-17" and "The pages are revised" in load_snapshot("fragmentation78_trade")[1]["notes"]
    said("2026 年 5—9 月的退款是否都来自那次判决，本书没有查到原始的说明", 2026, 5, 9)
    said("Gopinath 与 Neiman 的实际税率按出口国与税号算，用 2024 年固定的贸易权重加总，9 月末是 14.1\\%", 2024, 9,
         F["gn_141"][0])                                     # p. 5: 'the same fixed trade weights from 2024'
    say("他们在脚注里说，进口商把支出挪离了高关税的商品，按每月变动的权重算的税率因此较低")   # footnote 8
    has("gn_variable", "Importers have shifted spending away from high-tariff goods", "variable-weight measures")
    assert note("gn_variable").startswith("footnote 8")
    said("用 2024 年固定的贸易权重加总", F["gn_fixed"][0])
    has("gn_fixed", "same fixed trade weights from 2024")
    has("ac_comtrade", "product-level trade statistics (from UN Comtrade)")
    say("Alfaro 与 Chor 的份额据联合国的商品贸易统计库")
    said("本书的总额之比，2025 年 9 月是 11.02\\%（本书的计算）", 2025, 9, rate_month("2025-09"))
    a = F["ac_216"]
    say("Alfaro 与 Chor 的份额据联合国的商品贸易统计库")       # p. 5 and the source line of their Figure 3
    said("他们写中国的份额 2022 年是 16.5\\%，本书按普查局现在的数算是 16.6\\%（本书的计算）", a[3], a[2],
         share("China", 2022))
    said("Amiti、Redding 与 Weinstein 的论文据英国伦敦政治经济学院经济绩效中心的讨论稿（第 1603 号）", 1603)
    has("arw_rights", "No part of this publication may be reproduced")
    has("loc_barr", "Barr, Michael S."), has("loc_barr_mi", "University of Michigan Law School")
    has("bb_michigan", "University of Michigan Law School")
    assert not re.search(r"\d{4}", quotes()["loc_barr"])
    said("最高法院的判决读的是 2026 年 2 月 20 日的单行本，提要与各份意见分别编页", 2026, 2, 20)
    said("第 122 条的附加税按公告在 7 月 24 日到期，此后是否延长或另有安排，本书没有查到原始文件", F["pr_122"][0], 7,
         F["pr_jul24"][0])


def legacy(F, Y, Q):
    say("\\textbf{开头的问题。}" + GUIDE)
    has("lg_little", "mainly limited to")
    d = dollar()
    assert d["2026-11"] < d["2025-01"] and d["2025-12"] < d["2025-01"]
    said("多数模型说美元该升值，2025 年它却跌了（本书的概括）", 2025)
    assert "理论说" not in tex_text()
    say("就这两处的证据看，通胀主要落在加税的一方，被加税的欧元区，代价主要在增长（本书的解读）")
    assert deficit("World", 2025) > deficit("World", 2024)
    said("2025 年，逆差在国家之间挪，总的没有变小（本书的解读）", 2025)
    said("2026 年 11 月，广义美元指数是 122.8，仍比 2025 年 1 月低（本书的计算）", 2026, 11, d["2026-11"], 2025, 1)
    said("2026 年头 10 个月，中国只占美国进口的 7.9\\%，墨西哥占 17.4\\%（本书的计算）", 2026, 10, share("China", 2026),
         share("Mexico", 2026))
    said("一次性的冲击可以看穿，条件是预期稳得住；冲击一步步来，12 个月通胀高出目标的时间就更长（本书的概括）", 12)
    say("人口与技术怎样改变长期的增长与利率，是\\chref{ch:demography}的题目。")


def takeaways(F, Y, Q):
    said("2025 年美国的法定关税率升到 100 多年来的最高（Gopinath 与 Neiman）", F["gn_100yr"][0], F["gn_100yr"][1])
    said("按关税收入除以进口额，2025 年是 8.0\\%，2024 年是 2.6\\%（本书的计算）", 2025, rate_year(2025), 2024, rate_year(2024))
    e = F["gn_8094"]
    said("按 Gopinath 与 Neiman，关税对美国进口价格的传递率 2018—2019 年是 80\\%，2025 年是 94\\%", e[1], e[2], e[0],
         e[4], e[3])
    say("。后者较高很可能是因为能研究的时间较短。汇率的传递低。")
    said("2025 年，美国总的货物贸易逆差没有缩小，逆差在国家之间挪（本书的计算）", 2025)
    say("巴尔对完全看穿心存怀疑，他说物价若月复一月地涨、影响到预期，关税就可能持续推高通胀")
    said("他们说表 1 的算法粗略，也可能漏掉传递率低的例子", F["gn_crude"][0])
    d = dollar()
    assert d["2018-12"] > d["2018-01"] and d["2025-12"] < d["2025-01"]
    said("2018 年美元升了，2025 年却跌了；Gopinath 与 Neiman 认为更可能是别的政策与宏观力量把美元推向了另一边", 2018, 2025)
    said("最高法院 2026 年 2 月 20 日判决《国际紧急经济权力法》不授权总统加征关税；同一天，总统依据第 122 条加征了 150 天的附加税",
         2026, 2, 20, F["pr_122"][0], F["pr_10"][0])


def selfcheck(F, Y, Q):
    said("\\item 按式~\\eqref{eq:fragmentation-dollar}，$\\phi=0$时美元升值多少？", 0)
    said("\\item 按\\exref{ex:fragmentation-steps}，分 12 个月加税，12 个月通胀高出目标几个月？", 12, 12)


def answers(F, Y, Q):
    said("\\item $\\Gamma=\\Phi=0$，即出口商的边际成本与需求弹性都不变时", 0)
    said("\\item 约 9\\%（本书的计算）", china()["borne"])
    said("\\item 23 个月（本书的计算）", steps()["steps_months"])


def ending(F, Y, Q):
    said("2025 年 4 月宣布的关税，到 2026 年 2 月被最高法院推翻，同一天依据第 122 条加的附加税，按公告也只到 7 月（本书的概括）",
         2025, 4, 2026, 2, F["pr_122"][0], month("pr_jul24", "July"))
    assert "退款还在路上" not in tex_text()                     # 1,344 亿美元 had been refunded by September 2026


# clauses the text keeps from its sources, with the rows that quote them (row, words)
CLAUSES = (("gn_8094", "although the higher"), ("gn_crude", "crude"), ("gn_miss", "may miss"),
           ("cea_counter", "does not identify the counterfactual"), ("cea_energy", "contribute to"),
           ("wl_larger", "It is possible, of course"), ("br_principle", "that may not be the case if prices keep ris"),
           ("br_inventory", "may have had a role"), ("gn_catchup", "Probably not."),
           ("gn_otherforces", "More likely, we believe"), ("sc_mess", "As was acknowledged at oral argument"),
           ("sc_restrict", "not likely to greatly restrict"), ("sc_wise", "may or may not be wise policy"),
           ("wto_resilient", "these numbers do not capture"), ("ne_pricelevel", "may better describe"),
           ("ac_indirect", "could well remain"), ("lg_little", "so far"))


def clauses(F, Y, Q):
    for rid, words in CLAUSES:
        has(rid, words)


def headings(F, Y, Q):
    for s in ("当时的世界", "关税怎样传到物价", "关税与汇率", "分工的改道", "法院与国际收支", "碎片化的代价", "看穿供给冲击", "争论",
              "今天还剩什么"):
        say(f"\\section{{{s}}}")
    say("\\subsubsection{谁付了关税}", "\\subsubsection{该不该看穿关税带来的通胀}")


# ---------------------------------------------------------------------------------------------------
# 6. The figures (figsrc/fig_ch78.py imports these)
def tariff_panel() -> dict:
    """fig:fr_tariff (a): the book's effective tariff rate (%), every month from October 2016 to October 2026; the
    dotted lines at April 2025 (Executive Order 14257) and February 2026 (the Supreme Court's judgment)."""
    months = [ym for ym in customs().index if ym in world_imports().index]
    y = np.array([rate_month(ym) for ym in months])
    return {"months": months, "x": np.array([mid(ym) for ym in months]), "y": y, "peak": months[int(y.argmax())],
            "events": [mid("2025-04"), mid("2026-02")]}


def dollar_panel() -> dict:
    """fig:fr_tariff (b): the nominal broad dollar index, monthly, January 2016 to November 2026."""
    d = dollar()
    return {"months": list(d.index), "x": np.array([mid(ym) for ym in d.index]), "y": d.to_numpy(),
            "events": [mid("2025-04"), mid("2026-02")]}


def shares_panel() -> dict:
    """fig:fr_shares: the shares (%) of China, Mexico and Vietnam in U.S. imports of goods, 2016-2025 and January to
    October 2026."""
    yrs = list(range(2016, 2027))
    return {"years": np.array(yrs), **{p: np.array([share(p, y) for y in yrs]) for p in ("China", "Mexico", "Vietnam")}}


def figures_data() -> None:
    a = tariff_panel()
    assert a["months"][0] == "2016-10" and a["months"][-1] == "2026-10" and len(a["months"]) == 121
    assert a["peak"] == "2025-11" and round(a["y"].max(), 1) == 12.2 and a["y"][:100].max() < 4
    b = dollar_panel()
    assert len(b["months"]) == 131 and round(b["y"].max(), 1) == round(dollar()["2025-01"], 1)
    c = shares_panel()
    assert round(c["China"][-1], 1) == 7.9 and round(c["Mexico"][-1], 1) == 17.4 and round(c["Vietnam"][-1], 1) == 7.7
    assert c["Mexico"][-1] > c["China"][-1] and c["Vietnam"][-1] < c["China"][-1]
    print(f"ok the data of the figures: {len(a['months'])} months of the rate (peak {a['peak']}), {len(b['months'])} of "
          f"the dollar, {len(c['years'])} years of the shares")


# ---------------------------------------------------------------------------------------------------
# 7. The book
# what other chapters tell: (words of this chapter, chapter where it is told, words there)
EVENTS = [(GUIDE, "ch77_digitalmoney", GUIDE),
          ("特朗普（Donald Trump，1946 年生）", "ch75_fiscaldominance", "特朗普（Donald Trump，1946 年生）"),
          ("拉加德（Christine Lagarde，1956 年生）", "ch74_inflation21", "拉加德（Christine Lagarde，1956 年生）"),
          ("鲍威尔（Jerome H. Powell，1953 年生）", "ch63_minsky", "鲍威尔（Jerome H. Powell，1953 年生）"),
          ("凯恩斯（John Maynard Keynes，1883—1946）", "ch16_mercantilism", "凯恩斯（John Maynard Keynes，1883—1946）"),
          ("罗伯茨（John G. Roberts Jr.，1955 年生）", "ch75_fiscaldominance", "罗伯茨（John G. Roberts Jr.，1955 年生）"),
          ("普雷维什（Raúl Prebisch，1901—1986）", "ch41_development", "普雷维什（Raúl Prebisch，1901—1986）"),
          ("萨缪尔森（Paul A. Samuelson，1915—2009）", "ch70_stagnation", "萨缪尔森（Paul A. Samuelson，1915—2009）"),
          ("托宾（James Tobin，1918—2002）", "ch71_heterogeneity", "托宾（James Tobin，1918—2002）"),
          ("泰勒（John B. Taylor，1946 年生）", "ch55_consensus", "泰勒（John B. Taylor，1946 年生）"),
          ("伯南克（Ben Bernanke，1953— ）", "ch74_inflation21", "伯南克（Ben Bernanke，1953— ）"),
          ("布兰查德（Olivier Blanchard，1948 年生）", "ch70_stagnation", "布兰查德（Olivier Blanchard，1948 年生）"),
          ("一国与许多贸易伙伴之间的汇率，按贸易权重加权平均，叫有效汇率", "ch05_external",
           "一国与许多贸易伙伴之间的汇率，按贸易权重加权平均，叫\\textbf{有效汇率}"),
          ("对某一国的双边逆差仍然常被说成损失", "ch16_mercantilism", "对某一国的双边逆差仍然常被说成损失"),
          ("这个式子没有说谁是因、谁是果", "ch05_external", "没有说谁是因、谁是果"),
          ("英镑要贬值得比 25\\% 多得多，生活费用才会上涨 10\\%", "ch29_depressionworld", "英镑要贬值得比 25\\% 多得多，生活费用才会上涨 10\\%"),
          ("贬值对限制进口的作用与同样税率的关税一样大", "ch29_depressionworld", "对限制进口的作用与同样税率的关税一样大"),
          ("浮动时，收入由 LM 一个方程决定，财政政策只改变汇率。", "ch37_mundell", "浮动时，收入由 LM 一个方程决定，财政政策只改变汇率。"),
          ("研究组看不出扶持特定产业的影响，却看好与出口推动相关的干预", "ch42_eastasia", "研究组看不出扶持特定产业的影响，却看好与出口推动相关的干预"),
          ("初次收入是跨国的工资、利息、股息与利润", "ch05_external", "\\textbf{初次收入}（跨国的工资、利息、股息与利润）"),
          ("到 2024 年才变成逆差，为 687 亿美元", "ch05_external", "到 2024 年，初次收入才变成逆差，为 687 亿美元"),
          ("普雷维什的问题以新的形式回来，初级产品出口国的收入随价格起落", "ch41_development",
           "普雷维什的问题以新的形式回来。初级产品出口国的收入随价格起落"),
          ("冲击要么换成更多的失业，要么换成永久更高的通胀", "ch47_oil", "冲击要么换成更多的失业，要么换成永久更高的通胀"),
          ("需求与预期都不变，物价也会多涨一截", "ch47_oil", "需求与预期都不变，物价也会多涨一截"),
          ("当时的分析认为它是暂时的", "ch55_consensus", "当时的分析认为它是暂时的"),
          ("一次只持续一期的通胀冲击，长期作用也不可忽视了", "ch74_inflation21", "一次只持续一期的通胀冲击，长期作用也不可忽视了"),
          ("经常账户记录货物与服务的进出口、初次收入与二次收入", "ch05_external",
           "\\textbf{经常账户}（$\\mathit{CA}$）记录货物与服务的进出口、\\textbf{初次收入}"),
          ("二次收入是侨汇、援助等没有对价的转移", "ch05_external", "\\textbf{二次收入}（侨汇、援助等没有对价的转移）"),
          ("为抵消油价造成的物价上升而加息并不合适", "ch55_consensus", "为抵消油价造成的物价上升而加息并不合适"),
          ("弱反馈时，央行可以看穿暂时的供给冲击，这个传统的看法站得住", "ch74_inflation21", "弱反馈时，央行可以看穿暂时的供给冲击，这个传统的看法站得住"),
          ("强反馈时，追补更强，价格与工资的螺旋在起作用", "ch74_inflation21", "强反馈时，追补更强，价格与工资的螺旋在起作用"),
          (NEXT, "ch79_demography", NEXT)]
# the chapters this chapter names, with their files
LATER = {"ch:mundell": "ch37_mundell", "ch:inflation21": "ch74_inflation21", "ch:oil": "ch47_oil",
         "ch:external": "ch05_external", "ch:mercantilism": "ch16_mercantilism",
         "ch:depressionworld": "ch29_depressionworld", "ch:eastasia": "ch42_eastasia",
         "ch:development": "ch41_development", "ch:consensus": "ch55_consensus", "ch:demography": "ch79_demography"}
# the chapters that point here
POINTERS = ("ch16_mercantilism", "ch41_development", "ch42_eastasia", "ch47_oil", "ch55_consensus", "ch74_inflation21",
            "parts")
# the persons of this chapter with their dates: their first mention (as a person) gives them
PERSONS = (("特朗普", "特朗普（Donald Trump，1946 年生）"), ("拉加德", "拉加德（Christine Lagarde，1956 年生）"),
           ("巴尔", "巴尔（Michael S. Barr，生卒年未详）"), ("沃勒", "沃勒（Christopher J. Waller，1959 年生）"),
           ("鲍威尔", "鲍威尔（Jerome H. Powell，1953 年生）"), ("凯恩斯", "凯恩斯（John Maynard Keynes，1883—1946）"),
           ("罗伯茨", "罗伯茨（John G. Roberts Jr.，1955 年生）"), ("卡瓦诺", "卡瓦诺（Brett Kavanaugh，1965 年生）"),
           ("普雷维什", "普雷维什（Raúl Prebisch，1901—1986）"), ("萨缪尔森", "萨缪尔森（Paul A. Samuelson，1915—2009）"),
           ("托宾", "托宾（James Tobin，1918—2002）"), ("泰勒", "泰勒（John B. Taylor，1946 年生）"),
           ("伯南克", "伯南克（Ben Bernanke，1953— ）"), ("布兰查德", "布兰查德（Olivier Blanchard，1948 年生）"))


def book(F, Q):
    """Life dates and what other chapters tell."""
    t = tex_text()
    for here, ch, there_ in EVENTS:
        assert here in t, here
        assert there_ in chapter(ch), (ch, there_)
    assert chapter("ch77_digitalmoney").rstrip().endswith(GUIDE)
    assert "\\guidequestion{" + NEXT + "}" in chapter("ch79_demography")
    named = set(re.findall(r"\\chref\{(ch:[^}]+)\}", t)) | set(re.findall(r"\\nameref\{(ch:[^}]+)\}", t))
    assert named == set(LATER), sorted(named ^ set(LATER))
    for label, ch in LATER.items():
        assert f"\\label{{{label}}}" in (ROOT / "zh" / f"{ch}.tex").read_text(encoding="utf-8"), (label, ch)
    for ch in POINTERS:
        assert re.search(r"\\(?:chref|ref|nameref)\{ch:fragmentation\}", chapter(ch)), ch
    body = t[t.index("\\end{chapterguide}"):]
    for name, words in PERSONS:
        assert body.count(words) == 1, name
        assert body.index(name) == body.index(words), name             # the first mention gives the dates
    assert F["loc_waller"][0] == 1959 and F["loc_kav"][0] == 1965 and not F.get("loc_barr")
    # the Latin-script authors carry no dates
    for name in ("Gopinath", "Neiman", "Amiti", "Redding", "Weinstein", "Alfaro", "Chor", "Nelson"):
        assert not re.search(name + r"（[^）]*(?:年生|\d{4}—\d{4}|生卒年)", t), name
    print(f"ok {len(EVENTS)} statements of other chapters, {len(LATER)} other chapters named, {len(POINTERS)} chapters "
          f"point here, {len(PERSONS)} persons first named with their dates")


# the bibliography item of each document of the snapshot
ITEM_OF = {"eo14257_78": "eo14257", "eo14266_78": "eo14266", "p11012_78": "procl11012", "scotus_78": "scotus2026",
           "powell_78": "powell2025jh", "waller_78": "waller2025", "barr_78": "barr2025", "wallerbio_78": "frbbio78",
           "barrbio_78": "frbbio78", "nelson_78": "nelson2025", "arw_78": "arw2019", "gn_78": "gn2025",
           "ac_78": "alfaro2023", "wto_78": "wto2023", "cea_78": "cea2025", "lagarde_78": "lagarde2025",
           "cnstat_78": "nbs2026", "loc_waller78": "loc78", "loc_kavanaugh78": "loc78", "loc_barr78": "loc78"}
# the data snapshots, their documents and their items
DATA = (("fragmentation78_trade", ("census_world78", "census_china78", "census_mexico78", "census_vietnam78"), "census78"),
        ("fragmentation78_customs", ("mts_customs78",), "mts78"), ("fragmentation78_dollar", ("g5_dollar78",), "frbg578"))
# the works of other chapters' blocks this chapter cites (authority records and Keynes's essay)
OTHERS = {"loc75", "loc74", "loc63", "loc54", "loc28", "loc57", "loc45", "loc39", "keynes1931", "bnf29",
          "scotusbio2026"}
OWN = set(ITEM_OF.values()) | {item for _, _, item in DATA}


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


def pages(src: str, which: int, part: str | None = None) -> list[int]:
    """The printed (which=1) or PDF (which=2) pages of the rows of a PDF (of a part of the slip opinion)."""
    ps = []
    for r in _own().itertuples():
        if r.file != src:
            continue
        if part is None:
            m_ = re.fullmatch(r"p\. (-?\d+) \(PDF p\. (\d+)\)", r.juan)
        else:
            m_ = re.fullmatch(re.escape(part) + r", p\. (\d+) \(PDF p\. (\d+)\)", r.juan)
        if m_:
            ps.append(int(m_.group(which)))
    return ps


def unnumbered(src: str) -> list[int]:
    return [int(m_.group(1)) for r in _own().itertuples() if r.file == src
            for m_ in [re.fullmatch(r"unnumbered \(PDF p\. (\d+)\)", r.juan)] if m_]


PART_ZH = {"syllabus": "提要", "opinion of the Court": "法院意见", "opinion of ROBERTS, C. J., Part III": "罗伯茨意见的第三部分",
           "KAVANAUGH, J., dissenting": "卡瓦诺的反对意见"}


def page_list(src: str) -> str:
    """What the bibliography says of the pages of a document."""
    if src == "scotus_78":
        return "；".join(f"{PART_ZH[p]}第 {runs(pages(src, 1, p))} 页（PDF 第 {runs(pages(src, 2, p))} 页）"
                        for p in PARTS)
    front = unnumbered(src)
    head = f"不编页码的 PDF 第 {runs(front)} 页与" if front else ""
    printed, pdf = pages(src, 1), pages(src, 2)
    off = OFFSETS[src]
    return f"{head}第 {runs(printed)} 页（PDF 第 {runs(pdf)} 页；印刷页码 = PDF 页码 {'+' if off >= 0 else '−'} {abs(off)}）"


@lru_cache(maxsize=None)
def block() -> tuple[str, dict[str, str], dict[str, str]]:
    """The bibliography block of Chapter 78, its items and all items of the bibliography."""
    bib = (ROOT / "references_zh.tex").read_text(encoding="utf-8")
    start = bib.index("% ---- 第 78 章")
    following = re.search(r"^% ---- 第 \d+ 章", bib[start + 1:], re.MULTILINE)
    end = start + 1 + following.start() if following else bib.index("\\end{thebibliography}")
    text = bib[start:end]
    assert bib.index("% ---- 第 77 章") < start
    items = {m_.group(1): m_.group(2) for m_ in re.finditer(r"\\bibitem\{([^}]+)\}(.*)", text)}
    allitems = {m_.group(1): m_.group(2) for m_ in re.finditer(r"\\bibitem\{([^}]+)\}(.*)", bib)}
    keys = re.findall(r"\\bibitem\{([^}]+)\}", bib)
    assert len(keys) == len(set(keys)), "a key is used twice"
    for k, body in items.items():
        assert not re.search(r"(?<!\\)%", body), k                     # a % in a URL must be written \%
    return text, items, allitems


def unescape(s: str) -> str:
    return re.sub(r"\\([$%&_#~])", r"\1", re.sub(r"\\url\{([^}]*)\}", r"\1", s)).replace("--", "-")


def witnesses(F, Q):
    """The licences and the bibliography block of the chapter."""
    m = meta()
    lic = m["license"]
    for words in ("in the public domain", "'Reproduction is permitted provided that the source is acknowledged', row ecb_repro",
                  "paraphrased only, never quoted in the book", "short phrases in Chinese translation only, otherwise paraphrased",
                  "at most a few words quoted", "The copies read are not committed",
                  "No figure, chart or table of any source is reproduced", "the printing marks of the GPO's PDFs",
                  "of Kavanaugh's record only the year of birth in its heading and its note on the Supreme Court are used"):
        assert words in lic, words
    assert "@" not in str(m)
    for words in ("each PDF quotation was found on the one PDF page its juan column gives",
                  "each part (the syllabus, the opinion of the Court, the concurrences and the dissents) paged from 1",
                  "which the text layer joins as 'tradeweighted'", "the book writes 生卒年未详"):
        assert words in m["notes"], words
    text, items, allitems = block()
    assert FETCH in unescape(text)
    assert "fragmentation78\\_facts" in text
    assert f"共 {len(items)} 条" in text
    assert set(items) == OWN, sorted(set(items) ^ OWN)
    for key in OWN - {"loc78", "nbs2026", "arw2019", "census78", "mts78", "frbg578"}:
        assert "正文里的中文是本书的翻译" in items[key], key
    assert "中文原文：正文只用数字，不引原文" in items["nbs2026"]
    assert "只转述，不引原文" in items["arw2019"]
    for key in ("eo14257", "eo14266", "procl11012", "scotus2026", "powell2025jh", "waller2025", "barr2025", "frbbio78",
                "nelson2025", "cea2025", "census78", "mts78", "frbg578"):
        assert "公有领域" in items[key], key
    # every document is named by its URL and SHA-256
    for key, s in m["sources"].items():
        body = allitems[ITEM_OF[key]]
        assert unescape(s["url"]) in unescape(body), key
        assert s["sha256"] in body, key
    for snap, keys, item in DATA:
        docs = load_snapshot(snap)[1]["documents"]
        assert set(docs) == set(keys), snap
        for key in keys:
            assert docs[key]["sha256"] in items[item] and unescape(docs[key]["url"]) in unescape(items[item]), key
        assert f"{snap.replace('_', chr(92) + '_')}.csv" in items[item] and "2026 年 12 月 17 日下载" in items[item], item
    # the pages of each PDF, as the snapshot's rows have them
    for src in list(OFFSETS) + ["scotus_78"]:
        want = page_list(src)
        assert want in allitems[ITEM_OF[src]], (src, want)
    # the other chapters' items say what this chapter uses
    for item in OTHERS:
        assert "第 78 章另用" in allitems[item], item
    cited = {k.strip() for c in re.findall(r"\\cite\{([^}]+)\}", tex_text()) for k in c.split(",")}
    assert cited <= set(allitems), sorted(cited - set(allitems))
    own = set(items)
    others = cited - own
    assert others == OTHERS, sorted(others ^ OTHERS)
    assert own <= cited, sorted(own - cited)
    print(f"ok {len(cited)} works cited, {len(items)} in the bibliography block of Chapter 78")


MARKERS = {"本书的解读": 56, "本书的计算": 40, "本书的概括": 31, "本书的设定": 6, "本书的核对": 4, "本书的推导": 9}
KEY_TERMS = (("实际关税率", "effective tariff rate"), ("归宿", "incidence；本书的解读"), ("关税传递率", "tariff pass-through"),
             ("碎片化", "fragmentation；本书的概括"), ("看穿", "look through；本书的概括"))


def counts() -> None:
    """The editor's limits: “不能” at most about ten; the forbidden words; the two debates left open; the boxes."""
    t = tex_text()
    main_ = re.sub(r"\\begin\{deeper\}\[史料说明\].*?\\end\{deeper\}", "", t, flags=re.DOTALL)
    n = t.count("不能")
    print(f"ok “不能” {n} times")
    assert n <= 10, n
    for words in ("没能取得", "没有取得", "没有读到", "没有读", "无法访问", "只读到", "查不到", "没有查到"):
        assert words not in main_, words                                      # only in the 史料说明
    narrative = re.sub(r"“[^”]*”", "", t)
    for bad in ("这一节回答", "不是因为", "详见", "\\textsc", "\\underline", "\\clearpage", "值得注意", "如前所述"):
        assert bad not in narrative, bad
    assert not re.search(r"(?<![意看])见\\(?:chref|secref|figref|tabref|exref|eqref)", t)
    assert "图~\\ref" not in t                                   # figures by \figref
    # pointers to other chapters only as "X 是\chref{…}的题目", "\chref{…}讲过" or "\chref{…}的…"
    for m_ in re.finditer(r"\\chref\{[^}]+\}", main_):
        after = main_[m_.end():m_.end() + 8]
        before = main_[max(0, m_.start() - 12):m_.start()]
        ok = (after.startswith("讲过") or after.startswith("的") or after.startswith("\\enspace")
              or "是" in before[-2:])
        assert ok, main_[max(0, m_.start() - 20):m_.end() + 12]
    for box in re.findall(r"\\begin\{compare\}.*?\\end\{compare\}", t, flags=re.DOTALL):
        assert "\\chref" not in box, box[:60]
    # documents are not the subjects of sentences: the author is named
    for bad in ("报告说", "演讲说", "演说说", "论文说", "书里说", "表说", "表注说", "注说", "网页说", "备忘录说", "新闻稿说",
                "记录说", "讲话说", "摘要说", "讲稿说", "综述说", "文档说", "工作簿说", "脚注说", "手册说", "声明说",
                "信说", "评述说", "公报说", "序言说", "法令说", "决定说", "通知说", "文章说", "统计说", "计划说",
                "数据显示", "调查显示", "正文说", "演讲里写", "条约说", "年报说", "报告提出", "法令要求", "报告用",
                "大事记说", "幻灯片说", "演示文稿说", "证词说", "数据就是", "方案说", "要旨说", "调查说", "年表说",
                "指引说", "专栏说", "工作论文说", "稿子说", "辞说", "纪要说", "评估说", "检讨说", "问答说", "勘误说",
                "图注说", "回应说", "评论说明", "表里说", "判决说", "裁决说", "记者会说", "模型显示", "博客说",
                "工作簿给", "论文估计", "图显示", "统计量表明", "数据表明", "实录说", "公告说", "文件说", "电讯说",
                "解读说", "附注说", "法律说", "法案说", "报道说", "报道说明", "报表给出", "条例说", "摘要显示",
                "名单说", "报告显示", "战略说", "框架说", "回顾说", "意见说", "提要说", "规范档说", "结论说",
                "提案说", "页面说", "协议说", "结论里说", "公报里说", "行政令说", "白皮书说", "简报说", "附件说",
                "法令规定", "法律要求", "行政令要求", "条例要求", "白皮书提出", "前言说", "行政令把", "公告从",
                "意见的结论是", "行政令提高", "行政令给", "公告依据"):
        assert bad not in t, bad
    for bad in ("的一方可以说", "一方可以回应", "可以这样回应"):
        assert bad not in t, bad
    frame = re.compile(r"按[^，。；“”]{0,40}?的(?:说法|转述|解释|估计|叙述|描述|判断|概括|统计|数|记录|计算|整理|表|指数|数据库|定义|分类|综述|数据|区分|说明|模型|汇率|大事记|写法|日平均|月平均|口径|资产负债表|年表|模拟|设定|参数|预计|月度数据|整数|序列|工作簿|名义 GDP|日数据|审计|月度指数|数字|CPI 指数|乘数|奥肯定律|规定|实际价格|费雪关系|方程|名单|分法|框架|回顾|年报|周数据|解读|汇总|估算|问答|进展报告|白皮书|看法)")
    for s in re.split(r"(?<=[。？！])|\n", re.sub(r"“[^”]*”", "“”", main_)):
        assert len(frame.findall(s)) <= 1, s
    # the two debates are left open, each side with its own reply
    part = main_[main_.index("\\section{争论}"):main_.index("\\section{今天还剩什么}")]
    debates = re.split(r"\\subsubsection\{[^}]*\}", part)[1:]
    assert len(debates) == 2
    for d in debates:
        assert re.search(r"至今没有定论。\s*$", d.rstrip()), d[-120:]
        assert "两方各有回应" in d
        assert "已经说" in d                     # a concession made before the other side's claim
    for words, k in MARKERS.items():
        assert t.count(words) == k, (words, t.count(words))
    for s in re.split(r"(?<=[。？！])|\n", re.sub(r"“[^”]*”", "“”", main_)):
        if s.startswith("\\guideprereq{"):
            continue
        if s.startswith("\\cmprow{"):
            assert all(cell.count("；") <= 1 for cell in s.split("}{")), s
            continue
        assert s.count("；") <= 1, s
    assert t.count("\\begin{compare}") == 1 and t.count("\\begin{case}") == 1 and t.count("\\begin{pitfall}") == 0
    assert t.count("\\cmpsum{") == 1
    raw = TEX.read_text(encoding="utf-8")
    assert len(re.findall(r"\\end\{compare\}\n% 据: ", raw)) == 1 and len(re.findall(r"\\end\{case\}\n", raw)) == 1
    # the compare box comes after the terms it uses
    assert t.index("\\textbf{关税传递率}") < t.index("两种让进口变贵的办法")
    assert t.count("\\begin{deeper}[史料说明]") == 1 and t.count("\\begin{deeper}") == 1
    assert t.count("\\begin{keyeq}") == 2 and t.count("\\begin{equation}") == 1 and t.count("\\begin{align}") == 0
    assert t.count("\\begin{example}") == 3 and t.count("\\fig{") == 2 and t.count("\\begin{table}") == 0
    for f in ("fr_tariff", "fr_shares"):
        assert "{fig:" + f + "}" in t and "\\figref{fig:" + f + "}" in t, f
    for label in ("ex:fragmentation-china", "ex:fragmentation-mundell", "ex:fragmentation-steps"):
        assert f"\\label{{{label}}}" in t, label
    for label in ("eq:fragmentation-pass", "eq:fragmentation-dollar", "eq:fragmentation-cpi"):
        assert f"\\label{{{label}}}" in t and f"\\eqref{{{label}}}" in t, label
    case = t[t.index("\\begin{case}"):t.index("\\end{case}")]
    assert "越南与墨西哥" in case[:30]                               # the case box is outside the US and Europe
    body = t[t.index("\\end{chapterguide}"):]
    body = re.sub(r"\\(?:sub)*section\{[^}]*\}", lambda m_: " " * len(m_.group(0)), body)
    for term, en in KEY_TERMS:
        bold = f"\\textbf{{{term}}}（{en}）"
        assert t.count(bold) == 1, bold
        assert body.index(term) == body.index(bold) + len("\\textbf{"), term
    # the colours of the captions (STYLE §7): the tariff rate is FISCAL purple, the dollar and the shares EXTERNAL
    for words in ("%（紫色）", "（橙色）", "灰色点线", "中国（橙色实线）、墨西哥（深橙色虚线与方块）、越南（浅橙色点划线）"):
        assert words.replace("%", "\\%") in t or words in t, words
    for bad in ("蓝色", "琥珀色", "朱红色"):
        assert bad not in t, bad
    print("ok " + "，".join(f"{w_} {t.count(w_)}" for w_ in MARKERS))


def main() -> None:
    df = _rows()
    F, Y, Q = facts(), years(), quotes()
    check_readings(df)
    check_text()
    example_china(F, Y)
    example_mundell(F, Y)
    example_steps(F, Y)
    for part in (guide, opening, world, prices, dollar_section, reroute, court, cost, lookthrough, debate, sources_box,
                 legacy, takeaways, selfcheck, answers, ending, headings, clauses):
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
