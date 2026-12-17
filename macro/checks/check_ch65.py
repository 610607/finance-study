"""Chapter 65 (金融摩擦与宏观审慎): every number and every quotation in zh/ch65_frictions.tex.

    python3 checks/check_ch65.py

Inputs:
  frictions_facts               quotations of the chapter's sources with their page: Bernanke's speech of 15 June 2007,
                                Gertler and Kiyotaki (February 2010), Iacoviello (2005), Trichet's address of 18
                                November 2010, Christiano, Motto and Rostagno (2010), the GHOS press release of 12
                                September 2010, the Basel Committee's guidance on the countercyclical buffer (December
                                2010), Borio (2003), Stein's speech of 7 February 2013, Yellen's of 2 July 2014,
                                Svensson (2016), the BIS Annual Report 2016 (chapter IV), Edge and Meisenzahl (2011),
                                Drehmann and Tsatsaronis (2014), Saurina (2009), Jiménez, Ongena, Peydró and Saurina
                                (2015), the Federal Reserve Board's stress-test release of 24 June 2026, the Library of
                                Congress's record of Trichet. data/fetch/verify_web_quotes.py checks the quotations;
                                data/fetch/frictions65.py fetches the documents and checks each quotation on its page
  frictions_gap                 the BIS's credit-to-GDP ratios, one-sided HP trends and gaps of Spain and the United
                                States, quarterly
  REUSED                        Bernanke's and Yellen's records (Chapters 28 and 54), checked by the scripts of their
                                chapters; the Federal Reserve Board's website policy (latamdebt_facts)
  zh/...                        the statements of other chapters that this chapter repeats (EVENTS, told()); the
                                chapters that point here (POINTERS)

This script

1. reads the numbers of every row of frictions_facts from its quotation by the rules of READINGS and compares them with
   the value column;
2. finds every “…” of the text among the renderings of TRANSLATIONS, and the words of the source each one renders
   (KEYWORDS) in the rows; the quotations stay short;
3. checks each number of the text with said(): the phrase is in the text and each number is the value of a row, a
   number another chapter prints, a result of the book's examples or of its measures on the data; every Arabic number
   of the text must lie in a phrase said() read (coverage()); every chain a = b of plain arithmetic in the text's math
   holds (arithmetic());
4. checks the two examples (the collateral constraint with the fire sale solved by SciPy's minimize_scalar and brentq;
   the reference buffer of the Basel Committee's guidance on the BIS's gaps), the book's check of the BIS's gaps (the
   one-sided HP filter of statsmodels run on the data up to each quarter) and the two-sided gaps, the data of the
   figures (figsrc/fig_ch65.py imports them from here), the life dates, what other chapters tell, the licences and the
   bibliography block;
5. lists the rows no "% 据:" anchor of the text names (common.anchors).

Set CH65_TEX to a scratch copy of the chapter to run the checks on it (mutation tests).
"""
from __future__ import annotations
import os
import re
import unicodedata
import warnings
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import brentq, minimize_scalar
from scipy.sparse import SparseEfficiencyWarning
from statsmodels.tsa.filters.hp_filter import hpfilter

from common import ROOT, anchors, load_snapshot, quoted

TEX = Path(os.environ.get("CH65_TEX", ROOT / "zh" / "ch65_frictions.tex"))    # a scratch copy for mutation tests
GUIDE = "主流模型为什么几乎没看见这场危机？危机之后多了哪些新工具？"
NEXT = "利率降到零以后，央行还能做什么？"                                     # Chapter 66's guide question
FETCH = "data/fetch/frictions65.py"
SNAP = "frictions_facts"
# the rows of other snapshots this chapter relies on, with the script that fetches each snapshot
REUSED = {"depressionus_facts": ("data/fetch/depressionus28.py", ("loc_bernanke",)),
          "newkeynesian_facts": ("data/fetch/newkeynesian54.py", ("loc_yellen",))}
# the data snapshot of this chapter, fetched by the same script
DATA = ("frictions_gap",)


# ---------------------------------------------------------------------------------------------------
# Loaders
@lru_cache(maxsize=None)
def _own() -> pd.DataFrame:
    df, m = load_snapshot(SNAP, dtype=str, keep_default_na=False)
    assert 65 in m["used_in"] and m["fetch"] == FETCH
    assert df["id"].is_unique
    return df


@lru_cache(maxsize=None)
def _rows() -> pd.DataFrame:
    """The rows of frictions_facts and the rows of other snapshots that the chapter relies on."""
    parts = [_own().assign(snapshot=SNAP)]
    for name, (fetch, ids) in REUSED.items():
        df, m = load_snapshot(name, dtype=str, keep_default_na=False)
        assert 65 in m["used_in"] and m["fetch"].startswith(fetch), name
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
# The data: the BIS's credit-to-GDP gaps
COUNTRIES = {"US": "美国", "ES": "西班牙"}


@lru_cache(maxsize=None)
def gapdata() -> pd.DataFrame:
    df, m = load_snapshot("frictions_gap", dtype={"quarter": str})
    assert 65 in m["used_in"] and m["fetch"] == FETCH
    assert set(df.country) == set(COUNTRIES) and list(df.columns) == ["country", "quarter", "ratio", "trend", "gap"]
    assert "the translation is not an official BIS translation" in m["license"]
    return df


def series(c: str, col: str) -> pd.Series:
    """A country's ratio, trend or gap (percentage of GDP, percentage points), indexed by quarter ('2007-Q3')."""
    df = gapdata()
    return df[df.country == c].set_index("quarter")[col].dropna().astype(float)


def q(year: int, quarter: int) -> str:
    return f"{year}-Q{quarter}"


def hp_trend(x: np.ndarray, lamb: float) -> np.ndarray:
    """The trend of statsmodels' hpfilter (its SparseEfficiencyWarning silenced, as in check_ch53.py)."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", SparseEfficiencyWarning)
        return np.asarray(hpfilter(x, lamb=lamb)[1])


@lru_cache(maxsize=None)
def recursive(c: str) -> pd.Series:
    """The book's check: the trend of each quarter recomputed with statsmodels' hpfilter on the ratio up to that quarter
    (one-sided), with the guidance's lambda."""
    lamb = facts()["cc_lambda"][0]
    ratio, trend = series(c, "ratio"), series(c, "trend")
    vals, idx = ratio.to_numpy(), list(ratio.index)
    out = {}
    for qq in trend.index:
        i = idx.index(qq)
        out[qq] = hp_trend(vals[:i + 1], lamb)[-1]
    return pd.Series(out)


@lru_cache(maxsize=None)
def two_sided(c: str) -> pd.Series:
    """The gap with the filter run once on the whole sample (two-sided): the ratio less its trend."""
    ratio = series(c, "ratio")
    vals = ratio.to_numpy()
    return pd.Series(vals - hp_trend(vals, facts()["cc_lambda"][0]), index=ratio.index)


def buffer(g: float) -> float:
    """The reference buffer of the guidance (per cent of risk-weighted assets) at a gap of g percentage points: zero up
    to LOW, the top from HIGH on, linear between."""
    F = facts()
    low, high, top = F["cc_low"][0], F["cc_high"][0], F["cc_high"][1]
    return top * min(max((g - low) / (high - low), 0.0), 1.0)


def gap_measures() -> dict:
    us, es = series("US", "gap"), series("ES", "gap")
    out = {"us": us, "es": es}
    out["us_max_q"], out["es_max_q"] = us.idxmax(), es.idxmax()
    # Spain from 1995: the first quarter above 10, then the first back at 10 or below
    s = es[q(1995, 1):]
    out["es_first10"] = s[s > 10].index[0]
    after = s[out["es_first10"]:]
    out["es_back10"] = after[after <= 10].index[0]
    u = us[q(1995, 1):]
    out["us_first10"] = u[u >= 10].index[0]
    return out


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
    """'1,295,000', '.93', '-0.4', '−0.97' and full-width digits."""
    return float(unicodedata.normalize("NFKC", s).replace(",", "").replace("−", "-"))


HOW = {"num": figure, "card": cardinal}
# id -> [(phrase, how)], in order. A phrase 'context|word' is searched from the end of the previous match and read from
# `word`. The rows that READINGS does not name read nothing.
READINGS: dict[str, list[tuple[str, str]]] = {
    'b7_date': [('June |15', 'num'), (', |2007', 'num')],
    'b7_1983': [('in a |1983', 'num'), ('the |1930', 'num')],
    'b7_collateral': [('the |1930', 'num')],
    'b7_2001': [('the |2001', 'num')],
    'gk_version': [('October |2009', 'num'), ('February |2010', 'num')],
    'gk_nonfin': [('Gertler (|1989', 'num'), ('Moore (|1997', 'num')],
    'gk_bgg': [('BGG, |1999', 'num')],
    'gk_targets': [('of |one hundred', 'card')],
    'gk_crude': [('ratio of |four', 'card')],
    'gk_20_30': [('between |twenty', 'card'), ('and |thirty', 'card')],
    'gk_shock5': [('a |five', 'card'), ('factor of |0.66', 'num')],
    'gk_50': [('The |five', 'card'), ('roughly |fifty', 'card')],
    'gk_ten': [('over |ten', 'card')],
    'ia_km': [('Moore (|1997', 'num')],
    'ia_ltv': [('of |89', 'num'), ('and |55', 'num')],
    'ia_bgg': [('al. (|1999', 'num')],
    'ia_ref_km_b': [('Economy, |1997', 'num')],
    'ia_ref_bgg_b': [('North-Holland, |1999', 'num')],
    'tr_head': [('Frankfurt, |18', 'num'), ('November |2010', 'num')],
    'gh_day': [('its |12', 'num'), ('September |2010', 'num')],
    'gh_ce': [('from |2', 'num'), ('to |4.5', 'num')],
    'gh_buffer': [('of |2.5', 'num'), ('to |7', 'num')],
    'gh_highest': [('current |2', 'num')],
    'gh_tier1': [('from |4', 'num'), ('to |6', 'num')],
    'gh_ccyb': [('of |0', 'num'), ('- |2.5', 'num')],
    'gh_leverage': [('ratio of |3', 'num')],
    'gh_2019': [('between |1', 'num'), ('January |2016', 'num'), ('end |2018', 'num'), ('on |1', 'num'),
                ('January |2019', 'num')],
    'cc_date': [('December |2010', 'num')],
    'cc_lambda': [('to |400,000', 'num')],
    'cc_low': [('is |2', 'num'), ('be |0', 'num')],
    'cc_high': [('by |10', 'num'), ('be |2.5', 'num')],
    'cc_linear': [('between |2', 'num'), ('and |10', 'num'), ('between |0', 'num'), ('and |2.5', 'num')],
    'cc_example': [('of |1.25', 'num'), ('is |6', 'num')],
    'cc_12': [('to |12', 'num')],
    'bo_date': [('February |2003', 'num')],
    'st_day': [('February |07', 'num'), (', |2013', 'num')],
    'ye_date': [('July |02', 'num'), (', |2014', 'num')],
    'ye_canada': [('below |1', 'num'), ('from |2009', 'num'), ('through |2012', 'num')],
    'sv_version': [('June |2015', 'num'), ('September |6', 'num'), (', |2016', 'num')],
    'sv_box': [('in January |2016', 'num')],
    'sv_fr': [('Rungcharoenkitkul (|2016', 'num')],
    'em_date': [('Meisenzahl |2011', 'num')],
    'em_date_b': [('August |21', 'num'), (', |2011', 'num')],
    'em_false': [('section |5', 'num')],
    'dt_date': [('March |2014', 'num')],
    'dt_twosided': [('than |four', 'card')],
    'dt_endpoint': [('al (|2011', 'num'), ('Norden (|2011', 'num')],
    'dt_lambda': [('about |four', 'card'), ('every |20', 'num'), ('-|25', 'num')],
    'sa_journal': [('NÚM. |17', 'num')],
    'sa_lowest': [('in |1999', 'num')],
    'sa_corr': [('rate (|−0.97', 'num'), ('period |1991', 'num')],
    'sa_supervisor': [('July |2000', 'num')],
    'sa_four': [('on |four', 'card')],
    'sa_mortgage': [('to |80', 'num'), ('aside |0.71', 'num')],
    'sa_twice': [('around |0.1', 'num')],
    'sa_15': [('around |15', 'num'), ('before |2008', 'num')],
    'sa_133': [('of |2007', 'num'), ('were |1.33', 'num')],
    'sa_271': [('additional |27.1', 'num')],
    'sa_60': [('than |60', 'num')],
    'sa_jump': [('around |two', 'card'), ('around |0.05', 'num'), ('than |0.5', 'num')],
    'sa_035': [('around |0.15', 'num'), ('loans |two', 'card'), ('around |0.35', 'num'), ('June |2009', 'num')],
    'ji_version': [('August |2015', 'num'), ('June |2012', 'num')],
    'ji_jpe': [('Economy |125', 'num'), ('no. |6', 'num'), ('December |2017', 'num'), ('): |2126', 'num'),
                ('-|2177', 'num')],
    'ji_modified': [('Spain in |2000', 'num'), ('in |2005', 'num'), ('and |2008', 'num')],
    'ji_good': [('modification), |three', 'card')],
    'ji_10pp': [('a |1', 'num'), ('to |10', 'num'), ('growth, |2.5', 'num'), ('growth, |2.7', 'num'),
                ('and a |1', 'num')],
    'df_date': [('June |24', 'num'), (', |2026', 'num')],
    'df_708': [('$|708', 'num'), ('only |1.6', 'num')],
    'df_2027': [('until |2027', 'num')],
    'df_32': [('All |32', 'num')],
    'df_scenario': [('a |39', 'num'), ('a |30', 'num')],
    'df_unemp': [('of |10', 'num')],
    'df_upd': [('July |2', 'num'), (', |2026', 'num')],
    'loc_trichet_b': [('France, |1942', 'num')],
    'ia_amplify': [('Gertler (|1989', 'num'), ('Moore (|1997', 'num')],
    'gh_adjust': [('current |2', 'num'), ('to |4.5', 'num')],
    'sv_endog': [('criticism (|2', 'num'), ('footnote |2', 'num')],
    'sv_optimal': [('criticism (|3', 'num')],
    'sv_offmark': [('Settlements (|2016', 'num')],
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


N_QUOTED = 79
# printed page = PDF page + offset
OFFSETS = {"gk10_65": 0, "iac05_65": 738, "b187_65": -6, "bis16_65": 62, "bor03_65": -4, "cmr10_65": -1,
           "dt14_65": 54, "em11_65": -2, "jops15_65": -3, "sau09_65": 8, "sv16_65": -3}
FRONT = {("b187_65", 1): "cover", ("bor03_65", 1): "cover", ("cmr10_65", 1): "cover", ("em11_65", 1): "cover",
         ("jops15_65", 1): "cover", ("em11_65", 2): "title page and abstract", ("jops15_65", 2): "the preprint's note",
         ("jops15_65", 3): "title page and abstract", ("sv16_65", 1): "title page and abstract"}
FRONT_ZH = {"cover": "封面", "title page and abstract": "书名页与摘要页", "the preprint's note": "预印本说明页"}
WEB = ("bern07_65", "tri10_65", "ghos10_65", "stein13_65", "yel14_65", "dfast26_65")
RECORDS = ("loc_trichet65",)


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
    assert "English cardinals as numbers" in notes and "'−0.97' with its sign" in notes and "'charmap'" in notes
    assert "a row without rules reads none" in notes
    assert set(src) == set(df["file"]), sorted(set(src) ^ set(df["file"]))
    # Gertler and Kiyotaki's fonts put the ligatures on other code points: mapped back there only
    assert {k for k, s in src.items() if "charmap" in s} == {"gk10_65"}
    assert set(src["gk10_65"]["charmap"].values()) == {"fi", "fl", "ff"}
    # printed pages against PDF pages; the web pages and the records
    for r in df.itertuples():
        fmt = src[r.file]["format"]
        if r.file in WEB:
            assert r.juan == "web page" and fmt == "html", (r.id, r.juan)
            continue
        if r.file in RECORDS:
            assert r.juan == "authority record" and fmt == "json", (r.id, r.juan)
            continue
        assert fmt == "pdf", r.id
        g = re.fullmatch(r"p\. (\d+) \(PDF p\. (\d+)\)", r.juan)
        if g:
            assert int(g.group(1)) == int(g.group(2)) + OFFSETS[r.file], (r.id, r.juan)
            continue
        g = re.fullmatch(r"(.+) \(PDF p\. (\d+)\)", r.juan)
        assert g and FRONT[(r.file, int(g.group(2)))] == g.group(1), (r.id, r.juan)
    # the versions
    assert "this version February 2010" in version("gk10_65") and "(printed page = PDF page)" in version("gk10_65")
    assert "June 2005, pp. 739-764" in version("iac05_65")
    assert "18 November 2010" in version("tri10_65") and "No 1192, May 2010" in version("cmr10_65")
    assert "12 September 2010" in version("ghos10_65") and "December 2010" in version("b187_65")
    assert "No 128, February 2003" in version("bor03_65")
    assert "7 February 2013" in version("stein13_65") and "2 July 2014" in version("yel14_65")
    assert "this draft 6 September 2016" in version("sv16_65") and "86th Annual Report (2016)" in version("bis16_65")
    assert "2011-37" in version("em11_65") and "21 August 2011" in version("em11_65")
    assert "March 2014, pp. 55-73" in version("dt14_65") and "no. 17, November 2009" in version("sau09_65")
    assert "updated version August 2015" in version("jops15_65")
    assert "24 June 2026 (updated 2 July 2026)" in version("dfast26_65")
    for key in ("bern07_65", "stein13_65", "yel14_65", "dfast26_65"):
        assert "a work of the United States government" in version(key), key
    print(f"ok {len(df)} rows; {len(READINGS)} read by rules")


# ---------------------------------------------------------------------------------------------------
# 2. The quotations of the text: each “…” is a rendering of words of rows
TRANSLATIONS = {
    "金融加速器": ("b7_accel", "ia_bgg"),
    "摩擦": ("b7_frictions",),
    "信息资本": ("b7_infocap",),
    "面纱": ("gk_veil",),
    "可转移": ("gk_divert",),
    "被常规工具抛弃了": ("tr_abandoned",),
    "钻进所有的缝隙": ("st_cracks",),
    "脱钩": ("st_decoupling",),
    "风险冲击": ("cm_risk",),
    "损失": ("df_708",),
    "贷款": ("df_upd",),
    "足够小": ("ia_small",),
}
# the words of the source each rendering renders, in the quotation
KEYWORDS = {
    "b7_accel": ["\"financial accelerator.\""],
    "ia_bgg": ["\"financial accelerator\""],
    "b7_frictions": ["\"frictions\""],
    "ia_small": ["\"small enough\""],
    "b7_infocap": ["\"informational capital.\""],
    "gk_veil": ["a veil"],
    "gk_divert": ["\"divertable\""],
    "tr_abandoned": ["we felt abandoned by conventional tools"],
    "st_cracks": ["it gets in all of the cracks"],
    "st_decoupling": ["a decoupling approach"],
    "cm_risk": ["the 'risk shock'"],
    "df_708": ["in total losses"],
    "df_upd": ["to remove the word loan"],
}


def tex_text() -> str:
    return "\n".join(l for l in TEX.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("%"))


def text_quotations() -> list[str]:
    """The “…” of the text; the chapter's question is in the guide, and the last words are Chapter 66's question."""
    t = tex_text().rstrip()
    assert t.endswith(NEXT), "the last words are not Chapter 66's question"
    assert t.count(GUIDE) == 1 and "\\guidequestion{" + GUIDE in t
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
    print(f"ok {n} quotations of the text found in the snapshots ({len(used)} distinct)")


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
# 4. The examples
# 4a. The collateral constraint: holdings K0 at price Q0, debt m*Q0*K0; the price falls by surprise to QBAR, and each
# unit sold lowers it by GAMMA. Net worth N = Q*K0 - D; the constraint D <= m*Q*K gives K <= N/((1-m)Q).
EQ_COLLATERAL = "K\\le \\frac{N}{(1-m)\\,Q}."
K0, Q0, QBAR, GAMMA, M0 = 100.0, 1.0, 0.98, 0.001, 0.8


def holdings(Q: float, m: float) -> tuple[float, float, float]:
    """Net worth, the most the borrower may hold and the sales, at price Q."""
    N = Q * K0 - m * Q0 * K0
    K = N / ((1 - m) * Q)
    return N, K, K0 - K


def excess(Q: float, m: float) -> float:
    """The price less the price the sales leave: zero at a solution."""
    return Q - (QBAR - GAMMA * holdings(Q, m)[2])


def lowest(m: float):
    """The minimum of excess() over the prices at which net worth is positive (SciPy's bounded minimize_scalar)."""
    return minimize_scalar(lambda x: excess(x, m), bounds=(m * Q0 + 1e-9, QBAR), method="bounded",
                           options={"xatol": 1e-12})


def solve(m: float) -> float | None:
    """The price with the fire sale: the root of excess() nearest QBAR (brentq), or None if net worth cannot stay
    positive."""
    r = lowest(m)
    if r.fun > 0:
        return None
    return brentq(excess, r.x, QBAR, args=(m,), xtol=1e-14)


@lru_cache(maxsize=None)
def threshold() -> float:
    """The loan-to-value ratio above which no solution keeps net worth positive (brentq on the minimum)."""
    return brentq(lambda m: lowest(m).fun, 0.85, 0.9, xtol=1e-10)


def collateral(m: float) -> dict:
    Q = solve(m)
    N0 = (1 - m) * Q0 * K0
    N, K, S = holdings(Q, m)
    N1, K1, S1 = holdings(QBAR, m)
    return {"Q": Q, "pfall": 100 * (1 - Q / Q0), "N": N, "nfall": 100 * (1 - N / N0), "K": K, "S": S,
            "N0": N0, "N1": N1, "K1": K1, "S1": S1, "nfall1": 100 * (1 - N1 / N0)}


def example_collateral(F):
    t = tex_text()
    assert "\\begin{keyeq}\n" + EQ_COLLATERAL in t
    c = collateral(M0)
    assert abs(c["N0"] - 20) < 1e-12 and M0 * Q0 * K0 == 80
    said("设借款人原有资产 100，价格是 1，负债是 80", K0, Q0, M0 * Q0 * K0)
    said("抵押率$m=0.8$，约束正好用足，净值是 20", M0, c["N0"])
    said("资产价格意外跌到 0.98，净值降到 18，他只能持有 91.8 的资产，要卖掉 8.2", QBAR, c["N1"], c["K1"], c["S1"])
    said("大家合起来每卖出 1 单位资产，价格再跌 0.001", 1, GAMMA)
    say("把这位借款人看作全体借款人的代表", "卖资产的钱全部用来还债，买卖都按最后的价格成交，而且只看这一期（本书的设定）")
    assert abs(excess(c["Q"], M0)) < 1e-12 and c["N"] > 0
    said("是 0.966，比原来跌了 3.4\\%", c["Q"], c["pfall"])
    said("净值降到 16.6，少了 17\\%，一共卖掉 14.1 的资产", c["N"], c["nfall"], c["S"])
    said("例子里，价格只跌了 2\\%，净值却先少了 10\\%", 100 * (1 - QBAR / Q0), c["nfall1"])
    lev = K0 * Q0 / c["N0"]
    assert abs(c["nfall1"] - lev * 100 * (1 - QBAR / Q0)) < 1e-9
    said("资产是净值的 5 倍，损失也放大 5 倍", lev, lev)
    c5 = collateral(0.5)
    said("抵押率在 0.5 时，价格的最终跌幅只有 2.2\\%", 0.5, c5["pfall"])
    th = threshold()
    assert abs(th - (QBAR - GAMMA * K0)) < 1e-5            # at the threshold everything is sold
    assert solve(0.875) is not None and solve(0.885) is None and solve(0.9) is None
    said("抵押率超过 0.88 左右，就找不到净值为正的解", th)
    # at the threshold everything is sold: the price falls by GAMMA * K0 more, to QBAR - GAMMA * K0, which equals m
    assert abs(collateral(th - 1e-7)["S"] - K0) < 1e-2 and abs(collateral(th - 1e-7)["N"]) < 1e-3
    said("门槛处资产全部卖光，价格再跌 0.1，到 0.88，正好等于抵押率，净值为零", GAMMA * K0, QBAR - GAMMA * K0)
    # the stronger the amplification, the higher the ratio
    falls = [collateral(m)["pfall"] for m in np.arange(0.3, 0.876, 0.025)]
    assert all(b > a for a, b in zip(falls, falls[1:]))
    # the repo haircut of Chapter 64 is 1 - m
    said("\\chref{ch:gfc}讲过，用回购借钱，价值$A$的证券只能借到$(1-h)A$",
         *told("ch64_gfc", "用回购借钱，价值$A$的证券只能借到$(1-h)A$"))
    said("那里的折扣$h$，就是这里的$1-m$", 1)
    # the self-check: m = 0.5, debt 50
    m, D = 0.5, 50
    assert D == m * Q0 * K0
    N = QBAR * K0 - D
    K = N / (m * QBAR)
    said("若抵押率是 0.5，负债是 50，资产价格跌到 0.98", m, D, QBAR)
    said("净值从 50 降到 48，少了 4\\%", (1 - m) * K0, N, 100 * (1 - N / ((1 - m) * K0)))
    said("他最多能持有$48/(0.5\\times0.98)\\approx 97.96$的资产，要卖掉约 2.04", N, m, QBAR, K, K0 - K)


# 4b. The reference buffer of the guidance
EQ_CCYB = "\\kappa(G)=2.5\\times\\min\\Bigl\\{\\max\\Bigl(\\frac{G-2}{8},\\,0\\Bigr),\\,1\\Bigr\\}."


def example_ccyb(F):
    t = tex_text()
    assert "\\begin{keyeq}\n" + EQ_CCYB in t
    low, high, top = F["cc_low"][0], F["cc_high"][0], F["cc_high"][1]
    assert (top, low, high - low) == (2.5, 2, 8) and F["cc_low"][1] == 0
    assert F["cc_linear"] == [low, high, 0, top]
    b, g = F["cc_example"]
    assert buffer(g) == b
    said("委员会自己的例子是，缺口为 6 时，缓冲是 1.25\\%", g, b)
    G = gap_measures()
    us, es = G["us"], G["es"]
    g04 = us[q(2004, 4)]
    said("美国 2004 年第四季度的缺口是 8.0 个百分点，参考缓冲约 1.88\\%", 2004, g04, buffer(g04))
    g06 = us[q(2006, 4)]
    assert G["us_first10"] == q(2006, 4) and buffer(g06) == top
    said("到 2006 年第四季度，缺口升到 10.1，参考缓冲到了上限 2.5\\%", 2006, g06, top)
    f, back = G["es_first10"], G["es_back10"]
    assert f == q(1999, 2) and back == q(2011, 1)
    said("西班牙的缺口 1999 年第二季度就超过了 10，直到 2011 年第一季度才回到 10 以下", int(f[:4]), high,
         int(back[:4]), high)
    th, = told("ch62_moderation", "信贷缺口的门槛取 4 个百分点左右")
    said("\\chref{ch:moderation}的 4 个百分点的门槛，代入式~\\eqref{eq:frictions-ccyb}，对应的参考缓冲是 0.625\\%", th, buffer(th))
    # the self-check: a gap of 8
    said("缺口是 8 个百分点时", 8)
    said("$2.5\\times(8-2)/8=1.875$，约 1.88\\%", top, 8, low, high - low, buffer(8), buffer(8))
    assert buffer(8) == 1.875


def check_gaps(F):
    """The book's check: the BIS's trends recomputed with statsmodels; the maxima; the two-sided gaps."""
    for c in COUNTRIES:
        bis, mine = series(c, "trend"), recursive(c)
        assert list(bis.index) == list(mine.index)
        diff = (bis - mine).abs().max()
        assert diff <= 5.0e-5 + 1e-9, (c, diff)                 # the BIS prints four decimals
        assert ((series(c, "ratio")[bis.index] - bis) - series(c, "gap")).abs().max() < 2e-4
    say("本书用 statsmodels 的 hpfilter 逐季重算了两国的缺口，与国际清算银行公布的数字在四位小数上一致（本书的核对）")
    G = gap_measures()
    assert G["us_max_q"] == q(2007, 3) and G["es_max_q"] == q(2007, 2)
    said("美国的缺口 2007 年第三季度最高，是 11.6；西班牙 2007 年第二季度最高，是 47.3", 2007,
         G["us"].max(), 2007, G["es"].max())
    print(f"ok the BIS's one-sided trends reproduced by statsmodels to the fourth decimal "
          f"(US {len(recursive('US'))}, Spain {len(recursive('ES'))} quarters)")


# ---------------------------------------------------------------------------------------------------
# 5. The text, section by section
def guide(F, Y, Q):
    said("用一个抵押约束的例子说明 Kiyotaki 与 Moore（1997）的放大机制", F["ia_km"][0])
    said("说明 Gertler 与 Kiyotaki（2010）怎样把银行放进宏观模型", F["gk_version"][1])
    say("\\guidequestion{" + GUIDE)


def opening(F, Y, Q):
    d, y = F["b7_date"]
    has("b7_date", "June 15, 2007")
    said("2007 年 6 月 15 日，美联储主席伯南克（Ben Bernanke，1953— ）", y, 6, d, 1900 + F["loc_bernanke"][0])
    has("b7_chair", "Chairman"), has("b7_head", "Federal Reserve Bank of Atlanta", "The Credit Channel of Monetary Policy")
    has("b7_notknow", "in the case of households"), has("b7_nonbank", "nonbank lenders")
    said("\\chref{ch:gfc}讲过，2007 年 8 月 9 日，法国巴黎银行暂停了三只投资基金的赎回",
         *told("ch64_gfc", "2007 年 8 月 9 日，法国巴黎银行暂停了三只投资基金的赎回"))
    d, y = F["tr_head"]
    said("2010 年 11 月 18 日，欧洲中央银行行长特里谢（Jean-Claude Trichet，1942 年生）", y, 11, d,
         F["loc_trichet_b"][0])
    has("tr_head", "President of the ECB", "Opening address")
    has("tr_failed", "failed to predict the crisis"), has("tr_limited", "of limited help")
    said("\\chref{ch:intro}讲过，2008 年的危机暴露了主流模型对金融的忽视",
         *told("ch01_intro", "2008 年的危机暴露了主流模型对金融的忽视"))


def world(F, Y, Q):
    has("b7_mm", "Modigliani-Miller")
    a, b = F["b7_1983"]
    said("伯南克 2007 年回顾说，他 1983 年的文章讲了 1930 年代的金融问题", F["b7_date"][1], a, b)
    has("b7_collateral", "increased real debt burdens")
    said("Bernanke 与 Gertler（1989）、Kiyotaki 与 Moore（1997）等人关注的是非金融借款人的信贷约束", *F["gk_nonfin"])
    has("gk_disruption", "significant disruption of financial")
    said("\\chref{ch:moderation}讲过，伯南克与 Gertler 1999 年认为",
         *told("ch62_moderation", "伯南克与 Gertler 1999 年在杰克逊霍尔的会议上说"))
    said("Iacoviello 2005 年在一个有房价与抵押贷款的模型里也发现", Y["ia_negligible"])
    has("ia_negligible", "negligible gains")


def collateral_text(F, Y, Q):
    said("照 Kiyotaki 与 Moore（1997）的做法", F["ia_km"][0])
    said("Iacoviello 说，Bernanke 与 Gertler（1989）以后，不少动态模型里，企业一方的融资摩擦可能放大或延续冲击带来的产出波动", F["ia_amplify"][0])
    said("Kiyotaki 与 Moore（1997）的实际模型就是一例", F["ia_amplify"][1])
    has("ia_amplify", "may amplify or propagate", "the real models of")
    say("他在文中假定不确定性“足够小”，排除了这种情形，并在附录里用非线性模拟支持这个假定")
    has("ia_small", "rule out this possibility", "nonlinear simulations")
    has("ia_repossess", "proportional transaction cost"), has("ia_bound", "is bound by")
    has("ia_mechanism", "increases the borrowing capacity")
    said("他把企业贷款的抵押率取为 89\\%，住房贷款取为 55\\%", *F["ia_ltv"])
    has("ia_ltv", "entrepreneurial loans", "residential loans")
    has("ia_var", "not only qualitatively but also quantitatively")
    has("ia_linear", "a linear approximation")
    said("特里谢 2010 年也说，处理好金融体系的非线性行为很重要", F["tr_head"][1])
    has("tr_nonlinear", "non-linear behaviour of the financial system")


def accelerator(F, Y, Q):
    has("b7_efp", "external finance premium"), has("b7_positive", "is generally positive")
    has("b7_inverse", "net worth, liquidity, and current and future expected cash flows")
    has("b7_productivity", "an increase in productivity")
    said("Iacoviello 说，Bernanke、Gertler 与 Gilchrist（1999）的新凯恩斯模型里", F["ia_bgg"][0])
    has("gk_crisis_def", "balance sheets of borrowers deteriorate sharply")
    has("b7_cash", "support the financial accelerator theory"), has("b7_proxy", "proxies for")
    has("b7_small", "only the smallest firms")
    said("发现它在 2001 年的衰退中急升", F["b7_2001"][0])
    has("b7_2001", "rose sharply during the 2001 recession")
    said("\\begin{compare}{两种摩擦}{抵押约束（Kiyotaki 与 Moore 1997）}", F["ia_km"][0])


def banks(F, Y, Q):
    said("2008 年出事的主要是银行与影子银行", *told("ch64_gfc", "\\chapter{2008 年金融危机}"))
    has("gk_shut", "shut down"), has("gk_restrict", "restrict the amount they lend")
    has("gk_constrained", "constrained by aggregate bank capital")
    lev = F["gk_crude"][0]
    said("信贷利差平均每年 100 个基点，整个经济的杠杆率是 4", F["gk_targets"][0], lev)
    said("100 个基点是 1 个百分点", F["gk_targets"][0], F["gk_targets"][0] / 100)
    has("gk_targets", "basis points per year")
    said("他们说，4 是对差别很大的各部门的粗略平均", lev)
    said("住房融资多经过杠杆率 20（商业银行）到 30（投资银行）的机构", *F["gk_20_30"])
    has("gk_20_30", "only about a third of the overall capital stock")
    has("gk_spread", "abnormally large credit spreads"), has("gk_fraction", "the fraction of private credit it intermediates")
    shock = F["gk_shock5"][0]
    assert F["gk_50"][0] == shock
    said("冲击是资本质量意外下降 5\\%", shock)
    has("gk_shock5", "unanticipated decline in capital quality")
    has("gk_magnified", "a factor equal to the leverage ratio")
    said("按杠杆率 4，资产贬值 5\\%，净值直接少 20\\%", lev, shock, lev * shock)
    said("结果，银行净值下降约 50\\%", F["gk_50"][1])
    has("gk_twice", "roughly twice as large", "significantly more protracted")
    has("gk_third", "by nearly one third")
    said("顶峰时，央行的信贷略高于资本存量的 10\\%", F["gk_ten"][0])
    has("gk_ten", "slightly over ten percent of the capital stock")
    said("\\chref{ch:gfc}讲过，2008 年 3 月起，美联储放款的对象越出了商业银行",
         *told("ch64_gfc", "2008 年 3 月起，美联储放款的对象越出了商业银行"))


def tools(F, Y, Q):
    said("国际清算银行的 Borio 2003 年区分了金融监管的两种视角", int(re.search(r"February (\d{4})",
                                                                       version("bor03_65")).group(1)))
    has("bo_micro", "necessary and sufficient"), has("bo_rational", "rational, even compelling")
    for w in ("Proximate objective limit financial system-wide distress limit distress of individual institutions",
              "Ultimate objective avoid output (GDP) costs consumer (investor/depositor) protection",
              "(in part) endogenous exogenous", "across institutions important irrelevant",
              "in terms of system-wide distress; top-down", "individual institutions; bottom-up Model of risk"):
        has("bo_table", w)
    has("bo_grey", "shades of grey")
    has("gh_forum", "provides a forum for regular cooperation"), has("gh_ghos", "governing body")
    has("gh_highest", "the highest form of loss absorbing capital")
    d, y = F["gh_day"]
    said("2010 年 9 月 12 日，这个理事会宣布了更高的全球最低资本标准", y, 9, d)
    has("gh_day", "12 September 2010")
    said("普通股权益的最低要求，从当时的 2\\% 提高到 4.5\\%", *F["gh_ce"])
    said("旧的 2\\% 是作监管调整以前的数，新的 4.5\\% 是作了更严的调整以后的数", *F["gh_adjust"])
    assert F["gh_adjust"] == F["gh_ce"]
    has("gh_adjust", "before the application of regulatory adjustments", "after the application of stricter")
    said("一级资本包括普通股权益和其他按更严标准合格的工具，它的要求从 4\\% 提高到 6\\%", *F["gh_tier1"])
    has("gh_tier1", "includes common equity and other qualifying financial instruments based on stricter criteria")
    buf, total = F["gh_buffer"]
    said("银行还要另外持有 2.5\\% 的资本留存缓冲，用来承受将来的压力，普通股权益的要求合计 7\\%", buf, total)
    assert F["gh_ce"][1] + buf == total
    has("gh_trichet", "Chairman of the Group of Governors and Heads of Supervision", "fundamental strengthening")
    has("gh_draw", "draw on the buffer"), has("gh_collective", "collective action problem")
    said("另有一个 0\\%—2.5\\% 的逆周期缓冲", *F["gh_ccyb"])
    has("gh_ccyb", "excess aggregate credit growth")
    said("理事会 7 月已同意试行 3\\% 的一级资本杠杆率", 7, F["gh_leverage"][0])
    has("gh_leverage", "In July")
    has("gh_leverage", "non-risk-based", "backstop")
    g = F["gh_2019"]
    said("留存缓冲要到 2019 年 1 月 1 日才全部生效", g[4], 1, g[3])
    has("gh_2019", "fully effective on 1 January 2019")


def ccyb_text(F, Y, Q):
    said("2010 年 12 月，巴塞尔委员会给各国当局发了指引", F["cc_date"][0], 12)
    has("cc_date", "December 2010")
    has("cc_guide", "credit-to-GDP gap"), has("cc_onesided", "one sided Hodrick-Prescott filter")
    has("cc_info", "Only information available at each point in time")
    said("平滑参数取 400,000", F["cc_lambda"][0])
    has("cc_basel3", "Basel III")
    said("\\chref{ch:rbc}讲过 HP 滤波，它由计算趋势的程序来定义趋势")
    low, zero = F["cc_low"]
    high, top = F["cc_high"]
    said("缺口不超过 2 个百分点，参考的缓冲是 0", low, zero)
    said("缺口达到 10 个百分点或更高，参考的缓冲是风险加权资产的 2.5\\%", high, top)
    has("cc_low", "2 percentage points or less"), has("cc_high", "10 percentage points or more")
    has("cc_linear", "vary linearly")
    said("提高缓冲要提前至多 12 个月宣布", F["cc_12"][0])
    has("cc_immediate", "take effect immediately"), has("cc_notalways", "does not always work well")
    has("cc_judgment", "Rather than rely mechanistically")


def stress(F, Y, Q):
    said("\\chref{ch:gfc}讲过，2009 年 5 月 7 日，美联储公布了对美国 19 家最大的银行控股公司的资本评估",
         *told("ch64_gfc", "2009 年 5 月 7 日，美联储公布了对美国 19 家最大的银行控股公司的资本评估"))
    has("df_annual", "annual bank stress test")
    d, y = F["df_date"]
    said("2026 年 6 月 24 日，它公布了当年的结果：接受测试的 32 家银行", y, 6, d, F["df_32"][0])
    has("df_32", "minimum common equity tier 1 capital requirements")
    said("情景包括严重的全球衰退，商业地产价格跌 39\\%，房价跌 30\\%", *F["df_scenario"])
    has("df_scenario", "severe global recession", "commercial real estate prices")
    said("失业率最高到 10\\%", F["df_unemp"][0])
    loss, pp = F["df_708"]
    said("银行承受了 7,080 多亿美元的损失，资本比率合计只降了 1.6 个百分点", 10 * loss, pp)
    has("df_708", "capital declined only 1.6 percentage points in aggregate")
    has("df_708", "more than $708 billion")
    has("df_noimpact", "will not impact large bank capital requirements")
    said("现行的要求保持到 2027 年", F["df_2027"][0])
    has("df_2027", "take public feedback")


def case(F, Y, Q):
    said("\\begin{case}{西班牙 · 2000—2009 · 动态拨备}", F["ji_modified"][0], F["sa_035"][3])
    said("Saurina 说，1999 年西班牙的贷款损失拨备与贷款总额之比", F["sa_lowest"][0])
    r, y0 = F["sa_corr"]
    said("1991—1999 年，这个比例与 GDP 增长率的相关系数是$-0.97$", y0, 1999, r)
    has("sa_corr", "for the period 1991-99")
    has("sa_supervisor", "also the Spanish banking supervisory authority", "during the late nineties")
    said("1990 年代后期信贷大增", 1990)
    has("sa_suasion", "Moral suasion had proved to be ineffective")
    said("2000 年 7 月，西班牙银行推出了新的拨备制度", F["sa_supervisor"][0], 7)
    has("sa_supervisor", "in July 2000")
    G = gap_measures()
    said("按国际清算银行现在的数据，2000 年第二季度西班牙的信贷缺口已是 23.9 个百分点", 2000, G["es"][q(2000, 2)])
    has("sa_four", "four components"), has("sa_alpha", "the product of a certain parameter")
    has("sa_beta", "specific net provisions"), has("sa_expansion", "During expansion periods")
    has("sa_recession", "during recessions")
    said("一笔抵押率不超过 80\\% 的新住房抵押贷款，要提 0.71\\% 的一般拨备", *F["sa_mortgage"])
    said("专项拨备约为信贷的 0.1\\%，一般拨备是它的两倍", F["sa_twice"][0])
    has("sa_twice", "twice that figure")
    said("一般拨备平均约占银行净营业收入的 15\\%", F["sa_15"][0])
    said("2007 年底，拨备合计是总资产的 1.33\\%", *F["sa_133"])
    said("这笔拨备相当于核心资本的 27.1\\%", F["sa_271"][0])
    has("sa_271", "of core capital")
    yv = int(re.search(r"November (\d{4})", version("sau09_65")).group(1))
    said("2009 年 11 月 Saurina 发表这篇文章时，西班牙经济正走向 60 多年来最深的衰退", yv, 11, F["sa_60"][0])
    two, a, b = F["sa_jump"]
    assert two == 2
    said("拨备在两年左右会从信贷的约 0.05\\% 跳到 0.5\\% 以上", a, b)
    lo, two, hi, y = F["sa_035"]
    assert two == 2
    said("拨备合计从两年前约 0.15\\% 的低点，升到 2009 年 6 月的 0.35\\% 左右", lo, y, 6, hi)
    has("sa_tame", "has not been able to tame the lending cycle")
    has("sa_mix", "an appropriate mix of monetary and fiscal policies")
    has("ji_data", "bank-, firm-, loan-, and loan application-level data")
    said("动态拨备 2000 年引入，2005 年与 2008 年两次修改", *F["ji_modified"])
    assert F["ji_good"][0] == 3
    has("ji_good", "three quarters after there is no discernible contraction")
    has("ji_substitute", "substitute credit"), has("ji_bad", "cannot substitute")
    one, credit, _, emp, _ = F["ji_10pp"]
    has("ji_substitute", "suggesting that", "less affected banks and/or other financiers")
    said("往来银行的一般拨备比率高 1 个百分点，对应企业的信贷增长高 10 个百分点，就业增长高 2.7 个百分点",
         one, credit, emp)
    said("{西班牙的动态拨备（2000）}{巴塞尔的逆周期缓冲（2010）}", F["sa_supervisor"][0], F["cc_date"][0])


def policy(F, Y, Q):
    say("\\chref{ch:moderation}讲过，互联网泡沫以后，联储选择事后收拾；Borio 与 Lowe 主张在低通胀里也盯信贷与资产价格")
    d, y = F["st_day"]
    said("2013 年 2 月 7 日，美联储理事 Stein 在圣路易斯联储的研讨会上讲信贷市场的过热", y, 2, d)
    has("st_day", "February 07, 2013", "Governor Jeremy C. Stein", "Overheating in Credit Markets")
    has("st_head", "Federal Reserve Bank of St. Louis")
    has("st_dual", "dual mandate"), has("st_blunt", "a blunt tool")
    has("st_same", "a commercial bank, a broker-dealer, an offshore hedge fund")
    has("st_rigid", "too rigidly")
    has("loc_yellen", "Yellen, Janet L. (Janet Louise), 1946-")
    said("耶伦（Janet L. Yellen，1946 年生）那时是美联储主席", F["loc_yellen"][0])
    has("ye_chair", "Chair Janet L. Yellen")
    d, y = F["ye_date"]
    said("2014 年 7 月 2 日，她在国际货币基金组织的一个讲座上讲货币政策与金融稳定", y, 7, d)
    has("ye_date", "July 02, 2014", "International Monetary Fund")
    has("ye_limits", "significant limitations"), has("ye_blunt", "a very blunt tool")
    has("ye_unemp", "large increases in unemployment"), has("ye_primary", "the primary tool")
    said("加拿大银行把政策利率保持在 1\\% 或更低，按揭贷款的限制却在 2009—2012 年逐年收紧", *F["ye_canada"])
    has("ye_canada", "Bank of Canada", "in each of the years", "with inflation below target and output growth quite subdued")
    # “有几个国家同样认为”: the row is the conclusion Yellen reports for other countries, not her own sentence
    assert _own().set_index("id").at["ye_primary", "note"] == "other countries"
    say("她说，有几个国家同样认为，宏观审慎政策应当是追求金融稳定的主要工具")
    # Yellen does not name Stein: the likeness of the metaphor is the book's reading
    has("ye_cracks", "\"get in the cracks\""), has("st_cracks", "it gets in all of the cracks")
    say("这个比喻与 Stein 的相同（本书的解读）")
    has("ye_caps", "loan-to-value and debt-to-income caps")
    has("ye_outside", "outside sectors subject to regulation")
    has("ye_cracks", "\"get in the cracks\"")
    has("ye_nodeviate", "I do not presently see a need")


def debate(F, Y, Q):
    has("sv_law", "a somewhat tighter monetary policy and a higher policy interest rate")
    has("sv_higher", "the cost of a crisis is higher if initially the economy is weaker")
    has("sv_exceed", "exceed by a substantial margin"), has("sv_zero", "close to zero")
    has("sv_lesseffective", "less effective macroprudential policy")
    said("国际清算银行在 2016 年的年报里看法不同",
         int(re.search(r"Annual Report \((\d{4})\)", version("bis16_65")).group(1)))
    has("bi_head", "Monetary policy: more accommodation, less room")
    has("bi_separation", "rely increasingly on macroprudential measures", "a kind of separation principle")
    has("sv_neutral", "if monetary policy is neutral in the long run"), has("ji_10pp", "going into the crisis")
    has("st_cracks", "relative to supervision and regulation"), has("dt_lambda", "credit cycles are on average")
    has("ji_good", "following the introduction of dynamic provisioning")
    has("bi_unlikely", "unlikely to produce net benefits"), has("bi_underestimate", "underestimate the overall benefits")
    has("bi_assume", "does not affect the cost of crises"), has("bi_permanent", "permanent output losses")
    has("bi_alltime", "all the time"), has("bi_howmuch", "less about whether to lean than about how much")
    has("bi_early", "lean early and systematically")
    said("Svensson 说，他的文章 2016 年 1 月散发以后，国际清算银行在年报的那个专栏里批评了它", F["sv_box"][0], 1)
    has("sv_box", "first distributed in January 2016", "Box IV.B")
    has("sv_oneoff", "a one-off policy-rate increase")
    has("sv_optimal", "also examines optimal policy", "a small amount of leaning with the wind, not against")
    has("sv_endog", "not at all disregarded", "too small to affect the results")
    has("sv_offmark", "apparently off the mark"), has("sv_debt", "associated with lower real debt growth")
    say("他回答说，文章其实也算了最优政策；按所用的经验估计，最优政策是略微顺风而行，而不是逆风")
    say("他的总结是，这些批评看来没有说中要害")
    has("bi_oneoff", "one-off policy tightening", "even negative")
    said("专栏引的 Filardo 与 Rungcharoenkitkul（2016）给出了逆风而行的定量理由", F["sv_fr"][0])
    has("sv_loss", "a different loss fu"), has("sv_realistic", "more realistic")
    has("bi_partial", "a partial one and leaves out many considerations")
    said("美联储的 Edge 与 Meisenzahl 2011 年说", F["em_date"][0])
    has("em_revisions", "as large as the gap itself"), has("em_endsample", "end-of-sample")
    has("em_false", "\"false positives\""), has("em_lending", "increase only modestly")
    has("em_robust", "robust to the inaccuracies"), has("em_criteria", "does not meet these criteria")
    G = gap_measures()
    two_us, two_es = two_sided("US"), two_sided("ES")
    said("美国 2006 年第四季度的缺口是 12.5，单边滤波的是 10.1", 2006, two_us[q(2006, 4)], G["us"][q(2006, 4)])
    assert two_us[q(2006, 4)] > G["us"][q(2006, 4)]
    said("西班牙 2000 年第二季度单边滤波的缺口是 23.9，按全部样本却是$-17.8$", 2000, G["es"][q(2000, 2)],
         two_es[q(2000, 2)])
    assert two_es[q(2000, 2)] < 0 < G["es"][q(2000, 2)]
    said("国际清算银行的 Drehmann 与 Tsatsaronis 2014 年回应说", F["dt_date"][0])
    has("dt_title", "The credit-to-GDP gap and countercyclical capital buffers")
    has("dt_merit", "many criticisms have merit"), has("dt_robust", "a robust single indicator")
    has("dt_inform", "to inform, rather than dictate"), has("dt_endpoint", "does not invalidate")
    said("他们引 Drehmann 等人（2011）与 van Norden（2011）的研究说", *F["dt_endpoint"])
    assert F["dt_twosided"][0] == 4
    has("dt_twosided", "less than four quarters")
    four, a, b = F["dt_lambda"]
    assert four == 4
    said("危机大约 20—25 年一次", a, b)
    has("em_discretion", "determining the state of the economy in real time")
    # Edge and Meisenzahl wrote in 2011, before Drehmann and Tsatsaronis: their note is not a reply to them
    assert "note 17" in _own().set_index("id").at["em_discretion", "note"]
    said("Edge 与 Meisenzahl 2011 年在一条注释里也谈到了判断", F["em_date"][0])
    assert F["em_date"][0] < F["dt_date"][0]


def sources_box(F, Y, Q):
    has("ia_ref_km_a", "Kiyotaki, Nobuhiro and Moore, John. \"Credit")
    has("ia_ref_km_b", "Cycles.\" Journal of Political Economy")
    said("Kiyotaki 与 Moore 的《信贷周期》发表在 1997 年的《政治经济学杂志》上", F["ia_ref_km_b"][0])
    has("ia_ref_bgg_a", "The Financial Accelerator in a Quantitative Business Cycle Framework")
    has("ia_ref_bgg_b", "Handbook of macroeconomics, Vol. 1C")
    said("收在 1999 年的《宏观经济学手册》第 1C 卷里", F["ia_ref_bgg_b"][0], 1)
    has("gk_bgg", "Handbook of Macroeconomics")
    has("gk_handbook", "Handbook of Monetary Economics")
    said("Gertler 与 Kiyotaki 的文章用的是 2010 年 2 月的稿子", F["gk_version"][1], 2)
    has("gk_version", "This version: February 2010")
    y15, d, y16 = F["sv_version"]
    said("Svensson 的文章用的是 2016 年 9 月 6 日的稿子", y16, 9, d)
    has("sv_version", "This draft: September 6, 2016")
    said("Jiménez 等人的文章用的是 2015 年 8 月的工作论文", F["ji_version"][0], 8)
    has("ji_version", "Updated version: August 2015")
    j = F["ji_jpe"]
    said("定本发表在 2017 年 12 月的《政治经济学杂志》上", j[2], 12)
    has("ji_jpe", "(December 2017)")
    has("sa_journal", "ESTABILIDAD FINANCIERA"), has("sa_title", "A WORKING MACROPRUDENTIAL TOOL")
    d, y = F["df_upd"]
    said("美联储 2026 年 7 月 2 日改了压力测试的新闻稿", y, 7, d)
    has("df_upd", "On July 2, 2026", "to remove the word loan")


def legacy(F, Y, Q):
    y = int(re.search(r"May (\d{4})", version("cmr10_65")).group(1))
    said("2010 年 5 月，Christiano、Motto 与 Rostagno 在欧洲中央银行的一篇工作论文里", y, 5)
    say("给一个标准的货币 DSGE 模型加上了银行部门与金融市场")
    has("cm_augment", "We augment a standard monetary DSGE model to include a banking sector")
    has("cm_prime", "are prime determinants of economic"), has("cm_triggers", "critical triggers and propagators")
    has("tr_dsge", "We do not need to throw out our DSGE and asset-pricing models")
    said("明斯基（Hyman P. Minsky，1919—1996）", *told("ch63_minsky", "明斯基（Hyman P. Minsky，1919—1996）"))
    said("2007—2008 年的挤兑，正发生在银行以外的影子银行", *told("ch64_gfc", "2007—2008 年的挤兑"))
    said("\\chref{ch:gfc}讲过，雷曼兄弟倒下以后，到 2008 年 12 月中旬，联邦基金利率的目标降到 0—0.25\\%",
         told("ch64_gfc", "2008 年 9 月 15 日，星期一，投资银行雷曼兄弟")[0],
         *told("ch64_gfc", "到 12 月中旬，联邦基金利率的目标降到 0—0.25\\%"))
    assert "雷曼兄弟倒下以后，放款的对象一再扩大。" in chapter("ch64_gfc")
    say("利率降到零以后央行还能做什么，是\\chref{ch:zlb}的题目")


def takeaways(F, Y, Q):
    said("资本质量下降 5\\% 使银行净值下降约 50\\%", *F["gk_50"])


def ending(F, Y, Q):
    said("伯南克 2007 年 6 月说，不知道家庭一侧的效应对总量是否显著", F["b7_date"][1], 6)
    say(NEXT)


def headings(F, Y, Q):
    for s in ("当时的世界", "抵押约束", "外部融资溢价与金融加速器", "把银行放进模型", "新的监管工具",
              "货币政策与宏观审慎的分工", "争论", "今天还剩什么"):
        say(f"\\section{{{s}}}")


def captions(F, Y, Q):
    said("资产价格先意外下跌 2\\%，此后每卖出 1 单位资产，价格再跌 0.001", 100 * (1 - QBAR / Q0), 1, GAMMA)
    said("竖的点线标出 0.8", M0)
    said("竖的实线标出约 0.88，抵押率高于它时，没有净值为正的解", threshold())
    d, y = F["gh_day"]
    said("\\fig{frictions_basel}{2010 年 9 月宣布的资本要求", y, 9)
    said("左：此前的最低要求，普通股权益 2\\%，一级资本 4\\%", F["gh_ce"][0], F["gh_tier1"][0])
    assert F["gh_highest"][0] == F["gh_ce"][0]
    at1 = F["gh_tier1"][1] - F["gh_ce"][1]
    said("右：新标准，普通股权益 4.5\\%，其他一级资本 1.5\\%，资本留存缓冲 2.5\\%", F["gh_ce"][1], at1, F["gh_buffer"][0])
    said("逆周期缓冲 0\\%—2.5\\%（斜线，视各国的情况而定）", *F["gh_ccyb"])
    b = basel_panel()
    said("右栏顶上的 11\\% 是这四层之和（本书的计算），不含一级资本以外的资本", sum(b["new"].values()))
    assert sum(b["new"].values()) == b["tier1"][1] + F["gh_buffer"][0] + F["gh_ccyb"][1]
    said("理事会 2010 年 9 月 12 日的新闻稿", y, 9, d)
    p = gap_panel()
    assert p["start"] == 1990 and p["end"] == 2026
    said("美国（蓝色）与西班牙（琥珀色）的信贷缺口与参考缓冲，1990—2026 年", p["start"], p["end"])
    said("灰色的点线是 2 与 10", F["cc_low"][0], F["cc_high"][0])


# ---------------------------------------------------------------------------------------------------
# 6. The figures (figsrc/fig_ch65.py imports these)
def loop_panel() -> dict:
    """Panel data of fig:frictions_loop: the price fall and the fall of net worth, per cent, against the loan-to-value
    ratio, with and without the fire sale."""
    ms = np.round(np.arange(0.30, 0.8751, 0.005), 3)
    rows = [collateral(m) for m in ms]
    return {"m": ms, "pfall": np.array([r["pfall"] for r in rows]), "nfall": np.array([r["nfall"] for r in rows]),
            "pfall0": np.full(len(ms), 100 * (1 - QBAR / Q0)), "nfall0": np.array([r["nfall1"] for r in rows]),
            "m0": M0, "here": collateral(M0), "threshold": threshold()}


def basel_panel() -> dict:
    """The capital requirements of fig:frictions_basel, per cent of risk-weighted assets."""
    F = facts()
    return {"old": {"ce": F["gh_ce"][0], "at1": F["gh_tier1"][0] - F["gh_ce"][0]},
            "new": {"ce": F["gh_ce"][1], "at1": F["gh_tier1"][1] - F["gh_ce"][1], "ccb": F["gh_buffer"][0],
                    "ccyb": F["gh_ccyb"][1]},
            "tier1": (F["gh_tier1"][0], F["gh_tier1"][1]), "ce_total": F["gh_buffer"][1]}


def gap_panel() -> dict:
    """The gaps and the reference buffers of fig:frictions_gap, 1990-2026."""
    F = facts()
    out = {"start": 1990, "end": int(series("US", "gap").index[-1][:4]), "low": F["cc_low"][0],
           "high": F["cc_high"][0], "top": F["cc_high"][1]}
    for c in COUNTRIES:
        g = series(c, "gap")
        g = g[g.index >= q(out["start"], 1)]
        out[c] = {"gap": g, "buffer": g.map(buffer)}
    return out


def figures_data() -> None:
    p = loop_panel()
    assert np.all(np.diff(p["pfall"]) > 0) and np.all(p["pfall"] > p["pfall0"]) and np.all(p["nfall"] > p["nfall0"])
    b = basel_panel()
    assert b["new"]["ce"] + b["new"]["at1"] == b["tier1"][1] and b["new"]["ce"] + b["new"]["ccb"] == b["ce_total"]
    g = gap_panel()
    assert g["end"] == 2026 and g["US"]["gap"].index[0] == "1990-Q1" and g["ES"]["gap"].index[0] == "1990-Q1"
    print("ok the data of the figures")


# ---------------------------------------------------------------------------------------------------
# 7. The book
# the life dates other chapters give (checked there against their records): words, chapter
OTHER_LIVES = [("Ben Bernanke，1953— ", "ch28_depressionus"), ("Janet L. Yellen，1946 年生", "ch54_newkeynesian"),
               ("Hyman P. Minsky，1919—1996", "ch63_minsky")]
# what other chapters tell: (words of this chapter, chapter where it is told, words there)
EVENTS = [("\\chref{ch:gfc}讲过，2007 年 8 月 9 日，法国巴黎银行暂停了三只投资基金的赎回", "ch64_gfc",
           "2007 年 8 月 9 日，法国巴黎银行暂停了三只投资基金的赎回"),
          ("\\chref{ch:intro}讲过，2008 年的危机暴露了主流模型对金融的忽视", "ch01_intro",
           "2008 年的危机暴露了主流模型对金融的忽视"),
          ("\\chref{ch:consensus}讲过，新共识的模型里没有银行，也没有资产价格", "ch55_consensus",
           "模型里没有银行，也没有资产价格（本书的解读）"),
          ("\\chref{ch:depressionus}讲过，银行了解自己的借款人，银行倒闭，这些信息就散失了", "ch28_depressionus",
           "银行了解自己的借款人"),
          ("\\chref{ch:depressionus}讲过，银行了解自己的借款人，银行倒闭，这些信息就散失了", "ch28_depressionus",
           "银行倒闭，这些信息就散失了"),
          ("\\chref{ch:moderation}讲过，伯南克与 Gertler 1999 年认为，政策不应对资产价格作出反应，除非它们透露了预期通胀的变化",
           "ch62_moderation", "政策不应对资产价格作出反应，除非它们透露了预期通胀的变化"),
          ("\\chref{ch:gfc}讲过，用回购借钱，价值$A$的证券只能借到$(1-h)A$", "ch64_gfc",
           "用回购借钱，价值$A$的证券只能借到$(1-h)A$"),
          ("\\chref{ch:consumption}讲过，Fazzari、Hubbard 与 Petersen 发现，最可能受融资约束的那组企业，投资对现金流更敏感",
           "ch39_consumption", "他们发现，最可能受融资约束的那组企业，投资对现金流更敏感"),
          ("\\chref{ch:rbc}讲过，Rebelo 说，Bernanke、Gertler 与 Gilchrist 等人强调信贷摩擦怎样影响经济对冲击的反应",
           "ch53_rbc", "他还说，Bernanke、Gertler 与 Gilchrist 等人强调信贷摩擦怎样影响经济对冲击的反应"),
          ("\\chref{ch:gfc}讲过，2008 年 3 月起，美联储放款的对象越出了商业银行", "ch64_gfc",
           "2008 年 3 月起，美联储放款的对象越出了商业银行"),
          ("\\chref{ch:rbc}讲过 HP 滤波，它由计算趋势的程序来定义趋势", "ch53_rbc", "由计算趋势的程序来定义趋势"),
          ("它找的趋势既要贴近数据，斜率又不能变得太快；平滑参数越大，趋势越平直（本书的解读）", "ch53_rbc",
           "$\\sum_t (x_t-T_t)^2+\\lambda\\sum_t\\bigl[(T_{t+1}-T_t)-(T_t-T_{t-1})\\bigr]^2$ 最小"),
          ("\\chref{ch:rbc}讲过的实际经济周期模型就是一种", "ch53_rbc", "\\chapter{实际经济周期}"),
          ("\\chref{ch:rbc}讲过的 Rebelo 也提到后者", "ch53_rbc",
           "Bernanke、Gertler 与 Gilchrist 等人强调信贷摩擦怎样影响经济对冲击的反应"),
          ("\\chref{ch:moderation}讲过，Borio 与 Lowe 的信贷缺口，趋势也只用当年为止的数据估计", "ch62_moderation",
           "趋势只用当年为止的数据估计"),
          ("\\chref{ch:moderation}的 4 个百分点的门槛", "ch62_moderation", "信贷缺口的门槛取 4 个百分点左右"),
          ("\\chref{ch:gfc}讲过，2009 年 5 月 7 日，美联储公布了对美国 19 家最大的银行控股公司的资本评估", "ch64_gfc",
           "2009 年 5 月 7 日，美联储公布了对美国 19 家最大的银行控股公司的资本评估"),
          ("\\chref{ch:moderation}讲过，互联网泡沫以后，联储选择事后收拾；Borio 与 Lowe 主张在低通胀里也盯信贷与资产价格",
           "ch62_moderation", "互联网泡沫以后，联储选择事后收拾；Borio 与 Lowe 主张在低通胀里也盯信贷与资产价格"),
          ("\\chref{ch:minsky}讲过，明斯基（Hyman P. Minsky，1919—1996）认为要把货币解释补完整，就得让金融危机成为体系内生的",
           "ch63_minsky", "明斯基认为要把货币解释补完整，就得让金融危机成为体系内生的"),
          ("\\chref{ch:gfc}讲过，雷曼兄弟倒下以后，到 2008 年 12 月中旬，联邦基金利率的目标降到 0—0.25\\%", "ch64_gfc",
           "到 12 月中旬，联邦基金利率的目标降到 0—0.25\\%"),
          ("利率降到零以后央行还能做什么，是\\chref{ch:zlb}的题目", "ch66_zlb",
           "\\chapter{零利率下限、量化宽松与前瞻指引}"),
          (NEXT, "ch66_zlb", "\\guidequestion{" + NEXT)]
# the chapters this chapter names, with their files
LATER = {"ch:gfc": "ch64_gfc", "ch:consensus": "ch55_consensus", "ch:intro": "ch01_intro",
         "ch:depressionus": "ch28_depressionus", "ch:moderation": "ch62_moderation", "ch:consumption": "ch39_consumption",
         "ch:rbc": "ch53_rbc", "ch:minsky": "ch63_minsky", "ch:zlb": "ch66_zlb"}
# the chapters that point here
POINTERS = ("ch01_intro", "ch28_depressionus", "ch39_consumption", "ch53_rbc", "ch55_consensus", "ch62_moderation",
            "ch63_minsky", "ch64_gfc")
# the persons of this chapter with their dates: their first mention (as a person) gives them
PERSONS = (("伯南克", "伯南克（Ben Bernanke，1953— ）"), ("特里谢", "特里谢（Jean-Claude Trichet，1942 年生）"),
           ("耶伦", "耶伦（Janet L. Yellen，1946 年生）"), ("明斯基", "明斯基（Hyman P. Minsky，1919—1996）"))


def book(F, Q):
    """Life dates and what other chapters tell."""
    t = tex_text()
    for words, ch in OTHER_LIVES:
        assert words in t and words in chapter(ch), (words, ch)
    has("loc_bernanke", "b. 12-13-53")
    has("loc_trichet_head", "Trichet, Jean-Claude"), has("loc_trichet_b", "b. Lyon, France, 1942")
    for here, ch, there_ in EVENTS:
        assert here in t, here
        assert there_ in chapter(ch), (ch, there_)
    named = set(re.findall(r"\\chref\{(ch:[^}]+)\}", t)) | set(re.findall(r"\\nameref\{(ch:[^}]+)\}", t))
    assert named == set(LATER), sorted(named ^ set(LATER))
    for label, ch in LATER.items():
        assert f"\\label{{{label}}}" in (ROOT / "zh" / f"{ch}.tex").read_text(encoding="utf-8"), (label, ch)
    for ch in POINTERS:
        assert re.search(r"\\(?:chref|ref|nameref)\{ch:frictions\}", chapter(ch)), ch
    body = t[t.index("\\end{chapterguide}"):]
    for name, words in PERSONS:
        assert body.count(words) == 1, name
        first = re.search(name, body).start()
        assert first == body.index(words) + words.index(name), name          # the first mention gives the dates
    print(f"ok {len(OTHER_LIVES)} persons of other chapters, {len(EVENTS)} statements of other chapters, "
          f"{len(LATER)} other chapters named, {len(POINTERS)} chapters point here, {len(PERSONS)} persons first named "
          f"with their dates")


# the bibliography item of each document of the snapshot
ITEM_OF = {"bern07_65": "bernanke2007", "gk10_65": "gertler2010", "iac05_65": "iacoviello2005",
           "tri10_65": "trichet2010", "cmr10_65": "cmr2010", "ghos10_65": "bcbs2010", "b187_65": "bcbs2010ccyb",
           "bor03_65": "borio2003", "stein13_65": "stein2013", "yel14_65": "yellen2014", "sv16_65": "svensson2016",
           "bis16_65": "bis2016", "em11_65": "edge2011", "dt14_65": "drehmann2014", "sau09_65": "saurina2009",
           "jops15_65": "jimenez2015", "dfast26_65": "frb2026", "loc_trichet65": "loc65"}
DATA_ITEM = "bis2026gap"
OWN = set(ITEM_OF.values()) | {DATA_ITEM}
# the works of other chapters' blocks this chapter cites
OTHERS = {"loc28", "loc54", "loc45", "gnd45"}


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
    """What the bibliography says of the pages of a document: the front matter, then the numbered pages."""
    parts = []
    for (s_, n), label in sorted(FRONT.items(), key=lambda kv: kv[0][1]):
        if s_ == src and any(r.file == src and r.juan == f"{label} (PDF p. {n})" for r in _own().itertuples()):
            parts.append(f"{FRONT_ZH[label]}（PDF 第 {n} 页）")
    off = OFFSETS[src]
    tail = f"印刷页码 = PDF 页码 {'+' if off > 0 else '−'} {abs(off)}" if off else "印刷页码与 PDF 页码相同"
    printed = pages(src, r"p\. (\d+) \(PDF p\. \d+\)")
    if printed:
        parts.append(f"第 {printed} 页（PDF 第 {pages(src, r'p. \d+ \(PDF p. (\d+)\)')} 页；{tail}）")
    return "、".join(parts)


@lru_cache(maxsize=None)
def block() -> tuple[str, dict[str, str], dict[str, str]]:
    """The bibliography block of Chapter 65, its items and all items of the bibliography."""
    bib = (ROOT / "references_zh.tex").read_text(encoding="utf-8")
    start = bib.index("% ---- 第 65 章")
    following = re.search(r"^% ---- 第 \d+ 章", bib[start + 1:], re.MULTILINE)
    end = start + 1 + following.start() if following else bib.index("\\end{thebibliography}")
    text = bib[start:end]
    assert bib.index("% ---- 第 64 章") < start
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
                  "row frb_public of latamdebt_facts", "No row quotes an e-mail address", "a telephone number",
                  "Reproduction is permitted provided that the source is acknowledged."):
        assert words in lic, words
    assert "@" not in str(m)
    lat, lm = load_snapshot("latamdebt_facts", dtype=str, keep_default_na=False)
    assert 65 in lm["used_in"]
    assert "may be copied and distributed without permission" in lat[lat.id == "frb_public"].quote.iloc[0]
    gm = load_snapshot("frictions_gap")[1]
    assert "@" not in str(gm)
    text, items, allitems = block()
    assert FETCH in unescape(text)
    for n in ("frictions\\_facts", "frictions\\_gap", *(k.replace("_", "\\_") for k in REUSED)):
        assert n in text, n
    assert f"共 {len(items)} 条" in text
    assert set(items) == OWN, sorted(set(items) ^ OWN)
    for key in OWN - {"loc65", DATA_ITEM}:
        assert "正文里的中文是本书的翻译" in items[key], key
    for key in ("bernanke2007", "stein2013", "yellen2014", "frb2026", "edge2011"):
        assert "公有领域（17 U.S.C. § 105）" in items[key], key
    assert "不是国际清算银行的官方译文" in items[DATA_ITEM]
    # every document is named by its URL and SHA-256
    for key, s in m["sources"].items():
        body = allitems[ITEM_OF[key]]
        assert unescape(s["url"]) in unescape(body), key
        assert s["sha256"] in body, key
    for doc, d in gm["documents"].items():
        assert unescape(d["url"]) in unescape(items[DATA_ITEM]) and d["sha256"] in items[DATA_ITEM], doc
    # the pages of each work, as the snapshot's rows have them
    for src in OFFSETS:
        want = page_list(src)
        assert want in allitems[ITEM_OF[src]], (src, want)
    # the other chapters' items say what this chapter uses
    for item in OTHERS:
        assert "第 65 章另用" in allitems[item], item
    cited = {k.strip() for c in re.findall(r"\\cite\{([^}]+)\}", tex_text()) for k in c.split(",")}
    assert cited <= set(allitems), sorted(cited - set(allitems))
    own = set(items)
    others = cited - own
    assert others == OTHERS, sorted(others ^ OTHERS)
    assert own <= cited, sorted(own - cited)
    print(f"ok {len(cited)} works cited, {len(items)} in the bibliography block of Chapter 65")


MARKERS = {"本书的解读": 40, "本书的计算": 21, "本书的推导": 3, "本书的概括": 11, "本书的设定": 6, "本书的核对": 1}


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
                "指引说", "专栏说", "工作论文说", "稿子说", "辞说"):
        assert bad not in t, bad
    # the book does not invent a reply for either side of a debate
    for bad in ("的一方可以说", "一方可以回应", "可以这样回应"):
        assert bad not in t, bad
    frame = re.compile(r"按[^，。；“”]{0,40}?的(?:说法|转述|解释|估计|叙述|描述|判断|概括|统计|数|记录|计算|整理|表|指数|数据库|定义|分类|综述|数据|区分|说明|模型|汇率|大事记|写法|日平均|月平均|口径|资产负债表|年表|模拟|设定)")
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
    assert t.count("\\begin{example}") == 2 and t.count("\\fig{") == 3 and t.count("\\begin{table}") == 0
    for label in ("fig:frictions_loop", "fig:frictions_basel", "fig:frictions_gap"):
        assert f"\\figref{{{label}}}" in t, label
    # the symbols of Appendix B: no stars, no e^{...}; q is the real exchange rate, so the asset price is Q
    assert not re.findall(r"\^\{?\*", t) and "e^{" not in t
    assert "不是附录 B 里的实际汇率$q$" in t and not re.search(r"\$[^$]*(?<![\\a-zA-Z])q(?![a-zA-Z])[^$]*\$",
                                                           t.replace("实际汇率$q$", ""))
    # the case box is outside the United States and the United Kingdom
    box = t[t.index("\\begin{case}"):t.index("\\end{case}")]
    assert "西班牙" in box
    print("ok " + "，".join(f"{w_} {t.count(w_)}" for w_ in MARKERS))


def main() -> None:
    df = _rows()
    F, Y, Q = facts(), years(), quotes()
    check_readings(_own())
    check_text(df)
    for part in (guide, opening, world, collateral_text, accelerator, banks, tools, ccyb_text, stress, case, policy,
                 debate, sources_box, legacy, takeaways, ending, headings, captions):
        part(F, Y, Q)
    example_collateral(F)
    example_ccyb(F)
    check_gaps(F)
    arithmetic()
    figures_data()
    book(F, Q)
    witnesses(F, Q)
    counts()
    coverage()
    anchors(str(TEX), set(df["id"]), script=Path(__file__))


if __name__ == "__main__":
    main()
