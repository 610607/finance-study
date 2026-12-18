"""Chapter 81 (宏观数据的可靠性): every number and every quotation in zh/ch81_datareliability.tex.

    python3 checks/check_ch81.py

Inputs:
  datareliability81_facts   quotations of the chapter's sources with their page: Harrison's essay in the Hoover Digest
                            (2009 No. 1), his Warwick Economic Research Paper 662 (2003) and the postprint of his article
                            in the Journal of Comparative Economics (2011); Bolt and van Zanden (Maddison-Project Working
                            Paper WP-15, 2020); Bolt, Inklaar, de Jong and van Zanden (GGDC Research Memorandum 174,
                            2018); Martinez (Becker Friedman Institute Working Paper 2021-78); Fixler, de Francisco and
                            Schaaf (Survey of Current Business, August 2024); the European Commission's report on Greek
                            government deficit and debt statistics (8 January 2010, the copy Chapter 69 read); the
                            announcement and the interview of China's National Bureau of Statistics on the revision of
                            2023 GDP (27 December 2024); the Library of Congress's authority records of Gorbachev and
                            Akhromeev. data/fetch/datareliability81.py fetches the documents and checks each quotation
                            (a PDF's on its page).
  zh/...                    the statements of other chapters that this chapter repeats (EVENTS, told()); the chapters
                            that point here (POINTERS)

This script

1. reads the numbers of every row of datareliability81_facts from its quotation by the rules of READINGS (or every
   figure, ALL) and compares them with the value column;
2. checks that the text quotes nothing word for word (no “…”);
3. checks each number of the text with said(): the phrase is in the text and each number is the value of a row, a
   number another chapter prints or a result of the book's arithmetic; every Arabic number of the text must lie in a
   phrase said() read (coverage()); every chain a = b of plain arithmetic in the text's math holds (arithmetic());
4. checks the two examples (the rebasing of eq:datareliability-extrap and the compounding of an overstated growth
   rate), the data of the figures (figsrc/fig_ch81.py imports them from here), the dates, the life dates, what other
   chapters tell, the licences and the bibliography block;
5. lists the rows no "% 据:" anchor of the text names (common.anchors).

The chapter estimates nothing: its arithmetic is sums, ratios and compound growth, done here with the standard library
and NumPy.

Set CH81_TEX to a scratch copy of the chapter to run the checks on it (mutation tests).
"""
from __future__ import annotations
import os
import re
import unicodedata
from fractions import Fraction
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from common import ROOT, anchors, load_snapshot, quoted

TEX = Path(os.environ.get("CH81_TEX", ROOT / "zh" / "ch81_datareliability.tex"))   # a scratch copy for mutation tests
GUIDE = "苏联、毛泽东时期和纳粹时期的统计能信多少？前现代的 GDP 怎样重建？"     # Chapter 80's last words
NEXT = "利率、通胀预期、汇率和大宗商品，怎样进入资产定价？"                     # Chapter 82's guide question
FETCH = "data/fetch/datareliability81.py"
SNAP = "datareliability81_facts"
RETRIEVED = "2026-12-18"
MONTHS = {"January": 1, "February": 2, "March": 3, "April": 4, "May": 5, "June": 6, "July": 7, "August": 8,
          "September": 9, "October": 10, "November": 11, "December": 12}
# the numbers some quotations write in words ('two-thirds' is read as two and thirds, 'a quarter of' as 1/4)
WORDS = {"zero": 0, "one": 1, "two": 2, "Two": 2, "three": 3, "four": 4, "six": 6, "Six": 6, "seven": 7, "eleven": 11,
         "thirds": 3, "fifths": 5, "quarter": 0.25}
BILLION = 10                                 # 亿 per billion


# ---------------------------------------------------------------------------------------------------
# Loaders
def num(s: str) -> float:
    """A number of the value column: '7', '-2.0', a fraction '1/3' or a number in words ('two')."""
    if s in WORDS:
        return float(WORDS[s])
    return float(Fraction(s)) if "/" in s else float(s)


@lru_cache(maxsize=None)
def _rows() -> pd.DataFrame:
    """The rows of datareliability81_facts."""
    df, m = load_snapshot(SNAP, dtype=str, keep_default_na=False)
    assert m["used_in"] == [81] and m["fetch"] == FETCH and m["retrieved"] == RETRIEVED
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


def yi(billions: float) -> float:
    """Billions (of rubles, dollars) in 亿."""
    return billions * BILLION


# ---------------------------------------------------------------------------------------------------
# The book's arithmetic: the table of Harrison (2003), the Greek revisions, the examples
# Harrison's table 1 (1980): the row ids, top to bottom as he prints them; each row: billion rubles, % of total budget
# outlays, % of NMP, % of GNP
TABLE = ("t_diahi", "t_leehi", "t_dialo", "t_cia", "t_leelo", "t_stein", "t_b1989", "t_sipri", "t_contemp")
WESTERN = ("t_diahi", "t_leehi", "t_dialo", "t_cia", "t_leelo", "t_stein", "t_sipri")        # the outside estimates
HIGH = ("t_diahi", "t_leehi", "t_dialo", "t_cia", "t_leelo", "t_stein")                          # 13-17% of GNP
YEARS_GR = (2000, 2001, 2002, 2003)


@lru_cache(maxsize=None)
def soviet() -> dict:
    """fig:dr_soviet: the nine estimates of Harrison's table 1 as % of GNP, with their group (high, 8%, published)."""
    F = facts()
    gnp = {rid: F[rid][3] for rid in TABLE}
    group = {rid: "high" if rid in HIGH else "eight" if rid in ("t_b1989", "t_sipri") else "published" for rid in TABLE}
    assert all(13 <= gnp[r] <= 17.5 for r in HIGH)                                   # 'between 13 and 17 per cent'
    assert all(abs(gnp[r] - 8) < 0.5 for r in ("t_b1989", "t_sipri"))                 # 'about 8 per cent'
    assert abs(gnp["t_contemp"] - 3) < 0.5                                            # 'the 3 per cent'
    assert list(gnp.values()) == sorted(gnp.values(), reverse=True)                   # printed from the largest
    for rid in TABLE:                                                                 # each row: shares of one sum
        r = F[rid]
        assert r[1] > r[2] > r[3] > 0 and r[0] > 0, rid
        assert abs(r[2] / r[3] - F["t_contemp"][2] / F["t_contemp"][3]) < 0.03, rid    # one NMP and one GNP for all
    return {"ids": TABLE, "gnp": gnp, "group": group}


@lru_cache(maxsize=None)
def greece() -> dict:
    """fig:dr_greece: (a) the deficits of 2000-2003 notified in March and September 2004 and the military expenditure
    the September notification added (table 1 of the Commission's report, % of GDP); the rest of the revision is
    September less March less military. (b) the revisions of October 2009."""
    F = facts()
    march = [-x for x in F["g_t_march"][1:]]
    sept = [-x for x in F["g_t_sept"][1:]]
    mil = F["g_t_mil"]
    rev = [s - m for s, m in zip(sept, march)]
    rest = [r - x for r, x in zip(rev, mil)]
    # the components of table 1, 2000-2003 (a component with one figure is of 2003): they add up to the revision
    comp = np.array([[0, 0, 0, F["g_t_tax"][0]], [0, 0, 0, F["g_t_eu"][0]], [0, 0, 0, F["g_t_postal"][0]], mil,
                     F["g_t_ss"], F["g_t_int"]])
    assert np.all(np.abs(comp.sum(axis=0) - np.array(rev)) <= 0.1 + 1e-9), (comp.sum(axis=0), rev)   # rounding
    largest = [["tax", "eu", "postal", "mil", "ss", "int"][k] for k in comp.argmax(axis=0)]
    g77, g125 = F["g_77"], F["g_125"]
    return {"years": YEARS_GR, "march": march, "sept": sept, "mil": mil, "rev": rev, "rest": rest,
            "largest": largest, "b_years": (int(g77[0]), int(g125[0])), "b_before": (g77[1], g125[1]),
            "b_after": (g77[3], g125[2])}


@lru_cache(maxsize=None)
def rebase() -> dict:
    """ex:datareliability-rebase: 450 and 1,500 international dollars in 1950 and 1990; the new base 23% lower."""
    y50, y90, cut = 450.0, 1500.0, facts()["r_china23"][3] / 100
    new50, new90 = y50 * (1 - cut), y90 * (1 - cut)
    g_old = (y90 / y50) ** (1 / 40) - 1
    g_new = (new90 / new50) ** (1 / 40) - 1
    assert abs(g_old - g_new) < 1e-12
    return {"y50": y50, "y90": y90, "cut": cut, "new50": new50, "g": g_old}


@lru_cache(maxsize=None)
def compound() -> dict:
    """ex:datareliability-compound: true growth 5% (3% in the self-check), sigma = 0.35, 21 years (1992-2013)."""
    F = facts()
    sigma = F["mz_sigma"][0]
    assert abs(F["mz_sigma"][2] * (1 + sigma) - F["mz_sigma"][1]) < 0.05                     # 2% -> 2.7%
    n = F["mz_sample"][1] - F["mz_sample"][0]
    rep = 0.05 * (1 + sigma)
    gap = ((1 + rep) / 1.05) ** n - 1
    lvl = [1.1 * 1.05 ** t for t in range(5)]                                                  # 10% more every year
    assert all(abs(b / a - 1.05) < 1e-12 for a, b in zip(lvl, lvl[1:]))
    return {"sigma": sigma, "n": n, "rep": rep, "gap": gap, "rep3": 0.03 * (1 + sigma)}


# ---------------------------------------------------------------------------------------------------
# 1. Readings of the quotations
FIGURES = re.compile(r"((?<![\w)%.,])[-−])?(\d[\d,]*(?:\.\d+)?|\.\d+)")


def figure(s: str) -> float:
    """'7,170', '.27', '-0.4', '−0.75' and full-width digits."""
    return float(unicodedata.normalize("NFKC", s).replace(",", "").replace("−", "-"))


HOW = {"num": figure, "word": lambda s: float(WORDS[s]), "spaced": lambda s: float(s.replace(" ", ""))}
# id -> [(phrase, how)], in order. A phrase 'context|word' is searched from the end of the previous match and read from
# `word`. Harrison (2003) prints 77 294.2 with a space.
READINGS: dict[str, list[tuple[str, str]]] = {
    "hv_sipri": [("Take |1980", "num"), ("estimate, |48.7", "num"), ("nearly |three", "word"), ("figure, |17.1", "num")],
    "hv_four": [("was |four", "word")],
    "hv_twothree": [('"|Two', "word"), ("or |three", "word")],
    "hv_zero": [("was |zero", "word")],
    "hv_aug87": [("August |6", "num"), (", |1987", "num"), ("next |two", "word"), ("to |three", "word")],
    "hv_criteria": [("Beliakov's |two", "word")],
    "hv_threefifths": [("a |three", "word"), ("-|fifths", "word")],
    "hv_davies": [("by |1932", "num"), (", |two", "word"), ("-|thirds", "word"), ("to |7", "num")],
    "hv_six": [("|Six", "word")],
    "hv_quarter": [("a |quarter", "word")],
    "hv_theseven": [("The |seven", "word"), ("of |20", "num")],
    "hv_gosplan": [("|two", "word")],
    "h3_groups": [("table |1", "num"), ("into |three", "word")],
    "h3_mg": [("In |1989", "num"), ("to |77 294.2", "spaced"), ("(|16.1", "num")],
    "p_zero": [("first |two", "word"), ("was |zero", "word")],
    "b_nominal": [("address |two", "word")],
    "g_twice": [("On |2", "num"), ("and |21", "num"), ("October |2009", "num"), ("transmitted |two", "word")],
    "g_2003": [("year |2003", "num"), ("March |2004", "num"), ("September |2004", "num"), ("almost |three", "word"),
               ("than |seven", "word")],
    "g_200002": [("years |2000", "num"), (", |2001", "num"), ("and |2002", "num"), ("than |two", "word")],
    "m_best": [("the |two", "word")],
    "g_eleven": [("than |eleven", "word")],
    "g_date": [("Brussels, |8", "num"), (".|1", "num"), (".|2010", "num")],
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


N_QUOTED = 151
# printed page = PDF page + offset
OFFSETS = {"harrison03_81": -2, "harrison11_81": -1, "bvz20_81": -1, "bijz18_81": -1, "martinez21_81": -2,
           "bea24_81": 0, "com2010_81": 0}
WEB = ("hoover09_81", "nbs23rev_81", "nbs23qa_81")
RECORDS = ("loc_gorbachev81", "loc_akhromeev81")
# the cover and the abstract of Harrison (2003), the title pages of the others
UNNUMBERED = {("harrison03_81", 1), ("harrison03_81", 2), ("harrison11_81", 1), ("bvz20_81", 1), ("bijz18_81", 1),
              ("martinez21_81", 1), ("martinez21_81", 2)}


def check_readings(df: pd.DataFrame) -> None:
    src = meta()["sources"]
    n = 0
    bad_rows = []
    for r in df.itertuples():
        assert r.quote, f"{r.id}: no quotation"
        assert "@" not in r.quote + r.note, f"{r.id}: an e-mail address"
        for bad in ("We thank", "wish to thank", "would like to thank", "grateful", "Tel.", "Fax", "Phone", "Acknowledg",
                    "ACKNOWLEDG", "Contact", "CONTACT", "email", "e-mail", "Email", "Department of Econ",
                    "Correspondence", "Reprint", "reprint", "Corresponding", "Twitter", "enquiries", "dedicat",
                    "Dedicat", "Press Office", "Media Relations", "Avenue", "Boulevard", "Street", "born in",
                    "Born in", "Birthplace", "married", "wife", "husband", "homepage", "Homepage", "University of",
                    "Universiteit", "Groningen", "Warwick", "Stanford", "Fellow", "电话", "邮箱", "地址"):
            assert bad not in r.quote, (r.id, bad)                       # no contact, affiliation or personal line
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
    assert set(OFFSETS) | set(WEB) | set(RECORDS) == set(src)
    assert all(s.get("user_agent") == "curl/8.5.0" for s in src.values())
    assert {k for k, s in src.items() if s["retrieved"] != RETRIEVED} == {"com2010_81"}
    assert src["com2010_81"]["retrieved"] == "2026-12-17"                       # Chapter 69's copy
    assert not any(s.get("columns") for s in src.values())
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
        g = re.fullmatch(r"p\. (-?\d+) \(PDF p\. (\d+)\)", r.juan)
        assert g, (r.id, r.juan)
        printed, pdf = int(g.group(1)), int(g.group(2))
        assert printed == pdf + OFFSETS[r.file], (r.id, r.juan)
        assert not any(f == r.file and pdf <= p_ for f, p_ in UNNUMBERED), r.id    # past the unnumbered front pages
    # the versions
    for key, words in (("hoover09_81", "Mark Harrison, 'A No-Longer-Useful Lie', Hoover Digest 2009 No. 1"),
                       ("hoover09_81", "dated Wednesday, January 21, 2009"),
                       ("harrison03_81", "'How Much Did the Soviets Really Spend on Defence?"),
                       ("harrison03_81", "Warwick Economic Research Papers No. 662, version of 3 January 2003"),
                       ("harrison03_81", "the cover and the abstract page unnumbered, then printed page = PDF page - 2"),
                       ("harrison11_81", "'Forging Success: Soviet Managers and Accounting Fraud, 1943 to 1962'"),
                       ("harrison11_81", "Journal of Comparative Economics 39(1), 2011, pp. 43-64"),
                       ("harrison11_81", "the author's postprint, version of November 8, 2010"),
                       ("harrison11_81", "the title page unnumbered, then printed page = PDF page - 1"),
                       ("bvz20_81", "Maddison-Project Working Paper WP-15, October 2020"),
                       ("bvz20_81", "the cover unnumbered, then printed page = PDF page - 1"),
                       ("bijz18_81", "GGDC Research Memorandum 174 (Maddison Project Working Paper 10), January 2018"),
                       ("martinez21_81", "Becker Friedman Institute Working Paper No. 2021-78, July 2021"),
                       ("martinez21_81", "this version June 2021; first version December 2017"),
                       ("martinez21_81", "the cover and the title page unnumbered, then printed page = PDF page - 2"),
                       ("bea24_81", "Survey of Current Business, August 27, 2024"),
                       ("bea24_81", "'Page N of 43' = PDF page"),
                       ("com2010_81", "COM(2010) 1 final, Brussels, 8 January 2010"),
                       ("com2010_81", "the copy Chapter 69 read, key esgr10_69"),
                       ("nbs23rev_81", "2024 年 12 月 27 日"), ("nbs23qa_81", "2024 年 12 月 27 日"),
                       ("loc_gorbachev81", "'Gorbachev, Mikhail Sergeevich, 1931-2022' (n85050740)"),
                       ("loc_akhromeev81", "'Akhromeev, Sergeĭ Fëdorovich, 1923-1991' (n86118922)")):
        assert words in version(key), (key, words)
    print(f"ok {len(df)} rows; {len(READINGS)} read by rules, {len(ALL())} read whole")


# rows without values whose quotations print figures that are not numbers of the story (none are read)
NO_VALUES: tuple[str, ...] = ()


# ---------------------------------------------------------------------------------------------------
# 2. The quotations of the text (the chapter has none)
def tex_text() -> str:
    return "\n".join(l for l in TEX.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("%"))


def check_text() -> None:
    """The chapter's question is in the guide, ends the opening and opens the last section, and the last words are
    Chapter 82's question; the chapter quotes nothing word for word."""
    t = tex_text().rstrip()
    assert t.endswith(NEXT), "the last words are not Chapter 82's question"
    assert t.count(GUIDE) == 2 and "\\guidequestion{" + GUIDE in t
    assert "宏观经济学用的每一个数字，都有人编，有人用（本书的解读）。" + GUIDE in t
    assert "\\textbf{开头的问题。}苏联、毛泽东时期和纳粹时期的统计能信多少？" in t
    assert "“" not in t and "”" not in t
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


N_CHAINS = 5


def arithmetic() -> None:
    """Every chain a = b (or a < b, a > b) of the text's inline math whose parts are plain arithmetic holds, to the
    rounding of the printed result; a per cent sign divides by 100."""
    n = 0
    for m in re.finditer(r"\$([^$]*)\$", tex_text()):
        parts = re.split(r"(=|\\approx|<|>)", m.group(1))
        vals = []
        for part in parts[::2]:
            e = part.replace("\\times", "*").replace("\\%", "*0.01").replace("^{", "**(").replace("}", ")").strip()
            e = e.replace("**(1/40)", "**(1/40)")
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
    for goal in ("描述 Maddison 等前现代 GDP 重建的方法与误差来源", "比较计划经济的官方统计与外部重建的估计",
                 "讨论当代统计的修订、口径与政治压力，包括中国 GDP 的争论", "为全书的数据使用总结一份检查清单"):
        assert goal in plan, goal
        say(f"\\item {goal}")
    assert f"**核心问题**：{GUIDE}" in plan
    say("\\guideprereq{\\chref{ch:accounts}\\enspace\\nameref{ch:accounts}；\\chref{ch:planned}\\enspace"
        "\\nameref{ch:planned}；\\chref{ch:chinacredit}\\enspace\\nameref{ch:chinacredit}}")
    assert "第 2 章（国民核算与恒等式），第 43 章" in plan and "第 72 章（中国：信贷、资本管制与有管理的汇率）" in plan


def opening(F, Y, Q):
    said("1989 年，苏联领导人终于放出了他们最看重的秘密之一", F["hv_secret"][0])
    has("hv_secret", "most valued secrets"), has("hv_budget", "size of the USSR's military budget")
    say("这个秘密是苏联的军事预算有多大")
    d = F["hv_may30"]
    assert d[1] == F["hv_secret"][0]
    g = F["loc_gorbachev_d"]
    has("loc_gorbachev", "Gorbachev, Mikhail Sergeevich")
    said("5 月 30 日，戈尔巴乔夫（Mikhail Gorbachev，1931—2022）在最高苏维埃的讲话里公布了新的数字",
         month("hv_may30", "May"), d[0], g[0], g[1])
    has("hv_may30", "speech to the Supreme Soviet"), has("hv_parliament", "parliamentary committee of the Supreme Soviet")
    say("最高苏维埃是苏联的议会，军事预算的审查那时正交给它的一个委员会")
    v = F["hv_773"]
    said("按 Harrison 读到的档案，1989 年预算里的国防开支是 773 亿卢布，下一年降到 710 亿", v[1], yi(v[0]), yi(v[2]))
    has("hv_773", "in the documents", "falling to 71 billion rubles in the following year")
    said("原先公布的 202 亿卢布也在其中，记作维持费、建设费与退休金", yi(F["hv_202"][0]))
    has("hv_202", "maintenance, construction, and pensions")
    say("卢布是苏联的货币单位。")
    has("hv_dollars", "Defense outlays, in billions of rubles or dollars")
    assert F["hv_dollars"][0] == v[0]
    say("新数字在档案里与美国同年的国防开支并列")
    said("苏联的国防开支占国家预算的 15.7\\%，美国占联邦预算的 27.2\\%", *F["hv_budgetshare"])
    has("hv_budgetshare", "Share of state or federal budget"), has("hv_gdpshare", "Share of gross domestic product")
    said("占 GDP 的比例，苏联是 8.4\\%，美国是 5.9\\%", *F["hv_gdpshare"])
    say("此前公布的数小得多。")
    said("1980 年的官方拨款，不到苏联 GDP 的 3\\%，比苏联居民在国营商店里买糖与甜食的钱还少", *F["hv_1980"])
    has("hv_1980", "less than 3 percent"), has("hv_sweets", "sugar and sweets in government stores")
    said("同一年，美国用于国防的是它大得多的 GDP 的 6\\%", F["hv_us6"][0])
    has("hv_us6", "much larger GDP", "in the same year")
    # the CIA, the DIA, the chaos
    has("hv_cia_office", "Office of Soviet Analysis"), has("hv_essential", "essential part of this work")
    say("美国中央情报局设有苏联分析办公室，估计苏联可能的军事预算是它的一项基本工作")
    has("hv_dia_who", "Doubts about CIA estimates prompted the Pentagon")
    say("五角大楼对这些估计有怀疑，又通过国防情报局加入进来")
    has("hv_chaos", "no consensus", "statistical chaos")
    say("按 Harrison，西方的估计没有共识，只有统计上的混乱")
    s = F["hv_sipri"]
    said("以 1980 年为例，最低的西方估计是斯德哥尔摩国际和平研究所的 487 亿卢布，将近公布数 171 亿的三倍",
         s[0], yi(s[1]), yi(s[3]))
    assert 2.5 < s[1] / s[3] < s[2]                                                   # nearly three times: 2.85
    assert s[1] == F["t_sipri"][0] and s[3] == F["t_contemp"][0]                       # the table's 48.7 and 17.1
    has("hv_sipri", "the lowest Western estimate", "nearly three times the published figure")
    said("最高的是美国国防情报局的 1070 亿，比和平研究所的数多一倍以上", yi(F["hv_dia"][0]))
    assert F["hv_dia"][0] / s[1] > 2 and F["hv_dia"][0] == F["t_diahi"][0]
    has("hv_dia", "more than doubled the SIPRI figure")
    c = F["hv_cia"]
    said("新数字公布以后，美国中央情报局的分析人员认为，1989 年的真数可能高达 1300 亿到 1600 亿卢布", c[0], yi(c[1]), yi(c[2]))
    has("hv_cia", "could be as high as")
    has("hv_threefifths", "not the whole truth", "no longer an outright lie", "probably better than half the truth")
    say("Harrison 的判断是，新数字不是全部真相，却已不再是彻头彻尾的谎言，大概比一半的真相多，不妨说是五分之三的真相")


def how(F, Y, Q):
    say("数字出错，大致有三种（本书的概括）。第一种是测不准，资料不全，只好先估，以后再改。第二种是口径，量的是什么，定义一变，数就变。"
        "第三种是有意的扭曲，编数字的人有动机让它好看。前两种在任何国家都有，第三种的多少要看政体（本书的解读）。")
    said("第三种的动机，Martinez 2021 年说得直白", F["mz_version"][0])
    has("mz_temptation", "recurring temptation to exaggerate"), has("mz_democracy", "freely scrutinize government figures")
    say("他说，GDP 的估计通常由政府自己编制，政府因此一再受到诱惑，要夸大经济的表现",
        "强的民主制度保证反对党、媒体、司法与公众能自由审查政府的数字")
    c = F["mz_census"]
    said("他举的极端例子，是苏联 1937 年的人口普查，负责的官员因为结果令人不满而被处决", c[0])
    has("mz_census", "execution of the civil servants in charge", "unsatisfactory findings", "extreme example")
    said("这个例子他引自 Merridale（1996）", c[1])
    said("Harrison 2009 年说，苏联领导人很少公布他们明知是假的数字", F["hv_date"][1])
    has("hv_rarely", "rarely published figures that they knew to be false")
    has("hv_twosets", "generally not two sets of numbers"), has("hv_half", "half or a quarter of the truth or say nothing")
    say("按俄国的档案，一般并没有两套数，一套假的供公布，一套真的留在内部",
        "克里姆林宫要隐瞒时，宁可只给出一半或四分之一的真相，或者干脆不说，而不编一个彻底的谎言")
    has("hv_lies", "Outright lies were rare but did happen", "demographic losses in World War II", "military spending")
    say("彻底的谎言少，但有过")
    said("按他的列举，有 1932 年的收成、1937 年的人口、二战的人口损失，还有军费", *F["hv_lies"])


def military(F, Y, Q):
    say("军费上的谎言说过两次（本书的概括）。")
    g = F["hv_geneva"][0]
    said("第一次在 1930 年代初。1930 年，苏联政府参加了国际联盟在日内瓦的裁军谈判", g, g)
    has("hv_geneva", "League of Nations disarmament negotiations in Geneva")
    assert F["h3_1931"][0] // 10 * 10 == g
    st = "斯大林（Joseph Stalin，1878—1953）"
    said("按 Harrison 转述的 Davies 的研究，" + st + "的政治局决定在军事预算上说谎", *told("ch31_soviet", st))
    has("hv_stalin", "R. W. Davies has shown", "Stalin's Politburo decided to lie")
    a = F["h3_1931"]
    said("Harrison 2003 年说，1931—1933 年公布的军事预算被直接篡改、压低，为的是影响日内瓦的裁军谈判", F["h3_date"][1], *a)
    has("h3_1931", "directly falsified and understated", "Geneva disarmament negotiations")
    dv = F["hv_davies"]
    said("到 1932 年，三分之二的国防开支藏在民用的项目下，相当于国家预算的 7\\%", dv[0], dv[3])
    has("hv_davies", "hidden under civilian items", "of the state budget")
    has("h3_twoacc", "two sets of defense accounts"), has("h3_politburo", "for the Politburo alone")
    say("这几年确实有两套国防账，一套给公众与一般官员看，另一套只给政治局看，记的是实情")
    has("hv_1935", "disarmament hopes had collapsed", "war was threatening"), has("hv_rising", "rapidly rising total")
    has("hv_1936", "the following year")
    said("到 1935 年，裁军的希望已经破灭，战争逼近，恢复如实公布迅速增长的军费总数不再有什么损失，第二年就这样做了",
         F["hv_1935"][0])
    b = F["h3_1934"]
    said("按 Harrison 2003 年的说法，欺骗延续到 1934 与 1935 年，为的是平稳地回到 1936 年相对如实的账目", F["h3_date"][1], *b)
    has("h3_1934", "smooth the transition back to relatively truthful accounts")
    assert b[2] == F["hv_1935"][0] + 1                                                  # 'the following year'
    said("他说，1920 与 1930 年代苏联的军费数字大多是如实的，档案揭示的只有这一个例外", *F["h3_truthful"])
    has("h3_truthful", "mostly truthful"), has("h3_exception", "one exception")
    said("战后到 1950 年代，公布的预算仍说真话", F["h3_1950s"][0])
    has("h3_1950s", "after the war and into the 1950s")
    s6 = F["h3_1960s"][0]
    # 'by the 1960s': the second lie had begun by then (Harrison 2003 infers that it began some years before 1960)
    said("第二次到 1960 年代已经开始。按 Harrison 2003 年的说法，到 1960 年代，官方发布的数与真数又分了家", s6, F["h3_date"][1], s6)
    has("h3_1960s", "But by the 1960s", "parted company again")
    assert "第二次从 1960 年代起" not in tex_text()
    g = F["h3_1960gap"]
    said("苏联官员 Masliukov 与 Glubokov 后来公布，1960 年的国防开支是 153 亿卢布，比当年官方预算的 93 亿多一半以上",
         g[0], yi(g[1]), yi(g[3]))
    has("h3_1960gap", "15.3 billion rubles", "more than 50 per cent larger", "9.3 billions")
    assert g[1] / g[3] - 1 > g[2] / 100                                                     # 15.3 / 9.3 = 1.65
    has("h3_before1960", "cannot have been created quickly", "some years before 1960")
    said("差距这样大，不可能很快形成，Harrison 由此推断，欺骗在 1960 年以前几年就开始了", F["h3_before1960"][0])
    assert F["h3_before1960"][0] == g[0] == s6
    has("hv_why", "According to former Soviet officials", "to influence the climate of arms control and armament negotiations")
    said("为什么又说谎？按前苏联官员的说法，理由与 1930 年相同，为的是影响军控与军备谈判的气氛", F["hv_why"][0])
    assert F["hv_why"][0] == F["hv_geneva"][0]
    e = F["h3_1718"]
    said("1970 年代与 1980 年代初，最高苏维埃每年通过的国家预算，给国防的拨款不少于 170 亿卢布，也不多于 180 亿",
         e[0], e[1], yi(e[2]), yi(e[3]))
    has("h3_1718", "never less than 17 or more than 18 billion rubles annually")
    assert e[2] <= F["t_contemp"][0] <= e[3]
    nmp = "只算物质生产部门创造的价值，大部分服务被看作非物质生产，不算在内"
    told("ch02_accounts", nmp)
    told("ch02_accounts", "MPS 的“国民收入”只算物质生产部门创造的价值")       # NMP is the MPS's national income
    has("h3_38", "net material product", "the Soviet national income was recalculated")
    say("物质产品净值是计划经济核算里的国民收入。\\chref{ch:accounts}讲过，这套核算" + nmp)
    h = F["h3_38"]
    said("以 1980 年为例，国防拨款不过是物质产品净值的 3.8\\%", h[0], h[1])
    said("按西方的货物与服务口径，即国民生产总值重算，是 2.8\\%", h[2])
    has("h3_38", "no more than 3.8 per cent of the net material product", "western goods–and–services or GNP basis")
    assert (h[1], h[2]) == tuple(F["t_contemp"][2:])
    has("h3_trivial", "not only trivial but also falling"), has("h3_lie", "On both counts it was a transparent lie")
    say("物质产品净值在涨，拨款却不变，官方承认的军事负担不但微不足道，而且在下降", "Harrison 说，从这两方面看，它都是一个透明的谎言")
    has("hv_four", "senior Russian military sources", "the party general secretary, the prime minister, the defense minister")
    say("真数有几个人知道？按俄国高级军方人士的说法，是四个：党的总书记、总理、国防部长与总参谋长")
    has("hv_twothree", "Mikhail Gorbachev, recalled"), has("hv_zero", "Western observers speculated")
    say("戈尔巴乔夫回忆说是两三个", "西方有人猜，一个也没有")


def disclosure(F, Y, Q):
    said("\\subsubsection{1986—1989 年：说出真数有多难}", F["hv_threat"][0], F["hv_may30"][1])
    said("1986 年，新上任的戈尔巴乔夫想让西方相信，苏联虽与美国势均力敌，却不是威胁", F["hv_threat"][0])
    has("hv_threat", "a new leader", "although a strategic equal, was not a threat")
    has("hv_undermined", "continually undermined by the unconvincing budgetary lie")
    say("军费那个不可信的谎言，一再损害他的信誉")
    has("hv_kataev", "papers of the late Vitalii Kataev", "senior Soviet defense industry manager and arms control negotiator")
    say("这一段的档案，来自已故的卡塔耶夫（Vitalii Kataev，生卒年未详）的文件", "他是苏联国防工业的高级管理者，也参加过军控谈判")
    d = F["hv_nov86"]
    said("1986 年 11 月 21 日，党中央通过了关于提高苏联军事活动公开性的决议", d[1], month("hv_nov86", "November"), d[0])
    has("hv_nov86", "On Increasing the Openness of the Military Activity of the USSR")
    has("hv_six", "passed without progress")
    say("半年过去，没有进展")
    said("1987 年 4 月，主管国防工业的中央书记别利亚科夫（Oleg Beliakov，生卒年未详）说遇到了一个难题：国家计委认为公布真实的国防预算是不允许的",
         F["hv_impermissible"][0], month("hv_impermissible", "April"))
    has("hv_secretary", "central committee secretary for the defense industry"), has("hv_impermissible", "Beliakov reported a problem", "impermissible")
    has("hv_gosplan", "Gosplan (the planning board)")
    say("国家计委即国家计划委员会")
    has("hv_artificial", "artificial formulation of a figure")
    say("他提议不公布实际的开支，而是人为地拟一个数")
    said("这个数要满足两条：包括已知的 200 亿卢布国防开支，占 GDP 的比例不比发达资本主义国家差", yi(F["hv_include20"][0]))
    has("hv_include20", "known outlays on defense—20 billion rubles"), has("hv_notworse", "not worse than")
    has("hv_marshal", "chief of the general staff"), has("hv_relate", "chief opponent of disclosure", "Kataev related")
    a = F["loc_akhromeev"]
    has("loc_akhromeev", "Akhromeev, Sergeĭ Fëdorovich"), has("loc_akhromeev_d", "d. Aug. 24")
    assert F["loc_akhromeev_d"][1] == a[1]
    said("在卡塔耶夫看来，总参谋长阿赫罗梅耶夫（Sergei Akhromeev，1923—1991）元帅是公开的主要反对者", a[0], a[1])
    has("hv_akhromeev", "more damage to Soviet credibility than continuing to lie", "would come out too low")
    say("他担心说真话对苏联信誉的伤害比继续说谎更大，因为真实的数会显得太低")
    has("hv_believe", "Who would believe")
    say("他问，谁会相信苏联的军事预算这么小")
    said("1987 年夏，有一份备忘录拟由七位高官签署", F["hv_summer"][0])
    has("hv_summer", "memorandum from the summer of 1987")
    said("这七人承认，公布的 200 亿卢布不可信", yi(F["hv_theseven"][1]))
    has("hv_theseven", "lacked credibility")
    s = F["hv_seven"]
    said("他们引了美国中央情报局当时高得多的估计，占苏联国民生产总值的 15\\%—17\\%", *s)
    has("hv_seven", "much higher estimates of the time")
    assert s[0] <= F["t_cia"][3] <= s[1]                                               # the CIA's 15.2% for 1980
    d = F["hv_aug87"]
    said("8 月 6 日，党中央决定在两三年内解密国防开支", month("hv_aug87", "August"), d[0])
    has("hv_aug87", "would be declassified within the next two to three years")
    has("hv_criteria", "clearly met Beliakov's two criteria")
    say("Harrison 说，两年以后公布的数，显然满足别利亚科夫的两条")
    has("hv_criteria2", "incorporated previously published figures as a component part",
        "with fewer national resources than its superpower rival", "heavier military burden relative to its GDP")
    say("它把原先公布的数包括在内，又显示苏联的资源比对手少，军事负担占 GDP 的比例却更重")
    assert F["hv_gdpshare"][0] > F["hv_gdpshare"][1]                                   # 8.4% > 5.9%
    said("档案里与它并列的美国国防开支是 3089 亿美元", yi(F["hv_dollars"][1]))
    has("hv_skeptics", "Skeptics asked", "hidden under civilian budget headings")
    say("Harrison 也说，新数字公布以后，怀疑的人问，是否还有项目藏在民用的预算科目下")


def outside(F, Y, Q):
    sv = soviet()
    said("Harrison 2003 年把 1980 年的九种估计列成一张表", F["h3_date"][1], F["h3_table"][1])
    assert len(sv["ids"]) == 9
    has("h3_table", "Soviet Military Spending in Rubles and Current Prices, 1980")
    has("h3_groups", "fall clearly into three groups")
    say("他说，这些估计清楚地分成三组")
    g = F["h3_1317"]
    said("占苏联国民生产总值 13\\%—17\\% 的一组，包括美国国防情报局、中央情报局、William T. Lee 与 Dmitri Steinberg 的估计", *g)
    for rid, words in (("t_diahi", "Agency (high)"), ("t_cia", "Agency 94"), ("t_leehi", "William T. Lee"), ("t_stein", "Dmitri Steinberg")):
        has(rid, words)
        assert rid in HIGH, rid
    has("h3_1317", "Michaud, Lee, Steinberg, Rosefielde", "and the CIA")
    said("约 8\\% 的是和平研究所的估计，与共产主义垮台以后公开的数几乎完全一致", F["h3_8"][0])
    has("h3_8", "At about 8 per cent of GNP", "coincide almost exactly", "since the fall of communism")
    said("自成一类的是当时承认并宣传的 3\\%", F["h3_3"][0])
    has("h3_3", "In a class of its own", "admitted and advertised")
    said("\\fig{dr_soviet}{苏联 1980 年的军费：九种估计，占国民生产总值的百分比。看三组各在哪里。灰色是 13\\%—17\\% 的一组，"
         "绿色是约 8\\% 的两个（和平研究所的估计与苏联 1989 年公开的口径），琥珀色斜线是当时公布的 2.8\\%。数据：Harrison（2003）表 1，"
         "柱子是本书的画法。}", 1980, *g, F["h3_8"][0], F["hv_may30"][1], F["t_contemp"][3], F["h3_date"][1], F["h3_table"][0])
    assert sum(v == "eight" for v in sv["group"].values()) == 2
    say("可是 8\\% 也未必是真数（本书的解读）")
    COVERED.append("可是 8\\% 也未必是真数（本书的解读）")
    said("Harrison 在同一篇论文里说，一份 1982 年的新文件看来有权威性，它暗示的数比迄今提出或公开的任何数都高得多", F["h3_1982"][0])
    has("h3_1982", "appears authoritative", "much higher figures than anything proposed or revealed so far")
    has("h3_authentic", "cannot be fully assured")
    say("他也说，这份文件本身的真伪不能完全确定")
    said("已故的 Steinberg 给 1989 年定的上限是 1330 亿卢布", F["hv_may30"][1], yi(F["hv_steinberg"][0]))
    has("hv_steinberg", "The late Dmitri Steinberg", "upper limit")
    said("Harrison 说，按这个上限，国防的真实负担略高于苏联 GDP 的 15\\%", F["hv_steinberg15"][0])
    has("hv_steinberg15", "just over 15 percent")


def fraud(F, Y, Q):
    say("中央的数字来自企业的报表，报表也会作假（本书的概括）")
    has("p_def", "pripisyvat'", "to add on", "fictional goods to the report of plan fulfillment")
    say("俄语里有一个人人都懂的动词，字面意思是加上去，指在完成计划的报告里添上虚构的产品", "这种做法叫\\textbf{虚报}（pripiski）")
    has("p_system", "pripiski are a system"), has("p_official", "A Soviet statistical official, interviewed in")
    said("1989 年，一位苏联统计官员接受采访时说，虚报是一种制度", F["p_official"][0])
    said("Harrison 2011 年说，虚报是直截了当的谎言，可以在法庭上受罚", 2011)
    has("p_lies", "straightforward lies, punishable in court")
    assert "2011" in version("harrison11_81")
    b = F["p_bonus"]
    said("按他转述的 Berliner（1957），月产量差一个百分点，厂长就要失去基本工资 20\\%—50\\% 的奖金，个别时候高达 200\\%",
         b[3], b[0], b[1], b[2])
    has("p_bonus", "a single percentage point", "in individual cases up to 200", "basic salary", "Berliner, 1957")
    p = F["p_255a"]
    said("车里雅宾斯克的第 255 号坦克工厂是一个例子", p[2])
    said("1943 年 8 月 31 日，它向莫斯科报告，当月的计划完成了 100\\%", p[1], month("p_255a", "August"), p[0], p[3])
    said("实际上，8 月的计划到 9 月 15 日才完成", month("p_255a", "August"), month("p_255a", "September"), p[6])
    has("p_255a", "In truth, the August plan was completed only on September 15")
    said("到 9 月的最后一天，当月的计划还差 44\\%", month("p_44", "September"), F["p_44"][0])
    has("p_44", "still outstanding")
    has("p_party", "not to expose the shortfall but to encourage the factory to make it up quietly")
    say("当地的党组织出面，不是揭发，而是鼓励工厂悄悄补上")
    q = F["p_255b"]
    said("10 月 2 日，工厂报告 9 月的计划完成了 100.3\\%", month("p_255b", "October"), q[0], month("p_255b", "September"), q[1])
    said("9 月的定额其实到 10 月 15 日才完成", month("p_255b", "September"), month("p_255b", "October"), q[2])
    has("p_255b", "the September quota was actually filled on October 15")
    said("账是这样平的：10 月的头两个星期，工厂报给莫斯科的产量是零", month("p_zero", "October"))
    has("p_zero", "first two weeks of October was zero")
    has("p_prize", "minister of the tank industry", "winning third prize in a nationwide inter-factory")
    said("10 月 6 日，坦克工业的部长还祝贺厂长在全国的竞赛里得了第三名", month("p_prize", "October"), F["p_prize"][0])
    assert F["p_prize"][0] < F["p_255b"][2] and F["p_prize"][1] == p[2]           # before 15 October; the same factory
    has("p_commissioner", "party control commissioner reported"), has("p_grumble", "because they knew it was unmerited")
    say("按党的监察特派员的报告，工人听说以后发了牢骚，因为他们知道这个奖不该得")
    has("p_probable", "probable cause of the conspiracy")
    say("Harrison 说，这很可能是事情败露的一个原因")
    has("p_mean", "before the courts", "under party control")
    say("Harrison 用了两组案件，一组是法院审理的，一组是党的监察查处的")
    said("查出来的案件里，虚报的数量平均是计划的 25\\% 与 22\\%", *F["p_mean"])
    has("p_lowlevel", "pervasive but low-level"), has("p_toleration", "Toleration was the norm", "punished lightly and unsystematically")
    say("他认为，这些数据提示，未被发现的虚报普遍存在，但程度不高", "宽容是常态，查出的多数案件按违纪处理，罚得轻，也没有章法")
    said("按 Harrison 的转述，Nove 1956 年提出了同等作弊的定律", F["p_nove"][0])
    has("p_nove", "law of \"equal cheating.\""), has("p_nove2", "falsify more in one year than in another")
    has("p_level", "surely lead to overstatement of the level of Soviet output")
    say("未被发现的虚报一定会让苏联产出的水平偏高",
        "可是 Nove 说，就整个经济而言，没有理由认为经理与会计某一年比另一年作假更多，增长率因此不大会被夸大")
    has("p_untested", "never tested against hard evidence")
    say("Harrison 说，这条定律从没拿硬证据检验过")
    has("p_verdict", "unlikely source of bias in long run growth rates", "year-on-year variation")
    say("他的结论是，虚报不大可能让长期的增长率失真", "可个别年份，包括对动态检验很重要的逐年变动，可能受到数量不明、无从预料的影响")
    has("p_never", "once published, Soviet data were never revised")
    say("更糟的是，苏联的数据一经公布就从不修订")


def growth(F, Y, Q):
    w = "按中央统计局的数，1928—1940 年苏联的国民收入每年增长 13.9\\%"
    said("\\chref{ch:soviet}讲过，" + w, *told("ch31_soviet", w))
    for w in ("美国中央情报局采用的 Moorsteen 与 Powell 的估计，国民生产总值每年增长 6.1\\%",
              "苏联的经济学家哈宁（Girsh Khanin，1937 年生）的估计，只有每年 3.2\\%"):
        said(w, *told("ch31_soviet", w))
    say("差别不全来自作假（本书的解读）")
    hw = "照 Harrison（1993）的说明，用早年的价格加权，即使没有隐蔽的通胀，官方指数也会比用晚年价格加权的指数显示高得多的增长"
    said("\\chref{ch:soviet}讲过，" + hw, *told("ch31_soviet", hw))
    pr = "所谓不变的价格，在 1930 年代随着机械工业新产品的加入逐年上涨"
    said(pr, *told("ch31_soviet", pr))
    say("毛泽东时期的数字，问题出在虚报的规模（本书的解读）")
    sm = "各地虚报创纪录的丰收，用来证明公社的优越"
    told("ch43_planned", sm)
    say("\\chref{ch:planned}讲过，Smil 说，" + sm)
    for w in ("1958 年 8 月 1 日的《人民日报》说，湖北一个县的水稻亩产超过 7,500 公斤",
              "亩是中国的面积单位，15 亩约合 1 公顷（本书的计算）",
              "修正后的统计给出，那个省的粮食实际亩产接近 120 公斤"):
        said(w, *told("ch43_planned", w))
    told("ch43_planned", "据他们所知，修正的具体做法没有文字记录")
    say("据 Meng 等人所知，修正的具体做法没有文字记录")
    told("ch43_planned", "决议没有公布死亡人数，学者的估计相差一倍以上")
    rs = "中共中央 1981 年的历史决议"
    said("饥荒死了多少人？" + rs + "没有公布死亡人数，学者的估计相差一倍以上", *told("ch43_planned", rs))
    say("纳粹德国藏的，是再军备的钱从哪里来（本书的解读）")
    for w in ("纳粹德国用 MEFO 票据在预算以外为再军备筹钱",
              "承接军备订单的厂商开出汇票，由一家叫冶金研究有限公司（Metallurgische Forschungsgesellschaft，简称 MEFO）的公司承兑",
              "德国的物价是用命令压住的", "东西少了，人就排队，就分配，就到黑市上去买", "物价指数量的是标价，这些它都量不到",
              "它的一大好处是在再军备的头几年可以保密", "账上没有单列 MEFO 票据，按董事们的备忘录，它们在票据这一栏里"):
        told("ch30_alternatives", w)
        say(w)
    pu = "帝国银行的董事普尔（Emil Puhl，1889—1962）战后作证说"
    said(pu, *told("ch30_alternatives", pu))
    m = "到 1938 年 4 月 1 日停用时，在外的 MEFO 票据有 120 亿帝国马克"
    said(m, *told("ch30_alternatives", m))
    say("帝国马克是德国的货币单位。")
    say("的公司承兑\\cite{nca1946b}。承兑，就是答应到期付款。")
    say("物价也量不准（本书的概括）。\\chref{ch:alternatives}讲过，德国的物价是用命令压住的。")
    say("苏联、纳粹德国与下面要讲的希腊，账上都没有记全军费（本书的解读）")
    gm = F["g_military"]
    said("苏联两次压低军事预算，纳粹德国把再军备的钱放在预算以外，希腊 2000—2003 年少记了军费", *gm)
    has("g_military", "Under-recording of military expenditures")
    say("军费本来就保密，外人难以核对，最容易少记（本书的解读）")


def premodern(F, Y, Q):
    w = "1820 年以前的人均 GDP 都是估计出来的"
    said("\\chref{ch:divergence}讲过，" + w, *told("ch21_divergence", w))
    w = "国际元是一种为跨国比较设计的记账单位"
    said("那一章也讲过，" + w, *told("ch21_divergence", w))
    say("把各国的估计放在一起比，要一个共同的单位。")
    p = F["m_project"]
    said("Maddison 项目延续的，是 Angus Maddison 在 1990 年代与 2000 年代初对长期增长所作的综合", *p)
    has("m_project", "syntheses of long term economic growth produced by Angus Maddison")
    say("Maddison 的办法叫\\textbf{外推法}（extrapolation）")
    e = F["m_extrap"]
    said("按 Bolt 与 van Zanden 2020 年的说明，以 1990 年为基准年，各国的 GDP 或人均 GDP 水平，用各国国民账户的增长率往前、往后推",
         F["m_month"][0], e[0])
    has("m_extrap", "extrapolated to earlier and later years", "growth rates from country National Accounts")
    say("写成式子（本书的设定），")
    said("$y_{i,1990}$是$i$国 1990 年按购买力平价折算的人均 GDP，$x_{i,t}$是它的人均实际 GDP 的物量指数", e[0])
    assert "q_{i,t}" not in tex_text()                                                     # q is the real exchange rate (appendix)
    has("m_assume", "changes in PPPs over time are well-approximated by relative inflation rates")
    say("这个办法暗含一个假定：购买力平价随时间的变化，可以用各国通胀率之差来近似")
    rp = "一段时间里汇率的百分比变化，恰好抵消两国在同一时期的通胀率之差"
    told("ch05_external", rp)
    say("\\chref{ch:external}讲过，相对购买力平价说的是，" + rp)
    has("m_unreliable", "may lead to unreliable results", "shifting economic structures and relative prices")
    say("按 Bolt 与 van Zanden 的说法，时间一长，经济结构与相对价格在变，外推的结果可能不可靠")
    say("基准年的水平只是一个乘数，换一个基准，整条序列按同一个比例升降，增长率不变")
    has("m_icp", "International Comparisons Project (ICP)", "from academic research into a global statistical program")
    say("各国的购买力平价由国际比较项目（ICP）编制，它从学术研究发展成了一个全球的统计项目")
    i = F["m_icp2011"]
    said("2011 年的一轮覆盖 180 个国家，由世界银行协调", *i)
    has("m_icp2011", "coordinated by the World Bank")
    c = F["r_china40"]
    said("按 Bolt 等人 2018 年的说法，2005 年的购买力平价公布时，中国相对美国的价格涨了很多，人均 GDP 比按早先的价格估计的低约 40\\%",
         F["r_month"][0], *c)
    has("r_china40", "around 40% lower", "based on earlier price estimates")
    f5 = F["m_2005"]
    has("m_2005", "consensus arose about the 2005 shortcomings", "most of which were corrected for in the 2011 ICP round")
    said("按 Bolt 与 van Zanden 的说法，此后各方逐渐认为 2005 年的数有缺陷，大部分在 2011 年的一轮里改正了", f5[1], f5[2])
    d = F["r_china23"]
    said("可 2011 年中国相对美国的价格比 1990 年高得多，按购买力平价调整的人均收入因此低 23\\%", d[0], d[1], d[3])
    has("r_china23", "substantially higher in 2011 compared to 1990", "by 23%")
    say("外推得太远，怎样发现？一个检验是生存线（本书的概括）")
    s = F["m_subs"]
    said("Bolt 与 van Zanden 引 Maddison（2003）说，以 1990 年的价格计，维持生存的收入每年在 350 到 400 国际元之间", s[3], s[0], s[1], s[2])
    has("m_subs", "With the 1990 price levels", "(Maddison, 2003)")
    m = F["m_184"]
    said("按 1990 年的基准，原来的数据库里有 184 个观测低于每年 400 元", s[0], m[0], m[1])
    said("这只占全部 17,872 个观测的 1\\%", m[2], m[3])
    assert abs(m[0] / m[2] * 100 - m[3]) < 0.5                                            # 184 / 17,872 = 1.0%
    has("r_china1950", "very close to subsistence around 1950")
    said("按 Bolt 等人 2018 年的说法，中国原来的估计在 1950 年前后已经很接近生存线", F["r_month"][0], F["r_china1950"][0])
    said("若增长率照旧，按外推法，2011 年低了 23\\%，1950 年也低 23\\%，就可能落到生存线以下", d[0], d[3], F["r_china1950"][0], d[3])
    say("增长率并没有照旧（本书的概括）")
    wu = F["m_wu"]
    said("Bolt 与 van Zanden 2020 年按 Wu（2014）的估计更新了中国的序列", F["m_month"][0], wu[0])
    has("m_wu", "based on Wu (2014)", "on average lower growth between 1952 and 2011 than the previous (official) estimates")
    said("按这些估计，1952—2011 年中国的平均增长低于此前的官方数", wu[1], wu[2])
    has("m_plausible", "from the lower 2011 per capita income level", "lower growth rates leads to plausible")
    said("从较低的 2011 年水平，按较低的增长往回推，得到的历史收入是可信的", F["m_plausible"][0])
    has("m_never", "never falls substantially below subsistence", "also not for earlier periods")
    say("中国的收入从来没有明显低于生存线，更早的时期也没有")
    said("2011 年的水平低了，此前的增长也慢了，往回推的数就没有掉下去（本书的解读）", F["m_plausible"][0])


def example_rebase(F, Y, Q):
    e = rebase()
    said("设某国按 1990 年的基准外推，1950 年的人均 GDP 是 450 国际元，1990 年是 1,500 国际元，都按 1990 年的价格（教学输入）",
         1990, 1950, e["y50"], 1990, e["y90"], 1990)
    said("新的基准使它 1990 年的水平低 23\\%，美国的序列与各国的增长率都不变（教学设定）", 1990, e["cut"] * 100)
    said("（1）按式~\\eqref{eq:datareliability-extrap}，新序列 1950 年是多少？", 1, 1950)
    said("（2）与 350—400 国际元的生存线比，结果说明什么？", 2, F["m_subs"][1], F["m_subs"][2])
    said("（3）1950—1990 年的年均增长率变不变？", 3, 1950, 1990)
    said("（1）$450\\times(1-0.23)=346.5$ 国际元（本书的计算）", 1, e["y50"], 1, e["cut"], e["new50"])
    said("（2）低于 350，这个国家 1950 年的人均收入落到了生存线以下（本书的计算）", 2, F["m_subs"][1], 1950)
    assert e["new50"] < F["m_subs"][1]
    say("人不能长期活在生存线以下，所以新基准推回过去的数不大可信（本书的解读）")
    said("（3）不变，两种基准下都是$(1500/450)^{1/40}-1\\approx3.06\\%$（本书的计算）", 3, e["y90"], e["y50"], 1, e["g"] * 100)


def grades(F, Y, Q):
    w = "Broadberry、Guan 与 Li 给他们的中国序列分了等级"
    told("ch21_divergence", w)
    say("\\chref{ch:divergence}讲过，" + w)
    for w in ("可靠的数字是 A 级，他们判断误差不到正负 5\\%", "猜测是 D 级，误差超过正负 25\\%"):
        said(w, *told("ch21_divergence", w))
    base = told("ch21_divergence", "Broadberry 等人的十年平均以 1860 年代 $=100$")
    assert told("ch21_divergence", "1860 年代是 100.3") == [1860, 100.3]
    said("英格兰的数字也有两套，都是以 1860 年代为 100 左右的指数", *base)
    w = "1270 年代，Broadberry 等人的人均实际 GDP 是 23.0，Clark 的人均实际国民净收入是 44.8"
    b = told("ch21_divergence", w)
    said(w, *b)
    say("同一个时代，两套数差将近一倍（本书的计算）")
    assert 0.9 < b[2] / b[1] - 1 < 1                                                          # 44.8 / 23.0 = 1.95


def revisions(F, Y, Q):
    say("富国的统计也要改（本书的概括）")
    v = F["b_vintages"]
    has("b_vintages", "the advance estimate", "the second estimate", "the third estimate")
    say("美国的季度 GDP 有三个早期版本")
    said("预估数在季度结束约 1 个月后发布，第二次估计在 2 个月后，第三次估计在 3 个月后", *v)
    has("b_advance", "about 1 month after the quarter ends")
    assert v[0] == F["b_advance"][0]
    has("b_partial", "partial and preliminary data", "trend projections")
    say("最早的估计依据部分的、初步的资料，缺资料的地方用趋势外推")
    said("此后还有年度修订，大约每 5 年还有一次全面修订", F["b_comprehensive"][0])
    has("b_comprehensive", "about every 5 years")
    has("b_mardef", "the average of the absolute value of the revisions")
    say("常用的量是\\textbf{平均绝对修订}（mean absolute revision），即修订的绝对值的平均")
    d = F["b_date"]
    said("Fixler、de Francisco 与 Schaaf 2024 年 8 月在美国经济分析局的刊物上算了 1999—2022 年", d[1], month("b_date", "August"),
         *F["b_mar"][:2])
    has("b_date", "By Dennis J. Fixler, Eva de Francisco, and Ian Schaaf")
    a = F["b_adv"]
    has("b_annualized", "real and nominal annualized quarterly growth"), has("b_cols", "Nominal Real Nominal Real")
    has("b_heads", "Mean absolute revisions Mean revisions Standard deviations")
    said("实际 GDP 按年率计的季度增长，预估数的平均绝对修订是 1.21 个百分点", a[1])
    said("名义 GDP 是 1.29 个百分点", a[0])
    mr = F["b_mar"]
    assert mr[3] <= a[1] < a[0] <= mr[4] and a[1] > mr[2] - 0.05                            # 'somewhat larger than 1.20'
    m = F["b_meansd"]
    said("同期名义 GDP 增长的最新估计，平均是 4.62\\%，标准差是 5.92 个百分点", m[2], m[3])
    assert m[:2] == mr[:2]
    has("b_meansd", "the latest estimates of GDP had a mean of 4.62 percent")
    has("b_nominal", "nominal GDP"), has("b_sign", "match 97 percent of the time")
    said("按名义 GDP，预估数与最新估计的符号 97\\% 的时候一致", F["b_sign"][0])
    has("b_reliable", "the early estimates are reliable")
    say("他们的结论是，早期的估计是可靠的")
    has("b_small", "numerically small", "do not significantly change")
    say("修订在数量上小，不显著改变长期增长、经济周期的图景与主要组成部分的趋势")
    say("一个季度的增长，预估数可能差一个百分点以上，涨还是跌却很少看错（本书的解读）")
    say("修订也是诚实的记录，苏联的数据从不修订（本书的解读）")


def measures(F, Y, Q):
    say("同一个量，口径不同，数就不同（本书的概括）")
    j = "2026 年第一季度的债务按面值计是 GDP 的 193.6\\%，按市值计是 175.6\\%"
    told("ch01_intro", "同是 BIS 的统计，" + j)
    told("ch01_intro", "日本一般政府的债务")
    said("\\chref{ch:intro}讲过，同是国际清算银行（BIS）的统计，日本一般政府的债务 2026 年第一季度按面值计是 GDP 的 193.6\\%，按市值计是 175.6\\%",
         *told("ch01_intro", j))
    c = "2004 年的 GDP 从快报的 136,876 亿元上调到 159,878 亿元"
    told("ch02_accounts", "2004 年的第一次全国经济普查")
    said("\\chref{ch:accounts}讲过，中国 2004 年的第一次全国经济普查以后，" + c, 2004, *told("ch02_accounts", c))
    w = "多出来的部分，93\\% 来自第三产业"
    said(w, *told("ch02_accounts", w))
    w = "1979—2004 年的年均增长率从 9.4\\% 改为 9.6\\%"
    said(w, *told("ch02_accounts", w))
    say("水平改了很多，增长几乎没变（本书的解读）")
    lv = told("ch02_accounts", c)
    gr = told("ch02_accounts", w)
    level, growth = lv[2] / lv[1] - 1, gr[3] - gr[2]                  # the level up 16.8%, the growth 0.2 points
    assert level > 0.15 and 0 < growth <= 0.2, (level, growth)
    assert tex_text().count("增长几乎没变") == 1 and "水平改了很多" in tex_text()   # the reading the numbers support


def case_box(F, Y, Q):
    say("统计受压力，不只发生在计划经济里（本书的概括）。下面这个例子发生在欧元区。")
    said("\\begin{case}{希腊 · 2004—2009 · 两次改写的赤字}", F["g_nov2004"][1], F["g_twice"][2])
    w = "2009 年 10 月，希腊政府两次向欧盟统计局报告财政数字，一次在 2 日，一次在 21 日"
    said("\\chref{ch:eurocrisis}讲过，" + w, *told("ch69_eurocrisis", w))
    t = F["g_twice"]
    assert told("ch69_eurocrisis", w) == [t[2], month("g_twice", "October"), t[0], t[1]]
    for w in ("21 日的报告把 2008 年的赤字从 GDP 的 5.0\\% 改成了 7.7\\%", "2009 年的计划赤字从 3.7\\% 改成了 12.5\\%",
              "欧盟委员会 2010 年 1 月说，这样大的修订在其他成员国极为罕见，在希腊却已有过好几次"):
        said(w, *told("ch69_eurocrisis", w))
    has("g_rare", "extremely rare in other EU Member States")
    gr = greece()
    assert gr["b_before"] == (5.0, 3.7) and gr["b_after"] == (7.7, 12.5)
    said("更早的一次在 2004 年（本书的概括）", F["g_nov2004"][1])
    has("g_edp", "Excessive Deficit Procedure (EDP) notification tables", "covering the government deficit and debt data")
    say("成员国按欧盟的过度赤字程序，把赤字与债务的表报给欧盟统计局，这叫通报")
    rg = F["g_regulation"]
    has("g_regulation", "provided for EDP notifications before 1 March and 1 September")
    said("按当时的条例，通报的截止日是 3 月 1 日与 9 月 1 日", month("g_regulation", "March"), rg[2],
         month("g_regulation", "September"), rg[3])
    g = F["g_2003"]
    said("按委员会的报告，2004 年 3 月与 9 月两次通报之间，2003 年的赤字上调了将近三个百分点", g[1], month("g_2003", "March"),
         month("g_2003", "September"), g[0])
    has("g_2003", "almost three percentage points of GDP for the deficit", "more than seven percentage points of GDP for the debt")
    assert 2.5 < gr["rev"][3] < 3                                                             # 2.9
    say("债务上调了七个百分点以上")
    h = F["g_200002"]
    said("2000、2001 与 2002 年的赤字，也上调了两个百分点以上", *h[:3])
    assert all(r > 2 for r in gr["rev"][:3])                                                  # 2.1, 2.3, 2.3
    has("g_200002", "revised upwards by more than two percentage points")
    said("原因之一，是 2000—2003 年少记了军费", *F["g_military"])
    mil, rev = sum(gr["mil"]), sum(gr["rev"])
    said("按报告的表 1，四年里军费一项合计 5.5 个百分点，占赤字修订合计 9.6 个百分点的一半以上", 1, mil, rev)
    assert mil / rev > 0.5
    said("只有 2003 年，最大的一项是税收收入，0.9 个百分点（本书的核对）", 2003, F["g_t_tax"][0])
    assert gr["largest"][3] == "tax" and F["g_t_tax"][0] == 0.9
    has("g_t_march", "March 2004"), has("g_t_mil", "Military expenditure"), has("g_t_sept", "September2004")
    d = F["g_nov2004"]
    said("2004 年 11 月 22 日，欧盟统计局公布了一份关于修订的详细报告", d[1], month("g_nov2004", "November"), d[0])
    has("g_nov2004", "comprehensive report on the revision")
    has("g_eleven", "no less than eleven separate issues")
    say("按委员会的转述，误报涉及不下十一个独立的问题")
    v = F["g_visits"]
    said("2004 年以来，欧盟统计局严密审查希腊的数据，去了 10 次，对通报的数据提出 5 次保留意见", F["g_scrutiny"][0], *v)
    has("g_scrutiny", "intense scrutiny of the Greek fiscal data by Eurostat since 2004"), has("g_visits", "EDP visits", "reservations")
    has("g_rare", "have taken place")
    say("委员会说，这些都没能把希腊财政数据的质量提高到别的成员国的水平")
    _rare_level()
    has("g_two", "statistical weaknesses", "failures of the relevant Greek institutions in a broad sense")
    say("委员会把问题分成两类，一类是统计上的弱点，一类是希腊有关机构广义上的失职")
    has("g_pressure", "political pressures and electoral cycles")
    say("后一类让财政统计的质量受制于政治压力与选举周期")
    has("g_indep", "lack of independence of the NSSG and the GAO from the Ministry of Finance")
    has("g_phone", "absence of written documentation or certification", "exchange of data by phone")
    say("它找到的证据包括，希腊国家统计局与总会计署不独立于财政部，有的数据没有书面文件或证明，数据靠电话传递")
    said("\\fig{dr_greece}{希腊的赤字修订（占 GDP 的百分比）。(a) 2004 年的修订：看每根柱子在哪里多出来，灰色是 2004 年 3 月通报的赤字，"
         "琥珀色斜线是 9 月补记的军费，绿色是其余的修订，三段之和是 9 月通报的赤字。(b) 2009 年 10 月的修订：灰色是此前报告的数，"
         "绿色是 21 日的数，2009 年是计划赤字。数据：欧盟委员会（2010）的摘要与表 1；(a) 的绿色一段是 9 月的数减去 3 月的数与军费（本书的计算）。}",
         2004, 2004, 3, 9, 9, 2009, 10, 21, 2009, 2010, 1, 9, 3)


def _rare_level() -> None:
    """The Commission's words on the quality of the data after 2004 (the row g_scrutiny's sentence)."""
    q = quotes()["g_scrutiny"]
    n = [r.note for r in _rows().itertuples() if r.id == "g_scrutiny"][0]
    assert "since 2004" in q and n, n


def lights(F, Y, Q):
    say("专制国家的数字有没有系统地高估？Martinez 找了一个外部的证人，卫星拍到的\\textbf{夜间灯光}（night-time lights）")
    has("mz_ntl", "self-reported by governments and prone to manipulation", "recorded by satellites from outer space",
        "much less vulnerable")
    say("他说，GDP 由政府自报，容易被操纵，夜间灯光由外太空的卫星记录，不容易被操纵")
    said("他用 184 个国家的面板数据，检验 GDP 对灯光的弹性在民主国家与专制国家之间是否不同", F["mz_184"][0])
    has("mz_184", "panel data for 184 countries", "differs between democracies and autocracies")
    s = F["mz_sample"]
    said("灯光数据从 1992 年到 2013 年，这是他的主要样本期", *s)
    has("mz_sample", "main sample period")
    has("mz_larger", "systematically larger in more autocratic regimes")
    say("他发现，越专制的政体，GDP 对灯光的弹性系统地越大")
    c = F["mz_35"]
    said("他的主要估计是，专制国家把每年的 GDP 增长夸大约 35\\%，真实的 2\\% 被报成 2.7\\%", *c)
    has("mz_35", "overstate yearly GDP growth by approximately 35%")
    say("也就是说，灯光增长一样多，越专制的国家报告的 GDP 增长越多（本书的解读）")
    said("他的式~(3) 设专制国家报告的增长率是未经操纵的增长率的 $1+\\sigma$ 倍，$\\sigma=0.35$说的就是这个", 3, 1, F["mz_sigma"][0])
    has("mz_sigma", "σ equal to 0.35")
    assert F["mz_sigma"][0] * 100 == c[0]
    has("mz_components", "highly reliant on government-provided information", "investment and government spending")
    say("这个差别只出现在高度依赖政府提供的信息的组成部分，比如投资与政府支出")
    has("mz_fiw", "Freedom in the World (FiW) index produced by Freedom House")
    say("政体的程度，他用 Freedom House 编的世界自由指数来量")
    has("mz_fiwexperts", "a team of analysts and country experts")
    has("mz_fiwrange", "lower values corresponding to a greater enjoyment of political rights and civil liberties")
    said("这个指数由一组分析人员与各国专家的评估编成，从 0 到 6，数越小，政治权利与公民自由越多", *F["mz_fiwrange"])
    say("Freedom House 按这个指数把国家分成不自由、部分自由与自由三类")
    has("mz_unadj", "not free, partially free and free by Freedom House")
    u, a = F["mz_unadj"], F["mz_adj"]
    has("mz_period", "between 1992 and 2013")
    assert F["mz_period"] == s
    said("按未调整的数据，三类国家在样本期里的累计增长平均是 85\\%、76\\% 与 61\\%", *u)
    said("调整操纵以后，分别是 55\\%、57\\% 与 56\\%", *a)
    assert u[0] > u[1] > u[2] and max(a) - min(a) < 3
    has("mz_assume", "should not be affected by a country's political regime")
    say("结果依赖一个假定：没有操纵时，灯光的变化怎样对应 GDP 的变化，不受政体影响")


def example_compound(F, Y, Q):
    c = compound()
    said("设一个专制国家真实的增长是每年 5\\%，按 Martinez 的估计报告，$\\sigma=0.35$（教学设定）", 5, c["sigma"])
    said("（1）报告的增长率是多少？", 1)
    said("（2）21 年以后，报告的 GDP 水平比真实的高多少？", 2, c["n"])
    said("（3）如果它每年都把 GDP 的水平多报 10\\%，增长率会不会失真？", 3, 10)
    said("（1）$5\\%\\times1.35=6.75\\%$（本书的计算）", 1, 5, 1 + c["sigma"], c["rep"] * 100)
    said("（2）$(1.0675/1.05)^{21}-1\\approx41.5\\%$（本书的计算）", 2, 1 + c["rep"], 1.05, 1, c["gap"] * 100)
    said("（3）不会，每年多报的比例相同，相邻两年相除，比例就约掉了（本书的推导）", 3)
    say("这就是 Nove 的同等作弊说的道理；增长率失真，要的是多报的比例年年在变（本书的解读）")


def china(F, Y, Q):
    say("中国的数字也受到质疑（本书的概括）")
    w = "Chen、Chen、Hsieh 与 Song 2019 年说，地方政府完成增长与投资目标会得到奖励，因此有扭曲地方统计的动机"
    said("\\chref{ch:chinacredit}讲过，" + w, *told("ch72_chinacredit", w))
    told("ch72_chinacredit", "他们用两种办法重估 GDP")
    say("他们用两种办法重估 GDP")
    w = "按 Dollar 的转述，两种办法估出的高估，每年在 0.6 到 1.8 个百分点之间（本书的概括）"
    said("按评论人 Dollar 的转述，两种办法估出的高估，每年在 0.6 到 1.8 个百分点之间（本书的概括）", *told("ch72_chinacredit", w))
    told("ch72_chinacredit", "评论人 Dollar")
    w = "Fernald、Hsu 与 Spiegel 2019 年提出，以贸易伙伴报告的对华出口，即中国的进口为基准，衡量中国各种指标反映经济波动的准确程度"
    said(w, *told("ch72_chinacredit", w))
    w = "他们说，中国的统计衡量周期波动大体上越来越可靠，但与其他指标的组合相比，GDP 提供的信息很少"
    told("ch72_chinacredit", w)
    say(w)


def compare_box(F, Y, Q):
    say("\\begin{compare}{官方统计与重建估计}{官方统计}{重建估计}")
    say("\\cmprow{谁编}{政府的统计机构，用企业与地方的报表\\cite{martinez2021,harrison2011}}{研究者与情报机构，例如和平研究所、"
        "中央情报局、Maddison 项目\\cite{harrison2003,boltvanzanden2020}}")
    say("\\cmprow{偏差从哪里来}{测不准与口径之外，还有编者的动机：虚报、压低军费\\cite{harrison2011,harrison2009hoover}}"
        "{作者的假定：基准年、相对价格、灯光与 GDP 的关系\\cite{boltvanzanden2020,martinez2021}}")
    say("\\cmprow{能不能核对}{苏联的数据从不修订；今天可以拿独立的证人对照，例如卫星的灯光与伙伴国的进口"
        "\\cite{harrison2011,martinez2021,fhs2019}}{各家相差很大，要拿生存线与早期独立的基准检验\\cite{boltvanzanden2020,bolt2018}}")
    assert "要靠独立的证人，例如卫星与伙伴国的数据" not in tex_text()
    said("\\cmprow{苏联 1980 年的军费}{公布的拨款，占国民生产总值的 2.8\\%\\cite{harrison2003}}{和平研究所 7.9\\%，美国中央情报局 15.2\\%"
         "\\cite{harrison2003}}", 1980, F["t_contemp"][3], F["t_sipri"][3], F["t_cia"][3])
    say("\\cmpsum{官方的数有编者的动机，重建的数有作者的假定，用哪一个都要问清楚（本书的概括）。}")


def practice(F, Y, Q):
    say("\\section{练习：用数据以前问七个问题}", "全书用了很多数字。用以前，可以问七个问题（本书的概括）。")
    t = tex_text()
    part = t[t.index("\\section{练习：用数据以前问七个问题}"):t.index("\\section{争论")]
    assert part.count("\\item \\textbf{") == 7
    a = F["b_adv"]
    say("\\item \\textbf{哪一个版本？}美国季度增长率的预估数，平均要改一个多百分点；苏联的数据从不修订（本章）。")
    assert 1 < a[1] < a[0] < 2
    h = F["h3_38"]
    said("\\item \\textbf{什么口径？}同一笔债，面值与市值不同（\\chref{ch:intro}）；苏联 1980 年的国防拨款，按物质产品净值是 3.8\\%，"
         "按国民生产总值是 2.8\\%（本章）。", h[0], h[1], h[2])
    c = told("ch02_accounts", "1979—2004 年的年均增长率从 9.4\\% 改为 9.6\\%")
    said("\\item \\textbf{水平还是增长？}换一个基准年，水平变，增长率不变；普查以后，中国 2004 年的 GDP 上调了很多，增长率只改了 0.2 个百分点"
         "（\\chref{ch:accounts}，本书的计算）。", 2004, c[3] - c[2])
    say("\\item \\textbf{谁编的，有什么动机？}厂长的奖金、地方官员的考核、政府的声誉（本章与\\chref{ch:chinacredit}）。")
    w = "两个版本同出一源，对得上并不证明登记完整（本书的解读）"
    told("ch43_planned", w)
    v = "官方的数字可以拿两个版本对照。"
    told("ch43_planned", v)
    say("\\item \\textbf{有没有独立的证人？}卫星的灯光、伙伴国的进口、和平研究所的估计。毛泽东时期的出生率与死亡率，"
        "\\chref{ch:planned}讲过，" + v + w)
    say("\\item \\textbf{误差有多大？}Broadberry、Guan 与 Li 的 A 到 D 级（\\chref{ch:divergence}）；美国季度增长的平均绝对修订（本章）。")
    w = "官方统计的最后一个通胀数字是 2008 年 7 月的"
    told("ch01_intro", "津巴布韦")
    said("\\item \\textbf{数字停在哪里？}\\chref{ch:intro}讲过，津巴布韦" + w, *told("ch01_intro", w))
    say("数字不再公布，本身就是消息（本书的解读）")


def debate(F, Y, Q):
    say("\\section{争论：历史收入该用哪一年的价格比}", "一方主张用多个基准（本书的概括）")
    has("r_criticism", "come under increasing criticism")
    said("Bolt、Inklaar、de Jong 与 van Zanden 2018 年说，Maddison 的方法越来越受批评", F["r_month"][0])
    has("r_single", "single modern-day cross-country comparison", "for the year 1990")
    said("他最后的序列只用 1990 年这一个基准，按人均 GDP 的增长往前、往后推", F["r_single"][0])
    has("r_diverge", "diverged substantially from independent 'benchmark' comparisons")
    say("这样推出的数，与早期独立的基准比较相差很大")
    has("r_growthunrel", "growth figures also turn unreliable", "periods of war, rapid inflation")
    say("时间一长，增长的数字也不可靠，尤其是在战争、高通胀或统计制度很弱的时期")
    r = F["r_36"]
    said("他们把 1950 年以前有收入估计的 77 个国家中 36 个的相对收入水平纳入了基准", r[2], r[1], r[0])
    has("r_36", "36 out of the 77 countries", "prior to 1950")
    w = "富国价格水平更高"
    told("ch05_external", w)
    say("\\chref{ch:external}讲过，" + w + "。")
    has("r_pricerel", "fairly similar to the modern-day, ICP-based relationship", "extrapolated data differs more notably")
    say("按他们的比较，历史基准里价格与收入的关系，与今天国际比较项目的相当接近；按外推的数据，就差得较多")
    has("r_unmoor", "risks ‘unmooring’ the resulting real GDP", "from underlying economic relationships")
    say("他们说，依赖外推的序列，有让实际 GDP 与背后的经济关系脱钩的风险")
    has("r_benefit", "An important benefit is that subsequent new")
    has("r_rewrite", "without these new numbers rewriting history", "only new historical research can rewrite (or affirm)")
    say("他们说，这样做的一个重要好处，是国际比较项目的新数并入以后不会改写历史，只有新的历史研究才能改写或确认现在的估计")
    said("另一方主张回到 1990 年（本书的概括）", F["m_stick"][0])
    has("m_sparked", "sparked a debate which eventually led to this new version")
    said("Bolt 与 van Zanden 2020 年说，Bolt 等人 2018 年的版本引起了争论，最终有了这个新版本", F["m_month"][0], F["m_sparked"][0])
    n = F["m_nobetter"]
    said("他们说，从 1990 年的基准换到 2011 年的，并没有改善历史时期的估计", *n)
    has("m_nobetter", "not improving estimates for the historical period")
    o = F["m_312"]
    said("按 2011 年的价格，生存线是 694 元，低于它的观测增加到 312 个，占 1.8\\%", o[1], o[0], o[2], o[3])
    has("m_312", "the poverty line becomes 694 dollars (using 2011 prices)")
    m = F["m_386"]
    said("用多基准法，增加到 386 个，占 2.6\\%", m[0], m[1])
    assert F["m_184"][0] < o[2] < m[0]
    said("其中有一些令人意外的国家，例如 19 世纪大部分时间的秘鲁，1820 年的埃及与智利", m[2], m[3])
    has("m_386", "various surprising countries", "Peru during substantial parts of the 19th century", "Egypt and Chile in 1820")
    assert m[0] > F["m_184"][0]
    said("他们说，完美但遥远的 2011 年基准，与不完美但较早的多个基准，都有不小的偏差", F["m_both"][0])
    has("m_both", "'perfect' but 'distant'", "'less than perfect' but 'early'", "sizeable biases")
    said("所以 Maddison 的 1990 年基准可能正是最好的折中", F["m_compromise"][0])
    has("m_compromise", "may well be the best compromise solution")
    has("m_best", "certainly produces the best results in terms of the two tests", "predicts historical benchmarks rather well",
        "(almost as good as the PWT approach)", "does not result in a high share of countries")
    say("他们说，在他们做的两项检验里，它的结果肯定最好")
    assert word("m_best", "two") == 2
    has("m_pwt", "from the earliest available benchmark for each country", "using the PWT approach")
    say("它预测历史基准相当准，几乎与另一种做法一样好，即从每个国家最早的基准往回推",
        "收入低得不大可信、落在生存线以下的国家，比例也不高")
    said("他们的结论是，数据集的整体架构仍以 1990 年为基准", F["m_stick"][0])
    has("m_stick", "stick to the 1990 benchmark for the overall architecture")
    has("r_judgement", "drop below subsistence for sustained periods"), has("r_adjust", "judgmental adjustments",
                                                                             "excluding specific ICP PPP benchmarks", "cutting short time series")
    said("两方各有回应。Bolt 等人 2018 年已经说，按多个基准推出的序列，有时收入会长期落在生存线以下", F["r_month"][0])
    assert F["r_month"][0] < F["m_month"][0]                                               # 2018 before 2020: 已经
    say("遇到这种情形，他们作了判断性的调整，比如剔除某些国际比较的基准，或者截短一些序列")
    b = F["m_2011better"]
    said("Bolt 与 van Zanden 在同一篇论文里也说，毫无疑问，2011 年的购买力平价比 1990 年的基准加上增长率，更能反映今天世界各国人均 GDP 的相对水平",
         b[0], b[1])
    has("m_2011better", "no doubt that the 2011 PPPs")
    has("m_distance", "the distortions and ambiguities in intertemporal comparisons increase the further one moves away")
    say("他们也承认，只用一个参照点，离参照年越远，跨时比较的扭曲与含糊就越大")
    say("两篇论文有两位作者相同，争论在同一个项目里（本书的解读）。至今没有定论。")
    v18, v20 = version("bijz18_81"), version("bvz20_81")
    assert all(n_ in v18 and n_ in v20 for n_ in ("Jutta Bolt", "Jan Luiten van Zanden"))


def sources_box(F, Y, Q):
    said("Harrison 2009 年的文章是《胡佛文摘》上写给一般读者的，本书与他 2003 年的工作论文对照着用", F["hv_issue"][0], F["h3_date"][1])
    said("苏联 1989 年的国防开支占预算的比例，胡佛文章的表作 15.7\\%", F["hv_may30"][1], F["hv_budgetshare"][0])
    g = F["h3_mg"]
    said("Harrison 2003 年引的 Masliukov 与 Glubokov，作 772.942 亿卢布、占全国预算的 16.1\\%", F["h3_date"][1], g[1] / 100, g[2])
    has("h3_mg", "77 294.2 million rubles")
    assert abs(g[1] / 1000 - F["hv_773"][0]) < 0.05                                            # the same 77.3 billion
    say("两者的分母可能不同，本书没有查清。")
    gdp = F["hv_773"][0] / (F["hv_gdpshare"][0] / 100)                                       # 77.3 bn is 8.4% of GDP
    share = F["hv_steinberg"][0] / gdp * 100                                                  # 133 bn of a GDP of 920 bn
    assert 14 < share < F["hv_steinberg15"][0], share                                         # 14.5% < 15%
    said("按开头的 8.4\\% 推算，Steinberg 的上限约合 GDP 的 14.5\\%，略低于 Harrison 说的 15\\%（本书的计算）",
         F["hv_gdpshare"][0], share, F["hv_steinberg15"][0])
    say("差别从哪里来，本书也没有查清。卡塔耶夫与别利亚科夫的生卒年没有查到。")
    said("Berliner（1957）、Nove（1956）与 Merridale（1996），本书都没有读，据 Harrison 与 Martinez 的转述",
         F["p_bonus"][3], F["p_nove"][0], F["mz_census"][1])
    say("Davies 的研究据 Harrison 的转述")
    said("Harrison 2011 年的论文用的是他网页上的作者定稿，页码按定稿", 2011)
    said("Maddison（2003）与 Wu（2014）据 Bolt 与 van Zanden 的转述", F["m_subs"][3], F["m_wu"][0])
    said("欧盟委员会 2010 年的报告，用的是\\chref{ch:eurocrisis}下载的同一份 PDF", F["g_date"][2])
    say("美国经济分析局的符号一致率说的是名义 GDP")
    say("纳粹时期的统计，本书只用了\\chref{ch:alternatives}的史料，重建德国当时国民账户的研究没有取得。")
    say("国家统计局的两份文件只用数字，其余转述")
    say("英文的史料，正文里的中文是本书的翻译。")


def legacy(F, Y, Q):
    said("苏联彻底的谎言少，半真半假的多，军费压低过两次，1989 年公开的也只是五分之三的真相（本书的概括）", F["hv_may30"][1])
    say("企业的虚报普遍，程度不高，个别年份的增长可能失真（本书的概括）",
        "毛泽东时期的虚报规模大，事后的修正没有记录；纳粹德国的军费在预算以外，物价指数量不到短缺与黑市（本书的概括）",
        "前现代的 GDP 靠外推重建，基准年选哪一年，至今没有定论（本书的概括）")
    d = F["n_date"]
    said("\\textbf{最新的一次修订。}2024 年 12 月 27 日，国家统计局修订了 2023 年的 GDP", *d, F["n_total"][0])
    has("n_date", "国家统计局")
    t = F["n_total"]
    said("修订后是 1,294,272 亿元，比初步核算数增加 33,690 亿元，增幅 2.7\\%", t[1], t[2], t[3])
    assert abs(t[2] / (t[1] - t[2]) * 100 - t[3]) < 0.05
    c = F["n_census"]
    said("其中，按全国经济普查的数据修订，增加 20,257 亿元，增幅 1.6\\%", *c)
    has("n_census", "全国经济普查")
    r = F["n_rent"]
    said("城镇居民自有住房服务的核算由成本法改为租金法，增加 13,433 亿元，增幅 1.1\\%", *r)
    has("n_rent", "城镇居民自有住房服务"), has("n_costrent", "成本法改为租金法")
    assert c[0] + r[0] == t[2]                                                                 # the two parts add up
    has("n_tertiary", "第三产业增加值比重")
    said("第三产业的比重是 56.3\\%，比初步核算数提高 1.7 个百分点", *F["n_tertiary"])
    has("n_twice", "两次核算"), has("n_growth", "基本不影响其增速"), has("n_four", "四次经济普查", "没有产生明显影响")
    say("按国家统计局的解读，年度 GDP 要核算两次", "修订会影响下一年的 GDP 总量，但基本不影响增速",
        "过去四次经济普查以后的修订，对随后年份的增速都没有明显影响", "改的是水平，不是增长，正是本章说的区别（本书的解读）")


def takeaways(F, Y, Q):
    say("\\item 数字出错有三种：测不准、口径与有意的扭曲。前两种处处都有，第三种看政体（本书的概括）。")
    w = [F[r][3] for r in WESTERN]
    said("\\item 苏联两次压低军费。1980 年公布的国防拨款只占国民生产总值的 2.8\\%，外部的七种估计从 7.9\\% 到 17.3\\%。",
         1980, F["t_contemp"][3], min(w), max(w))
    assert len(WESTERN) == 7
    say("\\item 企业的虚报普遍而程度不高。Harrison 认为它不大可能让长期增长率失真，个别年份却可能受影响。",
        "\\item 外推法从一个基准年推出整条序列。换基准年改的是水平，不是增长率（本书的推导）。")
    said("\\item 美国季度 GDP 增长的预估数，平均绝对修订一个多百分点；按名义 GDP，符号 97\\% 的时候与最新估计一致。", F["b_sign"][0])


def selfcheck(F, Y, Q):
    said("\\item 按式~\\eqref{eq:datareliability-extrap}，基准年的水平低 10\\%，整条序列怎样变？", 10)
    said("\\item 苏联 1980 年当时公布的国防拨款，为什么说它是一个透明的谎言？", 1980)
    said("\\item 按\\exref{ex:datareliability-compound}，真实增长每年 3\\%，$\\sigma=0.35$，报告的增长率是多少？", 3, compound()["sigma"])
    say("\\item Nove 的同等作弊为什么不会让增长率失真？")
    said("\\item 希腊 2004 年的修订里，哪一项最大？", 2004)


def answers(F, Y, Q):
    said("\\item 每年都低 10\\%，增长率不变（本书的推导）。", 10)
    say("\\item 它不但微不足道，还因为物质产品净值在涨而拨款不变，显得在下降")
    c = compound()
    said("\\item $3\\%\\times1.35=4.05\\%$（本书的计算）。", 3, 1 + c["sigma"], c["rep3"] * 100)
    say("\\item 每年多报的比例相同，相邻两年相除就约掉了（本书的推导）。")
    gr = greece()
    assert gr["largest"] == ["mil", "mil", "mil", "tax"], gr["largest"]
    said("\\item 2000—2002 年最大的一项是军费，2003 年是税收收入（本书的核对）", 2000, 2002, 2003)


def ending(F, Y, Q):
    say("数据告诉我们经济在哪里，市场每天给出对未来的定价（本书的解读）。")


# clauses the text keeps from its sources, with the rows that quote them (row, words)
CLAUSES = (("hv_threefifths", "probably"), ("hv_cia", "could be as high as"), ("hv_sipri", "nearly"),
           ("hv_dia", "more than doubled"), ("hv_twosets", "generally"), ("hv_rarely", "rarely"),
           ("h3_truthful", "mostly"), ("h3_1934", "relatively truthful"), ("h3_8", "almost exactly"),
           ("h3_1982", "appears authoritative"), ("h3_authentic", "cannot be fully assured"),
           ("hv_steinberg15", "just over"), ("p_probable", "probable"), ("p_lowlevel", "suggestive"),
           ("p_verdict", "unlikely"), ("p_nove2", "no reason to suppose"), ("m_unreliable", "may lead to"),
           ("m_compromise", "may well be"), ("m_assume", "implicitly assumes"), ("r_china40", "around 40%"),
           ("mz_35", "approximately 35%"), ("mz_temptation", "usually"), ("b_comprehensive", "about every 5 years"),
           ("b_advance", "about 1 month"), ("g_2003", "almost three"), ("g_200002", "more than two"),
           ("g_eleven", "no less than eleven"), ("r_judgement", "can drop"), ("r_growthunrel", "especially"),
           ("h3_before1960", "some years before 1960"), ("p_level", "surely"), ("m_2005", "most of which"),
           ("m_best", "certainly"), ("m_never", "never falls substantially"), ("r_unmoor", "risks"))


def clauses(F, Y, Q):
    for rid, words in CLAUSES:
        has(rid, words)
    say("大概比一半的真相多", "可能高达", "将近公布数", "多一倍以上", "一般并没有两套数", "很少公布", "大多是如实的", "相对如实的账目",
        "几乎完全一致", "看来有权威性", "不能完全确定", "略高于苏联 GDP 的", "这很可能是事情败露的一个原因", "这些数据提示",
        "不大可能让长期的增长率失真", "没有理由认为", "外推的结果可能不可靠", "可能正是最好的折中", "暗含一个假定", "低约 40",
        "夸大约 35", "通常由政府自己编制", "大约每 5 年", "约 1 个月后", "将近三个百分点", "两个百分点以上", "不下十一个",
        "有时收入会长期落在生存线以下", "尤其是在战争")


# the numbers the text writes in Chinese words: (before, words, after) with the value, kept apart from said()'s phrases
CN = {"零": 0, "一": 1, "两": 2, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9, "十": 10,
      "十一": 11, "一半": 0.5, "半年": 0.5}


def cn_value(w: str) -> float | list[float]:
    """'五分之三' -> 0.6, '两三' -> [2, 3], '十一' -> 11, '六' -> 6."""
    if "分之" in w:
        den, nom = w.split("分之")
        return CN[nom] / CN[den]
    if w in CN:
        return CN[w]
    assert len(w) == 2, w
    return [CN[w[0]], CN[w[1]]]


def wordnums(F, Y, Q):
    sv, gr = soviet(), greece()
    for before, w, after, v in (
            ("171 亿的", "三", "倍", word("hv_sipri", "three")),
            ("大概比", "一半", "的真相多", 0.5),
            ("不妨说是", "五分之三", "的真相", word("hv_threefifths", "three") / word("hv_threefifths", "fifths")),
            ("数字出错，大致有", "三", "种", 3),
            ("宁可只给出", "一半", "或", 0.5),
            ("一半或", "四分之一", "的真相", word("hv_half", "quarter")),
            ("军费上的谎言说过", "两", "次", 2),
            ("到 1932 年，", "三分之二", "的国防开支", word("hv_davies", "two") / word("hv_davies", "thirds")),
            ("这几年确实有", "两", "套国防账", 2),
            ("是", "四", "个：党的总书记", word("hv_four", "four")),
            ("回忆说是", "两三", "个", [word("hv_twothree", "Two"), word("hv_twothree", "three")]),
            ("", "半年", "过去，没有进展", word("hv_six", "Six") / 12),
            ("这个数要满足", "两", "条", word("hv_criteria", "two")),
            ("拟由", "七", "位高官签署", word("hv_theseven", "seven")),
            ("这", "七", "人承认", word("hv_theseven", "seven")),
            ("党中央决定在", "两三", "年内解密", [word("hv_aug87", "two"), word("hv_aug87", "three")]),
            ("Harrison 说，", "两", "年以后公布的数", F["hv_may30"][1] - F["hv_aug87"][1]),
            ("显然满足别利亚科夫的", "两", "条", word("hv_criteria", "two")),
            ("年的", "九", "种估计列成", len(sv["ids"])),
            ("清楚地分成", "三", "组", word("h3_groups", "three")),
            ("看", "三", "组各在哪里", word("h3_groups", "three")),
            ("约 8\\% 的", "两", "个（和平研究所", 2),
            ("Harrison 用了", "两", "组案件", 2),
            ("10 月的头", "两", "个星期", word("p_zero", "two")),
            ("得了第", "三", "名", 3),
            ("英格兰的数字也有", "两", "套", 2),
            ("两套数差将近", "一", "倍", 1),
            ("季度 GDP 有", "三", "个早期版本", len(F["b_vintages"])),
            ("预估数可能差", "一", "个百分点以上", 1),
            ("平均要改", "一", "个多百分点", 1),
            ("平均绝对修订", "一", "个多百分点", 1),
            ("两次改写", "", "", None),
            ("赤字上调了将近", "三", "个百分点", word("g_2003", "three")),
            ("债务上调了", "七", "个百分点以上", word("g_2003", "seven")),
            ("也上调了", "两", "个百分点以上", word("g_200002", "two")),
            ("", "四", "年里军费一项合计", len(gr["years"])),
            ("误报涉及不下", "十一", "个独立的问题", word("g_eleven", "eleven")),
            ("委员会把问题分成", "两", "类", 2),
            ("部分自由与自由", "三", "类", 3),
            ("可以问", "七", "个问题", 7),
            ("两篇论文有", "两", "位作者相同", 2),
            ("年度 GDP 要核算", "两", "次", 2),
            ("过去", "四", "次经济普查", 4)):
        if v is None:
            say("\\begin{case}{希腊 · 2004—2009 · 两次改写的赤字}")
            continue
        say(before + w + after)
        got = cn_value(w)
        assert got == v or (isinstance(v, float) and abs(got - v) < 1e-12), (w, got, v)
    assert gr["rev"][3] < 3 and all(x > 2 for x in gr["rev"][:3])


# the hedges of the sources, kept in every sentence of the text that carries the anchor: (row, English, Chinese, anchor)
HEDGES = (("hv_threefifths", "probably", "大概", "比一半的真相多"), ("hv_cia", "could be", "可能", "1300 亿到 1600 亿"),
          ("hv_sipri", "nearly", "将近", "171 亿的三倍"), ("hv_twosets", "generally", "一般", "一套假的供公布"),
          ("hv_rarely", "rarely", "很少", "明知是假的数字"), ("h3_truthful", "mostly", "大多", "军费数字大多是如实的"),
          ("h3_1934", "relatively truthful", "相对如实", "1936 年"), ("h3_8", "almost exactly", "几乎完全", "共产主义垮台以后"),
          ("h3_1982", "appears", "看来", "1982 年的新文件"), ("h3_authentic", "cannot be fully", "不能完全", "真伪"),
          ("hv_steinberg15", "just over", "略高于", "国防的真实负担"), ("p_probable", "probable", "很可能", "事情败露"),
          ("p_lowlevel", "suggestive", "提示", "未被发现的虚报普遍存在"), ("p_verdict", "unlikely", "不大可能", "长期的增长率失真"),
          ("p_verdict", "may have been unpredictably affected", "可能", "逐年变动"),
          ("m_unreliable", "may lead to", "可能", "外推的结果"), ("m_compromise", "may well be", "可能", "最好的折中"),
          ("m_assume", "implicitly", "暗含", "购买力平价随时间的变化"), ("r_china40", "around", "约", "人均 GDP 比按早先的价格"),
          ("mz_35", "approximately", "约", "夸大约"), ("mz_temptation", "usually", "通常", "由政府自己编制"),
          ("b_comprehensive", "about", "大约", "全面修订"), ("b_advance", "about", "约", "个月后发布"),
          ("g_2003", "almost", "将近", "2003 年的赤字上调"), ("g_200002", "more than", "以上", "也上调了"),
          ("g_eleven", "no less than", "不下", "独立的问题"), ("r_judgement", "can drop", "有时", "长期落在生存线以下"),
          ("r_growthunrel", "especially", "尤其", "统计制度很弱"), ("hv_steinberg", "upper limit", "上限", "1330 亿"),
          ("n_growth", "基本不影响", "基本不影响", "下一年的 GDP 总量"),
          ("h3_before1960", "some years before", "以前几年", "不可能很快形成"), ("p_level", "surely", "一定", "产出的水平偏高"),
          ("m_2005", "most of which", "大部分", "2011 年的一轮里改正"), ("m_best", "certainly", "肯定", "两项检验"),
          ("m_best", "rather well", "相当准", "预测历史基准"), ("m_best", "almost as good as", "几乎", "另一种做法"),
          ("m_best", "a high share", "比例也不高", "收入低得不大可信"),
          ("m_never", "never falls substantially", "从来没有明显低于", "更早的时期也没有"),
          ("r_pricerel", "fairly similar", "相当接近", "价格与收入的关系"), ("r_pricerel", "more notably", "较多", "按外推的数据"),
          ("r_unmoor", "risks", "风险", "脱钩"), ("h3_1960gap", "more than 50 per cent", "多一半以上", "93 亿"))


# words of the sources the text keeps (a sentence with the anchor keeps the Chinese words): negations, signs, terms
KEPT = (("hv_zero", "zero", "一个也没有", "西方有人猜"), ("hv_us6", "much larger GDP", "大得多", "美国用于国防的"),
        ("hv_1980", "less than 3 percent", "不到", "1980 年的官方拨款"), ("h3_trivial", "falling", "下降", "微不足道"),
        ("h3_1718", "never less than", "不少于", "给国防的拨款"), ("h3_1718", "or more than", "也不多于", "给国防的拨款"),
        ("hv_include20", "include", "包括", "国防开支，占 GDP"), ("hv_notworse", "not worse", "不比", "发达资本主义国家"),
        ("p_never", "never revised", "从不修订", "一经公布"), ("p_untested", "never tested", "从没", "硬证据"),
        ("p_party", "not to expose", "不是揭发", "党组织出面"), ("p_bonus", "a single percentage point", "一个百分点", "月产量差"),
        ("mz_components", "only present", "只出现在", "高度依赖政府提供的信息"), ("p_grumble", "unmerited", "不该得", "牢骚"),
        ("p_255b", "actually filled on October 15", "其实", "9 月的定额"), ("hv_akhromeev", "too low", "太低", "伤害比继续说谎"),
        ("hv_theseven", "lacked credibility", "不可信", "这七人承认"), ("m_nobetter", "not improving", "并没有改善", "历史时期的估计"),
        ("r_rewrite", "without these new numbers rewriting history", "不会改写历史", "国际比较项目的新数"),
        ("mz_larger", "larger", "越大", "越专制的政体"), ("mz_ntl", "much less vulnerable", "不容易被操纵", "外太空的卫星"),
        ("b_small", "do not significantly change", "不显著改变", "修订在数量上小"),
        ("b_reliable", "reliable", "可靠的", "早期的估计"), ("g_indep", "lack of independence", "不独立于", "总会计署"),
        ("r_china23", "lowers", "低 23", "按购买力平价调整的人均收入"),
        ("mz_assume", "should not be affected", "不受政体影响", "灯光的变化怎样对应"),
        ("hv_dollars", "$308.9", "美元", "3089 亿"),
        ("m_wu", "lower growth", "低于此前的官方数", "1952—2011 年中国的平均增长"),
        ("mz_ntl", "much less vulnerable", "独立的证人", "例如卫星的灯光与伙伴国的进口"))
assert "\\chref{ch:datareliability}" not in chapter("ch22_marx")


def hedges(F, Y, Q):
    sentences = re.split(r"(?<=[。？！])|\n", tex_text())
    for rid, en, zh, anchor in HEDGES + KEPT:
        has(rid, en)
        hits = [s for s in sentences if anchor in s]
        assert hits, (rid, anchor)
        for s in hits:
            assert zh in s, (rid, zh, s)
    print(f"ok {len(HEDGES)} hedges and {len(KEPT)} other words of the sources kept")


def headings(F, Y, Q):
    for s in ("数字怎样出错", "计划经济的统计", "前现代的 GDP 怎样重建", "当代的统计：修订、口径与压力", "练习：用数据以前问七个问题",
              "争论：历史收入该用哪一年的价格比", "今天还剩什么"):
        say(f"\\section{{{s}}}")
    for s in ("军费：两次谎言", "外面的估计", "企业的虚报", "增长率、毛泽东时期与纳粹时期", "修订", "口径", "压力", "卫星上看到的"):
        say(f"\\subsubsection{{{s}}}")


# ---------------------------------------------------------------------------------------------------
# 5. The figures (figsrc/fig_ch81.py imports these)
def figures_data() -> None:
    sv, gr = soviet(), greece()
    assert len(sv["ids"]) == 9 and max(sv["gnp"].values()) < 18 and min(sv["gnp"].values()) > 2
    assert [round(x, 1) for x in gr["rest"]] == [0.2, 1.1, 0.6, 2.2], gr["rest"]
    assert [round(x, 1) for x in gr["rev"]] == [2.1, 2.3, 2.3, 2.9], gr["rev"]
    assert max(gr["sept"]) < 5 and max(gr["b_after"]) < 13
    print(f"ok the data of the figures: nine estimates of 1980 ({min(sv['gnp'].values())}%-{max(sv['gnp'].values())}% of GNP);"
          f" Greek revisions of 2004 ({sum(gr['mil']):.1f} of {sum(gr['rev']):.1f} points military) and of 2009")


# ---------------------------------------------------------------------------------------------------
# 6. The book
# what other chapters tell: (words of this chapter, chapter where it is told, words there)
EVENTS = [(GUIDE, "ch80_evidence", GUIDE),
          ("毛泽东时期和纳粹时期的统计能信多少", "ch43_planned", "毛泽东时期的统计能信多少，在\\chref{ch:datareliability}"),
          ("斯大林（Joseph Stalin，1878—1953）", "ch31_soviet", "斯大林（Joseph Stalin，1878—1953）"),
          ("哈宁（Girsh Khanin，1937 年生）", "ch31_soviet", "哈宁（Girsh Khanin，1937 年生）"),
          ("普尔（Emil Puhl，1889—1962）", "ch30_alternatives", "普尔（Emil Puhl，1889—1962）"),
          ("1928—1940 年苏联的国民收入每年增长 13.9\\%", "ch31_soviet", "1928—1940 年苏联的国民收入每年增长 13.9\\%"),
          ("修正的具体做法没有文字记录", "ch43_planned", "据他们所知，修正的具体做法没有文字记录"),
          ("国际元是一种为跨国比较设计的记账单位", "ch21_divergence", "国际元是一种为跨国比较设计的记账单位"),
          ("两个版本同出一源，对得上并不证明登记完整（本书的解读）", "ch43_planned", "两个版本同出一源，对得上并不证明登记完整（本书的解读）"),
          ("官方统计的最后一个通胀数字是 2008 年 7 月的", "ch01_intro", "官方统计的最后一个通胀数字是 2008 年 7 月的"),
          ("按评论人 Dollar 的转述", "ch72_chinacredit", "按 Dollar 的转述，两种办法估出的高估，每年在 0.6 到 1.8 个百分点之间（本书的概括）"),
          (NEXT, "ch82_assetprices", "\\guidequestion{" + NEXT)]
# the chapters this chapter names, with their files
LATER = {"ch:accounts": "ch02_accounts", "ch:planned": "ch43_planned", "ch:chinacredit": "ch72_chinacredit",
         "ch:soviet": "ch31_soviet", "ch:alternatives": "ch30_alternatives", "ch:divergence": "ch21_divergence",
         "ch:external": "ch05_external", "ch:intro": "ch01_intro", "ch:eurocrisis": "ch69_eurocrisis"}
# the chapters that point here
# (Chapter 22 pointed here for Clark against Feinstein; the pointer was removed, Chapter 81 does not take it up)
POINTERS = ("ch01_intro", "ch02_accounts", "ch21_divergence", "ch31_soviet", "ch43_planned", "ch72_chinacredit",
            "parts")
# the persons of this chapter with their dates: their first mention (as a person) gives them
PERSONS = (("戈尔巴乔夫", "戈尔巴乔夫（Mikhail Gorbachev，1931—2022）"), ("斯大林", "斯大林（Joseph Stalin，1878—1953）"),
           ("卡塔耶夫", "卡塔耶夫（Vitalii Kataev，生卒年未详）"), ("别利亚科夫", "别利亚科夫（Oleg Beliakov，生卒年未详）"),
           ("阿赫罗梅耶夫", "阿赫罗梅耶夫（Sergei Akhromeev，1923—1991）"), ("哈宁", "哈宁（Girsh Khanin，1937 年生）"),
           ("普尔", "普尔（Emil Puhl，1889—1962）"))


def book(F, Q):
    """Life dates and what other chapters tell."""
    t = tex_text()
    for here, ch, there_ in EVENTS:
        assert here in t, here
        assert there_ in chapter(ch), (ch, there_)
    assert chapter("ch80_evidence").rstrip().endswith(GUIDE)
    named = set(re.findall(r"\\chref\{(ch:[^}]+)\}", t)) | set(re.findall(r"\\nameref\{(ch:[^}]+)\}", t))
    assert named == set(LATER), sorted(named ^ set(LATER))
    for label, ch in LATER.items():
        assert f"\\label{{{label}}}" in (ROOT / "zh" / f"{ch}.tex").read_text(encoding="utf-8"), (label, ch)
    for ch in POINTERS:
        assert re.search(r"\\(?:chref|ref|nameref)\{ch:datareliability\}", chapter(ch)), ch
    # the persons are first named in the narrative: the headings and the 史料说明 (a note on the sources) are left out
    body = t[t.index("\\end{chapterguide}"):]
    body = re.sub(r"\\begin\{deeper\}\[史料说明\].*?\\end\{deeper\}", "", body, flags=re.DOTALL)
    body = re.sub(r"\\(?:sub)*section\{[^}]*\}", lambda m_: " " * len(m_.group(0)), body)
    for name, words in PERSONS:
        assert body.count(words) == 1, name
        assert body.index(name) == body.index(words), name             # the first mention gives the dates
    for rid, words in (("loc_gorbachev", "1931-2022"), ("loc_akhromeev", "1923-1991")):
        assert words in quotes()[rid] or words in quotes()[rid + "_d"], rid
    # the Latin-script authors carry no dates
    for name in ("Harrison", "Martinez", "Merridale", "Davies", "Steinberg", "Berliner", "Nove", "Maddison", "Bolt",
                 "van Zanden", "Inklaar", "de Jong", "Broadberry", "Guan", "Li", "Clark", "Fixler", "de Francisco",
                 "Schaaf", "Chen", "Hsieh", "Song", "Dollar", "Fernald", "Hsu", "Spiegel", "Meng", "Smil",
                 "Moorsteen", "Powell", "Masliukov", "Glubokov", "Lee"):
        assert name in t, name
        assert not re.search(re.escape(name) + r"（[^）]*(?:年生|\d{4}—\d{4}|生卒年)", t), name
    print(f"ok {len(EVENTS)} statements of other chapters, {len(LATER)} other chapters named, {len(POINTERS)} chapters "
          f"point here, {len(PERSONS)} persons first named with their dates")


# the bibliography item of each document of the snapshot
ITEM_OF = {"hoover09_81": "harrison2009hoover", "harrison03_81": "harrison2003", "harrison11_81": "harrison2011",
           "bvz20_81": "boltvanzanden2020", "bijz18_81": "bolt2018", "martinez21_81": "martinez2021", "bea24_81": "fixler2024",
           "com2010_81": "com2010", "nbs23rev_81": "nbs2024rev", "nbs23qa_81": "nbs2024qa", "loc_gorbachev81": "loc81",
           "loc_akhromeev81": "loc81"}
# the works of other chapters' blocks this chapter cites, with what this chapter uses of them
OTHERS = {"com2010": "第 81 章另用", "harrison1993": "第 81 章另用", "smil1999": "第 81 章另用", "mqy2010": "第 81 章另用",
          "nca1946g": "第 81 章另用", "nca1946b": "第 81 章另用", "bms1943": "第 81 章另用", "bgl2017": "第 81 章另用",
          "broadberry2015": "第 81 章另用", "clark2010": "第 81 章另用", "bis2026": "第 81 章另用", "nbs2006a": "第 81 章另用",
          "nbs2006b": "第 81 章另用", "cchs2019": "第 81 章另用", "fhs2019": "第 81 章另用", "koech2011": "第 81 章另用"}
OWN = set(ITEM_OF.values()) - {"com2010"}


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


@lru_cache(maxsize=None)
def block() -> tuple[str, dict[str, str], dict[str, str]]:
    """The bibliography block of Chapter 81, its items and all items of the bibliography."""
    bib = (ROOT / "references_zh.tex").read_text(encoding="utf-8")
    start = bib.index("% ---- 第 81 章")
    following = re.search(r"^% ---- 第 \d+ 章", bib[start + 1:], re.MULTILINE)
    end = start + 1 + following.start() if following else bib.index("\\end{thebibliography}")
    text = bib[start:end]
    assert bib.index("% ---- 第 80 章") < start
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
    for words in ("a work of the United States government in the public domain", "licensed under CC BY 4.0",
                  "at most a few words quoted, the numbers used, the rest paraphrased",
                  "short phrases in Chinese translation only, otherwise paraphrased", "The copies read are not committed",
                  "No figure, chart or table of any source is reproduced", "Board of Trustees of Leland Stanford Junior University",
                  "the e-mail addresses and acknowledgements of Martinez's paper", "facts of the records"):
        assert words in lic, words
    assert "@" not in str(m)
    for words in ("each PDF quotation was found on the one PDF page its juan column gives",
                  "Harrison (2003), the cover and the abstract unnumbered, then PDF page - 2",
                  "a row of Harrison's table 1 is its last label word or words and its four figures"):
        assert words in m["notes"], words
    assert "the item com2010 of Chapter 69" in m["citation"]
    text, items, allitems = block()
    assert FETCH in unescape(text)
    assert "datareliability81\\_facts" in text
    assert f"共 {len(items)} 条" in text
    assert set(items) == OWN, sorted(set(items) ^ OWN)
    for key in OWN - {"loc81", "fixler2024", "nbs2024rev", "nbs2024qa"}:
        assert "正文里的中文是本书的翻译" in items[key] and "只短引，其余转述" in items[key], key
    assert "公有领域" in items["fixler2024"]
    for key in ("nbs2024rev", "nbs2024qa"):
        assert "只用数字" in items[key], key
    assert "作者定稿" in items["harrison2011"] and "WRAP" in items["harrison2003"]
    assert "n85050740" in items["loc81"] and "n86118922" in items["loc81"]
    # every document is named by its URL and SHA-256
    for key, s in m["sources"].items():
        body = allitems[ITEM_OF[key]]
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
    print(f"ok {len(cited)} works cited, {len(items)} in the bibliography block of Chapter 81")


MARKERS = {"本书的解读": 20, "本书的计算": 12, "本书的概括": 23, "本书的设定": 1, "本书的核对": 2, "本书的推导": 6}
KEY_TERMS = (("虚报", "pripiski"), ("外推法", "extrapolation"), ("平均绝对修订", "mean absolute revision"),
             ("夜间灯光", "night-time lights"))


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
              or after.startswith("，本书") or "是" in before[-2:] or before.endswith("本章与"))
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
                "工作簿给", "论文估计", "图显示", "统计量表明", "实录说", "公告说", "文件说", "电讯说",
                "解读说", "附注说", "法律说", "法案说", "报道说", "报道说明", "报表给出", "条例说", "摘要显示",
                "名单说", "报告显示", "战略说", "框架说", "回顾说", "意见说", "提要说", "规范档说", "结论说",
                "提案说", "页面说", "协议说", "结论里说", "公报里说", "行政令说", "白皮书说", "简报说", "附件说",
                "前言说", "短文说", "开幕词说", "讨论稿说", "序列显示", "预测显示", "研究显示", "研究表明", "模型表明",
                "背景说", "科学背景说", "背景也提到", "讲稿提到", "演讲提到", "模型证实", "回归显示", "结果显示",
                "文章的结论是", "档案显示", "档案说", "档案表明"):
        assert bad not in t, bad
    for bad in ("的一方可以说", "一方可以回应", "可以这样回应"):
        assert bad not in t, bad
    frame = re.compile(r"按[^，。；“”]{0,40}?的(?:说法|转述|解释|估计|叙述|描述|判断|概括|统计|数|记录|计算|整理|表|指数|数据库|定义|分类|综述|数据|区分|说明|模型|汇率|大事记|写法|口径|年表|设定|参数|预计|序列|工作簿|审计|数字|规定|名单|分法|框架|回顾|年报|解读|汇总|估算|问答|进展报告|白皮书|看法|讲稿|新闻稿|报告|列举|档案|基准)")
    for s in re.split(r"(?<=[。？！])|\n", main_):
        assert len(frame.findall(s)) <= 1, s
    # the debate is left open, each side with its own reply
    part = main_[main_.index("\\section{争论"):main_.index("\\section{今天还剩什么}")]
    assert re.search(r"至今没有定论。\s*$", part.rstrip()), part[-120:]
    assert "两方各有回应" in part and "已经说" in part and "在同一篇论文里也说" in part
    assert "一方主张" in part and "另一方主张" in part
    for words, k in MARKERS.items():
        assert t.count(words) == k, (words, t.count(words))
    for s in re.split(r"(?<=[。？！])|\n", main_):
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
    for term in ("\\textbf{虚报}", "\\textbf{外推法}", "\\textbf{夜间灯光}"):
        assert t.index(term) < t.index("\\begin{compare}"), term
    assert t.count("\\begin{deeper}[史料说明]") == 1 and t.count("\\begin{deeper}") == 1
    assert t.count("\\begin{keyeq}") == 1 and t.count("\\begin{equation}") == 0 and t.count("\\begin{align}") == 0
    assert t.count("\\begin{example}") == 2 and t.count("\\fig{") == 2 and t.count("\\begin{table}") == 0
    for f in ("dr_soviet", "dr_greece"):
        assert "{fig:" + f + "}" in t and "\\figref{fig:" + f + "}" in t, f
    for label in ("ex:datareliability-rebase", "ex:datareliability-compound"):
        assert f"\\label{{{label}}}" in t and t.count(f"\\exref{{{label}}}") >= 1, label
    assert "\\label{eq:datareliability-extrap}" in t and t.count("\\eqref{eq:datareliability-extrap}") >= 3
    case = t[t.index("\\begin{case}"):t.index("\\end{case}")]
    assert "希腊" in case[:20]                                     # the case box is outside the US
    body = t[t.index("\\end{chapterguide}"):]
    body = re.sub(r"\\(?:sub)*section\{[^}]*\}", lambda m_: " " * len(m_.group(0)), body)
    for term, en in KEY_TERMS:
        bold = f"\\textbf{{{term}}}（{en}）"
        assert t.count(bold) == 1, bold
        assert body.index(term) == body.index(bold) + len("\\textbf{"), term
    # the colours of the captions (STYLE §7): OUTPUT green, AMBER second, MUTED grey
    for words in ("灰色是 13\\%—17\\% 的一组", "绿色是约 8\\% 的两个", "琥珀色斜线是当时公布的 2.8\\%", "灰色是 2004 年 3 月通报的赤字",
                  "琥珀色斜线是 9 月补记的军费", "绿色是其余的修订", "灰色是此前报告的数，绿色是 21 日的数"):
        assert words in t, words
    for bad in ("蓝色", "朱红色", "紫色", "橙色"):
        assert bad not in t, bad
    # units explained at their first use
    for unit, words in (("卢布", "卢布是苏联的货币单位。"), ("帝国马克", "帝国马克是德国的货币单位。"), ("亩", "亩是中国的面积单位")):
        assert words in t, unit
    print("ok " + "，".join(f"{w_} {t.count(w_)}" for w_ in MARKERS))


def main() -> None:
    df = _rows()
    F, Y, Q = facts(), years(), quotes()
    check_readings(df)
    check_text()
    for part in (guide, opening, how, military, disclosure, outside, fraud, growth, premodern, example_rebase, grades,
                 revisions, measures, case_box, lights, example_compound, china, compare_box, practice, debate,
                 sources_box, legacy, takeaways, selfcheck, answers, ending, headings, clauses, wordnums, hedges):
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
