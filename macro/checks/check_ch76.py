"""Chapter 76 (货币等级、制裁与去美元化之争): every number and every quotation in zh/ch76_hierarchy.tex.

    python3 checks/check_ch76.py

Inputs:
  hierarchy76_facts   quotations of the chapter's sources with their page: the joint statement of 26 February 2022; the
                      U.S. Treasury's releases of 28 February 2022 and 10 December 2024; the G7 leaders' statement on
                      ERA loans (25 October 2024); the European Commission's proposal of a Reparations Loan (3 December
                      2025) and the European Council's conclusions of 18 December 2025; Bertaut, von Beschwitz and
                      Curcuru (FEDS Notes, 18 July 2025) and four releases of the Federal Reserve (2013, 2020, 2021);
                      the ECB's The international role of the euro of June 2025 and June 2026; Pan Gongsheng's speech
                      of 18 June 2025, the People's Bank's page of its leaders and its RMB internationalization report
                      of 2026; Gourinchas, Rey and Govillot (IMES 2010-E-20); the BEA's release of the second quarter of
                      2026 and its historical comparisons; Bonizzi, Kaltenbrunner and Michell (2019) and Wray (2019);
                      the Banco Central del Ecuador's Memoria Anual 2000 and its study of 2010; the BCEAO's pages on the
                      history and the reform of the CFA franc; the ECB's Convergence Report of June 2025 and its release
                      of 1 January 2026; the Library of Congress's record of Jamil Mahuad.
                      data/fetch/hierarchy76.py fetches the documents and checks each quotation (a PDF's on its page)
  hierarchy76_fx      the BIS Triennial Survey: foreign exchange turnover by currency, April 2001-2025
  hierarchy76_custody marketable Treasuries held in custody for foreign official and international accounts (H.4.1)
  zh/...              the statements of other chapters that this chapter repeats (EVENTS, told()); the chapters that
                      point here (POINTERS)

This script

1. reads the numbers of every row of hierarchy76_facts from its quotation by the rules of READINGS (or every figure,
   ALL) and compares them with the value column;
2. checks that the text quotes nothing word for word (no “…”);
3. checks each number of the text with said(): the phrase is in the text and each number is the value of a row, a
   number another chapter prints, a value of the data or a result of the book's examples; every Arabic number of the
   text must lie in a phrase said() read (coverage()); every chain a = b of plain arithmetic in the text's math holds
   (arithmetic());
4. checks the two examples (the primary income of the United States; the CFA franc and the sucre), the data of the
   figures (figsrc/fig_ch76.py imports them from here), the life dates, what other chapters tell, the licences and the
   bibliography block;
5. lists the rows no "% 据:" anchor of the text names (common.anchors).

Set CH76_TEX to a scratch copy of the chapter to run the checks on it (mutation tests).
"""
from __future__ import annotations
import datetime as dt
import os
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from common import ROOT, anchors, load_snapshot, quoted

TEX = Path(os.environ.get("CH76_TEX", ROOT / "zh" / "ch76_hierarchy.tex"))   # a scratch copy for mutation tests
GUIDE = "货币主权的边界在哪里？"                                          # Chapter 75's last words
NEXT = "比特币、稳定币和央行数字货币，分别挑战了货币的哪一种职能？"          # Chapter 77's guide question
FETCH = "data/fetch/hierarchy76.py"
SNAP = "hierarchy76_facts"
MONTHS = {"January": 1, "February": 2, "March": 3, "April": 4, "May": 5, "June": 6, "July": 7, "August": 8,
          "September": 9, "October": 10, "November": 11, "December": 12,
          "enero": 1, "marzo": 3, "septiembre": 9, "diciembre": 12, "janvier": 1, "octobre": 10, "décembre": 12}


# ---------------------------------------------------------------------------------------------------
# Loaders
@lru_cache(maxsize=None)
def _rows() -> pd.DataFrame:
    """The rows of hierarchy76_facts."""
    df, m = load_snapshot(SNAP, dtype=str, keep_default_na=False)
    assert m["used_in"] == [76] and m["fetch"] == FETCH
    out = df.assign(snapshot=SNAP)
    assert out["id"].is_unique, out["id"][out["id"].duplicated()].tolist()
    return out


def _own() -> pd.DataFrame:
    return _rows()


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


def month(rid: str, name: str) -> int:
    """The number of the month the quotation of row rid names in words."""
    has(rid, name)
    return MONTHS[name]


@lru_cache(maxsize=None)
def _notes() -> dict[str, str]:
    return {r.id: r.note for r in _rows().itertuples()}


def note(rid: str) -> str:
    return _notes()[rid]


@lru_cache(maxsize=None)
def _juans() -> dict[str, str]:
    return {r.id: r.juan for r in _rows().itertuples()}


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
# The data: the BIS Triennial Survey and the H.4.1 custody holdings
def _data(name: str) -> tuple[pd.DataFrame, dict]:
    df, m = load_snapshot(name)
    assert m["used_in"] == [76] and m["fetch"] == FETCH and m["retrieved"] == "2026-12-17", name
    assert "@" not in str(m)
    return df, m


@lru_cache(maxsize=None)
def fx() -> pd.DataFrame:
    """year x currency: the turnover (millions of US dollars a day) in which the currency is on one side; TO1 is the
    total."""
    df, m = _data("hierarchy76_fx")
    assert "net-net basis" in m["series"] and "TO1: all currencies, the total" in m["series"]
    assert "the translation is not an official BIS translation" in m["license"]
    assert "every transaction has two currencies, so the shares of all currencies add up to 200%" in m["notes"]
    p = df.pivot(index="year", columns="currency", values="turnover")
    assert not p.isna().any().any()
    return p


def share(cur: str, year: int) -> float:
    """The share (%) of the turnover in which the currency is on one side."""
    p = fx()
    return 100 * float(p.loc[year, cur]) / float(p.loc[year, "TO1"])


@lru_cache(maxsize=None)
def custody() -> pd.DataFrame:
    df, m = _data("hierarchy76_custody")
    assert "RESH4FG_N.WW" in m["definitions"] and "Marketable U.S. Treasury securities" in m["definitions"]["RESH4FG_N.WW"]
    assert "The zip is the file Chapter 64 downloaded the same day (key h41_64, the same SHA-256)" in m["notes"]
    g = load_snapshot("gfc_fed")[1]
    assert m["documents"]["h41_64"]["sha256"] == g["documents"]["h41_64"]["sha256"]
    return df.set_index("date")


def treasury() -> pd.Series:
    return custody()["treasury"].astype(float)


def check_data() -> None:
    p = fx()
    assert list(p.index) == list(range(2001, 2026, 3)) and set(p.columns) == {"TO1", "USD", "EUR", "JPY", "GBP", "CNY",
                                                                                "RUB"}
    for y in p.index:
        s = {c: share(c, y) for c in ("USD", "EUR", "JPY", "GBP", "CNY", "RUB")}
        assert max(s, key=s.get) == "USD" and sum(s.values()) < 200, y      # the other currencies make up the rest
    c = custody()
    days = [dt.date.fromisoformat(d) for d in c.index]
    assert c.index[0] == "2007-07-04" and c.index[-1] == "2026-12-09" and len(c) == 1015 and c.index.is_unique
    assert all(d.weekday() == 2 for d in days) and all((b - a).days == 7 for a, b in zip(days, days[1:]))
    assert not c.isna().any().any() and (c["treasury"] <= c["total"]).all()
    print(f"ok the data: {len(p)} surveys of the BIS, {len(c)} Wednesdays of H.4.1")


# ---------------------------------------------------------------------------------------------------
# 1. Readings of the quotations
FIGURES = re.compile(r"((?<![\w)%.,])[-−])?(\d[\d,]*(?:\.\d+)?|\.\d+)")


def figure(s: str) -> float:
    """'7,170', '.27', '-0.4', '−0.75' and full-width digits."""
    return float(unicodedata.normalize("NFKC", s).replace(",", "").replace("−", "-"))


HOW = {"num": figure, "dot": lambda w: float(w.replace(".", "")), "comma": lambda w: float(w.replace(",", "."))}
# id -> [(phrase, how)], in order. A phrase 'context|word' is searched from the end of the previous match and read from
# `word`. 'dot': a point separates the thousands (25.000); 'comma': a comma is the decimal sign (1,70).
READINGS: dict[str, list[tuple[str, str]]] = {
    'rl_date': [('Brussels, |3', 'num'), ('.|12', 'num'), ('.|2025', 'num')],
    'jy2744_20': [('$|20', 'num'), ('$|50', 'num')],
    'pan_date': [('|2025', 'num'), ('-|06', 'num'), ('-|18', 'num')],
    'bce_25000': [('en |25.000', 'dot')],
    'bce_fija': [('de |25.000', 'dot')],
    'bce_coins': [('El |13', 'num'), ('de |2000', 'num'), ('de |25.000', 'dot')],
    'cfa_p1945': [('FCFA |26', 'num'), ('décembre |1945', 'num'), (' |1', 'num'), ('= |1,70', 'comma')],
    'cfa_p1948': [('(FF) |17', 'num'), ('octobre |1948', 'num'), (' |1', 'num'), ('= |2,00', 'comma')],
    'cfa_p1960': [('Français |1', 'num'), ('janvier |1960', 'num'), (' |1', 'num'), ('= |0,02', 'comma')],
    'cfa_p1994': [('FCFA |12', 'num'), ('janvier |1994', 'num'), (' |1', 'num'), ('= |0,01', 'comma')],
    'cfa_p1999': [('euro |1', 'num'), ('janvier |1999', 'num'), (' |655,957', 'comma'), ('= |1', 'num')],
}


@lru_cache(maxsize=None)
def ALL() -> tuple[str, ...]:
    """The rows that read every figure they print: the rows with values that READINGS does not name."""
    return tuple(r.id for r in _own().itertuples() if r.value and r.id not in READINGS)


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
    if rid in READINGS:
        return read_rule(rid, text)
    return [(-1 if sign else 1) * figure(n.rstrip(",")) for sign, n in
            FIGURES.findall(unicodedata.normalize("NFKC", text))]


N_QUOTED = 120
# printed page = PDF page + offset
OFFSETS = {"ecrl_76": -1, "ire2606_76": -1, "ire2506_76": -1, "bkm19_76": 45, "wray19_76": 0, "grg10_76": -3,
           "bce00_76": 31, "dol10_76": -1, "ecbcr25_76": -1, "beaq2_76": 0, "rmb26_76": -6}
WEB = ("js0226_76", "jy0612_76", "era_76", "jy2744_76", "euco1218_76", "fed25_76", "fed131031_76", "fed200319_76",
       "fed200331_76", "fed210728_76", "pan25_76", "panbio_76", "bceaoref_76", "bceaohist_76", "ecbbg_76")
RECORDS = ("loc_mahuad76",)
# the unnumbered pages: the cover of the Commission's proposal, the abstract page of the IMES paper, the BEA's table
UNNUMBERED = {("ecrl_76", 1), ("grg10_76", 3), ("beahist_76", 1)}
# the summary of the People's Bank's report: PDF pages 2-4 printed 1-3
SUMMARY = {"rmb26_76": 1}


def check_readings(df: pd.DataFrame) -> None:
    src = meta()["sources"]
    n = 0
    for r in df.itertuples():
        assert r.quote, f"{r.id}: no quotation"
        assert "@" not in r.quote + r.note, f"{r.id}: an e-mail address"
        for bad in ("We thank", "wish to thank", "would like to thank", "grateful", "Tel.", "Fax", "Phone", "Acknowledg",
                    "ACKNOWLEDG", "Contact", "CONTACT", "email", "e-mail", "Email", "Department of Econ",
                    "University of", "Correspondence", "Reprint", "reprint", "Corresponding", "media@", "Twitter",
                    "enquiries", "dedicat", "Dedicat", "Spokesperson", "Press Office", "Media Relations",
                    "Press and Public", "Avenue", "Boulevard", "Street"):
            assert bad not in r.quote, (r.id, bad)                       # no contact or acknowledgement line
        vals = [float(x) for x in r.value.split(";")] if r.value else []
        got = read_text(r.id, " ".join(r.quote.split())) if (r.id in READINGS or r.id in ALL()) else []
        n += bool(vals)
        assert [round(g, 6) for g in got] == [round(v, 6) for v in vals], f"{r.id}: read {got}, value column {vals}"
        if not vals:                                                    # a row without values prints no figure
            assert not FIGURES.findall(unicodedata.normalize("NFKC", " ".join(r.quote.split()))) or r.id in NO_VALUES, \
                r.id
    quoted("rows with values, each read from its quotation", n, N_QUOTED)
    assert set(READINGS) <= set(df["id"]) and set(NO_VALUES) <= set(df["id"])
    assert set(src) == set(df["file"]), sorted(set(src) ^ set(df["file"]))
    assert set(OFFSETS) | set(WEB) | set(RECORDS) | {"beahist_76"} == set(src)
    assert all(s.get("user_agent") == "curl/8.5.0" and s["retrieved"] == "2026-12-17" for s in src.values())
    # printed pages against PDF pages; the web pages and the record
    for r in df.itertuples():
        fmt = src[r.file]["format"]
        if r.file in WEB:
            assert r.juan == "web page" and fmt == "html", (r.id, r.juan)
            continue
        if r.file in RECORDS:
            assert r.juan == "authority record" and fmt == "json", (r.id, r.juan)
            continue
        assert fmt == "pdf", r.id
        u = re.fullmatch(r"unnumbered \(PDF p\. (\d+)\)", r.juan)
        if u:
            assert (r.file, int(u.group(1))) in UNNUMBERED, (r.id, r.juan)
            continue
        s = re.fullmatch(r"summary p\. (\d+) \(PDF p\. (\d+)\)", r.juan)
        if s:
            assert r.file in SUMMARY and int(s.group(2)) == int(s.group(1)) + SUMMARY[r.file], (r.id, r.juan)
            assert 2 <= int(s.group(2)) <= 4, r.id
            continue
        g = re.fullmatch(r"p\. (-?\d+) \(PDF p\. (\d+)\)", r.juan)
        assert g, (r.id, r.juan)
        printed, pdf = int(g.group(1)), int(g.group(2))
        assert printed == pdf + OFFSETS[r.file], (r.id, r.juan)
        assert not any(f == r.file and pdf <= p_ for f, p_ in UNNUMBERED), r.id    # past the unnumbered front pages
    # the versions
    for key, words in (("js0226_76", "'Joint Statement on Further Restrictive Economic Measures', February 26, 2022"),
                       ("jy0612_76", "press release jy0612"), ("jy0612_76", "February 28, 2022"),
                       ("era_76", "October 25, 2024"), ("jy2744_76", "December 10, 2024"),
                       ("ecrl_76", "COM(2025) 3502 final, Brussels, 3.12.2025"),
                       ("ecrl_76", "the cover unnumbered, then printed page = PDF page - 1"),
                       ("euco1218_76", "'European Council, 18 December 2025, Ukraine'"),
                       ("fed25_76", "'The International Role of the U.S. Dollar - 2025 Edition', FEDS Notes"),
                       ("fed25_76", "July 18, 2025"), ("fed131031_76", "October 31, 2013"),
                       ("fed200319_76", "March 19, 2020"), ("fed200331_76", "March 31, 2020"),
                       ("fed210728_76", "July 28, 2021"),
                       ("ire2606_76", "The international role of the euro, June 2026"),
                       ("ire2506_76", "The international role of the euro, June 2025"),
                       ("ire2506_76", "prepared by Anja Brüggen, Maurizio Michael Habib, Roger Gomis and Alessandro Vallin"),
                       ("bkm19_76", "real-world economics review, issue no. 89, 2019, pp. 46-61"),
                       ("bkm19_76", "printed page = PDF page + 45"),
                       ("wray19_76", "'Alternative paths to modern money theory', real-world economics review, issue no. 89"),
                       ("wray19_76", "printed page = PDF page"), ("pan25_76", "页面日期 2025-06-18"),
                       ("rmb26_76", "概要 PDF 第 2—4 页印第 1—3 页，正文印刷页码 = PDF 页码 - 6"),
                       ("grg10_76", "IMES Discussion Paper No. 2010-E-20"),
                       ("grg10_76", "the title and abstract page, PDF page 3, unnumbered, then printed page = PDF page - 3"),
                       ("bce00_76", "Memoria Anual 2000"), ("bce00_76", "printed page = PDF page + 31"),
                       ("dol10_76", "La Economía Ecuatoriana Luego de 10 Años de Dolarización, 2010"),
                       ("bceaoref_76", "21 décembre 2019"), ("bceaohist_76", "'Histoire du Franc CFA'"),
                       ("ecbcr25_76", "Convergence Report, June 2025"), ("ecbbg_76", "1 January 2026"),
                       ("beaq2_76", "2nd Quarter 2026"), ("beahist_76", "one page, unnumbered"),
                       ("loc_mahuad76", "'Mahuad, Jamil' (nb99159987), without dates in the heading")):
        assert words in version(key), (key, words)
    print(f"ok {len(df)} rows; {len(READINGS)} read by rules, {len(ALL())} read whole")


# rows without values whose quotations print figures that are not numbers of the story (none are read)
NO_VALUES: tuple[str, ...] = ()


# ---------------------------------------------------------------------------------------------------
# 2. The quotations of the text (the chapter has none)
def tex_text() -> str:
    return "\n".join(l for l in TEX.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("%"))


def check_text() -> None:
    """The chapter's question is in the guide, ends the opening and opens the last section, and the last words are
    Chapter 77's question; the chapter quotes nothing word for word."""
    t = tex_text().rstrip()
    assert t.endswith(NEXT), "the last words are not Chapter 77's question"
    assert t.count(GUIDE) == 3 and "\\guidequestion{" + GUIDE in t and "（本书的解读）？" + GUIDE in t
    assert "\\textbf{开头的问题。}" + GUIDE in t
    assert "“" not in t and "”" not in t
    print("ok the chapter quotes nothing word for word")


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


N_CHAINS = 10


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
def income() -> dict[str, float]:
    """The example of the primary income: the quarter's receipts and payments in 100 million dollars (亿), the assets
    and liabilities in the same unit, the yields (%, the quarter times four) and the threshold of the key equation."""
    F = facts()
    rec, pay = round(10 * F["beah_rec"][0]), round(10 * F["beah_pay"][0])
    A, L = 1e4 * F["bea_iip"][2], 1e4 * F["bea_iip"][3]
    rA, rL = 100 * 4 * rec / A, 100 * 4 * pay / L
    return {"rec": rec, "pay": pay, "A": A, "L": L, "rA": rA, "rL": rL,
            "gap": round(rA, 2) - round(rL, 2), "thr": round(rL, 2) * F["bea_iip"][0] / F["bea_iip"][2]}


def example_income(F) -> None:
    b = F["bea_iip"]
    has("bea_iip", "second quarter of 2026")
    assert abs((b[3] - b[2]) - b[0]) < 0.005                             # the net position is the difference
    said("2026 年二季度末，美国的对外资产是 46.97 万亿美元，对外负债是 69.39 万亿美元", b[1], b[2], b[3])
    rec, pay, bal = F["beah_rec"][0], F["beah_pay"][0], F["beah_bal"][0]
    assert abs(rec - pay - bal) < 0.0015 and F["beah_title"] == [2, 2026]
    said("这个季度的初次收入，收入约 4,162 亿美元，支出约 4,276 亿美元", 10 * rec, 10 * pay)
    said("（1）把季度的收入折成全年", 1)
    said("（2）收益率之差，与式~\\eqref{eq:hierarchy-income}的门槛$r_L(L-A)/A$相比如何？", 2)
    said("（3）全年的初次收入约是多少？", 3)
    x = income()
    said("（1）$r_A\\approx4\\times4162/469700\\approx3.54\\%$，$r_L\\approx4\\times4276/693900\\approx2.46\\%$（本书的计算）", 1,
         4, x["rec"], x["A"], x["rA"], 4, x["pay"], x["L"], x["rL"])
    said("（2）差是$3.54-2.46=1.08$个百分点，门槛是$2.46\\times22.42/46.97\\approx1.17$个百分点（本书的计算）", 2, x["rA"],
         x["rL"], x["gap"], x["rL"], b[0], b[2], x["thr"])
    # unrounded too, the gap is below the threshold: the primary income is a deficit
    assert x["rA"] - x["rL"] < x["rL"] * (x["L"] - x["A"]) / x["A"] and bal < 0
    said("差比门槛小约 0.09 个百分点，所以初次收入是逆差（本书的推导）", x["thr"] - x["gap"])
    # the identity of the key equation, and the annual primary income it gives
    pi = x["rA"] / 100 * x["A"] - x["rL"] / 100 * x["L"]
    assert abs(pi - ((x["rA"] - x["rL"]) / 100 * x["A"] - x["rL"] / 100 * (x["L"] - x["A"]))) < 1e-6
    assert abs(pi - 4 * (x["rec"] - x["pay"])) < 1e-6
    said("（3）这个季度的差额是$-114$亿美元，全年约$4\\times(-114)=-456$亿美元（本书的计算）", 3, 10 * bal, 4, 10 * bal,
         40 * bal)
    said("\\chref{ch:external}讲过，2025 年的逆差是 476 亿美元", *told("ch05_external", "2025 年的逆差是 476 亿美元"))
    said("资产增加了 3.72 万亿美元，负债增加了 4.87 万亿美元，大多是价格的变化", F["bea_assets"][0], F["bea_liab"][0])
    assert F["bea_aprice"][0] / F["bea_assets"][0] > 0.75 and F["bea_lprice"][0] / F["bea_liab"][0] > 0.75
    has("bea_aprice", "driven by price changes"), has("bea_lprice", "driven by price changes")
    say("Gourinchas 等人算的是含资本利得的总收益；初次收入是跨国的工资、利息、股息与利润，不含资本利得，两者不能直接比（本书的解读）")
    print(f"ok the primary income: r_A {x['rA']:.3f}%, r_L {x['rL']:.3f}%, threshold {x['thr']:.3f}")


def example_cfa(F) -> None:
    p60, p94, p99 = F["cfa_p1960"], F["cfa_p1994"], F["cfa_p1999"]
    conv = told("ch60_euro", "1 欧元合 1.95583 马克、1936.27 里拉、166.386 比塞塔与 6.55957 法郎")
    said("（1）1994 年 1 月以前，1 CFA 法郎合 0.02 法国法郎。一件 100 法郎的进口货，要多少 CFA 法郎？贬值以后呢？", 1, p94[1], 1, 1,
         p60[3], 100)
    said("（2）\\chref{ch:euro}讲过，1 欧元合 6.55957 法郎。1 欧元合多少 CFA 法郎？", 2, 1, conv[4], 1)
    said("（3）厄瓜多尔按 1 美元合 25,000 苏克雷换算，10 万苏克雷合多少美元？", 3, 1, F["bce_25000"][0], 10)
    said("（1）$100/0.02=5000$，贬值以后是$100/0.01=10000$，用 CFA 法郎计的价格翻了一倍（本书的计算）", 1, 100, p60[3],
         100 / p60[3], 100, p94[3], 100 / p94[3])
    assert (100 / p94[3]) / (100 / p60[3]) == 2
    said("（2）$6.55957/0.01=655.957$，正是西非国家中央银行公布的平价", 2, conv[4], p94[3], conv[4] / p94[3])
    assert abs(conv[4] / p94[3] - p99[2]) < 1e-9 and p99[3] == 1
    said("（3）$100000/25000=4$美元，与厄瓜多尔中央银行 2010 年回顾里的例子一样", 3, 100000, F["bce_25000"][0], 4,
         years()["dol_100mil"])
    h = F["dol_100mil"]
    assert 1000 * h[0] / F["bce_25000"][0] == h[2] == 4                 # 100 mil sucres -> USD 4
    print(f"ok the conversions: {100 / p60[3]:.0f} and {100 / p94[3]:.0f} CFA francs, {conv[4] / p94[3]:.3f} per euro")


# ---------------------------------------------------------------------------------------------------
# 5. The text, section by section
def guide(F, Y, Q):
    said("（Bonizzi、Kaltenbrunner 与 Michell 2019）", Y["bkm_hier"])
    said("分析 2022 年俄罗斯中央银行的资产被冻结", F["jy_date"][1])
    said("比较美元化（厄瓜多尔 2000）", F["bce_mahuad"][1])


def opening(F, Y, Q):
    d = F["js_date"]
    assert dt.date(int(d[1]), month("js_date", "February"), int(d[0])).weekday() == 5
    said("2022 年 2 月 26 日是星期六", d[1], 2, d[0])
    has("js_leaders", "European Commission, France, Germany, Italy, the United Kingdom, Canada, and the United States")
    has("js_invasion", "resist Russia’s invasion"), has("js_week", "key Russian institutions and banks")
    has("js_swift", "removed from the SWIFT messaging system"), has("js_disconnect", "disconnected from the international")
    has("js_reserves", "prevent the Russian Central Bank from deploying its international reserves")
    j = F["jy_date"]
    assert j[0] - d[0] == 2 and j[1] == d[1]
    said("两天以后，2 月 28 日，美国财政部禁止美国人与俄罗斯中央银行、国家财富基金和财政部交易", month("jy_date", "February"), j[0])
    has("jy_prohibit", "National Wealth Fund", "Ministry of Finance"), has("jy_immob", "effectively immobilizes", "wherever")
    has("jy_eu", "followed up with their restrictions"), has("jy_energy", "general license")
    has("jy_ruble", "rapidly depreciating currency", "global supplies of the ruble")
    r = F["rl_decision"]
    assert r[1] == j[1] and r[0] == j[0]
    said("它在 2 月 28 日通过决定", month("rl_decision", "February"), r[0])
    has("rl_prohibit", "management of reserves"), has("rl_immob", "‘immobilised’")
    said("按欧盟委员会 2025 年 12 月 3 日的说法", F["rl_date"][2], F["rl_date"][1], F["rl_date"][0])
    said("留在欧盟境内的约 2,100 亿欧元，占全世界被冻结的这类资产的大部分", 10 * F["rl_210"][0])
    has("rl_210", "approximately EUR 210 billion", "the majority")
    said("斯里兰卡 2022 年那笔附有条件", *told("ch05_external", "斯里兰卡 2022 年末的 18.98 亿美元里")[:1])
    has("js_swift", "First,"), has("js_reserves", "Second,")              # the first two of the measures


def world(F, Y, Q):
    f = F["fed_date"]
    said("Bertaut、von Beschwitz 与 Curcuru 2025 年 7 月 18 日在联邦储备委员会的 FEDS Notes 上", f[1],
         month("fed_date", "July"), f[0])
    has("fed_by", "Bertaut, Carol, Bastian von Beschwitz, and Stephanie Curcuru")
    r = F["fed_res58"]
    said("2024 年各国披露的官方外汇储备里，美元占 58\\%", r[1], r[0])
    said("欧元占 20\\%，日元占 6\\%，人民币只占 2\\%", r[2], r[3], r[5])
    has("fed_res58", "Chinese renminbi (2 percent)")
    said("美元的份额 2001 年最高，是 72\\%，现在大约回到了 1995 年的水平", F["fed_peak"][1], F["fed_peak"][0],
         F["fed_1995"][0])
    said("经 SWIFT 传递的国际支付里，美元约占 50\\%，近几年还略有上升", F["fed_swift"][0])
    assert "SWIFT" in note("fed_swift")
    has("fed_swift", "even slightly increased")
    x = F["fed_fx88"]
    said("2022 年 4 月，全世界约 88\\% 的外汇交易有一方是美元", x[1], month("fed_fx88", "April"), x[0])
    e = F["fed_fxeuro"]
    said("欧元是 31\\%，2010 年最高时是 39\\%", e[0], e[2], e[1])
    said("各种货币的份额加起来是 200\\%", F["fed_200"][0])
    # the BIS
    t = F["e26_turnover"]
    tot = fx()["TO1"]
    assert round(100 * (tot[2025] / tot[2022] - 1)) == t[0] and round(tot[2025] / 1e6, 1) == t[1]
    said("2025 年 4 月，全球外汇市场每天成交约 9.5 万亿美元，比 2022 年多了 27\\%", t[2], month("e26_turnover", "April"),
         t[1], 2022, t[0])
    has("e26_turnover", "per day")
    said("美元出现在 89.1\\% 的成交里，欧元是 28.5\\%", share("USD", 2025), share("EUR", 2025))
    assert abs(share("EUR", 2025) - F["e26_euro285"][0]) < 0.05 and share("USD", 2025) < F["e26_usd90"][0]
    has("e26_usd90", "almost 90%"), has("e26_euro285", "second most traded currency")
    c01, c22, c25 = share("CNY", 2001), share("CNY", 2022), share("CNY", 2025)
    assert c01 < 0.05 and abs((c25 - c22) - F["e26_rmb9"][2]) < 0.05
    said("人民币从 2001 年的几乎为零升到 8.6\\%，比 2022 年高 1.6 个百分点（本书的计算）", 2001, c25, 2022, c25 - c22)
    assert share("RUB", 2025) < 0.1 < share("RUB", 2019)
    said("卢布 2019 年还有 1.1\\%，2025 年已不到 0.1\\%（本书的计算）", 2019, share("RUB", 2019), 2025, None)
    said("\\fig{hi_fx}{外汇成交里各种货币出现的份额，国际清算银行每三年一次的调查，2001—2025 年，每次都在 4 月", 2001, 2025, 4)
    said("数据：国际清算银行（WS\\_DER\\_OTC\\_TOV，净—净口径，2026 年 12 月 17 日下载）", 2026, 12, 17)
    # gold
    g = F["e26_gold27"]
    said("黄金在全球官方储备里的份额，2025 年底升到 27\\%，超过了欧元（15\\%）与美国国债（22\\%）", g[1], g[0],
         F["e26_surpass"][0], F["e26_surpass"][1])
    has("e26_gold27", "end of 2025"), has("e26_surpass", "valuation effects")
    p = F["e26_6030"]
    said("金价 2025 年涨了约 60\\%，2024 年约 30\\%", p[2], p[0], p[3], p[1])
    e = F["e26_2023"]
    assert e[1] == e[2]
    said("按 2023 年底的金价算，欧元与黄金都是 16\\%，美国国债仍明显更高，是 26\\%", e[0], e[1], e[3])
    g = F["e26_850"]
    said("央行买金 2022—2024 年每年超过 1,000 吨，2025 年降到约 850 吨", g[3], g[4], g[2], g[1], g[0])
    has("e26_invasion", "much stronger than in the period preceding Russia’s full-scale invasion")
    p = F["e26_350"]
    said("2022 年入侵以后，中国买了 350 多吨，波兰 320 吨", p[0], p[1], p[2])
    said("其次是土耳其的 220 吨与印度的 130 吨", p[3], p[4])
    has("e26_350", "over 350 tonnes")
    # Treasuries
    t = F["fed_tsy"]
    said("2025 年一季度，外国的官方与私人投资者持有 9 万亿美元的可流通国债，占 32\\%", t[0], t[1], t[2])
    has("fed_tsy", "first quarter", "both official and private")
    said("外国人持有美国国债的比例，2014 年以后降了下来（本书的概括）", F["fed_tsy2014"][1])
    said("2014 年，这个比例将近 50\\%", F["fed_tsy2014"][1], F["fed_tsy2014"][0])
    has("fed_tsy2014", "almost 50 percent")
    said("他们也说，2022 年以来这个比例变化不大", 2022)   # the row fed_tsy2014 is to be extended: "little changed since 2022"
    # custody
    c = treasury()
    assert c.idxmax() == "2021-03-10"
    said("托管的美国国债 2021 年 3 月 10 日最多，约 3.1 万亿美元", 2021, 3, 10, c.max() / 1e6)
    k = list(c.index).index("2022-02-23")
    assert c.index[k + 1] == "2022-03-02"                         # the last Wednesday before 28 February
    said("冻结以前的 2022 年 2 月 23 日，约 3.0 万亿美元", 2022, 2, 23, c["2022-02-23"] / 1e6)
    ec = F["e26_custody"]
    said("2026 年 3 月，央行等官方机构托管在纽约联储的美国国债少了 820 亿美元，降到 2.7 万亿美元", ec[2],
         month("e26_custody", "March"), 10 * ec[0], ec[1])
    has("e26_custody", "official institutions", "largely made up of central banks")
    has("e26_sold", "Following the outbreak of war in the Middle East")
    said("它说，这是 2012 年以来最低", ec[3])
    v = c.iloc[-1]
    lower = c.iloc[:-1][c.iloc[:-1] <= v]
    assert c.index[-1] == "2026-12-09" and lower.index[-1].startswith("2010-10")
    said("按联邦储备委员会的数据，2026 年 12 月 9 日只剩 2.52 万亿美元，是 2010 年 10 月以来最低（本书的核对）", 2026, 12, 9,
         v / 1e6, 2010, 10)
    said("每周三，2007 年 7 月 4 日至 2026 年 12 月 9 日，万亿美元（橙色）", 2007, 7, 4, 2026, 12, 9)
    assert c.index[0] == "2007-07-04"
    said("灰色点线是 2022 年 2 月 28 日", 2022, 2, F["jy_date"][0])
    said("2021 年 3 月 10 日最多，3.14 万亿美元（本书的核对）", 2021, 3, 10, c.max() / 1e6)
    said("数据：联邦储备委员会 H.4.1（RESH4FG，与第 64 章是同一份文件，2026 年 12 月 17 日下载）", 4.1, 4, 64, 2026, 12, 17)


def rank(F, Y, Q):
    said("色诺芬（Xenophon，公元前 431—前 354 年）", *told("ch07_greekroman", "色诺芬（Xenophon，公元前 431—前 354 年）"))
    said("克纳普（Georg Friedrich Knapp，1842—1926）", *told("ch23_goldstandard", "克纳普（Georg Friedrich Knapp，1842—1926）"))
    said("凯恩斯（John Maynard Keynes，1883—1946）", *told("ch24_periphery", "凯恩斯（John Maynard Keynes，1883—1946）"))
    said("Bonizzi、Kaltenbrunner 与 Michell 2019 年在《真实世界经济学评论》上讨论过它", Y["bkm_hier"])
    has("bkm_hier", "inherent hierarchy"), has("bkm_prefer", "currently led by the dollar")
    has("bkm_returns", "higher returns (e.g. interest rates)"), has("bkm_medium", "at least in the medium term")
    has("bkm_nocure", "no cure"), has("bkm_mighty", "mighty fall"), has("bkm_food", "except the US")
    has("bkm_top", "deep and liquid foreign exchange markets")
    said("Reinhart 与 Rogoff 的 64 个国家里，国内债务占公共债务的将近三分之二",
         *told("ch01_intro", "Reinhart 与 Rogoff 的 64 个国家里，国内债务占公共债务的将近三分之二"))
    said("澳大利亚，它没有原罪，约 44\\% 的外债以本币计价", *told("ch61_emcrises", "澳大利亚没有原罪，约 44\\% 的外债以本币计价"))
    said("Wray 2019 年在同一期《真实世界经济学评论》上说", Y["wray_dollarize"])
    has("wray_dollarize", "“dollarizes”", "sovereign currency"), has("wray_compromise", "managed exchange rate")
    said("也许远超 80\\%", F["wray_80"][0])
    has("wray_80", "perhaps the majority of nations", "vast m")


def privilege(F, Y, Q):
    said("吉斯卡尔·德斯坦（Valéry Giscard d'Estaing，1926—2020）1965 年创造的",
         *told("ch36_brettonwoods", "吉斯卡尔·德斯坦（Valéry Giscard d'Estaing，1926—2020）1965 年创造了"))
    said("Gourinchas、Rey 与 Govillot 2010 年在日本银行金融研究所的讨论稿里说", Y["grg_privilege"])
    has("grg_privilege", "exorbitant privilege", "external constraint")
    has("grg_insure", "provides insurance to the rest of the world"), has("grg_duty", "other side of the coin")
    g = F["grg_269"]
    assert g[1] == 1 and g[3] == 4
    said("1952 年一季度到 2009 年四季度，资产的收益率比负债高 2.69 个百分点", g[0], g[2], g[4])
    g = F["grg_13"]
    said("1952—1972 年约 1.3 个百分点，1973—2009 年是 3.47 个百分点", g[1], g[3], g[0], g[6], g[8], g[5])
    said("换几种假设，差距仍在每年 1.6 到 3.5 个百分点之间", *F["grg_range"])
    has("grg_difficult", "difficult not to find"), has("grg_comp", "riskier and less liquid")
    has("grg_within", "within-asset class")
    c = F["grg_cdw"]
    said("Gourinchas 等人也提到，Curcuru 等人 2008 年报告 1994—2005 年没有过度特权", c[0], c[1], c[2])
    f = F["grg_forbes"]
    assert f[4] == c[0]
    said("Forbes 2010 年用同样的方法，得出 2002—2006 年每年 6.9\\% 的超额收益", f[0], f[2], f[3], f[1])
    say("\\mathit{PI}\\approx r_A A-r_L L=(r_A-r_L)\\,A-r_L\\,(L-A)")
    said("1999—2023 年，美国的初次收入每年都是顺差，到 2024 年才变成逆差",
         *told("ch05_external", "1999—2023 年，美国的初次收入每年都是顺差"),
         *told("ch05_external", "到 2024 年，初次收入才变成逆差"))
    g = F["grg_19"]
    said("Gourinchas 等人说，2007—2009 年的全球金融危机里，美国向世界其他地方的支付相当于美国 GDP 的 19\\%", g[0], g[1], g[2])
    n = F["grg_nfa19"]
    assert n[1] == 3 and n[3] == 1
    said("2007 年三季度到 2009 年一季度，美国的对外净资产减少了 GDP 的 19\\%", n[0], n[2], n[4])
    has("grg_transfer", "massive wealth transfer")
    # the swap lines
    assert "monetary20081013a" in (ROOT / "references_zh.tex").read_text(encoding="utf-8")   # Chapter 64's release
    said("\\chref{ch:gfc}讲过，2008 年 10 月 13 日，美联储把与几家中央银行的互换额度提高到能满足任何数量的需要", 2008,
         *told("ch64_gfc", "10 月 13 日，美联储与几家中央银行一起宣布了新的措施"))
    said("其中一部分 2013 年改为常设", F["fed_standing"][2])
    has("fed_standing", "a subset of which were made permanent in 2013")
    d = F["f13_date"]
    said("2013 年 10 月 31 日，加拿大、英格兰、日本、欧洲、美国与瑞士的六家中央银行宣布", d[1], month("f13_date", "October"),
         d[0])
    q = Q["f13_six"]
    six = q[:q.index(" announced")].split(", ")
    assert len(six) == 6, six
    has("f13_six", "converted to standing arrangements", "until further notice")
    d = F["f20_date"]
    said("2020 年 3 月 19 日，美联储又与澳大利亚、巴西、丹麦、韩国、墨西哥、挪威、新西兰、新加坡与瑞典的中央银行", d[1],
         month("f20_date", "March"), d[0])
    nine = ("Reserve Bank of Australia", "Banco Central do Brasil", "Danmarks Nationalbank", "Bank of Korea",
            "Banco de Mexico", "Norges Bank", "Reserve Bank of New Zealand", "Monetary Authority of Singapore",
            "Sveriges Riksbank")
    has("f20_nine", *nine)
    s = F["f20_60"]
    a60, a30 = Q["f20_60"].split("$30 billion each")
    assert sum(b in a60 for b in nine) == 6 and sum(b in a30 for b in nine) == 3
    said("其中六家每家最多 600 亿美元，三家每家最多 300 亿美元，至少保持半年", 10 * s[0], 10 * s[1])
    has("f20_six", "at least six months")
    d = F["fima_date"]
    said("2020 年 3 月 31 日，美联储为在纽约联储开户的外国与国际货币当局（FIMA）设立了临时的回购便利", d[1],
         month("fima_date", "March"), d[0])
    has("fima_what", "temporarily exchange their U.S. Treasury securities"), has("fima_pred", "predominant role")
    has("fima_alt", "other than sales of securities in the open market")
    d = F["fima21_date"]
    assert F["fed_fima"][0] == d[1]
    said("2021 年 7 月 28 日，这个便利改为常设，做隔夜回购，担保品就是它们托管在纽约联储的国债", d[1],
         month("fima21_date", "July"), d[0])
    has("fima21", "overnight repurchase agreements"), has("fed_fima", "made permanent in 2021")
    said("利率起初定在 25 个基点（0.25 个百分点），每个交易对手的上限是 600 亿美元", F["fima21_rate"][0],
         F["fima21_rate"][0] / 100, 10 * F["fima21_rate"][1])
    fs = F["fed_standing"]
    said("为了让美元融资在 2008—2009 年的金融危机里不断", fs[0], fs[1])
    said("2008—2009 年的金融危机与 2020 年的疫情危机里，互换额度都用得很多", fs[0], fs[1], 2020)
    assert "2020" in note("fed_swaps") or "COVID" in Q["fed_swaps"]
    said("未偿余额最高时，前一次是 5,850 亿美元，后一次是 4,500 亿美元", 10 * F["fed_swaps"][0], 10 * F["fed_swaps"][1])
    has("fed_ecbswap", "saw little usage"), has("fed_enhanced", "enhanced the standing of the U.S. dollar")
    said("2008 年春天，只有丹麦、挪威与瑞典的中央银行愿意与它签货币互换",
         *told("ch64_gfc", "2008 年春天，只有丹麦、挪威与瑞典的中央银行愿意与它签货币互换"))


def freeze(F, Y, Q):
    has("rl_claim", "Russia’s asset"), has("rl_untouched", "will not be touched")
    has("rl_accum", "extraordinary and unexpected accumulation of cash balances")
    has("rl_cash", "not protected by sovereign immunity")
    d = F["rl_date"]
    said("2025 年 12 月 3 日，委员会提议设立给乌克兰的赔偿贷款，最多 2,100 亿欧元", d[2], d[1], d[0], 10 * F["rl_loan"][0])
    has("rl_loan", "only repay once it receives reparations"), has("rl_exchange", "from cash to a Union debt instrument")
    u = F["rl_debt"]
    said("它的债务从 2021 年末不到 GDP 的 50\\%，跳到 2025 年的 85\\%", u[1], u[0], u[3], u[2])
    has("rl_debt", "less than 50%")      # the row is to be extended: "the ability ... to take on more debt is severely limited"
    e = F["euco_date"]
    said("2025 年 12 月 18 日，它同意以欧盟预算的余量作担保", e[1], month("euco_date", "December"), e[0])
    has("euco_remain", "subject to EU law", "until Russia ceases its war of aggression", "compensates it")
    said("欧盟已经依据《欧盟运作条约》第 122 条", F["euco_122"][0])
    said("第 122 条允许欧盟理事会按经济形势决定适当的措施（本书的解读）", F["euco_122"][0])
    has("euco_122", "exceptional, temporary and duly justified")
    has("euco_rl", "technical and legal aspects")
    n = F["euco_90"]
    said("给乌克兰 2026—2027 年 900 亿欧元的贷款", n[1], n[2], 10 * n[0])
    has("euco_90", "EU budget headroom"), has("euco_repay", "only once reparations are received")
    has("euco_czech", "Czech Republic, Hungary and Slovakia")
    u = F["euco_25"]
    said("另一段更长的文本（EUCO 26/25）得到 25 位国家元首或政府首脑的坚定支持", u[0], u[1], u[2])
    said("这 25 位首脑在文本里重申", u[2])
    said("按这段文本，900 亿欧元的贷款", 10 * n[0])
    a = F["era_date"]
    said("2024 年 10 月 25 日，七国集团的领导人说，他们已就怎样给乌克兰约 500 亿美元的特别收入加速贷款（ERA）达成共识", a[1],
         month("era_date", "October"), a[0], 10 * F["era_50"][0])
    has("era_repaid", "extraordinary revenues stemming from the immobilization")
    j = F["jy2744_date"]
    assert F["jy2744_20"][1] == F["era_50"][0]
    said("2024 年 12 月 10 日，美国财政部宣布拨付其中的 200 亿美元", j[1], month("jy2744_date", "December"), j[0],
         10 * F["jy2744_20"][0])


def giveup(F, Y, Q):
    said("\\begin{case}{厄瓜多尔 · 1999—2000 · 换成美元}", 1999, F["bce_mahuad"][1])
    said("按中央银行 2010 年的回顾", Y["dol_banks"])
    assert "Memoria Anual 2000" in version("bce00_76") and Y["bce_1999"] == 2000
    said("按中央银行 2000 年的年报", Y["bce_1999"])
    b = F["dol_banks"]
    said("1998 年下半年到 1999 年头几个月，一些银行进入了整顿与重组", b[0], b[1])
    has("dol_agdpay", "Bonos AGD"), has("dol_agd", "emisión inorgánica")
    has("dol_holiday", "feriado bancario", "la mitad de los depósitos")
    said("1999 年里，中央银行的货币管理服从于金融的目标", F["dol_subord"][0])
    x = F["bce_1999"]
    said("1999 年经济实际收缩 7.3\\%", x[4], x[0])
    said("通胀从 1998 年 12 月的 43.4\\% 升到 1999 年 12 月的 60.7\\%", x[2], 12, x[1], x[4], 12, x[3])
    has("bce_1999", "diciembre de 1998", "diciembre de 1999")
    m = F["bce_mahuad"]
    said("2000 年 1 月 10 日，总统马瓦德（Jamil Mahuad，1949 年生）宣布采用美元化", m[1], month("bce_mahuad", "enero"), m[0],
         F["loc_mahuad_src"][1])
    said("中央银行按 1 美元合 25,000 苏克雷的价格", 1, F["bce_25000"][0])
    l_ = F["bce_ley"]
    said("3 月 13 日，国会通过《厄瓜多尔经济转型法》（2000 年第 4 号法），把这个比价定为固定、不可更改",
         month("bce_ley", "marzo"), l_[0], l_[2], l_[3])
    assert F["bce_fija"][0] == F["bce_25000"][0] and l_[1] == m[1]
    has("bce_fija", "fija e inalterable")
    c = F["bce_coins"]
    assert c[1] == m[1] and c[2] == F["bce_25000"][0]
    said("9 月 13 日，按这个比价折算的美元辅币开始流通", month("bce_coins", "septiembre"), c[0])
    has("bce_emit", "eliminado la facultad"), has("bce_lolr", "prestamista de última instancia", "operaciones de mercado abierto")
    h = F["dol_100mil"]
    said("1999 年在银行存了 10 万苏克雷的人，2000 年只剩 4 美元的存款", h[1], h[0] / 10, h[3], h[2])
    said("欠了 10 万苏克雷的人，债也只剩 4 美元", h[0] / 10, h[2])       # the row is to be extended: "un agente tenedor de una deuda"
    has("dol_100mil", "100 mil sucres"), has("dol_cost", "señoreaje"), has("dol_liquidity", "elevado costo")
    assert "of the 1990s" in note("dol_398")
    said("1990 年代的年通胀平均 39.8\\%", 1990, F["dol_398"][0])
    said("1990 年以来的二十年里，年通胀以 2000 年为最高，是 91\\%", 1990, F["dol_91"][0], F["dol_91"][1])
    said("通胀在美元化以后第 8 个月才见顶", F["dol_108"][2])
    has("dol_91", "el nivel más elevado")
    q = F["dol_108"]
    assert q[2] == 8
    said("按月同比，2000 年 9 月到了 108\\%，是 1940 年有记录以来最高", q[1], month("dol_108", "septiembre"), q[0], q[3])
    w = F["dol_16"]
    said("到 2004 年 9 月，降到 1.6\\%", w[0], month("dol_16", "septiembre"), w[1])
    z = F["dol_153"]
    assert z[2] < F["dol_398"][0] / 2
    said("2000—2009 年的年通胀平均 15.3\\%，不到前十年的一半", z[0], z[1], z[2])
    has("dol_153", "menos de la mitad de la década anterior")
    # the CFA franc
    said("西非与中非有 14 个国家用 CFA 法郎", F["cfa_14"][0])
    has("cfa_uemoa", "BCEAO"), has("cfa_cemac", "Banque des Etats de l’Afrique C")
    b = F["cfa_born"]
    said("CFA 法郎生于 1945 年 12 月 26 日", b[1], month("cfa_born", "décembre"), b[0])
    has("cfa_born", "Bretton Woods", "première déclaration de parité"), has("cfa_colonies", "Colonies Françaises d’Afrique")
    p45, p48, p60, p94, p99 = (F[k] for k in ("cfa_p1945", "cfa_p1948", "cfa_p1960", "cfa_p1994", "cfa_p1999"))
    assert p45[2] == p48[2] == p60[2] == p94[2] == 1
    said("1945 年，1 CFA 法郎合 1.70 法国法郎；1948 年 10 月法郎贬值以后，合 2.00 法郎", p45[1], p45[2], p45[3], p48[1],
         month("cfa_p1948", "octobre"), p48[3])
    said("1960 年法国改用新法郎，1 CFA 法郎合 0.02 新法郎", p60[1], p60[2], p60[3])
    said("按这张表，新法郎与旧法郎之比是 100 比 1，这只是换了记账的单位（本书的计算）", p48[3] / p60[3], 1)
    said("1994 年 1 月 12 日，CFA 法郎贬值，1 CFA 法郎只合 0.01 法郎", p94[1], month("cfa_p1994", "janvier"), p94[0], p94[2],
         p94[3])
    said("1999 年 1 月 1 日，它按固定的比价改钉欧元", p99[1], month("cfa_p1999", "janvier"), p99[0])
    has("cfa_conv", "garantie en franc français par le Trésor Français")
    r = F["ref_date"]
    assert dt.date(int(r[1]), 12, int(r[0])).weekday() == 5
    has("ref_date", "samedi", "Abidjan")
    said("2019 年 12 月 21 日是星期六，西非经济货币联盟国家元首会议的主席在阿比让代表各国宣布改革", r[1],
         month("ref_date", "décembre"), r[0])
    has("ref_who", "Conférence des Chefs d’Etat"), has("ref_eight", "huit pays membres")
    has("ref_eco", "en ECO"), has("ref_reserves", "fermeture du compte d’opérations")
    has("ref_withdraw", "retrait de tous les représentants Français"), has("ref_keep", "taux de change fixe")
    has("ref_guar", "convertibilité illimitée")
    # Bulgaria
    c = F["bg_cb"]
    said("按欧洲央行 2025 年 6 月的趋同报告，保加利亚国民银行 1997 年 7 月 1 日实行货币局", Y["bg_cb"], 6, c[1],
         month("bg_cb", "July"), c[0])
    d = F["bg_dm"]
    said("1999 年 1 月 1 日起钉住欧元", d[1], month("bg_dm", "January"), d[0])
    has("bg_dm", "at par to the Deutsche Mark")
    conv = told("ch60_euro", "1 欧元合 1.95583 马克")
    assert d[2] == conv[1]
    say("比价就是\\chref{ch:euro}讲过的马克并入欧元的换算率（本书的核对）")
    has("bg_exchange", "on demand", "fixed rate"), has("bg_disc", "fiscal discipline")
    has("bg_prudent", "prudent fiscal policy")
    e = F["bg_euro"]
    said("2026 年 1 月 1 日，保加利亚改用欧元，成为欧元区第 21 个成员", e[1], month("bg_euro", "January"), e[0],
         F["bg_21"][0])
    has("bg_seat", "seat on the Governing Council")
    # the compare box
    said("{美元化（厄瓜多尔，2000 年起）}{货币局（保加利亚，1997—2025 年）}", m[1], c[1], e[1] - 1)
    said("\\cmprow{开始}{2000 年 1 月宣布，3 月立法", m[1], 1, 3)
    said("{1997 年 7 月 1 日", c[1], 7, c[0])
    said("列弗，先钉住马克，1999 年起钉住欧元", d[1])
    said("\\cmprow{比价}{1 美元合 25,000 苏克雷，固定、不可更改", 1, F["bce_25000"][0])
    said("{1 欧元合 1.95583 列弗，央行随时兑换", 1, d[2])
    said("\\cmprow{后来}{月同比通胀 2000 年 9 月 108\\%，2004 年 9 月 1.6\\%", q[1], 9, q[0], w[0], 9, w[1])
    said("{2026 年 1 月 1 日改用欧元，行长进入管理委员会", e[1], 1, e[0])


def evidence(F, Y, Q):
    assert "June 2025" in version("ire2506_76") and "June 2026" in version("ire2606_76")
    said("欧洲央行每年 6 月发表《欧元的国际地位》", 6)
    e = F["e25_90"]
    said("它在 2025 年说", Y["e25_90"])      # the row e25_90 is to be extended: "medium-term investment decisions"
    said("2024 年年中，接受调查的中央银行里将近 90\\% 回答，制裁没有影响它们管理储备的决定", e[0], e[1])
    has("e25_90", "mid-2024", "nearly 90%"), has("e25_resilient", "generally resilient")
    said("与西方在地缘政治上不一致的国家，持有量只比入侵前少了 5\\%", F["e25_5"][0])
    has("e25_5", "not geopolitically aligned with the West", "rule of law")
    has("e26_nochange", "made no changes in the currencies")
    t = F["e26_tariffs"]
    said("2025 年年中，说美国的关税影响了储备配置的储备管理者不到 10\\%", t[1], t[0])
    has("e26_tariffs", "Fewer than 10%", "mid-2025"), has("e26_china", "continued to accumulate US dollars")
    s = F["e26_70"]
    assert s[2] == s[0]
    said("2026 年 4 月初发表的一项调查里，70\\% 的中央银行把地缘政治列为它们当年面临的最大风险", s[0],
         month("e26_70", "April"), s[1])
    has("e26_mideast", "Middle East"), has("e26_sold", "sold gold and US Treasuries")
    said("欧洲央行 2025 年的报告里有一个专栏，由 Brüggen、Habib、Gomis 与 Vallin 执笔", Y["e25_by"])
    has("e25_by", "Anja Brüggen, Maurizio Michael Habib, Roger Gomis and Alessandro Vallin")
    w = F["e25_wgc"]
    said("他们引了世界黄金协会 2024 年 2 月到 4 月对近 60 家中央银行的调查", w[1], month("e25_wgc", "February"),
         month("e25_wgc", "April"), w[0])
    has("e25_hedge", "portfolio diversifier"), has("e25_onefour", "One out of four")
    said("他们引 Arslanalp、Eichengreen 与 Simpson-Bell 2023 年的研究说", F["e25_aes"][0])
    has("e25_aes", "Arslanalp, S., Eichengreen, B. and Simpson-Bell, C."), has("e25_sanctions", "share of central bank reserves held in gold")
    said("1999 年以来黄金份额年度升幅最大的十次里，有五次的当事国在当年或前一年受到制裁", F["e25_five"][0])
    has("e25_five", "five of the ten largest", "the same year or the previous year")
    said("俄罗斯 2014 年入侵克里米亚", F["e25_russia"][0])
    has("e25_russia", "de-dollarisation")
    r = F["rmb_706"]
    said("按中国人民银行的《2026 年人民币国际化报告》，2025 年银行代客办理的人民币跨境收付合计 70.6 万亿元，比上年增长 10.1\\%",
         Y["rmb_706"], r[0], r[1], r[2])
    g = F["rmb_goods"]
    said("其中货物贸易的人民币跨境收付是 13.7 万亿元，占本外币跨境收付总额的 28.7\\%", g[1], g[3])
    said("这个比例比 2024 年高 1.5 个百分点", g[4], g[5])
    has("rmb_rank", "第一大结算货币", "第二大贸易融资货币", "第三大支付货币", "第五大外汇交易货币")
    c = F["rmb_cofer"]
    r = F["fed_res58"]
    said("储备里的人民币仍少，2024 年只占各国披露的官方外汇储备的 2\\%", r[1], r[5])
    said("2026 年一季度末，报送国持有的人民币储备是 2,601 亿美元", c[0], c[1])
    has("rmb_cofer", "COFER"), has("rmb_swapdef", "到期后双方换回本币")
    s9 = F["rmb_swap09"]
    said("2009 年 1 月，它与香港金融管理局签了第一份双边本币互换协议", s9[0], s9[1])
    s32 = F["rmb_swap32"]
    said("到 2026 年 6 月末，有效的协议有 32 份，总额约 4.5 万亿元", s32[0], s32[1], s32[2], s32[3])
    assert F["rmb_used"][:2] == [2026, 6]
    said("境外央行动用的未到期余额是 1,327.8 亿元", F["rmb_used"][2])
    rp = F["rmb_repo"]
    said("2026 年 6 月，人民银行又设了境外央行回购工具", rp[0], rp[1])
    has("rmb_repo", "主权财富基金", "国债")
    # the compare box
    said("{2008—2009 年开了临时互换，一部分 2013 年改为常设", *F["fed_standing"])
    said("{2009 年 1 月与香港金融管理局签第一份协议", s9[0], s9[1])
    said("{两次危机里未偿余额最高 5,850 亿美元与 4,500 亿美元", 10 * F["fed_swaps"][0], 10 * F["fed_swaps"][1])
    said("{32 份有效协议约 4.5 万亿元，境外央行动用的余额 1,327.8 亿元", s32[2], s32[3], F["rmb_used"][2])
    said("{FIMA 回购便利，2021 年常设，每家上限 600 亿美元", F["fed_fima"][0], 10 * F["fima21_rate"][1])
    said("{境外央行回购工具，2026 年 6 月设立", rp[0], rp[1])
    said("人民银行的网 2026 年 6 月末动用的余额是 1,327.8 亿元人民币（本书的概括）", F["rmb_used"][0], F["rmb_used"][1],
         F["rmb_used"][2])


def debate(F, Y, Q):
    has("fed_near", "Near-term challenges"), has("fed_one", "only one instance")
    has("fed_commentators", "geopolitical adversaries fear exposure"), has("fed_nodecline", "not seen a notable decline")
    f = F["fed_2022"]
    said("美元的份额 2022 年是 58\\%，此后基本没变", f[0], f[1])
    has("fed_2022", "basically unchanged since 2022")
    assert "Weiss (2022)" in note("fed_weiss22") and "Weiss (2025)" in note("fed_weiss25")
    said("他们引 Weiss 2022 年的研究说，外国政府持有的安全的美国资产，约四分之三", 2022)
    has("fed_weiss22", "about three-quarters", "military ties"), has("fed_allies", "close U.S. allies")
    has("fed_noalt", "attractive alternatives"), has("fed_absent", "large-scale, lasting disruptions")
    has("fed_remain", "foreseeable future")
    said("潘功胜（1963 年生）是中国人民银行行长", F["pan_bio"][0])
    has("pan_title", "中国人民银行行长潘功胜", "陆家嘴论坛", "关于全球金融治理的若干思考")
    p = F["pan_date"]
    assert F["pan_title"][0] == p[0]
    said("2025 年 6 月 18 日，他在陆家嘴论坛上讲全球金融治理", p[0], p[1], p[2])
    has("pan_public", "全球公共品", "与生俱来"), has("pan_1", "更多考虑自身利益"), has("pan_2", "向全球溢出")
    has("pan_3", "工具化、武器化"), has("pan_geo", "地缘政治层面"), has("pan_dir1", "良性竞争")
    has("pan_future", "相互制衡"), has("pan_sdr", "特别提款权"), has("pan_zhou", "前行长")
    said("按潘功胜的说法，人民银行的前任行长周小川（生卒年未详）2009 年就提出过这个问题", F["pan_zhou"][0])
    assert "周小川" in Q["pan_zhou"]
    has("fed_longer", "over a longer horizon")
    g = F["fed_gold"]
    said("黄金在官方储备里的份额，从 2015 年不到 10\\% 升到他们写作时的 23\\% 以上", g[1], g[0], g[2])
    said("这主要是因为金价涨了 200\\% 以上，实物数量只增加了不到 10\\%", F["fed_goldprice"][0], F["fed_goldqty"][0])
    said("他们引 Weiss 2025 年的研究说，增持黄金一般不伴随美元储备的减少，中国、俄罗斯与土耳其除外", 2025)
    has("fed_weiss25", "except for China, Russia, and Turkey")
    has("pan_history", "二战后，美元确立主导地位并延续至今")
    h = F["pan_history"]
    said("在他列的历史里，17 世纪是荷兰盾，18 世纪末到 20 世纪上半叶是英镑", h[0], h[1], h[2])
    e = F["pan_euro20"]
    said("他还说，1999 年诞生的欧元，如今约占全球外汇储备的 20\\%，排在美元之后", e[0], e[1])
    has("pan_duty", "强化国内财政纪律和金融监管")
    has("bkm_critics", "“exorbitant privilege”"), has("bkm_spectrum", "“spectrum of monetary sovereignty”")
    has("bkm_bind", "likely to bind"), has("bkm_useful", "adds little"), has("bkm_hardly", "binding external constraints")
    has("wray_notapply", "does not apply"), has("wray_wrong", "quite different")
    has("bkm_partly", "partly acknowledge"), has("bkm_sympathetic", "sympathetic"), has("wray_true", "It is true")
    has("wray_less", "examined less frequently"), has("wray_float", "not the first or even the most important step")
    has("wray_china", "managed currency regime"), has("wray_eventually", "must and will eventually float")
    has("wray_surplus", "export surplus disappears")


def sources_box(F, Y, Q):
    plan = (ROOT / "docs" / "PLAN.md").read_text(encoding="utf-8")
    assert "Gourinchas & Rey (2007)；Eichengreen (2011)《过度特权》" in plan and "Gopinath 等 (2020)" in plan
    said("Gourinchas 与 Rey 2007 年的论文、Eichengreen 2011 年的书《过度特权》与 Gopinath 等人 2020 年的论文", 2007, 2011, 2020)
    said("过度特权与过度义务据 Gourinchas、Rey 与 Govillot 2010 年的讨论稿", Y["grg_privilege"])
    assert "'Do not reprint or reproduce without permission'" in meta()["license"]
    said("它的第 1 页印着未经许可不得转载", 1)
    said("Weiss 2022 年与 2025 年的研究，本书没有读", 2022, 2025)
    said("Arslanalp、Eichengreen 与 Simpson-Bell 2023 年的研究，世界黄金协会 2024 年的调查，以及欧洲央行 2025 年与 2026 年引的储备"
         "管理者调查", F["e25_aes"][0], F["e25_wgc"][1], Y["e25_90"], Y["e26_70"])
    assert "'two-thirds' hyphenated at the end of a line" in meta()["notes"]
    said("欧洲央行说的 820 亿美元，没有写是哪两周之间的变化", 10 * F["e26_custody"][0])
    c = treasury()
    k = list(c.index).index("2026-03-25")
    assert c.index[k + 1] == "2026-04-01" and c.index[k - 4] == "2026-02-25"        # the last Wednesdays of the months
    said("按联邦储备委员会的周数据，2 月 25 日到 3 月 25 日少了约 815 亿美元（本书的计算）", 2, 25, 3, 25,
         (c["2026-02-25"] - c["2026-03-25"]) / 100)
    lower = c.iloc[:k][c.iloc[:k] <= c.iloc[k]]
    assert lower.index[-1].startswith("2012") and round(c.iloc[k] / 1e6, 1) == F["e26_custody"][1]   # as the ECB says
    n = F["bea_next"]
    said("经济分析局 2026 年二季度的数，下一次发布在 2026 年 12 月 18 日，可能会修订", 2026, n[1],
         month("bea_next", "December"), n[0])
    said("国际清算银行的人民币份额是 8.6\\%，欧洲央行写作将近 9\\%", share("CNY", 2025), F["e26_rmb9"][0])
    has("e26_rmb9", "almost 9%")
    s = F["loc_mahuad_src"]
    said("来源注里写着他 1949 年 7 月 29 日生于洛哈，是厄瓜多尔总统", s[1], month("loc_mahuad_src", "July"), s[0])
    has("loc_mahuad_src", "Loja", "president of Ecuador"), has("loc_mahuad", "Mahuad, Jamil")
    has("bce_mahuad", "Presidente de la República Jamil Mahuad")
    say("那条记录的标目没有写生卒年", "潘功胜的生年据中国人民银行网站上行领导的页面",
        "西班牙文、法文与英文的史料，正文里的中文都是本书的翻译")


def legacy(F, Y, Q):
    said("2022 年以后又多了一条", 2022)
    said("欧盟境内被冻结的俄罗斯资产约 2,100 亿欧元，到 2025 年底仍未解冻，欧盟另借 900 亿欧元给乌克兰（本书的概括）",
         10 * F["rl_210"][0], F["euco_date"][1], 10 * F["euco_90"][0])
    said("七国集团约 500 亿美元的贷款，靠冻结的俄罗斯主权资产带来的收益偿还", 10 * F["era_50"][0])
    said("2025 年 4 月，美元仍出现在 89.1\\% 的外汇成交里", 2025, 4, share("USD", 2025))
    c = treasury()
    v, pre = c.iloc[-1], c["2022-02-23"]
    said("2026 年 12 月 9 日是 2.52 万亿美元，比冻结前少了 17\\%（本书的计算）", 2026, 12, 9, v / 1e6, 100 * (1 - v / pre))
    said("约 99\\% 的稳定币市值与美元挂钩", F["fed_stable"][0])
    has("fed_stable", "stable coin market capitalization")
    say("比特币、稳定币与央行数字货币，是\\chref{ch:digitalmoney}的题目")


def takeaways(F, Y, Q):
    said("\\item 按 Bonizzi、Kaltenbrunner 与 Michell（2019）", Y["bkm_hier"])
    said("\\item 按 Gourinchas、Rey 与 Govillot（2010）", Y["grg_privilege"])
    said("\\item 2022 年 2 月，美国与欧盟冻结了俄罗斯中央银行的资产；欧盟境内被冻结的俄罗斯资产约有 2,100 亿欧元", 2022, 2,
         10 * F["rl_210"][0])
    said("\\item 美元化（厄瓜多尔 2000 年起）、货币局（保加利亚 1997—2025 年）", F["bce_mahuad"][1], F["bg_cb"][1],
         F["bg_euro"][1] - 1)
    said("\\item 按 Bertaut 等人的统计，美元在储备里的份额 2022 年以后大体没变；2025 年，美元仍出现在 89.1\\% 的外汇成交里",
         2022, 2025, share("USD", 2025))
    said("\\item 按\\exref{ex:hierarchy-income}，美国 2026 年二季度的收益率之差比门槛小多少？", 2026)
    said("\\item 按\\exref{ex:hierarchy-cfa}，CFA 法郎 1994 年贬值以后，一件 100 法郎的进口货要多少 CFA 法郎？", 1994, 100)
    x = income()
    said("\\item 约 0.09 个百分点：差是 1.08，门槛是 1.17（本书的计算）", x["thr"] - x["gap"], x["gap"], x["thr"])
    p60, p94 = F["cfa_p1960"][3], F["cfa_p1994"][3]
    said("\\item $100/0.01=10000$，比贬值以前的 5,000 多一倍（本书的计算）", 100, p94, 100 / p94, 100 / p60)


def ending(F, Y, Q):
    said("2022 年的冻结说明", 2022)
    say("稳定币把美元带到了新的网络上，会怎样改变这个等级（本书的解读）？")


def headings(F, Y, Q):
    for s in ("当时的世界", "货币的等级", "过度特权与过度义务", "冻结", "放弃本币", "去美元化的证据", "争论", "今天还剩什么"):
        say(f"\\section{{{s}}}")
    say("\\subsubsection{冻结以后，美元在衰落吗}", "\\subsubsection{现代货币理论适用于发展中国家吗}")


# ---------------------------------------------------------------------------------------------------
# 6. The figures (figsrc/fig_ch76.py imports these)
def fx_panel() -> dict:
    """fig:hi_fx: the share (%) of the turnover in which each currency is on one side, the Triennial Surveys of April
    2001-2025: (a) USD, EUR, JPY; (b) CNY, RUB."""
    p = fx()
    yrs = list(p.index)
    return {"years": np.array(yrs), **{c: np.array([share(c, y) for y in yrs]) for c in ("USD", "EUR", "JPY", "CNY",
                                                                                          "RUB")}}


def custody_panel() -> dict:
    """fig:hi_custody: marketable Treasuries in custody for foreign official and international accounts, trillions of
    dollars, every Wednesday from 4 July 2007 to 9 December 2026; the peak; the dotted line at 28 February 2022."""
    c = treasury()
    return {"days": list(c.index), "tn": c.to_numpy() / 1e6, "peak": c.idxmax(), "event": "2022-02-28"}


def day_value(d: str) -> float:
    """'2022-09-23' -> a fractional year."""
    x = dt.date.fromisoformat(d)
    start = dt.date(x.year, 1, 1)
    return x.year + (x - start).days / (dt.date(x.year + 1, 1, 1) - start).days


def figures_data() -> None:
    a = fx_panel()
    assert len(a["years"]) == 9 and round(a["USD"][-1], 1) == 89.1 and round(a["EUR"][-1], 1) == 28.5
    assert round(a["CNY"][-1], 1) == 8.6 and a["RUB"][-1] < 0.1
    b = custody_panel()
    assert len(b["days"]) == 1015 and b["peak"] == "2021-03-10" and round(b["tn"].max(), 2) == 3.14
    print("ok the data of the figures")


# ---------------------------------------------------------------------------------------------------
# 7. The book
# what other chapters tell: (words of this chapter, chapter where it is told, words there)
EVENTS = [(GUIDE, "ch75_fiscaldominance", GUIDE),
          ("储备资产的定义：随时可供货币当局使用、并受其控制的对外资产", "ch05_external",
           "储备资产是那些随时可供货币当局使用、并受其控制的对外资产"),
          ("储备资产必须以最无条件的形式随时可用", "ch05_external", "储备资产还必须以最无条件的形式随时可用"),
          ("初次收入是跨国的工资、利息、股息与利润", "ch05_external", "\\textbf{初次收入}（跨国的工资、利息、股息与利润）"),
          ("斯里兰卡 2022 年那笔附有条件、全年动用不了的互换，很难说是储备", "ch05_external",
           "附有条件、全年动用不了的 14.33 亿美元互换，很难说是储备"),
          ("雅典的钱出了边境仍是好银子，所以白银本身成了雅典的出口货", "ch07_greekroman",
           "雅典的钱出了边境仍是好银子，所以白银本身成了雅典的出口货"),
          ("色诺芬（Xenophon，公元前 431—前 354 年）", "ch07_greekroman", "色诺芬（Xenophon，公元前 431—前 354 年）"),
          ("在法令管不到的地方，钱按所含的金属作价", "ch09_india", "在法令管不到的地方，钱按所含的金属作价"),
          ("克纳普（Georg Friedrich Knapp，1842—1926）说需要另外采取措施的总是商业上较弱的国家", "ch23_goldstandard",
           "克纳普说需要另外采取措施的总是商业上较弱的国家"),
          ("克纳普（Georg Friedrich Knapp，1842—1926）", "ch23_goldstandard", "克纳普（Georg Friedrich Knapp，1842—1926）"),
          ("凯恩斯（John Maynard Keynes，1883—1946）说，把一部分准备存在国际货币市场上，是一切自己不是国际银行家的国家的办法",
           "ch24_periphery", "凯恩斯说，把一部分准备存在国际货币市场上，是一切自己不是国际银行家的国家的办法"),
          ("凯恩斯（John Maynard Keynes，1883—1946）", "ch24_periphery", "凯恩斯（John Maynard Keynes，1883—1946）"),
          ("中央银行的负债在最上面，银行存款在它下面", "ch04_money", "中央银行的负债在最上面，银行存款在它下面"),
          ("本币不能用来向外国借款，甚至在国内也不能用来借长期的钱", "ch05_external",
           "本币不能用来向外国借款，甚至在国内也不能用来借长期的钱"),
          ("清代的纳税人收入是铜钱，负担的却是银两", "ch17_tokugawa", "清代的纳税人收入是铜钱，负担的却是银两"),
          ("澳大利亚，它没有原罪，约 44\\% 的外债以本币计价", "ch61_emcrises", "澳大利亚没有原罪，约 44\\% 的外债以本币计价"),
          ("Reinhart 与 Rogoff 的 64 个国家里，国内债务占公共债务的将近三分之二", "ch01_intro",
           "Reinhart 与 Rogoff 的 64 个国家里，国内债务占公共债务的将近三分之二"),
          ("\\chref{ch:minsky}讲过现代货币理论", "ch63_minsky", "\\textbf{现代货币理论}（Modern Money Theory，MMT；本书的概括）"),
          ("吉斯卡尔·德斯坦（Valéry Giscard d'Estaing，1926—2020）1965 年创造的", "ch36_brettonwoods",
           "吉斯卡尔·德斯坦（Valéry Giscard d'Estaing，1926—2020）1965 年创造了"),
          ("那里叫它过高特权", "ch05_external", "这种不对称常被叫作“过高特权”"),
          ("Curcuru、Dvorak 与 Warnock 发现证券投资的收益差接近于零", "ch05_external", "发现证券投资的收益差“接近于零"),
          ("1999—2023 年，美国的初次收入每年都是顺差，到 2024 年才变成逆差", "ch05_external", "到 2024 年，初次收入才变成逆差"),
          ("2025 年的逆差是 476 亿美元", "ch05_external", "2025 年的逆差是 476 亿美元"),
          ("美联储把与几家中央银行的互换额度提高到能满足任何数量的需要", "ch64_gfc",
           "美联储为此把与它们的互换额度提高到能满足任何数量的需要"),
          ("冰岛的银行欠的多是外币", "ch64_gfc", "冰岛的银行欠的多是外币"),
          ("2008 年春天，只有丹麦、挪威与瑞典的中央银行愿意与它签货币互换", "ch64_gfc",
           "2008 年春天，只有丹麦、挪威与瑞典的中央银行愿意与它签货币互换"),
          ("中央银行能无限借出的，只是自己发行的货币", "ch64_gfc", "中央银行能无限借出的，只是自己发行的货币"),
          ("明朝的货币供给取决于海外银矿与马尼拉的贸易，货币条件由别人决定", "ch13_silver",
           "明朝的货币供给取决于海外银矿与马尼拉的贸易"),
          ("货币条件由别人决定", "ch13_silver", "货币条件由别人决定"),
          ("西非的殖民政府最终用西非镑这样的新货币取代了贝币", "ch14_africa", "殖民政府最终用西非镑这样的新货币取代了它"),
          ("最优货币区的标准：冲击各不相同、人又不流动的地区，留着自己的汇率更好", "ch37_mundell",
           "冲击各不相同、人又不流动的地区，留着自己的汇率更好"),
          ("\\chref{ch:emcrises}讲过香港的货币局，货币基础全部由外汇储备支持", "ch61_emcrises", "这是一种货币局制度"),
          ("货币基础全部由外汇储备支持", "ch61_emcrises", "货币基础全部由外汇储备支持"),
          ("1 欧元合 6.55957 法郎", "ch60_euro", "1 欧元合 1.95583 马克、1936.27 里拉、166.386 比塞塔与 6.55957 法郎"),
          ("比价就是\\chref{ch:euro}讲过的马克并入欧元的换算率", "ch60_euro", "1 欧元合 1.95583 马克"),
          ("一个重要的分别在于国债用不用本国央行发行的货币偿付", "ch69_eurocrisis", "一个重要的分别在于国债用不用本国央行发行的货币偿付"),
          ("特别提款权是国际货币基金组织分配给成员国的一种储备资产", "ch05_external", "国际货币基金组织分配给成员国的一种储备资产"),
          (NEXT, "ch77_digitalmoney", "\\guidequestion{" + NEXT + "}")]
# the chapters this chapter names, with their files
LATER = {"ch:external": "ch05_external", "ch:emcrises": "ch61_emcrises", "ch:greekroman": "ch07_greekroman",
         "ch:india": "ch09_india", "ch:goldstandard": "ch23_goldstandard", "ch:periphery": "ch24_periphery",
         "ch:money": "ch04_money", "ch:tokugawa": "ch17_tokugawa", "ch:intro": "ch01_intro", "ch:minsky": "ch63_minsky",
         "ch:brettonwoods": "ch36_brettonwoods", "ch:gfc": "ch64_gfc", "ch:silver": "ch13_silver",
         "ch:africa": "ch14_africa", "ch:mundell": "ch37_mundell", "ch:euro": "ch60_euro",
         "ch:eurocrisis": "ch69_eurocrisis", "ch:digitalmoney": "ch77_digitalmoney"}
# the chapters that point here
POINTERS = ("ch01_intro", "ch04_money", "ch05_external", "ch07_greekroman", "ch09_india", "ch13_silver", "ch14_africa",
            "ch17_tokugawa", "ch23_goldstandard", "ch24_periphery", "ch36_brettonwoods", "ch37_mundell",
            "ch61_emcrises", "ch64_gfc", "ch75_fiscaldominance", "ch77_digitalmoney", "parts")
# the persons of this chapter with their dates: their first mention (as a person) gives them
PERSONS = (("色诺芬", "色诺芬（Xenophon，公元前 431—前 354 年）"), ("克纳普", "克纳普（Georg Friedrich Knapp，1842—1926）"),
           ("凯恩斯", "凯恩斯（John Maynard Keynes，1883—1946）"),
           ("吉斯卡尔·德斯坦", "吉斯卡尔·德斯坦（Valéry Giscard d'Estaing，1926—2020）"),
           ("马瓦德", "马瓦德（Jamil Mahuad，1949 年生）"), ("潘功胜", "潘功胜（1963 年生）"),
           ("周小川", "周小川（生卒年未详）"))


def book(F, Q):
    """Life dates and what other chapters tell."""
    t = tex_text()
    for here, ch, there_ in EVENTS:
        assert here in t, here
        assert there_ in chapter(ch), (ch, there_)
    assert chapter("ch75_fiscaldominance").rstrip().endswith(GUIDE)
    named = set(re.findall(r"\\chref\{(ch:[^}]+)\}", t)) | set(re.findall(r"\\nameref\{(ch:[^}]+)\}", t))
    assert named == set(LATER), sorted(named ^ set(LATER))
    for label, ch in LATER.items():
        assert f"\\label{{{label}}}" in (ROOT / "zh" / f"{ch}.tex").read_text(encoding="utf-8"), (label, ch)
    for ch in POINTERS:
        assert re.search(r"\\(?:chref|ref|nameref)\{ch:hierarchy\}", chapter(ch)), ch
    body = t[t.index("\\end{chapterguide}"):]
    for name, words in PERSONS:
        assert body.count(words) == 1, name
        assert body.index(name) == body.index(words), name             # the first mention gives the dates
    assert F["loc_mahuad_src"][1] == 1949 and F["pan_bio"][0] == 1963
    # the Latin-script authors carry no dates
    for name in ("Bertaut", "Beschwitz", "Curcuru", "Bonizzi", "Kaltenbrunner", "Michell", "Wray", "Gourinchas", "Rey",
                 "Govillot", "Forbes", "Weiss", "Brüggen", "Habib", "Gomis", "Vallin", "Arslanalp", "Eichengreen",
                 "Simpson-Bell", "Reinhart", "Rogoff", "Gopinath", "Dvorak", "Warnock"):
        assert not re.search(name + r"（[^）]*(?:年生|\d{4}—\d{4}|生卒年)", t), name
    print(f"ok {len(EVENTS)} statements of other chapters, {len(LATER)} other chapters named, {len(POINTERS)} chapters "
          f"point here, {len(PERSONS)} persons first named with their dates")


# the bibliography item of each document of the snapshot
ITEM_OF = {"js0226_76": "js2022", "jy0612_76": "ust2022", "era_76": "era2024", "jy2744_76": "era2024",
           "ecrl_76": "ec2025rl", "euco1218_76": "euco2025", "fed25_76": "bertaut2025", "fed131031_76": "frbswap76",
           "fed200319_76": "frbswap76", "fed200331_76": "frbswap76", "fed210728_76": "frbswap76",
           "ire2606_76": "ecbire2026", "ire2506_76": "ecbire2025", "bkm19_76": "bonizzi2019", "wray19_76": "wray2019",
           "pan25_76": "pan2025", "panbio_76": "pan2025", "rmb26_76": "pbcrmb2026", "grg10_76": "gourinchas2010",
           "bce00_76": "bce2000", "dol10_76": "bce2010", "bceaoref_76": "bceao2019", "bceaohist_76": "bceao2019",
           "ecbcr25_76": "ecbbg76", "ecbbg_76": "ecbbg76", "beaq2_76": "bea2026q2", "beahist_76": "bea2026q2",
           "loc_mahuad76": "loc76"}
DATA_ITEMS = {"bis2026fx", "frbh41custody"}
# the works of other chapters' blocks this chapter cites (Chapter 36's paper; Chapter 5's release of the BEA)
OTHERS = {"gourinchas2010", "bea2026q2"}
OWN = (set(ITEM_OF.values()) - OTHERS) | DATA_ITEMS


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


def pages(src: str, which: int, kind: str = "p.") -> list[int]:
    """The printed (which=1) or PDF (which=2) pages of the rows of a PDF: the numbered pages (kind 'p.') or the pages of
    a summary (kind 'summary p.')."""
    ps = []
    for r in _own().itertuples():
        m_ = re.fullmatch(re.escape(kind) + r" (-?\d+) \(PDF p\. (\d+)\)", r.juan)
        if r.file == src and m_:
            ps.append(int(m_.group(which)))
    return ps


UNNUMBERED_NAMES = {("ecrl_76", 1): "不编页码的封面（PDF 第 1 页）", ("grg10_76", 3): "不编页码的摘要页（PDF 第 3 页）",
                    ("beahist_76", 1): "不编页码的一页表（PDF 第 1 页）"}


def page_list(src: str) -> str:
    """What the bibliography says of the pages of a document."""
    front = [UNNUMBERED_NAMES[(s_, p)] for s_, p in sorted(UNNUMBERED)
             if s_ == src and (_own()["juan"] == f"unnumbered (PDF p. {p})").where(_own()["file"] == src, False).any()]
    if src == "beahist_76":
        return front[0]
    head = "、".join(front) + ("与" if front else "")
    printed, pdf = pages(src, 1), pages(src, 2)
    off = OFFSETS[src]
    if src in SUMMARY:
        sp, spdf = pages(src, 1, "summary p."), pages(src, 2, "summary p.")
        head += f"概要第 {runs(sp)} 页（PDF 第 {runs(spdf)} 页）与正文"
    if off == 0:
        return f"{head}第 {runs(printed)} 页（印刷页码 = PDF 页码）"
    return f"{head}第 {runs(printed)} 页（PDF 第 {runs(pdf)} 页；印刷页码 = PDF 页码 {'+' if off >= 0 else '−'} {abs(off)}）"


@lru_cache(maxsize=None)
def block() -> tuple[str, dict[str, str], dict[str, str]]:
    """The bibliography block of Chapter 76, its items and all items of the bibliography."""
    bib = (ROOT / "references_zh.tex").read_text(encoding="utf-8")
    start = bib.index("% ---- 第 76 章")
    following = re.search(r"^% ---- 第 \d+ 章", bib[start + 1:], re.MULTILINE)
    end = start + 1 + following.start() if following else bib.index("\\end{thebibliography}")
    text = bib[start:end]
    assert bib.index("% ---- 第 75 章") < start
    items = {m_.group(1): m_.group(2) for m_ in re.finditer(r"\\bibitem\{([^}]+)\}(.*)", text)}
    allitems = {m_.group(1): m_.group(2) for m_ in re.finditer(r"\\bibitem\{([^}]+)\}(.*)", bib)}
    keys = re.findall(r"\\bibitem\{([^}]+)\}", bib)
    assert len(keys) == len(set(keys)), "a key is used twice"
    for k, body in items.items():
        assert not re.search(r"(?<!\\)%", body), k                     # a % in a URL must be written \%
    return text, items, allitems


def unescape(s: str) -> str:
    return re.sub(r"\\([$%&_#~])", r"\1", re.sub(r"\\url\{([^}]*)\}", r"\1", s)).replace("--", "-")


def witnesses(F, Q):
    """The licences and the bibliography block of the chapter."""
    m = meta()
    lic = m["license"]
    for words in ("in the public domain", "short phrases in Chinese translation only, otherwise paraphrased",
                  "The copies read are not committed", "No figure, chart or table of any source is reproduced",
                  "'Do not reprint or reproduce without permission'",
                  "the title-page footnote of the IMES paper, the affiliations and the comment address of the review's "
                  "papers, the media contacts of the Federal Reserve's and the ECB's releases and the contact block of "
                  "the European External Action Service's page are left out"):
        assert words in lic, words
    assert "@" not in str(m)
    for words in ("each PDF quotation was found on the one PDF page its juan column gives",
                  "'two-thirds' hyphenated at the end of a line", "gives the date of his fall wrongly and is not used",
                  "writes decimals with a comma (1,70; 655,957)", "writes thousands with a point (25.000)"):
        assert words in m["notes"], words
    text, items, allitems = block()
    assert FETCH in unescape(text)
    for words in ("hierarchy76\\_facts", "hierarchy76\\_fx", "hierarchy76\\_custody"):
        assert words in text, words
    assert f"共 {len(items)} 条" in text
    assert set(items) == OWN, sorted(set(items) ^ OWN)
    for key in OWN - {"loc76", "pan2025", "pbcrmb2026"} - DATA_ITEMS:
        assert "正文里的中文是本书的翻译" in items[key], key
    for key in ("pan2025", "pbcrmb2026"):                               # Chinese sources: a few words quoted
        assert "中文原文：正文只短引几个词，其余转述" in items[key], key
    for key in ("bonizzi2019", "wray2019"):
        assert "不随本书分发" in items[key] and "仍在版权期内" in items[key], key
    for key in ("js2022", "ust2022", "era2024", "bertaut2025", "frbswap76", "frbh41custody"):
        assert "公有领域" in items[key], key
    assert "不是国际清算银行的官方译文" in items["bis2026fx"]
    # every document is named by its URL and SHA-256
    for key, s in m["sources"].items():
        body = allitems[ITEM_OF[key]]
        assert unescape(s["url"]) in unescape(body), key
        assert s["sha256"] in body, key
    # the pages of each PDF, as the snapshot's rows have them
    for src in list(OFFSETS) + ["beahist_76"]:
        want = page_list(src)
        assert want in allitems[ITEM_OF[src]], (src, want)
    # the data items: their URLs and the SHA-256 of the downloads
    for snap, key, item in (("hierarchy76_fx", "bis_fx76", "bis2026fx"), ("hierarchy76_custody", "h41_64", "frbh41custody")):
        d = load_snapshot(snap)[1]["documents"][key]
        assert d["sha256"] in allitems[item] and unescape(d["url"]) in unescape(allitems[item]), item
        assert f"{snap.replace('_', chr(92) + '_')}.csv" in items[item] and "2026 年 12 月 17 日下载" in items[item], item
    # the other chapters' items say what this chapter uses
    for item in OTHERS:
        assert "第 76 章另用" in allitems[item], item
    cited = {k.strip() for c in re.findall(r"\\cite\{([^}]+)\}", tex_text()) for k in c.split(",")}
    assert cited <= set(allitems), sorted(cited - set(allitems))
    own = set(items)
    others = cited - own
    assert others == OTHERS, sorted(others ^ OTHERS)
    assert own <= cited, sorted(own - cited)
    print(f"ok {len(cited)} works cited, {len(items)} in the bibliography block of Chapter 76")


MARKERS = {"本书的解读": 28, "本书的计算": 11, "本书的概括": 31, "本书的设定": 1, "本书的核对": 3, "本书的推导": 4}
KEY_TERMS = (("冻结", "immobilization"), ("托管", "custody；本书的解读"), ("货币等级", "currency hierarchy"),
             ("过度特权", "exorbitant privilege"), ("过度义务", "exorbitant duty"), ("美元化", "dollarization"),
             ("货币局", "currency board"))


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
    # pointers to other chapters only as "X 是\chref{…}的题目", "\chref{…}讲过" or "\chref{…}的…"
    for m_ in re.finditer(r"\\chref\{[^}]+\}", main_):
        after = main_[m_.end():m_.end() + 8]
        before = main_[max(0, m_.start() - 12):m_.start()]
        ok = (after.startswith("讲过") or after.startswith("的") or after.startswith("\\enspace")
              or "是" in before[-2:])
        assert ok, main_[max(0, m_.start() - 20):m_.end() + 12]
    for box in re.findall(r"\\begin\{compare\}.*?\\end\{compare\}", t, flags=re.DOTALL):
        assert "\\chref" not in box, box[:60]
    # documents are not the subjects of sentences: the author is named
    for bad in ("报告说", "演讲说", "演说说", "论文说", "书里说", "表说", "表注说", "注说", "网页说", "备忘录说", "新闻稿说",
                "记录说", "讲话说", "摘要说", "讲稿说", "综述说", "文档说", "工作簿说", "脚注说", "手册说", "声明说",
                "信说", "评述说", "公报说", "序言说", "法令说", "决定说", "通知说", "文章说", "统计说", "计划说",
                "数据显示", "调查显示", "正文说", "演讲里写", "条约说", "年报说", "报告提出", "法令要求", "报告用",
                "大事记说", "幻灯片说", "演示文稿说", "证词说", "数据就是", "方案说", "要旨说", "调查说", "年表说",
                "指引说", "专栏说", "工作论文说", "稿子说", "辞说", "纪要说", "评估说", "检讨说", "问答说", "勘误说",
                "图注说", "回应说", "评论说明", "表里说", "判决说", "裁决说", "记者会说", "模型显示", "博客说",
                "工作簿给", "论文估计", "图显示", "统计量表明", "数据表明", "实录说", "公告说", "文件说", "电讯说",
                "解读说", "附注说", "法律说", "法案说", "报道说", "报道说明", "报表给出", "条例说", "摘要显示",
                "名单说", "报告显示", "战略说", "框架说", "回顾说", "意见说", "提要说", "规范档说", "结论说",
                "提案说", "页面说", "协议说", "结论里说", "公报里说"):
        assert bad not in t, bad
    for bad in ("的一方可以说", "一方可以回应", "可以这样回应"):
        assert bad not in t, bad
    frame = re.compile(r"按[^，。；“”]{0,40}?的(?:说法|转述|解释|估计|叙述|描述|判断|概括|统计|数|记录|计算|整理|表|指数|数据库|定义|分类|综述|数据|区分|说明|模型|汇率|大事记|写法|日平均|月平均|口径|资产负债表|年表|模拟|设定|参数|预计|月度数据|整数|序列|工作簿|名义 GDP|日数据|审计|月度指数|数字|CPI 指数|乘数|奥肯定律|规定|实际价格|费雪关系|方程|名单|分法|框架|回顾|年报|周数据|解读)")
    for s in re.split(r"(?<=[。？！])|\n", re.sub(r"“[^”]*”", "“”", main_)):
        assert len(frame.findall(s)) <= 1, s
    # the two debates are left open, each side with its own reply
    part = main_[main_.index("\\section{争论}"):main_.index("\\section{今天还剩什么}")]
    debates = re.split(r"\\subsubsection\{[^}]*\}", part)[1:]
    assert len(debates) == 2
    for d in debates:
        assert re.search(r"至今没有定论。\s*$", d.rstrip()), d[-120:]
        assert "两方各有回应" in d
        assert "已经说" in d                     # a concession made before the other side's claim
    for words, k in MARKERS.items():
        assert t.count(words) == k, (words, t.count(words))
    for s in re.split(r"(?<=[。？！])|\n", re.sub(r"“[^”]*”", "“”", main_)):
        if s.startswith("\\guideprereq{"):
            continue
        if s.startswith("\\cmprow{"):
            assert all(cell.count("；") <= 1 for cell in s.split("}{")), s
            continue
        assert s.count("；") <= 1, s
    assert t.count("\\begin{compare}") == 2 and t.count("\\begin{case}") == 1 and t.count("\\begin{pitfall}") == 0
    assert t.count("\\cmpsum{") == 2
    raw = TEX.read_text(encoding="utf-8")
    assert len(re.findall(r"\\end\{compare\}\n% 据: ", raw)) == 2
    # a compare box comes after the terms it uses
    for term, box in (("美元化", "放弃本币的两种安排：美元化与货币局"), ("货币局", "放弃本币的两种安排：美元化与货币局")):
        assert t.index("\\textbf{" + term + "}") < t.index(box), term
    assert t.index("（FIMA）") < t.index("两张安全网：美联储与中国人民银行")
    assert t.index("本币互换是任何一方") < t.index("两张安全网：美联储与中国人民银行")
    assert t.count("\\begin{deeper}[史料说明]") == 1 and t.count("\\begin{deeper}") == 1
    assert t.count("\\begin{keyeq}") == 1 and t.count("\\begin{equation}") == 0 and t.count("\\begin{align}") == 0
    assert t.count("\\begin{example}") == 2 and t.count("\\fig{") == 2 and t.count("\\begin{table}") == 0
    for label in ("fig:hi_fx", "fig:hi_custody"):
        assert f"{{{label}}}" in t and f"\\figref{{{label}}}" in t, label
    for label in ("ex:hierarchy-income", "ex:hierarchy-cfa"):
        assert f"\\label{{{label}}}" in t and f"\\exref{{{label}}}" in t, label
    assert "\\label{eq:hierarchy-income}" in t and "\\eqref{eq:hierarchy-income}" in t
    case = t[t.index("\\begin{case}"):t.index("\\end{case}")]
    assert "厄瓜多尔" in case[:20]                               # the case box is outside the US and Europe
    body = t[t.index("\\end{chapterguide}"):]
    body = re.sub(r"\\(?:sub)*section\{[^}]*\}", lambda m_: " " * len(m_.group(0)), body)
    for term, en in KEY_TERMS:
        bold = f"\\textbf{{{term}}}（{en}）"
        assert t.count(bold) == 1, bold
        assert body.index(term) == body.index(bold) + len("\\textbf{"), term
    assert "紫色" not in t                                     # currencies are MONEY, the custody EXTERNAL (STYLE §7)
    for words in ("（蓝色）", "琥珀色虚线", "浅蓝色细线", "（橙色）", "灰色点线"):
        assert words in t, words
    k = t.index("\\fig{hi_fx}")
    cap = t[k:t.index("{fig:hi_fx}", k)]
    assert "不是国际清算银行的官方译文" in cap
    print("ok " + "，".join(f"{w_} {t.count(w_)}" for w_ in MARKERS))


def main() -> None:
    df = _rows()
    F, Y, Q = facts(), years(), quotes()
    check_readings(df)
    check_text()
    check_data()
    example_income(F)
    example_cfa(F)
    for part in (guide, opening, world, rank, privilege, freeze, giveup, evidence, debate, sources_box, legacy,
                 takeaways, ending, headings):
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
