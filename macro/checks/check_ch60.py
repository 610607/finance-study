"""Chapter 60 (欧元的诞生): every number and every quotation in zh/ch60_euro.tex.

    python3 checks/check_ch60.py

Inputs:
  euro_facts                    quotations of the chapter's sources with their page: the BIS Annual Reports for 1979,
                                1993 and 1994 and the Brookings Papers file of Eichengreen and Wyplosz (1993) with
                                Branson's comment (scans with a text layer, read as from page images), Obstfeld (1994)
                                and the Delors report (scans without a text layer) with Obstfeld's page for his copy,
                                the EMI's Convergence Report (1998), the ECB's The Monetary Policy of the ECB (2001),
                                Eichengreen (1992) and Obstfeld (1998) in the Princeton series, Mongelli (2002), the
                                House of Commons debate of 24 September 1992 and historic Hansard's page of Norman
                                Lamont, the ECB's page on the euro, Library of Congress and GND records.
                                data/fetch/verify_web_quotes.py checks the quotations of the text layers;
                                data/fetch/euro60.py fetches the documents and checks each quotation on its page
  euro_bis_fx                   the BIS Data Portal's daily rates of the pound, the mark, the lira, the franc, the
                                peseta and the krona against the US dollar, 1992-1993
  euro_emi98                    Table A of the Convergence Report: inflation, long-term rates, balances and debts of
                                the fifteen member states, 1996-1998
  REUSED                        the ECB's history page (Chapter 45: the decision of May 1998, the first eleven, stage
                                three), Gerberding, Worms and Seitz on the Bundesbank's targets (Chapter 45), the
                                Bundesbank Act (Chapter 49), Mundell's record and Mongelli on the optimum currency area
                                (Chapter 37), the BIS's terms (Chapter 46), checked by the scripts of their chapters
  zh/...                        the statements of other chapters that this chapter repeats (EVENTS); the chapters that
                                point here (POINTERS)

This script

1. reads the numbers of every row of euro_facts from its quotation by the rules of READINGS (or every figure, for
   the rows of ALL) and compares them with the value column;
2. finds every “…” of the text among the renderings of TRANSLATIONS, and the words of the source each one renders
   (KEYWORDS) in the rows; the quotations stay short;
3. checks each number of the text with said(): the phrase is in the text and each number is the value of a row, a
   result of the book's arithmetic (the examples, Obstfeld's model) or of the book's measures on the BIS's daily
   rates and the EMI's Table A; every Arabic number of the text must lie in a phrase said() read (coverage()); every
   chain a = b of plain arithmetic in the text's math holds (arithmetic());
4. checks Obstfeld's model with SciPy (minimize_scalar for the government's choice, quad for the expected
   devaluation, brentq for the thresholds and minimize_scalar for the curve's lowest point), the direction words and
   numbers of the compare boxes, the data of the figures (figsrc/fig_ch60.py imports them from here), the life dates,
   what other chapters tell, the licences and the bibliography block of Chapter 60;
5. lists the rows no "% 据:" anchor of the text names (common.anchors).

Set CH60_TEX to a scratch copy of the chapter to run the checks on it (mutation tests).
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
from scipy.integrate import quad
from scipy.optimize import brentq, minimize_scalar

from common import ROOT, anchors, load_snapshot, quoted

TEX = Path(os.environ.get("CH60_TEX", ROOT / "zh" / "ch60_euro.tex"))     # a scratch copy for mutation tests
GUIDE = "欧洲为什么在 1992 年的汇率危机之后，反而走向了单一货币？"
NEXT = "储备看起来还够的时候，投机攻击为什么会突然发生？"                # Chapter 61's guide question
FETCH = "data/fetch/euro60.py"
SNAP, FX, EMI = "euro_facts", "euro_bis_fx", "euro_emi98"
# the rows of other snapshots this chapter relies on, with the script that fetches each snapshot
REUSED = {"monetarism_facts": ("data/fetch/monetarism45.py", ("ecbemu_eleven", "ecbemu_germany", "ecbemu_stage3",
                                                             "gwz_1975", "gwz_norm", "gwz_t10m3")),
          "credibility_facts": ("data/fetch/credibility49.py", ("bb_act", "bb_s3", "bb_s12a", "bb_s12b")),
          "mundell_facts": ("data/fetch/mundell37.py", ("gnd_mundell", "gnd_mundell_born", "gnd_mundell_died",
                                                        "mg_start", "mg_factor")),
          "floating_facts": ("data/fetch/floating46.py", ("bis_reuse", "bis_translation", "bis_original",
                                                          "bisdata_terms"))}


# ---------------------------------------------------------------------------------------------------
# Loaders
@lru_cache(maxsize=None)
def _own() -> pd.DataFrame:
    df, m = load_snapshot(SNAP, dtype=str, keep_default_na=False)
    assert 60 in m["used_in"] and m["fetch"] == FETCH
    assert df["id"].is_unique
    return df


@lru_cache(maxsize=None)
def _rows() -> pd.DataFrame:
    """The rows of euro_facts and the rows of other snapshots that the chapter relies on."""
    parts = [_own().assign(snapshot=SNAP)]
    for name, (fetch, ids) in REUSED.items():
        df, m = load_snapshot(name, dtype=str, keep_default_na=False)
        assert 60 in m["used_in"] and m["fetch"].startswith(fetch), name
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


# the data
CONV = {"de": "conv_dem", "it": "conv_itl", "fr": "conv_frf", "es": "conv_esp"}   # national units per euro


@lru_cache(maxsize=None)
def fx() -> pd.DataFrame:
    """The BIS's daily rates in national currency per US dollar (the euro series converted back with the fixed
    rates of the ECB's page): columns gbp, dem, itl, frf, esp, sek, indexed by date."""
    df, m = load_snapshot(FX)
    assert 60 in m["used_in"] and m["fetch"] == FETCH
    assert list(df.columns) == ["date", "gb_gbp", "de_eur", "it_eur", "fr_eur", "es_eur", "se_sek"]
    assert df["date"].min() >= "1992-01-01" and df["date"].max() <= "1993-12-31" and df["date"].is_unique
    F = facts()
    out = pd.DataFrame({"gbp": df["gb_gbp"], "sek": df["se_sek"]})
    for c, rid in CONV.items():
        assert F[rid][0] == 1
        out[{"de": "dem", "it": "itl", "fr": "frf", "es": "esp"}[c]] = df[f"{c}_eur"] * F[rid][1]
    out.index = pd.to_datetime(df["date"])
    return out


def per_dm(cur: str) -> pd.Series:
    """Units of a currency per Deutsche Mark, on the days both rates are given."""
    d = fx()
    s = d[cur] / d["dem"]
    return s.dropna()


def day(cur: str, date: str) -> float:
    return float(per_dm(cur).loc[pd.Timestamp(date)])


def dm_per_pound(date: str) -> float:
    return 1 / day("gbp", date)


@lru_cache(maxsize=None)
def emi() -> pd.DataFrame:
    """Table A of the Convergence Report: (country, year) -> hicp, long_rate, balance, debt."""
    df, m = load_snapshot(EMI)
    assert 60 in m["used_in"] and m["fetch"] == FETCH
    assert list(df.columns) == ["country", "year", "hicp", "long_rate", "balance", "debt"]
    assert len(df) == 45 and df.notna().all().all() and sorted(set(df["year"])) == [1996, 1997, 1998]
    return df.set_index(["country", "year"])


FIRST11 = ["Belgium", "Germany", "Spain", "France", "Ireland", "Italy", "Luxembourg", "Netherlands", "Austria",
           "Portugal", "Finland"]


# ---------------------------------------------------------------------------------------------------
# 1. Readings of the numbers (the same rules wrote the value column when the snapshot was built)
SMALL = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
         "ten": 10, "eleven": 11, "twelve": 12, "fourteen": 14, "fifteen": 15, "sixty": 60, "zero": 0}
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
    'b79_dec5': [('On |5', 'num'), ('December |1978', 'num')],
    'b79_mar13': [('on |13', 'num'), ('March |1979', 'num'), ('in |1972', 'num')],
    'b79_francogerman': [('April |1978', 'num')],
    'b79_discipline': [('were |two', 'card')],
    'b79_basket': [('the |nine', 'card')],
    'b79_wide': [('to |6', 'num')],
    'b79_threshold': [('by |75', 'num')],
    'b79_medium_cond': [('of |two', 'card'), ('to |five', 'card')],
    'b79_margin': [('to |2¼', 'frac')],
    'b93_sep16': [('On |16', 'num')],
    'b93_twice': [('of |two', 'card')],
    'b93_diff': [('than |6½', 'frac')],
    'b93_july': [('from |8', 'num'), ('to |8¾', 'frac')],
    'b93_sweden75': [('On |9', 'num'), ('September |1992', 'num'), ('to |75', 'num')],
    'b93_lira35': [('of |12', 'num'), ('and |13', 'num'), ('a |3½', 'frac')],
    'b93_cut': [('by |¼', 'frac'), ('by |½', 'frac')],
    'b93_narrow': [('For |three', 'card')],
    'b93_ff160': [('Fr.fr. |160', 'num'), ('about $|32', 'num'), ('the |seven', 'card'), ('to |23', 'num')],
    'b93_repo13': [('by |2½', 'frac'), ('to |13', 'num'), ('on |23', 'num')],
    'b93_overnight24': [('over |24', 'num')],
    'b93_reflow': [('only |five', 'card')],
    'b93_160bn': [('the |four', 'card'), ('over $|160', 'num')],
    'b93_26bn': [('over |six', 'card'), ('$|26', 'num'), ('or |11', 'num')],
    'b93_eight_months': [('of |eight', 'card'), ('September |1992', 'num'), ('May |1993', 'num')],
    'b93_nov22': [('on |22', 'num'), ('by |6', 'num')],
    'b93_may13': [('on |13', 'num'), ('May |1993', 'num')],
    'b93_may13_esc': [('by |6½', 'frac')],
    'b93_ten': [('April |1992', 'num'), ('to |ten', 'card')],
    'b93_nordic': [('during |1991', 'num'), ('in |1990', 'num')],
    'b93_maastricht': [('the |twelve', 'card'), ('December |1991', 'num')],
    'b93_danish': [('June |1992', 'num')],
    'b93_sound': [('The |three', 'card')],
    'b93_ca_four': [('all |four', 'card')],
    'b94_15': [('on |30', 'num'), ('±|15', 'num')],
    'b94_guilder': [('at |2¼', 'frac')],
    'b94_ff_rate': [('the |24', 'num'), ('from |10', 'num')],
    'b94_benign': [('August |1993', 'num')],
    'b94_twoway': [('August |1993', 'num')],
    'ew_sixty': [('celebrated |five', 'card'), ('stability: |sixty', 'card')],
    'ew_severe': [('its |fourteen', 'card')],
    'ew_two_of_ten': [('|Two', 'card'), ('of |ten', 'card')],
    'ew_stabilized': [('of |1992', 'num')],
    'ew_stages': [('in |1987', 'num'), ('distinguishes |three', 'card')],
    'ew_eleven': [('in |1979', 'num'), ('January |1987', 'num'), ('were |eleven', 'card'), ('than |one', 'card')],
    'ew_casualty': [('July |1', 'num'), (', |1990', 'num')],
    'ew_sep16_20bn': [('September |16', 'num'), ('$|20', 'num')],
    'ew_poll': [('August |25', 'num'), ('of |51', 'num'), ('to |49', 'num')],
    'ew_delors': [('August |31', 'num')],
    'ew_survey': [('February |1993', 'num')],
    'ew_t5_before': [('June |21.8', 'num')],
    'ew_sep15': [('September |15', 'num')],
    'ew_all_four': [('all |four', 'card'), ('the |1992', 'num')],
    'ob_perm': [('dated |20', 'num'), ('October |1998', 'num')],
    'ob_pub': [('in |1994', 'num')],
    'ob_journal': [('n° |43', 'num'), ('- |1994', 'num')],
    'ob_model2': [('Gordon (|1983', 'num'), ('Prescott (|1977', 'num')],
    'ob_twostep': [('requires |two', 'card')],
    'ob_false': [('section |2', 'num')],
    'ob_recession': [('of |1992', 'num')],
    'ob_unemp': [('a |1982', 'num'), ('average of |2.4', 'num'), ('to |5.3', 'num')],
    'ob_budget': [('surplus of |2.5', 'num'), ('over |1987', 'num'), ('deficit of |7.1', 'num'), ('in |1992', 'num')],
    'ob_real': [('of |1990', 'num'), ('of |1991', 'num'), ('over |1992', 'num')],
    'ob_june3': [('June |3', 'num'), ('September |20', 'num')],
    'ob_finland': [('September |8', 'num')],
    'ob_500': [('September |16', 'num'), ('to |500', 'num')],
    'ob_nov19': [('only |two', 'card'), ('November |19', 'num')],
    'ob_little_prove': [('September |16', 'num')],
    'del_hanover': [('on |27', 'num'), ('and |28', 'num'), ('June |1988', 'num')],
    'del_three': [('in |three', 'card')],
    'del_stage1': [('than |1', 'num'), ('July |1990', 'num')],
    'emi_title': [('Article |109', 'num'), ('March |1998', 'num')],
    'emi_box': [('Boxes |1', 'num'), ('-|4', 'num')],
    'emi_price': [('than |1½', 'frac'), ('the |three', 'card')],
    'emi_june97': [('June |1997', 'num')],
    'emi_er': [('least |two', 'card')],
    'emi_er2': [('last |two', 'card')],
    'emi_rate': [('than |2', 'num'), ('the |three', 'card')],
    'emi_period': [('February |1997', 'num'), ('January |1998', 'num')],
    'emi_ref27': [('is |1.2', 'num'), ('adding |1½', 'frac'), ('is |2.7', 'num')],
    'emi_tableA_d': [('January |1998', 'num'), ('spring |1998', 'num')],
    'ecb_jan99': [('On |1', 'num'), ('January |1999', 'num')],
    'ecb_statute': [('from |1', 'num'), ('June |1998', 'num')],
    'ecb_outside': [('in |2001', 'num')],
    'ecb_def': [('below |2', 'num')],
    'ecb_pillars': [('on |two', 'card')],
    'ecb_first': [('aggregate M|3', 'num')],
    'ecb_m3': [('at |4½', 'frac'), ('December |1998', 'num')],
    'ecb_art121': [('|4', 'num'), ('of |1997', 'num'), ('on |1', 'num'), ('January |1999', 'num')],
    'ecb_art105': [('|1', 'num')],
    'ecb_art101': [('|1', 'num')],
    'ei_title': [('No. |74', 'num'), ('December |1992', 'num')],
    'ei_omom': [('No. |44', 'num'), ('October |1990', 'num')],
    'ei_delors': [('Communities, |1989', 'num')],
    'ei_travelers': [('Commission (|1990', 'num'), ('of |2.5', 'num'), ('little as |0.05', 'num'), ('$|5', 'num')],
    'ei_barriers': [('the |1992', 'num')],
    'ei_sachs': [('Martin (|1990', 'num'), ("Ingram's (|1959", 'num')],
    'han_parity': [('DM|2.95', 'num')],
    'hp_lamont': [('May |8', 'num'), (', |1942', 'num')],
    'loc_delors_d': [('edtf |1925', 'num'), ('edtf |2023', 'num')],
    'gnd_schlesinger': [('Helmut |1924', 'num'), ('-|2024', 'num')],
    'gnd_schlesinger_d': [('Z:|1991', 'num')],
    'conv_21': [('in |21', 'num'), ('the |27', 'num')],
    'conv_fixed': [('until |1', 'num'), ('January |2002', 'num')],
}
# the rows whose every figure is read (a minus sign read where it stands before a figure)
ALL = ('b79_credit', 'b79_swap', 'b79_swap2', 'b79_t_dem', 'b79_t_frf', 'b79_t_itl', 'b93_sweden500', 'b93_italy24',
       'b93_peseta5', 'b93_ecu16', 'b93_500to50', 'b93_irish100', 'b93_norway', 'b93_irish10', 'b93_may13_8',
       'b93_above2', 'b94_jul30', 'b94_spread', 'b94_dm60', 'ew_stage1', 'ew_norealign', 'ew_stage2', 'ew_exempt',
       'ew_stage3', 'ew_lira415', 'ew_sep16_rate', 'ew_560', 'ew_132', 'ew_t5_after', 'ew_t5_poll', 'ew_t5_finn',
       'ew_t5_swe', 'ew_t5_other', 'ob_params', 'ob_thr1', 'ob_thr2', 'ob_accommodative', 'emi_3', 'emi_60',
       'emi_three', 'emi_ref78', 'ecb_greece', 'ei_large', 'ei_small', 'ei_average', 'ei_us_county', 'ei_uk',
       'ei_35', 'ei_budget1', 'ei_fed_share', 'ei_ec5', 'ob98_title', 'han_295', 'conv_dem', 'conv_frf', 'conv_itl',
       'conv_esp', 'conv_bulgaria', 'conv_greece')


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


N_QUOTED = 162
# printed page = PDF page + offset
OFFSETS = {"bis79_60": -5, "bis79img_60": -5, "bis93_60": -7, "bis93img_60": -7, "bis94_60": -7, "bis94img_60": -7,
           "ew93_60": 50, "br93_60": 50, "obst94_60": 188, "obst94img_60": 188, "delors89_60": 3,
           "emi98_60": -8, "emi98img_60": -8, "ecb01_60": -1, "s74_60": -6, "e209_60": -6, "mong_60": -1}
# the pages before the first printed page, as the juan column names them
FRONT = {("delors89_60", 2): "the Foreword", ("emi98_60", 1): "the title page",
         ("emi98_60", 2): "the back of the title page", ("s74_60", 1): "the cover", ("s74_60", 4): "front matter",
         ("e209_60", 4): "front matter", ("ecb01_60", 3): "front matter"}
IMAGE = ("bis79_60", "bis93_60", "bis94_60", "ew93_60", "br93_60", "obst94_60", "delors89_60", "bis79img_60",
         "bis93img_60", "bis94img_60", "obst94img_60", "emi98img_60")
WEB = ("hans92_60", "hpl_60", "ecbconv_60", "obstcc_60")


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
    assert "English cardinals" in notes and all(f"'{w}'" in notes for w in ("two", "eleven"))
    assert "'2¼' is 2.25" in notes and "once spaces and hyphens are removed" in notes
    assert "tesseract -l eng" in notes and "pdftoppm -r 300 -gray" in notes
    assert set(src) == set(df["file"]), sorted(set(src) ^ set(df["file"]))
    # printed pages against PDF pages
    for r in df.itertuples():
        fmt = src[r.file]["format"]
        if r.file in OFFSETS:
            off = OFFSETS[r.file]
            g = re.fullmatch(r"(?:p\. (\d+)|([a-zA-Z ]+)) \(PDF p\. (\d+)\)", r.juan)
            assert g, (r.id, r.juan)
            if g.group(1):
                assert int(g.group(1)) == int(g.group(3)) + off, (r.id, r.juan)
            else:
                assert FRONT[(r.file, int(g.group(3)))] == g.group(2), (r.id, r.juan)
        elif r.file in WEB:
            assert fmt == "html" and (r.juan == "web page" or re.fullmatch(r"col\. \d+", r.juan) and
                                      r.file == "hans92_60" or r.juan == "authority record" and r.file == "hpl_60"), r.id
        else:
            assert r.juan == "authority record" and fmt in ("json", "html"), (r.id, r.juan)
        if r.file in IMAGE:
            assert fmt == "image", r.id
        elif r.file in OFFSETS:
            assert fmt == "pdf", r.id
    for key, off in OFFSETS.items():
        if src[key]["format"] == "pdf":
            continue
        assert src[key]["format"] == "image"
    for key in ("bis79_60", "bis93_60", "bis94_60"):
        assert "made by character recognition" in version(key) and "(format image)" in version(key), key
    assert "runs words together" in version("ew93_60") and "as ew93_60" in version("br93_60")
    for key in ("obst94_60", "delors89_60"):
        assert "a scan without a text layer" in version(key) and "Tesseract" in version(key), key
    for key in ("bis79img_60", "bis93img_60", "bis94img_60", "emi98img_60", "obst94img_60"):
        assert "page image" in version(key), key
    print(f"ok {len(df)} rows; {len(READINGS)} read by rules, {len(ALL)} read whole")


# ---------------------------------------------------------------------------------------------------
# 2. The quotations of the text: each “…” is a rendering of words of rows
TRANSLATIONS = {
    "丹麦公投刚过": ("ew_t5_after",),
}
# the words of the source each rendering renders, in the quotation
KEYWORDS = {
    "ew_t5_after": ["Just after the Danish referendum"],
}
# the titles of the text, in 《》, and the published titles of the rows
TITLES = {"《货币危机的逻辑》": ("ob_title", "The Logic of Currency Crises"),
          "《单一欧洲法令》": ("ew_casualty", "the Single European Act"),
          "《一个市场，一种货币》": ("ei_omom", "One Market, One Money"),
          "《德意志联邦银行法》": ("bb_act", "Das Gesetz über die Deutsche Bundesbank")}


def tex_text() -> str:
    return "\n".join(l for l in TEX.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("%"))


def text_quotations() -> list[str]:
    """The “…” of the text; the chapter's questions are in the guide and close the opening (checked by opening())."""
    t = tex_text().rstrip()
    assert t.endswith(NEXT), "the last words are not Chapter 61's question"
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
    for para in t.split("\n"):
        assert len(re.findall(r"“[^”]*”", para)) <= 2, para[:60]
    print(f"ok {n} quotations of the text found in the snapshots ({len(used)} distinct); {len(TITLES)} titles")


# ---------------------------------------------------------------------------------------------------
# 3. Numbers: said() and the parts of the text it does not read
AMOUNT = re.compile(r"(\d[\d,]*(?:\.\d+)?)")
# what is not a number of the story: labels, citations, cross-references, the key equations (models() reads them), the
# sub- and superscripts of the math, the halves and the 2 of the model's algebra, the name of M3, the numbers of the
# parts of an example
MASKS = [re.compile(r"\\begin\{keyeq\}.*?\\end\{keyeq\}", re.DOTALL),
         re.compile(r"\\(?:label|cite|chref|secref|figref|tabref|exref|eqref|ref|nameref|url|fig)\{[^}]*\}"),
         re.compile(r"_\{[^}]*\}|_\d"),
         re.compile(r"\^\{[^}]*\}|\^\d"),
         re.compile(r"\{(?:fig|tab):[^}]*\}"),
         re.compile(r"\\tfrac12|\\sqrt\{2c\}|/2\\mu|\(1-\\lambda\)"),
         re.compile(r"(?<![A-Za-z0-9])M3(?![0-9])"),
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


N_ARITHMETIC = 6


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


def pct(a: float, b: float) -> float:
    """a over b minus one, per cent."""
    return 100 * (a / b - 1)


# ---------------------------------------------------------------------------------------------------
# Obstfeld's model (1994, section 2.2), in logs: y = α(e − w) − u, w = E_{t−1} e; loss θ/2 (Δe)² + ½(y − ỹ)²
EQ_OUTPUT = "y=\\alpha(e-w)-u ,\\qquad w=\\E_{t-1}e .\\label{eq:euro-output}"
EQ_LOSS = ("\\ell_t=\\frac{\\theta}{2}\\,(e_t-e_{t-1})^{2}+\\frac12\\,\\bigl[\\alpha(e_t-w_t)-u_t-\\tilde y\\bigr]^{2} ."
           "\\label{eq:euro-loss}")
EQ_BIAS = ("e_t-e_{t-1}=\\lambda\\,\\frac{u_t}{\\alpha}+\\frac{\\lambda}{1-\\lambda}\\,\\frac{\\tilde y}{\\alpha} ."
           "\\label{eq:euro-bias}")
EQ_ESCAPE = "\\tfrac12\\,\\lambda\\,(\\alpha\\pi+u_t+\\tilde y)^{2}>c .\\label{eq:euro-escape}"
EQ_THRESHOLD = ("\\delta(\\bar u)=\\frac{\\lambda\\,\\dfrac{\\mu-\\bar u}{2\\mu}\\left(\\dfrac{\\mu+\\bar u}{2\\alpha}+"
                "\\dfrac{\\tilde y}{\\alpha}\\right)}{1-\\lambda\\,\\dfrac{\\mu-\\bar u}{2\\mu}} ,\\qquad \\sqrt{\\lambda}\\,"
                "\\bigl[\\alpha\\,\\delta(\\bar u)+\\bar u+\\tilde y\\bigr]=\\sqrt{2c} .\\label{eq:euro-threshold}")
# Obstfeld's example (row ob_params); √(2c) is the book's setting
ALPHA, THETA, YT, MU = 1.0, 0.15, 0.01, 0.03
ROOT2C = 0.03


def lam(alpha: float = ALPHA, theta: float = THETA) -> float:
    return alpha ** 2 / (theta + alpha ** 2)


def loss(x: float, d: float, u: float, alpha: float, theta: float, yt: float) -> float:
    """The period loss as a function of the depreciation x = e_t − e_{t−1}, with d = w_t − e_{t−1}."""
    return theta / 2 * x ** 2 + 0.5 * (alpha * (x - d) - u - yt) ** 2


def reaction(d: float, u: float, alpha: float, theta: float, yt: float) -> float:
    """The government's choice of x, by minimize_scalar."""
    return minimize_scalar(lambda x: loss(x, d, u, alpha, theta, yt), bounds=(-10, 10), method="bounded",
                           options={"xatol": 1e-12}).x


def delta(ubar: float, alpha: float = ALPHA, theta: float = THETA, yt: float = YT, mu: float = MU) -> float:
    """Expected devaluation when the market believes the threshold ubar: the fixed point π = ∫_{ubar}^{μ} x(u, π)
    du/2μ (quad), solved with brentq; x is the reaction function with d = π."""
    l_ = lam(alpha, theta)

    def gap(pi: float) -> float:
        inside = quad(lambda u: (l_ * u / alpha + l_ * pi + l_ * yt / alpha) / (2 * mu), ubar, mu)[0]
        return inside - pi
    return brentq(gap, -1.0, 1.0, xtol=1e-14)


def delta34(ubar: float, alpha: float = ALPHA, theta: float = THETA, yt: float = YT, mu: float = MU) -> float:
    """Equation (34) as printed (eq:euro-threshold, left)."""
    l_, p = lam(alpha, theta), (mu - ubar) / (2 * mu)
    return l_ * p * ((mu + ubar) / (2 * alpha) + yt / alpha) / (1 - l_ * p)


def curve(ubar: float, root2c: float = ROOT2C) -> float:
    """The left side of eq:euro-threshold (right): √λ[αδ(ū) + ū + ỹ]."""
    return math.sqrt(lam()) * (ALPHA * delta34(ubar) + ubar + YT)


@lru_cache(maxsize=None)
def equilibria(root2c: float = ROOT2C) -> dict:
    low = minimize_scalar(curve, bounds=(-MU, MU), method="bounded", options={"xatol": 1e-12})
    good = brentq(lambda u: curve(u) - root2c, low.x, MU)
    bad = brentq(lambda u: curve(u) - root2c, -MU, low.x)
    return {"min_u": low.x, "min": low.fun, "good": good, "bad": bad}


def models() -> None:
    t = tex_text()
    for eq in (EQ_OUTPUT, EQ_LOSS, EQ_BIAS, EQ_ESCAPE, EQ_THRESHOLD):
        assert "\\begin{keyeq}\n" + eq + "\n\\end{keyeq}" in t, eq[:40]
    # the reaction function (27): the minimizer of the loss, for several parameters
    for alpha, theta, yt in ((1.0, 0.15, 0.01), (0.5, 1.0, 0.03), (2.0, 0.3, 0.0)):
        l_ = lam(alpha, theta)
        for d, u in ((0.0, 0.01), (0.02, -0.03), (-0.01, 0.0)):
            assert abs(reaction(d, u, alpha, theta, yt) - (l_ * u / alpha + l_ * d + l_ * yt / alpha)) < 1e-7
        # (28)-(29): with w = E e, d = λd + λỹ/α, so x = λu/α + λ/(1−λ)·ỹ/α (the book's eq:euro-bias)
        d = brentq(lambda d: l_ * d + l_ * yt / alpha - d, -1, 1)
        for u in (0.01, -0.02):
            assert abs(reaction(d, u, alpha, theta, yt) - (l_ * u / alpha + l_ / (1 - l_) * yt / alpha)) < 1e-7
        # Obstfeld prints the first term of (29) as λu: the two agree only when α = 1
        assert (abs(l_ * 0.01 / alpha - l_ * 0.01) < 1e-12) == (alpha == 1.0)
        # (31): the loss of holding the parity (x = 0) less the loss of realigning (x by (27)) is ½λ(απ + u + ỹ)²
        for pi, u in ((0.02, 0.01), (0.0, -0.02)):
            hold = loss(0.0, pi, u, alpha, theta, yt)
            move = loss(reaction(pi, u, alpha, theta, yt), pi, u, alpha, theta, yt)
            assert abs(hold - 0.5 * (alpha * pi + u + yt) ** 2) < 1e-12
            assert abs((hold - move) - 0.5 * l_ * (alpha * pi + u + yt) ** 2) < 1e-9
    # (34): the fixed point by quad and brentq equals the printed formula
    for ubar in (-0.025, -0.01, 0.0, 0.0099, 0.02):
        assert abs(delta(ubar) - delta34(ubar)) < 1e-10, ubar
        # the step the text gives: the probability of a devaluation is (μ − ū)/2μ and the mean shock when it
        # happens is ½(μ + ū), both by quad over the uniform density 1/2μ
        prob = quad(lambda u: 1 / (2 * MU), ubar, MU)[0]
        mean = quad(lambda u: u / (2 * MU), ubar, MU)[0] / prob
        assert abs(prob - (MU - ubar) / (2 * MU)) < 1e-12 and abs(mean - (MU + ubar) / 2) < 1e-12, ubar
    # “括号里的量为正时，调整就是贬值，为负时是升值，下面的例子里升值从不划算”: with π = δ(ū) of either
    # equilibrium (or π = 0, the corner of the self-check), no shock in [−μ, μ] makes ½λ(απ + u + ỹ)² exceed c
    # where απ + u + ỹ < 0
    eq = equilibria()
    c = ROOT2C ** 2 / 2
    for pi in (delta34(eq["good"]), delta34(eq["bad"]), 0.0):
        z = ALPHA * pi - MU + YT                                   # the smallest value of the bracket
        assert z >= 0 or 0.5 * lam() * z ** 2 < c, pi
    print("ok the reaction function, the inflation bias, the escape condition and eq. (34)")


# ---------------------------------------------------------------------------------------------------
# The text, section by section
def guide(F, Y, Q):
    said("描述欧洲货币体系与汇率机制（1979）的运作", F["b79_mar13"][1])
    said("用第二代货币危机模型分析 1992—1993 年的汇率机制危机", 1992, 1993)
    said("概括马斯特里赫特条约（1992）的趋同标准与欧洲央行的设计", 1992)
    has("ew_initialed", "initialed the Treaty")                         # initialled in December 1991, signed in 1992
    said(GUIDE, 1992)
    assert "\\guidequestion{" + GUIDE in tex_text()


def opening(F, Y, Q):
    said("1992 年 9 月 16 日是星期三", 1992, 9, F["b93_sep16"][0])
    assert datetime.date(1992, 9, 16).weekday() == 2
    has("b93_sep16", "On 16th September sterling came under tremendous pressure")
    has("b93_floor", "remained at its ERM floor")
    said("英格兰银行这一天动用了多达 200 亿美元，约为外汇储备的一半", 10 * F["ew_sep16_20bn"][1])
    has("ew_sep16_20bn", "half its total foreign exchange reserves")
    r = F["ew_sep16_rate"]
    said("它的贴现率从 10\\% 提到 12\\%，又宣布第二次提高到 15\\%", *r)
    said("瑞典中央银行把边际贷款利率提到 500\\%", F["b93_sweden500"][0])
    said("西班牙的比塞塔正式贬值 5\\%", F["b93_peseta5"][0])
    said("财政大臣拉蒙特（Norman Lamont，1942 年生）", F["hp_lamont"][1])
    has("han_rates", "I raised them again that afternoon")
    said("1992 年 1 月，欧洲货币体系已经整整 60 个月没有调整过平价", 1992, 1, F["ew_sixty"][1])
    has("ew_sixty", "In January")
    assert 12 * F["ew_sixty"][0] == F["ew_sixty"][1]
    assert F["ew_severe"] == [14] and F["ew_two_of_ten"] == [2, 10] and F["b93_ten"][1] == 10
    say("这个体系经历了它十四年来最严重的危机，十种货币里的里拉与英镑被逐出")
    e = F["ecbemu_eleven"]
    said("1998 年 5 月 2 日，欧盟理事会一致认定 11 个成员国满足了参加经济与货币联盟第三阶段的条件", e[1], 5, e[0], e[2])
    has("ecbemu_eleven", "On 2 May 1998", "unanimously")
    said("1999 年 1 月 1 日，欧洲中央银行接过了欧元区的货币政策，这个责任原来分属 11 家国家中央银行",
         F["ecb_jan99"][1], 1, F["ecb_jan99"][0], F["ecb_greece"][0])
    g = F["ecb_greece"]
    said("2001 年 1 月 1 日希腊加入，变成 12 家", g[3], g[2], 1, g[1])
    has("ecb_greece", "January 2001")


def world(F, Y, Q):
    said("共同体国家 1972 年开始了蛇形浮动，法国 1976 年第二次退出", F["b79_mar13"][2], 1976)
    said("按国际清算银行 1979 年的年报，新的尝试来自法德两国的倡议", 1979)
    assert "(Basle, June 1979)" in version("bis79_60")
    said("1978 年 4 月在哥本哈根的欧洲理事会上得到认可", F["b79_francogerman"][0], 4)
    has("b79_francogerman", "Copenhagen", "April 1978", "Franco-German initiative")
    said("1978 年 12 月 5 日，欧洲理事会正式决定建立欧洲货币体系", F["b79_dec5"][1], 12, F["b79_dec5"][0])
    said("它 1979 年 3 月 13 日开始运行，取代了蛇形浮动", F["b79_mar13"][1], 3, F["b79_mar13"][0])
    assert F["b79_basket"] == [9]
    say("它是共同体九种货币按固定数量组成的一个篮子")
    said("加入时还在蛇形浮动里的货币各为 2.25\\%，其余成员可以选到 6\\%，意大利选了 6\\%", F["b79_margin"][0],
         F["b79_wide"][0], F["b79_wide"][0])
    has("b79_wide", "Italy availed itself of this option")
    said("一种货币偏离到最大可能偏离的 75\\% 时", F["b79_threshold"][0])
    c = F["b79_credit"]
    said("可用的短期与中期信贷增加到 250 亿 ECU，其中 140 亿是短期的", 10 * c[0], 10 * c[1])
    has("b79_credit", "ECU 25 billion")
    said("各国中央银行还把黄金与美元储备的 20\\% 与欧洲货币合作基金互换，换出 230 多亿 ECU", F["b79_swap2"][0],
         10 * F["b79_swap"][0])
    has("b79_swap", "more than ECU 23 billion")
    e = F["ew_eleven"]
    said("从 1979 年起到 1987 年 1 月，平价调整了 11 次，平均一年一次以上", e[0], e[1], 1, e[2])
    said("1987 年 1 月以后，直到 1992 年的危机，再也没有调整过", F["ew_norealign"][0], 1, F["ew_norealign"][1])
    said("1987 年以后不调整平价，1990 年以后没有资本管制，1991 年以后不再稳定", F["ew_stage1"][0], F["ew_stage2"][0],
         F["ew_stage3"][0])
    x = F["ew_exempt"]
    said("管制要在 1990 年 7 月 1 日以前取消，西班牙与爱尔兰可以延到 1992 年底，葡萄牙与希腊可以延到 1995 年底",
         F["ew_casualty"][1], 7, F["ew_casualty"][0], x[1], x[3])
    has("ew_exempt", "December 31, 1992", "December 31, 1995")
    said("德洛尔（Jacques Delors，1925—2023）主持的委员会 1989 年提出，第一阶段不迟于 1990 年 7 月 1 日开始",
         F["loc_delors_d"][0], F["loc_delors_d"][1], F["ei_delors"][0], F["del_stage1"][1], 7, F["del_stage1"][0])
    has("del_mandate", "chaired by Mr Jacques Delors")
    has("del_stage1", "no later than 1 July 1990")
    said("这个委员会是 1988 年 6 月欧洲理事会在汉诺威设立的", F["del_hanover"][2], 6)
    has("del_hanover", "June 1988")
    said("1991 年 12 月，共同体十二国的首脑在马斯特里赫特", F["b93_maastricht"][1], 12)
    assert F["b93_maastricht"][0] == 12
    said("要从 20 世纪上半叶的历史去理解", 20)
    has("b93_history", "the history of the first half of this century")
    a = F["ecb_art121"]
    said("若到 1997 年底还没有定下第三阶段的开始日期，第三阶段就在 1999 年 1 月 1 日开始", a[1], a[3], 1, a[2])


def model_text(F, Y, Q):
    said("1992 年的危机怎么理解？", 1992)
    said("Obstfeld 1994 年在法兰西银行的刊物上发表了《货币危机的逻辑》", F["ob_journal"][1])
    said("与产出偏离目标$\\tilde y>0$", 0)
    has("ob_ystar", "a strictly positive y*")
    has("ob_journal", "BANQUE DE FRANCE")
    say("这个模型以\\chref{ch:credibility}的封闭经济模型为本")
    has("ob_model2", "closed-economy models by Barro and Gordon (1983) and Kydland and Prescott (1977)")
    said("第二项就是\\chref{ch:credibility}的通胀偏差，只有$\\lambda=0$时才没有", 0)
    has("ob_bias", "unless λ = 0")
    has("ob_nocommit", "cannot credibly commit")                       # “能可信地承诺”
    has("ob_worse", "may be worse off")                                # “可能”
    # eq:euro-escape is the condition for a realignment (Obstfeld: “a realignment will occur whenever”); its sign
    # gives the direction, and models() checks that a revaluation never pays in the example
    say("两者相减，政府调整平价的条件是",
        "括号里的量为正时，调整就是贬值，为负时是升值，下面的例子里升值从不划算（本书的核对）。")
    # the step to eq. (34): (32) and the uniform distribution (models() checks both moments with quad)
    say("预期贬值率等于贬值的概率$(\\mu-\\bar u)/2\\mu$，乘以贬值时的平均幅度",
        "贬值时冲击的平均值是$\\tfrac12(\\mu+\\bar u)$，代进上面的反应函数，$\\pi$出现在等式两边")
    has("ob_eq32", "Prob{u_t > ū}·E_{t−1}{e_t − e_{t−1} | u_t > ū}")
    p = F["ob_params"]
    assert p == [ALPHA, THETA, YT, MU]
    said("Obstfeld 的例子取$\\alpha=1$，$\\theta=0.15$，$\\tilde y=0.01$，$\\mu=0.03$", *p)
    c = ROOT2C ** 2 / 2
    said("本书取$\\sqrt{2c}=0.03$，即$c=0.00045$（本书的设定）", ROOT2C, c)
    l_ = lam()
    said("（1）$\\lambda=1/1.15=0.87$", 1, 1 + THETA, l_)
    assert F["ob_accommodative"] == [1, 0.15, 0.87] and abs(l_ - 0.87) < 0.005
    eq = equilibria()
    said("在$\\bar u=-0.011$附近最低，约为 0.026，低于 0.03（本书的计算）", eq["min_u"], eq["min"], ROOT2C)
    assert eq["min"] < ROOT2C
    said("门槛是$\\bar u=0.0098$与$\\bar u=-0.0234$（本书的计算）", eq["good"], eq["bad"])
    pg, pb = (MU - eq["good"]) / (2 * MU), (MU - eq["bad"]) / (2 * MU)
    said("第一个均衡里是 34\\%，第二个是 89\\%（本书的计算）", 100 * pg, 100 * pb)
    said("预期贬值率$\\delta$分别是每期 1.24\\% 与 4.56\\%（本书的计算）", 100 * delta(eq["good"]), 100 * delta(eq["bad"]))
    said("平均贬值率是$\\lambda/(1-\\lambda)\\cdot \\tilde y=6.67\\%$（本书的计算）", 100 * l_ / (1 - l_) * YT / ALPHA)
    said("横线是$\\sqrt{2c}=0.03$，两个交点是均衡门槛", ROOT2C)
    said("$\\alpha=1$，$\\theta=0.15$，$\\tilde y=0.01$，$\\mu=0.03$。}", *p)
    # the self-check: a larger c moves the good threshold right and the bad one left; above the curve's value at −μ
    # the bad threshold leaves the range of shocks, and only the equilibrium that never realigns is left
    hi = equilibria(0.032)
    assert hi["good"] > eq["good"] and hi["bad"] < eq["bad"]
    at_minus, at_plus = curve(-MU), curve(MU)
    assert at_plus < at_minus                                  # 0.0373 < 0.0435: the good threshold leaves first
    say("曲线在$\\bar u=\\mu$处比在$-\\mu$处低，好的门槛先移出冲击的范围，变成平价从不调整的均衡。")
    # between the two values: no good threshold inside the range, the corner π = 0 is an equilibrium (the largest
    # shock does not trigger a devaluation), and the bad threshold is still there
    root2c = (at_plus + at_minus) / 2
    assert all(curve(u) < root2c for u in [eq["min_u"] + k * (MU - eq["min_u"]) / 200 for k in range(201)])
    assert math.sqrt(lam()) * (MU + YT) < root2c
    bad = brentq(lambda u: curve(u) - root2c, -MU, eq["min_u"])
    assert -MU < bad < eq["bad"]
    for root2c in (at_minus + 0.002, at_minus + 0.01):
        assert all(curve(u) < root2c for u in [-MU + k * 2 * MU / 200 for k in range(201)])
        assert math.sqrt(lam()) * (MU + YT) < root2c           # π = 0: the largest shock does not trigger a realignment
    say("横线再高过曲线在$\\bar u=-\\mu$处的值，坏的门槛也移出了范围，只剩下平价从不调整的均衡。")
    # the source box: Obstfeld's figures against eq. (34)
    t1, t2 = F["ob_thr1"], F["ob_thr2"]
    said("Obstfeld 说第二个均衡的预期贬值率是每期 5.71\\%，按他的式 (34) 算出来是 4.6\\% 左右", t2[2], 34,
         100 * delta34(t2[0]))
    said("第一个均衡的 1.23\\% 则与式 (34) 相符（本书的核对）", t1[2], 34)
    assert abs(100 * delta34(t1[0]) - t1[2]) < 0.005 and abs(100 * delta34(t2[0]) - t2[2]) > 1
    said("本书按$\\sqrt{2c}=0.03$算出的门槛 0.0098 与 $-0.0234$，与他写的 0.0099 与 $-0.0234$ 相近（本书的核对）",
         ROOT2C, eq["good"], eq["bad"], t1[0], t2[0])
    said("他的式 (29) 的第一项印作$\\lambda u_t$，由他的式 (27) 与 (28) 推出来应是$\\lambda u_t/\\alpha$，例子里$\\alpha=1$",
         29, 27, 28, ALPHA)
    has("ob_eq29", "(29) e_t − e_{t−1} = λu_t + [λ/(1 − λ)](y*/α)")
    has("ob_eq27", "λ(u_t/α)")


def crisis(F, Y, Q):
    said("\\section{1992—1993 年的危机}", 1992, 1993)
    said("美德短期利差 1992 年 9 月升到 6.5 个百分点以上，是有记录以来最大的", 1992, 9, F["b93_diff"][0])
    has("b93_diff", "all-time high", "in September")
    said("7 月中，联邦银行把贴现率从 8\\% 提到 8.75\\%，幅度出人意料", 7, *F["b93_july"])
    has("b93_tight", "for some time")                                  # “在一段时间里”
    has("b93_july", "In mid-July", "unexpectedly large")
    said("德国的通胀又已经高于它希望的 2\\% 上限", F["b93_above2"][0])
    said("1992 年 6 月，丹麦的公民投票否决了马斯特里赫特条约", F["b93_danish"][0], 6)
    said("6 月 3 日，法国宣布 9 月 20 日也就条约举行公决", 6, F["ob_june3"][0], 9, F["ob_june3"][1])
    said("8 月下旬，法国的民意测验显示条约可能被否决", 8)
    has("ew_poll", "August 25", "slim rejection")
    said("8 月 31 日，委员会主席德洛尔扬言", 8, F["ew_delors"][0])
    said("Eichengreen 与 Wyplosz 1993 年 2 月向欧洲的外汇交易员发了问卷，收回 132 份回答", F["ew_survey"][0], 2,
         F["ew_132"][0])
    has("ew_survey", "In the second half of February 1993")
    said("选“丹麦公投刚过”的占 46.6\\%", F["ew_t5_after"][0])
    t5 = {k: F[f"ew_t5_{k}"][-1] for k in ("before", "after", "poll", "finn", "swe", "other")}
    assert max(t5, key=t5.get) == "after"
    say("是各项里最多的（\\tabref{tab:euro-survey}）")
    for words, v in (("丹麦 6 月公投之前 & 21.8", (6, t5["before"])), ("丹麦公投刚过 & 46.6", (t5["after"],)),
                     ("听到法国公投前的民意测验 & 15.1", (t5["poll"],)), ("芬兰危机与贬值前后 & 6.8", (t5["finn"],)),
                     ("9 月瑞典危机前后 & 6.8", (9, t5["swe"])), ("其他 & 9.1", (t5["other"],))):
        said(words, *v)
    has("ew_t5_swe", "September")
    said("Eichengreen 与 Wyplosz 1993 年 2 月对欧洲外汇交易员的问卷，表 5", F["ew_survey"][0], 2, 5)
    said("他们发出 560 份问卷，收回 132 份。六项相加是 106.2\\%（本书的计算）", F["ew_560"][0], F["ew_132"][0],
         sum(t5.values()))
    said("9 月 8 日，芬兰马克再次被迫浮动", 9, F["ob_finland"][0])
    has("b93_finland", "once more forced to float")
    s = F["b93_sweden75"]
    said("次日，瑞典中央银行把边际贷款利率提到 75\\%，政府宣布借入相当于 160 亿 ECU 的外汇", s[2], 10 * F["b93_ecu16"][0])
    assert s[0] == F["ob_finland"][0] + 1
    li = F["ew_lira415"]
    said("9 月 4 日，意大利银行把贴现率提高 1.75 个百分点到 15\\%", 9, li[1], li[0], li[2])
    l3 = F["b93_lira35"]
    said("9 月 12、13 日的周末，里拉的中心汇率下调 3.5\\%", 9, l3[0], l3[1], l3[2])
    assert datetime.date(1992, 9, 12).weekday() == 5
    said("伦巴第利率降 0.25 个百分点，贴现率降 0.5 个百分点", *F["b93_cut"])
    g = F["gnd_schlesinger"]
    said("施莱辛格（Helmut Schlesinger，1924—2024）", g[0], g[1])
    said("9 月 15 日，报纸援引联邦银行的消息说", 9, F["ew_sep15"][0])


def fx_text(F, Y, Q):
    said("1992 年 1 月—1993 年 12 月，日平均，以 1992 年 7 月 31 日为 100：1 马克合多少", 1992, 1, 1993, 12, 1992, 7, 31,
         100, 1)
    said("两条竖线是 1992 年 9 月 16 日与 1993 年 8 月 2 日", 1992, 9, 16, 1993, 8, 2)
    assert datetime.date(1993, 8, 2).weekday() == 0                     # the Monday after the weekend of b94_15
    said("9 月 16 日以后，英镑、里拉与比塞塔都离开了原来的平价", 9, 16)
    jul, dec = "1992-07-31", "1992-12-31"
    said("到 1992 年底，1 马克合的英镑比 7 月底多了 16\\%（本书的计算）", 1992, 1, 7, pct(day("gbp", dec), day("gbp", jul)))
    said("同期 1 马克合的里拉多了 21\\%，比塞塔多了 11\\%（本书的计算）", 1, pct(day("itl", dec), day("itl", jul)),
         pct(day("esp", dec), day("esp", jul)))
    said("下院辩论里，议员们说的平价是 2.95 马克", F["han_parity"][0])
    has("han_parity", "the ERM parity of DM2.95")
    assert F["han_295"] == F["han_parity"]
    par = F["han_parity"][0]
    said("英镑 9 月 16 日的日平均是 2.78 马克，比这个平价低 6\\%（本书的计算）", 9, 16, dm_per_pound("1992-09-16"),
         -pct(dm_per_pound("1992-09-16"), par))
    said("仅 9 月它就花了 240 亿美元保卫里拉", 9, 10 * F["b93_italy24"][0])
    has("b93_italy24", "in September alone")


def sweden(F, Y, Q):
    said("\\begin{case}{瑞典 · 1992 · 500\\% 的隔夜利率}", 1992, F["ob_500"][1])
    said("它 1991 年单方面把克朗钉住 ECU", F["b93_nordic"][0])
    has("b93_nordic", "Sweden and Finland")
    u = F["ob_unemp"]
    said("1992 年夏天它正处在衰退中，失业率从 1982—1991 年平均的 2.4\\% 跳到其后一整年的 5.3\\%", F["ob_recession"][0],
         u[0], 1991, u[1], u[2])
    has("ob_unemp", "1982-91 average")
    b = F["ob_budget"]
    said("政府预算从 1987—1991 年平均盈余 GDP 的 2.5\\%，变成 1992 年赤字 7.1\\%", b[1], 1991, b[0], b[3], b[2])
    has("ob_budget", "1987-91")
    r = F["ob_real"]
    said("克朗自 1990 年底以来实际大幅升值，1991 年春天从钉住贸易加权的一篮子货币改钉 ECU，又让它更受 1992 年美元贬值的拖累",
         *r)
    has("ob_real", "spring of 1991")
    said("芬兰 9 月 8 日浮动以后，瑞典开始全力保卫克朗，到 9 月 16 日把隔夜贷款利率提到年率 500\\%", 9,
         F["ob_finland"][0], 9, *F["ob_500"])
    said("利率降到 50\\%", F["b93_500to50"][1])
    said("11 月中，政府没能为新的紧缩方案争取到全党的支持", 11)
    has("b93_nov", "In mid-November")
    w = F["b93_26bn"]
    said("六天里流出相当于 260 亿美元的外汇，约为瑞典 GNP 的 11\\%", 10 * w[1], w[2])
    assert w[0] == 6


def france(F, Y, Q):
    said("9 月 20 日法国以微弱多数通过了条约", 9, F["ob_june3"][1])
    has("ob_petitoui", "petit oui")
    f = F["b93_ff160"]
    said("到 9 月 23 日的七天里，法国花了 1,600 亿法郎（约 320 亿美元）保卫法郎", 9, f[3], 10 * f[0], 10 * f[1])
    rp = F["b93_repo13"]
    said("9 月 23 日，法兰西银行把 5 至 10 天的回购利率提到 13\\%", 9, rp[2], 5, 10, rp[1])
    has("b93_repo13", "five to ten-day repurchase rate")
    said("这一下提高了 2.5 个百分点，隔夜利率一度超过 24\\%", rp[0], F["b93_overnight24"][0])
    assert F["b93_reflow"] == [5] and F["b93_narrow"] == [3]
    say("此后三天法郎仍受到全力抛售", "只用了五天，资金就大量流回法国")
    said("危机拖了八个月", )
    assert F["b93_eight_months"][0] == 8
    said("到 9 月底的四个月里官方干预超过 1,600 亿美元", 9, 10 * F["b93_160bn"][1])
    assert F["b93_160bn"][0] == 4
    has("b93_160bn", "end-September")
    n = F["b93_nov22"]
    said("11 月 22 日，比塞塔与葡萄牙的埃斯库多各贬值 6\\%", 11, n[0], n[1])
    has("b93_nov22", "November", "escudo")
    said("爱尔兰中央银行一度把隔夜利率提到 100\\%，挪威克朗 12 月 10 日浮动", F["b93_irish100"][0], 12,
         F["b93_norway"][0])
    has("b93_norway", "10th December")
    i = F["b93_irish10"]
    said("1993 年 1 月 30 日爱尔兰镑贬值 10\\%，5 月 13 日比塞塔再贬 8\\%，埃斯库多再贬 6.5\\%", i[1], 1, i[0], i[2], 5,
         F["b93_may13"][0], F["b93_may13_8"][0], F["b93_may13_esc"][0])
    has("b93_irish10", "January 1993")


def crisis93(F, Y, Q):
    said("1993 年夏天轮到法郎。6 月底法国的失业率又上升", 1993, 6)
    has("b94_unemp", "Towards the end of June")
    said("7 月最后一周法郎受到大规模抛售，7 月 30 日星期五", 7, 7, F["b94_jul30"][0])
    assert datetime.date(1993, 7, 30).weekday() == 4
    has("b94_july", "In the final week of July")
    said("联邦银行 7 月买入的伙伴国货币接近 600 亿马克", 7, 10 * F["b94_dm60"][0])
    said("各国决定把汇率机制的波动幅度暂时放宽到上下各 15\\%，只有马克与荷兰盾之间仍是 2.25\\%", F["b94_15"][1],
         F["b94_guilder"][0])
    sp = F["b94_spread"]
    said("8 月最多相差 8\\% 以上，9 月接近 9\\%", 8, sp[0], 9, sp[1])
    said("24 小时利率只是逐步从 10\\% 降下来", *F["b94_ff_rate"])
    said("1993 年底 1 马克合的法郎比 1992 年 7 月底只多 0.6\\%（本书的计算）", 1993, 1, 1992, 7,
         pct(day("frf", "1993-12-31"), day("frf", "1992-07-31")))
    said("法国 9 月一周就动用了约 320 亿美元", 9, 10 * F["b93_ff160"][1])
    said("1992 年的经过不是这样。瑞典 11 月放弃克朗以前", 1992, 11)
    has("ob_rose", "reserves rose")
    # Obstfeld's note on the appearance of zero reserves in his figure 4 (row ob_artifact) is not used: the note goes
    # on to say that, counting the National Debt Office's borrowing, Sweden's reserves were arguably below zero at the
    # end of November 1992, so it does not support “储备没有耗尽” (reviewer's correction)
    has("ob_artifact", "artifact of intra-government accounting conventions")
    assert "记账惯例" not in tex_text()


def compare_cells(F) -> None:
    """The numbers and the direction words of the three boxes, from the rows and the data."""
    said("\\begin{compare}{英国与法国，1992 年 9 月}", 1992, 9)
    r = F["ew_sep16_rate"]
    said("贴现率从 10\\% 提到 12\\%，再宣布 15\\%", *r)
    said("{回购利率提到 13\\%，隔夜利率一度超过 24\\%", F["b93_repo13"][1], F["b93_overnight24"][0])
    said("{据报道一天动用多达 200 亿美元", 10 * F["ew_sep16_20bn"][1])
    said("{七天里 1,600 亿法郎，约 320 亿美元", 10 * F["b93_ff160"][0], 10 * F["b93_ff160"][1])
    assert F["b93_ff160"][2] == 7
    jul, dec = "1992-07-31", "1992-12-31"
    gb, fr = pct(day("gbp", dec), day("gbp", jul)), pct(day("frf", dec), day("frf", jul))
    assert gb > 0 and fr > 0 and gb > 10 * fr                          # both weaker against the mark: “多”
    said("\\cmprow{到 1992 年底，1 马克合的本币}{比 7 月底多 16\\%（本书的计算）}{比 7 月底多 0.9\\%（本书的计算）}",
         1992, 1, 7, gb, 7, fr)
    say("{当天退出汇率机制\\cite{bis1993}}{留在原来的平价上，五天后资金回流\\cite{bis1993}}")
    # the ECB and the Bundesbank
    said("{1957 年的《德意志联邦银行法》\\cite{bbk1957}}", F["bb_act"][1])
    said("{第一根支柱，M3 参考值 4.5\\%\\cite{ecb2001}}", F["ecb_m3"][0])
    has("gwz_1975", "monetary policy since 1975", "announced targets for monetary growth")
    n = F["gwz_norm"]
    said("{1975—1998 年公布货币目标，1988 年起是 M3\\cite{gerberding2004}}", n[2], n[3], F["gwz_t10m3"][1])
    said("{同比低于 2\\%\\cite{ecb2001}}", F["ecb_def"][0])
    said("{价格标准从 5\\% 逐步降到 1.75\\%\\cite{gerberding2004}}", n[0], n[1])
    assert n[1] < n[0]                                                     # “降到”
    has("bb_s12b", "von Weisungen der Bundesregierung unabhängig")
    has("bb_s12a", "die allgemeine Wirtschaftspolitik der Bundesregierung zu unterstützen", "unter Wahrung ihrer Aufgabe")
    say("在不妨碍本身任务的前提下支持政府的一般经济政策")
    # the one-line summaries: the same instruments and opposite outcomes; what the two banks share; the model's c
    say("\\cmpsum{两国都加息，也都大规模干预，结局却相反；为什么会这样，两种解释的回答不同（本书的概括）。}",
        "\\cmpsum{两家都不受政府指示，目标都是货币的稳定，也都没有法定的最后贷款人职责；",
        "只有调整的代价$c$大到平价从不调整时，它在汇率上才与货币联盟无异（本书的推导）。}")
    assert tex_text().count("\\cmpsum{") == tex_text().count("\\begin{compare}") == 3
    has("ob98_lolr", "no statutory mandate to act as a lender of last resort")
    has("ob98_bbk", "no statutory lender-of-lastresort role")
    # a currency union and an adjustable peg
    e = F["ew_eleven"]
    said("{能，1979 年到 1987 年 1 月调整了 11 次\\cite{ew1993}}", e[0], e[1], 1, e[2])
    said("{暂停参加即可，英国 1992 年当天退出\\cite{bis1993}}", 1992)
    has("b93_suspend", "Later that day the UK authorities decided to suspend")
    has("del_irrevocable", "irrevocably fixed exchange rates")
    print("ok the numbers and the direction words of the compare boxes")


def maastricht(F, Y, Q):
    said("条约给加入货币联盟定了四条趋同标准，欧洲货币局 1998 年的趋同报告把条文抄在专栏里", F["emi_title"][1])
    assert F["emi_box"] == [1, 4]
    p = F["emi_price"]
    said("不超过物价最稳定的至多三个成员国 1.5 个百分点", p[0])
    assert p[1] == 3
    assert F["emi_er"] == [2] and F["emi_er2"] == [2]
    say("至少两年守在汇率机制的正常波幅内")
    said("第四条是长期利率：不超过上述三国 2 个百分点", F["emi_rate"][0])
    said("过度赤字的界限写在第 104c 条与议定书里", 104)
    has("emi_104c", "Article 104c")
    said("政府赤字的参考值是 GDP 的 3\\%，政府债务的参考值是 GDP 的 60\\%", F["emi_3"][0], F["emi_60"][0])
    said("按理事会 1997 年 6 月的决定，只有丹麦、爱尔兰、卢森堡、荷兰与芬兰没有过度赤字", F["emi_june97"][0], 6)
    has("emi_june97", "except Denmark, Ireland, Luxembourg, the Netherlands and Finland")
    pr = F["emi_period"]
    said("欧洲货币局 1998 年 3 月的报告里，通胀按 1997 年 2 月到 1998 年 1 月的调和消费物价指数算", F["emi_title"][1], 3,
         pr[0], 2, pr[1], 1)
    has("emi_title", "March 1998")
    has("emi_period", "February 1997 to January 1998")
    th = F["emi_three"]
    said("通胀最低的三国是奥地利、法国与爱尔兰，分别是 1.1\\%、1.2\\% 与 1.2\\%", th[0], th[1], th[2])
    has("emi_three", "Austria (1.1%), France (1.2%) and Ireland (1.2%)")
    r27 = F["emi_ref27"]
    said("三国平均 1.2\\%，参考值是 2.7\\%", r27[0], r27[2])
    assert abs(r27[0] + r27[1] - r27[2]) < 1e-9
    r78 = F["emi_ref78"]
    said("三国的长期利率平均 5.8\\%，参考值是 7.8\\%", r78[3], r78[5])
    assert abs(r78[3] + r78[4] - r78[5]) < 1e-9 and abs(sum(r78[:3]) / 3 - r78[3]) < 0.05
    a = emi()
    # Table A against the text's quotations: the three best performers and their long-term rates
    for c, h, lr_ in (("Austria", th[0], r78[0]), ("France", th[1], r78[1]), ("Ireland", th[2], r78[2])):
        assert a.loc[(c, 1998), "hicp"] == h and a.loc[(c, 1998), "long_rate"] == lr_, c
    best = a.xs(1998, level="year")["hicp"].nsmallest(3)
    assert set(best.index) <= {"Austria", "France", "Ireland", "Germany", "Luxembourg"} and best.max() == th[2]
    over_infl = sorted(a.xs(1998, level="year").query("hicp > @r27[2]").index)
    over_rate = sorted(a.xs(1998, level="year").query("long_rate > @r78[5]").index)
    over_def = sorted(a.xs(1997, level="year").query("balance < -@F['emi_3'][0]").index)
    assert over_infl == ["Greece"] and over_rate == ["Greece"] and over_def == ["Greece"], over_def
    said("按报告的表 A，希腊的通胀、长期利率与 1997 年的赤字都高于参考值，这三项超标的，十五国里都只有它（本书的核对）",
         1997)
    assert len(a.xs(1998, level="year")) == 15
    d97 = a.xs(1997, level="year")["debt"]
    said("按 1997 年的数字，意大利与比利时的债务都在 GDP 的 120\\% 以上，债务在 60\\% 以下的只有四国（本书的计算）", 1997,
         120, F["emi_60"][0])
    assert set(d97[d97 > 120].index) == {"Italy", "Belgium"}
    under = sorted(d97[d97 < F["emi_60"][0]].index)
    assert under == ["Finland", "France", "Luxembourg", "United Kingdom"], under
    has("emi_tableA_d", "Twelve-month period ending January 1998")
    said("\\fig{euro_converge}{欧盟十五国与趋同标准。(a) 调和消费物价的通胀与长期利率（\\%，1997 年 2 月—1998 年 1 月），虚线是参考值 2.7\\% 与 7.8\\%",
         pr[0], 2, pr[1], 1, r27[2], r78[5])
    said("(b) 1997 年一般政府赤字与总债务（占 GDP 的 \\%），虚线是 3\\% 与 60\\%。实心点是 1999 年首批采用欧元的 11 国。据欧洲货币局 1998 年趋同报告的表 A",
         1997, F["emi_3"][0], F["emi_60"][0], 1999, F["ecbemu_eleven"][2], F["emi_title"][1])
    e = F["ecbemu_eleven"]
    said("1998 年 5 月，理事会认定的首批 11 国是比利时、德国、西班牙、法国、爱尔兰、意大利、卢森堡、荷兰、奥地利、葡萄牙与芬兰",
         e[1], 5, e[2])
    has("ecbemu_germany", "Belgium, Germany, Spain, France, Ireland, Italy, Luxembourg, the Netherlands, Austria, "
                          "Portugal and Finland")
    assert len(FIRST11) == e[2]
    said("债务高于 120\\% 的意大利与比利时都在里面（本书的对照）", 120)
    assert {"Italy", "Belgium"} <= set(FIRST11)
    # the United Kingdom is not set against them: it stayed out by its own notification (Protocol No. 11) and was not in
    # the ERM, which no row of the snapshots records, so “债务低于 60% 的英国却在外面” misled (reviewer's correction)
    assert "英国却在外面" not in tex_text()
    said("2001 年欧洲央行写书时，不用欧元的欧盟成员国是丹麦、瑞典与英国", F["ecb_outside"][0])
    has("ecb_outside", "Denmark, Sweden and the United Kingdom")
    said("希腊 2001 年才加入", F["ecb_greece"][3])
    # the ECB
    noted("ecb_art105", "Article 105")
    noted("ecb_art108", "Article 108")
    noted("ecb_art101", "Article 101")
    noted("ecb_art103", "Article 103")
    noted("ecb_art105", "ex Article 105")
    noted("ecb_art108", "ex Article 107")
    noted("ecb_art101", "ex Article 104)")
    noted("ecb_art103", "ex Article 104b")
    said("按条约第 105 条，欧洲中央银行体系的首要目标是维持物价稳定", 105)
    said("第 108 条（原第 107 条）规定", 108, 107)
    said("第 101 条（原第 104 条）禁止它们", 101, 104)
    said("第 103 条（原第 104b 条）是不救助条款", 103, 104)
    has("ecb_notarget", "at any particular point in time")                 # “时时”
    noted("ecb_def", "announced in 1998")
    said("欧洲央行 1998 年定义为欧元区调和消费物价的同比涨幅低于 2\\%", 1998, F["ecb_def"][0])
    assert F["ecb_pillars"] == [2]
    say("它的策略有两根支柱")
    said("广义货币 M3 增长的参考值，管理委员会定为每年 4.5\\%", F["ecb_m3"][0])


def oca(F, Y, Q):
    said("蒙代尔（Robert Mundell，1932—2021）1961 年的标准是劳动力的流动", F["gnd_mundell_born"][0],
         F["gnd_mundell_died"][0], F["mg_factor"][0])
    has("mg_start", "Mundell (1961)")
    has("mg_factor", "factor market integration")
    said("按这些标准，欧洲各国在 1990 年代初合不合适", 1990)
    said("Eichengreen 1992 年在普林斯顿的论文里用美国作参照", F["ei_title"][1])
    t = F["ei_travelers"]
    said("他转述欧洲委员会 1990 年的估计：换汇的成本对旅客平均是 2.5\\%，对 500 万美元以上的零售交易只有 0.05\\%",
         t[0], t[1], 100 * t[3], t[2])
    has("ei_travelers", "$5 million")
    said("换汇成本约占 GDP 的 0.1\\%，在小而开放、欠发达的成员国高达 1\\%，全共同体平均 0.4\\%", F["ei_large"][0],
         F["ei_small"][0], F["ei_average"][0])
    has("ei_small_return", "Fourth-tenths of a percentage point of GDP")
    say("他说，十分之四个百分点的 GDP")
    said("1992 年的计划会取消欧洲各国之间人员流动的法律限制", F["ei_barriers"][0])
    u = F["ei_us_county"]
    said("1980 年，美国有 6.2\\% 的人换了所住的县，3.3\\% 换了州", *u)
    said("英格兰与威尔士只有 1.1\\% 的人跨了统计区，德国只有 1.3\\% 的人跨了州", *F["ei_uk"])
    said("美国的联邦财政抵消一个州在衰退中约 35\\% 的收入损失", F["ei_35"][0])
    said("共同体 GNP 的 1\\% 多一点", F["ei_budget1"][0])
    s = F["ei_fed_share"]
    said("比利时是 69\\%，美国 64\\%，德国 61\\%", s[0], s[1], s[2])
    said("不超过成员国全部政府支出的 5\\%", F["ei_ec5"][0])
    said("Mongelli 2002 年为欧洲央行总结说", Y["mg60_two"])
    said("Obstfeld 1998 年说，条约没有给欧洲央行最后贷款人的法定职责", Y["ob98_lolr"])
    assert "(July 1998)" in version("e209_60")


def debate(F, Y, Q):
    said("\\subsubsection{1992 年：基本面还是自我实现}", 1992)
    said("到 1992 年夏天，平稳过渡到货币联盟的预期一直稳住了这个体系", F["ew_stabilized"][0])
    said("法郎 1993 年夏天的基本面看起来也是对的", 1993)
    has("b94_sound", "current accounts were in surplus")
    # the source says “all four explanations”, which the text does not list: the number is left out (STYLE §12.1)
    said("他们区分的几种解释都适用于 1992 年", F["ew_all_four"][1])
    assert F["ew_all_four"][0] == 4 and "四种解释" not in tex_text()
    said("国际清算银行 1994 年说", 1994)
    said("共同体的政治意志要从 20 世纪上半叶的历史去理解", 20)
    # the 0.4% is the European Commission's estimate of the saved conversion costs, which Eichengreen reports
    said("按 Eichengreen 转述的估计，省下的换汇成本只有 GDP 的 0.4\\%", F["ei_average"][0])
    has("ei_average", "They are said to average 0.4 percent of GDP")
    has("ei_travelers", "The European Commission (1990) conjectures that currency conversion costs")
    # the restrained fluctuations of the wide band are the political side's reply (no forced choice between floating
    # and a single currency); the timing after the end of capital controls is the economic side's
    said("政治的一方可以说，1993 年 8 月以后的宽幅机制里，汇率的波动相当克制", F["b94_benign"][0], 8)
    has("b94_benign", "the fluctuations have been quite restrained")
    say("经济的一方可以反问，各国为什么偏偏在资本管制取消以后签下条约")
    assert F["ew_casualty"][1] < F["b93_maastricht"][1]                 # controls gone by 1990, the treaty in 1991
    for d in ("一方说是自我实现。", "另一方说是基本面。", "一种看法是经济上的。", "另一种看法是政治上的。"):
        say(d)


def sources_box(F, Y, Q):
    said("Obstfeld（1994）用的是作者在伯克利网站上的扫描本", F["ob_pub"][0])
    p = F["ob_perm"]
    said("法兰西银行 1998 年 10 月 20 日来信准许提供这篇文章", p[1], 10, p[0])
    has("ob_perm", "Bank of France", "20 October 1998")
    has("ob_scanned", "scanned graphically, not as text")
    said("欧洲委员会 1990 年的《一个市场，一种货币》本书没有引用原文，换汇成本的估计按 Eichengreen 1992 年的转述",
         F["ei_omom"][1], F["ei_title"][1])
    said("马斯特里赫特条约的条文按欧洲货币局 1998 年的报告与欧洲央行 2001 年的书所附的摘录", F["emi_title"][1], 2001)
    assert "(2001)" in version("ecb01_60")
    said("货币局在报告里用条约原来的编号，如第 104c 条", 104)
    say("欧洲央行在书里印的是后来重新编号的条文，并注出原来的编号，正文把原来的编号写在括号里。")
    say("他在正文里没有写出$c$的值，本书按", "他在正文里没有写出$c$的值，本书取")
    c = {k: F[f"conv_{k}"][1] for k in ("dem", "itl", "esp", "frf")}
    said("1 欧元合 1.95583 马克、1936.27 里拉、166.386 比塞塔与 6.55957 法郎", 1, c["dem"], c["itl"], c["esp"], c["frf"])


def legacy(F, Y, Q):
    s3 = F["ecbemu_stage3"]
    said("欧元在 1999 年 1 月 1 日诞生", s3[1], 1, s3[0])
    has("ecbemu_stage3", "Introduction of the euro")
    f = F["conv_fixed"]
    said("欧元现钞 2002 年 1 月 1 日按固定的换算率取代了各国的钞票与硬币", f[1], 1, f[0])
    n = F["conv_21"]
    got = datetime.date.fromisoformat(meta()["sources"]["ecbconv_60"]["retrieved"])     # the page's date (STYLE §3)
    said("截至 2026 年 12 月，27 个欧盟成员国里有 21 个以欧元为法偿货币", got.year, got.month, n[1], n[0])
    said("保加利亚是 2026 年开始用欧元的", F["conv_bulgaria"][1])
    say("在欧债危机里都成了问题（本书的解读）")
    c = F["conv_frf"][1] / F["conv_dem"][1]
    said("法郎对马克的换算率是$6.55957/1.95583=3.3539$（本书的计算）", F["conv_frf"][1], F["conv_dem"][1], c)
    said("意大利的赤字从 1989 年占 GDP 的 11.4\\% 降到 1997 年的 2.7\\%", 1989, 11.4, 1997, 2.7)
    said("意大利 1997 年的赤字也是 2.7\\%，在 3\\% 的参考值以内（本书的核对）", 1997, -emi().loc[("Italy", 1997), "balance"],
         F["emi_3"][0])
    assert -emi().loc[("Italy", 1997), "balance"] < F["emi_3"][0]
    said("Obstfeld 1998 年担心的两处缺口", Y["ob98_lolr"])


def takeaways(F, Y, Q):
    said("欧洲货币体系 1979 年开始运行，以 ECU 为中心汇率的基准，干预按双边界限进行，多数货币上下各 2.25\\%",
         F["b79_mar13"][1], F["b79_margin"][0])
    e = F["ew_eleven"]
    said("1979 年到 1987 年 1 月平价调整了 11 次，此后五年没有调整", e[0], e[1], 1, e[2])
    assert F["ew_sixty"][0] == 5
    said("1990 年资本管制取消以后，可调整的固定汇率失去了缓冲。1992 年 9 月 16 日英镑与里拉退出，1993 年 8 月波动幅度放宽到上下各 15\\%",
         F["ew_stage2"][0], 1992, 9, F["b93_sep16"][0], 1993, 8, F["b94_15"][1])


def selfcheck(F, Y, Q):
    said("份额上升。篮子里马克的数量固定，马克升值以后，0.828 马克值更多的 ECU", F["b79_t_dem"][0])


def ending(F, Y, Q):
    t = tex_text()
    assert t.rstrip().endswith(NEXT)
    say("此后几年，墨西哥、东亚与俄罗斯接连出了货币危机。")
    said("英国与法国 1992 年 9 月都遭到攻击，为什么一个退出、一个留下？", 1992, 9)


def example_ecu(F):
    """ex:euro-ecu: the shares of the basket and the bilateral rate, from the table's lines."""
    d, f, i = F["b79_t_dem"], F["b79_t_frf"], F["b79_t_itl"]
    said("1979 年 3 月 13 日，篮子里有 0.828 马克、1.15 法国法郎与 109.0 里拉", F["b79_mar13"][1], 3, F["b79_mar13"][0],
         d[0], f[0], i[0])
    said("这一天 1 ECU 的中心汇率合 2.51064 马克、5.79831 法郎与 1148.15 里拉", 1, d[3], f[3], i[3])
    said("法郎与马克都守在 2.25\\% 的界限内", F["b79_margin"][0])
    shares = {k: 100 * v[0] / v[3] for k, v in (("dem", d), ("frf", f), ("itl", i))}
    said("马克占$0.828/2.51064=33.0\\%$，法郎占$1.15/5.79831=19.8\\%$，里拉占$109.0/1148.15=9.5\\%$", d[0], d[3],
         shares["dem"], f[0], f[3], shares["frf"], i[0], i[3], shares["itl"])
    assert [round(shares[k], 1) for k in ("dem", "frf", "itl")] == [d[2], f[2], i[2]]   # the table's shares that day
    said("$5.79831/2.51064=2.3095$法郎合 1 马克（本书的计算）", f[3], d[3], f[3] / d[3], 1)
    said("界限是双边中心汇率的上下各 2.25\\%，从上限走到下限，汇率变动中心汇率的 4.5\\%（本书的计算）",
         F["b79_margin"][0], 2 * F["b79_margin"][0])


# ---------------------------------------------------------------------------------------------------
def figures_data() -> None:
    """What the figures and their captions assert of their data."""
    d = fx()
    for cur in ("gbp", "itl", "esp", "frf"):
        s = per_dm(cur)
        assert pd.Timestamp("1992-07-31") in s.index and pd.Timestamp("1992-09-16") in s.index
        assert s.index.min() <= pd.Timestamp("1992-01-03") and s.index.max() >= pd.Timestamp("1993-12-30")
    # the lowest mark price of the pound in the two years, and the krona (in the data, not in the text)
    assert d["sek"].notna().sum() > 400
    lo = (1 / per_dm("gbp")).idxmin()
    assert lo.year == 1993
    a = emi()
    assert all((c, y) in a.index for c in FIRST11 for y in (1997, 1998))
    print(f"ok the data of the figures: {len(d)} days of rates, {len(a)} lines of Table A")


def model_panels() -> dict:
    """fig:euro_model: the curve of eq:euro-threshold (right side's left) and δ(ū), with the two equilibria."""
    us = [-MU + k * 2 * MU / 240 for k in range(241)]
    eq = equilibria()
    return {"u": us, "curve": [curve(u) for u in us], "delta": [100 * delta34(u) for u in us], "root2c": ROOT2C,
            "good": eq["good"], "bad": eq["bad"], "dgood": 100 * delta34(eq["good"]), "dbad": 100 * delta34(eq["bad"]),
            "mu": MU}


def fx_panels() -> dict:
    """fig:euro_fx: units per mark, index 31 July 1992 = 100."""
    base = pd.Timestamp("1992-07-31")
    out = {}
    for cur in ("gbp", "itl", "esp", "frf"):
        s = per_dm(cur)
        out[cur] = 100 * s / s.loc[base]
    return out


def converge_panels() -> dict:
    a = emi().reset_index()
    F = facts()
    return {"countries": list(a[a["year"] == 1998]["country"]), "first11": FIRST11,
            "hicp": a[a["year"] == 1998].set_index("country")["hicp"],
            "long_rate": a[a["year"] == 1998].set_index("country")["long_rate"],
            "balance": a[a["year"] == 1997].set_index("country")["balance"],
            "debt": a[a["year"] == 1997].set_index("country")["debt"],
            "ref_hicp": F["emi_ref27"][2], "ref_rate": F["emi_ref78"][5], "ref_def": F["emi_3"][0],
            "ref_debt": F["emi_60"][0]}


# ---------------------------------------------------------------------------------------------------
# 5. The book
# the life dates other chapters give (checked there against their records): words, chapter
OTHER_LIVES = [("Robert Mundell，1932—2021", "ch37_mundell")]
# what other chapters tell: (words of this chapter, chapter where it is told, words there)
EVENTS = [("\\chref{ch:transition}讲过，中欧的改革者想把自己锚在西欧", "ch59_transition", "中欧的改革者想把自己锚在西欧"),
          ("\\chref{ch:floating}讲过，共同体国家 1972 年开始了蛇形浮动，法国 1976 年第二次退出", "ch46_floating",
           "1976 年 3 月 15 日在储备累计损失 30 亿美元以后再次"),
          ("共同体国家 1972 年开始了蛇形浮动", "ch46_floating", "1972 年 3 月 21 日理事会的决议"),
          ("\\chref{ch:mundell}讲过最优货币区的几条标准：劳动力流动、开放程度、生产多样化与财政转移、金融一体化",
           "ch37_mundell", "蒙代尔（1961） & 劳动力的流动"),
          ("金融一体化（\\tabref{tab:mundell-oca}）", "ch37_mundell", "蒙代尔（1973） & 金融一体化"),
          ("\\chref{ch:interwar}讲过，按哪个平价回去，决定了由谁承担调整", "ch27_interwar",
           "按哪个平价回去，决定了由谁承担战时的通胀与战后的通缩"),
          ("\\chref{ch:budget}讲过，意大利的赤字从 1989 年占 GDP 的 11.4\\% 降到 1997 年的 2.7\\%", "ch50_budget",
           "赤字从 1989 年占 GDP 的 11.4\\% 降到 1997 年的 2.7\\%"),
          ("第二项就是\\chref{ch:credibility}的通胀偏差", "ch49_credibility", "通胀偏差}（inflation bias）"),
          ("这个模型以\\chref{ch:credibility}的封闭经济模型为本", "ch49_credibility", "\\cite{bg1983}"),
          ("与之对照的第一代模型是\\chref{ch:emcrises}的题目", "ch61_emcrises", "推导三代货币危机模型（Krugman 1979"),
          ("新兴市场的货币危机是\\chref{ch:emcrises}的题目", "ch61_emcrises", "\\label{ch:emcrises}"),
          ("在欧债危机里都成了问题（本书的解读），那是\\chref{ch:eurocrisis}的题目", "ch69_eurocrisis", "\\chapter{欧债危机}"),
          ("金本位下各国怎样调整，是\\chref{ch:depressionworld}的题目", "ch29_depressionworld", "“金色枷锁”"),
          (NEXT, "ch61_emcrises", "\\guidequestion{" + NEXT)]
# the chapters this one names, and where their labels are
LATER = {"ch:mundell": "ch37_mundell", "ch:credibility": "ch49_credibility", "ch:transition": "ch59_transition",
         "ch:floating": "ch46_floating", "ch:emcrises": "ch61_emcrises", "ch:interwar": "ch27_interwar",
         "ch:depressionworld": "ch29_depressionworld", "ch:budget": "ch50_budget", "ch:eurocrisis": "ch69_eurocrisis"}
# the chapters that point here
POINTERS = ("ch27_interwar", "ch29_depressionworld", "ch37_mundell", "ch46_floating", "ch50_budget",
            "ch69_eurocrisis")
# the persons of this chapter: their first mention gives the dates of the records
PERSONS = (("拉蒙特", "拉蒙特（Norman Lamont，1942 年生）"), ("德洛尔", "德洛尔（Jacques Delors，1925—2023）"),
           ("施莱辛格", "施莱辛格（Helmut Schlesinger，1924—2024）"), ("蒙代尔", "蒙代尔（Robert Mundell，1932—2021）"))


def book(F, Q):
    """Life dates and what other chapters tell."""
    t = tex_text()
    for words, ch in OTHER_LIVES:
        assert words in t and words in chapter(ch), (words, ch)
    for here, ch, there_ in EVENTS:
        assert here in t, here
        assert there_ in chapter(ch) or there_ in (ROOT / "zh" / f"{ch}.tex").read_text(encoding="utf-8"), (ch, there_)
    named = set(re.findall(r"\\chref\{(ch:[^}]+)\}", t)) | set(re.findall(r"\\nameref\{(ch:[^}]+)\}", t))
    assert named == set(LATER), sorted(named ^ set(LATER))
    for label, ch in LATER.items():
        assert f"\\label{{{label}}}" in (ROOT / "zh" / f"{ch}.tex").read_text(encoding="utf-8"), (label, ch)
    for ch in POINTERS:
        assert re.search(r"\\(?:chref|ref|nameref)\{ch:euro\}", chapter(ch)), ch
    body = t[t.index("\\end{chapterguide}"):]
    for name, words in PERSONS:
        assert body.count(words) == 1, name
        assert body.index(name) == body.index(words) + words.index(name), name     # the first mention gives the dates
    # the records: Delors (Library of Congress), Schlesinger (GND, with his office), Lamont (historic Hansard)
    has("loc_delors_d", "1925-07-20", "2023-12-27")
    has("gnd_schlesinger_x", "04.09.1924-23.12.2024")
    has("gnd_schlesinger_d", "Präsident", "1991-1993")
    has("ew_weekend", "Bundesbank President Helmut Schlesinger")
    has("hp_lamont", "Mr Norman Lamont", "May 8, 1942 -")
    noted("hp_lamont", "no date of death given")
    has("gnd_mundell_born", "1932-10-24")
    has("gnd_mundell_died", "2021-04-04")
    print(f"ok {len(OTHER_LIVES)} persons of other chapters, {len(EVENTS)} statements of other chapters, "
          f"{len(LATER)} other chapters named, {len(POINTERS)} chapters point here, {len(PERSONS)} persons first named "
          f"with their dates")


# the bibliography item of each document of the snapshots
ITEM_OF = {"bis79_60": "bis1979", "bis79img_60": "bis1979", "bis93_60": "bis1993", "bis93img_60": "bis1993",
           "bis94_60": "bis1994", "bis94img_60": "bis1994", "ew93_60": "ew1993", "br93_60": "branson1993",
           "obst94_60": "obstfeld1994", "obst94img_60": "obstfeld1994", "obstcc_60": "obstfeld1994",
           "delors89_60": "delors1989", "emi98_60": "emi1998", "emi98img_60": "emi1998", "emi98tab_60": "emi1998",
           "ecb01_60": "ecb2001", "s74_60": "eichengreen1992", "e209_60": "obstfeld1998", "mong_60": "mongelli2002",
           "hans92_60": "hansard1992", "hpl_60": "hansardpeople60", "loc_delors60": "loc60",
           "gnd_schlesinger60": "gnd60", "ecbconv_60": "ecbconv",
           **{f"bisxru{c}_60": "bisdata60" for c in ("gb", "de", "it", "fr", "es", "se")}}
OWN = {"bis1979", "bis1993", "bis1994", "ew1993", "branson1993", "obstfeld1994", "delors1989", "emi1998", "ecb2001",
       "eichengreen1992", "obstfeld1998", "hansard1992", "hansardpeople60", "loc60", "gnd60", "ecbconv", "bisdata60"}
# the works of other chapters' blocks this chapter cites
OTHERS = {"ecbemu", "bbk1957", "gerberding2004", "mongelli2002", "gnd37"}
# the documents whose pages a bibliography item lists
PAGED = {"bis1979": ("bis79_60", "bis79img_60"), "bis1993": ("bis93_60", "bis93img_60"),
         "bis1994": ("bis94_60", "bis94img_60"), "ew1993": ("ew93_60",), "branson1993": ("br93_60",),
         "obstfeld1994": ("obst94_60", "obst94img_60"), "delors1989": ("delors89_60",),
         "emi1998": ("emi98_60", "emi98img_60"), "ecb2001": ("ecb01_60",), "eichengreen1992": ("s74_60",),
         "obstfeld1998": ("e209_60",)}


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


def columns(src: str) -> str:
    return runs([int(c) for c in re.findall(r"col\. (\d+)", " ".join(_own()[_own()["file"] == src]["juan"]))])


@lru_cache(maxsize=None)
def block() -> tuple[str, dict[str, str], dict[str, str]]:
    """The bibliography block of Chapter 60, its items and all items of the bibliography."""
    bib = (ROOT / "references_zh.tex").read_text(encoding="utf-8")
    start = bib.index("% ---- 第 60 章")
    following = re.search(r"^% ---- 第 \d+ 章", bib[start + 1:], re.MULTILINE)
    end = start + 1 + following.start() if following else bib.index("\\end{thebibliography}")
    text = bib[start:end]
    assert bib.index("% ---- 第 59 章") < start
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
    for words in ("no figure, chart or table of any source is reproduced as an image", "row emi_rights", "row ecb_rights",
                  "rows ei_rights and ob98_rights", "row ob_perm", "Open Parliament Licence v3.0",
                  "rows bis_reuse, bis_translation and bis_original of floating_facts", "bibliographic metadata",
                  "No row quotes an e-mail address"):
        assert words in lic, words
    assert "@" not in str(m)
    has("emi_rights", "All rights reserved", "Photocopying for educational and non-commercial purposes permitted")
    has("ecb_rights", "All rights reserved", "Reproduction for educational and non-commercial purposes is permitted")
    has("ei_rights", "All rights reserved", "brief quotations")
    has("ob98_rights", "All rights reserved", "brief quotations")
    has("bis_reuse", "a limited extract of BIS Material")
    has("bisdata_terms", "the BIS must be cited")
    fm, em = load_snapshot(FX)[1], load_snapshot(EMI)[1]
    assert "row bisdata_terms of floating_facts" in fm["license"] and "@" not in str(fm) + str(em)
    assert "row emi_rights of euro_facts" in em["license"]
    text, items, allitems = block()
    assert FETCH in unescape(text)
    for n in ("euro\\_facts", "euro\\_bis\\_fx", "euro\\_emi98", "monetarism\\_facts", "credibility\\_facts",
              "mundell\\_facts", "floating\\_facts"):
        assert n in text, n
    assert f"共 {len(items)} 条" in text
    assert set(items) == OWN, sorted(set(items) ^ OWN)
    for key in ("bis1979", "bis1993", "bis1994", "ew1993", "branson1993", "obstfeld1994", "delors1989", "emi1998",
                "ecb2001", "eichengreen1992", "obstfeld1998"):
        assert "正文里的中文是本书的翻译" in items[key], key
    for key in ("bis1979", "bis1993", "bis1994"):
        assert "不是国际清算银行的官方译文" in items[key] and "the original content can be found at" in items[key], key
    # every document is named by its URL and SHA-256
    docs = dict(m["sources"])
    docs.update(fm["documents"])
    docs.update(em["documents"])
    for key, s in docs.items():
        body = allitems[ITEM_OF[key]]
        assert unescape(s["url"]) in unescape(body), key
        assert s["sha256"] in body, key
    assert {ITEM_OF[k] for k in docs} == OWN | {"mongelli2002"}
    # the pages of each work, as the snapshot's rows have them
    for item, srcs in PAGED.items():
        off = OFFSETS[srcs[0]]
        tail = f" {'+' if off > 0 else '−'} {abs(off)}"
        want = f"第 {printed(*srcs)} 页（PDF 第 {pdf(*srcs)} 页；印刷页码 = PDF 页码{tail}）"
        assert want in items[item], (item, want)
    assert f"第 {columns('hans92_60')} 栏" in items["hansard1992"]
    assert f"PDF 第 {pdf('mong_60')} 页" in allitems["mongelli2002"]
    # the published data, from the rows
    assert "n° 43" in items["obstfeld1994"] and "1994" in items["obstfeld1994"]
    assert "189--213" in items["obstfeld1994"] and "pp. 189-213" in version("obst94_60")
    assert "1993(1): 51--143" in items["ew1993"] and "pp. 51-143" in version("ew93_60")
    assert "125--129" in items["branson1993"] and "pp. 125-129" in version("br93_60")
    assert "No. 74" in items["eichengreen1992"] and "December 1992" in items["eichengreen1992"]
    assert "No. 209" in items["obstfeld1998"] and "July 1998" in items["obstfeld1998"]
    assert "The Logic of Currency Crises" in items["obstfeld1994"] and "The Unstable EMS" in items["ew1993"]
    assert "Should the Maastricht Treaty Be Saved?" in items["eichengreen1992"]
    assert "EMU: Ready or Not?" in items["obstfeld1998"] and "Convergence Report" in items["emi1998"]
    assert "Report on economic and monetary union in the European Community" in items["delors1989"]
    assert "The Monetary Policy of the ECB" in items["ecb2001"]
    assert "n85315383" in items["loc60"] and "Delors, Jacques" in items["loc60"]
    assert "118759345" in items["gnd60"] and "Schlesinger, Helmut" in items["gnd60"]
    assert "Mr Norman Lamont" in items["hansardpeople60"]
    # the other chapters' items say what this chapter uses
    for item, words in (("mongelli2002", ("第 60 章另用",)), ("ecbemu", ("第 60 章另用",)),
                        ("gerberding2004", ("第 60 章另用",)), ("bbk1957", ("第 60 章另用",)),
                        ("gnd37", ("第 60 章另用蒙代尔的记录",)), ("bisdata46", ("第 60 章的日数据见 bisdata60 条",))):
        for w in words:
            assert w in allitems[item], (item, w)
    cited = {k.strip() for c in re.findall(r"\\cite\{([^}]+)\}", tex_text()) for k in c.split(",")}
    assert cited <= set(allitems), sorted(cited - set(allitems))
    own = set(items)
    others = cited - own
    assert others == OTHERS, sorted(others ^ OTHERS)
    assert own <= cited, sorted(own - cited)
    print(f"ok {len(cited)} works cited, {len(items)} in the bibliography block of Chapter 60")


MARKERS = {"本书的解读": 5, "本书的计算": 18, "本书的推导": 2, "本书的概括": 9, "本书的设定": 1, "本书的核对": 8,
           "本书的对照": 2}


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
                "数据显示", "调查显示", "正文说", "演讲里写", "条约说", "年报说", "报告提出", "法令要求", "报告用"):
        assert bad not in t, bad
    frame = re.compile(r"按[^，。；“”]{0,40}?的(?:说法|转述|解释|估计|叙述|描述|判断|概括|统计|数|记录|计算|整理|表|指数|数据库|定义|分类|综述|数据|区分|说明|模型|汇率)")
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
        if s.startswith("\\cmprow{"):
            assert all(cell.count("；") <= 1 for cell in s.split("}{")), s
            continue
        assert s.count("；") <= 1, s
    assert t.count("\\begin{compare}") == 3 and t.count("\\begin{case}") == 1 and t.count("\\begin{pitfall}") == 1
    assert t.count("\\begin{deeper}[史料说明]") == 1 and t.count("\\begin{deeper}") == 1
    assert t.count("\\begin{keyeq}") == 5 and t.count("\\begin{equation}") == 0 and t.count("\\begin{align}") == 0
    assert t.count("\\begin{example}") == 2 and t.count("\\fig{") == 3 and t.count("\\begin{table}") == 1
    # the symbols of Appendix B: no stars (the star is r*'s)
    assert not re.findall(r"\^\{?\*", t)
    # the case box is outside the United States and the United Kingdom
    assert "瑞典" in t[t.index("\\begin{case}"):t.index("\\end{case}")]
    print("ok " + "，".join(f"{w} {t.count(w)}" for w in MARKERS))


def main() -> None:
    df = _rows()
    F, Y, Q = facts(), years(), quotes()
    check_readings(_own())
    check_text(df)
    for part in (guide, opening, world, model_text, crisis, fx_text, sweden, france, crisis93, maastricht, oca, debate,
                 sources_box, legacy, takeaways, selfcheck, ending):
        part(F, Y, Q)
    example_ecu(F)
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
