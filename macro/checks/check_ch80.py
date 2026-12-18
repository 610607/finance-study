"""Chapter 80 (怎样判断一个宏观理论是对的): every number and every quotation in zh/ch80_evidence.tex.

    python3 checks/check_ch80.py

Inputs:
  evidence80_facts          quotations of the chapter's sources with their page: the Royal Swedish Academy of Sciences'
                            press release of 10 October 2011 and its scientific background on the prize of 2011 (the copy
                            Chapter 54 read); Sims's Prize Lecture of 8 December 2011; Romer and Romer (NBER
                            Macroeconomics Annual 1989, a scan; American Economic Review, September 2004); Ramey's chapter
                            of the Handbook of Macroeconomics (2016, the corrected version); Nakamura and Steinsson's
                            slides 'Identification in Macroeconomics' (February 2018); the prize committee's scientific
                            background of 11 October 2021; Reifschneider and Tulip (FEDS 2017-020); the Federal Reserve's
                            Summary of Economic Projections of 9 December 2026.
  evidence80_unemp          the civilian unemployment rate of the United States, annual averages 1947-1999 (persons 16
                            years of age and over), from Table B-33 of the Economic Report of the President, February
                            2000. data/fetch/evidence80.py fetches the documents, builds this snapshot and checks each
                            quotation (a PDF's on its page).
  zh/...                    the statements of other chapters that this chapter repeats (EVENTS, told()); the chapters
                            that point here (POINTERS)

This script

1. reads the numbers of every row of evidence80_facts from its quotation by the rules of READINGS (or every figure,
   ALL) and compares them with the value column;
2. checks that the text quotes nothing word for word (no “…”);
3. checks each number of the text with said(): the phrase is in the text and each number is the value of a row, a
   number another chapter prints, a number of the unemployment snapshot or a result of the book's model; every Arabic
   number of the text must lie in a phrase said() read (coverage()); every chain a = b of plain arithmetic in the
   text's math holds (arithmetic());
4. checks the regression of the key equation (the closed form, the example, the bias's maximum and fig:ev_sim), the
   data of the figures (figsrc/fig_ch80.py imports them from here), the dates, the life dates, what other chapters
   tell, the licences and the bibliography block;
5. lists the rows no "% 据:" anchor of the text names (common.anchors).

NumPy and SciPy are used as they are: numpy.random.default_rng draws the shocks of the simulation, scipy.stats.linregress
fits the regression lines (of fig:ev_sim, and of a large sample that checks the closed form of the key equation), and
scipy.optimize.minimize_scalar finds the reaction a at which the bias is largest.

Set CH80_TEX to a scratch copy of the chapter to run the checks on it (mutation tests).
"""
from __future__ import annotations
import datetime as dt
import os
import re
import unicodedata
from fractions import Fraction
from functools import lru_cache
from importlib.metadata import version as dist_version
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize_scalar
from scipy.stats import linregress

from common import ROOT, anchors, load_snapshot, quoted

TEX = Path(os.environ.get("CH80_TEX", ROOT / "zh" / "ch80_evidence.tex"))   # a scratch copy for mutation tests
GUIDE = "宏观经济学只有一个地球、一段历史，怎样判断一个理论是对的？"             # Chapter 79's last words
NEXT = "苏联、毛泽东时期和纳粹时期的统计能信多少？前现代的 GDP 怎样重建？"     # Chapter 81's guide question
FETCH = "data/fetch/evidence80.py"
SNAP, UNEMP = "evidence80_facts", "evidence80_unemp"
RETRIEVED = "2026-12-18"
MONTHS = {"January": 1, "February": 2, "March": 3, "April": 4, "May": 5, "June": 6, "July": 7, "August": 8,
          "September": 9, "October": 10, "November": 11, "December": 12, "Sept": 9}
# the numbers some quotations write in words
WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7}
# the simulation of fig:ev_sim (the book's setting): b, a, the standard deviations, the number of draws, the seed
B, A, SU, SE, N_SIM, SEED = 0.5, 1.0, 1.0, 1.0, 400, 80


# ---------------------------------------------------------------------------------------------------
# Loaders
def num(s: str) -> float:
    """A number of the value column: '7', '-0.60', a fraction '1/3' or a number in words ('two')."""
    if s in WORDS:
        return float(WORDS[s])
    return float(Fraction(s)) if "/" in s else float(s)


@lru_cache(maxsize=None)
def _rows() -> pd.DataFrame:
    """The rows of evidence80_facts."""
    df, m = load_snapshot(SNAP, dtype=str, keep_default_na=False)
    assert m["used_in"] == [80] and m["fetch"] == FETCH and m["retrieved"] == RETRIEVED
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
# The data: the unemployment rate of Table B-33
@lru_cache(maxsize=None)
def unemp() -> pd.Series:
    """year -> the civilian unemployment rate (%), 1947-1999, persons 16 years of age and over."""
    df, m = load_snapshot(UNEMP)
    assert m["used_in"] == [80] and m["fetch"] == FETCH and m["retrieved"] == RETRIEVED and m["citation"] == "erp2000"
    assert "@" not in str(m)
    assert "Table B-33" in m["source"] and "16 years of age and over" in m["title"]
    assert "The table prints 1947 twice" in m["notes"] and "takes the second row of 1947" in m["notes"]
    assert "public domain" in m["license"]
    s = df.set_index("year")["rate"]
    assert list(s.index) == list(range(1947, 2000))
    return s


# ---------------------------------------------------------------------------------------------------
# The regression of the key equation (the book's model)
def slope(b: float, a: float, su: float, se: float) -> float:
    """eq:evidence-ols: the large-sample slope of y = -b i + u on i = a u + e."""
    return -b + a * su ** 2 / (a ** 2 * su ** 2 + se ** 2)


def slope_mixed(b: float, a: float, c: float, su: float, se: float) -> float:
    """The large-sample slope of y on a shock series x = e + c u (cov(y, x) / var(x))."""
    cov = -b * (a * c * su ** 2 + se ** 2) + c * su ** 2
    return cov / (se ** 2 + c ** 2 * su ** 2)


def draws(n: int, seed: int, a: float = A, b: float = B, su: float = SU, se: float = SE) -> dict[str, np.ndarray]:
    """The shocks u and e drawn by numpy.random.default_rng, the rate i = a u + e and the gap y = -b i + u."""
    rng = np.random.default_rng(seed)
    u, e = rng.normal(0.0, su, n), rng.normal(0.0, se, n)
    i = a * u + e
    return {"u": u, "e": e, "i": i, "y": -b * i + u}


@lru_cache(maxsize=None)
def large_sample() -> None:
    """The closed forms against scipy.stats.linregress on 400,000 draws."""
    for a in (0.0, 1.0, 2.0):
        for se in (1.0, 2.0):
            d = draws(400_000, 7, a=a, se=se)
            assert abs(linregress(d["i"], d["y"]).slope - slope(B, a, SU, se)) < 0.01, (a, se)
    d = draws(400_000, 7)
    x = d["e"] + 0.5 * d["u"]
    assert abs(linregress(x, d["y"]).slope - slope_mixed(B, A, 0.5, SU, SE)) < 0.01


def bias_peak(su: float, se: float) -> tuple[float, float]:
    """The reaction a at which the bias a su^2 / (a^2 su^2 + se^2) is largest, and the bias there (minimize_scalar)."""
    r = minimize_scalar(lambda a: -(a * su ** 2 / (a ** 2 * su ** 2 + se ** 2)), bounds=(0.0, 20.0), method="bounded",
                        options={"xatol": 1e-10})
    return float(r.x), float(-r.fun)


@lru_cache(maxsize=None)
def example() -> dict[str, float]:
    """ex:evidence-ols: b = 0.5, sigma_u = sigma_e = 1; (1) a = 1, (2) a = 2, (3) x = e + 0.5 u at a = 1."""
    large_sample()
    out = {"s1": slope(B, 1, SU, SE), "s2": slope(B, 2, SU, SE), "s3": slope_mixed(B, 1, 0.5, SU, SE),
           "cov3": -B * (1 * 0.5 + 1) + 0.5, "var3": 1 + 0.5 ** 2, "s0": slope(B, 0, SU, SE),
           "self3": slope(B, 1, 1.0, 2.0), "noshock": -B + 1 / 1.0}
    assert abs(out["s1"]) < 1e-12 and abs(out["s2"] + 0.1) < 1e-12 and abs(out["s3"] + 0.2) < 1e-12
    assert abs(out["cov3"] / out["var3"] - out["s3"]) < 1e-12
    assert out["s0"] == -B and abs(out["self3"] + 0.3) < 1e-12
    assert abs(slope(B, 1.0, SU, 1e-9) - out["noshock"]) < 1e-9                     # no surprises: -b + 1/a
    for su, se in ((1.0, 1.0), (1.0, 2.0), (2.0, 1.0), (0.7, 1.3)):
        a_, m_ = bias_peak(su, se)
        assert abs(a_ - se / su) < 1e-5 and abs(m_ - su / (2 * se)) < 1e-9, (su, se)
    assert all(slope(B, a, SU, SE) + B > 0 for a in np.linspace(0.01, 10, 200))     # a > 0: the bias is positive
    assert slope(B, 2, SU, SE) < slope(B, 1, SU, SE)                                 # larger a, smaller bias here
    for a in (0.5, 1.0, 2.0):                                                         # more surprises, less bias
        assert slope(B, a, SU, 2.0) < slope(B, a, SU, 1.0) < slope(B, a, SU, 0.5)
    return out


# ---------------------------------------------------------------------------------------------------
# 1. Readings of the quotations
FIGURES = re.compile(r"((?<![\w)%.,])[-−])?(\d[\d,]*(?:\.\d+)?|\.\d+)")


def figure(s: str) -> float:
    """'7,170', '.27', '-0.4', '−0.75' and full-width digits."""
    return float(unicodedata.normalize("NFKC", s).replace(",", "").replace("−", "-"))


def mixed(s: str) -> float:
    """'2¾' -> 2.75."""
    return float(s[:-1]) + {"¾": 0.75, "½": 0.5, "¼": 0.25}[s[-1]]


HOW = {"num": figure, "word": lambda s: float(WORDS[s]), "mixed": mixed}
# id -> [(phrase, how)], in order. A phrase 'context|word' is searched from the end of the previous match and read from
# `word`. Reifschneider and Tulip print 2¾; Ramey's sample is written 1954q3-2005q4.
READINGS: dict[str, list[tuple[str, str]]] = {
    "pr_lag": [("takes |one", "word"), ("or |two", "word")],
    "sl_37": [("on |seven", "word"), ("has |37", "num")],
    "rr_six": [("identify |six", "word")],
    "rr_14": [("the |three", "word"), ("is |-14", "num")],
    "rr_unemp": [("rate |two", "word"), ("typically |1.5", "num"), ("to |2.5", "num")],
    "rr_12": [("of |12", "num"), ("of |two", "word")],
    "r4_five": [("fall |five", "word"), ("roughly |two", "word")],
    "r4_one": [("A |one", "word")],
    "r4_lag": [("within |six", "word"), ("as much as |22", "num")],
    "r4_under3": [("after |four", "word"), ("under |3", "num")],
    "ra_seven": [("the |three", "word"), ("the |three", "word")],
    "ra_sample": [("|1954", "num"), ("–|2005", "num")],
    "rt_cpi": [("roughly |1", "num"), ("than |four", "word")],
    "rt_ur": [("reaching |2", "num"), ("and |2¾", "mixed")],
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


N_QUOTED = 81
# printed page = PDF page + offset
OFFSETS = {"simslec_80": 0, "rr89_80": 120, "rr04_80": 1054, "ramey16_80": 70, "nobel21_80": -2, "rt17_80": -2,
           "adv2011_80": -2}
SLIDES = ("ns18_80",)                       # 'slide N (PDF p. M)': 65 slides on 70 PDF pages
WEB = ("nobel11pr_80", "sep26_80")
IMAGES = ("rr89_80",)                       # a scan whose text layer runs the words together
# the cover of the 2021 background and the first two pages of Reifschneider and Tulip are unnumbered
UNNUMBERED = {("nobel21_80", 1), ("rt17_80", 1), ("rt17_80", 2)}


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
                    "Avenue", "Boulevard", "Street", "Box 50005", "born in", "Born in", "Birthplace", "married",
                    "her children", "his children", "wife", "husband", "Director of", "homepage", "Homepage",
                    "University of Chicago", "Princeton", "Harvard", "Massachusetts Institute", "Berkeley",
                    "Columbia University", "New York University", "University of California", "Stockholm"):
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
    assert set(OFFSETS) | set(SLIDES) | set(WEB) == set(src)
    assert all(s.get("user_agent") == "curl/8.5.0" and s["retrieved"] == RETRIEVED for s in src.values())
    assert not any(s.get("columns") for s in src.values())
    # printed pages against PDF pages; the slides; the web pages
    slides = []
    for r in df.itertuples():
        fmt = src[r.file]["format"]
        if r.file in WEB:
            assert r.juan == "web page" and fmt == "html", (r.id, r.juan)
            continue
        assert fmt == ("image" if r.file in IMAGES else "pdf"), r.id
        if r.file in SLIDES:
            g = re.fullmatch(r"slide (\d+) \(PDF p\. (\d+)\)", r.juan)
            assert g, (r.id, r.juan)
            slides.append((int(g.group(2)), int(g.group(1))))
            continue
        u = re.fullmatch(r"unnumbered \(PDF p\. (\d+)\)", r.juan)
        if u:
            assert (r.file, int(u.group(1))) in UNNUMBERED, (r.id, r.juan)
            continue
        g = re.fullmatch(r"p\. (-?\d+) \(PDF p\. (\d+)\)", r.juan)
        assert g, (r.id, r.juan)
        printed, pdf = int(g.group(1)), int(g.group(2))
        assert printed == pdf + OFFSETS[r.file], (r.id, r.juan)
        assert not any(f == r.file and pdf <= p_ for f, p_ in UNNUMBERED), r.id    # past the unnumbered front pages
    # a slide built up over several pages appears more than once: the slide number never runs ahead of the PDF page
    slides.sort()
    assert all(s <= p <= 70 and s <= 65 for p, s in slides)
    assert all(s1 <= s2 and p1 - s1 <= p2 - s2 for (p1, s1), (p2, s2) in zip(slides, slides[1:]))
    assert len({p for p, _ in slides}) == len({s for _, s in slides})                    # one page per slide used
    # the versions
    for key, words in (("nobel11pr_80", "press release of 10 October 2011"),
                       ("nobel11pr_80", "Sveriges Riksbank Prize in Economic Sciences in Memory of Alfred Nobel 2011"),
                       ("simslec_80", "Christopher A. Sims, 'Statistical Modeling of Monetary Policy and Its Effects'"),
                       ("simslec_80", "Prize Lecture, December 8, 2011"), ("simslec_80", "printed page = PDF page"),
                       ("adv2011_80", "'Empirical Macroeconomics'"), ("adv2011_80", "the copy Chapter 54 read"),
                       ("rr89_80", "Christina D. Romer and David H. Romer, 'Does Monetary Policy Matter?"),
                       ("rr89_80", "NBER Macroeconomics Annual 1989, vol. 4, pp. 121-170"),
                       ("rr89_80", "printed page = PDF page + 120"), ("rr89_80", "a scan whose text layer runs words together"),
                       ("rr04_80", "'A New Measure of Monetary Shocks: Derivation and Implications'"),
                       ("rr04_80", "American Economic Review 94(4), September 2004, pp. 1055-1084"),
                       ("rr04_80", "printed page = PDF page + 1054"),
                       ("ramey16_80", "Valerie A. Ramey, 'Macroeconomic Shocks and Their Propagation'"),
                       ("ramey16_80", "Handbook of Macroeconomics, vol. 2A, 2016, pp. 71-162"),
                       ("ramey16_80", "the published chapter with corrections"), ("ramey16_80", "printed page = PDF page + 70"),
                       ("ns18_80", "Emi Nakamura and Jón Steinsson, 'Identification in Macroeconomics', slides, February 2018"),
                       ("ns18_80", "65 slides on 70 PDF pages"),
                       ("nobel21_80", "'Answering Causal Questions Using Observational Data'"),
                       ("nobel21_80", "11 October 2021"), ("nobel21_80", "the cover unnumbered"),
                       ("rt17_80", "David Reifschneider and Peter Tulip, 'Gauging the Uncertainty of the Economic Outlook"),
                       ("rt17_80", "Finance and Economics Discussion Series 2017-020"), ("rt17_80", "February 24, 2017"),
                       ("rt17_80", "two pages unnumbered, then printed page = PDF page - 2"),
                       ("sep26_80", "Summary of Economic Projections, December 9, 2026, accessible version")):
        assert words in version(key), (key, words)
    print(f"ok {len(df)} rows; {len(READINGS)} read by rules, {len(ALL())} read whole")


# rows without values whose quotations print figures that are not numbers of the story (none are read)
NO_VALUES: tuple[str, ...] = ("ns_perverse", "ns_oil")          # 'after 9/11', 'Hoover-Perez 94'


# ---------------------------------------------------------------------------------------------------
# 2. The quotations of the text (the chapter has none)
def tex_text() -> str:
    return "\n".join(l for l in TEX.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("%"))


def check_text() -> None:
    """The chapter's question is in the guide, ends the opening and opens the last section, and the last words are
    Chapter 81's question; the chapter quotes nothing word for word."""
    t = tex_text().rstrip()
    assert t.endswith(NEXT), "the last words are not Chapter 81's question"
    assert t.count(GUIDE) == 3 and "\\guidequestion{" + GUIDE in t and "\\cite{sims2011}。本书的许多争论，都以至今没有定论收尾（本书的概括）。" + GUIDE in t
    assert "\\textbf{开头的问题。}" + GUIDE in t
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


N_CHAINS = 4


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


def weekday(d: list[float], m_: int, want: int) -> None:
    """The date (day, year) of a row with the month m_ falls on the weekday want (Monday 0)."""
    assert dt.date(int(d[1]), m_, int(d[0])).weekday() == want, (d, m_)


# ---------------------------------------------------------------------------------------------------
# 4. The text, section by section
def guide(F, Y, Q):
    plan = (ROOT / "docs" / "PLAN.md").read_text(encoding="utf-8")
    for goal in ("区分相关与因果，说明宏观识别的特殊困难", "区分校准与估计、样本内拟合与样本外预测", "用本书的若干争论练习评估证据"):
        assert goal in plan, goal
        say(f"\\item {goal}")
    assert "比较向量自回归（Sims 1980）、叙事识别（Romer & Romer）、跨地区与自然实验方法（Nakamura & Steinsson 2018）" in plan
    said("\\item 比较向量自回归（Sims 1980）、叙事识别（Romer \\& Romer）、跨地区与自然实验方法（Nakamura \\& Steinsson 2018）",
         F["sl_1980"][0], F["ns_date"][0])
    say("\\guideprereq{\\chref{ch:ratex}\\enspace\\nameref{ch:ratex}；\\chref{ch:multipliers}\\enspace"
        "\\nameref{ch:multipliers}}")


def opening(F, Y, Q):
    d = F["pr_date"]
    weekday(d, month("pr_date", "October"), 0)                                         # a Monday
    said("2011 年 10 月 10 日是星期一（本书的核对）", d[1], month("pr_date", "October"), d[0])
    said("当年的诺贝尔经济学奖授予萨金特（Thomas J. Sargent，1943 年生）与 Sims", F["pr_born"][0])
    assert told("ch48_ratex", "萨金特（Thomas J. Sargent，1943 年生）") == F["pr_born"]
    has("pr_born", "Thomas J. Sargent"), has("pr_motiv", "cause and effect in the macroeconomy")
    say("获奖的理由，是他们对宏观经济中因果关系的实证研究")
    has("pr_q1", "temporary increase in the interest rate or a tax cut"), has("pr_q2", "permanent change in its inflation target")
    say("科学院在新闻稿里先问：利率暂时提高或者减税，GDP 与通胀会怎样", "央行永久改变通胀目标，或者政府改变预算平衡的目标，又会怎样")
    has("pr_twoway", "two-way relationships"), has("pr_expect", "primary aspects of this interplay")
    say("按科学院的新闻稿，政策影响经济，经济也影响政策，对未来的预期是这种相互作用的主要方面")
    has("pr_sargent", "permanent changes"), has("pr_sims", "vector autoregression", "temporary changes")
    say("萨金特研究政策的永久改变，Sims 用\\chref{ch:multipliers}讲过的向量自回归研究暂时的改变")
    has("pr_twoway", "usually")
    say("难处在于因果往往是双向的（本书的概括）")
    has("pr_complement", "independently", "complementary in several ways")
    d = F["sl_date"]
    weekday(d, month("sl_date", "December"), 3)                                        # a Thursday
    said("2011 年 12 月 8 日是星期四（本书的核对）", d[1], month("sl_date", "December"), d[0])
    has("sl_tension", "constraints and tensions"), has("sl_disagree", "disagree strongly")
    has("sl_replaced", "not so much resolved as replaced by new disputes")
    say("有些争论与其说解决了，不如说被新的争论取代了")
    said("例子是约 1950 年以来，人们对货币政策怎样决定、有什么作用的认识", F["sl_1950"][0])
    has("sl_1950", "since around 1950"), has("sl_shaky", "ascent to higher ground", "still shaky")
    say("他说，这是向更高处的攀登，脚下却仍不稳")


def world(F, Y, Q):
    tin = "1936 年 9 月的牛津会议上，丁伯根（Jan Tinbergen，1903—1994）介绍了他用约 12 个方程描述一战以后美国经济周期的尝试"
    said("\\chref{ch:phillips}讲过，" + tin, *told("ch38_phillips", tin))
    said("按 Sims，丁伯根 1939 年的书提出的，大概是第一个用统计方法估计的多方程经济时间序列模型", F["sl_tinbergen"][0])
    has("sl_tinbergen", "probably the first multiple-equation, statistically estimated")
    said("凯恩斯（John Maynard Keynes，1883—1946）写书评否定了它", *told("ch32_generaltheory", "凯恩斯（John Maynard Keynes，1883—1946）"))
    has("sl_keynes", "dismissed it"), has("sl_keynes2", "could ever be a framework for testing a theory")
    has("sl_haavelmo", "test and compare models", "nature of their errors"), has("sl_prob", "probability distributions")
    say("Sims 说，Haavelmo 认为模型可以检验、可以比较，条件是写明误差的性质", "也就是说，模型要写成观测数据的概率分布")
    s = F["sl_1965"]
    said("按 Sims，大模型的第一阶段 1965 年成书，有 25 位作者、776 页，估计了约 150 个方程", s[1], s[0], s[2], s[3])
    has("sl_1965", "approximately 150 estimated equations")
    said("可用的数据只有约 44 个季度", F["sl_44"][0])
    has("sl_44", "about 44 quarters"), has("sl_nopolicy65", "no notion that policy itself")
    has("sl_mps", "main working model used in the US Federal Reserve’s policy process")
    say("这一路后来发展成 MPS 模型，成了美联储政策过程的主要工作模型")
    say("另一路是弗里德曼（Milton Friedman，1912—2006）与施瓦茨（Anna J. Schwartz，1915—2012）")
    for p in ("弗里德曼（Milton Friedman，1912—2006）", "施瓦茨（Anna J. Schwartz，1915—2012）"):
        said(p, *told("ch28_depressionus", p))
    fs = "他们的办法是找货币政策出于别的原因变动的时候，看产出与物价是否跟着变"
    told("ch28_depressionus", fs)
    say("\\chref{ch:depressionus}讲过，" + fs + "。")
    has("sl_fs", "high correlation between money growth and both prices and real activity")
    has("sl_fsbook", "money stock had moved first, and income had followed"), has("sl_mainforce", "main driving force")
    say("他们在书里论证，许多时候货币先动，收入随后", "货币主义者由此认为，货币政策是经济周期的主要推动力")
    said("托宾（James Tobin，1918—2002）1970 年说明", *told("ch39_consumption", "托宾（James Tobin，1918—2002）"),
         F["sl_tobin"][0])
    has("sl_tobin", "erratic monetary policy was not a source of fluctuations", "could arise in a model")
    has("sl_tobindet", "deterministic model")
    say("即使货币政策的忽松忽紧不是波动的来源，模型里也可能出现高相关与先后次序")
    said("Sims 自己 1972 年指出，货币是否外生，可以检验", F["sl_1972"][0])
    has("sl_feedback", "future money stock would help explain income", "It turned out it did not")
    say("他说，相关若来自收入对货币的反馈，未来的货币也会帮助解释收入；结果没有，证实了货币主义者的统计设定")
    has("sl_incorrect", "essentially incorrect", "a major source", "stabilizing money growth would stabilize the economy")
    say("他们认为货币政策的忽松忽紧是波动的主要来源之一，稳住货币增长就能稳住经济")
    has("sl_noframe", "could not even be used to frame the question")
    say("凯恩斯主义的大模型里没有政策行为，连这个问题都提不出来")


def identification(F, Y, Q):
    said("按 2021 年诺贝尔经济学奖的科学背景，观测数据有一个根本的\\textbf{识别}（identification）问题", F["n21_title"][0])
    has("n21_ident", "fundamental identification problem", "remains unclear")
    ident = "估计以前要先问能不能识别，即数据能不能把一个方程与其他方程的组合区分开"
    told("ch38_phillips", ident)
    say("\\chref{ch:phillips}讲过，" + ident + "。")
    said("Nakamura 与 Steinsson 2018 年 2 月在讲稿里说，美联储雇了数百名经济学博士，好让政策尽可能内生", F["ns_date"][0],
         month("ns_date", "February"))
    has("ns_endog", "hundreds of PhD economists")
    assert "endogenous" in note("ns_endog")
    said("美联储 2008 年大幅降息，是有原因的，比如房市崩溃与金融危机", F["ns_2008"][0])
    has("ns_2008", "lowered rates aggressively"), has("ns_reason", "housing collapse and financial crisis")
    has("ns_ols", "OLS regression of output on interest rates does not capture"), has("ns_combined", "combined effects")
    # the model and the key equation
    said("设产出缺口$y$受利率$i$与别的冲击$u$影响，$y=-bi+u$，$b>0$，加息的作用是$-b$", 0)
    say("央行看到$u$就逆风而行，$i=au+e$，$a$是反应的强度，$e$是与$u$无关的政策意外",
        "\\hat\\beta=\\frac{\\operatorname{cov}(y,i)}{\\operatorname{var}(i)}=-b+\\frac{a\\sigma_u^2}{a^2\\sigma_u^2+\\sigma_e^2}.")
    # the step to the key equation: u and e are unrelated, so var(i) and cov(y, i) follow from i = a u + e
    say("两者无关，所以$\\operatorname{var}(i)=a^2\\sigma_u^2+\\sigma_e^2$，$\\operatorname{cov}(y,i)=-b\\operatorname{var}(i)+a\\sigma_u^2$",
        "用$y$对$i$回归，样本很大时斜率是这个协方差与方差之比（本书的推导）")
    e = example()
    said("央行逆风而行时$a>0$，偏差为正，回归低估了加息的作用（本书的推导）", 0)
    said("政策意外的方差越大，偏差越小；没有意外时，斜率是$-b+1/a$，与$b$无从分开（本书的推导）", 1)
    said("偏差并不随$a$一路变大，$a=\\sigma_e/\\sigma_u$时最大，为$\\sigma_u/(2\\sigma_e)$（本书的推导）", 2)
    # the example
    said("取$b=0.5$，$\\sigma_u=\\sigma_e=1$，数字为教学输入", B, SU)
    said("（1）$a=1$时，式~\\eqref{eq:evidence-ols}的斜率是多少？（2）$a=2$呢？", 1, 1, 2, 2)
    said("（3）$a=1$，研究者找到的冲击序列却混进了一半的$u$，即$x=e+0.5u$", 3, 1, 0.5)
    said("（1）$\\hat\\beta=-0.5+1/(1+1)=0$（本书的计算）", 1, B, 1, 1, 1, e["s1"])
    say("加息有作用，回归却看不出任何关系（本书的解读）")
    assert abs(e["s2"] / -B - 1 / 5) < 1e-12                                      # one fifth of the true effect
    said("（2）$\\hat\\beta=-0.5+2/(4+1)=-0.1$，只有真实作用的五分之一（本书的计算）", 2, B, 2, 4, 1, e["s2"])
    assert e["s2"] - (-B) < e["s1"] - (-B)
    say("$a$更大，偏差反而小了一点（本书的解读）")
    said("（3）$\\operatorname{cov}(y,x)=-0.5\\times(0.5+1)+0.5=-0.25$，$\\operatorname{var}(x)=1.25$，斜率是$-0.2$（本书的计算）",
         3, B, 0.5, 1, 0.5, e["cov3"], e["var3"], e["s3"])
    assert abs(e["s3"] / -B - 4 / 10) < 1e-12                                     # four tenths
    said("这只有$e$的真实作用$-0.5$的十分之四（本书的计算）", B)
    # fig:ev_sim
    p = sim_panel()
    said("\\exref{ex:evidence-ols}的模拟：$b=0.5$，$a=1$，$\\sigma_u=\\sigma_e=1$，400 个观测（本书的设定）", B, A, SU, N_SIM)
    said("（a）产出缺口对利率：灰色点是观测，绿色实线是回归线，几乎是平的；琥珀色虚线与方块是加息的真实作用，斜率$-0.5$。", B)
    said("（b）产出缺口对政策意外$e$，回归线的斜率接近$-0.5$。", B)
    assert abs(p["slope_i"]) < 0.1 and abs(p["slope_e"] + B) < 0.1
    say("本书用 NumPy 的 \\texttt{random.default\\_rng} 抽样，用 SciPy 的 \\texttt{stats.linregress} 拟合（本书的计算）\\cite{scipy}")
    # Romer and Romer, Ramey
    said("Romer 与 Romer 1989 年引了 Kareken 与 Solow 的论点", Y["rr_kareken"])
    say("按这个论点，美联储若主动用货币政策抵消别的因素对产出的作用")
    has("rr_kareken", "no discernible relation between money and output even though money had large real effects")
    assert "Kareken and Solow" in note("rr_kareken")
    said("Ramey 2016 年举了财政的例子", Y["ra_nocorr"])
    has("ra_nocorr", "no correlation between GDP and government spending"), has("ra_opposite", "with opposite signs")
    has("sl_black", "for the same reason that stock prices would"), has("sl_ordering", "negligible effects")
    has("sl_asset", "would tend to imply that any asset price from a smoothly functioning market", "causes")
    say("Sims 说，他用在货币与收入回归上的那种检验，往往会把运转顺畅的市场上的任何资产价格，判为别的公开可观测变量变动的原因")
    say("资产价格反映对未来的预期，所以总是先动（本书的解读）")
    has("sl_conv", "Fischer Black", "in conversation with me")
    say("Fischer Black 在与 Sims 的交谈里从一开始就认为，货币在货币主义者的回归里看似单向影响收入，原因与股价一样")
    has("sl_notstrong", "not strong support for the monetarist causal interpretations")
    say("所以这个结果并不有力地支持货币主义者的因果解释")
    said("Sims 1989 年建了一个模型，证实了这个直觉", F["sl_1989"][0])
    said("上一节的问题有了答案：1972 年的检验通过了，并不说明货币是波动的原因（本书的解读）", F["sl_1972"][0])


def var_section(F, Y, Q):
    say("货币需求方程用收入与利率解释货币存量（本书的解读）")
    has("sl_misspec", "money demand equations were mis-specified")
    said("Sims 说，货币若像他 1972 年的论文所说，在收入对货币的回归里表现得像正当的解释变量，经验的货币需求方程看来就很可能设定错了",
         F["sl_1972"][0])
    said("Mehra 1978 年去查是否如此", F["sl_mehra"][0])
    has("sl_mehra2", "surprisingly", "income and interest rates were explaining money causally")
    has("sl_together", "The only way to reconcile these results")
    said("Sims 1980 年把这样的模型写成向量自回归", F["sl_1980"][0])
    say("Ramey 说，Sims 引入向量自回归，彻底改变了对随机冲击驱动的系统的研究")
    has("sl_1980", "as a vector autoregression, or VAR"), has("ra_rev", "revolutionized")
    has("sl_rate", "much of the variation in money stock is predictable"), has("sl_postwar", "particularly so after World War II")
    has("sl_ip", "considerable part of the postwar variation in the interest rate")
    has("sl_systematic", "shutting down its variation would reduce business cycle fluctuations")
    say("他说，货币政策若部分是有规律、可预测的，就不清楚把它的变动关掉能否减少周期波动")
    has("sl_descr", "statistical descriptions of time series")
    said("Sims 1986 年假定，利率只能滞后地影响私人投资", F["sl_1986"][0])
    has("sl_delay", "only with a delay", "could not, because of delays in data availability, respond within the quarter")
    has("sl_svar", "structural vector autoregressions")
    say("这样少量加入理论约束、用来预测政策作用的模型，后来叫结构向量自回归")
    say("政策意外发生以后，各个变量随时间的反应，叫\\textbf{脉冲响应}（impulse response）（本书的解读）")
    has("ra_irf", "to estimate impulse response functions")
    said("按 Sims 1986 年的模型，货币紧缩以后，利率上升，产出与投资下降，货币存量减少，物价缓慢下降", F["sl_1986"][0])
    has("sl_plausible", "slowly decreased prices"), has("sl_modest", "non-trivial", "only a modest fraction")
    has("pr_lag", "economic growth declines gradually already in the short run", "a couple of years")
    say("增长短期里就逐渐放慢，几年后才恢复，通胀通常一两年后才下降")
    assert F["pr_lag"] == [1, 2]
    has("ra_innoc", "not as innocuous as they might seem at first glance"), has("ra_foresight", "may invalidate")
    has("ns_described", "minimal identifying assumptions"), has("ns_minimal", "strong identifying assumptions")
    has("ns_iterate", "iterating forward entire"), has("ns_whole", "Entire system must be correct")
    said("他们举了 2001 年的例子（本书的概括）", F["ns_911"][0])
    said("美联储 2001 年 9 月因恐怖袭击降息，袭击改变了它对未来产出增长与通胀的判断", F["ns_911"][0], month("ns_911", "Sept"))
    has("ns_911why", "assessment of future output growth and inflation")
    has("ns_obviously", "Obviously not")
    say("他们说，实际上这次降息显然不是外生的")
    has("ns_911", "terrorist attack"), has("ns_controls", "Nothing had yet happened to controls in VAR")
    has("ns_unexpl", "therefore an exogenous shock"), has("ns_perverse", "perversely, attributed to exogenous easing")


def narrative(F, Y, Q):
    tax = "加税 GDP 的 1\\%，以后三年产出下降近 3\\%\\cite{romer2010}"
    said("\\chref{ch:multipliers}讲过，按 Romer 与 Romer 的叙事法，" + tax, *told("ch68_multipliers", tax))
    told("ch68_multipliers", "这就是\\textbf{叙事法}（narrative approach）")
    said("他们 1989 年先把这个办法用在货币政策上", Y["rr_method"])
    has("rr_name", "narrative approach"), has("rr_method", "not driven by developments on the real side of the economy")
    has("rr_test", "unusually low following negative shocks"), has("rr_reverse", "reverse causation problem")
    has("rr_negonly", "almost always stem from a desire to halt declines in real output")
    has("rr_negonly2", "we focus only on negative shocks"), has("rr_records", "contemporary Federal Reserve records")
    has("rr_retro", "biased by a knowledge of the subsequent behavior")
    assert word("rr_six", "six") == 6 == len(F["rr_dates"])
    has("rr_six", "to attempt to induce a recession to reduce inflation")
    say("按这些记录，二战以后，美联储有六次为降低通胀而试图引发衰退")
    d = F["rr_dates"]
    mo = [month("rr_dates", m_) for m_ in ("October", "September", "December", "April", "August")] + [month("rr_dates", "October")]
    has("rr_dates", "October 1947", "September 1955", "December 1968", "April 1974", "August 1978", "October 1979")
    said("六个日期是 1947 年 10 月、1955 年 9 月、1968 年 12 月、1974 年 4 月、1978 年 8 月与 1979 年 10 月",
         d[0], mo[0], d[1], mo[1], d[2], mo[2], d[3], mo[3], d[4], mo[4], d[5], mo[5])
    # fig:ev_romer
    s = unemp()
    said("美国的年平均失业率（绿色实线），1947—1999 年，\\%（16 岁及以上的平民）", s.index.min(), s.index.max(), 16)
    said("灰色竖线是 Romer 与 Romer 1989 年找出的六个日期", Y["rr_dates"])
    assert s.idxmax() == 1982 and (s == s.max()).sum() == 1
    said("失业率最高的是 1982 年，9.7\\%", 1982, s[1982])
    said("本书的作图。数据：《总统经济报告》2000 年版表 B-33", 2000, 33)
    # the results
    has("rr_history", "considerably lower than would be predicted")
    r = F["rr_14"]
    assert word("rr_14", "three") == r[0]
    said("三年里低得最多的时候，平均低 14\\%", -r[1])
    has("rr_14", "average maximum departure")
    e = F["rr_8_21"]
    said("最少的是 1978 年 8 月那一次，低 8\\%；最多的是 1979 年 10 月，低 21\\%", e[1], month("rr_8_21", "August"), -e[0], e[3],
         month("rr_8_21", "October"), -e[2])
    u = F["rr_unemp"]
    said("失业率两年后通常比预测高 1.5—2.5 个百分点，1968 年 12 月那一次是例外", u[1], u[2], F["rr_1968"][0],
         month("rr_1968", "December"))
    has("rr_unemp", "typically"), has("rr_1968", "The exception is the behavior of unemployment")
    t12 = F["rr_12"]
    said("他们的结论是，转向紧缩平均最终让工业生产下降 12\\%，失业率上升 2 个百分点", t12[0], t12[1])
    has("rr_12", "on average, to an ultimate reduction"), has("rr_25", "roughly two and one half years")
    say("最大的作用在约两年半以后")
    has("rr_decisive", "decisive evidence")
    # the book's reading of the figure
    rises = {y: s.loc[y + 1:y + 3].max() > s.loc[y] for y in map(int, d)}
    assert all(rises.values()), rises
    said("按年平均失业率，每个日期以后三年里，都有一年比当年高（\\figref{fig:ev_romer}；本书的计算）", )
    said("例如 1974 年是 5.6\\%，1975 年是 8.5\\%", 1974, s[1974], 1975, s[1975])
    assert 1974 in d
    say("只看这张图，却分不出是紧缩造成了衰退，还是别的原因（本书的解读）")
    # the dangers
    has("rr_bias", "unconscious bias", "judgmental and retrospective"), has("rr_harder", "searching harder")
    has("rr_misclass", "misclassify shocks"), has("rr_careful", "carefully and systematically")
    say("他们的结论是，叙事法要用，但要用得小心、有系统")
    # 2004
    said("2004 年，他们换了办法（本书的概括）", Y["r4_period"])
    p = F["r4_period"]
    said("他们用美联储的数量与叙事记录，推出 1969—1996 年每次会议前后有意的联邦基金利率变动", p[0], p[1])
    has("r4_records", "Quantitative and narrative records", "around FOMC meetings")
    say("会议指美联储制定货币政策的联邦公开市场委员会（FOMC）的会议（本书的解读）")
    told("ch74_inflation21", "美联储制定货币政策的联邦公开市场委员会（FOMC）")
    has("r4_regress", "internal forecasts", "free of systematic responses to information about future developments")
    has("r4_green", "prepared by the Federal Reserve staff before each meeting", "play a key role in policy deliberations")
    has("r4_resid", "not taken in response to information about future economic developments")
    f5 = F["r4_five"]
    said("按这个序列，1 个百分点的冲击以后，工业生产 5 个月后开始下降，约两年后到最低", F["r4_one"][0], f5[0])
    assert f5[1] == 2
    said("最低时降 4.3\\%", F["r4_43"][0])
    said("物价头 22 个月几乎不变，48 个月后低 6\\%", F["r4_22"][0], F["r4_48"][0], F["r4_48"][1])
    has("r4_ppi", "PPI for finished goods", "due partly to")
    say("这里的物价是最终产品的生产者价格指数", "他们说，物价的作用比以前的研究大，部分是因为用了这个指数")
    said("改用别的价格序列，四年后的作用略低于 3\\%，仍比以前的研究大得多", F["r4_under3"][1])
    assert F["r4_under3"][0] * 12 == F["r4_48"][0]                                  # four years = 48 months
    has("r4_under3", "slightly under", "substantially larger than previous work")
    has("r4_lag", "in some specifications", "within six months")
    said("他们也说，物价的时滞随设定而变，有的设定里 6 个月内就开始下降", F["r4_lag"][0])
    said("改用实际的联邦基金利率，估计出的加息对物价的作用在 48 个月里都是正的", F["r4_puzzle"][0])
    say("加息像是推高了物价，这就是所谓价格之谜")
    assert "price puzzle" in note("r4_puzzle")
    has("r4_under", "underestimate the negative impact of increases in interest rates")
    say("这正是式~\\eqref{eq:evidence-ols}的偏差方向（本书的解读）")
    has("ra_doesnot", "It does not."), has("ra_consol", "bad news about the future growth of the economy")
    has("ns_dice", "Fed does not roll dice."), has("ns_response", "is a response to something")
    has("ns_some", "directly affects outcome variable of interest"), has("ns_endo", "These are endogenous")
    has("ns_prefs", "preferences"), has("ns_beliefs", "beliefs about how economy works")
    say("能当作货币冲击的，是后一类（本书的解读）")


def natural(F, Y, Q):
    said("按 2021 年诺奖的科学背景，自然实验是一种研究设计", F["n21_title"][0])
    has("n21_natexp", "as good as random variation caused by nature, institutions, or policy changes")
    said("例子之一是 Card 与 Krueger 1994 年的研究", F["n21_ck94"][0])
    c = F["n21_ck"]
    said("1992 年 4 月，新泽西州把最低工资从每小时 4.25 美元提到 5.05 美元", c[2], month("n21_ck", "April"), c[0], c[1])
    said("他们调查了新泽西与宾夕法尼亚东部的 410 家快餐店，宾夕法尼亚的最低工资没有变", F["n21_410"][0])
    assert F["n21_pa"][0] == c[0]
    has("n21_pa", "remained at $4.25")
    said("新泽西的起薪平均比宾夕法尼亚多涨 11\\%，就业却没有下降的证据", F["n21_11"][0])
    has("n21_noemp", "no evidence of a decline in employment")
    said("按科学背景的脚注 16，Neumark 与 Wascher 2000 年批评了这项研究的数据质量", 16, F["n21_neumark"][1])
    assert "footnote 16" in note("n21_neumark") and F["n21_neumark"][0] == F["n21_ck94"][0]
    has("n21_redid", "administrative data from the Bureau of Labor Statistics"), has("n21_notsig", "not statistically significant")
    said("Card 与 Krueger 2000 年改用劳工统计局的行政数据重做，新泽西的估计为正，但统计上不显著", F["n21_redid"][0])
    has("n21_ideal", "strong claim for internal validity"), has("n21_internal", "population and context studied")
    has("n21_external", "generalized to other populations and other settings")
    has("n21_assume", "unrelated to the treatment status of all other individuals"), has("n21_ge", "general equilibrium effects")
    assert "footnote 42" in note("n21_ge")
    say("按科学背景的一条脚注，经济学奖委员会讲解时假定，一个人的结果与别人是否受处理无关", "这条假定排除了比如一般均衡效应",
        "可宏观问题正在一般均衡里（本书的解读）")
    has("n21_macro", "arguably particularly difficult", "fully convincing instruments")
    say("\\textbf{工具变量}（instrumental variable）是只经由所研究的原因影响结果的变量（本书的解读）",
        "按这份科学背景，在宏观经济学里，可以说尤其难找到完全令人信服的工具变量，理论模型因此历来作用更大")
    said("按科学背景，2011 年授给宏观经济学家萨金特与 Sims 的奖，奖励的是与此有关的贡献", F["n21_2011"][0])
    has("n21_2011", "rewarded related contributions"), has("ns_few", "few and far between"), has("ns_extval", "Rarely see exactly")
    loc = "估计看来正渐渐集中在 1.5 附近，只是很不精确"
    said("\\chref{ch:multipliers}讲过，地区乘数的" + loc, *told("ch68_multipliers", loc))
    told("ch68_multipliers", "\\textbf{地区乘数}（local multiplier）")
    said("按 Nakamura 与 Steinsson 的讲稿，地区财政乘数的估计集中在 1.5—2.0", *F["ns_local"])
    said("他们自己用军事采购估计，州一级是 1.43，地区一级是 1.85", *F["ns_143"])
    assert "state and region" in note("ns_143")
    said("按他们的讲稿，Barro 与 Redlick 用战争估计，政府购买乘数是 0.6—0.7", *F["ns_barro"])
    assert "wars" in note("ns_barro") and "SVAR" in note("ns_bp")
    bp = F["ns_bp"]
    said("布兰查德（Olivier Blanchard，1948 年生）与 Perotti 用结构向量自回归，产出的反应 15 个季度后最大，乘数为 1.3，标准误很大",
         *told("ch57_labor", "布兰查德（Olivier Blanchard，1948 年生）"), bp[1], bp[0])
    has("ns_bpse", "Very large standard errors")
    has("ns_notsame", "not the same as aggregate multiplier"), has("ns_finance", "financed federally")
    has("ns_spill", "Spillovers"), has("ns_mp", "doesn’t respond in cross-section"), has("ns_relative", "Perhaps relative multiplier")
    has("ns_relative", "powerful statistic")
    say("可他们认为，要区分相互竞争的模型，相对的乘数也许是很有力的统计量")


def compare_box(F, Y, Q):
    say("\\begin{compare}{微观识别与宏观识别}{最低工资（Card 与 Krueger）}{货币紧缩（Romer 与 Romer 1989）}")
    said("\\begin{compare}{微观识别与宏观识别}{最低工资（Card 与 Krueger）}{货币紧缩（Romer 与 Romer 1989）}", Y["rr_dates"])
    say("\\cmprow{变动从哪里来}{新泽西州提高最低工资\\cite{nobel2021adv}}{美联储为降低通胀而有意紧缩\\cite{romer1989}}",
        "\\cmprow{对照}{宾夕法尼亚东部，最低工资没有变\\cite{nobel2021adv}}{按失业率与工业生产自身的历史作的预测\\cite{romer1989}}")
    has("rr_unemp", "univariate forecasting regression"), has("rr_history", "past history of the series")
    said("\\cmprow{样本}{410 家快餐店\\cite{nobel2021adv}}{二战以后的六个日期\\cite{romer1989}}", F["n21_410"][0])
    say("\\cmprow{最大的疑问}{能否推广到别的人群与情境\\cite{nobel2021adv}}{挑日期的偏差，以及与石油冲击等别的冲击相关"
        "\\cite{romer1989,ns2018}}")
    has("ns_oil", "high correlation with oil shocks")
    say("\\cmpsum{一边样本多、对照清楚，却难推到整个经济；一边回答的正是总量的问题，样本却只有几个（本书的概括）。}")


def case_box(F, Y, Q):
    said("\\begin{case}{以色列与巴西 · 1985—1994 · 稳定计划能当实验吗}", 1985, 1994)
    say("\\chref{ch:hyperinflation}讲过几个稳定计划（本书的概括）")
    isr = "核心是大砍预算，目标是让赤字比 1984/85 财年少 15 亿美元"
    said("以色列 1985 年 7 月初开始的计划，" + isr, *told("ch52_hyperinflation", "1985 年 7 月初开始的"),
         *told("ch52_hyperinflation", isr))
    told("ch52_hyperinflation", "汇率冻结以工资冻结为条件，经济中大部分价格也被冻结")
    say("汇率冻结以工资冻结为条件，经济中大部分价格也被冻结")
    m = told("ch52_hyperinflation", "月通胀 1985 年 8—12 月 2.7\\%，1986 年 1—4 月 1.3\\%")
    said("月通胀 1985 年 8—12 月降到 2.7\\%，1986 年 1—4 月只有 1.3\\%", *m)
    said("巴西 1986 年 2 月底推出克鲁扎多计划", *told("ch52_hyperinflation", "巴西 1986 年 2 月底推出克鲁扎多计划"))
    told("ch52_hyperinflation", "物价暂时冻结")
    say("物价暂时冻结")
    for w in ("爬行钉住的汇率停了，财政政策基本没变", "经过一段不稳的通胀，最后陷进恶性通胀",
              "指数化的办法立即推出，等它年中全面运转，再发行新货币雷亚尔"):
        told("ch52_hyperinflation", w)
        say(w)
    told("ch52_hyperinflation", "克鲁扎多计划失败以后")
    say("计划失败以后，巴西经过一段不稳的通胀")
    real = "1994 年 2 月 28 日，当局宣布了后来所称的雷亚尔计划"
    said(real, *told("ch52_hyperinflation", real))
    fall = "月通胀从 1994 年 6 月的 47\\% 降到八个月以后的略高于 1\\%"
    said(fall, *told("ch52_hyperinflation", fall))
    say("这些计划都是一揽子方案，财政、汇率、工资与物价同时变（本书的解读）")
    kl = "削减赤字对短期乃至中期压低通胀是必要的，却不充分"
    told("ch52_hyperinflation", "Kiguel 与 Liviatan 自己说，经验证据表明，" + kl)
    say("\\chref{ch:hyperinflation}的争论里，Kiguel 与 Liviatan 说，" + kl)
    said("萨金特 1983 年的《四次大通胀的结束》，分析的也是欧洲历史上的几次恶性通胀", F["adv_four"][0])
    has("adv_four", "The Ends of Four Big Inflations", "historical hyperinflations in Europe")
    say("几次实验，许多成分同时变，这样的证据只能缩小争论，难以了结争论（本书的解读）")


def forecast(F, Y, Q):
    kp = ("基德兰德（Finn E. Kydland，1943 年生）", "普雷斯科特（Edward C. Prescott，1940—2022）")
    said(f"\\chref{{ch:rbc}}讲过，{kp[0]}与{kp[1]}用校准定参数", *told("ch53_rbc", kp[0]), *told("ch53_rbc", kp[1]))
    for w in ("科学院说，校准显然是一种简单的估计，只是它用的是微观数据与长期的宏观数据", "模型对答案已知的问题，也应当给出大致正确的答案"):
        told("ch53_rbc", w)
        say(w)
    cal = "的分别在于用哪部分数据定参数，又留哪部分数据检验模型（本书的概括）"
    told("ch53_rbc", "两者" + cal)
    say("校准与估计" + cal)
    said("Sims 说，Christiano、Eichenbaum 与 Evans 2005 年建成一个完整的动态随机一般均衡模型", F["sl_cee"][0])
    has("sl_cee", "complete dynamic, stochastic general equilibrium model"), has("sl_reproduce", "reproduce the pattern of responses")
    has("sl_sw", "formal Bayesian inference"), has("sl_delivered", "finally delivered on Haavelmo’s project")
    has("sl_tight", "too tightly parameterized")
    s37 = F["sl_37"]
    said("Smets 与 Wouters 2007 年的美国模型用 7 个变量，有 37 个自由参数", Y["sl_37"], s37[0], s37[1])
    assert "Smets and Wouters US model (2007)" in note("sl_37")
    has("sl_bvar", "by a substantial margin"), has("sl_crash", "was not predicted")
    has("sl_notexist", "not the existence of the errors, or even their size"), has("sl_never", "should almost never occur")
    say("他说，问题不在有误差，也不在误差的大小，而在误差大到模型认为几乎不会发生")
    mr = "Meese 与 Rogoff 1983 年比较了各种汇率模型的样本外预测"
    said("\\chref{ch:floating}讲过，" + mr, *told("ch46_floating", mr))
    told("ch46_floating", "样本外，是说用预测时手头已有的数据估计模型，再拿后来的实际汇率检验")
    w = "时间序列模型与向量自回归也没有更好，远期汇率的预测也不比随机游走强"
    told("ch46_floating", w)
    say("即用估计时没有用过的数据检验预测。" + w)
    sep = "FOMC 的与会者每季度写下自己对经济与利率的预测，汇总成《经济预测摘要》（本书的解读）"
    told("ch74_inflation21", sep)
    say("\\chref{ch:inflation21}讲过，" + sep + "。")
    said("Reifschneider 与 Tulip 2017 年在美联储的讨论稿里，用历史的预测误差衡量不确定性", F["rt_date"][1])
    told("ch46_floating", "均方根误差是预测误差平方的平均再开方")
    say("\\textbf{均方根误差}（root mean squared error）是预测误差平方的平均再开方（本书的解读）")
    said("他们说，摘要报告的是过去 20 年里一组主要的公私预测者实时预测的均方根误差", F["rt_20"][0])
    has("rt_20", "the SEP reports", "real-time forecasts")
    c = F["rt_cpi"]
    said("按他们的计算，4 个季度以上的期限，消费物价通胀的均方根误差稳定在约 1 个百分点", c[1], c[0])
    assert "CPI" in note("rt_cpi")
    said("实际 GDP 约 2 个百分点", F["rt_gdp"][0])
    said("失业率与 3 个月国库券利率的预测，期限越长越不准，均方根误差最后到 2 与 2.75 个百分点", F["rt_bill"][0], *F["rt_ur"])
    has("rt_bill", "deteriorates steadily"), has("rt_ur", "respectively")
    r5 = F["rt_5"]
    said("他们举例说，设预测的失业率几年里都在 5\\% 附近，通胀是 2\\%", r5[0], r5[1])
    said("按过去误差的大小，失业率升到 7\\% 或者降到 3\\%，都不该意外", *F["rt_7or3"])
    assert F["rt_7or3"] == [r5[0] + F["rt_ur"][0], r5[0] - F["rt_ur"][0]]          # 5 plus or minus 2
    has("rt_little", "explain little if any of the variation")
    say("更长期的预测，几乎解释不了历史数据的变动")


def practice(F, Y, Q):
    say("读到一项宏观证据，可以问四个问题（本书的概括）",
        "变动从哪里来，是不是对经济状况的反应？对照是什么？样本有几个？结果能推到别的时间与地方吗？")
    tax = "为削减继承下来的赤字而加税，对产出的作用看来比为长期原因而加税小得多"
    told("ch68_multipliers", tax)
    say("第一问，可以用\\chref{ch:multipliers}的税收（本书的设定）。\\chref{ch:multipliers}讲过，" + tax + "。")
    dm = "两场争论都只能拿同一段历史作证"
    told("ch79_demography", dm)
    say("第二问与第三问，可以用\\chref{ch:demography}的争论（本书的设定）。\\chref{ch:demography}讲过，" + dm + "。")
    rx = "回归线在样本期里很好用，政策一变就失效了"
    told("ch48_ratex", rx)
    say("\\chref{ch:ratex}讲过，" + rx + "。")
    told("ch53_rbc", "据 Rebelo 的综述，Galí 1999 年用结构向量自回归检验这一点")
    hours = "正的技术冲击以后，工时在短期内反而下降"
    told("ch53_rbc", "他发现，" + hours)
    say("\\chref{ch:rbc}讲过，据 Rebelo 的综述，Galí 用结构向量自回归发现，" + hours + "。")
    gali = "科学院说，这类方法的结果对设定的细节敏感，却也让人怀疑基德兰德与普雷斯科特原来的发现能否推广"
    told("ch53_rbc", gali)
    say(gali)


def debate(F, Y, Q):
    # 1. monetary surprises
    said("Romer 与 Romer 1989 年说，他们定义极窄的货币冲击，能解释战后去趋势失业率变动的五分之一以上", Y["rr_fifth"])
    has("rr_fifth", "more than a fifth of the variation in detrended")
    has("rr_small", "almost surely captures only a small fraction"), has("rr_primary", "strongly suggest", "a primary source")
    say("一方说，货币冲击的分量不小（本书的概括）", "所以结果强烈地表明，需求扰动是战后波动的主要来源之一")
    has("sl_erratic", "are not the main source of cyclical variation")
    assert "conclusion" in note("sl_erratic")
    say("另一方说，它不是波动的主要来源（本书的概括）", "Sims 在演讲末尾总结说，货币政策的忽松忽紧不是周期波动的主要来源")
    f = F["ra_ffr"]
    said("Ramey 2016 年说，若把联邦基金利率的新息当作货币冲击，它最多解释产出方差的 8\\% 与工时方差的 18\\%", Y["ra_ffr"], f[0], f[1])
    has("ra_ffr", "If we associate the innovations", "up to 8%")
    said("她的样本是 1954—2005 年", *F["ra_sample"])
    assert "Table 13" in note("ra_sample") and "Table 13" in note("ra_ffr")
    has("ns_fewpts", "Few data points"), has("ns_oil", "high correlation with oil shocks")
    hp = re.search(r"Hoover-Perez (\d\d) point out", quotes()["ns_oil"])                # 'Hoover-Perez 94'
    said("按 Nakamura 与 Steinsson 的讲稿，Romer 与 Romer 1989 年的日期只有几个", Y["rr_name"])
    said("Hoover 与 Perez 1994 年还指出，这些日期与石油冲击高度相关", 1900 + int(hp.group(1)))
    say("两方量的东西不同，一边是失业率的变动，一边是预测误差的方差（本书的解读）")
    said("两方各有回应。Romer 与 Romer 2004 年已经说，用不合适的测度，可能掩盖本来存在的关系", Y["r4_obscure"])
    assert Y["r4_obscure"] < Y["sl_erratic"] < Y["ra_ffr"]                       # before Sims's and Ramey's claims
    has("r4_obscure", "may obscure a relationship"), has("r4_stronger", "substantially stronger and quicker")
    said("他们 1989 年也已经承认，事后凭判断挑冲击，可能有不自觉的偏差", Y["rr_bias"])
    has("rr_bias", "may be an unconscious bias")
    said("Sims 在同一次演讲里也说，他 1986 年估出的脉冲响应看来合理，这本身就是识别策略的一部分", F["sl_1986"][0])
    has("sl_reasonable", "part of the identification strategy")
    has("ra_best", "the best evidence still remains the historical case studies", "Friedman and Schwarz")
    has("ra_best", "I would argue")
    say("Ramey 在同一章里也说，货币冲击的产出作用，她认为最好的证据仍是弗里德曼与施瓦茨那样的历史案例，"
        "以及用不含最近几十年的样本估计的时间序列模型")
    has("ra_scope", "exclude recent decades"), has("ra_rare", "true monetary policy shocks are now rare")
    has("ra_goodnews", "bad news for econometric identification", "good news for economic policy")
    has("ra_nolonger", "it is likely that monetary shocks are no longer an important source")
    say("她的结论是，货币政策可以有大作用，但货币冲击很可能已不是宏观不稳定的重要来源")
    # 2. the Lucas critique
    lu = "卢卡斯（Robert E. Lucas Jr.，1937—2023）"
    told("ch48_ratex", "原则上提供不了政策变化实际后果的任何有用信息")
    told("ch48_ratex", "1976 年，卢卡斯发表《计量经济学的政策评价：一个批判》")
    said(f"\\chref{{ch:ratex}}讲过，{lu}1976 年要论证，用当时的计量模型做的模拟，原则上提供不了政策变化实际后果的任何有用信息",
         *told("ch48_ratex", lu), 1976)
    rule = "他的结论是，能拿来作科学的定量政策评价的，只有不同政策规则的后果之间的比较"
    told("ch48_ratex", rule)
    say(rule)
    useless = F["sl_useless"]
    say("一方说，用当时的办法不能（本书的概括）", "另一方说能（本书的概括）")
    has("sl_useless", "at best useless")
    said("按 Sims 的转述，理性预期一派讲的故事是，决策者用计量模型按政策变量的路径推算经济，至多无用，最坏可能就是 1970 年代美国通胀的来源",
         useless[0])
    has("sl_useless", "at best useless and at worst might have been the source")
    has("sl_shutdown", "widely believed", "nearly complete shutdown"), has("sl_nosupport", "no empirical support")
    said("他说，1970 年代菲利普斯曲线的负相关确实消失了，但很快就反映在凯恩斯主义的政策模型里", F["sl_disappear"][0])
    has("sl_reflected", "quickly was reflected"), has("sl_notclimb", "not a deliberate attempt to climb")
    has("sl_random", "realizations of random variables")
    lucas_early = "计量的菲利普斯曲线大致预测了当时这场通胀的初期，却预测不了这场通胀引起的曲线的"
    told("ch48_ratex", lucas_early)
    said("两方各有回应。\\chref{ch:ratex}讲过，卢卡斯 1976 年已经说，" + lucas_early + "不利移动", 1976)
    assert 1976 < Y["sl_useless"]
    has("pr_sargent", "structural macroeconometrics"), has("pr_adjust", "adjust their expectations concurrently")
    say("萨金特一方也找到了用数据的办法（本书的概括）", "按科学院的新闻稿，萨金特说明了怎样用结构宏观计量分析政策的永久改变")
    has("sl_valuable", "modeling policy behavior was valuable"), has("sl_destructive", "more destructive than constructive")
    has("sl_controv", "no doubt still somewhat controversial")
    say("Sims 在同一次演讲里也说，这一派强调为政策行为建模，是有价值的",
        "可他认为，理性预期的批判对政策建模的影响，几十年里破坏多于建设",
        "他也承认，说那个故事没有经验上的支持，无疑仍有些争议")


def sources_box(F, Y, Q):
    said("Romer 与 Romer 1989 年的论文，本书用的是 Christina Romer 网页上的扫描本", Y["rr_name"])
    say("它的文字层把词连在一起，引文按印刷的写法录入，去掉空格与连字符以后在所在页找到")
    said("Nakamura 与 Steinsson 2018 年在《经济展望杂志》上的论文，本书没有取得，用的是他们同年 2 月的讲稿", F["ns_date"][0],
         month("ns_date", "February"))
    said("Sims 1972、1980、1986 与 1989 年的论文，Mehra 与托宾的文章，Haavelmo、丁伯根与凯恩斯的原作，本书都没有读",
         F["sl_1972"][0], F["sl_1980"][0], F["sl_1986"][0], F["sl_1989"][0])
    say("对它们的介绍与 Fischer Black 的看法，都据 Sims 的演讲")
    said("Kareken 与 Solow 的论点据 Romer 与 Romer 1989 年的论文", Y["rr_kareken"])
    assert "Kareken and Solow" in note("rr_kareken")
    said("Card 与 Krueger 的两项研究与 Neumark 和 Wascher 的批评，据 2021 年诺奖的科学背景", F["n21_title"][0])
    has("sl_mehraref", "Mehra, Y. P. (1978)")
    say("Sims 的参考文献把 Mehra 列作 Y. P. Mehra")
    said("Cochrane 1994 年的话据 Ramey 的综述", F["ra_cochrane"][0])
    said("失业率的年平均据《总统经济报告》2000 年版的表 B-33；1947 年有两行，本书用 16 岁及以上的那一行", 2000, 33, 1947, 16)
    say("《经济预测摘要》用的是美联储网站的无障碍版网页")


def legacy(F, Y, Q):
    say("\\textbf{开头的问题。}" + GUIDE)
    has("ra_none", "none of the popular candidates could account for the bulk")
    said("Cochrane 1994 年发现，流行的候选冲击，没有一个能解释经济波动的大部分", F["ra_cochrane"][0])
    has("ra_cochrane", "we will forever remain ignorant of the fundamental causes")
    say("他提出，我们也许永远不知道波动的根本原因")
    said("Ramey 2016 年再问这个问题，她的回答是否", Y["ra_no"])
    has("ra_no", "I would argue “no.”"), has("ra_far", "far to go, substantial progress", "since Cochrane")
    say("她说，虽然还有很长的路，自 Cochrane 以来的进步已经不小")
    s = F["ra_6379"]
    assert word("ra_seven", "three") == 3
    has("ra_seven", "three fiscal shocks", "three technology shocks", "federal funds rate")
    said("按她的分解，三种财政冲击、三种技术冲击与联邦基金利率的冲击，合起来解释产出与工时方差的 63\\%—79\\%", s[0], s[1])
    said("期限是 4—20 个季度", s[2], s[3])
    has("ra_more", "much more work should be done")
    # the Summary of Economic Projections of 9 December 2026
    d = F["sep_date"]
    weekday(d, month("sep_date", "December"), 2)                                       # a Wednesday
    said("2026 年 12 月 9 日是星期三（本书的核对）", d[1], month("sep_date", "December"), d[0])
    ur, err, band = F["sep_ur"], F["sep_err"], F["sep_band"]
    cols = {2026: 0, 2027: 1, 2028: 2, 2029: 3}                                          # then the longer run
    said("这天美联储的《经济预测摘要》里，2029 年失业率的中位预测是 4.2\\%", 2029, ur[cols[2029]])
    r = F["sep_rmse"]
    said("按 2006—2025 年预测的均方根误差，误差是正负 2.0 个百分点", r[0], r[1], err[4 + cols[2029]])
    assert "Table 2" in note("sep_err")
    said("按摘要的说明，在一定的假定下，实际结果落在这样的区间里的概率约是 70\\%", F["sep_70"][0])
    has("sep_70", "under certain assumptions", "about a 70 percent probability")
    up, lo = band[1:5], band[10:14]
    assert band[0] == band[9] == F["sep_70"][0] and band[5:9] == ur[:4]
    assert all(abs(up[k] - lo[k] - 2 * err[4 + k]) < 0.051 for k in range(4))          # the band is the median +- RMSE
    said("2029 年的区间从 2.2\\% 到 6.2\\%", 2029, lo[cols[2029]], up[cols[2029]])
    assert abs(ur[3] - err[7] - lo[3]) < 1e-9 and abs(ur[3] + err[7] - up[3]) < 1e-9
    assert err[7] == F["rt_ur"][0]
    said("误差与 Reifschneider 和 Tulip 算的失业率的 2 个百分点一样（本书的核对）", F["rt_ur"][0])
    g = F["sep_gdp"]
    said("2027 年实际 GDP 增长的中位预测是 2.5\\%，误差是正负 1.8 个百分点", 2027, g[cols[2027]], err[cols[2027]])
    has("sep_differ", "may differ from those that prevailed")
    said("不过按摘要的说明，眼下的情况可能与过去 20 年的平均情况不同", F["sep_differ"][0])
    # the weather
    has("ns_rain", "prayed to the rain gods"), has("ns_weather", "watch the weather channel")
    has("ns_ideol", "highly ideological"), has("ns_future", "Future (hopefully)")
    say("他们说，今天宏观的政策讨论很意识形态化，因为证据不够有说服力")
    has("sl_gaps", "major gaps"), has("sl_remains", "Much remains to be done.")


def takeaways(F, Y, Q):
    say("\\item 政策随经济的状况而变。央行逆风而行时，产出对利率的回归低估加息的作用，甚至看不出关系（本书的推导）。")
    said("\\item Sims 1980 年用向量自回归发现，货币存量的变化大部分能用过去的利率预测", F["sl_1980"][0])
    said("\\item Romer 与 Romer 1989 年按美联储当时的记录找出六次有意的紧缩，此后工业生产平均最终下降 12\\%", Y["rr_dates"],
         F["rr_12"][0])
    say("他们承认事后挑日期可能有不自觉的偏差")
    say("\\item 变动近乎随机的自然实验，内部有效性强，却未必能推广；宏观里令人信服的自然实验很少，地区乘数也不等于总量乘数。")
    band = F["sep_band"]
    said("按美联储的预测误差，2029 年失业率约 70\\% 的区间是 2.2\\% 到 6.2\\%", 2029, F["sep_70"][0], band[13], band[4])


def selfcheck(F, Y, Q):
    said("\\item 按式~\\eqref{eq:evidence-ols}，央行不对$u$作反应（$a=0$）时，斜率是多少？", 0)
    said("\\item 按\\exref{ex:evidence-ols}，$a=1$时为什么回归看不出关系？", A)
    said("\\item 按式~\\eqref{eq:evidence-ols}，取$b=0.5$，$\\sigma_u=1$，$\\sigma_e=2$，$a=1$，斜率是多少？", B, 1, 2, 1)
    said("\\item Romer 与 Romer 1989 年为什么只看紧缩，不看扩张？", Y["rr_negonly"])
    said("\\item 按 2026 年 12 月的《经济预测摘要》，2029 年失业率的中位预测加减均方根误差，区间是多少？", 2026, 12, 2029)


def answers(F, Y, Q):
    e = example()
    say("\\item $-b$，回归得到真实的作用（本书的推导）。")
    assert e["s0"] == -B
    said("\\item 央行的反应恰好抵消了加息的作用，偏差$0.5$与$-b=-0.5$相加为零（本书的计算）", e["s1"] + B, B)
    said("\\item $-0.5+1/(1+4)=-0.3$（本书的计算）", B, 1, 1, 4, e["self3"])
    say("\\item 战后转向扩张，几乎总是为了止住产出的下降，与产出的走向分不开\\cite{romer1989}。")
    ur, err = F["sep_ur"], F["sep_err"]
    said("\\item $4.2\\pm2.0$，即 2.2\\% 到 6.2\\%（本书的计算）", ur[3], err[7], ur[3] - err[7], ur[3] + err[7])


def ending(F, Y, Q):
    say("本章的每一种方法，都默认数据本身是对的（本书的解读）。可数据也是人编的，有时还为政治服务（本书的解读）。")


# clauses the text keeps from its sources, with the rows that quote them (row, words)
CLAUSES = (("sl_tinbergen", "probably"), ("rr_kareken", "might be no discernible"), ("ra_nocorr", "might observe"),
           ("sl_modest", "only a modest fraction"), ("sl_systematic", "in part systematic"), ("ra_foresight", "may invalidate"),
           ("ns_minimal", "In our view"), ("rr_bias", "may be an unconscious bias"), ("rr_misclass", "could cause"),
           ("rr_small", "almost surely"), ("rr_primary", "strongly suggest"), ("rr_primary", "a primary source"),
           ("r4_under", "may cause"), ("r4_obscure", "may obscure"), ("rr_25", "roughly"), ("r4_five", "roughly"),
           ("n21_macro", "arguably"), ("ns_relative", "Perhaps"), ("ra_ffr", "If we associate"), ("ra_ffr", "up to"),
           ("ra_nolonger", "it is likely"), ("ra_cochrane", "forever remain ignorant"), ("ra_more", "much more work"),
           ("sl_controv", "no doubt still somewhat controversial"), ("sep_70", "under certain assumptions"),
           ("sep_70", "about a 70 percent"), ("rt_cpi", "roughly"), ("rt_gdp", "about"), ("pr_lag", "usually"),
           ("rr_unemp", "typically"), ("sl_useless", "might have been"), ("ra_innoc", "not as innocuous as they might seem"),
           ("sl_44", "about 44"), ("sl_1965", "approximately"), ("sl_1950", "around 1950"), ("rt_little", "little if any"),
           ("pr_twoway", "usually"), ("sl_tobin", "could arise"), ("sep_differ", "may differ"), ("ra_best", "I would argue"),
           ("r4_lag", "in some specifications"), ("sl_incorrect", "a major source"), ("rr_six", "to attempt to induce"))


def clauses(F, Y, Q):
    for rid, words in CLAUSES:
        has(rid, words)
    say("大概是第一个用统计方法估计的多方程经济时间序列模型", "货币与产出之间可能看不出关系，尽管货币有很大的实际作用",
        "看不到 GDP 与政府支出的相关，可能是两者没有关系", "却只占产出总波动的一小部分", "货币政策若部分是有规律、可预测的",
        "决策者若有前瞻，或者掌握更好的信息，假定就可能不成立", "在他们看来却是很强的假定", "研究者可能有不自觉的偏差",
        "他们的测度几乎肯定只抓到需求波动的一小部分", "可能让研究者低估加息的负作用", "可能掩盖本来存在的关系",
        "可以说尤其难找到完全令人信服的工具变量", "相对的乘数也许是很有力的统计量", "若把联邦基金利率的新息当作货币冲击，它最多解释",
        "但货币冲击很可能已不是宏观不稳定的重要来源", "他提出，我们也许永远不知道波动的根本原因", "还要做多得多的工作",
        "说那个故事没有经验上的支持，无疑仍有些争议", "在一定的假定下，实际结果落在这样的区间里的概率约是", "失业率两年后通常比预测高",
        "最坏可能就是 1970 年代美国通胀的来源", "通胀通常一两年后才下降", "更长期的预测，几乎解释不了历史数据的变动",
        "因果往往是双向的", "模型里也可能出现高相关与先后次序", "眼下的情况可能与过去 20 年的平均情况不同", "她认为最好的证据仍是",
        "有的设定里 6 个月内就开始下降", "这样的偏差可能让人把冲击归错类", "是波动的主要来源之一", "试图引发衰退")


# the numbers the text writes in Chinese words: (before, words, after) with the value, kept apart from said()'s phrases
CN = {"一": 1, "两": 2, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}


def cn_value(w: str) -> float | list[float]:
    """'五分之一' -> 0.2, '两年半' -> 2.5, '一两' -> [1, 2], '六' -> 6."""
    if "分之" in w:
        den, nom = w.split("分之")
        return CN[nom] / CN[den]
    if w.endswith("年半"):
        return CN[w[0]] + 0.5
    if len(w) == 2:
        return [CN[w[0]], CN[w[1]]]
    return CN[w]


def wordnums(F, Y, Q):
    e = example()
    has("rr_fifth", "more than a fifth"), has("rr_25", "two and one half")
    for before, w, after, v in (("只有真实作用的", "五分之一", "（本书的计算）", e["s2"] / -B),
                                ("的真实作用$-0.5$的", "十分之四", "（本书的计算）", e["s3"] / -B),
                                ("通胀通常", "一两", "年后才下降", F["pr_lag"]),
                                ("美联储有", "六", "次为降低通胀", word("rr_six", "six")),
                                ("", "六", "个日期是", len(F["rr_dates"])),
                                ("二战以后的", "六", "个日期", len(F["rr_dates"])),
                                ("失业率变动的", "五分之一", "以上", 1 / 5),
                                ("", "三", "年里低得最多的时候", word("rr_14", "three")),
                                ("约", "两", "年后到最低", F["r4_five"][1]),
                                ("约", "两年半", "以后", 2.5),
                                ("失业率", "两", "年后通常比预测高", F["rr_unemp"][0]),
                                ("分解，", "三", "种财政冲击、", F["ra_seven"][0]),
                                ("、", "三", "种技术冲击", F["ra_seven"][1])):
        say(before + w + after)
        got = cn_value(w)
        assert got == v or (isinstance(v, float) and abs(got - v) < 1e-12), (w, got, v)


# the hedges of the sources, kept in every sentence of the text that carries the anchor: (row, English, Chinese, anchor)
HEDGES = (("n21_macro", "arguably", "可以说", "尤其难找到"), ("r4_ppi", "due partly to", "部分是因为", "用了这个指数"),
          ("sl_asset", "would tend to", "往往", "运转顺畅的市场"), ("n21_notsig", "not statistically significant", "不显著", "行政数据重做"),
          ("ns_relative", "Perhaps", "也许", "相对的乘数"),
          ("ra_nolonger", "it is likely", "很可能", "宏观不稳定的重要来源"),
          ("ra_cochrane", "forever remain ignorant", "也许", "永远不知道波动的根本原因"),
          ("sl_controv", "no doubt", "无疑", "仍有些争议"), ("sl_tinbergen", "probably", "大概", "第一个用统计方法估计的多方程"),
          ("rr_kareken", "might be", "可能", "货币与产出之间"), ("ra_nocorr", "might observe", "可能", "看不到 GDP 与政府支出的相关"),
          ("rr_bias", "may be", "可能", "不自觉的偏差"), ("rr_small", "almost surely", "几乎肯定", "需求波动的一小部分"),
          ("rr_primary", "strongly suggest", "强烈地表明", "战后波动的主要来源之一"),
          ("r4_under", "may cause", "可能", "低估加息的负作用"), ("r4_obscure", "may obscure", "可能", "掩盖本来存在的关系"),
          ("ns_minimal", "In our view", "在他们看来", "很强的假定"), ("ra_foresight", "may invalidate", "可能", "掌握更好的信息"),
          ("ra_ffr", "up to", "最多", "产出方差的"), ("ra_ffr", "If we associate", "若把", "联邦基金利率的新息"),
          ("sep_70", "about a 70 percent", "约是", "落在这样的区间里的概率"),
          ("sep_70", "under certain assumptions", "在一定的假定下", "落在这样的区间里"),
          ("pr_lag", "usually", "通常", "年后才下降"), ("rr_unemp", "typically", "通常", "比预测高"),
          ("sl_useless", "might have been", "可能", "美国通胀的来源"),
          ("ra_innoc", "not as innocuous as they might seem", "不像乍看那样无害", "按时间先后排序的假定"),
          ("sl_modest", "only a modest fraction", "一小部分", "产出总波动"),
          ("rt_little", "little if any", "几乎", "解释不了历史数据的变动"),
          ("ra_more", "much more work", "多得多的工作", "检验识别假定是否可信"), ("rr_25", "roughly", "约", "两年半以后"),
          ("rt_cpi", "roughly", "约", "消费物价通胀的均方根误差稳定在"), ("sl_44", "about", "约", "可用的数据只有"),
          ("sl_1965", "approximately", "约", "个方程\\cite{sims2011}"), ("sl_1950", "around", "约", "年以来，人们对货币政策"),
          ("pr_twoway", "usually", "往往", "是双向的"), ("sl_tobin", "could arise", "可能", "高相关与先后次序"),
          ("rr_misclass", "could cause", "可能", "把冲击归错类"), ("sep_differ", "may differ", "可能", "过去 20 年的平均情况"),
          ("ra_best", "I would argue", "她认为", "最好的证据仍是"), ("sl_incorrect", "a major source", "之一", "稳住货币增长"),
          ("rr_six", "to attempt to induce", "试图", "引发衰退"), ("r4_lag", "in some specifications", "有的设定里", "个月内就开始下降"))


# words of the sources the text keeps (a sentence with the anchor keeps the Chinese words): negations, signs, terms
KEPT = (("ns_obviously", "Obviously not", "显然不是", "实际上这次降息"), ("r4_under3", "after four years", "四年后", "别的价格序列"),
        ("n21_notsig", "positive estimate", "为正", "行政数据重做"), ("sl_notstrong", "not strong support", "并不有力", "因果解释"),
        ("sl_mehraref", "Mehra, Y. P.", "Y. P. Mehra", "Sims 的参考文献"),
        ("r4_ppi", "PPI for finished goods", "最终产品的生产者价格指数", "这里的物价是"))


def hedges(F, Y, Q):
    sentences = re.split(r"(?<=[。？！])|\n", tex_text())
    has("n21_notsig", "a positive estimate on an indicator for New Jersey")
    for rid, en, zh, anchor in HEDGES + KEPT:
        has(rid, en)
        hits = [s for s in sentences if anchor in s]
        assert hits, (rid, anchor)
        for s in hits:
            assert zh in s, (rid, zh, s)
    print(f"ok {len(HEDGES)} hedges and {len(KEPT)} other words of the sources kept")


def headings(F, Y, Q):
    for s in ("当时的世界", "相关不是因果", "向量自回归", "叙事识别", "自然实验与地区比较", "校准、估计与预测", "练习：评估一项宏观证据",
              "争论", "今天还剩什么"):
        say(f"\\section{{{s}}}")
    say("\\subsubsection{货币政策的意外是不是波动的主要来源}", "\\subsubsection{卢卡斯批判以后，历史数据还能不能评估政策}")


# ---------------------------------------------------------------------------------------------------
# 5. The figures (figsrc/fig_ch80.py imports these)
@lru_cache(maxsize=None)
def sim_panel() -> dict:
    """fig:ev_sim: 400 draws of ex:evidence-ols (b = 0.5, a = 1, sigma_u = sigma_e = 1); (a) y on i, (b) y on e, each
    with its regression line (scipy.stats.linregress)."""
    d = draws(N_SIM, SEED)
    ri, re_ = linregress(d["i"], d["y"]), linregress(d["e"], d["y"])
    return {**d, "slope_i": float(ri.slope), "icept_i": float(ri.intercept), "slope_e": float(re_.slope),
            "icept_e": float(re_.intercept), "b": B}


DATES = (("rr_dates", 0, "October"), ("rr_dates", 1, "September"), ("rr_dates", 2, "December"), ("rr_dates", 3, "April"),
         ("rr_dates", 4, "August"), ("rr_dates", 5, "October"))


def romer_panel() -> dict:
    """fig:ev_romer: the annual unemployment rate (%), 1947-1999, and Romer and Romer's six dates as fractions of years
    (October 1947 is 1947 + 9.5/12, the middle of the month)."""
    s = unemp()
    F = facts()
    dates = [F[rid][k] + (month(rid, name) - 0.5) / 12 for rid, k, name in DATES]
    return {"years": s.index.to_numpy(), "rate": s.to_numpy(), "dates": dates}


def figures_data() -> None:
    a = sim_panel()
    assert len(a["y"]) == N_SIM and abs(a["slope_i"]) < 0.1 and abs(a["slope_e"] + B) < 0.1
    assert max(abs(a["i"]).max(), abs(a["e"]).max(), abs(a["y"]).max()) < 5.0          # the axes of the figure hold them
    b = romer_panel()
    assert len(b["years"]) == 53 and b["rate"].max() < 10 and b["rate"].min() > 2.5
    assert all(1947 < x < 1980 for x in b["dates"]) and np.all(np.diff(b["dates"]) > 0)
    assert round(b["rate"][1982 - 1947], 1) == 9.7 == b["rate"].max()
    print(f"ok the data of the figures: {N_SIM} draws (slopes {a['slope_i']:.3f} on i and {a['slope_e']:.3f} on e); "
          f"{len(b['years'])} years of unemployment, six dates")


# ---------------------------------------------------------------------------------------------------
# 6. The book
# what other chapters tell: (words of this chapter, chapter where it is told, words there)
EVENTS = [(GUIDE, "ch79_demography", GUIDE),
          ("萨金特（Thomas J. Sargent，1943 年生）", "ch48_ratex", "萨金特（Thomas J. Sargent，1943 年生）"),
          ("1936 年 9 月的牛津会议上，丁伯根（Jan Tinbergen，1903—1994）介绍了他用约 12 个方程描述一战以后美国经济周期的尝试",
           "ch38_phillips", "1936 年 9 月的牛津会议上，丁伯根（Jan Tinbergen，1903—1994）介绍了他用约 12 个方程描述一战以后美国经济周期的尝试"),
          ("凯恩斯（John Maynard Keynes，1883—1946）", "ch32_generaltheory", "凯恩斯（John Maynard Keynes，1883—1946）"),
          ("弗里德曼（Milton Friedman，1912—2006）与施瓦茨（Anna J. Schwartz，1915—2012）", "ch28_depressionus",
           "弗里德曼（Milton Friedman，1912—2006）与施瓦茨（Anna J. Schwartz，1915—2012）"),
          ("他们的办法是找货币政策出于别的原因变动的时候，看产出与物价是否跟着变", "ch28_depressionus",
           "他们的办法是找货币政策出于别的原因变动的时候，看产出与物价是否跟着变"),
          ("托宾（James Tobin，1918—2002）", "ch39_consumption", "托宾（James Tobin，1918—2002）"),
          ("估计以前要先问能不能识别，即数据能不能把一个方程与其他方程的组合区分开", "ch38_phillips",
           "估计以前要先问能不能识别，即数据能不能把一个方程与其他方程的组合区分开"),
          ("Sims 用\\chref{ch:multipliers}讲过的向量自回归研究暂时的改变", "ch68_multipliers",
           "\\textbf{向量自回归}（vector autoregression）是另一条路"),
          ("后来叫结构向量自回归\\cite{sims2011}。\\chref{ch:rbc}讲过它的做法", "ch53_rbc",
           "这种方法把产出、劳动生产率等几个序列放进一组联立的自回归，再用一条假定把冲击分开"),
          ("加税 GDP 的 1\\%，以后三年产出下降近 3\\%", "ch68_multipliers", "加税 GDP 的 1\\%，以后三年产出下降近 3\\%"),
          ("美联储制定货币政策的联邦公开市场委员会（FOMC）", "ch74_inflation21", "美联储制定货币政策的联邦公开市场委员会（FOMC）"),
          ("估计看来正渐渐集中在 1.5 附近，只是很不精确", "ch68_multipliers", "估计看来正渐渐集中在 1.5 附近，只是很不精确"),
          ("布兰查德（Olivier Blanchard，1948 年生）", "ch57_labor", "布兰查德（Olivier Blanchard，1948 年生）"),
          ("核心是大砍预算，目标是让赤字比 1984/85 财年少 15 亿美元", "ch52_hyperinflation", "核心是大砍预算，目标是让赤字比 1984/85 财年少 15 亿美元"),
          ("汇率冻结以工资冻结为条件，经济中大部分价格也被冻结", "ch52_hyperinflation", "汇率冻结以工资冻结为条件，经济中大部分价格也被冻结"),
          ("月通胀 1985 年 8—12 月降到 2.7\\%，1986 年 1—4 月只有 1.3\\%", "ch52_hyperinflation",
           "月通胀 1985 年 8—12 月 2.7\\%，1986 年 1—4 月 1.3\\%"),
          ("巴西 1986 年 2 月底推出克鲁扎多计划", "ch52_hyperinflation", "巴西 1986 年 2 月底推出克鲁扎多计划"),
          ("爬行钉住的汇率停了，财政政策基本没变", "ch52_hyperinflation", "爬行钉住的汇率停了，财政政策基本没变"),
          ("经过一段不稳的通胀，最后陷进恶性通胀", "ch52_hyperinflation", "经过一段不稳的通胀，最后陷进恶性通胀"),
          ("1994 年 2 月 28 日，当局宣布了后来所称的雷亚尔计划", "ch52_hyperinflation", "1994 年 2 月 28 日，当局宣布了后来所称的雷亚尔计划"),
          ("指数化的办法立即推出，等它年中全面运转，再发行新货币雷亚尔", "ch52_hyperinflation", "指数化的办法立即推出，等它年中全面运转，再发行新货币雷亚尔"),
          ("月通胀从 1994 年 6 月的 47\\% 降到八个月以后的略高于 1\\%", "ch52_hyperinflation", "月通胀从 1994 年 6 月的 47\\% 降到八个月以后的略高于 1\\%"),
          ("削减赤字对短期乃至中期压低通胀是必要的，却不充分", "ch52_hyperinflation", "削减赤字对短期乃至中期压低通胀是必要的，却不充分"),
          ("基德兰德（Finn E. Kydland，1943 年生）与普雷斯科特（Edward C. Prescott，1940—2022）用校准定参数", "ch53_rbc",
           "基德兰德与普雷斯科特改用\\textbf{校准}（calibration）"),
          ("基德兰德（Finn E. Kydland，1943 年生）", "ch53_rbc", "基德兰德（Finn E. Kydland，1943 年生）"),
          ("普雷斯科特（Edward C. Prescott，1940—2022）", "ch53_rbc", "普雷斯科特（Edward C. Prescott，1940—2022）"),
          ("科学院说，校准显然是一种简单的估计，只是它用的是微观数据与长期的宏观数据", "ch53_rbc",
           "科学院说，校准显然是一种简单的估计，只是它用的是微观数据与长期的宏观数据"),
          ("模型对答案已知的问题，也应当给出大致正确的答案", "ch53_rbc", "模型对答案已知的问题，也应当给出大致正确的答案"),
          ("Meese 与 Rogoff 1983 年比较了各种汇率模型的样本外预测", "ch46_floating", "Meese 与 Rogoff 1983 年比较了各种汇率模型的样本外预测"),
          ("时间序列模型与向量自回归也没有更好，远期汇率的预测也不比随机游走强", "ch46_floating",
           "时间序列模型与向量自回归也没有更好，远期汇率的预测也不比随机游走强"),
          ("FOMC 的与会者每季度写下自己对经济与利率的预测，汇总成《经济预测摘要》（本书的解读）", "ch74_inflation21",
           "FOMC 的与会者每季度写下自己对经济与利率的预测，汇总成《经济预测摘要》（本书的解读）"),
          ("是预测误差平方的平均再开方", "ch46_floating", "均方根误差是预测误差平方的平均再开方"),
          ("为削减继承下来的赤字而加税，对产出的作用看来比为长期原因而加税小得多", "ch68_multipliers",
           "为削减继承下来的赤字而加税，对产出的作用看来比为长期原因而加税小得多"),
          ("两场争论都只能拿同一段历史作证", "ch79_demography", "两场争论都只能拿同一段历史作证"),
          ("回归线在样本期里很好用，政策一变就失效了", "ch48_ratex", "回归线在样本期里很好用，政策一变就失效了"),
          ("据 Rebelo 的综述，Galí 用结构向量自回归发现，正的技术冲击以后，工时在短期内反而下降", "ch53_rbc",
           "他发现，正的技术冲击以后，工时在短期内反而下降"),
          ("校准与估计的分别在于用哪部分数据定参数，又留哪部分数据检验模型", "ch53_rbc",
           "两者的分别在于用哪部分数据定参数，又留哪部分数据检验模型"),
          ("科学院说，这类方法的结果对设定的细节敏感，却也让人怀疑基德兰德与普雷斯科特原来的发现能否推广", "ch53_rbc",
           "科学院说，这类方法的结果对设定的细节敏感，却也让人怀疑基德兰德与普雷斯科特原来的发现能否推广"),
          ("卢卡斯（Robert E. Lucas Jr.，1937—2023）", "ch48_ratex", "卢卡斯（Robert E. Lucas Jr.，1937—2023）"),
          ("原则上提供不了政策变化实际后果的任何有用信息", "ch48_ratex", "原则上提供不了政策变化实际后果的任何有用信息"),
          ("能拿来作科学的定量政策评价的，只有不同政策规则的后果之间的比较", "ch48_ratex", "能拿来作科学的定量政策评价的，只有不同政策规则的后果之间的比较"),
          ("计量的菲利普斯曲线大致预测了当时这场通胀的初期，却预测不了这场通胀引起的曲线的", "ch48_ratex",
           "计量的菲利普斯曲线大致预测了当时这场通胀的初期，却预测不了这场通胀引起的曲线的"),
          (NEXT, "ch81_datareliability", NEXT)]
# the chapters this chapter names, with their files
LATER = {"ch:ratex": "ch48_ratex", "ch:multipliers": "ch68_multipliers", "ch:phillips": "ch38_phillips",
         "ch:depressionus": "ch28_depressionus", "ch:rbc": "ch53_rbc", "ch:hyperinflation": "ch52_hyperinflation",
         "ch:floating": "ch46_floating", "ch:inflation21": "ch74_inflation21", "ch:demography": "ch79_demography"}
# the chapters that point here
POINTERS = ("ch84_outlook", "parts")
# the persons of this chapter with their dates: their first mention (as a person) gives them
PERSONS = (("萨金特", "萨金特（Thomas J. Sargent，1943 年生）"), ("丁伯根", "丁伯根（Jan Tinbergen，1903—1994）"),
           ("凯恩斯", "凯恩斯（John Maynard Keynes，1883—1946）"), ("弗里德曼", "弗里德曼（Milton Friedman，1912—2006）"),
           ("施瓦茨", "施瓦茨（Anna J. Schwartz，1915—2012）"), ("托宾", "托宾（James Tobin，1918—2002）"),
           ("布兰查德", "布兰查德（Olivier Blanchard，1948 年生）"), ("基德兰德", "基德兰德（Finn E. Kydland，1943 年生）"),
           ("普雷斯科特", "普雷斯科特（Edward C. Prescott，1940—2022）"), ("卢卡斯", "卢卡斯（Robert E. Lucas Jr.，1937—2023）"))


def book(F, Q):
    """Life dates and what other chapters tell."""
    t = tex_text()
    for here, ch, there_ in EVENTS:
        assert here in t, here
        if ch == "ch81_datareliability" and not (ROOT / "zh" / f"{ch}.tex").exists():
            continue
        assert there_ in chapter(ch), (ch, there_)
    assert chapter("ch79_demography").rstrip().endswith(GUIDE)
    named = set(re.findall(r"\\chref\{(ch:[^}]+)\}", t)) | set(re.findall(r"\\nameref\{(ch:[^}]+)\}", t))
    assert named == set(LATER), sorted(named ^ set(LATER))
    for label, ch in LATER.items():
        assert f"\\label{{{label}}}" in (ROOT / "zh" / f"{ch}.tex").read_text(encoding="utf-8"), (label, ch)
    for ch in POINTERS:
        assert re.search(r"\\(?:chref|ref|nameref)\{ch:evidence\}", chapter(ch)), ch
    # the persons are first named in the narrative: the headings and the 史料说明 (a note on the sources) are left out
    body = t[t.index("\\end{chapterguide}"):]
    body = re.sub(r"\\begin\{deeper\}\[史料说明\].*?\\end\{deeper\}", "", body, flags=re.DOTALL)
    body = re.sub(r"\\(?:sub)*section\{[^}]*\}", lambda m_: " " * len(m_.group(0)), body)
    for name, words in PERSONS:
        assert body.count(words) == 1, name
        assert body.index(name) == body.index(words), name             # the first mention gives the dates
    assert F["pr_born"][0] == 1943
    # the Latin-script authors carry no dates
    for name in ("Sims", "Haavelmo", "Mehra", "Fischer Black", "Romer", "Ramey", "Nakamura", "Steinsson", "Card", "Krueger",
                 "Barro", "Redlick", "Perotti", "Christiano", "Eichenbaum", "Evans", "Smets", "Wouters", "Meese", "Rogoff",
                 "Reifschneider", "Tulip", "Kiguel", "Liviatan", "Cochrane", "Galí", "Hoover", "Perez", "Kareken", "Solow",
                 "Rebelo", "Neumark", "Wascher"):
        assert name in t, name
        assert not re.search(name + r"（[^）]*(?:年生|\d{4}—\d{4}|生卒年)", t), name
    print(f"ok {len(EVENTS)} statements of other chapters, {len(LATER)} other chapters named, {len(POINTERS)} chapters "
          f"point here, {len(PERSONS)} persons first named with their dates")


# the bibliography item of each document of the snapshot
ITEM_OF = {"nobel11pr_80": "nobel2011pr", "simslec_80": "sims2011", "adv2011_80": "nobel2011adv", "rr89_80": "romer1989",
           "rr04_80": "romer2004", "ramey16_80": "ramey2016", "ns18_80": "ns2018", "nobel21_80": "nobel2021adv",
           "rt17_80": "rt2017", "sep26_80": "sep2026"}
# the data snapshot, its documents and its item (Chapter 47's erp2000)
DATA = (("evidence80_unemp", ("erpb33_80",), "erp2000"),)
# the works of other chapters' blocks this chapter cites, with what this chapter uses of them
OTHERS = {"nobel2011adv": "第 80 章另用", "erp2000": "第 80 章另用", "scipy": "第 80 章另用",
          "loc38": "第 80 章另用丁伯根与凯恩斯的记录", "loc39": "第 80 章另用托宾的记录",
          "loc45": "第 80 章另用弗里德曼与施瓦茨的记录", "loc48": "第 80 章另用卢卡斯与萨金特的记录",
          "loc49": "第 80 章另用基德兰德与普雷斯科特的记录", "loc57": "第 80 章另用布兰查德的记录",
          "boi1985": "第 80 章另用", "boughton2001": "第 80 章另用", "boughton2012": "第 80 章另用", "kiguel1992": "第 80 章另用",
          "nobel2004adv": "第 80 章另用", "kydland2004": "第 80 章另用", "romer2010": "第 80 章另用", "delong2012": "第 80 章另用",
          "meeserogoff1983": "第 80 章另用", "lucas1976": "第 80 章另用"}
OWN = set(ITEM_OF.values()) - {"nobel2011adv"}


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
    """The printed (which=1) or PDF (which=2) pages of the rows of a PDF (or the slides, with pat)."""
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
    if src in SLIDES:
        pat = r"slide (\d+) \(PDF p\. (\d+)\)"
        return f"幻灯片第 {runs(pages(src, 1, pat))} 张（PDF 第 {runs(pages(src, 2, pat))} 页）"
    front = unnumbered(src)
    head = f"不编页码的 PDF 第 {runs(front)} 页与" if front else ""
    printed, pdf = pages(src, 1), pages(src, 2)
    off = OFFSETS[src]
    if off == 0:
        return f"{head}第 {runs(printed)} 页（印刷页码与 PDF 页码相同）"
    return f"{head}第 {runs(printed)} 页（PDF 第 {runs(pdf)} 页；印刷页码 = PDF 页码 {'+' if off >= 0 else '−'} {abs(off)}）"


@lru_cache(maxsize=None)
def block() -> tuple[str, dict[str, str], dict[str, str]]:
    """The bibliography block of Chapter 80, its items and all items of the bibliography."""
    bib = (ROOT / "references_zh.tex").read_text(encoding="utf-8")
    start = bib.index("% ---- 第 80 章")
    following = re.search(r"^% ---- 第 \d+ 章", bib[start + 1:], re.MULTILINE)
    end = start + 1 + following.start() if following else bib.index("\\end{thebibliography}")
    text = bib[start:end]
    assert bib.index("% ---- 第 79 章") < start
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
    for words in ("short excerpts in Chinese translation, the source named", "Nobel lectures are copyright of the Nobel Foundation",
                  "short phrases in Chinese translation only, otherwise paraphrased", "in the public domain",
                  "The copies read are not committed", "No figure, chart or table of any source is reproduced",
                  "the authors' e-mail addresses of Romer and Romer (2004) and of Reifschneider and Tulip",
                  "the address and telephone of the Academy", "only Sargent's year of birth is used"):
        assert words in lic, words
    assert "@" not in str(m)
    for words in ("each PDF quotation was found on the one PDF page its juan column gives",
                  "Romer and Romer (1989) is a scan whose text layer runs words together (format image)",
                  "number 65 slides on 70 PDF pages", "the scientific background of 2011, PDF page - 2"):
        assert words in m["notes"], words
    assert "nobel2011adv of Chapter 54's block" in m["citation"]
    text, items, allitems = block()
    assert FETCH in unescape(text)
    assert "evidence80\\_facts" in text and "evidence80\\_unemp" in text
    assert f"共 {len(items)} 条" in text
    assert set(items) == OWN, sorted(set(items) ^ OWN)
    for key in OWN:
        assert "正文里的中文是本书的翻译" in items[key], key
    for key in ("rt2017", "sep2026"):
        assert "公有领域" in items[key], key
    for key in ("romer1989", "romer2004", "ramey2016", "ns2018"):
        assert "只短引，其余转述" in items[key] and "不引" in items[key], key
    assert "扫描本" in items["romer1989"] and "更正" in items["ramey2016"] and "讲稿" in items["ns2018"]
    assert allitems["nobel2021adv"].startswith(" The Committee for the Prize in Economic Sciences")   # 经济学奖委员会
    assert "1943" in items["nobel2011pr"] and "联系" in items["nobel2011pr"]
    # every document is named by its URL and SHA-256
    for key, s in m["sources"].items():
        body = allitems[ITEM_OF[key]]
        assert unescape(s["url"]) in unescape(body), key
        assert s["sha256"] in body, key
    for snap, keys, item in DATA:
        docs = load_snapshot(snap)[1]["documents"]
        assert set(docs) == set(keys), snap
        for key in keys:
            assert docs[key]["sha256"] in allitems[item] and unescape(docs[key]["url"]) in unescape(allitems[item]), key
        assert f"{snap.replace('_', chr(92) + '_')}.csv" in allitems[item] and "2026 年 12 月 18 日下载" in allitems[item], item
    assert "Table B-33" in allitems["erp2000"]
    # the pages of each PDF, as the snapshot's rows have them
    for src in list(OFFSETS) + list(SLIDES):
        want = page_list(src)
        assert want in allitems[ITEM_OF[src]], (src, want)
    # the other chapters' items say what this chapter uses
    for item, words in OTHERS.items():
        assert words in allitems[item], item
    assert "stats.linregress" in allitems["scipy"] and "random.default\\_rng" in allitems["scipy"]
    assert "optimize.minimize\\_scalar" in allitems["scipy"]
    assert dist_version("scipy") == "1.18.1" and "SciPy 1.18.1" in allitems["scipy"]
    assert f"NumPy {dist_version('numpy')}" in allitems["scipy"]
    cited = {k.strip() for c in re.findall(r"\\cite\{([^}]+)\}", tex_text()) for k in c.split(",")}
    assert cited <= set(allitems), sorted(cited - set(allitems))
    own = set(items)
    others = cited - own
    assert others == set(OTHERS), sorted(others ^ set(OTHERS))
    assert own <= cited, sorted(own - cited)
    print(f"ok {len(cited)} works cited, {len(items)} in the bibliography block of Chapter 80")


MARKERS = {"本书的解读": 28, "本书的计算": 9, "本书的概括": 29, "本书的设定": 6, "本书的核对": 4, "本书的推导": 6}
KEY_TERMS = (("识别", "identification"), ("脉冲响应", "impulse response"), ("内部有效性", "internal validity"),
             ("外部有效性", "external validity"), ("工具变量", "instrumental variable"), ("均方根误差", "root mean squared error"))


def counts() -> None:
    """The editor's limits: “不能” at most about ten; the forbidden words; the two debates left open; the boxes."""
    t = tex_text()
    main_ = re.sub(r"\\begin\{deeper\}\[史料说明\].*?\\end\{deeper\}", "", t, flags=re.DOTALL)
    n = t.count("不能")
    print(f"ok “不能” {n} times")
    assert n <= 10, n
    for words in ("没能取得", "没有取得", "没有读到", "没有读", "无法访问", "只读到", "查不到", "没有查到"):
        assert words not in main_, words                                      # only in the 史料说明
    for bad in ("这一节回答", "不是因为", "详见", "\\textsc", "\\underline", "\\clearpage", "值得注意", "如前所述"):
        assert bad not in t, bad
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
                "前言说", "短文说", "开幕词说", "讨论稿说", "序列显示", "预测显示", "研究显示", "研究表明", "模型表明",
                "背景说", "科学背景说", "背景也提到", "讲稿提到", "演讲提到", "模型证实", "回归显示", "结果显示"):
        assert bad not in t, bad
    for bad in ("的一方可以说", "一方可以回应", "可以这样回应"):
        assert bad not in t, bad
    frame = re.compile(r"按[^，。；“”]{0,40}?的(?:说法|转述|解释|估计|叙述|描述|判断|概括|统计|数|记录|计算|整理|表|指数|数据库|定义|分类|综述|数据|区分|说明|模型|汇率|大事记|写法|日平均|月平均|口径|资产负债表|年表|模拟|设定|参数|预计|月度数据|整数|序列|工作簿|名义 GDP|日数据|审计|月度指数|数字|CPI 指数|乘数|奥肯定律|规定|实际价格|费雪关系|方程|名单|分法|框架|回顾|年报|周数据|解读|汇总|估算|问答|进展报告|白皮书|看法|讲稿|新闻稿|科学背景|分解)")
    for s in re.split(r"(?<=[。？！])|\n", main_):
        assert len(frame.findall(s)) <= 1, s
    # the two debates are left open, each side with its own reply
    part = main_[main_.index("\\section{争论}"):main_.index("\\section{今天还剩什么}")]
    debates = re.split(r"\\subsubsection\{[^}]*\}", part)[1:]
    assert len(debates) == 2
    for d in debates:
        assert re.search(r"至今没有定论。\s*$", d.rstrip()), d[-120:]
        assert "两方各有回应" in d
        assert "已经说" in d                     # a reply made before the other side's claim
        assert "一方说" in d and "另一方说" in d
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
    for term in ("\\textbf{识别}", "\\textbf{外部有效性}"):
        assert t.index(term) < t.index("\\begin{compare}"), term
    assert t.count("\\begin{deeper}[史料说明]") == 1 and t.count("\\begin{deeper}") == 1
    assert t.count("\\begin{keyeq}") == 1 and t.count("\\begin{equation}") == 0 and t.count("\\begin{align}") == 0
    assert t.count("\\begin{example}") == 1 and t.count("\\fig{") == 2 and t.count("\\begin{table}") == 0
    for f in ("ev_sim", "ev_romer"):
        assert "{fig:" + f + "}" in t and "\\figref{fig:" + f + "}" in t or f == "ev_sim", f
    assert "\\figref{fig:ev_romer}" in t
    assert "\\label{ex:evidence-ols}" in t and t.count("\\exref{ex:evidence-ols}") >= 2
    for label in ("eq:evidence-ols",):
        assert f"\\label{{{label}}}" in t and t.count(f"\\eqref{{{label}}}") >= 3, label
    case = t[t.index("\\begin{case}"):t.index("\\end{case}")]
    assert "以色列" in case[:20]                                     # the case box is outside the US and Europe
    body = t[t.index("\\end{chapterguide}"):]
    body = re.sub(r"\\(?:sub)*section\{[^}]*\}", lambda m_: " " * len(m_.group(0)), body)
    for term, en in KEY_TERMS:
        bold = f"\\textbf{{{term}}}（{en}）"
        assert t.count(bold) == 1, bold
        assert body.index(term) == body.index(bold) + len("\\textbf{"), term
    # the colours of the captions (STYLE §7): OUTPUT green, AMBER second, MUTED grey
    for words in ("灰色点是观测，绿色实线是回归线", "琥珀色虚线与方块是加息的真实作用", "美国的年平均失业率（绿色实线）",
                  "灰色竖线是 Romer 与 Romer 1989 年找出的六个日期"):
        assert words in t, words
    for bad in ("蓝色", "朱红色", "紫色", "橙色"):
        assert bad not in t, bad
    print("ok " + "，".join(f"{w_} {t.count(w_)}" for w_ in MARKERS))


def main() -> None:
    df = _rows()
    F, Y, Q = facts(), years(), quotes()
    check_readings(df)
    check_text()
    for part in (guide, opening, world, identification, var_section, narrative, natural, compare_box, case_box, forecast,
                 practice, debate, sources_box, legacy, takeaways, selfcheck, answers, ending, headings, clauses, wordnums,
                 hedges):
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
