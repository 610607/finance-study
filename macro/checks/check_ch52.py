"""Chapter 52 (恶性通胀怎样开始、怎样结束): every number and every quotation in zh/ch52_hyperinflation.tex.

    python3 checks/check_ch52.py

Inputs:
  hyper_facts                   quotations of the chapter's sources with their page: Bolivia's Decreto Supremo 21060
                                (1985); Boughton's histories of the IMF, Silent Revolution (2001, chapters 10 and 11) and
                                Tearing Down Walls (2012, chapter 9); Argentina's Ley 23.928 and Brazil's Lei 9.069;
                                Kiguel and Liviatan (1992), Easterly, Mauro and Schmidt-Hebbel (1992) and the Bank of
                                Israel's Annual Report 1985 (scans read as from page images); Goodfriend (1979, typed
                                from the page images); the Magyar Nemzeti Bank's 70 Years of the Forint (2016); Koech
                                (2011); two IMF press releases on Zimbabwe (2019); the licences; the records of the
                                persons named. data/fetch/verify_web_quotes.py checks the quotations against the
                                documents; data/fetch/hyper52.py fetches them
  weimar_facts, intro_facts,    the rows of other chapters' snapshots that this chapter cites again (REUSED): Sargent
  latamdebt_facts               (1982) and Fischer, Sahay and Végh (2002); Koech's Table 1 and his sentence on what
                                Zimbabwe lost; Boughton and Sachs on
                                Bolivia. Their own scripts check their readings
  hyper_weo                     the IMF's World Economic Outlook database (October 2026): consumer price inflation and
                                general government net lending, 1980-2022
  hyper_wdi                     the World Bank: Argentina's GDP deflator, 1975-2000; Israel's consumer prices,
                                1979-1986 (to check the WEO's 1980)
  hyper_ipca                    IBGE's SIDRA, table 1737: Brazil's IPCA, monthly change, 1980-2000
  zh/ch01 ... ch83              the statements of other chapters that this chapter repeats (EVENTS); the chapters that
                                point here (POINTERS)

This script

1. reads the numbers of every row of hyper_facts from its quotation by the rules of READINGS and compares them with
   the value column; the misreadings of the text layers are listed in MISPRINTS;
2. finds every “…” of the text among the renderings of TRANSLATIONS, and the words of the source each one renders
   (KEYWORDS) in the rows; the quotations stay short;
3. checks each number of the text with said(): the phrase is in the text and each number is the value of a row, a
   value of the data snapshots, a teaching input, or arithmetic on them (Cagan's model: the steady states with
   scipy.optimize.brentq, the paths of expectations with scipy.integrate.solve_ivp); every Arabic number of the text
   must lie in a phrase said() read (coverage()); every chain a = b of plain arithmetic in the text's math holds
   (arithmetic());
4. checks the key equation as printed and the claims made of it on random numbers (models()), the data of the figures
   (figsrc/fig_ch52.py imports the model and the data from here), the life dates against the authority records, what
   other chapters tell, the licences and the bibliography block of Chapter 52;
5. lists the rows no "% 据:" anchor of the text names (common.anchors).

Set CH52_TEX to a scratch copy of the chapter to run the checks on it (mutation tests).
"""
from __future__ import annotations
import os
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.integrate import solve_ivp
from scipy.optimize import brentq, minimize_scalar
from common import ROOT, anchors, load_snapshot, quoted

TEX = Path(os.environ.get("CH52_TEX", ROOT / "zh" / "ch52_hyperinflation.tex"))   # a scratch copy for mutation tests
GUIDE = "为什么有的国家一夜之间止住了恶性通胀，有的却反复失败？"
PREV = GUIDE                                        # Chapter 51's NEXT
NEXT = "衰退会不会只是经济对技术冲击的最优反应？"       # Chapter 53's question
FETCH = "data/fetch/hyper52.py"
WEO, WDI, IPCA = "hyper_weo", "hyper_wdi", "hyper_ipca"
# the rows of other snapshots this chapter cites again, with the script that fetches each snapshot
REUSED = {
    "weimar_facts": ("data/fetch/weimar26.py",
                     ("fsv_cagan", "fsv_veryhigh", "s_three", "s_auscommit", "s_hungarybank", "s_limits",
                      "s_budgetscope", "s_ausloan", "s_hungary", "s_ausabrupt", "s_ausaug")),
    "intro_facts": ("data/fetch/verify_web_quotes.py",
                    ("ko_t1", "ko_t1_col", "ko_t1_de", "ko_t1_zw", "ko_cso", "ko_march07", "ko_wiped")),
    "latamdebt_facts": ("data/fetch/latamdebt51.py", ("bo_23500", "br_else", "sa88_april")),
}


def chk(what: str, value, expected=None, tol: float = 1e-6, rel: float = 0.0) -> float:
    """quoted() with a tolerance for floating-point error; a list is compared element by element."""
    if isinstance(value, (list, tuple, np.ndarray)):
        assert expected is not None and len(value) == len(expected), (what, value, expected)
        for i, (v, e) in enumerate(zip(value, expected)):
            quoted(f"{what} [{i + 1}]", float(v), e, tol=tol, rel=rel)
        return float(value[0])
    return quoted(what, float(value), expected, tol=tol, rel=rel)


# ---------------------------------------------------------------------------------------------------
# Loaders
@lru_cache(maxsize=None)
def _own() -> pd.DataFrame:
    df, m = load_snapshot("hyper_facts", dtype=str, keep_default_na=False)
    assert 52 in m["used_in"] and m["fetch"] == FETCH
    assert df["id"].is_unique
    return df


@lru_cache(maxsize=None)
def _rows() -> pd.DataFrame:
    """The rows of hyper_facts and the rows of other snapshots that the chapter cites again."""
    parts = [_own().assign(snapshot="hyper_facts")]
    for name, (fetch, ids) in REUSED.items():
        df, m = load_snapshot(name, dtype=str, keep_default_na=False)
        assert 52 in m["used_in"] and m["fetch"].startswith(fetch), name
        sub = df[df["id"].isin(ids)]
        assert sorted(sub["id"]) == sorted(ids), (name, sorted(set(ids) - set(sub["id"])))
        parts.append(sub.assign(snapshot=name))
    out = pd.concat(parts, ignore_index=True)
    assert out["id"].is_unique, out["id"][out["id"].duplicated()].tolist()
    return out


@lru_cache(maxsize=None)
def meta() -> dict:
    return load_snapshot("hyper_facts")[1]


@lru_cache(maxsize=None)
def other_meta(name: str) -> dict:
    return load_snapshot(name)[1]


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


def article(rid: str) -> int:
    """The article of the decree or of a law a row quotes, as its note or its juan column names it."""
    m = re.match(r"article (\d+)", column("note")[rid]) or re.match(r"article (\d+)", column("juan")[rid])
    return int(m.group(1))


def chapter(name: str) -> str:
    """Another chapter's text without its comment lines."""
    t = (ROOT / "zh" / f"{name}.tex").read_text(encoding="utf-8")
    return "\n".join(l for l in t.splitlines() if not l.lstrip().startswith("%"))


@lru_cache(maxsize=None)
def data(name: str) -> pd.DataFrame:
    df, m = load_snapshot(name, dtype={"month": str} if name == IPCA else None)
    assert 52 in m["used_in"] and m["fetch"] == FETCH, name
    return df


@lru_cache(maxsize=None)
def data_meta(name: str) -> dict:
    return load_snapshot(name)[1]


def version(key: str) -> str:
    return meta()["sources"][key]["version"]


# ---------------------------------------------------------------------------------------------------
# 1. Readings of the numbers (the same rules wrote the value column when the snapshot was built)
SMALL = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
         "ten": 10, "twenty": 20}
SPANISH = {"veintinueve": 29, "mil": 1000, "novecientos": 900, "ochenta": 80, "cinco": 5, "y": 0}
ORDINAL = {"fourth": 4}


def cardinal(s: str) -> float:
    """An English cardinal: 'six', 'three'."""
    return float(sum(SMALL.get(w, 0) for w in s.lower().replace("-", " ").split()))


def figure(s: str) -> float:
    """'1,000', '30.5', '.28', '-0.15' and full-width digits."""
    return float(unicodedata.normalize("NFKC", s).replace(",", "").replace("−", "-"))


def spanish(s: str) -> float:
    """A Spanish cardinal in words, added up: 'mil novecientos ochenta y cinco' is 1985."""
    return float(sum(SPANISH[w] for w in s.lower().split()))


def italian(s: str) -> float:
    """'10.000': the point separates thousands (the Argentine law)."""
    return float(s.replace(".", ""))


def decimal_comma(s: str) -> float:
    """'0,30': the comma is the decimal sign (the Bolivian decree)."""
    return float(s.replace(",", "."))


def frac(s: str) -> float:
    """The text layer's fractions in the IMF's edition of Boughton: '27!/2' is 27.5, '4!/4' is 4.25."""
    whole, _, den = s.partition("!/")
    return float(whole) + 1 / float(den)


def sci(s: str) -> float:
    """'1.295x1016': the layer of Koech's Table 1 drops the superscript of 1.295 × 10^16."""
    m, e = s.split("x10")
    return float(m) * 10 ** int(e)


def prepare(text: str) -> str:
    """A quotation ready for its figures: the Unicode compatibility forms (full-width digits)."""
    return unicodedata.normalize("NFKC", text)


# a figure with its sign: a minus that follows no letter, digit, bracket, per cent sign or point
FIGURES = re.compile(r"((?<![\w)%.,])[-−])?(\d[\d,]*(?:\.\d+)?|\.\d+)")
HOW = {"num": figure, "card": cardinal, "es": spanish, "it": italian, "itdec": decimal_comma, "frac": frac,
       "sci": sci, "frac3": lambda s: 1 / 3, "frac4": lambda s: 3 / 4, "frac4w": lambda s: 1 / 4,
       "ordn": lambda s: float(ORDINAL[s])}
# id -> [(phrase, how)], in order. A phrase 'context|word' is searched as a whole and read from `word`. Rows not
# listed are read with all the figures of the prepared quotation, with their signs; an empty list reads nothing.
READINGS: dict[str, list[tuple[str, str]]] = {
    "ds_art75": [("$us. |0,30", "itdec"), ("entre |82", "num"), ("y |85", "num")],
    "ds_sign": [("a |veintinueve", "es"), ("de |mil novecientos ochenta y cinco", "es")],
    "bo_shambles": [("just |three", "card"), ("$|570", "num"), ("$|470", "num"), ("by |20", "num")],
    "bo_tin": [("about |one-third", "frac3")],
    "bo10_brazil3": [("prices in |1985", "num"), ("than |three", "card"), ("their |1984", "num"),
                     ("February |1986", "num"), ("by |12!/2", "frac"), ("than |300", "num")],
    "bo10_arg8": [("Argentina, |1985", "num"), ("nearly |eight", "card"), ("than |2,300", "num")],
    "bo10_psbr": [("(PSBR) (|27!/2", "frac"), ("GDP for |1985", "num"), ("deficit (|4!/4", "frac"),
                  ("GDP in |1985", "num")],
    "bo10_argdeficit": [("deficit of |18", "num"), ("GDP for |1983", "num"), ("to |13", "num"), ("in |1984", "num"),
                        ("and |5!/2", "frac"), ("percent in |1985", "num")],
    "bo10_cruzado_base": [("April |1986", "num"), ("same |two", "card"), ("by |36", "num")],
    "tdw_collapse": [("lost |three-fourths", "frac4")],
    "tdw_cavallo": [("made |two", "card"), ("January |1991", "num")],
    "tdw_cardoso": [("May |1993", "num"), ("his |fourth", "ordn"), ("of |six", "card")],
    "tdw_47": [("rate of |47", "num"), ("June |1994", "num"), ("over |1", "num"), ("percent |eight", "card")],
    "ley_art1": [("del |1", "num"), ("abril de |1991", "num"), ("(A |10.000", "it")],
    "ley_sancion": [("Sanción: |27", "num"), ("-03-|1991", "num")],
    "lei_title": [("DE |29", "num"), ("JUNHO DE |1995", "num")],
    "lei_modify": [],
    "kl_onlytwo": [("Only |two", "card"), ("program of |1985", "num"), ("of |1987", "num"), ("-|88", "num")],
    "kl_nonpersistent": [("include |two", "card"), ("the |1960", "num"), ("Argentine |1967", "num"),
                         ("program of |1968", "num"), ("the |1985", "num")],
    "kl_quarter": [("approximately |a quarter", "frac4w")],
    "kl_twoeq": [("that |two", "card")],
    "kl_single": [],
    "ems_11": [("Equation (|21", "num"), ("of |11", "num"), ("exceeding |100", "num"), ("least |one", "card"),
               ("the |1960", "num"), ("-|1990", "num")],
    "ems_six": [("In |six", "card")],
    "gf_antic": [],
    "gf_t1_at": [("'22 |19", "num"), (" |-3.09", "num"), ("(|1.22", "num")],
    "gf_t2_at": [("'22 |-8.55", "num"), ("-(|4.43", "num"), (", |31.0", "num")],
    "gf_t2_de": [("'23 |-5.46", "num"), ("-(|5.05", "num"), (", |6.13", "num")],
    "gf_t2_gr": [("'44 |-4.09", "num")],
    "gf_t2_hu": [("'24 |-8.70", "num")],
    "gf_t2_pl": [("'23 |-2.30", "num")],
    "gf_t2_ru": [("'24 |-3.06", "num")],
    "gf_t3_at": [("'22 |-.311", "num"), (" |1.570", "num")],
    "boi_grant": [("$|1.5", "num"), ("a |two", "card")],
    "boi_reasons": [("are |two", "card")],
    "boi_twelve": [("a |12", "num"), ("in |three", "card"), ("December |1985", "num")],
    "ko_t1_hu2": [("Hungary |1945", "num"), ("-|46", "num"), (" |1.295x1016", "sci")],
    "loc_alfonsin_d": [("|1927", "num")],
    "loc_alfonsin_e": [("|2009", "num")],
    "loc_menem_d": [("|1930", "num")],
    "loc_menem_e": [("|2021", "num")],
    "loc_menemnote": [("probably |1930", "num"), ("possibly |1935", "num")],
    "loc_cardoso_d": [("|1931", "num")],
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
MISPRINTS = [("bo10_psbr", "27!/2", "'27!/2' for 27½"),
             ("bo10_psbr", "4!/4", "'4!/4' for 4¼"),
             ("bo10_argdeficit", "5!/2", "'5!/2'"),
             ("bo10_brazil3", "12!/2", "'12!/2'"),
             ("ko_t1_hu2", "1.295x1016", "'1.295x1016' for 1.295 × 10^16")]
N_QUOTED = 142
IMAGES = ("kl1992_52", "ems1992_52", "gf1979_52", "boi1985_52")
CHECKED_IMAGES = ("kl1992_52", "ems1992_52", "boi1985_52")      # found by the builder in the corrected text layer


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
        assert re.search(re.escape(rid) + r"(?::|,| and| \()", notes), rid             # the notes say how it is read
    assert set(src) == set(df["file"]), sorted(set(src) ^ set(df["file"]))
    # the scans: their versions and the notes say how they were read
    for key, s in src.items():
        assert (s["format"] == "image") == (key in IMAGES), key
    for key in CHECKED_IMAGES:
        assert "treated as read from the page images" in version(key) and "once spaces and hyphens" in version(key)
    assert "does not check it" in version("gf1979_52") and "typed from the page image" in version("gf1979_52")
    assert "found by the builder in the text layer of its PDF page once spaces, hyphens and soft hyphens" in notes
    for word in ("'pirce'", "'Rodrfguez'", "'prograrn'"):
        assert word in notes, word                                                # the corrections are listed
    # Goodfriend's rows: typed from the page images, with their page; the sentence of Easterly et al. on PDF p. 21
    for r in df.itertuples():
        if r.file == "gf1979_52":
            assert r.juan.endswith("read on the page image (the text layer of the scan is unreadable)") \
                or r.juan.startswith("PDF p. 1, read on the page image"), (r.id, r.juan)
    assert column("juan")["ems_six"].startswith("PDF p. 21, read on the page image") and "ems_six" in notes
    # printed pages against PDF pages
    for key, off in (("bo10_51", 414), ("bo11_51", 476), ("tdw09_52", 408), ("kl1992_52", 34)):
        assert f"printed page = PDF page + {off}" in version(key), key
        for r in df[df["file"] == key].itertuples():
            m = re.fullmatch(r"p\. (-?\d+) \(PDF p\. (\d+)\)", r.juan)
            assert m and int(m.group(1)) == int(m.group(2)) + off, (r.id, r.juan)
    for key in ("koech2011", "mnb2016_52"):
        assert "printed page = PDF page - 2" in version(key), key
        for r in df[df["file"] == key].itertuples():
            m = re.fullmatch(r"p\. (-?\d+) \(PDF p\. (\d+)\)", r.juan)
            assert m and int(m.group(1)) == int(m.group(2)) - 2, (r.id, r.juan)
    print(f"ok {len(df)} rows; {len(MISPRINTS)} misreadings named in the notes")


# ---------------------------------------------------------------------------------------------------
# 2. The quotations of the text: each “…” is a rendering of words of rows
TRANSLATIONS = {
    "四次大通胀的终结": ("s_title",),
    "一揽子协议": ("boi_failed",),
    "戒严": ("bo_strike",),
    "靠拖欠为稳定融资": ("bo_arrearstitle",),
    "异端": ("bo10_heteroel",),
    "博内克斯计划": ("tdw_bonex",),
    "实际价值单位": ("tdw_feb28",),
    "税收潘戈": ("mnb_taxpengo",),
    "11 小时之内": ("mnb_record",),
}
# the words of the source each rendering renders, in the quotation
KEYWORDS = {
    "boi_failed": ["package deals"],
    "bo_strike": ['"state of siege"'],
    "bo_arrearstitle": ["Financing Stabilization with Arrears"],
    "bo10_heteroel": ['"heterodox"'],
    "tdw_bonex": ['"Plan Bonex,"'],
    "tdw_feb28": ["Unidade Real de Valor"],
    "mnb_taxpengo": ["tax pengő"],
    "mnb_record": ["within 11 hours"],
}
# a misreading of a text layer that the text shows as such (in the 史料说明): the word, the notes that list it
LAYER_WORDS = {"pirce": "'pirce'"}
# the title of Sargent's paper, as weimar_facts records it (its source's version)
SARGENT_TITLE = "The Ends of Four Big Inflations"


def tex_text() -> str:
    return "\n".join(l for l in TEX.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("%"))


def text_quotations() -> list[str]:
    """The “…” of the text; the closing question is Chapter 53's and the chapter's own question is in the guide and at
    the end of the opening (both checked by guide() and opening())."""
    t = tex_text().rstrip()
    assert t.endswith(NEXT), "the last words are not Chapter 53's question"
    t = t[:-len(NEXT)]
    assert t.count(GUIDE) == 2, "the question is not in the guide and at the end of the opening"
    return re.findall(r"“([^”]*)”", t.replace(GUIDE, ""))


def check_text(df: pd.DataFrame) -> None:
    ids = set(df["id"])
    used, n = set(), 0
    for q in text_quotations():
        n += 1
        used.add(q)
        if q in LAYER_WORDS:
            assert LAYER_WORDS[q] in meta()["notes"], q
            continue
        assert q in TRANSLATIONS, f"not listed: “{q}”"
        for rid in TRANSLATIONS[q]:
            if rid == "s_title":
                assert SARGENT_TITLE in other_meta("weimar_facts")["sources"]["sargent1982"]["version"]
                continue
            assert rid in ids and rid in KEYWORDS, rid
    stale = (set(TRANSLATIONS) | set(LAYER_WORDS)) - used
    assert not stale, f"listed but not in the text: {sorted(stale)}"
    for rid, words in KEYWORDS.items():
        for w in words:
            assert w in quotes()[rid], f"{rid}: {w!r} not in the quotation"
    assert set(KEYWORDS) == {r for rs in TRANSLATIONS.values() for r in rs} - {"s_title"}
    for q in used:
        assert len(q.replace(" ", "")) <= 12, f"a long quotation: “{q}”"
    print(f"ok {n} quotations of the text found in the snapshots ({len(used)} distinct)")


# ---------------------------------------------------------------------------------------------------
# 3. Numbers: said() and the parts of the text it does not read
UNITS = {"万亿": 10 ** 12, "亿": 10 ** 8, "万": 10 ** 4}
AMOUNT = re.compile(r"(\d[\d,]*(?:\.\d+)?)(?:\s*(万亿|亿|万))?")
# what is not a number of the story: labels, citations, cross-references, the key equation (models() reads it), the
# sub- and superscripts of the math, the numbers of the parts of the examples ((1)-(3)), the figures' labels, the
# number of the Brazilian law (checked by guide... law() against its title)
MASKS = [re.compile(r"\\begin\{keyeq\}.*?\\end\{keyeq\}", re.DOTALL),
         re.compile(r"\\\[.*?\\\]", re.DOTALL),
         re.compile(r"\\(?:label|cite|chref|secref|figref|tabref|exref|eqref|ref|nameref|url|fig)\{[^}]*\}"),
         re.compile(r"_\{[^}]*\}|_\d"),
         re.compile(r"\^\{\d+\}"),
         re.compile(r"（\d）"),
         re.compile(r"\{(?:fig|tab):[^}]*\}"),
         re.compile(r"第 9\.069 号")]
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


N_ARITHMETIC = 5


def arithmetic() -> None:
    """Every chain a = b (or a ≈ b) of the text's math whose parts are plain arithmetic holds, to the rounding of the
    printed result; a per cent sign divides by 100."""
    n = 0
    for m in re.finditer(r"\$([^$]*)\$", tex_text()):
        vals = []
        for part in re.split(r"=|\\approx", m.group(1)):
            e = part.replace("\\times", "*").replace("\\%", "*0.01").strip()
            if re.fullmatch(r"[\d.+\-*/() ]+", e) and re.search(r"\d", e):
                vals.append((e, eval(e)))                                       # noqa: S307 - digits and operators only
        for (_, v1), (e2, v2) in zip(vals, vals[1:]):
            g = re.fullmatch(r"-?\d+(?:\.(\d+))?(\*0\.01)?", e2)
            decimals = (len(g.group(1) or "") + (2 if g.group(2) else 0)) if g else 0
            tol = 0.5 * 10 ** -decimals + 1e-9
            assert abs(v1 - v2) <= tol, m.group(1)
            n += 1
    assert n >= N_ARITHMETIC, n
    print(f"ok {n} equalities of plain arithmetic in the text")


def paragraph(start: str) -> str:
    """The paragraph of the text that contains `start`, from `start` to its end."""
    t = tex_text()
    return t[t.index(start):].split("\n")[0]


MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]


def month(rid: str, name: str) -> int:
    """The month a row prints by its English name."""
    has(rid, name)
    return MONTHS.index(name) + 1


# ---------------------------------------------------------------------------------------------------
# The data: the IMF's WEO, the World Bank's deflator for Argentina, Brazil's IPCA
@lru_cache(maxsize=None)
def weo_series() -> pd.Series:
    """(indicator, countrycode, year) -> value."""
    df = data(WEO)
    assert set(df["indicator"]) == {"PCPIPCH", "GGXCNL_NGDP"} and df["year"].between(1980, 2022).all()
    return df.set_index(["indicator", "countrycode", "year"])["value"]


def cpi(cc: str, y: int) -> float:
    """The WEO's inflation of average consumer prices, per cent."""
    return float(weo_series()[("PCPIPCH", cc, y)])


def deficit(cc: str, y: int) -> float:
    """The general government deficit, per cent of GDP (the WEO's net lending with its sign turned)."""
    return -float(weo_series()[("GGXCNL_NGDP", cc, y)])


@lru_cache(maxsize=None)
def deflator() -> pd.Series:
    """year -> the inflation of Argentina's GDP deflator, per cent (WDI)."""
    df = data(WDI)
    assert set(zip(df["indicator"], df["countrycode"])) == {("NY.GDP.DEFL.KD.ZG", "ARG"), ("FP.CPI.TOTL.ZG", "ISR")}
    s = df[df["indicator"] == "NY.GDP.DEFL.KD.ZG"].set_index("year")["value"]
    assert list(s.index) == list(range(1975, 2001))
    return s


@lru_cache(maxsize=None)
def israel_wdi() -> pd.Series:
    """year -> the inflation of Israel's consumer prices, per cent (WDI), 1979-1986: a check on the WEO's 1980."""
    df = data(WDI)
    s = df[df["indicator"] == "FP.CPI.TOTL.ZG"].set_index("year")["value"]
    assert list(s.index) == list(range(1979, 1987))
    return s


@lru_cache(maxsize=None)
def ipca() -> pd.Series:
    """'YYYYMM' -> the monthly change of the IPCA, per cent, as SIDRA prints it."""
    df = data(IPCA)
    s = df.set_index("month")["pct"]
    assert len(s) == 252 and s.index[0] == "198001" and s.index[-1] == "200012"
    return s


def ipca_m(m: str) -> float:
    return float(ipca()[m])


# ---------------------------------------------------------------------------------------------------
# The teaching model: Cagan's money demand with deficit finance
EQ = ("\\ln m_t=\\gamma-\\alpha\\,\\pi^{e}_{t},\\qquad S(\\pi)=\\pi\\,m=\\pi\\exp(\\gamma-\\alpha\\pi),\\qquad "
      "\\pi^{\\max}=\\frac{1}{\\alpha}.\\label{eq:hyperinflation-cagan}")
EQ_DYN = "(1-\\alpha\\beta)\\,\\dot\\pi^{e}=\\beta\\bigl(d\\exp(\\alpha\\pi^{e}-\\gamma)-\\pi^{e}\\bigr)."
DEFICIT = 0.04                                  # ex:hyperinflation-two, fig:hyper_cagan
OTHER_DEFICITS = (0.02, 0.06)                   # ex:hyperinflation-two (3)
SELF_DEFICIT = 0.08                             # 自测题 2
BETAS = (0.1, 0.3)                              # the deeper box and fig:hyper_cagan (b): teaching values
STARTS = (0.30, 0.70)                           # the starting expectations, monthly simple rates
HORIZON = 120.0                                 # months integrated for the figure
TAXLAG = dict(before=None, after=None, self=0.25, real=0.05)   # ex:hyperinflation-taxlag; 自测题 4; 名义合同


def alpha_germany() -> float:
    """Cagan's α for Germany, as Goodfriend's Table 2 prints it (with its sign dropped)."""
    return -facts()["gf_t2_de"][0]


def seigniorage(p: float, a: float, gamma: float = 0.0) -> float:
    """S(π) = π exp(γ − απ): steady-state seigniorage, a share of the real money of zero inflation when γ = 0."""
    return p * np.exp(gamma - a * p)


def steady(d: float, a: float) -> tuple[float, float]:
    """The two steady states (log monthly rates) of a deficit d below the maximum, by scipy.optimize.brentq."""
    top = 1 / a
    assert d < seigniorage(top, a)
    lo = brentq(lambda p: seigniorage(p, a) - d, 1e-12, top, xtol=1e-14)
    hi = brentq(lambda p: seigniorage(p, a) - d, top, 50 / a, xtol=1e-14)
    return lo, hi


def simple(p: float) -> float:
    """A log rate as a simple rate, per cent."""
    return 100 * (np.exp(p) - 1)


def rhs(a: float, b: float, d: float, gamma: float = 0.0):
    """dπᵉ/dt of the deeper box's equation."""
    return lambda t, y: [b * (d * np.exp(a * y[0] - gamma) - y[0]) / (1 - a * b)]


def path(a: float, b: float, d: float, start: float, horizon: float = HORIZON):
    """π^e(t) from a starting simple monthly rate, by scipy.integrate.solve_ivp; stops when π^e passes 3 (log)."""
    def burst(t, y):
        return y[0] - 3.0
    burst.terminal = True
    return solve_ivp(rhs(a, b, d), (0.0, horizon), [np.log1p(start)], events=burst, rtol=1e-9, atol=1e-12,
                     max_step=0.5, dense_output=False)


def models() -> None:
    t = TEX.read_text(encoding="utf-8")
    assert EQ in t and EQ_DYN in t
    rng = np.random.default_rng(52)
    for _ in range(300):
        a, gamma = rng.uniform(1.0, 10.0), rng.uniform(-1.0, 1.0)
        # the maximum of S is at π = 1/α (minimize_scalar against the formula), with S = exp(γ − 1)/α
        r = minimize_scalar(lambda p: -seigniorage(p, a, gamma), bounds=(1e-6, 10 / a), method="bounded",
                            options={"xatol": 1e-10})
        assert np.isclose(r.x, 1 / a, atol=1e-5) and np.isclose(-r.fun, np.exp(gamma - 1) / a)
        # a deficit below the maximum has two steady states, one each side of 1/α; above it, none
        d = rng.uniform(0.05, 0.95) / (a * np.e)
        lo, hi = steady(d, a)
        assert lo < 1 / a < hi and np.isclose(seigniorage(lo, a), d) and np.isclose(seigniorage(hi, a), d)
        assert all(seigniorage(p, a) < 1.0001 / (a * np.e) for p in np.linspace(0, 20 / a, 400))
        # the deeper box: π = d/m + α dπᵉ/dt and dπᵉ/dt = β(π − πᵉ) give its equation
        b, pe = rng.uniform(0.01, 1.0), rng.uniform(0.0, 3 / a)
        if np.isclose(a * b, 1.0, atol=1e-3):
            continue
        dpe = rhs(a, b, d, gamma)(0, [pe])[0]
        p = pe + dpe / b
        assert np.isclose(p, d * np.exp(a * pe - gamma) + a * dpe)
        # the bracket is positive at 0, falls through zero at the low steady state, rises through it at the high one
        g = lambda x: d * np.exp(a * x) - x                                          # noqa: E731
        assert g(0) > 0 and g(lo - 1e-6) > 0 > g(lo + 1e-6) and g(hi - 1e-6) < 0 < g(hi + 1e-6)
        # αβ < 1: between the steady states πᵉ falls, above the high one it rises; αβ > 1: the other way round
        mid, above = (lo + hi) / 2, hi * 1.05
        s_mid, s_above = np.sign(rhs(a, b, d)(0, [mid])[0]), np.sign(rhs(a, b, d)(0, [above])[0])
        assert (s_mid, s_above) == ((-1, 1) if a * b < 1 else (1, -1)), (a, b)
    print("ok the key equation and the claims made of it on 300 random draws")


@lru_cache(maxsize=None)
def example() -> dict[str, float]:
    """ex:hyperinflation-two and its relatives, with Cagan's α for Germany."""
    a = alpha_germany()
    lo, hi = steady(DEFICIT, a)
    out = dict(a=a, lo=lo, hi=hi, m_lo=np.exp(-a * lo), m_hi=np.exp(-a * hi), smax=1 / (a * np.e), top=1 / a)
    for d in OTHER_DEFICITS:
        out[f"lo{d}"], out[f"hi{d}"] = steady(d, a)
    return out


@lru_cache(maxsize=None)
def paths() -> dict[tuple[float, float], tuple[np.ndarray, np.ndarray]]:
    """fig:hyper_cagan (b): (β, start) -> (months, π^e as a simple monthly rate in per cent)."""
    a = alpha_germany()
    out = {}
    for b in BETAS:
        for s in STARTS:
            r = path(a, b, DEFICIT, s)
            assert r.success, (b, s, r.message)
            out[(b, s)] = (r.t, simple(r.y[0]))
    return out


# ---------------------------------------------------------------------------------------------------
# 4. The text, section by section
def guide(F, Y, Q):
    t = TEX.read_text(encoding="utf-8")
    assert f"\\guidequestion{{{GUIDE}}}" in t and GUIDE == PREV
    assert chapter("ch51_latamdebt").rstrip().endswith(PREV)                   # 第 51 章交来的问题
    assert "\\guideprereq{\\chref{ch:weimar}\\enspace\\nameref{ch:weimar}；\\chref{ch:budget}\\enspace" \
           "\\nameref{ch:budget}；\\chref{ch:ratex}\\enspace\\nameref{ch:ratex}}" in t
    said("推导卡甘（1956）货币需求模型与恶性通胀的动态", F["gf_t2_src"][0])
    assert "1982" in other_meta("weimar_facts")["sources"]["sargent1982"]["version"]
    said("用萨金特（1982）的“四次大通胀的终结”说明财政体制转变的作用", 1982)
    said("比较玻利维亚（1985）、以色列（1985）、巴西雷亚尔计划（1994）与阿根廷的多次稳定计划", F["bo_aug29"][1],
         F["boi_july"][0], Y["tdw_feb28"])
    said("用匈牙利（1946）、津巴布韦与委内瑞拉检验这些结论", F["mnb_record"][1])
    assert "\\chapterstub" not in t


def opening(F, Y, Q):
    A, S = F["bo_aug29"], F["ds_sign"]
    assert A == S                                                               # Boughton's date is the decree's
    has("ds_sign", "Agosto", "Palacio de Gobierno de la ciudad de La Paz")
    has("ds_president", "Víctor Paz Estenssoro", "PRESIDENTE")
    said("1985 年 8 月 29 日，玻利维亚总统帕斯·埃斯登索罗（Víctor Paz Estenssoro，1907—2001）在拉巴斯的政府宫签署了第 21060 号最高法令",
         S[1], month("bo_aug29", "August"), S[0], F["loc_paz"][0], F["loc_paz"][1], F["ds_president"][0])
    has("ds_considerando", "factor de mayor incidencia", "déficit fiscal del sector público")
    has("ds_considerando2", "ilegal", "insostenible", "hiperinflación")
    has("ds_art1", "único, real y flexible")
    said("第 1 条规定，比索对美元实行单一、真实而灵活的汇率", article("ds_art1"))
    has("ds_art2", "promedio ponderado", "venta pública oficial", "La Paz")
    said("第 2 条说，官方汇率就是中央银行在拉巴斯公开出售外汇的加权平均价", article("ds_art2"))
    P = F["ds_art75"]
    has("ds_art75", "quincenalmente", "por litro de gasolina")
    said("第 75 条让国家石油公司每半个月调整一次国内油价，辛烷值 82 到 85 的汽油，每升零售价按 30 美分折成比索", article("ds_art75"),
         P[1], P[2], 100 * P[0])
    B = F["bo_23500"]
    has("bo_aug29", "total shambles")
    said("通胀从 1982 年每年将近 300\\% 升到 1984 年的 2,000\\% 以上，在新政府推出新政策以前的 12 个月里达到 23,500\\%", B[1], B[0],
         B[3], B[2], B[5], B[4])
    Sh = F["bo_shambles"]
    said("三年里，人均 GDP 从 570 美元降到 470 美元，以美元计的商品出口跌了 20\\%", *Sh[1:])
    assert Sh[0] == 3
    said("公共部门的外债从 GDP 的 39\\% 升到 133\\%", *F["bo_debt133"])
    has("bo_debt133", "no new foreign borrowing")
    has("bo_nointerest", "For more than a year")
    said("玻利维亚的消费物价 1985 年平均上涨 11,749.6\\%，1986 年 273.3\\%，1987 年只有 14.6\\%", 1985, cpi("BOL", 1985), 1986,
         cpi("BOL", 1986), 1987, cpi("BOL", 1987))
    has("kl_predict", "hard to predict at the outset")
    has("kl_bolivia", "had not differed greatly")
    has("kl_bolivia2", "toward the end of the year", "briefly reemerged")
    said("阿根廷与巴西在同一个十年里试了一次又一次，到 1989—1990 年还是陷进了恶性通胀", *F["kl_attributable"])
    assert paragraph("按基金组织《世界经济展望》的数据库，玻利维亚").endswith(GUIDE)


def world(F, Y, Q):
    C = F["fsv_cagan"]
    has("fsv_cagan", "first exceeds 50 percent", "for at least a year")
    said("物价第一次每月上涨 50\\% 以上的那个月，恶性通胀开始；月涨幅降到 50\\% 以下并且保持一年", C[0], C[1])
    said("每月 50\\%，一年就是约 130 倍（本书的计算）", C[0], (1 + C[0] / 100) ** 12)
    assert 125 < (1 + C[0] / 100) ** 12 < 135
    has("ko_30", "Besides Zimbabwe")
    # Bernholz's book (2003) cannot hold Zimbabwe's 2007-09: Koech added it to the 29 of the table
    assert F["ko_t1_src"][0] < F["ko_march07"][0] and Q["ko_t1_zw"].startswith("Zimbabwe 2007")
    said("Koech 转录了 Bernholz 的表，再加上津巴布韦，共列出 30 次恶性通胀", F["ko_30"][0] + 1)
    said("其中 5 次在 1980 年代至 1990 年代初的拉丁美洲", 5, 1980, 1990)
    rows = ("ko_t1_bol", "ko_t1_nic", "ko_t1_per", "ko_t1_arg", "ko_t1_bra")
    assert all(1980 <= F[r][0] < 1990 for r in rows) and all(1984 <= Y[r] <= 1993 for r in rows)
    vals = []
    for r in rows:
        vals += [F[r][0], F[r][0] // 100 * 100 + F[r][1]]
    said("玻利维亚 1984—1986 年，尼加拉瓜 1986—1989 年，秘鲁 1988—1990 年，阿根廷 1989—1990 年，巴西 1989—1993 年", *vals)
    B = F["boi_23"]
    has("boi_23", "September and October 1984")
    said("以色列不在表里；它的月通胀最高时是 1984 年 9、10 月的每月 23\\%", B[1], 9, 10, B[0])
    assert all(cpi("ISR", y) > F["fsv_veryhigh"][0] for y in range(1980, 1986))
    said("把每年超过 100\\% 的通胀叫作很高的通胀，以色列 1980 年代前期就属于这一类", F["fsv_veryhigh"][0], 1980)
    # Table 1 (tab:hyperinflation-peaks)
    T = {"德国": ("ko_t1_de", 1920), "奥地利": ("ko_t1_at", None), "波兰": ("ko_t1_pl", None),
         "苏联": ("ko_t1_su", None), "中国": ("ko_t1_cn", None), "玻利维亚": ("ko_t1_bol", None),
         "尼加拉瓜": ("ko_t1_nic", None), "秘鲁": ("ko_t1_per", None), "阿根廷": ("ko_t1_arg", None),
         "巴西": ("ko_t1_bra", None)}
    for name, (r, y0) in T.items():
        v = F[r]
        if y0 is None:
            said(f"{name} & {v[0]:.0f}—{v[0] // 100 * 100 + v[1]:.0f} & ", v[0], v[0] // 100 * 100 + v[1])
            peak = v[2]
        else:
            has(r, "1920–23")
            said(f"{name} & 1920—1923 & ", 1920, 1923)
            peak = v[0]
        digits = f"{peak:,.2f}".rstrip("0").rstrip(".") if peak != int(peak) else f"{peak:,.0f}"
        said(f"& {digits} \\\\", peak)
    has("ko_t1_hu1", "Hungary 1923-24")
    said("匈牙利 & 1923—1924 & 82.18 \\\\", 1923, 1924, F["ko_t1_hu1"][2])
    H = F["ko_t1_hu2"]
    said("匈牙利 & 1945—1946 & $1.295\\times10^{16}$ \\\\", H[0], 1900 + H[1], H[2] / 1e16, 10)
    assert H[2] == 1.295e16
    has("ko_t1_zw", "Zimbabwe 2007–09 2,600.2*")
    said("津巴布韦 & 2007—2009 & 2,600.2 \\\\", 2007, 2009, F["ko_t1_zw"][0])
    has("ko_t1_col", "Highest inflation per month (percent)")
    has("ko_t1_src", "Peter Bernholz", "Table 2.1")
    said("Koech（2011）表 1，转录自 Bernholz（2003）表 2.1，共 30 次，这里选 13 次", 2011, 1, F["ko_t1_src"][0],
         F["ko_t1_src"][1], F["ko_30"][0] + 1, 13)
    t = tex_text()
    table = t[t.index("\\begin{tabularx}"):t.index("\\end{tabularx}")]
    assert table.count("\\\\") - 1 == 13                                            # 13 rows under the head
    said("\\fig{hyper_peaks}{1980—2022 年几个国家的年通胀率", 1980, 2022)
    said("纵轴按 1 加通胀率取对数", 1)
    said("(a) 1980—1996 年的拉丁美洲，与 1981—1996 年的以色列（见本章的史料说明）；(b) 2000—2022 年的津巴布韦与委内瑞拉",
         1980, 1996, 1981, 1996, 2000, 2022)
    said("数据：国际货币基金组织，《世界经济展望》2026 年 10 月版数据库", 2026, 10)
    has("ko_cso", "July 2008", "estimates are much higher")
    said("津巴布韦是统计局最后一次公布的月度数字（2008 年 7 月）", Y["ko_cso"], month("ko_cso", "July"))
    # where the money came from
    has("ko_mostly", "mostly")
    has("ko_war", "war")
    has("ko_war2", "revolution", "the end of empires")
    said("1920 年代中欧的几次是这样", 1920)
    say("玻利维亚的赤字另有来由，与\\chref{ch:latamdebt}的债务危机连在一起")
    has("bo_oct82", "October 1982")
    said("玻利维亚 1982 年 10 月军人交出政权以后", F["bo_oct82"][0], month("bo_oct82", "October"))
    has("bo_arrears81", "rescheduled the year before")
    has("bo_noaccess", "essentially no access")
    has("bo_spending", "well beyond")
    has("bo10_indexation", "fiscal imbalances were at the heart of the problem")
    P = F["bo10_psbr"]
    said("巴西 1985 年的公共部门借款需要是 GDP 的 27.5\\%，去掉通胀的影响，运营赤字仍有 4.25\\%", P[1], P[0], P[2])
    has("kl_operational", "primary balance minus the real cost")
    D = F["bo10_argdeficit"]
    said("阿根廷民选政府接手的赤字是 1983 年 GDP 的 18\\%，1984 年压到 13\\%，1985 年 5.5\\%", D[1], D[0], D[3], D[2], D[5],
         D[4])
    Dl = F["boi_deficit12"]
    said("以色列 1980—1984 年公共部门的国内赤字，每年约相当于 GNP 的 12\\%", Dl[1], 1900 + Dl[2], Dl[0])
    has("ems_consensus", "widespread consensus")
    said("Easterly、Mauro 与 Schmidt-Hebbel 1992 年说", F["ems_wps"][0])


def cagan(F, Y, Q):
    O = Q["ems_opportunity"]
    has("ems_opportunity", "divided by one plus the inflation rate")
    said("月通胀 50\\% 时，这个代价是三分之一", F["fsv_cagan"][0])
    assert np.isclose(0.5 / 1.5, 1 / 3)
    say("手里的钱每月被征去三分之一（本书的计算）")
    said("持有货币一期的正确代价，是通胀率除以 1 加通胀率", 1)
    said("在 $\\pi=1/\\alpha$ 处最高（本书的推导）", 1)
    m = re.search(r"远低于元禄改铸的约 (\d+)\\%", chapter("ch17_tokugawa"))
    said("\\chref{ch:tokugawa}的元禄改铸，铸币税率约 32\\%", int(m.group(1)))
    has("gf_eq1", "Cagan money demand function")
    has("gf_antic", "period t+1 rate of inflation")
    has("gf_vt", "unobservable disturbance")
    said("卡甘的货币需求函数，Goodfriend 1979 年写作", Y["gf_eq1"])
    has("gf_alpha", "slope of the log of the demand for real balances", "α > 0")
    has("ems_pimax", "one over the coefficient on inflation", "constant semi-elasticity")
    # Cagan's estimates through Goodfriend's Table 2, and the maxima as simple monthly rates
    rows = {"奥地利": "gf_t2_at", "德国": "gf_t2_de", "希腊": "gf_t2_gr", "匈牙利": "gf_t2_hu", "波兰": "gf_t2_pl",
            "俄国": "gf_t2_ru"}
    al = {k: -F[r][0] for k, r in rows.items()}
    has("gf_t2_title", "CAGAN'S ESTIMATES OF α")
    said("卡甘自己估计了 $\\alpha$，Goodfriend 在表 2 里转录了：奥地利 8.55，德国 5.46，希腊 4.09，匈牙利 8.70，波兰 2.30，俄国 3.06",
         F["gf_t2_title"][0], *al.values())
    has("gf_t2_hu", "July '22 to Feb. '24")
    say("匈牙利是 1920 年代那一次")
    COVERED.append("匈牙利是 1920 年代那一次")
    said("换成普通的月通胀率，收入最多的一点在奥地利是 12.4\\%，德国 20.1\\%，希腊 27.7\\%，匈牙利 12.2\\%，波兰 54.5\\%，俄国 38.7\\%",
         *[simple(1 / a) for a in al.values()])
    above = [k for k, a in al.items() if simple(1 / a) >= F["fsv_cagan"][0]]
    assert above == ["波兰"], above
    said("除了波兰，都低于卡甘给恶性通胀定的门槛 50\\%", F["fsv_cagan"][0])
    said("若人们预期的就是每月 50\\% 以上的通胀", F["fsv_cagan"][0])
    # ex:hyperinflation-two
    E = example()
    said("取德国的 $\\alpha=5.46$，把零通胀时的实际货币量记为 1，即 $\\exp(\\gamma)=1$。政府每月的赤字相当于它的 4\\%", E["a"], 1, 1,
         100 * DEFICIT)
    said("（3）赤字是 2\\% 或 6\\% 时呢？", *[100 * d for d in OTHER_DEFICITS])
    said("解 $\\pi\\exp(-5.46\\pi)=0.04$，有两个根：$\\pi=0.0536$ 与 $\\pi=0.4386$，即月通胀 5.5\\% 与 55.1\\%", E["a"], DEFICIT,
         E["lo"], E["hi"], simple(E["lo"]), simple(E["hi"]))
    said("实际货币量分别是零通胀时的 74.6\\% 与 9.1\\%（本书的计算）", 100 * E["m_lo"], 100 * E["m_hi"])
    said("$\\pi=1/5.46$ 时，$S=1/(5.46\\,\\mathrm{e})\\approx6.74\\%$，对应月通胀 20.1\\%（本书的计算）", 1, E["a"], 1, E["a"],
         100 * E["smax"], simple(E["top"]))
    lo2, hi2, lo6, hi6 = E["lo0.02"], E["hi0.02"], E["lo0.06"], E["hi0.06"]
    said("赤字 2\\% 时，两个稳态是月通胀 2.3\\% 与 88.3\\%；6\\% 时是 11.5\\% 与 33.1\\%（本书的计算）", 2, simple(lo2),
         simple(hi2), 6, simple(lo6), simple(hi6))
    assert hi6 - lo6 < E["hi"] - E["lo"] < hi2 - lo2                                   # 赤字越大，两个稳态越靠近
    said("到 6.74\\% 合而为一", 100 * E["smax"])
    said("同一个 4\\% 的赤字，既可以配 5.5\\% 的通胀，也可以配 55.1\\%", 100 * DEFICIT, simple(E["lo"]), simple(E["hi"]))
    # expectations
    has("ems_kiguel89", "ever accelerating inflation", "Kiguel (1989)")
    said("Easterly 等人引 Kiguel 1989 年的看法说", F["ems_kiguel89"][0])
    has("ems_rodriguez", "definition of a hyperinflation")
    said("Rodríguez 1991 年把通胀高于收入最多的一点", F["ems_rodriguez"][0])
    # the deeper box
    a = E["a"]
    b1, b3 = BETAS
    lo, hi = E["lo"], E["hi"]
    said("本书用 SciPy 的 \\texttt{solve\\_ivp} 按 $\\alpha=5.46$、$d=0.04$ 积分这个方程。$\\beta=0.1$ 时 $\\alpha\\beta=0.546$", a,
         DEFICIT, b1, a * b1)
    s30, s70 = STARTS
    assert np.log1p(s30) < hi < np.log1p(s70) and np.log1p(s30) > lo
    said("预期从月通胀 30\\% 出发，降到低的稳态；从 70\\% 出发，已在高的稳态以上，一路加速", 100 * s30, 100 * s70)
    said("右边括号里的函数在 $\\pi^{e}=0$ 时为正", 0)
    said("$\\alpha\\beta<1$ 时", 1)
    said("$\\alpha\\beta>1$ 时", 1)
    said("$\\beta=0.3$ 时 $\\alpha\\beta=1.638$，从两处出发都走向高的稳态（本书的计算）", b3, a * b3)
    P = paths()
    assert abs(P[(b1, s30)][1][-1] - simple(lo)) < 0.01                           # back to 5.5 %
    assert P[(b1, s70)][1][-1] > 1000                                              # 一路加速
    assert all(abs(P[(b3, s)][1][-1] - simple(hi)) < 0.01 for s in STARTS)        # both to 55.1 %
    has("kl_twoeq", "Bruno and Fischer", "same budget deficit")
    # fig:hyper_cagan
    said("横线是 4\\% 的赤字，两个交点是\\exref{ex:hyperinflation-two}的两个稳态，最高点在月通胀 20.1\\% 处", 100 * DEFICIT,
         simple(E["top"]))
    said("(b) 赤字 4\\% 时预期通胀的路径：$\\beta=0.1$（实线）从 30\\% 出发回到 5.5\\%，从 70\\% 出发一路上升；$\\beta=0.3$（虚线）从两处出发都"
         "走向 55.1\\%", 100 * DEFICIT, b1, 100 * s30, simple(lo), 100 * s70, b3, simple(hi))
    said("(a) 稳态的铸币税（零通胀时实际货币量的百分比，每月）与月通胀率，$\\alpha=5.46$", a)
    # remonetisation
    said("预期的通胀从每月 55.1\\% 降到零，人们愿意持有的实际货币量从 9.1\\% 回到 100\\%，约为原来的 11 倍（本书的计算）", simple(hi),
         100 * E["m_hi"], 100, 1 / E["m_hi"])
    said("\\chref{ch:weimar}说，1923 年德国稳定以后钞票增加", 1923)
    B = F["bo10_cruzado_base"]
    has("bo10_cruzado_base", "March and April 1986", "more or less unchanged")
    said("巴西 1986 年 3、4 月物价大体未动，基础货币两个月增加了 36\\%", B[0], 3, 4, B[2])
    assert B[1] == 2
    has("bo10_remonetize", "remonetization", "overestimate the extent and sustainability")


def four(F, Y, Q):
    said("萨金特（Thomas J. Sargent，1943 年生）1982 年的论文", None, 1982)
    has("s_three", "Simultaneously and abruptly three things happened")
    has("s_auscommit", "new independent central bank", "advances of notes")
    has("s_hungarybank", "full security of gold or foreign bills")
    L = F["s_limits"]
    has("s_limits", "billion marks")
    said("德国在稳定时发行的新钱地租马克有两道上限：发行总额 32 亿，借给政府的至多 12 亿", L[0] * 1e9, L[1] * 1e9)
    has("s_budgetscope", "deliberate, permanent actions")
    has("s_ausloan", "gold crowns")
    has("s_hungary", "gold krones", "placed abroad in July 1924")
    said("奥地利一笔 6.5 亿金克朗（按黄金计值的克朗）的国际贷款，匈牙利 1924 年 7 月在国外发行 2.5 亿金克朗的重建贷款", F["s_ausloan"][0] * 1e6,
         F["s_hungary"][1], month("s_hungary", "July"), F["s_hungary"][0] * 1e6)
    has("ko_stabilized", "independent central bank", "fiscal regime", "credible exchange rate stabilization")
    has("ko_overnight", "virtually overnight")
    V, V2 = F["ko_vegh"], F["ko_vegh2"]
    said("他引 Végh 1991 年的数字举例：稳定以前的 12 个月里，匈牙利与德国的月通胀平均是 19,800\\% 与 455.1\\%，稳定以后一年里降到 1.3\\% 与 "
         "0.3\\%", V2[2], V[0], V[1], V[2], V2[0], V2[1])
    assert V[1] > 10 * F["ko_t1_hu1"][2] and V[1] < F["ko_t1_hu2"][2]             # 按数量级，是 1946 年那一次
    say("按数量级，这里的匈牙利是 1946 年那一次（本书的解读）")
    COVERED.append("按数量级，这里的匈牙利是 1946 年那一次（本书的解读）")
    A = F["s_ausabrupt"]
    has("s_ausabrupt", "abruptly stabilized in August 1922")
    G = F["s_ausaug"]
    has("s_ausaug", "three protocols on 2 October 1922")
    said("奥地利的克朗在 1922 年 8 月突然稳住，比 10 月 2 日签署的三份议定书还早", A[1], month("s_ausabrupt", "August"),
         month("s_ausaug", "October"), G[2])
    # the Soviet Union and the three of 1948-1949 (Chapters 31 and 35)
    said("1924 年 3 月旧卢布按 5 万个 1923 年版换一个新卢布收回", 1924, 3, 5e4, 1923)
    said("Koech 的表里，苏联 1922—1924 年的月通胀最高是约 279\\%", F["ko_t1_su"][0], 1924, F["ko_t1_su"][2])
    said("\\chref{ch:reconstruction}讲过 1948—1949 年的三次", 1948, 1949)
    said("Koech 的表里，中国 1947—1949 年的月通胀最高是约 4,209\\%", F["ko_t1_cn"][0], 1949, F["ko_t1_cn"][2])


def y1985(F, Y, Q):
    said("\\section{1985 年：玻利维亚与以色列}", F["bo_aug29"][1])
    has("bo_unified", "black-market rate")
    has("bo_subsidies", "very low petroleum prices", "largely eliminated")
    has("bo_taxbase", "broadening the tax base")
    has("ds_art41", "libre importación", "salud pública", "seguridad del Estado")
    assert article("ds_art41") == 41 and article("ds_art42") == 42 and article("ds_art55") == 55
    said("一切进口都要缴 10\\% 的关税", F["ds_art42"][0])
    has("ds_art55", "libremente convenir o rescindir contratos de trabajo", "Ley General del Trabajo")
    M = F["bo_mission"]
    has("bo_mission", "arrived in La Paz", "initial assessment")
    said("9 月 26 日，基金组织的代表团到拉巴斯考察新政策", month("bo_mission", "September"), M[0])
    has("bo_morefiscal", "additional fiscal measures", "sufficient basis to open negotiations")
    said("玻利维亚广义政府的赤字 1984 年是 GDP 的 22.7\\%，1985 年 8.8\\%，1986 年 2.4\\%", 1984, deficit("BOL", 1984), 1985,
         deficit("BOL", 1985), 1986, deficit("BOL", 1986))
    has("bo_peg", "anchor for price expectations")
    has("bo_reserves", "lacked the reserves")
    has("bo_floated", "officially floated the peso", "stepped up the level of intervention")
    has("bo_succeeded", "the strategy succeeded")
    has("bo_november", "In late November", "returned to La Paz")
    said("11 月底，代表团回到拉巴斯谈判", month("bo_november", "November"))
    has("bo_tin", "world tin prices", "principal exports", "by allowing the exchange rate to depreciate")
    assert F["bo_tin"][0] == 1 / 3
    say("当局的应对是让汇率贬值约三分之一，他说，这增强了信心")             # the confidence came from the response
    has("bo_strike", "general strike", "in protest", "to maintain control of the economy")
    has("bo_confidence", "Confidence was bolstered", "reacted to a series of shocks")
    has("bo_sachs", "economic advisor", "against accepting the Fund's recommendation")
    has("bo_nowait", "never seriously questioned within the Fund")
    has("bo_moot", "essentially moot")
    J = F["bo_june19"]
    has("bo_june19", "no one on the Board questioned", "accumulation of arrears to banks")
    said("1986 年 6 月 19 日，执行董事会批准了备用安排", J[1], month("bo_june19", "June"), J[0])
    said("\\chref{ch:latamdebt}讲了 1988 年的回购", 1988)
    # Israel
    said("以色列银行在 1985 年的年报里说", F["boi_title"][0])
    I = F["boi_23"]
    said("1984 年 9、10 月通胀达到每月 23\\%", I[1], 9, 10, I[0])
    has("boi_23", "national unity", "hyperinflation")
    has("boi_tripartite", "Histadrut", "employers' organization")
    Fi = F["boi_first"]
    has("boi_first", "general price freeze", "from November 1984 to January 1985")
    said("第一个协议从 1984 年 11 月到 1985 年 1 月", Fi[0], month("boi_first", "November"), Fi[1], month("boi_first", "January"))
    Fi2 = F["boi_first2"]
    has("boi_first2", "December and January")
    said("把月通胀压到 12 月与 1 月的 4\\%—5\\%", 12, 1, Fi2[0], Fi2[1])
    Fa = F["boi_failed"]
    has("boi_failed", "second and third", "second quarter of 1985")
    said("1985 年第二季度通胀又回到每月 14\\%", Fa[1], Fa[0])
    has("boi_short", "only for a short period")
    said("1985 年 7 月初开始的稳定计划不一样", F["boi_july"][0], month("boi_july", "July"))
    C = F["boi_cut15b"]
    has("boi_cut15", "deep budget cut")
    said("目标是让赤字比 1984/85 财年少 15 亿美元，并决定解雇 1 万名公共部门雇员", C[1], C[2], C[0] * 1e9, F["boi_dismiss"][0])
    D = F["boi_devalue"]
    said("7 月 1 日，谢克尔对美元贬值 18.8\\%，此后稳定在约 1.5 新谢克尔兑 1 美元，只许在 2\\% 的区间里波动", month("boi_devalue", "July"),
         D[0], D[2], F["boi_band"][0], 1, F["boi_band"][1])
    has("boi_band", "NIS 1.5 per dollar")
    has("boi_conditional", "conditional on a wage freeze")
    has("boi_condwage", "conditional on economic developments")
    has("boi_freeze", "most prices in the economy were frozen")
    has("boi_anchor", "principal anchor for prices")
    T = F["boi_49"]
    has("boi_49", "gradually dismantle", "today only 49 percent")
    said("1986 年 1 月起，政府逐步放开价格管制，到年报写成时，消费物价指数里只剩 49\\% 的项目还受管制", T[0],
         month("boi_49", "January"), T[1])
    G = F["boi_grant"]
    has("boi_grant", "U.S. government commitment", "special $1.5 billion grant")
    said("美国承诺在两年里另给 15 亿美元的特别赠款", G[0] * 1e9)
    assert G[1] == 2
    R = F["boi_result"]
    has("boi_result", "August-December 1985", "January-April 1986")
    said("月通胀 1985 年 8—12 月降到 2.7\\%，1986 年 1—4 月只有 1.3\\%", R[2], 8, 12, R[1], R[4], 1, 4, R[3])
    said("前面那每年约 12\\% 的国内赤字，1985 年大为改善，下半年只有 GNP 的 6\\%", F["boi_deficit12"][0], F["boi_deficit12"][3],
         F["boi_deficit6"][0])
    has("boi_deficit6", "second half of the year")
    has("boi_fewer", "not as much as envisaged")
    has("kl_during", "improved during the period of price controls")
    has("kl_lavi", "turned into a surplus", "Lavy", "few thought politically feasible")
    has("boi_alone", "fiscal and monetary restraint alone", "greatly harming economic activity")
    has("boi_reasons", "deep-rooted", "almost full indexation of wages")
    assert F["boi_reasons"][0] == 2
    has("boi_suspended", "temporarily suspended", "immediately awarded")
    said("马上补了 14\\% 的工资", F["boi_suspended"][0])
    has("boi_indexation", "sharp rise in real wages", "thwarting the stabilization plan")
    W = F["boi_twelve"]
    has("boi_twelve", "intended to be temporary", "three monthly instalments beginning in December 1985")
    said("双方商定从 1985 年 12 月起分三个月补发 12\\%", W[2], month("boi_twelve", "December"), W[0])
    assert W[1] == 3
    # the box of the two stabilisations, and the definitions in the text before it
    has("kl_orthdef", "do not include incomes policies")
    has("kl_hetdef", "temporary use of price and wage controls", "freeze", "tight fiscal and financial policies",
        "fixed exchange rate")
    has("kl_bolivia", "orthodox stabilization of August 1985")
    has("kl_onlytwo", "the Israeli program of 1985")
    said("按这个定义，玻利维亚 1985 年 8 月的稳定是正统的，以色列 1985 年的计划是异端的", F["kl_bolivia"][0],
         month("kl_bolivia", "August"), F["kl_onlytwo"][1])
    said("\\begin{compare}{1985 年的两种稳定}", F["bo_aug29"][1])
    said("赤字比上一财年少 15 亿美元，解雇 1 万名公共部门雇员", C[0] * 1e9, F["boi_dismiss"][0])
    said("先贬值 18.8\\%，再稳定在约 1.5 新谢克尔兑 1 美元", D[2], F["boi_band"][0], 1)
    said("美国两年 15 亿美元的特别赠款", G[0] * 1e9)
    said("1987 年通胀 14.6\\%", 1987, cpi("BOL", 1987))
    said("月通胀 1985 年 8—12 月 2.7\\%，1986 年 1—4 月 1.3\\%", R[2], 8, 12, R[1], R[4], 1, 4, R[3])
    has("kl_hyperorth", "explosive and does not display inertia")
    has("kl_coordinate", "coordinating device")
    has("kl_onlytwo", "Israeli program of 1985")
    # Olivera-Tanzi and the tax lag
    has("kl_ot", "Olivera-Tanzi effect")
    has("boi_timelag", "time-lag in paying tax liabilities")
    b, a = F["boi_result"][0], F["boi_result"][1]
    said("（1）以色列稳定以前的月通胀 14\\% 与稳定以后的 2.7\\%", b, a)
    up = 1 + F["bo_23500"][4] / 100
    said("（2）玻利维亚 12 个月涨 23,500\\%", F["bo_23500"][5], F["bo_23500"][4])
    said("（1）$1/1.14=87.7\\%$，$1/1.027=97.4\\%$，单这一项就让税收的实际值多出约十分之一（本书的计算）", 1, 1 + b / 100,
         100 / (1 + b / 100), 1, 1 + a / 100, 100 / (1 + a / 100))
    assert abs((1 + b / 100) / (1 + a / 100) - 1.1) < 0.02
    m = 100 * (up ** (1 / 12) - 1)
    said("（2）一年涨到 236 倍，每月是 $236^{1/12}-1=57.7\\%$；税收只值 $1/1.577=63.4\\%$（本书的计算）", up, up, 1, 12, 1, m, 1,
         1 + m / 100, 100 / (1 + m / 100))
    said("政府收到的税只值原来的 $1/(1+\\pi)$", 1, 1)
    O = F["kl_ot_israel"]
    has("kl_ot_israel", "hard to quantify")
    said("以色列估计约为 GDP 的 1.5\\%，约占财政改善的四分之一", O[0])
    assert F["kl_quarter"][0] == 0.25
    has("kl_ot_caution", "likely to fail")


def repeated(F, Y, Q):
    B3, A8 = F["bo10_brazil3"], F["bo10_arg8"]
    said("巴西 1985 年的消费物价是 1984 年的三倍多，1986 年 2 月一个月就涨了 12.5\\%", B3[0], B3[2], B3[3],
         month("bo10_brazil3", "February"), B3[4])
    said("阿根廷 1985 年的物价平均是上一年的近 8 倍，年中的涨速折成年率在 2,300\\% 以上", A8[0], A8[1], A8[2])
    has("bo10_heterodox", "deindexation and the introduction of a new currency", "a few months later")
    has("bo10_austral", "June 1985", "pegged to the U.S. dollar")
    said("阿根廷 1985 年 6 月推出新货币奥斯特拉尔，钉住美元", F["bo10_austral"][0], month("bo10_austral", "June"))
    has("bo10_austral2", "level of U.S. inflation")
    A3 = F["bo10_austral3"]
    said("到年底物价每月仍涨 2\\%—3\\%，美国每年约 3\\%", *A3)
    has("bo10_paper", "well designed on paper", "too ambitious", "Alfonsin government")
    has("bo10_elections", "November elections")
    said("11 月选举以前", month("bo10_elections", "November"))
    K = F["kl_austral_def"]
    said("总预算赤字从 1985 年上半年约 GDP 的 10\\% 降到下半年的 2.5\\%，1986 年第一季度又超过 4\\%，到 1987 年超过 6\\%", K[1], K[0],
         K[2], K[3], K[4], K[5], K[6])
    has("kl_austral_def", "first quarter")
    has("kl_alfonsin", "failed to seize this opportunity")
    has("kl_nonpersistent", "nonpersistent heterodox programs", "1985")
    said("巴西 1986 年 2 月底推出克鲁扎多计划", Y["bo10_heteroel"], 2)
    assert month("bo10_brazil3", "February") == 2
    Cz = F["bo10_cruzado"]
    has("bo10_cruzado", "cruzado", "temporarily frozen")
    said("新货币克鲁扎多合 1,000 个旧克鲁塞罗，物价暂时冻结，名义工资却平均提高 15\\%", Cz[0], Cz[1])
    said("此后工资冻结一年，除非物价期间上涨 20\\%", F["bo10_wages"][0])
    has("bo10_trigger", "crawling peg was suspended")
    has("bo10_unchanged", "essentially unchanged")
    assert "Cruzado" in column("note")["kl_populist"]
    has("kl_populist", "ignored the fiscal side completely")
    has("kl_shortages", "widespread shortages", "black markets", "prices exploded")
    said("1987 年 2 月，巴西宣布暂停向银行付息", F["bo10_moratorium"][0], month("bo10_moratorium", "February"))
    Br = F["bo10_bresser"]
    has("bo10_april", "end of April", "finance minister")
    has("bo10_bresser", "90-day freeze", "tightening of monetary policy", "small fiscal correction")
    said("4 月底财政部长换人，6 月 12 日推出的布雷塞尔计划，又要工资与物价冻结 90 天", month("bo10_april", "April"),
         month("bo10_bresser", "June"), Br[0], Br[2])
    # fig:hyper_brazil
    said("巴西的月通胀率，1980—1996 年", 1980, 1996)
    said("1986 年 2 月底的克鲁扎多计划，1990 年 3 月的科洛尔计划，1994 年 2 月 28 日宣布、7 月 1 日发行新货币的雷亚尔计划", Y["bo10_heteroel"],
         2, Y["tdw_collor"], 3, Y["tdw_feb28"], 2, F["tdw_feb28"][0], month("tdw_float", "July"), F["tdw_float"][0])
    said("数据：巴西地理统计局，SIDRA 表 1737", 1737)
    assert "table 1737" in data_meta(IPCA)["title"]
    has("kl_single", "chronic high inflation")
    has("kl_dangerous", "more costly, even, than simply postponing stabilization")
    has("kl_cycles", "ended up in hyperinflation")
    has("kl_cycles2", "not accidental")
    has("kl_anticipate", "anticipate this policy")
    said("在他们看来，阿根廷与巴西 1989、1990 年的恶性通胀", *F["kl_attributable"])
    has("kl_attributable", "failure of the heterodox experiments")
    # Menem
    has("tdw_menem", "more than doubling every month", "inaugurated as president in July 1989")
    said("1989 年 7 月梅内姆（Carlos Menem，1930—2021）就任阿根廷总统时", F["tdw_menem"][0], month("tdw_menem", "July"),
         F["loc_menem_d"][0], F["loc_menem_e"][0])
    said("阿根廷的 GDP 平减指数 1989 年上涨 3,046.1\\%，1990 年 2,078.3\\%", 1989, deflator()[1989], 1990, deflator()[1990])
    has("tdw_bonex", "froze time deposits", "denominated in U.S. dollars")
    said("1990 年 1 月的“博内克斯计划”", F["tdw_bonex"][0], month("tdw_bonex", "January"))
    has("tdw_bonex2", "opposite of what was intended", "capital flight intensified")
    # Collor
    has("tdw_collor", "the following March", "floating exchange rate", "temporary freeze on price increases")
    said("1990 年 3 月，科洛尔（Fernando Collor de Mello，1949 年生）就任总统", Y["tdw_collor"], 3, F["loc_collor"][0])
    has("tdw_collor2", "not a great success")
    said("1990 年 1—3 月每月上涨 67.6\\%、75.7\\% 与 82.4\\%，4 月降到 15.5\\%", 1990, 1, 3, ipca_m("199001"),
         ipca_m("199002"), ipca_m("199003"), 4, ipca_m("199004"))
    assert ipca_m("199005") < ipca_m("199006") < ipca_m("199007")                 # 此后又回升
    has("kl_notstopped", "very tight monetary policy and a significant fiscal adjustment")
    # Cavallo and the Convertibility Law
    has("tdw_cavallo", "end of January 1991", "minister of the economy")
    said("阿根廷的转折在 1991 年。1 月底，卡瓦略（Domingo Felipe Cavallo，1946 年生）出任经济部长", F["tdw_cavallo"][1], 1,
         F["loc_cavallo"][0])
    Cv = F["tdw_convertibility"]
    assert Cv == F["ley_sancion"]
    said("3 月 27 日，国会通过《兑换法》", month("tdw_convertibility", "March"), Cv[0])
    L1 = F["ley_art1"]
    has("ley_art1", "abril de 1991", "DIEZ MIL AUSTRALES")
    said("1991 年 4 月 1 日起，1 万奥斯特拉尔兑 1 美元", L1[1], 4, L1[0], L1[2], 1)
    said("中央银行的储备不得少于基础货币的 100\\%",
         F["ley_art4"][0])
    has("ley_art7", "indexación por precios")
    has("tdw_feared", "overvalued currency", "politically feasible")
    has("tdw_seigniorage", "small primary surplus with seigniorage revenues", "wipe out that cushion")
    has("tdw_primary", "large primary surplus", "a few years")
    has("tdw_worked", "worked as intended", "April 1, 1991")
    assert F["tdw_worked"] == L1[:2]
    said("平减指数 1991 年上涨 140.5\\%，1992 年 16.1\\%", 1991, deflator()[1991], 1992, deflator()[1992])
    has("tdw_collapse0", "total collapse in 2001-02")
    said("十年以后，宽松的财政与强势的货币之间的紧张酿成了 2001—2002 年的全面崩溃，货币失去了四分之三的价值", F["tdw_collapse0"][0], 2002)
    assert F["tdw_collapse"][0] == 0.75 and F["tdw_collapse0"][0] - F["ley_art1"][1] == 10
    # the box of the two currencies
    said("\\begin{compare}{阿根廷的两次新货币}{奥斯特拉尔计划（1985）}{兑换法（1991）}", F["bo10_austral"][0], L1[1])
    said("1985 年 6 月推出奥斯特拉尔，钉住美元", F["bo10_austral"][0], 6)
    said("1991 年 4 月 1 日起 1 万奥斯特拉尔兑 1 美元", L1[1], 4, L1[0], L1[2], 1)
    said("赤字从 GDP 的约 10\\% 降到 2.5\\%，1987 年又超过 6\\%", K[0], K[2], K[5], K[6])
    said("年底物价每月仍涨 2\\%—3\\%", A3[0], A3[1])
    said("1989—1990 年恶性通胀", *F["kl_attributable"])
    said("平减指数 1992 年上涨 16.1\\%", 1992, deflator()[1992])
    said("2001—2002 年崩溃", F["tdw_collapse0"][0], 2002)
    # Cardoso and the real
    Cd = F["tdw_cardoso"]
    has("tdw_cardoso", "fourth finance minister in the space of six months")
    said("1993 年 5 月，卡多佐（Fernando Henrique Cardoso，1931 年生）成为半年里的第四位财政部长", Cd[0], month("tdw_cardoso", "May"),
         F["loc_cardoso_d"][0])
    assert Cd[1:] == [4, 6]
    has("tdw_inertial", "inertial inflation had created such a large fiscal deficit")
    has("tdw_firststep", "market expectations and contract-writing practices")
    has("tdw_dollarindex", "linked to the U.S. dollar", "backward-looking indexing")
    said("\\begin{case}{巴西 · 1993—1995 · 先有单位，后有货币}", Cd[0], Y["tdw_47"])
    said("1994 年 2 月 28 日，当局宣布了后来所称的雷亚尔计划", Y["tdw_feb28"], month("tdw_feb28", "February"),
         F["tdw_feb28"][0])
    has("tdw_midyear", "middle of the year")
    has("lei_title", "9.069", "29 DE JUNHO DE 1995")
    Lt, La, Lp = F["lei_title"], F["lei_art1"], F["lei_parity"]
    said("1995 年 6 月 29 日的第 9.069 号法律记下了这一步：1994 年 7 月 1 日起", Lt[1], 6, Lt[0], La[1], 7, La[0])
    has("lei_parity", "30 de junho de 1994", "Unidade Real de Valor")
    said("等于中央银行定下的 1994 年 6 月 30 日 URV 与克鲁塞罗雷亚尔的比价", Lp[3], 6, Lp[2])
    has("lei_art3", "prévia vinculação de reservas internacionais")
    has("lei_onedollar", "um dólar dos Estados Unidos da América para cada REAL emitido")
    said("每发行一雷亚尔对应一美元")
    has("lei_modify", "poderá modificar a paridade")
    has("tdw_noboard", "No currency board")
    has("tdw_float", "allowed to float", "below parity with the dollar")
    said("7 月 1 日雷亚尔发行时", month("tdw_float", "July"), F["tdw_float"][0])
    said("从 2 月底到 7 月 1 日，价格用 URV 来记", 2, 7, 1)
    T47 = F["tdw_47"]
    said("月通胀从 1994 年 6 月的 47\\% 降到八个月以后的略高于 1\\%，实际 GDP 当年增长 5.7\\%", T47[1], month("tdw_47", "June"),
         T47[0], T47[2], F["tdw_57"][0])
    assert T47[3] == 8
    said("按广义消费者价格指数，1994 年 6 月上涨 47.43\\%，7 月 6.84\\%，1995 年 2 月 1.02\\%", 1994, 6, ipca_m("199406"), 7,
         ipca_m("199407"), 1995, 2, ipca_m("199502"))
    assert round(ipca_m("199406")) == T47[0] and 1 < ipca_m("199502") < 1.1        # the IPCA agrees with Boughton
    has("tdw_staffdoubt", "remained skeptical")
    has("tdw_exceeded", "exceeded what the Fund had insisted upon")


def test(F, Y, Q):
    G = F["gf_german3"]
    has("gf_german3", "Cagan's, Sargent's, and my estimates")
    said("德国的 $\\alpha$，卡甘约 5.5，萨金特约 6.0，他自己约 5.3", *[-g for g in G])
    assert G[0] == F["gf_t2_de"][0]
    At, St, Gt = F["gf_t2_at"], F["gf_t3_at"], F["gf_t1_at"]
    said("奥地利差得远，卡甘约 8.6，萨金特约 0.3，Goodfriend 约 3.1", -At[0], -St[0], -Gt[1])
    has("gf_t2_band", "90 percent confidence band")
    said("卡甘自己算的 90\\% 置信区间，奥地利是约 4.4 到 31，德国只是约 5.1 到 6.1", F["gf_t2_band"][0], At[1], At[2],
         F["gf_t2_de"][1], F["gf_t2_de"][2])
    said("萨金特的 0.311，标准误是 1.570", -St[0], St[1])
    said("照这个点估计，奥地利收入最多的一点要到每月上涨约 2,390\\%（本书的计算）", simple(1 / -St[0]), slack=5)
    assert -St[0] < St[1]                                                           # 离零不到一个标准误
    has("gf_precision", "Sargent's appears much worse")
    has("gf_khan", "Durbin-Watson", "residual correlation")
    said("Khan 1975 年算出的德宾—沃森统计量", F["gf_khan"][0])
    has("gf_misspec", "misspecification")
    E11 = F["ems_11"]
    has("ems_11", "high-inflation countries")
    said("Easterly 等人用 1960—1990 年 11 个高通胀国家的数据重估", E11[4], E11[5], E11[1])
    has("ems_sensitive", "specification selection")
    has("ems_six", "no Laffer curve exists", "always rises with inflation")
    said("逐国估计，有六个国家根本没有拉弗曲线")
    assert F["ems_six"][0] == 6
    I3 = F["ems_israel313"]
    has("ems_israel313", "does not differ significantly from 1", "Cagan form", "non-linear specification")
    said("收入最多的年通胀却从卡甘形式的 313\\% 降到他们非线性形式的 202\\%", I3[1], I3[2])
    has("ems_266", "no Laffer curve exists under the linear (Cagan) specification")
    said("让半弹性随通胀变化，顶点在每年 266\\%", F["ems_266"][0])
    has("ems_panel", "panel estimations")
    # Hungary 1946
    said("匈牙利 1946 年是一个干净的检验", F["mnb_record"][1])
    has("mnb_title", "September 2016")
    said("据匈牙利国家银行 2016 年文集里 Eperjesi、Horváth 与 Vajda 写的一章", F["mnb_title"][0])
    has("mnb_authors", "Zoltán Eperjesi, Zoltán Horváth, Kitti Vajda")
    has("mnb_deficit", "accelerating rate", "banknotes")
    has("mnb_taxpengo", "from January 1946", "accelerated the inflation")
    said("1946 年 1 月起推出的“税收潘戈”", F["mnb_taxpengo"][0], month("mnb_taxpengo", "January"))
    has("mnb_taxpengo2", "public taxes, public utility fees", "strict maturity deadlines")
    has("mnb_taxindex", "retail price index")
    R = F["mnb_record"]
    # the volume's 'devaluation of 348.46 per cent' is the rise of prices that day: 11 hours to double (the 史料说明)
    assert abs(24 * np.log(2) / np.log(1 + R[2] / 100) - R[3]) < 0.5
    said("1946 年 7 月 10 日，物价一天上涨约 348\\%，11 小时之内就几乎翻了一番", R[1], month("mnb_record", "July"), R[0], R[2], R[3])
    has("mnb_functions", "lost all of its former functions", "gold, foreign currency or ordinary commodities")
    Fo = F["mnb_forint"]
    has("mnb_forint", "1 August 1946", "200 million tax pengős")
    said("8 月 1 日的稳定", month("mnb_forint", "August"), Fo[0])
    has("mnb_restructure", "unavoidable")
    said("2 亿税收潘戈折合 1 个新的福林", Fo[3] * 1e6, Fo[4])
    has("mnb_gold", "Soviet Union", "returning the MNB's seized gold reserves")
    said("美国在 8 月 6 日归还了被运往西方的匈牙利国家银行的黄金储备", month("mnb_gold", "August"), F["mnb_gold"][0])
    has("mnb_shortage", "consciously generated cash shortage")
    has("mnb_stable", "the value of the forint became stable")
    # Zimbabwe
    has("ko_march07", "March 2007")
    said("把它的恶性通胀从 2007 年 3 月算起，到 2009 年放弃本币为止", F["ko_march07"][0], month("ko_march07", "March"),
         F["ko_ended2"][0])
    has("ko_ended", "abandoned")
    has("imf_dollarization", "full dollarization in late 2008")
    said("它在 2008 年底转向完全美元化", F["imf_dollarization"][0])
    said("津巴布韦的消费物价 2008 年上涨 231,150,889.4\\%，2009 年 6.2\\%", 2008, cpi("ZWE", 2008), 2009, cpi("ZWE", 2009))
    # what it cost
    has("ko_adverse", "wealth and savings are wiped out within months", "especially those on fixed incomes")
    say("Koech 说，恶性通胀几个月之内就抹掉财富与储蓄，基本商品的价格许多人买不起，靠固定收入过活的人尤其如此")
    has("ko_lost", "the local legal tender lost more")
    has("ko_lost2", "99.9 percent of its value", "Hanke")
    assert F["ko_lost"][:2] == [2007, 2008]
    said("他转述的估计是，2007 年到 2008 年，津巴布韦的法定货币失去了 99.9\\% 以上的价值", *F["ko_lost"][:2],
         F["ko_lost2"][0])
    has("ko_wiped", "by 2008, they wiped out the wealth of citizens")
    has("ko_halfcentury", "set the country back more than a half century")
    said("到 2008 年，恶性通胀与经济困境抹掉了公民的财富，让国家倒退了半个多世纪", F["ko_wiped"][0])
    Qs = F["imf_quasi"]
    has("imf_quasi", "nominally at par to the US dollar")
    said("2016—2018 年的大额财政赤字靠发行名义上与美元等值的准货币工具融资", Qs[0], 2000 + Qs[1])
    has("imf_halt", "since September 2018")
    said("2018 年 9 月起，政府停止用这种工具为赤字融资，2019 年 2 月推出新的本币", F["imf_halt"][0], month("imf_halt", "September"),
         F["imf_newcurrency"][0], month("imf_newcurrency", "February"))
    Z = F["imf_165"]
    has("imf_165", "as of September 23", "in August")
    said("到 9 月 23 日，它从 1 比 1 贬到 16.5 兑 1 美元，8 月的年通胀接近 300\\%", month("imf_165", "September"), Z[4], 1, 1, Z[3],
         1, month("imf_165", "August"), Z[5])
    said("2020 年的消费物价上涨 557.2\\%", 2020, cpi("ZWE", 2020))
    # Venezuela
    V = {y: cpi("VEN", y) for y in (2016, 2018, 2019, 2021, 2022)}
    said("它的消费物价 2016 年上涨 254.9\\%，2018 年 65,374.1\\%，2019 年 19,906\\%，2021 年 1,588.5\\%，2022 年 186.5\\%",
         *[x for y, v in V.items() for x in (y, v)])
    Dv = {y: deficit("VEN", y) for y in (2018, 2019, 2021)}
    said("广义政府的赤字 2018 年是 GDP 的 31.9\\%，2019 年 10.8\\%，2021 年 4.8\\%", *[x for y, v in Dv.items() for x in (y, v)])
    assert list(Dv.values()) == sorted(Dv.values(), reverse=True)                   # 赤字与通胀一起下降
    assert all(cpi("VEN", y) > cpi("VEN", y + 1) for y in range(2018, 2022))
    say("萨金特的四次靠的是一次让人相信的体制转变；委内瑞拉没有这样的一天，预期也就没有一夜之间改过来，这与他的说法相合（本书的解读）")


def debate(F, Y, Q):
    has("kl_fiscal", "Europe in the 1920s", "Bolivia", "primarily a fiscal phenomenon")
    said("1920 年代欧洲与后来玻利维亚的传统恶性通胀", F["kl_fiscal"][0])
    has("kl_manyecon", "sufficient to bring down inflation", "irrelevant")
    has("kl_notsufficient", "necessary but not sufficient", "short or even in the medium run")
    M, M2 = F["kl_mexico"], F["kl_mexico2"]
    has("kl_mexico", "virtually eliminated by 1983")
    said("1983 年运营赤字几乎消除", M[2])
    said("大幅贬值却把通胀从 1981 年的 28\\% 推到 1983 年的 100\\%，1987 年运营预算有盈余", M2[1], M2[0], M2[3], M2[2],
         F["kl_mexico87"][0])
    has("kl_mexico87", "surplus in its operational balance")
    has("ems_hyp1", "left-hand side of the Laffer curve")
    has("ems_hyp2", '"wrong" side')
    has("ems_hyp2b", "high-inflation equilibrium", "nominal anchor", "Bruno and Fischer")
    has("ems_hyp3", "accelerating")
    has("ems_measure", "conventional but wrong measures of inflation")
    t = tex_text()
    part = t[t.index("\\section{争论}"):t.index("\\begin{deeper}[史料说明]")]
    assert part.count("\\subsubsection{") == 2


def deeper(F, Y, Q):
    S2, S3 = F["gf_t2_src"], F["gf_t3_src"]
    has("gf_t2_src", "Cagan [1956], Table 3, page 43")
    has("gf_t3_src", "Sargent's [1977], Table 2, p. 76")
    said("卡甘 1956 年的原文本书没有取得", S2[0])
    said("他的 $\\alpha$ 与萨金特 1977 年的估计，据 Goodfriend 1979 年工作论文的表 2 与表 3，分别注明取自卡甘的表 3（第 43 页）与萨金特的表 2（第 76 页）",
         S3[0], Y["gf_title"], F["gf_t2_title"][0], F["gf_t3_title"][0], S2[1], S2[2], S3[1], S3[2])
    said("本书按他正文里 $\\alpha>0$ 的写法去掉了负号", 0)
    for r in ("gf_t1_at", "gf_t2_de", "gf_t3_at"):
        assert F[r][0 if r != "gf_t1_at" else 1] < 0, r                             # the tables print negatives
    has("gf_t1_title", "TABLE 1")
    said("萨金特 1982 年论文的引文", 1982)
    has("ko_t1_src", "Bernholz", "2003")
    said("Koech 的表 1 转录自 Bernholz 2003 年的书", 1, F["ko_t1_src"][0])
    mx = ipca().loc["198901":"199312"].astype(float)
    assert mx.idxmax() == "199003"
    said("巴西的最高月通胀，表里是 84.32\\%，广义消费者价格指数的最高月份是 1990 年 3 月的 82.39\\%", F["ko_t1_bra"][2], 1990, 3,
         mx.max())
    B, Sa = F["bo_23500"], F["sa88_april"]
    has("sa88_april", "by August 1985")
    has("bo_23500", "before a successor government")
    has("bo_aug29", "new policy regime on August 29, 1985")                          # “before … could introduce a new policy regime”
    said("Boughton 说新政府推出新政策以前的 12 个月是 23,500\\%，萨克斯说 1985 年 8 月达到 24,000\\%", B[5], B[4], Sa[1],
         month("sa88_april", "August"), Sa[2])
    said("《世界经济展望》的 1985 年平均是 11,749.6\\%", 1985, cpi("BOL", 1985))
    said("Boughton 的 1982 年将近 300\\%、1984 年 2,000\\% 以上，与数据库的年平均 123.6\\% 与 1,281.3\\% 也不同", B[1], B[0], B[3],
         B[2], cpi("BOL", 1982), cpi("BOL", 1984))
    assert cpi("BOL", 1982) < B[0] and cpi("BOL", 1984) < B[2]
    E = F["br_else"]
    has("br_else", "ended a severe hyperinflation in early 1986", "resumed growth in 1987")
    said("引布洛与罗戈夫说玻利维亚 1986 年初结束了恶性通胀，法令却是 1985 年 8 月的", E[0], F["ds_sign"][1], 8)
    # Cagan's end can move to early 1986 only if the relapse went above 50 % a month; the snapshots hold no monthly
    # Bolivian prices, so the text says the two dates may agree, not that they do
    has("kl_bolivia2", "briefly reemerged")
    said("结束要等月涨幅在 50\\% 以下保持一年；1985 年底那次反复若又越过 50\\%，结束就推到 1986 年初，Koech 的表也写作 1984—1986 年",
         F["fsv_cagan"][1], 1985, F["fsv_cagan"][1], E[0], F["ko_t1_bol"][0], 1986)
    said("反复的月涨幅有没有越过 50\\%，本书没有月度数据可以核对，所以两个日期只是可能一致（本书的解读）", F["fsv_cagan"][1])
    say("文字层把一些字母的次序弄乱了（“pirce”）")
    said("以色列银行 1985 年年报的扫描本", F["boi_title"][0])
    N = F["loc_menemnote"]
    has("loc_menemnote", "probably 1930, possibly 1935")
    said("美国国会图书馆的规范记录说大概是 1930 年，也可能是 1935 年，本书写 1930 年", N[0], N[1], N[0])
    R = F["mnb_record"]
    hours = 24 * np.log(2) / np.log(1 + R[2] / 100)
    has("mnb_record", "a devaluation of 348.46 per cent")
    said("7 月 10 日那天“11 小时之内”，文集的前言说大约每 15 小时；文集把那天记作贬值 348.46\\%，按物价一天上涨这么多算，是约 11.1 小时（本书的计算）",
         7, R[0], R[3],
         F["mnb_15h"][0], R[2], hours)
    has("mnb_15h", "roughly every 15 hours")
    has("mnb_otherstable", "The largest hyperinflations in world history")
    said("巴西 1986 年 3 月的广义消费者价格指数上涨 4.77\\%，与 Boughton 说的 3、4 月物价大体未动不一", 1986, 3,
         ipca_m("198603"), 3, 4)
    assert ipca_m("198603") > 1 and ipca_m("198604") < 1
    W = weo_series()
    first_arg = min(y for (i, c, y) in W.index if i == "PCPIPCH" and c == "ARG")
    said("《世界经济展望》2026 年 10 月版没有阿根廷 1998 年以前的消费物价", 2026, 10, first_arg)
    assert "(October 2026)" in data_meta(WEO)["definitions"]["PCPIPCH"][2]
    said("数据库里 2023 年以后的数本书不用", 2023)
    I = israel_wdi()
    said("以色列 1980 年的消费物价涨幅，数据库给的是 316.6\\%，世界发展指标给的是 131.0\\%；1981—1985 年两者相差不到 3 个百分点，所以图",
         1980, cpi("ISR", 1980), I[1980], 1981, 1985, 3)
    assert max(abs(cpi("ISR", y) - I[y]) for y in range(1981, 1986)) < 3
    said("的以色列从 1981 年画起", 1981)
    assert W.index.get_level_values("year").max() == 2022


def legacy(F, Y, Q):
    said("匈牙利最后要 2 亿税收潘戈才换一个福林", F["mnb_forint"][3] * 1e6)
    said("\\chref{ch:money}说，1990 年前后的恶性通胀以后", 1990)
    said("秘鲁的消费物价 1990 年上涨 7,481.7\\%", 1990, cpi("PER", 1990))
    r, up = TAXLAG["real"], 1 + F["bo_23500"][4] / 100
    i = (1 + r) * up - 1
    said("实际利率 5\\%、一年涨 23,500\\% 时，名义利率是 24,680\\%，近似式 $r+\\pi$ 少算了 1,175 个百分点（本书的计算）", 100 * r,
         F["bo_23500"][4], 100 * i, 100 * (i - (r + up - 1)))
    said("按 $1+i=(1+r)(1+\\pi)$", 1, 1, 1)
    has("s_three", "additional government borrowing from the central bank stopped", "budget swung into balance")
    say("萨金特讲的德国，政府不再向中央银行追加借款、预算转为平衡与通胀停止，是同时发生的；奥地利与匈牙利也都用规则管住了中央银行给政府的垫款")
    said("波兰 1989—1990 年与前苏联地区的高通胀", 1989, 1990)


def takeaways(F, Y, Q):
    E = example()
    said("顶点在 $\\pi=1/\\alpha$。按卡甘对德国的估计，顶点在月通胀 20.1\\%", 1, simple(E["top"]))
    said("1920 年代中欧的几次稳定", 1920)
    said("1985 年玻利维亚用正统的办法止住了恶性通胀", F["bo_aug29"][1])
    said("1989—1990 年陷进恶性通胀", *F["kl_attributable"])


def selfcheck(F, Y, Q):
    E = example()
    a_pl = -F["gf_t2_pl"][0]
    said("$\\alpha=2.30$（波兰）时", a_pl)
    said("赤字是零通胀实际货币量的 8\\% 时", 100 * SELF_DEFICIT)
    assert SELF_DEFICIT > E["smax"]
    said("征税时滞一个月，月通胀 25\\% 时", 100 * TAXLAG["self"])
    said("\\item $1/2.30=0.4348$，即 $\\exp(0.4348)-1=54.5\\%$", 1, a_pl, 1 / a_pl, 1 / a_pl, 1, simple(1 / a_pl))
    said("铸币税最多只有 $1/(5.46\\,\\mathrm{e})\\approx6.74\\%$，8\\% 的赤字", 1, E["a"], 100 * E["smax"], 100 * SELF_DEFICIT)
    said("从每月 55.1\\% 降到零，实际货币量约增加到 11 倍", simple(E["hi"]), 1 / E["m_hi"])
    said("\\item $1/1.25=80\\%$", 1, 1 + TAXLAG["self"], 100 / (1 + TAXLAG["self"]))
    said("《兑换法》用法律规定 1 万奥斯特拉尔兑 1 美元", F["ley_art1"][2], 1)


def ending(F, Y, Q):
    P = F["ds_art75"]
    said("第 21060 号法令把汽油的价格写成了美元，每升 30 美分", F["ds_president"][0], 100 * P[0])
    said("两年以后，玻利维亚的通胀降到 14.6\\%", cpi("BOL", 1987))
    assert 1987 - F["ds_sign"][1] == 2
    E = F["br_else"]
    has("br_else", "after a six-year slump")
    said("它的经济在六年的衰退以后于 1987 年恢复增长", E[3])
    plan = (ROOT / "docs" / "PLAN.md").read_text(encoding="utf-8")
    entry = plan[plan.index("#### 第 53 章 `ch:rbc`"):][:1500]
    assert "Kydland & Prescott (1982)" in entry and "Long & Plosser (1983)" in entry, "Chapter 53's plan"
    said("下一部分从 1980 年代的另一条思路讲起", 1980)
    assert tex_text().rstrip().endswith("（本书的概括）。" + NEXT)
    assert f"\\guidequestion{{{NEXT}}}" in chapter("ch53_rbc")


def figures_data() -> None:
    """What the figures and their captions assert of their data."""
    for cc in ("BOL", "ISR", "BRA", "PER", "NIC"):
        assert all(not np.isnan(cpi(cc, y)) for y in range(1980, 1997)), cc
    # the WEO's Israel of 1980 is out of line with the World Bank's; the other years of 1981-1985 agree within 3 points
    assert abs(cpi("ISR", 1980) - israel_wdi()[1980]) > 100
    assert all(abs(cpi("ISR", y) - israel_wdi()[y]) < 3 for y in range(1981, 1986))
    assert all(not np.isnan(deflator()[y]) for y in range(1980, 1997))
    for cc in ("ZWE", "VEN"):
        assert all(not np.isnan(cpi(cc, y)) for y in range(2000, 2023)), cc
    s = ipca().loc["198001":"199612"].astype(float)
    assert len(s) == 17 * 12 and s.min() > -1
    E = example()
    assert np.isclose(seigniorage(E["top"], E["a"]), E["smax"])
    print(f"ok the data of the figures: WEO 1980-2022, WDI 1980-1996, {len(s)} months of the IPCA; the model's paths")


# ---------------------------------------------------------------------------------------------------
# 5. The book
def lives(F) -> list[tuple[str, int, int | None, str, str, str]]:
    """The life dates: words, birth, death (None: living), row of the name, the name as that row prints it, the
    heading of the record (in the bibliography item loc52)."""
    return [("Víctor Paz Estenssoro，1907—2001", F["loc_paz"][0], F["loc_paz"][1], "loc_paz", "Paz Estenssoro, Víctor",
             "Paz Estenssoro, Víctor, 1907-2001"),
            ("Raúl Alfonsín，1927—2009", F["loc_alfonsin_d"][0], F["loc_alfonsin_e"][0], "loc_alfonsin",
             "Alfonsín, Raúl", "Alfonsín, Raúl"),
            ("Carlos Menem，1930—2021", F["loc_menem_d"][0], F["loc_menem_e"][0], "loc_menem", "Menem, Carlos",
             "Menem, Carlos"),
            ("Fernando Collor de Mello，1949 年生", F["loc_collor"][0], None, "loc_collor",
             "Collor de Mello, Fernando Affonso", "Collor de Mello, Fernando Affonso, 1949-"),
            ("Domingo Felipe Cavallo，1946 年生", F["loc_cavallo"][0], None, "loc_cavallo", "Cavallo, Domingo",
             "Cavallo, Domingo, 1946-"),
            ("Fernando Henrique Cardoso，1931 年生", F["loc_cardoso_d"][0], None, "loc_cardoso",
             "Cardoso, Fernando Henrique", "Cardoso, Fernando Henrique")]


# the life dates other chapters give (checked there against their records): words, chapter
OTHER_LIVES = [("Phillip Cagan, 1927—2012", "ch26_weimar"),
               ("Thomas J. Sargent，1943 年生", "ch48_ratex"),
               ("Jeffrey D. Sachs，1954 年生", "ch51_latamdebt")]
# what other chapters tell: (words of this chapter, chapter where it is told, words there)
EVENTS = [("\\chref{ch:weimar}讲过卡甘（Phillip Cagan, 1927—2012）的定义", "ch26_weimar", "卡甘（Phillip Cagan"),
          ("\\chref{ch:intro}说过，印钞的限制在于新发的货币有没有人愿意按现在的价格持有", "ch01_intro",
           "限制在于新发的货币有没有人愿意按现在的价格持有"),
          ("\\chref{ch:tokugawa}的元禄改铸，铸币税率约 32\\%", "ch17_tokugawa", "远低于元禄改铸的约 32\\%"),
          ("\\chref{ch:ratex}讲过适应性预期", "ch48_ratex", "这就是\\textbf{适应性预期}的公式"),
          ("\\chref{ch:weimar}说，1923 年德国稳定以后钞票增加，也没有带来新的通胀", "ch26_weimar",
           "1923 年的物价与钞票没有固定的比例，稳定以后钞票增加，也没有带来新的通胀"),
          ("\\chref{ch:weimar}讲过的德国，以及那一章用一个案例框讲过的奥地利与匈牙利", "ch26_weimar", "\\begin{case}"),
          ("\\chref{ch:soviet}讲过苏联的办法：稳定的切尔文银行券与急剧贬值的旧卢布纸币并行流通", "ch31_soviet",
           "一种稳定的货币，与一种严重膨胀、灾难性地贬值的货币并行流通"),
          ("1924 年 3 月旧卢布按 5 万个 1923 年版换一个新卢布收回", "ch31_soviet",
           "1924 年 3 月，币制改革的法令通过，旧卢布按 5 万个 1923 年版换一个新卢布收回"),
          ("西德砍掉了过剩的货币", "ch35_reconstruction", "货币改革则把货币砍掉"),
          ("日本的道奇计划带来了预算的盈余", "ch35_reconstruction", "1949 年道奇计划带来预算的盈余"),
          ("中国的金圆券冻结物价而不平衡预算，几个月就崩溃了", "ch35_reconstruction",
           "中国 1948 年的金圆券冻结物价而不平衡预算，几个月就崩溃了"),
          ("萨克斯（Jeffrey D. Sachs，1954 年生）", "ch51_latamdebt", "Jeffrey D. Sachs，1954 年生"),
          ("\\chref{ch:latamdebt}讲了 1988 年的回购", "ch51_latamdebt", "玻利维亚 1988 年回购的那部分"),
          ("借款需要把\\chref{ch:prices}费雪关系里的通胀部分也记成了赤字", "ch03_prices", "\\label{ch:prices}"),
          ("萨克斯说 1985 年 8 月达到 24,000\\%（\\chref{ch:latamdebt}）", "ch51_latamdebt",
           "萨克斯说 1985 年 8 月达到 24,000\\%"),
          ("\\chref{ch:latamdebt}引布洛与罗戈夫说玻利维亚 1986 年初结束了恶性通胀", "ch51_latamdebt", "\\cite{bulowrogoff1988}"),
          ("\\chref{ch:medieval}的对照框说，通胀太高时人们少持货币，税基萎缩", "ch11_medieval", "通胀太高时人们少持货币，税基萎缩"),
          ("\\chref{ch:songming}的纸币大多是慢性贬值", "ch12_songming", "宋元明的纸币贬值大多是\\textbf{慢性}的"),
          ("\\chref{ch:greekroman}说纸币没有铸币那样的底", "ch07_greekroman", "减少含银有一个金属的底，提高作价与印纸币都没有"),
          ("\\chref{ch:qinhan}说，王莽的宝货表明，法令定得了面值，定不了信任", "ch08_qinhan", "王莽的宝货说明，法令定得了面值，定不了信任"),
          ("\\chref{ch:money}说，1990 年前后的恶性通胀以后，秘鲁的税仍按本币缴", "ch04_money", "秘鲁的税并不收美元"),
          ("广义货币却有一半以上是外币", "ch04_money", "外币的比重一直在 55.1\\% 到 73.2\\% 之间"),
          ("\\chref{ch:prices}说过，通胀到了两位数以上，费雪关系里的乘积项就不能忽略", "ch03_prices", "乘积项就不能忽略"),
          ("\\chref{ch:budget}说，萨金特与华莱士把货币与财政写成了一个博弈", "ch50_budget", "萨金特与华莱士把货币主导与财政主导写成了一个博弈"),
          ("\\chref{ch:reconstruction}的金圆券两样都没做到", "ch35_reconstruction", "金圆券冻结物价而不平衡预算"),
          ("债务很高时谁决定物价，是\\chref{ch:fiscaldominance}的题目", "ch50_budget",
           "债务很高时物价由谁决定，是\\chref{ch:fiscaldominance}的题目"),
          ("波兰 1989—1990 年与前苏联地区的高通胀，在\\chref{ch:transition}", "ch59_transition", "\\label{ch:transition}"),
          ("\\chref{ch:development}引刘易斯的话说，为战争筹集资源的通胀可能累积", "ch41_development", "为战争筹集资源的通货膨胀却可能累积"),
          ("\\chref{ch:bullion}的英国停兑与瑞典的纸币也不兑现", "ch19_bullion", "瑞典的国家银行（Riksbank）比英格兰银行更早经历了不兑现的纸币"),
          ("\\chref{ch:latamdebt}引布洛与罗戈夫说，它的经济在六年的衰退以后于 1987 年恢复增长", "ch51_latamdebt", "\\cite{bulowrogoff1988}"),
          (NEXT, "ch53_rbc", f"\\guidequestion{{{NEXT}}}")]
# the chapters this one names, and where their labels are
LATER = {"ch:weimar": "ch26_weimar", "ch:budget": "ch50_budget", "ch:ratex": "ch48_ratex", "ch:latamdebt": "ch51_latamdebt",
         "ch:prices": "ch03_prices", "ch:intro": "ch01_intro", "ch:tokugawa": "ch17_tokugawa",
         "ch:soviet": "ch31_soviet", "ch:reconstruction": "ch35_reconstruction", "ch:money": "ch04_money",
         "ch:medieval": "ch11_medieval", "ch:songming": "ch12_songming", "ch:greekroman": "ch07_greekroman",
         "ch:qinhan": "ch08_qinhan", "ch:fiscaldominance": "ch75_fiscaldominance", "ch:transition": "ch59_transition",
         "ch:development": "ch41_development", "ch:bullion": "ch19_bullion"}
# the chapters that point here
POINTERS = ("ch03_prices", "ch07_greekroman", "ch08_qinhan", "ch11_medieval", "ch12_songming", "ch19_bullion",
            "ch31_soviet", "ch41_development", "ch48_ratex", "ch50_budget", "ch59_transition")


def book(F, Q):
    """Life dates and what other chapters tell."""
    t = tex_text()
    L = lives(F)
    for words, born, died, name_row, name, heading in L:
        assert words in t, words
        assert name in Q[name_row] or name == heading, (name_row, Q[name_row])   # the person of the record
        assert (f"{born:.0f}—{died:.0f}" if died else f"{born:.0f} 年生") in words, words
        COVERED.append(words)
    for a, b in (("loc_alfonsin", "loc_alfonsin_d"), ("loc_alfonsin", "loc_alfonsin_e"), ("loc_menem", "loc_menem_d"),
                 ("loc_menem", "loc_menem_e"), ("loc_menem", "loc_menemnote"), ("loc_cardoso", "loc_cardoso_d")):
        assert column("file")[a] == column("file")[b], (a, b)
    assert F["loc_menemnote"][0] == F["loc_menem_d"][0]                             # the record's year is the probable one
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
        assert re.search(r"\\(?:chref|ref|nameref)\{ch:hyperinflation\}", chapter(ch)), ch
    print(f"ok {len(L) + len(OTHER_LIVES)} persons, {len(EVENTS)} statements of other chapters, "
          f"{len(LATER)} other chapters named")


# the bibliography item of each document of the snapshots (the authority records: loc52)
ITEM_OF = {"ds21060_52": "ds21060", "bo10_51": "boughton2001", "bo11_51": "boughton2001", "tdw09_52": "boughton2012",
           "ley23928_52": "ley23928", "lei9069_52": "lei9069", "kl1992_52": "kiguel1992", "ems1992_52": "easterly1992",
           "gf1979_52": "goodfriend1979", "boi1985_52": "boi1985", "mnb2016_52": "mnb2016", "koech2011": "koech2011",
           "imf19189_52": "imfpr19189", "imf19355_52": "imfpr19355", "imfcopy_52": "weo2026", "wdimeta_52": "wdi52",
           "ibgepda_52": "ibge1737", "weo_pcpi_52": "weo2026", "weo_ggx_52": "weo2026", "weo_ind_52": "weo2026",
           "wdidefl_52": "wdi52", "sidra1737_52": "ibge1737", "wdicpi_52": "wdi52", "wdicpimeta_52": "wdi52"}
OWN = {"ds21060", "boughton2012", "ley23928", "lei9069", "kiguel1992", "easterly1992", "goodfriend1979", "boi1985",
       "mnb2016", "imfpr19189", "imfpr19355", "weo2026", "wdi52", "ibge1737", "loc52"}
# the works of other chapters' blocks this chapter cites: the ones whose rows it reuses, and the people's records
OTHERS = {"boughton2001", "koech2011", "sargent1982", "fischer2002", "cagan1956", "sachs1988", "bulowrogoff1988",
          "loc48", "loc51"}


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
    """The printed pages of the rows of the sources (their juan columns begin 'p. N')."""
    ps = []
    for r in _own().itertuples():
        if r.file in srcs:
            m_ = re.match(r"p\. (\d+)\b", r.juan)
            if m_:
                ps.append(int(m_.group(1)))
    return runs(ps)


def pdf(*srcs: str) -> str:
    """The PDF pages of the rows of the sources."""
    ps = []
    for r in _own().itertuples():
        if r.file in srcs:
            ps += [int(a) for a in re.findall(r"PDF p\. (\d+)", r.juan)]
    return runs(ps)


def block() -> tuple[str, dict[str, str], dict[str, str]]:
    """The bibliography block of Chapter 52, its items and all items of the bibliography."""
    bib = (ROOT / "references_zh.tex").read_text(encoding="utf-8")
    start = bib.index("% ---- 第 52 章")
    following = re.search(r"^% ---- 第 \d+ 章", bib[start + 1:], re.MULTILINE)
    end = start + 1 + following.start() if following else bib.index("\\end{thebibliography}")
    text = bib[start:end]
    assert bib.index("% ---- 第 51 章") < start
    items = {m_.group(1): m_.group(2) for m_ in re.finditer(r"\\bibitem\{([^}]+)\}(.*)", text)}
    allitems = {m_.group(1): m_.group(2) for m_ in re.finditer(r"\\bibitem\{([^}]+)\}(.*)", bib)}
    return text, items, allitems


def documents() -> dict[str, dict]:
    """Every document of the four snapshots of data/fetch/hyper52.py."""
    out = dict(meta()["sources"])
    for name in (WEO, WDI, IPCA):
        for key, src in data_meta(name)["documents"].items():
            assert key not in out or out[key]["sha256"] == src["sha256"], key
            out[key] = src
    return out


def unescape(s: str) -> str:
    return re.sub(r"\\([$%&_#~])", r"\1", re.sub(r"\\url\{([^}]*)\}", r"\1", s)).replace("--", "-")


def witnesses(F, Q):
    """The licences and the bibliography block of the chapter."""
    lic = meta()["license"]
    for rid in ("imf_dataterms", "imf_attrib", "imf_weo", "wdi52_license", "wdi52_license_url", "wdicpi52_license",
                "wdicpi52_license_url", "ibge_open",
                "ibge_sidra", "mnb_otherstable"):
        assert re.search(r"\(rows? [^)]*\b" + rid + r"\b", lic), rid
    for words in ("CC BY-4.0", "no photograph is used", "is not used", "public data"):
        assert words in lic, words
    assert "CC BY 4.0" in data_meta(WDI)["license"] and "imf_dataterms" in data_meta(WEO)["license"]
    assert "ibge_open" in data_meta(IPCA)["license"]
    has("imf_dataterms", "publish, distribute, and use Data")
    has("imf_attrib", "attribution to the IMF as the source")
    has("wdi52_license", "CC BY-4.0")
    has("wdicpi52_license", "CC BY-4.0")
    assert "FP.CPI.TOTL.ZG" in data_meta(WDI)["license"]
    has("ibge_open", "licença aberta")
    # the sources of the reused rows are the same documents
    for name in ("weimar_facts", "intro_facts"):
        assert other_meta(name)["sources"]["koech2011"]["sha256"] == meta()["sources"]["koech2011"]["sha256"], name
    text, items, allitems = block()
    assert FETCH.replace("_", "\\_") in text or FETCH in text
    for n in ("hyper\\_facts", "hyper\\_weo", "hyper\\_wdi", "hyper\\_ipca"):
        assert n in text, n
    assert f"共 {len(items)} 条" in text
    assert set(items) == OWN, sorted(set(items) ^ OWN)
    assert "印刷页码 = PDF 页码 + 408" in items["boughton2012"] and "©2012" not in meta()["license"]
    for key in ("kiguel1992", "easterly1992", "boi1985"):
        assert "页面图像" in items[key], key
    assert "页面图像" in items["goodfriend1979"] and "负号" in items["goodfriend1979"]
    assert "CC BY 4.0" in items["wdi52"] and "2026-11-11" in items["wdi52"]
    assert "2026 年 10 月" in items["weo2026"] and "公共数据" in items["loc52"]
    # every document is named by its URL and SHA-256 (the authority records by their URLs)
    for key, s in documents().items():
        auth = key.startswith("loc_")
        item = "loc52" if auth else ITEM_OF[key]
        body = items.get(item) or allitems[item]
        assert unescape(s["url"]) in unescape(body), key
        if not auth:
            assert s["sha256"] in body, key
    assert set(ITEM_OF) == {k for k in documents() if not k.startswith("loc_")}
    # the pages of each work, as the snapshot's rows have them
    for key, srcs in (("kiguel1992", ("kl1992_52",)), ("boughton2012", ("tdw09_52",)), ("boi1985", ("boi1985_52",)),
                      ("mnb2016", ("mnb2016_52",))):
        assert f"第 {printed(*srcs)} 页" in items[key], (key, printed(*srcs))
    for key, srcs in (("easterly1992", ("ems1992_52",)), ("ds21060", ("ds21060_52",))):
        assert f"PDF 第 {pdf(*srcs)} 页" in items[key], (key, pdf(*srcs))
    assert f"第 {printed('bo10_51', 'bo11_51')} 页" in allitems["boughton2001"]
    assert f"第 {printed('koech2011')} 页" in allitems["koech2011"]
    for words, born, died, name_row, name, heading in lives(F):
        assert heading in unescape(items["loc52"]), heading
    # the titles of the works as the documents print them
    for rid, key, words in (("kl_title", "kiguel1992", "WHEN DO HETERODOX STABILIZATION PROGRAMS WORK?"),
                            ("ems_title", "easterly1992", "Money Demand and Seignorage-Maximizing Inflation"),
                            ("boi_title", "boi1985", "ANNUAL REPORT 1985"),
                            ("mnb_title2", "mnb2016", "Road from hyperinflation"),
                            ("lei_title", "lei9069", "9.069")):
        has(rid, words)
        assert words.lower() in unescape(items[key]).lower(), (rid, key)
    has("gf_title", "AN ALTERNATE METHOD OF ESTIMATING THE CAGAN MONEY DEMAND FUNCTION")
    assert "alternate method of estimating the cagan money demand function" in items["goodfriend1979"].lower()
    has("gf_views", "solely those of the author")
    has("ems_wps", "WPS 1049")
    assert "WPS 1049" in items["easterly1992"] or "1049" in items["easterly1992"]
    has("mnb_editor", "Barnabás Virág")
    has("ds_signed", "VICTOR PAZ ESTENSSORO")
    has("ley_sancion", "27-03-1991")
    cited = {k.strip() for c in re.findall(r"\\cite\{([^}]+)\}", tex_text()) for k in c.split(",")}
    assert cited <= set(allitems), sorted(cited - set(allitems))
    own = set(items)
    others = cited - own
    assert others == OTHERS, sorted(others ^ OTHERS)
    assert own <= cited, sorted(own - cited)
    for key in OTHERS - {"loc48", "loc51"}:
        assert "第 52 章另用" in allitems[key], key
    assert "Sargent, Thomas J." in allitems["loc48"] and "Sachs, Jeffrey" in allitems["loc51"]
    print(f"ok {len(cited)} works cited, {len(items)} in the bibliography block of Chapter 52")


MARKERS = {"本书的解读": 15, "本书的计算": 12, "本书的推导": 5, "本书的概括": 1}


def counts() -> None:
    """The editor's limits: “不能” at most about a dozen; the forbidden words; who decided and who paid; the two
    debates left open; the boxes."""
    t = tex_text()
    main_ = re.sub(r"\\begin\{deeper\}\[史料说明\].*?\\end\{deeper\}", "", t, flags=re.DOTALL)
    n = t.count("不能")
    print(f"ok “不能” {n} times")
    assert n <= 12, n
    for words in ("没能取得", "没有取得", "没有读到", "没有读", "无法访问"):
        assert words not in main_.replace("卡甘的 $\\beta$ 本书没有取得", ""), words   # only in the 史料说明
    narrative = re.sub(r"“[^”]*”", "", t)
    for bad in ("这一节回答", "不是因为", "而是", "详见", "\\textsc", "\\underline", "\\clearpage", "值得注意", "如前所述"):
        assert bad not in narrative, bad
    assert not re.search(r"(?<![意看])见\\(?:chref|secref|figref|tabref|exref|eqref)", t)
    # who decided and who paid
    for words in ("钱从哪里来？萨克斯这时是政府的经济顾问", "实际工资的下降本来就打算是暂时的"):
        assert words in main_, words
    # documents are not the subjects of sentences: the author is named (the Bank of Israel's report is the bank's)
    for bad in ("报告说", "演讲说", "演说说", "论文说", "书里说", "表说", "网页说", "备忘录说", "电报说", "新闻稿也说", "文集说",
                "记录说", "法律说", "讲话说", "信说", "官方史说", "摘要说", "年报说", "年报的解释"):
        assert bad not in main_, bad
    # at most one source frame (按……的说法、转述……) in a sentence
    frame = re.compile(r"按[^，。；“”]{0,40}?的(?:说法|转述|解释|估计|叙述|描述|判断|概括|统计|数|记录|计算|整理|表|指数|数据库|定义|分类)")
    for s in re.split(r"(?<=[。？！])|\n", re.sub(r"“[^”]*”", "“”", main_)):
        assert len(frame.findall(s)) <= 1, s
    # the two debates are left open
    part = main_[main_.index("\\section{争论}"):main_.index("\\section{今天还剩什么}")]
    debates = part.split("\\subsubsection{")[1:]
    assert len(debates) == 2
    for d in debates:
        assert d.rstrip().endswith("至今没有定论。"), d[-80:]
    # the inferences are marked
    for words, k in MARKERS.items():
        assert main_.count(words) >= k, (words, main_.count(words))
    # sentences: one semicolon at most
    for s in re.split(r"(?<=[。？！])|\n", re.sub(r"“[^”]*”", "“”", main_)):
        if s.startswith("\\cmprow{"):                                                   # a row of a compare box: by cell
            assert all(cell.count("；") <= 1 for cell in s.split("}{")), s
            continue
        assert s.count("；") <= 1 or s.startswith("\\guideprereq{"), s
    # the boxes the editor asks for
    assert t.count("\\begin{compare}") == 2 and t.count("\\begin{case}") == 1 and t.count("\\begin{pitfall}") == 0
    assert t.count("\\begin{deeper}[史料说明]") == 1 and t.count("\\begin{deeper}") == 2
    assert t.count("\\begin{keyeq}") == 1 and t.count("\\begin{equation}") == 0
    assert t.count("\\begin{example}") == 2 and t.count("\\fig{") == 3 and t.count("\\begin{table}") == 1
    assert t.count(GUIDE) == 2
    # the neighbours' topics: a clause or a sentence each
    for label in ("ch:fiscaldominance", "ch:transition", "ch:soviet", "ch:reconstruction", "ch:medieval",
                  "ch:songming", "ch:greekroman", "ch:qinhan", "ch:development", "ch:bullion", "ch:tokugawa"):
        assert t.count(f"\\chref{{{label}}}") <= 2, label
    # what other chapters own is not retold: the fiscal theory of the price level, the transition's shock therapy,
    # the euro, the Hanke-Krus table
    for bad in ("价格水平的财政理论", "休克疗法", "欧元区", "Hanke"):
        assert bad not in t, bad


def main() -> None:
    df = _rows()
    F, Y, Q = facts(), years(), quotes()
    check_readings(_own())
    check_text(df)
    for part in (guide, opening, world, cagan, four, y1985, repeated, test, debate, deeper, legacy, takeaways,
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
