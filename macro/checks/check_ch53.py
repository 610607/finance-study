"""Chapter 53 (实际经济周期): every number and every quotation in zh/ch53_rbc.tex.

    python3 checks/check_ch53.py

Inputs:
  rbc_facts                     quotations of the chapter's sources with their page: the Prize Lectures of Prescott
                                and Kydland (2004) and the Royal Swedish Academy of Sciences' scientific background for
                                the 2004 prize; Rebelo's survey (2005, the author's version); Hayashi's slides (RIETI,
                                2003) and the EconPapers record of Hayashi and Prescott (2002); Kawamoto (2005); the
                                Federal Reserve Bank of San Francisco's page on Fernald's quarterly TFP and its site
                                policies; BEA's terms of reuse; the statsmodels documentation of the HP filter;
                                Crossref records. data/fetch/verify_web_quotes.py checks the quotations against the
                                documents; data/fetch/rbc53.py fetches them
  credibility_facts             the Nobel site's terms (nbc_quote), checked by Chapter 49's script (REUSED)
  rbc_us_quarterly              the BEA's NIPA files: real GDP, real consumption and the quantity indexes of its
                                three parts, real investment, 1954Q1-2019Q4
  rbc_tfp                       Fernald's quarterly series (the workbook of 6 November 2026), 1954:Q1-2019:Q4; its
                                rates of business output and hours, cumulated, also give hours and output per hour
  naturalrate_us_1959_1985      the unemployment rate of 1979 and 1982 (Economic Report of the President 2000, table
                                B-40), fetched and checked by Chapter 44's script (REUSED_DATA)
  zh/ch...                      the statements of other chapters that this chapter repeats (EVENTS); the chapters that
                                point here (POINTERS)

This script

1. reads the numbers of every row of rbc_facts from its quotation by the rules of READINGS and compares them with
   the value column;
2. finds every “…” of the text among the renderings of TRANSLATIONS, and the words of the source each one renders
   (KEYWORDS) in the rows; the quotations stay short;
3. checks each number of the text with said(): the phrase is in the text and each number is the value of a row, a
   value of the data snapshots, a teaching input, or a result of the model (solved with linearsolve 3.6.3, Klein's
   method, and simulated as Cooley and Prescott did) or of statsmodels' HP filter on the data; every Arabic number of
   the text must lie in a phrase said() read (coverage()); every chain a = b of plain arithmetic in the text's math
   holds (arithmetic());
4. checks the key equations as printed and the claims made of them (models()), the data of the figures
   (figsrc/fig_ch53.py imports the model and the data from here), the life dates, what other chapters tell, the
   licences and the bibliography block of Chapter 53;
5. lists the rows no "% 据:" anchor of the text names (common.anchors).

linearsolve's own log-linearization (log_linear=True) fails under pandas 3 (it calls Series.ravel, which pandas 3
removed). The library is not changed: the model is written in the logs of its variables and linearized
(log_linear=False), which is the same approximation; models() checks both claims.

Set CH53_TEX to a scratch copy of the chapter to run the checks on it (mutation tests).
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
from scipy.sparse import SparseEfficiencyWarning
from statsmodels.tsa.filters.hp_filter import hpfilter
from common import ROOT, anchors, load_snapshot, quoted

TEX = Path(os.environ.get("CH53_TEX", ROOT / "zh" / "ch53_rbc.tex"))   # a scratch copy for mutation tests
GUIDE = "衰退会不会只是经济对技术冲击的最优反应？"
PREV = GUIDE                                        # Chapter 52's NEXT
NEXT = "理性的企业为什么不随时调价？"                  # Chapter 54's question
FETCH = "data/fetch/rbc53.py"
QUARTERLY, TFP = "rbc_us_quarterly", "rbc_tfp"
# the rows of other snapshots this chapter relies on, with the script that fetches each snapshot
REUSED = {"credibility_facts": ("data/fetch/credibility49.py", ("nbc_quote",))}
# the data snapshots of other chapters, with the script that fetches each
REUSED_DATA = {"naturalrate_us_1959_1985": "data/fetch/naturalrate44.py"}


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
    df, m = load_snapshot("rbc_facts", dtype=str, keep_default_na=False)
    assert 53 in m["used_in"] and m["fetch"] == FETCH
    assert df["id"].is_unique
    return df


@lru_cache(maxsize=None)
def _rows() -> pd.DataFrame:
    """The rows of rbc_facts and the rows of other snapshots that the chapter relies on."""
    parts = [_own().assign(snapshot="rbc_facts")]
    for name, (fetch, ids) in REUSED.items():
        df, m = load_snapshot(name, dtype=str, keep_default_na=False)
        assert 53 in m["used_in"] and m["fetch"].startswith(fetch), name
        sub = df[df["id"].isin(ids)]
        assert sorted(sub["id"]) == sorted(ids), (name, sorted(set(ids) - set(sub["id"])))
        parts.append(sub.assign(snapshot=name))
    out = pd.concat(parts, ignore_index=True)
    assert out["id"].is_unique, out["id"][out["id"].duplicated()].tolist()
    return out


@lru_cache(maxsize=None)
def meta() -> dict:
    return load_snapshot("rbc_facts")[1]


@lru_cache(maxsize=None)
def other_meta(name: str) -> dict:
    return load_snapshot(name)[1]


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


@lru_cache(maxsize=None)
def data(name: str) -> pd.DataFrame:
    df, m = load_snapshot(name)
    assert 53 in m["used_in"] and m["fetch"] == REUSED_DATA.get(name, FETCH), name
    return df


@lru_cache(maxsize=None)
def data_meta(name: str) -> dict:
    return load_snapshot(name)[1]


def version(key: str) -> str:
    return meta()["sources"][key]["version"]


# ---------------------------------------------------------------------------------------------------
# 1. Readings of the numbers (the same rules wrote the value column when the snapshot was built)
SMALL = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
         "ten": 10}


def cardinal(s: str) -> float:
    """An English cardinal: 'seven'."""
    return float(sum(SMALL.get(w, 0) for w in s.lower().replace("-", " ").split()))


def figure(s: str) -> float:
    """'1,000', '30.5', '.28', '-0.15' and full-width digits."""
    return float(unicodedata.normalize("NFKC", s).replace(",", "").replace("−", "-"))


def yy(s: str) -> float:
    """'1973-98': the second year of a range written with two digits (all of them in the 1900s)."""
    return 1900.0 + float(s)


# a figure with its sign: a minus that follows no letter, digit, bracket, per cent sign or point
FIGURES = re.compile(r"((?<![\w)%.,])[-−])?(\d[\d,]*(?:\.\d+)?|\.\d+)")
HOW = {"num": figure, "card": cardinal, "yy": yy}
# the rows read with every figure of the quotation, with their signs (the rows of tables)
ALL_FIGURES = ("adv_t1_sd", "adv_t1_corr", "hay_8391", "hay_9100", "kaw_t1_hp")
# id -> [(phrase, how)], in order. A phrase 'context|word' is searched as a whole and read from `word`. The rows of
# neither READINGS nor ALL_FIGURES read nothing.
READINGS: dict[str, list[tuple[str, str]]] = {
    "epl_summer80": [("summer of |1980", "num")],
    "epl_draft": [("summer of |1980", "num")],
    "epl_lp": [("Plosser (|1983", "num")],
    "epl_propagation": [("In the |1970", "num")],
    "epl_ignored": [("of the |1970", "num")],
    "epl_hp78": [("so in |1978", "num")],
    "epl_10times": [("varies |10", "num")],
    "epl_hansen_ttb": [("Hansen (|1985", "num")],
    "epl_money1980": [("the |1954", "num"), ("-|1980", "num")],
    "epl_major": [("Prescott (|1986", "num"), ("close to |3", "num"), ("period |1954", "num"), ("-|1981", "num")],
    "epl_3": [("must be |3", "num")],
    "epl_hansen10": [("Hansen (|1985", "num"), ("fluctuations |10", "num")],
    "epl_lottery": [("Townsend (|1984", "num"), ("a, |1984", "num")],
    "epl_heckman": [("MaCurdy (|1980", "num"), ("as high as |10", "num")],
    "epl_g7": [("Prescott (|2004", "num"), ("G-|7", "num")],
    "epl_g7rates": [("rates near |0.40", "num"), ("Italy near |0.60", "num")],
    "epl_g7pred": [("elasticity of |3", "num")],
    "epl_title": [("December |8", "num"), (", |2004", "num")],
    "fkl_title": [("December |8", "num"), (", |2004", "num")],
    "fkl_lucas": [("Lucas, |1980", "num")],
    "fkl_70": [("around |70", "num")],
    "fkl_arg20": [("in the |1980", "num"), ("over |20", "num")],
    "fkl_argsolow": [("up to |1980", "num")],
    "fkl_argmodel": [("of the |1980", "num"), ("after |1999", "num"), ("for the |1990", "num")],
    "fkl_argcap": [("in |1999", "num"), ("almost |20", "num")],
    "fkl_argti": [("before |1990", "num")],
    "fkl_ref_kp": [("Prescott (|1982", "num"), ("Econometrica, |50", "num"), ("(|6", "num"), ("): |1345", "num"),
                   ("-|1370", "num")],
    "adv_title": [("Nobel |11", "num"), ("October |2004", "num")],
    "adv_ref_kp": [("Prescott (|1982", "num"), ("Econometrica, |50", "num"), (", |1345", "num"), ("-|1371", "num")],
    "adv_2pct": [("around |2", "num"), ("approximately |100", "num"), ("factor of |seven", "card")],
    "adv_samesd": [("Prescott (|1982", "num")],
    "adv_pref": [("endowment is |1", "num")],
    "adv_10pct": [("order of |10", "num")],
    "adv_ky": [("about |8", "num")],
    "adv_r": [("about |0.015", "num")],
    "adv_share": [("about |0.35", "num")],
    "adv_hours": [("about |0.2", "num")],
    "adv_rhosigma": [("above) of |0.95", "num"), ("above) of |0.7", "num")],
    "adv_table1": [("Prescott (|1995", "num")],
    "adv_sample": [("quarter of |1954", "num"), ("quarter of |1991", "num")],
    "adv_t1_ref": [("in Table |1", "num")],
    "adv_sim100": [("simulated |100", "num"), ("length of |150", "num")],
    "adv_autocorr": [("quarters is |0.70", "num"), ("it is |0.85", "num")],
    "adv_sw": [("Wouters (|2003", "num")],
    "adv_coined": [("Plosser (|1983", "num")],
    "reb_march": [("March |2005", "num")],
    "reb_three": [("their |1982", "num")],
    "reb_nomoney": [("Prescott (|1982", "num")],
    "reb_equity": [("Prescott (|1985", "num")],
    "reb_75": [("Prescott (|1986", "num"), ("near |75", "num")],
    "reb_tfp86": [("Prescott (|1986", "num")],
    "reb_forecast": [("Hall (|1988", "num"), ("Evans (|1992", "num")],
    "reb_12pct": [("fell in |12", "num"), ("between |1947", "num"), ("and |2005", "num")],
    "reb_gali": [("Gali (|1999", "num")],
    "reb_ist": [("Fisher (|2003", "num"), ("for |50", "num"), ("and |40", "num"), ("than |10", "num")],
    "hay_title": [("Aged |20", "num"), ("-|69", "num")],
    "hpa_cite": [("Dynamics , |2002", "num"), ("vol. |5", "num"), ("issue |1", "num"), (", |206", "num"),
                 ("-|235", "num")],
    "kaw_method": [("years |1973", "num"), ("-|98", "yy")],
    "kaw_t5": [("over |1990", "num"), ("-|98", "yy"), ("was |2.1", "num"), ("to |3.0", "num"), ("for |1973", "num"),
               ("-|80", "yy"), ("and |2.3", "num"), ("for |1980", "num"), ("-|90", "yy")],
    "kaw_t1_cols": [("year |1960", "num"), ("-|70", "yy"), (" |1970", "num"), ("-|80", "yy"), (" |1980", "num"),
                    ("-|90", "yy"), (" |1990", "num"), ("-|2000", "num")],
    "kaw_jip": [("over |1990", "num"), ("-|98", "yy"), ("just |0.5", "num"), ("with |1.6", "num"), ("the |1980", "num")],
    "kaw_54": [("Among the |84", "num"), ("focuses on |54", "num")],
    "sff_ref": [("Fernald. |2014", "num")],
    "smd_1600": [("value of |1600", "num")],
    "crf_kp1982": [("|1345", "num"), ("10.2307 |50", "num")],
    "crf_hp1997": [("|1", "num"), ("10.2307 |29", "num")],
    "crf_klein2000": [("|1405", "num"), ("-|1423", "num"), ("10.1016 |24", "num")],
    "crf_rebelo2005": [("|217", "num"), ("-|238", "num"), ("10.1111 |107", "num")],
    "crf_hp2002": [("|206", "num"), ("-|235", "num"), ("10.1006 |5", "num")],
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


N_QUOTED = 74
# printed page = PDF page + offset (the lectures and Kawamoto); Rebelo's version prints the PDF page
OFFSETS = {"epl2004_53": 369, "fkl2004_53": 340, "kawamoto2005_53": 112}
BY_PDF_PAGE = ("adv2004_53", "hayashi2003_53")


def check_readings(df: pd.DataFrame) -> None:
    src = meta()["sources"]
    n = 0
    for r in df.itertuples():
        assert r.file in src, (r.id, r.file)
        assert r.quote, f"{r.id}: no quotation"
        vals = [float(x) for x in r.value.split(";")] if r.value else []
        got = read_text(r.id, " ".join(r.quote.split()))
        n += bool(vals)
        assert [round(g, 6) for g in got] == [round(v, 6) for v in vals], f"{r.id}: read {got}, value column {vals}"
    quoted("rows with values, each read from its quotation", n, N_QUOTED)
    assert set(READINGS) | set(ALL_FIGURES) <= set(df["id"]) and not set(READINGS) & set(ALL_FIGURES)
    notes = meta()["notes"]
    # the notes say how the rows are read: the rows of tables, the cardinal, the years of two digits
    m = re.search(r"([a-z0-9_, ]+): every figure of the quotation", notes)
    assert m and set(re.split(r",\s*", m.group(1).strip())) == set(ALL_FIGURES), m and m.group(1)
    card = [r for r, rules in READINGS.items() if any(h == "card" for _, h in rules)]
    two = [r for r, rules in READINGS.items() if any(h == "yy" for _, h in rules)]
    assert card == ["adv_2pct"] and "adv_2pct: 'seven' as 7" in notes
    m = re.search(r"([a-z0-9_, ]+): the second year of", notes)
    assert m and set(re.split(r",\s*", m.group(1).strip())) == set(two), m and m.group(1)
    crf = [r for r in df["id"] if r.startswith("crf_")]
    assert all(f"{r}" in notes for r in crf) and "the pages and the volume are read" in notes
    assert set(src) == set(df["file"]), sorted(set(src) ^ set(df["file"]))
    # printed pages against PDF pages
    for key, off in OFFSETS.items():
        assert f"printed page = PDF page + {off}" in version(key), key
        for r in df[df["file"] == key].itertuples():
            g = re.fullmatch(r"p\. (\d+) \(PDF p\. (\d+)\)", r.juan)
            assert g and int(g.group(1)) == int(g.group(2)) + off, (r.id, r.juan)
    assert "printed page = PDF page" in version("rebelo2005_53")
    for r in df[df["file"] == "rebelo2005_53"].itertuples():
        assert re.fullmatch(r"p\. \d+", r.juan), (r.id, r.juan)
    for key in BY_PDF_PAGE:
        assert "cited by PDF page" in version(key), key
        for r in df[df["file"] == key].itertuples():
            assert re.fullmatch(r"PDF p\. \d+", r.juan), (r.id, r.juan)
    for r in df.itertuples():
        fmt = src[r.file]["format"]
        if fmt == "html":
            assert r.juan == "web page", (r.id, r.juan)
        elif fmt == "json":
            assert r.juan == "API record", (r.id, r.juan)
    print(f"ok {len(df)} rows; {len(READINGS)} read by rules, {len(ALL_FIGURES)} by all their figures")


# ---------------------------------------------------------------------------------------------------
# 2. The quotations of the text: each “…” is a rendering of words of rows
TRANSLATIONS = {
    "建设需要时间": ("epl_draft", "adv_ttb"),
    "实际": ("epl_realterm",),
    "朴素": ("sff_improve",),
    "时间不一致病": ("fkl_argti",),
    "股权溢价之谜": ("reb_puzzle",),
}
# the words of the source each rendering renders, in the quotation
KEYWORDS = {
    "epl_draft": ['"Time to Build"'],
    "adv_ttb": ['"time-to-build"'],
    "epl_realterm": ["The term real"],
    "sff_improve": ['"naive"'],
    "fkl_argti": ['"time-inconsistency disease"'],
    "reb_puzzle": ['"equity premium puzzle"'],
}


def tex_text() -> str:
    return "\n".join(l for l in TEX.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("%"))


def text_quotations() -> list[str]:
    """The “…” of the text; the closing question is Chapter 54's and the chapter's own question is in the guide and at
    the end of the opening (both checked by guide() and opening())."""
    t = tex_text().rstrip()
    assert t.endswith(NEXT), "the last words are not Chapter 54's question"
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
    # the title of the paper, in 《》, is the published one
    assert "《建设需要时间与总量波动》" in tex_text()
    has("crf_kp1982", "Time to Build and Aggregate Fluctuations")
    print(f"ok {n} quotations of the text found in the snapshots ({len(used)} distinct)")


# ---------------------------------------------------------------------------------------------------
# 3. Numbers: said() and the parts of the text it does not read
AMOUNT = re.compile(r"(\d[\d,]*(?:\.\d+)?)")
# what is not a number of the story: labels, citations, cross-references, the key equation (models() reads it), the
# display math, the sub- and superscripts of the math, the column count of a table, the figures' labels
MASKS = [re.compile(r"\\begin\{keyeq\}.*?\\end\{keyeq\}", re.DOTALL),
         re.compile(r"\\\[.*?\\\]", re.DOTALL),
         re.compile(r"\\(?:label|cite|chref|secref|figref|tabref|exref|eqref|ref|nameref|url|fig)\{[^}]*\}"),
         re.compile(r"_\{[^}]*\}|_\d"),
         re.compile(r"\^\{\d+\}|\^\d"),
         re.compile(r"\\multicolumn\{\d+\}"),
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


N_ARITHMETIC = 8


def arithmetic() -> None:
    """Every chain a = b (or a ≈ b) of the text's math whose parts are plain arithmetic holds, to the rounding of the
    printed result; a per cent sign divides by 100."""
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


MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]


def month(rid: str, name: str) -> int:
    """The month a row prints by its English name."""
    has(rid, name)
    return MONTHS.index(name) + 1


# ---------------------------------------------------------------------------------------------------
# The data: the BEA's quarterly series; Fernald's TFP, business output and hours; the unemployment rate (ERP 2000)
NAMES = {"y": "A191RX", "c": "DPCERX", "nd": "DNDGRA", "sv": "DSERRA", "du": "DDURRA", "i": "A006RX"}
FERNALD = {"h": "dhours", "yl": ("dY", "dhours")}  # hours; output per hour = business output less hours
LAMBDA = 1600.0                                     # statsmodels' suggestion for quarterly data (smd_1600)
FULL = ("1954-01-01", "2019-10-01")                 # the chapter's sample
CP = ("1954-01-01", "1991-04-01")                   # Cooley and Prescott's sample (adv_sample)
LATE = ("1984-01-01", "2019-10-01")                 # 1984 onwards
EARLY = ("1954-01-01", "1983-10-01")                # before 1984


def hp(x) -> np.ndarray:
    """The cyclical component of statsmodels' hpfilter with λ = 1600 (its SparseEfficiencyWarning silenced)."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", SparseEfficiencyWarning)
        cycle, trend = hpfilter(np.asarray(x, dtype=float), LAMBDA)
    return np.asarray(cycle)


@lru_cache(maxsize=None)
def quarterly() -> pd.DataFrame:
    """The natural logs of the eight series, 1954Q1-2019Q4: the BEA's six, and the business sector's hours and output
    per hour, Fernald's quarterly rates (400 times the change of the log) cumulated and divided by 400 (the logs up to
    a constant, which the HP filter's trend absorbs)."""
    df = data(QUARTERLY)
    assert list(df.columns) == ["date"] + list(NAMES.values())
    df = df.set_index(pd.to_datetime(df["date"])).drop(columns="date")
    assert len(df) == 264 and df.index[0] == pd.Timestamp(FULL[0]) and df.index[-1] == pd.Timestamp(FULL[1])
    assert (df > 0).all().all() and not df.isna().any().any()
    out = pd.DataFrame({k: np.log(df[code]) for k, code in NAMES.items()}, index=df.index)
    f = tfp()
    assert [f"{d.year}:Q{d.quarter}" for d in df.index] == list(f.index)           # the same 264 quarters
    out["h"] = np.cumsum(f["dhours"].to_numpy()) / 400
    out["yl"] = np.cumsum((f["dY"] - f["dhours"]).to_numpy()) / 400
    assert set(out.columns) == set(NAMES) | set(FERNALD)
    return out


@lru_cache(maxsize=None)
def cycles(start: str, end: str) -> pd.DataFrame:
    """The cyclical components of the logs, in per cent: statsmodels' hpfilter with λ = 1600, over [start, end]."""
    df = quarterly().loc[start:end]
    return pd.DataFrame({k: 100 * hp(df[k]) for k in df.columns}, index=df.index)


def sd(start: str, end: str, k: str) -> float:
    return float(cycles(start, end)[k].std(ddof=0))


def corr(start: str, end: str, k: str) -> float:
    c = cycles(start, end)
    return float(c[k].corr(c["y"]))


@lru_cache(maxsize=None)
def unrate() -> pd.Series:
    """The civilian unemployment rate, annual average, 1959-1985 (ERP 2000, table B-40)."""
    s = data("naturalrate_us_1959_1985").set_index("year")["unemp_pct"]
    assert s.index[0] == 1959 and s.index[-1] == 1985 and len(s) == 27
    return s


@lru_cache(maxsize=None)
def tfp() -> pd.DataFrame:
    """Fernald's quarterly rates (per cent, annual rate), indexed 'YYYY:QN'."""
    df = data(TFP).set_index("date")
    assert list(df.columns) == ["dY", "dhours", "dtfp", "dutil", "dtfp_util"]
    assert len(df) == 264 and df.index[0] == "1954:Q1" and df.index[-1] == "2019:Q4"
    assert np.allclose(df["dtfp_util"], df["dtfp"] - df["dutil"], atol=1e-9)     # the readme's definition
    return df


def tfp_change(col: str, start: str = "2008:Q1", end: str = "2009:Q2") -> float:
    """The change over the quarters, in log points (per cent): the sum of the annual rates divided by 4."""
    df = tfp()
    return float(df.loc[start:end, col].sum() / 4)


# ---------------------------------------------------------------------------------------------------
# The model: the scientific background's special case, calibrated as it says, solved with linearsolve
EQ = ("u_1(c_t,1-l_t)=\\beta\\,E_t\\bigl[u_1(c_{t+1},1-l_{t+1})\\,(1+r_{t+1}-\\delta)\\bigr],\\\\\n"
      "u_1(c_t,1-l_t)\\,w_t=u_2(c_t,1-l_t),\\qquad r_t=\\frac{\\partial f}{\\partial k},\\qquad "
      "w_t=\\frac{\\partial f}{\\partial l}.")
EQ_LOG = "\\ln y_{t+1}=\\ln z_{t+1}+\\alpha\\ln y_t+\\text{常数}."
SHOCK = 0.01                                        # fig:rbc_irf: technology 1 % above its mean
HORIZON = 41                                        # quarters of the impulse responses (t0 = 1)
N_SIM, T_SIM = 100, 150                             # Cooley and Prescott's 100 runs of 150 quarters (adv_sim100)
DROP = 300                                          # quarters dropped at the start of each run (the book's choice)
SELF_KY = 10.0                                      # 自测题 1
VARS = ["z", "k", "c", "l", "y", "i", "yl"]


def inputs() -> dict[str, float]:
    """The long-run statistics of the scientific background (adv_ky, adv_r, adv_share, adv_hours, adv_rhosigma)."""
    F = facts()
    return dict(ky=F["adv_ky"][0], r=F["adv_r"][0], alpha=F["adv_share"][0], l=F["adv_hours"][0],
                rho=F["adv_rhosigma"][0], sigma=F["adv_rhosigma"][1] / 100)


def calibrate(ky: float | None = None, delta1: bool = False) -> dict[str, float]:
    """ex:rbc-calibration: the parameters and the steady state (technology 1). With delta1, δ = 1 (the deeper box)."""
    I = inputs()
    a, r, l = I["alpha"], I["r"], I["l"]
    ky = I["ky"] if ky is None else ky
    beta = 1 / (1 + r)
    if delta1:
        delta, rk = 1.0, 1 / beta                            # 1 = β f_k when δ = 1
    else:
        rk = a / ky                                          # f_k = α y/k
        delta = rk - r
    k = l * (rk / a) ** (1 / (a - 1))
    y = k ** a * l ** (1 - a)
    i = delta * k
    c = y - i
    w = (1 - a) * y / l
    phi = w / c / (w / c + 1 / (1 - l))                      # (1-φ) w/c = φ/(1-l)
    return dict(alpha=a, beta=beta, delta=delta, phi=phi, rho=I["rho"], sigma=I["sigma"], rk=rk, k=k, y=y, i=i, c=c,
                l=l, w=w)


def equations(logs: bool):
    """The equilibrium conditions: AR(1) technology, the Euler equation, the labour condition, the production
    function, the resource constraint, capital accumulation, output per hour. With logs, the variables are the logs of
    the model's quantities."""
    def eq(fwd_, cur_, p):
        fwd, cur = (np.exp(fwd_), np.exp(cur_)) if logs else (fwd_, cur_)
        return np.array([
            p.rho * np.log(cur.z) - np.log(fwd.z),
            (1 - p.phi) / cur.c - p.beta * (1 - p.phi) / fwd.c
            * (p.alpha * fwd.z * fwd.k ** (p.alpha - 1) * fwd.l ** (1 - p.alpha) + 1 - p.delta),
            (1 - p.phi) / cur.c * (1 - p.alpha) * cur.z * cur.k ** p.alpha * cur.l ** (-p.alpha) - p.phi / (1 - cur.l),
            cur.z * cur.k ** p.alpha * cur.l ** (1 - p.alpha) - cur.y,
            cur.y - cur.c - cur.i,
            (1 - p.delta) * cur.k + cur.i - fwd.k,
            cur.y / cur.l - cur.yl])
    return eq


def build(p: dict[str, float], logs: bool = True, log_linear: bool = False):
    """linearsolve's model, at the steady state of p, approximated and solved (Klein's method)."""
    par = pd.Series({k: p[k] for k in ("alpha", "beta", "delta", "phi", "rho")})
    m = ls.model(equations=equations(logs), variables=VARS, shock_names=["e_z"], parameters=par, n_states=2,
                 n_exo_states=1)
    ss = pd.Series(dict(z=1.0, k=p["k"], c=p["c"], l=p["l"], y=p["y"], i=p["i"], yl=p["y"] / p["l"]))[VARS]
    m.set_ss(np.log(ss) if logs else ss)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        m.approximate_and_solve(log_linear=log_linear)
    return m


@lru_cache(maxsize=None)
def model():
    return build(calibrate())


@lru_cache(maxsize=None)
def irf() -> pd.DataFrame:
    """fig:rbc_irf: the paths after technology 1 % above its mean in quarter 1, per cent deviations from the steady
    state (quarter 0 is the steady state)."""
    m = model()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        m.impulse(T=HORIZON, t0=1, shocks=[SHOCK], normalize=False)
    ir = m.irs["e_z"][VARS] * 100
    assert len(ir) == HORIZON and np.allclose(ir.iloc[0], 0)
    return ir.reset_index(drop=True)


@lru_cache(maxsize=None)
def simulated() -> dict[str, float]:
    """tab:rbc-moments: the averages over N_SIM runs of T_SIM quarters (seeds 0, 1, ...) of the standard deviations of
    the HP cycles (per cent, ddof = 0), their correlations with output and output's first-order autocorrelation."""
    m = model()
    p = calibrate()
    rows = []
    for s in range(N_SIM):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            m.stoch_sim(T=T_SIM, drop_first=DROP, covariance_matrix=np.array([[p["sigma"] ** 2]]), seed=s,
                        normalize=False)
        d = m.simulated
        assert len(d) == T_SIM
        cyc = pd.DataFrame({k: 100 * hp(d[k]) for k in ("y", "c", "i", "l", "yl")})
        row = {f"sd_{k}": float(cyc[k].std(ddof=0)) for k in cyc}
        row |= {f"cr_{k}": float(cyc[k].corr(cyc["y"])) for k in cyc if k != "y"}
        row["ac_y"] = float(pd.Series(cyc["y"]).autocorr())
        rows.append(row)
    return {k: float(np.mean([r[k] for r in rows])) for k in rows[0]}


def models() -> None:
    """The key equations as printed; the special case of the deeper box on random numbers; the linear rules of the
    model; the claims about linearsolve."""
    t = TEX.read_text(encoding="utf-8")
    assert EQ in t and EQ_LOG in t
    rng = np.random.default_rng(53)
    for _ in range(300):
        a, b, phi = rng.uniform(0.2, 0.5), rng.uniform(0.9, 0.999), rng.uniform(0.3, 0.9)
        # δ = 1, log utility, Cobb-Douglas: c = (1-αβ) y and constant labour satisfy both conditions
        B = 1 - a * b
        l = (1 - phi) * (1 - a) / ((1 - phi) * (1 - a) + phi * B)       # solves (1-φ)(1-α)/(B l) = φ/(1-l)
        assert np.isclose((1 - phi) * (1 - a) / (B * l), phi / (1 - l))
        k0, z0, z1 = rng.uniform(0.05, 0.5), np.exp(rng.normal(0, 0.05)), np.exp(rng.normal(0, 0.05))
        y0 = z0 * k0 ** a * l ** (1 - a)
        k1 = (1 - B) * y0                                                # k' = y - c
        assert np.isclose(k1, a * b * y0)
        y1 = z1 * k1 ** a * l ** (1 - a)
        # the Euler equation u_1 = β u_1' (1 + r' - δ) with δ = 1: 1/(B y) = β α y'/k' /(B y'), for any z'
        assert np.isclose(1 / (B * y0), b * (a * y1 / k1) / (B * y1))
        # the labour condition: u_1 w = u_2 with w = (1-α) y/l
        assert np.isclose((1 - phi) / (B * y0) * (1 - a) * y0 / l, phi / (1 - l))
        # ln y' = ln z' + α ln y + constant: the constant does not depend on the state
        const = np.log(y1) - np.log(z1) - a * np.log(y0)
        assert np.isclose(const, a * np.log(a * b) + (1 - a) * np.log(l))
    # linearsolve's rules: the δ = 1 case has constant labour and c/y = 1 - αβ
    p1 = calibrate(delta1=True)
    m1 = build(p1)
    f1 = pd.DataFrame(m1.f, index=VARS[2:], columns=VARS[:2])
    assert np.allclose(f1.loc["l"], 0, atol=1e-9) and np.allclose(f1.loc["c"], f1.loc["y"])
    assert np.isclose(p1["c"] / p1["y"], 1 - p1["alpha"] * p1["beta"])
    assert np.isclose(m1.p[1, 1], p1["alpha"]) and np.isclose(m1.p[1, 0], 1)        # k' = αβ y: ln k' = ln z + α ln k
    # the model of the chapter: a stable solution; the log rules are the level rules scaled by the steady state
    m = model()
    assert np.all(np.abs(m.p.diagonal()) < 1)
    p = calibrate()
    lev = build(p, logs=False)
    ss = pd.Series(dict(z=1.0, k=p["k"], c=p["c"], l=p["l"], y=p["y"], i=p["i"], yl=p["y"] / p["l"]))
    scale = np.outer(1 / ss[VARS[2:]].to_numpy(), ss[VARS[:2]].to_numpy())
    assert np.allclose(m.f, lev.f * scale, atol=1e-9) and np.allclose(m.p, lev.p * np.outer(1 / ss[VARS[:2]], ss[VARS[:2]]))
    # linearsolve's own log-linearization fails under pandas 3: it calls Series.ravel
    assert int(pd.__version__.split(".")[0]) == 3
    try:
        build(p, logs=False, log_linear=True)
        raise AssertionError("log_linear=True worked")
    except AttributeError as e:
        assert "ravel" in str(e), e
    # the library: the version, its licence, Klein's method by the generalized Schur form (scipy's ordqz)
    assert dist_version("linearsolve") == "3.6.3"
    src = inspect.getsource(ls.klein)
    assert "based on Klein (2000)" in src and "ordqz" in src
    lic = Path(ls.__file__).parents[1] / "linearsolve-3.6.3.dist-info" / "licenses" / "LICENSE"
    assert lic.read_text(encoding="utf-8").startswith("The MIT License (MIT)")
    req = (ROOT / "requirements.txt").read_text(encoding="utf-8")
    assert "linearsolve==3.6.3" in req and f"statsmodels=={dist_version('statsmodels')}" in req
    print("ok the key equations, the special case on 300 random draws, the linear rules, linearsolve and pandas 3")


# ---------------------------------------------------------------------------------------------------
# 4. The text, section by section
def guide(F, Y, Q):
    t = TEX.read_text(encoding="utf-8")
    assert f"\\guidequestion{{{GUIDE}}}" in t and GUIDE == PREV
    assert chapter("ch52_hyperinflation").rstrip().endswith(PREV)              # 第 52 章交来的问题
    assert "\\guideprereq{\\chref{ch:solow}\\enspace\\nameref{ch:solow}；\\chref{ch:ratex}\\enspace" \
           "\\nameref{ch:ratex}}" in t
    assert "\\chapterstub" not in t


def opening(F, Y, Q):
    has("epl_summer80", "neoclassical growth model", "summer of 1980")
    # the life dates are read by book() (OTHER_LIVES)
    said("1980 年夏天，基德兰德（Finn E. Kydland，1943 年生）与普雷斯科特（Edward C. Prescott，1940—2022）决定用新古典增长模型"
         "研究经济周期", F["epl_summer80"][0], None, None, None)
    has("epl_draft", "first draft", '"Time to Build"')
    assert F["epl_draft"][0] == F["epl_summer80"][0]
    has("epl_prior", "nominal and not real shocks", "I think Finn's prior as well")
    has("epl_lp", "Long and Plosser (1983)")
    R, K = F["adv_ref_kp"], F["fkl_ref_kp"]
    assert R[0] == K[0] and R[1] == K[1] == F["crf_kp1982"][1] and R[2] == K[3] == F["crf_kp1982"][0]
    said("论文 1982 年登在《计量经济学》（\\emph{Econometrica}）第 50 卷上", R[0], R[1])
    # the unemployment rate (ERP 2000, table B-40): Chapter 49 gives 1982 too
    u = unrate()
    said("这一年美国的失业率平均是 9.7\\%，1979 年还只有 5.8\\%", u[R[0]], 1979, u[1979])
    assert u[1979] < u[R[0]] == u.max()
    assert "失业率 1982 年升到 9.7\\%\\cite{erp2000}" in chapter("ch49_credibility")
    has("fkl_question", "If technology shocks were the only source of impulse")
    has("fkl_70", "well over one-half")
    said("他说，这个答案后来大体证实在 70\\% 左右", F["fkl_70"][0])
    assert paragraph("基德兰德在他的演讲里说").endswith(GUIDE)


def world(F, Y, Q):
    has("fkl_lucas", "laboratories", "prohibitively expensive")
    said("引了卢卡斯（Robert E. Lucas Jr.，1937—2023）1980 年的一段话", None, None, F["fkl_lucas"][0])
    has("epl_normal", "normal goods", "acyclical", "wealth effect")
    has("epl_partial", "partial equilibrium reasoning", "turned out to be wrong")
    has("epl_propagation", "propagation mechanism", "monetary surprise shocks")
    said("1970 年代的许多猜想", F["epl_propagation"][0])
    has("epl_taylor", "staggered nominal wage contracting")
    has("epl_menucost", "cost of changing nominal prices")
    has("epl_ignored", "largely ignored capital accumulation")
    said("1970 年代的宏观经济学大体忽略资本积累", F["epl_ignored"][0])
    has("epl_reason", "labor input", "total factor productivity")
    has("epl_classical", "inelastically", "behaviorally determined")
    has("epl_classical2", "they make no decisions")
    has("epl_trend", "fluctuations in output and employment about trend")
    has("epl_hp78", "Bob Hodrick", "then-radical step", "operational definition of trend")
    said("1978 年，他与 Hodrick 迈出了在当时很激进的一步", F["epl_hp78"][0])
    has("epl_nodf", "no degrees of freedom", "comparable")
    has("crf_hp1997", "Postwar U.S. Business Cycles")
    assert "Journal of Money, Credit and Banking" in version("cr_hp1997_53")
    said("这就是 HP 滤波，1997 年在《货币、信用与银行杂志》上正式发表", Y["crf_hp1997"])
    has("smd_min", "min sum((x[t] - T[t])**2 + lamb*((T[t+1] - T[t]) - (T[t] - T[t-1]))**2)")
    say("使 $\\sum_t (x_t-T_t)^2+\\lambda\\sum_t\\bigl[(T_{t+1}-T_t)-(T_t-T_{t-1})\\bigr]^2$ 最小")
    COVERED.append("$\\sum_t (x_t-T_t)^2+\\lambda\\sum_t\\bigl[(T_{t+1}-T_t)-(T_t-T_{t-1})\\bigr]^2$")
    has("smd_1600", "suggested for quarterly data")
    said("文档建议季度数据取 $\\lambda=1600$", F["smd_1600"][0])
    assert LAMBDA == F["smd_1600"][0]
    # the facts
    has("epl_twothirds", "two-thirds", "one-third", "virtually zero")
    has("epl_procyclical", "moves procyclically")
    said("按百分比算，投资的波动是消费的 10 倍", F["epl_10times"][0])
    has("reb_facts1", "about three times more volatile than output", "nondurables consumption is less volatile")
    has("reb_facts2", "similar volatility", "strongly procyclical")
    has("reb_persist", "substantial persistence")
    a, b = FULL
    said("图~\\ref{fig:rbc_cycles}用 1954—2019 年美国的季度数据重算这些事实", 1954, 2019)
    assert pd.Timestamp(a).year == 1954 and pd.Timestamp(b).year == 2019
    said("实际 GDP 周期成分的标准差是 1.47\\%", sd(a, b, "y"))
    said("私人国内总投资是 6.58\\%，约为产出的 4.5 倍", sd(a, b, "i"), sd(a, b, "i") / sd(a, b, "y"))
    said("工时用 Fernald 编、旧金山联邦储备银行发布的企业部门序列，是 1.81\\%，比产出还大一些", sd(a, b, "h"))
    assert sd(a, b, "y") < sd(a, b, "h") < 1.3 * sd(a, b, "y")
    said("非耐用品是 1.13\\%，服务是 0.69\\%，都比产出小，耐用品却有 4.30\\%", sd(a, b, "nd"), sd(a, b, "sv"),
         sd(a, b, "du"))
    assert sd(a, b, "nd") < sd(a, b, "y") and sd(a, b, "sv") < sd(a, b, "y") < sd(a, b, "du")
    said("连耐用品在内，全部个人消费是 1.18\\%", sd(a, b, "c"))
    said("消费、投资与工时同产出的相关系数分别是 0.88、0.91 与 0.86", corr(a, b, "c"), corr(a, b, "i"), corr(a, b, "h"))
    said("产出相邻两季的相关系数是 0.85", cycles(a, b)["y"].autocorr())
    said("样本到 2019 年为止，是为了不让 2020 年的疫情左右这些统计量", 2019, 2020)
    said("\\fig{rbc_cycles}{美国的周期成分，1954 年第一季度到 2019 年第四季度（对数序列去掉 HP 趋势以后的百分比偏离，$\\lambda=1600$）",
         1954, 2019, LAMBDA)


def model_section(F, Y, Q):
    said("瑞典皇家科学院在为 2004 年的奖发布的科学背景里写道", F["adv_title"][1])
    has("adv_title", "Advanced information")
    A = F["adv_2pct"]
    said("美国与许多西方经济大约一百年来平均每年增长 2\\% 左右，产出增加到 7 倍", A[0], A[2])
    assert A[1] == 100 and round((1 + A[0] / 100) ** A[1]) == A[2]                   # 1.02^100 ≈ 7.2
    has("adv_hypothesis", "short-term fluctuations")
    said("科学院把他们 1982 年的设定简化成一个特例", F["adv_ref_kp"][0])
    has("adv_time", "discrete")
    has("adv_good", "one type of output good", "ct + it = yt")
    formula("$k_{t+1}=(1-\\delta)k_t+i_t$")
    has("adv_capital", "kt+1 = (1 − δ)kt + it")
    has("adv_f", "homogeneous of degree one in k and l")
    has("adv_ar1", "AR(1)", "ρ ∈ (0, 1)")
    formula("$0<\\rho<1$")
    has("adv_consumers", "(identical) consumers", "infinitely lived")
    formula("$E\\sum_{t=0}^{\\infty}\\beta^{t}u(c_t,1-l_t)$")
    has("adv_pref", "time endowment is 1", "lt is the time spent working")
    said("时间总量为 1", F["adv_pref"][0])
    has("adv_ttb", "longer than one period")
    has("epl_hansen_ttb", "not central", "best abstracted from")
    said("Gary D. Hansen 1985 年说明", F["epl_hansen_ttb"][0])
    has("adv_frictions", "devoid of frictions", "Pareto optimal")
    has("adv_planner", "social planning problem")
    has("adv_euler", "u1 (ct , 1 − lt ) = βE[u1 (ct+1 , 1 − lt+1 )(1 + rt+1 − δ)]")
    has("adv_labor", "u1 (ct , 1 − lt )wt = u2 (ct , 1 − lt )")
    has("adv_prices", "marginal products equal real factor prices")
    formula("$1+r-\\delta$ 由资本的边际产品决定")
    # the deeper box
    has("adv_closed", "(1 − φ) log c + φ log(1 − l)", "δ = 1", "labor supply is constant over time",
        "consumption is a constant fraction of output")
    for f in ("$u=(1-\\phi)\\log c+\\phi\\log(1-l)$", "$f=z\\,k^{\\alpha}l^{1-\\alpha}$", "$\\delta=1$",
              "$k_{t+1}=(1-B)\\,y_t$", "$\\delta=1$ 时 $1+r-\\delta=\\alpha\\,y/k$",
              "$1/(B\\,y_t)=\\beta\\alpha/(B\\,k_{t+1})$", "$B=1-\\alpha\\beta$",
              "$(1-\\phi)(1-\\alpha)/\\bigl((1-\\alpha\\beta)\\,l\\bigr)=\\phi/(1-l)$"):
        formula(f)
    has("adv_notcomp", "full depreciation implies that a period in the model is very long")
    has("adv_notcomp2", "labor supply does not respond to shocks")
    has("adv_realistic", "realistic value")


def calibration(F, Y, Q):
    has("adv_infeasible", "could not really be used", "time-consuming")
    has("adv_infeasible2", "deemed infeasible")
    has("adv_calibration2", "average postwar interest rates", "average capital-output ratios")
    has("adv_simple", "calibration is a simple form of estimation")
    has("fkl_thermometer", "boiling water")
    I = inputs()
    has("adv_quarter", "one quarter")
    said("资本与季度产出之比约为 8", I["ky"])
    said("季度实际利率约为 0.015", I["r"])
    said("资本在收入中的份额约为 0.35", I["alpha"])
    said("工作时间约占总时间的 0.2", I["l"])
    said("自相关系数 $\\rho$ 取 0.95，冲击的标准差 $\\sigma$ 取 0.7\\%", I["rho"], 100 * I["sigma"])
    # ex:rbc-calibration
    p = calibrate()
    said("稳态里技术取 1，一切不变", 1)
    # r is the rental rate of the key equation (adv_prices); the real interest rate of adv_r is r - δ
    say("季度实际利率约为 0.015，即 $r-\\delta$", "资本的租金率 $r_t$ 与工资 $w_t$ 等于资本与劳动的边际产品",
        "扣除折旧以后的 $r-\\delta$ 才是实际利率", "\\item 资本的租金率 $r=\\partial f/\\partial k$。")
    has("adv_prices", "real factor prices", "rt = f2")
    said("\\item 稳态的欧拉方程是 $1=\\beta(1+r-\\delta)$，实际利率 $r-\\delta=0.015$，所以 $\\beta=1/1.015=0.985$。", 1, 1,
         I["r"], 1, 1 + I["r"], p["beta"])
    assert np.isclose(p["rk"] - p["delta"], I["r"])                             # r - δ is the real rate
    said("$\\partial f/\\partial k=\\alpha\\,y/k=0.35/8=0.04375$，所以 $\\delta=0.04375-0.015=0.02875$，每季约 2.9\\%，乘以 4 约为 "
         "11.5\\%", I["alpha"], I["ky"], p["rk"], p["rk"], I["r"], p["delta"], 100 * p["delta"], 4, 400 * p["delta"])
    assert np.isclose(p["rk"], I["alpha"] * p["y"] / p["k"]) and np.isclose(p["k"] / p["y"], I["ky"])
    has("adv_10pct", "10 percent per year")
    said("实际的物质资本每年折旧 10\\% 左右", F["adv_10pct"][0])
    said("$i/y=\\delta\\,k/y=0.02875\\times8=0.23$，消费占产出的 0.77", p["delta"], I["ky"], p["i"] / p["y"],
         p["c"] / p["y"])
    formula("$\\dfrac{1-\\phi}{c}\\,(1-\\alpha)\\dfrac{y}{l}=\\dfrac{\\phi}{1-l}$")
    odds = (1 - I["alpha"]) / (p["c"] / p["y"]) * (1 - I["l"]) / I["l"]
    assert np.isclose(odds, p["phi"] / (1 - p["phi"]))
    said("$\\dfrac{\\phi}{1-\\phi}=\\dfrac{0.65}{0.77}\\times\\dfrac{0.8}{0.2}=3.38$，$\\phi=0.77$", 1, 1 - I["alpha"],
         p["c"] / p["y"], 1 - I["l"], I["l"], odds, p["phi"])
    # the compare box
    has("adv_practical", "without solving the full model")
    has("adv_since", "frequently compared with data")
    has("adv_gmm", "generalized method of moments")
    has("adv_sw", "Smets and Wouters (2003)", "(Bayesian)", "Euro area")
    said("Smets 与 Wouters 2003 年用贝叶斯方法估计了欧元区的模型", F["adv_sw"][0])


def solve(F, Y, Q):
    has("adv_numeric", "numerical analysis", "computer-aided model solution")
    has("adv_state", "(zt , kt )")
    has("adv_state2", "hc (zt , kt )")
    v = dist_version("linearsolve").split(".")
    said("本书用开源的 Python 库 linearsolve（3.6.3 版）", float(f"{v[0]}.{v[1]}"), float(v[2]))
    has("crf_klein2000", "generalized Schur form")
    said("再按 Klein（2000）的方法用广义舒尔分解求解", Y["crf_klein2000"])
    I = inputs()
    said("技术的对数按 $\\rho=0.95$ 自回归", I["rho"])
    ir = irf()
    t0 = 1
    said("图~\\ref{fig:rbc_irf}是技术水平意外高出 1\\% 以后各变量的路径", 100 * SHOCK)
    assert np.isclose(ir["z"][t0], 100 * SHOCK)
    said("当季工时增加 0.88\\%，产出增加 1.57\\%，比技术本身多", ir["l"][t0], ir["y"][t0])
    assert ir["y"][t0] > ir["z"][t0]
    said("投资增加 5.26\\%，消费只增加 0.47\\%", ir["i"][t0], ir["c"][t0])
    p = calibrate()
    saved = ir["i"][t0] * p["i"] / p["y"]                                       # dy = (i/y) di + (c/y) dc
    assert np.isclose(saved + ir["c"][t0] * p["c"] / p["y"], ir["y"][t0]) and saved > ir["y"][t0] / 2
    kq = int(ir["k"].idxmax())
    said("资本慢慢积累，17 个季度以后才到最高，比稳态多 1.01\\%", kq - t0, ir["k"].max())
    cq = int(ir["c"].idxmax())
    said("12 个季度以后才到最高，因为资本多了", cq - t0)
    assert all(np.diff(ir["y"][t0:cq + 1]) < 0) and all(np.diff(ir["l"][t0:cq + 1]) < 0)   # 产出与工时回落
    assert all(np.diff(ir["c"][t0:cq + 1]) > 0) and all(np.diff(ir["z"][t0:]) < 0)         # 消费还在上升
    said("\\fig{rbc_irf}{技术水平意外高出 1\\% 以后的路径", 100 * SHOCK)
    # Cooley and Prescott's statistics and the book's simulation
    S = F["adv_sim100"]
    has("adv_sim100", "averages across simulations")
    said("Cooley 与 Prescott（1995）把模型模拟 100 次，每次 150 个季度", F["adv_table1"][0], S[0], S[1])
    assert (N_SIM, T_SIM) == (S[0], S[1])
    has("adv_sample", "first quarter of 1954", "second quarter of 1991")
    said("他们的数据是美国 1954 年第一季度到 1991 年第二季度", *F["adv_sample"])
    assert pd.Timestamp(CP[0]) == pd.Timestamp(f"{F['adv_sample'][0]:.0f}-01-01")
    assert pd.Timestamp(CP[1]) == pd.Timestamp(f"{F['adv_sample'][1]:.0f}-04-01")
    has("adv_hpfilter", "Hodrick and Prescott (1980)")
    said("每次抽 150 个季度的冲击，先空转 300 个季度，用同样的滤波算标准差与相关系数，重复 100 次取平均", T_SIM, DROP, N_SIM)
    said("表~\\ref{tab:rbc-moments}把本书的模拟与 1954—2019 年的美国数据放在一起", 1954, 2019)
    # the table
    M = simulated()
    a, b = FULL
    D = {"y": sd(a, b, "y"), "c": sd(a, b, "c"), "i": sd(a, b, "i"), "l": sd(a, b, "h"), "yl": sd(a, b, "yl")}
    C = {"c": corr(a, b, "c"), "i": corr(a, b, "i"), "l": corr(a, b, "h"), "yl": corr(a, b, "yl")}
    SD, CR = F["adv_t1_sd"], F["adv_t1_corr"]
    has("adv_t1_head", "Output Consumption Investment Hours Labor productivity")
    has("adv_t1_sd", "Percent standard deviations")
    has("adv_t1_corr", "Correlation with output")
    said(" & 本书的模型 & 美国 1954—2019 & Cooley–Prescott 的模型 & 他们的数据 \\\\", 1954, 2019)
    said("产出 & 1.41 & 1.47 & 1.35 & 1.72 \\\\", M["sd_y"], D["y"], SD[0], SD[1])
    said("消费 & 0.51 & 1.18 & 0.33 & 0.86 \\\\", M["sd_c"], D["c"], SD[2], SD[3])
    said("投资 & 4.69 & 6.58 & 5.95 & 8.24 \\\\", M["sd_i"], D["i"], SD[4], SD[5])
    said("工时 & 0.79 & 1.81 & 0.77 & 1.59 \\\\", M["sd_l"], D["l"], SD[6], SD[7])
    said("生产率 & 0.67 & 0.97 & 0.61 & 0.55 \\\\", M["sd_yl"], D["yl"], SD[8], SD[9])
    said("消费 & 0.89 & 0.88 & 0.84 & 0.83 \\\\", M["cr_c"], C["c"], CR[2], CR[3])
    said("投资 & 0.99 & 0.91 & 0.99 & 0.91 \\\\", M["cr_i"], C["i"], CR[4], CR[5])
    said("工时 & 0.97 & 0.86 & 0.86 & 0.99 \\\\", M["cr_l"], C["l"], CR[6], CR[7])
    said("生产率 & 0.96 & 0.38 & 0.98 & 0.03 \\\\", M["cr_yl"], C["yl"], CR[8], CR[9])
    assert CR[0] == CR[1] == 1
    t = tex_text()
    table = t[t.index("\\begin{tabularx}"):t.index("\\end{tabularx}")]
    assert table.count("\\\\") == 12                                       # the head, 2 subheads, 9 rows
    said("本书的模型：100 次模拟的平均，每次 150 个季度", N_SIM, T_SIM)
    has("adv_t1_ref", "summarized in Table 1")
    has("adv_t1_note", "output is GNP", "nondurables and services", "U.S. Household Survey",
        "average total compensation per hour")
    said("Cooley 与 Prescott：据科学院转录的表 1", F["adv_t1_ref"][0])
    # the comparison
    has("adv_ordering", "consumption varies much less and investment much more than output")
    assert M["sd_c"] < M["sd_y"] < M["sd_i"] and D["c"] < D["y"] < D["i"]
    said("本书的模型产出标准差是 1.41\\%，数据是 1.47\\%", M["sd_y"], D["y"])
    said("可 1954—2019 年包括了 1984 年以后比较平静的年份", 1954, 2019, pd.Timestamp(LATE[0]).year)
    assert sd(*LATE, "y") < sd(*EARLY, "y") / 1.5                                 # 1984 年以后比较平静
    share = M["sd_y"] / sd(*CP, "y")
    said("只看 1954—1991 年，数据是 1.74\\%，模型只有它的 81\\%", 1954, 1991, sd(*CP, "y"), 100 * share)
    said("这与 Cooley 与 Prescott 的 1.35 比 1.72 相近", SD[0], SD[1])
    assert abs(SD[0] / SD[1] - share) < 0.05
    # back to Kydland's question (fkl_question): the share left by standard deviation and by variance
    has("fkl_question", "what portion of business-cycle fluctuations would still have remained")
    said("81\\% 是按标准差算的；按方差算是它的平方，约 65\\%，两者夹着他说的 70\\% 左右", 100 * share,
         100 * share ** 2, F["fkl_70"][0])
    assert 100 * share ** 2 < F["fkl_70"][0] < 100 * share
    has("adv_hourshalf", "less than half")
    said("本书的模型是 0.79，数据是 1.81。Cooley 与 Prescott 是 0.77 对 1.59", M["sd_l"], D["l"], SD[6], SD[7])
    assert M["sd_l"] < D["l"] / 2 and SD[6] < SD[7] / 2
    has("adv_extensive", "intensive margin", "extensive mar")
    has("adv_oneshock", "only one shock")
    said("模型里它同产出的相关系数是 0.96，本书的数据是 0.38", M["cr_yl"], C["yl"])
    has("adv_compensation", "around zero in the data", "close to one")
    said("是 0.98 对 0.03", CR[8], CR[9])
    # the hours row: the scientific background's model below its data, the book's model above its data
    say("工时的相关系数却反了过来：科学院转录的表里模型低于数据，本书的模型高于数据")
    assert CR[6] < CR[7] and M["cr_l"] > C["l"]
    AC = F["adv_autocorr"]
    said("本书的模型是 0.70，数据是 0.85，与科学院转述的结果相同", M["ac_y"], cycles(a, b)["y"].autocorr())
    assert round(M["ac_y"], 2) == AC[0] and round(cycles(a, b)["y"].autocorr(), 2) == AC[1]
    has("reb_weakpersist", "weak internal persistence")
    has("reb_dynamics", "resemble the dynamics of the technology shock")


def residual(F, Y, Q):
    has("adv_solowres", "constant returns to scale, perfect competition, and market clearing")
    has("adv_samesd", "same magnitude as for the Solow residuals")
    said("基德兰德与普雷斯科特（1982）假定技术冲击的标准差与索洛余量的大小相当", F["adv_samesd"][0])
    has("reb_tfp86", "exogenous technology shocks")
    said("普雷斯科特 1986 年算出全要素生产率", F["reb_tfp86"][0])
    has("reb_75", "more than half the fluctuations in the postwar period")
    said("最好的点估计接近 75\\%", F["reb_75"][1])
    assert F["reb_75"][0] == F["reb_tfp86"][0]
    has("reb_forecast", "military spending", "monetary policy indicators")
    said("军费开支（Hall 1988）或货币政策的指标（Evans 1992）", *F["reb_forecast"])
    has("reb_endog", "endogenous components")
    has("reb_wedges", "Variable capital utilization", "labor effort", "markup rates")
    has("reb_smaller", "much smaller")
    has("reb_regress", "technological regress")
    R = F["reb_12pct"]
    said("1947—2005 年，美国的产出在 12\\% 的季度里绝对下降", R[1], R[2], R[0])
    # Fernald's series
    has("sff_util", "labor effort and capital's workweek")
    has("sff_bfk", "Basu, Fernald, and Kimball (2006)")
    has("sff_notimpl", "perfect competition", "reallocation effects")
    has("sff_improve", "high-frequency indicator of technological change")
    vint = data_meta(TFP)["vintage"]
    g = re.fullmatch(r"Produced on (\w+) (\d\d), (\d{4}) .*", vint)
    said("2026 年 11 月 6 日的版本", int(g.group(3)), MONTHS.index(g.group(1)) + 1, int(g.group(2)))
    d = tfp()
    said("1954—2019 年，企业部门全要素生产率的季度增长同产出增长的相关系数是 0.84；扣除利用率以后只有 0.11，同工时增长的相关系数是 $-0.37$",
         int(d.index[0][:4]), int(d.index[-1][:4]), d["dtfp"].corr(d["dY"]), d["dtfp_util"].corr(d["dY"]),
         d["dtfp_util"].corr(d["dhours"]))
    assert d["dtfp_util"].corr(d["dhours"]) < 0
    dy, dt, du, dta = (tfp_change(c) for c in ("dY", "dtfp", "dutil", "dtfp_util"))
    # the rates of 2008:Q1-2009:Q2 sum to the change from the end of 2007:Q4 to 2009:Q2
    idx = list(d.index)
    assert idx[idx.index("2008:Q1") - 1] == "2007:Q4"
    said("2007 年第四季度到 2009 年第二季度，企业部门的产出下降 6.1\\%，未经调整的全要素生产率下降 2.5\\%", 2007, 2009, dy, dt)
    assert dy < 0 and dt < 0 < dta and du < 0
    said("调整后的全要素生产率却上升 3.2\\%，差别来自利用率下降了 5.6\\%", dta, du)
    # the second compare box: the directions only, the numbers stay in the paragraph
    assert d["dtfp"].corr(d["dY"]) > 0.8 and abs(d["dtfp_util"].corr(d["dY"])) < 0.2
    say("\\cmprow{同产出的关系}{季度增长与产出紧密相关（本书的计算）}{几乎不相关，同工时负相关（本书的计算）}")
    word = {True: "上升", False: "下降"}
    said(f"\\cmprow{{2008—2009 年的衰退里}}{{{word[dt > 0]}}}{{{word[dta > 0]}}}", 2008, 2009)
    has("sff_bfk", "Basu, Fernald, and Kimball")
    has("adv_solowres", "residual component")
    assert np.isclose(dta, dt - du)
    said("全要素生产率与产出的季度增长，1954 年第一季度到 2019 年第四季度（年率，\\%）", 1954, 2019)
    assert "400 times the change in the natural log" in data_meta(TFP)["series"]
    # the defence
    has("reb_notunimportant", "does not imply that technology shocks are unimportant")
    has("reb_amplify", "significantly amplify")
    has("reb_amplify2", "much smaller technology shocks")
    has("adv_basufernald", "remain significant", "more open question")


def japan(F, Y, Q):
    H, H1, H2 = F["hay_title"], F["hay_8391"], F["hay_9100"]
    has("hay_title", "Y/N A K/Y h E/N")
    said("\\begin{case}{日本 · 1991—2000 · 失去的十年是技术问题吗}", H2[0], H2[1])
    said("给出日本 20—69 岁人口人均产出的增长核算", H[0], H[1])
    said("1983—1991 年人均产出每年增长 3.6\\%，归于全要素生产率的一项是 3.7\\%。1991—2000 年人均产出只增长 0.5\\%，全要素生产率一项只有 0.3\\%，"
         "资本产出比一项是 1.4\\%，每个就业者的工时一项是 $-0.9\\%$", H1[0], H1[1], H1[2], H1[3], H2[0], H2[1], H2[2],
         H2[3], H2[4], H2[5])
    assert H2[5] < 0
    has("hay_ky", "Capital/Output ratio went up")
    has("hay_inv", "Robust investment")
    has("hay_hours", "hours worked declined sharply")
    has("hpa_abs1", "not a breakdown of the financial system", "find financing for investments")
    has("hpa_abs2", "low productivity growth rate")
    has("hpa_abs3", "treating TFP as exogenous", "lost decade")
    said("他与普雷斯科特 2002 年的论文在摘要里说", F["hpa_cite"][0])
    has("kaw_imes", "Institute for Monetary and Economic Studies, Bank of Japan")
    assert "February 2005" in version("kawamoto2005_53")
    said("日本银行金融研究所的 Kawamoto 2005 年换了一种量法", Y["kaw_imes"])
    has("kaw_method", "increasing returns, imperfect competition, cyclical utilization of capital and labor",
        "reallocation effects")
    said("估计 1973—1998 年真正的总技术变化", *F["kaw_method"])
    T5 = F["kaw_t5"]
    has("kaw_t5", "entire private-sector economy")
    said("私人部门的技术每年增长 1980—1990 年 2.3\\%，1990—1998 年 2.1\\%", T5[7], T5[8], T5[6], T5[0], T5[1], T5[2])
    cols, hp = F["kaw_t1_cols"], F["kaw_t1_hp"]
    has("kaw_t1_cols", "Aggregate Solow Residuals")
    assert hp[0] == F["hpa_cite"][0]
    said("同一篇文章转录的数字是从 1980—1990 年的 1.9\\% 降到 1990—2000 年的 0.3\\%", cols[4],
         cols[5], hp[3], cols[6], cols[7], hp[4])
    J, K = F["kaw_jip"], F["kaw_54"]
    has("kaw_54", "non-farm, non-mining private economy", "primary interest")
    has("kaw_t5", "that is our primary interest")
    has("kaw_nonqa", "Non-quality-adjusted data on labor input")
    said("他用的是 JIP 数据库 84 个产业里属于非农、非矿私人经济的 54 个", *K)
    has("kaw_jip", "average annual growth rate of TFP", "Japan Industry Productivity (JIP) database")
    # the 1980s of the text are the column 1980-90 of Table 1, the same figure
    assert J[4] == cols[4] and J[3] == 1.6 and (J[0], J[1]) == (T5[0], T5[1])
    said("1990—1998 年平均每年只增长 0.5\\%，1980 年代是 1.6\\%", J[0], J[1], J[2], J[4], J[3])
    said("同样的数据、同样的年份，朴素的量法放慢了 1.1 个百分点，提纯以后只放慢 0.2 个百分点", J[3] - J[2], T5[6] - T5[2])
    assert (T5[7], T5[8]) == (J[4], cols[5]) and J[3] - J[2] > 5 * (T5[6] - T5[2])
    has("kaw_both", "lowering measured productivity growth")
    has("kaw_doubt", "cast doubt", "prolonged slump")
    has("kaw_room", "substantial room for factors other than negative technology shocks")


def test(F, Y, Q):
    has("reb_gali", "structural VAR", "only source of long-run changes in labor productivity")
    said("Galí 1999 年用结构向量自回归检验这一点", F["reb_gali"][0])
    has("reb_galihours", "hours worked fall", "clearly contradicts")
    has("reb_cev", "level, as opposed to the first-difference")
    has("reb_ckm", "misspecification")
    has("reb_bfk", "Francis and Ramey (2001)", "robust")
    has("adv_var", "sensitive to specification details", "generality")
    a, b = CP
    said("1954—1991 年是 0.57，1984—2019 年是 $-0.03$，几乎不相关", 1954, 1991, corr(a, b, "yl"), 1984, 2019, corr(*LATE, "yl"))
    assert corr(*LATE, "yl") < 0
    said("只有技术冲击的模型里，这个相关系数接近 1", 1)
    assert simulated()["cr_yl"] > 0.9
    has("fkl_zarazaga", "Carlos Zarazaga", "great depression in the 1980s")
    has("fkl_argfig4", "real GDP per person of working age")
    A = F["fkl_arg20"]
    said("那里 1980 年代每个劳动年龄人口的实际 GDP 下降了 20\\% 以上", A[0], A[1])
    has("fkl_argsolow", "Robert Solow (1957)")
    said("用 1980 年以前的数据估计技术过程", F["fkl_argsolow"][0])
    M = F["fkl_argmodel"]
    said("模型很好地解释了 1980 年代的萧条与 1999 年以后的下滑，可它说 1990 年代的增长本该高得多", *M)
    has("fkl_argcap", "capital input", "even greater discrepancy")
    said("资本的差距更大，1999 年将近 20\\%", *F["fkl_argcap"])
    has("fkl_argmeasure", "poor quality")
    said("二是 1990 年以前的坏政策留下的“时间不一致病”", F["fkl_argti"][0])
    has("fkl_argcred", "lacked the necessary credibility")
    has("fkl_argconj", "investigated more rigorously")
    has("fkl_headwinds", "defaults and confiscations", "upswing")
    said("阿根廷 1980 年代的债务与通胀在", 1980)
    # the pitfall
    has("epl_methodology", "both nominal and real shocks")
    has("adv_coined", "coined the term")
    said("这个名字是 Long 与 Plosser（1983）起的", F["adv_coined"][0])
    has("reb_nomoney", "abstracts from monetary policy")
    said("他们 1982 年的模型抽象掉了货币政策", F["reb_nomoney"][0])
    has("epl_money1980", "monetary factors did not alter")
    said("考察的 1954—1980 年", *F["epl_money1980"])


def debate(F, Y, Q):
    E = F["epl_major"]
    said("他说，他 1986 年的研究发现，只要劳动供给弹性接近 3，1954—1981 年美国的波动主要来自全要素生产率的冲击", *E)
    has("epl_robust", "highly robust")
    has("epl_rw", "monopoly rents")
    has("epl_money", "money and a transaction technology")
    has("epl_ckm", "persistent but too small")
    has("reb_controversial", "controversial")
    has("reb_oil", "not a major cause")
    has("reb_oil2", "too small as a fraction of value added")
    has("reb_fiscal", "not enough cyclical variation")
    I = F["reb_ist"]
    said("Fisher 2003 年发现，它解释了工时波动的 50\\% 与产出波动的 40\\%，技术冲击对两者的解释都不到 10\\%", *I)
    has("reb_monetary", "continue to be important", "monetary forces")
    has("reb_elastic", "high elasticities of labor supply")
    said("总量的劳动供给弹性都必须是 3", F["epl_3"][0])
    assert F["epl_3"][0] == E[1]
    has("epl_margin", "fraction of people working")
    has("epl_rogerson", "standard workweek", "the fraction employed is one")
    said("总量弹性在就业比例达到 1 以前是无穷大", 1)
    H = F["epl_hansen10"]
    has("epl_hansen10", "labor indivisibility")
    said("Hansen 1985 年把这个假定放进周期模型，只有技术冲击时生成的波动反比观察到的大 10\\%", *H)
    has("reb_micro", "elasticity of labor supply is low")
    has("reb_lottery", "lottery", "convex")
    has("reb_rudimentary", "no unemployment")
    y82 = F["adv_ref_kp"][0]
    said("照这样的模型，1982 年美国 9.7\\% 的失业率只能读作人们自愿少工作", y82, unrate()[int(y82)])
    # Prescott's reply
    has("epl_lottery", "does not change the results", "lottery equilibria are equivalent to Arrow- Debreu equilibria")
    E = F["epl_heckman"]
    has("epl_heckman", "married females", "highly elastic")
    said("Heckman 与 MaCurdy 1980 年发现，已婚女性的劳动供给弹性很高，有的估计高达 10", *E)
    has("epl_lowcoef", "does not imply low elasticity of aggregate labor supply", "evaluation of tax policies")
    G7, G7r, G7p = F["epl_g7"], F["epl_g7rates"], F["epl_g7pred"]
    has("epl_g7", "G-7 countries")
    assert G7[1] == 7
    has("epl_g7rates", "Canada, Japan, and the United States have rates near", "France, Germany, and Italy near")
    said("加拿大、日本与美国接近 0.40，法国、德国与意大利接近 0.60", *G7r)
    has("epl_g7pred", "one-third less than North Americans and Japanese is confirmed")
    assert G7p[0] == F["epl_3"][0]
    said("按总量弹性 3 预测，西欧人的工作应当比北美人与日本人少三分之一", *G7p)
    t = tex_text()
    part = t[t.index("\\section{争论}"):t.index("\\begin{deeper}[史料说明]")]
    assert part.count("\\subsubsection{") == 2


def deeper(F, Y, Q):
    R, K = F["adv_ref_kp"], F["fkl_ref_kp"]
    said("基德兰德与普雷斯科特 1982 年的原文本书没有取得", R[0])
    assert "the first page only" in column("note")["crf_kp1982"]
    said("科学院的参考文献作第 1371 页，基德兰德演讲的参考文献作第 1370 页", R[3], K[4])
    said("本章对这篇论文的叙述据两人 2004 年的诺贝尔奖演讲", F["epl_title"][1])
    assert F["epl_title"][1] == F["fkl_title"][1] == F["adv_title"][1]
    said("Long 与 Plosser（1983）与普雷斯科特（1986）的原文也没有取得", F["epl_lp"][0], F["reb_tfp86"][0])
    said("Hayashi 与 Prescott（2002）的正文同样没有取得", F["hpa_cite"][0])
    said("普雷斯科特 1986 年的 75\\% 只按 Rebelo 的转引", *F["reb_75"])
    said("Rebelo 的引文据他放在西北大学网页上的 2005 年 3 月稿", F["reb_march"][0], month("reb_march", "March"))
    assert "kellogg.northwestern.edu" in meta()["sources"]["rebelo2005_53"]["url"]
    said("linearsolve 的对数线性化在本书用的 pandas 3 下出错", int(pd.__version__.split(".")[0]))
    assert "refused" in meta()["notes"] and "RIETI" in meta()["notes"]


def legacy(F, Y, Q):
    has("reb_three", "three, revolutionary ideas")
    said("基德兰德与普雷斯科特 1982 年的论文带来了三个革命性的想法", F["reb_three"][0])
    has("reb_idea1", "dynamic general equilibrium models", "rational expectations")
    has("reb_idea2", "unify business cycle and growth theory")
    has("reb_idea3", "calibrate models")
    has("adv_toolkit", "indispensable element")
    has("adv_nk", "costs of changing prices", "monopolistic competition")
    has("adv_nk2", "forward-looking", "rational expectations")
    has("adv_nk3", "Phillips-curve", "large effects on output")
    has("epl_ignored_hp", "largely ignored")
    has("reb_equity", "Mehra and Prescott (1985)", "average return to stocks")
    said("即 Mehra 与 Prescott 1985 年提出的“股权溢价之谜”", F["reb_equity"][0])
    has("reb_bgg", "Bernanke, Gertler, and Gilchrist (1999)", "credit frictions")


def takeaways(F, Y, Q):
    M = simulated()
    said("本书的模型生成的产出波动约为 1954—1991 年数据的 81\\%", 1954, 1991, 100 * M["sd_y"] / sd(*CP, "y"))
    said("2008—2009 年的衰退里还在上升", 2008, 2009)
    said("日本 1990 年代的生产率放慢", 1990)


def selfcheck(F, Y, Q):
    I = inputs()
    said("资本与季度产出之比是 10", SELF_KY)
    p = calibrate()
    said("$\\alpha=0.35$、$\\beta=0.985$", I["alpha"], p["beta"])
    q = calibrate(ky=SELF_KY)
    said("\\item $\\partial f/\\partial k=0.35/10=0.035$，$\\delta=0.035-0.015=0.02$；$i/y=0.02\\times10=0.20$。", I["alpha"],
         SELF_KY, q["rk"], q["rk"], I["r"], q["delta"], q["delta"], SELF_KY, q["i"] / q["y"])
    said("为什么模型里生产率同产出的相关系数接近 1", 1)
    assert simulated()["cr_yl"] > 0.9
    p1 = calibrate(delta1=True)
    said("\\item $1-\\alpha\\beta=1-0.35\\times0.985=0.655$。", 1, 1, I["alpha"], p1["beta"], p1["c"] / p1["y"])
    said("2008—2009 年的全要素生产率是上升的", 2008, 2009)


def ending(F, Y, Q):
    said("回到 1980 年的夏天", F["epl_summer80"][0])
    has("adv_nktools", "borrowed their analytical tools")
    assert tex_text().rstrip().endswith("价格就不能随时调整。" + NEXT)
    assert f"\\guidequestion{{{NEXT}}}" in (ROOT / "zh" / "ch54_newkeynesian.tex").read_text(encoding="utf-8")


def figures_data() -> None:
    """What the figures and their captions assert of their data."""
    c = cycles(*FULL)
    assert len(c) == 264 and not c.isna().any().any()
    ir = irf()
    assert ir["z"].iloc[1] > ir["z"].iloc[-1] > 0
    d = tfp()
    assert len(d) == 264 and not d.isna().any().any()
    print(f"ok the data of the figures: {len(c)} quarters of cycles, {len(ir)} quarters of responses, "
          f"{len(d)} quarters of TFP")


# ---------------------------------------------------------------------------------------------------
# 5. The book
# the life dates other chapters give (checked there against their records): words, chapter
OTHER_LIVES = [("Finn E. Kydland，1943 年生", "ch49_credibility"),
               ("Edward C. Prescott，1940—2022", "ch49_credibility"),
               ("Paul A. Volcker，1927—2019", "ch49_credibility"),
               ("Robert E. Lucas Jr.，1937—2023", "ch48_ratex"),
               ("Robert M. Solow，1924—2023", "ch40_solow"),
               ("Robert E. Hall，1943 年生", "ch39_consumption")]
# what other chapters tell: (words of this chapter, chapter where it is told, words there)
EVENTS = [("基德兰德（Finn E. Kydland，1943 年生）与普雷斯科特（Edward C. Prescott，1940—2022）",
           "ch49_credibility", "基德兰德（Finn E. Kydland，1943 年生）与普雷斯科特（Edward C. Prescott，1940—2022）发表了一篇论文"
           "\\cite{kp1977"),
          ("两人在\\chref{ch:credibility}出现过，那里讲的是他们关于政策时间不一致的论文", "ch49_credibility",
           "推导基德兰德与普雷斯科特（1977）、巴罗与戈登（1983）的时间不一致模型"),
          ("\\chref{ch:credibility}讲过，这正是沃尔克（Paul A. Volcker，1927—2019）的联邦储备收紧货币、压下通胀的时候",
           "ch49_credibility", "用沃尔克反通胀（1979—1982）估算牺牲率"),
          ("\\chref{ch:hyperinflation}讲货币走到极端怎样拖垮一个经济", "ch52_hyperinflation", "\\label{ch:hyperinflation}"),
          ("\\chref{ch:ratex}讲到，理性预期与卢卡斯批判以后，宏观经济学分出两个方向。一个保留名义刚性，后来成了新凯恩斯主义；"
           "另一个保留市场出清，把衰退看作对技术冲击的最优反应", "ch48_ratex",
           "两个方向从这里分开。一个保留市场出清，把衰退看作对技术冲击的最优反应"),
          ("Fischer 的合同在\\chref{ch:ratex}", "ch48_ratex", "Fischer 1977 年设每份劳动合同签两期"),
          ("\\chref{ch:solow}的索洛模型把储蓄率当作给定", "ch40_solow", "模型把储蓄率当作给定"),
          ("第一条就是\\chref{ch:consumption}里霍尔（Robert E. Hall，1943 年生）的欧拉方程，式~\\eqref{eq:consumption-euler}",
           "ch39_consumption", "E_t\\,u'(c_{t+1})=\\frac{1+\\delta}{1+r}\\,u'(c_t).\\label{eq:consumption-euler}"),
          ("那里的利率是给定的常数，$\\delta$ 是时间偏好率", "ch39_consumption", "利率高于时间偏好率"),
          ("\\chref{ch:solow}的增长核算，式~\\eqref{eq:solow-accounting}，把产出增长里投入增长解释不了的部分叫作索洛余量",
           "ch40_solow", "后来叫索洛余量"),
          ("这与\\chref{ch:oil}的争论相接", "ch47_oil", "实际经济周期理论把衰退看作对技术冲击的反应，在\\chref{ch:rbc}"),
          ("时间不一致在\\chref{ch:credibility}", "ch49_credibility", "时间不一致"),
          ("阿根廷 1980 年代的债务与通胀在\\chref{ch:latamdebt}与\\chref{ch:hyperinflation}", "ch51_latamdebt", "阿根廷"),
          ("阿根廷 1980 年代的债务与通胀在\\chref{ch:latamdebt}与\\chref{ch:hyperinflation}", "ch52_hyperinflation",
           "阿根廷"),
          (NEXT, "ch54_newkeynesian", f"\\guidequestion{{{NEXT}}}")]
# the chapters this one names, and where their labels are
LATER = {"ch:solow": "ch40_solow", "ch:ratex": "ch48_ratex", "ch:credibility": "ch49_credibility",
         "ch:hyperinflation": "ch52_hyperinflation", "ch:newkeynesian": "ch54_newkeynesian",
         "ch:consumption": "ch39_consumption", "ch:oil": "ch47_oil", "ch:japanbubble": "ch58_japanbubble",
         "ch:latamdebt": "ch51_latamdebt", "ch:labor": "ch57_labor", "ch:consensus": "ch55_consensus",
         "ch:assetprices": "ch82_assetprices", "ch:frictions": "ch65_frictions", "ch:endogenous": "ch56_endogenous"}
# the chapters that point here
POINTERS = ("ch11_medieval", "ch39_consumption", "ch40_solow", "ch47_oil", "ch48_ratex", "ch54_newkeynesian")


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
        assert re.search(r"\\(?:chref|ref|nameref)\{ch:rbc\}", chapter(ch)), ch
    # the equations of other chapters this one names
    assert "\\label{eq:solow-accounting}" in chapter("ch40_solow")
    print(f"ok {len(OTHER_LIVES)} persons, {len(EVENTS)} statements of other chapters, {len(LATER)} other chapters named")


# the bibliography item of each document of the snapshots
ITEM_OF = {"epl2004_53": "prescott2004", "fkl2004_53": "kydland2004", "adv2004_53": "nobel2004adv",
           "rebelo2005_53": "rebelo2005", "hayashi2003_53": "hayashi2003", "kawamoto2005_53": "kawamoto2005",
           "hpabs_53": "hayashi2002", "frbsftfp_53": "fernald2014", "frbsfpol_53": "fernald2014",
           "fernaldtfp_53": "fernald2014", "beafaq_53": "bea53", "beaq_53": "bea53", "bearg_53": "bea53",
           "smhp_53": "statsmodels",
           "cr_kp1982_53": "kp1982", "cr_hp1997_53": "hp1997", "cr_klein2000_53": "klein2000",
           "cr_rebelo2005_53": "rebelo2005", "cr_hp2002_53": "hayashi2002"}
OWN = {"prescott2004", "kydland2004", "nobel2004adv", "rebelo2005", "hayashi2003", "hayashi2002", "kawamoto2005",
       "fernald2014", "bea53", "statsmodels", "linearsolve", "kp1982", "hp1997", "klein2000"}
# the works of other chapters' blocks this chapter cites: the people's records
OTHERS = {"gnd49", "loc49", "erp2000"}


def item_of(key: str) -> str:
    return ITEM_OF[key]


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
    """The bibliography block of Chapter 53, its items and all items of the bibliography."""
    bib = (ROOT / "references_zh.tex").read_text(encoding="utf-8")
    start = bib.index("% ---- 第 53 章")
    following = re.search(r"^% ---- 第 \d+ 章", bib[start + 1:], re.MULTILINE)
    end = start + 1 + following.start() if following else bib.index("\\end{thebibliography}")
    text = bib[start:end]
    assert bib.index("% ---- 第 52 章") < start
    items = {m_.group(1): m_.group(2) for m_ in re.finditer(r"\\bibitem\{([^}]+)\}(.*)", text)}
    allitems = {m_.group(1): m_.group(2) for m_ in re.finditer(r"\\bibitem\{([^}]+)\}(.*)", bib)}
    return text, items, allitems


def documents() -> dict[str, dict]:
    """Every document of the four snapshots of data/fetch/rbc53.py."""
    out = dict(meta()["sources"])
    for name in (QUARTERLY, TFP):
        for key, src in data_meta(name)["documents"].items():
            assert key not in out or out[key]["sha256"] == src["sha256"], key
            out[key] = src
    return out


def unescape(s: str) -> str:
    return re.sub(r"\\([$%&_#~])", r"\1", re.sub(r"\\url\{([^}]*)\}", r"\1", s)).replace("--", "-")


def witnesses(F, Q):
    """The licences and the bibliography block of the chapter."""
    lic = meta()["license"]
    for rid in ("nbc_quote", "kaw_noreprint", "sff_policy", "bea_pd"):
        assert re.search(r"\(rows? [^)]*\b" + rid + r"\b", lic), rid
    for words in ("no figure, chart or table of any source is reproduced as an image", "nothing is reprinted",
                  "bibliographic metadata"):
        assert words in lic, words
    has("nbc_quote", "scientific background")
    has("kaw_noreprint", "DO NOT REPRINT OR REPRODUCE WITHOUT PERMISSION.")
    has("sff_policy", "appropriately credited")
    has("bea_pd", "in the public domain", "Source: U.S. Bureau of Economic Analysis")
    assert "bea_pd" in data_meta(QUARTERLY)["license"] and "in the public domain" in data_meta(QUARTERLY)["license"]
    assert "sff_policy" in data_meta(TFP)["license"]
    assert data_meta(TFP)["revision"] == "DATA AND ESTIMATES ARE SUBJECT TO REVISION"
    text, items, allitems = block()
    assert FETCH.replace("_", "\\_") in text or FETCH in text
    for n in ("rbc\\_facts", "rbc\\_us\\_quarterly", "rbc\\_tfp", "credibility\\_facts"):
        assert n in text, n
    assert f"共 {len(items)} 条" in text
    assert set(items) == OWN, sorted(set(items) ^ OWN)
    # every document is named by its URL and SHA-256
    for key, s in documents().items():
        body = items[item_of(key)]
        assert unescape(s["url"]) in unescape(body), key
        assert s["sha256"] in body, key
    assert {item_of(k) for k in documents()} == OWN - {"linearsolve"}
    # the pages of each work, as the snapshot's rows have them
    for key, src, off in (("prescott2004", "epl2004_53", 369), ("kydland2004", "fkl2004_53", 340),
                          ("kawamoto2005", "kawamoto2005_53", 112)):
        assert f"第 {printed(src)} 页（PDF 第 {pdf(src)} 页；印刷页码 = PDF 页码 + {off}）" in items[key], (key, printed(src))
    assert f"第 {printed('rebelo2005_53')} 页" in items["rebelo2005"]
    for key, src in (("nobel2004adv", "adv2004_53"), ("hayashi2003", "hayashi2003_53")):
        assert f"PDF 第 {pdf(src)} 页" in items[key], (key, pdf(src))
    # the titles of the works as the documents print them, and the published data of the articles
    for rid, key, words in (("epl_title", "prescott2004", "The Transformation of Macroeconomic Policy and Research"),
                            ("fkl_title", "kydland2004", "Quantitative Aggregate Theory"),
                            ("reb_title", "rebelo2005", "Real Business Cycle Models: Past, Present, and Future"),
                            ("hay_author", "hayashi2003", "Japan's Lost Decade"),
                            ("sff_ref", "fernald2014", "A Quarterly, Utilization-Adjusted Series on Total Factor "
                                                       "Productivity"),
                            ("crf_kp1982", "kp1982", "Time to Build and Aggregate Fluctuations"),
                            ("crf_hp1997", "hp1997", "Postwar U.S. Business Cycles: An Empirical Investigation"),
                            ("crf_klein2000", "klein2000", "Using the generalized Schur form to solve a multivariate "
                                                           "linear rational expectations model"),
                            ("crf_hp2002", "hayashi2002", "The 1990s in Japan: A Lost Decade")):
        assert words.lower() in quotes()[rid].lower(), (rid, words)                # the lectures print capitals
        assert words.lower() in unescape(items[key]).lower(), (rid, key)
    has("epl_title", "December 8, 2004")
    has("adv_title", "11 October 2004")
    has("sff_ref", "FRBSF Working Paper 2012-19")
    assert "2012-19" in items["fernald2014"]
    K = F["crf_kp1982"]
    assert f"{K[1]:.0f}({F['fkl_ref_kp'][2]:.0f}): {K[0]:.0f}" in items["kp1982"]
    for rid, key in (("crf_hp1997", "hp1997"), ("crf_klein2000", "klein2000"), ("crf_rebelo2005", "rebelo2005"),
                     ("crf_hp2002", "hayashi2002")):
        v = F[rid]
        pages = f"{v[0]:.0f}--{v[1]:.0f}" if len(v) == 3 else f"{v[0]:.0f}"
        assert f"{v[-1]:.0f}" in items[key] and pages in items[key], (rid, key, pages)
    assert "Kellogg" in items["rebelo2005"] or "西北大学" in items["rebelo2005"]
    assert "Advanced information" in items["nobel2004adv"] and "11 October 2004" in items["nobel2004adv"]
    # the libraries
    lm = metadata("linearsolve")
    assert lm["Version"] == "3.6.3" and "3.6.3" in items["linearsolve"] and "MIT" in items["linearsolve"]
    assert lm["Home-page"] in unescape(items["linearsolve"]) and lm["Author"] in items["linearsolve"]
    assert dist_version("statsmodels") in items["statsmodels"] and "0.14.4" in items["statsmodels"]
    cited = {k.strip() for c in re.findall(r"\\cite\{([^}]+)\}", tex_text()) for k in c.split(",")}
    assert cited <= set(allitems), sorted(cited - set(allitems))
    own = set(items)
    others = cited - own
    assert others == OTHERS, sorted(others ^ OTHERS)
    assert own <= cited, sorted(own - cited)
    assert "Kydland, Finn E." in allitems["gnd49"] and "Prescott, Edward C." in allitems["loc49"]
    print(f"ok {len(cited)} works cited, {len(items)} in the bibliography block of Chapter 53")


MARKERS = {"本书的解读": 8, "本书的计算": 13, "本书的推导": 2, "本书的概括": 6, "本书的选择": 1, "本书的设定": 1,
           "本书的对照": 1}


def counts() -> None:
    """The editor's limits: “不能” at most about a dozen; the forbidden words; the two debates left open; the
    boxes."""
    t = tex_text()
    main_ = re.sub(r"\\begin\{deeper\}\[史料说明\].*?\\end\{deeper\}", "", t, flags=re.DOTALL)
    n = t.count("不能")
    print(f"ok “不能” {n} times")
    assert n <= 12, n
    for words in ("没能取得", "没有取得", "没有读到", "没有读", "无法访问"):
        assert words not in main_, words                                      # only in the 史料说明
    narrative = re.sub(r"“[^”]*”", "", t)
    for bad in ("这一节回答", "不是因为", "而是", "详见", "\\textsc", "\\underline", "\\clearpage", "值得注意", "如前所述"):
        assert bad not in narrative, bad
    assert not re.search(r"(?<![意看])见\\(?:chref|secref|figref|tabref|exref|eqref)", t)
    # documents are not the subjects of sentences: the author is named
    for bad in ("报告说", "演讲说", "演说说", "论文说", "书里说", "表说", "网页说", "备忘录说", "新闻稿也说", "记录说",
                "讲话说", "摘要说", "讲稿说", "综述说", "背景说", "文档说", "工作簿说"):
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
        assert s.count("；") <= 1 or s.startswith("\\guideprereq{"), s
    # the boxes the editor asks for
    assert t.count("\\begin{compare}") == 2 and t.count("\\begin{case}") == 1 and t.count("\\begin{pitfall}") == 1
    assert t.count("\\begin{deeper}[史料说明]") == 1 and t.count("\\begin{deeper}") == 2
    assert t.count("\\begin{keyeq}") == 1 and t.count("\\begin{equation}") == 0
    assert t.count("\\begin{example}") == 1 and t.count("\\fig{") == 3 and t.count("\\begin{table}") == 1
    assert t.count(GUIDE) == 2
    # the neighbours' topics: a clause or a sentence each
    for label in ("ch:japanbubble", "ch:labor", "ch:assetprices", "ch:frictions", "ch:endogenous", "ch:oil",
                  "ch:consensus", "ch:latamdebt"):
        assert t.count(f"\\chref{{{label}}}") <= 2, label
    # what other chapters own is not retold: Calvo pricing, the three-equation model, the bubble and the banks
    for bad in ("卡尔沃", "三方程", "不良债权", "菜单成本"):
        assert bad not in t, bad


def main() -> None:
    df = _rows()
    F, Y, Q = facts(), years(), quotes()
    check_readings(_own())
    check_text(df)
    for part in (guide, opening, world, model_section, calibration, solve, residual, japan, test, debate, deeper,
                 legacy, takeaways, selfcheck, ending):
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
