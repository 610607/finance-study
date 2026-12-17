"""Chapter 69 (欧债危机): every number and every quotation in zh/ch69_eurocrisis.tex.

    python3 checks/check_ch69.py

Inputs:
  eurocrisis_facts              quotations of the chapter's sources with their page: Mario Draghi's speech in London
                                (26 July 2012); the European Central Bank's press releases of 10 May 2010, 7 August 2011
                                and 6 September 2012 and the press conference of 6 September 2012; Shambaugh (2012) with
                                the comments of Ricardo Reis and Helene Rey and the general discussion; Lane (2013); the
                                Commission's report on Greek statistics (January 2010); the Commission staff's programmes
                                for Ireland, Portugal, Greece (the second) and Spain's financial sector; the Court of
                                Justice's press release of 16 June 2015; the Federal Constitutional Court's press releases
                                of 7 February 2014 and 21 June 2016; the Five Presidents' Report and its page; Eurostat's
                                metadata of the convergence yields; the Library of Congress's record of Mario Draghi.
                                data/fetch/verify_web_quotes.py checks the quotations; data/fetch/eurocrisis69.py fetches
                                the documents and checks each quotation of a PDF on its page
  eurocrisis_yields             Eurostat's ten-year bond yields (EMU convergence criterion), monthly, Greece, Ireland,
                                Portugal, Spain, Italy and Germany, January 2007 to November 2026
  eurocrisis_ameco              AMECO's current account, general government net lending and gross debt (per cent of GDP)
                                and unemployment rate: Greece, Ireland, Portugal, Spain, Italy, Germany, Japan, 2000-2025
  mof_jgb_curves                the Ministry of Finance's JGB yields (Chapter 3's snapshot): the ten-year yield at the
                                end of November 2011
  REUSED                        the records of Feldstein and Blanchard (Chapters 50 and 57), the European Commission's
                                legal notice (Chapter 50) and Eurostat's copyright notice (Chapter 57), checked by the
                                scripts of their chapters
  zh/...                        the statements of other chapters that this chapter repeats (EVENTS, told()); the
                                chapters that point here (POINTERS)

This script

1. reads the numbers of every row of eurocrisis_facts from its quotation by the rules of READINGS (or every figure,
   ALL) and compares them with the value column;
2. finds every “…” of the text among the renderings of TRANSLATIONS;
3. checks each number of the text with said(): the phrase is in the text and each number is the value of a row, a
   number another chapter prints, a result of the book's examples or of its measures on the data; every Arabic number
   of the text must lie in a phrase said() read (coverage()); every chain a = b of plain arithmetic in the text's math
   holds (arithmetic());
4. checks the three examples (the sector balances of 2007 on AMECO; the primary surplus that keeps the debt ratio
   constant, from Chapter 50's eq:budget-dynamics; the haircut of Greece's exchange of 2012), the measures of the text
   on Eurostat's yields and AMECO, the data of the figures (figsrc/fig_ch69.py imports them from here), the life
   dates, what other chapters tell, the licences and the bibliography block;
5. lists the rows no "% 据:" anchor of the text names (common.anchors).

Set CH69_TEX to a scratch copy of the chapter to run the checks on it (mutation tests).
"""
from __future__ import annotations
import os
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from common import ROOT, anchors, load_snapshot, quoted

TEX = Path(os.environ.get("CH69_TEX", ROOT / "zh" / "ch69_eurocrisis.tex"))   # a scratch copy for mutation tests
GUIDE = "没有自己货币的国家怎样应对危机？"                                    # Chapter 68's last words
NEXT = "利率为什么下降了几十年？低利率下，债务还可怕吗？"                      # Chapter 70's guide question
FETCH = "data/fetch/eurocrisis69.py"
SNAP = "eurocrisis_facts"
# the rows of other snapshots this chapter relies on, with the script that fetches each snapshot
REUSED = {"budget_facts": ("data/fetch/budget50.py", ("loc_feldstein", "loc_feldstein_d", "loc_feldstein_e",
                                                      "am_license")),
          "labor_facts": ("data/fetch/labor57.py", ("loc_blanchard", "estat_reuse"))}
# the data snapshots of this chapter, fetched by the same script, and the Ministry of Finance's yields of Chapter 3
YIELDS, AMECO = "eurocrisis_yields", "eurocrisis_ameco"
JGB, JGB_FETCH = "mof_jgb_curves", "data/fetch/mof_jgb.py"


# ---------------------------------------------------------------------------------------------------
# Loaders
@lru_cache(maxsize=None)
def _own() -> pd.DataFrame:
    df, m = load_snapshot(SNAP, dtype=str, keep_default_na=False)
    assert 69 in m["used_in"] and m["fetch"] == FETCH
    assert df["id"].is_unique
    return df


@lru_cache(maxsize=None)
def _rows() -> pd.DataFrame:
    """The rows of eurocrisis_facts and the rows of other snapshots that the chapter relies on."""
    parts = [_own().assign(snapshot=SNAP)]
    for name, (fetch, ids) in REUSED.items():
        df, m = load_snapshot(name, dtype=str, keep_default_na=False)
        assert 69 in m["used_in"] and m["fetch"].startswith(fetch), name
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
# The data: Eurostat's yields, AMECO and the Ministry of Finance's yield
GEO = ("el", "ie", "pt", "es", "it", "de")
COUNTRIES = ("GRC", "IRL", "PRT", "ESP", "ITA", "DEU", "JPN")


@lru_cache(maxsize=None)
def yields() -> pd.DataFrame:
    """Per cent per year, by month 'YYYY-MM'; NaN where Eurostat has no value."""
    df, m = load_snapshot(YIELDS, dtype={"month": str})
    assert 69 in m["used_in"] and m["fetch"] == FETCH and "@" not in str(m)
    assert list(df.columns) == ["month", *GEO]
    assert "(row estat_reuse of labor_facts)" in m["license"]
    v = m["documents"]["esyields_69"]["version"]
    assert "irt_lt_mcby_m" in v and "updated 2026-12-11" in v and "2007-01 to 2026-11" in v
    assert "doi:10.2908/IRT_LT_MCBY_M" in m["source"]
    df = df.set_index("month")
    assert list(df.index) == [str(p) for p in pd.period_range("2007-01", "2026-11", freq="M")]
    return df


def yld(geo: str, month: str) -> float:
    v = yields().loc[month, geo]
    assert not np.isnan(v), (geo, month)
    return float(v)


@lru_cache(maxsize=None)
def ameco() -> pd.DataFrame:
    df, m = load_snapshot(AMECO)
    assert 69 in m["used_in"] and m["fetch"] == FETCH and "@" not in str(m)
    assert list(df.columns) == ["country", "year", "ca", "gov", "debt", "unemployment", "nation"]
    assert "its files dated 24 November 2026" in m["documents"]["ameco_50"]["version"]
    assert "(row am_license of budget_facts)" in m["license"]
    assert tuple(df["country"].unique()) == COUNTRIES
    assert all(list(g["year"]) == list(range(2000, 2026)) for _, g in df.groupby("country"))
    # the only gap: Japan's net lending of 2025 in this vintage
    gaps = df[df.isna().any(axis=1)]
    assert gaps[["country", "year"]].values.tolist() == [["JPN", 2025]] and gaps["gov"].isna().all()
    return df.set_index(["country", "year"])


def am(country: str, year: int, col: str) -> float:
    return float(ameco().loc[(country, year), col])


@lru_cache(maxsize=None)
def jgb10(date: str) -> float:
    df, m = load_snapshot(JGB)
    assert 69 in m["used_in"] and m["fetch"] == JGB_FETCH
    assert "the last business day of each month before 2013" in m["notes"]
    row = df[df["date"] == date]
    assert len(row) == 1, date
    return float(row["10Y"].iloc[0])


@lru_cache(maxsize=None)
def measures() -> dict:
    """The measures of the text on the data."""
    y = yields()
    out: dict = {}
    # the sector balances of 2007: the rest of the economy (the private sector, the capital account left aside) is the
    # current account less government net lending (Chapter 5's eq:external-sectors)
    out["private"] = {c: am(c, 2007, "ca") - am(c, 2007, "gov") for c in COUNTRIES}
    out["peak_es"] = y["es"].idxmax()
    out["peak_el"] = (y["el"].idxmax(), float(y["el"].max()))
    out["missing"] = list(y.index[y.isna().any(axis=1)])
    out["unemployment_peak"] = {c: int(ameco().loc[c, "unemployment"].idxmax()) for c in ("GRC", "IRL", "PRT", "ESP")}
    return out


def check_data() -> None:
    m, y = measures(), yields()
    assert m["peak_es"] == "2012-07"                                  # 2007 年以来最高
    assert m["peak_el"] == ("2012-02", 29.24)
    assert m["missing"] == ["2015-07"] and np.isnan(y.loc["2015-07", "el"])
    assert m["unemployment_peak"] == {"GRC": 2013, "IRL": 2012, "PRT": 2013, "ESP": 2013}
    assert all(am("ESP", yr, "gov") > 0 for yr in (2005, 2006, 2007))   # 2005—2007 年都有盈余
    assert am("ESP", 2004, "gov") < 0 and am("ESP", 2008, "gov") < 0
    assert all(am(c, 2013, "ca") > 0 for c in ("ESP", "IRL", "PRT")) and am("GRC", 2013, "ca") < 0
    assert am("ITA", 2011, "debt") < am("JPN", 2011, "debt") and yld("it", "2011-11") > jgb10("2011-11-30")
    print(f"ok the data: Spain's highest month {m['peak_es']}, Greece's {m['peak_el']}; Greece's gap "
          f"{m['missing']}; the private balances of 2007 "
          + ", ".join(f"{c} {v:.2f}" for c, v in m["private"].items()))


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
    'loc_draghi_b': [('(b. |1947', 'num')],
    'dr_date': [('London|26', 'num'), ('July |2012', 'num')],
    'dr_halftrillion': [('the |two', 'card')],
    'smp_head': [('markets |10', 'num'), ('May |2010', 'num')],
    'smp_date': [('a |6', 'num'), ('on |12', 'num'), ('May |2010', 'num')],
    'e11_date': [('|7', 'num'), ('August |2011', 'num')],
    'omt_announced': [('|6', 'num'), ('September |2012', 'num'), ('on |2', 'num'), ('August |2012', 'num')],
    'omt_maturity': [('between |one', 'card'), ('and |three', 'card')],
    'pc_date': [('Main, |6', 'num'), ('September |2012', 'num')],
    'pc_dissent': [('There was |one', 'card')],
    'sh_intrade': [('least |one', 'card'), ('of |2013', 'num'), ('roughly |40', 'num'), ('over |65', 'num'),
                   ('November |2011', 'num')],
    'sh_greece2001': [('in |2001', 'num'), ('other |nine', 'card'), ('in |1999', 'num')],
    'sh_lolr': [('Obstfeld |1998', 'num')],
    'sh_holdgreek': [('equivalent of |25', 'num')],
    'sh_holdspain': [('roughly |20', 'num'), ('closer to |10', 'num')],
    'sh_frde': [('equivalent of |5', 'num')],
    'sh_anglo': [('roughly €|25', 'num')],
    'sh_ireland85': [('€|85', 'num'), ('of |2010', 'num')],
    'sh_wamu': [('nearly $|200', 'num')],
    'sh_loop': [('Sandri |2012', 'num')],
    'sh_ltro1': [('December |2011', 'num'), ('nearly €|500', 'num'), ('up to |3', 'num')],
    'sh_ltro2': [('February |29', 'num'), (', |2012', 'num'), ('over €|500', 'num')],
    'sh_intdef': [('at least |3', 'num'), ('in |1', 'num')],
    'sh_26': [('of |26', 'num'), ('to |1964', 'num')],
    'sh_25': [('been |25', 'num'), ('the |1', 'num'), (', |26', 'num'), ('the |3', 'num'), ('and |17', 'num'),
              ('the |5', 'num')],
    'sh_avenue': [('the |one', 'card')],
    'gd_feldstein': [('the |1990', 'num')],
    'la_jep': [('(|2012', 'num')],
    'gst_date': [('COM(|2010', 'num')],
    'gst_twice': [('on |2', 'num'), ('and |21', 'num')],
    'ie_guarantee': [('complete |two', 'card'), ('September |2008', 'num')],
    'ie_houseprice': [('mid-|1990', 'num'), ('and |2006', 'num')],
    'ie_46': [('some €|46', 'num'), ('(|29', 'num'), ('period |2009', 'num'), ('-|2010', 'num')],
    'ie_anglo': [('Total: €|29.3', 'num')],
    'ie_17': [('by |2010', 'num'), ('estimated |17', 'num'), ('over |11', 'num')],
    'ie_vicious': [('of |2010', 'num')],
    'ie_request': [('on |21', 'num'), ('November |2010', 'num'), ('€|85', 'num')],
    'ie_15': [('of €|15', 'num'), ('(|9', 'num'), ('by |2014', 'num')],
    'pt_78': [('EUR |78', 'num')],
    'pt_third': [('EUR |26', 'num')],
    'g2_130': [('EUR |130', 'num'), ('until |2014', 'num')],
    'g2_haircut': [('to |53.5', 'num')],
    'g2_206': [('On |24', 'num'), ('February |2012', 'num'), ('EUR |206', 'num')],
    'g2_315': [('of |31.5', 'num')],
    'g2_15': [('of |two', 'card'), ('of |15', 'num')],
    'g2_sd': [('On |27', 'num'), ('February |2012', 'num')],
    'g2_177': [('EUR |177', 'num'), ('EUR |152', 'num'), ('representing |85.8', 'num')],
    'g2_bind': [('on |9', 'num'), ('March |2012', 'num')],
    'g2_197': [('EUR |197', 'num'), ('or |95.7', 'num')],
    'es_request': [('On |25', 'num'), ('June |2012', 'num')],
    'es_100': [('On |4', 'num'), ('EUR |100', 'num')],
    'cj_date': [(', |16', 'num'), ('June |2015', 'num')],
    'cj_head': [('September |2012', 'num')],
    'cj_notactivated': [('than |two', 'card')],
    'cj_art': [('Articles |119', 'num'), (', |123', 'num')],
    'b14_date': [('No. |9', 'num'), ('/|2014', 'num'), ('of |7', 'num'), ('February |2014', 'num')],
    'b14_referred': [('of |6', 'num'), ('September |2012', 'num')],
    'b14_votes': [('with |6', 'num'), (':|2', 'num')],
    'b14_compact': [('of |2', 'num'), ('March |2012', 'num')],
    'b16_date': [('No. |34', 'num'), ('/|2016', 'num'), ('of |21', 'num'), ('June |2016', 'num')],
    'b16_objections': [('of |16', 'num'), ('June |2015', 'num')],
    'fp_date': [('date |22', 'num'), ('June |2015', 'num')],
    'fv_18m': [('with |18', 'num')],
    'fv_stage1': [('Stage |1', 'num'), ('(|1', 'num'), ('July |2015', 'num'), ('- |30', 'num'), ('June |2017', 'num')],
    'fv_final': [('by |2025', 'num')],
    'fv_transfers': [('in |one', 'card')],
    'rs_ulc': [('those |9', 'num'), ('almost |3', 'num'), ('almost |34', 'num')],
    'rs_why': [('least |two', 'card'), ('after |2008', 'num')],
    'rs_20bp': [('than |20', 'num')],
    'rs_north': [('in |2008', 'num')],
    'rs_reflection': [('before |2008', 'num')],
    'ry_lowdebt': [('in |2007', 'num')],
    'ry_breach': [('the |3', 'num'), ('the |1997', 'num')],
    'gd_solvable': [('|two', 'card'), ('the |three', 'card')],
    'sh_17parl': [('of |17', 'num')],
    'sh_efsfgiven': [('March |2012', 'num')],
    'sh_japan': [('late |1990', 'num'), ('early |2000', 'num')],
    'g2_30y': [('of |30', 'num'), ('in |2042', 'num')],
    'fv_four': [('on |four', 'card')],
    'g2_opposed': [('of |5.3', 'num')],
    'g2_foreign69': [('EUR |20', 'num'), ('or |69', 'num')],
    'g2_extend': [('until |23', 'num'), ('March |2012', 'num')],
    'g2_30bn': [('EUR |30', 'num')],
    'rs_10': [('for |10', 'num')],
    'sh_decade': [('of |5', 'num'), ('every |3', 'num')],
    'g2_21feb': [('On |21', 'num'), ('February |2012', 'num')],
    'mt_maturity': [('around |10', 'num')],
    'mt_greece': [('July |2015', 'num')],
    'sh_p182': [('reaches a |3', 'num'), ('the |three', 'card')],
}
# the rows that read every figure they print
ALL = ('sh_41', 'sh_t1after', 'sh_t1all', 'gst_revision', 'gst_2009', 'pt_10', 'pt_request', 'es_roe', 'ie_split')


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


N_QUOTED = 98
# printed page = PDF page + offset; the other PDFs print no page number (or not the PDF's)
OFFSETS = {"sham12_69": 156, "ecp497_69": -3}
UNNUMBERED = ("esgr10_69", "ec76_69", "ec79_69", "ec94_69", "ec118_69", "cjeu15_69", "five15_69")
WEB = ("draghi12_69", "smp10_69", "ecb110807_69", "omt12_69", "pc120906_69", "bverfg14_69", "bverfg16_69",
       "fivepage_69", "esms_69")
RECORD = ("loc_draghi69",)


def check_readings(df: pd.DataFrame) -> None:
    src = meta()["sources"]
    n = 0
    for r in df.itertuples():
        assert r.file in src, (r.id, r.file)
        assert r.quote, f"{r.id}: no quotation"
        assert "@" not in r.quote + r.note, f"{r.id}: an e-mail address"
        for bad in ("We thank", "wish to thank", "would like to thank", "grateful", "Tel", "Fax", "Rintheimer",
                    "Press and Information", "Acknowledg", "Contact", "Karlsruhe"):
            assert bad not in r.quote, (r.id, bad)                       # no contact or acknowledgement line
        vals = [float(x) for x in r.value.split(";")] if r.value else []
        got = read_text(r.id, " ".join(r.quote.split()))
        n += bool(vals)
        assert [round(g, 6) for g in got] == [round(v, 6) for v in vals], f"{r.id}: read {got}, value column {vals}"
    quoted("rows with values, each read from its quotation", n, N_QUOTED)
    assert set(READINGS) <= set(df["id"]) and set(ALL) <= set(df["id"]) and not set(READINGS) & set(ALL)
    assert set(src) == set(df["file"]), sorted(set(src) ^ set(df["file"]))
    assert not [k for k, s in src.items() if "charmap" in s]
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
        if g is None:                                    # the cover of the Economic Paper prints no number
            g = re.fullmatch(r"front matter \(PDF p\. (\d+)\)", r.juan)
            assert g and int(g.group(1)) + OFFSETS[r.file] < 1, (r.id, r.juan)
            continue
        assert int(g.group(1)) == int(g.group(2)) + OFFSETS[r.file], (r.id, r.juan)
    # the versions
    for key, off in OFFSETS.items():
        assert f"printed page = PDF page {'+' if off > 0 else '-'} {abs(off)}" in version(key), key
    for key in UNNUMBERED:
        assert "(PDF pages)" in version(key), key
    assert "Spring 2012, pp. 157-231" in version("sham12_69") and "Economic Papers 497, April 2013" in version("ecp497_69")
    assert "COM(2010) 1 final, 8 January 2010" in version("esgr10_69")
    for key, words in (("ec76_69", "Occasional Papers 76, February 2011"), ("ec79_69", "Occasional Papers 79, June 2011"),
                       ("ec94_69", "Occasional Papers 94, March 2012"), ("ec118_69", "Occasional Papers 118, October 2012"),
                       ("cjeu15_69", "Press Release No 70/15"), ("bverfg14_69", "Press Release No. 9/2014"),
                       ("bverfg16_69", "Press Release No. 34/2016"), ("five15_69", "22 June 2015"),
                       ("smp10_69", "10 May 2010"), ("ecb110807_69", "7 August 2011"), ("omt12_69", "6 September 2012"),
                       ("pc120906_69", "6 September 2012"), ("draghi12_69", "26 July 2012")):
        assert words in version(key), key
    print(f"ok {len(df)} rows; {len(READINGS)} read by rules, {len(ALL)} read whole")


# ---------------------------------------------------------------------------------------------------
# 2. The quotations of the text: each “…” is a rendering of words of rows
TRANSLATIONS: dict[str, tuple[str, ...]] = {
    "厄运循环": ("rs_loop",),
    "不惜一切代价": ("dr_whatever",),
    "相信我，这就够了。": ("dr_enough",),
    "明显": ("b16_manifest",),
}
# the words of the source each rendering renders, in the quotation
KEYWORDS: dict[str, list[str]] = {
    "rs_loop": ["diabolical loop"],
    "dr_whatever": ["whatever it takes"],
    "dr_enough": ["believe me, it will be enough."],
    "b16_manifest": ['"manifestly"'],
}


def tex_text() -> str:
    return "\n".join(l for l in TEX.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("%"))


def text_quotations() -> list[str]:
    """The “…” of the text; the chapter's question is in the guide and ends the opening, and the last words are
    Chapter 70's question."""
    t = tex_text().rstrip()
    assert t.endswith(NEXT), "the last words are not Chapter 70's question"
    assert t.count(GUIDE) == 2 and "\\guidequestion{" + GUIDE in t and "谁来接？" + GUIDE in t
    return re.findall(r"“([^”]*)”", t)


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


N_CHAINS = 13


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
def surplus(r: float, g: float, b: float) -> float:
    """The primary surplus (share of GDP) that keeps the debt ratio constant: (r - g)/(1 + g) b (Chapter 50)."""
    return (r - g) / (1 + g) * b


def next_ratio(r: float, g: float, b: float, s: float = 0.0) -> float:
    """b_{t+1} = (1 + r)/(1 + g) b_t - s_t (Chapter 50's eq:budget-dynamics)."""
    return (1 + r) / (1 + g) * b - s


def example_sectors(F) -> None:
    m = measures()
    ca = {c: am(c, 2007, "ca") for c in COUNTRIES}
    gov = {c: am(c, 2007, "gov") for c in COUNTRIES}
    words = "\\underbrace{(S-I)}_{\\text{私人部门}}+\\underbrace{(T-G)}_{\\text{政府}}+\\underbrace{(-\\mathit{CA})}_{\\text{国外}}=0"
    told("ch05_external", words)
    say("私人部门的净借出$S-I$加上政府的净借出$T-G$，等于经常账户差额$\\mathit{CA}$")
    said("按 AMECO，2007 年西班牙的$\\mathit{CA}$是 GDP 的$-9.35\\%$，政府净借出$+1.88\\%$", 2007, ca["ESP"], gov["ESP"])
    said("希腊分别是$-14.29\\%$与$-6.81\\%$", ca["GRC"], gov["GRC"])
    said("（1）两国私人部门的净借出各是多少？（2）谁在向外国借钱？（3）德国的$\\mathit{CA}$是$+6.62\\%$，政府$+0.15\\%$，它的私人"
         "部门呢？", 1, 2, 3, ca["DEU"], gov["DEU"])
    es, el, de = round(ca["ESP"], 2) - round(gov["ESP"], 2), round(ca["GRC"], 2) - round(gov["GRC"], 2), \
        round(ca["DEU"], 2) - round(gov["DEU"], 2)
    said("（1）$S-I=\\mathit{CA}-(T-G)$。西班牙：$-9.35-1.88=-11.23$，私人部门净借入 GDP 的约 11.2\\%。希腊：$-14.29+6.81=-7.48$"
         "（本书的计算）", 1, ca["ESP"], gov["ESP"], es, m["private"]["ESP"], ca["GRC"], gov["GRC"], el)
    assert gov["ESP"] > 0 and m["private"]["ESP"] < ca["ESP"] < 0                  # 向外国借钱的全是私人部门
    share = round(gov["GRC"], 2) / round(ca["GRC"], 2)
    said("（2）西班牙政府有盈余，向外国借钱的全是私人部门；希腊的逆差里，政府约占一半，$6.81/14.29\\approx0.48$（本书的计算）", 2,
         gov["GRC"], ca["GRC"], share)
    assert 0.45 < gov["GRC"] / ca["GRC"] < 0.5
    nat = am("GRC", 2007, "nation")                     # AMECO's UBLA: the current account plus the capital account
    say("AMECO 还给出整个经济的净借出，即经常账户加上资本账户（本书的解读）")
    said("希腊 2007 年是$-12.11\\%$", 2007, nat)
    kap = nat - ca["GRC"]
    assert 2.1 < kap < 2.3
    said("资本账户的顺差约为 GDP 的 2.2\\%（本书的计算）", kap)
    said("算上资本账户，私人部门净借入$12.11-6.81=5.30$（本书的计算）", -nat, -gov["GRC"],
         round(-nat, 2) - round(-gov["GRC"], 2))
    assert abs((gov["GRC"] - nat) - 5.30) < 0.01
    said("政府的份额是$6.81/12.11\\approx0.56$，仍是一半上下（本书的计算）", gov["GRC"], nat, gov["GRC"] / nat)
    assert 0.5 < gov["GRC"] / nat < 0.6
    said("（3）$6.62-0.15=6.47$，德国的私人部门净借出 GDP 的约 6.5\\%，钱借给了外国（本书的计算）", 3, ca["DEU"], gov["DEU"],
         de, m["private"]["DEU"])
    print(f"ok the sector balances of 2007: Spain's private sector {m['private']['ESP']:.2f}, Greece's "
          f"{m['private']['GRC']:.2f}, Germany's {m['private']['DEU']:.2f} per cent of GDP")


B, G = 1.2, 0.02                                    # the example's debt ratio and nominal growth (本书的设定)


def example_debt(F) -> None:
    has("sh_eqdef", "D is the debt-to-GDP ratio, R is the nominal interest rate, g is the nominal growth rate")
    said("债务率不变时，基本盈余$s$要等于$\\frac{r-g}{1+g}\\,b$", 1)
    told("ch50_budget", "s^{*}=\\frac{r-g}{1+g}\\,b")
    said("设债务率$b=1.2$，名义增长率$g=2\\%$（本书的设定）", B, 100 * G)
    said("Shambaugh 用的是它的近似式，右边不除以$1+g$（本书的解读）", 1)      # his (1): ΔD = (R - g) D + primary
    said("（1）名义利率$r=4\\%$时，所需的$s$是多少？（2）利率升到 7\\% 呢？（3）利率 7\\%、基本预算平衡时，债务率一年上升多少？", 1, 4, 2,
         7, 3, 7)
    s4, s7 = surplus(0.04, G, B), surplus(0.07, G, B)
    said("（1）$s=0.02\\times1.2/1.02\\approx0.0235$，即 GDP 的 2.35\\%（本书的计算）", 1, 0.04 - G, B, 1 + G, s4, 100 * s4)
    said("（2）$0.05\\times1.2/1.02\\approx0.0588$，要多拿出 GDP 的约 3.5\\%（本书的计算）", 2, 0.07 - G, B, 1 + G, s7,
         100 * (s7 - s4))
    b1 = next_ratio(0.07, G, B)
    said("（3）$1.07/1.02\\times1.2\\approx1.259$，上升约 5.9 个百分点（本书的计算）", 3, 1.07, 1 + G, B, b1, 100 * (b1 - B))
    # with a balanced primary budget the rise is the surplus the stable ratio would need, times (1 + g)/(1 + g) = 1
    assert abs((b1 - B) - s7) < 1e-12
    # the self-check: 7 per cent against 4 per cent growth
    s_ = surplus(0.07, 0.04, B)
    said("利率 7\\%、名义增长率 4\\% 时，所需的$s$是多少", 7, 4)
    said("\\item $0.03\\times1.2/1.04\\approx0.0346$，即 GDP 的约 3.5\\%（本书的计算）", 0.03, B, 1.04, s_, 100 * s_)
    print(f"ok the surplus that keeps the ratio at {B}: {s4:.4f} at 4 per cent, {s7:.4f} at 7 per cent; the ratio "
          f"rises to {b1:.4f} with a balanced primary budget")


def example_psi(F) -> None:
    new, notes, haircut = F["g2_315"][0], F["g2_15"][1], F["g2_haircut"][0]
    assert 100 - new - notes == haircut
    total = F["g2_197"][0]
    said("旧债换成面值 31.5\\% 的新国债与 15\\% 的欧洲金融稳定基金票据", new, notes)
    said("（1）名义减记是多少？（2）约 1,970 亿欧元的债券参加了交换，名义上减了多少？（3）票据的钱从哪里来？", 1, 2, 10 * total, 3)
    said("（1）$100-31.5-15=53.5$，即 53.5\\%，与欧元集团认可的数相同（本书的计算）", 1, 100, new, notes, haircut, haircut)
    cut = 10 * total * haircut / 100
    said("（2）$1970\\times0.535\\approx1054$，约 1,054 亿欧元（本书的计算）", 2, 10 * total, haircut / 100, cut, cut)
    said("（3）由欧元区成员国通过欧洲金融稳定基金的贷款出资，最多 300 亿欧元", 3, 10 * F["g2_30bn"][0])
    has("g2_30bn", "contribute up to EUR 30 billion via an EFSF loan")
    # the notes are lent to Greece by the EFSF: Greece owes its private creditors 100 - 31.5 less, in all 53.5 less
    said("希腊欠私人的债每 100 少了 68.5，欠的总额只少了 53.5（本书的计算）", 100, 100 - new, 100 - new - notes)
    print(f"ok the haircut: 100 - {new} - {notes} = {haircut}; on EUR {10 * total:.0f} hundred million, {cut:.0f}")


# ---------------------------------------------------------------------------------------------------
# 5. The text, section by section
def guide(F, Y, Q):
    said("\\item 分析 2012 年“不惜一切代价”的承诺", Y["dr_whatever"])


def opening(F, Y, Q):
    d = F["dr_date"]
    has("dr_venue", "Global Investment Conference in London"), has("dr_president", "President of the European Central Bank")
    has("loc_draghi", "Draghi, Mario")
    said("2012 年 7 月 26 日，欧洲央行行长德拉吉（Mario Draghi，1947 年生）在伦敦的全球投资大会上演讲", d[1], 7, d[0],
         F["loc_draghi_b"][0])
    has("dr_fragmentation", "retreated within their national boundaries", "interbank market is not functioning")
    has("dr_irreversible", "the euro is irreversible"), has("dr_whatever", "Within our mandate")
    said("按欧盟统计局的月度数据，那个月西班牙十年期国债的收益率是 6.79\\%，德国只有 1.24\\%", yld("es", "2012-07"),
         yld("de", "2012-07"))
    said("西班牙的这个数是 2007 年以来最高的（本书的计算）", 2007)
    assert measures()["peak_es"] == "2012-07"
    o = F["omt_announced"]
    said("9 月 6 日，欧洲央行公布了一个购买国债的计划", 9, o[0])
    said("到 12 月，西班牙的收益率降到 5.34\\%，意大利从 7 月的 6.00\\% 降到 4.54\\%", 12, yld("es", "2012-12"), 7,
         yld("it", "2012-07"), yld("it", "2012-12"))
    said("欧盟法院 2015 年 6 月说，计划宣布两年多以后，仍然没有启动过", F["cj_date"][1], 6)
    has("cj_notactivated", "More than two years after that announcement", "has still not been activated")
    say("银行倒了，谁来付账？国债没人买了，谁来接？" + GUIDE)
    # what Chapter 60 told
    said("\\chref{ch:euro}讲过，加入欧元的国家连本国的货币也放弃了，货币政策由一家中央银行统一决定")
    told("ch60_euro", "连本国的货币也放弃"), told("ch60_euro", "一家中央银行统一决定")
    say("那一章还讲过，条约禁止央行向成员国政府透支或提供任何其他信贷",
        "另有一条不救助条款：共同体与成员国都不为另一个成员国政府的债务负责")


def world(F, Y, Q):
    g = F["sh_greece2001"]
    said("欧元 1999 年诞生，希腊 2001 年加入，所以它的利率比别国晚一些趋同", g[2], g[0])
    has("sh_greece2001", "converged slightly later")
    said("Shambaugh 在 2012 年春的《欧元的三重危机》里说", Y["sh_title"])
    has("sh_title", "The Euro's Three Crises"), has("sh_converged", "no euro-area country would default")
    said("各国利率最后彼此相差不到 20 个基点，即 0.2 个百分点", F["rs_20bp"][0], F["rs_20bp"][0] / 100)
    said("2007 年 1 月，希腊十年期国债的收益率是 4.28\\%，德国是 4.02\\%", 2007, 1, yld("el", "2007-01"), yld("de", "2007-01"))
    gap = yld("el", "2007-01") - yld("de", "2007-01")                              # 只差约四分之一个百分点
    assert abs(gap - 0.25) < 0.02 and gap > F["rs_20bp"][0] / 100, gap          # a little over Reis's 20 bp
    say("德国是 4.02\\%，只差约四分之一个百分点\\cite{eurostat69}（本书的计算）")
    has("rs_euro", "removed exchange rate risk")
    said("直到 2008 年的世界金融危机让各地的风险溢价上升", F["rs_north"][0])
    words = "他们说，2004 年起德国的顺差大增，抵消它的是意大利、希腊，尤其是西班牙等成员国扩大的逆差"
    said("\\chref{ch:moderation}讲过，Obstfeld 与 Rogoff 说，2004 年起德国的顺差大增，抵消它的是意大利、希腊，尤其是西班牙等成员国"
         "扩大的逆差", *told("ch62_moderation", words))
    ca = {c: am(c, 2007, "ca") for c in COUNTRIES}
    said("按欧盟委员会的年度宏观经济数据库 AMECO，2007 年希腊的经常账户逆差是 GDP 的 14.3\\%", 2007, ca["GRC"])
    said("葡萄牙是 9.7\\%，西班牙 9.4\\%，爱尔兰 6.5\\%", ca["PRT"], ca["ESP"], ca["IRL"])
    said("意大利只有 1.4\\%，德国则有 6.6\\% 的顺差", ca["ITA"], ca["DEU"])
    assert all(ca[c] < 0 for c in ("GRC", "PRT", "ESP", "IRL", "ITA")) and ca["DEU"] > 0
    assert sorted(("GRC", "PRT", "ESP", "IRL", "ITA"), key=lambda c: ca[c]) == ["GRC", "PRT", "ESP", "IRL", "ITA"]
    has("ry_greece", "public finances were clearly in shambles"), has("ry_portugal", "less clear-cut")
    said("外围国家 2007 年要么债务率低", F["ry_lowdebt"][0])
    has("ry_lowdebt", "(Spain and Ireland)", "primary surpluses (Italy)")
    said("按 AMECO，2007 年西班牙的债务率是 35.7\\%，爱尔兰是 24.0\\%", 2007, am("ESP", 2007, "debt"), am("IRL", 2007, "debt"))
    b = F["ry_breach"]
    said("一再突破 1997 年《稳定与增长公约》定的 3\\% 上限", b[1], b[0])
    has("ry_frde", "larger than those of Spain and Ireland"), has("gd_quicksand", "built on quicksand", "housing sector")
    said("Lane 2013 年说，经常账户逆差大的国家面临", Y["la_title"])
    has("la_suddenstop", "\"sudden stop\"", "go into reverse"), has("rs_suddenstop", "hit with a sudden stop")


def five(F, Y, Q):
    tw, rv, p9 = F["gst_twice"], F["gst_revision"], F["gst_2009"]
    said("2009 年 10 月，希腊政府两次向欧盟统计局报告财政数字，一次在 2 日，一次在 21 日", Y["gst_twice"], 10, *tw)
    has("gst_twice", "twice in October")
    said("21 日的报告把 2008 年的赤字从 GDP 的 5.0\\% 改成了 7.7\\%", rv[0], rv[1], rv[2], rv[4])
    said("2009 年的计划赤字从 3.7\\% 改成了 12.5\\%", *p9)
    has("gst_date", "8.1.2010")
    said("欧盟委员会 2010 年 1 月说，这样大的修订在其他成员国极为罕见", F["gst_date"][0], 1)
    has("gst_rare", "extremely rare"), has("gst_quality", "lack of quality")
    said("\\chref{ch:euro}讲过，条约给政府赤字定的参考值是 GDP 的 3\\%", *told("ch60_euro", "政府赤字的参考值是 GDP 的 3\\%"))
    t68 = told("ch68_multipliers", "2010 年 5 月 2 日，希腊与欧盟委员会、欧洲央行和国际货币基金组织宣布，就一个三年的经济与金融政策方案达成协议")
    said("\\chref{ch:multipliers}讲过，2010 年 5 月，希腊与欧盟委员会、欧洲央行和国际货币基金组织达成了三年的方案，官方融资合计 1,100 亿欧元",
         t68[0], t68[1], *told("ch68_multipliers", "官方融资合计 1,100 亿欧元"))
    said("那一章还讲过，到 2013 年，希腊的实际 GDP 比 2009 年少了约 24\\%",
         *told("ch68_multipliers", "希腊的实际 GDP 2013 年比 2009 年少了约 24\\%"))
    # the case box: Ireland
    said("{爱尔兰 · 2008—2010 · 担保与救助}", Y["ie_guarantee"], 2010)
    has("ie_construction", "Construction, notably housing"), has("ie_houseprice", "highest among EU countries")
    hp = F["ie_houseprice"]
    said("从 1990 年代中期到 2006 年，爱尔兰的房价涨幅是欧盟国家里最高的", hp[0], hp[1])
    gu = F["ie_guarantee"]
    said("2008 年 9 月，政府给银行的负债提供了为期两年的全面担保", gu[1], 9)
    has("ie_guarantee", "September 2008"), has("ie_cifs", "apart from undated subordinated debt"), has("ie_twin", "twin problems")
    i46 = F["ie_46"]
    said("2009—2010 年，政府向国内银行注资约 460 亿欧元，占 GDP 的 29\\%", i46[2], i46[3], 10 * i46[0], i46[1])
    said("其中盎格鲁爱尔兰银行一家是 293 亿欧元", 10 * F["ie_anglo"][0])
    i17 = F["ie_17"]
    said("到 2010 年，名义 GDP 比高峰时下降约 17\\%，基础赤字超过 11\\%", *i17)
    has("ie_17", "in nominal terms", "underlying government deficit")
    said("按 AMECO，2010 年的政府赤字是 GDP 的 32.2\\%，多出来的部分主要是银行注资（本书的解读）", 2010, am("IRL", 2010, "gov"))
    said("2010 年秋天，投资者对爱尔兰失去信心，触发了恶性循环", F["ie_vicious"][0])
    has("ie_vicious", "autumn of 2010"), has("ie_outflows", "Deposit outflows")
    rq = F["ie_request"]
    said("11 月 21 日，爱尔兰当局请求外部援助", 11, rq[0])
    said("欧盟委员会与国际货币基金组织同它在职员层面商定了 850 亿欧元的援助", 10 * rq[2])
    sp = F["ie_split"]
    assert sum(sp) == rq[2]                                                          # 45 + 22.5 + 17.5 = 85
    said("钱来自欧盟 450 亿欧元、国际货币基金组织 225 亿欧元，爱尔兰自己的金融缓冲出 175 亿欧元", *[10 * x for x in sp])
    has("ie_split", "Irish financial buffers")
    i15 = F["ie_15"]
    said("方案要求到 2014 年整顿财政 150 亿欧元，即 GDP 的 9\\%", i15[2], 10 * i15[0], i15[1])
    said("担保是在 2008 年 9 月给出的", gu[1], 9)
    # Portugal
    has("pt_noboom", "did not witness a property boom"), has("pt_lowgrowth", "for more than a decade")
    has("pt_wages", "significantly and persistently above productivity growth")
    p10 = F["pt_10"]
    said("2011 年 4 月 6 日，葡萄牙两年期国债的利率超过 10\\%，十年期接近 9\\%", p10[1], 4, p10[0], p10[3], p10[5])
    has("pt_10", "6 April 2011"), has("pt_request", "7 April 2011")
    assert F["pt_request"][0] == p10[0] + 1                                       # 第二天
    has("pt_troika", "the Troika consisting of the European Commission, ECB and IMF")
    said("融资最多 780 亿欧元", 10 * F["pt_78"][0])
    assert 3 * F["pt_third"][0] == F["pt_78"][0]                                  # 各出三分之一
    has("pt_third", "One third"), has("pt_efsf", "another third", "the final third by the IMF")
    # Spain
    has("es_boom", "credit-driven domestic demand boom"), has("es_bubble", "real estate bubble")
    roe = F["es_roe"]
    said("银行业的股本回报率从 2008 年年中的约 17\\% 降到 2011 年底的 2.8\\%", roe[1], roe[0], roe[3], roe[2])
    has("es_loop", "negative feedback loop")
    rq = F["es_request"]
    said("2012 年 6 月 25 日，西班牙政府为银行业的重组与补充资本请求外部援助", rq[1], 6, rq[0])
    e1 = F["es_100"]
    said("7 月 4 日，双方在职员层面商定了最多 1,000 亿欧元的融资", 7, e1[0], 10 * e1[1])
    has("es_100", "On 4 July"), has("es_esm", "without gaining seniority status")
    said("西班牙的政府 2005—2007 年都有盈余，2009 年的赤字却是 GDP 的 11.2\\%", 2005, 2007, 2009, am("ESP", 2009, "gov"))
    # Italy
    said("按 AMECO，它的债务率 2007 年是 103.5\\%，2011 年是 119.3\\%", 2007, am("ITA", 2007, "debt"), 2011,
         am("ITA", 2011, "debt"))
    e = F["e11_date"]
    said("2011 年 8 月 7 日，欧洲央行管理委员会欢迎意大利与西班牙政府宣布的财政与结构改革新措施", e[1], 8, e[0])
    has("e11_welcome", "Italy and Spain"), has("e11_smp", "actively implement its Securities Markets Programme")
    said("它将积极实施 2010 年 5 月开始的购债计划", F["smp_head"][1], 5)
    said("11 月，意大利十年期国债的收益率是 7.06\\%", 11, yld("it", "2011-11"))
    assert measures() and yields()["it"].idxmax() == "2011-11"


def loop(F, Y, Q):
    has("sh_three", "There is a banking crisis", "There is a sovereign debt crisis"), has("sh_growth", "growth crisis")
    said("希腊的商业银行持有的希腊国债约相当于 GDP 的 25\\%", F["sh_holdgreek"][0])
    said("西班牙的银行持有本国国债约相当于 GDP 的 20\\%，意大利与葡萄牙的银行接近 10\\%", *F["sh_holdspain"])
    said("约相当于本国 GDP 的 5\\%", F["sh_frde"][0])
    has("sh_frde", "banks in France and Germany", "GIIPS"), has("sh_wipe", "wipe out the capital")
    has("sh_tier", "core tier 1 bank capital"), has("sh_markdown", "significant markdown")
    say("他说，持有的国债超过自身资本的银行，只要其中一部分归零，资本就会被抹掉")
    say("国债的价值不大可能跌到零，可大幅减值的威胁，有助于解释欧元区的银行当时为什么融资困难")
    has("sh_acharya", "directly translated")
    s41 = F["sh_41"]
    said("政府对金融部门的直接支持，在希腊与比利时约是 GDP 的 6\\%，在荷兰与德国是 13\\%—14\\%", *s41[:3])
    has("sh_imf", "by mid-2011", "not including liability guarantees")
    say("他引国际货币基金组织的估计说，不算负债担保")
    said("这些是到 2011 年年中的数，爱尔兰高达 41\\%", 2011, s41[3])
    said("光是救盎格鲁爱尔兰银行，就花了爱尔兰政府约 250 亿欧元", 10 * F["sh_anglo"][0])
    said("他引 Mody 与 Sandri 2012 年的研究说", F["sh_loop"][0])
    has("rs_loop", "took over"), has("gd_mishkin", "misbehaves badly enough")
    has("sh_euronomics", "composed of academics from various euro-area nations", "has dubbed")
    say("Shambaugh 说，这个名字是 Euro-nomics 小组起的，小组由欧元区各国的学者组成")
    # the compare box
    said("华盛顿互惠银行倒闭时存款近 2,000 亿美元", 10 * F["sh_wamu"][0])
    has("sh_fdic", "JP Morgan Chase", "avoid any fiscal cost")
    # Shambaugh: "the European Union provided a loan of €85 billion"; the €85bn programme was EU, IMF and Ireland's own
    said("盎格鲁爱尔兰银行花了爱尔兰政府约 250 亿欧元；2010 年秋有了 850 亿欧元的援助方案", 10 * F["sh_anglo"][0],
         F["sh_ireland85"][1], 10 * F["sh_ireland85"][0])
    has("sh_ireland85", "in the fall of 2010"), has("sh_responsible", "directly responsible")
    has("sh_fed", "California or Illinois"), has("sh_riskfree", "lacks a common risk-free bond")
    has("sh_solvent", "even if its primary budget is in balance")
    say("\\chref{ch:budget}的债务动态可以把这句话算出来")
    told("ch50_budget", "b_{t+1}=\\frac{1+r}{1+g}\\,b_t-s_t")


def ecb(F, Y, Q):
    said("\\chref{ch:euro}讲过，Obstfeld 1998 年说，条约没有给欧洲央行最后贷款人的法定职责，也没有禁止它担当这个角色",
         *told("ch60_euro", "Obstfeld 1998 年说，条约没有给欧洲央行最后贷款人的法定职责"))
    told("ch60_euro", "条约也没有禁止它担当这个角色")
    assert F["sh_lolr"][0] == 1998
    said("Shambaugh 2012 年说的是同一件事", Y["sh_lolr"])
    has("sh_lolr", "although it can act as one (Obstfeld 1998)"), has("sh_liquidity", "only a central bank can instantly")
    h = F["smp_head"]
    said("2010 年 5 月 10 日，欧洲央行管理委员会决定采取几项措施", h[1], 5, h[0])
    has("smp_head", "10 May 2010"), has("smp_what", "Securities Markets Programme", "dysfunctional")
    has("smp_scope", "determined by the Governing Council")
    say("\\chref{ch:interwar}讲过冲销：央行让国内资产反向变动，抵消储备的进出，国内的货币不受影响")
    told("ch27_interwar", "冲销则让$A$反向变动，抵消储备的进出，国内的货币与物价不受影响")
    has("smp_sterilise", "re-absorb the liquidity")
    l1, l2 = F["sh_ltro1"], F["sh_ltro2"]
    said("2011 年 12 月，它通过\\textbf{长期再融资操作}（long-term refinancing operation），以低利率向银行贷出近 5,000 亿欧元，"
         "期限最长 3 年", l1[0], 12, 10 * l1[1], l1[2])
    said("2012 年 2 月 29 日的第二次操作，又提供了 5,000 亿欧元以上", l2[1], 2, l2[0], 10 * l2[2])
    has("dr_halftrillion", "half a trillion of net liquidity")
    assert F["dr_halftrillion"][0] == 2                                             # 两次操作
    has("sh_efsf", "too small to be a lender of last resort"), has("sh_adamant", "will not act as a lender of last resort")
    has("sh_impunity", "borrow with impunity"), has("sh_noauthority", "has no such authority")
    has("dr_premia", "the risk of convertibility"), has("dr_remit", "come into our mandate")
    it = F["sh_intrade"]
    said("到他写论文时，至少一个欧元区国家 2013 年底前离开欧元区的概率约 40\\%", it[1], it[2])   # March 2012 (the note)
    said("这个概率 2011 年 11 月一度超过 65\\%", it[4], 11, it[3])
    has("sh_intrade", "by the end of 2013")
    o = F["omt_announced"]
    said("2012 年 9 月 6 日，管理委员会公布了直接货币交易的技术细节，这个计划 8 月 2 日已经宣布", o[1], 9, o[0], 8, o[2])
    has("omt_aim", "singleness of the monetary policy"), has("omt_cond", "strict and effective conditionality")
    has("omt_discretion", "in full discretion"), has("omt_nolimit", "No ex ante quantitative limits")
    assert F["omt_maturity"] == [1, 3]
    has("omt_paripassu", "pari passu"), has("omt_sterilised", "fully sterilised"), has("omt_smpend", "herewith terminated")
    pc = F["pc_date"]
    assert pc[0] == o[0] and pc[1] == o[1]                                          # 当天的记者会
    has("pc_dissent", "one dissenting view"), has("pc_backstop", "fully effective backstop", "severe challenges for price stability")
    said("{两个购债计划：证券市场计划与直接货币交易}{证券市场计划（2010）}{直接货币交易（2012）}", h[1], o[1])
    has("omt_weekly", "on a weekly basis"), has("smp_edp", "excessive deficit procedures")
    has("omt_imf", "The involvement of the IMF"), has("pc_seniority", "does not apply to the SMP holdings")
    said("按欧盟法院 2015 年新闻稿的转述，欧洲央行认为", F["cj_date"][1])
    has("cj_premia", "In the ECB's view", "excessive risk premia"), has("cj_asserted", "The ECB has asserted")
    has("cj_sufficient", "simply making the announcement")
    # the figure's caption
    said("(a) 希腊（蓝色实线）与德国（琥珀色虚线），2007 年 1 月—2026 年 11 月；希腊 2015 年 7 月市场关闭，没有数据", 2007, 1, 2026,
         11, F["mt_greece"][0], 7)
    said("(b) 西班牙（蓝色实线）与意大利（琥珀色虚线）对德国的利差（百分点），2010 年 1 月—2014 年 12 月；点线是 2012 年 7 月与 9 月",
         2010, 1, 2014, 12, 2012, 7, 9)


def adjust(F, Y, Q):
    has("la_minor", "only minor movement in real exchange rates"), has("la_exit", "declining to rollover")
    has("sh_intdevdef", "without a change in the nominal exchange rate")
    d = F["sh_intdef"]
    said("Shambaugh 把一年里本币实际贬值至少 3\\%、名义汇率没有类似变动的情形算作一次", d[0])
    assert d[1] == 1                                                               # 一年里
    said("他用 26 个主要是发达国家的数据，上溯到 1964 年", *F["sh_26"])
    t1a, t1 = F["sh_t1all"], F["sh_t1after"]
    assert t1a[0] == F["sh_26"][1] and F["sh_25"][0] == 25 and F["sh_25"][1] == 1
    said("一年期的内部贬值有 25 次，同期所有的实际贬值有 255 次", F["sh_25"][0], t1a[1])
    has("sh_t1all", "All devaluations, since 1964"), has("sh_t1after", "Internal devaluations only, after 1990")
    said("1990 年以后，一年期的内部贬值只有 3 次", t1[0], t1[1])
    has("sh_rare", "slow and painful route")
    j = F["sh_japan"]
    say("他说，在普遍低通胀的时代，内部贬值很少见")
    said("1990 年以后的例子里，有 1990 年代末到 2000 年代初的日本", t1[0], j[0], j[1])
    has("sh_japan", "late 1990s and early 2000s"), has("sh_ireland", "wages and prices have fallen")
    p182 = F["sh_p182"]
    assert p182 == [d[0], t1[1]]                         # the 3% of the definition; Table 1's three episodes
    has("sh_p182", "Hong Kong (twice) and Ireland")
    said("一年期的那 3 次是香港两次、爱尔兰一次，日本的通缩里没有哪一年的实际贬值达到 3\\%", p182[1], p182[0])
    dc = F["sh_decade"]
    said("他估算，希腊若每 3 年恢复 5\\% 的竞争力，要内部贬值大约十年", dc[1], dc[0])
    has("sh_decade", "roughly a decade")
    u = lambda c, y: am(c, y, "unemployment")                                       # noqa: E731
    said("按 AMECO，希腊的失业率从 2007 年的 8.6\\% 升到 2013 年的 27.8\\%", 2007, u("GRC", 2007), 2013, u("GRC", 2013))
    said("西班牙同期从 8.2\\% 升到 26.1\\%", u("ESP", 2007), u("ESP", 2013))
    said("葡萄牙从 9.5\\% 升到 17.2\\%，爱尔兰 2012 年是 15.5\\%", u("PRT", 2007), u("PRT", 2013), 2012, u("IRL", 2012))
    said("到 2013 年，西班牙的经常账户已有 GDP 的 2.1\\% 的顺差，爱尔兰 2.4\\%，葡萄牙 0.8\\%", 2013, am("ESP", 2013, "ca"),
         am("IRL", 2013, "ca"), am("PRT", 2013, "ca"))
    has("la_rigid", "sufficiently strong", "sharp increases in unemployment")
    say("紧缩加重了收缩吗？\\chref{ch:multipliers}讲过这场争论。")
    told("ch68_multipliers", "\\guidequestion{衰退时削减赤字，债务率会下降还是上升？}")
    has("ry_selfdefeating", "self-defeating"), has("rs_austerity", "a moderate amount of it is probably part")
    # the compare box: Japan and Italy, 2011
    said("{有本币的高债务国与没有本币的高债务国：日本与意大利，2011 年}", 2011)
    said("\\cmprow{债务率}{GDP 的 190.6\\%", am("JPN", 2011, "debt"))
    said("{GDP 的 119.3\\%", am("ITA", 2011, "debt"))
    said("\\cmprow{十年期国债收益率}{11 月底 1.08\\%", 11, jgb10("2011-11-30"))
    said("{11 月的月度数据 7.06\\%", 11, yld("it", "2011-11"))
    # the figure's caption
    said("(a) 2007 年的经常账户差额（占 GDP 的百分比）拆成政府的净借出", 2007)
    said("(b) 失业率（\\%），希腊（蓝色实线）与西班牙（琥珀色虚线），2000—2025 年", 2000, 2025)


def repair(F, Y, Q):
    has("sh_efsfcreated", "made permanent with the European Stability Mechanism")
    said("要让 17 国的议会批准一项修改，难上加难", F["sh_17parl"][0])
    has("sh_17parl", "immensely so")
    said("到 2012 年 3 月，这个基金已经与国际货币基金组织一起", F["sh_efsfgiven"][0], 3)
    has("sh_efsfgiven", "As of March 2012", "Greece, Ireland, and Portugal")
    c = F["b14_compact"]
    said("2012 年 3 月 2 日，各国签了关于经济与货币联盟的稳定、协调与治理的条约", c[1], 3, c[0])
    has("b14_compact", "(Fiscal Compact)")
    f = F["g2_21feb"]
    said("2012 年 2 月 21 日，欧元集团认可了希腊与私人债权人达成的共识，名义减记 53.5\\%", f[1], 2, f[0], F["g2_haircut"][0])
    has("g2_successor", "necessary condition for a successor programme")
    g = F["g2_130"]
    said("新方案到 2014 年提供最多 1,300 亿欧元的官方资金", g[1], 10 * g[0])
    x = F["g2_206"]
    said("2 月 24 日，希腊对面值约 2,060 亿欧元的债券提出交换要约", 2, x[0], 10 * x[2])
    said("旧债换成面值为旧债 31.5\\% 的新希腊国债，加上面值 15\\%、两年内到期的欧洲金融稳定基金票据", F["g2_315"][0],
         F["g2_15"][1])
    assert F["g2_15"][0] == 2
    has("g2_gdp", "GDP-linked securities")
    said("新国债的期限是 30 年", F["g2_30y"][0])
    said("为交换出资最多 300 亿欧元", 10 * F["g2_30bn"][0])
    told("ch51_latamdebt", "贷款合同里的分享条款让每家银行都能拖住别人")
    say("\\chref{ch:latamdebt}讲过，布雷迪计划时，贷款合同里的分享条款让每家银行都能拖住别人。")
    has("g2_cac", "retroactively inserted collective action clauses")
    sd = F["g2_sd"]
    said("2 月 27 日，标准普尔因此把希腊的长期主权评级从 CC 降为选择性违约", 2, sd[0])
    has("g2_sd", "from CC to SD (selective default)")
    a = F["g2_177"]
    said("希腊法律管辖的 1,770 亿欧元债券里，持有 1,520 亿、占 85.8\\% 的人同意交换", 10 * a[0], 10 * a[1], a[2])
    assert abs(100 * a[1] / a[0] - a[2]) < 0.1                                     # the amounts are rounded
    said("另有 5.3\\% 参加表决并反对", F["g2_opposed"][0])
    bd = F["g2_bind"]
    said("3 月 9 日，希腊批准了债权人的决定，约束全部持有人", 3, bd[0])
    has("g2_foreign", "existing collective action clauses")
    fo, ex = F["g2_foreign69"], F["g2_extend"]
    said("到这时同意的约 200 亿欧元，占 69\\%；对这些债券，邀约延长到 3 月 23 日", 10 * fo[0], fo[1], 3, ex[0])
    t = F["g2_197"]
    said("合起来约 1,970 亿欧元，占合格债券的 95.7\\%", 10 * t[0], t[1])
    assert t[0] > a[1] + fo[0]                     # the total counts the foreign-law bonds tendered after the extension
    fp = F["fp_date"]
    said("2015 年 6 月 22 日，欧盟委员会发表了五位主席的报告《完成欧洲的经济与货币联盟》", fp[1], 6, fp[0])
    has("fp_title", "The Five Presidents' Report"), has("fv_title", "Completing Europe's Economic and Monetary Union")
    has("fv_prepared", "prepared by the President of the European Commission, in close cooperation")
    has("fv_house", "like a house that was built over decades but only partially finished")
    said("欧元区有 1,800 万人失业", 100 * F["fv_18m"][0])
    assert F["fv_four"][0] == 4
    has("fv_banking", "completing the Banking Union"), has("fv_fiscal", "both fiscal sustainability and fiscal stabilisation")
    has("fv_mirror", "mirror image of a single money"), has("fv_edis", "European Deposit Insurance Scheme")
    say("\\chref{ch:mundell}讲过最优货币区的标准。")
    told("ch37_mundell", "最优货币区的几条标准")
    has("fv_notforeseen", "labour mobility is relatively limited"), has("fv_mature", "all mature Monetary Unions")
    has("fv_transfers", "transfers in one direction only"), has("fv_sgp", "remains the anchor")
    s1 = F["fv_stage1"]
    said("他们定的第一阶段从 2015 年 7 月 1 日到 2017 年 6 月 30 日", s1[2], 7, s1[1], s1[4], 6, s1[3])
    said("最后阶段最迟在 2025 年完成", F["fv_final"][0])
    said("Shambaugh 2012 年的看法不同", Y["sh_financialunion"])
    has("sh_financialunion", "may not need a fiscal union"), has("sh_notfiscal", "do not appear to be at root fiscal")
    has("sh_avenue", "the one avenue"), has("sh_requires", "requires a financial union")
    has("sh_deposit", "deposit insurance mechanism"), has("gd_notviable", "simply not viable")
    has("rs_safeasset", "Europe-wide safe asset"), has("rs_nojoint", "joint and several liability")
    has("gd_safeasset", "Shambaugh agreed with Reis")
    said("讨论纪要里，费尔德斯坦（Martin Feldstein，1939—2019）说到各国领导人看来已经选定的财政契约", F["loc_feldstein_d"][0],
         F["loc_feldstein_e"][0])
    said("它与 1990 年代的《稳定与增长公约》不幸相似，结果大概也一样", F["gd_feldstein"][0])
    has("gd_feldstein", "unfortunate resemblance"), has("gd_bailyresp", "responding to Feldstein")
    has("gd_baily", "insulate itself from any defaults in the periphery")


def debate(F, Y, Q):
    pc = F["pc_date"]
    said("德拉吉在 9 月 6 日的记者会上说，投资者担心欧元会逆转，这种担心没有根据", 9, pc[0])
    has("pc_unfounded", "unfounded fears"), has("b14_spreads", "According to the European Central Bank",
                                                 "according to the Bundesbank")
    d = F["b14_date"]
    said("它在 2014 年 2 月 7 日公布的裁定里说，有重要的理由认为", d[3], 2, d[2])
    has("b14_reasons", "important reasons to assume"), has("b14_neutralise", "neutralise spreads")
    has("b14_unlimited", "up to an unlimited amount")
    v = F["b14_votes"]
    said("法院以 6 票对 2 票，把问题提交欧盟法院预先裁决", *v)
    has("b14_referred", "referred several questions")
    has("cj_note", "A reference for a preliminary ruling", "the interpretation of European Union law",
        "the validity of a European Union act")
    say("预先裁决，指成员国法院就欧盟法的解释或欧盟机构的行为是否有效请欧盟法院作答")
    has("b14_restrictive", "interpreted restrictively", "conformity with primary law could be achieved")   # EU primary law
    c = F["cj_date"]
    said("2015 年 6 月 16 日，欧盟法院裁定，计划与欧盟法相容", c[1], 6, c[0])
    has("cj_head", "is compatible with EU law"), has("cj_monetary", "falls within monetary policy")
    has("cj_indirect", "indirect effects"), has("cj_indirectly", "only indirectly, from market operators")
    has("cj_secondary", "effect equivalent"), has("cj_period", "a minimum period", "the ESCB intends")
    has("cj_safeguards", "will not, in practice, have an effect equivalent")
    say("欧洲中央银行体系由欧洲央行与欧盟各国的中央银行组成（本书的解读）")
    say("欧洲央行在法院上解释，欧洲中央银行体系打算在国债发行与买入之间留出一段最短的时间")
    say("法院认为，这类保障让计划实际上不会产生那样的效果")
    b = F["b16_date"]
    said("2016 年 6 月 21 日，德国联邦宪法法院驳回了针对计划的宪法诉愿", b[3], 6, b[2])
    has("b16_head", "unsuccessful"), has("b16_objections", "serious objections")
    has("b16_accepts", "without questioning"), has("b16_monetary", "to the largest extent monetary")
    has("sh_signaled", "likely signaled"), has("sh_dooms", "dooms to failure")
    said("讨论纪要里，布兰查德（Olivier Blanchard，1948 年生）说，往后看五到十年，三个问题里两个原则上都较容易解决",
         F["loc_blanchard"][0])
    assert F["gd_solvable"] == [2, 3]
    has("gd_solvable", "over the longer run of five to ten years")
    has("gd_blanchard", "more worrisome"), has("gd_trend", "trend and cyclical components")
    has("rs_adds", "adds a competitiveness crisis"), has("rs_doubts", "raise some doubts")
    has("rs_consequence", "a consequence, not a cause"), has("rs_reflection", "the direction of capital flows")
    has("rs_nontradables", "construction in Ireland and Spain")
    said("2008 年以前外围国家经常账户逆差的扩大", F["rs_reflection"][0])
    u = F["rs_ulc"]
    assert 2008 - 1999 == u[0]
    has("rs_ulc", "fell by almost 3 percent in Germany")
    said("Reis 说，竞争力论通常的依据是，1999—2008 年这 9 年里，德国的单位劳动成本下降近 3\\%，西班牙上升近 34\\%", 1999, 2008, *u)
    said("可往前再看 10 年，危机国家的实际单位劳动成本一直涨得更快", F["rs_10"][0])
    has("rs_allalong", "there all along")
    said("为什么到 2008 年以后才引发深重的危机", F["rs_why"][1])
    has("rs_why", "at least two decades old"), has("gd_friedman", "long before the launch of the euro")
    has("rs_endemic", "an endemic and worrisome feature", "less obvious", "or even played a significant role")
    say("他承认，地区之间的竞争力差距是欧盟一个长久而令人担忧的特点",
        "没那么清楚的，是这些差距有没有引发这次危机，甚至有没有起重要的作用")
    has("sh_expost", "less competitive ex post"), has("gd_growth", "agreeing with Blanchard")


def sources_box(F, Y, Q):
    d = F["dr_date"]
    said("演讲页面的文字层把地点与日期连在一起，写作 London26 July 2012，本书读作伦敦、7 月 26 日（本书的核对）", d[0], d[1], 7,
         d[0])
    has("dr_date", "London26 July 2012")
    has("pt_efsf", "European Financial Stability Facility"), has("sh_efsfcreated", "European Financial Stabilization Fund")
    said("盎格鲁爱尔兰银行的救助，Shambaugh 说约 250 亿欧元，欧盟委员会职员的表是 293 亿欧元", 10 * F["sh_anglo"][0],
         10 * F["ie_anglo"][0])
    said("中央政府在二级市场上剩余期限约 10 年的债券的税前收益率", F["mt_maturity"][0])
    has("mt_maturity", "gross of tax", "secondary market")
    said("本书的快照 2013 年以前只保留每月最后一个营业日", 2013)
    said("希腊 2015 年 7 月没有数据，欧盟统计局说是因为市场关闭", F["mt_greece"][0], 7)
    has("mt_greece", "owing to market closure")
    said("Lane 2012 年在《经济展望杂志》上的文章，列在他 2013 年论文的参考文献里", F["la_jep"][0], Y["la_title"])
    has("la_jep", "Journal of Economic Perspectives")
    said("五位主席给最后阶段定的期限 2025 年已经过去", F["fv_final"][0])
    said("他的看法按 2013 年的论文引用", Y["la_title"])


def legacy(F, Y, Q):
    said("2026 年 11 月，希腊十年期国债的收益率是 4.19\\%，低于意大利的 4.50\\%", 2026, 11, yld("el", "2026-11"),
         yld("it", "2026-11"))
    assert yld("el", "2026-11") < yld("it", "2026-11")
    said("西班牙是 3.89\\%，德国是 3.29\\%", yld("es", "2026-11"), yld("de", "2026-11"))
    said("希腊 2012 年 2 月曾高达 29.24\\%", 2012, 2, measures()["peak_el"][1])
    said("按 AMECO，2025 年希腊的债务率是 145.4\\%，意大利是 136.7\\%", 2025, am("GRC", 2025, "debt"), am("ITA", 2025, "debt"))
    said("西班牙 2007 年是 35.7\\%，2025 年是 100.5\\%", 2007, am("ESP", 2007, "debt"), 2025, am("ESP", 2025, "debt"))
    said("爱尔兰降到了 34.8\\%", am("IRL", 2025, "debt"))
    assert am("IRL", 2025, "debt") < am("IRL", 2011, "debt")
    said("\\chref{ch:euro}讲过 Obstfeld 1998 年看到的两处缺口：没有最后贷款人，没有财政联邦制",
         *told("ch60_euro", "Obstfeld 1998 年担心的两处缺口，没有最后贷款人与没有财政联邦制"))
    told("ch51_latamdebt", "以新债券换旧贷款，由银行顾问委员会谈判")
    said("希腊 2012 年的交换是债券的重组", Y["g2_206"])


def takeaways(F, Y, Q):
    said("2007 年西班牙的逆差全在私人部门，希腊的一半上下在政府", 2007)
    said("希腊 2012 年的债券交换名义减记 53.5\\%", Y["g2_206"], F["g2_haircut"][0])


def selfcheck(F, Y, Q):
    ca, gov = am("IRL", 2007, "ca"), am("IRL", 2007, "gov")
    said("爱尔兰 2007 年的经常账户是$-6.51\\%$，政府$+0.27\\%$", 2007, ca, gov)
    said("\\item $-6.51-0.27=-6.78$，私人部门净借入 GDP 的约 6.8\\%（本书的计算）", ca, gov,
         round(ca, 2) - round(gov, 2), ca - gov)
    said("Reis 与 Shambaugh 对 2008 年以前经常账户逆差的解释有什么分别", F["rs_reflection"][0])


def ending(F, Y, Q):
    said("到 2014 年 12 月，西班牙与意大利十年期国债的收益率已降到 2\\% 以下", 2014, 12, 2)
    assert yld("es", "2014-12") < 2 and yld("it", "2014-12") < 2
    has("cj_notactivated", "has still not been activated")
    said("德国的收益率也从 2007 年 1 月的 4.02\\% 降到了 0.59\\%", 2007, 1, yld("de", "2007-01"), yld("de", "2014-12"))


def headings(F, Y, Q):
    for s in ("当时的世界", "五个国家", "厄运循环", "欧洲央行", "没有汇率的调整", "修补制度", "争论", "今天还剩什么"):
        say(f"\\section{{{s}}}")
    for s in ("利差反映的是什么", "危机的根源是竞争力吗"):
        say(f"\\subsubsection{{{s}}}")


# ---------------------------------------------------------------------------------------------------
# 6. The figures (figsrc/fig_ch69.py imports these)
def yields_panel() -> dict:
    """fig:euro_yields (a): Greece and Germany, January 2007 to November 2026 (NaN where Eurostat has none)."""
    y = yields()
    return {"months": list(y.index), "greece": y["el"].to_numpy(), "germany": y["de"].to_numpy()}


def spreads_panel() -> dict:
    """fig:euro_yields (b): Spain's and Italy's spreads over Germany, points, January 2010 to December 2014; the
    months of the speech (July 2012) and of the programme's details (September 2012)."""
    y = yields().loc["2010-01":"2014-12"]
    return {"months": list(y.index), "spain": (y["es"] - y["de"]).to_numpy(), "italy": (y["it"] - y["de"]).to_numpy(),
            "marks": ("2012-07", "2012-09")}


BAR_ORDER = ("GRC", "PRT", "ESP", "IRL", "ITA", "DEU")


def balances_panel() -> dict:
    """fig:euro_balances (a): the current account of 2007 split into government net lending and the rest (per cent of
    GDP)."""
    return {"countries": list(BAR_ORDER), "gov": np.array([am(c, 2007, "gov") for c in BAR_ORDER]),
            "rest": np.array([measures()["private"][c] for c in BAR_ORDER]),
            "ca": np.array([am(c, 2007, "ca") for c in BAR_ORDER])}


def unemployment_panel() -> dict:
    """fig:euro_balances (b): the unemployment rates of Greece and Spain, 2000-2025."""
    ys = list(range(2000, 2026))
    return {"years": ys, "greece": np.array([am("GRC", y, "unemployment") for y in ys]),
            "spain": np.array([am("ESP", y, "unemployment") for y in ys])}


def figures_data() -> None:
    a = yields_panel()
    k = a["months"].index("2012-02")
    assert np.nanargmax(a["greece"]) == k and np.isnan(a["greece"][a["months"].index("2015-07")])
    b = spreads_panel()
    i7, i9 = b["months"].index("2012-07"), b["months"].index("2012-09")
    assert np.argmax(b["spain"]) == i7 and b["spain"][i9] < b["spain"][i7] and b["italy"][i9] < b["italy"][i7]
    assert b["spain"][-1] < 1.5 and b["italy"][-1] < 1.5                              # 到 2014 年底都在 1.5 点以下
    c = balances_panel()
    assert np.allclose(c["gov"] + c["rest"], c["ca"]) and c["rest"][list(BAR_ORDER).index("ESP")] < -11
    u = unemployment_panel()
    assert u["years"][int(np.argmax(u["greece"]))] == 2013 and u["years"][int(np.argmax(u["spain"]))] == 2013
    print("ok the data of the figures")


# ---------------------------------------------------------------------------------------------------
# 7. The book
# the life dates other chapters give (checked there against their records): words, chapter
OTHER_LIVES = [("Martin Feldstein，1939—2019", "ch50_budget"), ("Olivier Blanchard，1948 年生", "ch57_labor")]
# what other chapters tell: (words of this chapter, chapter where it is told, words there)
EVENTS = [(GUIDE, "ch68_multipliers", "没有自己货币的国家怎样应对危机？"),
          ("\\chref{ch:euro}讲过，加入欧元的国家连本国的货币也放弃了", "ch60_euro", "连本国的货币也放弃"),
          ("货币政策由一家中央银行统一决定", "ch60_euro", "\\cmprow{货币政策}{一家中央银行统一决定"),
          ("条约禁止央行向成员国政府透支或提供任何其他信贷", "ch60_euro", "向共同体机构与成员国政府透支或提供任何其他信贷"),
          ("另有一条不救助条款：共同体与成员国都不为另一个成员国政府的债务负责", "ch60_euro",
           "是不救助条款，共同体与成员国都不为另一个成员国政府的债务负责"),
          ("Obstfeld 与 Rogoff 说，2004 年起德国的顺差大增，抵消它的是意大利、希腊，尤其是西班牙等成员国扩大的逆差", "ch62_moderation",
           "他们说，2004 年起德国的顺差大增，抵消它的是意大利、希腊，尤其是西班牙等成员国扩大的逆差"),
          ("逆差是谁借的？\\chref{ch:external}的部门余额可以把它拆开", "ch05_external", "\\label{eq:external-sectors}"),
          ("条约给政府赤字定的参考值是 GDP 的 3\\%", "ch60_euro", "政府赤字的参考值是 GDP 的 3\\%"),
          ("达成了三年的方案，官方融资合计 1,100 亿欧元", "ch68_multipliers", "官方融资合计 1,100 亿欧元"),
          ("到 2013 年，希腊的实际 GDP 比 2009 年少了约 24\\%", "ch68_multipliers", "希腊的实际 GDP 2013 年比 2009 年少了约 24\\%"),
          ("\\chref{ch:budget}的债务动态", "ch50_budget", "\\label{eq:budget-dynamics}"),
          ("Obstfeld 1998 年说，条约没有给欧洲央行最后贷款人的法定职责，也没有禁止它担当这个角色", "ch60_euro",
           "条约也没有禁止它担当这个角色"),
          ("抵消储备的进出，国内的货币不受影响", "ch27_interwar", "抵消储备的进出，国内的货币与物价不受影响"),
          ("紧缩加重了收缩吗？\\chref{ch:multipliers}讲过这场争论", "ch68_multipliers", "\\section{争论}"),
          ("贷款合同里的分享条款让每家银行都能拖住别人", "ch51_latamdebt", "贷款合同里的分享条款让每家银行都能拖住别人"),
          ("\\chref{ch:mundell}讲过最优货币区的标准", "ch37_mundell", "最优货币区的几条标准"),
          ("两处缺口：没有最后贷款人，没有财政联邦制", "ch60_euro", "两处缺口，没有最后贷款人与没有财政联邦制"),
          ("\\chref{ch:latamdebt}讲的是银行贷款的重组", "ch51_latamdebt", "以新债券换旧贷款"),
          (NEXT, "ch70_stagnation", "\\guidequestion{" + NEXT + "}")]
# the chapters this chapter names, with their files
LATER = {"ch:euro": "ch60_euro", "ch:multipliers": "ch68_multipliers", "ch:moderation": "ch62_moderation",
         "ch:external": "ch05_external", "ch:budget": "ch50_budget", "ch:interwar": "ch27_interwar",
         "ch:latamdebt": "ch51_latamdebt", "ch:mundell": "ch37_mundell"}
# the chapters that point here
POINTERS = ("ch01_intro", "ch05_external", "ch13_silver", "ch50_budget", "ch51_latamdebt", "ch60_euro",
            "ch62_moderation", "ch68_multipliers", "parts")
# the persons of this chapter with their dates: their first mention (as a person) gives them
PERSONS = (("德拉吉", "德拉吉（Mario Draghi，1947 年生）"), ("费尔德斯坦", "费尔德斯坦（Martin Feldstein，1939—2019）"),
           ("布兰查德", "布兰查德（Olivier Blanchard，1948 年生）"))


def book(F, Q):
    """Life dates and what other chapters tell."""
    t = tex_text()
    for words, ch in OTHER_LIVES:
        assert words in t and words in chapter(ch), (words, ch)
    has("loc_blanchard", "Blanchard, Olivier (1948-)"), has("loc_feldstein", "Feldstein, Martin S.")
    has("loc_feldstein_d", "1939-11-25"), has("loc_feldstein_e", "2019-06-11")
    has("loc_draghi_b", "(b. 1947)")
    for here, ch, there_ in EVENTS:
        assert here in t, here
        assert there_ in chapter(ch), (ch, there_)
    assert chapter("ch68_multipliers").rstrip().endswith(GUIDE)
    named = set(re.findall(r"\\chref\{(ch:[^}]+)\}", t)) | set(re.findall(r"\\nameref\{(ch:[^}]+)\}", t))
    assert named == set(LATER), sorted(named ^ set(LATER))
    for label, ch in LATER.items():
        assert f"\\label{{{label}}}" in (ROOT / "zh" / f"{ch}.tex").read_text(encoding="utf-8"), (label, ch)
    for ch in POINTERS:
        assert re.search(r"\\(?:chref|ref|nameref)\{ch:eurocrisis\}", chapter(ch)), ch
    body = t[t.index("\\end{chapterguide}"):]
    for name, words in PERSONS:
        assert body.count(words) == 1, name
        first = re.search(name, body).start()
        assert first == body.index(words) + words.index(name), name          # the first mention gives the dates
    print(f"ok {len(OTHER_LIVES)} persons of other chapters, {len(EVENTS)} statements of other chapters, "
          f"{len(LATER)} other chapters named, {len(POINTERS)} chapters point here, {len(PERSONS)} persons first named "
          f"with their dates")


# the bibliography item of each document of the snapshot
ITEM_OF = {"loc_draghi69": "loc69", "draghi12_69": "draghi2012", "smp10_69": "ecb2010smp", "ecb110807_69": "ecb2011",
           "omt12_69": "ecb2012omt", "pc120906_69": "ecb2012pc", "sham12_69": "shambaugh2012", "ecp497_69": "lane2013",
           "esgr10_69": "com2010", "ec76_69": "ec2011ie", "ec79_69": "ec2011pt", "ec94_69": "ec2012gr",
           "ec118_69": "ec2012es", "cjeu15_69": "cjeu2015", "bverfg14_69": "bverfg2014", "bverfg16_69": "bverfg2016",
           "five15_69": "five2015", "fivepage_69": "five2015", "esms_69": "eurostat69"}
DATA_ITEMS = {"esyields_69": "eurostat69", "ameco_50": "ameco50"}
OWN = set(ITEM_OF.values())
# the works of other chapters' blocks this chapter cites
OTHERS = {"ameco50", "mof2026", "loc50", "loc57"}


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
    lead = f"不印页码的封面 PDF 第 {front} 页，" if front else ""
    return (f"{lead}第 {pages(src, r'p\. (\d+) \(PDF p\. \d+\)')} 页（PDF 第 {pages(src, r'p. \d+ \(PDF p. (\d+)\)')} 页；"
            f"{tail}）")


@lru_cache(maxsize=None)
def block() -> tuple[str, dict[str, str], dict[str, str]]:
    """The bibliography block of Chapter 69, its items and all items of the bibliography."""
    bib = (ROOT / "references_zh.tex").read_text(encoding="utf-8")
    start = bib.index("% ---- 第 69 章")
    following = re.search(r"^% ---- 第 \d+ 章", bib[start + 1:], re.MULTILINE)
    end = start + 1 + following.start() if following else bib.index("\\end{thebibliography}")
    text = bib[start:end]
    assert bib.index("% ---- 第 68 章") < start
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
    for words in ("No figure, chart or table of any source is reproduced",
                  "'Reproduction is permitted provided that the source is acknowledged'",
                  "'Reproduction is authorised provided the source is acknowledged'", "(row am_license of budget_facts)",
                  "(row estat_reuse of labor_facts)", "No row quotes an e-mail address, a telephone number",
                  "(rows loc_draghi, loc_draghi_b) is bibliographic metadata"):
        assert words in lic, words
    assert "@" not in str(m)
    has("am_license", "Creative Commons Attribution 4.0 International (CC BY 4.0)")
    has("estat_reuse", "is authorised provided the source is acknowledged")
    text, items, allitems = block()
    assert FETCH in unescape(text)
    for n in ("eurocrisis\\_facts", "eurocrisis\\_yields", "eurocrisis\\_ameco", "mof\\_jgb\\_curves",
              *(k.replace("_", "\\_") for k in REUSED)):
        assert n in text, n
    assert f"共 {len(items)} 条" in text
    assert set(items) == OWN, sorted(set(items) ^ OWN)
    for key in OWN - {"loc69", "eurostat69"}:
        assert "正文里的中文是本书的翻译" in items[key], key
    # every document is named by its URL and SHA-256
    for key, s in m["sources"].items():
        body = allitems[ITEM_OF[key]]
        assert unescape(s["url"]) in unescape(body), key
        assert s["sha256"] in body, key
    for name in (YIELDS, AMECO):
        for doc, d in load_snapshot(name)[1]["documents"].items():
            body = allitems[DATA_ITEMS[doc]]
            assert unescape(d["url"]) in unescape(body) and d["sha256"] in body, doc
    # the pages of each work, as the snapshot's rows have them
    for src in (*OFFSETS, *UNNUMBERED):
        want = page_list(src)
        assert want in allitems[ITEM_OF[src]], (src, want)
    # the other chapters' items say what this chapter uses
    for item in OTHERS:
        assert "第 69 章另用" in allitems[item], item
    cited = {k.strip() for c in re.findall(r"\\cite\{([^}]+)\}", tex_text()) for k in c.split(",")}
    assert cited <= set(allitems), sorted(cited - set(allitems))
    own = set(items)
    others = cited - own
    assert others == OTHERS, sorted(others ^ OTHERS)
    assert own <= cited, sorted(own - cited)
    print(f"ok {len(cited)} works cited, {len(items)} in the bibliography block of Chapter 69")


MARKERS = {"本书的解读": 39, "本书的计算": 18, "本书的推导": 0, "本书的概括": 6, "本书的设定": 2, "本书的核对": 1}
KEY_TERMS = (("骤停", "sudden stop"), ("厄运循环", "diabolical loop"), ("证券市场计划", "Securities Markets Programme"),
             ("长期再融资操作", "long-term refinancing operation"), ("直接货币交易", "Outright Monetary Transactions"),
             ("内部贬值", "internal devaluation"), ("私人部门参与", "private sector involvement，PSI"),
             ("集体行动条款", "collective action clauses"), ("银行业联盟", "banking union"), ("财政联盟", "fiscal union"))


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
                "图注说", "回应说", "评论说明", "表里说", "判决说", "裁决说", "记者会说"):
        assert bad not in t, bad
    # the book does not invent a reply for either side of a debate
    for bad in ("的一方可以说", "一方可以回应", "可以这样回应"):
        assert bad not in t, bad
    frame = re.compile(r"按[^，。；“”]{0,40}?的(?:说法|转述|解释|估计|叙述|描述|判断|概括|统计|数|记录|计算|整理|表|指数|数据库|定义|分类|综述|数据|区分|说明|模型|汇率|大事记|写法|日平均|月平均|口径|资产负债表|年表|模拟|设定|参数|预计|月度数据)")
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
    assert t.count("\\begin{example}") == 3 and t.count("\\fig{") == 2 and t.count("\\begin{table}") == 0
    for label in ("fig:euro_yields", "fig:euro_balances"):
        assert f"\\figref{{{label}}}" in t, label
    for label in ("ex:eurocrisis-sectors", "ex:eurocrisis-debt", "ex:eurocrisis-psi"):
        assert f"\\label{{{label}}}" in t, label
    # the case box is outside the US and the UK
    case = t[t.index("\\begin{case}"):t.index("\\end{case}")]
    assert "爱尔兰" in case[:40]
    # the symbols of Appendix B: no star; no e^{...}
    assert not re.findall(r"\^\{?\*", t) and "e^{" not in t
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
    check_readings(_own())
    check_text(df)
    check_data()
    example_sectors(F)
    example_debt(F)
    example_psi(F)
    for part in (guide, opening, world, five, loop, ecb, adjust, repair, debate, sources_box, legacy, takeaways,
                 selfcheck, ending, headings):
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
