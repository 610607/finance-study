"""Chapter 58 (日本：泡沫与失去的年代): every number and every quotation in zh/ch58_japanbubble.tex.

    python3 checks/check_ch58.py

Inputs:
  japanbubble_facts             quotations of the chapter's sources with their page: the Plaza and Louvre statements
                                (the G8 Information Centre's pages), Okina, Shirakawa and Shiratsuka (2001), Nakaso (BIS
                                Papers No 6, 2001), Caballero, Hoshi and Kashyap (2008), Koo (2011), Krugman (1998),
                                Bernanke (2003), Bäckström (1997), the FSA's Program for Financial Revival (2002), the
                                terms of the FSA and of the Bank of Japan and the notice on its API, Nomura's biography of
                                Koo, Library of Congress name authority records. data/fetch/verify_web_quotes.py checks
                                the quotations against the documents; data/fetch/japanbubble58.py fetches them and checks
                                each on its page
  japanbubble_boj               the Bank of Japan's basic discount rate (MADR1M, end of month) and yen-dollar rate
                                (FXERM07, monthly average), 1980-2012
  japanbubble_fof               the Bank of Japan's flow of funds: the financial surplus or deficit of private
                                nonfinancial corporations, general government, households and the overseas sector,
                                fiscal 1981-2025
  japanbubble_land              the JREI's commercial land price index of the six large city areas and of all urban areas,
                                end of March and September, as the BIS republishes it
  japanbubble_fsa               the FSA's table 5 (losses on the disposal of non-performing loans, risk management loans)
                                and table 1 (the major banks' NPL ratio) of 8 August 2006
  japanbubble_ameco             AMECO's real GDP of Japan and Sweden and Japan's GDP deflator
  REUSED                        Krugman's (Chapter 51), Bernanke's (Chapter 28) and Prescott's (Chapter 49) authority
                                records, Takahashi Korekiyo's dates (Chapter 30), Hayashi and Prescott's abstract and
                                Kawamoto (Chapter 53), AMECO's unemployment rates (Chapter 57), the European Commission's
                                legal notice (Chapter 50) and the BIS Data Portal's terms (Chapter 46), checked by the
                                scripts of their chapters
  zh/...                        the statements of other chapters that this chapter repeats (EVENTS); the chapters that
                                point here (POINTERS)

This script

1. reads the numbers of every row of japanbubble_facts from its quotation by the rules of READINGS (or every figure,
   for the rows of ALL) and compares them with the value column;
2. finds every “…” of the text among the renderings of TRANSLATIONS, and the words of the source each one renders
   (KEYWORDS) in the rows; the quotations stay short;
3. checks each number of the text with said(): the phrase is in the text and each number is the value of a row, a
   teaching input, a result of the book's arithmetic (the examples) or of the book's measures on the Bank of Japan's,
   the BIS's, the FSA's and AMECO's data; every Arabic number of the text must lie in a phrase said() read
   (coverage()); every chain a = b of plain arithmetic in the text's math holds (arithmetic());
4. checks the valuation equation and the claims made of it (models()), the table of the discount rate against the Bank
   of Japan's series, the direction words and the ratios of the compare boxes, the data of the figures
   (figsrc/fig_ch58.py imports them from here), the life dates, what other chapters tell, the licences and the
   bibliography block of Chapter 58;
5. lists the rows no "% 据:" anchor of the text names (common.anchors).

Average growth over a period is the compound annual rate (the level of the last year over the level of the year before
the first, to the power of one over the number of years). No library model is used: the chapter's model is the
valuation formula of Okina et al., checked by arithmetic.

Set CH58_TEX to a scratch copy of the chapter to run the checks on it (mutation tests).
"""
from __future__ import annotations
import datetime
import os
import re
import sys
import unicodedata
from functools import lru_cache
from pathlib import Path

import pandas as pd
from common import ROOT, anchors, load_snapshot, quoted

TEX = Path(os.environ.get("CH58_TEX", ROOT / "zh" / "ch58_japanbubble.tex"))   # a scratch copy for mutation tests
GUIDE = "广场协议之后的日本发生了什么？泡沫破裂为什么让经济停滞了这么久？"
NEXT = "从计划到市场，该一步到位，还是双轨渐进？"                     # Chapter 59's guide question
FETCH = "data/fetch/japanbubble58.py"
SNAP, BOJ, FOF, LAND, FSA, AMECO = ("japanbubble_facts", "japanbubble_boj", "japanbubble_fof", "japanbubble_land",
                                    "japanbubble_fsa", "japanbubble_ameco")
UNEMP = "labor_ameco"                                                # Chapter 57's unemployment rates
# the rows of other snapshots this chapter relies on, with the script that fetches each snapshot
REUSED = {"latamdebt_facts": ("data/fetch/latamdebt51.py", ("loc_krugman", "loc_krugman_d")),
          "depressionus_facts": ("data/fetch/depressionus28.py", ("loc_bernanke",)),
          "alternatives_facts": ("data/fetch/alternatives30.py", ("ndl_tk_life",)),
          "credibility_facts": ("data/fetch/credibility49.py", ("loc_prescott", "loc_prescott_d")),
          "rbc_facts": ("data/fetch/rbc53.py", ("hpa_abs1", "hpa_abs2", "hpa_abs3", "kaw_doubt", "kaw_room")),
          "budget_facts": ("data/fetch/budget50.py", ("am_license",)),
          "floating_facts": ("data/fetch/floating46.py", ("bisdata_terms",))}


# ---------------------------------------------------------------------------------------------------
# Loaders
@lru_cache(maxsize=None)
def _own() -> pd.DataFrame:
    df, m = load_snapshot(SNAP, dtype=str, keep_default_na=False)
    assert 58 in m["used_in"] and m["fetch"] == FETCH
    assert df["id"].is_unique
    return df


@lru_cache(maxsize=None)
def _rows() -> pd.DataFrame:
    """The rows of japanbubble_facts and the rows of other snapshots that the chapter relies on."""
    parts = [_own().assign(snapshot=SNAP)]
    for name, (fetch, ids) in REUSED.items():
        df, m = load_snapshot(name, dtype=str, keep_default_na=False)
        assert 58 in m["used_in"] and m["fetch"].startswith(fetch), name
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


MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]


def month(rid: str, name: str) -> int:
    """The month a row prints by its English name."""
    has(rid, name)
    return MONTHS.index(name) + 1


# the data
@lru_cache(maxsize=None)
def boj() -> pd.DataFrame:
    df, m = load_snapshot(BOJ, index_col="month")
    assert 58 in m["used_in"] and m["fetch"] == FETCH
    return df


@lru_cache(maxsize=None)
def fof() -> pd.DataFrame:
    """The financial surplus (+) or deficit (-) of the sectors, trillion yen (the snapshot's 100 million yen / 10,000)."""
    df, m = load_snapshot(FOF, index_col="fiscal_year")
    assert 58 in m["used_in"] and m["fetch"] == FETCH
    out = df[["corporations", "government", "households", "overseas"]] / 1e4
    out["basis"] = df["basis"]
    return out


@lru_cache(maxsize=None)
def land() -> pd.DataFrame:
    df, m = load_snapshot(LAND, index_col="period")
    assert 58 in m["used_in"] and m["fetch"] == FETCH
    return df


@lru_cache(maxsize=None)
def fsa() -> pd.DataFrame:
    """Indexed by the end of March; the amounts in trillion yen (the snapshot's 100 million yen / 10,000)."""
    df, m = load_snapshot(FSA, index_col="march")
    assert 58 in m["used_in"] and m["fetch"] == FETCH
    out = df.copy()
    for c in ("losses", "cumulative", "risk_loans", "risk_loans_major"):
        out[c] = df[c] / 1e4
    return out


@lru_cache(maxsize=None)
def ameco() -> pd.DataFrame:
    df, m = load_snapshot(AMECO, index_col="year")
    assert 58 in m["used_in"] and m["fetch"] == FETCH
    return df


@lru_cache(maxsize=None)
def unemp() -> pd.DataFrame:
    df, m = load_snapshot(UNEMP, index_col="year")
    assert 58 in m["used_in"]
    return df


def growth(col: str, y: int) -> float:
    """The annual growth of an AMECO series in year y, per cent."""
    a = ameco()[col]
    return 100 * (a.loc[y] / a.loc[y - 1] - 1)


def mean_growth(col: str, y0: int, y1: int) -> float:
    """The compound annual growth over the years y0..y1, per cent."""
    a = ameco()[col]
    return 100 * ((a.loc[y1] / a.loc[y0 - 1]) ** (1 / (y1 - y0 + 1)) - 1)


def rel(col: str, y: int, base: int) -> float:
    """The level in y over the level in base, minus one, per cent."""
    a = ameco()[col]
    return 100 * (a.loc[y] / a.loc[base] - 1)


def odr(mo: str) -> float:
    return float(boj().loc[mo, "discount_rate"])


def fx(mo: str) -> float:
    return float(boj().loc[mo, "yen_per_dollar"])


# ---------------------------------------------------------------------------------------------------
# 1. Readings of the numbers (the same rules wrote the value column when the snapshot was built)
SMALL = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
         "ten": 10, "fifteen": 15}


def cardinal(s: str) -> float:
    """An English cardinal: 'three', 'Two'."""
    return float(sum(SMALL.get(w, 0) for w in s.lower().replace("-", " ").split()))


def figure(s: str) -> float:
    """'1,295,000', '.93', '-0.4', '−5.0' and full-width digits."""
    return float(unicodedata.normalize("NFKC", s).replace(",", "").replace("−", "-"))


HOW = {"num": figure, "card": cardinal}
FIGURES = re.compile(r"((?<![\w)%.,])[-−])?(\d[\d,]*(?:\.\d+)?|\.\d+)")
# id -> [(phrase, how)], in order. A phrase 'context|word' is searched as a whole and read from `word`. The rows that
# neither READINGS nor ALL names read nothing.
READINGS: dict[str, list[tuple[str, str]]] = {
    'pz_date': [('September |22', 'num'), (',|1985', 'num')],
    'pz_source': [('Economics, |1988', 'num')],
    'lv_title': [('G|6', 'num')],
    'lv_date': [('February |22', 'num'), (', |1987', 'num'), ('of |six', 'card')],
    'lv_boj': [('February |23', 'num')],
    'ok_title': [('Late |1980', 'num')],
    'ok_threef': [('by |three', 'card')],
    'ok_period': [('the |four', 'card'), ('from |1987', 'num'), ('through |1990', 'num')],
    'ok_n225': [('Nikkei |225', 'num'), ('in |1986', 'num')],
    'ok_nikkei': [('of ¥|38,915', 'num'), ('end-|1989', 'num'), (', |3.1', 'num'), ('September |1985', 'num'), ('(¥|12,598', 'num')],
    'ok_fall92': [('to ¥|14,309', 'num'), ('August |1992', 'num'), ('than |60', 'num')],
    'ok_bottom98': [('of ¥|12,879', 'num'), ('October |1998', 'num')],
    'ok_land': [('September |1990', 'num'), ('almost |four', 'card'), ('September |1985', 'num')],
    'ok_gains': [('were |452', 'num'), ('the |1986', 'num'), ('the |193', 'num'), ('the |1972', 'num'), ('were |159', 'num'), ('the |1990', 'num')],
    'ok_wwi_land': [('during |1913', 'num'), ('losses |43', 'num'), ('during |1924', 'num')],
    'ok_wwi_335': [('reached |335', 'num')],
    'ok_land8689': [('were |367', 'num'), ('losses |107', 'num')],
    'ok_wwi_concl': [('late |1980', 'num')],
    'ok_t1_title': [('Table |1', 'num')],
    'ok_expansion': [('for |four', 'card'), ('and |three', 'card'), ('(|51', 'num'), ('February |1991', 'num')],
    'ok_bfi': [('almost |20', 'num')],
    'ok_credit14': [('around |1988', 'num'), ('close to |14', 'num'), ('in |1989', 'num')],
    'ok_premium': [('of |2', 'num')],
    'ok_bullish': [('in |1990', 'num')],
    'ok_growth8': [('in |1990', 'num'), ('as |8', 'num')],
    'ok_notposs': [('to |8', 'num')],
    'ok_depdereg': [('from |1985', 'num')],
    'ok_zirp': [('February |1999', 'num')],
    'ok_creditor': [('was |41', 'num'), ('of |1989', 'num')],
    'ok_cuts': [('rate |five', 'card'), ('of |2.5', 'num'), ('January |1986', 'num'), ('February |1987', 'num')],
    'ok_held': [('of |2.5', 'num'), ('about |two', 'card'), ('and |three', 'card'), ('February |1987', 'num'), ('May |1989', 'num')],
    'ok_coord': [('September |1985', 'num')],
    'ok_t2_jan86': [('January |30', 'num'), (', |1986', 'num'), (' |5.0', 'num'), ('→|4.5', 'num')],
    'ok_t2_mar86': [('March |10', 'num'), (', |1986', 'num'), (' |4.5', 'num'), ('→|4.0', 'num')],
    'ok_t2_apr86': [('April |21', 'num'), (', |1986', 'num'), (' |4.0', 'num'), ('→|3.5', 'num')],
    'ok_t2_nov86': [('November |1', 'num'), (', |1986', 'num'), (' |3.5', 'num'), ('→|3.0', 'num')],
    'ok_t2_feb87': [('February |23', 'num'), (', |1987', 'num'), (' |3.0', 'num'), ('→|2.5', 'num')],
    'ok_summer86': [('of |1986', 'num')],
    'ok_nakasone': [('May |1987', 'num')],
    'ok_aug87': [('August |1987', 'num')],
    'ok_cd': [('October |19', 'num'), ('was |4.920', 'num'), (', |0.84', 'num')],
    'ok_persuade': [('In |1989', 'num')],
    'ok_may89': [('May |1989', 'num'), ('from |2.5', 'num'), ('to |3.25', 'num')],
    'ok_hikes': [('December |1989', 'num'), ('by |0.5', 'num'), ('then |two', 'card'), ('August |1990', 'num')],
    'ok_hikes90': [('The |two', 'card'), ('in |1990', 'num'), ('large, |one', 'card'), ('and |0.75', 'num')],
    'ok_t7_mar90': [('March |20', 'num'), (', |1990', 'num'), (' |4.25', 'num'), ('→|5.25', 'num')],
    'ok_t7_may89': [('May |31', 'num'), (', |1989', 'num'), (' |2.5', 'num'), ('→|3.25', 'num')],
    'ok_t7_oct89': [('October |11', 'num'), (', |1989', 'num'), (' |3.25', 'num'), ('→|3.75', 'num')],
    'ok_t7_dec89': [('December |25', 'num'), (', |1989', 'num'), (' |3.75', 'num'), ('→|4.25', 'num')],
    'ko_optimistic': [('of |1985', 'num')],
    'ok_t7_aug90': [('August |30', 'num'), (', |1990', 'num'), (' |5.25', 'num'), ('→|6.0', 'num')],
    'ok_half': [('August |1990', 'num')],
    'ok_land91': [('around |1991', 'num')],
    'ok_mof90': [('March |1990', 'num'), ('following |two', 'card')],
    'ok_bg': [('around |4', 'num'), ('to |8', 'num'), ('in |1988', 'num')],
    'ok_bgwho': [('(|1999', 'num')],
    'ok_onego': [('from |4', 'num'), ('to |8', 'num')],
    'ok_cpi88': [('was |0.7', 'num'), ('in |1988', 'num')],
    'ok_yamaguchi': [('to |8', 'num'), ('or |10', 'num')],
    'ok_kentlowe': [('(|1997', 'num')],
    'ok_wpi88': [('being |-0.7', 'num'), ('and |0.2', 'num')],
    'ok_cpi89': [('was |1.1', 'num'), ('March |1989', 'num')],
    'ok_defl': [('the |1980', 'num')],
    'ok_mieno_ref': [('Mieno [|2000', 'num'), ('p. |206', 'num')],
    'ok_60tn': [('October |1998', 'num'), ('¥|60', 'num'), ('(|12', 'num')],
    'ok_70tn': [('¥|70', 'num'), ('(|14', 'num')],
    'nk_title': [('No |6', 'num'), ('the |1990', 'num'), ('October |2001', 'num')],
    'nk_86': [('April |1992', 'num'), ('March |2000', 'num'), ('¥|86', 'num'), ('(|17', 'num')],
    'nk_dic300': [('¥|300', 'num')],
    'nk_mieno_when': [('October |1994', 'num')],
    'nk_kyowa': [('On |9', 'num'), ('December |1994', 'num'), (', |two', 'card')],
    'nk_daiwa': [('September |1995', 'num'), ('approximately $|1.1', 'num')],
    'nk_jusen': [('the |seven', 'card'), ('be ¥|6,410', 'num'), ('of |1995', 'num')],
    'nk_685': [('in |1996', 'num'), ('¥ |685', 'num')],
    'nk_weekly': [('November |1997', 'num')],
    'nk_sanyo': [('(¥|8.3', 'num')],
    'nk_htb': [('On |17', 'num')],
    'nk_htb26': [('of ¥|2.6', 'num'), ('February |1998', 'num')],
    'nk_yamaichi': [('On |24', 'num'), ('November |1997', 'num')],
    'nk_yam200': [('than ¥|200', 'num'), ('($|1.8', 'num')],
    'nk_tokuyo': [('On |26', 'num'), ('November |1997', 'num')],
    'nk_feb98': [('February |1998', 'num')],
    'nk_30tn': [('¥|30', 'num'), ('($|230', 'num')],
    'nk_18': [('on |30', 'num'), ('March |1998', 'num'), ('¥|1.8', 'num')],
    'nk_toosmall': [('¥|1.8', 'num')],
    'nk_ltcb': [('of |three', 'card'), ('of ¥|26', 'num'), ('($|240', 'num')],
    'nk_ltcbder': [('¥|50', 'num'), ('($|463', 'num')],
    'nk_ltcbnat': [('October |1998', 'num')],
    'nk_75': [('¥|7.5', 'num')],
    'nk_eight': [('March |1998', 'num'), ('almost |eight', 'card')],
    'nk_npl68': [('to |6', 'num'), ('-|8', 'num'), ('of |2.5', 'num'), ('late |1920', 'num')],
    'nk_gdppos': [('through |1992', 'num'), ('in |1995', 'num')],
    'nk_autumn': [('of |1997', 'num')],
    'nk_disclose': [('before |1992', 'num')],
    'nk_quadruple': [('September |1985', 'num'), ('September |1990', 'num'), ('by |80', 'num'), ('by |1999', 'num')],
    'nk_hmref': [('McDill (|1998', 'num'), ('July |1999', 'num')],
    'nk_657': [('¥|65.7', 'num'), ('FY |1992', 'num'), ('FY |1999', 'num'), ('is |13.2', 'num')],
    'nk_swe64': [('was |6.4', 'num'), ('period |1991', 'num')],
    'nk_sweimm': [('in |1991', 'num')],
    'nk_70': [('(¥|70', 'num'), ('$|648', 'num')],
    'nk_14': [('(|14', 'num')],
    'nk_sek65': [('SEK |65', 'num'), ('to |4', 'num')],
    'nk_sweguar': [('September |1992', 'num')],
    'ck_misdirect': [('early |1990', 'num')],
    'ck_60': [('roughly |60', 'num'), ('the |1989', 'num'), ('within |three', 'card'), ('roughly |50', 'num'), ('their |1992', 'num'), ('next |ten', 'card')],
    'ck_mof97': [('in |1997', 'num'), ('least |five', 'card')],
    'ck_weeks': [('February |1999', 'num')],
    'ck_fsa02': [('late as |2002', 'num')],
    'ck_universe': [('excluding |nine', 'card')],
    'ck_30': [('roughly |30', 'num'), ('early |2000', 'num')],
    'ck_15': [('about |15', 'num')],
    'ck_reserve70': [('aside |70', 'num')],
    'ck_special15': [('most |15', 'num')],
    'ck_inv': [('between |4', 'num'), ('and |36', 'num')],
    'ck_43': [('its |1981', 'num'), ('-|1992', 'num'), ('about |43.2', 'num')],
    'ck_17': [('of |17', 'num')],
    'ck_95': [('by |9.5', 'num')],
    'ck_inject': [('late |1990', 'num')],
    'ck_hk2004': [('Kashyap. |2004', 'num')],
    'ko_1000': [('$|1,000', 'num'), ('of |10', 'num'), ('spend $|900', 'num'), ('save $|100', 'num')],
    'ko_textbook': [('saved $|100', 'num')],
    'ko_900': [('saved $|100', 'num'), ('only $|900', 'num')],
    'ko_810': [('saves |10', 'num'), ('only $|810', 'num')],
    'ko_15y': [('years-|15', 'num')],
    'ko_us46': [('From |1929', 'num'), ('to |1933', 'num'), ('lost |46', 'num')],
    'ko_87': [('in |1990', 'num'), ('fell |87', 'num')],
    'ko_wealth': [('to |three', 'card'), ('of |1989', 'num')],
    'ko_us1929': [('to |one', 'card'), ('of |1929', 'num')],
    'ko_6': [('than |6', 'num')],
    'ko_4': [('over |4', 'num')],
    'ko_exh5': [('(|4', 'num'), ('(|16', 'num')],
    'ko_above': [('post-|1990', 'num')],
    'ko_55': [('above |5.5', 'num')],
    'ko_460': [('by |460', 'num'), ('or |92', 'num'), ('the |1990', 'num'), ('-|2005', 'num')],
    'ko_2000': [('over |2,000', 'num'), ('the |15', 'num')],
    'ko_bargain': [('spent |460', 'num'), ('buy |2,000', 'num')],
    'ko_1997': [('in |1997', 'num'), ('and |2001', 'num')],
    'ko_mistake': [('in |1997', 'num'), ('in |five', 'card'), ('by |68', 'num'), ('from |22', 'num'), ('in |1996', 'num'), ('to |38', 'num'), ('in |1999', 'num')],
    'ko_holy': [('Singapore, |2009', 'num')],
    'kr_head': [('Activity, |2', 'num'), (':|1998', 'num')],
    'kr_below1': [('below |1', 'num'), ('since |1991', 'num')],
    'kr_gap5': [('the |3.4', 'num'), ('in |1997', 'num'), ('than |5', 'num')],
    'kr_gap10': [('of |1998', 'num'), ('as |10', 'num')],
    'kr_415': [('about |4', 'num'), ('for |fifteen', 'card')],
    'kr_jgb': [('than |0.7', 'num')],
    'kr_jgbten': [('that |ten', 'card')],
    'bn_date': [('May |31', 'num'), (', |2003', 'num')],
    'bn_five': [('past |five', 'card'), ('between |4', 'num'), ('and |9', 'num')],
    'bn_defl': [('nearly |9', 'num'), ('fallen |5', 'num'), ('down |4', 'num')],
    'bn_1pct': [('past |five', 'card'), ('say, |1', 'num')],
    'bn_5above': [('year |2003', 'num'), ('approximately |5', 'num'), ('in |1998', 'num'), ('rising |1', 'num')],
    'bn_takahashi': [('early |1930', 'num')],
    'bn_77': [('March |1933', 'num'), ('by |77', 'num')],
    'rb_head': [('Datum: |1997', 'num'), ('-|08', 'num'), ('-|29', 'num')],
    'rb_kc': [('early |1990', 'num')],
    'rb_dereg': [('in |1985', 'num')],
    'rb_debt': [('only |five', 'card'), ('from |85', 'num'), ('to |135', 'num')],
    'rb_assets': [('the |1980', 'num'), ('over |125', 'num')],
    'rb_losses': [('of |12', 'num')],
    'rb_five': [('|five', 'card'), ('the |seven', 'card')],
    'rb_swing': [('about |8', 'num'), ('in |1990', 'num'), ('over |11', 'num'), ('in |1993', 'num'), ('almost |20', 'num'), ('only |three', 'card')],
    'rb_fixed': [('November |1992', 'num')],
    'rb_guar': [('September |1992', 'num')],
    'rb_4': [('over |4', 'num')],
    'rb_sl': [('the |1980', 'num')],
    'pf_title': [('|2002', 'num'), ('.|10', 'num'), ('.|30', 'num')],
    'pf_half': [('FY |2004', 'num')],
    'fsa_pdl': [('(Version |1.0', 'num')],
    'loc_mieno': [('Yasushi, |1924', 'num'), ('-|2012', 'num')],
    'loc_mieno_zh': [('康, |1924', 'num'), ('-|2012', 'num')],
    'loc_koo': [('b. |1954', 'num')],
    'loc_backstrom': [('Urban, |1954', 'num')],
}
# the rows whose every figure is read (a minus sign read where it stands before a figure)
ALL = ('ok_land99', 'ok_wwi_prices', 'ok_growth', 'ok_slow', 'ok_slowgdp', 'ok_m2', 'ok_spread', 'ok_fn13a', 'ok_fn13b', 'ok_250', 'ok_cpi90', 'nk_110', 'nk_jusen680', 'nk_hm', 'nk_hmjp', 'nk_ratio78', 'nk_swe132', 'ck_journal', 'ko_copy', 'bn_us32', 'rb_gdp', 'rb_unemp')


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


N_QUOTED = 194
# printed page = PDF page + offset
OFFSETS = {"okina_58": 394, "nakaso_58": -6, "chk_58": 1942, "koo_58": 18, "krug_58": 136, "pfr_58": 0}
COVER = "nakaso_58"                         # its cover (PDF p. 1) and the back of the cover (PDF p. 2) are cited
WEB = ("plaza_58", "louvre_58", "bern_58", "riks_58", "fsaterms_58", "bojterms_58")
ONEPAGE = ("bojapi_58", "nomura_58")        # one-page documents cited as 'PDF p. 1'
SQUASHED = ("krug_58",)                     # a text layer that drops the spaces between some words


def offset_words(off: int) -> str:
    return "printed page = PDF page" + (f" {'+' if off > 0 else '-'} {abs(off)}" if off else "")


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
    assert "English cardinals" in notes and all(f"'{w}'" in notes for w in ("two", "three"))
    assert "every figure of the quotation for the rows the script lists in ALL" in notes
    assert set(src) == set(df["file"]), sorted(set(src) ^ set(df["file"]))
    # printed pages against PDF pages
    for key, off in OFFSETS.items():
        v = version(key)
        assert offset_words(off) in v, key
        for r in df[df["file"] == key].itertuples():
            g = re.fullmatch(r"(?:p\. (\d+)|the cover|title page) \(PDF p\. (\d+)\)", r.juan)
            assert g, (r.id, r.juan)
            if g.group(1):
                assert int(g.group(1)) == int(g.group(2)) + off, (r.id, r.juan)
            else:
                assert key == COVER and int(g.group(2)) + off < 1, (r.id, r.juan)  # before the first printed page
    assert "printed page = PDF page)" in version("pfr_58")
    for r in df.itertuples():
        fmt = src[r.file]["format"]
        if r.file in WEB:
            assert r.juan == "web page" and fmt == "html", (r.id, r.juan)
        if r.file in ONEPAGE:
            assert r.juan == "PDF p. 1" and fmt == "pdf", (r.id, r.juan)
        if fmt == "json":
            assert r.juan == "authority record" and r.file.startswith("loc_"), (r.id, r.juan)
        if fmt == "pdf" and r.file not in ONEPAGE:
            assert r.file in OFFSETS, r.id
    for key in SQUASHED:
        assert "spaces and hyphens are removed" in version(key), key
    print(f"ok {len(df)} rows; {len(READINGS)} read by rules, {len(ALL)} read whole")


# ---------------------------------------------------------------------------------------------------
# 2. The quotations of the text: each “…” is a rendering of words of rows
TRANSLATIONS = {
    "干柴": ("ok_drywood",),
    "僵尸": ("ck_sham",),
    "不负责任": ("kr_irresp",),
    "失去的十年": ("kaw_doubt", "hpa_abs3"),
}
# the words of the source each rendering renders, in the quotation
KEYWORDS = {
    "ok_drywood": ['"dry wood"'],
    "ck_sham": ["(which we call zombies)"],
    "kr_irresp": ["promise to be irresponsible"],
    "kaw_doubt": ['"lost decade"'],
    "hpa_abs3": ["lost decade"],
}
# the titles of the text, in 《》, and the published titles of the rows
TITLES = {"《金融再生法》": ("nk_frl", "(Financial Reconstruction Law)"),
          "《金融再生计划》": ("pf_title", "Program for Financial Revival"),
          "《日本银行法》": ("bn_five", "the new Bank of Japan Law"),
          "《处于资产负债表衰退中的世界》": ("ko_title", "The world in balance sheet recession")}


def tex_text() -> str:
    return "\n".join(l for l in TEX.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("%"))


def text_quotations() -> list[str]:
    """The “…” of the text; the chapter's questions are in the guide and close the opening (checked by opening())."""
    t = tex_text().rstrip()
    assert t.endswith(NEXT), "the last words are not Chapter 59's question"
    assert t.count(GUIDE) == 2, "the questions are not in the guide and the opening"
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
    assert titles == set(TITLES), sorted(titles ^ set(TITLES))
    for title, (rid, words) in TITLES.items():
        has(rid, words)
    # the quotations are a small part of the text: at most two quoted words in a paragraph
    for para in t.split("\n"):
        assert len(re.findall(r"“[^”]*”", para)) <= 2, para[:60]
    print(f"ok {n} quotations of the text found in the snapshots ({len(used)} distinct); {len(TITLES)} titles")


# ---------------------------------------------------------------------------------------------------
# 3. Numbers: said() and the parts of the text it does not read
AMOUNT = re.compile(r"(\d[\d,]*(?:\.\d+)?)")
# what is not a number of the story: labels, citations, cross-references, the key equation (models() reads it), the
# sub- and superscripts of the math, the figures' labels, the codes of the series, the numbers of the parts of an
# example
MASKS = [re.compile(r"\\begin\{keyeq\}.*?\\end\{keyeq\}", re.DOTALL),
         re.compile(r"\\(?:label|cite|chref|secref|figref|tabref|exref|eqref|ref|nameref|url|fig)\{[^}]*\}"),
         re.compile(r"_\{[^}]*\}|_\d"),
         re.compile(r"\^\{[^}]*\}|\^\d"),
         re.compile(r"\{(?:fig|tab):[^}]*\}"),
         re.compile(r"\b(?:MADR1M|FXERM07|M2)\b"),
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


N_ARITHMETIC = 9


def arithmetic() -> None:
    """Every chain a = b (or a ≈ b) of the text's inline math whose parts are plain arithmetic holds, to the rounding of
    the printed result; a per cent sign divides by 100."""
    n = 0
    for m in re.finditer(r"\$([^$]*)\$", tex_text()):
        vals = []
        for part in re.split(r"=|\\approx", m.group(1)):
            e = part.replace("\\times", "*").replace("\\%", "*0.01").strip()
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


def pct(a: float, b: float) -> float:
    """a over b minus one, per cent."""
    return 100 * (a / b - 1)


# ---------------------------------------------------------------------------------------------------
# The model: the valuation formula of Okina et al. (their yield spread), checked by arithmetic
EQ_SPREAD = "P=\\frac{Z}{i+\\rho-g},\\qquad h\\equiv i-\\frac{Z}{P}=g-\\rho .\\label{eq:japanbubble-spread}"
I_SET = 8.0                                 # ex:japanbubble-spread: the long-term rate, a teaching input (本书的设定)
G_BACK = 5.3                                # growth back to the 1984-93 average


def price(Z: float, i: float, rho: float, g: float) -> float:
    """The present value of profits Z growing at g, discounted at i + rho (per cent): Z / (i + rho - g)."""
    assert i + rho > g
    return Z / ((i + rho - g) / 100)


def models() -> None:
    t = tex_text()
    assert "\\begin{keyeq}\n" + EQ_SPREAD + "\n\\end{keyeq}" in t
    # h = i - Z/P = g - rho for any i, rho, g with i + rho > g
    for i, rho, g in ((8, 2, 8), (5, 3, 2), (6.5, 1, 4)):
        P = price(1.0, i, rho, g)
        assert abs((i - 100 * 1.0 / P) - (g - rho)) < 1e-9
    # the claims: rho and i fixed, higher g -> higher P and larger h; lower rho (i fixed) -> larger h, higher P
    assert price(1, 8, 2, 7) > price(1, 8, 2, 6) and (7 - 2) > (6 - 2)
    assert price(1, 8, 1, 6) > price(1, 8, 2, 6) and (6 - 1) > (6 - 2)
    say("利率与风险溢价不变，预期增长越高，股价越高，收益差越大（本书的推导）")
    say("\\item 收益差 $h=g-\\rho$ 变大，$Z/P=i+\\rho-g$ 变小，股价上升。")
    print("ok the valuation formula and the claims made of it")


# ---------------------------------------------------------------------------------------------------
# The text, section by section
def guide(F, Y, Q):
    said("追踪广场协议（1985）、宽松的货币条件与 1980 年代后期的资产泡沫", F["pz_date"][1], 1980)
    said("描述 1990 年以后股价与地价的崩溃", F["ok_land"][0])
    said("僵尸企业（Caballero, Hoshi \\& Kashyap 2008）", F["ck_journal"][0])
    said("为第 66、67 章讨论零利率与收益率曲线控制做铺垫", 66, 67)
    assert "\\label{ch:zlb}" in chapter("ch66_zlb") and "\\label{ch:abenomics}" in chapter("ch67_abenomics")
    assert "收益率曲线控制" in chapter("ch67_abenomics") and "零利率" in chapter("ch66_zlb")
    assert "\\guidequestion{" + GUIDE in tex_text()


def opening(F, Y, Q):
    # the Plaza: a Sunday
    has("pz_date", "September 22,1985", "met today")
    assert datetime.date(int(F["pz_date"][1]), month("pz_date", "September"), int(F["pz_date"][0])).weekday() == 6
    said("1985 年 9 月 22 日是星期日", F["pz_date"][1], 9, F["pz_date"][0])
    has("pz_title", "France, Germany, Japan, the United Kingdom, and the United States")
    has("pz_imbalance", "large and growing current account deficit", "to a lesser extent Germany")
    has("pz_orderly", "orderly appreciation of the main non-dollar currencies against the dollar is desirable")
    has("pz_yen", "with due attention to the yen rate")
    # the yen
    said("1985 年 9 月 1 美元合 236.91 日元，1987 年 2 月只合 153.49 日元，日元对美元升值了 54\\%",
         1985, 9, 1, fx("1985-09"), 1987, 2, fx("1987-02"), pct(fx("1985-09"), fx("1987-02")))
    # the Louvre
    has("lv_date", "February 22, 1987", "six major industrialized countries", "met today in Paris")
    has("lv_title", "Canada, France, Germany, Japan, United Kingdom, United States")
    said("1987 年 2 月 22 日，加拿大、法国、联邦德国、日本、英国与美国六个主要工业国", F["lv_date"][1],
         month("lv_date", "February"), F["lv_date"][0])
    assert F["lv_date"][2] == F["lv_title"][0] == 6
    has("lv_ranges", "within ranges broadly consistent with underlying economic fundamentals")
    has("lv_stability", "stability of exchange rates around current levels")
    has("lv_boj", "by one half percent on February 23")
    said("日本银行宣布在 2 月 23 日把贴现率降低半个百分点", month("lv_boj", "February"), F["lv_boj"][0])
    # Okina et al.
    has("ok_authors", "Kunio Okina, Masaaki Shirakawa, and Shigenori Shiratsuka")
    assert "February 2001" in version("okina_58")
    said("Okina、Shirakawa 与 Shiratsuka 2001 年回顾了这段历史", 2001)
    said("日经 225 指数从 1986 年起越涨越快", *F["ok_n225"])
    has("ok_nikkei", "at end-1989", "September 1985")
    said("它在 1989 年底到达 38,915 日元的顶峰，是 1985 年 9 月广场协议时（12,598 日元）的 3.1 倍", F["ok_nikkei"][1],
         F["ok_nikkei"][0], F["ok_nikkei"][3], month("ok_nikkei", "September"), F["ok_nikkei"][4], F["ok_nikkei"][2])
    assert abs(F["ok_nikkei"][0] / F["ok_nikkei"][4] - F["ok_nikkei"][2]) < 0.05
    has("ok_land", "peak in September 1990", "almost four times", "September 1985")
    said("城市地价指数 1990 年 9 月见顶，几乎是 1985 年 9 月的四倍", F["ok_land"][0], 9, F["ok_land"][2], 9)
    has("ok_fall92", "August 1992", "more than 60 percent below the peak")
    has("ok_bottom98", "October 1998")
    said("1992 年 8 月，股价跌到 14,309 日元，比顶峰低六成以上，1998 年 10 月又创下 12,879 日元的低点", F["ok_fall92"][1],
         month("ok_fall92", "August"), F["ok_fall92"][0], F["ok_bottom98"][1], month("ok_bottom98", "October"),
         F["ok_bottom98"][0])
    has("ok_land99", "in 1999 were some 20 percent lower than in September 1985", "some 80 percent lower than the peak")
    said("1999 年的地价比 1985 年 9 月还低约 20\\%，比顶峰低约 80\\%", F["ok_land99"][0], F["ok_land99"][2], 9,
         F["ok_land99"][1], F["ok_land99"][3])
    # Nakaso
    has("nk_title", "October 2001", "how the Bank of Japan responded")
    said("Nakaso 2001 年回顾日本银行在这场危机里的应对", F["nk_title"][2])
    has("nk_110", "Up to March 2000", "deposit-taking institutions were dissolved")
    said("到 2000 年 3 月，按存款保险制度处理掉的存款类金融机构有 110 家", F["nk_110"][0], month("nk_110", "March"),
         F["nk_110"][1])
    has("nk_86", "from April 1992 to March 2000")
    said("1992 年 4 月到 2000 年 3 月，处理不良债权一共花了 86 万亿日元，相当于 GDP 的 17\\%", F["nk_86"][0],
         month("nk_86", "April"), F["nk_86"][1], month("nk_86", "March"), F["nk_86"][2], F["nk_86"][3])
    said("日本的实际 GDP 1986—1990 年平均每年增长 5.0\\%，1991—2000 年只有 1.3\\%（本书的计算）", 1986, 1990,
         mean_growth("jpn_gdp", 1986, 1990), 1991, 2000, mean_growth("jpn_gdp", 1991, 2000))
    # Chapter 57's ending
    u = unemp()
    assert u.loc[1990:2025, "JPN"].idxmax() == 2002 and u.loc[1990:2025, "JPN"].max() < 10   # 没有升到两位数
    said("日本的失业率 1990 年是 2.1\\%，泡沫破裂以后 2002 年最高也只到 5.4\\%", 1990, u.loc[1990, "JPN"], 2002,
         u.loc[2002, "JPN"])
    assert paragraph("\\chref{ch:labor}在结尾留下的也是这件事。").endswith("两个问题由此而来：" + GUIDE)


ODR_TABLE = [("1986 年 1 月 30 日", "ok_t2_jan86", "1986-01", "January", "5.0 $\\to$ 4.5"),
             ("1986 年 3 月 10 日", "ok_t2_mar86", "1986-03", "March", "4.5 $\\to$ 4.0"),
             ("1986 年 4 月 21 日", "ok_t2_apr86", "1986-04", "April", "4.0 $\\to$ 3.5"),
             ("1986 年 11 月 1 日", "ok_t2_nov86", "1986-11", "November", "3.5 $\\to$ 3.0"),
             ("1987 年 2 月 23 日", "ok_t2_feb87", "1987-02", "February", "3.0 $\\to$ 2.5"),
             ("1990 年 3 月 20 日", "ok_t7_mar90", "1990-03", "March", "4.25 $\\to$ 5.25"),
             ("1990 年 8 月 30 日", "ok_t7_aug90", "1990-08", "August", "5.25 $\\to$ 6.0")]


def table_odr(F):
    """Table tab:japanbubble-odr: the dates and rates of Okina et al.'s tables 2 and 7, the three changes of 1989 by
    the month, all against the Bank of Japan's end-of-month series: ten changes in 1986-1990."""
    d = boj().loc["1985-12":"1990-12", "discount_rate"]
    changes = [(mo, float(d.iloc[k - 1]), float(v)) for k, (mo, v) in enumerate(d.items()) if k and v != d.iloc[k - 1]]
    assert len(changes) == 10, changes
    said("\\caption{公定贴现率的十次调整，1986—1990 年}", 1986, 1990)
    by_month = {mo: (a, b) for mo, a, b in changes}
    for words, rid, mo, name, rates in ODR_TABLE:
        day, year, old, new = F[rid]
        assert (old, new) == by_month[mo], (rid, by_month[mo])
        has(rid, f"{name} {day:.0f}, {year:.0f}")
        said(f"{words} & {rates} &", year, month(rid, name), day, old, new)
    # 1989: the table gives the month only, though Okina's table 7 has the day (rows ok_t7_may89/oct89/dec89)
    for rid, mo in (("ok_t7_may89", "1989-05"), ("ok_t7_oct89", "1989-10"), ("ok_t7_dec89", "1989-12")):
        assert tuple(F[rid][2:]) == by_month[mo] and F[rid][1] == 1989, (rid, by_month[mo])
    say("1989 年的三次只写月份")
    has("ok_may89", "May 1989", "from 2.5 percent to 3.25 percent")
    has("ok_hikes", "October and December 1989, by 0.5 percentage point each time")
    assert by_month["1989-05"] == (F["ok_may89"][1], F["ok_may89"][2])
    assert by_month["1989-10"][1] - by_month["1989-10"][0] == F["ok_hikes"][1]
    assert by_month["1989-12"][1] - by_month["1989-12"][0] == F["ok_hikes"][1]
    said("1989 年 5 月 & 2.5 $\\to$ 3.25 & 消费税开征一个月以后", 1989, 5, *by_month["1989-05"])
    has("ok_may89", "a month after the introduction of the consumption tax")
    said("1989 年 10 月 & 3.25 $\\to$ 3.75 &", 1989, 10, *by_month["1989-10"])
    said("1989 年 12 月 & 3.75 $\\to$ 4.25 &", 1989, 12, *by_month["1989-12"])
    # the right column
    has("ok_t2_nov86", "A joint announcement on the stability of foreign exchange rates by Finance Minister")
    say("& 日本大藏大臣与美国财政部长就汇率稳定发表联合声明 \\\\")
    has("ok_t2_feb87", "The Louvre Accord was agreed on the announcement date")
    say("& 宣布降息的当天达成卢浮宫协议 \\\\")
    has("ok_t7_mar90", "The MOF published an instruction on limiting real estate related bank lending in March.")
    say("& 大藏省当月发出限制不动产贷款的指示 \\\\")
    said("生效日与右栏据 Okina、Shirakawa 与 Shiratsuka 的表 2 与表 7 以及正文", 2, 7)
    has("ok_t2_jan86", "January 30, 1986")
    assert column("note")["ok_t2_jan86"].startswith("Table 2") and column("note")["ok_t7_mar90"].startswith("Table 7")
    # Okina et al.'s Table 7 prints the days (May 31, October 11, December 25); the rows keep the months only, so the table
    # writes the months only
    assert all("1989" in quotes()[rid] and not re.search(r"[A-Z][a-z]+ \d{1,2}, 1989", quotes()[rid])
               for rid in ("ok_may89", "ok_hikes"))
    said("1989 年的三次只写月份，贴现率按日本银行时间序列数据检索网站的序列 MADR1M（月末值）核对", 1989)
    assert sum(mo.startswith("1989") for mo, _, _ in changes) == 3
    print("ok the table of the discount rate: ten changes in 1986-1990, as the Bank of Japan's series has them")


def world(F, Y, Q):
    has("ok_coord", "strongly influenced by the framework of international policy coordination")
    has("ok_cuts", "five times for a total of 2.5 percentage points between January 1986 and February 1987")
    said("1986 年 1 月到 1987 年 2 月，日本银行五次降低公定贴现率，共降了 2.5 个百分点", F["ok_cuts"][2],
         month("ok_cuts", "January"), F["ok_cuts"][3], month("ok_cuts", "February"), F["ok_cuts"][1])
    assert F["ok_cuts"][0] == 5 and odr("1985-12") - odr("1987-02") == F["ok_cuts"][1]
    has("ok_onlyfirst", "only the first was at the pure instigation of the BOJ")
    has("ok_held", "about two years and three months from February 1987 to May 1989")
    said("2.5\\% 是当时最低的贴现率，从 1987 年 2 月一直维持到 1989 年 5 月，约两年零三个月", F["ok_held"][0],
         F["ok_held"][3], month("ok_held", "February"), F["ok_held"][4], month("ok_held", "May"))
    assert boj().loc["1987-02":"1989-04", "discount_rate"].eq(2.5).all()
    assert boj().loc["1980-01":"1987-01", "discount_rate"].min() > 2.5               # 当时最低
    table_odr(F)
    has("ok_endaka", "recession due to the rapid appreciation of the yen after the Plaza Agreement")
    g = {y: growth("jpn_gdp", y) for y in range(1986, 1991)}
    assert min(g, key=g.get) == 1986
    said("1986 年的实际增长率只有 2.8\\%，是 1986—1990 年里最低的（本书的核对）", 1986, g[1986], 1986, 1990)
    has("ok_yenpref", "especially preventing the yen's appreciation")
    has("ok_catalyst", "catalyst", "to entice the United States into coordinated intervention")
    has("ok_surplus", "current account surplus should be reduced by expanding domestic demand")
    has("ok_nakasone", "in May 1987", "referred to the BOJ's short-term interest rate operations")
    said("1987 年 5 月日美首脑会谈的联合声明", F["ok_nakasone"][0], month("ok_nakasone", "May"))
    # Mieno
    has("loc_mieno", "Mieno, Yasushi, 1924-2012")
    assert F["loc_mieno"] == F["loc_mieno_zh"]
    has("nk_mieno_when", "the then Governor of the Bank of Japan, Yasushi Mieno")
    said("三重野康（Yasushi Mieno，1924—2012）1994 年时任日本银行总裁", *F["loc_mieno"], F["nk_mieno_when"][0])
    has("ok_mieno_ref", "Mieno [2000], p. 206")
    noted("ok_pledge", "Mieno 2000, p. 206", "the authors' translation")
    said("他 2000 年写道", F["ok_mieno_ref"][0])
    has("ok_pledge", "regarded as an international pledge", "contradicting the international pledge")
    # financial deregulation
    said("\\chref{ch:eastasia}讲过，高速增长时期日本的存款利率受管制，实际利率直到 1983 年都是负的", 1983)
    has("ok_depdereg", "Gradual deregulation of interest rates on deposits commenced from 1985")
    said("存款利率从 1985 年起逐步放开", F["ok_depdereg"][0])
    has("ok_phased", "phased entry into the securities business")
    has("ok_aggr", "loans to small firms backed by property and also property-related loans")
    has("nk_convoy", "not to undermine the viability of the weakest banks")
    has("nk_never", "banks would never be allowed to fail under the convoy system")
    has("ok_creditor", "41 percent at the peak (in the fourth quarter of 1989)")
    said("它们在国际银行贷款中的份额在 1989 年第 4 季达到顶峰，为 41\\%", F["ok_creditor"][1], 4, F["ok_creditor"][0])


def bubble(F, Y, Q):
    has("ok_threef", "a rapid rise in asset prices, the overheating of economic activity, and a sizable increase in money")
    has("ok_period", "the four years from 1987 through 1990")
    said("他们把 1987 年到 1990 年这四年定为泡沫时期", F["ok_period"][1], F["ok_period"][2])
    has("ok_gains", "452 percent of nominal GDP for the 1986-89 period", "193 percent recorded for the 1972-73 period",
        "159 percent of nominal GDP for the 1990-93 period")
    said("1986—1989 年股票与土地的资本收益合计相当于名义 GDP 的 452\\%，远高于 1972—1973 年的 193\\%", F["ok_gains"][1],
         1989, F["ok_gains"][0], F["ok_gains"][3], 1973, F["ok_gains"][2])
    said("1990—1993 年的资本损失相当于名义 GDP 的 159\\%", F["ok_gains"][5], 1993, F["ok_gains"][4])
    has("ok_landidx", "Urban Land Price Index (six major cities, commercial areas) of the Japan Real Estate Institute")
    L = land()
    noted_land = load_snapshot(LAND)[1]["notes"]
    assert "Okina, Shirakawa and Shiratsuka (2001) use the same index" in noted_land
    said("六大城市商业用地的地价 1985 年 9 月末是 183.7，1990 年 9 月末是 688.2，五年涨到 3.7 倍", 1985, 9,
         L.loc["1985-Q3", "six_cities"], 1990, 9, L.loc["1990-Q3", "six_cities"],
         L.loc["1990-Q3", "six_cities"] / L.loc["1985-Q3", "six_cities"])
    assert L["six_cities"].idxmax() == "1990-Q3"                                     # Okina: the peak in September 1990
    said("全国城市商业用地的指数同期只从 222.0 涨到 383.5，是 1.7 倍（本书的核对）", L.loc["1985-Q3", "all_urban"],
         L.loc["1990-Q3", "all_urban"], L.loc["1990-Q3", "all_urban"] / L.loc["1985-Q3", "all_urban"])
    assert L["all_urban"].idxmax() == "1991-Q3"
    said("它在 1991 年 9 月末才到达顶峰 396.2", 1991, 9, L.loc["1991-Q3", "all_urban"])
    said("\\fig{jb_bubble}{广场协议以后。(a) 日元对美元的汇率（日元/美元，月平均），1980—2000 年。(b) 公定贴现率（月末，\\%），"
         "1980—2000 年。(c) 商业用地的城市地价指数，1980—2025 年，每年 3 月末与 9 月末，以 1985 年 9 月末为 100", 1980, 2000,
         1980, 2000, 1980, 2025, 3, 9, 1985, 9, 100)
    # activity
    has("ok_expansion", "four years and three months (51 months) until February 1991")
    said("泡沫时期的扩张持续了四年零三个月，即 51 个月，到 1991 年 2 月", F["ok_expansion"][2], F["ok_expansion"][3],
         month("ok_expansion", "February"))
    assert 12 * F["ok_expansion"][0] + F["ok_expansion"][1] == F["ok_expansion"][2]
    said("这期间实际 GDP 与工业生产平均每年分别增长 5.5\\% 与 7.2\\%", *F["ok_growth"])
    said("企业设备投资一直占 GDP 的近 20\\%", F["ok_bfi"][0])
    has("ok_m2", "exceeded 10 percent in April-June 1987")
    said("货币存量（M2 加存单）的增长率逐步加快，1987 年 4—6 月超过 10\\%", F["ok_m2"][1], 4, 6, F["ok_m2"][0])
    has("ok_credit14", "bank borrowing, straight corporate bonds", "equity increase", "close to 14 percent on a year")
    said("企业与家庭部门的融资，即银行借款、各种公司债与增资之和，从 1988 年前后迅速增加，1989 年同比增长接近 14\\%",
         F["ok_credit14"][0], F["ok_credit14"][2], F["ok_credit14"][1])
    # prices
    said("1988 年消费价格的年通胀率是 0.7\\%", F["ok_cpi88"][1], F["ok_cpi88"][0])
    has("ok_wpi88", "for the third quarter being -0.7 percent and 0.2 percent")
    assert Y["ok_wpi88"] == 1988
    said("1988 年第 3 季，国内批发价格同比下降 0.7\\%，消费价格只涨 0.2\\%", Y["ok_wpi88"], 3, *F["ok_wpi88"])
    has("ok_cpi89", "1.1 percent in March 1989, immediately before the introduction of the consumption tax")
    said("1989 年 3 月，即消费税开征前夕，消费价格同比涨 1.1\\%", F["ok_cpi89"][1], month("ok_cpi89", "March"),
         F["ok_cpi89"][0])
    has("ok_cpi90", "2 percent in April 1990 and 3 percent in November 1990")
    said("到 1990 年 4 月才涨到 2\\%，11 月到 3\\%", F["ok_cpi90"][1], month("ok_cpi90", "April"), F["ok_cpi90"][0],
         month("ok_cpi90", "November"), F["ok_cpi90"][2])
    a = ameco()["jpn_deflator"]
    assert a.loc[1987] < a.loc[1986]
    said("GDP 平减指数 1987 年比 1986 年还略低，1988 年只比 1986 年高 0.2\\%（本书的核对）", 1987, 1986, 1988, 1986,
         pct(a.loc[1988], a.loc[1986]))
    # the yield spread
    has("ok_spreaddef", "subtracting the yield on stocks (expected profits/share price) from long-term interest rates")
    has("ok_spreadeq", "equal to the difference between expected growth rate and risk premium")
    has("ok_spread", "below 2 percent at the beginning of 1987", "from around 1988", "some 6 percent in 1990")
    said("股票的收益差在 1987 年初缩到 2\\% 以下，从 1988 年前后回升，1990 年扩大到 6\\% 左右", F["ok_spread"][1],
         F["ok_spread"][0], F["ok_spread"][2], F["ok_spread"][4], F["ok_spread"][3])
    said("假定风险溢价是 2\\%，1990 年预期的名义 GDP 增长率就高达 8\\%", F["ok_premium"][0], F["ok_growth8"][0],
         F["ok_growth8"][1])
    assert F["ok_spread"][3] + F["ok_premium"][0] == F["ok_growth8"][1]           # g = h + rho
    has("ok_notposs", "almost impossible to believe", "close to 8 percent")
    said("以当时的低通胀，很难相信名义 GDP 的潜在增长率接近 8\\%", F["ok_notposs"][0])
    said("1990 年收益差这么高，更自然的解释是乐观的预期在膨胀", F["ok_bullish"][0])
    has("ok_bullish", "intensification of bullish expectations")
    example_spread(F)
    # the causes
    has("ok_nosingle", "no single factor was responsible")
    has("ok_chem", "in a similar way as in a chemical reaction")
    has("ok_fivef", "aggressive bank behavior", "protracted monetary easing", "overconfidence in Japan")
    has("ok_finger", "it would likely be the aggressive behavior of financial institutions")
    has("ok_250", "The National Land Agency (1985)", "250 skyscrapers")
    said("国土厅 1985 年预测，东京的办公楼需求将增加相当于 250 座摩天大楼的面积", *F["ok_250"])
    # the bubble after the First World War
    has("ok_wwi_335", "an estimate only exists for those on land", "335 percent of GNP")
    has("ok_wwi_land", "during 1913-19", "43 percent of GNP during 1924-30")
    said("那一次只有土地资本收益的估计，1913—1919 年相当于 GNP 的 335\\%，1924—1930 年的资本损失相当于 GNP 的 43\\%",
         F["ok_wwi_land"][0], 1919, F["ok_wwi_335"][0], F["ok_wwi_land"][2], 1930, F["ok_wwi_land"][1])
    has("ok_wwi_prices", "Prices as well as stock prices hit a peak in the first quarter of 1920",
        "declined more than 20 percent toward 1921")
    said("物价与股价在 1920 年第 1 季见顶，此后到 1921 年下跌了 20\\% 以上", F["ok_wwi_prices"][0], 1,
         F["ok_wwi_prices"][2], F["ok_wwi_prices"][1])
    has("ok_land8689", "367 percent of GDP during the bubble period", "107 percent of GDP after the bursting")
    said("1980 年代后期，土地的资本收益相当于 GDP 的 367\\%，泡沫破裂后的资本损失相当于 GDP 的 107\\%",
         F["ok_wwi_concl"][0], *F["ok_land8689"])
    has("ok_wwi_concl", "the magnitude of the asset bubble was larger", "the decline in economic activity after the "
        "bursting of the bubble was smaller")


def example_spread(F):
    """ex:japanbubble-spread: the yield spread of 1990 and what it implies."""
    h, rho = F["ok_spread"][3], F["ok_premium"][0]
    g = h + rho
    a1, a2 = F["ok_fn13a"], F["ok_fn13b"]
    has("ok_fn13a", "the 10 years 1984 through 1993 (5.3 percent)", "average yield spread (3.4 percent), it is 1.9")
    has("ok_fn13b", "nominal growth rate of 1994 (6.9 percent)", "(4.5 percent), it is 2.4 percent")
    noted("ok_fn13a", "footnote")
    said("\\begin{example}{1990 年的收益差}", 1990)
    said("收益差 $h=6\\%$。（1）风险溢价 $\\rho=2\\%$ 时，市场预期的增长率是多少？", h, rho)
    said("1984—1993 年这 10 年名义增长率的平均 5.3\\% 减去收益差的平均 3.4\\%；1994 年的名义增长率 6.9\\% 减去当年的收益差 "
         "4.5\\%", a1[1], a1[2], a1[0], a1[3], a1[4], a2[0], a2[1], a2[2])
    said("（3）长期利率取 8\\%（本书的设定），股票的收益率与市盈率是多少？若预期增长从 8\\% 回到 5.3\\%", I_SET, g, G_BACK)
    assert G_BACK == a1[3]
    said("$g=h+\\rho=6+2=8$，即 8\\%", h, rho, g, g)
    said("$5.3-3.4=1.9$，$6.9-4.5=2.4$，即 1.9\\% 与 2.4\\%", a1[3], a1[4], a1[5], a2[1], a2[2], a2[3], a1[5], a2[3])
    assert abs(a1[3] - a1[4] - a1[5]) < 1e-9 and abs(a2[1] - a2[2] - a2[3]) < 1e-9
    said("取 2\\% 是两者之间的整数", rho)
    assert a1[5] < rho < a2[3]
    yp = I_SET - h                                                  # Z/P = i - h
    pe = 100 / yp
    said("$Z/P=i-h=8-6=2$，即 2\\%，市盈率是 50 倍", I_SET, h, yp, yp, pe)
    yp2 = I_SET + rho - G_BACK
    ratio = price(1, I_SET, rho, G_BACK) / price(1, I_SET, rho, g)
    said("预期增长降到 5.3\\% 时，$Z/P=i+\\rho-g=8+2-5.3=4.7$，即 4.7\\%，股价变为原来的 $2/4.7\\approx0.426$，跌了 57\\%",
         G_BACK, I_SET, rho, G_BACK, yp2, yp2, yp, yp2, ratio, 100 * (1 - ratio))
    assert ratio < 0.5                                              # 跌掉一半以上


def burst(F, Y, Q):
    has("ok_summer86", "in the summer of 1986", "massive increase in money supply and the rapid rise in asset prices")
    said("1986 年夏天，日本银行已经对货币供应的大幅增加与资产价格的急涨表示担忧", F["ok_summer86"][0])
    has("ok_drywood", "easily ignite inflation")
    has("ok_aug87", "at the end of August 1987 when it began guiding market interest rates to a higher level")
    said("1987 年 8 月底，日本银行开始把市场利率往上引", F["ok_aug87"][0], month("ok_aug87", "August"))
    has("ok_cd", "on October 19, immediately before Black Monday", "three-month CDs was 4.920 percent",
        "0.84 percentage point higher than the level at the end of August")
    assert datetime.date(int(F["ok_aug87"][0]), 10, int(F["ok_cd"][0])).weekday() == 0      # Black Monday: a Monday
    said("到 10 月 19 日，即美国黑色星期一的前夕，新发三个月期存单的市场利率是 4.92\\%，比 8 月底高出 0.84 个百分点",
         month("ok_cd", "October"), F["ok_cd"][0], F["ok_cd"][1], month("ok_cd", "August"), F["ok_cd"][2])
    has("ok_blackmon", "suspending monetary operations to guide interest rates to a higher level")
    has("ok_persuade", "In 1989, the BOJ began seriously addressing", "could not succeed in persuading")
    said("1989 年，日本银行开始认真考虑提高贴现率", F["ok_persuade"][0])
    said("加息终于在 1989 年 5 月到来。这时消费税已经开征一个月，贴现率从 2.5\\% 提高到 3.25\\%", F["ok_may89"][0],
         month("ok_may89", "May"), F["ok_may89"][1], F["ok_may89"][2])
    has("ok_hikes", "two more times in March and August 1990")
    said("10 月与 12 月又各提高 0.5 个百分点，1990 年 3 月与 8 月再提高两次", month("ok_hikes", "October"),
         month("ok_hikes", "December"), F["ok_hikes"][1], F["ok_hikes"][3], month("ok_hikes", "March"),
         month("ok_hikes", "August"))
    has("ok_hikes90", "one percentage point in March and 0.75 percentage point in August")
    said("1990 年的两次幅度较大，3 月是 1 个百分点，8 月是 0.75 个百分点，贴现率到了 6.0\\%", F["ok_hikes90"][1], 3,
         F["ok_hikes90"][2], 8, F["ok_hikes90"][3], F["ok_t7_aug90"][3])
    assert odr("1990-08") - odr("1990-02") == F["ok_hikes90"][2] + F["ok_hikes90"][3]
    has("ok_mof90", "In March 1990, MOF issued a directive and guideline",
        "except for lending to public housing land development institutions")
    said("1990 年 3 月，大藏省发出指示与指引", F["ok_mof90"][0], month("ok_mof90", "March"))
    has("ok_coincide", "almost coincided with the bursting of the bubble")
    has("ok_half", "raised in August 1990", "half the level of their peak")
    noted("ok_half", "'Approximately one month after' begins the sentence")         # 以后约一个月, not at the hike
    said("1990 年 8 月贴现率提高以后约一个月，股价已经跌到顶峰的一半", F["ok_half"][0], month("ok_half", "August"))
    has("ok_land91", "began to fall from around 1991")
    said("地价的下跌晚于股价，大约从 1991 年开始", F["ok_land91"][0])
    L = land()
    lo6 = L["six_cities"].idxmin()
    assert lo6 == "2004-Q3" and L.loc[lo6, "six_cities"] < L.loc["1985-Q3", "six_cities"] / 2   # 比 1985 年 9 月还低一半
    said("六大城市商业用地的地价从 1990 年 9 月末的 688.2 跌到 2004 年 9 月末的 89.5，跌掉 87\\%，比 1985 年 9 月还低一半",
         1990, 9, L.loc["1990-Q3", "six_cities"], 2004, 9, L.loc[lo6, "six_cities"],
         -pct(L.loc[lo6, "six_cities"], L.loc["1990-Q3", "six_cities"]), 1985, 9)
    lou = L["all_urban"].idxmin()
    assert lou == "2016-Q1"
    said("全国城市商业用地的指数从 1991 年 9 月末的 396.2 一路跌到 2016 年 3 月末的 86.2，跌掉 78\\%（本书的计算）", 1991, 9,
         L.loc["1991-Q3", "all_urban"], 2016, 3, L.loc[lou, "all_urban"],
         -pct(L.loc[lou, "all_urban"], L.loc["1991-Q3", "all_urban"]))
    has("ok_slow", "32 months (from February 1991 to October 1993)")
    said("经济放缓从 1991 年 2 月持续到 1993 年 10 月，共 32 个月，实际 GDP 平均每年只增长 0.8\\%，工业生产每年下降 5.2\\%",
         F["ok_slow"][1], month("ok_slow", "February"), F["ok_slow"][2], month("ok_slow", "October"), F["ok_slow"][0],
         *F["ok_slowgdp"])
    has("ok_slowgdp", "industrial production declined 5.2 percent annually")
    has("nk_gdppos", "positive growth through 1992-94", "temporary pickup in 1995-96")
    said("Nakaso 说，1992—1994 年实际 GDP 保持正增长，1995—1996 年还一度回升", F["nk_gdppos"][0], 1994,
         F["nk_gdppos"][1], 1996)
    has("nk_optimism", "a general optimism")


def banks(F, Y, Q):
    has("nk_disclose", "virtually non-existent before 1992")
    said("Nakaso 说，1992 年以前几乎没有关于不良债权的公开披露", F["nk_disclose"][0])
    has("nk_npl68", "soared to 6-8% of GDP")
    said("后来查明，不良债权高达 GDP 的 6\\%—8\\%", F["nk_npl68"][0], F["nk_npl68"][1])
    has("nk_dic300", "an insurance fund of ¥300 billion", "far smaller than what would be required")
    said("存款保险机构当时只有 3,000 亿日元的保险基金", 10 * F["nk_dic300"][0])
    has("nk_quadruple", "creating new waves of NPLs year after year")
    has("nk_mieno1", "It is not the business of the central bank to save all financial institutions from failure.")
    has("nk_mieno2", "failure of an institution that has reasons to fail is even necessary")
    said("1994 年 10 月，三重野康以日本银行总裁的身份发表了一篇关于金融体系的讲话", F["nk_mieno_when"][0],
         month("nk_mieno_when", "October"))
    has("nk_kyowa", "On 9 December 1994, two urban credit cooperatives, Tokyo Kyowa and Anzen, failed.")
    said("两个月后的 12 月 9 日，东京协和与安全两家城市信用合作社倒闭", month("nk_kyowa", "December"), F["nk_kyowa"][0])
    has("nk_criticism", "using the central bank's funds")
    has("nk_daiwa", "In September 1995, Daiwa Bank, an internationally active city bank", "approximately $1.1 billion",
        "an employee at its New York branch")
    said("1995 年 9 月，在国际上开展业务的城市银行大和银行宣布，纽约分行一名雇员的欺诈让它损失了约 11 亿美元",
         F["nk_daiwa"][0], month("nk_daiwa", "September"), 10 * F["nk_daiwa"][1])
    # the jusen
    has("nk_jusen", "seven jusen companies", "¥6,410 billion by the MoF inspection in the summer of 1995")
    said("1995 年夏天大藏省检查，查出它们的损失共 6.41 万亿日元", F["nk_jusen"][2], F["nk_jusen"][1] / 1000)
    has("nk_jusen680", "The residual ¥680 billion ($6.7 billion)")
    said("其中的 6,800 亿日元（67 亿美元）要由纳税人的钱填补", 10 * F["nk_jusen680"][0], 10 * F["nk_jusen680"][1])
    has("nk_jusenfirst", "the first case in which taxpayers' money was used directly")
    has("nk_taboo", "almost a political taboo")
    has("ck_mof97", "in 1997, at least five years after the problem of nonperforming loans was recognized")
    said("直到 1997 年，即不良债权问题被认识到至少五年以后，大藏省还坚持说不需要公共资金来援助银行", F["ck_mof97"][0])
    # November 1997
    has("nk_weekly", "almost on a weekly basis in the month of November 1997")
    has("nk_nov97", "Sanyo Securities, Hokkaido Takushoku Bank, Yamaichi Securities and Tokuyo City Bank")
    said("1997 年 11 月，危机爆发了", F["nk_weekly"][0], month("nk_weekly", "November"))
    has("nk_sanyo", "(¥8.3 billion)")
    said("金额不大，只有 83 亿日元", 10 * F["nk_sanyo"][0])
    has("nk_firstdef", "the first default in the history of the interbank market")
    said("11 月 17 日，北海道拓殖银行宣布倒闭", 11, F["nk_htb"][0])
    has("nk_htb", "On 17 November, the failure of HTB was announced.")
    has("nk_yamaichi", "On 24 November 1997, about a week after the revelation of the off-the-book liabilities")
    said("11 月 24 日，在账外负债曝光约一周以后，山一证券宣布停止承接新业务", month("nk_yamaichi", "November"),
         F["nk_yamaichi"][0])
    has("nk_yam200", "more than ¥200 billion ($1.8 billion)")
    said("它的账外负债超过 2,000 亿日元（18 亿美元）", 10 * F["nk_yam200"][0], 10 * F["nk_yam200"][1])
    has("nk_tokuyo", "On 26 November 1997, the failure of Tokuyo City Bank was announced.")
    said("11 月 26 日，德阳城市银行宣布倒闭", month("nk_tokuyo", "November"), F["nk_tokuyo"][0])
    has("nk_queues", "long queues")
    has("nk_rumours", "Rumours and speculations spread", "mainly regional banks")
    say("当天又传言还有别的银行快要倒闭，传言针对的主要是地方银行")
    has("nk_closest", "closest to a systemic collapse")
    # public funds
    has("nk_feb98", "legislation in February 1998 that explicitly introduced public funds")
    has("nk_30tn", "¥30 trillion ($230 billion) of public funds including those for capital injection")
    said("1998 年 2 月立法，明确引入公共资金应对金融危机，可用的资金共 30 万亿日元（2,300 亿美元）", F["nk_feb98"][0],
         month("nk_feb98", "February"), F["nk_30tn"][0], 10 * F["nk_30tn"][1])
    has("nk_18", "on 30 March 1998 totalling ¥1.8 trillion")
    said("1998 年 3 月 30 日，所有大银行共获注资 1.8 万亿日元", F["nk_18"][1], month("nk_18", "March"), F["nk_18"][0],
         F["nk_18"][2])
    has("nk_toosmall", "far too small")
    has("nk_ltcb", "one of three long-term credit banks", "assets of ¥26 trillion ($240 billion)")
    said("资产有 26 万亿日元（2,400 亿美元）", F["nk_ltcb"][1], 10 * F["nk_ltcb"][2])
    has("nk_ltcbder", "actively engaged in derivatives", "¥50 trillion ($463 billion)", "notional principal basis")
    said("按名义本金计的合约有 50 万亿日元（4,630 亿美元）", F["nk_ltcbder"][0], 10 * F["nk_ltcbder"][1])
    has("nk_frl", "enabled the temporary nationalisation of troubled banks")
    has("nk_ltcbnat", "LTCB was nationalised in October 1998")
    said("长期信用银行 1998 年 10 月据此被国有化", F["nk_ltcbnat"][0], month("nk_ltcbnat", "October"))
    has("ok_60tn", "passed by the Diet in October 1998 provided ¥60 trillion (12 percent of nominal GDP)")
    said("国会 1998 年 10 月通过的金融再生立法提供了 60 万亿日元公共资金，相当于名义 GDP 的 12\\%", F["ok_60tn"][0],
         month("ok_60tn", "October"), F["ok_60tn"][1], F["ok_60tn"][2])
    said("这个数后来增加到 70 万亿日元，相当于 14\\%", *F["ok_70tn"])
    has("nk_75", "the major banks received a capital injection by the government totalling ¥7.5 trillion")
    said("大银行后来又从政府得到共 7.5 万亿日元的注资", F["nk_75"][0])
    # why so slow
    has("nk_eight", "not until March 1998, almost eight years after the bubble burst")
    said("直到 1998 年 3 月，即泡沫破裂差不多八年以后", F["nk_eight"][0], month("nk_eight", "March"))
    has("nk_myth", "the myth that big banks would never fail")
    has("nk_autumn", "the autumn crisis of 1997")
    said("直到 1997 年秋天的危机", F["nk_autumn"][0])
    has("nk_dilemma", "by openly calling for an improved safety net")
    has("nk_piecemeal", "continued with a piecemeal approach")
    has("nk_carry", "the carrying cost, or the opportunity cost, of holding NPLs was marginal")
    has("ck_deny", "to deny the existence of problems and delay any serious reforms")
    has("ck_weeks", "In February 1999, then Vice Minister of International Finance", '"would be over within a matter '
        'of weeks."')
    said("1999 年 2 月，大藏省主管国际事务的次官还被报道说", F["ck_weeks"][0], month("ck_weeks", "February"))
    has("ck_fsa02", "As late as 2002, the Financial Services Agency claimed")
    said("直到 2002 年，金融厅还声称日本的银行资本充足", F["ck_fsa02"][0])
    say("日本的宽容拖得更久，银行的损失一年一年地冒出来（本书的对照）")
    # the FSA's tables
    S = fsa()
    assert list(S.index) == list(range(1993, 2007))
    say("损失有多大？金融厅的数只是一个下限。")
    # the fiscal year: April to March (the flow of funds' and the FSA's metadata)
    assert "fiscal_year (April to March" in load_snapshot(FOF)[1]["series"]
    assert "fiscal_year = march - 1" in load_snapshot(FSA)[1]["series"]
    said("日本的财年从当年 4 月到次年 3 月", MONTHS.index("April") + 1, MONTHS.index("March") + 1)
    said("按 2006 年 8 月公布的表，1992—2005 财年全国银行的不良债权处置损失累计 96.8 万亿日元（本书的核对）", 2006, 8,
         S["fiscal_year"].min(), S["fiscal_year"].max(), S.loc[2006, "cumulative"])
    top = S.sort_values("losses").tail(3)
    assert sorted(top["fiscal_year"]) == [1995, 1997, 1998], top
    said("最多的三年是 1995、1997 与 1998 财年，各在 13.3 万亿到 13.6 万亿日元之间", 1995, 1997, 1998, top["losses"].min(),
         top["losses"].max())
    pk = S["risk_loans"].idxmax()
    assert pk == 2002
    assert "the risk management loans are the loans to bankrupt borrowers and the delinquent loans to March 1995" in \
        load_snapshot(FSA)[1]["notes"]
    say("风险管理债权是银行披露的问题贷款，起初只算对破产企业的贷款与延滞贷款。")
    said("它的余额在 2002 年 3 月末到达顶峰，为 42.0 万亿日元（本书的核对）", pk, 3, S.loc[pk, "risk_loans"])
    assert (S.loc[:1995, "risk_loans"] == S.loc[:1995, "risk_loans_major"]).all()
    assert "the figures to March 1995 (7年3月期) cover city, long-term credit and trust banks" in load_snapshot(FSA)[1]["notes"]
    said("1995 年 3 月以前的数只含城市银行、长期信用银行与信托银行", 1995, 3)
    said("风险管理债权的口径 1996 年 3 月放宽过一次，1998 年 3 月起看来又变了（本书的解读）", 1996, 3, 1998, 3)
    assert "add the loans with reduced interest in March 1996 and March 1997 (note 10)" in load_snapshot(FSA)[1]["notes"]
    has("nk_657", "¥65.7 trillion of loan losses during the years from FY 1992 to FY 1999",
        "13.2 times as large as the average annual operating profit")
    said("1992—1999 财年日本的银行报告的贷款损失是 65.7 万亿日元，是同期年均营业利润的 13.2 倍", F["nk_657"][1],
         F["nk_657"][2], F["nk_657"][0], F["nk_657"][3])
    # Nakaso's 65.7 is the FSA's cumulative to fiscal 1999 (March 2000); his 86 of the opening is the whole cost
    assert S.loc[2000, "fiscal_year"] == F["nk_657"][2] and abs(S.loc[2000, "cumulative"] - F["nk_657"][0]) < 0.05
    say("这与金融厅表里同期的累计一致（本书的核对）。")
    has("nk_86", "The total amount spent in dealing with the non-performing loans problem")
    has("nk_657", "banks in Japan reported ¥65.7 trillion of loan losses")
    assert F["nk_86"][2] > F["nk_657"][0] and (F["nk_86"][0], F["nk_86"][1] - 1) == (F["nk_657"][1], F["nk_657"][2])
    said("开头那 86 万亿日元算的是处理不良债权花掉的全部的钱，口径比银行报告的损失宽（本书的对照）", F["nk_86"][2])
    # the programme of 2002
    said("清理是在 2002 年以后才见效的（本书的概括）", F["pf_title"][0])
    has("pf_title", "Program for Financial Revival", "2002.10.30 Financial Services Agency")
    has("pf_half", "in FY 2004 by reducing major banks' NPL ratio to about half")
    said("2002 年 10 月 30 日，金融厅公布《金融再生计划》，目标是在 2004 财年让主要银行的不良债权比率降到大约一半",
         F["pf_title"][0], F["pf_title"][1], F["pf_title"][2], F["pf_half"][0])
    r = S["npl_ratio_major"]
    said("主要银行按《金融再生法》披露的不良债权比率 2002 年 3 月末是 8.4\\%，2005 年 3 月末降到 2.9\\%，2006 年 3 月末是 1.8\\%"
         "（本书的核对）", 2002, 3, r.loc[2002], 2005, 3, r.loc[2005], 2006, 3, r.loc[2006])
    assert r.loc[2005] < r.loc[2002] / 2
    said("2.9 不到 8.4 的一半（本书的计算）", r.loc[2005], r.loc[2002])
    assert 2005 - 1990 == 15                                           # 十五年: March 2005, the bubble burst in 1990
    say("这时离泡沫破裂已经过去了十五年（本书的计算）")
    said("\\fig{jb_banks}{银行的损失。(a) 全国银行的不良债权处置损失，1992—2005 财年（万亿日元），浅色的 1992—1994 财年只含城市银行、"
         "长期信用银行与信托银行；(b) 风险管理债权的余额，每年 3 月末（万亿日元），实线是主要银行，虚线是全国银行（1995 年 3 月以前的数"
         "只含主要银行，不画），竖线是口径改变的 1996 年与 1998 年。据金融厅 2006 年 8 月 8 日公布的表 5", 1992, 2005, 1992, 1994, 3, 1995,
         3, 1996, 1998, 2006, 8, 8, 5)
    assert (S["risk_loans"] == S["risk_loans_major"])[S["risk_loans"].index <= 1995].all()   # the years not drawn


def sweden(F, Y, Q):
    """The case box: Sweden."""
    case = tex_text()[tex_text().index("\\begin{case}"):tex_text().index("\\end{case}")]
    said("\\begin{case}{瑞典 · 1990—1993 · 同样的泡沫，不同的清理}", 1990, 1993)
    has("rb_head", "Datum: 1997-08-29", "Riksbankschef Urban Bäckström")
    has("rb_kc", "Federal Reserve Bank of Kansas City")
    has("loc_backstrom", "Bäckström, Urban, 1954-")
    said("瑞典中央银行行长贝克斯特伦（Urban Bäckström，1954 年生）1997 年 8 月 29 日在堪萨斯城联邦储备银行的研讨会上",
         F["loc_backstrom"][0], *F["rb_head"])
    has("rb_dereg", "Credit market deregulation in 1985, necessary in itself")
    said("瑞典也在 1980 年代后期吹起了泡沫", F["rb_assets"][0])
    said("他说，1985 年放松信贷市场的管制本身是必要的", F["rb_dereg"][0])
    said("仅仅五年，私人部门债务与 GDP 之比从 85\\% 升到 135\\%", F["rb_debt"][1], F["rb_debt"][2])
    has("rb_assets", "During the second half of the 1980s real aggregate asset prices increased by a total of over 125")
    said("1980 年代后半期，实际的资产价格总共涨了 125\\% 以上", *F["rb_assets"])
    has("rb_gdp", "Between the summers of 1990 and 1993 GDP dropped by a total of 6 per cent.")
    has("rb_unemp", "from 3 to 12 per cent of the labour force", "public sector deficit worsened to as much as 12")
    said("1990 年夏天到 1993 年夏天，GDP 总共下降了 6\\%，失业率从 3\\% 升到 12\\%，公共部门的赤字恶化到 GDP 的 12\\%",
         *F["rb_gdp"], *F["rb_unemp"])
    has("rb_private", "The private sector's financial balance underwent a dramatic change")
    has("rb_swing", "a deficit of about 8 per cent of GDP in 1990", "over 11 per cent in 1993",
        "almost 20 percentage points of GDP in the course of only three years")
    said("私人部门的资金收支从 1990 年约占 GDP 8\\% 的赤字，变成 1993 年超过 11\\% 的盈余，三年里摆动了将近 20 个百分点",
         F["rb_swing"][1], F["rb_swing"][0], F["rb_swing"][3], F["rb_swing"][2], F["rb_swing"][4])
    has("rb_guar", "In September 1992 the Government and the Opposition jointly announced a general guarantee")
    has("rb_riksdag", "formally approved the guarantee that December")
    said("1992 年 9 月，政府与反对党联合宣布为整个银行体系提供全面担保，议会同年 12 月正式批准", F["rb_guar"][0],
         month("rb_guar", "September"), month("rb_riksdag", "December"))
    has("rb_five", "five of the seven largest banks were obliged to obtain capital contributions")
    has("rb_losses", "provisions for loan losses totalling the equivalent of 12 per cent of annual GDP")
    said("银行在这段时间计提的贷款损失准备合计相当于一年 GDP 的 12\\%", F["rb_losses"][0])
    has("rb_4", "just over 4 per cent of GDP", "most of this can be recovered")
    said("向银行注资的直接支出略高于 GDP 的 4\\%", F["rb_4"][0])
    has("rb_share", "covered in the first place with the capital provided by shareholders")
    has("rb_open", "an open account of all expected losses and writedowns is presented at an early stage")
    has("rb_opted", "opted for the second method")
    has("nk_sweimm", "injected immediately after problems with large commercial banks", "surfaced in 1991-92")
    said("瑞典在 1991—1992 年大商业银行的问题一浮现就注入了公共资金", F["nk_sweimm"][0], 1992)
    # Nakaso's comparison
    has("nk_ratio78", "The ratio for Japan in 1999 stands at 7.8%")
    said("瑞典的不良债权比率最高时是 13.2\\%，日本 1999 年是 7.8\\%", F["nk_swe132"][0], *F["nk_ratio78"])
    has("nk_stringent", "very stringent measurement of NPLs")
    has("nk_swe64", "6.4 for the period 1991-97")
    said("日本 1992—1999 财年的贷款损失是同期年均营业利润的 13.2 倍，瑞典 1991—1997 年是 6.4 倍", F["nk_657"][1],
         F["nk_657"][2], F["nk_657"][3], F["nk_swe64"][1], 1997, F["nk_swe64"][0])
    has("nk_spread", "spread almost evenly across all types of financial institutions")
    has("nk_70", "(¥70 trillion = $648 billion)")
    has("nk_sek65", "SEK 65 billion of public funds, equivalent to 4% of GDP")
    # Japan's figure is what was made available, Sweden's what was used: the text says which
    has("nk_70", "made available")
    has("nk_sek65", "were used in the form of capital injection and guarantees")
    has("nk_simple", "a simple comparison would be misleading", "loss coverage, investment and "
        "government-guaranteed credit lines are included in Japan's figures")
    say("Nakaso 提醒，这两个数不能简单比较，日本的数字里还包括损失补偿、出资与政府担保的信贷额度")
    said("日本可用的公共资金是 70 万亿日元（6,480 亿美元），相当于名义 GDP 的 14\\%", F["nk_70"][0], 10 * F["nk_70"][1],
         F["nk_14"][0])
    said("瑞典以注资与担保的形式实际用掉了 650 亿克朗，约占 GDP 的 4\\%", 10 * F["nk_sek65"][0], F["nk_sek65"][1])
    has("nk_profit", "turned out to be very profitable, more than offsetting the initial losses")
    # AMECO
    s, j = ameco()["swe_gdp"], ameco()["jpn_gdp"]
    assert all(growth("swe_gdp", y) < 0 for y in (1991, 1992, 1993)) and growth("swe_gdp", 1994) > 0
    assert s.loc[1994] < s.loc[1990] < s.loc[1995] and (j.loc[1991:2005] > j.loc[1990]).all()
    said("瑞典的实际 GDP 1991—1993 年连跌三年，1993 年比 1990 年低 4.3\\%，1995 年回到 1990 年的水平以上；日本 1991—2005 年"
         "没有一年低于 1990 年（本书的计算）", 1991, 1993, 1993, 1990, -rel("swe_gdp", 1993, 1990), 1995, 1990, 1991, 2005,
         1990)
    said("2005 年，瑞典的实际 GDP 比 1990 年高 40\\%，日本高 20\\%（本书的计算）", 2005, 1990, rel("swe_gdp", 2005, 1990),
         rel("jpn_gdp", 2005, 1990))
    u = unemp()
    assert u.loc[1990:2010, "SWE"].idxmax() == 1994
    said("瑞典的失业率 1990 年是 2.4\\%，1994 年升到 10.7\\%；日本只从 2.1\\% 升到 2002 年的 5.4\\%", 1990, u.loc[1990, "SWE"],
         1994, u.loc[1994, "SWE"], u.loc[1990, "JPN"], 2002, u.loc[2002, "JPN"])
    has("nk_swenat", "almost immediately perceived to be a national crisis")
    assert "日本" in case and "瑞典" in case


def stagnation(F, Y, Q):
    has("ok_defl", "very likely resulted from the bubble economy generated in the latter half of the 1980s")
    said("Okina 等人说，这场通缩很可能是 1980 年代后半期泡沫经济的结果", F["ok_defl"][0])
    falls = [y for y in range(1990, 2026) if growth("jpn_deflator", y) < 0]
    run = [y for y in range(1998, 2014)]
    assert all(y in falls for y in run) and 1997 not in falls and 2014 not in falls
    said("GDP 平减指数从 1998 年到 2013 年连续 16 年下降，2013 年比 1997 年低 16\\%（本书的计算）", 1998, 2013, len(run),
         2013, 1997, -rel("jpn_deflator", 2013, 1997))
    # Koo
    has("nomura_koo", "Chief Economist of Nomura Research Institute")
    has("nomura_koo_zh", "辜朝明", "野村综合研究所首席经济学家")
    has("loc_koo", "b. 1954 in Kobe, Japan")
    said("野村综合研究所的首席经济学家辜朝明（Richard C. Koo，1954 年生）", F["loc_koo"][0])
    has("ko_under", "asset prices collapse while liabilities remain")
    has("ko_min", "minimizing debt instead of maximizing profits")
    has("ko_name", "balance sheet recession")
    has("ko_1000", "an income of $1,000 and a savings rate of 10 percent", "spend $900 and save $100")
    said("一个家庭有 1,000 美元收入，储蓄率 10\\%", *F["ko_1000"][:2])
    said("它花掉 900 美元，存下 100 美元", *F["ko_1000"][2:])
    has("ko_textbook", "the saved $100 will be taken up by the financial sector")
    said("平常，存下的 100 美元由金融部门借给最会用钱的人，经济照样有 1,000 美元的支出", F["ko_textbook"][0],
         F["ko_1000"][0])
    has("ko_900", "no borrowers for the saved $100 even with interest rates at zero, leaving only $900")
    said("可在资产负债表衰退里，利率降到零也没有人借这 100 美元，支出只剩 900 美元", *F["ko_900"])
    has("ko_810", "if that person also saves 10 percent, only $810 will be spent")
    said("拿到这 900 美元的人也存一成，支出就只剩 810 美元", F["ko_900"][1], F["ko_810"][1])
    rounds = F["ko_1000"][0] * (1 - F["ko_1000"][1] / 100) ** 10
    assert F["ko_1000"][0] * 0.9 ** 2 == F["ko_810"][1]
    said("第 $n$ 轮的支出是 $1{,}000\\times0.9^{n}$ 美元，十轮以后只剩约 349 美元（本书的计算）", None, None,
         1 - F["ko_1000"][1] / 100, rounds)
    has("ko_first", "The first casualty of this shift to debt minimization is monetary policy")
    has("ko_inflation", "Nor is there any reason why bringing back inflation or inflation targeting should work")
    has("ko_15y", "15 years in the case of Japan")
    said("修复一个大泡沫留下的资产负债表通常要很多年，日本用了 15 年", F["ko_15y"][0])
    has("ko_87", "following the bursting of its bubble in 1990 as commercial real estate prices fell 87 percent nationwide")
    said("日本的泡沫在 1990 年破裂以后，全国的商业不动产价格下跌了 87\\%", *F["ko_87"])
    has("ko_wealth", "three years of 1989 GDP")
    said("仅股票与不动产的国民财富损失，就相当于 1989 年 GDP 的三年", F["ko_wealth"][1])
    has("ko_us1929", "one year of 1929 GDP")
    said("美国在大萧条里损失的国民财富，相当于 1929 年 GDP 的一年", F["ko_us1929"][1])
    has("ko_shift", "from its traditional role as a large borrower of funds to a massive re-payer of debt")
    said("企业部门每年的净还债增加到 GDP 的 6\\% 以上，再加上家庭每年超过 GDP 4\\% 的储蓄，而利率一直是零",
         F["ko_6"][0], F["ko_4"][0])
    has("ko_4", "all with interest rates at zero")
    # the flow of funds
    f = fof()
    c, gv, hh = f["corporations"], f["government"], f["households"]
    assert (c.loc[1981:1993] < 0).all() and (c.loc[1998:2004] > 0).all() and (c.loc[1994:1997] > 0).any()
    assert c.loc[1981:1993].idxmin() == 1991 and c.loc[1991] < c.loc[1992] < c.loc[1993] < 0      # 此后两年迅速缩小
    said("民间非金融法人企业的资金收支 1981—1993 财年每年都是赤字。1991 财年的赤字最大，为 41.3 万亿日元，此后两年迅速缩小，"
         "1993 财年只剩 14.6 万亿日元（本书的核对）", 1981, 1993, c.loc[1981:1993].idxmin(), -c.loc[1991], 1991 + 2,
         -c.loc[1993])
    assert c.loc[1998:2004].idxmax() == 2003
    said("1998—2004 财年它每年都是盈余，2003 财年的盈余达到 39.2 万亿日元", 1998, 2004, 2003, c.loc[2003])
    assert (gv.loc[1987:1991] > 0).all() and gv.loc[1986] < 0 and (gv.loc[1992:] < 0).all()
    said("一般政府的收支 1987—1991 财年是盈余，1992 财年起转为赤字，1999—2004 财年每年的赤字在 32.4 万亿到 41.7 万亿日元之间"
         "（本书的核对）", 1987, 1991, 1992, 1999, 2004, -gv.loc[1999:2004].max(), -gv.loc[1999:2004].min())
    said("家庭的盈余从 1990 财年的 45.9 万亿日元缩小到 2003 财年的 4.2 万亿日元", 1990, hh.loc[1990], 2003, hh.loc[2003])
    say("各部门的资金收支，连同海外部门，加起来恒等于零（本书的推导）")
    said("\\fig{jb_balance}{资产负债表衰退。(a) 日本的民间非金融法人企业与一般政府的资金收支（盈余为正，万亿日元），1981—2025 财年，"
         "阴影是企业连年盈余的 1998—2004 财年；竖线是 2004 与 2005 财年之间的统计基准变更（1993 年国民账户体系换成 2008 年体系）。(b) 日本与瑞典的实际 GDP，"
         "1985—2005 年，以 1990 年为 100", 1981, 2025, 1998, 2004, 2004, 2005, 1993, 2008, 1985, 2005, 1990, 100)
    assert f.loc[2004, "basis"] == "1993SNA" and f.loc[2005, "basis"] == "2008SNA"
    # Koo on fiscal policy
    has("ko_above", "keep its GDP above the bubble peak throughout the post-1990 era")
    has("ko_55", "never climbed above 5.5 percent")
    said("辜朝明说，日本设法让 GDP 在 1990 年以后一直高于泡沫顶峰的水平，失业率从没有超过 5.5\\%", F["ko_above"][0],
         F["ko_55"][0])
    has("ko_460", "increased government debt by 460 trillion yen or 92 percent of GDP during the 1990-2005 period")
    said("这些财政措施在 1990—2005 年让政府债务增加了 460 万亿日元，相当于 GDP 的 92\\%", F["ko_460"][2], 2005,
         F["ko_460"][0], F["ko_460"][1])
    has("ko_2000", "over 2,000 trillion yen for the 15-year period")
    # Koo's counterfactual (p. 23): 'if we assume, rather optimistically, that without government action Japanese GDP
    # would have returned to the pre-bubble level of 1985' begins the sentence of row ko_2000
    has("ko_2000", "this hypothetical GDP")
    has("ko_optimistic", "rather optimistically", "returned to the prebubble level of 1985")
    say("他假定政府若不出手，GDP 会回到泡沫以前的水平，并说这个假定还算乐观")
    said("这样假想的 GDP 与实际 GDP 在 15 年里的差额会超过 2,000 万亿日元", F["ko_2000"][1], F["ko_2000"][0])
    has("ko_bargain", "Japan spent 460 trillion yen to buy 2,000 trillion yen of GDP, making it a tremendous bargain")
    said("他的说法是，日本花 460 万亿日元买到 2,000 万亿日元的 GDP，非常划算", *F["ko_bargain"])
    has("ko_nocrowd", "did not lead to crowding out, inflation, or skyrocketing interest rates")
    has("ko_1997", "premature fiscal consolidation in 1997 and 2001")
    said("他认为错误在于 1997 年与 2001 年过早的财政整顿", *F["ko_1997"])
    has("ko_mistake", "five quarters of negative growth", "by 68 percent, from 22 trillion yen in 1996 to 38 trillion yen")
    m = F["ko_mistake"]
    said("以 1997 年为例，结果是连续五个季度负增长，赤字从 1996 年的 22 万亿日元增加到 1999 年的 38 万亿日元，增加了 68\\%",
         m[0], m[4], m[3], m[6], m[5], m[2])
    assert abs(100 * (m[5] / m[3] - 1) - m[2]) < 5                  # 38/22 - 1 = 73%: Koo's 68% is of the unrounded sums
    # zombies
    has("ck_misdirect", "misdirected bank lending", "stagnation that began in the early 1990s")
    said("Caballero、Hoshi 与 Kashyap 2008 年研究了银行贷款的错配在延长 1990 年代初开始的日本宏观停滞中起的作用",
         F["ck_journal"][0], F["ck_misdirect"][0])
    has("ck_basle", "The fear of falling below the capital standards", "gambling that somehow these firms would recover")
    has("ck_reserve70", 'classify the loans to those borrowers as "at risk,"', "set aside 70 percent of the loan value")
    said("银行若把贷款归为有风险，通常要按贷款额的 70\\% 计提损失准备", F["ck_reserve70"][0])
    has("ck_special15", 'the "special attention" category, which requires reserves of at most 15 percent')
    said("重组以后，贷款只需移入要注意一类，准备最多 15\\%", F["ck_special15"][0])
    example_zombie(F)
    has("ck_universe", "all publicly traded manufacturing, construction, real estate, retail, wholesale (excluding nine "
        "general trading companies), and service sector firms")
    has("ck_30", "roughly 30 percent of these firms were on life support from the banks in the early 2000s")
    has("ck_15", "about 15 percent of assets reside in these firms")
    said("2000 年代初其中约 30\\% 靠银行输血维持，按资产加权约 15\\%", F["ck_30"][1], F["ck_30"][0], F["ck_15"][0])
    has("ck_inv", "between 4 and 36 percent per year (depending on the industry considered)")
    said("与 1990 年代僵尸的比例保持历史平均的假想情形相比，投资每年少了 4\\% 到 36\\%", 1990, *F["ck_inv"])
    has("ck_43", "wholesale industry", "1981-1992 average", "about 43.2 percent of capital")
    said("在批发业，与僵尸指数保持 1981—1992 年平均水平的情形相比，一家典型的非僵尸企业累计的投资损失约为资本的 43.2\\%",
         *F["ck_43"])
    has("ck_17", "the lower bound estimate that includes only the differential effects on non-zombies",
        "17 percent of capital")
    said("只算对非僵尸企业的差别影响，得到的下限也有资本的 17\\%", F["ck_17"][0])
    has("ck_95", "non-zombie real estate developer", "higher by 9.5 percentage points")
    said("一家典型的非僵尸开发商的就业增长到期末会高出 9.5 个百分点", F["ck_95"][0])
    has("ck_inject", "in the late 1990s did not recapitalize the banks sufficiently")
    said("他们说，1990 年代后期给银行的注资不足以让银行充分恢复资本", F["ck_inject"][0])
    # the liquidity trap
    has("loc_krugman", "Krugman, Paul R.")
    has("kr_below1", "consistently below 1 percent", "stagnant since 1991", "plausibly claims that it can do no more")
    say("日本银行说它已无能为力，这个说法看来有道理")
    said("克鲁格曼（Paul Krugman，1953 年生）1998 年说，日本的货币市场利率好几年来一直低于 1\\%", F["loc_krugman_d"][0],
         F["kr_head"][1], F["kr_below1"][0])
    said("可是 1991 年以来停滞的日本经济正滑向更深的衰退", F["kr_below1"][1])
    has("kr_gap5", "the 3.4 percent unemployment rate in 1997", "output gap of more than 5 percent")
    has("kr_gap10", "by the end of 1998 the gap could be as great as 10 percent")
    said("他估计，1997 年 3.4\\% 的失业率似乎意味着当年的产出缺口超过 5\\%，到 1998 年底缺口可能达到 10\\%",
         F["kr_gap5"][1], F["kr_gap5"][0], F["kr_gap5"][2], *F["kr_gap10"])
    has("kr_jgb", "less than 0.7 percent")
    has("kr_jgbten", "ten-year")
    has("kr_decade", "for at least a decade")
    noted("kr_jgb", "footnote")
    said("他在脚注里说，十年期国债利率已经低于 0.7\\%", F["kr_jgb"][0])
    has("kr_415", "how about 4 percent inflation for fifteen years?")
    said("他问，每年 4\\% 的通胀、持续十五年怎么样", F["kr_415"][0])
    assert F["kr_415"][1] == 15
    has("kr_serious", "This target should not really be taken seriously.")
    # Bernanke
    has("loc_bernanke", "(b. 12-13-53)")
    has("bn_date", "Remarks by Governor Ben S. Bernanke", "Tokyo, Japan May 31, 2003")
    said("伯南克（Ben Bernanke，1953— ）2003 年 5 月 31 日在东京对日本金融学会讲话", 1900 + F["loc_bernanke"][0],
         F["bn_date"][1], month("bn_date", "May"), F["bn_date"][0])
    has("bn_five", "since the onset of the current deflationary episode", "the new Bank of Japan Law",
        "between 4 and 9 percent")
    said("视所用的指数，累计下降了 4\\% 到 9\\%", F["bn_five"][1], F["bn_five"][2])
    has("bn_defl", "nearly 9 percent", "5-1/2 percent", "4-1/2 percent")
    said("GDP 平减指数降了近 9\\%，私人消费平减指数降了 5.5\\%，工资与薪金降了 4.5\\%", F["bn_defl"][0],
         F["bn_defl"][1] + 0.5, F["bn_defl"][2] + 0.5)
    has("bn_plt", "a publicly announced, gradually rising price-level target")
    has("bn_1pct", "a moderate inflation of, say, 1 percent per year")
    has("bn_5above", "equal in the year 2003 to a value approximately 5 percent above the actual price level in 1998",
        "rising 1 percent per year thereafter")
    said("目标让价格水平回到假如过去五年不是通缩、而是每年 1\\% 的温和通胀时会到达的水平，即 2003 年比 1998 年的实际价格水平高约 "
         "5\\%，此后每年上升 1\\%", F["bn_1pct"][1], F["bn_5above"][0], F["bn_5above"][2], F["bn_5above"][1],
         F["bn_5above"][3])
    assert abs(100 * (1.01 ** 5 - 1) - F["bn_5above"][1]) < 0.5      # five years of 1% ≈ 5%
    has("bn_takahashi", "Finance Minister Korekiyo Takahashi brilliantly rescued Japan", "in the early 1930s")
    has("ndl_tk_life", "1854 年9月19日", "1936年2月26日")
    said("大藏大臣高桥是清（1854—1936）在 1930 年代初用再通胀政策出色地把日本救出了大萧条", F["ndl_tk_life"][0],
         F["ndl_tk_life"][3], F["bn_takahashi"][0])
    has("bn_us32", "prices fell at a 10.3 percent rate in 1932 but rose 0.8 percent in 1933")
    said("美国 1932 年物价下跌 10.3\\%，1933 年却上涨 0.8\\%", F["bn_us32"][1], F["bn_us32"][0], F["bn_us32"][3],
         F["bn_us32"][2])
    has("bn_77", "during the year that followed Roosevelt's inauguration in March 1933", "rallied by 77 percent")
    said("1933 年 3 月新总统就职以后的一年里，美国股市上涨了 77\\%", F["bn_77"][0], month("bn_77", "March"), F["bn_77"][1])
    has("bn_tax", "in explicit conjunction with a program of tax cuts or other fiscal stimulus")
    has("bn_micro", "bank restructuring and recapitalization", "are not essential and urgent")
    # supply
    has("loc_prescott", "born Dec. 26, 1940")
    has("loc_prescott_d", "died Nov. 6")
    allitems = block()[2]
    assert "2002, 5(1): 206--235" in allitems["hayashi2002"] and "February 2005: 113--148" in allitems["kawamoto2005"]
    said("Hayashi 与普雷斯科特（Edward C. Prescott，1940—2022）2002 年在论文的摘要里说", F["loc_prescott"][1], F["loc_prescott_d"][1],
         2002)
    has("hpa_abs1", "not a breakdown of the financial system", "able to find financing for investments")
    has("hpa_abs2", "a low productivity growth rate")
    has("kaw_doubt", "cast doubt on the explanation", "attributes the prolonged slump to the observed productivity "
        "slowdown")
    said("日本银行金融研究所的 Kawamoto 2005 年控制了利用率与投入的再配置以后", 2005)
    # the pitfall
    g = {y: growth("jpn_gdp", y) for y in range(1991, 2006)}
    down = [y for y in g if g[y] < 0]
    assert down == [1998, 1999]
    said("日本的实际 GDP 在 1991—2005 年里只有 1998 与 1999 两年下降，其余 13 年都在增长，平均每年增长 1.2\\%（本书的计算）",
         1991, 2005, *down, len(g) - len(down), mean_growth("jpn_gdp", 1991, 2005))
    said("失去的是增长的速度：1986—1990 年平均每年 5.0\\%，1991—2000 年只有 1.3\\%（本书的计算）", 1986, 1990,
         mean_growth("jpn_gdp", 1986, 1990), 1991, 2000, mean_growth("jpn_gdp", 1991, 2000))
    said("物价从 1998 年起连年下降", 1998)


def example_zombie(F):
    """ex:japanbubble-zombie: a bank's capital under the two classifications (the numbers of the bank are teaching
    inputs; the reserve rates are Caballero et al.'s)."""
    A, K, L, interest = 1000.0, 40.0, 50.0, 2.0
    r70, r15 = F["ck_reserve70"][0] / 100, F["ck_special15"][0] / 100
    said("一家银行有资产 1,000、资本 40，其中 50 是给一家资不抵债的企业的贷款，原来没有计提准备（本书的设定）", A, K, L)
    said("（1）按有风险一类计提 70\\%，资本还剩多少？", 100 * r70)
    said("（2）重组以后按要注意一类计提 15\\% 呢？", 100 * r15)
    said("（3）为了让企业付得出利息，银行每年再借给它 2，这笔钱对银行的账面有什么影响？", interest)
    p1, p2 = r70 * L, r15 * L
    k1, k2 = K - p1, K - p2
    said("准备 $0.7\\times50=35$，资本剩 $40-35=5$，资产剩 965，资本与资产之比约 0.5\\%（本书的计算）", r70, L, p1, K, p1, k1,
         A - p1, 100 * k1 / (A - p1))
    said("准备 $0.15\\times50=7.5$，资本剩 32.5，资产剩 992.5，比率约 3.3\\%（本书的计算）", r15, L, p2, k2, A - p2,
         100 * k2 / (A - p2))
    said("重组少计了 27.5 的损失，资本比率高出约 2.8 个百分点", p1 - p2, 100 * (k2 / (A - p2) - k1 / (A - p1)))


def debate(F, Y, Q):
    has("ok_bgwho", "Bernanke and Gertler (1999) conducted a simulation using data for Japan")
    said("Okina 等人转述，伯南克与 Gertler 1999 年用日本的数据做了模拟", F["ok_bgwho"][0])
    has("ok_expost", "ex post target interest rate", "offset the stimulative effects of the asset price bubble")
    say("事后算出能抵消资产泡沫刺激作用的目标利率")
    has("ok_exante", "even if we had known ex ante the target interest rate")
    say("即使事先知道这个利率，")
    has("ok_bg", "raised from around 4 percent to 8 percent in 1988", "could have been prevented")
    said("若 1988 年把目标利率从 4\\% 左右提高到 8\\%，泡沫本可以避免", F["ok_bg"][2], F["ok_bg"][0], F["ok_bg"][1])
    has("rb_fixed", "the international currency unrest in November 1992", "flexible exchange rate and an explicit "
        "inflation target")
    said("瑞典 1992 年 11 月放弃固定汇率，此后改行浮动汇率与明确的通胀目标", F["rb_fixed"][0], month("rb_fixed", "November"))
    has("rb_prereq", "prerequisites for a monetary policy reaction to excessive increases in asset prices and credit stocks")
    has("ok_expedite", "somewhat expedited")
    has("ok_smaller", "smaller than otherwise")
    has("ok_onego", "from 4 percent to 8 percent in one go at a time when inflation was very low")
    said("中央银行能否一下子把短期利率从 4\\% 提高到 8\\%", *F["ok_onego"])
    said("1988 年消费价格只涨 0.7\\%", F["ok_cpi88"][1], F["ok_cpi88"][0])
    has("ok_yamaguchi", "8 percent or 10 percent when we don't have inflation at all")
    has("ok_yamaguchi", "Deputy Governor", "questions the practical validity of the simulation result")
    said("看不出中央银行怎么能把利率提高到 8\\% 或 10\\%", *F["ok_yamaguchi"])
    has("ok_alone", "difficult for monetary policy alone to prevent the emergence of a bubble")
    has("ok_kentlowe", "Kent and Lowe (1997) expressed similar views")
    noted("ok_kentlowe", "footnote 43")
    # footnote 43 hangs on Okina et al.'s own view of an early tightening (ok_expedite, ok_smaller), so Kent and Lowe stand
    # beside that concession, not beside "monetary policy alone"
    T = tex_text()
    assert T.index("Okina 等人自己也承认") < T.index("Kent 与 Lowe 1997 年的看法与此相近") < T.index("另一方认为做不到")
    said("他们说，Kent 与 Lowe 1997 年的看法与此相近", F["ok_kentlowe"][0])
    has("ok_previous", "why wasn't it generated during all previous periods of monetary easing?")
    has("ok_zirp", "the zero interest rate policy since February 1999")
    said("1999 年 2 月以来的零利率政策下也没有", F["ok_zirp"][0], month("ok_zirp", "February"))
    has("ok_necessary", "a necessary but not a sufficient condition")
    said("泡沫时期信贷的增长率接近 14\\%", F["ok_credit14"][1])
    has("kr_banks", "less of a causal role than is widely assumed")
    has("nk_credit", "credit conditions discouraged business fixed investment")
    has("nk_vicious", "entrapping the financial system and the real economy in a vicious circle")
    has("nk_underest", "may have been significantly underestimated")
    has("kr_cleanup", "vital on microeconomic grounds", "best done quickly", "unlikely to bootstrap Japan out of its "
        "liquidity trap")
    has("ck_complement", "fundamentally complementary")
    noted("ck_complement", "zombies and the credit crunch")
    has("ck_dispute", "we do not dispute", "credit availability was likely to have fluctuated")
    say("Caballero、Hoshi 与 Kashyap 也不否认当时可能有信贷紧缩")
    say("他们说僵尸与信贷紧缩这两种机制本质上是互补的")
    has("kr_irresp", "credibly promise to be irresponsible, to seek a higher future price level")
    say("克鲁格曼的说法是，短期利率已经接近零，常规的货币政策用尽了，只有让人相信未来的价格更高才有用")
    say("伯南克也说，银行重组这类微观措施必要而且紧迫")
    say("Hayashi 与普雷斯科特则认为问题是生产率增长低，不在金融体系")
    say("Caballero 等人看作问题的中心\\cite{chk2008}，Hayashi 与普雷斯科特说问题不在金融体系\\cite{hayashi2002}")
    has("bn_micro", "bank restructuring and recapitalization")
    has("ck_inject", "did not recapitalize the banks sufficiently")
    say("克鲁格曼、伯南克与 Caballero 等人都主张清理银行，克鲁格曼只是不认为清理能把日本拉出流动性陷阱")
    has("kaw_room", "substantial room for factors other than negative technology shocks")


def sources_box(F, Y, Q):
    box = tex_text()[tex_text().index("\\begin{deeper}[史料说明]"):]
    said("日经 225 指数的官方网站拒绝自动访问", 225)
    assert "the Nikkei 225 (indexes.nikkei.co.jp refuses automated reading" in meta()["notes"]
    said("三重野康 2000 年的文字按 Okina 等人的英译转述", F["ok_mieno_ref"][0])
    said("伯南克与 Gertler（1999）、Kent 与 Lowe（1997）的结果按他们的转述", F["ok_bgwho"][0], F["ok_kentlowe"][0])
    has("nk_hmref", "Hutchison, M and K McDill (1998)", "revised July 1999")
    has("nk_hmname", "Hutchinson and McDill argue")
    said("Hutchison 与 McDill（1998 年的工作论文，1999 年修订）按 Nakaso 的转述", *F["nk_hmref"])
    has("ck_hk2004", "Japan's Financial Crisis and Economic Stagnation")
    has("ko_holy", "The Holy Grail of Macroeconomics", "Updated", "2009")
    said("Hoshi 与 Kashyap（2004）和辜朝明 2009 年修订的书没有读到，本章用辜朝明 2011 年的文章", F["ck_hk2004"][0],
         F["ko_holy"][0], F["ko_copy"][0])
    said("Hayashi 与普雷斯科特（2002）只读到摘要", 2002)
    assert "正文本书没有取得" in block()[2]["hayashi2002"]
    has("nk_685", "¥ 685 billion of taxpayers' money")
    said("Nakaso 一处说住专问题用了 6,800 亿日元纳税人的钱，另一处说 6,850 亿日元", 10 * F["nk_jusen680"][0],
         10 * F["nk_685"][1])
    L = land()
    said("辜朝明说全国的商业不动产下跌了 87\\%，BIS 转载的六大城市商业用地指数从顶峰到谷底也是 87\\%，全国城市商业用地的指数却只跌了 "
         "78\\%", F["ko_87"][1], -pct(L["six_cities"].min(), L["six_cities"].max()),
         -pct(L["all_urban"].min(), L["all_urban"].max()))
    has("ck_60", "commercial land prices fell by roughly 50 percent after their 1992 peak over the next ten years")
    said("Caballero 等人说商业地价从 1992 年的顶峰起十年里跌了约 50\\%", F["ck_60"][4], F["ck_60"][3])
    said("贝克斯特伦说瑞典的 GDP 从 1990 年夏到 1993 年夏下降 6\\%，按 AMECO 的年度数据是 4.3\\%", *F["rb_gdp"],
         -rel("swe_gdp", 1993, 1990))
    u = unemp()
    said("他说失业率从 3\\% 升到 12\\%，AMECO 的数是从 2.4\\% 升到 10.7\\%", F["rb_unemp"][0], F["rb_unemp"][1],
         u.loc[1990, "SWE"], u.loc[1994, "SWE"])
    said("伯南克说 1998—2003 年 GDP 平减指数降了近 9\\%，按今天 AMECO 的年度数据只降了 6.5\\%", 1998, F["bn_5above"][0],
         F["bn_defl"][0], -rel("jpn_deflator", 2003, 1998))
    m = F["ko_mistake"]
    said("辜朝明说 1997 年以后赤字从 22 万亿日元增加到 38 万亿日元，增加了 68\\%，按这两个整数算是 73\\%（本书的计算）", m[0],
         m[3], m[5], m[2], pct(m[5], m[3]))
    said("1995 年 3 月以前只含主要银行", 1995, 3)
    said("风险管理债权 1995 年 3 月以前只含破产与延滞债权，1996、1997 年 3 月再加上减免利息等债权，表的注没有说 1998 年 3 月以后含什么，"
         "本书据此把 1998 年 3 月也当作一次口径改变", 1995, 3, 1996, 1997, 3, 1998, 3, 1998, 3)
    said("日本银行的资金循环统计 2004 财年以前按 1993 年国民账户体系，2005 财年起按 2008 年体系", 2004, 1993, 2005, 2008)
    assert "1993SNA" in load_snapshot(FOF)[1]["notes"] and "2008SNA" in load_snapshot(FOF)[1]["notes"]
    said("金融厅表 5 的口径有三处中断", 5)
    assert box.count("；", 0, box.index("。", box.index("金融厅表 5"))) >= 2


def legacy(F, Y, Q):
    has("nk_hm", "3.9 years", "3.3 years")
    assert F["nk_hmjp"][0] > F["nk_hm"][0] and F["nk_hmjp"][1] > F["nk_hm"][1]
    say("日本的银行危机拖得久，衰退也拖得久。")
    said("各国银行危机平均持续 3.9 年，衰退平均持续 3.3 年", *F["nk_hm"])
    has("nk_hmjp", "7.0 years and 6.0 years respectively by the end of 1998")
    said("到 1998 年底，日本对应的数字已经是 7.0 年与 6.0 年", F["nk_hmjp"][2], F["nk_hmjp"][0], F["nk_hmjp"][1])
    said("2008 年以后各国怎样处理银行危机，是\\chref{ch:gfc}的题目", 2008)
    assert "雷曼兄弟" in chapter("ch64_gfc")
    has("ko_copy", "Copyright: Richard C. Koo, 2011")
    said("辜朝明 2011 年的文章题为《处于资产负债表衰退中的世界》", F["ko_copy"][0])
    said("Okina 等人写作时，日本银行从 1999 年 2 月起已经实行零利率政策", F["ok_zirp"][0], month("ok_zirp", "February"))
    said("克鲁格曼 1998 年担心的", F["kr_head"][1])
    has("ck_transition", "the early phases of the transition of many former socialist economies")
    say("僵尸企业也不只是日本的事。")
    has("ck_soe", "state-owned enterprises (typically funded by state-owned banks)")


def takeaways(F, Y, Q):
    said("日本银行在国际协调的框架下把贴现率降到 2.5\\%", odr("1987-02"))
    said("1986—1989 年股票与土地的资本收益相当于名义 GDP 的 452\\%", F["ok_gains"][1], 1989, F["ok_gains"][0])
    said("股价 1990 年先跌，地价从 1991 年起跌了十几年，大城市的商业地跌掉近九成", 1990, F["ok_land91"][0])
    said("银行的问题拖到 1997 年 11 月才爆发，公共资金 1998 年才大规模进来；2002 年的《金融再生计划》以后，主要银行的不良债权比率三年里"
         "降到 2.9\\%", F["nk_weekly"][0], 11, F["nk_feb98"][0], F["pf_title"][0], fsa().loc[2005, "npl_ratio_major"])
    assert 2005 - 2002 == 3


def selfcheck(F, Y, Q):
    said("\\item 归入有风险一类要按 70\\% 计提准备，资本可能跌破标准；重组以后只需最多 15\\%", F["ck_reserve70"][0],
         F["ck_special15"][0])
    # the four series of the snapshot do not add up to zero (financial institutions are not in it): "其余各部门"
    f = fof()
    assert abs(f.loc[1999:2004, ["corporations", "government", "households", "overseas"]].sum(axis=1)).max() > 1
    say("其余各部门的盈余之和必须相应减少（本书的推导）。")
    assert f.loc[1990, "government"] > 0 and (f.loc[1999:2004, "government"] < -30).all()     # 由盈余转为大额赤字
    assert f.loc[1999:2004, "households"].max() < f.loc[1990, "households"] / 1.5               # 大大缩小
    said("比起 1990 财年，日本 1999—2004 财年的政府由盈余转为大额赤字，家庭的盈余也大大缩小", 1990, 1999, 2004)
    said("日本直到 1998 年才认真动用公共资金", F["nk_eight"][0])
    has("ok_persuade", "could not succeed in persuading the government or the general public")
    said("日本银行 1989 年就说服不了他们", F["ok_persuade"][0])
    has("ok_yamaguchi", "when we don't have inflation at all")
    say("一是时机：", "二是损失的公开：", "三是政治：")
    has("rb_share", "shareholders")
    has("nk_taboo", "taboo")


def ending(F, Y, Q):
    say("日本的银行给僵尸企业续贷的那些年，东欧与苏联解体后的各国正在拆掉计划经济（本书的概括）")
    assert "\\guidequestion{" + NEXT in (ROOT / "zh" / "ch59_transition.tex").read_text(encoding="utf-8")


# ---------------------------------------------------------------------------------------------------
# The compare boxes
def compare_cells(F) -> None:
    """The ratios of the first box and the direction words of the second, from the rows and the flow of funds."""
    lost1, gain1 = F["ok_wwi_land"][1], F["ok_wwi_335"][0]
    gain2, lost2 = F["ok_land8689"]
    r1, r2 = 100 * lost1 / gain1, 100 * lost2 / gain2
    said("\\begin{compare}{两次泡沫：一战以后与 1980 年代后期}{一战以后}{1980 年代后期}", 1980, 1980)
    said("\\cmprow{土地的资本收益}{1913—1919 年，GNP 的 335\\%", F["ok_wwi_land"][0], 1919, gain1)
    said("{泡沫时期，GDP 的 367\\%", gain2)
    said("\\cmprow{土地的资本损失}{1924—1930 年，GNP 的 43\\%", F["ok_wwi_land"][2], 1930, lost1)
    said("{泡沫破裂后，GDP 的 107\\%", lost2)
    said("\\cmprow{收益与损失之比}{损失约为收益的 13\\%（本书的计算）}{损失约为收益的 29\\%（本书的计算）}", r1, r2)
    assert r2 / r1 > 2                                                         # 后一次高出一倍多
    say("损失与收益之比，后一次高出一倍多（本书的计算）")
    # like with like: how prices moved with the stock market in each bubble
    has("ok_wwi_prices", "Prices as well as stock prices hit a peak")
    said("\\cmprow{物价}{与股价一同在 1920 年见顶，到 1921 年跌了 20\\% 以上", F["ok_wwi_prices"][0], F["ok_wwi_prices"][2],
         F["ok_wwi_prices"][1])
    said("{股价暴涨时很平稳，1988 年只涨 0.7\\%", F["ok_cpi88"][1], F["ok_cpi88"][0])
    has("nk_npl68", "2.5% in the previous banking crisis in the late 1920s (although the definition of NPLs is not the same)")
    said("\\cmprow{不良债权}{1920 年代后期的危机里约为 GDP 的 2.5\\%", F["nk_npl68"][3], F["nk_npl68"][2])
    said("{后来查明达到 GDP 的 6\\%—8\\%", F["nk_npl68"][0], F["nk_npl68"][1])
    said("Okina 等人的结论是，1980 年代后期的泡沫更大", F["ok_wwi_concl"][0])
    # the balance sheet recession: the corporate sector's sign in the slowdown and in 1998-2004
    c = fof()["corporations"]
    word = {True: "盈余", False: "赤字"}
    # Koo dates the balance sheet recession from 1990, so Japan's early 1990s do not fill the ordinary column: that column
    # is the book's reading of an ordinary recession, Japan's years are in the other
    assert (c.loc[1981:1989] < 0).all() and (c.loc[1998:2004] > 0).all()
    said(f"\\cmprow{{企业部门的资金收支}}{{仍是{word[False]}，企业照常借钱（本书的解读）}}"
         f"{{转为{word[True]}，日本 1998—2004 财年每年{word[True]}（本书的核对）}}", 1998, 2004)
    assert c.loc[1981:2004].idxmin() == 1991 and c.loc[1991] < c.loc[1992] < c.loc[1993] < c.loc[1994]
    said("资金循环统计里，日本企业的赤字 1991 财年最大，此后迅速缩小，1998—2004 财年年年盈余", c.loc[1981:2004].idxmin(),
         1998, 2004)
    say("\\cmprow{谁来花掉存下的钱}{借钱投资的企业（本书的解读）}{借钱支出的政府\\cite{koo2011}}")
    has("ko_min", "maximizing profits")
    print("ok the ratios and the direction words of the compare boxes")


# ---------------------------------------------------------------------------------------------------
def figures_data() -> None:
    """What the figures and their captions assert of their data."""
    b = boj()
    assert b.loc["1980-01":"2000-12"].notna().all().all() and len(b.loc["1980-01":"2000-12"]) == 252
    L = land()
    assert L.index[0] == "1980-Q1" and L.index[-1] == "2025-Q3" and L.notna().all().all()
    assert all(p.endswith(("Q1", "Q3")) for p in L.index)                         # end of March and September
    S = fsa()
    assert S["losses"].notna().all() and S["risk_loans"].notna().all() and S["risk_loans_major"].notna().all()
    f = fof()
    assert f.index[0] == 1981 and f.index[-1] == 2025 and f[["corporations", "government"]].notna().all().all()
    a = ameco()
    assert a.loc[1985:2005, ["jpn_gdp", "swe_gdp"]].notna().all().all()
    print(f"ok the data of the figures: {len(b.loc['1980-01':'2000-12'])} months of the Bank of Japan, {len(L)} half-years "
          f"of land prices, {len(S)} fiscal years of the FSA, {len(f)} of the flow of funds")


def bubble_panels() -> dict:
    """The data of fig:jb_bubble."""
    b = boj().loc["1980-01":"2000-12"]
    L = land()
    base = L.loc["1985-Q3"]
    return {"fx": b["yen_per_dollar"], "odr": b["discount_rate"], "land": 100 * L / base}


def bank_panels() -> dict:
    S = fsa()
    return {"losses": S.set_index("fiscal_year")["losses"], "risk_major": S["risk_loans_major"],
            "risk_all": S["risk_loans"]}


def balance_panels() -> dict:
    f = fof()
    a = ameco().loc[1985:2005]
    return {"corporations": f["corporations"], "government": f["government"],
            "jpn": 100 * a["jpn_gdp"] / a.loc[1990, "jpn_gdp"], "swe": 100 * a["swe_gdp"] / a.loc[1990, "swe_gdp"]}


# ---------------------------------------------------------------------------------------------------
# 5. The book
# the life dates other chapters give (checked there against their records): words, chapter
OTHER_LIVES = [("Paul Krugman，1953 年生", "ch51_latamdebt"), ("Ben Bernanke，1953— ", "ch28_depressionus"),
               ("高桥是清（1854—1936）", "ch30_alternatives"), ("Edward C. Prescott，1940—2022", "ch49_credibility")]
# what other chapters tell: (words of this chapter, chapter where it is told, words there)
EVENTS = [("\\chref{ch:eastasia}讲过，高速增长时期日本的存款利率受管制，实际利率直到 1983 年都是负的", "ch42_eastasia",
           "日本存款的实际利率直到 1983 年都是负的"),
          ("高速增长时期日本的存款利率受管制", "ch42_eastasia", "管制存贷款利率"),
          ("\\chref{ch:latamdebt}里，美国的监管者对发展中国家的贷款也宽容过，那一次宽容最后成功了，因为准备与核销后来大大增加，"
           "没有一家货币中心银行倒闭", "ch51_latamdebt",
           "这是一次监管宽容，宽容最后成功了，因为准备与核销后来大大增加，没有一家货币中心银行倒闭"),
          ("\\chref{ch:labor}在结尾留下的也是这件事", "ch57_labor", GUIDE),
          ("日本的失业率 1990 年是 2.1\\%，泡沫破裂以后 2002 年最高也只到 5.4\\%", "ch57_labor",
           "日本的失业率 1990 年是 2.1\\%，泡沫破裂以后 2002 年最高也只到 5.4\\%"),
          ("零利率与此后的量化宽松是\\chref{ch:zlb}的题目", "ch66_zlb", "\\label{ch:zlb}"),
          ("收益率曲线控制是\\chref{ch:abenomics}的题目", "ch67_abenomics", "收益率曲线控制"),
          ("2008 年以后各国怎样处理银行危机，是\\chref{ch:gfc}的题目", "ch64_gfc", "\\label{ch:gfc}"),
          (NEXT, "ch59_transition", "\\guidequestion{" + NEXT)]
# the chapters this one names, and where their labels are
LATER = {"ch:labor": "ch57_labor", "ch:eastasia": "ch42_eastasia", "ch:consensus": "ch55_consensus",
         "ch:latamdebt": "ch51_latamdebt", "ch:gfc": "ch64_gfc", "ch:zlb": "ch66_zlb", "ch:abenomics": "ch67_abenomics"}
# the chapters that point here
POINTERS = ("ch01_intro", "ch39_consumption", "ch42_eastasia", "ch46_floating", "ch51_latamdebt", "ch53_rbc",
            "ch66_zlb", "ch67_abenomics", "ch83_longarcs")
# the persons of this chapter: their first mention gives the dates of the records
PERSONS = (("三重野康", "三重野康（Yasushi Mieno，1924—2012）"), ("贝克斯特伦", "贝克斯特伦（Urban Bäckström，1954 年生）"),
           ("辜朝明", "辜朝明（Richard C. Koo，1954 年生）"), ("克鲁格曼", "克鲁格曼（Paul Krugman，1953 年生）"),
           ("伯南克", "伯南克（Ben Bernanke，1953— ）"), ("高桥是清", "高桥是清（1854—1936）"),
           ("普雷斯科特", "普雷斯科特（Edward C. Prescott，1940—2022）"))


def book(F, Q):
    """Life dates and what other chapters tell."""
    t = tex_text()
    for words, ch in OTHER_LIVES:
        assert words in t and words in chapter(ch), (words, ch)
    for here, ch, there_ in EVENTS:
        assert here in t, here
        assert there_ in chapter(ch) or there_ in (ROOT / "zh" / f"{ch}.tex").read_text(encoding="utf-8"), (ch, there_)
    assert chapter("ch57_labor").rstrip().endswith(GUIDE)                         # Chapter 57 ends with this question
    named = set(re.findall(r"\\chref\{(ch:[^}]+)\}", t)) | set(re.findall(r"\\nameref\{(ch:[^}]+)\}", t))
    assert named == set(LATER), sorted(named ^ set(LATER))
    for label, ch in LATER.items():
        assert f"\\label{{{label}}}" in (ROOT / "zh" / f"{ch}.tex").read_text(encoding="utf-8"), (label, ch)
    for ch in POINTERS:
        assert re.search(r"\\(?:chref|ref|nameref)\{ch:japanbubble\}", chapter(ch)), ch
    # the people of this chapter: each named once with the dates of the records, before any other mention
    body = t[t.index("\\end{chapterguide}"):]
    for name, words in PERSONS:
        assert body.count(words) == 1, name
        first = re.search(name, body)
        assert first.start() == body.index(words), name
    print(f"ok {len(OTHER_LIVES)} persons of other chapters, {len(EVENTS)} statements of other chapters, "
          f"{len(LATER)} other chapters named, {len(POINTERS)} chapters point here, {len(PERSONS)} persons first named "
          f"with their dates")


# the bibliography item of each document of the snapshots
ITEM_OF = {"plaza_58": "plaza1985", "louvre_58": "louvre1987", "okina_58": "okina2001", "nakaso_58": "nakaso2001",
           "chk_58": "chk2008", "koo_58": "koo2011", "krug_58": "krugman1998", "bern_58": "bernanke2003",
           "riks_58": "backstrom1997", "pfr_58": "fsa2002", "fsaterms_58": "fsa2006", "bojterms_58": "bojdata58",
           "bojapi_58": "bojdata58", "nomura_58": "nomura58", "loc_mieno58": "loc58", "loc_koo58": "loc58",
           "loc_backstrom58": "loc58", "bojodr_58": "bojdata58", "bojfx_58": "bojdata58", "bojff_58": "bojdata58",
           "biscpp_58": "biscpp58", "fsa06t5_58": "fsa2006", "fsa06t1_58": "fsa2006", "ameco_50": "ameco50"}
OWN = {"plaza1985", "louvre1987", "okina2001", "nakaso2001", "chk2008", "koo2011", "krugman1998", "bernanke2003",
       "backstrom1997", "fsa2002", "fsa2006", "bojdata58", "biscpp58", "nomura58", "loc58"}
# the works of other chapters' blocks this chapter cites
OTHERS = {"ameco50", "loc51", "loc28", "ndl2026", "loc49", "hayashi2002", "kawamoto2005"}
# the documents whose pages a bibliography item lists
PAGED = {"okina2001": "okina_58", "nakaso2001": "nakaso_58", "chk2008": "chk_58", "koo2011": "koo_58",
         "krugman1998": "krug_58"}
# the data snapshots, their licence rows and their bibliography items
DATA = {BOJ: ("row boj_copy of japanbubble_facts", "bojdata58"), FOF: ("row boj_copy of japanbubble_facts", "bojdata58"),
        LAND: ("row bisdata_terms of floating_facts", "biscpp58"), FSA: ("row fsa_pdl of japanbubble_facts", "fsa2006"),
        AMECO: ("row am_license of budget_facts", "ameco50")}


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
    """The bibliography block of Chapter 58, its items and all items of the bibliography."""
    bib = (ROOT / "references_zh.tex").read_text(encoding="utf-8")
    start = bib.index("% ---- 第 58 章")
    following = re.search(r"^% ---- 第 \d+ 章", bib[start + 1:], re.MULTILINE)
    end = start + 1 + following.start() if following else bib.index("\\end{thebibliography}")
    text = bib[start:end]
    assert bib.index("% ---- 第 57 章") < start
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
    for words in ("no figure, chart or table of any source is reproduced", "nothing is reprinted", "row nk_reprod",
                  "row pz_source", "rows fsa_pdl, fsa_cite", "rows boj_copy, boj_api", "bibliographic metadata",
                  "No row quotes an e-mail address"):
        assert words in lic, words
    assert "@" not in str(m)
    has("nk_reprod", "may be reproduced or translated with the authorisation of the authors concerned")
    has("pz_source", "Reproduced by permission of the Institute for International Economics")
    has("lv_source", "Source: Canada, Department of Finance.")
    has("ko_copy", "Copyright: Richard C. Koo")
    has("fsa_pdl", "Public Data License (Version 1.0; PDL 1.0)")
    has("fsa_cite", "a statement expressing that the content has been edited")
    has("boj_copy", "the source, the Bank of Japan, should be explicitly credited")
    has("boj_api", 'This service uses the API provided by the "Bank of Japan Time-Series Data Search."')
    has("am_license", "CC BY 4.0")
    has("bisdata_terms", "the translation is not an official BIS translation")
    text, items, allitems = block()
    assert FETCH in text
    for n in ("japanbubble\\_facts", "japanbubble\\_boj", "japanbubble\\_fof", "japanbubble\\_land", "japanbubble\\_fsa",
              "japanbubble\\_ameco"):
        assert n in text, n
    assert f"共 {len(items)} 条" in text
    assert set(items) == OWN, sorted(set(items) ^ OWN)
    for key in ("plaza1985", "louvre1987", "okina2001", "nakaso2001", "chk2008", "koo2011", "krugman1998"):
        assert "正文里的中文是本书的翻译" in items[key], key
    # every document is named by its URL and SHA-256
    docs = dict(m["sources"])
    for name, (row, item) in DATA.items():
        mm = load_snapshot(name)[1]
        assert row in mm["license"] and "@" not in str(mm), name
        for key, s in mm["documents"].items():
            assert ITEM_OF[key] == item, key
            docs[key] = s
    for key, s in docs.items():
        body = allitems[ITEM_OF[key]]
        assert unescape(s["url"]) in unescape(body), key
        assert s["sha256"] in body, key
    assert {ITEM_OF[k] for k in docs} == OWN | {"ameco50"}
    assert "https://www.fsa.go.jp/status/npl/20060808.html" in unescape(items["fsa2006"])
    # the pages of each work, as the snapshot's rows have them
    for item, src in PAGED.items():
        off = OFFSETS[src]
        tail = f" {'+' if off > 0 else '−'} {abs(off)}"
        want = f"第 {printed(src)} 页（PDF 第 {pdf(src)} 页；印刷页码 = PDF 页码{tail}）"
        assert want in items[item], (item, want)
    assert "封面、封二与第 " in items["nakaso2001"]
    assert f"第 {printed('pfr_58')} 页" in items["fsa2002"]
    # the published data, from the rows
    j = F["ck_journal"]
    assert f"{j[0]:.0f}, {j[1]:.0f}({j[2]:.0f}): {j[3]:.0f}--{j[4]:.0f}" in items["chk2008"]
    has("ck_title", "Zombie Lending and Depressed Restructuring in Japan")
    assert "Zombie Lending and Depressed Restructuring in Japan" in items["chk2008"]
    for rid, item in (("ok_title", "okina2001"), ("kr_title", "krugman1998"), ("pz_title", "plaza1985")):
        assert Q[rid] in items[item], rid
    assert "Statement of the G6 Finance Ministers and Central Bank Governors (Louvre Accord)" in items["louvre1987"]
    assert "Some Thoughts on Monetary Policy in Japan" in items["bernanke2003"] and "May 31, 2003" in items["bernanke2003"]
    assert "The Swedish Experience" in items["backstrom1997"]
    assert "The world in balance sheet recession: causes, cure, and politics" in items["koo2011"]
    assert "issue no. 58: 19--37" in items["koo2011"] and "pp. 19-37" in version("koo_58")
    assert "19(S-1): 395--450, February 2001" in items["okina2001"] and "pp. 395-450" in version("okina_58")
    assert "1998(2): 137--187" in items["krugman1998"] and "pp. 137-187" in version("krug_58")
    assert "BIS Papers No 6" in items["nakaso2001"] and "October 2001" in items["nakaso2001"]
    has("pf_title", "Revival of the Japanese Economy through Resolving Non-Performing Loans Problems of Major Banks")
    assert "Revival of the Japanese Economy through Resolving Non-Performing Loans Problems of Major Banks" in items["fsa2002"]
    for key in [k for k in m["sources"] if k.startswith("loc_")]:
        n = re.search(r"/(n[a-z]?\d+)\.madsrdf", m["sources"][key]["url"]).group(1)
        assert n in items["loc58"], key
    for words in ("Mieno, Yasushi, 1924-2012", "三重野康, 1924-2012", "b. 1954 in Kobe, Japan", "Bäckström, Urban, 1954-"):
        assert words in unescape(items["loc58"]), words
    has("nomura_koo", "Chief Economist")
    assert "只取他的职务" in items["nomura58"]
    # the other chapters' items say what this chapter uses
    for item, words in (("ameco50", ("第 58 章另用", "OVGD", "PVGD", "japanbubble\\_ameco.csv", "labor\\_ameco.csv")),
                        ("loc51", ("第 58 章另用克鲁格曼的记录",)), ("loc28", ("第 58 章另用伯南克的记录",)),
                        ("loc49", ("第 58 章另用普雷斯科特的记录",)), ("ndl2026", ("第 58 章另用高桥是清的生卒年",)),
                        ("hayashi2002", ("第 58 章另用摘要",)), ("kawamoto2005", ("第 58 章另用第 113、118 页",)),
                        ("bisdata46", ("第 58 章另用这个法律页",))):
        for w in words:
            assert w in allitems[item], (item, w)
    assert column("juan")["kaw_doubt"].startswith("p. 113") and column("juan")["kaw_room"].startswith("p. 118")
    cited = {k.strip() for c in re.findall(r"\\cite\{([^}]+)\}", tex_text()) for k in c.split(",")}
    assert cited <= set(allitems), sorted(cited - set(allitems))
    own = set(items)
    others = cited - own
    assert others == OTHERS, sorted(others ^ OTHERS)
    assert own <= cited, sorted(own - cited)
    print(f"ok {len(cited)} works cited, {len(items)} in the bibliography block of Chapter 58")


MARKERS = {"本书的解读": 15, "本书的计算": 20, "本书的推导": 3, "本书的概括": 3, "本书的设定": 2, "本书的核对": 10,
           "本书的对照": 3}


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
    for bad in ("这一节回答", "不是因为", "详见", "\\textsc", "\\underline", "\\clearpage", "值得注意", "如前所述"):
        assert bad not in narrative, bad
    assert not re.search(r"(?<![意看])见\\(?:chref|secref|figref|tabref|exref|eqref)", t)
    # documents are not the subjects of sentences: the author is named
    for bad in ("报告说", "演讲说", "演说说", "论文说", "书里说", "表说", "网页说", "备忘录说", "新闻稿也说", "新闻稿说",
                "记录说", "讲话说", "摘要说", "讲稿说", "综述说", "背景说", "文档说", "工作簿说", "脚注说", "手册说",
                "声明说", "信说", "评述说", "幻灯片说", "公报说", "序言说", "法令说", "文集把", "图把", "背景把", "背景给出",
                "文章说", "统计说", "计划说"):
        assert bad not in main_, bad
    # at most one source frame (按……的说法、转述……) in a sentence
    frame = re.compile(r"按[^，。；“”]{0,40}?的(?:说法|转述|解释|估计|叙述|描述|判断|概括|统计|数|记录|计算|整理|表|指数|数据库|定义|分类|综述|数据|区分)")
    for s in re.split(r"(?<=[。？！])|\n", re.sub(r"“[^”]*”", "“”", main_)):
        assert len(frame.findall(s)) <= 1, s
    # the two debates are left open
    part = main_[main_.index("\\section{争论}"):main_.index("\\section{今天还剩什么}")]
    debates = re.split(r"\\textbf\{[^}]*？\}", part)[1:]
    assert len(debates) == 2
    for d in debates:
        body = d[:d.index("\\begin{compare}")] if "\\begin{compare}" in d else d
        assert body.rstrip().rstrip("% 据:abcdefghijklmnopqrstuvwxyz0123456789_, \n").endswith("至今没有定论。") or \
            re.search(r"至今没有定论。\s*(?:%[^\n]*)?\s*$", body), d[-120:]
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
    assert t.count("\\begin{deeper}[史料说明]") == 1 and t.count("\\begin{deeper}") == 1
    assert t.count("\\begin{keyeq}") == 1 and t.count("\\begin{equation}") == 0 and t.count("\\begin{align}") == 0
    assert t.count("\\begin{example}") == 2 and t.count("\\fig{") == 3 and t.count("\\begin{table}") == 1
    # the symbols of Appendix B: no stars (the star is r*'s)
    assert not re.findall(r"\^\{?\*", t)
    # the case box is outside the United States and the United Kingdom
    assert "瑞典" in t[t.index("\\begin{case}"):t.index("\\end{case}")]
    print("ok " + "，".join(f"{w} {main_.count(w)}" for w in MARKERS))


def main() -> None:
    df = _rows()
    F, Y, Q = facts(), years(), quotes()
    check_readings(_own())
    check_text(df)
    for part in (guide, opening, world, bubble, burst, banks, sweden, stagnation, debate, sources_box, legacy,
                 takeaways, selfcheck, ending):
        part(F, Y, Q)
    models()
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
