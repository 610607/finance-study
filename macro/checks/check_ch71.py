"""Chapter 71 (异质性与不平等): every number and every quotation in zh/ch71_heterogeneity.tex.

    python3 checks/check_ch71.py

Inputs:
  heterogeneity_facts           quotations of the chapter's sources with their page: Kuznets's presidential address
                                (29 December 1954, AER March 1955; a scan checked against its OCR text); Piketty (AER
                                Papers and Proceedings and JEP, 2015); Acemoglu and Robinson (JEP 2015); Rognlie (BPEA
                                2015); Kaplan, Moll and Violante (AER 2018); Kaplan and Violante (JEP 2018); Kaplan,
                                Violante and Weidner (BPEA 2014); Debortoli and Gali (UPF working paper 1882, 2024);
                                Auclert (December 2018); Piketty, Yang and Zucman (WIL working paper 2017/6); Bernanke's
                                blog post of 1 June 2015; Piketty's authority record and two Crossref records.
                                data/fetch/verify_web_quotes.py checks the quotations; data/fetch/heterogeneity71.py
                                fetches the documents and checks each quotation of a PDF on its page
  heterogeneity_top10           the share of the top decile in total income, decennial averages 1900-2010, of the
                                United States, the United Kingdom, Germany, France and Europe without Sweden (table S9.4
                                of the workbook of Chapter 9 of Piketty's Capital in the Twenty-First Century)
  sequence-jacobian 1.0.0       the one-asset HANK model shipped with the package (sequence_jacobian.examples.hank),
                                solved here: the book's example
  REUSED                        the records of Kuznets (Chapter 39) and Bernanke (Chapter 28), checked by the scripts of
                                their chapters
  zh/...                        the statements of other chapters that this chapter repeats (EVENTS, told()); the
                                chapters that point here (POINTERS)

This script

1. reads the numbers of every row of heterogeneity_facts from its quotation by the rules of READINGS (or every
   figure, ALL) and compares them with the value column;
2. finds every “…” of the text among the renderings of TRANSLATIONS;
3. checks each number of the text with said(): the phrase is in the text and each number is the value of a row, a
   number another chapter prints, a result of the book's examples or a value of the workbook; every Arabic number of
   the text must lie in a phrase said() read (coverage()); every chain a = b of plain arithmetic in the text's math
   holds (arithmetic());
4. checks the three examples (the TANK shares of Kaplan, Moll and Violante's eq. (8); the decomposition of a cut of
   the neutral rate in sequence-jacobian's one-asset HANK model, solved here; Piketty's golden rule and beta = s/g),
   the data of the figures (figsrc/fig_ch71.py imports them from here), the life dates, what other chapters tell, the
   licences and the bibliography block;
5. lists the rows no "% 据:" anchor of the text names (common.anchors).

Set CH71_TEX to a scratch copy of the chapter to run the checks on it (mutation tests).
"""
from __future__ import annotations
import ast
import importlib.metadata as md
import math
import os
import re
import unicodedata
import warnings
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from common import ROOT, anchors, load_snapshot, quoted

TEX = Path(os.environ.get("CH71_TEX", ROOT / "zh" / "ch71_heterogeneity.tex"))   # a scratch copy for mutation tests
GUIDE = "为什么“谁拿到钱”会决定政策的效果？"                                     # Chapter 70's last words
NEXT = "一个经济怎样同时管住汇率、资本流动和利率？"                              # Chapter 72's guide question
FETCH = "data/fetch/heterogeneity71.py"
SNAP = "heterogeneity_facts"
TOP10 = "heterogeneity_top10"
# the rows of other snapshots this chapter relies on, with the script that fetches each snapshot
REUSED = {"consumption_facts": ("data/fetch/consumption39.py", ("loc_kuznets",)),
          "depressionus_facts": ("data/fetch/depressionus28.py", ("loc_bernanke",))}


# ---------------------------------------------------------------------------------------------------
# Loaders
@lru_cache(maxsize=None)
def _own() -> pd.DataFrame:
    df, m = load_snapshot(SNAP, dtype=str, keep_default_na=False)
    assert 71 in m["used_in"] and m["fetch"] == FETCH
    assert df["id"].is_unique
    return df


@lru_cache(maxsize=None)
def _rows() -> pd.DataFrame:
    """The rows of heterogeneity_facts and the rows of other snapshots that the chapter relies on."""
    parts = [_own().assign(snapshot=SNAP)]
    for name, (fetch, ids) in REUSED.items():
        df, m = load_snapshot(name, dtype=str, keep_default_na=False)
        assert 71 in m["used_in"] and m["fetch"].startswith(fetch), name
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


def has(rid: str, *words: str) -> None:
    """Each of the words is in the quotation of row rid."""
    for w in words:
        assert w in quotes()[rid], (rid, w)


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
# The data: Piketty's table S9.4
@lru_cache(maxsize=None)
def top10() -> pd.DataFrame:
    """The share of the top decile (fraction), decennial averages, indexed by the year the workbook prints."""
    df, m = load_snapshot(TOP10)
    assert 71 in m["used_in"] and m["fetch"] == FETCH and m["citation"] == "piketty2014data"
    assert "Table S9.4. Share of the top income in the total income: Europe and the USA 1900-2010" in m["source"]
    assert "does not say which years each decennial average covers" in m["notes"]
    assert ("Top income shares series based upon WTID series; missing values interpolated using moving averages"
            in m["notes"])
    df = df.set_index("year")
    assert list(df.index) == list(range(1900, 2011, 10)) and list(df.columns) == ["us", "uk", "de", "fr", "europe"]
    assert ((df > 0.25) & (df < 0.5)).all().all()
    return df


def top(c: str, y: int) -> float:
    """The share in per cent."""
    return 100 * float(top10().loc[y, c])


def check_data() -> None:
    d = top10()
    # “1970 年以后又升了” (the United States and the United Kingdom): 1970 is their lowest decade after 1930 and the
    # share rises every decade to 2010
    for c in ("us", "uk"):
        s = d[c]
        assert s.loc[1940:].idxmin() == 1970 and (s.loc[1970:].diff().dropna() > 0).all(), c
    # “20 世纪中期缩小，后来又扩大，美国最明显”: every column is lower in 1950 than in 1910 and rises from its
    # lowest decade after 1940 to 2010, the United States the most
    rise = {c: d[c].loc[2010] - d[c].loc[1940:].min() for c in d.columns}
    assert all(d[c].loc[1950] < d[c].loc[1910] for c in d.columns) and all(v > 0 for v in rise.values())
    assert max(rise, key=rise.get) == "us"
    # Piketty's summary (row pa_fig1): Europe above the United States around 1900-1910, the reverse around 2000-2010
    assert all(d.loc[y, "europe"] > d.loc[y, "us"] for y in (1900, 1910))
    assert all(d.loc[y, "us"] > d.loc[y, "europe"] + 0.09 for y in (2000, 2010))
    print(f"ok table S9.4: {len(d)} decades; the US {top('us', 1970):.1f}% in 1970, {top('us', 2010):.1f}% in 2010")


# ---------------------------------------------------------------------------------------------------
# 1. Readings of the quotations
SMALL = {"zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
         "ten": 10, "sixty": 60}
FRAC = {"½": 0.5, "¼": 0.25, "¾": 0.75}


def cardinal(s: str) -> float:
    """An English cardinal: 'four', 'thirty-one', 'one hundred'."""
    n = 0
    for w in s.lower().replace("-", " ").split():
        n = (n or 1) * 100 if w == "hundred" else n + SMALL[w]
    return float(n)


def figure(s: str) -> float:
    """'1,295,000', '.93', '-0.4', '−0.75' and full-width digits."""
    return float(unicodedata.normalize("NFKC", s).replace(",", "").replace("−", "-"))


def frac(s: str) -> float:
    """'13½' as printed in Kuznets (1955)."""
    return float(s[:-1] or 0) + FRAC[s[-1]]


HOW = {"num": figure, "card": cardinal, "frac": frac}
FIGURES = re.compile(r"((?<![\w)%.,])[-−])?(\d[\d,]*(?:\.\d+)?|\.\d+)")
# id -> [(phrase, how)], in order. A phrase 'context|word' is searched from the end of the previous match and read from
# `word`. The rows that neither READINGS nor ALL names read nothing.
READINGS: dict[str, list[tuple[str, str]]] = {
    'kz_address': [('December |29', 'num'), (', |1954', 'num')],
    'kz_journal': [('MARCH, |1955', 'num')],
    'kz_us_low': [('from |13½', 'frac'), ('in |1929', 'num'), ('to |18', 'num'), ('of |1944', 'num'), (', |1946', 'num'),
                  (', |1947', 'num'), ('and |1950', 'num')],
    'kz_signif': [('of |two', 'card'), ('or |three', 'card')],
    'kz_puzzle': [('least |two', 'card')],
    'kz_twothirds': [('top |5', 'num')],
    'pa_book': [('Piketty |2014', 'num')],
    'pa_us8010': [('the |1980', 'num'), ('-|2010', 'num')],
    'pa_pareto': [('g = |2', 'num'), ('g = |3', 'num'), ('b = |2.28', 'num'), ('b = |3.25', 'num')],
    'pa_top1': [('top |1', 'num'), ('around |50', 'num'), ('-|60', 'num')],
    'pa_literally': [('top |1', 'num'), ('around |20', 'num'), ('-|30', 'num')],
    'pa_unusual': [('the |1914', 'num'), ('-|1945', 'num')],
    'pa_fig3': [('about |6', 'num'), ('-|7', 'num'), ('to |2', 'num'), ('-|3', 'num'), ('in |1950', 'num'),
                ('-|1960', 'num'), ('to |5', 'num'), ('-|6', 'num'), ('in |2000', 'num'), ('- |2010', 'num')],
    'pj_tradition': [('Kuznets (|1953', 'num'), ('Harrison (|1978', 'num')],
    'pj_wrong': [('Saez |2014', 'num')],
    'pj_regressions': [('for |two', 'card')],
    'pj_lags': [('over |30', 'num'), ('or |50', 'num')],
    'pj_90': [('top |10', 'num'), ('about |90', 'num'), ('top |1', 'num'), ('around |60', 'num'), ('-|70', 'num'),
              ('the |19', 'num')],
    'ar_journal': [('Volume |29', 'num'), ('Winter |2015', 'num'), ('Pages |3', 'num'), ('-|28', 'num')],
    'ar_notcorrelated': [('richest |1', 'num'), ('top |1', 'num')],
    'ar_27': [('columns |1', 'num'), ('-|3', 'num'), ('have |27', 'num')],
    'ar_sig10': [('at |10', 'num')],
    'ar_panels': [('use |10', 'num'), ('and |20', 'num')],
    'ro_housing': [('since |1948', 'num')],
    'kmv_mpc25': [('around |25', 'num'), ('Souleles |2006', 'num'), ('al. |2013', 'num')],
    'kmv_twoassets': [('in |two', 'card')],
    'kmv_onequarter': [('Weidner |2014', 'num')],
    'kmv_95': [('over |95', 'num')],
    'kmv_eta': [('η = |0.5', 'num'), ('= |0.61', 'num'), ('= |99', 'num')],
    'kmv_above90': [('above |90', 'num')],
    'kmv_campbell': [('Mankiw (|1989', 'num')],
    'kmv_03': [('is |0.3', 'num'), ('Weidner |2014', 'num'), ('roughly |0.7', 'num')],
    'kmv_80': [('for |80', 'num')],
    'kmv_half': [('total (|60', 'num'), ('to |80', 'num'), ('other |two', 'card')],
    'kv_tank': [('Mankiw (|1989', 'num')],
    'kvw_25to40': [('between |25', 'num'), ('and |40', 'num')],
    'kvw_period': [('period |1989', 'num'), ('-|2010', 'num')],
    'dg_wp': [('No. |1882', 'num')],
    'dg_two': [('of |two', 'card')],
    'dg_campbell': [('Mankiw (|1989', 'num')],
    'au_amplify': [('all |three', 'card')],
    'au_tobin': [('Tobin (|1982', 'num')],
    'au_fisher': [('Fisher (|1933', 'num')],
    'pyz_wp': [('n°|2017', 'num'), ('/|6', 'num')],
    'bc_date': [('June |1', 'num'), (', |2015', 'num')],
    'bc_home': [('than |sixty', 'card')],
    'bc_sp': [('the |2001', 'num'), ('(|2001', 'num'), (':q|4', 'num'), ('(|2007', 'num'), (':q|4', 'num'),
              ('about |1.2', 'num'), ('of |2007', 'num'), ('about |2123', 'num'), ('was |2063', 'num')],
    'loc_piketty': [('|1971', 'num')],
    'loc_piketty_head': [('Thomas, |1971', 'num')],
    'xr_pyz': [('China, |1978', 'num'), ('–|2015', 'num')],
    # the records of other snapshots
    'loc_kuznets': [('Simon, |1901', 'num'), ('-|1985', 'num')],
    'loc_bernanke': [('-|53', 'num')],
}
# the rows that read every figure they print
ALL = ('kz_us_top', 'kz_uk', 'kz_prussia', 'kz_england', 'kz_95', 'pa_example5', 'pa_reinvest', 'pa_fig1', 'ro_3to9',
       'kmv_99', 'kmv_persistent', 'kmv_savers', 'kmv_weighted', 'kmv_scaled', 'kmv_20', 'kv_officials', 'kvw_31',
       'dg_date', 'au_date', 'au_sigma', 'pyz_ratio', 'pyz_public', 'pyz_equities', 'pyz_saving', 'pyz_top10',
       'pyz_bottom50', 'pyz_growth', 'bc_unemployment')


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
    """The numbers of a quotation, by READINGS or ALL, or none."""
    if rid in ALL:
        return [(-1 if sign else 1) * figure(n.rstrip(",")) for sign, n in
                FIGURES.findall(unicodedata.normalize("NFKC", text))]
    return read_rule(rid, text) if rid in READINGS else []


N_QUOTED = 78
# printed page = PDF page + offset (Kuznets: PDF page 1 is p. 1, then PDF pages 2-3 are a plate); the other PDFs are
# cited by their PDF pages
OFFSETS = {"kuz55_71": -2, "pk15aer_71": 47, "pk15jep_71": 66, "kmv18_71": 696, "kv18_71": 166, "kvw14_71": 76,
           "rog15_71": 0, "ar15_71": 2}
UNNUMBERED = ("dg24_71", "auc19_71", "pyz17_71")
WEB = ("bern15c_71",)
RECORDS = {"loc_piketty71": "authority record", "xref_auclert71": "Crossref record", "xref_pyz71": "Crossref record"}
SCANS = ("kuz55_71",)


def check_readings(df: pd.DataFrame) -> None:
    src = meta()["sources"]
    n = 0
    for r in df.itertuples():
        assert r.quote, f"{r.id}: no quotation"
        assert "@" not in r.quote + r.note, f"{r.id}: an e-mail address"
        for bad in ("We thank", "wish to thank", "would like to thank", "grateful", "Tel.", "Fax", "Acknowledg",
                    "Contact", "email", "e-mail", "Email", "Department of", "University of", "Correspondence",
                    "[email protected]", "NBER", "Conflict of Interest"):
            assert bad not in r.quote, (r.id, bad)                       # no contact or acknowledgement line
        vals = [float(x) for x in r.value.split(";")] if r.value else []
        got = read_text(r.id, " ".join(r.quote.split()))
        n += bool(vals) and r.snapshot == SNAP
        assert [round(g, 6) for g in got] == [round(v, 6) for v in vals], f"{r.id}: read {got}, value column {vals}"
    quoted("rows with values, each read from its quotation", n, N_QUOTED)
    own = df[df["snapshot"] == SNAP]
    assert set(READINGS) <= set(df["id"]) and set(ALL) <= set(df["id"]) and not set(READINGS) & set(ALL)
    assert set(src) == set(own["file"]), sorted(set(src) ^ set(own["file"]))
    assert set(OFFSETS) | set(UNNUMBERED) | set(WEB) | set(RECORDS) == set(src)
    assert all(s.get("user_agent") == "curl/8.5.0" for s in src.values())
    # printed pages against PDF pages; the web page and the records
    for r in own.itertuples():
        fmt = src[r.file]["format"]
        if r.file in WEB:
            assert r.juan == "web page" and fmt == "html", (r.id, r.juan)
            continue
        if r.file in RECORDS:
            assert r.juan == RECORDS[r.file] and fmt == "json", (r.id, r.juan)
            continue
        assert fmt == ("image" if r.file in SCANS else "pdf"), r.id
        if r.file in UNNUMBERED:
            assert re.fullmatch(r"PDF p\. \d+", r.juan), (r.id, r.juan)
            continue
        g = re.fullmatch(r"p\. (\d+) \(PDF p\. (\d+)\)", r.juan)
        assert g, (r.id, r.juan)
        printed, pdf = int(g.group(1)), int(g.group(2))
        if r.file == "kuz55_71" and pdf == 1:
            assert printed == 1, r.id
            continue
        assert printed == pdf + OFFSETS[r.file] and (r.file != "kuz55_71" or pdf >= 4), (r.id, r.juan)
    # the versions
    for key, off in OFFSETS.items():
        if key == "kuz55_71":
            assert "printed page = PDF page - 2 from PDF page 4, PDF page 1 is p. 1" in version(key)
            continue
        assert f"(printed page = PDF page {'+' if off >= 0 else '-'} {abs(off)})" in version(key), key
    for key in UNNUMBERED:
        assert "PDF pages)" in version(key), key
    for key, words in (("kuz55_71", "The American Economic Review 45 (1), March 1955, pp. 1-28"),
                       ("kuz55_71", "Detroit, 29 December 1954"),
                       ("pk15aer_71", "The American Economic Review 105 (5), May 2015 (Papers and Proceedings), pp. 48-53"),
                       ("pk15jep_71", "Journal of Economic Perspectives 29 (1), Winter 2015, pp. 67-88"),
                       ("kmv18_71", "The American Economic Review 108 (3), March 2018, pp. 697-743"),
                       ("kv18_71", "Journal of Economic Perspectives 32 (3), Summer 2018, pp. 167-194"),
                       ("kvw14_71", "Brookings Papers on Economic Activity, Spring 2014, pp. 77-153"),
                       ("dg24_71", "Working Paper No. 1882, March 2024"),
                       ("rog15_71", "Brookings Papers on Economic Activity, Spring 2015, pp. 1-69"),
                       ("ar15_71", "Journal of Economic Perspectives 29 (1), Winter 2015, pp. 3-28"),
                       ("pyz17_71", "World Inequality Lab Working Paper 2017/6"),
                       ("auc19_71", "December 2018"),
                       ("bern15c_71", "1 June 2015"),
                       ("xref_auclert71", "10.1257/aer.20160137"), ("xref_pyz71", "10.1257/aer.20170973")):
        assert words in version(key), (key, words)
    print(f"ok {len(df)} rows; {len(READINGS)} read by rules, {len(ALL)} read whole")


# ---------------------------------------------------------------------------------------------------
# 2. The quotations of the text: each “…” is a rendering of words of rows
TRANSLATIONS: dict[str, tuple[str, ...]] = {
    "花钱者–储蓄者": ("kv_tank", "kvw_spender"),
    "好像一样": ("kmv_knife",),
    "政治": ("kz_legis",),
    "一厢情愿": ("kz_95",),
    "9 倍以上": ("pyz_growth",),
    "最大的影响": ("bc_bivens",),
}
# the words of the source each rendering renders, in the quotation
KEYWORDS: dict[str, list[str]] = {
    "kv_tank": ["spender-saver model"],
    "kvw_spender": ["spender-saver class of models"],
    "kmv_knife": ['"as-if " result'],
    "kz_legis": ['"political" decisions'],
    "kz_95": ["wishful thinking"],
    "pyz_growth": ["multiplied by more than 9"],
    "bc_bivens": ['"by far the largest impact'],
}


def tex_text() -> str:
    return "\n".join(l for l in TEX.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("%"))


def text_quotations() -> list[str]:
    """The “…” of the text; the chapter's question (whose “…” is its own) is in the guide, ends the opening and opens
    the last section, and the last words are Chapter 72's question."""
    t = tex_text().rstrip()
    assert t.endswith(NEXT), "the last words are not Chapter 72's question"
    assert t.count(GUIDE) == 3 and "\\guidequestion{" + GUIDE in t and "（本书的解读）。" + GUIDE in t
    assert "\\textbf{开头的问题。}" + GUIDE in t
    return re.findall(r"“([^”]*)”", t[:-len(NEXT)].replace(GUIDE, ""))


def check_text(df: pd.DataFrame) -> None:
    ids = set(df["id"])
    used = set()
    for qt in text_quotations():
        used.add(qt)
        assert qt in TRANSLATIONS, f"not listed: “{qt}”"
        assert len(qt) <= 12, qt
        for rid in TRANSLATIONS[qt]:
            assert rid in ids and rid in KEYWORDS, rid
    stale = set(TRANSLATIONS) - used
    assert not stale, f"listed but not in the text: {sorted(stale)}"
    assert set(KEYWORDS) == {r for rs in TRANSLATIONS.values() for r in rs}
    for rid, words in KEYWORDS.items():
        has(rid, *words)
    print(f"ok {len(used)} quotations of the text, each a rendering of words of its source")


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
def tank_direct(lam: float, rho: float, eta: float) -> float:
    """The direct effect's share of the initial consumption response in TANK: the first term of Kaplan, Moll and
    Violante's eq. (8), (1 - Lambda) eta/(rho + eta); its two terms sum to one (Lambda = 0 is RANK, their eq. (5))."""
    direct, indirect = (1 - lam) * eta / (rho + eta), (1 - lam) * rho / (rho + eta) + lam
    assert abs(direct + indirect - 1) < 1e-12
    return direct


def example_tank(F) -> None:
    rho, eta, ac = F["kmv_99"][0] / 100, F["kmv_eta"][0], F["kmv_eta"][1]
    lam, eta2 = F["kmv_03"][0], F["kmv_persistent"][1]
    assert F["kmv_99"] == [0.5, 2] and round(math.exp(-eta), 2) == ac and F["kmv_persistent"][0] == 0.95
    assert round(math.exp(-eta2), 2) == 0.95
    has("kmv_eta", "direct effect accounts for η/(ρ + η)"), has("kmv_split", "discount rate ρ", "mean reversion η")
    has("kmv_savers", "The remaining fraction 1 − Λof households optimize"), has("kmv_spenders", "consume their entire")
    has("kmv_weighted", "approximately equals the population fraction of spenders Λ")
    has("kmv_total", "exactly as in RANK"), has("kmv_capital", "does not feature capital and investment")
    has("kmv_knife", "infinite labor supply elasticity"), has("kmv_scaled", "exactly offsetting factor")
    has("kmv_debtgov", "differs from RANK only if there is both a debt-issuing government")
    has("kmv_transfers", "non-Ricardian hand-to-mouth households who receive a positive share of the transfers")
    say("只有政府发行债务、手停口停的家庭又分得一部分转移支付时，总效应才与 RANK 不同",
        "而且政府不发债或手停口停的家庭分不到转移")
    has("kmv_persistent", "implausibly persistent"), say("他们说这样的冲击持久得不合情理")
    said("1-\\Lambda", 1)                               # (1 - Lambda) wherever it is printed
    said("两项相加等于 1", 1)
    said("花光收入的家庭直接效应为零、间接效应为 1", F["kmv_weighted"][1])
    assert F["kmv_weighted"] == [0, 1]
    said("Kaplan、Moll 与 Violante 取季度利率 0.5\\%，即$\\rho=0.005$；利率冲击按$\\eta=0.5$衰减，季度自相关约为 0.61",
         F["kmv_99"][0], rho, eta, ac)
    said("美国手停口停家庭比例的合理估计是 0.3", lam)
    said("（1）RANK 里直接效应占多少？（2）$\\Lambda=0.3$时，TANK 里占多少？抵消缩小的倍数$1/(1-\\Lambda)$是多少？"
         "（3）冲击持久得多，$\\eta=0.05$时呢？", 1, 2, lam, 1, 1, 3, eta2)
    s0 = tank_direct(0, rho, eta)
    said("（1）$0.5/(0.005+0.5)\\approx0.990$，即 99\\%，与他们的数一致（本书的核对）", 1, eta, rho, eta, s0,
         F["kmv_eta"][2])
    assert round(100 * s0) == F["kmv_eta"][2]
    s1 = tank_direct(lam, rho, eta)
    said("（2）$0.7\\times0.990\\approx0.693$；$1/0.7\\approx1.43$（本书的计算）", 2, 1 - lam, s0, s1, 1, 1 - lam,
         1 / (1 - lam))
    said("TANK 里直接效应的份额大约是 0.7", F["kmv_03"][2])
    assert round(s1, 1) == F["kmv_03"][2]
    s2, s3 = tank_direct(0, rho, eta2), tank_direct(lam, rho, eta2)
    said("（3）$0.05/(0.005+0.05)\\approx0.909$，TANK 里是$0.7\\times0.909\\approx0.636$（本书的计算）", 3, eta2, rho,
         eta2, s2, 1 - lam, s2, s3)
    said("RANK 里直接效应仍在 90\\% 以上", F["kmv_above90"][0])
    assert 100 * s2 > F["kmv_above90"][0]
    # the self-check: four in ten
    s4 = tank_direct(0.4, rho, eta)
    said("\\item $0.6\\times0.990\\approx0.594$，约 59\\%（本书的计算）", 0.6, s0, s4, 100 * s4)
    print(f"ok TANK: direct shares {s0:.4f} (RANK), {s1:.4f} (Lambda 0.3), {s2:.4f} and {s3:.4f} (eta 0.05)")


# sequence-jacobian's one-asset HANK model (examples/hank.py), the calibration of hank.dag(); the book changes only
# the grids (nS, nA)
SHIPPED = (2, 10)
GRID = (7, 500)
T = 300
SHOCK, PERSIST = -0.0025, 0.61          # the cut of rstar (quarterly) and its quarterly persistence (本书的设定)


def _household():
    from sequence_jacobian import hetblocks
    from sequence_jacobian.examples import hank
    return hetblocks.hh_labor.hh.add_hetinputs([hank.transfers, hank.wages, hank.make_grids]).add_hetoutputs(
        [hank.labor_supply])


def _calibration(nS: int, nA: int) -> dict:
    """hank.dag()'s calibration, with the grids given."""
    return {'r': 0.005, 'rstar': 0.005, 'eis': 0.5, 'frisch': 0.5, 'B': 5.6, 'mu': 1.2, 'rho_s': 0.966,
            'sigma_s': 0.5, 'kappa': 0.1, 'phi': 1.5, 'Y': 1., 'Z': 1., 'pi': 0., 'nS': nS, 'amax': 150, 'nA': nA}


@lru_cache(maxsize=None)
def hank(nS: int, nA: int) -> dict:
    """Steady state, impulse responses to the cut of rstar, the partial-equilibrium parts of consumption, the MPC."""
    import inspect
    from sequence_jacobian import create_model
    from sequence_jacobian.examples import hank as H
    src, module = inspect.getsource(H.dag), inspect.getsource(H)
    shipped = ast.literal_eval(re.search(r"calibration = (\{.*?\})", src, re.DOTALL).group(1))
    assert shipped == _calibration(*SHIPPED), shipped                 # the shipped calibration
    assert "{'beta': 0.986, 'vphi': 0.8}" in src and "{'asset_mkt': 0., 'NE': 1.}" in src
    assert "Tax = r * B" in module
    assert "r = (1 + rstar(-1) + phi * pi(-1)) / (1 + pi) - 1" in module
    assert "tax_rule, div_rule = e_grid, e_grid" in module
    hh = _household()
    blocks = [hh, H.firm, H.monetary, H.fiscal, H.mkt_clearing, H.nkpc]
    blocks_ss = [hh, H.firm, H.monetary, H.fiscal, H.mkt_clearing, H.nkpc_ss]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        m, m_ss = create_model(blocks), create_model(blocks_ss)
        cali = m_ss.solve_steady_state(_calibration(nS, nA), {'beta': 0.986, 'vphi': 0.8}, {'asset_mkt': 0., 'NE': 1.},
                                       solver='broyden_custom')
        ss = m.steady_state(cali)
        G = m.solve_jacobian(ss, ['w', 'Y', 'pi'], ['asset_mkt', 'goods_mkt', 'nkpc_res'], ['rstar'], T=T)
        drs = SHOCK * PERSIST ** np.arange(T)
        d = {k: G[k]['rstar'] @ drs for k in ['r', 'w', 'Div', 'Tax', 'C', 'Y', 'pi']}
        J = hh.jacobian(ss, inputs=['r', 'w', 'Div', 'Tax'], outputs=['C'], T=T)
    part = {k: J['C'][k] @ d[k] for k in ['r', 'w', 'Div', 'Tax']}
    D, a, grid = ss.internals['hh']['D'], ss.internals['hh']['a'], ss.internals['hh']['a_grid']
    return {"ss": ss, "d": d, "part": part, "mpc": -J['C']['Tax'][0, 0], "mpc4": -J['C']['Tax'][:4, 0].sum(),
            "limit": float(D[a <= grid[0] + 1e-10].sum()), "amin": float(grid[0])}


def year_shares(h: dict) -> dict[str, float]:
    """Each part's share of the consumption response summed over the first four quarters."""
    s = {k: v[:4].sum() for k, v in h["part"].items()}
    tot = sum(s.values())
    return {k: v / tot for k, v in s.items()}


def example_hank(F) -> None:
    assert md.version("sequence-jacobian") == "1.0.0"
    h, h0 = hank(*GRID), hank(*SHIPPED)
    ss, d, p = h["ss"], h["d"], h["part"]
    assert h["amin"] == 0 and h0["amin"] == 0                           # no borrowing
    assert abs(ss["C"] - 1) < 1e-6 and abs(ss["Y"] - 1) < 1e-12 and abs(ss["A"] - ss["B"]) < 1e-6
    assert abs(ss["Tax"] - ss["r"] * ss["B"]) < 1e-12                     # the tax pays the interest
    # the parts of consumption add up to the general-equilibrium response
    tot = sum(p.values())
    assert np.max(np.abs(tot[:40] - d["C"][:40])) < 2e-6, np.max(np.abs(tot[:40] - d["C"][:40]))
    said("政府债务是季度产出的 5.6 倍", ss["B"] / ss["Y"])
    said("央行的名义利率等于中性利率加 1.5 倍的通胀", ss["phi"])
    said("本书只把技能的档数从 2 加到 7，资产的格点从 10 加到 500", SHIPPED[0], GRID[0], SHIPPED[1], GRID[1])
    said("设中性利率意外下调 0.25 个百分点（按季度计），此后每季保留 61\\%，与上一个例子的$\\eta=0.5$相同", -100 * SHOCK,
         100 * PERSIST, F["kmv_eta"][0])
    assert PERSIST == F["kmv_eta"][1]
    said("（1）冲击当季，消费升多少？四个渠道各贡献多少？（2）第一年合计呢？（3）家庭的季度边际消费倾向是多少？", 1, 2, 3)
    said("（1）消费比稳态高 0.19\\%", 1, 100 * d["C"][0] / ss["C"])
    said("利率本身贡献 0.05 个百分点，工资贡献 0.11 个百分点", 100 * p["r"][0], 100 * p["w"][0])
    said("利润减少，拉低 0.06 个百分点；税减少，推高 0.09 个百分点", -100 * p["Div"][0], 100 * p["Tax"][0])
    assert p["r"][0] > 0 and p["w"][0] > 0 and p["Div"][0] < 0 and p["Tax"][0] > 0
    assert d["Div"][0] < 0 and d["Tax"][0] < 0                          # profits and taxes fall
    said("当季的实际利率降了 0.17 个百分点，全来自意外的通胀", -100 * d["r"][0])
    # r_0 = (1 + rstar_{-1} + phi pi_{-1})/(1 + pi_0) - 1: the cut of rstar at 0 enters r only at 1
    assert abs(d["r"][0] + (1 + ss["r"]) * d["pi"][0]) < 1e-9 and d["pi"][0] > 0
    # “规则定的名义利率反而略有上升，降的是实际利率”: i_t = rstar_t + phi pi_t rises a little (by less than a twentieth
    # of the cut) for ten years, while the real rate r falls for two years
    di = SHOCK * PERSIST ** np.arange(T) + ss["phi"] * d["pi"]
    assert (di[:40] > 0).all() and di[:40].max() < -SHOCK / 20 and (d["r"][:8] < 0).all()
    say("通胀升了，规则定的名义利率反而略有上升，降的是实际利率（本书的计算）")
    ys = year_shares(h)
    said("（2）第一年四个季度合计，直接效应只占 4.6\\%，工资占 77.1\\%", 2, 100 * ys["r"], 100 * ys["w"])
    said("税占 63.2\\%，利润占$-44.9\\%$", 100 * ys["Tax"], 100 * ys["Div"])
    assert ys["Div"] < 0
    say("从第三个季度起，直接效应变成负的")
    assert p["r"][0] > 0 and p["r"][1] > 0 and (p["r"][2:20] < 0).all()
    said("（3）按技能比例发一笔转移，当季多花 6.7\\%，第一年合计 12.7\\%", 3, 100 * h["mpc"], 100 * h["mpc4"])
    said("17.3\\% 的家庭资产为零", 100 * h["limit"])
    said("这个边际消费倾向比\\secref{sec:heterogeneity-world}里约 25\\% 的数小得多", F["kmv_mpc25"][0])
    assert h["mpc"] < F["kmv_mpc25"][0] / 100 / 3
    ys0 = year_shares(h0)
    said("用包里原来的格点，30.8\\% 的家庭资产为零，第一年的直接效应几乎为零", 100 * h0["limit"])
    assert abs(ys0["r"]) < 0.005
    print(f"ok HANK ({GRID}): C {100 * d['C'][0]:.3f}% at impact; first-year shares "
          + ", ".join(f"{k} {100 * v:.1f}%" for k, v in ys.items())
          + f"; MPC {h['mpc']:.4f}, {h['mpc4']:.4f} in a year, {100 * h['limit']:.2f}% at zero; shipped grid: "
          f"{100 * h0['limit']:.2f}% at zero, direct {100 * ys0['r']:.2f}%")


def example_rg(F) -> None:
    th, ga, g, r = F["pa_example5"]
    r2, g2, reinv, cons = F["pa_reinvest"]
    has("pa_golden", "modified \"golden rule\" r = θ + γ g", "θ is the rate of time preference",
        "γ is the curvature of the utility function")
    has("pj_hds", "special case of the general Harrod-Domar-Solow steady-state formula β = s/g")
    has("pj_net", "(net-of-depreciation) saving rate"), say("$s$是扣除折旧以后的储蓄率")
    has("pj_beta", "fixed, exogenous saving rate s", "β = s/g will rise even more strongly as g declines")
    assert r == th + ga * g and (r2, g2) == (r, g) and reinv == 100 * g / r and cons == 100 - reinv
    said("（1）$\\rho=3\\%$，$\\gamma=2$，$g=1\\%$，$r$是多少？（2）每个家庭要把资本收入的多少再投资", 1, th, ga, g, 2)
    s, gh, gl = 12, 3, 1.5                                   # teaching inputs (本书的设定)
    said("（3）储蓄率$s=12\\%$，$g$从 3\\% 降到 1.5\\%，$\\beta$是多少？", 3, s, gh, gl)
    said("（1）$0.03+2\\times0.01=0.05$，即 5\\%，与他的数一致（本书的核对）", 1, th / 100, ga, g / 100, r / 100, r)
    said("（2）要再投资$g/r=0.01/0.05=0.2$，即 20\\%，可以消费 80\\%，也与他的数一致（本书的核对）", 2, g / 100, r / 100,
         g / r, reinv, cons)
    said("（3）$0.12/0.03=4$，$0.12/0.015=8$，资本与产出之比从 4 升到 8（本书的计算）", 3, s / 100, gh / 100, s / gh,
         s / 100, gl / 100, s / gl, s / gh, s / gl)
    # the self-check: gamma = 1
    said("若$\\gamma=1$，其他不变", 1)
    said("\\item $r=0.03+0.01=0.04$，即 4\\%；再投资$0.01/0.04=0.25$，即 25\\%", th / 100, g / 100, (th + g) / 100,
         th + g, g / 100, (th + g) / 100, g / (th + g), 100 * g / (th + g))
    print(f"ok r = {r:g}% (reinvest {reinv:g}%); beta {s / gh:g} -> {s / gl:g}; with gamma 1: {th + g:g}%")


# ---------------------------------------------------------------------------------------------------
# 5. The text, section by section
def guide(F, Y, Q):
    said("说明 HANK 模型（Kaplan、Moll 与 Violante 2018）", 2018)
    said("概括库兹涅茨（1955）与皮凯蒂（2014）", F["kz_journal"][0], F["pa_book"][0])


def opening(F, Y, Q):
    a = F["kz_address"]
    has("kz_address", "Sixty-seventh Annual Meeting of the American Economic Association, Detroit, Michigan")
    said("1954 年 12 月 29 日，库兹涅茨（Simon Kuznets，1901—1985）在底特律的美国经济学会第六十七届年会上作会长演说", a[1], 12,
         a[0], *F["loc_kuznets"])
    has("kz_question", "increase or decrease"), has("kz_plagued", "looseness in definitions", "unusual scarcity of data")
    said("演说刊在 1955 年 3 月的《美国经济评论》上", F["kz_journal"][0], 3)
    has("kz_journal", "MARCH")
    has("kz_save", "According to all recent studies", "only the upper-income groups save", "fairly close to zero")
    said("美国收入最高的 5\\% 的收入单位，似乎占了个人储蓄的近三分之二", F["kz_twothirds"][0])
    has("kz_twothirds", "appear to account for almost two-thirds", "top decile comes close to accounting for all")
    r01 = told("ch39_consumption", "2001 年的退税成了一次近乎随机的实验")
    told("ch39_consumption", "反应最大的是流动资产少、收入低的家庭")
    said("\\chref{ch:consumption}讲过，2001 年的退税寄到以后，反应最大的是流动资产少、收入低的家庭", r01[0])
    said("萨默斯（Lawrence H. Summers，1954 年生）把收入分配列为利率下降的理由之一",
         *told("ch70_stagnation", "萨默斯（Lawrence H. Summers，1954 年生）"))


def world(F, Y, Q):
    assert "Summer 2018" in version("kv18_71") and "March 2018" in version("kmv18_71")
    assert "Spring 2014" in version("kvw14_71")
    said("Kaplan 与 Violante 2018 年说，研究总量波动时", 2018)
    has("kv_benchmark", "benchmark in the study of aggregate fluctuations"), has("kv_bluntly", "bluntly exposed")
    has("kv_housing", "A broadly shared interpretation", "housing and credit markets", "composition of their balance")
    has("kv_officials", "move beyond the representative agent fiction", "US Federal Reserve", "European Central Bank",
        "Bank of Japan")
    has("kv_framework", "a new framework has emerged"), has("kmv_uninsurable", "uninsurable income shocks")
    said("在 Kaplan、Moll 与 Violante 2018 年的版本里", 2018)
    k = F["kvw_25to40"]
    said("Kaplan、Violante 与 Weidner 2014 年估计，美国家庭里有 25\\% 到 40\\% 是", 2014, *k)
    has("kvw_25to40", "preferred estimate being one-third", "one-third of HtM households are poor and two-thirds")
    has("kvw_disposable", "consume all of their disposable income every period")
    said("按他们的估计，1989—2010 年平均有 31\\% 的美国家庭手停口停", *F["kvw_period"], F["kvw_31"][0])
    has("kvw_define", "little or no liquid wealth", "housing or retirement accounts"), has("kvw_missed", "based on net")
    assert len(re.findall(r"[A-Z][a-z]+", quotes()["kvw_eight"].split("for ")[1].split(" and Spain")[0] + " Spain")) >= 8
    m25 = F["kmv_mpc25"]
    said("概括了 Johnson、Parker 与 Souleles 2006 年等研究", m25[1])
    said("按这些研究，小额、一次性的政府转移，季度的总边际消费倾向约为 25\\%", m25[0])
    has("kmv_mpc25", "small transitory government transfers"), has("kmv_liquid", "level of liquid wealth")
    said("边际消费倾向是多拿 1 元收入时多花的那部分", 1)
    has("kmv_onequarter", "between one-quarter and one-third", "high borrowing costs")


def tank(F, Y, Q):
    said("Campbell 与曼昆（N. Gregory Mankiw，1958 年生）1989 年的模型",
         *told("ch54_newkeynesian", "曼昆（N. Gregory Mankiw，1958 年生）"), F["dg_campbell"][0])
    assert F["dg_campbell"] == F["kv_tank"] == F["kmv_campbell"]
    has("kv_tank", "Two-Agent New Keynesian model (TANK)"), has("dg_campbell", "can be traced back to")
    has("kmv_outweigh", "far outweigh direct effects such as intertemporal substitution")    # “比如改变今天花与明天花的取舍”
    has("kmv_rank", "Representative Agent New Keynesian (RANK)")
    say("只有一个代表性家庭的新凯恩斯模型叫 RANK（Representative Agent New Keynesian）",
        "利率本身改变消费，比如改变今天花与明天花的取舍")


def hank_section(F, Y, Q):
    has("kmv_twoassets", "low-return liquid asset", "high-return illiquid asset that is subject to a transaction cost")
    assert F["kmv_twoassets"] == [2]
    has("kmv_oneasset", "daunting challenge", "very small MPC (similar to the one in RANK)")
    said("却漏掉了经济里 95\\% 以上的财富", F["kmv_95"][0])
    has("kmv_firstyear", "over the first year following the shock")
    said("间接效应占消费反应的 80\\%，直接效应只占 20\\%", F["kmv_80"][0], F["kmv_20"][0])
    assert F["kmv_80"][0] + F["kmv_20"][0] == 100
    has("kmv_rank", "virtually all of the transmission")
    has("kmv_ricardian", "Failure of Ricardian equivalence", "key determinant of the overall size")
    said("\\chref{ch:budget}讲过李嘉图等价：家庭的财富只取决于政府支出的现值，与税在哪一期征无关")
    told("ch50_budget", "家庭的财富只取决于政府支出的现值，与税在哪一期征无关")
    hf = F["kmv_half"]
    said("若由政府债务吸收这部分，间接效应只占 60\\%，货币冲击的效果约为基准的一半", hf[0])
    has("kmv_half", "when government debt absorbs the slack", "roughly one-half of the baseline value")
    has("au_conventional", "side effect of monetary policy"), has("au_channel", "higher marginal propensities")
    said("托宾（James Tobin，1918—2002）1982 年的一段话", *told("ch39_consumption", "托宾（James Tobin，1918—2002）"),
         F["au_tobin"][0])
    has("au_debtors", "Debtors have borrowed for good reasons")
    has("au_three", "earnings heterogeneity channel", "Fisher channel", "interest rate exposure channel")
    assert F["au_amplify"] == [3]
    has("au_earnings", "unlikely to be")
    said("他说，自费雪（Irving Fisher，1867—1947）1933 年的论述以来，文献里讨论这个渠道已有很长的历史，这就是费雪渠道",
         *told("ch25_wicksell", "费雪（Irving Fisher，1867—1947）"), F["au_fisher"][0])
    has("au_fisher", "nominal creditors losing and nominal debtors gaining", "this is the Fisher channel",
        "has a long history in the literature since Fisher (1933)")
    has("au_ure", "short", "term certificates of deposit tend to have positive UREs", "large long-term")
    has("au_ure2", "bond investments or adjustable-rate mortgage liabilities tend to have negative UREs")
    has("au_redistribute", "away from the first group towards the second group")
    has("au_amplify", "Italian and U.S. data", "likely to amplify")
    said("跨期替代弹性$\\sigma$在 0.1 到 0.4 之间", *F["au_sigma"])
    has("au_sigma", "same direction as the substitution channel, and with comparable magnitude")
    said("TANK（$\\Lambda=0.3$）", F["kmv_03"][0])


def longrun(F, Y, Q):
    has("kz_guesses", "discerned but dimly", "preliminary informed guesses")
    lo = F["kz_us_low"]
    say("13½\\%")
    assert lo[0] == 13.5
    said("美国收入最低的五分之二，份额从 1929 年的 13½\\% 升到战后的 18\\%", lo[1], None, lo[2])
    said("战后指 1944、1946、1947 与 1950 年的平均", *lo[3:])
    has("kz_us_low", "two lowest quintiles")
    tp = F["kz_us_top"]
    said("收入最高的五分之一，份额从 55\\% 降到 44\\%", tp[0], tp[1])
    said("最高的 5\\% 从 31\\% 降到 20\\%", tp[2], tp[3], tp[4])
    uk = F["kz_uk"]
    said("英国收入最高的 5\\% 的收入单位，1880 年的份额是 46\\%", uk[0], uk[2], uk[1])
    said("到 1947 年，这一份额降到 24\\%", uk[11], uk[10])
    assert uk[1::2] == sorted(uk[1::2], reverse=True) or uk[1] > uk[3] > uk[6] > uk[8] > uk[10]
    pr = F["kz_prussia"]
    said("普鲁士却相反，1875—1913 年不平等略有上升", pr[0], pr[1])
    said("那里最高 5\\% 的份额从 26\\% 升到 30\\%", pr[4], pr[5], pr[6])
    has("kz_prussia", "increases slightly")
    assert F["kz_signif"] == [2, 3]
    has("kz_signif", "limited to a few countries"), has("kz_tentative", "first world war—or earlier")
    assert F["kz_puzzle"] == [2]
    has("kz_agri", "industrialization and urbanization"), has("kz_rural", "somewhat narrower")
    has("kz_urban", "increasing weight of urban population"), say("城市人口的比重越来越大，分配较不平均的那一部分就越来越重")
    has("kz_counter", "Factors Counteracting the Concentration of Saving")
    has("kz_legis", "inheritance taxes"), has("kz_indirect", "indirectly", "rent controls", "artificially low")
    has("kz_indirect", "reduces the economic value of accumulated wealth stored in fixed-price securities",
        "legal restriction of the yield on accumulated property")
    has("kz_view", "long-term utility of wide income inequalities")
    has("kz_swing", "One might thus assume a long swing", "widening in the early phases", "narrowing in the later")
    en = F["kz_england"]
    said("他把不平等可能在扩大的早期，大致定在英国约 1780—1850 年", en[0], en[1])
    said("美国是约 1840—1890 年，尤其是 1870 年以后；德国是 1840 年代到 1890 年代", en[2], en[3], en[4], en[5], en[6])
    has("kz_england", "might have been widening"), has("kz_noevidence", "No adequate empirical evidence")
    said("他说这篇文章也许是 5\\% 的经验信息加 95\\% 的推测", *F["kz_95"])
    has("kz_95", "perhaps", "possibly tainted")
    # the Engels' pause and Chapter 21
    said("\\chref{ch:divergence}讲过，1700—1800 年英格兰的人均收入增加了，工资却没有",
         *told("ch21_divergence", "1700—1800 年英格兰的人均收入增加了，工资却没有"))
    ep = told("ch22_marx", "1780—1840 年，每个工人的产出增加了 46\\%，Feinstein 的实际工资指数只涨了 12\\%")
    told("ch22_marx", "Allen 把工资停滞的那几十年叫作\\textbf{恩格斯停顿}")
    said("\\chref{ch:marx}讲过，按 Allen，1780—1840 年英国每个工人的产出增加了 46\\%，实际工资指数只涨了 12\\%", *ep)
    assert ep[0] == en[0] and (ep[1] - ep[0]) / (en[1] - en[0]) > 0.5      # “大半重合”
    # Piketty
    assert "May 2015" in version("pk15aer_71")
    has("loc_piketty_head", "Piketty, Thomas, 1971-"), has("pa_book", "primarily a book about the history")
    said("皮凯蒂（Thomas Piketty，1971 年生）2015 年说", F["loc_piketty"][0], 2015)
    said("他的《21 世纪资本论》首先是一部收入与财富分配的历史", 21)
    has("pa_book", "Capital in the Twenty-First Century")
    said("直接接续库兹涅茨 1953 年与 Atkinson 和 Harrison 1978 年的开创性研究", *F["pj_tradition"])
    has("pa_toolittle", "too little historical data")
    m = load_snapshot(TOP10)[1]
    assert "Chapter9TablesFigures.xlsx" in m["source"] and "'TS9.4'" in m["source"]
    said("在第 9 章的一张表里，他列出欧美收入最高一成的份额，按十年平均，标在 1900、1910……2010 年上", 9, 1900, 1910, 2010)
    d = top10()
    assert d.index[0] == 1900 and d.index[1] == 1910 and d.index[-1] == 2010
    said("美国 1930 年是 45.1\\%，1970 年降到 33.4\\%", 1930, top("us", 1930), 1970, top("us", 1970))
    said("2010 年，它升到 47.9\\%", 2010, top("us", 2010))
    assert top("us", 1930) == max(top("us", y) for y in range(1900, 1980, 10))
    said("英国 1910 年是 47.4\\%，1970 年降到 28.3\\%，2010 年回到 41.6\\%", 1910, top("uk", 1910), 1970, top("uk", 1970),
         2010, top("uk", 2010))
    said("法国 2010 年是 33.0\\%，比 1910 年的 46.6\\% 低得多", 2010, top("fr", 2010), 1910, top("fr", 1910))
    said("他概括说，1900—1910 年前后，欧洲的这一份额高于美国；2000—2010 年前后，美国高得多", *F["pa_fig1"])
    has("pa_fig1", "higher in Europe than in the United States around 1900-1910", "a lot higher in the United States")
    # “不含瑞典的欧洲，是英国、德国与法国三国的简单平均”: the column equals the mean of the three at every decade
    say("工作簿里不含瑞典的欧洲，是英国、德国与法国三国的简单平均（本书的核对）")
    assert (d[["uk", "de", "fr"]].mean(axis=1) - d["europe"]).abs().max() < 1e-12
    said("按工作簿，它 1910 年是 45.9\\%，美国是 40.9\\%", 1910, top("europe", 1910), top("us", 1910))
    said("2010 年反过来，欧洲是 36.9\\%，美国是 47.9\\%", 2010, top("europe", 2010), top("us", 2010))
    f3 = F["pa_fig3"]
    said("欧洲的私人财富在第一次世界大战以前值 6 到 7 年的国民收入", f3[0], f3[1])
    said("1950—1960 年，它降到 2 到 3 年", f3[4], f3[5], f3[2], f3[3])
    said("2000—2010 年，又回到 5 到 6 年", f3[8], f3[9], f3[6], f3[7])
    said("标在每个十年的头一年，1900—2010 年", 1900, 2010)
    said("据皮凯蒂《21 世纪资本论》第 9 章工作簿的表 S9.4", 21, 9, 9.4)
    said("皮凯蒂引他与 Saez 2014 年的话说，在某种意义上，马克思（Karl Marx，1818—1883）与库兹涅茨都错了", F["pj_wrong"][0],
         *told("ch22_marx", "马克思（Karl Marx，1818—1883）"))
    has("pj_wrong", "In a sense, both Marx and Kuznets were wrong", "institutions and policies that societies choose")
    said("在他看来，20 世纪的变化来自一组非同寻常的事件：1914—1945 年资本受到的大冲击", 20, *F["pa_unusual"])
    has("pa_unusual", "During the twentieth century", "very unusual combination of events",
        "high growth during the reconstruction period")
    has("pa_rg", "r is the rate of return on capital and g the economy's growth rate", "one of the important forces")
    has("pa_amplify", "will tend to greatly amplify", "including labor income shocks")
    said("他说，18、19 世纪直到第一次世界大战", 18, 19)
    has("pa_central", "one of the central reasons", "eighteenth- nineteenth centuries and up until World War I")
    has("pa_notproblem", "not a problem in itself", "representative-agent models")
    said("讨论 20 世纪收入与财富变化的唯一甚至主要的工具", 20)
    has("pa_notonly", "only or even the primary tool", "twentieth century")
    has("pa_institutions", "played a major role in the past", "probably be the same in the future")
    has("pa_labor", "rising inequality of labor income")
    said("1980—2010 年美国最高收入份额的上升，大部分来自劳动收入不平等的上升", *F["pa_us8010"])
    # the compare box
    said("{库兹涅茨（1955）}{皮凯蒂（2014、2015）}", F["kz_journal"][0], F["pa_book"][0], 2015)
    said("{20 世纪中期缩小，后来又扩大，美国最明显", 20)
    said("{1914—1945 年的冲击与战后的高增长", *F["pa_unusual"])
    has("pa_uncertain", "relatively uncertain", "institutions and policies that will be adopted")


def china_case(F, Y, Q):
    xr = F["xr_pyz"]
    said("\\begin{case}{中国 · 1978—2015 · 公有财富转向私人}", *xr)
    said("估计了中国 1978—2015 年收入与财富的积累和分配", *xr)
    has("pyz_surveys", "massive under-reporting, particularly at the top")
    ra = F["pyz_ratio"]
    said("国民财富与国民收入之比 1978 年是 350\\%", ra[1], ra[0])
    said("到 2015 年，这个比升到 700\\%", ra[3], ra[2])
    sv = F["pyz_saving"]
    said("储蓄能解释这一上升的 50\\% 到 60\\%", sv[0], sv[1])
    assert sv[3] + sv[1] == 100 and sv[0] + sv[4] == 100
    say("储蓄与资产涨价，大致各占财富收入比上升的一半")
    assert abs((sv[0] + sv[1]) / 2 - 50) <= 5 and abs((sv[3] + sv[4]) / 2 - 50) <= 5    # 55% and 45%: “大致各占一半”
    pu = F["pyz_public"]
    said("公共财产在国民财富里的份额，1978 年约为 70\\%", pu[1], pu[0])
    said("到 2015 年，它降到约 30\\%", pu[3], pu[2])
    said("住房的 95\\% 以上如今归私人家庭所有，1978 年约为 50\\%", pu[4], pu[6], pu[5])
    said("中国的股权近 60\\% 属于政府", F["pyz_equities"][0])
    t10 = F["pyz_top10"]
    said("1978—2015 年，收入最高的一成，份额从 27\\% 升到 41\\%", t10[3], t10[4], t10[1], t10[2])
    said("收入最低的一半，同期从 27\\% 降到 15\\%", t10[6], t10[7])
    has("pyz_top10", "close to Nordic countries and are now approaching U.S. levels")
    b50 = F["pyz_bottom50"]
    said("最低一半的收入份额，中国约 15\\%，美国 12\\%，法国 22\\%", *b50[1:])
    gr = F["pyz_growth"]
    said("每个成年人的平均国民收入增加到 9 倍以上，平均每年增长 6.2\\%", *gr)
    n = int(xr[1] - xr[0])
    x = (1 + gr[1] / 100) ** n
    assert n == 37 and x > gr[0]
    said("$1.062^{37}\\approx9.3$，与“9 倍以上”一致（本书的核对）", 1 + gr[1] / 100, x, gr[0])
    say("$1.062^{37}")


def demand(F, Y, Q):
    say("这正是萨默斯那条理由的逻辑（本书的解读）")
    bd = F["bc_date"]
    has("loc_bernanke", "(b. 12-13-53)")
    said("前美联储主席伯南克（Ben Bernanke，1953— ）2015 年 6 月 1 日在布鲁金斯学会的博客上", 1900 + F["loc_bernanke"][0], bd[1], 6,
         bd[0])
    told("ch65_frictions", "美联储主席伯南克（Ben Bernanke，1953— ）")
    has("bc_correct", "begins with the (correct) observation", "raising asset prices, like stock prices")
    say("这种批评通常从一个正确的观察出发：货币宽松部分是靠推高股价等资产价格起作用的")
    has("bc_bivens", "by far the largest impact"), say("“最大的影响”，远远超过其他影响")
    has("bc_notfollow", "stocks are disproportionately held by the wealthy", "it does not follow")
    say("他承认，宽松确实推高股价，股票也多在富人手里", "由此推不出联储近来的政策总体上让穷人与中产阶级比富人吃了亏")
    told("ch28_depressionus", "伯南克（Ben Bernanke，1953— ）")
    has("bc_date", "June 1, 2015"), has("bc_critique", "exacerbated inequality")
    u = F["bc_unemployment"]
    said("失业率 2009 年最高到 10\\%，此时是 5.4\\%", u[1], u[0], u[2])
    has("bc_unemployment", "and falling"), has("bc_home", "not without assets whose values rise")
    assert F["bc_home"] == [60]
    has("bc_debtors", "debtors tend to benefit (and creditors lose) from higher inflation")
    has("bc_returned", "Arguably", "returned them to trend")
    sp = F["bc_sp"]
    said("2001 年第四季度到 2007 年第四季度，标准普尔 500 指数每季约涨 1.2\\%", sp[1], sp[3], 500, sp[5])
    has("bc_sp", "(2001:q4)", "(2007:q4)", "S&P500")
    assert sp[2] == sp[4] == 4
    said("照这个速度从 2007 年第四季度涨下去，指数 2015 年第一季度平均会到约 2123", sp[6], bd[1], sp[7])
    has("bc_sp", "first quarter of this year")
    said("实际是 2063，略低一些", sp[8])
    assert sp[8] < sp[7]
    has("bc_trend", "deep structural changes"), has("bc_transient", "By comparison to the influence", "modest and transient")
    say("相比之下，货币政策对不平等的影响几乎肯定是温和而短暂的")
    has("bc_province", "province of elected officials, not the Fed")


def debate(F, Y, Q):
    said("Debortoli 与 Galí 2024 年说", F["dg_date"][0])
    has("dg_two", "hand-to-mouth and unconstrained"), has("dg_reasonably", "abstracts from idiosyncratic income risk")
    has("dg_inflation", "strict inflation targeting"), has("dg_focus", "exclusively on its implications for aggregate")
    has("kvw_spender", "are misleading")
    said("Kaplan 与 Violante 2018 年说，对另一些问题", 2018)
    has("kv_shortcut", "TANK can approach strong equivalence with HANK", "fiscal transfers of different sizes and signs")
    say("TANK 可以接近与 HANK 强等价")
    has("dg_tank1", "fails to capture two key channels"), say("标准的 TANK 抓不住 HANK 里决定总消费反应的两个关键渠道")
    has("dg_wealthy", "poor and wealthy hand-to-mouth households", "abstracting from the presence of idiosyncratic")
    say("在 TANK 里再分出穷的与富裕的手停口停家庭，仍不引入个人的收入风险")
    said("Kaplan 与 Violante 在 2018 年的文章里已经承认", 2018)
    has("kv_strong", "both the impulse responses and the transmission mechanisms are the same")
    say("强等价是说，两种模型对冲击的反应一样，传导的机制也一样")
    pa = F["pa_pareto"]
    said("$r-g$从 2\\% 升到 3\\%，就足以推高倒帕累托系数", *pa[:2])
    said("按他的数，系数从 2.28 升到 3.25", *pa[2:])
    has("pa_pareto", "is sufficient to move the inverted Pareto coefficient")
    say("简单的模拟显示，$r-g$从 2\\% 升到 3\\%", "照字面理解，这相当于从财富不平等温和的经济，变成不平等很高的经济")
    has("pa_indicator", "an indicator of top end inequality", "steeply rising function")
    say("这个系数是顶端不平等的一个指标，随$r-g$急剧上升")
    has("pa_literally", "Taken literally", "moderate wealth inequality"), has("pa_top1", "present-day Europe or the United States")
    said("前者如今天的欧洲或美国，最富 1\\% 占财富约 20\\%—30\\%", *F["pa_literally"])
    said("后者如第一次世界大战以前的欧洲，约占 50\\%—60\\%", *F["pa_top1"][1:])
    has("pa_top1", "such as pre-World War I Europe")
    p9 = F["pj_90"]
    said("19 世纪法国、英国与瑞典最富一成的财富份额约为 90\\%", p9[5], p9[1])
    assert "Winter 2015" in version("ar15_71")
    said("Acemoglu 与 Robinson 2015 年说，$r$与$g$的关系与不平等不相关，尤其与最富 1\\% 的收入份额不相关", F["ar_journal"][1],
         F["ar_notcorrelated"][0])
    said("在一组有 27 个国家的回归里", F["ar_27"][2])
    has("ar_insig", "negative estimate that is statistically insignificant")
    said("在 10\\% 的水平上显著，与皮凯蒂的预言相反", F["ar_sig10"][0])
    has("ar_sig10", "the opposite of the prediction")
    said("改用 10 年与 20 年为一期的面板数据，关系仍然为负，只是不再显著", *F["ar_panels"])
    has("ar_panels", "continues to be negative but is now statistically insignificant")
    has("ar_consistent", "constant or even declining inequality", "policy, technology, and the capital stock")
    has("ar_labor", "sits somewhat uneasily"), has("ar_misguided", "quest for general laws of capitalism is misguided",
                                                        "endogenous evolution of technology and of the institutions")
    assert "Spring 2015" in version("rog15_71")
    said("Rognlie 2015 年从另一面提出质疑", 2015)
    said("他说，1948 年以来净资本份额上升了，拆开来看，上升全部来自住房部门", F["ro_housing"][0])
    has("ro_housing", "come entirely from the housing sector")
    has("ro_3to9", "even as the private sector fell")             # the private sector beside housing (本书的解读)
    r3 = F["ro_3to9"]
    said("住房在净资本份额中的平均部分从约 3\\% 升到 9\\%", r3[0], r3[1])
    said("私人部门的部分则从 23\\% 降到 20\\%", r3[2], r3[3])
    has("ro_improbable", "empirically improbable elasticities of substitution", "scarcity and the increased cost")
    assert F["pj_regressions"] == [2]
    has("pj_laborshare", "two-thirds and three-quarters of total income", "nothing to do with r − g")
    said("比如用 30 或 50 年平均的$r-g$", *F["pj_lags"])
    has("pj_cases", "careful case studies and structural calibrations")
    has("pa_favored", "not my favored interpretation"), has("pa_realestate", "real estate and energy")
    has("ar_probably", "it probably is"), has("pj_less", "disagree less intensively")


def sources_box(F, Y, Q):
    said("库兹涅茨的演说用的是《美国经济评论》1955 年 3 月号的扫描本", F["kz_journal"][0], 3)
    assert "a scan without a text layer" in version("kuz55_71") and "Kuznets1955.pdf" in meta()["sources"]["kuz55_71"]["url"]
    said("皮凯蒂引的库兹涅茨 1953 年的书", F["pj_tradition"][0])
    said("只用了书的技术附录里第 9 章的工作簿", 9)
    said("皮凯蒂与 Saez 2014 年的文章", F["pj_wrong"][0])
    has("ar_journal", "Journal of Economic Perspectives")
    assert "Robinson's page at the University of Chicago" in version("ar15_71")
    dd = F["dg_date"]
    said("庞培法布拉大学 2024 年 3 月的工作论文", dd[0], 3)
    has("dg_date", "March 2024"), has("dg_wp", "1882")
    said("Auclert 用的是他 2018 年 12 月放在斯坦福大学页面上的版本", F["au_date"][0], 12)
    has("au_date", "December 2018"), has("xr_auclert", "Monetary Policy and the Redistribution Channel")
    said("世界不平等实验室 2017 年的工作论文", F["pyz_wp"][0])
    said("Campbell 与曼昆 1989 年的论文、托宾 1982 年的论述", F["kmv_campbell"][0], F["au_tobin"][0])
    said("Johnson、Parker 与 Souleles 2006 年刊出的版本", F["kmv_mpc25"][1])
    desc = md.metadata("sequence-jacobian").get_payload() or ""
    assert "Bence Bardóczy, Matthew Rognlie, Ludwig Straub (2021)" in desc and "Econometrica 89(5)" in desc
    said("Auclert 等 2021 年关于序列空间雅可比的论文", 2021)


def legacy(F, Y, Q):
    said("美国与英国收入最高一成的份额 1970 年以后又升了", 1970)
    ls = told("ch40_solow", "劳动报酬占 GDP 的份额 1950 年约 63\\%，2019 年约 60\\%")
    said("美国劳动报酬占 GDP 的份额 1950 年约 63\\%", ls[0], ls[1])
    said("2019 年，这一份额约为 60\\%", ls[2], ls[3])
    say("两个数口径不同：前者是劳动报酬占 GDP 的份额，后者扣除了折旧（本书的解读）")
    told("ch40_solow", "按 Penn World Table 10.01，美国每个就业者的实际 GDP")
    said("在刘易斯（W. Arthur Lewis，1915—1991）的模型里，增长的头一个阶段是利润的份额上升",
         *told("ch41_development", "刘易斯（W. Arthur Lewis，1915—1991）"))
    told("ch41_development", "在刘易斯的模型里，增长的头一个阶段是利润的份额上升")
    said("库兹涅茨 1934 年说过，不知道个人收入的分配，就不能衡量经济福利",
         *told("ch02_accounts", "库兹涅茨 1934 年说过，不知道个人收入的分配，就不能衡量经济福利"))
    told("ch16_mercantilism", "新钱先到谁手里，决定了通胀与资产价格上涨的分配后果")
    said("2020 年疫情中向家庭发钱，是\\chref{ch:pandemic}的题目", *told("ch39_consumption", "2020 年疫情中的转移支付"))


def takeaways(F, Y, Q):
    said("\\item 库兹涅茨 1954 年问", F["kz_address"][1])
    said("小额转移的季度边际消费倾向约为 25\\%", F["kmv_mpc25"][0])


def ending(F, Y, Q):
    # back to the opening: Kuznets in Detroit
    say("库兹涅茨在底特律说，美国的储蓄几乎都在收入最高的一成手里。储蓄若多于国内的投资，多出来的部分就流到国外（本书的解读）。")
    has("kz_twothirds", "in the United States", "top decile comes close to accounting for all of it")
    say("储蓄率升得更快，顺差来自储蓄跑赢了投资")
    told("ch62_moderation", "中国的顺差来自储蓄跑赢了投资")
    said("\\chref{ch:moderation}讲过，中国的投资率在 2000 年代节节上升，储蓄率升得更快",
         told("ch62_moderation", "中国的投资率在 2000 年代节节上升，危机时超过 45\\%，储蓄率升得更快")[0])
    said("\\chref{ch:transition}讲过，中国从 1994 年起实行以市场供求为基础的、有管理的浮动汇率",
         told("ch59_transition", "从 1994 年 1 月 1 日起实现汇率并轨")[0])
    told("ch59_transition", "实行以市场供求为基础的、单一的、有管理的浮动汇率制")


def headings(F, Y, Q):
    for s in ("当时的世界", "两类家庭", "HANK 的分解", "长期的不平等", "不平等、需求与利率", "争论", "今天还剩什么"):
        say(f"\\section{{{s}}}")
    for s in ("两类家庭够用吗", "$r>g$能解释不平等吗"):
        say(f"\\subsubsection{{{s}}}")


# ---------------------------------------------------------------------------------------------------
# 6. The figures (figsrc/fig_ch71.py imports these)
def shares_panel() -> dict:
    """fig:het_hank (a): the direct effect's share of the consumption response, per cent: RANK and TANK (Lambda 0.3) at
    impact by eq. (8) with the example's parameters; Kaplan, Moll and Violante's HANK and the one-asset model of
    sequence-jacobian over the first year."""
    F = facts()
    rho, eta, lam = F["kmv_99"][0] / 100, F["kmv_eta"][0], F["kmv_03"][0]
    return {"labels": ["RANK", "TANK", "HANK (KMV)", "HANK (SSJ)"], "impact": [True, True, False, False],
            "share": [100 * tank_direct(0, rho, eta), 100 * tank_direct(lam, rho, eta), F["kmv_20"][0],
                      100 * year_shares(hank(*GRID))["r"]]}


def quarters_panel(n: int = 12) -> dict:
    """fig:het_hank (b): the change of consumption (percentage points of steady-state consumption) and its four parts,
    quarters 0 .. n-1."""
    h = hank(*GRID)
    c = h["ss"]["C"]
    return {"q": np.arange(n), "total": 100 * h["d"]["C"][:n] / c,
            **{k: 100 * h["part"][k][:n] / c for k in ("r", "w", "Tax", "Div")}}


def top10_panel() -> dict:
    """fig:het_top10: the top decile's share (per cent) of the United States, the United Kingdom and France."""
    d = top10()
    return {"years": list(d.index), **{c: 100 * d[c].to_numpy() for c in ("us", "uk", "fr")}}


def figures_data() -> None:
    a = shares_panel()
    assert a["share"] == sorted(a["share"], reverse=True) and round(a["share"][0]) == 99 and a["share"][2] == 20
    b = quarters_panel()
    s = b["r"] + b["w"] + b["Tax"] + b["Div"]
    assert np.max(np.abs(s - b["total"])) < 2e-4 and (b["total"][:11] > 0).all() and abs(b["total"][11]) < 1e-3
    assert b["r"][0] > 0 and (b["r"][2:] < 0).all() and (b["Div"] < 0).all()
    c = top10_panel()
    assert c["years"] == list(range(1900, 2011, 10))
    print("ok the data of the figures")


# ---------------------------------------------------------------------------------------------------
# 7. The book
# the life dates other chapters give (checked there against their records): words, chapter
OTHER_LIVES = [("Simon Kuznets，1901—1985", "ch39_consumption"), ("Lawrence H. Summers，1954 年生", "ch70_stagnation"),
               ("N. Gregory Mankiw，1958 年生", "ch54_newkeynesian"), ("James Tobin，1918—2002", "ch39_consumption"),
               ("Irving Fisher，1867—1947", "ch25_wicksell"), ("Karl Marx，1818—1883", "ch22_marx"),
               ("Ben Bernanke，1953— ", "ch28_depressionus"), ("W. Arthur Lewis，1915—1991", "ch41_development")]
# what other chapters tell: (words of this chapter, chapter where it is told, words there)
EVENTS = [(GUIDE, "ch70_stagnation", GUIDE),
          ("2001 年的退税寄到以后，反应最大的是流动资产少、收入低的家庭", "ch39_consumption", "反应最大的是流动资产少、收入低的家庭"),
          ("资本收入与财富多的人份额上升，储蓄倾向随之提高", "ch70_stagnation", "资本收入与财富多的人份额上升，储蓄倾向随之提高"),
          ("家庭的财富只取决于政府支出的现值，与税在哪一期征无关", "ch50_budget", "家庭的财富只取决于政府支出的现值，与税在哪一期征无关"),
          ("1700—1800 年英格兰的人均收入增加了，工资却没有", "ch21_divergence", "1700—1800 年英格兰的人均收入增加了，工资却没有"),
          ("他把这几十年叫作恩格斯停顿", "ch22_marx", "Allen 把工资停滞的那几十年叫作\\textbf{恩格斯停顿}"),
          ("美国劳动报酬占 GDP 的份额 1950 年约 63\\%", "ch40_solow", "劳动报酬占 GDP 的份额 1950 年约 63\\%"),
          ("增长的头一个阶段是利润的份额上升", "ch41_development", "增长的头一个阶段是利润的份额上升"),
          ("不知道个人收入的分配，就不能衡量经济福利", "ch02_accounts", "不知道个人收入的分配，就不能衡量经济福利"),
          ("新钱先到谁手里，决定了通胀与资产价格上涨的分配后果", "ch16_mercantilism", "新钱先到谁手里，决定了通胀与资产价格上涨的分配后果"),
          ("中国的投资率在 2000 年代节节上升", "ch62_moderation", "中国的投资率在 2000 年代节节上升"),
          ("顺差来自储蓄跑赢了投资", "ch62_moderation", "中国的顺差来自储蓄跑赢了投资"),
          ("以市场供求为基础的、有管理的浮动汇率", "ch59_transition", "以市场供求为基础的、单一的、有管理的浮动汇率制"),
          (NEXT, "ch72_chinacredit", "\\guidequestion{" + NEXT + "}")]
# the chapters this chapter names, with their files
LATER = {"ch:consumption": "ch39_consumption", "ch:consensus": "ch55_consensus", "ch:stagnation": "ch70_stagnation",
         "ch:budget": "ch50_budget", "ch:divergence": "ch21_divergence", "ch:marx": "ch22_marx",
         "ch:chinacredit": "ch72_chinacredit", "ch:solow": "ch40_solow", "ch:development": "ch41_development",
         "ch:accounts": "ch02_accounts", "ch:mercantilism": "ch16_mercantilism", "ch:pandemic": "ch73_pandemic",
         "ch:moderation": "ch62_moderation", "ch:transition": "ch59_transition"}
# the chapters that point here
POINTERS = ("ch02_accounts", "ch16_mercantilism", "ch21_divergence", "ch22_marx", "ch39_consumption", "ch40_solow",
            "ch41_development", "ch73_pandemic", "parts")
# the persons of this chapter with their dates: their first mention (as a person) gives them
PERSONS = (("库兹涅茨", "库兹涅茨（Simon Kuznets，1901—1985）"), ("萨默斯", "萨默斯（Lawrence H. Summers，1954 年生）"),
           ("曼昆", "曼昆（N. Gregory Mankiw，1958 年生）"), ("托宾", "托宾（James Tobin，1918—2002）"),
           ("费雪", "费雪（Irving Fisher，1867—1947）"), ("皮凯蒂", "皮凯蒂（Thomas Piketty，1971 年生）"),
           ("马克思", "马克思（Karl Marx，1818—1883）"), ("伯南克", "伯南克（Ben Bernanke，1953— ）"),
           ("刘易斯", "刘易斯（W. Arthur Lewis，1915—1991）"))


def book(F, Q):
    """Life dates and what other chapters tell."""
    t = tex_text()
    for words, ch in OTHER_LIVES:
        assert words in t and words in chapter(ch), (words, ch)
    has("loc_kuznets", "Kuznets, Simon, 1901-1985"), has("loc_bernanke", "(b. 12-13-53)")
    has("loc_piketty", "1971-05-07")
    for here, ch, there_ in EVENTS:
        assert here in t, here
        assert there_ in chapter(ch), (ch, there_)
    assert chapter("ch70_stagnation").rstrip().endswith(GUIDE)
    named = set(re.findall(r"\\chref\{(ch:[^}]+)\}", t)) | set(re.findall(r"\\nameref\{(ch:[^}]+)\}", t))
    assert named == set(LATER), sorted(named ^ set(LATER))
    for label, ch in LATER.items():
        assert f"\\label{{{label}}}" in (ROOT / "zh" / f"{ch}.tex").read_text(encoding="utf-8"), (label, ch)
    for ch in POINTERS:
        assert re.search(r"\\(?:chref|ref|nameref)\{ch:heterogeneity\}", chapter(ch)), ch
    body = t[t.index("\\end{chapterguide}"):]
    for name, words in PERSONS:
        assert body.count(words) == 1, name
        first = re.search(name, body).start()
        assert first == body.index(words) + words.index(name), name          # the first mention gives the dates
    print(f"ok {len(OTHER_LIVES)} persons of other chapters, {len(EVENTS)} statements of other chapters, "
          f"{len(LATER)} other chapters named, {len(POINTERS)} chapters point here, {len(PERSONS)} persons first named "
          f"with their dates")


# the bibliography item of each document of the snapshot
ITEM_OF = {"kuz55_71": "kuznets1955", "pk15aer_71": "piketty2015aer", "pk15jep_71": "piketty2015jep",
           "kmv18_71": "kmv2018", "kv18_71": "kv2018", "kvw14_71": "kvw2014", "dg24_71": "dg2024",
           "rog15_71": "rognlie2015", "ar15_71": "ar2015", "pyz17_71": "pyz2017", "xref_pyz71": "pyz2017",
           "auc19_71": "auclert2019", "xref_auclert71": "auclert2019", "bern15c_71": "bernanke2015c",
           "loc_piketty71": "loc71"}
DATA_ITEMS = {"piketty9_71": "piketty2014data"}
OWN = set(ITEM_OF.values()) | set(DATA_ITEMS.values()) | {"ssj2022"}
# the works of other chapters' blocks this chapter cites
OTHERS = {"loc39", "loc28"}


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


def pages(src: str, pattern: str) -> str:
    ps = []
    for r in _own().itertuples():
        if r.file == src:
            m_ = re.fullmatch(pattern, r.juan)
            if m_:
                ps.append(int(m_.group(1)))
    return runs(ps)


def page_list(src: str) -> str:
    """What the bibliography says of the pages of a document."""
    if src in UNNUMBERED:
        return f"PDF 第 {pages(src, r'PDF p. (\d+)')} 页"
    off = OFFSETS[src]
    if src == "kuz55_71":
        tail = "PDF 第 1 页即第 1 页，第 2、3 页是插页，此后印刷页码 = PDF 页码 − 2"
    else:
        tail = f"印刷页码 = PDF 页码 {'+' if off >= 0 else '−'} {abs(off)}"
    return (f"第 {pages(src, r'p\. (\d+) \(PDF p\. \d+\)')} 页（PDF 第 {pages(src, r'p. \d+ \(PDF p. (\d+)\)')} 页；"
            f"{tail}）")


@lru_cache(maxsize=None)
def block() -> tuple[str, dict[str, str], dict[str, str]]:
    """The bibliography block of Chapter 71, its items and all items of the bibliography."""
    bib = (ROOT / "references_zh.tex").read_text(encoding="utf-8")
    start = bib.index("% ---- 第 71 章")
    following = re.search(r"^% ---- 第 \d+ 章", bib[start + 1:], re.MULTILINE)
    end = start + 1 + following.start() if following else bib.index("\\end{thebibliography}")
    text = bib[start:end]
    assert bib.index("% ---- 第 70 章") < start
    items = {m_.group(1): m_.group(2) for m_ in re.finditer(r"\\bibitem\{([^}]+)\}(.*)", text)}
    allitems = {m_.group(1): m_.group(2) for m_ in re.finditer(r"\\bibitem\{([^}]+)\}(.*)", bib)}
    keys = re.findall(r"\\bibitem\{([^}]+)\}", bib)
    assert len(keys) == len(set(keys)), "a key is used twice"
    # a % in a URL must be written \% (the EPUB builder strips comments)
    for k, body in items.items():
        assert not re.search(r"(?<!\\)%", body), k
    return text, items, allitems


def unescape(s: str) -> str:
    return re.sub(r"\\([$%&_#~])", r"\1", re.sub(r"\\url\{([^}]*)\}", r"\1", s)).replace("--", "-")


def witnesses(F, Q):
    """The licences and the bibliography block of the chapter."""
    m = meta()
    lic = m["license"]
    for words in ("Articles in copyright, read to verify", "No figure, chart or table of any source is reproduced",
                  "No row quotes an e-mail address, a telephone number"):
        assert words in lic, words
    assert "@" not in str(m) and "@" not in str(load_snapshot(TOP10)[1])
    text, items, allitems = block()
    assert FETCH in unescape(text)
    for n in ("heterogeneity\\_facts", "heterogeneity\\_top10", *(k.replace("_", "\\_") for k in REUSED)):
        assert n in text, n
    assert f"共 {len(items)} 条" in text
    assert set(items) == OWN, sorted(set(items) ^ OWN)
    for key in OWN - {"piketty2014data", "ssj2022", "loc71"}:
        assert "正文里的中文是本书的翻译" in items[key], key
    # every document is named by its URL and SHA-256
    for key, s in m["sources"].items():
        body = allitems[ITEM_OF[key]]
        assert unescape(s["url"]) in unescape(body), key
        assert s["sha256"] in body, key
    for doc, d in load_snapshot(TOP10)[1]["documents"].items():
        body = allitems[DATA_ITEMS[doc]]
        assert unescape(d["url"]) in unescape(body) and d["sha256"] in body, doc
    # the pages of each work, as the snapshot's rows have them
    for src in (*OFFSETS, *UNNUMBERED):
        want = page_list(src)
        assert want in allitems[ITEM_OF[src]], (src, want)
    # the package: its version, licence and the change of the grids
    lic_file = [f for f in md.files("sequence-jacobian") if str(f).endswith("LICENSE")][0]
    lt = lic_file.read_text()
    assert lt.startswith("MIT License") and "Copyright (c) 2022 Sequence-Jacobian Team" in lt
    for words in ("sequence-jacobian 1.0.0", "MIT 许可证", "Copyright (c) 2022 Sequence-Jacobian Team",
                  "nS = 2、nA = 10", "nS = 7、nA = 500", "10.3982/ECTA17434", "numba 0.68.1"):
        assert words in items["ssj2022"], words
    req = (ROOT / "requirements.txt").read_text(encoding="utf-8")
    assert "sequence-jacobian==1.0.0" in req and "numba==0.68.1" in req
    assert md.version("numba") == "0.68.1"
    # the other chapters' items say what this chapter uses
    for item in OTHERS:
        assert "第 71 章另用" in allitems[item], item
    cited = {k.strip() for c in re.findall(r"\\cite\{([^}]+)\}", tex_text()) for k in c.split(",")}
    assert cited <= set(allitems), sorted(cited - set(allitems))
    own = set(items)
    others = cited - own
    assert others == OTHERS, sorted(others ^ OTHERS)
    assert own <= cited, sorted(own - cited)
    print(f"ok {len(cited)} works cited, {len(items)} in the bibliography block of Chapter 71")


MARKERS = {"本书的解读": 30, "本书的计算": 15, "本书的推导": 1, "本书的概括": 11, "本书的设定": 5, "本书的核对": 7}
KEY_TERMS = (("代表性家庭", "representative agent"),
             ("异质主体新凯恩斯模型", "Heterogeneous Agent New Keynesian，HANK"),
             ("手停口停", "hand-to-mouth"), ("富裕的手停口停", "wealthy hand-to-mouth"),
             ("两类家庭新凯恩斯模型", "Two-Agent New Keynesian，TANK"),
             ("直接效应", "direct effects"), ("间接效应", "indirect effects"), ("再分配渠道", "redistribution channel"))


def counts() -> None:
    """The editor's limits: “不能” at most about ten; the forbidden words; the two debates left open; the boxes."""
    t = tex_text()
    main_ = re.sub(r"\\begin\{deeper\}\[史料说明\].*?\\end\{deeper\}", "", t, flags=re.DOTALL)
    n = t.count("不能")
    print(f"ok “不能” {n} times")
    assert n <= 10, n
    for words in ("没能取得", "没有取得", "没有读到", "没有读", "无法访问", "只读到"):
        assert words not in main_, words                                      # only in the 史料说明
    narrative = re.sub(r"“[^”]*”", "", t)
    for bad in ("这一节回答", "不是因为", "详见", "\\textsc", "\\underline", "\\clearpage", "值得注意", "如前所述"):
        assert bad not in narrative, bad
    assert not re.search(r"(?<![意看])见\\(?:chref|secref|figref|tabref|exref|eqref)", t)
    assert "图~\\ref" not in t                                   # figures by \figref
    # pointers to other chapters only as "X 是\chref{…}的题目" or "\chref{…}讲过"
    for m_ in re.finditer(r"\\chref\{[^}]+\}", main_):
        after = main_[m_.end():m_.end() + 8]
        before = main_[max(0, m_.start() - 12):m_.start()]
        ok = (after.startswith("讲过") or after.startswith("的") or after.startswith("讲的") or after.startswith("\\enspace")
              or before.endswith("按") or "是" in before[-2:])
        assert ok, main_[max(0, m_.start() - 20):m_.end() + 12]
    # documents are not the subjects of sentences: the author is named
    for bad in ("报告说", "演讲说", "演说说", "论文说", "书里说", "表说", "表注说", "注说", "网页说", "备忘录说", "新闻稿说",
                "记录说", "讲话说", "摘要说", "讲稿说", "综述说", "文档说", "工作簿说", "脚注说", "手册说", "声明说",
                "信说", "评述说", "公报说", "序言说", "法令说", "决定说", "通知说", "文章说", "统计说", "计划说",
                "数据显示", "调查显示", "正文说", "演讲里写", "条约说", "年报说", "报告提出", "法令要求", "报告用",
                "大事记说", "幻灯片说", "演示文稿说", "证词说", "数据就是", "方案说", "要旨说", "调查说", "年表说",
                "指引说", "专栏说", "工作论文说", "稿子说", "辞说", "纪要说", "评估说", "检讨说", "问答说", "勘误说",
                "图注说", "回应说", "评论说明", "表里说", "判决说", "裁决说", "记者会说", "模型显示", "博客说",
                "工作簿给", "论文估计", "图显示", "统计量表明", "数据表明"):
        assert bad not in t, bad
    # the book does not invent a reply for either side of a debate
    for bad in ("的一方可以说", "一方可以回应", "可以这样回应"):
        assert bad not in t, bad
    frame = re.compile(r"按[^，。；“”]{0,40}?的(?:说法|转述|解释|估计|叙述|描述|判断|概括|统计|数|记录|计算|整理|表|指数|数据库|定义|分类|综述|数据|区分|说明|模型|汇率|大事记|写法|日平均|月平均|口径|资产负债表|年表|模拟|设定|参数|预计|月度数据|整数|序列|工作簿|名义 GDP)")
    for s in re.split(r"(?<=[。？！])|\n", re.sub(r"“[^”]*”", "“”", main_)):
        assert len(frame.findall(s)) <= 1, s
    # the two debates are left open, each side with its own reply
    part = main_[main_.index("\\section{争论}"):main_.index("\\section{今天还剩什么}")]
    debates = re.split(r"\\subsubsection\{[^}]*\}", part)[1:]
    assert len(debates) == 2
    for d in debates:
        assert re.search(r"至今没有定论。\s*$", d.rstrip()), d[-120:]
        assert "各有回应" in d
    for words, k in MARKERS.items():
        assert t.count(words) == k, (words, t.count(words))
    for s in re.split(r"(?<=[。？！])|\n", re.sub(r"“[^”]*”", "“”", main_)):
        if s.startswith("\\guideprereq{"):                     # the list of earlier chapters
            continue
        if s.startswith("\\cmprow{"):
            assert all(cell.count("；") <= 1 for cell in s.split("}{")), s
            continue
        assert s.count("；") <= 1, s
    assert t.count("\\begin{compare}") == 2 and t.count("\\begin{case}") == 1 and t.count("\\begin{pitfall}") == 0
    assert t.count("\\cmpsum{") == 2
    # each compare box is followed by its "% 据:" line
    raw = TEX.read_text(encoding="utf-8")
    assert len(re.findall(r"\\end\{compare\}\n% 据: ", raw)) == 2
    assert t.count("\\begin{deeper}[史料说明]") == 1 and t.count("\\begin{deeper}") == 1
    assert t.count("\\begin{keyeq}") == 1 and t.count("\\begin{equation}") == 0 and t.count("\\begin{align}") == 0
    assert t.count("\\begin{example}") == 3 and t.count("\\fig{") == 2 and t.count("\\begin{table}") == 0
    for label in ("fig:het_hank", "fig:het_top10"):
        assert f"{{{label}}}" in t, label
    assert "\\figref{fig:het_top10}" in t
    for label in ("ex:heterogeneity-tank", "ex:heterogeneity-hank", "ex:heterogeneity-rg"):
        assert f"\\label{{{label}}}" in t and f"\\exref{{{label}}}" in t, label
    # the case box is outside the US and the UK
    case = t[t.index("\\begin{case}"):t.index("\\end{case}")]
    assert "中国" in case[:40]
    # one letter, one meaning: rho the discount rate (Piketty's theta), eta the decay, Lambda the spenders, gamma the
    # curvature, sigma the elasticity of intertemporal substitution, beta the capital-output ratio
    assert "\\theta" in t and t.count("\\theta") == 1 and "\\delta" not in t and "\\lambda" not in t
    assert "$\\gamma$是效用函数的曲率" in t and "跨期替代弹性$\\sigma$" in t and "$\\beta$是资本与产出之比" in t
    # the key terms are bold with their English name at first use (headings and the guide aside)
    body = t[t.index("\\end{chapterguide}"):]
    body = re.sub(r"\\(?:sub)*section\{[^}]*\}", lambda m_: " " * len(m_.group(0)), body)
    for term, en in KEY_TERMS:
        bold = f"\\textbf{{{term}}}（{en}）"
        assert t.count(bold) == 1, bold
        assert body.index(term) == body.index(bold) + len("\\textbf{"), term
    print("ok " + "，".join(f"{w_} {t.count(w_)}" for w_ in MARKERS))


def main() -> None:
    df = _rows()
    F, Y, Q = facts(), years(), quotes()
    check_readings(df)
    check_text(df)
    check_data()
    example_tank(F)
    example_hank(F)
    example_rg(F)
    for part in (guide, opening, world, tank, hank_section, longrun, china_case, demand, debate, sources_box, legacy,
                 takeaways, ending, headings):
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
