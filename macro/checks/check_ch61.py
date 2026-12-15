"""Chapter 61 (新兴市场的货币危机): every number and every quotation in zh/ch61_emcrises.tex.

    python3 checks/check_ch61.py

Inputs:
  emcrises_facts                quotations of the chapter's sources with their page: the BIS Annual Reports for 1995
                                (a scan with a text layer, read as from page images), 1998, 1999 and 2002, the HKMA's
                                slides on the Linked Exchange Rate system, Krugman (1999), Obstfeld (1994) (a scan
                                without a text layer), Radelet and Sachs (1998) and Sachs, Tornell and Velasco (1996) in
                                the Brookings Papers (scans with a text layer, read as from page images), Eichengreen and
                                Hausmann (1999), Chiodo and Owyang (2002) and the Crossref record of Krugman (1979).
                                data/fetch/verify_web_quotes.py checks the quotations of the text layers;
                                data/fetch/emcrises61.py fetches the documents and checks each quotation on its page
  em_bis_fx                     the BIS Data Portal's daily rates of nine currencies against the US dollar, 1994-2002
  REUSED                        Chiodo and Owyang's sentences on Russia (Chapter 1), Obstfeld's second model (Chapter
                                60), the BIS's terms (Chapter 46), checked by the scripts of their chapters
  checks/check_ch60.py          Obstfeld's second model, for the direction word of the first compare box
  zh/...                        the statements of other chapters that this chapter repeats (EVENTS); the chapters that
                                point here (POINTERS)

This script

1. reads the numbers of every row of emcrises_facts from its quotation by the rules of READINGS (or every figure,
   for the rows of ALL) and compares them with the value column;
2. finds every “…” of the text among the renderings of TRANSLATIONS, and the words of the source each one renders
   (KEYWORDS) in the rows; the quotations stay short;
3. checks each number of the text with said(): the phrase is in the text and each number is the value of a row, a
   result of the book's arithmetic (the two examples, the Australian and Argentine debts) or of the book's measures on
   the BIS's daily rates; every Arabic number of the text must lie in a phrase said() read (coverage()); every chain
   a = b of plain arithmetic in the text's math holds (arithmetic());
4. checks the first-generation model (Obstfeld's section 1.2) and Krugman's balance-sheet model with SciPy (brentq
   for the time of the attack, the date the reserves run out, the market-clearing real exchange rate, the middle
   equilibrium and the leverage at which the slope reaches one), the direction words and numbers of the compare boxes,
   the data of the figures (figsrc/fig_ch61.py imports them from here), the life dates, what other chapters tell, the
   licences and the bibliography block of Chapter 61;
5. lists the rows no "% 据:" anchor of the text names (common.anchors).

Set CH61_TEX to a scratch copy of the chapter to run the checks on it (mutation tests).
"""
from __future__ import annotations
import datetime
import math
import os
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

import pandas as pd
from scipy.optimize import brentq

import check_ch60 as ch60
from common import ROOT, anchors, load_snapshot, quoted

TEX = Path(os.environ.get("CH61_TEX", ROOT / "zh" / "ch61_emcrises.tex"))    # a scratch copy for mutation tests
GUIDE = "储备看起来还够的时候，投机攻击为什么会突然发生？"
NEXT = "经济波动为什么变小了？平静之下积累了什么？"                        # Chapter 62's guide question
FETCH = "data/fetch/emcrises61.py"
SNAP, FX = "emcrises_facts", "em_bis_fx"
# the rows of other snapshots this chapter relies on, with the script that fetches each snapshot
REUSED = {"intro_facts": ("data/fetch/verify_web_quotes.py",
                          ("co_band", "co_gko30", "co_lending", "co_yield", "co_aug17", "co_halt", "co_sep2",
                           "co_output", "co_revenue", "co_seign", "co_printing", "co_printing2", "co_only",
                           "co_expect", "co_floated", "co_twice", "co_firms", "co_generations")),
          "euro_facts": ("data/fetch/euro60.py", ("ob_tradeoff", "ob_eq31", "ob_switch", "ob_reserves")),
          "floating_facts": ("data/fetch/floating46.py", ("bis_reuse", "bis_translation", "bis_original",
                                                          "bisdata_terms"))}


# ---------------------------------------------------------------------------------------------------
# Loaders
@lru_cache(maxsize=None)
def _own() -> pd.DataFrame:
    df, m = load_snapshot(SNAP, dtype=str, keep_default_na=False)
    assert 61 in m["used_in"] and m["fetch"] == FETCH
    assert df["id"].is_unique
    return df


@lru_cache(maxsize=None)
def _rows() -> pd.DataFrame:
    """The rows of emcrises_facts and the rows of other snapshots that the chapter relies on."""
    parts = [_own().assign(snapshot=SNAP)]
    for name, (fetch, ids) in REUSED.items():
        df, m = load_snapshot(name, dtype=str, keep_default_na=False)
        assert 61 in m["used_in"] and m["fetch"].startswith(fetch), name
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
OB94, KR99, EH99, RS98, STV96 = 1994, 1999, 1999, 1998, 1996

# the data: national currency per US dollar
CUR = {"mx": "mx_mxn", "th": "th_thb", "id": "id_idr", "kr": "kr_krw", "my": "my_myr", "ph": "ph_php", "hk": "hk_hkd",
       "ru": "ru_rub", "ar": "ar_ars"}


@lru_cache(maxsize=None)
def fx() -> pd.DataFrame:
    """The BIS's daily rates in national currency per US dollar, indexed by date."""
    df, m = load_snapshot(FX)
    assert 61 in m["used_in"] and m["fetch"] == FETCH
    assert list(df.columns) == ["date", *CUR.values()]
    assert df["date"].min() >= "1994-01-01" and df["date"].max() <= "2002-12-31" and df["date"].is_unique
    out = df[list(CUR.values())].copy()
    out.index = pd.to_datetime(df["date"])
    return out


def series(c: str) -> pd.Series:
    return fx()[CUR[c]].dropna()


def rate(c: str, date: str) -> float:
    return float(series(c).loc[pd.Timestamp(date)])


def fall(r0: float, r1: float) -> float:
    """The fall of the currency's dollar value, per cent, when its price of a dollar goes from r0 to r1."""
    return 100 * (1 - r0 / r1)


def max_fall(c: str, start: str) -> tuple[float, pd.Timestamp]:
    """The largest fall of the dollar value in the year after the starting day, and its day."""
    s = series(c)
    t0 = pd.Timestamp(start)
    w = s[(s.index >= t0) & (s.index <= t0 + pd.DateOffset(years=1))]
    return fall(float(s.loc[t0]), float(w.max())), w.idxmax()


# ---------------------------------------------------------------------------------------------------
# 1. Readings of the numbers (the same rules wrote the value column when the snapshot was built)
SMALL = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
         "ten": 10, "eleven": 11, "twelve": 12, "fourteen": 14, "fifteen": 15, "twenty": 20, "sixty": 60, "zero": 0}
FRAC = {"½": 0.5, "¼": 0.25, "¾": 0.75}


def cardinal(s: str) -> float:
    """An English cardinal: 'three', 'Two'."""
    return float(sum(SMALL.get(w, 0) for w in s.lower().replace("-", " ").split()))


def figure(s: str) -> float:
    """'1,295,000', '.93', '-0.4', '−5.0' and full-width digits."""
    return float(unicodedata.normalize("NFKC", s).replace(",", "").replace("−", "-"))


def fraction(s: str) -> float:
    """A printed fraction: '2¼' is 2.25, '½' is 0.5."""
    return float(s[:-1] or 0) + FRAC[s[-1]]


HOW = {"num": figure, "card": cardinal, "frac": fraction}
FIGURES = re.compile(r"((?<![\w)%.,])[-−])?(\d[\d,]*(?:\.\d+)?|\.\d+)")
# id -> [(phrase, how)], in order. A phrase 'context|word' is searched as a whole and read from `word`. The rows that
# neither READINGS nor ALL names read nothing.
READINGS: dict[str, list[tuple[str, str]]] = {
    'b95_march': [('March |1994', 'num')],
    'b95_8pct': [('March |1994', 'num'), ('about |8', 'num'), ('end-|1993', 'num')],
    'b95_21bn': [('about $|21', 'num'), ('than $|2', 'num')],
    'b95_chiapas': [('late |1994', 'num')],
    'b95_dec20': [('on |20', 'num'), ('December |1994', 'num'), ('by |13', 'num')],
    'b95_float': [('|Two', 'card')],
    'b95_7bn': [('December |1994', 'num'), ('April |1995', 'num'), ('than $|7', 'num')],
    'b95_npl': [('April |1995', 'num'), ('at |15', 'num')],
    'b95_band': [('around |12', 'num'), ('-|13', 'num')],
    'b98_slump': [('early |1997', 'num'), ('(|8', 'num'), ('in |1996', 'num')],
    'b98_forced': [('of |1997', 'num')],
    'b98_rupiah_low': [('Rp |15,000', 'num'), ('mid-|1997', 'num')],
    'b98_kr_buildup': [('mid-|1990', 'num')],
    'b98_kr_rates': [('the |30', 'num'), ('late |1997', 'num')],
    'b98_kr_mounted': [('early |1998', 'num')],
    'b98_kr_costs': [('by |10', 'num'), ('to |6½', 'frac')],
    'b98_c_nov20': [('±|2¼', 'frac'), ('to ±|10', 'num')],
    'b98_c_oct': [('by |23', 'num'), ('in |three', 'card')],
    'b98_c_dec4': [('record $|21', 'num'), ('over |three', 'card'), ('; $|5.6', 'num')],
    'b98_c_jan29': [('exchange $|24', 'num')],
    'b98_corr': [('other |three', 'card')],
    'b98_kr_modest': [('since |1995', 'num')],
    'b98_swing': [('Between |1996', 'num'), ('of |1997', 'num'), ('almost $|100', 'num')],
    'b99_c_dec6': [('(|6', 'num')],
    'b99_c_sep1': [('(|1', 'num')],
    'b99_c_hk': [('(|14', 'num')],
    'b99_hk_pressure': [('in |1997', 'num'), ('and |1998', 'num')],
    'b99_hk_double': [('mid-|1998', 'num')],
    'b99_my_peg': [('September |1998', 'num')],
    'b02_recession': [('entered |2001', 'num')],
    'b02_commodity': [('late |1990', 'num'), ('in |1999', 'num')],
    'b02_swap': [('some $|30', 'num'), ('June |2001', 'num'), ('nearly |16', 'num')],
    'b02_abandon': [('January |2002', 'num')],
    'b02_inflation': [('than |50', 'num'), ('in |2002', 'num'), ('after |three', 'card')],
    'b02img_gdp': [('by |4½', 'frac'), ('in |2001', 'num'), ('of |10', 'num'), ('–|15', 'num'), ('in |2002', 'num')],
    'b02_good': [('during |1991', 'num'), ('– |97', 'num')],
    'b02_pesify': [('of |one', 'card'), ('of |1.4', 'num')],
    'b02_market': [('about |two', 'card'), ('over |three', 'card'), ('May |2002', 'num')],
    'hk_target': [('HK$|7.80', 'num'), ('US$|1', 'num')],
    'hk_hist': [('In |1982', 'num'), ('-|83', 'num'), ('after |1997', 'num')],
    'hk_oct83': [('on |17', 'num'), ('October |1983', 'num')],
    'hk_seven': [('the |seven', 'card'), ('(|7', 'num')],
    'hk_seven2': [('September |1998', 'num')],
    'hk_cu': [('US$|1', 'num'), ('HK$ |7.80', 'num')],
    'kr_third': [('crises of |1997', 'num'), ('–|98', 'num')],
    'kr_two': [('emphasizes |two', 'card')],
    'kr_miracle': [('summer of |1997', 'num'), ('Miracle (|1993', 'num')],
    'kr_orthodoxy': [('Krugman, |1998', 'num')],
    'kr_rs': [('Sachs (|1998', 'num')],
    'kr_capitulate': [('of |1997', 'num'), ('–|8', 'num')],
    'kr_transfer': [('the |1920', 'num')],
    'kr_less1': [('than |1', 'num')],
    'kr_after1990': [('after |1990', 'num')],
    'kr_ref1979': [('Paul. (|1979', 'num'), ('Banking |11', 'num'), (', |311', 'num'), ('–|325', 'num')],
    'ob_sec12': [('|1.2', 'num')],
    'ob_exogenous': [('Krugman (|1979', 'num')],
    'ob_eq7': [('γ > |0', 'num')],
    'ob_norm': [('A = |1', 'num')],
    'ob_rises_img': [('from |0', 'num')],
    'ob_eta0': [('η = |0', 'num')],
    'rs_unanticipated': [('the |1997', 'num')],
    'rs_t1_flows': [('these |five', 'card'), ('$|40.5', 'num'), ('in |1994', 'num'), ('$|93.0', 'num'),
        ('in |1996', 'num'), ('in |1997', 'num'), ('around $|12.1', 'num')],
    'rs_swing': [('of $|105', 'num'), ('around |11', 'num'), ('these |five', 'card')],
    'rs_t5_id': [('39.7 |34.7', 'num'), (' |20.3', 'num'), (' |1.7', 'num')],
    'rs_t5_my': [('16.5 |16.3', 'num'), (' |26.6', 'num'), (' |0.6', 'num')],
    'rs_t5_ph': [('6.8 |8.3', 'num'), (' |9.8', 'num'), (' |0.8', 'num')],
    'rs_t5_th': [('41.3 |45.6', 'num'), (' |31.4', 'num'), (' |1.5', 'num')],
    'rs_t5_kr': [('31.7 |70.2', 'num'), (' |34.1', 'num'), (' |2.1', 'num')],
    'rs_t5_mx': [('22.8 |33.2', 'num'), (' |6.4', 'num'), (' |5.2', 'num')],
    'rs_hanbo': [('leaving $|5.8', 'num')],
    'stv_three': [('identifying |three', 'card')],
    'stv_twenty': [('of |twenty', 'card'), ('in |1995', 'num')],
    'stv_selffulfil': [('December |1994', 'num')],
    'stv_fn3': [('Krugman (|1996', 'num')],
    'stv_found': [('before |1994', 'num'), ('in |1995', 'num')],
    'stv_seventy': [('these |three', 'card'), ('almost |70', 'num')],
    'stv_notrandom': [('in |1995', 'num')],
    'stv_index': [('November |1994', 'num'), ('first |six', 'card'), ('of |1995', 'num')],
    'stv_weights': [('past |ten', 'card')],
    'stv_peru_m2': [('only |1.4', 'num'), ('was |9.1', 'num')],
    'eh_three': [('distinguish |three', 'card')],
    'co_lacking': [('in |two', 'card')],
    'co_six': [('After |six', 'card')],
    'co_turning': [('surface, |1997', 'num')],
    'co_oil23': [('at $|23', 'num')],
    'co_paris': [('September |1997', 'num'), ('over $|60', 'num')],
    'co_london': [('a |23', 'num'), ('of $|33', 'num')],
    'co_wages': [('in |1991', 'num'), ('about |40', 'num')],
    'co_nov97': [('November |1997', 'num'), ('nearly $|6', 'num')],
    'co_oildrop': [('December |1997', 'num')],
    'co_fired': [('March |23', 'num')],
    'co_duma': [('April |24', 'num')],
    'co_dubinin': [('next |three', 'card')],
    'co_may19': [('from |30', 'num'), ('to |50', 'num'), ('in |two', 'card'), ('$|1', 'num')],
    'co_auction': [('May |27', 'num'), ('than |50', 'num')],
    'co_oil11': [('to $|11', 'num')],
    'co_june': [('losing $|5', 'num')],
    'co_aug13': [('August |13', 'num'), (', |1998', 'num')],
}
# the rows whose every figure is read (a minus sign read where it stands before a figure)
ALL = ('b95_17bn', 'b95_50', 'b98_45', 'b98_kr_500', 'b98_kr_ca5', 'b98_kr_costs2', 'b98_rupiah_band', 'b99_hk_15bn',
       'b02_3000', 'b02_plunged', 'b02_exports', 'b02_domestic', 'b02_400', 'b02_115', 'b02_115b', 'kr_thailand',
       'stv_peru', 'eh_aus_tot', 'eh_aus_growth', 'eh_aus_20', 'eh_aus_infl', 'eh_aus_44', 'co_inflation',
       'co_banks17', 'co_poor', 'co_may18', 'co_imf', 'co_flight', 'co_71bn', 'co_stock75', 'co_instead')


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


N_QUOTED = 129
# printed page = PDF page + offset
OFFSETS = {"bis95_61": -7, "bis98_61": -8, "bis98img_61": -8, "bis99_61": -8, "bis99img_61": -8, "bis02_61": -10,
           "bis02img_61": -10, "kr99_61": 458, "kr99img_61": 458, "obst94_61": 188, "obst94img_61": 188,
           "rs98_61": 0, "stv96_61": 146, "eh99_61": 328, "co02_61": 0}
SLIDES = ("hkl_61",)
IMAGE = ("bis95_61", "bis98img_61", "bis99img_61", "bis02img_61", "kr99img_61", "obst94_61", "obst94img_61",
         "rs98_61", "stv96_61")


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
    assert "English cardinals" in notes and all(f"'{w}'" in notes for w in ("two", "twenty"))
    assert "'2¼' is 2.25" in notes and "once spaces and hyphens are removed" in notes and "'0/0'" in notes
    assert "tesseract -l eng" in notes and "pdftoppm -r 300 -gray" in notes
    assert set(src) == set(df["file"]), sorted(set(src) ^ set(df["file"]))
    # printed pages against PDF pages
    for r in df.itertuples():
        fmt = src[r.file]["format"]
        if r.file in OFFSETS:
            g = re.fullmatch(r"p\. (\d+) \(PDF p\. (\d+)\)", r.juan)
            assert g and int(g.group(1)) == int(g.group(2)) + OFFSETS[r.file], (r.id, r.juan)
            assert fmt == ("image" if r.file in IMAGE else "pdf"), r.id
        elif r.file in SLIDES:
            g = re.fullmatch(r"slide (\d+) \(PDF p\. (\d+)\)", r.juan)
            assert g and g.group(1) == g.group(2) and fmt == "pdf", (r.id, r.juan)
        else:
            assert r.file == "xref_krugman61" and r.juan == "Crossref record" and fmt == "json", (r.id, r.juan)
    for key in ("bis95_61", "rs98_61", "stv96_61"):
        assert "made by character recognition" in version(key) and "(format image)" in version(key), key
    assert "a scan without a text layer" in version("obst94_61") and "Tesseract" in version("obst94_61")
    for key in ("bis98img_61", "bis99img_61", "bis02img_61"):
        assert "page image" in version(key), key
    for key in ("kr99img_61", "obst94img_61"):
        assert "typed from the page" in version(key), key
    assert "'0/0'" in version("bis99_61") and "the file bears no date" in version("hkl_61")
    # the years of the papers
    assert "1994, pp. 189-213" in version("obst94_61") and "6, 1999, pp. 459-472" in version("kr99_61")
    assert "Jackson Hole, 1999" in version("eh99_61") and "1998(1), pp. 1-90" in version("rs98_61")
    assert "1996(1), pp. 147-215" in version("stv96_61")
    print(f"ok {len(df)} rows; {len(READINGS)} read by rules, {len(ALL)} read whole")


# ---------------------------------------------------------------------------------------------------
# 2. The quotations of the text: each “…” is a rendering of words of rows, or words a document prints
TRANSLATIONS = {
    "现在相当穷": ("co_poor",),
    "双边操作": ("b99_hk_double",),
    "原罪": ("eh_aus_nosin",),
}
# the words of the source each rendering renders, in the quotation
KEYWORDS = {
    "co_poor": ["quite poor now"],
    "b99_hk_double": ["double market play"],
    "eh_aus_nosin": ["original sin"],
}
# what a text layer prints, as the version of the document says
PRINTED = {"0/0": "bis99_61"}


def tex_text() -> str:
    return "\n".join(l for l in TEX.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("%"))


def text_quotations() -> list[str]:
    """The “…” of the text; the chapter's questions are in the guide and close the opening (checked by opening())."""
    t = tex_text().rstrip()
    assert t.endswith(NEXT), "the last words are not Chapter 62's question"
    assert t.count(GUIDE) == 2, "the questions are not in the guide and the opening"
    return re.findall(r"“([^”]*)”", t.replace(GUIDE, ""))


def check_text(df: pd.DataFrame) -> None:
    ids = set(df["id"])
    used, n = set(), 0
    for q in text_quotations():
        n += 1
        used.add(q)
        if q in PRINTED:
            assert f"'{q}'" in version(PRINTED[q]), q
            continue
        assert q in TRANSLATIONS, f"not listed: “{q}”"
        for rid in TRANSLATIONS[q]:
            assert rid in ids and rid in KEYWORDS, rid
    stale = (set(TRANSLATIONS) | set(PRINTED)) - used
    assert not stale, f"listed but not in the text: {sorted(stale)}"
    for rid, words in KEYWORDS.items():
        for w in words:
            assert w in quotes()[rid], f"{rid}: {w!r} not in the quotation"
    assert set(KEYWORDS) == {r for rs in TRANSLATIONS.values() for r in rs}
    for q in used:
        assert len(q.replace(" ", "")) <= 12, f"a long quotation: “{q}”"
    t = tex_text()
    assert not re.findall(r"《[^》]*》", t)
    for para in t.split("\n"):
        assert len(re.findall(r"“[^”]*”", para)) <= 2, para[:60]
    print(f"ok {n} quotations of the text found in the snapshots or the versions ({len(used)} distinct)")


# ---------------------------------------------------------------------------------------------------
# 3. Numbers: said() and the parts of the text it does not read
AMOUNT = re.compile(r"(\d[\d,]*(?:\.\d+)?)")
# what is not a number of the story: labels, citations, cross-references, the key equations (models() reads them), the
# sub- and superscripts of the math, the name of M2, the numbers of the parts of an example
MASKS = [re.compile(r"\\begin\{keyeq\}.*?\\end\{keyeq\}", re.DOTALL),
         re.compile(r"\\(?:label|cite|chref|secref|figref|tabref|exref|eqref|ref|nameref|url|fig)\{[^}]*\}"),
         re.compile(r"_\{[^}]*\}|_\d"),
         re.compile(r"\^\{[^}]*\}|\^\d"),
         re.compile(r"\{(?:fig|tab):[^}]*\}"),
         re.compile(r"(?<![A-Za-z0-9])M2(?![0-9])"),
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


N_ARITHMETIC = 0


def arithmetic() -> None:
    """Every chain a = b (or a ≈ b, a < b, a > b) of the text's inline math whose parts are plain arithmetic holds, to the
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
    assert n >= N_ARITHMETIC, n
    print(f"ok {n} equalities and inequalities of plain arithmetic in the text")


# ---------------------------------------------------------------------------------------------------
# The first-generation model (Obstfeld 1994, section 1.2): M/P = A exp(−ηi), i = i^f + ė/e, P = e, M = C + e f,
# Ċ/C = γ; the shadow rate ln ẽ = η(i^f + γ) + ln C (A = 1). The example of the text (the book's setting):
A, EBAR, IF, ETA, GAMMA, OMEGA0 = 1.0, 1.0, 0.05, 0.5, 0.20, 0.5
EQ_MONEY = ("\\frac{M_t}{P_t}=A\\exp(-\\eta\\, i_t),\\qquad i_t=i^{f}+\\frac{\\dot e_t}{e_t},\\qquad P_t=e_t ."
            "\\label{eq:em-money}")
EQ_RESERVES = ("M_t=C_t+e_t f_t,\\qquad \\frac{\\dot C_t}{C_t}=\\gamma,\\qquad \\frac{\\dot f_t}{f_t}=-\\frac{1-\\omega_t}"
               "{\\omega_t}\\,\\gamma\\quad(e_t=\\bar e) .\\label{eq:em-reserves}")
EQ_SHADOW = "\\ln\\tilde e_t=\\eta\\,(i^{f}+\\gamma)+\\ln C_t .\\label{eq:em-shadow}"
EQ_ATTACK = ("\\hat T-T_{\\mathrm a}=\\eta,\\qquad \\bar e\\, f(T_{\\mathrm a}^{-})=\\bar M\\,\\bigl[1-\\exp(-\\eta\\gamma)"
             "\\bigr] .\\label{eq:em-attack}")


def demand(i: float, eta: float = ETA) -> float:
    """Real money demand A exp(−ηi), eq. (4)."""
    return A * math.exp(-eta * i)


def mbar(eta: float = ETA) -> float:
    """The money stock while the peg holds: ē A exp(−η i^f)."""
    return EBAR * demand(IF, eta)


def credit(t: float, eta: float = ETA, gamma: float = GAMMA) -> float:
    """Domestic credit, (1 − ω_0) M̄ at t = 0, growing at γ (eq. 7)."""
    return (1 - OMEGA0) * mbar(eta) * math.exp(gamma * t)


def shadow(t: float, eta: float = ETA, gamma: float = GAMMA) -> float:
    """The shadow floating rate, eq. (9) with A = 1."""
    return math.exp(eta * (IF + gamma) + math.log(credit(t, eta, gamma)))


@lru_cache(maxsize=None)
def t_hat(eta: float = ETA, gamma: float = GAMMA) -> float:
    """The day the reserves would run out without an attack: C reaches M̄ (brentq)."""
    return brentq(lambda t: credit(t, eta, gamma) - mbar(eta), 0, 100, xtol=1e-14)


@lru_cache(maxsize=None)
def t_attack(eta: float = ETA, gamma: float = GAMMA) -> float:
    """The day of the attack: the shadow rate reaches the peg (brentq)."""
    return brentq(lambda t: shadow(t, eta, gamma) - EBAR, 0, 100, xtol=1e-14)


def reserve_share(t: float, attack: bool) -> float:
    """Reserves as a share of money, per cent: (M̄ − C)/M̄ while the peg holds; zero after the attack (or after T̂)."""
    end = t_attack() if attack else t_hat()
    return 100 * (mbar() - credit(t)) / mbar() if t < end else 0.0


def first_generation() -> None:
    t = tex_text()
    for eq in (EQ_MONEY, EQ_RESERVES, EQ_SHADOW, EQ_ATTACK):
        assert "\\begin{keyeq}\n" + eq + "\n\\end{keyeq}" in t, eq[:40]
    has("ob_eq4", "(4) M_t/P_t = Ae^(−ηi_t)")
    has("ob_eq5img", "(5) i_t = i* + Ė_t/E_t")
    has("ob_ppp1", "identify the price level P with the exchange rate E")
    has("ob_eq6", "(6) M_t = C_t + Ef_t")
    has("ob_eq7img", "(7) Ċ_t/C_t = γ.")
    has("ob_eq8", "(8) ḟ_t/f_t = −((1 − ω_t)/ω_t)γ < 0.")
    has("ob_eq9", "(9) log Ẽ_t = η(i* + γ) + log C_t.")
    has("ob_mbar", "M̄ = ĒAe^(−ηi*)")
    h = 1e-6
    for eta, gamma in ((ETA, GAMMA), (1.0, 0.1), (0.2, 0.3)):
        # eq. (8): with e = ē, f = (M̄ − C)/ē, so ḟ/f = −(1 − ω)/ω · γ with ω = e f/M̄
        for s in (0.5, 1.5):
            f0 = (mbar(eta) - credit(s, eta, gamma)) / EBAR
            f1 = (mbar(eta) - credit(s + h, eta, gamma)) / EBAR
            w = EBAR * f0 / mbar(eta)
            assert abs((f1 - f0) / h / f0 + (1 - w) / w * gamma) < 1e-4
        # eq. (9): the floating rate grows at γ, and with M = C, P = e, i = i^f + γ the money market clears
        for s in (4.0, 6.0):
            g = (math.log(shadow(s + h, eta, gamma)) - math.log(shadow(s, eta, gamma))) / h
            assert abs(g - gamma) < 1e-6
            assert abs(credit(s, eta, gamma) / shadow(s, eta, gamma) - demand(IF + g, eta)) < 1e-6
        # eq:em-attack: T̂ − T_a = η, and the reserves bought at T_a are M̄[1 − exp(−ηγ)]
        ta, th = t_attack(eta, gamma), t_hat(eta, gamma)
        assert abs((th - ta) - eta) < 1e-9 and ta < th
        bought = mbar(eta) - credit(ta, eta, gamma)
        assert abs(bought - mbar(eta) * (1 - math.exp(-eta * gamma))) < 1e-12 and bought > 0
        # after the attack the money demand at ē and i^f + γ is exactly the remaining credit
        assert abs(EBAR * demand(IF + gamma, eta) - credit(ta, eta, gamma)) < 1e-12
    # “Obstfeld 说，η越大，攻击越早”; η = 0: the reserves run out only at T̂
    assert t_attack(0.6) < t_attack(ETA) < t_attack(0.4)
    assert abs(t_attack(1e-12) - t_hat(1e-12)) < 1e-9
    print("ok the first-generation model: eqs. (8) and (9), the day of the attack and the reserves bought")


# Krugman (1999): q = {Y[1 − (1−α)(1−μ)] − (1−μ)I}/X, W = αY − D − qF, I ≤ (1+λ)W; the example of the text:
KY, KALPHA, KMU, KX, KLAM, KD, KF, IMAX = 100.0, 0.4, 0.3, 30.0, 2.0, 0.0, 25.0, 40.0
EQ_Q = "q=\\frac{Y\\,[1-(1-\\alpha)(1-\\mu)]-(1-\\mu)\\,I}{X} .\\label{eq:em-q}"
EQ_BALANCE = ("I\\le(1+\\lambda)\\,W,\\qquad W=\\alpha Y-D-qF,\\qquad \\frac{dI_f}{dI}=\\frac{(1+\\lambda)(1-\\mu)F}{X} ."
              "\\label{eq:em-balance}")


def q_of(i: float) -> float:
    """The real exchange rate that clears the market for the domestic good (brentq on the market's excess supply:
    Y = (1−μ)[(1−α)Y + I] + qX)."""
    return brentq(lambda q: KY - (1 - KMU) * ((1 - KALPHA) * KY + i) - q * KX, -100, 100, xtol=1e-13)


def wealth(i: float, f: float = KF) -> float:
    return KALPHA * KY - KD - q_of(i) * f


def financed(i: float, f: float = KF, lam_: float = KLAM) -> float:
    """The investment the entrepreneurs can finance when lenders expect investment i: (1 + λ)W."""
    return (1 + lam_) * wealth(i, f)


def slope(f: float = KF, lam_: float = KLAM) -> float:
    """Krugman's eq. (10)."""
    return (1 + lam_) * (1 - KMU) * f / KX


def actual(i: float, f: float = KF) -> float:
    """The investment that takes place when lenders expect i: what can be financed, between 0 and IMAX."""
    return min(IMAX, max(0.0, financed(i, f)))


def kr_equilibria(f: float = KF, lam_: float = KLAM) -> list[float]:
    """The fixed points of actual(): the corners and the crossing of financed() with the 45° line (brentq)."""
    out = []
    if financed(0.0, f, lam_) <= 0:
        out.append(0.0)
    if financed(IMAX, f, lam_) >= IMAX:
        out.append(IMAX)
    g = lambda i: financed(i, f, lam_) - i                              # noqa: E731
    if g(0.0) * g(IMAX) < 0:
        out.append(brentq(g, 0.0, IMAX, xtol=1e-13))
    return sorted(out)


def eq13() -> float:
    """Krugman's eq. (13): the slope when the real exchange rate is held and output adjusts."""
    return (1 + KLAM) * KALPHA * (1 - KMU) / (1 - (1 - KALPHA) * (1 - KMU))


@lru_cache(maxsize=None)
def lam_star() -> float:
    """The leverage at which the slope of eq. (10) reaches one (brentq)."""
    return brentq(lambda l_: slope(KF, l_) - 1, 0.0, 10.0, xtol=1e-13)


@lru_cache(maxsize=None)
def lam_high() -> float:
    """The leverage at which the entrepreneurs of H can just finance IMAX (brentq): below it H is no equilibrium."""
    return brentq(lambda l_: financed(IMAX, KF, l_) - IMAX, 0.0, 10.0, xtol=1e-13)


def third_generation() -> None:
    t = tex_text()
    for eq in (EQ_Q, EQ_BALANCE):
        assert "\\begin{keyeq}\n" + eq + "\n\\end{keyeq}" in t, eq[:40]
    has("kr_eq3", "p_t = {y_t [1 − (1 − α)(1 − µ)] − (1 − µ)I_t} / X (3)")
    has("kr_eq4", "I_t ≤ (1 + λ)W_t (4)")
    has("kr_eq8", "W_t = αy − D − pF (8)")
    has("kr_eq10", "dI_f/dI = (1 + λ)(1 − µ)F / X (10)")
    has("kr_eq13", "dI_f/dI = (1 + λ)α(1 − µ) / [1 − (1 − α)(1 − µ)] (13)")
    has("kr_cobb", "K_t^α L_t^(1−α)")
    # eq. (3) from market clearing, and eq. (10) as the derivative of (1 + λ)W
    for i in (0.0, 10.0, 40.0):
        assert abs(q_of(i) - (KY * (1 - (1 - KALPHA) * (1 - KMU)) - (1 - KMU) * i) / KX) < 1e-10
        h = 1e-4
        assert abs((financed(i + h) - financed(i - h)) / (2 * h) - slope()) < 1e-6
        # the text's linear forms
        assert abs(q_of(i) - (58 - 0.7 * i) / 30) < 1e-10 and abs(financed(i) - (1.75 * i - 25)) < 1e-9
    # “投资越多，q越低”
    assert q_of(40.0) < q_of(0.0)
    # eq. (13): with q held at its level, output moves with investment; dI_f/dI is (1 + λ)α dY/dI
    q0 = q_of(IMAX)
    y_of = lambda i: (q0 * KX + (1 - KMU) * i) / (1 - (1 - KALPHA) * (1 - KMU))    # noqa: E731
    w_of = lambda i: KALPHA * y_of(i) - KD - q0 * KF                                # noqa: E731
    assert abs((1 + KLAM) * (w_of(IMAX) - w_of(IMAX - 1)) - eq13()) < 1e-9
    assert abs(y_of(IMAX) - KY) < 1e-9
    # the equilibria: three with F = 25 (the middle one unstable: the slope is above one), one with F = 10
    eq = kr_equilibria()
    assert len(eq) == 3 and eq[0] == 0 and eq[2] == IMAX and abs(eq[1] - 100 / 3) < 1e-9
    assert slope() > 1 and kr_equilibria(10.0) == [IMAX] and slope(10.0) < 1
    # the slope reaches one at λ* = X/[(1−μ)F] − 1
    assert abs(lam_star() - (KX / ((1 - KMU) * KF) - 1)) < 1e-12
    print("ok Krugman's model: eqs. (3), (10) and (13), the three equilibria and the leverage threshold")


def australia(share: float = 0.44, dep: float = 0.20) -> dict:
    """A depreciation of the Australian dollar by dep against the US dollar, with share of the external debt in
    Australian dollars: the rise of the debt in foreign currency in A$, the change of all the debt in A$ and in US$."""
    up = 1 / (1 - dep) - 1
    return {"foreign": 100 * up, "aud": 100 * (share + (1 - share) * (1 + up) - 1),
            "usd": 100 * (share * (1 - dep) + (1 - share) - 1)}


def argentina_debt(drop: float = 0.70) -> float:
    """How many times more pesos a dollar of debt costs when the peso loses drop of its dollar value."""
    return 1 / (1 - drop) - 1


# ---------------------------------------------------------------------------------------------------
# The text, section by section
def guide(F, Y, Q):
    said("推导第一代货币危机模型（克鲁格曼 1979，按 Obstfeld 1994 的写法），与第二代对照，并用克鲁格曼 1999 年的资产负债表模型"
         "说明第三代", F["kr_ref1979"][0], OB94, KR99)
    said("分析墨西哥（1994）、亚洲（1997）、俄罗斯（1998）与阿根廷（2001）的危机，完整复盘俄罗斯 1998 年",
         1994, 1997, 1998, 2001, 1998)
    said("解释“原罪”（Eichengreen 与 Hausmann 1999）", EH99)
    assert "\\guidequestion{" + GUIDE in tex_text()
    assert ch60.NEXT == GUIDE


def opening(F, Y, Q):
    said("1997 年 7 月 2 日是星期三", 1997, 7, 2)
    assert datetime.date(1997, 7, 2).weekday() == 2
    noted("b98_c_jul2", "2nd July 1997")
    has("b98_c_jul2", "Floating of the Thai baht")
    b0, b1 = rate("th", "1997-07-01"), rate("th", "1997-07-02")
    said("前一天 1 美元合 24.5 泰铢，这一天合 30.2 泰铢", 1, b0, b1)
    said("一天之内，泰铢的美元价值少了约 19\\%（本书的计算）", fall(b0, b1))
    said("到这一年年底，泰铢对美元的价值跌去约 45\\%", F["b98_45"][0])
    has("b98_45", "by the end of the year")
    s = F["b98_slump"]
    said("1997 年初泰国的出口持续低迷，1996 年占 GDP 8\\% 的经常账户逆差", s[0], s[2], s[1])
    has("b98_forced", "by early July")
    said("到 7 月初，当局只得让泰铢浮动", 7)
    t = F["rs_t5_th"]
    has("rs_t5_title", "Table 5. Debt to Foreign Banks and Foreign Exchange Reserves")
    noted("rs_t5_th", "Mid-1997")
    said("按 Radelet 与萨克斯（Jeffrey D. Sachs，1954 年生）的表 5，1997 年年中泰国欠外国银行的短期债务是 456 亿美元",
         1954, 5, 1997, 10 * t[0])
    said("泰国的外汇储备是 314 亿美元", 10 * t[1])
    f = F["rs_t1_flows"]
    assert f[0] == 5 == F["rs_swing"][2]
    said("1996 年是 930 亿美元，1997 年变成净流出约 121 亿美元", f[4], 10 * f[3], f[5], 10 * f[6])
    w = F["rs_swing"]
    said("这 1,050 亿美元的逆转，约为五国危机前美元 GDP 的 11\\%", 10 * w[0], w[1])
    g = F["b98_swing"]
    said("1996 年到 1997 年下半年，流向亚洲的资本从年率近 1,000 亿美元的流入", g[0], g[1], 10 * g[2])
    has("b98_swing", "second half of 1997", "outflows of about the same size")
    said("泰国欠外国银行的短期债务（下文简称短期外债）是储备的 1.5 倍", t[2])
    said("1994 年底的墨西哥，这个比率是 5.2", 1994, F["rs_t5_mx"][2])
    said("\\chref{ch:euro}讲过，在 Obstfeld 解释 1992 年欧洲汇率危机的模型里", 1992)
    say("问题由此而来：" + GUIDE)


def world(F, Y, Q):
    said("1980 年代的债务危机以后", 1980)
    f = F["rs_t1_flows"]
    said("五国的私人资本净流入从 1994 年的 405 亿美元涨到 1996 年的 930 亿美元", f[2], 10 * f[1], f[4], 10 * f[3])
    said("国际清算银行 1995 年说", 1995)
    assert "June 1995" in version("bis95_61")
    hk = F["hk_hist"]
    said("1982—1983 年中英两国就香港前途的谈判", hk[0], 1900 + hk[1])
    o = F["hk_oct83"]
    said("政府在 1983 年 10 月 17 日建立了联系汇率", o[1], 10, o[0])
    has("hk_oct83", "17 October 1983")
    tg = F["hk_target"]
    said("约 7.80 港元兑 1 美元", tg[0], tg[1])
    said("危机以前宽约 12\\%—13\\%", *F["b95_band"])
    rb = F["b98_rupiah_band"]
    noted("b98_rupiah_band", "11th July 1997")
    said("1997 年 7 月把带宽从 8\\% 放宽到 12\\%", 1997, 7, rb[0], rb[1])
    said("俄罗斯 1997 年把卢布限制在 1 美元合 5 到 6 卢布的窄带里", Y["co_band"], 1, *F["co_band"])
    m = F["kr_miracle"]
    said("克鲁格曼（Paul Krugman，1953 年生）1999 年说，直到 1997 年夏天，许多人还在附和世界银行 1993 年那份报告的结论",
         1953, KR99, m[0], m[1])
    has("kr_miracle", "summer of 1997", "The East Asian Miracle (1993)")


def first_text(F, Y, Q):
    said("最早的货币危机模型来自克鲁格曼 1979 年的论文", F["kr_ref1979"][0])
    said("Obstfeld 1994 年说，克鲁格曼设想", OB94)
    said("下面按 Obstfeld 文中第 1.2 节的写法讲", F["ob_sec12"][0])
    said("$\\eta>0$是货币需求对利率的敏感度", 0)
    has("ob_eta", "is positive")
    said("外国物价定为 1", 1)
    has("ob_ppp1", "normalized at unity")
    said("即 1 单位外币合多少本币", 1)
    has("ob_exrate", "the price of foreign currency in terms of domestic currency")
    said("以不变的速度$\\gamma>0$增长", F["ob_eq7"][0])
    said("取$A=1$，影子汇率是", F["ob_norm"][0])
    said("预期贬值率从 0 升到$\\gamma$", F["ob_rises_img"][0])
    said("$\\eta=0$时储备要到$\\hat T$才归零", F["ob_eta0"][0])
    has("ob_bigger", "the bigger is η the earlier the date of attack")


def example_first(F):
    said("设$A=1$，$\\bar e=1$，$i^{f}=5\\%$，$\\eta=0.5$，国内信贷每年增长$\\gamma=20\\%$", A, EBAR, 100 * IF, ETA,
         100 * GAMMA)
    assert OMEGA0 == 0.5
    say("开始时储备占货币的一半（本书的设定）")
    said("$\\bar M=\\exp(-\\eta i^{f})$，略小于 1", 1)
    assert 0.95 < mbar() < 1
    said("国内信贷从$\\bar M/2$长到$\\bar M$", 2)
    said("要$\\hat T=\\ln 2/0.2=3.47$年（本书的计算）", 2, GAMMA, t_hat())
    assert abs(t_hat() - math.log(2) / GAMMA) < 1e-12
    said("得$T_{\\mathrm a}=2.97$年（本书的计算）", t_attack())
    assert abs(t_hat() - t_attack() - ETA) < 1e-9 and ETA == 0.5
    say("它比$\\hat T$早半年，正是$\\eta$（本书的计算）")
    b = 1 - math.exp(-ETA * GAMMA)
    said("被买走的储备是货币量的$1-\\exp(-\\eta\\gamma)$，即 9.5\\%（本书的计算）", 1, 100 * b)
    said("这约为开始时储备的 19\\%（本书的计算）", 100 * (mbar() - credit(t_attack())) / (OMEGA0 * mbar()))
    said("利率从 5\\% 跳到 25\\%，实际货币需求恰好减少 9.5\\%（本书的计算）", 100 * IF, 100 * (IF + GAMMA),
         100 * (1 - demand(IF + GAMMA) / demand(IF)))
    # the self-check: η from 0.5 to 1
    said("若$\\eta$从 0.5 提到 1", ETA, 1)
    assert t_attack(1.0) < t_attack(ETA) and 1 - math.exp(-1.0 * GAMMA) > b
    said("被买走的储备是货币量的$1-\\exp(-\\eta\\gamma)$，$\\eta$越大越多", 1)
    say("$T_{\\mathrm a}=\\hat T-\\eta$，$\\eta$越大越早")


def asia_debate(F, Y, Q):
    said("东亚经济一代人以来非常成功，1997 年的危机又基本没有被预料到", F["rs_unanticipated"][0])
    has("rs_successful", "for a generation")


def krugman_text(F, Y, Q):
    k = F["kr_third"]
    said("要理解 1997—1998 年新兴市场危机的数目与性质", k[0], 1900 + k[1])
    assert F["kr_two"] == [2]
    t = F["kr_thailand"]
    said("逼着泰国从 1996 年约占 GDP 10\\% 的经常账户逆差，转为 1998 年 8\\% 的盈余", t[1], t[0], t[3], t[2])
    said("这可能是 1920 年代那场转移问题之争", F["kr_transfer"][0])
    said("投资至多是财富的$1+\\lambda$倍", 1)
    # eq. (3) from the market for the domestic good, and the slope (10) as (1 + λ) times dW/dI (the book's derivation)
    said("工人的收入是产出的$1-\\alpha$", 1)
    said("本国产品的供求相等就是$Y=(1-\\mu)I+(1-\\mu)(1-\\alpha)Y+qX$", 1, 1, 1)
    said("投资每多 1，$q$就低$(1-\\mu)/X$，财富就多$(1-\\mu)F/X$（本书的推导）", 1, 1, 1)
    for i in (0.0, 10.0, 40.0):
        assert abs(KY - ((1 - KMU) * i + (1 - KMU) * (1 - KALPHA) * KY + q_of(i) * KX)) < 1e-9
        assert abs(q_of(i) - q_of(i + 1) - (1 - KMU) / KX) < 1e-9
        assert abs(wealth(i + 1) - wealth(i) - (1 - KMU) * KF / KX) < 1e-9
    said("这个斜率小于 1 时", F["kr_less1"][0])
    has("kr_less1", "is less than 1")
    said("斜率大于 1 时可能有多重均衡", 1)
    said("可它们到 1990 年以后才开始大量借外币", F["kr_after1990"][0])


def example_third(F):
    said("设$Y=100$，$\\alpha=0.4$，$\\mu=0.3$，$X=30$，$\\lambda=2$，$D=0$，$F=25$；不受资金约束时，投资做到 40 为止",
         KY, KALPHA, KMU, KX, KLAM, KD, KF, IMAX)
    said("斜率是 1.75，大于 1（本书的计算）", slope(), 1)
    said("$q=(58-0.7I)/30$，$I_f=3W=1.75I-25$（本书的推导）", KY * (1 - (1 - KALPHA) * (1 - KMU)), 1 - KMU, KX,
         1 + KLAM, slope(), financed(0.0))
    said("$I=40$时$I_f=45$，资金约束不起作用", IMAX, financed(IMAX))
    assert financed(IMAX) > IMAX
    said("$I_f(0)<0$，没有人能借到钱，$I=0$是 L", 0, 0, 0)
    assert financed(0.0) < 0
    mid = kr_equilibria()[1]
    said("中间的均衡在$I=100/3$（\\figref{fig:em_model}(b)），用 brentq 求得", 100, 3)
    assert abs(mid - 100 / 3) < 1e-9
    said("$q$从 1.00 升到 1.93，外国产品贵了 93\\%", q_of(IMAX), q_of(0.0), 100 * (q_of(0.0) / q_of(IMAX) - 1))
    said("企业家的财富从 15 变成$-8.3$，资不抵债", wealth(IMAX), wealth(0.0))
    assert wealth(0.0) < 0 < wealth(IMAX)
    said("（4）若$F$只有 10 呢？", 10.0)
    said("斜率是 0.70，$I_f(0)=62$已超过 40，只剩 H", slope(10.0), 0, financed(0.0, 10.0), IMAX)
    # the self-check: the leverage at which a crisis becomes possible. Two conditions: the slope above one, and H
    # financeable, (1 + λ)W(IMAX) ≥ IMAX; with W(0) < 0 the second is the tighter (λ ≥ 5/3)
    said("斜率$(1+\\lambda)(1-\\mu)F/X$要大于 1，即$1+\\lambda>30/17.5$，$\\lambda>0.71$", 1, 1, 1, 1, KX,
         (1 - KMU) * KF, lam_star())
    say("两个条件都要满足。斜率")
    said("H 里企业家的财富是 15，还要借得到 40，即$(1+\\lambda)\\times 15\\ge 40$，$\\lambda\\ge 5/3\\approx 1.67$",
         wealth(IMAX), IMAX, 1, wealth(IMAX), IMAX, 5, 3, lam_high())
    assert abs(lam_high() - 5 / 3) < 1e-9 and lam_high() > lam_star() and wealth(0.0) < 0
    said("所以$\\lambda$至少要约 1.67；$\\lambda$在 0.71 与 1.67 之间时，H 借不到 40，只剩 L（本书的计算）", lam_high(),
         lam_star(), lam_high(), IMAX)
    for l_ in (lam_star() + 0.01, 1.0, 1.5, lam_high() - 0.01):
        assert slope(KF, l_) > 1 and kr_equilibria(KF, l_) == [0.0], l_       # only L
    for l_ in (lam_high() + 0.01, 2.0, 3.0):
        assert len(kr_equilibria(KF, l_)) == 3, l_                            # L, the middle one and H


def mexico(F, Y, Q):
    said("\\chref{ch:latamdebt}讲过 1982 年的墨西哥危机。1994 年的危机分两步", 1982, 1994)
    said("国际清算银行说，1994 年 3 月一位总统候选人遇刺", F["b95_march"][0], 3)
    has("b95_march", "in March 1994")
    p = F["b95_8pct"]
    said("到 3 月底，比索比 1993 年底低了约 8\\%", 3, p[2], p[1])
    has("b95_8pct", "By late March 1994")
    t = F["b95_21bn"]
    said("到 1994 年底，银行体系以外持有的 tesobonos 约 210 亿美元，一年前还不到 20 亿美元", Y["b95_21bn"], 10 * t[0],
         10 * t[1])
    has("b95_21bn", "By the end of the year")
    said("其中非居民持有 170 多亿美元", 10 * F["b95_17bn"][0])
    mx = F["rs_t5_mx"]
    said("按 Radelet 与萨克斯的表 5，1994 年底墨西哥的短期外债是 332 亿美元，储备只有 64 亿美元", 5, 1994, 10 * mx[0],
         10 * mx[1])
    has("rs_t5_mx", "Mexico End 1994")
    d = F["b95_dec20"]
    said("12 月 20 日，当局调整汇率带，实际把下限贬了 13\\%", 12, d[0], d[2])
    assert F["b95_float"] == [2]
    m0, m1 = rate("mx", "1994-12-19"), rate("mx", "1994-12-22")
    said("按日平均，1 美元 12 月 19 日合 3.5 比索，22 日合 4.9 比索", 1, 12, 19, m0, 22, m1)
    lo, day_ = max_fall("mx", "1994-12-19")
    assert day_ == pd.Timestamp("1995-11-09")
    said("到 1995 年 11 月 9 日（\\figref{fig:em_fx}(a)），比索的美元价值比 12 月 19 日少了 57\\%（本书的计算）", 1995, 11, 9, 12, 19, lo)
    s = F["b95_7bn"]
    said("1994 年 12 月底到 1995 年 4 月底，非居民持有的 tesobonos 兑付了 70 多亿美元", s[0], 12, s[1], 4, 10 * s[2])
    has("b95_7bn", "the end of December 1994 and the end of April 1995")
    said("货币市场利率到 5 月中仍略高于 50\\%", 5, F["b95_50"][0])
    has("b95_50", "by mid-May")
    n = F["b95_npl"]
    said("一种估计说，1995 年 4 月的坏账占全部贷款的 15\\%", n[0], 4, n[1])
    has("b95_npl", "April 1995")
    said("这一次与 1980 年代初的债务危机很不一样", 1980)
    has("b95_unlike", "the early 1980s")
    said("到头来约 12\\%—13\\% 的带宽仍不足以让实际汇率向下调整", *F["b95_band"])
    said("萨克斯、Tornell 与 Velasco 1996 年比较了 20 个新兴市场", STV96, F["stv_twenty"][0])
    sf = F["stv_found"]
    said("1994 年以前银行贷款大增的国家，1995 年的危机指数都偏高", sf[0], sf[1])
    assert F["stv_seventy"] == [3, 70] and F["stv_three"] == [3]
    say("这三个变量解释了危机指数差异的将近七成")
    said("秘鲁的 M2 只有储备的 1.4 倍，墨西哥是 9.1 倍", *F["stv_peru_m2"])


def asia(F, Y, Q):
    said("7 月 2 日泰铢浮动以后，压力扩散到", 7, 2)
    has("b98_c_jul2", "Pressure spreads to the Philippine peso, Malaysian ringgit and Indonesian rupiah")
    said("8 月 14 日印度尼西亚盾浮动", 8, 14)
    noted("b98_c_aug14", "14th August 1997")
    o = F["b98_c_oct"]
    noted("b98_c_oct", "20th-23rd October 1997")
    said("10 月 20—23 日香港金融动荡，恒生指数三天跌了 23\\%", 10, 20, 23, o[0])
    assert o[1] == 3
    nv = F["b98_c_nov20"]
    noted("b98_c_nov20", "20th November 1997")
    said("11 月 20 日，韩元每日波动的幅度放宽到上下 10\\%", 11, 20, nv[1])
    said("12 月 16 日韩元浮动", 12, 16)
    noted("b98_c_dec16", "16th December 1997")
    assert F["b98_corr"] == [3]
    say("危机以前，三国股市每周的涨跌就与泰国相关")
    said("\\chref{ch:periphery}讲过，1890 年拉美各国一起受害", 1890)
    T = {c: F[f"rs_t5_{c}"] for c in ("kr", "id", "th", "my", "ph", "mx")}
    for c, (debt, res, ratio) in T.items():
        assert abs(debt / res - ratio) <= 0.05 + 1e-9, c                  # the table's ratio is its two columns'
        noted(f"rs_t5_{c}", "Mid-1997" if c != "mx" else "Table 5")
    said("1997 年年中，韩国、印度尼西亚与泰国的短期外债分别是储备的 2.1、1.7 与 1.5 倍", 1997, T["kr"][2], T["id"][2],
         T["th"][2])
    said("马来西亚与菲律宾是 0.6 与 0.8 倍", T["my"][2], T["ph"][2])
    L = {c: max_fall(c, "1997-06-30")[0] for c in ("kr", "id", "th", "my", "ph")}
    hi, lo = [L[c] for c in ("kr", "id", "th")], [L[c] for c in ("my", "ph")]
    said("从 1997 年 6 月 30 日起的一年里（\\figref{fig:em_fx}(b)），前三国货币的美元价值最多跌去 55\\%—84\\%（本书的计算）", 1997, 6, 30, min(hi),
         max(hi))
    said("后两国跌去 42\\%—47\\%（本书的计算）", min(lo), max(lo))
    assert min(hi) > max(lo) and min(T[c][2] for c in ("kr", "id", "th")) > 1 > max(T[c][2] for c in ("my", "ph"))


def korea(F, Y, Q):
    said("韩国的工业产能在 1990 年代中期大规模扩张", F["b98_kr_buildup"][0])
    has("b98_kr_buildup", "in the mid-1990s")
    said("大企业集团的债务与股本之比接近 500\\%", F["b98_kr_500"][0])
    c = F["b98_kr_ca5"]
    said("1996 年出口收入下滑，经常账户逆差扩大到 GDP 的近 5\\%", c[1], c[0])
    h = F["rs_hanbo"]
    said("1997 年 1 月韩宝钢铁破产，留下 58 亿美元债务", Y["rs_hanbo"], 1, 10 * h[0])
    has("rs_hanbo", "declared bankruptcy in January")
    said("韩元 1995 年以来也一直在贬值", F["b98_kr_modest"][0])
    said("到 11 月下旬，韩国似乎站在对短期外债违约的边缘", 11)
    has("b98_kr_brink", "By late November")
    k0, k1 = rate("kr", "1997-06-30"), rate("kr", "1997-12-23")
    said("按日平均，1 美元 6 月 30 日合 890 韩元，12 月 23 日合 1,960 韩元", 1, 6, 30, k0, 12, 23, k1)
    assert series("kr")["1997"].idxmax() == pd.Timestamp("1997-12-23")
    d = F["b98_c_dec4"]
    noted("b98_c_dec4", "4th December 1997")
    said("12 月 4 日，基金组织批准了创纪录的 210 亿美元备用信贷，当即拨付 56 亿美元", 12, 4, 10 * d[0], 10 * d[2])
    j = F["b98_c_jan29"]
    noted("b98_c_jan29", "29th January 1998")
    said("1998 年 1 月 29 日，韩国与外国债权人达成协议，把 240 亿美元的短期债务", 1998, 1, 29, 10 * j[0])
    r = F["b98_kr_rates"]
    said("利率从 1997 年底推到的 30\\% 左右回落", r[1], r[0])
    said("1998 年初制造业产量减少 10\\%，失业率升到 6.5\\%，通胀接近 10\\%", F["b98_kr_mounted"][0], *F["b98_kr_costs"],
         F["b98_kr_costs2"][0])
    kr = F["rs_t5_kr"]
    said("按 Radelet 与萨克斯的表 5，1997 年年中韩国的短期外债是 702 亿美元，储备是 341 亿美元", 5, 1997, 10 * kr[0],
         10 * kr[1])


def russia(F, Y, Q):
    said("\\chref{ch:intro}讲过，1998 年俄罗斯宣布不再偿付本国的卢布国债", 1998)
    assert F["co_six"] == [6]
    say("经过六年的改革（\\chref{ch:transition}），1997 年")
    said("1997 年看起来像是走向经济稳定的转折点", F["co_turning"][0])
    i = F["co_inflation"]
    said("通胀从 1995 年的 131\\% 降到 1996 年的 22\\%、1997 年的 11\\%", i[1], i[0], i[3], i[2], i[5], i[4])
    said("卢布被限制在 1 美元合 5 到 6 卢布的窄带里", 1, *F["co_band"])
    said("石油卖到每桶 23 美元", F["co_oil23"][0])
    p = F["co_paris"]
    said("1997 年 9 月，俄罗斯重新安排了 600 多亿美元苏联旧债的偿还", p[0], 9, 10 * p[1])
    has("co_paris", "In September 1997", "over $60 billion")
    lo = F["co_london"]
    said("它又与伦敦俱乐部签了 330 亿美元、分 23 年偿还的协议", 10 * lo[1], lo[0])
    has("co_london", "a month later")
    said("到 1997 年底，短期国债（GKO）市场约 30\\% 由非居民持有", 1997, F["co_gko30"][0])
    has("co_gko30", "By late 1997")
    b = F["co_banks17"]
    said("俄罗斯各家银行的外国负债从 1994 年占资产的 7\\% 升到 1997 年的 17\\%", b[1], b[0], b[3], b[2])
    has("co_banks17", "Russian banks began borrowing")
    w = F["co_wages"]
    said("实际工资平均不到 1991 年的一半，只有约 40\\% 的劳动者", w[0], w[1])
    n = F["co_nov97"]
    said("1997 年 11 月，亚洲危机以后卢布遭到攻击，中央银行守住了汇率，损失了近 60 亿美元储备", n[0], 11, 10 * n[1])
    has("co_nov97", "In November 1997")
    said("12 月起，占俄罗斯硬通货收入多达三分之二的石油与有色金属开始跌价", 12)
    has("co_oildrop", "in December 1997", "up to two-thirds")
    said("1998 年 3 月 23 日，总统突然解散了整个政府", Y["co_fired"], 3, F["co_fired"][0])
    has("co_fired", "on March 23")
    said("拖了一个月，4 月 24 日才批准", 4, F["co_duma"][0])
    has("co_duma", "on April 24 after a month of stalling")
    said("5 月初，中央银行行长在例行汇报里警告三年内会有债务危机", 5)
    noted("co_dubinin", "early May")
    assert F["co_dubinin"] == [3]
    said("税收比目标低 26\\%", F["co_poor"][0])
    m = F["co_may18"]
    said("到 5 月 18 日，国债收益率涨到 47\\%", 5, m[0], m[1])
    r = F["co_may19"]
    said("中央银行把对银行的贷款利率从 30\\% 提到 50\\%，两天里用掉 10 亿美元储备守卢布", r[0], r[1], 10 * r[3])
    assert r[2] == 2
    a = F["co_auction"]
    said("到 5 月 27 日，国债的需求塌了下去", 5, a[0])
    said("贷款利率又被提到 150\\%", F["co_lending"][0])
    said("石油这时跌到每桶 11 美元，不到一年前的一半", F["co_oil11"][0])
    assert 2 * F["co_oil11"][0] < F["co_oil23"][0]
    said("6 月中央银行又损失了 50 亿美元储备", 6, 10 * F["co_june"][0])
    m = F["co_imf"]
    said("7 月，基金组织批准再提供 112 亿美元，其中 48 亿美元立即拨付", 7, 10 * m[0], 10 * m[1])
    said("可 5 月到 8 月，约有 40 亿美元以资本外逃的形式离开了俄罗斯", 5, 8, 10 * F["co_flight"][0])
    g = F["co_71bn"]
    said("政府希望反危机计划多带来 710 亿卢布收入，杜马通过的部分只能多带来 30 亿卢布", 10 * g[0], 10 * g[1])
    a = F["co_aug13"]
    said("8 月 13 日，股票、债券与外汇市场一起崩溃，卢布债券的年收益率超过 200\\%", 8, a[0], F["co_yield"][0])
    said("从 1 月到 8 月，股市跌掉了四分之三以上", 1, 8)
    assert F["co_stock75"] == [75]
    has("co_stock75", "From January to August")
    said("8 月 17 日，政府让卢布贬值，对国内债务违约，宣布商业银行对外国债权人的支付暂停 90 天", 8, F["co_aug17"][0],
         F["co_halt"][0])
    has("co_halt", "moratorium on payment by commercial banks to foreign creditors")
    said("按国际清算银行的大事记，俄罗斯 9 月 1 日停止支撑卢布", 9, F["b99_c_sep1"][0])
    r0, r1, r2 = rate("ru", "1998-08-14"), rate("ru", "1998-09-08"), rate("ru", "1998-12-31")
    sep = series("ru")["1998-09-01":"1998-09-30"]
    assert sep.idxmax() == pd.Timestamp("1998-09-08")   # the weakest day of September
    said("按日平均，1 美元 8 月 14 日合 6.3 卢布，9 月 8 日最弱，合 20.8 卢布", 1, 8, 14, r0, 9, 8, r1)
    said("到年底是 20.7 卢布", r2)
    assert series("ru")["1998"].index.max() == pd.Timestamp("1998-12-31")
    said("全年的实际产出下降 4.9\\%", F["co_output"][0])
    assert F["co_instead"][1] == F["co_output"][0]


def argentina(F, Y, Q):
    said("\\chref{ch:hyperinflation}讲过，阿根廷 1991 年 4 月 1 日起实行可兑换，1 万奥斯特拉尔兑 1 美元", 1991, 4, 1, 1, 1)
    g = F["b02_good"]
    said("国际清算银行说，1991—1997 年阿根廷经济表现良好", g[0], 1900 + g[1])
    said("进入 2001 年时，它的经济已经衰退了很久", F["b02_recession"][0])
    c = F["b02_commodity"]
    said("1990 年代末大宗商品价格疲软，巴西 1999 年贬值", c[0], c[1])
    has("b02_commodity", "late 1990s")
    s = F["b02_swap"]
    said("2001 年 6 月，当局把约 300 亿美元到期的外债换成长期债券，有的新债利率接近 16\\%", s[1], 6, 10 * s[0], s[2])
    has("b02_swap", "in June 2001")
    said("7 月底，政府宣布零赤字计划", 7)
    has("b02_zero", "in late July")
    said("7、8 月居民开始从银行提取存款", 7, 8)
    has("b02_withdraw", "in July and August")
    said("11 月下旬，债券利差升到 3,000 个基点以上", 11, F["b02_3000"][0])
    has("b02_3000", "in late November")
    said("12 月下旬，政府暂停支付外债", 12)
    has("b02_suspend", "In late December")
    said("2002 年 1 月初，政府放弃货币局", F["b02_abandon"][0], 1)
    has("b02_abandon", "In early January 2002")
    p = F["b02_pesify"]
    assert p[0] == 1
    said("美元存款按 1 美元合 1.4 比索换算", 1, p[1])
    m = F["b02_market"]
    said("当时的市场汇率是 1 美元合约 2 比索，到 5 月超过 3 比索", 1, m[0], 5, m[1])
    has("b02_market", "by May 2002")
    a1 = rate("ar", "2002-06-26")
    lo, day_ = max_fall("ar", "2001-12-28")
    assert day_ == pd.Timestamp("2002-06-26") and series("ar")["2001"].index.max() == pd.Timestamp("2001-12-28")
    said("按日平均，6 月 26 日 1 美元合 3.9 比索，比索的美元价值比 2001 年底少了 75\\%（本书的计算）", 6, 26, 1, a1, 2001, lo)
    gd = F["b02img_gdp"]
    said("2001 年的实际 GDP 萎缩了 4.5\\%", gd[1], gd[0])
    e = F["b02_exports"]
    said("2001 年商品出口只占 GDP 的 10\\%，外债却占 55\\%", e[1], e[0], e[2])
    said("外债约为货物与服务出口的 400\\%，2000 年底短期外债约为储备的 115\\%", F["b02_400"][0], F["b02_115b"][0],
         F["b02_115"][0])
    said("货币局用的是 1844 年英格兰银行发行部的设计", 1844)
    said("阿根廷 2001 年的银行挤兑，正碰上了这个设计的边界", 2001)


def hongkong(F, Y, Q):
    said("香港的货币局在 1997—1998 年守住了", 1997, 1998)
    said("国际清算银行 1998 年说", 1998)
    assert "June 1998" in version("bis98_61") and "June 1999" in version("bis99_61")
    p = F["b99_hk_pressure"]
    said("它 1999 年又说，香港 1997 年与 1998 年多次在外汇与股票市场同时承受强大的压力", 1999, p[0], p[1])
    said("1998 年年中有人试图“双边操作”", F["b99_hk_double"][0])
    has("b99_hk_double", "in mid-1998")
    said("8 月 14 日，当局开始在股票市场干预", 8, F["b99_c_hk"][0])
    h = F["b99_hk_15bn"]
    said("这个月里，当局在股票与期货市场买入约 150 亿美元，相当于当时股市市值的 6\\%", 10 * h[0], h[1])
    has("b99_hk_15bn", "in August")
    s = F["hk_seven"]
    assert s[0] == 7
    said("1998 年 9 月 7 日，金管局推出七项技术措施，其中有兑换保证与贴现窗", F["hk_seven2"][0], 9, s[1])
    has("hk_seven", "(7 Sept)")
    has("hk_seven2", "September 1998")
    said("国际清算银行 1999 年说，香港与阿根廷 1998 年都守住了货币局", 1999, 1998)
    has("b99_boards", "last year")
    # the conditions of a currency board (the guide's last goal): the BIS on Hong Kong, and on Argentina
    said("阿根廷 2002 年没有守住，缺的是能向下调整的工资，负债又多以美元计价（本书的概括）", 2002)
    has("b98_hk_test", "strict policy commitment and a robust financial system")
    has("b99_uncomfortable", "uncomfortably high interest rates simply had to be accepted")
    has("b02_rigid", "a rather rigid labour market")
    has("b02_mismatch", "large domestic liabilities denominated in US dollars")


def sin(F, Y, Q):
    said("Eichengreen 与 Hausmann 1999 年在杰克逊霍尔的会议上", EH99)
    assert F["eh_three"] == [3]
    said("阿根廷 2002 年碰到的是同一件事", 2002)
    said("澳大利亚的贸易条件在亚洲危机中下降约 10\\%", F["eh_aus_tot"][0])
    said("澳元对美元贬值 20\\%，通胀仍低于 2\\%，经济以 4\\% 以上的速度增长", F["eh_aus_20"][0], F["eh_aus_infl"][0],
         F["eh_aus_growth"][0])
    said("约 44\\% 的外债以本币计价\\cite{eichengreen1999}。按这个比例", F["eh_aus_44"][0])
    a = australia(F["eh_aus_44"][0] / 100, F["eh_aus_20"][0] / 100)
    said("按这个比例，澳元对美元贬值 20\\%，外币债折成澳元多 25\\%（本书的计算）", F["eh_aus_20"][0], a["foreign"])
    said("全部外债的澳元价值只多约 14\\%，美元价值反而少约 9\\%（本书的计算）", a["aud"], a["usd"])
    assert a["aud"] > 0 > a["usd"]
    # the pitfall
    said("国际清算银行说，印度尼西亚盾 1998 年 1 月下旬最低时，不到危机前价值的六分之一", Y["b98_rupiah_low"], 1)
    has("b98_rupiah_low", "in late January", "less than one-sixth")
    assert 40 < F["eh_aus_44"][0] < 50                                    # “四成多”
    said("澳大利亚的外债四成多以本币计价\\cite{eichengreen1999}，20\\% 的贬值只让全部外债的澳元价值多约 14\\%（本书的计算）",
         F["eh_aus_20"][0], a["aud"])


def debate(F, Y, Q):
    said("墨西哥 1994 年 12 月遭到的是自我实现的投机攻击", F["stv_selffulfil"][0], 12)
    has("stv_selffulfil", "in late December 1994")
    said("他自己 1998 年的阐述也起了作用", F["kr_orthodoxy"][0])
    said("克鲁格曼 1996 年认为比索危机是可以预见的", F["stv_fn3"][0])
    has("stv_foreseen", "by Paul Krugman")
    c = F["kr_capitulate"]
    said("克鲁格曼 1999 年改了看法，说自己错了，Obstfeld 是对的：不假定多重均衡，就解释不了 1997—1998 年的传染", KR99,
         c[0], 1990 + c[1])
    has("kr_obstright", "I was wrong; Maury Obstfeld was right")
    said("墨西哥 1994 年底的那次挤兑", 1994)
    said("香港 1998 年接受了很高的利率", 1998)
    t = F["co_twice"]
    said("俄罗斯 1998 年 5 月两次加息，利率从 30\\% 提到 150\\%，8 月仍然违约", t[2], 5, t[0], t[1], 8)
    has("co_twice", "occurred in May 1998")
    said("按他的式 (13)，守住实际汇率、让产出调整时，\\exref{ex:em-third}的参数下$dI_f/dI$是 1.45，仍大于 1", 13, eq13(), 1)
    assert eq13() > 1
    # each side's reply in the first debate: the fundamentals side has the regression of Sachs and others
    v = F["stv_seventy"]
    assert v == [3, 70]
    say("三个基本面变量也解释了危机指数差异的将近七成")
    has("stv_seventy", "predict almost 70 percent of the variation in the crisis index")
    has("kr_allforms", "all forms of investment", "not protected by any form of implicit guarantee")
    # and in the second: Indonesia let go; Mexico and Thailand held first; the BIS on waiting; Australia
    has("b98_insolvent", "much of the affected corporate sector technically insolvent")
    said("国际清算银行 1995 年就认为，等到储备低到市场逼着调整，回旋的余地已经很小", 1995)
    has("b95_waiting", "Waiting until reserves have fallen so low that the market forces adjustment")
    has("eh_aus_nosin", "Australia does not suffer from original sin")
    say("可 Eichengreen 与 Hausmann 说，澳大利亚没有原罪，有原罪的国家未必学得来")


def sources_box(F, Y, Q):
    said("克鲁格曼 1979 年的原文本书只读到 Crossref 的元数据，刊名与卷页按克鲁格曼 1999 年的参考文献，模型按 Obstfeld 1994 年"
         "的写法", F["kr_ref1979"][0], KR99, OB94)
    has("kx_title", "A Model of Balance-of-Payments Crises")
    has("kr_ref1979", "Journal of Money, Credit, and Banking 11, 311–325")
    said("克鲁格曼 1999 年把产出记作小写的$y$", KR99)
    said("Radelet 与萨克斯 1998 年的文章、萨克斯等人 1996 年的文章", RS98, STV96)
    said("国际清算银行 1995 年的年报也是这样的扫描本", 1995)
    said("它 1999 年的年报文字层把百分号印成“0/0”", 1999, 0, 0)
    said("其中的图表到 2015 年", 2015)
    assert "charts run to 2015" in version("hkl_61")
    # the slides give the weak-side undertaking's rate without a date (the text dates only the seven measures)
    said("演示文稿把弱方兑换保证写作 1 美元合 7.80 港元", F["hk_cu"][0], F["hk_cu"][1])
    has("hk_cu", "US$1 = HK$ 7.80")
    say("没有说这个汇率从什么时候开始")
    said("泰国 1996 年的经常账户逆差，国际清算银行说是 GDP 的 8\\%\\cite{bis1998}，克鲁格曼说约 10\\%", 1996,
         F["b98_slump"][1], F["kr_thailand"][0])
    said("韩元浮动的日子，国际清算银行 1998 年的大事记是 12 月 16 日\\cite{bis1998}，1999 年的大事记是 12 月 6 日", 1998, 12,
         16, 1999, 12, F["b99_c_dec6"][0])
    said("Chiodo 与 Owyang 的正文是 8 月 17 日，所附的年表是 9 月 2 日", 8, F["co_floated"][0], 9, F["co_sep2"][0])
    said("国际清算银行在大事记里记下的，是 9 月 1 日俄罗斯停止支撑卢布", 9, F["b99_c_sep1"][0])
    r = F["b98_rupiah_low"]
    said("国际清算银行 1998 年说 1 月下旬超过 1 美元合 15,000 盾", 1998, 1, 1, r[0])
    s = series("id")
    jan, yr = s["1998-01"], s["1998"]
    assert jan.idxmax() == pd.Timestamp("1998-01-26") and yr.idxmax() == pd.Timestamp("1998-06-17")
    said("1998 年 1 月最弱的一天是 26 日的 13,600 盾，全年最弱是 6 月 17 日的 15,250 盾（本书的核对）", 1998, 1, 26,
         jan.max(), 6, 17, yr.max())
    assert jan.max() < r[0] < yr.max()
    said("Eichengreen 与 Hausmann 说澳大利亚约 44\\% 的外债以本币计价", F["eh_aus_44"][0])
    said("按 44\\% 算，澳元贬值时外债的澳元价值仍会增加，减少的是它的美元价值（本书的核对）", F["eh_aus_44"][0])
    has("eh_aus_reduce", "depreciation works to reduce the domestic value of foreign debt instead of increasing it")
    i = F["stv_index"]
    said("从 1994 年 11 月底算到 1995 年前六个月的各月底", i[0], 11, i[2])
    assert i[1] == 6
    has("stv_index", "between the end of November 1994", "the first six months of 1995")
    assert F["stv_weights"] == [10]
    say("权数是两者过去十年方差的倒数")


def legacy(F, Y, Q):
    said("国际清算银行 1999 年说，新兴市场的主要教训", 1999)
    said("1998 年 9 月把林吉特钉住美元", F["b99_my_peg"][0], 9)
    has("b99_my_peg", "in September 1998")
    said("\\chref{ch:external}讲过斯里兰卡 2022 年的危机", 2022)
    said("俄罗斯 1998 年以前石油跌到每桶 11 美元，阿根廷 1990 年代末碰上大宗商品价格疲软", 1998, F["co_oil11"][0],
         F["b02_commodity"][0])


def takeaways(F, Y, Q):
    mx = F["rs_t5_mx"][2]
    assert 5 < mx < 6
    said("墨西哥 1994 年用美元挂钩的短期国债拖延调整，年底短期外债是储备的 5 倍多", 1994, 5)
    said("亚洲 1997 年，短期外债超过储备的三国跌得最深", 1997)
    said("俄罗斯 1998 年，财政、预期与金融三种机制都在起作用；阿根廷 2002 年，货币局掩盖的美元负债让退出的代价极高，香港 1998 年"
         "守住了货币局", 1998, 2002, 1998)
    say("外债四成多以本币计价的澳大利亚，贬值没有压垮资产负债表")


def selfcheck(F, Y, Q):
    said("墨西哥 1994 年把比索国债换成 tesobonos", 1994)
    a = australia(F["eh_aus_44"][0] / 100, F["eh_aus_20"][0] / 100)
    said("澳大利亚约 44\\% 的外债以本币计价，20\\% 的贬值只让外债的澳元价值多约 14\\%，央行还能降息", F["eh_aus_44"][0],
         F["eh_aus_20"][0], a["aud"])
    has("eh_aus_ease", "easing instead")
    said("比索跌去七成以上，每 1 美元负债按市场汇率折成比索多 2.3 倍以上", 1, argentina_debt(F["b02_plunged"][0] / 100))
    assert F["b02_plunged"] == [70]


def ending(F, Y, Q):
    said("危机以后，泰国的经常账户 1998 年已经转为盈余", F["kr_thailand"][3])
    say("新兴市场的钱开始流向发达国家，发达国家的产出与通胀却越来越平稳（本书的概括）。" + NEXT)


def headings(F, Y, Q):
    said("\\section{墨西哥，1994 年}", 1994)
    said("\\section{亚洲，1997 年}", 1997)
    said("\\section{俄罗斯，1998 年}", 1998)
    said("\\section{阿根廷，2001 年，与货币局}", 2001)
    said("\\begin{case}{韩国 · 1997 · 短期借来的钱}", 1997)


def captions(F, Y, Q):
    said("实线是有远见的投机者在$T_{\\mathrm a}=2.97$年一次买走剩余储备的路径", t_attack())
    said("斜线是 45 度线", 45)
    said("(a) 1 单位本币值多少美元，以起算日为 100，横轴是起算以后的天数，画到一年", 1, 100)
    st = [STARTS[c] for c in ("mx", "th", "id", "kr", "ru", "ar", "hk")]
    parts = [int(x) for d_ in st for x in d_.split("-")]
    said("墨西哥比索从 1994 年 12 月 19 日起算，泰铢从 1997 年 7 月 1 日，印度尼西亚盾从 8 月 13 日，韩元从 11 月 19 日，卢布从"
         " 1998 年 8 月 14 日，阿根廷比索从 2001 年 12 月 28 日；港元（虚线，方块）从 1997 年 7 月 1 日起算",
         *parts[0:3], *parts[3:6], *parts[7:9], *parts[10:12], *parts[12:15], *parts[15:18], *parts[18:21])
    assert parts[6] == parts[9] == 1997
    g0, g1 = AR_GAP
    said("阿根廷比索 2002 年 1 月 10 日到 2 月 11 日没有数据，这一段画成直线", g0.year, g0.month, g0.day, g1.month, g1.day)
    said("亚洲五国按 1997 年年中的比率与 6 月 30 日以后的一年，墨西哥按 1994 年底的比率与 12 月 19 日以后的一年", 1997, 6, 30,
         1994, 12, 19)


def compare_cells(F) -> None:
    """The numbers and the direction words of the three boxes, from the rows, the models and the data."""
    said("\\begin{compare}{第一代与第二代模型}{第一代（克鲁格曼 1979）}{第二代（Obstfeld 1994，\\chref{ch:euro}）}",
         F["kr_ref1979"][0], OB94)
    # η larger: the attack earlier (the book's derivation); c larger: the good equilibrium's threshold to the right
    assert t_attack(ETA + 0.1) < t_attack(ETA)
    say("{$\\eta$变大，攻击提前（本书的推导）}")
    good, good_c = ch60.equilibria(ch60.ROOT2C)["good"], ch60.equilibria(1.1 * ch60.ROOT2C)["good"]
    assert good_c > good
    say("{调整平价的代价$c$变大，好均衡的门槛右移（本书的计算）}")
    has("ob_reserves", "they are not the factor that triggers it")
    has("ob_switch", "multiple equilibria")
    has("ob_eq31", "½λ(απ_t + u_t + y*)² > c")
    has("ob_exogenous", "the domestic-credit process in exogenous")
    # a currency board and an adjustable peg
    has("hk_backed", "Monetary Base fully backed by foreign exchange reserves")
    has("b95_boards", "rule-based mechanism for constraining policy")
    said("{墨西哥的银行信贷 1990 年代初迅速扩张\\cite{bis1995}}", 1990)
    has("b95_credit", "during the early 1990s")
    said("{墨西哥 1994 年底没有大幅加息\\cite{bis1995}}", 1994)
    said("\\cmprow{1990 年代的结果}{香港 1998 年守住，阿根廷 2002 年放弃\\cite{bis1999,bis2002}}{墨西哥 1994 年、泰国 1997 年"
         "放弃\\cite{bis1995,bis1998}}", 1990, 1998, 2002, 1994, 1997)
    has("b02_converted", "at different, non-market exchange rates")
    # Australia and Argentina
    said("\\begin{compare}{本币贬值以后：澳大利亚与阿根廷}{澳大利亚，1997—1998 年}{阿根廷，2002 年}", 1997, 1998, 2002)
    said("{外债约 44\\% 以本币计价\\cite{eichengreen1999}}", F["eh_aus_44"][0])
    has("b02_domestic", "much of it denominated in US dollars")
    said("\\cmprow{本币对美元}{贬值 20\\%\\cite{eichengreen1999}}{跌去 70\\% 以上\\cite{bis2002}}", F["eh_aus_20"][0],
         F["b02_plunged"][0])
    has("b02_plunged", "more than 70 % against the dollar")
    a = australia(F["eh_aus_44"][0] / 100, F["eh_aus_20"][0] / 100)
    said("\\cmprow{1 美元负债按市场汇率折成本币}{多 25\\%（本书的计算）}{多 2.3 倍以上（本书的计算）}", 1, a["foreign"],
         argentina_debt(F["b02_plunged"][0] / 100))
    i = F["b02_inflation"]
    said("{低于 2\\%\\cite{eichengreen1999}}{三年通缩以后，2002 年预计超过 50\\%\\cite{bis2002}}", F["eh_aus_infl"][0], i[1],
         i[0])
    assert i[2] == 3
    g = F["b02img_gdp"]
    said("{每年增长 4\\% 以上\\cite{eichengreen1999}}{2001 年萎缩 4.5\\%，2002 年预计再降 10\\%—15\\%\\cite{bis2002}}",
         F["eh_aus_growth"][0], g[1], g[0], g[4], g[2], g[3])
    t = tex_text()
    assert t.count("\\cmpsum{") == t.count("\\begin{compare}") == 3
    print("ok the numbers and the direction words of the compare boxes")


# ---------------------------------------------------------------------------------------------------
# 4. The figures
# the starting days of fig:em_fx (a): the last day before each crisis's first step
STARTS = {"mx": "1994-12-19", "th": "1997-07-01", "id": "1997-08-13", "kr": "1997-11-19", "ru": "1998-08-14",
          "ar": "2001-12-28", "hk": "1997-07-01"}


# the Argentine peso has no rate in the BIS series from 10 January to 11 February 2002 (the line is drawn straight)
AR_GAP = (pd.Timestamp("2002-01-10"), pd.Timestamp("2002-02-11"))


def figures_data() -> None:
    """What the figures and their captions assert of their data."""
    raw = fx()[CUR["ar"]]
    gap = raw[(raw.index >= AR_GAP[0]) & (raw.index <= AR_GAP[1])]
    assert len(gap) > 0 and gap.isna().all()
    before, after = raw[raw.index < AR_GAP[0]].dropna(), raw[raw.index > AR_GAP[1]].dropna()
    assert before.index.max() == pd.Timestamp("2002-01-09") and after.index.min() == pd.Timestamp("2002-02-12")
    a0 = pd.Timestamp(STARTS["ar"])
    assert raw[(raw.index >= a0) & (raw.index <= a0 + pd.DateOffset(years=1))].drop(gap.index).notna().all()
    for c, d_ in STARTS.items():
        s = series(c)
        assert pd.Timestamp(d_) in s.index, (c, d_)
        t0 = pd.Timestamp(d_)
        assert ((s.index > t0) & (s.index <= t0 + pd.DateOffset(years=1))).sum() >= 225, c   # a year of days
    # each starting day is the eve of the event the text dates: the float of the baht (2 July), of the rupiah
    # (14 August), the won's wider band (20 November), the peso's new band (20 December), the rouble (17 August)
    assert STARTS["th"] == "1997-07-01" and STARTS["id"] == "1997-08-13" and STARTS["kr"] == "1997-11-19"
    assert STARTS["mx"] == "1994-12-19" and STARTS["ru"] == "1998-08-14" and STARTS["ar"] == "2001-12-28"
    noted("b98_c_aug14", "14th August 1997")
    noted("b98_c_nov20", "20th November 1997")
    # the Hong Kong dollar held: its dollar value stays within 1% of its starting value
    h = fx_panels()["hk"]
    assert min(h["index"]) > 99 and max(h["index"]) < 101
    pts = ratio_panels()
    assert len(pts) == 6
    print(f"ok the data of the figures: {len(fx())} days of rates, {len(STARTS)} starting days, {len(pts)} countries")


def model_panels() -> dict:
    """fig:em_model: (a) the reserve share with and without the attack; (b) Krugman's investment schedule."""
    ts = [k * 5 / 500 for k in range(501)]
    ins = [k * 42 / 420 for k in range(421)]
    return {"t": ts, "attack": [reserve_share(t, True) for t in ts], "smooth": [reserve_share(t, False) for t in ts],
            "t_attack": t_attack(), "t_hat": t_hat(),
            "share_at_attack": 100 * (mbar() - credit(t_attack())) / mbar(),
            "I": ins, "actual": [actual(i) for i in ins], "equilibria": kr_equilibria(), "imax": IMAX}


def fx_panels() -> dict:
    """fig:em_fx (a): the dollar value of each currency, the starting day = 100, by calendar day in the year after it."""
    out = {}
    for c, d_ in STARTS.items():
        s = series(c)
        t0 = pd.Timestamp(d_)
        w = s[(s.index >= t0) & (s.index <= t0 + pd.DateOffset(years=1))]
        out[c] = {"day": [(d - t0).days for d in w.index], "index": [100 * float(w.iloc[0]) / v for v in w]}
    return out


def ratio_panels() -> list[tuple[str, float, float]]:
    """fig:em_fx (b): (country, short-term debt / reserves, largest fall of the dollar value in a year, per cent)."""
    F = facts()
    out = [(c, F[f"rs_t5_{c}"][2], max_fall(c, "1997-06-30")[0]) for c in ("kr", "id", "th", "my", "ph")]
    out.append(("mx", F["rs_t5_mx"][2], max_fall("mx", STARTS["mx"])[0]))
    return out


# ---------------------------------------------------------------------------------------------------
# 5. The book
# the life dates other chapters give (checked there against their records): words, chapter
OTHER_LIVES = [("Paul Krugman，1953 年生", "ch51_latamdebt"), ("Jeffrey D. Sachs，1954 年生", "ch51_latamdebt")]
# what other chapters tell: (words of this chapter, chapter where it is told, words there)
EVENTS = [("\\chref{ch:euro}讲过，在 Obstfeld 解释 1992 年欧洲汇率危机的模型里，储备流失并不是迫使当局贬值的原因",
           "ch60_euro", "Obstfeld 说，经济学家还说不出哪一个均衡会出现"),
          ("储备流失并不是迫使当局贬值的原因", "ch60_euro", "可储备流失并不是触发危机、迫使当局贬值的原因"),
          ("\\chref{ch:latamdebt}讲过布雷迪计划", "ch51_latamdebt", "\\section{债务积压与布雷迪计划}"),
          ("\\chref{ch:eastasia}讲过这份报告，研究组也说过，经济体与全球资本市场越连越紧", "ch42_eastasia",
           "发展中经济体与全球资本市场越连越紧"),
          ("世界银行 1993 年那份报告", "ch42_eastasia", "《东亚奇迹：经济增长与公共政策》"),
          ("\\chref{ch:latamdebt}讲过 1982 年的墨西哥危机", "ch51_latamdebt", "1982 年墨西哥危机"),
          ("1890 年拉美各国一起受害，与它们共同的债权人英国关系很大", "ch24_periphery",
           "1890 年，拉丁美洲各国一起受害，与它们各自的基本面关系不大，与它们共同的债权人与贸易伙伴英国关系很大"),
          ("\\chref{ch:weimar}讲过那场争论：一国要把本国的收入变成外币付给外国，借款一停，就得多出口或少进口", "ch26_weimar",
           "一国要把本国的收入变成外币付给外国，这就是\\textbf{转移问题}"),
          ("借款一停，就得多出口或少进口", "ch26_weimar", "不借款，就得多出口或少进口"),
          ("\\chref{ch:intro}讲过，1998 年俄罗斯宣布不再偿付本国的卢布国债", "ch01_intro",
           "1998 年，俄罗斯宣布不再偿付本国的卢布国债"),
          ("阿根廷 1991 年 4 月 1 日起实行可兑换，1 万奥斯特拉尔兑 1 美元", "ch52_hyperinflation",
           "1991 年 4 月 1 日起，1 万奥斯特拉尔兑 1 美元"),
          ("货币局用的是 1844 年英格兰银行发行部的设计", "ch23_goldstandard", "后来的货币局用的是同一个设计"),
          ("1844 年英格兰银行发行部", "ch23_goldstandard", "前者交给新设的发行部（Issue Department）"),
          ("兑换有保证，遇到挤兑，能借出去的只有储备里超出发行的那一部分", "ch23_goldstandard",
           "兑换有保证；遇到挤兑，它能借出去的却只有储备里超出发行的那一部分"),
          ("\\chref{ch:external}讲过原罪：本币不能用来向外国借款，甚至在国内也不能用来借长期的钱", "ch05_external",
           "本币不能用来向外国借款，甚至在国内也不能用来借长期的钱"),
          ("清代的纳税人收入是铜钱，负担的却是银两，银贵就像本币贬值", "ch17_tokugawa",
           "纳税人：银贵钱贱，同样的税要更多的钱"),
          ("阿根廷用纸比索的收入还黄金的债，比索一贬值，债务就变重", "ch24_periphery",
           "纸比索一贬值，用黄金还债的能力就受损"),
          ("\\chref{ch:silver}讲过，钉住别国货币的经济，货币条件由别人决定", "ch13_silver",
           "把本币钉住别国货币的经济面对同样的问题，货币条件由别人决定"),
          ("\\chref{ch:mundell}讲过三选二", "ch37_mundell", "\\section{三选二}"),
          ("\\chref{ch:external}讲过斯里兰卡 2022 年的危机：储备耗尽、外币债务与汇率崩溃同时发生", "ch05_external",
           "储备耗尽、外币债务与汇率崩溃同时发生"),
          ("为什么有的货币能借外债、有的不能，是\\chref{ch:hierarchy}的题目", "ch76_hierarchy",
           "\\chapter{货币等级、制裁与去美元化之争}"),
          ("\\chref{ch:development}讲过，初级产品出口国的收入随价格起落", "ch41_development",
           "初级产品出口国的收入随价格起落"),
          (NEXT, "ch62_moderation", "\\guidequestion{" + NEXT)]
# the chapters this one names, and where their labels are
LATER = {"ch:mundell": "ch37_mundell", "ch:transition": "ch59_transition", "ch:external": "ch05_external",
         "ch:euro": "ch60_euro", "ch:latamdebt": "ch51_latamdebt", "ch:eastasia": "ch42_eastasia",
         "ch:periphery": "ch24_periphery", "ch:weimar": "ch26_weimar", "ch:intro": "ch01_intro",
         "ch:hyperinflation": "ch52_hyperinflation", "ch:goldstandard": "ch23_goldstandard",
         "ch:tokugawa": "ch17_tokugawa", "ch:silver": "ch13_silver", "ch:hierarchy": "ch76_hierarchy",
         "ch:development": "ch41_development"}
# the chapters that point here
POINTERS = ("ch01_intro", "ch04_money", "ch05_external", "ch12_songming", "ch13_silver", "ch17_tokugawa",
            "ch23_goldstandard", "ch24_periphery", "ch26_weimar", "ch37_mundell", "ch41_development",
            "ch42_eastasia", "ch51_latamdebt", "ch59_transition", "ch60_euro", "ch76_hierarchy")
# the persons of this chapter with their dates: their first mention gives them
PERSONS = (("萨克斯", "萨克斯（Jeffrey D. Sachs，1954 年生）"), ("克鲁格曼", "克鲁格曼（Paul Krugman，1953 年生）"))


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
        assert re.search(r"\\(?:chref|ref|nameref)\{ch:emcrises\}", chapter(ch)), ch
    body = t[t.index("\\end{chapterguide}"):]
    for name, words in PERSONS:
        assert body.count(words) == 1, name
        assert body.index(name) == body.index(words) + words.index(name), name     # the first mention gives the dates
    print(f"ok {len(OTHER_LIVES)} persons of other chapters, {len(EVENTS)} statements of other chapters, "
          f"{len(LATER)} other chapters named, {len(POINTERS)} chapters point here, {len(PERSONS)} persons first named "
          f"with their dates")


# the bibliography item of each document of the snapshots
ITEM_OF = {"bis95_61": "bis1995", "bis98_61": "bis1998", "bis98img_61": "bis1998", "bis99_61": "bis1999",
           "bis99img_61": "bis1999", "bis02_61": "bis2002", "bis02img_61": "bis2002", "hkl_61": "hkma",
           "kr99_61": "krugman1999", "kr99img_61": "krugman1999", "obst94_61": "obstfeld1994",
           "obst94img_61": "obstfeld1994", "rs98_61": "radelet1998", "stv96_61": "sachs1996",
           "eh99_61": "eichengreen1999", "co02_61": "chiodo2002", "xref_krugman61": "krugman1979",
           **{f"bisxru{c}_61": "bisdata61" for c in CUR}}
OWN = {"bis1995", "bis1998", "bis1999", "bis2002", "hkma", "krugman1979", "krugman1999", "radelet1998", "sachs1996",
       "bisdata61"}
# the works of other chapters' blocks this chapter cites
OTHERS = {"obstfeld1994", "eichengreen1999", "chiodo2002"}
# the documents whose pages a bibliography item lists
PAGED = {"bis1995": ("bis95_61",), "bis1998": ("bis98_61", "bis98img_61"), "bis1999": ("bis99_61", "bis99img_61"),
         "bis2002": ("bis02_61", "bis02img_61"), "krugman1999": ("kr99_61", "kr99img_61"), "radelet1998": ("rs98_61",),
         "sachs1996": ("stv96_61",), "obstfeld1994": ("obst94_61", "obst94img_61"), "eichengreen1999": ("eh99_61",),
         "chiodo2002": ("co02_61",)}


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
    """The PDF pages of the rows of the sources."""
    ps = []
    for r in _own().itertuples():
        if r.file in srcs:
            ps += [int(a) for a in re.findall(r"PDF p\. (\d+)", r.juan)]
    return runs(ps)


@lru_cache(maxsize=None)
def block() -> tuple[str, dict[str, str], dict[str, str]]:
    """The bibliography block of Chapter 61, its items and all items of the bibliography."""
    bib = (ROOT / "references_zh.tex").read_text(encoding="utf-8")
    start = bib.index("% ---- 第 61 章")
    following = re.search(r"^% ---- 第 \d+ 章", bib[start + 1:], re.MULTILINE)
    end = start + 1 + following.start() if following else bib.index("\\end{thebibliography}")
    text = bib[start:end]
    assert bib.index("% ---- 第 60 章") < start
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
    for words in ("no figure, chart or table of any source is reproduced as an image",
                  "rows bis_reuse, bis_translation and bis_original of floating_facts", "row ob_perm of euro_facts",
                  "bibliographic metadata", "No row quotes an e-mail address", "the author line of Krugman (1999)"):
        assert words in lic, words
    assert "@" not in str(m)
    has("bis_reuse", "a limited extract of BIS Material")
    has("bis_translation", "not an official BIS translation")
    has("bis_original", "the original content can be found at")
    has("bisdata_terms", "the BIS must be cited")
    euro = load_snapshot("euro_facts", dtype=str, keep_default_na=False)[0].set_index("id")
    assert "granted by the Bank of France to Professor Obstfeld" in euro.loc["ob_perm", "quote"]
    fm = load_snapshot(FX)[1]
    assert "row bisdata_terms of floating_facts" in fm["license"] and "@" not in str(fm)
    text, items, allitems = block()
    assert FETCH in unescape(text)
    for n in ("emcrises\\_facts", "em\\_bis\\_fx", "intro\\_facts", "euro\\_facts", "floating\\_facts"):
        assert n in text, n
    assert f"共 {len(items)} 条" in text
    assert set(items) == OWN, sorted(set(items) ^ OWN)
    for key in ("bis1995", "bis1998", "bis1999", "bis2002", "hkma", "krugman1999", "radelet1998", "sachs1996"):
        assert "正文里的中文是本书的翻译" in items[key], key
    for key in ("bis1995", "bis1998", "bis1999", "bis2002"):
        assert "不是国际清算银行的官方译文" in items[key] and "the original content can be found at" in items[key], key
    # every document is named by its URL and SHA-256
    docs = dict(m["sources"])
    docs.update(fm["documents"])
    for key, s in docs.items():
        body = allitems[ITEM_OF[key]]
        assert unescape(s["url"]) in unescape(body), key
        assert s["sha256"] in body, key
    assert {ITEM_OF[k] for k in docs} == OWN | OTHERS
    # the pages of each work, as the snapshot's rows have them
    for item, srcs in PAGED.items():
        off = OFFSETS[srcs[0]]
        tail = f"印刷页码 = PDF 页码 {'+' if off > 0 else '−'} {abs(off)}" if off else "印刷页码与 PDF 页码相同"
        if item in OWN:
            want = f"第 {printed(*srcs)} 页（PDF 第 {pdf(*srcs)} 页；{tail}）"
            assert want in allitems[item], (item, want)
        else:                                  # the sentence that begins “第 61 章另用”
            later = allitems[item][allitems[item].index("第 61 章另用"):]
            want = f"第 {printed(*srcs)} 页（PDF 第 {pdf(*srcs)} 页"
            assert want in later, (item, want)
    assert f"第 {pdf('hkl_61')} 张幻灯片（PDF 第 {pdf('hkl_61')} 页）" in items["hkma"]
    # the published data, from the versions and the records
    assert "6: 459--472, 1999" in items["krugman1999"] and "6, 1999, pp. 459-472" in version("kr99_61")
    assert "1998(1): 1--90" in items["radelet1998"] and "1998(1), pp. 1-90" in version("rs98_61")
    assert "1996(1): 147--215" in items["sachs1996"] and "1996(1), pp. 147-215" in version("stv96_61")
    assert "11(3): 311--325, 1979" in items["krugman1979"]
    has("kr_ref1979", "11, 311–325")
    has("kx_journal", "Journal of Money, Credit and Banking")
    has("kx_doi", "10.2307/1991793")
    assert "Balance Sheets, the Transfer Problem, and Financial Crises" in items["krugman1999"]
    assert "The East Asian Financial Crisis: Diagnosis, Remedies, Prospects" in items["radelet1998"]
    assert "Financial Crises in Emerging Markets: The Lessons from 1995" in items["sachs1996"]
    assert "The Linked Exchange Rate system of Hong Kong" in items["hkma"]
    for key, ed in (("bis1995", "65th Annual Report"), ("bis1998", "68th Annual Report"), ("bis1999", "69th Annual Report"),
                    ("bis2002", "72nd Annual Report")):
        assert ed in items[key] and ed in version({"bis1995": "bis95_61", "bis1998": "bis98_61", "bis1999": "bis99_61",
                                                   "bis2002": "bis02_61"}[key]), key
    # the other chapters' items say what this chapter uses
    for item in ("obstfeld1994", "eichengreen1999", "chiodo2002"):
        assert "第 61 章另用" in allitems[item], item
    assert "第 61 章另用这个法律页，第 61 章的日数据见 bisdata61 条" in allitems["bisdata46"]
    cited = {k.strip() for c in re.findall(r"\\cite\{([^}]+)\}", tex_text()) for k in c.split(",")}
    assert cited <= set(allitems), sorted(cited - set(allitems))
    own = set(items)
    others = cited - own
    assert others == OTHERS, sorted(others ^ OTHERS)
    assert own <= cited, sorted(own - cited)
    print(f"ok {len(cited)} works cited, {len(items)} in the bibliography block of Chapter 61")


MARKERS = {"本书的解读": 8, "本书的计算": 28, "本书的推导": 7,
           "本书的概括": 12, "本书的设定": 2, "本书的核对": 2, "本书的对照": 1}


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
                "大事记说", "幻灯片说", "演示文稿说"):
        assert bad not in t, bad
    frame = re.compile(r"按[^，。；“”]{0,40}?的(?:说法|转述|解释|估计|叙述|描述|判断|概括|统计|数|记录|计算|整理|表|指数|数据库|定义|分类|综述|数据|区分|说明|模型|汇率|大事记|写法|日平均)")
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
    assert t.count("\\begin{compare}") == 3 and t.count("\\begin{case}") == 1 and t.count("\\begin{pitfall}") == 1
    assert t.count("\\begin{deeper}[史料说明]") == 1 and t.count("\\begin{deeper}") == 1
    assert t.count("\\begin{keyeq}") == 6 and t.count("\\begin{equation}") == 0 and t.count("\\begin{align}") == 0
    assert t.count("\\begin{example}") == 2 and t.count("\\fig{") == 2 and t.count("\\begin{table}") == 0
    for label in ("fig:em_model", "fig:em_fx"):
        assert f"\\figref{{{label}}}" in t or f"\\figref{{{label}}}" in t.replace("~", ""), label
    # the symbols of Appendix B: no stars (the star is r*'s), no e^{...}
    assert not re.findall(r"\^\{?\*", t) and "e^{" not in t
    # the case box is outside the United States and the United Kingdom
    assert "韩国" in t[t.index("\\begin{case}"):t.index("\\end{case}")]
    print("ok " + "，".join(f"{w} {t.count(w)}" for w in MARKERS))


def main() -> None:
    df = _rows()
    F, Y, Q = facts(), years(), quotes()
    check_readings(_own())
    check_text(df)
    for part in (guide, opening, world, first_text, asia_debate, krugman_text, mexico, asia, korea, russia, argentina, hongkong, sin,
                 debate, sources_box, legacy, takeaways, selfcheck, ending, headings, captions):
        part(F, Y, Q)
    example_first(F)
    example_third(F)
    first_generation()
    third_generation()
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
