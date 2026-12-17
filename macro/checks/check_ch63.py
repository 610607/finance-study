"""Chapter 63 (另一条线：明斯基、存量–流量一致模型与 MMT): every number and every quotation in zh/ch63_minsky.tex.

    python3 checks/check_ch63.py

Inputs:
  minsky_facts                  quotations of the chapter's sources with their page: Minsky (1992), Godley (1999) and
                                its page, Godley and Lavoie (2007), Wray (1998) and its page, Tymoigne and Wray (2013),
                                Wray and others (2018), Galasso and Ravallion (2003), the Clark Center's survey of 13
                                March 2019, Drumetz and Pfister (2021), the Senate hearing of 26 February 2019, the Bank
                                of Japan's summary of Kuroda's press conference of 25 April 2019, the Library of
                                Congress's records of Godley, Powell and Kuroda. data/fetch/verify_web_quotes.py checks
                                the quotations; data/fetch/minsky63.py fetches the documents and checks each quotation
                                on its page
  bea_nipa_annual               the BEA's annual national accounts (Chapter 2): net lending by sector, real GDP
  boj_jgb_holders               the Bank of Japan's flow of funds (Chapter 1): the Bank's share of the JGBs
  mof_jgb_curves                the Ministry of Finance's JGB yields (Chapter 1): the 1- and 10-year yields
  REUSED                        Modigliani (Chapter 50), Stock and Watson (Chapter 62), checked by the scripts of their
                                chapters
  zh/...                        the statements of other chapters that this chapter repeats (EVENTS); the chapters that
                                point here (POINTERS)

This script

1. reads the numbers of every row of minsky_facts from its quotation by the rules of READINGS and compares them with
   the value column;
2. finds every “…” of the text among the renderings of TRANSLATIONS, and the words of the source each one renders
   (KEYWORDS) in the rows; the quotations stay short;
3. checks each number of the text with said(): the phrase is in the text and each number is the value of a row, a
   result of the book's models or of its measures on the data; every Arabic number of the text must lie in a phrase
   said() read (coverage()); every chain a = b of plain arithmetic in the text's math holds (arithmetic());
4. checks Minsky's example (the debt recursion, its threshold by SciPy's brentq), Godley and Lavoie's stock-flow
   consistent model (a period-by-period simulation with NumPy: the accounts close in every period, the steady states
   reproduce their Table 2, the closed form of the steady-state debt ratio agrees, the transition after the rise of the
   interest rate), the data of the figures (figsrc/fig_ch63.py imports them from here), the life dates, what other
   chapters tell, the licences and the bibliography block;
5. lists the rows no "% 据:" anchor of the text names (common.anchors).

Set CH63_TEX to a scratch copy of the chapter to run the checks on it (mutation tests).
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

TEX = Path(os.environ.get("CH63_TEX", ROOT / "zh" / "ch63_minsky.tex"))    # a scratch copy for mutation tests
GUIDE = "稳定本身为什么会孕育不稳定？"
NEXT = "一个住房市场的问题，怎样演变成全球金融体系的挤兑？"           # Chapter 64's guide question
FETCH = "data/fetch/minsky63.py"
SNAP = "minsky_facts"
# the rows of other snapshots this chapter relies on, with the script that fetches each snapshot
REUSED = {"budget_facts": ("data/fetch/budget50.py", ("mo_independent", "mo_crowd", "mo_slack", "mo_cyclical")),
          "moderation_facts": ("data/fetch/moderation62.py", ("sw_temp", "sw_again"))}
# the data snapshots of other chapters, with their scripts
DATA = {"bea_nipa_annual": "data/fetch/bea_nipa_annual.py", "boj_jgb_holders": "data/fetch/boj_jgb_holders.py",
        "mof_jgb_curves": "data/fetch/mof_jgb.py"}


# ---------------------------------------------------------------------------------------------------
# Loaders
@lru_cache(maxsize=None)
def _own() -> pd.DataFrame:
    df, m = load_snapshot(SNAP, dtype=str, keep_default_na=False)
    assert 63 in m["used_in"] and m["fetch"] == FETCH
    assert df["id"].is_unique
    return df


@lru_cache(maxsize=None)
def _rows() -> pd.DataFrame:
    """The rows of minsky_facts and the rows of other snapshots that the chapter relies on."""
    parts = [_own().assign(snapshot=SNAP)]
    for name, (fetch, ids) in REUSED.items():
        df, m = load_snapshot(name, dtype=str, keep_default_na=False)
        assert 63 in m["used_in"] and m["fetch"].startswith(fetch), name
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


# ---------------------------------------------------------------------------------------------------
# The data
def data(name: str, **kw) -> pd.DataFrame:
    df, m = load_snapshot(name, **kw)
    assert 63 in m["used_in"] and m["fetch"] == DATA[name], name
    return df


@lru_cache(maxsize=None)
def bea() -> pd.DataFrame:
    return data("bea_nipa_annual").set_index("year")


@lru_cache(maxsize=None)
def balances() -> pd.DataFrame:
    """Net lending (+) or borrowing (-) by sector, per cent of GDP, as in Chapter 2: the rest of the world is minus the
    nation."""
    x = bea().loc[1960:]
    return pd.DataFrame({"private": 100 * x.net_lending_private / x.gdp,
                         "government": 100 * x.net_lending_government / x.gdp,
                         "rest_of_world": -100 * x.net_lending_nation / x.gdp})


def bal(sector: str, year: int) -> float:
    return float(balances().loc[year, sector])


def growth(year: int) -> float:
    """The growth of real GDP (chained 2017 dollars), per cent."""
    g = bea().gdp_real_2017
    return 100 * (float(g[year]) / float(g[year - 1]) - 1)


@lru_cache(maxsize=None)
def boj_share() -> pd.Series:
    """The Bank of Japan's share of central government securities and FILP bonds at market value, per cent."""
    df = data("boj_jgb_holders")
    s = df[(df.panel == "jgb") & (df.unit == "share_pct")].set_index("month")["central_bank"]
    return s.astype(float)


@lru_cache(maxsize=None)
def jgb10() -> pd.Series:
    return data("mof_jgb_curves").set_index("date")["10Y"]


@lru_cache(maxsize=None)
def jgb1() -> pd.Series:
    return data("mof_jgb_curves").set_index("date")["1Y"]


# ---------------------------------------------------------------------------------------------------
# 1. Readings of the quotations
SMALL = {"thirty": 30, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
         "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "fourteen": 14, "fifteen": 15, "twenty": 20, "sixty": 60,
         "zero": 0}


def cardinal(s: str) -> float:
    """An English cardinal: 'three', 'thirty-one'."""
    return float(sum(SMALL.get(w, 0) for w in s.lower().replace("-", " ").split()))


def figure(s: str) -> float:
    """'1,295,000', '.93', '-0.4', '−5.0' and full-width digits."""
    return float(unicodedata.normalize("NFKC", s).replace(",", "").replace("−", "-"))


HOW = {"num": figure, "card": cardinal}
# id -> [(phrase, how)], in order. A phrase 'context|word' is searched from the end of the previous match and read from
# `word`. The rows that READINGS does not name read nothing.
READINGS: dict[str, list[tuple[str, str]]] = {
    'ps_budget': [('averages |1.53', 'num'), ('(|2018', 'num'), ('and |1.13', 'num'), ('five years (|2023', 'num')],
    'gr_without': [('May |2002', 'num'), ('October |2002', 'num')],
    'loc_hart': [('Oct. |1948', 'num')],
    'mn_date': [('No. |74', 'num'), ('May |1992', 'num')],
    'mn_handbook': [('Aldershot, |1993', 'num')],
    'mn_levy': [('in |1986', 'num')],
    'mn_downside': [('the |1929', 'num'), ('-|1933', 'num')],
    'mn_kalecki': [('Kalecki (|1965', 'num'), ('Levy (|1983', 'num')],
    'mn_three': [('|Three', 'card')],
    'gd_copyright': [('© |1999', 'num')],
    'gd_expanding': [('nearly |eight', 'card')],
    'gd_restrictive': [('last |seven', 'card')],
    'gd_seven': [('with |seven', 'card'), ('(|1', 'num'), ('(|2', 'num'), ('(|3', 'num'), ('(|4', 'num'), ('(|5', 'num'), ('(|6', 'num'), ('(|7', 'num')],
    'gd_sum': [('these |three', 'card'), ('sum to |zero', 'card')],
    'gd_record_gov': [('surplus (|2.2', 'num'), ('of |1999', 'num')],
    'gd_record_priv': [('deficit (|5.2', 'num'), ('of |1999', 'num')],
    'gdpg_date': [('January |01', 'num'), (', |1999', 'num')],
    'gl_date': [('No. |494', 'num'), ('April |2007', 'num')],
    'gl_copyright': [('Institute |2007', 'num')],
    'gl_matrix': [('sum to |zero', 'card')],
    'gl_growth': [('at |2.5', 'num')],
    'gl_base': [('rate (|25', 'num'), ('rate (|2', 'num')],
    'gl_base_r': [('interest (|3', 'num')],
    'gl_259': [('reach |25.9', 'num')],
    'gl_mustrun': [('must be |1.8', 'num'), ('must be |0.6', 'num'), ('has to be |1.0', 'num')],
    'gl_params': [('gr = |2.5', 'num'), ('θ = |25', 'num'), ('α2 = |0.2', 'num'), ('α10 = |0.9', 'num'), ('ι = |.2', 'num')],
    'gl_t2_rr': [('rr |0.98', 'num'), (' |0.94', 'num'), (' |7.84', 'num')],
    'gl_t2_a1': [('α1 |0.88', 'num'), (' |0.88', 'num'), (' |0.74', 'num')],
    'gl_t2_g': [('G/Y |25.9', 'num'), (' |26.3', 'num'), (' |22.4', 'num')],
    'gl_t2_gT': [('gT/y |26.3', 'num'), (' |26.6', 'num'), (' |29.5', 'num')],
    'gl_t2_ty': [('T/Y |25.3', 'num'), (' |25.7', 'num'), (' |27.2', 'num')],
    'gl_t2_dgd': [('gd/y |1.0', 'num'), (' |1.0', 'num'), (' |2.3', 'num')],
    'gl_t2_gt': [('(GT/Y) |27.1', 'num'), (' |28.9', 'num'), (' |31.3', 'num')],
    'gl_t2_def': [('DEFICIT/Y |1.8', 'num'), (' |2.2', 'num'), (' |4.1', 'num')],
    'gl_t2_int': [('/Y |1.2', 'num'), (' |2.6', 'num'), (' |8.9', 'num')],
    'gl_t2_ps': [('surplus/Y |-0.6', 'num'), (' |0.4', 'num'), (' |4.8', 'num')],
    'gl_t2_gdy': [('GD/Y |40.9', 'num'), (' |40.5', 'num'), (' |93.5', 'num')],
    'gl_t2_text': [('from |1.8', 'num'), ('to |2.2', 'num')],
    'gl_10': [('to |10', 'num'), ('rr to |7.84', 'num')],
    'gl_589': [('tax, |5.89', 'num')],
    'gl_25': [('at |2.5', 'num')],
    'gl_48': [('here |+4.8', 'num')],
    'wr_title': [('No. |252', 'num')],
    'wr_date': [('No. |252', 'num'), ('September |01', 'num'), (', |1998', 'num')],
    'tw_date': [('No. |778', 'num'), ('November |2013', 'num')],
    'tw_roots': [('significant |1960', 'num')],
    'tw_cantor': [('Parker |1995', 'num'), (', |3', 'num')],
    'ps_date': [('April |2018', 'num')],
    'ps_15': [('$|15', 'num')],
    'ps_15m': [('roughly |15', 'num')],
    'ps_560': [('$|560', 'num'), ('from |2020', 'num'), ('to |2027', 'num')],
    'ps_42': [('additional |4.2', 'num')],
    'ps_074': [('peaks at |0.74', 'num'), ('negligible |0.09', 'num')],
    'ps_10pct': [('absorb |15', 'num'), ('approximately |10', 'num')],
    'ps_4h': [('the |2001', 'num'), ('guaranteed |four', 'card')],
    'ps_2m': [('to |2', 'num'), ('(|5', 'num'), ('and |13', 'num')],
    'ps_six': [('in |six', 'card')],
    'gr_date': [('Paper |3165', 'num'), ('November |2003', 'num')],
    'gr_jan2002': [('January |2002', 'num'), ('of |2001', 'num')],
    'gr_2m': [('about |two', 'card'), ('late |2002', 'num')],
    'gr_poverty': [('from |37', 'num'), ('(October |2001', 'num'), ('to |58', 'num')],
    'gr_150': [('of |150', 'num'), ('in |2002', 'num')],
    'gr_eligible': [('than |18', 'num')],
    'gr_20h': [('do |20', 'num')],
    'gr_26_23': [('that |26', 'num'), ('while |23', 'num')],
    'gr_58': [('a |5.8', 'num'), ('of |2.5', 'num')],
    'gr_78': [('that |78', 'num'), ('(|20', 'num')],
    'gr_25': [('about |2.5', 'num')],
    'ig_date': [('March |13', 'num'), (', |2019', 'num')],
    'ig_38': [('our |42', 'num'), ('experts, |38', 'num')],
    'ig_counts_a': [('only |1', 'num'), ('opinion, |15', 'num'), ('and |22', 'num')],
    'ig_counts_b': [('statement, |3', 'num'), ('opinion, |11', 'num'), ('and |24', 'num')],
    'ig_copyright': [('© |2026', 'num')],
    'bf_date': [('September |2021', 'num'), ('WP #|833', 'num')],
    'bf_agent': [('2020, page |28', 'num')],
    'bf_kelton': [('to |100', 'num'), ('pages |93', 'num'), ('-|94', 'num')],
    'pw_date': [('FEBUARY |26', 'num'), (', |2019', 'num')],
    'pw_hrg': [('Hrg. |116', 'num'), ('-|2', 'num')],
    'bj_head': [('要旨|2019', 'num'), ('年|4', 'num'), ('月|25', 'num'), ('約|65', 'num'), ('分|2019', 'num'), ('年|4', 'num'), ('月|26', 'num')],
    'bj_joint': [('、|2013', 'num'), ('年|1', 'num'), ('は|2', 'num')],
    'loc_godley_b': [('|1926', 'num'), ('-|09', 'num'), ('-|02', 'num')],
    'loc_godley_d': [('|2010', 'num'), ('-|05', 'num'), ('-|13', 'num')],
    'loc_powell': [('H., |1953', 'num')],
    'loc_kuroda': [('Haruhiko, |1944', 'num')],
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


N_QUOTED = 84
# printed page = PDF page + offset
OFFSETS = {"min92_63": -1, "god99_63": 0, "gl07_63": 0, "tw13_63": -1, "pse18_63": -4, "gr03_63": 0, "bdf21_63": -3}
FRONT = {("min92_63", 1): "cover", ("god99_63", 2): "inside cover", ("gl07_63", 1): "cover", ("tw13_63", 1): "cover",
         ("pse18_63", 1): "cover", ("gr03_63", 1): "first page", ("bdf21_63", 1): "abstract, p. i",
         ("bdf21_63", 2): "p. ii"}
FRONT_ZH = {"cover": "封面", "inside cover": "封二", "first page": "首页", "abstract, p. i": "第 i 页的摘要",
            "p. ii": "第 ii 页"}
UNNUMBERED = ("wray98_63",)                                    # no printed page numbers: 'PDF p. N'
WEB = ("godpg_63", "wray98pg_63", "igm19_63", "pow19_63", "boj19_63")
RECORDS = ("loc_godley63", "loc_powell63", "loc_kuroda63", "loc_hart63")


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
    assert "English cardinals as numbers" in notes and "pdftotext -raw" in notes
    assert set(src) == set(df["file"]), sorted(set(src) ^ set(df["file"]))
    # printed pages against PDF pages; the web pages and the records
    for r in df.itertuples():
        fmt = src[r.file]["format"]
        if r.file in WEB:
            assert r.juan == "web page" and fmt == "html", (r.id, r.juan)
            continue
        if r.file in RECORDS:
            assert r.juan == "authority record" and fmt == "json", (r.id, r.juan)
            continue
        assert fmt == ("image" if r.file == "god99_63" else "pdf"), r.id
        if r.file in UNNUMBERED:
            assert re.fullmatch(r"PDF p\. \d+", r.juan), (r.id, r.juan)
            continue
        g = re.fullmatch(r"p\. (\d+) \(PDF p\. (\d+)\)", r.juan)
        if g:
            assert int(g.group(1)) == int(g.group(2)) + OFFSETS[r.file], (r.id, r.juan)
            continue
        g = re.fullmatch(r"(.+) \(PDF p\. (\d+)\)", r.juan)
        assert g and FRONT[(r.file, int(g.group(2)))] == g.group(1), (r.id, r.juan)
    # the versions
    for key in ("min92_63", "gl07_63", "wray98_63", "tw13_63", "pse18_63"):
        assert "a publication of the Levy Economics Institute of Bard College" in version(key), key
    assert "Working Paper No. 74" in version("min92_63") and "May 1992" in version("min92_63")
    assert "printed page = PDF page - 1" in version("min92_63")
    assert "Special Report" in version("god99_63") and "pdftotext -raw" in version("god99_63")
    assert "Working Paper No. 494" in version("gl07_63") and "April 2007" in version("gl07_63")
    assert "no printed page numbers" in version("wray98_63") and "row wr_date" in version("wray98_63")
    assert "Working Paper No. 778" in version("tw13_63") and "November 2013" in version("tw13_63")
    assert "April 2018" in version("pse18_63") and "printed page = PDF page - 4" in version("pse18_63")
    assert "Working Paper 3165, November 2003" in version("gr03_63")
    assert "Working Paper 833, September 2021" in version("bdf21_63")
    assert "S. Hrg. 116-2" in version("pow19_63") and "a work of the United States government" in version("pow19_63")
    print(f"ok {len(df)} rows; {len(READINGS)} read by rules")


# ---------------------------------------------------------------------------------------------------
# 2. The quotations of the text: each “…” is a rendering of words of rows
TRANSLATIONS = {
    "最后的花钱者": ("gd_lastresort",),
    "货币": ("mn_money",),
    "需要": ("wr_need",),
    "缓冲存货": ("wr_buffer",),
    "后备军": ("wr_buffer",),
    "清偿": ("bf_kelton",),
    "财政代理人": ("bf_agent",),
    "神话": ("bf_agent",),
}
# the words of the source each rendering renders, in the quotation
KEYWORDS = {
    "gd_lastresort": ["spender of last resort"],
    "mn_money": ["\"money\" item"],
    "wr_need": ["\"need\""],
    "wr_buffer": ["\"buffer stock\"", "\"reserve army\""],
    "bf_kelton": ["retired"],
    "bf_agent": ["\"the government's fiscal agent\"", "\"a myth\""],
}


def tex_text() -> str:
    return "\n".join(l for l in TEX.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("%"))


def text_quotations() -> list[str]:
    """The “…” of the text; the chapter's question is in the guide and closes the opening (checked by opening())."""
    t = tex_text().rstrip()
    assert t.endswith(NEXT), "the last words are not Chapter 64's question"
    assert t.count(GUIDE) == 2, "the question is not in the guide and the opening"
    return re.findall(r"“([^”]*)”", t.replace(GUIDE, ""))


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
    # the only book title is Keynes's General Theory
    assert set(re.findall(r"《[^》]*》", t)) == {"《通论》"}
    for para in t.split("\n"):
        assert len(re.findall(r"“[^”]*”", para)) <= 2, para[:60]
    print(f"ok {n} quotations of the text found in the snapshots ({len(used)} distinct)")


# ---------------------------------------------------------------------------------------------------
# 3. Numbers: said() and the parts of the text it does not read
AMOUNT = re.compile(r"(\d[\d,]*(?:\.\d+)?)")
# what is not a number of the story: labels, citations, cross-references, the key equations (models() reads them), the
# sub- and superscripts of the math
MASKS = [re.compile(r"\\begin\{keyeq\}.*?\\end\{keyeq\}", re.DOTALL),
         re.compile(r"\\(?:label|cite|chref|secref|figref|tabref|exref|eqref|ref|nameref|url|fig)\{[^}]*\}"),
         re.compile(r"_\{[^}]*\}|_\d"),
         re.compile(r"\^\{[^}]*\}|\^\d"),
         re.compile(r"\{(?:fig|tab):[^}]*\}"),
         re.compile(r"\\alpha_\{?\d+\}?")]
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
                decimals = (len(g.group(1) or "") + (2 if g.group(2) else 0)) if g else 0
                tol = 0.5 * 10 ** -decimals + 1e-9
                assert abs(v1 - v2) <= tol, m.group(1)
            n += 1
    print(f"ok {n} chains of plain arithmetic in the math")


# ---------------------------------------------------------------------------------------------------
# 4. The models
# 4a. Minsky's three classes: debt D, cash flow F, principal due a·D, interest i
EQ_CLASSES = ("\\text{对冲：}F\\ge(i+a)D,\\qquad\\text{投机：}iD\\le F<(i+a)D,\\qquad\\text{庞氏：}F<iD;\\\\\n"
              "D_t=(1+i)D_{t-1}-F .\n\\end{gathered}\\label{eq:minsky-classes}")
D0, F0, A_DUE = 100.0, 10.0, 0.04
RATES = (0.04, 0.08, 0.12)
YEARS = 10
F_SELF = 6.0


def klass(i: float, F: float = F0, D: float = D0, a: float = A_DUE) -> str:
    if F >= (i + a) * D:
        return "对冲"
    return "投机" if F >= i * D else "庞氏"


def debt_path(i: float, F: float = F0, D: float = D0, n: int = YEARS) -> np.ndarray:
    """D_0, ..., D_n by the recursion D_t = (1+i)D_{t-1} - F; checked against its closed form."""
    out = [D]
    for _ in range(n):
        out.append((1 + i) * out[-1] - F)
    out = np.array(out)
    closed = F / i + (D - F / i) * (1 + i) ** np.arange(n + 1)
    assert np.allclose(out, closed, rtol=0, atol=1e-9)
    return out


def threshold(F: float = F0, D: float = D0) -> float:
    """The rate at which the debt stays where it is, D_1 = D_0 (SciPy's brentq)."""
    return brentq(lambda i: debt_path(i, F, D, 1)[1] - D, 0.01, 1.0)


def minsky_model() -> None:
    say(EQ_CLASSES)
    assert [klass(i) for i in RATES] == ["对冲", "投机", "庞氏"]
    assert abs(threshold() - F0 / D0) < 1e-12
    paths = {i: debt_path(i) for i in RATES}
    assert paths[0.04][-1] < D0 < paths[0.08][0] + 1e-12 and paths[0.12][-1] > D0
    assert all(np.all(np.diff(paths[i]) < 0) for i in RATES if i < F0 / D0)
    assert np.all(np.diff(paths[0.12]) > 0)
    assert klass(0.04, F=F_SELF) == "投机" and np.all(np.diff(debt_path(0.04, F=F_SELF)) < 0)
    print("ok Minsky's example: " + ", ".join(f"{100 * i:g}% {klass(i)} {paths[i][-1]:.1f}" for i in RATES) +
          f"; threshold {100 * threshold():.1f}%; F = 6 at 4%: {klass(0.04, F=F_SELF)} {debt_path(0.04, F=F_SELF)[-1]:.1f}")


# 4b. Godley and Lavoie's model
EQ_SFC = ("y^{d}_t=y_t+r_tW_{t-1}-T_t,\\qquad x_t=\\alpha_{1}y^{d}_t+\\alpha_{2}W_{t-1},\\\\\n"
          "G_t=y_t-x_t,\\qquad B_t=(1+r_t)B_{t-1}+G_t-T_t .\n\\end{gathered}\\label{eq:minsky-sfc}")
EQ_DEBT = ("b=\\frac{(1-\\alpha_1)(1-\\theta)(1+g)}{g+\\alpha_2+(1-\\alpha_1)\\theta\\pi/(1+\\pi)-(1-\\alpha_1)(1-\\theta)r} ."
           "\\label{eq:minsky-debt}")
GR, THETA, ALPHA2, ALPHA10 = 0.025, 0.25, 0.2, 0.9
IOTA = 2.0                     # the table's numbers need ι = 2; its head prints .2 (the notes on sources)
BASE, MID, HIGH = (0.02, 0.03), (0.06, 0.07), (0.02, 0.10)      # (inflation, nominal rate)
N_SS = 400                     # periods to the steady state
N_TR = 60                      # periods of the transition


def step(state: tuple, i: float, pi: float, iota: float = IOTA) -> tuple[tuple, dict]:
    """One period of the model in Godley and Lavoie's notation (their equations (1)-(3), (A)-(B) and the government's
    accounts): y real output, p prices, v real wealth, gd real debt, V and GD nominal; rr the real rate (Fisher). The
    state is renormalized to y = p = 1 each period (the ratios are what the model determines)."""
    y, p, v, gd, V, GD, rr_prev = state
    # the balance sheet: the private sector's only asset is the government's debt. The accounts keep the two equal (the
    # assertions below check each period); carrying them separately would let a rounding error grow by (1 + rr)/(1 + gr)
    # a period, the instability of the self-check's second question
    gd, GD = v, V
    rr = (1 + i) / (1 + pi) - 1
    a1 = ALPHA10 - iota * rr_prev
    a3 = (1 - a1) / ALPHA2
    p1, y1 = p * (1 + pi), y * (1 + GR)
    Y = y1 * p1
    T = THETA * (Y + i * V)                       # taxes on factor income and interest receipts
    t = T / p1
    yd = y1 + rr * v - t                          # (1)
    v1 = v + ALPHA2 * (a3 * yd - v)               # (B): wealth adjusts to its desired ratio a3 of income
    x = yd - (v1 - v)
    g = y1 - x                                    # government expenditure fills the gap to full employment
    gT = g + rr * gd
    gd1 = gd + gT - t
    G = g * p1
    GT = G + i * GD
    DEF = GT - T
    GD1 = GD + DEF
    X = x * p1
    NAFA = (Y + i * V - T) - X                    # nominal private saving
    V1 = v1 * p1
    row = {"rr": rr, "a1": a1, "gy": g / y1, "gTy": gT / y1, "ty": t / y1, "dgdy": (gd1 - gd) / y1, "GTY": GT / Y,
           "DEFY": DEF / Y, "intY": i * GD / Y, "ps": (T - G) / Y, "gdy": gd1 / y1,
           "gap": (NAFA - DEF) / Y, "wealth_debt": (V1 - GD1) / Y, "real_nominal": (gd1 - GD1 / p1) / y1,
           "real_wealth_debt": (v1 - gd1) / y1}
    return (1.0, 1.0, v1 / y1, gd1 / y1, V1 / Y, GD1 / Y, rr), row


def run(i: float, pi: float, n: int, state: tuple | None = None, iota: float = IOTA) -> tuple[tuple, list[dict]]:
    state = state or (1.0, 1.0, 0.4, 0.4, 0.4, 0.4, (1 + i) / (1 + pi) - 1)
    rows = []
    for _ in range(n):
        state, row = step(state, i, pi, iota)
        rows.append(row)
    return state, rows


@lru_cache(maxsize=None)
def steady(pi: float, i: float, iota: float = IOTA) -> dict:
    state, rows = run(i, pi, N_SS, iota=iota)
    last, prev = rows[-1], rows[-2]
    assert all(abs(last[k] - prev[k]) < 1e-12 for k in ("gy", "gdy", "dgdy", "a1")), "not yet steady"
    assert max(abs(r["gap"]) for r in rows) < 1e-12                       # private saving = deficit, every period
    assert max(abs(r["wealth_debt"]) for r in rows) < 1e-12               # V = GD
    assert max(abs(r["real_nominal"]) for r in rows) < 1e-12              # the real and nominal debts agree
    assert max(abs(r["real_wealth_debt"]) for r in rows) < 1e-12          # v = gd
    return last


def debt_ratio(pi: float, i: float, iota: float = IOTA) -> float:
    """Godley and Lavoie's closed form of the steady-state gd/y (the chapter's equation eq:minsky-debt)."""
    r = (1 + i) / (1 + pi) - 1
    a1 = ALPHA10 - iota * r
    num = (1 - a1) * (1 - THETA) * (1 + GR)
    den = GR + ALPHA2 + (1 - a1) * THETA * pi / (1 + pi) - (1 - a1) * (1 - THETA) * r
    return num / den


@lru_cache(maxsize=None)
def transition() -> list[dict]:
    """From the base run's steady state the nominal rate is raised to 10% (period 0 is the year of the rise)."""
    state, _ = run(BASE[1], BASE[0], N_SS)
    _, rows = run(HIGH[1], HIGH[0], N_TR, state=state)
    for k in ("gap", "wealth_debt", "real_nominal", "real_wealth_debt"):
        assert max(abs(r[k]) for r in rows) < 1e-12, k
    return rows


TABLE2 = {"rr": "gl_t2_rr", "a1": "gl_t2_a1", "gy": "gl_t2_g", "gTy": "gl_t2_gT", "ty": "gl_t2_ty",
          "dgdy": "gl_t2_dgd", "GTY": "gl_t2_gt", "DEFY": "gl_t2_def", "intY": "gl_t2_int", "ps": "gl_t2_ps",
          "gdy": "gl_t2_gdy"}


def sfc_model(F) -> None:
    say(EQ_SFC, EQ_DEBT)
    assert F["gl_params"][:4] == [100 * GR, 100 * THETA, ALPHA2, ALPHA10]
    assert F["gl_params"][4] == IOTA / 10                                  # the misprint of the table's head
    cols = {0: steady(*BASE), 1: steady(*MID), 2: steady(*HIGH)}
    # the first and the last column of Table 2 are reproduced to their printed decimals
    for k, rid in TABLE2.items():
        for c in (0, 2):
            v = cols[c][k] * (1 if k == "a1" else 100)
            want = F[rid][c]
            # the primary surplus of the last column is 4.87; the table and the text print 4.8 (cut, not rounded)
            cut = k == "ps" and c == 2
            if cut:
                assert want <= v < want + 0.1 and round(v, 1) != want, v
                continue
            quoted(f"Table 2, {k}, column {c + 1}", v, want, tol=0.5 * 10 ** -(2 if k in ("rr", "a1") else 1) + 1e-9)
    # the middle column: every number but the deficit and the primary surplus
    for k, rid in TABLE2.items():
        v = cols[1][k] * (1 if k == "a1" else 100)
        ok = abs(v - F[rid][1]) <= 0.5 * 10 ** -(2 if k in ("rr", "a1") else 1) + 1e-9
        assert ok == (k not in ("DEFY", "ps")), (k, v, F[rid][1])
    assert abs(F["gl_t2_gt"][1] - F["gl_t2_ty"][1] - F["gl_t2_def"][1]) > 0.5              # 28.9 - 25.7 is not 2.2
    # the closed form agrees with the simulation
    for c, (pi, i) in enumerate((BASE, MID, HIGH)):
        assert abs(debt_ratio(pi, i) - cols[c]["gdy"]) < 1e-9, c
    # with ι = .2 the base α1 is 0.898
    assert abs(steady(*BASE, iota=0.2)["a1"] - 0.898) < 5e-4
    tr = transition()
    assert tr[0]["gy"] < cols[0]["gy"] and tr[1]["gy"] == max(r["gy"] for r in tr)        # the jump is in period 1
    assert all(tr[k]["dgdy"] > tr[k + 1]["dgdy"] for k in range(1, N_TR - 1))             # then falls every year
    assert abs(tr[-1]["gdy"] - cols[2]["gdy"]) < 1e-3
    print(f"ok the SFC model: gd/y {100 * cols[0]['gdy']:.2f}, {100 * cols[1]['gdy']:.2f}, {100 * cols[2]['gdy']:.2f}; "
          f"transition Δgd/y {100 * tr[1]['dgdy']:.2f} → {100 * tr[20]['dgdy']:.2f}; g/y {100 * tr[1]['gy']:.2f}")


def self_gap() -> tuple[float, float]:
    """The self-check: real wealth exceeds the real debt by 1 at the start; one period of the real accounts in levels
    (no renormalization). Returns (saving - deficit, r · 1) and the growth factor of the difference."""
    pi, i = BASE
    rr = (1 + i) / (1 + pi) - 1
    y, v, b = 1.0, 41.0, 40.0
    diffs, gaps = [v - b], []
    for _ in range(5):
        y1 = y * (1 + GR)
        t = THETA * (y1 + i * v / (1 + pi))                # real taxes on output and on the nominal interest
        yd = y1 + rr * v - t
        a1 = ALPHA10 - IOTA * rr
        x = a1 * yd + ALPHA2 * v
        G = y1 - x
        saving, deficit = yd - x, G + rr * b - t
        gaps.append((saving - deficit) - rr * diffs[-1])
        v, b, y = v + saving, (1 + rr) * b + G - t, y1
        diffs.append(v - b)
    assert max(abs(g_) for g_ in gaps) < 1e-12
    factors = [d1 / d0 for d0, d1 in zip(diffs, diffs[1:])]
    assert all(abs(f - (1 + rr)) < 1e-12 for f in factors)
    return rr, factors[0]


# ---------------------------------------------------------------------------------------------------
# 5. The text, section by section
def guide(F, Y, Q):
    said("构造一个存量–流量一致模型（Godley \\& Lavoie 2007）", Y["gl_date"])
    assert "\\guidequestion{" + GUIDE in tex_text()


def opening(F, Y, Q):
    has("gd_expanding", "nearly eight years", "the budget is in surplus")
    said("1999 年，美国的扩张已近八年", F["gd_copyright"][0])
    said("戈德利（Wynne Godley，1926—2010）", F["loc_godley_b"][0], F["loc_godley_d"][0])
    assert F["gd_restrictive"] == [7]
    has("gd_unprecedented", "unprecedented scale")
    p, g = F["gd_record_priv"], F["gd_record_gov"]
    assert p[1] == g[1] == 1999
    said("1999 年第一季度，私人部门的赤字是 GDP 的 5.2\\%，政府的盈余是 GDP 的 2.2\\%，都创了纪录", p[1], p[0], g[0])
    has("gd_revert", "severe and unusually protracted recession")
    has("gd_lastresort", "seems to be depending, rather irresponsibly", "indefinitely")
    assert balances().private.idxmin() == 2000 and balances().private.index[0] == 1960
    said("私人部门的净借出（收入减去支出，为负就是借入）2000 年是 GDP 的 $-4.2\\%$，是 1960 年以来最低的", 2000,
         bal("private", 2000), 1960)
    said("2001 年实际 GDP 只增长 1.0\\%", 2001, growth(2001))
    assert bal("private", 2001) > bal("private", 2000)
    said("私人部门的余额随后迅速回升，2003 年是 $+1.8\\%$", 2003, bal("private", 2003))
    said("政府的余额从 2000 年的 $+0.3\\%$ 降到 2003 年的 $-6.5\\%$", 2000, bal("government", 2000), 2003,
         bal("government", 2003))
    said("明斯基（Hyman P. Minsky，1919—1996）", 1919, 1996)
    said("明斯基 1992 年的说法是", F["mn_date"][1])
    has("mn_theorem2", "over periods of prolonged prosperity")
    say("问题由此而来：" + GUIDE)


def world(F, Y, Q):
    said("1986 年成立，是一家非营利、无党派的研究机构", F["mn_levy"][0])
    has("mn_levy", "of Bard College", "nonprofit, nonpartisan")
    said("1992 年 5 月，明斯基在它的工作论文里概括了自己的金融不稳定假说", F["mn_date"][1], 5)
    has("mn_date", "May 1992")
    said("凯恩斯（John Maynard Keynes，1883—1946）", 1883, 1946)
    has("mn_1930s", "early 193Os")                       # the text layer reads the 0 of 1930s as O
    said("《通论》写于 1930 年代初", 1930)
    said("1990 年代形成了宏观经济学里的一个新共识", 1990)
    has("gl_air", "necessary and sufficient condition")
    said("戈德利与 Lavoie 2007 年写道", Y["gl_date"])
    said("Wray 1998 年在利维研究所的工作论文里", F["wr_date"][2])
    has("wr_traced", "traced from Adam Smith through to John Maynard Keynes")
    has("wr_creature", "a creature of the state", "public pay offices")
    said("克纳普（Georg Friedrich Knapp，1842—1926）", 1842, 1926)
    said("勒纳（Abba P. Lerner，1903—1982）", 1903, 1982)
    said("Tymoigne 与 Wray 2013 年说", F["tw_date"][1])
    said("还发掘了明斯基 1960 年代关于最后雇主的工作", F["tw_roots"][0])
    has("tw_roots", "Knapp, Keynes, and Lerner", "employer of last resort")


def fih(F, Y, Q):
    has("mn_amplify", "inflation feeds upon inflation")
    has("mn_kalecki", "Kalecki (1965)-Levy (1983) view of profits")
    said("卡莱茨基（Michał Kalecki，1899—1970）", 1899, 1970)
    has("mn_skeletal", "aggregate profits equal aggregate investment")
    has("mn_deficit_a", "more complex")
    has("mn_deficit", "plus the government deficit")
    assert F["mn_three"] == [3]
    has("mn_hedge", "the greater the weight of equity")
    has("mn_ponzi", "either the repayment of principle or the interest due")
    has("mn_constraint", "speculative units will become Ponzi units", "in an inflationary state", "monetary constraint")
    has("mn_1930s_b", "was a part of the evidence")
    has("mn_classic", "evidence supporting the view")
    d = F["mn_downside"]
    said("保证金融不再像 1929—1933 年那样恶化", d[0], d[1])
    has("mn_upside", "inflationary")
    has("mn_households", "cannot be restricted to the liability structure of businesses", "Households")
    has("mn_households_b", "governments", "international units", "validates or invalidates")


def example_ponzi(F):
    said("一家企业欠债$D=100$，每年的经营现金流$F=10$，每年到期的本金是债务的$a=4\\%$", D0, F0, 100 * A_DUE)
    i1, i2, i3 = RATES
    assert klass(i1) == "对冲" and (i1 + A_DUE) * D0 == 8
    said("利率 4\\% 时，当年到期的本息是 8，现金流付得起，企业是对冲单位", 100 * i1, (i1 + A_DUE) * D0)
    assert klass(i2) == "投机"
    said("利率 8\\% 时，利息 8 付得起，本息 12 付不起，企业是投机单位", 100 * i2, i2 * D0, (i2 + A_DUE) * D0)
    assert klass(i3) == "庞氏" and i3 * D0 > F0
    said("利率 12\\% 时，利息已超过现金流，企业成了庞氏单位", 100 * i3)
    said("分界在$i=F/D=10\\%$", 100 * threshold())
    p = {i: debt_path(i)[-1] for i in RATES}
    said("三种利率下，10 年后的债务分别是 28.0、71.0 与 135.1", YEARS, p[i1], p[i2], p[i3])


def balances_text(F, Y, Q):
    has("gd_sum", "sum to zero", "accounting identity")
    has("gd_sign", "public borrowing is given a positive sign")
    has("gd_partial", "only a partial explanation")
    has("gd_house", "the house itself cannot be spent")
    has("gd_onetime", "transitory effect on expenditure")
    assert F["gd_seven"] == [7, 1, 2, 3, 4, 5, 6, 7]
    has("gd_seven", "(4) the rise in asset prices", "(5) the rise in the budget surplus")
    has("gd_seven_b", "indebtedness relative to GDP")
    has("gd_relax", "first decade of the new millennium", "relax the fiscal stance")
    said("莫迪利亚尼（Franco Modigliani，1918—2003）1985 年的看法", 1918, 2003, Y["mo_independent"])
    has("mo_independent", "(nearly) independent of the government budget stance")
    has("mo_crowd", "crowd out an equal amount of private capital")
    has("gl_nocapital", "accumulation of capital by firms has been assumed away")
    said("\\begin{compare}{部门余额的两种读法}{部门余额（戈德利）}{挤出（莫迪利亚尼 1985）}", Y["mo_independent"])
    has("mo_slack", "may not crowd out investment", "accommodating monetary policy", "raise income and saving")
    has("gd_revert", "as seems likely")
    has("mo_cyclical", "cyclically balanced budget")
    has("gl_nolimits", "outside the context of how any economy actually works")
    assert bal("private", 1999) < 0 and bal("private", 2000) < bal("private", 1999)
    said("私人部门 1999 年的净借入是 GDP 的 2.4\\%，2000 年到了 4.2\\%", 1999, -bal("private", 1999), 2000,
         -bal("private", 2000))
    # the same direction as Godley's: the private sector borrows more, the government's balance improves
    for y in (1998, 1999):
        assert bal("private", y + 1) < bal("private", y) and bal("government", y + 1) > bal("government", y)
    assert bal("private", 2002) > 0 > bal("government", 2002)
    said("2001 年以后，私人余额回升", 2001)
    # 国外的余额变动不大，恒等式就要求这两者大致相反: 2000-2003 the foreign balance moves under a sixth as much
    d_priv, d_gov = bal("private", 2003) - bal("private", 2000), bal("government", 2003) - bal("government", 2000)
    d_row = bal("rest_of_world", 2003) - bal("rest_of_world", 2000)
    assert d_priv > 5 and d_gov < -5 and abs(d_row) < abs(d_priv) / 6, (d_priv, d_gov, d_row)
    say("国外的余额变动不大，恒等式就要求这两者大致相反")
    said("衰退却不长，2001 年实际 GDP 仍增长 1.0\\%，2002 年增长 1.7\\%", 2001, growth(2001), 2002, growth(2002))


def sfc_text(F, Y, Q):
    said("戈德利与 Lavoie 2007 年 4 月在利维研究所的工作论文里", Y["gl_date"], 4)
    has("gl_date", "April 2007")
    assert F["gl_matrix"] == [0]
    has("gl_matrix", "each row and each column must sum to zero")
    has("gl_closed", "closed")
    has("gl_rows", "Private", "Taxes", "Interest")
    has("gl_fisher", "rr ≡ (1 + r)/(1 + π) -1")
    said("$r=(1+i)/(1+\\pi)-1$是实际利率", 1, 1, 1)
    say("他们的记号不同，$r$是名义利率，$rr$才是实际利率")
    has("gl_alpha1", "α1 = α10 - ι.rr-1")
    has("gl_tax", "plus nominal interest receipts")
    has("gl_grow", "is assumed to grow")
    has("gl_check", "there is no (individual) equation to make this happen")
    g = F["gl_params"]
    said("参数是：增长率 2.5\\%，税率 25\\%，$\\alpha_2=0.2$，$\\alpha_{10}=0.9$", g[0], g[1], g[2], g[3])
    assert F["gl_growth"] == [g[0]]
    b = F["gl_base"]
    assert b[0] == g[1]
    said("基准是通胀 2\\%、名义利率 3\\%", b[1], F["gl_base_r"][0])
    assert (b[1] / 100, F["gl_base_r"][0] / 100) == BASE
    said("政府购买必须占 GDP 的 25.9\\%", F["gl_259"][0])
    m = F["gl_mustrun"]
    said("名义赤字占名义 GDP 的 1.8\\%，实际赤字占实际 GDP 的 1.0\\%", m[0], m[2])
    said("债务是 GDP 的 40.9\\%", F["gl_t2_gdy"][0])
    has("gl_endog", "endogenously generated")
    said("利率对支出比例的作用$\\iota$取 2，与他们表里的数相符", IOTA)
    base = steady(*BASE)
    quoted("the simulated base: g/y", 100 * base["gy"], F["gl_259"][0], tol=0.05)
    quoted("  nominal deficit / GDP", 100 * base["DEFY"], m[0], tol=0.05)
    quoted("  real deficit / real GDP", 100 * base["dgdy"], m[2], tol=0.05)


def example_sfc(F):
    pi, i = BASE
    r = (1 + i) / (1 + pi) - 1
    a1 = ALPHA10 - IOTA * round(r, 4)
    said("代入基准，$r=1.03/1.02-1=0.98\\%$，$\\alpha_1=0.9-2\\times0.0098=0.8804$", 1 + i, 1 + pi, 1, 100 * r,
         ALPHA10, IOTA, r, a1)
    assert abs((ALPHA10 - IOTA * r) - a1) < 1e-4
    num = (1 - a1) * (1 - THETA) * (1 + GR)
    t1, t2 = (1 - a1) * THETA * pi / (1 + pi), (1 - a1) * (1 - THETA) * r
    den = GR + ALPHA2 + t1 - t2
    said("分子是$0.1196\\times0.75\\times1.025=0.0919$，分母是$0.225+0.0006-0.0009=0.2247$", 1 - a1, 1 - THETA, 1 + GR,
         num, GR + ALPHA2, t1, t2, den)
    said("所以$b=0.0919/0.2247=40.9\\%$", num, den, 100 * num / den)
    quoted("the formula against the simulation (base)", 100 * debt_ratio(*BASE), 100 * steady(*BASE)["gdy"], tol=1e-7)
    # g + α2 is the largest part of the denominator; a higher r lowers α1, raises the numerator, lowers the denominator
    assert GR + ALPHA2 > 0.9 * den
    assert debt_ratio(pi, 0.05) > debt_ratio(pi, i)


def high_rate(F, Y, Q):
    has("gl_usual", "real rate of interest must be lower than the real rate of growth")
    t = F["gl_10"]
    said("戈德利与 Lavoie 把名义利率提到 10\\%，实际利率升到 7.84\\%", t[0], t[1])
    assert t[0] / 100 == HIGH[1]
    high = steady(*HIGH)
    quoted("the real rate at 10%", 100 * high["rr"], t[1], tol=0.005)
    net = (1 - THETA) * 100 * high["rr"]
    quoted("  net of tax (printed 5.89)", net, F["gl_589"][0], tol=0.015)
    said("扣税以后，实际利率仍有 5.9\\%（本书的计算），远高于 2.5\\% 的增长率", net, F["gl_25"][0])
    assert F["gl_25"][0] == 100 * GR
    said("债务率却没有发散，而是收敛到 GDP 的 93.5\\%", F["gl_t2_gdy"][2])
    has("gl_converge", "converges")
    said("基本盈余在稳态里变成正的，占 GDP 的 4.8\\%", F["gl_48"][0])
    assert F["gl_t2_ps"][2] == F["gl_48"][0] and high["ps"] > 0
    has("gl_notimposed", "full employment output is verified in each period")
    tr = transition()
    said("政府购买要跳到 GDP 的 34.6\\%，实际赤字跳到实际 GDP 的 11.8\\%", 100 * tr[1]["gy"], 100 * tr[1]["dgdy"])
    said("政府购买最后降到 GDP 的 22.4\\%，实际赤字 20 年后回落到 2.4\\%", 100 * high["gy"], 20, 100 * tr[20]["dgdy"])
    has("gl_nairu", "for the sake of d")
    has("gl_nolimits", "Maastricht rules")


def mmt(F, Y, Q):
    has("wr_need", "does not \"need\" the public's money")
    has("wr_normal", "spend more than it taxes")
    has("wr_after", "necessarily follow spen")
    has("wr_lerner", "\"functional fin")
    has("wr_toobig", "too big, that is, inflationary")
    has("wr_hire", "announced fixed wage")
    has("wr_elr", "employer of last resort", "Hyman Minsky")
    has("tw_solvent", "always solvent", "inflationary and political constraints")
    has("tw_floating", "Many of those who adopt MMT", "only floating currency regimes are \"fully\" sovereign")
    has("tw_agnostic", "MMT is agnostic")
    has("tw_real", "Inflation is a real constraint")
    said("2018 年 4 月，Wray、Kelton 等五人在利维研究所发表了一个美国的公共服务就业方案", F["ps_date"][0], 4)
    has("ps_date", "April 2018", "Stephanie A. Kelton")
    said("它按每小时 15 美元的生活工资", F["ps_15"][0])
    said("约 1,500 万人会进入这个计划，约为劳动力的 10\\%", 100 * F["ps_15m"][0], F["ps_10pct"][1])
    assert F["ps_10pct"][0] == F["ps_15m"][0]
    p = F["ps_560"]
    said("计划在 2020—2027 年全面运行时，实际 GDP 平均每年多 5,600 亿美元", p[1], p[2], 10 * p[0])
    said("私人部门的就业最多多出 420 万个", 100 * F["ps_42"][0])
    said("通胀最多高出基准 0.74 个百分点，模拟期末只高 0.09 个百分点", *F["ps_074"])
    b = F["ps_budget"]
    said("计划对联邦预算的净影响，头五年平均为 GDP 的 1.53\\%，后五年为 1.13\\%", b[0], b[2])
    has("ps_budget", "(2018-22)", "(2023-27)")
    has("ps_buffer", "buffer stock of the employed")


def case(F, Y, Q):
    said("\\begin{case}{阿根廷 · 2002 · 户主计划}", F["gr_jan2002"][0])
    said("\\chref{ch:emcrises}讲过阿根廷 2001 年的货币局危机", 2001)
    has("gr_record", "record levels")
    v = F["gr_poverty"]
    said("贫困线以下的人口从危机前（2001 年 10 月）的 37\\% 升到一年后的 58\\%", v[1], 10, v[0], v[2])
    has("gr_poverty", "(October 2001)", "a year later")
    said("2002 年 1 月，政府推出男女户主计划", F["gr_jan2002"][0], 1)
    has("gr_jan2002", "January 2002", "main public safety net")
    c = F["gr_150"]
    said("计划给每个合格者每月 150 比索（即阿根廷的货币），约为 2002 年阿根廷人均家庭月收入平均数的一半", c[0], c[1])
    has("gr_150", "about one half of mean household income per capita per month")
    has("gr_eligible", "unemployed household heads with dependents")
    has("gr_20h", "community work, training activities, school attendance or employment in a private company with a wage subsidy")
    said("参加者要做 20 小时的社区工作、培训或上学，也可以到拿工资补贴的私人企业做工，Wray 等人说是每天 4 小时",
         F["gr_20h"][0], F["ps_4h"][1])
    m = F["gr_2m"]
    said("到 2002 年底覆盖约 200 万户", m[1], 100 * m[0])
    has("gr_2m", "World Bank loan", "households")
    assert F["ps_six"] == [6]
    has("ps_jefes", "explicitly modeled after")
    said("Galasso 与 Ravallion 2003 年用跨越危机的面板数据评估这个计划", F["gr_date"][1])
    has("gr_panel", "spanning the crisis")
    u = F["gr_26_23"]
    said("参加者中有 26\\% 会失业，23\\% 会不在劳动力里", u[0], u[1])
    has("gr_inactive", "as many people into the workforce from inactivity")
    said("计划使失业率降了约 2.5 个百分点", F["gr_25"][0])
    assert F["gr_58"][1] == F["gr_25"][0]
    g = F["gr_without"]
    said("即使没有这个计划，失业率在 2002 年 5 月到 10 月之间也会下降", g[0], 5, 10)
    assert g[0] == g[1]
    has("gr_without", "even without the program")
    said("统计局假定参加者原本都失业，算出的降幅是 5.8 个百分点", F["gr_58"][0])
    has("gr_assume", "assumed that all Jefes participants would have been unemployed")
    w = F["gr_78"]
    said("做工的参加者中，78\\% 报告的工时正好是法定的 20 小时", w[0], w[1])
    has("gr_minhours", "minimum number of hours", "over-reported")
    has("gr_leak", "substantial leakage to formally ineligible families", "incomplete coverage", "partially compensate many losers")
    say("相当多的钱流到了按规定不合格的家庭，合格的家庭也没有全部覆盖")


def japan(F, Y, Q):
    k = F["bf_kelton"]
    has("bf_agent", "Kelton, 2020")
    said("据 Drumetz 与 Pfister 2021 年的引述，Kelton 2020 年说", F["bf_date"][0], 2020)
    said("她说这很容易一直做到 100\\%", k[0])
    has("bf_kelton", "least indebted country in the world")
    s = boj_share()
    assert s.index[0] == "2012-03" and s.index[-1] == "2026-06" and s.idxmax() == "2023-09"
    said("2012 年 3 月末，日本银行持有的国债（含同样由政府发行的财投债）按市值只占 9.4\\%", 2012, 3, s["2012-03"])
    said("2020 年 6 月末是 47.7\\%，接近一半", 2020, 6, s["2020-06"])
    assert 45 < s["2020-06"] < 50
    said("最高是 2023 年 9 月末的 53.9\\%", 2023, 9, s.max())
    said("2026 年 6 月末是 46.7\\%", 2026, 6, s["2026-06"])
    has("bf_consolidate_b", "consolidates the balance sh")
    y0, y1 = float(jgb10()["2019-04-25"]), float(jgb10()["2026-09-30"])
    assert y1 > y0 and jgb10().index[-1] == "2026-09-30"
    said("十年期国债收益率 2019 年 4 月 25 日是 $-0.03\\%$，2026 年 9 月 30 日是 3.06\\%", 2019, 4, 25, y0, 2026, 9, 30, y1)
    s0, s1 = float(jgb1()["2019-04-25"]), float(jgb1()["2026-09-30"])
    assert s0 < 0 < s1
    said("同期一年期的收益率从 $-0.16\\%$ 升到 1.68\\%", s0, s1)
    h = F["bj_head"]
    said("日本银行行长黑田东彦（Haruhiko Kuroda，1944 年生）2019 年 4 月 25 日在记者会上被问到现代货币理论与日本", F["loc_kuroda"][0],
         h[0], h[1], h[2])
    has("bj_kelton", "ケルトン教授", "日本がモデル")
    has("bj_theory", "体系になっていない")
    j = F["bj_joint"]
    said("按政府与日本银行 2013 年 1 月的共同声明，两者各有分工：日本银行尽早实现 2\\% 的物价稳定目标", j[0], j[1], j[2])
    has("bj_flexible", "弾力的な財政運営")
    has("bj_growth", "構造改革", "潜在成長力")
    has("bj_nothing", "MMTとは全く何の関係もない")
    said("日本 2019 年以后的利率回升", 2019)
    say("约一半的国债")


def debate(F, Y, Q):
    d = F["ig_date"]
    has("ig_about", "US Economic Experts Panels")
    say("Clark 全球市场中心的论坛设有美国、欧洲与金融三个专家小组")
    said("2019 年 3 月 13 日，它公布了一次调查，问的是美国的经济专家小组是否同意两个说法", d[1], 3, d[0])
    has("ig_a", "should not worry about government deficits")
    has("ig_b", "as much real government spending as they want")
    said("42 位专家里有 38 位作答", *F["ig_38"])
    a, b = F["ig_counts_a"], F["ig_counts_b"]
    said("对第一个说法，15 人不同意，22 人强烈不同意，1 人没有意见", a[1], a[2], a[0])
    said("对第二个说法，11 人不同意，24 人强烈不同意，3 人没有意见", b[1], b[2], b[0])
    assert sum(a) == sum(b) == F["ig_38"][1]                       # 没有一人同意
    has("ig_hart", "can quickly lead to inflation", "close to full capacity")
    said("小组成员哈特（Oliver Hart，1948 年生）说", F["loc_hart"][0])
    has("loc_hart_head", "Hart, Oliver D.")
    has("loc_hart", "born 9 Oct. 1948")
    pd_ = F["pw_date"]
    said("同年 2 月 26 日，美联储主席鲍威尔（Jerome H. Powell，1953 年生）在参议院银行委员会作证", 2, pd_[0],
         F["loc_powell"][0])
    assert pd_[1] == F["ig_date"][1]
    has("pw_perdue", "modern monetary theory")
    has("pw_notseen", "extreme claims attributed to that framework")
    has("pw_fair", "whether that is fair or not")
    say("参议员珀杜（David Perdue，生卒年未详）")
    has("pw_wrong", "is just wrong")
    has("pw_high", "not even close to primary balance")
    said("Drumetz 与 Pfister 2021 年 9 月在法兰西银行的工作论文里提出几条批评", F["bf_date"][0], 9)
    has("bf_date", "September 2021")
    has("bf_expect", "changed expectations on financial markets")
    has("bf_closed", "closed economy assumption")
    has("bf_noone", "The answer is negative")
    has("tw_palley_jg", "cannot apply to the JG program")
    has("tw_zero", "permanently zero or near-zero overnight interest rate")
    said("\\begin{compare}{现代货币理论与它的批评者}{现代货币理论（Tymoigne 与 Wray 2013）}{批评（Drumetz 与 Pfister 2021）}",
         F["tw_date"][1], F["bf_date"][0])
    has("bf_overstated", "This assumption is overstated")
    has("bf_dominance", "fiscal dominance is the rule")
    has("tw_consol", "theoretical simplification")
    has("tw_critics", "Palley", "Lavoie", "consolidation hypothesis")
    said("Wray 1998 年也说过赤字可能太大", F["wr_date"][2])
    has("tw_default", "willingly default")
    c = F["tw_cantor"]
    said("他们引 Cantor 与 Parker 1995 年的研究说", c[0])
    has("tw_rare", "rare")
    has("sw_temp", "half or more")
    said("共同的国际冲击若回到 1970 年代的规模，波动就会回升", F["sw_again"][0])
    has("mn_goodtimes", "protracted period of good times", "tend to move")
    has("mn_theorem1", "financing regimes under which it is stable")


def sources_box(F, Y, Q):
    said("明斯基 1992 年的文章是为 Arestis 与 Sawyer 主编、1993 年出版的一本激进政治经济学手册写的", F["mn_date"][1],
         F["mn_handbook"][0])
    has("mn_handbook", "Handbook of Radical Political Economy")
    said("他 1986 年的书本书没有取得", 1986)
    has("mn_govhedge", "are typically hedge units")
    has("mn_rollover", "roll over")
    g = F["gdpg_date"]
    said("利维研究所的网页把它的日期写作 1999 年 1 月 1 日", g[1], 1, g[0])
    has("gd_cbo", "revised outlook in July")
    said("报告的注里却说，国会预算办公室 7 月发表了修订的展望", 7)
    said("所以它成稿于 1999 年 7 月以后", g[1], 7)
    has("gd_citibase", "Citibase and author's calculations")
    said("1999 年政府是净借入，占 GDP 的 0.5\\%", 1999, -bal("government", 1999))
    assert bal("government", 1999) < 0 < F["gd_record_gov"][0]
    said("戈德利与 Lavoie 表 2 的表头印的是$\\iota=0.2$", 2, F["gl_params"][4])
    a1_02 = steady(*BASE, iota=0.2)["a1"]
    said("基准的$\\alpha_1$应是 0.898，表里印的是 0.88", a1_02, F["gl_t2_a1"][0])
    said("取$\\iota=2$，表里的数除两处以外都能由模型重现", IOTA)
    m = steady(*MID)
    said("那一栏是通胀 6\\%、名义利率 7\\%，表里印的名义赤字是 GDP 的 2.2\\%", 100 * MID[0], 100 * MID[1], F["gl_t2_def"][1])
    gt, ty = F["gl_t2_gt"][1], F["gl_t2_ty"][1]
    said("同一栏的总支出 28.9\\% 减去税收 25.7\\%，却是 3.2\\%，本书的模拟也是 3.2\\%", gt, ty, gt - ty, 100 * m["DEFY"])
    has("gl_t2_text", "from 1.8 to 2.2%")
    high = steady(*HIGH)
    said("另一处是最后一栏的基本盈余，模拟是 GDP 的 4.87\\%，表与正文都印作 4.8\\%", 100 * high["ps"], F["gl_t2_ps"][2])
    assert F["gl_t2_ps"][2] == F["gl_48"][0] and round(100 * high["ps"], 1) != F["gl_48"][0]
    say("取$\\iota=2$，表里的数除两处以外都能由模型重现")
    has("gl_modler", "MODLER")
    w = F["wr_date"]
    said("Wray 1998 年的工作论文没有印日期", w[2])
    said("本书按利维研究所网页上的 1998 年 9 月 1 日", w[2], 9, w[1])
    k = F["bf_kelton"]
    said("Kelton 2020 年的书本书没有取得", 2020)
    said("他们注明在原书第 93—94 页", k[1], k[2])
    has("bf_disclaimer", "do not necessarily express the views")
    g2, p2 = F["gr_2m"], F["ps_2m"]
    said("Galasso 与 Ravallion 说户主计划到 2002 年底覆盖约 200 万户", g2[1], 100 * g2[0])
    said("Wray 等人说它最多有 200 万名工人，占人口的 5\\%、劳动力的 13\\%", 100 * p2[0], p2[1], p2[2])
    said("Galasso 与 Ravallion 写参加者要做 20 小时的工作", F["gr_20h"][0])
    has("ps_4h", "four hours of daily work")
    said("按 Wray 等人的每天 4 小时，每周 5 个工作日正好是 20 小时", F["ps_4h"][1], 5, 5 * F["ps_4h"][1])
    assert 5 * F["ps_4h"][1] == F["gr_20h"][0]


def legacy(F, Y, Q):
    said("\\textbf{明斯基与 2008 年。}", 2008)
    said("2008 年的危机与各国的救助，是\\chref{ch:gfc}的题目", 2008)


def takeaways(F, Y, Q):
    said("戈德利从部门余额出发，1999 年警告美国私人部门的赤字不可持续", F["gd_copyright"][0])
    said("2001 年的衰退却不长", 2001)
    assert F["gr_25"][0] < F["gr_58"][0] / 2                      # 不到统计局估计的一半
    say("对失业率的作用不到统计局估计的一半")


def selfcheck(F, Y, Q):
    said("企业的现金流降到 6，利率 4\\%，它属于哪一类？10 年后它的债务是多少", F_SELF, 4, YEARS)
    said("若期初私人财富比政府债务多 1", 1)
    said("通胀 6\\%、名义利率 7\\% 时，稳态的债务率是多少", 100 * MID[0], 100 * MID[1])
    i = 0.04
    assert klass(i, F=F_SELF) == "投机" and F_SELF > i * D0
    said("利息 4 付得起，本息 8 付不起，是投机单位。10 年后债务是 76.0", i * D0, (i + A_DUE) * D0, YEARS,
         debt_path(i, F=F_SELF)[-1])
    said("现金流 6 仍大于利息 4，债务逐年下降", F_SELF, i * D0)
    rr, factor = self_gap()
    say("私人部门的储蓄比政府的赤字多$r$乘以这个差额，差额每期按$1+r$增长")
    said("差额每期按$1+r$增长", 1)
    m = steady(*MID)
    said("实际利率是 0.94\\%，$\\alpha_1=0.8811$，债务率是 40.5\\%", 100 * m["rr"], m["a1"], 100 * debt_ratio(*MID))
    assert abs(m["rr"] - steady(*BASE)["rr"]) < 0.001


def ending(F, Y, Q):
    said("2000 年代中期，美国的私人部门又借得越来越多，2006 年借入 GDP 的 2.6\\%", 2000, 2006, -bal("private", 2006))
    assert bal("private", 2007) < 0 < bal("private", 2008)                   # the surplus begins in 2008
    said("2008 年它转为盈余，2009 年盈余占 GDP 的 10.5\\%", 2008, 2009, bal("private", 2009))
    say(NEXT)


def headings(F, Y, Q):
    for s in ("当时的世界", "金融不稳定假说", "部门余额", "存量–流量一致模型", "现代货币理论", "日本", "争论", "今天还剩什么"):
        say(f"\\section{{{s}}}")


def captions(F, Y, Q):
    said("三个点是$F/D=10\\%$的企业在利率 4\\%、8\\% 与 12\\% 时的位置", 100 * F0 / D0, 4, 8, 12)
    said("两条斜线是$F/D=i$与$F/D=i+a$（$a=4\\%$）", 100 * A_DUE)
    said("三种利率下债务的路径，期初为 100；利率 12\\% 的一条是虚线、方块", D0, 12)
    p = balances_panel()
    assert p.index[0] == 1990 and p.index[-1] == 2012
    assert np.allclose(p.sum(axis=1), 0, atol=1e-4)                     # the published components are rounded
    said("的净借出占 GDP 的百分比，1990—2012 年，美国经济分析局 2026 年发布的年度数据", 1990, 2012, 2026)
    said("私人部门的赤字 2000 年达到最深", 2000)
    said("两个空心圆是戈德利给的 1999 年第一季度私人部门的赤字（5.2\\%）与政府的盈余（2.2\\%）",
         F["gd_record_priv"][1], F["gd_record_priv"][0], F["gd_record_gov"][0])
    said("名义利率从 3\\% 提到 10\\%，通胀 2\\%、增长 2.5\\%，取$\\iota=2$", 100 * BASE[1], 100 * HIGH[1], 100 * HIGH[0],
         100 * GR, IOTA)
    said("第 0 年是提高的那一年，画到第 40 年", 0, 40)


# ---------------------------------------------------------------------------------------------------
# 6. The figures (figsrc/fig_ch63.py imports these)
def ponzi_panel() -> dict:
    return {"rates": RATES, "F_D": F0 / D0, "a": A_DUE, "paths": {i: debt_path(i) for i in RATES},
            "classes": {i: klass(i) for i in RATES}}


def sfc_panel() -> dict:
    tr = transition()
    n = 41
    return {"t": np.arange(n), "dgdy": np.array([100 * r["dgdy"] for r in tr[:n]]),
            "gdy": np.array([100 * r["gdy"] for r in tr[:n]]), "gy": np.array([100 * r["gy"] for r in tr[:n]]),
            "dgdy_new": 100 * steady(*HIGH)["dgdy"], "gdy_new": 100 * steady(*HIGH)["gdy"],
            "gdy_old": 100 * steady(*BASE)["gdy"]}


def balances_panel() -> pd.DataFrame:
    return balances().loc[1990:2012]


def godley_points() -> dict:
    """Godley's 1999Q1 balances, as he prints them (private deficit, public surplus), per cent of GDP."""
    F = facts()
    return {"private": -F["gd_record_priv"][0], "government": F["gd_record_gov"][0], "year": 1999.125}


def figures_data() -> None:
    p = ponzi_panel()
    assert p["paths"][0.12][-1] > 100 > p["paths"][0.04][-1]
    s = sfc_panel()
    assert len(s["t"]) == 41 and s["dgdy"].argmax() == 1
    b = balances_panel()
    assert b.private.idxmin() == 2000
    print("ok the data of the figures")


# ---------------------------------------------------------------------------------------------------
# 7. The book
# the life dates other chapters give (checked there against their records): words, chapter
OTHER_LIVES = [("Hyman P. Minsky，1919—1996", "ch45_monetarism"), ("John Maynard Keynes，1883—1946", "ch34_warfinance"),
               ("Michał Kalecki，1899—1970", "ch22_marx"), ("Abba P. Lerner，1903—1982", "ch34_warfinance"),
               ("Franco Modigliani，1918—2003", "ch50_budget"), ("Georg Friedrich Knapp，1842—1926", "ch04_money")]
# what other chapters tell: (words of this chapter, chapter where it is told, words there)
EVENTS = [("\\chref{ch:moderation}讲过，平稳的十几年里，信贷与房价都在涨", "ch62_moderation", "平稳的十几年里，信贷与房价都在涨"),
          ("\\chref{ch:consensus}讲过，1990 年代形成了宏观经济学里的一个新共识，用一条利率规则描述中央银行该怎样行事",
           "ch55_consensus", "宏观经济学里的一个新共识：用一个三方程的模型讨论货币政策，用一条利率规则描述中央银行该怎样行事"),
          ("\\chref{ch:islm}讲过，IS–LM 的图里没有不确定与预期，也没有存量与时间", "ch33_islm", "图里没有不确定与预期，也没有存量与时间"),
          ("\\chref{ch:monetarism}讲过，明斯基认为要把货币解释补完整，就得让金融危机成为体系内生的", "ch45_monetarism",
           "要把货币解释补完整，就得让金融危机成为体系内生的"),
          ("\\chref{ch:money}讲过克纳普（Georg Friedrich Knapp，1842—1926）的货币国定论", "ch04_money", "货币国定论"),
          ("\\chref{ch:warfinance}讲过勒纳（Abba P. Lerner，1903—1982）的功能财政", "ch34_warfinance", "功能财政"),
          ("\\chref{ch:marx}讲过卡莱茨基的利润式", "ch22_marx", "\\text{毛利润}=\\text{毛投资}+\\text{资本家的消费}"),
          ("\\chref{ch:goldstandard}讲过，救人的承诺会改变被救的人", "ch23_goldstandard", "救人的承诺会改变被救的人"),
          ("\\chref{ch:accounts}讲过，各部门的净借出相加为零", "ch02_accounts", "各部门的净借出相加为零"),
          ("\\chref{ch:budget}讲过莫迪利亚尼（Franco Modigliani，1918—2003）1985 年的看法", "ch50_budget",
           "莫迪利亚尼（Franco Modigliani，1918—2003）"),
          ("\\chref{ch:marx}讲过，后凯恩斯学派与存量–流量一致的模型，也从部门之间的收支相抵出发", "ch22_marx",
           "也从部门之间的收支相抵出发"),
          ("\\chref{ch:budget}讲过这个条件", "ch50_budget", "(r>g)"),
          ("\\chref{ch:warfinance}讲过勒纳的两条规律：用开支与税收管总支出，用借款管利率", "ch34_warfinance",
           "第二条规律关于借款"),
          ("\\chref{ch:emcrises}讲过阿根廷 2001 年的货币局危机", "ch61_emcrises", "\\section{阿根廷，2001 年，与货币局}"),
          ("货币局是最硬的一种钉住，货币基础全部由外汇储备支持", "ch61_emcrises", "货币局是最硬的一种钉住"),
          ("货币局是最硬的一种钉住，货币基础全部由外汇储备支持", "ch61_emcrises", "货币基础全部由外汇储备支持"),
          ("大缓和（\\chref{ch:moderation}那段平稳的年代）", "ch62_moderation", "\\chapter{全球失衡与大缓和}"),
          ("\\chref{ch:intro}讲过，日本的债务约为 GDP 的两倍，却没有违约，利率长期接近零", "ch01_intro",
           "日本的债务约为 GDP 的两倍，却没有违约，利率长期接近零"),
          ("\\chref{ch:rbc}讲过，实际经济周期理论把衰退看作对技术冲击的最优反应", "ch53_rbc", "把衰退看作对技术冲击的最优反应"),
          ("\\chref{ch:moderation}讲过，Stock 与 Watson 说，大缓和有一半甚至更多可能是暂时的，来自较小的宏观冲击",
           "ch62_moderation", "Stock 与 Watson 说，大缓和有一半甚至更多可能是暂时的，来自较小的宏观冲击"),
          ("日本银行怎样给长期利率设上限、退出为什么难，是\\chref{ch:abenomics}的题目", "ch67_abenomics",
           "日本央行怎样直接给长期利率设上限？退出为什么这么难？"),
          ("2008 年的危机与各国的救助，是\\chref{ch:gfc}的题目", "ch64_gfc", "\\chapter{2008 年金融危机}"),
          ("金融摩擦与宏观审慎政策是\\chref{ch:frictions}的题目", "ch65_frictions", "\\chapter{金融摩擦与宏观审慎}"),
          ("债务很高时物价由谁决定，是\\chref{ch:fiscaldominance}的题目", "ch75_fiscaldominance", "债务很高时，物价由谁决定？"),
          (NEXT, "ch64_gfc", "\\guidequestion{" + NEXT)]
# the chapters this chapter names, with their files
LATER = {"ch:warfinance": "ch34_warfinance", "ch:accounts": "ch02_accounts", "ch:money": "ch04_money",
         "ch:moderation": "ch62_moderation", "ch:consensus": "ch55_consensus", "ch:islm": "ch33_islm",
         "ch:monetarism": "ch45_monetarism", "ch:marx": "ch22_marx", "ch:goldstandard": "ch23_goldstandard",
         "ch:budget": "ch50_budget", "ch:emcrises": "ch61_emcrises", "ch:intro": "ch01_intro",
         "ch:abenomics": "ch67_abenomics", "ch:rbc": "ch53_rbc", "ch:gfc": "ch64_gfc", "ch:frictions": "ch65_frictions",
         "ch:fiscaldominance": "ch75_fiscaldominance"}
# the chapters that point here
POINTERS = ("ch01_intro", "ch02_accounts", "ch04_money", "ch14_africa", "ch22_marx", "ch23_goldstandard", "ch33_islm",
            "ch34_warfinance", "ch50_budget", "ch75_fiscaldominance")
# the persons of this chapter with their dates: their first mention (as a person) gives them
PERSONS = (("戈德利", "戈德利（Wynne Godley，1926—2010）"), ("明斯基", "明斯基（Hyman P. Minsky，1919—1996）"),
           ("凯恩斯", "凯恩斯（John Maynard Keynes，1883—1946）"), ("克纳普", "克纳普（Georg Friedrich Knapp，1842—1926）"),
           ("勒纳", "勒纳（Abba P. Lerner，1903—1982）"), ("卡莱茨基", "卡莱茨基（Michał Kalecki，1899—1970）"),
           ("莫迪利亚尼", "莫迪利亚尼（Franco Modigliani，1918—2003）"), ("黑田", "黑田东彦（Haruhiko Kuroda，1944 年生）"),
           ("鲍威尔", "鲍威尔（Jerome H. Powell，1953 年生）"))


def book(F, Q):
    """Life dates and what other chapters tell."""
    t = tex_text()
    for words, ch in OTHER_LIVES:
        assert words in t and words in chapter(ch), (words, ch)
    has("loc_godley_head", "Godley, Wynne")
    assert F["loc_godley_b"][0] == 1926 and F["loc_godley_d"][0] == 2010
    has("loc_powell", "Powell, Jerome H., 1953-")
    has("loc_kuroda", "Kuroda, Haruhiko, 1944-")
    for here, ch, there_ in EVENTS:
        assert here in t, here
        assert there_ in chapter(ch), (ch, there_)
    named = set(re.findall(r"\\chref\{(ch:[^}]+)\}", t)) | set(re.findall(r"\\nameref\{(ch:[^}]+)\}", t))
    assert named == set(LATER), sorted(named ^ set(LATER))
    for label, ch in LATER.items():
        assert f"\\label{{{label}}}" in (ROOT / "zh" / f"{ch}.tex").read_text(encoding="utf-8"), (label, ch)
    for ch in POINTERS:
        assert re.search(r"\\(?:chref|ref|nameref)\{ch:minsky\}", chapter(ch)), ch
    body = t[t.index("\\end{chapterguide}"):]
    for name, words in PERSONS:
        assert body.count(words) == 1, name
        first = re.search(name, body).start()
        assert first == body.index(words) + words.index(name), name          # the first mention gives the dates
    print(f"ok {len(OTHER_LIVES)} persons of other chapters, {len(EVENTS)} statements of other chapters, "
          f"{len(LATER)} other chapters named, {len(POINTERS)} chapters point here, {len(PERSONS)} persons first named "
          f"with their dates")


# the bibliography item of each document of the snapshot
ITEM_OF = {"min92_63": "minsky1992", "god99_63": "godley1999", "godpg_63": "godley1999", "gl07_63": "godley2007",
           "wray98_63": "wray1998", "wray98pg_63": "wray1998", "tw13_63": "tymoigne2013", "pse18_63": "wray2018",
           "gr03_63": "galasso2003", "igm19_63": "igm2019", "bdf21_63": "drumetz2021", "pow19_63": "powell2019",
           "boj19_63": "boj2019", "loc_godley63": "loc63", "loc_powell63": "loc63", "loc_kuroda63": "loc63",
           "loc_hart63": "loc63"}
OWN = set(ITEM_OF.values())
# the works of other chapters' blocks this chapter cites
OTHERS = {"loc45", "gnd45", "loc32", "bnf32", "loc34", "loc39", "modigliani1985", "stock2003", "bea2026", "boj2026ff",
          "mof2026"}
# the documents whose pages a bibliography item lists
PAGED = {k: (src,) for src, k in ITEM_OF.items() if src in OFFSETS}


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


def pages(src: str, pattern: str) -> str:
    ps = []
    for r in _own().itertuples():
        if r.file == src:
            m_ = re.fullmatch(pattern, r.juan)
            if m_:
                ps.append(int(m_.group(1)))
    return runs(ps)


@lru_cache(maxsize=None)
def block() -> tuple[str, dict[str, str], dict[str, str]]:
    """The bibliography block of Chapter 63, its items and all items of the bibliography."""
    bib = (ROOT / "references_zh.tex").read_text(encoding="utf-8")
    start = bib.index("% ---- 第 63 章")
    following = re.search(r"^% ---- 第 \d+ 章", bib[start + 1:], re.MULTILINE)
    end = start + 1 + following.start() if following else bib.index("\\end{thebibliography}")
    text = bib[start:end]
    assert bib.index("% ---- 第 62 章") < start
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
    for words in ("no figure, chart or table of any source is reproduced", "row mn_copyright", "row gd_copyright",
                  "row gl_copyright", "row ig_copyright", "row bf_disclaimer", "17 U.S.C. § 105",
                  "row bjcr of alternatives_facts", "No row quotes an e-mail address", "telephone number"):
        assert words in lic, words
    assert "@" not in str(m)
    has("mn_copyright", "All rights reserved")
    has("gd_copyright", "Copyright © 1999")
    has("gl_copyright", "All rights reserved")
    has("ig_copyright", "All Rights Reserved")
    alt = load_snapshot("alternatives_facts", dtype=str, keep_default_na=False)[0]
    assert "should be explicitly credited" in alt[alt.id == "bjcr"].quote.iloc[0]
    text, items, allitems = block()
    assert FETCH in unescape(text)
    for n in ("minsky\\_facts", "bea\\_nipa\\_annual", "boj\\_jgb\\_holders", "mof\\_jgb\\_curves", "budget\\_facts",
              "moderation\\_facts"):
        assert n in text, n
    assert f"共 {len(items)} 条" in text
    assert set(items) == OWN, sorted(set(items) ^ OWN)
    for key in OWN - {"loc63", "igm2019"}:
        assert "正文里的中文是本书的翻译" in items[key], key
    assert "只引两个说法、作答的人数与一条评论" in items["igm2019"]
    assert "公有领域（17 U.S.C. § 105）" in items["powell2019"]
    assert "见 bojchron 条" in items["boj2019"] and "should be explicitly credited" in allitems["bojchron"]
    for key, words in (("minsky1992", "Copyright © Levy Economics Institute 1992-2013 All rights reserved"),
                       ("godley1999", "Copyright © 1999 by The Jerome Levy Economics Institute."),
                       ("godley2007", "Copyright © The Levy Economics Institute 2007 All rights reserved."),
                       ("igm2019", "© 2026 Clark Center Forum . All Rights Reserved.")):
        assert words in items[key], key
    assert "网页把日期写作 1999 年 1 月 1 日" in items["godley1999"] and "表 2 的表头印$\\iota=.2$" in items["godley2007"]
    # every document is named by its URL and SHA-256
    for key, s in m["sources"].items():
        body = allitems[ITEM_OF[key]]
        assert unescape(s["url"]) in unescape(body), key
        assert s["sha256"] in body, key
    # the pages of each work, as the snapshot's rows have them
    for item, srcs in PAGED.items():
        src = srcs[0]
        off = OFFSETS[src]
        tail = f"印刷页码 = PDF 页码 {'+' if off > 0 else '−'} {abs(off)}" if off else "印刷页码与 PDF 页码相同"
        want = (f"第 {pages(src, r'p. (\d+) \(PDF p. \d+\)')} 页（PDF 第 {pages(src, r'p. \d+ \(PDF p. (\d+)\)')} 页；"
                f"{tail}）")
        assert want in allitems[item], (item, want)
        for (s_, n), label in FRONT.items():
            if s_ == src:
                assert f"{FRONT_ZH[label]}（PDF 第 {n} 页）" in allitems[item], (item, label)
    assert f"PDF 第 {pages('wray98_63', r'PDF p. (\d+)')} 页（工作论文不印页码）" in allitems["wray1998"]
    # the other chapters' items say what this chapter uses
    for item in OTHERS:
        assert "第 63 章另用" in allitems[item], item
    cited = {k.strip() for c in re.findall(r"\\cite\{([^}]+)\}", tex_text()) for k in c.split(",")}
    assert cited <= set(allitems), sorted(cited - set(allitems))
    own = set(items)
    others = cited - own
    assert others == OTHERS, sorted(others ^ OTHERS)
    assert own <= cited, sorted(own - cited)
    print(f"ok {len(cited)} works cited, {len(items)} in the bibliography block of Chapter 63")


MARKERS = {"本书的解读": 27, "本书的计算": 21, "本书的推导": 5, "本书的概括": 23, "本书的设定": 4, "本书的核对": 13}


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
                "数据显示", "调查显示", "正文说", "演讲里写", "条约说", "年报说", "报告提出", "法令要求", "报告用",
                "大事记说", "幻灯片说", "演示文稿说", "证词说", "数据就是", "方案说", "要旨说", "调查说"):
        assert bad not in t, bad
    frame = re.compile(r"按[^，。；“”]{0,40}?的(?:说法|转述|解释|估计|叙述|描述|判断|概括|统计|数|记录|计算|整理|表|指数|数据库|定义|分类|综述|数据|区分|说明|模型|汇率|大事记|写法|日平均|月平均|口径)")
    for s in re.split(r"(?<=[。？！])|\n", re.sub(r"“[^”]*”", "“”", main_)):
        assert len(frame.findall(s)) <= 1, s
    # the two debates are left open, each side with its best reply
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
    assert t.count("\\begin{compare}") == 2 and t.count("\\begin{case}") == 1 and t.count("\\begin{pitfall}") == 1
    assert t.count("\\cmpsum{") == 2
    assert t.count("\\begin{deeper}[史料说明]") == 1 and t.count("\\begin{deeper}") == 1
    assert t.count("\\begin{keyeq}") == 3 and t.count("\\begin{equation}") == 0 and t.count("\\begin{align}") == 0
    assert t.count("\\begin{example}") == 2 and t.count("\\fig{") == 3 and t.count("\\begin{table}") == 0
    for label in ("fig:minsky_ponzi", "fig:minsky_balances", "fig:minsky_sfc"):
        assert f"\\figref{{{label}}}" in t, label
    # the symbols of Appendix B: no stars, no e^{...}
    assert not re.findall(r"\^\{?\*", t) and "e^{" not in t
    # the case box is outside the United States and the United Kingdom
    box = t[t.index("\\begin{case}"):t.index("\\end{case}")]
    assert "阿根廷" in box
    print("ok " + "，".join(f"{w_} {t.count(w_)}" for w_ in MARKERS))


def main() -> None:
    df = _rows()
    F, Y, Q = facts(), years(), quotes()
    check_readings(_own())
    check_text(df)
    for part in (guide, opening, world, fih, balances_text, sfc_text, high_rate, mmt, case, japan, debate, sources_box,
                 legacy, takeaways, selfcheck, ending, headings, captions):
        part(F, Y, Q)
    example_ponzi(F)
    example_sfc(F)
    minsky_model()
    sfc_model(F)
    arithmetic()
    figures_data()
    book(F, Q)
    witnesses(F, Q)
    counts()
    coverage()
    anchors(str(TEX), set(df["id"]), script=Path(__file__))


if __name__ == "__main__":
    main()
