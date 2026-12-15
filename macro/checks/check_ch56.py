"""Chapter 56 (内生增长): every number and every quotation in zh/ch56_endogenous.tex.

    python3 checks/check_ch56.py

Inputs:
  endogenous_facts              quotations of the chapter's sources with their page: Romer (1990); Aghion and Howitt
                                (1992); Jones (1995) in the Journal of Political Economy and in the Quarterly Journal
                                of Economics; Jones (2019) on Romer; Bloom, Jones, Van Reenen and Webb (2020); the
                                scientific backgrounds of the Prize in Economic Sciences of 2018 and 2025 and the two
                                press releases; Aghion's Nobel lecture; Crossref records; Library of Congress name
                                authority records. data/fetch/verify_web_quotes.py checks the quotations against the
                                documents; data/fetch/endogenous56.py fetches them and checks each on its page
  endogenous_bea                the BEA's investment in research and development of business (Y006RC) and government
                                (Y057RC), nominal GDP (A191RC) and population (B230RC), 1950Q1-2025Q4
  endogenous_tfp                Fernald's annual growth of business-sector TFP (dtfp), 1950-2025
  REUSED                        the authority records of Lucas and Solow (Chapter 48), Young (1992) with the comments
                                of Krugman and Barro and Hsieh's abstract (Chapter 42), Barro and Sala-i-Martin
                                (Chapter 40), the terms of reuse of the BEA, the Federal Reserve Bank of San Francisco
                                and nobelprize.org, checked by the scripts of their chapters
  zh/ch...                      the statements of other chapters that this chapter repeats (EVENTS); the chapters that
                                point here (POINTERS)

This script

1. reads the numbers of every row of endogenous_facts from its quotation by the rules of READINGS and compares them
   with the value column;
2. finds every “…” of the text among the renderings of TRANSLATIONS, and the words of the source each one renders
   (KEYWORDS) in the rows; the quotations stay short;
3. checks each number of the text with said(): the phrase is in the text and each number is the value of a row, a
   teaching input, a result of the models (the AK model, the book's minimal human-capital model, Romer's (13) and
   (14), the 2025 background's (10) and (14), Jones's (7) and (8)), or of the book's measures of research on the BEA's
   and Fernald's data; every Arabic number of the text must lie in a phrase said() read (coverage()); every chain
   a = b of plain arithmetic in the text's math holds (arithmetic());
4. checks the equations as printed and the claims made of them (models()), the table and the data of the figures
   (figsrc/fig_ch56.py imports them from here), the life dates, what other chapters tell, the licences and the
   bibliography block of Chapter 56;
5. lists the rows no "% 据:" anchor of the text names (common.anchors).

SciPy is used as it is: scipy.integrate.solve_ivp (its default RK45, tolerances tightened) integrates Jones's growth
rate of knowledge after the share of researchers doubles, and the Solow model after the saving rate rises; the
closed forms are checked against it.

Set CH56_TEX to a scratch copy of the chapter to run the checks on it (mutation tests).
"""
from __future__ import annotations
import math
import os
import re
import sys
import unicodedata
from functools import lru_cache
from importlib.metadata import version as dist_version
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.integrate import solve_ivp
from common import ROOT, anchors, load_snapshot, quoted

TEX = Path(os.environ.get("CH56_TEX", ROOT / "zh" / "ch56_endogenous.tex"))     # a scratch copy for mutation tests
GUIDE = "技术进步从哪里来？"
NEXT = "为什么同时存在大量空缺岗位和大量失业者？"          # the first question of Chapter 57's guide
FETCH = "data/fetch/endogenous56.py"
SNAP, BEA, TFP = "endogenous_facts", "endogenous_bea", "endogenous_tfp"
# the rows of other snapshots this chapter relies on, with the script that fetches each snapshot
REUSED = {"ratex_facts": ("data/fetch/ratex48.py", ("loc_lucas_b", "loc_lucas_d", "loc_solow_b", "loc_solow_d")),
          "eastasia_facts": ("data/fetch/eastasia42.py",
                             ("y2_t8_6970", "y2_t8_8889", "y2_return", "y2_lowest", "y2_hk_return", "y2_barro_dr",
                              "y2_kr_barking", "y2_masked", "y2_victim", "y2_ahead", "y2_foreign", "y2_kr_couldbe",
                              "y2_kr_noevidence", "hs_exceed", "hs_reason")),
          "solow_facts": ("data/fetch/solow40.py", ("bs_alpha", "bs_alpha1")),
          "rbc_facts": ("data/fetch/rbc53.py", ("bea_pd", "sff_policy")),
          "credibility_facts": ("data/fetch/credibility49.py", ("nbc_quote",))}


# ---------------------------------------------------------------------------------------------------
# Loaders
@lru_cache(maxsize=None)
def _own() -> pd.DataFrame:
    df, m = load_snapshot(SNAP, dtype=str, keep_default_na=False)
    assert 56 in m["used_in"] and m["fetch"] == FETCH
    assert df["id"].is_unique
    return df


@lru_cache(maxsize=None)
def _rows() -> pd.DataFrame:
    """The rows of endogenous_facts and the rows of other snapshots that the chapter relies on."""
    parts = [_own().assign(snapshot=SNAP)]
    for name, (fetch, ids) in REUSED.items():
        df, m = load_snapshot(name, dtype=str, keep_default_na=False)
        assert 56 in m["used_in"] and m["fetch"].startswith(fetch), name
        sub = df[df["id"].isin(ids)]
        assert sorted(sub["id"]) == sorted(ids), (name, sorted(set(ids) - set(sub["id"])))
        parts.append(sub.assign(snapshot=name))
    out = pd.concat(parts, ignore_index=True)
    assert out["id"].is_unique, out["id"][out["id"].duplicated()].tolist()
    return out


@lru_cache(maxsize=None)
def meta() -> dict:
    return load_snapshot(SNAP)[1]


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


def noted(rid: str, *words: str) -> None:
    """Each of the words is in the note of row rid."""
    for w in words:
        assert w in column("note")[rid], (rid, w)


def chapter(name: str) -> str:
    """Another chapter's text without its comment lines."""
    t = (ROOT / "zh" / f"{name}.tex").read_text(encoding="utf-8")
    return "\n".join(l for l in t.splitlines() if not l.lstrip().startswith("%"))


def version(key: str) -> str:
    return meta()["sources"][key]["version"]


MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]


def month(rid: str, name: str) -> int:
    """The month a row prints by its English name (or its abbreviation 'Aug.')."""
    has(rid, name)
    return [m[:len(name.rstrip("."))] for m in MONTHS].index(name.rstrip(".")) + 1


# ---------------------------------------------------------------------------------------------------
# 1. Readings of the numbers (the same rules wrote the value column when the snapshot was built)
SMALL = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
         "ten": 10}


def cardinal(s: str) -> float:
    """An English cardinal: 'three'."""
    return float(sum(SMALL.get(w, 0) for w in s.lower().replace("-", " ").split()))


def figure(s: str) -> float:
    """'1,000', '30.5', '.28', '-0.15', '−5.1' and full-width digits."""
    return float(unicodedata.normalize("NFKC", s).replace(",", "").replace("−", "-"))


HOW = {"num": figure, "card": cardinal}
# id -> [(phrase, how)], in order. A phrase 'context|word' is searched as a whole and read from `word`. The rows that
# READINGS does not name read nothing.
READINGS: dict[str, list[tuple[str, str]]] = {
    'r90_jpe': [(', |1990', 'num'), ('vol. |98', 'num'), ('no. |5', 'num'), ('pt. |2', 'num')],
    'r90_conf': [('May |1988', 'num')],
    'r90_ten': [('is |10', 'num'), ('worked |100', 'num')],
    'r90_1950s': [('the |1950', 'num')],
    'r90_premises': [('on |three', 'card')],
    'pr18_nordhaus_b': [('born |1941', 'num')],
    'pr25_mokyr_b': [('born |1946', 'num')],
    'r90_lucas': [('(|1988', 'num')],
    'r90_engineer': [('working |100', 'num')],
    'r90_noL': [('(|11', 'num')],
    'r90_2H': [('capital, |2', 'num')],
    'cr_romer1990': [('S|71', 'num'), ('-S|102', 'num'), ('10.1086 |98', 'num')],
    'cr_romer1986': [('|1002', 'num'), ('-|1037', 'num'), ('10.1086 |94', 'num')],
    'cr_lucas1988': [('|3', 'num'), ('-|42', 'num'), ('10.1016 |22', 'num')],
    'cr_ah1992': [('|323', 'num'), ('10.2307 |60', 'num')],
    'cr_jones1995': [('|759', 'num'), ('-|784', 'num'), ('10.1086 |103', 'num')],
    'cr_jones1995q': [('|495', 'num'), ('-|525', 'num'), ('10.1093 |110', 'num')],
    'cr_jones2019': [('|859', 'num'), ('-|883', 'num'), ('10.1111 |121', 'num')],
    'cr_scipy': [('|261', 'num'), ('-|272', 'num'), ('10.1038 |17', 'num')],
    'cr_bloom2020': [('|1104', 'num'), ('-|1144', 'num'), ('10.1257 |110', 'num')],
    'loc_romer': [(', |1955', 'num')],
    'loc_romer_b': [('|1955', 'num'), ('-|11', 'num'), ('-|06', 'num')],
    'loc_aghion': [('Aug. |17', 'num'), (', |1956', 'num')],
    'loc_howitt': [(', |1946', 'num')],
    'pr18_date': [('|8', 'num'), ('October |2018', 'num')],
    'pr25_date': [('|13', 'num'), ('October |2025', 'num')],
    'nb18_sh': [(', |1984', 'num')],
    'nb18_115': [('for |1960', 'num'), ('subsequent |1960', 'num'), ('-|1981', 'num'), ('for |115', 'num')],
    'nb18_peter': [('α < |1', 'num'), ('α = |1', 'num')],
    'nb18_spill': [('his |1986', 'num')],
    'nb18_lucas': [('and |1995', 'num')],
    'nb18_five': [('his |1990', 'num'), ('following |five', 'card')],
    'nb18_exclude': [('by |two', 'card')],
    'nb18_semi': [(', |1995', 'num'), (', |1997', 'num')],
    'nb18_kremer': [('(|1993', 'num')],
    'nb18_alpha': [('than |1', 'num')],
    'nb25_innov': [('ψ > |0', 'num')],
    'nb25_step': [('γ > |1', 'num')],
    'nb25_arrow': [('(|1962', 'num')],
    'nb25_three': [('are |three', 'card'), ('(|10', 'num'), ('(|14', 'num')],
    'nb25_nondrastic': [('(|1992', 'num')],
    'nb25_stealing': [('by γ − |1', 'num')],
    'nb25_toohigh': [('(|1', 'num')],
    'nb25_ten': [('than |10', 'num')],
    'nb25_schumpeter': [('(|1942', 'num')],
    'nb25_toolow': [('(|1998', 'num'), ('(|2000', 'num')],
    'nb25_slow': [('the |2000', 'num')],
    'nb25_useful': [('(|1965', 'num')],
    'nb25_twokinds': [('(|2002', 'num'), ('on |two', 'card')],
    'nb25_ie': [(', |2002', 'num'), ('p. |35', 'num')],
    'ah_vol': [('Vol. |60', 'num'), ('No. |2', 'num'), (', |1992', 'num'), ('), |323', 'num'), ('-|351', 'num')],
    'j95_200k': [('under |200,000', 'num'), ('in |1950', 'num'), ('nearly |1', 'num'), ('by |1987', 'num')],
    'j95q_durables': [('since |1950', 'num')],
    'j19_counts': [('Between |1973', 'num'), ('and |1983', 'num'), (', |49', 'num'), ('than |1,000', 'num'),
                   ('Between |1986', 'num'), ('and |1996', 'num'), ('than |five', 'card'), ('to |266', 'num')],
    'j19_sh': [('(|1984', 'num'), (', |1988', 'num'), ('than |100', 'num'), ('to |1950', 'num')],
    'j19_ak': [('(|1945', 'num'), ('(|1962', 'num'), ('(|1956', 'num')],
    'j19_ak80': [('the |1980', 'num'), ('(|1988', 'num'), ('(|1990', 'num'), ('(|1991', 'num'), ('(|1986', 'num')],
    'j19_hc': [('(|1986', 'num'), ('(|1988', 'num')],
    'j19_uzawa': [('(|1965', 'num')],
    'j19_noinvent': [('(|1988', 'num')],
    'j19_nonrival': [('(|1990', 'num')],
    'bl_moore': [('than |18', 'num'), ('early |1970', 'num')],
    'bl_35': [('of |35', 'num')],
    'bl_seven': [('of |7', 'num')],
    'bl_deflate': [('with |four', 'card')],
    'bl_23': [('the |1930', 'num'), ('of |23', 'num'), ('rate of |4.3', 'num'), ('of |41', 'num'),
              ('rate of |−5.1', 'num')],
    'bl_tfp': [('since |1950', 'num'), ('(|2017', 'num')],
    'bl_gdp': [('(|12', 'num')],
    'bl_jones': [('(|1995', 'num')],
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
    """The numbers of a quotation, by READINGS, or none."""
    return read_rule(rid, text) if rid in READINGS else []


N_QUOTED = 69
# printed page = PDF page + offset (Romer's pages are S + that number); Aghion's slides are cited by PDF page
OFFSETS = {"romer1990_56": 70, "romer1990img_56": 70, "nb18_56": -2, "nb25_56": -2, "nb25img_56": -2,
           "ah1992_56": 321, "jones1995_56": 757, "jones1995q_56": 493, "jones2019_56": 858,
           "jones2019img_56": 858, "bloom2020_56": 1103}
BY_PDF_PAGE = ("aghlec_56", "aghlecimg_56")
IMG = "read from the page image"
WEB = ("pr18_56", "pr25_56")
# the scans whose rows are checked without spaces (Aghion and Howitt's OCR layer) or in an OCR text (Jones's scans)
SCANS = ("ah1992_56", "jones1995_56", "jones1995q_56")


def offset_words(off: int) -> str:
    return f"printed page = PDF page {'+' if off > 0 else '-'} {abs(off)}"


def check_readings(df: pd.DataFrame) -> None:
    src = meta()["sources"]
    n = 0
    for r in df.itertuples():
        assert r.file in src, (r.id, r.file)
        assert r.quote, f"{r.id}: no quotation"
        assert "@" not in r.quote + r.note, f"{r.id}: an e-mail address"
        vals = [float(x) for x in r.value.split(";")] if r.value else []
        got = read_text(r.id, " ".join(r.quote.split()))
        n += bool(vals)
        assert [round(g, 6) for g in got] == [round(v, 6) for v in vals], f"{r.id}: read {got}, value column {vals}"
    quoted("rows with values, each read from its quotation", n, N_QUOTED)
    assert set(READINGS) <= set(df["id"])
    notes = meta()["notes"]
    assert "English cardinals" in notes and all(f"'{w}'" in notes for w in ("three", "five", "four", "two"))
    assert set(src) == set(df["file"]), sorted(set(src) ^ set(df["file"]))
    # printed pages against PDF pages
    for key, off in OFFSETS.items():
        v = version(key)
        if key.startswith("romer1990"):
            assert "printed page = S + (PDF page + 70)" in v or "the same file as romer1990_56" in v, key
        elif "the same file as" not in v:
            assert offset_words(off) in v, key
        for r in df[df["file"] == key].itertuples():
            g = re.match(r"p\. S?(\d+) \(PDF p\. (\d+)\)", r.juan)
            assert g and int(g.group(1)) == int(g.group(2)) + off, (r.id, r.juan)
            assert key.startswith("romer1990") == r.juan.startswith("p. S"), (r.id, r.juan)
            assert r.juan == g.group(0) or r.juan == g.group(0) + ", " + IMG, (r.id, r.juan)
    for key in BY_PDF_PAGE:
        assert "cited by PDF page" in version(key) or "the same file as aghlec_56" in version(key), key
        for r in df[df["file"] == key].itertuples():
            assert re.fullmatch(r"PDF p\. \d+(, " + IMG + ")?", r.juan), (r.id, r.juan)
    for r in df.itertuples():
        fmt = src[r.file]["format"]
        if IMG in r.juan:
            assert fmt == "image", r.id
        if r.file in WEB:
            assert r.juan == "web page" and fmt == "html", (r.id, r.juan)
        if fmt == "json":
            assert r.juan == ("API record" if r.file.startswith("cr_") else "authority record"), (r.id, r.juan)
    for key in SCANS:
        assert src[key]["format"] == "image" and "spaces and hyphens are removed" in version(key), key
    for key in ("jones1995_56", "jones1995q_56"):
        assert "Tesseract OCR" in version(key), key
    # the image twins are the same files as their documents
    for twin, doc in (("romer1990img_56", "romer1990_56"), ("nb25img_56", "nb25_56"),
                      ("jones2019img_56", "jones2019_56"), ("aghlecimg_56", "aghlec_56")):
        assert src[twin]["sha256"] == src[doc]["sha256"] and src[twin]["url"] == src[doc]["url"], twin
    print(f"ok {len(df)} rows; {len(READINGS)} read by rules")


# ---------------------------------------------------------------------------------------------------
# 2. The quotations of the text: each “…” is a rendering of words of rows
TRANSLATIONS = {
    "点亮了一千盏灯": ("j19_lamps",),
    "站在巨人的肩上": ("nb18_shoulders", "nb25_shoulders"),
    "新增长理论": ("y2_kr_barking",),
    "工业启蒙": ("nb25_ie",),
}
# the words of the source each rendering renders, in the quotation
KEYWORDS = {
    "j19_lamps": ["lit a thousand lamps"],
    "nb18_shoulders": ['"standing on the shoulders of giants"'],
    "nb25_shoulders": ['"standing on the shoulders of giants"'],
    "y2_kr_barking": ['"new growth theory"'],
    "nb25_ie": ['"Industrial Enlightenment"'],
}
# the titles of the text, in 《》, and the published titles of the rows
TITLES = {"《内生的技术变化》": ("cr_romer1990", "Endogenous Technological Change"),
          "《通过创造性破坏实现增长的模型》": ("cr_ah1992", "A Model of Growth Through Creative Destruction"),
          "《思想越来越难找了吗？》": ("cr_bloom2020", "Are Ideas Getting Harder to Find?")}
JOURNALS = {"《政治经济学杂志》": ("r90_jpe", "Journal of Political Economy"),
            "《计量经济学》": ("ah_vol", "Econometrica"),
            "《经济学季刊》": ("jones1995q_56", "Quarterly Journal of Economics"),
            "《美国经济评论》": ("bloom2020_56", "American Economic Review")}


def tex_text() -> str:
    return "\n".join(l for l in TEX.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("%"))


def text_quotations() -> list[str]:
    """The “…” of the text; the chapter's own question is in the guide (checked by guide())."""
    t = tex_text().rstrip()
    assert t.endswith(NEXT), "the last words are not Chapter 57's question"
    assert t.count(GUIDE) == 1, "the question is not in the guide"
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
    t = tex_text()
    titles = set(re.findall(r"《[^》]*》", t))
    assert titles == set(TITLES) | set(JOURNALS), sorted(titles ^ (set(TITLES) | set(JOURNALS)))
    for title, (rid, words) in TITLES.items():
        has(rid, words)
    for title, (key, words) in JOURNALS.items():
        assert words in (quotes()[key] if key in quotes() else version(key)), (title, words)
    print(f"ok {n} quotations of the text found in the snapshots ({len(used)} distinct); "
          f"{len(TITLES)} titles, {len(JOURNALS)} journals")


# ---------------------------------------------------------------------------------------------------
# 3. Numbers: said() and the parts of the text it does not read
AMOUNT = re.compile(r"(\d[\d,]*(?:\.\d+)?)")
# what is not a number of the story: labels, citations, cross-references, the key equations (models() reads them), the
# display math, the sub- and superscripts of the math, the figures' labels
MASKS = [re.compile(r"\\begin\{keyeq\}.*?\\end\{keyeq\}", re.DOTALL),
         re.compile(r"\\\[.*?\\\]", re.DOTALL),
         re.compile(r"\\(?:label|cite|chref|secref|figref|tabref|exref|eqref|ref|nameref|url|fig)\{[^}]*\}"),
         re.compile(r"_\{[^}]*\}|_\d"),
         re.compile(r"\^\{[^}]*\}|\^\d"),
         re.compile(r"\{(?:fig|tab):[^}]*\}"),
         re.compile(r"\b[A-Z]\d{3}RC\b")]                                        # the BEA's series codes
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


def formula(phrase: str) -> None:
    """A formula of the text whose only numbers are the 0 and 1 of its algebra (the claims made of it are checked by
    models())."""
    found = [figure(d) for d in AMOUNT.findall(mask(phrase))]
    assert found and all(v in (0.0, 1.0) for v in found), (phrase, found)
    said(phrase, *found)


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
    for b in bad[:120]:
        print("    not read:", b)
    assert not bad, f"{len(bad)} numbers of the text not read by said()"
    print(f"ok all {len(runs_)} numbers of the text are read by said() ({len(set(COVERED))} phrases)")


N_ARITHMETIC = 8


def arithmetic() -> None:
    """Every chain a = b (or a ≈ b) of the text's inline math whose parts are plain arithmetic holds, to the rounding of
    the printed result; a per cent sign divides by 100."""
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


# ---------------------------------------------------------------------------------------------------
# The models
# The AK model (Jones 2019, eqs. 1-3) and the Solow model it is compared with
AK_A, AK_DELTA = 0.3, 0.05                 # ex:endogenous-ak (the book's setting)
AK_S0, AK_S1 = 0.20, 0.25
SELF_A, SELF_DELTA = 0.4, 0.06             # 自测题 1
SOLOW_ALPHA, SOLOW_NGD, SOLOW_G = 1 / 3, 0.06, 0.02   # the compare box: Chapter 40's capital share and n + g + δ


def ak_growth(s: float, A: float = AK_A, delta: float = AK_DELTA) -> float:
    """Jones's (3): g = sA - δ."""
    return s * A - delta


@lru_cache(maxsize=None)
def solow_path(s0: float = AK_S0, s1: float = AK_S1, T: float = 300.0):
    """The Solow model in capital per effective worker, k' = s k^α - (n + g + δ) k, from the steady state of s0 after
    the saving rate rises to s1 (solve_ivp); the growth of output per worker is g + α k'/k."""
    a, ngd, g = SOLOW_ALPHA, SOLOW_NGD, SOLOW_G
    k0 = (s0 / ngd) ** (1 / (1 - a))
    sol = solve_ivp(lambda t, k: s1 * k ** a - ngd * k, (0, T), [k0], rtol=1e-10, atol=1e-12, dense_output=True)
    t = np.linspace(0, T, 3001)
    k = sol.sol(t)[0]
    growth = g + a * (s1 * k ** a - ngd * k) / k
    return t, growth


# The book's minimal human-capital model: h' = B (1 - u) h
LUCAS_B, LUCAS_U, LUCAS_U1 = 0.1, 0.8, 0.7


def lucas_growth(u: float, B: float = LUCAS_B) -> float:
    return B * (1 - u)


# Romer (1990), eqs. (11)-(14), with ξ for his δ
R_ALPHA, R_BETA, R_RHO, R_SIGMA, R_XIH = 0.35, 0.35, 0.02, 2.0, 0.12


def Lam(a: float = R_ALPHA, b: float = R_BETA) -> float:
    """(12): Λ = α / ((1 - α - β)(α + β))."""
    return a / ((1 - a - b) * (a + b))


def Theta(a: float = R_ALPHA, b: float = R_BETA) -> float:
    """Θ = α / (α + β) of (14)."""
    return a / (a + b)


def romer_g(xiH: float, a=R_ALPHA, b=R_BETA, rho=R_RHO, sigma=R_SIGMA) -> float:
    """(13): g = (ξH - Λρ) / (σΛ + 1)."""
    L = Lam(a, b)
    return (xiH - L * rho) / (sigma * L + 1)


def romer_sp(xiH: float, a=R_ALPHA, b=R_BETA, rho=R_RHO, sigma=R_SIGMA) -> float:
    """(14): g^SP = (ξH - Θρ) / (Θσ + (1 - Θ))."""
    th = Theta(a, b)
    return (xiH - th * rho) / (th * sigma + 1 - th)


def romer_curve(n: int = 251, top: float = 0.25) -> pd.DataFrame:
    """fig:endo_romer: the two growth rates against ξH, 0 where negative."""
    x = np.linspace(0, top, n)
    return pd.DataFrame({"xiH": x, "g": np.maximum(0, [romer_g(v) for v in x]),
                         "sp": np.maximum(0, [romer_sp(v) for v in x])})


# The 2025 background's discrete version of Aghion and Howitt: (10) and (14); K = ψ(1 - α)L
def ah_z(gamma: float, beta: float, K: float) -> float:
    return (gamma * beta * K - 1 + beta) / (gamma - 1 + beta)


def ah_sp(gamma: float, beta: float, K: float, alpha: float) -> float:
    f = alpha ** (-1 / (1 - alpha))
    return ((gamma - 1) * beta * K * f - 1 + beta) / (gamma - 1)


def drastic(alpha: float) -> float:
    """Footnote 26: γ > α^(-α/(1-α))."""
    return alpha ** (-alpha / (1 - alpha))


AH_EX = dict(alpha=0.5, gamma=2.5, beta=0.95, K=0.04)       # the deeper box (the book's setting)


# Jones (1995), (7) and (8), with ξ for his δ̄
J_LAMBDA, J_PHI, J_N = 1.0, 0.5, 0.01
SELF_PHI = 0.6                              # 自测题 4


def jones_g(lam: float = J_LAMBDA, n: float = J_N, phi: float = J_PHI) -> float:
    """(8): g = λn / (1 - φ)."""
    return lam * n / (1 - phi)


@lru_cache(maxsize=None)
def jones_path(T: float = 400.0, phi: float = J_PHI, n: float = J_N, lam: float = J_LAMBDA, g0: float | None = None):
    """The growth rate of knowledge g_A and the log level of A relative to the old path after the share of researchers
    doubles at t = 0: from (7), with L_A growing at n, g_A' = g_A (λn - (1 - φ) g_A), and g_A jumps by the factor 2^λ.
    For φ = 1 and n = 0 the old growth rate is g0. Integrated with solve_ivp."""
    old = jones_g(lam, n, phi) if phi < 1 else g0
    x0 = 2 ** lam * old
    sol = solve_ivp(lambda t, y: [y[0] * (lam * n - (1 - phi) * y[0]), y[0] - old], (0, T), [x0, 0.0],
                    rtol=1e-11, atol=1e-14, dense_output=True)
    assert sol.success
    return sol.sol, old


def jones_closed(t, g: float = None, phi: float = J_PHI, n: float = J_N, lam: float = J_LAMBDA):
    """The closed form of the logistic: g_A = g / (1 - (1 - 2^-λ) e^(-λ n t))."""
    g = jones_g(lam, n, phi) if g is None else g
    return g / (1 - (1 - 2 ** -lam) * np.exp(-lam * n * t))


def jones_halflife(phi=J_PHI, n=J_N, lam=J_LAMBDA) -> float:
    """The years until the excess growth g_A - g halves (root of the closed form)."""
    g = jones_g(lam, n, phi)
    c = 1 - 2 ** -lam
    # g/(1 - c e) - g = (g(2^λ) - g)/2  ->  solve for e
    target = g + (2 ** lam * g - g) / 2
    e = (1 - g / target) / c
    return -math.log(e) / (lam * n)


def jones_level(t: float, phi=J_PHI) -> float:
    sol, _ = jones_path(phi=phi)
    return math.exp(sol(t)[1])


FULL_G0 = 0.02                              # the fully endogenous comparison: φ = 1, n = 0, the same old rate


# ---------------------------------------------------------------------------------------------------
# The data: research and TFP in the United States
FIRST, LAST, DEC0, DEC1 = 1950, 2025, 1950, 2019


@lru_cache(maxsize=None)
def ideas_annual() -> pd.DataFrame:
    """Annual means of the quarters: R&D (business + government), its share of nominal GDP (%), effective research
    = R&D / (GDP / population) in millions of persons, Fernald's TFP growth (% a year)."""
    df, m = load_snapshot(BEA, dtype=str)
    assert 56 in m["used_in"] and m["fetch"] == FETCH and m["citation"] == "bea53"
    df = df.assign(year=df["date"].str[:4].astype(int))
    assert len(df) == 4 * (LAST - FIRST + 1) and df["year"].min() == FIRST and df["year"].max() == LAST
    a = df.drop(columns="date").astype(float).groupby("year").mean()
    a.index = a.index.astype(int)
    out = pd.DataFrame(index=a.index)
    out["rd"] = a["Y006RC"] + a["Y057RC"]
    out["share"] = 100 * out["rd"] / a["A191RC"]
    out["eff"] = out["rd"] / (a["A191RC"] / a["B230RC"]) / 1000          # B230RC in thousands: millions of persons
    t, mt = load_snapshot(TFP, dtype=str)
    assert 56 in mt["used_in"] and mt["fetch"] == FETCH and mt["citation"] == "fernald2014"
    t = t.astype(float).set_index("year")
    t.index = t.index.astype(int)
    assert list(t.index) == list(range(FIRST, LAST + 1))
    out["tfp"] = t["dtfp"]
    return out


@lru_cache(maxsize=None)
def ideas_decades() -> pd.DataFrame:
    """tab:endogenous-ideas: decade means 1950-2019; research productivity = TFP growth / effective research, 1950s = 1."""
    a = ideas_annual().loc[DEC0:DEC1]
    d = a.groupby((a.index // 10) * 10)[["tfp", "share", "eff"]].mean()
    p = d["tfp"] / d["eff"]
    d["prod"] = p / p.iloc[0]
    assert list(d.index) == list(range(1950, 2020, 10))
    return d


def per_year(ratio: float, years_: float = 60) -> float:
    """The average growth (% a year, log) of a ratio over the years between the 1950s and the 2010s."""
    return 100 * math.log(ratio) / years_


# ---------------------------------------------------------------------------------------------------
# 4. The equations as printed, and the claims made of them
AK_EQS = "Y_t=AK_t ,\\qquad \\dot K_t=sY_t-\\delta K_t ."
AK_KEY = "g\\equiv\\frac{\\dot Y_t}{Y_t}=sA-\\delta .\\label{eq:endogenous-ak}"
ROMER_1 = "Y(H_Y,L,x)=H_Y^{\\alpha}L^{\\beta}\\int_0^{\\infty}x(i)^{1-\\alpha-\\beta}\\,di ."
ROMER_3 = "\\dot A=\\xi H_A A ."
ROMER_11 = "g=\\xi H_A=\\xi H-\\Lambda r ,\\qquad \\Lambda=\\frac{\\alpha}{(1-\\alpha-\\beta)(\\alpha+\\beta)} ."
ROMER_EULER = "$g=\\dot C/C=(r-\\rho)/\\sigma$"
ROMER_13 = "g=\\frac{\\xi H-\\Lambda\\rho}{\\sigma\\Lambda+1} .\\label{eq:endogenous-romer}"
ROMER_14 = "g^{SP}=\\frac{\\xi H-\\Theta\\rho}{\\Theta\\sigma+(1-\\Theta)} ,\\qquad \\Theta=\\frac{\\alpha}{\\alpha+\\beta} ."
AH_4 = "v(q)=\\frac{(1+r)(1-\\alpha)L}{r+z}\\,q ."
AH_5 = "r+z=\\gamma\\psi(1-\\alpha)L ."
AH_9 = "1+g\\equiv\\frac{Y_{t+1}}{Y_t}=\\frac{Q_{t+1}}{Q_t}=(1-z)\\cdot1+z\\gamma=1+z(\\gamma-1) ."
AH_10 = "z=\\frac{\\gamma\\beta\\psi(1-\\alpha)L-1+\\beta}{\\gamma-1+\\beta} .\\label{eq:endogenous-ah}"
AH_14 = "z^{SP}=\\frac{(\\gamma-1)\\beta\\psi(1-\\alpha)\\alpha^{-1/(1-\\alpha)}L-1+\\beta}{\\gamma-1} ."
JONES_7 = "\\frac{\\dot A}{A}=\\xi\\,\\frac{L_A^{\\lambda}}{A^{1-\\phi}} ."
JONES_8 = "g_A=g_{Y/L}=g_{C/L}=g_{K/L}=g\\equiv\\frac{\\lambda n}{1-\\phi} .\\label{eq:endogenous-jones}"
AAZ = "A_{t+1}-A_t=\\mu_n(\\gamma-1)A_t+\\mu_m(\\bar A_t-A_t) ."
JONES_ODE = "$\\dot g_A=g_A[\\lambda n-(1-\\phi)g_A]$"
JONES_CLOSED = "$g_A=0.02/(1-0.5e^{-0.01t})$"


def models() -> None:
    t = tex_text()
    # the equations as the sources print them (the renamings are stated in the text)
    for eq, rid, *words in ((AK_EQS, "j19_eqs", "Y_t = AK_t (1) K̇_t = sY_t − δK_t, (2)"),
                           (AK_KEY, "j19_eq3", "g_Y ≡ Ẏ_t/Y_t = sA − δ. (3)"),
                           (ROMER_1, "r90_eq1", "Y(H_Y, L, x) = H_Y^α L^β ∫_0^∞ x(i)^(1-α-β) di. (1')"),
                           (ROMER_3, "r90_eq3", "Ȧ = δH_A A, (3)"),
                           (ROMER_11, "r90_eq11", "g = δH_A = δH - Λr, (11')"),
                           (ROMER_EULER, "r90_euler", "g = Ċ/C = (r - ρ)/σ"),
                           (ROMER_13, "r90_eq13", "g = (δH - Λρ)/(σΛ + 1), (13)"),
                           (ROMER_14, "r90_eq14", "g* = (δH - Θρ)/(Θσ + (1 - Θ)), (14) where Θ = α/(α + β)."),
                           (AH_4, "nb25_eq4", "v(q) = (1 + r*) (1 − α)L/(r* + z*) q, (4)"),
                           (AH_5, "nb25_eq5", "r? + z ? = γψ(1 − α)L, (5)"),
                           (AH_9, "nb25_eq9", "(1 − z*)·1 + z*·γ = 1 + z*(γ − 1). (9)"),
                           (AH_10, "nb25_eq10", "z* = (γβψ(1 − α)L − 1 + β)/(γ − 1 + β). (10)"),
                           (AH_14, "nb25_eq14", "z*_SP = ((γ − 1)βψ(1 − α)α^(−1/(1−α)) L − 1 + β)/(γ − 1). (14)"),
                           (JONES_7, "j95_eq7", "Ȧ/A = δ L_A^λ / A^(1−φ) (7)"),
                           (JONES_8, "j95_eq7", "g_A = g_y = g_c = g_k = g ≡ λn/(1 − φ), (8)"),
                           (AAZ, "ag_eq", "A_{t+1} − A_t = μ_n(γ − 1)A_t + μ_m(Ā_t − A_t)")):
        assert eq in t, eq
        has(rid, *words)
    has("r90_eq11", "Λ = α/((1 - α - β)(α + β)). (12)")
    has("nb25_profit", "π(q) = (1 − α)qL")
    has("nb25_fn29", "γψ(1−α)L > 1/β−1 and 1 > βψ(1−α)L")
    say("$\\gamma\\psi(1-\\alpha)L>1/\\beta-1$，并且 $1>\\beta\\psi(1-\\alpha)L$")
    noted("nb25_eq5", "'?' for the star")
    for eq in (JONES_ODE, JONES_CLOSED):
        assert eq in t, eq
    # the renamings are stated: ξ for Romer's and Jones's δ, g^SP for Romer's g*, Π for the profit, no stars
    say("本书把他的 $\\delta$ 记作 $\\xi$，$\\delta$ 留给折旧", "本书照录，只把 $\\delta$ 记作 $\\xi$",
        "本书把他的 $g^{*}$ 记作 $g^{SP}$，星号留给中性利率", "本书把利润记作 $\\Pi$，$\\pi$ 留给通胀",
        "本书去掉了他们给稳态变量加的星号", "他的式 (7) 如下，本书把他的 $\\delta$ 记作 $\\xi$：",
        "本书把他的 $g_Y$ 记作 $g$",
        "本书把他们的总增长率记作 $1+g$")
    notes = meta()["notes"]
    assert "writes ξ for Romer's and Jones's research productivity δ" in notes
    assert "g^SP for Romer's g*" in notes and "r, z, g and z^SP" in notes
    # the AK model: the growth rate rises one for one with sA
    assert math.isclose(ak_growth(AK_S1) - ak_growth(AK_S0), AK_A * (AK_S1 - AK_S0))
    # the Solow model: the rise of the saving rate raises growth for a while, then growth returns to g
    tt, gr = solow_path()
    assert gr[1] > SOLOW_G + 1e-3 and abs(gr[-1] - SOLOW_G) < 1e-6 and np.all(np.diff(gr[1:]) < 0)
    # Romer: (13) is (11) with the Euler equation; Λ = Θ/(1 - α - β) > Θ; the planner grows faster above both
    # thresholds; L does not appear
    for xiH in np.linspace(0.04, 0.4, 37):
        g = romer_g(xiH)
        r = R_RHO + R_SIGMA * g
        assert math.isclose(g, xiH - Lam() * r, abs_tol=1e-12)
        assert romer_sp(xiH) > g
    for a, b in ((0.35, 0.35), (0.2, 0.5), (0.6, 0.1), (0.1, 0.1)):
        markup = 1 / (1 - a - b)
        assert math.isclose(Lam(a, b), Theta(a, b) * markup) and markup > 1 and Lam(a, b) > Theta(a, b)
    # doubling H more than doubles g (the 自测题 2 answer)
    assert romer_g(2 * R_XIH) > 2 * romer_g(R_XIH)
    # Aghion and Howitt: (10) solves (5), (9) and the Euler equation 1 + g = β(1 + r) on the balanced path
    rng = np.random.default_rng(56)
    n_ok = 0
    for _ in range(20000):
        alpha = rng.uniform(0.05, 0.95)
        G = drastic(alpha)
        gamma = G * rng.uniform(1.0001, 4)
        beta = rng.uniform(0.5, 0.999)
        K = rng.uniform(1e-4, 0.999 / beta)            # 1 > βK (footnote 29)
        z = ah_z(gamma, beta, K)
        r = gamma * K - z
        assert math.isclose(1 + z * (gamma - 1), beta * (1 + r), rel_tol=1e-12, abs_tol=1e-12)
        # the deeper box: f = G/α ≥ G/(G - 1), so (γ - 1) f > γ when γ > G, and z < z^SP when (10)'s numerator > 0
        f = alpha ** (-1 / (1 - alpha))
        assert math.isclose(f, G / alpha) and G >= math.exp(alpha) - 1e-12 >= 1 + alpha - 1e-12
        assert f >= G / (G - 1) - 1e-9 and (gamma - 1) * f > gamma
        assert (gamma * beta * K - 1 + beta > 0) == (gamma * K > 1 / beta - 1)      # footnote 29, first condition
        if gamma * beta * K - 1 + beta > 0:
            assert z < ah_sp(gamma, beta, K, alpha)
            n_ok += 1
            # z rises with γ, with ψ(1 - α)L and with β
            h = 1e-6
            assert ah_z(gamma + h, beta, K) > z and ah_z(gamma, beta, K + h) > z
            assert ah_z(gamma, min(beta + h, 0.9999999), K) >= z
    assert n_ok > 1000
    # Jones: (8) is the steady state of g_A' = g_A (λn - (1 - φ) g_A); solve_ivp against the closed form
    sol, g0 = jones_path()
    ts = np.linspace(0, 400, 801)
    assert np.allclose(sol(ts)[0], jones_closed(ts), rtol=1e-8, atol=1e-11)
    assert math.isclose(math.exp(sol(400)[1]), jones_level(400))
    limit = 2 ** (J_LAMBDA / (1 - J_PHI))              # ln A rises by λ ln 2 / (1 - φ) in the end
    assert jones_level(400) < limit and limit - jones_level(400) < 0.1
    full, g_full = jones_path(phi=1.0, n=0.0, g0=FULL_G0)
    assert np.allclose(full(ts)[0], 2 * FULL_G0, rtol=1e-12)
    print(f"ok the equations as printed; Romer's, Aghion and Howitt's and Jones's claims ({n_ok} draws with growth); "
          f"solve_ivp agrees with the closed form")


def compare_cells() -> None:
    """The direction words of the three compare boxes are the signs the models compute."""
    word = {True: "上升", False: "下降"}
    # box 1: a permanent rise of the investment rate; Solow (solve_ivp) and AK
    tt, gr = solow_path()
    up_first, back = gr[1] > SOLOW_G, abs(gr[-1] - SOLOW_G) < 1e-6
    assert back
    g0, g1 = ak_growth(AK_S0), ak_growth(AK_S1)
    say(f"\\cmprow{{投资率永久提高 5 个百分点}}{{增长率先{word[bool(up_first)]}，再回到原来的水平（本书的计算）}}"
        f"{{增长率永久{word[g1 > g0]} 1.5 个百分点（本书的计算）}}")
    # AK: the growth rate does not depend on K, so poor and rich grow alike
    assert ak_growth(AK_S0) == AK_S0 * AK_A - AK_DELTA
    say("{否，增长率与资本的多少无关（本书的推导）}")
    # box 2: more research input or more productive research; Romer's g rises with ξH, Aghion and Howitt's z with
    # ψ(1 - α)L (K here), which rises with L and with ψ
    h = 1e-6
    romer_up = all(romer_g(x + h) > romer_g(x) for x in np.linspace(0.04, 0.4, 37))
    e = AH_EX
    ah_up = all(ah_z(e["gamma"], e["beta"], K + h) > ah_z(e["gamma"], e["beta"], K)
                for K in np.linspace(0.01, 0.9 / e["beta"], 50))
    say(f"\\cmprow{{研究投入或研究效率提高}}{{$\\xi H$ 增大，增长率{word[romer_up]}（本书的推导）}}"
        f"{{$\\psi$ 或 $L$ 增大，创造性破坏率{word[ah_up]}（本书的推导）}}")
    # box 2: equilibrium against the optimum; Romer's planner grows faster, and in this chapter's version of Aghion and
    # Howitt z < z^SP (models() draws it)
    less = romer_sp(R_XIH) > romer_g(R_XIH) and ah_sp(e["gamma"], e["beta"], e["K"], e["alpha"]) > ah_z(
        e["gamma"], e["beta"], e["K"])
    say(f"{{研究{'太少' if less else '太多'}\\cite{{promer1990}}}}", f"本章的版本里{'太少' if less else '太多'}（本书的推导）")
    # box 3: the researchers double; with φ = 1 the rate doubles for good, with φ < 1 it rises and returns
    full, _ = jones_path(phi=1.0, n=0.0, g0=FULL_G0)
    sol, _ = jones_path()
    assert math.isclose(full(300)[0], 2 * FULL_G0)
    semi_up = sol(0)[0] > jones_g()
    semi_back = 0 < sol(400)[0] - jones_g() < 0.05 * (sol(0)[0] - jones_g())       # back to λn/(1 - φ)
    assert semi_back
    say(f"{{长期增长率翻一番（本书的计算）}}{{增长率先{word[bool(semi_up)]}，再回到原来的水平（本书的计算）}}")
    # box 3: the long-run rate is proportional to n with φ < 1
    assert math.isclose(jones_g(n=2 * J_N), 2 * jones_g())
    say("{长期增长率与它成正比\\cite{jones1995}}")
    print("ok the direction words of the three compare boxes are the computed signs")


# ---------------------------------------------------------------------------------------------------
# The text, section by section
def year_in(rid: str, pattern: str) -> int:
    m_ = re.search(pattern, quotes()[rid])
    assert m_, (rid, pattern)
    return int(m_.group(1))


def guide(F, Y, Q):
    said("推导 AK 模型与罗默（1990）基于知识非竞争性的模型", Y["cr_romer1990"])
    said("说明卢卡斯（1988）的思路", Y["cr_lucas1988"])
    said("概括阿吉翁与霍伊特（1992）的创造性破坏模型，说明分散的均衡与最优有哪三处差别", F["ah_vol"][2])
    assert F["nb25_three"][0] == 3
    said("用 Jones（1995）的规模效应检验与美国 1950 年以来的数据检验它们", Y["cr_jones1995"], FIRST)


def opening(F, Y, Q):
    has("r90_conf", "State University of New York at Buffalo", "Economic Development")
    said("1988 年 5 月，纽约州立大学布法罗分校", F["r90_conf"][0], month("r90_conf", "May"))
    said("罗默（Paul M. Romer，1955 年生）", F["loc_romer"][0])
    assert F["loc_romer_b"][0] == F["loc_romer"][0]
    said("两年后登在《政治经济学杂志》第 98 卷第 5 期的第 2 部分", *F["r90_jpe"][1:])
    assert F["r90_jpe"][0] - F["r90_conf"][0] == 2
    has("r90_ten", "(Maddison 1982)")
    said("论文的第一句引 Maddison（1982）说", year_in("r90_ten", r"Maddison (\d{4})"))
    said("今天美国每工作一小时的产出，价值是 100 年前的 10 倍", F["r90_ten"][1], F["r90_ten"][0])
    has("r90_1950s", "almost all the change in output per hour worked to technological change")
    said("1950 年代的经济学家把每小时产出的变化几乎全部归于技术变化", F["r90_1950s"][0])
    has("r90_hedge", "effective labor force", "effective stock of capital", "has surely been important as well")
    say("后来的分析看重有效劳动力与有效资本存量的增加，他说技术变化肯定也很重要")
    has("r90_conclusions", "too little human capital is devoted to research", "having a large population is not sufficient")
    has("pr18_romer", "for integrating technological innovations into long-run macroeconomic analysis")
    has("pr18_nordhaus", "for integrating climate change into long-run macroeconomic analysis")
    noted("pr18_nordhaus_b", "William D. Nordhaus")
    said("同年获奖的诺德豪斯（William D. Nordhaus，1941 年生）", F["pr18_nordhaus_b"][0])
    said("2018 年 10 月 8 日，瑞典皇家科学院决定把当年的经济学奖授予罗默", F["pr18_date"][1],
         month("pr18_date", "October"), F["pr18_date"][0])
    said("2025 年 10 月 13 日，科学院把奖授予莫基尔", F["pr25_date"][1], month("pr25_date", "October"),
         F["pr25_date"][0])
    noted("pr25_mokyr_b", "Joel Mokyr")
    said("莫基尔（Joel Mokyr，1946 年生）", F["pr25_mokyr_b"][0])
    noted("pr25_three", "Joel Mokyr, Philippe Aghion and Peter Howitt")
    noted("pr25_half", "Mokyr's half")
    noted("pr25_ah", "jointly to Aghion and Howitt")
    said("阿吉翁（Philippe Aghion，1956 年生）", F["loc_aghion"][1])
    said("霍伊特（Peter Howitt，1946 年生）", F["loc_howitt"][0])
    said("索洛（Robert M. Solow，1924—2023）", Y["loc_solow_b"], Y["loc_solow_d"])


def world(F, Y, Q):
    assert "8 October 2018" in version("nb18_56")
    said("科学院在 2018 年的科学背景里说", F["pr18_date"][1])
    said("1984 年，一套更全面的跨国数据刚刚问世，即 Summers 与 Heston 的数据", F["nb18_sh"][0])
    has("j19_sh", "more than 100 countries back to 1950")
    said("他们用国际比较项目为 100 多个国家构造了可比的数据，最早到 1950 年", F["j19_sh"][2], F["j19_sh"][3])
    noted("nb18_115", "Figure 1")
    said("科学院在图 1 里画出 115 个国家 1960 年相对美国的收入与 1960—1981 年的平均增长率", 1, F["nb18_115"][3],
         F["nb18_115"][0], F["nb18_115"][1], F["nb18_115"][2])
    said("Jones 2019 年为罗默获奖写过一篇评述", Y["cr_jones2019"])
    noted("j19_counts", "Microsoft Academic")
    c = F["j19_counts"]
    said("1973—1983 年发表的增长论文里，被引用超过 1,000 次的有 49 篇", c[0], c[1], c[3], c[2])
    said("1986—1996 年，这个数增加到 266 篇，是原来的 5 倍多", c[4], c[5], c[7], c[6])
    assert c[7] / c[2] > c[6]
    has("j19_marshall", "Romer's dissertation advisers at Chicago")
    said("卢卡斯（Robert E. Lucas Jr.，1937—2023）1988 年发表的马歇尔讲座影响极大", Y["loc_lucas_b"], Y["loc_lucas_d"],
         Y["cr_lucas1988"])
    has("nb18_lucas", "independently and concurrently", "1995 Economics Laureate")
    said("他是 1995 年经济学奖的得主", F["nb18_lucas"][0])


def ak(F, Y, Q):
    has("nb18_peter", "α < 1", "α = 1")
    said("$\\alpha<1$ 时增长会逐渐停下来，$\\alpha=1$ 时则以不变的速度持续", *F["nb18_peter"])
    said("$\\alpha=1$ 的模型叫 AK 模型", F["nb18_peter"][1])
    said("Jones 写出它最简单的形式，即他的式 (1) 与式 (2)", 1, 2)
    said("产出的增长率就是他的式 (3)", 3)
    said("它的早期版本出自 von Neumann（1945）与 Frankel（1962），索洛（1956）也明确分析过", *F["j19_ak"])
    said("1980 年代，卢卡斯（1988）、Jones 与 Manuelli（1990）、Rebelo（1991）都属于这一类，罗默（1986）在稍宽的解释下也算",
         *F["j19_ak80"])
    said("罗默（1986）把 $K$ 解释为知识，卢卡斯（1988）把它换成人力资本", *F["j19_hc"])
    # ex:endogenous-ak
    g0, g1 = ak_growth(AK_S0), ak_growth(AK_S1)
    said("设 $A=0.3$，$\\delta=0.05$（本书的设定）", AK_A, AK_DELTA)
    said("投资率是 20\\% 时", 100 * AK_S0)
    said("$g=0.2\\times0.3-0.05=0.01$，即每年 1\\%", AK_S0, AK_A, AK_DELTA, g0, 100 * g0)
    said("投资率提高到 25\\%，$g=0.25\\times0.3-0.05=0.025$，即每年 2.5\\%", 100 * AK_S1, AK_S1, AK_A, AK_DELTA, g1,
         100 * g1)
    said("投资率每高 1 个百分点，增长率就永久高 0.3 个百分点", 1, 100 * (ak_growth(AK_S0 + 0.01) - g0))
    has("bs_alpha", "in the neighborhood of 0.8", "diminishing returns to capital set in slowly")
    said("资本份额得在 0.8 左右", F["bs_alpha"][0])
    has("bs_alpha1", "may seem to be minor", "a half life of 27 years", "versus infinity in the latter")
    said("0.8 与 1 的差别看似不大，半衰期却一个是 27 年，一个是无穷", *F["bs_alpha1"])
    has("nb18_spill", "In his 1986 paper", "spillover effect of capital formation", "no explicit decisions")
    said("罗默 1986 年的论文用资本形成的溢出补救这个缺点", F["nb18_spill"][0])
    noted("nb18_rebelo", "Rebelo (1991)", "capital goods produced without labour")
    has("nb18_rebelo", "without technological change", "produced without decreasing returns")
    said("科学院还介绍了 Rebelo（1991）的模型", Y["nb18_rebelo"])
    noted("nb18_lucas2", "Lucas (1988)")
    said("在卢卡斯（1988）里，人力资本持续而内生地积累", Y["cr_lucas1988"])
    said("Jones 把这条思路追溯到 Uzawa（1965）", F["j19_uzawa"][0])
    # the book's minimal human-capital model
    formula("每个人把 $1-u$ 的时间用来学习，人力资本按 $\\dot h=B(1-u)h$ 积累")
    formula("人力资本的增长率就是 $B(1-u)$")
    said("取 $B=0.1$，$u=0.8$，增长率是每年 2\\%", LUCAS_B, LUCAS_U, 100 * lucas_growth(LUCAS_U))
    said("学习的时间增加到 30\\%，增长率就升到 3\\%", 100 * (1 - LUCAS_U1), 100 * lucas_growth(LUCAS_U1))
    # the compare box: the Solow row is the simulation of solow_path()
    said("投资率永久提高 5 个百分点", 100 * (AK_S1 - AK_S0))
    said("增长率永久上升 1.5 个百分点", 100 * (g1 - g0))
    say("增长率先上升，再回到原来的水平（本书的计算）")
    said("索洛模型的资本份额取 1，就是 AK 模型", F["nb18_peter"][1])
    said("资本份额 0.8 与 1 看似差别不大，半衰期却从 27 年变成无穷", *F["bs_alpha1"])


def romer(F, Y, Q):
    said("罗默 1990 年的论文不再把增长当作资本积累的副产品", Y["cr_romer1990"])
    assert F["r90_premises"][0] == 3
    has("r90_first", "lies at the heart of economic growth")
    has("r90_second", "intentional actions taken by people who respond to market incentives")
    say("一是技术变化，即把原材料组合起来的指令的改进，是经济增长的核心", "二是技术变化在很大程度上来自人们响应市场激励的有意行动")
    said("科学院说，罗默在 1990 年的论文里提出，一个长期增长模型最好具备五条性质", F["nb18_five"][0])
    assert F["nb18_five"][1] == 5 and all(f"{k}. " in Q["nb18_props"] for k in range(1, 6))
    has("r90_engineer", "the same human capital", "years of forgone participation in the labor market")
    said("与 100 年前的一位，人力资本相同", F["r90_engineer"][0])
    said("最终品的生产是他的式 ($1'$)", 1)
    said("研究部门按他的式 (3) 生产新的设计", 3)
    said("这就是他的式 (11) 与式 (12)", 11, 12)
    said("两式联立，得到他的式 (13)", 13)
    has("r90_noL", "equation (11)")
    said("罗默说，式 (11) 令人意外的是", F["r90_noL"][0])
    noted("r90_noL", "the cost of a durable")
    said("求增长率时要把 $H$ 换成全世界的人力资本 $2H$", F["r90_2H"][0])
    said("社会计划者的增长率是他的式 (14)", 14)
    noted("r90_higher", "of Θ for Λ and of 1 - Θ for 1")
    formula("用 $\\Theta$ 代替 $\\Lambda$、用 $1-\\Theta$ 代替 1")
    has("r90_markup", "Λ from equation (12)", "this coefficient Θ times the markup", "1/(1 − α − β)")
    has("r90_part", "part of the difference")
    has("r90_external", "correcting for the external effects", "production of new ideas")
    noted("r90_external", "1 - Θ")
    formula("$\\Lambda$ 等于 $\\Theta$ 乘以垄断部门的加成 $1/(1-\\alpha-\\beta)$")
    formula("加成大于 1，所以 $\\Lambda$ 总比 $\\Theta$ 大（本书的推导）")
    formula("分母里的 1 换成 $1-\\Theta$")
    # ex:endogenous-romer
    L_, th, g = Lam(), Theta(), romer_g(R_XIH)
    sp = romer_sp(R_XIH)
    assert R_ALPHA == R_BETA
    said("取 $\\alpha=\\beta=0.35$，$\\rho=0.02$，$\\sigma=2$，$\\xi H=0.12$（本书的设定）", R_ALPHA, R_RHO, R_SIGMA, R_XIH)
    said("$\\Lambda=0.35/(0.3\\times0.7)\\approx1.667$，$\\Theta=0.5$", R_ALPHA, 1 - R_ALPHA - R_BETA, R_ALPHA + R_BETA,
         L_, th)
    said("$g=(0.12-1.667\\times0.02)/(2\\times1.667+1)\\approx0.02$，即每年 2\\%", R_XIH, L_, R_RHO, R_SIGMA, L_, 1, g,
         100 * g)
    said("利率 $r=\\rho+\\sigma g=0.06$", R_RHO + R_SIGMA * g)
    assert math.isclose(g / R_XIH, 1 / 6, abs_tol=1e-3)
    said("研究部门用掉人力资本的六分之一，约 16.7\\%", 100 * g / R_XIH)
    said("计划者的增长率是 $g^{SP}=(0.12-0.5\\times0.02)/(0.5\\times2+0.5)\\approx0.0733$，研究用掉人力资本的约 61.1\\%",
         R_XIH, th, R_RHO, th, R_SIGMA, 1 - th, sp, 100 * sp / R_XIH)
    said("均衡要有增长，$\\xi H$ 要大于 $\\Lambda\\rho\\approx0.033$；计划者只要大于 $\\Theta\\rho=0.01$", L_ * R_RHO,
         th * R_RHO)
    assert abs(romer_g(L_ * R_RHO)) < 1e-12 and abs(romer_sp(th * R_RHO)) < 1e-12
    said("两个这样的经济一体化，$\\xi H$ 变成 0.24，均衡的增长率升到 4.77\\%，计划者的升到 15.33\\%", 2 * R_XIH,
         100 * romer_g(2 * R_XIH), 100 * romer_sp(2 * R_XIH))
    # fig:endo_romer
    said("\\fig{endo_romer}{罗默（1990）的增长率与人力资本", Y["cr_romer1990"])
    said("均衡按式 (13)，计划者按式 (14)，增长率为负时取零", 13, 14)
    said("$\\alpha=\\beta=0.35$，$\\rho=0.02$，$\\sigma=2$；两条竖线是", R_ALPHA, R_RHO, R_SIGMA)


def creative(F, Y, Q):
    said("他们 1992 年在《计量经济学》第 60 卷第 2 期发表", F["ah_vol"][2], F["ah_vol"][0], F["ah_vol"][1])
    noted("ah_schumpeter", "Schumpeter (1942, p. 83)")
    said("他们引熊彼特（1942）的话", F["nb25_schumpeter"][0])
    has("nb25_sustained", "can actually be sustained")
    said("本书按科学院 2025 年科学背景里的离散时间版本讲", F["pr25_date"][1])
    has("nb25_innov", "z = xψ/q", "ψ > 0")
    said("成功的概率是 $z=x\\psi/q$，$\\psi>0$ 衡量研发的生产率", F["nb25_innov"][0])
    said("一次创新把质量提高到 $\\gamma$ 倍，$\\gamma>1$", F["nb25_step"][0])
    has("nb25_profit", "p = 1, y = qL")
    has("nb25_units", "α units of a final output good into one unit of output")
    has("nb25_alpha", "α ∈ (0, 1)")
    formula("在位者每生产一单位产品要用掉 $\\alpha$ 单位最终品，$0<\\alpha<1$")
    formula("价格是 1，产量是 $qL$，利润是 $\\Pi(q)=(1-\\alpha)qL$")
    said("在位者的价值是他们的式 (4)", 4)
    said("自由进入给出式 (5)", 5)
    formula("家庭的消费欧拉方程是 $C_{t+1}/C_t=\\beta(1+r_{t+1})$")
    said("总的增长是他们的式 (9)", 9)
    formula("本书把他们的总增长率记作 $1+g$")
    said("三式联立，得到他们的式 (10)", 10)
    formula("要有内点解，他们假定 $\\gamma\\psi(1-\\alpha)L>1/\\beta-1$，并且 $1>\\beta\\psi(1-\\alpha)L$")
    has("ah_size", "size of innovations", "size of the skilled labor force", "productivity of research")
    has("nb25_lobby", "do not shield an incumbent firm", "but blocking entry does")
    said("这就是 Arrow（1962）所说的替代效应", F["nb25_arrow"][0])
    said("计划者的创造性破坏率是他们的式 (14)", 14)
    has("nb25_three", "partially go in opposing directions")
    said("科学院说，式 (10) 与式 (14) 之间有三处差别", F["nb25_three"][1], F["nb25_three"][2])
    has("nb25_stealing", "premultiplied by γ − 1", "just γ")
    has("nb25_private", "only internalize the effect as long as they stay in business", "uncertain")
    said("第一处是分子的 $\\gamma$ 在计划者那里换成了 $\\gamma-1$", F["nb25_stealing"][0])
    noted("nb25_diff2", "the additive β in the denominator of (10)")
    said("第二处是式 (10) 分母里多出的 $\\beta$", 10)
    noted("nb25_diff3", "the factor α^(−1/(1−α)) in (14)")
    said("第三处是式 (14) 里的因子 $\\alpha^{-1/(1-\\alpha)}$", 14)
    # the deeper box
    noted("nb25_drastic", "footnote 26", "γ > α^(−α/(1−α))")
    said("科学院在脚注 26 里假定创新是剧烈的", 26)
    formula("由 $-\\ln\\alpha\\ge1-\\alpha$ 得 $G\\ge e^{\\alpha}\\ge1+\\alpha$，于是 $f\\ge G/(G-1)$")
    formula("$G/(G-1)$ 随 $G$ 递减，$\\gamma>G$ 时 $f>\\gamma/(\\gamma-1)$，即 $(\\gamma-1)f>\\gamma$")
    said("所以式 (14) 的分子大于式 (10) 的分子，分母 $\\gamma-1$ 又小于 $\\gamma-1+\\beta$；只要式 (10) 的分子为正",
         14, 10, 1, 1, 10)
    said("脚注 29 的第一个条件正是这个分子为正（本书的推导）", 29)
    said("创新不剧烈的情形是阿吉翁与霍伊特（1992）的又一个新意", F["nb25_nondrastic"][0])
    e = AH_EX
    K = e["K"]
    z, zsp = ah_z(e["gamma"], e["beta"], K), ah_sp(e["gamma"], e["beta"], K, e["alpha"])
    assert e["gamma"] > drastic(e["alpha"]) and e["gamma"] * K > 1 / e["beta"] - 1 and 1 > e["beta"] * K
    f = e["alpha"] ** (-1 / (1 - e["alpha"]))
    assert (e["gamma"] - 1) * K * f > 1 / e["beta"] - 1 and zsp < e["gamma"] - 1          # footnote 32
    said("例如 $\\alpha=0.5$ 时，剧烈要求 $\\gamma>2$；取 $\\gamma=2.5$，$\\beta=0.95$，$\\psi(1-\\alpha)L=0.04$，"
         "$z$ 约 1.84\\%，$z^{SP}$ 约 11.87\\%", e["alpha"], drastic(e["alpha"]), e["gamma"], e["beta"], 1, K,
         100 * z, 100 * zsp)
    noted("nb25_ten", "the United States")
    said("在美国，典型的一年里超过 10\\% 的企业进入或退出市场", F["nb25_ten"][0])
    said("\\begin{compare}{品种扩张与质量阶梯}{罗默（1990）}{阿吉翁与霍伊特（1992）}", Y["cr_romer1990"], F["ah_vol"][2])


def test(F, Y, Q):
    said("Jones 1995 年在《经济学季刊》上用时间序列检验内生增长模型", Y["cr_jones1995q"])
    said("可是 1950 年以来，多数 OECD 经济体", F["j95q_durables"][0])
    has("j95q_criterion", "no large persistent changes", "must be offsetting")
    said("罗默的式 (3) 里，研究的人越多", 3)
    noted("j95_200k", "National Science Foundation")
    v = F["j95_200k"]
    said("美国从事研发的科学家与工程师 1950 年不到 20 万，1987 年将近 100 万", v[1], v[0] / 1e4, v[3], v[2] * 100)
    has("j95_200k", "fivefold increase")
    said("他的式 (7) 如下", 7)
    has("j95_lambda", "0 < λ ≤ 1")
    formula("$\\lambda$ 满足 $0<\\lambda\\le1$")
    noted("j95_phi", "φ > 0")
    formula("$\\phi>0$ 是正的外部回报的情形")
    said("罗默的式 (3) 相当于 $\\lambda=\\phi=1$", 3, 1)
    noted("j95_arbitrary", "of φ = 1")
    formula("Jones 说，$\\phi=1$ 代表一个完全任意的报酬递增程度")
    noted("j95_nobgp", "assume φ = 1", "because L is growing")
    formula("假定 $\\phi=1$，劳动力又在增长")
    said("$\\phi<1$ 时，稳态是他的式 (8)", 1, 8)
    has("nb18_semi", "Jones, 1995a", "Kortum, 1997")
    said("Jones 2019 年回头评罗默对持续增长的回答", Y["cr_jones2019"])
    formula("这就是上面的 $\\phi=1$（本书的对照）")
    said("罗默（1990）最初的教训", F["j19_nonrival"][0])
    has("j19_key", "proportional to the amount of research effort")
    has("j19_opposite", "superficially critical", "the truth is actually the opposite")
    has("j19_people", "a larger number of researchers", "raises everyone's income")
    # ex:endogenous-jones
    g = jones_g()
    sol, _ = jones_path()
    said("取 $\\lambda=1$，$\\phi=0.5$，$n=1\\%$（本书的设定）", J_LAMBDA, J_PHI, 100 * J_N)
    said("$g=0.01/(1-0.5)=0.02$，即每年 2\\%", J_N, 1, J_PHI, g, 100 * g)
    said("知识的增长率当时从 2\\% 跳到 4\\%", 100 * g, 100 * sol(0)[0])
    formula("然后按 $\\dot g_A=g_A[\\lambda n-(1-\\phi)g_A]$ 回落")
    said("与解析解 $g_A=0.02/(1-0.5e^{-0.01t})$ 一致", g, 1, 1 - 2 ** -J_LAMBDA)
    hl = jones_halflife()
    assert math.isclose(sol(hl)[0] - g, (2 ** J_LAMBDA - 1) * g / 2, rel_tol=1e-6)
    said("高出的 2 个百分点 40.5 年后减半，100 年后增长率还有 2.45\\%", 100 * (2 ** J_LAMBDA - 1) * g, hl, 100,
         100 * sol(100)[0])
    limit = 2 ** (J_LAMBDA / (1 - J_PHI))
    said("知识的水平 50 年后是原路径的 1.94 倍，100 年后是 2.66 倍，最终是 4 倍", 50, jones_level(50), 100,
         jones_level(100), limit)
    full, _ = jones_path(phi=1.0, n=0.0, g0=FULL_G0)
    said("若 $\\phi=1$、人口不增长，同样的翻番使增长率从 2\\% 永久地升到 4\\%", 1, 100 * FULL_G0, 100 * full(300)[0])
    say("本书用 SciPy 的 solve\\_ivp 求解")
    # fig:endo_jones
    said("研究人员占人口的比例在第 0 年翻一番以后", 0)
    said("半内生：$\\lambda=1$，$\\phi=0.5$，人口每年增长 1\\%；完全内生：$\\phi=1$，人口不增长，原来的增长率同为 2\\%",
         J_LAMBDA, J_PHI, 100 * J_N, 1, 100 * FULL_G0)
    assert FULL_G0 == g
    # the pitfall
    said("过渡很长，高出的增长 40.5 年才减半，知识的水平最终是原路径的 4 倍", hl, limit)
    said("科学院在 2025 年的科学背景里仍然说", F["pr25_date"][1])
    # the Academy's verdict of 2018, after Jones's test
    said("科学院在 2018 年的判断是", F["pr18_date"][1])
    said("资本份额 $\\alpha$ 看来比以前以为的高得多，但小于 1", F["nb18_alpha"][0])
    has("nb25_toolow", "clearly points to growth being too low")
    has("nb25_cutthroat", "cut-throat competition", "hard to recover R&D through future profits")
    has("nb25_consistent", "spending too much on R&D", "business stealing effect")


def ideas(F, Y, Q):
    said("Bloom、Jones、Van Reenen 与 Webb 2020 年在《美国经济评论》上发表", Y["cr_bloom2020"])
    said("他们说这相当于每年 35\\% 的不变指数增长", F["bl_35"][0])
    said("是 1970 年代初的 18 倍多", F["bl_moore"][1], F["bl_moore"][0])
    said("半导体的研究生产率每年下降 7\\%", F["bl_seven"][0])
    assert F["bl_deflate"][0] == 4                      # 四年
    said("1950 年以来用劳工统计局私人企业部门的多要素生产率", F["bl_tfp"][0])
    b = F["bl_23"]
    said("1930 年代以来研究的投入增加到 23 倍，平均每年增长 4.3\\%", b[0], b[1], b[2])
    said("降为原来的 1/41，平均每年 $-5.1\\%$", 1, b[3], b[4])
    said("Jones（1995）指出的一个著名的问题", F["bl_jones"][0])
    # the book's recomputation
    a, d = ideas_annual(), ideas_decades()
    said("本书按同样的思路重算美国 1950—2019 年", DEC0, DEC1)
    noted("bl_gdp", "footnote 9")
    said("按他们的脚注 9，用名义人均 GDP 平减", 9)
    said("按式 (12) 前后的讨论", F["bl_gdp"][0])
    said("研发支出占 GDP 的比例从 1950 年的 1.0\\% 升到 2019 年的 3.2\\%", DEC0, a.loc[DEC0, "share"], DEC1,
         a.loc[DEC1, "share"])
    e0, e1 = d.loc[1950, "eff"], d.loc[2010, "eff"]
    said("有效研究人员从 1950 年代的 260 万增加到 2010 年代的 947 万", 1950, 100 * e0, 2010, 100 * e1)
    said("这是原来的 3.6 倍，平均每年增长约 2.2\\%", e1 / e0, per_year(e1 / e0))
    t0, t1 = d.loc[1950, "tfp"], d.loc[2010, "tfp"]
    said("全要素生产率的增长却从每年 2.3\\% 降到 0.8\\%", t0, t1)
    p = d.loc[2010, "prod"]
    said("研究生产率因此降为 1950 年代的约 1/11，平均每年下降约 4\\%", 1950, 1, 1 / p, -per_year(p))
    said("Jones 1995 年看到的事实，到 2019 年还在", Y["cr_jones1995"], DEC1)
    # the table, row by row
    for dec, row in d.iterrows():
        cells = f"{dec} 年代 & {row.tfp:.2f} & {row.share:.2f} & {row.eff:.2f} & {row['prod']:.3f} \\\\"
        say(cells)
        said(cells, dec, row.tfp, row.share, row.eff, row["prod"])
    said("研究生产率（1950 年代 = 1）", 1950, 1)
    said("以 1950 年代为 1", 1950, 1)
    src = re.search(r"\\datasource\{(研发为经济分析局.*?)\}\n", tex_text()).group(1)
    codes = re.findall(r"[A-Z]\d{3}RC", src)
    assert sorted(codes) == sorted(c for c in load_snapshot(BEA)[0].columns if c != "date"), codes
    say("美国的研究投入与全要素生产率（1950—2019 年）")
    said("美国的研究投入与全要素生产率（1950—2019 年）", DEC0, DEC1)
    # the third compare box
    said("{罗默（1990）：$\\phi=1$}{Jones（1995）：$\\phi<1$}", Y["cr_romer1990"], 1, Y["cr_jones1995"], 1)
    said("美国 1950 年以来研究投入增加", FIRST)
    formula("分歧在 $\\phi$ 是不是 1；Jones 说，$\\phi=1$ 是一个完全任意的报酬递增程度")


def case(F, Y, Q):
    said("新加坡与香港 · 1969—1989 · 资本的回报降了没有", 1969, 1989)
    has("y2_t8_6970", "1969-70 0.401")
    has("y2_t8_8889", "1988-89 0.128")
    noted("y2_t8_6970", "Singapore 1969-70")
    noted("y2_t8_8889", "Singapore 1979-80 and 1988-89")
    said("1969—1970 年是 0.401，1988—1989 年降到 0.128", 1969, 1970, F["y2_t8_6970"][0], 1988, 1989,
         F["y2_t8_8889"][0])
    has("y2_lowest", "by the mid-1980s", "one of the lowest returns to physical capital")
    said("到 1980 年代中期，新加坡物质资本的回报", F["y2_lowest"][0])
    said("但一直在 20\\% 以上", F["y2_hk_return"][0])
    has("hs_exceed", "by more than 2 percent for Singapore")
    said("新加坡的估计比原始法每年高出 2 个多百分点", F["hs_exceed"][1])


def debate(F, Y, Q):
    said("Jones 2019 年说，长期的人均收入增长与人口增长率成正比", Y["cr_jones2019"])
    said("Kremer（1993）检验了罗默理论的一个关键含义", F["nb18_kremer"][0])
    noted("bl_composition", "late 1990s")
    said("1990 年代末，一些作者在回应总量证据时提出", 1990)
    said("科学院 2018 年说，研究补贴是纠正市场失灵所必需的", F["pr18_date"][1])
    noted("nb25_toolow", "(2019))")
    said("科学院 2025 年说，总量上的证据清楚地表明增长比社会最优低，并引了 Jones 与 Williams（1998、2000）",
         F["pr25_date"][1], *F["nb25_toolow"])


def sources_box(F, Y, Q):
    said("卢卡斯 1988 年的论文与罗默 1986 年的论文", Y["cr_lucas1988"], Y["cr_romer1986"])
    said("罗默（1990）、Jones（2019）的转述", Y["cr_romer1990"], Y["cr_jones2019"])
    pages = [int(re.match(r"p\. S(\d+)", j).group(1)) for j in _own()[_own()["file"].str.startswith("romer1990")]["juan"]]
    said("罗默（1990）据作者网站上的 PDF，引到第 S71—S98 页；式 ($1'$)、(3)、(11)—(14) 与欧拉方程按页面图像录入",
         Y["cr_romer1990"], min(pages), max(pages), 1, 3, 11, 14)
    ahp = [int(re.match(r"p\. (\d+)", j).group(1)) for j in _own()[_own()["file"] == "ah1992_56"]["juan"]]
    said("阿吉翁与霍伊特（1992）只用到第 323、324 页的摘要与引言开头", F["ah_vol"][2], min(ahp), max(ahp))
    assert sorted(set(ahp)) == [323, 324]
    said("模型按科学院 2025 年科学背景的离散时间版本", F["pr25_date"][1])
    said("式 (4)、(9)、(10)、(14) 与脚注 26、29、32 按页面图像读", 4, 9, 10, 14, 26, 29, 32)
    noted("nb25_fn29", "footnote 29")
    noted("nb25_fn32", "footnote 32")
    said("Jones 1995 年的两篇论文据扫描本", Y["cr_jones1995"])
    said("从 1930 年代算起", F["bl_23"][0])
    said("后一种做法是他们脚注 9 里的一项稳健性检验", 9)
    said("全要素生产率用 Fernald 的序列，从 1950 年算起", FIRST)


def legacy(F, Y, Q):
    said("2025 年的奖一半给了莫基尔", F["pr25_date"][1])
    said("这个词是库兹涅茨（1965）最先用的", F["nb25_useful"][0])
    said("莫基尔（2002）认为有用的知识建立在两类知识上", F["nb25_twokinds"][0])
    has("nb25_propositional", "natural phenomena and regularities of the physical world", "propositional knowledge")
    has("nb25_prescriptive", "how things work in practice", "prescriptive knowledge")
    assert F["nb25_twokinds"][1] == 2
    said("科学院说，2000 年代以来，OECD 国家的生产率增长明显放慢", F["nb25_slow"][0])
    a = ideas_annual()
    recent = a.loc[2020:LAST, "tfp"].mean()
    assert recent < ideas_decades().loc[1950, "tfp"]
    said("美国 2020—2025 年全要素生产率的增长平均每年 1.1\\%，仍低于 1950 年代", 2020, LAST, recent, 1950)
    assert a.loc[2021, "tfp"] > 0 > a.loc[2022, "tfp"]
    said("这几年起伏很大，2021 年是 4.1\\%，2022 年是 $-1.0\\%$", 2021, a.loc[2021, "tfp"], 2022, -a.loc[2022, "tfp"])


def takeaways(F, Y, Q):
    said("罗默（1990）把技术看作非竞争", Y["cr_romer1990"])
    formula("均衡增长率是 $g=(\\xi H-\\Lambda\\rho)/(\\sigma\\Lambda+1)$")
    said("阿吉翁与霍伊特（1992）的创新换掉旧的产品", F["ah_vol"][2])
    v = F["j95_200k"]
    assert v[2] * 1e6 / v[0] == 5
    said("Jones（1995）指出，美国的研究人员 1950—1987 年增加到约五倍", Y["cr_jones1995"], v[1], v[3])
    formula("他的半内生模型里 $g=\\lambda n/(1-\\phi)$")
    d = ideas_decades()
    said("美国的有效研究人员 1950 年代到 2010 年代增加到 3.6 倍，全要素生产率的增长从 2.3\\% 降到 0.8\\%，研究生产率降为约 1/11",
         1950, 2010, d.loc[2010, "eff"] / d.loc[1950, "eff"], d.loc[1950, "tfp"], d.loc[2010, "tfp"], 1,
         1 / d.loc[2010, "prod"])


def selfcheck(F, Y, Q):
    g0, g1 = ak_growth(AK_S0, SELF_A, SELF_DELTA), ak_growth(AK_S1, SELF_A, SELF_DELTA)
    said("AK 模型里 $A=0.4$，$\\delta=0.06$。投资率从 20\\% 提高到 25\\%", SELF_A, SELF_DELTA, 100 * AK_S0,
         100 * AK_S1)
    said("$\\lambda=1$，$\\phi=0.6$，人口每年增长 1\\%", J_LAMBDA, SELF_PHI, 100 * J_N)
    said("$0.2\\times0.4-0.06=0.02$，$0.25\\times0.4-0.06=0.04$，增长率从 2\\% 永久升到 4\\%", AK_S0, SELF_A,
         SELF_DELTA, g0, AK_S1, SELF_A, SELF_DELTA, g1, 100 * g0, 100 * g1)
    formula("不会，$g=(\\xi H-\\Lambda\\rho)/(\\sigma\\Lambda+1)$ 里分子减去了 $\\Lambda\\rho$")
    said("均衡要求 $\\xi H>\\Lambda\\rho\\approx0.033$，计划者要求 $\\xi H>\\Theta\\rho=0.01$", Lam() * R_RHO,
         Theta() * R_RHO)
    gs = jones_g(phi=SELF_PHI)
    said("$0.01/(1-0.6)=0.025$，即每年 2.5\\%", J_N, 1, SELF_PHI, gs, 100 * gs)
    assert jones_g(n=0.0, phi=SELF_PHI) == 0


def ending(F, Y, Q):
    assert tex_text().rstrip().endswith("换的时候有人失业，也有岗位空着（本书的解读）。" + NEXT)
    assert "\\guidequestion{" + NEXT in (ROOT / "zh" / "ch57_labor.tex").read_text(encoding="utf-8")   # its first question


def figures_data() -> None:
    """What the figures and their captions assert of their data."""
    a, d = ideas_annual(), ideas_decades()
    assert len(a) == LAST - FIRST + 1 and a.notna().all().all() and (a["eff"] > 0).all()
    assert d["prod"].iloc[0] == 1 and d["prod"].min() < 0.1
    rc = romer_curve()
    assert (rc["sp"] >= rc["g"]).all() and rc["g"].iloc[0] == 0 and rc["sp"].iloc[-1] > 0
    assert rc["xiH"].max() >= 2 * R_XIH
    sol, _ = jones_path()
    assert sol(0)[0] > sol(300)[0] > jones_g()
    print(f"ok the data of the figures: {len(a)} years of research and TFP, {len(d)} decades, Romer's two curves, "
          f"Jones's two paths")


# ---------------------------------------------------------------------------------------------------
# 5. The book
# the life dates other chapters give (checked there against their records): words, chapter
OTHER_LIVES = [("Robert E. Lucas Jr.，1937—2023", "ch48_ratex"),
               ("Robert M. Solow，1924—2023", "ch40_solow")]
# what other chapters tell: (words of this chapter, chapter where it is told, words there)
EVENTS = [("泰勒把 2\\% 的均衡实际利率与 2.2\\% 的趋势增长相比", "ch55_consensus",
           "泰勒把 2\\% 的均衡实际利率与 2.2\\% 的趋势增长相比"),
          ("货币政策稳得住通胀与缺口，趋势本身却不由它决定", "ch55_consensus", "货币政策能稳住通胀与缺口，趋势本身却不由它决定"),
          ("\\chref{ch:solow}里索洛（Robert M. Solow，1924—2023）的模型把储蓄率当作给定", "ch40_solow", "把储蓄率当作给定"),
          ("储蓄率决定稳态的人均产出有多高，决定不了它长期增长得多快", "ch40_solow",
           "储蓄率决定稳态的人均产出有多高，决定不了它长期增长得多快"),
          ("\\chref{ch:rbc}也把技术当作外来的冲击", "ch53_rbc", "模型把技术进步当作外生"),
          ("\\chref{ch:solow}讲过，参数相同时模型预测穷国增长得快，这叫绝对收敛", "ch40_solow", "模型预测穷国增长得快，这叫绝对收敛"),
          ("\\chref{ch:ratex}讲过卢卡斯的理性预期", "ch48_ratex", "\\chapter{理性预期与卢卡斯批判}"),
          ("\\chref{ch:eastasia}争过东亚的高速增长靠的是出口还是投资", "ch42_eastasia", "\\subsubsection{出口还是投资}"),
          ("\\chref{ch:solow}讲过哈罗德与多马的处方：储蓄率翻一番，增长率也翻一番", "ch40_solow",
           "哈罗德—多马的处方：储蓄率翻一番，增长率也翻一番"),
          ("在\\chref{ch:solow}的索洛模型里，同样提高储蓄率只在一段时间里增长得更快", "ch40_solow", "只在一段时间里增长得更快"),
          ("资本份额得在 0.8 左右", "ch40_solow", "资本份额得在 0.8 左右"),
          ("它就是\\chref{ch:consumption}的欧拉方程在连续时间里的样子", "ch39_consumption", "这就是\\textbf{欧拉方程}"),
          ("\\chref{ch:eastasia}比较过的两座城市正好是一个检验", "ch42_eastasia", "他在 1992 年就比较过两座城市"),
          ("\\chref{ch:divergence}讲过莫基尔对工业革命的解释，并说内生增长理论问的正是他的问题：知识怎样积累",
           "ch21_divergence", "内生增长理论问的正是 Mokyr 的问题，知识怎样积累"),
          ("增长放慢与低利率的关系是\\chref{ch:stagnation}的题目", "ch70_stagnation", "\\label{ch:stagnation}"),
          ("\\chref{ch:development}的结尾留下一个问题，技术与制度怎样进入增长理论", "ch41_development", "技术与制度怎样进入增长理论"),
          ("人口增长放慢、人工智能会不会改变增长率，是\\chref{ch:demography}的题目", "ch40_solow",
           "人口增长放慢、人工智能会不会改变$g$，是\\chref{ch:demography}的题目"),
          (NEXT, "ch57_labor", "\\guidequestion{" + NEXT)]
# the chapters this one names, and where their labels are
LATER = {"ch:consensus": "ch55_consensus", "ch:solow": "ch40_solow", "ch:rbc": "ch53_rbc", "ch:ratex": "ch48_ratex",
         "ch:eastasia": "ch42_eastasia", "ch:consumption": "ch39_consumption", "ch:divergence": "ch21_divergence",
         "ch:stagnation": "ch70_stagnation", "ch:development": "ch41_development", "ch:demography": "ch79_demography"}
# the chapters that point here
POINTERS = ("ch21_divergence", "ch40_solow", "ch41_development", "ch42_eastasia", "ch53_rbc", "ch79_demography")


def book(F, Q):
    """Life dates and what other chapters tell."""
    t = tex_text()
    for words, ch in OTHER_LIVES:
        assert words in t and words in chapter(ch), (words, ch)
    for here, ch, there_ in EVENTS:
        assert here in t, here
        assert there_ in chapter(ch) or there_ in (ROOT / "zh" / f"{ch}.tex").read_text(encoding="utf-8"), (ch, there_)
    COVERED.append(EVENTS[0][0])                       # Taylor's numbers are checked by checks/check_ch55.py
    named = set(re.findall(r"\\chref\{(ch:[^}]+)\}", t)) | set(re.findall(r"\\nameref\{(ch:[^}]+)\}", t))
    assert named == set(LATER), sorted(named ^ set(LATER))
    for label, ch in LATER.items():
        assert f"\\label{{{label}}}" in (ROOT / "zh" / f"{ch}.tex").read_text(encoding="utf-8"), (label, ch)
    for ch in POINTERS:
        assert re.search(r"\\(?:chref|ref|nameref)\{ch:endogenous\}", chapter(ch)), ch
    assert chapter("ch55_consensus").rstrip().endswith(GUIDE)                  # Chapter 55 ends with this question
    # the people of this chapter: each named once with the dates of the records, before any other mention
    body = t[t.index("\\end{chapterguide}"):]
    for name, words in (("罗默", "罗默（Paul M. Romer，1955 年生）"), ("阿吉翁", "阿吉翁（Philippe Aghion，1956 年生）"),
                        ("霍伊特", "霍伊特（Peter Howitt，1946 年生）"), ("索洛", "索洛（Robert M. Solow，1924—2023）"),
                        ("卢卡斯", "卢卡斯（Robert E. Lucas Jr.，1937—2023）")):
        assert body.count(words) == 1, name
        assert body.index(name) == body.index(words), name
    print(f"ok {len(OTHER_LIVES)} persons of other chapters, {len(EVENTS)} statements of other chapters, "
          f"{len(LATER)} other chapters named, {len(POINTERS)} chapters point here")


# the bibliography item of each document of the snapshot
ITEM_OF = {"romer1990_56": "promer1990", "romer1990img_56": "promer1990", "cr_romer1990_56": "promer1990",
           "cr_romer1986_56": "romer1986", "cr_lucas1988_56": "lucas1988", "ah1992_56": "ah1992",
           "cr_ah1992_56": "ah1992", "jones1995_56": "jones1995", "cr_jones1995_56": "jones1995",
           "jones1995q_56": "jones1995q", "cr_jones1995q_56": "jones1995q", "jones2019_56": "jones2019",
           "jones2019img_56": "jones2019", "cr_jones2019_56": "jones2019", "bloom2020_56": "bloom2020",
           "cr_bloom2020_56": "bloom2020", "nb18_56": "nobel2018adv", "nb25_56": "nobel2025adv",
           "nb25img_56": "nobel2025adv", "pr18_56": "nobel2018", "pr25_56": "nobel2025", "aghlec_56": "aghion2025",
           "aghlecimg_56": "aghion2025", "cr_scipy_56": "scipy", "loc_romer56": "loc56", "loc_aghion56": "loc56",
           "loc_howitt56": "loc56"}
OWN = {"promer1990", "romer1986", "lucas1988", "ah1992", "jones1995", "jones1995q", "jones2019", "bloom2020",
       "nobel2018adv", "nobel2025adv", "nobel2018", "nobel2025", "aghion2025", "scipy", "loc56"}
# the works of other chapters' blocks this chapter cites
OTHERS = {"bea53", "fernald2014", "loc48", "bsm1990", "solow1987", "young1992", "hsieh2002"}
# the documents whose pages a bibliography item lists, with their twins
PAGED = {"promer1990": ("romer1990_56", "romer1990img_56"), "nobel2018adv": ("nb18_56",),
         "nobel2025adv": ("nb25_56", "nb25img_56"), "ah1992": ("ah1992_56",), "jones1995": ("jones1995_56",),
         "jones1995q": ("jones1995q_56",), "jones2019": ("jones2019_56", "jones2019img_56"),
         "bloom2020": ("bloom2020_56",)}


def runs(ps, prefix: str = "") -> str:
    """'2、7、8、25、26' from page numbers: ranges joined by '—', two neighbours by '、'."""
    keys = sorted(set(ps))
    out, rs = [], []
    for p in keys:
        if rs and p == rs[-1][1] + 1:
            rs[-1][1] = p
        else:
            rs.append([p, p])
    for a, b in rs:
        out.append(f"{prefix}{a}" if a == b else f"{prefix}{a}{'、' if b == a + 1 else '—'}{prefix}{b}")
    return "、".join(out)


def printed(*srcs: str, prefix: str = "") -> str:
    """The printed pages of the rows of the sources (their juan columns begin 'p. N' or 'p. SN')."""
    ps = []
    for r in _own().itertuples():
        if r.file in srcs:
            m_ = re.match(r"p\. S?(\d+)\b", r.juan)
            if m_:
                ps.append(int(m_.group(1)))
    return runs(ps, prefix)


def pdf(*srcs: str) -> str:
    """The PDF pages of the rows of the sources."""
    ps = []
    for r in _own().itertuples():
        if r.file in srcs:
            ps += [int(a) for a in re.findall(r"PDF p\. (\d+)", r.juan)]
    return runs(ps)


def block() -> tuple[str, dict[str, str], dict[str, str]]:
    """The bibliography block of Chapter 56, its items and all items of the bibliography."""
    bib = (ROOT / "references_zh.tex").read_text(encoding="utf-8")
    start = bib.index("% ---- 第 56 章")
    following = re.search(r"^% ---- 第 \d+ 章", bib[start + 1:], re.MULTILINE)
    end = start + 1 + following.start() if following else bib.index("\\end{thebibliography}")
    text = bib[start:end]
    assert bib.index("% ---- 第 55 章") < start
    items = {m_.group(1): m_.group(2) for m_ in re.finditer(r"\\bibitem\{([^}]+)\}(.*)", text)}
    allitems = {m_.group(1): m_.group(2) for m_ in re.finditer(r"\\bibitem\{([^}]+)\}(.*)", bib)}
    return text, items, allitems


def unescape(s: str) -> str:
    return re.sub(r"\\([$%&_#~])", r"\1", re.sub(r"\\url\{([^}]*)\}", r"\1", s)).replace("--", "-")


def witnesses(F, Q):
    """The licences and the bibliography block of the chapter."""
    m = meta()
    lic = m["license"]
    for words in ("no figure, chart or table of any source is reproduced", "nothing is reprinted",
                  "bibliographic metadata", "no row quotes them", "row nbc_quote of credibility_facts",
                  "Other Posted Material"):
        assert words in lic, words
    assert "@" not in str(m)
    for name, rid in ((BEA, "bea_pd"), (TFP, "sff_policy")):
        mm = load_snapshot(name)[1]
        assert f"row {rid} of rbc_facts" in mm["license"], (name, rid)
        assert "@" not in str(mm)
    has("bea_pd", "public domain")
    has("sff_policy", "appropriately credited")
    has("nbc_quote", "quote and re-publish excerpts", "scientific background")
    text, items, allitems = block()
    assert FETCH in text
    for n in ("endogenous\\_facts", "endogenous\\_bea", "endogenous\\_tfp"):
        assert n in text, n
    assert f"共 {len(items)} 条" in text
    assert set(items) == OWN, sorted(set(items) ^ OWN)
    # every document is named by its URL and SHA-256
    for key, s in m["sources"].items():
        body = allitems[ITEM_OF[key]]
        assert unescape(s["url"]) in unescape(body), key
        assert s["sha256"] in body, key
    assert {ITEM_OF[k] for k in m["sources"]} == OWN
    for name, item in ((BEA, "bea53"), (TFP, "fernald2014")):
        for key, s in load_snapshot(name)[1]["documents"].items():
            body = allitems[item]
            assert unescape(s["url"]) in unescape(body) and s["sha256"] in body, key
    # the pages of each work, as the snapshot's rows have them
    for item, srcs in PAGED.items():
        off = OFFSETS[srcs[0]]
        sign = "+" if off > 0 else "−"
        pre = "S" if item == "promer1990" else ""
        tail = "，前加 S" if pre else ""
        want = f"第 {printed(*srcs, prefix=pre)} 页（PDF 第 {pdf(*srcs)} 页；印刷页码 = PDF 页码 {sign} {abs(off)}{tail}）"
        assert want in items[item], (item, want)
    assert f"PDF 第 {pdf(*BY_PDF_PAGE)} 页" in items["aghion2025"]
    assert "第 56 章另用" in allitems["bea53"] and all(c in allitems["bea53"] for c in ("Y006RC", "Y057RC", "A191RC",
                                                                                       "B230RC"))
    assert "1950 年第一季度至 2025 年第四季度" in allitems["bea53"] and "endogenous\\_bea.csv" in allitems["bea53"]
    assert "第 56 章另用" in allitems["fernald2014"] and "dtfp" in allitems["fernald2014"]
    assert "1950—2025 年" in allitems["fernald2014"] and "endogenous\\_tfp.csv" in allitems["fernald2014"]
    # the published data of the articles, from their Crossref records
    for rid, key, form in (("cr_romer1990", "promer1990", "{2:.0f}(5, Part 2): S{0:.0f}--S{1:.0f}"),
                           ("cr_romer1986", "romer1986", "{2:.0f}(5): {0:.0f}--{1:.0f}"),
                           ("cr_lucas1988", "lucas1988", "{2:.0f}(1): {0:.0f}--{1:.0f}"),
                           ("cr_jones1995", "jones1995", "{2:.0f}(4): {0:.0f}--{1:.0f}"),
                           ("cr_jones1995q", "jones1995q", "{2:.0f}(2): {0:.0f}--{1:.0f}"),
                           ("cr_jones2019", "jones2019", "{2:.0f}(3): {0:.0f}--{1:.0f}"),
                           ("cr_scipy", "scipy", "{2:.0f}(3): {0:.0f}--{1:.0f}"),
                           ("cr_bloom2020", "bloom2020", "{2:.0f}(4): {0:.0f}--{1:.0f}")):
        assert form.format(*F[rid]) in items[key], (rid, key)
        title = re.search(r"Crossref (.*) 10\.\d+ \d+$", quotes()[rid]).group(1)
        assert title.lower() in unescape(items[key]).lower(), (rid, title)
    assert f"{F['cr_ah1992'][1]:.0f}(2): {F['cr_ah1992'][0]:.0f}--" in items["ah1992"]
    assert "A Model of Growth Through Creative Destruction" in items["ah1992"]
    v = F["ah_vol"]
    assert f"{v[0]:.0f}(2): {v[3]:.0f}--{v[4]:.0f}" in items["ah1992"]
    for key in ("loc_romer56", "loc_aghion56", "loc_howitt56"):
        n = re.search(r"(n\d+)\.madsrdf", m["sources"][key]["url"]).group(1)
        assert n in items["loc56"], key
    assert "Romer, Paul Michael, 1955-" in unescape(items["loc56"]) and "1955-11-06" in items["loc56"]
    assert "b. Aug. 17, 1956" in items["loc56"] and "Howitt, Peter, 1946-" in unescape(items["loc56"])
    for key, words in (("nb18_56", "Economic Growth, Technological Change, and Climate Change"),
                       ("aghlec_56", "The Economics of Creative Destruction")):
        assert words in version(key) and words in items[ITEM_OF[key]], key
    assert "Sustained Economic Growth through Technological Progress" in items["nobel2025adv"]
    assert "nobel1995" in allitems
    # the library
    assert dist_version("scipy") == "1.18.1" and "SciPy 1.18.1" in items["scipy"] and "solve\\_ivp" in items["scipy"]
    cited = {k.strip() for c in re.findall(r"\\cite\{([^}]+)\}", tex_text()) for k in c.split(",")}
    assert cited <= set(allitems), sorted(cited - set(allitems))
    own = set(items)
    others = cited - own
    assert others == OTHERS, sorted(others ^ OTHERS)
    assert own <= cited, sorted(own - cited)
    assert "Lucas, Robert E., Jr." in allitems["loc48"] and "Solow, Robert M." in allitems["loc48"]
    print(f"ok {len(cited)} works cited, {len(items)} in the bibliography block of Chapter 56")


MARKERS = {"本书的解读": 15, "本书的计算": 31, "本书的推导": 21, "本书的概括": 10, "本书的设定": 5, "本书的对照": 9}


def counts() -> None:
    """The editor's limits: “不能” at most about ten; the forbidden words; the two debates left open; the boxes."""
    t = tex_text()
    main_ = re.sub(r"\\begin\{deeper\}\[史料说明\].*?\\end\{deeper\}", "", t, flags=re.DOTALL)
    n = t.count("不能")
    print(f"ok “不能” {n} times")
    assert n <= 10, n
    for words in ("没能取得", "没有取得", "没有读到", "没有读", "无法访问"):
        assert words not in main_, words                                      # only in the 史料说明
    narrative = re.sub(r"“[^”]*”", "", t)
    for bad in ("这一节回答", "不是因为", "详见", "\\textsc", "\\underline", "\\clearpage", "值得注意", "如前所述"):
        assert bad not in narrative, bad
    assert not re.search(r"(?<![意看])见\\(?:chref|secref|figref|tabref|exref|eqref)", t)
    # documents are not the subjects of sentences: the author is named
    for bad in ("报告说", "演讲说", "演说说", "论文说", "书里说", "表说", "网页说", "备忘录说", "新闻稿也说", "记录说",
                "讲话说", "摘要说", "讲稿说", "综述说", "背景说", "文档说", "工作簿说", "脚注说", "手册说", "声明说", "信说",
                "评述说", "幻灯片说"):
        assert bad not in main_, bad
    # at most one source frame (按……的说法、转述……) in a sentence
    frame = re.compile(r"按[^，。；“”]{0,40}?的(?:说法|转述|解释|估计|叙述|描述|判断|概括|统计|数|记录|计算|整理|表|指数|数据库|定义|分类|综述)")
    for s in re.split(r"(?<=[。？！])|\n", re.sub(r"“[^”]*”", "“”", main_)):
        assert len(frame.findall(s)) <= 1, s
    # the two debates are left open
    part = main_[main_.index("\\section{争论}"):main_.index("\\section{今天还剩什么}")]
    debates = re.split(r"\\textbf\{[^}]*？\}", part)[1:]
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
        assert s.count("；") <= 1, s
    # the boxes the editor asks for
    assert t.count("\\begin{compare}") == 3 and t.count("\\begin{case}") == 1 and t.count("\\begin{pitfall}") == 1
    assert t.count("\\begin{deeper}[史料说明]") == 1 and t.count("\\begin{deeper}") == 2
    assert t.count("\\begin{keyeq}") == 4 and t.count("\\begin{equation}") == 0 and t.count("\\begin{align}") == 0
    assert t.count("\\begin{example}") == 3 and t.count("\\fig{") == 3 and t.count("\\begin{table}") == 1
    # the symbols of Appendix B: the star is r*'s; here only Romer's g* in the sentence that renames it
    stars = re.findall(r"([a-z\\]+)\^\{\*\}", t)
    assert stars == ["g"], stars
    assert "本书把他的 $g^{*}$ 记作 $g^{SP}$" in t
    # the case box is outside the United States and the United Kingdom
    assert "新加坡与香港" in t[t.index("\\begin{case}"):t.index("\\end{case}")]


def main() -> None:
    df = _rows()
    F, Y, Q = facts(), years(), quotes()
    check_readings(_own())
    check_text(df)
    for part in (guide, opening, world, ak, romer, creative, test, ideas, case, debate, sources_box, legacy, takeaways,
                 selfcheck, ending):
        part(F, Y, Q)
    models()
    compare_cells()
    arithmetic()
    figures_data()
    book(F, Q)
    witnesses(F, Q)
    counts()
    coverage()
    anchors(str(TEX), set(df["id"]), script=Path(__file__))


if __name__ == "__main__":
    main()
