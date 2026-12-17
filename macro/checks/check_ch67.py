"""Chapter 67 (安倍经济学与收益率曲线控制): every number and every quotation in zh/ch67_abenomics.tex.

    python3 checks/check_ch67.py

Inputs:
  abenomics_facts               quotations of the chapter's sources with their page: the Bank of Japan's statements on
                                monetary policy of 22 January 2013 (with the joint statement of the Government and the
                                Bank), 4 April 2013, 31 October 2014, 29 January 2016 (with the key points), 21 September
                                2016, 31 July 2018, 19 March 2021, 20 December 2022, 28 July 2023, 31 October 2023, 19
                                March 2024, 31 July 2024, 24 January 2025, 19 December 2025, 16 June 2026 (with the plan
                                for JGB purchases), 18 September 2026 and 30 October 2026 (with the Outlook Report); the
                                Bank's Review of Monetary Policy from a Broad Perspective (December 2024); the Governor's
                                profile; Hausman and Wieland (2014, with the comments and the general discussion; 2015);
                                the Reserve Bank of Australia's Review of the Yield Target (2022) and its copyright
                                notice; the Library of Congress's record of Shinzō Abe. data/fetch/verify_web_quotes.py
                                checks the quotations; data/fetch/abenomics67.py fetches the documents and checks each
                                quotation on its page
  abenomics_data                the Bank of Japan's accounts at the end of each month (JGBs, ETFs, total assets,
                                banknotes, current deposits), the monetary base (monthly average) and the yen-dollar rate
                                (monthly average), from its Time-Series Data Search; Japan's consumer prices (BIS), all
                                monthly from January 2012
  mof_jgb_curves                the Ministry of Finance's JGB yields (Chapter 3's snapshot): the 10-year yield of the
                                figure and the 6-year yield of the example
  REUSED                        the records of Kuroda, Bernanke, Rogoff and Krugman (Chapters 63, 28, 49 and 51),
                                Bernanke (2002) and Ugai (2006) (Chapter 66), the Bank of Japan's history and Shizume
                                (Chapter 30), the Bank of Japan's terms (Chapters 30 and 58), checked by the scripts of
                                their chapters
  zh/...                        the statements of other chapters that this chapter repeats (EVENTS, told()); the
                                chapters that point here (POINTERS)

This script

1. reads the numbers of every row of abenomics_facts from its quotation by the rules of READINGS and compares them with
   the value column;
2. finds every “…” of the text among the renderings of TRANSLATIONS, and the words of the source each one renders
   (KEYWORDS) in the rows; the quotations stay short;
3. checks each number of the text with said(): the phrase is in the text and each number is the value of a row, a
   number another chapter prints, a result of the book's examples or of its measures on the data; every Arabic number
   of the text must lie in a phrase said() read (coverage()); every chain a = b of plain arithmetic in the text's math
   holds (arithmetic());
4. checks the two examples (the three tiers of January 2016; the carry and the price of a bond bought in December 2022),
   the measures of the text on the data, the data of the figures (figsrc/fig_ch67.py imports them from here), the life
   dates, what other chapters tell, the licences and the bibliography block;
5. lists the rows no "% 据:" anchor of the text names (common.anchors).

Set CH67_TEX to a scratch copy of the chapter to run the checks on it (mutation tests).
"""
from __future__ import annotations
import os
import re
import unicodedata
from datetime import date
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from common import ROOT, anchors, load_snapshot, quoted

TEX = Path(os.environ.get("CH67_TEX", ROOT / "zh" / "ch67_abenomics.tex"))    # a scratch copy for mutation tests
GUIDE = "日本央行怎样直接给长期利率设上限？退出为什么这么难？"
NEXT = "衰退时削减赤字，债务率会下降还是上升？"                                # Chapter 68's guide question
FETCH = "data/fetch/abenomics67.py"
SNAP = "abenomics_facts"
# the rows of other snapshots this chapter relies on, with the script that fetches each snapshot
REUSED = {"minsky_facts": ("data/fetch/minsky63.py", ("loc_kuroda",)),
          "depressionus_facts": ("data/fetch/depressionus28.py", ("loc_bernanke",)),
          "credibility_facts": ("data/fetch/credibility49.py", ("loc_rogoff",)),
          "latamdebt_facts": ("data/fetch/latamdebt51.py", ("loc_krugman",)),
          "zlb_facts": ("data/fetch/zlb66.py", ("b02_accord", "b02_25", "ug_3035", "ug_400", "ug_jgb", "ug_commit",
                                                "ug_duration")),
          "alternatives_facts": ("data/fetch/alternatives30.py", ("sz_nov25", "bj_sanchou", "bj_nov1932", "bj_90",
                                                                  "bj_tsuinin", "bjcr")),
          "japanbubble_facts": ("data/fetch/japanbubble58.py", ("boj_copy", "boj_api"))}
# the data snapshots: this chapter's, fetched by the same script, and the Ministry of Finance's yields of Chapter 3
DATA = "abenomics_data"
YIELDS, YIELDS_FETCH = "mof_jgb_curves", "data/fetch/mof_jgb.py"


# ---------------------------------------------------------------------------------------------------
# Loaders
@lru_cache(maxsize=None)
def _own() -> pd.DataFrame:
    df, m = load_snapshot(SNAP, dtype=str, keep_default_na=False)
    assert 67 in m["used_in"] and m["fetch"] == FETCH
    assert df["id"].is_unique
    return df


@lru_cache(maxsize=None)
def _rows() -> pd.DataFrame:
    """The rows of abenomics_facts and the rows of other snapshots that the chapter relies on."""
    parts = [_own().assign(snapshot=SNAP)]
    for name, (fetch, ids) in REUSED.items():
        df, m = load_snapshot(name, dtype=str, keep_default_na=False)
        assert 67 in m["used_in"] and m["fetch"].startswith(fetch), name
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
# The data: the Bank of Japan's accounts, the monetary base, the yen and the BIS's consumer prices
SERIES = {"jgb": "100 million yen", "etf": "100 million yen", "total": "100 million yen", "banknotes": "100 million yen",
          "current": "100 million yen", "base": "100 million yen", "yen": "yen per dollar", "cpi": "per cent"}


@lru_cache(maxsize=None)
def data() -> pd.DataFrame:
    df, m = load_snapshot(DATA, dtype={"value": float, "period": str})
    assert 67 in m["used_in"] and m["fetch"] == FETCH
    assert set(df["series"]) == set(SERIES) and not df.duplicated(["series", "period"]).any()
    assert "not an official BIS translation" in m["license"] and "@" not in str(m)
    return df


@lru_cache(maxsize=None)
def series(name: str) -> pd.Series:
    """One monthly series by period (YYYY-MM), from January 2012, every month present; the Bank of Japan's amounts in
    trillion yen."""
    df = data()
    s = df[df.series == name].set_index("period")["value"].sort_index()
    assert s.index[0] == "2012-01" and list(s.index) == months("2012-01", s.index[-1]), name
    return s / 1e4 if SERIES[name] == "100 million yen" else s


def months(start: str, end: str) -> list[str]:
    return [str(p) for p in pd.period_range(start, end, freq="M")]


@lru_cache(maxsize=None)
def yields() -> pd.DataFrame:
    """The Ministry of Finance's yields, per cent, by date, from 2013 (daily)."""
    df, m = load_snapshot(YIELDS)
    assert 67 in m["used_in"] and m["fetch"] == YIELDS_FETCH
    df["date"] = pd.to_datetime(df["date"])
    return df[df["date"] >= "2013-01-01"].set_index("date")


def span(a: str, b: str) -> list[str]:
    """The months from a to b whose consumer prices rose by 2 per cent or more."""
    c = series("cpi")
    w = c[(c.index >= a) & (c.index <= b)]
    return list(w[w >= 2].index)


def ym(p: str) -> tuple[int, int]:
    return int(p[:4]), int(p[5:])


@lru_cache(maxsize=None)
def measures() -> dict:
    """The measures of the text on the data."""
    out: dict = {}
    j, bn, cur, etf, base = (series(k) for k in ("jgb", "banknotes", "current", "etf", "base"))
    yen, cpi = series("yen"), series("cpi")
    out["base_ratio"] = base["2014-12"] / base["2012-12"]
    out["jgb_2012"], out["jgb_2014"] = j["2012-12"], j["2014-12"]
    ratio = j / bn
    out["jb_2012"], out["jb_2016"] = ratio["2012-12"], ratio["2016-12"]
    out["jb_peak"] = (ratio.idxmax(), ratio.max())
    dec = j[j.index.str.endswith("-12")]
    out["jgb_year"] = {int(p[:4]): v for p, v in dec.diff().dropna().items()}
    step = j.diff().dropna()
    out["jgb_step"] = (step.idxmax(), step.max())
    out["jgb_peak"] = (j.idxmax(), j.max())
    out["jgb_last"] = (j.index[-1], j.iloc[-1])
    out["cur_peak"] = (cur.idxmax(), cur.max())
    out["cur_last"] = cur.iloc[-1]
    out["etf_last"] = etf.iloc[-1]
    out["yen_2012"] = yen["2012-11"]
    out["yen_peak"] = (yen.idxmax(), yen.max())
    out["cpi_2012"] = cpi["2012-12"]
    out["cpi_high"] = span("2013-04", "2022-03")
    out["cpi_before"] = span("2012-01", "2022-03")
    tax = cpi[(cpi.index >= "2014-04") & (cpi.index <= "2015-03")]
    out["tax_max"] = tax.max()
    after = cpi[cpi.index >= "2022-04"]
    out["after"] = ((after >= 2).sum(), len(after), after.index[-1])
    # the dates of the opening: QQE, yield curve control and the exit
    d13, d16, d24 = (date(int(F_()[k][1]), m_, int(F_()[k][0])) for k, m_ in
                     (("q13_date", 4), ("y16_date", 9), ("x24_date", 3)))
    out["to_ycc"], out["to_exit"] = (d16 - d13).days / 365.25, (d24 - d16).days / 365.25
    return out


def check_data() -> None:
    m = measures()
    assert series("jgb").index[-1] == series("current").index[-1] == "2026-11" and series("cpi").index[-1] == "2026-09"
    assert 1.95 < m["base_ratio"] < 2.05                                       # 两倍
    assert 0.95 < m["jb_2012"] < 1.1                                           # 相当
    assert m["jb_peak"][0] == "2024-05" and 4.9 < m["jb_peak"][1] < 5.0
    assert m["jgb_step"][0] == "2023-01"                                       # the largest month since 2012
    assert m["jgb_peak"][0] == "2023-11" and m["cur_peak"][0] == "2024-04"
    assert m["yen_peak"][0] == "2026-07"
    # 2013-04 to 2022-03: the months at 2 per cent or more are the year of the tax, April 2014 to March 2015
    assert m["cpi_high"] == months("2014-04", "2015-03") == m["cpi_before"], m["cpi_high"]
    assert m["tax_max"] - facts()["a13_tax"][1] < 2
    n, total, last = m["after"]
    assert n > total / 2 and last == "2026-09"
    assert 3.4 < m["to_ycc"] < 3.6 and 7.4 < m["to_exit"] < 7.6                # 三年半，七年半
    years_ = m["etf_last"] / (F_()["r26d_860"][1] / 1e3)
    assert 40 <= years_ < 50, years_                                           # 四十多年
    assert m["jgb_year"][2016] > 4 * m["jgb_year"][2019] > 0
    print(f"ok the measures on the data ({len(data())} observations; {len(yields())} days of yields)")


# ---------------------------------------------------------------------------------------------------
# 1. Readings of the quotations
SMALL = {"zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
         "ten": 10, "eleven": 11, "twelve": 12, "fourteen": 14, "fifteen": 15, "twenty": 20, "thirty": 30, "fifty": 50,
         "sixty": 60}


def cardinal(s: str) -> float:
    """An English cardinal: 'four', 'thirty-one', 'one hundred'."""
    n = 0
    for w in s.lower().replace("-", " ").split():
        n = (n or 1) * 100 if w == "hundred" else n + SMALL[w]
    return float(n)


def figure(s: str) -> float:
    """'1,295,000', '.93', '-0.4', '−0.75' and full-width digits."""
    return float(unicodedata.normalize("NFKC", s).replace(",", "").replace("−", "-"))


def ratio(s: str) -> float:
    """'1/4'."""
    n, d = s.split("/")
    return float(n) / float(d)


HOW = {"num": figure, "card": cardinal, "ratio": ratio}
# id -> [(phrase, how)], in order. A phrase 'context|word' is searched from the end of the previous match and read from
# `word`. The rows that READINGS does not name read nothing.
READINGS: dict[str, list[tuple[str, str]]] = {
    'a13_target': [('target at |2', 'num')],
    'a13_date': [('January |22', 'num'), (', |2013', 'num')],
    'a13_vote': [('|7', 'num'), ('-|2', 'num')],
    'a13_dissent': [('target at |2', 'num')],
    'a13_tax': [('by |2.9', 'num'), ('CPI by |2.0', 'num')],
    'a13_fy': [('fiscal |2014', 'num')],
    'q13_date': [('April |4', 'num'), (', |2013', 'num')],
    'q13_target': [('target of |2', 'num'), ('about |two', 'card')],
    'q13_double': [('in |two', 'card')],
    'q13_pace': [('about |60', 'num'), ('-|70', 'num')],
    'q13_path': [('|138', 'num'), ('end-|2012', 'num'), ('reach |200', 'num'), ('end-|2013', 'num'),
                 ('and |270', 'num'), ('end-|2014', 'num')],
    'q13_jgb': [('about |50', 'num')],
    'q13_40y': [('including |40', 'num')],
    'q13_maturity': [('less than |three', 'card'), ('about |seven', 'card')],
    'q13_etf': [('pace of |1', 'num'), ('and |30', 'num')],
    'q13_continue': [('an |8', 'num'), ('-|1', 'num')],
    'q13_15years': [('nearly |15', 'num')],
    'q13_rule': [('March |19', 'num'), (', |2001', 'num')],
    'o14_date': [('October |31', 'num'), (', |2014', 'num')],
    'o14_vote': [('a |5', 'num'), ('-|4', 'num')],
    'o14_base': [('about |80', 'num'), ('about |10', 'num'), ('-|20', 'num')],
    'o14_jgb': [('about |80', 'num'), ('about |30', 'num')],
    'o14_maturity': [('about |7', 'num'), ('-|10', 'num')],
    'o14_etf': [('about |3', 'num')],
    'n16_below': [('minus |0.1', 'num')],
    'qa_added': [('February |3', 'num'), (', |2016', 'num'), ('March |15', 'num'), (', |2016', 'num')],
    'qa_q8': [('Q|8', 'num'), ('minus |0.1', 'num')],
    'qa_210': [('rate of |0.1', 'num'), ('about |210', 'num')],
    'qa_220': [('about |9', 'num'), ('about |220', 'num')],
    'qa_40': [('about |40', 'num')],
    'qa_lending': [('about |30', 'num')],
    'qa_260': [('be |260', 'num'), ('February |2016', 'num')],
    'qa_10': [('|260', 'num'), ('- |210', 'num'), ('- |40', 'num'), ('= |10', 'num')],
    'qa_larger': [('than |10', 'num')],
    'qa_quarter': [('about |20', 'num')],
    'qa_30': [('about |30', 'num'), ('of |20', 'num'), ('about |10', 'num'), ('-- |three', 'card')],
    'y16_date': [('September |21', 'num'), (', |2016', 'num')],
    'y16_notachieved': [('target of |2', 'num')],
    'y16_three': [('(|1', 'num'), ('(|2', 'num'), ('April |2014', 'num'), ('(|3', 'num')],
    'y16_vote': [('a |7', 'num'), ('-|2', 'num')],
    'y16_short': [('minus |0.1', 'num')],
    'y16_10y': [('|10', 'num')],
    'y16_pace': [('about |80', 'num')],
    'y16_tools': [('an |8', 'num'), ('-|1', 'num')],
    'y16_funds': [('up to |10', 'num'), ('from |1', 'num')],
    'y16_spike': [('to |10', 'num'), ('and |20', 'num')],
    'y16_overshoot': [('target of |2', 'num')],
    'y16_mb100': [('exceed |100', 'num'), ('about |500', 'num'), ('over |one', 'card')],
    'y16_ratio': [('about |80', 'num'), ('about |20', 'num')],
    'y16_sato2': [('maturity of |10', 'num')],
    'y18_date': [('July |31', 'num'), (', |2018', 'num')],
    'y18_move': [('|10', 'num')],
    'y18_vote': [('a |7', 'num'), ('-|2', 'num')],
    'y21_date': [('March |19', 'num'), (', |2021', 'num')],
    'y21_range': [('the range of |10', 'num'), ('minus |0.25', 'num')],
    'y21_double': [('minus |0.1', 'num')],
    'y21_july': [('July |2018', 'num')],
    'y22_date': [('December |20', 'num'), (', |2022', 'num')],
    'y22_range': [('minus |0.25', 'num'), ('minus |0.5', 'num')],
    'y22_daily': [('purchase |10', 'num'), ('at |0.5', 'num')],
    'y22_monthly': [('from |7.3', 'num'), ('about |9', 'num')],
    'y23_date': [('July |28', 'num'), (', |2023', 'num')],
    'y23_daily': [('purchase |10', 'num'), ('at |1.0', 'num')],
    'y23_vote': [('an |8', 'num'), ('-|1', 'num')],
    'y23b_date': [('October |31', 'num'), (', |2023', 'num')],
    'y23b_reference': [('bound of |1.0', 'num')],
    'ueda_birth': [('September |20', 'num'), (', |1951', 'num')],
    'ueda_term': [('April |9', 'num'), (', |2023', 'num'), ('April |8', 'num'), (', |2028', 'num')],
    'ueda_phd': [('|1980', 'num')],
    'ueda_tokyo': [('Mar. |1993', 'num')],
    'ueda_board': [('Apr. |1998', 'num'), ('Apr. |2000', 'num'), ('Apr. |2005', 'num')],
    'x24_date': [('March |19', 'num'), (', |2024', 'num')],
    'x24_vote': [('a |7', 'num'), ('-|2', 'num')],
    'x24_6tn': [('about |6', 'num')],
    'r24_date': [('July |31', 'num'), (', |2024', 'num')],
    'r24_rate': [('around |0.25', 'num')],
    'r24_vote': [('a |7', 'num'), ('-|2', 'num')],
    'r24_plan': [('about |400', 'num')],
    'r24_3tn': [('about |3', 'num'), ('March |2026', 'num')],
    'r25a_rate': [('around |0.5', 'num')],
    'r25a_date': [('January |24', 'num'), (', |2025', 'num')],
    'r25b_rate': [('around |0.75', 'num')],
    'r25b_date': [('December |19', 'num'), (', |2025', 'num')],
    'r26a_rate': [('around |1.0', 'num')],
    'r26a_date': [('June |16', 'num'), (', |2026', 'num')],
    'r26c_date': [('September |18', 'num'), (', |2026', 'num')],
    'r26c_vote': [('a |7', 'num'), ('-|2', 'num')],
    'r26c_rate': [('around |1.25', 'num')],
    'r26d_date': [('October |30', 'num'), (', |2026', 'num')],
    'r26d_hold': [('an |8', 'num'), ('-|1', 'num')],
    'r26d_15': [('around |1.5', 'num')],
    'r26d_sep2025': [('September |2025', 'num')],
    'r26d_330': [('about |330', 'num')],
    'r26d_started': [('January |2026', 'num')],
    'r26d_860': [('about |0.1', 'num'), ('about |860', 'num')],
    'r26d_jan2027': [('January |2027', 'num')],
    'r26b_vote': [('a |7', 'num'), ('-|1', 'num')],
    'r26b_plan': [('about |200', 'num'), ('March |2027', 'num'), ('April |2027', 'num'), ('about |2', 'num')],
    'r26b_2027': [('March |2027', 'num'), ('About |480', 'num'), ('About |17', 'num')],
    'r26b_june': [('June |2024', 'num')],
    'r26b_2030': [('March |2030', 'num'), ('About |350', 'num'), ('-|370', 'num')],
    'rv_25': [('of |25', 'num'), ('late |1990', 'num')],
    'rv_decided': [('December |18', 'num'), ('and |19', 'num'), (', |2024', 'num')],
    'rv_expectations2': [('at |2', 'num')],
    'ts_1pct': [('around |1', 'num')],
    'e26_fy': [('FY |2026', 'num'), (' |2027', 'num'), (' |2028', 'num')],
    'e26_cpi': [('fresh |2.5', 'num'), (' |2.6', 'num'), (' |2.0', 'num')],
    'hw_stagnant': [('since |1992', 'num')],
    'hw_growth08': [('Between |1993', 'num'), ('and |2012', 'num')],
    'hw_08': [('just |0.8', 'num')],
    'hw_fallen': [('since |1998', 'num')],
    'hw_abe': [('December |26', 'num'), (', |2012', 'num')],
    'hw_unlimited': [('November |2012', 'num')],
    'hw_threat': [('December |16', 'num')],
    'hw_extreme': [('extreme, |2', 'num'), ('since |1991', 'num')],
    'hw_significant': [('April |4', 'num'), (', |2013', 'num'), ('in |two', 'card')],
    'hw_second': [('February |2013', 'num'), ('passed a |2', 'num')],
    'hw_yen': [('fell |21', 'num'), ('Nikkei |225', 'num'), ('rose |57', 'num')],
    'hw_cpi': [('The |12', 'num'), ('negative |0.1', 'num'), ('December |2012', 'num'), ('positive |1.6', 'num'),
               ('December |2013', 'num')],
    'hw_ended': [('in |2013', 'num')],
    'hw_output': [('raised |2013', 'num'), ('by |0.9', 'num'), ('to |1.8', 'num')],
    'hw_credible': [("Japan's |2", 'num')],
    'pk_low': [('of |2', 'num')],
    'hd_measures': [('in |2013', 'num')],
    'hd_gagnon': [('by |2', 'num'), ('by |3', 'num')],
    'hw15_neither': [('yet |2', 'num')],
    'hw15_tax': [('April |2014', 'num'), ('from |5', 'num'), ('to |8', 'num')],
    'hw15_base': [('between |2012', 'num'), ('Q|4', 'num'), ('and |2015', 'num'), ('Q|1', 'num')],
    'hw15_base2': [('from |25', 'num'), ('to |57', 'num')],
    'hw15_credibility': [('the |2', 'num')],
    'hw15_multiplier': [('in |2014', 'num')],
    'rba_start': [('On |19', 'num'), ('March |2020', 'num'), ('on |three', 'card'), ('around |0.25', 'num')],
    'rba_sep': [('September |2020', 'num'), ('April |2023', 'num'), ('April |2024', 'num'), ('to |three', 'card')],
    'rba_nov': [('November |2020', 'num'), ('around |0.10', 'num')],
    'rba_jul': [('July |2021', 'num'), ('April |2024', 'num'), ('November |2024', 'num')],
    'rba_avg': [('|0.10', 'num'), ('was |0.24', 'num'), ('and |0.09', 'num')],
    'rba_cpi': [('at |3', 'num'), ('at |2.1', 'num')],
    'rba_oct': [('April |2024', 'num')],
    'rba_jump': [('April |2024', 'num'), ('from |24', 'num'), ('to |77', 'num')],
    'rba_discontinued': [('November |2021', 'num')],
    'rba_disorderly': [('late |2021', 'num')],
    'rba_may': [('May |2022', 'num')],
    'rba_later': [('in |2022', 'num')],
    'loc_abe': [('Shinzō, |1954', 'num'), ('-|2022', 'num')],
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


N_QUOTED = 144
# printed page = PDF page + offset; the other PDFs print no page number
OFFSETS = {"bj1301a_67": 0, "bj1301c_67": -1, "bj1304_67": 0, "bj1410_67": 0, "bj1601a_67": 0, "bj1609a_67": 0,
           "bj2403_67": 0, "bj2412b_67": -7, "bj2606a_67": 0, "bj2606b_67": 0, "bj2609_67": 0, "bj2610a_67": 0,
           "hw14_67": 0, "hw15_67": 384, "rba22_67": -1}
UNNUMBERED = ("bj1601b_67", "bj2610b_67")
WEB = ("bj1807_67", "bj2103_67", "bj2212_67", "bj2307_67", "bj2310_67", "bj2407_67", "bj2501_67", "bj2512_67",
       "ueda_67", "rbacopy_67")
RECORD = ("loc_abe67",)


def check_readings(df: pd.DataFrame) -> None:
    src = meta()["sources"]
    n = 0
    for r in df.itertuples():
        assert r.file in src, (r.id, r.file)
        assert r.quote, f"{r.id}: no quotation"
        assert "@" not in r.quote + r.note, f"{r.id}: an e-mail address"
        for bad in ("Tel", "Nihonbashi", "ACKNOWLEDGMENTS"):
            assert bad not in r.quote, (r.id, bad)                       # no contact or acknowledgement line
        vals = [float(x) for x in r.value.split(";")] if r.value else []
        got = read_text(r.id, " ".join(r.quote.split()))
        n += bool(vals)
        assert [round(g, 6) for g in got] == [round(v, 6) for v in vals], f"{r.id}: read {got}, value column {vals}"
    quoted("rows with values, each read from its quotation", n, N_QUOTED)
    assert set(READINGS) <= set(df["id"])
    assert set(src) == set(df["file"]), sorted(set(src) ^ set(df["file"]))
    assert not any("charmap" in s for s in src.values())
    assert set(OFFSETS) | set(UNNUMBERED) | set(WEB) | set(RECORD) == set(src)
    assert all(s.get("user_agent") == "curl/8.5.0" for s in src.values())
    # printed pages against PDF pages; the web pages and the record
    for r in df.itertuples():
        fmt = src[r.file]["format"]
        if r.file in WEB:
            assert r.juan == "web page" and fmt == "html", (r.id, r.juan)
            continue
        if r.file in RECORD:
            assert r.juan == "MADS/RDF record" and fmt == "json", (r.id, r.juan)
            continue
        assert fmt == "pdf", r.id
        if r.file in UNNUMBERED:
            assert re.fullmatch(r"PDF p\. \d+", r.juan), (r.id, r.juan)
            continue
        g = re.fullmatch(r"p\. (\d+) \(PDF p\. (\d+)\)", r.juan)
        if g is None:                                              # the review's cover and contents print no number
            g = re.fullmatch(r"front matter \(PDF p\. (\d+)\)", r.juan)
            assert g and r.file == "bj2412b_67" and int(g.group(1)) + OFFSETS[r.file] < 1, (r.id, r.juan)
            continue
        assert int(g.group(1)) == int(g.group(2)) + OFFSETS[r.file], (r.id, r.juan)
    # the versions
    assert "Spring 2014, pp. 1-76" in version("hw14_67") and "Fall 2015, pp. 385-431" in version("hw15_67")
    assert "(printed page = PDF page + 384)" in version("hw15_67")
    assert "English translation prepared by the Bank's staff" in version("bj2412b_67")
    assert "(printed page = PDF page - 7)" in version("bj2412b_67")
    assert "(2022; the PDF prints no date) (printed page = PDF page - 1)" in version("rba22_67")
    assert "the address and telephone lines are not quoted" in version("ueda_67")
    for key, day in (("bj1301a_67", "22 January 2013"), ("bj1304_67", "4 April 2013"), ("bj1410_67", "31 October 2014"),
                     ("bj1601a_67", "29 January 2016"), ("bj1609a_67", "21 September 2016"),
                     ("bj1807_67", "31 July 2018"), ("bj2103_67", "19 March 2021"), ("bj2212_67", "20 December 2022"),
                     ("bj2307_67", "28 July 2023"), ("bj2310_67", "31 October 2023"), ("bj2403_67", "19 March 2024"),
                     ("bj2407_67", "31 July 2024"), ("bj2501_67", "24 January 2025"), ("bj2512_67", "19 December 2025"),
                     ("bj2606a_67", "16 June 2026"), ("bj2606b_67", "16 June 2026"), ("bj2609_67", "18 September 2026"),
                     ("bj2610a_67", "30 October 2026"), ("bj2610b_67", "30 October 2026")):
        assert day in version(key), key
    print(f"ok {len(df)} rows; {len(READINGS)} read by rules")


# ---------------------------------------------------------------------------------------------------
# 2. The quotations of the text: each “…” is a rendering of words of rows
TRANSLATIONS = {
    "量化质化宽松": ("q13_title",),
    "量": ("q13_title",),
    "质": ("q13_title",),
    "三支箭": ("hw_arrows",),
    "无限制的宽松": ("hw_unlimited",),
    "鹰派央行行长": ("bc_rogoff",),
    "银行券规则": ("q13_suspend",),
    "无限量": ("y21_unlimited",),
    "胆怯陷阱": ("hd_timidity",),
    "2022 年 5 月": ("rba_may",),
}
# the words of the source each rendering renders, in the quotation
KEYWORDS = {
    "q13_title": ["\"Quantitative and Qualitative Monetary Easing\""],
    "hw_arrows": ["\"three arrows\""],
    "hw_unlimited": ["\"unlimited easing.\""],
    "bc_rogoff": ["hawkish central banker"],
    "q13_suspend": ["the so-called banknote principle"],
    "y21_unlimited": ["an unlimited amount"],
    "hd_timidity": ["\"timidity trap,\""],
    "rba_may": ["In May 2022"],
}


def tex_text() -> str:
    return "\n".join(l for l in TEX.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("%"))


def text_quotations() -> list[str]:
    """The “…” of the text; the chapter's question is in the guide and ends the opening, and the last words are
    Chapter 68's question."""
    t = tex_text().rstrip()
    assert t.endswith(NEXT), "the last words are not Chapter 68's question"
    assert t.count(GUIDE) == 2 and "\\guidequestion{" + GUIDE in t and "这一次，" + GUIDE in t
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
    for para in t.split("\n"):
        assert len(re.findall(r"“[^”]*”", para)) <= 2, para[:60]
    # the year in a quotation is the year of its row
    assert F_()["rba_may"] == [2022]
    print(f"ok {n} quotations of the text found in the snapshots ({len(used)} distinct)")


def F_() -> dict[str, list[float]]:
    return facts()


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
    assert n >= 6, n
    print(f"ok {n} chains of plain arithmetic in the math")


# ---------------------------------------------------------------------------------------------------
# 4. The examples
def tiers(F) -> dict[str, float]:
    """The three tiers of the key points of January 2016, trillion yen, and the interest the financial institutions
    receive in a year (trillion yen): now, with every yen at -0.1 per cent, and three months later without an
    adjustment of the macro add-on balance."""
    total = F["qa_260"][0]
    _, basic = F["qa_220"]
    rate, plus = F["qa_210"]
    zero = F["qa_40"][0]
    neg = total - plus - zero
    assert F["qa_10"] == [total, plus, zero, neg] and F["qa_larger"] == [neg]
    r = rate / 100
    out = {"neg": neg, "net": plus * r - neg * r, "all": -total * r, "avg": 100 * (plus * r - neg * r) / total}
    after, inc, before, three = F["qa_30"]
    assert before == neg and inc == F["qa_quarter"][0] and after == neg + inc and three == 3
    out["net3"] = plus * r - after * r
    return out


def example_tiers(F) -> None:
    t = tiers(F)
    _, basic = F["qa_220"]
    said("日本银行的问答按 2016 年 2 月开始的积存期，估算了三层的余额", F["qa_260"][1], 2)
    has("qa_260", "during the February 2016 reserve maintenance period")
    said("活期存款合计约 260 万亿日元", F["qa_260"][0])
    said("基础余额是去年一年的平均余额，约 220 万亿", basic)
    has("qa_220", "the Basic Balance -that is, the average outstanding balance")
    said("扣掉约 9 万亿的法定准备，约 210 万亿适用$+0.1\\%$", F["qa_220"][0], F["qa_210"][1], F["qa_210"][0])
    assert basic - F["qa_220"][0] - F["qa_210"][1] == 1                          # about: 220 - 9 = 211
    said("宏观加算余额约 40 万亿，适用零利率", F["qa_40"][0])
    has("qa_lending", "Financial Institutions in Disaster Areas")
    said("剩下的$260-210-40=10$万亿适用$-0.1\\%$", *F["qa_10"], F["n16_below"][0])
    said("（1）金融机构合计一年从活期存款收到多少利息", 1)
    said("（2）若 260 万亿全按$-0.1\\%$计", 2, F["qa_260"][0], 0.1)
    said("（3）若宏观加算余额不调整，三个月以后会怎样", 3)
    said("\\solution （1）$210\\times0.1\\%-10\\times0.1\\%=0.2$万亿日元，即每年净收入约 2,000 亿日元",
         1, 210, 0.1, 10, 0.1, t["net"], 1e4 * t["net"])
    said("平均利率约$0.2/260\\approx0.08\\%$，是正的（本书的计算）", t["net"], 260, t["avg"])
    said("边际上多存的一笔钱却付$-0.1\\%$", 0.1)
    said("（2）$-260\\times0.1\\%=-0.26$万亿，即每年付出约 2,600 亿日元（本书的计算）", 2, 260, 0.1, t["all"],
         1e4 * t["all"])
    said("（3）按日本银行的问答，活期存款每季约增加 20 万亿，不调整，适用负利率的余额三个月后约 30 万亿", 3, F["qa_quarter"][0],
         F["qa_30"][0])
    has("qa_30", "three months later")
    said("净收入降到约 1,800 亿日元，边际利率仍是$-0.1\\%$（本书的计算）", 1e4 * t["net3"], 0.1)
    said("实际适用负利率的余额合计大于 10 万亿", F["qa_larger"][0])
    has("qa_marginal2", "marginal losses or gains")
    print(f"ok the tiers: net {t['net']:.2f}, all negative {t['all']:.2f}, three months later {t['net3']:.2f} "
          f"trillion yen a year")


def bond_price(coupon: float, y: float, n: int) -> float:
    """The price of a bond of face 100 paying `coupon` a year for n years at the yield y (per cent), annual payments
    (the formula of Chapter 3)."""
    r = y / 100
    return sum(coupon / (1 + r) ** t for t in range(1, n + 1)) + 100 / (1 + r) ** n


def example_exit(F) -> None:
    coupon = F["y22_daily"][1]
    rate = F["r26c_rate"][0]
    y = yields()
    six = y.loc["2026-09-30", "6Y"]
    p = bond_price(coupon, six, 6)
    said("设日本银行 2022 年 12 月按面值买进一只 10 年期国债，票面利率 0.5\\%", F["y22_date"][1], 12,
         F["y22_daily"][0], coupon)
    said("（1）存款利率为零时，每 100 日元的国债每年给它多少净收入？存款利率是 1.25\\% 时呢？", 1, 100, rate)
    # bought in December 2022, ten years: about six years are left at the end of September 2026
    left = (date(2032, 12, 20) - date(2026, 9, 30)).days / 365.25
    assert 5.75 < left < 6.5
    said("（2）2026 年 9 月底，这只国债还剩约 6 年；那天 6 年期国债的收益率是 2.525\\%", 2, 2026, 9, 6, 6, six)
    said("（3）2026 年 11 月底，活期存款约 408 万亿日元。存款利率每提高 0.25 个百分点", 3, 2026, 11,
         measures()["cur_last"], F["r24_rate"][0])
    said("\\solution （1）0.5 日元；存款利率是 1.25\\% 时，$0.5-1.25=-0.75$，每年亏 0.75 日元（本书的计算）",
         1, coupon, rate, coupon, rate, coupon - rate, coupon - rate)
    said("（2）\\chref{ch:prices}讲过债券价格的公式", 2)
    said("$P=\\sum_{t=1}^{6}0.5/1.02525^{t}+100/1.02525^{6}\\approx88.9$，比买价低约 11 日元（本书的计算）",
         coupon, 1 + six / 100, 100, 1 + six / 100, p, 100 - p)
    said("（3）$408\\times0.25\\%\\approx1.0$万亿日元（本书的计算）", 3, 408, 0.25, measures()["cur_last"] * 0.0025)
    print(f"ok the exit: the bond at {p:.2f} on the 6-year yield of {six}%")


# ---------------------------------------------------------------------------------------------------
# 5. The text, section by section
def guide(F, Y, Q):
    said("\\item 描述 2013 年起的量化质化宽松与“三支箭”", F["q13_date"][1])
    said("\\item 解释 2016 年收益率曲线控制与负利率的设计", F["y16_date"][1])
    said("\\item 追踪 2024 年退出以后的加息与减少购债", F["x24_date"][1])
    say("\\guidequestion{" + GUIDE)


def opening(F, Y, Q):
    d, y = F["q13_date"]
    has("q13_date", "April 4, 2013")
    said("2013 年 4 月 4 日，日本银行的政策委员会决定实行“量化质化宽松”", y, 4, d)
    said("政策委员会是日本银行的决策机构，以新任行长黑田东彦（Haruhiko Kuroda，1944 年生）为首", Y["loc_kuroda"])
    has("q13_kuroda", "(Governor)"), has("loc_kuroda", "Kuroda, Haruhiko, 1944-")
    said("尽早实现消费物价同比上涨 2\\% 的物价稳定目标", F["q13_target"][0])
    has("q13_target", "with a time horizon of about two years"), has("q13_double", "in two years", "more than double")
    d, y = F["a13_date"]
    said("1 月 22 日，日本银行已经定下 2\\% 的目标", 1, d, F["a13_target"][0])
    has("a13_date", "January 22, 2013")
    said("Hausman 与 Wieland 2014 年说，2\\% 的通胀并不极端，却会是日本 1991 年以来最高的同比通胀", Y["hw_extreme"],
         *F["hw_extreme"])
    said("他们认为 4 月 4 日的宣布更为重要", 4, F["hw_significant"][0])
    has("hw_significant", "a more significant announcement", "on April 4, 2013", "in two years",
        "open-ended asset purchases and a doubling of the monetary base")
    m = measures()
    said("三年半以后，日本银行又给 10 年期国债的收益率定了目标", F["y16_10y"][0])
    say("又过了七年半，它才退出（本书的计算）")
    assert round(2 * m["to_ycc"]) == 7 and round(2 * m["to_exit"]) == 15
    said("\\chref{ch:zlb}讲过，日本银行 2006 年退出了第一次量化宽松", *told("ch66_zlb", "日本银行 2006 年退出了量化宽松"))
    say("这一次，" + GUIDE)


def world(F, Y, Q):
    said("日本经济自 1992 年起陷于停滞，1993—2012 年实际 GDP 平均每年只增长 0.8\\%", *F["hw_stagnant"],
         *F["hw_growth08"], *F["hw_08"])
    said("1998 年以后，物价多数年份在下跌", *F["hw_fallen"])
    said("2012 年 12 月，消费物价仍比上年同月低 0.1\\%（本书的计算）", 2012, 12, measures()["cpi_2012"])
    assert measures()["cpi_2012"] < 0
    d, y = F["hw_abe"]
    said("2012 年 12 月 26 日，自民党的安倍晋三（Shinzō Abe，1954—2022）出任首相", y, 12, d, *F["loc_abe"])
    has("hw_abe", "December 26, 2012", "Liberal Democratic Party"), has("loc_abe", "Abe, Shinzō, 1954-2022")
    has("hw_platform", "radical action")
    said("11 月起，他就主张日本银行提高通胀目标", 11)
    has("hw_unlimited", "Beginning in November 2012")
    said("12 月 16 日当选以后", 12, F["hw_threat"][0])
    has("hw_threat", "After his election on December 16", "revise the law granting the Bank of Japan independence")
    has("hw_program", "monetary expansion, fiscal stimulus, and structural reforms"), has("hw_arrows", "Japanese legend")
    has("hw_first", "a monetary policy regime change")
    y, pct = F["hw_second"]
    said("第二支是财政，2013 年 2 月，国会通过了相当于 GDP 2\\% 的补充预算", y, 2, pct)
    has("hw_second", "In February 2013", "much smaller than this headline number suggests")
    d, y = F["a13_date"]
    said("2013 年 1 月 22 日，日本银行以 7 比 2 的多数，把物价稳定的目标定为消费物价同比上涨 2\\%", y, 1, d,
         *F["a13_vote"], F["a13_target"][0])
    has("a13_dissent", "Mr. T. Sato and Mr. T. Kiuchi dissented")
    say("政策委员会共九位委员，各投一票（本书的解读）。")                     # 九: the votes of the Board
    assert sum(F["a13_vote"]) == sum(F["q13_continue"]) == sum(F["y16_vote"]) == 9
    has("j13_coordination", "strengthen their policy coordination"), has("j13_earliest", "at the earliest possible time")
    has("j13_fiscal", "a sustainable fiscal structure", "the credibility of fiscal management")
    said("伯南克（Ben Bernanke，1953— ）评论 Hausman 与 Wieland 时说", 1900 + F["loc_bernanke"][0])
    has("bc_closest", "as close to a credible regime change"), has("bc_regime", "the set of rules")
    has("bc_only", "only by achieving a credible change in the policy regime")
    has("bc_steps", "took concrete steps"), has("bc_independence", "its cherished independence")
    has("bc_replaced", "replaced a governor of the central bank")
    said("伯南克说，这是罗戈夫（Kenneth S. Rogoff，1953 年生）“鹰派央行行长”模型的一个变体", Y["loc_rogoff"])
    has("bc_rogoff", "a variant of Kenneth Rogoff's")
    say("\\chref{ch:credibility}讲过，罗戈夫说，应当挑一个比社会更看重通胀、又不无限看重的行长。")


def qqe(F, Y, Q):
    said("4 月 4 日的决定有四项，前三项一致通过", 4, F["q13_date"][0])
    has("q13_unanimous", "by a unanimous vote")
    has("q13_base", "from the uncollateralized overnight call rate to the monetary base")
    said("第一，货币市场操作的主要目标，从无担保隔夜拆借利率改为基础货币，每年增加约 60 万亿至 70 万亿日元", *F["q13_pace"])
    said("\\chref{ch:zlb}讲过，国际清算银行的数据里，日本银行 2013 年 5 月到 2016 年 8 月没有政策利率",
         *told("ch66_zlb", "2013 年 5 月到 2016 年 8 月没有政策利率"))
    say("\\chref{ch:zlb}讲过，基础货币是流通中的现金加上金融机构在央行的存款。")
    a, ya, _, _, b, yb = F["q13_path"]
    said("基础货币将从 2012 年底的 138 万亿日元增加到 2014 年底的 270 万亿", ya, a, yb, b)
    said("第二，国债的持有余额每年增加约 50 万亿日元，包括 40 年期在内", *F["q13_jgb"], *F["q13_40y"])
    said("从现在的不到 3 年延长到 7 年左右", *F["q13_maturity"])
    has("q13_maturity", "slightly less than three years")
    has("q13_risk", "lowering risk premia")
    a, b = F["q13_etf"]
    said("交易所交易基金每年增加约 1 万亿日元，日本的不动产投资信托增加约 300 亿日元", a, 10 * b)
    has("q13_etf", "30 billion yen respectively")
    said("第四项以 8 比 1 的多数通过，只要为稳定地维持 2\\% 的目标所必需，就一直实行这一政策", *F["q13_continue"],
         F["q13_target"][0])
    has("q13_necessary", "in a stable manner")
    has("q13_drastic", "drastically change"), has("q13_expectations", "markets and economic entities")
    said("克服持续了近 15 年的通缩", *F["q13_15years"])
    d, y = F["q13_rule"]
    said("2001 年 3 月 19 日起，它实际持有的长期国债，余额要低于银行券的发行余额", y, 3, d)
    has("q13_rule", "March 19, 2001", "effectively held by the Bank")
    say("\\chref{ch:zlb}讲过，第一次量化宽松买长期国债，就以银行券的发行余额为上限。")
    said("2013 年，这条“银行券规则”暂时停用", Y["q13_suspend"])
    has("q13_suspend", "temporarily suspend"), has("q13_notfiscal", "not for the purpose of financing fiscal deficits")
    m = measures()
    said("2012 年 12 月底，它所持的国债与银行券余额相当；2016 年 12 月底，已是银行券的 3.5 倍（本书的计算）", 2012, 12,
         2016, 12, m["jb_2016"])
    said("\\chref{ch:alternatives}讲过，1932 年 11 月 25 日，日本银行开始直接承购新发的赤字公债",
         *told("ch30_alternatives", "1932 年 11 月 25 日，日本银行开始直接承购新发的赤字公债"))
    has("sz_nov25", "November 25, 1932")
    said("那一章还讲过，1947 年的《财政法》第 5 条禁止日本银行承购国债",
         *told("ch30_alternatives", "1947 年的《财政法》第 5 条禁止日本银行承购国债"))
    # the comparison box of 1932-1936
    a, b = told("ch30_alternatives", "\\begin{case}{日本 · 1932—1936 · 日本银行承购国债}")
    y = F["q13_date"][1]
    said("\\begin{compare}{日本银行与国债：1932—1936 年的承购与 2013 年以后的买入}{1932—1936 年}{2013 年以后}",
         a, b, y, a, b, y)
    say("{直接从政府承购新发的赤字公债\\cite{shizume2009}}")
    say("{补充通货，让军费等所需的国债容易发行，又压低利率\\cite{boj1984}}")
    assert "承购除了补充通货，还让九一八事变以后军事行动所需的国债容易发行，又压低了利率" in chapter("ch30_alternatives")
    said("{实现 2\\% 的物价稳定目标，不是为财政赤字融资", F["q13_target"][0])
    said("{除了 1937 年 8 月的一次，新发的国债都由日本银行与大藏省的存款部承购",
         *told("ch30_alternatives", "除了 1937 年 8 月的一次"))
    s1 = told("ch30_alternatives", "1933—1935 年，日本银行承购了约 25.7 亿日元，卖出约 23.4 亿日元，卖出的占 91.3\\%")
    s2 = told("ch30_alternatives", "1936 年卖不动了。这一年日本银行承购约 15.8 亿日元，只卖出约 6.9 亿，卖出的占 43.4\\%")
    said("{再卖给市场，1933—1935 年卖出 91.3\\%，1936 年只卖出 43.4\\%", s1[0], s1[1], s1[4], s2[0], s2[3])
    said("{大多持有到期（本书的解读），2024 年以后逐步减少买入", F["r24_date"][1])
    say("新发的国债都由日本银行与大藏省的存款部承购，发多少由政府定（本书的解读）")
    say("要紧的是，日本银行能不能按自己的判断停下来（本书的解读）。")
    # the comparison box of the two easings
    a, b = told("ch66_zlb", "\\begin{case}{日本 · 2001—2006 · 量化宽松}")
    said("\\begin{compare}{两次量化宽松：2001—2006 年与 2013 年起}{2001—2006 年}{2013 年起}", a, b, y, a, b, y)
    lo, hi, _ = F["ug_3035"]
    said("{金融机构在日本银行的经常账户（即活期存款）余额，最高 30 万亿至 35 万亿日元", lo, hi)
    assert "这里的经常账户，是金融机构在日本银行开的活期存款账户" in chapter("ch66_zlb")
    say("{事后的研究认为，主要来自承诺", "{当时的设想是彻底改变市场与经济主体的预期")
    said("{基础货币，每年增加 60 万亿至 70 万亿日元", *F["q13_pace"])
    _, b, y2 = F["ug_400"]
    said("{2002 年 10 月起每月 1.2 万亿日元，以银行券的发行余额为上限", y2, 10, b / 1000)
    has("ug_400", "beginning in October 2002"), has("ug_jgb", "up to a ceiling of the outstanding balance of banknotes")
    said("{每年增加约 50 万亿日元，包括 40 年期；银行券规则暂时停用", *F["q13_jgb"], *F["q13_40y"])
    say("{维持到核心消费物价的同比涨幅稳定地为零或以上")
    has("ug_commit", "registers stably at zero percent or an increase")
    said("{以约两年为期，尽早实现 2\\%", F["q13_target"][0])
    has("ug_duration", "lowering the yield curve centering on the short- to medium-term range")
    said("\\cmpsum{2013 年把量与期限都放大了许多", y)
    # the first results
    said("Hausman 与 Wieland 说，2013 年日元对美元贬值 21\\%，日经 225 股价指数上涨 57\\%", F["hw_cpi"][4],
         *F["hw_yen"])
    has("hw_yen", "Over the year")
    m_, a, y1, b, y2 = F["hw_cpi"]
    said("消费物价的同比涨幅，从 2012 年 12 月的$-0.1\\%$升到 2013 年 12 月的 1.6\\%", y1, 12, a, y2, 12, b)
    assert m_ == 12
    has("hw_cpi", "from negative 0.1 percent in December 2012 to positive 1.6 percent in December 2013")
    has("hw_yencpi", "the weaker yen on imported energy and food prices"), has("hw_yencpi", "even the CPI excluding food and energy rose")
    said("安倍经济学在 2013 年结束了通缩", *F["hw_ended"])
    said("它让 2013 年的产出增长提高了 0.9 至 1.8 个百分点，其中货币政策至多贡献 1 个百分点", *F["hw_output"], 1)
    has("hw_output", "Monetary policy alone accounted for up to a percentage point")
    said("可 2\\% 的目标还没有完全被人相信", F["hw_credible"][0])
    y, a, b = F["hw15_tax"]
    said("2014 年 4 月，消费税从 5\\% 提到 8\\%", y, 4, a, b)
    has("hw15_tax", "in April 2014")
    d, y = F["a13_date"]
    said("日本银行 2013 年 1 月假定加税全部转嫁，算出这次加税会把 2014 财年的消费物价推高 2.0 个百分点", y, 1,
         *F["a13_fy"], F["a13_tax"][1])
    has("a13_passed", "fully passed on")
    said("消费税是对商品与服务的消费征的税，日本的财年从每年 4 月算起（本书的解读）", 4)
    m = measures()
    first, last = m["cpi_high"][0], m["cpi_high"][-1]
    said("按国际清算银行的数据，2013 年 4 月到 2022 年 3 月，消费物价的同比涨幅达到 2\\% 的，只有 2014 年 4 月到 2015 年 3 月这一年（本书的计算）",
         2013, 4, 2022, 3, 2, *ym(first), *ym(last))
    say("这正是加税的那一年。")
    said("扣掉日本银行估计的 2.0 个百分点，这一年的涨幅也不到 2\\%（本书的计算）", F["a13_tax"][1], 2)
    assert m["tax_max"] - F["a13_tax"][1] < 2 < m["tax_max"]
    # October 2014
    has("o14_weak", "a substantial decline in crude oil prices")
    d, y = F["o14_date"]
    said("2014 年 10 月 31 日，日本银行以 5 比 4 扩大宽松", y, 10, d, *F["o14_vote"])
    said("基础货币每年增加约 80 万亿日元，比原来多 10 万亿至 20 万亿", *F["o14_base"])
    said("国债的持有余额每年也增加约 80 万亿，平均剩余期限延长到 7 至 10 年", F["o14_jgb"][0], *F["o14_maturity"])
    said("交易所交易基金增加到每年约 3 万亿日元", *F["o14_etf"])
    has("o14_mindset", "conversion of deflationary mindset")
    said("基础货币 2014 年 12 月的月平均余额，是 2012 年 12 月的两倍", 2014, 12, 2012, 12)
    assert 1.95 < m["base_ratio"] < 2.05
    said("日本银行所持的国债，从 89 万亿日元增加到 202 万亿（本书的计算）", m["jgb_2012"], m["jgb_2014"])
    y1, _, y2, _ = F["hw15_base"]
    said("Hausman 与 Wieland 2015 年说，2012 年第四季度到 2015 年第一季度，基础货币从 GDP 的 25\\% 增加到 57\\%",
         Y["hw15_base"], y1, y2, *F["hw15_base2"])
    assert F["hw15_base"][1] == 4 and F["hw15_base"][3] == 1
    said("可实际发生的通胀与预期的通胀都还没有到 2\\%，安倍经济学对产出的作用也不大", F["hw15_neither"][0])
    has("hw15_neither", "The real effects of Abenomics have been modest")


def negative(F, Y, Q):
    said("\\chref{ch:prices}讲过，2016 年 1 月 29 日，日本银行以 5 票对 4 票决定，对金融机构存在日本银行的活期存款适用负 0.1\\% 的利率，并采用三层结构",
         *told("ch03_prices", "日本银行在 2016 年 1 月 29 日以 5 票对 4 票决定"),
         *told("ch03_prices", "活期存款适用负 0.1\\% 的利率"))
    assert "日本银行采用三层结构" in chapter("ch03_prices")
    has("n16_oil", "crude oil prices"), has("n16_reasons", "might be delayed")
    said("\\chref{ch:zlb}讲过，2014 年年中以来，欧洲有四家中央银行把政策利率降到了零以下",
         *told("ch66_zlb", "2014 年年中以来，欧洲有四家中央银行把政策利率降到了零以下"))
    has("n16_shirai", "misunderstood as reaching a limit"), has("n16_ishida", "significantly positive effects")
    has("n16_kiuchi", "in a crisis situation"), has("qa_tiers", "would not be impaired")
    has("n16_sato", "slows down the pace of increase in the monetary base")
    has("qa_marginal", "Transaction prices in financial markets"), has("qa_continue", "passed on to its purchasing prices")
    said("收益率低于$-0.1\\%$的国债，它也可以买", *F["n16_below"])


def ycc(F, Y, Q):
    d, y = F["y16_date"]
    said("2016 年 9 月 21 日，日本银行公布了对三年半宽松的综合评估", y, 9, d)
    has("y16_date", "September 21, 2016"), has("y16_assessment", "comprehensive assessment")
    has("y16_nodeflation", "no longer in deflation")
    said("2\\% 的目标却没有实现", *F["y16_notachieved"])
    a, b, y, c = F["y16_three"]
    said("外部的原因有三：原油价格下跌、2014 年 4 月加税以后需求疲弱、新兴经济体放慢", y, 4)
    assert (a, b, c) == (1, 2, 3)
    has("y16_adaptive", "largely adaptive, that is, backward-looking")
    say("\\chref{ch:naturalrate}讲过，适应性预期是按去年的通胀预期今年。")
    has("y16_name", "QQE with Yield Curve Control"), has("y16_two", "\"yield curve control\"")
    said("短期的政策利率，是对一部分活期存款适用的$-0.1\\%$", *F["y16_short"])
    said("它买进国债，让 10 年期国债的收益率保持在零左右", *F["y16_10y"])
    said("持有余额每年约增加 80 万亿日元", *F["y16_pace"])
    has("y16_maturity", "will be abolished")
    said("这项方针以 7 比 2 通过", *F["y16_vote"])
    said("新工具有两种，以 8 比 1 通过", *F["y16_tools"])
    has("y16_fixed", "(fixed-rate purchase operations)"), has("y21_unlimited", "an unlimited amount")
    a, b = F["y16_funds"]
    said("另一种是固定利率的资金供给，期限从最长 1 年延长到最长 10 年", b, a)
    said("它随时可以对 10 年期与 20 年期等国债进行固定利率买入", *F["y16_spike"])
    has("y16_spike", "In case of a spike in interest rates")
    said("直到观察到的核心消费物价（不含生鲜食品的全部项目）的同比涨幅超过 2\\%", *F["y16_overshoot"])
    has("y16_overshoot", "(all items less fresh food)")
    a, b, one = F["y16_mb100"]
    said("基础货币会超过 GDP 的 100\\%，约 500 万亿日元", a, b)
    assert one == 1
    has("y16_mb100", "in slightly over one year")
    said("当时日本约为 80\\%，美国与欧元区约为 20\\%", *F["y16_ratio"])
    has("y16_dissent", "Mr. T. Sato and Mr. T. Kiuchi")
    said("Sato 认为，把 10 年以内的收益率压在负值", *F["y16_sato2"])
    has("y16_sato", "not a realistic target"), has("y16_kiuchi", "further increase a pace")
    has("y16_kiuchi2", "distort the pricing mechanism")
    m = measures()
    said("2016 年，日本银行所持的国债增加了 79 万亿日元；2019 年只增加了 16 万亿（本书的计算）", 2016,
         m["jgb_year"][2016], 2019, m["jgb_year"][2019])
    say("\\chref{ch:warfinance}讲过，联邦储备体系在战时钉住国债的利率，买进多少由市场决定。")
    # the comparison box
    said("\\begin{compare}{量化宽松与收益率曲线控制}{量化宽松（2013—2016 年）}{收益率曲线控制（2016—2024 年）}",
         F["q13_date"][1], F["y16_date"][1], F["y16_date"][1], F["x24_date"][1])
    said("{价格，即短期利率与 10 年期收益率", *F["y16_10y"])
    a, b = told("ch66_zlb", "\\begin{case}{日本 · 2001—2006 · 量化宽松}")
    said("{日本银行 2001—2006 年的量化宽松", a, b)
    said("{1951 年协议以前，美联储给长期国债收益率设的 2.5\\% 上限", *F["b02_accord"], *F["b02_25"])
    has("b02_accord", "Federal Reserve-Treasury Accord of 1951"), has("b02_25", "a ceiling of 2-1/2 percent")
    say("后者的威力与风险，都在“无限量”这三个字上（本书的概括）。")
    # the bands
    d, y = F["y18_date"]
    said("2018 年 7 月 31 日，日本银行说，10 年期收益率保持在零左右", y, 7, d, *F["y18_move"])
    has("y18_move", "may move upward and downward to some extent")
    said("这项决定以 7 比 2 通过，反对者之一 Harada", *F["y18_vote"])
    has("y18_harada", "too ambiguous")
    d, y = F["y21_date"]
    said("2021 年 3 月 19 日，日本银行写明，10 年期收益率的波动范围是目标上下约 0.25 个百分点", y, 3, d, *F["y21_range"])
    said("它说，2018 年 7 月，范围已从上下约 0.1 个百分点扩大到约两倍", *F["y21_july"], 7, *F["y21_double"])
    has("y21_july", "July 2018"), has("y21_double", "in about double the range")
    has("y21_consecutive", "for consecutive days")
    d, y = F["y22_date"]
    said("2022 年，守线越来越难。12 月 20 日", y, 12, d)
    has("y22_overseas", "volatility in overseas financial and capital markets has increased")
    has("y22_vote", "unanimous"), has("y22_modify", "in order to improve market functioning")
    said("波动范围从上下约 0.25 个百分点扩大到约 0.5 个百分点", *F["y22_range"])
    a, b = F["y22_daily"]
    said("每个营业日，它都按 0.5\\% 的利率买 10 年期国债", b, a)
    has("y22_daily", "every business day")
    said("每月买国债的量，从 7.3 万亿日元增加到约 9 万亿", *F["y22_monthly"])
    m = measures()
    p, v = m["jgb_step"]
    said("2023 年 1 月，日本银行所持的国债一个月增加了 20 万亿日元，是 2012 年以来最多的一个月（本书的计算）", *ym(p), v,
         int(series("jgb").index[0][:4]))
    # Ueda
    d, y, _, _ = F["ueda_term"]
    said("2023 年 4 月 9 日，植田和男（Kazuo Ueda，1951 年生）就任行长", y, 4, d, F["ueda_birth"][1])
    has("ueda_term", "from April 9, 2023"), has("ueda_birth", "September 20, 1951")
    said("他 1980 年在麻省理工学院获得经济学博士", *F["ueda_phd"])
    has("ueda_phd", "Massachusetts Institute of Technology"), has("ueda_tokyo", "The University of Tokyo")
    a, _, b = F["ueda_board"]
    said("1998—2005 年当过日本银行的审议委员", a, b)
    d, y = F["y23_date"]
    said("7 月 28 日，日本银行以 8 比 1 决定，把范围的上下限当作参考，不再当作死的界限", 7, d, *F["y23_vote"])
    has("ueda_vote23", "UEDA Kazuo"), has("y23_reference", "not as rigid limits")
    a, b = F["y23_daily"]
    said("它改为每个营业日按 1.0\\% 的利率买 10 年期国债", b, a)
    has("y23_capping", "strictly capping")
    d, y = F["y23b_date"]
    said("10 月 31 日，1.0\\% 的上限也改为只作参考", 10, d, *F["y23b_reference"])
    has("y23b_reference", "as a reference")


def figure_ycc(F, Y, Q):
    bands = ycc_bands()
    y = yields()
    said("\\fig{abe_ycc}{收益率曲线控制，2013—2026 年。(a) 10 年期国债收益率，每日，百分比", y.index[0].year,
         y.index[-1].year, 10)
    said("用财务省的固定期限收益率，与日本银行盯的新发 10 年期国债略有出入", *F["y16_10y"])
    (s1, w1), (s2, w2), (s3, w3), (s4, w4) = [(a, w) for a, _, w in bands]
    e4 = bands[-1][1]
    said(f"2016 年 9 月 21 日起上下约 0.1 个百分点，2018 年 7 月 31 日起约 0.2，2021 年 3 月 19 日起约 0.25，2022 年 12 月 20 日到 2023 年 7 月 27 日约 0.5",
         s1.year, s1.month, s1.day, w1, s2.year, s2.month, s2.day, w2, s3.year, s3.month, s3.day, w3, s4.year,
         s4.month, s4.day, e4.year, e4.month, e4.day, w4)
    a, b, level = ycc_reference()
    said("点线是 2023 年 7 月 28 日到 2024 年 3 月 18 日的 1.0\\%，先是每日固定利率买入的利率，10 月 31 日起只作参考",
         a.year, a.month, a.day, b.year, b.month, b.day, level, 10, F["y23b_date"][0])
    said("(b) 日本银行所持的国债（蓝色实线）与银行券的发行余额（琥珀色虚线），2012 年 1 月起每月月末，万亿日元", 2012, 1)
    assert series("jgb").index[0] == "2012-01"


def case(F, Y, Q):
    said("\\begin{case}{澳大利亚 · 2020—2021 · 收益率目标}", F["rba_start"][1], F["rba_discontinued"][0])
    d, y, n, r = F["rba_start"]
    say("澳大利亚储备银行是澳大利亚的中央银行")
    has("rba_only", "the only central bank")
    said("2020 年 3 月 19 日，它的理事会给 3 年期澳大利亚政府债券的收益率定了约 0.25\\% 的目标", y, 3, d,
         n, r)
    has("rba_start", "On 19 March 2020", "three-year Australian Government bonds")
    y, a, b, n = F["rba_sep"]
    said("盯的是一只 2023 年 4 月到期的债券；2020 年 9 月，储备银行说，等 2024 年 4 月到期的那只最接近三年，就改盯它", a, 4,
         y, 9, b, 4)
    has("rba_sep", "In September 2020", "from the April 2023 bond to the April 2024 bond", "closest to three years")
    assert n == 3
    y, r = F["rba_nov"]
    said("11 月，目标降到约 0.10\\%", 11, r)
    has("rba_nov", "In November 2020")
    y, a, b = F["rba_jul"]
    said("2021 年 7 月，理事会决定继续盯 2024 年 4 月到期的那只", y, 7, a, 4)
    has("rba_jul", "In July 2021", "retain the April 2024 bond")
    say("盯一只到期日固定的债券，目标的期限就随着时间缩短（本书的解读）。")
    _, a, b = F["rba_avg"]
    said("目标债券的收益率平均是 0.24\\% 与 0.09\\%", a, b)
    has("rba_avg", "0.10 per cent targets")
    a, b = F["rba_cpi"]
    said("2021 年 10 月下旬，公布的消费物价同比上涨 3\\%，基础通胀是 2.1\\%", F["rba_discontinued"][0], 10, a, b)
    has("rba_oct", "In late October"), has("rba_cpi", "over the year")
    said("此后几天，储备银行没有再买 2024 年 4 月到期的那只债券", *F["rba_oct"], 4)
    has("rba_absence", "the absence of purchases as a sign")
    y, a, b = F["rba_jump"]
    said("从星期四上午到星期五收盘，这只债券的收益率从 24 个基点升到 77 个基点", a, b)
    has("rba_jump", "on the Thursday following the CPI release", "close on Friday")
    said("100 个基点是 1 个百分点（本书的解读）", 100, 1)
    said("11 月，储备银行停止了这个目标", 11)
    has("rba_discontinued", "In November 2021")
    said("储备银行 2022 年在检讨里认为，2021 年底的退出是无序的", *F["rba_later"], *F["rba_disorderly"])
    has("rba_disorderly", "in late 2021 was disorderly"), has("rba_damage", "reputational damage")
    has("rba_short", "short enough to sustain very high confidence"), has("rba_preferred", "would be preferred")
    has("rba_only", "the only central bank")
    box = tex_text()[tex_text().index("\\begin{case}"):tex_text().index("\\end{case}")]
    assert "澳大利亚" in box and "美国" not in box and "英国" not in box


def exit_(F, Y, Q):
    said("\\chref{ch:prices}讲过，2024 年 3 月 19 日，日本银行把无担保隔夜拆借利率的目标定在 0 到 0.1\\% 左右",
         *told("ch03_prices", "2024 年 3 月 19 日，日本银行认为"),
         *told("ch03_prices", "的目标定在“0 到 0.1\\% 左右”"))
    has("x24_date", "March 19, 2024")
    said("这项决定以 7 比 2 通过\\cite{boj2024}", *F["x24_vote"])
    has("x24_roles", "have fulfilled their roles"), has("x24_overshoot", "fulfilled the conditions")
    has("x24_primary", "a primary policy tool"), has("x24_jgb", "broadly the same amount")
    said("国债大体照原来的量买，每月约 6 万亿日元", *F["x24_6tn"])
    has("x24_etf", "discontinue purchases of exchange-traded funds")
    has("x24_against", "NAKAMURA Toyoaki and NOGUCHI Asahi"), has("x24_nakamura", "small and mediumsized firms")
    has("x24_noguchi", "simultaneously should be avoided")
    d, y = F["r24_date"]
    said("2024 年 7 月 31 日，日本银行以 7 比 2 把短期利率的目标提到 0.25\\% 左右", y, 7, d, *F["r24_vote"],
         *F["r24_rate"])
    d1, y1 = F["r25a_date"]
    d2, y2 = F["r25b_date"]
    said("2025 年 1 月 24 日提到 0.5\\%，12 月 19 日提到 0.75\\%", y1, 1, d1, *F["r25a_rate"], 12, d2, *F["r25b_rate"])
    assert y1 == y2
    has("r25a_date", "January 24, 2025"), has("r25b_date", "December 19, 2025")
    for rid in ("r24_real", "r25a_real", "r25b_real"):
        has(rid, "remain significantly negative")
    d, y = F["r26a_date"]
    d2, y2 = F["r26c_date"]
    said("2026 年 6 月 16 日，它把目标提到 1.0\\%", y, 6, d, *F["r26a_rate"])
    said("9 月 18 日，它以 7 比 2 提到 1.25\\%", 9, d2, *F["r26c_vote"], *F["r26c_rate"])
    has("r26a_date", "June 16, 2026"), has("r26c_date", "September 18, 2026")
    said("到 9 月，它只说实际利率仍处在低水平", 9)
    has("r26c_real", "remained at low levels")
    d, y = F["r26d_date"]
    said("10 月 30 日，它以 8 比 1 维持 1.25\\%", 10, d, *F["r26d_hold"], *F["r26c_rate"])
    said("审议委员 Takata 提议提到 1.5\\%", *F["r26d_15"])
    has("r26d_takata", "neutral"), has("r26d_15", "defeated")
    # the purchases
    y = F["r24_date"][1]
    a, y3 = F["r24_3tn"]
    said("2024 年 7 月，日本银行定了减少买入的计划，原则上每季减少约 4,000 亿日元，到 2026 年 1—3 月降到每月约 3 万亿",
         y, 7, 10 * F["r24_plan"][0], y3, 1, 3, a)
    has("r24_3tn", "January-March 2026"), has("r24_plan", "each calendar quarter")
    has("r24_formed", "to be formed in financial markets")
    b, y4, y5, c = F["r26b_plan"]
    said("2026 年 6 月，它以 7 比 1 定了新的计划", F["r26a_date"][1], 6, *F["r26b_vote"])
    said("新计划每季减少约 2,000 亿日元，2027 年 4 月起每月约 2 万亿", 10 * b, y5, 4, c)
    has("r26b_plan", "From April 2027"), has("r26b_vote", "7-1")
    y, a, pct = F["r26b_2027"]
    said("按它的预计，2027 年 3 月底所持的国债约 480 万亿日元，比 2024 年 6 月底少约 17\\%", y, 3, a, *F["r26b_june"], 6,
         pct)
    has("r26b_2027", "End-March 2027"), has("r26b_from", "Percent reduction from end"), has("r26b_june", "June 2024")
    y, a, b = F["r26b_2030"]
    said("2030 年 3 月底，约为 350 万亿至 370 万亿", y, 3, a, b)
    # the ETFs
    said("2025 年 9 月，日本银行决定按账面价值每年卖出约 3,300 亿日元，2026 年 1 月开始", *F["r26d_sep2025"], 9,
         10 * F["r26d_330"][0], *F["r26d_started"], 1)
    has("r26d_sep2025", "September 2025"), has("r26d_330", "on a book value basis"), has("r26d_started", "January 2026")
    share, pace = F["r26d_860"]
    said("2026 年 10 月，它把速度提到每年约 8,600 亿日元，约为市场成交额的 0.1\\%，2027 年 1 月起实行",
         F["r26d_date"][1], 10, 10 * pace, share, *F["r26d_jan2027"], 1)
    has("r26d_jan2027", "January 2027")
    m = measures()
    said("2026 年 11 月底，它按账面价值仍持有约 37 万亿日元", 2026, 11, m["etf_last"])
    say("照这个速度，要卖四十多年（本书的计算）")
    # the balance sheet
    said("\\chref{ch:zlb}讲过，按国际清算银行的数据，日本银行的总资产 2021 年第一季度最高，是 GDP 的 129\\%",
         *told("ch66_zlb", "2021 年第一季度最高，是 129\\%"))
    p, v = m["jgb_peak"]
    q, w = m["jgb_last"]
    said("日本银行所持的国债，2023 年 11 月底最多，约 598 万亿日元；2026 年 11 月底是 507 万亿，少了 15\\%（本书的计算）",
         *ym(p), v, *ym(q), w, 100 * (1 - w / v))
    p, v = m["cur_peak"]
    said("金融机构在日本银行的活期存款，2024 年 4 月底最多，约 570 万亿日元，2026 年 11 月底是 408 万亿（本书的计算）",
         *ym(p), v, *ym(q), m["cur_last"])
    # the review
    a, b, y = F["rv_decided"]
    n, _ = F["rv_25"]
    said("2024 年 12 月，日本银行发表了对过去 25 年货币宽松的多角度评估", y, 12, n)
    has("rv_25", "since the late 1990s"), has("rv_functioning", "became more pronounced")
    has("rv_share", "extremely large for some time"), has("rv_intermediation", "there is no evidence")
    has("rv_intermediation2", "impeded financial intermediation"), has("rv_losses", "negative equity")
    has("rv_soundness", "is important")
    say("退出为什么这么难？难处有三（本书的概括）。")


def debate(F, Y, Q):
    said("Hausman 与 Wieland 2014 年说，2\\% 的目标还没有完全被人相信", Y["hw_credible"], *F["hw_credible"])
    said("克鲁格曼（Paul Krugman，1953 年生）评论时担心，2\\% 的目标太低，会变成一个自我否定的预言", Y["loc_krugman"],
         *F["pk_low"])
    has("loc_krugman", "Krugman, Paul R."), has("pk_low", "a self-denying prophecy"), has("pk_bold", "not bold enough")
    has("bc_noteasy", "is not so easy in practice"), has("bc_adaptive", "some type of adaptive learning")
    has("bc_credible", "should be exceptionally credible"), has("bc_modest", "appear to have moved up only modestly")
    said("日本银行 2016 年在综合评估里也认为", F["y16_date"][1])
    said("2024 年，日本银行在多角度评估里认为，仅靠影响预期，不足以把通胀稳定在 2\\%", F["rv_decided"][2], *F["rv_expectations2"])
    has("rv_expectations", "influencing expectations alone")
    has("hd_timidity", "He agreed with Krugman's comment")
    said("2013 年各种度量都显示通胀预期上升了", *F["hd_measures"])
    has("hd_timidity", "the potential for")
    said("Hausman 与 Wieland 2015 年说，预期持续偏低，主要反映 2\\% 的目标不完全可信", Y["hw15_credibility"],
         *F["hw15_credibility"])
    has("hw15_credibility", "although we cannot rule")
    has("ts_name", "Professor TSURU Kotaro, Keio University"), has("ts_adhered", "perhaps adhered too strongly")
    has("ts_natural", "likely quite natural")
    said("还问当初把目标定在 1\\% 左右会不会更好", *F["ts_1pct"])
    m = measures()
    said("2022 年 4 月以后物价涨了起来（\\figref{fig:abe_prices}）", 2022, 4)
    assert m["after"][0] > m["after"][1] / 2
    # the second debate
    said("日本银行 2013 年说，买国债是为了实施货币政策，不是为财政赤字融资", F["q13_date"][1])
    said("2024 年，日本银行在多角度评估里还写到，有人指出", F["rv_decided"][2])
    has("rv_mix", "a policy mix of fiscal and monetary policy tends to"), has("rv_discipline", "it was pointed out")
    has("ts_complementary", "even if unintentionally, a complementary role")
    has("ts_close", "an unlimited amount of JGBs, even from private financial institutions")
    said("Gagnon 说，日本银行若能把通胀预期抬高 2 个百分点而长期利率不涨，日本的财政赤字就会减少 3 个百分点",
         *F["hd_gagnon"])
    has("hd_orphanides", "distributional consequences", "the baseline scenario could be"), has("hd_debt", "still unsustainable")
    has("rv_aim", "should not be to support monetary financing of government debt")
    has("ts_cheap", "rather than resorting to cheap talk")


def sources_box(F, Y, Q):
    a, y, b, y2 = F["qa_added"]
    said("日本银行 2016 年 1 月的问答，后来几次增补与修订；第 8 问是 2 月 3 日加的，3 月 15 日修订", y, 1,
         F["qa_q8"][0], 2, a, 3, b)
    assert y == y2
    has("qa_added", "(Added on February 3, 2016 and amended on March 15, 2016)")
    has("rv_translation", "prepared by the Bank's staff")
    a, b, y = F["rv_decided"]
    said("日本银行的看法由 2024 年 12 月 18—19 日的政策会议决定", y, 12, a, b)
    has("rv_decided", "December 18 and 19, 2024")
    said("文中说到“2022 年 5 月”，又说储备银行将在 2022 年晚些时候检讨别的工具，所以本书把它记作 2022 年的检讨（本书的核对）",
         *F["rba_may"], 5, *F["rba_later"], *F["rba_later"])
    has("rba_may", "In May 2022"), has("rba_later", "later in 2022")


def legacy(F, Y, Q):
    ten, thirty = told("ch03_prices", "到 2026 年 9 月 30 日，10 年期收益率为 3.057\\%，30 年期为 4.098\\%")[4::2]
    said("\\chref{ch:prices}讲过，2026 年 9 月 30 日，10 年期国债收益率约 3.1\\%", 2026, 9, 30, 10, ten)
    said("那一天，30 年期约 4.1\\%\\cite{mof2026}", 30, thirty)
    y = yields()
    assert y.loc["2026-09-30", "10Y"] == ten and y.loc["2026-09-30", "30Y"] == thirty
    hi, last = told("ch63_minsky", "最高是 2023 年 9 月末的 53.9\\%")[-1], told("ch63_minsky", "2026 年 6 月末是 46.7\\%")
    said("\\chref{ch:minsky}讲过，按市值，日本银行持有的国债占全部国债的比例最高是 53.9\\%，2026 年 6 月末是 46.7\\%", hi,
         *last)
    assert "按市值" in chapter("ch63_minsky")
    c = series("cpi")
    said("\\fig{abe_prices}{物价与汇率，2012—2026 年。(a) 日本消费物价（全部项目）的同比涨幅，每月，百分比；点线是 2\\% 的目标",
         int(c.index[0][:4]), int(c.index[-1][:4]), F["q13_target"][0])
    said("(b) 日元对美元的汇率，东京市场下午 5 点的月平均，日元每美元", 17 - 12)
    assert "17:00 in JST" in load_snapshot(DATA)[1]["series"]
    m = measures()
    said("2022 年 4 月以后，消费物价的同比涨幅多数月份在 2\\% 以上（本书的计算）", 2022, 4, 2)
    said("日元对美元的月平均，2012 年 11 月是 81 日元，2026 年 7 月最弱，是 162 日元（本书的计算）", 2012, 11,
         m["yen_2012"], *ym(m["yen_peak"][0]), m["yen_peak"][1])
    d, y = F["r26d_date"]
    said("2026 年 10 月，日本银行预计 2026—2028 财年的核心消费物价分别上涨 2.5\\%、2.6\\% 与 2.0\\%", y, 10,
         F["e26_fy"][0], F["e26_fy"][2], *F["e26_cpi"])
    has("e26_fy", "medians of forecasts"), has("e26_cpi", "(less fresh")
    has("e26_tax", "the proposed reduction in the consumption tax on food and beverages")
    say("日本银行买下了近一半的国债")
    assert 40 < last[-1] < 50


def takeaways(F, Y, Q):
    said("\\item 2013 年，政府与日本银行一起宣布了体制转变：2\\% 的目标、约两年为期、基础货币翻番", F["q13_date"][1],
         F["q13_target"][0])
    said("通胀一度回升，但 2022 年以前，涨幅只在加税那一年到过 2\\%", 2022, 2)
    said("\\item 2022 年以后，国债市场的运转恶化，上限一再放宽；2024 年 3 月退出，此后短期利率逐步提到 1.25\\%",
         F["y22_date"][1], F["x24_date"][1], 3, *F["r26c_rate"])


def selfcheck(F, Y, Q):
    said("若存款利率是 0.75\\%，每 100 日元的国债每年净收入多少", F["r25b_rate"][0], 100)
    said("\\item 2013 年以后的买入与 1932 年的承购有什么分别", F["q13_date"][1], Y["sz_nov25"])
    said("\\item 约 210 万亿日元付$+0.1\\%$，只有约 10 万亿付$-0.1\\%$", F["qa_210"][1], 0.1, F["qa_10"][3], 0.1)
    coupon = F["y22_daily"][1]
    said("\\item $0.5-0.75=-0.25$，每年亏 0.25 日元（本书的计算）", coupon, 0.75, coupon - 0.75, coupon - 0.75)
    said("\\item 1932 年是直接从政府承购新发的赤字公债；2013 年以后是从金融机构手里买进已发行的国债", Y["sz_nov25"],
         F["q13_date"][1])


def ending(F, Y, Q):
    said("2014 年 4 月的加税，让 Hausman 与 Wieland 看到了财政的另一面", F["hw15_tax"][0], 4)
    said("他们说，2014 年消费税的负面作用很大，支持税收乘数很大的估计", *F["hw15_multiplier"])
    has("hw15_multiplier", "supporting the high multipliers"), has("hw15_consolidation", "continue to depress")
    has("hw15_vary", "estimates of the tax multiplier in Japan vary widely")
    say(NEXT)


def headings(F, Y, Q):
    for s in ("当时的世界", "量化质化宽松", "负利率", "收益率曲线控制", "退出", "争论", "今天还剩什么"):
        say(f"\\section{{{s}}}")


# ---------------------------------------------------------------------------------------------------
# 6. The figures (figsrc/fig_ch67.py imports these)
def ycc_bands() -> list[tuple[pd.Timestamp, pd.Timestamp, float]]:
    """The ranges around the target of zero that the Bank of Japan stated or described: (first day, last day, half
    width in points). From 21 September 2016 about 0.1 (the statement of March 2021: 'previously'); from 31 July 2018
    about double; from 19 March 2021 about 0.25; from 20 December 2022 to 27 July 2023 about 0.5 (then references)."""
    F = facts()
    day = lambda k, m_: pd.Timestamp(int(F[k][1]), m_, int(F[k][0]))          # noqa: E731
    s16, s18, s21, s22, s23 = (day("y16_date", 9), day("y18_date", 7), day("y21_date", 3), day("y22_date", 12),
                               day("y23_date", 7))
    w = F["y21_double"][0]
    one = pd.Timedelta(days=1)
    return [(s16, s18 - one, w), (s18, s21 - one, 2 * w), (s21, s22 - one, F["y21_range"][1]),
            (s22, s23 - one, F["y22_range"][1])]


def ycc_reference() -> tuple[pd.Timestamp, pd.Timestamp, float]:
    """The 1.0 per cent of July 2023 (the rate of the daily fixed-rate purchases) and October 2023 (a reference), to the
    day before the exit."""
    F = facts()
    return (pd.Timestamp(int(F["y23_date"][1]), 7, int(F["y23_date"][0])),
            pd.Timestamp(int(F["x24_date"][1]), 3, int(F["x24_date"][0])) - pd.Timedelta(days=1), F["y23_daily"][1])


def ycc_panel() -> dict:
    """fig:abe_ycc: (a) the 10-year yield by day from 2013 with the bands and the reference; (b) the JGBs the Bank of
    Japan holds and the banknotes, end of month, trillion yen."""
    y = yields()["10Y"].dropna()
    return {"days": y.index, "ten": y.to_numpy(), "bands": ycc_bands(), "reference": ycc_reference(),
            "months": pd.PeriodIndex(series("jgb").index, freq="M"), "jgb": series("jgb").to_numpy(),
            "banknotes": series("banknotes").to_numpy()}


def prices_panel() -> dict:
    """fig:abe_prices: (a) the consumer prices, year-on-year, per cent; (b) yen per dollar, monthly average."""
    c, y = series("cpi"), series("yen")
    return {"cpi_months": pd.PeriodIndex(c.index, freq="M"), "cpi": c.to_numpy(), "target": facts()["q13_target"][0],
            "yen_months": pd.PeriodIndex(y.index, freq="M"), "yen": y.to_numpy()}


def figures_data() -> None:
    p = ycc_panel()
    days, ten = p["days"], p["ten"]
    start, end = p["bands"][0][0], p["reference"][1]
    during = ten[(days >= start) & (days <= end)]
    after = ten[days > end]
    assert during.max() < 1 < 3 < after.max(), (during.max(), after.max())       # the title of panel (a)
    assert (end - start).days / 365.25 > 7.4                                       # 七年半
    ratio = p["jgb"] / p["banknotes"]
    assert 0.95 < ratio[p["months"] == pd.Period("2012-12", "M")][0] < 1.1 and 4.9 < ratio.max() < 5.0
    q = prices_panel()
    assert len(q["cpi"]) == len(q["cpi_months"]) and q["yen"].max() > 160 and q["yen"][:12].max() < 85
    print("ok the data of the figures")


# ---------------------------------------------------------------------------------------------------
# 7. The book
# the life dates other chapters give (checked there against their records): words, chapter
OTHER_LIVES = [("Haruhiko Kuroda，1944 年生", "ch63_minsky"), ("Ben Bernanke，1953— ", "ch28_depressionus"),
               ("Kenneth S. Rogoff，1953 年生", "ch49_credibility"), ("Paul Krugman，1953 年生", "ch51_latamdebt")]
# what other chapters tell: (words of this chapter, chapter where it is told, words there)
EVENTS = [("\\chref{ch:zlb}讲过，日本银行 2006 年退出了第一次量化宽松", "ch66_zlb", "日本银行 2006 年退出了量化宽松"),
          ("\\chref{ch:japanbubble}讲过，泡沫破裂以后，银行跟着出了事，增长也停了下来", "ch58_japanbubble", "银行跟着出了事"),
          ("\\chref{ch:japanbubble}讲过，泡沫破裂以后，银行跟着出了事，增长也停了下来", "ch58_japanbubble", "增长也停了下来"),
          ("\\chref{ch:credibility}讲过，罗戈夫说，应当挑一个比社会更看重通胀、又不无限看重的行长", "ch49_credibility",
           "罗戈夫说，应当挑一个比社会更看重通胀、又不无限看重的行长"),
          ("\\chref{ch:zlb}讲过，国际清算银行的数据里，日本银行 2013 年 5 月到 2016 年 8 月没有政策利率", "ch66_zlb",
           "2013 年 5 月到 2016 年 8 月没有政策利率"),
          ("\\chref{ch:zlb}讲过，基础货币是流通中的现金加上金融机构在央行的存款", "ch66_zlb",
           "基础货币是流通中的现金加上金融机构在央行的存款"),
          ("\\chref{ch:zlb}讲过，第一次量化宽松买长期国债，就以银行券的发行余额为上限", "ch66_zlb", "以银行券的发行余额为上限"),
          ("\\chref{ch:alternatives}讲过，1932 年 11 月 25 日，日本银行开始直接承购新发的赤字公债", "ch30_alternatives",
           "1932 年 11 月 25 日，日本银行开始直接承购新发的赤字公债"),
          ("那一章还讲过，1947 年的《财政法》第 5 条禁止日本银行承购国债", "ch30_alternatives",
           "1947 年的《财政法》第 5 条禁止日本银行承购国债"),
          ("{除了 1937 年 8 月的一次，新发的国债都由日本银行与大藏省的存款部承购", "ch30_alternatives",
           "此后新发的国债，除了 1937 年 8 月的一次，都由日本银行与大藏省管理邮政储金等资金的存款部承购"),
          ("{补充通货，让军费等所需的国债容易发行，又压低利率", "ch30_alternatives",
           "承购除了补充通货，还让九一八事变以后军事行动所需的国债容易发行，又压低了利率"),
          ("\\chref{ch:prices}讲过，2016 年 1 月 29 日，日本银行以 5 票对 4 票决定", "ch03_prices",
           "日本银行在 2016 年 1 月 29 日以 5 票对 4 票决定"),
          ("并采用三层结构", "ch03_prices", "日本银行采用三层结构"),
          ("三层分别适用正利率、零利率与负利率，只有其中一层付负利率", "ch03_prices",
           "分别适用正利率、零利率与负利率，只有其中一层付负利率"),
          ("\\chref{ch:zlb}讲过，2014 年年中以来，欧洲有四家中央银行把政策利率降到了零以下", "ch66_zlb",
           "2014 年年中以来，欧洲有四家中央银行把政策利率降到了零以下"),
          ("\\chref{ch:naturalrate}讲过，适应性预期是按去年的通胀预期今年", "ch44_naturalrate", "即按去年的通胀预期今年"),
          ("\\chref{ch:warfinance}讲过，联邦储备体系在战时钉住国债的利率，买进多少由市场决定", "ch34_warfinance",
           "联邦储备体系在战时钉住国债的利率，买进多少由市场决定"),
          ("{日本银行 2001—2006 年的量化宽松", "ch66_zlb", "\\begin{case}{日本 · 2001—2006 · 量化宽松}"),
          ("\\chref{ch:prices}讲过，2024 年 3 月 19 日，日本银行把无担保隔夜拆借利率的目标定在 0 到 0.1\\% 左右",
           "ch03_prices", "它把无担保隔夜拆借利率（金融机构之间不用抵押、借一夜的利率）的目标定在“0 到 0.1\\% 左右”"),
          ("\\chref{ch:prices}讲过债券价格的公式", "ch03_prices",
           "P=\\sum_{t=1}^{T}\\frac{C}{(1+i)^{t}}+\\frac{F}{(1+i)^{T}}"),
          ("\\chref{ch:zlb}讲过，按国际清算银行的数据，日本银行的总资产 2021 年第一季度最高，是 GDP 的 129\\%", "ch66_zlb",
           "日本银行的总资产，2012 年第四季度是 GDP 的 31\\%，2021 年第一季度最高，是 129\\%"),
          ("\\chref{ch:prices}讲过，2026 年 9 月 30 日，10 年期国债收益率约 3.1\\%", "ch03_prices",
           "到 2026 年 9 月 30 日，10 年期收益率为 3.057\\%，30 年期为 4.098\\%"),
          ("\\chref{ch:minsky}讲过，按市值，日本银行持有的国债占全部国债的比例最高是 53.9\\%，2026 年 6 月末是 46.7\\%", "ch63_minsky",
           "最高是 2023 年 9 月末的 53.9\\%"),
          ("\\chref{ch:wicksell}讲过，中性利率是既不刺激也不抑制经济的实际利率", "ch25_wicksell",
           "它是既不刺激也不抑制经济的实际利率"),
          ("是\\chref{ch:fiscaldominance}的题目", "ch75_fiscaldominance", "\\chapter{财政主导与财政价格理论}"),
          (NEXT, "ch68_multipliers", "\\guidequestion{" + NEXT + "}")]
# the chapters this chapter names, with their files
LATER = {"ch:zlb": "ch66_zlb", "ch:japanbubble": "ch58_japanbubble", "ch:credibility": "ch49_credibility",
         "ch:alternatives": "ch30_alternatives", "ch:prices": "ch03_prices", "ch:naturalrate": "ch44_naturalrate",
         "ch:warfinance": "ch34_warfinance", "ch:minsky": "ch63_minsky", "ch:fiscaldominance": "ch75_fiscaldominance",
         "ch:wicksell": "ch25_wicksell"}
# the chapters that point here
POINTERS = ("ch01_intro", "ch03_prices", "ch30_alternatives", "ch33_islm", "ch34_warfinance", "ch58_japanbubble",
            "ch63_minsky", "ch66_zlb", "ch75_fiscaldominance")
# the persons of this chapter with their dates: their first mention (as a person) gives them
PERSONS = (("黑田东彦", "黑田东彦（Haruhiko Kuroda，1944 年生）"), ("安倍晋三", "安倍晋三（Shinzō Abe，1954—2022）"),
           ("伯南克", "伯南克（Ben Bernanke，1953— ）"), ("罗戈夫", "罗戈夫（Kenneth S. Rogoff，1953 年生）"),
           ("植田和男", "植田和男（Kazuo Ueda，1951 年生）"), ("克鲁格曼", "克鲁格曼（Paul Krugman，1953 年生）"))


def book(F, Q):
    """Life dates and what other chapters tell."""
    t = tex_text()
    for words, ch in OTHER_LIVES:
        assert words in t and words in chapter(ch), (words, ch)
    has("loc_bernanke", "b. 12-13-53"), has("loc_rogoff", "born Mar. 22, 1953")
    for here, ch, there_ in EVENTS:
        assert here in t, here
        assert there_ in chapter(ch), (ch, there_)
    named = set(re.findall(r"\\chref\{(ch:[^}]+)\}", t)) | set(re.findall(r"\\nameref\{(ch:[^}]+)\}", t))
    assert named == set(LATER), sorted(named ^ set(LATER))
    for label, ch in LATER.items():
        assert f"\\label{{{label}}}" in (ROOT / "zh" / f"{ch}.tex").read_text(encoding="utf-8"), (label, ch)
    for ch in POINTERS:
        assert re.search(r"\\(?:chref|ref|nameref)\{ch:abenomics\}", chapter(ch)), ch
    body = t[t.index("\\end{chapterguide}"):]
    for name, words in PERSONS:
        assert body.count(words) == 1, name
        first = re.search(name, body).start()
        assert first == body.index(words) + words.index(name), name          # the first mention gives the dates
    print(f"ok {len(OTHER_LIVES)} persons of other chapters, {len(EVENTS)} statements of other chapters, "
          f"{len(LATER)} other chapters named, {len(POINTERS)} chapters point here, {len(PERSONS)} persons first named "
          f"with their dates")


# the bibliography item of each document of the snapshot
ITEM_OF = {"bj1301a_67": "boj2013a", "bj1301c_67": "boj2013b", "bj1304_67": "boj2013c", "bj1410_67": "boj2014",
           "bj1601a_67": "boj2016a", "bj1601b_67": "boj2016c", "bj1609a_67": "boj2016b", "bj1807_67": "boj2018",
           "bj2103_67": "boj2021", "bj2212_67": "boj2022", "bj2307_67": "boj2023a", "bj2310_67": "boj2023b",
           "bj2403_67": "boj2024", "bj2407_67": "boj2024b", "bj2412b_67": "boj2024c", "bj2501_67": "boj2025a",
           "bj2512_67": "boj2025b", "bj2606a_67": "boj2026a", "bj2606b_67": "boj2026b", "bj2609_67": "boj2026c",
           "bj2610a_67": "boj2026d", "bj2610b_67": "boj2026e", "hw14_67": "hausman2014", "hw15_67": "hausman2015",
           "rba22_67": "rba2022", "rbacopy_67": "rba2022", "ueda_67": "bojueda", "loc_abe67": "loc67"}
DATA_ITEMS = {"bojbs_67": "bojdata67", "bojmd_67": "bojdata67", "bojfx_67": "bojdata67", "biscpi_67": "bis2026cpi"}
SHARED = {"boj2016a", "boj2016b", "boj2024"}      # items of Chapter 3's block that hold documents of this one
OWN = (set(ITEM_OF.values()) - SHARED) | set(DATA_ITEMS.values())
# the works of other chapters' blocks this chapter cites
OTHERS = {"loc28", "loc49", "loc51", "loc63", "mof2026", "ugai2006", "boj1984", "shizume2009", "bernanke2002d",
          "boj2016a", "boj2016b", "boj2024"}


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
        return f"PDF 第 {pages(src, r'PDF p. (\d+)')} 页（文件不印页码）"
    off = OFFSETS[src]
    tail = f"印刷页码 = PDF 页码 {'+' if off > 0 else '−'} {abs(off)}" if off else "印刷页码与 PDF 页码相同"
    front = pages(src, r"front matter \(PDF p\. (\d+)\)")
    lead = f"不印页码的前页 PDF 第 {front} 页，" if front else ""
    return (f"{lead}第 {pages(src, r'p\. (\d+) \(PDF p\. \d+\)')} 页（PDF 第 {pages(src, r'p. \d+ \(PDF p. (\d+)\)')} 页；"
            f"{tail}）")


@lru_cache(maxsize=None)
def block() -> tuple[str, dict[str, str], dict[str, str]]:
    """The bibliography block of Chapter 67, its items and all items of the bibliography."""
    bib = (ROOT / "references_zh.tex").read_text(encoding="utf-8")
    start = bib.index("% ---- 第 67 章")
    following = re.search(r"^% ---- 第 \d+ 章", bib[start + 1:], re.MULTILINE)
    end = start + 1 + following.start() if following else bib.index("\\end{thebibliography}")
    text = bib[start:end]
    assert bib.index("% ---- 第 66 章") < start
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
                  "row bjcr of alternatives_facts", "(row rba_copy)", "No row quotes an e-mail address",
                  "a telephone number"):
        assert words in lic, words
    assert "@" not in str(m)
    has("bjcr", "the source, the Bank of Japan, should be explicitly credited")
    has("boj_copy", "the source, the Bank of Japan, should be explicitly credited")
    has("boj_api", "Bank of Japan Time-Series Data Search")
    has("rba_copy", "Creative Commons Attribution 4.0 International License")
    pm = load_snapshot(DATA)[1]
    assert "@" not in str(pm) and "not an official BIS translation" in pm["license"]
    assert "row boj_copy of japanbubble_facts" in pm["license"] and "(row boj_api)" in pm["license"]
    text, items, allitems = block()
    assert FETCH in unescape(text)
    for n in ("abenomics\\_facts", "abenomics\\_data", "mof\\_jgb\\_curves", *(k.replace("_", "\\_") for k in REUSED)):
        assert n in text, n
    assert f"共 {len(items)} 条" in text
    assert set(items) == OWN, sorted(set(items) ^ OWN)
    for key in OWN - set(DATA_ITEMS.values()) - {"loc67"}:
        assert "正文里的中文是本书的翻译" in items[key], key
    assert "公有领域（17 U.S.C. § 105）" in items["loc67"]
    assert "CC BY 4.0" in items["rba2022"]
    assert "不是国际清算银行的官方译文" in items["bis2026cpi"]
    # every document is named by its URL and SHA-256
    for key, s in m["sources"].items():
        body = allitems[ITEM_OF[key]]
        assert unescape(s["url"]) in unescape(body), key
        assert s["sha256"] in body, key
    for doc, d in pm["documents"].items():
        body = items[DATA_ITEMS[doc]]
        assert unescape(d["url"]) in unescape(body) and d["sha256"] in body, doc
    # the pages of each work, as the snapshot's rows have them
    for src in (*OFFSETS, *UNNUMBERED):
        want = page_list(src)
        assert want in allitems[ITEM_OF[src]], (src, want)
    # the other chapters' items say what this chapter uses
    for item in OTHERS:
        assert "第 67 章另用" in allitems[item], item
    cited = {k.strip() for c in re.findall(r"\\cite\{([^}]+)\}", tex_text()) for k in c.split(",")}
    assert cited <= set(allitems), sorted(cited - set(allitems))
    own = set(items)
    others = cited - own
    assert others == OTHERS, sorted(others ^ OTHERS)
    assert own <= cited, sorted(own - cited)
    print(f"ok {len(cited)} works cited, {len(items)} in the bibliography block of Chapter 67")


MARKERS = {"本书的解读": 24, "本书的计算": 20, "本书的推导": 0, "本书的概括": 3, "本书的设定": 2, "本书的核对": 1}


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
                "大事记说", "幻灯片说", "演示文稿说", "证词说", "数据就是", "方案说", "要旨说", "调查说", "年表说",
                "指引说", "专栏说", "工作论文说", "稿子说", "辞说", "纪要说", "评估说", "检讨说", "问答说"):
        assert bad not in main_, bad
    # the book does not invent a reply for either side of a debate
    for bad in ("的一方可以说", "一方可以回应", "可以这样回应"):
        assert bad not in t, bad
    frame = re.compile(r"按[^，。；“”]{0,40}?的(?:说法|转述|解释|估计|叙述|描述|判断|概括|统计|数|记录|计算|整理|表|指数|数据库|定义|分类|综述|数据|区分|说明|模型|汇率|大事记|写法|日平均|月平均|口径|资产负债表|年表|模拟|设定|参数|预计)")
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
    assert t.count("\\begin{compare}") == 3 and t.count("\\begin{case}") == 1 and t.count("\\begin{pitfall}") == 0
    assert t.count("\\cmpsum{") == 3
    assert t.count("\\begin{deeper}[史料说明]") == 1 and t.count("\\begin{deeper}") == 1
    assert t.count("\\begin{keyeq}") == 0 and t.count("\\begin{equation}") == 0 and t.count("\\begin{align}") == 0
    assert t.count("\\begin{example}") == 2 and t.count("\\fig{") == 2 and t.count("\\begin{table}") == 0
    for label in ("fig:abe_ycc", "fig:abe_prices"):
        assert f"\\figref{{{label}}}" in t, label
    # the symbols of Appendix B: no star (the chapter has no natural rate r^{*}); no e^{...}
    assert not re.findall(r"\^\{?\*", t) and "e^{" not in t
    # the key terms are bold with their English name at first use
    for term in ("\\textbf{安倍经济学}（Abenomics）", "\\textbf{体制转变}（regime change）",
                 "\\textbf{收益率曲线控制}（yield curve control）", "\\textbf{固定利率买入操作}（fixed-rate purchase operations）",
                 "\\textbf{通胀超调承诺}（inflation-overshooting commitment）"):
        assert t.count(term) == 1, term
    print("ok " + "，".join(f"{w_} {t.count(w_)}" for w_ in MARKERS))


def main() -> None:
    df = _rows()
    F, Y, Q = facts(), years(), quotes()
    check_readings(_own())
    check_text(df)
    check_data()
    example_tiers(F)
    example_exit(F)
    for part in (guide, opening, world, qqe, negative, ycc, figure_ycc, case, exit_, debate, sources_box, legacy,
                 takeaways, selfcheck, ending, headings):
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
