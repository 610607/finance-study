"""Chapter 68 (财政乘数与紧缩之争): every number and every quotation in zh/ch68_multipliers.tex.

    python3 checks/check_ch68.py

Inputs:
  multipliers_facts             quotations of the chapter's sources with their page: the European Commission staff's
                                programme for Greece (May 2010) and Boussard, de Castro and Salto (2012); Reinhart and
                                Rogoff (2010), their responses (April 2013) and their errata (May 2013); Herndon, Ash
                                and Pollin (2013) and Ash and Pollin's supplement; Christiano, Eichenbaum and Rebelo
                                (December 2010); DeLong and Summers (2012) with the comments of Martin Feldstein and
                                Valerie A. Ramey and the general discussion; Alesina and Ardagna (2010); Jordà and Taylor
                                (2013); Romer and Romer (2010); the Economic Report of the President 2014, chapter 3; the
                                OBR's forecast evaluation reports of 2012, 2013, 2017 and 2026; the Library of Congress's
                                record of Carmen M. Reinhart. data/fetch/verify_web_quotes.py checks the quotations;
                                data/fetch/multipliers68.py fetches the documents and checks each quotation on its page
  multipliers_hap               the country-years of Reinhart and Rogoff's postwar working spreadsheet as Herndon, Ash and
                                Pollin published them (1946-2009): this script recomputes their Table 3
  multipliers_ameco             AMECO's Greece (real GDP, the debt ratio, the unemployment rate), 2000-2025
  REUSED                        the records of Rogoff, Summers, Blanchard, Feldstein, Hall and Kahn (Chapters 49, 57, 50,
                                39 and 32) and the European Commission's legal notice (Chapter 50), checked by the scripts
                                of their chapters
  zh/...                        the statements of other chapters that this chapter repeats (EVENTS, told()); the
                                chapters that point here (POINTERS)

This script

1. reads the numbers of every row of multipliers_facts from its quotation by the rules of READINGS (or every figure,
   ALL) and compares them with the value column;
2. finds every “…” of the text among the renderings of TRANSLATIONS (the chapter quotes none);
3. checks each number of the text with said(): the phrase is in the text and each number is the value of a row, a
   number another chapter prints, a result of the book's examples or of its measures on the data; every Arabic number
   of the text must lie in a phrase said() read (coverage()); every chain a = b of plain arithmetic in the text's math
   holds (arithmetic());
4. checks the two examples (Christiano, Eichenbaum and Rebelo's multiplier at the zero bound, from their equation
   (3.8); the critical multiplier of Boussard, de Castro and Salto), the replication of Herndon, Ash and Pollin's Table
   3, the measures of the text on AMECO, the data of the figures (figsrc/fig_ch68.py imports them from here), the life
   dates, what other chapters tell, the licences and the bibliography block;
5. lists the rows no "% 据:" anchor of the text names (common.anchors).

Set CH68_TEX to a scratch copy of the chapter to run the checks on it (mutation tests).
"""
from __future__ import annotations
import os
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import brentq

from common import ROOT, anchors, load_snapshot, quoted

TEX = Path(os.environ.get("CH68_TEX", ROOT / "zh" / "ch68_multipliers.tex"))   # a scratch copy for mutation tests
GUIDE = "衰退时削减赤字，债务率会下降还是上升？"
NEXT = "没有自己货币的国家怎样应对危机？"                                      # Chapter 69's guide question
FETCH = "data/fetch/multipliers68.py"
SNAP = "multipliers_facts"
# the rows of other snapshots this chapter relies on, with the script that fetches each snapshot
REUSED = {"credibility_facts": ("data/fetch/credibility49.py", ("loc_rogoff",)),
          "labor_facts": ("data/fetch/labor57.py", ("loc_summers", "loc_blanchard")),
          "budget_facts": ("data/fetch/budget50.py", ("loc_feldstein", "loc_feldstein_d", "loc_feldstein_e",
                                                      "am_license")),
          "consumption_facts": ("data/fetch/consumption39.py", ("loc_hall",)),
          "generaltheory_facts": ("data/fetch/generaltheory32.py", ("bnf_kahn",))}
# the data snapshots of this chapter, fetched by the same script
HAP, AMECO = "multipliers_hap", "multipliers_ameco"


# ---------------------------------------------------------------------------------------------------
# Loaders
@lru_cache(maxsize=None)
def _own() -> pd.DataFrame:
    df, m = load_snapshot(SNAP, dtype=str, keep_default_na=False)
    assert 68 in m["used_in"] and m["fetch"] == FETCH
    assert df["id"].is_unique
    return df


@lru_cache(maxsize=None)
def _rows() -> pd.DataFrame:
    """The rows of multipliers_facts and the rows of other snapshots that the chapter relies on."""
    parts = [_own().assign(snapshot=SNAP)]
    for name, (fetch, ids) in REUSED.items():
        df, m = load_snapshot(name, dtype=str, keep_default_na=False)
        assert 68 in m["used_in"] and m["fetch"].startswith(fetch), name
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
# The data: Reinhart and Rogoff's country-years, AMECO's Greece and the programme's tables
SPREADSHEET = ("Australia", "Austria", "Belgium", "Canada", "Denmark")     # left out by the spreadsheet's formula
EARLY = {"Australia": 1951, "Canada": 1951, "New Zealand": 1950}            # the years before these left out
GROUPS = (0, 30, 60, 90, np.inf)                                              # R's cut: closed on the right


@lru_cache(maxsize=None)
def hap() -> pd.DataFrame:
    """The country-years with both the debt ratio and growth, and their debt group 0-3."""
    df, m = load_snapshot(HAP)
    assert 68 in m["used_in"] and m["fetch"] == FETCH
    assert list(df.columns) == ["country", "year", "debtgdp", "drgdp"]
    assert "open-source under the BSD 2-clause license" in m["license"] and "@" not in str(m)
    assert "Michael Ash, Thomas Herndon, and Robert Pollin April-May 2013" in m["license"]
    assert df["year"].min() == 1946 and df["year"].max() == 2009 and df["country"].nunique() == 20
    assert not df.duplicated(["country", "year"]).any() and df.notna().all().all()
    df = df.copy()
    df["group"] = pd.cut(df["debtgdp"], GROUPS, right=True, labels=False).astype(int)
    return df


def early(df: pd.DataFrame) -> pd.Series:
    """The early years Reinhart and Rogoff left out."""
    return pd.Series([c in EARLY and y < EARLY[c] for c, y in zip(df["country"], df["year"])], index=df.index)


@lru_cache(maxsize=None)
def replication() -> dict:
    """Herndon, Ash and Pollin's Table 3 from the data: the mean of all country-years by group (corrected), and the
    mean of country means after the spreadsheet error and the selective exclusion (three errors), with New Zealand's
    mean in the highest group transcribed as -7.9 (all four)."""
    df = hap()
    out: dict = {"n": len(df)}
    g = df.groupby("group")["drgdp"]
    out["corrected"], out["count"] = g.mean().to_numpy(), g.size().to_numpy()
    hi = df[df["group"] == 3]
    out["hi_countries"] = hi.groupby("country").size()
    out["excluded"] = hi[early(hi)].groupby("country").size()
    out["uk"] = (hi[hi["country"] == "UK"]["drgdp"].mean(), int((hi["country"] == "UK").sum()))
    kept = df[~df["country"].isin(SPREADSHEET) & ~early(df)]
    means = kept.groupby(["group", "country"])["drgdp"].mean()
    out["three"] = means.groupby(level="group").mean().to_numpy()
    out["seven"] = sorted(means.loc[3].index)
    nz = kept[(kept["country"] == "New Zealand") & (kept["group"] == 3)]
    out["nz"] = (list(nz["year"]), float(nz["drgdp"].iloc[0]))
    four = means.copy()
    four.loc[(3, "New Zealand")] = facts()["hap_transcription"][1]
    out["four"] = four.groupby(level="group").mean().to_numpy()
    return out


@lru_cache(maxsize=None)
def ameco() -> pd.DataFrame:
    df, m = load_snapshot(AMECO)
    assert 68 in m["used_in"] and m["fetch"] == FETCH
    assert list(df.columns) == ["year", "rgdp", "debt", "unemployment"]
    assert df["year"].tolist() == list(range(2000, 2026))
    assert "its files dated 24 November 2026" in m["documents"]["ameco_50"]["version"] and "@" not in str(m)
    assert "(row am_license of budget_facts)" in m["license"]
    return df.set_index("year")


@lru_cache(maxsize=None)
def programme() -> dict:
    """The programme of May 2010 (the staff's Tables 3 and 4), by year 2009-2014: growth, unemployment, the debt
    ratio and the index of real GDP (2009 = 100)."""
    F = facts()
    assert F["ec_t3head"][0] == 3 and F["ec_t4head"][0] == 4 and F["ec_t3head"][1:] == F["ec_t4head"][1:]
    ys = [int(y) for y in F["ec_t3head"][1:]]
    assert ys == list(range(2009, 2015))
    out = {"growth": dict(zip(ys, F["ec_growth"])), "unemployment": dict(zip(ys, F["ec_unemployment"])),
           "debt": dict(zip(ys, F["ec_debtpath"]))}
    idx = {2009: 100.0}
    for y in ys[1:]:
        idx[y] = idx[y - 1] * (1 + out["growth"][y] / 100)
    out["index"] = idx
    return out


@lru_cache(maxsize=None)
def measures() -> dict:
    """The measures of the text on AMECO and on the programme."""
    a, p = ameco(), programme()
    out = {"gdp_1309": 100 * (a.loc[2013, "rgdp"] / a.loc[2009, "rgdp"] - 1),
           "prog_1309": p["index"][2013] - 100,
           "debt": a["debt"].to_dict(), "unemployment": a["unemployment"].to_dict(),
           "index": (100 * a["rgdp"] / a.loc[2009, "rgdp"]).to_dict()}
    return out


def check_data() -> None:
    m, p, r = measures(), programme(), replication()
    assert -24.5 < m["gdp_1309"] < -23.5 and -3.6 < m["prog_1309"] < -3.4          # 约 24%，约 3.5%
    d = m["debt"]
    assert d[2014] > d[2013] > d[2011] > d[2010] > d[2009]                           # 2014 年还在上升
    assert max(p["debt"], key=p["debt"].get) == 2013 and p["debt"][2014] < p["debt"][2013]   # 方案：2013 年见顶
    assert max(p["unemployment"], key=p["unemployment"].get) == 2012
    assert all(p["growth"][y] > 0 for y in (2012, 2013, 2014)) and p["growth"][2011] < 0
    assert max(m["unemployment"], key=m["unemployment"].get) == 2013
    assert r["n"] == 1175 and list(r["count"]) == [426, 439, 200, 110]
    assert len(r["hi_countries"]) == 10 and r["hi_countries"].sum() == 110
    assert r["excluded"].to_dict() == {"Australia": 5, "Canada": 5, "New Zealand": 4}
    assert r["seven"] == ["Greece", "Ireland", "Italy", "Japan", "New Zealand", "UK", "US"]
    assert r["nz"][0] == [1951]
    print(f"ok the data: AMECO's Greece 2013/2009 {m['gdp_1309']:.1f}% (programme {m['prog_1309']:.1f}%); "
          f"Table 3 from {r['n']} country-years: {np.round(r['corrected'], 3)}, three errors "
          f"{np.round(r['three'], 3)}, four {np.round(r['four'], 3)}")


# ---------------------------------------------------------------------------------------------------
# The models of the examples
def cer_params() -> dict[str, float]:
    """Christiano, Eichenbaum and Rebelo's benchmark: θ, β, φ1, φ2, γ, g, σ, ρR, ρ, and κ, N as they print them."""
    v = facts()["cer_params"]
    out = dict(zip(("theta", "beta", "phi1", "phi2", "gamma", "g", "sigma", "rhoR", "rho"), v))
    out["kappa"], out["N"] = facts()["cer_kappa"]
    return out


def cer(p: float, kappa: float | None = None) -> tuple[float, float]:
    """The government-spending multiplier while the zero bound binds and Δ, from their equation (3.8): with
    c = γ(σ-1)+1 and a = (1-βp)(1-p), dY/dG = (a c - p κ)/Δ, Δ = a - p κ [1 + N/(1-N) (1-g)]."""
    q = cer_params()
    k = q["kappa"] if kappa is None else kappa
    c = q["gamma"] * (q["sigma"] - 1) + 1
    a = (1 - q["beta"] * p) * (1 - p)
    delta = a - p * k * (1 + q["N"] / (1 - q["N"]) * (1 - q["g"]))
    return (a * c - p * k) / delta, delta


def kappa_exact() -> float:
    """κ = (1-θ)(1-βθ)/θ (their definition)."""
    q = cer_params()
    return (1 - q["theta"]) * (1 - q["beta"] * q["theta"]) / q["theta"]


def p_star() -> float:
    """The p at which Δ = 0 (scipy.optimize.brentq), with κ = 0.03."""
    return brentq(lambda p: cer(p)[1], 0.75, 0.9)


@lru_cache(maxsize=None)
def table3() -> dict[str, tuple[float, float, float]]:
    """Boussard, de Castro and Salto's Table 3: country -> (semi-elasticity, debt 2011 per cent, critical multiplier)."""
    v = facts()["ecp_table3"]
    assert v[:3] == [3, 2011, 2011]
    names = re.findall(r"\b([A-Z]{2}) \d", quotes()["ecp_table3"])
    rows = [tuple(v[3 + 3 * i:6 + 3 * i]) for i in range(len(names))]
    assert len(names) == 27 and 3 + 3 * len(names) == len(v)
    return dict(zip(names, rows))


def critical(b: float, eps: float) -> float:
    """The critical multiplier 1/(b + ε) (their equation (12)), b the debt ratio as a fraction."""
    return 1 / (b + eps)


def debt_change(m: float, b: float, eps: float) -> float:
    """The change of the debt ratio, points, in the year of a consolidation of 1 per cent of GDP: -(1-εm) + b m."""
    return -(1 - eps * m) + b * m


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
    """'1/3'."""
    n, d = s.split("/")
    return float(n) / float(d)


HOW = {"num": figure, "card": cardinal, "ratio": ratio}
FIGURES = re.compile(r"((?<![\w)%.,])[-−])?(\d[\d,]*(?:\.\d+)?|\.\d+)")
# id -> [(phrase, how)], in order. A phrase 'context|word' is searched from the end of the previous match and read from
# `word`. The rows that neither READINGS nor ALL names read nothing.
READINGS: dict[str, list[tuple[str, str]]] = {
    'ec_agreement': [('|2', 'num'), ('May |2010', 'num'), ('a |three', 'card')],
    'ec_110': [('EUR |110', 'num'), ('EUR |80', 'num')],
    'ec_imf': [('On |9', 'num'), ('EUR |30', 'num')],
    'ec_deficit': [('almost |14', 'num'), ('in |2009', 'num'), ('below |3', 'num'), ('in |2014', 'num')],
    'ec_decline': [('in |2014', 'num')],
    'ec_18': [('- |18', 'num'), ('the |11', 'num')],
    'rr_main': [('roughly |90', 'num'), ('about |one', 'card')],
    'rr_20': [('for |20', 'num'), ('period |1946', 'num'), ('-|2009', 'num')],
    'rr_groups': [('below |30', 'num'), ('was |30', 'num'), ('to |60', 'num'), ('|60', 'num'), ('to |90', 'num')],
    'rr_obs': [('the |1,186', 'num'), ('including |96', 'num'), ('above |90', 'num')],
    'rr_note': [('are: |443', 'num'), ('; |442', 'num'), ('; |199', 'num'), ('and |96', 'num'),
                ('There are |1,180', 'num')],
    'rr_threshold': [('of |90', 'num')],
    'rr_mean4': [('over |90', 'num'), ('roughly |1', 'num'), ('almost |4', 'num')],
    'hap_main': [('over |90', 'num'), ('actually |2.2', 'num'), ('not |−0.1', 'num')],
    'hap_five': [('excludes |five', 'card')],
    'hap_exclusion': [('Australia (|1946', 'num'), ('- |1950', 'num'), ('Zealand (|1946', 'num'), ('-|1949', 'num'),
                      ('Canada (|1946', 'num'), ('-|1950', 'num')],
    'hap_nz1951': [('only |one', 'card'), (', |1951', 'num'), ('of |−7.6', 'num')],
    'hap_19': [('a |one', 'card'), ('above |90', 'num')],
    'hap_uk19': [('averaged |2.4', 'num'), ('the |19', 'num')],
    'hap_seven': [('only |seven', 'card')],
    'hap_110': [('reports |96', 'num'), ('finds |110', 'num'), ('above-|90', 'num')],
    'hap_14': [('excluded: |5', 'num'), ('; |5', 'num'), ('and |4', 'num')],
    'hap_gap': [('is |1.0', 'num'), ('i.e., |3.2', 'num'), ('less |2.2', 'num')],
    'hap_transcription': [('from |−7.6', 'num'), ('to |−7.9', 'num')],
    'hap_t3three': [('weights |4.1', 'num'), (' |2.9', 'num'), (' |3.4', 'num'), (' |0.0', 'num')],
    'hap_t3all': [('error |4.1', 'num'), (' |2.9', 'num'), (' |3.4', 'num'), (' |−0.1', 'num')],
    'ap_date': [('April |29', 'num'), (', |2013', 'num')],
    'ap_16': [('report |1.6', 'num'), ('to |1.9', 'num'), ('to |2.5', 'num')],
    'ap_robust': [('over |90', 'num'), ('between |2.2', 'num'), ('and |2.3', 'num')],
    'rrp_date': [('April |26', 'num'), (', |2013', 'num')],
    'rrp_intentdate': [('April |30', 'num'), (', |2013', 'num')],
    'rrp_same': [('to |1800', 'num'), ('the |2010', 'num')],
    'rrp_vincent': [('in |2012', 'num')],
    'rre_date': [('May |5', 'num'), (', |2013', 'num')],
    'rre_shift': [('by |0.3', 'num')],
    'rre_nz': [('includes |1948', 'num'), (', |1949', 'num')],
    'rre_nzseries': [('of the |two', 'card')],
    'rre_literature': [('May |2010', 'num')],
    'rre_peace': [('for |1955', 'num'), ('-|2012', 'num')],
    'erp_signed': [('February |17', 'num'), (', |2009', 'num'), ('Act of |2009', 'num')],
    'erp_787': [('$|787', 'num'), ('$|832', 'num'), ('through |2019', 'num')],
    'erp_table33': [('into |five', 'card')],
    'erp_define': [('$|1', 'num'), ('$|1', 'num')],
    'erp_25': [('by |2', 'num'), ('to |2.5', 'num'), ('of |2009', 'num'), ('of |2011', 'num')],
    'erp_16m': [('of |1.6', 'num'), ('for |four', 'card'), ('of |2012', 'num')],
    'erp_6q': [('of |1', 'num'), ('after |6', 'num')],
    'aa_sample': [('from |1970', 'num'), ('to |2007', 'num')],
    'aa_definition': [('least |1.5', 'num')],
    'aa_107': [('|1', 'num'), ('selects |107', 'num')],
    'aa_75': [('the |2', 'num'), ('the |75', 'num')],
    'aa_26': [('selects |26', 'num')],
    'aa_blanchard': [('Blanchard |1990', 'num'), (', |111', 'num')],
    'jt_data': [('the |two', 'card')],
    'jt_threeyears': [('the |three', 'card'), ('from |2010', 'num'), ('to |2013', 'num')],
    'jt_30': [('By |2013', 'num'), ('about |3.0', 'num'), ('in |2007', 'num'), ('June |2010', 'num'),
              ('was |5.2', 'num')],
    'rom_3': [('of |1', 'num'), ('next |three', 'card'), ('nearly |three', 'card')],
    'cer_version': [('December |2010', 'num')],
    'cer_abstract': [('than |one', 'card')],
    'cer_105': [('is |1.05', 'num')],
    'cer_params': [('θ = |0.85', 'num'), ('β = |0.99', 'num'), ('φ1 = |1.5', 'num'), ('φ2 = |0', 'num'),
                   ('γ = |0.29', 'num'), ('g = |0.2', 'num'), ('σ = |2', 'num'), ('ρR = |0', 'num'),
                   ('ρ = |0.8', 'num')],
    'cer_kappa': [('that = |0.03', 'num'), ('N = |1/3', 'ratio')],
    'cer_p': [('p = |0.8', 'num')],
    'cer_37': [('is |3.7', 'num'), ('roughly |three', 'card')],
    'cer_twovalues': [('by |two', 'card')],
    'cer_eq38': [('(|3.7', 'num'), ('(|3.8', 'num')],
    'cer_range': [('for |0.75', 'num'), ('p |0.82', 'num')],
    'cer_15': [('to |1.5', 'num')],
    'cer_delay2': [('takes |two', 'card')],
    'cer_144': [('is |1.44', 'num')],
    'cer_046': [('only |0.46', 'num')],
    'cer_taylor': [('than |one', 'card')],
    'cer_12q': [('for |12', 'num'), ('roughly |1.6', 'num'), ('about |2.3', 'num')],
    'ecp_gros': [('Gros (|2011', 'num')],
    'ecp_eq12': [('(|12', 'num'), ('Table |3', 'num'), ('the |2011', 'num')],
    'ecp_abstract': [('is |two', 'card'), ('-|three', 'card')],
    'ds_normal': [('even |1', 'num'), ('than |1', 'num')],
    'ds_example': [('is |1.5', 'num'), ('is |1', 'num'), ('$|1', 'num'), ('$|0.33', 'num')],
    'ds_shadow': [('$|1', 'num'), ('$|0.01', 'num')],
    'ds_150': [('incremental $|1', 'num'), ('$|1.50', 'num'), ('$|0.50', 'num'), ('$|0.005', 'num')],
    'ds_015': [('$|1.50', 'num'), ('$|0.015', 'num'), ('$|0.005', 'num')],
    'ds_10pct': [('of |1.5', 'num'), ('of |0.10', 'num'), ('is |10', 'num')],
    'ds_175': [('of |17.5', 'num')],
    'ds_t1head': [('Table |1', 'num')],
    'ds_t2head': [('Table |2', 'num'), ('μ=|0', 'num'), ('= |0.5', 'num'), ('= |1.0', 'num'), ('= |1.5', 'num'),
                  ('= |2.5', 'num')],
    'ds_survey': [('Ramey (|2011', 'num'), ('into |four', 'card')],
    'ds_ramey': [('probably |0.8', 'num'), ('to |1.5', 'num')],
    'ds_reasonable': [('is |0.5', 'num'), ('or |2.0', 'num')],
    'ds_local': [('Steinsson (|2011', 'num')],
    'ds_coalescing': [('of |1.5', 'num')],
    'ds_ag': [('around |0.5', 'num'), ('around |2.5', 'num')],
    'fe_four': [('ignores |four', 'card')],
    'fe_nipa': [('$|850', 'num')],
    'ra_sample': [('from |1939', 'num'), ('to |2008', 'num')],
    'ra_peak': [('around |6', 'num'), ('by |16', 'num')],
    'ra_05': [('about |0.5', 'num')],
    'ra_1933': [('January |1933', 'num'), ('March |1951', 'num')],
    'ra_7': [('of |1', 'num'), ('above |7', 'num')],
    'ra_0581': [('below |7', 'num'), ('is |0.581', 'num'), ('of |0.119', 'num')],
    'ra_increment': [('be |-0.012', 'num'), ('of |0.535', 'num')],
    'ra_greece': [('reaches |25', 'num')],
    'ra_bonds': [('for |two', 'card'), ('from |2000', 'num'), ('through |2007', 'num')],
    'ra_decay': [('of |10', 'num'), ('collected |6', 'num')],
    'gd_decay': [('after |15', 'num')],
    'o12_created': [('in |2010', 'num')],
    'o12_tightening': [('from |2.8', 'num'), ('to |3.7', 'num')],
    'o12_june': [('June |2010', 'num'), ('of |1', 'num'), ('between |1', 'num'), ('and |0.3', 'num')],
    'o12_outturn': [('at |1.8', 'num'), ('at |0.5', 'num')],
    'o12_13': [('be |1.3', 'num')],
    'o12_imf05': [('its |2012', 'num'), ('about |0.5', 'num')],
    'o12_weo': [('October |2012', 'num'), ('around |0.5', 'num')],
    'o12_inflation': [('in |2011', 'num')],
    'o13_bl': [('April |2010', 'num'), ('average |1', 'num'), ('of |0.9', 'num'), ('to |1.7', 'num'),
               ('of |0.5', 'num')],
    'o17_13': [('(|1.3', 'num'), ('the |1.4', 'num')],
    'o26_loosening': [('Budget |2024', 'num'), ('£|35', 'num'), ('(|1.2', 'num')],
    'o26_unlikely': [('for |2025', 'num'), ('Budget |2024', 'num')],
}
# the rows that read every figure they print
ALL = ('ec_t3head', 'ec_t4head', 'ec_growth', 'ec_unemployment', 'ec_debtpath', 'hap_t3corr', 'ap_t4', 'rre_table1',
       'rre_coding', 'rre_nzhs', 'rre_maddison', 'erp_table35', 'ecp_table3', 'ds_table1', 'ds_table2', 'o26_table')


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


N_QUOTED = 131
# printed page = PDF page + offset; the other PDFs print no page number (or not the PDF's)
OFFSETS = {"cer_68": -1, "rr10_68": 571, "ds12_68": 232, "hap13_68": -1, "haptech_68": -1, "rrerr_68": 0,
           "ecp460_68": -2, "aa10_68": 33, "jt13_68": -2, "romer10_68": 762, "erp14_68": 90}
UNNUMBERED = ("ec10_68", "obr12_68", "obr13_68", "obr17_68", "obr26_68")
WEB = ("rrpage_68",)
RECORD = ("loc_reinhart68",)


def check_readings(df: pd.DataFrame) -> None:
    src = meta()["sources"]
    n = 0
    for r in df.itertuples():
        assert r.file in src, (r.id, r.file)
        assert r.quote, f"{r.id}: no quotation"
        assert "@" not in r.quote + r.note, f"{r.id}: an e-mail address"
        for bad in ("We thank", "wish to thank", "would like to thank", "This content downloaded", "Tel", "graciously",
                    "slanderous", "Acknowledg"):
            assert bad not in r.quote, (r.id, bad)                       # no contact or acknowledgement line
        vals = [float(x) for x in r.value.split(";")] if r.value else []
        got = read_text(r.id, " ".join(r.quote.split()))
        n += bool(vals)
        assert [round(g, 6) for g in got] == [round(v, 6) for v in vals], f"{r.id}: read {got}, value column {vals}"
    quoted("rows with values, each read from its quotation", n, N_QUOTED)
    assert set(READINGS) <= set(df["id"]) and set(ALL) <= set(df["id"]) and not set(READINGS) & set(ALL)
    assert set(src) == set(df["file"]), sorted(set(src) ^ set(df["file"]))
    # only Christiano, Eichenbaum and Rebelo's PDF maps characters of the private use area
    assert [k for k, s in src.items() if "charmap" in s] == ["cer_68"]
    cm = src["cer_68"]["charmap"]
    assert cm["\uf00c"] == "β" and cm["\uf012"] == "θ" and cm["\uf014"] == "" and cm["\uf0a4"] == "ff"
    assert "U+F014 stands for κ in one font and for ≤ in another" in meta()["notes"]
    assert set(OFFSETS) | set(UNNUMBERED) | set(WEB) | set(RECORD) == set(src)
    assert all(s.get("user_agent") == "curl/8.5.0" for s in src.values())
    # printed pages against PDF pages; the web page and the record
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
        if g is None:                                    # the first pages of the working papers print no number
            g = re.fullmatch(r"front matter \(PDF p\. (\d+)\)", r.juan)
            assert g and int(g.group(1)) + OFFSETS[r.file] < 1, (r.id, r.juan)
            continue
        assert int(g.group(1)) == int(g.group(2)) + OFFSETS[r.file], (r.id, r.juan)
    # the versions
    for key, off in OFFSETS.items():
        want = "(printed page = PDF page)" if off == 0 else f"printed page = PDF page {'+' if off > 0 else '-'} {abs(off)}"
        assert want in version(key), key
    for key in UNNUMBERED:
        assert "(PDF pages)" in version(key), key
    assert "December 2010" in version("cer_68") and "May 2010, pp. 573-578" in version("rr10_68")
    assert "Spring 2012, pp. 233-297" in version("ds12_68") and "15 April 2013" in version("hap13_68")
    assert "29 April 2013" in version("haptech_68") and "5 May 2013" in version("rrerr_68")
    assert "26 April 2013" in version("rrpage_68") and "30 April 2013" in version("rrpage_68")
    assert "May 2010" in version("ec10_68") and "July 2012" in version("ecp460_68")
    assert "Tax Policy and the Economy 24 (2010), pp. 35-68" in version("aa10_68")
    assert "September 2013" in version("jt13_68") and "June 2010, pp. 763-801" in version("romer10_68")
    assert "Economic Report of the President 2014, chapter 3" in version("erp14_68")
    for key, month in (("obr12_68", "October 2012"), ("obr13_68", "October 2013"), ("obr17_68", "October 2017"),
                       ("obr26_68", "June 2026")):
        assert month in version(key) and "Open Government Licence" in version(key), key
    print(f"ok {len(df)} rows; {len(READINGS)} read by rules, {len(ALL)} read whole")


# ---------------------------------------------------------------------------------------------------
# 2. The quotations of the text: each “…” is a rendering of words of rows
TRANSLATIONS: dict[str, tuple[str, ...]] = {}
# the words of the source each rendering renders, in the quotation
KEYWORDS: dict[str, list[str]] = {}


def tex_text() -> str:
    return "\n".join(l for l in TEX.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("%"))


def text_quotations() -> list[str]:
    """The “…” of the text; the chapter's question is in the guide and ends the opening, and the last words are
    Chapter 69's question."""
    t = tex_text().rstrip()
    assert t.endswith(NEXT), "the last words are not Chapter 69's question"
    assert t.count(GUIDE) == 2 and "\\guidequestion{" + GUIDE in t and "削减赤字为什么没有让债务率降下来？" + GUIDE in t
    return re.findall(r"“([^”]*)”", t)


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
    assert set(KEYWORDS) == {r for rs in TRANSLATIONS.values() for r in rs}
    print(f"ok {len(used)} quotations of the text (the chapter renders its sources in its own words)")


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
    assert n >= 12, n
    print(f"ok {n} chains of plain arithmetic in the math")


def F_() -> dict[str, list[float]]:
    return facts()


# ---------------------------------------------------------------------------------------------------
# 4. The examples
def example_zlb(F) -> None:
    q = cer_params()
    assert F["cer_kappa"][1] == 1 / 3 and q["phi2"] == 0 and q["rhoR"] == 0 and q["rho"] == F["cer_p"][0]
    p8, p75 = F["cer_p"][0], F["cer_range"][0]
    c = q["gamma"] * (q["sigma"] - 1) + 1
    a8, a75 = (1 - q["beta"] * p8) * (1 - p8), (1 - q["beta"] * p75) * (1 - p75)
    lam = 1 + q["N"] / (1 - q["N"]) * (1 - q["g"])
    m8, d8 = cer(p8)
    m75, d75 = cer(p75)
    assert abs(m8 - F["cer_37"][0]) < 0.05 and d8 > 0 and d75 > 0
    has("cer_twovalues", "two values for each variable"), has("cer_steady", "jumps to the steady state")
    said("由他们的式（3.8），零下限期间的政府支出乘数是", F["cer_eq38"][1])
    said("\\frac{dY}{dG}&=\\frac{(1-\\beta p)(1-p)\\,c-p\\kappa}{\\Delta},\\qquad c=\\gamma(\\sigma-1)+1,\\\\\n"
         "\\Delta&=(1-\\beta p)(1-p)-p\\kappa\\Bigl[1+\\frac{N}{1-N}(1-\\omega)\\Bigr].", *[1] * 9)
    say("$\\omega$是政府支出占产出的稳态份额（他们记作$g$）", "$\\kappa$是菲利普斯曲线里边际成本的系数")
    has("cer_phillips", "Phillips curve"), has("cer_kdef", "(1 − θ) (1 − βθ) /θ")
    said("基准参数是$\\beta=0.99$、$\\gamma=0.29$、$\\sigma=2$、$\\omega=0.2$，由此$\\kappa=0.03$、$N=1/3$", q["beta"],
         q["gamma"], q["sigma"], q["g"], q["kappa"], 1, 3)
    has("cer_kappa", "= 0.03 and N = 1/3")
    said("（1）$p=0.8$时，乘数是多少？（2）$p=0.75$呢？（3）$\\Delta$小于零意味着什么？", 1, p8, 2, p75, 3)
    said("\\solution （1）$c=0.29\\times1+1=1.29$", 1, q["gamma"], q["sigma"] - 1, 1, c)
    said("$(1-0.99\\times0.8)\\times(1-0.8)=0.0416$", 1, q["beta"], p8, 1, p8, a8)
    said("分子$0.0416\\times1.29-0.8\\times0.03\\approx0.0297$，分母$0.0416-0.024\\times1.4=0.008$，乘数约 3.7，与他们的结果"
         "相同（本书的计算）", a8, c, p8, q["kappa"], a8 * c - p8 * q["kappa"], a8, p8 * q["kappa"], lam, d8, m8)
    said("（2）$(1-0.7425)\\times0.25\\approx0.0644$，分子约$0.0605$，分母约$0.0329$，乘数约 1.84（本书的计算）", 2, 1,
         q["beta"] * p75, 1 - p75, a75, a75 * c - p75 * q["kappa"], d75, m75)
    said("（3）他们说，$\\Delta>0$是零下限约束起作用的必要条件", 3, 0)
    has("cer_delta", "a necessary condition for the zero bound to bind")
    said("按$\\kappa=0.03$，这个值约是 0.819（本书的计算）", q["kappa"], p_star())
    # the multiplier rises with p while Δ > 0 (their Figure: 0.75 <= p <= 0.82)
    ps = np.linspace(p75, p_star() - 1e-3, 50)
    ms = [cer(p)[0] for p in ps]
    assert all(b > a for a, b in zip(ms, ms[1:]))
    print(f"ok the multiplier at the zero bound: {m8:.3f} (p = 0.8), {m75:.4f} (p = 0.75); Δ = 0 at p = "
          f"{p_star():.5f}; with κ = {kappa_exact():.6f}, {cer(p8, kappa_exact())[0]:.3f}")


def example_critical(F) -> None:
    T3 = table3()
    for k, (eps, b, c) in T3.items():
        assert abs(critical(b / 100, eps) - c) <= 0.05 + 1e-9, (k, critical(b / 100, eps), c)
    assert min(T3, key=lambda k: T3[k][2]) == "EL" and max(T3, key=lambda k: T3[k][1]) == "EL"
    eps, b, c = T3["EL"]
    b /= 100
    e2, b2, _ = T3["DE"]
    b2 /= 100
    gr, de = debt_change(1, b, eps), debt_change(1, b2, e2)
    said("按 Boussard、de Castro 与 Salto 的表，希腊 2011 年的债务率$b=1.653$，半弹性$\\varepsilon=0.42$", 2011, b, eps)
    said("削减 GDP 的 1\\% 的赤字。（1）临界乘数是多少？（2）乘数是 1、0.5 与 0.3 时，债务率当年各变化多少？（3）德国$b=0.812$、"
         "$\\varepsilon=0.54$，乘数是 1 时呢？", 1, 1, 2, 1, 0.5, 0.3, 3, b2, e2, 1)
    said("\\solution （1）$1/(1.653+0.42)\\approx0.48$，四舍五入是他们表里的 0.5（本书的计算）", 1, 1, b, eps,
         critical(b, eps), c)
    said("（2）$m=1$：$-(1-0.42)+1.653=1.073$，上升约 1.1 个百分点", 2, 1, 1, eps, b, gr, gr)
    said("$m=0.5$：$-(1-0.21)+0.8265\\approx0.04$，几乎不变", 0.5, 1, 0.5 * eps, 0.5 * b, debt_change(0.5, b, eps))
    said("$m=0.3$：$-(1-0.126)+0.4959\\approx-0.38$，下降约 0.4 个百分点（本书的计算）", 0.3, 1, 0.3 * eps, 0.3 * b,
         debt_change(0.3, b, eps), debt_change(0.3, b, eps))
    said("（3）$-(1-0.54)+0.812=0.352$，也上升，幅度约为希腊的三分之一（本书的计算）", 3, 1, e2, b2, de)
    assert 0.3 < de / gr < 0.37
    has("ecp_shortlived", "mainly short-lived")
    print(f"ok the critical multipliers of all 27 countries are 1/(b + ε) rounded; Greece {critical(b, eps):.3f}, "
          f"a cut with m = 1 raises its ratio by {gr:.3f} points, Germany's by {de:.3f}")


# ---------------------------------------------------------------------------------------------------
# 5. The text, section by section
def guide(F, Y, Q):
    said("\\item 概括 Reinhart 与罗戈夫（2010）的 90\\% 门槛，以及 Herndon、Ash 与 Pollin（2013）的重算", Y["rr_title"],
         F["rr_threshold"][0], Y["hap_main"])
    said("\\item 评估 2010 年以后乘数被低估的证据（布兰查德与 Leigh）与不同的解释", F["o13_bl"][0])


def opening(F, Y, Q):
    p, m = programme(), measures()
    has("ec_agreement", "2 May 2010", "three-year programme")
    said("2010 年 5 月 2 日，希腊与欧盟委员会、欧洲央行和国际货币基金组织宣布", F["ec_agreement"][1], 5,
         F["ec_agreement"][0])
    said("官方融资合计 1,100 亿欧元，欧元区国家的双边贷款占 800 亿", 10 * F["ec_110"][0], 10 * F["ec_110"][1])
    has("ec_110", "EUR 110 billion", "EUR 80 billion")
    said("国际货币基金组织的 300 亿欧元备用安排，5 月 9 日获批", 10 * F["ec_imf"][1], 5, F["ec_imf"][0])
    has("ec_imf", "On 9 May", "EUR 30 bn")
    d = F["ec_deficit"]
    said("希腊要把财政赤字从 2009 年 GDP 的近 14\\%，降到 2014 年的 3\\% 以下", d[1], d[0], d[3], d[2])
    g = p["growth"]
    said("方案还预测，实际 GDP 2010 年下降 4.0\\%，2011 年下降 2.6\\%，2012 年起恢复增长", 2010, g[2010], 2011, g[2011], 2012)
    said("债务率 2013 年最高，约是 GDP 的 150\\%，2014 年开始下降", 2013, p["debt"][2013], F["ec_decline"][0])
    said("同一个月，Reinhart 与罗戈夫（Kenneth S. Rogoff，1953 年生）发表了《债务时期的增长》", F["loc_rogoff"][2])
    has("rr_title", "Growth in a Time of Debt"), has("rr_mean", "several percent lower")
    said("公共债务超过 GDP 约 90\\% 的国家，增长率的中位数比其他国家约低 1 个百分点", *F["rr_main"])
    said("希腊的实际 GDP 2013 年比 2009 年少了约 24\\%，债务率 2011 年已是 175\\%（本书的计算）", 2013, 2009, m["gdp_1309"],
         2011, m["debt"][2011])
    said("2013 年 4 月，Herndon、Ash 与 Pollin 指出", Y["hap_main"], 4)
    said("改正以后，债务率 90\\% 以上的国家平均增长 2.2\\%，不是$-0.1\\%$", *F["hap_main"])
    has("hap_coding", "coding errors, selective exclusion")


def world(F, Y, Q):
    said("2009 年 2 月 17 日，美国总统签署了《2009 年美国复苏与再投资法》", F["erp_signed"][1], 2, F["erp_signed"][0],
         F["erp_signed"][2])
    has("erp_signed", "February 17, 2009")
    e = F["erp_787"]
    said("按总统经济顾问委员会 2014 年的转述，国会预算办公室在法案通过时估计它要花 7,870 亿美元，最近的估计是到 2019 年合计 8,320 亿",
         Y["erp_787"], 10 * e[0], e[2], 10 * e[1])
    said("\\chref{ch:zlb}讲过，2008 年 12 月 16 日，联邦公开市场委员会决定，把联邦基金利率的目标改为 0 到 0.25\\% 的区间",
         *told("ch66_zlb", "2008 年 12 月 16 日，美联储的联邦公开市场委员会"),
         *told("ch66_zlb", "把联邦基金利率的目标改为 0 到 0.25\\% 的区间"))
    has("erp_table33", "five functional categories")
    said("经济顾问委员会的定义是，政府多花 1 美元，GDP 变动多少；减税 1 美元，GDP 又变动多少", *F["erp_define"])
    words = "乘数的想法，是卡恩（Richard Kahn，1905—1989）在 1931 年 6 月的《经济学杂志》上提出的"
    said("\\chref{ch:generaltheory}讲过，" + words, *told("ch32_generaltheory", words))
    assert F["bnf_kahn"] == [1905, 1989]
    said("\\chref{ch:consumption}讲过，2008 年的刺激款，三个月里花在非耐用品上的约占 12\\%—30\\%",
         *told("ch39_consumption", "2008 年的刺激款更大")[:1],
         *told("ch39_consumption", "三个月里花在非耐用品上的约占刺激款的 12\\%—30\\%"))
    said("算上汽车等耐用品，总支出约占 50\\%—90\\%", *told("ch39_consumption", "算上汽车等耐用品，总支出约占 50\\%—90\\%"))
    said("2010 年，风向变了。Alesina 与 Ardagna 说", Y["aa_largest"])
    has("aa_largest", "the largest increases in deficits and debt accumulation in peacetime")
    said("英国的预算责任办公室 2010 年设立", F["o12_created"][0])
    said("英国的财年从 4 月到次年 3 月", 4, 3)  # 本书的解读
    said("按财政研究所的口径，2010—11 与 2011—12 两个财年计划的累计紧缩，在工党最后一个预算里是 GDP 的 2.8\\%", 2010, 11, 2011,
         12, F["o12_tightening"][0])
    said("联合政府第一个预算把它增加到 3.7\\%", F["o12_tightening"][1])
    has("o12_tightening", "2010-11 and 2011-12", "planned cumulative tightening", "Labour's final Budget",
        "the Coalition's first")


def what(F, Y, Q):
    said("即多出的 1 美元收入里花掉而不存起来的比例", 1)
    has("erp_mpc", "an additional dollar of income that is spent rather than saved")
    said("基本的乘数是$1+\\mathit{MPC}+\\mathit{MPC}^{2}+\\cdots=1/(1-\\mathit{MPC})$", 1, 1, 1)
    has("erp_basic", "1 + MPC + MPC2 + ... = 1/(1 - MPC)")
    said("DeLong 与萨默斯（Lawrence H. Summers，1954 年生）2012 年说，乘数达到 1 大概只在零下限约束利率、周期性失业很多的时候",
         F["loc_summers"][0], Y["ds_normal"], F["ds_normal"][0])
    said("他们说，平时乘数很可能远小于 1", *F["ds_normal"][1:])
    has("ds_normal", "likely to be much smaller than 1")


def zlb(F, Y, Q):
    said("Christiano、Eichenbaum 与 Rebelo 在 2010 年 12 月的论文里认为，名义利率的零下限约束起作用时，政府支出乘数可以远大于 1",
         F["cer_version"][0], 12, F["cer_abstract"][0])
    say("央行按泰勒规则定利率、通胀一上升就加息时")
    has("cer_taylorrate", "increases the interest rate in response to a rise in inflation")
    said("基准参数下乘数是 1.05", F["cer_105"][0])
    said("为了与泰勒规则下的实验可比，他们取$p=0.8$", F["cer_p"][0])
    has("cer_p", "To make the experiment in this section comparable")
    assert F["cer_p"][0] == cer_params()["rho"]                       # the persistence of spending under the Taylor rule
    said("乘数是 3.7，约为泰勒规则下的三倍", F["cer_37"][0])
    has("cer_37", "roughly three times larger than the standard multiplier")
    said("\\cmprow{简单模型的乘数}{1.05\\cite{christiano2010}}{3.7，零下限每期以 0.8 的概率延续", F["cer_105"][0],
         F["cer_37"][0], F["cer_p"][0])
    said("\\cmprow{中型模型的乘数}{一般小于 1\\cite{christiano2010}}{支出增加 12 个季度、利率不变时，当期约 1.6，最高约 2.3",
         F["cer_taylor"][0], *F["cer_12q"])
    said("延续的概率从 0.75 到 0.82，乘数随这个概率上升", *F["cer_range"])
    said("政府支出若晚一期、在零下限仍在时才增加，它对当期产出的乘数是 1.5", F["cer_15"][0])
    has("cer_delay1", "increases future output")
    said("若晚两期，也只在零下限仍在时才增加，乘数是 1.44", F["cer_144"][0])
    has("cer_delay2", "two periods")
    said("若等零下限结束才增加，乘数只有 0.46", F["cer_046"][0])


def debt(F, Y, Q):
    T3 = table3()
    said("债务与 GDP 之比的动态是$b_{t+1}=\\frac{1+r}{1+g}\\,b_t-s_t$", 1, 1)
    said("欧盟委员会的 Boussard、de Castro 与 Salto 2012 年说", Y["ecp_selfdefeating"])
    said("设削减 GDP 的 1\\% 的赤字，乘数是$m$，GDP 就下降约$m\\%$（本书的推导）", 1)
    said("即产出每低 1\\%，预算余额与 GDP 之比就少$\\varepsilon$个百分点", 1)
    said("赤字实际只减少$1-\\varepsilon m$个百分点", 1)
    said("\\Delta b\\approx-(1-\\varepsilon m)+b\\,m", 1)
    said("$m>1/(b+\\varepsilon)$时债务率上升（本书的推导）", 1)
    said("这与他们式（12）的近似相同，他们按 2011 年的债务算了欧盟各国的临界乘数", F["ecp_eq12"][0], F["ecp_eq12"][2])
    eps, b, c = T3["EL"]
    said("希腊 2011 年的债务率是 165.3\\%，半弹性 0.42，临界乘数只有 0.5", 2011, b, eps, c)
    said("德国的债务率 81.2\\%，临界乘数 0.7", T3["DE"][1], T3["DE"][2])
    said("英国的债务率 85.7\\%，临界乘数 0.8", T3["UK"][1], T3["UK"][2])
    has("ecp_greece", "Greece is the only country"), has("ecp_abstract", "two-three years")
    has("ecp_unlikely", "very unlikely configurations")
    # the figure's caption
    e2, b2, _ = T3["DE"]
    said("其余为他们的基准参数（$\\kappa=0.03$）；点线是央行按泰勒规则定利率时的 1.05。按他们的式（3.8），本书的计算。",
         cer_params()["kappa"], F["cer_105"][0], F["cer_eq38"][1])
    said("(b) 削减 GDP 的 1\\% 的赤字，当年债务率的变化（百分点），横轴是乘数：希腊（蓝色实线，$b=1.653$，$\\varepsilon=0.42$）"
         "与德国（琥珀色虚线，$b=0.812$，$\\varepsilon=0.54$）；点线是零。按 Boussard、de Castro 与 Salto 的 2011 年数值",
         1, b / 100, eps, b2 / 100, e2, 2011)
    # DeLong and Summers
    said("讲过布兰查德（Olivier Blanchard，1948 年生）与萨默斯的滞后效应：严格地说，当前失业依赖于过去的值，系数之和为 1",
         F["loc_blanchard"][0], *told("ch57_labor", "严格地说，当前失业依赖于过去的值，系数之和为 1"))
    said("他们举了一个例子，设乘数 1.5，长期国债的实际利率 1\\%", *F["ds_example"][:2])
    said("GDP 每多 1 美元，财政余额改善 0.33 美元", *F["ds_example"][2:])
    said("今年 GDP 每低于潜在产出 1 美元，将来的潜在 GDP 就永久少 0.01 美元", *F["ds_shadow"])
    mu, r, _, tau = F["ds_example"]
    one, gdp, debt_, service = F["ds_150"]
    assert gdp == mu * one and abs(debt_ - (one - tau * gdp)) < 0.01 and abs(service - r / 100 * debt_) < 1e-9
    said("这样，多花 1 美元，今年的 GDP 多 1.50 美元，债务多 0.50 美元", *F["ds_150"][:3])
    said("这笔债务每年的实际利息是 0.5 美分", 100 * F["ds_150"][3])          # 0.005 dollars = 0.5 cents
    g2, pot, tax = F["ds_015"]
    assert g2 == gdp and abs(pot - F["ds_shadow"][1] * gdp) < 1e-9 and abs(tax - tau * pot) < 0.0005
    said("今年多出的 1.50 美元，让将来每年的潜在产出多 1.5 美分，税收多 0.5 美分", g2, 100 * pot, 100 * tax)
    has("ds_015", "Hence the fiscal expansion is self-financing")
    said("滞后效应$\\eta$是今年 1 个百分点的产出缺口让将来的潜在产出每年少的百分比", 1)
    has("ds_eta", "per percentage-point-year of the present-period output gap")
    said("只要$(r-g)(1-\\mu\\tau)-\\eta\\mu\\tau\\le0$", 1, 0)
    has("ds_eq6", "(r − g ) (1 − μτ ) − ημτ ≤ 0")
    say("$r$是政府借款的实际利率，$g$是潜在产出的趋势增长率")
    said("$\\mu\\tau$小于 1 时整理一下，就是他们的式（7），实际利率$r\\le g+\\eta\\mu\\tau/(1-\\mu\\tau)$", 1, 7, 1)
    has("ds_10pct", "expression 7")
    # (6) rearranged is (7) when μτ < 1: the bound of (7) makes the left side of (6) zero; their example gives 10 per cent
    eta, mu_, tau_ = F["ds_shadow"][1] * 10, mu, tau
    for g_ in (0.0, 0.025):
        r7 = g_ + eta * mu_ * tau_ / (1 - mu_ * tau_)
        assert abs((r7 - g_) * (1 - mu_ * tau_) - eta * mu_ * tau_) < 1e-12
    has("ds_arithmetic", "a matter of arithmetic")


def threshold(F, Y, Q):
    r = replication()
    said("Reinhart 与罗戈夫把 20 个发达国家 1946—2009 年的每一年", *F["rr_20"])
    g4 = F["rr_groups"]
    assert g4 == [30, 30, 60, 60, 90], g4
    said("分界是 30\\%、60\\% 与 90\\%", g4[0], g4[2], g4[4])
    has("rr_central", "gross central government debt")
    o = F["rr_obs"]
    said("他们在正文里写，1,186 个年度观测里，90\\% 以上的有 96 个", o[0], o[2], o[1])
    said("债务到 90\\% 以前", F["rr_threshold"][0])
    said("90\\% 以上的一组，增长的中位数约低 1 个百分点，平均数低近 4 个百分点", *F["rr_mean4"])
    has("hap_using", "kindly provided us with the working spreadsheet")
    has("hap_five", "entirely excludes five countries, Australia, Austria, Belgium, Ca")
    x = F["hap_exclusion"]
    assert x[4:6] == x[0:2]
    said("澳大利亚与加拿大 1946—1950 年、新西兰 1946—1949 年都没算进去", x[0], x[1], x[2], x[3])
    has("hap_exclusion", "Australia (1946- 1950), New Zealand (1946-1949), and Canada (1946-1950)")
    said("新西兰在 90\\% 以上的一组只剩 1951 年，那年增长$-7.6\\%$", 90, F["hap_nz1951"][1], F["hap_nz1951"][2])
    assert abs(r["nz"][1] - F["hap_nz1951"][2]) < 0.05
    has("hap_weighting", "equally weighted by country")
    said("英国在 90\\% 以上一组有 19 年，平均增长 2.4\\%", 90, F["hap_uk19"][1], F["hap_uk19"][0])
    assert r["uk"][1] == F["hap_uk19"][1] and abs(r["uk"][0] - F["hap_uk19"][0]) < 0.05
    has("hap_19", "nearly two decades"), has("hap_seven", "only seven countries"), has("hap_five", "A coding error", "five countries")
    assert len(r["seven"]) == F["hap_seven"][0]
    # the five countries the spreadsheet left out leave seven of the ten; the early years alone leave eight
    gone = set(r["hi_countries"].index) & set(SPREADSHEET)
    assert sorted(set(r["hi_countries"].index) - gone) == r["seven"] and len(SPREADSHEET) == 5
    say("工作表漏掉五国以后，这一组只剩七个国家", "一个国家的一年叫一个国家年")
    said("改正以后，90\\% 以上一组有 110 个国家年，平均增长 2.2\\%", 90, F["hap_110"][1], F["hap_gap"][2])
    said("它比 60\\%—90\\% 一组只低 1.0 个百分点", 60, 90, F["hap_gap"][0])
    assert abs(F["hap_gap"][1] - F["hap_gap"][2] - F["hap_gap"][0]) < 0.05          # 3.2 - 2.2 = 1.0
    said("明显的非线性在 30\\% 以下与 30\\%—60\\% 两组之间", 30, 30, 60)
    has("hap_nonlinear", "0-30 percent and 30-60 percent")
    # the replication
    said("1,175 个有债务率与增长的国家年里", r["n"])
    said("90\\% 以上的有 110 个。它们分属 10 个国家", 90, r["count"][3], len(r["hi_countries"]))
    t3 = F["hap_t3corr"]
    assert t3[:7] == [3, 30, 30, 60, 60, 90, 90] and list(np.round(r["corrected"], 1)) == t3[7:]
    said("按国家年平均，四组的平均增长与他们表 3 的改正结果相同", t3[0])
    assert list(np.round(r["three"][:3], 1)) == F["hap_t3three"][:3] and round(r["three"][3], 1) == 0
    said("剔除、漏国与等权三个问题一起，90\\% 以上一组变成$-0.02\\%$，他们的表是 0.0\\%（本书的计算）", 90, r["three"][3],
         F["hap_t3three"][3])
    said("新西兰那一年在汇总表里抄成了$-7.9\\%$", F["hap_transcription"][1])
    assert list(np.round(r["four"], 1)) == F["hap_t3all"]
    said("代进去是$-0.06\\%$，四舍五入正是$-0.1\\%$（本书的计算）", r["four"][3], F["hap_t3all"][3])
    n14 = sum(F["hap_14"])
    assert r["excluded"].sum() == n14 == F["hap_110"][1] - F["hap_110"][0]
    said("剔除的 14 个国家年都在 90\\% 以上一组", n14, 90)
    said("$110-14=96$，正是 Reinhart 与罗戈夫的观测数（本书的核对）", F["hap_110"][1], n14, F["rr_obs"][1])
    has("rrp_date", "April 26, 2013"), has("rrp_correctly", "They correctly identified a spreadsheet coding error")
    said("2013 年 4 月 26 日，Reinhart 与罗戈夫承认", F["rrp_date"][1], 4, F["rrp_date"][0])
    has("rre_date", "May 5, 2013")
    said("5 月 5 日，他们发了勘误", 5, F["rre_date"][0])
    t1, cc = F["rre_table1"], F["rre_coding"]
    assert t1[:8] == [1, 2010, 30, 30, 60, 60, 90, 90] and len(t1) == 28 and len(cc) == 16
    assert cc[11] == F["rre_shift"][0] and t1[22] == F["hap_t3all"][3] and t1[23] == F["hap_t3three"][3]
    said("按勘误的表 1，只改编码错误，战后 90\\% 以上一组的平均增长从发表时的$-0.1\\%$变成 0.3\\%", t1[0], 90, t1[22],
         cc[11])
    has("rre_coding", "Coding corrected"), has("rre_shift", "the postwar mean increases by 0.3%")
    nz = F["rre_nzhs"]
    said("新西兰再补上 1948、1949 年，改用新西兰历史统计的一个增长序列，平均是 2.0\\%，中位数是 2.5\\%", *F["rre_nz"], nz[11],
         nz[15])
    has("rre_nzseries", "one of the two series"), has("rre_nzhs", "NZ Historical Statistics GDP")


def identify(F, Y, Q):
    said("Romer 与 Romer 2010 年说", Y["rom_vary"])
    said("他们估计，加税 GDP 的 1\\%，以后三年产出下降近 3\\%", F["rom_3"][0], F["rom_3"][2])
    has("rom_3", "over the next three years by nearly three percent"), has("rom_deficit", "much smaller effects")
    said("Ramey 2011 年综述以后认为，临时的、以赤字融资的政府支出，乘数的合理范围大概是 0.8 到 1.5", F["ds_survey"][0],
         *F["ds_ramey"])
    said("明理的人也可能认为乘数是 0.5 或 2.0", *F["ds_reasonable"])
    said("Ramey 用 1939—2008 年的季度数据", *F["ra_sample"])
    has("ra_sample", "1939Q1 to 2008Q4"), has("ra_svar", "Blanchard and Perotti")
    said("两种设定下，政府支出与实际 GDP 都在冲击后约 6 个季度达到顶点，16 个季度时回到常态", *F["ra_peak"])
    has("ra_investment", "nonresidential investment falls")
    said("估计看来正渐渐集中在 1.5 附近，只是很不精确", F["ds_coalescing"][0])
    has("ds_coalescing", "appears to be coalescing"), has("ds_local", "Nakamura and Steinsson (2011)")
    said("\\cmprow{结果}{加税 GDP 的 1\\%，三年内产出降近 3\\%；支出乘数大概 0.8 到 1.5", F["rom_3"][0], F["rom_3"][2],
         *F["ds_ramey"])
    said("{集中在 1.5 附近，很不精确", F["ds_coalescing"][0])
    said("Auerbach 与 Gorodnichenko 估计，平时约 0.5，经济萧条时约 2.5", *F["ds_ag"])
    said("霍尔（Robert E. Hall，1943 年生）提醒", F["loc_hall"][0])
    has("ds_hall", "has little to do with"), has("ds_japan", "apart from Japan")
    said("Ramey 用 1933 年 1 月到 1951 年 3 月的月度数据", F["ra_1933"][0], 1, F["ra_1933"][1], 3)
    has("ra_1933", "January 1933 to March 1951")
    said("她以 7\\% 的失业率为界，把月份分成两种", F["ra_7"][1])
    assert F["ra_0581"][0] == F["ra_7"][1]                                          # the same 7 per cent
    said("失业率低于这个界时，乘数约 0.6，标准误约 0.1", *F["ra_0581"][1:])
    assert abs(F["ra_increment"][0]) < 0.05                                         # -0.012: "几乎是零"
    said("萧条时乘数的增量几乎是零，标准误约 0.5", F["ra_increment"][1])
    has("ra_complex", "patriotism raising labor force participation rates")
    said("Alesina 与 Ardagna 用 1970—2007 年的经合组织国家，把经周期调整的基本余额一年改善 GDP 的 1.5\\% 以上算作一次财政调整",
         *F["aa_sample"], F["aa_definition"][0])
    said("这样选出 107 个调整期", F["aa_107"][1])
    has("aa_75", "the 75th percentile", "in the 2 years after")
    said("这样选出 26 年", F["aa_26"][0])
    has("aa_nomultiplier", "We cannot and do not compute the size of fiscal multipliers")
    said("Jordà 与 Taylor 2013 年用同一套经合组织的年度数据重估", Y["jt_data"])
    has("jt_boom", "austerity is expansionary using this estimator")
    said("\\cmprow{怎样认定紧缩}{经周期调整的基本余额一年改善 GDP 的 1.5\\% 以上", F["aa_definition"][0])


def after(F, Y, Q):
    jn = F["o12_june"]
    has("o12_june", "June 2010 forecast", "capital spending cuts", "income tax and NICs increases")
    said("预算责任办公室 2010 年 6 月用的乘数意味着，紧缩 GDP 的 1\\%，第一年会让 GDP 下降 1\\%（削减资本支出）到 0.3\\%",
         jn[0], 6, jn[1], jn[2], jn[3])
    has("o12_outturn", "in 2010-11 at 1.8 per cent", "in 2011-12 at 0.5 percent")
    said("2011—12 财年的增长只有 0.5\\%", 2011, 12, F["o12_outturn"][1])
    said("它在 2012 年估算，两年平均的乘数要到 1.3", Y["o12_13"], F["o12_13"][0])
    said("那样的话 2010—11 年的增长按理也会低于预测，而那年的增长 1.8\\% 与预测一致", 2010, 11, F["o12_outturn"][0])
    said("它在 2012 年对英国的磋商报告里假定，计入自动稳定器与央行的反应以后，整顿期间平均乘数约 0.5", *F["o12_imf05"])
    has("o12_imf05", "Article IV report for the UK"), has("o12_weo", "October 2012 World Economic Outlook")
    assert F["o12_weo"][0] == F["o12_imf05"][0]
    said("同年 10 月，它在《世界经济展望》里认为，它自己与别人对许多国家用的约 0.5 的乘数明显太低", 10, F["o12_weo"][1])
    said("预算责任办公室 2013 年转述了", Y["o13_bl"])
    b = F["o13_bl"]
    has("o13_bl", "April 2010 IMF World Economic Outlook", "for 2010-11")
    said("国际货币基金组织 2010 年 4 月的《世界经济展望》对发达国家的预测，把 2010—11 年的乘数平均低估了 1 个百分点", b[0], 4,
         2010, 11, b[1])
    said("实际的乘数大概在 0.9 到 1.7 之间，而预测假定的平均是 0.5", *b[2:])
    said("它 2012 年承认", Y["o12_drag"])
    said("持续的通胀大概削弱了 2011 年的消费", F["o12_inflation"][0])
    has("o17_13", "from 2010-11 to 201516")
    said("2017 年，它按财政研究所的估计，回头看了 2010—11 到 2015—16 财年", Y["o17_13"], 2010, 11, 2015, 16)
    said("这几年平均每年紧缩 GDP 的 1.3\\%，计划是 1.4\\%", *F["o17_13"])
    has("o17_correlation", "other than 2011-12"), has("o17_largest", "comes in 2012-13")
    said("除了紧缩最多的 2011—12 年", 2011, 12)
    said("最大的增长缺口在 2012—13 年", 2012, 13)
    j = F["jt_30"]
    assert F["jt_threeyears"] == [3, 2010, 2013] and j[0] == 2013
    has("jt_30", "OBR's June 2010 forecast")
    said("到 2013 年，三年紧缩的累计效果约为 GDP 的 3.0\\%，而实际产出比预算责任办公室 2010 年 6 月的预测低 5.2\\%", j[0], j[1],
         j[3], 6, j[4])
    has("jt_threefifths", "about three fifths")
    e = F["erp_25"]
    has("erp_25", "the fourth quarter of 2009 and the second quarter of 2011")
    said("经济顾问委员会 2014 年估计，法案在 2009 年第四季度到 2011 年第二季度把 GDP 提高了 2\\%—2.5\\%", Y["erp_25"], e[2],
         e[3], e[0], e[1])
    said("到 2012 年底，法案平均每年保住或创造了 160 万个工作，持续四年", F["erp_16m"][2], 100 * F["erp_16m"][0])
    t = F["erp_table35"]
    assert t[:2] == [3, 5]
    has("erp_table35", "CEA CBO Low CBO High Public Investment Outlaysa 1.5 0.5 2.5",
        "Business Tax Incentives 0.1 0.0 0.4"), has("erp_6q", "after 6 quarters")
    said("公共投资是 1.5，国会预算办公室的范围是 0.5 到 2.5", *t[2:5])
    said("给企业的税收优惠是 0.1，范围是 0 到 0.4", *t[17:20])
    said("费尔德斯坦（Martin Feldstein，1939—2019）评论说，这 8,500 亿美元里", F["loc_feldstein_d"][0],
         F["loc_feldstein_e"][0], 10 * F["fe_nipa"][0])
    has("fe_nipa", "transfers to state governments and individuals as well as temporary tax cuts")


def case(F, Y, Q):
    p, m = programme(), measures()
    has("ec_18", "from 2010 to 2014")
    said("{希腊 · 2010—2014 · 方案与结果}", 2010, 2014)
    said("2010 年 5 月的方案，要在 2010—2014 年采取相当于 GDP 的 18\\% 的财政措施，其中包括 5 月以前已经宣布的", 2010, 5, 2010,
         2014, F["ec_18"][0], 5)
    has("ec_18", "including measures announced before May 2010")
    said("赤字只要减少 11 个百分点", F["ec_18"][1])
    said("方案预测，失业率 2012 年最高，是 15.3\\%", 2012, p["unemployment"][2012])
    said("按 AMECO，希腊的实际 GDP 2009—2013 年减少了约 24\\%；方案预测的是减少约 3.5\\%（本书的计算）", 2009, 2013,
         m["gdp_1309"], m["prog_1309"])
    said("失业率 2013 年是 27.8\\%", 2013, m["unemployment"][2013])
    said("2011 年的债务率，方案预测 145\\%，AMECO 是 175\\%；2013 年是 180\\%（本书的计算）", 2011, p["debt"][2011],
         m["debt"][2011], 2013, m["debt"][2013])
    said("这 30 个百分点的差距，约 13 个在 2009 年的起点就有了，方案按当时的统计是 115\\%，AMECO 是 128\\%（本书的计算）",
         m["debt"][2011] - p["debt"][2011], m["debt"][2009] - p["debt"][2009], 2009, p["debt"][2009], m["debt"][2009])
    said("希腊的临界乘数约 0.5", table3()["EL"][2])
    assert abs(-m["gdp_1309"] / 100 - 0.25) < 0.02                                   # "约四分之一"
    say("可产出跌了约四分之一，其中多少来自紧缩，多少来自银行、信心与欧元区的危机，单凭乘数的算术分不清")


def debate(F, Y, Q):
    has("rrp_intentdate", "April 30, 2013"), has("rrp_same", "the same general conclusion")
    said("Reinhart 与罗戈夫 2013 年 4 月 30 日说，他们 2012 年与 Vincent Reinhart 合写了一篇论文", F["rrp_intentdate"][1], 4,
         F["rrp_intentdate"][0], F["rrp_vincent"][0])
    said("那篇论文用了上溯到 1800 年、更完整的数据，得到与 2010 年那篇大体相同的结论", *F["rrp_same"])
    said("他们的勘误还算了 1955—2012 年的和平时期", *F["rre_peace"])
    has("rre_peace", "less than half")
    a = F["ap_t4"]
    assert a[:6] == [30, 30, 60, 60, 90, 90] and a[12] > a[10]
    has("ap_2000s", "2000 - 2009", "actually outperformed")
    said("Ash 与 Pollin 又只看 2000—2009 年", 2000, 2009)
    said("这几年，债务率最高的一组平均增长 1.7\\%，反而高于次高一组的 1.3\\%", a[12], a[10])
    has("ap_date", "April 29, 2013")
    said("4 月 29 日，Ash 与 Pollin 说", 4, F["ap_date"][0])
    said("改正工作表，从 1.6\\% 变成 1.9\\%；补上剔除的年份，又变成 2.5\\%", *F["ap_16"])
    said("中位数在 2.2\\% 到 2.3\\% 之间", *F["ap_robust"][1:])
    said("Reinhart 与罗戈夫在 5 月的勘误里说", 5)
    has("rre_literature", "post-May 2010")
    said("完全忽略了 2010 年 5 月以后关于债务与增长的大量文献", F["rre_literature"][0], 5)
    said("她 2012 年估计，考虑税收的作用以后，乘数约 0.5，明显低于 1", Y["ra_05"], F["ra_05"][0], 1)
    has("ra_05", "significantly below unity")
    has("ra_greece", "Country A is the United States, and country B is Greece")
    said("2000—2007 年，美国与希腊的长期国债利率走势相近，后来希腊的突然飙升到 25\\%", *F["ra_bonds"][1:], F["ra_greece"][0])
    said("Ramey 说，若滞后效应每年折旧 10\\%，6 年以后只能收回所需税收的一半", *F["ra_decay"])
    said("或者看 15 年以后的债务收入比", F["gd_decay"][0])
    # the figure's caption
    said("(a) 20 个发达国家 1946—2009 年，按当年债务与 GDP 之比分组的平均实际增长", *F["rr_20"])
    said("(b) 希腊的实际 GDP（2009 = 100）：2010 年 5 月方案的预测", 2009, 100, 2010, 5)


def sources_box(F, Y, Q):
    q = cer_params()
    said("Rebelo 网页上 2010 年 12 月的版本", F["cer_version"][0], 12)
    has("cer_kdef", "(1 − θ) (1 − βθ) /θ")
    k = kappa_exact()
    said("按他们的定义$\\kappa=(1-\\theta)(1-\\beta\\theta)/\\theta$与$\\theta=0.85$，$\\kappa$约为 0.028；用它而不是取整的 0.03，"
         "基准乘数约 3.05，不是 3.7（本书的核对）", 1, 1, q["theta"], k, q["kappa"], cer(F["cer_p"][0], k)[0],
         F["cer_37"][0])
    has("ds_10pct", "expression 7")
    said("DeLong 与萨默斯在正文里写，乘数 1.5、滞后效应 0.1 时，式（7）右边第二项是每年 10\\%，又说这意味着实际利率不超过 17.5\\%",
         F["ds_10pct"][0], F["ds_10pct"][1], 7, F["ds_10pct"][2], F["ds_175"][0])
    t1, h2, row = F["ds_table1"], F["ds_t2head"], F["ds_table2"]
    g = t1[3]
    assert h2[0] == 2 and row[0] == F["ds_10pct"][1] and len(row) == len(h2)
    cell = row[1 + h2[1:].index(F["ds_10pct"][0])]
    said("他们的表 1 取实际增长率 2.5\\%，2.5\\% 加 10\\% 是 12.5\\%；他们的表 2 在这一格是 12.30\\%（本书的核对）",
         F["ds_t1head"][0], 100 * g, 100 * g, F["ds_10pct"][2], 100 * g + F["ds_10pct"][2], h2[0], cell)
    said("Ramey（2011）、Nakamura 与 Steinsson", F["ds_survey"][0])
    assert Q["loc_reinhart"] == "Reinhart, Carmen M." and not re.search(r"\d", Q["loc_reinhart"])
    n = F["rr_note"]
    said("Reinhart 与罗戈夫 2010 年在正文里写 1,186 个观测，在图注里写 1,180 个，图注四组之和也是 1,180（本书的核对）",
         Y["rr_obs"], F["rr_obs"][0], n[4], sum(n[:4]))
    assert n[3] == F["rr_obs"][1]
    n14 = sum(F["hap_14"])
    said("Herndon 等人改正以后，90\\% 以上一组是 110 个，差的 14 个就是剔除的年份", 90, F["hap_110"][1], n14)
    mad = F["rre_maddison"]
    said("勘误表按 Maddison 的新西兰序列，战后 90\\% 以上一组的平均是 1.0\\%", 90, mad[11])
    said("希腊方案的预测按 2010 年 5 月的统计，2009 年的债务率是 115.1\\%", 2010, 5, 2009, programme()["debt"][2009])
    said("AMECO 是 2026 年 11 月的版本，2009 年是 128.5\\%", 2026, 11, 2009, measures()["debt"][2009])


def legacy(F, Y, Q):
    o = F["o26_table"]
    assert o[0] == 2.1 and len(o) == 31
    tbl = {int(o[1 + 5 * k]): o[2 + 5 * k:6 + 5 * k] for k in range(6)}            # year -> Tax, AME, RDEL, CDEL
    assert sorted(tbl) == list(range(6)) and tbl[5] == [0, 0, 0, 0] and all(tbl[k][3] > 0 for k in range(5))
    assert max(tbl[0]) == tbl[0][3] and min(tbl[0]) == tbl[0][0]
    has("o26_table", "Tax AME RDEL CDEL"), has("o26_cdel", "capital DEL (CDEL)")
    has("o26_capital", "The largest initial multiplier is for government capital spending (CDEL)")
    said("资本支出当年是 1.00，下一年 0.83，再过四年降到零；税收当年只有 0.33", tbl[0][3], tbl[1][3], tbl[0][0])
    lo = F["o26_loosening"]
    has("o26_loosening", "Autumn Budget 2024", "peaked in 2025-26", "£35 billion")
    said("政府在 2024 年秋季预算里宣布了大规模的财政放松，放松最多的 2025—26 财年计划多借 350 亿英镑，即 GDP 的 1.2\\%", lo[0],
         2025, 26, 10 * lo[1], lo[2])
    assert "Forecast evaluation report, June 2026" in version("obr26_68")
    said("英国的预算责任办公室 2026 年 6 月公布的乘数", Y["o26_table"], 6)
    said("按 2025 年的实际数据", F["o26_unlikely"][0])
    has("o26_unlikely", "we will continue to review this issue"), has("o26_start", "a starting point rather than set values")
    said("\\chref{ch:abenomics}讲过，2014 年 4 月，消费税从 5\\% 提到 8\\%",
         *told("ch67_abenomics", "2014 年 4 月，消费税从 5\\% 提到 8\\%"))
    said("2014 年消费税的负面作用很大，支持税收乘数很大的估计",
         *told("ch67_abenomics", "2014 年消费税的负面作用很大，支持税收乘数很大的估计"))


def takeaways(F, Y, Q):
    said("零下限时，预期通胀压低实际利率，乘数可以远大于 1", F["cer_abstract"][0])
    said("乘数在泰勒规则下是 1.05，零下限时是 3.7", F["cer_105"][0], F["cer_37"][0])
    said("看乘数是否超过临界乘数$1/(b+\\varepsilon)$；希腊 2011 年的临界乘数只有约 0.5", 1, 2011, table3()["EL"][2])
    said("\\item 90\\% 的门槛受编码错误、剔除与等权的影响；改正以后，90\\% 以上一组的平均增长是 2.2\\%", 90, 90,
         F["hap_main"][1])


def selfcheck(F, Y, Q):
    eps, b, c = table3()["UK"]
    said("英国$b=0.857$、$\\varepsilon=0.46$，临界乘数是多少", b / 100, eps)
    said("为什么等权平均会放大新西兰 1951 年的分量", F["hap_nz1951"][1])
    said("\\item $1/(0.857+0.46)\\approx0.76$，表里是 0.8（本书的计算）", 1, b / 100, eps, critical(b / 100, eps), c)
    said("新西兰在 90\\% 以上一组只剩一年，七个国家里它占七分之一", 90)
    assert len(replication()["seven"]) == 7


def ending(F, Y, Q):
    d = measures()["debt"]
    assert d[2014] > d[2013]
    has("ec_18", "from 2010 to 2014")
    assert 2014 - 2010 + 1 == 5                                                     # "在五年里"
    said("2010 年 5 月，希腊答应在五年里采取相当于 GDP 的 18\\% 的措施", 2010, 5, F["ec_18"][0])
    said("债务率却没有按方案在 2013 年见顶，2014 年还在上升（本书的计算）", 2013, 2014)


def headings(F, Y, Q):
    for s in ("当时的世界", "乘数是什么", "零利率下限", "债务率的算术", "怎样估计乘数", "争论", "今天还剩什么"):
        say(f"\\section{{{s}}}")
    said("\\section{90\\% 的门槛}", F["rr_threshold"][0])
    said("\\section{2010 年以后}", F["o12_june"][0])


# ---------------------------------------------------------------------------------------------------
# 6. The figures (figsrc/fig_ch68.py imports these)
def zlb_panel() -> dict:
    """fig:mult_zlb (a): the multiplier of the simple model against p, κ = 0.03, from 0.75 to just below Δ = 0."""
    ps = np.linspace(facts()["cer_range"][0], 0.81, 121)
    ms = np.array([cer(p)[0] for p in ps])
    return {"p": ps, "multiplier": ms, "taylor": facts()["cer_105"][0], "bench": (facts()["cer_p"][0],
                                                                               cer(facts()["cer_p"][0])[0])}


def critical_panel() -> dict:
    """fig:mult_zlb (b): the change of the debt ratio (points) in the year of a cut of 1 per cent of GDP, against the
    multiplier, for Greece and Germany (2011)."""
    T3 = table3()
    ms = np.linspace(0, 2, 81)
    out = {"m": ms}
    for k, name in (("EL", "greece"), ("DE", "germany")):
        eps, b, _ = T3[k]
        out[name] = debt_change(ms, b / 100, eps)
        out[name + "_critical"] = critical(b / 100, eps)
    return out


def growth_panel() -> dict:
    """fig:mult_debt (a): mean growth by debt group, all country-years (corrected) and Reinhart and Rogoff's way."""
    r = replication()
    return {"groups": ["<30%", "30–60%", "60–90%", ">90%"], "corrected": r["corrected"], "rr": r["four"]}


def greece_panel() -> dict:
    """fig:mult_debt (b): Greece's real GDP, 2009 = 100: the programme (2009-2014) and AMECO (2005-2025)."""
    m, p = measures(), programme()
    ys = list(range(2005, 2026))
    return {"years": ys, "ameco": np.array([m["index"][y] for y in ys]), "prog_years": sorted(p["index"]),
            "programme": np.array([p["index"][y] for y in sorted(p["index"])])}


def figures_data() -> None:
    z = zlb_panel()
    assert np.all(np.diff(z["multiplier"]) > 0) and all(cer(p)[1] > 0 for p in z["p"])
    assert abs(z["bench"][1] - facts()["cer_37"][0]) < 0.05 and z["multiplier"][0] > z["taylor"]
    c = critical_panel()
    assert 0.47 < c["greece_critical"] < 0.49 and 0.73 < c["germany_critical"] < 0.75
    assert c["greece"][0] == c["germany"][0] == -1 and np.all(c["greece"][1:] > c["germany"][1:])  # -1 at m = 0
    g = growth_panel()
    assert g["corrected"][3] > 2 and g["rr"][3] < 0 and np.all(np.abs(g["corrected"][:3] - g["rr"][:3]) < 0.25)
    q = greece_panel()
    assert q["ameco"][q["years"].index(2013)] < 77 and q["programme"].min() > 93
    before = {y: v for y, v in zip(q["years"], q["ameco"]) if y <= 2019}       # the lowest before the pandemic: 2013
    assert min(before, key=before.get) == 2013
    print("ok the data of the figures")


# ---------------------------------------------------------------------------------------------------
# 7. The book
# the life dates other chapters give (checked there against their records): words, chapter
OTHER_LIVES = [("Kenneth S. Rogoff，1953 年生", "ch49_credibility"), ("Lawrence H. Summers，1954 年生", "ch57_labor"),
               ("Olivier Blanchard，1948 年生", "ch57_labor"), ("Martin Feldstein，1939—2019", "ch50_budget"),
               ("Robert E. Hall，1943 年生", "ch39_consumption"), ("Richard Kahn，1905—1989", "ch32_generaltheory")]
# what other chapters tell: (words of this chapter, chapter where it is told, words there)
EVENTS = [("\\chref{ch:zlb}讲过，2008 年 12 月 16 日，联邦公开市场委员会决定", "ch66_zlb",
           "2008 年 12 月 16 日，美联储的联邦公开市场委员会"),
          ("把联邦基金利率的目标改为 0 到 0.25\\% 的区间", "ch66_zlb", "把联邦基金利率的目标改为 0 到 0.25\\% 的区间"),
          ("\\chref{ch:generaltheory}讲过，乘数的想法，是卡恩（Richard Kahn，1905—1989）在 1931 年 6 月的《经济学杂志》上提出的",
           "ch32_generaltheory", "乘数的想法，是卡恩（Richard Kahn，1905—1989）在 1931 年 6 月的《经济学杂志》上提出的"),
          ("那一章还讲过，卡恩已经看到，开放经济、救济制度与银行的态度都会改变它", "ch32_generaltheory",
           "卡恩已经看到，开放经济、救济制度与银行的态度都会改变它"),
          ("\\chref{ch:consumption}讲过，2008 年的刺激款", "ch39_consumption", "2008 年的刺激款更大"),
          ("三个月里花在非耐用品上的约占 12\\%—30\\%", "ch39_consumption", "三个月里花在非耐用品上的约占刺激款的 12\\%—30\\%"),
          ("总支出约占 50\\%—90\\%", "ch39_consumption", "总支出约占 50\\%—90\\%"),
          ("\\chref{ch:consensus}讲过三方程新凯恩斯模型：动态 IS、菲利普斯曲线与利率规则", "ch55_consensus",
           "三方程新凯恩斯模型（动态 IS、菲利普斯曲线、利率规则）"),
          ("\\chref{ch:budget}讲过，债务与 GDP 之比的动态是$b_{t+1}=\\frac{1+r}{1+g}\\,b_t-s_t$", "ch50_budget",
           "b_{t+1}=\\frac{1+r}{1+g}\\,b_t-s_t"),
          ("\\chref{ch:labor}讲过布兰查德（Olivier Blanchard，1948 年生）与萨默斯的滞后效应：严格地说，当前失业依赖于过去的值，"
           "系数之和为 1", "ch57_labor", "严格地说，当前失业依赖于过去的值，系数之和为 1，就是滞后效应"),
          ("\\chref{ch:ratex}讲过，卢卡斯批判说，政策规则一变，参数就变", "ch48_ratex",
           "卢卡斯批判说，模型的参数来自人们的决策规则，政策规则一变，参数就变"),
          ("\\chref{ch:abenomics}讲过，2014 年 4 月，消费税从 5\\% 提到 8\\%", "ch67_abenomics",
           "2014 年 4 月，消费税从 5\\% 提到 8\\%"),
          ("Hausman 与 Wieland 承认，日本税收乘数的估计相差很大", "ch67_abenomics", "他们承认，日本税收乘数的估计相差很大"),
          ("不过他们说，2014 年消费税的负面作用很大，支持税收乘数很大的估计", "ch67_abenomics",
           "不过他们说，2014 年消费税的负面作用很大，支持税收乘数很大的估计"),
          ("危机怎样在欧元区国家之间传开，主权债务与银行怎样互相拖累，是\\chref{ch:eurocrisis}的题目", "ch69_eurocrisis",
           "解释主权与银行之间的“厄运循环”"),
          ("危机怎样在欧元区国家之间传开", "ch69_eurocrisis", "追踪希腊、爱尔兰、葡萄牙、西班牙与意大利的危机机制"),
          ("\\chref{ch:rbc}讲过，结构向量自回归把几个序列放进一组联立的自回归，再用一条假定把冲击分开", "ch53_rbc",
           "放进一组联立的自回归，再用一条假定把冲击分开"),
          ("这些是\\chref{ch:eurocrisis}的题目", "ch69_eurocrisis", "追踪希腊、爱尔兰、葡萄牙、西班牙与意大利的危机机制"),
          ("疫情中美国的直接转移支付，是\\chref{ch:pandemic}的题目", "ch73_pandemic", "美国的直接转移支付"),
          (NEXT, "ch69_eurocrisis", "\\guidequestion{" + NEXT + "}")]
# the chapters this chapter names, with their files
LATER = {"ch:zlb": "ch66_zlb", "ch:budget": "ch50_budget", "ch:generaltheory": "ch32_generaltheory",
         "ch:consumption": "ch39_consumption", "ch:consensus": "ch55_consensus", "ch:labor": "ch57_labor",
         "ch:ratex": "ch48_ratex", "ch:abenomics": "ch67_abenomics", "ch:eurocrisis": "ch69_eurocrisis",
         "ch:pandemic": "ch73_pandemic", "ch:rbc": "ch53_rbc"}
# the chapters that point here
POINTERS = ("ch32_generaltheory", "ch39_consumption", "ch66_zlb", "ch69_eurocrisis", "ch73_pandemic", "ch80_evidence",
            "parts")
# the persons of this chapter with their dates: their first mention (as a person) gives them
PERSONS = (("罗戈夫", "罗戈夫（Kenneth S. Rogoff，1953 年生）"), ("萨默斯", "萨默斯（Lawrence H. Summers，1954 年生）"),
           ("布兰查德", "布兰查德（Olivier Blanchard，1948 年生）"), ("费尔德斯坦", "费尔德斯坦（Martin Feldstein，1939—2019）"),
           ("霍尔", "霍尔（Robert E. Hall，1943 年生）"), ("卡恩", "卡恩（Richard Kahn，1905—1989）"))


def book(F, Q):
    """Life dates and what other chapters tell."""
    t = tex_text()
    for words, ch in OTHER_LIVES:
        assert words in t and words in chapter(ch), (words, ch)
    has("loc_rogoff", "born Mar. 22, 1953"), has("loc_summers", "1954-11-30")
    has("loc_blanchard", "Blanchard, Olivier (1948-)"), has("loc_feldstein", "Feldstein, Martin S.")
    has("loc_feldstein_d", "1939-11-25"), has("loc_feldstein_e", "2019-06-11")
    has("loc_hall", "Hall, Robert E. (Robert Ernest), 1943-"), has("bnf_kahn", "Richard Ferdinand Kahn (1905-1989)")
    for here, ch, there_ in EVENTS:
        assert here in t, here
        assert there_ in chapter(ch), (ch, there_)
    named = set(re.findall(r"\\chref\{(ch:[^}]+)\}", t)) | set(re.findall(r"\\nameref\{(ch:[^}]+)\}", t))
    assert named == set(LATER), sorted(named ^ set(LATER))
    for label, ch in LATER.items():
        assert f"\\label{{{label}}}" in (ROOT / "zh" / f"{ch}.tex").read_text(encoding="utf-8"), (label, ch)
    for ch in POINTERS:
        assert re.search(r"\\(?:chref|ref|nameref)\{ch:multipliers\}", chapter(ch)), ch
    body = t[t.index("\\end{chapterguide}"):]
    for name, words in PERSONS:
        assert body.count(words) == 1, name
        first = re.search(name, body).start()
        assert first == body.index(words) + words.index(name), name          # the first mention gives the dates
    print(f"ok {len(OTHER_LIVES)} persons of other chapters, {len(EVENTS)} statements of other chapters, "
          f"{len(LATER)} other chapters named, {len(POINTERS)} chapters point here, {len(PERSONS)} persons first named "
          f"with their dates")


# the bibliography item of each document of the snapshot
ITEM_OF = {"cer_68": "christiano2010", "rr10_68": "reinhart2010", "ds12_68": "delong2012", "hap13_68": "herndon2013",
           "haptech_68": "ash2013", "rrerr_68": "reinhart2013", "rrpage_68": "reinhart2013b", "ec10_68": "ec2010",
           "ecp460_68": "boussard2012", "aa10_68": "alesina2010", "jt13_68": "jorda2013", "romer10_68": "romer2010",
           "erp14_68": "cea2014", "obr12_68": "obr2012", "obr13_68": "obr2013", "obr17_68": "obr2017",
           "obr26_68": "obr2026", "loc_reinhart68": "loc68"}
DATA_ITEMS = {"hapdata_68": "hap2013code"}
OWN = set(ITEM_OF.values()) | set(DATA_ITEMS.values())
# the works of other chapters' blocks this chapter cites
OTHERS = {"ameco50", "loc49", "loc57", "loc50", "loc39", "bnf32"}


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
    tail = f"印刷页码 = PDF 页码 {'+' if off > 0 else '−'} {abs(off)}" if off else "印刷页码与 PDF 页码相同"
    front = pages(src, r"front matter \(PDF p\. (\d+)\)")
    lead = f"不印页码的首页 PDF 第 {front} 页，" if front else ""
    return (f"{lead}第 {pages(src, r'p\. (\d+) \(PDF p\. \d+\)')} 页（PDF 第 {pages(src, r'p. \d+ \(PDF p. (\d+)\)')} 页；"
            f"{tail}）")


@lru_cache(maxsize=None)
def block() -> tuple[str, dict[str, str], dict[str, str]]:
    """The bibliography block of Chapter 68, its items and all items of the bibliography."""
    bib = (ROOT / "references_zh.tex").read_text(encoding="utf-8")
    start = bib.index("% ---- 第 68 章")
    following = re.search(r"^% ---- 第 \d+ 章", bib[start + 1:], re.MULTILINE)
    end = start + 1 + following.start() if following else bib.index("\\end{thebibliography}")
    text = bib[start:end]
    assert bib.index("% ---- 第 67 章") < start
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
                  "the reports of 2017 and 2026 name v3.0; those of 2012 and 2013 name no version", "'Reproduction is authorised provided the source is acknowledged'",
                  "No row quotes an e-mail address, a telephone number", "(row loc_reinhart) is bibliographic metadata"):
        assert words in lic, words
    assert "@" not in str(m)
    has("am_license", "Creative Commons Attribution 4.0 International (CC BY 4.0)")
    hm = load_snapshot(HAP)[1]
    text, items, allitems = block()
    assert FETCH in unescape(text)
    for n in ("multipliers\\_facts", "multipliers\\_hap", "multipliers\\_ameco", *(k.replace("_", "\\_") for k in REUSED)):
        assert n in text, n
    assert f"共 {len(items)} 条" in text
    assert set(items) == OWN, sorted(set(items) ^ OWN)
    for key in OWN - {"loc68", "hap2013code"}:
        assert "正文里的中文是本书的翻译" in items[key], key
    assert "BSD 2-clause" in items["hap2013code"] and "公有领域（17 U.S.C. § 105）" in items["cea2014"]
    for key in ("obr2012", "obr2013", "obr2017", "obr2026"):
        assert "开放政府许可" in items[key], key
    # every document is named by its URL and SHA-256
    for key, s in m["sources"].items():
        body = allitems[ITEM_OF[key]]
        assert unescape(s["url"]) in unescape(body), key
        assert s["sha256"] in body, key
    for doc, d in hm["documents"].items():
        body = items[DATA_ITEMS[doc]]
        assert unescape(d["url"]) in unescape(body) and d["sha256"] in body, doc
    # the pages of each work, as the snapshot's rows have them
    for src in (*OFFSETS, *UNNUMBERED):
        want = page_list(src)
        assert want in allitems[ITEM_OF[src]], (src, want)
    # the other chapters' items say what this chapter uses
    for item in OTHERS:
        assert "第 68 章另用" in allitems[item], item
    cited = {k.strip() for c in re.findall(r"\\cite\{([^}]+)\}", tex_text()) for k in c.split(",")}
    assert cited <= set(allitems), sorted(cited - set(allitems))
    own = set(items)
    others = cited - own
    assert others == OTHERS, sorted(others ^ OTHERS)
    assert own <= cited, sorted(own - cited)
    print(f"ok {len(cited)} works cited, {len(items)} in the bibliography block of Chapter 68")


MARKERS = {"本书的解读": 16, "本书的计算": 18, "本书的推导": 2, "本书的概括": 5, "本书的设定": 0, "本书的核对": 5}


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
                "指引说", "专栏说", "工作论文说", "稿子说", "辞说", "纪要说", "评估说", "检讨说", "问答说", "勘误说",
                "图注说", "回应说", "评论说明", "表里说"):
        assert bad not in t, bad
    # the book does not invent a reply for either side of a debate
    for bad in ("的一方可以说", "一方可以回应", "可以这样回应"):
        assert bad not in t, bad
    frame = re.compile(r"按[^，。；“”]{0,40}?的(?:说法|转述|解释|估计|叙述|描述|判断|概括|统计|数|记录|计算|整理|表|指数|数据库|定义|分类|综述|数据|区分|说明|模型|汇率|大事记|写法|日平均|月平均|口径|资产负债表|年表|模拟|设定|参数|预计)")
    for s in re.split(r"(?<=[。？！])|\n", re.sub(r"“[^”]*”", "“”", main_)):
        assert len(frame.findall(s)) <= 1, s
    # the two debates are left open, each side with its own reply
    part = main_[main_.index("\\section{争论}"):main_.index("\\section{今天还剩什么}")]
    part = part[:part.index("\\fig{mult_debt}")] if "\\fig{mult_debt}" in part else part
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
    for label in ("fig:mult_zlb", "fig:mult_debt"):
        assert f"\\figref{{{label}}}" in t, label
    # the symbols of Appendix B: no star; no e^{...}
    assert not re.findall(r"\^\{?\*", t) and "e^{" not in t
    # the key terms are bold with their English name at first use
    for term in ("\\textbf{财政乘数}（fiscal multiplier）", "\\textbf{边际消费倾向}（marginal propensity to consume）",
                 "\\textbf{临界乘数}（critical multiplier）", "\\textbf{叙事法}（narrative approach）",
                 "\\textbf{向量自回归}（vector autoregression）", "\\textbf{地区乘数}（local multiplier）"):
        assert t.count(term) == 1, term
    print("ok " + "，".join(f"{w_} {t.count(w_)}" for w_ in MARKERS))


def main() -> None:
    df = _rows()
    F, Y, Q = facts(), years(), quotes()
    check_readings(_own())
    check_text(df)
    check_data()
    example_zlb(F)
    example_critical(F)
    for part in (guide, opening, world, what, zlb, debt, threshold, identify, after, case, debate, sources_box, legacy,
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
