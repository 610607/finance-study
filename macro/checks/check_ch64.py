"""Chapter 64 (2008 年金融危机): every number and every quotation in zh/ch64_gfc.tex.

    python3 checks/check_ch64.py

Inputs:
  gfc_facts                     quotations of the chapter's sources with their page: the Financial Crisis Inquiry
                                Report (2011), Gorton (2008), Gorton and Metrick (2009), Taylor (2007), two chapters and
                                the English page of the report of Iceland's Special Investigation Commission (2010), the
                                Federal Reserve's results of the SCAP (2009), Bernanke's speeches of 2008, 2009 and
                                January 2010 and his testimony of September 2010, the Federal Reserve's press releases
                                of 8 and 13 October 2008, the G20's statement at Pittsburgh (2009), the Library of
                                Congress's record of Paulson. data/fetch/verify_web_quotes.py checks the quotations;
                                data/fetch/gfc64.py fetches the documents and checks each quotation on its page
  gfc_cp                        the Federal Reserve Board's commercial paper outstanding, weekly, 2006-2009
  gfc_rates                     H.15: the three-month eurodollar deposit rate and the three-month Treasury bill rate,
                                daily, 2006-2009
  gfc_fed                       H.4.1: the Federal Reserve's assets by line, Wednesdays, 2007-2010
  gfc_home                      Shiller's real home price index, monthly, 1990-2012
  gfc_us                        the BEA's quarterly real GDP (A191RX), 2005-2011
  REUSED                        Bernanke's and Taylor's records (Chapters 28 and 54), Bagehot, Sprague and the Federal
                                Reserve Act (Chapter 23), Rockoff (Chapter 18), Bäckström's record (Chapter 58), checked
                                by the scripts of their chapters
  zh/...                        the statements of other chapters that this chapter repeats (EVENTS, told()); the
                                chapters that point here (POINTERS)

This script

1. reads the numbers of every row of gfc_facts from its quotation by the rules of READINGS and compares them with the
   value column;
2. finds every “…” of the text among the renderings of TRANSLATIONS, and the words of the source each one renders
   (KEYWORDS) in the rows; the quotations stay short;
3. checks each number of the text with said(): the phrase is in the text and each number is the value of a row, a
   number another chapter prints, a result of the book's examples or of its measures on the data; every Arabic number
   of the text must lie in a phrase said() read (coverage()); every chain a = b of plain arithmetic in the text's math
   holds (arithmetic());
4. checks the two examples (the tranches and the resecuritization with exact fractions, the threshold by SciPy's
   brentq; the haircut and the forced sale), the measures on the data (the peak and fall of asset-backed commercial
   paper, the spread, the book's seven groups of the Federal Reserve's assets, the home price index, real GDP), the data
   of the figures (figsrc/fig_ch64.py imports them from here), the life dates, what other chapters tell, the licences
   and the bibliography block;
5. lists the rows no "% 据:" anchor of the text names (common.anchors).

Set CH64_TEX to a scratch copy of the chapter to run the checks on it (mutation tests).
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
from scipy.optimize import brentq

from common import ROOT, anchors, load_snapshot, quoted

TEX = Path(os.environ.get("CH64_TEX", ROOT / "zh" / "ch64_gfc.tex"))    # a scratch copy for mutation tests
GUIDE = "一个住房市场的问题，怎样演变成全球金融体系的挤兑？"
NEXT = "主流模型为什么几乎没看见这场危机？危机之后多了哪些新工具？"     # Chapter 65's guide question
FETCH = "data/fetch/gfc64.py"
SNAP = "gfc_facts"
# the rows of other snapshots this chapter relies on, with the script that fetches each snapshot
REUSED = {"depressionus_facts": ("data/fetch/depressionus28.py", ("loc_bernanke",)),
          "newkeynesian_facts": ("data/fetch/newkeynesian54.py", ("loc_taylor",)),
          "goldstandard_facts": ("data/fetch/verify_web_quotes.py", ("bg_ultimate", "bg_first", "sp_knick", "sp_lcdef",
                                                                     "sp_lc1907", "sp_premium", "fr_preamble")),
          "smith_facts": ("data/fetch/verify_web_quotes.py", ("rk_300k",)),
          "japanbubble_facts": ("data/fetch/japanbubble58.py", ("loc_backstrom",))}
# the data snapshots of this chapter, fetched by the same script
DATA = ("gfc_cp", "gfc_rates", "gfc_fed", "gfc_home", "gfc_us")


# ---------------------------------------------------------------------------------------------------
# Loaders
@lru_cache(maxsize=None)
def _own() -> pd.DataFrame:
    df, m = load_snapshot(SNAP, dtype=str, keep_default_na=False)
    assert 64 in m["used_in"] and m["fetch"] == FETCH
    assert df["id"].is_unique
    return df


@lru_cache(maxsize=None)
def _rows() -> pd.DataFrame:
    """The rows of gfc_facts and the rows of other snapshots that the chapter relies on."""
    parts = [_own().assign(snapshot=SNAP)]
    for name, (fetch, ids) in REUSED.items():
        df, m = load_snapshot(name, dtype=str, keep_default_na=False)
        assert 64 in m["used_in"] and m["fetch"].startswith(fetch), name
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


# ---------------------------------------------------------------------------------------------------
# The data
def data(name: str, **kw) -> tuple[pd.DataFrame, dict]:
    df, m = load_snapshot(name, **kw)
    assert name in DATA and 64 in m["used_in"] and m["fetch"] == FETCH, name
    return df, m


@lru_cache(maxsize=None)
def cp() -> pd.DataFrame:
    """Commercial paper outstanding, billions of dollars, Wednesdays: asset-backed (abcp) and financial."""
    df, m = data("gfc_cp", parse_dates=["date"])
    assert "millions of dollars" in m["series"]
    return df.set_index("date") / 1000


@lru_cache(maxsize=None)
def rates() -> pd.DataFrame:
    """H.15, per cent a year, business days: the three-month eurodollar deposit and the three-month Treasury bill."""
    return data("gfc_rates", parse_dates=["date"])[0].set_index("date")


@lru_cache(maxsize=None)
def spread() -> pd.Series:
    """The eurodollar rate less the Treasury bill rate, percentage points, on the days both are published."""
    r = rates().dropna()
    return (r.eurodollar - r.tbill).round(10)


# the book's seven groups of the Federal Reserve's assets (H.4.1 lines); 'other' is the total less the six
GROUPS = {"treasury": ("treasury",), "agency_mbs": ("agency", "mbs"),
          "bank": ("taf", "primary", "secondary", "seasonal"),
          "market": ("pdcf", "amlf", "cpff", "mmiff", "talf", "talf_llc"),
          "rescue": ("ml1", "ml2", "ml3", "aig", "aia_alico"), "swaps": ("swaps",)}


@lru_cache(maxsize=None)
def fed() -> pd.DataFrame:
    """The Federal Reserve's assets, billions of dollars, Wednesdays: the total, the lines and the seven groups."""
    df, m = data("gfc_fed", parse_dates=["date"])
    assert "millions of dollars" in m["series"]
    x = df.set_index("date").fillna(0) / 1000
    for g, lines in GROUPS.items():
        x[g] = x[list(lines)].sum(axis=1)
    x["other"] = x.total - x[list(GROUPS)].sum(axis=1)
    return x


@lru_cache(maxsize=None)
def home() -> pd.Series:
    """Shiller's real home price index, 1890 = 100, monthly."""
    df, m = data("gfc_home")
    assert "1890 = 100" in m["series"]
    s = pd.Series(df["index"].to_numpy(float), index=pd.PeriodIndex.from_fields(year=df.year, month=df.month, freq="M"))
    return s


@lru_cache(maxsize=None)
def gdp() -> pd.Series:
    """Real GDP, chained dollars, quarterly at annual rates (A191RX)."""
    df, m = data("gfc_us")
    return pd.Series(df.A191RX.to_numpy(float), index=pd.PeriodIndex(df.date, freq="Q"))


def day(s: str) -> pd.Timestamp:
    return pd.Timestamp(s)


def told(ch: str, words: str) -> list[float]:
    """The numbers another chapter prints in the words (its own script checks them)."""
    assert words in chapter(ch), (ch, words)
    return [figure(x) for x in AMOUNT.findall(mask(words))]


# ---------------------------------------------------------------------------------------------------
# 1. Readings of the quotations
SMALL = {"thirty": 30, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
         "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "fourteen": 14, "fifteen": 15, "twenty": 20, "sixty": 60,
         "zero": 0}


def cardinal(s: str) -> float:
    """An English cardinal: 'three', 'thirty-one'."""
    return float(sum(SMALL.get(w, 0) for w in s.lower().replace("-", " ").split()))


def figure(s: str) -> float:
    """'1,295,000', '.93', '-0.4', '−5.0' and full-width digits."""
    return float(unicodedata.normalize("NFKC", s).replace(",", "").replace("−", "-"))


def mixed(s: str) -> float:
    """'2-1/2' as 2.5."""
    whole, frac = s.split("-")
    n, d = frac.split("/")
    return float(whole) + float(n) / float(d)


HOW = {"num": figure, "card": cardinal, "mixed": mixed}
# id -> [(phrase, how)], in order. A phrase 'context|word' is searched from the end of the previous match and read from
# `word`. The rows that READINGS does not name read nothing.
READINGS: dict[str, list[tuple[str, str]]] = {
    'fc_date': [('January |2011', 'num')],
    'fc_26m': [('than |26', 'num')],
    'fc_4m': [('About |four', 'card')],
    'fc_11tn': [('$|11', 'num')],
    'fc_created': [('May |2009', 'num')],
    'fc_panel': [('independent, |10', 'num')],
    'fc_buck_nav': [('below $|1', 'num')],
    'fc_debt_3_36': [('From |1978', 'num'), ('to |2007', 'num'), ('$|3', 'num'), ('$|36', 'num')],
    'fc_top10': [('By |2005', 'num'), ('the |10', 'num'), ('held |55', 'num'), ('in |1990', 'num')],
    'fc_profits': [('in |2006', 'num'), ('constituted |27', 'num'), ('from |15', 'num'), ('in |1980', 'num')],
    'fc_5banks': [('of |2007', 'num'), ('the |five', 'card')],
    'fc_lev40': [('high as |40', 'num'), ('only $|1', 'num')],
    'fc_lev3pct': [('a |3', 'num')],
    'fc_gse75': [('end of |2007', 'num'), ('at |75', 'num')],
    'fc_perhh': [('from |2001', 'num'), ('to |2007', 'num'), ('than |63', 'num'), ('$|91,500', 'num'), ('$|149,500', 'num')],
    'fc_aig79': [('$|79', 'num')],
    'fc_moody45000': [('From |2000', 'num'), ('to |2007', 'num'), ('nearly |45,000', 'num')],
    'fc_six': [('with |six', 'card'), ('early |2010', 'num')],
    'fc_30day': [('In |2006', 'num'), ('on |30', 'num')],
    'fc_83pct': [('|83', 'num')],
    'fc_mmf_dollar': [('full $|1', 'num')],
    'fc_cdo700': [('Between |2003', 'num'), ('and |2007', 'num'), ('rose |27', 'num'), ('$|4', 'num'), ('nearly $|700', 'num')],
    'fc_abcp_12': [('mid-|2007', 'num'), ('$|1.2', 'num')],
    'fc_bnp': [('August |9', 'num'), ('from |three', 'card')],
    'fc_bnp_20': [('plunged |20', 'num'), ('than |two', 'card'), ('$|2.2', 'num')],
    'fc_bear18': [('March |10', 'num'), ('approximately $|18', 'num')],
    'fc_bear142': [('March |12', 'num'), ('$|1.1', 'num'), ('from |142', 'num')],
    'fc_bear2': [('mere $|2', 'num')],
    'fc_bear_week': [('in |one', 'card')],
    'fc_133': [('section |13', 'num'), ('(|3', 'num')],
    'fc_ml29': [('$|29.97', 'num')],
    'fc_jpm2': [('for $|2', 'num')],
    'fc_gse_cons': [('September |7', 'num'), (', |2008', 'num')],
    'fc_dow500': [('than |500', 'num'), ('$|700', 'num')],
    'fc_lehman_size': [('about |8,000', 'num'), ('$|600', 'num'), ('than |100,000', 'num'), ('about |26,000', 'num')],
    'fc_aig85': [('$|85', 'num')],
    'fc_aig_loss': [('$|99.3', 'num'), ('year, |2008', 'num')],
    'fc_aig_tarp': [('$|49.1', 'num')],
    'fc_bernanke_worst': [('October of |2008', 'num')],
    'fc_bernanke_12': [('the 13, |13', 'num'), ('States, |12', 'num')],
    'fc_house_no': [('September |29', 'num'), ('$|700', 'num'), ('fell |7', 'num'), ('fell |16', 'num')],
    'fc_prime349': [('$|349', 'num'), ('within |three', 'card'), ('another $|85', 'num')],
    'fc_62funds': [('next |two', 'card'), ('years, |62', 'num')],
    'fc_cpp_div': [('a |5', 'num'), ('first |five', 'card'), ('to |9', 'num')],
    'fc_cpp_707': [('about $|188', 'num'), ('end of |2008', 'num'), ('invest $|205', 'num'), ('in |707', 'num')],
    'fc_lehman_ch11': [('September |15', 'num'), ('Chapter |11', 'num')],
    'fc_primary_buck': [('September |16', 'num')],
    'gr_quarter': [('$|6', 'num')],
    'gr_subprime12': [('in |2005', 'num'), ('and |2006', 'num'), ('about $|1.2', 'num'), ('which |80', 'num')],
    'gr_abcp404': [('December |2007', 'num'), ('$|404', 'num'), ('of $|1.2', 'num'), ('about |34', 'num')],
    'gr_nr_run': [('September |15', 'num'), ('in |150', 'num')],
    'gr_nr_1bn': [('£|1', 'num'), ('to |4', 'num'), ('-|5', 'num')],
    'gm_date': [('This version: November |13', 'num'), (', |2009', 'num')],
    'gm_1930s': [('the |1930', 'num')],
    'gm_cap100k': [('$|100,000', 'num')],
    'gm_example': [('of $|100', 'num'), ('for $|80', 'num'), ('for $|88', 'num'), ('is |10', 'num')],
    'gm_example_b': [('is |20', 'num')],
    'gm_index50': [('early |2007', 'num'), ('nearly |50', 'num'), ('late |2008', 'num')],
    'gm_stopped': [('of |100', 'num')],
    'gm_10tn': [('$|10', 'num')],
    'gm_2tn': [('say, |20', 'num'), ('$|2', 'num')],
    'gm_ratio630': [('about |six', 'card'), ('in |1990', 'num'), ('of |30', 'num'), ('in |2007', 'num')],
    'gm_t_idx_h1': [('3.81 |0.0', 'num')],
    'gm_t_idx_h2': [('5.37 |3.9', 'num')],
    'gm_t_idx_08': [('81.55 |27.2', 'num')],
    'gm_t_cdo': [('129.33 |53.5', 'num')],
    'gm_t_unpriced': [('99.33 |68.0', 'num')],
    'tay_below': [('from |2003', 'num'), ('to |2006', 'num'), ('previous |two', 'card')],
    'tay_biggest': [('turbulent |1970', 'num')],
    'tay_saving': [('was |21', 'num'), ('in |2003', 'num'), ('with |25', 'num'), ('early |1970', 'num')],
    'sicpg_date': [('April |12', 'num'), (' |2010', 'num')],
    'sicpg_est': [('December |2008', 'num')],
    'sic_50pct': [('nearly |50', 'num'), ('of |2004', 'num')],
    'sic_14bn': [('In |2005', 'num'), ('EUR |14', 'num')],
    'sic_ca16': [('of |2006', 'num'), ('over |16', 'num')],
    'sic_icesave': [('October |2006', 'num')],
    'sic_foreign50': [('In |2007', 'num'), ('over |50', 'num')],
    'sic_nordic': [('of |2008', 'num')],
    'sic_glitnir': [('Monday |29', 'num'), ('September |2008', 'num'), ('EUR |600', 'num'), ('a |75', 'num')],
    'sic_res_gl': [('evening of |7', 'num'), ('October |2008', 'num')],
    'sic_res_lb': [('evening of |6', 'num'), ('October |2008', 'num')],
    'sic_emergency': [('late on |6', 'num'), ('October |2008', 'num')],
    'sic_res_kb': [('eve of |9', 'num'), ('October |2008', 'num')],
    'sic_40pct': [('showed |40', 'num')],
    'sic_ninefold': [('of |2007', 'num')],
    'sic_nr': [('of |2008', 'num'), ('On |22', 'num'), ('; |five', 'card')],
    'scap_date': [('May |7', 'num'), (', |2009', 'num')],
    'scap_19': [('the |19', 'num')],
    'scap_600': [('the |19', 'num'), ('during |2009', 'num'), ('and |2010', 'num'), ('$|600', 'num')],
    'scap_91': [('is |9.1', 'num'), ('the |1930', 'num')],
    'scap_185': [('add $|185', 'num')],
    'scap_10of19': [('to |10', 'num'), ('the |19', 'num')],
    'scap_end2008': [('end of |2008', 'num')],
    'scap_75': [('$|75', 'num')],
    'bt_date': [('September |02', 'num'), (', |2010', 'num')],
    'bt_repo25': [('by |2-1/2', 'mixed'), ('the |four', 'card')],
    'bt_abcp200': [('almost $|200', 'num')],
    'bt_chapter11': [('Chapter |11', 'num')],
    'bt_lehman_worse': [('Chapter |11', 'num')],
    'bs09_date': [('August |21', 'num'), (', |2009', 'num')],
    'bs09_nr': [('September |2007', 'num')],
    'bs09_aig': [('$|85', 'num')],
    'bs09_mmf': [('September |19', 'num')],
    'bs09_cpff': [('October |7', 'num'), ('of |three', 'card')],
    'bs09_cut': [('October |8', 'num'), ('and |five', 'card'), ('by |50', 'num')],
    'bs09_tarp': [('October |3', 'num')],
    'bs09_oct14': [('October |14', 'num')],
    'bs09_zero': [('range of |0', 'num'), ('to |25', 'num')],
    'bs09_stress_public': [('the |19', 'num')],
    'bs09_gdp6': [('nearly a |6', 'num'), ('those |two', 'card')],
    'bs08_date': [('May |13', 'num'), (', |2008', 'num')],
    'bs08_taf': [('every |two', 'card'), ('of |28', 'num')],
    'bs08_52_90': [('from |52', 'num'), ('than |90', 'num'), ('the |11', 'num')],
    'ba_date': [('January |03', 'num'), (', |2010', 'num')],
    'ba_200bp': [('from |2002', 'num'), ('to |2006', 'num'), ('about |200', 'num'), ('this |five', 'card'), ('Taylor, |2007', 'num')],
    'ba_forecast': [('subsequent |three', 'card')],
    'ba_reasonable': [('the |2001', 'num')],
    'ba_071': [('about |0.71', 'num'), ('about $|75', 'num')],
    'ba_imf20': [('of |20', 'num')],
    'ba_11of20': [('|11', 'num'), ('the |20', 'num')],
    'swap_date': [('October |13', 'num'), (', |2008', 'num')],
    'swap_tenders': [('at |7', 'num'), ('|28', 'num'), ('and |84', 'num')],
    'cut08_date': [('October |08', 'num'), (', |2008', 'num')],
    'g20_date': [('September |24', 'num'), ('-|25', 'num'), (', |2009', 'num')],
    'g20_ccp': [('end-|2012', 'num')],
    'loc_paulson_head': [('M., |1946', 'num')],
    'loc_paulson_b': [('|1946', 'num'), ('-|03', 'num'), ('-|28', 'num')],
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
    """The numbers of a quotation by READINGS, or none."""
    return read_rule(rid, text) if rid in READINGS else []


N_QUOTED = 127
# printed page = PDF page + offset
OFFSETS = {"fcic_64": -29, "gor08_64": 130, "gm09_64": -2, "tay07_64": 462, "sic2_64": 0, "sic21_64": 0,
           "scap09_64": -1}
FRONT = {("fcic_64", 4): "title page", ("fcic_64", 9): "list of commissioners", ("gm09_64", 1): "title page",
         ("gm09_64", 2): "title page and abstract", ("scap09_64", 1): "cover"}
FRONT_ZH = {"title page": "书名页", "list of commissioners": "委员名单页", "title page and abstract": "书名页与摘要页",
            "cover": "封面"}
ROMAN = {"fcic_64": (10, 29)}                  # PDF pages 10-29 are printed ix-xxviii: roman(PDF page - 1)
WEB = ("sicpg_64", "bt10_64", "bs09_64", "bs08_64", "ba10_64", "swap08_64", "cut08_64", "g20_64")
RECORDS = ("loc_paulson64",)


def roman(n: int) -> str:
    out = ""
    for v, s in ((10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i")):
        while n >= v:
            out += s
            n -= v
    return out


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
    assert "English cardinals as numbers" in notes and "'2-1/2' as 2.5" in notes and "'charmap'" in notes
    assert "a row without rules reads none" in notes
    assert set(src) == set(df["file"]), sorted(set(src) ^ set(df["file"]))
    # the private-use digits of the inquiry report are mapped back: only there
    assert {k for k, s in src.items() if "charmap" in s} == {"fcic_64"}
    cm = src["fcic_64"]["charmap"]
    assert all(0xE000 <= ord(k) <= 0xF8FF for k in cm) and set("0123456789$%") <= set(cm.values())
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
        g = re.fullmatch(r"p\. (\d+) \(PDF p\. (\d+)\)", r.juan)
        if g:
            assert int(g.group(1)) == int(g.group(2)) + OFFSETS[r.file], (r.id, r.juan)
            continue
        g = re.fullmatch(r"p\. ([ivxl]+) \(PDF p\. (\d+)\)", r.juan)
        if g:
            lo, hi = ROMAN[r.file]
            pdf = int(g.group(2))
            assert lo <= pdf <= hi and g.group(1) == roman(pdf - 1), (r.id, r.juan)
            continue
        g = re.fullmatch(r"(.+) \(PDF p\. (\d+)\)", r.juan)
        assert g and FRONT[(r.file, int(g.group(2)))] == g.group(1), (r.id, r.juan)
    # the versions
    for key, off in OFFSETS.items():
        want = f"printed page = PDF page {'+' if off > 0 else '-'} {abs(off)}" if off else "(printed page = PDF page)"
        assert want in version(key), (key, want)
    assert "January 2011" in version("fcic_64") and "with the dissenting views" in version("fcic_64")
    assert "p. xv = PDF p. 16" in version("fcic_64") and "private use area" in version("fcic_64")
    assert "August 2008" in version("gor08_64") and "pp. 131-262" in version("gor08_64")
    assert "Working Paper No. 09-14" in version("gm09_64") and "this version 13 November 2009" in version("gm09_64")
    assert "September 2007" in version("tay07_64") and "pp. 463-476" in version("tay07_64")
    assert "chapter 2" in version("sic2_64") and "chapter 21" in version("sic21_64")
    assert "7 May 2009" in version("scap09_64")
    for key in ("bt10_64", "bs09_64", "bs08_64", "ba10_64", "swap08_64", "cut08_64"):
        assert "a work of the United States government" in version(key), key
    assert "2 September 2010" in version("bt10_64") and "21 August 2009" in version("bs09_64")
    assert "13 May 2008" in version("bs08_64") and "3 January 2010" in version("ba10_64")
    print(f"ok {len(df)} rows; {len(READINGS)} read by rules")


# ---------------------------------------------------------------------------------------------------
# 2. The quotations of the text: each “…” is a rendering of words of rows
TRANSLATIONS = {
    "跌破了一美元": ("fc_primary_buck",),
    "异常而紧急的情况": ("fc_133",),
    "污名": ("bs08_overcame",),
    "银行": ("gr_classic",),
    "不可避免": ("bs09_unsecured",),
}
# the words of the source each rendering renders, in the quotation
KEYWORDS = {
    "fc_primary_buck": ["\"broke the buck\""],
    "fc_133": ["\"unusual and exigent circumstances.\""],
    "bs08_overcame": ["the stigma problem"],
    "gr_classic": ["\"banks\""],
    "bs09_unsecured": ["unavoidable"],
}


def tex_text() -> str:
    return "\n".join(l for l in TEX.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("%"))


def text_quotations() -> list[str]:
    """The “…” of the text; the chapter's question is in the guide, and the last words are Chapter 65's question."""
    t = tex_text().rstrip()
    assert t.endswith(NEXT), "the last words are not Chapter 65's question"
    assert t.count(GUIDE) == 1 and "\\guidequestion{" + GUIDE in t
    return re.findall(r"“([^”]*)”", t)


def check_text(df: pd.DataFrame) -> None:
    ids = set(df["id"])
    used, n = set(), 0
    for qt in text_quotations():
        n += 1
        used.add(qt)
        assert qt in TRANSLATIONS, f"not listed: “{qt}”"
        for rid in TRANSLATIONS[qt]:
            assert rid in ids and rid in KEYWORDS, rid
    stale = set(TRANSLATIONS) - used
    assert not stale, f"listed but not in the text: {sorted(stale)}"
    for rid, words in KEYWORDS.items():
        for w_ in words:
            assert w_ in quotes()[rid], f"{rid}: {w_!r} not in the quotation"
    assert set(KEYWORDS) == {r for rs in TRANSLATIONS.values() for r in rs}
    for qt in used:
        assert len(qt.replace(" ", "")) <= 12, f"a long quotation: “{qt}”"
    t = tex_text()
    assert not re.findall(r"《[^》]*》", t)                    # no book titles
    for para in t.split("\n"):
        assert len(re.findall(r"“[^”]*”", para)) <= 2, para[:60]
    print(f"ok {n} quotations of the text found in the snapshots ({len(used)} distinct)")


# ---------------------------------------------------------------------------------------------------
# 3. Numbers: said() and the parts of the text it does not read
AMOUNT = re.compile(r"(\d[\d,]*(?:\.\d+)?)")
# what is not a number of the story: labels, citations, cross-references, the key equations (the examples read them),
# the sub- and superscripts of the math, the names of the Federal Reserve's releases and of Shiller's workbook
MASKS = [re.compile(r"\\begin\{keyeq\}.*?\\end\{keyeq\}", re.DOTALL),
         re.compile(r"\\(?:label|cite|chref|secref|figref|tabref|exref|eqref|ref|nameref|url|fig)\{[^}]*\}"),
         re.compile(r"_\{[^}]*\}|_\d"),
         re.compile(r"\^\{[^}]*\}|\^\d"),
         re.compile(r"\{(?:fig|tab):[^}]*\}"),
         re.compile(r"H\.15|H\.4\.1|Fig3-1\.xls")]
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
                if g:
                    decimals = len(g.group(1) or "") + (2 if g.group(2) else 0)
                    tol = 0.5 * 10 ** -decimals + 1e-9
                else:                                          # a fraction such as 1/6: exact
                    tol = 1e-9
                assert abs(v1 - v2) <= tol, m.group(1)
            n += 1
    assert n >= 4, n
    print(f"ok {n} chains of plain arithmetic in the math")


# ---------------------------------------------------------------------------------------------------
# 4. The examples
# 4a. Tranches: a pool of 100, equity 0-5, mezzanine 5-20, senior 20-100 (per cent of the pool)
EQ_TRANCHE = "\\ell(L;a,d)=\\frac{\\min\\{\\max(L-a,\\,0),\\ d-a\\}}{d-a}."
LAYERS = {"equity": (0, 5), "mezzanine": (5, 20), "senior": (20, 100)}


def tranche(L, a: int, d: int) -> Fraction:
    """The share of a tranche (attachment a, detachment d, per cent) lost when the pool loses L per cent."""
    L = Fraction(L)
    return min(max(L - a, Fraction(0)), Fraction(d - a)) / (d - a)


def layers(L) -> dict[str, Fraction]:
    return {k: tranche(L, a, d) for k, (a, d) in LAYERS.items()}


def cdo(L) -> dict[str, Fraction]:
    """A pool of mezzanine tranches, all losing alike when each underlying pool loses L per cent, cut the same way."""
    return layers(100 * tranche(L, *LAYERS["mezzanine"]))


def cdo_threshold() -> float:
    """The loss of the underlying pools at which the senior tranche of the CDO begins to lose (brentq)."""
    a = LAYERS["senior"][0]
    return brentq(lambda L: 100 * float(tranche(L, *LAYERS["mezzanine"])) - a,
                  LAYERS["mezzanine"][0], LAYERS["mezzanine"][1], xtol=1e-12)


def example_tranche(F):
    t = tex_text()
    assert "\\begin{keyeq}\n" + EQ_TRANCHE in t
    has("fc_equity_first", "the first to lose")
    said("一个贷款池面值 100，按承担损失的先后分三层：股权层 5，夹层 15，优先层 80", 100,
         *(d - a for a, d in LAYERS.values()))
    said("股权层是$(a,d)=(0, 5)$，夹层是$(5, 20)$，优先层是$(20, 100)$", *(x for ad in LAYERS.values() for x in ad))
    x4 = layers(4)
    assert x4["mezzanine"] == x4["senior"] == 0
    said("池子损失 4\\%，股权层损失 80\\%，夹层没有损失", 4, 100 * x4["equity"])
    x10 = layers(10)
    assert x10 == {"equity": 1, "mezzanine": Fraction(1, 3), "senior": 0}
    said("池子损失 10\\%，股权层赔光，夹层损失三分之一，优先层仍然没有损失", 10)
    said("按同样的 5、15、80 分层", *(d - a for a, d in LAYERS.values()))
    c10 = cdo(10)
    m, a, w = tranche(10, *LAYERS["mezzanine"]), Fraction(LAYERS["senior"][0], 100), Fraction(80, 100)
    assert m == Fraction(1, 3) and a == Fraction(1, 5) and w == Fraction(4, 5) and c10["senior"] == (m - a) / w
    said("底下的池子损失 10\\%，每份夹层损失三分之一，新池子的损失率也就是三分之一", 10)
    s = c10["senior"]
    said("新池子的优先层要损失$(1/3-1/5)/(4/5)=1/6$，约 16.7\\%", m.numerator, m.denominator, a.numerator,
         a.denominator, w.numerator, w.denominator, s.numerator, s.denominator, 100 * s)
    c8 = cdo(8)
    assert tranche(8, *LAYERS["mezzanine"]) == Fraction(1, 5)
    assert c8 == {"equity": 1, "mezzanine": 1, "senior": 0}
    said("底下的池子只要损失 8\\%，夹层就损失 20\\%，新池子的股权层与夹层正好赔光", 8,
         100 * tranche(8, *LAYERS["mezzanine"]))
    th = cdo_threshold()
    assert abs(th - 8) < 1e-9
    said("原来的优先层要等池子损失超过 20\\% 才赔钱，再分一次以后，超过 8\\% 就开始赔", LAYERS["senior"][0], th)
    # the same loss of 10 per cent in only half of the pools: the CDO's pool loses half of one third
    half = (tranche(10, *LAYERS["mezzanine"]) + tranche(0, *LAYERS["mezzanine"])) / 2
    assert half == Fraction(1, 6) and layers(100 * half)["senior"] == 0 and layers(100 * half)["mezzanine"] > 0
    said("若只有一半的池子损失 10\\%，另一半没有损失，新池子的损失率只有六分之一，优先层就没有损失", 10)
    # the self-check: the pools lose 6 per cent
    m6 = tranche(6, *LAYERS["mezzanine"])
    c6 = cdo(6)
    assert m6 == Fraction(1, 15) and c6["equity"] == 1 and c6["mezzanine"] == Fraction(1, 9) and c6["senior"] == 0
    said("在\\exref{ex:gfc-tranche}里，底下的池子损失 6\\%", 6)
    said("原来的夹层损失$(6-5)/15=1/15$，约 6.7\\%", 6, 5, 15, m6.numerator, m6.denominator, 100 * m6)
    said("新池子的损失率也是$1/15$，股权层赔光", m6.numerator, m6.denominator)
    said("它的夹层损失$(1/15-1/20)/(3/20)=1/9$，约 11.1\\%，优先层没有损失", 1, 15, 1, 20, 3, 20, 1, 9,
         100 * c6["mezzanine"])
    assert (Fraction(1, 15) - Fraction(1, 20)) / Fraction(3, 20) == c6["mezzanine"]


# 4b. The haircut: capital E, securities A, haircut h; the dealer borrows (1-h)A and carries at most E/h
E0, A0, H0, H1, DISCOUNT = 4, 100, Fraction(4, 100), Fraction(20, 100), Fraction(5, 100)
H_SELF = Fraction(10, 100)


def example_haircut(F):
    t = tex_text()
    assert "\\begin{keyeq}\nA\\le E/h.\n" in t
    said("用回购借钱，价值$A$的证券只能借到$(1-h)A$", 1)
    assert E0 == H0 * A0                                       # the capital pays the haircut at first
    said("一家交易商有资本$E=4$，持有证券$A=100$，折扣$h=4\\%$，借入 96", E0, A0, 100 * H0, (1 - H0) * A0)
    gap = (H1 - H0) * A0
    said("折扣升到 20\\%，同样的证券只能借到 80，它要补上 16，是资本的 4 倍", 100 * H1, (1 - H1) * A0, gap, gap / E0)
    amax = E0 / H1
    said("资本只够支撑$4/0.2=20$的证券，它得卖掉 80", E0, H1, amax, A0 - amax)
    loss = DISCOUNT * (A0 - amax)
    assert loss == E0
    said("若卖价比账面低 5\\%，这 80 的证券就亏 4，资本全部赔光", 100 * DISCOUNT, A0 - amax, loss)
    said("资本 4、折扣 10\\% 时", E0, 100 * H_SELF)
    said("$A\\le 4/0.1=40$", E0, H_SELF, E0 / H_SELF)


# ---------------------------------------------------------------------------------------------------
# 5. The measures on the data
def cp_measures() -> dict:
    c = cp()
    peak = c.abcp.idxmax()
    assert peak == day("2007-08-08")
    aug = c.abcp[day("2007-08-01")] - c.abcp[day("2007-08-29")]
    end07 = c.loc[:"2007-12-31"].index[-1]
    end09 = c.index[-1]
    assert end07 == day("2007-12-26") and end09 == day("2009-12-30")
    f0, f1 = day("2008-09-10"), day("2008-10-22")
    assert c.financial[f0:"2008-12-31"].idxmin() == f1                # the low after Lehman
    return {"peak": peak, "top": c.abcp[peak], "aug29": c.abcp[day("2007-08-29")], "aug_fall": aug,
            "fall07": 100 * (1 - c.abcp[end07] / c.abcp[peak]), "drop07": c.abcp[peak] - c.abcp[end07],
            "left09": 100 * c.abcp[end09] / c.abcp[peak], "fin_fall": 100 * (1 - c.financial[f1] / c.financial[f0])}


def spread_measures() -> dict:
    s = spread()
    assert s.index[0].year == 2006 and s.index[-1].year == 2009
    before = s[:"2007-08-08"]
    return {"calm": s["2006-01":"2007-06"].mean(), "aug20": s[day("2007-08-20")], "sep17": s[day("2008-09-17")],
            "tbill17": rates().tbill[day("2008-09-17")], "top": s.max(), "top_day": s.idxmax(),
            "before_max": before.max()}


def fed_measures() -> dict:
    x = fed()
    d = day("2008-12-17")
    assert (x[list(GROUPS) + ["other"]] >= -1e-9).all().all()
    assert x.total["2008"].idxmax() == d
    assert x.swaps.idxmax() == d and x.index[0].year == 2007 and x.index[-1].year == 2010
    e = x.index[-1]
    assert e == day("2010-12-29")
    return {"day": x.loc[d], "end": x.loc[e],
            "ratio": x.total[day("2008-12-31")] / x.total[day("2008-09-03")]}


def home_measures() -> dict:
    s = home()
    peak = s.idxmax()
    trough = s[peak:].idxmin()
    assert str(peak) == "2005-12" and str(trough) == "2012-02"
    level = s[:peak][s[:peak] <= s[trough]].index[-1]         # the last month before the peak at or below the trough
    assert str(level) == "1999-10" and s[level + 1] > s[trough]
    assert s["2006"].min() > 0.98 * s[peak]                    # flat near the top in 2006
    ym = s.groupby(s.index.year).mean()
    assert all(ym[y] < ym[y - 1] for y in range(2007, 2012))   # then down, year after year
    return {"peak": peak, "trough": trough, "fall": 100 * (1 - s[trough] / s[peak]), "level": level,
            "rise": 100 * (s[pd.Period("2005-12", "M")] / s[pd.Period("1997-01", "M")] - 1)}


def gdp_measures() -> dict:
    g = gdp()
    peak = g[:"2008Q4"].idxmax()
    trough = g[peak:].idxmin()
    back = g[trough:][g[trough:] >= g[peak]].index[0]
    q3, q1 = pd.Period("2008Q3", "Q"), pd.Period("2009Q1", "Q")
    year = g.groupby(g.index.year).mean()                      # annual real GDP: the mean of the four quarters
    assert year.loc[:2009].idxmax() == 2008 and year.loc[2008:].idxmin() == 2009   # the annual peak and trough
    return {"peak": peak, "trough": trough, "fall": 100 * (1 - g[trough] / g[peak]), "back": back,
            "pace": 100 * ((g[q1] / g[q3]) ** 2 - 1), "annual": 100 * (1 - year[2009] / year[2008])}


# ---------------------------------------------------------------------------------------------------
# 6. The text, section by section
def guide(F, Y, Q):
    said("解释回购市场的挤兑与雷曼兄弟破产后的流动性冲击（Gorton 与 Metrick 2009）", F["gm_date"][1])
    said("比较这次危机与 1907 年、1930 年代危机的异同",
         told("ch23_goldstandard", "\\subsubsection{1907 年：没有中央银行的恐慌}")[0], F["gm_1930s"][0])
    has("gm_1930s", "in the 1930s")
    say("\\guidequestion{" + GUIDE)
    said("\\chapter{2008 年金融危机}", 2008)


def opening(F, Y, Q):
    has("fc_lehman_ch11", "Monday, September 15")
    said("2008 年 9 月 15 日，星期一，投资银行雷曼兄弟按美国破产法第 11 章申请破产保护", Y["fc_lehman_ch11"], 9,
         *F["fc_lehman_ch11"])
    said("第 11 章让公司在法院的保护下暂停还债", F["fc_lehman_ch11"][1])
    has("fc_largest", "the largest bankruptcy in American history")
    n_sub, assets, creditors, staff = F["fc_lehman_size"]
    said("它牵涉约 8,000 家子公司与关联公司，资产与负债约 6,000 亿美元", n_sub, 10 * assets)
    has("fc_lehman_size", "more than 100,000 creditors", "about 26,000 employees")
    said("它的债权人超过 10 万，雇员约 2.6 万", creditors / 1e4, staff / 1e4)
    has("fc_primary_buck", "Tuesday, September 16")
    assert F["fc_primary_buck"][0] == F["fc_lehman_ch11"][0] + 1
    said("每份的净值跌到 1 美元以下，投资者真的亏了钱", F["fc_buck_nav"][0])
    has("fc_mmf_like", "redeemable daily at a stable value")
    has("fc_mmf_nofdic", "not protected by FDIC deposit insurance")
    has("fc_mmf_dollar", "implicitly promised")
    said("发起人却隐含地承诺每份净值保持 1 美元", F["fc_mmf_dollar"][0])
    has("fc_aig85", "On Tuesday morning")
    said("美联储提出借给保险集团 AIG 850 亿美元", 10 * F["fc_aig85"][0])
    said("伯南克（Ben Bernanke，1953— ）", 1900 + F["loc_bernanke"][0])
    has("fc_policymakers", "Federal Reserve Chairman Ben Bernanke", "during the crisis")
    has("fc_bernanke_worst", "September and October of 2008", "including the Great Depression")
    said("2008 年 9 月与 10 月是全球历史上最严重的金融危机", F["fc_bernanke_worst"][0], 9, 10)
    said("美国最重要的 13 家金融机构里，有 12 家在一两个星期里面临倒闭的风险", *F["fc_bernanke_12"])
    has("fc_bernanke_12", "within a period of a week or two")
    h = home_measures()
    said("按 Shiller 的指数，1997 年 1 月到 2005 年 12 月，美国的实际房价涨了 74\\%", 1997, 1, 2005, 12, h["rise"])
    said("2006 年美国的私人部门借入 GDP 的 2.6\\%，2009 年却有 GDP 的 10.5\\% 的盈余",
         *told("ch63_minsky", "2006 年借入 GDP 的 2.6\\%"), *told("ch63_minsky", "2009 年盈余占 GDP 的 10.5\\%"))


def world(F, Y, Q):
    has("fc_created", "passed by Congress", "Public Law 111-21")
    said("国会 2009 年 5 月通过的一部法律设立了金融危机调查委员会", F["fc_created"][0], 5)
    has("fc_preface", "examine the causes")
    said("委员会有 10 名成员，都是不在政府任职、在住房、经济、金融、银行等方面有经验的人", F["fc_panel"][0])
    has("fc_panel", "private citizens")
    has("fc_greatest", "the greatest financial crisis since the Great Depression")
    said("1978—2007 年，金融部门的债务从 3 万亿美元增加到 36 万亿美元", *F["fc_debt_3_36"])
    has("fc_debt_3_36", "more than doubling as a share of gross domestic product")
    said("2005 年，美国最大的 10 家商业银行持有全行业 55\\% 的资产，是 1990 年的两倍多", *F["fc_top10"])
    y, share, share0, y0 = F["fc_profits"]
    said("2006 年，金融部门的利润占全部公司利润的 27\\%，1980 年只占 15\\%", y, share, y0, share0)
    said("伯南克 2010 年对调查委员会说，影子银行是受监管的存款机构以外", F["bt_date"][1])
    has("bt_shadow_def", "other than regulated depository institutions")
    has("bt_shadow_list", "Securitization vehicles, ABCP vehicles, money market funds, investment banks")
    has("fc_shadow_rival", "rivaled the size of the traditional banking system")
    has("fc_cp_def", "unsecured", "promise to pay")
    has("fc_abcp_def", "high-quality, short-term assets")
    said("到 2007 年年中，1.2 万亿美元的美国资产支持商业票据里", *F["fc_abcp_12"])
    has("fc_abcp_12", "By mid-2007", "hundreds of billions")
    said("危机前四年里，美国证券交易商的回购负债增加到原来的 2.5 倍", F["bt_repo25"][0])
    assert F["bt_repo25"][1] == 4
    has("gm_repo_a", "for $X"), has("gm_repo_b", "(perhaps the next day) for $Y")
    has("gm_repo_deposit", "analogous to the interest rate on a bank deposit")
    has("gm_secbank", "\"securitized banking\"")
    r = F["gm_ratio630"]
    said("证券交易商的总资产与银行总资产之比，从 1990 年的约 6\\% 升到 2007 年 30\\% 的高点", r[1], r[0], r[3], r[2])
    said("1930 年代有了存款保险与美联储的贴现窗口贷款", F["gm_1930s"][0])
    said("可是存款保险有 10 万美元的上限", F["gm_cap100k"][0] / 1e4)
    has("gm_collateral", "the investor receives collateral")
    said("2007 年五大投资银行的资本格外薄", F["fc_5banks"][0])
    assert F["fc_5banks"][1] == 5
    lev, one = F["fc_lev40"]
    said("它们的杠杆率高达 40 比 1", lev, one)
    said("每 40 美元的资产只有 1 美元的资本", lev, one)
    said("资产价值跌不到 3\\%，就可能把一家公司的资本赔光", F["fc_lev3pct"][0])
    has("fc_gse_def", "created by Congress to support the mortgage market")
    said("2007 年底，它们的杠杆率连同担保的贷款算，是 75 比 1", *F["fc_gse75"], 1)
    has("fc_gse75", "75 to 1")
    has("fc_19th", "21st-century financial system with 19th-century safeguards")
    said("这是一个 21 世纪的金融体系，用的却是 19 世纪的保护措施", 21, 19)
    said("Rajan 2005 年担心金融业的激励会让人去冒尾部风险", *told("ch62_moderation", "Rajan 2005 年"))


def housing(F, Y, Q):
    h = home_measures()
    said("按 Shiller 的指数，房价的顶点在 2005 年 12 月", h["peak"].year, h["peak"].month)
    said("2006 年它在高处走平，然后逐年下跌", 2006)
    said("2012 年 2 月，实际房价跌到谷底，比顶点低了 35.7\\%，回到了 1999 年 10 月前后的水平", h["trough"].year,
         h["trough"].month, h["fall"], h["level"].year, h["level"].month)
    has("fc_nonprime", "\"subprime\" loans for borrowers with weak credit", "riskier than prime loans")
    said("Gorton 说，2005 与 2006 年发放的次级抵押贷款约 1.2 万亿美元，其中 80\\% 被证券化", *F["gr_subprime12"])
    said("约占 6 万亿美元抵押贷款市场的四分之一", F["gr_quarter"][0])
    has("gr_quarter", "one-quarter")
    p = F["fc_perhh"]
    said("2001—2007 年，每户的抵押贷款债务增加了 63\\% 以上，从 91,500 美元增加到 149,500 美元", *p)
    assert 100 * (p[4] / p[3] - 1) > p[2]
    has("fc_perhh", "wages were essentially stagnant")
    has("fc_originate", "Lenders extend mortgages"), has("fc_pool", "pool them")
    has("fc_rmbs", "the principal and interest"), has("fc_tranche_order", "AAA tranches getting the first cut")
    has("fc_cdo_def", "the riskier tranches of various mortgage-backed securities")
    c = F["fc_cdo700"]
    said("2003—2007 年，全国房价上涨 27\\%，新造了 4 万亿美元的抵押贷款支持证券", *c[:4])
    said("华尔街同一时期发行了近 7,000 亿美元的担保债务凭证", 10 * c[4])
    said("2000—2007 年，穆迪把近 45,000 种与抵押贷款相关的证券评为 AAA", *F["fc_moody45000"])
    six, y = F["fc_six"]
    said("2010 年初，美国只有 6 家私营公司有这个评级", y, six)
    said("仅 2006 年，穆迪每个工作日就给 30 种这类证券评 AAA", *F["fc_30day"])
    said("那一年评为 AAA 的抵押贷款证券，后来有 83\\% 被降级", F["fc_83pct"][0])


def runs_text(F, Y, Q):
    has("fc_bnp", "On August 9", "three investment funds")
    d, three = F["fc_bnp"]
    assert three == 3
    said("2007 年 8 月 9 日，法国巴黎银行暂停了三只投资基金的赎回", Y["fc_bnp"], 8, d)
    pct, _, bn = F["fc_bnp_20"]
    said("这三只基金不到两个星期跌了 20\\%，资产共 22 亿美元", pct, 10 * bn)
    has("gr_information", "a lack of information")
    c = cp_measures()
    has("bt_abcp200", "in August")
    said("伯南克说，仅 2007 年 8 月，美国的资产支持商业票据就减少了近 2,000 亿美元", Y["bt_abcp200"], 8,
         10 * F["bt_abcp200"][0])
    assert 0.9 * F["bt_abcp200"][0] < c["aug_fall"] < F["bt_abcp200"][0]    # 'almost': the data of today agree
    said("它在 8 月 8 日到了最高的 12,137 亿美元", c["peak"].month, c["peak"].day, 10 * c["top"])
    said("8 月 29 日，它是 10,139 亿美元", 8, 29, 10 * c["aug29"])
    said("到 2007 年 12 月 26 日，它比顶点少了 31.5\\%", 2007, 12, 26, c["fall07"])
    said("2009 年底，它只剩顶点的 37\\%", 2009, c["left09"])
    s = spread_measures()
    said("2006 年 1 月到 2007 年 6 月，它平均是 0.47 个百分点", 2006, 1, 2007, 6, s["calm"])
    said("2007 年 8 月 20 日，它升到 2.47 个百分点", 2007, 8, 20, s["aug20"])
    assert s["aug20"] > 2 * s["before_max"]
    has("bs09_nr", "a large mortgage lender that relied heavily on securitizations for funding")
    has("gr_nr_run", "the first in 150 years")
    d, y150 = F["gr_nr_run"]
    assert 11 <= d <= 20                                       # the 15th: the middle of the month
    said("按 Gorton 整理的年表，2007 年 9 月中旬储户挤兑北岩，这是英国 150 年来的第一次", Y["gr_nr_run"], 9, y150)
    one, lo, hi = F["gr_nr_1bn"]
    said("储户取走了 10 亿英镑，占零售存款的 4\\%—5\\%", 10 * one, lo, hi)
    has("sic_nr", "On 22 February the British bank Northern Rock was nationalised", "emergency funding")
    said("英格兰银行给了它紧急贷款，2008 年 2 月 22 日它被收归国有", F["sic_nr"][0], 2, F["sic_nr"][1])
    has("gm_abstract", "The Panic of 2007-2008 was a run on the sale and repurchase market")
    said("Gorton 与 Metrick 认为，2007—2008 年的恐慌是回购市场的挤兑", 2007, 2008)
    v, sold, back, rate = F["gm_example"]
    said("一项资产市值 100 美元，银行以 80 美元卖出，约定以 88 美元买回", v, sold, back)
    assert rate == 100 * (back - sold) / sold and F["gm_example_b"][0] == 100 * (v - sold) / v
    said("回购利率是 10\\%，少借的 20\\% 叫折扣（haircut）", rate, F["gm_example_b"][0])
    has("gm_haircut_reserve", "keep some fraction of their assets in reserve")
    has("gm_insurance_collateral", "is collateral"), has("gm_reporate", "the repo rates")
    y0, top, y1 = F["gm_index50"]
    said("他们编的折扣指数，2007 年初是零，2008 年底危机最烈时接近 50\\%", y0, y1, top)
    has("gm_paneld", "the interbank repo market"), has("gm_nondealer", "non-dealer bank counterparties, such as hedge funds")
    say("这是银行之间回购市场的数据，对冲基金这类交易商银行以外的交易对手，折扣可能不同")
    has("gm_index50", "from zero in early 2007")
    said("这个指数 2007 年上半年平均是 0，下半年是 3.9\\%，2008 年是 27.2\\%", 2007, F["gm_t_idx_h1"][0],
         F["gm_t_idx_h2"][0], 2008, F["gm_t_idx_08"][0])
    has("gm_t_idx_h1", "First half of 2007"), has("gm_t_idx_h2", "Second half of 2007")
    said("2008 年，AA 到 AAA 级的担保债务凭证平均要打 53.5\\% 的折扣", 2008, F["gm_t_cdo"][0])
    said("没有市价的资产支持证券、抵押贷款支持证券与全部次级证券，平均是 68.0\\%", F["gm_t_unpriced"][0])
    said("相当于 100\\% 的折扣", F["gm_stopped"][0])
    hc, short = F["gm_2tn"]
    said("以 10 万亿美元的回购市场为基准举例：加权平均的折扣升到 20\\%，银行就短缺 2 万亿美元",
         F["gm_10tn"][0], hc, short)
    assert F["gm_10tn"][0] * hc / 100 == short
    has("gm_insolvent", "effectively insolvent for the first time since the Great Depression")
    has("bt_haircut_sell", "main available response is to sell assets", "amplify")
    has("bt_runs", "prior to the creation of deposit insurance"), has("bt_blur", "insolvent and an illiquid firm")
    # the compare box
    said("\\cmprow{怎样平息}{1930 年代有了存款保险与贴现窗口", F["gm_1930s"][0])
    said("{2008 年的各种紧急便利（本书的概括）}", 2008)
    said("\\begin{compare}{两种挤兑}{传统银行的挤兑}{回购的挤兑（Gorton 与 Metrick 2009）}", F["gm_date"][1])


def lehman(F, Y, Q):
    said("2008 年 3 月，挤兑落到了投资银行贝尔斯登头上", 2008, 3)
    d, cash = F["fc_bear18"]
    said("3 月 10 日星期一开门时，它有约 180 亿美元的现金储备", 3, d, 10 * cash)
    has("fc_bear18", "Monday, March 10")
    d, paid, n = F["fc_bear142"]
    said("3 月 12 日星期三，它又为 142 家紧张的衍生品交易对手付了 11 亿美元的追加保证金", 3, d, n, 10 * paid)
    has("fc_bear142", "Wednesday, March 12"), has("fc_bear_treasury", "not even against Treasury collateral")
    has("fc_bear_thu", "By Thursday")
    said("到星期四晚上，它的流动性只剩 20 亿美元", 10 * F["fc_bear2"][0])
    has("fc_bear_week", "in one week")
    said("美联储按联邦储备法第 13 条第 3 款出手", *F["fc_133"])
    has("fc_133_none", "since the Great Depression")
    has("fc_pdcf", "again invoking its authority under 13(3)", "to investment banks and other primary dealers")
    say("这一款让它在非常时期也能借钱给商业银行以外的机构")
    said("它成立了 Maiden Lane 公司，买下贝尔斯登的 299.7 亿美元资产", 10 * F["fc_ml29"][0])
    said("星期天晚上，摩根大通宣布以每股 2 美元收购贝尔斯登", F["fc_jpm2"][0])
    has("fc_pdcf", "On the Sunday of Bear's collapse", "close to those that depository institutions")
    has("fc_jpm2", "On Sunday night")
    has("fc_primary_dealers", "trade with the New York Fed")
    has("fc_gse_cons", "September 7, 2008")
    said("9 月 7 日，房利美与房地美被联邦政府接管", 9, F["fc_gse_cons"][0])
    has("bs09_buyer", "find a buyer"), has("bs09_collateral", "fell well short")
    pts, bn = F["fc_dow500"]
    said("道琼斯指数跌了 500 多点，退休计划、养老基金等投资组合的价值蒸发了 7,000 亿美元", pts, 10 * bn)
    said("AIG 与抵押贷款相关证券有关的衍生品敞口有 790 亿美元", 10 * F["fc_aig79"][0])
    has("fc_aig_reserves", "had not been required to put aside capital reserves")
    said("美联储借给它 850 亿美元，财政部后来又从问题资产救助计划里加了 491 亿美元", 10 * F["fc_aig85"][0],
         10 * F["fc_aig_tarp"][0])
    loss, y = F["fc_aig_loss"]
    said("AIG 2008 年一年就亏了 993 亿美元", y, 10 * loss)
    week, three, more = F["fc_prime349"]
    assert three == 3
    said("一个星期里被投资者撤走了 3,490 亿美元", 10 * week)
    said("三个星期内又撤走了 850 亿美元", 10 * more)
    has("fc_prime349", "within three weeks, they withdrew another")
    europe = int(re.search(r"(\d+) in Europe", quotes()["fc_62funds"]).group(1))
    said("两年里，共有 62 只货币市场基金靠发起人出钱，才没有跌破面值，其中 26 只在欧洲", F["fc_62funds"][1], europe)
    c = cp_measures()
    said("9 月 10 日到 10 月 22 日，金融公司的未偿商业票据少了 29.7\\%", 9, 10, 10, 22, c["fin_fall"])
    s = spread_measures()
    said("9 月 17 日，三个月期国库券的利率跌到 0.03\\%", 9, 17, s["tbill17"])
    said("这一天，欧洲美元存款与国库券的利差是 3.72 个百分点", s["sep17"])
    assert s["top_day"] == day("2008-10-10")
    said("10 月 10 日，它到了 5.76 个百分点的最高点", 10, 10, s["top"])


def response(F, Y, Q):
    said("白芝浩（Walter Bagehot，1826—1877）", 1826, 1877)
    has("bg_ultimate", "quickly, freely, and readily"), has("bg_first", "a very high rate of interest")
    has("bs08_motivation", "dissuade unnecessary borrowing", "finite store of liquid assets")
    said("伯南克 2008 年 5 月说", F["bs08_date"][1], 5)
    has("bs08_date", "May 13, 2008")
    has("bs08_exante", "can perhaps be most effectively addressed by prudential supervision and regulation",
        "in advance of the crisis")
    has("bs08_motivation", "did not appear to be Bagehot's principal motivation")
    has("bs08_taf", "Last December", "every two weeks")
    said("2007 年 12 月，它推出定期拍卖便利，每两个星期把一定数额的贴现窗口贷款拍卖给合格的借款人，期限 28 天", 2007,
         12, F["bs08_taf"][1])
    has("bs08_stigma", "draw adverse inferences"), has("bs08_overcame", "appears to have overcome")
    lo, hi, n = F["bs08_52_90"]
    said("每次拍卖有 52 家到 90 多家银行参加", lo, hi)
    has("bs09_mmf", "temporary insurance program")
    said("9 月 19 日，美联储设立了稳定货币市场基金的便利", 9, F["bs09_mmf"][0])
    d, months = F["bs09_cpff"]
    assert months == 3
    said("10 月 7 日，美联储又设立了商业票据的后备便利", 10, d)
    d, five, bp = F["bs09_cut"]
    assert five == 5
    said("10 月 8 日，美联储与另外五家主要的中央银行同时降息 0.5 个百分点", 10, d, bp / 100)
    has("cut08_joint", "the Bank of Canada", "Sveriges Riksbank")
    assert F["cut08_date"][0] == d
    lo, hi = F["bs09_zero"]
    said("到 12 月中旬，联邦基金利率的目标降到 0—0.25\\%", 12, lo, hi / 100)
    has("bs09_zero", "mid-December")
    has("swap_date", "October 13, 2008")
    has("swap_date", "Federal Reserve and other central banks announce further measures")
    said("10 月 13 日，美联储与几家中央银行一起宣布了新的措施", 10, F["swap_date"][0])
    said("英格兰银行、欧洲中央银行与瑞士国民银行将按固定利率、足额供应 7 天、28 天与 84 天的美元", *F["swap_tenders"])
    has("swap_tenders", "at fixed interest rates for full allotment")
    has("swap_any", "any amount they wish"), has("swap_whatever", "whatever quantity of U.S. dollar funding")
    f = fed_measures()
    said("12 月 17 日互换出去的美元有 5,831 亿美元", 12, 17, 10 * f["day"].swaps)
    said("这是 2007—2010 年里最多的一周", 2007, 2010)
    d, bn, dow, fin = F["fc_house_no"]
    said("9 月 29 日，众议院第一次投票否决了 7,000 亿美元的问题资产救助计划", 9, d, 10 * bn)
    has("fc_house_no", "extraordinary support to financial markets and firms")
    said("当天道琼斯指数跌了 7\\%，金融股跌了 16\\%", dow, fin)
    said("10 月 3 日，国会批准了这个计划", 10, F["bs09_tarp"][0])
    said("10 月 14 日，美国宣布由财政部向大小银行注资", 10, F["bs09_oct14"][0])
    has("bs09_oct14", "FDIC-guaranteed senior debt", "noninterest-bearing transactions deposits, of any size")
    said("保尔森（Henry M. Paulson，1946 年生）", F["loc_paulson_head"][0])
    has("fc_policymakers", "Treasury Secretary Henry Paulson")
    five_y, lo, hi = F["fc_cpp_div"]
    said("头五年的股息是 5\\%，此后升到 9\\%", lo, hi)
    assert five_y == 5
    has("fc_cpp_div", "for the first five years")
    a, y, b, n = F["fc_cpp_707"]
    said("到 2008 年底，问题资产救助计划里的资本购买计划投入了约 1,880 亿美元，最终共向 707 家金融机构投入 2,050 亿美元",
         y, 10 * a, n, 10 * b)
    told_ = told("ch04_money", "2008 年 9 月 3 日（星期三），美联储的总资产是 9,053 亿美元")
    assert told_ == [2008, 9, 3, 9053] and abs(10 * fed().total[day("2008-09-03")] - 9053) < 0.5
    said("2008 年 9 月 3 日到 12 月 31 日，它的总资产扩大到原来的 2.47 倍", 2008, 9, 3, 12, 31, f["ratio"])
    assert told("ch04_money", "总资产扩大到原来的 2.47 倍") == [2.47]
    x = f["day"]
    said("12 月 17 日，美联储的总资产是 22,550 亿美元", 12, 17, 10 * x.total)
    said("其中对存款机构的贷款有 5,382 亿美元，支持市场的便利有 3,936 亿美元", 10 * x.bank, 10 * x.market)
    said("救助贝尔斯登与 AIG 的有 1,081 亿美元，国债只有 4,761 亿美元", 10 * x.rescue, 10 * x.treasury)
    z = fed()
    assert z.agency_mbs[day("2008-12-31")] < 0.1 * z.market[day("2008-12-31")]
    assert z.agency_mbs[day("2009-12-30")] > 10 * z.market[day("2009-12-30")]
    said("2009 年以后，房利美、房地美等机构的债券（机构债）与抵押贷款支持证券取代了这些便利", 2009)
    e = f["end"]
    said("到 2010 年底，机构债与抵押贷款支持证券有 11,396 亿美元，支持市场的便利只剩 254 亿美元", 2010,
         10 * e.agency_mbs, 10 * e.market)
    d, y = F["scap_date"]
    said("2009 年 5 月 7 日，美联储公布了对美国 19 家最大的银行控股公司的资本评估", y, 5, d, F["scap_19"][0])
    has("scap_date", "May 7, 2009")
    n19, y0, y1, bn = F["scap_600"]
    said("它们 2009—2010 年的损失可能达到 6,000 亿美元", y0, y1, 10 * bn)
    has("scap_600", "the more adverse scenario")
    said("两年的贷款损失率是 9.1\\%，比 1930 年代损失最重的年份还高", *F["scap_91"])
    ten, nineteen = F["scap_10of19"]
    said("按 2008 年底的情况估算，19 家里有 10 家需要补资本，共 1,850 亿美元", F["scap_end2008"][0], nineteen, ten,
         10 * F["scap_185"][0])
    said("要补的是 750 亿美元", 10 * F["scap_75"][0])
    said("Nakaso 引的研究说，各国的银行危机平均持续 3.9 年，日本到 1998 年底已是 7.0 年",
         *told("ch58_japanbubble", "各国银行危机平均持续 3.9 年"),
         *told("ch58_japanbubble", "到 1998 年底，日本对应的数字已经是 7.0 年"))
    said("贝克斯特伦（Urban Bäckström，1954 年生）", F["loc_backstrom"][0])
    said("这次压力测试公布了 19 家公司预计的损失与收入", F["bs09_stress_public"][0])
    has("bs09_tap", "tap public capital")
    # the compare box
    said("\\begin{compare}{白芝浩的规则与 2008 年}{白芝浩（1873）}{2008 年的美联储}", 2008, 1873, 2008)
    assert "London, 1873" in (ROOT / "references_zh.tex").read_text(encoding="utf-8")
    z0, z25 = F["bs09_zero"]
    said("{政策利率降到 0—0.25\\%", z0, z25 / 100)
    has("bs09_unsecured", "cannot make an unsecured loan")
    said("\\cmpsum{2008 年照着放手借出与好的抵押品做", 2008)


def case(F, Y, Q):
    said("\\begin{case}{冰岛 · 2008 · 银行业的崩溃}", 2008)
    has("sicpg_est", "in December 2008", "Act No. 142/2008")
    said("2008 年 12 月，冰岛议会依法设立了特别调查委员会", F["sicpg_est"][0], 12)
    d, y = F["sicpg_date"]
    said("委员会 2010 年 4 月 12 日向议会提交了报告", y, 4, d)
    has("sicpg_date", "April 12 2010")
    pct, y = F["sic_50pct"]
    said("2004 年初以后，三家银行母公司的贷款平均每年增长近 50\\%", y, pct)
    y, bn = F["sic_14bn"]
    said("2005 年，三家银行在外国的债券市场筹到约 140 亿欧元", y, 10 * bn)
    has("sic_14gdp", "slightly higher than Iceland's gross domestic product")
    has("sic_ninefold", "ninefold gross domestic product")
    said("到 2007 年底，三家银行的总资产是冰岛 GDP 的 9 倍", F["sic_ninefold"][0], 9)
    said("2006 年初，冰岛的经常账户赤字超过 GDP 的 16\\%", *F["sic_ca16"])
    has("sic_fx_gdp", "nearly amounted to the GDP")
    has("sic_icesave", "in October 2006")
    said("2006 年 10 月，Landsbanki 在英国开办了网上存款 Icesave", F["sic_icesave"][0], 10)
    said("2007 年，银行存款里一半以上来自国外", F["sic_foreign50"][0])
    assert F["sic_foreign50"][1] == 50
    has("sic_owners", "principal owners were among the largest borrowers")
    d, y, eur, share = F["sic_glitnir"]
    said("9 月 29 日星期一，政府宣布向 Glitnir 银行注资 6 亿欧元，换取它 75\\% 的股份", 9, d, eur / 100, share)
    has("sic_glitnir", "Monday 29 September 2008"), has("sic_quarter", "nearly a quarter")
    has("sic_emergency", "late on 6 October 2008")
    said("10 月 6 日深夜，议会通过了紧急法", 10, F["sic_emergency"][0])
    assert F["sic_res_gl"][0] == 7 and F["sic_res_kb"][0] == 9 and F["sic_res_lb"][0] + 1 == 7
    has("sic_res_lb", "The following day")
    said("10 月 7 日到 9 日，三家银行先后由特别处置委员会接管", 10, F["sic_res_gl"][0], F["sic_res_kb"][0])
    said("它们的资产只值账面价值的 40\\%", F["sic_40pct"][0])
    has("sic_nordic", "only the Danish, Norwegian and Swedish central banks")
    said("2008 年春天，只有丹麦、挪威与瑞典的中央银行愿意与它签货币互换", F["sic_nordic"][0])


def history(F, Y, Q):
    has("gr_panic", "essentially a banking panic")
    has("gr_classic", "the classic panics of the 19th and early 20th centuries", "(mostly commercial paper, but also repo)")
    said("它像美国 19 世纪与 20 世纪初那些典型的恐慌", 19, 20)
    y1907 = told("ch23_goldstandard", "\\subsubsection{1907 年：没有中央银行的恐慌}")[0]
    said("\\chref{ch:goldstandard}讲过 1907 年的纽约", y1907)
    has("sp_knick", "trust company"), has("sp_lcdef", "settling balances between the banks")
    has("sp_lc1907", "clearing-house loan certificates"), has("sp_premium", "the currency premium")
    said("\\begin{compare}{1907 年与 2007—2008 年}{1907 年的纽约}{2007—2008 年的美国}", y1907, 2007, 2008, y1907,
         2007, 2008)
    y1913 = told("ch23_goldstandard", "1913 年的联邦储备法")[0]
    has("fr_preamble", "an elastic currency")
    said("{1913 年的联邦储备法\\cite{fra1913}}{2010 年的金融改革法", y1913, F["bt_date"][1])
    has("bt_resolution", "the recently passed financial reform bill")
    said("1907 年靠私人的合作，2008 年靠中央银行与财政", y1907, 2008)
    said("和 1930 年代比，这一次的衰退轻得多", told("ch28_depressionus", "1930—1933 年，美联储没有当好最后贷款人")[0])
    said("1929—1933 年美国的实际 GDP 降了 26.3\\%",
         *told("ch28_depressionus", "实际 GDP 从 1929 年到 1933 年降了 26.3\\%"))
    g = gdp_measures()
    assert str(g["peak"]) == "2008Q2" and str(g["trough"]) == "2009Q2" and str(g["back"]) == "2010Q4"
    said("这一次实际 GDP 从 2008 年第二季度到 2009 年第二季度降了 4.0\\%", 2008, 2009, g["fall"])
    assert told("ch28_depressionus", "实际 GDP 从 1929 年到 1933 年降了 26.3\\%")[:2] == [1929, 1933]   # annual data
    said("用同样的年度数比，2009 年只比 2008 年低 2.6\\%", 2009, 2008, g["annual"])
    assert g["annual"] < g["fall"]
    said("2010 年第四季度，它回到了原来的高点", 2010)
    said("1930—1933 年，美联储没有当好最后贷款人",
         *told("ch28_depressionus", "1930—1933 年，美联储没有当好最后贷款人"))
    has("bs09_slow", "slow and inadequate"), has("bs09_speed", "with speed and force")
    said("2009 年私人部门借出 GDP 的 10.5\\%，政府借入 13.2\\%",
         *told("ch02_accounts", "2009 年，私人部门借出 10.5\\%，政府借入 13.2\\%"))
    has("fc_26m", "As this report goes to print")
    said("美国有 2,600 多万人失业、找不到全职工作或已不再找工作", 100 * F["fc_26m"][0])
    said("约 400 万个家庭因止赎失去了住房，近 11 万亿美元的家庭财富消失了", 100 * F["fc_4m"][0], F["fc_11tn"][0])
    said("\\chref{ch:smith}讲过 1772 年艾尔银行的挤兑", told("ch18_smith", "艾尔银行 1772 年 6 月停止兑付")[0])
    has("rk_300k", "the Lehman Brothers of the day")


def debate(F, Y, Q):
    said("泰勒（John B. Taylor，1946 年生）", F["loc_taylor"][1])
    y0, y1, two = F["tay_below"]
    assert two == 2                                            # 'two decades'
    said("他 2007 年在堪萨斯城联储的研讨会上说，2003—2006 年的联邦基金利率", 2007, y0, y1)
    assert "September 2007" in version("tay07_64")
    has("tay_below", "the previous two decades")
    said("可以与动荡的 1970 年代相比", F["tay_biggest"][0])
    has("tay_counter", "would have avoided much of the housing boom")
    say("\\chref{ch:consensus}讲过他的泰勒规则，联邦基金利率随通胀与产出缺口调整")
    d, y = F["ba_date"]
    said("伯南克 2010 年 1 月说不是", y, 1)
    has("ba_date", "January 03, 2010")
    a, b, bp, five, ty = F["ba_200bp"]
    assert five == b - a + 1
    said("按泰勒 2007 年的计算，2002—2006 年实际的利率平均比泰勒规则低约 2 个百分点", ty, a, b, bp / 100)
    assert F["ba_forecast"][0] == 3
    has("ba_forecast", "a forecast of inflation")
    said("2001 年衰退以后的货币政策", F["ba_reasonable"][0])
    pp, usd = F["ba_071"]
    said("可调利率抵押贷款的初始利率只高约 0.71 个百分点", pp)
    said("每月的还款只多约 75 美元", usd)
    has("ba_exotic", "focused on minimizing the initial payment", "the choice of mortgage type was far more important")
    has("ba_regulatory", "suggests that regulatory and supervisory policies", "would have been more effective")
    said("\\chref{ch:moderation}讲过，伯南克 2005 年说，储蓄过剩对资产价格的主要影响出现在住房上",
         *told("ch62_moderation", "伯南克 2005 年说，储蓄过剩对资产价格的主要影响，近几年出现在住房上"))
    y_tay = int(re.search(r"September (\d{4})", version("tay07_64")).group(1))
    said("泰勒 2007 年说，用全球储蓄过多来解释偏低的长期利率，与数据不符", y_tay)
    s, y0, s0, y1970 = F["tay_saving"]
    said("2003—2005 年全球储蓄占 GDP 的 21\\%，1970 年代初是 25\\%", y0, 2005, s, y1970, s0)
    has("tay_saving", "in 2003-2005", "in the early 1970s")
    said("伯南克引国际货币基金组织对 20 个工业国的研究说", F["ba_imf20"][0])
    has("ba_weak", "quite weak")
    n, of = F["ba_11of20"]
    said("20 国里有 11 国的货币政策比美国紧", of, n)
    d, y = F["bs09_date"]
    said("他 2009 年 8 月说，美联储不能做无担保的贷款", y, 8)
    has("bs09_date", "August 21, 2009")
    said("他 2010 年对调查委员会说，雷曼兄弟按第 11 章破产", F["bt_date"][1], F["bt_lehman_worse"][0])
    has("bt_lehman_worse", "worsened the crisis enormously")
    has("fc_inconsistent", "inconsistent response added to the uncertainty and panic")
    has("fc_afterfact", "After the fact")
    has("fc_reasons", "lack of a private firm willing and able", "uncertainty about Lehman's potential losses",
        "moral hazard and political reaction", "erroneous assumptions", "market participants had anticipated it")
    say("官员不救雷曼兄弟有几个原因", "对道德风险与政治反应的担心", "官员错误地以为市场早有预期")
    has("bs09_aig", "the Federal Reserve judged")
    said("是因为它判断 AIG 的资产足以担保 850 亿美元的信用额度", 10 * F["bs09_aig"][0])


def sources_box(F, Y, Q):
    has("fc_date", "January 2011"), has("fc_dissent", "COMMISSIONERS DISSENTING FROM THE REPORT")
    said("调查委员会的报告 2011 年 1 月发表", F["fc_date"][0], 1)
    juan = {r.id: r.juan for r in _own().itertuples()}
    assert juan["fc_lehman_ch11"] == juan["fc_primary_buck"] == juan["fc_buck_nav"]
    page = int(re.match(r"p\. (\d+) ", juan["fc_lehman_ch11"]).group(1))
    said("开场的雷曼兄弟申请破产与 Reserve Primary Fund 跌破一美元，取自不同意见里的大事记（第 435 页）", page)
    say("写这份不同意见的是 Hennessey、Holtz-Eakin 与 Thomas 三位委员")
    note = _own().set_index("id").note
    assert all(w in note["fc_lehman_ch11"] for w in ("Hennessey", "Holtz-Eakin", "Thomas", "timeline"))
    assert note["fc_primary_buck"] == note["fc_buck_nav"] == "the dissent's timeline"
    has("gm_paneld", "the interbank repo market"), has("gm_nondealer", "such as hedge funds")
    v, sold, back, _ = F["gm_example"]
    said("正文的 100、80、88 美元", v, sold, back)
    said("伯南克 2009 年 8 月的讲话把北岩银行的国有化写在 2007 年 9 月", F["bs09_date"][1], 8, F["bs09_nr"][0], 9)
    has("bs09_nr", "In September 2007", "was nationalized")
    y, d, five = F["sic_nr"]
    assert five == 5
    said("冰岛特别调查委员会的报告写的是 2008 年 2 月 22 日", y, 2, d)
    has("sic_nr", "five months earlier")
    has("sicpg_english", "an English summary and excerpts")
    y, bn, top, pct = F["gr_abcp404"]
    said("Gorton 2008 年说，到 2007 年 12 月，资产支持商业票据比 1.2 万亿美元的顶点少了 4,040 亿美元，约 34\\%", 2008, y,
         12, top, 10 * bn, pct)
    has("gr_abcp404", "As of December 2007")
    c = cp_measures()
    said("按美联储现在的数据，同期少的是 3,819 亿美元", 10 * c["drop07"])
    six, two = F["bs09_gdp6"]
    assert two == 2
    said("伯南克 2009 年说，2008 年第四季度与 2009 年第一季度，实际 GDP 按年率下降近 6\\%", F["bs09_date"][1], 2008,
         2009, six)
    g = gdp_measures()
    said("按经济分析局现在的数据，是 6.5\\%", g["pace"])
    assert g["pace"] < -six


def legacy(F, Y, Q):
    d0, d1, y = F["g20_date"]
    said("2009 年 9 月，二十国集团在匹兹堡同意", y, 9)
    has("g20_date", "September 24-25, 2009")
    said("最迟在 2012 年底以前通过中央对手方清算", F["g20_ccp"][0])
    has("g20_ccp", "by end-2012 at the latest"), has("g20_noncentral", "higher capital requirements")
    say("\\chref{ch:tokugawa}讲过，堂岛米市的清算所收了保证金，就承担合约履行的责任")
    has("bt_noauth", "no one in the U.S. government had legal authority")
    said("第 11 章的破产程序着眼于债权人的权利", F["bt_chapter11"][0])
    said("他把 2010 年金融改革法里的处置机制称为一项关键的创新", F["bt_date"][1])
    has("bt_resolution", "a critical innovation")


def takeaways(F, Y, Q):
    said("2007—2008 年的挤兑，表现为资产支持商业票据的减少", 2007, 2008)
    said("衰退远比 1930 年代轻", 1930)
    has("fc_bear18", "Monday, March 10"), has("fc_pdcf", "On the Sunday of Bear's collapse")
    said("2008 年 3 月起，美联储放款的对象越出了商业银行", Y["fc_bear18"], 3)


def ending(F, Y, Q):
    say("雷曼兄弟倒下的那个秋天，金融体系几乎停摆")
    say(NEXT)


def headings(F, Y, Q):
    for s in ("当时的世界", "住房、次级贷款与证券化", "影子银行与回购挤兑", "从贝尔斯登到雷曼兄弟", "各国的应对", "争论",
              "今天还剩什么"):
        say(f"\\section{{{s}}}")
    said("\\section{与 1907 年和 1930 年代相比}", 1907, 1930)


def captions(F, Y, Q):
    h = home_measures()
    s = home()
    assert str(s.index[0]) == "1990-01" and str(s.index[-1]) == "2012-12"
    said("美国的实际房价指数，1990—2012 年，月度，1890 年 = 100", 1990, 2012, 1890, 100)
    said("房价在 2005 年 12 月见顶，2012 年 2 月跌到谷底，比顶点低 35.7\\%，回到 1999 年 10 月前后的水平", 2005, 12,
         2012, 2, h["fall"], 1999, 10)
    c = cp()
    assert c.index[0].year == 2006 and c.index[-1].year == 2009
    said("商业票据与银行间的风险溢价，2006—2009 年", 2006, 2009)
    said("竖线标出 2007 年 8 月 9 日与 2008 年 9 月 15 日", 2007, 8, F["fc_bnp"][0], 2008, 9, F["fc_lehman_ch11"][0])
    x = fed()
    said("美联储的资产，2007—2010 年，每周三", x.index[0].year, x.index[-1].year)
    assert (x.index.dayofweek == 2).all()


# ---------------------------------------------------------------------------------------------------
# 7. The figures (figsrc/fig_ch64.py imports these)
def home_panel() -> dict:
    h = home_measures()
    return {"index": home(), "peak": h["peak"], "trough": h["trough"], "level": h["level"]}


def runs_panel() -> dict:
    return {"cp": cp(), "spread": spread(), "events": (day("2007-08-09"), day("2008-09-15"))}


FED_ORDER = ("treasury", "agency_mbs", "bank", "market", "rescue", "swaps", "other")


def fed_panel() -> pd.DataFrame:
    """The seven groups, billions of dollars, from the bottom of the stack up."""
    return fed()[list(FED_ORDER)]


def figures_data() -> None:
    p = fed_panel()
    assert np.allclose(p.sum(axis=1), fed().total)
    r = runs_panel()
    assert r["cp"].abcp.idxmax() < r["events"][0] + pd.Timedelta(days=1)
    assert len(r["spread"]) > 900
    h = home_panel()
    assert h["index"][h["peak"]] == h["index"].max()
    print("ok the data of the figures")


# ---------------------------------------------------------------------------------------------------
# 8. The book
# the life dates other chapters give (checked there against their records): words, chapter
OTHER_LIVES = [("Ben Bernanke，1953— ", "ch28_depressionus"), ("John B. Taylor，1946 年生", "ch54_newkeynesian"),
               ("Walter Bagehot，1826—1877", "ch23_goldstandard"), ("Urban Bäckström，1954 年生", "ch58_japanbubble")]
# what other chapters tell: (words of this chapter, chapter where it is told, words there)
EVENTS = [("\\chref{ch:moderation}讲过，按 Shiller 的指数，1997 年 1 月到 2005 年 12 月，美国的实际房价涨了 74\\%",
           "ch62_moderation", "按 Shiller 的实际房价指数，1997 年 1 月到 2005 年 12 月的高点涨了 74\\%"),
          ("\\chref{ch:minsky}讲过，2006 年美国的私人部门借入 GDP 的 2.6\\%", "ch63_minsky",
           "美国的私人部门又借得越来越多，2006 年借入 GDP 的 2.6\\%"),
          ("\\chref{ch:moderation}讲过，Rajan 2005 年担心金融业的激励会让人去冒尾部风险", "ch62_moderation",
           "最容易隐藏的是\\textbf{尾部风险}"),
          ("\\chref{ch:goldstandard}讲过白芝浩（Walter Bagehot，1826—1877）留下的三条规则：恐慌时要放手借出，收很高的利率，要有好的抵押品",
           "ch23_goldstandard", "\\textbf{白芝浩留下了三条规则。}恐慌时放款，要收很高的利率，要有好的抵押品，要放手借出"),
          ("\\chref{ch:external}讲过，美元的融资溢价与这些互换额度有关", "ch05_external",
           "美元的融资溢价与\\chref{ch:gfc}讨论的美元互换额度有关"),
          ("\\chref{ch:money}讲过，2008 年 9 月 3 日到 12 月 31 日，它的总资产扩大到原来的 2.47 倍", "ch04_money",
           "到 12 月 31 日，又增加到 22,395 亿美元。不到四个月，总资产扩大到原来的 2.47 倍"),
          ("美联储怎样大量买进长期证券，是\\chref{ch:zlb}的题目", "ch66_zlb", "解释量化宽松的作用渠道与实证估计"),
          ("\\chref{ch:japanbubble}讲过，Nakaso 引的研究说", "ch58_japanbubble", "Nakaso 引 Hutchison 与 McDill 的研究说"),
          ("那一章里，当时的瑞典中央银行行长贝克斯特伦（Urban Bäckström，1954 年生）概括瑞典的做法，是及早把预期的损失公开出来",
           "ch58_japanbubble", "贝克斯特伦概括瑞典的做法，是及早把所有预期的损失与减记公开出来"),
          ("贝克斯特伦（Urban Bäckström，1954 年生）", "ch58_japanbubble", "瑞典中央银行行长贝克斯特伦（Urban Bäckström，1954 年生）"),
          ("\\chref{ch:goldstandard}讲过 1907 年的纽约。恐慌从也吸收存款的信托公司开始，当时美国没有中央银行。",
           "ch23_goldstandard", "美国当时没有中央银行。1907 年 10 月，纽约的恐慌从信托公司开始，信托公司也吸收存款。"),
          ("挑选救谁的不是中央银行，是银行家们自己。", "ch23_goldstandard", "挑选救谁的不是中央银行，是银行家们自己。"),
          ("纽约的银行用清算所贷款凭证代替现钱，结清银行之间的差额，同时限制付现。", "ch23_goldstandard",
           "纽约的银行用清算所贷款凭证代替现钱。"),
          ("纽约的银行用清算所贷款凭证代替现钱，结清银行之间的差额，同时限制付现。", "ch23_goldstandard",
           "贷款凭证只能用来结清银行之间的差额"),
          ("纽约的银行用清算所贷款凭证代替现钱，结清银行之间的差额，同时限制付现。", "ch23_goldstandard", "银行同时限制付现"),
          ("那一章还问过，银行相信危机里有人兜底，会不会因此去冒更大的险", "ch23_goldstandard",
           "银行相信危机里有人兜底，会不会因此去冒更大的险？"),
          ("\\chref{ch:consensus}讲过他的泰勒规则，联邦基金利率随通胀与产出缺口调整", "ch55_consensus",
           "$i$ 是联邦基金利率，$\\pi$ 是过去四个季度的通胀，$y$ 是实际 GDP 对目标的百分比偏离"),
          ("\\chref{ch:moderation}讲过，伯南克 2005 年说，储蓄过剩对资产价格的主要影响出现在住房上", "ch62_moderation",
           "伯南克 2005 年说，储蓄过剩对资产价格的主要影响，近几年出现在住房上"),
          ("1913 年的联邦储备法", "ch23_goldstandard", "1913 年的联邦储备法要提供“有弹性的通货”"),
          ("\\chref{ch:depressionus}讲过，1929—1933 年美国的实际 GDP 降了 26.3\\%", "ch28_depressionus",
           "美国的实际 GDP 从 1929 年到 1933 年降了 26.3\\%"),
          ("\\chref{ch:depressionus}讲过，1930—1933 年，美联储没有当好最后贷款人", "ch28_depressionus",
           "1930—1933 年，美联储没有当好最后贷款人"),
          ("\\chref{ch:accounts}讲过，2009 年私人部门借出 GDP 的 10.5\\%，政府借入 13.2\\%", "ch02_accounts",
           "2009 年，私人部门借出 10.5\\%，政府借入 13.2\\%"),
          ("\\chref{ch:minsky}讲过怎样读部门余额", "ch63_minsky", "\\section{部门余额}"),
          ("\\chref{ch:minsky}讲过，投机融资单位付得起利息，本金却要靠借新还旧", "ch63_minsky",
           "\\textbf{投机融资}单位付得起利息，却不能用收入现金流偿还本金，要靠借新还旧"),
          ("\\chref{ch:smith}讲过 1772 年艾尔银行的挤兑", "ch18_smith", "艾尔银行随即遭到挤兑"),
          ("\\chref{ch:tokugawa}讲过，堂岛米市的清算所收了保证金，就承担合约履行的责任", "ch17_tokugawa",
           "（米方两替）1731 年领到 50 张特许，1746 年又增加 10 张。它们不许为自己交易，只能执行委托；收到保证金以后，就承担合约履行的责任"),
          ("各国货币的高低之分，是\\chref{ch:hierarchy}的题目", "ch76_hierarchy", "\\chapter{货币等级、制裁与去美元化之争}"),
          ("\\chref{ch:consensus}讲过，新共识的模型里没有银行，也没有资产价格", "ch55_consensus",
           "模型里没有银行，也没有资产价格（本书的解读）"),
          ("危机以后，主流模型怎样放进金融的摩擦，是\\chref{ch:frictions}的题目", "ch65_frictions",
           "\\chapter{金融摩擦与宏观审慎}"),
          (NEXT, "ch65_frictions", "\\guidequestion{" + NEXT)]
# the chapters this chapter names, with their files
LATER = {"ch:goldstandard": "ch23_goldstandard", "ch:moderation": "ch62_moderation", "ch:minsky": "ch63_minsky",
         "ch:external": "ch05_external", "ch:money": "ch04_money", "ch:zlb": "ch66_zlb",
         "ch:japanbubble": "ch58_japanbubble", "ch:depressionus": "ch28_depressionus", "ch:accounts": "ch02_accounts",
         "ch:smith": "ch18_smith", "ch:tokugawa": "ch17_tokugawa", "ch:hierarchy": "ch76_hierarchy",
         "ch:consensus": "ch55_consensus", "ch:frictions": "ch65_frictions"}
# the chapters that point here
POINTERS = ("ch01_intro", "ch02_accounts", "ch04_money", "ch05_external", "ch17_tokugawa", "ch18_smith",
            "ch23_goldstandard", "ch28_depressionus", "ch55_consensus", "ch58_japanbubble", "ch62_moderation",
            "ch63_minsky", "ch65_frictions")
# the persons of this chapter with their dates: their first mention (as a person) gives them
PERSONS = (("伯南克", "伯南克（Ben Bernanke，1953— ）"), ("白芝浩", "白芝浩（Walter Bagehot，1826—1877）"),
           ("保尔森", "保尔森（Henry M. Paulson，1946 年生）"), ("泰勒", "泰勒（John B. Taylor，1946 年生）"),
           ("贝克斯特伦", "贝克斯特伦（Urban Bäckström，1954 年生）"))


def book(F, Q):
    """Life dates and what other chapters tell."""
    t = tex_text()
    for words, ch in OTHER_LIVES:
        assert words in t and words in chapter(ch), (words, ch)
    has("loc_bernanke", "b. 12-13-53")
    has("loc_taylor", "b. Dec. 8, 1946")
    has("loc_backstrom", "Bäckström, Urban, 1954-")
    has("loc_paulson_head", "Paulson, Henry M., 1946-")
    assert F["loc_paulson_b"][0] == F["loc_paulson_head"][0]
    for here, ch, there_ in EVENTS:
        assert here in t, here
        assert there_ in chapter(ch), (ch, there_)
    named = set(re.findall(r"\\chref\{(ch:[^}]+)\}", t)) | set(re.findall(r"\\nameref\{(ch:[^}]+)\}", t))
    assert named == set(LATER), sorted(named ^ set(LATER))
    for label, ch in LATER.items():
        assert f"\\label{{{label}}}" in (ROOT / "zh" / f"{ch}.tex").read_text(encoding="utf-8"), (label, ch)
    for ch in POINTERS:
        assert re.search(r"\\(?:chref|ref|nameref)\{ch:gfc\}", chapter(ch)), ch
    body = t[t.index("\\end{chapterguide}"):]
    for name, words in PERSONS:
        assert body.count(words) == 1, name
        first = re.search(name, body).start()
        assert first == body.index(words) + words.index(name), name          # the first mention gives the dates
    print(f"ok {len(OTHER_LIVES)} persons of other chapters, {len(EVENTS)} statements of other chapters, "
          f"{len(LATER)} other chapters named, {len(POINTERS)} chapters point here, {len(PERSONS)} persons first named "
          f"with their dates")


# the bibliography item of each document of the snapshot
ITEM_OF = {"fcic_64": "fcic2011", "gor08_64": "gorton2008", "gm09_64": "gorton2009", "tay07_64": "taylor2007",
           "sic2_64": "sic2010", "sic21_64": "sic2010", "sicpg_64": "sic2010", "scap09_64": "frb2009scap",
           "bt10_64": "bernanke2010b", "bs09_64": "bernanke2009", "bs08_64": "bernanke2008", "ba10_64": "bernanke2010a",
           "swap08_64": "frb2008swap", "cut08_64": "frb2008cut", "g20_64": "g202009", "loc_paulson64": "loc64"}
# the documents of the data snapshots
DATA_ITEM = {("gfc_cp", "cp_64"): "frbcp2026", ("gfc_fed", "h41_64"): "frbh412026"}
OWN = set(ITEM_OF.values()) | set(DATA_ITEM.values())
# the works of other chapters' blocks this chapter cites
OTHERS = {"bagehot1873", "bea53", "fra1913", "h15data", "loc28", "loc54", "loc58", "rockoff2009", "shiller62",
          "sprague1910"}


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


def pages(src: str, pattern: str, fmt=str) -> str:
    ps = []
    for r in _own().itertuples():
        if r.file == src:
            m_ = re.fullmatch(pattern, r.juan)
            if m_:
                ps.append(int(m_.group(1)))
    return runs(ps, fmt)


def page_list(src: str) -> str:
    """What the bibliography says of the pages of a document: the front matter, then the numbered pages."""
    parts = []
    for (s_, n), label in sorted(FRONT.items(), key=lambda kv: kv[0][1]):
        if s_ == src and any(r.file == src and r.juan == f"{label} (PDF p. {n})" for r in _own().itertuples()):
            parts.append(f"{FRONT_ZH[label]}（PDF 第 {n} 页）")
    if src in ROMAN:
        rom = pages(src, r"p\. [ivxl]+ \(PDF p\. (\d+)\)", lambda p: roman(p - 1))
        pdf = pages(src, r"p\. [ivxl]+ \(PDF p\. (\d+)\)")
        parts.append(f"前言第 {rom} 页（PDF 第 {pdf} 页）")
    off = OFFSETS[src]
    tail = f"印刷页码 = PDF 页码 {'+' if off > 0 else '−'} {abs(off)}" if off else "印刷页码与 PDF 页码相同"
    parts.append(f"第 {pages(src, r'p. (\d+) \(PDF p. \d+\)')} 页（PDF 第 {pages(src, r'p. \d+ \(PDF p. (\d+)\)')} 页；"
                 f"{tail}）")
    return "、".join(parts)


@lru_cache(maxsize=None)
def block() -> tuple[str, dict[str, str], dict[str, str]]:
    """The bibliography block of Chapter 64, its items and all items of the bibliography."""
    bib = (ROOT / "references_zh.tex").read_text(encoding="utf-8")
    start = bib.index("% ---- 第 64 章")
    following = re.search(r"^% ---- 第 \d+ 章", bib[start + 1:], re.MULTILINE)
    end = start + 1 + following.start() if following else bib.index("\\end{thebibliography}")
    text = bib[start:end]
    assert bib.index("% ---- 第 63 章") < start
    items = {m_.group(1): m_.group(2) for m_ in re.finditer(r"\\bibitem\{([^}]+)\}(.*)", text)}
    allitems = {m_.group(1): m_.group(2) for m_ in re.finditer(r"\\bibitem\{([^}]+)\}(.*)", bib)}
    keys = re.findall(r"\\bibitem\{([^}]+)\}", bib)
    assert len(keys) == len(set(keys)), "a key is used twice"
    return text, items, allitems


def unescape(s: str) -> str:
    return re.sub(r"\\([$%&_#~])", r"\1", re.sub(r"\\url\{([^}]*)\}", r"\1", s)).replace("--", "-")


def witnesses(F, Q):
    """The licences and the bibliography block of the chapter."""
    m = meta()
    lic = m["license"]
    for words in ("No figure, chart or table of any source is reproduced", "17 U.S.C. § 105",
                  "row frb_public of latamdebt_facts", "No row quotes an e-mail address", "a telephone number",
                  "acknowledgement footnote of Gorton and Metrick's title page"):
        assert words in lic, words
    assert "@" not in str(m)
    lat = load_snapshot("latamdebt_facts", dtype=str, keep_default_na=False)[0]
    assert "may be copied and distributed without permission" in lat[lat.id == "frb_public"].quote.iloc[0]
    text, items, allitems = block()
    assert FETCH in unescape(text)
    for n in ("gfc\\_facts", "gfc\\_cp", "gfc\\_rates", "gfc\\_fed", "gfc\\_home", "gfc\\_us", *(
            k.replace("_", "\\_") for k in REUSED)):
        assert n in text, n
    assert f"共 {len(items)} 条" in text
    assert set(items) == OWN, sorted(set(items) ^ OWN)
    for key in OWN - {"loc64", "frbcp2026", "frbh412026"}:
        assert "正文里的中文是本书的翻译" in items[key], key
    for key in ("fcic2011", "frb2009scap", "bernanke2008", "bernanke2009", "bernanke2010a", "bernanke2010b",
                "frb2008cut", "frb2008swap", "frbcp2026", "frbh412026"):
        assert "公有领域（17 U.S.C. § 105）" in items[key], key
    assert "不同意见" in items["fcic2011"] and "销售与联系方式" in items["fcic2011"]
    assert "致谢的脚注不引" in items["gorton2009"]
    # every document is named by its URL and SHA-256
    for key, s in m["sources"].items():
        body = allitems[ITEM_OF[key]]
        assert unescape(s["url"]) in unescape(body), key
        assert s["sha256"] in body, key
    for (snap, doc), item in DATA_ITEM.items():
        d = load_snapshot(snap)[1]["documents"][doc]
        assert unescape(d["url"]) in unescape(items[item]) and d["sha256"] in items[item], item
    # the pages of each work, as the snapshot's rows have them
    for src in OFFSETS:
        want = page_list(src)
        assert want in allitems[ITEM_OF[src]], (src, want)
    # the other chapters' items say what this chapter uses
    for item in OTHERS:
        assert "第 64 章另用" in allitems[item], item
    cited = {k.strip() for c in re.findall(r"\\cite\{([^}]+)\}", tex_text()) for k in c.split(",")}
    assert cited <= set(allitems), sorted(cited - set(allitems))
    own = set(items)
    others = cited - own
    assert others == OTHERS, sorted(others ^ OTHERS)
    assert own <= cited, sorted(own - cited)
    print(f"ok {len(cited)} works cited, {len(items)} in the bibliography block of Chapter 64")


MARKERS = {"本书的解读": 25, "本书的计算": 34, "本书的推导": 0, "本书的概括": 9, "本书的设定": 6, "本书的核对": 1}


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
    # documents are not the subjects of sentences: the author is named
    for bad in ("报告说", "演讲说", "演说说", "论文说", "书里说", "表说", "表注说", "网页说", "备忘录说", "新闻稿说",
                "记录说", "讲话说", "摘要说", "讲稿说", "综述说", "文档说", "工作簿说", "脚注说", "手册说", "声明说",
                "信说", "评述说", "公报说", "序言说", "法令说", "决定说", "通知说", "文章说", "统计说", "计划说",
                "数据显示", "调查显示", "正文说", "演讲里写", "条约说", "年报说", "报告提出", "法令要求", "报告用",
                "大事记说", "幻灯片说", "演示文稿说", "证词说", "数据就是", "方案说", "要旨说", "调查说", "年表说"):
        assert bad not in t, bad
    frame = re.compile(r"按[^，。；“”]{0,40}?的(?:说法|转述|解释|估计|叙述|描述|判断|概括|统计|数|记录|计算|整理|表|指数|数据库|定义|分类|综述|数据|区分|说明|模型|汇率|大事记|写法|日平均|月平均|口径|资产负债表|年表)")
    for s in re.split(r"(?<=[。？！])|\n", re.sub(r"“[^”]*”", "“”", main_)):
        assert len(frame.findall(s)) <= 1, s
    # the two debates are left open, each side with its best reply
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
    assert t.count("\\begin{compare}") == 3 and t.count("\\begin{case}") == 1 and t.count("\\begin{pitfall}") == 0
    assert t.count("\\cmpsum{") == 3
    assert t.count("\\begin{deeper}[史料说明]") == 1 and t.count("\\begin{deeper}") == 1
    assert t.count("\\begin{keyeq}") == 2 and t.count("\\begin{equation}") == 0 and t.count("\\begin{align}") == 0
    assert t.count("\\begin{example}") == 2 and t.count("\\fig{") == 3 and t.count("\\begin{table}") == 0
    for label in ("fig:gfc_home", "fig:gfc_runs", "fig:gfc_fed"):
        assert f"\\figref{{{label}}}" in t, label
    # the symbols of Appendix B: no stars, no e^{...}
    assert not re.findall(r"\^\{?\*", t) and "e^{" not in t
    # the case box is outside the United States and the United Kingdom
    box = t[t.index("\\begin{case}"):t.index("\\end{case}")]
    assert "冰岛" in box
    print("ok " + "，".join(f"{w_} {t.count(w_)}" for w_ in MARKERS))


def main() -> None:
    df = _rows()
    F, Y, Q = facts(), years(), quotes()
    check_readings(_own())
    check_text(df)
    for part in (guide, opening, world, housing, runs_text, lehman, response, case, history, debate, sources_box,
                 legacy, takeaways, ending, headings, captions):
        part(F, Y, Q)
    example_tranche(F)
    example_haircut(F)
    arithmetic()
    figures_data()
    book(F, Q)
    witnesses(F, Q)
    counts()
    coverage()
    anchors(str(TEX), set(df["id"]), script=Path(__file__))


if __name__ == "__main__":
    main()
