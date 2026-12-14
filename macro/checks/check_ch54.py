"""Chapter 54 (新凯恩斯：名义刚性): every number and every quotation in zh/ch54_newkeynesian.tex.

    python3 checks/check_ch54.py

Inputs:
  newkeynesian_facts            quotations of the chapter's sources with their page: Akerlof's Prize Lecture (2001);
                                Ball, Mankiw and Romer (1988); Taylor (1979, 1980); King (2000) and Wolman (1999) in
                                the Richmond Fed's Economic Quarterly; the Royal Swedish Academy of Sciences' scientific
                                backgrounds for the prizes of 2006 and 2011; three papers of the Eurosystem's Inflation
                                Persistence Network (ECB Working Papers 524 and 535, Occasional Paper 46); Nakamura and
                                Steinsson (2008); Crossref records; Library of Congress name authority records.
                                data/fetch/verify_web_quotes.py checks the quotations against the documents;
                                data/fetch/newkeynesian54.py fetches them
  rbc_facts                     the scientific background of 2004, Prescott's lecture and Rebelo's survey on the New
                                Keynesian models (REUSED, checked by Chapter 53's script)
  credibility_facts             the Nobel site's terms (nbc_quote), checked by Chapter 49's script (REUSED)
  zh/ch...                      the statements of other chapters that this chapter repeats (EVENTS); the chapters that
                                point here (POINTERS)

This script

1. reads the numbers of every row of newkeynesian_facts from its quotation by the rules of READINGS and compares them
   with the value column;
2. finds every “…” of the text among the renderings of TRANSLATIONS, and the words of the source each one renders
   (KEYWORDS) in the rows; the quotations stay short;
3. checks each number of the text with said(): the phrase is in the text and each number is the value of a row, a
   teaching input, or a result of the model (King's (2000) Calvo model with nominal income a random walk, solved with
   linearsolve 3.6.3) or of statsmodels' arma2ma on Taylor's ARMA process; every Arabic number of the text must lie in
   a phrase said() read (coverage()); every chain a = b of plain arithmetic in the text's math holds (arithmetic());
4. checks the equations as printed and the claims made of them (models()), the data of the figures (figsrc/fig_ch54.py
   imports them from here), the life dates, what other chapters tell, the licences and the bibliography block of
   Chapter 54;
5. lists the rows no "% 据:" anchor of the text names (common.anchors).

linearsolve is used as it is: King's model is linear in its variables, so the library's linear approximation
(log_linear=False) around the zero steady state is the model itself.

Set CH54_TEX to a scratch copy of the chapter to run the checks on it (mutation tests).
"""
from __future__ import annotations
import inspect
import os
import re
import unicodedata
import warnings
from functools import lru_cache
from importlib.metadata import metadata, version as dist_version
from pathlib import Path

import numpy as np
import pandas as pd
import linearsolve as ls
from statsmodels.tsa import arima_process
from statsmodels.tsa.arima_process import arma2ma
from common import ROOT, anchors, load_snapshot, quoted

TEX = Path(os.environ.get("CH54_TEX", ROOT / "zh" / "ch54_newkeynesian.tex"))   # a scratch copy for mutation tests
GUIDE = "理性的企业为什么不随时调价？"
PREV = GUIDE                                        # Chapter 53's NEXT
NEXT = "一条利率规则怎样同时稳住通胀与产出？"          # Chapter 55's question
FETCH = "data/fetch/newkeynesian54.py"
SNAP = "newkeynesian_facts"
# the rows of other snapshots this chapter relies on, with the script that fetches each snapshot
REUSED = {"rbc_facts": ("data/fetch/rbc53.py", ("adv_title", "adv_nk", "adv_nk2", "adv_nk3", "adv_nktools", "epl_ckm",
                                                "reb_nomoney")),
          "credibility_facts": ("data/fetch/credibility49.py", ("nbc_quote",))}


def chk(what: str, value, expected=None, tol: float = 1e-6, rel: float = 0.0) -> float:
    """quoted() with a tolerance for floating-point error; a list is compared element by element."""
    if isinstance(value, (list, tuple, np.ndarray)):
        assert expected is not None and len(value) == len(expected), (what, value, expected)
        for i, (v, e) in enumerate(zip(value, expected)):
            quoted(f"{what} [{i + 1}]", float(v), e, tol=tol, rel=rel)
        return float(value[0])
    return quoted(what, float(value), expected, tol=tol, rel=rel)


# ---------------------------------------------------------------------------------------------------
# Loaders
@lru_cache(maxsize=None)
def _own() -> pd.DataFrame:
    df, m = load_snapshot(SNAP, dtype=str, keep_default_na=False)
    assert 54 in m["used_in"] and m["fetch"] == FETCH
    assert df["id"].is_unique
    return df


@lru_cache(maxsize=None)
def _rows() -> pd.DataFrame:
    """The rows of newkeynesian_facts and the rows of other snapshots that the chapter relies on."""
    parts = [_own().assign(snapshot=SNAP)]
    for name, (fetch, ids) in REUSED.items():
        df, m = load_snapshot(name, dtype=str, keep_default_na=False)
        assert 54 in m["used_in"] and m["fetch"].startswith(fetch), name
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


def year_of(key: str, pattern: str) -> int:
    """A year the description of a document gives, by a pattern with one group."""
    m = re.search(pattern, version(key))
    assert m, (key, pattern)
    return int(m.group(1))


# ---------------------------------------------------------------------------------------------------
# 1. Readings of the numbers (the same rules wrote the value column when the snapshot was built)
SMALL = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
         "ten": 10}


def cardinal(s: str) -> float:
    """An English cardinal: 'nine'."""
    return float(sum(SMALL.get(w, 0) for w in s.lower().replace("-", " ").split()))


def figure(s: str) -> float:
    """'1,000', '30.5', '.28', '-0.15' and full-width digits."""
    return float(unicodedata.normalize("NFKC", s).replace(",", "").replace("−", "-"))


# a figure with its sign: a minus that follows no letter, digit, bracket, per cent sign or point
FIGURES = re.compile(r"((?<![\w)%.,])[-−])?(\d[\d,]*(?:\.\d+)?|\.\d+)")
HOW = {"num": figure, "card": cardinal}
# the rows read with every figure of the quotation (the rows of tables)
ALL_FIGURES = ("t80_t2_obs", "t80_t2_n2", "t80_t2_n3", "w524_t3_euro", "w524_t3_us")
# id -> [(phrase, how)], in order. A phrase 'context|word' is searched as a whole and read from `word`. The rows of
# neither READINGS nor ALL_FIGURES read nothing.
READINGS: dict[str, list[tuple[str, str]]] = {
    "ak_title": [('December |8', 'num'), (', |2001', 'num')],
    "ak_eps2": [('is |.05', 'num'), ('number, |.0025', 'num')],
    "ak_barro": [('Barro (|1977', 'num')],
    "ak_reis": [('Reis (|2001', 'num')],
    "b88_challenge": [('the |1970', 'num')],
    "b88_eq1": [('as (|1', 'num')],
    "t80_abs1": [('as |1', 'num')],
    "t80_males": [('for males |20', 'num')],
    "t80_arma": [('was ut = |1.39', 'num'), ('ut-1 - |.49', 'num'), ('rt + |.27', 'num')],
    "t80_sample": [('period |1954', 'num'), ('through |1976', 'num')],
    "t80_similar": [('the |3', 'num'), ('and |4', 'num')],
    "t80_two": [('case of |2', 'num')],
    "t80_param": [('β = |.5', 'num'), ('γ = |.2', 'num'), ('γβ = |.1', 'num')],
    "kg_friedman": [('Friedman (|1970', 'num'), ('p. |49', 'num')],
    "kg_eq11": [('(|11', 'num')],
    "kg_eq13": [('(|13', 'num')],
    "kg_rule12": [('rule (|12', 'num')],
    "kg_eq14": [('(|14', 'num')],
    "kg_eq15": [('(|15', 'num')],
    "kg_eq16": [('(|16', 'num')],
    "kg_eq17": [('(|17', 'num')],
    "kg_four": [('Romer (|1991', 'num')],
    "kg_taylorj": [('Taylor (|1980', 'num')],
    "kg_calvo": [('Calvo (|1983', 'num')],
    "kg_fn20b": [('Wolman (|1999', 'num')],
    "kg_impact": [('θ = |.20', 'num')],
    "kg_impact2": [('1 − θ = |.8', 'num')],
    "kg_fn25": [('β = |.99', 'num'), ('φ = |.05', 'num')],
    "kg_fn26": [('the |.2', 'num'), ('Figure |2', 'num')],
    "kg_ckm": [('McGrattan (|2000', 'num')],
    "wol_002": [('α = |0.2', 'num'), ('than |0.02', 'num')],
    "wol_kiley": [('Kiley (|1998', 'num')],
    "a06_pt": [('Taylor, |1977', 'num')],
    "a06_fischer": [('Fischer (|1977', 'num')],
    "a06_t79": [('Taylor (|1979', 'num')],
    "a06_calvo": [('Calvo, |1983', 'num')],
    "w524_abs1": [('is |15', 'num'), ('about |25', 'num')],
    "w524_fact1": [('Fact |1', 'num'), ('equal to |15.1', 'num'), ('from |4', 'num'), ('to |5', 'num')],
    "w524_t2_freq": [('|50', 'num'), ('US |15.1', 'num'), ('p.c. |15.3', 'num'), ('p.c. |24.8', 'num'),
                     ('p.c. |26.1', 'num'), ('p.c. |13.0', 'num'), ('months |6.7', 'num')],
    "w524_t2_inv": [('aggregate |6.6', 'num'), ('months |3.8', 'num')],
    "w524_t2_med": [('duration |10.6', 'num'), ('months |4.6', 'num')],
    "w524_t3_text": [('respectively |78.0', 'num'), ('and |28.3', 'num'), ('food (|13.7', 'num'), ('(|9.2', 'num'),
                     ('equal to |5.6', 'num')],
    "w524_t3_note": [('(|1', 'num'), ('the |50', 'num')],
    "w524_mass": [('every |12', 'num')],
    "w535_abs": [('by |nine', 'card'), ('than |11,000', 'num')],
    "w535_years": [('in |2003', 'num'), ('and |2004', 'num'), ('in |nine', 'card')],
    "w535_us14": [('al. (|1998', 'num'), ('at |1.4', 'num')],
    "w535_scale": [('unimportant (|1', 'num'), ('importance (|2', 'num'), ('important (|3', 'num'),
                   ('very important (|4', 'num')],
    "w535_implicit": [('(|2.7', 'num'), ('first in |five', 'card')],
    "w535_explicit": [('score of |2.6', 'num'), ('in |four', 'card')],
    "w535_minor": [('Mankiw, |1994', 'num')],
    "w535_bm": [('(p. |142', 'num')],
    "w535_t9_implicit": [('2.6 2.2 2.7 2.7 3.0 3.1 |2.7', 'num')],
    "w535_t9_explicit": [('2.8 2.5 3.0 2.6 |2.6', 'num')],
    "w535_t9_cost": [('2.7 2.6 2.7 |2.6', 'num')],
    "w535_t9_coord": [('2.2 2.3 2.8 |2.4', 'num')],
    "w535_t9_quality": [('1.9 2.3 |2.1', 'num')],
    "w535_t9_temp": [('1.5 2.5 |2.0', 'num')],
    "w535_t9_nonprice": [('1.9 1.7 |1.7', 'num')],
    "w535_t9_menu": [('1.5 1.9 |1.6', 'num')],
    "w535_t9_info": [('1.7 |1.6', 'num')],
    "w535_t9_thresh": [('1.3 1.8 |1.6', 'num')],
    "op_45q": [('for |four', 'card'), ('to |five', 'card')],
    "op_us": [('every |two', 'card')],
    "op_40": [('around |40', 'num'), ('at |20', 'num')],
    "op_8": [('order of |8', 'num'), ('larger at |10', 'num')],
    "ns_fact1": [('sales (|9', 'num'), ('-|12', 'num'), ('versus |19', 'num'), ('-|20', 'num')],
    "ns_bk": [('Klenow (|2004', 'num'), ('in |1995', 'num'), ('-|1997', 'num'), ('was |21', 'num'),
              ('of |4.3', 'num')],
    "ns_811": [('of |8', 'num'), ('-|11', 'num')],
    "ns_calvocs": [('Calvo (|1983', 'num'), ('Spulber (|1987', 'num')],
    "crf_taylor1980": [('|1', 'num'), ('-|23', 'num'), ('10.1086 |88', 'num')],
    "crf_calvo1983": [('|383', 'num'), ('-|398', 'num'), ('10.1016 |12', 'num')],
    "crf_mankiw1985": [('|529', 'num'), ('10.1093 |100', 'num')],
    "crf_ay1985": [('|823', 'num'), ('-|838', 'num'), ('10.1093 |100', 'num')],
    "crf_bk2004": [('|947', 'num'), ('-|985', 'num'), ('10.1086 |112', 'num')],
    "loc_akerlof": [(', |1940', 'num')],
    "loc_yellen": [(', |1946', 'num')],
    "loc_yellen_2021": [('Jan. |27', 'num'), (', |2021', 'num')],
    "loc_taylor": [('Dec. |8', 'num'), (', |1946', 'num')],
    "loc_calvo": [(', |1941', 'num')],
    "loc_mankiw": [('born |1958', 'num')],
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
    """The numbers of a quotation, by READINGS, by all its figures, or none."""
    if rid in READINGS:
        return read_rule(rid, text)
    if rid in ALL_FIGURES:
        return [(-1 if sign else 1) * figure(n.rstrip(",")) for sign, n in
                FIGURES.findall(unicodedata.normalize("NFKC", text))]
    return []


N_QUOTED = 86
# printed page = PDF page + offset; Ball, Mankiw and Romer and Taylor (1980) print the PDF page; the scientific
# backgrounds are cited by PDF page
OFFSETS = {"akerlof2001_54": 364, "taylor1979_54": 107, "king2000_54": 44, "wolman1999_54": 28, "ns2008_54": 1414,
           "ecbwp524_54": -1, "ecbwp535_54": -1, "ecbocp46_54": -1}
SAME_PAGE = ("bmr1988_54", "taylor1980_54")
BY_PDF_PAGE = ("adv2006_54", "adv2011_54")
IMG = "read from the page image"


def offset_words(off: int) -> str:
    return f"printed page = PDF page {'+' if off > 0 else '-'} {abs(off)}"


def check_readings(df: pd.DataFrame) -> None:
    src = meta()["sources"]
    n = 0
    for r in df.itertuples():
        assert r.file in src, (r.id, r.file)
        assert r.quote, f"{r.id}: no quotation"
        assert "@" not in r.quote, f"{r.id}: an e-mail address"
        vals = [float(x) for x in r.value.split(";")] if r.value else []
        got = read_text(r.id, " ".join(r.quote.split()))
        n += bool(vals)
        assert [round(g, 6) for g in got] == [round(v, 6) for v in vals], f"{r.id}: read {got}, value column {vals}"
    quoted("rows with values, each read from its quotation", n, N_QUOTED)
    assert set(READINGS) | set(ALL_FIGURES) <= set(df["id"]) and not set(READINGS) & set(ALL_FIGURES)
    notes = meta()["notes"]
    # the notes say how the rows are read: the rows of tables, the cardinals, the Crossref records
    m = re.search(r"([a-z0-9_, ]+): every figure of the quotation", notes)
    assert m and set(re.split(r",\s*", m.group(1).strip())) == set(ALL_FIGURES), m and m.group(1)
    card = [r for r, rules in READINGS.items() if any(h == "card" for _, h in rules)]
    m = re.search(r"([a-z0-9_, ]+): the English cardinals", notes)
    assert m and set(re.split(r",\s*", m.group(1).strip())) == set(card), m and m.group(1)
    crf = [r for r in df["id"] if r.startswith("crf_")]
    assert all(r in notes for r in crf) and "the pages and the volume are read" in notes
    assert set(src) == set(df["file"]), sorted(set(src) ^ set(df["file"]))
    # printed pages against PDF pages
    for key, off in OFFSETS.items():
        assert offset_words(off) in version(key), key
        for r in df[df["file"] == key].itertuples():
            g = re.fullmatch(r"p\. (\d+) \(PDF p\. (\d+)\)", r.juan)
            assert g and int(g.group(1)) == int(g.group(2)) + off, (r.id, r.juan)
    assert "printed page = PDF page)" in version("bmr1988_54")
    for r in df[df["file"] == "bmr1988_54"].itertuples():
        assert re.fullmatch(r"p\. \d+", r.juan), (r.id, r.juan)
    assert "printed page = PDF page)" in version("taylor1980_54")
    for r in df[df["file"] == "taylor1980_54"].itertuples():
        g = re.fullmatch(r"p\. (\d+) \(PDF p\. (\d+)\), " + IMG, r.juan)
        assert g and g.group(1) == g.group(2), (r.id, r.juan)
        assert src[r.file]["format"] == "image"
    for key in BY_PDF_PAGE:
        assert "cited by PDF page" in version(key), key
        for r in df[df["file"] == key].itertuples():
            assert re.fullmatch(r"PDF p\. \d+", r.juan), (r.id, r.juan)
    for r in df.itertuples():
        fmt = src[r.file]["format"]
        if fmt == "json":
            assert r.juan == ("API record" if r.file.startswith("cr_") else "authority record"), (r.id, r.juan)
    print(f"ok {len(df)} rows; {len(READINGS)} read by rules, {len(ALL_FIGURES)} by all their figures")


# ---------------------------------------------------------------------------------------------------
# 2. The quotations of the text: each “…” is a rendering of words of rows
TRANSLATIONS = {
    "菜单成本": ("b88_trivial", "ak_menu"),
    "合同乘数": ("t80_mult",),
    "近似理性": ("ak_dubbed",),
}
# the words of the source each rendering renders, in the quotation
KEYWORDS = {
    "b88_trivial": ['"menu costs"'],
    "ak_menu": ['"menu costs"'],
    "t80_mult": ['"contract multiplier."'],
    "ak_dubbed": ['"near-rational"'],
}
# the titles of the text, in 《》, and the published titles of the rows
TITLES = {"《行为宏观经济学与宏观经济行为》": ("ak_title", "BEHAVIORAL MACROECONOMICS AND MACROECONOMIC BEHAVIOR"),
          "《凯恩斯主义宏观经济学之后》": ("ak_bonfire", '"After Keynesian Macroeconomics."'),
          "《总量动态与交错合同》": ("crf_taylor1980", "Aggregate Dynamics and Staggered Contracts"),
          "《效用最大化框架中的交错价格》": ("crf_calvo1983", "Staggered prices in a utility-maximizing framework"),
          "《小菜单成本与大经济周期：一个垄断的宏观经济模型》":
              ("crf_mankiw1985", "Small Menu Costs and Large Business Cycles: A Macroeconomic Model of Monopoly"),
          "《一个带工资与价格惯性的近似理性周期模型》":
              ("crf_ay1985", "A Near-Rational Model of the Business Cycle, with Wage and Price Inertia"),
          "《粘性价格重要性的一些证据》": ("crf_bk2004", "Some Evidence on the Importance of Sticky Prices")}


def tex_text() -> str:
    return "\n".join(l for l in TEX.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("%"))


def text_quotations() -> list[str]:
    """The “…” of the text; the closing question is Chapter 55's and the chapter's own question is in the guide and at
    the end of the opening (both checked by guide() and opening())."""
    t = tex_text().rstrip()
    assert t.endswith(NEXT), "the last words are not Chapter 55's question"
    t = t[:-len(NEXT)]
    assert t.count(GUIDE) == 2, "the question is not in the guide and at the end of the opening"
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
    journals = {"《经济活动论文集》", "《经济学季刊》", "《经济季刊》", "《美国经济评论》", "《政治经济学杂志》", "《货币经济学杂志》"}
    assert titles == set(TITLES) | journals, sorted(titles ^ (set(TITLES) | journals))
    for title, (rid, words) in TITLES.items():
        has(rid, words)
    print(f"ok {n} quotations of the text found in the snapshots ({len(used)} distinct); {len(TITLES)} titles")


# ---------------------------------------------------------------------------------------------------
# 3. Numbers: said() and the parts of the text it does not read
AMOUNT = re.compile(r"(\d[\d,]*(?:\.\d+)?)")
# what is not a number of the story: labels, citations, cross-references, the key equation (models() reads it), the
# display math, the sub- and superscripts of the math, the figures' labels, the name of statsmodels' function
MASKS = [re.compile(r"\\begin\{keyeq\}.*?\\end\{keyeq\}", re.DOTALL),
         re.compile(r"\\\[.*?\\\]", re.DOTALL),
         re.compile(r"\\(?:label|cite|chref|secref|figref|tabref|exref|eqref|ref|nameref|url|fig)\{[^}]*\}"),
         re.compile(r"_\{[^}]*\}|_\d"),
         re.compile(r"\^\{\d+\}|\^\d"),
         re.compile(r"\{(?:fig|tab):[^}]*\}"),
         re.compile(r"arma2ma")]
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


def formula(phrase: str) -> None:
    """A formula of the text whose only numbers are the 0 and 1 of its algebra (the claims made of it are checked by
    models())."""
    found = [figure(d) for d in AMOUNT.findall(mask(phrase))]
    assert found and all(v in (0.0, 1.0) for v in found), (phrase, found)
    said(phrase, *found)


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
    for b in bad[:80]:
        print("    not read:", b)
    assert not bad, f"{len(bad)} numbers of the text not read by said()"
    print(f"ok all {len(runs_)} numbers of the text are read by said() ({len(set(COVERED))} phrases)")


N_ARITHMETIC = 4


def arithmetic() -> None:
    """Every chain a = b (or a ≈ b) of the text's math whose parts are plain arithmetic holds, to the rounding of the
    printed result; a per cent sign divides by 100, ^{n} is a power."""
    n = 0
    for m in re.finditer(r"\$([^$]*)\$", tex_text()):
        vals = []
        for part in re.split(r"=|\\approx", m.group(1)):
            e = part.replace("\\times", "*").replace("\\%", "*0.01").strip()
            e = re.sub(r"\^\{(\d+)\}", r"**\1", e)
            if re.fullmatch(r"[\d.+\-*/() ]+", e) and re.search(r"\d", e):
                vals.append((e, eval(e)))                                       # noqa: S307 - digits and operators only
        for (_, v1), (e2, v2) in zip(vals, vals[1:]):
            g = re.fullmatch(r"-?\d+(?:\.(\d+))?(\*0\.01)?", e2)
            decimals = (len(g.group(1) or "") + (2 if g.group(2) else 0)) if g else 0
            tol = 0.5 * 10 ** -decimals + 1e-9
            assert abs(v1 - v2) <= tol, m.group(1)
            n += 1
    assert n >= N_ARITHMETIC, n
    print(f"ok {n} equalities of plain arithmetic in the text")


def paragraph(start: str) -> str:
    """The paragraph of the text that contains `start`, from `start` to its end."""
    t = tex_text()
    return t[t.index(start):].split("\n")[0]


MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]


def month(rid: str, name: str) -> int:
    """The month a row prints by its English name (or its abbreviation 'Jan.')."""
    has(rid, name)
    return [m[:len(name.rstrip("."))] for m in MONTHS].index(name.rstrip(".")) + 1


# ---------------------------------------------------------------------------------------------------
# The model: King's (2000) section 3, Calvo pricing with nominal income a random walk
HS = (1.0, 0.3, 0.1)                     # the elasticity of real marginal cost to the gap (the book's choice)
SHOCK = 1.0                              # nominal income 1 % above its old path from quarter 1 (fig:nk_irf)
HORIZON = 13                             # quarters 0-12 of fig:nk_irf
MONTHS_PER_QUARTER = 3                   # η = (1 - f)^3 (the book's setting)
SELF_F = 0.20                            # 自测题 1
SELF_EPS = 0.01                          # 自测题 2
HALF_YEAR = 4                            # 争论: the gap halves after a year (four quarters)
WOLMAN_QUARTERS = 40                     # Wolman's ten years, one period a quarter (the book's reading)
VARS = ["dm", "ylag", "y", "pi"]         # the growth of nominal income, last quarter's gap; the gap, inflation


def beta() -> float:
    """King's β (footnote 25)."""
    return facts()["kg_fn25"][0]


def eta_of(f: float) -> float:
    """The probability that a price is not changed in a quarter, from the monthly frequency f."""
    return (1 - f) ** MONTHS_PER_QUARTER


def slope(eta: float, h: float, b: float | None = None) -> float:
    """φ = h (1-η)(1-βη)/η (King's (15))."""
    b = beta() if b is None else b
    return h * (1 - eta) * (1 - b * eta) / eta


def smaller_root(b: float, phi: float) -> float:
    """The smaller root of β z² - (1 + β + φ) z + 1 = 0 (numpy), for the check of linearsolve's solution."""
    r = np.roots([b, -(1 + b + phi), 1])
    assert np.all(np.isreal(r))
    return float(min(r.real))


def equations(fwd, cur, p):
    """The growth of nominal income (AR(1), white noise with ρ = 0), last quarter's gap, the gap y = m - P written in
    changes (y - y(-1) = Δm - π), and the New Keynesian Phillips curve π = β E π(+1) + φ y."""
    return np.array([p.rho * cur.dm - fwd.dm,
                     fwd.ylag - cur.y,
                     cur.y - cur.ylag - cur.dm + cur.pi,
                     p.beta * fwd.pi + p.phi * cur.y - cur.pi])


def build(b: float, phi: float, rho: float = 0.0):
    """linearsolve's model at the zero steady state, approximated (exactly: the model is linear) and solved."""
    par = pd.Series(dict(beta=b, phi=phi, rho=rho))
    m = ls.model(equations=equations, variables=VARS, shock_names=["e_m"], parameters=par, n_states=2, n_exo_states=1)
    m.set_ss(pd.Series(0.0, index=VARS))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        m.approximate_and_solve(log_linear=False)
    return m


@lru_cache(maxsize=None)
def theta(eta: float, h: float) -> float:
    """θ by linearsolve: last quarter's gap carries into this quarter's with the weight θ."""
    m = build(beta(), slope(eta, h))
    return float(m.p[1, 1])


def half_life(th: float) -> float:
    return float(np.log(0.5) / np.log(th))


@lru_cache(maxsize=None)
def frequencies() -> dict[str, float]:
    """The monthly frequencies of the table, as fractions: the euro area and the US (Dhyne et al., the 50 products),
    the US without sales (Nakamura and Steinsson's medians, the low and the high end)."""
    F = facts()
    T2, N = F["w524_t2_freq"], F["ns_fact1"]
    return {"euro": T2[1] / 100, "us": T2[3] / 100, "ns_low": N[0] / 100, "ns_high": N[1] / 100}


def eta_euro() -> float:
    return eta_of(frequencies()["euro"])


@lru_cache(maxsize=None)
def irf(h: float, T: int = HORIZON) -> pd.DataFrame:
    """fig:nk_irf: the gap and the price level (per cent of the old path) after nominal income rises 1 % for good in
    quarter 1 (quarter 0 is the old path), the euro area's η."""
    m = build(beta(), slope(eta_euro(), h))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        m.impulse(T=T, t0=1, shocks=[SHOCK], normalize=False)
    ir = m.irs["e_m"]
    out = pd.DataFrame({"y": ir["y"].to_numpy(), "P": np.cumsum(ir["pi"].to_numpy()),
                        "m": np.cumsum(ir["dm"].to_numpy())})
    assert len(out) == T and np.allclose(out.iloc[0], 0)
    return out


def equations_temporary(fwd, cur, p):
    """The case of 争论 (King's purely temporary variation): the level of nominal income is white noise (above its path for one quarter only), last
    quarter's price level is a state, the gap y = m - P, and the curve in levels π = P - P(-1)."""
    return np.array([p.rho * cur.m - fwd.m,
                     fwd.Plag - cur.P,
                     cur.y - cur.m + cur.P,
                     p.beta * (fwd.P - cur.P) + p.phi * cur.y - (cur.P - cur.Plag)])


@lru_cache(maxsize=None)
def irf_temporary(h: float, T: int = HORIZON) -> pd.DataFrame:
    """Nominal income 1 % above its path in quarter 1 only, the euro area's η (linearsolve)."""
    par = pd.Series(dict(beta=beta(), phi=slope(eta_euro(), h), rho=0.0))
    m = ls.model(equations=equations_temporary, variables=["m", "Plag", "y", "P"], shock_names=["e_m"],
                 parameters=par, n_states=2, n_exo_states=1)
    m.set_ss(pd.Series(0.0, index=["m", "Plag", "y", "P"]))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        m.approximate_and_solve(log_linear=False)
        m.impulse(T=T, t0=1, shocks=[SHOCK], normalize=False)
    ir = m.irs["e_m"]
    return pd.DataFrame({"m": ir["m"].to_numpy(), "y": ir["y"].to_numpy(), "P": ir["P"].to_numpy()})


def taylor_ma() -> np.ndarray:
    """The pure moving-average weights of Taylor's ARMA(2,1) process, lags 0-10 (statsmodels' arma2ma)."""
    a1, a2, m1 = facts()["t80_arma"]
    return arma2ma(np.r_[1, -a1, a2], np.r_[1, m1], lags=11)


def taylor_table() -> pd.DataFrame:
    """Table 2 of Taylor (1980), lags 0-10: the observed weights, the theoretical ones for contracts of 2 and 3
    quarters."""
    F = facts()
    obs, n2, n3 = F["t80_t2_obs"], F["t80_t2_n2"], F["t80_t2_n3"]
    # the observed row begins with its sample (1954:1-1976:4); the model rows with N
    assert obs[:4] == F["t80_sample"][:1] + [1] + F["t80_sample"][1:] + [4] and n2[0] == 2 and n3[0] == 3
    df = pd.DataFrame({"obs": obs[4:], "n2": n2[1:], "n3": n3[1:]})
    assert len(df) == 11 and (df.iloc[0] == 1).all()
    return df


@lru_cache(maxsize=None)
def table3() -> pd.DataFrame:
    """Table 3 of Dhyne et al.: the monthly frequency (%) by product type, the euro area and the US (50 products)."""
    F = facts()
    e, u = F["w524_t3_euro"], F["w524_t3_us"]
    kinds = ["unprocessed", "processed", "energy", "neig", "services", "total"]
    # the columns: the text names the first five in the euro area's order (w524_t3_text); the sixth is the total of
    # Table 2's 50 products
    t = F["w524_t3_text"]
    assert (e[2], e[0], e[1], e[3], e[4]) == tuple(t)
    has("w524_t3_text", "Energy prices", "unprocessed food prices", "processed food", "non-energy industrial goods",
        "Prices of services")
    assert e[5] == F["w524_t2_freq"][1] == F["w524_fact1"][1] and u[5] == F["w524_t2_freq"][3]
    assert len(e) == 7 and len(u) == 6                       # the euro area's seventh column has no US figure
    return pd.DataFrame({"euro": e[:6], "us": u}, index=kinds)


TABLE9 = ("implicit", "explicit", "cost", "coord", "quality", "temp", "nonprice", "menu", "info", "thresh")


@lru_cache(maxsize=None)
def table9() -> pd.Series:
    """Table 9 of Fabiani et al.: the euro area's mean score of each of the ten theories."""
    F = facts()
    return pd.Series({k: F[f"w535_t9_{k}"][0] for k in TABLE9})


def models() -> None:
    """The equations as printed; the algebra of the deeper box and of θ = η on random draws; linearsolve against the
    quadratic's root, and King's (16) with autocorrelated growth; the claims of the text on the model."""
    t = TEX.read_text(encoding="utf-8")
    F = facts()
    a1, a2, m1 = F["t80_arma"]
    for eq in (f"u_t={a1:.2f}\\,u_{{t-1}}-{a2:.2f}\\,u_{{t-2}}+\\xi_t+{m1:.2f}\\,\\xi_{{t-1}},",
               EQ11, EQ12, KEYEQ, DEEP1, DEEP2, DEEP3, BMR1, SOLUTION):
        assert eq in t, eq
    has("t80_arma", "ut = 1.39ut-1 - .49ut-2 + rt + .27rt-1")
    has("kg_eq11", "ηPt−1 + (1 − η)Pt∗")
    has("kg_eq13", "ηβEt Pt+1 + (1 − βη)[ψ t + Pt ]")
    has("kg_eq15", "Pt − Pt−1 = β(Et Pt+1 − Pt )")
    has("kg_phi", "φ = h (1−η)(1−βη)")
    has("kg_eq17", "θ [yt−1 − y]")
    has("kg_root", "βz2 − [1 + β + φ]z + 1 = 0")
    rng = np.random.default_rng(54)
    for _ in range(300):
        e, b, h = rng.uniform(0.05, 0.95), rng.uniform(0.9, 0.999), rng.uniform(0.01, 2)
        # the deeper box: the two equations at t, with E_t x(t+1), P(t-1), ψ(t) given, and the first one at t+1
        Pm, Ex1, psi = rng.normal(size=3)
        A = np.array([[1, -(1 - e), 0], [-(1 - b * e), 1, 0], [-e, 0, 1]])          # unknowns P(t), x(t), E P(t+1)
        P, x, EP1 = np.linalg.solve(A, [e * Pm, e * b * Ex1 + (1 - b * e) * psi, (1 - e) * Ex1])
        assert np.isclose(P - e * b * EP1, e * (Pm - e * b * P) + (1 - e) * (x - e * b * Ex1))       # DEEP2
        assert np.isclose(1 + e ** 2 * b - (1 - e) * (1 - b * e), e * (1 + b))                   # the coefficient
        assert np.isclose(P - Pm, b * (EP1 - P) + (1 - e) * (1 - b * e) / e * psi)               # DEEP3
        # x(t) as the weighted sum of (12) when ψ + P is constant from t on: the weights sum to 1
        j = np.arange(4000)
        assert np.isclose(((1 - b * e) * (b * e) ** j).sum(), 1)
        assert np.isclose(((1 - e) * e ** j).sum(), 1)                                   # the ages of the prices
        assert np.isclose((np.arange(1, 4001) * (1 - e) * e ** j).sum(), 1 / (1 - e))     # the mean duration
        # θ = η when h = 1: η solves the quadratic, the roots multiply to 1/β, the other root is 1/(βη) > 1
        phi1 = slope(e, 1.0, b)
        assert np.isclose(b * e ** 2 - (1 + b) * e - (1 - e) * (1 - b * e) + 1, 0)
        assert np.isclose(b * e ** 2 - (1 + b + phi1) * e + 1, 0)
        assert np.isclose(smaller_root(b, phi1), e) and 1 / (b * e) > 1
        # linearsolve: θ is the smaller root, the rules are y = θ y(-1) + θ Δm and P = θ P(-1) + (1 - θ) m
        phi = slope(e, h, b)
        m = build(b, phi)
        th = smaller_root(b, phi)
        assert 0 < th < 1 and np.isclose(m.p[1, 1], th) and np.isclose(m.p[1, 0], th)
        assert np.allclose(m.f[0], [th, th]) and np.isclose(m.p[0, 0], 0)
        assert (h < 1) == (th > e + 1e-12) or np.isclose(h, 1)                                    # h < 1: θ > η
        # with autocorrelated growth ρ, King's (16) gives y = θ y(-1) + θ (1 - βρ)/(1 - βθρ) Δm
        rho = rng.uniform(-0.5, 0.9)
        mr = build(b, phi, rho)
        assert np.isclose(mr.p[1, 1], th) and np.isclose(mr.f[0, 0], th * (1 - b * rho) / (1 - b * th * rho))
        # the BMR loss: exact for a quadratic profit, the error of a cubic is third order
        c, d, k = rng.uniform(0.5, 2), rng.uniform(0.1, 1), rng.uniform(-0.3, 0.3)
        prof = lambda p: -d * (p - c) ** 2 + k * (p - c) ** 3                              # noqa: E731
        for gap in (1e-2, 1e-3):
            loss = prof(c) - prof(c - gap)
            approx = 0.0 * gap - 0.5 * (-2 * d) * gap ** 2                                   # Π'(P°) = 0, Π'' = -2d
            assert abs(loss - approx) <= abs(k) * gap ** 3 + 1e-15
    # King's (12) and (13): iterating (13) forward gives the sum of (12) with nominal marginal cost ψ(t+j) + P(t+j);
    # the P_t King prints inside the sum does not (the text says so and writes P_{t+j})
    for _ in range(20):
        e, b = rng.uniform(0.05, 0.95), rng.uniform(0.9, 0.999)
        T = 400
        psi, P = rng.normal(size=T), np.cumsum(rng.normal(size=T))
        psi[200:], P[200:] = psi[199], P[199]                           # constant from quarter 199 on
        x = np.empty(T)
        x[-1] = psi[-1] + P[-1]
        for t in range(T - 2, -1, -1):
            x[t] = e * b * x[t + 1] + (1 - b * e) * (psi[t] + P[t])                                       # (13)
        w = (1 - b * e) * (b * e) ** np.arange(T)
        for t in (0, 50, 120):
            right = (w[:T - t] * (psi[t:] + P[t:])).sum() + (b * e) ** (T - t) * (psi[-1] + P[-1])
            printed = (w[:T - t] * (psi[t:] + P[t])).sum() + (b * e) ** (T - t) * (psi[-1] + P[t])
            assert np.isclose(x[t], right) and not np.isclose(x[t], printed)
    # φ larger, θ lower; η larger, θ larger (h fixed)
    es = np.linspace(0.05, 0.95, 50)
    for h in HS:
        ths = [theta(e, h) for e in es]
        assert np.all(np.diff(ths) > 0)
    phis = np.linspace(0.001, 2, 50)
    assert np.all(np.diff([smaller_root(beta(), p) for p in phis]) < 0)
    # the paths: y = θ^k, P = 1 - θ^k after the shock; in the long run P = 1 and y = 0
    for h in HS:
        ir, th = irf(h), theta(eta_euro(), h)
        k = np.arange(1, HORIZON)
        assert np.allclose(ir["y"][1:], th ** k) and np.allclose(ir["P"][1:], 1 - th ** k)
        assert np.allclose(ir["m"][1:], SHOCK)
        late = irf(h, 400)
        assert abs(late["P"].iloc[-1] - SHOCK) < 1e-9 and abs(late["y"].iloc[-1]) < 1e-9
    # Taylor's process: statsmodels' arma2ma
    assert inspect.getsource(arima_process.arma2ma).count("def arma2ma") == 1
    # the libraries
    assert dist_version("linearsolve") == "3.6.3"
    src = inspect.getsource(ls.klein)
    assert "based on Klein (2000)" in src and "ordqz" in src
    lic = Path(ls.__file__).parents[1] / "linearsolve-3.6.3.dist-info" / "licenses" / "LICENSE"
    assert lic.read_text(encoding="utf-8").startswith("The MIT License (MIT)")
    req = (ROOT / "requirements.txt").read_text(encoding="utf-8")
    assert "linearsolve==3.6.3" in req and f"statsmodels=={dist_version('statsmodels')}" in req
    assert re.search(r"linearsolve==3\.6\.3 .*Chapters? 53.*54", req)
    print("ok the equations as printed, the algebra on 300 random draws, linearsolve against the quadratic, the paths")


EQ11 = "P_t=\\eta P_{t-1}+(1-\\eta)\\,x_t ,\n\\]"
EQ12 = "x_t=(1-\\beta\\eta)\\sum_{j=0}^{\\infty}(\\beta\\eta)^{j}\\,\\E_t\\bigl(\\psi_{t+j}+P_{t+j}\\bigr),"
KEYEQ = ("\\pi_t=\\beta\\,\\E_t\\pi_{t+1}+\\phi\\,y_t ,\\qquad \\phi=h\\,\\frac{(1-\\eta)(1-\\beta\\eta)}{\\eta} ."
         "\\label{eq:nk-nkpc}")
DEEP1 = "P_t=\\eta P_{t-1}+(1-\\eta)\\,x_t ,\\qquad x_t=\\eta\\beta\\,\\E_tx_{t+1}+(1-\\beta\\eta)(\\psi_t+P_t) ,"
DEEP2 = ("P_t-\\eta\\beta\\,\\E_tP_{t+1}=\\eta\\,(P_{t-1}-\\eta\\beta P_t)+(1-\\eta)(x_t-\\eta\\beta\\,\\E_tx_{t+1}) .")
DEEP3 = "P_t-P_{t-1}=\\beta\\,(\\E_tP_{t+1}-P_t)+\\frac{(1-\\eta)(1-\\beta\\eta)}{\\eta}\\,\\psi_t\n\\]"
BMR1 = ("\\Pi(P^{o})-\\Pi(P)\\approx\\Pi'(P^{o})\\,(P^{o}-P)-\\tfrac{1}{2}\\,\\Pi''(P^{o})\\,(P^{o}-P)^{2} ,")
SOLUTION = "P_t=\\theta P_{t-1}+(1-\\theta)\\,m_t ,\\qquad y_t=\\theta\\,y_{t-1}+\\theta\\,\\Delta m_t ,"


# ---------------------------------------------------------------------------------------------------
# 4. The text, section by section
def guide(F, Y, Q):
    t = TEX.read_text(encoding="utf-8")
    assert f"\\guidequestion{{{GUIDE}}}" in t and GUIDE == PREV
    assert chapter("ch53_rbc").rstrip().endswith(PREV)                          # 第 53 章交来的问题
    assert "\\guideprereq{\\chref{ch:rbc}\\enspace\\nameref{ch:rbc}}" in t
    assert "\\chapterstub" not in t
    said("由泰勒（1980）的交错合同与卡尔沃（1983）定价推出新凯恩斯菲利普斯曲线", F["kg_taylorj"][0], F["kg_calvo"][0])
    assert Y["crf_mankiw1985"] == Y["crf_ay1985"]
    said("菜单成本（曼昆 1985）与近似理性（阿克洛夫与耶伦 1985）", Y["crf_mankiw1985"], Y["crf_ay1985"])


def opening(F, Y, Q):
    T = F["ak_title"]
    has("ak_title", "Prize Lecture, December 8, 2001")
    said("2001 年 12 月 8 日，阿克洛夫（George A. Akerlof，1940 年生）作诺贝尔奖演讲", T[1], month("ak_title", "December"),
         T[0], F["loc_akerlof"][0])
    has("loc_akerlof", "Akerlof, George A.")
    has("ak_zealous", "much more zealous", "consistent with maximizing behavior")
    has("ak_gaveup", "sticky money wages")
    has("ak_relied", "imperfect information", "technology shocks")
    has("ak_bonfire", "celebratory bonfire")
    has("ak_reverse", "small and reasonable deviations", "no effect on real income and output")
    has("ak_yellen", "Janet Yellen", "efficiency wages and monopolistic competition")
    has("loc_yellen", "Yellen, Janet L.")
    said("耶伦（Janet L. Yellen，1946 年生）", F["loc_yellen"][0])
    has("ak_object", "not maximizing")
    has("ak_barro", "complaint about staggered contract models")
    said("巴罗（Robert J. Barro，1944 年生）1977 年对交错合同模型的批评", None, F["ak_barro"][0])
    assert paragraph("阿克洛夫讲的是另一条路").endswith(GUIDE)


def world(F, Y, Q):
    bmr = year_of("bmr1988_54", r"Brookings Papers on Economic Activity (\d{4}):1")
    has("loc_mankiw", "Mankiw, N. Gregory")
    said("Ball、曼昆（N. Gregory Mankiw，1958 年生）与 Romer 1988 年在布鲁金斯学会的《经济活动论文集》上回顾这场争论",
         F["loc_mankiw"][0], bmr)
    has("b88_challenge", "new classical school", "challenged Keynesians to explain the rigidities")
    said("1970 年代兴起的新古典学派", F["b88_challenge"][0])
    has("b88_trivial", "printingnew menus and catalogs", "replacingprice tags", "sound trivial")
    has("b88_common", "A common but mistaken response", "implicit contracts, customer markets", "efficiencywages",
        "insider-outsiderrelationships")
    has("b88_problem", "rigidities in real wages and prices", "rigidities in nominal wages")
    has("b88_real", "no impedimentto completeflexibility", "does not require any change in real prices")
    has("a06_pt", "influential paper by Phelps and one of his students, John Taylor")
    a06 = year_of("adv2006_54", r"Nobel (\d{4})")
    said("瑞典皇家科学院为 2006 年的奖发布了科学背景", a06)
    has("loc_taylor", "Taylor, John Brian")
    said("泰勒（John B. Taylor，1946 年生）1977 年合写过一篇有影响的论文", F["loc_taylor"][1], F["a06_pt"][0])
    has("a06_fischer", "the same basic theme", "even under rational expectations")
    said("Fischer（1977）发挥了同一个主题", F["a06_fischer"][0])
    has("a06_t79", "staggered wage setting", "under rational expectations")
    said("泰勒（1979）说明了交错的工资决定", F["a06_t79"][0])
    has("loc_calvo_head", "Calvo, Guillermo A.")
    has("a06_calvo", "Another of Phelps's students", "old prices die off asymptotically", "greatly facilitated")
    said("卡尔沃（Guillermo A. Calvo，1941 年生）", F["loc_calvo"][0])
    has("a06_common", "very common in the New Keynesian literature")
    has("t80_thanks", "Guillermo Calvo and Edmund Phelps", "extensive discussions")
    assert column("juan")["t80_thanks"].startswith("p. 1 ")
    said("泰勒 1980 年的论文在首页的脚注里感谢卡尔沃与菲尔普斯的大量讨论", F["kg_taylorj"][0])
    M, A = F["crf_mankiw1985"], F["crf_ay1985"]
    assert M[1] == A[2] and Y["crf_mankiw1985"] == Y["crf_ay1985"]
    said("1985 年，《经济学季刊》第 100 卷登出两篇文章", Y["crf_mankiw1985"], M[1])
    has("b88_insight", "central insight", "can be large even if the frictions preventing full nominal flexibility are "
                                          "slight")
    king = year_of("king2000_54", r"Summer (\d{4})")
    said("King 2000 年在里士满联邦储备银行的《经济季刊》上综述他所说的新 IS—LM 模型", king)
    assert "The New IS-LM Model" in version("king2000_54")
    # 本意是把旧酒装进一个更牢靠的新瓶 (paraphrased: King puts the phrase in quotation marks and credits it in his
    # footnote 16 to Phelps and Taylor (1977), so the text does not quote it as King's)
    has("kg_wine", "old wine in a new and more secure bottle")
    has("kg_wine2", "microfoundations that earlier Keynesian theories lacked")
    say("新凯恩斯关于总供给的研究，本意是把旧酒装进一个更牢靠的新瓶")
    has("kg_four", "costly price adjustment, asynchronous price adjustment, forward-looking price setting, and "
                   "monopolistic competition")
    said("曼昆与 Romer（1991）编的两卷文集强调四个关键想法", F["kg_four"][0])


def staggered(F, Y, Q):
    t79 = year_of("taylor1979_54", r"May (\d{4})")
    assert "Papers and Proceedings" in version("taylor1979_54")
    said("泰勒 1979 年在《美国经济评论》的会议论文专辑里写道", t79)
    has("t79_staggered", "all contract decisions in the economy are not made at the same point in time")
    has("t79_central", "the central feature")
    has("t79_july", "last one year", "evenly staggered")
    jan, jul = month("t79_july", "January"), month("t79_july", "July")
    said("一半在 1 月签，一半在 7 月签", jan, jul)
    said("7 月签合同的人知道，1 月签的合同还要管半年", jul, jan)
    assert jul - jan == 6                                                        # 半年
    said("1 月签的人也一样", jan)
    said("一次冲击以后美国失业的反应：泰勒（1980）表中的移动平均权重", F["kg_taylorj"][0])
    assert Y["crf_taylor1980"] == F["kg_taylorj"][0] and F["crf_taylor1980"][2] == 88
    said("泰勒 1980 年在《政治经济学杂志》上发表《总量动态与交错合同》", F["kg_taylorj"][0])
    has("t80_mult", "each contract is written relative to other contracts", "passed on from one contract to another")
    has("t80_abs1", "unemployment persistence", "postwar business cycles in the United States")
    said("他在摘要里说，短到 1 年的交错工资合同", F["t80_abs1"][0])
    has("t80_abs2", "persist beyond the length of the longest contract", "increase for several periods before "
                                                                         "diminishing")
    # the ARMA(2,1): two autoregressive coefficients and one moving-average one
    has("t80_males", "ARMA (2,1)", "males 20 and over", "labor force composition shifts", "pure moving-average form")
    a = F["t80_arma"]
    assert len(a) == 3
    said("他先给 20 岁以上男性的季度失业率估计一个 ARMA(2, 1) 过程", F["t80_males"][0], 2, 1)
    has("t80_arma", "serially uncorrelated error term", "quarterly unemp")
    ma = taylor_ma()
    obs = taylor_table()["obs"].to_numpy()
    said("第 0 季是 1，往后依次是 1.66、1.82、1.71", 0, ma[0], ma[1], ma[2], ma[3])
    assert np.allclose(np.round(ma[:4], 2), obs[:4])
    diff = np.abs(ma[4:] - obs[4:])
    said("前三个与他的表里的观察值相同，往后差 0.01 到 0.03", diff.min(), diff.max())
    assert np.all(np.round(ma[4:], 2) != obs[4:])
    said("他的表把 1954 年第一季度到 1976 年第四季度观察到的权重", *F["t80_sample"])
    tb = taylor_table()
    n2, n3 = tb["n2"].to_numpy(), tb["n3"].to_numpy()
    said("观察到的权重第 2 季最高，是 1.82，第 10 季还有 0.28", int(np.argmax(obs)), obs.max(), 10, obs[10])
    said("3 个季度的合同也在第 2 季最高，是 1.86，第 10 季是 0.12", F["t80_t2_n3"][0], int(np.argmax(n3)), n3.max(), 10,
         n3[10])
    said("2 个季度的合同第 1 季就到最高，是 1.64，第 10 季只剩 0.03", F["t80_t2_n2"][0], int(np.argmax(n2)), n2.max(), 10,
         n2[10])
    ratios = n2[2:9] / n2[1:8]
    said("2 个季度的合同从第 1 季到第 8 季，每季的权重几乎按同一个比例递减，只剩前一季的 0.63 到 0.65", F["t80_t2_n2"][0], 1,
         8, ratios.min(), ratios.max())
    assert n2[9] / n2[8] > ratios.max() + 0.05                                  # the rounding shows after lag 8
    has("t80_similar", "quite similar to the observed serial correlation")
    has("t80_two", "substantially less serial correlation")
    said("泰勒说，3 个季度与 4 个季度的合同同观察到的失业序列相关很相似，2 个季度的合同给的序列相关则少得多",
         *F["t80_similar"], F["t80_two"][0])
    has("t80_param", "parametric assumption")
    P80 = F["t80_param"]
    assert np.isclose(P80[0] * P80[1], P80[2])
    said("模型的两个参数取 0.5 与 0.2，乘积是 0.1", *P80)
    has("t80_caveat", "dependent on our parameter choice", "reduce persistence", "general humped shape")
    say("他也承认，结果在一定程度上取决于参数的选择：乘积更大，持续性会减弱，可滞后分布先升后降的形状不变")
    has("t80_capability", "no other source of persistence", "reasonably short")
    # the figure's caption
    said("（第 0 季为 1）", 0, 1)
    said("观察值据 20 岁以上男性的季度失业率，1954 年第一季度到 1976 年第四季度", F["t80_males"][0], *F["t80_sample"])
    said("合同长 2 个或 3 个季度", F["t80_t2_n2"][0], F["t80_t2_n3"][0])
    # King on Taylor and Calvo
    has("kg_taylorj", "every J periods", "J is assumed to be fixed")
    said("King 说，泰勒（1980）那样的模型假定企业每 $J$ 期调一次价", F["kg_taylorj"][0])
    has("kg_calvo", "stochastic adjustment model", "constant probability of being able to adjust its price every period")
    said("卡尔沃（1983）提出的是另一种随机调整的模型", F["kg_calvo"][0])
    assert Y["crf_calvo1983"] == F["kg_calvo"][0]
    said("卡尔沃的论文题为《效用最大化框架中的交错价格》，登在《货币经济学杂志》第 12 卷", F["crf_calvo1983"][2])
    has("kg_eta", "unable to adjust its price in a given period, which will be called η")
    formula("于是每期有 $1-\\eta$ 的企业调价")
    has("kg_fraction", "stuck with a price that is j periods old is (1 − η)ηj")
    formula("价格已经 $j$ 期没动的企业占 $(1-\\eta)\\eta^{j}$")
    formula("一个价格平均保持 $1/(1-\\eta)$ 期（本书的推导）")
    has("kg_first", "discrete adjustments which occur at irregularly spaced intervals")
    has("kg_similar", "similar in the broad predictions", "small apparent cost")
    # the first compare box
    said("{泰勒（1979，1980）}{卡尔沃（1983）}", F["a06_t79"][0], F["kg_taylorj"][0], F["kg_calvo"][0])
    has("kg_fn20a", "independent of the time since the last price adjustment")
    said("两期的例子里，一半在 1 月定，一半在 7 月定", month("t79_july", "January"), month("t79_july", "July"))
    formula("价格的年龄从 0 期到很多期都有，各占 $(1-\\eta)\\eta^{j}$")
    # the price level, (11)
    has("kg_loglinear", "simple loglinear specification", "average of prices")
    said("他的式 (11) 后一个等号是", F["kg_eq11"][0])
    formula("改写成 $P_t-P_{t-1}=(1-\\eta)(x_t-P_{t-1})$")
    has("kg_partial", "only gradually", "just being the microeconomic probability of price adjustment")
    # (12)
    has("kg_forward", "may be sticky in future periods", "rationally consider future market conditions")
    has("kg_rule12", "forward-looking pricing rule (12)")
    said("他的式 (12) 去掉价格冲击项是", F["kg_rule12"][0])
    has("kg_eq12", "distributed lead of nominal marginal cost", "real marginal cost is ψ t", "ψ t + Pt")
    # King prints E_t[ψ_{t+j} + P_t] in (12) (page image of p. 61); the text corrects it to P_{t+j}, which his (13)
    # implies (models() iterates (13) and finds the sum with P_{t+j}, not with P_t)
    said("与他说的名义边际成本和他的式 (13) 都不合", F["kg_eq13"][0])
    has("kg_discount", "very close to, but less than one", "lower probability of being stuck with today's price")
    said("$\\beta$ 是通常的市场贴现因子，很接近 1 而小于 1", 1, 1)
    formula("权重 $(1-\\beta\\eta)(\\beta\\eta)^{j}$ 之和是 1")
    has("kg_permanent", "raise its price proportionately", "permanent", "(1 − βη)", "temporary")
    formula("若只在本期，$x_t$ 只动 $1-\\beta\\eta$")
    # (14) and (15)
    has("kg_heroic0", "heroic")
    has("kg_heroic", "positively related to the output gap", "elasticity of this response")
    has("kg_eq14", "ψ t = h(yt − y t )")
    said("他的式 (14) 是 $\\psi_t=h\\,y_t$", F["kg_eq14"][0])
    has("kg_shortcut", "complicated, difficult, and controversial")
    has("kg_articulated", "useful approximation", "particular values of h")
    has("kg_weak", "weakness of the New IS-LM model")
    said("三条合起来，就是 King 的式 (15)", F["kg_eq15"][0])
    has("kg_phi", "explicit linking")
    has("kg_neutral", "purely nominal disturbance", "no effect on the level of real economic activity")
    # the deeper box
    has("kg_appA", "Update the first equation, take expectations, multiply by ηβ and subtract the result")
    said("King 在附录 A 里推导式 (15)", F["kg_eq15"][0])
    said("后一条是式 (12) 的递推形式，即他的式 (13)", F["kg_rule12"][0], F["kg_eq13"][0])
    formula("右边最后的括号按第二条等于 $(1-\\beta\\eta)(\\psi_t+P_t)$")
    formula("系数是 $1+\\eta^{2}\\beta-(1-\\eta)(1-\\beta\\eta)=\\eta(1+\\beta)$")


def menu(F, Y, Q):
    has("b88_eq1", "Taylor expansion", "profit loss from not adjustingas (1)")
    said("这是他们的式 (1)", F["b88_eq1"][0])
    has("b88_second", "P* maximizesprofits", "second order", "square of (P* - P)")
    has("b88_firstorder", "first-orderincrease in real aggregatedemand")
    has("b88_first", "Y = MIP", "proportionalto the changein money")
    has("b88_welfare", "second orderwhile the macroeconomiceffects are first order")
    has("ak_flat", "second-differentiable in its own price", "flat in the neighborhood")
    has("ak_eps", "increases by a fraction ε", "keep their prices unchanged")
    E = F["ak_eps2"]
    assert np.isclose(E[0] ** 2, E[1])
    said("$\\varepsilon$ 若是 0.05，平方只有 0.0025", *E)
    has("ak_eps2", "approximately proportional to the square of ε", "apt to be small")
    has("ak_firstorder", "proportional to income", "first-order - proportional to ε")
    has("ak_rule", "rule of thumb of keeping prices constant", "caused by a change in the money supply")
    has("ak_dubbed", "second-order (or small.)")
    has("ak_menu", "fixed costs for making a price change", "an order larger than the menu cost")
    has("b88_puzzle", "resolves the puzzle", "refuse to incur the smallcosts")
    has("b88_private", "the private incentives are small")
    has("b88_adx", "Aggregate Demand Externalities", "Blanchard and Kiyotaki")
    has("b88_cannot", "cannotend the recession", "much smallerthan the costs of the recession")
    has("b88_pollution", "classic example of pollution", "trashcan at the end of the block")
    has("b88_ignore", "only one of manypolluters")
    has("b88_pollution2", "not a mystery even thoughmenu costs are small")
    has("b88_ballromer", "Ball and Romer", "smallresponses of real wages and real prices to changes in real demand")
    has("b88_implausible", "implausible parameter values")
    has("b88_labor", "labor supply is highly elastic", "appear small")
    has("b88_efficiency", "real rigidityin the labor market", "imperfect competition and menu costs in the goods market")
    has("b88_staglit", "literatureon staggeredprice setting")
    has("b88_stagger", "changeprices at differenttimes", "muchlongerthanthe time betweenadjustments")


def solve(F, Y, Q):
    has("kg_friedman", "Milton Friedman (1970, p. 49)", "divided between responses of real output and the price level")
    # King cites Friedman (1970, p. 49) for the question; he does not quote him
    said("King 从弗里德曼（Milton Friedman，1912—2006）1970 年提出的问题说起", None, None, F["kg_friedman"][0])
    say("照 King 的概括，弗里德曼强调", "King 用新凯恩斯菲利普斯曲线回答这个问题")
    has("kg_division", "division of nominal income changes into prices and output")
    has("kg_rule", "nominal income is exogenous", '"white noise" shocks')
    has("kg_noshocks", "capacity is expected to be constant", "no price shocks")
    has("kg_rw1", "strong form of the quantity equation", "random walk")
    has("kg_rw2", "monetary policy rule which makes nominal income equal to an exogenous random walk")
    said("产能取 0，于是缺口 $y_t=m_t-P_t$", 0)
    has("kg_eq16", "(βθ )j Et (Yt+j − y)")
    # (16) and (17) as printed carry the autocorrelation ρ of nominal income growth; the text gives them at ρ = 0
    has("kg_eq17", "(θ )[Yt − Yt−1 ]")
    has("kg_rule", "ρ(Yt−1 − Yt−2 )")
    said("名义收入的增长不自相关时，他的式 (16) 与 (17) 化为", F["kg_eq16"][0], F["kg_eq17"][0])
    has("kg_root", "smaller root", "between zero and one")
    formula("$\\theta$ 是 $\\beta z^{2}-(1+\\beta+\\phi)z+1=0$ 较小的根")
    formula("这个根在 0 与 1 之间")
    has("kg_different", "different from the extent of price stickiness η", "increases in η lead to larger values of θ")
    has("kg_system", "system property")
    has("kg_lower", "increases in φ will lower the smaller root θ")
    has("kg_split", "random walk", "controls the split of a change in nominal income between output and the price level")
    has("kg_sticky", "more sticky", "greater effect on real output")
    said("照上面的解，名义收入多 1\\%，产出当期多 $\\theta$\\%，价格水平高 $(1-\\theta)$\\%", SHOCK, 1)
    ir = irf(1.0)
    assert np.isclose(ir["y"][1], theta(eta_euro(), 1.0)) and np.isclose(ir["P"][1], 1 - ir["y"][1])
    formula("$h=1$ 时有一个简单的结果")
    formula("把 $z=\\eta$ 代入二次式，$\\beta\\eta^{2}-(1+\\beta)\\eta-(1-\\eta)(1-\\beta\\eta)+1$ 展开以后恰好是零；"
            "两根之积是 $1/\\beta$，另一个根 $1/(\\beta\\eta)$ 大于 1")
    formula("价格水平每期补上剩下差距的 $1-\\eta$")
    formula("$h$ 小于 1，$\\phi$ 变小，$\\theta$ 就比 $\\eta$ 大")
    v = dist_version("linearsolve").split(".")
    said("本书用 linearsolve（3.6.3 版）求解同一个模型", float(f"{v[0]}.{v[1]}"), float(v[2]))
    # the example
    b = beta()
    said("一期取一个季度，$\\beta=0.99$，这是 King 脚注里的值", b)
    formula("一个季度里都不调价的概率是 $\\eta=(1-f)^{3}$")
    fr = frequencies()
    T2 = F["w524_t2_freq"]
    has("w524_t2_freq", "50 product sample")
    e_eu, e_us = eta_of(fr["euro"]), eta_of(fr["us"])
    said("欧元区：Dhyne 等人 50 种商品的样本，每月调价的频率是 15.1\\%", T2[0], T2[1])
    said("$\\eta=(1-0.151)^{3}=0.612$，一个价格平均保持 $1/(1-0.612)=2.58$ 个季度", 1, fr["euro"], e_eu, 1, 1, e_eu,
         1 / (1 - e_eu))
    said("美国：同样的样本是 24.8\\%\\cite{dhyne2005}，$\\eta=(1-0.248)^{3}=0.425$", T2[3], 1, fr["us"], e_us)
    N = F["ns_fact1"]
    said("Nakamura 与 Steinsson 给的中位数是每月 9\\% 到 12\\%", N[0], N[1])
    said("$\\eta$ 在 0.68 与 0.75 之间", eta_of(fr["ns_high"]), eta_of(fr["ns_low"]))
    th = {h: theta(e_eu, h) for h in HS}
    assert np.isclose(th[1.0], e_eu)
    said("$h=1$ 时 $\\theta=\\eta$。欧元区 $h=0.3$ 时 $\\phi=0.075$，$\\theta=0.764$；$h=0.1$ 时 $\\phi=0.025$，"
         "$\\theta=0.858$", 1, 0.3, slope(e_eu, 0.3), th[0.3], 0.1, slope(e_eu, 0.1), th[0.1])
    said("缺口减半要 $\\ln 0.5/\\ln\\theta$ 个季度", 0.5)
    hl = {h: half_life(th[h]) for h in HS}
    said("欧元区 $h=1$ 时是 1.4 个季度，$h=0.3$ 时 2.6 个季度，$h=0.1$ 时 4.5 个季度", 1, hl[1.0], 0.3, hl[0.3], 0.1,
         hl[0.1])
    phiK = F["kg_fn25"][1]
    said("King 脚注里的 $\\phi=0.05$，按欧元区的 $\\eta$ 相当于 $h$ 约为 0.2", phiK, phiK / slope(e_eu, 1.0))
    # the table
    said("（一期为一个季度，$\\beta=0.99$）", b)
    said("& 每月调价 & $\\eta$ & $\\theta$，$h=1$ & $\\theta$，$h=0.3$ & $\\theta$，$h=0.1$ \\\\", *HS)
    for label, key in (("欧元区", "euro"), ("美国", "us"), ("美国，不算促销（低）", "ns_low"), ("美国，不算促销（高）", "ns_high")):
        f = fr[key]
        e = eta_of(f)
        row = paragraph(f"{label} & ")
        said(row, 100 * f, e, *(theta(e, h) for h in HS))
        assert np.isclose(theta(e, 1.0), e)
    assert fr["ns_low"] < fr["ns_high"]
    said("调价频率：欧元区与美国据 Dhyne 等人 50 种商品的样本", T2[0])
    formula("$\\eta=(1-f)^{3}$，$\\theta$ 是 $\\beta z^{2}-(1+\\beta+\\phi)z+1=0$ 较小的根")
    # the paths
    said("用欧元区的 $\\eta$，看名义收入在第 1 季永久高出 1\\% 以后的路径", 1, SHOCK)
    i1, i3 = irf(1.0), irf(0.1)
    said("$h=1$ 时，产出当季高 0.61\\%，价格只涨 0.39\\%，一年以后（第 5 季）产出只高 0.09\\%", 1, i1["y"][1], i1["P"][1],
         5, i1["y"][5])
    said("$h=0.1$ 时，产出当季高 0.86\\%，一年以后还高 0.46\\%", 0.1, i3["y"][1], i3["y"][5])
    said("价格水平最后都涨足 1\\%", SHOCK)
    # the figure's caption
    said("名义收入在第 1 季永久高出 1\\% 以后的路径（对原来路径的百分比偏离，按季度）", 1, SHOCK)
    said("$\\eta=0.612$，对应欧元区每月 15.1\\% 的调价频率，$\\beta=0.99$，边际成本对缺口的弹性 $h$ 取 1、0.3 与 0.1",
         e_eu, T2[1], b, *HS)
    said("按 King（2000）的模型", year_of("king2000_54", r"Summer (\d{4})"))
    # the pitfall: like with like, the half-life of the prices (the share not yet changed, η^k, falls to one half)
    # and the half-life of the gap; they are equal when h = 1 (θ = η) and only then
    price_half = half_life(e_eu)
    assert np.isclose(price_half, hl[1.0]) and hl[0.3] > price_half and hl[0.1] > price_half
    said("在 King 的模型里，这只在 $h=1$ 时成立", 1)
    said("欧元区的价格过 1.4 个季度就有一半调过，$h=1$ 时缺口也是 1.4 个季度减半，两者一样快", price_half, 1, hl[1.0])
    said("$h=0.1$ 时，缺口却要 4.5 个季度才减半", 0.1, hl[0.1])


def test(F, Y, Q):
    bmr = year_of("bmr1988_54", r"Brookings Papers on Economic Activity (\d{4}):1")
    has("b88_weakness", "do not appear to have novel empirical implications")
    said("Ball、曼昆与 Romer 1988 年承认", bmr)
    has("b88_summers", "menucosts and overlappingcontracts", "the patternof cyclical fluctuations")
    has("ns_once", "once a year")
    B = F["ns_bk"]
    has("ns_bk", "dramatically altered this conventional wisdom", "nonshelter consumer prices")
    said("Bils 与 Klenow（2004）大大改变了这个看法：1995—1997 年，美国不含住房的消费价格每月调价频率的中位数是 21\\%，"
         "意味着中位久期 4.3 个月", *B)
    assert Y["crf_bk2004"] == B[0]
    said("登在《政治经济学杂志》第 112 卷", F["crf_bk2004"][2])
    has("ns_bls", "Bureau of Labor Statistics (BLS) microdata", "five basic features")
    has("ns_fact1", "roughly half of what it is including sales", "identical items")
    said("同样的商品每月 9\\%—12\\%，对 19\\%—20\\%", *F["ns_fact1"])
    has("ns_fact2", "One-third of nonsale price changes are price decreases")
    has("ns_fact5", "no evidence of upwardsloping hazard functions")
    has("ns_fact3", "frequency of price increases covaries strongly with inflation")
    has("ns_fact4", "highly seasonal", "highest in the first quarter")
    say("第三，涨价的频率随通胀强烈变动，降价的频率与涨降的幅度则不随通胀变")
    say("第四，调价的频率有很强的季节性，第一季度最高，此后下降")
    # the 8-11 months come from the 9-12 % of fact 1 (their conclusion, p. 1461): the median duration -1/ln(1 - f)
    has("ns_811", "uncensored median duration of regular prices")
    said("按不算促销的频率，他们估计常规价格的中位久期是 8—11 个月", *F["ns_811"])
    N1 = F["ns_fact1"]
    assert [round(-1 / np.log(1 - N1[1] / 100)), round(-1 / np.log(1 - N1[0] / 100))] == F["ns_811"]
    say("第五，单个商品的调价\\textbf{风险函数}（hazard function）没有向上倾斜的证据")
    has("ns_menu", "first, second, and third facts are consistent", "fourth and fifth facts are not")
    has("w524_ipn", "Inflation Persistence Network")
    has("op_ipn", "Inflation Persistence Network")
    d524 = year_of("ecbwp524_54", r"September (\d{4})")
    W = F["w524_abs1"]
    said("Dhyne 等人 2005 年比较各国消费价格的微观数据：欧元区每月调价的平均频率是 15\\%，美国约 25\\%", d524, *W)
    T2 = F["w524_t2_freq"]
    said("按他们 50 种商品的样本，欧元区是 15.1\\%，美国是 24.8\\%", T2[0], T2[1], T2[3])
    inv = 100 / T2[1]
    assert round(inv, 1) == F["w524_t2_inv"][0]
    said("把欧元区的总频率取倒数，价格平均保持 6.6 个月", inv)
    # the example's 2.58 quarters: a monthly spell of L months counts ceil(L/3) quarters, and ceil(L/3) is geometric
    # with the quarterly probability 1 - η, mean 1/(1 - η) > (1/f)/3
    f, e = frequencies()["euro"], eta_euro()
    L = np.arange(1, 4000)
    assert np.isclose((f * (1 - f) ** (L - 1) * np.ceil(L / 3)).sum(), 1 / (1 - e)) and 1 / (1 - e) > inv / 3
    said("\\exref{ex:nk-calvo}按季算出的 2.58 个季度约合 7.7 个月", 1 / (1 - e), 3 / (1 - e))
    has("w524_t2_freq", "Based on frequencies at the euro area product category level")
    said("可先按各类商品算久期再平均，欧元区是 13.0 个月，美国是 6.7 个月；中位久期是 10.6 个月与 4.6 个月", T2[5], T2[6],
         *F["w524_t2_med"])
    t3 = table3()
    assert t3["euro"].idxmax() == t3["us"].idxmax() == "energy"
    assert t3["euro"].idxmin() == t3["us"].idxmin() == "services"
    said("按商品类别，能源价格调得最勤，欧元区每月 78.0\\%，美国 74.1\\%；服务调得最少，欧元区 5.6\\%，美国 15.0\\%",
         t3.loc["energy", "euro"], t3.loc["energy", "us"], t3.loc["services", "euro"], t3.loc["services", "us"])
    has("w524_t3_text", "relative importance of supply shifts")
    said("按每月 5.6\\% 的频率，服务价格平均约 17.9 个月才变一次；按 78.0\\%，能源价格约 1.3 个月就变",
         t3.loc["services", "euro"], 100 / t3.loc["services", "euro"], t3.loc["energy", "euro"],
         100 / t3.loc["energy", "euro"])
    other = t3.drop(index="energy")
    assert (other["us"] > other["euro"]).all() and t3.loc["energy", "us"] < t3.loc["energy", "euro"]
    say("除能源以外，每一类都是美国调得更勤（本书的概括）")
    has("w524_t3_note", "50 products sample")
    has("w524_mass", "mass points every 12 months")
    said("大多数欧元区国家的调价风险函数每隔 12 个月有一个高峰", F["w524_mass"][0])
    has("w524_state", "statedependent behavior", "affect the frequency of price changes")
    has("w524_down", "price decreases are not uncommon")
    # the figure's caption
    said("各类商品每月调价的频率（\\%），据 Dhyne 等人 50 种商品的样本", F["w524_t3_note"][1])
    S = F["w535_scale"]
    said("（1 为不重要，4 为很重要）", S[0], S[3])
    assert len(table9()) == 10
    # the case
    W5, A5 = F["w535_years"], F["w535_abs"]
    assert W5[2] == A5[0] == 9
    said("\\begin{case}{欧元区 · 2003—2004 · 企业为什么不调价}", W5[0], W5[1])
    said("欧元区九个国家的中央银行 2003 年与 2004 年调查了企业的定价，Fabiani 等人汇总了 11,000 多家企业的回答", W5[0], W5[1],
         A5[1])
    has("w535_abs", "more than 11,000 firms")
    has("w535_median", "one to three times per year", "the median firm changes its price once a year")
    has("w535_us14", "Blinder et al. (1998)", "1.4 price changes per year")
    said("这比 Blinder 等人（1998）报告的美国低，那里是每年改 1.4 次", *F["w535_us14"])
    has("w535_third", "one-third of firms follow mainly time-dependent", "twothirds allow for elements of "
                                                                         "state-dependence")
    has("w535_scale", "unimportant (1)", "very important (4)")
    said("企业按 1 到 4 给十种理论打分，1 是不重要，4 是很重要", S[0], S[3], S[0], S[3])
    I, X = F["w535_implicit"], F["w535_explicit"]
    t9 = table9()
    assert t9.idxmax() == "implicit" and t9["implicit"] == I[0] and t9["explicit"] == X[0]
    assert (I[1], X[1]) == (5, 4)
    has("w535_implicit", "highest average score", "ranks first")
    has("w535_explicit", "second most important explanation")
    said("隐含合同的平均分最高，是 2.7，在五个国家的调查里排第一；明确的合同 2.6 分，排第二，在四个国家排第一", I[0], X[0])
    has("w535_driven", "customer relationships", "coordination failure")
    has("w535_minor", "physical menu costs and costly information", "of minor importance")
    assert t9["menu"] == t9["info"] == t9.min()
    said("在实践中却看来不大重要，各只有 1.6 分", t9["menu"])
    assert t9["cost"] == t9["explicit"] and list(t9.index[:3]) == ["implicit", "explicit", "cost"]
    said("按成本定价的平均分也是 2.6", t9["cost"])
    has("w535_narrow", "menu cost in a narrow sense", "physical cost of changing prices")
    has("w535_bm", "time and attention required of managers", "gather the relevant information")
    has("w535_minor", "physical menu costs and costly information", "Ball and Mankiw, 1994")
    # Fabiani et al. quote Ball and Mankiw (1994), whose text the book has not read
    said("他们引 Ball 与曼昆 1994 年的话说", F["w535_minor"][0])
    assert t9["info"] == t9.min()                                    # 这更接近调查里的信息成本，得分同样很低
    op = year_of("ecbocp46_54", r"June (\d{4})")
    said("Altissimo、Ehrmann 与 Smets 2006 年总结这个网络的发现", op)
    has("op_main", "moderate", "more sticky than in the US")
    has("op_45q", "four to five quarters")
    has("op_us", "twice as often", "every two quarters")
    said("平均约 40\\% 的调价是降价，服务业只有 20\\%；涨价平均约 8\\%，降价稍大，约 10\\%", *F["op_40"], *F["op_8"])
    assert F["op_8"][1] > F["op_8"][0]


def debate(F, Y, Q):
    has("kg_notpersist", "do not themselves make business cycles persistent")
    # 名义收入若只高一季: output rises on impact, then the price level stays above its old path and output below
    # capacity, for each h of the chapter (King's purely temporary variation, his p. 67)
    for h in HS:
        tr, th = irf_temporary(h), theta(eta_euro(), h)
        assert np.isclose(tr["m"][1], SHOCK) and np.allclose(tr["m"][2:], 0)
        assert np.isclose(tr["y"][1], 1 - (1 - th) * (1 - beta() * th))
        assert (tr["P"][1:] > 0).all() and (tr["y"][2:] < 0).all() and (tr["y"][2:] > -0.1).all()
        assert np.allclose(tr["y"][3:].to_numpy() / tr["y"][2:-1].to_numpy(), th)
    say("名义收入若只高一季，产出当季上升，此后价格水平高过原来的路径，产出反而略低于产能")
    has("kg_ckm", "permanent movements in the money stock", "restrictions on η and h")
    said("Chari、Kehoe 与 McGrattan（2000）怀疑", F["kg_ckm"][0])
    has("epl_ckm", "persistent but too small", "staggered nominal contracting")
    hstar_phi = (1 - 0.5 ** (1 / HALF_YEAR)) * (1 - beta() * 0.5 ** (1 / HALF_YEAR)) / 0.5 ** (1 / HALF_YEAR)
    hstar = hstar_phi / slope(eta_euro(), 1.0)
    assert np.isclose(half_life(theta(eta_euro(), hstar)), HALF_YEAR)
    assert half_life(theta(eta_euro(), 0.9 * hstar)) > HALF_YEAR > half_life(theta(eta_euro(), 1.1 * hstar))
    said("要让欧元区的缺口过一年才减半，$h$ 要小于 0.13", hstar)
    said("泰勒说，3 个与 4 个季度的合同就能生成观察到的失业持续性", *F["t80_similar"])
    has("kg_fn20b", "time-dependent and state-dependent pricing")
    said("Dotsey、King 与 Wolman（1999）研究了克服这两点的按时间与按状态定价", F["kg_fn20b"][0])
    wol = year_of("wolman1999_54", r"Fall (\d{4})")
    has("wol_alpha", "common price-adjustment probability (α)")
    has("wol_counter", "arbitrarily many periods in the past", "clearly a counterfactual implication")
    said("Wolman 1999 年说", wol)
    W = F["wol_002"]
    has("wol_002", "more than ten years in the past")
    said("调价的概率若是 0.2，价格定在十年以前的企业不到 0.02\\%", *W)
    share = 100 * (1 - W[0]) ** WOLMAN_QUARTERS
    assert share < W[1]
    said("一期一季，0.8 的 40 次方约是 0.013\\%", 1 - W[0], WOLMAN_QUARTERS, share)
    has("wol_small", "difficult to believe", "same average duration")
    say("他先替卡尔沃的设定说话。为了简便，付出无穷分布的代价也许值得，何况这一部分小得很")
    has("wol_price", "paying the price of an infinite distribution")
    has("wol_kiley", "however, suggests", "qualitatively different dynamics")
    said("Kiley（1998）的研究提示", F["wol_kiley"][0])
    has("ns_calvocs", "very different macroeconomic implications for the same frequency of price change")
    said("卡尔沃（1983）模型与 Caplin 和 Spulber（1987）的模型", *F["ns_calvocs"])
    has("ns_selection", "much greater aggregate price flexibility")
    said("欧元区每 12 个月有一个调价高峰", F["w524_mass"][0])
    has("ns_menu", "first, second, and third facts are consistent with a benchmark menu-cost model")
    say("可美国涨价的频率随通胀而变，又是看状态调价的迹象")
    say("Nakamura 与 Steinsson 也说，他们的前三个事实与一个基准的菜单成本模型一致")
    has("ak_reis", "Gregory Mankiw and Ricardo Reis (2001)", "respond slowly to new information")
    said("曼昆与 Reis（2001）认为", F["ak_reis"][0])
    has("ak_reis2", "managerial costs", "gathering, processing, and sharing information")
    t = tex_text()
    part = t[t.index("\\section{争论}"):t.index("\\begin{deeper}[史料说明]")]
    assert part.count("\\subsubsection{") == 2


def deeper(F, Y, Q):
    has("kg_impact", "θ = .20")
    has("kg_fn26", "panel a of Figure 2", "at the initial date")
    said("King 说他的图 2 按 $\\theta=0.20$ 画", F["kg_fn26"][1], F["kg_impact"][0])
    has("kg_fn25", "This value of θ obtains")
    said("他的脚注说这个值来自 $\\beta=0.99$ 与 $\\phi=0.05$，又说价格水平当期上升 0.2 个百分点", *F["kg_fn25"],
         F["kg_fn26"][0])
    has("kg_impact2", "1 − θ = .8")
    said("他在正文里紧接着说，价格水平按 $1-\\theta=0.8$ 画", 1, F["kg_impact2"][0])
    thK = smaller_root(*F["kg_fn25"])
    assert np.isclose(build(*F["kg_fn25"]).p[1, 1], thK)
    assert abs(thK - F["kg_impact"][0]) > 0.5 and np.isclose(1 - thK, F["kg_fn26"][0], atol=0.005)
    assert np.isclose(thK, F["kg_impact2"][0], atol=0.005)              # the text's two numbers are swapped
    said("按他的式 (16)，$\\beta=0.99$、$\\phi=0.05$ 时较小的根是 0.80，当期价格上升 $1-\\theta=0.20$，与脚注里的 0.2 一致",
         F["kg_eq16"][0], *F["kg_fn25"], thK, 1, 1 - thK, F["kg_fn26"][0])
    assert "smaller root 0.80" in meta()["notes"]
    assert "Stanford" in version("taylor1980_54")
    said("泰勒 1980 年的论文读的是他在斯坦福大学网页上的扫描本", F["kg_taylorj"][0])
    assert "the column for contracts of 4 quarters is not used" in meta()["notes"] and "damaged" in meta()["notes"]
    has("t80_t2_n3", "N = 3")
    said("表里 4 个季度合同的一栏，第 2 季的数在扫描本里有损", 4, 2)
    assert "'MIP'" in meta()["notes"] and "equation (1)" in meta()["notes"]
    said("又把 $M/P$ 读作 MIP，式 (1) 按页面图像读出", F["b88_eq1"][0])
    notes = meta()["notes"]
    for who in ("Calvo (1983)", "Mankiw (1985)", "Akerlof and Yellen (1985)", "Bils and Klenow (2004)",
                "Chari, Kehoe and McGrattan (2000)", "Phelps and Taylor (1977)"):
        assert who in notes[notes.index("Not obtained"):], who
    said("卡尔沃（1983）、曼昆（1985）、阿克洛夫与耶伦（1985）、Bils 与 Klenow（2004）的正文本书没有取得", Y["crf_calvo1983"],
         Y["crf_mankiw1985"], Y["crf_ay1985"], Y["crf_bk2004"])
    said("科学院 2006 年的科学背景", year_of("adv2006_54", r"Nobel (\d{4})"))
    has("kg_fn20b", "Dotsey, King, and Wolman (1999)")
    said("菲尔普斯与泰勒（1977）、Chari、Kehoe 与 McGrattan（2000）、Kiley（1998）、Dotsey、King 与 Wolman（1999）、"
         "Blinder 等人（1998）、Ball 与曼昆（1994）也只按引用它们的作者转述", F["a06_pt"][0], F["kg_ckm"][0],
         F["wol_kiley"][0], F["kg_fn20b"][0], F["w535_us14"][0], F["w535_minor"][0])
    has("w535_t9_menu", "Menu costs")
    nums = {k: int(re.search(r"No\. (\d+)", version(k)).group(1)) for k in ("ecbwp535_54", "ecbocp46_54", "ecbwp524_54")}
    has("w535_rights", "All rights reserved", "explicit written authorisation")
    has("op_rights", "explicit written authorisation")
    has("w524_licence", "educational and noncommercial purposes")
    said("欧洲中央银行的工作论文第 535 号与不定期论文第 46 号保留全部权利", nums["ecbwp535_54"], nums["ecbocp46_54"])
    said("第 524 号允许为教学与非商业目的复制", nums["ecbwp524_54"])


def legacy(F, Y, Q):
    has("adv_title", "11 October 2004")
    said("科学院在 2004 年的科学背景里说", F["adv_title"][1])
    has("adv_nk", "core very similar to Kydland and Prescott's model", "costs of changing prices",
        "monopolistic competition")
    has("adv_nk2", "forward-looking and based on rational expectations")
    has("adv_nk3", "Phillips-curve", "large effects on output")
    a11 = year_of("adv2011_54", r"Nobel (\d{4})")
    said("科学院在 2011 年的科学背景里", a11)
    has("a11_nk", "builds directly on Kydland and Prescott", "sticky prices and wages")
    has("adv_nktools", "borrowed their analytical tools")
    has("reb_nomoney", "abstracts from monetary policy")
    said("1982 年的模型抽象掉了货币政策", F["reb_nomoney"][0])
    has("a11_forward", "forward-looking price setting", "future demand conditions and the prices of other firms")
    has("a11_backward", "backward-looking component", "indexation of contracts")
    has("a11_calvo", "aπ = 0", "zero-inflation steady state")
    has("op_regimes", "several monetary policy regimes", "different values of average inflation")
    has("op_anchor", "anchoring of inflation expectations")
    has("loc_yellen_nyt", "first woman to have held all three top economic jobs", "chair of the Federal Reserve",
        "Council of Economic Advisers")
    has("loc_yellen_2021", "takes oath to lead Treasury Dept.")
    has("loc_yellen_sworn", "sworn in as the secretary of the Treasury Department")
    said("2021 年 1 月就任财政部长", F["loc_yellen_2021"][1], month("loc_yellen_2021", "Jan."))


def takeaways(F, Y, Q):
    W, N = F["w524_abs1"], F["ns_fact1"]
    said("欧元区每月约 15\\% 的价格调整，美国约 25\\%；美国不算促销的价格每月只有 9\\%—12\\%", W[0], W[1], N[0], N[1])


def selfcheck(F, Y, Q):
    said("每月调价的频率是 20\\%", 100 * SELF_F)
    formula("$h=1$ 时 $\\theta$ 是多少")
    said("$\\varepsilon$ 从 0.05 降到 0.01", F["ak_eps2"][0], SELF_EPS)
    e = eta_of(SELF_F)
    said("\\item $\\eta=(1-0.2)^{3}=0.512$；$h=1$ 时 $\\theta=\\eta=0.512$。", 1, SELF_F, e, 1, theta(e, 1.0))
    r = SELF_EPS / F["ak_eps2"][0]
    assert np.isclose(r ** 2, 1 / 25) and np.isclose(r, 1 / 5)
    said("变成原来的 1/25；产出的变化与 $\\varepsilon$ 成比例，变成原来的 1/5", 1, 1 / r ** 2, 1, 1 / r)
    formula("\\item $1/(1-\\eta)$ 期。")


def ending(F, Y, Q):
    has("ak_right", "they are right", "vary within the interval")
    has("ak_nr", "near-rational", "sufficient to allow monetary policy to be stabilizing", "second-order")
    has("ak_taylor", "half of all firms set a nominal price")
    has("ak_calvo", "randomly varying intervals")
    assert tex_text().rstrip().endswith("该按什么规则行事？" + NEXT)
    assert f"\\guidequestion{{{NEXT}}}" in (ROOT / "zh" / "ch55_consensus.tex").read_text(encoding="utf-8")


def figures_data() -> None:
    """What the figures and their captions assert of their data."""
    tb = taylor_table()
    assert len(tb) == 11
    for h in HS:
        ir = irf(h)
        assert len(ir) == HORIZON and (ir["y"][1:] > 0).all() and (np.diff(ir["P"]) >= 0).all()
    assert irf(0.1)["y"][1] > irf(0.3)["y"][1] > irf(1.0)["y"][1]
    t3, t9 = table3(), table9()
    assert len(t3) == 6 and len(t9) == 10 and t9.is_monotonic_decreasing
    print(f"ok the data of the figures: {len(tb)} lags of Taylor's table, {len(HS)} paths of {HORIZON} quarters, "
          f"{len(t3)} product types, {len(t9)} theories")


# ---------------------------------------------------------------------------------------------------
# 5. The book
# the life dates other chapters give (checked there against their records): words, chapter
OTHER_LIVES = [("Robert E. Lucas Jr.，1937—2023", "ch48_ratex"),
               ("Thomas J. Sargent，1943 年生", "ch48_ratex"),
               ("Robert J. Barro，1944 年生", "ch49_credibility"),
               ("Edmund S. Phelps，1933—2026", "ch44_naturalrate"),
               ("Milton Friedman，1912—2006", "ch44_naturalrate"),
               ("Edward C. Prescott，1940—2022", "ch49_credibility"),
               ("Finn E. Kydland，1943 年生", "ch49_credibility")]
# what other chapters tell: (words of this chapter, chapter where it is told, words there)
EVENTS = [("题为《凯恩斯主义宏观经济学之后》的文章", "ch48_ratex", "他说的论文题为《凯恩斯主义宏观经济学之后》"),
          ("文章的作者是卢卡斯（Robert E. Lucas Jr.，1937—2023）与萨金特（Thomas J. Sargent，1943 年生）", "ch48_ratex",
           "作者是芝加哥大学的卢卡斯（Robert E. Lucas Jr.，1937—2023）与明尼苏达大学的萨金特（Thomas J. Sargent，1943 年生）"),
          ("\\chref{ch:rbc}的结尾说，货币要在实际经济周期的模型里起作用，价格就不能随时调整", "ch53_rbc",
           "货币要在这样的模型里起作用，价格就不能随时调整。"),
          ("\\chref{ch:ratex}讲过他们对卢卡斯检验的回应", "ch48_ratex",
           "Ball、Mankiw 与 Romer 1988 年认为，凯恩斯主义与新古典的理论都解释得了卢卡斯的结果"),
          ("他的两期合同在\\chref{ch:ratex}", "ch48_ratex", "Fischer 1977 年设每份劳动合同签两期"),
          ("\\chref{ch:naturalrate}的式~\\eqref{eq:naturalrate-curve}里是本期的预期通胀与失业对自然率的偏离", "ch44_naturalrate",
           "\\pi_t=\\pi^{e}_t-\\alpha\\,(u_t-u^{n}) .\\label{eq:naturalrate-curve}"),
          ("\\chref{ch:rbc}的争论里，劳动供给的弹性也是关键", "ch53_rbc", "总量的劳动供给弹性都必须是 3"),
          ("这回到了\\chref{ch:ratex}的卢卡斯批判", "ch48_ratex", "\\label{ch:ratex}"),
          ("\\chref{ch:tokugawa}里越后屋为了少改价签编了换算表，那是菜单成本的一个例子", "ch17_tokugawa",
           "越后屋的 60 匁换算表，是为了避免频繁改价"),
          ("利率规则怎样给预期下锚，是\\chref{ch:consensus}的问题", "ch55_consensus", "利率规则"),
          ("基德兰德（Finn E. Kydland，1943 年生）和普雷斯科特的模型", "ch49_credibility",
           "基德兰德（Finn E. Kydland，1943 年生）与普雷斯科特（Edward C. Prescott，1940—2022）"),
          (NEXT, "ch55_consensus", f"\\guidequestion{{{NEXT}}}")]
# the chapters this one names, and where their labels are
LATER = {"ch:rbc": "ch53_rbc", "ch:ratex": "ch48_ratex", "ch:naturalrate": "ch44_naturalrate",
         "ch:consensus": "ch55_consensus", "ch:tokugawa": "ch17_tokugawa", "ch:phillips": "ch38_phillips"}
# the chapters that point here
POINTERS = ("ch17_tokugawa", "ch38_phillips", "ch44_naturalrate", "ch48_ratex", "ch53_rbc", "ch55_consensus")


def book(F, Q):
    """Life dates and what other chapters tell."""
    t = tex_text()
    for words, ch in OTHER_LIVES:
        assert words in t and words in chapter(ch), (words, ch)
        COVERED.append(words)
    for here, ch, there_ in EVENTS:
        assert here in t, here
        assert there_ in chapter(ch) or there_ in (ROOT / "zh" / f"{ch}.tex").read_text(encoding="utf-8"), (ch, there_)
    named = set(re.findall(r"\\chref\{(ch:[^}]+)\}", t)) | set(re.findall(r"\\nameref\{(ch:[^}]+)\}", t))
    assert named == set(LATER), sorted(named ^ set(LATER))
    for label, ch in LATER.items():
        assert f"\\label{{{label}}}" in (ROOT / "zh" / f"{ch}.tex").read_text(encoding="utf-8"), (label, ch)
    for ch in POINTERS:
        assert re.search(r"\\(?:chref|ref|nameref)\{ch:newkeynesian\}", chapter(ch)), ch
    assert "\\label{eq:naturalrate-curve}" in chapter("ch44_naturalrate")
    # the people of this chapter: each named once with the dates of the records, then by the Chinese name
    for name, words in (("阿克洛夫", "阿克洛夫（George A. Akerlof，1940 年生）"), ("耶伦", "耶伦（Janet L. Yellen，1946 年生）"),
                        ("泰勒", "泰勒（John B. Taylor，1946 年生）"), ("卡尔沃", "卡尔沃（Guillermo A. Calvo，1941 年生）"),
                        ("曼昆", "曼昆（N. Gregory Mankiw，1958 年生）"), ("菲尔普斯", "菲尔普斯（Edmund S. Phelps，1933—2026）"),
                        ("弗里德曼", "弗里德曼（Milton Friedman，1912—2006）"), ("巴罗", "巴罗（Robert J. Barro，1944 年生）"),
                        ("卢卡斯", "卢卡斯（Robert E. Lucas Jr.，1937—2023）"), ("萨金特", "萨金特（Thomas J. Sargent，1943 年生）"),
                        ("普雷斯科特", "普雷斯科特（Edward C. Prescott，1940—2022）"),
                        ("基德兰德", "基德兰德（Finn E. Kydland，1943 年生）")):
        body = t[t.index("\\end{chapterguide}"):]
        assert body.count(words) == 1 and body.index(name) == body.index(words), name
    print(f"ok {len(OTHER_LIVES)} persons of other chapters, {len(EVENTS)} statements of other chapters, "
          f"{len(LATER)} other chapters named")


# the bibliography item of each document of the snapshot
ITEM_OF = {"akerlof2001_54": "akerlof2001", "bmr1988_54": "bmr1988", "taylor1979_54": "taylor1979",
           "taylor1980_54": "taylor1980", "cr_taylor1980_54": "taylor1980", "king2000_54": "king2000",
           "wolman1999_54": "wolman1999", "adv2006_54": "nobel2006adv", "adv2011_54": "nobel2011adv",
           "ecbwp524_54": "dhyne2005", "ecbwp535_54": "fabiani2005", "ecbocp46_54": "altissimo2006",
           "ns2008_54": "ns2008", "cr_calvo1983_54": "calvo1983", "cr_mankiw1985_54": "mankiw1985",
           "cr_ay1985_54": "ay1985", "cr_bk2004_54": "bk2004", "loc_akerlof54": "loc54", "loc_yellen54": "loc54",
           "loc_taylor54": "loc54", "loc_calvo54": "loc54", "loc_mankiw54": "loc54"}
OWN = {"akerlof2001", "taylor1979", "taylor1980", "king2000", "wolman1999", "nobel2006adv", "nobel2011adv",
       "dhyne2005", "fabiani2005", "altissimo2006", "ns2008", "calvo1983", "mankiw1985", "ay1985", "bk2004", "loc54"}
# the works of other chapters' blocks this chapter cites
OTHERS = {"boston1978", "loc48", "loc49", "gnd49", "bmr1988", "gnd44", "loc44", "statsmodels", "linearsolve",
          "prescott2004", "nobel2004adv", "rebelo2005"}


def runs(ps) -> str:
    """'2、7、8、25、26' from page numbers: ranges joined by '—', two neighbours by '、'."""
    keys = sorted(set(ps))
    out, rs = [], []
    for p in keys:
        if rs and p == rs[-1][1] + 1:
            rs[-1][1] = p
        else:
            rs.append([p, p])
    for a, b in rs:
        out.append(f"{a}" if a == b else f"{a}{'、' if b == a + 1 else '—'}{b}")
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


def block() -> tuple[str, dict[str, str], dict[str, str]]:
    """The bibliography block of Chapter 54, its items and all items of the bibliography."""
    bib = (ROOT / "references_zh.tex").read_text(encoding="utf-8")
    start = bib.index("% ---- 第 54 章")
    following = re.search(r"^% ---- 第 \d+ 章", bib[start + 1:], re.MULTILINE)
    end = start + 1 + following.start() if following else bib.index("\\end{thebibliography}")
    text = bib[start:end]
    assert bib.index("% ---- 第 53 章") < start
    items = {m_.group(1): m_.group(2) for m_ in re.finditer(r"\\bibitem\{([^}]+)\}(.*)", text)}
    allitems = {m_.group(1): m_.group(2) for m_ in re.finditer(r"\\bibitem\{([^}]+)\}(.*)", bib)}
    return text, items, allitems


def unescape(s: str) -> str:
    return re.sub(r"\\([$%&_#~])", r"\1", re.sub(r"\\url\{([^}]*)\}", r"\1", s)).replace("--", "-")


def witnesses(F, Q):
    """The licences and the bibliography block of the chapter."""
    m = meta()
    lic = m["license"]
    for rid in ("nbc_quote", "w524_licence", "w535_rights", "op_rights"):
        assert re.search(r"\(rows? [^)]*\b" + rid + r"\b", lic), rid
    for words in ("no figure, chart or table of any source is reproduced as an image", "nothing is reprinted",
                  "bibliographic metadata", "no row quotes them"):
        assert words in lic, words
    assert "@" not in str(m)
    has("nbc_quote", "scientific background")
    text, items, allitems = block()
    assert FETCH.replace("_", "\\_") in text or FETCH in text
    for n in ("newkeynesian\\_facts", "rbc\\_facts", "credibility\\_facts"):
        assert n in text, n
    assert f"共 {len(items)} 条" in text
    assert set(items) == OWN, sorted(set(items) ^ OWN)
    # every document is named by its URL and SHA-256
    for key, s in m["sources"].items():
        body = allitems[ITEM_OF[key]]
        assert unescape(s["url"]) in unescape(body), key
        assert s["sha256"] in body, key
    assert {ITEM_OF[k] for k in m["sources"]} == OWN | {"bmr1988"}
    # the pages of each work, as the snapshot's rows have them
    for src, off in OFFSETS.items():
        sign = "+" if off > 0 else "−"
        want = f"第 {printed(src)} 页（PDF 第 {pdf(src)} 页；印刷页码 = PDF 页码 {sign} {abs(off)}）"
        assert want in items[ITEM_OF[src]], (src, want)
    assert f"第 54 章另用第 {printed('bmr1988_54')} 页（PDF 第 {printed('bmr1988_54')} 页）" in allitems["bmr1988"]
    assert f"第 {printed('taylor1980_54')} 页（印刷页码 = PDF 页码）" in items["taylor1980"]
    for src in BY_PDF_PAGE:
        assert f"PDF 第 {pdf(src)} 页" in items[ITEM_OF[src]], (src, pdf(src))
    # the titles of the works as the documents print them, and the published data of the articles
    for key, words in (("akerlof2001_54", "Behavioral Macroeconomics and Macroeconomic Behavior"),
                       ("taylor1979_54", "Staggered Wage Setting in a Macro Model"),
                       ("taylor1980_54", "Aggregate Dynamics and Staggered Contracts"),
                       ("king2000_54", "The New IS-LM Model: Language, Logic, and Limits"),
                       ("wolman1999_54", "Sticky Prices, Marginal Cost, and the Behavior of Inflation"),
                       ("adv2006_54", "Edmund Phelps's Contributions to Macroeconomics"),
                       ("adv2011_54", "Empirical Macroeconomics"),
                       ("ecbwp524_54", "Price Setting in the Euro Area: Some Stylized Facts from Individual Consumer "
                                       "Price Data"),
                       ("ecbwp535_54", "The Pricing Behaviour of Firms in the Euro Area: New Survey Evidence"),
                       ("ecbocp46_54", "Inflation Persistence and Price-Setting Behaviour in the Euro Area: A Summary "
                                       "of the IPN Evidence"),
                       ("ns2008_54", "Five Facts about Prices: A Reevaluation of Menu Cost Models")):
        assert words in version(key), key
        assert words.lower() in unescape(items[ITEM_OF[key]]).lower(), key
    has("ak_title", "BEHAVIORAL MACROECONOMICS AND MACROECONOMIC BEHAVIOR", "December 8, 2001")
    for rid, key in (("crf_taylor1980", "taylor1980"), ("crf_calvo1983", "calvo1983"), ("crf_ay1985", "ay1985"),
                     ("crf_bk2004", "bk2004")):
        v = F[rid]
        assert f"{v[-1]:.0f}" in items[key] and f"{v[0]:.0f}--{v[1]:.0f}" in items[key], (rid, key)
        title = re.search(r"Crossref (.*) 10\.\d+ \d+$", quotes()[rid]).group(1)
        assert title.lower() in unescape(items[key]).lower(), (rid, title)
    v = F["crf_mankiw1985"]
    assert f"{v[1]:.0f}" in items["mankiw1985"] and f"{v[0]:.0f}" in items["mankiw1985"]
    assert "Small Menu Costs and Large Business Cycles" in items["mankiw1985"]
    for key in ("loc_akerlof54", "loc_yellen54", "loc_taylor54", "loc_calvo54", "loc_mankiw54"):
        n = re.search(r"(n\d+)\.madsrdf", m["sources"][key]["url"]).group(1)
        assert n in items["loc54"], key
    for rid in ("loc_akerlof", "loc_yellen", "loc_calvo_head", "loc_mankiw"):
        assert Q[rid].split(";")[0].rstrip(",").rstrip(" 0123456789-").rstrip(",") in items["loc54"], rid
    # the libraries
    lm = metadata("linearsolve")
    assert lm["Version"] == "3.6.3" and "第 54 章" in allitems["linearsolve"]
    assert dist_version("statsmodels") in allitems["statsmodels"] and "arma2ma" in allitems["statsmodels"]
    cited = {k.strip() for c in re.findall(r"\\cite\{([^}]+)\}", tex_text()) for k in c.split(",")}
    assert cited <= set(allitems), sorted(cited - set(allitems))
    own = set(items)
    others = cited - own
    assert others == OTHERS, sorted(others ^ OTHERS)
    assert own <= cited, sorted(own - cited)
    assert "Kydland, Finn E." in allitems["gnd49"] and "Prescott, Edward C." in allitems["loc49"]
    assert "Barro, Robert J." in allitems["loc49"] and "Phelps, Edmund S." in allitems["gnd44"]
    assert "Friedman, Milton, 1912--2006" in allitems["loc44"]
    assert "Lucas, Robert E., Jr." in allitems["loc48"] and "Sargent, Thomas J." in allitems["loc48"]
    print(f"ok {len(cited)} works cited, {len(items)} in the bibliography block of Chapter 54")


MARKERS = {"本书的解读": 21, "本书的计算": 12, "本书的推导": 6, "本书的概括": 9, "本书的设定": 3, "本书的对照": 3,
           "本书的核对": 1}


def counts() -> None:
    """The editor's limits: “不能” at most about ten; the forbidden words; the two debates left open; the boxes."""
    t = tex_text()
    main_ = re.sub(r"\\begin\{deeper\}\[史料说明\].*?\\end\{deeper\}", "", t, flags=re.DOTALL)
    n = t.count("不能")
    print(f"ok “不能” {n} times")
    assert n <= 10, n
    for words in ("没能取得", "没有取得", "没有读到", "没有读", "无法访问"):
        assert words not in main_, words                                      # only in the 史料说明
    narrative = re.sub(r"“[^”]*”", "", t)
    for bad in ("这一节回答", "不是因为", "而是", "详见", "\\textsc", "\\underline", "\\clearpage", "值得注意", "如前所述"):
        assert bad not in narrative, bad
    assert not re.search(r"(?<![意看])见\\(?:chref|secref|figref|tabref|exref|eqref)", t)
    # documents are not the subjects of sentences: the author is named
    for bad in ("报告说", "演讲说", "演说说", "论文说", "书里说", "表说", "网页说", "备忘录说", "新闻稿也说", "记录说",
                "讲话说", "摘要说", "讲稿说", "综述说", "背景说", "文档说", "工作簿说", "脚注说"):
        assert bad not in main_, bad
    # at most one source frame (按……的说法、转述……) in a sentence
    frame = re.compile(r"按[^，。；“”]{0,40}?的(?:说法|转述|解释|估计|叙述|描述|判断|概括|统计|数|记录|计算|整理|表|指数|数据库|定义|分类)")
    for s in re.split(r"(?<=[。？！])|\n", re.sub(r"“[^”]*”", "“”", main_)):
        assert len(frame.findall(s)) <= 1, s
    # the two debates are left open
    part = main_[main_.index("\\section{争论}"):main_.index("\\section{今天还剩什么}")]
    debates = part.split("\\subsubsection{")[1:]
    assert len(debates) == 2
    for d in debates:
        assert d.rstrip().endswith("至今没有定论。"), d[-80:]
    # the inferences are marked
    for words, k in MARKERS.items():
        assert main_.count(words) >= k, (words, main_.count(words))
    # sentences: one semicolon at most
    for s in re.split(r"(?<=[。？！])|\n", re.sub(r"“[^”]*”", "“”", main_)):
        if s.startswith("\\cmprow{"):                                                   # a row of a compare box: by cell
            assert all(cell.count("；") <= 1 for cell in s.split("}{")), s
            continue
        assert s.count("；") <= 1, s
    # the boxes the editor asks for
    assert t.count("\\begin{compare}") == 3 and t.count("\\begin{case}") == 1 and t.count("\\begin{pitfall}") == 1
    assert t.count("\\begin{deeper}[史料说明]") == 1 and t.count("\\begin{deeper}") == 2
    assert t.count("\\begin{keyeq}") == 1 and t.count("\\begin{equation}") == 0
    assert t.count("\\begin{example}") == 1 and t.count("\\fig{") == 3 and t.count("\\begin{table}") == 1
    assert t.count(GUIDE) == 2
    # the neighbours' topics: a clause or a sentence each
    for label in ("ch:consensus", "ch:tokugawa", "ch:phillips", "ch:naturalrate"):
        assert t.count(f"\\chref{{{label}}}") <= 2, label
    # what Chapter 55 owns is not retold: the Taylor rule, the three-equation model, inflation targeting
    for bad in ("泰勒规则", "三方程", "通胀目标", "动态 IS"):
        assert bad not in t, bad


def main() -> None:
    df = _rows()
    F, Y, Q = facts(), years(), quotes()
    check_readings(_own())
    check_text(df)
    for part in (guide, opening, world, staggered, menu, solve, test, debate, deeper, legacy, takeaways, selfcheck,
                 ending):
        part(F, Y, Q)
    models()
    arithmetic()
    figures_data()
    book(F, Q)
    witnesses(F, Q)
    counts()
    coverage()
    anchors(str(TEX), set(df["id"]), script=Path(__file__))


if __name__ == "__main__":
    main()
