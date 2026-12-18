"""Chapter 75 (财政主导与财政价格理论): every number and every quotation in zh/ch75_fiscaldominance.tex.

    python3 checks/check_ch75.py

Inputs:
  fiscal75_facts     quotations of the chapter's sources with their page: the Growth Plan 2022 (CP 743); the Bank of
                     England's release of 28 September 2022, its Quarterly Bulletin article of 20 November 2023 and its
                     legal page; HM Treasury's statement and news story of 17 October 2022 and Liz Truss's statement of
                     20 October 2022; the GOV.UK pages of Kwarteng, Hunt and Truss; Leeper (JME 1991); Sims (Jackson
                     Hole 2016); Buiter (Bank of England WP 141, 2001); Cochrane's book (the website manuscript), his
                     comment of 29 January 2024 and his paper of 5 September 2025; the Bank of Japan's statement of 19
                     December 2025; Powell's statement of 11 January 2026; the Federal Reserve's releases of 15 and 22
                     May and 9 December 2026 and its biography of Lisa D. Cook; Trump v. Cook, 609 U.S. 528 (2026), the
                     preliminary print; Schnabel's lecture of 7 May 2026; seven Library of Congress records.
                     data/fetch/fiscal75.py fetches the documents and checks each quotation (a PDF's on its page)
  fiscal75_gilts     the daily 10-year and 20-year par yields of gilts, September to December 2022 (Bank of England)
  fiscal75_jgb       the daily 10-year and 30-year JGB yields, January 2024 to November 2026 (Ministry of Finance)
  fiscal75_ameco     the gross debt, interest and primary balance of six governments, 2000-2025 (AMECO)
  stagnation_us      (Chapter 70) the 10-year Treasury yield (H.15)
  inflation21_series (Chapter 74) the policy rates and consumer price inflation (BIS)
  mof_jgb_curves     (Chapter 3) the copy of the JGB yields of 2026-10-14: the days both copies hold agree
  REUSED             Tymoigne and Wray (2013) and Drumetz and Pfister (2021) (Chapter 63), checked by its script
  zh/...             the statements of other chapters that this chapter repeats (EVENTS, told()); the chapters that
                     point here (POINTERS)

This script

1. reads the numbers of every row of fiscal75_facts from its quotation by the rules of READINGS (or every figure, ALL)
   and compares them with the value column;
2. finds every “…” of the text among the renderings of TRANSLATIONS (the chapter has none);
3. checks each number of the text with said(): the phrase is in the text and each number is the value of a row, a
   number another chapter prints, a value of the data or a result of the book's examples; every Arabic number of the
   text must lie in a phrase said() read (coverage()); every chain a = b of plain arithmetic in the text's math holds
   (arithmetic());
4. checks the three examples (Leeper's four regions; a fiscal shock under the valuation equation; the primary surplus
   that holds the debt ratio when the rate rises), the data of the figures (figsrc/fig_ch75.py imports them from here),
   the life dates, what other chapters tell, the licences and the bibliography block;
5. lists the rows no "% 据:" anchor of the text names (common.anchors).

Set CH75_TEX to a scratch copy of the chapter to run the checks on it (mutation tests).
"""
from __future__ import annotations
import datetime as dt
import math
import os
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from common import ROOT, anchors, load_snapshot, quoted

TEX = Path(os.environ.get("CH75_TEX", ROOT / "zh" / "ch75_fiscaldominance.tex"))   # a scratch copy for mutation tests
GUIDE = "债务很高时，物价由谁决定？"                                                  # Chapter 74's last words
NEXT = "货币主权的边界在哪里？"                                                      # Chapter 76's guide question
FETCH = "data/fetch/fiscal75.py"
SNAP = "fiscal75_facts"
REUSED = {"minsky_facts": ("data/fetch/minsky63.py", ("tw_solvent", "tw_real", "tw_consol", "tw_zero",
                                                      "bf_dominance"))}
MONTHS = {"January": 1, "February": 2, "March": 3, "April": 4, "May": 5, "June": 6, "July": 7, "August": 8,
          "September": 9, "October": 10, "November": 11, "December": 12}
WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "Three": 3, "Two": 2}


# ---------------------------------------------------------------------------------------------------
# Loaders
@lru_cache(maxsize=None)
def _rows() -> pd.DataFrame:
    """The rows of fiscal75_facts and the rows of other snapshots that the chapter relies on."""
    df, m = load_snapshot(SNAP, dtype=str, keep_default_na=False)
    assert 75 in m["used_in"] and m["fetch"] == FETCH
    parts = [df.assign(snapshot=SNAP)]
    for name, (fetch, ids) in REUSED.items():
        d, mm = load_snapshot(name, dtype=str, keep_default_na=False)
        assert 75 in mm["used_in"] and mm["fetch"].startswith(fetch), name
        sub = d[d["id"].isin(ids)]
        assert sorted(sub["id"]) == sorted(ids), (name, sorted(set(ids) - set(sub["id"])))
        parts.append(sub.assign(snapshot=name))
    out = pd.concat(parts, ignore_index=True)
    assert out["id"].is_unique, out["id"][out["id"].duplicated()].tolist()
    return out


def _own() -> pd.DataFrame:
    df = _rows()
    return df[df["snapshot"] == SNAP]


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


def month(rid: str, name: str) -> int:
    """The number of the month the quotation of row rid names in words."""
    has(rid, name)
    return MONTHS[name]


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
# The data: gilts, JGBs and AMECO (this chapter's); H.15 (Chapter 70); the BIS (Chapter 74)
def _data(name: str) -> tuple[pd.DataFrame, dict]:
    df, m = load_snapshot(name)
    assert m["used_in"] == ([75, 82] if name == "fiscal75_jgb" else [75]), name    # Chapter 82 retells two days
    assert m["fetch"] == FETCH and m["retrieved"] == "2026-12-17", name
    assert "@" not in str(m)
    return df, m


@lru_cache(maxsize=None)
def gilts() -> pd.DataFrame:
    df, m = _data("fiscal75_gilts")
    for words in ("gilt10: IUDMNPY, the daily 10-year nominal par yield of British government stocks",
                  "gilt20: IUDLNPY, the daily 20-year nominal par yield"):
        assert words in m["series"], words
    assert "Reproduction of data in the Database is subject to the terms of the UK Open Government Licence" in m["license"]
    assert "The Database's 30-year par yield is not read" in m["notes"]
    return df.set_index("date")


@lru_cache(maxsize=None)
def jgb() -> pd.DataFrame:
    df, m = _data("fiscal75_jgb")
    assert "jgb10: the column 10Y; jgb30: the column 30Y of jgbcme_all.csv" in m["series"]
    assert "Public Data License (Version 1.0; PDL 1.0)" in m["license"]
    assert "the figures of the days both copies hold are the same (checked by checks/check_ch75.py)" in m["notes"]
    return df.set_index("date")


@lru_cache(maxsize=None)
def ameco() -> pd.DataFrame:
    df, m = _data_ameco()
    return df


@lru_cache(maxsize=None)
def _data_ameco() -> tuple[pd.DataFrame, dict]:
    df, m = load_snapshot("fiscal75_ameco")
    assert m["used_in"] == [75] and m["fetch"] == FETCH
    assert "Japan's interest and net lending of 2025 are NA in this vintage" in m["notes"]
    assert "the copy that Chapter 50 read (key ameco_50" in m["notes"]
    assert "Creative Commons Attribution 4.0 International (CC BY 4.0)" in m["license"]
    return df, m


def am(country: str, year: int, field: str) -> float:
    d = ameco()
    v = d[(d["country"] == country) & (d["year"] == year)][field]
    assert len(v) == 1, (country, year, field)
    return float(v.iloc[0])


def am_series(country: str, field: str) -> pd.Series:
    d = ameco()
    return d[d["country"] == country].set_index("year")[field].astype(float)


@lru_cache(maxsize=None)
def h15() -> pd.DataFrame:
    df, m = load_snapshot("stagnation_us")
    assert 75 in m["used_in"] and 70 in m["used_in"] and m["fetch"] == "data/fetch/stagnation70.py"
    return df.set_index("month")


@lru_cache(maxsize=None)
def _bis() -> pd.DataFrame:
    df, m = load_snapshot("inflation21_series")
    assert 75 in m["used_in"] and 74 in m["used_in"] and m["fetch"] == "data/fetch/inflation21_series.py"
    assert "the midpoint of the target range of the federal funds rate" in m["series"]
    assert "the translation is not an official BIS translation" in m["license"]
    return df


def bis(name: str, country: str) -> pd.Series:
    d = _bis()
    s = d[(d["series"] == name) & (d["country"] == country)].set_index("period")["value"].astype(float)
    assert len(s) and s.index.is_unique, (name, country)
    return s


def rate(c: str) -> pd.Series:
    return bis("policy_rate", c)


def cpi(c: str) -> pd.Series:
    return bis("cpi_yoy", c)


def check_data() -> None:
    g = gilts()
    assert g.index[0] == "2022-09-01" and g.index[-1] == "2022-12-30" and len(g) == 84 and g.index.is_unique
    assert not g.isna().any().any()
    j = jgb()
    assert j.index[0] == "2024-01-04" and j.index[-1] == "2026-11-30" and len(j) == 708 and j.index.is_unique
    assert not j.isna().any().any()
    # the copy of 2026-10-14 (mof_jgb_curves) agrees on the days both hold
    old, mm = load_snapshot("mof_jgb_curves")
    assert 75 in mm["used_in"] and mm["fetch"] == "data/fetch/mof_jgb.py"
    old = old.set_index("date")
    both = old.index.intersection(j.index)
    assert len(both) == 668 and both[0] == "2024-01-04" and both[-1] == "2026-09-30"
    assert (old.loc[both, "10Y"] == j.loc[both, "jgb10"]).all() and (old.loc[both, "30Y"] == j.loc[both, "jgb30"]).all()
    a = ameco()
    assert set(a["country"]) == {"USA", "JPN", "GBR", "ITA", "DEU", "FRA"} and len(a) == 156
    assert a["year"].min() == 2000 and a["year"].max() == 2025
    missing = a[a[["debt", "interest", "primary"]].isna().any(axis=1)]
    assert [(r.country, r.year) for r in missing.itertuples()] == [("JPN", 2025)]
    assert math.isnan(am("JPN", 2025, "interest")) and math.isnan(am("JPN", 2025, "primary"))
    assert not math.isnan(am("JPN", 2025, "debt"))
    h = h15()
    assert h.index[-1] == "2026-11"
    assert rate("US").index[-1] == "2026-11" and rate("JP").index[-1] == "2026-11" and rate("GB").index[-1] == "2026-11"
    assert cpi("US").index[-1] == "2026-09" and cpi("GB").index[-1] == "2026-10"
    print(f"ok the data: {len(g)} days of gilts, {len(j)} days of JGBs ({len(both)} agree with the copy of 2026-10-14), "
          f"AMECO {len(a)} rows")


# ---------------------------------------------------------------------------------------------------
# 1. Readings of the quotations
FIGURES = re.compile(r"((?<![\w)%.,])[-−])?(\d[\d,]*(?:\.\d+)?|\.\d+)")


def figure(s: str) -> float:
    """'7,170', '.27', '-0.4', '−0.75' and full-width digits."""
    return float(unicodedata.normalize("NFKC", s).replace(",", "").replace("−", "-"))


def mixed(w: str) -> float:
    """'4-1/4' -> 4.25."""
    whole, frac = w.split("-")
    a, b = frac.split("/")
    return int(whole) + int(a) / int(b)


def frac(w: str) -> float:
    """'1/4' -> 0.25."""
    a, b = w.split("/")
    return int(a) / int(b)


HOW = {"num": figure, "mixed": mixed, "frac": frac, "word": lambda w: float(WORDS[w])}
# id -> [(phrase, how)], in order. A phrase 'context|word' is searched from the end of the previous match and read from
# `word`. The rows that neither READINGS nor ALL names read nothing.
READINGS: dict[str, list[tuple[str, str]]] = {
    'ck25_5tr': [('nearly $|5', 'num')],
    'pw_four': [('under |four', 'word')],
    'sc_no': [('January |21', 'num'), (', |2026', 'num'), ('June |29', 'num'), (', |2026', 'num')],
    'sco_2days': [('|Two', 'word')],
    'sco_3days': [('|Three', 'word')],
    'f9_raise': [('by |1/4', 'frac'), ('to |4', 'num'), ('to |4-1/4', 'mixed')],
}
# the rows that read every figure they print
ALL = ('gp_trend', 'gp_epg', 'gp_ct', 'gp_basic', 'gp_tab41', 'gp_tab41b', 'gp_tab42', 'gp_2024', 'boe_date', 'boe_buy',
       'boe_until', 'boe_80', 'boe_qt', 'qb_date', 'qb_mpc', 'qb_fiscal', 'qb_130', 'qb_65', 'qb_linkers', 'qb_19',
       'qb_sold', 'hunt_date', 'hunt_6bn', 'hunt_basic', 'hunt_32', 'hmt_ct', 'hmt_25', 'truss_date', 'lp_jme',
       'lp_swmon', 'lp_reg3', 'sims_20', 'sims_brazil', 'sims_80s', 'sims_4', 'co_japanq', 'co_japan', 'co_lerner1943',
       'co_dawned', 'co_sims94', 'co_w95', 'ck24_date', 'ck25_date', 'ck25_surge', 'ck25_standard', 'ck25_3tr',
       'ck25_summer', 'ck25_rates', 'ck25_2008', 'ck25_2023', 'boj_date', 'boj_075', 'pw_date', 'f15_date', 'f22_date',
       'f22_nom', 'f22_conf', 'f22_term', 'f9_date', 'f9_vote', 'cook_office', 'cook_reappt', 'sc_111', 'sco_14',
       'sco_week', 'sco_pulte', 'sco_30', 'scb_roberts', 'scb_thomas', 'gp_nics', 'sch_head', 'sch_pc', 'sch_boe', 'sch_imf', 'sch_imfus', 'sch_hedge',
       'sch_5pct', 'sch_cochrane', 'kw_chancellor', 'kw_mp', 'hu_chancellor', 'tr_pm', 'tr_norfolk', 'loc_truss',
       'loc_kwarteng', 'loc_hunt', 'loc_trump', 'loc_warsh', 'loc_kwarteng_book', 'loc_hunt_born', 'loc_hunt_src',
       'loc_trump_pres', 'loc_warsh_hearing', 'loc_cook_hearing')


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


N_QUOTED = 100
# printed page = PDF page + offset
OFFSETS = {"ukgp22_75": -2, "leeper91_75": 128, "sims16_75": 312, "buiter01_75": 3, "cochrane24_75": 0,
           "cochrane25_75": 0, "scotus26_75": 526}
# Cochrane's manuscript leaves out chapters: its printed pages, PDF page -> printed page
COCHRANE_PAGES = {91: 251, 92: 252, 185: 509, 186: 510, 187: 511, 192: 516, 193: 517, 196: 520, 197: 521}
WEB = ("boe220928_75", "boelegal_75", "boeqb23_75", "hunt221017_75", "hmt221017_75", "truss221020_75", "ukkwarteng_75",
       "ukhunt_75", "uktruss_75", "boj251219_75", "powell260111_75", "fed260515_75", "fed260522_75", "fed261209_75",
       "fedcook_75", "schnabel260507_75", "scbio_75")
RECORDS = ("loc_truss75", "loc_kwarteng75", "loc_hunt75", "loc_trump75", "loc_warsh75", "loc_cook75", "loc_schnabel75")
# the pages printed before the offset holds: the Growth Plan's cover and title page; Buiter's abstract
SPECIAL = {("ukgp22_75", 1): -1, ("ukgp22_75", 2): 0, ("buiter01_75", 3): 5}
# the unnumbered pages: the Reporter's Note at the end of the Supreme Court's print
UNNUMBERED = {("scotus26_75", 79)}


def check_readings(df: pd.DataFrame) -> None:
    src = meta()["sources"]
    n = 0
    own = df[df["snapshot"] == SNAP]
    for r in df.itertuples():
        assert r.quote, f"{r.id}: no quotation"
        assert "@" not in r.quote + r.note, f"{r.id}: an e-mail address"
        for bad in ("We thank", "wish to thank", "would like to thank", "grateful", "Tel.", "Fax", "Phone", "Acknowledg",
                    "ACKNOWLEDG", "Contact", "CONTACT", "email", "e-mail", "Email", "Department of Econ",
                    "University of", "Correspondence", "Reprint", "reprint", "Corresponding", "media@", "Twitter",
                    "trussliz", "enquiries", "dedicat", "Dedicat", "Hoover Institution and", "Prepared for"):
            assert bad not in r.quote, (r.id, bad)                       # no contact or acknowledgement line
        if r.snapshot != SNAP:
            continue
        vals = [float(x) for x in r.value.split(";")] if r.value else []
        got = read_text(r.id, " ".join(r.quote.split()))
        n += bool(vals)
        assert [round(g, 6) for g in got] == [round(v, 6) for v in vals], f"{r.id}: read {got}, value column {vals}"
        assert bool(vals) == (r.id in ALL or r.id in READINGS), r.id
    quoted("rows with values, each read from its quotation", n, N_QUOTED)
    assert set(READINGS) <= set(own["id"]) and set(ALL) <= set(own["id"]) and not set(READINGS) & set(ALL)
    assert set(src) == set(own["file"]), sorted(set(src) ^ set(own["file"]))
    assert set(OFFSETS) | set(WEB) | set(RECORDS) | {"cochrane23_75"} == set(src)
    assert all(s.get("user_agent") == "curl/8.5.0" and s["retrieved"] == "2026-12-17" for s in src.values())
    # printed pages against PDF pages; the web pages and the records
    for r in own.itertuples():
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
        if r.file == "cochrane23_75":
            assert COCHRANE_PAGES[pdf] == printed, (r.id, r.juan)
        elif (r.file, pdf) in SPECIAL:
            assert printed == SPECIAL[(r.file, pdf)], (r.id, r.juan)
        else:
            assert printed == pdf + OFFSETS[r.file], (r.id, r.juan)
            assert not (r.file == "buiter01_75" and pdf < 4) and not (r.file == "ukgp22_75" and pdf < 3), r.id
    # the versions
    for key, words in (("ukgp22_75", "The Growth Plan 2022, CP 743, September 2022"),
                       ("ukgp22_75", "printed page = PDF page - 2"),
                       ("leeper91_75", "Journal of Monetary Economics 27 (1991) 129-147, the publisher's scan"),
                       ("leeper91_75", "printed page = PDF page + 128"),
                       ("leeper91_75", "the equations of p. 134 and p. 138 are read from the page images"),
                       ("sims16_75", "Jackson Hole, 2016, pp. 313-325"), ("sims16_75", "printed page = PDF page + 312"),
                       ("buiter01_75", "Bank of England Working Paper no. 141, 2001"),
                       ("buiter01_75", "the abstract is printed p. 5 on PDF page 3, then printed page = PDF page + 3"),
                       ("cochrane23_75", "copyright 2021, preface of December 2021"),
                       ("cochrane23_75", "Princeton University Press published the book in 2023"),
                       ("cochrane24_75", "'Fiscal Narratives for US Inflation', January 29, 2024"),
                       ("cochrane25_75", "'Monetary-Fiscal Interactions', Sept 5 2025"),
                       ("boe220928_75", "28 September 2022"), ("boeqb23_75", "Quarterly Bulletin 2023"),
                       ("hunt221017_75", "17 October 2022"), ("hmt221017_75", "17 October 2022"),
                       ("truss221020_75", "20 October 2022"), ("boj251219_75", "December 19, 2025"),
                       ("powell260111_75", "January 11, 2026"), ("fed260515_75", "May 15, 2026"),
                       ("fed260522_75", "May 22, 2026"), ("fed261209_75", "December 9, 2026"),
                       ("scotus26_75", "609 U.S. 528 (2026), preliminary print of Volume 609 U.S. Part 2"),
                       ("scotus26_75", "the text layer drops the ligature 'fi'"),
                       ("schnabel260507_75", "'The quiet erosion of central bank independence'"),
                       ("scbio_75", "'Current Members', the biographies of the Justices"),
                       ("loc_truss75", "'Truss, Liz, 1975-' (no2024042680)"),
                       ("loc_kwarteng75", "without dates in the heading; a source note gives 'b. 1975 in London'"),
                       ("loc_hunt75", "'Hunt, Jeremy, 1966-' (nb99132793)"),
                       ("loc_trump75", "'Trump, Donald, 1946-' (n85387872)"),
                       ("loc_warsh75", "'Warsh, Kevin M., 1970-' (no2007108379)"),
                       ("loc_cook75", "'Cook, Lisa DeNell' (no2022133615), without dates"),
                       ("loc_schnabel75", "'Schnabel, Isabel' (no2003000573), without dates")):
        assert words in version(key), (key, words)
    print(f"ok {len(df)} rows ({len(own)} own); {len(READINGS)} read by rules, {len(ALL)} read whole")


# ---------------------------------------------------------------------------------------------------
# 2. The quotations of the text: each “…” is a rendering of words of rows (the chapter has none)
TRANSLATIONS: dict[str, tuple[str, ...]] = {}
KEYWORDS: dict[str, list[str]] = {}


def tex_text() -> str:
    return "\n".join(l for l in TEX.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("%"))


def text_quotations() -> list[str]:
    """The “…” of the text; the chapter's question is in the guide, ends the opening and opens the last section, and
    the last words are Chapter 76's question."""
    t = tex_text().rstrip()
    assert t.endswith(NEXT), "the last words are not Chapter 76's question"
    assert t.count(GUIDE) == 3 and "\\guidequestion{" + GUIDE in t and "（本书的解读）？" + GUIDE in t
    assert "\\textbf{开头的问题。}" + GUIDE in t
    return re.findall(r"“([^”]*)”", t[:-len(NEXT)].replace(GUIDE, ""))


def check_text(df: pd.DataFrame) -> None:
    ids = set(df["id"])
    used = set()
    for qt in text_quotations():
        used.add(qt)
        assert qt in TRANSLATIONS, f"not listed: “{qt}”"
        for rid in TRANSLATIONS[qt]:
            assert rid in ids and rid in KEYWORDS, rid
    stale = set(TRANSLATIONS) - used
    assert not stale, f"listed but not in the text: {sorted(stale)}"
    assert "“" not in tex_text() and "”" not in tex_text()                 # the chapter quotes nothing word for word
    print(f"ok {len(used)} quotations of the text")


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


N_CHAINS = 7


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
BETA = 0.97
GAMMAS = (0.05, 0.01)
ALPHAS = (1.5, 0.5)


def region(alpha: float, gamma: float, beta: float = BETA) -> str:
    """Leeper's regions: I active money and passive fiscal; II passive money and active fiscal; III both passive; IV
    both active (|alpha beta| > 1 is active money; |1/beta - gamma| > 1 is active fiscal)."""
    act_m = abs(alpha * beta) > 1
    act_f = abs(1 / beta - gamma) > 1
    return {(True, False): "I", (False, True): "II", (False, False): "III", (True, True): "IV"}[(act_m, act_f)]


def example_regions(F) -> None:
    has("lp_regions", "Label the regions of the policy parameter space")
    has("lp_saddle", "one root of the system lies inside the unit circle and one root lies outside")
    said("取$\\beta=0.97$（本书的设定）", BETA)
    said("（1）$\\gamma=0.05$与$\\gamma=0.01$时，$\\beta^{-1}-\\gamma$各是多少？", 1, *GAMMAS)
    said("（2）$\\alpha=1.5$与$\\alpha=0.5$时，$\\alpha\\beta$各是多少？", 2, *ALPHAS)
    said("（3）四种组合各落在哪个区域？", 3)
    inv = 1 / BETA
    said("（1）$\\beta^{-1}\\approx1.0309$。", 1, inv)
    r1, r2 = inv - GAMMAS[0], inv - GAMMAS[1]
    assert abs(r1) < 1 < abs(r2)
    said("$\\gamma=0.05$时根约为 0.9809，在单位圆内，财政被动", GAMMAS[0], r1)
    said("$\\gamma=0.01$时约为 1.0209，在圆外，财政主动（本书的计算）", GAMMAS[1], r2)
    a1, a2 = ALPHAS[0] * BETA, ALPHAS[1] * BETA
    assert a1 > 1 > a2
    said("（2）$\\alpha=1.5$时$\\alpha\\beta=1.455$，货币主动；$\\alpha=0.5$时是 0.485，货币被动（本书的计算）", 2, ALPHAS[0],
         a1, ALPHAS[1], a2)
    assert region(1.5, 0.05) == "I" and region(0.5, 0.01) == "II" and region(0.5, 0.05) == "III"
    assert region(1.5, 0.01) == "IV"
    said("（3）$\\alpha=1.5$、$\\gamma=0.05$是区域 I，$\\alpha=0.5$、$\\gamma=0.01$是区域 II（本书的计算）", 3, 1.5, 0.05,
         0.5, 0.01)
    said("$\\alpha=0.5$、$\\gamma=0.05$是区域 III，$\\alpha=1.5$、$\\gamma=0.01$是区域 IV（本书的计算）", 0.5, 0.05, 1.5, 0.01)
    said("分界在$\\gamma=\\beta^{-1}-1\\approx0.0309$，就是这个模型里的实际利率", 1, inv - 1)
    # just above the boundary the fiscal root is inside the unit circle, just below outside
    assert region(1.5, inv - 1 + 1e-6) == "I" and region(1.5, inv - 1 - 1e-6) == "IV"
    say("税对债务的反应要超过实际利率，债务才不会越滚越大（本书的推导）")
    print(f"ok the four regions: roots {r1:.4f}, {r2:.4f}, {a1:.3f}, {a2:.3f}; boundary {inv - 1:.4f}")


def example_ftpl(F) -> None:
    B, S0, S1 = 100, 100, 90
    said("政府有 100 的名义债务今天到期，人们原来预期将来盈余的现值是 100，物价是 1", B, S0, B / S0)
    said("现在有了坏消息，现值降到 90", S1)
    said("（1）财政不调整，物价是多少？涨了多少？（2）债务的实际价值少了多少？（3）财政若把将来的盈余提高到现值 100 呢？", 1, 2, 3,
         S0)
    P = B / S1
    said("（1）按式~\\eqref{eq:fiscaldominance-valuation}，$P=100/90\\approx1.111$，涨了约 11.1\\%（本书的计算）", 1, B, S1,
         P, 100 * (P - 1))
    said("（2）实际价值从 100 降到$100/1.111=90$，少了 10\\%（本书的计算）", 2, B, B, round(P, 3), B / P, 100 * (1 - S1 / S0))
    said("（3）现值回到 100，物价仍是 1。这就是被动的财政（本书的推导）", 3, S0, B / S0)
    # the self-check: 80
    said("将来盈余的现值从 100 降到 80，物价是多少？", 100, 80)
    said("$100/80=1.25$，涨了 25\\%（本书的计算）", 100, 80, 100 / 80, 25)
    print(f"ok the fiscal shock: P = {P:.4f}")


def s_star(r: float, g: float, b: float) -> float:
    """Chapter 50's primary surplus that holds the debt ratio: (r - g)/(1 + g) b."""
    return (r - g) / (1 + g) * b


def example_japan(F) -> None:
    b, g, r1, r2 = 2.0, 0.03, 0.02, 0.035
    said("政府债务是 GDP 的 200\\%，名义增长率 3\\%", 100 * b, 100 * g)
    said("让债务率不变的基本盈余是$s^{*}=\\frac{r-g}{1+g}\\,b$", 1)
    assert "s^{*}=\\frac{r-g}{1+g}\\,b" in chapter("ch50_budget")
    said("（1）债务的平均利率是 2\\% 时，$s^{*}$是多少？（2）平均利率升到 3.5\\% 呢？（3）利息支出各是 GDP 的多少？", 1, 100 * r1, 2,
         100 * r2, 3)
    s1, s2 = s_star(r1, g, b), s_star(r2, g, b)
    said("（1）$s^{*}=(0.02-0.03)/1.03\\times2\\approx-0.0194$，可以有 GDP 的 1.94\\% 的基本赤字（本书的计算）", 1, r1, g, 1 + g,
         b, s1, 100 * s1)
    said("（2）$s^{*}=(0.035-0.03)/1.03\\times2\\approx0.0097$，要有 GDP 的 0.97\\% 的基本盈余（本书的计算）", 2, r2, g, 1 + g, b,
         s2, 100 * s2)
    said("（3）利息约为$2\\%\\times2=4\\%$与$3.5\\%\\times2=7\\%$的 GDP（本书的计算）", 3, 100 * r1, b, 100 * r1 * b, 100 * r2, b,
         100 * r2 * b)
    said("日本 2024 年的利息只有 GDP 的 1.2\\%，因为旧债的利率低", 2024, am("JPN", 2024, "interest"))
    say("新利率要等旧债到期才进来（本书的解读）")
    # the self-check
    said("平均利率从 2\\% 升到 3.5\\%，让债务率不变的基本盈余变了多少？", 100 * r1, 100 * r2)
    said("从$-1.94\\%$变到$0.97\\%$，约 2.9 个百分点（本书的计算）", 100 * s1, 100 * s2, 100 * (s2 - s1))
    print(f"ok the rate: s* {s1:.4f} -> {s2:.4f}")


# ---------------------------------------------------------------------------------------------------
# 5. The text, section by section
def guide(F, Y, Q):
    said("推导财政价格理论的基本方程（Sims 2016 与 Cochrane 2023）", Y["sims_title"], 2023)
    assert "published the book in 2023" in version("cochrane23_75")
    said("用 Leeper（1991）的主动与被动", F["lp_jme"][1])
    said("用英国 2022 年的国债风波、日本与美国 2025—2026 年的长债收益率与央行独立性之争", 2022, 2025, 2026)


def opening(F, Y, Q):
    y22 = F["qb_19"][3]
    said("2022 年 9 月 22 日，英格兰银行的货币政策委员会把银行利率提高到 2.25\\%", y22, month("qb_mpc", "September"),
         F["qb_mpc"][0], F["qb_mpc"][1])
    has("qb_mpc", "confirms the start of Asset Purchase Facility (APF) active gilt sales")
    say("\\chref{ch:consensus}讲过，英国的利率由这个委员会投票决定", "\\chref{ch:zlb}讲过的量化宽松")
    said("第二天是 9 月 23 日，财政大臣宣布了政府的《增长计划》", month("qb_fiscal", "September"), F["qb_fiscal"][0])
    has("qb_fiscal", "The Chancellor announces the Government’s Growth Plan")
    said("财政大臣是克沃滕（Kwasi Kwarteng，1975 年生），首相是特拉斯（Liz Truss，1975 年生），两人都是 9 月 6 日上任的",
         F["loc_kwarteng"][0], F["loc_truss"][0], month("kw_chancellor", "September"), F["kw_chancellor"][0])
    assert F["tr_pm"][0] == F["kw_chancellor"][0] == 6 and month("tr_pm", "September") == 9
    has("kw_chancellor", "Chancellor of the Exchequer"), has("tr_pm", "Prime Minister")
    said("目标是 2.5\\% 的趋势增长率", F["gp_trend"][1])
    said("\\chref{ch:inflation21}讲过，2022 年欧元区的能源价格涨得很猛",
         *told("ch74_inflation21", "其中的能源 2022 年 3 月同比涨了 44.1\\%")[:1])
    has("gp_cap", "a cap on the unit rate of electricity")
    said("从 2022 年 10 月起的两年里，平均每户每年的能源账单不超过 2,500 英镑", F["gp_epg"][1], month("gp_epg", "October"),
         F["gp_epg"][0])
    has("gp_epg", "for a period of two years")
    said("按计划的表 4.1，这项保障在 2022—23 财政年度要花 310 亿英镑", 4.1, 2022, 23, -F["gp_tab41"][0] / 100)
    assert "Table 4.1, £ million, 2022-23" in _row_note("gp_tab41") and "Table 4.1" in _row_note("gp_tab41b")
    said("另一项给企业的为期六个月的能源账单补贴，还要 290 亿英镑", -F["gp_tab41b"][0] / 100)
    has("gp_ebrs", "support for businesses for a six month period")
    say("国民保险缴费是英国按工资征收的社会保险税（本书的解读）")
    n_ = F["gp_nics"]
    said("计划把它的费率从 11 月起降 1.25 个百分点", month("gp_nics", "November"), n_[0])
    said("原定 2023 年 4 月开征的健康与社会保障税，也取消了", n_[1], month("gp_nics", "April"))
    has("gp_nics", "cancelling the Health and Social Care Levy")
    said("原定明年的公司税加税同样取消，税率留在 19\\%", F["gp_ct"][0])
    has("gp_ct", "Health and Social Care Levy", "next year’s planned rise in Corporation Tax")
    said("所得税的基本税率原定 2024 年 4 月降到 19\\%，现在提前到 2023 年 4 月", F["gp_2024"][1], month("gp_2024", "April"),
         F["gp_2024"][0], F["gp_basic"][0], month("gp_basic", "April"))
    has("gp_basic", "abolishes the additional rate of income tax completely")
    has("gp_provisional", "Table 4.2 sets out provisional costings")
    say("财政部在计划里注明，这是初步的估算")
    assert "HM Treasury" in block()[1]["ukgp2022"]                     # the Treasury's plan, presented by the Chancellor
    said("按表 4.2，计划里的全部税收决定，到 2026—27 财政年度每年要少收 448 亿英镑", 4.2, 2026, 27, -F["gp_tab42"][4] / 100)
    assert "2022-23 to 2026-27" in _row_note("gp_tab42")
    has("gp_obr", "before the end of the calendar year"), has("gp_nextobr", "next Office for Budget Responsibility (OBR) forecast")
    g = gilts()["gilt10"]
    said("十年期国债的平价收益率从 9 月 22 日的 3.6\\% 升到 9 月 27 日的 4.5\\%", 9, 22, g["2022-09-22"], 9, 27,
         g["2022-09-27"])
    said("Alexander 等五位作者 2023 年 11 月 20 日在英格兰银行的《季刊》上回顾过这次风波", F["qb_date"][1],
         month("qb_date", "November"), F["qb_date"][0])
    has("qb_by", "Paul Alexander, Rand Fakhoury, Tom Horn, Waris Panjwani and Matt Roberts-Sklar")
    said("到 9 月 28 日，三十年期国债的收益率只用三个交易日就涨了 130 个基点", month("qb_130", "September"), F["qb_130"][0],
         F["qb_130"][2])
    assert F["qb_130"][1] == 30
    has("qb_130", "three days of trading", "three times larger")
    said("9 月 28 日，英格兰银行出手了", month("boe_date", "September"), F["boe_date"][0])
    has("boe_long", "long-dated UK government debt"), has("boe_material", "material risk to UK financial stability")
    has("boe_scale", "whatever scale is necessary"), has("boe_indem", "fully indemnified by HM Treasury")
    has("boe_buy", "temporary purchases of long-dated UK government bonds from 28 September")


@lru_cache(maxsize=None)
def _notes() -> dict[str, str]:
    return {r.id: r.note for r in _rows().itertuples()}


def _row_note(rid: str) -> str:
    return _notes()[rid]


def world(F, Y, Q):
    said("债务比 2007 年高得多", 2007)
    said("2025 年美国的政府债务是 GDP 的 124.8\\%，日本是 205.7\\%", 2025, am("USA", 2025, "debt"), am("JPN", 2025, "debt"))
    said("英国是 102.0\\%，意大利是 136.7\\%，法国是 115.7\\%", am("GBR", 2025, "debt"), am("ITA", 2025, "debt"),
         am("FRA", 2025, "debt"))
    said("这些 2025 年的数是欧盟委员会预测时的估计，以后还会修订", 2025)
    assert "the values of 2025 are the Commission's estimates of its autumn forecast" in _data_ameco()[1]["notes"]
    said("2007 年，美国只有 63.8\\%，英国只有 43.1\\%", 2007, am("USA", 2007, "debt"), am("GBR", 2007, "debt"))
    gb, us = am("GBR", 2025, "debt") / am("GBR", 2007, "debt"), am("USA", 2025, "debt") / am("USA", 2007, "debt")
    assert gb > 2 and 1.9 < us < 2
    said("英国的债务率是 2007 年的两倍多，美国接近两倍（本书的计算）", 2007)
    usi = am_series("USA", "interest")
    said("美国政府付的利息 2021 年是 GDP 的 3.5\\%，2025 年是 4.8\\%", 2021, usi[2021], 2025, usi[2025])
    assert usi.idxmax() == 2025
    said("2000—2025 年里，这是美国最高的一年（本书的核对）", 2000, 2025)
    gbi = am_series("GBR", "interest")
    assert gbi.idxmax() == 2022
    said("英国 2022 年的利息是 GDP 的 4.3\\%，也是这些年里最高的（本书的核对）", 2022, gbi[2022])
    said("日本的债务率高得多，2024 年的利息只有 GDP 的 1.2\\%", 2024, am("JPN", 2024, "interest"))
    say("\\chref{ch:budget}讲过，基本盈余是税收减去不含利息的支出")
    said("2025 年美国的基本赤字是 GDP 的 2.4\\%，英国是 2.0\\%", 2025, -am("USA", 2025, "primary"),
         -am("GBR", 2025, "primary"))
    assert am("USA", 2025, "primary") < 0 and am("GBR", 2025, "primary") < 0 < am("ITA", 2025, "primary")
    said("意大利的债务率比美国与英国都高，2025 年反而有 0.8\\% 的基本盈余", 2025, am("ITA", 2025, "primary"))
    assert all(am("ITA", 2025, "debt") > am(c, 2025, "debt") for c in ("USA", "GBR"))
    # Italy's interest (3.85% of GDP in 2025) is below the United States' (4.77%): "利息负担重" would mislead
    assert am("ITA", 2025, "interest") < am("USA", 2025, "interest")
    say("施纳贝尔（Isabel Schnabel，生卒年未详）是欧洲央行执行委员会的委员", "执行委员会管欧洲央行的日常业务（本书的解读）")
    said("2026 年 5 月 7 日，她在伦敦谈高债务下央行的独立", F["sch_head"][1], month("sch_head", "May"), F["sch_head"][0])
    has("sch_head", "Member of the Executive Board of the ECB", "Lecture London")
    has("sch_risk", "Central bank independence is at risk"), has("sch_powell", "final press conference", "“legal attacks”")
    said("这是美联储主席鲍威尔（Jerome H. Powell，1953 年生）4 月 29 日在最后一次记者会上传达的关键信息",
         *told("ch63_minsky", "鲍威尔（Jerome H. Powell，1953 年生）"), month("sch_pc", "April"), F["sch_pc"][1])
    assert F["sch_pc"][0] == 2026
    said("美国的政府债务到 2031 年将升到 GDP 的 142\\%，2025 年是 124\\%", F["sch_imf"][1], F["sch_imfus"][0],
         F["sch_imf"][3], F["sch_imfus"][1])
    has("sch_imfus", "over the same period"), has("sch_fd", "giving rise to fiscal dominance", "monetise government debt")
    say("货币化，就是央行造出新的钱，买下政府的债（本书的解读）")
    said("有些经济体要在七年里稳住债务，基本余额要调整多达 GDP 的 5\\%", F["sch_5pct"][0])
    has("sch_5pct", "over the next seven years"), has("sch_rarely", "rarely materialised")
    has("sch_term", "higher policy rates could threaten fiscal sustainability")
    said("到 2025 年初，美国国债二级市场的交易约有三分之一是对冲基金做的", F["sch_hedge"][0])
    has("sch_hedge", "around one-third"), has("sch_maturity", "progressively eroded")
    said("Sims 2016 年在杰克逊霍尔年会上讲过财政政策、货币政策与央行独立", Y["sims_title"])
    said("美国的利率若升到 4\\%，利息支出占预算的比例就会到历史的高位", F["sims_4"][0])
    said("十年期国债收益率 2026 年 10 月平均是 5.13\\%", 2026, 10, h15().loc["2026-10", "gs10"])
    said("\\fig{fd_debt}{美国、日本与英国的政府债务与利息，2000—2025 年", 2000, 2025)
    said("日本 2025 年的数缺", 2025)
    assert math.isnan(am("JPN", 2025, "interest"))
    jp, us_, gb_ = (am_series(c, "debt") for c in ("JPN", "USA", "GBR"))
    assert (jp > us_).all() and (jp > gb_).all()
    jpi, usi_, gbi_ = (am_series(c, "interest") for c in ("JPN", "USA", "GBR"))
    low = (jpi < usi_) & (jpi < gbi_)
    assert low.loc[2005:2024].all() and not low.loc[2004]                 # from 2005 (2025: Japan's is missing)
    said("2005 年以后，日本的债务最高，利息却最低（本书的核对）", 2005)
    said("第 50 章下载的数据库", 50)


def leeper(F, Y, Q):
    say("\\chref{ch:intro}讲过闭合。中央银行管住通胀，财政当局迟早要调整盈余，债务由未来的税收来还，这叫货币主导。")
    said("1991 年，Leeper 在《货币经济学杂志》第 27 卷发表了一篇论文", F["lp_jme"][1], F["lp_jme"][0])
    has("co_watershed", "fiscal theory watershed"), has("lp_def", "responsiveness to government debt shocks")
    has("lp_active", "pays no attention to the state of government debt"), has("lp_passive", "responds to government debt")
    has("lp_mrule", "as a function of current inflation"), has("lp_frule", "direct lump-sum taxes")
    has("lp_gross", "gross rate of inflation")
    ones("区域 I 是$|\\alpha\\beta|>1$且$|\\beta^{-1}-\\gamma|<1$，主动的货币、被动的财政")
    ones("区域 II 反过来，$|\\alpha\\beta|<1$且$|\\beta^{-1}-\\gamma|>1$")
    has("lp_reg1", "actively pursue price stability by reacting strongly to inflation")
    has("lp_reg2", "refuses to adjust direct taxes strongly"), has("lp_reg2m", "allows the money stock to respond")
    said("区域 III 两家都被动，物价水平不确定，这重现了萨金特与华莱士 1975 年的结论", F["lp_reg3"][0])
    has("lp_bothpass", "When both policies are passive"), has("lp_reg4b", "two unstable roots")
    has("lp_specifies", "uniquely determines the equilibrium pricing function"), has("lp_explosive", "explosive path")
    has("lp_unique", "at least one policy authority sets its control variable actively")
    has("lp_balanced", "at least one authority sets its control variable passively")
    said("Leeper 说，第一组政策像萨金特与华莱士 1981 年说的货币主导", F["lp_swmon"][0])
    has("lp_swfis", "dominant fiscal regime"), has("lp_contract", "monetary contractions raise future inflation")
    has("lp_game", "active fiscal and passive monetary behavior")
    said("\\begin{compare}{主动与被动：Leeper（1991）的区域 I 与区域 II}", F["lp_jme"][1])
    ones("\\cmprow{条件}{$|\\alpha\\beta|>1$，$|\\beta^{-1}-\\gamma|<1$\\cite{leeper1991}}{$|\\alpha\\beta|<1$，"
         "$|\\beta^{-1}-\\gamma|>1$\\cite{leeper1991}}")


def ftpl(F, Y, Q):
    has("lp_pinned", "pinned down by the government’s budget constraint")
    has("ck25_ftpl", "the price level adjusts so that the real value of nominal debt equals the present value")
    said("Cochrane 说，Sims 1994 年写出了一个完整的非线性模型；Woodford 1995 年说明，货币供给被动时，财政理论也能给出确定的物价水平",
         F["co_sims94"][0], F["co_w95"][0])
    has("co_sims94", "full nonlinear model"), has("co_w95", "determinate price level with a passive money supply policy")
    said("他还说，在他找到的文献里，是 Woodford 1995 年的论文第一个用了这个名字", F["co_w95"][0])
    has("co_woodford", "first uses the term “fiscal theory of the price level” that I have found")
    has("ck25_stock", "drive down the stock price"), has("ck25_inflated", "inflated back")
    say("形式上，它就是\\chref{ch:budget}的式~\\eqref{eq:budget-dynamics}里的第三个式子，那里的分母是 GDP，这里是物价（本书的解读）")
    # Chapter 50 calls that equation the intertemporal budget constraint, which Cochrane disputes: only the form is said
    assert "第三个式子是\\textbf{跨期预算约束}" in chapter("ch50_budget")
    assert "b_t=\\sum_{j=0}^{\\infty}\\Bigl(\\frac{1+g}{1+r}\\Bigr)^{j+1}s_{t+j}\\quad(r>g) .\\label{eq:budget-dynamics}" \
        in chapter("ch50_budget")
    has("co_valuation", "a valuation equation, an equilibrium condition"), has("co_equiv", "new-Keynesian and monetarist")
    said("通胀会降低一张 20 美元钞票的价值，也会降低一张到期的 10,000 美元国库券的价值", *F["sims_20"])
    has("sims_joint", "jointly determine the price level")
    say("Sims 说，按这个理论，利率政策")                                  # 'It implies': the fiscal theory
    has("ck25_soak", "soaking up money with taxes"), has("ck25_decades", "can take decades")
    say("以对付通胀；也可以卖国债，把钱吸收回来")
    has("ck25_bonds", "soaking up money with bond sales")
    has("co_short", "met by immediate inflation"), has("co_insure", "All insurance risks moral hazard")
    said("利率怎样进来？Cochrane 2025 年说", F["ck25_date"][1])
    said("为对付通胀，实际利率每提高 1 个百分点，利息成本就增加 1\\%", 1, F["ck25_rates"][0])
    has("ck25_rates", "Each percentage point of higher real interest rates")
    said("这里的 1\\% 是债务的 1\\%（本书的解读）", F["ck25_rates"][0], F["ck25_rates"][0])
    assert F["ck25_rates"][1] * F["ck25_rates"][0] / 100 == F["ck25_rates"][2]       # 1% of debt is 1% of GDP at 100%
    said("债务等于 GDP 的 100\\% 时，增加的利息就是 GDP 的 1\\%", F["ck25_rates"][1], F["ck25_rates"][2])
    has("ck25_offset", "offsetting any good that higher interest rates do on inflation")
    said("他引 Loyo 2000 年的研究说，巴西在 1980 年代，加息反而推高了通胀", F["sims_brazil"][0], F["sims_80s"][0])
    has("sims_brazil", "interest rate increases increased inflation"), has("sims_dysfunctional", "dysfunctional")
    say("债务扩张没有让人预期将来会紧缩财政，于是推高了需求，也推高了通胀",
        "他在注里补充说，加息短期内会压低通胀，长期却让它更高；这还假定预算失灵，基本盈余不随利率变动")
    has("sims_demand", "increased demand, and thereby inflation"), has("sims_fn_short", "higher in the long run")
    has("sims_fn_assume", "primary surplus invariant to interest rate changes")
    has("sims_legis", "legislatures are likely to question or modify")


def history(F, Y, Q):
    has("co_millennia", "stretching back millennia")
    say("\\chref{ch:greekroman}讲过，罗马的贬值是为了给军队发饷。")
    said("元禄改铸是通过降低成色征的一笔税，铸币税率约 32\\%",
         *told("ch17_tokugawa", "元禄改铸是通过降低成色征的一笔税，铸币税率约 32\\%"))
    said("\\chref{ch:mercantilism}讲过劳（John Law, 1671—1729）的体系：1720 年初，发钞银行并入了包税的公司",
         *told("ch01_intro", "劳（John Law, 1671—1729）"),
         *told("ch16_mercantilism", "1720 年初，发钞银行并入了包税的公司，公司的首脑又当上了财政大臣"))
    say("\\chref{ch:weimar}讲过，政府持续有缺口，又借不到别的钱，中央银行就会面对越来越大的融资压力。")
    said("\\chref{ch:alternatives}讲过，1936 年日本银行承购的国债已经卖不动", *told("ch30_alternatives", "1936 年卖不动了"))
    say("日本银行既要减轻政府的利息负担，又要让卖出顺利，就无法提高利率")
    said("照 Shizume 的说法，高桥是清（1854—1936）死后", *told("ch30_alternatives", "高桥是清（1854—1936）"))
    said("1947 年的《财政法》第 5 条禁止日本银行承购国债", *told("ch30_alternatives", "1947 年的《财政法》第 5 条禁止日本银行承购国债"))
    said("1942 年 4 月底，联邦公开市场委员会指示 12 家联邦储备银行，按 ⅜\\% 的年贴现率买进所有送来的国库券",
         *told("ch34_warfinance", "联邦储备委员会 1942 年的年报说"),
         *told("ch34_warfinance", "4 月底，联邦公开市场委员会指示 12 家联邦储备银行，按 ⅜\\% 的年贴现率买进所有送来的国库券"))
    said("在 1951 年美联储与财政部达成协议以前，美联储把长期国债收益率的上限定在 2.5\\%，维持了将近十年",
         *told("ch66_zlb", "1951 年美联储与财政部达成协议以前"),
         *told("ch66_zlb", "那时美联储把长期国债收益率的上限定在 2.5\\%，维持了将近十年"))
    say("萨金特讲的德国，政府不再向中央银行追加借款、预算转为平衡与通胀停止，是同时发生的")
    say("按 Leeper 的分法，那是从区域 II 回到区域 I（本书的解读）")
    said("Cannan 1919 年认为", *told("ch19_bullion", "1919 年，经济学家 Cannan"))
    has("sims_short", "to require the central bank to purchase the debt")
    has("sims_aimed", "aimed at, and conditioned on, generating inflation")


def mmt(F, Y, Q):
    has("tw_solvent", "monetarily sovereign governments are always solvent", "inflationary and political constraints")
    has("bf_dominance", "it appears that", "fiscal dominance is the rule")
    say("批评它的 Drumetz 与 Pfister 说，看起来，")
    said("勒纳（Abba P. Lerner, 1903—1982）1943 年就认识到", *told("ch01_intro", "勒纳（Abba P. Lerner, 1903—1982）"),
         F["co_lerner1943"][0])
    has("co_mantle", "the mantle following Lerner and the chartalist school")
    assert "Kelton (2020)" in _row_note("co_mantle")                      # whom the sentence names
    has("co_lerner", "one good idea", "a great number of wrong ideas")
    said("他说，2008 年政府还承诺过先刺激、后减债，2020—2023 年连这样的承诺都没有", F["ck25_2008"][0], F["ck25_2023"][0],
         2000 + F["ck25_2023"][1])
    has("ck25_zeit", "The zeitgeist was r < g, MMT, secular stagnation")
    said("\\begin{compare}{财政决定物价的两种理论：现代货币理论与财政价格理论}{现代货币理论（Tymoigne 与 Wray 2013）}",
         Y["tw_solvent"])
    has("tw_real", "at full employment, increasing spending can only raise prices")
    has("tw_consol", "theoretical simplification"), has("tw_zero", "permanently zero or near-zero overnight interest rate")
    has("co_chicken", "conceptually useful fable", "unrealistic description of policy formation")
    has("co_coord", "coordinated fiscal and monetary policy")
    say("两家比谁先让步的博弈是个概念上有用的寓言，却不是政策的实际写照")
    has("ck25_forward", "higher interest rates will raise debt costs, and raise inflation unless fiscal policy can tighten")
    say("加息会抬高债务的成本，财政若不能收紧，还会抬高通胀")


def uk(F, Y, Q):
    say("为什么卖国债的人这样急？Alexander 等人说，")
    has("qb_ldiname", "forced selling of gilts by liability-driven investment (LDI) funds led to fire-sale dynamics")
    has("qb_ldi", "invested in by many UK pension funds"), has("qb_nav", "levered"), has("qb_loop", "adverse feedback loop")
    say("有些养老金事先答应了将来付多少，负债驱动投资就是它们用的一种投资办法")
    has("qb_ldidef", "defined benefit (DB) pension funds", "moves more in line with the value of their liabilities")
    g = gilts()
    said("\\fig{fd_gilt}{英国国债的平价收益率，2022 年 9 月 1 日至 12 月 30 日", 2022, 9, 1, 12, 30)
    assert g.index[0] == "2022-09-01" and g.index[-1] == "2022-12-30"
    said("灰色点线依次是 9 月 23 日的《增长计划》、9 月 28 日英格兰银行开始买进、10 月 14 日买进结束与 10 月 20 日特拉斯宣布辞职",
         9, F["qb_fiscal"][0], 9, F["boe_date"][0], 10, F["boe_until"][0], 10, F["truss_date"][0])
    said("2026 年 12 月 17 日下载，按开放政府许可使用", 2026, 12, 17)
    said("英格兰银行起初说，每次拍卖最多买 50 亿英镑，13 天里最多 650 亿英镑", 10 * F["qb_65"][0], F["qb_65"][1],
         10 * F["qb_65"][2])
    assert F["qb_65"][0] * F["qb_65"][1] == F["qb_65"][2]
    said("拍卖从 9 月 28 日起，到 10 月 14 日为止", 9, F["boe_date"][0], month("boe_until", "October"),
         F["boe_until"][0])
    has("boe_until", "from today until 14 October")
    said("原定的主动卖出推迟到 10 月 31 日开始，一年减持 800 亿英镑的目标不变", month("boe_qt", "October"), F["boe_qt"][0],
         10 * F["boe_80"][0])
    said("10 月 11 日，按物价调整的国债也列入了买进的范围", month("qb_linkers", "October"), F["qb_linkers"][0])
    q = F["qb_19"]
    said("从 9 月 28 日到 10 月 14 日，英格兰银行一共买了 193 亿英镑的国债", month("qb_19", "September"), q[1],
         month("qb_19", "October"), q[2], 10 * q[0])
    said("其中普通国债 121 亿英镑，按物价调整的国债 72 亿英镑", 10 * q[4], 10 * q[5])
    assert abs(q[4] + q[5] - q[0]) < 1e-9
    s = F["qb_sold"]
    said("这些国债后来在 12 个交易日里卖掉了，从 2022 年 11 月 29 日到 2023 年 1 月 12 日", s[0], s[2],
         month("qb_sold", "November"), s[1], s[4], month("qb_sold", "January"), s[3])
    has("qb_ycc", "not a level the Bank was attempting to defend"), has("qb_minimal", "minimal spillovers")
    has("hmt_addl", "remove the additional rate of income tax", "cancel the planned increase in the corporation tax rate")
    said("公司税这一项，是首相 10 月 14 日宣布的", month("hmt_ct", "October"), F["hmt_ct"][0])
    said("同一天，财政大臣换成了亨特（Jeremy Hunt，1966 年生）", F["loc_hunt"][0])
    assert F["hu_chancellor"][0] == F["hmt_ct"][0] == F["kw_chancellor"][2] and month("hu_chancellor", "October") == 10
    said("10 月 17 日，亨特在下议院说", month("hunt_date", "October"), F["hunt_date"][0])
    has("hunt_reverse", "agreed yesterday to reverse almost all the tax measures", "three weeks ago")
    said("基本税率将一直留在 20\\%", F["hunt_basic"][0])
    said("他说，降基本税率每年要多借 60 亿英镑", 10 * F["hunt_6bn"][0])
    has("hunt_6bn", "markets are asking serious questions", "permanent, discretionary increase in borrowing")
    said("公司税从 2023 年 4 月起照原计划升到 25\\%", F["hmt_25"][1], month("hmt_25", "April"), F["hmt_25"][0])
    said("他宣布的措施每年约增收 320 亿英镑", 10 * F["hunt_32"][0])
    has("hunt_funds", "funds our promises and pays our debts"), has("hunt_obr", "lack of an OBR forecast", "mini-budget")
    say("这是一个为自己的承诺出钱、偿还自己债务的国家", "他承认，小预算（即《增长计划》）没有配上预算责任办公室的预测",
        "他也说，世界各地还有通胀与利率的压力", "财政随后让了步")
    has("hunt_pressures", "inflationary and interest pressures around the world")
    assert "财政先让了步" not in tex_text()                              # the Bank bought on 28 September, before
    has("hunt_markets", "more, more quickly")
    said("10 月 20 日，特拉斯说", month("truss_date", "October"), F["truss_date"][0])
    has("truss_resign", "resigning as Leader of the Conservative Party")
    said("施纳贝尔说，英格兰银行 2022 年 9 月的干预", F["sch_boe"][0], month("sch_boe", "September"))
    has("sch_boe", "without compromising its monetary policy stance")
    say("可是，英格兰银行那次买国债，也是国债市场的失灵逼出来的（本书的解读）")


def now(F, Y, Q):
    said("\\begin{case}{日本 · 2025—2026 · 利率回来了}", 2025, 2026)
    said("2025 年 12 月 19 日，日本银行的政策委员会一致决定，引导无担保隔夜拆借利率维持在 0.75\\% 左右", F["boj_date"][1],
         month("boj_date", "December"), F["boj_date"][0], F["boj_075"][0])
    has("boj_unan", "by a unanimous vote")
    assert "副大臣" not in tex_text()
    jp0 = rate("JP")
    assert jp0["2025-11"] == 0.5 and jp0["2025-12"] > jp0["2025-11"]
    said("按国际清算银行的数据，此前的政策利率是 0.5\\%，这次是加息（本书的核对）", jp0["2025-11"])
    has("boj_real", "significantly negative"), has("boj_continue", "will continue to raise the policy interest rate")
    jp = rate("JP")
    assert jp["2025-12"] == F["boj_075"][0] and jp["2026-05"] == 0.75 and jp["2026-08"] == 1.0
    said("2026 年 6 月政策利率升到 1.0\\%，9 月升到 1.25\\%", 2026, 6, jp["2026-06"], 9, jp["2026-09"])
    assert jp["2026-06"] > jp["2026-05"] and jp["2026-09"] > jp["2026-08"] and jp["2026-11"] == jp["2026-09"]
    j = jgb()
    said("十年期国债收益率 2024 年 1 月 4 日是 0.65\\%", 2024, 1, 4, j.loc["2024-01-04", "jgb10"])
    assert j["jgb10"].idxmax() == "2026-10-07" and j["jgb30"].idxmax() == "2026-10-06"
    said("2026 年 10 月 7 日升到 3.11\\%，11 月 30 日回到 2.71\\%", 2026, 10, 7, j["jgb10"].max(), 11, 30,
         j.loc["2026-11-30", "jgb10"])
    said("三十年期 2026 年 10 月 6 日最高，是 4.17\\%", 2026, 10, 6, j["jgb30"].max())
    said("2011 年日本的债务率是 GDP 的 190.6\\%，意大利是 119.3\\%",
         *told("ch69_eurocrisis", "\\begin{compare}{有本币的高债务国与没有本币的高债务国：日本与意大利，2011 年}")[-1:],
         *told("ch69_eurocrisis", "\\cmprow{债务率}{GDP 的 190.6\\%"), *told("ch69_eurocrisis", "{GDP 的 119.3\\%"))
    say("一个重要的分别在于国债用不用本国央行发行的货币偿付")
    said("日本的债务超过 GDP 的 200\\%，又没有通胀，怎么解释", F["co_japanq"][0])
    said("他 2021 年写书时说，日本的总债务是 GDP 的 264\\%，净债务是 154\\%", F["co_japan"][1], F["co_japan"][0],
         F["co_japan"][2])
    has("co_noproof", "None of this is proof"), has("co_notight", "or even a positive correlation")
    has("co_news", "important news about future surpluses and deficits"), has("co_fails", "rejects those theories equally")
    say("他先说，日本的实际利率低")
    has("co_lowreal", "Japan has low real rates")
    said("AMECO 记的日本 2021 年是 222.6\\%，两个数来源不同，不能直接比（本书的核对）", 2021, am("JPN", 2021, "debt"))
    assert abs(am("JPN", 2021, "debt") - F["co_japan"][1]) > 30           # 264% is not AMECO's figure
    said("按市值，日本银行持有的国债占全部国债的比例最高是 53.9\\%，2026 年 6 月末是 46.7\\%",
         *told("ch63_minsky", "最高是 2023 年 9 月末的 53.9\\%")[-1:], *told("ch63_minsky", "2026 年 6 月末是 46.7\\%"))
    assert "按市值只占 9.4" in chapter("ch63_minsky")                  # Chapter 63's shares are at market value
    say("\\chref{ch:abenomics}讲过，日本银行能不能在政府需要低利率的时候继续加息、减少买入，至今没有定论。")
    say("\\chref{ch:stagnation}讲过日本的十年期收益率与名义增长：")
    said("名义增长比利率高出的那一截，2025 年还有 3.07 个百分点",
         *told("ch70_stagnation", "名义增长比利率高出的那一截，2025 年还有 3.07 个百分点"))
    # the United States
    said("2026 年 1 月 11 日，鲍威尔发表了一份声明", F["pw_date"][1], month("pw_date", "January"), F["pw_date"][0])
    said("威胁就他去年 6 月在参议院银行委员会的证词提出刑事起诉", month("pw_subp", "June"))
    has("pw_subp", "last June", "grand jury subpoenas"), has("pw_pretext", "pretexts")
    say("这次威胁不是为了那次证词，也不是为了美联储办公楼的翻修，那些是借口",
        "大陪审团是美国联邦刑事程序里调查案件、决定是否起诉的一群公民（本书的解读）")
    has("pw_testimony", "my testimony last June", "renovation of the Federal Reserve buildings")
    has("pw_conseq", "rather than following the preferences of the President")
    has("pw_evidence", "political pressure or intimidation")
    assert F["pw_four"][0] == 4
    say("自己在美联储经历了四届政府，共和党的与民主党的都有")
    c = F["cook_office"]
    said("她 2022 年 5 月 23 日就任理事", c[1], month("cook_office", "May"), c[0])
    said("到 2024 年 1 月 31 日届满", c[3], month("cook_office", "January"), c[2])
    r = F["cook_reappt"]
    said("2023 年 9 月 8 日，她获得连任，新的任期到 2038 年 1 月 31 日", r[1], month("cook_reappt", "September"), r[0], r[5],
         month("cook_reappt", "January"), r[4])
    # the facts of the case from the opinion of the Court (part I), not from the syllabus
    said("按最高法院的判决意见，理事的任期是交错的 14 年，只能因故免职", F["sco_14"][0])
    has("sco_cause", "may be removed only “for cause.”")
    said("按判决意见的叙述，2025 年 8 月 20 日，联邦住房金融局的局长在社交媒体上发了一封信，指控库克有按揭欺诈",
         F["sco_week"][0], month("sco_pulte", "August"), F["sco_pulte"][0])
    has("sco_fraud", "mortgage fraud")
    said("不到 30 分钟，总统特朗普（Donald Trump，1946 年生）在社交媒体上要她辞职", F["sco_30"][0], F["loc_trump"][0])
    has("sco_30", "Less than", "minutes later", "“Cook must resign, now!!!”")
    assert F["sco_2days"][0] == 2 and F["sco_3days"][0] == 3
    say("两天后，他对记者说，她不辞职就免她的职", "又过了三天，他声称因故解除她的职务")
    assert "随即" not in tex_text() and "据判决书前的提要的转述" not in tex_text()
    has("sco_injunction", "preliminary injunction to prevent her removal")
    has("sco_declined", "declined to stay the injunction"), has("sco_applied", "applied for a stay in this Court")
    has("sco_denied", "The application for a stay is denied")
    said("2026 年 6 月 29 日，最高法院驳回了这项申请", F["sc_no"][3], month("sc_no", "June"), F["sc_no"][2])
    has("sc_roberts", "Roberts, C. J., delivered the opinion of the Court, in which Sotomayor, Kagan, Kavanaugh, and "
                      "Jackson, JJ., joined")
    has("sco_roberts", "Chief Justice Roberts delivered the opinion of the")
    has("sco_thomas", "Justice Thomas, dissenting"), has("sco_alito", "with whom Justice Gorsuch joins, dissenting")
    has("sc_barrett", "Justice Barrett, dissenting")
    said("多数意见由首席大法官罗伯茨（John G. Roberts Jr.，1955 年生）执笔", F["scb_roberts"][1])
    has("scb_roberts", "John G. Roberts, Jr., Chief Justice of the United States")
    say("按判决书前的提要，另有四位大法官加入", "反对的有四位大法官，写了三份反对意见（本书的计算）",
        "美国的争论集中在央行的独立上（本书的概括）", "罗伯茨写道，")
    said("大法官托马斯（Clarence Thomas，1948 年生）在反对意见里写道，法院的判决是错的", F["scb_thomas"][1])
    has("scb_thomas", "Clarence Thomas, Associate Justice"), has("sc_fraud", "Apparent mortgage fraud was a “cause”")
    said("这是美联储 111 年的历史上第一次有总统想免去一位理事", F["sc_111"][0])
    has("sc_transform", "into at-will employment"), has("sc_tradition", "protected from political interference")
    has("sc_narrow", "narrow grounds"), has("sc_failed", "procedural protections")
    has("sc_appear", "the appearance of independence"), has("sc_incorrect", "incorrect")
    say("他认为，表面上的按揭欺诈就是免职的因由")
    said("2026 年 3 月 4 日，特朗普提名沃什（Kevin M. Warsh，1970 年生）接替鲍威尔", F["f22_nom"][1],
         month("f22_nom", "March"), F["f22_nom"][0], F["loc_warsh"][0])
    said("5 月 12 日与 13 日，参议院先后确认他为理事与主席", month("f22_conf", "May"), F["f22_conf"][0], F["f22_conf"][1])
    has("f15_concludes", "term as chair concludes"), has("f15_practice", "past practice")
    said("鲍威尔的主席任期届满，5 月 15 日，联邦储备委员会按以往的惯例推举他为临时主席", month("f15_date", "May"),
         F["f15_date"][0])
    t_ = F["f22_term"]
    said("5 月 22 日，沃什宣誓就任；他的主席任期到 2030 年 5 月 21 日", month("f22_date", "May"), F["f22_date"][0], t_[1],
         month("f22_term", "May"), t_[0])
    has("f22_fomc", "Also on Friday", "unanimously selected Warsh as its chairman")
    assert dt.date(2026, 5, 22).weekday() == 4                              # "on Friday"
    us = rate("US")
    hikes = [m_ for m_, prev in zip(us.index[1:], us.index) if m_ >= "2026-06" and us[m_] > us[prev]]
    assert hikes == ["2026-09"] and (us.loc["2026-05":] >= us["2026-05"]).all()
    say("沃什上任以后，美联储加了两次息（本书的核对）")
    said("美国的消费物价 2026 年 9 月同比涨了 3.7\\%", 2026, 9, cpi("US")["2026-09"])
    said("联邦基金利率 9 月加了 0.25 个百分点（本书的计算）", 9, us["2026-09"] - us["2026-08"])
    f9 = F["f9_raise"]
    said("2026 年 12 月 9 日，联邦公开市场委员会以 12 比 0 通过声明，把目标区间再提高 0.25 个百分点", F["f9_date"][1],
         month("f9_date", "December"), F["f9_date"][0], F["f9_vote"][0], F["f9_vote"][1], f9[0])
    assert abs((f9[1] + f9[2]) / 2 - f9[0] - us["2026-11"]) < 1e-9       # the hike starts from November's midpoint
    said("目标区间到了 4\\%—4.25\\%", f9[1], f9[2])
    has("f9_infl", "Inflation remains elevated"), has("f9_deliver", "will deliver price stability")
    said("十年期国债收益率 2026 年 11 月平均是 4.97\\%", 2026, 11, h15().loc["2026-11", "gs10"])
    said("每个营业日，2024 年 1 月 4 日至 2026 年 11 月 30 日", 2024, 1, 4, 2026, 11, 30)
    said("月末，2019 年 1 月至 2026 年 11 月", 2019, 1, 2026, 11)
    said("日本财务省（jgbcme\\_all.csv，2026 年 12 月 17 日下载）。美国：联邦储备委员会 H.15（第 70 章的快照）与国际清算银行（WS\\_CBPOL，第 74 章的快照）",
         2026, 12, 17, 15, 70, 74)


def debate(F, Y, Q):
    said("Buiter 2001 年在英格兰银行的工作论文里说", Y["bu_fallacious"])
    has("bu_fallacious", "is fallacious"), has("bu_identically", "must be satisfied identically")
    has("bu_nomoney", "price money in an economy without money"), has("bu_fatally", "fatally flawed")
    has("bu_painful", "painful fiscal tightening, government default or excessive recourse to the inflation tax")
    has("bu_emperor", "emperor wears no clothes"), has("bu_return", "time to return")
    has("co_buiter", "“fatally flawed”", "“fallacy”"), has("co_settled", "they are settled")
    has("bu_mimic", "can, sometimes, mimic"), has("bu_maturity", "the longer the maturity")
    has("bu_anomalies", "anomalies abound"), has("bu_tax", "unanticipated inflation tax")
    say("他在正文的最后一段写道，财政价格理论这位皇帝没有穿衣服", "他紧接着说，即便如此，反常之处也比比皆是",
        "他把这叫作未预期的通胀税", "Cochrane 坚持估值方程是均衡的条件")
    has("co_controversy", "understandable"), has("co_subtle", "subtle"), has("co_closer", "real debt and no default")
    said("他自己 1998 年也用过跨期预算约束这个词，后来才想明白这个分别", F["co_dawned"][0])
    said("\\subsubsection{2022 年以后通胀为什么降下来}", 2022)
    said("Cochrane 2025 年说，2021—2023 年的通胀来自一次典型的财政冲击", F["ck25_date"][1], *F["ck25_surge"])
    said("疫情期间美国花了将近 5 万亿美元，美联储把其中约 3 万亿美元货币化了", F["ck25_5tr"][0], F["ck25_3tr"][0])
    has("ck25_eased", "with no recession")
    said("还要像 1982 年那样来一次大衰退", F["ck25_standard"][0])
    has("ck25_ownway", "came down on its own despite interest rates below inflation")
    said("2022 年夏天，人们看清新的数万亿美元支出法案通不过", F["ck25_summer"][0])
    said("他 2024 年说，一次大的、一次性的财政冲击抬高了物价水平", F["ck24_date"][1])
    has("ck24_abs", "A large one-time fiscal shock"), has("ck24_fed", "smoothed but cannot eliminate")
    has("ck24_onetime", "is questionable"), has("ck25_notall", "Not all of that spending was inappropriate")
    say("他也说，这次冲击是不是一次性的，还有疑问", "美联储把其中约 3 万亿美元货币化了；这些支出也并非都不应该")
    has("sch_question", "the courage to tighten"), has("sch_verdict", "acted decisively")
    has("sch_anchored", "compressing the sacrifice ratio"), has("sch_soft", "soft landing")
    has("sch_many", "In many countries")
    say("在许多国家，长期的通胀预期大体稳住了", "\\chref{ch:naturalrate}讲过的牺牲率也压缩了",
        "软着陆，是说压下通胀而没有引来一场深的衰退（本书的解读）")
    has("sch_testament", "a testament to monetary dominance")
    said("Cochrane 在 2025 年的论文摘要里已经说", F["ck25_date"][1])
    assert re.fullmatch(r"p\. 1 \(PDF p\. 1\)", _juan("ck25_earlier"))
    has("ck25_earlier", "could have brought inflation down earlier, but could not have stopped it")
    said("施纳贝尔在讲话的一条脚注里也已经说到财政价格理论，引了 Cochrane 2023 年的书", F["sch_cochrane"][0])
    say("她在正文里说，财政规则必须执行")                                   # sch_rules is not in the footnote
    has("sch_ftpl1", "credibly assured"), has("sch_ftpl2", "driven by fiscal expectations"), has("sch_rules", "suspended")


@lru_cache(maxsize=None)
def _juans() -> dict[str, str]:
    return {r.id: r.juan for r in _rows().itertuples()}


def _juan(rid: str) -> str:
    return _juans()[rid]


def sources_box(F, Y, Q):
    said("Sims 1994 年与 Woodford 1995 年的论文本书没有读", F["co_sims94"][0], F["co_w95"][0])
    said("基本方程用 Cochrane 的书与 Sims 2016 年的讲话", Y["sims_title"])
    said("版权年份 2021 年，序言写于 2021 年 12 月", 2021, 2021, 12)
    said("普林斯顿大学出版社 2023 年出版了全书", 2023)
    said("本书读的是英格兰银行 2001 年的第 141 号工作论文", 2001, 141)
    said("Sims 引的 Loyo 2000 年的研究", F["sims_brazil"][0])
    g = gilts()["gilt20"]
    said("Alexander 等人的 130 个基点说的是三十年期国债", F["qb_130"][2])
    said("二十年期 9 月 22 日到 27 日涨了约 98 个基点（本书的计算）", 9, 22, 27, 100 * (g["2022-09-27"] - g["2022-09-22"]))
    said("本书用的是第 50 章下载的那一版；日本 2025 年的利息与基本余额，那一版没有数", 50, 2025)
    said("来源注里写着他 1975 年生于伦敦。记录是为他 2011 年的书《帝国的幽灵》建的", F["loc_kwarteng"][0],
         F["loc_kwarteng_book"][0])
    has("loc_kwarteng_book", "Ghosts of empire"), has("kw_books", "Ghosts of Empire")
    has("loc_kwarteng_src", "Spelthorne"), has("kw_mp", "Spelthorne")
    has("loc_truss_src", "South West Norfolk"), has("tr_norfolk", "south west Norfolk")
    said("亨特的记录是为一本 1999 年的留学指南建的，注里写着他 1966 年 11 月 1 日生", F["loc_hunt_src"][0],
         F["loc_hunt_born"][1], 11, F["loc_hunt_born"][0])
    has("loc_hunt_born", "born 1 Nov. 1966"), has("loc_hunt_src", "World study guide"), has("hu_hotcourses", "educational publishing")
    said("沃什的记录来自他 2007 年做联邦储备委员会理事的提名听证会", F["loc_warsh_hearing"][0])
    said("特朗普的记录里写着他是第 47 任总统", F["loc_trump_pres"][0])
    said("库克的规范档只有姓名，没有生卒年，来自她 2022 年的提名听证会", F["loc_cook_hearing"][0])
    has("loc_cook", "Cook, Lisa DeNell"), has("loc_schnabel", "Schnabel, Isabel")
    said("欧洲央行网站上她的履历页返回 404", 404)
    assert "page of Schnabel's curriculum vitae returned 404" in meta()["notes"]
    said("《美国判例汇编》第 609 卷的预印本", 609)


def legacy(F, Y, Q):
    said("哪一种更符合 2021 年以后的世界，还在争论（本书的概括）", 2021)
    said("2022 年 10 月，财政让了步", 2022, 10)
    said("十年期的平价收益率 12 月 30 日是 3.8\\%", 12, 30, gilts().loc["2022-12-30", "gilt10"])
    said("2026 年 11 月英国的政策利率是 4.0\\%，10 月的消费物价同比涨了 3.6\\%", 2026, 11, rate("GB")["2026-11"], 10,
         cpi("GB")["2026-10"])
    j = jgb()["jgb10"]
    assert j.loc["2026-09-01":"2026-11-30"].max() > 3 and j.loc[:"2026-08-31"].max() < 3
    said("日本的十年期收益率 2026 年秋天一度超过 3\\%（本书的核对）", 2026, 3)
    said("美国的十年期 2026 年 10 月平均超过了 5\\%，美联储 12 月又加了息", 2026, 10, 5, 12)
    assert h15().loc["2026-10", "gs10"] > 5
    has("sch_notech", "not a technocratic preference"), has("sims_limits", "without appropriate fiscal support")
    has("sims_large", "large, or unexpected, threats to independence may well emerge")
    say("财政需要作出的反应很大或出乎意料时，央行的独立很可能受到威胁；这时央行要讲清楚")
    say("约束在哪里，是\\chref{ch:hierarchy}的题目")


def takeaways(F, Y, Q):
    said("\\item 按 Leeper（1991），货币政策主动、财政被动时", F["lp_jme"][1])
    said("\\item 2022 年 9 月英国的国债风波里，英格兰银行临时买进 193 亿英镑的国债", 2022, 9, 10 * F["qb_19"][0])
    said("\\item 2026 年，日本的十年期收益率一度升到 3\\% 以上", 2026, 3)
    said("2021—2023 年的通胀为什么下降，Cochrane 与施纳贝尔的解释相反", 2021, 2023)
    said("$\\beta=0.97$时，税对债务的反应$\\gamma$要大于多少", BETA)
    said("英格兰银行 2022 年买国债，为什么说不同于", 2022)
    said("\\item 约 0.0309，即$\\beta^{-1}-1$（本书的计算）", 1 / BETA - 1, 1)


def ending(F, Y, Q):
    said("2022 年 9 月的那几天，英国的财政先动，市场跟着动，央行接住了市场，财政又退了回去（本书的概括）", 2022, 9)
    say("没有这一条的国家，处境要难得多（本书的解读）")


def headings(F, Y, Q):
    for s in ("当时的世界", "主动与被动", "财政价格理论", "从前的财政主导", "两种财政决定物价的理论", "英格兰银行的十三天",
              "利率回来以后", "争论", "今天还剩什么"):
        say(f"\\section{{{s}}}")
    say("\\subsubsection{财政价格理论站得住吗}")


# ---------------------------------------------------------------------------------------------------
# 6. The figures (figsrc/fig_ch75.py imports these)
def gilt_panel() -> dict:
    """fig:fd_gilt: the 10-year and 20-year par yields, every business day from 1 September to 30 December 2022, with
    the four dates of the text."""
    g = gilts()
    return {"days": list(g.index), "gilt10": g["gilt10"].to_numpy(), "gilt20": g["gilt20"].to_numpy(),
            "events": [("2022-09-23", "增长计划"), ("2022-09-28", "开始买进"), ("2022-10-14", "买进结束"),
                       ("2022-10-20", "特拉斯辞职")]}


def debt_panel() -> dict:
    """fig:fd_debt: (a) gross debt and (b) interest, per cent of GDP, of Japan, the United States and the United Kingdom,
    2000-2025 (Japan's interest of 2025 missing)."""
    out = {"years": np.arange(2000, 2026)}
    for c in ("JPN", "USA", "GBR"):
        out[f"debt_{c}"] = am_series(c, "debt").to_numpy()
        out[f"int_{c}"] = am_series(c, "interest").to_numpy()
    return out


def yields_panel() -> dict:
    """fig:fd_yields: (a) the 10-year and 30-year JGB yields, every business day from 4 January 2024 to 30 November 2026;
    (b) the 10-year Treasury yield (monthly mean, H.15) and the midpoint of the federal funds target range (end of
    month, BIS), January 2019 to November 2026."""
    j = jgb()
    h = h15().loc["2019-01":"2026-11", "gs10"]
    r = rate("US").loc["2019-01":"2026-11"]
    assert list(h.index) == list(r.index) and len(h) == 95
    return {"days": list(j.index), "jgb10": j["jgb10"].to_numpy(), "jgb30": j["jgb30"].to_numpy(),
            "months": list(h.index), "gs10": h.to_numpy(dtype=float), "ff": r.to_numpy()}


def day_value(d: str) -> float:
    """'2022-09-23' -> a fractional year."""
    x = dt.date.fromisoformat(d)
    start = dt.date(x.year, 1, 1)
    return x.year + (x - start).days / (dt.date(x.year + 1, 1, 1) - start).days


def month_value(m: str) -> float:
    """'2020-04' -> 2020.25, the start of the month."""
    y, k = m.split("-")
    return int(y) + (int(k) - 1) / 12


def figures_data() -> None:
    a = gilt_panel()
    assert len(a["days"]) == 84 and all(d in a["days"] for d, _ in a["events"])
    b = debt_panel()
    assert len(b["years"]) == 26 and np.isnan(b["int_JPN"][-1]) and not np.isnan(b["int_JPN"][:-1]).any()
    c = yields_panel()
    assert len(c["days"]) == 708 and not np.isnan(c["gs10"]).any()
    print("ok the data of the figures")


# ---------------------------------------------------------------------------------------------------
# 7. The book
# what other chapters tell: (words of this chapter, chapter where it is told, words there)
EVENTS = [(GUIDE, "ch74_inflation21", GUIDE),
          ("\\chref{ch:consensus}讲过，英国的利率由这个委员会投票决定", "ch55_consensus", "货币政策委员会"),
          ("\\chref{ch:zlb}讲过的量化宽松", "ch66_zlb", "\\textbf{量化宽松}"),
          ("\\chref{ch:inflation21}讲过，2022 年欧元区的能源价格涨得很猛", "ch74_inflation21",
           "其中的能源 2022 年 3 月同比涨了 44.1\\%"),
          ("\\chref{ch:budget}讲过，基本盈余是税收减去不含利息的支出", "ch50_budget",
           "\\textbf{基本盈余}（primary surplus）是税收减去不含利息的支出"),
          ("鲍威尔（Jerome H. Powell，1953 年生）", "ch63_minsky", "鲍威尔（Jerome H. Powell，1953 年生）"),
          ("中央银行管住通胀，财政当局迟早要调整盈余，债务由未来的税收来还，这叫货币主导", "ch01_intro",
           "中央银行管住通胀，财政当局迟早要调整盈余，债务由未来的税收来还，这叫货币主导"),
          ("财政的盈余不调整，物价或铸币税去适应债务，这叫财政主导", "ch01_intro", "财政的盈余不调整，物价或铸币税去适应债务"),
          ("用他们的话说，货币当局现在紧一点，只能以后松一点", "ch50_budget", "用他们的话说，货币当局现在紧一点，只能以后松一点"),
          ("只要债务不能永远靠借新还旧，今天的债务就等于将来全部基本盈余的现值", "ch50_budget", "借新还旧"),
          ("今天的法定货币没有到期日，但它仍然是负债，它的价值仍然取决于政府的预算约束", "ch12_songming",
           "今天的法定货币没有到期日，但它仍然是负债，它的价值仍然取决于政府的预算约束"),
          ("国家规定用什么缴税，就给了这种货币一个需求的底", "ch13_silver", "国家规定用什么缴税，就给了这种货币一个需求的底"),
          ("罗马的贬值是为了给军队发饷", "ch07_greekroman", "罗马的贬值是为了给军队发饷"),
          ("元禄改铸是通过降低成色征的一笔税，铸币税率约 32\\%", "ch17_tokugawa", "元禄改铸是通过降低成色征的一笔税，铸币税率约 32\\%"),
          ("劳（John Law, 1671—1729）", "ch01_intro", "劳（John Law, 1671—1729）"),
          ("1720 年初，发钞银行并入了包税的公司，公司的首脑又当上了财政大臣", "ch16_mercantilism",
           "1720 年初，发钞银行并入了包税的公司，公司的首脑又当上了财政大臣"),
          ("政府持续有缺口，又借不到别的钱，中央银行就会面对越来越大的融资压力", "ch26_weimar",
           "政府持续有缺口，又借不到别的钱，中央银行就会面对越来越大的融资压力"),
          ("日本银行既要减轻政府的利息负担，又要让卖出顺利，就无法提高利率", "ch30_alternatives",
           "日本银行既要减轻政府的利息负担，又要让卖出顺利，就无法提高利率"),
          ("高桥是清（1854—1936）死后，政府可以从中央银行轻易得到信用，最终丧失了财政纪律", "ch30_alternatives",
           "最终丧失了财政纪律"),
          ("1947 年的《财政法》第 5 条禁止日本银行承购国债", "ch30_alternatives", "1947 年的《财政法》第 5 条禁止日本银行承购国债"),
          ("利率一旦钉住，中央银行买进多少国债，就由市场决定了", "ch34_warfinance", "按 ⅜\\% 的年贴现率买进所有送来的国库券"),
          ("萨金特讲的德国，政府不再向中央银行追加借款、预算转为平衡与通胀停止，是同时发生的", "ch52_hyperinflation",
           "德国，政府不再向中央银行追加借款、预算转为平衡与通胀停止，是同时发生的"),
          ("把印钞的权力交给英格兰银行，比交给政府本身要好得多", "ch19_bullion", "与把它交给政府本身的现代办法相比，要好得多"),
          ("独立有一个前提，财政要让步", "ch49_credibility", "独立有一个前提，财政要让步"),
          ("税款、国债发行与财政支出都经过中央银行的账户", "ch04_money", "税款、国债发行与财政支出都经过中央银行的账户"),
          ("\\chref{ch:minsky}讲过现代货币理论", "ch63_minsky", "\\textbf{现代货币理论}（Modern Money Theory，MMT；本书的概括）"),
          ("勒纳（Abba P. Lerner, 1903—1982）", "ch01_intro", "勒纳（Abba P. Lerner, 1903—1982）"),
          ("勒纳与国定货币一派", "ch63_minsky", "Wray 1998 年在利维研究所的工作论文里梳理了国定货币的看法"),
          ("一个重要的分别在于国债用不用本国央行发行的货币偿付", "ch69_eurocrisis",
           "一个重要的分别在于国债用不用本国央行发行的货币偿付（本书的解读）"),
          ("日本银行能不能在政府需要低利率的时候继续加息、减少买入，至今没有定论", "ch67_abenomics",
           "日本银行能不能在政府需要低利率的时候继续加息、减少买入，至今没有定论"),
          ("名义增长比利率高出的那一截，2025 年还有 3.07 个百分点", "ch70_stagnation",
           "名义增长比利率高出的那一截，2025 年还有 3.07 个百分点"),
          ("\\chref{ch:abenomics}讲过的收益率曲线控制", "ch67_abenomics", "\\chapter{安倍经济学与收益率曲线控制}"),
          ("\\chref{ch:naturalrate}讲过的牺牲率", "ch44_naturalrate", "\\textbf{牺牲率}（sacrifice ratio）"),
          (NEXT, "ch76_hierarchy", "\\guidequestion{" + NEXT + "}")]
# the chapters this chapter names, with their files
LATER = {"ch:budget": "ch50_budget", "ch:minsky": "ch63_minsky", "ch:abenomics": "ch67_abenomics",
         "ch:consensus": "ch55_consensus", "ch:zlb": "ch66_zlb", "ch:inflation21": "ch74_inflation21",
         "ch:intro": "ch01_intro", "ch:songming": "ch12_songming", "ch:silver": "ch13_silver",
         "ch:greekroman": "ch07_greekroman", "ch:tokugawa": "ch17_tokugawa", "ch:mercantilism": "ch16_mercantilism",
         "ch:weimar": "ch26_weimar", "ch:alternatives": "ch30_alternatives", "ch:warfinance": "ch34_warfinance",
         "ch:hyperinflation": "ch52_hyperinflation", "ch:bullion": "ch19_bullion", "ch:credibility": "ch49_credibility",
         "ch:money": "ch04_money", "ch:eurocrisis": "ch69_eurocrisis", "ch:stagnation": "ch70_stagnation",
         "ch:hierarchy": "ch76_hierarchy", "ch:naturalrate": "ch44_naturalrate"}
# the chapters that point here
POINTERS = ("ch01_intro", "ch04_money", "ch07_greekroman", "ch11_medieval", "ch12_songming", "ch13_silver",
            "ch16_mercantilism", "ch17_tokugawa", "ch19_bullion", "ch26_weimar", "ch30_alternatives", "ch34_warfinance",
            "ch49_credibility", "ch50_budget", "ch52_hyperinflation", "ch63_minsky", "ch66_zlb", "ch67_abenomics",
            "ch70_stagnation", "ch73_pandemic", "ch74_inflation21", "parts")
# the persons of this chapter with their dates: their first mention (as a person) gives them
PERSONS = (("克沃滕", "克沃滕（Kwasi Kwarteng，1975 年生）"), ("特拉斯", "特拉斯（Liz Truss，1975 年生）"),
           ("施纳贝尔", "施纳贝尔（Isabel Schnabel，生卒年未详）"), ("鲍威尔", "鲍威尔（Jerome H. Powell，1953 年生）"),
           ("劳（John", "劳（John Law, 1671—1729）"), ("高桥是清", "高桥是清（1854—1936）"),
           ("勒纳", "勒纳（Abba P. Lerner, 1903—1982）"), ("亨特", "亨特（Jeremy Hunt，1966 年生）"),
           ("库克", "库克（Lisa D. Cook，生卒年未详）"), ("特朗普", "特朗普（Donald Trump，1946 年生）"),
           ("沃什", "沃什（Kevin M. Warsh，1970 年生）"), ("罗伯茨", "罗伯茨（John G. Roberts Jr.，1955 年生）"),
           ("托马斯", "托马斯（Clarence Thomas，1948 年生）"))
# the persons of other chapters, in their forms there
OTHER_LIVES = (("高桥是清（1854—1936）", "ch30_alternatives"),)


def book(F, Q):
    """Life dates and what other chapters tell."""
    t = tex_text()
    for here, ch, there_ in EVENTS:
        assert here in t, here
        assert there_ in chapter(ch), (ch, there_)
    assert chapter("ch74_inflation21").rstrip().endswith(GUIDE)
    for words, ch in OTHER_LIVES:
        assert words in t and words in chapter(ch), (words, ch)
    named = set(re.findall(r"\\chref\{(ch:[^}]+)\}", t)) | set(re.findall(r"\\nameref\{(ch:[^}]+)\}", t))
    assert named == set(LATER), sorted(named ^ set(LATER))
    for label, ch in LATER.items():
        assert f"\\label{{{label}}}" in (ROOT / "zh" / f"{ch}.tex").read_text(encoding="utf-8"), (label, ch)
    for ch in POINTERS:
        assert re.search(r"\\(?:chref|ref|nameref)\{ch:fiscaldominance\}", chapter(ch)), ch
    body = t[t.index("\\end{chapterguide}"):]
    for name, words in PERSONS:
        assert body.count(words) == 1, name
        first = body.index(name)
        assert first == body.index(words), name                        # the first mention gives the dates
    # the Latin-script authors carry no dates; Cook's and Schnabel's were not found
    for name in ("Leeper", "Sims", "Woodford", "Buiter", "Cochrane", "Cannan", "Shizume", "Kelton", "Drumetz", "Pfister",
                 "Tymoigne", "Wray", "Loyo"):
        assert not re.search(name + r"（[^）]*(?:年生|\d{4}—\d{4}|生卒年)", t), name
    say("库克的规范档只有姓名，没有生卒年", "施纳贝尔的规范档也没有生卒年", "本书没有查到她的生年")
    has("loc_cook_src", "Lisa DeNell Cook, of Michigan"), has("loc_warsh_src", "Kevin M. Warsh, of New York")
    print(f"ok {len(EVENTS)} statements of other chapters, {len(LATER)} other chapters named, {len(POINTERS)} chapters "
          f"point here, {len(PERSONS)} persons first named with their dates")


# the bibliography item of each document of the snapshot
ITEM_OF = {"ukgp22_75": "ukgp2022", "boe220928_75": "boe2022gilt", "boelegal_75": "boe2026gilt",
           "boeqb23_75": "boeqb2023", "hunt221017_75": "hmt2022oct", "hmt221017_75": "hmt2022oct",
           "truss221020_75": "truss2022", "ukkwarteng_75": "govuk75", "ukhunt_75": "govuk75", "uktruss_75": "govuk75",
           "leeper91_75": "leeper1991", "sims16_75": "sims2016", "buiter01_75": "buiter2001",
           "cochrane23_75": "cochrane2023", "cochrane24_75": "cochrane2024", "cochrane25_75": "cochrane2025",
           "boj251219_75": "boj2025dec", "powell260111_75": "powell2026jan", "fed260515_75": "fed2026",
           "fed260522_75": "fed2026", "fed261209_75": "fed2026", "fedcook_75": "fed2026", "scotus26_75": "trumpcook2026",
           "schnabel260507_75": "schnabel2026", "loc_truss75": "loc75", "loc_kwarteng75": "loc75",
           "loc_hunt75": "loc75", "loc_trump75": "loc75", "loc_warsh75": "loc75", "loc_cook75": "loc75",
           "loc_schnabel75": "loc75", "scbio_75": "scotusbio2026"}
DATA_ITEMS = {"boe2026gilt", "mof2026jgb"}
OWN = set(ITEM_OF.values()) | DATA_ITEMS
# the works of other chapters' blocks this chapter cites
OTHERS = {"ameco50", "h15data", "bis2026infl", "loc63", "tymoigne2013", "drumetz2021"}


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


def pages(src: str, which: int) -> list[int]:
    """The printed (which=1) or PDF (which=2) pages of the rows of a PDF (not its unnumbered pages)."""
    ps = []
    for r in _own().itertuples():
        if r.file == src and not r.juan.startswith("unnumbered"):
            m_ = re.fullmatch(r"p\. (-?\d+) \(PDF p\. (\d+)\)", r.juan)
            ps.append(int(m_.group(which)))
    return ps


def page_list(src: str) -> str:
    """What the bibliography says of the pages of a document."""
    printed = [p for p in pages(src, 1) if p > 0]
    pdf = pages(src, 2)
    if src == "cochrane23_75":
        return f"第 {runs(printed)} 页（PDF 第 {runs(pdf)} 页；缩写稿删了一些章，页码不是固定的差）"
    off = OFFSETS[src]
    if off == 0:
        return f"第 {runs(printed)} 页（印刷页码 = PDF 页码）"
    special = sorted({p for p in pdf if (src, p) in SPECIAL})
    names = {("ukgp22_75", 1): "封面（PDF 第 1 页）", ("ukgp22_75", 2): "扉页（PDF 第 2 页）",
             ("buiter01_75", 3): "摘要（第 5 页，PDF 第 3 页）"}
    head = "、".join(names[(src, p)] for p in special) + ("与" if special else "")
    rest = [p for p in pdf if (src, p) not in SPECIAL]
    tail = "".join(f"，与末尾不编页码的编者说明（PDF 第 {p} 页）" for s_, p in sorted(UNNUMBERED)
                   if s_ == src and (_own()["juan"] == f"unnumbered (PDF p. {p})").any())
    return (f"{head}第 {runs([p + off for p in rest])} 页（PDF 第 {runs(rest)} 页；"
            f"印刷页码 = PDF 页码 {'+' if off >= 0 else '−'} {abs(off)}）{tail}")


@lru_cache(maxsize=None)
def block() -> tuple[str, dict[str, str], dict[str, str]]:
    """The bibliography block of Chapter 75, its items and all items of the bibliography."""
    bib = (ROOT / "references_zh.tex").read_text(encoding="utf-8")
    start = bib.index("% ---- 第 75 章")
    following = re.search(r"^% ---- 第 \d+ 章", bib[start + 1:], re.MULTILINE)
    end = start + 1 + following.start() if following else bib.index("\\end{thebibliography}")
    text = bib[start:end]
    assert bib.index("% ---- 第 74 章") < start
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
    for words in ("under the Open Government Licence v3.0", "in the public domain",
                  "whose page permits reproduction with the source acknowledged",
                  "short phrases in Chinese translation only, otherwise paraphrased", "The copies read are not committed",
                  "No figure, chart or table of any source is reproduced",
                  "Leeper's first footnote, the dedication, permissions and acknowledgements of Cochrane's manuscript",
                  "the acknowledgements and contact block of Buiter's working paper",
                  "the social-media handle on the GOV.UK page of Elizabeth Truss",
                  "the notice of the Supreme Court's preliminary print and the family details of the Court's page of its "
                  "members are left out"):
        assert words in lic, words
    assert "@" not in str(m)
    for words in ("each PDF quotation was found on the one PDF page its juan column gives",
                  "the rules (2.6) and (2.7) on p. 134 and the roots and the four regions on p. 138 were read from the "
                  "page images", "the chapter attributes to the Court only words of its opinion",
                  "The IMF's projections are quoted as Schnabel gives them",
                  "The facts of the case (the letter of 20 August 2025, the President's posts and words, the removal, "
                  "the injunction and the stay) are quoted from the opinion of the Court, part I-B"):
        assert words in m["notes"], words
    text, items, allitems = block()
    assert FETCH in unescape(text)
    for words in ("fiscal75\\_facts", "fiscal75\\_gilts", "fiscal75\\_jgb", "fiscal75\\_ameco", "stagnation\\_us",
                  "inflation21\\_series", "minsky\\_facts"):
        assert words in text, words
    assert f"共 {len(items)} 条" in text
    assert set(items) == OWN, sorted(set(items) ^ OWN)
    for key in OWN - {"loc75", "boe2026gilt", "mof2026jgb"}:
        assert "正文里的中文是本书的翻译" in items[key], key
    for key in ("leeper1991", "sims2016", "buiter2001", "cochrane2023", "cochrane2024", "cochrane2025"):
        assert "不随本书分发" in items[key] and "仍在版权期内" in items[key], key
    for key in ("ukgp2022", "hmt2022oct", "truss2022", "govuk75", "boe2026gilt"):
        assert "Open Government Licence" in items[key], key
    assert "Reproduction is permitted provided that the source is acknowledged" in items["schnabel2026"]
    assert "社交媒体账号不引" in items["govuk75"] and "提要" in items["trumpcook2026"]
    # every document is named by its URL and SHA-256
    for key, s in m["sources"].items():
        body = allitems[ITEM_OF[key]]
        assert unescape(s["url"]) in unescape(body), key
        assert s["sha256"] in body, key
    # the pages of each PDF, as the snapshot's rows have them
    for src in list(OFFSETS) + ["cochrane23_75"]:
        want = page_list(src)
        assert want in allitems[ITEM_OF[src]], (src, want)
    # the data items: their URLs and the SHA-256 of the downloads
    for snap, key, item in (("fiscal75_gilts", "boe_iadb75", "boe2026gilt"), ("fiscal75_jgb", "mof_jgb75", "mof2026jgb")):
        d = load_snapshot(snap)[1]["documents"][key]
        assert d["sha256"] in allitems[item] and unescape(d["url"]) in unescape(allitems[item]), item
        assert f"{snap.replace('_', chr(92) + '_')}.csv" in items[item] and "2026 年 12 月 17 日下载" in items[item], item
    # the other chapters' items say what this chapter uses
    for item in OTHERS:
        assert "第 75 章另用" in allitems[item], item
    cited = {k.strip() for c in re.findall(r"\\cite\{([^}]+)\}", tex_text()) for k in c.split(",")}
    assert cited <= set(allitems), sorted(cited - set(allitems))
    own = set(items)
    others = cited - own
    assert others == OTHERS, sorted(others ^ OTHERS)
    assert own <= cited, sorted(own - cited)
    print(f"ok {len(cited)} works cited, {len(items)} in the bibliography block of Chapter 75")


MARKERS = {"本书的解读": 24, "本书的计算": 16, "本书的概括": 16, "本书的设定": 2, "本书的核对": 7, "本书的推导": 2}
KEY_TERMS = (("主动的政策", "active policy"), ("被动的政策", "passive policy"),
             ("财政价格理论", "fiscal theory of the price level"), ("估值方程", "valuation equation"),
             ("负债驱动投资", "liability-driven investment，LDI"))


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
                "名单说", "报告显示", "战略说", "框架说", "回顾说", "意见说", "提要说", "规范档说"):
        assert bad not in t, bad
    for bad in ("的一方可以说", "一方可以回应", "可以这样回应"):
        assert bad not in t, bad
    frame = re.compile(r"按[^，。；“”]{0,40}?的(?:说法|转述|解释|估计|叙述|描述|判断|概括|统计|数|记录|计算|整理|表|指数|数据库|定义|分类|综述|数据|区分|说明|模型|汇率|大事记|写法|日平均|月平均|口径|资产负债表|年表|模拟|设定|参数|预计|月度数据|整数|序列|工作簿|名义 GDP|日数据|审计|月度指数|数字|CPI 指数|乘数|奥肯定律|规定|实际价格|费雪关系|方程|名单|分法|框架)")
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
    assert t.count("\\begin{compare}") == 2 and t.count("\\begin{case}") == 1 and t.count("\\begin{pitfall}") == 0
    assert t.count("\\cmpsum{") == 2
    raw = TEX.read_text(encoding="utf-8")
    assert len(re.findall(r"\\end\{compare\}\n% 据: ", raw)) == 2
    # a compare box comes after the terms it uses
    for term, box in (("主动的政策", "主动与被动：Leeper（1991）的区域 I 与区域 II"),
                      ("财政价格理论", "财政决定物价的两种理论：现代货币理论与财政价格理论")):
        assert t.index("\\textbf{" + term + "}") < t.index(box), term
    assert t.index("\\chref{ch:minsky}讲过现代货币理论") < t.index("财政决定物价的两种理论")
    assert t.count("\\begin{deeper}[史料说明]") == 1 and t.count("\\begin{deeper}") == 1
    assert t.count("\\begin{keyeq}") == 2 and t.count("\\begin{equation}") == 0 and t.count("\\begin{align}") == 0
    assert t.count("\\begin{example}") == 3 and t.count("\\fig{") == 3 and t.count("\\begin{table}") == 0
    for label in ("fig:fd_debt", "fig:fd_gilt", "fig:fd_yields"):
        assert f"{{{label}}}" in t and f"\\figref{{{label}}}" in t, label
    for label in ("ex:fiscaldominance-regions", "ex:fiscaldominance-ftpl", "ex:fiscaldominance-japan"):
        assert f"\\label{{{label}}}" in t and f"\\exref{{{label}}}" in t, label
    assert "\\label{eq:fiscaldominance-rules}" in t and "\\eqref{eq:fiscaldominance-valuation}" in t
    case = t[t.index("\\begin{case}"):t.index("\\end{case}")]
    assert "日本" in case[:20]                                   # the case box is outside the US and the UK
    body = t[t.index("\\end{chapterguide}"):]
    body = re.sub(r"\\(?:sub)*section\{[^}]*\}", lambda m_: " " * len(m_.group(0)), body)
    for term, en in KEY_TERMS:
        bold = f"\\textbf{{{term}}}（{en}）"
        assert t.count(bold) == 1, bold
        assert body.index(term) == body.index(bold) + len("\\textbf{"), term
    assert "蓝色" not in t                                     # the second series is amber, dashed
    for words in ("紫色", "琥珀色虚线", "浅紫色细线", "灰色点线"):
        assert words in t, words
    k = t.index("\\fig{fd_yields}")
    cap = t[k:t.index("{fig:fd_yields}", k)]
    assert "不是国际清算银行的官方译文" in cap
    print("ok " + "，".join(f"{w_} {t.count(w_)}" for w_ in MARKERS))


def main() -> None:
    df = _rows()
    F, Y, Q = facts(), years(), quotes()
    check_readings(df)
    check_text(df)
    check_data()
    example_regions(F)
    example_ftpl(F)
    example_japan(F)
    for part in (guide, opening, world, leeper, ftpl, history, mmt, uk, now, debate, sources_box, legacy, takeaways,
                 ending, headings):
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
