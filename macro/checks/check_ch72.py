"""Chapter 72 (中国：信贷、资本管制与有管理的汇率): every number and every quotation in zh/ch72_chinacredit.tex.

    python3 checks/check_ch72.py

Inputs:
  chinacredit_facts   quotations of the chapter's sources with their page: the transcript of the People's Bank of
                      China's briefing of 13 August 2015 (SAFE Shanghai's page); the PBoC's announcement 2005 No. 16
                      and its central parity of 11 August 2015; chinamoney's commentary of 7 January 2016; the PBoC's
                      Monetary Policy Report for 2015 Q3; Xinhua's report of the State Council meeting of 5 November
                      2008; Bai, Hsieh and Song (BPEA Fall 2016) and Chen, Chen, Hsieh and Song (BPEA Spring 2019) with
                      their comments and general discussions; Fernald, Hsu and Spiegel (FRBSF WP 2019-19); the National
                      Bureau of Statistics' notes and releases on PPI and CPI; the Ministry of Finance's fiscal reports
                      for 2021 and 2025 and the press conference of 8 November 2024; three Library of Congress
                      authority records. data/fetch/verify_web_quotes.py checks the quotations;
                      data/fetch/chinacredit72.py fetches the documents and checks each quotation of a PDF on its page
  bis_china_credit    BIS total credit statistics (WS_TC), China, per cent of GDP, quarterly
  bis_china_spp       BIS selected residential property prices (WS_SPP), China, real and nominal, 2010 = 100
  bis_cny_daily       BIS bilateral exchange rate (WS_XRU), renminbi per US dollar, daily, August 2015
  bis_fx              (Chapter 5) renminbi per US dollar, monthly; China's nominal and real effective exchange rates
  wb_external_annual  (Chapter 5) China's reserves and consumer price index (World Bank, WDI)
  zh/...              the statements of other chapters that this chapter repeats (EVENTS, told()); the chapters that
                      point here (POINTERS)

This script

1. reads the numbers of every row of chinacredit_facts from its quotation by the rules of READINGS (or every figure,
   ALL) and compares them with the value column;
2. finds every “…” of the text among the renderings of TRANSLATIONS;
3. checks each number of the text with said(): the phrase is in the text and each number is the value of a row, a
   number another chapter prints, a value of the BIS or World Bank data or a result of the book's examples; every
   Arabic number of the text must lie in a phrase said() read (coverage()); every chain a = b of plain arithmetic in
   the text's math holds (arithmetic());
4. checks the two examples (the arithmetic of the central parity and its band; Lan Fo'an's accounts of the debt
   swap), the data of the figures (figsrc/fig_ch72.py imports them from here), the life dates, what other chapters
   tell, the licences and the bibliography block;
5. lists the rows no "% 据:" anchor of the text names (common.anchors).

Set CH72_TEX to a scratch copy of the chapter to run the checks on it (mutation tests).
"""
from __future__ import annotations
import datetime as dt
import os
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

import pandas as pd

from common import ROOT, anchors, load_snapshot, quoted

TEX = Path(os.environ.get("CH72_TEX", ROOT / "zh" / "ch72_chinacredit.tex"))   # a scratch copy for mutation tests
GUIDE = "一个经济怎样同时管住汇率、资本流动和利率？"                              # Chapter 71's last words
NEXT = "经济被人为按下暂停键时，宏观政策该做什么？"                              # Chapter 73's guide question
FETCH = "data/fetch/chinacredit72.py"
FETCH_BIS = "data/fetch/bis_china_credit.py"
SNAP = "chinacredit_facts"


# ---------------------------------------------------------------------------------------------------
# Loaders
@lru_cache(maxsize=None)
def _rows() -> pd.DataFrame:
    df, m = load_snapshot(SNAP, dtype=str, keep_default_na=False)
    assert 72 in m["used_in"] and m["fetch"] == FETCH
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
# The data: the BIS and the World Bank
BIS_TERMS = "The use of the statistics is unrestricted, provided that"


def _bis(name: str, index: str) -> pd.DataFrame:
    df, m = load_snapshot(name)
    assert 72 in m["used_in"] and m["fetch"] == FETCH_BIS, name
    assert BIS_TERMS in m["license"] and m["retrieved"] == "2026-12-17", name
    assert "@" not in str(m), name
    return df.set_index(index)


@lru_cache(maxsize=None)
def credit() -> pd.DataFrame:
    """Credit to the non-financial sector and its parts, per cent of GDP, by quarter ('2008-Q4')."""
    d = _bis("bis_china_credit", "quarter")
    m = load_snapshot("bis_china_credit")[1]
    for key in ("Q.CN.C.A.M.770.A", "Q.CN.P.A.M.770.A", "Q.CN.H.A.M.770.A", "Q.CN.N.A.M.770.A", "Q.CN.G.A.N.770.A"):
        assert key in m["series"], key
    assert list(d.columns) == ["total_pct", "private_pct", "household_pct", "corporate_pct", "government_pct"]
    assert d.index[0] == "1985-Q4" and d.index[-1] == "2026-Q2" and d.index.is_unique
    return d


@lru_cache(maxsize=None)
def spp() -> pd.DataFrame:
    """China's selected residential property prices, real and nominal, 2010 = 100, by quarter."""
    d = _bis("bis_china_spp", "quarter")
    m = load_snapshot("bis_china_spp")[1]
    assert "Q.CN.R.628" in m["series"] and "Q.CN.N.628" in m["series"] and "2010 = 100" in m["series"]
    assert list(d.columns) == ["real_idx", "nominal_idx"] and d.index[0] == "2005-Q2" and d.index[-1] == "2026-Q2"
    # the 2010 average is 100 (the base)
    q10 = [f"2010-Q{k}" for k in range(1, 5)]
    assert abs(d.loc[q10, "real_idx"].mean() - 100) < 0.05 and abs(d.loc[q10, "nominal_idx"].mean() - 100) < 0.05
    return d


@lru_cache(maxsize=None)
def daily() -> pd.Series:
    """Renminbi per US dollar, daily averages, the trading days of August 2015."""
    d = _bis("bis_cny_daily", "day")
    assert "D.CN.CNY.A" in load_snapshot("bis_cny_daily")[1]["series"]
    s = d["cny_usd"]
    assert s.index[0] == "2015-08-03" and s.index[-1] == "2015-08-31" and len(s) == 21
    return s


@lru_cache(maxsize=None)
def fx() -> pd.DataFrame:
    """Chapter 5's snapshot: renminbi per US dollar (monthly average), China's NEER and REER (2020 = 100)."""
    df, m = load_snapshot("bis_fx")
    assert 72 in m["used_in"] and m["fetch"] == "data/fetch/bis_fx.py" and BIS_TERMS in m["license"]
    assert "M.CN.CNY.A (cny_usd_avg)" in m["series"] and "M.N.B.CN (cn_neer)" in m["series"]
    assert "M.R.B.CN (cn_reer)" in m["series"] and "rise when the currency appreciates" in m["notes"]
    d = df.set_index("month")
    assert d.index[-1] == "2026-09"
    return d


@lru_cache(maxsize=None)
def wdi() -> pd.DataFrame:
    """Chapter 5's snapshot: China's reserves (current US$, with gold) and CPI (2010 = 100), by year."""
    df, m = load_snapshot("wb_external_annual")
    assert 72 in m["used_in"] and m["fetch"] == "data/fetch/wb_external.py" and "CC BY-4.0" in m["license"]
    assert "FI.RES.TOTL.CD (reserves: total reserves including gold" in m["series"]
    assert "FP.CPI.TOTL (cpi" in m["series"], m["series"]
    return df[df["country"] == "CHN"].set_index("year")


def growth(a: float, b: float) -> float:
    """Per cent change from a to b."""
    return 100 * (b / a - 1)


def months_between(a: str, b: str) -> int:
    """The number of months from a to b inclusive ('2012-03', '2016-08')."""
    ya, ma = map(int, a.split("-"))
    yb, mb = map(int, b.split("-"))
    return 12 * (yb - ya) + mb - ma + 1


def check_data() -> None:
    c, p, s, f, w = credit(), spp(), daily(), fx(), wdi()
    # the first quarters of the series
    assert c["household_pct"].first_valid_index() == "2006-Q1" == c["corporate_pct"].first_valid_index()
    assert c["total_pct"].first_valid_index() == "1995-Q4" == c["government_pct"].first_valid_index()
    # the break of 2007-Q1: households up, firms down, the private total nearly unchanged
    jump = c.loc["2007-Q1"] - c.loc["2006-Q4"]
    said("2007 年第一季度，家庭的比率比上季高 7.4 个百分点，企业的低 5.3 个百分点，私人部门的合计只变了 1.6 个百分点",
         2007, jump["household_pct"], -jump["corporate_pct"], jump["private_pct"])
    assert jump["household_pct"] > 7 and jump["corporate_pct"] < -5 and abs(jump["private_pct"]) < 2
    assert max(abs(c["household_pct"].diff().loc["2007-Q2":])) < 3                   # no other jump of that size
    said("BIS 的家庭与非金融企业债务从 2006 年第一季度开始", 2006)
    said("正文与图都从 2007 年算起", 2007)
    # the peaks: firms 2016-Q1, households 2024-Q1; the government's ratio is highest in the last quarter
    assert c["corporate_pct"].idxmax() == "2016-Q1" and c["household_pct"].idxmax() == "2024-Q1"
    assert c["government_pct"].idxmax() == "2026-Q2"
    # house prices: real and nominal peak in 2021-Q3
    assert p["real_idx"].idxmax() == "2021-Q3" == p["nominal_idx"].idxmax()
    # the renminbi: strongest in January 2014 since the unification; weakest after August 2015 in October 2023
    after94 = f.loc["1994-01":, "cny_usd_avg"]
    assert after94.idxmin() == "2014-01" and f.loc["2015-08":, "cny_usd_avg"].idxmax() == "2023-10"
    # the effective rates begin in January 1994
    assert f["cn_neer"].first_valid_index() == "1994-01" == f["cn_reer"].first_valid_index()
    assert 2025 in w.index and 2024 in w.index
    print(f"ok the data: credit {c.index[0]}..{c.index[-1]}, house prices {p.index[0]}..{p.index[-1]}, "
          f"{len(s)} days of August 2015, months to {f.index[-1]}")


# ---------------------------------------------------------------------------------------------------
# 1. Readings of the quotations
FIGURES = re.compile(r"((?<![\w)%.,])[-−])?(\d[\d,]*(?:\.\d+)?|\.\d+)")


def figure(s: str) -> float:
    """'7,170', '.93', '-0.4', '−0.75' and full-width digits."""
    return float(unicodedata.normalize("NFKC", s).replace(",", "").replace("−", "-"))


HOW = {"num": figure, "sp": lambda w: figure(w.replace(" ", ""))}    # sp: a figure printed with a space inside
# id -> [(phrase, how)], in order. A phrase 'context|word' is searched from the end of the previous match and read from
# `word`. The rows that neither READINGS nor ALL names read nothing.
READINGS: dict[str, list[tuple[str, str]]] = {
    'br_m2': [('M|2', 'num'), ('|7', 'num'), ('为 |13.3', 'num')],          # “M2 7 月份”, printed without a space
    'cc_adjust5': [('about |5', 'num')],                                    # not the 2000 of “mid-2000s”
    'fh_li': [('in |2007', 'num')],
    'mof21_local': [('收入|1 11077', 'sp')],                                # the page prints “1 11077亿元”
}
# the rows that read every figure they print
ALL = ('br_date', 'br_posted', 'br_statement', 'br_gap3', 'br_bis14', 'br_aug10', 'br_2pct', 'br_10pct', 'br_neer',
       'br_828', 'br_neer05', 'br_reserves', 'br_3000plus', 'br_deposits', 'br_1996', 'pb05_no', 'pb05_regime',
       'pb05_811', 'par_0811', 'cm_author', 'cm_50bp', 'cm_33bp', 'mpr_box3', 'mpr_bis', 'mpr_reserve20',
       'mpr_surplus', 'mpr_res369', 'xh_meeting', 'xh_4tn', 'xh_q4', 'loc_yi', 'loc_wen', 'loc_li', 'bhs_4tn',
       'bhs_inv4', 'bhs_inv48', 'bhs_11pct', 'bhs_80pct', 'bhs_taxsharing', 'bhs_budgetlaw', 'bhs_7170',
       'bhs_doubled', 'bhs_diff2015', 'bhs_1200', 'bhs_45tn', 'bhs_2014law', 'bhs_doc40', 'ob_deficit10', 'ts_12pct',
       'gd_151', 'gd_hsieh_2015', 'cc_after2008', 'cc_accurate', 'cc_18', 'cc_7pp', 'dl_vat17', 'dl_1150', 'dl_965',
       'dl_exempt', 'dl_1088', 'dl_two', 'dl_062', 'dl_crisis', 'dl_33', 'dl_1213', 'dl_robust', 'gd2_hsieh_12',
       'fh_2013', 'fh_spurious', 'ppi_cover', 'ppi_firms', 'ppi_base', 'ppi_nov', 'ppi_nov_purchase', 'ppi_jannov',
       'cpi_cover', 'cpi_points', 'cpi_nov', 'ppi1609_turn', 'ppi16_year', 'ppi2603_turn', 'core25', 'ppi25_year',
       'mof21_land', 'mof25_fund', 'mof25_land', 'mof25_general', 'hd_meeting', 'hd_6tn', 'hd_hidden', 'hd_8000',
       'hd_4tn', 'hd_10tn', 'hd_shanty', 'hd_23', 'hd_85', 'hd_g20', 'mof21_fund', 'mof25_general2', 'hd_npc',
       'hd_from2024', 'dl_predict', 'gd2_shambaugh', 'bhs_three', 'bhs_until', 'br_foreign', 'hd_rain_oct', 'mof25_local', 'bhs_fell', 'bhs_fell2',
       'gd_hsieh_corrupt')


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


N_QUOTED = 115
# printed page = PDF page + offset; the cover of the report and the abstract of the working paper are unnumbered
OFFSETS = {"mpr15_72": -6, "bhs16_72": 128, "cchs19_72": 76, "fhs19_72": -2}
WEB = ("brief15_72", "pbc05_72", "pbcpar_72", "cm16_72", "xh08_72", "nbsppi_72", "nbscpi_72", "nbs1609_72",
       "nbs16_72", "nbs2603_72", "nbs25_72", "mof21_72", "mof25_72", "mof24_72")
RECORDS = {"loc_yigang72": "authority record", "loc_wen72": "authority record", "loc_li72": "authority record"}
SPECIAL = {"mpr15_72": "cover (PDF p. 1)", "fhs19_72": "abstract (PDF p. 2)"}


def check_readings(df: pd.DataFrame) -> None:
    src = meta()["sources"]
    n = 0
    for r in df.itertuples():
        assert r.quote, f"{r.id}: no quotation"
        assert "@" not in r.quote + r.note, f"{r.id}: an e-mail address"
        for bad in ("We thank", "wish to thank", "would like to thank", "grateful", "Tel.", "Fax", "Acknowledg",
                    "ACKNOWLEDG", "Contact", "email", "e-mail", "Email", "Department of", "University of",
                    "Correspondence", "Conflict of Interest", "CONFLICT", "电话", "邮箱", "地址", "版权所有"):
            assert bad not in r.quote, (r.id, bad)                       # no contact or acknowledgement line
        vals = [float(x) for x in r.value.split(";")] if r.value else []
        got = read_text(r.id, " ".join(r.quote.split()))
        n += bool(vals)
        assert [round(g, 6) for g in got] == [round(v, 6) for v in vals], f"{r.id}: read {got}, value column {vals}"
        assert bool(vals) == (r.id in ALL or r.id in READINGS), r.id
    quoted("rows with values, each read from its quotation", n, N_QUOTED)
    assert set(READINGS) <= set(df["id"]) and set(ALL) <= set(df["id"]) and not set(READINGS) & set(ALL)
    assert set(src) == set(df["file"]), sorted(set(src) ^ set(df["file"]))
    assert set(OFFSETS) | set(WEB) | set(RECORDS) == set(src)
    assert all(s.get("user_agent") == "curl/8.5.0" for s in src.values())
    assert src["mof24_72"].get("encoding") == "gb18030" and "GB2312" in version("mof24_72")
    assert all("encoding" not in s for k, s in src.items() if k != "mof24_72")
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
        assert r.file != "fhs19_72" or pdf >= 3, r.id
    # the versions
    assert "(PDF, 65 pages; printed page = PDF page - 6)" in version("mpr15_72")
    assert "(Brookings PDF, 53 pages; printed page = PDF page + 128)" in version("bhs16_72")
    assert "(Brookings PDF, 65 pages; printed page = PDF page + 76)" in version("cchs19_72")
    assert ("(PDF, 49 pages; the abstract on PDF page 2; printed page = PDF page - 2 from PDF page 3)"
            in version("fhs19_72"))
    for key, words in (("brief15_72", "发布日期 2015-08-26"), ("brief15_72", "2015 年 8 月 13 日上午的吹风会"),
                       ("pbc05_72", "〔2005〕第 16 号"), ("pbc05_72", "2005 年 7 月 21 日"),
                       ("pbcpar_72", "2015-08-11"), ("cm16_72", "2016-01-07"),
                       ("mpr15_72", "2015 年第三季度"), ("mpr15_72", "2015 年 11 月 6 日"),
                       ("xh08_72", "新华网 2008 年 11 月 9 日电"),
                       ("bhs16_72", "Brookings Papers on Economic Activity, Fall 2016, pp. 129-181"),
                       ("bhs16_72", "Maurice Obstfeld and Linda Tesar"),
                       ("cchs19_72", "Brookings Papers on Economic Activity, Spring 2019, pp. 77-141"),
                       ("cchs19_72", "David Dollar and Wei Xiong"),
                       ("fhs19_72", "Working Paper 2019-19, August 2019"),
                       ("nbsppi_72", "2026/12/09"), ("nbscpi_72", "2026/12/09"),
                       ("nbs1609_72", "2016 年 9 月份"), ("nbs16_72", "2016年"), ("nbs2603_72", "2026年3月份"),
                       ("nbs2603_72", "2026/04/10"), ("nbs25_72", "2025年CPI"), ("nbs25_72", "2026/01/19"),
                       ("mof21_72", "《2021年财政收支情况》"), ("mof25_72", "《2025年财政收支情况》"),
                       ("mof24_72", "（2024 年 11 月 8 日）"),
                       ("loc_yigang72", "Yi, Gang, 1958-"), ("loc_wen72", "Wen, Jiabao, 1942-"),
                       ("loc_li72", "Li, Keqiang, 1955-2023")):
        assert words in version(key), (key, words)
    print(f"ok {len(df)} rows; {len(READINGS)} read by rules, {len(ALL)} read whole")


# ---------------------------------------------------------------------------------------------------
# 2. The quotations of the text: each “…” is a rendering of words of rows
TRANSLATIONS: dict[str, tuple[str, ...]] = {
    "四万亿": ("xh_4tn",),
    "8·11": ("br_statement",),
    "综合协调的框架": ("br_framework",),
    "及时雨": ("hd_rain",),
    "零容忍": ("hd_zero",),
    "替代指标": ("fh_li",),
    "局部的": ("bhs_partial",),
    "藏汇于民": ("br_cang",),
}
# the words of the source each rendering renders, in the quotation
KEYWORDS: dict[str, list[str]] = {
    "xh_4tn": ["约需投资４万亿元"],
    "br_statement": ["8 月 11 号，人民银行发布了"],
    "br_framework": ["综合协调的框架"],
    "hd_rain": ["及时雨"],
    "hd_zero": ["“零容忍”"],
    "fh_li": ['"alternative indicators,"'],
    "bhs_partial": ["partial financial liberalization", "It was only partial because"],
    "br_cang": ["藏汇于民"],
}


def tex_text() -> str:
    return "\n".join(l for l in TEX.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("%"))


def text_quotations() -> list[str]:
    """The “…” of the text; the chapter's question (whose “…” is its own) is in the guide, ends the opening and opens
    the last section, and the last words are Chapter 73's question."""
    t = tex_text().rstrip()
    assert t.endswith(NEXT), "the last words are not Chapter 73's question"
    assert t.count(GUIDE) == 3 and "\\guidequestion{" + GUIDE in t and "（本书的解读）。" + GUIDE in t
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
    # at most two quotations a paragraph
    for para in re.split(r"\n\s*\n", tex_text()):
        assert len(re.findall(r"“[^”]*”", para.replace(GUIDE, ""))) <= 2, para[:80]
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


N_CHAINS = 12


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
def example_parity(F) -> None:
    """The central parity: the step of 21 July 2005, its band; the gap of 10 August 2015; the band of 11 August."""
    a = F["pb05_regime"]
    old, new = F["br_828"][3], F["pb05_811"][6]
    band05, band15 = 3 / 1000, F["br_2pct"][0] / 100
    has("pb05_band", "上下千分之三的幅度内浮动")
    said("（1）2005 年 7 月 21 日，美元对人民币从 8.28 元调到 8.11 元，人民币升值多少？", 1, *a, old, new)
    # the announcement of 2005 (art. 3): 8.11 was the parity of the next working day
    said("8.11 元是第二天的中间价，按千分之三的波幅，第二天的交易价可以在什么区间？", new)
    d = F["br_aug10"]
    said("（2）2015 年 8 月 10 日，中间价 6.11、收盘价 6.21，差多少个基点？", 2, Y_["br_aug10"], d[0], d[1], d[2], d[3])
    par = F["par_0811"][4]
    said("（3）8 月 11 日的中间价是 6.2298 元，按 2\\% 的波幅", 3, F["par_0811"][1], F["par_0811"][2], par,
         F["br_2pct"][0])
    said("（1）$8.28/8.11-1\\approx2.1\\%$（本书的计算）", 1, old, new, 1, growth(new, old))
    lo, hi = new * (1 - band05), new * (1 + band05)
    said("区间是$8.11\\times(1\\pm0.003)$，即 8.0857 到 8.1343 元（本书的计算）", new, 1, band05, lo, hi)
    bp = (d[3] - d[2]) / 0.0001
    said("（2）一个基点是 0.0001 元，$(6.21-6.11)/0.0001=1000$，与易纲的数一致（本书的核对）", 2, 0.0001, d[3], d[2],
         0.0001, bp)
    assert round(bp) == d[4]
    gap = 100 * (d[3] - d[2]) / d[2]
    said("$0.10/6.11\\approx1.6\\%$（本书的计算）", d[3] - d[2], d[2], gap)
    said("张晓慧说的约 3\\% 是分析师估计的累积偏差，不是两个价格之差", F["br_gap3"][0])
    assert F["br_gap3"][0] > 100 * band15     # a gap of 3% could not hold in a 2% band
    lo15, hi15 = par * (1 - band15), par * (1 + band15)
    said("（3）$6.2298\\times0.98\\approx6.1052$，$6.2298\\times1.02\\approx6.3544$（本书的计算）", 3, par, 1 - band15, lo15,
         par, 1 + band15, hi15)
    s11 = daily().loc["2015-08-11"]
    said("按 BIS 的日数据，当天的平均汇率是 6.3250 元，在这个区间里（本书的核对）", s11)
    assert lo15 < s11 < hi15
    print(f"ok the parity: +{growth(new, old):.2f}% in 2005, band {lo:.4f}-{hi:.4f}; gap {bp:.0f} points "
          f"({gap:.2f}%); band {lo15:.4f}-{hi15:.4f}, 11 August {s11:.4f}")


def example_debt(F) -> None:
    """Lan Fo'an's accounts: what is left of 14.3 trillion yuan; the yearly averages; the total and the GDP."""
    h, (y28, h0, left, avg0, avg1) = F["hd_hidden"][1], F["hd_23"]
    six, four, shanty = F["hd_6tn"][0], F["hd_4tn"][0], F["hd_shanty"][1]
    assert h == h0 and F["hd_from2024"][1] * 5 / 1e4 == four and F["hd_6tn"][1:] == [2024, 2026, 2]
    has("hd_8000", "连续五年")
    said("用蓝佛安 2024 年 11 月 8 日给的数", *F["hd_meeting"][:3])
    said("（1）从 14.3 万亿元的隐性债务里减去三项政策，剩多少？", 1, h)
    said("（2）他说的每年 2.86 万亿元与 4600 亿元，各是多少年的平均？", 2, avg0, avg1)
    tot, gov, loc, hid, ratio = F["hd_85"]
    said("（3）85 万亿元的全口径债务能否由三部分加出来？负债率 67.5\\% 隐含的 GDP 是多少？", 3, tot, ratio)
    said("（1）$14.3-6-4-2=2.3$万亿元，与他的数一致（本书的核对）", 1, h, six, four, shanty, h - six - four - shanty)
    assert round(h - six - four - shanty, 6) == left
    years_ = y28 - 2024 + 1                                       # 2024-2028
    said("（2）$14.3/5=2.86$，$2.3/5=0.46$，都按 5 年平均，即 2024—2028 年（本书的计算）", 2, h, years_, h / years_, left,
         years_, left / years_, years_, 2024, y28)
    assert round(h / years_, 2) == avg0 and round(left / years_ * 1e4) == avg1
    said("$0.46/2.86\\approx0.161$，确实不到六分之一（本书的核对）", left / years_, avg0, (avg1 / 1e4) / avg0)
    assert (avg1 / 1e4) / avg0 < 1 / 6
    said("（3）$30+40.7+14.3=85$，与他的数一致（本书的核对）", 3, gov, loc, hid, gov + loc + hid)
    assert abs(gov + loc + hid - tot) < 1e-9 and hid == h
    gdp = tot / (ratio / 100)
    said("$85/0.675\\approx125.9$万亿元，这是 2023 年的 GDP（本书的计算）", tot, ratio / 100, gdp, F["hd_hidden"][0])
    # the self-check: the 2 trillion of shanty-town debt too
    said("若棚户区改造的 2 万亿元也要在 2028 年以前消化", shanty, y28)
    said("$(2.3+2)/5=0.86$万亿元（本书的计算）", left, shanty, years_, (left + shanty) / years_)
    print(f"ok the debt swap: {h} - {six} - {four} - {shanty} = {left}; {h / years_:.2f} and {left / years_:.2f} a year; "
          f"GDP {gdp:.1f} trillion yuan")


# ---------------------------------------------------------------------------------------------------
# 5. The text, section by section
Y_: dict[str, int] = {}


def guide(F, Y, Q):
    said("描述 2008 年“四万亿”刺激", Y["xh_meeting"])
    said("以及 2015 年“8·11”汇改后的资本外流", Y["br_statement"], *F["br_statement"])
    # “2020 年以后的调整”: house prices peak in 2021, land sales fall from 2021 to 2025
    said("以及 2020 年以后的调整", 2020)
    assert spp()["real_idx"].idxmax().startswith("2021") and F["mof25_land"][0] < F["mof21_land"][0]


def opening(F, Y, Q):
    b = F["br_date"]
    said("2015 年 8 月 13 日上午，中国人民银行举行吹风会", Y["br_date"], b[0], b[1])
    has("br_date", "上午 10 ： 30"), has("br_statement", "人民银行发布了关于完善人民币兑美元汇率中间价报价的声明")
    said("8 月 11 日，人民银行发布声明", *F["br_statement"])
    said("易纲（1958 年生）", F["loc_yi"][0])
    has("br_yi_title", "副行长、国家外汇管理局局长"), has("br_zhang_title", "行长助理张晓慧")
    has("pb05_close", "作为下一个工作日该货币对人民币交易的中间价格"), has("pb05_band", "上下千分之三的幅度内浮动")
    has("br_deviation", "中间价与市场汇率偏离的幅度比较大", "市场基准地位")
    said("大约累积了 3\\% 左右", F["br_gap3"][0])
    say("按市场调查和分析师的普遍估计")
    has("br_gap3", "根据市场调查和分析师的普遍估计")
    has("br_gap3", "既与国内因素有关，也与国际因素有关"), has("br_fed", "美联储将在今年年内加息", "美元总体走强")
    a = F["br_aug10"]
    said("易纲举了 8 月 10 日的例子", a[0], a[1])
    said("那天报出的中间价是 6.11，他举的收盘价是 6.21，差了 1000 个基点", a[2], a[3], a[4])
    say("人民币对美元的一个基点是万分之一元")
    assert round((a[3] - a[2]) / 0.0001) == a[4]
    has("br_aug10", "当前的收盘价比如是在")                 # “他举的”: an example
    has("br_quote", "开盘以前由中间价的报价商报"), has("br_trim", "去掉最高价和最低价", "加权平均值")
    has("br_close", "参考昨天的收盘价，同时也参考供求关系")
    said("8 月 11 日的中间价是 1 美元兑 6.23 元", *F["par_0811"][1:])
    has("br_question", "汇率调整和可能进行的有效管理", "流动性和利率水平"), has("br_framework", "都是相互联系的")
    told("ch37_mundell", "要保住货币政策，就得放开汇率，或者管住资本、让$i$可以偏离$i^{f}$")
    say("\\chref{ch:mundell}讲过，要保住货币政策，就得放开汇率，或者管住资本、让$i$可以偏离$i^{f}$")


def world(F, Y, Q):
    said("\\chref{ch:transition}讲过，1993 年 12 月 25 日，国务院决定从 1994 年 1 月 1 日起实现汇率并轨",
         *told("ch59_transition", "1993 年 12 月 25 日，国务院决定从 1994 年 1 月 1 日起实现汇率并轨"))
    told("ch59_transition", "实行以市场供求为基础的、单一的、有管理的浮动汇率制")
    r = F["pb05_regime"]
    said("2005 年 7 月 21 日，人民银行宣布，人民币汇率不再盯住单一美元", *r)
    has("pb05_regime", "参考一篮子货币进行调节、有管理的浮动汇率制度")
    p = F["pb05_811"]
    assert p[:3] == r and p[3] == 19 and p[4] == 0
    said("当晚 7 点，美元对人民币的交易价调整为 1 美元兑 8.11 元", p[3] - 12, p[5], p[6])
    said("易纲后来说，人民币是从 8.28 元开始浮动的", F["br_828"][3])
    assert F["br_828"][:3] == r
    said("到 2015 年，易纲说，每天的波幅在 2\\% 以内", Y["br_2pct"], F["br_2pct"][0])
    said("十年以后，两者却分开了，易纲举的例子差了 1000 个基点", F["br_aug10"][4])
    m33 = F["cm_33bp"]
    assert 850 < m33[4] + m33[9] < 1000                     # before 11 August 2015 the gap averaged 907 points
    said("按 2005 年的规则，中间价就是前一天的收盘价", r[0])
    said("第二个等式是 2005 年的规则，中间价取前一个工作日的收盘价", r[0])
    assert Y["br_2pct"] - r[0] == 10
    # the band
    said("(1-\\delta)\\,\\bar e_t\\le e_t\\le(1+\\delta)\\,\\bar e_t", 1, 1)
    say("$e_t$是第$t$天的汇率，即一美元折合的人民币，$\\bar e_t$是当天的中间价")       # the symbols of Appendix B
    said("$\\delta$是每天的波幅：2005 年是 0.3\\%，2015 年是 2\\%（本书的设定）", r[0], 3 / 10, Y["br_2pct"],
         F["br_2pct"][0])
    # the effective rates
    for words in ("一国与许多贸易伙伴之间的汇率，按贸易权重加权平均，叫", "指数上升表示本币升值"):
        told("ch05_external", words)
    say("\\chref{ch:external}讲过，一国与许多贸易伙伴之间的汇率，按贸易权重加权平均，叫有效汇率；BIS 的指数上升表示本币升值")
    n = F["br_neer"]
    said("易纲说，按 BIS 的统计，1994 年并轨以来，人民币名义有效汇率升值了 71\\%，实际有效汇率升值了 98\\%", *n)
    f = fx()
    gn = growth(f.loc["1994-01", "cn_neer"], f.loc["2015-07", "cn_neer"])
    gr = growth(f.loc["1994-01", "cn_reer"], f.loc["2015-07", "cn_reer"])
    said("本书用 BIS 的月度指数核对，从 1994 年 1 月算到 2015 年 7 月（本书的核对）", 1994, 1, 2015, 7)
    said("两者分别升了 71.4\\% 与 98.7\\%，舍去小数就是他的数（本书的核对）", gn, gr)
    assert int(gn) == n[1] and int(gr) == n[2]                       # “舍去小数”
    b14 = F["br_bis14"]
    said("2014 年以来升得更快", b14[0])
    assert b14[1] / (2015.6 - 2014) > n[1] / (2015.6 - 1994)        # “更快”: per year
    said("张晓慧说，2014 年以来，人民币名义与实际有效汇率分别升值约 10.3\\% 和 9.5\\%", *b14)
    m = F["mpr_bis"]
    said("人民银行的货币政策分析小组算到 2015 年 7 月，是 11.6\\% 和 11.3\\%", *m[1:])
    assert m[0] == b14[0] and all(9 < v < 12 for v in (*b14[1:], *m[3:]))       # “大致都是一成”
    # “美元走强时，盯着美元的人民币也跟着对别的货币升值”: from January 2014 to July 2015 the renminbi lost a little
    # against the dollar while its effective rates rose by a tenth
    assert f.loc["2015-07", "cny_usd_avg"] > f.loc["2014-01", "cny_usd_avg"]
    assert growth(f.loc["2013-12", "cn_neer"], f.loc["2015-07", "cn_neer"]) > 9
    said("易纲说，1993 年中国提出了最终使人民币可兑换的目标，1996 年先实现了经常项目可兑换", *F["br_1996"])
    has("br_ownpace", "依照中国自己定的日程表"), has("br_plenum", "十八届三中全会的决定", "稳步实现资本项目可兑换")
    told("ch62_moderation", "Obstfeld 与 Rogoff 说，中国的投资率在 2000 年代节节上升")
    said("\\chref{ch:moderation}讲过，按 Obstfeld 与 Rogoff 的说法，中国的投资率在 2000 年代节节上升，危机时超过 45\\%，储蓄率升得更快",
         *told("ch62_moderation", "中国的投资率在 2000 年代节节上升，危机时超过 45\\%，储蓄率升得更快"))
    g = told("ch64_gfc", "2008 年 9 月 15 日，星期一，投资银行雷曼兄弟按美国破产法第 11 章申请破产保护")
    said("\\chref{ch:gfc}讲过，2008 年 9 月 15 日，投资银行雷曼兄弟申请破产保护", *g[:3])
    # “不到两个月以后”: the State Council met on 5 November
    gap = dt.date(Y["xh_meeting"], 11, int(F["xh_meeting"][0])) - dt.date(*map(int, g[:3]))
    assert gap.days < 61, gap
    say("不到两个月以后，中国推出了四万亿元的刺激（本书的概括）")


def stimulus(F, Y, Q):
    assert "新华网 2008 年 11 月 9 日电" in version("xh08_72")
    has("xh_meeting", "国务院总理温家宝５日主持召开国务院常务会议")
    said("2008 年 11 月 5 日，国务院总理温家宝（1942 年生）主持国务院常务会议", Y["xh_meeting"], 11, F["xh_meeting"][0],
         F["loc_wen"][0])
    has("xh_policy", "积极的财政政策和适度宽松的货币政策"), has("xh_ten", "十项措施")
    has("xh_tenth", "十是加大金融对经济增长的支持力度"), has("xh_credit", "取消对商业银行的信贷规模限制")
    said("按初步匡算，这些工程到 2010 年底约需投资 4 万亿元", *F["xh_4tn"])
    has("xh_q4", "今年四季度")
    said("当年第四季度，先增加中央投资 1000 亿元", F["xh_q4"][0])
    assert "Fall 2016" in version("bhs16_72")
    b = F["bhs_4tn"]
    said("Bai、Hsieh 与 Song 2016 年在《布鲁金斯经济活动论文》上说，这笔 4 万亿元的财政刺激约相当于中国一年 GDP 的 11\\%",
         Y["bhs_4tn"], b[2], b[3])
    has("bhs_4tn", "roughly equivalent to 11 percent of its annual GDP")
    has("bhs_lfv", "off-balance-sheet companies"), has("bhs_lfv_name", "local financing vehicles")
    has("bhs_prohibited", "legally prohibited from borrowing or running deficits")
    said("第二项是 1994 年的预算法，它规定地方政府不得有预算赤字", F["bhs_budgetlaw"][0])
    said("他们把这道严格的预算约束归于 1990 年代的三项关键的制度改革", F["bhs_three"][0])
    # the third reform: BHS p. 136 (PDF p. 8), the reorganization of the state-owned banks in the late 1990s
    said("第三项是 1990 年代末国有银行的改组", F["bhs_three"][0])
    has("bhs_third_change", "The third change that came in the late 1990s", "reorganization of state-owned banks")
    has("bhs_appoint", "appointments of local bank officers", "centralized by the People")
    say("地方官员任免当地银行人员的权力收归了人民银行")
    has("bhs_three", "Three key institutional reforms in the 1990s", "severe budget constraints")
    said("直到 1990 年代初，税收大多由地方政府掌握", F["bhs_until"][0])
    has("bhs_until", "Until the early 1990s")
    # BHS write "In 1994", and that in 1994 the local share fell from almost 80 to 50 and then 40 percent
    said("他们举例说，1994 年，全部税收的近 80\\% 由地方政府征收、支配", *F["bhs_80pct"])
    said("同年的分税制拿走了地方政府支配地方税收的权力，这个份额从近 80\\% 降到 50\\%，后来又降到 40\\%", F["bhs_fell"][1],
         *F["bhs_fell2"])
    assert F["bhs_fell"] == F["bhs_80pct"] and F["bhs_taxsharing"] == [F["bhs_fell"][0]]
    has("bhs_fell", "the tax share of local governments fell from almost 80 percent"), has("bhs_fell2", "and then 40")
    has("bhs_80pct", "for example, almost 80 percent"), has("bhs_taxsharing", "removed local governments' control")
    assert F["bhs_taxsharing"] == [F["bhs_80pct"][0]]
    said("\\chref{ch:transition}讲过，分税制下增值税由中央分享 75\\%，地方分享 25\\%",
         *told("ch59_transition", "增值税由中央分享 75\\%，地方分享 25\\%"))
    has("bhs_seized", "seized land from farmers and urban residents")
    has("bhs_land", "transfer ownership of a plot of land to an LFV", "trust products", "issue bonds")
    said("2009 年初对平台的管制放开以后，这类公司的数目猛增，到 2010 年翻了一番", *F["bhs_doubled"])
    has("bhs_doubled", "lifted in early 2009", "had doubled by 2010")
    has("bhs_7170", "June 2013", "NAO")
    said("按审计署的审计，2013 年 6 月有 7,170 家平台", F["bhs_7170"][1], 6, F["bhs_7170"][0])
    k = F["bhs_1200"]
    said("从 2010 年的 1,200 家增加到 2013 年的约 1,700 家", k[1], k[0], k[3], k[2])
    has("bhs_bondissuing", "continued to grow after the end of the stimulus")
    i4 = F["bhs_inv4"]
    said("他们说，2009 与 2010 年，投资率上升了约 4 个百分点", i4[1], i4[2], i4[0])
    said("到 2014 年，投资率是 GDP 的 48\\%", *F["bhs_inv48"])
    said("2015 年，官方的债务是 23 万亿元，他们估计的真实债务约 45 万亿元", F["bhs_diff2015"][0], *F["bhs_45tn"])
    has("bhs_gap", "commercial subsidiaries")
    has("bhs_partial", "lifted only for local governments")
    has("bhs_continued", "even after the stimulus program was over")
    e = F["bhs_11pct"]
    said("按他们的估计，2014 与 2015 年，地方政府的表外支出约为 GDP 的 11\\%", *e[:3])
    said("其中 2.4 个百分点用于地方基础设施，8.6 个百分点用于实质上是私人的商业项目", *e[3:])
    assert abs(e[3] + e[4] - e[2]) < 1e-9
    has("bhs_11pct", "local infrastructure", "commercial projects")
    has("bhs_2014law", "in August 2014", "subject to quotas set by the State Council")
    said("2014 年 8 月，1994 年的预算法修订", F["bhs_2014law"][0], 8, F["bhs_2014law"][1])
    has("bhs_doc40", "in May 2015", "document 40")
    said("2015 年 5 月，国务院发布新的文件（第 40 号）", F["bhs_doc40"][0], 5, F["bhs_doc40"][1])
    has("bhs_urged", "urged financial institutions to continue to lend")
    told("ch43_planned", "事前与事后的标准不一致，归根到底是因为第一笔投资已经沉没")
    told("ch43_planned", "Kornai、Maskin 与 Roland")
    say("\\chref{ch:planned}讲过软预算约束：Kornai、Maskin 与 Roland 说，事前与事后的标准不一致，归根到底是因为第一笔投资已经沉没")
    told("ch59_transition", "中国用越来越多的廉价信贷补贴亏损的国有企业，效率损失很大")
    said("\\chref{ch:transition}讲过，世界银行 1996 年说，中国用越来越多的廉价信贷补贴亏损的国有企业，效率损失很大",
         *told("ch59_transition", "世界银行在 1996 年的《世界发展报告》里说"))
    c = credit()
    said("按 BIS 的数据，中国非金融部门的债务 2008 年第四季度是 GDP 的 133.0\\%", 2008, c.loc["2008-Q4", "total_pct"])
    said("2026 年第二季度，这个比率是 303.8\\%", 2026, c.loc["2026-Q2", "total_pct"])
    said("非金融企业的债务 2016 年第一季度最高，为 GDP 的 151.8\\%", 2016, c["corporate_pct"].max())
    said("政府的债务从 2008 年第四季度的 26.7\\% 升到 2026 年第二季度的 101.7\\%", 2008, c.loc["2008-Q4", "government_pct"],
         2026, c.loc["2026-Q2", "government_pct"])
    m = load_snapshot("bis_china_credit")[1]
    assert "Q.CN.G.A.N.770.A (government_pct: general government, nominal value" in m["series"], m["series"]
    assert "market value" in m["series"]
    said("2007 年第一季度至 2026 年第二季度", 2007, 2026)
    said("BIS 选定的中国住宅价格指数，2010 年 = 100", 2010, 100)
    said("2005 年第二季度至 2026 年第二季度", 2005, 2026)
    said("2026 年 12 月 17 日下载", 2026, 12, 17)
    assert load_snapshot("bis_china_spp")[1]["retrieved"] == "2026-12-17"


def trilemma(F, Y, Q):
    said("回到 2015 年", Y["br_managed"])
    has("br_managed", "有管理的浮动汇率制度"), has("br_exit", "退出了常态式的干预")
    has("br_rigid", "僵化的、固定的汇率", "不可持续"), has("br_10pct", "完全是无稽之谈")
    said("有记者转述外媒的报道，说接近官方的人士希望人民币一次贬值 10\\% 左右，以稳住出口", F["br_foreign"][0])
    assert F["br_foreign"] == F["br_10pct"]
    has("br_foreign", "外媒引述", "接近官方人士", "以保证出口的稳定"), has("br_10pct", "官方认为人民币要贬值")
    say("易纲说，所谓官方要让人民币贬值来促进出口，完全是无稽之谈")
    r = F["br_reserves"]
    said("易纲说，过去一年外汇储备从 3.99 万亿美元降到了 3.65 万亿美元，大数降了 3000 亿美元", *r)
    said("两个数相减是 3400 亿美元（本书的计算）", 1e4 * (r[0] - r[1]))
    said("说到这一块，他说美元少了 3000 多亿，指的是储备的总降幅", F["br_3000plus"][0])
    assert r[2] == F["br_3000plus"][0]
    has("br_3000plus", "第三块，美元少了3000多亿")
    said("第一块是境内居民和企业在境内银行的美元存款大幅增加，去年增加了 1080 亿美元，今年上半年 700 多亿美元",
         *F["br_deposits"])
    has("br_cang", "藏汇于民"), has("br_good", "转到企业的美元存款和居民的美元存款上了", "这是一个好的现象")
    has("br_normal", "资本流动，应该是在一个正常范围内的")
    say("他说，总体而言，资本流动应该在一个正常范围内", "从官方储备看，前两块是外汇离开了央行")
    has("br_odi", "对外投资力度很大"), has("br_valuation", "欧元和日元等其他货币兑美元都贬值了很多", "分散化的外汇储备")
    said("中国的储备 2014 年末是 39,000 亿美元，2016 年末降到 30,977 亿美元",
         *told("ch05_external", "2014 年末的 39,000 亿美元，2016 年末降到 30,977 亿美元"))
    told("ch05_external", "按世界银行的数据（含黄金），中国的储备从 2003 年末")
    w = wdi()
    said("2025 年末，储备是 37,487 亿美元", 2025, w.loc[2025, "reserves"] / 1e8)
    told("ch37_mundell", "资本自由流动时，式~\\eqref{eq:mundell-mobility}把利率钉在国外的水平")
    say("\\chref{ch:mundell}讲过，资本自由流动时，式~\\eqref{eq:mundell-mobility}把利率钉在国外的水平")
    v = F["mpr_reserve20"]
    said("人民银行的货币政策分析小组说，自 2015 年 9 月起", v[0], v[1])
    said("准备金冻结 1 年，准备金率暂定为 20\\%", v[2], v[3])
    has("mpr_reserve20", "代客远期售汇业务签约额"), has("mpr_macropru", "顺周期行为")
    has("mpr_notadmin", "并非行政管制", "价格型、透明、非歧视性、临时性")
    # the first compare box
    said("{管住资本（中国，2015 年）}", Y["br_ownpace"])
    said("每天的波幅在 2\\% 以内", F["br_2pct"][0])
    said("远期售汇收 20\\% 的外汇风险准备金，冻结 1 年", v[3], v[2])
    said("储备：一年少了 3000 多亿美元", F["br_3000plus"][0])
    c = F["cm_author"]
    m50 = F["cm_50bp"]
    said("中国货币网特约评论员 2016 年 1 月 7 日说，2015 年 8 月 11 日以来，中间价与前一天收盘价的点差大多在 50 个基点以内",
         *c, *m50[:4])
    said("最低时，点差只有 1 个基点", m50[4])
    m33 = F["cm_33bp"]
    said("8 月 11 日到年末，两者平均差 33 个基点，比此前的平均点差小了 874 个基点", m33[1], m33[2], m33[4], m33[9])
    has("cm_33bp", "至2015年末", "比2015年初至2015年8月10日的平均点差大幅下降了")
    has("cm_depreciation", "倾向贬值方向", "一定贬值态势"), has("cm_dollar", "再次走强")
    say("他也说，近来美元再次走强，报价倾向贬值方向，中间价呈现了一定的贬值态势")
    # the second compare box
    p = F["par_0811"]
    said("{两次汇改：2005 年与 2015 年}{2005 年 7 月 21 日}{2015 年 8 月 11 日}", 2005, 2015, *F["pb05_regime"], *p[:3])
    said("2\\% 以内", F["br_2pct"][0])
    said("{1 美元兑 8.11 元，此前是 8.28 元", F["pb05_811"][5], F["pb05_811"][6], F["br_828"][3])
    said("{1 美元兑 6.2298 元，此前是 6.11 元", p[3], p[4], F["br_aug10"][2])
    f = fx()
    # “人民币逐步升值” after July 2005: the monthly rate falls from 8.28 to 6.05 by January 2014
    assert f.loc["2005-06", "cny_usd_avg"] > 8.27 and f.loc["2014-01", "cny_usd_avg"] < 6.1
    strong = f.loc["2005-07":, "cny_usd_avg"]
    said("人民币逐步升值，直到 2014 年初", int(strong.idxmin()[:4]))
    assert strong.idxmin() == "2014-01"
    said("按月平均，人民币对美元 2014 年 1 月最强，一美元折 6.05 元", 2014, 1, strong.min())
    said("2005 年是升值，2015 年是贬值", 2005, 2015)
    # the days of August 2015
    s = daily()
    said("8 月 10 日美元的平均汇率是 6.21 元，8 月 13 日是 6.40 元", 8, 10, s.loc["2015-08-10"], 8, 13,
         s.loc["2015-08-13"])
    days = list(s.index)
    assert days.index("2015-08-13") - days.index("2015-08-10") == 3                  # “三个交易日”
    said("三个交易日，一美元折合的人民币多了 3.0\\%（本书的计算）", growth(s.loc["2015-08-10"], s.loc["2015-08-13"]))
    said("这与张晓慧说的约 3\\% 相当", F["br_gap3"][0])
    said("2016 年 12 月，它是 6.9 元", 2016, 12, f.loc["2016-12", "cny_usd_avg"])
    weak = f.loc["2015-08":, "cny_usd_avg"]
    said("2015 年 8 月以后，最弱的月份是 2023 年 10 月，为 7.3 元", 2015, 8, 2023, 10, weak.max())
    # the caption of fig:chn_fx
    said("1994 年 1 月至 2026 年 9 月", 1994, 1, 2026, 9)
    said("灰色点线标出 2005 年 7 月与 2015 年 8 月", 2005, 7, 2015, 8)
    said("看 2015 年 8 月的三天：日平均（橙色），8 月 3 日至 31 日", 2015, 8, 8, 3, 31)
    said("灰色点线是易纲说的 8 月 10 日的中间价 6.11 元与 8 月 11 日公布的中间价 6.2298 元", 8, 10, F["br_aug10"][2], 8, 11,
         p[4])
    said("2026 年 10 月 14 日与 12 月 17 日下载", 2026, 10, 14, 12, 17)
    assert load_snapshot("bis_fx")[1]["retrieved"] == "2026-10-14"
    assert load_snapshot("bis_cny_daily")[1]["retrieved"] == "2026-12-17"


def property_(F, Y, Q):
    said("\\chref{ch:heterogeneity}讲过一项估计：中国住房的 95\\% 以上如今归私人家庭所有",
         *told("ch71_heterogeneity", "住房的 95\\% 以上如今归私人家庭所有"))
    c = credit()
    said("按 BIS 的数据，家庭债务 2007 年第一季度是 GDP 的 18.1\\%", 2007, c.loc["2007-Q1", "household_pct"])
    said("2024 年第一季度，它最高到 60.9\\%，2026 年第二季度是 56.2\\%", 2024, c["household_pct"].max(), 2026,
         c.loc["2026-Q2", "household_pct"])
    p = spp()
    r0, r1 = p["real_idx"].max(), p.loc["2026-Q2", "real_idx"]
    n0, n1 = p["nominal_idx"].max(), p.loc["2026-Q2", "nominal_idx"]
    said("房价在 2021 年掉了头", 2021)
    said("BIS 的中国实际住宅价格指数 2021 年第三季度最高，为 113.0", 2021, r0)
    said("2026 年第二季度，它是 84.4，比最高时低 25.3\\%（本书的计算）", 2026, r1, -growth(r0, r1))
    said("名义指数同期从 145.9 降到 112.9，低 22.6\\%（本书的计算）", n0, n1, -growth(n0, n1))
    l21, g21 = F["mof21_land"]
    l25, g25 = F["mof25_land"]
    has("mof21_land", "国有土地使用权出让收入"), has("mof25_land", "比上年下降")
    said("按财政部国库司的数字，2021 年国有土地使用权出让收入是 87051 亿元，比上年增长 3.5\\%", 2021, l21, g21)
    said("2025 年，这项收入是 41518 亿元，比上年下降 14.7\\%", 2025, l25, g25)
    said("四年里少了 52.3\\%（本书的计算）", -growth(l21, l25))
    gen = F["mof25_general2"]
    assert gen[1] == F["mof25_general"][0]
    said("2025 年的土地出让收入，相当于当年全国一般公共预算收入 216045 亿元的 19.2\\%（本书的计算）", gen[0], gen[1],
         100 * l25 / gen[1])
    said("这项预算的本级收入，2021 年是 93936 亿元，2025 年是 52648 亿元", 2021, F["mof21_fund"][0], 2025,
         F["mof25_fund"][0])
    o21, o25 = F["mof21_local"][0], F["mof25_local"][0]
    has("mof21_local", "地方一般公共预算本级收入"), has("mof25_local", "地方一般公共预算本级收入122082亿元")
    said("地方一般公共预算的本级收入，2021 年是 111077 亿元，2025 年是 122082 亿元", 2021, o21, 2025, o25)
    said("土地出让收入相当于这项收入的比例，从 78.4\\% 降到 34.0\\%（本书的计算）", 100 * l21 / o21, 100 * l25 / o25)


def debtcase(F, Y, Q):
    said("\\begin{case}{中国 · 2024 · 化债}", Y["hd_meeting"])
    said("2024 年 11 月 8 日下午，全国人大常委会办公厅举行新闻发布会", *F["hd_meeting"][:3])
    has("hd_meeting", "下午16时", "财政部部长蓝佛安出席")
    said("他说，2023 年末，经过逐个项目甄别、逐级审核上报，全国隐性债务余额为 14.3 万亿元", *F["hd_hidden"])
    has("hd_land", "税收收入不及预期，土地出让收入大幅下降")
    said("全国人大常委会批准增加 6 万亿元债务限额，分三年安排，2024—2026 年每年 2 万亿元", *F["hd_6tn"])
    assert F["hd_npc"][0] == F["hd_6tn"][0]
    has("hd_npc", "全国人大常委会批准的6万亿元债务限额"), has("hd_6tn", "支持地方用于置换各类隐性债务")
    said("从 2024 年开始，连续五年每年从新增的地方政府专项债券中安排 8000 亿元，累计可置换 4 万亿元",
         *F["hd_from2024"], F["hd_4tn"][0])
    assert F["hd_8000"][0] == F["hd_from2024"][1]
    said("两项合计，直接增加地方化债资源 10 万亿元", F["hd_10tn"][0])
    assert F["hd_6tn"][0] + F["hd_4tn"][0] == F["hd_10tn"][0]
    said("2029 年及以后到期的棚户区改造隐性债务 2 万亿元，仍按原合同偿还", *F["hd_shanty"])
    h = F["hd_23"]
    said("他说，三项政策协同发力，2028 年之前，地方需消化的隐性债务从 14.3 万亿元降至 2.3 万亿元", *h[:3])
    said("平均每年消化的额度从 2.86 万亿元减为 4600 亿元，不到原来的六分之一", *h[3:])
    has("hd_rain", "及时雨")
    d = F["hd_85"]
    has("hd_g20", "同期我国政府全口径债务总额"), has("hd_85", "政府负债率为67.5%")
    assert F["hd_g20"][0] == d[0]
    said("全口径看，2023 年末政府的债务总额为 85 万亿元，负债率为 67.5\\%", F["hd_hidden"][0], d[0], d[4])
    said("其中国债 30 万亿元，地方政府法定债务 40.7 万亿元，隐性债务 14.3 万亿元", *d[1:4])
    g23 = credit().loc["2023-Q4", "government_pct"]
    said("按 BIS 的数据，2023 年第四季度政府的债务是 GDP 的 84.1\\%，比他的数高", 2023, g23)
    assert g23 > d[4]
    said("他说，他在 10 月 12 日的发布会上，就把这项政策比作一场“及时雨”", *F["hd_rain_oct"])
    has("hd_rain_oct", "10月12日的发布会上")
    has("hd_zero", "高压监管态势")


def data_section(F, Y, Q):
    told("ch03_prices", "美国最常用的三个价格指数，是 BLS 的 CPI、BEA 的个人消费支出（PCE）价格指数与 GDP 平减指数")
    say("\\chref{ch:prices}讲过，美国最常用的三个价格指数，是 BLS 的 CPI、BEA 的个人消费支出（PCE）价格指数与 GDP 平减指数")
    has("ppi_def", "第一次出售时的出厂价格"), has("ppi_purchase_def", "作为中间投入产品的购进价格")
    c = F["ppi_cover"]
    said("出厂价格调查涵盖 41 个工业行业大类、1300 多个基本分类", c[0], c[1])
    said("购进价格调查涵盖 9 大类、800 多个基本分类", c[2], c[3])
    has("ppi_firms", "重点调查与典型调查相结合")
    said("涉及全国 4 万多家工业企业", F["ppi_firms"][0])
    said("2026 年 1 月起，PPI 改以 2025 年为基期", *F["ppi_base"])
    has("cpi_def", "度量居民生活消费品和服务价格水平随着时间变动")
    said("它涵盖 8 大类、268 个基本分类", *F["cpi_cover"])
    said("价格在全国 31 个省（区、市）约 500 个市县、近 12 万家价格调查点采集", *F["cpi_points"])
    # the compare box
    said("{8 大类、268 个基本分类，近 12 万家价格调查点", *F["cpi_cover"], F["cpi_points"][2])
    said("{41 个行业大类、1300 多个基本分类，4 万多家工业企业", c[0], c[1], F["ppi_firms"][0])
    said("\\cmprow{2025 年}{全年同比持平", F["ppi25_year"][0])
    said("{同比下降 2.6\\%", F["ppi25_year"][1])
    said("\\cmprow{2026 年 11 月}{同比上涨 0.6\\%", *F["cpi_nov"])
    said("{同比上涨 5.3\\%", F["ppi_nov"][2])
    told("ch02_accounts", "按 1929 年为 100 给出各年的百分比，1932 年为")
    told("ch02_accounts", "批发价格指数 68.0")
    said("\\chref{ch:accounts}的例题里，按 1929 年为 100，1932 年的批发价格指数是 68.0", 1929, 100, 1932, 68.0)
    w = "1930—1932 年，美国批发物价每年的对数变化依次是$-0.10$、$-0.17$与$-0.12$"
    said("\\chref{ch:depressionworld}讲过，" + w, *told("ch29_depressionworld", w))
    t = F["ppi1609_turn"]
    said("国家统计局说，2016 年 9 月，PPI 同比上涨 0.1\\%", Y["ppi1609_turn"], t[0], t[1])
    said("它结束了连续 54 个月的下降，2012 年 3 月以来首次由负转正", t[2], t[3], t[4])
    assert months_between("2012-03", "2016-08") == t[2]
    has("ppi1609_policy", "稳增长、去产能、去库存")
    y = F["ppi16_year"]
    said("国家统计局说，2016 年全年 PPI 下降 1.4\\%，降幅比上年收窄 3.8 个百分点", *y)
    said("由此，2015 年 PPI 下降 5.2\\%（本书的计算）", y[0] - 1, y[1] + y[2])
    has("ppi16_policy", "供给侧结构性改革、适度扩大总需求"), has("ppi16_mild", "传导相对温和")
    u = F["ppi2603_turn"]
    said("国家统计局说，2026 年 3 月，PPI 同比由上月下降 0.9\\% 转为上涨 0.5\\%，结束了连续 41 个月的下降", 2026, 3, *u)
    assert months_between("2022-10", "2026-02") == u[2]
    said("往回数 41 个月，这轮下降从 2022 年 10 月开始（本书的计算）", u[2], 2022, 10)
    said("2025 年，CPI 全年同比持平，PPI 下降 2.6\\%", *F["ppi25_year"])
    has("cpi25_flat", "全年同比持平"), has("core_def", "扣除食品和能源价格的核心CPI")
    said("扣除食品和能源价格的核心 CPI 全年上涨 0.7\\%", F["core25"][1])
    w_ = wdi()
    g25 = growth(w_.loc[2024, "cpi"], w_.loc[2025, "cpi"])
    said("按世界银行的 CPI 指数，2025 年比 2024 年只高不到 0.1\\%（本书的核对）", 2025, 2024, None)
    assert 0 < g25 < 0.1, g25                                              # “全年同比持平”
    said("2026 年 11 月，方向又反了过来", *F["ppi_nov"][:2])
    said("PPI 同比上涨 5.3\\%，购进价格上涨 8.4\\%", F["ppi_nov"][2], F["ppi_nov_purchase"][0])
    j = F["ppi_jannov"]
    said("1—11 月平均，PPI 上涨 2.9\\%", j[0], j[1], j[2])
    said("同月，CPI 同比上涨 0.6\\%", F["cpi_nov"][2])
    # the forensic examination
    assert "Spring 2019" in version("cchs19_72")
    said("Chen、Chen、Hsieh 与 Song 2019 年说", Y["cc_incentive"])
    has("cc_incentive", "rewarded for meeting growth and investment targets", "incentive to skew local statistics")
    has("cc_dejure", "de jure branches of the NBS", "de facto")
    has("cc_adjust5", "since the mid-2000s")
    said("调整的幅度 2000 年代中期以来平均约为 GDP 的 5\\%", 2000, F["cc_adjust5"][0])
    said("他们说，2008 年以后地方统计越来越偏离真实的数", *F["cc_after2008"])
    has("cc_after2008", "no corresponding change in the adjustment")
    has("cc_indicators", "satellite night lights", "railway cargo flow")
    a = F["cc_accurate"]
    said("按他们的估计，调整到 2007—2008 年大致准确", a[0], 2000 + a[1])
    has("cc_accurate", "roughly accurate until 2007-8")
    assert "August 2019" in version("fhs19_72")
    said("Fernald、Hsu 与 Spiegel 2019 年提出", Y["fh_imports"])
    has("fh_imports", "measured as reported exports of trading partners")
    has("fh_li", "current Premier Li Keqiang", "was reported as saying", "rather than official GDP")
    said("2007 年，后来的国务院总理李克强（1955—2023）据报说过", F["fh_li"][0], *F["loc_li"])
    has("fh_cyclical", "broadly become more reliable"), has("fh_little", "adds little information")
    said("他们还说，2013 年以来，中国 GDP 的增长围绕逐渐放慢的趋势，几乎没有波动", F["fh_2013"][0])
    told("ch62_moderation", "有人把产出与通胀波动的这次下降叫作")
    said("他们的结论是，中国 2013 年以来表面上的大缓和", F["fh_spurious"][0])
    has("fh_spurious", "largely spurious")


def debate(F, Y, Q):
    has("bhs_hedge", "is likely an important force"), has("bhs_favored", "favored private firms")
    has("bhs_undo", "may make it very difficult to undo LFVs")
    say("很可能是中国增长放慢的一个重要力量", "他们还说，以后可能很难撤掉平台")
    has("ts_open", "remains an open question")
    say("这篇论文并不打算谈财政刺激本身，也不谈基础设施支出的后果")
    has("ob_agree", "I agree with most of the paper"), has("ob_implying", "comes close to implying")
    has("ob_thin", "is thin"), has("ob_sharp", "I find it hard to see")
    has("ts_plausible", "equally plausible"), has("ts_short", "fall a bit short of being fully convincing")
    has("bhs_hedge", "There are clearly many other forces behind the slowdown", "we do not attempt to draw these out")
    say("Bai、Hsieh 与 Song 在论文里已经说")
    has("gd_head", "GENERAL DISCUSSION"), has("gd_hsieh_nostim", "Hsieh responded first")
    said("到 2015 年，平台的支出大部分用于国有与私人企业的商业项目", F["gd_hsieh_2015"][0])
    has("gd_cohen", "took issue with Tesar's implication", "second-order effect")
    has("gd_firstorder", "substantial first-order implications")
    has("gd_hsieh_misalloc", "not as the allocation of resources to inefficient firms")
    has("gd_hsieh_cronies", "they are efficient but are receiving more capital")
    has("ob_surely", "surely hurting potential growth"), has("ob_lower", "would actually now be lower")
    has("ob_reprise", "on a smaller scale"), has("ob_store", "store up problems for later")
    has("ts_surely", "surely right", "less than efficient")
    said("他还说，增长放慢最重要的力量，可能是 2012 年秋开始的反腐", F["gd_hsieh_corrupt"][0])
    has("gd_hsieh_corrupt", "most important force behind the slowdown", "crackdown on corruption")
    has("ts_open", "remains an open question")
    # the second debate
    a = F["cc_18"]
    said("Chen、Chen、Hsieh 与 Song 的基准估计是，2010—2016 年 GDP 的增长率比官方的数低约 1.8 个百分点", *a)
    said("他们估计，2016 年的投资率与储蓄率比官方的数低约 7 个百分点", *F["cc_7pp"])
    has("dl_head", "COMMENT BY DAVID DOLLAR"), has("dl_proxy", "VAT growth as a proxy")
    has("dl_noincentive", "no incentive to overreport", "turned over to the central authorities")
    has("ob_head", "COMMENT BY MAURICE OBSTFELD")
    said("他说中国对货物征收的增值税长期是 17\\%", F["dl_vat17"][0])
    said("按这种办法，增长率每年高估 1.8 个百分点", F["dl_two"][0])
    assert F["dl_two"][0] == a[2]
    has("dl_regression", "a panel across provinces and over time")
    said("高估只有每年 0.62 个百分点", F["dl_062"][0])
    said("两种估计的差别几乎全部来自危机的年份，即 2010 与 2011 年", *F["dl_crisis"])
    said("这两年，增值税的办法说官方高估了每年 3.3 个百分点，统计的办法反而说低估了 0.4 个百分点", *F["dl_33"])
    has("dl_33", "underestimated actual growth")
    e = F["dl_1213"]
    said("2012—2016 年，两种办法分别是 1.3 与 1.0 个百分点", e[0], 2000 + e[1], e[2], e[3])
    said("近年中国的增长被高估了约 1 个百分点", F["dl_robust"][0])
    said("2008 年危机来临时，政府为刺激出口恢复了增值税的减免", F["dl_exempt"][0])
    has("dl_exempt", "reinstituted the VAT exemptions as a way of stimulating exports")
    has("dl_plausible", "plausible story"), has("dl_story", "incentives for overreporting industrial value added")
    has("dl_strength", "A strength of the paper"), has("dl_invrate", "difficult to say precisely by how much")
    has("gd2_shambaugh", "VAT rebates"), has("gd2_hsieh_gross", "gross number before rebates")
    has("gd2_hsieh_rebates", "rebates on the export side"), has("gd2_hsieh_other", "similar to those in other countries")
    has("gd2_hsieh_deflators", "used the official deflators")
    said("Hsieh 还说，他们只是说 GDP 的增长每年可能低大约 1\\% 或 2\\%", *F["gd2_hsieh_12"])
    has("gd2_hsieh_12", "only claims")
    has("gd2_fischer", "small difference"), has("gd2_wright", "roughly double")
    has("gd2_wright_data", "do not use any Chinese data")
    say("Fischer 注意到，官方的数与作者的数相差不大", "它得出的误报约为作者的两倍", "那项估计没有用任何中国的数据")


def sources_box(F, Y, Q):
    has("br_title", "吹风会文字实录"), has("mpr_date", "货币政策分析小组")
    has("cm_mechanism", "参考上日银行间外汇市场收盘汇率")          # the quotes of the market makers, as Yi told them
    said("国家外汇管理局上海市分局网站 2015 年 8 月 26 日发布的页面", *F["br_posted"])
    said("2005 年的公告与 2015 年 8 月 11 日的中间价公告", F["pb05_no"][0], *F["par_0811"][:3])
    said("2008 年 11 月 5 日的会议", Y["xh_meeting"], 11, F["xh_meeting"][0])
    said("中国政府网 2008 年的旧页面", Y["xh_meeting"])
    said("2024 年 11 月 8 日发布会的文字实录", *F["hd_meeting"][:3])
    has("gd_head", "GENERAL DISCUSSION")


def legacy(F, Y, Q):
    said("管不住的部分变成了储备的增减：到 2015 年 8 月，一年里少了 3000 多亿美元，易纲说其中一块只是估值的变化", 2015, 8,
         F["br_3000plus"][0])
    said("按 Dollar 的转述，两种办法估出的高估，每年在 0.6 到 1.8 个百分点之间", F["dl_062"][0], F["dl_two"][0])
    said("预算外借的钱，2024 年起由法定债券逐步置换", F["hd_from2024"][0])
    said("土地出让收入 2025 年比 2021 年少了一半多", 2025, 2021)
    assert F["mof25_land"][0] < F["mof21_land"][0] / 2
    plan = (ROOT / "docs" / "PLAN.md").read_text(encoding="utf-8")
    assert "用 2021—2022 年的数据检验 PPI 领先 CPI 的说法" in plan
    said("用 2021—2022 年的数据看 PPI 是否走在 CPI 前面", 2021, 2022)


def takeaways(F, Y, Q):
    said("\\item 2015 年 8 月 11 日，人民银行改了中间价的报价", *F["par_0811"][:3])
    say("此前两者常差近千个基点，此后中间价有一定的贬值态势")
    said("到 2015 年 8 月，一年里少了 3000 多亿美元，其中一块只是估值的变化", 2015, 8, F["br_3000plus"][0])
    said("\\item 2008 年的四万亿刺激", Y["xh_meeting"])
    said("2024 年起，6 万亿元的限额与专项债券置换地方的隐性债务", F["hd_from2024"][0], F["hd_6tn"][0])
    t, u = F["ppi1609_turn"], F["ppi2603_turn"]
    said("它 2012—2016 年连跌 54 个月，2022—2026 年又连跌 41 个月", t[3], 2016, t[2], 2022, 2026, u[2])
    # the self-check
    said("\\item 2005 年的规则里", F["pb05_regime"][0])
    said("为什么到 2015 年，两者会差近千个基点", 2015)


def ending(F, Y, Q):
    said("易纲在 8 月 13 日的吹风会上说", *F["br_date"][:2])
    has("br_stabilizer", "经济发展的稳定器", "国际收支的稳定器")
    said("2008 年的冲击来自国外", Y["xh_meeting"])


def headings(F, Y, Q):
    for s in ("当时的世界", "四万亿与地方融资平台", "汇率、资本管制与三角", "房地产与地方财政", "数据的口径与可靠性", "争论",
              "今天还剩什么"):
        say(f"\\section{{{s}}}")
    for s in ("四万亿的影子有多长", "增长高估了多少"):
        say(f"\\subsubsection{{{s}}}")


# ---------------------------------------------------------------------------------------------------
# 6. The figures (figsrc/fig_ch72.py imports these)
def credit_panel() -> dict:
    """fig:chn_credit (a): credit to households, non-financial firms and the government, per cent of GDP, from
    2007-Q1 (after the break of the household and firm series, check_data())."""
    c = credit().loc["2007-Q1":]
    return {"q": list(c.index), **{k: c[k + "_pct"].to_numpy() for k in ("household", "corporate", "government")}}


def prices_panel() -> dict:
    """fig:chn_credit (b): real and nominal house prices, 2010 = 100."""
    p = spp()
    return {"q": list(p.index), "real": p["real_idx"].to_numpy(), "nominal": p["nominal_idx"].to_numpy()}


def monthly_panel() -> dict:
    """fig:chn_fx (a): renminbi per US dollar, monthly averages, from January 1994."""
    f = fx().loc["1994-01":, "cny_usd_avg"]
    return {"months": list(f.index), "rate": f.to_numpy()}


def daily_panel() -> dict:
    """fig:chn_fx (b): renminbi per US dollar, daily averages, August 2015, with the two parities of the text."""
    s = daily()
    F = facts()
    return {"days": list(s.index), "rate": s.to_numpy(), "parity10": F["br_aug10"][2], "parity11": F["par_0811"][4]}


def quarter_value(q: str) -> float:
    """'2016-Q1' -> 2016.0, the start of the quarter."""
    y, k = q.split("-Q")
    return int(y) + (int(k) - 1) / 4


def figures_data() -> None:
    a = credit_panel()
    assert a["q"][0] == "2007-Q1" and a["q"][-1] == "2026-Q2"
    assert not any(pd.isna(v) for k in ("household", "corporate", "government") for v in a[k])
    b = prices_panel()
    assert b["q"][0] == "2005-Q2" and b["q"][-1] == "2026-Q2"
    c = monthly_panel()
    assert c["months"][0] == "1994-01" and c["months"][-1] == "2026-09" and not pd.isna(c["rate"]).any()
    d = daily_panel()
    assert d["days"][0] == "2015-08-03" and d["days"][-1] == "2015-08-31"
    assert d["parity10"] < d["rate"][d["days"].index("2015-08-10")] < d["parity11"]
    print("ok the data of the figures")


# ---------------------------------------------------------------------------------------------------
# 7. The book
# what other chapters tell: (words of this chapter, chapter where it is told, words there)
EVENTS = [(GUIDE, "ch71_heterogeneity", GUIDE),
          ("要保住货币政策，就得放开汇率，或者管住资本、让$i$可以偏离$i^{f}$", "ch37_mundell",
           "要保住货币政策，就得放开汇率，或者管住资本、让$i$可以偏离$i^{f}$"),
          ("1993 年 12 月 25 日，国务院决定从 1994 年 1 月 1 日起实现汇率并轨", "ch59_transition",
           "1993 年 12 月 25 日，国务院决定从 1994 年 1 月 1 日起实现汇率并轨"),
          ("一国与许多贸易伙伴之间的汇率，按贸易权重加权平均，叫", "ch05_external", "一国与许多贸易伙伴之间的汇率，按贸易权重加权平均，叫"),
          ("中国的投资率在 2000 年代节节上升", "ch62_moderation", "中国的投资率在 2000 年代节节上升"),
          ("2008 年 9 月 15 日，投资银行雷曼兄弟申请破产保护", "ch64_gfc", "投资银行雷曼兄弟按美国破产法第 11 章申请破产保护"),
          ("分税制下增值税由中央分享 75\\%，地方分享 25\\%", "ch59_transition", "增值税由中央分享 75\\%，地方分享 25\\%"),
          ("事前与事后的标准不一致，归根到底是因为第一笔投资已经沉没", "ch43_planned",
           "事前与事后的标准不一致，归根到底是因为第一笔投资已经沉没"),
          ("中国用越来越多的廉价信贷补贴亏损的国有企业，效率损失很大", "ch59_transition",
           "中国用越来越多的廉价信贷补贴亏损的国有企业，效率损失很大"),
          ("2014 年末是 39,000 亿美元，2016 年末降到 30,977 亿美元", "ch05_external",
           "2014 年末的 39,000 亿美元，2016 年末降到 30,977 亿美元"),
          ("资本自由流动时，式~\\eqref{eq:mundell-mobility}把利率钉在国外的水平", "ch37_mundell",
           "资本自由流动时，式~\\eqref{eq:mundell-mobility}把利率钉在国外的水平"),
          ("中国住房的 95\\% 以上如今归私人家庭所有", "ch71_heterogeneity", "住房的 95\\% 以上如今归私人家庭所有"),
          ("美国最常用的三个价格指数", "ch03_prices", "美国最常用的三个价格指数"),
          ("1932 年的批发价格指数是 68.0", "ch02_accounts", "批发价格指数 68.0"),
          ("美国批发物价每年的对数变化", "ch29_depressionworld", "美国批发物价每年的对数变化"),
          ("有人把美国产出与通胀波动的那次下降叫作大缓和", "ch62_moderation", "有人把产出与通胀波动的这次下降叫作"),
          (NEXT, "ch73_pandemic", "\\guidequestion{" + NEXT + "}")]
# the chapters this chapter names, with their files
LATER = {"ch:transition": "ch59_transition", "ch:mundell": "ch37_mundell", "ch:external": "ch05_external",
         "ch:moderation": "ch62_moderation", "ch:gfc": "ch64_gfc", "ch:planned": "ch43_planned",
         "ch:heterogeneity": "ch71_heterogeneity", "ch:prices": "ch03_prices", "ch:accounts": "ch02_accounts",
         "ch:depressionworld": "ch29_depressionworld", "ch:inflation21": "ch74_inflation21",
         "ch:datareliability": "ch81_datareliability", "ch:longarcs": "ch83_longarcs"}
# the chapters that point here
POINTERS = ("ch05_external", "ch37_mundell", "ch42_eastasia", "ch43_planned", "ch59_transition", "ch71_heterogeneity",
            "ch81_datareliability", "ch83_longarcs", "parts")
# the persons of this chapter with their dates: their first mention (as a person) gives them
PERSONS = (("易纲", "易纲（1958 年生）"), ("张晓慧", "张晓慧（生卒年未详）"), ("温家宝", "温家宝（1942 年生）"),
           ("蓝佛安", "蓝佛安（生卒年未详）"), ("李克强", "李克强（1955—2023）"))


def book(F, Q):
    """Life dates and what other chapters tell."""
    t = tex_text()
    has("loc_yi", "Yi, Gang, 1958-"), has("loc_wen", "Wen, Jiabao, 1942-"), has("loc_li", "Li, Keqiang, 1955-2023")
    for here, ch, there_ in EVENTS:
        assert here in t, here
        assert there_ in chapter(ch), (ch, there_)
    assert chapter("ch71_heterogeneity").rstrip().endswith(GUIDE)
    named = set(re.findall(r"\\chref\{(ch:[^}]+)\}", t)) | set(re.findall(r"\\nameref\{(ch:[^}]+)\}", t))
    assert named == set(LATER), sorted(named ^ set(LATER))
    for label, ch in LATER.items():
        assert f"\\label{{{label}}}" in (ROOT / "zh" / f"{ch}.tex").read_text(encoding="utf-8"), (label, ch)
    for ch in POINTERS:
        assert re.search(r"\\(?:chref|ref|nameref)\{ch:chinacredit\}", chapter(ch)), ch
    body = t[t.index("\\end{chapterguide}"):]
    for name, words in PERSONS:
        assert body.count(words) == 1, name
        first = re.search(name, body).start()
        assert first == body.index(words) + words.index(name), name          # the first mention gives the dates
    # the two persons the authority file does not hold are said so in the 史料说明
    say("张晓慧与蓝佛安在国会图书馆的规范档里查不到，生卒年未详")
    print(f"ok {len(EVENTS)} statements of other chapters, {len(LATER)} other chapters named, {len(POINTERS)} chapters "
          f"point here, {len(PERSONS)} persons first named with their dates")


# the bibliography item of each document of the snapshot
ITEM_OF = {"brief15_72": "brief2015", "pbc05_72": "pbc2005", "pbcpar_72": "pbc2015", "cm16_72": "chinamoney2016",
           "mpr15_72": "mpr2015", "xh08_72": "xinhua2008", "bhs16_72": "bhs2016", "cchs19_72": "cchs2019",
           "fhs19_72": "fhs2019", "nbsppi_72": "nbsppi2026", "nbscpi_72": "nbscpi2026", "nbs1609_72": "nbs2016sep",
           "nbs16_72": "nbs2016y", "nbs2603_72": "nbs2026apr", "nbs25_72": "nbs2026jan", "mof21_72": "mofcn2022",
           "mof25_72": "mofcn2026", "mof24_72": "mofcn2024", "loc_yigang72": "loc72", "loc_wen72": "loc72",
           "loc_li72": "loc72"}
OWN = set(ITEM_OF.values())
# the works of other chapters' blocks this chapter cites
OTHERS = {"bis2026", "wdi2026"}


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
    head = {"mpr15_72": "封面（PDF 第 1 页）与", "fhs19_72": "摘要（PDF 第 2 页）与"}.get(src, "")
    return (f"{head}第 {pages(src, r'p\. (\d+) \(PDF p\. \d+\)')} 页（PDF 第 {pages(src, r'p. \d+ \(PDF p. (\d+)\)')} 页；"
            f"印刷页码 = PDF 页码 {'+' if off >= 0 else '−'} {abs(off)}）")


@lru_cache(maxsize=None)
def block() -> tuple[str, dict[str, str], dict[str, str]]:
    """The bibliography block of Chapter 72, its items and all items of the bibliography."""
    bib = (ROOT / "references_zh.tex").read_text(encoding="utf-8")
    start = bib.index("% ---- 第 72 章")
    following = re.search(r"^% ---- 第 \d+ 章", bib[start + 1:], re.MULTILINE)
    end = start + 1 + following.start() if following else bib.index("\\end{thebibliography}")
    text = bib[start:end]
    assert bib.index("% ---- 第 71 章") < start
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
    for words in ("SAFE's legal statement allows only licensed non-commercial reprinting",
                  "no SAFE file is part of this repository", "Articles in copyright, read to verify",
                  "No figure, chart or table of any source is reproduced",
                  "No row quotes an e-mail address, a telephone number",
                  "the footnote of Fernald, Hsu and Spiegel (thanks and e-mails, PDF p. 2)",
                  "the Conflict of Interest Disclosure of Chen, Chen, Hsieh and Song (PDF p. 1)",
                  "the ACKNOWLEDGMENTS of Bai, Hsieh and Song (PDF p. 35)"):
        assert words in lic, words
    assert "@" not in str(m)
    assert "The general discussions of the two Brookings Papers are the editors' reported summaries" in m["notes"]
    text, items, allitems = block()
    assert FETCH in unescape(text) and FETCH_BIS in unescape(text)
    assert "chinacredit\\_facts" in text
    assert f"共 {len(items)} 条" in text
    assert set(items) == OWN, sorted(set(items) ^ OWN)
    for key in OWN - {"loc72"}:
        if key.startswith(("bhs", "cchs", "fhs")):
            assert "正文里的中文是本书的翻译" in items[key], key
    # every document is named by its URL and SHA-256
    for key, s in m["sources"].items():
        body = allitems[ITEM_OF[key]]
        assert unescape(s["url"]) in unescape(body), key
        assert s["sha256"] in body, key
    # the pages of each PDF, as the snapshot's rows have them
    for src in OFFSETS:
        want = page_list(src)
        assert want in allitems[ITEM_OF[src]], (src, want)
    # SAFE's page is not distributed
    assert "页面不随本书分发" in items["brief2015"] or "不随本书分发" in items["brief2015"]
    # the other chapters' items say what this chapter uses
    for item in OTHERS:
        assert "第 72 章另用" in allitems[item], item
    for words in ("bis\\_china\\_credit.csv", "bis\\_china\\_spp.csv", "bis\\_cny\\_daily.csv", "WS\\_SPP",
                  "2026 年 12 月 17 日下载"):
        assert words in allitems["bis2026"], words
    for name in ("bis_china_credit", "bis_china_spp", "bis_cny_daily"):
        notes = load_snapshot(name)[1]["notes"]
        for sha in re.findall(r"\b[0-9a-f]{64}\b", notes):
            assert sha in allitems["bis2026"], (name, sha)
    assert "FP.CPI.TOTL" in allitems["wdi2026"]
    cited = {k.strip() for c in re.findall(r"\\cite\{([^}]+)\}", tex_text()) for k in c.split(",")}
    assert cited <= set(allitems), sorted(cited - set(allitems))
    own = set(items)
    others = cited - own
    assert others == OTHERS, sorted(others ^ OTHERS)
    assert own <= cited, sorted(own - cited)
    print(f"ok {len(cited)} works cited, {len(items)} in the bibliography block of Chapter 72")


MARKERS = {"本书的解读": 44, "本书的计算": 17, "本书的概括": 12, "本书的设定": 1, "本书的核对": 9}
KEY_TERMS = (("中间价", "central parity"), ("经常项目可兑换", "current account convertibility"),
             ("地方政府融资平台", "local financing vehicles，LFV"), ("隐性债务", "hidden debt"),
             ("工业生产者出厂价格指数", "Producer Price Index，PPI"))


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
    # pointers to other chapters only as "X 是\chref{…}的题目" or "\chref{…}讲过"
    for m_ in re.finditer(r"\\chref\{[^}]+\}", main_):
        after = main_[m_.end():m_.end() + 8]
        before = main_[max(0, m_.start() - 12):m_.start()]
        ok = (after.startswith("讲过") or after.startswith("的") or after.startswith("讲的") or after.startswith("\\enspace")
              or before.endswith("按") or "是" in before[-2:])
        assert ok, main_[max(0, m_.start() - 20):m_.end() + 12]
    # documents are not the subjects of sentences: the author is named
    for bad in ("报告说", "演讲说", "演说说", "论文说", "书里说", "表说", "表注说", "注说", "网页说", "备忘录说", "新闻稿说",
                "记录说", "讲话说", "摘要说", "讲稿说", "综述说", "文档说", "工作簿说", "脚注说", "手册说", "声明说",
                "信说", "评述说", "公报说", "序言说", "法令说", "决定说", "通知说", "文章说", "统计说", "计划说",
                "数据显示", "调查显示", "正文说", "演讲里写", "条约说", "年报说", "报告提出", "法令要求", "报告用",
                "大事记说", "幻灯片说", "演示文稿说", "证词说", "数据就是", "方案说", "要旨说", "调查说", "年表说",
                "指引说", "专栏说", "工作论文说", "稿子说", "辞说", "纪要说", "评估说", "检讨说", "问答说", "勘误说",
                "图注说", "回应说", "评论说明", "表里说", "判决说", "裁决说", "记者会说", "模型显示", "博客说",
                "工作簿给", "论文估计", "图显示", "统计量表明", "数据表明", "实录说", "公告说", "文件说", "电讯说",
                "解读说", "附注说"):
        assert bad not in t, bad
    # the book does not invent a reply for either side of a debate
    for bad in ("的一方可以说", "一方可以回应", "可以这样回应"):
        assert bad not in t, bad
    frame = re.compile(r"按[^，。；“”]{0,40}?的(?:说法|转述|解释|估计|叙述|描述|判断|概括|统计|数|记录|计算|整理|表|指数|数据库|定义|分类|综述|数据|区分|说明|模型|汇率|大事记|写法|日平均|月平均|口径|资产负债表|年表|模拟|设定|参数|预计|月度数据|整数|序列|工作簿|名义 GDP|日数据|审计|月度指数|数字|CPI 指数)")
    for s in re.split(r"(?<=[。？！])|\n", re.sub(r"“[^”]*”", "“”", main_)):
        assert len(frame.findall(s)) <= 1, s
    # the two debates are left open, each side with its own reply
    part = main_[main_.index("\\section{争论}"):main_.index("\\section{今天还剩什么}")]
    debates = re.split(r"\\subsubsection\{[^}]*\}", part)[1:]
    assert len(debates) == 2
    for d in debates:
        assert re.search(r"至今没有定论。\s*$", d.rstrip()), d[-120:]
        assert "各有回应" in d
    # the general discussions are reported speech: marked where they are used
    assert t.count("据纪要的转述") == 3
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
    assert t.count("\\begin{deeper}[史料说明]") == 1 and t.count("\\begin{deeper}") == 1
    assert t.count("\\begin{keyeq}") == 1 and t.count("\\begin{equation}") == 0 and t.count("\\begin{align}") == 0
    assert t.count("\\begin{example}") == 2 and t.count("\\fig{") == 2 and t.count("\\begin{table}") == 0
    for label in ("fig:chn_credit", "fig:chn_fx"):
        assert f"{{{label}}}" in t and f"\\figref{{{label}}}" in t, label
    for label in ("ex:chinacredit-parity", "ex:chinacredit-debt"):
        assert f"\\label{{{label}}}" in t, label
    assert "\\exref{ex:chinacredit-debt}" in t
    assert "\\eqref{eq:chinacredit-band}" in t and "\\label{eq:chinacredit-band}" in t
    # the case box is outside the US and the UK
    case = t[t.index("\\begin{case}"):t.index("\\end{case}")]
    assert "中国" in case[:40]
    # the key terms are bold with their English name at first use (headings and the guide aside)
    body = t[t.index("\\end{chapterguide}"):]
    body = re.sub(r"\\(?:sub)*section\{[^}]*\}", lambda m_: " " * len(m_.group(0)), body)
    for term, en in KEY_TERMS:
        bold = f"\\textbf{{{term}}}（{en}）"
        assert t.count(bold) == 1, bold
        assert body.index(term) == body.index(bold) + len("\\textbf{"), term
    # the colours of the captions (STYLE §7)
    for words in ("琥珀色虚线", "朱红色", "橙色", "浅蓝色细线"):
        assert words in t, words
    print("ok " + "，".join(f"{w_} {t.count(w_)}" for w_ in MARKERS))


def main() -> None:
    df = _rows()
    F, Y, Q = facts(), years(), quotes()
    Y_.update(Y)
    check_readings(df)
    check_text(df)
    check_data()
    example_parity(F)
    example_debt(F)
    for part in (guide, opening, world, stimulus, trilemma, property_, debtcase, data_section, debate, sources_box,
                 legacy, takeaways, ending, headings):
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
