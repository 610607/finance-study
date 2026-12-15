"""Chapter 62 (全球失衡与大缓和): every number and every quotation in zh/ch62_moderation.tex.

    python3 checks/check_ch62.py

Inputs:
  moderation_facts              quotations of the chapter's sources with their page: Bernanke's remarks of 2004 and
                                2005 and Greenspan's of 1996, 2002 and 2005 (the Federal Reserve Board's website),
                                Stock and Watson (2003), Kahn, McConnell and Perez-Quiros (2002), Blanchard and Simon
                                (2001), Ahmed, Levin and Wilson (2002), Bernanke and Gertler (1999), Rajan (2005), Kohn
                                (2005), Obstfeld and Rogoff (2009), Borio and Disyatat (2011), Borio and Lowe (2002) and
                                Shiller's data page. data/fetch/verify_web_quotes.py checks the quotations;
                                data/fetch/moderation62.py fetches the documents and checks each quotation on its page
  moderation_us                 the BEA's quarterly real GDP and GDP deflator, 1947-2007
  moderation_rates              H.15: the monthly federal funds rate and 10-year Treasury yield, 1999-2007
  moderation_wdi                the World Bank's current accounts and reserves of eight economies, 1990-2007
  moderation_shiller            Shiller's monthly S&P price, dividend, GS10, real price and CAPE, 1881-2007
  moderation_home               Shiller's real home price index, 1890-2007
  REUSED                        Dooley, Folkerts-Landau and Garber (Chapter 5), Blanchard and Gali (Chapter 47), the
                                terms of the BEA, the Federal Reserve Board and the World Bank, checked by the scripts
                                of their chapters
  zh/...                        the statements of other chapters that this chapter repeats (EVENTS); the chapters that
                                point here (POINTERS)

This script

1. reads the numbers of every row of moderation_facts from its quotation by the rules of READINGS (or every figure,
   for the rows of ALL) and compares them with the value column;
2. finds every “…” of the text among the renderings of TRANSLATIONS, and the words of the source each one renders
   (KEYWORDS) in the rows; the quotations stay short;
3. checks each number of the text with said(): the phrase is in the text and each number is the value of a row, a
   result of the book's models or of its measures on the data; every Arabic number of the text must lie in a phrase
   said() read (coverage()); every chain a = b of plain arithmetic in the text's math holds (arithmetic());
4. checks the Taylor-curve model (SciPy's minimize_scalar for the central bank's choice), the autoregressions
   (statsmodels' AutoReg; SciPy's solve_discrete_lyapunov for the variance they imply), the two-region capital
   market (SciPy's brentq), the direction words of the compare boxes, the data of the figures (figsrc/fig_ch62.py
   imports them from here), the life dates, what other chapters tell, the licences and the bibliography block;
5. lists the rows no "% 据:" anchor of the text names (common.anchors).

Set CH62_TEX to a scratch copy of the chapter to run the checks on it (mutation tests).
"""
from __future__ import annotations
import math
import os
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.linalg import solve_discrete_lyapunov
from scipy.optimize import brentq, minimize_scalar
from statsmodels.tsa.ar_model import AutoReg

from common import ROOT, anchors, load_snapshot, quoted

TEX = Path(os.environ.get("CH62_TEX", ROOT / "zh" / "ch62_moderation.tex"))    # a scratch copy for mutation tests
GUIDE = "经济波动为什么变小了？平静之下积累了什么？"
NEXT = "稳定本身为什么会孕育不稳定？"                                       # Chapter 63's guide question
FETCH = "data/fetch/moderation62.py"
SNAP = "moderation_facts"
DATA = ("moderation_us", "moderation_rates", "moderation_wdi", "moderation_shiller", "moderation_home")
# the rows of other snapshots this chapter relies on, with the script that fetches each snapshot
REUSED = {"external_facts": ("data/fetch/verify_web_quotes.py", ("dfg_periphery", "dfg_asia")),
          "oil_facts": ("data/fetch/oil47.py", ("bg_four", "bg_all")),
          "latamdebt_facts": ("data/fetch/latamdebt51.py", ("frb_public",)),
          "rbc_facts": ("data/fetch/rbc53.py", ("bea_pd",)),
          "credibility_facts": ("data/fetch/credibility49.py", ("wdi_license",))}


# ---------------------------------------------------------------------------------------------------
# Loaders
@lru_cache(maxsize=None)
def _own() -> pd.DataFrame:
    df, m = load_snapshot(SNAP, dtype=str, keep_default_na=False)
    assert 62 in m["used_in"] and m["fetch"] == FETCH
    assert df["id"].is_unique
    return df


@lru_cache(maxsize=None)
def _rows() -> pd.DataFrame:
    """The rows of moderation_facts and the rows of other snapshots that the chapter relies on."""
    parts = [_own().assign(snapshot=SNAP)]
    for name, (fetch, ids) in REUSED.items():
        df, m = load_snapshot(name, dtype=str, keep_default_na=False)
        assert 62 in m["used_in"] and m["fetch"].startswith(fetch), name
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


# the years of the papers, from their versions (checked in check_readings)
BS01, SW03, KMP02, ALW02, BG99, RJ05, OR09, BD11, BL02 = 2001, 2003, 2002, 2002, 1999, 2005, 2009, 2011, 2002


# ---------------------------------------------------------------------------------------------------
# The data
@lru_cache(maxsize=None)
def us() -> pd.DataFrame:
    df, m = load_snapshot("moderation_us", parse_dates=["date"])
    assert 62 in m["used_in"] and m["fetch"] == FETCH
    return df.set_index("date")


def q(date: str) -> pd.Timestamp:
    return pd.Timestamp(date)


@lru_cache(maxsize=None)
def growth() -> pd.Series:
    """The growth of real GDP at an annual rate, 400 ln(Y_t / Y_{t-1}), per cent."""
    return (400 * np.log(us()["A191RX"]).diff()).dropna()


@lru_cache(maxsize=None)
def inflation_q() -> pd.Series:
    """The quarterly rise of the GDP deflator at an annual rate, 400 ln(P_t / P_{t-1}), per cent."""
    return (400 * np.log(us()["A191RD"]).diff()).dropna()


@lru_cache(maxsize=None)
def four(col: str) -> pd.Series:
    """The four-quarter change 100 ln(X_t / X_{t-4}), per cent."""
    return (100 * np.log(us()[col]).diff(4)).dropna()


def sd(s: pd.Series, start: str, end: str) -> float:
    return float(s[q(start):q(end)].std(ddof=1))


def mean(s: pd.Series, start: str, end: str) -> float:
    return float(s[q(start):q(end)].mean())


PRE, POST, SW_END = ("1960-01-01", "1983-10-01"), ("1984-01-01", "2007-10-01"), ("1984-01-01", "2002-10-01")
WINDOW = 20


@lru_cache(maxsize=None)
def rolling() -> tuple[pd.Series, pd.Series]:
    """The standard deviation of the last 20 quarters (t - 19 to t), of growth and of quarterly inflation."""
    return growth().rolling(WINDOW).std().dropna(), inflation_q().rolling(WINDOW).std().dropna()


@lru_cache(maxsize=None)
def rates() -> pd.DataFrame:
    df, m = load_snapshot("moderation_rates", parse_dates=["date"])
    assert 62 in m["used_in"] and m["fetch"] == FETCH
    return df.set_index("date")


def rate(col: str, month: str) -> float:
    return float(rates().loc[q(month + "-01"), col])


@lru_cache(maxsize=None)
def wdi() -> pd.DataFrame:
    df, m = load_snapshot("moderation_wdi")
    assert 62 in m["used_in"] and m["fetch"] == FETCH
    return df


def w(ind: str, c: str, y: int) -> float:
    s = wdi()[(wdi().indicator == ind) & (wdi().countrycode == c) & (wdi().year == y)]["value"]
    assert len(s) == 1, (ind, c, y)
    return float(s.iloc[0])


CA, CAG, RES = "BN.CAB.XOKA.CD", "BN.CAB.XOKA.GD.ZS", "FI.RES.TOTL.CD"
SURPLUS5 = ("CHN", "DEU", "JPN", "SAU", "RUS")


def bn(c: str, y: int, ind: str = CA) -> float:
    """Billions of US dollars."""
    return w(ind, c, y) / 1e9


def yi(c: str, y: int, ind: str = CA) -> float:
    """亿美元 (0.1 billion)."""
    return w(ind, c, y) / 1e8


@lru_cache(maxsize=None)
def stocks() -> pd.DataFrame:
    df, m = load_snapshot("moderation_shiller", parse_dates=["date"])
    assert 62 in m["used_in"] and m["fetch"] == FETCH
    return df.set_index("date")


def st(col: str, month: str) -> float:
    return float(stocks().loc[q(month + "-01"), col])


@lru_cache(maxsize=None)
def homes() -> pd.DataFrame:
    df, m = load_snapshot("moderation_home", dtype={"month": "Int64"})
    assert 62 in m["used_in"] and m["fetch"] == FETCH
    return df


def spread(month: str) -> float:
    """The long rate less the dividend yield, i - Z/P, percentage points (Chapter 58's equation with Z the dividend)."""
    return st("gs10", month) - 100 * st("dividend", month) / st("price", month)


# ---------------------------------------------------------------------------------------------------
# 1. Readings of the quotations
SMALL = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
         "ten": 10, "twenty": 20, "thirty": 30, "zero": 0}


def cardinal(s: str) -> float:
    """An English cardinal: 'three', 'thirty-one'."""
    return float(sum(SMALL.get(w, 0) for w in s.lower().replace("-", " ").split()))


def figure(s: str) -> float:
    """'1,295,000', '.93', '-0.4', '−5.0' and full-width digits."""
    return float(unicodedata.normalize("NFKC", s).replace(",", "").replace("−", "-"))


def mixed(s: str) -> float:
    """A mixed number as printed: '5-1/2' is 5.5."""
    a, b = s.split("-")
    n, d = b.split("/")
    return float(a) + float(n) / float(d)


HOW = {"num": figure, "card": cardinal, "mixed": mixed}
FIGURES = re.compile(r"((?<![\w)%.,])[-−])?(\d[\d,]*(?:\.\d+)?|\.\d+)")
# id -> [(phrase, how)], in order. A phrase 'context|word' is searched as a whole and read from `word`. The rows that
# neither READINGS nor ALL names read nothing.
READINGS: dict[str, list[tuple[str, str]]] = {
    'b4_head': [('February |20', 'num'), (', |2004', 'num')],
    'b4_three': [('|Three', 'card')],
    'b4_return': [('the |1970', 'num')],
    'b4_mideast': [('the |1970', 'num')],
    'b4_coef': [('less than |1', 'num'), ('before |1979', 'num'), ('greater than |1', 'num')],
    'b4_lessons': [('the |1970', 'num')],
    'b4_placid': [('the |1990', 'num')],
    'b4_simulate': [('after |1984', 'num'), ('pre-|1979', 'num')],
    'b4_worse': [('after |1984', 'num'), ('pre-|1979', 'num')],
    'b5_date': [('March |10', 'num'), (', |2005', 'num')],
    'b5_635': [('first |three', 'card'), ('of |2004', 'num'), ('$|635', 'num'), ('about |5-1/2', 'mixed')],
    'g96_head': [('December |5', 'num'), (', |1996', 'num')],
    'g02_head': [('August |30', 'num'), (', |2002', 'num')],
    'g05_head': [('February |16', 'num'), (', |2005', 'num')],
    'g05_title': [('February |16', 'num'), (', |2004', 'num')],
    'g05_150': [('by |150', 'num')],
    'sw_third': [('over |four', 'card'), ('during |1984', 'num'), ('to |2002', 'num'), ('during |1960', 'num'),
                 ('to |1983', 'num')],
    'sw_again': [('the |1970', 'num')],
    'sw_break': [('date of |1984', 'num')],
    'km_half': [('early |1980', 'num')],
    'bs_expansions': [('EARLY |1980', 'num'), ('through |two', 'card'), ('from |1982', 'num'), ('to |1990', 'num'),
                      ('lasted |thirty-one', 'card')],
    'bs_fortieth': [('in |1991', 'num')],
    'bs_factor': [('factor of |three', 'card')],
    'aw_three': [('|Three', 'card'), ('since |1984', 'num')],
    'aw_infl': [('post-|1984', 'num')],
    'bl_rolling': [('for |1985', 'num'), ('until |1985', 'num')],
    'bl_80': [('almost |80', 'num'), ('around |18', 'num')],
    'bl_japan': [('late |1980', 'num')],
    'sw_taylor': [('Taylor (|1979', 'num')],
    'bs_window': [('window of |twenty', 'card'), ('t - |19', 'num')],
    'bs_steady': [('in the |1950', 'num'), ('in the |1970', 'num'), ('early |1980', 'num'), ('late |1980', 'num'),
                  ('and the |1990', 'num')],
    'bl_4pp': [('around |4', 'num')],
    'sw_taylorref': [('Econometrica |47', 'num'), (', |1979', 'num')],
    'kn_2001': [('of |2001', 'num')],
    'or_connected': [('the |2000', 'num')],
    'or_inv45': [('the |2000', 'num'), ('over |45', 'num')],
    'or_july2005': [('July |2005', 'num')],
    'or_after': [('starting in |2004', 'num'), ('Bernanke (|2005', 'num')],
    'or_invest': [('late |1990', 'num'), ('mid-|2000', 'num')],
    'or_reserves': [('in |2004', 'num')],
    'sh_data': [('January |1871', 'num')],
    'or_policies': [('the |2000', 'num')],
}
# the rows whose every figure is read (a minus sign read where it stands before a figure)
ALL = ('b5_96_00', 'b5_saving', 'b5_twin', 'b5_293', 'b5_wealth', 'b5_t1_de', 'b5_t1_cn', 'g02_150', 'bl_thresholds',
       'or_china11', 'or_germany', 'bd_10_34')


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


N_QUOTED = 54
# printed page = PDF page + offset
OFFSETS = {"sw03_62": -1, "kmp02_62": 182, "bs01_62": 134, "alw02_62": -2, "bg99_62": 76, "rajan05_62": 312,
           "kohn05_62": -1, "or09_62": 130, "bd11_62": -6, "bl02_62": -6}
FRONT = {("alw02_62", 2): "abstract", ("bl02_62", 2): "copyright page", ("bl02_62", 3): "abstract",
         ("bd11_62", 3): "abstract, p. iii"}
FRONT_ZH = {"abstract": "摘要", "copyright page": "版权页", "abstract, p. iii": "第 iii 页的摘要"}
WEB = ("bern04_62", "bern05_62", "gs96_62", "gs02_62", "gs05_62", "shillerpg_62")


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
    assert "English cardinals" in notes and "'5-1/2' (rule 'mixed') as 5.5" in notes
    assert set(src) == set(df["file"]), sorted(set(src) ^ set(df["file"]))
    # printed pages against PDF pages; the web pages
    for r in df.itertuples():
        fmt = src[r.file]["format"]
        if r.file in WEB:
            assert r.juan == "web page" and fmt == "html", (r.id, r.juan)
            continue
        assert fmt == "pdf", r.id
        g = re.fullmatch(r"p\. (\d+) \(PDF p\. (\d+)\)", r.juan)
        if g:
            assert int(g.group(1)) == int(g.group(2)) + OFFSETS[r.file], (r.id, r.juan)
            continue
        g = re.fullmatch(r"(.+) \(PDF p\. (\d+)\)", r.juan)
        assert g and FRONT[(r.file, int(g.group(2)))] == g.group(1), (r.id, r.juan)
    for key in ("bern04_62", "bern05_62", "gs96_62", "gs02_62", "gs05_62"):
        assert "row frb_public of latamdebt_facts" in version(key) and "public domain" in version(key), key
    # the years of the papers
    assert "Brookings Papers on Economic Activity 2001(1), pp. 135-174" in version("bs01_62")
    assert "Jackson Hole, August 2003" in version("sw03_62")
    assert "8(1), May 2002, pp. 183-202" in version("kmp02_62")
    assert "Discussion Paper 730, July 2002" in version("alw02_62")
    assert "Jackson Hole, 1999), pp. 77-128" in version("bg99_62")
    assert "Jackson Hole, 2005), pp. 313-369" in version("rajan05_62")
    assert "Jackson Hole, 27 August 2005" in version("kohn05_62")
    assert "Federal Reserve Bank of San Francisco, 2009), pp. 131-172" in version("or09_62")
    assert "BIS Working Papers No 346, May 2011" in version("bd11_62")
    assert "BIS Working Papers No 114, July 2002" in version("bl02_62")
    assert "(the title of the page prints 2004)" in version("gs05_62")
    print(f"ok {len(df)} rows; {len(READINGS)} read by rules, {len(ALL)} read whole")


# ---------------------------------------------------------------------------------------------------
# 2. The quotations of the text: each “…” is a rendering of words of rows
TRANSLATIONS = {
    "大缓和": ("b4_dubbed",),
    "战争储备金": ("b5_warchest",),
    "美国制造": ("b5_usa",),
    "双赢": ("or_winwin",),
    "非理性繁荣": ("g96_ie",),
    "追逐收益": ("rj_yield",),
    "过度弹性": ("bd_excess",),
}
# the words of the source each rendering renders, in the quotation
KEYWORDS = {
    "b4_dubbed": ["\"the Great Moderation.\""],
    "b5_warchest": ["\"war chests\""],
    "b5_usa": ["\"made in the U.S.A.\""],
    "or_winwin": ["\"win-win\""],
    "g96_ie": ["irrational exuberance"],
    "rj_yield": ["\"search for yield\""],
    "bd_excess": ["\"excess elasticity\""],
}


def tex_text() -> str:
    return "\n".join(l for l in TEX.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("%"))


def text_quotations() -> list[str]:
    """The “…” of the text; the chapter's questions are in the guide and close the opening (checked by opening())."""
    t = tex_text().rstrip()
    assert t.endswith(NEXT), "the last words are not Chapter 63's question"
    assert t.count(GUIDE) == 2, "the questions are not in the guide and the opening"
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
    assert not re.findall(r"《[^》]*》", t)
    for para in t.split("\n"):
        assert len(re.findall(r"“[^”]*”", para)) <= 2, para[:60]
    print(f"ok {n} quotations of the text found in the snapshots ({len(used)} distinct)")


# ---------------------------------------------------------------------------------------------------
# 3. Numbers: said() and the parts of the text it does not read
AMOUNT = re.compile(r"(\d[\d,]*(?:\.\d+)?)")
# what is not a number of the story: labels, citations, cross-references, the key equations (models() reads them), the
# sub- and superscripts of the math, the numbers of the parts of an example
MASKS = [re.compile(r"\\begin\{keyeq\}.*?\\end\{keyeq\}", re.DOTALL),
         re.compile(r"\\(?:label|cite|chref|secref|figref|tabref|exref|eqref|ref|nameref|url|fig)\{[^}]*\}"),
         re.compile(r"_\{[^}]*\}|_\d"),
         re.compile(r"\^\{[^}]*\}|\^\d"),
         re.compile(r"\{(?:fig|tab):[^}]*\}"),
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
# 4a. The Taylor curve: π = κy + ε, y = -θε + (1-φ)u, ε and u uncorrelated
EQ_TAYLOR = ("\\pi_t=\\kappa\\, y_t+\\varepsilon_t,\\qquad y_t=-\\theta\\,\\varepsilon_t+(1-\\phi)\\,u_t,\\qquad "
             "\\sigma_\\pi+\\kappa\\,\\sigma_y=\\sigma_\\varepsilon\\quad(\\phi=1,\\ 0\\le\\theta\\le 1/\\kappa) ."
             "\\label{eq:mod-taylor}")
EQ_AR = "g_t=c+\\sum_{j=1}^{4}a_j\\, g_{t-j}+e_t,\\qquad \\sigma_g=m(a_1,\\dots,a_4)\\,\\sigma_e .\\label{eq:mod-ar}"
EQ_GLUT = ("CA=a+b\\,r,\\qquad CA^{f}=a^{f}+b\\,r,\\qquad CA+CA^{f}=0\\ \\Rightarrow\\ r=-\\frac{a+a^{f}}{2b} ."
           "\\label{eq:mod-glut}")
KAPPA, S_EPS, S_U, PHI, LAM, LAM_HI = 0.5, 2.0, 2.0, 0.5, 4.0, 12.0


def taylor(theta: float, kappa: float = KAPPA, se: float = S_EPS, su: float = S_U, phi: float = PHI) -> tuple[float, float]:
    """(σ_y, σ_π) for the policy θ, φ."""
    vy = theta ** 2 * se ** 2 + (1 - phi) ** 2 * su ** 2
    vp = (1 - kappa * theta) ** 2 * se ** 2 + kappa ** 2 * (1 - phi) ** 2 * su ** 2
    return math.sqrt(vy), math.sqrt(vp)


def theta_star(lam: float, kappa: float = KAPPA, se: float = S_EPS, su: float = S_U, phi: float = PHI) -> float:
    """The θ that minimizes E[y² + λπ²], by SciPy; it equals λκ/(1+λκ²) (the book's derivation)."""
    loss = lambda th: taylor(th, kappa, se, su, phi)[0] ** 2 + lam * taylor(th, kappa, se, su, phi)[1] ** 2
    th = minimize_scalar(loss, bounds=(0.0, 1.0 / kappa), method="bounded", options={"xatol": 1e-10}).x
    assert abs(th - lam * kappa / (1 + lam * kappa ** 2)) < 1e-6, th
    return th


def simulated(theta: float, phi: float, n: int = 400_000, seed: int = 62) -> tuple[float, float]:
    """The same standard deviations from simulated shocks (a check of the variance formulas)."""
    rng = np.random.default_rng(seed)
    eps, u = rng.normal(0, S_EPS, n), rng.normal(0, S_U, n)
    y = -theta * eps + (1 - phi) * u
    return float(y.std()), float((KAPPA * y + eps).std())


@lru_cache(maxsize=None)
def taylor_points() -> dict[str, tuple[float, float]]:
    """A and the three changes: (σ_π, σ_y)."""
    th = theta_star(LAM)
    th_hi = theta_star(LAM_HI)
    out = {}
    y, p = taylor(th)
    out["A"] = (p, y)
    y, p = taylor(th_hi)
    out["1"] = (p, y)
    y, p = taylor(th, phi=1.0)
    out["2"] = (p, y)
    y, p = taylor(th, se=S_EPS / 2, su=S_U / 2)
    out["3"] = (p, y)
    return out


def taylor_model() -> None:
    say(EQ_TAYLOR)
    th, th_hi = theta_star(LAM), theta_star(LAM_HI)
    # the variance formulas against a simulation
    for theta, phi in ((th, PHI), (th_hi, 1.0)):
        a, b = taylor(theta, phi=phi), simulated(theta, phi)
        assert abs(a[0] - b[0]) < 0.02 and abs(a[1] - b[1]) < 0.02, (a, b)
    # the frontier: with φ = 1 and 0 ≤ θ ≤ 1/κ, σ_π + κσ_y = σ_ε
    for theta in np.linspace(0, 1 / KAPPA, 9):
        y, p = taylor(theta, phi=1.0)
        assert abs(p + KAPPA * y - S_EPS) < 1e-12
    pts = taylor_points()
    pA, yA = pts["A"]
    assert pA + KAPPA * yA > S_EPS                                     # A lies beyond the curve
    p1, y1 = pts["1"]
    assert p1 < pA and y1 > yA                                         # a move along the trade-off
    p2, y2 = pts["2"]
    assert p2 < pA and y2 < yA and abs(p2 + KAPPA * y2 - S_EPS) < 1e-12  # onto the curve
    p3, y3 = pts["3"]
    assert abs(p3 - pA / 2) < 1e-12 and abs(y3 - yA / 2) < 1e-12       # both halved
    # the self-check: θ = 1/κ stabilizes inflation, σ_y = θσ_ε
    y, p = taylor(1 / KAPPA, phi=1.0)
    assert p == 0 and y == 1 / KAPPA * S_EPS
    print(f"ok the Taylor curve: θ* = {th:.3f}, {th_hi:.3f}; A ({pA:.3f}, {yA:.3f}), 1 ({p1:.3f}, {y1:.3f}), "
          f"2 ({p2:.3f}, {y2:.3f}), 3 ({p3:.3f}, {y3:.3f})")


# 4b. The autoregressions
@lru_cache(maxsize=None)
def ar_fit(start: str, end: str) -> tuple[np.ndarray, float, float]:
    """(coefficients a_1..a_4, σ_e, m): statsmodels' AutoReg with four lags and a constant on the growth rate from start
    to end (the four quarters before start as presample); σ_e the residual standard deviation with the degrees of
    freedom; m = sqrt of the first element of the solution of P = A P A' + e1 e1' (SciPy)."""
    g = growth()
    i0, i1 = g.index.get_loc(q(start)) - 4, g.index.get_loc(q(end)) + 1
    res = AutoReg(g.iloc[i0:i1].to_numpy(), lags=4, trend="c").fit()
    assert res.nobs == i1 - i0 - 4
    a = np.asarray(res.params[1:])
    s = math.sqrt(float(res.resid @ res.resid) / res.df_resid)
    A = np.zeros((4, 4))
    A[0] = a
    A[1:, :-1] = np.eye(3)
    assert max(abs(np.linalg.eigvals(A))) < 1                          # stationary
    Q = np.zeros((4, 4))
    Q[0, 0] = 1.0
    m = math.sqrt(solve_discrete_lyapunov(A, Q)[0, 0])
    return a, s, m


def ar_results() -> dict[str, float]:
    _, s1, m1 = ar_fit(*PRE)
    _, s2, m2 = ar_fit(*POST)
    return {"s_pre": s1, "m_pre": m1, "s_post": s2, "m_post": m2, "cf_pre_dyn": s2 * m1, "cf_post_dyn": s1 * m2,
            "m_rise": 100 * (m2 / m1 - 1), "actual_post": sd(growth(), *POST)}


def ar_model() -> None:
    say(EQ_AR)
    r = ar_results()
    assert r["m_post"] > r["m_pre"] and r["cf_pre_dyn"] < r["actual_post"]
    # almost all of the decline comes from the shocks: with the earlier dynamics and the later shocks, the decline is
    # more than nine-tenths of the actual one
    actual_pre = sd(growth(), *PRE)
    assert (actual_pre - r["cf_pre_dyn"]) / (actual_pre - r["actual_post"]) > 0.9
    print("ok the autoregressions: " + ", ".join(f"{k} {v:.3f}" for k, v in r.items()))


# 4c. The two-region capital market
def glut(a: float, af: float, b: float = 1.0) -> tuple[float, float]:
    """(r, CA): the rate that clears the world market, by brentq, and the home current account."""
    r = brentq(lambda x: (a + b * x) + (af + b * x), -100, 100)
    assert abs(r + (a + af) / (2 * b)) < 1e-12
    return r, a + b * r


A0, AF0 = -4.0, -2.0


def glut_model() -> None:
    say(EQ_GLUT)
    r0, c0 = glut(A0, AF0)
    r1, c1 = glut(A0, 0.0)
    r2, c2 = glut(-6.0, AF0)
    r3, c3 = glut(-6.0, 0.0)
    assert c1 == c2 and r1 < r0 < r2 and r3 == r0 and c3 < c1
    print(f"ok the two regions: r {r0:g}, {r1:g}, {r2:g}, {r3:g}; CA {c0:g}, {c1:g}, {c2:g}, {c3:g}")


# ---------------------------------------------------------------------------------------------------
# 5. The text, section by section
def guide(F, Y, Q):
    said("用数据描述 1984—2007 年美国产出与通胀波动的下降", 1984, 2007)
    said("概括伯南克 2005 年的全球储蓄过剩论", Y["b5_head"])
    assert "\\guidequestion{" + GUIDE in tex_text()


def opening(F, Y, Q):
    h = F["b4_head"]
    has("b4_head", "February 20, 2004", "Eastern Economic Association, Washington, DC", "Governor")
    said("2004 年 2 月 20 日，美联储理事伯南克（Ben Bernanke，1953— ）在华盛顿的东部经济学会会议上讲话", h[1], 2, h[0], 1953)
    said("他引 Blanchard 与 Simon 2001 年的研究说，1980 年代中期以来，美国季度产出增长的标准差降了一半", BS01, 1980)
    has("b4_bs", "since the mid-1980s", "declined by half")
    has("b4_bs", "about two thirds")
    s_pre, s_post = sd(growth(), *PRE), sd(growth(), *POST)
    said("实际 GDP 季度增长率折成年率以后，1960—1983 年的标准差是 4.3 个百分点", 1960, 1983, s_pre)
    assert s_post < s_pre / 2
    said("1984—2007 年是 2.0 个百分点，少了一半多", 1984, 2007, s_post)
    has("b4_bs", "quarterly inflation")
    i_pre, i_post = sd(inflation_q(), *PRE), sd(inflation_q(), *POST)
    assert 0.62 < 1 - i_post / i_pre < 0.72                               # 约三分之二
    said("GDP 平减指数的季度涨幅也折成年率，标准差从 2.8 个百分点降到 0.9 个百分点，降了约三分之二", i_pre, i_post)
    b = F["b5_635"]
    said("伯南克 2005 年说，2004 年前三个季度，美国的经常账户逆差按年率是 6,350 亿美元，约占 GDP 的 5.5\\%",
         Y["b5_head"], b[1], 10 * b[2], b[3])
    assert b[0] == 3
    c = F["b5_96_00"]
    said("1996 年它只有 1,200 亿美元，占 GDP 的 1.5\\%", c[2], 10 * c[0], c[1])
    said("按世界银行的数据，2006 年美国的逆差是 8,032 亿美元", 2006, -yi("USA", 2006))
    s5 = sum(yi(c_, 2006) for c_ in SURPLUS5)
    assert abs(s5 / -yi("USA", 2006) - 1) < 0.05                       # 与它相当
    said("中国、德国、日本、沙特阿拉伯与俄罗斯这一年的顺差合计 7,706 亿美元，与它相当", s5)
    say("\\chref{ch:emcrises}讲过，危机以后新兴市场的钱开始流向发达国家", "问题由此而来：" + GUIDE)


def world(F, Y, Q):
    said("1979 年以后的通胀系数明显大于 1", 1979, 1)
    e = F["bs_expansions"]
    said("1980 年代初以来美国有过两次长扩张", e[0])
    assert e[1] == 2
    said("第一次从 1982 年到 1990 年，持续 31 个季度", e[2], e[3], e[4])
    has("bs_fortieth", "fortieth quarter", "showing signs of faltering")
    said("第二次从 1991 年开始，虽已露出疲态，到他们写文章时已是第 40 个季度", F["bs_fortieth"][0], 40)
    has("b4_abroad", "with the recent exception of Japan")
    d = F["b5_293"]
    said("发展中国家的经常账户 1996 年合计逆差 880 亿美元，2003 年合计顺差 2,050 亿美元", d[3], 10 * d[0], d[4], 10 * d[1])
    has("b5_293", "collective deficit of $88 billion to a surplus of $205 billion")
    has("b5_crises", "in the past decade or so")
    said("中国的储备（含黄金）2000 年是 1,718 亿美元，2007 年是 15,464 亿美元", 2000, yi("CHN", 2000, RES), 2007,
         yi("CHN", 2007, RES))


def data_text(F, Y, Q):
    said("Blanchard 与 Simon 用 20 个季度的窗口，第$t$季度的标准差用第$t-19$到第$t$季度的数据估计", *F["bs_window"])
    rg, rp = rolling()
    assert rg.index[0] == q("1952-01-01") and rg.idxmin() >= q("1984-01-01")
    assert rp[q("1984-01-01"):].mean() < rp[:q("1983-10-01")].mean()
    said("按同样的窗口，1984 年以后产出增长的波动降到 1952 年以来的最低水平，通胀的波动也一起下降", 1984, 1952)
    has("bs_steady", "started in the 1950s")
    said("Blanchard 与 Simon 说，从 1950 年代算起，季度产出增长的标准差降到原来的三分之一", F["bs_steady"][0])
    assert F["bs_factor"] == [3]
    said("Kahn、McConnell 与 Perez-Quiros 说，1980 年代初以来，美国实际 GDP 增长的波动比此前的战后时期降了一半",
         F["km_half"][0])
    has("km_half", "fallen by half")
    t = F["sw_third"]
    has("sw_third", "one-third less")
    said("Stock 与 Watson 用四个季度的增长率，说 1984—2002 年的标准差比 1960—1983 年少三分之一", t[1], t[2], t[3], t[4])
    a, b = sd(four("A191RX"), *PRE), sd(four("A191RX"), *SW_END)
    said("四季度增长率的标准差，1960—1983 年是 2.7 个百分点，1984—2002 年是 1.6 个百分点", 1960, 1983, a, 1984, 2002, b)
    assert 0.35 < 1 - b / a < 0.45 and 1 - b / a > 1 / 3                # 约四成，比三分之一多
    say("少了约四成，比 Stock 与 Watson 说的三分之一略多")
    said("各自估出的断点都在 1984 年", F["sw_break"][0])
    s = F["bs_steady"]
    said("这是从 1950 年代开始的几十年的逐步下降，1970 年代与 1980 年代初中断过，1980 年代末回到趋势上", s[0], s[1], s[2],
         s[3])
    said("GDP 平减指数的四季度涨幅，1960—1983 年平均 4.7\\%，1984—2007 年平均 2.5\\%", 1960, 1983,
         mean(four("A191RD"), *PRE), 1984, 2007, mean(four("A191RD"), *POST))
    assert sd(four("A191RD"), *POST) / sd(four("A191RD"), *PRE) < 0.3
    say("它的标准差降到原来的三成以下")


def why(F, Y, Q):
    assert F["b4_three"] == [3] and F["aw_three"][0] == 3
    said("回到 1970 年代的水平", F["b4_return"][0])
    has("b4_return", "return to the levels of the 1970s")
    has("km_swing", "twenty or thirty years ago")
    said("泰勒（John B. Taylor，1946 年生）1979 年画过这样的图", 1946, F["sw_taylor"][0])
    has("sw_taylor", "the frontier and point A estimated empirically")
    said("于是$\\sigma_y^2=\\theta^2\\sigma_\\varepsilon^2+(1-\\phi)^2\\sigma_u^2$，$\\sigma_\\pi^2=(1-\\kappa\\theta)^2"
         "\\sigma_\\varepsilon^2+\\kappa^2(1-\\phi)^2\\sigma_u^2$", 1, 1, 1)
    said("就得到$\\theta=\\lambda\\kappa/(1+\\lambda\\kappa^2)$", 1)
    say("两者落在式中的直线上，这就是这个模型里的泰勒曲线")
    # the steps of the derivation: π = (1-κθ)ε + κ(1-φ)u; with φ = 1, κσ_y + σ_π = σ_ε (taylor_model checks both)
    said("把第二式代入第一式，通胀等于$(1-\\kappa\\theta)\\varepsilon_t+\\kappa(1-\\phi)u_t$", 1, 1)
    said("需求冲击全部抵消（$\\phi=1$）时，$\\sigma_y=\\theta\\sigma_\\varepsilon$，$\\sigma_\\pi=(1-\\kappa\\theta)"
         "\\sigma_\\varepsilon$，前者乘以$\\kappa$加上后者，$\\theta$就消掉了", 1, 1)
    # the gain m: σ_g = m σ_e, so one more point of σ_e is m more points of σ_g
    said("冲击的标准差每大 1 个百分点，增长率的标准差就大$m$个百分点", 1)


def example_taylor(F):
    said("设$\\kappa=0.5$，两种冲击的标准差都是 2，央行只抵消一半的需求冲击（$\\phi=0.5$），$\\lambda=4$", KAPPA, S_EPS,
         PHI, LAM)
    assert S_U == S_EPS
    said("$\\lambda$提到 12", LAM_HI)
    pts = taylor_points()
    said("用 SciPy 的 minimize\\_scalar 求得$\\theta=1$", theta_star(LAM))
    said("这时$\\sigma_y=2.2$，$\\sigma_\\pi=1.1$", pts["A"][1], pts["A"][0])
    said("$\\lambda=12$时，$\\theta=1.5$", LAM_HI, theta_star(LAM_HI))
    said("通胀的标准差降到 0.7，产出缺口的升到 3.2，这是沿着取舍走", pts["1"][0], pts["1"][1])
    said("需求冲击全部抵消时，通胀与产出缺口的标准差降到 1 与 2，落到曲线上", pts["2"][0], pts["2"][1])
    said("两种冲击都减半时，两者也都减半，是 0.6 与 1.1，整条曲线向原点移", pts["3"][0], pts["3"][1])


def example_ar(F):
    r = ar_results()
    said("用 statsmodels 对 1960—1983 年与 1984—2007 年的季度增长率", 1960, 1983, 1984, 2007)
    said("冲击的标准差从 4.2 个百分点降到 1.9 个百分点，传导倍数反而大了约 5\\%", r["s_pre"], r["s_post"], r["m_rise"])
    said("反事实的标准差是 1.9 个百分点，比后一时期实际的 2.0 个百分点还低", r["cf_pre_dyn"], r["actual_post"])
    said("后一时期的传导配前一时期的冲击，是 4.6 个百分点", r["cf_post_dyn"])
    said("冲击若回到从前的大小，按后一时期的传导，增长率的标准差会是 4.6 个百分点", r["cf_post_dyn"])
    # 几乎全来自冲击变小: the earlier dynamics with the later shocks give no more than the later spread
    assert r["cf_pre_dyn"] <= r["actual_post"]
    say("下降几乎全来自冲击变小", "这里只比较点估计，没有计算抽样误差")
    has("sw_essential", "essentially all of the reduction in the variance of fourquarter GDP growth",
        "a reduction in the forecast error variance")
    say("Stock 与 Watson 也说，四季度增长率方差的下降几乎全部来自预测误差方差的下降")


def why2(F, Y, Q):
    s = F["b4_simulate"]
    has("b4_worse", "would clearly have been worse")
    said("1984 年以后若照 1979 年以前的方式制定货币政策", s[0], s[1])
    assert F["b4_worse"] == s
    said("国际环境也没有明显变得平静，1990 年代世界各地接连发生金融危机", F["b4_placid"][0])
    has("b4_placid", "Nor has the international economic environment become obviously more placid")
    c = F["b4_coef"]
    said("估计值从 1979 年以前小于 1 升到后来明显大于 1", c[1], c[0], c[2])
    has("b4_view", "though certainly not the only factor")


def glut_text(F, Y, Q):
    d = F["b5_date"]
    has("b5_date", "March 10, 2005")
    said("2005 年 3 月 10 日，伯南克在里士满的 Sandridge 讲座上", d[1], 3, d[0])
    sv = F["b5_saving"]
    said("1985 年美国的国民总储蓄占 GDP 的 18\\%，2004 年不到 14\\%", sv[0], sv[1], sv[4], sv[5])
    has("b5_saving", "less than 14 percent")
    tw = F["b5_twin"]
    said("1996—2000 年联邦预算有盈余，逆差却扩大了约 3,000 亿美元", tw[1], tw[2], 10 * tw[0])
    has("b5_aging", "aging populations")
    said("$a$与$a^{f}$概括两地储蓄与投资的意愿，单位是一地 GDP 的百分比，$b>0$", 0)


def example_glut(F):
    r0, c0 = glut(A0, AF0)
    r1, c1 = glut(A0, 0.0)
    r2, c2 = glut(-6.0, AF0)
    said("设$b=1$，$a=-4$，$a^{f}=-2$", 1, -A0, -AF0)
    said("$a^{f}$升到 0；或者美国少储蓄，$a$降到 −6", 0, 6)
    said("$r=3\\%$，美国的经常账户是 −1\\%", r0, c0)
    said("外国多储蓄时，利率降到 2\\%，美国的逆差扩大到 2\\%", r1, c1)
    said("美国少储蓄时，利率升到 4\\%，美国的逆差也是 2\\%", r2, c2)
    r3, c3 = glut(-6.0, 0.0)
    said("各变 2", 2)
    said("利率不变，仍是 3\\%", r3)
    said("美国的逆差扩大到 3\\%", c3)


def conundrum(F, Y, Q):
    h = F["g05_head"]
    has("g05_head", "February 16, 2005", "U.S. Senate")
    said("格林斯潘（Alan Greenspan，1926—2026）2005 年 2 月 16 日在参议院作证", 1926, 2026, h[1], 2, h[0])
    said("联储把联邦基金利率的目标提高了 150 个基点", F["g05_150"][0])
    f0, f1 = rate("ff", "2004-06"), rate("ff", "2005-06")
    l0, l1 = rate("gs10", "2004-06"), rate("gs10", "2005-06")
    # the release's name (the H.15 of the zip's URL), not a number
    assert "rel=H15" in load_snapshot("moderation_rates")[1]["documents"]["h15_62"]["url"]
    say("按 H.15 的月平均")
    said("按 H.15 的月平均，2004 年 6 月到 2005 年 6 月，联邦基金利率从 1.0\\% 升到 3.0\\%", None, 2004, 6, 2005, 6, f0, f1)
    said("同期十年期国债收益率从 4.7\\% 降到 4.0\\%", l0, l1)
    assert f1 > f0 and l1 < l0
    has("g05_cb", "foreign central banks", "pulling down longer-term yields")
    say("常有人举外国央行大量买进长期国债，说它推高了债券的价格，压低了长期收益率")
    has("g05_glacial", "difficult to attribute", "glacially increasing globalization")
    say("全球化推进得极慢，很难用它解释这几个月长期利率的下降")
    has("or_disagree", "essentially benign phenomenon")
    say("明确不同意失衡基本无害的说法")
    has("or_flaw", "fundamental flaw", "fundamentally perfect", "without risk")
    say("这类分析的根本缺陷，是假定发达国家特别是美国的资本市场基本完美，能毫无风险地承受越来越高的杠杆")
    said("Obstfeld 与 Rogoff 2009 年说", OR09)
    said("凯恩斯（John Maynard Keynes，1883—1946）当年要债权国分担调整", 1883, 1946)
    said("Dooley、Folkerts-Landau 与 Garber 2003 年说", Y["dfg_periphery"])
    has("dfg_periphery", "export-led growth supported by undervalued exchange rates, capital controls")
    has("dfg_asia", "reestablished the United States as the center country")
    said("给 2000 年代的四个原因", 2000)
    has("bg_four", "(a) good luck", "(d) improvements in monetary policy")
    has("bg_all", "all four have played an important role")
    say("他们认为四个都起了重要作用")
    said("2000 年代油价大涨，却没有 1970 年代的滞胀", 2000, 1970)
    said("沙特阿拉伯的经常账户顺差 2006 年占 GDP 的 27.4\\%", 2006, w(CAG, "SAU", 2006))
    said("2006 年沙特阿拉伯与俄罗斯的顺差合计 1,958 亿美元", 2006, yi("SAU", 2006) + yi("RUS", 2006))


def case(F, Y, Q):
    said("\\begin{case}{中国与德国 · 2000—2007 · 两个顺差}", 2000, 2007)
    for c in ("CHN", "DEU"):
        assert bn(c, 2007) > 3 * bn(c, 2003)                             # 从 2004 年起猛增
    said("两国的顺差都从 2004 年起猛增", 2004)
    said("中国的经常账户顺差 2000 年占 GDP 的 1.7\\%，2007 年是 9.8\\%", 2000, w(CAG, "CHN", 2000), 2007,
         w(CAG, "CHN", 2007))
    assert w(CAG, "DEU", 2000) < 0 < w(CAG, "DEU", 2007)
    said("德国 2000 年还有逆差，占 GDP 的 1.8\\%，2007 年是顺差 6.5\\%", 2000, w(CAG, "DEU", 2000), 2007,
         w(CAG, "DEU", 2007))
    two = yi("CHN", 2007) + yi("DEU", 2007)
    assert 0.75 < two / -yi("USA", 2007) < 0.85                          # 八成
    said("2007 年两国的顺差合计 5,802 亿美元，是美国逆差的八成", 2007, two)
    i = F["or_inv45"]
    said("中国的投资率在 2000 年代节节上升，危机时超过 45\\%", i[0], i[1])
    has("or_inv45", "its saving rate grew even faster")
    said("2005 年 7 月，中国让人民币小幅升值", F["or_july2005"][0], 7)
    has("or_july2005", "slightly revaluing the renminbi in July 2005", "temporary reprieve")
    said("中国的储备 2004 年是 6,229 亿美元", 2004, yi("CHN", 2004, RES))
    said("到 2007 年，它增加到约 2.5 倍", 2007, yi("CHN", 2007, RES) / yi("CHN", 2004, RES))
    said("2004 年起德国的顺差大增", F["or_germany"][0])
    has("or_germany", "Italy, Greece, and, especially, Spain")


def bubble(F, Y, Q):
    g = F["g96_head"]
    has("g96_integral", "in asset prices particularly", "integral part of the development of monetary policy")
    say("评估资产负债表的变化，特别是资产价格的变化，必须是制定货币政策的一部分")
    has("g96_head", "December 5, 1996", "American Enterprise Institute")
    said("1996 年 12 月 5 日，格林斯潘在美国企业研究所的年度晚宴上演讲", g[1], 12, g[0])
    cape = stocks()["cape"]
    real = stocks()["real_price"]
    peak = real[q("1996-12-01"):].idxmax()
    assert peak == q("2000-08-01") and (peak - q("1996-12-01")).days > 3 * 365       # 三年多
    said("按 Shiller 的数据，它 1996 年 12 月是 27.7，1999 年 12 月是 44.2", 1996, 12, st("cape", "1996-12"), 1999, 12,
         st("cape", "1999-12"))
    assert cape.idxmax() == q("1999-12-01") and cape.index[0] == q("1881-01-01") and cape.index[-1] == q("2007-12-01")
    said("44.2 是 1881—2007 年的最高值，这一比率 1881—1995 年的平均只有 14.8", cape.max(), 1881, 2007, 1881, 1995,
         cape[:q("1995-12-01")].mean())
    trough = real[peak:q("2007-12-01")].idxmin()
    assert trough == q("2003-02-01")
    said("按消费价格指数折算的实际股价，2000 年 8 月最高，到 2003 年 2 月跌去 47\\%", peak.year, peak.month, trough.year,
         trough.month, 100 * (1 - real[trough] / real[peak]))
    h96, h99 = spread("1996-12"), spread("1999-12")
    said("它在 1996 年 12 月是 4.3 个百分点，1999 年 12 月是 5.1 个百分点", 1996, 12, h96, 1999, 12, h99)
    said("风险溢价$\\rho$若不变，市场预期的股息增长快了 0.8 个百分点", h99 - h96)
    dg = 100 * ((st("dividend", "1999-12") / st("dividend", "1996-12")) ** (1 / 3) - 1)
    assert dg < h99
    said("1996—1999 年股息的名义增长每年只有 3.9\\%，风险溢价只要是正的，预期就高过这个数", 1996, 1999, dg)
    said("伯南克与 Gertler 1999 年在杰克逊霍尔的会议上说", BG99)
    has("bg_flex", "both objectives", "flexible inflation targeting")
    has("bg_impossible", "fundamental factors, non-fundamental factors, or both")
    said("国际清算银行的 Borio 与 Lowe 2002 年看法不同", BL02)
    has("bl_first", "promotes financial stability")
    has("bl_notimpossible", "it is not impossible")
    has("bl_rolling", "only using data up until")
    said("信贷缺口的门槛取 4 个百分点左右", F["bl_4pp"][0])
    said("这时以一年为期，近 80\\% 的危机被预测到，约 18\\% 的时候发出误报", *F["bl_80"])
    has("bl_80", "issued around 18 percent of the time")
    has("bl_80", "at a one-year horizon", "Using this value")
    said("最好的一组门槛是信贷缺口约 4 个百分点、资产价格缺口约 40\\%", *F["bl_thresholds"])
    gh = F["g02_head"]
    has("g02_head", "August 30, 2002", "Jackson Hole")
    said("格林斯潘 2002 年 8 月 30 日在杰克逊霍尔回顾说", gh[1], 8, gh[0])
    p = F["g02_150"]
    has("g02_150", "From mid-1999 through May 2000")
    said("1999 年年中到 2000 年 5 月，联邦基金利率提高了 150 个基点", p[0], p[1], 5, p[2])
    annual = us()["A191RX"].groupby(us().index.year).mean()
    said("2001 年美国的实际 GDP 仍比上年增长 1.0\\%", 2001, 100 * (annual[2001] / annual[2000] - 1))
    said("联邦基金利率的月平均，2000 年 12 月是 6.4\\%，2003 年 12 月是 1.0\\%", 2000, 12, rate("ff", "2000-12"), 2003, 12,
         rate("ff", "2003-12"))
    has("kn_2001", "2001-03")
    said("Kohn 说，2001—2003 年股价的大跌", F["kn_2001"][0], 2003)
    has("kn_tail", "surely tail events", "did not aggravate the downturn")


def risks(F, Y, Q):
    said("伯南克 2005 年说，储蓄过剩对资产价格的主要影响，近几年出现在住房上", Y["b5_head"])
    has("b5_housing", "home construction")
    wr = F["b5_wealth"]
    said("美国家庭财富与收入之比回到 5.4，离 1999 年 6.2 的高点不远，高于 1960—2003 年 4.8 的平均", wr[0], wr[2], wr[1],
         wr[3], wr[4], wr[5])
    hp = homes()
    monthly = hp[hp.month.notna()]
    jan97 = float(monthly[(monthly.year == 1997) & (monthly.month == 1)]["index"].iloc[0])
    k = monthly["index"].idxmax()
    top = float(hp.loc[k, "index"])
    assert (int(hp.loc[k, "year"]), int(hp.loc[k, "month"])) == (2005, 12)
    said("按 Shiller 的实际房价指数，1997 年 1 月到 2005 年 12 月的高点涨了 74\\%", 1997, 1, 2005, 12, 100 * (top / jan97 - 1))
    before = float(hp[hp.year < 1997]["index"].max())
    assert 0.45 < top / before - 1 < 0.5                                # 近五成
    said("这个高点比 1997 年以前的最高值还高出近五成", 1997)
    said("是 1980 年代末的日本", F["bl_japan"][0])
    has("sw_temp", "half or more")
    has("aw_premature", "premature")
    has("g05_excess", "long periods of relative stability are prone to excess")
    said("格林斯潘 2005 年作证时也提醒，历史表明，长期处在相对稳定中的人容易走向过度", F["g05_head"][1])
    said("他相信决策者不会忘记 1970 年代的教训", F["b4_lessons"][0])
    has("b4_open", "very much open")


def debate(F, Y, Q):
    has("b5_stock", "equity values", "home values")
    said("两者主要源于 2000 年代许多国家的经济政策", F["or_policies"][0])
    has("or_policies", "(including the United States)")
    said("Borio 与 Disyatat 2011 年走得更远", BD11)
    said("储蓄过剩的一方可以说，美国的财政解释不了逆差，1996—2000 年美国预算有盈余", F["b5_twin"][1], F["b5_twin"][2])
    has("b5_twin", "federal budget was in surplus")
    b = F["bd_10_34"]
    has("bd_10_34", "by end-2007")
    said("2000 年到 2007 年底，银行的外国债权从 10 万亿美元增加到约 34 万亿美元", b[0], b[3], b[1], b[2])
    has("bd_europe", "European banks")
    has("bd_natural", "primarily determined by monetary and financial factors")
    a = F["or_after"]
    said("全球储蓄从 2004 年起的增加", a[0])
    assert a[1] == Y["b5_head"]
    # Obstfeld and Rogoff's point is the timing, against the saving glut of Bernanke's speech
    has("or_after", "plays out largely after the period Bernanke (2005) discussed")
    said("他们的回答是，全球储蓄从 2004 年起的增加，大多发生在伯南克 2005 年所讲的那段时期以后", a[0], a[1])
    has("or_after", "arguably was triggered by factors including low policy interest rates")
    say("而且可以说是低政策利率等因素引发的")
    v = F["or_invest"]
    has("or_invest", "exogenous increase in investment demand", "long-term real interest rates")
    said("2000 年代中期长期实际利率远没有回到 1990 年代末的水平，这与投资需求外生增加的读法对不上", v[1], v[0])
    has("or_reserves", "dollar reserve accumulation by emerging and developing countries")
    said("新兴与发展中国家的美元储备 2004 年起积累加快，也压低了美国的利率", F["or_reserves"][0])
    has("rj_reversion", "bank-dominated systems with limited competition, risk sharing, and choice")
    say("这不是要回到竞争、风险分担与选择都有限的、以银行为主的时代")
    has("kn_interest", "short-run gains at the expense of longerterm risk", "for their customers")
    say("牺牲长期风险去追逐短期收益、向客户掩盖所冒的风险，都不符合他们自己的利益")
    has("kn_intended", "intended to stimulate risk-taking and investment when private agents pulled back")
    say("那些低利率本来就是要在私人部门退缩时刺激承担风险与投资")
    has("kn_genuine", "risks are genuinely lower")
    say("风险就是真的变低了")
    has("kn_overestimate", "overestimate the ability or willingness of central banks")
    say("风险在于私人部门高估了央行平抑资产价格与经济波动的能力或意愿")
    has("or_mix", "making the U.S. the epicenter of the global financial crisis")
    say("使美国成了全球金融危机的中心")
    has("aw_result", "\"good-practices\" and \"good-policy\" are also contributing factors")
    say("好做法与好政策也有贡献")
    said("Rajan 2005 年为杰克逊霍尔回顾格林斯潘时代的会议写文章", RJ05)
    assert "The Greenspan Era: Lessons for the Future" in version("rajan05_62")
    has("rj_meltdown", "(albeit still small)")
    has("kn_japan", "past fifteen years")
    has("kn_moderation", "past twenty years")
    said("Kohn 可以举 2001—2003 年", F["kn_2001"][0], 2003)


def sources_box(F, Y, Q):
    t = F["g05_title"]
    has("g05_title", "U.S. Senate--February 16, 2004")
    said("格林斯潘 2005 年 2 月 16 日那篇证词，网页的标题把年份印成 2004 年", Y["g05_head"], 2, t[0], t[1])
    r = F["sw_taylorref"]
    has("sw_taylorref", "Estimation and Control of a Macroeconomic Model with Rational Expectations")
    said("他们说泰勒 1979 年画过的图，在他们的书目里是泰勒发表在 Econometrica 第 47 卷上的论文", r[1], r[0])
    de, cn = F["b5_t1_de"], F["b5_t1_cn"]
    said("伯南克 2005 年的表 1 里，德国 2003 年的经常账户是顺差 551 亿美元，中国是 459 亿美元", Y["b5_head"], 1, 2003,
         10 * de[1], 10 * cn[1])
    noted("b5_t1_de", "Table 1, billions of US dollars, 1996 and 2003")
    said("世界银行现在的数据是 319 亿与 431 亿美元", yi("DEU", 2003), yi("CHN", 2003))
    o = F["or_china11"]
    said("Obstfeld 与 Rogoff 说中国 2007 年的顺差约占 GDP 的 11\\%", o[5], o[4])
    said("世界银行现在的数字是 9.8\\%", w(CAG, "CHN", 2007))
    said("与 2001—2003 年那几篇文章用的不同", BS01, SW03)
    said("Shiller 的股价数据从 1871 年 1 月起，股价是每日收盘价的月平均", F["sh_data"][0], 1)
    has("sh_data", "January 1871")
    has("sh_daily", "monthly averages of daily closing prices")


def legacy(F, Y, Q):
    say("七国集团的波动会上升，周期也会更同步")
    said("Stock 与 Watson 担心，共同的国际冲击若回到 1970 年代的规模", F["sw_again"][0])
    has("sw_again", "1970s")
    said("2008 年的危机是\\chref{ch:gfc}的题目", 2008)
    said("\\chref{ch:external}讲过，2025 年美国的逆差与中国的顺差都占本国 GDP 的 3.8\\%", 2025, 3.8)
    said("谁来调整，这个凯恩斯在 1940 年代提出的问题，在 2000 年代又出现了一次", 1940, 2000)


def takeaways(F, Y, Q):
    said("1984 年前后，美国产出增长的标准差降了一半多", 1984)
    say("通胀的标准差降到三成以下")


def selfcheck(F, Y, Q):
    said("央行把$\\lambda$从 4 提到 12", LAM, LAM_HI)
    pts = taylor_points()
    said("通胀的标准差从 1.1 降到 0.7", pts["A"][0], pts["1"][0])
    said("产出缺口的标准差从 2.2 升到 3.2", pts["A"][1], pts["1"][1])
    said("$\\theta=1/\\kappa=2$", 1, 1 / KAPPA)
    said("产出缺口的标准差是$\\theta\\sigma_\\varepsilon=4$", 1 / KAPPA * S_EPS)


def ending(F, Y, Q):
    say("平稳的十几年里，信贷与房价都在涨", NEXT)
    # the ending returns to the opening: Bernanke's speech of February 2004
    said("伯南克 2004 年那次讲话的结尾说", F["b4_head"][1])
    has("b4_lessons", "will not forget the lessons of the 1970s")


def headings(F, Y, Q):
    for s in ("当时的世界", "波动小了多少", "三种解释", "储蓄过剩", "泡沫与央行", "被忽视的风险", "争论", "今天还剩什么"):
        say(f"\\section{{{s}}}")


def captions(F, Y, Q):
    said("都折成年率，各取前 20 个季度的标准差（百分点），1952—2007 年", WINDOW, rolling()[0].index[0].year, 2007)
    said("竖线是 1984 年第 1 季度", 1984, 1)
    said("两条斜线是两种冲击的标准差为 2 与 1 时的曲线，A 是起点，1、2、3 是三种变化以后的位置", S_EPS, S_EPS / 2, 1, 2, 3)
    said("(a) 经常账户差额，十亿美元，1990—2007 年", 1990, 2007)
    first = max(int(wdi()[(wdi().indicator == CA) & (wdi().countrycode == c_)].year.min()) for c_ in SURPLUS5)
    said("与俄罗斯之和（1996 年起；虚线，方块）", first)
    said("月平均，\\%，2000—2007 年", 2000, 2007)
    said("阴影是 2004 年 6 月到 2005 年 6 月", 2004, 6, 2005, 6)
    said("(a) 标准普尔综合指数经周期调整的市盈率，月度，1950—2007 年；虚线是 1881—1995 年的平均", 1950, 2007, 1881, 1995)
    hp = homes()
    assert float(hp[hp.year == 1890]["index"].iloc[0]) == 100 and hp[hp.month.notna()].year.min() == 1953
    said("(b) 美国的实际房价指数，1890 年为 100，1953 年以前是年度数据，以后是月度数据，1950—2007 年；虚线是 1997 年以前的最高值",
         1890, 100, 1953, 1950, 2007, 1997)


def compare_cells(F) -> None:
    """The numbers and the direction words of the two boxes, from the rows and the models."""
    said("\\begin{compare}{好政策与好运气}{好政策（伯南克 2004）}{好运气（Stock 与 Watson 2003）}", F["b4_head"][1], SW03)
    s = F["b4_simulate"]
    said("{换用 1979 年以前的政策，1984 年以后产出的波动差别不大\\cite{bernanke2004}}", s[1], s[0])
    said("{国际冲击回到 1970 年代的规模，波动就会回升\\cite{stock2003}}", F["sw_again"][0])
    # the direction words of the example's row: both volatilities fall in both cases
    pts = taylor_points()
    words = {}
    for k in ("2", "3"):
        dp, dy = np.sign(pts[k][0] - pts["A"][0]), np.sign(pts[k][1] - pts["A"][1])
        words[k] = "两种波动都下降" if dp < 0 and dy < 0 else "两种波动都上升" if dp > 0 and dy > 0 else "两种波动反向变动"
    say(f"{{需求冲击全部抵消：{words['2']}（本书的计算）}}{{冲击减半：{words['3']}（本书的计算）}}")
    has("b4_together", "strong tendency to move together")
    has("b4_misid", "misidentified")
    has("b4_persist", "more likely to persist")
    said("\\begin{compare}{不另盯资产价格与逆风而行}{不另盯资产价格（伯南克与 Gertler 1999；格林斯潘 2002）}{逆风而行（Borio 与 Lowe 2002）}",
         BG99, Y_G02(), BL02)
    has("bl_combined", "increase the probability of an episode of financial instability")
    has("g02_preempt", "substantial contraction in economic activity")
    t = tex_text()
    assert t.count("\\cmpsum{") == t.count("\\begin{compare}") == 2
    print("ok the numbers and the direction words of the compare boxes")


def Y_G02() -> int:
    return int(facts()["g02_head"][1])


# ---------------------------------------------------------------------------------------------------
# 6. The figures (figsrc/fig_ch62.py imports these)
def vol_panel() -> dict:
    rg, rp = rolling()
    return {"growth": rg[:q("2007-10-01")], "inflation": rp[:q("2007-10-01")], "break": q("1984-01-01")}


def taylor_panel() -> dict:
    return {"points": taylor_points(), "kappa": KAPPA, "curves": (S_EPS, S_EPS / 2)}


def imbalance_panel() -> pd.DataFrame:
    years_ = range(1990, 2008)
    first = max(int(wdi()[(wdi().indicator == CA) & (wdi().countrycode == c_)].year.min()) for c_ in SURPLUS5)
    return pd.DataFrame({"USA": [bn("USA", y) for y in years_],
                         "five": [sum(bn(c, y) for c in SURPLUS5) if y >= first else np.nan for y in years_],
                         "CHN": [bn("CHN", y) for y in years_], "DEU": [bn("DEU", y) for y in years_]},
                        index=list(years_))


def rates_panel() -> pd.DataFrame:
    return rates()[q("2000-01-01"):q("2007-12-01")]


def bubble_panel() -> dict:
    cape = stocks()["cape"]
    hp = homes()
    month = hp.month.astype(float)
    t = (hp.year + (month - 0.5) / 12).where(month.notna(), hp.year.astype(float))   # annual values at the year
    house = pd.Series(hp["index"].to_numpy(), index=t.to_numpy())
    return {"cape": cape[q("1950-01-01"):], "cape_mean": float(cape[:q("1995-12-01")].mean()),
            "house": house[house.index >= 1950], "house_before": float(hp[hp.year < 1997]["index"].max())}


def figures_data() -> None:
    v = vol_panel()
    assert v["growth"].index[0].year == 1952
    im = imbalance_panel()
    assert im.loc[2006, "five"] > 0 > im.loc[2006, "USA"]
    rp = rates_panel()
    assert len(rp) == 96
    b = bubble_panel()
    assert b["cape"].idxmax() == q("1999-12-01") and b["house"].idxmax() > 2005.9
    print("ok the data of the figures")


# ---------------------------------------------------------------------------------------------------
# 7. The book
# the life dates other chapters give (checked there against their records): words, chapter
OTHER_LIVES = [("Ben Bernanke，1953— ", "ch58_japanbubble"), ("Alan Greenspan，1926—2026", "ch55_consensus"),
               ("John B. Taylor，1946 年生", "ch55_consensus"), ("John Maynard Keynes，1883—1946", "ch34_warfinance")]
# what other chapters tell: (words of this chapter, chapter where it is told, words there)
EVENTS = [("\\chref{ch:emcrises}讲过，危机以后新兴市场的钱开始流向发达国家", "ch61_emcrises", "新兴市场的钱开始流向发达国家"),
          ("\\chref{ch:consensus}讲过，按 Clarida、Galí 与 Gertler 的估计，1979 年以后的通胀系数明显大于 1", "ch55_consensus",
           "Clarida、Galí 与 Gertler 估计，1979 年以后的通胀系数明显大于 1"),
          ("\\chref{ch:external}讲过，经常账户差额等于国内的储蓄减投资，这个恒等式没有说谁是因、谁是果", "ch05_external",
           "没有说谁是因、谁是果"),
          ("\\chref{ch:warfinance}讲过，凯恩斯（John Maynard Keynes，1883—1946）当年要债权国分担调整", "ch34_warfinance",
           "凯恩斯要债权国分担"),
          ("\\chref{ch:brettonwoods}讲过，有人把亚洲钉住美元的固定汇率外围看作布雷顿森林体系的再现", "ch36_brettonwoods",
           "有人把亚洲钉住美元的固定汇率外围看作布雷顿森林体系的再现"),
          ("\\chref{ch:oil}讲过 Blanchard 与 Galí 给 2000 年代的四个原因：没有同时来的其他不利冲击，石油在生产中的比重小了，"
           "劳动市场更灵活，货币政策改进了", "ch47_oil",
           "没有同时来的其他不利冲击，石油在生产中的比重小了，劳动市场更灵活，货币政策改进了"),
          ("2000 年代油价大涨，却没有 1970 年代的滞胀", "ch47_oil", "那几年却没有 1970 年代那样的滞胀"),
          ("\\chref{ch:japanbubble}讲过一个估值式：$P=Z/(i+\\rho-g)$，于是$i-Z/P=g-\\rho$", "ch58_japanbubble",
           "P=\\frac{Z}{i+\\rho-g},\\qquad h\\equiv i-\\frac{Z}{P}=g-\\rho"),
          ("\\chref{ch:external}讲过，2025 年美国的逆差与中国的顺差都占本国 GDP 的 3.8\\%", "ch05_external",
           "2025 年，美国的经常账户逆差是 11,771 亿美元，占 GDP 的 3.8\\%"),
          ("美国的逆差与中国的顺差都占本国 GDP 的 3.8\\%", "ch05_external", "中国的顺差是 7,350 亿美元，也占 GDP 的 3.8\\%"),
          ("这个凯恩斯在 1940 年代提出的问题", "ch34_warfinance", "比较凯恩斯方案与怀特方案，说明 1944 年体系的最终设计"),
          ("2008 年的危机是\\chref{ch:gfc}的题目", "ch64_gfc", "\\chapter{2008 年金融危机}"),
          ("欧元区内部的顺差与逆差是\\chref{ch:eurocrisis}的题目", "ch69_eurocrisis", "\\chapter{欧债危机}"),
          ("央行怎样对待信贷与资产价格，是\\chref{ch:frictions}的题目", "ch65_frictions", "\\chapter{金融摩擦与宏观审慎}"),
          ("\\chref{ch:interwar}讲过冲销：央行减少国内资产，使买进外汇不增加基础货币", "ch27_interwar",
           "\\text{冲销：}\\ \\Delta A=-\\Delta R,\\ \\Delta H=0"),
          ("他们认为四个都起了重要作用", "ch47_oil", "并认为四个都起了重要作用"),
          (NEXT, "ch63_minsky", "\\guidequestion{" + NEXT)]
# the chapters this one names, and where their labels are
LATER = {"ch:emcrises": "ch61_emcrises", "ch:consensus": "ch55_consensus", "ch:external": "ch05_external",
         "ch:warfinance": "ch34_warfinance", "ch:brettonwoods": "ch36_brettonwoods", "ch:oil": "ch47_oil",
         "ch:japanbubble": "ch58_japanbubble", "ch:gfc": "ch64_gfc", "ch:eurocrisis": "ch69_eurocrisis",
         "ch:frictions": "ch65_frictions", "ch:interwar": "ch27_interwar"}
# the chapters that point here
POINTERS = ("ch05_external", "ch34_warfinance", "ch36_brettonwoods", "ch47_oil", "ch64_gfc")
# the persons of this chapter with their dates: their first mention (as a person) gives them
PERSONS = (("伯南克", "伯南克（Ben Bernanke，1953— ）"), ("格林斯潘", "格林斯潘（Alan Greenspan，1926—2026）"),
           ("泰勒(?!曲线|规则)", "泰勒（John B. Taylor，1946 年生）"), ("凯恩斯", "凯恩斯（John Maynard Keynes，1883—1946）"))


def book(F, Q):
    """Life dates and what other chapters tell."""
    t = tex_text()
    for words, ch in OTHER_LIVES:
        assert words in t and words in chapter(ch), (words, ch)
    for here, ch, there_ in EVENTS:
        assert here in t, here
        assert there_ in chapter(ch), (ch, there_)
    named = set(re.findall(r"\\chref\{(ch:[^}]+)\}", t)) | set(re.findall(r"\\nameref\{(ch:[^}]+)\}", t))
    assert named == set(LATER), sorted(named ^ set(LATER))
    for label, ch in LATER.items():
        assert f"\\label{{{label}}}" in (ROOT / "zh" / f"{ch}.tex").read_text(encoding="utf-8"), (label, ch)
    for ch in POINTERS:
        assert re.search(r"\\(?:chref|ref|nameref)\{ch:moderation\}", chapter(ch)), ch
    body = t[t.index("\\end{chapterguide}"):]
    for name, words in PERSONS:
        assert body.count(words) == 1, name
        first = re.search(name, body).start()
        assert first == body.index(words), name                           # the first mention gives the dates
    print(f"ok {len(OTHER_LIVES)} persons of other chapters, {len(EVENTS)} statements of other chapters, "
          f"{len(LATER)} other chapters named, {len(POINTERS)} chapters point here, {len(PERSONS)} persons first named "
          f"with their dates")


# the bibliography item of each document of the snapshots
ITEM_OF = {"bern04_62": "bernanke2004", "bern05_62": "bernanke2005", "gs96_62": "greenspan1996",
           "gs02_62": "greenspan2002", "gs05_62": "greenspan2005", "sw03_62": "stock2003", "kmp02_62": "kahn2002",
           "bs01_62": "blanchard2001", "alw02_62": "ahmed2002", "bg99_62": "bernanke1999", "rajan05_62": "rajan2005",
           "kohn05_62": "kohn2005", "or09_62": "obstfeld2009", "bd11_62": "borio2011", "bl02_62": "borio2002",
           "shillerpg_62": "shiller62", "shiller_62": "shiller62", "shillerhp_62": "shiller62",
           "wdica_62": "wdi62", "wdicag_62": "wdi62", "wdires_62": "wdi62",
           "beaq_62": "bea53", "bearg_62": "bea53", "h15_62": "h15data"}
OWN = {"bernanke2004", "bernanke2005", "greenspan1996", "greenspan2002", "greenspan2005", "stock2003", "kahn2002",
       "blanchard2001", "ahmed2002", "bernanke1999", "rajan2005", "kohn2005", "obstfeld2009", "borio2011", "borio2002",
       "wdi62", "shiller62"}
# the works of other chapters' blocks this chapter cites
OTHERS = {"bea53", "h15data", "dooley2003", "blanchardgali2007", "loc28", "loc55", "loc54", "loc32"}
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
    """The PDF pages of the rows of the sources that print a page number (the front pages are FRONT's)."""
    ps = []
    for r in _own().itertuples():
        if r.file in srcs:
            m_ = re.match(r"p\. \d+ \(PDF p\. (\d+)\)", r.juan)
            if m_:
                ps.append(int(m_.group(1)))
    return runs(ps)


@lru_cache(maxsize=None)
def block() -> tuple[str, dict[str, str], dict[str, str]]:
    """The bibliography block of Chapter 62, its items and all items of the bibliography."""
    bib = (ROOT / "references_zh.tex").read_text(encoding="utf-8")
    start = bib.index("% ---- 第 62 章")
    following = re.search(r"^% ---- 第 \d+ 章", bib[start + 1:], re.MULTILINE)
    end = start + 1 + following.start() if following else bib.index("\\end{thebibliography}")
    text = bib[start:end]
    assert bib.index("% ---- 第 61 章") < start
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
    for words in ("no figure, chart or table of any source is reproduced", "row frb_public of latamdebt_facts",
                  "row bl_copyright", "the original content can be found at https://www.bis.org",
                  "No row quotes an e-mail address", "acknowledgement notes of Stock and Watson"):
        assert words in lic, words
    assert "@" not in str(m)
    has("frb_public", "in the public domain and may be copied and distributed without permission")
    has("bl_copyright", "Brief excerpts may be reproduced or translated provided the source is cited")
    has("bea_pd", "public domain")
    has("wdi_license", "CC BY-4.0")
    data_meta = {name: load_snapshot(name)[1] for name in DATA}
    assert "row bea_pd of rbc_facts" in data_meta["moderation_us"]["license"]
    assert "row frb_public of latamdebt_facts" in data_meta["moderation_rates"]["license"]
    assert "row wdi_license of credibility_facts" in data_meta["moderation_wdi"]["license"]
    for name in ("moderation_shiller", "moderation_home"):
        assert "no terms of use" in data_meta[name]["license"] and "does not reproduce his figures" in data_meta[name]["license"]
    assert all("@" not in str(v) for v in data_meta.values())
    text, items, allitems = block()
    assert FETCH in unescape(text)
    for n in ("moderation\\_facts", "moderation\\_us", "moderation\\_rates", "moderation\\_wdi", "moderation\\_shiller",
              "moderation\\_home", "external\\_facts", "oil\\_facts", "latamdebt\\_facts"):
        assert n in text, n
    assert f"共 {len(items)} 条" in text
    assert set(items) == OWN, sorted(set(items) ^ OWN)
    for key in OWN - {"wdi62", "shiller62"}:
        assert "正文里的中文是本书的翻译" in items[key], key
    for key in ("borio2011", "borio2002"):
        assert "不是国际清算银行的官方译文" in items[key] and "the original content can be found at" in items[key], key
    # every document is named by its URL and SHA-256
    docs = dict(m["sources"])
    for name in DATA:
        docs.update(data_meta[name]["documents"])
    for key, s in docs.items():
        body = allitems[ITEM_OF[key]]
        if ITEM_OF[key] in OWN:
            assert unescape(s["url"]) in unescape(body), key
            assert s["sha256"] in body, key
        else:
            later = body[body.index("第 62 章另用"):]
            assert s["sha256"] in later or "同一份" in later, key
    assert {ITEM_OF[k] for k in docs} <= OWN | OTHERS
    # the pages of each work, as the snapshot's rows have them
    for item, srcs in PAGED.items():
        off = OFFSETS[srcs[0]]
        tail = f"印刷页码 = PDF 页码 {'+' if off > 0 else '−'} {abs(off)}" if off else "印刷页码与 PDF 页码相同"
        want = f"第 {printed(*srcs)} 页（PDF 第 {pdf(*srcs)} 页；{tail}）"
        assert want in allitems[item], (item, want)
        for (src, n), label in FRONT.items():
            if src in srcs:
                assert f"{FRONT_ZH[label]}（PDF 第 {n} 页）" in allitems[item], (item, label)
    # the other chapters' items say what this chapter uses
    for item in OTHERS:
        assert "第 62 章另用" in allitems[item], item
    cited = {k.strip() for c in re.findall(r"\\cite\{([^}]+)\}", tex_text()) for k in c.split(",")}
    assert cited <= set(allitems), sorted(cited - set(allitems))
    own = set(items)
    others = cited - own
    assert others == OTHERS, sorted(others ^ OTHERS)
    assert own <= cited, sorted(own - cited)
    print(f"ok {len(cited)} works cited, {len(items)} in the bibliography block of Chapter 62")


MARKERS = {"本书的解读": 11, "本书的计算": 40, "本书的推导": 7, "本书的概括": 11, "本书的设定": 9, "本书的核对": 5}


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
                "大事记说", "幻灯片说", "演示文稿说", "证词说", "数据就是"):
        assert bad not in t, bad
    frame = re.compile(r"按[^，。；“”]{0,40}?的(?:说法|转述|解释|估计|叙述|描述|判断|概括|统计|数|记录|计算|整理|表|指数|数据库|定义|分类|综述|数据|区分|说明|模型|汇率|大事记|写法|日平均|月平均)")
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
    assert t.count("\\begin{deeper}[史料说明]") == 1 and t.count("\\begin{deeper}") == 1
    assert t.count("\\begin{keyeq}") == 3 and t.count("\\begin{equation}") == 0 and t.count("\\begin{align}") == 0
    assert t.count("\\begin{example}") == 3 and t.count("\\fig{") == 3 and t.count("\\begin{table}") == 0
    for label in ("fig:mod_vol", "fig:mod_imb", "fig:mod_bubble"):
        assert f"\\figref{{{label}}}" in t, label
    # the symbols of Appendix B: no stars (the star is r*'s), no e^{...}; foreign variables carry ^{f}
    assert not re.findall(r"\^\{?\*", t) and "e^{" not in t
    # the case box is outside the United States and the United Kingdom
    box = t[t.index("\\begin{case}"):t.index("\\end{case}")]
    assert "中国" in box and "德国" in box
    print("ok " + "，".join(f"{w_} {t.count(w_)}" for w_ in MARKERS))


def main() -> None:
    df = _rows()
    F, Y, Q = facts(), years(), quotes()
    check_readings(_own())
    check_text(df)
    for part in (guide, opening, world, data_text, why, why2, glut_text, conundrum, case, bubble, risks, debate,
                 sources_box, legacy, takeaways, selfcheck, ending, headings, captions):
        part(F, Y, Q)
    example_taylor(F)
    example_ar(F)
    example_glut(F)
    taylor_model()
    ar_model()
    glut_model()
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
