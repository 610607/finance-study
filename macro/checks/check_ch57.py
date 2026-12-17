"""Chapter 57 (劳动市场与失业): every number and every quotation in zh/ch57_labor.tex.

    python3 checks/check_ch57.py

Inputs:
  labor_facts                   quotations of the chapter's sources with their page: the scientific backgrounds of the
                                Prize in Economic Sciences of 2010 and 2001 and the press release of 2010; the Nobel
                                lectures of Pissarides, Mortensen and Stiglitz; Lindbeck and Snower (2002); Blanchard
                                and Summers (1986); Bentolila, Dolado and Jimeno (2012); Blanchard (2017); the ONS's
                                bulletin of May 2022, the release date of its series and its terms; Spain's Real
                                Decreto-ley 32/2021; Eurostat's copyright notice; Crossref records; Library of Congress
                                name authority records. data/fetch/verify_web_quotes.py checks the quotations against the
                                documents; data/fetch/labor57.py fetches them and checks each on its page
  labor_uk                      the ONS's unemployment rate (MGSX), unemployed (MGSC) and vacancies (AP2Y): the quarters
                                2001Q2-2025Q4 and the three-month periods named by their middle month
  labor_ameco                   AMECO's unemployment rate (ZUTN) of eight countries, 1960-2025
  labor_temp                    Eurostat's temporary employees as a share of employees aged 15-64 (lfsa_etpgan), with
                                its flags
  REUSED                        Friedman (1968) and his authority record (Chapter 44), Rebelo (2005) and the 2004
                                background (Chapter 53), the 2025 background (Chapter 56), the European Commission's
                                legal notice (Chapter 50) and the terms of nobelprize.org (Chapter 49), checked by the
                                scripts of their chapters
  zh/...                        the statements of other chapters that this chapter repeats (EVENTS); the chapters that
                                point here (POINTERS)

This script

1. reads the numbers of every row of labor_facts from its quotation by the rules of READINGS and compares them with
   the value column;
2. finds every “…” of the text among the renderings of TRANSLATIONS, and the words of the source each one renders
   (KEYWORDS) in the rows; the quotations stay short;
3. checks each number of the text with said(): the phrase is in the text and each number is the value of a row, a
   teaching input, a result of the models (the 2010 background's search-and-matching model, the book's version of the
   no-shirking condition, Blanchard and Summers's two membership rules), or of the book's measures on the ONS's, AMECO's
   and Eurostat's data; every Arabic number of the text must lie in a phrase said() read (coverage()); every chain
   a = b of plain arithmetic in the text's math holds (arithmetic());
4. checks the equations as printed and the claims made of them (models()), the direction words of the compare boxes,
   the table and the data of the figures (figsrc/fig_ch57.py imports them from here), the life dates, what other
   chapters tell, the licences and the bibliography block of Chapter 57;
5. lists the rows no "% 据:" anchor of the text names (common.anchors).

SciPy is used as it is: scipy.optimize.brentq finds the tightness of the matching model, minimize_scalar the
planner's tightness of the Hosios check. statsmodels 0.14.5's adfuller fails on import under pandas 3 (asserted
below); the augmented Dickey-Fuller regression is run with the same library's OLS (the change in u on a constant, the
lagged level and one lagged change, as adfuller's regression with one lag) and its p-value is the library's
mackinnonp, as adfuller computes it.

Set CH57_TEX to a scratch copy of the chapter to run the checks on it (mutation tests).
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
from scipy.optimize import brentq, minimize_scalar
from statsmodels.regression.linear_model import OLS
from statsmodels.tsa.adfvalues import mackinnonp
from common import ROOT, anchors, load_snapshot, quoted

TEX = Path(os.environ.get("CH57_TEX", ROOT / "zh" / "ch57_labor.tex"))       # a scratch copy for mutation tests
GUIDE = "为什么同时存在大量空缺岗位和大量失业者？欧洲的失业为什么长期居高不下？"
PREV = "为什么同时存在大量空缺岗位和大量失业者？"            # the question Chapter 56 ends with
NEXT = "广场协议之后的日本发生了什么？泡沫破裂为什么让经济停滞了这么久？"   # Chapter 58's guide question
FETCH = "data/fetch/labor57.py"
SNAP, UK, AMECO, TEMP = "labor_facts", "labor_uk", "labor_ameco", "labor_temp"
# the rows of other snapshots this chapter relies on, with the script that fetches each snapshot
REUSED = {"naturalrate_facts": ("data/fetch/naturalrate44.py",
                                ("loc_friedman", "f68_natural", "f68_immutable", "f68_manmade", "f68_minimum",
                                 "f68_fn3", "f68_limits", "gnd_phelps", "gnd_phelps_b")),
          "consumption_facts": ("data/fetch/consumption39.py", ("loc_hall",)),
          "islm_facts": ("data/fetch/islm33.py", ("loc_hicks",)),
          "rbc_facts": ("data/fetch/rbc53.py", ("reb_rudimentary", "adv_extensive")),
          "endogenous_facts": ("data/fetch/endogenous56.py", ("nb25_churn", "nb25_ten")),
          "budget_facts": ("data/fetch/budget50.py", ("am_license",)),
          "credibility_facts": ("data/fetch/credibility49.py", ("nbc_quote",))}


# ---------------------------------------------------------------------------------------------------
# Loaders
@lru_cache(maxsize=None)
def _own() -> pd.DataFrame:
    df, m = load_snapshot(SNAP, dtype=str, keep_default_na=False)
    assert 57 in m["used_in"] and m["fetch"] == FETCH
    assert df["id"].is_unique
    return df


@lru_cache(maxsize=None)
def _rows() -> pd.DataFrame:
    """The rows of labor_facts and the rows of other snapshots that the chapter relies on."""
    parts = [_own().assign(snapshot=SNAP)]
    for name, (fetch, ids) in REUSED.items():
        df, m = load_snapshot(name, dtype=str, keep_default_na=False)
        assert 57 in m["used_in"] and m["fetch"].startswith(fetch), name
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
    """The month a row prints by its English name."""
    has(rid, name)
    return MONTHS.index(name) + 1


# ---------------------------------------------------------------------------------------------------
# 1. Readings of the numbers (the same rules wrote the value column when the snapshot was built)
SMALL = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
         "ten": 10}


def cardinal(s: str) -> float:
    """An English cardinal: 'three', 'Two'."""
    return float(sum(SMALL.get(w, 0) for w in s.lower().replace("-", " ").split()))


def figure(s: str) -> float:
    """'1,295,000', '.93', '-0.4', '−5.0' and full-width digits."""
    return float(unicodedata.normalize("NFKC", s).replace(",", "").replace("−", "-"))


HOW = {"num": figure, "card": cardinal}
# id -> [(phrase, how)], in order. A phrase 'context|word' is searched as a whole and read from `word`. The rows that
# READINGS does not name read nothing.
READINGS: dict[str, list[tuple[str, str]]] = {
    'ons_date': [('May |2022', 'num')],
    'ons_release': [('date: |17', 'num'), ('May |2022', 'num')],
    'ons_rate': [('March |2022', 'num'), ('by |0.3', 'num'), ('to |3.7', 'num')],
    'ons_vac': [('April |2022', 'num'), ('of |1,295,000', 'num')],
    'pr10_date': [('|11', 'num'), ('October |2010', 'num')],
    'pr10_diamond': [('Born |1940', 'num')],
    'pr10_mortensen': [('Born |1939', 'num')],
    'pr10_pissarides': [('Born |1948', 'num')],
    'loc_diamond': [('A., |1940', 'num')],
    'loc_mortensen_b': [('|1939', 'num')],
    'loc_mortensen_d': [('|2014', 'num')],
    'loc_beveridge': [('Baron, |1879', 'num'), ('-|1963', 'num')],
    'loc_blanchard': [('Olivier (|1948', 'num')],
    'loc_summers': [('|1954', 'num')],
    'loc_stiglitz': [('Eugene), |1943', 'num')],
    'nb10_title': [('|11', 'num'), ('OCTOBER |2010', 'num')],
    'nb10_key': [('Pissarides (|1994', 'num')],
    'nb10_key85': [('Pissarides (|1985', 'num')],
    'nb10_pissarides85': [('Pissarides (|1985', 'num')],
    'nb10_eq5': [('(|5', 'num')],
    'nb10_beveridge': [('(|1879', 'num'), ('–|1963', 'num')],
    'nb10_values': [('(|6', 'num'), ('(|7', 'num')],
    'nb10_values89': [('(|8', 'num'), ('(|9', 'num')],
    'nb10_free': [('V = |0', 'num')],
    'nb10_demand': [('eqs. (|8', 'num'), ('(|9', 'num')],
    'nb10_eq10': [('(|10', 'num')],
    'nb10_beta': [('(|0', 'num'), (', |1', 'num')],
    'nb10_eq11': [('(|11', 'num')],
    'nb10_eq12': [('(|1', 'num'), ('(|12', 'num')],
    'nb10_eq13': [('(|1', 'num'), ('(|13', 'num')],
    'nb10_equilibrium': [('(|10', 'num'), ('(|13', 'num'), ('from (|5', 'num')],
    'nb10_fn6': [('into (|11', 'num'), ('V = |0', 'num')],
    'nb10_fn7': [('in (|8', 'num'), ('in (|11', 'num'), ('into (|6', 'num'), ('into (|12', 'num')],
    'nb10_exhaust': [('Mortensen (|1977', 'num')],
    'nb10_bd': [('Diamond (|1990', 'num')],
    'nb10_pp': [('Pissarides (|2001', 'num')],
    'nb10_shimer': [('Shimer (|2005', 'num')],
    'nb10_p2009': [('Pissarides (|2009', 'num')],
    'nb10_leisure': [('Manovskii, |2008', 'num'), ('Nagypal, |2007', 'num')],
    'nb10_diamond81': [('Diamond (|1981', 'num')],
    'nb10_hosios': [('Hosios (|1990', 'num')],
    'nb10_cd': [('Section |3', 'num')],
    'pl_heading': [('December |8', 'num'), (', |2010', 'num')],
    'pl_volume': [('(|1970', 'num')],
    'pl_wagedist': [('Diamond (|1971', 'num'), ('Rothschild (|1973', 'num')],
    'pl_blackbox': [('our |2001', 'num')],
    'pl_switch90': [('the |1990', 'num'), ('the |1980', 'num')],
    'pl_britain': [('Pissarides (|1989', 'num'), ('the |1980', 'num')],
    'pl_shimer': [('Shimer (|2005', 'num')],
    'pl_hm2': [('Manovskii, |2008', 'num'), ('Pissarides, |2009', 'num')],
    'pl_hall': [('Hall (|2005', 'num')],
    'pl_primary': [('over |25', 'num')],
    'pl_wages': [('in |1932', 'num')],
    'pl_ltu_1980s': [('in the |1980', 'num')],
    'ml_title': [('December |8', 'num'), (', |2010', 'num')],
    'ml_house': [('|Two', 'card'), ('of |35', 'num')],
    'n01_title': [('October |10', 'num'), (', |2001', 'num')],
    'n01_ss': [('Stiglitz (|1984', 'num')],
    'sl_title': [('December |8', 'num'), (', |2001', 'num')],
    'sl_problem': [('I [|1984', 'num')],
    'sl_ref': [('Review, |74', 'num'), ('(|3', 'num'), ('June |1984', 'num'), ('pp. |433', 'num'), ('-|444', 'num')],
    'is_title': [('No. |534', 'num'), ('July |2002', 'num')],
    'is_europe': [('past |25', 'num')],
    'is_underbid': [('the |three', 'card')],
    'is_related': [('These |three', 'card')],
    'bs_33': [('at |3.3', 'num'), ('period |1945', 'num'), ('-|1970', 'num'), ('since |1970', 'num')],
    'bs_12': [('over |12', 'num')],
    'bs_fn1': [('summing to |1', 'num')],
    'bs_loose': [('equal to |1', 'num')],
    'bs_years': [('period |1890', 'num'), ('-|1985', 'num'), ('and |1892', 'num'), ('-|1985', 'num')],
    'bs_ar_uk': [('u = |.93', 'num'), ('= |2.1', 'num'), ('(|.04', 'num')],
    'bs_ar_us': [('u = |.90', 'num'), ('= |2.0', 'num'), ('(|.04', 'num')],
    'bs_level': [('from |1920', 'num'), ('to |1940', 'num'), ('pre-|1920', 'num'), ('until the |1960', 'num')],
    'bs_layard': [('from |2.4', 'num'), ('in |1967', 'num'), ('to |9.2', 'num'), ('in |1981', 'num'), ('-|1983', 'num'), ('from |1.3', 'num'), ('to |6.2', 'num'), ('from |2.2', 'num'), ('to |6.9', 'num')],
    'bs_mismatch': [('the |1960', 'num')],
    'bs_three': [('|Three', 'card')],
    'bs_eq21': [('(|2.1', 'num')],
    'bs_eqn': [('a(|2', 'num'), (') − |1', 'num')],
    'bs_one': [('m = |1', 'num')],
    'bs_rearmament': [('the |1930', 'num')],
    'cr_bs1986': [('|15', 'num'), ('-|78', 'num'), ('10.1086 |1', 'num')],
    'bdj_journal': [('Studies |2012', 'num'), (', |1', 'num'), (':|4', 'num')],
    'bdj_temp': [('in |1980', 'num'), ('around |7.5', 'num'), ('around |14', 'num'), ('(|23', 'num'), ('(|25', 'num')],
    'bdj_1984': [('from |1984', 'num'), ('close to |20', 'num')],
    'bdj_swings': [('around |5', 'num'), ('in |1978', 'num'), ('above |17', 'num'), ('in |1985', 'num'), ('around |13', 'num'), ('in |1990', 'num'), ('to |20', 'num'), ('in |1994', 'num')],
    'bdj_2007': [('of |1995', 'num'), ('-|2006', 'num'), ('to |8', 'num'), ('in |2007', 'num'), ('staggering |25', 'num')],
    'bdj_bj2006a': [('Jimeno (|2006', 'num')],
    'bdj_t_u': [('u |6.1', 'num'), (' |-0.4', 'num'), (' |11.2', 'num')],
    'bdj_t_y': [('Y/Y |-2.4', 'num'), (' |-5.4', 'num'), (' |-5.0', 'num')],
    'bdj_t_prod': [('(Y/H)/(Y/H) |6.0', 'num'), (' |-3.0', 'num'), (' |2.7', 'num')],
    'bdj_t_hours': [('(H/N)/(H/N) |-2.2', 'num'), (' |-2.6', 'num'), (' |1.8', 'num')],
    'bdj_t_lf': [('LF/LF |-0.1', 'num'), (' |-0.2', 'num'), (' |1.7', 'num')],
    'pi_title': [('PAPER |17', 'num'), ('-|14', 'num'), ('November |2017', 'num')],
    'pi_1980s': [('the |1980', 'num')],
    'pi_disappeared': [('mid-|1980', 'num'), ('about |2007', 'num')],
    'pi_summers': [('Summers (|2014', 'num')],
    'pi_22': [('at |22', 'num'), ('last |50', 'num')],
    'pi_122': [('identify |122', 'num')],
    'pi_dis': [('the |22', 'num')],
    'pi_13': [('from |1', 'num'), ('to |3', 'num')],
    'pi_common': [('early |1980', 'num')],
    'pi_15': [('only |15', 'num'), ('the |22', 'num')],
    'pi_19': [('to |19', 'num')],
    'pi_infl': [('from |-0.40', 'num'), ('to |0.12', 'num')],
    'boe_title': [('ley |32', 'num'), ('/|2021', 'num'), ('de |28', 'num'), ('núm. |313', 'num')],
    'boe_art15': [('artículo |15', 'num'), ('Artículo |15', 'num')],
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


N_QUOTED = 106
# printed page = PDF page + offset
OFFSETS = {"nb10_57": -1, "nb10img_57": -1, "pisslec_57": 395, "mortlec_57": 358, "nb01_57": -1, "stiglec_57": 471,
           "iza534_57": -3, "bs1986_57": 13, "bs1986img_57": 13, "piie1714_57": 0}
OF29 = "bdj2012_57"                          # cited as 'p. N of 29', the PDF page
IMG = "read from the page image"
WEB = ("pr10_57", "onsmay22_57", "onsterms_57", "estatcopy_57", "boe2021_57")
# the documents whose rows are checked without spaces: OCR texts of scans and clipped pages, a spaced-out text layer
SCANS = ("nb01_57", "bs1986_57")
TWINS = (("nb10img_57", "nb10_57"), ("bs1986img_57", "bs1986_57"))


def offset_words(off: int) -> str:
    return "printed page = PDF page" + (f" {'+' if off > 0 else '-'} {abs(off)}" if off else "")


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
    assert "English cardinals" in notes and all(f"'{w}'" in notes for w in ("two", "three"))
    assert set(src) == set(df["file"]), sorted(set(src) ^ set(df["file"]))
    # printed pages against PDF pages
    for key, off in OFFSETS.items():
        v = version(key)
        assert offset_words(off) + ("" if off else ")") in v or "the same file as" in v, key
        for r in df[df["file"] == key].itertuples():
            g = re.match(r"(?:p\. (\d+)|title page) \(PDF p\. (\d+)\)", r.juan)
            assert g, (r.id, r.juan)
            if g.group(1):
                assert int(g.group(1)) == int(g.group(2)) + off, (r.id, r.juan)
            else:
                assert int(g.group(2)) == 1, (r.id, r.juan)                   # the title page is the first
            assert r.juan == g.group(0) or r.juan == g.group(0) + ", " + IMG, (r.id, r.juan)
    assert "pages 'N of 29' = PDF page N" in version(OF29)
    for r in df[df["file"] == OF29].itertuples():
        g = re.fullmatch(r"p\. (\d+) of 29 \(PDF p\. (\d+)\)", r.juan)
        assert g and g.group(1) == g.group(2), (r.id, r.juan)
    for r in df.itertuples():
        fmt = src[r.file]["format"]
        if IMG in r.juan:
            assert fmt == "image" and r.file in dict(TWINS), r.id
        if r.file in WEB:
            assert r.juan == "web page" and fmt == "html", (r.id, r.juan)
        if fmt == "json":
            assert r.juan == ("API record" if r.file.startswith("cr_") else "authority record"), (r.id, r.juan)
        if fmt == "txt":
            assert r.juan == "CSV file", (r.id, r.juan)
    for key in SCANS:
        assert src[key]["format"] == "image" and "spaces and hyphens are removed" in version(key), key
        assert "Tesseract OCR" in version(key), key
    assert "spaces the letters of its words apart" in version("stiglec_57")
    for twin, doc in TWINS:
        assert src[twin]["sha256"] == src[doc]["sha256"] and src[twin]["url"] == src[doc]["url"], twin
        assert "the same file as " + doc in version(twin), twin
    print(f"ok {len(df)} rows; {len(READINGS)} read by rules")


# ---------------------------------------------------------------------------------------------------
# 2. The quotations of the text: each “…” is a rendering of words of rows
TRANSLATIONS = {
    "自愿的": ("pl_neither",),
    "非自愿的": ("pl_neither", "is_involuntary"),
    "自然": ("f68_immutable",),
}
# the words of the source each rendering renders, in the quotation
KEYWORDS = {
    "pl_neither": ['"voluntary"', '"involuntary"'],
    "is_involuntary": ['"involuntary"'],
    "f68_immutable": ['"natural"'],
}
# the titles of the text, in 《》, and the published titles of the rows
TITLES = {"《劳动者章程》": ("boe_estatuto", "Estatuto de los Trabajadores")}
JOURNALS = {"《NBER 宏观经济学年刊》": ("cr_bs1986_annual", "NBER Macroeconomics Annual")}


def tex_text() -> str:
    return "\n".join(l for l in TEX.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("%"))


def text_quotations() -> list[str]:
    """The “…” of the text; the chapter's questions are in the guide and close the opening (checked by opening())."""
    t = tex_text().rstrip()
    assert t.endswith(NEXT), "the last words are not Chapter 58's question"
    assert t.count(GUIDE) == 2, "the questions are not in the guide and the opening"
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
    for title, (rid, words) in JOURNALS.items():
        has(rid, words)
    # the quotations are a small part of the text: at most two quoted words in a paragraph
    for para in t.split("\n"):
        assert len(re.findall(r"“[^”]*”", para)) <= 2, para[:60]
    print(f"ok {n} quotations of the text found in the snapshots ({len(used)} distinct); "
          f"{len(TITLES)} titles, {len(JOURNALS)} journals")


# ---------------------------------------------------------------------------------------------------
# 3. Numbers: said() and the parts of the text it does not read
AMOUNT = re.compile(r"(\d[\d,]*(?:\.\d+)?)")
# what is not a number of the story: labels, citations, cross-references, the key equations (models() reads them), the
# display math, the sub- and superscripts of the math, the figures' labels, the codes of the series
MASKS = [re.compile(r"\\begin\{keyeq\}.*?\\end\{keyeq\}", re.DOTALL),
         re.compile(r"\\\[.*?\\\]", re.DOTALL),
         re.compile(r"\\(?:label|cite|chref|secref|figref|tabref|exref|eqref|ref|nameref|url|fig)\{[^}]*\}"),
         re.compile(r"_\{[^}]*\}|_\d"),
         re.compile(r"\^\{[^}]*\}|\^\d"),
         re.compile(r"\{(?:fig|tab):[^}]*\}"),
         re.compile(r"\b(?:AP2Y|MGSX|MGSC|ZUTN)\b")]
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
    for b in bad[:150]:
        print("    not read:", b)
    assert not bad, f"{len(bad)} numbers of the text not read by said()"
    print(f"ok all {len(runs_)} numbers of the text are read by said() ({len(set(COVERED))} phrases)")


N_ARITHMETIC = 2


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
# The 2010 background's model (Pissarides 1985): eqs. (5), (10), (13) with the matching function A u^λ v^(1-λ); the
# book writes ψ for its q, p for its y, z for its b and X for its V. ex:labor-dmp: a quarter is one period.
BASE = dict(p=1.0, z=0.4, k=0.5, beta=0.5, lam=0.5, A=1.35, phi=0.10, r=0.012)
# tab:labor-dmp: one parameter at a time (the book's settings)
CASES = [("基准", {}), ("失业救济 $z=0.6$", {"z": 0.6}), ("生产率 $p=0.95$", {"p": 0.95}),
         ("匹配效率 $A=1.08$", {"A": 1.08}), ("岗位消失 $\\phi=0.12$", {"phi": 0.12})]
P_DROP, A_DROP = 0.05, 0.20                 # the two shocks of the compare box and the figure
SHIMER_DP = 0.01                            # the debate: productivity 1% lower
Z_HIGH = 0.95                               # the debate: a high value of unemployment, k recalibrated


def par(**kw) -> dict:
    return {**BASE, **kw}


def theta_eq(**kw) -> float:
    """(13) in (10): (1 - β)(p - z) = k[βθ + (r + φ)θ^λ / A], solved by brentq."""
    q = par(**kw)
    f = lambda th: (1 - q["beta"]) * (q["p"] - q["z"]) - q["k"] * (q["beta"] * th + (q["r"] + q["phi"]) * th ** q["lam"]
                                                                   / q["A"])
    assert f(1e-12) > 0 > f(1e3)
    return brentq(f, 1e-12, 1e3, xtol=1e-14, rtol=1e-14)


def steady(**kw) -> dict:
    """θ, the job-finding rate α = Aθ^(1-λ), the vacancy-filling rate ψ = Aθ^(-λ), u from (5), v = uθ, w from (13)."""
    q = par(**kw)
    th = theta_eq(**kw)
    alpha = q["A"] * th ** (1 - q["lam"])
    psi = q["A"] * th ** (-q["lam"])
    u = q["phi"] / (q["phi"] + alpha)
    w = (1 - q["beta"]) * q["z"] + q["beta"] * (q["p"] + q["k"] * th)
    return dict(theta=th, alpha=alpha, psi=psi, u=u, v=u * th, w=w)


def values(**kw) -> dict:
    """The values of the deeper box: U, W, J from rU = z + α(W - U), rW = w + φ(U - W), rJ = p - w + φ(X - J) with
    free entry X = 0, solved as a linear system with the equilibrium α and w."""
    q, s = par(**kw), steady(**kw)
    r, phi, a = q["r"], q["phi"], s["alpha"]
    M = np.array([[r + a, -a, 0.0], [-phi, r + phi, 0.0], [0.0, 0.0, r + phi]])
    U, W, J = np.linalg.solve(M, [q["z"], s["w"], q["p"] - s["w"]])
    return dict(U=U, W=W, J=J)


def beveridge_u(v: float, A: float, phi: float = BASE["phi"], lam: float = BASE["lam"]) -> float:
    """The u on the Beveridge curve (5) at the vacancy rate v: u = φ/(φ + A(v/u)^(1-λ)), solved by brentq."""
    return brentq(lambda u: u - phi / (phi + A * (v / u) ** (1 - lam)), 1e-9, 1.0, xtol=1e-15)


def k_for(theta: float, **kw) -> float:
    """The vacancy cost that makes θ the equilibrium (the debate's recalibration)."""
    q = par(**kw)
    return (1 - q["beta"]) * (q["p"] - q["z"]) / (q["beta"] * theta + (q["r"] + q["phi"]) * theta ** q["lam"] / q["A"])


def planner_theta(**kw) -> float:
    """With r = 0 the planner maximizes steady-state net output p(1 - u) + zu - kθu (minimize_scalar)."""
    q = par(**kw)
    def loss(th):
        u = q["phi"] / (q["phi"] + q["A"] * th ** (1 - q["lam"]))
        return -(q["p"] * (1 - u) + q["z"] * u - q["k"] * th * u)
    res = minimize_scalar(loss, bounds=(1e-6, 50), method="bounded", options={"xatol": 1e-12})
    return res.x


# The book's simplified no-shirking condition (ex:labor-shirk), a year is one period
NSC = dict(z=0.0, gamma=0.2, d=0.5, phi=0.1, r=0.05, p=1.0)
NSC_U = (0.10, 0.05, 0.02, 0.01)
NSC_D1, NSC_Z1 = 1.0, 0.3


def nsc_wage(u: float, **kw) -> float:
    """w = z + γ + (γ/d)(r + φ/u)."""
    q = {**NSC, **kw}
    return q["z"] + q["gamma"] + q["gamma"] / q["d"] * (q["r"] + q["phi"] / u)


def nsc_u(**kw) -> float:
    """The equilibrium u where the no-shirking wage equals p: u = φ/[(p - z - γ)d/γ - r]."""
    q = {**NSC, **kw}
    return q["phi"] / ((q["p"] - q["z"] - q["gamma"]) * q["d"] / q["gamma"] - q["r"])


def shirk_values(w: float, u: float, **kw) -> tuple[float, float, float]:
    """rE_N = w - γ + φ(U - E_N), rE_S = w + (φ + d)(U - E_S), rU = z + α(E_N - U) with α = φ(1 - u)/u: the values of
    working, of shirking and of unemployment."""
    q = {**NSC, **kw}
    r, phi, d, g = q["r"], q["phi"], q["d"], q["gamma"]
    a = phi * (1 - u) / u
    M = np.array([[r + phi, -phi], [-a, r + a]])
    EN, U = np.linalg.solve(M, [w - g, q["z"]])
    ES = (w + (phi + d) * U) / (r + phi + d)
    return EN, ES, U


# Blanchard and Summers: n_t = n0_t + D + ε_t - Eε; m = ∞ keeps n0 fixed, m = 1 sets n0_t = n_{t-1}
def bs_path(rule: str, shock: float = -0.01, T: int = 6, n0: float = 0.0, drift: float = -0.003) -> np.ndarray:
    """The expected path of employment after a surprise of `shock` in period 1, the shocks after it at their mean."""
    eps = np.zeros(T)
    eps[1] = shock
    n = np.zeros(T)
    for t in range(T):
        base = n0 if rule == "infinity" or t == 0 else n[t - 1]
        n[t] = base + drift + eps[t]
    return n


def bs_effect(rule: str) -> float:
    """The expected employment of period 2 less what it would be without the surprise of period 1."""
    return bs_path(rule)[2] - bs_path(rule, shock=0.0)[2]


# ---------------------------------------------------------------------------------------------------
# The data
COUNTRIES = ("USA", "GBR", "FRA", "DEU", "ESP", "ITA", "SWE", "JPN")
Y0, Y1 = 1960, 2025


@lru_cache(maxsize=None)
def uk() -> tuple[pd.DataFrame, pd.DataFrame]:
    """The quarters and the three-month periods (named by their middle month) of labor_uk."""
    df, m = load_snapshot(UK, dtype={"period": str, "kind": str})
    assert 57 in m["used_in"] and m["fetch"] == FETCH and m["citation"] == "onsdata"
    q = df[df["kind"] == "quarter"].set_index("period")
    mo = df[df["kind"] == "month"].set_index("period")
    assert q.index[0] == "2001Q2" and q.index[-1] == "2025Q4" and len(q) == 99
    assert mo.index[0] == "2001-05" and mo.index[-1] == "2025-11" and len(mo) == 295
    for per in q.index:                                  # a quarter is the three months named by its middle month
        y, k = int(per[:4]), int(per[-1])
        assert (q.loc[per, ["rate", "unemployed", "vacancies"]] == mo.loc[f"{y}-{3 * k - 1:02d}",
                                                                          ["rate", "unemployed", "vacancies"]]).all()
    return q, mo


@lru_cache(maxsize=None)
def ameco() -> pd.DataFrame:
    df, m = load_snapshot(AMECO)
    assert 57 in m["used_in"] and m["fetch"] == FETCH and "ameco50" in m["citation"]
    df = df.set_index("year")
    assert list(df.index) == list(range(Y0, Y1 + 1)) and tuple(df.columns) == COUNTRIES
    assert df.drop(columns="GBR").notna().all().all()
    assert df["GBR"].first_valid_index() == 1971 and df.loc[1971:, "GBR"].notna().all()
    return df


@lru_cache(maxsize=None)
def temp() -> pd.DataFrame:
    df, m = load_snapshot(TEMP, dtype={"flag": str}, keep_default_na=False)
    assert 57 in m["used_in"] and m["fetch"] == FETCH and m["citation"] == "eurostat57"
    df["share"] = [float(x) if x else math.nan for x in df["share"]]
    return df.set_index(["geo", "year"])


def ar1(s: pd.Series) -> float:
    """OLS of u_t on a constant and u_{t-1}."""
    y = s.dropna().to_numpy()
    X = np.column_stack([np.ones(len(y) - 1), y[:-1]])
    return OLS(y[1:], X).fit().params[1]


def adf_p(s: pd.Series) -> float:
    """The augmented Dickey-Fuller test with a constant and one lag: OLS of Δu_t on a constant, u_{t-1} and Δu_{t-1};
    the p-value of the t statistic of u_{t-1} by MacKinnon's approximation (statsmodels' mackinnonp)."""
    y = s.dropna().to_numpy()
    dy = np.diff(y)
    X = np.column_stack([np.ones(len(dy) - 1), y[1:-1], dy[:-1]])
    t = OLS(dy[1:], X).fit().tvalues[1]
    return float(mackinnonp(t, regression="c", N=1))


PHI_SIM, SIM_DRAWS = 0.95, 2000   # the power of the test: stationary AR(1) series with the European coefficient


def adf_power(phi: float, n: int, draws: int = 2000, burn: int = 100) -> float:
    """The share of `draws` simulated stationary AR(1) series u_t = φu_{t-1} + e_t (e standard normal, n years kept
    after `burn`) in which adf_p() rejects the unit root at 5%: the power of the book's test (numpy's generator,
    seed 57)."""
    rng = np.random.default_rng(57)
    hits = 0
    for _ in range(draws):
        e = rng.standard_normal(n + burn)
        u = np.zeros(n + burn)
        for t in range(1, n + burn):
            u[t] = phi * u[t - 1] + e[t]
        hits += adf_p(pd.Series(u[burn:])) < 0.05
    return hits / draws


@lru_cache(maxsize=None)
def persistence() -> pd.DataFrame:
    a = ameco()
    return pd.DataFrame({"ar": [ar1(a[c]) for c in COUNTRIES], "p": [adf_p(a[c]) for c in COUNTRIES]},
                        index=list(COUNTRIES))


def mean(c: str, y0: int, y1: int) -> float:
    return ameco().loc[y0:y1, c].mean()


# Bentolila, Dolado and Jimeno's Table 1 (log points), 2008Q1-2009Q4: US, Germany, Spain
BDJ = ("bdj_t_u", "bdj_t_y", "bdj_t_prod", "bdj_t_hours", "bdj_t_lf")


# ---------------------------------------------------------------------------------------------------
# 4. The equations as printed, and the claims made of them
EQ5 = "u=\\frac{\\phi}{\\phi+\\alpha(\\theta)} .\\label{eq:labor-beveridge}"
EQ10 = "p-w=\\frac{(r+\\phi)k}{\\psi(\\theta)} .\\label{eq:labor-jc}"
EQ13 = "w=(1-\\beta)z+\\beta(p+k\\theta) .\\label{eq:labor-wage}"
EQ_NSC = "w=z+\\gamma+\\frac{\\gamma}{d}\\left(r+\\frac{\\phi}{u}\\right) .\\label{eq:labor-nsc}"
EQ_BS = "n=n_0-a\\left(2\\frac{\\omega}{c}-1\\right)+(\\varepsilon-\\E\\varepsilon) .\\label{eq:labor-bs}"
DEEPER = ("$rU=z+\\alpha(\\theta)(W-U)$，$rW=w+\\phi(U-W)$", "$rX=-k+\\psi(\\theta)(J-X)$，$rJ=p-w+\\phi(X-J)$",
          "$W-U=\\beta(W-U+J)$", "$w=\\beta p+(1-\\beta)rU$")


def models() -> None:
    t = tex_text()
    # the equations as the sources print them (the renamings are stated in the text)
    for eq, rid, words in ((EQ5, "nb10_eq5", "u = φ/(φ + α(θ)). (5)"),
                           (EQ10, "nb10_eq10", "y − w = (r + φ)k/q(θ). (10)"),
                           (EQ13, "nb10_eq13", "w = (1 − β)b + β(y + kθ). (13)"),
                           (EQ_BS, "bs_eqn", "n = n̄₀ − a(2(b/c) − 1) + (e − Ee)"),
                           (DEEPER[0], "nb10_values", "rU = b + α(θ)(W − U) (6) rW = w + φ(U − W) (7)"),
                           (DEEPER[1], "nb10_values89", "rV = −k + q(θ)(J − V) (8) rJ = y − w + φ(V − J) (9)"),
                           (DEEPER[2], "nb10_eq11", "W(w) − U = β[W(w) − U + J(w) − V]. (11)"),
                           (DEEPER[3], "nb10_eq12", "w = βy + (1 − β)rU. (12)")):
        assert eq in t, eq
        has(rid, words)
    assert EQ_NSC in t
    has("nb10_rates", "h(1, v/u) = α(θ)")
    has("nb10_fill", "θ ≡ v/u", "h(u/v, 1) = q(θ)")
    has("nb10_matching", "H = h(uL, vL)")
    has("nb10_cd", "h(u, v) = Au^λ v^(1−λ)", "λ = β")
    has("bs_eq21", "n = −cw + e (2.1)")
    has("bs_utility", "U = p + bw")
    has("bs_uniform", "[Ee − a, Ee + a]")
    formula("$\\alpha(\\theta)=h(1,v/u)$，空缺找到人的比率是 $h(u/v,1)$")
    formula("稳态时流入失业的 $\\phi(1-u)L$ 等于流出失业的 $\\alpha(\\theta)uL$")
    say("新的雇佣由匹配函数 $H=h(uL,vL)$ 决定",
        "$h(u,v)=Au^{\\lambda}v^{1-\\lambda}$", "$n=-cw+e$", "在 $[\\E e-a,\\E e+a]$ 上均匀分布")
    # the renamings are stated: ψ for q, p for y, z for b, X for V; ε for e and ω for b; n_0 for n̄₀
    say("本书的 $q$ 是实际汇率，所以把它记作 $\\psi(\\theta)$", "科学院把它记作 $y$，本书的 $y$ 是产出缺口，所以记作 $p$",
        "记作 $b$，本书的 $b$ 是债务率，所以记作 $z$", "（科学院记作 $V$、$J$，本书的 $V$ 是货币流通速度）",
        "本书的 $e$ 是汇率，所以把冲击记作 $\\varepsilon$", "本书的 $b$ 是债务率，所以把这个系数记作 $\\omega$",
        "一个内部人群体期初有 $n_0$ 个成员")
    notes = meta()["notes"]
    for words in ("q(θ) (the vacancy-filling rate) is written ψ(θ)", "its y (output per worker) p",
                  "its b (unemployment compensation) z", "its V (the value of a vacancy) X", "Blanchard and Summers's shock e is written ε",
                  "their coefficient b on the wage ω", "their initial membership n̄₀ is written n_0"):
        assert words in notes, words
    # the DMP model: (13) in (10) gives the book's one equation in θ; at the root (10) and (13) hold, and the values
    # of the deeper box satisfy free entry J = k/ψ, the Nash split (11), rU = z + βkθ/(1 - β) and (12)
    rng = np.random.default_rng(57)
    for _ in range(2000):
        kw = dict(p=rng.uniform(0.8, 1.2), z=rng.uniform(0.0, 0.7), k=rng.uniform(0.05, 1.0),
                  beta=rng.uniform(0.1, 0.9), lam=rng.uniform(0.1, 0.9), A=rng.uniform(0.3, 2.0),
                  phi=rng.uniform(0.02, 0.2), r=rng.uniform(0.002, 0.03))
        q, s, v = par(**kw), steady(**kw), values(**kw)
        assert math.isclose(q["p"] - s["w"], (q["r"] + q["phi"]) * q["k"] / s["psi"], rel_tol=1e-9, abs_tol=1e-12)
        assert math.isclose(v["J"], q["k"] / s["psi"], rel_tol=1e-8)
        assert math.isclose(v["W"] - v["U"], q["beta"] * (v["W"] - v["U"] + v["J"]), rel_tol=1e-8)
        assert math.isclose(q["r"] * v["U"], q["z"] + q["beta"] * q["k"] * s["theta"] / (1 - q["beta"]), rel_tol=1e-8)
        assert math.isclose(s["w"], q["beta"] * q["p"] + (1 - q["beta"]) * q["r"] * v["U"], rel_tol=1e-8)
        assert math.isclose(s["alpha"], s["theta"] * s["psi"], rel_tol=1e-12)
        # the flows balance in the steady state (5): φ(1 - u) = αu
        assert math.isclose(q["phi"] * (1 - s["u"]), s["alpha"] * s["u"], rel_tol=1e-12)
        # the wage rises with z, p and θ (13); the tighter market raises the cost of a hire (10)
        assert q["beta"] > 0 and q["k"] > 0
    # Hosios: with r = 0 and λ = β the equilibrium θ is the planner's; with β ≠ λ it is not
    for lam in (0.3, 0.5, 0.7):
        assert math.isclose(theta_eq(r=0.0, lam=lam, beta=lam), planner_theta(r=0.0, lam=lam), rel_tol=1e-5)
    assert not math.isclose(theta_eq(r=0.0, beta=0.3), planner_theta(r=0.0), rel_tol=1e-2)
    # the Beveridge curve: v down along it; a lower A moves it out; p does not appear in it
    vs = np.linspace(0.02, 0.15, 14)
    us = [beveridge_u(v, BASE["A"]) for v in vs]
    assert np.all(np.diff(us) < 0)
    assert all(beveridge_u(v, (1 - A_DROP) * BASE["A"]) > beveridge_u(v, BASE["A"]) for v in vs)
    for case in ({"p": 1 - P_DROP}, {"z": 0.6}):
        s = steady(**case)
        assert math.isclose(s["u"], beveridge_u(s["v"], BASE["A"]), rel_tol=1e-9)        # on the old curve
    s = steady(A=(1 - A_DROP) * BASE["A"])
    assert math.isclose(s["u"], beveridge_u(s["v"], (1 - A_DROP) * BASE["A"]), rel_tol=1e-9)
    # the no-shirking condition: at w = nsc_wage(u) the worker is indifferent between working and shirking, above it
    # works; it falls with u and goes to infinity as u goes to 0
    for u in (0.01, 0.03, 0.0513, 0.1, 0.2):
        EN, ES, U = shirk_values(nsc_wage(u), u)
        assert math.isclose(EN, ES, rel_tol=1e-10) and math.isclose(EN - U, NSC["gamma"] / NSC["d"], rel_tol=1e-10)
        EN, ES, U = shirk_values(nsc_wage(u) + 0.01, u)
        assert EN > ES
    assert np.all(np.diff([nsc_wage(u) for u in np.linspace(0.005, 0.3, 60)]) < 0) and nsc_wage(1e-9) > 1e6
    assert math.isclose(nsc_wage(nsc_u()), NSC["p"]) and math.isclose(nsc_wage(nsc_u(d=NSC_D1), d=NSC_D1), NSC["p"])
    # Blanchard and Summers: with membership fixed a surprise does not last; with membership = employment it does
    assert bs_effect("infinity") == 0 and math.isclose(bs_effect("one"), -0.01)
    assert all(math.isclose(x, -0.01) for x in (bs_path("one")[3:] - bs_path("one", shock=0.0)[3:]))
    # statsmodels' adfuller does not import under pandas 3 (the reason the regression is assembled here)
    assert dist_version("statsmodels") == "0.14.5" and dist_version("pandas").split(".")[0] == "3"
    try:
        from statsmodels.tsa.stattools import adfuller  # noqa: F401
        raise AssertionError("adfuller imports: use it")
    except TypeError as e:
        assert "deprecate_kwarg" in str(e), e
    print("ok the equations as printed; the DMP model's derivation on 2000 draws; Hosios; the Beveridge curve; the "
          "no-shirking condition; Blanchard and Summers's two rules")


def compare_cells(F) -> None:
    """The direction words of the compare boxes are the signs the models compute."""
    word = {True: "上升", False: "下降"}
    b, sp, sa = steady(), steady(p=1 - P_DROP), steady(A=(1 - A_DROP) * BASE["A"])
    v_mid = 0.07
    moved = beveridge_u(v_mid, (1 - A_DROP) * BASE["A"]) > beveridge_u(v_mid, BASE["A"])
    assert moved
    said(f"\\begin{{compare}}{{总需求下降与摩擦加大}}{{生产率降 5\\%}}{{匹配效率降 20\\%}}", 100 * P_DROP, 100 * A_DROP)
    say("\\cmprow{贝弗里奇曲线}{不动，经济沿曲线移动\\cite{pissarides2010}}{外移\\cite{nobel2010adv}}")
    for row, key in (("失业率", "u"), ("空缺率", "v"), ("紧度 $\\theta$", "theta")):
        say(f"\\cmprow{{{row}}}{{{word[sp[key] > b[key]]}（本书的计算）}}{{{word[sa[key] > b[key]]}（本书的计算）}}")
    # the third box: a surprise of 1% in employment
    said(f"\\cmprow{{就业意外降 1\\% 以后，下一期的预期就业}}"
         f"{{{'回到原来的水平' if bs_effect('infinity') == 0 else '仍低'}（本书的计算）}}"
         f"{{仍低 1\\%（本书的计算）}}", 1, -100 * bs_effect("one"))
    said("\\cmprow{失业对自身过去值的系数之和}{小于 1，冲击过后回到自然率（本书的概括）}{等于 1，或者接近 1\\cite{bs1986}}",
         1, F["bs_fn1"][0], F["bs_loose"][0])
    say("\\cmprow{布兰查德与萨默斯模型里的内部人}{成员资格永不改变\\cite{bs1986}}{成员资格总与当期就业一致\\cite{bs1986}}")
    has("bs_infinity", "the initial membership never changes")
    has("bs_one", "membership always coincides with current employment")
    has("f68_limits", "It cannot peg the rate of unemployment for more than very limited periods")
    has("bs_policy", "expansionary macroeconomic policies may well work in reducing unemployment in Europe")
    print("ok the direction words of the compare boxes are the computed signs")


# ---------------------------------------------------------------------------------------------------
# The text, section by section
def guide(F, Y, Q):
    said("解释效率工资（Shapiro \\& Stiglitz 1984）与内部人—外部人理论", F["sl_ref"][2])
    said("用布兰查德与萨默斯（1986）的滞后效应分析欧洲失业", Y["cr_bs1986"])
    assert "\\guidequestion{" + GUIDE in tex_text()


def opening(F, Y, Q):
    has("ons_release", "Release date: 17 May 2022")
    said("2022 年 5 月 17 日，英国国家统计局发布当月的劳动市场公报", F["ons_release"][1], month("ons_release", "May"),
         F["ons_release"][0])
    assert F["ons_date"][0] == F["ons_release"][1]
    has("ons_rate", "January to March 2022", "on the quarter")
    said("统计局说，2022 年 1—3 月的失业率比上一季度降了 0.3 个百分点，到 3.7\\%", F["ons_rate"][0],
         month("ons_rate", "January"), month("ons_rate", "March"), *F["ons_rate"][1:])
    has("ons_first", "For the first time since records began", "fewer unemployed people than job vacancies")
    has("ons_vac", "February to April 2022", "a new record")
    said("2—4 月的空缺升到 1,295,000 个，又创了纪录", month("ons_vac", "February"), month("ons_vac", "April"),
         F["ons_vac"][1])
    # the revised numbers: the release of 17 November 2026
    q, mo = uk()
    has("onsdata_release", '"Release date","17-11-2026"')
    noted("onsdata_release", "the same in MGSC and AP2Y")
    said("按统计局 2026 年 11 月 17 日发布的序列，2022 年 1—3 月失业的人是 129.1 万，2—4 月的空缺是 127.7 万",
         2026, 11, 17, 2022, 1, 3, mo.loc["2022-02", "unemployed"] / 10, 2, 4, mo.loc["2022-03", "vacancies"] / 10)
    assert mo.loc["2022-02", "unemployed"] > mo.loc["2022-03", "vacancies"]
    # 反而: the bulletin said fewer unemployed than vacancies; the revised pair is the other way round
    say("2—4 月的空缺是 127.7 万，失业的人反而略多")
    over = mo[mo["vacancies"] > mo["unemployed"]]
    assert list(over.index) == ["2022-04", "2022-06", "2022-07"], list(over.index)
    gap = (over["vacancies"] - over["unemployed"]).max()
    said("空缺多于失业的人只有 3—5 月、5—7 月与 6—8 月三期，最多高出 2.8 万", 3, 5, 5, 7, 6, 8, gap / 10)
    # the prize of 2010, twelve years before
    assert F["ons_date"][0] - F["pr10_date"][1] == 12
    has("pr10_date", "11 October 2010", "The Sveriges Riksbank Prize in Economic Sciences in Memory of Alfred Nobel")
    said("2010 年 10 月 11 日，科学院把当年的经济学奖授予戴蒙德", F["pr10_date"][1], month("pr10_date", "October"),
         F["pr10_date"][0])
    assert F["loc_diamond"][0] == F["pr10_diamond"][0]
    said("戴蒙德（Peter A. Diamond，1940 年生）", F["loc_diamond"][0])
    assert F["loc_mortensen_b"][0] == F["pr10_mortensen"][0]
    said("莫滕森（Dale T. Mortensen，1939—2014）", F["loc_mortensen_b"][0], F["loc_mortensen_d"][0])
    noted("loc_pissarides", "no dates")
    said("皮萨里德斯（Christopher A. Pissarides，1948 年生）", F["pr10_pissarides"][0])
    has("pr10_award", "for their analysis of markets with search frictions")
    has("pr10_question", "Why are so many people unemployed")
    # Chapter 56's question
    assert Y["nb25_churn"] == 2025 == Y["nb25_ten"]
    said("科学院 2025 年说，增长伴随着更多的进入、退出与劳动市场上的流转", Y["nb25_churn"])
    has("nb25_churn", "more entry, exit, and churning")
    said("在美国，典型的一年里超过 10\\% 的企业进入或退出市场", F["nb25_ten"][0])
    has("reb_rudimentary", "rudimentary description of the labor market", "there is no unemployment")
    # Blanchard and Summers
    noted("loc_blanchard", "Bibliothèque nationale")
    said("布兰查德（Olivier Blanchard，1948 年生）", F["loc_blanchard"][0])
    said("萨默斯（Lawrence H. Summers，1954 年生）1986 年写道", F["loc_summers"][0], Y["cr_bs1986"])
    has("bs_33", "peaked at 3.3 percent over the period 1945-1970", "has risen almost continuously since 1970")
    said("英国的失业率在 1945—1970 年最高只到 3.3\\%。1970 年以来它几乎不停地上升，当时已超过 12\\%", F["bs_33"][1],
         F["bs_33"][2], F["bs_33"][0], F["bs_33"][3], F["bs_12"][0])
    has("bs_premise", "challenges the premise", '"natural"')
    assert paragraph("欧洲的问题更难回答。").endswith("两个问题由此而来：" + GUIDE)


def world(F, Y, Q):
    said("弗里德曼（Milton Friedman，1912—2006）", *F["loc_friedman"])
    has("f68_natural", "the cost of gathering information about job vacancies and labor availabilities",
        "the costs of mobility")
    has("pl_phelps", "microfoundation for the natural rate of unemployment")
    has("pl_tradeoff", "(the Phillips curve)")
    has("pl_volume", "Edmund Phelps et al. (1970)")
    said("皮萨里德斯在诺贝尔奖讲稿里回忆，在菲尔普斯（Edmund S. Phelps，1933—2026）等人 1970 年编的文集里",
         F["gnd_phelps_b"][0], F["gnd_phelps"][0], F["pl_volume"][0])
    has("pl_wagedist", "required a wage distribution", "not consistent with the other assumptions")
    said("戴蒙德 1971 年与 Rothschild 1973 年指出", *F["pl_wagedist"])
    has("nb10_paradox", "the single monopoly price would prevail")
    has("nb10_minute", "even a minute search cost")
    has("pl_match", "looking for a good job match")
    has("pl_blackbox", "black box", "production function")
    has("pl_ilo", "not in a job, looking for one, and available to take one")
    has("nb10_dmp", "Diamond-Mortensen-Pissarides model (or DMP model)")
    said("特别重要的是莫滕森与皮萨里德斯 1994 年的论文与皮萨里德斯 1985 年的论文", F["nb10_key"][0], F["nb10_key85"][0])
    has("nb10_policies", "hiring costs, firing costs, minimum wage laws, taxes, unemployment benefits")
    assert "11 October 2004" in load_snapshot("rbc_facts")[1]["sources"][column("file")["adv_extensive"]]["version"]
    has("adv_extensive", "fluctuation in the number of employed workers", "hours worked per worker")
    said("\\chref{ch:rbc}里科学院 2004 年说", 2004)
    # AMECO: the averages of two periods
    said("法国的失业率 1960—1973 年平均 2.1\\%，1983—1995 年平均 8.9\\%", 1960, 1973, mean("FRA", 1960, 1973), 1983,
         1995, mean("FRA", 1983, 1995))
    said("同样两段，德国从 0.8\\% 升到 7.5\\%，西班牙从 2.6\\% 升到 18.4\\%（本书的计算）",
         *[mean(c, a, b) for c in ("DEU", "ESP") for a, b in ((1960, 1973), (1983, 1995))])
    said("美国只从 4.9\\% 升到 6.7\\%", mean("USA", 1960, 1973), mean("USA", 1983, 1995))
    # “只”: the US rose less than each of the three European countries
    assert all(mean("USA", 1983, 1995) - mean("USA", 1960, 1973) < mean(c, 1983, 1995) - mean(c, 1960, 1973)
               for c in ("FRA", "DEU", "ESP"))
    assert "multiplied by the ratio of the two in 1991" in load_snapshot(AMECO)[1]["notes"]   # checked by FETCH
    said("德国 1991 年以前的数是西德的数乘以 1991 年两者之比", 1991, 1991)
    has("is_europe", "climbed in Europe over the past 25 years", "no trend seems to exist for the US")
    said("Lindbeck 与 Snower 在 2002 年的综述里列出他们的理论要回答的问题，第一个就是：为什么过去 25 年里",
         F["is_title"][1], F["is_europe"][0])


def dmp(F, Y, Q):
    has("ml_house", "our home of 35 years", "condo")
    said("他和妻子决定从住了 35 年的房子搬进公寓", F["ml_house"][1])
    has("ml_frictions", "search and matching frictions")
    said("科学院按皮萨里德斯（1985）写出一个基准模型", F["nb10_pissarides85"][0])
    has("nb10_flows", "Jobs are destroyed at the exogenous rate φ")
    has("nb10_crs", "increasing in both arguments, concave and exhibiting constant returns to scale")
    has("nb10_tighter", "the easier it is for workers to find a job")
    has("nb10_steady", "φ(1 − u)L", "α(θ)uL")
    said("失业率就是科学背景的式 (5)", F["nb10_eq5"][0])
    said("贝弗里奇（William Beveridge，1879—1963）", *F["loc_beveridge"])
    assert F["loc_beveridge"] == F["nb10_beveridge"]
    has("nb10_shift", "outward shift of the Beveridge curve")
    has("nb10_realloc", "job destruction rate", "outward shift")
    has("nb10_along", "movements along the curve", "the productivity of a match",
        "due to technology or aggregate-demand factors")
    has("pl_origin", "keep the Beveridge curve away from the origin")
    has("nb10_cost", "flow cost, k")
    has("nb10_output", "output per worker, which is taken as exogenous")
    has("nb10_free", "V = 0", "as long as it is profitable")
    said("由此得到科学背景的式 (10)", F["nb10_eq10"][0])
    has("nb10_demand", "key demand-side relationship")
    has("nb10_costly", "more costly it is to recruit", "lower wages")
    has("nb10_nash", "Nash solution")
    has("nb10_share", "a fraction β of the total surplus")
    said("整理以后得到科学背景的式 (13)", F["nb10_eq13"][1])
    has("nb10_wageup", "increasing function of unemployment benefits, labor productivity and labor market tightness")
    # the deeper box
    said("科学院给出价值函数，并在脚注 6 与 7 里说明怎样代入", 6, 7)
    noted("nb10_fn6", "footnote 6")
    noted("nb10_fn7", "footnote 7")
    formula("自由进入 $X=0$ 给出 $J=k/\\psi(\\theta)$")
    formula("纳什解 $W-U=\\beta(W-U+J)$ 给出 $W-U=\\beta k/[(1-\\beta)\\psi(\\theta)]$")
    formula("得 $rU=z+\\beta k\\theta/(1-\\beta)$")
    said("工资方程 $w=\\beta p+(1-\\beta)rU$ 是科学背景的式 (12)", 1, F["nb10_eq12"][1])
    has("nb10_equilibrium", "Eqs. (10) and (13) determine w and θ", "v = uθ")
    has("pl_line", "line through the origin with slope the equilibrium")
    has("pl_linelabel", "Job creation")
    noted("nb10_cd", "footnote 11")
    has("nb10_hosios", "Hosios (1990)", "constrained efficient")
    said("按 Hosios（1990）的条件", F["nb10_hosios"][0])
    has("nb10_nohosios", "no reason why the Hosios condition should apply")
    say("于是 $\\alpha(\\theta)=A\\theta^{1-\\lambda}$，$\\psi(\\theta)=A\\theta^{-\\lambda}$")
    # ex:labor-dmp
    b = steady()
    said("取 $p=1$，$z=0.4$，$k=0.5$，$\\beta=\\lambda=0.5$，$A=1.35$，$\\phi=0.10$，$r=0.012$（本书的设定）",
         BASE["p"], BASE["z"], BASE["k"], BASE["beta"], BASE["A"], BASE["phi"], BASE["r"])
    assert BASE["beta"] == BASE["lam"]
    formula("得到只含 $\\theta$ 的方程 $(1-\\beta)(p-z)=k[\\beta\\theta+(r+\\phi)\\theta^{\\lambda}/A]$")
    said("本书用 SciPy 的 brentq 求根，$\\theta=1.03$", b["theta"])
    said("找到工作的比率每季度 1.37，失业率 6.8\\%，空缺率 7.0\\%，工资 0.958", b["alpha"], 100 * b["u"], 100 * b["v"],
         b["w"])
    has("nb10_flows", "Time is continuous")
    assert b["alpha"] > 1                                               # a rate, not a probability
    said("比率按连续时间计，可以大于 1，它的倒数是平均的等待时间", 1)
    said("失业的人平均 $1/\\alpha$，即 0.73 个季度", 1, 1 / b["alpha"])
    assert 2 < 3 / b["alpha"] < 2.5                                     # 约两个多月
    z6, p95, a108, f12 = (steady(**kw) for _, kw in CASES[1:])
    said("失业救济从 0.4 升到 0.6，紧度降到 0.66，失业率升到 8.3\\%", BASE["z"], 0.6, z6["theta"], 100 * z6["u"])
    said("生产率降 5\\%，失业率升到 7.1\\%，空缺率降到 6.7\\%", 100 * P_DROP, 100 * p95["u"], 100 * p95["v"])
    assert math.isclose(1.08, (1 - A_DROP) * BASE["A"])
    said("匹配效率 $A$ 降 20\\%，失业率升到 8.5\\%，空缺率反而升到 8.4\\%", 100 * A_DROP, 100 * a108["u"], 100 * a108["v"])
    assert a108["v"] > b["v"]
    said("岗位消失的比率从 0.10 升到 0.12，失业率升到 8.1\\%", BASE["phi"], 0.12, 100 * f12["u"])
    # the table
    for label, kw in CASES:
        s = steady(**kw)
        row = f"{label} & {s['theta']:.2f} & {100 * s['u']:.2f} & {100 * s['v']:.2f} & {s['w']:.3f} \\\\"
        vals = [v for v in kw.values()] + [s["theta"], 100 * s["u"], 100 * s["v"], s["w"]]
        said(row, *vals)
    said("\\caption{\\exref{ex:labor-dmp}的稳态：一次改一个参数}")
    # fig:lab_dmp
    said("生产率降 5\\% 时岗位创造线变平，经济沿曲线向右下移动；匹配效率降 20\\% 时曲线外移", 100 * P_DROP, 100 * A_DROP)
    said("(b) 英国 2001 年第 2 季到 2025 年第 4 季的失业率与空缺数", 2001, 2, 2025, 4)
    said("粗线是 2008 年第 1 季到 2009 年第 4 季", 2008, 1, 2009, 4)        # the crisis of fig_ch57's thick line
    said("(b) 据英国国家统计局 2026 年 11 月 17 日发布的序列 MGSX 与 AP2Y", 2026, 11, 17)
    # Pissarides's two economies
    has("pl_rotate", "rotates the job creation line clockwise", "the Beveridge curve does not move")
    has("pl_upvac", "unemployment increases and vacancies fall")
    has("pl_similar", "more frictions has more unemployment", "similar level of vacancies")
    sp5, sa20 = steady(p=1 - P_DROP), steady(A=(1 - A_DROP) * BASE["A"])
    assert sp5["u"] > b["u"] and sp5["v"] < b["v"]                      # “结果正是这样”: u up, v down
    said("\\exref{ex:labor-dmp}里生产率降 5\\%，结果正是这样", 100 * P_DROP)
    assert sa20["v"] > b["v"]
    said("例题里匹配效率降 20\\% 时，空缺甚至多了", 100 * A_DROP)
    # Britain
    has("pl_britain", "Richard Jackman, Richard Layard and Pissarides (1989)", "Britain in the 1980s")
    said("Jackman、Layard 与他 1989 年论证，1980 年代英国失业的上升", *F["pl_britain"])
    has("pl_constant", "restrictive monetary and fiscal policies", "constant vacancies")
    has("pl_ltu_buildup", "build-up of long-term unemployment")
    has("pl_ltu", "a year or more")
    has("pl_ltu_serious", "serious consequence of recession", "disenfranchises workers from the labour force",
        "quality of the workforce")
    has("pl_ltu_1980s", "was not falling in the 1980s")
    noted("pl_ltu_1980s", "booming")
    said("1980 年代英国别的部门繁荣时失业率却不降", F["pl_ltu_1980s"][0])
    has("pl_ltu_contain", "negative impact of long-term unemployment")
    has("pl_ltu_shifts", "do not exhibit the big shifts in the Beveridge curve", "long persistence")
    has("pl_typical", "a negative aggregate shock")
    has("pl_ltu_2008", "active policy also played an important role in containing long-term unemployment")
    said("2008 年的衰退里，英国经济在贝弗里奇图上走的", Y["pl_typical"])
    # the ONS's quarters
    said("\\figref{fig:lab_dmp}(b) 用统计局今天的数据画出 2001 年以来的路径", int(q_first()[:4]))
    qq = uk()[0]
    said("2008 年第 1 季，失业率 5.2\\%，空缺 69.8 万；2009 年第 4 季，失业率 7.8\\%，空缺 45.4 万", 2008, 1,
         qq.loc["2008Q1", "rate"], qq.loc["2008Q1", "vacancies"] / 10, 2009, 4, qq.loc["2009Q4", "rate"],
         qq.loc["2009Q4", "vacancies"] / 10)
    assert qq.loc["2009Q4", "rate"] > qq.loc["2008Q1", "rate"] and qq.loc["2009Q4", "vacancies"] < qq.loc["2008Q1",
                                                                                                         "vacancies"]
    assert qq["vacancies"].idxmax() == "2022Q2"
    said("2022 年第 2 季，失业率 3.8\\%，空缺 129.4 万，是这段时间的最高点", 2022, 2, qq.loc["2022Q2", "rate"],
         qq.loc["2022Q2", "vacancies"] / 10)
    assert qq.loc["2025Q4", "rate"] == qq.loc["2007Q4", "rate"]
    said("到 2025 年第 4 季，失业率回到 5.2\\%，空缺 73.9 万，比 2007 年第 4 季同样的失业率下多 5.2 万", 2025, 4,
         qq.loc["2025Q4", "rate"], qq.loc["2025Q4", "vacancies"] / 10, 2007, 4,
         (qq.loc["2025Q4", "vacancies"] - qq.loc["2007Q4", "vacancies"]) / 10)
    has("nb10_usshift", "a marked outward shift has been observed", "not yet well understood")
    said("科学院 2010 年说，这次危机里美国的贝弗里奇曲线明显外移", F["nb10_title"][1])


def q_first() -> str:
    return uk()[0].index[0]


def wages(F, Y, Q):
    assert F["is_underbid"][0] == 3
    has("is_gov", "minimum wage laws", "legislated coverage of union wage agreements")
    has("is_eff", "reduce the average productivity")
    has("is_quit", "raise the quit rate")
    has("is_io", "not be in the insiders' interests to allow the outsiders to underbid")
    has("loc_stiglitz", "Stiglitz, Joseph E. (Joseph Eugene), 1943-")
    noted("loc_stiglitz", "OCLC")
    has("n01_laureates", "Joseph Stiglitz (Columbia University)")
    said("斯蒂格利茨（Joseph E. Stiglitz，1943 年生）2001 年获经济学奖", F["loc_stiglitz"][0], F["n01_title"][1])
    has("sl_claim", "paying high wages induces their workers to work harder")
    said("他与 Shapiro 1984 年要弄清这句话的道理", F["sl_problem"][0])
    has("sl_full", "full employment", "could immediately get another job")
    has("sl_price", "a price for shirking")
    has("sl_device", "in equilibrium there had to be unemployment", "discipline device")
    said("科学院在 2001 年的科学背景里这样概括这个模型", F["n01_title"][1])
    has("n01_def", "exceeds a worker’s reservation wage")
    has("n01_survey", "random surveys")
    has("n01_fired", "caught shirking is fired")
    has("n01_equilibrium", "equilibrium unemployment")
    has("n01_ss", "Shapiro and Stiglitz (1984)", "efficiency wages")
    formula("再用稳态的流量 $\\alpha=\\phi(1-u)/u$")
    # ex:labor-shirk
    said("取 $z=0$，$\\gamma=0.2$，$d=0.5$，$\\phi=0.1$，$r=0.05$，劳动的边际产出 $p=1$（本书的设定）", NSC["z"],
         NSC["gamma"], NSC["d"], NSC["phi"], NSC["r"], NSC["p"])
    ws = [nsc_wage(u) for u in NSC_U]
    said("失业率 10\\% 时所需的工资是 0.62，5\\% 时 1.02，2\\% 时 2.22，1\\% 时 4.22",
         *[x for u, w in zip(NSC_U, ws) for x in (100 * u, w)])
    said("令式~\\eqref{eq:labor-nsc}的工资等于 1，得均衡的失业率 $u=\\phi/[(p-z-\\gamma)d/\\gamma-r]=5.13\\%$",
         NSC["p"], 100 * nsc_u())
    said("企业最多付到 $p=1$", NSC["p"])
    said("抽查得更勤，$d=1$，失业率降到 2.53\\%", NSC_D1, 100 * nsc_u(d=NSC_D1))
    said("失业救济 $z=0.3$，失业率升到 8.33\\%", NSC_Z1, 100 * nsc_u(z=NSC_Z1))
    assert nsc_u(z=NSC_Z1) > nsc_u() > nsc_u(d=NSC_D1)
    # insiders and outsiders
    has("is_insiders", "protected by labor turnover costs")
    has("is_outsiders", "unemployed or working in the informal, competitive sectors")
    has("is_borne", "give incumbent workers market power")
    has("is_rent", '"production-related" costs', '"rent-related" costs')
    has("is_cooperate", "refusing to cooperate with outsiders")
    has("is_related", "are often interrelated")
    assert F["is_related"][0] == 3


def hysteresis(F, Y, Q):
    has("cr_bs1986_annual", "NBER Macroeconomics Annual")
    assert F["cr_bs1986"][2] == 1                                        # 第一卷
    said("布兰查德与萨默斯 1986 年的论文发表在第一卷", Y["cr_bs1986"])
    noted("bs_fn1", "footnote")
    said("严格地说，当前失业依赖于过去的值，系数之和为 1，就是滞后效应", F["bs_fn1"][0])
    said("指系数之和接近 1、不一定等于 1 的情形", F["bs_loose"][0], F["bs_loose"][0])
    has("bs_loose", "close but not necessarily equal to 1")
    said("系数之和等于 1 时，失业受到冲击后不再回到原来的水平；接近 1 时，也要很久才回去", F["bs_fn1"][0],
         F["bs_loose"][0])
    said("对英国 1890—1985 年与美国 1892—1985 年的失业率估一阶自回归，系数分别是 0.93 与 0.90", *F["bs_years"],
         F["bs_ar_uk"][0], F["bs_ar_us"][0])
    has("bs_persistent", "at best a weak tendency to return to its mean")
    has("bs_level", "infrequent changes in the level")
    said("英国 1920—1940 年升上去，二战时降下来，一直低到 1960 年代", *F["bs_level"][:2], F["bs_level"][3])
    has("bs_cause", "little indication as to the cause")
    has("bs_demand", "rapid declines in the rate of inflation")
    has("bs_layard", "1967-70")
    v = F["bs_layard"]
    has("bs_layard", "unemployment rate consistent with steady inflation")      # a rate: the book prints %
    said("与稳定通胀相容的失业率在英国从 1967—1970 年的 2.4\\% 升到 1981—1983 年的 9.2\\%", v[1], 1970, v[0], v[3],
         v[4], v[2])
    said("同期德国从 1.3\\% 升到 6.2\\%，法国从 2.2\\% 升到 6.9\\%", *v[5:9])
    has("bs_replacement", "shows no clear movement over time")
    said("衡量错配的指数也看不出 1960 年代以来结构变化加快", F["bs_mismatch"][0])
    has("bs_propagation", "such enduring effects")
    assert F["bs_three"][0] == 3
    has("bs_promising", "the most promising")
    has("bs_extreme", "all wages are set by bargaining between employed workers")
    has("bs_insiders", "outsiders playing no role in the bargaining process", "maintaining their jobs")
    has("bs_selfsustain", "any level of employment of insiders is self-sustaining")
    has("bs_walk", "akin to a random walk")
    said("企业的劳动需求是式 (2.1)", F["bs_eq21"][0])
    has("bs_logs", "initial membership")
    has("bs_logs2", "in logarithms")
    has("bs_before", "before it knows the realization of e")
    has("bs_linear", "linear in the probability of employment and the wage")
    has("bs_white", "employment will also be white noise")
    has("bs_walk24", "random walk with drift", "unemployment hysteresis")
    # AMECO: the AR(1) and the ADF test
    p = persistence()
    said("本书用 AMECO 的年度失业率重算 1960—2025 年的一阶自回归", Y0, Y1)
    say("即把 $\\Delta u_t$ 对常数、$u_{t-1}$ 与 $\\Delta u_{t-1}$ 回归")
    said("原假设是单位根，即 $u_{t-1}$ 的系数为 0，相当于自回归的系数之和为 1", 0, F["bs_fn1"][0])
    said("美国的系数是 0.75，法国与德国 0.96，西班牙、意大利与瑞典 0.95，日本 0.97",
         *[p.loc[c, "ar"] for c in ("USA", "FRA", "ESP", "JPN")])
    assert round(p.loc["DEU", "ar"], 2) == round(p.loc["FRA", "ar"], 2)          # one number for two countries
    assert round(p.loc["ITA", "ar"], 2) == round(p.loc["SWE", "ar"], 2) == round(p.loc["ESP", "ar"], 2)
    said("英国从 1971 年起才有数，系数 0.93", ameco()["GBR"].first_valid_index(), p.loc["GBR", "ar"])
    said("美国的 $p$ 值小于 0.01，在 1\\% 的水平上拒绝单位根", None, 1)
    assert p.loc["USA", "p"] < 0.01
    five = p.loc[["FRA", "DEU", "ESP", "ITA", "SWE"], "p"]
    assert (p.drop(index="USA")["p"] > 0.05).all()
    said("英国的 $p$ 值是 0.07，法、德、西、意、瑞在 0.20 到 0.22 之间，日本是 0.41，在 5\\% 的水平上都拒绝不了",
         p.loc["GBR", "p"], five.min(), five.max(), p.loc["JPN", "p"], 5)
    said("statsmodels 0.14.5 的 adfuller 在 pandas 3 下导入时出错", 0.14, 5, 3)
    # the power of the test: a stationary AR(1) with the European coefficient, as many years as AMECO's
    assert round(p.loc["ESP", "ar"], 2) == PHI_SIM
    power = adf_power(PHI_SIM, len(ameco()), draws=SIM_DRAWS)
    assert power < 0.1, power                                                       # 不到一成
    said("本书模拟了 2000 条平稳的序列，系数都是 0.95，长度都是 66 年", SIM_DRAWS, PHI_SIM, len(ameco()))
    said("在 5\\% 的水平上，检验拒绝单位根的不到一成", 5)
    has("bs_trigger", "exogenous or be triggered by unemployment itself")
    has("bs_distinguish", "data can easily distinguish")
    a = ameco()
    said("德国的失业率 2005 年是 10.5\\%，2019 年降到 2.9\\%", 2005, a.loc[2005, "DEU"], 2019, a.loc[2019, "DEU"])
    # fig:lab_europe
    said("(a) 美国、法国与德国的失业率，1960—2025 年，德国 1991 年以前是接上的西德数；(b) 1960—2025 年失业率的一阶自回归系数"
         "（英国从 1971 年起）", Y0, Y1, 1991, Y0, Y1, 1971)
    said("据 AMECO 2026 年 11 月版的", 2026, 11)
    assert "24 November 2026" in load_snapshot(AMECO)[1]["documents"]["ameco_50"]["version"]
    # the third compare box
    said("{等于 1，或者接近 1\\cite{bs1986}}", 1, 1)
    has("pi_persistence", "size and persistence", "not their existence nor their permanence")
    said("布兰查德 2017 年说，问题在于货币政策对潜在产出的效应有多大、多持久", F["pi_title"][2])


def institutions(F, Y, Q):
    has("f68_immutable", "I do not mean to suggest that it is immutable and unchangeable")
    has("f68_manmade", "man-made and policy-made")
    has("f68_minimum", "legal minimum wage rates", "Davis-Bacon Acts", "the strength of labor unions")
    has("f68_fn3", "need not correspondto equality betweenthe numberunemployedand the numberof job vacancies")
    said("弗里德曼 1968 年说", 1968)
    assert Y["f68_immutable"] == 1968
    has("nb10_ubraise", "decline in job creation, higher unemployment and higher real wages")
    has("pr10_benefits", "more generous unemployment benefits give rise to higher unemployment and longer search times")
    b, z6 = steady(), steady(z=0.6)
    said("\\tabref{tab:labor-dmp}里，$z$ 从 0.4 升到 0.6，失业率从 6.8\\% 升到 8.3\\%", BASE["z"], 0.6, 100 * b["u"],
         100 * z6["u"])
    has("nb10_duration", "tend to increase the duration of unemployment")
    has("nb10_exhaust", "Mortensen (1977)", "approaches benefit exhaustion")
    said("莫滕森 1977 年预言", F["nb10_exhaust"][0])
    has("nb10_corroborated", "very large number of studies from many countries")
    has("nb10_severance", "do not alter the total surplus")
    has("nb10_redtape", "lead to lower job creation")
    has("pl_south", "much stricter employment protection legislation")
    has("pl_eplsmall", "small and can go either way")
    has("pl_flows", "longer durations of both unemployment and employment", "lower average labour productivity")
    has("pl_primary", "male workers over 25 years old", "women and youths")
    said("通常是 25 岁以上的男性", F["pl_primary"][0])
    has("nb10_oecd", "policies and institutions matter for long-run unemployment outcomes")
    has("nb10_epl", "little effect on aggregate unemployment", "youth unemployment and the average duration")
    has("pl_passive", "generously compensated without preconditions")
    has("pl_active", "more intensive job search")
    has("pl_sweden", "Sweden")
    has("pl_switch", "switched from passive to active policies")
    said("他说，1980 年代劳动市场表现很差以后，多数国家在 1990 年代从消极政策转向积极政策", F["pl_switch90"][1],
         F["pl_switch90"][0])
    # the pitfall
    has("nb10_diamond81", "Diamond (1981)", "even though all agents are risk neutral")
    said("戴蒙德 1981 年证明", F["nb10_diamond81"][0])
    has("nb10_selective", "more selective in their job acceptance decisions")
    # Spain
    has("bdj_1984", "pioneer", "atypical employment contracts")
    said("Bentolila、Dolado 与 Jimeno 2012 年说，从 1984 年起，西班牙在失业率接近 20\\% 时", F["bdj_journal"][0],
         *F["bdj_1984"])
    has("bdj_insiders", "open-ended or permanent labor contracts")
    has("bdj_outsiders", "bear the brunt of employment adjustments")
    said("按他们给的数，1980 年欧洲雇员中临时合同的比例约 7.5\\%，写作时约 14\\%，葡萄牙 23\\%，西班牙 25\\%",
         *F["bdj_temp"])
    has("bdj_highest", "among the highest in the OECD", "staggering swings")
    s = F["bdj_swings"]
    said("1978 年约 5\\%，1985 年超过 17\\%，1990 年回落到约 13\\%，1994 年又升到 20\\%", s[1], s[0], s[3], s[2], s[5],
         s[4], s[7], s[6])
    said("1995—2006 年的长期扩张中，2007 年降到 8\\%，写作时已接近 25\\%", *[F["bdj_2007"][i] for i in (0, 1, 3, 2, 4)])
    has("bdj_volatile", "highly volatile")
    said("Bentolila 与 Jimeno 2006 年的解释", F["bdj_bj2006a"][0])
    has("bdj_bj2006", "employment protection legislation (EPL), unemployment benefits, and collective bargaining")
    # the case box
    said("西班牙与德国 · 2008—2009 · 同样的衰退，不同的失业", 2008, 2009)
    has("bdj_table", "2008Q1-2009Q4", "US Germany Spain")
    said("分解 2008 年第 1 季到 2009 年第 4 季失业率的变化", 2008, 1, 2009, 4)
    has("bdj_identity", "minus the growth rate of output")
    us, de, es = (np.array([F[r][i] for r in BDJ]) for i in range(3))
    for c in (us, de, es):                                               # the identity holds in the table
        assert abs(c[0] - (-c[1] + c[2] + c[3] + c[4])) < 0.051, c
    has("bdj_t_lf", "Log-points")
    said("按他们的表 1，以对数点计，西班牙的产出降了 5.0，德国降了 5.4", 1, es[1], de[1])
    said("西班牙的失业率却升了 11.2 个百分点，德国降了 0.4 个百分点", es[0], de[0])
    assert es[0] > 0 > de[0] and es[2] > 0 > de[2] and es[3] > 0 > de[3]
    said("西班牙的每小时生产率升了 2.7，每人工时升了 1.8", es[2], es[3])
    said("德国的生产率降了 3.0，每人工时降了 2.6", de[2], de[3])
    has("bdj_institutions", "institutional framework of the Spanish labor market")
    tp = temp()
    for g in ("ES", "DE"):
        assert tp.loc[(g, 2008), "flag"] == ""
    said("2008 年 15—64 岁雇员中临时合同的比例，西班牙 29.2\\%，德国 14.8\\%", 2008, 15, 64, tp.loc[("ES", 2008), "share"],
         tp.loc[("DE", 2008), "share"])
    said("15—64 岁雇员中临时合同的比例，1995—2025 年（欧盟统计局 lfsa\\_etpgan，标出序列中断与定义不同的年份）", 15, 64, 1995,
         2025)
    said("(b) 失业率，1995—2025 年（AMECO 的 ZUTN），灰底是 2008—2009 年", 1995, 2025, 2008, 2009)
    # the decree of 2021
    has("boe_title", "Real Decreto-ley 32/2021, de 28 de diciembre", "núm. 313, de 30/12/2021")
    said("2021 年 12 月 28 日，西班牙政府颁布第 32/2021 号皇家法令", F["boe_title"][1], 12, F["boe_title"][2],
         F["boe_title"][0], F["boe_title"][1])
    has("boe_tasa", "tasa de temporalidad inasumible")
    has("boe_art15", "se presume concertado por tiempo indefinido")
    said("修改后的《劳动者章程》第 15 条", F["boe_art15"][0])
    has("boe_causes", "circunstancias de la producción o por sustitución de persona trabajadora")
    has("boe_six", "no podrá ser superior a seis meses")
    has("boe_year", "convenio colectivo de ámbito sectorial", "hasta un año")
    assert tp.loc[("ES", 2021), "flag"] == "bd" and all(tp.loc[("ES", y), "flag"] == "d" for y in range(2022, 2026))
    said("西班牙的临时合同比例从 2021 年的 25.4\\% 降到 2025 年的 15.4\\%", 2021, tp.loc[("ES", 2021), "share"], 2025,
         tp.loc[("ES", 2025), "share"])
    said("2021 年起的数带有定义不同的标记", 2021)


def debate(F, Y, Q):
    said("皮萨里德斯把 1980 年代英国的失业上升归于摩擦加大，并说这可能与更慷慨的收入支持有关", F["pl_britain"][1])
    has("pl_reasons", "more generous income support for the unemployed")
    has("bdj_dual", "makes real reform much harder")
    has("bs_conclusive", "not necessarily conclusive evidence against a role for unemployment benefits")
    has("bs_eligibility", "changes in eligibility rules rather than benefit levels")
    has("bs_rearmament", "rearmament", "Unemployment recovered to pre-Depression levels")
    has("bs_shocks", "may be more the result of a long sequence of adverse shocks", "structural problems")
    said("布兰查德 2017 年看 22 个发达经济体 50 年里的 122 次衰退，其中 22 次与有意的反通胀相联", F["pi_title"][2],
         *F["pi_22"], F["pi_122"][0], F["pi_dis"][0])
    said("高出的幅度在 1 到 3 个百分点之间", *F["pi_13"])
    has("pi_infl", "post-recession intervals ranges from -0.40 to 0.12 percent")
    noted("pi_infl", "percentage points")
    said("衰退以后通胀率每年平均的变化在 $-0.40$ 到 0.12 个百分点之间", *F["pi_infl"])
    has("pi_natural", "small numbers", "mostly as a change in the natural rate")
    has("bs_unions", "bad times as well as unions")
    has("bs_relative", "not sufficiently powerful")
    said("布兰查德 2017 年也说，22 次衰退里只有 15 到 19 次之后失业上升，多数衰退又集中在 1980 年代初", F["pi_title"][2],
         F["pi_15"][1], F["pi_15"][0], F["pi_19"][0], F["pi_common"][0])
    # the second debate
    said("科学院说，继 Shimer（2005）之后，一批研究者发现", F["nb10_shimer"][0])
    has("nb10_shimer", "a stream of recent papers")
    formula("工资里有 $(1-\\beta)z$ 一项不随生产率变动")
    has("pl_shimer", "not enough to explain all the amplification")
    b, d = steady(), steady(p=1 - SHIMER_DP)
    said("生产率降 1\\%，紧度只降 1.8\\%，失业率从 6.80\\% 升到 6.86\\%", 100 * SHIMER_DP,
         100 * (1 - d["theta"] / b["theta"]), 100 * b["u"], 100 * d["u"])
    has("pl_hall", "Robert Hall (2005)")
    said("霍尔（Robert E. Hall，1943 年生）2005 年认为", F["loc_hall"][0], F["pl_hall"][0])
    has("pl_hallshow", "all the amplification of shocks")
    said("皮萨里德斯 2009 年梳理经验文献", F["nb10_p2009"][0])
    has("nb10_p2009", "wages in new matches are highly flexible")
    has("pl_hm", "profit share from the match is very small")
    said("他举的是 Hagedorn 与 Manovskii（2008）和他自己 2009 年的文章", *F["pl_hm2"])
    has("nb10_leisure", "value assigned to leisure (or home production) during unemployment")
    k_hi = k_for(b["theta"], z=Z_HIGH)
    assert math.isclose(theta_eq(z=Z_HIGH, k=k_hi), b["theta"], rel_tol=1e-10)
    h0, h1 = steady(z=Z_HIGH, k=k_hi), steady(z=Z_HIGH, k=k_hi, p=1 - SHIMER_DP)
    said("把 $z$ 提到 0.95，再调整 $k$ 让紧度不变，生产率降 1\\% 时紧度降 21.4\\%，失业率升到 7.60\\%", Z_HIGH,
         100 * SHIMER_DP, 100 * (1 - h1["theta"] / h0["theta"]), 100 * h1["u"])
    said("可失业时的价值占产出的 95\\%", 100 * Z_HIGH / BASE["p"])
    has("nb10_workhorse", "remains the main workhorse")


def sources_box(F, Y, Q):
    said("Shapiro 与 Stiglitz（1984）的原文在 JSTOR 上", F["sl_ref"][2])
    said("他们的机制按斯蒂格利茨的讲稿与科学院 2001 年的科学背景转述", F["n01_title"][1])
    said("2001 年的科学背景没有文字层", F["n01_title"][1])
    said("Shimer（2005）、霍尔（2005）与 Hagedorn、Manovskii（2008）的正文没有读到", F["nb10_shimer"][0], F["pl_hall"][0],
         F["pl_hm2"][0])
    said("英国的数据是统计局 2026 年 11 月 17 日的版本，与 2022 年公报的数不同", 2026, 11, 17, F["ons_date"][0])
    assert F["ons_rate"][2] != mo_value("2022-02", "rate") and F["ons_vac"][1] != 1000 * mo_value("2022-03", "vacancies")
    notes = meta()["notes"]
    assert "Not obtained: Shapiro and Stiglitz (1984), on JSTOR" in notes
    assert "the OECD's data interface and the US Bureau of Labor Statistics refuse automated reading" in notes


def mo_value(period: str, col: str) -> float:
    return uk()[1].loc[period, col]


def legacy(F, Y, Q):
    has("nb10_bd", "Blanchard and Diamond (1990)", "stable matching process")
    has("nb10_pp", "Petrongolo and Pissarides (2001)", "constant returns")
    said("布兰查德与戴蒙德（1990）在美国数据里找到稳定的匹配过程，Petrongolo 与皮萨里德斯（2001）综述经验文献",
         F["nb10_bd"][0], F["nb10_pp"][0])
    said("2021—2023 年各国的通胀里劳动市场贡献了多少", 2021, 2023)
    assert "\\chapter{2021—2023 年通胀}" in chapter("ch74_inflation21")
    has("pi_1980s", "appeared to increase following every recession")
    said("布兰查德 2017 年说，1980 年代欧洲的自然率似乎每次衰退以后都上升", F["pi_title"][2], F["pi_1980s"][0])
    has("pi_disappeared", "research on hysteresis largely disappeared")
    has("pi_summers", "Summers (2014)", "confirmed the doctrine of hysteresis")
    said("他引萨默斯 2014 年的话说", F["pi_summers"][0])
    has("pi_abstract", "suggestive but not conclusive", "null hypothesis")
    has("pl_wages", "Sir John Hicks did in 1932")
    said("像希克斯（John Hicks，1904—1989）1932 年那样", *F["loc_hicks"], F["pl_wages"][0])
    has("pl_institutions", "role of institutions")
    has("pl_finance", "integrate the financial sector with the labour market")
    a = ameco()
    assert a.loc[2025, "ESP"] > 2 * a.loc[2025, "DEU"]
    said("失业率 2025 年却仍有 10.5\\%，是德国的两倍多", 2025, a.loc[2025, "ESP"])
    assert tp_last("ES") < tp_peak("ES")


def tp_last(g: str) -> float:
    return temp().loc[(g, 2025), "share"]


def tp_peak(g: str) -> float:
    return temp().loc[g, "share"].max()


def takeaways(F, Y, Q):
    say("贝弗里奇曲线 $u=\\phi/[\\phi+\\alpha(\\theta)]$ 把流入与流出失业的流量连在一起")
    p = persistence()
    europe = [c for c in COUNTRIES if c not in ("USA", "JPN")]
    assert len(europe) == 6 and (p.loc[europe, "p"] > 0.05).all() and p.loc["USA", "p"] < 0.05   # 六个
    said("1960—2025 年，本书检验的六个欧洲国家在 5\\% 的水平上都拒绝不了单位根，美国拒绝了", Y0, Y1, 5)


def selfcheck(F, Y, Q):
    b = steady()
    said("$\\phi=0.10$、$\\alpha=1.37$ 时失业率是多少？$\\alpha$ 降到 1.08 呢？", BASE["phi"], b["alpha"], 1.08)
    said("$0.10/(0.10+1.37)=6.8\\%$；$\\alpha=1.08$ 时 $0.10/1.18=8.5\\%$", 0.10, 0.10, 1.37,
         100 * 0.10 / (0.10 + 1.37), 1.08, 0.10, 0.10 + 1.08, 100 * 0.10 / 1.18)
    said("$d$ 从 0.5 升到 1，失业率从 5.13\\% 降到 2.53\\%", NSC["d"], NSC_D1, 100 * nsc_u(), 100 * nsc_u(d=NSC_D1))
    say("名单每期更新时，$n_0$ 等于上一期的就业，冲击永久留下，就业近似随机游走")


def ending(F, Y, Q):
    mo = uk()[1]
    assert abs(mo.loc["2022-04", "vacancies"] / mo.loc["2022-04", "unemployed"] - 1) < 0.03
    said("2022 年春天英国的失业人数与空缺数几乎一样多", 2022)
    has("f68_fn3", "need not correspondto equality")
    a = ameco()
    assert a.loc[1990:Y1, "JPN"].idxmax() == 2002
    said("日本的失业率 1990 年是 2.1\\%，泡沫破裂以后 2002 年最高也只到 5.4\\%", 1990, a.loc[1990, "JPN"], 2002,
         a.loc[2002, "JPN"])
    assert a.loc[1990:Y1, "JPN"].max() < 10                                # 失业没有升到两位数
    assert "\\guidequestion{" + NEXT in (ROOT / "zh" / "ch58_japanbubble.tex").read_text(encoding="utf-8")


def figures_data() -> None:
    """What the figures and their captions assert of their data."""
    b, sp, sa = steady(), steady(p=1 - P_DROP), steady(A=(1 - A_DROP) * BASE["A"])
    assert sp["theta"] < b["theta"]                                    # the job-creation line is flatter
    assert sp["u"] > b["u"] and sp["v"] < b["v"]                         # down and to the right
    q, _ = uk()
    assert q[["rate", "vacancies"]].notna().all().all()
    p = persistence()
    assert (p["ar"] > 0.7).all() and (p["ar"] < 1).all()
    tp = temp()
    for g in ("ES", "DE"):
        assert len(tp.loc[g]) == 31 and tp.loc[g, "share"].notna().all()
    print(f"ok the data of the figures: {len(q)} quarters of the ONS, {len(ameco())} years of AMECO, "
          f"{len(tp.loc['ES'])} years of Eurostat")


# ---------------------------------------------------------------------------------------------------
# 5. The book
# the life dates other chapters give (checked there against their records): words, chapter
OTHER_LIVES = [("Milton Friedman，1912—2006", "ch44_naturalrate"), ("Edmund S. Phelps，1933—2026", "ch44_naturalrate"),
               ("Robert E. Hall，1943 年生", "ch39_consumption"), ("John Hicks，1904—1989", "ch33_islm")]
# what other chapters tell: (words of this chapter, chapter where it is told, words there)
EVENTS = [("\\chref{ch:naturalrate}的自然率，是由劳动市场与商品市场的实际结构决定的失业率", "ch44_naturalrate",
           "方程组里要放进劳动市场与商品市场的实际结构"),
          ("有收集空缺岗位与可用劳动的信息的成本，也有流动的成本", "ch44_naturalrate", "打听空缺与人手的成本、流动的成本"),
          ("\\chref{ch:endogenous}的结尾留下的也是这个问题", "ch56_endogenous", PREV),
          ("\\chref{ch:rbc}的模型没有这段路", "ch53_rbc", "没有失业\\cite{rebelo2005}"),
          ("\\chref{ch:rbc}里科学院 2004 年说，数据里的波动主要来自就业人数的变化，那一章的简单模型只看每个工人的工时",
           "ch53_rbc", "差距主要来自数据里就业人数的变动；简单的模型只有每个工人工作几小时这一个边际"),
          ("弗里德曼 1968 年说，“自然”不是说它不可改变", "ch44_naturalrate", "“自然”并不是说它一成不变"),
          ("他还在脚注里说，自然率不一定对应失业人数与空缺数相等的那一点", "ch44_naturalrate",
           "他在脚注里说，它不一定是失业人数等于空缺岗位数的那一点"),
          ("2021—2023 年各国的通胀里劳动市场贡献了多少，是\\chref{ch:inflation21}的题目", "ch74_inflation21",
           "劳动市场对通胀的贡献"),
          ("萨默斯的长期停滞论是\\chref{ch:stagnation}的题目", "ch70_stagnation", "萨默斯 2014 年的长期停滞论"),
          (NEXT, "ch58_japanbubble", "\\guidequestion{" + NEXT)]
# the chapters this one names, and where their labels are
LATER = {"ch:naturalrate": "ch44_naturalrate", "ch:endogenous": "ch56_endogenous", "ch:rbc": "ch53_rbc",
         "ch:inflation21": "ch74_inflation21", "ch:stagnation": "ch70_stagnation"}
# the chapters that point here
POINTERS = ("ch11_medieval", "ch44_naturalrate", "ch53_rbc")
# the persons of this chapter: their first mention gives the dates of the records
PERSONS = (("戴蒙德", "戴蒙德（Peter A. Diamond，1940 年生）"), ("莫滕森", "莫滕森（Dale T. Mortensen，1939—2014）"),
           ("皮萨里德斯", "皮萨里德斯（Christopher A. Pissarides，1948 年生）"),
           ("布兰查德", "布兰查德（Olivier Blanchard，1948 年生）"), ("萨默斯", "萨默斯（Lawrence H. Summers，1954 年生）"),
           ("弗里德曼", "弗里德曼（Milton Friedman，1912—2006）"), ("贝弗里奇(?!曲线|图)", "贝弗里奇（William Beveridge，1879—1963）"),
           ("斯蒂格利茨", "斯蒂格利茨（Joseph E. Stiglitz，1943 年生）"),
           ("菲尔普斯", "菲尔普斯（Edmund S. Phelps，1933—2026）"), ("霍尔", "霍尔（Robert E. Hall，1943 年生）"),
           ("希克斯", "希克斯（John Hicks，1904—1989）"))


def book(F, Q):
    """Life dates and what other chapters tell."""
    t = tex_text()
    for words, ch in OTHER_LIVES:
        assert words in t and words in chapter(ch), (words, ch)
    for here, ch, there_ in EVENTS:
        assert here in t, here
        assert there_ in chapter(ch) or there_ in (ROOT / "zh" / f"{ch}.tex").read_text(encoding="utf-8"), (ch, there_)
    for here, *_ in EVENTS[:2] + EVENTS[5:7]:
        COVERED.append(here) if not AMOUNT.search(mask(here)) else None
    assert chapter("ch56_endogenous").rstrip().endswith(PREV)                     # Chapter 56 ends with this question
    named = set(re.findall(r"\\chref\{(ch:[^}]+)\}", t)) | set(re.findall(r"\\nameref\{(ch:[^}]+)\}", t))
    assert named == set(LATER), sorted(named ^ set(LATER))
    for label, ch in LATER.items():
        assert f"\\label{{{label}}}" in (ROOT / "zh" / f"{ch}.tex").read_text(encoding="utf-8"), (label, ch)
    for ch in POINTERS:
        assert re.search(r"\\(?:chref|ref|nameref)\{ch:labor\}", chapter(ch)), ch
    # the people of this chapter: each named once with the dates of the records, before any other mention
    body = t[t.index("\\end{chapterguide}"):]
    for name, words in PERSONS:
        assert body.count(words) == 1, name
        first = re.search(name, body)
        assert first.start() == body.index(words), name
    print(f"ok {len(OTHER_LIVES)} persons of other chapters, {len(EVENTS)} statements of other chapters, "
          f"{len(LATER)} other chapters named, {len(POINTERS)} chapters point here, {len(PERSONS)} persons first named "
          f"with their dates")


# the bibliography item of each document of the snapshots
ITEM_OF = {"nb10_57": "nobel2010adv", "nb10img_57": "nobel2010adv", "pr10_57": "nobel2010",
           "pisslec_57": "pissarides2010", "mortlec_57": "mortensen2010", "nb01_57": "nobel2001adv",
           "stiglec_57": "stiglitz2001", "iza534_57": "lindbeck2002", "bs1986_57": "bs1986", "bs1986img_57": "bs1986",
           "cr_bs1986_57": "bs1986", "bdj2012_57": "bdj2012", "cr_bdj2012_57": "bdj2012",
           "piie1714_57": "blanchard2017", "onsmay22_57": "ons2022", "onsmgsx_57": "onsdata", "onsmgsc_57": "onsdata",
           "onsap2y_57": "onsdata", "onsterms_57": "onsdata", "estat_57": "eurostat57", "estatcopy_57": "eurostat57",
           "boe2021_57": "boe2021", "ameco_50": "ameco50", "loc_diamond57": "loc57", "loc_mortensen57": "loc57",
           "loc_pissarides57": "loc57", "loc_beveridge57": "loc57", "loc_blanchard57": "loc57",
           "loc_summers57": "loc57", "loc_stiglitz57": "loc57"}
OWN = {"nobel2010adv", "nobel2010", "pissarides2010", "mortensen2010", "nobel2001adv", "stiglitz2001", "ss1984",
       "lindbeck2002", "bs1986", "blanchard2017", "bdj2012", "ons2022", "onsdata", "eurostat57", "boe2021", "loc57"}
# the works of other chapters' blocks this chapter cites
OTHERS = {"ameco50", "friedman1968", "loc44", "rebelo2005", "nobel2004adv", "nobel2025adv", "statsmodels", "scipy",
          "gnd44", "loc39", "loc33"}
# the documents whose pages a bibliography item lists, with their twins
PAGED = {"nobel2010adv": ("nb10_57", "nb10img_57"), "pissarides2010": ("pisslec_57",),
         "mortensen2010": ("mortlec_57",), "nobel2001adv": ("nb01_57",), "stiglitz2001": ("stiglec_57",),
         "lindbeck2002": ("iza534_57",), "bs1986": ("bs1986_57", "bs1986img_57"), "blanchard2017": ("piie1714_57",)}
# the data snapshots, their licence rows and their bibliography items
DATA = {UK: ("row ons_ogl of labor_facts", "onsdata"), AMECO: ("row am_license of budget_facts", "ameco50"),
        TEMP: ("row estat_reuse of labor_facts", "eurostat57")}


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
    """The bibliography block of Chapter 57, its items and all items of the bibliography."""
    bib = (ROOT / "references_zh.tex").read_text(encoding="utf-8")
    start = bib.index("% ---- 第 57 章")
    following = re.search(r"^% ---- 第 \d+ 章", bib[start + 1:], re.MULTILINE)
    end = start + 1 + following.start() if following else bib.index("\\end{thebibliography}")
    text = bib[start:end]
    assert bib.index("% ---- 第 56 章") < start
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
    for words in ("no figure, chart or table of any source is reproduced", "nothing is reprinted",
                  "bibliographic metadata", "row nbc_quote of credibility_facts", "row bdj_license", "row ons_ogl",
                  "row estat_reuse", "No row quotes an e-mail address"):
        assert words in lic, words
    assert "@" not in str(m)
    has("nbc_quote", "quote and re-publish excerpts", "scientific background")
    has("bdj_license", "Creative Commons Attribution License")
    has("ons_ogl", "Open Government Licence")
    has("estat_reuse", "provided the source is acknowledged")
    has("am_license", "CC BY 4.0")
    text, items, allitems = block()
    assert FETCH in text
    for n in ("labor\\_facts", "labor\\_uk", "labor\\_ameco", "labor\\_temp"):
        assert n in text, n
    assert f"共 {len(items)} 条" in text
    assert set(items) == OWN, sorted(set(items) ^ OWN)
    # every document is named by its URL and SHA-256
    docs = dict(m["sources"])
    for name, (row, item) in DATA.items():
        mm = load_snapshot(name)[1]
        assert row in mm["license"] and "@" not in str(mm), name
        for key, s in mm["documents"].items():
            assert ITEM_OF[key] == item, key
            docs[key] = s
    for key, s in docs.items():
        body = allitems[ITEM_OF[key]]
        assert unescape(s["url"]) in unescape(body), key
        assert s["sha256"] in body, key
    assert {ITEM_OF[k] for k in docs} == (OWN - {"ss1984"}) | {"ameco50"}
    # the pages of each work, as the snapshot's rows have them
    for item, srcs in PAGED.items():
        off = OFFSETS[srcs[0]]
        tail = f" {'+' if off > 0 else '−'} {abs(off)}" if off else ""
        want = f"第 {printed(*srcs)} 页（PDF 第 {pdf(*srcs)} 页；印刷页码 = PDF 页码{tail}）"
        assert want in items[item], (item, want)
    assert f"第 {pdf(OF29)} 页（共 29 页，PDF 第 {pdf(OF29)} 页）" in items["bdj2012"]
    for item in ("nobel2010adv", "nobel2001adv", "lindbeck2002"):                 # their title pages are cited too
        assert "封面与第 " in items[item], item
    # the published data, from the Crossref records and the rows
    c = F["cr_bs1986"]
    assert f"1986, {c[2]:.0f}: {c[0]:.0f}--{c[1]:.0f}" in items["bs1986"] and "Hysteresis and the European Unemployment Problem" in items["bs1986"]
    assert Q["cr_bdj2012"] in unescape(items["bdj2012"])
    j = F["bdj_journal"]
    assert f"{j[0]:.0f}, {j[1]:.0f}: {j[2]:.0f}" in items["bdj2012"]
    r_ = F["sl_ref"]
    assert f"{r_[0]:.0f}({r_[1]:.0f}): {r_[3]:.0f}--{r_[4]:.0f}, June {r_[2]:.0f}" in items["ss1984"]
    has("sl_ref", "Equilibrium Unemployment as a Worker Discipline Device")
    assert "Equilibrium Unemployment as a Worker Discipline Device" in items["ss1984"]
    for key in [k for k in m["sources"] if k.startswith("loc_")]:
        n = re.search(r"(n[b]?\d+)\.madsrdf", m["sources"][key]["url"]).group(1)
        assert n in items["loc57"], key
    for words in ("Diamond, Peter A., 1940-", "1939-02-02", "2014-01-09", "Beveridge, William Henry Beveridge, Baron, "
                  "1879-1963", "Blanchard, Olivier (1948-)", "1954-11-30", "Stiglitz, Joseph E. (Joseph Eugene), 1943-"):
        assert words in unescape(items["loc57"]), words
    for key, words in (("pisslec_57", "Equilibrium in the Labour Market with Search Frictions"),
                       ("mortlec_57", "Markets with Search Friction and the DMP Model"),
                       ("stiglec_57", "Information and the Change in the Paradigm in Economics"),
                       ("iza534_57", "The Insider-Outsider Theory: A Survey"),
                       ("piie1714_57", "Should We Reject the Natural Rate Hypothesis?"),
                       ("nb10_57", "Markets with Search Frictions"), ("nb01_57", "Markets with Asymmetric Information")):
        assert words in version(key) and words in items[ITEM_OF[key]], key
    for key, pages in (("pisslec_57", "第 396—411 页"), ("mortlec_57", "第 359—380 页"), ("stiglec_57", "第 472—540 页")):
        assert pages.replace("第 ", "pp. ").replace(" 页", "").replace("—", "-") in version(key) and pages in items[
            ITEM_OF[key]], key
    has("boe_title", "Real Decreto-ley 32/2021, de 28 de diciembre, de medidas urgentes para la reforma laboral")
    assert "Real Decreto-ley 32/2021, de 28 de diciembre, de medidas urgentes para la reforma laboral" in items["boe2021"]
    assert "nobel1995" in allitems
    # the other chapters' items say what this chapter uses
    for item, words in (("ameco50", ("第 57 章另用", "ZUTN", "labor\\_ameco.csv")),
                        ("friedman1968", ("第 57 章用第 5、8、9 页",)), ("loc44", ("第 57 章另用弗里德曼与菲尔普斯的记录",)),
                        ("gnd44", ("第 57 章另用菲尔普斯的记录",)), ("loc39", ("第 57 章另用霍尔的记录",)),
                        ("loc33", ("第 57 章另用希克斯的记录",)),
                        ("rebelo2005", ("第 57 章另用第 18 页",)), ("nobel2004adv", ("第 57 章另用 PDF 第 23 页",)),
                        ("nobel2025adv", ("第 57 章另用第 20、31 页",)),
                        ("statsmodels", ("第 57 章另用", "OLS", "mackinnonp", "adfuller")),
                        ("scipy", ("第 57 章另用", "brentq"))):
        for w in words:
            assert w in allitems[item], (item, w)
    assert "SciPy 1.18.1" in allitems["scipy"] and dist_version("scipy") == "1.18.1"
    assert "0.14.5" in allitems["statsmodels"]
    cited = {k.strip() for c in re.findall(r"\\cite\{([^}]+)\}", tex_text()) for k in c.split(",")}
    assert cited <= set(allitems), sorted(cited - set(allitems))
    own = set(items)
    others = cited - own
    assert others == OTHERS, sorted(others ^ OTHERS)
    assert own - {"ss1984"} <= cited and "ss1984" in cited, sorted(own - cited)
    print(f"ok {len(cited)} works cited, {len(items)} in the bibliography block of Chapter 57")


MARKERS = {"本书的解读": 11, "本书的计算": 30, "本书的推导": 7, "本书的概括": 6, "本书的设定": 3, "本书的核对": 10,
           "本书的对照": 2}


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
    for bad in ("报告说", "演讲说", "演说说", "论文说", "书里说", "表说", "网页说", "备忘录说", "新闻稿也说", "新闻稿说",
                "记录说", "讲话说", "摘要说", "讲稿说", "综述说", "背景说", "文档说", "工作簿说", "脚注说", "手册说",
                "声明说", "信说", "评述说", "幻灯片说", "公报说", "序言说", "法令说", "文集把", "图把", "背景把", "背景给出"):
        assert bad not in main_, bad
    # at most one source frame (按……的说法、转述……) in a sentence
    frame = re.compile(r"按[^，。；“”]{0,40}?的(?:说法|转述|解释|估计|叙述|描述|判断|概括|统计|数|记录|计算|整理|表|指数|数据库|定义|分类|综述|数据|区分)")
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
    assert t.count("\\begin{keyeq}") == 5 and t.count("\\begin{equation}") == 0 and t.count("\\begin{align}") == 0
    assert t.count("\\begin{example}") == 2 and t.count("\\fig{") == 3 and t.count("\\begin{table}") == 1
    # the symbols of Appendix B: no stars (the star is r*'s)
    assert not re.findall(r"\^\{?\*", t)
    # the case box is outside the United States and the United Kingdom
    assert "西班牙与德国" in t[t.index("\\begin{case}"):t.index("\\end{case}")]
    print("ok " + "，".join(f"{w} {main_.count(w)}" for w in MARKERS))


def main() -> None:
    df = _rows()
    F, Y, Q = facts(), years(), quotes()
    check_readings(_own())
    check_text(df)
    for part in (guide, opening, world, dmp, wages, hysteresis, institutions, debate, sources_box, legacy, takeaways,
                 selfcheck, ending):
        part(F, Y, Q)
    models()
    compare_cells(F)
    arithmetic()
    figures_data()
    book(F, Q)
    witnesses(F, Q)
    counts()
    coverage()
    anchors(str(TEX), set(df["id"]), script=Path(__file__))


if __name__ == "__main__":
    main()
