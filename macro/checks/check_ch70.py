"""Chapter 70 (长期停滞、中性利率与低利率下的债务): every number and every quotation in zh/ch70_stagnation.tex.

    python3 checks/check_ch70.py

Inputs:
  stagnation_facts              quotations of the chapter's sources with their page: Lawrence H. Summers's keynote at the
                                NABE Policy Conference (24 February 2014, Business Economics 2014); Ben S. Bernanke's blog
                                posts of 31 March and 1 April 2015 and Summers's reply of 1 April 2015; the New York Fed's
                                page on the natural rate and its Terms of Use; Laubach and Williams (2001); Holston,
                                Laubach and Williams (2016, 2023); Rachel and Summers (Brookings Papers, Spring 2019) with
                                Krishnamurthy's comment, and the paper's Brookings page; Blanchard (PIIE WP 19-4, 2019);
                                Reis (BIS WP 939, 2021). data/fetch/verify_web_quotes.py checks the quotations;
                                data/fetch/stagnation70.py fetches the documents and checks each quotation of a PDF on its
                                page
  stagnation_hlw                the New York Fed's Holston-Laubach-Williams estimates: trend growth, the other
                                determinants z and r* of the United States, Canada and the euro area, 1961Q1-2026Q3
  stagnation_hlwpar             the same workbook's parameters: c and the standard errors of r*
  stagnation_us                 the Federal Reserve's H.15: the 1-year, 10-year and 10-year inflation-indexed Treasury
                                yields, monthly averages, April 1953 (the indexed yield January 2003) to November 2026
  stagnation_japan              AMECO's Japanese GDP at current prices and gross government debt, 1980-2025
  bea_nipa_annual               the BEA's US GDP at current prices (Chapter 2's snapshot)
  mof_jgb_curves                the Ministry of Finance's ten-year JGB yield (Chapter 3's snapshot)
  REUSED                        the records of Summers, Blanchard (Chapter 57) and Bernanke (Chapter 28), the European
                                Commission's legal notice (Chapter 50) and the Federal Reserve Board's website policy
                                (Chapter 51), checked by the scripts of their chapters
  zh/...                        the statements of other chapters that this chapter repeats (EVENTS, told()); the
                                chapters that point here (POINTERS)

This script

1. reads the numbers of every row of stagnation_facts from its quotation by the rules of READINGS (or every figure,
   ALL) and compares them with the value column;
2. finds every “…” of the text among the renderings of TRANSLATIONS;
3. checks each number of the text with said(): the phrase is in the text and each number is the value of a row, a
   number another chapter prints, a result of the book's examples or of its measures on the data; every Arabic number
   of the text must lie in a phrase said() read (coverage()); every chain a = b of plain arithmetic in the text's math
   holds (arithmetic());
4. checks the three examples (the decomposition of the fall of r* by eq:stagnation-rstar; the pre-tax real rate after
   disinflation, Summers's Figure 12; the debt ratio and the stable primary surplus by Chapter 50's eq:budget-dynamics),
   the measures of the text on the data (annual means of H.15, r - g with the BEA's GDP, the rollover of a debt of 100,
   Japan's yields against AMECO's growth), the data of the figures (figsrc/fig_ch70.py imports them from here), the life
   dates, what other chapters tell, the licences and the bibliography block;
5. lists the rows no "% 据:" anchor of the text names (common.anchors).

Set CH70_TEX to a scratch copy of the chapter to run the checks on it (mutation tests).
"""
from __future__ import annotations
import os
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

from common import ROOT, anchors, load_snapshot, quoted

TEX = Path(os.environ.get("CH70_TEX", ROOT / "zh" / "ch70_stagnation.tex"))   # a scratch copy for mutation tests
GUIDE = "利率为什么下降了几十年？低利率下，债务还可怕吗？"                      # Chapter 69's last words
NEXT = "为什么“谁拿到钱”会决定政策的效果？"                                    # Chapter 71's guide question
FETCH = "data/fetch/stagnation70.py"
SNAP = "stagnation_facts"
# the rows of other snapshots this chapter relies on, with the script that fetches each snapshot
REUSED = {"budget_facts": ("data/fetch/budget50.py", ("am_license",)),
          "latamdebt_facts": ("data/fetch/latamdebt51.py", ("frb_public",)),
          "labor_facts": ("data/fetch/labor57.py", ("loc_summers", "loc_blanchard")),
          "depressionus_facts": ("data/fetch/depressionus28.py", ("loc_bernanke",))}
# the data snapshots of this chapter, fetched by the same script, and the BEA's and the Ministry of Finance's snapshots
HLW, HLWPAR, US, JAPAN = "stagnation_hlw", "stagnation_hlwpar", "stagnation_us", "stagnation_japan"
BEA, BEA_FETCH = "bea_nipa_annual", "data/fetch/bea_nipa_annual.py"
JGB, JGB_FETCH = "mof_jgb_curves", "data/fetch/mof_jgb.py"
Z90 = 1.645                                         # the two-sided 90 per cent band of a normal (本书的设定)


# ---------------------------------------------------------------------------------------------------
# Loaders
@lru_cache(maxsize=None)
def _own() -> pd.DataFrame:
    df, m = load_snapshot(SNAP, dtype=str, keep_default_na=False)
    assert 70 in m["used_in"] and m["fetch"] == FETCH
    assert df["id"].is_unique
    return df


@lru_cache(maxsize=None)
def _rows() -> pd.DataFrame:
    """The rows of stagnation_facts and the rows of other snapshots that the chapter relies on."""
    parts = [_own().assign(snapshot=SNAP)]
    for name, (fetch, ids) in REUSED.items():
        df, m = load_snapshot(name, dtype=str, keep_default_na=False)
        assert 70 in m["used_in"] and m["fetch"].startswith(fetch), name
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
# The data: the New York Fed's workbook, H.15, the BEA, AMECO and the Ministry of Finance
ECONOMIES = ("us", "ca", "ea")


def _data_meta(m: dict, doc: str) -> dict:
    assert 70 in m["used_in"] and m["fetch"] == FETCH and "@" not in str(m)
    assert list(m["documents"]) == [doc]
    return m["documents"][doc]


@lru_cache(maxsize=None)
def hlw() -> pd.DataFrame:
    """The estimates by quarter 'YYYYQn': {us,ca,ea}_{g,z,rstar}; NaN for the euro area before 1972Q1."""
    df, m = load_snapshot(HLW, dtype={"quarter": str})
    d = _data_meta(m, "hlwdata_70")
    assert "final data point 2026Q3, all estimates one-sided" in d["version"] and d["retrieved"] == "2026-12-17"
    assert d["user_agent"] == "curl/8.5.0"
    assert "(row ny_tou of stagnation_facts)" in m["license"] and "(row ny_attrib)" in m["license"]
    assert list(df.columns) == ["quarter", *(f"{c}_{v}" for v in ("g", "z", "rstar") for c in ECONOMIES)]
    df = df.set_index("quarter")
    assert list(df.index) == [str(p) for p in pd.period_range("1961Q1", "2026Q3", freq="Q")]
    ea = df[[f"ea_{v}" for v in ("g", "z", "rstar")]]
    assert ea.loc[:"1971Q4"].isna().all().all() and ea.loc["1972Q1":].notna().all().all()
    assert df.drop(columns=ea.columns).notna().all().all()
    return df


@lru_cache(maxsize=None)
def hlwpar() -> pd.DataFrame:
    df, m = load_snapshot(HLWPAR, dtype=str)
    d = _data_meta(m, "hlwdata_70")
    assert d["sha256"] == load_snapshot(HLW)[1]["documents"]["hlwdata_70"]["sha256"]       # the same workbook
    assert "1.645 final standard errors" in m["notes"]
    df = df.set_index("parameter")
    assert list(df.index) == ["sample", "c", "se_rstar_sample", "se_g_sample", "se_rstar_final", "se_g_final"]
    assert list(df.loc["sample"]) == ["1961:Q1-2026:Q3", "1961:Q1-2026:Q3", "1972:Q1-2026:Q3"]
    return df


def par(name: str, c: str = "us") -> float:
    return float(hlwpar().loc[name, c])


def rstar(q: str, c: str = "us", v: str = "rstar") -> float:
    return float(hlw().loc[q, f"{c}_{v}"])


@lru_cache(maxsize=None)
def h15() -> pd.DataFrame:
    """Per cent per year by month 'YYYY-MM': gs1, gs10, tips10 (NaN before the indexed yield starts)."""
    df, m = load_snapshot(US, dtype={"month": str})
    d = _data_meta(m, "h15_70")
    assert "H15_data.xml prepared 2026-12-16T16:40:02" in d["version"] and d["retrieved"] == "2026-12-17"
    assert "(row frb_public of latamdebt_facts)" in m["license"]
    assert m["definitions"] == {"RIFLGFCY01_N.M": "1-year Treasury constant maturity",
                                "RIFLGFCY10_N.M": "10-year Treasury constant maturity",
                                "RIFLGFCY10_XII_N.M": "10-year inflation indexed Treasury constant maturity"}
    assert list(df.columns) == ["month", "gs1", "gs10", "tips10"]
    df = df.set_index("month")
    assert list(df.index) == [str(p) for p in pd.period_range("1953-04", "2026-11", freq="M")]
    assert df[["gs1", "gs10"]].notna().all().all()
    assert df.loc[:"2002-12", "tips10"].isna().all() and df.loc["2003-01":, "tips10"].notna().all()
    return df


def us(month: str, col: str = "gs10") -> float:
    return float(h15().loc[month, col])


@lru_cache(maxsize=None)
def nominal_growth() -> pd.Series:
    """The BEA's US GDP at current prices: growth over the year before, per cent."""
    df, m = load_snapshot(BEA)
    assert 70 in m["used_in"] and m["fetch"] == BEA_FETCH and "A191RC gdp" in m["series"]
    gdp = df.set_index("year")["gdp"]
    assert list(gdp.index) == list(range(1929, 2026))
    return (gdp / gdp.shift(1) - 1) * 100


@lru_cache(maxsize=None)
def annual() -> pd.DataFrame:
    """The annual means of the months of each full calendar year with the BEA's nominal growth, 1954-2025."""
    m = h15().copy()
    m["year"] = m.index.str[:4].astype(int)
    n = m.groupby("year").size()
    full = n[n == 12].index
    assert full[0] == 1954 and full[-1] == 2025 and list(full) == list(range(1954, 2026))
    a = m[m["year"].isin(full)].groupby("year")[["gs1", "gs10", "tips10"]].mean()
    a["g"] = nominal_growth().loc[1954:2025]
    assert a["tips10"].loc[:2002].isna().all() and a["tips10"].loc[2003:].notna().all()
    return a


@lru_cache(maxsize=None)
def japan() -> pd.DataFrame:
    """1987-2025: the annual mean of the month-end ten-year JGB yields (r), AMECO's nominal growth (g) and debt."""
    df, m = load_snapshot(JAPAN)
    d = _data_meta(m, "ameco_50")
    assert "its files dated 24 November 2026" in d["version"]
    assert "(row am_license of budget_facts)" in m["license"]
    assert "JPN.1.0.0.0.UVGD" in m["series"] and "JPN.1.0.319.0.UDGG" in m["series"]
    df = df.set_index("year")
    assert list(df.index) == list(range(1980, 2026)) and df["debt"].isna().tolist() == [True] + [False] * 45
    g = (df["gdp"] / df["gdp"].shift(1) - 1) * 100
    me = month_ends()
    me = me[me.index.str[:4].astype(int) <= 2025]
    yr = me.index.str[:4].astype(int)
    n = pd.Series(yr).value_counts()
    full = sorted(n[n == 12].index)
    assert full[0] == 1987 and full == list(range(1987, 2026))
    r = me[yr.isin(full)].groupby(yr[yr.isin(full)]).mean()
    return pd.DataFrame({"r": r, "g": g.loc[1987:2025], "debt": df["debt"].loc[1987:2025]})


@lru_cache(maxsize=None)
def month_ends() -> pd.Series:
    """The ten-year yield of the last business day with one, by month 'YYYY-MM' (the snapshot keeps only that day
    before 2013)."""
    df, m = load_snapshot(JGB, usecols=["date", "10Y"])
    _, mm = load_snapshot(JGB, nrows=1)
    assert 70 in mm["used_in"] and mm["fetch"] == JGB_FETCH
    assert "the last business day of each month before 2013" in mm["notes"]
    df = df.dropna()
    df["month"] = df["date"].str[:7]
    return df.groupby("month")["10Y"].last()


@lru_cache(maxsize=None)
def jgb10(date: str) -> float:
    df, _ = load_snapshot(JGB, usecols=["date", "10Y"])
    row = df[df["date"] == date]
    assert len(row) == 1, date
    return float(row["10Y"].iloc[0])


def rollover(start: int, end: int = 2025) -> pd.Series:
    """A debt ratio of 100 at the start of `start`, no primary balance, interest at the year's mean ten-year yield,
    divided each year by the year's nominal growth (Chapter 50's eq:budget-dynamics)."""
    a, b, path = annual(), 100.0, {}
    for y in range(start, end + 1):
        b = next_ratio(a.loc[y, "gs10"] / 100, a.loc[y, "g"] / 100, b)
        path[y] = b
    return pd.Series(path)


def decades() -> pd.DataFrame:
    """The means of the 1-year and ten-year yields and of nominal growth by decade, the 1950s from 1954."""
    a = annual()
    out = {d: a.loc[max(d, 1954):d + 9, ["gs1", "gs10", "g"]].mean() for d in range(1950, 2030, 10)}
    return pd.DataFrame(out).T


@lru_cache(maxsize=None)
def measures() -> dict:
    """The measures of the text on the data."""
    h, a, j = h15(), annual(), japan()
    out: dict = {}
    out["max10"] = (h["gs10"].idxmax(), float(h["gs10"].max()))
    out["min10"] = (h["gs10"].idxmin(), float(h["gs10"].min()))
    out["mintips"] = (h["tips10"].idxmin(), float(h["tips10"].min()))
    out["means"] = a.loc[1954:2018, ["gs1", "gs10", "g"]].mean().tolist()
    d = decades().loc[1950:2010]
    out["below10"] = [int(x) for x in d.index[d["gs10"] < d["g"]]]
    out["below1"] = [int(x) for x in d.index[d["gs1"] < d["g"]]]
    q = hlw()["us_rstar"]
    out["rmin"] = (q.idxmin(), float(q.min()))
    yrs = hlw().index.str[:4].astype(int)
    out["avg"] = {k: float(q[(yrs >= lo) & (yrs <= hi)].mean()) for k, (lo, hi) in
                  {"2015-2019": (2015, 2019), "2024-2026": (2024, 2026)}.items()}
    out["band"] = (rstar("2026Q3") - Z90 * par("se_rstar_final"), rstar("2026Q3") + Z90 * par("se_rstar_final"))
    early, late = j.loc[1992:2012], j.loc[2013:2025]
    out["jp_early"] = (len(early), int((early["r"] > early["g"]).sum()), early["r"].mean(), early["g"].mean())
    out["jp_late"] = (len(late), int((late["r"] < late["g"]).sum()), late["r"].mean(), late["g"].mean())
    out["jp_min"] = (int(j.loc[1990:2025, "r"].idxmin()), float(j.loc[1990:2025, "r"].min()))
    out["jp_peak"] = (int(j["debt"].idxmax()), float(j["debt"].max()))
    out["path1954"], out["path1981"] = rollover(1954), rollover(1981)
    return out


def check_data() -> None:
    m, a = measures(), annual()
    assert m["max10"][0] == "1981-09" and m["min10"][0] == "2020-07" and m["mintips"][0] == "2021-08"
    assert m["rmin"][0] == "2014Q1"
    # the law of motion holds in the workbook: r* = c g + z, each quarter, each economy
    for c in ECONOMIES:
        f = hlw()[[f"{c}_g", f"{c}_z", f"{c}_rstar"]].dropna()
        assert np.allclose(par("c", c) * f[f"{c}_g"] + f[f"{c}_z"], f[f"{c}_rstar"], atol=1e-9), c
    # Blanchard's decades: the 1-year rate below growth in every decade but the 1980s; the ten-year rate in four
    assert m["below1"] == [1950, 1960, 1970, 1990, 2000, 2010] and m["below10"] == [1950, 1960, 1970, 2010]
    assert (a["gs10"] < a["g"]).loc[2021:2025].all()
    gaps = (a["g"] - a["gs10"]).loc[2021:2025]
    assert (gaps.diff().dropna() < 0).all()                                     # 差距缩小
    print(f"ok the data: H.15 {m['max10']} {m['min10']}; r* lowest {m['rmin']}; decades with the ten-year rate below "
          f"growth {m['below10']}; Japan {m['jp_early'][:2]} {m['jp_late'][:2]}")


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


HOW = {"num": figure, "card": cardinal}
FIGURES = re.compile(r"((?<![\w)%.,])[-−])?(\d[\d,]*(?:\.\d+)?|\.\d+)")
# id -> [(phrase, how)], in order. A phrase 'context|word' is searched from the end of the previous match and read from
# `word`. The rows that neither READINGS nor ALL names read nothing.
READINGS: dict[str, list[tuple[str, str]]] = {
    'su_keynote': [('February |24', 'num'), (', |2014', 'num')],
    'su_journal': [('(|2014', 'num')],
    'su_three': [('argue |three', 'card')],
    'su_nearly5': [('nearly |five', 'card'), ('of |2009', 'num')],
    'su_clinton': [('in |1993', 'num')],
    'su_counter': [('last |20', 'num')],
    'su_six': [('least |six', 'card')],
    'su_tax40': [('in |40', 'num')],
    'su_three_resp': [('are |three', 'card')],
    'su_restate': [('by |5', 'num')],
    'su_print': [('below |3', 'num')],
    'b2_date': [('March |31', 'num'), (', |2015', 'num')],
    'b2_coined': [('his |1938', 'num')],
    'b2_zero': [('current |2', 'num'), ('minus |2', 'num')],
    'b2_minus2': [('minus |2', 'num')],
    'b2_offset': [('equal to |6', 'num')],
    'b3_date': [('April |1', 'num'), (', |2015', 'num')],
    'b3_deficit': [('nearly |6', 'num'), ('in |2006', 'num')],
    'sr_date': [('April |1', 'num'), (', |2015', 'num')],
    'sr_expected': [('of |2', 'num')],
    'sr_30': [('least |30', 'num')],
    'ny_lwdata': [('Williams (|2003', 'num')],
    'ny_wp': [('Williams. |2003', 'num')],
    'lw_date': [('November |2001', 'num')],
    'lw_four': [('past |four', 'card')],
    'h16_date': [('December |2016', 'num')],
    'h16_four': [('and |three', 'card')],
    'h16_25': [('past |25', 'num'), ('all |four', 'card')],
    'h16_se': [('of |1.1', 'num')],
    'h23_date': [('no. |1063', 'num'), ('June |2023', 'num')],
    'h23_ended': [('end of |2022', 'num')],
    'rs_bpea': [('Spring |2019', 'num')],
    'rs_300': [('least |300', 'num')],
    'rs_hlw': [('Williams (|2017', 'num'), ('about |2.3', 'num'), ('between |1990', 'num'), ('and |2017', 'num'),
               ('is about |2', 'num')],
    'rs_policies': [('nearly |4', 'num'), ('about |7', 'num')],
    'rs_unaccounted': [('of |5.5', 'num'), ('over |1', 'num')],
    'rs_gap': [('over |10', 'num')],
    'rs_70': [('about |70', 'num'), ('since |1980', 'num')],
    'bl_date': [('February |2019', 'num')],
    'bl_since1950': [('since |1950', 'num')],
    'bl_averaged': [('averaged |4.7', 'num'), ('averaged |5.6', 'num'), ('averaged |6.3', 'num')],
    'bl_decades': [('the |1980', 'num'), ('for |4', 'num'), ('out of |7', 'num')],
    'bl_dec2018': [('December |2018', 'num'), ('is |2.6', 'num'), ('rate, |4.8', 'num')],
    'bl_10y': [('around |3', 'num'), ('around |4', 'num')],
    'bl_jp10': [('is |0.1', 'num'), ('around |1.4', 'num')],
    'bl_adjusted': [('averaging |3.8', 'num'), ('since |1950', 'num')],
    'bl_sheiner': [('Sheiner (|2018', 'num'), ('close to |60', 'num'), ('and |2043', 'num')],
    'bl_bp': [('debt of |1', 'num'), ('by |2', 'num'), ('-|3', 'num')],
    'bl_reverse': [('of |1.2', 'num'), ('to |1.8', 'num')],
    'bl_lockin': [('of |1.1', 'num'), ('next |30', 'num')],
    'bl_prob': [('than |200', 'num'), ('in |five', 'card'), ('around |5', 'num'), ('-|15', 'num')],
    're_date': [('No |939', 'num'), ('May |2021', 'num')],
    're_antecedent': [('The |two', 'card'), ('Blanchard (|2019', 'num')],
    'b2_eggertsson': [('Mehrotra (|2014', 'num')],
    'bl_nonneutral': [('the |1970', 'num'), ('and |1980', 'num')],
    'bl_fig56': [('Figures |5', 'num'), ('and |6', 'num')],
    'bl_taxadj': [('Figure |5', 'num'), ('Figure |6', 'num')],
    'bl_appropriate': [('Figure |6', 'num')],
    # the records of other snapshots
    'loc_summers': [('|1954', 'num')],
    'loc_blanchard': [('(|1948', 'num')],
    'loc_bernanke': [('-|53', 'num')],
    'am_license': [('Attribution |4', 'num'), ('BY |4', 'num')],
}
# the rows that read every figure they print
ALL = ('su_10pc', 'su_5pc', 'su_2002', 'su_japan', 'su_cases', 'kr_3', 'kr_maximal', 'bl_90')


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


N_QUOTED = 66
# printed page = PDF page + offset; the other PDFs are cited by their PDF pages
OFFSETS = {"summers14_70": 64}
UNNUMBERED = ("lw01_70", "hlw16_70", "hlw23_70", "rs19_70", "blanchard19_70", "reis21_70")
WEB = ("bern15a_70", "bern15b_70", "summ15_70", "rstar_70", "nyfedtou_70", "rs19page_70")


def check_readings(df: pd.DataFrame) -> None:
    src = meta()["sources"]
    n = 0
    for r in df.itertuples():
        assert r.quote, f"{r.id}: no quotation"
        assert "@" not in r.quote + r.note, f"{r.id}: an e-mail address"
        for bad in ("We thank", "wish to thank", "would like to thank", "grateful", "Tel.", "Fax", "Acknowledg",
                    "Contact", "email", "e-mail", "Peterson", "Conflict of Interest", "Author's Note", "AEA Presidential",
                    "Massachusetts Avenue", "[email protected]"):
            assert bad not in r.quote, (r.id, bad)                       # no contact or acknowledgement line
        vals = [float(x) for x in r.value.split(";")] if r.value else []
        got = read_text(r.id, " ".join(r.quote.split()))
        n += bool(vals) and r.snapshot == SNAP
        assert [round(g, 6) for g in got] == [round(v, 6) for v in vals], f"{r.id}: read {got}, value column {vals}"
    quoted("rows with values, each read from its quotation", n, N_QUOTED)
    own = df[df["snapshot"] == SNAP]
    assert set(READINGS) <= set(df["id"]) and set(ALL) <= set(df["id"]) and not set(READINGS) & set(ALL)
    assert set(src) == set(own["file"]), sorted(set(src) ^ set(own["file"]))
    assert set(OFFSETS) | set(UNNUMBERED) | set(WEB) == set(src)
    assert all(s.get("user_agent") == "curl/8.5.0" for s in src.values())
    # printed pages against PDF pages; the web pages
    for r in own.itertuples():
        fmt = src[r.file]["format"]
        if r.file in WEB:
            assert r.juan == "web page" and fmt == "html", (r.id, r.juan)
            continue
        assert fmt == "pdf", r.id
        if r.file in UNNUMBERED:
            assert re.fullmatch(r"PDF p\. \d+", r.juan), (r.id, r.juan)
            continue
        g = re.fullmatch(r"p\. (\d+) \(PDF p\. (\d+)\)", r.juan)
        assert g and int(g.group(1)) == int(g.group(2)) + OFFSETS[r.file], (r.id, r.juan)
    # the versions
    for key, off in OFFSETS.items():
        assert f"printed page = PDF page {'+' if off > 0 else '-'} {abs(off)}" in version(key), key
    for key in UNNUMBERED:
        assert "(PDF pages)" in version(key), key
    for key, words in (("summers14_70", "Business Economics 49 (2), 2014, pp. 65-73"),
                       ("summers14_70", "NABE Policy Conference, 24 February 2014"),
                       ("bern15a_70", "31 March 2015"), ("bern15b_70", "1 April 2015"), ("summ15_70", "1 April 2015"),
                       ("lw01_70", "Finance and Economics Discussion Series 2001-56, November 2001"),
                       ("hlw16_70", "Working Paper 2016-11, December 2016"), ("hlw23_70", "no. 1063, June 2023"),
                       ("rs19_70", "Brookings Papers on Economic Activity, Spring 2019"),
                       ("blanchard19_70", "Working Paper 19-4, February 2019"),
                       ("reis21_70", "BIS Working Papers No 939, May 2021")):
        assert words in version(key), (key, words)
    print(f"ok {len(df)} rows; {len(READINGS)} read by rules, {len(ALL)} read whole")


# ---------------------------------------------------------------------------------------------------
# 2. The quotations of the text: each “…” is a rendering of words of rows
TRANSLATIONS: dict[str, tuple[str, ...]] = {
    "正常": ("b3_similar",),
    "最大": ("kr_maximal",),
    "僵尸": ("su_zombie",),
    "我们自己印的货币": ("su_print",),
}
# the words of the source each rendering renders, in the quotation
KEYWORDS: dict[str, list[str]] = {
    "b3_similar": ['"normal" interest rates'],
    "kr_maximal": ["maximal computations"],
    "su_zombie": ["zombie enterprises"],
    "su_print": ["a currency we print"],
}


def tex_text() -> str:
    return "\n".join(l for l in TEX.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("%"))


def text_quotations() -> list[str]:
    """The “…” of the text; the chapter's question is in the guide and ends the opening, and the last words are
    Chapter 71's question (whose “…” is its own)."""
    t = tex_text().rstrip()
    assert t.endswith(NEXT), "the last words are not Chapter 71's question"
    assert t.count(GUIDE) == 2 and "\\guidequestion{" + GUIDE in t and "0.6\\%。" + GUIDE in t
    return re.findall(r"“([^”]*)”", t[:-len(NEXT)])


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
# what is not a number of the story: labels, citations, cross-references, the sub- and superscripts of the math, the
# name of the Federal Reserve's release H.15
MASKS = [re.compile(r"\\(?:label|cite|chref|secref|figref|tabref|exref|eqref|ref|nameref|url|fig)\{[^}]*\}"),
         re.compile(r"_\{[^}]*\}|_\d"),
         re.compile(r"\^\{[^}]*\}|\^\d"),
         re.compile(r"\{(?:fig|tab):[^}]*\}"),
         re.compile(r"H\.15")]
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


N_CHAINS = 16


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
def surplus(r: float, g: float, b: float = 1.0) -> float:
    """The primary surplus (share of GDP) that keeps the debt ratio constant: (r - g)/(1 + g) b (Chapter 50)."""
    return (r - g) / (1 + g) * b


def next_ratio(r: float, g: float, b: float, s: float = 0.0) -> float:
    """b_{t+1} = (1 + r)/(1 + g) b_t - s_t (Chapter 50's eq:budget-dynamics)."""
    return (1 + r) / (1 + g) * b - s


def example_rstar(F) -> None:
    c, cca = par("c"), par("c", "ca")
    g0, z0, r0 = (rstar("1961Q1", v=v) for v in ("g", "z", "rstar"))
    g7, z7, r7 = (rstar("2007Q4", v=v) for v in ("g", "z", "rstar"))
    g1, z1, r1 = (rstar("2026Q3", v=v) for v in ("g", "z", "rstar"))
    said("按纽约联储的工作簿，美国的$c\\approx1.085$", c)
    said("1961 年第 1 季，$\\gamma=5.001$，$z=0.006$，$r^{*}=5.432$", 1961, 1, g0, z0, r0)
    said("2026 年第 3 季，$\\gamma=2.565$，$z=-1.688$，$r^{*}=1.094$", 2026, 3, g1, z1, r1)
    taylor = told("ch55_consensus", "泰勒规则里的 $r^{*}$ 取 2\\%")[0]
    said("（1）按式~\\eqref{eq:stagnation-rstar}，$r^{*}$降了多少？趋势增长与其他因素各贡献多少？（2）2007 年第 4 季$\\gamma=2.816$，"
         "$z=-0.433$，从那时算起呢？（3）\\chref{ch:consensus}的泰勒规则取$r^{*}=2$，比今天的估计高多少？", 1, 2, 2007, 4, g7, z7, 3,
         taylor)
    said("（1）$1.094-5.432=-4.338$", 1, r1, r0, r1 - r0)
    cg, dz = c * (g1 - g0), z1 - z0
    said("$c\\,\\Delta\\gamma=1.085\\times(2.565-5.001)\\approx-2.64$，$\\Delta z=-1.688-0.006=-1.694$（本书的计算）", c, g1, g0,
         round(c, 3) * (round(g1, 3) - round(g0, 3)), z1, z0, dz)
    assert abs(cg + dz - (r1 - r0)) < 1e-9
    say("趋势增长约占六成，其他因素约占四成（本书的计算）")
    assert 0.55 < cg / (r1 - r0) < 0.65 and 0.35 < dz / (r1 - r0) < 0.45
    cg7, dz7 = c * (g1 - g7), z1 - z7
    said("（2）$c\\,\\Delta\\gamma=1.085\\times(2.565-2.816)\\approx-0.27$，$\\Delta z=-1.688+0.433=-1.255$，合计约$-1.53$（本书的计算）",
         2, c, g1, g7, cg7, z1, z7, round(z1, 3) - round(z7, 3), r1 - r7)
    said("2007 年以后的下降主要来自$z$", 2007)
    assert abs(dz7) > 4 * abs(cg7)
    said("（3）$2-1.094=0.906$，约 0.9 个百分点（本书的计算）", 3, taylor, r1, taylor - r1, taylor - r1)
    # the self-check: Canada's c
    said("加拿大的$c\\approx1.136$；若它的$\\gamma$降 1 个百分点、$z$不变，$r^{*}$降多少？", cca, 1)
    said("\\item $1.136\\times1=1.136$，约 1.1 个百分点（本书的计算）", cca, 1, cca, cca)
    print(f"ok r* fell {r1 - r0:.3f}: c dg {cg:.3f}, dz {dz:.3f}; since 2007Q4 {r1 - r7:.3f}: {cg7:.3f}, {dz7:.3f}")


def example_tax(F) -> None:
    rate, cs = F["su_tax40"][0], F["su_cases"]
    tau = rate / 100
    has("su_formula", "Pre-Tax Real Rate = i - π", "Post-Tax Real Rate = (i) (1 - τ) - π")
    has("su_tax40", "40% tax bracket"), has("su_cases", "Case 1 (inflation = 3%)", "Case 2 (inflation = 1%)")
    said("萨默斯的一张图里，投资者的税率$\\tau$是 40\\%，税前实际利率是$i-\\pi$，税后实际利率是$i(1-\\tau)-\\pi$", rate, 1)
    pi1, i1, pi2 = cs[1], cs[4], cs[3]
    said("（1）通胀 3\\%、名义利率 5\\% 时，税前与税后的实际利率各是多少？（2）通胀降到 1\\%，要让税后实际利率仍然是零，名义利率要多高？"
         "税前实际利率呢？", 1, pi1, i1, 2, pi2)
    pre1, post1 = i1 - pi1, i1 * (1 - tau) - pi1
    i2 = pi2 / (1 - tau)                                 # the post-tax real rate stays zero
    pre2 = i2 - pi2
    said("（1）税前$5-3=2$，税后$5\\times(1-0.4)-3=0$（本书的计算）", 1, i1, pi1, pre1, i1, 1, tau, pi1, post1)
    said("（2）$0.6\\,i-1=0$，$i\\approx1.67$，税前$1.67-1=0.67$（本书的计算）", 2, 1 - tau, pi2, 0, i2, i2, pi2, pre2)
    assert [pre1, abs(post1) < 1e-12, round(i2, 2), round(pre2, 2), cs[9]] == [cs[6], True, cs[5], cs[7], 0]
    say("这正是他图里的两种情形")
    said("税后的实际利率不变，税前的降了 1.33 个百分点（本书的计算）", pre1 - pre2)
    # the self-check: 2 per cent inflation
    pi3 = 2
    x = pi3 * tau / (1 - tau)
    said("税率 40\\%、通胀 2\\% 时，税后实际利率为零要求税前实际利率是多少", rate, pi3)
    said("\\item $0.4\\times2/0.6\\approx1.33$，即 1.33\\%（本书的计算）", tau, pi3, 1 - tau, x, x)
    print(f"ok the pre-tax real rate: {pre1:g} at 3 per cent inflation, {pre2:.4f} at 1 per cent; {x:.4f} at 2 per cent")


def example_rollover(F) -> None:
    a = annual()
    r, g = a.loc[2025, "gs10"], a.loc[2025, "g"]
    said("2025 年，美国十年期国债的收益率全年平均 4.29\\%，名义 GDP 增长 5.04\\%（本书的计算）", 2025, r, g)
    said("设债务率是 GDP 的 100\\%", 100)
    up = F["bl_reverse"][1]
    said("（1）基本盈余为零时，一年以后的债务率是多少？（2）保持债务率不变的基本盈余$s^{*}$是多少？（3）利率若高出 1.8 个百分点呢？", 1, 2,
         3, up)
    told("ch50_budget", "s^{*}=\\frac{r-g}{1+g}\\,b")
    b1 = next_ratio(r / 100, g / 100, 100)
    said("（1）$100\\times1.0429/1.0504\\approx99.29$，降了约 0.7 个百分点（本书的计算）", 1, 100, 1 + r / 100, 1 + g / 100, b1,
         100 - b1)
    s = surplus(r / 100, g / 100)
    said("（2）$s^{*}=(0.0429-0.0504)/1.0504\\approx-0.0071$：每年可以有 GDP 的约 0.7\\% 的基本赤字，债务率不变（本书的计算）", 2,
         r / 100, g / 100, 1 + g / 100, s, 100 * s)
    s3 = surplus((r + up) / 100, g / 100)
    said("（3）$r=6.09\\%$时，$s^{*}=(0.0609-0.0504)/1.0504\\approx0.0100$，要有 GDP 的约 1\\% 的基本盈余（本书的计算）", 3, r + up,
         (r + up) / 100, g / 100, 1 + g / 100, s3, 100 * s3)
    said("1.8 个百分点是下一节一个估算的上限", up)
    # the self-check: growth equal to the rate
    said("若名义增长降到 4.29\\%，等于利率", r)
    said("\\item $s^{*}=0$", surplus(r / 100, r / 100))
    # the history: a debt of 100 rolled over at the ten-year rate
    m = measures()
    p54, p81 = m["path1954"], m["path1981"]
    said("设某年年初的债务率是 100，以后每年都没有基本收支，债务按当年十年期利率的全年平均计息（本书的设定）", 100)
    adj = F["bl_adjusted"]
    say("布兰查德从不同的年份起做过同样的推算，一种用不扣税的利率，一种用扣掉持有人所缴利息税以后的利率")
    has("bl_fig56", "starting at different dates"), has("bl_taxadj", "non-tax adjusted rate", "tax-adjusted interest rate")
    assert F["bl_fig56"] == [5, 6] and F["bl_taxadj"] == [5, 6] and F["bl_appropriate"] == [6]   # Figure 6: tax-adjusted
    say("他认为后一种更合适，结果也更乐观"), has("bl_appropriate", "the more appropriate one", "even more optimistic")
    said("扣税以后的利率 1950 年以来平均 3.8\\%，比这里的利率低", adj[1], adj[0])
    said("他说，这主要反映 1970 与 1980 年代税收对通胀的非中性，今天这已不那么重要", *F["bl_nonneutral"])
    has("bl_nonneutral", "non neutrality of taxation to inflation", "much less of a factor today")
    assert adj[0] < a.loc[1954:2018, "gs10"].mean() and adj[0] < F["bl_averaged"][0]
    has("bl_adjusted", "the average adjusted rate has been lower than either the 1-year or the 10-year rates")
    said("从 1954 年开始，到 2025 年债务率降到约 60（本书的计算）", 1954, 2025, None)
    assert abs(p54[2025] - 60) < 1, p54[2025]                    # “约 60”: 60.5 (the slack only for this number)
    said("从 1981 年开始，1980 年代的高利率先把它推高，2009 年升到约 143，到 2025 年才回到 101（本书的计算）", 1981, 1980,
         int(p81.idxmax()), p81.max(), 2025, p81[2025])
    assert p81.idxmax() == 2009 and (p81.loc[1981:1989].diff().dropna() > 0).sum() >= 6 and p81.min() > 99
    say("结果很看起点（本书的解读）")
    print(f"ok the rollover: 2025 b {b1:.3f}, s* {100 * s:.3f}, {100 * s3:.3f} with {up}; from 1954 {p54[2025]:.1f}, "
          f"from 1981 {p81[2025]:.1f} (highest {p81.max():.1f} in {p81.idxmax()})")


# ---------------------------------------------------------------------------------------------------
# 5. The text, section by section
def guide(F, Y, Q):
    said("\\item 概括萨默斯 2014 年的长期停滞论及其与汉森 1938 年演说的渊源", Y["su_keynote"], F["b2_coined"][0])
    said("的债务动态（布兰查德 2019）", F["bl_date"][0])


def opening(F, Y, Q):
    k = F["su_keynote"]
    has("su_keynote", "February 24, 2014", "NABE Policy Conference"), has("loc_summers", "1954-11-30")
    said("2014 年 2 月 24 日，萨默斯（Lawrence H. Summers，1954 年生）在全美商业经济协会的政策会议上作主题演讲", k[1], 2, k[0],
         F["loc_summers"][0])
    has("su_changed", "minor adjustments to stabilize about a given trend", "avoiding secular stagnation")
    assert F["su_three"] == [3]
    has("su_prop1", "adequate growth, capacity utilization, and financial stability", "increasingly difficult")
    has("su_second", "equilibrium or natural real rate of interest"), has("su_third", "current conventional wisdom")
    m = measures()
    said("按联邦储备委员会的利率统计 H.15，美国十年期国债收益率的月平均，1981 年 9 月是 15.3\\%，2020 年 7 月降到 0.6\\%", 1981, 9,
         m["max10"][1],
         2020, 7, m["min10"][1])
    said("萨默斯演讲的那个月是 2.7\\%", us("2014-02"))
    said("2026 年 11 月，它回到了 5.0\\%", 2026, 11, us("2026-11"))
    said("\\chref{ch:wicksell}讲过，维克塞尔（Knut Wicksell，1851—1926）说，有一个贷款的利率对商品价格是中性的", 1851, 1926)
    told("ch25_wicksell", "维克塞尔说，有一个贷款的利率对商品价格是中性的")
    say("今天的中央银行讲的中性利率$r^{*}$，是同一个想法的后代。")
    told("ch25_wicksell", "今天的中央银行讲的\\textbf{中性利率} $r^{*}$，是同一个想法的后代")
    say("\\chref{ch:budget}讲过，利率低于增长率时，只要税收不少于不含利息的支出，即不再有基本赤字，债务率就会靠增长降下来。")
    told("ch50_budget", "$r<g$ 时，只要不再有基本赤字，债务率就会靠增长降下来")
    de = told("ch69_eurocrisis", "德国的收益率也从 2007 年 1 月的 4.02\\% 降到了 0.59\\%")
    end = told("ch69_eurocrisis", "到 2014 年 12 月，西班牙与意大利十年期国债的收益率已降到 2\\% 以下")
    said("\\chref{ch:eurocrisis}讲过，德国十年期国债的收益率从 2007 年 1 月的 4.0\\% 降到 2014 年 12 月的 0.6\\%", *de[:3], *end[:2],
         de[3])


def world(F, Y, Q):
    n5 = F["su_nearly5"]
    assert n5[0] == 5
    say("萨默斯演讲时，衰退的谷底已经过去将近五年")
    has("su_achievement", "no small achievement of policy"), has("su_revisions", "downward revisions in its potential")
    s10, s5 = F["su_10pc"], F["su_5pc"]
    said("按他的整数，经济比 2007 年时预计的 2014 年潜在水平低 10\\%", s10[1], s10[2], s10[0])
    assert s5[0] == s10[0] and s5[1] + s5[2] == s10[0]
    said("其中 5\\% 已经算进了潜在产出的下调，另外 5\\% 仍是产出缺口", s5[1], s5[2])
    said("萨默斯说，2002—2007 年经济增长得令人满意", *F["su_2002"])
    has("su_inflation", "did not accelerate"), has("su_bubble", "convincingly labeled a bubble", "residential investment")
    has("su_wonder", "absence of a housing bubble", "strong credit standards")
    jp = F["su_japan"]
    said("萨默斯回忆，1993 年克林顿政府上任时，人们争论日本今后的潜在增长率是 3\\% 还是 4\\%", F["su_clinton"][0], jp[0], jp[1])
    said("此后日本的增长勉强只有 1\\%", jp[2])
    has("su_euro", "reliant on financial flows to the European periphery")
    say("\\chref{ch:eurocrisis}讲过那段故事。")
    h = told("ch33_islm", "1938 年 12 月 28 日，汉森（Alvin H. Hansen，1887—1975）在")
    told("ch33_islm", "美国经济学会年会上作会长演说，题为《经济进步与人口增长的下降》")
    said("\\chref{ch:islm}讲过，1938 年 12 月 28 日，汉森（Alvin H. Hansen，1887—1975）在美国经济学会年会上作会长演说，"
         "题为《经济进步与人口增长的下降》", *h)
    assert F["b2_coined"][0] == h[0]
    has("b2_coined", "was coined by Alvin Hansen", "American Economic Association presidential address")
    has("loc_bernanke", "(b. 12-13-53)")
    said("伯南克（Ben Bernanke，1953— ）2015 年说，长期停滞这个词就是汉森在那次演说里创造的", 1900 + F["loc_bernanke"][0],
         F["b2_date"][1])
    has("b2_hansen", "apparent slowdowns in population growth")
    has("b2_wrong", "failing to anticipate the postwar economic boom"), has("b2_premature", "not wrong, just premature")
    k30 = told("ch25_wicksell", "1930 年，凯恩斯说")
    told("ch25_wicksell", "未来二十年的前景在他看来是自然利率有很强的下降趋势，危险在于市场利率迟迟跟不上")
    said("\\chref{ch:wicksell}讲过另一个预言：凯恩斯（John Maynard Keynes，1883—1946）1930 年说，未来二十年自然利率有很强的下降趋势，"
         "危险在于市场利率迟迟跟不上", 1883, 1946, *k30)


def neutral(F, Y, Q):
    has("ny_models", "provide estimates of the natural rate of interest, or r-star")
    has("ny_define", "at full strength and inflation is stable")
    said("2001 年 11 月，联储理事会的 Laubach 与 Williams 发表了这个方法", F["lw_date"][0], 11)
    has("lw_date", "November 2001"), has("lw_board", "Board of Governors of the Federal Reserve System")
    has("lw_kalman", "apply the Kalman filter", "potential output, and its trend growth rate")
    has("su_lw", "no output gap"), has("lw_wicksell", "Wicksell's verbal description")
    assert F["lw_four"] == [4]
    say("过去四十年美国的自然利率变化很大，大约与趋势增长率一对一地变动")
    has("lw_onefor", "one-for-one")
    said("Holston、Laubach 与 Williams 2023 年把自然利率的运动规律写成式", F["h23_date"][1])
    has("h23_law", "trend growth rate of the natural rate of output", "zt captures other determinants")
    said("系数$c$是说，$z_t$不变时，趋势增长率每高 1 个百分点，自然利率就高$c$个百分点", 1)
    say("他们把趋势增长率记作$g_t$；本章的$g$留给后面债务动态里名义 GDP 的增长率，所以改记作$\\gamma_t$（本书的设定）")
    say("纽约联储在网页上还公开了一份电子表格，按季列出各经济的估计值与模型的参数，下面称作工作簿")
    assert "sheets 'HLW Estimates'" in load_snapshot(HLW)[1]["documents"]["hlwdata_70"]["version"] and "'Parameters'" in \
        load_snapshot(HLW)[1]["documents"]["hlwdata_70"]["version"]                      # estimates by quarter, parameters
    said("按工作簿里的参数，美国的$c$约为 1.08", par("c"))
    said("2016 年，Holston、Laubach 与 Williams 把这个方法用到美国、加拿大、欧元区与英国", F["h16_date"][0])
    assert F["h16_four"] == [3] and F["h16_25"][1] == 4
    has("h16_four", "Canada, the Euro Area, and the United Kingdom")
    said("他们发现，过去 25 年里，四个经济的趋势增长率与自然利率都大幅下降", F["h16_25"][0])
    has("h16_comove", "important role for global factors")
    said("样本平均的标准误是 1.1 个百分点", F["h16_se"][0])
    has("h16_onesided", "even greater when examining the one-sided estimates")
    said("本书用的是 2026 年 12 月下载的工作簿，最后一个数据点是 2026 年第 3 季，所有估计都是单边的", 2026, 12, 2026, 3)
    assert hlw().index[-1] == "2026Q3"
    said("这时美国的$r^{*}$是 1.1\\%，加拿大 1.8\\%，欧元区 0.2\\%", rstar("2026Q3"), rstar("2026Q3", "ca"),
         rstar("2026Q3", "ea"))
    said("美国 1961 年第 1 季是 5.4\\%。2007 年第 4 季是 2.6\\%", 1961, 1, rstar("1961Q1"), 2007, 4, rstar("2007Q4"))
    m = measures()
    said("2014 年第 1 季最低，为 0.6\\%", 2014, 1, m["rmin"][1])
    said("按工作簿，美国最后一期的标准误是 1.5 个百分点", par("se_rstar_final"))
    assert round(norm.ppf(0.95), 3) == Z90
    said("按正态分布取 90\\% 的区间，就是点估计上下各 1.645 个标准误", 90, Z90)
    said("美国的区间从 $-1.4\\%$ 到 $3.5\\%$", *m["band"])
    said("欧元区最后一期的标准误是 4.8 个百分点，比它的点估计大得多", par("se_rstar_final", "ea"))
    assert par("se_rstar_final", "ea") > 10 * rstar("2026Q3", "ea")
    has("ny_notofficial", "not official forecasts of the Federal Reserve Bank of New York")
    # the compare box
    hl = F["rs_hlw"]
    has("ny_hlw", "the United States, Canada, and the Euro Area"), has("rs_bloc", "the bloc of all industrial economies")
    has("ny_lwdata", "real GDP, inflation, and the federal funds rate")
    has("rs_methods", "direct market indicators of prospective real rates")
    has("rs_hlw", "Holston, Laubach, and Williams (2017b)")
    said("按 Rachel 与 Summers 的转述，这三位作者 2017 年估计，四个经济 1990—2017 年约降 2.3 个百分点", hl[0], hl[2], hl[3], hl[1])
    said("同期整个工业世界约降 2 个百分点；一代人里至少降了 300 个基点", hl[4], F["rs_300"][0])
    said("{样本平均的标准误约 1.1 个百分点", F["h16_se"][0])
    has("rs_uncertain", "high uncertainty surrounding the point estimates")
    say("两种估计都说中性利率降了两个百分点以上")
    assert hl[1] > 2 and F["rs_300"][0] / 100 > 2
    # the figure's caption
    said("纽约联储公开的 Holston–Laubach–Williams 估计（单边，2026 年第 3 季为止）", 2026, 3)
    said("欧元区（琥珀色虚线，1972 年起）", 1972)
    said("据纽约联储 2026 年 12 月的工作簿", 2026, 12)


def why(F, Y, Q):
    assert F["su_six"] == [6]
    said("萨默斯 2014 年说，均衡实际利率已经下降是一个合理的假说，理由至少有六个", Y["su_six"])
    has("su_six", "a reasonable hypothesis", "probably is not readily amenable to precise quantification")
    has("su_r1", "debt-financed investment"), has("su_apple", "swimming in cash")
    has("su_whatsapp", "greater market value than Sony"), has("su_seeded", "hundreds of thou")
    has("su_r2", "going back to Alvin Hansen and way before"), has("su_labor", "next two decades")
    has("su_nostand", "I take no stand")
    said("\\chref{ch:endogenous}讲过，按 Fernald 的序列，美国 2020—2025 年全要素生产率的增长平均每年 1.1\\%，仍低于 1950 年代",
         *told("ch56_endogenous", "按 Fernald 的序列，美国 2020—2025 年全要素生产率的增长平均每年 1.1\\%，仍低于 1950 年代"))
    has("su_r3", "between labor income and capital income"), has("su_r4", "the relative price")
    has("su_cheaper", "less borrowing and spending", "reducing the propensity for investment"), has("su_r5", "after-tax, rather than pre-tax")
    has("su_r6", "accumulate central bank reserves", "safe assets", "U.S. Treasuries")
    # Rachel and Summers
    assert Y["rs_bpea"] - Y["su_keynote"] == 5
    say("五年以后，萨默斯与英格兰银行的 Rachel 在《布鲁金斯经济活动论文》上把这些因素算了一遍")
    has("rs_boe", "Bank of England"), has("rs_bpea", "Spring 2019"), has("rs_prone", "highly prone to secular stagnation")
    has("rs_fiscal", "But for extraordinary fiscal policies")
    said("他们估计，工业世界的中性实际利率一代人里至少降了 300 个基点", F["rs_300"][0])
    has("rs_300", "over the last generation")
    said("按他们的模型，政府的政策又把利率推高了近 4 个百分点，所以私人部门的$r^{*}$可能降了约 7 个百分点", *F["rs_policies"])
    assert F["rs_300"][0] / 100 + F["rs_policies"][0] == F["rs_policies"][1]               # 3 + 4 = 7
    said("合计拖累 5.5 个百分点，还有 1 个多百分点没有着落", *F["rs_unaccounted"])
    said("若实际利率不变，工业世界私人储蓄率与私人投资率之间的缺口扩大了 GDP 的 10\\% 以上", F["rs_gap"][0])
    has("rs_gap", "has widened by over 10 percent of GDP")
    has("rs_japan", "the challenges that Japan has faced over the last decade")
    # the global savings glut
    said("\\chref{ch:moderation}讲过伯南克 2005 年的全球储蓄过剩", *told("ch62_moderation", "概括伯南克 2005 年的全球储蓄过剩论"))
    d = F["b3_date"]
    said("2015 年 4 月 1 日，他在布鲁金斯学会的博客上重提这个说法", d[1], 4, d[0])
    has("b3_glut", "China and other Asian emerging market economies")
    dd = F["b3_deficit"]
    said("帮着造成了 2006 年接近 GDP 的 6\\% 的贸易逆差", dd[1], dd[0])
    has("b3_slower", "weaker exports and a larger trade deficit"), has("b3_global", "takes a global perspective")
    has("b3_fundamental", "slow population growth"), has("b3_policy", "build international reserves")
    has("b3_stag", "expansionary fiscal policy could be helpful"), has("b3_glutcure", "free up international capital flows")
    has("sr_same", "best seen alternative ways of describing the same phenomenon")
    # safe assets
    k = F["kr_3"]
    say("Rachel 与 Summers 的论文刊出时，后面附有别人的评论。")
    assert "with the comments of Gauti Eggertsson and Arvind Krishnamurthy" in version("rs19_70")
    said("评论人之一 Krishnamurthy 说，过去 30 年，发达世界的实际利率降了约 3\\%", *k)
    has("kr_secondorder", "not a second-order issue"), has("kr_uncertain", "considerable uncertainty")
    said("他按“最大”的口径估算，安全利率在其他利率之外另降了 1\\% 到 2\\%", *F["kr_maximal"])
    has("rs_propensities", "rather than the safety and liquidity properties")
    said("约占无风险利率降幅中的 70 个基点，不到 1980 年以来实际中性利率降幅的四分之一", *F["rs_70"])
    has("rs_70", "less than a quarter of the overall decline")
    said("安全利率在其他利率之外另降 1\\% 到 2\\%，这是“最大”的估算", *F["kr_maximal"])
    has("rs_revisions", "radical revisions"), has("kr_invalidate", "does not invalidate the policy conclusions")
    has("rs_debtup", "ceteris paribus, levels of government debt"), has("kr_toomuch", "may no longer be viewed by investors as safe")
    # the zero lower bound
    b = F["b2_date"]
    said("伯南克 2015 年 3 月 31 日这样解释萨默斯的论点", b[1], 3, b[0])
    said("只要守住 2\\% 的通胀目标，实际利率就降不到$-2\\%$以下", *F["b2_zero"])
    said("假如均衡实际利率低于$-2\\%$，而且很可能一直如此", F["b2_minus2"][0])
    has("b2_minus2", "likely to stay there")
    has("b2_alone", "the Fed alone cannot achieve full employment")
    said("\\chref{ch:zlb}讲过，在 Eggertsson 与 Woodford 的例子里，自然利率只是一时跌到每年$-2\\%$，缺口就有约 14\\%",
         *told("ch66_zlb", "自然利率跌到每年$-2\\%$，缺口就有约 14\\%"))
    told("ch66_zlb", "此后每个季度有 0.1 的概率回到每年 4\\%")                     # 只是一时
    told("ch20_say", "萨伊均衡要靠物价或利率的调整"), told("ch20_say", "利率降到零，物价又不肯下跌，对货币的超额需求就可能持续很久")
    say("\\chref{ch:say}讲过，萨伊均衡要靠物价或利率的调整；利率降到零，物价又不肯下跌，对货币的超额需求就可能持续很久。")
    has("su_say", "lack of demand creates its own lack of supply")
    said("萨默斯说，美国的潜在产出被下调了 5\\%", F["su_restate"][0])
    has("su_restate", "largely due to reduced capital and labor inputs")
    b17 = told("ch57_labor", "布兰查德 2017 年说")
    s14 = told("ch57_labor", "他引萨默斯 2014 年的话说，这次金融危机比任何人预料的都更有力地证实了滞后效应")
    said("\\chref{ch:labor}讲过，布兰查德（Olivier Blanchard，1948 年生）2017 年引萨默斯 2014 年的话说，这次金融危机比任何人预料的"
         "都更有力地证实了滞后效应", F["loc_blanchard"][0], *b17, *s14)
    assert F["su_three_resp"] == [3]
    has("su_patience", "patience"), has("su_japanpatience", "Japan pursued for many years")
    has("su_reduce", "preferable to doing nothing, but comes with significant costs")
    has("su_zombie", "Japanese observers", "very easy to roll over loans")
    has("su_raise", "raise the level of demand at any given rate of interest")
    said("他反问，“我们自己印的货币”的长期利率低于 3\\%、建筑业失业率接近两位数，这怎么会不是增加公共投资的时候", F["su_print"][0])
    has("su_print", "how it is possible that", "is not the right moment to increase public investment")


def rg(F, Y, Q):
    said("\\chref{ch:budget}讲过式~\\eqref{eq:budget-dynamics}：$b_{t+1}=\\frac{1+r}{1+g}\\,b_t-s_t$", 1, 1)
    told("ch50_budget", "b_{t+1}=\\frac{1+r}{1+g}\\,b_t-s_t")
    told("ch50_budget", "\\textbf{基本盈余}（primary surplus）是税收减去不含利息的支出")
    say("$s$ 是基本盈余（税收减去不含利息的支出）与 GDP 之比。")
    told("ch50_budget", "可以都用名义的，也可以都用实际的"), say("两者口径要一致，本章都用名义的")
    said("就得到保持债务率不变的基本盈余$s^{*}=\\frac{r-g}{1+g}\\,b$", 1)
    told("ch50_budget", "s^{*}=\\frac{r-g}{1+g}\\,b"), say("$r<g$ 时$s^{*}$是负的")
    told("ch34_warfinance", "多马的上限说，只要收入在增长，持续的赤字也只让债务比例趋于一个有限的值")
    said("\\chref{ch:warfinance}讲过，多马（Evsey D. Domar，1914—1997）的上限说，只要收入在增长，持续的赤字也只让债务比例趋于一个"
         "有限的值", 1914, 1997)
    said("2019 年 2 月，布兰查德发表工作论文《公共债务与低利率》，它出自一次演讲", F["bl_date"][0], 2)
    has("bl_date", "Public Debt and Low Interest Rates", "February 2019"), has("bl_lecture", "in this lecture")
    has("bl_norm", "more the historical norm than the exception"), has("bl_rollover", "may well be feasible")
    has("bl_nocost", "may have no fiscal cost")
    said("他只看 1950 年以来的美国，但说结论对许多国家都成立", F["bl_since1950"][0])
    has("bl_since1950", "the conclusion holds for a large number of countries")
    said("他说，一年期国债的利率平均 4.7\\%，十年期 5.6\\%，名义 GDP 的增长平均 6.3\\%", *F["bl_averaged"])
    dec = F["bl_decades"]
    assert dec[1:] == [4, 7]
    said("除了 1980 年代，一年期利率每个十年都低于增长率；十年期利率在七个十年里有四个低于增长率", dec[0])
    say("本书用 H.15 的月度收益率取全年平均，配上 BEA 的名义 GDP，重算了一遍（本书的计算）")
    assert h15().index[0] == "1953-04"
    said("H.15 的月度数据从 1953 年 4 月开始，所以从 1954 年算起（本书的设定）", 1953, 4, 1954)
    m = measures()
    said("1954—2018 年，一年期平均 4.9\\%，十年期 5.9\\%，名义增长 6.3\\%（本书的计算）", 1954, 2018, *m["means"])
    say("起点与数据都与布兰查德不同，两个利率的平均比他的高零点几个百分点（本书的核对）")
    assert "Blanchard (2019) started in 1950 and used annual data of his own" in load_snapshot(US)[1]["notes"]
    assert all(0 < m["means"][i] - F["bl_averaged"][i] < 1 for i in (0, 1))          # 零点几个百分点, both higher
    assert round(m["means"][2], 1) == F["bl_averaged"][2]                              # growth the same 6.3
    said("十年期利率在 1950 年代到 2010 年代的七个十年里，同样有四个低于增长率", 1950, 2010)
    assert len(m["below10"]) == dec[1] and len(decades().loc[1950:2010]) == dec[2]
    yrs = annual().loc[1954:2025]
    said("按年算，\\figref{fig:stag_rg}(a) 的 1954—2025 年这 72 年里，有 44 年如此（本书的计算）", 1954, 2025, len(yrs),
         int((yrs["gs10"] < yrs["g"]).sum()))
    d18 = F["bl_dec2018"]
    has("bl_dec2018", "December 2018")
    said("他写作时，一年期国库券的利率是 2.6\\%，远低于最近的名义增长率 4.8\\%", d18[1], d18[2])
    said("十年期利率约 3\\%，同期名义增长的预测约 4\\%", *F["bl_10y"])
    said("日本的十年期利率是 0.1\\%，名义增长的预测约 1.4\\%", *F["bl_jp10"])
    has("bl_bigif", "admittedly a big if")
    has("bl_welfare", "may therefore have welfare costs", "smaller than typically assumed")
    has("bl_riskadj", "risk-adjusted rate of return on capital"), has("bl_mpk", "the average marginal product of capital")
    has("bl_aim", "not to argue for more public debt")
    # the compare box
    a = annual()
    b1 = next_ratio(a.loc[2025, "gs10"] / 100, a.loc[2025, "g"] / 100, 100)
    e = m["jp_early"]
    said("\\cmprow{没有基本收支时}{债务率逐年下降：美国 2025 年，100 降到约 99.3（本书的计算）}{债务率逐年上升：日本 1992—2012 年，"
         "国债收益率 21 年里有 19 年高于名义增长率（本书的计算）}", 2025, 100, b1, 1992, 2012, e[0], e[1])
    said("\\cmprow{保持债务率不变}{可以有基本赤字，$s^{*}<0$（本书的推导）}{要有基本盈余，$s^{*}>0$（本书的推导）}", 0, 0)
    assert surplus(0.03, 0.05) < 0 < surplus(0.05, 0.03)
    say("\\cmprow{跨期预算约束}{\\chref{ch:budget}讲过，$r\\le g$ 时级数不收敛}{今天的债务等于将来全部基本盈余的现值}")
    told("ch50_budget", "$r\\le g$ 时级数不收敛"), told("ch50_budget", "今天的债务就等于将来全部基本盈余的现值")
    above = [d for d in range(1950, 2020, 10) if d not in m["below10"]]
    said("\\cmprow{美国的例子}{1950、1960、1970 与 2010 年代的十年期利率（本书的计算）}{1980、1990 与 2000 年代的十年期利率"
         "（本书的计算）}", *m["below10"], *above)


def japan_case(F, Y, Q):
    j, m = japan(), measures()
    said("{日本 · 1990—2026 · 低利率的先行者}", 1990, 2026)
    assert month_ends().index[-1] == "2026-09"
    said("十年期国债的收益率 1990 年平均 6.92\\%，2019 年降到$-0.10\\%$，是这段时间最低的（本书的计算）", 1990, j.loc[1990, "r"],
         m["jp_min"][0], m["jp_min"][1])
    assert m["jp_min"][0] == 2019 and month_ends().loc["2026-01":].min() > j.loc[2019, "r"]
    say("这里的平均是每月最后一个营业日的收益率的年平均（本书的设定）")
    say("\\chref{ch:japanbubble}讲过泡沫破裂以后的日本；\\chref{ch:abenomics}讲过负利率与收益率曲线控制。")
    told("ch67_abenomics", "收益率曲线控制")
    e, late = m["jp_early"], m["jp_late"]
    said("按欧盟委员会 AMECO 数据库的名义 GDP，1992—2012 年的 21 年里，有 19 年国债收益率高于名义增长率（本书的计算）", 1992, 2012,
         e[0], e[1])
    said("这段时间收益率平均 2.08\\%，名义增长平均只有 0.06\\%（本书的计算）", e[2], e[3])
    said("通缩让名义增长几乎停滞，债务率从 1991 年的 61.1\\% 升到 2012 年的 197.1\\%", 1991, j.loc[1991, "debt"], 2012,
         j.loc[2012, "debt"])
    b12 = j.loc[1991, "debt"]                                    # no primary balance, interest at the ten-year yield
    for y in range(1992, 2013):
        b12 = next_ratio(j.loc[y, "r"] / 100, j.loc[y, "g"] / 100, b12)
    said("假如没有基本收支，债务按十年期利率计息，债务率到 2012 年只会升到约 93\\%（本书的计算）", 2012, b12)
    say("其余的上升要由基本赤字等别的因素解释（本书的解读）")
    assert b12 < j.loc[2012, "debt"] / 2                                       # less than half of the rise is r > g
    said("2013 年以后反了过来。2013—2025 年的 13 年里，有 12 年收益率低于名义增长率，平均是 0.38\\% 对 2.17\\%（本书的计算）", 2013,
         2013, 2025, late[0], late[1], late[2], late[3])
    said("债务率 2020 年最高，为 228.8\\%，2025 年降到 205.7\\%", *m["jp_peak"], 2025, j.loc[2025, "debt"])
    assert m["jp_peak"][0] == 2020
    c20 = F["su_counter"]
    assert c20 == [20]
    has("su_counter", "substantial counterexample", "satisfactory growth with sustainable financial conditions")
    said("萨默斯 2014 年说，工业国家难以达到过去认为令人满意、金融上又可持续的增长；过去二十年的日本，很难算作这个命题的重要反例",
         Y["su_counter"])
    it = told("ch69_eurocrisis", "\\cmprow{债务率}{GDP 的 190.6\\%\\cite{ameco50}}{GDP 的 119.3\\%\\cite{ameco50}}")
    told("ch69_eurocrisis", "{有本币的高债务国与没有本币的高债务国：日本与意大利，2011 年}")
    said("\\chref{ch:eurocrisis}讲过，2011 年日本的债务率是 GDP 的 190.6\\%，意大利是 119.3\\%，日本的利率却低得多", 2011, *it)
    last = jgb10("2026-09-30")
    said("到 2026 年 9 月 30 日，日本十年期国债的收益率回到了 3.06\\%", 2026, 9, 30, last)
    assert month_ends().loc[:"1999-12"].max() > last                               # 回到了
    said("名义增长比利率高出的那一截，2025 年还有 3.07 个百分点（本书的计算）", 2025, j.loc[2025, "g"] - j.loc[2025, "r"])
    # the figure's caption
    said("(a) 美国十年期国债收益率（蓝色实线，H.15 月度数据的全年平均）与名义 GDP 的增长率（琥珀色虚线，BEA），1954—2025 年", 1954,
         2025)
    said("(b) 日本十年期国债收益率（蓝色实线，财务省数据，每月最后一个营业日的年平均）与名义 GDP 的增长率（琥珀色虚线，AMECO），"
         "1987—2025 年", 1987, 2025)


def after(F, Y, Q):
    a = annual()
    assert a.loc[2022, "gs10"] > a.loc[2021, "gs10"] and a.loc[2022, "gs1"] > a.loc[2021, "gs1"]
    said("2022 年起，美国的利率回升了", 2022)
    said("十年期收益率的全年平均，2021 年是 1.4\\%，2023 年是 4.0\\%，2025 年是 4.3\\%（本书的计算）", 2021,
         a.loc[2021, "gs10"], 2023, a.loc[2023, "gs10"], 2025, a.loc[2025, "gs10"])
    said("名义增长 2023 年是 6.8\\%，2025 年是 5.0\\%（本书的计算）", 2023, a.loc[2023, "g"], 2025, a.loc[2025, "g"])
    said("十年期利率仍低于增长率，但差距 2025 年缩小到约 0.7 个百分点（本书的计算）", 2025,
         a.loc[2025, "g"] - a.loc[2025, "gs10"])
    m = measures()
    say("通胀保值国债（TIPS）的本金随消费物价调整，它的收益率就是实际收益率（本书的解读）")
    said("十年期 TIPS 的收益率 2021 年 8 月最低，为$-1.1\\%$，2026 年 11 月是 2.8\\%", 2021, 8, m["mintips"][1], 2026, 11,
         us("2026-11", "tips10"))
    said("纽约联储的$r^{*}$没有跟着回升，2026 年第 3 季是 1.1\\%", 2026, 3, rstar("2026Q3"))
    assert rstar("2026Q3") < rstar("2021Q4") + 0.5
    has("h23_ended", "close to their respective levels estimated directly before the pandemic",
        "we do not find evidence that the era of historically low estimated natural rates of interest has ended")
    has("h23_ended", "the era of historically low estimated natural rates")
    said("Holston、Laubach 与 Williams 2023 年说，2022 年底三个经济自然利率的估计与疫情前夕的估计相近", F["h23_date"][1],
         F["h23_ended"][0])
    av = m["avg"]
    said("按 2026 年 12 月的工作簿，美国 2024—2026 年的平均是 1.0\\%，与 2015—2019 年的 1.1\\% 相近（本书的计算）", 2026, 12, 2024,
         2026, av["2024-2026"], 2015, 2019, av["2015-2019"])
    said("布兰查德 2019 年已经提醒过另一种可能", F["bl_date"][0])
    sh = F["bl_sheiner"]
    has("bl_sheiner", "an increase in the ratio of debt to GDP of close to 60% of GDP")         # 60 points
    said("他引 Sheiner 2018 年的估计说，即使安全利率仍低于增长率，到 2043 年债务率也可能上升将近 60 个百分点", sh[0], sh[2], sh[1])
    bp = F["bl_bp"]
    said("按一个常用但同样很不确定的粗算，债务每增加 GDP 的 1\\%，安全利率上升 2 到 3 个基点", *bp)
    rv = F["bl_reverse"]
    said("这样算，安全利率会升高 1.2 到 1.8 个百分点，足以把安全利率与增长率的不等式翻过来", *rv)
    said("$60\\times2=120$，$60\\times3=180$，单位是基点（本书的核对）", sh[1], bp[1], sh[1] * bp[1], sh[1], bp[2], sh[1] * bp[2])
    assert [sh[1] * bp[1] / 100, sh[1] * bp[2] / 100] == rv


def debate(F, Y, Q):
    d = F["sr_date"]
    said("萨默斯 2015 年 4 月 1 日回应伯南克说，长期停滞的本质是储蓄长期多于投资", d[1], 4, d[0])
    has("sr_essence", "chronic excess of saving over investment"), has("sr_credible", "at least an open question")
    said("按市场上的通胀预期，整个工业世界的通胀可能十年或更久低于 2\\%", F["sr_expected"][0])
    has("sr_expected", "for a decade or more"), has("sr_negreal", "observe in practice")
    has("sr_30", "Hamilton, Harris, Hatzius, and West that he cites", "twentieth century")
    has("sr_negreal", "negative real rates")                                # the rates of sr_30 are real rates
    said("他说，伯南克引的 Hamilton、Harris、Hatzius 与 West 的论文表明，20 世纪美国的实际利率至少有 30\\% 的时间是负的", 20,
         F["sr_30"][0])
    has("b2_skeptical", "I am skeptical"), has("b2_hhhw", "I generally agree")
    said("伯南克 2015 年 3 月 31 日说，他怀疑美国面临长期停滞", F["b2_date"][1], 3, F["b2_date"][0])
    has("b2_concede", "I concede", "credit risk or uncertainty", "positive interest rates to borrow", "safe assets is negative")
    said("Eggertsson 与 Mehrotra 2014 年也有一个模型，说明信贷约束怎样导致持续为负的回报", F["b2_eggertsson"][0])
    has("b2_eggertsson", "credit constraints", "persistent negative returns")
    has("b2_headwinds", "due less to secular stagnation than to temporary", "headwinds", "in the process of dissipating")
    has("sr_agree", "I agree with Ben", "open economy aspects are very important", "in substantial part has emanated from abroad")
    has("sr_clearer", "With the benefit of hindsight, I wish I had been clearer", "a global perspective")
    has("b2_infra", "increased infrastructure spending would be a good thing")
    has("b2_debt", "not be an entirely satisfactory long-term response", "already very large by historical standards")
    has("kr_space", "more fiscal space when these convenience yields are high")
    has("kr_strengthened", "fiscal space conclusion is strengthened")
    has("rs_gap", "with constant real interest rates")
    say("伯南克还大体同意 Hamilton、Harris、Hatzius 与 West 的批评。他介绍说，他们的估计表明")
    said("他在麻省理工学院读研究生时，萨缪尔森（Paul A. Samuelson，1915—2009）教过他", 1915, 2009)
    has("b2_samuelson", "graduate school at MIT", "negative indefinitely"), has("b2_rocky", "level the Rocky Mountains")
    has("b2_questionable", "negative for an extended period"), has("b2_hhhw", "Jim Hamilton, Ethan Harris, Jan Hatzius")
    has("b2_offset", "housing bubble of the 2000's")
    said("2000 年代房地产泡沫对消费需求的推动，大部分被油价飙升与相当于美国产出 6\\% 的贸易逆差抵消了", 2000, F["b2_offset"][0])
    has("b2_international", "the international dimension")
    has("b2_abroad", "would be expected to weaken the dollar", "promote US exports")
    has("b2_everywhere", "not just in the home economy")
    has("sr_reserves", "reserve accumulation and foreign demand for safe assets")
    has("b3_optimism", "a bit more reason for optimism"), has("sr_wrong", "wrong as Alvin Hansen was")
    # the second debate
    lk = F["bl_lockin"]
    said("他说，美国政府若用通胀保值债券融资，实际上可以把未来 30 年的实际利率锁定在 1.1\\%", lk[1], lk[0])
    pr = F["bl_prob"]
    assert pr[1] == 5
    has("bl_prob", "Looking at 10year inflation-indexed bonds", "realized volatility")
    said("他按十年期通胀保值债券的波动推算，这一利率五年以后超过 200 个基点的概率是 5\\% 到 15\\%", pr[0], pr[2], pr[3])
    said("Reis 2021 年说，利率低于增长率、而资本边际产出高于增长率时，政府可以永远有赤字，但仍有一条定义明确的预算约束",
         F["re_date"][1])
    has("re_deficit", "run a deficit forever"), has("re_constraint", "well-defined budget constraint")
    has("re_gap", "m − g and m − r"), has("re_upper", "upper limit on spending", "bubble premium")
    has("re_inflation", "Inflation reduces the fiscal space, financial repression increases it")
    has("re_upper", "In a model that endogenizes"), say("他说，在他的模型里，支出越多")
    has("bl_third", "multiple equilibria", "self-fulfilling")
    said("他说，多重均衡若在债务为 GDP 的 100\\% 时存在，在 90\\% 时很可能也存在", *F["bl_90"])
    has("bl_contingent", "if it cannot be fully offset by looser monetary policy", "aggressive contingent fis")
    say("紧缩若不能由宽松的货币政策完全抵消，与其紧缩，也许不如定一条视情况而动、力度很大的财政规则，来排除坏的均衡")
    assert F["re_antecedent"][0] == 2
    said("Reis 说，布兰查德 2019 年的论文是他最直接的先驱之一", F["re_antecedent"][1])
    has("re_reexamine", "re-examines these conclusions when g < m"), has("re_lunch", "no fiscal free lunches")


def sources_box(F, Y, Q):
    said("萨默斯 2014 年的演讲，用的是《商业经济学》（Business Economics）刊出的文本", F["su_journal"][0])
    has("su_journal", "Business Economics (2014) 49, 65-73")
    said("本书直接用纽约联储 2026 年 12 月的工作簿", 2026, 12)
    said("本书引的是 2001 年 11 月联储理事会的工作论文", F["lw_date"][0], 11)
    said("纽约联储在网页上把它列为 2003 年刊出的论文的工作论文版本", F["ny_wp"][0])
    has("ny_wp", "Review of Economics and Statistics 85", "Working paper v")
    said("Reis 的论文用的是国际清算银行 2021 年 5 月的工作论文，它允许注明出处的简短摘录与翻译", F["re_date"][1], 5)
    has("re_license", "Brief excerpts may be reproduced or translated provided the source is stated")
    has("b2_imf", "IMF panel at which Larry first raised the secular stagnation argument")
    said("布兰查德引的 Sheiner 2018 年的估计", F["bl_sheiner"][0])


def legacy(F, Y, Q):
    m = measures()
    said("美国十年期国债的收益率从 2020 年 7 月的 0.6\\% 回到 2026 年 11 月的 5.0\\%", 2020, 7, m["min10"][1], 2026, 11,
         us("2026-11"))
    assert 0.5 < rstar("2026Q3") < 1.5
    said("纽约联储估计的$r^{*}$仍在 1\\% 上下，误差的 90\\% 区间是上下各约 2.4 个百分点（本书的计算）", 1, 90,
         Z90 * par("se_rstar_final"))
    a = annual()
    said("美国名义增长高出十年期利率的部分，2021 年约 9.6 个百分点，2025 年约 0.7 个百分点（本书的计算）", 2021,
         a.loc[2021, "g"] - a.loc[2021, "gs10"], 2025, a.loc[2025, "g"] - a.loc[2025, "gs10"])
    said("2021 年的差距格外大，因为疫情以后名义增长反弹，是 1984 年以来最快的（本书的计算）", 2021, 1984)
    assert a.loc[2021, "g"] == a.loc[1985:2025, "g"].max() and a.loc[1984, "g"] >= a.loc[2021, "g"]
    said("疫情期间的赤字与 2021—2023 年的通胀", 2021, 2023)


def takeaways(F, Y, Q):
    said("\\item 萨默斯 2014 年说，工业经济越来越难同时做到足够的增长、产能利用与金融稳定，这很可能与均衡实际利率的大幅下降有关",
         Y["su_keynote"])
    say("若未来像过去，债务可能没有财政成本，福利成本也可能比通常以为的小。")
    said("这个词出自汉森 1938 年的演说", F["b2_coined"][0])
    m = measures()
    said("美国的$r^{*}$从 1961 年第 1 季的 5.4\\% 降到 2026 年第 3 季的 1.1\\%；90\\% 的区间从$-1.4\\%$到$3.5\\%$", 1961, 1,
         rstar("1961Q1"), 2026, 3, rstar("2026Q3"), 90, *m["band"])
    e = m["jp_early"]
    said("日本 1992—2012 年利率虽低，却 21 年里有 19 年高于名义增长率，债务率升到 GDP 的近两倍", 1992, 2012, e[0], e[1])
    assert 1.9 < japan().loc[2012, "debt"] / 100 < 2


def ending(F, Y, Q):
    said("萨默斯 2014 年的第三个理由是收入分配", Y["su_r3"])
    has("su_r3", "between those with more wealth and those with less")


def headings(F, Y, Q):
    for s in ("当时的世界", "中性利率", "为什么下降", "利率与增长率", "利率回升以后", "争论", "今天还剩什么"):
        say(f"\\section{{{s}}}")
    for s in ("低利率是长期停滞吗", "利率低于增长率时，债务还有代价吗"):
        say(f"\\subsubsection{{{s}}}")


# ---------------------------------------------------------------------------------------------------
# 6. The figures (figsrc/fig_ch70.py imports these)
def _x(quarter: str) -> float:
    """'2014Q1' -> 2014.125: the middle of the quarter on a scale of years."""
    return int(quarter[:4]) + (int(quarter[5]) - 0.5) / 4


def rstar_panel() -> dict:
    """fig:stag_rstar (a): r* of the United States and of the euro area (from 1972Q1), quarterly."""
    h = hlw()
    return {"x": np.array([_x(q) for q in h.index]), "quarters": list(h.index), "us": h["us_rstar"].to_numpy(),
            "ea": h["ea_rstar"].to_numpy()}


def parts_panel() -> dict:
    """fig:stag_rstar (b): the US r* split into c g (trend growth) and z, quarterly."""
    h = hlw()
    return {"x": np.array([_x(q) for q in h.index]), "quarters": list(h.index),
            "trend": par("c") * h["us_g"].to_numpy(), "z": h["us_z"].to_numpy(), "rstar": h["us_rstar"].to_numpy()}


def us_rg_panel() -> dict:
    """fig:stag_rg (a): the US ten-year yield (annual mean of H.15's months) and nominal GDP growth, 1954-2025."""
    a = annual()
    return {"years": list(a.index), "r": a["gs10"].to_numpy(), "g": a["g"].to_numpy()}


def japan_rg_panel() -> dict:
    """fig:stag_rg (b): the ten-year JGB yield (annual mean of month-ends) and AMECO's nominal growth, 1987-2025."""
    j = japan()
    return {"years": list(j.index), "r": j["r"].to_numpy(), "g": j["g"].to_numpy()}


def figures_data() -> None:
    a = rstar_panel()
    assert a["quarters"][int(np.nanargmin(a["us"]))] == "2014Q1" and np.isnan(a["ea"][0])
    assert a["quarters"][int(np.argmax(~np.isnan(a["ea"])))] == "1972Q1"
    b = parts_panel()
    assert np.allclose(b["trend"] + b["z"], b["rstar"], atol=1e-9)
    k = b["quarters"].index("2007Q4")
    assert abs(b["z"][-1] - b["z"][k]) > 4 * abs(b["trend"][-1] - b["trend"][k])  # since 2007 mostly z
    c = us_rg_panel()
    assert c["years"][0] == 1954 and c["years"][-1] == 2025 and int(np.sum(c["r"] < c["g"])) == 44
    d = japan_rg_panel()
    assert d["years"][0] == 1987 and d["years"][-1] == 2025
    print("ok the data of the figures")


# ---------------------------------------------------------------------------------------------------
# 7. The book
# the life dates other chapters give (checked there against their records): words, chapter
OTHER_LIVES = [("Lawrence H. Summers，1954 年生", "ch57_labor"), ("Ben Bernanke，1953— ", "ch28_depressionus"),
               ("Alvin H. Hansen，1887—1975", "ch33_islm"), ("Knut Wicksell，1851—1926", "ch25_wicksell"),
               ("John Maynard Keynes，1883—1946", "ch02_accounts"), ("Olivier Blanchard，1948 年生", "ch57_labor"),
               ("Evsey D. Domar，1914—1997", "ch34_warfinance"), ("Paul A. Samuelson，1915—2009", "ch45_monetarism")]
# what other chapters tell: (words of this chapter, chapter where it is told, words there)
EVENTS = [(GUIDE, "ch69_eurocrisis", GUIDE),
          ("有一个贷款的利率对商品价格是中性的", "ch25_wicksell", "有一个贷款的利率对商品价格是中性的"),
          ("中性利率$r^{*}$，是同一个想法的后代", "ch25_wicksell", "中性利率} $r^{*}$，是同一个想法的后代"),
          ("只要不再有基本赤字，债务率就会靠增长降下来", "ch50_budget", "只要不再有基本赤字，债务率就会靠增长降下来"),
          ("德国十年期国债的收益率从 2007 年 1 月的 4.0\\%", "ch69_eurocrisis", "德国的收益率也从 2007 年 1 月的 4.02\\%"),
          ("在美国经济学会年会上作会长演说，题为《经济进步与人口增长的下降》", "ch33_islm",
           "美国经济学会年会上作会长演说，题为《经济进步与人口增长的下降》"),
          ("未来二十年自然利率有很强的下降趋势，危险在于市场利率迟迟跟不上", "ch25_wicksell",
           "自然利率有很强的下降趋势，危险在于市场利率迟迟跟不上"),
          ("泰勒规则取$r^{*}=2$", "ch55_consensus", "泰勒规则里的 $r^{*}$ 取 2\\%"),
          ("全要素生产率的增长平均每年 1.1\\%，仍低于 1950 年代", "ch56_endogenous", "全要素生产率的增长平均每年 1.1\\%，仍低于 1950 年代"),
          ("\\chref{ch:moderation}讲过伯南克 2005 年的全球储蓄过剩", "ch62_moderation", "概括伯南克 2005 年的全球储蓄过剩论"),
          ("自然利率只是一时跌到每年$-2\\%$，缺口就有约 14\\%", "ch66_zlb", "自然利率跌到每年$-2\\%$，缺口就有约 14\\%"),
          ("萨伊均衡要靠物价或利率的调整", "ch20_say", "萨伊均衡要靠物价或利率的调整"),
          ("这次金融危机比任何人预料的都更有力地证实了滞后效应", "ch57_labor", "这次金融危机比任何人预料的都更有力地证实了滞后效应"),
          ("$b_{t+1}=\\frac{1+r}{1+g}\\,b_t-s_t$", "ch50_budget", "\\label{eq:budget-dynamics}"),
          ("持续的赤字也只让债务比例趋于一个有限的值", "ch34_warfinance", "持续的赤字也只让债务比例趋于一个有限的值"),
          ("$r\\le g$ 时级数不收敛", "ch50_budget", "$r\\le g$ 时级数不收敛"),
          ("今天的债务等于将来全部基本盈余的现值", "ch50_budget", "今天的债务就等于将来全部基本盈余的现值"),
          ("2011 年日本的债务率是 GDP 的 190.6\\%，意大利是 119.3\\%", "ch69_eurocrisis", "{GDP 的 190.6\\%\\cite{ameco50}}"),
          ("\\chref{ch:abenomics}讲过负利率与收益率曲线控制", "ch67_abenomics", "\\label{ch:abenomics}"),
          (NEXT, "ch71_heterogeneity", "\\guidequestion{" + NEXT + "}")]
# the chapters this chapter names, with their files
LATER = {"ch:wicksell": "ch25_wicksell", "ch:budget": "ch50_budget", "ch:zlb": "ch66_zlb",
         "ch:eurocrisis": "ch69_eurocrisis", "ch:islm": "ch33_islm", "ch:consensus": "ch55_consensus",
         "ch:endogenous": "ch56_endogenous", "ch:demography": "ch79_demography", "ch:moderation": "ch62_moderation",
         "ch:say": "ch20_say", "ch:labor": "ch57_labor", "ch:warfinance": "ch34_warfinance",
         "ch:japanbubble": "ch58_japanbubble", "ch:abenomics": "ch67_abenomics", "ch:pandemic": "ch73_pandemic",
         "ch:inflation21": "ch74_inflation21", "ch:fiscaldominance": "ch75_fiscaldominance"}
# the chapters that point here
POINTERS = ("ch13_silver", "ch15_finrevolution", "ch20_say", "ch25_wicksell", "ch33_islm", "ch34_warfinance",
            "ch50_budget", "ch55_consensus", "ch56_endogenous", "ch57_labor", "ch66_zlb", "ch79_demography",
            "ch84_outlook", "parts")
# the persons of this chapter with their dates: their first mention (as a person) gives them
PERSONS = (("萨默斯", "萨默斯（Lawrence H. Summers，1954 年生）"), ("维克塞尔", "维克塞尔（Knut Wicksell，1851—1926）"),
           ("汉森", "汉森（Alvin H. Hansen，1887—1975）"), ("伯南克", "伯南克（Ben Bernanke，1953— ）"),
           ("凯恩斯", "凯恩斯（John Maynard Keynes，1883—1946）"), ("布兰查德", "布兰查德（Olivier Blanchard，1948 年生）"),
           ("多马", "多马（Evsey D. Domar，1914—1997）"), ("萨缪尔森", "萨缪尔森（Paul A. Samuelson，1915—2009）"))


def book(F, Q):
    """Life dates and what other chapters tell."""
    t = tex_text()
    for words, ch in OTHER_LIVES:
        assert words in t and words in chapter(ch), (words, ch)
    has("loc_blanchard", "Blanchard, Olivier (1948-)"), has("loc_summers", "1954-11-30"), has("loc_bernanke", "(b. 12-13-53)")
    for here, ch, there_ in EVENTS:
        assert here in t, here
        assert there_ in chapter(ch), (ch, there_)
    assert chapter("ch69_eurocrisis").rstrip().endswith(GUIDE)
    named = set(re.findall(r"\\chref\{(ch:[^}]+)\}", t)) | set(re.findall(r"\\nameref\{(ch:[^}]+)\}", t))
    assert named == set(LATER), sorted(named ^ set(LATER))
    for label, ch in LATER.items():
        assert f"\\label{{{label}}}" in (ROOT / "zh" / f"{ch}.tex").read_text(encoding="utf-8"), (label, ch)
    for ch in POINTERS:
        assert re.search(r"\\(?:chref|ref|nameref)\{ch:stagnation\}", chapter(ch)), ch
    body = t[t.index("\\end{chapterguide}"):]
    for name, words in PERSONS:
        assert body.count(words) == 1, name
        first = re.search(name, body).start()
        assert first == body.index(words) + words.index(name), name          # the first mention gives the dates
    print(f"ok {len(OTHER_LIVES)} persons of other chapters, {len(EVENTS)} statements of other chapters, "
          f"{len(LATER)} other chapters named, {len(POINTERS)} chapters point here, {len(PERSONS)} persons first named "
          f"with their dates")


# the bibliography item of each document of the snapshot
ITEM_OF = {"summers14_70": "summers2014", "bern15a_70": "bernanke2015a", "bern15b_70": "bernanke2015b",
           "summ15_70": "summers2015", "rstar_70": "nyfed2026", "nyfedtou_70": "nyfed2026", "lw01_70": "lw2001",
           "hlw16_70": "hlw2016", "hlw23_70": "hlw2023", "rs19_70": "rachel2019", "rs19page_70": "rachel2019",
           "blanchard19_70": "blanchard2019", "reis21_70": "reis2021"}
DATA_ITEMS = {"hlwdata_70": "nyfed2026data", "h15_70": "h15data", "ameco_50": "ameco50"}
OWN = set(ITEM_OF.values()) | {"nyfed2026data"}
# the works of other chapters' blocks this chapter cites
OTHERS = {"h15data", "ameco50", "mof2026", "bea2026", "loc57", "loc28"}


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
    tail = f"印刷页码 = PDF 页码 {'+' if off > 0 else '−'} {abs(off)}"
    return (f"第 {pages(src, r'p\. (\d+) \(PDF p\. \d+\)')} 页（PDF 第 {pages(src, r'p. \d+ \(PDF p. (\d+)\)')} 页；"
            f"{tail}）")


@lru_cache(maxsize=None)
def block() -> tuple[str, dict[str, str], dict[str, str]]:
    """The bibliography block of Chapter 70, its items and all items of the bibliography."""
    bib = (ROOT / "references_zh.tex").read_text(encoding="utf-8")
    start = bib.index("% ---- 第 70 章")
    following = re.search(r"^% ---- 第 \d+ 章", bib[start + 1:], re.MULTILINE)
    end = start + 1 + following.start() if following else bib.index("\\end{thebibliography}")
    text = bib[start:end]
    assert bib.index("% ---- 第 69 章") < start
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
    for words in ("(rows ny_tou, ny_attrib)", "(row re_license)", "No figure, chart or table of any source is reproduced",
                  "No row quotes an e-mail address, a telephone number"):
        assert words in lic, words
    assert "@" not in str(m)
    has("ny_tou", "grants you a non-exclusive license", "to use, copy, and distribute Content")
    has("ny_attrib", "Content from the New York Fed subject to the Terms of Use at newyorkfed.org.")
    has("am_license", "Creative Commons Attribution 4.0 International (CC BY 4.0)")
    has("frb_public", "in the public domain and may be copied and distributed without permission")
    text, items, allitems = block()
    assert FETCH in unescape(text)
    for n in ("stagnation\\_facts", "stagnation\\_hlw", "stagnation\\_hlwpar", "stagnation\\_us", "stagnation\\_japan",
              "bea\\_nipa\\_annual", "mof\\_jgb\\_curves", *(k.replace("_", "\\_") for k in REUSED)):
        assert n in text, n
    assert f"共 {len(items)} 条" in text
    assert set(items) == OWN, sorted(set(items) ^ OWN)
    for key in OWN - {"nyfed2026data"}:
        assert "正文里的中文是本书的翻译" in items[key], key
    # every document is named by its URL and SHA-256
    for key, s in m["sources"].items():
        body = allitems[ITEM_OF[key]]
        assert unescape(s["url"]) in unescape(body), key
        assert s["sha256"] in body, key
    for name in (HLW, US, JAPAN):
        for doc, d in load_snapshot(name)[1]["documents"].items():
            body = allitems[DATA_ITEMS[doc]]
            assert unescape(d["url"]) in unescape(body) and d["sha256"] in body, doc
    # the pages of each work, as the snapshot's rows have them
    for src in (*OFFSETS, *UNNUMBERED):
        want = page_list(src)
        assert want in allitems[ITEM_OF[src]], (src, want)
    # the other chapters' items say what this chapter uses
    for item in OTHERS:
        assert "第 70 章另用" in allitems[item], item
    cited = {k.strip() for c in re.findall(r"\\cite\{([^}]+)\}", tex_text()) for k in c.split(",")}
    assert cited <= set(allitems), sorted(cited - set(allitems))
    own = set(items)
    others = cited - own
    assert others == OTHERS, sorted(others ^ OTHERS)
    assert own <= cited, sorted(own - cited)
    print(f"ok {len(cited)} works cited, {len(items)} in the bibliography block of Chapter 70")


MARKERS = {"本书的解读": 21, "本书的计算": 38, "本书的推导": 3, "本书的概括": 7, "本书的设定": 5, "本书的核对": 3}
KEY_TERMS = (("长期停滞", "secular stagnation"), ("卡尔曼滤波", "Kalman filter"), ("单边估计", "one-sided estimates"),
             ("安全资产", "safe assets"), ("债务展期", "debt rollover"), ("便利收益", "convenience yield"))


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
    for bad in ("报告说", "演讲说", "演说说", "论文说", "书里说", "表说", "表注说", "网页说", "备忘录说", "新闻稿说",
                "记录说", "讲话说", "摘要说", "讲稿说", "综述说", "文档说", "工作簿说", "脚注说", "手册说", "声明说",
                "信说", "评述说", "公报说", "序言说", "法令说", "决定说", "通知说", "文章说", "统计说", "计划说",
                "数据显示", "调查显示", "正文说", "演讲里写", "条约说", "年报说", "报告提出", "法令要求", "报告用",
                "大事记说", "幻灯片说", "演示文稿说", "证词说", "数据就是", "方案说", "要旨说", "调查说", "年表说",
                "指引说", "专栏说", "工作论文说", "稿子说", "辞说", "纪要说", "评估说", "检讨说", "问答说", "勘误说",
                "图注说", "回应说", "评论说明", "表里说", "判决说", "裁决说", "记者会说", "模型显示", "博客说",
                "工作簿给", "论文估计", "图显示"):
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
    assert t.count("\\begin{compare}") == 4 and t.count("\\begin{case}") == 1 and t.count("\\begin{pitfall}") == 0
    assert t.count("\\cmpsum{") == 4
    # each compare box is followed by its "% 据:" line
    raw = TEX.read_text(encoding="utf-8")
    assert len(re.findall(r"\\end\{compare\}\n% 据: ", raw)) == 4
    assert t.count("\\begin{deeper}[史料说明]") == 1 and t.count("\\begin{deeper}") == 1
    assert t.count("\\begin{keyeq}") == 1 and t.count("\\begin{equation}") == 0 and t.count("\\begin{align}") == 0
    assert t.count("\\begin{example}") == 3 and t.count("\\fig{") == 2 and t.count("\\begin{table}") == 0
    for label in ("fig:stag_rstar", "fig:stag_rg"):
        assert f"\\figref{{{label}}}" in t, label
    for label in ("ex:stagnation-rstar", "ex:stagnation-tax", "ex:stagnation-rollover"):
        assert f"\\label{{{label}}}" in t, label
    # the case box is outside the US and the UK
    case = t[t.index("\\begin{case}"):t.index("\\end{case}")]
    assert "日本" in case[:40]
    # the symbols: the star only as r^{*} and s^{*} (Chapter 50 writes s^{*}); no e^{...}
    stars = re.findall(r"(\w)\^\{\*\}", t)
    assert set(stars) == {"r", "s"} and not re.findall(r"\^\*", t) and "e^{" not in t
    # one letter, one meaning: gamma is the trend growth, g the growth of GDP
    assert "g_t" not in t.replace("记作$g_t$", "")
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
    example_rstar(F)
    example_tax(F)
    example_rollover(F)
    for part in (guide, opening, world, neutral, why, rg, japan_case, after, debate, sources_box, legacy, takeaways,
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
