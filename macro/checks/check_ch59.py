"""Chapter 59 (苏联解体与转轨：休克疗法与双轨渐进): every number and every quotation in zh/ch59_transition.tex.

    python3 checks/check_ch59.py

Inputs:
  transition_facts              quotations of the chapter's sources with their page: Lipton and Sachs (1990, Poland) and
                                Lipton and Sachs (1992, Russia) in the Brookings Papers (scans whose text layer runs
                                words together, read as from page images), Blanchard and Kremer (1997), Roland (2002),
                                the title page and abstract of Lau, Qian and Roland (2000) with Crossref's record, the
                                World Bank's World Development Report 1996, India's budget speech of 24 July 1991, the
                                State Council's decisions of December 1993 (Chinese Wikisource), Library of Congress and
                                GND records. data/fetch/verify_web_quotes.py checks the quotations of the text layers;
                                data/fetch/transition59.py fetches the documents and checks each quotation on its page
  transition_wdi                the World Bank's official exchange rates of China and India, 1985-2000 (PA.NUS.FCRF)
  pwt1001_transition            Penn World Table 10.01: real GDP (rgdpna) and population of Poland, Russia, Ukraine,
                                China and India, 1984-2010 (Russia and Ukraine from 1990); its licence and the citation
                                it asks for are rows of oil_facts (Chapter 47)
  maddison2023_transition       the Maddison Project Database 2023, the same economies and years: only for the source
                                box, which compares its Russia and Ukraine with Penn World Table's
  wb_inflation_annual           Russia's consumer price inflation, 1993-1999 (Chapter 1)
  REUSED                        Sachs's (Chapter 51), Kornai's and Mao's (Chapter 43) and Blanchard's (Chapter 57)
                                authority records, Kornai's word for the shortage economy (Chapter 43), Caballero, Hoshi
                                and Kashyap on the transition economies (Chapter 58), the licence of the World Bank's
                                data (Chapter 48) and of Penn World Table (Chapter 47), checked by the scripts of their
                                chapters
  zh/...                        the statements of other chapters that this chapter repeats (EVENTS); the chapters that
                                point here (POINTERS)

This script

1. reads the numbers of every row of transition_facts from its quotation by the rules of READINGS (or every figure,
   for the rows of ALL) and compares them with the value column;
2. finds every “…” of the text among the renderings of TRANSLATIONS, and the words of the source each one renders
   (KEYWORDS) in the rows; the quotations stay short;
3. checks each number of the text with said(): the phrase is in the text and each number is the value of a row, a
   teaching input, a result of the book's arithmetic (the examples) or of the book's measures on Lipton and Sachs's
   Table 4, Penn World Table's, the Maddison Project's and the World Bank's data; every Arabic number of the text must lie in a phrase said()
   read (coverage()); every chain a = b of plain arithmetic in the text's math holds (arithmetic());
4. checks the dual-track market of the example with SciPy (quad for the areas under the demand curve, brentq for the
   market price), the profit identity of eq:transition-dualtrack on other markets, the chain of Blanchard and Kremer by
   backward induction, the direction words and numbers of the compare boxes, the data of the figures
   (figsrc/fig_ch59.py imports them from here), the life dates, what other chapters tell, the licences and the
   bibliography block of Chapter 59;
5. lists the rows no "% 据:" anchor of the text names (common.anchors).

Set CH59_TEX to a scratch copy of the chapter to run the checks on it (mutation tests).
"""
from __future__ import annotations
import math
import os
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

import pandas as pd
from scipy.integrate import quad
from scipy.optimize import brentq

from common import ROOT, anchors, load_snapshot, quoted

TEX = Path(os.environ.get("CH59_TEX", ROOT / "zh" / "ch59_transition.tex"))     # a scratch copy for mutation tests
GUIDE = "从计划到市场，该一步到位，还是双轨渐进？"
NEXT = "欧洲为什么在 1992 年的汇率危机之后，反而走向了单一货币？"           # Chapter 60's guide question
PREV = "广场协议之后的日本发生了什么？泡沫破裂为什么让经济停滞了这么久？"   # Chapter 58's
FETCH = "data/fetch/transition59.py"
SNAP, WDI, MPD, CPI = "transition_facts", "transition_wdi", "maddison2023_transition", "wb_inflation_annual"
MPD_FETCH = "data/fetch/maddison2023_transition59.py"
PWT, PWT_FETCH = "pwt1001_transition", "data/fetch/pwt1001_transition59.py"
# the rows of other snapshots this chapter relies on, with the script that fetches each snapshot
REUSED = {"latamdebt_facts": ("data/fetch/latamdebt51.py", ("loc_sachs", "loc_sachs_d")),
          "planned_facts": ("data/fetch/planned43.py", ("loc_kornai", "loc_kornai_note", "gnd_kornai", "gnd_name",
                                                       "k80_shortage", "loc_mao")),
          "labor_facts": ("data/fetch/labor57.py", ("loc_blanchard",)),
          "japanbubble_facts": ("data/fetch/japanbubble58.py", ("ck_transition", "ck_soe")),
          "ratex_facts": ("data/fetch/ratex48.py", ("wdi_license",)),
          "oil_facts": ("data/fetch/oil47.py", ("pwt_license", "pwt_cite"))}


# ---------------------------------------------------------------------------------------------------
# Loaders
@lru_cache(maxsize=None)
def _own() -> pd.DataFrame:
    df, m = load_snapshot(SNAP, dtype=str, keep_default_na=False)
    assert 59 in m["used_in"] and m["fetch"] == FETCH
    assert df["id"].is_unique
    return df


@lru_cache(maxsize=None)
def _rows() -> pd.DataFrame:
    """The rows of transition_facts and the rows of other snapshots that the chapter relies on."""
    parts = [_own().assign(snapshot=SNAP)]
    for name, (fetch, ids) in REUSED.items():
        df, m = load_snapshot(name, dtype=str, keep_default_na=False)
        assert 59 in m["used_in"] and m["fetch"].startswith(fetch), name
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


# the data
@lru_cache(maxsize=None)
def mpd() -> pd.DataFrame:
    """GDP per head (2011 international dollars) and population (thousands): (country, year) -> row."""
    df, m = load_snapshot(MPD)
    assert 59 in m["used_in"] and m["fetch"] == MPD_FETCH
    assert list(df.columns) == ["country", "year", "gdppc_2011usd", "pop_thousands"]
    assert set(df["country"]) == {"POL", "RUS", "UKR", "CHN", "IND"}
    assert df["year"].min() == 1984 and df["year"].max() == 2010 and df.notna().all().all()
    return df.set_index(["country", "year"])


def gdppc(c: str, y: int) -> float:
    return float(mpd().loc[(c, y), "gdppc_2011usd"])


def gdp(c: str, y: int) -> float:
    """Total GDP: GDP per head times population (the book's measure)."""
    return gdppc(c, y) * float(mpd().loc[(c, y), "pop_thousands"])


def mindex89(c: str) -> pd.Series:
    """The Maddison Project's GDP per head, 1989 = 100 (the source box's comparison)."""
    s = mpd().loc[c, "gdppc_2011usd"]
    return 100 * s / s.loc[1989]


@lru_cache(maxsize=None)
def pwt() -> pd.DataFrame:
    """Penn World Table 10.01: real GDP (million 2017 US$ at constant national prices) and population (millions)."""
    df, m = load_snapshot(PWT)
    assert 59 in m["used_in"] and m["fetch"] == PWT_FETCH
    assert list(df.columns) == ["countrycode", "country", "year", "rgdpna", "pop", "i_outlier", "i_xr"]
    assert df[["rgdpna", "pop"]].notna().all().all() and (df["i_outlier"] == "Regular").all()
    first = df.groupby("countrycode")["year"].min().to_dict()
    assert first == {"POL": 1984, "CHN": 1984, "IND": 1984, "RUS": 1990, "UKR": 1990}, first
    assert (df.groupby("countrycode")["year"].max() == 2010).all()
    assert (df.groupby("countrycode")["year"].count() == 2010 - df.groupby("countrycode")["year"].min() + 1).all()
    return df.set_index(["countrycode", "year"])


def real(c: str, y: int) -> float:
    """Real GDP (rgdpna)."""
    return float(pwt().loc[(c, y), "rgdpna"])


def perhead(c: str) -> pd.Series:
    """GDP per head: rgdpna / pop, by year."""
    d = pwt().loc[c]
    return d["rgdpna"] / d["pop"]


def index(c: str, base: int) -> pd.Series:
    """GDP per head, base year = 100."""
    s = perhead(c)
    return 100 * s / s.loc[base]


@lru_cache(maxsize=None)
def wdi() -> pd.DataFrame:
    df, m = load_snapshot(WDI)
    assert 59 in m["used_in"] and m["fetch"] == FETCH
    assert (df["indicator"] == "PA.NUS.FCRF").all()
    return df.set_index(["countrycode", "year"])


def fx(c: str, y: int) -> float:
    return float(wdi().loc[(c, y), "value"])


@lru_cache(maxsize=None)
def cpi() -> pd.Series:
    """Russia's consumer price inflation (annual %), Chapter 1's snapshot."""
    df, m = load_snapshot(CPI)
    assert 59 in m["used_in"] and 1 in m["used_in"] and m["fetch"] == "data/fetch/wb_inflation.py"
    s = df[df["country"] == "RUS"].set_index("year")["inflation"]
    assert s.index.min() == 1993                        # the World Bank has none for Russia before 1993
    return s


MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
T4 = [f"ls_t4_{m}89" for m in MONTHS] + [f"ls_t4_{m}90" for m in MONTHS[:3]]


def t4(col: str) -> list[float]:
    """A column of Lipton and Sachs's Table 4, January 1989 to March 1990, None where 'n.a.'."""
    pos = {"wage": 0, "dwage": 1, "inflation": 2, "official": 3, "ratio": 4, "money": 5, "deposits": 6}[col]
    out = []
    for rid in T4:
        v = facts()[rid]
        n_a = quotes()[rid].count("n.a.")
        assert len(v) + n_a == 7, rid                        # seven columns, 'n.a.' read as no number
        out.append(v[pos] if pos < len(v) else None)
    return out


# ---------------------------------------------------------------------------------------------------
# 1. Readings of the numbers (the same rules wrote the value column when the snapshot was built)
SMALL = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
         "ten": 10, "eleven": 11, "fifteen": 15, "zero": 0}


def cardinal(s: str) -> float:
    """An English cardinal: 'three', 'Two'."""
    return float(sum(SMALL.get(w, 0) for w in s.lower().replace("-", " ").split()))


def figure(s: str) -> float:
    """'1,295,000', '.93', '-0.4', '−5.0' and full-width digits."""
    return float(unicodedata.normalize("NFKC", s).replace(",", "").replace("−", "-"))


HOW = {"num": figure, "card": cardinal}
FIGURES = re.compile(r"((?<![\w)%.,])[-−])?(\d[\d,]*(?:\.\d+)?|\.\d+)")
# id -> [(phrase, how)], in order. A phrase 'context|word' is searched as a whole and read from `word`. The rows that
# neither READINGS nor ALL names read nothing.
READINGS: dict[str, list[tuple[str, str]]] = {
    'ls_jan1': [('January |1', 'num'), (', |1990', 'num')],
    'ls_636': [('rose |636', 'num')],
    'ls_three': [('|Three', 'card'), ('in |1989', 'num'), ('March |1989', 'num')],
    'ls_april': [('April |1989', 'num'), ('than |80', 'num')],
    'ls_august': [('August |1989', 'num')],
    'ls_food180': [('of |180', 'num')],
    'ls_sep12': [('September |12', 'num'), (', |1989', 'num')],
    'ls_prep': [('September |1989', 'num'), ('January |1', 'num'), (', |1990', 'num')],
    'ls_prep_wage': [('fell |37', 'num')],
    'ls_prep_m2': [('fell |27', 'num')],
    'ls_prep_parallel': [('Zl |10,000', 'num'), ('Zl |7,000', 'num')],
    'ls_prep_official': [('Zl |1,340', 'num'), ('Zl |6,500', 'num')],
    'ls_prep_spread': [('to |64', 'num'), ('than |15', 'num')],
    'ls_five': [('of |five', 'card')],
    'ls_devalue': [('January |1', 'num'), ('Zl |6,500', 'num'), ('Zl |9,500', 'num')],
    'ls_q1fixed': [('of |1990', 'num')],
    'ls_kantor': [('January |1', 'num'), ('Zl |9,500', 'num')],
    'ls_reserves': [('January |1', 'num'), ('of |one', 'card')],
    'ls_nospread': [('of |1990', 'num')],
    'ls_controls5': [('January |1', 'num'), ('about |5', 'num'), ('and |5', 'num')],
    'ls_weekly': [('only |1.3', 'num'), ('and |0.5', 'num'), ('last |two', 'card')],
    'ls_norm': [('of |1989', 'num'), ('by |30', 'num'), ('and |20', 'num')],
    'ls_tax200': [('of |200', 'num')],
    'ls_compromise': [('between |two', 'card')],
    'ls_realwage': [('the |five', 'card'), ('March |1990', 'num'), ('were |36', 'num'), ('and |14', 'num'), ('of |1989', 'num')],
    'ls_polls': [('from |13', 'num'), ('to |20', 'num'), ('and |27', 'num')],
    'ls_deficit': [('the |1990', 'num'), ('equivalent of |1', 'num'), ('than |8', 'num'), ('in |1989', 'num')],
    'ls_unemp': [('than |50,000', 'num'), ('about |266,000', 'num'), ('about |1.5', 'num'), ('of |18', 'num')],
    'ls_output30': [('about |30', 'num'), ('of |1990', 'num')],
    'ls_t4_title': [('Table |4', 'num'), ('January |1989', 'num'), ('March |1990', 'num')],
    'ls_t4_heads': [('January |1989', 'num'), ('= |1.00', 'num'), ('1988:|4', 'num'), ('= |100', 'num')],
    'ls_t4_src': [('Wyzanski (|1989', 'num')],
    'lr_start': [('of |1992', 'num'), ('than |six', 'card'), ('than |one', 'card')],
    'lr_eight': [('of |eight', 'card')],
    'lr_deficit20': [('a |1991', 'num'), ('be |20', 'num')],
    'lr_m2_65': [('M|2', 'num'), ('around |65', 'num')],
    'lr_debt65': [('$|65', 'num')],
    'lr_fifteen': [('among |fifteen', 'card')],
    'lr_unemp': [('July |1992', 'num'), (', |250,000', 'num'), ('or |0.3', 'num')],
    'lr_freed': [('of |1992', 'num')],
    'lr_decree': [('January |29', 'num'), (', |1992', 'num')],
    'lr_250': [('by |250', 'num'), ('January |1992', 'num'), ('rising |ten', 'card')],
    'lr_overhang3': [('first |three', 'card'), ('of |10', 'num'), ('to |15', 'num')],
    'lr_aug9': [('around |9', 'num'), ('August |1992', 'num')],
    'lr_oil': [('of |1992', 'num'), ('R|2,000', 'num'), ('$|10', 'num'), ('$|20', 'num'), ('or |10', 'num'), ('to |20', 'num')],
    'lr_imf45': [('early |1991', 'num'), ('a |45', 'num')],
    'lr_vat': [('a |28', 'num')],
    'lr_dom20': [('about |20', 'num'), ('in |1991', 'num'), ('about |2', 'num'), ('of |1992', 'num')],
    'lr_q3': [('as |one', 'card')],
    'lr_rev': [('around |37', 'num'), ('in |1990', 'num'), ('around |24', 'num'), ('of |1992', 'num')],
    'lr_cbr_cheap': [('of |1991', 'num')],
    'lr_cbr_1991': [('of |1991', 'num')],
    'lr_cbr140': [('about |140', 'num'), ('in |1991', 'num')],
    'lr_cbr297': [('from |6', 'num'), ('to |9', 'num')],
    'lr_cbr297b': [('R|297', 'num'), ('to |58', 'num')],
    'lr_rate': [('from |6', 'num'), ('to |20', 'num'), ('January |1992', 'num'), ('to |50', 'num'), ('eventually |80', 'num'), ('a |20', 'num')],
    'lr_245': [('to |10', 'num'), ('July |1992', 'num'), ('a |245', 'num')],
    'bk_title': [('Kremer. |1997', 'num'), ('Economics |112', 'num'), ('(|4', 'num'), ('): |1091', 'num'), ('-|1126', 'num')],
    'bk_journal': [('November |1997', 'num')],
    'bk_tenof15': [('In |ten', 'card'), ('the |fifteen', 'card'), ('for |1996', 'num'), ('its |1989', 'num')],
    'bk_kk35': [('Kaliberda [|1995', 'num'), ('from |1989', 'num'), ('to |1994', 'num'), ('at |35', 'num')],
    'bk_paired1': [('only |one', 'card'), ('only |one', 'card')],
    'bk_value': [('of |zero', 'card'), ('to |one', 'card')],
    'bk_two': [('of |two', 'card')],
    'ro_failed': [('putsch of |1991', 'num')],
    'ro_poland': [('about |20', 'num'), ('the |two', 'card'), ('in |1989', 'num'), ('after |six', 'card'), ('or |seven', 'card')],
    'ro_russia': [('about |40', 'num'), ('the |four', 'card'), ('in |1991', 'num')],
    'ro_china': [('in |1984', 'num'), ('almost |80', 'num')],
    'ro_fn3': [('Specifically, |1984', 'num')],
    'ro_dual84': [('in |1984', 'num')],
    'wd_title': [('Report |1996', 'num')],
    'wd_printing': [('June |1996', 'num')],
    'wd_gdr_title': [('Box |1.1', 'num')],
    'wd_gdr_700': [('$|700', 'num')],
    'wd_gdr_30': [('over |30', 'num')],
    'wd_ch1_1978': [('in |1978', 'num')],
    'wd_ch1_1984': [('By |1984', 'num')],
    'wd_agri71': [('employed |71', 'num')],
    'wd_big_bang': [('freeing |90', 'num'), ('January |1990', 'num')],
    'wd_box22_title': [('Box |2.2', 'num'), ('late |1978', 'num')],
    'wd_box22_1994': [('of |1994', 'num'), ('than |90', 'num'), ('between |80', 'num'), ('and |90', 'num')],
    'wd_box22_1992': [('than |20', 'num'), ('in |1992', 'num'), ('the |two', 'card')],
    'wd_fit': [('the |two', 'card')],
    'wd_vietnam7': [('than |7', 'num'), ('since |1989', 'num')],
    'wd_soe20m': [('by |20', 'num'), ('during |1978', 'num')],
    'wd_russia40': [('about |40', 'num'), ('during |1990', 'num')],
    'wd_elec': [('around |16', 'num'), ('in |five', 'card'), ('between |1989', 'num'), ('and |1994', 'num'), ('around |30', 'num'), ('in |eleven', 'card')],
    'wd_three': [('by |three', 'card')],
    'wd_rev34': [('from |34', 'num'), ('in |1978', 'num'), ('to |17', 'num'), ('in |1994', 'num')],
    'wd_contract': [('in |1988', 'num')],
    'wd_taxadmin': [('Until |1994', 'num')],
    'wd_nts': [('in |1994', 'num')],
    'wd_hungary': [('until |1995', 'num')],
    'bs91_date': [('Budget |1991', 'num'), ('-|92', 'num'), ('|24', 'num'), (', |1991', 'num')],
    'in_imf': [('July |1990', 'num'), ('January |1991', 'num')],
    'in_deficit8': [('than |8', 'num'), ('in |1990', 'num'), ('with |6', 'num'), ('the |1980', 'num')],
    'in_fortnight': [('Rs.|2500', 'num')],
    'in_wpi': [('ending |31', 'num'), ('March |1991', 'num'), ('of |12.1', 'num')],
    'in_cpi': [('of |13.6', 'num')],
    'in_jul13': [('on |1', 'num'), ('and |3', 'num'), ('July |1991', 'num'), ('the |two', 'card')],
    'in_plan40': [('After |four', 'card')],
    'tx_date': [('year = |1993', 'num'), ('month = |12', 'num'), ('day = |15', 'num'), ('〕|85', 'num')],
    'tx_from': [('公报/|1993', 'num'), ('第|30', 'num')],
    'fx_date': [('year=|1993', 'num'), ('month=|12', 'num'), ('day=|25', 'num'), ('〕|89', 'num')],
    'fx_quality': [('Textquality||50', 'num')],
    'loc_balcerowicz_b': [('|1947', 'num'), ('-|01', 'num'), ('-|19', 'num')],
    'loc_gaidar_b': [('|1956', 'num'), ('-|03', 'num'), ('-|19', 'num')],
    'loc_gaidar_x': [('|2009', 'num'), ('-|12', 'num'), ('-|16', 'num')],
    'loc_deng': [('Xiaoping, |1904', 'num'), ('-|1997', 'num')],
    'loc_singh': [('Singh, |1932', 'num')],
    'gnd_singh_b': [('|1932', 'num'), ('-|09', 'num'), ('-|26', 'num')],
    'gnd_singh_x': [('|2024', 'num'), ('-|12', 'num'), ('-|26', 'num')],
}
# the rows whose every figure is read (a minus sign read where it stands before a figure)
ALL = ('ls_t4_jan89', 'ls_t4_feb89', 'ls_t4_mar89', 'ls_t4_apr89', 'ls_t4_may89', 'ls_t4_jun89', 'ls_t4_jul89', 'ls_t4_aug89', 'ls_t4_sep89', 'ls_t4_oct89', 'ls_t4_nov89', 'ls_t4_dec89', 'ls_t4_jan90', 'ls_t4_feb90', 'ls_t4_mar90')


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


N_QUOTED = 127
# printed page = PDF page + offset
OFFSETS = {"ls90_59": 74, "ls90img_59": 74, "ls92_59": 212, "bk97_59": 1089, "wdr96_59": -12, "bs91_59": 0}
BYPDF = ("rol02_59", "lqr_59")              # author's versions, cited by PDF page
IMAGE = ("ls90_59", "ls92_59", "ls90img_59")  # scans whose text layer runs words together
WIKI = ("tax85_59", "fx89_59")


def offset_words(off: int) -> str:
    return "printed page = PDF page" + (f" {'+' if off > 0 else '-'} {abs(off)}" if off else "")


def check_readings(df: pd.DataFrame) -> None:
    src = meta()["sources"]
    n = 0
    assert not set(READINGS) & set(ALL)
    for r in df.itertuples():
        assert r.file in src, (r.id, r.file)
        assert r.quote, f"{r.id}: no quotation"
        assert "@" not in r.quote + r.note, f"{r.id}: an e-mail address"
        vals = [float(x) for x in r.value.split(";")] if r.value else []
        got = read_text(r.id, " ".join(r.quote.split()))
        n += bool(vals)
        assert [round(g, 6) for g in got] == [round(v, 6) for v in vals], f"{r.id}: read {got}, value column {vals}"
    quoted("rows with values, each read from its quotation", n, N_QUOTED)
    assert set(READINGS) <= set(df["id"]) and set(ALL) <= set(df["id"])
    notes = meta()["notes"]
    assert "English cardinals" in notes and all(f"'{w}'" in notes for w in ("two", "three"))
    assert "every figure of the quotation for the rows the script lists in ALL" in notes
    assert "once spaces and hyphens are removed" in notes and "format 'image'" in notes
    assert set(src) == set(df["file"]), sorted(set(src) ^ set(df["file"]))
    # printed pages against PDF pages
    for key, off in OFFSETS.items():
        v = version(key)
        assert offset_words(off) in v if key != "ls90img_59" else "(p. 110)" in v and "PDF p. 36" in v, key
        for r in df[df["file"] == key].itertuples():
            g = re.fullmatch(r"(?:p\. (\d+)|DASH's cover sheet|front matter) \(PDF p\. (\d+)\)", r.juan)
            assert g, (r.id, r.juan)
            if g.group(1):
                assert int(g.group(1)) == int(g.group(2)) + off, (r.id, r.juan)
            else:                                                   # before the first printed page
                assert (key, int(g.group(2))) in (("bk97_59", 1), ("wdr96_59", 3), ("wdr96_59", 4)), (r.id, r.juan)
    for r in df.itertuples():
        fmt = src[r.file]["format"]
        if r.file in BYPDF:
            assert re.fullmatch(r"PDF p\. \d+", r.juan) and fmt == "pdf", (r.id, r.juan)
            assert "cited by PDF page" in version(r.file) or "2 PDF pages" in version(r.file), r.file
        if r.file in WIKI:
            assert r.juan == "wikitext" and fmt == "txt", (r.id, r.juan)
        if r.file in IMAGE:
            assert fmt == "image", r.id
        if fmt == "json":
            assert (r.juan, r.file[:4]) in (("authority record", "loc_"), ("Crossref record", "crlq"),
                                            ("GND 119241374", "gnd_")), (r.id, r.juan)
        if fmt == "pdf" and r.file not in BYPDF:
            assert r.file in OFFSETS, r.id
    for key in ("ls90_59", "ls92_59"):
        assert "text layer that runs words together" in version(key) and "(format image)" in version(key), key
    assert "read on the image of PDF p. 36" in version("ls90img_59")
    print(f"ok {len(df)} rows; {len(READINGS)} read by rules, {len(ALL)} read whole")


# ---------------------------------------------------------------------------------------------------
# 2. The quotations of the text: each “…” is a rendering of words of rows
TRANSLATIONS = {
    "没有输家的改革": ("lqr_title",),
    "阿根廷陷阱": ("ls_argentine",),
    "摸着石头过河": ("wd_deng",),
    "大爆炸": ("wd_big_bang",),
}
# the words of the source each rendering renders, in the quotation
KEYWORDS = {
    "lqr_title": ["Reform without Losers"],
    "ls_argentine": ["the Argentine trap"],
    "wd_deng": ['"feeling the stones to cross the river"'],
    "wd_big_bang": ['"big bang,"'],
}
# the titles of the text, in 《》, and the published titles of the rows
TITLES = {"《世界发展报告》": ("wd_title", "World Development Report"),
          "《国务院公报》": ("tx_from", "中华人民共和国国务院公报"),
          "《通向自由经济之路》": ("notes", "Kornai's The Road to a Free Economy")}     # not read: the snapshot's notes


def tex_text() -> str:
    return "\n".join(l for l in TEX.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("%"))


def text_quotations() -> list[str]:
    """The “…” of the text; the chapter's questions are in the guide and close the opening (checked by opening())."""
    t = tex_text().rstrip()
    assert t.endswith(NEXT), "the last words are not Chapter 60's question"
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
    assert titles == set(TITLES), sorted(titles ^ set(TITLES))
    for title, (rid, words) in TITLES.items():
        if rid == "notes":
            assert words in meta()["notes"], title
        else:
            has(rid, words)
    # the quotations are a small part of the text: at most two quoted words in a paragraph
    for para in t.split("\n"):
        assert len(re.findall(r"“[^”]*”", para)) <= 2, para[:60]
    print(f"ok {n} quotations of the text found in the snapshots ({len(used)} distinct); {len(TITLES)} titles")


# ---------------------------------------------------------------------------------------------------
# 3. Numbers: said() and the parts of the text it does not read
AMOUNT = re.compile(r"(\d[\d,]*(?:\.\d+)?)")
# what is not a number of the story: labels, citations, cross-references, the key equations (models() reads them), the
# sub- and superscripts of the math, the figures' labels, the name of M2, the numbers of the parts of an example
MASKS = [re.compile(r"\\begin\{keyeq\}.*?\\end\{keyeq\}", re.DOTALL),
         re.compile(r"\\(?:label|cite|chref|secref|figref|tabref|exref|eqref|ref|nameref|url|fig)\{[^}]*\}"),
         re.compile(r"_\{[^}]*\}|_\d"),
         re.compile(r"\^\{[^}]*\}|\^\d"),
         re.compile(r"\{(?:fig|tab):[^}]*\}"),
         re.compile(r"\bM2\b"),
         re.compile(r"（\d）")]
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


N_ARITHMETIC = 14


def arithmetic() -> None:
    """Every chain a = b (or a ≈ b, a < b, a > b) of the text's inline math whose parts are plain arithmetic holds, to the
    rounding of the printed result; a per cent sign divides by 100."""
    n = 0
    for m in re.finditer(r"\$([^$]*)\$", tex_text()):
        expr = m.group(1).replace("(1/2)^3", "(1/2)**3").replace("(1/2)^5", "(1/2)**5").replace("(1/2)^4", "(1/2)**4")
        parts = re.split(r"(=|\\approx|<|>)", expr)
        vals, ops = [], []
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
                decimals = (len(g.group(1) or "") + (2 if g.group(2) else 0)) if g else 0
                tol = 0.5 * 10 ** -decimals + 1e-9
                assert abs(v1 - v2) <= tol, m.group(1)
            n += 1
    assert n >= N_ARITHMETIC, n
    print(f"ok {n} equalities and inequalities of plain arithmetic in the text")


def paragraph(start: str) -> str:
    """The paragraph of the text that contains `start`, from `start` to its end."""
    t = tex_text()
    return t[t.index(start):].split("\n")[0]


def pct(a: float, b: float) -> float:
    """a over b minus one, per cent."""
    return 100 * (a / b - 1)


def chain(xs) -> float:
    """The product of 1 + x/100 over monthly rates."""
    out = 1.0
    for x in xs:
        out *= 1 + x / 100
    return out


# ---------------------------------------------------------------------------------------------------
# The models
EQ_DUAL = ("\\Pi=\\bar p\\,\\bar x+p\\,(x-\\bar x)-C(x)=\\bigl[\\,p\\,x-C(x)\\,\\bigr]-(p-\\bar p)\\,\\bar x ."
           "\\label{eq:transition-dualtrack}")
EQ_CHAIN = ("\\text{第一家中间生产者分到}\\ \\Bigl(\\tfrac12\\Bigr)^{n},\\qquad \\text{生产继续}\\iff c<\\Bigl(\\tfrac12"
            "\\Bigr)^{n},\\qquad \\text{产出最多下降}\\ 1-\\Bigl(\\tfrac12\\Bigr)^{n}.\\label{eq:transition-chain}")
# ex:transition-dualtrack (本书的设定): demand p = A - x, cost x^2/2, plan quantity and price
A, XBAR, PBAR = 10.0, 4.0, 2.0
# ex:transition-chain (本书的设定): the private opportunity
C_SET = 0.1


def demand(x: float) -> float:
    return A - x


def cost(x: float) -> float:
    return x * x / 2


def mc(x: float) -> float:
    return x


def market() -> tuple[float, float]:
    """The market price and quantity: demand = marginal cost (brentq)."""
    x = brentq(lambda q: demand(q) - mc(q), 0.0, A)
    return demand(x), x


def value(x: float) -> float:
    """The buyers' value of x units: the area under the demand curve (quad)."""
    return quad(demand, 0.0, x)[0]


def regimes() -> dict[str, dict[str, float]]:
    """Profit and buyers' surplus under the plan alone, the dual track and full liberalization."""
    p, x = market()
    plan = {"profit": PBAR * XBAR - cost(XBAR), "value": value(XBAR), "paid": PBAR * XBAR}
    dual = {"profit": PBAR * XBAR + p * (x - XBAR) - cost(x), "value": value(x), "paid": PBAR * XBAR + p * (x - XBAR)}
    full = {"profit": p * x - cost(x), "value": value(x), "paid": p * x}
    for d in (plan, dual, full):
        d["surplus"] = d["value"] - d["paid"]
        d["total"] = d["profit"] + d["surplus"]
    return {"plan": plan, "dual": dual, "full": full, "p": p, "x": x}


def dual_profit(p: float, x: float, pbar: float, xbar: float, c) -> float:
    return pbar * xbar + p * (x - xbar) - c(x)


def chain_share(n: int) -> float:
    """What the first intermediate producer receives in a chain of n steps with equal division of the surplus, by
    backward induction from the final good (price 1): each seller gets half of what the buyer will receive."""
    v = 1.0
    for _ in range(n):
        v = v / 2
    return v


def models() -> None:
    t = tex_text()
    assert "\\begin{keyeq}\n" + EQ_DUAL + "\n\\end{keyeq}" in t
    assert "\\begin{keyeq}\n" + EQ_CHAIN + "\n\\end{keyeq}" in t
    # eq:transition-dualtrack: the identity, and the output choice on other markets (the plan term does not move x)
    for p, pbar, xbar, k in ((5, 2, 4, 1.0), (8, 3, 2, 0.5), (12, 1, 4, 2.0)):
        c = (lambda q, k=k: k * q * q / 2)
        for x in (xbar + 0.5, xbar + 1, xbar + 3):
            assert abs(dual_profit(p, x, pbar, xbar, c) - ((p * x - c(x)) - (p - pbar) * xbar)) < 1e-9
        best = brentq(lambda q, k=k, p=p: k * q - p, 0, 100)                 # C'(x) = p
        grid = [best + d for d in (-0.5, -0.1, 0.1, 0.5)]
        assert all(dual_profit(p, best, pbar, xbar, c) > dual_profit(p, q, pbar, xbar, c) for q in grid)
        assert abs(best - p / k) < 1e-9 and best > xbar
    say("所以只要按$C'(x)=p$定出的产量大于$\\bar x$，企业就按它生产，与完全放开时一样（本书的推导）")
    # the chain: (1/2)^n by backward induction; the threshold falls as n rises
    for n in range(1, 8):
        assert abs(chain_share(n) - 0.5 ** n) < 1e-12 and chain_share(n + 1) < chain_share(n)
    say("链条越长，触发崩溃所需的私人机会就越小")
    print("ok the dual-track identity, the output choice and the chain's threshold")


# ---------------------------------------------------------------------------------------------------
# The text, section by section
def guide(F, Y, Q):
    said("解释苏联末期的货币过剩与 1992 年价格放开后的高通胀", F["lr_250"][1])
    said("比较波兰（1990）、俄罗斯（1992）的休克疗法与中国的价格双轨制及 1994 年财税、汇率改革", F["ls_jan1"][1],
         F["lr_250"][1], F["tx_date"][0] + 1)
    said("用 Lau, Qian \\& Roland (2000) 说明“没有输家的改革”的机制", 2000)
    assert "108(1), 2000" in version("crlqr_59")
    said("以印度 1991 年国际收支危机作对照", F["bs91_date"][0])
    assert "\\guidequestion{" + GUIDE in tex_text()


def opening(F, Y, Q):
    said("1990 年 1 月 1 日，波兰开始了一场激进的改革", F["ls_jan1"][1], 1, F["ls_jan1"][0])
    has("ls_jan1", "radical reform")
    has("loc_balcerowicz", "Balcerowicz, Leszek")
    said("副总理巴尔采罗维奇（Leszek Balcerowicz，1947 年生）", F["loc_balcerowicz_b"][0])
    has("ls_jan1", "Deputy Prime Minister Leszek Balcerowicz")
    said("团结工会领导的政府 1989 年 9 月 12 日才上台", F["ls_sep12"][1], 9, F["ls_sep12"][0])
    has("ls_sep12", "September")
    said("兹罗提的官方汇率从每美元 6,500 兹罗提贬到 9,500 兹罗提，同时实行可兑换", F["ls_devalue"][1],
         F["ls_devalue"][2])
    has("ls_devalue", "currency convertibility was established")
    has("ls_current", "enterprises are prohibited")                 # not free convertibility: see ls_current
    say("剩下的价格管制大多已经取消")
    has("ls_controls5", "most of the remaining price controls")
    said("受管制的只剩约 5\\% 的消费价格与 5\\% 的生产者价格", F["ls_controls5"][1], F["ls_controls5"][2])
    # the first months, Table 4 (monthly averages, note b)
    infl = t4("inflation")
    has("ls_t4_avg", "average price level for each month with the average price level in the previous month")
    said("1990 年 1 月的平均物价比上月高 78.6\\%", 1990, 1, infl[12])
    said("2 月又高 23.9\\%，3 月只高 4.7\\%", 2, infl[13], 3, infl[14])
    said("1 月最后两周物价只涨了 1.3\\% 与 0.5\\%", 1, F["ls_weekly"][0], F["ls_weekly"][1])
    has("ls_weekly", "Ministry of Finance", "weekly price survey")
    say("按财政部每周的物价调查，1 月最后两周")
    said("私人兑换所里的美元价格，也一直在 9,500 兹罗提上下一两个百分点之内", F["ls_kantor"][1])
    has("ls_kantor", "within a couple of percent")
    # Russia
    said("两年以后轮到俄罗斯。1992 年初", F["lr_start"][0])
    assert F["lr_start"][0] - F["ls_jan1"][1] == 2
    has("loc_gaidar", "Gaĭdar")
    has("loc_gaidar_d", "Gaidar, Yegor")
    has("lr_gaidar", "Acting Prime Minister Yegor Gaidar")
    # Gaidar led the reform from the start of 1992; Lipton and Sachs, writing eight months later (lr_eight), call him
    # Acting Prime Minister: no row dates the title, so the text gives none
    said("俄罗斯在盖达尔（Yegor Gaidar，1956—2009）主持下开始了激进的经济改革\\cite{loc59,lipton1992}",
         F["loc_gaidar_b"][0], F["loc_gaidar_x"][0])
    assert "代总理" not in tex_text()
    has("lr_freed", "main exception to price liberalization is energy")
    said("Lipton 与萨克斯（Jeffrey D. Sachs，1954 年生）的说法，1992 年 1 月消费物价上涨了 250\\%", F["loc_sachs_d"][0],
         F["lr_250"][1], 1, F["lr_250"][0])
    has("loc_sachs", "Sachs, Jeffrey")
    assert F["lr_250"][2] == 10
    say("许多商品涨了十倍以上")
    said("可是到 8 月，通胀仍在每月 9\\% 左右", 8, F["lr_aug9"][0])
    # China and the three outcomes
    said("中国的价格改革从 1978 年底开始，计划价格与市场价格并存", F["wd_box22_title"][1])
    has("wd_box22_title", "began in late 1978, implementing a dual-track system")
    said("1984 年，工业也实行了双轨", F["ro_fn3"][0])
    has("ro_fn3", "implemented in industry")
    has("ro_frozen", "frozen at a preexisting level")
    said("波兰的实际 GDP 在价格放开以后的两年里下降了约 20\\%，随后较快恢复增长，六七年以后超过了转轨前的水平",
         F["ro_poland"][0])
    has("ro_poland", "recovered growth rather quickly")
    assert F["ro_poland"][1] == 2 and F["ro_poland"][3:] == [6, 7]
    said("俄罗斯 1991 年以后的四年里下降了约 40\\%", F["ro_russia"][2], F["ro_russia"][0])
    assert F["ro_russia"][1] == 4
    said("中国 1984 年放开价格以后，实际 GDP 十年里增长了近 80\\%", F["ro_china"][0], F["ro_china"][1])
    has("ro_china", "over the following decade")
    # the bridge from Chapter 58 and the question
    say("\\chref{ch:japanbubble}讲过，日本的银行给僵尸企业续贷的那些年，东欧与苏联解体后的各国正在拆掉计划经济",
        "计划经济留下的账，有的国家选择一次算清，有的选择慢慢消化（本书的概括）。问题由此而来：" + GUIDE)
    assert chapter("ch58_japanbubble").rstrip().endswith(GUIDE)


def world(F, Y, Q):
    noted("k80_shortage", "“shortage”")
    has("ls_kornai", "Following Janos Kornai", "the key role of shortages")
    said("科尔奈（János Kornai，1928—2021）", F["gnd_kornai"][1], F["gnd_kornai"][0])
    said("Lipton 与萨克斯 1990 年分析东欧的转轨", F["ls_jan1"][1])
    say("价格固定在$\\bar P$时，居民愿意持有的货币是$k\\bar PY$", "$P/\\bar P=M/(k\\bar PY)$")
    assert "\\label{eq:reconstruction-overhang}" in chapter("ch35_reconstruction")
    # Russia's overhang
    said("广义货币 M2 与 GNP 之比已经升到 65\\% 左右", F["lr_m2_65"][1])
    said("价格放开以后的三个月里，过剩货币消失了，卢布的货币供应降到 GDP 的 10\\%—15\\%", F["lr_overhang3"][1],
         F["lr_overhang3"][2])
    assert F["lr_overhang3"][0] == 3
    k0, k1, k2 = F["lr_m2_65"][1] / 100, F["lr_overhang3"][1] / 100, F["lr_overhang3"][2] / 100
    # 0.65 is money over income at the fixed prices, M/(P̄Y); k, the ratio people wish to hold, is what remains after
    # the freeing of prices (Chapter 35 takes k as fixed)
    said("0.65 是按固定价格算的$M/(\\bar PY)$，0.10—0.15 是放开以后人们愿意持有的$k$（本书的解读）", k0, k1, k2)
    assert "$k$从" not in tex_text()
    has("lr_imf_modest", "repeatedly argued that the monetary overhang was modest")
    said("它与别的机构 1991 年初算过，物价上涨 45\\% 就能消除过剩货币", F["lr_imf45"][0], F["lr_imf45"][1])
    # Poland's 1989
    said("波兰的过剩货币在 1989 年已经开始变成公开的通胀", F["ls_three"][1])
    say("这一年似乎有三件事起了关键作用，把物价的螺旋推成了恶性通胀")
    has("ls_three", "appear to have played key roles", "pushing the spiral into a hyperinflation")
    assert F["ls_three"][0] == 3
    said("3 月，居民获准在平行市场合法买卖外汇", 3)
    has("ls_march", "turning the black market white")
    said("4 月实行了工资指数化，意在保证工资的涨幅不低于零售物价涨幅的 80\\%", 4, F["ls_april"][1])
    has("ls_april", "was intended to guarantee")
    said("8 月，共产党政府的最后一项重要改革放开了大部分食品零售价格，官方统计的食品价格当月上涨 180\\%", 8,
         F["ls_food180"][0])
    has("ls_august", "August 19")
    infl = t4("inflation")
    said("按他们的表 4，1989 年 8 月的月通胀率是 39.5\\%，10 月是 54.8\\%", F["ls_t4_title"][0], 1989, 8, infl[7], 10,
         infl[9])
    c89 = chain(infl[:12])
    said("把 1989 年 12 个月的涨幅连乘，物价全年涨到 7.4 倍（本书的计算）", 1989, 12, c89)
    said("1988 年 12 月到 1989 年 12 月消费物价上涨了 636\\%", 1988, 12, 1989, 12, F["ls_636"][0])
    said("他们在表 3 的注里另说", 3)
    noted("ls_636", "a note to Table 3")
    assert abs(c89 - (1 + F["ls_636"][0] / 100)) < 0.05                                      # 相近
    off, ratio = t4("official"), t4("ratio")
    said("官方汇率从 1989 年 1 月的每美元 506 兹罗提贬到 12 月的 5,235 兹罗提", 1989, 1, off[0], 12, off[11])
    said("平行市场的汇率 1 月是官方汇率的 6.7 倍，12 月缩小到 1.7 倍", 1, ratio[0], 12, ratio[11])
    # Russia's inheritance
    said("1991 年的预算赤字估计相当于 GNP 的 20\\%", F["lr_deficit20"][0], F["lr_deficit20"][1])
    has("lr_deficit20", "financed almost exclusively by money issue")
    said("外债超过 650 亿美元", F["lr_debt65"][0] * 10)
    has("lr_debt65", "complete depletion of foreign exchange reserves")
    assert F["lr_fifteen"][0] == 15
    say("十五个新独立的国家共用一种货币")
    said("1991 年，俄罗斯中央银行还把大量廉价贷款给了国有企业", F["lr_cbr_1991"][0])
    has("lr_cbr_cheap", "cheap credit to state enterprises")
    has("lr_cbr_1991", "Central Bank of Russia (CBR) in the course of 1991")
    said("这一年批发物价上涨约 140\\%，它的再贴现利率只有 6\\%—9\\%", F["lr_cbr140"][0], F["lr_cbr297"][0],
         F["lr_cbr297"][1])
    said("它给政府以外部门的贷款共 2,970 亿卢布，相当于年初卢布货币存量的 58\\%", F["lr_cbr297b"][0] * 10,
         F["lr_cbr297b"][1])
    has("lr_cbr297b", "to the nongovernment sphere")
    # China's starting point
    said("世界银行在 1996 年的《世界发展报告》里说，改革开始时，农业雇用了 71\\% 的劳动力", F["wd_title"][0],
         F["wd_agri71"][0])
    has("wd_agri71", "heavily taxed to support industry")
    has("wd_distort", "never been as distorted", "defense sector has never been as big")
    said("1978—1994 年国有部门的就业还增加了 2,000 万人", F["wd_soe20m"][1], 1994, F["wd_soe20m"][0] * 100)
    has("wd_soe20m", "during 1978-94", "20 million")


def example_overhang(F):
    m, lo, hi = F["lr_m2_65"][1] / 100, F["lr_overhang3"][1] / 100, F["lr_overhang3"][2] / 100
    imf = 1 + F["lr_imf45"][1] / 100
    jan = 1 + F["lr_250"][0] / 100
    said("俄罗斯手里的货币相当于 GDP 的 65\\%，放开价格以后人们只愿意持有 GDP 的 10\\%—15\\%", m * 100, lo * 100, hi * 100)
    said("基金组织估计的 45\\% 相当于假定$k$是多少", F["lr_imf45"][1])
    said("1992 年 1 月物价上涨 250\\%，即涨到 3.5 倍", 1992, 1, F["lr_250"][0], jan)
    said("$P/\\bar P=0.65/0.15\\approx4.3$，$0.65/0.10=6.5$，要涨到 4.3—6.5 倍", m, hi, m / hi, m, lo, m / lo, m / hi,
         m / lo)
    k_imf = m / imf
    said("$k=0.65/1.45\\approx0.45$，即假定放开以后人们仍愿意持有 GDP 的 45\\%，远高于后来的 10\\%—15\\%", m, imf, k_imf,
         100 * k_imf, lo * 100, hi * 100)
    assert k_imf > hi
    assert imf < jan < m / hi
    said("3.5 倍比 1.45 倍高得多，又低于 4.3 倍", jan, imf, m / hi)
    said("三个月合起来离 4.3—6.5 倍不远（本书的解读）", m / hi, m / lo)
    assert F["lr_overhang3"][0] == 3


def poland(F, Y, Q):
    has("ls_seamless", "seamless web")
    has("ls_seamless2", "cannot work without a working price system", "convertible currency")
    has("ls_fragile", "Fragile governments")
    has("ls_machiavelli", "bring all of the bad news forward")
    say("他们还引了一条有名的劝告：政府应当把坏消息一次说完")
    has("ls_argentine", "coalitions", "probably the greatest political risk")
    say("东欧最大的政治风险大概是", "这种一步到位的办法常被叫作\\textbf{休克疗法}（shock therapy）")
    said("准备从 1989 年秋天就开始了", F["ls_prep"][0])
    has("ls_prep_budget", "removing the fiscal pressure for money creation")
    said("主要工业部门的实际工资 8 月到 11 月下降了 37\\%", 8, 11, F["ls_prep_wage"][0])
    has("ls_prep_wage", "August", "November")
    said("第 4 季以兹罗提计的广义货币下降了 27\\%", 4, F["ls_prep_m2"][0])
    has("ls_prep_m2", "In the last quarter of the year")
    said("每美元从 9 月最低时的约 10,000 兹罗提回到 11 月的约 7,000 兹罗提", 9, F["ls_prep_parallel"][0], 11,
         F["ls_prep_parallel"][1])
    said("官方汇率则一步步贬到 12 月底的 6,500 兹罗提", 12, F["ls_prep_official"][1])
    said("12 月两者的差价平均只有 64\\%，是 15 年多来最小的", 12, F["ls_prep_spread"][0], F["ls_prep_spread"][1])
    # the five policies
    assert F["ls_five"][0] == 5
    for i, w in enumerate(("budget balance", "net domestic credit", "devalued and made convertible", "wage bills",
                           "prices would be liberalized"), 1):
        has(f"ls_five_{i}", w)
    say("稳定靠五项互相配合的政策", "一是大幅削减补贴与投资", "二是严控银行体系的净国内信贷", "三是货币贬值并可兑换",
        "四是用税收限制国有企业工资总额的增长", "五是放开价格")
    has("ls_corrective", "one-time corrective inflation")
    # wages
    said("企业的工资总额 1 月最多按零售物价涨幅的 30\\% 增加，此后按 20\\%", 1, F["ls_norm"][1], F["ls_norm"][2])
    said("工资指数化的法律 1989 年底到期以后", F["ls_norm"][0])
    said("超出标准的部分按 200\\% 以上的税率征税", F["ls_tax200"][0])
    assert F["ls_compromise"][0] == 2
    has("ls_compromise", "complete wage liberalization and a wage freeze")
    has("ls_managers", "little taste or power to resist")
    # the budget and the central bank
    has("ls_nbp", "prohibit the NBP from extending credit to the national budget")
    said("1990 年的预算要把赤字从 1989 年超过 GDP 的 8\\% 压到 1\\%", F["ls_deficit"][0], F["ls_deficit"][3],
         F["ls_deficit"][2], F["ls_deficit"][1])
    said("1 月 1 日，波兰的流动国际储备只够从西方进口一个月", 1, F["ls_reserves"][0])
    assert F["ls_reserves"][1] == 1
    has("ls_current", "enterprises are prohibited")
    # the anchor
    has("ls_anchor", "effective nominal anchor")
    has("ls_q1fixed", "fixed throughout the first quarter of 1990")
    has("ls_nospread", "no appreciable spread")
    has("ls_t4_money", "denominated in zlotys")
    money = t4("money")
    said("他们在表 4 里还列了以兹罗提计的实际广义货币，以 1988 年第 4 季为 100", F["ls_t4_title"][0], 1988,
         F["ls_t4_heads"][2], F["ls_t4_heads"][3])
    has("ls_t4_heads", "Real broad money a (index, 1988:4 = 100)")
    said("它 1989 年 3 月是 88，1990 年 1 月降到 32", 1989, 3, money[2], 1990, 1, money[12])
    said("实际货币余额缩到原来的 36\\%（本书的计算）", 100 * money[12] / money[2])
    # the costs
    said("1990 年 3 月，五个主要工业部门的实际工资比 1989 年 11 月低 36\\%", F["ls_realwage"][1], 3,
         F["ls_realwage"][4], 11, F["ls_realwage"][2])
    has("ls_realwage", "during March 1990", "lower than in November of 1989")
    assert F["ls_realwage"][0] == 5
    said("含奖金则低 14\\%", F["ls_realwage"][3])
    said("登记的失业人数从 1 月的不到 5 万人升到 3 月底的约 26.6 万人", 1, F["ls_unemp"][0] / 1e4, 3,
         F["ls_unemp"][1] / 1e4)
    said("这约占 1,800 万劳动力的 1.5\\%", F["ls_unemp"][3] * 100, F["ls_unemp"][2])
    assert abs(100 * F["ls_unemp"][1] / (F["ls_unemp"][3] * 1e6) - F["ls_unemp"][2]) < 0.05
    said("1990 年第 1 季工业的销售产值比上年同期下降约 30\\%", F["ls_output30"][1], 1, F["ls_output30"][0])
    has("ls_output30", "production sold")
    say("按 Lipton 与萨克斯引的唯一全面的工业数据，1990 年第 1 季")
    has("ls_output30", "The only comprehensive data available on industrial activity")
    pol = index("POL", 1989)
    trough = pol.loc[1989:2000].idxmin()
    back = next(y for y in range(1990, 2011) if pol.loc[y] > 100)
    assert trough == 1991
    said("按 Penn World Table 10.01 的数据，波兰的人均 GDP 1991 年比 1989 年低 18\\%，1996 年才回到 1989 年的水平以上（本书的计算）",
         10.01, trough, 1989, 100 - pol.loc[1991], back, 1989)
    # the pitfall
    has("ls_overstate", "greatly overstate the actual decline in real living standards")
    has("ls_queue", "official prices do not capture the effective prices (including queuing)")
    has("ls_queues_gone", "such as medicines, queues have all but disappeared")
    has("ls_inflationtax", "inflation tax", "overstates the real consumption level that it can support")
    say("按物价折算的实际工资高估了它撑得起的消费")
    said("认为自己的物质生活至少不算差的人，1989 年秋天是 13\\%，1990 年 1 月是 20\\%，3 月是 27\\%", 1989,
         F["ls_polls"][0], 1990, 1, F["ls_polls"][1], 3, F["ls_polls"][2])
    has("ls_polls", "last fall")
    has("wd_living", "living standards fell in the early stages of reform")
    say("\\begin{pitfall}[实际工资降了三分之一，生活也就差了三分之一]")
    assert abs(F["ls_realwage"][2] / 100 - 1 / 3) < 0.05


def russia(F, Y, Q):
    assert F["lr_eight"][0] == 8
    say("短短八个月里，指令经济几乎所有集中的运作都停了")
    has("lr_kiosk", '"kiosk boom" of Moscow')
    has("lr_attack", "liberalization of prices and economic activity")
    said("1992 年 1 月 29 日的总统令宣布，凡是没有明令禁止的经济活动都允许", F["lr_decree"][1], 1, F["lr_decree"][0])
    has("lr_decree", "presidential decree", "unless expressly forbidden")
    o = F["lr_oil"]
    said("1992 年夏天，一吨石油约 2,000 卢布，合 10—20 美元", o[0], o[1], o[2], o[3])
    said("这只有世界价格的 10\\%—20\\%", o[4], o[5])
    has("lr_milk", "queues for milk")
    said("预算的国内融资从 1991 年约占 GDP 的 20\\% 降到 1992 年上半年的约 2\\%", F["lr_dom20"][1], F["lr_dom20"][0],
         F["lr_dom20"][3], F["lr_dom20"][2])
    said("开征 28\\% 的增值税", F["lr_vat"][0])
    has("lr_vat", "subsidies, armaments")
    said("从 1990 年约占苏联 GNP 的 37\\% 降到 1992 年第 1 季约占俄罗斯 GNP 的 24\\%", F["lr_rev"][1], F["lr_rev"][0],
         F["lr_rev"][3], 1, F["lr_rev"][2])
    has("lr_rev", "in the first quarter of 1992")
    r = F["lr_rate"]
    said("1992 年 1 月，俄罗斯中央银行把再融资利率从 6\\% 提高到 20\\%", r[2], 1, r[0], r[1])
    said("几个月后它到了 50\\%，最后到 80\\%，准备金要求也逐步定为 20\\%", r[3], r[4], r[5])
    has("lr_revolution", "revolutionary change in the management of the monetary system")
    said("缺口出在第 3 季（本书的概括）", 3)
    has("lr_q3", "In the third quarter", "one third of quarterly GDP")
    has("lr_dissipate", "completely dissipated by hyperinflation")
    said("按世界银行的数据，俄罗斯的消费物价 1993 年上涨 874\\%，1994 年 308\\%，1995 年 197\\%", 1993, cpi().loc[1993],
         1994, cpi().loc[1994], 1995, cpi().loc[1995])
    said("到 1997 年才降到 15\\%", 1997, cpi().loc[1997])
    assert (cpi().loc[1993:1996] > 40).all() and cpi().loc[1997] < 20
    rus = index("RUS", 1990)                       # the workbook's Russia starts in 1990
    trough = rus.idxmin()
    back = next(y for y in range(1991, 2011) if rus.loc[y] >= 100)
    said("按 Penn World Table，俄罗斯的人均 GDP 1998 年最低，只有 1990 年的 57\\%，到 2006 年才回到 1990 年的水平（本书的计算）",
         trough, 1990, rus.loc[trough], back, 1990)
    assert rus.loc[1997] > rus.loc[1996]           # not a fall in every year to 1998: the text says only where it ends
    said("1992 年 7 月登记的失业者只有 25 万人，占劳动力的 0.3\\%", F["lr_unemp"][0], 7, F["lr_unemp"][1] / 1e4,
         F["lr_unemp"][2])
    say("按 Lipton 与萨克斯引的数")


def dualtrack(F, Y, Q):
    has("loc_mao", "Mao, Zedong, 1893-1976")
    said("毛泽东（1893—1976）去世、文化大革命被否定以后，1978 年开始的改革", F["loc_mao"][0], F["loc_mao"][1],
         F["wd_ch1_1978"][0])
    has("wd_ch1_1978", "After the death of Mao Zedong", "joint ventures", "began to liberalize prices")
    has("wd_ch1_rural", "rural economy")
    has("wd_ch1_hrs", "household responsibility system")
    has("wd_ch1_tve", "township and village enterprises")
    said("到 1984 年，改革扩展到城市经济", F["wd_ch1_1984"][0])
    has("loc_deng", "Deng, Xiaoping")
    said("邓小平（1904—1997）", F["loc_deng"][0], F["loc_deng"][1])
    has("wd_deng", "Deng Xiaoping's phrase")
    has("wd_box22_seq", "first to consumer goods and later to intermediate goods")
    has("wd_box22_parallel", "state supply was kept unchanged at the (lower) plan price")
    has("wd_box22_raise", "raised incrementally until it approached the market price")
    b = F["wd_box22_1994"]
    said("到 1994 年底，九成以上的零售价格与八到九成的农产品、中间产品价格已经放开", b[0])
    assert b[1:] == [90, 80, 90]
    say("九成以上", "八到九成")
    said("1992 年最后的食品价格管制取消时，按固定价格出售的食品已不到 20\\%", F["wd_box22_1992"][1],
         F["wd_box22_1992"][0])
    has("wd_box22_1992", "final convergence of the two")
    said("1984 年的工业双轨更明确", F["ro_dual84"][0])
    has("ro_dual_plan", "planned prices were maintained")
    has("ro_dual_plan2", "were enforced")
    has("ro_dual_margin", "keep all profits made on the market track")
    said("Lau、Qian 与 Roland 2000 年把这叫作没有输家的改革", 2000)
    has("lqr_journal", "Journal of Political Economy")
    has("lqr_transfer", "implicit lump")
    has("lqr_enforce", "enforcement of the plan for achieving Pareto improvement",
        "full liberalization of the market track for achieving efficiency")
    say("计划的执行对实现帕累托改进至关重要，市场轨的完全放开对实现效率至关重要", "前提是计划能执行、市场轨完全放开")
    has("wd_box22_costly1", "costly to implement")
    has("wd_box22_costly", "strict enforcement", "corruption")
    has("wd_costs", "rampant corruption and rent seeking", "regional disparities")
    w = F["wd_rev34"]
    said("从 1978 年占 GNP 的 34\\% 降到 1994 年的 17\\%", w[1], w[0], w[3], w[2])
    has("wd_rev_soe", "smaller contributions by state enterprises")
    has("wd_rev34", "Despite rapid economic growth in China")
    say("另一个代价落在财政上（本书的解读）", "尽管经济增长很快，中国政府收入在改革期间的下降也很剧烈")
    said("1988 年的税收承包制正式认可了国有企业谈判纳税", F["wd_contract"][0])
    said("到 1994 年以前，中国一直缺少有效的税收征管", F["wd_taxadmin"][0])
    # the two decisions of December 1993
    said("1994 年的分税制就是冲着收入下降与征管薄弱来的（本书的概括）", F["tx_date"][0] + 1)
    d = F["tx_date"]
    said("1993 年 12 月 15 日，国务院决定从 1994 年 1 月 1 日起实行分税制", d[0], d[1], d[2], d[0] + 1, 1, 1)
    has("tx_jan1", "一九九四年一月一日")
    has("tx_share", "中央财政收入比重不断下降")
    has("tx_split", "中央税、地方税和中央地方共享税")
    has("tx_two", "两套税务机构")
    has("tx_vat", "增值税中央分享百分之七十五，地方分享百分之二十五")
    said("增值税由中央分享 75\\%，地方分享 25\\%", 75, 25)
    said("1994 年建立的国家税务局帮助提高了中央在全部收入中的份额", F["wd_nts"][0])
    has("wd_nts", "has helped increase")
    f = F["fx_date"]
    said("1993 年 12 月 25 日，国务院决定从 1994 年 1 月 1 日起实现汇率并轨", f[0], f[1], f[2], f[0] + 1, 1, 1)
    has("fx_jan1", "一九九四年一月一日")
    has("fx_unify", "实现汇率并轨", "单一的、有管理的浮动汇率制")
    has("fx_retention", "取消外汇留成和上缴")
    said("人民币对美元的官方汇率，年平均 1993 年是 5.76 元，1994 年是 8.62 元", 1993, fx("CHN", 1993), 1994,
         fx("CHN", 1994))
    loss = 1 - fx("CHN", 1993) / fx("CHN", 1994)
    assert abs(loss - 1 / 3) < 0.01
    say("官方汇率一年里贬了约三分之一（本书的计算）")


def example_dualtrack(F):
    r = regimes()
    plan, dual, full = r["plan"], r["dual"], r["full"]
    said("某种产品的需求是$p=10-x$，成本是$C(x)=x^2/2$", A, 2)
    said("计划规定企业按$\\bar p=2$交付$\\bar x=4$", PBAR, XBAR)
    said("（1）利润$2\\times4-16/2=0$。买方得到 4 单位，价值是需求曲线下 0 到 4 的面积 32，付 8，剩余 24（本书的计算）",
         PBAR, XBAR, XBAR ** 2, 2, plan["profit"], XBAR, 0, XBAR, plan["value"], plan["paid"], plan["surplus"])
    p, x = r["p"], r["x"]
    said("市场价格由$10-x=x$定出，$p=5$，$x=5$", A, p, x)
    said("利润$2\\times4+5\\times1-25/2=0.5$", PBAR, XBAR, p, x - XBAR, x * x, 2, dual["profit"])
    said("买方得到 5 单位，价值 37.5，付 13，剩余 24.5。两方都比只有计划时多（本书的计算）", x, dual["value"], dual["paid"],
         dual["surplus"])
    assert dual["profit"] > plan["profit"] and dual["surplus"] > plan["surplus"]
    said("（3）利润$5\\times5-12.5=12.5$，买方剩余$37.5-25=12.5$，比只有计划时少了 11.5（本书的计算）", p, x, cost(x),
         full["profit"], full["value"], full["paid"], full["surplus"], plan["surplus"] - full["surplus"])
    transfer = (p - PBAR) * XBAR
    said("双轨与完全放开的总剩余都是 25", dual["total"])
    assert abs(dual["total"] - full["total"]) < 1e-9
    said("$(p-\\bar p)\\bar x=3\\times4=12$，正好是买方在两种安排之间的差额（本书的推导）", p - PBAR, XBAR, transfer)
    assert abs(transfer - (dual["surplus"] - full["surplus"])) < 1e-9
    assert abs(transfer - (full["profit"] - dual["profit"])) < 1e-9
    # the caption of fig:tr_dualtrack: the small triangle from 4 to 5 units is the gain of the dual track over the plan
    tri = quad(lambda q: demand(q) - mc(q), XBAR, x)[0]
    assert abs(tri - (dual["total"] - plan["total"])) < 1e-9
    said("计划量$\\bar x=4$按$\\bar p=2$交付，市场价格$p=5$", XBAR, PBAR, p)
    said("深色的小三角是从 4 单位增加到 5 单位得到的剩余", XBAR, x)
    said("需求$p=10-x$与边际成本$x$", A)


def output(F, Y, Q):
    has("loc_blanchard", "Blanchard, Olivier (1948-)")
    said("布兰查德（Olivier Blanchard，1948 年生）与 Kremer 1997 年看的是官方数字", F["loc_blanchard"][0],
         F["bk_journal"][0])
    tb = F["bk_tenof15"]
    said("前苏联 15 个国家里有 10 个，1996 年的 GDP 估计不到 1989 年的一半", tb[1], tb[0], tb[2], tb[3])
    has("bk_unofficial", "shift to unofficial, unreported activities")
    k = F["bk_kk35"]
    said("前苏联地区 1989—1994 年 GDP 实际下降了 35\\%", k[1], k[2], k[3])
    e = F["wd_elec"]
    said("1989—1994 年中东欧 5 国的 GDP 平均下降约 16\\%", e[2], e[3], e[1], e[0])
    said("前苏联的 11 个新独立国家下降约 30\\%", e[5], e[4])
    has("wd_elec", "eleven NIS")
    has("wd_elec_bound", "lower bound to the output decline")
    has("wd_elec", "they suggest")                       # estimates the World Bank cites
    say("按世界银行引用的用电量估计")
    has("wd_overzealous", "blamed overzealous stabilization")
    assert F["wd_three"][0] == 3
    has("wd_three", "demand shifts due to liberalization", "the collapse of the CMEA and the Soviet Union",
        "supply disruptions")
    say("下降主要由三个因素驱动", "二是苏联集团的经济互助委员会（经互会）与苏联本身的解体")
    has("bk_frontier", "far inside their production frontier", "output to increase")
    has("bk_coercive", "coercive power of the central planner")
    has("bk_paired1", "For many inputs", "only one supplier", "For many of their goods", "only one buyer")
    say("布兰查德与 Kremer 从一个矛盾讲起（本书的概括）", "去掉扭曲，产出本该上升才对\\cite{blanchard1997}",
        "许多投入品，企业只知道一家供应商，许多产品也只知道一家买主")
    has("bk_paired", "knows only the supplier it was paired with")
    has("bk_chain", "requires n steps of production", "different state firm")
    has("bk_value", "Intermediate goods have a value of zero", "normalized to one")
    said("最终产品的价格是 1", F["bk_value"][1])
    has("bk_c", "alternative use for the input equal to c")
    has("bk_sunk", "before it has produced the good")
    has("bk_nash", "equal division of the surplus")
    has("bk_half", "the first intermediate producer receives (1/2)n")
    has("bk_cond", "If c , (1/2)n")                   # the text layer prints ',' for '<'
    has("bk_loss", "1 2 (1/2)n")                      # and '2' for the minus sign
    has("bk_complex", "the smaller the private opportunities needed to trigger the collapse")
    assert F["bk_two"][0] == 2
    has("bk_two", "the improvement in private opportunities, and the loss of coercive power")
    say("崩溃要两个条件同时出现")
    has("bk_coerce_nofall", "output would not decline")
    # China
    has("bk_china_rise", "output has risen during transition in China")
    has("bk_china_reasons", "several reasons")
    has("bk_china_low", "lower level of industrial development", "many small factories")
    has("bk_china_quota", "quotas for delivery of materials to state factories")
    has("bk_china_commit", "commitment to maintain state firms, using subsidies if necessary", "may have lengthened horizons")
    say("他们在结论里拿中国作对照", "这可能拉长了企业的眼光")
    say("一是工业化程度较低", "二是政府保持着政治控制", "三是政府承诺维持国有企业")


def example_chain(F):
    s3, s5 = chain_share(3), chain_share(5)
    said("设初级产品的私人机会$c=0.1$", C_SET)
    said("（1）链条有 3 道工序时", 3)
    said("（2）5 道呢？（3）5 道工序的链条断了以后", 5, 5)
    said("$(1/2)^3=0.125>0.1$", 1, 2, s3, C_SET)
    assert s3 > C_SET
    said("$(1/2)^5\\approx0.031<0.1$", 1, 2, s5, C_SET)
    assert s5 < C_SET
    # with c = 0.1 the chain's output 1 is replaced by the private output c: total output falls by 1 - c; the bound
    # 1 - (1/2)^n of eq:transition-chain is the fall when c is just above (1/2)^n
    said("（3）链条的产出 1 全部损失，换来的私人产出只有 0.1，总产出下降 0.9（本书的计算）", 1, C_SET, 1 - C_SET)
    said("式中的上限$1-0.031\\approx0.97$，是$c$刚超过门槛、链条刚好断开时的下降（本书的推导）", 1, s5, 1 - s5)
    assert 1 - C_SET < 1 - s5
    said("产出下降多少？与式中的上限比呢？")


def india(F, Y, Q):
    has("in_plan40", "four decades of planning for industrialisation")
    say("它也有四十年的工业化计划")
    bd = F["bs91_date"]
    said("1991 年 7 月 24 日，财政部长曼莫汉·辛格（Manmohan Singh，1932—2024）向议会提交 1991—1992 年度的预算", bd[3], 7,
         bd[2], F["gnd_singh_b"][0], F["gnd_singh_x"][0], bd[0], 1900 + bd[1])
    has("bs91_date", "Budget 1991-92 Speech of Shri Manmohan Singh Minister of Finance 24th July, 1991")
    assert F["loc_singh"][0] == F["gnd_singh_b"][0]
    has("in_crisis", "barely a month ago", "deep crisis")
    said("尽管 1990 年 7 月与 1991 年 1 月向基金组织借了大笔款项", F["in_imf"][0], 7, F["in_imf"][1], 1)
    has("in_imf", "International Monetary Fund", "sharp reduction in our foreign exchange reserves")
    crore = 1e7                                           # one crore is ten million (本书的换算)
    said("当时的外汇储备约 250 亿卢比，只够两个星期的进口", F["in_fortnight"][0] * crore / 1e8)
    has("in_fortnight", "Rs.2500 crores", "a mere fortnight")
    said("他用的数是 2,500 克若尔，克若尔是印度的计数单位，等于一千万（本书的换算）", F["in_fortnight"][0])
    d = F["in_deficit8"]
    said("1990—1991 年度中央政府的财政赤字超过 GDP 的 8\\%，1980 年代初是 6\\%", d[1], d[1] + 1, d[0], d[3], d[2])
    said("这一年批发物价上涨 12.1\\%，消费物价上涨 13.6\\%", F["in_wpi"][2], F["in_cpi"][0])
    j = F["in_jul13"]
    said("7 月 1 日与 3 日的两次汇率调整", 7, j[0], j[1])
    has("in_qr", "the beginning of a transition from a regime of quantitative restrictions to a price based mechanism")
    say("危机的一个根源在财政（本书的概括）", "标志着开始从数量管制转向价格机制")
    said("卢比对美元的年平均官方汇率 1990 年是 17.50，1991 年是 22.74，1992 年是 25.92", 1990, fx("IND", 1990), 1991,
         fx("IND", 1991), 1992, fx("IND", 1992))
    ind = perhead("IND")
    falls = [y for y in range(1985, 2011) if ind.loc[y] < ind.loc[y - 1]]
    assert falls == [1991]
    said("按 Penn World Table，印度的人均 GDP 只在 1991 年比上年低约 1\\%，1992 年就超过了 1990 年（本书的计算）", 1991,
         round(-pct(ind.loc[1991], ind.loc[1990])), 1992, 1990)
    assert 0.5 < -pct(ind.loc[1991], ind.loc[1990]) < 1.5
    assert ind.loc[1992] > ind.loc[1990]
    said("\\begin{case}{印度 · 1991 · 危机推出的改革}", 1991)


def debate(F, Y, Q):
    has("ro_window", '"window of opportunity"')
    w = F["wd_big_bang"]
    said("1990 年 1 月一次放开 90\\% 的价格，取消大部分贸易壁垒，让货币在经常账户下可兑换", w[1], 1, w[0])
    has("wd_big_bang", "eliminating most trade barriers", "convertible for current transactions all at once")
    said("世界银行 1996 年的结论是", F["wd_title"][0])
    has("wd_answer", "faster and more consistent reform is better")
    has("wd_stronger", "smaller output decline", "stronger recovery")
    noted("wd_stronger", "the caption of Figure 2.2")
    say("它在一幅图的标题里写道，放开得越彻底、越持久")
    has("wd_slower", "slower adjustment has not meant a smaller drop in output")
    has("ro_constituency", "creating constituencies for further reforms")
    has("ro_rents", "without eliminating preexisting rents")
    has("ro_nolosers", "without creating losers", "without violating political constraints")
    say("所以没有输家，也就不违背政治约束", "瓦解得以减轻")
    has("ro_disorg", "disorganization effects of price liberalization can be reduced")
    has("bk_gradualism", "justification for gradualism")
    has("lr_oil", "world price")
    said("第 3 季又放松了预算与信贷", 3)
    said("匈牙利放开得早、调整拖到 1995 年，仍没能避免深度衰退", F["wd_hungary"][0])
    has("wd_hungary", "relatively liberalized economy", "deep transformational recession")
    has("ro_failed", "would probably have failed", "contract enforcement difficult")
    said("Roland 认为，1991 年政变失败以后政府随之瓦解，合同难以执行，双轨若在那里试行，很可能也会失败", F["ro_failed"][0])
    has("bk_limited", "limited")
    has("bk_against", "factors outside the model still militate strongly against subsidizing state firms")
    say("布兰查德与 Kremer 自己也说，他们的模型只为渐进提供了有限的理论依据，模型之外的因素仍强烈反对补贴国有企业")
    has("ls92_advisors", "former advisors to the Polish government", "current advisors to the Russian government")
    said("1992 年他们说自己是波兰政府的前顾问、俄罗斯政府的现任顾问", F["lr_start"][0])
    has("ls92_shock", "'Shock Therapy'")
    say("这种一步到位的办法常被叫作\\textbf{休克疗法}（shock therapy）")
    has("wd_nosimple", "no single or simple answer")
    has("wd_china_both", "both a successful reformer and a gradual one")
    has("wd_gdr_title", "The instant transition")
    say("转轨最快的是东德，几乎一夜之间就完成了")
    has("wd_gdr_pop", "a quarter of western Germany's population", "a mere tenth of its gross domestic product")
    say("统一时东部有西部四分之一的人口，GDP 却只有西部的十分之一")
    has("wd_gdr_inst", "market-proven institutional and legal framework")
    said("统一带来了现成的制度与近 7,000 亿美元的资金", F["wd_gdr_700"][0] * 10)
    has("wd_gdr_700", "close to $700 billion")
    has("wd_gdr_wage", "highest in the world", "mass unemployment")
    said("要不是提前退休等计划，失业率会超过 30\\%", F["wd_gdr_30"][0])
    has("ro_recover", "ability to enforce the law and to protect property rights", "seems to be a key reason",
        "not facing the prospect of entry to the European Union")
    say("一个关键原因似乎在于执法与保护产权的能力")
    # the second debate
    has("wd_somesay", "gradualism contributed to the reforms' success")
    has("wd_key", "in both countries, was the reforms themselves")
    has("wd_fit", "initial conditions")
    assert F["wd_fit"][0] == 2
    has("wd_vietnam", "Vietnam was broader and faster")
    said("越南放开得比中国更广、更快，产出照样年均增长 7\\% 以上", F["wd_vietnam7"][0])
    # Roland's sentence answers those who dismiss China's experience because China is not a democracy (the sentence
    # before it, PDF p. 14): it is put on the side of the design, not as a concession
    has("ro_disentangle", "However, it is very difficult to disentangle", "uniquely due to the absence of democracy")
    say("常有人以中国不是民主国家为由看轻它的经验；Roland 回应说，中国的转轨哪些方面纯粹出于没有民主，很难分清")
    assert "Roland 自己也承认" not in tex_text()
    say("布兰查德与 Kremer 列的三个原因，也有两个属于起点与政治控制（本书的解读）",
        "配额继续执行正是布兰查德与 Kremer 列的第二个原因")


def sources_box(F, Y, Q):
    box = tex_text()[tex_text().index("\\begin{deeper}[史料说明]"):tex_text().index("\\end{deeper}")]
    has("lqr_title", "Reform without Losers")
    assert "title page and abstract" in version("lqr_59") and "2 PDF pages" in version("lqr_59")
    said("Lau、Qian 与 Roland（2000）只读到 Roland 网站上的标题页与摘要", 2000)
    said("模型按摘要与 Roland（2002）的转述", 2002)
    said("Roland（2002）用的是他网站上的作者稿，页码按 PDF", 2002)
    said("表 4 的栏目名在页面图像上核对（本书的核对）", F["ls_t4_title"][0])
    assert "author's version" in version("rol02_59")
    has("ro_title", "The Political Economy of Transition")
    said("Naughton（1995）与科尔奈的《通向自由经济之路》没有读到", 1995)
    assert "Naughton (1995)" in meta()["notes"] and "Naughton（1995）" in box
    said("国务院 1993 年的两份文件按维基文库的录入本", F["tx_date"][0])
    has("tx_from", "国务院公报")
    has("fx_quality", "Textquality|50%")
    assert "50 per cent proofread" in version("fx89_59")
    say("外汇的那一份标注为校对未完成")
    said("俄罗斯的消费物价用第 1 章的快照，世界银行没有 1993 年以前的数", 1, cpi().index.min())
    assert "none for Russia before 1993" in load_snapshot(CPI)[1]["notes"]
    # the inconsistencies
    said("Lipton 与萨克斯在一处说俄罗斯 1992 年 1 月的消费物价上涨了 250\\%，在另一处说是 245\\%", F["lr_250"][1], 1,
         F["lr_250"][0], F["lr_245"][2])
    has("lr_245", "245 percent monthly increase in January")
    c89 = chain(t4("inflation")[:12])
    said("他们的表 4 按月连乘，1989 年全年是 7.4 倍。", 4, 1989, c89)
    said("他们在表 3 的注里说消费物价上涨 636\\%，即 7.36 倍。两者相差不到 1\\%（本书的核对）", 3, F["ls_636"][0],
         1 + F["ls_636"][0] / 100, math.ceil(100 * abs(c89 / (1 + F["ls_636"][0] / 100) - 1)))
    noted("ls_636", "a note to Table 3")
    assert abs(c89 / (1 + F["ls_636"][0] / 100) - 1) < 0.01
    # rounding alone does not close the gap: with every monthly rate at the bottom of its rounding the chain is still
    # above 7.365, the top of 636% rounded (so the source box does not blame the rounding)
    low = chain([x - 0.05 for x in t4("inflation")[:12]])
    assert low > 1 + (F["ls_636"][0] + 0.5) / 100 - 1e-4
    assert "差在月度数的舍入" not in tex_text()
    said("官方数字常常夸大转轨中的下降\\cite{blanchard1997,wdr1996}，几个来源用的数据与时段也不同")
    has("bk_unofficial", "shift to unofficial, unreported activities")
    has("wd_russia40a", "after adjusting for these biases")
    # Roland's three periods (two years after 1989; four years after 1991; the decade after 1984) and the World Bank's
    has("ro_poland", "in the two years after price liberalization started in 1989")
    has("ro_russia", "in the four years following the beginning of transition in 1991")
    has("ro_china", "grew by almost 80 percent over the following decade")
    assert F["ro_poland"][:3] == [20, 2, 1989] and F["ro_russia"][:3] == [40, 4, 1991] and F["ro_china"][:2] == [1984, 80]
    said("Roland 说，波兰的 GDP 在两年里下降约 20\\%，俄罗斯在 1991 年以后的四年里下降约 40\\%，中国在 1984 年以后的十年里增长近 80\\%",
         F["ro_poland"][0], F["ro_russia"][2], F["ro_russia"][0], F["ro_china"][0], F["ro_china"][1])
    has("wd_russia40a", "in Russia, for example, out")
    has("wd_russia40", "put fell by about 40 percent during 1990-95")
    said("世界银行说俄罗斯 1990—1995 年下降约 40\\%", F["wd_russia40"][1], 1995, F["wd_russia40"][0])
    p89, r91, c84 = F["ro_poland"][2], F["ro_russia"][2], F["ro_china"][0]
    said("按 Penn World Table，同样的时段里波兰下降 18\\%，俄罗斯下降 35\\%，中国增长 76\\%（本书的计算）",
         -pct(real("POL", p89 + 2), real("POL", p89)), -pct(real("RUS", r91 + 4), real("RUS", r91)),
         pct(real("CHN", c84 + 10), real("CHN", c84)))
    said("按世界银行的时段，俄罗斯下降 38\\%（本书的计算）", -pct(real("RUS", 1995), real("RUS", 1990)))
    said("Maddison 项目 2023 年版里俄罗斯与乌克兰的数，和 Penn World Table 相差很大", 2023)
    mr, mu = mindex89("RUS"), mindex89("UKR")
    m_back = next(y for y in range(1990, 2011) if mr.loc[y] >= 100)
    said("按 Maddison 项目，俄罗斯的人均 GDP 2003 年就回到 1989 年的水平，2010 年是 1989 年的 1.7 倍（本书的核对）",
         m_back, 1989, 2010, 1989, mr.loc[2010] / 100)
    said("乌克兰 2010 年也还有 1989 年的 95\\%（本书的核对）", 2010, 1989, mu.loc[2010])
    # Penn World Table's Russia is back to its 1990 level only in 2006 and Ukraine at 71% of 1990 in 2010 (legacy())
    assert m_back + 3 <= next(y for y in range(1991, 2011) if index("RUS", 1990).loc[y] >= 100)
    assert mu.loc[2010] - index("UKR", 1990).loc[2010] > 20
    say("Maddison 项目没有按国别写明俄罗斯这些年的来源，也没有写明领土范围，本书的产出数字因此用 Penn World Table（本书的设定）")
    mm = load_snapshot(MPD)[1]
    assert "the territory behind each figure is not stated" in mm["notes"]
    assert "names no source by country" in mm["notes"] and mm["sources_by_country"]["RUS"] == []
    say("Brookings 网站上的扫描本，文字层把词连在一起")


def legacy(F, Y, Q):
    has("wd_cheapcredit", "cheap credit", "lost efficiency")
    has("wd_saving96", "high national saving", "without fundamentally destabilizing the economy")
    has("ck_transition", "transition of many former socialist economies")
    has("ck_soe", "typically funded by state-owned banks")
    say("国有企业、地方政府与银行信贷后来怎样纠缠在一起，是\\chref{ch:chinacredit}的题目")
    said("俄罗斯的财政问题拖到了 1998 年", 1998)
    said("消费物价 1998 年上涨 27.7\\%，1999 年又上涨 85.7\\%", 1998, cpi().loc[1998], 1999, cpi().loc[1999])
    rus, ukr = index("RUS", 1990), index("UKR", 1990)
    said("按 Penn World Table，俄罗斯的人均 GDP 2010 年比 1990 年高 11\\%，乌克兰只有 1990 年的 71\\%（本书的计算）", 2010, 1990,
         rus.loc[2010] - 100, 1990, ukr.loc[2010])
    has("ro_geo", "geopolitical factors are quite important")
    has("ro_eu", "virtually nil")
    has("ro_satellite", "satellite country of the Soviet empire", "western block")
    has("ro_credibility", "focuses expectations and gives credibility")
    has("ro_reverse", "cost of reversing transition policies")


def takeaways(F, Y, Q):
    said("俄罗斯 1992 年 1 月物价上涨 250\\%，三个月后过剩货币消失", F["lr_250"][1], 1, F["lr_250"][0])
    infl = t4("inflation")
    said("波兰 1990 年一次放开价格、贬值并可兑换，同时管住预算、信贷与工资，月通胀从 78.6\\% 降到 4.7\\%", 1990, infl[12],
         infl[14])
    said("却在 1992 年第 3 季放松了预算与信贷，高通胀拖到 1995 年", 1992, 3, 1995)
    assert cpi().loc[1995] > 100 and cpi().loc[1996] < 50
    said("1994 年，中国用分税制应对中央财政收入比重的下降，又用汇率并轨结束了汇率的双轨", F["tx_date"][0] + 1)


def selfcheck(F, Y, Q):
    said("若计划量$\\bar x=6$，大于市场的产量 5", 6, market()[1])
    # x̄ = 6 > 5: the firm must produce 6, where marginal cost exceeds the demand price, and it makes a loss
    xb = 6.0
    assert mc(xb) > demand(xb) and dual_profit(demand(xb), xb, PBAR, xb, cost) < 0
    say("计划量超过市场的产量时，企业的产量就是$\\bar x$，边际成本高于市场价格，配置不再有效率，企业还要承担亏损")
    said("链条从 3 道工序增加到 4 道", 3, 4)
    said("$(1/2)^4=0.0625$，私人机会超过最终产品价值的约 6\\% 就会让链条停下", 1, 2, chain_share(4), 100 * chain_share(4))
    said("为什么说印度 1991 年的改革与波兰 1990 年的改革都是危机推出来的", 1991, 1990)
    say("印度遇到外汇储备只够两星期进口的危机，波兰遇到恶性通胀")
    say("$P/\\bar P=M/(k\\bar PY)$与$k$成反比")


def ending(F, Y, Q):
    said("可西欧自己的汇率在 1992 年出了一场危机", 1992)
    said(NEXT, 1992)
    assert "\\guidequestion{" + NEXT in (ROOT / "zh" / "ch60_euro.tex").read_text(encoding="utf-8")


# ---------------------------------------------------------------------------------------------------
# The compare boxes
def compare_cells(F) -> None:
    """The numbers and the direction words of the three boxes, from the rows and the data."""
    infl = t4("inflation")
    money = t4("money")
    said("\\begin{compare}{西德 1948 年与波兰 1990 年}{西德 1948 年}{波兰 1990 年}", 1948, 1990, 1948, 1990)
    said("较大的旧存款最终按 100 比 6.5 换成它", 100, 6.5)
    said("不换货币，放开价格，实际广义货币降到 1989 年 3 月的 36\\%（本书的计算）", 1989, 3, 100 * money[12] / money[2])
    said("{只剩约 5\\% 的消费价格受管制\\cite{lipton1990}}", F["ls_controls5"][1])
    said("每美元 9,500 兹罗提的固定汇率", F["ls_devalue"][2])
    said("1948 年 6—12 月，工业品的生产者价格涨了 14\\%，食品涨了 18\\%", 1948, 6, 12, 14, 18)
    jfm = chain(infl[12:15])                       # the monthly average price level of March over December's
    said("1990 年 1—3 月，月平均的物价涨到 12 月的 2.3 倍（本书的计算）", 1990, 1, 3, 12, jfm)
    say("西德把多余的钱砍掉，物价涨得少；波兰让物价把多余的钱吃掉，物价先跳一级（本书的对照）")
    assert 18 < 100 * (jfm - 1)
    # Poland and Russia
    said("\\begin{compare}{波兰 1990 年与俄罗斯 1992 年}{波兰 1990 年}{俄罗斯 1992 年}", 1990, 1992, 1990, 1992)
    said("{能源仍受管制，石油只有世界价格的 10\\%—20\\%\\cite{lipton1992}}", F["lr_oil"][4], F["lr_oil"][5])
    said("\\cmprow{头一个月的物价}{比上月高 78.6\\%\\cite{lipton1990}}{上涨 250\\%\\cite{lipton1992}}", infl[12],
         F["lr_250"][0])
    said("{第 3 季的货币融资可能高达当季 GDP 的三分之一\\cite{lipton1992}}", 3)
    # months since the start: Poland's reform began in January 1990 (March is its third month), Russia's in January 1992
    assert F["ls_jan1"][0] == 1 and F["lr_aug9"][1] == F["lr_start"][0] == 1992
    said("\\cmprow{此后的月通胀}{第 3 个月（3 月）降到 4.7\\%\\cite{lipton1990}}{第 8 个月（8 月）仍在 9\\% 左右\\cite{lipton1992}}",
         3, 3, infl[14], 8, 8, F["lr_aug9"][0])
    # back to the level of the year before the reform: Poland's 1989 (reform 1990), Russia's 1991 (reform 1992)
    pol = index("POL", 1989)
    rus = index("RUS", 1991)
    back_p = next(y for y in range(1990, 2011) if pol.loc[y] > 100)
    back_r = next(y for y in range(1992, 2011) if rus.loc[y] > 100)
    assert F["ls_jan1"][1] == 1990 and F["lr_start"][0] == 1992
    said("\\cmprow{人均 GDP 回到改革前一年的水平}{1996 年（本书的计算）}{2006 年（本书的计算）}", back_p, back_r)
    said("高通胀拖到 1995 年，从改革开始算，产出的回升也多用了八年（本书的对照）", 1995)
    assert (back_r - F["lr_start"][0]) - (back_p - F["ls_jan1"][1]) == 8
    said("俄罗斯在第 3 季松了口", 3)
    # shock therapy and the dual track
    said("\\cmprow{代表}{Lipton 与萨克斯；世界银行 1996 年的报告}", F["wd_title"][0])
    said("{一次放开，只留约 5\\% 受管制\\cite{lipton1990}}", F["ls_controls5"][1])
    said("计划内冻结，计划外放开；1994 年底九成以上的零售价格放开", F["wd_box22_1994"][0])
    assert money[12] < money[2] and t4("wage")[14] < t4("wage")[11]       # 实际货币与实际工资大降
    say("{持币者与拿工资的人，实际货币与实际工资大降\\cite{lipton1990}}")
    falls_p = [y for y in range(1985, 2011) if pol.loc[y] < pol.loc[y - 1]]
    assert pol.loc[1990] < pol.loc[1989] and pol.loc[1991] < pol.loc[1990] and pol.loc[1992] > pol.loc[1991]
    said("{波兰的人均 GDP 先降后升，1996 年回到 1989 年以上（本书的计算）}", back_p, 1989)
    chn = perhead("CHN")
    falls = [y for y in range(1985, 2011) if chn.loc[y] < chn.loc[y - 1]]
    assert falls == [1989, 1990, 1998], falls
    worst = max(-pct(chn.loc[y], chn.loc[y - 1]) for y in falls)
    said("{中国的人均 GDP 只在 1989、1990 与 1998 年比上年略低，每次不到 2\\%（本书的计算）}", *falls, None)
    assert worst < 2
    assert falls_p                                              # Poland's per head output fell in some years
    say("一次清掉，还是让它们在新体制旁边慢慢缩小（本书的概括）")
    print("ok the numbers and the direction words of the compare boxes")


# ---------------------------------------------------------------------------------------------------
def figures_data() -> None:
    """What the figures and their captions assert of their data."""
    F_ = facts()
    assert all(v is not None for v in t4("inflation")) and all(v is not None for v in t4("official"))
    assert all(v is not None for v in t4("ratio"))
    said("(a) 月通胀率（\\%），1989 年 1 月—1990 年 3 月，浅色是 1989 年，深色是 1990 年", 1989, 1, 1990, 3, 1989, 1990)
    said("据 Lipton 与萨克斯的表 4", F_["ls_t4_title"][0])
    assert len(T4) == 15
    m = pwt()
    for c in ("POL", "CHN", "IND"):
        assert all((c, y) in m.index for y in range(1985, 2011))
    assert all(("RUS", y) in m.index for y in range(1990, 2011)) and ("RUS", 1989) not in m.index
    said("转轨中的人均 GDP，1985—2010 年，以 1990 年为 100，俄罗斯从 1990 年开始", 1985, 2010, 1990, 100, 1990)
    said("人均 GDP 是按 2017 年本国价格计的实际 GDP 除以人口，据 Penn World Table 10.01", 2017, 10.01)
    sm = load_snapshot(PWT)[1]
    assert "constant 2017 national prices" in sm["definitions"]["rgdpna"]
    assert "row pwt_license of oil_facts" in sm["license"] and "row pwt_cite of oil_facts" in sm["license"]
    has("pwt_license", "CC-BY-4.0")
    has("pwt_cite", "The Next Generation of the Penn World Table")
    print(f"ok the data of the figures: {len(T4)} months of Table 4, {2010 - 1985 + 1} years of four economies")


def poland_panels() -> dict:
    """The data of fig:tr_poland: monthly inflation, the official rate and the parallel rate (official × ratio)."""
    labels = [f"{y}-{m:02d}" for y in (1989,) for m in range(1, 13)] + ["1990-01", "1990-02", "1990-03"]
    off, ratio = t4("official"), t4("ratio")
    return {"months": labels, "inflation": t4("inflation"), "official": off,
            "parallel": [o * r for o, r in zip(off, ratio)]}


def dual_panels() -> dict:
    r = regimes()
    return {"A": A, "xbar": XBAR, "pbar": PBAR, "p": r["p"], "x": r["x"],
            "bars": {k: (r[k]["profit"], r[k]["surplus"]) for k in ("plan", "dual", "full")}}


def output_panels() -> dict:
    """fig:tr_output: GDP per head, 1990 = 100, 1985-2010 (Russia from 1990)."""
    return {c: index(c, 1990).loc[1985:2010] for c in ("POL", "RUS", "CHN", "IND")}


# ---------------------------------------------------------------------------------------------------
# 5. The book
# the life dates other chapters give (checked there against their records): words, chapter
OTHER_LIVES = [("Jeffrey D. Sachs，1954 年生", "ch51_latamdebt"), ("János Kornai，1928—2021", "ch43_planned"),
               ("Olivier Blanchard，1948 年生", "ch57_labor"), ("毛泽东（1893—1976）", "ch43_planned")]
# what other chapters tell: (words of this chapter, chapter where it is told, words there)
EVENTS = [("\\chref{ch:planned}讲过，科尔奈（János Kornai，1928—2021）把这样的经济叫作短缺经济", "ch43_planned",
           "科尔奈（János Kornai，1928—2021）1980 年出版了《短缺经济学》"),
          ("换货币：德国马克是新的货币，较大的旧存款最终按 100 比 6.5 换成它（\\chref{ch:reconstruction}）", "ch35_reconstruction",
           "较大的帝国马克存款最终按 100 比 6.5 换成了德国马克"),
          ("放开几乎全部工业制成品的价格（\\chref{ch:reconstruction}）", "ch35_reconstruction", "放开几乎全部工业制成品的价格"),
          ("1948 年 6—12 月，工业品的生产者价格涨了 14\\%，食品涨了 18\\%（\\chref{ch:reconstruction}）",
           "ch35_reconstruction", "6—12 月工业品的生产者价格涨了 14\\%，食品涨了 18\\%"),
          ("\\chref{ch:soviet}与\\chref{ch:planned}讲的软预算约束在转轨中又回来了", "ch43_planned", "软预算约束"),
          ("\\chref{ch:soviet}与\\chref{ch:planned}讲的软预算约束", "ch31_soviet", "软预算约束"),
          ("\\chref{ch:japanbubble}引 Caballero、Hoshi 与 Kashyap 的话说，在许多转轨经济里", "ch58_japanbubble",
           "与人们用来描述许多前社会主义经济向市场经济转轨初期的诊断相似"),
          ("国有企业由国有银行供给资金继续经营，压抑了私人部门", "ch58_japanbubble", "通常由国有银行供给资金，压抑了私人部门"),
          ("\\chref{ch:intro}讲过，这一年卢布短期国债违约，卢布贬值，消费物价 1998 年上涨 27.7\\%，1999 年又上涨 85.7\\%",
           "ch01_intro", "消费价格上涨 27.7\\%，1999 年又上涨 85.7\\%"),
          ("卢布短期国债违约", "ch01_intro", "卢布债违约，卢布贬值"),
          ("\\chref{ch:solow}讲过，苏联的投资在上升，增长率却一个十年比一个十年低", "ch40_solow",
           "苏联是这个预测的一个极端的检验，投资在上升，增长率却一个十年比一个十年低"),
          ("汇率与财政碰在一起的危机，是\\chref{ch:emcrises}的题目", "ch61_emcrises", "\\label{ch:emcrises}"),
          ("是\\chref{ch:chinacredit}的题目", "ch72_chinacredit", "\\label{ch:chinacredit}"),
          ("\\chref{ch:japanbubble}讲过，日本的银行给僵尸企业续贷的那些年，东欧与苏联解体后的各国正在拆掉计划经济", "ch58_japanbubble",
           "日本的银行给僵尸企业续贷的那些年，东欧与苏联解体后的各国正在拆掉计划经济"),
          (NEXT, "ch60_euro", "\\guidequestion{" + NEXT)]
# the chapters this one names, and where their labels are
LATER = {"ch:planned": "ch43_planned", "ch:hyperinflation": "ch52_hyperinflation", "ch:japanbubble": "ch58_japanbubble",
         "ch:reconstruction": "ch35_reconstruction", "ch:soviet": "ch31_soviet", "ch:chinacredit": "ch72_chinacredit",
         "ch:intro": "ch01_intro", "ch:emcrises": "ch61_emcrises", "ch:solow": "ch40_solow"}
# the chapters that point here
POINTERS = ("ch01_intro", "ch31_soviet", "ch35_reconstruction", "ch40_solow", "ch43_planned", "ch52_hyperinflation",
            "ch61_emcrises", "ch72_chinacredit")
# the persons of this chapter: their first mention gives the dates of the records
PERSONS = (("巴尔采罗维奇", "巴尔采罗维奇（Leszek Balcerowicz，1947 年生）"), ("盖达尔", "盖达尔（Yegor Gaidar，1956—2009）"),
           ("萨克斯", "萨克斯（Jeffrey D. Sachs，1954 年生）"), ("科尔奈", "科尔奈（János Kornai，1928—2021）"),
           ("毛泽东", "毛泽东（1893—1976）"), ("邓小平", "邓小平（1904—1997）"),
           ("布兰查德", "布兰查德（Olivier Blanchard，1948 年生）"), ("辛格", "曼莫汉·辛格（Manmohan Singh，1932—2024）"))


def book(F, Q):
    """Life dates and what other chapters tell."""
    t = tex_text()
    for words, ch in OTHER_LIVES:
        assert words in t and words in chapter(ch), (words, ch)
    for here, ch, there_ in EVENTS:
        assert here in t, here
        assert there_ in chapter(ch) or there_ in (ROOT / "zh" / f"{ch}.tex").read_text(encoding="utf-8"), (ch, there_)
    named = set(re.findall(r"\\chref\{(ch:[^}]+)\}", t)) | set(re.findall(r"\\nameref\{(ch:[^}]+)\}", t))
    assert named == set(LATER), sorted(named ^ set(LATER))
    for label, ch in LATER.items():
        assert f"\\label{{{label}}}" in (ROOT / "zh" / f"{ch}.tex").read_text(encoding="utf-8"), (label, ch)
    for ch in POINTERS:
        assert re.search(r"\\(?:chref|ref|nameref)\{ch:transition\}", chapter(ch)), ch
    # the people of this chapter: each named once with the dates of the records, before any other mention
    body = t[t.index("\\end{chapterguide}"):]
    for name, words in PERSONS:
        assert body.count(words) == 1, name
        assert body.index(name) == body.index(words) + words.index(name), name     # the first mention gives the dates
    # Kornai's dates (Chapter 43's records): GND's death year, LoC's birth date
    assert 1900 + F["loc_kornai_note"][2] == F["gnd_kornai"][1]
    print(f"ok {len(OTHER_LIVES)} persons of other chapters, {len(EVENTS)} statements of other chapters, "
          f"{len(LATER)} other chapters named, {len(POINTERS)} chapters point here, {len(PERSONS)} persons first named "
          f"with their dates")


# the bibliography item of each document of the snapshots
ITEM_OF = {"ls90_59": "lipton1990", "ls90img_59": "lipton1990", "ls92_59": "lipton1992", "bk97_59": "blanchard1997",
           "rol02_59": "roland2002", "lqr_59": "lau2000", "crlqr_59": "lau2000", "wdr96_59": "wdr1996",
           "bs91_59": "india1991", "tax85_59": "gwy1993tax", "fx89_59": "gwy1993fx", "gnd_singh59": "gnd59",
           "loc_balcerowicz59": "loc59", "loc_gaidar59": "loc59", "loc_singh59": "loc59", "loc_deng59": "loc59",
           "wdifx_59": "wdi59"}
OWN = {"lipton1990", "lipton1992", "blanchard1997", "roland2002", "lau2000", "wdr1996", "india1991", "gwy1993tax",
       "gwy1993fx", "gnd59", "loc59", "wdi59", "mpd59src"}
# the works of other chapters' blocks this chapter cites
OTHERS = {"kornai1980", "loc43", "gnd43", "loc51", "loc57", "mpd2023", "wdi2026", "chk2008", "pwt1001"}
# the documents whose pages a bibliography item lists
PAGED = {"lipton1990": "ls90_59", "lipton1992": "ls92_59", "blanchard1997": "bk97_59", "wdr1996": "wdr96_59"}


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


@lru_cache(maxsize=None)
def block() -> tuple[str, dict[str, str], dict[str, str]]:
    """The bibliography block of Chapter 59, its items and all items of the bibliography."""
    bib = (ROOT / "references_zh.tex").read_text(encoding="utf-8")
    start = bib.index("% ---- 第 59 章")
    following = re.search(r"^% ---- 第 \d+ 章", bib[start + 1:], re.MULTILINE)
    end = start + 1 + following.start() if following else bib.index("\\end{thebibliography}")
    text = bib[start:end]
    assert bib.index("% ---- 第 58 章") < start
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
    for words in ("no figure, chart or table of any source is reproduced as an image", "row wd_rights96",
                  "Other Posted Material", "bibliographic metadata", "No row quotes an e-mail address"):
        assert words in lic, words
    assert "@" not in str(m)
    has("wd_rights96", "All rights reserved")
    has("wd_printing", "First printing June 1996")
    has("wdi_license", "CC BY-4.0")
    wm = load_snapshot(WDI)[1]
    assert "row wdi_license of ratex_facts" in wm["license"] and "@" not in str(wm)
    mm = load_snapshot(MPD)[1]
    assert "CC BY 4.0" in mm["license"] and "mpd59src" in mm["license"]
    text, items, allitems = block()
    assert FETCH in text and MPD_FETCH in unescape(text) and PWT_FETCH in unescape(text)
    assert "第 47 章 oil\\_facts 两行" in text
    for n in ("transition\\_facts", "transition\\_wdi", "maddison2023\\_transition", "pwt1001\\_transition"):
        assert n in text, n
    assert f"共 {len(items)} 条" in text
    assert set(items) == OWN, sorted(set(items) ^ OWN)
    for key in ("lipton1990", "lipton1992", "blanchard1997", "roland2002", "wdr1996", "india1991"):
        assert "正文里的中文是本书的翻译" in items[key], key
    # every document is named by its URL and SHA-256
    docs = dict(m["sources"])
    docs.update(wm["documents"])
    for key, s in docs.items():
        body = allitems[ITEM_OF[key]]
        assert unescape(s["url"]) in unescape(body), key
        assert s["sha256"] in body, key
    assert {ITEM_OF[k] for k in docs} == OWN - {"mpd59src"}
    # the pages of each work, as the snapshot's rows have them
    for item, src in PAGED.items():
        off = OFFSETS[src]
        tail = f" {'+' if off > 0 else '−'} {abs(off)}"
        want = f"第 {printed(src)} 页（PDF 第 {pdf(src, 'ls90img_59' if src == 'ls90_59' else src)} 页；印刷页码 = PDF 页码{tail}）"
        assert want in items[item], (item, want)
    assert f"PDF 第 {pdf('rol02_59')} 页" in items["roland2002"]
    assert f"第 {printed('bs91_59')} 页" in items["india1991"]
    # the published data, from the rows
    b = F["bk_title"]
    assert f"{b[1]:.0f}({b[2]:.0f}): {b[3]:.0f}--{b[4]:.0f}" in items["blanchard1997"]
    assert "1990(1): 75--147" in items["lipton1990"] and "pp. 75-147" in version("ls90_59")
    assert "1992(2): 213--283" in items["lipton1992"] and "pp. 213-283" in version("ls92_59")
    assert "108(1): 120--143" in items["lau2000"] and "108(1), 2000, pp. 120-143" in version("crlqr_59")
    assert "16(1): 29--50" in items["roland2002"] and "16(1)" in version("rol02_59")
    assert "Creating a Market Economy in Eastern Europe: The Case of Poland" in items["lipton1990"]
    assert "Prospects for Russia's Economic Reforms" in items["lipton1992"]
    assert "Disorganization" in items["blanchard1997"]
    has("ro_title", "The Political Economy of Transition")
    assert "The Political Economy of Transition" in items["roland2002"]
    assert Q["lqr_title"] in items["lau2000"]
    assert "From Plan to Market" in items["wdr1996"] and "All rights reserved" in items["wdr1996"]
    has("tx_title", "国务院关于实行分税制财政管理体制的决定")
    has("fx_title", "国务院关于进一步改革外汇管理体制的通知")
    assert "国务院关于实行分税制财政管理体制的决定" in items["gwy1993tax"] and "国发〔1993〕85 号" in items["gwy1993tax"]
    assert "国务院关于进一步改革外汇管理体制的通知" in items["gwy1993fx"] and "国发〔1993〕89 号" in items["gwy1993fx"]
    for key in [k for k in m["sources"] if k.startswith("loc_")]:
        n = re.search(r"/(n[a-z]?\d+)\.madsrdf", m["sources"][key]["url"]).group(1)
        assert n in items["loc59"], key
    for words in ("Balcerowicz, Leszek", "Gaĭdar, E. T. (Egor Timurovich)", "Deng, Xiaoping, 1904-1997",
                  "Manmohan Singh, 1932-"):
        assert words in unescape(items["loc59"]), words
    assert "119241374" in items["gnd59"] and "Singh, Manmohan" in items["gnd59"]
    # the Maddison sources of the chapter's economies
    for c, srcs in mm["sources_by_country"].items():
        for s in srcs:
            assert unescape(s)[:60] in unescape(items["mpd59src"]), c
    assert unescape(mm["sources_all"][0])[:60] in unescape(items["mpd59src"])
    # the other chapters' items say what this chapter uses
    pm = load_snapshot(PWT)[1]
    (pdoc,) = pm["documents"].values()
    assert unescape(pdoc["url"]) in unescape(allitems["pwt1001"]) and pdoc["sha256"] in allitems["pwt1001"]
    for item, words in (("mpd2023", ("第 59 章的史料说明用其中俄罗斯与乌克兰的数与 Penn World Table 对照", "mpd59src")),
                        ("pwt1001", ("第 59 章另用", "pwt1001\\_transition.csv", "pwt1001\\_transition59.py")),
                        ("wdi2026", ("第 59 章另用", "俄罗斯 1993—1999 年")),
                        ("loc51", ("第 59 章另用萨克斯的记录",)), ("loc43", ("第 59 章另用科尔奈与毛泽东的记录",)),
                        ("gnd43", ("第 59 章另用科尔奈的记录",)), ("kornai1980", ("第 59 章另用",)),
                        ("loc57", ("第 59 章另用布兰查德的记录",)), ("chk2008", ("第 59 章另用第 1972 页",)),
                        ("wdi48", ("第 59 章另用",))):
        for w in words:
            assert w in allitems[item], (item, w)
    cited = {k.strip() for c in re.findall(r"\\cite\{([^}]+)\}", tex_text()) for k in c.split(",")}
    assert cited <= set(allitems), sorted(cited - set(allitems))
    own = set(items)
    others = cited - own
    assert others == OTHERS, sorted(others ^ OTHERS)
    assert own <= cited, sorted(own - cited)
    print(f"ok {len(cited)} works cited, {len(items)} in the bibliography block of Chapter 59")


MARKERS = {"本书的解读": 13, "本书的计算": 26, "本书的推导": 4, "本书的概括": 11, "本书的设定": 5, "本书的核对": 4,
           "本书的对照": 3, "本书的换算": 1}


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
    # documents are not the subjects of sentences: the author is named
    for bad in ("报告说", "演讲说", "演说说", "论文说", "书里说", "表说", "表注说", "网页说", "备忘录说", "新闻稿说",
                "记录说", "讲话说", "摘要说", "讲稿说", "综述说", "文档说", "工作簿说", "脚注说", "手册说", "声明说",
                "信说", "评述说", "公报说", "序言说", "法令说", "决定说", "通知说", "文章说", "统计说", "计划说",
                "数据显示", "调查显示", "正文说", "演讲里写"):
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
        body = d[:d.index("\\begin{compare}")] if "\\begin{compare}" in d else d
        assert re.search(r"至今没有定论。\s*$", body.rstrip()), d[-120:]
    # the inferences are marked
    for words, k in MARKERS.items():
        assert t.count(words) == k, (words, t.count(words))
    # sentences: one semicolon at most
    for s in re.split(r"(?<=[。？！])|\n", re.sub(r"“[^”]*”", "“”", main_)):
        if s.startswith("\\cmprow{"):                                                   # a row of a compare box: by cell
            assert all(cell.count("；") <= 1 for cell in s.split("}{")), s
            continue
        assert s.count("；") <= 1, s
    # the boxes the editor asks for
    assert t.count("\\begin{compare}") == 3 and t.count("\\begin{case}") == 1 and t.count("\\begin{pitfall}") == 1
    assert t.count("\\begin{deeper}[史料说明]") == 1 and t.count("\\begin{deeper}") == 1
    assert t.count("\\begin{keyeq}") == 2 and t.count("\\begin{equation}") == 0 and t.count("\\begin{align}") == 0
    assert t.count("\\begin{example}") == 3 and t.count("\\fig{") == 3 and t.count("\\begin{table}") == 0
    # the symbols of Appendix B: no stars (the star is r*'s)
    assert not re.findall(r"\^\{?\*", t)
    # the case box is outside the United States and the United Kingdom
    assert "印度" in t[t.index("\\begin{case}"):t.index("\\end{case}")]
    print("ok " + "，".join(f"{w} {t.count(w)}" for w in MARKERS))


def main() -> None:
    df = _rows()
    F, Y, Q = facts(), years(), quotes()
    check_readings(_own())
    check_text(df)
    for part in (guide, opening, world, poland, russia, dualtrack, output, india, debate, sources_box, legacy,
                 takeaways, selfcheck, ending):
        part(F, Y, Q)
    example_overhang(F)
    example_dualtrack(F)
    example_chain(F)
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
