"""Chapter 74 (2021—2023 年通胀): every number and every quotation in zh/ch74_inflation21.tex.

    python3 checks/check_ch74.py

Inputs:
  inflation21_facts  quotations of the chapter's sources with their page: five FOMC statements (16 September 2020,
                     28 April, 3 November and 15 December 2021, 16 March 2022); the Summaries of Economic Projections
                     of March and December 2021; Powell's press conference of 15 December 2021; his Jackson Hole
                     speeches of 2021 and 2025; the ECB's press conference of 16 December 2021, its decisions of 21
                     July 2022 and its strategy release of 30 June 2025; the BCB's Inflation Report of March 2021; four
                     CBRT releases and its list of governors; three NBS pages on October 2021; Bernanke and
                     Blanchard (Hutchins Center WP 86, 2023); Benigno and Eggertsson (version of 29 October 2025);
                     Eggertsson and Kohn (Hutchins Center WP 87, 2023); a Library of Congress authority record.
                     data/fetch/inflation74.py fetches the documents and checks each quotation (a PDF's on its page)
  inflation21_series policy rates and consumer price inflation of 30 economies (BIS); the euro area's producer prices,
                     HICP, energy and core (Eurostat); the US PCE price indexes (BEA) (data/fetch/inflation21_series.py)
  stagnation_us      (Chapter 70) the 10-year Treasury and 10-year TIPS yields (H.15)
  oil_pinksheet      (Chapter 47) the World Bank's real price of crude oil
  zh/...             the statements of other chapters that this chapter repeats (EVENTS, told()); the chapters that
                     point here (POINTERS)

This script

1. reads the numbers of every row of inflation21_facts from its quotation by the rules of READINGS (or every figure,
   ALL) and compares them with the value column;
2. finds every “…” of the text among the renderings of TRANSLATIONS (the chapter has none);
3. checks each number of the text with said(): the phrase is in the text and each number is the value of a row, a
   number another chapter prints, a value of the data or a result of the book's examples; every Arabic number of the
   text must lie in a phrase said() read (coverage()); every chain a = b of plain arithmetic in the text's math holds
   (arithmetic());
4. checks the four examples (the forecast errors; Bernanke and Blanchard's simulation; Benigno and Eggertsson's
   threshold; the real rates of Turkey and Brazil), the data of the figures (figsrc/fig_ch74.py imports them from
   here), the life dates, what other chapters tell, the licences and the bibliography block;
5. lists the rows no "% 据:" anchor of the text names (common.anchors).

Set CH74_TEX to a scratch copy of the chapter to run the checks on it (mutation tests).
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

TEX = Path(os.environ.get("CH74_TEX", ROOT / "zh" / "ch74_inflation21.tex"))   # a scratch copy for mutation tests
GUIDE = "为什么几乎所有央行都晚了一步？"                                          # Chapter 73's last words
NEXT = "债务很高时，物价由谁决定？"                                              # Chapter 75's guide question
FETCH = "data/fetch/inflation74.py"
FETCH_SERIES = "data/fetch/inflation21_series.py"
SNAP = "inflation21_facts"
SERIES = "inflation21_series"
AREAS = ("US", "XM", "GB", "JP", "CA", "AU", "NZ", "NO", "SE", "CH", "KR", "BR", "MX", "CL", "CO", "PE", "CZ", "HU",
         "PL", "TR", "ZA", "IN", "ID", "RU", "IS", "IL", "TH", "PH", "MY", "CN")
MONTHS = {"January": 1, "February": 2, "March": 3, "April": 4, "May": 5, "June": 6, "July": 7, "August": 8,
          "September": 9, "October": 10, "November": 11, "December": 12, "Mar": 3, "Apr": 4, "Nov": 11,
          "A u g u s t": 8}


# ---------------------------------------------------------------------------------------------------
# Loaders
@lru_cache(maxsize=None)
def _rows() -> pd.DataFrame:
    df, m = load_snapshot(SNAP, dtype=str, keep_default_na=False)
    assert 74 in m["used_in"] and m["fetch"] == FETCH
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
# The data: the BIS, Eurostat and the BEA; the H.15 yields (Chapter 70); the Pink Sheet (Chapter 47)
@lru_cache(maxsize=None)
def _series() -> pd.DataFrame:
    df, m = load_snapshot(SERIES)
    assert 74 in m["used_in"] and m["fetch"] == FETCH_SERIES and m["retrieved"] == "2026-12-17"
    assert "@" not in str(m)
    for words in ("policy_rate (WS_CBPOL M.<area>, central bank policy rate, per cent, end of month",
                  "the midpoint of the target range of the federal funds rate",
                  "the deposit facility rate from 18 September 2024, as the BIS splices them",
                  "cpi_yoy (WS_LONG_CPI M.<area>.771, consumer prices, year-on-year change, per cent",
                  "Australia and New Zealand publish quarterly",
                  "ppi_dom (sts_inppd_m, PRC_PRR_DOM, B-E36, NSA, PCH_SM", "hicp (prc_hicp_manr, CP00, RCH_A",
                  "hicp_energy (NRG)", "hicp_core (TOT_X_NRG_FOOD: overall index excluding energy, food, alcohol and "
                  "tobacco)", "pce_price (DPCERG, PCE Fisher price index, 2017 = 100, table 2.8.4 line 1)",
                  "pce_core (DPCCRG, PCE excluding food and energy, table 2.8.4 line 25)"):
        assert words in m["series"], words
    for words in ("The use of the statistics is unrestricted", "the translation is not an official BIS translation",
                  "the caption of fig:infl_world says so", "is authorised provided the source is acknowledged",
                  "may be used or reproduced without specific permission"):
        assert words in m["license"], words
    for words in ("(July 2021: 4.4 and 3.8) differ from those Powell gave in August 2021 (4.2 and 3.6)",
                  "China's policy rate (the seven-day reverse repo rate as the BIS gives it) was not raised in "
                  "2021-2024", "Eurostat to 2025-12 (HICP) and 2026-10 (producer prices)"):
        assert words in m["notes"], words
    assert set(m["documents"]) == {"cbpol.csv", "long_cpi.csv", "sts_inppd_m.json", "prc_hicp_manr.json",
                                   "NipaDataM.txt", "SeriesRegister.txt"}
    return df


def _series_meta() -> dict:
    return load_snapshot(SERIES)[1]


def series(name: str, country: str = "US") -> pd.Series:
    d = _series()
    s = d[(d["series"] == name) & (d["country"] == country)].set_index("period")["value"].astype(float)
    assert len(s) and s.index.is_unique, (name, country)
    return s


def cpi(c: str) -> pd.Series:
    return series("cpi_yoy", c)


def rate(c: str) -> pd.Series:
    return series("policy_rate", c)


def ea(name: str) -> pd.Series:
    return series(name, "EA20")


def first_hike(c: str, start: str = "2021-01") -> str | None:
    """The first month from `start` whose end-of-month policy rate is above the month before's."""
    r = rate(c)
    for prev, m_ in zip(r.index, r.index[1:]):
        if m_ >= start and r[m_] > r[prev]:
            return m_
    return None


def peak(c: str) -> float:
    """The highest year-on-year consumer price inflation in 2021-2024."""
    return cpi(c).loc["2021-01":"2024-12"].max()


def yoy(name: str, m_: str) -> float:
    """The year-on-year change of a BEA price index in month m_, per cent."""
    s = series(name)
    y, k = m_.split("-")
    return 100 * (s[m_] / s[f"{int(y) - 1}-{k}"] - 1)


def yoy_series(name: str) -> pd.Series:
    s = series(name)
    return pd.Series({m_: yoy(name, m_) for m_ in s.index if f"{int(m_[:4]) - 1}{m_[4:]}" in s.index})


def q4q4(name: str, year: int) -> float:
    """Fourth quarter over fourth quarter, the quarters as means of the monthly index (the SEP's measure)."""
    s = series(name)
    q = lambda y: s[[f"{y}-10", f"{y}-11", f"{y}-12"]].mean()
    return 100 * (q(year) / q(year - 1) - 1)


@lru_cache(maxsize=None)
def h15() -> pd.DataFrame:
    df, m = load_snapshot("stagnation_us")
    assert 74 in m["used_in"] and 70 in m["used_in"] and m["fetch"] == "data/fetch/stagnation70.py"
    assert "tips10: RIFLGFCY10_XII_N.M, the 10-year inflation-indexed Treasury constant maturity yield" in m["series"]
    d = df.set_index("month")
    return d.assign(breakeven=d["gs10"] - d["tips10"])


def oil(year: int) -> float:
    df, m = load_snapshot("oil_pinksheet")
    assert 74 in m["used_in"] and 47 in m["used_in"] and m["fetch"] == "data/fetch/oil47.py"
    assert "real 2010 US dollars" in m["series"]
    return float(df.set_index("year").loc[year, "crude_real"])


def check_data() -> None:
    for c in AREAS:
        p, r = cpi(c), rate(c)
        assert p.index[0] == "2019-01" and r.index[0] == "2019-01", c
        assert p.index[-1] in ("2026-09", "2026-10") and r.index[-1] == ("2026-09" if c == "IN" else "2026-11"), c
        assert list(p.index) == sorted(p.index) and list(r.index) == sorted(r.index), c
    assert cpi("US").index[-1] == "2026-09" and cpi("XM").index[-1] == "2026-10" and cpi("BR").index[-1] == "2026-10"
    assert set(_series()["country"]) == set(AREAS) | {"EA20"}
    for name in ("hicp", "hicp_energy", "hicp_core"):
        s = ea(name)
        assert s.index[0] == "2019-01" and s.index[-1] == "2025-12" and len(s) == 84, name
    p = ea("ppi_dom")
    assert p.index[0] == "2019-01" and p.index[-1] == "2026-10"
    for name in ("pce_price", "pce_core"):
        s = series(name)
        assert s.index[0] == "2019-01" and s.index[-1] == "2026-10" and len(s) == 94, name
    # Australia and New Zealand repeat each quarter's value
    for c in ("AU", "NZ"):
        s = cpi(c).loc["2021-01":"2024-12"]
        assert all(s.iloc[i] == s.iloc[i + 1] == s.iloc[i + 2] for i in range(0, len(s), 3)), c
    # China's policy rate was not raised
    assert first_hike("CN") is None and rate("CN").loc["2021-01":"2024-12"].diff().max() <= 0
    h = h15()
    assert h.index[-1] == "2026-11" and not h.loc["2019-01":, "breakeven"].isna().any()
    print(f"ok the data: {len(AREAS)} economies, consumer prices to {cpi('XM').index[-1]}, policy rates to "
          f"{rate('US').index[-1]}, HICP to {ea('hicp').index[-1]}, PCE to {series('pce_price').index[-1]}")


# ---------------------------------------------------------------------------------------------------
# 1. Readings of the quotations
FIGURES = re.compile(r"((?<![\w)%.,])[-−])?(\d[\d,]*(?:\.\d+)?|\.\d+)")


def figure(s: str) -> float:
    """'7,170', '.27', '-0.4', '−0.75' and full-width digits."""
    return float(unicodedata.normalize("NFKC", s).replace(",", "").replace("−", "-"))


def mixed(w: str) -> float:
    """'4-1/2' -> 4.5."""
    whole, frac = w.split("-")
    a, b = frac.split("/")
    return int(whole) + int(a) / int(b)


HOW = {"num": figure,
       "mixed": mixed,
       "spaced": lambda w: float(w.replace(" ", ""))}                  # the spaced letters of a title page
# id -> [(phrase, how)], in order. A phrase 'context|word' is searched from the end of the previous match and read from
# `word`. The rows that neither READINGS nor ALL names read nothing.
READINGS: dict[str, list[tuple[str, str]]] = {
    'bb_45': [('about |4-1/2', 'mixed')],
    'be_sig': [('at the |1', 'num'), (',|5', 'num'), ('and |10', 'num')],
    'ek_no': [('# |87', 'num'), ('A u g u s t |2 0 2 3', 'spaced')],
    'be_wald': [('= |1', 'num')],
}
# the rows that read every figure they print
ALL = ('bcb_mtg', 'bcb_hike', 'bcb_focus', 'bcb_upper', 'bcb_swift', 'sep3_pce', 'sep3_ff', 'sep3_u', 'sep12_pce',
       'sep12_ff', 'sep12_u', 'f20_guid', 'f20_date', 'f20_kashkari', 'f21n_taper', 'f21n_date', 'f21d_exceed',
       'f21d_taper', 'f22_raise', 'f22_bullard', 'jh21_title', 'jh21_42', 'jh21_dur1', 'jh21_08', 'jh21_19',
       'jh21_1950s', 'jh21_70s1', 'pc_like', 'pc_53', 'pc_09', 'ecb_date', 'ecb_49', 'ecb_ease', 'ecb_unlikely',
       'ecb22_50', 'ecb22_rates', 'ecb25_title', 'ecb25_sym', 'ecb25_2030', 'ecb25_reviews', 'tr13_date', 'tr13_hike',
       'tr16_date', 'tr16_hold', 'tr59_date', 'tr59_cut', 'tr23_date', 'tr23_hike', 'tr23_5', 'trgov_list', 'nbs_ppi',
       'nbs_means', 'nbs_cons', 'nbs_fuel', 'nbs_coal', 'nbs_cpi', 'nbs_pork', 'nbs_fuelcpi', 'jd_name', 'jd_8',
       'jd_core', 'jd_coal', 'bb_title', 'bb_given', 'bb_failed', 'bb_arra', 'bb_june', 'bb_nonlin', 'bb_eq3',
       'bb_eq4', 'bb_eq5', 'bb_eq6', 'bb_anchor', 'bb_perm', 'bb_weak', 'bb_006', 'bb_strong', 'bb_034', 'bb_1990',
       'bb_2019', 'bb_vu1', 'bb_energy2', 'bb_short', 'bb_small', 'bb_initial', 'bb_12', 'bb_minority', 'be_title',
       'be_date', 'be_unity', 'be_beveridge', 'be_tab1_2020s', 'be_tab1_70s', 'be_tab1_60s', 'be_tab1_def', 'be_bb',
       'be_sample', 'be_demean', 'be_h0', 'be_band', 'be_restricted', 'be_tab4_lag', 'be_tab4_th', 'be_tab4_d',
       'be_tab4_c', 'be_tab4_obs', 'be_tab4_sup', 'be_slope', 'be_supply', 'be_thetabar', 'be_216', 'be_5',
       'be_2020fw', 'be_45', 'be_70', 'be_017', 'ek_title', 'ek_15', 'ek_fg', 'ek_stress', 'ek_march22', 'ek_fn1',
       'ek_anchored', 'ek_nov22', 'jh25_title', 'jh25_40', 'jh25_like', 'jh25_525', 'jh25_nothing', 'jh25_third',
       'jh25_2012', 'loc_lagarde', 'loc_lagarde_src', 'loc_erkan', 'loc_erkan_src', 'loc_erkan_diss')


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


N_QUOTED = 140
# printed page = PDF page + offset; the working papers' first pages are unnumbered
OFFSETS = {"sep2103_74": 0, "sep2112_74": 0, "pc2112_74": 0, "bcb2103_74": 6, "bb23_74": -1, "be25_74": -1,
           "ek23_74": -1}
WEB = ("fed200916_74", "fed210428_74", "fed211103_74", "fed211215_74", "fed220316_74", "jh21_74", "jh25_74",
       "ecb211216_74", "ecb220721_74", "ecb250630_74", "tcmb2113_74", "tcmb2116_74", "tcmb2159_74", "tcmb2322_74",
       "tcmbgov_74", "nbsppi_74", "nbscpi_74", "nbsjd_74")
RECORDS = {"loc_lagarde74": "authority record", "loc_erkan74": "authority record"}
SPECIAL = {"bb23_74": "abstract (PDF p. 1)", "be25_74": "abstract (PDF p. 1)", "ek23_74": "abstract (PDF p. 1)"}


def check_readings(df: pd.DataFrame) -> None:
    src = meta()["sources"]
    n = 0
    for r in df.itertuples():
        assert r.quote, f"{r.id}: no quotation"
        assert "@" not in r.quote + r.note, f"{r.id}: an e-mail address"
        for bad in ("We thank", "wish to thank", "would like to thank", "grateful", "Tel.", "Fax", "Phone",
                    "Acknowledg", "ACKNOWLEDG", "Contact", "CONTACT", "email", "e-mail", "Email", "Department of Econ",
                    "University of", "Correspondence", "Reprint", "reprint", "Corresponding", "Sonnemann",
                    "Hacı Bayram", "media@", "donor", "funding", "Brookings gratefully"):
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
        g = re.fullmatch(r"p\. (\d+) \(PDF p\. (\d+)\)", r.juan)
        assert g, (r.id, r.juan)
        printed, pdf = int(g.group(1)), int(g.group(2))
        assert printed == pdf + OFFSETS[r.file], (r.id, r.juan)
        assert r.file not in SPECIAL or pdf >= 2, r.id                      # PDF page 1 is the unnumbered abstract
    # the versions
    for key, words in (("fed200916_74", "September 16, 2020"), ("fed210428_74", "April 28, 2021"),
                       ("fed211103_74", "November 3, 2021 (the page prints 'November 03, 2021')"),
                       ("fed211215_74", "December 15, 2021"), ("fed220316_74", "March 16, 2022"),
                       ("sep2103_74", "released March 17, 2021, for the FOMC meeting of March 16-17, 2021"),
                       ("sep2103_74", "(PDF, 17 pages; printed page 'Page N of 17' = PDF page N; Table 1 on PDF page 2)"),
                       ("sep2112_74", "released December 15, 2021, for the FOMC meeting of December 14-15, 2021"),
                       ("pc2112_74", "December 15, 2021' (PDF, 31 pages; printed page 'Page N of 31' = PDF page N)"),
                       ("jh21_74", "'Monetary Policy in the Time of COVID'"), ("jh21_74", "August 27, 2021"),
                       ("jh25_74", "'Monetary Policy and the Fed's Framework Review'"), ("jh25_74", "August 22, 2025"),
                       ("ecb211216_74", "16 December 2021"), ("ecb220721_74", "'Monetary policy decisions', 21 July 2022"),
                       ("ecb250630_74", "30 June 2025"),
                       ("bcb2103_74", "Inflation Report, March 2021, the executive summary (PDF, 3 pages; printed page "
                                      "= PDF page + 6)"),
                       ("tcmb2113_74", "No. 2021-13, 18 March 2021"), ("tcmb2116_74", "No. 2021-16, 15 April 2021"),
                       ("tcmb2159_74", "No. 2021-59, 16 December 2021"), ("tcmb2322_74", "No. 2023-22, 22 June 2023"),
                       ("tcmbgov_74", "'Governors'"), ("nbsppi_74", "2021 年 11 月 10 日"), ("nbscpi_74", "2021 年 11 月 10 日"),
                       ("nbsjd_74", "the page prints 2021/11/10 09:30"),
                       ("bb23_74", "Hutchins Center Working Paper #86, June 2023"),
                       ("bb23_74", "printed page = PDF page - 1 from PDF page 2"),
                       ("be25_74", "version of October 29, 2025"), ("be25_74", "printed page = PDF page - 1 from PDF page 2"),
                       ("ek23_74", "Hutchins Center Working Paper #87, August 2023"),
                       ("ek23_74", "printed page = PDF page - 1 from PDF page 2"),
                       ("loc_lagarde74", "'Lagarde, Christine, 1956-' (no2010070544)"),
                       ("loc_erkan74", "'Erkan, Hafize Gaye, 1979-' (no2006052063)")):
        assert words in version(key), (key, words)
    print(f"ok {len(df)} rows; {len(READINGS)} read by rules, {len(ALL)} read whole")


# ---------------------------------------------------------------------------------------------------
# 2. The quotations of the text: each “…” is a rendering of words of rows (the chapter has none)
TRANSLATIONS: dict[str, tuple[str, ...]] = {}
KEYWORDS: dict[str, list[str]] = {}


def tex_text() -> str:
    return "\n".join(l for l in TEX.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("%"))


def text_quotations() -> list[str]:
    """The “…” of the text; the chapter's question is in the guide, ends the opening and opens the last section, and
    the last words are Chapter 75's question."""
    t = tex_text().rstrip()
    assert t.endswith(NEXT), "the last words are not Chapter 75's question"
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


N_CHAINS = 10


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
def bb_path(alpha: float, delta: float, gamma: float, periods: int = 2000) -> dict:
    """Equations 3-6 of Bernanke and Blanchard with x = z_w = 0 and z_p up by one unit for good in period 1, from a
    steady state with everything 0: inflation, expected inflation and pi^L by period (period 1 first)."""
    pi_prev, surprise_prev, piL_prev = 0.0, 0.0, 0.0
    pis, exps, piLs = [], [], []
    for t in range(1, periods + 1):
        piL = gamma * piL_prev + (1 - gamma) * pi_prev                     # equation 6
        e = delta * piL + (1 - delta) * pi_prev                             # equation 5: p^e - p(-1)
        wage = e + alpha * surprise_prev                                    # equation 3 with x = z_w = 0
        pi = wage + (1.0 if t == 1 else 0.0)                                # equation 4: z_p - z_p(-1)
        pis.append(pi), exps.append(e), piLs.append(piL)
        pi_prev, surprise_prev, piL_prev = pi, pi - e, piL
    return {"pi": np.array(pis), "expected": np.array(exps), "piL": np.array(piLs)}


WEAK, STRONG = (0.2, 0.9, 0.95), (0.6, 0.7, 0.9)


def example_forecast(F) -> None:
    """The forecast errors of the Summaries of Economic Projections."""
    has("sep_q4", "fourth quarter of the previous year to the fourth quarter")
    has("sep_end", "at the end of the specified calendar year")
    has("sep12_date", "December 15, 2021")
    a21, a22 = q4q4("pce_price", 2021), q4q4("pce_price", 2022)
    said("PCE 价格指数这样算，2021 年涨了 5.7\\%，2022 年涨了 6.1\\%（本书的计算）", 2021, a21, 2022, a22)
    us = rate("US")
    said("联邦基金利率目标区间的中点 2022 年底是 4.375\\%", 2022, us["2022-12"])
    said("（1）2021 年 3 月对 2021 年通胀的中位预测差了多少？", 1, 2021, 3, 2021)
    said("（2）2021 年 12 月对 2022 年的通胀与利率呢？", 2, 2021, 12, 2022)
    said("（3）实际的数落在与会者预测的范围里吗？", 3)
    m3, m12, f12 = F["sep3_pce"][0], F["sep12_pce"][1], F["sep12_ff"][1]
    said("（1）中位预测是 2.4\\%，差$5.7-2.4=3.3$个百分点（本书的计算）", 1, m3, a21, m3, a21 - m3)
    said("（2）通胀差$6.1-2.6=3.5$个百分点；利率差$4.375-0.9\\approx3.5$个百分点（本书的计算）", 2, a22, m12, a22 - m12,
         us["2022-12"], f12, us["2022-12"] - f12)
    # the ranges: March 2021 for 2021 (2.1-2.6); December 2021 for 2022 (2.0-3.2; the rate 0.4-1.1)
    r21, r22, rf22 = F["sep3_pce"][11:13], F["sep12_pce"][16:18], F["sep12_ff"][15:17]
    assert r21 == [2.1, 2.6] and r22 == [2.0, 3.2] and rf22 == [0.4, 1.1]
    said("（3）2021 年 3 月，对 2021 年通胀最高的预测是 2.6\\%", 3, 2021, 3, 2021, r21[1])
    said("2021 年 12 月，对 2022 年通胀最高的预测是 3.2\\%，利率最高的是 1.1\\%", 2021, 12, 2022, r22[1], rf22[1])
    assert a21 > r21[1] and a22 > r22[1] and us["2022-12"] > rf22[1]                # all outside every projection
    say("实际的数都在所有与会者的预测之外（本书的核对）")
    print(f"ok the forecasts: PCE {a21:.2f} and {a22:.2f} (Q4/Q4) against medians {m3} and {m12}; the rate "
          f"{us['2022-12']} against {f12}")


def example_feedback(F) -> None:
    """Bernanke and Blanchard's simulation of a permanent price shock, weak and strong feedback."""
    has("bb_perm", "rises permanently by one unit in period 1"), has("bb_beta", "would not affect these simulations")
    assert tuple(F["bb_weak"]) == WEAK and tuple(F["bb_strong"]) == STRONG
    said("从稳态出发，价格冲击$z_p$在第 1 期永久地升 1 个单位", F["bb_perm"][0], F["bb_perm"][0])
    said("$x$与$z_w$都取 0（本书的设定）", 0)
    said("他们算了两组参数：弱反馈$\\alpha=0.2$、$\\delta=0.9$、$\\gamma=0.95$，强反馈$\\alpha=0.6$、$\\delta=0.7$、"
         "$\\gamma=0.9$", *WEAK, *STRONG)
    said("（1）两种情形下，第 1、2 期的通胀各是多少？（2）长期呢？", 1, 1, 2, 2)
    w, s = bb_path(*WEAK), bb_path(*STRONG)
    assert w["pi"][0] == s["pi"][0] == 1 and w["expected"][0] == 0
    said("（1）第 1 期，此前一切为 0，预期与追补都是 0，通胀就是冲击本身，等于 1（本书的计算）", 1, 1, 0, 0, w["pi"][0])
    said("第 2 期，$\\pi^{L}=(1-\\gamma)\\times1$，预期通胀$=\\delta\\pi^{L}+(1-\\delta)\\times1$，追补$=\\alpha\\times(1-0)$"
         "（本书的推导）", 2, 1, 1, 1, 1, 1, 0)
    for (a, d, g), p, words in ((WEAK, w, "弱反馈：$\\pi^{L}=0.05$，预期$=0.045+0.1=0.145$，通胀$=0.145+0.2=0.345$（本书的计算）"),
                                (STRONG, s, "强反馈：$\\pi^{L}=0.1$，预期$=0.07+0.3=0.37$，通胀$=0.37+0.6=0.97$（本书的计算）")):
        piL, e2, pi2 = p["piL"][1], p["expected"][1], p["pi"][1]
        assert abs(piL - (1 - g)) < 1e-12 and abs(e2 - (d * piL + (1 - d))) < 1e-12 and abs(pi2 - (e2 + a)) < 1e-12
        said(words, piL, d * piL, 1 - d, e2, e2, a, pi2)
    lw, ls = w["pi"][-1], s["pi"][-1]
    for p in (w, s):                                                     # converged: inflation and pi^L agree
        assert abs(p["pi"][-1] - p["pi"][-2]) < 1e-12 and abs(p["pi"][-1] - p["piL"][-1]) < 1e-9
    said("（2）逐期算下去，通胀停在$\\pi^{L}$的极限上，弱反馈约 0.069，强反馈约 0.342（本书的计算）", 2, lw, ls)
    said("他们写的是 0.06 与 0.34", F["bb_006"][0], F["bb_034"][0])
    assert lw < 0.1 and 0.3 < ls < 0.37                                   # almost gone; about a third stays
    say("弱反馈下冲击几乎全部消退，强反馈下要很久，且留下约三分之一（本书的解读）")
    # they print 0.06 and 0.34: the first two decimals of 0.069 and 0.342
    assert math.floor(lw * 100) / 100 == F["bb_006"][0] and math.floor(ls * 100) / 100 == F["bb_034"][0]
    said("本书按他们的方程算出 0.069 与 0.342，他们写 0.06 与 0.34", lw, ls, F["bb_006"][0], F["bb_034"][0])
    print(f"ok the simulation: period 2 {w['pi'][1]:.3f} and {s['pi'][1]:.3f}; long run {lw:.4f} and {ls:.4f}")


def be_values(F) -> dict:
    c, b, d = F["be_tab4_c"][3], F["be_tab4_th"][3], F["be_tab4_d"][2]
    slope = F["be_slope"][4]
    assert round(b + d, 4) == slope and F["be_slope"][2:4] == [b, d]
    lnbar = -c / b
    return {"c": c, "b": b, "d": d, "slope": slope, "lnbar": lnbar, "bar": math.exp(lnbar),
            "at1": 2 + c, "at2": 2 + c + slope * math.log(2)}


def example_be(F) -> None:
    """Benigno and Eggertsson's short-sample estimate, the other terms at 0."""
    v = be_values(F)
    has("be_tab4_obs", "260 66 260 66")                                    # column (4) is the short sample: 66 quarters
    said("$\\ln\\theta$的系数门槛以下是 0.5027，门槛以上多出 4.9959，常数项是 0.1646", v["b"], v["d"], v["c"])
    said("门槛以上的斜率是两者之和 5.4986", v["slope"])
    said("滞后的通胀、预期与供给冲击都取 0（本书的设定）", 0)
    said("（1）$\\theta$多大时通胀恰好是 2\\%？（2）$\\theta=1$与$\\theta=2$时呢？", 1, 2, 2, 1, 2)
    said("（1）门槛以下，$0.1646+0.5027\\ln\\theta=0$，$\\ln\\theta\\approx-0.327$，$\\theta\\approx0.721$（本书的计算）", 1,
         v["c"], v["b"], 0, v["lnbar"], v["bar"])
    said("他们得到的是 0.7208", F["be_thetabar"][1])
    assert round(v["bar"], 4) == F["be_thetabar"][1]
    said("（2）$\\theta=1$时$\\ln\\theta=0$，通胀是$2\\%+0.1646\\%\\approx2.16\\%$（本书的计算）", 2, 1, 0, 2, v["c"], v["at1"])
    said("$\\theta=2$时越过门槛，$0.1646+5.4986\\ln2\\approx3.98$，通胀约 6.0\\%（本书的计算）", 2, v["c"], v["slope"], 2,
         v["at2"] - 2, v["at2"])
    b216, b5 = F["be_216"], F["be_5"]
    said("他们说，$\\theta$从 0.7208 升到 1，通胀只从 2\\% 升到 2.16\\%", b216[0], b216[2], b216[1], b216[4])
    said("$\\theta$从 1 翻倍到 2，通胀大约升到 5\\% 以上", b5[0], b5[1], b5[3])
    assert round(v["at1"], 2) == b216[4] and v["at2"] > b5[3]
    has("be_5", "roughly above 5%")
    # ten times: the slope above the threshold against below it
    assert 10 < v["slope"] / v["b"] < 11
    has("be_factor", "by a factor of ten in the short sample")
    say("同样多的紧张，门槛两边的代价差了约十倍（本书的解读）")
    print(f"ok Benigno and Eggertsson: theta-bar {v['bar']:.4f}; inflation {v['at1']:.4f} at 1 and {v['at2']:.4f} at 2")


def real(i: float, p: float) -> float:
    return (1 + i / 100) / (1 + p / 100) - 1


def example_real(F) -> None:
    """Fisher's relation with this month's inflation for expected inflation."""
    tr, br = rate("TR"), rate("BR")
    ptr, pbr = cpi("TR"), cpi("BR")
    ones("$1+r=(1+i)/(1+\\pi)$")
    said("（1）2022 年 10 月，土耳其的政策利率是 10.5\\%，通胀是 85.5\\%，实际利率是多少？", 1, 2022, 10, tr["2022-10"],
         ptr["2022-10"])
    said("（2）2023 年 6 月，巴西的政策利率是 13.75\\%，通胀是 3.2\\%，实际利率呢？", 2, 2023, 6, br["2023-06"],
         pbr["2023-06"])
    rt = real(10.5, 85.5)
    said("（1）$1.105/1.855-1\\approx-40.4\\%$（本书的计算）", 1, 1.105, 1.855, 1, 100 * rt)
    assert abs(real(tr["2022-10"], ptr["2022-10"]) - rt) < 0.0005
    said("用近似式$i-\\pi$算是$-75.0\\%$", 10.5 - 85.5)
    rb = real(13.75, 3.2)
    said("（2）$1.1375/1.032-1\\approx10.2\\%$（本书的计算）", 2, 1.1375, 1.032, 1, 100 * rb)
    assert rb > 0 > rt and abs(rt) > 0.35
    say("一个是存一年钱亏掉四成购买力，一个是实打实的正利率（本书的解读）")
    print(f"ok the real rates: Turkey {100 * rt:.1f}%, Brazil {100 * rb:.1f}%")


# ---------------------------------------------------------------------------------------------------
# 5. The text, section by section
def guide(F, Y, Q):
    said("\\chapter{2021—2023 年通胀}", F["be_tab1_2020s"][1], F["be_tab1_2020s"][2])
    said("用伯南克与布兰查德（2023）的框架", F["bb_june"][0])
    said("概括美联储与欧洲央行 2025 年框架评估的结论", F["jh25_title"][1])
    assert F["ecb25_title"][1] == F["jh25_title"][1] == 2025


def hikes_by(month_: str) -> list[str]:
    """The economies whose policy rate rose in 2021 or later, by the end of month_."""
    return [c for c in AREAS if (first_hike(c) or "9999") <= month_]


def opening(F, Y, Q):
    said("2021 年 3 月 17 日是星期三（本书的核对）", F["bcb_mtg"][3], month("bcb_mtg", "March"), F["bcb_mtg"][2])
    assert dt.date(2021, 3, 17).weekday() == 2
    said("巴西央行的货币政策委员会（Copom）开完第 237 次会议", F["bcb_mtg"][0])
    said("把基准利率 Selic 提高 0.75 个百分点，到年利率 2.75\\%", *F["bcb_hike"])
    has("bcb_hike", "unanimously"), has("bcb_ceased", "ceased to prescribe an extraordinary stimulus")
    has("bcb_gdp", "rose above target at the relevant horizon for monetary policy")
    said("调得快一些，可以减少 2021 年完不成通胀目标的可能", F["bcb_swift"][0])
    assert rate("BR")["2021-03"] == F["bcb_hike"][1]
    say("同一天，美联储制定货币政策的联邦公开市场委员会（FOMC）也开完了会", "按国际清算银行的数据，美国的政策利率仍贴着零")
    assert rate("US")["2021-03"] == 0.125
    said("那天美联储主席鲍威尔（Jerome H. Powell，1953 年生）在记者会上说",
         *told("ch63_minsky", "鲍威尔（Jerome H. Powell，1953 年生）"))
    has("sep3_date", "March 17, 2021")
    said("这一次，联邦基金利率的中位预测到 2023 年底都是 0.1\\%", 2023, F["sep3_ff"][2])
    assert F["sep3_ff"][:3] == [0.1, 0.1, 0.1]
    say("也就是说，至少一半的与会者预计三年里都不加息（本书的解读）")
    said("第二天是 3 月 18 日", month("tr13_date", "March"), F["tr13_date"][2])
    said("土耳其央行把政策利率从 17\\% 提高到 19\\%", *F["tr13_hike"])
    assert rate("TR")["2021-02"] == 17 and rate("TR")["2021-03"] == 19
    has("tr13_hike", "one-week repo auction rate"), has("tr13_front", "front-loaded and strong")
    has("tr13_agbal", "Naci Ağbal (Governor)"), has("tr16_kav", "Şahap Kavcıoğlu (Governor)")
    said("到 4 月 15 日的下一次会议", month("tr16_date", "April"), F["tr16_date"][2])
    said("利率维持 19\\%", F["tr16_hold"][0])
    br, us, tr = cpi("BR"), cpi("US"), cpi("TR")
    assert br.loc["2021-01":"2024-12"].idxmax() == "2022-04" and us.loc["2021-01":"2024-12"].idxmax() == "2022-06"
    assert tr.loc["2021-01":"2024-12"].idxmax() == "2022-10"
    said("巴西的消费物价同比涨幅 2022 年 4 月见顶，是 12.1\\%", 2022, 4, peak("BR"))
    said("到 2023 年 6 月，它已降到 3.2\\%", 2023, 6, br["2023-06"])
    said("美国的高峰在 2022 年 6 月，是 9.1\\%", 2022, 6, peak("US"))
    said("土耳其 2022 年 10 月到了 85.5\\%", 2022, 10, peak("TR"))
    said("美联储一年后的 3 月才第一次加息（本书的核对）", 3)
    assert first_hike("US") == "2022-03"
    before = hikes_by("2022-02")
    said("在那以前，本书选取的 30 个经济体里，已有 16 个在 2021 年以来加过息（本书的计算）", len(AREAS), len(before), 2021)
    assert "/M." + "+".join(AREAS) + "?" in _series_meta()["documents"]["cbpol.csv"]["url"]   # the book's 30, not the BIS's all
    said("伯南克（Ben Bernanke，1953— ）与布兰查德（Olivier Blanchard，1948 年生）",
         *told("ch28_depressionus", "伯南克（Ben Bernanke，1953— ）"),
         *told("ch57_labor", "布兰查德（Olivier Blanchard，1948 年生）"))
    said("都没有预见到 2021 年开始的通胀猛涨", F["bb_failed"][0])
    has("bb_failed", "failed to predict", "were accordingly slow to react")
    early = hikes_by("2021-06")
    said("到 2021 年 6 月底加过息的只有 7 个，多数央行是在那以后才动手的（本书的概括）", 2021, 6, len(early))
    later = [c for c in AREAS if first_hike(c) is not None and first_hike(c) > "2021-06"]
    assert len(later) > len(AREAS) / 2 and len(later) + len(early) == len(AREAS) - 1   # China alone did not raise


def world(F, Y, Q):
    peaks = {c: peak(c) for c in AREAS}
    over5 = [c for c, v in peaks.items() if v > 5]
    over8 = [c for c, v in peaks.items() if v > 8]
    said("2021—2024 年里，这 30 个经济体中有 26 个的消费物价同比涨幅一度超过 5\\%（本书的计算）", 2021, 2024, len(AREAS),
         len(over5), 5)
    said("其中 17 个超过 8\\%（本书的计算）", len(over8), 8)
    xm, gb = cpi("XM"), cpi("GB")
    assert xm.loc["2021-01":"2024-12"].idxmax() == "2022-10"
    said("欧元区 2022 年 10 月最高，是 10.6\\%；英国同月是 11.1\\%", 2022, 10, peaks["XM"], gb["2022-10"])
    said("没超过 5\\% 的只有瑞士、中国、日本与马来西亚（本书的核对）", 5)
    assert sorted(set(AREAS) - set(over5)) == ["CH", "CN", "JP", "MY"]
    said("日本最高 4.4\\%，中国最高 2.8\\%", peaks["JP"], peaks["CN"])
    said("美国最常用的三个价格指数，是 BLS 的 CPI、BEA 的个人消费支出（PCE）价格指数与 GDP 平减指数",
         *told("ch03_prices", "美国最常用的三个价格指数，是 BLS 的 CPI、BEA 的个人消费支出（PCE）价格指数与 GDP 平减指数"))
    said("FOMC 2012 年说，按个人消费支出价格指数的年变化计，2\\% 的通胀与联邦储备的法定使命在长期里最为一致",
         *told("ch55_consensus", "2012 年 1 月 25 日，联邦公开市场委员会")[:1],
         *told("ch55_consensus", "按个人消费支出价格指数的年变化计，2\\% 的通胀与联邦储备的法定使命在长期里最为一致"))
    say("去掉波动大的食品与能源，剩下部分的涨幅叫\\textbf{核心通胀}（core inflation）（本书的解读）")
    p, c = yoy_series("pce_price"), yoy_series("pce_core")
    assert p.idxmax() == "2022-06" and c.idxmax() == "2022-09"
    said("PCE 价格指数的同比涨幅 2022 年 6 月最高，是 7.2\\%（本书的计算）", 2022, 6, p.max())
    said("核心 PCE 同年 9 月最高，是 5.6\\%（本书的计算）", 9, c.max())
    said("储蓄率一度升到 31.8\\%", *told("ch73_pandemic", "储蓄率一度升到 31.8\\%"))
    say("需求回来得快，家庭手里也有钱。")
    said("疫情时期三个财政方案的账面成本约为《2009 年美国复苏与再投资法》的 4.5 倍", 2009, F["bb_45"][0])
    has("bb_45", "three covid-era fiscal packages", "American Recovery and Reinvestment Act")
    assert told("ch68_multipliers", "签署了《2009 年美国复苏与再投资法》") == [2009]
    said("它是为应对 2008 年的金融危机与随后的衰退通过的", F["bb_arra"][0])
    said("2021 年 12 月 16 日，欧洲央行行长拉加德（Christine Lagarde，1956 年生）", F["ecb_date"][1],
         month("ecb_date", "December"), F["ecb_date"][0], F["loc_lagarde"][0])
    has("ecb_date", "Christine Lagarde, President of the ECB"), has("loc_lagarde_src", "b. 1956 in Paris")
    said("欧元区 11 月的通胀升到 4.9\\%", month("ecb_49", "November"), F["ecb_49"][0])
    has("ecb_energy", "fuel, gas and electricity")
    said("FOMC 在 2022 年 3 月 16 日的声明里说", 2022, 3, 16)
    has("f22_ukraine", "tremendous human and economic hardship")
    e = ea("hicp_energy")
    said("其中的能源 2022 年 3 月同比涨了 44.1\\%", 2022, 3, e["2022-03"])
    said("按世界银行的实际价格，油价 2020 年跌到每桶 42.1 美元", 2020, oil(2020))
    assert "2020 年又跌到 42.1 美元" in chapter("ch47_oil")
    ratio = oil(2022) / oil(2020)
    said("按同一个工作簿，2022 年它回到 82.7 美元，约为两年前的两倍（本书的计算）", 2022, oil(2022))
    assert 1.9 < ratio < 2.1
    say("那一章的冲击来自产油国的决定，这一次来自需求的恢复与战争（本书的解读）")


def figure_world(F, Y, Q):
    said("\\fig{infl_world}{2019 年以来的通胀与政策利率", 2019)
    a = world_panel()
    assert a["cpi_months"]["US"][-1] == "2026-09" and a["cpi_months"]["XM"][-1] == a["cpi_months"]["BR"][-1] == "2026-10"
    said("月度，2019 年 1 月至 2026 年 9 月（美国）或 10 月", 2019, 1, 2026, 9, 10)
    assert all(a["rate_months"][c][-1] == "2026-11" for c in ("US", "XM", "BR"))
    said("月末，2019 年 1 月至 2026 年 11 月", 2019, 1, 2026, 11)
    # the euro area's rate as the BIS splices it: the main refinancing rate, the deposit facility rate from 18 September
    # 2024 (the figure shows 0.5 in July 2022, when the deposit facility rate was 0)
    said("欧元区取主要再融资利率，2024 年 9 月 18 日起为存款便利利率", 2024, 9, 18)
    assert rate("XM")["2022-07"] == F["ecb22_rates"][0] == 0.5 and F["ecb22_rates"][2] == 0   # the MRO, not the DFR
    said("巴西先动手，美国与欧元区 2022 年才加息（本书的解读）", 2022)
    assert first_hike("BR") == "2021-03" and first_hike("US")[:4] == first_hike("XM")[:4] == "2022"
    said("2026 年 12 月 17 日下载", 2026, 12, 17)


def framework(F, Y, Q):
    said("货币政策的起点是 2020 年的框架", told("ch66_zlb", "2020 年 8 月 27 日，FOMC 修改了长期目标与策略的声明")[0])
    said("2020 年 8 月 27 日，FOMC 修改了长期目标与策略的声明，寻求一段时间里平均为 2\\% 的通胀",
         *told("ch66_zlb", "2020 年 8 月 27 日，FOMC 修改了长期目标与策略的声明，寻求“一段时间里平均为 2\\%”的通胀"))
    has("jh25_makeup", "flexible average inflation targeting", "\"makeup\" strategy", "even with the ELB")
    said("2020 年 9 月 16 日，FOMC 给了\\chref{ch:zlb}讲过的前瞻指引", F["f20_date"][1], month("f20_date", "September"),
         F["f20_date"][0])
    said("要等劳动市场达到委员会评估的最大就业，通胀升到 2\\%，并有望在一段时间里适度超过 2\\%", *F["f20_guid"])
    has("f20_guid", "maximum employment", "moderately exceed 2 percent for some time")
    has("f20_kaplan", "retain greater policy rate flexibility")
    said("另一位希望写成核心通胀持续达到 2\\% 才动", F["f20_kashkari"][0])
    say("三个条件都满足才加息，这一条后来成了争论的焦点（本书的解读）")


def transitory(F, Y, Q):
    said("2021 年 4 月 28 日，FOMC 在声明里说", 2021, 4, 28)
    has("f21a_trans", "largely reflecting transitory factors")
    said("8 月 27 日，鲍威尔在堪萨斯城联储主办的杰克逊霍尔年会上讲话", month("jh21_title", "August"), F["jh21_title"][0])
    has("jh21_symp", "sponsored by the Federal Reserve Bank of Kansas City, Jackson Hole")
    j = F["jh21_42"]
    said("截至 7 月的 12 个月里，PCE 通胀与核心 PCE 通胀分别是 4.2\\% 与 3.6\\%", month("jh21_42", "July"), j[0], j[1], j[2])
    said("这远高于 2\\% 的长期目标", j[3])
    has("jh21_temp", "likely to prove temporary")
    said("仅耐用品就给最新的 12 个月通胀贡献了约 1 个百分点", F["jh21_dur1"][1], F["jh21_dur1"][0])
    said("能源又给总的通胀加了 0.8 个百分点", F["jh21_08"][0])
    said("疫情以前的 25 年里，耐用品价格其实在跌，平均每年跌 1.9\\%", *F["jh21_19"])
    has("jh21_19", "negative 1.9 percent per year")
    for rid, words in (("jh21_h1", "broad-based"), ("jh21_h2", "Moderating"), ("jh21_h3", "Wages"),
                       ("jh21_h4", "Longer-term inflation expectations"), ("jh21_h5", "global disinflationary forces")):
        has(rid, words)
    has("jh21_look", "generally believe that", "look through")
    said("泰勒（John B. Taylor，1946 年生）对 1990 年油价冲击的论证是，暂时的油价冲击不该引起加息",
         *told("ch55_consensus", "泰勒（John B. Taylor，1946 年生）"),
         *told("ch55_consensus", "泰勒对 1990 年油价冲击的论证是，暂时的油价冲击不该引起加息"))
    said("鲍威尔说，1950 年代的经验", F["jh21_1950s"][0])
    has("jh21_lag", "after the need has passed"), has("jh21_hist", "cannot take for granted")
    said("1970 年代，能源与食品价格两度大涨", F["jh21_70s1"][0])
    has("jh21_70s1", "two periods"), has("jh21_70s", "core inflation continued to run persistently higher")
    said("11 月 3 日，FOMC 的措辞改成", month("f21n_date", "November"), F["f21n_date"][0])
    has("f21n_trans", "factors that are expected to be transitory")
    t1, t2 = F["f21n_taper"], F["f21d_taper"]
    said("每月少买 100 亿美元国债与 50 亿美元机构抵押贷款支持证券", t1[0] * 10, t1[1] * 10)
    has("f21n_taper", "$10 billion for Treasury securities and $5 billion for agency")
    said("12 月 15 日，暂时一词不见了（本书的核对）", 12, 15)
    assert "transitory" in Q["f21a_trans"] + Q["f21n_trans"] and "transitory" not in Q["f21d_imb"] + Q["f21d_exceed"]
    has("f21d_imb", "Supply and demand imbalances related to the pandemic and the reopening")
    said("缩减的步子加倍，每月少买 200 亿与 100 亿美元", t2[0] * 10, t2[1] * 10)
    assert t2 == [2 * x for x in t1]
    said("FOMC 说，通胀已在一段时间里超过 2\\%，所以只等劳动市场达到最大就业", F["f21d_exceed"][0])
    has("pc_widely", "very, very widely held"), has("pc_labor", "labor supply")
    has("pc_labday", "after Labor Day", "both larger in its effect on inflation and more persistent")
    said("9 月初的劳工节以后，情况开始清楚：这些因素对通胀的作用更大，也更持久", 9)
    assert dt.date(2021, 9, 6).weekday() == 0                              # Labor Day: the first Monday of September
    has("pc_taper", "much faster taper")
    said("美联储仍预计通胀到明年底会降到离 2\\% 的长期目标更近的水平", F["pc_like"][0])
    has("pc_like", "Like most forecasters", "closer to our 2 percent longer-run goal by the end of next year")
    said("从今年的 5.3\\% 降到明年的 2.6\\%", *F["pc_53"])
    assert F["pc_53"] == F["sep12_pce"][:2]
    said("联邦基金利率的中位预测，2022 年底是 0.9\\%", F["pc_09"][1], F["pc_09"][0])
    assert F["pc_09"][0] == F["sep12_ff"][1]


def tightening(F, Y, Q):
    r = F["f22_raise"]
    said("2022 年 3 月 16 日，FOMC 把联邦基金利率的目标区间提高到 0.25\\% 到 0.5\\%", 2022, 3, 16, r[0] / r[1], r[2] / r[3])
    said("他主张一次加 0.5 个百分点", F["f22_bullard"][0])
    has("f22_elev", "higher energy prices, and broader price pressures")
    us = rate("US")
    said("到 2023 年 7 月，目标区间的中点一共升了 5.25 个百分点（本书的核对）", 2023, 7, us["2023-07"] - us["2022-02"])
    assert us.loc["2022-01":].idxmax() == "2023-07"
    said("2021 年 12 月 16 日，拉加德在记者会上说，在目前的情况下，2022 年加息的可能性非常小", 2021, 12, 16,
         F["ecb_unlikely"][0])
    has("ecb_unlikely", "under the present circumstances", "very unlikely")
    said("2022 年的大部分时间里通胀会高于目标，但很可能在这一年里回落", F["ecb_ease"][0])
    has("ecb_ease", "most of 2022, but is likely to ease in the course of next year")      # said in December 2021
    said("2022 年 7 月 21 日，欧洲央行的管理委员会把三个关键利率都提高 0.5 个百分点", 2022, 7, 21, F["ecb22_50"][0] / 100)
    has("ecb22_larger", "larger first step")
    said("\\chref{ch:eurocrisis}讲过，管理委员会是欧洲央行的决策机构。", )
    x = F["ecb22_rates"]
    said("存款便利利率，从 7 月 27 日起是 0\\%", month("ecb22_rates", "July"), x[3], x[2])
    assert first_hike("XM") == "2022-07"
    said("2025 年 8 月，鲍威尔回头看时说", F["jh25_title"][1], month("jh25_title", "August"))
    said("到 2021 年底，美联储都以为不必大幅收紧", F["jh25_like"][0])
    has("bb_delay", "further delayed")
    say("判断为什么错了？先要弄清通胀从哪里来（本书的概括）")


def bb_section(F, Y, Q):
    said("写于 2023 年 6 月", F["bb_june"][0], month("bb_june", "June"))
    has("bb_q", "What Caused the U.S. Pandemic-Era Inflation?")
    said("布兰查德 2021 年 2 月担心 1.9 万亿美元的方案规模太大", 2021, 2, 1.9)
    assert told("ch73_pandemic", "2021 年 2 月 18 日在彼得森国际经济研究所的博客上，为对 1.9 万亿美元方案的担忧辩护") == \
        [2021, 2, 18, 1.9]
    has("bb_critics", "even too optimistic"), has("bb_four", "four equations")
    has("bb_logs", "log-levels"), has("bb_eq1", "an indicator of th")
    said("括号里的$-1$表示上一期，$-2$表示上两期（本书的解读）", 1, 2)
    said("下面是他们的式 3 到式 6", F["bb_eq3"][0], F["bb_eq6"][0])
    # the four equations as printed (the signs are not read)
    ones("w-w(-1)=\\bigl(p^{e}-p(-1)\\bigr)+\\alpha\\bigl(p(-1)-p^{e}(-1)\\bigr)+\\beta\\bigl(x-\\alpha x(-1)\\bigr)+z_w ,")
    assert [abs(v) for v in F["bb_eq3"][1:]] == [1] * 5
    ones("p-p(-1)=\\bigl(w-w(-1)\\bigr)+\\bigl(z_p-z_p(-1)\\bigr),")
    assert [abs(v) for v in F["bb_eq4"][1:]] == [1] * 3
    e5, e6 = F["bb_eq5"], F["bb_eq6"]
    said("p^{e}-p(-1)=\\delta\\,\\pi^{L}+(1-\\delta)\\bigl(p(-1)-p(-2)\\bigr),\\\\", *e5[1:])
    said("\\pi^{L}=\\gamma\\,\\pi^{L}(-1)+(1-\\gamma)\\bigl(p(-1)-p(-2)\\bigr).", *e6[1:])
    has("bb_catch", "compensated for last period"), has("bb_zp", "relative costs of nonlabor inputs")
    said("$\\alpha=0$时，它就是普通的附加预期的工资菲利普斯曲线", 0)
    has("bb_alpha0", "expectations-augmented wage Phillips curve")
    said("$\\delta$与$\\gamma$都接近 1 时，预期锚定得好", F["bb_anchor"][0])
    has("bb_history", "history of inflation"), has("bb_deanchor", "de-anchoring")
    said("弱反馈（$\\alpha=0.2$，$\\delta=0.9$，$\\gamma=0.95$，朱红色）", *WEAK)
    said("强反馈（$\\alpha=0.6$，$\\delta=0.7$，$\\gamma=0.9$，琥珀色虚线）", *STRONG)
    said("第 1 期价格永久地升 1 个单位", 1, 1)
    has("bb_look", "look through"), has("bb_spiral", "price-wage spiral"), has("bb_tight", "slow but steady increase")
    has("bb_034", "temporary inflation shock", "no longer negligible")
    say("一次只持续一期的通胀冲击，长期作用也不可忽视了")   # Example 74.2's permanent price shock is one period of inflation
    has("bb_both", "the shock to prices will dominate inflation initially")
    said("估计用的是 1990 年第一季度到 2019 年第四季度的数据", F["bb_1990"][0], F["bb_2019"][0])
    assert F["bb_1990"][1] == 1 and F["bb_2019"][1] == 4
    has("bb_2019", "excluding the covid period"), has("bb_eci", "Employment Cost Index (ECI)")
    say("价格方程是例外，为了纳入部门性短缺的作用，用的是含疫情时期的全部样本")
    has("bb_2019", "with one exception", "we estimate the baseline price equation over the full sample, including the covid period")
    say("价格方程是例外，为了纳入部门性短缺的作用，用的是含疫情时期的全部样本")   # the row's next sentence: see the report
    v = F["bb_vu1"]
    said("这个比 2021 年 4 月还不到 1.0，一年后升到约 1.9", v[1], month("bb_vu1", "April"), v[0], v[2])
    has("bb_vu1", "nearly two job openings per unemployed worker")
    has("bb_energy", "(especially) energy"), has("bb_energy3", "Energy price shocks in particular")
    said("2021 年底到 2022 年上半年通胀的上升，与 2022 年下半年的回落", *F["bb_energy2"])
    said("第二，2021 年第二季度，部门性的短缺是通胀的主要来源", F["bb_short"][0])
    assert F["bb_short"][1] == 2
    said("2020 年与 2021 年初甚至是负的", *F["bb_small"])
    has("bb_assert", "by no means dominant")
    said("通胀大概会稳在 2\\% 左右或稍高", F["bb_initial"][0])
    has("bb_initial", "at around 2 percent or a bit higher")
    has("bb_demand", "excess savings"), has("bb_excess", "raising prices given wages")
    has("bb_nospiral", "did not de-anchor")
    said("\\cmprow{2021—2023 年}{早期的主要来源", F["bb_given"][0], F["bb_minority"][0])
    say("反馈弱、预期锚定时，价格冲击的作用会消退；劳动市场若一直过热，它的作用不会自己消退（本书的概括）")
    has("bb_grow", "will not subside on its own")


def steep(F, Y, Q):
    has("bb_flat", "many studies had concluded", "quite flat"), has("bb_steepen", "steepen")
    say("疫情以前，许多研究者的结论是菲利普斯曲线很平")
    said("菲利普斯（A. W. H. Phillips，1914—1975）1958 年的曲线",
         *told("ch38_phillips", "菲利普斯（A. W. H. Phillips，1914—1975）"),
         *told("ch38_phillips", "1958 年 11 月，伦敦经济学院的《经济学刊》（Economica）登出")[:1])
    said("用 1960—2024 年美国的季度数据检验了这个想法", *F["be_unity"])
    said("贝弗里奇（William Beveridge，1879—1963）1941 年把$v/u=1$定为劳动市场的平衡点",
         *told("ch57_labor", "贝弗里奇（William Beveridge，1879—1963）"), *F["be_beveridge"])
    has("be_threshold", "Beveridge threshold"), has("be_kink", "rise sharply")
    say("他们说，紧度超过这一点，菲利普斯曲线的斜率与供给冲击的传导都急剧上升",
        "他们把这个拐点叫\\textbf{贝弗里奇门槛}（Beveridge threshold）")
    has("be_six", "all six U.S. inflation surges since the establishment of the Federal Reserve")
    d = F["be_tab1_def"]
    said("高涨期的标准是，消费物价同比涨幅至少连续 12 个月超过 4\\%，平均至少 5\\%", d[1], d[0], d[2])
    say("他们先数了美联储成立以来的通胀高涨期", "这样的高涨期有六次")
    s = F["be_tab1_2020s"]
    said("2020 年代这一次从 2021 年 4 月到 2023 年 5 月，持续 26 个月", s[0], s[1], month("be_tab1_2020s", "Apr"), s[2],
         month("be_tab1_2020s", "May"), s[3])
    said("这期间通胀平均 6.4\\%，最高 8.3\\%", s[4], s[5])
    said("紧度$\\theta$平均 1.66，最高 1.91", s[6], s[7])
    has("be_eclipsed", "only eclipsed by the two World Wars")
    has("be_fn9", "Peak values use quarterly averages")                # hence 8.3, not the monthly 9.1
    say("最高值用的都是季度平均，以免受个别月份的异常跳动影响")
    assert s[5] < peak("US")
    g = F["be_tab1_70s"]
    said("例外是 1970 年代的大通胀", g[0])
    said("那次从 1973 年 3 月到 1982 年 11 月，$\\theta$平均只有 0.60，最高 0.99", g[1], month("be_tab1_70s", "Mar"), g[2],
         month("be_tab1_70s", "Nov"), g[6], g[7])
    has("be_70sexp", "unanimchored"[:0] + "unanchored inflation expectations"), has("be_six", "five via labor shortage")
    has("be_demean", "demeaned by 2 percentage points"), has("be_core", "core CPI inflation")
    has("be_spf", "one-year CPI inflation expectations")
    said("$\\pi_t$是核心 CPI 的通胀减去 2 个百分点", F["be_demean"][0])
    said("$\\theta_t$不低于门槛时$D_t=1$，否则为 0", F["be_demean"][1], F["be_demean"][2])
    said("基准设定里取 1", F["be_tab4_d"][0])
    say("带下标$d$的系数，是越过门槛以后多出的作用（本书的解读）")
    p = F["be_sample"]
    said("短样本是金融危机以后的 2008 年第三季度到 2024 年第四季度", p[0], p[2])
    assert (p[1], p[3]) == (3, 4)
    has("be_sample", "more reliably measured")
    say("他们用两个样本，长样本就是上面的全部数据")
    # three and ten: the slope above the threshold against the constant-slope estimate (Table 4, columns 1-4)
    has("be_factor", "roughly a factor of three in the full sample and by a factor of ten in the short sample")
    th, dd = F["be_tab4_th"], F["be_tab4_d"]
    assert 2.5 < (th[2] + dd[1]) / th[0] < 3.5 and 10 < (th[3] + dd[2]) / th[1] < 11
    say("与斜率不分门槛的估计相比，门槛以上的斜率在长样本里约为三倍，在短样本里约为十倍")
    has("be_supply", "in the 2008–2024 sample")
    say("他们说，在短样本里，门槛以上，供给冲击的作用大而显著")
    has("be_supply", "large and statistically significant effect of supply shocks")
    has("be_h0", "global linearity test"), has("be_crit", "bootstrap")
    say("临界值用自助法（bootstrap）求", "自助法从数据里反复重新抽样，得出统计量在原假设下的分布（本书的解读）")
    said("原假设是越过门槛以后多出的三个系数都为 0", F["be_h0"][1])
    has("be_global", "does not reject linearity in either sample"), has("be_power", "reduces the power")
    b = F["be_band"]
    said("第二种把候选门槛限在 0.75 到 1.25 之间", b[0], b[1])
    r = F["be_restricted"]
    said("这样，2008—2024 年的样本强烈拒绝线性，$p=0.01$；1960—2024 年的证据只是边缘的，$p=0.15$", r[0], r[1], r[3],
         F["be_unity"][0], F["be_unity"][1], r[5])
    has("be_restricted", "strongly rejects linearity", "is marginal")
    said("第三种把门槛固定在 1，两个样本都强烈拒绝线性", F["be_wald"][0])
    has("be_wald", "fixed-break Wald tests strongly reject linearity at θ ∗ = 1 in both samples")
    has("be_weak_id", "weakly identified"), has("be_flatnull", "cannot be rejected for this region in the full sample")
    f45, f70 = F["be_45"], F["be_70"]
    said("只用 2021 年第一季度以前的数据，不设门槛的模型预测核心 CPI 通胀最高只有 4.5\\%，实际是 6.2\\%", f45[1], f45[3],
         f45[4])
    assert f45[1:3] == [2021, 1] and f70[1:3] == [2021, 1]
    said("设了门槛，预测的高峰是 7.0\\%", f70[3])
    has("be_under", "underestimated the magnitude")


def ppi_section(F, Y, Q):
    said("工业生产者出厂价格指数（PPI）反映工业企业产品第一次出售时的出厂价格的变化",
         *told("ch72_chinacredit", "反映工业企业产品第一次出售时的出厂价格的变化"))
    has("nbs_ppidef", "第一次出售时的出厂价格的变化")
    say("这一次通胀的数据可以检验这个说法")
    ppi, h, core = ea("ppi_dom"), ea("hicp"), ea("hicp_core")
    said("欧元区工业品的国内出厂价格 2021 年 4 月同比已涨 8.1\\%，HICP 只涨 1.6\\%", 2021, 4, ppi["2021-04"], h["2021-04"])
    assert ppi.idxmax() == "2022-08" and h.idxmax() == "2022-10" and core.idxmax() == "2023-03"
    said("出厂价格 2022 年 8 月见顶，涨 40.1\\%", 2022, 8, ppi.max())
    said("HICP 2022 年 10 月见顶，是 10.6\\%", 2022, 10, h.max())
    assert abs(h.max() - cpi("XM")["2022-10"]) < 0.05                       # Eurostat and the BIS agree
    said("2023 年 9 月，出厂价格已同比下跌 10.0\\%", 2023, 9, ppi["2023-09"])
    assert ppi["2023-09"] < 0
    said("核心 HICP，却在 2023 年 3 月才见顶，是 5.7\\%", 2023, 3, core.max())
    c = correlations()
    kh, kc, ke = (int(c[k].idxmax()) for k in ("hicp", "hicp_core", "hicp_energy"))
    assert (kh, kc, ke) == (5, 10, 0)
    said("本书算了 2019—2025 年里", 2019, 2025)
    said("总的 HICP 在$k=5$时相关最高，为 0.91；$k=0$时只有 0.75（本书的计算）", kh, c["hicp"][kh], 0, c["hicp"][0])
    said("核心 HICP 在$k=10$时最高，为 0.81（本书的计算）", kc, c["hicp_core"][kc])
    said("HICP 里的能源在$k=0$时最高，为 0.97（本书的计算）", ke, c["hicp_energy"][ke])
    say("能源几乎同步，核心要晚将近一年（本书的解读）")
    said("月度，2019 年 1 月至 2025 年 12 月；单位", 2019, 1, 2025, 12)
    said("$k=0,1,\\dots,12$", None, 12)                                 # AMOUNT reads '0,1,' as one
    assert list(c["hicp"].index) == list(range(13))
    n = F["nbs_ppi"]
    said("2021 年 10 月，工业生产者出厂价格同比上涨 13.5\\%，购进价格上涨 17.1\\%", n[0], n[1], n[2], n[4])
    said("生产资料价格涨了 17.9\\%，拉高 PPI 约 13.4 个百分点", *F["nbs_means"])
    said("生活资料只涨 0.6\\%，拉高约 0.15 个百分点", *F["nbs_cons"])
    said("煤炭开采和洗选业的出厂价格同比涨了 103.7\\%", F["nbs_coal"][1])
    assert F["nbs_coal"][1] == F["jd_coal"][0]
    said("同月，居民消费价格只涨 1.5\\%", F["nbs_cpi"][2])
    said("其中猪肉价格下降 44.0\\%，拉低 CPI 约 0.98 个百分点", *F["nbs_pork"])
    has("jd_name", "高级统计师董莉娟"), has("jd_ppi", "国际输入性因素叠加国内主要能源和原材料供应偏紧")
    said("董莉娟列出煤炭开采等 8 个行业，说它们合计影响 PPI 上涨约 11.4 个百分点", *F["jd_8"])
    has("jd_8", "超过总涨幅的八成")
    said("扣除食品和能源的核心 CPI 只涨 1.3\\%", F["jd_core"][0])


def emerging(F, Y, Q):
    early = hikes_by("2021-06")
    assert sorted(early) == sorted(["BR", "RU", "TR", "IS", "CZ", "HU", "MX"]), early
    said("到 2021 年 6 月底，巴西、俄罗斯、土耳其、冰岛、捷克、匈牙利与墨西哥都在当年加过息（本书的核对）", 2021, 6)
    say("走在前面的多是新兴经济体")                                        # Iceland is the advanced one of the seven
    said("巴西央行在 2021 年 3 月的通胀报告里说，截至 2 月的那个季度", 2021, 3, month("bcb_commod", "February"))
    has("bcb_commod", "commodity prices in local currency", "fuel prices"), has("bcb_partial", "partial normalization")
    has("bcb_next", "unless there is a significant change")
    br = rate("BR")
    at = [m_ for m_ in br.loc["2021-01":"2024-12"].index if br[m_] == 13.75]    # 2026 is at 13.75 again
    assert at[0] == "2022-08" and at[-1] == "2023-07" and len(at) == 12
    assert br.loc["2021-01":"2024-12"].max() == 13.75                      # the 2025 hikes went higher
    said("Selic 2022 年 8 月升到 13.75\\%，一直维持到 2023 年 7 月", 2022, 8, br["2022-08"], 2023, 7)
    tr, ptr = rate("TR"), cpi("TR")
    # the case
    assert all(tr[m_] == 19 for m_ in ("2021-03", "2021-04", "2021-05", "2021-06", "2021-07", "2021-08"))
    said("2021 年 3 月的加息只维持了半年（本书的核对）", 2021, 3)
    cuts = tr.loc["2021-08":"2021-12"].diff().dropna()
    assert (cuts < 0).all() and len(cuts) == 4 and tr["2022-01"] == tr["2021-12"]
    said("土耳其央行从 2021 年 9 月起连续四个月降息，到 12 月是 14\\%", 2021, 9, 12, tr["2021-12"])
    assert F["tr59_cut"] == [15, 14]
    said("12 月 16 日，委员会说", month("tr59_date", "December"), F["tr59_date"][2])
    has("tr59_room", "complete the use of the limited room implied by transitory effects")
    said("它说，11 月通胀的上升来自汇率与供给方面的变化", month("tr59_drivers", "November"))
    say("暂时一词在这里被用来为降息辩护（本书的解读）")
    said("土耳其的消费物价同比涨幅 2021 年 9 月是 19.6\\%，12 月是 36.1\\%", 2021, 9, ptr["2021-09"], 12, ptr["2021-12"])
    say("降息的那几个月里，通胀越来越高")
    assert tr.loc["2021-08":"2021-12"].idxmin() == "2021-12" and ptr["2021-12"] > ptr["2021-09"] > ptr["2021-08"]
    said("2022 年 10 月，它到了 85.5\\%", 2022, 10, ptr["2022-10"])
    assert tr.loc["2022-01":"2022-07"].nunique() == 1 and tr["2022-08"] < tr["2022-07"]
    assert tr.loc["2022-08":"2023-02"].diff().max() <= 0 and tr["2023-02"] == tr.loc["2022-08":"2023-05"].min()
    said("政策利率 2022 年 8 月起又降，2023 年 2 月降到 8.5\\%", 2022, 8, 2023, 2, tr["2023-02"])
    said("\\chref{ch:prices}讲过费雪关系，实际利率约等于名义利率减去通胀", )
    assert "i_t\\approx r_t+\\E_t\\pi_{t+1}" in chapter("ch03_prices")
    g = F["trgov_list"]
    said("阿巴尔任职于 2020—2021 年，卡夫哲奥卢于 2021—2023 年", *g[:4])
    has("trgov_list", "Naci Ağbal (2020-2021)", "Şahap Kavcıoğlu (2021-2023)", "Hafize Gaye Erkan, Ph.D. (2023-2024)")
    said("此后是埃尔坎（Hafize Gaye Erkan，1979 年生）", F["loc_erkan"][0])
    assert F["loc_erkan_src"] == [12, 1979] and F["loc_erkan"] == [1979]
    has("loc_erkan", "Erkan, Hafize Gaye, 1979-")
    t = F["tr23_date"]
    said("2023 年 6 月 22 日，委员会把政策利率从 8.5\\% 提高到 15\\%", t[3], month("tr23_date", "June"), t[2], *F["tr23_hike"])
    assert F["tr23_hike"][0] == tr["2023-05"] and tr["2023-06"] == F["tr23_hike"][1]
    has("tr23_begin", "begin the monetary tightening process")
    said("它说，要在中期达到 5\\% 的通胀目标", F["tr23_5"][0])
    assert tr["2024-03"] == 50 and tr["2024-02"] < 50 and tr.loc["2021-01":].max() == 50
    said("利率 2024 年 3 月升到 50\\%", 2024, 3, tr["2024-03"])
    # the compare box
    said("\\cmprow{2021 年 3 月}{加 0.75 个百分点到 2.75\\%", 2021, 3, *F["bcb_hike"])
    said("{从 17\\% 加到 19\\%", *F["tr13_hike"])
    said("{减少完不成 2021 年通胀目标的可能", F["bcb_swift"][0])
    assert br["2021-12"] > br["2021-09"] > br["2021-06"]
    said("\\cmprow{2021 年底}{继续加息，12 月是 9.25\\%", 2021, 12, br["2021-12"])
    said("{降到 14\\%，用完暂时因素留下的空间", tr["2021-12"])
    said("\\cmprow{通胀的高峰}{2022 年 4 月，12.1\\%", 2022, 4, peak("BR"))
    said("{2022 年 10 月，85.5\\%", 2022, 10, peak("TR"))
    said("\\cmprow{2023 年 6 月}{通胀 3.2\\%，实际利率约 10\\%（本书的计算）", 2023, 6, cpi("BR")["2023-06"],
         100 * real(13.75, 3.2))
    said("{通胀 38.2\\%，委员会开始收紧", ptr["2023-06"])
    said("同样在 2021 年 3 月加息，巴西一路加下去，通胀先回落；土耳其转而降息，通胀到了 85.5\\%（本书的概括）", 2021, 3,
         peak("TR"))
    assert br.loc["2021-03":"2022-08"].diff().min() >= 0


def review(F, Y, Q):
    has("jh25_five", "five-year intervals", "second public review")
    said("2025 年 8 月 22 日，鲍威尔在杰克逊霍尔介绍了第二次评估的结果", F["jh25_title"][1], month("jh25_title", "August"),
         F["jh25_title"][0])
    said("疫情后的重新开放给全世界带来了 40 年来最高的通胀", F["jh25_40"][0])
    j = F["jh25_525"]
    said("美联储随后有力地应对，16 个月里把政策利率提高了 5.25 个百分点", j[1], j[0])
    us = rate("US")
    assert us["2023-07"] - us["2022-02"] == j[0] and (2023 - 2022) * 12 + (7 - 3) == j[1]
    has("jh25_unemp", "unwinding of pandemic supply disruptions", "contributed to inflation moving much closer")
    say("帮助通胀离目标近了许多")
    has("jh25_first", "defining feature"), has("jh25_second", "eliminated the \"makeup\" strategy")
    has("jh25_irrel", "proved irrelevant")
    said("2020 年宣布修改以后几个月来的那场通胀", F["jh25_nothing"][0])
    has("jh25_nothing", "nothing intentional or moderate")
    said("FOMC 2020 年在声明里承诺弥补就业低于最大就业的缺口", F["jh25_third"][0])
    has("jh25_third", "\"shortfalls,\" rather than \"deviations,\""), has("jh25_uncertain", "real-time assessments")
    has("jh25_comm", "not always interpreted as intended"), has("jh25_forswear", "permanently forswear preemption")
    has("jh25_removed", "we removed \"shortfalls\""), has("jh25_above", "without necessarily creating risks")
    has("jh25_preempt", "would likely be warranted if tightness in the labor market or other factors")
    has("jh25_balanced", "not complementary")
    say("所以 FOMC 从新声明里删去了缺口一词，改为承认", "鲍威尔说，劳动市场的紧张或其他因素若危及物价稳定")
    said("措辞更接近 2012 年的原文", F["jh25_2012"][0])
    said("2025 年 8 月 22 日修改后的声明里，平均通胀的那些话已经没有了",
         *told("ch66_zlb", "2025 年 8 月 22 日修改后的声明里，这些话已经没有了"))
    said("\\begin{compare}{美联储的框架：2020 年与 2025 年}{2020 年}{2025 年}", 2020, 2025, 2020, 2025)
    said("两版都以 2\\% 为长期目标；2025 年的写法", 2, F["jh25_title"][1])
    e = F["ecb25_title"]
    said("2025 年 6 月 30 日，它的管理委员会公布了更新的货币政策战略", e[1], month("ecb25_title", "June"), e[0])
    said("它确认中期对称的 2\\% 通胀目标", F["ecb25_sym"][0])
    has("ecb25_forceful", "in either direction"), has("ecb25_deanchor", "de-anchored")
    has("ecb25_uncertain", "artificial intelligence")
    said("此前的战略评估在 2003 年与 2021 年，下一次预计在 2030 年", F["ecb25_reviews"][1], F["ecb25_reviews"][2],
         F["ecb25_2030"][0])
    say("两家央行都表明，必要时要有力或抢先地行动（本书的概括）")


def debate(F, Y, Q):
    # labour markets
    said("2021 年开始的通胀大部分来自给定工资下的价格冲击", F["bb_given"][0])
    has("bb_given", "contrary to early concerns"), has("bb_goods", "underestimated the inflationary potential")
    has("bb_grow", "is likely to grow"), say("这一部分很可能变大")
    said("到 2023 年初，劳动市场的紧张仍只占超额通胀的较小一部分", F["bb_minority"][0])
    has("be_muted", "strong, statistically significant effects")
    said("平坦的那一段上紧度只贡献约 0.17 个百分点", F["be_017"][0])
    say("他们说，通胀高涨的大部分来自紧度越过门槛以后多出的作用，早期还有一块不小的、被紧度放大的供给项")
    has("be_bulk", "The bulk of the surge is accounted for by incremental tightness effect once θ > 1",
        "a sizable interaction-augmented supply term early in the episode")
    has("be_notcausal", "should not be read as causal shares")
    said("伯南克与布兰查德在 2023 年的论文里已经说", F["bb_june"][0])
    has("bb_nonlin", "nonlinearities in the Phillips curve", "Benigno and Eggertsson 2023")
    has("bb_linear", "fits the covid-era data reasonably well"), has("bb_persist", "more persistent")
    has("bb_vind", "may be able to claim some vindication")
    has("be_fn28", "measuring marginal costs using the ECI")
    said("2020 年代初平均工资与劳动份额下降了", 2020)
    has("be_newhire", "declined early in the 2020s", "new-hire pay rose markedly")
    has("ek_fn1", "Bernanke and Blanchard (2023) only allow the labor market to influence inflation through wages")
    say("Eggertsson 与 Kohn 把分歧的一个原因归于")
    has("ek_fn1", "One explanation for this discrepancy is that")
    has("be_resid", "Early residuals are large")
    # the framework
    said("Eggertsson 与 Kohn 在 2023 年 8 月的工作论文里认为", F["ek_no"][1], month("ek_no", "A u g u s t"))
    has("ek_bias", "inflationary bias that was not present in the previous one")
    has("ek_asym", "asymmetric employment loss function"), has("ek_fait", "asymmetric average inflation target")
    said("他们说，2020 年 9 月的前瞻指引放大了这种偏向，把收紧推迟到 2022 年 3 月", F["ek_fg"][0],
         month("ek_fg", "September"), F["ek_march22"][1], month("ek_march22", "March"))
    has("ek_unchecked", "unchecked rise in inflation"), has("ek_escape", "escape clause that was never utilized")
    has("be_2020fw", "reduced the role of preemptive tightening", "A plausible interpretation")
    said("一种说得通的解释是，美联储在 2020 年的框架下，减少了为预期中的充分就业而抢先收紧的做法", F["be_2020fw"][1])
    said("另一方是鲍威尔 2025 年的回顾（本书的解读）", F["jh25_title"][1])     # he does not answer Eggertsson and Kohn
    said("美联储到 2021 年底都以为通胀会较快消退", F["jh25_like"][0])
    has("ek_deliberate", "deliberate choice of the FOMC"), has("ek_notlong", "the delay was not long")
    has("ek_global", "High inflation has been a global phenomenon"), has("ek_overweight", "by design, overweight")
    has("ek_costs", "the delay incurred costs")
    said("他 2022 年 11 月在布鲁金斯已经说过", F["ek_nov22"][0], month("ek_nov22", "November"))
    assert (F["ek_nov22"][0], month("ek_nov22", "November")) < (F["ek_no"][1], month("ek_no", "A u g u s t"))
    has("ek_powell22", "I probably wouldn’t do again")
    said("他 2025 年说，缺口一词并不总被按原意理解", F["jh25_title"][1])
    say("据 Eggertsson 与 Kohn 的引述")
    assert tex_text().count("据 Eggertsson 与 Kohn 的引述") == 2
    say("\\subsubsection{劳动市场起了多大作用}")
    said("\\subsubsection{2020 年的框架有没有责任}", 2020)


def sources_box(F, Y, Q):
    said("本书读的是布鲁金斯学会哈钦斯中心 2023 年的第 86 号工作论文", F["bb_june"][0], F["bb_title"][0])
    said("Benigno 与 Eggertsson 引的是它 2024 年的版本，本书没有读到", F["be_bb"][0])
    said("本书读的是 2023 年的第 87 号工作论文", F["ek_no"][1], F["ek_no"][0])
    said("Benigno 与 Eggertsson 引的是它 2024 年的版本。", F["be_2020fw"][2])
    has("be_2020fw", "(see Eggertsson and Kohn, 2024)")
    said("本书读的是 Eggertsson 网站上 2025 年 10 月 29 日的版本", F["be_date"][1], 10, F["be_date"][0])
    said("鲍威尔 2022 年 11 月在布鲁金斯的话", F["ek_nov22"][0], 11)
    v = be_values(F)
    said("滞后的通胀等项不为 0 时结果会不同", 0)
    said("他们说 5\\% 以上，本书的静态算法是 6.0\\%", F["be_5"][3], v["at2"])
    j = F["jh21_42"]
    said("鲍威尔 2021 年 8 月说截至 7 月的 PCE 通胀是 4.2\\%，按 2026 年 12 月 17 日下载的数据是 4.4\\%（本书的计算）",
         F["jh21_title"][1], 8, 7, j[1], 2026, 12, 17, yoy("pce_price", "2021-07"))
    said("核心的 3.6\\%，现在是 3.8\\%（本书的计算）", j[2], yoy("pce_core", "2021-07"))
    assert round(yoy("pce_price", "2021-07"), 1) != j[1] and round(yoy("pce_core", "2021-07"), 1) != j[2]
    say("中国的政策利率在这段时间里没有上调（本书的核对）")
    assert first_hike("CN") is None
    has("loc_lagarde", "Lagarde, Christine, 1956-")


def legacy(F, Y, Q):
    say("为什么几乎所有央行都晚了一步？答案有三层（本书的概括）。第一，", "第二，伯南克与布兰查德说，至少在短期内，决策者认为"
        "紧张的劳动市场不会带来高通胀，起初是对多于错", "按 Benigno 与 Eggertsson 的估计，紧度越过门槛以后，曲线变陡", "第三，")
    has("bb_under", "rather than the vacancy-to-unemployment ratio", "least for the short run, policymakers were initially "
        "more right than wrong")                                        # "At" ends the page before
    said("市场的通胀预期平均来说是对的，但不能预见十年里的大事",
         *told("ch03_prices", "市场的通胀预期平均来说是对的，但不能预见十年里的大事"))
    b = h15()["breakeven"]
    m19 = b.loc["2019-01":"2019-12"].mean()
    said("2019 年平均 1.7\\%（本书的计算）", 2019, m19)
    since = b.loc["2019-01":"2026-11"]
    assert since.idxmax() == "2022-04"
    said("2022 年 4 月最高，也只到 2.9\\%（本书的计算）", 2022, 4, since.max())
    said("两个月以后，美国的消费物价同比涨了 9.1\\%", cpi("US")["2022-06"])
    said("市场相信，十年平均下来，通胀不会离 2\\% 太远（本书的解读）", 2)
    assert abs(since.max() - 2) < 1
    said("十年期收益率的全年平均，2021 年是 1.4\\%，2023 年是 4.0\\%，2025 年是 4.3\\%",
         *told("ch70_stagnation", "十年期收益率的全年平均，2021 年是 1.4\\%，2023 年是 4.0\\%，2025 年是 4.3\\%"))
    us = rate("US")
    said("联邦基金利率目标区间的中点，2026 年 11 月约为 3.9\\%", 2026, 11, us["2026-11"])
    p, c = yoy("pce_price", "2026-10"), yoy("pce_core", "2026-10")
    said("美国的 PCE 价格指数 2026 年 10 月同比涨 3.8\\%，核心涨 3.3\\%（本书的计算）", 2026, 10, p, c)
    xm, tr = cpi("XM")["2026-10"], cpi("TR")["2026-10"]
    said("欧元区的消费物价同月涨 4.0\\%", xm)
    said("土耳其同月涨 29.8\\%，政策利率 11 月是 36\\%", tr, 11, rate("TR")["2026-11"])
    br = cpi("BR")["2026-10"]
    assert cpi("BR").index[-1] == "2026-10" and rate("BR").index[-1] == "2026-11"         # the latest of the snapshot
    said("巴西同月涨 4.6\\%，基准利率 11 月是 13.75\\%", br, 11, rate("BR")["2026-11"])
    said("几家的通胀都还在 2\\% 以上（本书的核对）", 2)
    assert min(p, xm, tr, br) > 2.5
    say("债务很高时物价由谁决定，是\\chref{ch:fiscaldominance}的题目",
        "关税与供应链的碎片化会不会带来新的供给冲击，是\\chref{ch:fragmentation}的题目")


def takeaways(F, Y, Q):
    peaks = {c: peak(c) for c in AREAS}
    said("\\item 2021—2024 年，本书从国际清算银行的数据里选取的 30 个经济体中，有 26 个的通胀一度超过 5\\%。美联储 2022 年 3 月"
         "才第一次加息，此前已有 16 个经济体在 2021 年以来加过息", 2021, 2024, len(AREAS), sum(v > 5 for v in peaks.values()), 5,
         2022, 3, len(hikes_by("2022-02")), 2021)
    say("\\item 按伯南克与布兰查德的分解，起初的通胀主要来自")
    said("紧度$v/u$越过约为 1 的门槛以后", F["be_tab4_d"][0])
    c = correlations()
    said("本书算出，2019—2025 年欧元区的 HICP 与 5 个月以前的出厂价格相关最高，核心与 10 个月以前的相关最高；中国 2021 年 10 月的 "
         "PPI 涨了 13.5\\%，CPI 只涨 1.5\\%", 2019, 2025, c["hicp"].idxmax(), c["hicp_core"].idxmax(), 2021, 10,
         F["nbs_ppi"][2], F["nbs_cpi"][2])
    said("\\item 美联储 2025 年取消了补足的策略与缺口一词", F["jh25_title"][1])
    # the self-check and the answers
    said("弱反馈下第 2 期的通胀里", 2)
    said("欧元区的 HICP 与 5 个月以前的出厂价格相关最高，能不能说出厂价格推高了 HICP？", c["hicp"].idxmax())
    said("2020 年 9 月的前瞻指引要等哪三个条件？", F["f20_date"][1], month("f20_date", "September"))
    w = bb_path(*WEAK)
    said("预期是 0.145，追补是 0.2（本书的计算）", w["expected"][1], WEAK[0])
    v = be_values(F)
    said("以下是 0.5027，以上是 5.4986", v["b"], v["slope"])
    said("劳动市场达到最大就业，通胀升到 2\\%，并有望在一段时间里适度超过 2\\%", *F["f20_guid"])


def ending(F, Y, Q):
    said("2021 年 3 月的那一周，巴西先加息，美联储的中位预测是三年都不加息，土耳其加了息，一个月内却换了行长（本书的概括）", 2021,
         3)
    assert F["tr16_date"][2] == 15 and month("tr16_date", "April") == 4
    say("两年里，三国的通胀走出了三条很不一样的路（本书的概括）", "加息以后，各国政府借钱的成本也上来了（本书的解读）")


def headings(F, Y, Q):
    for s in ("当时的世界", "暂时还是持久", "价格冲击还是劳动市场", "曲线变陡", "PPI 与 CPI", "早动手与对着通胀降息", "框架评估",
              "争论", "今天还剩什么"):
        say(f"\\section{{{s}}}")
    said("\\begin{case}{土耳其 · 2021—2023 · 对着通胀降息}", 2021, 2023)
    said("\\begin{compare}{早动手与对着通胀降息：巴西与土耳其，2021—2023 年}", 2021, 2023)


# ---------------------------------------------------------------------------------------------------
# 6. The figures (figsrc/fig_ch74.py imports these)
def world_panel() -> dict:
    """fig:infl_world: consumer price inflation (a) and policy rates (b) of the United States, the euro area and
    Brazil, monthly from January 2019."""
    out = {"cpi": {}, "cpi_months": {}, "rate": {}, "rate_months": {}}
    for c in ("US", "XM", "BR"):
        p, r = cpi(c), rate(c)
        out["cpi"][c], out["cpi_months"][c] = p.to_numpy(), list(p.index)
        out["rate"][c], out["rate_months"][c] = r.to_numpy(), list(r.index)
    out["peaks"] = {c: (cpi(c).loc["2021-01":"2024-12"].idxmax(), peak(c)) for c in ("US", "XM", "BR")}
    out["first_hike"] = {c: first_hike(c) for c in ("US", "XM", "BR")}
    return out


def bb_panel(periods: int = 40) -> dict:
    """fig:infl_bb: inflation after the permanent price shock, weak and strong feedback, periods 1..periods, with the
    long-run values."""
    w, s = bb_path(*WEAK), bb_path(*STRONG)
    return {"t": np.arange(1, periods + 1), "weak": w["pi"][:periods], "strong": s["pi"][:periods],
            "lim_weak": w["pi"][-1], "lim_strong": s["pi"][-1]}


@lru_cache(maxsize=None)
def correlations() -> dict[str, pd.Series]:
    """The correlation of this month's HICP inflation (all items, core, energy) with the producer price inflation of k
    months before, k = 0..12, both in January 2019 to December 2025."""
    ppi = ea("ppi_dom").loc["2019-01":"2025-12"].reset_index(drop=True)
    out = {}
    for name in ("hicp", "hicp_core", "hicp_energy"):
        h = ea(name).loc["2019-01":"2025-12"].reset_index(drop=True)
        assert len(h) == len(ppi) == 84
        out[name] = pd.Series({k: h.iloc[k:].reset_index(drop=True).corr(ppi.iloc[:84 - k].reset_index(drop=True))
                               for k in range(13)})
    return out


def ppi_panel() -> dict:
    """fig:infl_ppi: (a) HICP and producer prices, January 2019 to December 2025; (b) the correlations by lag."""
    sl = slice("2019-01", "2025-12")
    h, p = ea("hicp").loc[sl], ea("ppi_dom").loc[sl]
    assert list(h.index) == list(p.index)
    c = correlations()
    return {"months": list(h.index), "hicp": h.to_numpy(), "ppi": p.to_numpy(),
            "k": np.arange(13), "corr_hicp": c["hicp"].to_numpy(), "corr_core": c["hicp_core"].to_numpy(),
            "best_hicp": int(c["hicp"].idxmax()), "best_core": int(c["hicp_core"].idxmax()),
            "ppi_peak": (p.idxmax(), p.max()), "hicp_peak": (h.idxmax(), h.max())}


def month_value(m: str) -> float:
    """'2020-04' -> 2020.25, the start of the month."""
    y, k = m.split("-")
    return int(y) + (int(k) - 1) / 12


def figures_data() -> None:
    a = world_panel()
    assert all(not np.isnan(a[k][c]).any() for k in ("cpi", "rate") for c in ("US", "XM", "BR"))
    assert a["peaks"]["US"][0] == "2022-06" and a["first_hike"] == {"US": "2022-03", "XM": "2022-07", "BR": "2021-03"}
    b = bb_panel()
    assert len(b["t"]) == 40 and b["weak"][0] == b["strong"][0] == 1
    c = ppi_panel()
    assert len(c["months"]) == 84 and c["best_hicp"] == 5 and c["best_core"] == 10
    print("ok the data of the figures")


# ---------------------------------------------------------------------------------------------------
# 7. The book
# what other chapters tell: (words of this chapter, chapter where it is told, words there)
EVENTS = [(GUIDE, "ch73_pandemic", GUIDE),
          ("美联储制定货币政策的联邦公开市场委员会（FOMC）", "ch04_money", "FOMC，美联储制定货币政策的委员会"),
          ("一次性的涨价很可能只对通胀有暂时的作用", "ch73_pandemic", "一次性的涨价很可能只对通胀有暂时的作用"),
          ("美国最常用的三个价格指数，是 BLS 的 CPI、BEA 的个人消费支出（PCE）价格指数与 GDP 平减指数", "ch03_prices",
           "美国最常用的三个价格指数，是 BLS 的 CPI、BEA 的个人消费支出（PCE）价格指数与 GDP 平减指数"),
          ("BLS 是劳工统计局，BEA 是经济分析局", "ch03_prices", "劳工统计局（BLS）"),
          ("按个人消费支出价格指数的年变化计，2\\% 的通胀与联邦储备的法定使命在长期里最为一致", "ch55_consensus",
           "按个人消费支出价格指数的年变化计，2\\% 的通胀与联邦储备的法定使命在长期里最为一致"),
          ("美国把钱发给家庭与失业的人，储蓄率一度升到 31.8\\%", "ch73_pandemic", "美国把钱发给家庭与失业的人，储蓄率一度升到 31.8\\%"),
          ("《2009 年美国复苏与再投资法》", "ch68_multipliers", "签署了《2009 年美国复苏与再投资法》"),
          ("按世界银行的实际价格，油价 2020 年跌到每桶 42.1 美元", "ch47_oil", "按世界银行的实际价格，1998 年每桶只有 15.9 美元"),
          ("2020 年 8 月 27 日，FOMC 修改了长期目标与策略的声明，寻求一段时间里平均为 2\\% 的通胀", "ch66_zlb",
           "2020 年 8 月 27 日，FOMC 修改了长期目标与策略的声明，寻求“一段时间里平均为 2\\%”的通胀"),
          ("\\chref{ch:zlb}讲过利率的有效下限", "ch66_zlb", "\\textbf{有效下限}（effective lower bound）"),
          ("FOMC 给了\\chref{ch:zlb}讲过的前瞻指引", "ch66_zlb", "\\section{前瞻指引}"),
          ("欧元区取主要再融资利率，2024 年 9 月 18 日起为存款便利利率", "ch66_zlb", "欧洲中央银行（主要再融资利率，2024 年 9 月 18 日起为存款便利利率）"),
          ("\\chref{ch:eurocrisis}讲过，管理委员会是欧洲央行的决策机构", "ch69_eurocrisis", "管理委员会是欧洲央行的决策机构（本书的解读）"),
          ("\\chref{ch:zlb}讲过量化宽松与这类证券", "ch66_zlb", "机构抵押贷款支持证券"),
          ("泰勒（John B. Taylor，1946 年生）", "ch55_consensus", "泰勒（John B. Taylor，1946 年生）"),
          ("对 1990 年油价冲击的论证是，暂时的油价冲击不该引起加息", "ch55_consensus",
           "泰勒对 1990 年油价冲击的论证是，暂时的油价冲击不该引起加息"),
          ("\\chref{ch:oil}讲过那两次石油危机", "ch47_oil", "两次石油危机"),
          ("布兰查德 2021 年 2 月担心 1.9 万亿美元的方案规模太大", "ch73_pandemic", "为对 1.9 万亿美元方案的担忧辩护"),
          ("\\chref{ch:naturalrate}讲过适应性预期", "ch44_naturalrate", "\\textbf{适应性预期}（adaptive expectations）"),
          ("劳动市场的紧度是$\\theta\\equiv v/u$", "ch57_labor", "劳动市场的紧度是 $\\theta\\equiv v/u$"),
          ("菲利普斯（A. W. H. Phillips，1914—1975）", "ch38_phillips", "菲利普斯（A. W. H. Phillips，1914—1975）"),
          ("失业越少，工资涨得越快，而且越往左越陡", "ch38_phillips", "失业越少，工资涨得越快，而且越往左越陡"),
          ("贝弗里奇（William Beveridge，1879—1963）", "ch57_labor", "贝弗里奇（William Beveridge，1879—1963）"),
          ("\\chref{ch:labor}讲过以他命名的贝弗里奇曲线", "ch57_labor", "命名，叫贝弗里奇曲线"),
          ("工业生产者出厂价格指数（PPI）反映工业企业产品第一次出售时的出厂价格的变化", "ch72_chinacredit",
           "反映工业企业产品第一次出售时的出厂价格的变化"),
          ("实际利率约等于名义利率减去通胀", "ch03_prices", "i_t\\approx r_t+\\E_t\\pi_{t+1}"),
          ("$1+r=(1+i)/(1+\\pi)$", "ch03_prices", "1+r^{\\text{事后}}_t=\\frac{1+i_t}{1+\\pi_{t+1}}"),
          ("市场的通胀预期平均来说是对的，但不能预见十年里的大事", "ch03_prices", "市场的通胀预期平均来说是对的，但不能预见十年里的大事"),
          ("十年期收益率的全年平均，2021 年是 1.4\\%，2023 年是 4.0\\%，2025 年是 4.3\\%", "ch70_stagnation",
           "十年期收益率的全年平均，2021 年是 1.4\\%，2023 年是 4.0\\%，2025 年是 4.3\\%"),
          ("2025 年 8 月 22 日修改后的声明里，平均通胀的那些话已经没有了", "ch66_zlb", "2025 年 8 月 22 日修改后的声明里，这些话已经没有了"),
          ("鲍威尔（Jerome H. Powell，1953 年生）", "ch63_minsky", "鲍威尔（Jerome H. Powell，1953 年生）"),
          ("伯南克（Ben Bernanke，1953— ）", "ch28_depressionus", "伯南克（Ben Bernanke，1953— ）"),
          ("布兰查德（Olivier Blanchard，1948 年生）", "ch57_labor", "布兰查德（Olivier Blanchard，1948 年生）"),
          (NEXT, "ch75_fiscaldominance", "\\guidequestion{" + NEXT + "}")]
# the chapters this chapter names, with their files
LATER = {"ch:pandemic": "ch73_pandemic", "ch:consensus": "ch55_consensus", "ch:prices": "ch03_prices",
         "ch:multipliers": "ch68_multipliers", "ch:oil": "ch47_oil", "ch:zlb": "ch66_zlb",
         "ch:naturalrate": "ch44_naturalrate", "ch:labor": "ch57_labor", "ch:phillips": "ch38_phillips",
         "ch:chinacredit": "ch72_chinacredit", "ch:stagnation": "ch70_stagnation", "ch:eurocrisis": "ch69_eurocrisis",
         "ch:fiscaldominance": "ch75_fiscaldominance", "ch:fragmentation": "ch78_fragmentation"}
# the chapters that point here
POINTERS = ("ch01_intro", "ch03_prices", "ch38_phillips", "ch47_oil", "ch55_consensus", "ch57_labor", "ch66_zlb",
            "ch70_stagnation", "ch72_chinacredit", "ch73_pandemic", "ch78_fragmentation", "parts")
# the persons of this chapter with their dates: their first mention (as a person) gives them
PERSONS = (("鲍威尔", "鲍威尔（Jerome H. Powell，1953 年生）"), ("伯南克", "伯南克（Ben Bernanke，1953— ）"),
           ("布兰查德", "布兰查德（Olivier Blanchard，1948 年生）"), ("拉加德", "拉加德（Christine Lagarde，1956 年生）"),
           ("泰勒", "泰勒（John B. Taylor，1946 年生）"), ("菲利普斯(?!曲线)", "菲利普斯（A. W. H. Phillips，1914—1975）"),
           ("贝弗里奇", "贝弗里奇（William Beveridge，1879—1963）"), ("阿巴尔", "阿巴尔（Naci Ağbal，生卒年未详）"),
           ("卡夫哲奥卢", "卡夫哲奥卢（Şahap Kavcıoğlu，生卒年未详）"), ("埃尔坎", "埃尔坎（Hafize Gaye Erkan，1979 年生）"),
           ("董莉娟", "董莉娟（生卒年未详）"))


def book(F, Q):
    """Life dates and what other chapters tell."""
    t = tex_text()
    for here, ch, there_ in EVENTS:
        assert here in t, here
        assert there_ in chapter(ch), (ch, there_)
    assert chapter("ch73_pandemic").rstrip().endswith(GUIDE)
    named = set(re.findall(r"\\chref\{(ch:[^}]+)\}", t)) | set(re.findall(r"\\nameref\{(ch:[^}]+)\}", t))
    assert named == set(LATER), sorted(named ^ set(LATER))
    for label, ch in LATER.items():
        assert f"\\label{{{label}}}" in (ROOT / "zh" / f"{ch}.tex").read_text(encoding="utf-8"), (label, ch)
    for ch in POINTERS:
        assert re.search(r"\\(?:chref|ref|nameref)\{ch:inflation21\}", chapter(ch)), ch
    body = t[t.index("\\end{chapterguide}"):]
    for name, words in PERSONS:
        assert body.count(words) == 1, name
        first = re.search(name, body).start()
        plain = name.split("(")[0]
        assert first == body.index(words) + words.index(plain), name          # the first mention gives the dates
    # the Latin-script authors carry no dates; the Turkish governors' and Dong Lijuan's were not found
    assert "Benigno（" not in t and "Eggertsson（" not in t and "Kohn（" not in t
    say("阿巴尔与卡夫哲奥卢的生卒年，本书在美国国会图书馆的规范档里没有查到", "董莉娟的生卒年，国家统计局的解读页没有写，本书也没有查到",
        )
    said("那条记录的全名与央行名单上的相同，来源之一是她 2006 年在普林斯顿大学的博士论文", F["loc_erkan_diss"][0])
    has("loc_erkan_pu", "Princeton University Archives"), has("loc_erkan_src", "b. Apr. 12, 1979")
    has("loc_erkan_diss", "Decentralized enterprise risk, 2006")
    print(f"ok {len(EVENTS)} statements of other chapters, {len(LATER)} other chapters named, {len(POINTERS)} chapters "
          f"point here, {len(PERSONS)} persons first named with their dates")


# the bibliography item of each document of the snapshot
ITEM_OF = {"fed200916_74": "fomc2021stmt", "fed210428_74": "fomc2021stmt", "fed211103_74": "fomc2021stmt",
           "fed211215_74": "fomc2021stmt", "fed220316_74": "fomc2021stmt", "sep2103_74": "sep2021",
           "sep2112_74": "sep2021", "pc2112_74": "fomcpc2021dec", "jh21_74": "powell2021", "jh25_74": "powell2025",
           "ecb211216_74": "ecb2021dec", "ecb220721_74": "ecb2022jul", "ecb250630_74": "ecb2025",
           "bcb2103_74": "bcb2021", "tcmb2113_74": "cbrt2021", "tcmb2116_74": "cbrt2021", "tcmb2159_74": "cbrt2021",
           "tcmb2322_74": "cbrt2021", "tcmbgov_74": "cbrt2021", "nbsppi_74": "nbs2021oct", "nbscpi_74": "nbs2021oct",
           "nbsjd_74": "nbs2021oct", "bb23_74": "bb2023", "be25_74": "be2025", "ek23_74": "ek2023",
           "loc_lagarde74": "loc74", "loc_erkan74": "loc74"}
DATA_ITEMS = {"bis2026infl", "eurostat2026p"}
OWN = set(ITEM_OF.values()) | DATA_ITEMS
# the works of other chapters' blocks this chapter cites
OTHERS = {"bea2026m", "h15data", "pinksheet2026", "loc28", "loc38", "loc54", "loc57", "loc63"}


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
    off = OFFSETS[src]
    head = "摘要（PDF 第 1 页）与" if src in SPECIAL else ""
    printed = pages(src, r"p\. (\d+) \(PDF p\. \d+\)")
    if off == 0:
        return f"第 {printed} 页（印刷页码 = PDF 页码）"
    return (f"{head}第 {printed} 页（PDF 第 {pages(src, r'p. \d+ \(PDF p. (\d+)\)')} 页；"
            f"印刷页码 = PDF 页码 {'+' if off >= 0 else '−'} {abs(off)}）")


@lru_cache(maxsize=None)
def block() -> tuple[str, dict[str, str], dict[str, str]]:
    """The bibliography block of Chapter 74, its items and all items of the bibliography."""
    bib = (ROOT / "references_zh.tex").read_text(encoding="utf-8")
    start = bib.index("% ---- 第 74 章")
    following = re.search(r"^% ---- 第 \d+ 章", bib[start + 1:], re.MULTILINE)
    end = start + 1 + following.start() if following else bib.index("\\end{thebibliography}")
    text = bib[start:end]
    assert bib.index("% ---- 第 73 章") < start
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
    for words in ("Official publications of the United States", "Working papers in copyright",
                  "No figure, chart or table of any source is reproduced (rows of Table 1 and Table 4 of Benigno and "
                  "Eggertsson and of Table 1 of the Summaries of Economic Projections are cited for their numbers)",
                  "No row quotes an e-mail address, a telephone number",
                  "the Acknowledgments paragraph of Bernanke and Blanchard and the Brookings donor paragraph",
                  "the title-page footnote and affiliations of Benigno and Eggertsson",
                  "the acknowledgments of Eggertsson and Kohn", "the address, telephone and fax footer of the CBRT's pages",
                  "the contact block of the ECB's pages"):
        assert words in lic, words
    assert "@" not in str(m)
    for words in ("printed page = PDF page - 1", "printed page = PDF page + 6", "'A u g u s t 2 0 2 3'",
                  "rows bb_energy3 (PDF p. 26) and bb_energy2 (PDF p. 27)", "'November 03, 2021'",
                  "Lagarde's 'very unlikely' is her answer to a question", "the 202302 in its URL is the site's archive"):
        assert words in m["notes"], words
    text, items, allitems = block()
    assert FETCH in unescape(text) and FETCH_SERIES in unescape(text)
    for words in ("inflation21\\_facts", "inflation21\\_series", "stagnation\\_us", "oil\\_pinksheet"):
        assert words in text, words
    assert f"共 {len(items)} 条" in text
    assert set(items) == OWN, sorted(set(items) ^ OWN)
    for key in OWN - {"sep2021", "nbs2021oct", "loc74", "bis2026infl", "eurostat2026p"}:
        assert "正文里的中文是本书的翻译" in items[key], key
    assert "只短引，其余转述" in items["nbs2021oct"]
    for key in ("bb2023", "be2025", "ek2023"):
        assert "不随本书分发" in items[key] and "仍在版权期内" in items[key], key
    assert "doi:10.1257/mac.20230195" in items["bb2023"] and "17(3), 2025, pp. 1--35" in items["bb2023"]
    assert "发表的版本本书没有读" in items["bb2023"] and "doi:10.3386/w31197" in items["be2025"]
    for key in ("ecb2021dec", "ecb2022jul", "ecb2025"):
        assert "Reproduction is permitted provided that the source is acknowledged" in items[key], key
    assert "页脚的地址、电话与传真不引" in items["cbrt2021"]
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
    docs = _series_meta()["documents"]
    for name, item in (("cbpol.csv", "bis2026infl"), ("long_cpi.csv", "bis2026infl"),
                       ("sts_inppd_m.json", "eurostat2026p"), ("prc_hicp_manr.json", "eurostat2026p"),
                       ("NipaDataM.txt", "bea2026m"), ("SeriesRegister.txt", "bea2026m")):
        assert docs[name]["sha256"] in allitems[item], (name, item)
        assert unescape(docs[name]["url"]) in unescape(allitems[item]), (name, item)
    src = (ROOT / FETCH_SERIES).read_text(encoding="utf-8")
    for words in ("WS_CBPOL", "WS_LONG_CPI", "sts_inppd_m", "prc_hicp_manr", "NipaDataM.txt"):
        assert words in src, words
    for item in DATA_ITEMS:
        assert "inflation21\\_series.csv" in items[item] and "2026 年 12 月 17 日下载" in items[item], item
    assert "不是国际清算银行的官方译文" in items["bis2026infl"] and "本书计算" in items["eurostat2026p"]
    # the other chapters' items say what this chapter uses
    for item in OTHERS:
        assert "第 74 章另用" in allitems[item], item
    assert "inflation21\\_series.csv" in allitems["bea2026m"] and "stagnation\\_us.csv" in allitems["h15data"]
    cited = {k.strip() for c in re.findall(r"\\cite\{([^}]+)\}", tex_text()) for k in c.split(",")}
    assert cited <= set(allitems), sorted(cited - set(allitems))
    own = set(items)
    others = cited - own
    assert others == OTHERS, sorted(others ^ OTHERS)
    assert own <= cited, sorted(own - cited)
    print(f"ok {len(cited)} works cited, {len(items)} in the bibliography block of Chapter 74")


MARKERS = {"本书的解读": 33, "本书的计算": 31, "本书的概括": 12, "本书的设定": 3, "本书的核对": 10, "本书的推导": 1}
KEY_TERMS = (("核心通胀", "core inflation"), ("调和消费物价指数", "Harmonised Index of Consumer Prices，HICP"),
             ("灵活的平均通胀目标制", "flexible average inflation targeting"), ("缩减购债", "taper"),
             ("追补项", "catch-up term"), ("雇佣成本指数", "Employment Cost Index，ECI"),
             ("贝弗里奇门槛", "Beveridge threshold"))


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
                "解读说", "附注说", "法律说", "法案说", "报道说", "报道说明", "报表给出", "条例说", "摘要显示",
                "名单说", "报告显示", "战略说", "框架说"):
        assert bad not in t, bad
    # the book does not invent a reply for either side of a debate
    for bad in ("的一方可以说", "一方可以回应", "可以这样回应"):
        assert bad not in t, bad
    frame = re.compile(r"按[^，。；“”]{0,40}?的(?:说法|转述|解释|估计|叙述|描述|判断|概括|统计|数|记录|计算|整理|表|指数|数据库|定义|分类|综述|数据|区分|说明|模型|汇率|大事记|写法|日平均|月平均|口径|资产负债表|年表|模拟|设定|参数|预计|月度数据|整数|序列|工作簿|名义 GDP|日数据|审计|月度指数|数字|CPI 指数|乘数|奥肯定律|规定|实际价格|费雪关系|方程|名单)")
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
        if s.startswith("\\guideprereq{"):                     # the list of earlier chapters
            continue
        if s.startswith("\\cmprow{"):
            assert all(cell.count("；") <= 1 for cell in s.split("}{")), s
            continue
        assert s.count("；") <= 1, s
    assert t.count("\\begin{compare}") == 3 and t.count("\\begin{case}") == 1 and t.count("\\begin{pitfall}") == 0
    assert t.count("\\cmpsum{") == 3
    # each compare box is followed by its "% 据:" line
    raw = TEX.read_text(encoding="utf-8")
    assert len(re.findall(r"\\end\{compare\}\n% 据: ", raw)) == 3
    # a compare box comes after the terms it uses
    for term, box in (("追补项", "通胀的两种来源：给定工资下的价格冲击与劳动市场过热"),
                      ("灵活的平均通胀目标制", "美联储的框架：2020 年与 2025 年")):
        assert t.index("\\textbf{" + term + "}") < t.index(box), term
    assert t.index("\\begin{case}") < t.index("早动手与对着通胀降息：巴西与土耳其")
    assert t.count("\\begin{deeper}[史料说明]") == 1 and t.count("\\begin{deeper}") == 1
    assert t.count("\\begin{keyeq}") == 2 and t.count("\\begin{equation}") == 0 and t.count("\\begin{align}") == 0
    assert t.count("\\begin{example}") == 4 and t.count("\\fig{") == 3 and t.count("\\begin{table}") == 0
    for label in ("fig:infl_world", "fig:infl_bb", "fig:infl_ppi"):
        assert f"{{{label}}}" in t, label
    assert "\\figref{fig:infl_world}" in t and "\\figref{fig:infl_ppi}" in t
    for label in ("ex:inflation21-forecast", "ex:inflation21-feedback", "ex:inflation21-be", "ex:inflation21-real"):
        assert f"\\label{{{label}}}" in t, label
    assert "\\exref{ex:inflation21-feedback}" in t and "\\exref{ex:inflation21-be}" in t
    assert "\\eqref{eq:inflation21-bb}" in t and "\\label{eq:inflation21-be}" in t
    # the case box is outside the US and the UK
    case = t[t.index("\\begin{case}"):t.index("\\end{case}")]
    assert "土耳其" in case[:40]
    # the key terms are bold with their English name at first use (headings and the guide aside)
    body = t[t.index("\\end{chapterguide}"):]
    body = re.sub(r"\\(?:sub)*section\{[^}]*\}", lambda m_: " " * len(m_.group(0)), body)
    for term, en in KEY_TERMS:
        bold = f"\\textbf{{{term}}}（{en}）"
        assert t.count(bold) == 1, bold
        assert body.index(term) == body.index(bold) + len("\\textbf{"), term
    # the colours of the captions (STYLE §7)
    for words in ("朱红色", "琥珀色虚线", "浅朱红色细线", "蓝色", "浅蓝色细线", "灰色点线"):
        assert words in t, words
    # the BIS's terms: the caption says the Chinese is not the BIS's translation
    k = t.index("\\fig{infl_world}")
    cap = t[k:t.index("{fig:infl_world}", k)]
    assert "不是国际清算银行的官方译文" in cap and "国际清算银行" in cap
    print("ok " + "，".join(f"{w_} {t.count(w_)}" for w_ in MARKERS))


def main() -> None:
    df = _rows()
    F, Y, Q = facts(), years(), quotes()
    check_readings(df)
    check_text(df)
    check_data()
    example_forecast(F)
    example_feedback(F)
    example_be(F)
    example_real(F)
    for part in (guide, opening, world, figure_world, framework, transitory, tightening, bb_section, steep,
                 ppi_section, emerging, review, debate, sources_box, legacy, takeaways, ending, headings):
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
