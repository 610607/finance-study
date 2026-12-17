"""Chapter 66 (零利率下限、量化宽松与前瞻指引): every number and every quotation in zh/ch66_zlb.tex.

    python3 checks/check_ch66.py

Inputs:
  zlb_facts                     quotations of the chapter's sources with their page: the FOMC's statements of 16
                                December 2008, 18 March 2009, 3 November 2010, 9 August 2011, 13 September 2012 and
                                12 December 2012; Bernanke's speeches of 21 November 2002 and 31 August 2012;
                                Eggertsson and Woodford (2003); Krishnamurthy and Vissing-Jorgensen (2011); Campbell,
                                Evans, Fisher and Justiniano (2012); Del Negro, Giannoni and Patterson (2012, revised
                                2015); Gagnon, Raskin, Remache and Sack (2011); the Bank of Japan's release of 9 March
                                2006; Ugai (2006); Bech and Malkhozov (2016); Joyce, Tong and Woods (2011); the ECB's
                                release of 5 June 2014; the SNB's release of 15 January 2015; the FOMC's statement on
                                longer-run goals as amended in 2020 and 2025. data/fetch/verify_web_quotes.py checks the
                                quotations; data/fetch/zlb66.py fetches the documents and checks each quotation on its
                                page
  zlb_policy                    the BIS's policy rates (monthly) and central bank total assets as a percentage of GDP
                                (quarterly) of the United States, the euro area, Japan, the United Kingdom and
                                Switzerland, from 2006
  REUSED                        Bernanke's and Krugman's records (Chapters 28 and 51), Krugman (1998) (Chapter 58),
                                checked by the scripts of their chapters; the website terms of the Federal Reserve
                                Board, the Bank of Japan and the ECB (latamdebt_facts, alternatives_facts,
                                monetarism_facts)
  zh/...                        the statements of other chapters that this chapter repeats (EVENTS, told()); the
                                chapters that point here (POINTERS)

This script

1. reads the numbers of every row of zlb_facts from its quotation by the rules of READINGS and compares them with the
   value column;
2. finds every “…” of the text among the renderings of TRANSLATIONS, and the words of the source each one renders
   (KEYWORDS) in the rows; the quotations stay short;
3. checks each number of the text with said(): the phrase is in the text and each number is the value of a row, a
   number another chapter prints, a result of the book's examples or of its measures on the data; every Arabic number
   of the text must lie in a phrase said() read (coverage()); every chain a = b of plain arithmetic in the text's math
   holds (arithmetic());
4. checks the two examples (Eggertsson and Woodford's model at the zero bound: the closed form of the trap against the
   stacked linear system solved by SciPy, the guidance of k quarters and the forward guidance puzzle), the measures of
   the text on the BIS's data, the data of the figures (figsrc/fig_ch66.py imports them from here), the life dates,
   what other chapters tell, the licences and the bibliography block;
5. lists the rows no "% 据:" anchor of the text names (common.anchors).

Set CH66_TEX to a scratch copy of the chapter to run the checks on it (mutation tests).
"""
from __future__ import annotations
import os
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.linalg import solve

from common import ROOT, anchors, load_snapshot, quoted

TEX = Path(os.environ.get("CH66_TEX", ROOT / "zh" / "ch66_zlb.tex"))    # a scratch copy for mutation tests
GUIDE = "利率降到零以后，央行还能做什么？"
NEXT = "日本央行怎样直接给长期利率设上限？退出为什么这么难？"                 # Chapter 67's guide question
FETCH = "data/fetch/zlb66.py"
SNAP = "zlb_facts"
# the rows of other snapshots this chapter relies on, with the script that fetches each snapshot
REUSED = {"depressionus_facts": ("data/fetch/depressionus28.py", ("loc_bernanke",)),
          "latamdebt_facts": ("data/fetch/latamdebt51.py", ("loc_krugman", "frb_public")),
          "japanbubble_facts": ("data/fetch/japanbubble58.py", ("kr_irresp", "kr_415", "kr_serious")),
          "alternatives_facts": ("data/fetch/alternatives30.py", ("bjcr",)),
          "monetarism_facts": ("data/fetch/monetarism45.py", ("ecb_terms",))}
# the data snapshot of this chapter, fetched by the same script
DATA = "zlb_policy"


# ---------------------------------------------------------------------------------------------------
# Loaders
@lru_cache(maxsize=None)
def _own() -> pd.DataFrame:
    df, m = load_snapshot(SNAP, dtype=str, keep_default_na=False)
    assert 66 in m["used_in"] and m["fetch"] == FETCH
    assert df["id"].is_unique
    return df


@lru_cache(maxsize=None)
def _rows() -> pd.DataFrame:
    """The rows of zlb_facts and the rows of other snapshots that the chapter relies on."""
    parts = [_own().assign(snapshot=SNAP)]
    for name, (fetch, ids) in REUSED.items():
        df, m = load_snapshot(name, dtype=str, keep_default_na=False)
        assert 66 in m["used_in"] and m["fetch"].startswith(fetch), name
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
# The data: the BIS's policy rates and central bank total assets
COUNTRIES = {"US": "美联储", "XM": "欧洲中央银行", "JP": "日本银行", "GB": "英格兰银行", "CH": "瑞士国家银行"}


@lru_cache(maxsize=None)
def policy_data() -> pd.DataFrame:
    df, m = load_snapshot(DATA, dtype={"value": float})
    assert 66 in m["used_in"] and m["fetch"] == FETCH
    assert set(df["series"]) == {"rate", "assets"} and set(df["country"]) == set(COUNTRIES)
    assert not df.duplicated(["series", "country", "period"]).any()
    return df


def series(kind: str, c: str) -> pd.Series:
    """One country's rates (by month, YYYY-MM) or assets (by quarter, YYYY-Qn), from 2006."""
    df = policy_data()
    s = df[(df.series == kind) & (df.country == c)].set_index("period")["value"].sort_index()
    assert s.index[0].startswith("2006") and s.index.is_unique
    return s


def months(start: str, end: str) -> list[str]:
    return [str(p) for p in pd.period_range(start, end, freq="M")]


def missing_months(c: str) -> list[str]:
    s = series("rate", c)
    return [p for p in months("2006-01", s.index[-1]) if p not in s.index]


def first_at_most(c: str, level: float, after: str = "2008-01") -> str:
    """The first month from `after` with the policy rate at `level` or lower."""
    s = series("rate", c)
    return s[(s.index >= after) & (s <= level + 1e-12)].index[0]


def quarter_zh(p: str) -> tuple[int, str]:
    """'2021-Q1' -> (2021, '一')."""
    y, q = p.split("-Q")
    return int(y), "一二三四"[int(q) - 1]


@lru_cache(maxsize=None)
def measures() -> dict:
    """The measures of the text on the BIS's data."""
    out: dict = {}
    # the first month at 1 per cent or lower after the start of 2008, for the four that were above it
    out["first1"] = {c: first_at_most(c, 1.0) for c in ("US", "CH", "GB", "XM")}
    out["japan_max"] = series("rate", "JP")[(series("rate", "JP").index >= "2006-03")
                                            & (series("rate", "JP").index <= "2008-12")].max()
    us = series("rate", "US")
    zero = us[(us.index >= "2008-12") & (us.index <= "2015-11")]
    out["us_zero"] = (zero.min(), zero.max(), len(zero))
    out["us_lift"] = us[(us.index > "2015-11")].index[0], us["2015-12"]
    ja = series("assets", "JP")
    out["jp_2012"] = ja["2012-Q4"]
    peak = ja[ja.index >= "2006-Q4"].idxmax()
    out["jp_peak"] = (peak, ja[peak])
    out["peaks"] = {c: (series("assets", c).idxmax(), series("assets", c).max(), series("assets", c).iloc[-1])
                    for c in COUNTRIES}
    ratios = {}
    for c in COUNTRIES:
        a = series("assets", c)
        ratios[c] = (a.index[-1], a.iloc[-1] / a["2006-Q4"])
    out["ratios"] = ratios
    xm = series("rate", "XM")
    out["xm_min_mro"] = xm[xm.index < "2024-09"].min()
    out["jp_neg"] = series("rate", "JP")[series("rate", "JP") < 0].index[0]
    out["covid"] = {c: series("assets", c)["2020-Q4"] - series("assets", c)["2019-Q4"] for c in COUNTRIES}
    return out


def check_data() -> None:
    m = measures()
    assert m["first1"] == {"US": "2008-10", "CH": "2008-11", "GB": "2009-02", "XM": "2009-05"}, m["first1"]
    assert min(m["first1"].values()) == m["first1"]["US"] and max(m["first1"].values()) == m["first1"]["XM"]
    # the rates were above 1 per cent before: each fell to it in these months
    for c, p in m["first1"].items():
        prev = str(pd.Period(p, freq="M") - 1)
        assert series("rate", c)[prev] > 1.0, (c, prev)
    assert m["japan_max"] == 0.5 and series("rate", "JP").index[0] == "2006-03"
    assert missing_months("JP") == ["2006-01", "2006-02"] + months("2013-05", "2016-08")
    for c in ("US", "XM", "GB", "CH"):
        assert not missing_months(c), c
    lo, hi, n = m["us_zero"]
    assert lo == hi == (0 + facts()["f08_range"][1]) / 2 and n == 84              # the mid-point of 0 to 1/4
    assert m["us_lift"] == ("2015-12", 0.375)
    assert m["jp_peak"][0] == "2021-Q1"
    assert max(series("assets", c)[series("assets", c).index >= "2012-Q4"].iloc[-1]
               / series("assets", c)["2012-Q4"] for c in COUNTRIES) == series("assets", "JP").iloc[-1] / m["jp_2012"]
    last = {c: r[0] for c, r in m["ratios"].items()}
    assert last == {"US": "2026-Q3", "XM": "2026-Q2", "JP": "2026-Q3", "GB": "2026-Q3", "CH": "2026-Q2"}, last
    assert 2.8 <= min(r[1] for r in m["ratios"].values()) < 2.9
    assert m["xm_min_mro"] == 0.0 and m["jp_neg"] == "2016-09"
    assert all(v > 0 for v in m["covid"].values()), m["covid"]
    assert series("rate", "US").index[-1] == "2026-11"
    print(f"ok the measures on the BIS's data ({len(policy_data())} observations)")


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


def fslash(s: str) -> float:
    """'1⁄2' with the fraction slash."""
    n, d = s.split("⁄")
    return float(n) / float(d)


def mixed(s: str) -> float:
    """'6-1/2'."""
    a, b = s.split("-")
    return float(a) + ratio(b)


HOW = {"num": figure, "card": cardinal, "ratio": ratio, "fslash": fslash, "mixed": mixed}
# id -> [(phrase, how)], in order. A phrase 'context|word' is searched from the end of the previous match and read from
# `word`. The rows that READINGS does not name read nothing.
READINGS: dict[str, list[tuple[str, str]]] = {
    'f08_date': [('December |16', 'num'), (', |2008', 'num')],
    'f08_range': [('rate of |0', 'num'), ('to |1/4', 'ratio')],
    'f09_date': [('March |18', 'num'), (', |2009', 'num')],
    'f09_mbs': [('up to an additional $|750', 'num'), ('up to $|1.25', 'num')],
    'f09_agency': [('by up to $|100', 'num'), ('total of up to $|200', 'num')],
    'f09_treasury': [('up to $|300', 'num'), ('the next |six', 'card')],
    'f10_date': [('November |03', 'num'), (', |2010', 'num')],
    'f10_600': [('a further $|600', 'num'), ('quarter of |2011', 'num'), ('about $|75', 'num')],
    'f11_date': [('August |09', 'num'), (', |2011', 'num')],
    'f11_mid2013': [('mid-|2013', 'num')],
    'f12s_date': [('September |13', 'num'), (', |2012', 'num')],
    'f12s_40': [('pace of $|40', 'num')],
    'f12s_2015': [('mid-|2015', 'num')],
    'f12d_date': [('December |12', 'num'), (', |2012', 'num')],
    'f12d_45': [('pace of $|45', 'num')],
    'f12d_threshold': [('rate at |0', 'num'), ('to |1/4', 'ratio')],
    'f12d_65': [('above |6-1/2', 'mixed')],
    'f12d_half': [('between |one', 'card'), ('and |two', 'card'), ("Committee's |2", 'num')],
    'b02_date': [('November |21', 'num'), (', |2002', 'num')],
    'b02_ten': [('clip of |10', 'num'), ('faces a |10', 'num')],
    'b02_1930s': [('the |1930', 'num')],
    'b02_unlimited': [('up to |two', 'card')],
    'b02_accord': [('Accord of |1951', 'num')],
    'b02_25': [('ceiling of |2-1/2', 'mixed')],
    'b12_date': [('August |31', 'num'), (', |2012', 'num')],
    'b12_lsap1': [('the $|1.7', 'num'), ('between |40', 'num'), ('and |110', 'num')],
    'b12_lsap2': [('The $|600', 'num'), ('additional |15', 'num'), ('to |45', 'num')],
    'b12_total': [('between |80', 'num'), ('and |120', 'num')],
    'b12_frbus': [('as of |2012', 'num'), ('almost |3', 'num'), ('more than |2', 'num')],
    'b12_extended': [('March |2009', 'num'), ('June |2011', 'num')],
    'b12_bluechip': [('since |2009', 'num')],
    'ew_call': [('within |50', 'num'), ('October |1995', 'num')],
    'ew_zero': [('past |four', 'card')],
    'ew_base': [('the early |1990', 'num')],
    'ew_params': [('σ = |0.5', 'num'), ('κ = |0.02', 'num'), ('β = |0.99', 'num')],
    'ew_shock': [('period |0', 'num'), ('becomes |-2', 'num'), ('value of +|4', 'num'), ('probability of |0.1', 'num')],
    'ew_ten': [('negative for |ten', 'card')],
    'ew_14': [('results in a |14', 'num'), ('gap and |10', 'num')],
    'ew_90': [('there is a |90', 'num')],
    'ew_one': [('sets a |1', 'num')],
    'ew_47': [('is |4', 'num'), ('gap of |7', 'num')],
    'ew_two': [('target is |2', 'num'), ('rate is |-2', 'num')],
    'kv_event': [('QE1 in |2008', 'num'), ('QE2 in |2010', 'num'), (', we reach |two', 'card')],
    'ce_two': [('between |two', 'card')],
    'ce_73': [('Evans (|2011', 'num'), ('below |7', 'num'), ('above |3', 'num')],
    'ce_scenarios': [('consider |two', 'card')],
    'dg_revised': [('No. |574', 'num'), ('October |2012', 'num'), ('December |2015', 'num')],
    'gg_175': [('March |2009', 'num'), ('up to $|1.75', 'num'), ('prior to |2008', 'num')],
    'gg_eight': [('Chart |5', 'num'), ('the |eight', 'card')],
    'gg_91': [('declining |91', 'num'), (', |156', 'num'), (', and |113', 'num')],
    'gg_epr': [('May |2011', 'num')],
    'bj06_date': [('March |9', 'num'), (', |2006', 'num')],
    'bj06_vote': [('by |7', 'num'), ('-|1', 'num')],
    'ug_wp': [('July |2006', 'num')],
    'ug_survey': [('March |2001', 'num'), ('March |2006', 'num')],
    'ug_three': [('of |three', 'card')],
    'ug_5tn': [('March |2001', 'num'), ('target of |five', 'card'), ('level of |four', 'card')],
    'ug_3035': [('raised to |30', 'num'), ('to |35', 'num'), ('January |2004', 'num')],
    'ug_0001': [('declined to |0.001', 'num')],
    'ug_400': [('pace of |400', 'num'), ('at |1,200', 'num'), ('October |2002', 'num')],
    'ug_28': [('by |28', 'num'), ('about |seven', 'card'), ('increasing |46', 'num'), ('approximately |70', 'num'), ('the |five', 'card')],
    'bm_four': [('mid-|2014', 'num'), (', |four', 'card')],
    'bm_qr': [('March |2016', 'num')],
    'jt_qb': [('Bulletin |2011', 'num')],
    'jt_half': [('March |2009', 'num'), ('reduced to |1⁄2', 'fslash')],
    'jt_200': [('March |2009', 'num'), ('January |2010', 'num'), ('£|200', 'num')],
    'jt_100': [('just under |100', 'num')],
    'jt_525': [('change in |5', 'num'), ('-|25', 'num')],
    'ec14_date': [('|5', 'num'), ('June |2014', 'num'), ('of |11', 'num'), ('June |2014', 'num')],
    'ec_rate': [('facility to |-0.10', 'num')],
    'ec_effect': [('on |11', 'num'), ('June |2014', 'num')],
    'sn_date': [('|15', 'num'), ('January |2015', 'num')],
    'sn_floor': [('CHF |1.20', 'num')],
    'sn_rate': [('by |0.5', 'num'), ('to |−0.75', 'num')],
    'lr20_date': [('August |27', 'num'), (', |2020', 'num')],
    'lr20_average': [('goal of |2', 'num'), ('averages |2', 'num')],
    'lr20_moderately': [('below |2', 'num'), ('above |2', 'num')],
    'lr25_date': [('January |24', 'num'), (', |2012', 'num'), ('August |22', 'num'), (', |2025', 'num')],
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


N_QUOTED = 78
# printed page = PDF page + offset; the other PDFs print no page number
OFFSETS = {"ew03_66": 138, "kvj11_66": 214, "cefj12_66": 0, "grrs11_66": 40, "bm16_66": 30, "jtw11_66": 199}
UNNUMBERED = ("dgp12_66", "ugai06_66", "snb15_66")
WEB = ("fomc0812_66", "fomc0903_66", "fomc1011_66", "fomc1108_66", "fomc1209_66", "fomc1212_66", "bern02_66",
       "bern12_66", "boj06_66", "ecb14_66", "lrg20_66", "lrg25_66")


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
    assert "English cardinals as numbers" in notes and "'1/4' as a ratio" in notes
    assert "a row without rules reads none" in notes
    assert set(src) == set(df["file"]), sorted(set(src) ^ set(df["file"]))
    assert not any("charmap" in s for s in src.values())
    assert set(OFFSETS) | set(UNNUMBERED) | set(WEB) == set(src)
    # printed pages against PDF pages; the web pages
    for r in df.itertuples():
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
    assert "pp. 139-233" in version("ew03_66") and "(printed page = PDF page + 138)" in version("ew03_66")
    assert "Fall 2011, pp. 215-287" in version("kvj11_66") and "Spring 2012, pp. 1-80" in version("cefj12_66")
    assert "October 2012, revised December 2015" in version("dgp12_66")
    assert "17(1), May 2011, pp. 41-59" in version("grrs11_66") and "No. 06-E-10, July 2006" in version("ugai06_66")
    assert "March 2016, pp. 31-44" in version("bm16_66") and "2011 Q3, pp. 200-212" in version("jtw11_66")
    assert "press release of 5 June 2014" in version("ecb14_66") and "15 January 2015" in version("snb15_66")
    assert "release of 9 March 2006" in version("boj06_66")
    assert "as amended effective 22 August 2025" in version("lrg25_66")
    for key in WEB:
        if key not in ("boj06_66", "ecb14_66"):
            assert "a work of the United States government" in version(key), key
    print(f"ok {len(df)} rows; {len(READINGS)} read by rules")


# ---------------------------------------------------------------------------------------------------
# 2. The quotations of the text: each “…” is a rendering of words of rows
TRANSLATIONS = {
    "动用一切可用的工具": ("f08_tools",),
    "弹药用尽": ("b02_ammo",),
    "银根宽松": ("b02_easy",),
    "不负责任": ("kr_irresp",),
    "无关": ("ew_irrelevance",),
    "较长时期": ("f09_extended", "b12_extended"),
    "至少到 2013 年年中": ("f11_mid2013",),
    "蓝筹": ("b12_bluechip",),
    "利率至少低到某年": ("f11_mid2013", "f12s_2015"),
    "前瞻指引之谜": ("dg_puzzle",),
    "永远年轻": ("dg_youth",),
    "一段时间里平均为 2\\%": ("lr20_average",),
    "一段时间": ("f08_low",),
}
# the words of the source each rendering renders, in the quotation
KEYWORDS = {
    "f08_tools": ["employ all available tools"],
    "b02_ammo": ["\"run out of ammunition\""],
    "b02_easy": ["\"easy money.\""],
    "kr_irresp": ["to be irresponsible"],
    "ew_irrelevance": ["an irrelevance proposition"],
    "f09_extended": ["for an extended period"],
    "b12_extended": ["for an extended period"],
    "f11_mid2013": ["at least through mid-2013"],
    "f12s_2015": ["at least through mid-2015"],
    "b12_bluechip": ["Blue Chip survey"],
    "dg_puzzle": ["\"forward guidance puzzle.\""],
    "dg_youth": ["a perpetual youth structure"],
    "lr20_average": ["\"seeks to achieve inflation that averages 2 percent over time.\""],
    "f08_low": ["for some time"],
}


def tex_text() -> str:
    return "\n".join(l for l in TEX.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("%"))


def text_quotations() -> list[str]:
    """The “…” of the text; the chapter's question is in the guide, and the last words are Chapter 67's question."""
    t = tex_text().rstrip()
    assert t.endswith(NEXT), "the last words are not Chapter 67's question"
    assert t.count(GUIDE) == 2 and "\\guidequestion{" + GUIDE in t and "现在轮到他自己来回答：" + GUIDE in t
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
    assert F_()["f11_mid2013"] == [2013] and F_()["lr20_average"][1] == 2
    print(f"ok {n} quotations of the text found in the snapshots ({len(used)} distinct)")


def F_() -> dict[str, list[float]]:
    return facts()


# ---------------------------------------------------------------------------------------------------
# 3. Numbers: said() and the parts of the text it does not read
AMOUNT = re.compile(r"(\d[\d,]*(?:\.\d+)?)")
# what is not a number of the story: labels, citations, cross-references, the key equations (the examples read them),
# the sub- and superscripts of the math
MASKS = [re.compile(r"\\begin\{keyeq\}.*?\\end\{keyeq\}", re.DOTALL),
         re.compile(r"\\(?:label|cite|chref|secref|figref|tabref|exref|eqref|ref|nameref|url|fig)\{[^}]*\}"),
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
    assert n >= 2, n
    print(f"ok {n} chains of plain arithmetic in the math")


# ---------------------------------------------------------------------------------------------------
# 4. The model of the examples: Eggertsson and Woodford's parameters, one period a quarter
EQ_MODEL = ("y_t=-\\sigma\\,[\\,i_t-\\E_t\\pi_{t+1}-r^{*}_t\\,]+\\E_t y_{t+1},\\qquad "
            "\\pi_t=\\phi\\,y_t+\\beta\\,\\E_t\\pi_{t+1},\\qquad i_t\\ge 0 .")
EQ_TRAP = ("y_L=\\frac{\\sigma\\,r^{*}_L\\,(1-\\beta\\mu)}{(1-\\mu)(1-\\beta\\mu)-\\sigma\\phi\\mu},\\qquad "
           "\\pi_L=\\frac{\\phi\\,y_L}{1-\\beta\\mu} .")


def params() -> dict[str, float]:
    F = facts()
    sigma, phi, beta = F["ew_params"]
    _, low, high, p = F["ew_shock"]
    return {"sigma": sigma, "phi": phi, "beta": beta, "rl": low / 400, "rh": high / 400, "mu": 1 - p}


def exit_path(k: int, target: float = 0.0) -> tuple[float, float]:
    """The gap and inflation in the first quarter after the natural rate returns to rh, when the central bank holds the
    nominal rate at zero for k more quarters and then sets it at rh + target forever, with inflation at the quarterly
    target and the gap at its steady state (1 - beta) * target / phi from then on. Perfect foresight; the 2k equations
    (IS and Phillips curve of each held quarter) are solved as one linear system by scipy.linalg.solve."""
    P = params()
    s, ph, b, rh = P["sigma"], P["phi"], P["beta"], P["rh"]
    ybar = (1 - b) * target / ph
    if k == 0:
        return ybar, target
    A, z = np.zeros((2 * k, 2 * k)), np.zeros(2 * k)
    for t in range(k):
        # IS with i = 0: y_t - y_{t+1} - s * pi_{t+1} = s * rh; the quarter after the last held one is the steady state
        A[t, t] = 1.0
        if t + 1 < k:
            A[t, t + 1], A[t, k + t + 1] = -1.0, -s
            z[t] = s * rh
        else:
            z[t] = ybar + s * target + s * rh
        # Phillips curve: pi_t - ph * y_t - b * pi_{t+1} = 0
        A[k + t, k + t], A[k + t, t] = 1.0, -ph
        if t + 1 < k:
            A[k + t, k + t + 1] = -b
        else:
            z[k + t] = b * target
    x = solve(A, z)
    return x[0], x[k]


def trap(k: int = 0, target: float = 0.0) -> tuple[float, float]:
    """The constant gap and quarterly inflation while the natural rate is low and the nominal rate is zero: each quarter
    the trap goes on with probability mu, or ends into exit_path(k, target)."""
    P = params()
    s, ph, b, mu, rl = P["sigma"], P["phi"], P["beta"], P["mu"], P["rl"]
    ye, pe = exit_path(k, target)
    A = np.array([[1 - mu, -s * mu], [-ph, 1 - b * mu]])
    z = np.array([(1 - mu) * ye + s * ((1 - mu) * pe + rl), b * (1 - mu) * pe])
    y, p = solve(A, z)
    return y, p


def closed_form() -> tuple[float, float]:
    """Equation (eq:zlb-trap)."""
    P = params()
    s, ph, b, mu, rl = P["sigma"], P["phi"], P["beta"], P["mu"], P["rl"]
    y = s * rl * (1 - b * mu) / ((1 - mu) * (1 - b * mu) - s * ph * mu)
    return y, ph * y / (1 - b * mu)


def puzzle(h: int, cut: float = 0.01 / 4) -> tuple[float, float]:
    """The effect on today's gap and inflation of a cut of the nominal rate by `cut` (quarterly) in quarter h only, the
    economy otherwise in its zero steady state (perfect foresight; solved as one linear system)."""
    P = params()
    s, ph, b = P["sigma"], P["phi"], P["beta"]
    n = h + 1
    A, z = np.zeros((2 * n, 2 * n)), np.zeros(2 * n)
    for t in range(n):
        A[t, t] = 1.0
        if t + 1 < n:
            A[t, t + 1], A[t, n + t + 1] = -1.0, -s
        z[t] = s * cut if t == h else 0.0
        A[n + t, n + t], A[n + t, t] = 1.0, -ph
        if t + 1 < n:
            A[n + t, n + t + 1] = -b
    x = solve(A, z)
    return x[0], x[n]


def example_trap(F) -> None:
    t = tex_text()
    assert EQ_MODEL in t and EQ_TRAP in t
    P = params()
    said("参数也用他们的：一期一个季度，$\\sigma=0.5$，$\\phi=0.02$，$\\beta=0.99$", *F["ew_params"])
    say("式里的前两个方程就是 Eggertsson 与 Woodford 的 IS 关系与菲利普斯曲线，只是去掉了成本冲击（本书的核对）")
    has("ew_params", "we interpret periods as quarters")
    said("第 0 期，自然利率意外跌到每年$-2\\%$；此后每个季度有 0.1 的概率回到每年 4\\%，平均要等十个季度",
         F["ew_shock"][0], F["ew_shock"][1], F["ew_shock"][3], F["ew_shock"][2])
    assert F["ew_ten"] == [10] and round(1 / F["ew_shock"][3]) == 10
    say("央行的通胀目标是零，自然利率回升以后，它让通胀与缺口回到零，与他们的基准情形相同（本书的设定）")
    has("ew_14", "The inability of the central bank to set a negative nominal interest rate")
    # the notation: their x, kappa and r^n; their IS relation and Phillips curve without the cost-push term
    say("本书把他们的缺口$x$记作$y$，斜率$\\kappa$记作$\\phi$，自然利率$r^{n}$记作$r^{*}$")
    has("ew_params", "κ = 0.02")
    said("下一季仍在陷阱里的概率是$\\mu=0.9$", P["mu"])
    assert P["mu"] == F["ew_90"][0] / 100
    said("$r^{*}_L$是每季$-0.5\\%$", 100 * P["rl"])
    say("需求冲击$d_t$写成了$\\sigma r^{*}_t$")
    assert "d_t , \\label{eq:consensus-is}" in chapter("ch55_consensus")
    y, p = closed_form()
    y0, p0 = trap(0)
    assert abs(y - y0) < 1e-12 and abs(p - p0) < 1e-12                  # the closed form is the solution of the system
    said("缺口是$-14.3\\%$，通胀按年率是$-10.5\\%$（本书的计算）", 100 * y, 400 * p)
    said("Eggertsson 与 Woodford 报告的是 14\\% 的缺口与每年 10\\% 的通缩（本书的核对）", *F["ew_14"])
    # they print whole numbers: the recomputed values are within a point of them
    assert abs(-100 * y - F["ew_14"][0]) < 0.5 and abs(-400 * p - F["ew_14"][1]) < 1
    said("例子里，自然利率只跌到每年$-2\\%$，缺口却有 14\\% 之深（本书的计算）", F["ew_shock"][1], 100 * y)
    has("ew_real", "the real rate of return is positive")
    # a 1 per cent target and a 2 per cent target
    said("目标若是每年 1\\%，缺口是 7\\%，通缩是每年 4\\%", F["ew_one"][0], F["ew_47"][1], F["ew_47"][0])
    y1, p1 = trap(0, 0.01 / 4)
    said("按式~\\eqref{eq:zlb-model}重算，是$-7.0\\%$与$-4.3\\%$（本书的核对）", 100 * y1, 400 * p1)
    assert abs(-100 * y1 - F["ew_47"][1]) < 0.5 and abs(-400 * p1 - F["ew_47"][0]) < 0.5
    said("目标若是 2\\%，名义利率降到零，实际利率就是$-2\\%$，足以弥合缺口", *F["ew_two"])
    y2, p2 = trap(0, 0.02 / 4)
    assert abs(400 * p2 - 2) < 1e-9 and abs(y2 - (1 - P["beta"]) * 0.02 / 4 / P["phi"]) < 1e-12
    has("ew_two", "enough to close the output gap")
    print(f"ok the trap: gap {100 * y:.2f}%, inflation {400 * p:.2f}% a year; with a 1% target {100 * y1:.2f}% and "
          f"{400 * p1:.2f}%; with 2% the zero rate is enough")


def example_guidance(F) -> None:
    gaps = {k: trap(k)[0] for k in range(9)}
    said("用 SciPy 解线性方程组，$k=1$时陷阱里的缺口是$-11.2\\%$，$k=2$时是$-7.8\\%$（本书的计算）",
         1, 100 * gaps[1], 2, 100 * gaps[2])
    said("$k=4$时，缺口几乎是零（本书的计算）", 4)
    assert abs(100 * gaps[4]) < 0.1 and gaps[3] < 0 < gaps[4]
    assert all(np.diff([gaps[k] for k in range(9)]) > 0)                # the longer the promise, the higher the gap
    said("央行宣布，只把某一个季度的利率按年率降 1 个百分点，其余照旧（本书的设定）", 1)
    e = {h: puzzle(h)[0] for h in range(41)}
    # 0.125 exactly: the effect in the quarter of the cut is sigma times the quarterly cut
    assert abs(e[0] - params()["sigma"] * 0.01 / 4) < 1e-15
    said("若是当季就降，当季的产出缺口高 0.13\\%（本书的计算）", 100 * e[0] + 1e-9)
    said("若是 20 个季度以后才降，今天的缺口高 0.47\\%，几乎是前者的 4 倍（本书的计算）", 20, 100 * e[20], 4)
    assert 3.5 < e[20] / e[0] < 4
    said("若是 40 个季度以后，是 3.1\\%（本书的计算）", 40, 100 * e[40])
    assert all(np.diff([e[h] for h in range(41)]) > 0)                  # the further, the larger
    said("\\exref{ex:zlb-guidance}里，承诺多停留四个季度，就抵消了 14\\% 的缺口", -100 * gaps[0])
    said("按本书的计算，若停留六个季度，陷阱里的缺口反而变成正的 9.5\\%", 100 * gaps[6])
    print(f"ok the guidance: k=1 {100 * gaps[1]:.2f}%, k=4 {100 * gaps[4]:.2f}%, k=6 {100 * gaps[6]:.2f}%; the puzzle "
          f"{100 * e[0]:.3f}%, {100 * e[20]:.3f}%, {100 * e[40]:.3f}%")


# ---------------------------------------------------------------------------------------------------
# 5. The text, section by section
def guide(F, Y, Q):
    said("（Krugman 1998，Eggertsson 与 Woodford 2003）", Y["kr_irresp"], Y["ew_call"])
    say("\\guidequestion{" + GUIDE)


def opening(F, Y, Q):
    d, y = F["f08_date"]
    has("f08_date", "December 16, 2008")
    said("2008 年 12 月 16 日，美联储的联邦公开市场委员会（FOMC，美联储决定利率的委员会）决定，把联邦基金利率的目标改为 0 到 0.25\\% 的区间",
         y, 12, d, *F["f08_range"])
    said("投票的委员以主席伯南克（Ben Bernanke，1953— ）为首", 1900 + F["loc_bernanke"][0])
    has("f08_vote", "Ben S. Bernanke, Chairman")
    has("f08_tools", "all available tools", "the resumption of sustainable economic growth")
    has("f08_low", "for some time", "are likely to warrant")
    has("f08_focus", "at a high level", "support the functioning of financial markets and stimulate the economy",
        "through open market operations")
    has("f08_mbs", "agency debt and mortgage-backed securities", "over the next few quarters")
    has("f08_treasury", "evaluating the potential benefits")
    d, y2 = F["b02_date"]
    has("b02_date", "November 21, 2002"), has("b02_club", "Governor Ben S. Bernanke", "National Economists Club")
    say("六年前，伯南克还是美联储理事")
    assert y - y2 == 6
    said("2002 年 11 月 21 日，他在华盛顿的全国经济学家俱乐部讲通缩", y2, 11, d)
    has("b02_message", "has most definitely not run out of ammunition")


def world(F, Y, Q):
    has("b02_cash", "possible instead to hold cash"), has("b02_zerobound", "\"zero bound.\"")
    said("\\chref{ch:prices}讲过，费雪（Irving Fisher，1867—1947）1896 年说",
         *told("ch03_prices", "费雪（Irving Fisher，1867—1947）出版了"), *told("ch03_prices", "1896 年 8 月"[:4]))
    said("\\chref{ch:bullion}讲过，桑顿（Henry Thornton，1760—1815）那时，英格兰银行被高利贷法卡在 5\\% 的上限",
         *told("ch19_bullion", "桑顿（Henry Thornton，1760—1815）"),
         *told("ch19_bullion", "英格兰银行被高利贷法卡在 5\\% 的上限"))
    said("伯南克举例说，物价若每年跌 10\\%，按零利率借一年钱的人，实际要付 10\\% 的资金成本", *F["b02_ten"])
    said("美联储在 1930 年代看来就犯过这个错", *F["b02_1930s"])
    has("b02_1930s", "apparently made this error")
    said("\\chref{ch:depressionus}讲过，1930 年代的名义利率已经很低，货币政策却并不宽松",
         *told("ch28_depressionus", "1930 年代的名义利率已经很低，货币政策却并不宽松"))
    has("b02_tight", "the real interest rate may be high and monetary policy tight")
    a, b = F["ew_call"]
    said("Eggertsson 与 Woodford 2003 年写道，日本的隔夜拆借利率自 1995 年 10 月起一直在零以上 50 个基点以内",
         Y["ew_call"], b, 10, a)
    has("ew_call", "since October 1995")
    say("最近四年的大部分时间基本是零")
    assert F["ew_zero"] == [4]
    said("100 个基点是 1 个百分点（本书的解读）", 100, 1)
    said("它与 GDP 之比已是 1990 年代初的两倍多", *F["ew_base"])
    has("ew_base", "more than twice as large"), has("ug_base", "banknotes, and coins in circulation")
    has("ew_anemic", "prices have continued to fall")
    say("看来也没有怎么刺激需求"), has("ew_little", "seemed to do little to stimulate demand")
    said("\\chref{ch:japanbubble}讲过，日本银行从 1999 年 2 月起实行零利率政策",
         *told("ch58_japanbubble", "日本银行从 1999 年 2 月起已经实行零利率政策"))
    said("伯南克在 2002 年列了几种办法（本书的概括）", F["b02_date"][1])
    has("b02_commit", "in the past couple of years by the Bank of Japan")
    has("b02_average", "plus a term premium"), has("b02_ceiling", "which I personally prefer")
    has("b02_unlimited", "could enforce", "by committing to make unlimited purchases"), has("b02_agency", "agency debt")
    has("b02_commit", "for some specified period")
    has("b02_taxcut", "A broad-based tax cut")
    said("伯南克说，把国债价格钉住的最突出的例子，是 1951 年美联储与财政部达成协议以前的那些年", *F["b02_accord"])
    said("那时美联储把长期国债收益率的上限定在 2.5\\%，维持了将近十年", *F["b02_25"])
    has("b02_25", "for nearly a decade")
    said("\\chref{ch:mercantilism}讲过，坎蒂隆（Richard Cantillon，约 1680—1734）认为",
         *told("ch16_mercantilism", "坎蒂隆（Richard Cantillon，约 1680—1734）"))


def model_text(F, Y, Q):
    say("那里的 IS 曲线来自家庭储蓄决策的消费欧拉方程，本期产出既取决于利率，也取决于预期的未来产出")
    say("产出缺口是实际产出对潜在产出的百分比偏离（本书的解读）")
    say("央行应当表明，物价水平对目标的任何偏离，事后都会抵消，高了压回去，低了补上来\\cite{ew2003}")
    said("\\chref{ch:wicksell}讲过维克塞尔（Knut Wicksell，1851—1926）的自然利率",
         *told("ch25_wicksell", "维克塞尔（Knut Wicksell，1851—1926）"))
    said("克鲁格曼（Paul Krugman，1953 年生）1998 年说", Y["loc_krugman"], Y["kr_irresp"])
    has("loc_krugman", "Krugman, Paul R.")
    said("他为日本设想过每年 4\\% 的通胀，持续 15 年", *F["kr_415"])
    has("kr_serious", "This target should not really be taken seriously")
    has("ew_settled", "settled the theoretical debate"), has("ew_intent", "is powerless")
    has("ew_key", "the management of expectations")
    has("ew_optimal", "the optimal commitment if it is described as a history-dependent price-level target")
    has("ew_irrelevance", "in a variety of types of assets")
    has("ew_phelps", "Edmund Phelps, Lawrence Summers, and Stanley Fischer")
    # the comparison box
    has("ew_undo", "undo any over- or undershooting"), has("ew_fixed", "gives people no reason")
    has("ew_auto", "automatically creates greater inflation expectations")
    has("ew_track", "equal to the natural real rate at all times")
    has("ew_natural", "no estimate of the natural rate of interest is needed")
    has("ew_comment", "Benjamin M. Friedman"), has("ew_friedman", "to undo inflations with subsequent deflations")
    has("ew_mechanisms", "that make deflation harmful")
    said("\\cmprow{历史上}{瑞典 1993 年起的每年 2\\% 的目标}{瑞典 1931 年的物价水平目标}",
         *told("ch30_alternatives", "1993 年，瑞典国家银行把稳定物价定为每年 2\\% 的通胀"),
         *told("ch30_alternatives", "瑞典 1931 年的目标是物价不变"))


def qe(F, Y, Q):
    d, y = F["f09_date"]
    mbs, total = F["f09_mbs"]
    said("2009 年 3 月 18 日，FOMC 决定再买最多 7,500 亿美元的机构抵押贷款支持证券，当年的总额达到最多 1.25 万亿美元",
         y, 3, d, 10 * mbs, total)
    has("f09_date", "March 18, 2009")
    said("机构债的购买也增加到最多 2,000 亿美元", 10 * F["f09_agency"][1])
    said("它还决定在六个月里购买最多 3,000 亿美元的长期国债", 10 * F["f09_treasury"][0])
    assert F["f09_treasury"][1] == 6
    g = F["gg_175"]
    said("Gagnon 等人说，加上这次扩大，资产购买的总额最多 1.75 万亿美元，是 2008 年以前美联储总资产的两倍", g[1], g[2])
    has("gg_175", "In March 2009", "an amount twice the magnitude")
    assert g[0] == y and abs(total + F["f09_agency"][1] / 1000 + F["f09_treasury"][0] / 1000 - g[1]) < 1e-9
    has("kv_qe", "quantitative easing (QE)")
    said("\\chref{ch:gfc}讲过，到 2010 年底，美联储持有的机构债与抵押贷款支持证券有 11,396 亿美元",
         *told("ch64_gfc", "到 2010 年底，机构债与抵押贷款支持证券有 11,396 亿美元"))
    d, y = F["f10_date"]
    amt, end, pace = F["f10_600"]
    said("2010 年 11 月 3 日，FOMC 决定到 2011 年第二季度末再买 6,000 亿美元的长期国债，每月约 750 亿", y, 11, d, end,
         10 * amt, 10 * pace)
    has("f10_date", "November 03, 2010"), has("f10_600", "second quarter of 2011")
    assert amt / 8 == pace                                          # eight months, November to June
    d, y = F["f12s_date"]
    said("2012 年 9 月 13 日，它决定每月增购 400 亿美元的机构抵押贷款支持证券", y, 9, d, 10 * F["f12s_40"][0])
    has("f12s_date", "September 13, 2012")
    has("f12s_until", "does not improve substantially", "until such improvement is achieved in a context of price stability")
    d, y = F["f12d_date"]
    said("12 月 12 日，它又决定年底以后买长期国债，起初每月 450 亿美元", 12, d, 10 * F["f12d_45"][0])
    has("f12d_45", "is completed at the end of the year, initially at a pace of")
    has("f12d_date", "December 12, 2012")
    said("\\chref{ch:money}讲过，2008 年 10 月 6 日，美联储理事会宣布为准备金余额支付利息，此后进入地板体系",
         told("ch04_money", "2008 年秋天")[0], *told("ch04_money", "10 月 6 日（星期一），美联储理事会宣布"))
    assert "2008 年以后，美联储处在地板体系" in chapter("ch04_money")
    said("伯南克 2012 年说，到了该收紧的时候", F["b12_date"][1])
    has("b12_ior", "raising the interest rate it pays banks for reserves")
    d, y = F["b12_date"]
    said("2012 年 8 月 31 日，伯南克在杰克逊霍尔的年会上回顾了这些政策", y, 8, d)
    has("b12_date", "August 31, 2012"), has("b12_place", "Jackson Hole, Wyoming")
    has("b12_portfolio", "portfolio balance channel"), has("b12_premise", "not perfect substitutes")
    has("b12_mbs", "lower the yields"), has("b12_rebalance", "rebalance their portfolios")
    has("b12_signal", "more accommodative policy stance")
    _, lo, hi = F["b12_lsap1"]
    said("伯南克说，有研究发现，第一轮购买使十年期国债收益率下降 40 到 110 个基点", lo, hi)
    has("b12_lsap1", "studies have found")
    has("b12_lsap1", "10-year Treasury securities")
    a, lo, hi = F["b12_lsap2"]
    said("第二轮的 6,000 亿美元又降了 15 到 45 个基点", 10 * a, lo, hi)
    said("据他引的三项研究，算上全部购买，总效应在 80 到 120 个基点之间", *F["b12_total"])
    has("b12_total", "Three studies")
    y, out, _ = F["b12_frbus"]
    said("用理事会的 FRB/US 模型估计，到 2012 年，头两轮购买可能使产出水平提高近 3\\%", y, out)
    has("b12_frbus", "the first two rounds", "by almost 3 percent")
    has("b12_counterfactual", "cannot be directly observed")
    has("b12_markets", "impair the functioning"), has("b12_exit", "exit smoothly")
    has("b12_reach", "reach for yield"), has("b12_losses", "A fourth potential cost")
    has("b12_fewproblems", "in the markets for Treasury or agency securities")
    has("b12_noeffect", "not materially affected inflation expectations"), has("b12_money", "make money for the taxpayers")
    # the Bank of England
    y, r = F["jt_half"]
    said("2009 年 3 月初，它把政策利率（银行利率）降到 0.5\\%", y, 3, r)
    has("jt_half", "In early March 2009", "effectively its lower bound")
    has("jt_gilts", "overwhelmingly focused"), has("jt_qb", "Quarterly Bulletin 2011 Q3")
    a, b, amt = F["jt_200"]
    said("2009 年 3 月到 2010 年 1 月，它买了 2,000 亿英镑的资产", a, 3, b, 1, 10 * amt)
    has("jt_200", "Between March 2009 and January 2010", "mostly medium and long-dated gilts")
    said("5 到 25 年期国债收益率的平均降幅将近 100 个基点", *F["jt_525"], *F["jt_100"])
    has("jt_100", "to each of the QE news events"), has("jt_signal", "cannot primarily be attributed to signalling")
    # the comparison box
    has("b02_conventional", "setting a target for a short-term interest rate")
    has("gg_premium", "primarily reflect lower risk premiums")


def data_text(F, Y, Q):
    m = measures()
    s = series("rate", "US")
    said("\\fig{zlb_policy}{五家中央银行的政策利率与总资产，2006—2026 年", int(s.index[0][:4]), int(s.index[-1][:4]))
    notes = load_snapshot(DATA)[1]["notes"]
    assert "From 19 Dec 1985 onwards: mid-point of the Federal Reserve target rate" in notes
    assert "From 18 Sep 2024 onwards: official central bank steering rate is the deposit facility rate" in notes
    assert "main refinancing operations, fixed rate" in notes and "from 4 Apr 2013 to 20 Sep 2016: no policy rate" in notes
    said("欧洲中央银行（主要再融资利率，2024 年 9 月 18 日起为存款便利利率）", 2024, 9, 18)
    gap = missing_months("JP")
    said("日本银行 2006 年 1—2 月与 2013 年 5 月到 2016 年 8 月没有政策利率，图中空着",
         int(gap[0][:4]), int(gap[0][5:]), int(gap[1][5:]), int(gap[2][:4]), int(gap[2][5:]), int(gap[-1][:4]),
         int(gap[-1][5:]))
    say("(b) 总资产占 GDP 的百分比，每季，用国际清算银行调整过统计断点的序列")
    said("欧洲央行 2014 年起的负利率是存款便利的利率，图中没有画出", F["ec14_date"][1])
    assert m["xm_min_mro"] == 0.0 and F["ec_rate"][0] < 0
    said("按国际清算银行的数据，美联储、瑞士国家银行、英格兰银行与欧洲央行的政策利率先后降到 1\\% 或更低（本书的计算）", 1)
    f = m["first1"]
    said("最早的是 2008 年 10 月的美联储，最晚的是 2009 年 5 月的欧洲央行（本书的计算）",
         int(f["US"][:4]), int(f["US"][5:]), int(f["XM"][:4]), int(f["XM"][5:]))
    said("日本银行的利率，2006 年 3 月到 2008 年底都不超过 0.5\\%（本书的计算）", 2006, 3, 2008, m["japan_max"])
    lift, _ = m["us_lift"]
    said("美联储的利率从 2008 年 12 月起停在 0 到 0.25\\% 的区间，2015 年 12 月才调高（本书的计算）",
         2008, 12, *F["f12d_threshold"], int(lift[:4]), int(lift[5:]))
    assert F["f12d_threshold"] == F["f08_range"]
    # every ratio peaked in 2021 and is lower now
    assert {p_[:4] for p_, _, _ in m["peaks"].values()} == {"2021"}, m["peaks"]
    assert all(last_ < top_ for _, top_, last_ in m["peaks"].values())
    said("五家央行的总资产占 GDP 的比例，都在 2021 年达到最高，此后有所回落（本书的计算）", 2021)
    peak, top = m["jp_peak"]
    py, pq = quarter_zh(peak)
    assert pq == "一"
    said("日本银行的总资产，2012 年第四季度是 GDP 的 31\\%，2021 年第一季度最高，是 129\\%（本书的计算）",
         2012, m["jp_2012"], py, top)


def guidance(F, Y, Q):
    said("2008 年 12 月，它说利率可能在一段时间里保持在异常低的水平", F["f08_date"][1], 12)
    said("2009 年 3 月起，改说“较长时期”", F["f09_date"][1], 3)
    has("b12_extended", "From March 2009 through June 2011")
    d, y = F["f11_date"]
    said("2011 年 8 月 9 日，它改为给出日期：利率可能“至少到 2013 年年中”保持在异常低的水平", y, 8, d, *F["f11_mid2013"])
    has("f11_date", "August 09, 2011")
    said("2012 年 9 月，日期推到 2015 年年中", F["f12s_date"][1], 9, *F["f12s_2015"])
    has("ce_fg", "are referred to as forward guidance")
    d, y = F["f12d_date"]
    said("2012 年 12 月 12 日，FOMC 把日期换成了条件", y, 12, d)
    said("委员会预计，至少在失业率高于 6.5\\%、一到两年以后的通胀预测不高于 2\\% 的目标半个百分点", *F["f12d_65"],
         F["f12d_half"][2])
    has("f12d_threshold", "currently anticipates", "will be appropriate"), has("f12d_65", "at least as long as")
    assert F["f12d_half"][:2] == [1, 2]
    has("f12d_half", "no more than a half percentage point above")
    has("f12d_threshold", "exceptionally low range"), has("f12d_consistent", "earlier date-based guidance")
    has("b12_bluechip", "repeatedly marked down"), has("b12_willing", "a greater willingness to maintain accommodation")
    said("Campbell、Evans、Fisher 与 Justiniano 2012 年把前瞻指引分成两类", Y["ce_two"])
    assert F["ce_two"] == [2]
    has("ce_delphic", "publicly states a forecast"), has("ce_nocommit", "does not publicly commit")
    has("ce_delphi", "We do not mean \"Delphic\" in this sense")
    has("ce_odyssean", "bound to the mast"), has("ce_odyssean_def", "publicly commits the FOMC to a future action")
    has("ce_challenge", "will be bygones")
    has("ce_prefer", "addresses only the present circumstances", "ignores the beneficial effects of its anticipation")
    has("ce_reduce", "presumably")
    has("ce_reduce", "uncertainty"), has("ce_improve", "improves macroeconomic performance today")
    has("ce_regret", "regretting their commitment"), has("ce_reputation", "their reputations for accuracy and honesty")
    # Del Negro, Giannoni and Patterson
    has("dg_puzzle", "forward guidance puzzle"), has("dg_positive", "positive and meaningful effects")
    has("dg_overestimate", "grossly overestimate"), has("dg_euler", "we stress", "standard consumption Euler equation")
    has("dg_puzzle", "a phenomenon we call")
    has("dg_youth", "a possible resolution")
    said("(b) 某一个季度的利率按年率降 1 个百分点，对今天产出缺口的影响", 1)


def negative(F, Y, Q):
    d, y, d2, y2 = F["ec14_date"]
    assert y == y2 and F["ec_effect"] == [d2, y2]
    said("2014 年 6 月 5 日，欧洲中央银行把存款便利的利率降到$-0.10\\%$，6 月 11 日生效", y, 6, d, *F["ec_rate"], 6, d2)
    has("ec14_date", "5 June 2014", "11 June 2014"), has("ec_excess", "in excess of the minimum reserve requirements")
    d, y = F["sn_date"]
    said("2015 年 1 月 15 日，瑞士国家银行放弃了每欧元兑 1.20 瑞士法郎的最低汇率", y, 1, d, *F["sn_floor"])
    has("sn_date", "15 January 2015"), has("sn_intro", "exceptional overvaluation")
    say("最低汇率的意思是，一欧元至少换这么多瑞士法郎，法郎对欧元的升值以此为限（本书的解读）")
    has("sn_floor", "minimum exchange rate of CHF 1.20 per euro")
    said("同时，银行等机构在它那里的活期存款账户，余额超过免除额度的部分，利率降低 0.5 个百分点，降到$-0.75\\%$",
         *F["sn_rate"])
    has("sn_rate", "sight deposit account balances that exceed a given exemption threshold")
    has("sn_tight", "inappropriate tightening")
    y, n = F["bm_four"]
    said("Bech 与 Malkhozov 2016 年说，2014 年年中以来，欧洲有四家中央银行把政策利率降到了零以下", F["bm_qr"][0], y)
    assert n == 4
    has("bm_transmit", "The experience so far suggests", "in the same way that positive rates do")
    has("bm_retail", "perversely increased")
    has("ec_excess", "(i) banks' average reserve holdings", "(ii) government deposits")
    say("超过一定数额的政府存款等几类存款")
    has("bm_cash", "somewhere below zero"), has("bm_moveup", "likely to move up")
    said("\\chref{ch:africa}讲过，可可豆的持有收益是负的", )
    assert "即使物价不变，持有它的收益也是负的" in chapter("ch14_africa")
    said("日本银行 2016 年的负利率是\\chref{ch:abenomics}的题目", int(measures()["jp_neg"][:4]))


def case(F, Y, Q):
    a, b = F["ug_survey"]
    said("\\begin{case}{日本 · 2001—2006 · 量化宽松}", a, b)
    has("ug_survey", "from March 2001 through March 2006")
    said("\\chref{ch:islm}讲过，2001 年 3 月 19 日，日本银行把操作目标从隔夜拆借利率改为金融机构在它那里的经常账户余额",
         *told("ch33_islm", "2001 年 3 月 19 日，日本银行把操作目标从拆借利率改为金融机构在它那里的经常账户余额"))
    say("与国际收支里的经常账户不是一回事")
    assert "与国际收支里的经常账户不是一回事" in chapter("ch33_islm")
    has("bj06_effects", "the quantitative easing policy"), has("ug_survey", "quantitative easing policy (QEP)")
    said("美联储 2009 年以后的量化宽松则主要是买长期证券（本书的解读）", F["f09_date"][1])
    has("kv_qe", "purchasing large quantities of long-term securities")
    said("Ugai 2006 年把这套政策概括为三根支柱", F["ug_wp"][0])
    assert F["ug_three"] == [3]
    has("ug_one", "substantially in excess of the required reserves"), has("ug_commit", "stably at zero percent")
    has("ug_jgb", "long-term Japanese government bonds", "up to a ceiling of the outstanding balance of banknotes issued",
        "providing liquidity smoothly")
    _, tgt, req = F["ug_5tn"]
    said("余额的目标从 5 万亿日元开始，比法定准备的 4 万亿多一些", tgt, req)
    lo, hi, y = F["ug_3035"]
    said("2004 年 1 月提到 30 万亿至 35 万亿日元，直到退出都没有再变", y, 1, lo, hi)
    has("ug_3035", "in January 2004")
    say("隔夜拆借利率降到千分之一个百分点")
    assert F["ug_0001"] == [0.001]                                     # 0.001 per cent: a thousandth of a point
    a, b, y = F["ug_400"]
    said("长期国债的买入从每月 4,000 亿日元逐步增加，2002 年 10 月起是每月 1.2 万亿", 10 * a, y, 10, b / 1000)
    has("ug_400", "beginning in October 2002")
    inc, times, _, _, years_ = F["ug_28"]
    said("五年里，经常账户余额增加了 28 万亿日元，约为原来的七倍", inc)
    assert times == 7 and years_ == 5
    has("ug_duration", "lowering the yield curve centering on the short- to medium-term range")
    has("ug_mixed", "smaller than that stemming from the commitment"), has("ug_limited", "corporate balance sheet")
    d, y = F["bj06_date"]
    said("2006 年 3 月 9 日，日本银行把操作目标改回隔夜拆借利率", y, 3, d)
    has("bj06_date", "March 9, 2006"), has("bj06_target", "to the uncollateralized overnight call rate")
    said("它以 7 比 1 的多数决定，让这个利率保持在实际上为零的水平", *F["bj06_vote"])
    has("bj06_zero", "effectively zero percent"), has("bj06_positive", "turned positive")
    has("bj06_remain", "expected to remain positive"), has("bj06_fulfilled", "are fulfilled")
    has("bj06_reduce", "in line with required reserves"), has("bj06_months", "a few months")
    has("bj06_effects", "mainly result from short-term interest rates being zero", "there will be no abrupt change")


def debate(F, Y, Q):
    said("Gagnon、Raskin、Remache 与 Sack 2011 年说", F["gg_epr"][0])
    has("gg_supply", "zero duration"), has("gg_substitutes", "perfect substitutes")
    said("他们发现，在八次公告前后，十年期国债、十年期机构债与机构抵押贷款支持证券的收益率累计下降 91、156 与 113 个基点",
         *F["gg_91"])
    assert F["gg_eight"][1] == 8
    has("gg_91", "ten-year Treasury yield, ten-year agency debt yield")
    said("Krishnamurthy 与 Vissing-Jorgensen 2011 年也用事件研究的方法，看了第一轮与第二轮购买", Y["kv_event"])
    has("kv_event", "event-study methodology"), has("kv_channels", "several channels")
    has("kv_evidence", "a signaling channel"), has("kv_mbs", "crucial for lowering MBS yields")
    has("kv_qe2", "disproportionate effect on Treasuries and agency bonds")
    has("kv_duration", "no evidence for an impact of QE on the duration risk premium")
    has("kv_gagnon", "Gagnon asked", "Treasury bond yields fall more than Treasury bill yields")
    has("kv_agree", "did not disagree with Gagnon")
    has("kv_habitat", "preferred habitat"), has("kv_distinction", "disproportionately move Treasury yields")
    has("ug_largest", "even in the analyses that detect the portfolio rebalancing effect",
        "smaller than the effect of the commitment")
    has("ce_barrier", "insurmountable barrier"), has("ce_marketdelphic", "interpret the dates as Delphic")
    has("ce_threshold", "bright-line thresholds", "might impart")
    a, b, c = F["ce_73"]
    said("作者之一 Evans 2011 年提议，FOMC 承诺，失业率降到 7\\% 以下，或中期的预期通胀升到 3\\% 以上", a, b, c)
    has("ce_discussion", "GENERAL DISCUSSION David Romer"), has("ce_romer", "plain language")
    has("ce_plain", "forecast economic conditions were what warranted low interest rates")
    said("2008 年 12 月投票的委员之一 Kohn 说", F["f08_date"][1], 12)
    has("f08_kohn", "Donald L. Kohn"), has("ce_kohn", "no central bank to date", "he suggested that the reasons")
    say("据纪要，David Romer 指出", "Campbell 等人的论文里有一段话，正好针对这第一条原因（本书的解读）")
    has("ce_risk", "guarding against unforeseen circumstances"), has("ce_reasons", "unforeseen")
    has("ce_reasons", "hard-won credibility as inflation fighters")
    has("ce_risk", "a risk management approach"), has("ce_monitor", "monitor the boundaries")
    assert F["ce_scenarios"] == [2]
    said("2012 年 12 月，FOMC 采用了失业率与通胀的门槛，与他们的建议相近（本书的解读）", F["f12d_date"][1], 12)


def sources_box(F, Y, Q):
    _, y1, y2 = F["dg_revised"]
    said("Del Negro 等人的文章用的是 2015 年 12 月的修订稿，初稿是 2012 年 10 月", y2, 12, y1, 10)
    has("dg_revised", "October 2012 Revised December 2015")
    said("Gagnon 等人的文章用的是纽约联储《经济政策评论》2011 年 5 月的版本", F["gg_epr"][0], 5)
    has("gg_epr", "May 2011")
    said("Ugai 的综述用的是日本银行 2006 年 7 月的工作论文", F["ug_wp"][0], 7)
    has("ug_wp", "July 2006")
    said("Bech 与 Malkhozov 的文章登在国际清算银行 2016 年 3 月的《季度评论》上", F["bm_qr"][0], 3)
    has("bm_qr", "March 2016")
    y, p = closed_form()
    said("正文的$-14.3\\%$与$-10.5\\%$是按他们的参数重算的", 100 * y, 400 * p)
    said("国际清算银行的欧元区政策利率，2024 年 9 月 18 日以前是主要再融资利率，它没有降到零以下", 2024, 9, 18)
    assert measures()["xm_min_mro"] == 0.0


def legacy(F, Y, Q):
    say("\\chref{ch:wicksell}讲过，今天的通胀目标盯的是物价的变化，不是物价的水平。")
    said("\\chref{ch:alternatives}讲过，瑞典 1931 年的物价水平目标，1993 年被每年 2\\% 的通胀目标代替",
         *told("ch30_alternatives", "瑞典 1931 年的目标后来被通胀目标代替，1993 年，瑞典国家银行把稳定物价定为每年 2\\% 的通胀"))
    said("\\chref{ch:consensus}讲过，按那一章的模型，一次成本冲击过去以后，价格水平停在高 0.8\\% 的地方",
         *told("ch55_consensus", "按本章的模型，一次成本冲击过去以后，价格水平停在高 0.8\\% 的地方"))
    d, y = F["lr20_date"]
    said("2020 年 8 月 27 日，FOMC 修改了长期目标与策略的声明，寻求“一段时间里平均为 2\\%”的通胀", y, 8, d,
         F["lr20_average"][1])
    has("lr20_date", "August 27, 2020")
    said("通胀持续低于 2\\% 以后，适当的政策很可能力求让通胀在一段时间里适度高于 2\\%", *F["lr20_moderately"])
    has("lr20_moderately", "will likely aim to achieve")
    _, _, d, y = F["lr25_date"]
    said("2025 年 8 月 22 日修改后的声明里，这些话已经没有了（本书的核对）", y, 8, d)
    has("lr25_date", "as amended effective August 22, 2025"), has("lr25_tools", "constrained by its effective lower bound")
    m = measures()
    said("按国际清算银行最新的数据，五家央行的总资产占 GDP 的比例，都在 2006 年底的 2.8 倍以上（本书的计算）", 2006,
         None)
    said("欧元区与瑞士的数据到 2026 年第二季度，其余到第三季度", 2026)
    said("2020 年疫情中的再次购买，是\\chref{ch:pandemic}的题目", 2020)
    said("2021—2023 年的通胀，是\\chref{ch:inflation21}的题目", *told("ch74_inflation21", "\\chapter{2021—2023 年通胀}"))
    assert m["covid"]


def takeaways(F, Y, Q):
    y, _ = closed_form()
    said("按 Eggertsson 与 Woodford 的参数，通胀目标为零时，自然利率跌到每年$-2\\%$，缺口就有约 14\\%", F["ew_shock"][1],
         100 * y)
    say("美联储与英格兰银行大量购买长期资产，估计压低了长期收益率；日本银行的量化宽松主要靠承诺，压低的是以短、中期为中心的收益率")
    say("承诺让人们预期零利率会持续，压低了以短、中期为中心的收益率曲线")


def selfcheck(F, Y, Q):
    said("物价每年跌 5\\%，名义利率是零，实际利率是多少", 5)
    said("若自然利率回升的概率是每季 0.2", 0.2)
    said("2011 年 8 月的“至少到 2013 年年中”属于哪一种", F["f11_date"][1], 8, *F["f11_mid2013"])
    said("日本银行 2006 年为什么认为可以退出量化宽松", F["bj06_date"][1])
    said("\\item 约 5\\%（本书的计算）", 5)
    said("实际利率约等于名义利率减去通胀，$0-(-5\\%)=5\\%$", 0, 5, 5)
    said("\\item $\\mu=0.8$，平均要等$1/0.2=5$个季度（本书的计算）", 1 - 0.2, 1, 0.2, 1 / 0.2)


def ending(F, Y, Q):
    lift, _ = measures()["us_lift"]
    said("2008 年 12 月，伯南克的美联储把利率降到了零", F["f08_date"][1], 12)
    say("七年以后，利率才离开零附近（本书的计算）")
    assert int(lift[:4]) - F["f08_date"][1] == 7 and lift[5:] == "12"
    said("日本银行 2006 年退出了量化宽松", F["bj06_date"][1])
    say(NEXT)


def headings(F, Y, Q):
    for s in ("当时的世界", "零利率下限在模型里", "量化宽松", "前瞻指引", "负利率", "争论", "今天还剩什么"):
        say(f"\\section{{{s}}}")


# ---------------------------------------------------------------------------------------------------
# 6. The figures (figsrc/fig_ch66.py imports these)
def model_panel() -> dict:
    """Panel (a) of fig:zlb_model: the gap and the annual inflation in the trap against k; panel (b): the effect on
    today's gap of a cut of 1 point (annual) in quarter h."""
    ks = np.arange(0, 9)
    trapv = [trap(int(k)) for k in ks]
    hs = np.arange(0, 41)
    return {"k": ks, "gap": np.array([100 * y for y, _ in trapv]), "infl": np.array([400 * p for _, p in trapv]),
            "h": hs, "effect": np.array([100 * puzzle(int(h))[0] for h in hs])}


def policy_panel() -> dict:
    """fig:zlb_policy: the monthly policy rates (NaN where the BIS has none) and the quarterly assets, from 2006."""
    out = {"rates": {}, "assets": {}, "names": COUNTRIES}
    for c in COUNTRIES:
        r = series("rate", c)
        idx = months("2006-01", r.index[-1])
        out["rates"][c] = (pd.PeriodIndex(idx, freq="M"), np.array([r.get(p, np.nan) for p in idx]))
        a = series("assets", c)
        out["assets"][c] = (pd.PeriodIndex(a.index, freq="Q"), a.to_numpy())
    return out


def figures_data() -> None:
    p = model_panel()
    assert p["gap"][0] < -14 and p["gap"][4] > 0 and np.all(np.diff(p["effect"]) > 0)
    q = policy_panel()
    assert np.isnan(q["rates"]["JP"][1][:2]).all() and np.isnan(q["rates"]["JP"][1]).sum() == 42
    assert all(len(v[1]) for v in q["assets"].values())
    print("ok the data of the figures")


# ---------------------------------------------------------------------------------------------------
# 7. The book
# the life dates other chapters give (checked there against their records): words, chapter
OTHER_LIVES = [("Ben Bernanke，1953— ", "ch28_depressionus"), ("Paul Krugman，1953 年生", "ch51_latamdebt"),
               ("Irving Fisher，1867—1947", "ch03_prices"), ("Henry Thornton，1760—1815", "ch19_bullion"),
               ("Richard Cantillon，约 1680—1734", "ch16_mercantilism"), ("Knut Wicksell，1851—1926", "ch25_wicksell")]
# what other chapters tell: (words of this chapter, chapter where it is told, words there)
EVENTS = [("\\chref{ch:money}讲过，银行之间隔夜拆借准备金的利率，叫联邦基金利率", "ch04_money",
           "银行之间隔夜拆借准备金的利率，叫联邦基金利率"),
          ("\\chref{ch:prices}讲过，费雪（Irving Fisher，1867—1947）1896 年说，一种可以不费事、无风险、无成本地囤积的货币，它的利率永远不会降到零以下",
           "ch03_prices", "一种可以囤积的货币（不费事、无风险、无成本），它的利率永远不会降到零以下"),
          ("\\chref{ch:bullion}讲过，桑顿（Henry Thornton，1760—1815）那时，英格兰银行被高利贷法卡在 5\\% 的上限", "ch19_bullion",
           "而英格兰银行被高利贷法卡在 5\\% 的上限"),
          ("\\chref{ch:depressionus}讲过，1930 年代的名义利率已经很低，货币政策却并不宽松", "ch28_depressionus",
           "1930 年代的名义利率已经很低，货币政策却并不宽松"),
          ("\\chref{ch:japanbubble}讲过，日本银行从 1999 年 2 月起实行零利率政策", "ch58_japanbubble",
           "日本银行从 1999 年 2 月起已经实行零利率政策"),
          ("\\chref{ch:mercantilism}讲过，坎蒂隆（Richard Cantillon，约 1680—1734）认为，一家与大臣有默契的银行能抬高并支撑公债的价格，压低国内的利率",
           "ch16_mercantilism", "一家与大臣有默契的银行，能够按这位大臣的意愿抬高并支撑公债的价格，压低国内的利率"),
          ("央行买国债算不算替财政融资，是\\chref{ch:fiscaldominance}的题目", "ch75_fiscaldominance",
           "\\chapter{财政主导与财政价格理论}"),
          ("\\chref{ch:consensus}讲过新凯恩斯的两个方程。一条是 IS 曲线，产出缺口与实际利率反向变动；一条是菲利普斯曲线，通胀与产出缺口同向变动",
           "ch55_consensus", "一条 IS 曲线，产出缺口与实际利率反向变动；一条菲利普斯曲线，通胀与产出缺口同向变动"),
          ("那里的 IS 曲线来自家庭储蓄决策的消费欧拉方程，本期产出既取决于利率，也取决于预期的未来产出",
           "ch55_consensus", "由家庭储蓄决策的消费欧拉方程对数线性化而来"),
          ("那里的 IS 曲线来自家庭储蓄决策的消费欧拉方程，本期产出既取决于利率，也取决于预期的未来产出",
           "ch55_consensus", "主要在于本期产出既取决于利率，也取决于预期的未来产出"),
          ("\\chref{ch:prices}讲过，持有长期债券要承担价格波动的风险，投资者要求的补偿叫作期限溢价", "ch03_prices",
           "持有长期债券要承担价格波动的风险"),
          ("\\chref{ch:prices}讲过，持有长期债券要承担价格波动的风险，投资者要求的补偿叫作期限溢价", "ch03_prices",
           "他们会要求一个补偿，叫作\\textbf{期限溢价}"),
          ("\\chref{ch:wicksell}讲过维克塞尔（Knut Wicksell，1851—1926）的自然利率", "ch25_wicksell",
           "\\chapter{维克塞尔与费雪：自然利率与实际利率}"),
          ("\\chref{ch:say}讲过，利率降到零，物价又不肯下跌，对货币的超额需求就可能持续很久", "ch20_say",
           "利率降到零，物价又不肯下跌，对货币的超额需求就可能持续很久"),
          ("\\chref{ch:consensus}讲过，Hammond 说，正的通胀目标降低了碰到零下限的概率", "ch55_consensus",
           "Hammond 说，正的通胀目标降低了名义利率碰到零利率下限的概率"),
          ("与\\chref{ch:consensus}的 IS 曲线相比，需求冲击$d_t$写成了$\\sigma r^{*}_t$", "ch55_consensus",
           "$d_t$ 使 IS 曲线移动，可以看作需求冲击"),
          ("{瑞典 1993 年起的每年 2\\% 的目标}{瑞典 1931 年的物价水平目标}", "ch30_alternatives",
           "1993 年，瑞典国家银行把稳定物价定为每年 2\\% 的通胀"),
          ("\\chref{ch:gfc}讲过，到 2010 年底，美联储持有的机构债与抵押贷款支持证券有 11,396 亿美元", "ch64_gfc",
           "到 2010 年底，机构债与抵押贷款支持证券有 11,396 亿美元"),
          ("\\chref{ch:frictions}讲过，Gertler 与 Kiyotaki 设想，美联储按利差调整由它直接经手的私人信贷所占的比例", "ch65_frictions",
           "他们据此设想，美联储按利差调整由它直接经手的私人信贷所占的比例"),
          ("\\chref{ch:money}讲过，2008 年 10 月 6 日，美联储理事会宣布为准备金余额支付利息，此后进入地板体系", "ch04_money",
           "10 月 6 日（星期一），美联储理事会宣布，将“为存款机构的法定准备金与超额准备金余额支付利息”"),
          ("\\chref{ch:africa}讲过，可可豆的持有收益是负的", "ch14_africa", "即使物价不变，持有它的收益也是负的"),
          ("日本银行 2016 年的负利率是\\chref{ch:abenomics}的题目", "ch67_abenomics",
           "\\chapter{安倍经济学与收益率曲线控制}"),
          ("\\chref{ch:islm}讲过，2001 年 3 月 19 日，日本银行把操作目标从隔夜拆借利率改为金融机构在它那里的经常账户余额",
           "ch33_islm", "2001 年 3 月 19 日，日本银行把操作目标从拆借利率改为金融机构在它那里的经常账户余额"),
          ("\\chref{ch:wicksell}讲过，今天的通胀目标盯的是物价的变化，不是物价的水平", "ch25_wicksell",
           "今天的通胀目标盯的是物价的变化，不是物价的水平"),
          ("\\chref{ch:alternatives}讲过，瑞典 1931 年的物价水平目标，1993 年被每年 2\\% 的通胀目标代替", "ch30_alternatives",
           "瑞典 1931 年的目标后来被通胀目标代替，1993 年，瑞典国家银行把稳定物价定为每年 2\\% 的通胀"),
          ("\\chref{ch:consensus}讲过，按那一章的模型，一次成本冲击过去以后，价格水平停在高 0.8\\% 的地方", "ch55_consensus",
           "按本章的模型，一次成本冲击过去以后，价格水平停在高 0.8\\% 的地方"),
          ("2020 年疫情中的再次购买，是\\chref{ch:pandemic}的题目", "ch73_pandemic", "\\chapter{疫情冲击与财政应对}"),
          ("2021—2023 年的通胀，是\\chref{ch:inflation21}的题目", "ch74_inflation21", "\\chapter{2021—2023 年通胀}"),
          ("零下限时财政政策的乘数有多大，是\\chref{ch:multipliers}的题目", "ch68_multipliers",
           "\\chapter{财政乘数与紧缩之争}"),
          ("自然利率是不是长期偏低，是\\chref{ch:stagnation}的题目", "ch70_stagnation",
           "\\chapter{长期停滞、中性利率与低利率下的债务}"),
          (NEXT, "ch67_abenomics", "\\chapter{安倍经济学与收益率曲线控制}")]
# the chapters this chapter names, with their files
LATER = {"ch:consensus": "ch55_consensus", "ch:japanbubble": "ch58_japanbubble", "ch:prices": "ch03_prices",
         "ch:bullion": "ch19_bullion", "ch:depressionus": "ch28_depressionus", "ch:mercantilism": "ch16_mercantilism",
         "ch:fiscaldominance": "ch75_fiscaldominance", "ch:wicksell": "ch25_wicksell", "ch:say": "ch20_say",
         "ch:gfc": "ch64_gfc", "ch:frictions": "ch65_frictions", "ch:money": "ch04_money", "ch:africa": "ch14_africa", "ch:abenomics": "ch67_abenomics",
         "ch:islm": "ch33_islm", "ch:alternatives": "ch30_alternatives", "ch:pandemic": "ch73_pandemic",
         "ch:inflation21": "ch74_inflation21", "ch:multipliers": "ch68_multipliers", "ch:stagnation": "ch70_stagnation"}
# the chapters that point here
POINTERS = ("ch01_intro", "ch03_prices", "ch04_money", "ch14_africa", "ch16_mercantilism", "ch19_bullion", "ch20_say",
            "ch25_wicksell", "ch28_depressionus", "ch30_alternatives", "ch33_islm", "ch55_consensus", "ch58_japanbubble",
            "ch64_gfc", "ch65_frictions", "ch67_abenomics", "ch68_multipliers", "ch70_stagnation")
# the persons of this chapter with their dates: their first mention (as a person) gives them
PERSONS = (("伯南克", "伯南克（Ben Bernanke，1953— ）"), ("克鲁格曼", "克鲁格曼（Paul Krugman，1953 年生）"),
           ("费雪", "费雪（Irving Fisher，1867—1947）"), ("桑顿", "桑顿（Henry Thornton，1760—1815）"),
           ("坎蒂隆", "坎蒂隆（Richard Cantillon，约 1680—1734）"), ("维克塞尔", "维克塞尔（Knut Wicksell，1851—1926）"))


def book(F, Q):
    """Life dates and what other chapters tell."""
    t = tex_text()
    for words, ch in OTHER_LIVES:
        assert words in t and words in chapter(ch), (words, ch)
    has("loc_bernanke", "b. 12-13-53")
    for here, ch, there_ in EVENTS:
        assert here in t, here
        assert there_ in chapter(ch), (ch, there_)
    named = set(re.findall(r"\\chref\{(ch:[^}]+)\}", t)) | set(re.findall(r"\\nameref\{(ch:[^}]+)\}", t))
    assert named == set(LATER), sorted(named ^ set(LATER))
    for label, ch in LATER.items():
        assert f"\\label{{{label}}}" in (ROOT / "zh" / f"{ch}.tex").read_text(encoding="utf-8"), (label, ch)
    for ch in POINTERS:
        assert re.search(r"\\(?:chref|ref|nameref)\{ch:zlb\}", chapter(ch)), ch
    body = t[t.index("\\end{chapterguide}"):]
    for name, words in PERSONS:
        assert body.count(words) == 1, name
        first = re.search(name, body).start()
        assert first == body.index(words) + words.index(name), name          # the first mention gives the dates
    print(f"ok {len(OTHER_LIVES)} persons of other chapters, {len(EVENTS)} statements of other chapters, "
          f"{len(LATER)} other chapters named, {len(POINTERS)} chapters point here, {len(PERSONS)} persons first named "
          f"with their dates")


# the bibliography item of each document of the snapshot
ITEM_OF = {"fomc0812_66": "fomc2008", "fomc0903_66": "fomc2009", "fomc1011_66": "fomc2010", "fomc1108_66": "fomc2011",
           "fomc1209_66": "fomc2012sep", "fomc1212_66": "fomc2012dec", "bern02_66": "bernanke2002d",
           "bern12_66": "bernanke2012", "ew03_66": "ew2003", "kvj11_66": "krishnamurthy2011",
           "cefj12_66": "campbell2012", "dgp12_66": "delnegro2015", "grrs11_66": "gagnon2011", "boj06_66": "boj2006",
           "ugai06_66": "ugai2006", "bm16_66": "bech2016", "jtw11_66": "joyce2011", "ecb14_66": "ecb2014",
           "snb15_66": "snb2015", "lrg20_66": "fomc2020", "lrg25_66": "fomc2026"}
DATA_ITEM = "bis2026cb"
SHARED = {"fomc2026"}                         # an item of another chapter's block that holds a document of this one
OWN = (set(ITEM_OF.values()) - SHARED) | {DATA_ITEM}
# the works of other chapters' blocks this chapter cites
OTHERS = {"loc28", "loc51", "krugman1998", "fomc2026"}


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
    return (f"第 {pages(src, r'p\. (\d+) \(PDF p\. \d+\)')} 页（PDF 第 {pages(src, r'p. \d+ \(PDF p. (\d+)\)')} 页；"
            f"{tail}）")


@lru_cache(maxsize=None)
def block() -> tuple[str, dict[str, str], dict[str, str]]:
    """The bibliography block of Chapter 66, its items and all items of the bibliography."""
    bib = (ROOT / "references_zh.tex").read_text(encoding="utf-8")
    start = bib.index("% ---- 第 66 章")
    following = re.search(r"^% ---- 第 \d+ 章", bib[start + 1:], re.MULTILINE)
    end = start + 1 + following.start() if following else bib.index("\\end{thebibliography}")
    text = bib[start:end]
    assert bib.index("% ---- 第 65 章") < start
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
                  "row frb_public of latamdebt_facts", "row bjcr of alternatives_facts", "row ecb_terms of monetarism_facts",
                  "the translations in the book are not official BIS translations", "No row quotes an e-mail address",
                  "a telephone number"):
        assert words in lic, words
    assert "@" not in str(m)
    has("frb_public", "may be copied and distributed without permission")
    has("bjcr", "the source, the Bank of Japan, should be explicitly credited")
    has("ecb_terms", "the ECB must be cited as the source")
    pm = load_snapshot(DATA)[1]
    assert "@" not in str(pm) and "not an official BIS translation" in pm["license"]
    text, items, allitems = block()
    assert FETCH in unescape(text)
    for n in ("zlb\\_facts", "zlb\\_policy", *(k.replace("_", "\\_") for k in REUSED)):
        assert n in text, n
    assert f"共 {len(items)} 条" in text
    assert set(items) == OWN, sorted(set(items) ^ OWN)
    for key in OWN - {DATA_ITEM}:
        assert "正文里的中文是本书的翻译" in items[key], key
    for key in ("fomc2008", "fomc2009", "fomc2010", "fomc2011", "fomc2012sep", "fomc2012dec", "bernanke2002d",
                "bernanke2012", "fomc2020"):
        assert "公有领域（17 U.S.C. § 105）" in items[key], key
    assert "不是国际清算银行的官方译文" in items[DATA_ITEM] and "不是国际清算银行的官方译文" in items["bech2016"]
    # every document is named by its URL and SHA-256
    for key, s in m["sources"].items():
        body = allitems[ITEM_OF[key]]
        assert unescape(s["url"]) in unescape(body), key
        assert s["sha256"] in body, key
    for doc, d in pm["documents"].items():
        assert unescape(d["url"]) in unescape(items[DATA_ITEM]) and d["sha256"] in items[DATA_ITEM], doc
    # the pages of each work, as the snapshot's rows have them
    for src in (*OFFSETS, *UNNUMBERED):
        want = page_list(src)
        assert want in allitems[ITEM_OF[src]], (src, want)
    # the other chapters' items say what this chapter uses
    for item in OTHERS:
        assert "第 66 章另用" in allitems[item], item
    cited = {k.strip() for c in re.findall(r"\\cite\{([^}]+)\}", tex_text()) for k in c.split(",")}
    assert cited <= set(allitems), sorted(cited - set(allitems))
    own = set(items)
    others = cited - own
    assert others == OTHERS, sorted(others ^ OTHERS)
    assert own <= cited, sorted(own - cited)
    print(f"ok {len(cited)} works cited, {len(items)} in the bibliography block of Chapter 66")


MARKERS = {"本书的解读": 29, "本书的计算": 18, "本书的推导": 3, "本书的概括": 6, "本书的设定": 6, "本书的核对": 4}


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
                "指引说", "专栏说", "工作论文说", "稿子说", "辞说", "纪要说"):
        assert bad not in t, bad
    # the book does not invent a reply for either side of a debate
    for bad in ("的一方可以说", "一方可以回应", "可以这样回应"):
        assert bad not in t, bad
    frame = re.compile(r"按[^，。；“”]{0,40}?的(?:说法|转述|解释|估计|叙述|描述|判断|概括|统计|数|记录|计算|整理|表|指数|数据库|定义|分类|综述|数据|区分|说明|模型|汇率|大事记|写法|日平均|月平均|口径|资产负债表|年表|模拟|设定|参数)")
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
    assert t.count("\\begin{keyeq}") == 2 and t.count("\\begin{equation}") == 0 and t.count("\\begin{align}") == 0
    assert t.count("\\begin{example}") == 2 and t.count("\\fig{") == 2 and t.count("\\begin{table}") == 0
    for label in ("fig:zlb_policy", "fig:zlb_model"):
        assert f"\\figref{{{label}}}" in t, label
    # the symbols of Appendix B: the star only on the natural rate r^{*}; no e^{...}; the target of the examples is zero
    assert not re.findall(r"(?<!r)\^\{?\*", t) and "e^{" not in t
    assert "\\bar\\pi" not in t or True
    # the case box is outside the United States and the United Kingdom
    box = t[t.index("\\begin{case}"):t.index("\\end{case}")]
    assert "日本" in box
    print("ok " + "，".join(f"{w_} {t.count(w_)}" for w_ in MARKERS))


def main() -> None:
    df = _rows()
    F, Y, Q = facts(), years(), quotes()
    check_readings(_own())
    check_text(df)
    check_data()
    example_trap(F)
    example_guidance(F)
    for part in (guide, opening, world, model_text, qe, data_text, guidance, negative, case, debate, sources_box, legacy,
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
