"""Chapter 55 (新共识：三方程模型、泰勒规则与通胀目标制): every number and every quotation in zh/ch55_consensus.tex.

    python3 checks/check_ch55.py

Inputs:
  consensus_facts               quotations of the chapter's sources with their page: Taylor (1993); Woodford's
                                manuscript of January 2001; Clarida, Galí and Gertler (April 1999 version); Goodfriend
                                and King (Richmond Fed working paper 98-5); Hammond's handbook (Bank of England, 2012);
                                Mishkin and Posen (1997) on the United Kingdom; the Bank of England Quarterly Bulletin
                                of August 1997; section 11 of the Bank of England Act 1998; Spiegel's FRBSF Economic
                                Letter 97-36; Orphanides (December 1997); Pérez Caldentey (2009); the FOMC's statement
                                of 25 January 2012; Crossref records; Library of Congress name authority records.
                                data/fetch/verify_web_quotes.py checks the quotations against the documents;
                                data/fetch/consensus55.py fetches them and checks each on its page
  consensus_us                  the BEA's real GDP (A191RX) and GDP deflator (A191RD), 1983Q1-1992Q4, and the monthly
                                federal funds rate of H.15 (RIFSPFF_N.M), for the recomputation of Taylor's rule
  consensus_wdi                 consumer price inflation (WDI, FP.CPI.TOTL.ZG) of Canada, Chile, the United Kingdom, New
                                Zealand and Sweden, 1985-2007
  REUSED                        the authority records of Friedman, Wicksell, Sargent, Taylor and Volcker, and the
                                terms of reuse of the BEA, the Federal Reserve Board and the World Bank, checked by the
                                scripts of their chapters
  zh/ch...                      the statements of other chapters that this chapter repeats (EVENTS); the chapters that
                                point here (POINTERS)

This script

1. reads the numbers of every row of consensus_facts from its quotation by the rules of READINGS and compares them with
   the value column;
2. finds every “…” of the text among the renderings of TRANSLATIONS, and the words of the source each one renders
   (KEYWORDS) in the rows; the quotations stay short;
3. checks each number of the text with said(): the phrase is in the text and each number is the value of a row, a
   teaching input, a result of the three-equation model (Clarida, Galí and Gertler's (2.1)-(2.4) with a Taylor-type
   rule, solved with linearsolve 3.6.3), of Taylor's rule computed on the BEA's and the Board's data, or of the WDI;
   every Arabic number of the text must lie in a phrase said() read (coverage()); every chain a = b of plain
   arithmetic in the text's math holds (arithmetic());
4. checks the equations as printed and the claims made of them (models()), the data of the figures (figsrc/fig_ch55.py
   imports them from here), the life dates, what other chapters tell, the licences and the bibliography block of
   Chapter 55;
5. lists the rows no "% 据:" anchor of the text names (common.anchors).

linearsolve is used as it is: the model is linear in its variables, so the library's linear approximation
(log_linear=False) around the zero steady state is the model itself. To count the generalized eigenvalues outside the
unit circle where linearsolve refuses to solve (an indeterminate equilibrium), the script passes linearsolve's own
matrices a and b to scipy.linalg.eigvals: the library does not return them when it exits. Taylor's trend line is
fitted with numpy.polyfit (degree 1, least squares).

Set CH55_TEX to a scratch copy of the chapter to run the checks on it (mutation tests).
"""
from __future__ import annotations
import inspect
import os
import re
import sys
import unicodedata
import warnings
from functools import lru_cache
from importlib.metadata import metadata, version as dist_version
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.linalg as sla
import linearsolve as ls
from common import ROOT, anchors, load_snapshot, quoted

TEX = Path(os.environ.get("CH55_TEX", ROOT / "zh" / "ch55_consensus.tex"))     # a scratch copy for mutation tests
GUIDE = "一条利率规则怎样同时稳住通胀与产出？"
NEXT = "技术进步从哪里来？"                            # Chapter 56's question
FETCH = "data/fetch/consensus55.py"
SNAP, US, WDI = "consensus_facts", "consensus_us", "consensus_wdi"
# the rows of other snapshots this chapter relies on, with the script that fetches each snapshot
REUSED = {"naturalrate_facts": ("data/fetch/naturalrate44.py", ("loc_friedman", "loc_wicksell")),
          "ratex_facts": ("data/fetch/ratex48.py", ("loc_sargent", "loc_wallace")),
          "newkeynesian_facts": ("data/fetch/newkeynesian54.py", ("loc_taylor",)),
          "floating_facts": ("data/fetch/floating46.py", ("loc_volcker", "loc_volcker_head", "loc_volcker_obit")),
          "rbc_facts": ("data/fetch/rbc53.py", ("bea_pd",)),
          "latamdebt_facts": ("data/fetch/latamdebt51.py", ("frb_public",)),
          "credibility_facts": ("data/fetch/credibility49.py", ("wdi_license",))}


# ---------------------------------------------------------------------------------------------------
# Loaders
@lru_cache(maxsize=None)
def _own() -> pd.DataFrame:
    df, m = load_snapshot(SNAP, dtype=str, keep_default_na=False)
    assert 55 in m["used_in"] and m["fetch"] == FETCH
    assert df["id"].is_unique
    return df


@lru_cache(maxsize=None)
def _rows() -> pd.DataFrame:
    """The rows of consensus_facts and the rows of other snapshots that the chapter relies on."""
    parts = [_own().assign(snapshot=SNAP)]
    for name, (fetch, ids) in REUSED.items():
        df, m = load_snapshot(name, dtype=str, keep_default_na=False)
        assert 55 in m["used_in"] and m["fetch"].startswith(fetch), name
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


def chapter(name: str) -> str:
    """Another chapter's text without its comment lines."""
    t = (ROOT / "zh" / f"{name}.tex").read_text(encoding="utf-8")
    return "\n".join(l for l in t.splitlines() if not l.lstrip().startswith("%"))


def version(key: str) -> str:
    return meta()["sources"][key]["version"]


def year_of(key: str, pattern: str) -> int:
    """A year the description of a document gives, by a pattern with one group."""
    m = re.search(pattern, version(key))
    assert m, (key, pattern)
    return int(m.group(1))


MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]


def month(rid: str, name: str) -> int:
    """The month a row prints by its English name (or its abbreviation 'Feb.')."""
    has(rid, name)
    return [m[:len(name.rstrip("."))] for m in MONTHS].index(name.rstrip(".")) + 1


# ---------------------------------------------------------------------------------------------------
# 1. Readings of the numbers (the same rules wrote the value column when the snapshot was built)
SMALL = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
         "ten": 10, "eleven": 11, "thirty": 30}


def cardinal(s: str) -> float:
    """An English cardinal: 'nine'."""
    return float(sum(SMALL.get(w, 0) for w in s.lower().replace("-", " ").split()))


def figure(s: str) -> float:
    """'1,000', '30.5', '.28', '-0.15' and full-width digits."""
    return float(unicodedata.normalize("NFKC", s).replace(",", "").replace("−", "-"))


# a figure with its sign: a minus that follows no letter, digit, bracket, per cent sign or point
FIGURES = re.compile(r"((?<![\w)%.,])[-−])?(\d[\d,]*(?:\.\d+)?|\.\d+)")
HOW = {"num": figure, "card": cardinal}
# the rows read with every figure of the quotation (the rows of tables)
ALL_FIGURES = ("cgg_t1",)
# id -> [(phrase, how)], in order. A phrase 'context|word' is searched as a whole and read from `word`. The rows of
# neither READINGS nor ALL_FIGURES read nothing.
READINGS: dict[str, list[tuple[str, str]]] = {
    'qb_6may': [('on |6', 'num')],
    'qb_12june': [('on |12', 'num'), ('of |2.5', 'num')],
    'qb_letter': [('than |1', 'num'), ('the |2.5', 'num')],
    'qb_minutes': [('within |six', 'card')],
    'qb_nine': [('and |six', 'card')],
    'qb_internal': [('legislation, |two', 'card'), ('for |three', 'card')],
    'qb_external': [('|Four', 'card'), ('for |three', 'card')],
    'qb_old': [("at '|2.5", 'num')],
    'qb_ceiling': [('on |13', 'num')],
    'qb_mid': [('at |2.5', 'num')],
    'qb_even': [('below |2.5', 'num'), ('the |two', 'card')],
    'qb_trigger': [('of |1', 'num'), ('of |2.5', 'num')],
    'qb_success': [('to |2.5', 'num')],
    'act_s11': [('|11', 'num')],
    'sp_radical': [('May |6', 'num'), ('in |1694', 'num')],
    'sp_2016': [('from |3.85', 'num'), ('to |3.51', 'num'), ('and |3.50', 'num'), ('of |34', 'num'),
                ('or |35', 'num')],
    'sp_tensd': [('a |ten', 'card')],
    'sp_window': [('by |60', 'num'), ('by |55', 'num'), ('moderate |39', 'num')],
    'sp_roll': [('In |1993', 'num')],
    'sp_25bp': [('of |25', 'num')],
    'sp_expected': [('least |25', 'num')],
    'ha_first': [('December |1989', 'num'), ('in |2009', 'num')],
    'ha_canada': [('February |1991', 'num')],
    'ha_uk': [('October |1992', 'num')],
    'ha_sweden': [('January |1993', 'num'), ('of |1995', 'num')],
    'ha_nz': [('December |1989', 'num')],
    'ha_chile': [('September |1999', 'num')],
    'ha_27': [('of |2012', 'num'), ('some |27', 'num')],
    'ha_nine': [('including |nine', 'card'), ('and |18', 'num')],
    'ha_serbia': [('in |2009', 'num')],
    'ha_ecb': [("to' |2", 'num')],
    'ha_compare': [('all |27', 'num')],
    'ha_operational': [('All |27', 'num')],
    'ha_15': [('countries - |15', 'num'), ('of |27', 'num'), ('In |nine', 'card'), ('in |three', 'card')],
    'ha_cpi': [('All |27', 'num')],
    'ha_19': [('the |19', 'num'), ('of |3', 'num'), ('of |two', 'card')],
    'ha_bias': [('around |0.5', 'num')],
    'ha_zlb': [('in |2008', 'num')],
    'ha_13': [('between |1', 'num'), ('and |3', 'num')],
    'ha_ball': [('Sheridan (|2003', 'num')],
    'ha_hyvonen': [('Hyvonen (|2004', 'num')],
    'ha_vega': [('Winkelried (|2005', 'num')],
    'mp_oct8': [('October |8', 'num'), (', |1992', 'num')],
    'mp_erm': [('(ERM) |three', 'card')],
    'mp_range': [('of |1', 'num'), ('to |4', 'num')],
    'mp_invite': [('|Three', 'card')],
    'mp_lacked': [('May |1997', 'num')],
    'mp_meeting': [('February |1993', 'num')],
    'mp_minutes': [('April |1994', 'num'), ('of |thirty', 'card'), ('of |six', 'card')],
    'mp_point': [('of |2.5', 'num')],
    'mp_rpix': [('of |1', 'num'), ('to |4', 'num')],
    'gk_nber': [('the |1997', 'num')],
    'cgg_iid': [('where |0', 'num'), ('ρ ≤ |1', 'num')],
    'cgg_result2': [('King (|1997', 'num')],
    'cgg_result3': [('Result |3', 'num')],
    'cgg_params': [('= |1.5', 'num'), ('= |0.5', 'num'), ('π̄ = |2', 'num'), ('r̄ = |2', 'num')],
    'cgg_gmm': [('equation (|7.2', 'num')],
    't93_title': [('Policy |39', 'num'), ('(|1993', 'num'), (') |195', 'num'), ('-|214', 'num')],
    't93_nine': [('what |nine', 'card'), ('|Seven', 'card')],
    't93_eq1': [('+ |.5', 'num'), ('+ |.5', 'num'), ('- |2', 'num'), ('+ |2', 'num'), ('(|1', 'num')],
    't93_defs': [('previous |four', 'card')],
    't93_trend': [('equals |2.2', 'num'), ('from |1984.1', 'num'), ('through |1992.3', 'num')],
    't93_below': [('during the |1990', 'num')],
    't93_target': [('equal |4', 'num'), ('or |2', 'num')],
    't93_feature': [('of |2', 'num')],
    't93_equil': [('The |2', 'num'), ('of |2.2', 'num')],
    't93_fig1': [('in |1987', 'num')],
    't93_systematic': [('the |1990', 'num')],
    't93_kuwait': [('August |2', 'num'), (', |1990', 'num')],
    't93_43': [('producing |4.3', 'num')],
    't93_oil': [('$|21', 'num'), ('$|28', 'num'), ('August |6', 'num'), ('$|46', 'num'), ('$|17', 'num'),
                ('$|36', 'num')],
    't93_cea': [('of |50', 'num')],
    't93_cea2': [('about |1', 'num')],
    't93_futures': [('December |1991', 'num'), ('$|4', 'num'), ('$|25', 'num')],
    't93_despite': [('equation |1', 'num')],
    'wd_11': [('= |.04', 'num'), ('+ |1.5', 'num'), ('− |.02', 'num'), ('+ |.5', 'num')],
    'wd_sw': [('Wallace (|1975', 'num')],
    'wd_mccallum': [('McCallum (|1981', 'num')],
    'wd_classic': [('= |1.5', 'num'), ('= |0.5', 'num')],
    'wd_wicksell': [('(|1898', 'num')],
    'or_title': [('December |1997', 'num')],
    'or_vintage': [('January |1993', 'num'), ('quarter of |1992', 'num')],
    'or_detrend': [('starting in |1984', 'num'), ('ending in |1992', 'num')],
    'or_table2': [('Table |2', 'num'), ('Rule: |1987', 'num'), (':|1', 'num'), ('-|1992', 'num'), (':|4', 'num')],
    'or_shown': [('table |2', 'num')],
    'or_58': [('is |58', 'num'), ('staggering |200', 'num')],
    'or_68': [('is |52', 'num'), ('to |68', 'num'), ('only |54', 'num')],
    'pc_title': [('especial |2009', 'num'), ('pp. |103', 'num'), ('-|146', 'num')],
    'pc_second': [('in |1991', 'num'), ('(|1989', 'num')],
    'pc_sept1990': [('September |1990', 'num')],
    'pc_jan1991': [('January |1991', 'num'), ('between |15', 'num'), ('and |20', 'num')],
    'pc_1520': [('in |1991', 'num'), ('between |15', 'num'), ('and |20', 'num'), ('of |1.5', 'num')],
    'pc_points': [('from |1991', 'num'), ('to |1996', 'num')],
    'pc_hard': [('targets |three', 'card'), ('in |1991', 'num')],
    'pc_outcome': [('from |27', 'num'), ('in |1990', 'num'), ('to |3', 'num'), ('in |1999', 'num')],
    'pc_1999': [('in |1999', 'num')],
    'pc_eleven': [('other |eleven', 'card')],
    'fomc_date': [('January |25', 'num'), (', |2012', 'num')],
    'fomc_2pct': [('of |2', 'num')],
    'cr_taylor1993': [('|195', 'num'), ('-|214', 'num'), ('10.1016 |39', 'num')],
    'cr_woodford2001': [('|232', 'num'), ('-|237', 'num'), ('10.1257 |91', 'num')],
    'cr_cgg1999': [('|1661', 'num'), ('-|1707', 'num'), ('10.1257 |37', 'num')],
    'cr_gk1997': [('|231', 'num'), ('-|283', 'num'), ('10.1086 |12', 'num')],
    'loc_brown': [('since |1983', 'num'), ('Feb. |20', 'num'), (', |1951', 'num')],
    'loc_brown_head': [(',|1951', 'num')],
    'loc_greenspan': [('March |6', 'num'), (', |1926', 'num'), ('June |22', 'num'), (', |2026', 'num'),
                      ('as |13', 'num'), ('from |1987', 'num'), ('-|2006', 'num')],
    'loc_greenspan_dates': [('|1926', 'num'), ('-|2026', 'num')],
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
    """The numbers of a quotation, by READINGS, by all its figures, or none."""
    if rid in READINGS:
        return read_rule(rid, text)
    if rid in ALL_FIGURES:
        return [(-1 if sign else 1) * figure(n.rstrip(",")) for sign, n in
                FIGURES.findall(unicodedata.normalize("NFKC", text))]
    return []


N_QUOTED = 108
# printed page = PDF page + offset; Woodford's manuscript and Goodfriend and King's working paper are cited by PDF page
OFFSETS = {"taylor1993_55": 194, "cgg1999_55": -1, "hammond2012_55": -2, "mp1997uk_55": 70, "boeqb1997_55": 240,
           "orph1998_55": -1, "pc2009_55": 102}
BY_PDF_PAGE = ("woodford2001_55", "woodford2001img_55", "gk1998_55")
IMG = "read from the page image"
TITLE_PAGE = "title page (PDF p. 1)"
WEB = ("boe1998_55", "fomc2012_55", "frbsf1997_55")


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
    assert set(READINGS) | set(ALL_FIGURES) <= set(df["id"]) and not set(READINGS) & set(ALL_FIGURES)
    notes = meta()["notes"]
    m = re.search(r"for ([a-z0-9_, ]+) every figure", notes)
    assert m and set(re.split(r",\s*", m.group(1).strip())) == set(ALL_FIGURES), m and m.group(1)
    assert "English cardinals" in notes and all(f"'{w}'" in notes for w in ("six", "three", "ten", "nine", "eleven",
                                                                             "thirty"))
    assert set(src) == set(df["file"]), sorted(set(src) ^ set(df["file"]))
    # printed pages against PDF pages
    for key, off in OFFSETS.items():
        assert offset_words(off) in version(key), key
        for r in df[df["file"] == key].itertuples():
            if r.juan == TITLE_PAGE:                              # the unnumbered first page
                assert off < 0, r.id
                continue
            g = re.match(r"p\. (\d+) \(PDF p\. (\d+)\)", r.juan)
            assert g and int(g.group(1)) == int(g.group(2)) + off, (r.id, r.juan)
            assert r.juan == g.group(0) or r.juan == g.group(0) + ", " + IMG, (r.id, r.juan)
    for key in BY_PDF_PAGE:
        assert "cited by PDF page" in version(key) or key == "woodford2001img_55", key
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
    # the three documents whose text layers drop the ligatures are format image, their rows checked by the fetch script
    for key in ("cgg1999_55", "gk1998_55", "orph1998_55"):
        assert src[key]["format"] == "image" and "drops the ligatures" in version(key), key
    for key in ("cgg1999_55", "gk1998_55"):
        assert "three code points up" in version(key), key
    print(f"ok {len(df)} rows; {len(READINGS)} read by rules, {len(ALL_FIGURES)} by all their figures")


# ---------------------------------------------------------------------------------------------------
# 2. The quotations of the text: each “…” is a rendering of words of rows
TRANSLATIONS = {
    "2.5\\% 或更低": ("qb_old",),
    "泰勒原则": ("wd_def",),
    "低于但接近": ("ha_ecb",),
    "邀请": ("mp_invite",),
    "新新古典综合": ("gk_synth",),
    "实际": ("t93_real",),
    "均衡": ("t93_equil",),
    "政策规则": ("t93_replaced",),
    "系统的政策": ("t93_replaced",),
    "累积过程": ("wd_wicksell",),
    "受约束的相机抉择": ("ha_constrained",),
    "任何时候": ("ha_19",),
    "完全的通胀目标制": ("pc_1999",),
}
# the words of the source each rendering renders, in the quotation
KEYWORDS = {
    "qb_old": ["'2.5% or less'"],
    "wd_def": ["satisfies the Taylor principle"],
    "ha_ecb": ["'below but close to'"],
    "mp_invite": ['"invited"'],
    "gk_synth": ["New Neoclassical Synthesis"],
    "t93_real": ['"real" terms'],
    "t93_equil": ['"equilibrium"'],
    "t93_replaced": ['"Policy rule"', '*systematic policy"'],
    "wd_wicksell": ['"cumulative process"'],
    "ha_constrained": ["'constrained discretion'"],
    "ha_19": ["'at all times'"],
    "pc_1999": ["'full fledged inflation targeting regime'"],
}
# the titles of the text, in 《》, and the published titles of the rows
TITLES = {"《货币政策的科学：一个新凯恩斯的视角》": ("cgg_title", "The Science of Monetary Policy: A New Keynesian Perspective"),
          "《实践中的相机抉择与政策规则》": ("cr_taylor1993", "Discretion versus policy rules in practice"),
          "《卡内基—罗切斯特公共政策会议文集》": ("t93_title", "Carnegie-Rochester Conference Series on Public Policy"),
          "《总统经济报告》": ("t93_systematic", "Economic Report of the President"),
          "《通胀报告》": ("qb_statutory", "Inflation Report")}
JOURNALS = {"《NBER 宏观经济学年刊》", "《经济文献杂志》", "《英格兰银行法》", "《政策目标协议》"}


def tex_text() -> str:
    return "\n".join(l for l in TEX.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("%"))


def text_quotations() -> list[str]:
    """The “…” of the text; the chapter's own question is in the guide and at the end of the opening (checked by guide()
    and opening())."""
    t = tex_text().rstrip()
    assert t.endswith(NEXT), "the last words are not Chapter 56's question"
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
    assert titles == set(TITLES) | JOURNALS, sorted(titles ^ (set(TITLES) | JOURNALS))
    for title, (rid, words) in TITLES.items():
        has(rid, words)
    has("mp_invite", "quarterly Inflation Report")
    assert "Bank of England Act 1998" in version("boe1998_55")
    assert "Journal of Economic Literature" in version("cgg1999_55") and "NBER" in version("gk1998_55")
    print(f"ok {n} quotations of the text found in the snapshots ({len(used)} distinct); {len(TITLES)} titles")


# ---------------------------------------------------------------------------------------------------
# 3. Numbers: said() and the parts of the text it does not read
AMOUNT = re.compile(r"(\d[\d,]*(?:\.\d+)?)")
# what is not a number of the story: labels, citations, cross-references, the key equations (models() reads them), the
# display math and the aligned equations, the sub- and superscripts of the math, the figures' labels
MASKS = [re.compile(r"\\begin\{keyeq\}.*?\\end\{keyeq\}", re.DOTALL),
         re.compile(r"\\begin\{align\}.*?\\end\{align\}", re.DOTALL),
         re.compile(r"\\\[.*?\\\]", re.DOTALL),
         re.compile(r"\\(?:label|cite|chref|secref|figref|tabref|exref|eqref|ref|nameref|url|fig)\{[^}]*\}"),
         re.compile(r"_\{[^}]*\}|_\d"),
         re.compile(r"\^\{\d+\}|\^\d"),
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
    for b in bad[:80]:
        print("    not read:", b)
    assert not bad, f"{len(bad)} numbers of the text not read by said()"
    print(f"ok all {len(runs_)} numbers of the text are read by said() ({len(set(COVERED))} phrases)")


N_ARITHMETIC = 4


def arithmetic() -> None:
    """Every chain a = b (or a ≈ b) of the text's inline math whose parts are plain arithmetic holds, to the rounding of
    the printed result; a per cent sign divides by 100, ^{n} is a power."""
    n = 0
    for m in re.finditer(r"\$([^$]*)\$", tex_text()):
        vals = []
        for part in re.split(r"=|\\approx", m.group(1)):
            e = part.replace("\\times", "*").replace("\\%", "*0.01").strip()
            e = re.sub(r"\^\{(\d+)\}", r"**\1", e)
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
# The model: Clarida, Galí and Gertler's (2.1)-(2.4) with the rule i = γπ π + γy y, one period a quarter
BETA = 0.99                 # Chapter 54 (King's footnote 25)
PHI = 0.075                 # Chapter 54, ex:nk-calvo: the euro area's η and h = 0.3, as printed there (0.075)
SIGMA = 1.0                 # the book's setting
RHO = 0.5                   # the persistence of both shocks (the book's setting)
D_SHOCK = 1.0               # the demand shock in quarter 1
E_SHOCK = 0.25              # the cost shock in quarter 1: 1 percentage point at an annual rate
ANNUAL = 4                  # quarterly rates to annual rates
HORIZON = 13                # quarters 0-12 of fig:cons_irf (0 is the old path)
VARS = ["d", "e", "y", "pi", "i"]
VARIANTS = {"taylor": (1.5, 0.125), "gpi3": (3.0, 0.125), "gpi10": (10.0, 0.125), "gy": (1.5, 0.25)}
STRICT = 100.0              # 严格的通胀目标 in the compare box
SELF_GY0 = 0.0              # 自测题 3: γy = 0


def taylor_coefficients() -> tuple[float, float]:
    """Taylor's coefficients in the quarterly model: 1 + 0.5 on inflation, 0.5 / 4 on the gap (the book's conversion:
    the interest rate and inflation of the model are quarterly rates, the gap is not)."""
    e = facts()["t93_eq1"]
    return 1 + e[1], e[0] / ANNUAL


def equations(fwd, cur, p):
    """d and e are AR(1) shocks; the IS curve (2.1), the Phillips curve (2.2) and the rule."""
    return np.array([p.rho_d * cur.d - fwd.d,
                     p.rho_e * cur.e - fwd.e,
                     fwd.y - p.sigma * (cur.i - fwd.pi) + cur.d - cur.y,
                     p.beta * fwd.pi + p.phi * cur.y + cur.e - cur.pi,
                     p.gpi * cur.pi + p.gy * cur.y - cur.i])


def model(gpi: float, gy: float, beta: float = BETA, phi: float = PHI, sigma: float = SIGMA, rho: float = RHO):
    par = pd.Series(dict(beta=beta, phi=phi, sigma=sigma, rho_d=rho, rho_e=rho, gpi=gpi, gy=gy))
    m = ls.model(equations=equations, variables=VARS, shock_names=["e_d", "e_e"], parameters=par, n_states=2,
                 n_exo_states=2)
    m.set_ss(pd.Series(0.0, index=VARS))
    return m


def build(gpi: float, gy: float, **kw):
    """linearsolve's model at the zero steady state, approximated (exactly: the model is linear) and solved."""
    m = model(gpi, gy, **kw)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        m.approximate_and_solve(log_linear=False)
    return m


def outside(gpi: float, gy: float) -> int:
    """The generalized eigenvalues of linearsolve's matrices (a E x(t+1) = b x(t)) whose modulus is not below 1."""
    m = model(gpi, gy)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        m.linear_approximation()
    lam = sla.eigvals(m.b, m.a)
    return int(np.sum(~(np.abs(lam) < 1)))


def solves(gpi: float, gy: float) -> bool:
    """Whether linearsolve solves the model (it exits when the stable solution is not unique)."""
    try:
        build(gpi, gy)
    except SystemExit as e:
        assert "Invertibility condition violated" in str(e), e
        return False
    return True


@lru_cache(maxsize=None)
def irf(gpi: float, gy: float, T: int = HORIZON) -> dict[str, pd.DataFrame]:
    """The paths after each shock in quarter 1 (quarter 0 is the old path): the gap y (%), inflation and the nominal rate
    at annual rates (percentage points), the real rate i - E π(+1) at an annual rate (from quarter 1 no shock follows, so
    E π(+1) is the next quarter's π; in quarter 0 the shock is not foreseen), and the price level (cumulated quarterly inflation, %)."""
    m = build(gpi, gy)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        m.impulse(T=T + 1, t0=1, shocks={"e_d": D_SHOCK, "e_e": E_SHOCK}, normalize=False)
    out = {}
    for k in ("e_d", "e_e"):
        ir = m.irs[k]
        pi, i = ir["pi"].to_numpy(), ir["i"].to_numpy()
        expected = np.r_[0.0, pi[2:], 0.0]                  # in quarter 0 the shock is not foreseen
        df = pd.DataFrame({"y": ir["y"].to_numpy(), "pi": ANNUAL * pi, "i": ANNUAL * i,
                           "real": ANNUAL * (i - expected), "P": np.cumsum(pi)})
        out[k] = df.iloc[:T].reset_index(drop=True)
        assert np.allclose(out[k].iloc[0], 0)
    return out


def impact(gpi: float, gy: float) -> dict[str, float]:
    """The table: the quarter of the shock."""
    r = irf(gpi, gy)
    d, e = r["e_d"].iloc[1], r["e_e"].iloc[1]
    return {"dy": d["y"], "dpi": d["pi"], "ey": e["y"], "epi": e["pi"]}


def closed(gpi: float, gy: float, beta=BETA, phi=PHI, sigma=SIGMA, rho=RHO) -> dict[str, float]:
    """The deeper box: y = a d, π = b d under the demand shock; π and y per unit of ε under the cost shock."""
    a = 1 / (1 - rho + sigma * gy + sigma * (gpi - rho) * phi / (1 - beta * rho))
    b = phi * a / (1 - beta * rho)
    pe = 1 / (1 - beta * rho + phi * sigma * (gpi - rho) / (1 - rho + sigma * gy))
    ye = -sigma * (gpi - rho) / (1 - rho + sigma * gy) * pe
    return {"a": a, "b": b, "pe": pe, "ye": ye}


def threshold(gy: float, beta: float = BETA, phi: float = PHI) -> float:
    """The smallest γπ the key equation allows: 1 - (1 - β) γy / φ."""
    return 1 - (1 - beta) * gy / phi


# ---------------------------------------------------------------------------------------------------
# Taylor's rule on today's data
Q0, Q1 = pd.Period("1987Q1", "Q"), pd.Period("1992Q3", "Q")      # Taylor's Figure 1 (1987-1992), to his 1992.3


@lru_cache(maxsize=None)
def us() -> pd.DataFrame:
    """Quarterly: real GDP Y, the deflator D, the federal funds rate (the mean of the three months)."""
    df, m = load_snapshot(US, dtype=str)
    assert 55 in m["used_in"] and m["fetch"] == FETCH
    idx = pd.PeriodIndex(pd.to_datetime(df["date"]), freq="Q")
    assert len(idx) == 40 and str(idx[0]) == "1983Q1" and str(idx[-1]) == "1992Q4" and idx.is_monotonic_increasing
    ff = df[["ff_m1", "ff_m2", "ff_m3"]].astype(float).mean(axis=1)
    return pd.DataFrame({"Y": df["A191RX"].astype(float).to_numpy(), "D": df["A191RD"].astype(float).to_numpy(),
                         "ff": ff.to_numpy()}, index=idx)


def window() -> tuple[pd.Period, pd.Period]:
    """Taylor's trend period, 1984.1 through 1992.3 (row t93_trend)."""
    _, a, b = facts()["t93_trend"]
    return pd.Period(f"{int(a)}Q{round(10 * (a % 1))}", "Q"), pd.Period(f"{int(b)}Q{round(10 * (b % 1))}", "Q")


@lru_cache(maxsize=None)
def taylor_frame() -> pd.DataFrame:
    """fig:cons_taylor: p (the deflator over four quarters, %), the gaps and the rules for the two trends: A grows
    2.2 % a year (its level makes the gap average zero over 1984Q1-1992Q3), B is the least-squares line over the same
    quarters; the federal funds rate. 1987Q1-1992Q3."""
    d = us()
    A, B = window()
    p = 100 * (d["D"] / d["D"].shift(4) - 1)
    ln = 100 * np.log(d["Y"])
    t = np.array([(q - A).n for q in d.index]) / 4.0
    win = (d.index >= A) & (d.index <= B)
    g = 100 * np.log(1 + facts()["t93_trend"][0] / 100)
    yA = ln - (np.mean(ln[win] - g * t[win]) + g * t)
    b, a = np.polyfit(t[win], ln[win], 1)
    yB = ln - (a + b * t)
    c = facts()["t93_eq1"]                                 # .5, .5, 2, 2: i = p + .5 y + .5 (p - 2) + 2
    rule = lambda y: p + c[0] * y + c[1] * (p - c[2]) + c[3]                    # noqa: E731
    out = pd.DataFrame({"ff": d["ff"], "p": p, "yA": yA, "ruleA": rule(yA), "yB": yB, "ruleB": rule(yB)})
    out.attrs.update(slope=b, growth_log=(ln[B] - ln[A]) / ((B - A).n / 4),
                     growth=100 * ((d["Y"][B] / d["Y"][A]) ** (4 / (B - A).n) - 1))
    return out.loc[Q0:Q1]


def last_gap(f: pd.DataFrame) -> float:
    """How far the rule on Taylor's 2.2 % trend lies above the actual rate in the last quarter."""
    return float(f["ruleA"].iloc[-1] - f["ff"].iloc[-1])


def fit(col: str) -> tuple[float, float]:
    """The mean absolute difference between the federal funds rate and a rule, and their correlation (the figure's
    note)."""
    f = taylor_frame()
    return float((f["ff"] - f[col]).abs().mean()), float(f["ff"].corr(f[col]))


# ---------------------------------------------------------------------------------------------------
# The WDI
@lru_cache(maxsize=None)
def wdi() -> pd.DataFrame:
    """Consumer price inflation (%), year x country (CAN, CHL, GBR, NZL, SWE), 1985-2007."""
    df, m = load_snapshot(WDI)
    assert 55 in m["used_in"] and m["fetch"] == FETCH
    assert (df["indicator"] == "FP.CPI.TOTL.ZG").all() and len(df) == 115
    out = df.pivot(index="year", columns="countrycode", values="value")
    assert list(out.index) == list(range(1985, 2008)) and list(out.columns) == ["CAN", "CHL", "GBR", "NZL", "SWE"]
    return out


EARLY = ("NZL", "CAN", "GBR", "SWE")                  # panel (a) of fig:cons_it
CALM = (1994, 2007)


# adoption dates for the figure (Hammond: NZ, Canada, UK, Sweden's announcement, Chile's formal adoption) and Chile's
# first target range (Pérez Caldentey)
def adoptions() -> dict[str, tuple[int, int]]:
    F = facts()
    return {"NZL": (int(F["ha_nz"][0]), month("ha_nz", "December")),
            "CAN": (int(F["ha_canada"][0]), month("ha_canada", "February")),
            "GBR": (int(F["ha_uk"][0]), month("ha_uk", "October")),
            "SWE": (int(F["ha_sweden"][0]), month("ha_sweden", "January")),
            "CHL": (int(F["ha_chile"][0]), month("ha_chile", "September")),
            "CHL_range": (int(F["pc_sept1990"][0]), month("pc_sept1990", "September"))}


# ---------------------------------------------------------------------------------------------------
# The equations as printed


def taylor_eqs() -> tuple[str, str]:
    """Taylor's (1) as printed in the text and the key equation, with the numbers of row t93_eq1."""
    c = facts()["t93_eq1"]
    assert c[2] == c[3]
    return (f"i=\\pi+{c[0]:g}\\,y+{c[1]:g}\\,(\\pi-{c[2]:g})+{c[3]:g} .\n\\]",
            f"i_t=r^{{*}}+\\pi_t+{c[1]:g}\\,(\\pi_t-\\bar\\pi)+{c[0]:g}\\,y_t ,\\qquad r^{{*}}=\\bar\\pi={c[3]:g} ."
            "\\label{eq:consensus-taylor}")


CGG = ("y_t&=-\\sigma\\,[\\,i_t-\\E_t\\pi_{t+1}\\,]+\\E_t y_{t+1}+d_t , \\label{eq:consensus-is}\\\\\n"
       "\\pi_t&=\\phi\\,y_t+\\beta\\,\\E_t\\pi_{t+1}+\\varepsilon_t , \\label{eq:consensus-pc}\\\\\n"
       "d_t&=\\rho_d\\,d_{t-1}+\\hat d_t ,\\qquad \\varepsilon_t=\\rho_\\varepsilon\\,\\varepsilon_{t-1}+\\hat\\varepsilon_t "
       ".\\notag")
PRINCIPLE = "\\gamma_\\pi+\\frac{1-\\beta}{\\phi}\\,\\gamma_y>1 .\\label{eq:consensus-principle}"
DEEP_A = "a=\\frac{1}{1-\\rho+\\sigma\\gamma_y+\\sigma(\\gamma_\\pi-\\rho)\\,\\phi/(1-\\beta\\rho)} ."
DEEP_E = ("\\pi_t=\\frac{\\varepsilon_t}{1-\\beta\\rho+\\phi\\sigma(\\gamma_\\pi-\\rho)/(1-\\rho+\\sigma\\gamma_y)} ,\\qquad\n"
          "y_t=-\\frac{\\sigma(\\gamma_\\pi-\\rho)}{1-\\rho+\\sigma\\gamma_y}\\,\\pi_t .")
WOODFORD_RULE = "$i_t=i^{*}_t+\\phi_\\pi(\\pi_t-\\pi^{*})+\\phi_y(y_t-y^{n}_t-x^{*})$"


def models() -> None:
    """The equations as printed; the closed forms of the deeper box against linearsolve on random draws; the
    determinacy condition against the eigenvalues; the claims of the text on the model and on the rule."""
    t = TEX.read_text(encoding="utf-8")
    for eq in (*taylor_eqs(), CGG, PRINCIPLE, DEEP_A, DEEP_E, WOODFORD_RULE):
        assert eq in t, eq
    has("t93_eq1", "r = p + .5y + .5(p - 2) + 2")
    has("t93_defs", "where r is the federal funds rate", "rate of inflation over the previous four quarters",
        "percent deviation of real GDP from a target")
    has("cgg_eqs", "x_t = -φ [i_t - E_t π_{t+1}] + E_t x_{t+1} + g_t (2.1)", "π_t = λ x_t + β E_t π_{t+1} + u_t (2.2)",
        "g_t = μ g_{t-1} + ĝ_t (2.3)", "u_t = ρ u_{t-1} + û_t (2.4)")
    has("wd_rule", "it = i∗t + φπ (π t − π ∗ ) + φy (yt − ytn − x∗ ), (2.3)")
    has("wd_25", "φπ + (1 − β)/κ φy > 1. (2.5)")
    # Taylor's (1) is the key equation with r* = π̄ = 2: i = 1.5 π + 0.5 y + 1 either way; Woodford's (1.1) in decimals
    rng = np.random.default_rng(55)
    c = facts()["t93_eq1"]
    w = facts()["wd_11"]
    for p, y in rng.normal(3, 3, size=(50, 2)):
        taylor = p + c[0] * y + c[1] * (p - c[2]) + c[3]
        assert np.isclose(taylor, 2 + p + 0.5 * (p - 2) + 0.5 * y)
        assert np.isclose(100 * (w[0] + w[1] * (p / 100 - w[2]) + w[3] * y / 100), taylor)
    # the deeper box: the closed forms solve the equations and agree with linearsolve
    for _ in range(200):
        gpi, gy = rng.uniform(1.05, 8), rng.uniform(0, 1)
        beta, phi, sigma, rho = rng.uniform(0.9, 0.999), rng.uniform(0.01, 0.5), rng.uniform(0.2, 3), rng.uniform(0, .9)
        cf = closed(gpi, gy, beta, phi, sigma, rho)
        a, b = cf["a"], cf["b"]
        i = gpi * b + gy * a
        assert np.isclose(a, rho * a - sigma * (i - rho * b) + 1) and np.isclose(b, phi * a + beta * rho * b)
        pe, ye = cf["pe"], cf["ye"]
        ie = gpi * pe + gy * ye
        assert np.isclose(ye, rho * ye - sigma * (ie - rho * pe)) and np.isclose(pe, phi * ye + beta * rho * pe + 1)
        m = build(gpi, gy, beta=beta, phi=phi, sigma=sigma, rho=rho)
        assert np.allclose(m.f[:, 0], [a, b, gpi * b + gy * a]) and np.allclose(m.f[:, 1], [ye, pe, ie])
        assert np.allclose(m.p, np.diag([rho, rho]))
        # γπ larger: a smaller; under the cost shock π smaller and the fall of y larger
        cf2 = closed(gpi + 0.5, gy, beta, phi, sigma, rho)
        assert cf2["a"] < a and cf2["pe"] < pe and cf2["ye"] < ye
    # the key equation: γπ + (1 - β) γy / φ > 1 is the condition of a unique solution (three eigenvalues outside)
    for _ in range(120):
        gy = rng.uniform(0, 1)
        th = threshold(gy)
        for gpi in (th - 0.02, th + 0.02):
            assert (outside(gpi, gy) == 3) == (gpi > th) and solves(gpi, gy) == (gpi > th), (gpi, gy)
    # the libraries
    assert dist_version("linearsolve") == "3.6.3"
    src = inspect.getsource(ls.klein)
    assert "based on Klein (2000)" in src and "ordqz" in src and "Invertibility condition violated" in src
    lic = Path(ls.__file__).parents[1] / "linearsolve-3.6.3.dist-info" / "licenses" / "LICENSE"
    assert lic.read_text(encoding="utf-8").startswith("The MIT License (MIT)")
    req = (ROOT / "requirements.txt").read_text(encoding="utf-8")
    assert re.search(r"linearsolve==3\.6\.3 +# Chapters 53, 54 and 55:", req) and "scipy>=1.10" in req
    print("ok the equations as printed, the closed forms against linearsolve on 200 draws, determinacy on 240")


# ---------------------------------------------------------------------------------------------------
# 4. The text, section by section
def guide(F, Y, Q):
    t = TEX.read_text(encoding="utf-8")
    assert f"\\guidequestion{{{GUIDE}}}" in t
    assert chapter("ch54_newkeynesian").rstrip().endswith(GUIDE)                  # 第 54 章交来的问题
    assert ("\\guideprereq{\\chref{ch:newkeynesian}\\enspace\\nameref{ch:newkeynesian}；"
            "\\chref{ch:credibility}\\enspace\\nameref{ch:credibility}}") in t
    assert "\\chapterstub" not in t
    said("说明泰勒规则（1993）与“泰勒原则”的含义", Y["cr_taylor1993"])
    said("描述通胀目标制从 1989 年的新西兰开始的扩散与制度设计", F["ha_nz"][0])


def opening(F, Y, Q):
    has("sp_radical", "On May 6, 1997, the new Chancellor of the Exchequer of Great Britain, Gordon Brown",
        "the most radical internal reform to the Bank of England since it")
    has("loc_brown_head", "Brown, Gordon")
    has("qb_6may", "four days after he took office")
    said("1997 年 5 月 6 日，英国新任财政大臣布朗（Gordon Brown，1951 年生）宣布了货币政策的新框架，这是他上任后第四天",
         1997, month("sp_radical", "May"), F["qb_6may"][0], F["loc_brown_head"][0])
    assert F["loc_brown"][2] == F["loc_brown_head"][0]
    has("qb_resp", "operational responsibility for setting short-term interest rates to achieve an inflation target")
    has("qb_budget", "Government setting the target")
    has("qb_budget2", "confirmed in each Budget Statement")
    has("sp_date", "1997-36")
    said("布朗称之为英格兰银行 1694 年成立以来最激进的内部改革", F["sp_radical"][1])
    has("qb_12june", "retail price inflation, excluding mortgage interest payments (RPIX)")
    said("6 月 12 日，布朗给英格兰银行定下目标：零售物价指数不含按揭利息部分（RPIX）的通胀为 2.5\\%", month("qb_12june", "June"),
         *F["qb_12june"])
    has("qb_letter", "open letter", "why inflation was adrift", "how long the divergence was expected to last",
        "the action taken")
    said("通胀偏离目标超过 1 个百分点，行长就要给财政大臣写公开信", F["qb_letter"][0])
    has("qb_mpc", "vote of the MPC")
    assert F["qb_minutes"] == [6]
    has("sp_method", "spreads on conventional and index-linked British gilts")
    has("sp_2016", "longest maturity bonds (2016)", "on May 2", "on May 6")
    said("2016 年到期的那一对国债，隐含的平均通胀从 5 月 2 日的 3.85\\% 降到 5 月 6 日的 3.51\\%", 2016, 5, 2,
         F["sp_2016"][0], 5, 6, F["sp_2016"][1])
    has("sp_tensd", "relative to changes in expected inflation observed over the estimation period")
    said("相对于事前的估计期，这是 10 个标准差的变动", F["sp_tensd"][0])
    has("ha_emergence", "early 1990s")
    said("这套做法在 1990 年代传遍许多国家", 1990)
    assert paragraph("一个数字目标，一个独立设定利率的委员会").endswith("看一条规则怎样同时稳住通胀与产出。")
    assert chapter("ch54_newkeynesian").rstrip().endswith("该按什么规则行事？" + GUIDE)


def world(F, Y, Q):
    has("ha_handbook", "CCBS Handbook No. 29 - February 2012 version")
    said("英格兰银行的 Hammond 编过一本通胀目标制的手册，在 2012 年 2 月版里列出各国的制度", 2012, month("ha_handbook", "February"))
    has("ha_first", "The first country to adopt inflation targeting was New Zealand in December 1989")
    said("第一个采用通胀目标制的是新西兰，时间是 1989 年 12 月", F["ha_first"][0], month("ha_first", "December"))
    assert F["ha_nz"][0] == F["ha_first"][0]
    said("加拿大在 1991 年 2 月采用，英国在 1992 年 10 月", F["ha_canada"][0], month("ha_canada", "February"),
         F["ha_uk"][0], month("ha_uk", "October"))
    said("瑞典 1993 年 1 月宣布通胀目标，1995 年起实行", F["ha_sweden"][0], month("ha_sweden", "January"),
         F["ha_sweden"][1])
    has("ha_sweden", "announced in January 1993 and applied as of 1995")
    said("\\chref{ch:alternatives}里瑞典 1931 年的物价水平目标，到这时换成了通胀目标", 1931)
    has("ha_27", "fully fledged inflation targeters")
    has("ha_nine", "industrialised", "developing and emerging market")
    assert F["ha_nine"][0] + F["ha_nine"][1] == F["ha_27"][1]
    said("到 2012 年初，约有 27 家中央银行算是完全的通胀目标制，其中 9 个是工业化国家，18 个是发展中与新兴市场国家",
         F["ha_27"][0], F["ha_27"][1], *F["ha_nine"])
    said("最近采用的是 2009 年的塞尔维亚", F["ha_serbia"][0])
    has("ha_exit", "Finland, Spain and Slovakia", "when they adopted the euro")
    # 这份名单里没有美国、欧元区与瑞士（本书的核对）: the 27 countries of Table A
    countries = column("note")["ha_table"].split("(TABLE_A): ")[1].split(", ")
    assert countries == TABLE_A and len(TABLE_A) == F["ha_27"][1]
    assert not {"United States", "Switzerland", "Euro area", "Finland", "Spain", "Slovakia"} & set(TABLE_A)
    assert {"Serbia", "New Zealand", "Canada", "United Kingdom", "Sweden", "Chile"} <= set(TABLE_A)
    say("这份名单里没有美国、欧元区与瑞士（本书的核对）")
    has("ha_ecb", "The role of the ECB has been to define price stability")
    said("欧洲中央银行把物价稳定定义为“低于但接近”2\\% 的通胀", F["ha_ecb"][0])
    has("ha_pragmatic", "pragmatic response to the failure of other monetary policy regimes",
        "rather than in response to new economic thinking")
    has("ha_bretton", "Bretton Woods", "search for new anchors, notably the money supply")
    has("ha_moneyfail", "demand for money function was not stable", "deregulation plus financial innovation")
    has("ha_crow", "former Governor of the Bank of Canada", "'we did not abandon monetary aggregates, they abandoned us'")
    has("ha_emergence", "mid-1980s", "early 1990s", "floating exchange rates")
    said("1980 年代中期货币目标失败，1990 年代初固定汇率的钉住又接连崩溃，接着兴起的是浮动汇率下的通胀目标制", 1980, 1990)
    has("mp_oct8", "Conservative Party conference on October 8, 1992")
    said("1992 年 10 月 8 日，财政大臣在保守党年会上宣布了通胀目标", F["mp_oct8"][1], month("mp_oct8", "October"),
         F["mp_oct8"][0])
    has("mp_erm", "sterling's exit from the European Exchange Rate Mechanism (ERM) three weeks before")
    assert F["mp_erm"] == [3] and F["mp_invite"] == [3]
    has("mp_range", "unaccompanied by an explanation of the methods for monitoring and achieving")
    said("目标是每年 1\\% 到 4\\%，宣布时没有说明怎样监测、怎样实现", *F["mp_range"])
    has("mp_invite", "Governor of the Bank of England to publish a quarterly Inflation Report")
    has("mp_accepted", "the Governor accepted")
    has("mp_lacked", "lacked independence until the May 1997 election", "did not fully control decisions")
    said("1997 年的改革补上的正是这一块", F["mp_lacked"][0])
    has("gk_nber", "1997 NBER Macroeconomics Annual")
    assert Y["cr_gk1997"] == F["gk_nber"][0]
    said("Goodfriend 与 King 为 1997 年的《NBER 宏观经济学年刊》写了一篇论文，他们在摘要里说", F["gk_nber"][0])
    has("gk_synth", "like the synthesis of the 1960s melds Classical with Keynesian ideas")
    said("它像 1960 年代的综合一样，把古典的思想与凯恩斯的思想熔在一起", 1960)
    has("gk_activist", "activist monetary policy which is a simple system of inflation targets")
    has("cgg_jel", "Forthcoming in the Journal of Economic Literature")
    assert Y["cr_cgg1999"] - Y["cr_gk1997"] == 2
    say("两年以后，Clarida、Galí 与 Gertler 在《经济文献杂志》上发表《货币政策的科学：一个新凯恩斯的视角》")
    has("cgg_islm", "empirical appeal of the traditional IS/LM model", "dynamic general equilibrium theory")
    has("cgg_rbc", "perfect price flexibility", "real business cycle model", "affecting only nominal variables")
    has("cgg_dsge", "dynamic general equilibrium model with money and temporary nominal price rigidities")


TABLE_A = ["Armenia", "Australia", "Brazil", "Canada", "Chile", "Colombia", "Czech Republic", "Ghana", "Guatemala",
           "Hungary", "Iceland", "Indonesia", "Israel", "Mexico", "New Zealand", "Norway", "Peru", "Philippines",
           "Poland", "Romania", "Serbia", "South Africa", "South Korea", "Sweden", "Thailand", "Turkey",
           "United Kingdom"]


def taylor(F, Y, Q):
    e = F["t93_eq1"]
    has("loc_taylor", "Taylor, John Brian")
    T = F["t93_title"]
    assert T[0] == F["cr_taylor1993"][2] and T[1] == Y["cr_taylor1993"] and T[2:] == F["cr_taylor1993"][:2]
    said("泰勒（John B. Taylor，1946 年生）1993 年在《卡内基—罗切斯特公共政策会议文集》第 39 卷发表《实践中的相机抉择与政策规则》",
         F["loc_taylor"][1], T[1], T[0])
    has("t93_nine", "Bryant, Hooper, and Mann (1993)", "multicountry econometric models", "rational e")
    assert F["t93_nine"] == [9, 7]
    has("t93_interest", "interest-rate rules")
    has("t93_differ", "no agreement on a particular policy rule", "some consensus")
    has("t93_consensus", "exchange rate", "money supply", "price level and real output")
    has("t93_form", "consensus is emerging about a functional form", "very promising")
    has("t93_defs", "previous four quarters")
    assert F["t93_defs"] == [4]
    said("他写下一条有代表性的规则，即他的式 (1)", e[4])
    assert e[2] == e[3] == F["t93_feature"][0]
    said("式里的两个 2 分别是通胀目标与均衡实际利率", e[2])
    tr = F["t93_trend"]
    has("t93_trend", "trend real GDP")
    said("目标是趋势的实际 GDP，1984 年第 1 季到 1992 年第 3 季每年增长 2.2\\%", int(tr[1]), 1, int(tr[2]), 3, tr[0])
    has("t93_target", "on target")
    said("通胀与产出都在目标上时，联邦基金利率是 4\\%，按实际利率算是 2\\%", *F["t93_target"])
    e = F["t93_eq1"]
    assert F["t93_target"][0] == 0 + e[1] * (0 - 0) + e[3] + F["t93_feature"][0] and e[2] == F["t93_feature"][0]
    has("t93_real", "lagged inflation rate serving as a proxy for expected inflation")
    has("t93_equil", "close to the assumed steady-state growth rate")
    said("他还说，2\\% 的“均衡”实际利率接近假定的 2.2\\% 的稳态增长率", *F["t93_equil"])
    assert F["t93_equil"][1] == tr[0]
    gpi, _ = taylor_coefficients()
    said("通胀每高 1 个百分点，名义利率提高 1.5 个百分点，实际利率提高 0.5 个百分点（本书的推导）", 1, gpi, gpi - 1)
    has("t93_fit", "fits the actual policy performance during the last few years remarkably well")
    has("t93_fig1", "Figure 1", "1987-1992 period", "significant deviation in 1987", "crash in the stock market")
    said("他的图 1 画出 1987—1992 年的联邦基金利率与规则给出的路径", 1, 1987, 1992)
    said("他说，1987 年有一次明显的偏离", F["t93_fig1"][0])
    has("t93_easing", "easing interest rates", "as if the Fed had been following a policy rule")
    has("cgg_taylor", "1987-1992")
    has("cgg_judgement", "informal judgement")
    assert F["cgg_params"] == [gpi, e[0], e[2], e[3]]
    # the recomputation
    f = taylor_frame()
    A, B = window()
    say("实际 GDP 与 GDP 平减指数取经济分析局的季度数据")
    said("联邦储备委员会 H.15 的月平均", 15)
    has("or_detrend", "Taylor's estimate of potential", "log-linear detrending of output")
    od = F["or_detrend"]
    assert od == [A.year, B.year]                                               # Taylor's method, over the same span
    said("Orphanides 说明，泰勒对潜在产出的估计，来自对 1984—1992 年的产出作对数线性的去趋势", *od)
    b = f.attrs["slope"]
    assert round(b, 1) == round(100 * (np.exp(b / 100) - 1), 1)
    assert b > tr[0]
    assert (A.year, A.quarter, B.year, B.quarter) == (int(tr[1]), 1, int(tr[2]), 3)  # Taylor's own quarters
    said("本书照这个办法，对今天的数据拟合泰勒那段时间的对数线性趋势，得到每年 3.0\\%，比泰勒的 2.2\\% 快", b, tr[0])
    g, gl = f.attrs["growth"], f.attrs["growth_log"]
    assert round(g, 1) == round(gl, 1)
    said("这段时间实际 GDP 每年平均增长 3.1\\%", gl)
    say("办法相同而增长率不同，本书认为主要是此后 GDP 修订的结果（本书的解读）")
    last = f.loc[Q1]
    corr_a, corr_b = fit("ruleA")[1], fit("ruleB")[1]
    assert corr_b - corr_a > 0.1
    said("沿这条拟合的趋势，规则的起落与实际大体一致：1987—1992 年各季的相关系数是 0.94", Q0.year, Q1.year, corr_b)
    below = float((f["ruleB"] - f["ff"]).mean())
    assert (f["ruleB"] < f["ff"]).sum() >= len(f) - 3                           # below the actual rate nearly always
    said("可这条规则平均比实际低 0.9 个百分点", -below)
    said("若把 2.2\\% 原样搬到今天的数据上，并让同一段时间的缺口平均为零（本书的设定），相关系数只有 0.77", tr[0], corr_a)
    said("这时 1992 年第 3 季的缺口成了正的 2.0\\%", Q1.year, Q1.quarter, last["yA"])
    said("规则因此给出 5.1\\%，实际的联邦基金利率只有 3.3\\%", last["ruleA"], last["ff"])
    assert last["yA"] > 0 and last["yB"] < 0                                    # Taylor's sign is the fitted trend's
    has("t93_below", "above trend in the late 1980s", "fell below trend during the 1990-91 recession",
        "narrowed only slightly since the end of the 1990-91 recession")
    said("泰勒自己说，经济在 1980 年代后期高于趋势，在 1990—1991 年的衰退中落到趋势之下", 1980, F["t93_below"][0],
         F["t93_below"][0] + 1)
    say("衰退结束以后缺口只缩小了一点", "所以这个正缺口不是泰勒的判断，而是旧的增长率套在新数据上的结果（本书的解读）")
    y87 = f.loc["1987Q1":"1987Q4"]
    assert len(y87) == 4
    for rule in ("ruleA", "ruleB"):
        gap = y87["ff"] - y87[rule]
        assert (gap > 0).all()                                                  # above both rules in every quarter
        step = -gap.diff().dropna()
        assert (step > 0).all() and str(step.idxmax()) == "1987Q4"              # narrowing, most in the crash quarter
        assert (f.loc["1987Q1":"1988Q4", "ff"] > f.loc["1987Q1":"1988Q4", rule]).all()   # never below in the next year
    say("1987 年的四个季度里，联邦基金利率都高于两条规则，差距逐季缩小")
    COVERED.append("1987 年的四个季度里")
    said("股市崩盘所在的第 4 季缩小得最多（本书的核对）", 4)
    say("泰勒说的放松，在今天的数据里只表现为差距缩小，联邦基金利率没有落到规则之下（本书的解读）")
    has("or_vintage", "data available at the time Taylor first presented his work, as of January 1993")
    said("联邦储备委员会的 Orphanides 后来重建这条规则，用的是泰勒最初报告时、1993 年 1 月可得的国民账户数据", F["or_vintage"][0],
         month("or_vintage", "January"))
    said("规则按泰勒的式 (1)，通胀取 GDP 平减指数的四季涨幅", e[4])
    said("缺口对两种趋势计算：一种照泰勒的办法，对 1984 年第 1 季—1992 年第 3 季的实际 GDP 拟合对数线性趋势；一种把泰勒的 2.2\\% 原样搬来",
         A.year, A.quarter, B.year, B.quarter, tr[0])
    said("联邦基金利率与泰勒规则（1987 年第 1 季—1992 年第 3 季，\\%）", Q0.year, Q0.quarter, Q1.year, Q1.quarter)
    # the example
    said("\\begin{example}{1992 年第 3 季的泰勒规则}", Q1.year, Q1.quarter)
    said("按今天的数据，1992 年第 3 季的 GDP 平减指数比一年前高 2.07\\%；对照泰勒的办法拟合的趋势，缺口是 $-1.44$\\%", Q1.year, Q1.quarter,
         last["p"], last["yB"])
    assert last["yB"] < 0
    # the display: the rounded inputs give the printed result (2 + 2.07 + 0.035 - 0.72 = 3.385), and so does the rule
    pr, yr = round(last["p"], 2), round(last["yB"], 2)
    result = e[3] + pr + e[1] * (pr - e[2]) + e[0] * yr
    assert round(result + 1e-9, 2) == round(last["ruleB"], 2)
    say(f"i={e[3]:g}+{pr:.2f}+{e[1]:g}\\times({pr:.2f}-{e[2]:g})+{e[0]:g}\\times({yr:.2f})={last['ruleB']:.2f} .")
    r2 = {k: round(last[k], 2) for k in ("ff", "ruleA", "ruleB")}               # the differences of the printed rates
    said("这一季联邦基金利率的平均是 3.26\\%，两者只差 0.13 个百分点", last["ff"], r2["ruleB"] - r2["ff"])
    said("若把 2.2\\% 原样搬来，缺口是 $+2.00$\\%，规则就成了 5.10\\%，比实际高 1.84 个百分点", tr[0], last["yA"], last["ruleA"],
         r2["ruleA"] - r2["ff"])
    said("同一条规则，只因为趋势的增长率不同，建议就差了 1.7 个百分点", last["ruleA"] - last["ruleB"])
    # the pitfall
    has("t93_notmech", "need not be a mechanical formula", "requires judgment and cannot be done by computer")
    has("t93_include", "nominal income rule", "would not include pure discretionary policy")
    has("t93_scratch", "from scratch each period", "reasonably well-defined contingency plan")
    has("t93_systematic", "1990 Economic Report of the President")
    said("1990 年的《总统经济报告》不说“政策规则”，改说“系统的政策”", F["t93_systematic"][0])


def themodel(F, Y, Q):
    has("cgg_two", "IS curve that relates the output gap inversely to the real interest rate",
        "Phillips curve that relates inflation positively to the output gap")
    has("cgg_dev", "percent change in the price level from")
    has("cgg_dev2", "deviation from its long run level")
    said("他们的式 (2.1)—(2.4) 照录如下", 2.1, 2.4)
    has("cgg_iid", "i.i.d. random variables with zero mean")
    said("$\\rho_d$ 与 $\\rho_\\varepsilon$ 在 0 与 1 之间", *F["cgg_iid"])
    has("cgg_euler", "log-linearizing the consumption euler equation")
    has("cgg_euler2", "household's optimal saving decision")
    has("cgg_future", "current output depends on expected future output as well as the interest rate")
    has("cgg_smooth", "smooth consumption")
    has("cgg_ies", "intertemporal substitution of consumption")
    has("cgg_ies2", "intertemporal elasticity of substitution")
    has("cgg_demand", "demand shock")
    has("cgg_iterate", "expected future paths of these two variables")
    has("cgg_iterate2", "expected as well as current policy actions affects aggregate demand")
    has("cgg_noinertia", "no arbitrary inertia or lagged dependence")
    has("cgg_costpush", "cost push")
    has("cgg_costpush2", "expected marginal costs")
    has("cgg_independent", "independently of movement in excess demand", "as appears present in the data")
    has("cgg_instrument", "nominal interest rate as the instrument of monetary policy", "money supply aggregate")
    has("cgg_nomoney", "not necessary to specify a money market")
    say("本书取泰勒式的规则 $i_t=\\gamma_\\pi\\pi_t+\\gamma_y y_t$")
    gpi, gy = taylor_coefficients()
    assert (gpi, gy) == VARIANTS["taylor"]
    said("泰勒的系数换算过来是 $\\gamma_\\pi=1.5$，$\\gamma_y=0.5/4=0.125$", gpi, F["t93_eq1"][0], ANNUAL, gy)
    # the parameters of Chapter 54
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import check_ch54 as C54                                                       # noqa: PLC0415
    assert C54.beta() == BETA and round(C54.slope(C54.eta_euro(), 0.3), 3) == PHI
    said("参数沿用\\chref{ch:newkeynesian}：$\\beta=0.99$，$\\phi$ 取\\exref{ex:nk-calvo}里欧元区 $h=0.3$ 的值 0.075", BETA,
         0.3, PHI)
    said("$\\sigma$ 取 1，两个冲击的持续性都取 0.5，即每季减半", SIGMA, RHO)
    v = dist_version("linearsolve").split(".")
    said("模型用 linearsolve（3.6.3 版）求解", float(f"{v[0]}.{v[1]}"), float(v[2]))
    r = irf(gpi, gy)
    d, e = r["e_d"], r["e_e"]
    said("需求冲击使第 1 季的 $d$ 高出 1，即产出的 1\\%", 1, D_SHOCK, D_SHOCK)
    said("产出当季高 1.3\\%，通胀高 0.8 个百分点", d["y"][1], d["pi"][1])
    said("规则把名义利率提高 1.8 个百分点，实际利率提高 1.4 个百分点", d["i"][1], d["real"][1])
    for col in ("y", "pi", "i"):
        v = d[col].to_numpy()
        assert np.allclose(v[2:8] / v[1:7], RHO), col
    say("此后各项每季减半")
    said("成本冲击使第 1 季的 $\\varepsilon$ 高出 0.25，按年率是 1 个百分点", 1, E_SHOCK, ANNUAL * E_SHOCK)
    said("通胀高 1.6 个百分点，产出却低 0.6\\%，名义利率提高 2.1 个百分点", e["pi"][1], e["y"][1], e["i"][1])
    assert e["y"][1] < 0 < e["real"][1]
    said("冲击过去以后，价格水平停在比原来高 0.8\\% 的地方", e["P"].iloc[-1])
    late = irf(gpi, gy, 80)
    assert abs(late["e_e"]["P"].iloc[-1] - e["P"].iloc[-1]) < 1e-3 and late["e_e"]["P"].iloc[-1] > 0.79
    # the table
    said("规则 & \\multicolumn{2}{c}{需求冲击（$d$ 高 1）} & \\multicolumn{2}{c}{成本冲击（年率 1 个百分点）}", 2, D_SHOCK, 2,
         ANNUAL * E_SHOCK)
    rows = {"taylor": "泰勒：$\\gamma_\\pi=1.5$，$\\gamma_y=0.125$ & ", "gpi3": "$\\gamma_\\pi=3$ & ",
            "gpi10": "$\\gamma_\\pi=10$ & ", "gy": "$\\gamma_y=0.25$ & "}
    for k, (gp, gyy) in VARIANTS.items():
        im = impact(gp, gyy)
        cells = f"{im['dy']:.2f} & {im['dpi']:.2f} & ${im['ey']:.2f}$ & {im['epi']:.2f} \\\\"
        line = rows[k] + cells
        lead = [gp, gyy] if k == "taylor" else [gp] if k.startswith("gpi") else [gyy]
        said(line, *lead, im["dy"], im["dpi"], im["ey"], im["epi"])
    said("一期一个季度，$\\beta=0.99$，$\\phi=0.075$，$\\sigma=1$，$\\rho_d=\\rho_\\varepsilon=0.5$；未注明的系数同泰勒", BETA, PHI,
         SIGMA, RHO)
    said("按 Clarida、Galí 与 Gertler 的式 (2.1)—(2.4)", 2.1, 2.4)
    T0, P3, P10, GY = (impact(*VARIANTS[k]) for k in ("taylor", "gpi3", "gpi10", "gy"))
    # 对通胀回应更强: under the demand shock both smaller; under the cost shock π smaller, the fall of y larger
    assert P10["dy"] < P3["dy"] < T0["dy"] and P10["dpi"] < P3["dpi"] < T0["dpi"]
    assert P10["epi"] < P3["epi"] < T0["epi"] and P10["ey"] < P3["ey"] < T0["ey"] < 0
    say("对通胀回应得更强，需求冲击下产出与通胀都更稳，成本冲击下通胀更稳，产出却更不稳（本书的计算）")
    # 对缺口回应更强: under the demand shock both smaller too; under the cost shock y steadier, π less steady
    assert GY["dy"] < T0["dy"] and GY["dpi"] < T0["dpi"] and T0["ey"] < GY["ey"] < 0 and GY["epi"] > T0["epi"]
    say("对缺口回应得更强，需求冲击下两者也都更稳，成本冲击下却是产出更稳，通胀更不稳（本书的计算）")
    # the compare box: the direction cells from the signs
    word = {True: "上升", False: "下降"}
    steady = {True: "更稳", False: "更不稳"}
    say(f"\\cmprow{{产出缺口}}{{{word[d['y'][1] > 0]}（本书的计算）}}{{{word[e['y'][1] > 0]}（本书的计算）}}")
    say(f"\\cmprow{{通胀}}{{{word[d['pi'][1] > 0]}（本书的计算）}}{{{word[e['pi'][1] > 0]}（本书的计算）}}")
    say(f"\\cmprow{{实际利率}}{{{word[d['real'][1] > 0]}（本书的计算）}}{{{word[e['real'][1] > 0]}（本书的计算）}}")
    both = P3["dy"] < T0["dy"] and P3["dpi"] < T0["dpi"]
    assert both
    say(f"\\cmprow{{对通胀回应更强}}{{产出与通胀都{steady[both]}（本书的计算）}}"
        f"{{通胀{steady[P3['epi'] < T0['epi']]}，产出{steady[abs(P3['ey']) < abs(T0['ey'])]}（本书的计算）}}")
    said("\\cmprow{冲击过后的价格水平}{高 0.38\\%（本书的计算）}{高 0.80\\%（本书的计算）}", d["P"].iloc[-1], e["P"].iloc[-1])
    assert d["P"].iloc[-1] > 0 and e["P"].iloc[-1] > 0
    # the deeper box
    cf = closed(gpi, gy)
    formula("代入式~\\eqref{eq:consensus-pc}，$b=\\phi a/(1-\\beta\\rho)$")
    said("$a=1.293$，成本冲击下 $\\pi_t=1.6\\,\\varepsilon_t$，$y_t=-2.56\\,\\varepsilon_t$", cf["a"], cf["pe"], cf["ye"])
    assert np.isclose(cf["a"], d["y"][1]) and np.isclose(cf["pe"] * E_SHOCK, e["pi"][1] / ANNUAL)
    assert np.isclose(cf["ye"] * E_SHOCK, e["y"][1])
    # the figure's caption
    said("(a) 需求冲击，第 1 季 $d$ 高 1；(b) 成本冲击，第 1 季 $\\varepsilon$ 按年率高 1 个百分点", 1, D_SHOCK, 1,
         ANNUAL * E_SHOCK)


def oil(F, Y, Q):
    k = F["t93_kuwait"]
    said("\\begin{case}{美国 · 1990 · 油价冲击}", k[1])
    has("t93_kuwait", "Iraq invaded Kuwait on August 2, 1990")
    has("t93_43", "Iraq and Kuwait had together been producing 4.3 million barrels of oil a day", "Saudi Arabia")
    said("1990 年 8 月 2 日伊拉克入侵科威特，两国原来每天产油 430 万桶", k[1], month("t93_kuwait", "August"), k[0],
         100 * F["t93_43"][0])
    o = F["t93_oil"]
    has("t93_oil", "at the end of July", "on August 6", "in mid-October", "$17 in July to $36 in October")
    jul, aug, octo = month("t93_oil", "July"), month("t93_oil", "August"), month("t93_oil", "October")
    said("油价从 7 月底每桶 21 美元涨到 8 月 6 日的 28 美元，10 月中旬达到 46 美元的高点；月平均价从 7 月的 17 美元涨到 10 月的 36 美元",
         jul, o[0], aug, o[2], o[1], octo, o[3], jul, o[4], octo, o[5])
    has("t93_cea", "one-year temporary increase in oil prices of 50 percent")
    has("t93_cea2", "(GDP deflator)", "real output to fall by about the same amount")
    said("油价暂时上涨 50\\%、为期一年，可能使价格水平（GDP 平减指数）暂时上升约 1\\%", F["t93_cea"][0], F["t93_cea2"][0])
    has("t93_literal", "Taken literally, equation 1", "price level would rise more than real output would fall")
    said("照字面理解式 (1)，利率目标该比没有冲击时高", F["t93_eq1"][4])
    has("t93_temp", "temporary and would soon disappear")
    fu = F["t93_futures"]
    has("t93_futures", "doubled by mid-October", "December 1991 futures price rose only about $4")
    said("现货价到 10 月中旬翻了一番，1991 年 12 月交割的期货只涨了约 4 美元，现货涨了 25 美元", octo, fu[0],
         month("t93_futures", "December"), fu[1], fu[2])
    has("t93_despite", "despite the literal interpretation of equation 1", "deviation from the policy rule")
    said("尽管照式 (1) 的字面应当加息", F["t93_despite"][0])
    has("t93_most", "not viewed as requiring shortterm changes in monetary policies")
    has("t93_without", "path that would have occurred without the oil-price shock")
    has("t93_cred", "credibility of economic policies that had been built up in the 1980s")
    said("1980 年代积累起来的可信度应当保住", 1980)
    said("\\chref{ch:oil}的式~\\eqref{eq:oil-choice}算的是 1970 年代的账", 1970)


def principle(F, Y, Q):
    has("wd_date", "The Taylor Rule and Optimal Monetary Policy Michael Woodford")
    assert year_of("woodford2001_55", r"manuscript of January (\d{4})") == Y["cr_woodford2001"]
    has("loc_sargent", "1943")
    has("wd_sw", "indeterminacy of the rational-expectations equilibrium price level")
    has("loc_wallace", "Wallace, Neil, 1939-")
    said("萨金特（Thomas J. Sargent，1943 年生）与华莱士（Neil Wallace，1939 年生）1975 年有一个著名的批评", F["loc_sargent"][0],
         F["loc_wallace"][0], F["wd_sw"][0])
    said("Woodford 2001 年回顾说，按这个批评", Y["cr_woodford2001"])
    has("wd_mccallum", "exogenous path for the short-term nominal interest rate", "endogenous state variable")
    said("McCallum 1981 年指出", F["wd_mccallum"][0])
    has("wd_feedback", "suffices to ensure determinacy")
    has("wd_unique", "φπ , φy ≥ 0", "if and only if")
    said("两个系数都不为负时，均衡唯一的充要条件是他的式 (2.5)", 2.5)
    say(WOODFORD_RULE)
    has("wd_def", "sustained increase in the inflation rate by k percent", "raised by more than k percent")
    has("wd_gap", "(1−β)/κ percent", "if and only if the coeffic")
    said("通胀每永久地高 1 个百分点，长期的平均缺口高 $(1-\\beta)/\\phi$ 个百分点；规则满足泰勒原则，当且仅当系数满足式 (2.5)", 1, 1,
         2.5)
    has("wd_classic", "regardless of the size of β and κ")
    said("泰勒的系数 $\\gamma_\\pi=1.5$、$\\gamma_y=0.5$ 不论 $\\beta$ 与 $\\phi$", *F["wd_classic"])
    for b in (0.9, 0.99, 0.999):
        for k in (0.01, 0.1, 1.0):
            assert F["wd_classic"][0] + (1 - b) / k * F["wd_classic"][1] > 1
    gpi, gy = taylor_coefficients()
    th = threshold(gy)
    said("式~\\eqref{eq:consensus-principle}要求 $\\gamma_\\pi$ 大于 0.9833", th)
    lo, hi = 0.983, 0.984
    assert lo < th < hi
    n_lo, n_hi = outside(lo, gy), outside(hi, gy)
    assert not solves(lo, gy) and solves(hi, gy)
    said("模不小于 1 的广义特征值就要与非前定的变量一样多（本书的解读）", 1)
    said("$\\gamma_\\pi=0.983$ 时这样的特征值只有 2 个，少于 3 个", lo, n_lo, len(VARS) - 2)
    said("$\\gamma_\\pi=0.984$ 时有 3 个，解是唯一的", hi, n_hi)
    has("wd_wicksell", "Wicksell's (1898)", '"cumulative process"')
    has("wd_spiral", "lower perceived real interest rate", "self-fulfillin")
    has("loc_wicksell", "Wicksell, Knut, 1851-1926")
    has("wd_exogenous", "exogenous target path for the nominal interest rate")
    has("wd_bullard", "condition (2.5) is also necessary and sufficient", "convergence of the learning dynamics")
    said("发现式 (2.5) 也是学习收敛到理性预期的充要条件", 2.5)
    has("cgg_result3", "nominal rates should rise sufficiently to increase real rates",
        "coefficient on expected inflation should exceed unity")
    said("Clarida、Galí 与 Gertler 把同一个道理列为他们的结果 3", F["cgg_result3"][0])
    said("最优规则里预期通胀的系数应大于 1", 1)
    has("cgg_fn79", "expected inflation a year ahead and the current output gap")
    has("cgg_estimate", "i_t = ρ i_{t-1} + (1 - ρ) i_t^* (7.3)")
    said("表~\\ref{tab:consensus-cgg}是他们的表 1", 1)
    t1 = F["cgg_t1"]
    assert t1[0] == 1                                                     # 'Table 1'
    pre, post = t1[1:7], t1[7:13]
    has("cgg_periods", "pre-Volcker (60:1-79:2)", "Volcker-Greenspan (79:3-96:4)")
    said(f"沃尔克以前（1960 年第 1 季—1979 年第 2 季） & {pre[0]:.2f}（{pre[3]:.2f}） & {pre[1]:.2f}（{pre[4]:.2f}） & "
         f"{pre[2]:.2f}（{pre[5]:.2f}）", 1960, 1, 1979, 2, pre[0], pre[3], pre[1], pre[4], pre[2], pre[5])
    said(f"沃尔克与格林斯潘（1979 年第 3 季—1996 年第 4 季） & {post[0]:.2f}（{post[3]:.2f}） & {post[1]:.2f}（{post[4]:.2f}） & "
         f"{post[2]:.2f}（{post[5]:.2f}）", 1979, 3, 1996, 4, *post[:1], post[3], post[1], post[4], post[2], post[5])
    has("cgg_gmm", "instrumental variables procedure based on Generalized Methods of Moments (GMM)")
    said("Clarida、Galí 与 Gertler（1999）的表 1，用广义矩方法估计", Y["cr_cgg1999"], 1)
    has("cgg_less", "significantly less than unity")
    has("cgg_accommodate", "accommodating increases in expected inflation")
    has("cgg_above", "post-1979 rule", "significantly above unity")
    assert pre[0] < 1 < post[0]
    said("沃尔克以前的通胀系数明显小于 1，说明那时的政策在迁就预期通胀的上升；1979 年以后的系数明显大于 1", 1, 1979, 1)
    has("loc_volcker", "born September 5, 1927")
    has("loc_volcker_obit", "Dec. 9, 2019")
    has("loc_greenspan_dates", "1926-2026")
    has("loc_greenspan", "13th chair of the Federal Reserve from 1987-2006")
    said("格林斯潘（Alan Greenspan，1926—2026）任主席的时期", *F["loc_greenspan_dates"])
    has("cgg_gap", "only responding to the output gap to the extent it had predictive power for inflation")
    has("cgg_real70s", "During most of the 1970s", "After 1979 it becomes positive")
    said("1970 年代的多数时候，事后的实际利率是零或负的，1979 年以后转为正", 1970, 1979)
    said("通胀的系数从 1 以下跳到 1 以上", 1, 1)


def design(F, Y, Q):
    has("ha_framework", "framework rather than a rigid set of rules")
    has("ha_elements", "main goal of monetary policy", "quantitative target for inflation", "inflation forecast",
        "Transparency", "Accountability")
    has("ha_constrained", "combines elements of both")
    say("它有五个要素")
    has("act_s11", "to maintain price stability", "subject to that, to support the economic policy",
        "objectives for growth and employment")
    act = year_of("boe1998_55", r"Bank of England Act (\d{4})")
    said("英国 1997 年的设计逐条落实了这几点。1998 年的《英格兰银行法》第 11 条规定", 1997, act, F["act_s11"][0])
    has("qb_nine", "the Governor, the Deputy Governor, a second Deputy Governor")
    has("qb_vote", "casting vote")
    six = F["qb_nine"][0]
    said("货币政策委员会有 9 名委员：行长、两名副行长与另外 6 人", 1 + 2 + six, six)
    has("qb_internal", "appointed by the Governor, after consultation with the Chancellor")
    has("qb_external", "appointed by the Chancellor", "recognised experts in their field")
    two, four = F["qb_internal"][0], F["qb_external"][0]
    assert two + four == six and F["qb_internal"][1] == F["qb_external"][1] == 3
    said("6 人里，2 名由行长征询财政大臣以后任命", six, two)
    said("4 名由财政大臣任命，是各自领域公认的专家，任期都是三年", four)
    has("qb_treasury", "may contribute to the discussion, but has no vote")
    has("qb_override", "extreme economic circumstances", "national interest", "limited period",
        "subordinate legislation approved by Parliament")
    has("qb_votes", "how each member voted", "voted against the majority decision")
    said("旧目标是“2.5\\% 或更低”", F["qb_old"][0])
    has("qb_ceiling", "published on 13 June", "setting a ce")
    said("英国财政部在 6 月 13 日的说明里说", month("qb_ceiling", "June"), F["qb_ceiling"][0])
    has("qb_mid", "mid-point")
    has("qb_even", "even chance", "two-year forecast horizon")
    said("英格兰银行要一贯地以 2.5\\% 为中点，风险平衡时，两年预测期末通胀高于与低于 2.5\\% 的机会应当各半", F["qb_mid"][0],
         F["qb_even"][0])
    has("qb_trigger", "not to be seen as a target range", "trigger points for a letter")
    said("偏离 1 个百分点只是写公开信的触发点", F["qb_trigger"][0])
    has("qb_success", "on average over time")
    said("衡量成败，看的是长期平均离 2.5\\% 有多近", F["qb_success"][0])
    # the compare box
    m_ = F["mp_oct8"]
    said("\\begin{compare}{英格兰银行独立以前与以后}{1992 年 10 月—1997 年 5 月}{1997 年 5 月以后}", m_[1],
         month("mp_oct8", "October"), F["mp_lacked"][0], month("mp_lacked", "May"), F["mp_lacked"][0], 5)
    has("mp_rpix", "RPIX was to remain in a range of 1 to 4 percent")
    has("mp_point", "point target of 2.5 percent")
    has("qb_old", "2.5% or less")
    said("\\cmprow{目标}{RPIX 每年 1\\%—4\\%，后来是 2.5\\% 的点目标，写作“2.5\\% 或更低”", *F["mp_rpix"], F["mp_point"][0],
         F["qb_old"][0])
    has("qb_mid", "mid-point")
    said("{RPIX 2.5\\%，对称，偏离 1 个百分点写公开信", F["qb_12june"][1], F["qb_letter"][0])
    say("财政大臣，在与行长的月度会议上定；英格兰银行只提供建议与信息")
    has("mp_meeting", "monthly meeting between the Chancellor and the Governor to set monetary policy was formalized")
    has("mp_advice", "remains that of advice and information")
    has("mp_minutes", "since April 1994", "prior lag of thirty years with one of six weeks")
    said("\\cmprow{纪要}{1994 年 4 月起公布，滞后从三十年缩短到六周", F["mp_minutes"][0], month("mp_minutes", "April"))
    assert F["mp_minutes"][1:] == [30, 6]
    has("qb_statutory", "statutory requirement")
    # Hammond's comparison
    has("ha_compare", "inflation-targeting frameworks in place in all 27")
    said("Hammond 比较了 27 个国家的设计", F["ha_compare"][0])
    has("ha_operational", "operational independence")
    said("所有 27 家中央银行都有操作上的独立", F["ha_operational"][0])
    h = F["ha_15"]
    has("ha_15", "jointly determined by the government and central bank", "Norway, South Africa and the United Kingdom")
    assert h[0] + h[2] + h[3] == h[1] == F["ha_27"][1]
    said("目标多数由政府与中央银行共同决定，有 15 家，9 家由中央银行自己定，挪威、南非与英国 3 家由政府定", h[0], h[2], h[3])
    has("ha_cpi", "consumer prices index (CPI)", "headline rather than the core measure")
    said("27 家都用消费物价指数", F["ha_cpi"][0])
    has("ha_19", "medium term", "two years or more")
    said("目标在 3\\% 及以下的 19 个国家，期限大多是中期", F["ha_19"][1], F["ha_19"][0])
    has("ha_medium", "anchoring inflation expectations", "short-term divergences from the target")
    has("ha_zero", "New Keynesian paradigm", "Friedman Rule")
    has("ha_positive", "positive targets")
    has("loc_friedman", "Friedman, Milton, 1912-2006")
    has("ha_bias", "overstate actual inflation")
    said("测得的通胀往往把真实的通胀高估约 0.5 个百分点", F["ha_bias"][0])
    has("ha_zlb", "zero lower bound")
    has("ha_deflation", "costs of deflation are greater than the costs of inflation")
    has("ha_13", "Industrialised countries")
    said("工业化国家的目标都在 1\\% 与 3\\% 之间", *F["ha_13"])
    # the FOMC
    has("fomc_date", "Federal Reserve issues FOMC statement of longer-run goals and policy strategy")
    fd = F["fomc_date"]
    said("2012 年 1 月 25 日，联邦公开市场委员会发表关于长期目标与政策策略的声明", fd[1], month("fomc_date", "January"), fd[0])
    has("fomc_mp", "primarily determined by monetary policy")
    has("fomc_2pct", "price index for personal consumption expenditures", "most consistent over the longer run")
    said("2\\% 的通胀与联邦储备的法定使命在长期里最为一致", F["fomc_2pct"][0])
    has("fomc_employment", "largely determined by nonmonetary factors")
    has("fomc_nofixed", "not be appropriate to specify a fixed goal for employment")
    has("fomc_balanced", "balanced approach")
    # strict and flexible
    has("ha_loss", "sum of the square of inflation deviations from target and a weight times the square of the output")
    has("ha_weights", "establish credibility", "greater weight will be put on stabilising inflation")
    has("cgg_result2", "extreme inflation targeting", "gradual convergence of inflation is optimal")
    has("cgg_costdiff", "absent in the Goodfriend-King paradigm", "Svensson and Ball frameworks")
    S, T0 = impact(STRICT, VARIANTS["taylor"][1]), impact(*VARIANTS["taylor"])
    assert abs(S["epi"]) < 0.1 and abs(S["dy"]) < 0.1 and abs(S["dpi"]) < 0.1
    said("\\cmprow{在本章的模型里，$\\gamma_\\pi=100$}{成本冲击下通胀几乎不动，产出降 3.2\\%（本书的计算）}"
         "{泰勒的系数下通胀高 1.6 个百分点，产出降 0.64\\%（本书的计算）}", STRICT, S["ey"], T0["epi"], T0["ey"])
    word = {True: "上升", False: "下降"}
    assert T0["dy"] > 0 and T0["dpi"] > 0
    say(f"\\cmprow{{需求冲击下}}{{通胀与产出都几乎不动（本书的计算）}}{{两者都{word[T0['dy'] > 0 and T0['dpi'] > 0]}（本书的计算）}}")


def chile(F, Y, Q):
    said("\\begin{case}{智利 · 1990—1999 · 两个名义锚}", F["pc_outcome"][1], F["pc_outcome"][3])
    has("pc_ecla", "Economic Commission for Latin America and the Caribbean (ECLAC)")
    has("pc_second", "second country in the world", "first developing country")
    said("智利 1991 年成为继新西兰（1989）之后世界上第二个", *F["pc_second"])
    has("pc_sept1990", "first target range was announced in September 1990")
    p = F["pc_1520"]
    said("第一个目标区间 1990 年 9 月宣布，1991 年的目标是 15\\% 到 20\\%", F["pc_sept1990"][0],
         month("pc_sept1990", "September"), p[0], p[1], p[2])
    has("pc_points", "gradual annual inflation target ranges", "point targets thereafter")
    said("此后中央银行把目标区间平均每年降低 1.5 个百分点，到 1996 年都是区间", p[3], F["pc_points"][1])
    has("pc_hard", "official inflation projections", "hard targets three years after")
    assert "Mishkin" in column("note")["pc_hard"]
    has("pc_two", "two nominal anchors")
    has("pc_incompat", "incompatible", "external sector considerations took precedence")
    o = F["pc_outcome"]
    has("pc_outcome", "undershooting", "first recession", "greater output and inflation volatility")
    said("通胀倒是从 1990 年的 27\\% 降到 1999 年的 3\\%", o[1], o[0], o[3], o[2])
    has("pc_outcome", "the first recession in the 1990's decade")
    said("出现了 1990 年代的第一次衰退", 1990)
    has("pc_1999", "float the exchange rate", "communication and accountability")
    said("1999 年智利让汇率浮动", F["pc_1999"][0])
    has("ha_chile", "Date IT adopted September 1999")
    has("ha_formal", "date of formal adoption", "implicit or informal inflation targeting")
    said("Hammond 把智利采用通胀目标制的时间记作 1999 年 9 月，又在图 1 的注里说明", F["ha_chile"][0],
         month("ha_chile", "September"), 1)
    w = wdi()
    said("智利的消费物价 1990 年涨了 26.0\\%，1999 年涨 3.3\\%", 1990, w.loc[1990, "CHL"], 1999, w.loc[1999, "CHL"])
    has("pc_noconsensus", "no consensus in the literature", "favorable international and domestic context")
    has("pc_eleven", "Latin American economies", "from two to one digit in the 1990s")
    said("拉美另有 11 个经济体在 1990 年代把通胀从两位数降到一位数", F["pc_eleven"][0], 1990)


def test(F, Y, Q):
    has("sp_spurious", "countries that desire lower inflation rates are also likely to adopt more independent")
    has("sp_natural", "changed markedly on May 6", '"natural experiment"')
    said("英国公众对通胀的态度不大可能在 5 月 6 日那天突然改变", month("sp_natural", "May"), 6)
    s = F["sp_window"]
    has("sp_window", "2016 bond pair", "2006 bond pair", "The 2001 bond pair", "two-week window")
    said("两周的窗口里，2016 年那一对国债的预期通胀降了 60 个基点（一个基点是百分点的百分之一）", 2016, s[0])
    said("（一个基点是百分点的百分之一），2006 年的降了 55 个基点，2001 年的降了 39 个基点", 2006, s[1], 2001, s[2])
    has("sp_emu", "European Monetary Union (EMU)", "greater independence to its central bank")
    has("sp_roll", "Roll panel", "instrument independence")
    said("1993 年的 Roll 小组也主张中央银行有工具的独立", F["sp_roll"][0])
    has("sp_25bp", "on the same day the Chancellor announced an increase of 25 basis points")
    has("sp_expected", "at least 25 basis points")
    said("同一天利率还提高了 25 个基点", F["sp_25bp"][0])
    assert F["sp_expected"][0] == F["sp_25bp"][0]
    has("sp_market", "lower average rates of future inflation")
    has("sp_conclusion", "announcements of institutional changes alone do matter")
    w = wdi()
    said("新西兰的通胀 1987 年是 15.7\\%，1989 年已降到 5.7\\%，这年 12 月采用了目标（本书的核对）", 1987, w.loc[1987, "NZL"],
         1989, w.loc[1989, "NZL"], month("ha_nz", "December"))
    assert F["ha_nz"][0] == 1989
    calm = w.loc[CALM[0]:CALM[1], list(EARLY)]
    said("1994—2007 年，新西兰、加拿大、英国与瑞典的年通胀都在 $-0.3\\%$ 与 3.8\\% 之间", *CALM, calm.min().min(),
         calm.max().max())
    assert calm.min().min() < 0
    has("ha_alreadylow", "already low (and indeed negative in Peru)")
    has("ha_anchor", "may not be the optimal monetary policy regime for bringing inflation down",
        "anchoring inflation expectations")
    said("（1985—2007 年，\\%）", 1985, 2007)
    said("（瑞典取宣布的 1993 年 1 月）", F["ha_sweden"][0], month("ha_sweden", "January"))
    said("智利另标出 1990 年 9 月宣布的第一个目标区间", F["pc_sept1990"][0], month("pc_sept1990", "September"))


def debate(F, Y, Q):
    has("ha_studies", "comparing the performance of inflation-targeting central banks")
    has("ha_ball", "history of high inflation before the 1990s", "larger degree of disinfla")
    said("Ball 与 Sheridan（2003）发现，1990 年代以前通胀高的 OECD 国家后来降得更多", F["ha_ball"][0], 1990)
    has("ha_hyvonen", "at least partly contributed to inflation convergence in the 1990s")
    said("Hyvonen（2004）扩展了他们的分析，发现采用通胀目标制至少部分地促成了 1990 年代的通胀收敛", F["ha_hyvonen"][0], 1990)
    has("ha_vega", "reduce the level and volatility of inflation")
    said("Vega 与 Winkelried（2005）发现", F["ha_vega"][0])
    has("ha_imf", "lower inflation, lower inflation expectations and lower inflation volatility")
    has("ha_notconclusive", "not conclusive", "anchor inflation expectations")
    has("ha_endog", "endogeneity", "wider process of political and economic reform")
    has("ha_reform", "statutory independence to the central bank", "better fiscal policies")
    has("ha_broader", "improved economic policymaking in a broader sense")
    has("t93_notyet", "not yet become a common way to think about policy in practice", "follow policy rules mechanically")
    has("t93_several", "temporary or permanent", "several measures of prices")
    has("t93_futuresmkt", "futures markets, the term structure of interest rates, surveys")
    has("or_title", "Board of Governors of the Federal Reserve System December 1997")
    said("Orphanides 1997 年 12 月指出了另一个问题", F["or_title"][0], month("or_title", "December"))
    has("or_known", "not known with any accuracy until much later", "could have actually followed")
    has("or_realtime", "real-time policy recommendations differ considerably")
    has("or_table2", "Descriptive Statistics of Taylor's Rule")
    has("or_shown", "statistics shown in table 2")
    tb = F["or_table2"]
    assert tb[0] == F["or_shown"][0]
    said("他算出，1987—1992 年两者之差的标准差是 58 个基点，最大接近 200 个基点", tb[1], tb[3], *F["or_58"])
    o = F["or_68"]
    has("or_68", "real-time data", "quarterly change in the federal funds rate")
    said("用实时数据算的规则与实际的联邦基金利率之差，标准差是 68 个基点；这段时间联邦基金利率每季变化的标准差只有 54 个基点", o[1], o[2])
    assert o[2] < o[1]
    has("or_naive", "naively specified that the rate would stay unchanged")
    last = taylor_frame().loc[Q1]
    said("本书用今天的数据重算，照泰勒的去趋势办法，1992 年第 3 季的规则与实际几乎吻合", Q1.year, Q1.quarter)
    assert abs(last["ruleB"] - last["ff"]) < 0.2                               # Taylor's method: nearly equal
    said("把 2.2\\% 原样搬来，规则就比实际高 1.8 个百分点（本书的计算）", F["t93_trend"][0], last["ruleA"] - last["ff"])
    has("or_accumulate", "simple rules achieves good results in simulated models")
    has("cgg_above", "post-1979 rule", "significantly above unity")
    said("Clarida、Galí 与 Gertler 估计，1979 年以后的通胀系数明显大于 1，按这个估计，那以后的政策大体合乎泰勒原则（本书的解读）",
         1979, 1)


def deeper(F, Y, Q):
    has("pc_jan1991", "Chile adopted an inflation targeting monetary policy strategy in January 1991")
    assert column("note")["pc_sept1990"] == "footnote 21"
    said("Pérez Caldentey 在正文里说智利 1991 年 1 月采用，又在脚注里说第一个目标区间 1990 年 9 月宣布", F["pc_jan1991"][0],
         month("pc_jan1991", "January"), F["pc_sept1990"][0], month("pc_sept1990", "September"))
    said("Hammond 记作 1999 年 9 月，指正式采用", F["ha_chile"][0], month("ha_chile", "September"))
    said("本书的图标出 1990 年 9 月与 1999 年 9 月", F["pc_sept1990"][0], 9, F["ha_chile"][0], 9)
    said("泰勒说 1987 年股灾以后有一次明显的偏离", F["t93_fig1"][0])
    said("他用的是 1993 年 1 月可得的数据", F["or_vintage"][0], 1)
    w = F["wd_11"]
    has("wd_11", "it = .04 + 1.5(πt − .02) + .5(yt − ȳt ),")
    said("Woodford 把泰勒规则按小数写成 $i_t=0.04+1.5\\,(\\pi_t-0.02)+0.5\\,(y_t-\\bar y_t)$，他的 $y_t-\\bar y_t$ 就是泰勒的缺口，这与泰勒的式 (1) 相同", *w,
         F["t93_eq1"][4])
    said("Woodford 的论文本书用的是作者网站上 2001 年 1 月的稿本", year_of("woodford2001_55", r"January (\d{4})"), 1)
    assert "manuscript of January 2001" in version("woodford2001_55")
    assert "Working Paper 98-5" in version("gk1998_55") and "only the abstract on PDF p. 2 is used" in version("gk1998_55")


def legacy(F, Y, Q):
    has("ha_zlb", "operational importance in the global economic slowdown experienced in 2008-09")
    said("这一点在 2008—2009 年的全球经济放缓里有了操作上的意义", F["ha_zlb"][0], 2009)
    e = irf(*VARIANTS["taylor"])["e_e"]
    said("按本章的模型，一次成本冲击过去以后，价格水平停在高 0.8\\% 的地方", e["P"].iloc[-1])
    said("\\chref{ch:alternatives}讲过瑞典 1931 年的物价水平目标", 1931)
    said("泰勒对 1990 年油价冲击的论证是，暂时的油价冲击不该引起加息", F["t93_kuwait"][1])
    said("2021—2023 年的通胀起初被不少人判断为暂时的", 2021, 2023)
    said("泰勒规则里的 $r^{*}$ 取 2\\%，他的理由是它接近趋势增长率", F["t93_equil"][0])
    has("cgg_abstract", "abstract from investment and capital accumulation")
    said("2008 年的危机让人重新看信用的摩擦", 2008)


def takeaways(F, Y, Q):
    said("通胀目标制起于 1989 年 12 月的新西兰", F["ha_nz"][0], 12)
    said("到 2012 年初，约 27 家中央银行实行完全的通胀目标制", *F["ha_27"])
    e = F["t93_eq1"]
    said("泰勒（1993）的规则是 $i=r^{*}+\\pi+0.5(\\pi-\\bar\\pi)+0.5y$，$r^{*}=\\bar\\pi=2$", Y["cr_taylor1993"], e[1], e[0],
         e[3])
    said("泰勒说它与 1987—1992 年实际的联邦基金利率吻合得出奇地好", 1987, 1992)
    assert fit("ruleB")[1] - fit("ruleA")[1] > 0.1 and last_gap(taylor_frame()) > 1.5
    f = taylor_frame()
    said("照他的去趋势办法用今天的数据重算，规则的起落仍与实际大体一致，只是平均低 0.9 个百分点。",
         -float((f["ruleB"] - f["ff"]).mean()))
    formula("在这个模型里它就是均衡唯一的条件 $\\gamma_\\pi+(1-\\beta)\\gamma_y/\\phi>1$")
    said("美国的估计里，沃尔克以前的通胀系数小于 1，以后大于 1", 1, 1)


def selfcheck(F, Y, Q):
    said("按泰勒的式 (1)，通胀是 4\\%、缺口是 $-1\\%$ 时", F["t93_eq1"][4], 4, 1)
    p, y = 4.0, -1.0
    e = F["t93_eq1"]
    i = p + e[0] * y + e[1] * (p - e[2]) + e[3]
    said("\\item $i=4+2+0.5\\times2+0.5\\times(-1)=6.5$，即 6.5\\%；按泰勒的写法，实际利率是 $6.5-4=2.5$\\%", p, e[3], e[1],
         p - e[2], e[0], y, i, i, i, p, i - p)
    gpi, gy = taylor_coefficients()
    said("季度模型里 $\\beta=0.99$、$\\phi=0.075$、$\\gamma_y=0.125$", BETA, PHI, gy)
    formula("只看通胀、$\\gamma_y=0$ 时呢")
    said("\\item $1-(1-0.99)\\times0.125/0.075=0.9833$；$\\gamma_y=0$ 时要求 $\\gamma_\\pi>1$", 1, 1, BETA, gy, PHI,
         threshold(gy), SELF_GY0, threshold(SELF_GY0))
    said("英国 1997 年以前的目标是“2.5\\% 或更低”，以后是对称的 2.5\\%", 1997, F["qb_old"][0], F["qb_mid"][0])
    said("对称的目标要求高于与低于 2.5\\% 的机会各半", F["qb_even"][0])
    said("Spiegel 为什么说 1997 年 5 月 6 日的宣布是一个自然实验", 1997, 5, 6)


def ending(F, Y, Q):
    said("泰勒把 2\\% 的均衡实际利率与 2.2\\% 的趋势增长相比", *F["t93_equil"])
    assert tex_text().rstrip().endswith("\\chref{ch:rbc}与这一章都把技术当作外来的。" + NEXT)
    assert f"\\guidequestion{{{NEXT}}}" in (ROOT / "zh" / "ch56_endogenous.tex").read_text(encoding="utf-8")


def figures_data() -> None:
    """What the figures and their captions assert of their data."""
    f = taylor_frame()
    assert len(f) == 23 and f.notna().all().all()
    for k in ("e_d", "e_e"):
        ir = irf(*VARIANTS["taylor"])[k]
        assert len(ir) == HORIZON and (ir["pi"][1:] > 0).all() and (ir["i"][1:] > 0).all()
    w = wdi()
    ad = adoptions()
    assert ad["SWE"] == (1993, 1) and ad["NZL"] == (1989, 12) and ad["CHL_range"] == (1990, 9)
    assert all(1985 <= y <= 2007 for y, _ in ad.values())
    print(f"ok the data of the figures: {len(f)} quarters of Taylor's rule, two paths of {HORIZON} quarters, "
          f"{w.shape[1]} countries x {w.shape[0]} years")


# ---------------------------------------------------------------------------------------------------
# 5. The book
# the life dates other chapters give (checked there against their records): words, chapter
OTHER_LIVES = [("Thomas J. Sargent，1943 年生", "ch48_ratex"),
               ("Neil Wallace，1939 年生", "ch48_ratex"),
               ("John B. Taylor，1946 年生", "ch54_newkeynesian"),
               ("Knut Wicksell，1851—1926", "ch25_wicksell"),
               ("Paul A. Volcker，1927—2019", "ch46_floating"),
               ("Milton Friedman，1912—2006", "ch44_naturalrate")]
# what other chapters tell: (words of this chapter, chapter where it is told, words there)
EVENTS = [("\\chref{ch:credibility}讲过新西兰的《政策目标协议》", "ch49_credibility", "政策目标协议"),
          ("\\chref{ch:alternatives}里瑞典 1931 年的物价水平目标", "ch30_alternatives", "解释瑞典 1931 年后的价格水平目标"),
          ("\\chref{ch:monetarism}讲过货币目标的兴衰", "ch45_monetarism", "解释货币需求不稳定为什么让各国最终放弃货币目标制"),
          ("\\chref{ch:rbc}讲的就是这样的模型", "ch53_rbc", "\\label{ch:rbc}"),
          ("\\chref{ch:wicksell}里维克塞尔的规则只看物价", "ch25_wicksell", "物价涨就提高利率，物价跌就降低利率"),
          ("就是\\chref{ch:newkeynesian}的式~\\eqref{eq:nk-nkpc}加上一个扰动", "ch54_newkeynesian",
           "\\pi_t=\\beta\\,\\E_t\\pi_{t+1}+\\phi\\,y_t ,"),
          ("\\chref{ch:oil}的式~\\eqref{eq:oil-curve}里也有一个 $\\varepsilon_t$，那里的预期是适应性的", "ch47_oil",
           "供给冲击把物价水平抬高一截，适应性预期把这一截带进下一年的通胀"),
          ("\\chref{ch:ratex}用的是货币供给的规则", "ch48_ratex", "最优的货币供给规则"),
          ("$\\phi$ 取\\exref{ex:nk-calvo}里欧元区 $h=0.3$ 的值 0.075", "ch54_newkeynesian", "欧元区 $h=0.3$ 时 $\\phi=0.075$"),
          ("与上一章相同", "ch54_newkeynesian", "本书用 linearsolve（3.6.3 版）求解同一个模型"),
          ("\\chref{ch:oil}的式~\\eqref{eq:oil-choice}算的是 1970 年代的账", "ch47_oil",
           "用总供给冲击分析 1973 年与 1979 年的油价冲击"),
          ("迁就的通胀会留下来", "ch47_oil", "要么多失业，要么让通胀永久升"),
          ("\\chref{ch:prices}说过，名义利率的调整要大于通胀的变化，实际利率才朝正确的方向走。", "ch03_prices",
           "泰勒原则要求名义利率的调整幅度大于通胀的变化，使实际利率朝正确的方向走"),
          ("这是\\chref{ch:prices}留下的一个题目", "ch03_prices", "\\chref{ch:consensus}"),
          ("\\chref{ch:wicksell}的累积过程", "ch25_wicksell", "推导维克塞尔（1898）的累积过程"),
          ("\\chref{ch:credibility}讲的沃尔克反通胀", "ch49_credibility", "Paul A. Volcker，1927—2019"),
          ("维克塞尔的规则看的却是物价的水平", "ch25_wicksell", "利率的变化正比于物价\\emph{水平}的变化"),
          ("零利率下限附近要不要补回过去的不足，又是\\chref{ch:zlb}的题目", "ch25_wicksell", "见\\chref{ch:consensus}与\\chref{ch:zlb}"),
          ("2021—2023 年的通胀", "ch74_inflation21", "\\chapter{2021—2023 年通胀}"),
          ("这个判断为什么出错，是\\chref{ch:inflation21}的问题", "ch74_inflation21", "这一判断为什么出错"),
          ("供给冲击频繁时看穿冲击要什么条件，留给\\chref{ch:fragmentation}", "ch78_fragmentation",
           "供给冲击频繁时，货币政策“看穿冲击”的条件"),
          ("中性利率是维克塞尔的自然利率的后代，看不见，只能估计", "ch25_wicksell", "是同一个想法的后代"),
          ("它若下降，同一条规则就会建议过高的利率，\\chref{ch:stagnation}会讨论这一点", "ch70_stagnation",
           "讨论 $r^{*}$ 及其不确定性"),
          ("2008 年的危机让人重新看信用的摩擦，\\chref{ch:gfc}与\\chref{ch:frictions}会讲到", "ch64_gfc", "\\chapter{2008 年金融危机}"),
          (NEXT, "ch56_endogenous", f"\\guidequestion{{{NEXT}}}")]
# the chapters this one names, and where their labels are
LATER = {"ch:newkeynesian": "ch54_newkeynesian", "ch:credibility": "ch49_credibility", "ch:alternatives": "ch30_alternatives",
         "ch:monetarism": "ch45_monetarism", "ch:rbc": "ch53_rbc", "ch:wicksell": "ch25_wicksell",
         "ch:oil": "ch47_oil", "ch:ratex": "ch48_ratex", "ch:prices": "ch03_prices", "ch:zlb": "ch66_zlb",
         "ch:inflation21": "ch74_inflation21", "ch:fragmentation": "ch78_fragmentation",
         "ch:stagnation": "ch70_stagnation", "ch:gfc": "ch64_gfc", "ch:frictions": "ch65_frictions"}
# the chapters that point here
POINTERS = ("ch03_prices", "ch25_wicksell", "ch54_newkeynesian", "ch74_inflation21")


def book(F, Q):
    """Life dates and what other chapters tell."""
    t = tex_text()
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
        assert re.search(r"\\(?:chref|ref|nameref)\{ch:consensus\}", chapter(ch)), ch
    for lab in ("eq:nk-nkpc", "eq:oil-curve", "eq:oil-choice", "ex:nk-calvo"):
        assert any(f"\\label{{{lab}}}" in chapter(c) for c in ("ch54_newkeynesian", "ch47_oil")), lab
    # the people of this chapter: each named once with the dates of the records, then by the Chinese name
    body = t[t.index("\\end{chapterguide}"):]
    for name, words in (("布朗", "布朗（Gordon Brown，1951 年生）"), ("泰勒", "泰勒（John B. Taylor，1946 年生）"),
                        ("萨金特", "萨金特（Thomas J. Sargent，1943 年生）"), ("华莱士", "华莱士（Neil Wallace，1939 年生）"), ("维克塞尔", "维克塞尔（Knut Wicksell，1851—1926）"),
                        ("沃尔克", "沃尔克（Paul A. Volcker，1927—2019）"), ("格林斯潘", "格林斯潘（Alan Greenspan，1926—2026）"),
                        ("弗里德曼", "弗里德曼（Milton Friedman，1912—2006）")):
        assert body.count(words) == 1, name
        first = min(body.index(name), body.index(words))
        assert first == body.index(words) or name in ("泰勒", "维克塞尔", "沃尔克", "格林斯潘"), name
    # 泰勒 and 维克塞尔 appear in pointers and 沃尔克 and 格林斯潘 in the rows of the table before their full names (as
    # in Chapter 54, the life dates come with the first sentence about the person)
    assert body.index("泰勒（John B. Taylor") < body.index("\\section{三方程模型}")
    COVERED.extend(["布朗（Gordon Brown，1951 年生）", "格林斯潘（Alan Greenspan，1926—2026）"])
    print(f"ok {len(OTHER_LIVES)} persons of other chapters, {len(EVENTS)} statements of other chapters, "
          f"{len(LATER)} other chapters named")


# the bibliography item of each document of the snapshot
ITEM_OF = {"taylor1993_55": "taylor1993", "cr_taylor1993_55": "taylor1993", "woodford2001_55": "woodford2001",
           "woodford2001img_55": "woodford2001", "cr_woodford2001_55": "woodford2001", "cgg1999_55": "cgg1999",
           "cr_cgg1999_55": "cgg1999", "gk1998_55": "gk1997", "cr_gk1997_55": "gk1997", "hammond2012_55": "hammond2012",
           "mp1997uk_55": "mp1997", "boeqb1997_55": "boeqb1997", "boe1998_55": "boeact1998", "fomc2012_55": "fomc2012",
           "frbsf1997_55": "spiegel1997", "orph1998_55": "orphanides1998", "pc2009_55": "perez2009",
           "loc_brown55": "loc55", "loc_greenspan55": "loc55"}
OWN = {"taylor1993", "woodford2001", "cgg1999", "gk1997", "hammond2012", "boeqb1997", "boeact1998", "fomc2012",
       "spiegel1997", "orphanides1998", "perez2009", "wdi55", "loc55"}
# the works of other chapters' blocks this chapter cites
OTHERS = {"mp1997", "bea53", "h15data", "king2000", "linearsolve", "loc44", "loc46", "loc48", "loc54"}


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
    """The bibliography block of Chapter 55, its items and all items of the bibliography."""
    bib = (ROOT / "references_zh.tex").read_text(encoding="utf-8")
    start = bib.index("% ---- 第 55 章")
    following = re.search(r"^% ---- 第 \d+ 章", bib[start + 1:], re.MULTILINE)
    end = start + 1 + following.start() if following else bib.index("\\end{thebibliography}")
    text = bib[start:end]
    assert bib.index("% ---- 第 54 章") < start
    items = {m_.group(1): m_.group(2) for m_ in re.finditer(r"\\bibitem\{([^}]+)\}(.*)", text)}
    allitems = {m_.group(1): m_.group(2) for m_ in re.finditer(r"\\bibitem\{([^}]+)\}(.*)", bib)}
    return text, items, allitems


def unescape(s: str) -> str:
    return re.sub(r"\\([$%&_#~])", r"\1", re.sub(r"\\url\{([^}]*)\}", r"\1", s)).replace("--", "-")


def witnesses(F, Q):
    """The licences and the bibliography block of the chapter."""
    m = meta()
    lic = m["license"]
    for words in ("no figure, chart or table of any source is reproduced as an image", "nothing is reprinted",
                  "bibliographic metadata", "no row quotes them", "Open Government Licence",
                  "written permission to reprint portions of articles"):
        assert words in lic, words
    assert "@" not in str(m)
    for name, rid in (("consensus_us", "bea_pd"), ("consensus_us", "frb_public"), ("consensus_wdi", "wdi_license")):
        assert f"row {rid} of" in load_snapshot(name)[1]["license"], (name, rid)
    has("bea_pd", "public domain")
    has("frb_public", "public domain")
    has("wdi_license", "CC BY-4.0")
    text, items, allitems = block()
    assert FETCH.replace("_", "\\_") in text or FETCH in text
    for n in ("consensus\\_facts", "consensus\\_us", "consensus\\_wdi"):
        assert n in allitems["wdi55"] + allitems["bea53"] + allitems["h15data"] + text, n
    assert f"共 {len(items)} 条" in text
    assert set(items) == OWN, sorted(set(items) ^ OWN)
    # every document is named by its URL and SHA-256
    for key, s in m["sources"].items():
        body = allitems[ITEM_OF[key]]
        assert unescape(s["url"]) in unescape(body), key
        assert s["sha256"] in body, key
    for name in (US, WDI):
        for key, s in load_snapshot(name)[1]["documents"].items():
            body = " ".join(allitems[k] for k in ("bea53", "h15data", "wdi55"))
            assert unescape(s["url"]) in unescape(body) and s["sha256"] in body, key
    assert {ITEM_OF[k] for k in m["sources"]} == (OWN - {"wdi55"}) | {"mp1997"}
    # the pages of each work, as the snapshot's rows have them
    for src, off in OFFSETS.items():
        sign = "+" if off > 0 else "−"
        cover = "封面与" if (_own()[_own()["file"] == src]["juan"] == TITLE_PAGE).any() else ""
        want = f"{cover}第 {printed(src)} 页（PDF 第 {pdf(src)} 页；印刷页码 = PDF 页码 {sign} {abs(off)}）"
        assert want in allitems[ITEM_OF[src]], (src, want)
    assert "第 55 章另用 Part VI, United Kingdom" in allitems["mp1997"]
    assert "第 55 章另用" in allitems["bea53"] and "A191RD" in allitems["bea53"]
    assert "第 55 章另用" in allitems["h15data"] and "RIFSPFF\\_N.M" in allitems["h15data"]
    for src in BY_PDF_PAGE:
        assert f"PDF 第 {pdf(src)} 页" in allitems[ITEM_OF[src]] or src == "woodford2001img_55", (src, pdf(src))
    # the titles of the works as the documents print them, and the published data of the articles
    for key, words in (("taylor1993_55", "Discretion versus Policy Rules in Practice"),
                       ("woodford2001_55", "The Taylor Rule and Optimal Monetary Policy"),
                       ("cgg1999_55", "The Science of Monetary Policy: A New Keynesian Perspective"),
                       ("gk1998_55", "The New Neoclassical Synthesis and the Role of Monetary Policy"),
                       ("hammond2012_55", "State of the art of inflation targeting"),
                       ("boeqb1997_55", "Changes at the Bank of England"),
                       ("frbsf1997_55", "British Central Bank Independence and Inflation Expectations"),
                       ("orph1998_55", "Monetary Policy Rules Based on Real-Time Data"),
                       ("pc2009_55", "Can balance-of-payments constrained economies pursue inflation targeting? "
                                     "A look at the case of Chile")):
        assert words in version(key), key
        assert words.lower() in unescape(allitems[ITEM_OF[key]]).lower(), key
    for rid, key in (("cr_taylor1993", "taylor1993"), ("cr_woodford2001", "woodford2001"), ("cr_cgg1999", "cgg1999"),
                     ("cr_gk1997", "gk1997")):
        v = F[rid]
        assert f"{v[-1]:.0f}" in items[key] and f"{v[0]:.0f}--{v[1]:.0f}" in items[key], (rid, key)
        title = re.search(r"Crossref (?:C )?(.*) 10\.\d+ \d+$", quotes()[rid]).group(1)
        assert title.lower() in unescape(items[key]).lower(), (rid, title)
    for key in ("loc_brown55", "loc_greenspan55"):
        n = re.search(r"(n\d+)\.madsrdf", m["sources"][key]["url"]).group(1)
        assert n in items["loc55"], key
    assert "Brown, Gordon, 1951-" in unescape(items["loc55"]) and "1926-2026" in unescape(items["loc55"])
    # the libraries
    lm = metadata("linearsolve")
    assert lm["Version"] == "3.6.3" and "第 55 章" in allitems["linearsolve"]
    cited = {k.strip() for c in re.findall(r"\\cite\{([^}]+)\}", tex_text()) for k in c.split(",")}
    assert cited <= set(allitems), sorted(cited - set(allitems))
    own = set(items)
    others = cited - own
    assert others == OTHERS, sorted(others ^ OTHERS)
    assert own <= cited, sorted(own - cited)
    assert "Friedman, Milton, 1912--2006" in allitems["loc44"] and "Wicksell, Knut, 1851--1926" in allitems["loc44"]
    assert "Volcker, Paul A." in allitems["loc46"] and "Sargent, Thomas J." in allitems["loc48"]
    assert "Wallace, Neil, 1939-" in allitems["loc48"]
    assert "Taylor, John Brian" in allitems["loc54"]
    print(f"ok {len(cited)} works cited, {len(items)} in the bibliography block of Chapter 55")


MARKERS = {"本书的解读": 12, "本书的计算": 20, "本书的推导": 2, "本书的概括": 5, "本书的设定": 4, "本书的对照": 7,
           "本书的核对": 5, "本书的换算": 1}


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
                "讲话说", "摘要说", "讲稿说", "综述说", "背景说", "文档说", "工作簿说", "脚注说", "手册说", "声明说", "信说"):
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
    assert t.count("\\begin{compare}") == 3 and t.count("\\begin{case}") == 2 and t.count("\\begin{pitfall}") == 1
    assert t.count("\\begin{deeper}[史料说明]") == 1 and t.count("\\begin{deeper}") == 2
    assert t.count("\\begin{keyeq}") == 2 and t.count("\\begin{equation}") == 0 and t.count("\\begin{align}") == 1
    assert t.count("\\begin{example}") == 1 and t.count("\\fig{") == 3 and t.count("\\begin{table}") == 2
    # the symbols of Appendix B: the star is r*'s (and Woodford's rule as he prints it); y is the gap
    stars = re.findall(r"([a-z\\]+)\^\{\*\}", t)
    assert set(stars) <= {"r", "i", "\\pi", "x"}, set(stars)
    assert t.count("^{*}") - t.count("r^{*}") == 3                                   # Woodford's i*, π*, x* only


def main() -> None:
    df = _rows()
    F, Y, Q = facts(), years(), quotes()
    check_readings(_own())
    check_text(df)
    for part in (guide, opening, world, taylor, themodel, oil, principle, design, chile, test, debate, deeper, legacy,
                 takeaways, selfcheck, ending):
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
