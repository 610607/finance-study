"""Chapter 73 (疫情冲击与财政应对): every number and every quotation in zh/ch73_pandemic.tex.

    python3 checks/check_ch73.py

Inputs:
  pandemic_facts   quotations of the chapter's sources with their page: Powell's press conference call of 15 March
                   2020 and press conference of 17 March 2021; the FOMC statement of 15 March 2020 and the Federal
                   Reserve's release of 23 March 2020; the ECB's releases of 18 March, 4 June and 10 December 2020;
                   the Bundestag's report of its sitting of 13 March 2020 and its research service's note on
                   short-time work (6 May 2020); Public Laws 116-136 (CARES Act) and 117-2 (American Rescue Plan
                   Act); Guerrieri, Lorenzoni, Straub and Werning (September 2021); Giupponi, Landais and Lapeyre
                   (JEP 2022); Barrero, Bloom and Davis (BPEA Summer 2020) with Abraham's comment and the general
                   discussion; Coibion, Gorodnichenko and Weber (IZA DP 13604); Blanchard's PIIE blog of 18 February
                   2021; the FRBSF Economic Letters 2021-27 and 2022-07; two Library of Congress authority records.
                   data/fetch/verify_web_quotes.py checks the quotations; data/fetch/pandemic73.py fetches the
                   documents and checks each quotation of a PDF on its page
  pandemic_series  BEA (personal income and its parts, saving rate, real GDP), Eurostat (unemployment rates of the
                   United States, Germany and Japan; real GDP of Germany and the euro area), the Bundesagentur's
                   short-time work, the Treasury's fiscal years (data/fetch/pandemic_series.py)
  zlb_policy       (Chapter 66) central bank total assets, per cent of GDP (BIS)
  zh/...           the statements of other chapters that this chapter repeats (EVENTS, told()); the chapters that
                   point here (POINTERS)

This script

1. reads the numbers of every row of pandemic_facts from its quotation by the rules of READINGS (or every figure,
   ALL) and compares them with the value column;
2. finds every “…” of the text among the renderings of TRANSLATIONS;
3. checks each number of the text with said(): the phrase is in the text and each number is the value of a row, a
   number another chapter prints, a value of the data or a result of the book's examples; every Arabic number of the
   text must lie in a phrase said() read (coverage()); every chain a = b of plain arithmetic in the text's math holds
   (arithmetic());
4. checks the three examples (the natural rate of Guerrieri, Lorenzoni, Straub and Werning's model; the rebates of
   2020 and 2021; Blanchard's arithmetic), the data of the figures (figsrc/fig_ch73.py imports them from here), the
   life dates, what other chapters tell, the licences and the bibliography block;
5. lists the rows no "% 据:" anchor of the text names (common.anchors).

Set CH73_TEX to a scratch copy of the chapter to run the checks on it (mutation tests).
"""
from __future__ import annotations
import datetime as dt
import math
import os
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

import pandas as pd

from common import ROOT, anchors, load_snapshot, quoted

TEX = Path(os.environ.get("CH73_TEX", ROOT / "zh" / "ch73_pandemic.tex"))   # a scratch copy for mutation tests
GUIDE = "经济被人为按下暂停键时，宏观政策该做什么？"                              # Chapter 72's last words
NEXT = "为什么几乎所有央行都晚了一步？"                                        # Chapter 74's guide question
FETCH = "data/fetch/pandemic73.py"
FETCH_SERIES = "data/fetch/pandemic_series.py"
SNAP = "pandemic_facts"
SERIES = "pandemic_series"


# ---------------------------------------------------------------------------------------------------
# Loaders
@lru_cache(maxsize=None)
def _rows() -> pd.DataFrame:
    df, m = load_snapshot(SNAP, dtype=str, keep_default_na=False)
    assert 73 in m["used_in"] and m["fetch"] == FETCH
    assert df["id"].is_unique, df["id"][df["id"].duplicated()].tolist()
    return df.assign(snapshot=SNAP)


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
# The data: BEA, Eurostat, the Bundesagentur, the Treasury; the BIS (Chapter 66)
@lru_cache(maxsize=None)
def _series() -> pd.DataFrame:
    df, m = load_snapshot(SERIES)
    assert 73 in m["used_in"] and m["fetch"] == FETCH_SERIES and m["retrieved"] == "2026-12-17"
    assert "@" not in str(m)
    for words in ("A065RC (Equals: Personal income, table 2.6 line 1)", "A034RC (line 3)",
                  "A063RC (Government social benefits to persons, line 17)", "W825RC (Unemployment insurance, line 21)",
                  "W827RC (Other, line 23)", "A072RC (Personal saving as a percentage of disposable personal income",
                  "A191RX (Gross domestic product, millions of chained 2017 dollars", "A191RL (per cent change at an "
                  "annual rate", "une_rt_m, seasonally adjusted, total, percentage of the labour force",
                  "namq_10_gdp, chain-linked volumes (2010), million euro, seasonally and calendar adjusted",
                  "kug_workers (Tabelle 2, 'Kurzarbeit (Summe aller Anspruchsgrundlagen)', Kurzarbeiter)",
                  "kug_fte (the same table, Beschäftigungsäquivalent)",
                  "kug_rate (Tabelle 9, konjunkturelle Kurzarbeiterquote"):
        assert words in m["series"], words
    for words in ("may be used or reproduced without specific permission", "is authorised provided the source is "
                  "acknowledged", "Daten und Tabellen dürfen uneingeschränkt verwendet werden",
                  "Eigene Berechnungen sind erlaubt, jedoch als solche kenntlich zu machen",
                  "The data is offered free, without restriction"):
        assert words in m["license"], words
    for words in ("Fiscal years end on 30 September", "Eurostat's US unemployment rate for April 2020 is 14.8, BLS's "
                  "first-published 14.7", "Kurzarbeiter in Tabelle 2 sum all kinds of short-time work",
                  "the Kurzarbeiterquote of Tabelle 9 is the cyclical kind only",
                  "Erstellungsdatum 19.11.2026, Datenstand November 2026"):
        assert words in m["notes"], words
    return df


def series(name: str, country: str = "US") -> pd.Series:
    d = _series()
    s = d[(d["series"] == name) & (d["country"] == country)].set_index("period")["value"].astype(float)
    assert len(s) and s.index.is_unique, (name, country)
    return s


@lru_cache(maxsize=None)
def assets() -> pd.DataFrame:
    """Central bank total assets, per cent of GDP, by quarter; columns US, XM, JP, GB."""
    df, m = load_snapshot("zlb_policy")
    assert 73 in m["used_in"] and 66 in m["used_in"] and m["fetch"] == "data/fetch/zlb66.py"
    assert "assets: central bank total assets, percentage of GDP, quarterly" in m["series"]
    a = df[df["series"] == "assets"]
    return a.pivot(index="period", columns="country", values="value").astype(float)


def growth(a: float, b: float) -> float:
    """Per cent change from a to b."""
    return 100 * (b / a - 1)


def first_back(s: pd.Series, base: str) -> str:
    """The first period after base in which the series is back at its level of base."""
    return next(p for p in s.index if p > base and s[p] >= s[base])


WINDOW = ("2020-03", "2023-12")            # the months of the unemployment panel after February 2020


def peak(s: pd.Series) -> float:
    return s.loc[WINDOW[0]:WINDOW[1]].max()


def check_data() -> None:
    for c in ("US", "DE", "JP"):
        u = series("unemp", c)
        assert u.index[0] == "2019-01" and u.index[-1] == "2026-10", c
    us = series("unemp", "US")
    assert us.loc[WINDOW[0]:WINDOW[1]].idxmax() == "2020-04"
    assert "2025-10" not in us.index                         # Eurostat has no US rate for October 2025
    k = series("kug_workers", "DE")
    assert k.index[0] == "2008-01" and k.index[-1] == "2026-05"
    assert k.loc["2008-01":"2026-05"].idxmax() == "2020-04" and k.loc["2008-01":"2019-12"].idxmax() == "2009-05"
    m = series("fy_deficit")
    assert list(m.index) == [str(y) for y in range(2019, 2027)]
    for name in ("income", "wages", "benefits", "benefits_oth", "saving_rate"):
        s = series(name)
        assert s.index[0] == "2019-01" and s.index[-1] == "2026-10", name
    for c in ("US", "DE", "EA20"):
        g = series("gdp_real", c)
        assert g.index[0] == "2019-Q1" and g.index[-1] == "2026-Q3", c
    # receipts minus outlays is the deficit
    r, o = series("fy_receipts"), series("fy_outlays")
    assert all(abs(o[y] - r[y] - m[y]) < 0.01 for y in m.index)
    a = assets()
    assert a.loc["2019-Q4"].notna().all() and a.loc["2020-Q4"].notna().all()
    print(f"ok the data: unemployment to {us.index[-1]}, short-time work {k.index[0]}..{k.index[-1]}, "
          f"fiscal years {m.index[0]}..{m.index[-1]}")


# ---------------------------------------------------------------------------------------------------
# 1. Readings of the quotations
FIGURES = re.compile(r"((?<![\w)%.,])[-−])?(\d[\d,]*(?:\.\d+)?|\.\d+)")


def figure(s: str) -> float:
    """'7,170', '.27', '-0.4', '−0.75' and full-width digits."""
    return float(unicodedata.normalize("NFKC", s).replace(",", "").replace("−", "-"))


WORDS = {"three": 3, "four": 4, "ten": 10, "zehn": 10, "vierten": 4, "siebten": 7}
HOW = {"num": figure,
       "de": lambda w: float(w.replace(".", "").replace(",", ".")),     # German: '751.000', '10,1'
       "word": lambda w: float(WORDS[w])}
# id -> [(phrase, how)], in order. A phrase 'context|word' is searched from the end of the previous match and read from
# `word`. The rows that neither READINGS nor ALL names read nothing.
READINGS: dict[str, list[tuple[str, str]]] = {
    'bt_10pct': [('nur |zehn', 'word')],
    'wd_usual': [('zwischen |100.000', 'de'), ('und |200.000', 'de')],
    'wd_2009': [('Mai |2009', 'num'), ('etwa |1,4', 'de')],
    'wd_third': [('mindestens |zehn', 'word')],
    'wd_751': [('rund |751.000', 'de'), ('bis zu |10,1', 'de')],
    'wd_33': [('Krisenjahr |2009', 'num'), ('bei |3,3', 'de')],
    'wd_raise': [('ab dem |vierten', 'word'), ('auf |70', 'num'), ('beziehungsweise |77', 'num'),
                 ('ab dem |siebten', 'word'), ('auf |80', 'num'), ('beziehungsweise |87', 'num')],
    'arp_6428b': [('6428B. |2021', 'num')],                                # not the 6428 of the section's number
    'bbd_hires': [('caused |three', 'word'), ('to |four', 'word'), ('every |ten', 'word'), ('March |1', 'num'),
                  ('mid-May |2020', 'num')],
}
# the rows that read every figure they print
ALL = ('pc_cut', 'pc_u35', 'fed_0315', 'fed_buy', 'fed_300', 'ecb_750', 'ecb_end20', 'ecb_1350', 'ecb_1850',
       'ecb_2022', 'bt_date', 'bt_2021', 'bt_erfahrung', 'wd_no', 'wd_rate', 'wd_vo', 'wd_sectors', 'cares_date',
       'cares_ppp', 'cares_fpuc', 'cares_july', 'cares_6428', 'cares_1200', 'cares_500', 'cares_5pct', 'cares_150k',
       'cares_112k', 'cares_75k', 'arp_name', 'arp_date', 'arp_fpuc', 'arp_1400', 'arp_dep', 'glsw_version',
       'glsw_rowe', 'glsw_mult1', 'glsw_mu', 'glsw_relax', 'gll_jep', 'gll_ui', 'gll_stw', 'gll_600', 'gll_sure',
       'gll_cost', 'gll_italy', 'gll_27', 'bbd_bpea', 'bbd_600', 'cgw_no', 'cgw_15', 'cgw_40', 'cgw_3352', 'cgw_3030',
       'cgw_sample', 'bl_title', 'bl_date', 'bl_gap', 'bl_680', 'bl_28', 'bl_16', 'bl_m', 'bl_formula', 'bl_mean',
       'bl_range', 'bl_15', 'bl_05', 'bl_slope', 'bl_125', 'bl_60s', 'bl_6167', 'pc21_u', 'pc21_24', 'pc21_bulge',
       'bos_title', 'bos_no', 'bos_03', 'bos_22', 'bos_19', 'bos_anchor', 'bos_farcry', 'jl_no', 'jl_3', 'jl_u',
       'jl_smaller', 'loc_scholz', 'loc_scholz_born', 'loc_heil_born', 'cares_8wk', 'cares_349', 'cares_pua',
       'cares_39', 'arp_sept6', 'glsw_fade', 'gll_25states', 'gll_us1060', 'bl_x3', 'bl_03', 'bl_okun', 'bl_natural',
       'bl_desirable', 'abr_ppp', 'abr_dec31', 'abr_flat', 'arp_joint', 'cares_payroll', 'fed_esf', 'bbd_329',
       'wd_cabinet', 'wd_50', 'gll_great', 'cares_2201', 'cares_2104', 'cares_1107', 'bl_cea', 'bl_cbo17', 'bl_q4',
       'bl_sum', 'wd_0809', 'wd_0426', 'cgw_july', 'gll_april', 'bl_nakamura', 'bl_pot1', 'bl_kennedy',
       'loc_heil_src', 'bl_jan20', 'beaeff_title', 'beaeff_date', 'bos_core', 'jl_diverge')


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


N_QUOTED = 139
# printed page = PDF page + offset; the abstract of the IZA paper is unnumbered
OFFSETS = {"pc20_73": 0, "btwd20_73": 0, "cares_73": 280, "arp_73": 2, "glsw21_73": 0, "gll22_73": 27,
           "bbd20_73": 328, "bbdc20_73": 371, "cgw20_73": -2, "pc21_73": 0, "bos21_73": 0, "jlnr22_73": 0,
           "beaeff21_73": 0}
WEB = ("fed0315_73", "fed0323_73", "ecb0318_73", "ecb0604_73", "ecb1210_73", "bt0313_73", "blanchard21_73")
RECORDS = {"loc_scholz73": "authority record", "loc_heil73": "authority record"}
# the BEA table prints no page numbers
SPECIAL = {"cgw20_73": "abstract (PDF p. 3)", "beaeff21_73": "PDF p. 1"}


def check_readings(df: pd.DataFrame) -> None:
    src = meta()["sources"]
    n = 0
    for r in df.itertuples():
        assert r.quote, f"{r.id}: no quotation"
        assert "@" not in r.quote + r.note, f"{r.id}: an e-mail address"
        for bad in ("We thank", "wish to thank", "would like to thank", "grateful", "Tel.", "Fax", "Acknowledg",
                    "ACKNOWLEDG", "Contact", "email", "e-mail", "Email", "Department of Econ", "University of",
                    "Correspondence", "Conflict of Interest", "CONFLICT", "Reprint", "reprint", "PROD",
                    "Corresponding"):
            assert bad not in r.quote, (r.id, bad)                       # no contact or acknowledgement line
        vals = [float(x) for x in r.value.split(";")] if r.value else []
        got = read_text(r.id, " ".join(r.quote.split()))
        n += bool(vals)
        assert [round(g, 6) for g in got] == [round(v, 6) for v in vals], f"{r.id}: read {got}, value column {vals}"
        assert bool(vals) == (r.id in ALL or r.id in READINGS), r.id
    quoted("rows with values, each read from its quotation", n, N_QUOTED)
    assert set(READINGS) <= set(df["id"]) and set(ALL) <= set(df["id"]) and not set(READINGS) & set(ALL)
    assert set(src) == set(df["file"]), sorted(set(src) ^ set(df["file"]))
    assert set(OFFSETS) | set(WEB) | set(RECORDS) == set(src) and not set(OFFSETS) & set(WEB)
    assert all(s.get("user_agent") == "curl/8.5.0" and s["retrieved"] == "2026-12-17" for s in src.values())
    assert all("encoding" not in s for s in src.values())
    # printed pages against PDF pages; the web pages and the records
    for r in df.itertuples():
        fmt = src[r.file]["format"]
        if r.file in WEB:
            assert r.juan == "web page" and fmt == "html", (r.id, r.juan)
            continue
        if r.file in RECORDS:
            assert r.juan == RECORDS[r.file] and fmt == "json", (r.id, r.juan)
            continue
        assert fmt == "pdf", r.id
        if r.juan == SPECIAL.get(r.file):
            continue
        assert r.file != "beaeff21_73", (r.id, r.juan)
        g = re.fullmatch(r"p\. (\d+) \(PDF p\. (\d+)\)", r.juan)
        assert g, (r.id, r.juan)
        printed, pdf = int(g.group(1)), int(g.group(2))
        assert printed == pdf + OFFSETS[r.file], (r.id, r.juan)
        assert r.file != "cgw20_73" or pdf >= 4, r.id
        assert r.file != "gll22_73" or pdf >= 2, r.id                      # page 1 is the repository's cover
    # the versions
    for key, words in (("pc20_73", "(PDF, 21 pages; printed page 'Page N of 21' = PDF page N)"),
                       ("pc20_73", "March 15, 2020"), ("pc21_73", "March 17, 2021"),
                       ("pc21_73", "(PDF, 30 pages; printed page 'Page N of 30' = PDF page N)"),
                       ("fed0315_73", "March 15, 2020"), ("fed0323_73", "March 23, 2020"),
                       ("ecb0318_73", "18 March 2020"), ("ecb0604_73", "4 June 2020"), ("ecb1210_73", "10 December 2020"),
                       ("bt0313_73", "the sitting of 13 March 2020"),
                       ("btwd20_73", "Nr. 05/20, 6 May 2020 (PDF, 2 pages; printed page = PDF page)"),
                       ("cares_73", "134 Stat. 281-615 (GPO PDF, 335 pages; printed page, 134 STAT., = PDF page + 280)"),
                       ("arp_73", "135 Stat. 4-245 (GPO PDF, 243 pages; printed page, 135 STAT., = PDF page + 2)"),
                       ("glsw21_73", "version of September 2021 (first version March 2020)"),
                       ("glsw21_73", "(PDF, 55 pages; printed page = PDF page)"),
                       ("gll22_73", "Journal of Economic Perspectives 36(2), Spring 2022, pp. 29-54"),
                       ("gll22_73", "page 1 is the repository's cover; printed page = PDF page + 27"),
                       ("bbd20_73", "Summer 2020, pp. 329-371 (Brookings PDF, 43 pages; printed page = PDF page + 328)"),
                       ("bbdc20_73", "pp. 372-384 (Brookings PDF, 13 pages; printed page = PDF page + 371)"),
                       ("cgw20_73", "IZA Discussion Paper No. 13604, August 2020"),
                       ("cgw20_73", "the abstract on PDF page 3; printed page = PDF page - 2 from PDF page 4"),
                       ("blanchard21_73", "February 18, 2021"),
                       ("bos21_73", "Economic Letter 2021-27, October 18, 2021 (PDF, 6 pages; printed page = PDF page)"),
                       ("jlnr22_73", "Economic Letter 2022-07, March 28, 2022 (PDF, 6 pages; printed page = PDF page)"),
                       ("beaeff21_73", "release date May 27, 2021 (PDF, 2 pages"),
                       ("beaeff21_73", "no printed page numbers"),
                       ("loc_scholz73", "'Scholz, Olaf, 1958-' (no2009182738)"),
                       ("loc_heil73", "'Heil, Hubertus' (n94111809; the heading has no dates)")):
        assert words in version(key), (key, words)
    print(f"ok {len(df)} rows; {len(READINGS)} read by rules, {len(ALL)} read whole")


# ---------------------------------------------------------------------------------------------------
# 2. The quotations of the text: each “…” is a rendering of words of rows
TRANSLATIONS: dict[str, tuple[str, ...]] = {
    "大家晚上好": ("pc_evening",),
    "我们没有那些工具。": ("pc_notools2",),
    "我们有这方面的经验。": ("bt_erfahrung",),
    "供给创造需求": ("glsw_supply",),
    "做大": ("bl_yellen",),
    "零短时工作": ("wd_null",),
    "主街": ("fed_main",),
}
# the words of the source each rendering renders, in the quotation
KEYWORDS: dict[str, list[str]] = {
    "pc_evening": ["Good evening, everyone."],
    "pc_notools2": ["We don’t have those tools."],
    "bt_erfahrung": ["Und wir haben Erfahrung damit“"],
    "glsw_supply": ["“supply creates demand,”"],
    "bl_yellen": ["“go big”"],
    "wd_null": ["Kurzarbeit null"],
    "fed_main": ["Main Street Business Lending Program"],
}


def tex_text() -> str:
    return "\n".join(l for l in TEX.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("%"))


def text_quotations() -> list[str]:
    """The “…” of the text; the chapter's question (whose “…” is its own) is in the guide, ends the opening and opens
    the last section, and the last words are Chapter 74's question."""
    t = tex_text().rstrip()
    assert t.endswith(NEXT), "the last words are not Chapter 74's question"
    assert t.count(GUIDE) == 3 and "\\guidequestion{" + GUIDE in t and "（本书的概括）。" + GUIDE in t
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
    # at most two quotations a paragraph
    for para in re.split(r"\n\s*\n", tex_text()):
        assert len(re.findall(r"“[^”]*”", para.replace(GUIDE, ""))) <= 2, para[:80]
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


def ones(phrase: str) -> None:
    """A formula whose only figures are ones."""
    found = AMOUNT.findall(mask(phrase))
    assert found and set(found) == {"1"}, (phrase, found)
    said(phrase, *[1] * len(found))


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


N_CHAINS = 17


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
def natural_rate(phi: float, e: float, sigma: float, mu: float) -> float:
    """(1 + r_0) * beta of equation (12) of Guerrieri, Lorenzoni, Straub and Werning: the two factors."""
    return (1 - mu * phi) ** (1 / sigma) * (1 - phi) ** ((1 / sigma) * (sigma - e) / (e - 1))


def threshold(phi: float, e: float, mu: float) -> float:
    """The right side of condition (13): the natural rate falls iff sigma exceeds it."""
    return e + (1 - e) * math.log(1 - mu * phi) / math.log(1 - phi)


def example_rate(F) -> None:
    """The natural rate in the model of Guerrieri, Lorenzoni, Straub and Werning: phi = 0.2, e = 2."""
    phi, e, mu = 0.2, 2, 0.5
    has("glsw_mu", "µ ∈ [0, 1)"), has("glsw_phi", "A fraction φ of agents work in sector A")
    said("取$\\phi=0.2$、$\\eta=2$（本书的设定）", phi, e)
    said("（1）完全市场（$\\mu=0$）里，$\\sigma=0.5$与$\\sigma=3$时，$(1+r_0)\\beta$各是多少？", 1, 0, 0.5, 3, 1)
    said("（2）$\\mu=0.5$时，式~\\eqref{eq:pandemic-cond}的门槛是多少？", 2, mu)
    said("（3）$\\sigma=1.8$时，完全市场与$\\mu=0.5$的结果各是多少？", 3, 1.8, mu)
    lo, hi = natural_rate(phi, e, 0.5, 0), natural_rate(phi, e, 3, 0)
    ex_lo = (1 / 0.5) * (0.5 - e) / (e - 1)
    said("（1）$\\sigma=0.5$时，第二项的指数是$\\frac{1}{0.5}\\times\\frac{0.5-2}{2-1}=-3$，$0.8^{-3}\\approx1.953$，"
         "自然利率上升（本书的计算）", 1, 0.5, 1, 0.5, 0.5, e, e, 1, ex_lo, 1 - phi, lo)
    assert ex_lo == -3 and lo > 1
    said("$\\sigma=3$时，指数是$\\frac{1}{3}$，$0.8^{1/3}\\approx0.928$，自然利率下降（本书的计算）", 3, 1, 3, 1 - phi, hi)
    assert abs((1 / 3) * (3 - e) / (e - 1) - 1 / 3) < 1e-12 and hi < 1
    # Proposition 1: with mu = 0 the rate falls iff sigma > e
    assert threshold(phi, e, 0) == e and (0.5 < e) == (lo > 1) and (3 > e) == (hi < 1)
    th = threshold(phi, e, mu)
    ratio = math.log(1 - mu * phi) / math.log(1 - phi)
    said("（2）$2-\\ln0.9/\\ln0.8\\approx2-0.472=1.528$（本书的计算）", 2, e, 1 - mu * phi, 1 - phi, e, ratio, th)
    assert th < e                                   # market incompleteness relaxes the condition (Proposition 3)
    has("glsw_relax", "market incompleteness relaxes the condition in Proposition 1")
    s = 1.8
    ex = (1 / s) * (s - e) / (e - 1)
    cm, im = natural_rate(phi, e, s, 0), natural_rate(phi, e, s, mu)
    said("（3）完全市场：指数是$\\frac{1}{1.8}\\times(-0.2)\\approx-0.111$，$0.8^{-0.111}\\approx1.025$，上升。", 3, 1, s,
         s - e, ex, 1 - phi, cm)
    said("$\\mu=0.5$时再乘$0.9^{1/1.8}\\approx0.943$，得约 0.967，下降（本书的计算）", mu, 1 - mu * phi,
         (1 - mu * phi) ** (1 / s), im)
    assert cm > 1 > im and th < s < e
    # condition (13) says the same as (12) < 1 when eta > 1 (the step the text names)
    for sg in (0.3, 0.8, 1.2, 1.6, 2.5, 4.0):
        for mu_ in (0.0, 0.25, 0.5):
            assert (natural_rate(phi, e, sg, mu_) < 1) == (sg > threshold(phi, e, mu_)), (sg, mu_)
    print(f"ok the natural rate: {lo:.3f} and {hi:.3f}; threshold {th:.3f}; sigma 1.8: {cm:.3f} and {im:.3f}")


def rebate(year: int, agi: float, children: int = 2) -> float:
    """A married couple filing jointly: the payment of section 6428 (2020) or 6428B (2021)."""
    F = facts()
    if year == 2020:
        full = F["cares_1200"][1] + children * F["cares_500"][0]
        return max(0.0, full - F["cares_5pct"][0] / 100 * max(0.0, agi - F["cares_150k"][0]))
    full = F["arp_1400"][1] + children * F["arp_dep"][0]
    j = F["arp_joint"]                                            # 150,000 for 75,000; 10,000 for 5,000
    return max(0.0, full * (1 - max(0.0, agi - j[1]) / j[3]))


def example_rebate(F) -> None:
    """The rebates of 2020 and 2021 for a couple with two children."""
    has("cares_1200", "($2,400 in the case of eligible individuals filing a joint return)")
    has("arp_1400", "($2,800 in the case of a joint return)"), has("arp_dep", "number of dependents")
    has("arp_ratio", "reduced (but not below zero)"), has("arp_joint", "‘$10,000’ for ‘$5,000’")
    said("（1）调整后总收入是 10 万美元时，2020 年与 2021 年各能拿到多少？", 1, 10, 2020, 2021)
    said("（2）收入是 15.5 万美元与 16 万美元时呢？", 2, 15.5, 16)
    said("（3）2020 年的款项在收入多高时扣完？", 3, 2020)
    a20, a21 = rebate(2020, 100000), rebate(2021, 100000)
    said("（1）2020 年：$2400+2\\times500=3400$美元。", 1, 2020, F["cares_1200"][1], 2, F["cares_500"][0], a20)
    said("2021 年：$2800+2\\times1400=5600$美元。", 2021, F["arp_1400"][1], 2, F["arp_dep"][0], a21)
    said("收入没有超过 15 万美元，都不扣（本书的计算）", F["cares_150k"][0] / 1e4)
    assert F["cares_150k"][0] == F["arp_joint"][1]
    b20, b21 = rebate(2020, 155000), rebate(2021, 155000)
    said("（2）15.5 万美元：2020 年扣$0.05\\times5000=250$美元，剩 3,150 美元；", 2, 15.5, 2020, 0.05, 5000, a20 - b20, b20)
    said("2021 年扣$5000/10000=50\\%$，剩 2,800 美元。", 2021, 5000, F["arp_joint"][3], 50, b21)
    c20, c21 = rebate(2020, 160000), rebate(2021, 160000)
    said("16 万美元：2020 年扣 500 美元，剩 2,900 美元；2021 年扣 100\\%，一分也没有（本书的计算）", 16, 2020, a20 - c20, c20,
         2021, 100)
    assert c21 == 0
    zero = F["cares_150k"][0] + a20 / (F["cares_5pct"][0] / 100)
    said("（3）$150000+3400/0.05=218000$美元（本书的计算）", 3, F["cares_150k"][0], a20, 0.05, zero)
    assert rebate(2020, zero) == 0 and rebate(2020, zero - 1) > 0
    said("2021 年的钱更多，却更集中在收入较低的家庭（本书的解读）", 2021)
    assert a21 > a20 and rebate(2021, 160000) < rebate(2020, 160000)
    # the self-check: an income of 210,000
    s = rebate(2020, 210000)
    said("在\\exref{ex:pandemic-rebate}里，收入是 21 万美元的那对夫妇 2020 年能拿多少？", 21, 2020)
    said("$3400-0.05\\times60000=400$美元（本书的计算）", a20, 0.05, 210000 - F["cares_150k"][0], s)
    print(f"ok the rebates: {a20:.0f} and {a21:.0f}; at 155,000 {b20:.0f} and {b21:.0f}; at 160,000 {c20:.0f} and "
          f"{c21:.0f}; zero at {zero:.0f}")


def example_gap(F) -> None:
    """Blanchard's arithmetic: the output gap, the textbook multipliers, his overall multipliers."""
    cbo, (y, q, gq) = F["bl_cbo17"][0], F["bl_q4"]
    g = F["bl_gap"]
    assert g[2:5] == [cbo, gq, cbo + gq] and (y, q) == (g[0], g[1])
    said("布兰查德说，按国会预算办公室的估计，潜在产出这几年每年增长约 1.7\\%", cbo)
    said("2020 年第四季度的实际 GDP 比一年前低 2.5\\%", y, gq)
    has("bl_q4", "a year earlier")
    said("（1）产出缺口是多少？加上 2020 年 12 月的 9,000 亿美元，方案合计多少？", 1, F["bl_28"][1], 12,
         F["bl_28"][0] * 10)
    has("bl_28", "passed in December 2020")
    has("bl_taxcut", "multipliers associated with tax cuts"), has("bl_formula", "c is the marginal propensity to consume")
    said("（2）他说，减税的乘数，教科书的公式是$m=c/(1-c)$", 2, 1)
    m = F["bl_m"]
    said("$c$取 0.3、0.5、0.7 时，$m$各是多少？", m[2], m[0], m[4])
    x3 = F["bl_x3"]
    said("乘数为 1 与 0.3 时，2.8 万亿美元的需求与 9,000 亿美元的缺口相比如何？", x3[0], F["bl_03"][0], x3[1], x3[3] * 10)
    has("bl_cea", "Council of Economic Advisers 2014 report")
    said("（3）他按 2014 年经济顾问委员会的乘数，估计方案对需求的作用", 3, F["bl_cea"][0])
    base, mean, low, high = F["bl_sum"]
    said("方案的这几部分共 18,450 亿美元，平均情形的需求是 21,955 亿美元", base * 10, mean * 10)
    said("低与高的情形是 7,345 亿与 36,005 亿美元", low * 10, high * 10)
    j = F["bl_jan20"]
    said("（1）布兰查德说，2020 年 1 月的失业率是 3.5\\%，为 1953 年以来最低，产出很可能很接近潜在水平", 1, j[0], 1, j[1],
         j[2])
    has("bl_jan20", "In January 2020"), has("bl_close", "probably very close to potential")
    say("这个算法就是把一年前的产出当作潜在产出（本书的解读）")
    said("$1.7\\%+2.5\\%=4.2\\%$，约 9,000 亿美元，与他的数一致（本书的核对）", cbo, gq, cbo + gq, g[5] * 10)
    said("$1.9+0.9=2.8$万亿美元（本书的核对）", F["bos_19"][0], F["bl_28"][0] / 1000, F["bl_28"][2])
    assert round(F["bos_19"][0] + F["bl_28"][0] / 1000, 6) == F["bl_28"][2] == x3[1]
    mult = [c / (1 - c) for c in (0.3, 0.5, 0.7)]
    said("（2）$0.3/0.7\\approx0.43$，$0.5/0.5=1$，$0.7/0.3\\approx2.33$（本书的计算）", 2, 0.3, 0.7, mult[0], 0.5, 0.5,
         mult[1], 0.7, 0.3, mult[2])
    said("他写作 0.4、1 与 2.3", m[3], m[1], m[5])
    r3 = x3[1] / (x3[3] / 1000)
    said("乘数为 1 时，$2.8/0.9\\approx3.1$，需求是缺口的 3 倍多，他写作将近 3 倍", 1, x3[1], x3[3] / 1000, r3, r3, x3[2])
    assert 3 < r3 < 3.5 and x3[2] == 3                 # a little over 3 times; he writes "nearly 3 times"
    said("为 0.3 时，$2.8\\times0.3=0.84$，接近填满缺口（本书的计算）", 0.3, x3[1], 0.3, x3[1] * 0.3)
    assert x3[1] * 0.3 < x3[3] / 1000
    has("bl_x3", "nearly 3 times"), has("bl_03", "comes close to filling the gap")
    ov = [v / base for v in (mean, low, high)]
    said("（3）$21955/18450\\approx1.19$，$7345/18450\\approx0.40$，$36005/18450\\approx1.95$（本书的计算）", 3, mean * 10,
         base * 10, ov[0], low * 10, base * 10, ov[1], high * 10, base * 10, ov[2])
    assert F["bl_mean"][:2] == [mean, base] and abs(ov[0] - F["bl_mean"][2]) < 0.05
    said("他写作 1.2、0.4 与将近 2.0", F["bl_mean"][2], *F["bl_range"])
    assert abs(ov[1] - F["bl_range"][0]) < 0.05 and ov[2] < F["bl_range"][1]
    print(f"ok Blanchard's arithmetic: gap {cbo + gq:.1f}%; multipliers {[round(x, 2) for x in mult]}; "
          f"overall {[round(x, 2) for x in ov]}")


# ---------------------------------------------------------------------------------------------------
# 5. The text, section by section
def guide(F, Y, Q):
    said("区分疫情冲击中的供给成分与需求成分（Guerrieri 等 2022）", 2022)
    assert "\\emph{American Economic Review} 112(5), 2022" in block()[1]["glsw2022"]


def opening(F, Y, Q):
    said("2020 年 3 月 15 日是星期日（本书的核对）", 2020, 3, 15)
    assert dt.date(2020, 3, 15).weekday() == 6 and "March 15, 2020" in version("pc20_73")
    has("pc_title", "Press Conference Call")
    said("鲍威尔（Jerome H. Powell，1953 年生）", 1953)
    assert "Powell, Jerome H., 1953-" in block()[2]["loc63"]
    has("pc_evening", "Good evening"), has("pc_toll", "essential for containing the outbreak", "in the near term")
    said("当天，美联储把政策利率的目标区间降了 1 个百分点，接近零", F["pc_cut"][0])
    has("pc_cut", "bringing it close to zero"), has("pc_footing", "on a strong footing")
    said("2 月的失业率是 3.5\\%", 2, F["pc_u35"][0])
    has("pc_u35", "in February")
    has("pc_households", "you asked about households"), has("pc_notools", "people who may be out of work")
    has("pc_direct", "fiscal policy is a way to direct relief"), has("pc_onlyfiscal", "only fiscal policy can do")
    has("pc_primary", "health-care providers and policy experts")
    said("两天前的 3 月 13 日，星期五", 3, F["bt_date"][0])
    assert dt.date(2020, 3, 13).weekday() == 4 and F["bt_date"] == [13, 2020]
    has("bt_date", "Freitag"), has("bt_unanimous", "einstimmig", "befristeten krisenbedingten")
    has("gll_instead", "instead of laying them off"), has("gll_fraction", "a fraction of their lost earnings")
    has("gll_reimb", "social insurance administration")
    said("劳动部长海尔（Hubertus Heil，1972 年生）", F["loc_heil_born"][1])
    has("bt_heil", "wegen des Coronavirus vorsorglich")
    said("财政部长朔尔茨（Olaf Scholz，1958 年生）", F["loc_scholz"][0])
    has("bt_scholz", "die erste Rede der Debatte"), has("bt_frage", "großen strukturellen Krise")
    said("他指的是 2008—2009 年金融危机中大规模使用的短时工作", *F["bt_erfahrung"])
    has("bt_erfahrung", "großflächigen Einsatz der Kurzarbeit während der Finanzkrise")
    has("bt_damals", "habe damals gut funktioniert"), has("bt_erhalten", "Arbeitsplätze erhalten bleiben")
    say("据联邦议院报道的转述，他说那时短时工作运转良好")
    c = F["cares_date"]
    said("3 月 27 日，美国的《新冠病毒援助、救济与经济安全法》（CARES 法）成为第 116 届国会的第 136 号公法", 3, c[2], c[0], c[1])
    has("cares_date", "MAR. 27, 2020"), has("cares_name", "CARES Act")
    has("gll_opposed", "diametrically opposed"), has("gll_usfocus", "insuring the income of workers")
    has("gll_eufocus", "preserving the relationship between workers and firms")
    said("\\chref{ch:chinacredit}讲过，2008 年的冲击来自国外，中国用信贷与地方投资顶了上去",
         *told("ch72_chinacredit", "2008 年的冲击来自国外，中国用信贷与地方投资顶了上去"))


def world(F, Y, Q):
    us, de, ea = series("gdp_real", "US"), series("gdp_real", "DE"), series("gdp_real", "EA20")
    fall = {k: growth(s["2019-Q4"], s["2020-Q2"]) for k, s in (("US", us), ("DE", de), ("EA", ea))}
    said("美国的实际 GDP 2020 年第二季度比 2019 年第四季度少了 9.1\\%（本书的计算）", 2020, 2019, fall["US"])
    said("同期德国少了 10.6\\%，欧元区少了 14.0\\%（本书的计算）", fall["DE"], fall["EA"])
    assert all(v < 0 for v in fall.values())
    said("美国这一季的折年增长率是$-28.0\\%$", series("gdp_growth")["2020-Q2"])
    assert series("gdp_growth")["2020-Q2"] < 0
    u = {c: series("unemp", c) for c in ("US", "DE", "JP")}
    said("美国的失业率 2020 年 2 月是 3.5\\%，4 月跳到 14.8\\%", 2020, 2, u["US"]["2020-02"], 4, u["US"]["2020-04"])
    assert u["US"]["2020-02"] == F["pc_u35"][0]
    said("德国 2 月是 3.3\\%，此后最高只到 3.9\\%", 2, u["DE"]["2020-02"], peak(u["DE"]))
    said("日本从 2.4\\% 升到最高 3.1\\%", u["JP"]["2020-02"], peak(u["JP"]))
    said("美国的失业率升了 11.3 个百分点，德国最多升了 0.6 个百分点（本书的计算）",
         u["US"]["2020-04"] - u["US"]["2020-02"], peak(u["DE"]) - u["DE"]["2020-02"])
    a = F["gll_ui"]
    said("2020 年 4 月从约 2\\% 猛增到 12\\%", a[2], 4, a[0], a[1])
    has("gll_ui", "in April 2020"), has("gll_limited", "very limited")
    s = F["gll_stw"]
    said("参加短时工作的人却猛增，2020 年 4 月超过劳动年龄人口的 16\\%", s[1], 4, s[0])
    has("gll_stw", "more than 16 percent of the working-age population", "in April 2020")
    said("美国约有 25 个州也有类似的工作分担计划", F["gll_25states"][0])
    has("gll_nosuch", "no such increase in short-time work take-up")
    has("glsw_trad", "will only cause inflation or shortages"), has("glsw_asym", "asymmetric shock")


def supply(F, Y, Q):
    v = F["glsw_version"]
    said("他们这篇论文的初稿写于 2020 年 3 月", v[1], 3)
    has("glsw_version", "First version: March 2020")
    has("glsw_supply", "An old idea in economics"), has("glsw_old", "creates demand for the output of other sectors")
    said("萨伊（Jean-Baptiste Say，1767—1832）", 1767, 1832)
    assert "Say, Jean Baptiste, 1767--1832" in block()[2]["loc32"]
    has("glsw_say", "A bad harvest")
    r = F["glsw_rowe"]
    said("一半的部门产出暂时减少 100\\%，与所有部门的产出减少 50\\%", r[0], r[2])
    assert r == [100, 50, 50, 100]
    has("glsw_rowe", "(what the Coronavirus does)"), has("glsw_q", "inefficient drop in total output and employment")
    has("glsw_model", "two sector model with nominal wage rigidities")
    has("glsw_sectorA", "restaurants, hotels, and entertainment venues")
    said("比例为$\\phi$的人在 A 部门工作，其余$1-\\phi$在 B 部门", 1)
    has("glsw_fixedi", "keeps the nominal interest rate unchanged")
    has("glsw_postpone", "postpone spending to the future"), has("glsw_realloc", "in favor of the sector still active")
    has("glsw_es", "constant intertemporal elasticity of substitution σ")
    told("ch55_consensus", "实际利率的负效应来自消费的跨期替代")
    say("\\chref{ch:consensus}讲过，IS 曲线里实际利率的负效应来自消费的跨期替代")
    has("glsw_prop1", "if and only if"), has("glsw_why", "both goods will be available again")
    has("glsw_kssdef", "“Keynesian supply shock” (KSS)"), has("glsw_kss", "push aggregate activity below potential")
    has("glsw_pool", "pool their income"), has("glsw_depress", "depress spending in the rest of the economy")
    has("glsw_mu", "has no access to credit")
    ones("1+r_0=\\frac{1}{\\beta}\\,(1-\\mu\\phi)^{\\frac{1}{\\sigma}}\\,(1-\\phi)^{\\frac{1}{\\sigma}\\cdot"
         "\\frac{\\sigma-\\eta}{\\eta-1}}")
    has("glsw_rstar", "since all consumption levels are constant")
    ones("所有人的消费不变时，即没有冲击的稳态里，$1+r^{*}=1/\\beta$")
    said("右边后两项的乘积小于 1，自然利率就比平时低（本书的解读）", 1)
    said("$\\mu=0$时，第一项是 1，只看第二项的指数是正是负（本书的解读）", 0, 1)
    ones("\\sigma>\\eta+(1-\\eta)\\,\\frac{\\ln(1-\\mu\\phi)}{\\ln(1-\\phi)}")
    # the step from (12) to (13): ln(1 - phi) < 0 turns the inequality; multiplying by eta - 1 needs eta > 1
    said("整理时两边除以$\\ln(1-\\phi)$，这个数是负的，不等号反过来；再乘以$\\eta-1$，这要求$\\eta>1$（本书的推导）", 1, 1, 1)
    say("他们把它记作$e$，本书改记$\\eta$，因为附录 B 里的$e$是汇率。")
    has("glsw_prop3", "In the incomplete markets economy"), has("glsw_amplify", "amplify the Keynesian forces")
    has("glsw_fiscal", "smaller multiplier"), has("glsw_highmpc", "the highest MPC"), has("glsw_lowmpc", "lower MPCs")
    said("在他们的一个示例性的基准情形里，乘数恰好是 1", F["glsw_mult1"][0])
    has("glsw_mult1", "illustrative baseline case")
    has("glsw_double", "double welfare benefit", "replace missing insurance markets")
    said("第一种好处可能在替代率低于 1 时就消失了", F["glsw_fade"][0])
    has("glsw_fade", "it is possible that the first effect fades out")
    has("glsw_reason", "pre-pandemic level of spending"), has("glsw_above", "may be welfare improving")
    has("glsw_compl", "are complements"), has("glsw_hoard", "unambiguously aids the economy")
    has("glsw_easy", "easy monetary policy"), has("glsw_liq", "liquidity injections by the central bank can help")
    has("glsw_exit2", "amplifying the initial one"), has("glsw_exit", "business exit multiplier")
    has("glsw_likely", "relatively low", "relatively high", "markets are incomplete")


def united_states(F, Y, Q):
    said("CARES 法的第 2201 条是 2020 年的复苏退税，它在《国内税收法》里加了第 6428 条", F["cares_2201"][0],
         F["cares_6428"][1], F["cares_6428"][0])
    assert F["cares_2201"][1] == F["cares_6428"][1] == 2020
    said("每人 1,200 美元，合并申报的夫妇 2,400 美元，每个合格的孩子再加 500 美元", *F["cares_1200"], F["cares_500"][0])
    said("调整后总收入超过起点的，超出部分的 5\\% 从款项里扣掉", F["cares_5pct"][0])
    said("合格的孩子按《国内税收法》第 24 条的定义来认", F["cares_500"][1])
    has("cares_500", "qualifying children (within the meaning of section 24(c))")
    say("那一条讲的是子女税收抵免（本书的解读）", "户主身份是美国报税的一种身份，大体给独自养家的未婚者（本书的解读）")
    has("cares_112k", "head of household")
    said("起点是合并申报 15 万美元，以户主身份申报 11.25 万美元，其他人 7.5 万美元", F["cares_150k"][0] / 1e4,
         F["cares_112k"][0] / 1e4, F["cares_75k"][0] / 1e4)
    w = "调整后总收入超过 7.5 万美元（夫妇 15 万）的，超出部分的 5\\% 从款项里扣掉"
    said("\\chref{ch:consumption}讲过，2008 年的刺激款，" + w, 2008, *told("ch39_consumption", w))
    assert told("ch39_consumption", w) == [F["cares_75k"][0] / 1e4, F["cares_150k"][0] / 1e4, F["cares_5pct"][0]]
    told("ch39_consumption", "2008 年的刺激款更大")
    said("2020 年沿用了这两个起点与比例（本书的核对）", 2020)
    said("第 2104 条规定，每周另加 600 美元，叫联邦疫情失业补偿", F["cares_2104"][0], F["cares_fpuc"][0])
    has("cares_fpuc", "Federal Pandemic Unemployment Compensation"), has("gll_600", "$600 a week")
    said("这笔钱发到 2020 年 7 月 31 日或以前结束的那一周", F["cares_july"][1], 7, F["cares_july"][0])
    has("cares_july", "July 31, 2020")
    said("第 2102 条的疫情失业援助", F["cares_pua"][0])
    has("cares_self", "self-employed", "part-time employment", "work history")
    said("援助最多领 39 周", F["cares_39"][0])
    said("第 1102 条设立了\\textbf{薪资保护计划}", F["cares_ppp"][0])
    has("cares_guar", "Small Business Act"), has("cares_payroll", "Payroll costs")
    has("cares_rent", "covered rent obligation"), has("cares_util", "covered utility payment")
    said("贷款发放后 8 周里，花在工资、房贷利息、房租与水电上的钱，可以免还", F["cares_8wk"][0])
    has("cares_forgive", "forgiveness of indebtedness"), has("cares_reduce", "shall be reduced")
    said("第 1107 条为这些担保贷款拨款 3,490 亿美元", F["cares_1107"][0], F["cares_349"][0] / 1e8)
    has("cares_349", "Business Loans Program Account, CARES Act")
    said("若 2020 年 6 月 30 日的雇员不少于此前的一个基期，贷款可以全部免还；这个日子后来改成了 12 月 31 日",
         F["abr_ppp"][1], 6, F["abr_ppp"][0], 12, F["abr_dec31"][0])
    has("abr_ppp", "June 30, 2020", "fully forgiven"), has("abr_dec31", "December 31, 2020")
    b = F["bos_22"]
    said("Barnichon、Oliveira 与 Shapiro 2021 年 10 月概括说，先是 2020 年 3 月 2.2 万亿美元的 CARES 法，12 月又加了 9,000 亿美元的救济",
         F["bos_no"][0], 10, b[1], 3, b[0], 12, b[2] * 10)
    has("bos_22", "in March 2020", "in December"), has("bos_no", "October 18, 2021")
    a = F["arp_date"]
    said("2021 年 3 月 11 日，《2021 年美国救援计划法》成为法律，规模 1.9 万亿美元", a[3], 3, a[2], F["arp_name"][0],
         F["bos_19"][0])
    has("arp_date", "MAR. 11, 2021")
    said("这次每人 1,400 美元，合并申报 2,800 美元，每个受抚养人再加 1,400 美元", *F["arp_1400"], F["arp_dep"][0])
    s = F["arp_sept6"]
    said("第 9013 条把联邦疫情失业补偿的截止日从 2021 年 3 月 14 日推到 9 月 6 日", F["arp_fpuc"][0], s[1], 3, s[0], 9,
         s[2])
    has("arp_sept6", "striking ‘‘March 14, 2021’’", "‘‘September 6, 2021’’")
    j = F["arp_joint"]
    said("2021 年的合并申报，调整后总收入超过 15 万美元以后，款项按超出部分占 1 万美元的比例扣减", F["arp_6428b"][0],
         j[1] / 1e4, j[3] / 1e4)
    said("同样是这对夫妇，2020 年的规则是超出部分的 5\\%", 2020, F["cares_5pct"][0])
    # the BEA's monthly data
    wages, ben, inc, oth = series("wages"), series("benefits"), series("income"), series("benefits_oth")
    said("按经济分析局的月度数据，2020 年 4 月的工资比 2 月少了 10.5\\%（本书的计算）", 2020, 4, 2,
         growth(wages["2020-02"], wages["2020-04"]))
    said("同期，政府给个人的社会福利从年率约 3.2 万亿美元增到约 6.4 万亿美元", ben["2020-02"] / 1e6, ben["2020-04"] / 1e6)
    said("个人收入反而多了 9.8\\%（本书的计算）", growth(inc["2020-02"], inc["2020-04"]))
    d = oth["2020-04"] - oth["2020-02"]
    said("4 月比 2 月多了约 2.9 万亿美元的年率，折成一个月约 2,400 亿美元（本书的计算）", 4, 2, d / 1e6, None)
    assert abs(d / 12 / 100 - 2400) < 50                                # 2,380 in hundred millions of dollars
    top = oth.loc["2019-01":"2023-12"].nlargest(3)
    assert set(top.index) == {"2020-04", "2021-01", "2021-03"}
    said("这一项最高的三个月是 2020 年 4 月、2021 年 1 月与 2021 年 3 月（本书的核对）", 2020, 4, 2021, 1, 2021, 3)
    e = F["beaeff_date"]
    said("经济分析局 2021 年 5 月 27 日发布的一张表里，经济影响补助列在其他一项之下", e[1], 5, e[0])
    has("beaeff_date", "May 27, 2021"), has("beaeff_title", "Pandemic Response Programs on Personal Income")
    assert "'Economic impact payments' as an 'Of which' line under line 29, 'Other'" in meta()["notes"]
    assert "W827RC (Other, line 23)" in _series_meta()["series"]
    say("按表的注，这笔补助最初由 CARES 法设立，直接发给个人")
    has("beaeff_eip", "initially established by the CARES Act", "direct payments to individuals")
    sr = series("saving_rate")
    said("个人储蓄占可支配收入的比例，2020 年 2 月是 7.5\\%，4 月升到 31.8\\%", 2020, 2, sr["2020-02"], 4, sr["2020-04"])
    assert sr.idxmax() == "2020-04" and sr.idxmin() == "2022-06"
    said("2021 年 3 月是 26.2\\%，2022 年 6 月降到 2.4\\%", 2021, 3, sr["2021-03"], 2022, 6, sr["2022-06"])
    said("\\chref{ch:consumption}讲过，日本的家庭储蓄率在疫情中的 2020 年升到 10.2\\%",
         *told("ch39_consumption", "疫情中的 2020 年升到 10.2\\%"))
    told("ch39_consumption", "日本家庭（含个人企业）的储蓄率是储蓄除以可支配收入")
    has("cgw_nielsen", "Nielsen Homescan panel"), has("cgw_title", "Stimulus Payments")
    sm = F["cgw_sample"]
    said("2020 年 7 月的一轮，约 4.6 万人受邀，1.2 万人回答", F["cgw_july"][0], 7, sm[0] / 1e4, sm[1] / 1e4)
    has("cgw_july", "July 2020 wave")
    said("只有约 15\\% 的人说自己把钱大多花了", F["cgw_15"][0])
    said("大多存起来的占 33\\%，大多用来还债的占 52\\%", *F["cgw_3352"])
    said("平均而言，人们花掉或打算花掉的，只有约 40\\%", F["cgw_40"][0])
    has("cgw_40", "spent or planning to spend")
    said("平均一张支票里，约 30\\% 存了起来，另 30\\% 用来还债", *F["cgw_3030"])
    w = "小额、一次性的政府转移，季度的总边际消费倾向约为 25\\%"
    said("\\chref{ch:heterogeneity}讲过 Kaplan、Moll 与 Violante 概括的退税研究：" + w, *told("ch71_heterogeneity", w))
    told("ch71_heterogeneity", "Kaplan、Moll 与 Violante 概括了")
    said("问卷里的 40\\% 是已经花掉与打算花掉的合计", F["cgw_40"][0])
    w = "按技能比例发一笔转移，当季多花 6.7\\%，第一年合计 12.7\\%"
    said("\\chref{ch:heterogeneity}的例题里，" + w, *told("ch71_heterogeneity", w))
    said("那一章也说，这比退税研究的约 25\\% 小得多，因为单资产模型里家庭的财富多",
         *told("ch71_heterogeneity", "约 25\\% 的数小得多"))
    told("ch71_heterogeneity", "单资产模型的财富一多，边际消费倾向就小")
    say("全职当量是把兼职的人按工时折成全职来数（本书的解读）")


def figure_pan_us(F, Y, Q):
    sr = series("saving_rate")
    said("万亿美元，月度，折年率，2019 年 1 月至 2023 年 12 月", 2019, 1, 2023, 12)
    said("灰色点线是 2020 年 2 月的 7.5\\%", 2020, 2, sr["2020-02"])
    said("数据：经济分析局，国民收入与产品账户表 2.6，2026 年 12 月 17 日下载", 2.6, 2026, 12, 17)
    assert "table 2.6" in _series_meta()["series"]


@lru_cache(maxsize=None)
def _series_meta() -> dict:
    return load_snapshot(SERIES)[1]


def germany(F, Y, Q):
    said("\\begin{case}{德国 · 2020 · 短时工作}", 2020)
    n = F["wd_no"]
    said("联邦议院的研究处 2020 年 5 月 6 日说明过这项制度", n[3], 5, n[2])
    has("wd_no", "Mai 2020"), has("wd_aim", "Entlassungen zu vermeiden")
    said("有孩子的人领损失的净工资的 67\\%，其他人领 60\\%", *F["wd_rate"])
    u = F["wd_usual"]
    said("过去几十年里，短时工作的人数按年平均通常在 10 万到 20 万之间", u[0] / 1e4, u[1] / 1e4)
    has("wd_usual", "im Jahresdurchschnitt der letzten Jahrzehnte")
    p = F["wd_2009"]
    said("2009 年 5 月，人数达到约 140 万的高峰", p[0], 5, p[1] * 100)
    has("wd_2009", "Im Mai 2009", "einen Höhepunkt")
    said("被看作德国在 2008—2009 年的危机中很快恢复、失业率几乎没有变的重要原因", *F["wd_0809"])
    has("wd_grund", "neben dem Abbau von Arbeitszeitkonten", "wesentlicher Grund"), has("wd_konstant", "nahezu konstant")
    say("这项制度与削减工时账户一起")
    said("3 月 13 日的法律授权政府在 2021 年底以前发布条例，不必经代表各州的联邦参议院同意", 3, F["bt_date"][0],
         F["bt_2021"][0])
    has("bt_2021", "befristet bis Ende 2021 Rechtsverordnungen erlassen kann")
    has("bt_bundesrat", "Zustimmung des Bundesrates")
    has("bt_third", "mindestens ein Drittel"), has("wd_third", "einem Drittel")
    said("新的条例只要求 10\\%", F["bt_10pct"][0])
    assert F["wd_third"] == F["bt_10pct"]
    has("bt_social", "vollständig erstattet"), has("wd_refund", "Sozialversicherungsbeiträge"), has("bt_temp", "Leiharbeitern")
    v = F["wd_vo"]
    said("条例 3 月 25 日发布，追溯到 3 月 1 日，有效到 2020 年 12 月 31 日", 3, v[0], 3, v[2], v[5], 12, v[4])
    has("wd_vo", "25. März 2020", "rückwirkend ab dem 1. März 2020", "31. Dezember 2020")
    a = F["wd_0426"]
    said("研究处说，到 4 月 26 日，约 75.1 万家企业为至多 1,010 万雇员申报了短时工作", 4, a[0], F["wd_751"][0] / 1e4,
         F["wd_751"][1] * 100)
    has("wd_0426", "26. April 2020")
    said("危机那年的 2009 年，这个数是 330 万", F["wd_33"][0], F["wd_33"][1] * 100)
    has("wd_33", "Krisenjahr"), has("wd_notall", "nicht alle")
    said("2008—2009 年的危机主要打在工业上，这一次各行各业都有", *F["wd_sectors"])
    has("wd_sectors", "vor allem die Industrie", "branchenübergreifend")
    has("wd_null", "Kurzarbeit null"), has("wd_nolohn", "keinen Lohn neben der Versicherungsleistung")
    # the Bundesagentur's count
    k, firms, fte = series("kug_workers", "DE"), series("kug_firms", "DE"), series("kug_fte", "DE")
    said("2020 年 4 月，61.0 万家企业里有 600.7 万人领短时工作津贴", 2020, 4, firms["2020-04"] / 1e4, k["2020-04"] / 1e4)
    said("人数是 2009 年 5 月的约 4.1 倍（本书的计算）", 2009, 5, k["2020-04"] / k["2009-05"])
    said("按损失的工时折成全职，当月相当于 305.9 万人", fte["2020-04"] / 1e4)
    share = fte["2020-04"] / k["2020-04"]
    say("平均每人少干了约一半的工时（本书的计算）")
    assert 0.45 < share < 0.55
    y20, y19 = k.loc["2020-01":"2020-12"].mean(), k.loc["2019-01":"2019-12"].mean()
    said("2020 年全年平均是 293.9 万人，2019 年只有 14.5 万人（本书的计算）", 2020, y20 / 1e4, 2019, y19 / 1e4)
    has("wd_topup", "freiwillige Aufstockung"), has("wd_unions", "Gewerkschaften")
    r = F["wd_raise"]
    said("内阁 4 月 29 日提出，净工资至少少了一半的人，从领取的第 4 个月起，津贴提到 70\\% 与 77\\%", 4, F["wd_cabinet"][0],
         r[0], r[1], r[2])
    has("wd_cabinet", "29. April 2020"), has("wd_50", "um mindestens 50 Prozent")
    assert F["wd_50"][0] == 50
    said("第 7 个月起提到 80\\% 与 87\\%，先到年底", r[3], r[4], r[5])
    has("wd_yearend", "zunächst bis zum Jahresende")
    q = series("kug_rate", "DE")
    said("受周期影响的短时工作者，占参加社会保险的雇员的比例，2020 年 4 月是 17.9\\%，2009 年 5 月是 5.2\\%", 2020, 4,
         q["2020-04"], 2009, 5, q["2009-05"])
    said("德国的失业率最高只到 3.9\\%；与 2008—2009 年一样，调整落在了工时上", peak(series("unemp", "DE")), 2008, 2009)
    # the figure
    said("经季节调整，劳动力的百分比，月度，2019 年 1 月至 2023 年 12 月", 2019, 1, 2023, 12)
    said("百万人，月度，2008 年 1 月至 2026 年 5 月（绿色）", 2008, 1, 2026, 5)
    said("灰色点线标出 2009 年 5 月与 2020 年 4 月", 2009, 5, 2020, 4)
    said("联邦劳动局《短时工作》工作簿（2026 年 11 月数据），2026 年 12 月 17 日下载", 2026, 11, 2026, 12, 17)
    # Giupponi, Landais and Lapeyre
    has("gll_matches", "insure job matches against temporary hours reductions", "insures workers against job loss")
    said("美国各州的工作分担计划，要求每周工时至少减 10\\%、至多减 60\\%", *F["gll_us1060"])
    has("gll_insiders", "mostly insiders")
    has("gll_admin", "administrative data from Germany"), has("gll_smaller", "clearly insures smaller shocks")
    has("gll_temp", "less effective at insuring against persistent or permanent shocks")
    has("gll_consensus", "the consensus is")
    c = F["gll_cost"]
    said("文献大致的共识是，政府多发 1 美元失业保险，总成本在 1.5 到 2.5 美元之间", c[0], c[1], c[2])
    has("gll_great", "during the Great Recession")
    said("大衰退期间，意大利每给短时工作的工人 1 欧元，政府的总成本约为 1.4 欧元", F["gll_great"][0], F["gll_italy"][0])
    has("gll_swiss", "paid for itself")
    # the compare box
    us, de = series("gdp_real", "US"), series("gdp_real", "DE")
    said("{保收入与保岗位：美国与德国，2020 年}", 2020)
    said("每周另加 600 美元的失业补偿，另有一次性发款", F["cares_fpuc"][0])
    said("有孩子的领损失的净工资的 67\\%，其他人 60\\%", *F["wd_rate"])
    uu, ud = series("unemp", "US"), series("unemp", "DE")
    said("2 月 3.5\\%，4 月 14.8\\%", 2, uu["2020-02"], 4, uu["2020-04"])
    said("2 月 3.3\\%，最高 3.9\\%", 2, ud["2020-02"], peak(ud))
    said("\\cmprow{实际 GDP 回到 2019 年第四季度}{2021 年第一季度（本书的计算）}{2021 年第四季度（本书的计算）}", 2019, 2021,
         2021)
    assert first_back(us, "2019-Q4") == "2021-Q1" and first_back(de, "2019-Q4") == "2021-Q4"
    assert first_back(series("gdp_real", "EA20"), "2019-Q4") == "2021-Q3"
    said("2020 年 4 月，欧盟宣布向成员国提供至多 1,000 亿欧元的资助", F["gll_april"][0], 4, F["gll_sure"][0] * 10)
    has("gll_april", "In April 2020"), has("gll_robust", "very robust negative correlation")
    said("每多一人参加短时工作，平均对应着少 0.27 个不就业的人", F["gll_27"][0])
    has("gll_27", "is correlated with")


def central_banks(F, Y, Q):
    has("pc_liquidity", "providing liquidity to financial systems")
    told("ch23_goldstandard", "最后贷款人")
    z = F["fed_0315"]
    said("当天，美联储制定货币政策的联邦公开市场委员会（FOMC）把联邦基金利率的目标区间降到 0 到 1/4\\%", *z)
    told("ch04_money", "FOMC，美联储制定货币政策的委员会")
    told("ch04_money", "银行之间隔夜拆借准备金的利率，叫联邦基金利率")
    say("\\chref{ch:money}讲过，联邦基金利率是银行之间隔夜拆借准备金的利率。")
    has("fed_0315", "0 to 1/4 percent")
    said("会至少增持 5,000 亿美元的国债与 2,000 亿美元的机构抵押贷款支持证券", *[x * 10 for x in F["fed_buy"]])
    has("fed_buy", "over coming months", "at least")
    said("八天后的 3 月 23 日，美联储说", 3, 23)
    say("国债与机构抵押贷款支持证券的购买不再定下数额")                  # the amounts of 15 March were floors (“at least”)
    assert (dt.date(2020, 3, 23) - dt.date(2020, 3, 15)).days == 8
    has("fed_full", "full range of authorities"), has("fed_0323", "in the amounts needed")
    told("ch64_gfc", "池子发行住房抵押贷款支持证券卖给投资者")
    say("\\chref{ch:gfc}讲过抵押贷款支持证券。", "机构抵押贷款支持证券，由房利美、房地美这类政府支持的机构担保（本书的解读）",
        "外汇稳定基金是财政部掌管的一笔钱，原本用来干预汇率（本书的解读）",
        "希腊国债的信用评级低于投资级，按平时的要求不能买（本书的解读）", "欧洲央行的决策机构管理委员会说")
    has("ecb_greek", "waiver of the eligibility requirements"), has("ecb_everything", "The Governing Council")
    said("新设的几项工具合计提供至多 3,000 亿美元的新融资，财政部用外汇稳定基金出 300 亿美元的股本", F["fed_300"][0] * 10,
         F["fed_esf"][0] * 10)
    has("fed_pmccf", "Primary Market Corporate Credit Facility", "Secondary Market Corporate Credit Facility")
    said("3 月 18 日，它宣布一项临时的资产购买计划", 3, 18)
    has("ecb_private", "private and public sector securities"), has("ecb_purpose", "transmission mechanism")
    said("总额度是 7,500 亿欧元，购买到 2020 年底", F["ecb_750"][0] * 10, F["ecb_end20"][0])
    has("ecb_greek", "Greek government"), has("ecb_everything", "everything necessary within its mandate")
    a, b = F["ecb_1350"], F["ecb_1850"]
    said("6 月 4 日加 6,000 亿欧元，到 1.35 万亿欧元", 6, 4, a[0] * 10, a[1] / 1000)
    assert F["ecb_750"][0] + a[0] == a[1] and a[1] + b[0] == b[1]
    said("12 月 10 日再加 5,000 亿欧元，到 1.85 万亿欧元，净购买至少延长到 2022 年 3 月底", 12, 10, b[0] * 10, b[1] / 1000,
         F["ecb_2022"][0], 3)
    has("ecb_2022", "end of March 2022")
    x = assets()
    said("美联储的总资产 2019 年第四季度是 GDP 的 19.3\\%，2020 年第四季度是 34.4\\%", 2019, x.loc["2019-Q4", "US"], 2020,
         x.loc["2020-Q4", "US"])
    said("欧元区从 38.1\\% 升到 59.7\\%", x.loc["2019-Q4", "XM"], x.loc["2020-Q4", "XM"])
    said("日本从 100.2\\% 升到 126.9\\%", x.loc["2019-Q4", "JP"], x.loc["2020-Q4", "JP"])
    said("英国从 25.8\\% 升到 42.2\\%", x.loc["2019-Q4", "GB"], x.loc["2020-Q4", "GB"])
    say("美联储这次的支持，从国债与抵押贷款支持证券一直伸到了大企业的债券（本书的解读）")


def size(F, Y, Q):
    d, o, r = series("fy_deficit"), series("fy_outlays"), series("fy_receipts")
    said("2019 财年的赤字是 9,843.9 亿美元，2020 财年是 31,319.2 亿美元", 2019, d["2019"] * 10, 2020, d["2020"] * 10)
    said("2021 财年是 27,721.8 亿美元，2022 财年降到 13,753.9 亿美元", 2021, d["2021"] * 10, 2022, d["2022"] * 10)
    said("联邦的财政年度到 9 月 30 日结束", 9, 30)
    said("2020 财年的支出比上年多了 47.3\\%，收入反而少了 1.2\\%（本书的计算）", 2020, growth(o["2019"], o["2020"]),
         growth(r["2019"], r["2020"]))
    assert r["2020"] < r["2019"]
    w = "这 8,500 亿美元里，计入国民账户政府购买的很少"
    said("费尔德斯坦（Martin Feldstein，1939—2019）评论 2009 年的刺激时说，" + w, 1939, 2019, 2009,
         *told("ch68_multipliers", w))
    told("ch68_multipliers", "费尔德斯坦（Martin Feldstein，1939—2019）评论说，" + w)
    assert "Feldstein, Martin S." in block()[2]["loc50"] and "birthDate 1939-11-25、deathDate 2019-06-11" in block()[2]["loc50"]
    w = "美国名义增长高出十年期利率的部分，2021 年约 9.6 个百分点"
    said("\\chref{ch:stagnation}讲过，" + w, *told("ch70_stagnation", w))
    said("到 2021 年初，争论转到了规模上", F["bl_date"][1])
    said("布兰查德（Olivier Blanchard，1948 年生）2021 年 2 月 18 日在彼得森国际经济研究所的博客上，为对 1.9 万亿美元方案的担忧辩护",
         1948, F["bl_date"][1], 2, F["bl_date"][0], F["bl_title"][0])
    assert "Blanchard, Olivier (1948-)" in block()[2]["loc57"]
    has("bl_date", "February 18, 2021"), has("bl_title", "In defense of concerns")
    said("耶伦（Janet L. Yellen，1946 年生）", 1946)
    assert "Yellen, Janet L. (Janet Louise), 1946-" in block()[2]["loc54"]
    has("bl_yellen", "Treasury Secretary Janet Yellen", "protection and stimulus package")
    # Okun and the Phillips curve
    w = "失业率在 4\\% 以上每多 1 个百分点，实际国民生产总值就少约 3\\%"
    said("奥肯（Arthur Okun，1928—1980）1962 年说，" + w, 1928, 1980, 1962, *told("ch38_phillips", w))
    told("ch38_phillips", "奥肯（Arthur Okun，1928—1980）1962 年的论文问")
    has("bl_phillips", "do not yield particularly worrisome results")
    o = F["bl_okun"]
    said("布兰查德说，按今天的奥肯定律，产出少 1\\%，失业率高约 0.5 个百分点", *o)
    has("bl_okun", "roughly 0.5 percent")
    said("倒过来，失业率每高 1 个百分点，产出少约 2\\%，比奥肯当年的约 3\\% 小（本书的计算）", 1, o[0] / o[1],
         told("ch38_phillips", w)[-1])
    assert o[0] / o[1] < told("ch38_phillips", w)[-1]
    g = F["bl_15"]
    said("产出若高出潜在水平 5\\%，失业率就比自然率低约 2.5 个百分点", *g)
    assert g[0] * o[1] == g[1]
    n = F["bl_natural"]
    said("自然率取 4\\%，失业率就是 1.5\\%", *n)
    assert n[0] - g[1] == n[1]
    has("bl_assume", "not deanchored")
    sl = F["bl_slope"]
    said("失业率每低 1 个百分点，通胀约高 0.2 个百分点，通胀就只升 0.5 个百分点，不值得失眠", sl[1], sl[0], F["bl_05"][0])
    assert abs(g[1] * sl[0] - F["bl_05"][0]) < 1e-9
    has("bl_05", "hardly something to lose sleep over")
    said("他说，这样的上升甚至是可取的，因为美联储早就想让通胀超过 2\\% 的目标", F["bl_desirable"][0])
    has("bl_desirable", "overshoot its 2 percent inflation target")
    said("这个斜率若取 Nakamura 等更大的估计，约 0.5，通胀也只升约 1.25 个百分点", F["bl_nakamura"][0], F["bl_125"][0])
    assert g[1] * F["bl_nakamura"][0] == F["bl_125"][0]
    has("bl_deanchor", "might well deanchor")
    k = F["bl_kennedy"]
    said("1961—1967 年，美国让经济在潜在水平以上运行，通胀只从 1\\% 升到不到 3\\%", *k, *F["bl_6167"])
    has("bl_6167", "just below 3 percent")
    said("到 1969 年，通胀已近 6\\%", *F["bl_60s"])
    has("bl_60s", "close to 6 percent")


def debate(F, Y, Q):
    # the first debate
    has("bbd_title", "Reallocation Shock"), has("bbd_bpea", "Summer 2020")
    said("Barrero、Bloom 与 Davis 2020 年夏天说", F["bbd_bpea"][0])
    h = F["bbd_hires"]
    said("2020 年 3 月 1 日到 5 月中旬，冲击每带来 10 个裁员，就带来 3 到 4 个新雇用", h[4], 3, h[3], 5, h[2], h[0], h[1])
    has("bbd_third", "one-third or more"), has("bbd_sense", "won’t return to their old jobs")
    has("bbd_hedge", "could be too small or too large")
    has("bbd_impede", "irrespective of the employer’s commercial outlook", "impede reallocation")
    has("bbd_airline", "airlines"), has("bbd_delay", "In circumstances like these")
    say("他们以航空业为例说，在这类情形下")
    said("对大多数工人，额外的 600 美元让失业救济超过了原来的工资", F["bbd_600"][0])
    has("bbd_delay", "during the crisis and afterward")
    has("abr_name", "KATHARINE ABRAHAM"), has("abr_lessconc", "much less concerned")
    has("abr_noevidence", "no evidence"), has("abr_serious", "unable to sustain themselves and their families")
    has("abr_dominant", "not in fact the dominant concern")
    has("gd_blanchard", "temporary and permanent shocks"), has("gd_weak", "seems weak")
    has("gd_doubts", "still had doubts"), has("gd_acemoglu", "quite inefficient"), has("gd_vr_emph", "perhaps")
    has("gll_right", "probably did the right thing"), has("gll_value", "clearly lower")
    has("gll_hazard", "seems more limited")
    has("bbd_continuity", "might create positive social value")
    has("gd_closer", "much closer"), has("gd_disagree", "acknowledge disagreement")
    has("gd_liquidity", "liquidity support"), has("gd_ackn", "Davis acknowledges that point")
    has("gd_learning", "alter what is efficient going forward")
    has("abr_uncomf", "uncomfortable to defend")
    said("她说，提高替代率比每周一律加 600 美元要好得多", F["abr_flat"][0])
    has("abr_flat", "far preferable", "per week"), has("abr_systems", "state computer systems", "does not appear to be a feasible")
    has("abr_harddis", "hard to disagree"), has("abr_hardassess", "hard to assess the longer-term outlook")
    has("gll_bbd", "Barrero et al."), has("gll_brakeui", "general brake"), has("gll_brakestw", "specific brake")
    has("gll_compl", "strong complementarities"), has("gll_exclude", "cannot exclude")
    has("gll_italy2", "below the median of labor productivity", "twice as likely", "during the Great Recession")
    has("gll_small", "clearly supports the idea that short-time work slows down reallocation", "remains small")
    say("他们引的研究说，大衰退期间，危机前劳动生产率已低于中位数的意大利企业，选短时工作的可能性高出一倍",
        "他们说，这清楚地支持短时工作拖慢再配置的看法，可估计的作用仍然小")
    has("gd_vr_costly", "long-term, costly process"), has("gd_vanreenen", "balance protection and reallocation")
    # the second debate
    said("\\subsubsection{1.9 万亿美元是不是太多}", F["bos_19"][0])
    has("bl_measure", "we do not know how to measure output gaps"), has("bl_upper", "plausible upper bound")
    said("按\\exref{ex:pandemic-gap}，缺口至多约 9,000 亿美元", F["bl_gap"][5] * 10)
    p = F["bl_pot1"]
    said("若潜在产出今年仍低 1\\%，需求能填的缺口只有 6,800 亿美元", p[0], F["bl_680"][1] * 10)
    assert p[1] == F["bl_680"][0] == 2021
    s = F["bl_16"]
    said("2020 年家庭多攒了约 1.6 万亿美元，很可能会花掉一部分", s[0], s[1])
    has("bl_16", "will be partly spent"), has("bl_central", "this is not my central scenario")
    said("萨默斯（Lawrence H. Summers，1954 年生）", 1954)
    assert "Summers, Lawrence H.（n79047451；出生日期一栏 1954-11-30）" in block()[2]["loc57"]
    has("bos_summers", "World War II levels", "in a generation")
    has("pc21_title", "Press Conference")
    said("2021 年 3 月 17 日，鲍威尔在记者会上说，2 月的失业率仍高，为 6.2\\%", 2021, 3, 17, 2, F["pc21_u"][0])
    assert "March 17, 2021" in version("pc21_73")
    has("pc21_u", "in February"), has("pc21_transient", "are likely to have only transient effects")
    said("FOMC 成员对今年通胀预测的中位数是 2.4\\%", F["pc21_24"][0])
    has("pc21_dinner", "once per night"), has("pc21_modest", "relatively modest increases")
    has("pc21_supply", "very dynamic"), has("pc21_bulge", "one-time sort of bulge")
    said("他说，通胀预期牢牢锚定在 2\\% 附近，往后的通胀不会因此改变", F["pc21_bulge"][0])
    b = F["bos_core"]
    assert b == F["bos_03"]
    said("Barnichon、Oliveira 与 Shapiro 2021 年 10 月估计，救援计划每年把核心个人消费支出物价的通胀推高约 0.3 个百分点，直到 2022 年",
         F["bos_no"][0], 10, b[0], b[1])
    has("bos_core", "core personal consumption expenditures (PCE) inflation")
    say("核心通胀不算食品与能源（本书的解读）")
    has("pc21_likely", "our most likely case"), say("他接着说，这仍是他们最可能的情形")
    has("bos_title", "Back to the ’60s")
    said("他们假定长期通胀预期像过去 20 年那样牢牢锚定", F["bos_anchor"][0])
    said("他们说，这离 1960 年代的严重过热还很远", F["bos_farcry"][0])
    has("bl_uncertain", "genuinely uncertain"), has("bl_tension", "clear tension")
    has("pc21_poss", "different possibilities"), has("pc21_unusual", "very unusual situation")
    has("bos_rests", "transitory nature", "stability of longer-run inflation expectations")
    j = F["jl_3"]
    said("Jordà、Liu、Nechio 与 Rivera-Reyes 2022 年 3 月说，从 2021 年上半年起，美国的通胀越来越高于其他发达国家",
         F["jl_no"][0], 3, F["jl_diverge"][0])
    has("jl_diverge", "outpaced inflation in other developed countries")
    said("他们估计，财政支持可能促成了这个差距，到 2021 年底把美国的通胀推高了约 3 个百分点", j[1], j[0])
    has("jl_3", "may have contributed to this divergence")
    has("jl_no", "March 28, 2022"), has("jl_title", "Why Is U.S. Inflation Higher")
    has("jl_unc", "considerable uncertainty"), has("jl_upper", "upper range"), has("jl_smaller", "much smaller")
    has("jl_deflation", "outright deflation")
    said("1.9 万亿美元是不是太多，至今没有定论", F["bos_19"][0])


def sources_box(F, Y, Q):
    said("Lorenzoni 在西北大学网页上的 2021 年 9 月版本", F["glsw_version"][0], 9)
    has("glsw_version", "September 2021")
    said("论文 2022 年发表在《美国经济评论》上", 2022)
    has("gll_jep", "Spring 2022"), has("cgw_no", "13604")
    us = series("unemp", "US")
    said("美国的失业率用的是欧盟统计局的序列，2020 年 4 月是 14.8\\%", 2020, 4, us["2020-04"])
    u = F["jl_u"]
    said("Jordà 等写的是 14.7\\%，那是劳工统计局最初公布的数", u[0])
    assert u[1] == 2020 and us["2020-04"] != u[0]
    said("本书用的是 2026 年 12 月 17 日下载的版本", 2026, 12, 17)
    said("Barrero、Bloom 与 Davis 写美国第二季度按年率萎缩 32.9\\%，是经济分析局最初的估计", F["bbd_329"][2])
    said("现在的数是$-28.0\\%$", series("gdp_growth")["2020-Q2"])
    k = series("kug_workers", "DE")
    said("2009 年 5 月的人数，工作簿是 146.9 万，研究处写约 140 万", 2009, 5, k["2009-05"] / 1e4, F["wd_2009"][1] * 100)
    say("两者的出入本书没有查到说明")
    said("12 月 9,000 亿美元的救济，本书只据 Barnichon 等与布兰查德的转述", 12, F["bos_22"][2] * 10)
    said("这次救济把每周另加的失业补偿改成多少，本书没有读到原文；救援计划第 9013 条只改了截止日", F["arp_fpuc"][0])
    has("arp_sept6", "striking ‘‘March 14, 2021’’")
    said("经济影响补助在表 2.6 的月度数据里没有单列，它计在其他一项里，据的是经济分析局 2021 年 5 月的那张表", 2.6, 2021,
         5)
    assert "table 2.6" in _series_meta()["series"]
    has("loc_scholz", "Scholz, Olaf, 1958-"), has("loc_scholz_born", "born June 14, 1958")
    has("loc_heil", "Heil, Hubertus"), has("loc_heil_born", "(b. 1972; MdB)")
    said("海尔的标目没有生卒年，来源注引 2006 年的一本书，写他生于 1972 年、是联邦议院议员", F["loc_heil_src"][0],
         F["loc_heil_born"][1])


def legacy(F, Y, Q):
    said("2021—2023 年的通胀，是\\chref{ch:inflation21}的题目", 2021, 2023)
    say("赤字与债务会不会逼央行让步，是\\chref{ch:fiscaldominance}的题目")
    sr, k = series("saving_rate"), series("kug_workers", "DE")
    assert sr.index[-1] == "2026-10" and k.index[-1] == "2026-05" and sr["2026-10"] < sr["2020-02"]
    said("按 2026 年 12 月 17 日下载的数据，美国的个人储蓄率 2026 年 10 月是 4.1\\%，比 2020 年 2 月的 7.5\\% 还低", 2026,
         12, 17, 2026, 10, sr["2026-10"], 2020, 2, sr["2020-02"])
    k19 = k["2019-01":"2019-12"].mean()
    said("德国领短时工作津贴的人，2026 年 5 月约 14.5 万，与 2019 年的平均相当（本书的计算）", 2026, 5, k["2026-05"] / 1e4,
         2019)
    assert abs(k["2026-05"] / k19 - 1) < 0.01
    said("2023 年以来，人数最多的月份也不到 2020 年 4 月的十分之一（本书的核对）", 2023, 2020, 4)
    assert k.idxmax() == "2020-04" and k["2023-01":].max() < k.max() / 10


def takeaways(F, Y, Q):
    uu, ud = series("unemp", "US"), series("unemp", "DE")
    said("\\item 2020 年春，美国的失业率从 3.5\\% 跳到 14.8\\%，德国此后最高只到 3.9\\%", 2020, uu["2020-02"], uu["2020-04"],
         peak(ud))
    fall = [growth(series("gdp_real", c)["2019-Q4"], series("gdp_real", c)["2020-Q2"]) for c in ("US", "DE")]
    say("两国的产出都跌了一成左右")
    assert all(-11.5 < f < -8.5 for f in fall)
    said("在他们一个示例性的基准情形里，乘数恰好是 1", F["glsw_mult1"][0])
    k = series("kug_workers", "DE")
    said("储蓄率一度升到 31.8\\%；德国用短时工作保住岗位，2020 年 4 月有 600 万人领津贴", series("saving_rate").max(), 2020, 4,
         None)
    assert 595e4 < k["2020-04"] < 605e4
    said("\\item 布兰查德担心 1.9 万亿美元太多，鲍威尔与 Barnichon 等认为通胀的作用有限；Jordà 等事后估计，财政支持可能把通胀推高约 3 "
         "个百分点", F["bos_19"][0], F["jl_3"][0])
    # the self-check
    r = F["glsw_rowe"]
    said("一半的部门产出减少 100\\% 与所有部门产出减少 50\\%，为什么不一样？", r[0], r[2])
    said("按式~\\eqref{eq:pandemic-cond}，$\\mu=0$时自然利率下降的条件是什么？", 0)
    said("布兰查德算出的通胀只升 0.5 个百分点，他为什么还担心？", F["bl_05"][0])
    said("他担心经济过热时通胀预期脱锚，1960 年代就是这样", 1960)


def ending(F, Y, Q):
    said("2020 年 3 月 15 日晚上，鲍威尔说，美联储没有工具直接帮到个人", 2020, 3, 15)
    has("pc_notools", "we don’t have the tools to reach individuals")
    said("2021 年 3 月，鲍威尔预计物价会有一次性的鼓包", 2021, 3)


def headings(F, Y, Q):
    for s in ("当时的世界", "供给还是需求", "美国：把钱发到家里", "保收入还是保岗位", "央行：最后贷款人与资产购买", "规模与通胀",
              "争论", "今天还剩什么"):
        say(f"\\section{{{s}}}")
    for s in ("保岗位会不会拖慢再配置", "1.9 万亿美元是不是太多"):
        say(f"\\subsubsection{{{s}}}")


# ---------------------------------------------------------------------------------------------------
# 6. The figures (figsrc/fig_ch73.py imports these)
def income_panel() -> dict:
    """fig:pan_us (a): personal income, wages and salaries, government social benefits, trillions of dollars at
    annual rates, January 2019 to December 2023."""
    sl = slice("2019-01", "2023-12")
    return {"months": list(series("income").loc[sl].index),
            **{k: series(k).loc[sl].to_numpy() / 1e6 for k in ("income", "wages", "benefits")}}


def saving_panel() -> dict:
    """fig:pan_us (b): the personal saving rate, with its value of February 2020."""
    s = series("saving_rate").loc["2019-01":"2023-12"]
    return {"months": list(s.index), "rate": s.to_numpy(), "feb2020": s["2020-02"]}


def unemployment_panel() -> dict:
    """fig:pan_jobs (a): the unemployment rates of the United States and Germany, January 2019 to December 2023."""
    us, de = series("unemp", "US").loc["2019-01":"2023-12"], series("unemp", "DE").loc["2019-01":"2023-12"]
    assert list(us.index) == list(de.index)
    return {"months": list(us.index), "us": us.to_numpy(), "de": de.to_numpy()}


def kurzarbeit_panel() -> dict:
    """fig:pan_jobs (b): short-time workers in Germany, millions, January 2008 to May 2026, with the two months the
    text names."""
    k = series("kug_workers", "DE")
    return {"months": list(k.index), "workers": k.to_numpy() / 1e6, "marks": ["2009-05", "2020-04"]}


def month_value(m: str) -> float:
    """'2020-04' -> 2020.25, the start of the month."""
    y, k = m.split("-")
    return int(y) + (int(k) - 1) / 12


def figures_data() -> None:
    a = income_panel()
    assert a["months"][0] == "2019-01" and a["months"][-1] == "2023-12" and len(a["months"]) == 60
    assert not any(pd.isna(v) for k in ("income", "wages", "benefits") for v in a[k])
    b = saving_panel()
    assert len(b["months"]) == 60 and b["feb2020"] == 7.5
    c = unemployment_panel()
    assert c["months"][0] == "2019-01" and c["months"][-1] == "2023-12" and len(c["months"]) == 60
    d = kurzarbeit_panel()
    assert d["months"][0] == "2008-01" and d["months"][-1] == "2026-05" and not pd.isna(d["workers"]).any()
    print("ok the data of the figures")


# ---------------------------------------------------------------------------------------------------
# 7. The book
# what other chapters tell: (words of this chapter, chapter where it is told, words there)
EVENTS = [(GUIDE, "ch72_chinacredit", GUIDE),
          ("2008 年的冲击来自国外，中国用信贷与地方投资顶了上去", "ch72_chinacredit", "2008 年的冲击来自国外，中国用信贷与地方投资顶了上去"),
          ("调整后总收入超过 7.5 万美元（夫妇 15 万）的，超出部分的 5\\% 从款项里扣掉", "ch39_consumption",
           "调整后总收入超过 7.5 万美元（夫妇 15 万）的，超出部分的 5\\% 从款项里扣掉"),
          ("日本的家庭储蓄率在疫情中的 2020 年升到 10.2\\%", "ch39_consumption", "疫情中的 2020 年升到 10.2\\%"),
          ("小额、一次性的政府转移，季度的总边际消费倾向约为 25\\%", "ch71_heterogeneity",
           "小额、一次性的政府转移，季度的总边际消费倾向约为 25\\%"),
          ("按技能比例发一笔转移，当季多花 6.7\\%，第一年合计 12.7\\%", "ch71_heterogeneity",
           "按技能比例发一笔转移，当季多花 6.7\\%，第一年合计 12.7\\%"),
          ("IS 曲线里实际利率的负效应来自消费的跨期替代", "ch55_consensus", "实际利率的负效应来自消费的跨期替代"),
          ("这 8,500 亿美元里，计入国民账户政府购买的很少", "ch68_multipliers", "这 8,500 亿美元里，计入国民账户政府购买的很少"),
          ("美国名义增长高出十年期利率的部分，2021 年约 9.6 个百分点", "ch70_stagnation",
           "美国名义增长高出十年期利率的部分，2021 年约 9.6 个百分点"),
          ("失业率在 4\\% 以上每多 1 个百分点，实际国民生产总值就少约 3\\%", "ch38_phillips",
           "失业率在 4\\% 以上每多 1 个百分点，实际国民生产总值就少约 3\\%"),
          ("萨伊（Jean-Baptiste Say，1767—1832）", "ch20_say", "萨伊（Jean-Baptiste Say，1767—1832）"),
          ("鲍威尔（Jerome H. Powell，1953 年生）", "ch63_minsky", "鲍威尔（Jerome H. Powell，1953 年生）"),
          ("耶伦（Janet L. Yellen，1946 年生）", "ch65_frictions", "耶伦（Janet L. Yellen，1946 年生）"),
          ("布兰查德（Olivier Blanchard，1948 年生）", "ch57_labor", "布兰查德（Olivier Blanchard，1948 年生）"),
          ("萨默斯（Lawrence H. Summers，1954 年生）", "ch70_stagnation", "萨默斯（Lawrence H. Summers，1954 年生）"),
          ("这比退税研究的约 25\\% 小得多，因为单资产模型里家庭的财富多", "ch71_heterogeneity",
           "单资产模型的财富一多，边际消费倾向就小"),
          ("美联储制定货币政策的联邦公开市场委员会（FOMC）", "ch04_money", "FOMC，美联储制定货币政策的委员会"),
          ("联邦基金利率是银行之间隔夜拆借准备金的利率", "ch04_money", "银行之间隔夜拆借准备金的利率，叫联邦基金利率"),
          (NEXT, "ch74_inflation21", "\\guidequestion{" + NEXT + "}")]
# the chapters this chapter names, with their files
LATER = {"ch:chinacredit": "ch72_chinacredit", "ch:consensus": "ch55_consensus", "ch:consumption": "ch39_consumption",
         "ch:fiscaldominance": "ch75_fiscaldominance", "ch:goldstandard": "ch23_goldstandard",
         "ch:heterogeneity": "ch71_heterogeneity", "ch:inflation21": "ch74_inflation21",
         "ch:multipliers": "ch68_multipliers", "ch:phillips": "ch38_phillips", "ch:say": "ch20_say",
         "ch:stagnation": "ch70_stagnation", "ch:wicksell": "ch25_wicksell", "ch:zlb": "ch66_zlb",
         "ch:money": "ch04_money", "ch:gfc": "ch64_gfc"}
# the chapters that point here
POINTERS = ("ch39_consumption", "ch66_zlb", "ch68_multipliers", "ch70_stagnation", "ch71_heterogeneity",
            "ch74_inflation21", "parts")
# the persons of this chapter with their dates: their first mention (as a person) gives them
PERSONS = (("鲍威尔", "鲍威尔（Jerome H. Powell，1953 年生）"), ("海尔", "海尔（Hubertus Heil，1972 年生）"),
           ("朔尔茨", "朔尔茨（Olaf Scholz，1958 年生）"), ("萨伊", "萨伊（Jean-Baptiste Say，1767—1832）"),
           ("费尔德斯坦", "费尔德斯坦（Martin Feldstein，1939—2019）"), ("布兰查德", "布兰查德（Olivier Blanchard，1948 年生）"),
           ("耶伦", "耶伦（Janet L. Yellen，1946 年生）"), ("奥肯", "奥肯（Arthur Okun，1928—1980）"),
           ("萨默斯", "萨默斯（Lawrence H. Summers，1954 年生）"))


def book(F, Q):
    """Life dates and what other chapters tell."""
    t = tex_text()
    for here, ch, there_ in EVENTS:
        assert here in t, here
        assert there_ in chapter(ch), (ch, there_)
    assert chapter("ch72_chinacredit").rstrip().endswith(GUIDE)
    named = set(re.findall(r"\\chref\{(ch:[^}]+)\}", t)) | set(re.findall(r"\\nameref\{(ch:[^}]+)\}", t))
    assert named == set(LATER), sorted(named ^ set(LATER))
    for label, ch in LATER.items():
        assert f"\\label{{{label}}}" in (ROOT / "zh" / f"{ch}.tex").read_text(encoding="utf-8"), (label, ch)
    for ch in POINTERS:
        assert re.search(r"\\(?:chref|ref|nameref)\{ch:pandemic\}", chapter(ch)), ch
    body = t[t.index("\\end{chapterguide}"):]
    for name, words in PERSONS:
        assert body.count(words) == 1, name
        first = re.search(name, body).start()
        assert first == body.index(words) + words.index(name), name          # the first mention gives the dates
    # the Latin-script authors carry no dates; Heil's heading has none, his source note gives the year
    say("海尔的标目没有生卒年")
    print(f"ok {len(EVENTS)} statements of other chapters, {len(LATER)} other chapters named, {len(POINTERS)} chapters "
          f"point here, {len(PERSONS)} persons first named with their dates")


# the bibliography item of each document of the snapshot
ITEM_OF = {"pc20_73": "fomcpc2020", "fed0315_73": "fomc2020mar", "fed0323_73": "frb2020mar", "ecb0318_73": "ecb2020mar",
           "ecb0604_73": "ecb2020jun", "ecb1210_73": "ecb2020dec", "bt0313_73": "bt2020", "btwd20_73": "btwd2020",
           "cares_73": "cares2020", "arp_73": "arp2021", "glsw21_73": "glsw2022", "gll22_73": "gll2022",
           "bbd20_73": "bbd2020", "bbdc20_73": "bbdc2020", "cgw20_73": "cgw2020", "blanchard21_73": "blanchard2021",
           "pc21_73": "fomcpc2021", "bos21_73": "bos2021", "jlnr22_73": "jlnr2022", "loc_scholz73": "loc73",
           "loc_heil73": "loc73", "beaeff21_73": "beaeff2021"}
DATA_ITEMS = {"bea2026m", "eurostat2026", "ba2026", "mts2026"}
OWN = set(ITEM_OF.values()) | DATA_ITEMS
# the works of other chapters' blocks this chapter cites
OTHERS = {"bis2026cb", "loc63", "loc57", "loc54", "loc32", "loc38", "gnd38", "loc50"}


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
    for r in _rows().itertuples():
        if r.file == src:
            m_ = re.fullmatch(pattern, r.juan)
            if m_:
                ps.append(int(m_.group(1)))
    return runs(ps)


def page_list(src: str) -> str:
    """What the bibliography says of the pages of a document."""
    if src == "beaeff21_73":
        return "PDF 第 1 页（表上没有印刷页码）"
    off = OFFSETS[src]
    head = {"cgw20_73": "摘要（PDF 第 3 页）与"}.get(src, "")
    printed = pages(src, r"p\. (\d+) \(PDF p\. \d+\)")
    if off == 0:
        return f"第 {printed} 页（印刷页码 = PDF 页码）"
    return (f"{head}第 {printed} 页（PDF 第 {pages(src, r'p. \d+ \(PDF p. (\d+)\)')} 页；"
            f"印刷页码 = PDF 页码 {'+' if off >= 0 else '−'} {abs(off)}）")


@lru_cache(maxsize=None)
def block() -> tuple[str, dict[str, str], dict[str, str]]:
    """The bibliography block of Chapter 73, its items and all items of the bibliography."""
    bib = (ROOT / "references_zh.tex").read_text(encoding="utf-8")
    start = bib.index("% ---- 第 73 章")
    following = re.search(r"^% ---- 第 \d+ 章", bib[start + 1:], re.MULTILINE)
    end = start + 1 + following.start() if following else bib.index("\\end{thebibliography}")
    text = bib[start:end]
    assert bib.index("% ---- 第 72 章") < start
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
    for words in ("Official publications of the United States", "Articles in copyright, read to verify",
                  "No figure, chart or table of any source is reproduced (Blanchard's table is cited for four of its "
                  "totals)", "No row quotes an e-mail address, a telephone number",
                  "the title-page footnote of Guerrieri, Lorenzoni, Straub and Werning (affiliations, e-mails, thanks; "
                  "PDF p. 1)", "the authors' affiliations and e-mails of Giupponi, Landais and Lapeyre (PDF p. 2)",
                  "the contact line of LSE Research Online's cover page",
                  "the Conflict of Interest Disclosure (PDF p. 1) and the acknowledgements of Barrero, Bloom and Davis",
                  "the corresponding author's address and e-mail of Coibion, Gorodnichenko and Weber (PDF p. 3)",
                  "the reprint-permission line of the FRBSF letters",
                  "the Government Publishing Office's user tags in the margins of the public laws"):
        assert words in lic, words
    assert "@" not in str(m)
    for words in ("The general discussion of the Brookings Paper is the editors' reported summary",
                  "134 STAT. = PDF page + 280", "135 STAT. = PDF page + 2", "American Economic Review 112(5), 2022",
                  "(Konjunktiv)", "the row bl_sum joins the cells"):
        assert words in m["notes"], words
    text, items, allitems = block()
    assert FETCH in unescape(text) and FETCH_SERIES in unescape(text)
    assert "pandemic\\_facts" in text and "pandemic\\_series" in text and "zlb\\_policy" in text
    assert f"共 {len(items)} 条" in text
    assert set(items) == OWN, sorted(set(items) ^ OWN)
    for key in ("glsw2022", "gll2022", "bbd2020", "bbdc2020", "cgw2020", "blanchard2021", "bos2021", "jlnr2022",
                "bt2020", "btwd2020", "fomcpc2020", "fomcpc2021"):
        assert "正文里的中文是本书的翻译" in items[key], key
    for key in ("glsw2022", "gll2022", "bbd2020", "bbdc2020", "cgw2020"):
        assert "不随本书分发" in items[key], key
    assert "讨论纪要是编者的转述" in items["bbdc2020"]
    assert "doi:10.1257/aer.20201063" in items["glsw2022"] and "doi:10.1257/jep.36.2.29" in items["gll2022"]
    # every document is named by its URL and SHA-256
    for key, s in m["sources"].items():
        body = allitems[ITEM_OF[key]]
        assert unescape(s["url"]) in unescape(body), key
        assert s["sha256"] in body, key
    # the pages of each PDF, as the snapshot's rows have them
    for src in OFFSETS:
        want = page_list(src)
        assert want in allitems[ITEM_OF[src]], (src, want)
    # the data items: their URLs and the SHA-256 of the downloads
    notes = _series_meta()["notes"]
    shas = dict(re.findall(r"(\S+\.(?:txt|json|xlsm)) ([0-9a-f]{64})", notes))
    assert len(shas) == 7, shas
    for name, item in (("NipaDataM.txt", "bea2026m"), ("NipaDataQ.txt", "bea2026m"), ("SeriesRegister.txt", "bea2026m"),
                       ("une_rt_m.json", "eurostat2026"), ("namq_10_gdp.json", "eurostat2026"),
                       ("kurzarbeit.xlsm", "ba2026"), ("mts_table_1.json", "mts2026")):
        assert shas[name] in items[item], (name, item)
    src = (ROOT / FETCH_SERIES).read_text(encoding="utf-8")
    for words, item in (("kurzarbeit-zr2-dwolkraa-0-xlsm.xlsm?__blob=publicationFile&v=1", "ba2026"),
                        ("/accounting/mts/mts_table_1", "mts2026"), ("une_rt_m?format=JSON&lang=EN&geo=US", "eurostat2026"),
                        ("namq_10_gdp?format=JSON&lang=EN&geo=DE&geo=EA20", "eurostat2026")):
        assert words in src and words in unescape(items[item]), (words, item)
    assert "page%5Bsize%5D=1000" in unescape(items["mts2026"]) and "page%5Bsize%5D=1000" in src
    for item in DATA_ITEMS:
        assert "pandemic\\_series.csv" in items[item] and "2026 年 12 月 17 日下载" in items[item], item
    assert "自己的计算要标明" in items["ba2026"] and "本书计算" in items["ba2026"]
    # the other chapters' items say what this chapter uses
    for item in OTHERS:
        assert "第 73 章另用" in allitems[item], item
    cited = {k.strip() for c in re.findall(r"\\cite\{([^}]+)\}", tex_text()) for k in c.split(",")}
    assert cited <= set(allitems), sorted(cited - set(allitems))
    own = set(items)
    others = cited - own
    assert others == OTHERS, sorted(others ^ OTHERS)
    assert own <= cited, sorted(own - cited)
    print(f"ok {len(cited)} works cited, {len(items)} in the bibliography block of Chapter 73")


MARKERS = {"本书的解读": 39, "本书的计算": 25, "本书的概括": 10, "本书的设定": 2, "本书的核对": 6, "本书的推导": 1}
KEY_TERMS = (("短时工作", "Kurzarbeit，short-time work"), ("跨期替代弹性", "intertemporal elasticity of substitution"),
             ("凯恩斯式供给冲击", "Keynesian supply shock"), ("劳动力囤积", "labor hoarding"),
             ("薪资保护计划", "Paycheck Protection Program，PPP"), ("再配置冲击", "reallocation shock"))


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
    # no parenthetical pointer inside a compare box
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
                "解读说", "附注说", "法律说", "法案说", "报道说", "报道说明", "报表给出", "条例说", "研究处的说明说"):
        assert bad not in t, bad
    # the book does not invent a reply for either side of a debate
    for bad in ("的一方可以说", "一方可以回应", "可以这样回应"):
        assert bad not in t, bad
    frame = re.compile(r"按[^，。；“”]{0,40}?的(?:说法|转述|解释|估计|叙述|描述|判断|概括|统计|数|记录|计算|整理|表|指数|数据库|定义|分类|综述|数据|区分|说明|模型|汇率|大事记|写法|日平均|月平均|口径|资产负债表|年表|模拟|设定|参数|预计|月度数据|整数|序列|工作簿|名义 GDP|日数据|审计|月度指数|数字|CPI 指数|乘数|奥肯定律|规定)")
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
    # the general discussion and the Bundestag's report are reported speech: marked where they are used
    assert t.count("据纪要的转述") == 3 and t.count("据联邦议院报道的转述") == 1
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
    # a compare box comes after the terms it uses
    for term, box in (("凯恩斯式供给冲击", "两种看法：传统的供给冲击与凯恩斯式供给冲击"), ("短时工作", "保收入与保岗位：美国与德国，2020 年")):
        assert t.index("\\textbf{" + term + "}") < t.index(box), term
    assert t.count("\\begin{deeper}[史料说明]") == 1 and t.count("\\begin{deeper}") == 1
    assert t.count("\\begin{keyeq}") == 1 and t.count("\\begin{equation}") == 1 and t.count("\\begin{align}") == 0
    assert t.count("\\begin{example}") == 3 and t.count("\\fig{") == 2 and t.count("\\begin{table}") == 0
    for label in ("fig:pan_us", "fig:pan_jobs"):
        assert f"{{{label}}}" in t and f"\\figref{{{label}}}" in t, label
    for label in ("ex:pandemic-rate", "ex:pandemic-rebate", "ex:pandemic-gap"):
        assert f"\\label{{{label}}}" in t, label
    assert "\\exref{ex:pandemic-rebate}" in t and "\\exref{ex:pandemic-gap}" in t
    assert "\\eqref{eq:pandemic-rate}" in t and "\\eqref{eq:pandemic-cond}" in t
    # the case box is outside the US and the UK
    case = t[t.index("\\begin{case}"):t.index("\\end{case}")]
    assert "德国" in case[:40]
    # the key terms are bold with their English name at first use (headings and the guide aside)
    body = t[t.index("\\end{chapterguide}"):]
    body = re.sub(r"\\(?:sub)*section\{[^}]*\}", lambda m_: " " * len(m_.group(0)), body)
    for term, en in KEY_TERMS:
        bold = f"\\textbf{{{term}}}（{en}）"
        assert t.count(bold) == 1, bold
        assert body.index(term) == body.index(bold) + len("\\textbf{"), term
    # the colours of the captions (STYLE §7)
    for words in ("琥珀色虚线", "朱红色", "绿色", "浅蓝色细线", "灰色点线"):
        assert words in t, words
    print("ok " + "，".join(f"{w_} {t.count(w_)}" for w_ in MARKERS))


def main() -> None:
    df = _rows()
    F, Y, Q = facts(), years(), quotes()
    check_readings(df)
    check_text(df)
    check_data()
    example_rate(F)
    example_rebate(F)
    example_gap(F)
    for part in (guide, opening, world, supply, united_states, figure_pan_us, germany, central_banks, size, debate,
                 sources_box, legacy, takeaways, ending, headings):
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
