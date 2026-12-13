"""Chapter 49 (规则、可信度与沃尔克反通胀): every number and every quotation in zh/ch49_credibility.tex.

    python3 checks/check_ch49.py

Inputs:
  credibility_facts             quotations of the chapter's sources with their page: Burns's Per Jacobsson Lecture of
                                1979 (page images); Lindsey, Orphanides and Rasche (FEDS 2005-02); the FOMC transcripts
                                of 6 October and 20 November 1979; Public Laws 95-188 and 95-523; Kydland and Prescott
                                (1977); Barro and Gordon (the reprint of 2019, equations on page images); Rogoff's IFDP
                                230 (page images); Debelle and Fischer (1994, Table 1 on the page image) and the page of
                                Conference Series 38; Goodfriend and King (2005); Walsh (1994); Mishkin and Posen (1997)
                                and its web page; the Bundesbank's report for 1957 with the Act of 1957; the BIS Annual
                                Report of 1985; the Nobel press release of 2004 and the Nobel terms; the licence of the
                                World Development Indicators; the records of the persons named (Library of Congress,
                                GND). data/fetch/verify_web_quotes.py checks the quotations against the documents;
                                data/fetch/credibility49.py fetches them
  credibility_us_1977_1985      ERP 2000, tables B-3 and B-71: real GDP growth, the ten-year Treasury yield and the
                                federal funds rate
  credibility_wdi               World Development Indicators, FP.CPI.TOTL.ZG: Germany, New Zealand, Switzerland and the
                                United States, 1960-1995
  naturalrate_us_1959_1985      ERP 2000, tables B-40 and B-62 (Chapter 44): the unemployment rate and the change of
                                the CPI
  zh/ch07 ... ch48              the statements of other chapters that this chapter repeats (EVENTS); the stubs of
                                Chapters 50, 51, 55 and 75 for what is handed on

This script

1. reads the numbers of every row from its quotation by the rules of READINGS and compares them with the value
   column; the misreadings of the text layers are listed in MISPRINTS;
2. finds every “…” of the text among the renderings of TRANSLATIONS, and the words of the source each one renders
   (KEYWORDS) in the rows; the quotations stay short;
3. checks each number of the text with said(): the phrase is in the text and each number is the value of a row, a
   value of the data snapshots, a teaching input, or arithmetic on them (the three examples; the optimum of
   eq:credibility-rogoff found with scipy.optimize.minimize_scalar); every Arabic number of the text must lie in a
   phrase said() read (coverage()); every chain a = b of plain arithmetic in the text's math holds (arithmetic());
4. checks the key equations as printed and the claims made of them on random numbers (models(): the best response
   against scipy.optimize.minimize_scalar, the fixed point, Barro and Gordon's equation (10) in their notation, the
   expected loss of eq:credibility-rogoff against a two-point shock), the data of the figures (figsrc/fig_ch49.py
   imports the model and the data from here), the life dates against the authority records, what other chapters tell,
   the licences and the bibliography block of Chapter 49;
5. lists the rows no "% 据:" anchor of the text names (common.anchors).

Set CH49_TEX to a scratch copy of the chapter to run the checks on it (mutation tests).
"""
from __future__ import annotations
import datetime as dt
import os
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize_scalar
from common import ROOT, anchors, load_snapshot, quoted

TEX = Path(os.environ.get("CH49_TEX", ROOT / "zh" / "ch49_credibility.tex"))   # a scratch copy for mutation tests
GUIDE = "为什么要把印钞权交给不经选举的人？"
PREV = GUIDE                                        # Chapter 48's NEXT
NEXT = "政府债务最终靠什么偿还：未来的税、通胀，还是违约？"   # Chapter 50's question
FETCH = "data/fetch/credibility49.py"
US, USB, WDI = "credibility_us_1977_1985", "naturalrate_us_1959_1985", "credibility_wdi"
DATA = {US: FETCH, WDI: FETCH, USB: "data/fetch/naturalrate44.py"}


def chk(what: str, value, expected=None, tol: float = 1e-6, rel: float = 0.0) -> float:
    """quoted() with a tolerance for floating-point error; a list is compared element by element."""
    if isinstance(value, (list, tuple)):
        assert expected is not None and len(value) == len(expected), (what, value, expected)
        for i, (v, e) in enumerate(zip(value, expected)):
            quoted(f"{what} [{i + 1}]", float(v), e, tol=tol, rel=rel)
        return float(value[0])
    return quoted(what, float(value), expected, tol=tol, rel=rel)


# ---------------------------------------------------------------------------------------------------
# Loaders
@lru_cache(maxsize=None)
def _rows() -> pd.DataFrame:
    df, m = load_snapshot("credibility_facts", dtype=str, keep_default_na=False)
    assert 49 in m["used_in"] and m["fetch"] == FETCH
    assert df["id"].is_unique
    return df


@lru_cache(maxsize=None)
def meta() -> dict:
    return load_snapshot("credibility_facts")[1]


@lru_cache(maxsize=None)
def facts() -> dict[str, list[float]]:
    """id -> the numbers of the value column (several are separated by ';')."""
    return {r.id: [float(x) for x in r.value.split(";")] for r in _rows().itertuples() if r.value}


def years() -> dict[str, int]:
    return {r.id: int(r.year) for r in _rows().itertuples() if r.year.isdigit()}


@lru_cache(maxsize=None)
def quotes() -> dict[str, str]:
    """id -> the quotation, with the line breaks of the source joined."""
    return {r.id: " ".join(r.quote.split()) for r in _rows().itertuples()}


@lru_cache(maxsize=None)
def column(name: str) -> dict[str, str]:
    return {r.id: getattr(r, name) for r in _rows().itertuples()}


def has(rid: str, *words: str) -> None:
    """Each of the words is in the quotation of row rid."""
    for w in words:
        assert w in quotes()[rid], (rid, w)


def page(rid: str) -> int:
    """The first printed page number of a row's juan column: 'p. 18 (PDF p. 19)' -> 18."""
    return int(re.search(r"pp?\. (\d+)", column("juan")[rid]).group(1))


def chapter(name: str) -> str:
    """Another chapter's text without its comment lines."""
    t = (ROOT / "zh" / f"{name}.tex").read_text(encoding="utf-8")
    return "\n".join(l for l in t.splitlines() if not l.lstrip().startswith("%"))


@lru_cache(maxsize=None)
def data(name: str) -> pd.DataFrame:
    df, m = load_snapshot(name)
    assert 49 in m["used_in"] and m["fetch"] == DATA[name], name
    return df


@lru_cache(maxsize=None)
def data_meta(name: str) -> dict:
    return load_snapshot(name)[1]


# ---------------------------------------------------------------------------------------------------
# 1. Readings of the numbers (the same rules wrote the value column when the snapshot was built)
SMALL = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
         "ten": 10, "eleven": 11, "twelve": 12, "fourteen": 14, "fifteen": 15, "sixteen": 16, "eighteen": 18,
         "twenty": 20}
ORDINAL = {"sixteenth": 16}


def cardinal(s: str) -> float:
    """An English cardinal: 'eighteen'."""
    return float(sum(SMALL.get(w, 0) for w in s.lower().replace("-", " ").split()))


def ordinal(s: str) -> float:
    """An English ordinal: 'sixteenth'."""
    return float(ORDINAL[s.lower()])


def half(s: str) -> float:
    """A figure with a vulgar half: '5½' is 5.5."""
    return float(s.replace("½", ".5"))


def figure(s: str) -> float:
    """'1,000', '30.5', '.28', '-0.15' and full-width digits."""
    return float(unicodedata.normalize("NFKC", s).replace(",", "").replace("−", "-"))


def prepare(text: str) -> str:
    """A quotation ready for its figures: the Unicode compatibility forms (full-width digits)."""
    return unicodedata.normalize("NFKC", text)


# a figure with its sign: a minus that follows no letter, digit, bracket, per cent sign or point
FIGURES = re.compile(r"((?<![\w)%.,])[-−])?(\d[\d,]*(?:\.\d+)?|\.\d+)")
HOW = {"num": figure, "card": cardinal, "ord": ordinal, "half": half}
# id -> [(phrase, how)], in order. A phrase 'context|word' is searched as a whole and read from `word`. Rows not
# listed are read with all the figures of the prepared quotation, with their signs; an empty list reads nothing.
READINGS: dict[str, list[tuple[str, str]]] = {
    "pj_16": [("the |sixteenth", "ord"), ("in |1964", "num")],
    "pj_former": [("an |eight", "card"), ("about |eighteen", "card")],
    "pj_power": [("stage |fifteen", "card")],
    "pj_55": [("about |5½", "half"), ("or |6", "num")],
    "fd_president": [], "fd_early": [],
    "fd_previous": [("the |three", "card")],
    "hh_infl": [("t h a n |3", "num")],
    "hh_proviso": [],
    "hh_zero": [("the |3", "num"), ("by |1988", "num")],
    "bg_2019": [("4 / |2019", "num")],
    "bg_abstract": [], "bg_props": [],
    "bg_eq11": [("(|11", "num")], "bg_eq1": [("(|1", "num")], "bg_eq3": [("(|3", "num")], "bg_eq8": [("(|8", "num")],
    "bg_eq9": [("(|9", "num")], "bg_eq10": [("(|10", "num")], "ro_eq21": [("(|21", "num")],
    "ro_optimal": [("Theorem |1", "num")],
    "df_head": [("BE? |197", "num")],
    "df_positive": [("Figure |3", "num"), ("since |1962", "num")],
    "gk_okun": [("lasting |four", "card"), ("the |6", "num"), ("averaging |9", "num"), ("-|27", "num"),
                ("of |36", "num"), ("-|108", "num")],
    "gk_20": [("about |20", "num")],
    "gk_rates": [("over |10", "num"), ("early |1981", "num"), ("under |6", "num"), ("mid-|1982", "num"),
                 ("around |13", "num"), ("over |14", "num")],
    "mp_480_src": [("Archer |1992", "num"), ("p. |118", "num")],
    "mp_defer": [("October |1990", "num")],
    "mp_defer_src": [("Archer |1992", "num"), ("p. |120", "num")],
    "mp_lloyd2": [("Lloyd |1992", "num"), ("p. |210", "num")],
    "bb_unbequem": [],
    "bis_title": [("APRIL |1984", "num"), ("MARCH |1985", "num"), ("June |1985", "num")],
    "bis_traded": [("the |ten", "card"), ("March |1985", "num")],
    "loc_brash_gov": [("In |1988", "num"), ("next |fourteen", "card")],
}


def read_rule(rid: str, text: str) -> list[float]:
    got, pos = [], 0
    for phrase, how in READINGS[rid]:
        context, _, word = phrase.rpartition("|")
        k = text.find(context + word, pos)
        assert k >= 0, f"{rid}: {phrase!r} not found (in order)"
        pos = k + len(context + word)
        got.append(HOW[how](word))
    return got


def read_text(rid: str, text: str) -> list[float]:
    """The numbers of a quotation, by READINGS or by its figures."""
    if rid in READINGS:
        return read_rule(rid, text)
    return [(-1 if sign else 1) * figure(n.rstrip(",")) for sign, n in FIGURES.findall(prepare(text))]


# the misreadings of the text layers, each printed in the quotation and named in the snapshot's notes with its row:
# (row, as printed in the quotation, the words of the notes that name it)
MISPRINTS = [("fra_goals", "long r u n", "'long r u n' for 'long run'"),
             ("hh_name", "F u l l", "'F u l l' for 'Full'"),
             ("hh_unemp", "t h a n", "'t h a n' for 'than'"),
             ("hh_infl", "t h a n", "'t h a n' for 'than'"),
             ("hh_unemp", "R e p o r t", "'R e p o r t' for 'Report'"),
             ("hh_infl", "p u r s u a n t", "'p u r s u a n t' for 'pursuant'"),
             ("hh_proviso", "T h a t", "'T h a t' for 'That'"),
             ("ft_song", "[about howl", "'[about howl' for '[about how]'"),
             ("kp_flood3", "there. and", "'there. and' for 'there, and'"),
             ("kp_excessive", "T h e", "'T h e' for 'The'"),
             ("kp_simple", "I n a", "'I n a' for 'In a'"),
             ("bg_fn19c", "b = ¥", "'b = ¥' for 'b = ∞'"),
             ("df_free", "lunch:is", "'lunch:is' for 'lunch:'"),
             ("df_positive", "2~", "'2~' for the mark of note 23"),
             ("gk_title", "Disinflationi", "'Disinflationi' for 'Disinflation'"),
             ("wa_unrelated", "GOP", "'GOP' for 'GDP'"),
             ("wa_rank", "U.s.", "'U.s.' for 'U.S.'"),
             ("wa_boj", "BOj", "'BOj' for 'BOJ'"),
             ("wa_boj2", "BOj", "'BOj' for 'BOJ'"),
             ("wa_cwn", "Neypati", "'Neypati' for 'Neyapti'"),
             ("wa_boj", "Neypati", "'Neypati' for 'Neyapti'"),
             ("mp_first", "N ew", "'N ew' for 'New'"),
             ("mp_authors", "AdamS.Posen", "'AdamS.Posen' for 'Adam S. Posen'"),
             ("bb_s3", "Ziel.", "'Ziel.' for 'Ziel,'"),
             ("bb_s12a", "verpflidttet", "'verpflidttet' for 'verpflichtet'"),
             ("bb_s12b", "nadt", "'nadt' for 'nach'"),
             ("bb_s13", "Redtt", "'Redtt' for 'Recht'"),
             ("bb_s13", "Wodten", "'Wodten' for 'Wochen'"),
             ("bb_unbequem", "1m", "'1m' for 'im'"),
             ("bis_100", "currentaccount", "'currentaccount' for 'current-account'")]
N_QUOTED = 102
IMAGES = ("pj1979img_49", "rogoff230img_49", "bg1983img_49", "dfimg_49")
STAMPED = ("bg1983_49",)


def check_readings(df: pd.DataFrame) -> None:
    src = meta()["sources"]
    n = 0
    for r in df.itertuples():
        assert r.file in src, (r.id, r.file)
        assert r.quote, f"{r.id}: no quotation"
        vals = [float(x) for x in r.value.split(";")] if r.value else []
        got = read_text(r.id, " ".join(r.quote.split()))
        n += bool(vals)
        assert [round(g, 6) for g in got] == [round(v, 6) for v in vals], f"{r.id}: read {got}, value column {vals}"
    quoted("rows with values, each read from its quotation", n, N_QUOTED)
    Q, notes = quotes(), meta()["notes"]
    for rid, word, named in MISPRINTS:
        assert word in Q[rid], (rid, word)                                      # printed in the quotation
        found = False
        for m in re.finditer(re.escape(named), notes):
            g = re.match(r"[^(]{0,80}\(([^)]*)\)", notes[m.end():])
            found |= bool(g) and rid in re.split(r",\s*|\s+and\s+", g.group(1))
        assert found, (rid, named)                                                # and named, with its row
    for rid in READINGS:
        assert f"{rid}:" in notes or f"{rid}," in notes or f"{rid} and" in notes, rid   # the notes say how it is read
    assert set(src) == set(df["file"]), sorted(set(src) ^ set(df["file"]))
    # the rows read on page images name a scan without a text layer (or a layer read as if it had none), and the notes
    # say they were read by eye
    for key, s in src.items():
        assert (s["format"] == "image") == (key in IMAGES), key
        if s["format"] == "image":
            assert "without a text layer" in s["version"] and "pdftoppm" in s["version"], key
            assert key in notes, key
    assert "every quotation and number was read on the image" in notes
    # the download that carries the time it was generated: named in the notes and in its version
    for key in STAMPED:
        assert key in notes and "STAMPED" in notes and "Generated on" in notes, key
        assert "STAMPED" in src[key]["version"], key
    has("bg_eq1", "α > 0")
    assert "α(" not in Q["bg_eq1"] and all("α(1-k)" in Q[r] for r in ("bg_eq9", "bg_eq10"))   # (1) without the α
    print(f"ok {len(df)} rows; {len(MISPRINTS)} misreadings named in the notes")


# ---------------------------------------------------------------------------------------------------
# 2. The quotations of the text: each “…” is a rendering of words of rows
TRANSLATIONS = {
    "长度（季度）": ("df_t1head",),
    "保守的央行行长": ("ro_notoo",),
    "最大就业": ("pj_1946",),
    "暂时地": ("bg_fool",),
    "声誉": ("bg_rep",),
    "脆弱的近似": ("bg_fragile",),
    "太少": ("ro_toolittle",),
    "你们会坚持下去吗？": ("ft_stick",),
    "利率第一次下降的时候。": ("ft_press",),
    "结构性": ("bis_structural",),
    "全部责任": ("mp_full",),
    "暂时的": ("mp_resign",),
}
# the words of the source each rendering renders, in the quotation
KEYWORDS = {
    "df_t1head": ["Length (Quarters)"],
    "ro_notoo": ['"conservative"'],
    "pj_1946": ['"maximum employment,"'],
    "bg_fool": ['("temporarily")'],
    "bg_rep": ['"reputation."'],
    "bg_fragile": ["fragile approximation"],
    "ro_toolittle": ['"too little"'],
    "ft_stick": ['"Are you going to stick with it?"'],
    "ft_press": ['"The first time interest rates go down."'],
    "bis_structural": ['"structural"'],
    "mp_full": ['"full responsibility"'],
    "mp_resign": ['"temporary"'],
}


def tex_text() -> str:
    return "\n".join(l for l in TEX.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("%"))


def text_quotations() -> list[str]:
    """The “…” of the text; the closing question is Chapter 50's and the chapter's own question is in the guide and at
    the end of the opening (both checked by guide() and opening())."""
    t = tex_text().rstrip()
    assert t.endswith(NEXT), "the last words are not Chapter 50's question"
    t = t[:-len(NEXT)]
    assert t.count(GUIDE) == 2, "the question is not in the guide and at the end of the opening"
    return re.findall(r"“([^”]*)”", t.replace(GUIDE, ""))


def check_text(df: pd.DataFrame) -> None:
    ids = set(df["id"])
    used, n = set(), 0
    for q in text_quotations():
        n += 1
        used.add(q)
        assert q in TRANSLATIONS, f"not listed: “{q}”"
        for rid in TRANSLATIONS[q]:
            assert rid in ids and rid in KEYWORDS, rid
    stale = set(TRANSLATIONS) - used
    assert not stale, f"listed but not in the text: {sorted(stale)}"
    for rid, words in KEYWORDS.items():
        for w in words:
            assert w in quotes()[rid], f"{rid}: {w!r} not in the quotation"
    assert set(KEYWORDS) == {r for rs in TRANSLATIONS.values() for r in rs}
    for q in used:
        assert len(q.replace(" ", "")) <= 12, f"a long quotation: “{q}”"
    print(f"ok {n} quotations of the text found in the snapshot ({len(used)} distinct)")


# ---------------------------------------------------------------------------------------------------
# 3. Numbers: said() and the parts of the text it does not read
UNITS = {"万亿": 10 ** 12, "亿": 10 ** 8, "万": 10 ** 4}
AMOUNT = re.compile(r"(\d[\d,]*(?:\.\d+)?)(?:\s*(万亿|亿|万))?")
# what is not a number of the story: labels, citations, cross-references, the key equations (models() reads them), the
# sub- and superscripts of the math, the numbers of the parts of the examples ((1)-(3)), the figures' labels
MASKS = [re.compile(r"\\begin\{keyeq\}.*?\\end\{keyeq\}", re.DOTALL),
         re.compile(r"\\begin\{equation\}.*?\\end\{equation\}", re.DOTALL),
         re.compile(r"\\(?:label|cite|chref|secref|figref|tabref|exref|eqref|ref|nameref|url|fig)\{[^}]*\}"),
         re.compile(r"_\{[^}]*\}|_\d"),
         re.compile(r"\^\{\d+\}"),
         re.compile(r"（\d）"),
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
    """The phrase is in the text, and each number it prints (with its unit 万, 亿 or 万亿; a minus sign not read) is the
    value given, within half a unit of its last digit (plus `slack`, in the same units). None skips a number (one
    checked by an assertion)."""
    say(phrase)
    found = AMOUNT.findall(mask(phrase).replace("{,}", ","))
    assert len(found) == len(values), f"{phrase!r}: {len(found)} numbers {found}, {len(values)} values"
    for (digits, unit), v in zip(found, values):
        if v is None:
            continue
        scale = UNITS.get(unit, 1)
        decimals = len(digits.split(".")[1]) if "." in digits else 0
        tol = (0.5 * 10 ** -decimals + slack) * scale
        quoted(f"{phrase[:60]!r}: {digits}{unit}", abs(float(v)), figure(digits) * scale, tol=tol + 1e-9 * scale)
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
    for b in bad[:80]:
        print("    not read:", b)
    assert not bad, f"{len(bad)} numbers of the text not read by said()"
    print(f"ok all {len(runs_)} numbers of the text are read by said() ({len(set(COVERED))} phrases)")


def arithmetic() -> None:
    """Every chain a = b (or a ≈ b) of the text's math whose parts are plain arithmetic holds, to the rounding of the
    printed result."""
    n = 0
    for m in re.finditer(r"\$([^$]*)\$", tex_text()):
        vals = []
        for part in re.split(r"=|\\approx", m.group(1)):
            e = part.replace("\\times", "*").replace("\\%", "").replace("^{2}", "**2").strip()
            if re.fullmatch(r"[\d.+\-*/() ]+", e) and re.search(r"\d", e):
                vals.append((e, eval(e)))                                       # noqa: S307 - digits and operators only
        for (_, v1), (e2, v2) in zip(vals, vals[1:]):
            decimals = len(e2.split(".")[1]) if re.fullmatch(r"-?\d+\.\d+", e2) else 0
            tol = 0.5 * 10 ** -decimals + 1e-9
            assert abs(v1 - v2) <= tol, m.group(1)
            n += 1
    assert n >= 20, n
    print(f"ok {n} equalities of plain arithmetic in the text")


def paragraph(start: str) -> str:
    """The paragraph of the text that contains `start`, from `start` to its end."""
    t = tex_text()
    return t[t.index(start):].split("\n")[0]


MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]
ABBR = ["JAN.", "FEB.", "MAR.", "APR.", "MAY", "JUNE", "JULY", "AUG.", "SEPT.", "OCT.", "NOV.", "DEC."]
MONATE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November",
          "Dezember"]


def month(rid: str, name: str) -> int:
    """The month a row prints by its English or German name, or the capitals of the Statutes ('NOV.')."""
    has(rid, name)
    for names in (MONTHS, ABBR, MONATE):
        if name in names:
            return names.index(name) + 1
    raise KeyError(name)


def day(y: float, m: int, d: float) -> str:
    return dt.date(int(y), m, int(d)).strftime("%A")


# ---------------------------------------------------------------------------------------------------
# The data: ERP 2000 and the World Development Indicators
@lru_cache(maxsize=None)
def erp() -> pd.DataFrame:
    """year -> unemp_pct, cpi_year_pct (B-40, B-62) and real_gdp_pct, tsy10_pct, fedfunds_pct (B-3, B-71)."""
    a = data(USB).set_index("year")
    b = data(US).set_index("year")
    assert list(b.index) == list(range(1977, 1986)) and b.notna().all().all()
    return a.join(b, how="inner")


def u(y: int) -> float:
    return float(data(USB).set_index("year").loc[y, "unemp_pct"])


def cpi(y: int) -> float:
    return float(data(USB).set_index("year").loc[y, "cpi_year_pct"])


@lru_cache(maxsize=None)
def wdi() -> pd.DataFrame:
    """year x country: FP.CPI.TOTL.ZG."""
    df = data(WDI)
    assert set(df["indicator"]) == {"FP.CPI.TOTL.ZG"} and len(df) == 144
    p = df.pivot(index="year", columns="countrycode", values="value")
    assert list(p.index) == list(range(1960, 1996)) and set(p.columns) == {"USA", "DEU", "NZL", "CHE"}
    assert p.notna().all().all()
    return p


def wmean(c: str, y0: int, y1: int) -> float:
    """The plain mean of the annual rates of y0..y1."""
    return float(wdi().loc[y0:y1, c].mean())


# ---------------------------------------------------------------------------------------------------
# The teaching models
EX = dict(alpha=0.5, un=6.0, target=4.0, chi=1.0)                  # ex:credibility-bias, Figure credibility_bias
SIGMA = 1.0                                                          # ex:credibility-rogoff
BOUNDS = (0.01, 1000.0)                                              # the search for the optimal chi'
VOLCKER = dict(okun=3.2, un=6.0, un2=5.5, years=(1980, 1984), okun2=2.0)   # ex:credibility-volcker
EQ_PHILLIPS = "u_t=u^{n}-\\frac{\\pi_t-\\pi^{e}_t}{\\alpha} ,\\label{eq:credibility-phillips}"
EQ_LOSS = "L_t=(u_t-k\\,u^{n})^{2}+\\chi\\,\\pi_t^{2},\\qquad 0\\le k\\le1,\\ \\chi>0 ,\\label{eq:credibility-loss}"
EQ_BEST = "\\pi_t=\\frac{\\alpha(1-k)\\,u^{n}+\\pi^{e}_t}{1+\\alpha^{2}\\chi} ,\\label{eq:credibility-best}"
EQ_BIAS = "\\pi_t=\\frac{(1-k)\\,u^{n}}{\\alpha\\chi},\\qquad u_t=u^{n} ,\\label{eq:credibility-bias}"
EQ_SHOCK = ("\\pi^{e}_t=\\frac{(1-k)u^{n}}{\\alpha\\chi'},\\qquad \\pi_t-\\pi^{e}_t=\\frac{\\varepsilon_t}"
            "{1+\\alpha^{2}\\chi'},\\qquad u_t-u^{n}=\\frac{\\alpha\\chi'\\,\\varepsilon_t}{1+\\alpha^{2}\\chi'} ,"
            "\\label{eq:credibility-shock}")
EQ_ROGOFF = ("\\E L=(1-k)^{2}(u^{n})^{2}\\Bigl(1+\\frac{\\chi}{\\alpha^{2}\\chi'^{2}}\\Bigr)+\\sigma^{2}\\,"
             "\\frac{\\alpha^{2}\\chi'^{2}+\\chi}{(1+\\alpha^{2}\\chi')^{2}} .\\label{eq:credibility-rogoff}")


def k_of(target: float = EX["target"], un: float = EX["un"]) -> float:
    return target / un


def unemployment(pi: float, pe: float, alpha: float = EX["alpha"], un: float = EX["un"], eps: float = 0.0) -> float:
    """eq:credibility-phillips (with the supply shock of eq:oil-curve: pi = pi^e - alpha (u - u^n) + eps)."""
    return un - (pi - pe - eps) / alpha


def loss(uu: float, pi: float, k: float | None = None, chi: float = EX["chi"], un: float = EX["un"]) -> float:
    """eq:credibility-loss."""
    k = k_of() if k is None else k
    return (uu - k * un) ** 2 + chi * pi ** 2


def best(pe: float, alpha: float = EX["alpha"], un: float = EX["un"], k: float | None = None,
         chi: float = EX["chi"], eps: float = 0.0) -> float:
    """eq:credibility-best (with a shock seen by the bank: eps adds to the numerator)."""
    k = k_of() if k is None else k
    return (alpha * (1 - k) * un + pe + eps) / (1 + alpha ** 2 * chi)


def bias(alpha: float = EX["alpha"], un: float = EX["un"], k: float | None = None, chi: float = EX["chi"]) -> float:
    """eq:credibility-bias."""
    k = k_of() if k is None else k
    return (1 - k) * un / (alpha * chi)


def points() -> dict[str, tuple[float, float, float]]:
    """ex:credibility-bias: (inflation, unemployment, loss) of discretion D, the rule R and cheating C."""
    D = bias()
    C = best(0.0)
    return {"D": (D, unemployment(D, D), loss(unemployment(D, D), D)),
            "R": (0.0, unemployment(0, 0), loss(unemployment(0, 0), 0.0)),
            "C": (C, unemployment(C, 0.0), loss(unemployment(C, 0.0), C))}


def expected_loss(chi_p: float, chi: float = EX["chi"], alpha: float = EX["alpha"], un: float = EX["un"],
                  k: float | None = None, sigma: float = SIGMA) -> float:
    """eq:credibility-rogoff; chi_p = inf is the strict zero-inflation rule."""
    k = k_of() if k is None else k
    if np.isinf(chi_p):
        return (1 - k) ** 2 * un ** 2 + sigma ** 2 / alpha ** 2
    first = (1 - k) ** 2 * un ** 2 * (1 + chi / (alpha ** 2 * chi_p ** 2))
    second = sigma ** 2 * (alpha ** 2 * chi_p ** 2 + chi) / (1 + alpha ** 2 * chi_p) ** 2
    return first + second


def responses(chi_p: float, alpha: float = EX["alpha"]) -> tuple[float, float]:
    """eq:credibility-shock: the change of inflation and of unemployment per unit of the shock."""
    if np.isinf(chi_p):
        return 0.0, 1 / alpha
    return 1 / (1 + alpha ** 2 * chi_p), alpha * chi_p / (1 + alpha ** 2 * chi_p)


@lru_cache(maxsize=None)
def optimum(chi: float = EX["chi"], sigma: float = SIGMA) -> tuple[float, float]:
    """The chi' that minimises eq:credibility-rogoff (scipy.optimize.minimize_scalar, bounded) and the loss there."""
    r = minimize_scalar(lambda x: expected_loss(x, chi=chi, sigma=sigma), bounds=BOUNDS, method="bounded",
                        options={"xatol": 1e-10})
    assert r.success and BOUNDS[0] * 1.01 < r.x < BOUNDS[1] / 1.01, r
    return float(r.x), float(r.fun)


def volcker(un: float = VOLCKER["un"], okun: float = VOLCKER["okun"]) -> dict[str, float]:
    """ex:credibility-volcker: excess unemployment (point-years), the output lost, the fall of inflation, the ratio."""
    y0, y1 = VOLCKER["years"]
    excess = sum(round(u(y) - un, 1) for y in range(y0, y1 + 1))
    lost = okun * excess
    fall = cpi(y0) - cpi(y1)
    return dict(excess=excess, lost=lost, fall=fall, ratio=lost / fall)


def models() -> None:
    t = TEX.read_text(encoding="utf-8")
    for eq in (EQ_PHILLIPS, EQ_LOSS, EQ_BEST, EQ_BIAS, EQ_SHOCK, EQ_ROGOFF):
        assert eq in t, eq
    rng = np.random.default_rng(49)
    for _ in range(500):
        al, un, chi = rng.uniform(0.2, 2), rng.uniform(3, 9), rng.uniform(0.2, 5)
        k = rng.uniform(0, 1)
        pe = rng.uniform(-2, 10)
        # eq:credibility-best minimises eq:credibility-loss given pi^e (eq:credibility-phillips)
        f = lambda p: loss(unemployment(p, pe, al, un), p, k, chi, un)          # noqa: E731
        r = minimize_scalar(f, bounds=(-50, 50), method="bounded", options={"xatol": 1e-10})
        assert np.isclose(r.x, best(pe, al, un, k, chi), atol=1e-5)
        # eq:credibility-bias is the fixed point pi^e = pi, with u = u^n; slope of the best response below one
        b = bias(al, un, k, chi)
        assert np.isclose(best(b, al, un, k, chi), b) and np.isclose(unemployment(b, b, al, un), un)
        assert 0 < 1 / (1 + al ** 2 * chi) < 1
        # Barro and Gordon's (10): pi = (a/b) alpha_BG (1-k) U^n with alpha_BG = 1/alpha and b/a = chi
        a_, b_ = rng.uniform(0.2, 3), None
        b_ = a_ * chi
        assert np.isclose((a_ / b_) * (1 / al) * (1 - k) * un, b)
        # their (1): U = U^n - alpha_BG (pi - pi^e) is eq:credibility-phillips with alpha_BG = 1/alpha
        p_ = rng.normal()
        assert np.isclose(un - (1 / al) * (p_ - pe), unemployment(p_, pe, al, un))
        # the rule beats discretion; cheating beats the rule when the public expects zero; k = 1 removes the bias
        L_rule = loss(un, 0.0, k, chi, un)
        L_disc = loss(un, b, k, chi, un)
        c = best(0.0, al, un, k, chi)
        L_cheat = loss(unemployment(c, 0.0, al, un), c, k, chi, un)
        if k < 1:
            assert L_cheat < L_rule < L_disc and c > 0
        assert np.isclose(bias(al, un, 1.0, chi), 0) and bias(al, un, k, 2 * chi) < b + 1e-12
        # with a supply shock eq:credibility-shock follows, and eq:credibility-rogoff is the expected social loss
        cp, sg = rng.uniform(0.2, 20), rng.uniform(0.1, 2)
        pe_s = (1 - k) * un / (al * cp)
        tot = 0.0
        for e in (sg, -sg):                                                       # mean 0, variance sigma^2
            p = best(pe_s, al, un, k, cp, eps=e)
            uu = unemployment(p, pe_s, al, un, eps=e)
            assert np.isclose(p - pe_s, e / (1 + al ** 2 * cp))
            assert np.isclose(uu - un, al * cp * e / (1 + al ** 2 * cp))
            tot += loss(uu, p, k, chi, un) / 2
        assert np.isclose(np.mean([best(pe_s, al, un, k, cp, eps=e) for e in (sg, -sg)]), pe_s)   # rational
        assert np.isclose(tot, expected_loss(cp, chi, al, un, k, sg))
        # the stabilisation term is smallest at chi' = chi; the bias term falls with chi'
        g = lambda x: (al ** 2 * x ** 2 + chi) / (1 + al ** 2 * x) ** 2          # noqa: E731
        h = 1e-6
        assert abs(g(chi + h) - g(chi - h)) / (2 * h) < 1e-5 and g(chi * 1.5) > g(chi) < g(chi / 1.5)
        assert 1 + chi / (al ** 2 * (cp * 1.1) ** 2) < 1 + chi / (al ** 2 * cp ** 2)
        # the more weight on inflation, the less inflation moves with a shock and the more unemployment does
        r1, r2 = responses(cp, al), responses(cp * 1.5, al)
        assert r2[0] < r1[0] and r2[1] > r1[1] and np.isclose(r1[0] + al * r1[1], 1)
    # the optimum: above chi, finite (Rogoff's Theorem 1), better than chi' = chi and than the strict rule; without
    # shocks the loss falls all the way
    for chi in (0.5, 1.0, 2.0):
        for sg in (0.5, 1.0, 2.0):
            x, L = optimum(chi, sg)
            assert chi < x < BOUNDS[1] / 10 and L < expected_loss(chi, chi=chi, sigma=sg)
            assert L < expected_loss(np.inf, chi=chi, sigma=sg)
    xs = np.geomspace(0.1, 1000, 50)
    assert np.all(np.diff([expected_loss(x, sigma=0.0) for x in xs]) < 0)
    print("ok the key equations and the claims made of them on 500 random draws")


# ---------------------------------------------------------------------------------------------------
# 4. The text, section by section
def guide(F, Y, Q):
    t = TEX.read_text(encoding="utf-8")
    assert f"\\guidequestion{{{GUIDE}}}" in t and GUIDE == PREV
    assert chapter("ch48_ratex").rstrip().endswith(PREV)                       # 第 48 章交来的问题
    assert "\\guideprereq{\\chref{ch:ratex}\\enspace\\nameref{ch:ratex}；\\chref{ch:monetarism}\\enspace" \
           "\\nameref{ch:monetarism}}" in t
    has("kp_journal", "Rules Rather than Discretion", "Inconsistency of Optimal Plans")
    has("bg_reprint", "First printed in The Journal of Political Economy")
    said("推导基德兰德与普雷斯科特（1977）、巴罗与戈登（1983）的时间不一致模型", F["kp_journal"][2], F["bg_reprint"][2])
    said("解释罗戈夫（1985）“保守的央行行长”的含义", F["df_ref_rogoff"][0])
    # the years of the disinflation as Chapter 44 gives them (EVENTS)
    said("用沃尔克反通胀（1979—1982）估算牺牲率", F["fd_title"][0], F["bis_decisive"][1])
    assert "\\chapterstub" not in t


def opening(F, Y, Q):
    has("pj_fwd", "Sava Centar Complex, Belgrade, Yugoslavia", "September 30, 1979")
    y, d = F["pj_fwd"][2], F["pj_fwd"][1]
    m = month("pj_fwd", "September")
    assert day(y, m, d) == "Sunday"
    said("1979 年 9 月 30 日是星期日", y, m, d)
    has("pj_title", "The Anguish of Central Banking", "Arthur F. Burns")
    has("fd_1977", 'entitled "The Anguish of Central Banking,"', "September 30")
    assert F["fd_1977"][2:] == [y, d]
    has("pj_16", "annual series")
    said("这是佩尔·雅各布松讲座的第 16 讲", F["pj_16"][0])
    has("pj_martin_who", "William McChesney Martin")
    has("pj_martin", "my successor at the Federal Reserve")
    has("pj_former", "Chairman of the Federal Reserve Board")
    has("fd_previous", "three previous Federal Reserve Chairmen were at the Belgrade meeting",
        "Chairman Miller was attending as Treasury secretary", "Chairman Martin was to introduce Chairman Burns")
    assert F["fd_previous"][0] == 3                                               # Martin, Burns, Miller: 两位 more
    has("pj_question", "whose main business", "so ineffective")
    has("pj_paradox", "anguish of central banking")
    has("fd_left", "which was in Belgrade that year")
    said("沃尔克 9 月 29 日动身", month("fd_left", "September"), F["fd_left"][0])
    has("fd_plane", "G. William Miller, who was now Secretary of the Treasury", "Charles Schultze")
    has("loc_miller_note", "chairman of the Federal Reserve Board and treasury secretary")
    has("fd_notenthused", "not enthused")
    has("fd_early", "returned early")
    has("fd_tuesday", "Tuesday, October 2")
    assert day(1979, 10, F["fd_tuesday"][0]) == "Tuesday"
    said("10 月 2 日（星期二）到了华盛顿", month("fd_tuesday", "October"), F["fd_tuesday"][0])
    has("fd_dollar", "stern action to stem severe dollar weakness on exchange markets")
    has("fd_rumors", "unexpectedly early return", "market rumors")
    has("ft_date1006", "October 6 , 1979")
    has("ft_who1006", "CHAIRMAN VOLCKER.")
    has("ft_rumors", "first that I had resigned and then that I had died")
    said("10 月 6 日，他在联邦公开市场委员会上说", month("ft_date1006", "October"), F["ft_date1006"][0])
    has("pj_illusory", "illusory to expect central banks to put an end to the inflation")
    lag = (dt.date(1979, 10, int(F["ft_date1006"][0])) - dt.date(int(y), m, int(d))).days
    said("演讲 6 天以后，沃尔克主持的联邦公开市场委员会改为控制准备金", lag)
    assert paragraph("伯恩斯的结论很悲观").endswith(GUIDE)                         # the opening ends with the question


def world(F, Y, Q):
    has("pj_1958", "wholesale price index remained virtually unchanged", "a little more than 1 per cent")
    said("1958—1964 年，美国的批发物价指数几乎不变，消费物价指数每年只上涨 1\\% 多一点", *F["pj_1958"])
    W = F["pj_wpi"]
    has("pj_wpi", "Average wholesale prices")
    said("批发物价 1964—1968 年每年上涨 2\\%，1968—1972 年 4\\%，1972—1978 年 10\\%", W[1], W[2], W[0], W[4], W[5], W[3],
         W[7], W[8], W[6])
    has("pj_1969", "most industrial nations", "typically in 1969 or 1970")
    said("一般始于 1969 年或 1970 年", *F["pj_1969"])
    said("美国的消费物价 1979 年上涨 11.3\\%，1980 年上涨 13.5\\%", 1979, cpi(1979), 1980, cpi(1980))
    has("pj_islands", "Germany and Switzerland", "islands of stability")
    said("按世界发展指标，联邦德国的消费物价 1979 年上涨 4.0\\%，1980 年上涨 5.4\\%", 1979, wdi().loc[1979, "DEU"], 1980,
         wdi().loc[1980, "DEU"])
    said("1946 年的《就业法》明确宣布联邦政府有责任促进“最大就业”", F["pj_1946"][0])
    has("pj_subject", "subject to this provision of law")
    has("fra_date", "PUBLIC LAW 95-188")
    said("1977 年 11 月 16 日的一项法律修改了《联邦储备法》", F["fra_date"][3], month("fra_date", "NOV."), F["fra_date"][2])
    has("fd_1977", "enshrined in the Federal Reserve Act in 1977")
    has("fra_goals", "long run growth of the monetary and credit aggregates", "maximum employment, stable prices, and "
        "moderate long-term interest rates")
    has("hh_title", "PUBLIC LAW 95-523", "92 STAT. 1887")
    has("hh_name", "Employment and Balanced Growth Act of 1978")
    has("fd_hh", "Humphrey-Hawkins Act")
    said("1978 年 10 月 27 日的《充分就业与平衡增长法》", F["hh_title"][3], month("hh_title", "OCT."), F["hh_title"][2])
    assert F["hh_name"][0] == F["hh_title"][3]
    has("hh_unemp", "aged twenty and over", "aged sixteen and over", "fifth calendar year")
    said("首份报告之后的第五个日历年以内，20 岁及以上者的失业率要降到不超过 3\\%", cardinal("twenty"),
         F["hh_unemp"][0])
    said("16 岁及以上者的失业率要降到不超过 4\\%", cardinal("sixteen"), F["hh_unemp"][1])
    has("hh_infl", "reducing the rate of inflation", "fifth calendar year")
    said("同一期限内，通胀降到不超过 3\\%", F["hh_infl"][0])
    has("hh_proviso", "shall be designed so as not to impede achievement of the goals and timetables")
    has("hh_zero", "a rate of inflation of zero per centum")
    said("通胀达到 3\\% 以后，下一个目标是到 1988 年降到零", *F["hh_zero"])
    has("pj_independent", "instrumentality of the executive")
    has("pj_power", "abort the inflation at its incipient stage", "end it today")
    said("联邦储备 15 年前就有能力把通胀扼杀在萌芽状态", F["pj_power"][0])
    has("pj_caught", "philosophic and political currents")
    has("pj_accommodate", "monetary policy would somehow accommodate")
    has("pj_congress", "frustrating the will of Congress")
    has("pj_brake", "step hard on the monetary brake")
    said("如 1966 年、1969 年与 1974 年", *F["pj_brake"])
    has("pj_four", "about 4 per cent", "full employment")
    has("pj_55", "this year's report of the Council of Economic Advisers")
    said("人们曾以为 4\\% 左右的失业率就相当于充分就业，如今普遍认为是 5.5\\% 或 6\\% 左右", F["pj_four"][0], *F["pj_55"])
    has("pj_lag", "lag of recognition")


def time(F, Y, Q):
    assert F["fd_title"][0] - F["kp_journal"][2] == 2                             # 两年以前
    has("kp_game", "not a game against nature")
    has("kp_flood", "flood plain")
    has("kp_flood3", "army corps of engineers")
    has("kp_excessive", "excessive rates of inflation without any reduction in unemployment")
    has("bg_title", "A Positive Theory of Monetary Policy in a Natural Rate Model")
    said("1983 年，巴罗（Robert J. Barro，1944 年生）", F["bg_reprint"][2], None)    # the year of birth: book()
    has("bg_kp", "Kydland and Prescott (1977, pp. 477-80)")
    has("bg_props", "act rationally", "reflect the public's preferences")
    has("bg_abstract", "rates of monetary growth and inflation are excessive", "unemployment is independent of "
        "monetary policy")
    has("bg_k1", "k = 1 would correspond to an efficiency criterion")
    said("$k=1$ 对应效率的标准", F["bg_k1"][0])
    has("bg_exceed", "exceed the efficient level", "k < 1 captures this possibility")
    said("$k<1$ 刻画这种可能", F["bg_exceed"][0])
    has("bg_society", "conforms with")
    has("bg_eq10", "(a/b)α(1-k)")
    said("巴罗与戈登的式 (10) 是同一个结果，他们的 $\\alpha$ 是本书的 $1/\\alpha$", F["bg_eq10"][0], 1)
    has("bg_rule", "constant growth rate rule")
    has("bg_eq11", "= 0.")
    said("最好的规则是零通胀，即他们的式 (11)", F["bg_eq11"][0])
    has("bg_zero", "Zero inflation is not a reasonable expectation")
    has("bg_fool", "fool the public")
    # ex:credibility-bias
    E, P = EX, points()
    k = k_of()
    assert np.isclose(k, 2 / 3)
    said("设 $\\alpha=0.5$，$u^{n}=6\\%$，决策者想要的失业率 $k\\,u^{n}=4\\%$，即 $k=2/3$，$\\chi=1$", E["alpha"], E["un"],
         E["target"], 2, 3, E["chi"])
    D, R, C = P["D"], P["R"], P["C"]
    chk("D: inflation, unemployment, loss", list(D), [4, 6, 20])
    chk("R", list(R), [0, 6, 4])
    chk("C", list(C), [0.8, 4.4, 0.8])
    said("$\\pi=(6-4)/(0.5\\times1)=4$，即 4\\%，失业 6\\%，损失 $(6-4)^{2}+1\\times4^{2}=20$", E["un"], E["target"],
         E["alpha"], E["chi"], D[0], D[0], D[1], E["un"], E["target"], E["chi"], D[0], D[2])
    said("（2）通胀为零，失业 6\\%，损失 $(6-4)^{2}=4$", R[1], E["un"], E["target"], R[2])
    said("$\\pi=(0.5\\times2+0)/(1+0.25)=0.8$，失业 $6-0.8/0.5=4.4$，损失 $0.4^{2}+0.8^{2}=0.8$", E["alpha"],
         E["un"] - E["target"], 0, 1, E["alpha"] ** 2, C[0], E["un"], C[0], E["alpha"], C[1], C[1] - E["target"], C[0],
         C[2])
    assert C[2] < R[2] < D[2]                                                     # 食言最小，规则次之，相机抉择最大
    said("经济停在损失为 20 的那一点", D[2])
    said("与 45 度线交于相机抉择的均衡 D", 45)
    said("两条短期菲利普斯曲线分别对应预期通胀 0 与 4\\%，虚线圆上的点损失相同，圆心在失业 4\\%、通胀 0", R[0], D[0],
         E["target"], 0)
    said("决策者给通胀无穷大的权重、给失业零权重，或把自然失业率看作最优（$k=1$）时", F["bg_fn19c"][1])
    has("bg_fn19c", "infinite weight to inflation", "zero weight to unemployment", "( k = 1)")
    has("bg_gold", "gold standard", "paper-money constitution")
    said("通胀为 $(1-k)u^{n}/(\\alpha\\chi)$，失业仍是自然率", 1)
    has("bg_rep", "long-term")
    has("bg_discount", "present value")
    has("bg_fragile", "reputational equilibrium amounts to a fragile approximation to the rules equilibrium")
    has("kp_congress", "Congress to legislate monetary and fiscal policy rules", "2-year delay")
    assert F["kp_congress"][0] == 2                                               # 两年以后才生效
    has("kp_simple", "simple and easily understood")
    has("bg_unrise", "natural unemployment rate rose significantly in the United States")
    said("美国的自然失业率在过去 10—15 年里显著上升", *F["bg_unrise"])
    has("bg_govt", "growth of government")
    has("kp_evil", "not that they are stupid or evil")
    said("只要 $k<1$、$\\chi$ 有限，偏差就在", 1)


def rogoff(F, Y, Q):
    has("bg_fn19a", "Discretion, e. g., could be maintained")
    has("bg_fn19b", "the principal (society) and its agent (the policy-maker)")
    has("ro_cover", "Number 230", "September 1983", "Kenneth Rogoff")
    has("df_ref_rogoff", "Quarterly Journal of Economics")
    has("cr_rogoff", "Commitment to an Intermediate Monetary Target")
    said("1983 年 9 月的工作论文讨论了同一个问题，1985 年发表于《经济学季刊》", F["ro_cover"][1],
         month("ro_cover", "September"), F["df_ref_rogoff"][0])
    has("ro_conservative", "does not minimize the social loss function")
    has("ro_toolittle", "never optimal")
    has("ro_eq21", "(χ+ε)")
    has("ro_greater", "greater relative weight on inflation stabilization than society does")
    has("ro_thm1", "0 < ε^min < ∞")
    has("ro_optimal", "greater, but not infinitely greater")
    said("罗戈夫的定理 1 说", F["ro_optimal"][0])
    assert F["ro_thm1"][0] == F["ro_optimal"][0]
    has("ro_distort", "this distorts the monetary authorities' responses to unanticipated shocks")
    # ex:credibility-rogoff
    E = EX
    said("供给冲击的标准差 $\\sigma$ 为 1 个百分点", SIGMA)
    said("（1）行长与社会一样，$\\chi'=1$", E["chi"])
    first = (1 - k_of()) ** 2 * E["un"] ** 2 * (1 + E["chi"] / (E["alpha"] ** 2 * 1.0))
    second = SIGMA ** 2 * (E["alpha"] ** 2 + E["chi"]) / (1 + E["alpha"] ** 2) ** 2
    assert np.isclose(first + second, expected_loss(1.0))
    said("（1）第一项 $4\\times(1+1/0.25)=20$，第二项 $(0.25+1)/1.25^{2}=0.8$，合计 20.8", ((1 - k_of()) * E["un"]) ** 2,
         1, E["chi"], E["alpha"] ** 2, first, E["alpha"] ** 2, 1, 1 + E["alpha"] ** 2, second, expected_loss(1.0))
    inf = expected_loss(np.inf)
    said("（2）第一项趋于 4，第二项趋于 $1/0.25=4$，合计 8", ((1 - k_of()) * E["un"]) ** 2, 1, E["alpha"] ** 2,
         SIGMA ** 2 / E["alpha"] ** 2, inf)
    assert np.isclose(expected_loss(1e9), inf, atol=1e-6)
    x, L = optimum()
    said("最优的 $\\chi'$ 约为 5.8，期望损失约为 6.04", x, L)
    mean_pi = bias(chi=x)
    said("这时平均通胀约 0.69\\%", mean_pi)
    r_opt, r_one, r_rule = responses(x), responses(1.0), responses(np.inf)
    said("冲击每 1 个百分点，通胀变 0.41 个百分点，失业变 1.18 个百分点；$\\chi'=1$ 时是 0.8 与 0.4，严格的规则下是 0 与 2",
         SIGMA, *r_opt, 1, *r_one, *r_rule)
    said("$\\chi'=1$ 是与社会相同的行长", E["chi"])
    said("(b) 供给冲击每 1 个百分点引起的通胀与失业的变化", SIGMA)
    said("$(1-k)u^{n}/(\\alpha\\chi')$，例题里约 0.69\\%", 1, mean_pi)
    said("例题里每 1 个百分点的冲击，失业变 2 个百分点", SIGMA, r_rule[1])
    said("例题里是 0.41 与 1.18 个百分点", *r_opt)
    said("$\\sigma^{2}=0$，式~\\eqref{eq:credibility-rogoff}的第二项消失", 0)
    has("ro_commit", "rewards and punishments", "integrity and dedication as a public servant")
    has("ro_loudly", "how loudly")
    has("df_rogoff", "no goal independence", "full instrument independence")
    has("df_note", "September 1994")
    said("Debelle 与 Fischer 1994 年区分了两种独立", F["df_note"][0])
    has("df_goal", "free to set the final goals")
    has("df_instr", "free to choose the means")


def volcker_section(F, Y, Q):
    has("ft_date1120", "November 20, 1979")
    said("1979 年 10 月 6 日以后，联邦公开市场委员会改为控制准备金", F["ft_date1006"][1], 10, F["ft_date1006"][0])
    said("11 月 20 日，沃尔克在委员会上说", month("ft_date1120", "November"), F["ft_date1120"][0])
    has("ft_stick", "CHAIRMAN VOLCKER.", "When I appear in public or in private")
    has("ft_song", "in terms of the money supply but that doesn't mean interest rates can't come down")
    has("ft_press", "a member of the Washington economic press", "What do you mean by changing policy?")
    has("gk_fomc", "acquiring credibility for low inflation was central to the success of their disinflation")
    V = erp()
    said("按年平均，联邦基金利率 1979 年约为 11.2\\%，1981 年升到约 16.4\\%", 1979, V.loc[1979, "fedfunds_pct"], 1981,
         V.loc[1981, "fedfunds_pct"])
    assert V.loc[1980, "real_gdp_pct"] == 0                                       # 没有增长
    said("实际 GDP 1980 年没有增长，1982 年下降 1.9\\%", 1980, 1982, V.loc[1982, "real_gdp_pct"])
    assert V.loc[1982, "real_gdp_pct"] < 0
    said("失业率 1982 年升到 9.7\\%", 1982, u(1982))
    assert u(1982) == V["unemp_pct"].max()
    said("消费物价的涨幅从 1980 年的 13.5\\% 降到 1983 年的 3.2\\%", 1980, cpi(1980), 1983, cpi(1983))
    has("bis_decisive", "contributed decisively", "second half of 1982")
    said("国际清算银行 1985 年说，货币政策对 1979 年以后通胀的成功下降起了决定性的作用，所以 1982 年下半年放松时",
         F["bis_title"][2], *F["bis_decisive"])
    # Figure credibility_volcker
    said("美国 1977—1985 年的反通胀", V.index.min(), V.index.max())
    assert V.loc[1984, "tsy10_pct"] > 12
    said("通胀 1983 年已降到 3.2\\%，十年期收益率 1984 年仍在 12\\% 以上", 1983, cpi(1983), 1984, 12)
    said("数据：2000 年的《总统经济报告》，表 B-40、B-62 与 B-71", 2000, 40, 62, 71)
    for name in (US, USB):
        assert "February 2000" in data_meta(name)["source"]
    for words in ("B-40", "B-62"):
        assert words in data_meta(USB)["source"]
    assert "B-71" in data_meta(US)["source"]
    G = F["gk_rates"]
    said("通胀从 1981 年初的 10\\% 以上降到 1982 年年中的 6\\% 以下", G[1], G[0], G[3], G[2])
    said("十年期国债收益率却从 13\\% 左右升到 14\\% 以上", G[4], G[5])
    has("gk_rates", "10-year bond rate actually increased")
    has("gk_expect", "financial markets")
    real = V.loc[1984, "tsy10_pct"] - cpi(1984)
    said("按年平均，1984 年十年期国债收益率约为 12.4\\%，消费物价只涨了 4.3\\%，两者相差约 8.1 个百分点", 1984,
         V.loc[1984, "tsy10_pct"], cpi(1984), real)
    for y in (1983, 1984, 1985):
        assert V.loc[y, "tsy10_pct"] > V.loc[y, "fedfunds_pct"] and V.loc[y, "tsy10_pct"] > cpi(y) + 5
    said("1983—1985 年十年期收益率一直高于联邦基金利率", 1983, 1985)
    # ex:credibility-volcker
    X, X2 = volcker(), volcker(VOLCKER["un2"])
    y0, y1 = VOLCKER["years"]
    said("与奥肯的系数 3.2，自然失业率取 6\\%", VOLCKER["okun"], VOLCKER["un"])
    said("取 1980—1984 年，与下文 Ball 的季度窗口大致对齐", y0, y1)
    has("df_t1us", "1980:I–1984:III")
    said("这几年的失业率依次是 7.1\\%、7.6\\%、9.7\\%、9.6\\% 与 7.5\\%，消费物价的涨幅从 1980 年的 13.5\\% 降到 1984 年的 "
         "4.3\\%", *[u(y) for y in range(y0, y1 + 1)], y0, cpi(y0), y1, cpi(y1))
    said("（2）自然失业率若是伯恩斯说的 5.5\\%", F["pj_55"][0])
    assert VOLCKER["un2"] == F["pj_55"][0]
    ex = [round(u(y) - VOLCKER["un"], 1) for y in range(y0, y1 + 1)]
    said("$1.1+1.6+3.7+3.6+1.5=11.5$ 个百分点·年，产出累计少了一年产出的 $3.2\\times11.5=36.8\\%$", *ex, X["excess"],
         VOLCKER["okun"], X["excess"], X["lost"])
    said("通胀降了 $13.5-4.3=9.2$ 个百分点，牺牲率是 $36.8/9.2=4.0$", cpi(y0), cpi(y1), X["fall"], X["lost"], X["fall"],
         X["ratio"])
    said("每年多出 0.5 个百分点，累计 14.0 个百分点·年，产出少了 $3.2\\times14.0=44.8\\%$，牺牲率约为 "
         "$44.8/9.2\\approx4.9$", VOLCKER["un"] - VOLCKER["un2"], X2["excess"], VOLCKER["okun"], X2["excess"], X2["lost"],
         X2["lost"], X2["fall"], X2["ratio"])
    # Chapter 44's numbers (EVENTS) and the comparison
    said("这个数比\\chref{ch:naturalrate}里奥肯的平均数 10 小得多，也小于那里教学例子的 6.4", 10, 6.4)
    said("它介于 Gordon 与 King 1982 年算出的不贴现牺牲率 3.0 与贴现牺牲率 4.3 之间", 1982, 3.0, 4.3)
    # the book's ratio is undiscounted: it lies between Gordon and King's undiscounted 3.0 and discounted 4.3 (Ch 44)
    assert X["ratio"] < 6.4 < 10 and 3.0 < X["ratio"] < 4.3
    O = F["gk_okun"]
    has("gk_okun", "Great Contraction", "below capacity")
    said("沃尔克压下的 6 个百分点通胀若带来一场四年的衰退，产出要平均低于产能 9\\%—27\\%", O[1], O[2], O[3])
    assert O[0] == 4 and np.isclose(O[2] * O[0], O[4]) and np.isclose(O[3] * O[0], O[5])   # 四年 × 9—27 = 36—108
    said("累计的损失是 36\\%—108\\%", O[4], O[5])
    has("gk_20", "Okun's predictions", "traditional calculations")
    said("累计的产出损失约为 20\\%", F["gk_20"][0])
    T1 = F["df_t1us"]
    has("df_t1head", "Estimates of the Sacrifice Ratio", "Output Loss of GDP (%)")
    has("df_t1src", "taken from Ball (1993)")
    said("Debelle 与 Fischer 引用 Ball 的估计，1980 年第一季度到 1984 年第三季度，美国损失了 GDP 的 16.2\\%", T1[0], T1[1],
         T1[3])
    assert np.isclose(T1[3] / T1[5], T1[6], atol=0.005)                             # Ball's ratio, as printed
    said("通胀降了 8.83 个百分点，牺牲率是 1.83", T1[5], T1[6])
    mixed1, mixed2 = X["lost"] / T1[5], T1[3] / X["fall"]
    said("用 Ball 的通胀降幅、本书的产出损失，牺牲率是 4.2；用本书的通胀降幅、Ball 的产出损失，是 1.8", mixed1, mixed2)
    assert abs(mixed1 - X["ratio"]) < abs(mixed2 - X["ratio"])                       # 差别主要在产出损失
    has("fd_president", "never directly expressed this disapproval to him")
    has("bis_bulk", "appreciation of the dollar")
    B = F["bis_traded"]
    said("到 1985 年 3 月的 10 个月里，工业生产几乎没变", B[1], month("bis_traded", "March") , B[0])
    said("国际清算银行 1985 年说，美元升值大大削弱了", F["bis_title"][2])
    said("\\chref{ch:naturalrate}说过，1979—1982 年失业率升得最多的是黑人与青年", 1979, 1982)
    has("bis_60", "January 1980", "early March 1985", "real effective exchange rate")
    D6, D1 = F["bis_60"], F["bis_100"]
    said("从 1980 年 1 月到 1985 年 3 月初，美元的实际有效汇率上升了将近 60\\%，美国 1984 年的经常账户赤字达到 1000 亿美元",
         D6[0], month("bis_60", "January"), D6[1], month("bis_60", "March"), D6[2], D1[0], D1[1] * 1e9)
    has("bis_100", "$100 billion")
    has("bis_contro", "controversial")
    has("bis_invest", "tax-cutting and supply-side policies")
    has("bis_others", "interest rates", "fiscal deficit")
    has("bis_structural", "budget deficit")
    has("bis_spec", "self-perpetuating force")


def design(F, Y, Q):
    A = F["bb_act"]
    has("bb_act", "Vom 26. Juli 1957")
    said("联邦德国 1957 年 7 月 26 日的《德意志联邦银行法》", A[3], month("bb_act", "Juli"), A[2])
    has("bb_s3", "die Währung zu sichern")
    said("第 12 条规定，联邦银行在不妨碍这一任务的前提下", F["bb_s12h"][0])
    has("bb_s12a", "die allgemeine Wirtschaftspolitik der Bundesregierung zu unterstützen")
    has("bb_s12b", "von Weisungen der Bundesregierung unabhängig")
    said("第 13 条规定，联邦政府的成员有权参加中央银行理事会的讨论", F["bb_s13h"][0])
    has("bb_s13", "kein Stimmrecht", "zwei Wodten")
    has("bb_organ", "Organ des Staates")
    has("bb_new", "Bank deutscher Länder")
    has("bb_unbequem", "im Einklang miteinander handeln")
    said("联邦银行在 1957 年的年报里说", A[1])
    said("按世界发展指标，1960—1989 年，联邦德国的消费物价平均每年上涨 3.4\\%，美国 5.0\\%", 1960, 1989,
         wmean("DEU", 1960, 1989), wmean("USA", 1960, 1989))
    # the case: New Zealand
    M = F["mp_dates"]
    said("\\begin{case}{新西兰 · 1989—1995 · 储备银行法}", M[1], F["mp_ceiling"][1])
    has("mp_first", "first country to adopt formal inflation targeting")
    said("1989 年的《新西兰储备银行法》由政府 5 月 4 日提交议会，12 月 15 日通过，1990 年 2 月 1 日生效", M[1],
         month("mp_dates", "May"), M[0], month("mp_dates", "December"), M[2], M[4], month("mp_dates", "February"), M[3])
    said("法律第 8 条给储备银行的法定目标", F["mp_s8"][0])
    has("mp_s8", "stability in the general level of prices")
    has("mp_pta1", "Policy Targets Agreement")
    has("mp_dismissal", "possible dismissal")
    has("mp_480", "Cumulative inflation (on a CPI basis)")
    has("mp_480_src", "(Nicholl and Archer 1992, p. 118)")
    said("他们引 Nicholl 与 Archer 的话说，按消费物价计，1974—1988 年（含两端）的累计通胀是 480\\%", *F["mp_480"])
    said("按世界发展指标，从 1975 年到立法的 1989 年，新西兰的消费物价平均每年上涨 12.7\\%", 1975, 1989,
         wmean("NZL", 1975, 1989))
    assert M[1] == 1989                                                             # 立法的 1989 年
    assert F["mp_480"][:2] == [1974, 1988]                                         # the WDI years: one later (annual
    S = F["mp_17"]                                                                 # rates of 1975-1989 compound 1974-)
    has("mp_17", "first PTA in March 1990", "almost 17 percent at the beginning of 1985", "within the 5 percent range")
    said("1990 年 3 月签第一份协议时，储备银行已把基础通胀从 1985 年初的将近 17\\% 压到 5\\% 左右", S[0],
         month("mp_17", "March"), S[3], S[2], S[4])
    P = F["mp_pta02"]
    has("mp_pta02", "within the 0 to 2 percent range", "year ending December 1992")
    said("第一份协议 1990 年 3 月 2 日签订，规定到 1992 年 12 月为止的一年里，年通胀要落在 0—2\\% 的区间", P[1],
         month("mp_pta02", "March"), P[0], P[4], month("mp_pta02", "December"), P[2], P[3])
    assert F["mp_pta_signed"] == P[:2]
    E_ = F["mp_election"]
    has("mp_election", "extending the disinflation process by one year", "National (right) Government")
    said("同年 10 月 29 日大选，新上台的国民党政府 12 月 19 日与储备银行签了新协议", month("mp_election", "October"), E_[0],
         month("mp_election", "December"), E_[2])
    assert E_[1] == P[1]                                                           # 同年
    has("mp_defer", "deferred the target date by one year")
    has("mp_lloyd1", "made clearly at the political level")
    has("mp_lloyd2", "override provision")
    said("Mishkin 与 Posen 引储备银行自己的话（Lloyd 1992）说", F["mp_lloyd2"][0])
    has("mp_lloyd2", "if required")
    has("mp_ceiling", "exceed the 2 percent target ceiling")
    has("mp_full", "Governor Brash")
    has("mp_resign", "Finance Minister Birch backed him")
    said("1995 年目标被突破", F["mp_ceiling"][1])
    has("mp_notauto", "not automatic")
    said("按世界发展指标，1991—1995 年新西兰的消费物价平均每年上涨 2.1\\%", 1991, 1995, wmean("NZL", 1991, 1995))
    # Figure credibility_wdi
    W = wdi()
    said("联邦德国、美国与新西兰的消费物价涨幅，1960—1995 年", W.index.min(), W.index.max())
    assert (W["DEU"] < W["USA"]).sum() > len(W) / 2                                  # 多数年份低于美国
    band = int(P[4]) + 1                                                                  # the target date deferred a year
    said("(b) 新西兰 1990 年签第一份政策目标协议；浅色带是 0—2\\% 的目标区间，按推迟一年后的期限从 1993 年画起，1995 年超出",
         P[1], P[2], P[3], band, F["mp_ceiling"][1])
    assert W.loc[1995, "NZL"] > P[3] and all(P[2] <= W.loc[y, "NZL"] <= P[3] for y in range(band, 1995))
    # goal and instrument independence
    has("df_goal", "goal independence")
    has("df_instr", "instrument independence")
    has("df_fed", "vague mandate")
    has("df_nz", "contract")
    has("df_theories", "should not have goal independence")
    said("\\cmprow{1994 年的例子}", F["df_note"][0])
    has("df_bbk", "maintain the value of the currency")
    has("df_account", "very little accountability")
    said("拉斯明斯基 1961 年提出两条原则", int(re.search(r"冲突在 (\d{4}) 年到了顶点", chapter("ch37_mundell")).group(1)))


def debate(F, Y, Q):
    has("gk_standard", "fairly standard")
    has("gk_notcred", "not credible", "temporary")
    has("df_credible", "inflationary shocks")
    has("df_surprise", "higher than that")
    T1, T2 = F["df_t1us"], F["df_t1de"]
    has("df_t1de", "Germany 1981:I–1986:III")
    said("联邦德国 1981 年第一季度到 1986 年第三季度的牺牲率是 3.56，美国 1980 年第一季度到 1984 年第三季度是 1.83", T2[0],
         T2[1], T2[6], T1[0], T1[1], T1[6])
    assert T2[6] > T1[6]                                                           # 德国的代价竟比美国高
    has("df_positive", "statistically significant", "GMT Index")
    said("他们还说，1962 年以来各国衰退的产出损失", F["df_positive"][1])
    has("wa_title", "FRBSF WEEKLY LETTER")
    has("wa_author", "Carl E. Walsh")
    said("Walsh 1994 年在旧金山联邦储备银行的通讯里介绍，Alesina 与 Summers 1993 年研究了 16 个主要工业经济体",
         F["wa_title"][3], F["wa_as16"][1], F["wa_as16"][0])
    has("wa_unrelated", "average unemployment")
    has("wa_nocost", "lower and less volatile inflation at no cost")
    has("wa_rank", "New Zealand having the least")
    said("新西兰最不独立（1989 年改革以前）", F["wa_rank"][1])
    assert F["wa_rank"][1] == F["mp_dates"][1]
    said("按世界发展指标，1960—1989 年瑞士的消费物价平均每年上涨 3.8\\%，新西兰 8.8\\%", 1960, 1989, wmean("CHE", 1960, 1989),
         wmean("NZL", 1960, 1989))
    has("df_free", "free lunch")
    has("wa_before", "larger set of countries")
    has("wa_confirm", "larger sample of countries", "average growth or its volatility")
    has("wa_cwn", "no correlation")
    said("覆盖 24 个国家", F["wa_cwn"][1])
    has("wa_boj", "Ministry of Finance")
    has("wa_boj2", "slightly above the average")
    said("因为它 20 年来像最独立的中央银行那样", F["wa_boj2"][0])
    has("df_hall", "IG Metall")
    for d_ in tex_text().split("\\subsubsection{")[1:]:
        assert "至今没有定论" in d_.split("\\begin{deeper}")[0][-60:], d_[:30]


def deeper(F, Y, Q):
    has("ro_clear", "cleared with the author")
    has("fd_clear", "cleared with the author")
    has("bg_ccm", "Credit and Capital Markets, Volume 52, Issue 4")
    said("巴罗与戈登读的是 2019 年《信贷与资本市场》的开放获取重印本", F["bg_2019"][0])
    has("bg_license", "OPEN ACCESS")
    said("重印本的式 (1) 漏印了系数 $\\alpha$，式 (8)—(10) 里都有", F["bg_eq1"][0], F["bg_eq8"][0], F["bg_eq10"][0])
    said("罗戈夫 1985 年发表的版本没有取得", F["df_ref_rogoff"][0])
    assert "Intermediate" in Q["cr_rogoff"] and "Intermediate" not in Q["df_ref_rogoff"]
    has("df_t1head", "Length (Quarters)")
    said("Debelle 与 Fischer 表 1 的期间与“长度（季度）”一栏对不上", F["df_t1head"][0])
    T1, T2 = F["df_t1us"], F["df_t1de"]
    quarters = lambda T: 4 * (T[1] - T[0]) + 3                                      # noqa: E731  第一季度到第三季度，含两端
    assert (quarters(T1), quarters(T2)) == (19, 23) and T1[2] != quarters(T1) and T2[2] != quarters(T2)
    said("美国一行写的是 1980 年第一季度到 1984 年第三季度，长度却是 15 个季度，按期间算是 19 个", T1[0], T1[1], T1[2],
         quarters(T1))
    said("联邦德国一行写的是 1981 年第一季度到 1986 年第三季度，长度是 26 个季度，按期间算是 23 个", T2[0], T2[1], T2[2],
         quarters(T2))
    has("gk_reprint", "Reprinted with permission from Elsevier")
    said("Alesina 与 Summers（1993）、Ball（1993）与 Hall（1994）", F["wa_as16"][1], F["df_t1src"][0], F["df_hall"][0])
    said("联邦德国 1957 年的法律读的是联邦银行 1957 年年报的附件 7", F["bb_act"][3], F["bb_act"][1], F["bb_act"][0])
    vg = int(re.search(r"Volcker and Gyohten, (\d{4})", Q["fd_president"]).group(1))
    assert f"Volcker and Gyohten, {vg}" in Q["fd_early"]
    said("对 1979 年 9—10 月的叙述多处依据 Volcker 与 Gyohten 1992 年的回忆录", 1979, 9, 10, vg)
    has("loc_gordon", "(David B. Gordon)")
    has("gnd_gordon", "Clemson University")
    has("bg_clemson", "David B. Gordon, Clemson University")


def legacy(F, Y, Q):
    N = F["nb_date"]
    has("nb_date", "11 October 2004", "Finn E. Kydland")
    said("2004 年 10 月 11 日，瑞典皇家科学院把当年的经济学奖授予基德兰德与普雷斯科特", N[1], month("nb_date", "October"),
         N[0])
    assert F["gnd_kydland_prize"][0] == N[1]
    has("nb_for", "time consistency of economic policy")
    has("nb_shift", "institutions")
    has("nbc_quote", "You are allowed to quote")
    said("\\chref{ch:greekroman}里奥勒良 274 年的改革", 274)
    said("Cannan 1919 年说，无限制地创造货币的权力本不该交给任何机构", 1919)
    said("卢卡斯 1976 年说，把决策权交给某个人或某个团体", 1976)


def takeaways(F, Y, Q):
    X = volcker()
    said("巴罗与戈登把它写成 $\\pi=(1-k)u^{n}/(\\alpha\\chi)$", 1)
    said("沃尔克的反通胀按奥肯的系数与 6\\% 的自然率算，牺牲率约为 4，比奥肯的 10 小得多；Ball 的估计是 1.83", VOLCKER["un"],
         X["ratio"], 10, F["df_t1us"][6])
    said("联邦德国 1957 年的法律让联邦银行不受政府指示；新西兰 1989 年的法律只给工具独立", F["bb_act"][3], F["mp_dates"][1])


def selfcheck(F, Y, Q):
    E = EX
    said("按\\exref{ex:credibility-bias}的参数，若 $\\chi=2$", 2)
    said("若社会把自然失业率看作最优，$k=1$", 1)
    said("公众预期 4\\% 时，决策者若把通胀定为 0", bias(), 0)
    said("$\\alpha=0.5$，$\\chi'=2$，供给冲击为 1 个百分点时", E["alpha"], 2, 1)
    said("若奥肯的系数是 2 而不是 3.2", VOLCKER["okun2"], VOLCKER["okun"])
    V = erp()
    said("1984 年十年期国债收益率是 12.44\\%，消费物价上涨 4.3\\%", 1984, V.loc[1984, "tsy10_pct"], cpi(1984))
    b2 = bias(chi=2.0)
    said("\\item $2/(0.5\\times2)=2$，即 2\\%。", E["un"] - E["target"], E["alpha"], 2, b2, b2)
    assert np.isclose(bias(k=1.0), 0)
    said("\\item 0。$k=1$ 时", 0, 1)
    u0 = unemployment(0.0, bias())
    said("\\item $6+4/0.5=14$，即 14\\%，损失 $(14-4)^{2}=100$。", E["un"], bias(), E["alpha"], u0, u0, u0, E["target"],
         loss(u0, 0.0))
    r2 = responses(2.0)
    said("\\item 通胀变 $1/(1+0.25\\times2)\\approx0.67$ 个百分点，失业变 $0.5\\times2/1.5\\approx0.67$ 个百分点。", 1, 1,
         E["alpha"] ** 2, 2, r2[0], E["alpha"], 2, 1 + E["alpha"] ** 2 * 2, r2[1])
    X2 = volcker(okun=VOLCKER["okun2"])
    said("\\item $2\\times11.5/9.2=2.5$。", VOLCKER["okun2"], X2["excess"], X2["fall"], X2["ratio"])
    said("\\item 约 8.1\\%。", V.loc[1984, "tsy10_pct"] - cpi(1984))


def ending(F, Y, Q):
    said("回到 1979 年 9 月的贝尔格莱德", F["pj_fwd"][2], month("pj_fwd", "September"))
    has("pj_rout", "inflationary psychology")
    has("pj_drastic", "fairly drastic therapy")
    has("pj_program", "four parts", "constitutional amendment")
    has("pj_third", "binding endorsement of restrictive monetary policies")
    has("pj_gradualism", "gradualism")
    lag = (dt.date(1979, 10, int(F["ft_date1006"][0])) - dt.date(1979, 9, int(F["pj_fwd"][1]))).days
    said("6 天以后，沃尔克冒了这个险", lag)
    assert tex_text().rstrip().endswith("（本书的解读）。" + NEXT)
    assert f"\\guidequestion{{{NEXT}}}" in chapter("ch50_budget")


def figures_data() -> None:
    """What the figures and their captions assert of their data."""
    P = points()
    assert P["C"][2] < P["R"][2] < P["D"][2]
    xs = np.geomspace(0.3, 300, 120)
    EL = np.array([expected_loss(x) for x in xs])
    x, L = optimum()
    assert EL.min() >= L - 1e-9 and xs[0] < x < xs[-1]
    assert expected_loss(np.inf) < expected_loss(1.0)
    V = erp()
    assert len(V) == 9
    W = wdi()
    assert W.values.min() > -1 and W.values.max() < 18
    print(f"ok the data of the figures: 3 points; {len(xs)} values of chi'; {len(V)} years of ERP; {len(W)} years of WDI")


# ---------------------------------------------------------------------------------------------------
# 5. The book
def lives(F) -> list[tuple[str, int | None, int | None, str, str, str]]:
    """The life dates: words, birth, death, row of the name, the name as that row prints it, the heading of the record
    (in the bibliography items loc49 and gnd49)."""
    return [("William McChesney Martin Jr.，1906—1998", F["loc_martin"][0], F["loc_martin"][1], "loc_martin",
             "Martin, William McChesney, Jr.", "Martin, William McChesney, Jr., 1906--1998"),
            ("G. William Miller，1925—2006", F["loc_miller"][0], F["loc_miller"][1], "loc_miller", "Miller, G. William",
             "Miller, G. William (George William), 1925--2006"),
            ("Charles L. Schultze，1924—2016", F["loc_schultze"][1], F["loc_schultze"][3], "loc_schultze",
             "Charles L. Schultze", "Schultze, Charles L."),
            ("Finn E. Kydland，1943 年生", F["gnd_kydland"][0], None, "loc_kydland", "Kydland, Finn E.",
             "Kydland, Finn E."),
            ("Edward C. Prescott，1940—2022", F["loc_prescott"][1], F["loc_prescott_d"][1], "loc_prescott",
             "Edward Christian Prescott", "Prescott, Edward C."),
            ("Robert J. Barro，1944 年生", 1900 + F["loc_barro"][3], None, "loc_barro", "Robert J. Barro",
             "Barro, Robert J."),
            ("David B. Gordon，生卒年未详", None, None, "loc_gordon", "David B. Gordon", "Gordon, David B."),
            ("Kenneth S. Rogoff，1953 年生", F["loc_rogoff"][2], None, "loc_rogoff", "Kenneth S. Rogoff",
             "Rogoff, Kenneth S."),
            ("Jimmy Carter，1924—2024", F["loc_carter"][0], F["loc_carter"][1], "loc_carter", "Carter, Jimmy",
             "Carter, Jimmy, 1924--2024"),
            ("Donald T. Brash，1940 年生", F["loc_brash"][2], None, "loc_brash", "Brash, Donald T.", "Brash, Donald T.")]


# the life dates other chapters give (checked there against their records): words, chapter
OTHER_LIVES = [("伯恩斯（Arthur F. Burns，1904—1987）", "ch46_floating"),
               ("沃尔克（Paul A. Volcker，1927—2019）", "ch45_monetarism")]
# what other chapters tell: (words of this chapter, chapter where it is told, words there)
EVENTS = [("用沃尔克反通胀（1979—1982）估算牺牲率", "ch44_naturalrate", "沃尔克 1979—1982 年的反通胀实际付出了多少"),
          ("那次会议的经过，\\chref{ch:monetarism}已经讲过", "ch45_monetarism", "1979 年 10 月 6 日是星期六。联邦公开市场委员会这天开会"),
          ("改为控制准备金", "ch45_monetarism", "美国 1979 年 10 月改为控制准备金"),
          ("本书用\\chref{ch:naturalrate}的式~\\eqref{eq:naturalrate-curve}", "ch44_naturalrate",
           "\\pi_t=\\pi^{e}_t-\\alpha\\,(u_t-u^{n}) .\\label{eq:naturalrate-curve}"),
          ("用式~\\eqref{eq:oil-curve}代替式~\\eqref{eq:naturalrate-curve}", "ch47_oil",
           "\\pi_t=\\pi^{e}_t-\\alpha\\,(u_t-u^{n})+\\varepsilon_t .\\label{eq:oil-curve}"),
          ("用\\chref{ch:naturalrate}的式~\\eqref{eq:naturalrate-sacrifice}与奥肯的系数 3.2", "ch44_naturalrate",
           "失业率每高出 1 个百分点，产出约少 3.2\\%"),
          ("用\\chref{ch:naturalrate}的式~\\eqref{eq:naturalrate-sacrifice}", "ch44_naturalrate",
           "\\sum_{t=1}^{T}(u_t-u^{n})=\\frac{\\pi_0-\\pi_T}{\\alpha} .\\label{eq:naturalrate-sacrifice}"),
          ("里奥肯的平均数 10 小得多", "ch44_naturalrate", "奥肯的估计在一年 GNP 的 6\\% 到 18\\% 之间，平均 10\\%"),
          ("也小于那里教学例子的 6.4", "ch44_naturalrate", "牺牲率是$38.4/6=6.4$"),
          ("介于 Gordon 与 King 1982 年算出的不贴现牺牲率 3.0 与贴现牺牲率 4.3 之间", "ch44_naturalrate", "Gordon 与 King 1982 年把牺牲率定义为"),
          ("介于 Gordon 与 King 1982 年算出的不贴现牺牲率 3.0 与贴现牺牲率 4.3 之间", "ch44_naturalrate",
           "不贴现的牺牲率是 3.0，贴现以后是 4.3"),
          ("1979—1982 年失业率升得最多的是黑人与青年", "ch44_naturalrate",
           "从 1979 年到 1982 年，全体的失业率升了 3.9 个百分点，黑人升了 6.6 个（本书的计算）。青年升了 7.1 个"),
          ("用\\chref{ch:naturalrate}的话说，这等于把自然失业率估低了", "ch44_naturalrate", "\\label{ch:naturalrate}"),
          ("高利率对拉丁美洲的债务意味着什么，留到\\chref{ch:latamdebt}再讲", "ch51_latamdebt", "美国加息怎样把拉美拖进十年停滞？"),
          ("拉斯明斯基 1961 年提出两条原则，通常情况下货币政策由银行负责，政府若不赞成，有权利也有责任指示银行", "ch37_mundell",
           "8 月 1 日，拉斯明斯基发表声明，提出两条原则"),
          ("政府若不赞成，有权利也有责任指示银行", "ch37_mundell",
           "“政府若不赞成银行正在执行的货币政策，它有权利也有责任指示银行执行什么政策”"),
          ("通胀目标怎样同利率规则合在一起，留到\\chref{ch:consensus}再讲", "ch55_consensus", "一条利率规则怎样同时稳住通胀与产出？"),
          ("\\chref{ch:medieval}里奥雷姆说，君主若有权作一次货币变更并从中取利，同理也就可以作更大的变更", "ch11_medieval",
           "“如果君主有权作一次简单的货币变更并从中取利，同理，他也可以作更大的变更，取更大的利。”"),
          ("\\chref{ch:greekroman}里奥勒良 274 年的改革", "ch07_greekroman", "274 年，奥勒良（Aurelian）发行了新币"),
          ("\\chref{ch:qinhan}里王莽的宝货", "ch08_qinhan", "\\section{王莽的宝货}"),
          ("\\chref{ch:songming}里明代的宝钞", "ch12_songming", "明宝钞"),
          ("\\chref{ch:finrevolution}说，让违约或通胀的代价落在决定者身上，是后来中央银行独立与财政规则的出发点", "ch15_finrevolution",
           "让违约或通胀的代价落在决定者身上，是后来中央银行独立与财政规则的出发点"),
          ("Cannan 1919 年说，无限制地创造货币的权力本不该交给任何机构，可交给英格兰银行，也比交给政府本身好得多", "ch19_bullion",
           "Cannan 1919 年写道，无限制地创造货币的权力，任何社会都不应当交给任何机构"),
          ("也比交给政府本身好得多", "ch19_bullion", "“与把它交给政府本身的现代办法相比，要好得多”"),
          ("\\chref{ch:intro}把这叫作闭合，中央银行管住通胀、财政迟早调整盈余，是货币主导", "ch01_intro",
           "一种闭合方式是中央银行管住通胀，财政当局迟早要调整盈余，债务由未来的税收来还，这叫货币主导"),
          ("是\\chref{ch:budget}与\\chref{ch:fiscaldominance}的题目", "ch75_fiscaldominance", "债务很高时，物价由谁决定？"),
          ("卢卡斯 1976 年说，把决策权交给某个人或某个团体，未必不如规则，只是无法用经验证实（\\chref{ch:ratex}）", "ch48_ratex",
           "卢卡斯说过，把决策权交给某个人或某个团体，未必不如规则，只是无法用经验证实"),
          ("卢卡斯 1976 年说", "ch48_ratex", "卢卡斯 1976 年说，似乎没有理论上的论据能排除这种可能"),
          ("把\\chref{ch:oil}的供给冲击加进来", "ch47_oil", "\\label{ch:oil}"),
          (NEXT, "ch50_budget", f"\\guidequestion{{{NEXT}}}")]
# the chapters this one names, and where their labels are
LATER = {"ch:ratex": "ch48_ratex", "ch:monetarism": "ch45_monetarism", "ch:naturalrate": "ch44_naturalrate",
         "ch:oil": "ch47_oil", "ch:latamdebt": "ch51_latamdebt", "ch:mundell": "ch37_mundell",
         "ch:consensus": "ch55_consensus", "ch:medieval": "ch11_medieval", "ch:greekroman": "ch07_greekroman",
         "ch:qinhan": "ch08_qinhan", "ch:songming": "ch12_songming", "ch:finrevolution": "ch15_finrevolution",
         "ch:bullion": "ch19_bullion", "ch:intro": "ch01_intro", "ch:budget": "ch50_budget",
         "ch:fiscaldominance": "ch75_fiscaldominance"}
# the chapters that point here
POINTERS = ("ch01_intro", "ch07_greekroman", "ch08_qinhan", "ch11_medieval", "ch12_songming", "ch15_finrevolution",
            "ch19_bullion", "ch37_mundell", "ch44_naturalrate", "ch45_monetarism", "ch46_floating", "ch47_oil",
            "ch50_budget", "ch51_latamdebt", "ch55_consensus", "ch60_euro")


def book(F, Q):
    """Life dates and what other chapters tell."""
    t = tex_text()
    L = lives(F)
    for words, born, died, name_row, name, heading in L:
        assert words in t, words
        assert name in Q[name_row], (name_row, Q[name_row])                     # the person of the record
        if born and died:
            assert f"{born:.0f}—{died:.0f}" in words, words
        elif born:
            assert words.endswith(f"{born:.0f} 年生"), words
        else:
            assert words.endswith("生卒年未详"), words
        COVERED.append(words)
    # the rows of each person come from one record (Kydland's birth from the GND; his name also in the LoC record)
    for a, b in (("loc_prescott", "loc_prescott_d"), ("loc_brash", "loc_brash_gov"), ("loc_miller", "loc_miller_note")):
        assert column("file")[a] == column("file")[b], (a, b)
    has("loc_prescott_d", "died Nov. 6", "He was 81")
    assert F["loc_prescott_d"][1] - F["loc_prescott"][1] - 1 == F["loc_prescott_d"][3]   # born in December: aged 81
    has("loc_schultze", "Dec. 12, 1924", "Sept. 27, 2016", "aged 91")
    assert F["loc_schultze"][3] - F["loc_schultze"][1] - 1 == F["loc_schultze"][4]        # born in December: aged 91
    has("loc_barro", "(b. 9-28-44)")
    has("loc_rogoff", "born Mar. 22, 1953")
    has("loc_brash", "1940-")
    has("gnd_kydland", "1943-12-01")
    assert not re.search(r"\d", Q["loc_kydland"]) and not re.search(r"\d", Q["gnd_gordon"])   # no dates in the records
    for words, ch in OTHER_LIVES:
        assert words in t and words in chapter(ch), (words, ch)
        COVERED.append(words)
    for here, ch, there_ in EVENTS:
        assert here in t, here
        assert there_ in chapter(ch) or there_ in (ROOT / "zh" / f"{ch}.tex").read_text(encoding="utf-8"), (ch, there_)
    named = set(re.findall(r"\\chref\{(ch:[^}]+)\}", t)) | set(re.findall(r"\\nameref\{(ch:[^}]+)\}", t))
    assert named == set(LATER), sorted(named ^ set(LATER))
    for label, ch in LATER.items():
        assert f"\\label{{{label}}}" in (ROOT / "zh" / f"{ch}.tex").read_text(encoding="utf-8"), (label, ch)
    for ch in POINTERS:
        assert re.search(r"\\(?:chref|ref|nameref)\{ch:credibility\}", chapter(ch)), ch
    print(f"ok {len(L) + len(OTHER_LIVES)} life dates, {len(EVENTS)} statements of other chapters, {len(LATER)} other "
          f"chapters named")


# the bibliography item of each document of the snapshots (the authority records: loc49 and gnd49)
ITEM_OF = {"pj1979img_49": "pj1979", "feds2005_49": "feds2005", "fomc19791006_49": "fomctr49",
           "fomc19791120_49": "fomctr49", "fra1977_49": "fra1977", "hh1978_49": "hh1978", "kp1977_49": "kp1977",
           "bg1983_49": "bg1983", "bg1983img_49": "bg1983", "rogoff230img_49": "rogoff1983", "df1994_49": "df1994",
           "dfimg_49": "df1994", "conf38_49": "df1994", "gk2005_49": "gk2005", "walsh1994_49": "walsh1994",
           "mp1997_49": "mp1997", "mp1997html_49": "mp1997", "bbk1957_49": "bbk1957", "bis1985_49": "bis1985",
           "nobel2004_49": "nobel2004", "nobelcopy_49": "nobel2004", "wdimeta_49": "wdi49", "wdicpi_49": "wdi49",
           "erpb3_49": "erp2000c", "erpb71_49": "erp2000c", "crossref_rogoff49": "rogoff1983"}
# the sources of each item whose pages it names (printed pages and PDF pages)
PAGES = {"pj1979": "pj1979img_49", "feds2005": "feds2005_49", "kp1977": "kp1977_49", "bg1983": "bg1983_49",
         "rogoff1983": "rogoff230img_49", "df1994": "df1994_49", "mp1997": "mp1997_49", "bbk1957": "bbk1957_49",
         "bis1985": "bis1985_49"}


def runs(ps) -> str:
    """'2、7、8、25、26' from page numbers: ranges joined by '—', two neighbours by '、'."""
    keys = sorted(set(ps))
    out, rs = [], []
    for p in keys:
        if rs and p == rs[-1][1] + 1:
            rs[-1][1] = p
        else:
            rs.append([p, p])
    for a, b in rs:
        out.append(f"{a}" if a == b else f"{a}{'、' if b == a + 1 else '—'}{b}")
    return "、".join(out)


def printed(*srcs: str) -> str:
    """The printed pages of the rows of the sources (their juan columns begin 'p. N' or 'pp. N-M')."""
    ps = []
    for r in _rows().itertuples():
        if r.file in srcs:
            m_ = re.match(r"pp?\. (\d+)(?:-(\d+))?\b", r.juan)
            if m_:
                ps += range(int(m_.group(1)), int(m_.group(2) or m_.group(1)) + 1)
    return runs(ps)


def pdf(*srcs: str) -> str:
    """The PDF pages of the rows of the sources."""
    ps = []
    for r in _rows().itertuples():
        if r.file in srcs:
            for a, b in re.findall(r"PDF pp?\. (\d+)(?:-(\d+))?", r.juan):
                ps += range(int(a), int(b or a) + 1)
    return runs(ps)


def block() -> tuple[str, dict[str, str], dict[str, str]]:
    """The bibliography block of Chapter 49, its items and all items of the bibliography."""
    bib = (ROOT / "references_zh.tex").read_text(encoding="utf-8")
    start = bib.index("% ---- 第 49 章")
    following = re.search(r"^% ---- 第 \d+ 章", bib[start + 1:], re.MULTILINE)
    end = start + 1 + following.start() if following else bib.index("\\end{thebibliography}")
    text = bib[start:end]
    assert bib.index("% ---- 第 48 章") < start
    items = {m_.group(1): m_.group(2) for m_ in re.finditer(r"\\bibitem\{([^}]+)\}(.*)", text)}
    allitems = {m_.group(1): m_.group(2) for m_ in re.finditer(r"\\bibitem\{([^}]+)\}(.*)", bib)}
    return text, items, allitems


def documents() -> dict[str, dict]:
    """Every document of the three snapshots of data/fetch/credibility49.py."""
    out = dict(meta()["sources"])
    for name in (US, WDI):
        for key, src in data_meta(name)["documents"].items():
            assert key not in out or out[key]["sha256"] == src["sha256"], key
            out[key] = src
    return out


def witnesses(F, Q):
    """The licences and the bibliography block of the chapter."""
    lic = meta()["license"]
    for rid in ("nbc_quote", "wdi_license", "bg_license", "gk_reprint", "fd_clear", "ro_clear"):
        assert re.search(r"\(rows? [^)]*\b" + rid + r"\b", lic), rid
    for rid in ("nbc_quote",):
        assert Q[rid] in lic, rid
    assert "OPEN ACCESS | Licensed under CC BY 4.0" in Q["bg_license"] and "'OPEN ACCESS | Licensed under CC BY 4.0'" in lic
    assert "License_Type CC BY-4.0" in Q["wdi_license"] and "'License_Type CC BY-4.0'" in lic
    for words in ("no photographs are used", "17 U.S.C. § 105", "JSTOR download", "used only to check",
                  "Elsevier's permission"):
        assert words in lic, words
    assert "License_Type CC BY-4.0" in data_meta(WDI)["license"]
    text, items, allitems = block()
    assert FETCH.replace("_", "\\_") in text or FETCH in text
    for n in ("credibility\\_facts", "credibility\\_us\\_1977\\_1985", "credibility\\_wdi"):
        assert n in text, n
    assert f"共 {len(items)} 条" in text
    unescape = lambda s: re.sub(r"\\([$%&_#~])", r"\1", re.sub(r"\\url\{([^}]*)\}", r"\1", s)).replace("--", "-")  # noqa: E731
    assert "License_Type CC BY-4.0" in unescape(items["wdi49"]) and "CC BY 4.0" in items["wdi49"]
    assert Q["nbc_quote"] in unescape(items["nobel2004"])
    assert "JSTOR" in items["kp1977"] and "只用来核对引文" in items["kp1977"]
    for key in ("pj1979", "rogoff1983"):
        assert "没有文字层" in items[key] and "pdftoppm" in items[key], key
    for key in ("bg1983", "df1994"):
        assert "页面图像" in items[key] and "pdftoppm" in items[key], key
    assert "CC BY 4.0" in items["bg1983"] and "Generated on" in items["bg1983"]
    assert "Elsevier" in items["gk2005"]
    for key in ("feds2005", "rogoff1983"):
        assert "征得作者同意" in items[key], key
    assert "公共数据" in items["loc49"] and "CC0" in items["gnd49"]
    assert "Intermediate Monetary Target, \\emph{Quarterly Journal of Economics}, 1985, 100(4)" in items["rogoff1983"]
    # every document is named by its URL and SHA-256 (the authority records by their URLs; the reprint of Barro and
    # Gordon, generated at each download, by the hash of the copy read)
    for key, s in documents().items():
        auth = key.startswith(("loc_", "gnd_"))
        item = ("loc49" if key.startswith("loc_") else "gnd49") if auth else ITEM_OF[key]
        assert unescape(s["url"]) in unescape(items[item]), key
        if not auth:
            assert s["sha256"] in items[item], key
    assert set(ITEM_OF) == {k for k in documents() if not k.startswith(("loc_", "gnd_"))}
    # the pages of each work, as the snapshot's rows have them
    for key, src in PAGES.items():
        srcs = [k for k, v in ITEM_OF.items() if v == key and meta()["sources"].get(k, {}).get("format") in ("pdf", "image")]
        words = f"第 {printed(*srcs)} 页（PDF 第 {pdf(*srcs)} 页）"
        assert words in items[key], (key, words)
    assert set(PAGES.values()) <= set(ITEM_OF)
    for key, srcs in (("gk2005", ("gk2005_49",)), ("walsh1994", ("walsh1994_49",))):
        assert f"PDF 第 {pdf(*srcs)} 页" in items[key], (key, pdf(*srcs))
    for key, srcs in (("fomctr49", ("fomc19791006_49",)), ("fomctr49", ("fomc19791120_49",))):
        assert f"第 {printed(*srcs)} 页（PDF 第 {pdf(*srcs)} 页）" in items[key], (key, srcs)
    for key, words in (("fra1977", "91 Stat. 1387"), ("hh1978", "92 Stat. 1887")):
        assert words in items[key], key
    for words, born, died, name_row, name, heading in lives(F):
        assert heading in items["gnd49" if name_row == "gnd_kydland" else "loc49"], heading
    assert "Kydland, Finn E." in items["gnd49"] and "1943-12-01" in items["gnd49"] and "Gordon, David B." in items["gnd49"]
    # the titles of the works as the documents print them
    for rid, key, words in (("pj_title", "pj1979", "The Anguish of Central Banking"),
                            ("fd_title", "feds2005", "The Reform of October 1979: How It Happened and Why"),
                            ("kp_journal", "kp1977", "Rules Rather than Discretion: The Inconsistency of Optimal Plans"),
                            ("bg_title", "bg1983", "A Positive Theory of Monetary Policy in a Natural Rate Model"),
                            ("ro_cover", "rogoff1983", "THE OPTIMAL DEGREE OF COMMITMENT TO AN INTERMEDIATE MONETARY "
                                                       "TARGET"),
                            ("df_head", "df1994", "HOW INDEPENDENT SHOULD A CENTRAL BANK BE?"),
                            ("df_volume", "df1994", "Goals, Guidelines, and Constraints Facing Monetary Policymakers"),
                            ("gk_title", "gk2005", "The Incredible Volcker Disinflation"),
                            ("wa_title", "walsh1994", "Is There a Cost to Having an Independent Central Bank?"),
                            ("mp_title", "mp1997", "Inflation Targeting: Lessons from Four Countries"),
                            ("hh_name", "hh1978", "Employment and Balanced Growth Act of 1978"),
                            ("bis_title", "bis1985", "FIFTY-FIFTH ANNUAL REPORT")):
        has(rid, words)
        assert words.lower() in unescape(items[key]).lower(), (rid, key)
    cited = {k.strip() for c in re.findall(r"\\cite\{([^}]+)\}", tex_text()) for k in c.split(",")}
    assert cited <= set(allitems), sorted(cited - set(allitems))
    own = set(items)
    others = cited - own
    assert others == {"loc45", "gnd45", "loc46", "erp2000", "gordon1982"}, sorted(others)
    assert own <= cited, sorted(own - cited)
    print(f"ok {len(cited)} works cited, {len(items)} in the bibliography block of Chapter 49")


def counts() -> None:
    """The editor's limits: “不能” at most about a dozen; the forbidden words; who decided and who paid stated; the two
    debates left open; the boxes."""
    t = tex_text()
    main_ = re.sub(r"\\begin\{deeper\}\[史料说明\].*?\\end\{deeper\}", "", t, flags=re.DOTALL)
    n = t.count("不能")
    print(f"ok “不能” {n} times")
    assert n <= 12, n
    for words in ("本书没有找到", "没能取得", "没有取得", "没有读到", "没有读"):
        assert words not in main_, words                                          # only in the 史料说明
    narrative = re.sub(r"“[^”]*”", "", t)
    for bad in ("这一节回答", "不是因为", "而是", "详见", "\\textsc", "\\underline", "\\clearpage", "值得注意", "如前所述"):
        assert bad not in narrative, bad
    assert not re.search(r"(?<![意看])见\\(?:chref|secref|figref|tabref|exref|eqref)", t)
    # who decided and who paid
    for words in ("谁作的决定？是联邦公开市场委员会", "代价落在谁身上？\\chref{ch:naturalrate}说过"):
        assert words in main_, words
    assert main_.count("代价落在谁身上？") == 1 and main_.count("谁作的决定？") == 1
    # documents are not the subjects of sentences: the author is named
    for bad in ("报告说", "演讲说", "演说说", "论文说", "书里说", "表说", "网页说", "年报说", "备忘录说", "电报说", "新闻稿也说",
                "文集说", "记录说", "法律说"):
        assert bad not in main_, bad
    # at most one source frame (按……的说法、转述……) in a sentence
    frame = re.compile(r"按[^，。；“”]{0,40}?的(?:说法|转述|解释|估计|叙述|描述|判断|概括|统计|数|记录|计算|整理|表|指数)")
    for s in re.split(r"(?<=[。？！])|\n", re.sub(r"“[^”]*”", "“”", main_)):
        assert len(frame.findall(s)) <= 1, s
    # the two debates are left open
    part = main_[main_.index("\\section{争论}"):main_.index("\\section{今天还剩什么}")]
    debates = part.split("\\subsubsection{")[1:]
    assert len(debates) == 2
    for d in debates:
        assert d.rstrip().endswith("至今没有定论。"), d[-80:]
    # the inferences are marked
    for words, k in (("本书的解读", 15), ("本书的计算", 15), ("本书的推导", 12), ("本书的核对", 3), ("本书的概括", 6),
                     ("教学用的假设", 4)):
        assert main_.count(words) >= k, (words, main_.count(words))
    # sentences: one semicolon at most
    for s in re.split(r"(?<=[。？！])|\n", re.sub(r"“[^”]*”", "“”", main_)):
        assert s.count("；") <= 1, s
    # the boxes the editor asks for
    assert t.count("\\begin{compare}") == 3 and t.count("\\begin{case}") == 1 and t.count("\\begin{pitfall}") == 1
    assert t.count("\\begin{deeper}[史料说明]") == 1 and t.count("\\begin{keyeq}") == 2
    assert t.count("\\begin{equation}") == 4 and t.count("\\begin{example}") == 3 and t.count("\\fig{") == 4
    assert t.count(GUIDE) == 2
    # the neighbours' topics: a clause or a sentence each
    for label in ("ch:latamdebt", "ch:consensus", "ch:budget", "ch:fiscaldominance", "ch:oil", "ch:mundell",
                  "ch:medieval", "ch:greekroman", "ch:qinhan", "ch:songming", "ch:finrevolution", "ch:bullion"):
        assert t.count(f"\\chref{{{label}}}") <= 2, label
    # what other chapters own is not retold: the debt crisis, Taylor's rule, the three-equation model, Ricardian
    # equivalence, the fiscal theory of the price level
    for bad in ("布雷迪", "泰勒规则", "三方程", "李嘉图等价", "价格水平的财政理论", "不愉快的算术"):
        assert bad not in t, bad


def main() -> None:
    df = _rows()
    F, Y, Q = facts(), years(), quotes()
    check_readings(df)
    check_text(df)
    for part in (guide, opening, world, time, rogoff, volcker_section, design, debate, deeper, legacy, takeaways,
                 selfcheck, ending):
        part(F, Y, Q)
    models()
    arithmetic()
    figures_data()
    book(F, Q)
    witnesses(F, Q)
    counts()
    coverage()
    anchors(str(TEX), set(df["id"]), script=Path(__file__))


if __name__ == "__main__":
    main()
