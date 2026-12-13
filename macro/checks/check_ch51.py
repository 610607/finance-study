"""Chapter 51 (拉美债务危机与“失去的十年”): every number and every quotation in zh/ch51_latamdebt.tex.

    python3 checks/check_ch51.py

Inputs:
  latamdebt_facts               quotations of the chapter's sources with their page: Boughton's history of the IMF,
                                Silent Revolution (2001; the front matter and chapters 6, 7, 8, 10, 11 and 12); the
                                FDIC's History of the Eighties, chapter 5 (1997); Federal Reserve History (2013); the
                                abstract of Krugman (1988) on RePEc; Brady's remarks of 10 March 1989 (FRASER);
                                Diaz-Alejandro (1984) with Krugman's comment, Sachs (1985), Sachs (1986), Bulow and Rogoff
                                (1988) and Sachs (1988) in the Brookings Papers (text layers that run words together, read
                                as from page images); Diaz-Alejandro (1985); the World Bank's metadata and licence; the
                                Federal Reserve Board's website policy; the records of the persons named (Library of
                                Congress, GND). data/fetch/verify_web_quotes.py checks the quotations against the
                                documents; data/fetch/latamdebt51.py fetches them
  latamdebt_rates               H.15: the annual averages of the 6-month eurodollar deposit rate and of the federal
                                funds rate, 1971-1992
  latamdebt_wdi                 the World Bank: GDP per capita (constant 2015 US$), gross capital formation and GDP growth
                                (World Development Indicators); external debt, exports of goods, services and primary
                                income, and the debt service ratio (WDI Database Archives, April 1999)
  credibility_wdi               the American consumer price inflation (Chapter 49's snapshot)
  zh/ch01 ... ch69              the statements of other chapters that this chapter repeats (EVENTS); the chapters that
                                point here (POINTERS)

This script

1. reads the numbers of every row from its quotation by the rules of READINGS and compares them with the value
   column; the misreadings of the text layers are listed in MISPRINTS;
2. finds every “…” of the text among the renderings of TRANSLATIONS, and the words of the source each one renders
   (KEYWORDS) in the rows; the quotations stay short;
3. checks each number of the text with said(): the phrase is in the text and each number is the value of a row, a
   value of the data snapshots, a teaching input, or arithmetic on them (the example of Brazil and Korea; Sachs's
   transfer; the buyback model, whose expected repayment is integrated with scipy.integrate.quad); every Arabic number
   of the text must lie in a phrase said() read (coverage()); every chain a = b of plain arithmetic in the text's math
   holds (arithmetic());
4. checks the key equation as printed and the claims made of it on random numbers (models(): the external debt
   dynamics, the stabilising surplus, the buyback model), the data of the figures (figsrc/fig_ch51.py imports the
   model and the data from here), the life dates against the authority records, what other chapters tell, the
   licences and the bibliography block of Chapter 51;
5. lists the rows no "% 据:" anchor of the text names (common.anchors).

Set CH51_TEX to a scratch copy of the chapter to run the checks on it (mutation tests).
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
from scipy.integrate import quad
from common import ROOT, anchors, load_snapshot, quoted

TEX = Path(os.environ.get("CH51_TEX", ROOT / "zh" / "ch51_latamdebt.tex"))   # a scratch copy for mutation tests
GUIDE = "美国加息怎样把拉美拖进十年停滞？"
PREV = GUIDE                                        # Chapter 50's NEXT
NEXT = "为什么有的国家一夜之间止住了恶性通胀，有的却反复失败？"   # Chapter 52's question
FETCH = "data/fetch/latamdebt51.py"
RATES, WDI, CRED = "latamdebt_rates", "latamdebt_wdi", "credibility_wdi"
DATA = {RATES: FETCH, WDI: FETCH, CRED: "data/fetch/credibility49.py"}
ARC = "archive199904"
DOD, BX, TDS = "DT.DOD.DECT.CD", "BX.GSR.TOTL.CD", "DT.TDS.DECT.EX.ZS"
GDPPC, GCF, GROWTH = "NY.GDP.PCAP.KD", "NE.GDI.TOTL.ZS", "NY.GDP.MKTP.KD.ZG"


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
def _rows() -> pd.DataFrame:
    df, m = load_snapshot("latamdebt_facts", dtype=str, keep_default_na=False)
    assert 51 in m["used_in"] and m["fetch"] == FETCH
    assert df["id"].is_unique
    return df


@lru_cache(maxsize=None)
def meta() -> dict:
    return load_snapshot("latamdebt_facts")[1]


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
    assert 51 in m["used_in"] and m["fetch"] == DATA[name], name
    return df


@lru_cache(maxsize=None)
def data_meta(name: str) -> dict:
    return load_snapshot(name)[1]


def version(key: str) -> str:
    return meta()["sources"][key]["version"]


def year_of(key: str) -> int:
    """The year of publication a source's version gives: '(1997)', '1985(2)', 'Revolution ... (... 2001)'."""
    m = re.search(r"(?:\(|Activity |, )((?:19|20)\d\d)\b", version(key))
    return int(m.group(1))


# ---------------------------------------------------------------------------------------------------
# 1. Readings of the numbers (the same rules wrote the value column when the snapshot was built)
SMALL = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
         "ten": 10, "twenty": 20, "forty": 40, "sixteen": 16}


def cardinal(s: str) -> float:
    """An English cardinal: 'six', 'Sixteen'."""
    return float(sum(SMALL.get(w, 0) for w in s.lower().replace("-", " ").split()))


def figure(s: str) -> float:
    """'1,000', '30.5', '.28', '-0.15' and full-width digits."""
    return float(unicodedata.normalize("NFKC", s).replace(",", "").replace("−", "-"))


def frac(s: str) -> float:
    """The text layer's 8¼ in the IMF's edition of Boughton: '8!/4' is 8.25."""
    whole, _, den = s.partition("!/")
    return float(whole) + 1 / float(den)


def prepare(text: str) -> str:
    """A quotation ready for its figures: the Unicode compatibility forms (full-width digits)."""
    return unicodedata.normalize("NFKC", text)


# a figure with its sign: a minus that follows no letter, digit, bracket, per cent sign or point
FIGURES = re.compile(r"((?<![\w)%.,])[-−])?(\d[\d,]*(?:\.\d+)?|\.\d+)")
HOW = {"num": figure, "card": cardinal, "frac": frac}
# id -> [(phrase, how)], in order. A phrase 'context|word' is searched as a whole and read from `word`. Rows not
# listed are read with all the figures of the prepared quotation, with their signs; an empty list reads nothing.
READINGS: dict[str, list[tuple[str, str]]] = {
    "bo_title": [("Fund |1979", "num"), ("–|1989", "num")],
    "bo_copyright": [("©|2001", "num")],
    "bo_friday13": [("Friday the |13", "num")],
    "bo_18pc": [("immediate $|1", "num"), ("around |18", "num"), ("up-front $|100", "num")],
    "bo_informe": [("September |1", "num")],
    "bo_825": [("at $|8!/4", "frac")],
    "bo_jan13": [("January |13", "num"), ("the |14", "num")],
    "fd_sixteen": [("|Sixteen", "card")],
    "fd_repricing": [("every |six", "card")],
    "fd_commodity": [("in |eight", "card"), ("figure |5.2", "num")],
    "fd_interest": [("during |1978", "num"), ("Œ|80", "num"), ("from $|15.8", "num"), ("to $|41.1", "num")],
    "fd_cline": [("(|1995", "num")],
    "kr88_two": [("have |two", "card")],
    "bd_24bn": [("some $|24", "num"), ("past |two", "card")],
    "sa86_formula": [("to |0.60", "num"), ("(|0.08", "num"), ("- |0.04", "num"), ("or |2.4", "num")],
    "sa86_korea3": [("by |4.5", "num"), ("from |1979", "num"), ("to |1983", "num"), ("only |one", "card"),
                    ("growth, |1980", "num"), ("by |1983", "num")],
    "sa86_two": [("least |two", "card")],
    "sa85_t4_title": [("Table |4", "num"), ("Indicators, |1981", "num"), ("and |1980", "num"), ("-|83", "num")],
    "da85_intervention": [("January |1983", "num"), ("in |five", "card"), ("another |three", "card")],
    "da85_113": [("from |11", "num"), ("of |1980", "num"), ("to |22", "num"), ("of |1981", "num"), ("to |47", "num"),
                 ("of |1982", "num"), ("to |113", "num"), ("May |1983", "num")],
    "bo_isbn": [], "bo_phone": [], "sa85_t4_heads": [], "da84_title": [], "wdi_license": [], "wdi_license_url": [],
    "arc_license": [], "arcbx_name": [], "arcbx_primary": [], "arcbx_license": [],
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
    """The numbers of a quotation, by READINGS or by its figures."""
    if rid in READINGS:
        return read_rule(rid, text)
    return [(-1 if sign else 1) * figure(n.rstrip(",")) for sign, n in FIGURES.findall(prepare(text))]


# the misreadings of the text layers, each printed in the quotation and named in the snapshot's notes with its row:
# (row, as printed in the quotation, the words of the notes that name it)
MISPRINTS = [("fd_interest", "1978Œ80", "'1978Œ80' for '1978–80'"),
             ("bo_825", "$8!/4", "'$8!/4' for '$8¼'"),
             ("bo_phone", "Volcker,20", "'Volcker,20' for 'Volcker,'")]
N_QUOTED = 170
IMAGES = ("da1984_51", "sachs1985_51", "sachs1986_51", "br1988_51", "sachs1988_51")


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
    Q, notes = quotes(), meta()["notes"]
    for rid, word, named in MISPRINTS:
        assert word in Q[rid], (rid, word)                                      # printed in the quotation
        found = False
        for m in re.finditer(re.escape(named), notes):
            g = re.match(r"[^(]{0,80}\(([^)]*)\)", notes[m.end():])
            found |= bool(g) and rid in re.split(r",\s*|\s+and\s+", g.group(1))
        assert found, (rid, named)                                                # and named, with its row
    for rid in READINGS:
        assert re.search(re.escape(rid) + r"(?::|,| and| \()", notes), rid             # the notes say how it is read
    assert set(src) == set(df["file"]), sorted(set(src) ^ set(df["file"]))
    # the papers of the Brookings Papers are read as from page images: their versions and the notes say so, and each
    # row's page was found in the text layer once spaces and hyphens are removed
    for key, s in src.items():
        assert (s["format"] == "image") == (key in IMAGES), key
        if s["format"] == "image":
            assert "without a text layer" in s["version"] and "pdftoppm" in s["version"], key
            assert "runs words together" in s["version"] and key in notes, key
    assert "once spaces and hyphens are removed" in notes and "treated as read from page images" in notes
    assert "Table 4 on the image of PDF p. 11" in src["sachs1985_51"]["version"]
    # the IMF's edition and the FDIC's PDF: their offsets of printed and PDF pages
    for key, off in (("bo06_51", 265), ("bo07_51", 280), ("bo08_51", 318), ("bo10_51", 414), ("bo11_51", 476),
                     ("bo12_51", 537), ("fdic1997_51", 190)):
        assert f"printed page = PDF page + {off}" in src[key]["version"], key
        for r in df[df["file"] == key].itertuples():
            m = re.fullmatch(r"p\. (\d+) \(PDF p\. (\d+)\)", r.juan)
            assert m and int(m.group(1)) == int(m.group(2)) + off, (r.id, r.juan)
    print(f"ok {len(df)} rows; {len(MISPRINTS)} misreadings named in the notes")


# ---------------------------------------------------------------------------------------------------
# 2. The quotations of the text: each “…” is a rendering of words of rows
TRANSLATIONS = {
    "失去的十年": ("fr_lost",),
    "芝加哥小子": ("bo_chicago",),
    "高得离谱": ("bo_18pc",),
    "手段": ("fd_occ_means",),
    "国家不会破产": ("bo_wriston",),
    "逐案处理": ("bo_casebycase",),
    "持续增长计划": ("bo_seoul",),
    "完成契约": ("sa86_two",),
    "分享条款": ("bd_waiver",),
    "消极担保条款": ("bd_waiver",),
    "过错在命运": ("kr84_tough",),
    "执法者": ("bo_lissakers",),
}
# the words of the source each rendering renders, in the quotation
KEYWORDS = {
    "fr_lost": ['"lost decade"'],
    "bo_chicago": ["“Chicago boys”"],
    "bo_18pc": ["“egregiously high”"],
    "fd_occ_means": ["means to service its debt"],
    "bo_wriston": ["“country does not go bankrupt,”"],
    "bo_casebycase": ["case-by-case strategy"],
    "bo_seoul": ["“Program for Sustained Growth,”"],
    "sa86_two": ['"contract completion,"'],
    "bd_waiver": ["sharing and negative pledge clauses"],
    "kr84_tough": ["the fault was in their stars"],
    "bo_lissakers": ["“enforcer”"],
}


def tex_text() -> str:
    return "\n".join(l for l in TEX.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("%"))


def text_quotations() -> list[str]:
    """The “…” of the text; the closing question is Chapter 52's and the chapter's own question is in the guide and at
    the end of the opening (both checked by guide() and opening())."""
    t = tex_text().rstrip()
    assert t.endswith(NEXT), "the last words are not Chapter 52's question"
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
    print(f"ok {n} quotations of the text found in the snapshot ({len(used)} distinct)")


# ---------------------------------------------------------------------------------------------------
# 3. Numbers: said() and the parts of the text it does not read
UNITS = {"万亿": 10 ** 12, "亿": 10 ** 8, "万": 10 ** 4}
AMOUNT = re.compile(r"(\d[\d,]*(?:\.\d+)?)(?:\s*(万亿|亿|万))?")
# what is not a number of the story: labels, citations, cross-references, the key equation (models() reads it), the
# sub- and superscripts of the math, the numbers of the parts of the examples ((1)-(3)), the figures' labels,
# the name of the Board's release H.15
MASKS = [re.compile(r"\\begin\{keyeq\}.*?\\end\{keyeq\}", re.DOTALL),
         re.compile(r"\\begin\{equation\}.*?\\end\{equation\}", re.DOTALL),
         re.compile(r"\\(?:label|cite|chref|secref|figref|tabref|exref|eqref|ref|nameref|url|fig)\{[^}]*\}"),
         re.compile(r"_\{[^}]*\}|_\d"),
         re.compile(r"\^\{\d+\}"),
         re.compile(r"（\d）"),
         re.compile(r"\{(?:fig|tab):[^}]*\}"),
         re.compile(r"H\.15")]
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
    """The phrase is in the text, and each number it prints (with its unit 万, 亿 or 万亿; a minus sign not read) is the
    value given, within half a unit of its last digit (plus `slack`, in the same units). None skips a number (one
    checked by an assertion)."""
    say(phrase)
    found = AMOUNT.findall(mask(phrase).replace("{,}", ","))
    assert len(found) == len(values), f"{phrase!r}: {len(found)} numbers {found}, {len(values)} values"
    for (digits, unit), v in zip(found, values):
        if v is None:
            continue
        scale = UNITS.get(unit, 1)
        decimals = len(digits.split(".")[1]) if "." in digits else 0
        tol = (0.5 * 10 ** -decimals + slack) * scale
        quoted(f"{phrase[:60]!r}: {digits}{unit}", abs(float(v)), figure(digits) * scale, tol=tol + 1e-9 * scale)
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
    for b in bad[:80]:
        print("    not read:", b)
    assert not bad, f"{len(bad)} numbers of the text not read by said()"
    print(f"ok all {len(runs_)} numbers of the text are read by said() ({len(set(COVERED))} phrases)")


N_ARITHMETIC = 14


def arithmetic() -> None:
    """Every chain a = b (or a ≈ b) of the text's math whose parts are plain arithmetic holds, to the rounding of the
    printed result; a per cent sign divides by 100."""
    n = 0
    for m in re.finditer(r"\$([^$]*)\$", tex_text()):
        vals = []
        for part in re.split(r"=|\\approx", m.group(1)):
            e = part.replace("\\times", "*").replace("\\%", "*0.01").replace("^{2}", "**2").strip()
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


def day(y: float, m: int, d: float) -> str:
    return dt.date(int(y), m, int(d)).strftime("%A")


# ---------------------------------------------------------------------------------------------------
# The data: H.15, the World Bank (current WDI and the archive of April 1999), the American CPI
@lru_cache(maxsize=None)
def rates() -> pd.DataFrame:
    """year -> eurodollar6m_pct, fedfunds_pct (annual averages, per cent)."""
    df = data(RATES).set_index("year")
    assert list(df.index) == list(range(1971, 1993)) and df.notna().all().all()
    return df


@lru_cache(maxsize=None)
def cpi() -> pd.Series:
    """year -> the American consumer price inflation (per cent), WDI."""
    df = data(CRED)
    s = df[(df["countrycode"] == "USA") & (df["indicator"] == "FP.CPI.TOTL.ZG")].set_index("year")["value"]
    assert set(range(1971, 1993)) <= set(s.index)
    return s


@lru_cache(maxsize=None)
def real_rate() -> pd.Series:
    """The eurodollar rate less the American inflation of the same year (the book's calculation)."""
    R = rates()
    return R["eurodollar6m_pct"] - cpi().loc[R.index]


@lru_cache(maxsize=None)
def wb() -> pd.Series:
    """(dataset, indicator, countrycode, year) -> value."""
    df = data(WDI)
    assert set(df["dataset"]) == {"wdi", ARC}
    return df.set_index(["dataset", "indicator", "countrycode", "year"])["value"]


def arc(ind: str, cc: str, y: int) -> float:
    return float(wb()[(ARC, ind, cc, y)])


def wdi(ind: str, cc: str, y: int) -> float:
    return float(wb()[("wdi", ind, cc, y)])


def index80(cc: str, y: int) -> float:
    """GDP per capita in constant 2015 dollars, 1980 = 100."""
    return 100 * wdi(GDPPC, cc, y) / wdi(GDPPC, cc, 1980)


def nstar(i: float, x: float, d: float) -> float:
    """eq:latamdebt-dynamics: the non-interest surplus (share of next year's exports) that keeps d constant."""
    return (i - x) / (1 + x) * d


@lru_cache(maxsize=None)
def brazil() -> dict[str, dict[str, float]]:
    """ex:latamdebt-brazil: d, x and n* from the archive and H.15 ('exact'), and from the rounded figures the text
    prints ('printed')."""
    R = rates()["eurodollar6m_pct"] / 100
    out = {}
    for key, cc, y in (("bra79", "BRA", 1979), ("bra82", "BRA", 1982), ("kor82", "KOR", 1982)):
        D0, X0, X1 = arc(DOD, cc, y - 1), arc(BX, cc, y - 1), arc(BX, cc, y)
        d, x = D0 / X0, X1 / X0 - 1
        r0, r1, r2 = round(D0 / 1e8, 1), round(X0 / 1e8, 1), round(X1 / 1e8, 1)
        dp, xp = round(r0 / r1, 3), round(r2 / r1 - 1, 3)
        out[key] = dict(D0=D0, X0=X0, X1=X1, i=R[y], d=d, x=x, n=nstar(R[y], x, d), dp=dp, xp=xp,
                        np=nstar(R[y], xp, dp))
    return out


# ---------------------------------------------------------------------------------------------------
# The teaching models
EQ_DYN = "d_{t+1}=\\frac{1+i}{1+x}\\,d_t-n_t,\\qquad n^{*}=\\frac{i-x}{1+x}\\,d .\\label{eq:latamdebt-dynamics}"
TOP = 100.0                                    # ex:latamdebt-buyback: the country can pay Y ~ U[0, TOP]
BUY = dict(D=80.0, after=40.0, self=60.0)      # the face value, the face value after the buyback, the self-check
SACHS = dict(debt=0.60, r=0.08, g=0.04, r2=0.06)   # Sachs (1986) and the self-check
SELF = dict(d=3.0, i=0.10, x=0.10)                 # 自测题 1


def value(D: float) -> float:
    """The creditors' expected repayment E[min(D, Y)], Y uniform on [0, TOP], by scipy.integrate.quad."""
    v, err = quad(lambda y: min(D, y) / TOP, 0.0, TOP, points=[D] if 0 < D < TOP else None)
    assert err < 1e-9
    return v


def marginal(D: float, h: float = 1e-4) -> float:
    """dv/dD, by a central difference of value()."""
    return (value(D + h) - value(D - h)) / (2 * h)


def buyback(D: float, X: float) -> dict[str, float]:
    """A buyback of X at the post-buyback price: the cash, the creditors' gain, the country's net."""
    after = value(D - X)
    price = after / (D - X)
    cash = price * X
    return dict(before=value(D), after=after, price=price, cash=cash, creditors=cash + after - value(D),
                country=(value(D) - after) - cash)


def models() -> None:
    t = TEX.read_text(encoding="utf-8")
    assert EQ_DYN in t, EQ_DYN
    rng = np.random.default_rng(51)
    for _ in range(500):
        i, d = rng.uniform(0.0, 0.2), rng.uniform(0.0, 5.0)
        x = rng.uniform(-0.3, 0.4)
        step = lambda dd, n: (1 + i) / (1 + x) * dd - n                              # noqa: E731
        # n* keeps the ratio constant; it is negative when i < x and positive when i > x
        assert np.isclose(step(d, nstar(i, x, d)), d)
        assert (nstar(i, x, d) < 0) == (i < x) or d == 0 or np.isclose(i, x)
        # with i < x and no surplus the ratio falls (the text: 债务按出口算会自己变轻); with i > x it rises
        assert ((1 + i) / (1 + x) * d < d) == (i < x) or d == 0 or np.isclose(i, x)
        # the identity behind the equation: D' = (1+i) D - N, X' = (1+x) X, divided by X'
        D0, X0, N = rng.uniform(10, 1000), rng.uniform(10, 500), rng.uniform(-100, 200)
        D1, X1 = (1 + i) * D0 - N, (1 + x) * X0
        assert np.isclose(D1 / X1, (1 + i) / (1 + x) * D0 / X0 - N / X1)
        # the buyback model: v(D) = D - D^2/200 for D <= 100 (quad against the closed form), the average value above
        # the marginal value, and any buyback at the post-buyback price makes the creditors gain and the country lose
        Dr = rng.uniform(1.0, TOP)
        assert np.isclose(value(Dr), Dr - Dr ** 2 / (2 * TOP), atol=1e-9)
        assert value(Dr) / Dr > 1 - Dr / TOP
        Xr = rng.uniform(0.1, Dr - 0.1)
        b = buyback(Dr, Xr)
        assert b["creditors"] > 0 and b["country"] < 0 and np.isclose(b["creditors"], -b["country"])
    assert np.isclose(marginal(BUY["D"]), 1 - BUY["D"] / TOP, atol=1e-6)
    print("ok the key equation and the claims made of it on 500 random draws; the buyback model with quad")


# ---------------------------------------------------------------------------------------------------
# 4. The text, section by section
def guide(F, Y, Q):
    t = TEX.read_text(encoding="utf-8")
    assert f"\\guidequestion{{{GUIDE}}}" in t and GUIDE == PREV
    assert chapter("ch50_budget").rstrip().endswith(PREV)                      # 第 50 章交来的问题
    assert "\\guideprereq{\\chref{ch:oil}\\enspace\\nameref{ch:oil}；\\chref{ch:credibility}\\enspace" \
           "\\nameref{ch:credibility}；\\chref{ch:budget}\\enspace\\nameref{ch:budget}}" in t   # 式 51.1 照第 50 章
    said("追踪石油美元回流、浮动利率银团贷款与 1982 年墨西哥危机", F["fd_aug12"][1])
    has("da85_title", "GOOD-BYE FINANCIAL REPRESSION")
    said("分析智利“芝加哥小子”改革与 1982 年的金融崩溃（Díaz-Alejandro 1985）", F["bo_aug5"][1], F["da85_journal"][1])
    has("kr88_title", "Financing vs. forgiving a debt overhang")
    said("解释债务积压的逻辑（Krugman 1988）与 1989 年布雷迪计划", F["kr88_year"][0], F["bd_date"][1])
    assert "\\chapterstub" not in t


def opening(F, Y, Q):
    A = F["bo_aug12"]
    y82 = F["fd_aug12"][1]
    has("bo_aug12", "Thursday", "Silva Herzog decided on several actions")
    assert A[0] == F["fd_aug12"][0] and day(y82, month("bo_aug12", "August"), A[0]) == "Thursday"
    said("1982 年 8 月 12 日是星期四", y82, month("fd_aug12", "August"), A[0])
    said("银行只能按每美元 69.5 比索的固定汇率向中央银行买外汇，市场上的汇率约是 75 比索", *F["bo_close"])
    has("bo_close", "exchange markets closed")
    has("bo_letter", "principal that would become due on Monday")
    has("fd_80bn", "August 16")
    assert day(y82, 8, F["fd_80bn"][0]) == "Monday" and F["fd_80bn"][0] - A[0] == 4      # 下星期一
    has("bo_phone", "de Larosière", "Paul Volcker", "Donald Regan")
    has("bo_fly", "flew to Washington")
    has("bo_friday13", "Friday the 13th")
    assert day(y82, 8, F["bo_friday13"][0]) == "Friday" and F["bo_friday13"][0] == A[0] + 1
    said("第二天是 13 日，星期五", F["bo_friday13"][0])
    has("bo_fund_help", "avoid defaulting")
    has("bo_oil", "advance payment", "strategic reserve")
    B = F["bo_18pc"]
    said("美国答应预付 10 亿美元", B[0] * 1e9)
    said("折合的隐含利率约 18\\%，还要先收 1 亿美元的手续费", B[1], B[2] * 1e6)
    has("bo_halving", "halving of the up-front fee", "reduction in the interest rate")
    has("bo_aug20", "Friday, August 20, 1982", "By conventional reckoning")
    has("bo_aug20b", "coming due on Monday")
    assert day(F["bo_aug20"][1], month("bo_aug20", "August"), F["bo_aug20"][0]) == "Friday"
    said("通常把 8 月 20 日星期五算作危机的开始", month("bo_aug20", "August"), F["bo_aug20"][0])
    assert "(1997)" in version("fdic1997_51")
    said("美国联邦存款保险公司 1997 年回顾说，墨西哥当时欠的是 800 亿美元", year_of("fdic1997_51"), F["fd_80bn"][1] * 1e9)
    has("fd_80bn", "mainly dollar denominated")
    T27 = F["fd_27"]
    said("到 1983 年 10 月，欠债 2390 亿美元的 27 个国家", T27[0], month("fd_27", "October"), T27[2] * 1e9, T27[1])
    said("其中 16 个在拉丁美洲", F["fd_sixteen"][0])
    said("欠各家商业银行 1760 亿美元，约占发展中国家未偿债务的 74\\%", F["fd_176"][0] * 1e9, F["fd_176"][1])
    has("fd_37", "eight largest U.S. banks")
    said("其中约 370 亿美元欠美国最大的八家银行，约相当于它们资本与准备金的 147\\%", F["fd_37"][0] * 1e9, F["fd_37"][1])
    has("fr_lost", "During the 1980s")
    assert paragraph("美国联邦存款保险公司 1997 年回顾说").endswith(GUIDE)       # the opening ends with the question


def world(F, Y, Q):
    m = re.search(r"OPEC 国家的经常账户盈余 (\d{4}) 年约 (\d+) 亿美元", chapter("ch47_oil"))
    said("\\chref{ch:oil}讲过，1974 年石油输出国的盈余约 700 亿美元", int(m.group(1)), int(m.group(2)) * 1e8)
    said("1970 年底拉美各种来源的未偿债务只有约 290 亿美元，到 1978 年底约 1590 亿美元，年复合增长率接近 24\\%", F["fd_29"][0],
         F["fd_29"][1] * 1e9, F["fd_159"][0], F["fd_159"][1] * 1e9, F["fd_24"][0])
    cagr = (F["fd_159"][1] / F["fd_29"][1]) ** (1 / (F["fd_159"][0] - F["fd_29"][0])) - 1
    assert 0.23 < cagr < F["fd_24"][0] / 100, cagr                                   # almost 24 per cent
    said("据估计，其中约 80\\% 是主权债务", F["fd_80pc"][0])
    L = F["fd_327"]
    assert L[2] == F["fd_159"][1] and L[3] / L[2] > 2 and L[0] == F["fd_159"][0] + 1
    said("到 1982 年底又翻了一番多，达到 3270 亿美元", L[1], L[3] * 1e9)
    has("fd_syndicated", "syndicated medium- to long-term credit", "floating-rate contract")
    has("fd_repricing", "every six months")
    say("大约每六个月重新定价一次", "约三分之二的未偿债务钉住浮动的 LIBOR")
    has("fd_twothirds", "approximately two-thirds")
    has("fr_moneycenter", "governments, large corporations, and other banks")
    M = F["fd_36bn"]
    has("fd_36bn", "eight money-center banks")
    said("到 1978 年底，美国的八家货币中心银行对拉美的贷款约 360 亿美元，平均约相当于它们资本与准备金的 208\\%", M[0], M[1] * 1e9,
         M[4])
    has("fd_burns", "Columbia University", "April 12")
    said("1977 年 4 月 12 日在哥伦比亚大学讲话", F["fd_burns"][0], month("fd_burns", "April"), F["fd_burns"][1])
    has("fd_burns_q", "forced to borrow heavily", "more generously than is prudent")
    has("fd_seidman", "economic counselor to President Ford")
    has("fd_patriotic", "patriotic duty", "Administration, including me")
    has("fd_statute", "a single borrower")
    said("1979 年，货币监理署对限制银行向单一借款人放款数额的法律作了新的解释", F["fd_occ"][0])
    said("几乎所有货币中心银行都会违反 10\\% 的上限", F["fd_occ10"][0])
    has("bo_wriston", "most quotable example")
    said("Boughton 说这是 1980 年代初流行看法里最出名的一句", F["bo_wriston"][0])
    has("bo_profitable", "highly profitable", "inadequately assessed")
    said("到 1970 年代末，发展中国家能在扩张很快的国际私人信贷市场上自由借钱", F["bo_negative"][0])
    has("bo_negative", "negative in real terms")
    neg = [y for y in range(1971, 1983) if real_rate()[y] < 0]
    assert neg == [1975, 1977], neg
    said("六个月期欧洲美元存款利率 1975 年与 1977 年是负的（本书的计算）", *neg)
    rr = real_rate()
    assert rr.loc[1981:1984].min() > 6 and rr.loc[1985] < 6, rr.loc[1981:1986]
    said("按美国的消费物价扣除通胀，它 1981—1984 年每年都在 6\\% 以上（本书的计算）", 1981, 1984, 6)
    said("\\chref{ch:development}说，巴西与墨西哥在进口替代的年代里增长并不慢，账到 1980 年以后才来",
         int(re.search(r"账在后来才来，(\d{4}) 年以后", chapter("ch41_development")).group(1)))
    said("1985 年比较拉美与东亚时说", year_of("sachs1985_51"))
    has("sa85_tradables", "export industries")
    has("sa85_flight", "Argentina, Mexico, and Venezuela", "overvalued exchange rates", "encouraged capital flight")
    say("他说，拉美高估的汇率又鼓励了资本外逃")


def arithmetic_section(F, Y, Q):
    has("sa85_diverged", "debt-export ratios")
    has("sa85_korea", "higher than Brazil's")
    LA, AS = F["sa85_t4_la_dgdp"], F["sa85_t4_as_dgdp"]
    assert AS[1] > LA[1]                                     # Table 4: Korea 27.6, Brazil 26.1
    said("萨克斯 1985 年说，到 1981 年，危机的前夜", year_of("sachs1985_51"), F["sa85_korea"][0])
    has("sa85_exportshare", "far higher than those in Latin America")
    said("可他也说，到 1980 年，亚洲的出口与 GDP 之比远高于拉美", F["sa85_exportshare"][0])
    has("fd_repricing", "repriced")
    # 1977-1980: i < x (the archive's exports in dollars against the eurodollar rate); 1982: x < 0
    R = rates()["eurodollar6m_pct"]
    g = {cc: 100 * ((arc(BX, cc, 1980) / arc(BX, cc, 1976)) ** (1 / 4) - 1) for cc in ("ARG", "BRA", "CHL")}
    assert min(g.values()) > R.loc[1977:1980].max()                              # every year's rate, not only the mean
    said("1977—1980 年，六个月期欧洲美元存款利率平均约 10.3\\%（本书的计算）", 1977, 1980, R.loc[1977:1980].mean())
    said("同一时期，阿根廷、巴西与智利以美元计的出口每年平均增长 24.3\\%、19.8\\% 与 26.8\\%", g["ARG"], g["BRA"], g["CHL"])
    assert all(arc(BX, cc, 1982) < arc(BX, cc, 1981) for cc in ("ARG", "BRA", "CHL"))
    said("1980 年代初，世界衰退，商品价格下跌，美元升值，$x$ 掉了下来，1982 年这三国的出口都下降了", F["fd_fed"][0], 1982)
    said("与 1999 年 4 月版的世界发展指标数据库存档（偿债率）", 1999, 4)
    assert data_meta(WDI)["documents"]["arcdod_51"]["version"].count("199904") == 1


def example_brazil(F, Y, Q):
    E = brazil()
    b79, b82, k82 = E["bra79"], E["bra82"], E["kor82"]
    said("\\begin{example}{巴西的外债为什么在 1982 年突然变重}", 1982)
    said("按世界银行 1999 年 4 月版数据库存档的数字", 1999, 4)
    said("巴西的外债 1978 年底是 545.6 亿美元，1981 年底是 814.5 亿美元", 1978, b79["D0"], 1981, b82["D0"])
    said("商品、劳务与初次收入的出口（下面简称出口）1978 年是 144.9 亿美元，1979 年 180.0 亿美元，1981 年 269.2 亿美元，1982 年 "
         "234.7 亿美元", 1978, b79["X0"], 1979, b79["X1"], 1981, b82["X0"], 1982, b82["X1"])
    assert data_meta(WDI)["definitions"][BX].startswith("Exports of goods, services and primary income")
    said("韩国的外债 1981 年底是 329.9 亿美元，出口 1981 年 265.9 亿美元、1982 年 277.6 亿美元", 1981, k82["D0"], 1981, k82["X0"],
         1982, k82["X1"])
    said("1979 年是 12.03\\%，1982 年是 13.41\\%", 1979, 100 * b79["i"], 1982, 100 * b82["i"])
    said("（1）1979 年，巴西要多大的 $n^{*}$ 才能让 $d$ 不变？（2）1982 年呢？（3）1982 年的韩国呢？", 1979, 1982, 1982)
    # the solution with the rounded figures, and the unrounded data within 0.2 points of it
    for e in (b79, b82, k82):
        assert abs(e["np"] - e["n"]) < 0.002 and abs(e["dp"] - e["d"]) < 0.002 and abs(e["xp"] - e["x"]) < 0.001
    said("（1）$d=545.6/144.9\\approx376.5\\%$，$x=180.0/144.9-1\\approx24.2\\%$，$n^{*}=\\frac{0.1203-0.242}{1.242}"
         "\\times376.5\\approx-36.9\\%$，即不含利息的经常账户有相当于出口 36.9\\% 的赤字", b79["D0"] / 1e8, b79["X0"] / 1e8,
         100 * b79["dp"], b79["X1"] / 1e8, b79["X0"] / 1e8, 1, 100 * b79["xp"], b79["i"], b79["xp"], 1 + b79["xp"],
         100 * b79["dp"], 100 * b79["np"], 100 * b79["np"])
    assert b79["np"] < 0 and b79["i"] < b79["xp"]
    said("（2）$d=814.5/269.2\\approx302.6\\%$，$x=234.7/269.2-1\\approx-12.8\\%$，$n^{*}=\\frac{0.1341+0.128}{0.872}"
         "\\times302.6\\approx91.0\\%$", b82["D0"] / 1e8, b82["X0"] / 1e8, 100 * b82["dp"], b82["X1"] / 1e8,
         b82["X0"] / 1e8, 1, 100 * b82["xp"], b82["i"], b82["xp"], 1 + b82["xp"], 100 * b82["dp"], 100 * b82["np"])
    assert 0.9 <= b82["np"] < 0.95
    say("要把九成的出口收入用作不含利息的盈余（本书的计算）")
    said("（3）$d=329.9/265.9\\approx124.1\\%$，$x\\approx4.4\\%$，$n^{*}\\approx10.7\\%$", k82["D0"] / 1e8, k82["X0"] / 1e8,
         100 * k82["dp"], 100 * k82["xp"], 100 * k82["np"])
    assert 8 < b82["np"] / k82["np"] < 9 and 8 < round(100 * b82["np"], 1) / round(100 * k82["np"], 1) < 9
    say("同一个利率，巴西要交出的是韩国的八倍多，差别来自 $d$ 与 $x$（本书的计算）")
    # Sachs (1986)
    S = SACHS
    said("萨克斯 1986 年用 GNP 作分母算过同一本账", year_of("sachs1986_51"))
    A, Fm = F["sa86_arith"], F["sa86_formula"]
    assert [Fm[0], Fm[1], Fm[2]] == [S["debt"], S["r"], S["g"]] == [F["sa86_60"][0] / 100, A[1] / 100, A[0] / 100]
    assert np.isclose(S["debt"] * (S["r"] - S["g"]) * 100, Fm[3]) and Fm[3] == F["sa86_attainable"][0]
    said("外债约占 GNP 的 60\\%。设正常时期的趋势增长率是每年 4\\%，含手续费与利差的实际利率是 8\\%", F["sa86_60"][0], A[0], A[1])
    said("要让债务与 GNP 之比不变，每年要向外国净转移的资源是债务率乘以利率与增长率之差，即 60\\% 乘以 4 个百分点，等于 GNP 的 2.4\\%",
         100 * Fm[0], 100 * (Fm[1] - Fm[2]), Fm[3])
    # Sachs drops the 1 + g of Ch 50's s* = (r - g)/(1 + g) b; with it the transfer is 2.3 %
    s_star = 100 * S["debt"] * (S["r"] - S["g"]) / (1 + S["g"])
    assert round(s_star, 1) == 2.3 and round(s_star, 1) < Fm[3]
    said("这是略去分母 $1+g$ 的近似，照\\chref{ch:budget}的 $s^{*}$ 算是 2.3\\%", 1, s_star)
    assert np.isclose(S["debt"] * S["r"] * 100, F["sa86_48"][0])
    said("就要转移全部利息，即 GNP 的 4.8\\%", F["sa86_48"][0])
    has("sa86_painful", "far more painful", "per capita consumption")


def y1982(F, Y, Q):
    R = rates()
    m = re.search(r"(\d{4}) 年约为 ([\d.]+)\\%，(\d{4}) 年升到约 ([\d.]+)\\%", chapter("ch49_credibility"))
    assert [int(m.group(1)), int(m.group(3))] == [1979, 1981]
    chk("H.15's federal funds agree with Chapter 49", [R.loc[1979, "fedfunds_pct"], R.loc[1981, "fedfunds_pct"]],
        [float(m.group(2)), float(m.group(4))], tol=0.05)
    said("\\chref{ch:credibility}讲过，联邦基金利率按年平均 1979 年是 11.2\\%，1981 年升到 16.4\\%", 1979, float(m.group(2)),
         1981, float(m.group(4)))
    said("\\section{1982 年}", F["fd_aug12"][1])
    said("六个月期欧洲美元存款利率 1981 年平均 16.64\\%，1982 年 13.41\\%", 1981, R.loc[1981, "eurodollar6m_pct"], 1982,
         R.loc[1982, "eurodollar6m_pct"])
    L = F["fd_libor_avg"]
    said("LIBOR 到 1980 年为止平均 10.2\\%，1981 与 1982 年平均 15.8\\%", L[1], L[0], L[2], L[3], L[4])
    said("据估计 LIBOR 每升 1 个百分点，全体发展中国家的偿债成本就增加 20 亿美元", 1, F["fd_2bn"][0] * 1e9)
    I = F["fd_interest"]
    has("fd_interest", "almost tripled")
    assert 2.5 < I[3] / I[2] < 3
    said("这些国家付的利息 1978—1980 年从 158 亿美元升到 411 亿美元，几乎变成原来的三倍", I[0], 1900 + I[1], I[2] * 1e9,
         I[3] * 1e9)
    said("美元对最强的几种货币 1981 年升值 11\\%，1982 年大部分时间里又升值 17\\%", F["fd_dollar"][0], F["fd_dollar11"][0],
         F["fd_dollar"][2], F["fd_dollar"][1])
    has("fd_commodity", "second time in eight years")
    say("商品价格八年里第二次下跌")
    said("对墨西哥这样的产油国，1982 年油价大跌", F["fd_oil"][0])
    has("fd_oil2", "lower oil prices")
    has("fd_scholars", "Many scholars")
    said("许多学者还指出，1979—1982 年流向发展中国家的新银行贷款", *F["fd_newloans"])
    tds = {cc: arc(TDS, cc, 1982) for cc in ("BRA", "CHL", "MEX", "ARG", "KOR")}
    said("1982 年，巴西是 81.8\\%，智利 71.3\\%，墨西哥 51.0\\%，阿根廷 50.0\\%，韩国 22.8\\%", 1982, *tds.values())
    assert list(tds) == sorted(tds, key=lambda c: -tds[c])                         # in descending order
    P = F["fd_30pc"]
    said("银行家传统上认为可以接受的偿债率在 30\\% 以下，而 1979 年前后拉美国家平均已超过 30\\%，巴西接近 60\\%", P[0],
         F["fd_1979"][0], P[0], P[1])
    has("fd_30pc", "Brazil")
    has("bo_informe", "Wednesday afternoon, September 1")
    said("9 月 1 日，墨西哥总统洛佩斯·波蒂略", month("bo_informe", "September"), F["bo_informe"][0])
    has("bo_sep1", "nationalizing the banks", "exchange controls", "including the IMF")
    has("bo_banamex", "the one Mexican bank on the committee", "Banco Nacional de Mexico")
    assert F["bo_banamex"] == [F["bo_informe"][0], y82 := F["fd_aug12"][1]]
    said("到 1982 年底，约 40 个国家拖欠利息", *F["fd_40"])
    N = F["bo_nov16"]
    has("bo_nov16", "Tuesday afternoon")
    assert day(Y["bo_nov16"], month("bo_nov16", "November"), N[2]) == "Tuesday" and Y["bo_nov16"] == y82
    said("1982 年 11 月 16 日星期二下午", Y["bo_nov16"], month("bo_nov16", "November"), N[2])
    said("墨西哥 1983 年的融资需要估计为 82.5 亿美元。他说，基金组织按规则最多出 13 亿美元，官方双边来源约 20 亿美元，银行必须把对墨西哥的"
         "贷款增加 50 亿美元", F["bo_13"][1], F["bo_825"][0] * 1e9, F["bo_13"][0] * 1e9, F["bo_2bn"][0] * 1e9,
         F["bo_5bn"][0] * 1e9)
    has("bo_board", "Executive Board")
    has("bo_written", "written commitment")
    said("财政赤字一年要削减 GDP 的 8\\%", F["bo_8pc"][0])
    has("bo_casebycase", "widespread defaults")
    # the box of Mexico and Brazil
    said("\\begin{compare}{1982 年的墨西哥与巴西", F["bo_brazil"][0])
    M = F["bo_72bn"]
    said("石油与天然气储量约 720 亿桶，按 1982 年的价格值 2 万亿美元以上；公共部门外债 600 亿美元出头", M[0] * 1e9, M[2],
         M[1] * 1e9, M[3] * 1e9)
    said("\\cmprow{1982 年的外汇}", F["bo_brazil"][0])
    said("商品出口 210 亿美元，公共部门外债的计划偿债额 160 亿美元", F["bo_21bn"][0] * 1e9, F["bo_21bn"][1] * 1e9)
    said("出口收入 180 亿美元，计划偿债额 150 亿美元以上", F["bo_brazil"][1] * 1e9, F["bo_brazil"][2] * 1e9)
    has("bo_brazil", "not a shortage of real resources")
    said("Eichengreen 与 Kenen 1994 年把含义概括为", F["bo_ek_year"][0])
    has("bo_ek_year", "summarized the implications")
    has("bo_ek", "debt-reducing strategy", "debt-raising strategy")
    has("bo_ambiguity", "ambiguity of the distinction")
    said("这样算，1980 年代没有一个拉美重债国面临偿付能力危机", F["bo_strict"][0])
    has("bo_notfeasible", "not feasible within the available time horizon")
    has("bo_premise", "inaccurately formulated", "underlying premise is still valid", "political feasibility")
    has("bo_premise2", "real economic costs of the increased indebtedness", "first few years")
    say("他也承认，说这是偿付能力危机的批评，提法虽然不准，背后的前提仍然成立")
    say("所需调整在政治上能不能做到，危机头几年追加的贷款使债务增加的实际代价有多大")
    said("Cline 1983 年就指出", F["bo_cline"][0])


def chile(F, Y, Q):
    said("\\begin{case}{智利 · 1979—1983 · “芝加哥小子”与银行崩溃}", F["bo_jun29"][0], F["da85_takeover"][0])
    C = F["bo_coup"]
    said("1973 年 9 月 11 日，皮诺切特", C[1], month("bo_coup", "September"), C[0])
    has("bo_coup", "violent overthrow", "democratically elected")
    has("bo_chicago", "University of Chicago", "Catholic University in Santiago", "were not imported")
    said("1970 年代中期起，经济政策交给了一批智利经济学家", F["bo_chicago"][0])
    has("da85_osorno", "Banco Osorno")
    said("1985 年说，1977 年一家重要的银行，奥索尔诺银行", year_of("da1985_51"), F["da85_osorno"][0])
    has("da85_insured", "fully insured")
    has("bo_jun29", "crawling-peg exchange rate policy")
    said("1979 年 6 月 29 日，智利宣布放弃爬行钉住", F["bo_jun29"][0], month("bo_jun29", "June"), F["bo_jun29"][1])
    has("bo_anchor", "nominal anchor")
    said("汇率定在每美元 39 比索", F["bo_39"][0])
    assert F["da85_7480"][0] == F["bo_39"][0]
    said("1980 年 1 月，基金组织西半球部主任罗比切克", F["bo_robichek"][0], month("bo_robichek", "January"))
    has("bo_whd", "Director of the Western Hemisphere Department")
    assert F["da85_santiago"][0] == F["bo_robichek"][0] and "January 1980" in Q["da85_santiago"]
    has("da85_survival", "survival as enterprises")
    has("bo_robichek", "not the current account deficit")
    P = F["bo_private"]
    assert P[3] / P[2] > 2
    said("1978 年底到 1981 年底，智利私人部门的外债从 59 亿美元增加到 126 亿美元，翻了一番多", P[0], P[1], P[2] * 1e9, P[3] * 1e9)
    said("1981 年，经常账户赤字达到 GNP 的 14\\%", *F["da85_14pc"])
    J, A = F["bo_jun13"], F["bo_aug5"]
    has("bo_jun13", "Sunday evening, June 13")
    assert day(A[1], month("bo_jun13", "June"), J[0]) == "Sunday"
    assert (dt.date(int(A[1]), 8, int(A[0])) - dt.date(int(A[1]), 6, int(J[0]) + 1)).days == A[2]   # 52 days
    said("1982 年 6 月 13 日星期日，比索贬值到每美元 46 比索", A[1], month("bo_jun13", "June"), J[0], J[1])
    has("bo_aug5", "crawling peg", "after its initiation")                       # 此后改回爬行钉住
    say("此后改回爬行钉住")
    said("8 月 5 日，外汇储备急降，失业率升到 20\\%", month("bo_aug5", "August"), A[0], F["bo_float"][0])
    E = F["da85_7480"]
    said("到 1983 年 1 月，官方汇率已在每美元 74—80 比索之间", E[3], month("da85_7480", "January"), E[1], E[2])
    said("1982 年实际 GNP 下降约 14\\%", F["da85_14gnp"][1], F["da85_14gnp"][0])
    B = F["bo_jan13"]
    assert B[1] == B[0] + 1                                                          # 次日
    has("bo_jan13", "bank holiday", "three major banks")
    assert F["da85_intervention"][1:] == [5, 3]                                     # 五家，三家
    said("1983 年 1 月 13 日，当局宣布次日银行放假", F["da85_intervention"][0], month("bo_jan13", "January"), B[0])
    D = F["da85_113"]
    said("1980 年底 11\\%，1981 年底 22\\%，1982 年底 47\\%，1983 年 5 月 113\\%", D[1], D[0], D[3], D[2], D[5], D[4], D[7],
         month("da85_113", "May"), D[6])
    has("da85_warned", "on their own")
    said("1983 年初，私人银行的外债还是被政府接了过去", F["da85_takeover"][0])
    g82, g83 = wdi(GROWTH, "CHL", 1982), wdi(GROWTH, "CHL", 1983)
    assert g82 < 0 and g83 < 0
    said("智利的 GDP 1982 年下降 11.5\\%，1983 年又降 4.9\\%", 1982, g82, 1983, g83)
    assert -g82 < F["da85_14gnp"][0], (g82, F["da85_14gnp"])            # the GDP fell less than the GNP
    said("1982 年的降幅比上面迪亚斯—亚历杭德罗说的 GNP 小", 1982)
    say("GNP 要从 GDP 里减去付给国外的利息等净要素支出，那一年利息正重（本书的解读）")
    has("bo_fiscal", "sustainable fiscal and monetary policies", "weak banking system")


def lost(F, Y, Q):
    said("Boughton 说，墨西哥以美元计的进口 1981—1983 年下降了三分之二，到 1987 年还压在低位", *F["bo_imports"])
    has("bo_imports", "two-thirds", "real wages", "more than a third")
    said("这些变化的幅度远远超出 1982 年任何人的预见", F["bo_foresaw"][0])
    P = F["bo_forecast"]
    has("bo_forecast", "zero growth in 1983")
    said("1982 年底基金组织人员的预测是，墨西哥 1983 年零增长，1984 年增长 3\\%，1985 年 6\\%", P[0], P[1], P[3], P[2], P[5], P[4])
    said("三年实际只增长了 2\\%，预测是 9\\%", F["bo_mexico2"][0], F["bo_mexico2"][1])
    assert 0 + P[2] + P[4] == F["bo_mexico2"][1]                                    # 0 + 3 + 6 = 9
    assert "constant 2015 US$" in data_meta(WDI)["definitions"][GDPPC]
    said("(a) 按 2015 年不变美元计的人均 GDP，1980 年为 100", 2015, 1980, 100)
    ix = {cc: index80(cc, 1990) for cc in ("ARG", "BRA", "MEX", "PER", "VEN", "CHL", "KOR")}
    low = min(range(1980, 1991), key=lambda y: index80("CHL", y))
    assert low == 1983
    said("1990 年的人均实际 GDP，阿根廷是 1980 年的 79.0\\%，巴西 95.0\\%，墨西哥 96.9\\%，秘鲁 71.3\\%，委内瑞拉 81.1\\%", 1990,
         1980, ix["ARG"], ix["BRA"], ix["MEX"], ix["PER"], ix["VEN"])
    said("智利在 1983 年跌到 85.9\\% 以后回升，1990 年是 114.3\\%；韩国是 233.6\\%", low, index80("CHL", low), 1990, ix["CHL"],
         ix["KOR"])
    kor = [wdi(GCF, "KOR", y) for y in range(1980, 1990)]
    assert min(kor) > 30
    said("墨西哥从 1981 年的 25.9\\% 降到 1983 年的 19.8\\%，阿根廷从 1980 年的 25.3\\% 降到 1985 年的 17.6\\%", 1981,
         wdi(GCF, "MEX", 1981), 1983, wdi(GCF, "MEX", 1983), 1980, wdi(GCF, "ARG", 1980), 1985, wdi(GCF, "ARG", 1985))
    said("韩国在 1980 年代一直在三成以上", 1980)
    # Ch 48 names this chapter for Argentina's debt: the archive's stock at the end of 1990 against 1981
    arg = arc(DOD, "ARG", 1990) / arc(DOD, "ARG", 1981) - 1
    assert 0.7 < arg < 0.8                                                          # 七成多
    said("按世界银行的存档，\\chref{ch:ratex}讲过的阿根廷外债，1990 年底是 622.3 亿美元，比 1981 年底多七成多", 1990,
         arc(DOD, "ARG", 1990), 1981)
    said("萨克斯 1986 年解释了投资为什么起不来", year_of("sachs1986_51"))
    has("sa86_overhang", "beyond its direct budgetary burden")
    has("sa86_citibank", "Citibank")
    has("sa86_believes", "first, and perhaps only")
    S = F["bo_seoul"]
    has("bo_seoul", "Seoul")
    said("1985 年 10 月 8 日，财政部长贝克", S[1], month("bo_seoul", "October"), S[0])
    has("bo_20bn", "next three years")
    said("把对主要债务国的支付从现在每年近 60 亿美元增加约 50\\%，要商业银行在三年里净增贷款约 200 亿美元", F["bo_6bn"][1] * 1e9,
         F["bo_6bn"][0], F["bo_20bn"][0] * 1e9)
    has("bo_mulford", "summer of 1985")
    has("bo_mulford_role", "Assistant Secretary for International Affairs")
    said("这个数是德拉罗西埃 1985 年夏天向财政部主管国际事务的助理部长提出的", F["bo_mulford"][0])
    has("bo_3pc", "If the goal could be achieved")
    said("目标即使达到，银行对 15 个重债国的贷款也只增加不到 3\\%", F["bo_3pc"][0], F["bo_3pc"][1])
    # the box of Korea and Brazil (Sachs's Table 4: Latin America Argentina, Brazil, ...; East Asia Indonesia, Korea, ...)
    T = F["sa85_t4_title"]
    has("sa85_t4_heads", "Cumulative current account deficit, 1970-80 (percentage of 1981 GDP)", "Debt-GDP ratio, 1981",
        "Debt-export ratio, 1981", "Debt service ratio, 1980-83")
    said("\\cmprow{1970—1980 年累计的经常账户赤字（占 1981 年 GDP）}{24.6\\%\\cite{sachs1985}}{22.8\\%\\cite{sachs1985}}", 1970,
         1980, T[1], F["sa85_t4_as_cad"][1], F["sa85_t4_la_cad"][1])
    said("\\cmprow{1981 年外债与 GDP 之比}{27.6\\%\\cite{sachs1985}}{26.1\\%\\cite{sachs1985}}", T[1],
         F["sa85_t4_as_dgdp"][1], F["sa85_t4_la_dgdp"][1])
    said("\\cmprow{1981 年外债与出口之比}{76.6\\%\\cite{sachs1985}}{298.7\\%\\cite{sachs1985}}", T[1],
         F["sa85_t4_as_dx"][1], F["sa85_t4_la_dx"][1])
    has("sa85_t4_ds_def", "plus the stock of short-term debt")
    said("\\cmprow{1980—1983 年的偿债率（含短期债的本金）}{90.1\\%\\cite{sachs1985}}{132.6\\%\\cite{sachs1985}}", T[2],
         1900 + T[3], F["sa85_t4_as_ds"][0], F["sa85_t4_la_ds"][1])
    said("\\cmprow{1990 年的人均实际 GDP（1980 年为 100）}{233.6（本书的计算）\\cite{wdi51}}{95.0（本书的计算）\\cite{wdi51}}", 1990,
         1980, 100, ix["KOR"], ix["BRA"])
    share = F["sa85_t4_as_dx"][1] / F["sa85_t4_la_dx"][1]
    assert 0.22 < share < 0.28 and abs(F["sa85_t4_as_dgdp"][1] - F["sa85_t4_la_dgdp"][1]) < 2
    said("按萨克斯 1985 年的表 4", year_of("sachs1985_51"), T[0])
    has("bo_fourth", "fourth-largest debtor in the world", "beginning of the decade")
    said("Boughton 说，韩国在 1980 年代初是世界第四大的债务国", Y["bo_fourth"])
    has("sa86_korea", "never lost the confidence", "clear signals")
    said("只是 1980 年代初收到明确的信号", F["sa86_korea"][0])
    K2, K3 = F["sa86_korea2"], F["sa86_korea3"]
    has("sa86_korea2", "total real consumption")
    said("韩国的全部实际消费 1979—1982 年每年只增长 2.2\\%，1975—1979 年是 12.5\\%", K2[0], 1900 + K2[1], K2[2], K2[4],
         1900 + K2[5], K2[3])
    said("贸易逆差 1979—1983 年缩小了 GNP 的 4.5 个百分点，只有 1980 年一年负增长，1983 年恢复了高增长", K3[1], K3[2], K3[0], K3[4],
         K3[5])
    T5 = F["sa85_tot"]
    said("萨克斯 1985 年说，1975—1983 年，墨西哥与委内瑞拉的贸易条件在改善", year_of("sachs1985_51"), T5[0], 1900 + T5[1])
    has("sa85_shocks", "positive (that is, beneficial) net shocks", "Korea and Thailand")


def brady(F, Y, Q):
    said("1983 年起与债务国一轮轮谈判以后", F["fd_1983"][0])
    C = F["fd_citicorp"]
    has("fd_citicorp", "first major bank to break ranks")
    said("1987 年 5 月，花旗公司第一个打破队形，为发展中国家贷款提了 33 亿美元的损失准备，超过它这类风险暴露的 30\\%", C[0],
         month("fd_citicorp", "May"), C[1] * 1e9, C[2])
    has("fd_1989", "almost 50 percent")
    said("到 1989 年底，货币中心银行平均的准备金已接近它们发展中国家贷款的一半", F["fd_1989"][0])
    said("萨克斯 1986 年已经主张减免", year_of("sachs1986_51"))
    has("sa86_two", "at least two circumstances")
    assert F["sa86_two"] == [2] == F["kr88_two"]
    said("1988 年在摘要里说", F["kr88_year"][0])
    has("kr88_choices", "finance the country", "forgive")
    has("kr88_option", "option value")
    has("kr88_distort", "go largely to creditors")
    said("国家每年能付的数在 0 到 100 之间均匀分布", 0, TOP)
    said("圆点是面值 80 与回购一半后的 40", BUY["D"], BUY["after"])
    assert BUY["after"] == BUY["D"] / 2
    said("1988 年指出了回购里的一个陷阱", year_of("br1988_51"))
    say("债务国用市场价格回购自己的债，付的是债务的平均价值，减掉的却是边际价值，而后者小于前者")
    has("br_average", "average value of debt")
    Bo = F["br_bolivia"]
    has("br_donated", "donated funds")
    assert round(100 * Bo[2] / Bo[4]) == Bo[3]
    said("1988 年 3 月，玻利维亚用别国捐的钱花了 3400 万美元，买回 6.70 亿美元商业银行债务中的 3.08 亿美元，即 46\\%", Bo[1],
         month("br_bolivia", "March"), Bo[0] * 1e6, Bo[4] * 1e6, Bo[2] * 1e6, Bo[3])
    C6, C11 = F["br_6cents"], F["br_11cents"]
    has("br_sept1986", "September 1986")
    assert np.isclose(C6[1] * C6[0] / 100, C6[2]) and np.isclose(C11[1] * C11[2] / 100, C11[3], atol=0.05)
    assert C11[1] == Bo[4] - Bo[2] and C6[1] == Bo[4]
    said("1986 年 9 月回购开始讨论的时候，它的债卖每美元 6 美分，6.70 亿美元的市值是 4020 万美元", F["br_sept1986"][0],
         month("br_sept1986", "September"), C6[0], C6[1] * 1e6, C6[2] * 1e6)
    said("回购以后，剩下的 3.62 亿美元卖 11 美分，市值 3980 万美元", C11[1] * 1e6, C11[2], C11[3] * 1e6)
    M = F["br_12pc"]
    assert np.isclose((C6[2] - C11[3]) * 1e6, M[0]) and np.isclose(100 * M[0] / (M[2] * 1e6), M[1], atol=0.05)
    assert round(100 * (C6[2] - C11[3]) / C6[2]) == F["br_halved"][0]
    said("面值几乎减半，市值只减了 1\\%，40 万美元的边际减债只是回购花费的 1.2\\%", F["br_halved"][0], M[0], M[1])
    has("br_thin", "thinness of the Bolivian debt market")
    say("他们也提醒，玻利维亚债务的市场很薄，这个算法要打些折扣")
    has("br_natural", "would go up after the repurchase")
    has("br_else", "something else", "severe hyperinflation in early 1986", "six-year slump")
    B = F["br_else"]
    assert B[-2:] == [1986, 1987], B
    said("他们也承认，债价上涨可能另有原因，比如玻利维亚 1986 年初结束了严重的恶性通胀，经济在六年的衰退以后于 1987 年恢复增长",
         B[-2], B[-1])
    has("br_post", "post-repurchase price")
    # ex:latamdebt-buyback
    D, X = BUY["D"], BUY["D"] - BUY["after"]
    b = buyback(D, X)
    said("国家能付的数 $Y$ 在 0 到 100 之间均匀分布，债务面值为 $D$ 时，债权人预期收回 $v(D)=\\E[\\min(D,Y)]=D-D^{2}/200$"
         "（$D\\le100$）", 0, TOP, 2 * TOP, TOP)
    said("（1）$D=80$ 时", D)
    said("（2）国家用自己的储备按市场价格买回 40", X)
    said("（1）$v(80)=80-6400/200=48$，价格 $48/80=0.60$，边际价值 $v'(80)=1-80/100=0.2$", D, D, D ** 2, 2 * TOP, value(D),
         value(D), D, value(D) / D, D, 1, D, TOP, marginal(D))
    said("（2）回购以后 $D=40$，$v(40)=40-1600/200=32$，价格 $32/40=0.80$，要付 $0.80\\times40=32$", D - X, D - X, D - X,
         (D - X) ** 2, 2 * TOP, b["after"], b["after"], D - X, b["price"], b["price"], X, b["cash"])
    said("（3）债权人原来预期收回 48，现在拿到 32 的现金，剩下的债还值 32，合计 64，多得 16；国家的预期偿付从 48 降到 32，少付 16，却先付了 "
         "32 的现金，净亏 16", b["before"], b["cash"], b["after"], b["cash"] + b["after"], b["creditors"], b["before"],
         b["after"], b["before"] - b["after"], b["cash"], b["country"])
    said("此时的边际价值是 $v'(40)=1-40/100=0.6$", D - X, 1, D - X, TOP, marginal(D - X))
    assert np.isclose(b["cash"], 2 * (b["before"] - b["after"])) and np.isclose(b["creditors"], b["cash"] / 2)
    said("这 32 的现金只换回 16 的减债", b["cash"], b["before"] - b["after"])
    say("另一半等于白送给了债权人")
    # Brady
    Bd = F["bd_date"]
    has("bd_date", "Friday")
    assert day(Bd[1], month("bd_date", "March"), Bd[0]) == "Friday"
    said("1989 年 3 月 10 日星期五", Bd[1], month("bd_date", "March"), Bd[0])
    has("bd_title", "Conference On Third World Debt", "Bretton Woods Committee")
    has("bd_sacrifices", "substantial sacrifices")
    assert F["bd_24bn"][1] == 2
    said("主要债务国的债务存量两年里减少了约 240 亿美元", F["bd_24bn"][0] * 1e9)
    has("bd_growth", "Capital flight")
    has("bd_reduction", "needs to involve debt reduction")
    has("bd_flight", "roughly comparable to their total debt")
    J = F["bo_jul23"]
    has("bo_jul23", "first Brady deal")
    said("1989 年 7 月 23 日，墨西哥与银行顾问委员会达成协议", J[1], month("bo_jul23", "July"), J[0])
    said("把贷款换成本金有十足担保的 30 年期债券", F["bo_menu"][0])
    has("bo_menu", "30-year bonds with fully colla")
    G = F["fd_191"]
    assert np.isclose(G[3] * G[2] / 100, G[4], atol=0.5)
    has("fd_cline", "William R. Cline")
    said("1989—1994 年的布雷迪协议，私人贷款人减免的债务约为 1910 亿美元未偿贷款的 32\\%", G[0], G[1], G[3] * 1e9, G[2])
    said("这约是 610 亿美元，涉及 18 个国家", G[4] * 1e9, G[5])
    has("fd_shareholders", "shareholders of lending banks")
    has("fd_nofail", "no money-center bank failed")
    # the deeper box
    # the deeper box: v'(D) = 1 - D/100 is the marginal value, below the average value v(D)/D for D > 0 (models() checks it)
    for Dx in np.linspace(1.0, TOP, 12):
        assert np.isclose(marginal(Dx), 1 - Dx / TOP, atol=1e-6) and marginal(Dx) < value(Dx) / Dx
    said("$v'(D)=1-D/100$ 是边际价值，只要 $D>0$", 1, TOP, 0)
    said("玻利维亚的数字放大了这个差别：平均价值约 6 美分", C6[0])
    has("br_almostnothing", "almost nothing")
    has("br_concessions", "incremental new loans and grants")
    has("fd_brady", "the IMF, the World Bank")
    has("fd_reforms", "economic reforms")
    has("kr88_contingent", "contingent on states of nature")


def debate(F, Y, Q):
    said("迪亚斯—亚历杭德罗 1984 年的论文开头就说", year_of("da1984_51"))
    has("da84_victims", "BLAMING VICTIMS")
    said("他说，拉美各政权 1980 年的过错各不相同", F["da84_sins"][0])
    said("变成了 1930 年代初以来前所未有的发展危机", F["da84_crisis"][0])
    has("da84_crisis", "breakdown of")
    has("kr84_head", "Paul R. Krugman")
    has("kr84_pale", "A major theme of this paper is the argument that")
    say("他说，论文的一个主要论点是，债务国的过错")
    said("债务国的过错比起 1979—1982 年的外部冲击是小巫见大巫", F["kr84_pale"][0], 1900 + F["kr84_pale"][1])
    has("kr84_tornado", "tornado", "Dorothy")
    has("kr84_tough", "Tough-minded Brazil and Chile", "spendthrift Mexico and wacko Argentina")
    said("论文把 1982—1983 年新贷款的骤减当作外生的", F["kr84_exogenous"][0], 1900 + F["kr84_exogenous"][1])
    has("kr84_irresponsible", "irresponsible policies")
    said("萨克斯 1985 年的结论相反。他说，1980 年代经济表现的成败", year_of("sachs1985_51"), F["sa85_notclosely"][0])
    has("sa85_exchange", "exchange rate management", "trade regime")
    has("sa85_inescapable", "inescapable conclusion")
    has("sa85_political", "political")
    has("sa85_rural", "urban and rural interests")
    has("bo_misapplied", "low-return investment projects")
    said("利率 1980—1981 年猛升时又调整得太慢", F["bo_misapplied"][0], 1900 + F["bo_misapplied"][1])
    has("bo_warning", "too muted and too late")
    S = F["bo_sachs89"]
    said("他引萨克斯 1989 年的话说，基金组织与债权国政府 1982 年以来的基本战略", S[0], S[2])
    said("他引 Dooley 1995 年的结论说", F["bo_dooley"][0])
    has("bo_dooley", "force the banks to continue to lend")
    said("他引 Lissakers 1991 年的书说，1980 年代初的基金组织", F["bo_lissakers"][0], F["bo_lissakers"][3])
    has("bo_basis2", "worse off than if they had just defaulted")
    Sa = F["bo_sachs86"]
    has("bo_sachs86", "better off repudiating")
    assert Sa[0] == year_of("sachs1986_51")
    said("萨克斯 1986 年还说过，债务国若像 1930 年代那样赖账", Sa[0], Sa[2])
    has("bo_question", "mutual benefit")
    has("bo_catastrophe", "a number of the major money-center banks", "exceeded their capital")
    has("bo_fundposition", "beneficial for its own sake")
    has("bo_fundview", "worse off")
    has("bo_vaubel", "extracts from the banks part of the gain")
    has("bo_access", "without a clear resolution")


def deeper(F, Y, Q):
    assert "chapter 7, 'The Mexican Crisis" in version("bo07_51")
    said("墨西哥 1982 年的经过主要据 Boughton 为基金组织写的官方史《静悄悄的革命》（2001 年）第 7 章", F["fd_aug12"][1],
         F["bo_copyright"][0], 7)
    has("bo_title", "Silent Revolution") if "Silent Revolution" in Q["bo_title"] else None
    has("bo_interviews", "interviews with Mexican and U.S. officials")
    has("bo_books", "do not always agree on the details")
    said("联邦存款保险公司的回顾说危机始于 8 月 12 日；Boughton 说通常的算法是 8 月 20 日", month("fd_aug12", "August"),
         F["fd_aug12"][0], month("bo_aug20", "August"), F["bo_aug20"][0])
    has("bo_week", "a week earlier")
    said("花旗公司 1987 年 5 月的准备金，联邦存款保险公司说是 33 亿美元，Boughton 说是 30 亿美元", F["fd_citicorp"][0],
         month("bo_citibank3", "May"), F["fd_citicorp"][1] * 1e9, F["bo_citibank3"][1] * 1e9)
    assert F["bo_citibank3"][0] == F["fd_citicorp"][0]
    said("智利钉住美元的日期，迪亚斯—亚历杭德罗写的是 1979 年 7 月，Boughton 写的是 6 月 29 日宣布", F["da85_july"][0],
         month("da85_july", "July"), month("bo_jun29", "June"), F["bo_jun29"][1])
    has("bo_seminar", "Central Bank of Chile Seminar, January 21–22")
    said("罗比切克 1980 年 1 月在智利中央银行研讨会上的讲话", F["bo_robichek"][0], month("bo_seminar", "January"))
    has("da85_public", "only public borrowing")
    Sa, Bo = F["sa88_april"], F["bo_23500"]
    has("bo_23500", "hyperinflationary 23,500 percent")
    said("玻利维亚恶性通胀的高峰，萨克斯说 1985 年 8 月达到 24,000\\%，Boughton 说下一届政府上台前的 12 个月是 23,500\\%", Sa[1],
         month("sa88_april", "August"), Sa[2], Bo[5], Bo[4])
    R = rates()
    avg = R.loc[[1981, 1982], "eurodollar6m_pct"].mean()
    L = F["fd_libor_avg"]
    said("1981 与 1982 年的 LIBOR，联邦存款保险公司引基金组织的《国际金融统计》说平均 15.8\\%；H.15 的六个月期欧洲美元利率两年平均约是 "
         "15.0\\%", L[2], L[3], L[4], avg)
    has("fd_libor_avg", "International Financial Statistics")
    has("sa85_t4_note", "DRI International Data Base")
    has("sa85_t4_exports", "exports of goods and services")
    said("萨克斯的表 4 用的是 DRI 国际数据库的年底债务总额", F["sa85_t4_title"][0])
    said("世界银行 1999 年 4 月版的世界发展指标数据库存档，它的出口还包括初次收入", 1999, 4)
    has("arcbx_name", "primary income")
    has("arcbx_primary", "production process", "financial assets", "natural resources")
    E = brazil()["bra82"]
    said("巴西 1981 年的比率按存档算是 302.5\\%（\\exref{ex:latamdebt-brazil}用四舍五入以后的数，算出 302.6\\%），萨克斯的表是 "
         "298.7\\%", 1981, 100 * E["d"], 100 * E["dp"], F["sa85_t4_la_dx"][1])
    assert round(100 * E["d"], 1) != round(100 * E["dp"], 1)                    # the two differ in the last digit
    K = brazil()["kor82"]
    said("韩国差得多，存档的比率是 124.1\\%，萨克斯的表是 76.6\\%", 100 * K["d"], F["sa85_t4_as_dx"][1])
    sachs_ratio = F["sa85_t4_as_dx"][1] / F["sa85_t4_la_dx"][1]                    # Korea against Brazil, Sachs
    arc_ratio = K["d"] / E["d"]                                                     # the same, the archive
    assert 0.23 < sachs_ratio < 0.27 and 0.37 < arc_ratio < 0.43                  # 约四分之一，约五分之二
    say("按萨克斯是巴西的约四分之一，按存档约五分之二（本书的计算）",
        "韩国的负担只有巴西的约四分之一（本书的计算）。换成世界银行的存档，这个比例约是五分之二（本书的计算）")
    m = re.search(r"外债从 (\d{4}) 年的 ([\d.]+) 亿美元增加到 (\d{4}) 年的 ([\d.]+) 亿美元", chapter("ch48_ratex"))
    for y, v in ((int(m.group(1)), float(m.group(2))), (int(m.group(3)), float(m.group(4)))):
        assert 0.003 < abs(arc(DOD, "ARG", y) / 1e8 / v - 1) < 0.03, y                 # 略有出入
    say("\\chref{ch:ratex}引的阿根廷外债用的是现行的世界发展指标，与存档的数字略有出入")
    said("布洛与罗戈夫、萨克斯与迪亚斯—亚历杭德罗 1984 年的论文", year_of("da1984_51"))
    has("kr88_borrowed", "borrowed from another version")
    said("克鲁格曼 1988 年的论文只读到 RePEc 上的摘要", F["kr88_year"][0])


def legacy(F, Y, Q):
    said("1980 年代换成了美元", F["fr_lost"][0])
    said("\\chref{ch:say}说过 1820 年代拉美的第一次违约", 1820)                                  # EVENTS
    said("1970 年代与 1980 年代初又走了一遍", F["fd_fed2"][0], F["fd_fed"][0])
    has("fd_fed2", "global recession", "helped to trigger the overall crisis")
    said("1994 年墨西哥再次出事", 1994)                                                         # EVENTS
    said("腓力二世的债权人 1575 年平均收回 62\\%，1596 年收回 80\\%", 1575, 62, 1596, 80)        # EVENTS
    assert 30 <= F["fd_191"][2] < 35
    say("布雷迪计划减免了约三成")
    B = F["br_bolivia"]
    cents = 100 * B[0] / B[2]                                                       # $34 million for $308 million
    assert round(cents) == F["br_11cents"][2]                                       # the post-repurchase price
    assert 0.85 < 1 - B[0] / B[2] < 0.9                                             # 近九成
    said("玻利维亚 1988 年回购的那部分，每美元只付约 11 美分，等于减了近九成", B[1], cents)
    has("bd_barrier", "substantial barrier to debt reduction")
    has("fd_reserves", "did not require that large reserves be set aside")
    has("fd_double", "more than dou")
    has("fd_forbearance", "regulatory forbearance")


def takeaways(F, Y, Q):
    # the takeaway repeats the key equation without its surplus n*
    assert "d_{t+1}=\\frac{1+i}{1+x}d_t-n_t" in EQ_DYN.replace("\\,", "")
    said("美元外债的动态是 $d_{t+1}=\\frac{1+i}{1+x}d_t-n_t$", 1, 1)
    said("分母是美元出口；1970 年代末 $i<x$，没有不含利息的赤字，债务按出口算就会自己变轻，1980 年代初 $i$ 升", F["fd_fed2"][0],
         F["fd_fed"][0])
    said("1982 年又遇上美元升值、商品与石油价格下跌", F["fd_aug12"][1])
    assert index80("KOR", 1990) > 200 and index80("BRA", 1990) < 100
    said("1990 年的人均收入是 1980 年的两倍多，巴西还低于 1980 年", 1990, 1980, 1980)
    said("布雷迪计划 1989 年转向减债", F["bd_date"][1])


def selfcheck(F, Y, Q):
    E = SELF
    said("$d=300\\%$，$i=10\\%$，$x=10\\%$，$n^{*}$ 是多少？$x=0$ 呢？", 100 * E["d"], 100 * E["i"], 100 * E["x"], 0)
    S = SACHS
    said("萨克斯 1986 年的例子里，债务占 GNP 的 60\\%，实际利率 8\\%，增长 4\\%。若利率降到 6\\%", year_of("sachs1986_51"),
         100 * S["debt"], 100 * S["r"], 100 * S["g"], 100 * S["r2"])
    said("按 Boughton 的说法，墨西哥 1982 年是哪一种", F["fd_aug12"][1])
    said("$D=60$ 时价格与边际价值各是多少", BUY["self"])
    assert nstar(E["i"], E["x"], E["d"]) == 0
    said("\\item $n^{*}=0$；$x=0$ 时 $n^{*}=0.10\\times300\\%=30\\%$，即出口的 30\\%。", 0, 0, E["i"], 100 * E["d"],
         100 * nstar(E["i"], 0, E["d"]), 100 * nstar(E["i"], 0, E["d"]))
    said("\\item $0.60\\times(0.06-0.04)=1.2\\%$ 的 GNP", S["debt"], S["r2"], S["g"], 100 * S["debt"] * (S["r2"] - S["g"]))
    D = BUY["self"]
    said("\\item $v(60)=60-3600/200=42$，价格 0.70，边际价值 0.4", D, D, D ** 2, 2 * TOP, value(D), value(D) / D, marginal(D))
    said("迪亚斯—亚历杭德罗与萨克斯怎样解释 1982 年以后拉美的危机？韩国的对照更支持哪一方？", F["fd_aug12"][1])
    say("韩国受的冲击不小，却没有重新安排债务，更支持萨克斯一方（本书的解读）")


def ending(F, Y, Q):
    said("席尔瓦·埃尔索格 1982—1986 年任财政部长", *F["bo_juarez"])
    has("bo_juarez", "always rejected it")
    has("bo_juarez2", "oil portrait of Benito Juárez", "Maximilian")
    said("华雷斯 1861 年暂停偿付外债，招来法国的入侵，1863 年马克西米利安被立为皇帝", *F["bo_juarez2"])
    S6, Sa = F["sa88_6pc"], F["sa88_april"]
    has("sa88_6pc", "nearly 6 percent of GNP")
    said("玻利维亚 1982—1984 年每年把将近 6\\% 的 GNP 作为资源净转移给外国债权人，1984 年 4 月陷入恶性通胀，1984 年年中外汇用光",
         S6[0], 1900 + S6[1], S6[2], Sa[0], month("sa88_april", "April"), F["sa88_ceased"][0])
    has("sa88_ceased", "In mid-1984", "ceased most foreign debt payments")
    assert tex_text().rstrip().endswith("是下一章的题目。" + NEXT)
    assert f"\\guidequestion{{{NEXT}}}" in chapter("ch52_hyperinflation")


TDS_FROM = 1979                    # the first year the archive gives the debt service of all five countries (Mexico's)


def figures_data() -> None:
    """What the figures and their captions assert of their data."""
    R = rates()
    assert R["eurodollar6m_pct"].idxmax() == 1981 and R["fedfunds_pct"].idxmax() == 1981
    rr = real_rate()
    assert rr.loc[1981:1984].min() > 6 and rr.loc[1971:1980].max() < 3.1
    for cc in ("ARG", "BRA", "CHL", "MEX", "KOR"):
        assert all(not np.isnan(arc(TDS, cc, y)) for y in range(TDS_FROM, 1991)), cc
    assert max(arc(TDS, cc, y) for cc in ("ARG", "BRA", "CHL", "MEX", "KOR") for y in range(TDS_FROM, 1991)) < 100
    for cc in ("ARG", "BRA", "CHL", "MEX", "PER", "VEN", "KOR"):
        assert all(not np.isnan(index80(cc, y)) for y in range(1975, 1996)), cc
    print(f"ok the data of the figures: {len(R)} years of H.15; the archive's debt service {TDS_FROM}-1990; WDI 1975-1995")


# ---------------------------------------------------------------------------------------------------
# 5. The book
def lives(F) -> list[tuple[str, int, int | None, str, str, str]]:
    """The life dates: words, birth, death (None: living), row of the name, the name as that row prints it, the
    heading of the record (in the bibliography items loc51 and gnd51)."""
    return [("Jesús Silva Herzog Flores，1935—2017", F["gnd_silva_d"][0], F["gnd_silva_d"][1], "gnd_silva",
             "Silva-Herzog Flores, Jesús", "Silva-Herzog Flores, Jesús"),
            ("Jacques de Larosière，1929 年生", F["loc_larosiere_d"][0], None, "loc_larosiere", "Larosière, Jacques de",
             "Larosière, Jacques de, 1929-"),
            ("Donald T. Regan，1918—2003", F["loc_regan_d"][0], F["loc_regan_e"][0], "loc_regan", "Regan, Donald T.",
             "Regan, Donald T."),
            ("L. William Seidman，1921—2009", F["loc_seidman"][0], F["loc_seidman"][1], "loc_seidman",
             "Seidman, Lewis William", "Seidman, Lewis William, 1921-2009"),
            ("Walter B. Wriston，1919—2005", F["loc_wriston"][1], F["loc_wriston"][3], "loc_wriston", "Walter B. Wriston",
             "Wriston, Walter B."),
            ("Jeffrey D. Sachs，1954 年生", F["loc_sachs_d"][0], None, "loc_sachs", "Sachs, Jeffrey", "Sachs, Jeffrey"),
            ("José López Portillo，1920—2004", F["loc_lopezportillo_d"][0], F["loc_lopezportillo_e"][0],
             "loc_lopezportillo", "López Portillo, José", "López Portillo, José"),
            ("Augusto Pinochet，1915—2006", F["loc_pinochet"][1], F["loc_pinochet"][3], "loc_pinochet",
             "Augusto José Ramón Pinochet Ugarte", "Pinochet Ugarte, Augusto"),
            ("Carlos F. Díaz-Alejandro，1937—1985", F["loc_diazalejandro"][0], F["loc_diazalejandro_e"][0],
             "loc_diazalejandro_h", "Díaz Alejandro, Carlos Federico", "Díaz Alejandro, Carlos Federico"),
            ("James A. Baker III，1930 年生", F["loc_baker_d"][0], None, "loc_baker", "Baker, James Addison",
             "Baker, James Addison, 1930-"),
            ("Paul Krugman，1953 年生", F["loc_krugman_d"][0], None, "loc_krugman", "Krugman, Paul R.", "Krugman, Paul R."),
            ("Nicholas F. Brady，1930 年生", F["loc_brady_d"][0], None, "loc_brady", "Brady, Nicholas F.",
             "Brady, Nicholas F."),
            ("Benito Juárez，1806—1872", F["loc_juarez"][0], F["loc_juarez"][1], "loc_juarez", "Juárez, Benito",
             "Juárez, Benito, 1806-1872")]


# the persons whose records give no dates: words, row
UNDATED = [("E. Walter Robichek，生卒年未详", "loc_robichek", "Robichek, E. Walter"),
           ("Jeremy Bulow，生卒年未详", "loc_bulow", "Bulow, Jeremy")]
# the life dates other chapters give (checked there against their records): words, chapter
OTHER_LIVES = [("Paul A. Volcker，1927—2019", "ch45_monetarism"),
               ("Arthur F. Burns，1904—1987", "ch49_credibility"),
               ("Kenneth S. Rogoff，1953 年生", "ch49_credibility")]
# what other chapters tell: (words of this chapter, chapter where it is told, words there)
EVENTS = [("\\chref{ch:oil}讲过，1974 年石油输出国的盈余约 700 亿美元", "ch47_oil", "OPEC 国家的经常账户盈余 1974 年约 700 亿美元"),
          ("大部分经由国际银行转贷出去", "ch47_oil", "大部分经欧洲货币市场与银行借了出去"),
          ("巴西与墨西哥在进口替代的年代里增长并不慢", "ch41_development", "巴西与墨西哥在进口替代的年代里增长并不慢"),
          ("账到 1980 年以后才来", "ch41_development", "账在后来才来，1980 年以后"),
          ("\\chref{ch:budget}的式~\\eqref{eq:budget-dynamics} 管的是政府的本币债务", "ch50_budget",
           "\\label{eq:budget-dynamics}"),
          ("只是 $r$ 换成美元利率 $i$，$g$ 换成美元出口的增长 $x$", "ch50_budget",
           "b_{t+1}=\\frac{1+r}{1+g}\\,b_t-s_t,\\qquad s^{*}=\\frac{r-g}{1+g}\\,b"),
          ("对借美元的政府，$r$ 是美元利率再加上本币的贬值", "ch50_budget",
           "对借美元的政府，式~\\eqref{eq:budget-dynamics} 里的 $r$ 是美元的利率再加上本币的贬值"),
          ("联邦基金利率按年平均 1979 年是 11.2\\%，1981 年升到 16.4\\%", "ch49_credibility",
           "1979 年约为 11.2\\%，1981 年升到约 16.4\\%"),
          ("\\chref{ch:periphery}说，阿根廷用纸比索的收入还黄金的债，比索一贬值，债务就变重", "ch24_periphery",
           "纸比索一贬值，用黄金还债的能力就受损"),
          ("\\chref{ch:say}说过 1820 年代拉美的第一次违约", "ch20_say", "1820 年代拉丁美洲的违约，是这个地区一连串主权债务危机的第一次"),
          ("中心国家利率低时资本流向边缘，利率回升时边缘陷入困境", "ch20_say", "中心国家利率低，资本流向边缘；中心国家利率回升，边缘国家陷入困境"),
          ("1994 年墨西哥再次出事，是\\chref{ch:emcrises}的题目", "ch61_emcrises", "墨西哥（1994）"),
          ("\\chref{ch:silver}说，腓力二世的债权人 1575 年平均收回 62\\%，1596 年收回 80\\%", "ch13_silver",
           "1575 年平均收回 62\\%，1596 年收回 80\\%"),
          ("后来的主权债券重组、交换要约与拒绝参加重组的债权人，在\\chref{ch:eurocrisis}", "ch69_eurocrisis",
           "\\label{ch:eurocrisis}"),
          ("\\chref{ch:mesopotamia}说，米沙鲁姆诏令免的多是欠王室、还不清的债，免掉它可以让借款人重新有干活的理由", "ch06_mesopotamia",
           "米沙鲁姆诏令免的多是欠王室、还不清的债；一笔永远收不回来的债不值多少，免掉它可以让借款人重新有干活的理由"),
          ("银行的问题怎样被时间消化，\\chref{ch:japanbubble}还会遇到", "ch58_japanbubble", "\\label{ch:japanbubble}"),
          ("\\chref{ch:ratex}引的阿根廷外债用的是现行的世界发展指标", "ch48_ratex", "按世界发展指标，外债从 1978 年的"),
          (NEXT, "ch52_hyperinflation", f"\\guidequestion{{{NEXT}}}")]
# the chapters this one names, and where their labels are
LATER = {"ch:oil": "ch47_oil", "ch:credibility": "ch49_credibility", "ch:development": "ch41_development",
         "ch:budget": "ch50_budget", "ch:periphery": "ch24_periphery", "ch:say": "ch20_say",
         "ch:emcrises": "ch61_emcrises", "ch:silver": "ch13_silver", "ch:eurocrisis": "ch69_eurocrisis",
         "ch:mesopotamia": "ch06_mesopotamia", "ch:japanbubble": "ch58_japanbubble", "ch:ratex": "ch48_ratex"}
# the chapters that point here
POINTERS = ("ch01_intro", "ch06_mesopotamia", "ch13_silver", "ch20_say", "ch24_periphery", "ch41_development",
            "ch47_oil", "ch48_ratex", "ch49_credibility")


def book(F, Q):
    """Life dates and what other chapters tell."""
    t = tex_text()
    L = lives(F)
    for words, born, died, name_row, name, heading in L:
        assert words in t, words
        assert name in Q[name_row] or name == heading, (name_row, Q[name_row])   # the person of the record
        assert (f"{born:.0f}—{died:.0f}" if died else f"{born:.0f} 年生") in words, words
        COVERED.append(words)
    # the rows of each person come from one record
    for a, b in (("loc_larosiere", "loc_larosiere_d"), ("loc_regan", "loc_regan_d"), ("loc_regan", "loc_regan_e"),
                 ("loc_sachs", "loc_sachs_d"), ("loc_lopezportillo", "loc_lopezportillo_d"),
                 ("loc_lopezportillo", "loc_lopezportillo_e"), ("loc_diazalejandro", "loc_diazalejandro_e"),
                 ("loc_diazalejandro", "loc_diazalejandro_h"), ("loc_baker", "loc_baker_d"),
                 ("loc_krugman", "loc_krugman_d"), ("loc_brady", "loc_brady_d"), ("loc_brady", "loc_brady_ns"),
                 ("gnd_silva", "gnd_silva_d")):
        assert column("file")[a] == column("file")[b], (a, b)
    has("loc_larosiere", "Larosière, Jacques de, 1929-")
    has("loc_wriston", "b. August 3, 1919", "d. Jan. 19, 2005")
    has("loc_pinochet", "b. Nov. 25, 1915", "d. Dec. 10, 2006")
    has("loc_diazalejandro", "(b. 1937")
    has("loc_diazalejandro_e", "(d. 1985)")
    # Brady's record: the death date 1930-03-27 comes from a namesake who died before he was born (11 April 1930)
    has("loc_brady_ns", "died March 27, 1930")
    Bd, Ns = F["loc_brady_d"], F["loc_brady_ns"]
    assert dt.date(int(Ns[1]), 3, int(Ns[0])) < dt.date(int(Bd[0]), int(Bd[1]), int(Bd[2]))
    for words, row, heading in UNDATED:
        assert words in t and not re.search(r"\d", Q[row]), (words, row)        # the record gives no dates
        COVERED.append(words)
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
        assert re.search(r"\\(?:chref|ref|nameref)\{ch:latamdebt\}|ch:latamdebt\}", chapter(ch)), ch
    print(f"ok {len(L) + len(UNDATED) + len(OTHER_LIVES)} persons, {len(EVENTS)} statements of other chapters, "
          f"{len(LATER)} other chapters named")


# the bibliography item of each document of the snapshots (the authority records: loc51, gnd51)
ITEM_OF = {"bofront_51": "boughton2001", "bo06_51": "boughton2001", "bo07_51": "boughton2001",
           "bo08_51": "boughton2001", "bo10_51": "boughton2001", "bo11_51": "boughton2001", "bo12_51": "boughton2001",
           "fdic1997_51": "fdic1997", "frh_51": "simsromero2013", "kr88_51": "krugman1988", "brady_51": "brady1989",
           "da1984_51": "dalejandro1984", "sachs1985_51": "sachs1985", "sachs1986_51": "sachs1986",
           "br1988_51": "bulowrogoff1988", "sachs1988_51": "sachs1988", "da1985_51": "dalejandro1985",
           "wdimeta_51": "wdi51", "arcmeta_51": "wdi51", "arcbxmeta_51": "wdi51", "frbdisc_51": "h15data",
           "h15_51": "h15data", "wdigdppc_51": "wdi51", "wdigcf_51": "wdi51", "wdigrowth_51": "wdi51",
           "arcdod_51": "wdi51", "arcbx_51": "wdi51", "arctds_51": "wdi51", "arcsrc_51": "wdi51", "wdisrc_51": "wdi51",
           "gnd_silva51": "gnd51"}
# the sources of each item whose pages it names (printed pages and PDF pages)
PAGES = {"fdic1997": ("fdic1997_51",), "dalejandro1985": ("da1985_51",), "sachs1985": ("sachs1985_51",),
         "sachs1986": ("sachs1986_51",), "bulowrogoff1988": ("br1988_51",), "sachs1988": ("sachs1988_51",)}
OWN = {"boughton2001", "fdic1997", "simsromero2013", "krugman1988", "brady1989", "dalejandro1984", "krugman1984", "sachs1985",
       "sachs1986", "bulowrogoff1988", "sachs1988", "dalejandro1985", "h15data", "wdi51", "loc51", "gnd51"}
OTHERS = {"bis1975", "loc45", "loc46", "loc49", "erp2000c", "wdi49"}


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


def printed(*srcs: str, rows: set[str] | None = None) -> str:
    """The printed pages of the rows of the sources (their juan columns begin 'p. N' or 'pp. N-M')."""
    ps = []
    for r in _rows().itertuples():
        if r.file in srcs and (rows is None or r.id in rows):
            m_ = re.match(r"pp?\. (\d+)(?:-(\d+))?\b", r.juan)
            if m_:
                ps += range(int(m_.group(1)), int(m_.group(2) or m_.group(1)) + 1)
    return runs(ps)


def pdf(*srcs: str, rows: set[str] | None = None) -> str:
    """The PDF pages of the rows of the sources."""
    ps = []
    for r in _rows().itertuples():
        if r.file in srcs and (rows is None or r.id in rows):
            for a, b in re.findall(r"PDF pp?\. (\d+)(?:-(\d+))?", r.juan):
                ps += range(int(a), int(b or a) + 1)
    return runs(ps)


def block() -> tuple[str, dict[str, str], dict[str, str]]:
    """The bibliography block of Chapter 51, its items and all items of the bibliography."""
    bib = (ROOT / "references_zh.tex").read_text(encoding="utf-8")
    start = bib.index("% ---- 第 51 章")
    following = re.search(r"^% ---- 第 \d+ 章", bib[start + 1:], re.MULTILINE)
    end = start + 1 + following.start() if following else bib.index("\\end{thebibliography}")
    text = bib[start:end]
    assert bib.index("% ---- 第 50 章") < start
    items = {m_.group(1): m_.group(2) for m_ in re.finditer(r"\\bibitem\{([^}]+)\}(.*)", text)}
    allitems = {m_.group(1): m_.group(2) for m_ in re.finditer(r"\\bibitem\{([^}]+)\}(.*)", bib)}
    return text, items, allitems


def documents() -> dict[str, dict]:
    """Every document of the three snapshots of data/fetch/latamdebt51.py."""
    out = dict(meta()["sources"])
    for name in (RATES, WDI):
        for key, src in data_meta(name)["documents"].items():
            assert key not in out or out[key]["sha256"] == src["sha256"], key
            out[key] = src
    return out


def unescape(s: str) -> str:
    return re.sub(r"\\([$%&_#~])", r"\1", re.sub(r"\\url\{([^}]*)\}", r"\1", s)).replace("--", "-")


def witnesses(F, Q):
    """The licences and the bibliography block of the chapter."""
    lic = meta()["license"]
    for rid in ("bo_copyright", "wdi_license", "wdi_license_url", "arc_license", "arcbx_license", "frb_public"):
        assert re.search(r"\(rows? [^)]*\b" + rid + r"\b", lic), rid
    assert Q["frb_public"] in lic and Q["bo_copyright"] in lic
    for words in ("17 U.S.C. § 105", "used only to check the quotations", "CC BY-4.0", "public domain",
                  "no photographs are used"):
        assert words in lic, words
    assert "CC BY 4.0" in data_meta(WDI)["license"] and Q["frb_public"] in data_meta(RATES)["license"]
    text, items, allitems = block()
    assert FETCH.replace("_", "\\_") in text or FETCH in text
    for n in ("latamdebt\\_facts", "latamdebt\\_rates", "latamdebt\\_wdi"):
        assert n in text, n
    assert f"共 {len(items)} 条" in text
    assert set(items) == OWN, sorted(set(items) ^ OWN)
    assert "©2001 International Monetary Fund" in items["boughton2001"] and "1-55775-971-5" in items["boughton2001"]
    for key in ("fdic1997", "brady1989"):
        assert "17 U.S.C. § 105" in items[key], key
    for key in ("dalejandro1984", "sachs1985", "sachs1986", "bulowrogoff1988", "sachs1988"):
        assert "页面图像" in items[key] and "pdftoppm" in items[key], key
    assert "只用来核对引文" in items["dalejandro1985"]
    assert "CC BY 4.0" in items["wdi51"] and "1999 Apr" in items["wdi51"] and "2026-11-11" in items["wdi51"]
    assert Q["frb_public"] in unescape(items["h15data"])
    assert "公共数据" in items["loc51"] and "公共数据" in items["gnd51"]
    assert "摘要" in items["krugman1988"] and "借自" in items["krugman1988"]
    # every document is named by its URL and SHA-256 (the authority records by their URLs)
    for key, s in documents().items():
        auth = key.startswith("loc_")
        item = "loc51" if auth else ITEM_OF[key]
        body = items.get(item) or allitems[item]
        assert unescape(s["url"]) in unescape(body), key
        if not auth:
            assert s["sha256"] in body, key
    assert set(ITEM_OF) == {k for k in documents() if not k.startswith("loc_")}
    # the pages of each work, as the snapshot's rows have them
    for key, srcs in PAGES.items():
        words = f"第 {printed(*srcs)} 页（PDF 第 {pdf(*srcs)} 页）"
        assert words in items[key], (key, words)
    kr84 = {r for r in Q if r.startswith("kr84_")}
    words = f"第 {printed('da1984_51', rows=kr84)} 页（PDF 第 {pdf('da1984_51', rows=kr84)} 页）"
    assert words in items["krugman1984"], words
    da84 = {r for r in Q if r.startswith("da84_") and r != "da84_title"}
    words = f"第 {printed('da1984_51', rows=da84)} 页（PDF 第 {pdf('da1984_51', rows=da84)} 页）"
    assert words in items["dalejandro1984"], words
    bo = ("bo06_51", "bo07_51", "bo08_51", "bo10_51", "bo11_51", "bo12_51")
    assert f"第 {printed(*bo)} 页" in items["boughton2001"]
    for words, born, died, name_row, name, heading in lives(F):
        assert heading in unescape(items["gnd51" if name_row.startswith("gnd") else "loc51"]), heading
    for words, row, heading in UNDATED:
        assert heading in items["loc51"], heading
    # the titles of the works as the documents print them
    for rid, key, words in (("bo_title", "boughton2001", "The International Monetary Fund 1979–1989"),
                            ("fd_chapter", "fdic1997", "The LDC Debt Crisis"),
                            ("fd_title", "fdic1997", "An Examination of the Banking Crises of the 1980s and Early 1990s"),
                            ("fr_title", "simsromero2013", "Latin American Debt Crisis of the 1980s"),
                            ("kr88_title", "krugman1988", "Financing vs. forgiving a debt overhang"),
                            ("da84_title", "dalejandro1984", "I Don't Think We Are in Kansas Anymore"),
                            ("sa85_title", "sachs1985", "External Debt and Macroeconomic Performance in Latin America "
                                                        "and East Asia"),
                            ("sa86_title", "sachs1986", "Managing the LDC Debt Crisis"),
                            ("br_title", "bulowrogoff1988", "The Buyback Boondoggle"),
                            ("sa88_title", "sachs1988", "Comprehensive Debt Retirement: The Bolivian Example"),
                            ("da85_title", "dalejandro1985", "GOOD-BYE FINANCIAL REPRESSION, HELLO FINANCIAL CRASH")):
        has(rid, words)
        assert words.replace("–", "-").lower() in unescape(items.get(key) or allitems[key]).lower(), (rid, key)
    has("bd_nb", "NB-169")
    assert "NB-169" in items["brady1989"]
    has("fr_written", "November 22, 2013")
    has("fr_authors", "Jocelyn Sims and Jessie Romero")
    has("kr88_journal", "vol. 29(3), pages 253-268")
    has("da85_journal", "Journal of Development Economics 19 (1985) 1-24")
    has("br_authors", "JEREMY BULOW", "KENNETH ROGOFF")
    has("sa84_head", "Jeffrey D. Sachs")
    has("bo_isbn", "1-55775-971-5")
    cited = {k.strip() for c in re.findall(r"\\cite\{([^}]+)\}", tex_text()) for k in c.split(",")}
    assert cited <= set(allitems), sorted(cited - set(allitems))
    own = set(items)
    others = cited - own
    assert others == OTHERS, sorted(others ^ OTHERS)
    assert own <= cited, sorted(own - cited)
    for key, words in (("loc45", "Volcker, Paul A."), ("loc46", "Burns, Arthur F."), ("loc49", "Rogoff, Kenneth S.")):
        assert words in allitems[key], (key, words)
    print(f"ok {len(cited)} works cited, {len(items)} in the bibliography block of Chapter 51")


MARKERS = {"本书的解读": 7, "本书的计算": 17, "本书的推导": 5, "本书的概括": 3}


def counts() -> None:
    """The editor's limits: “不能” at most about a dozen; the forbidden words; who decided and who paid stated; the two
    debates left open; the boxes."""
    t = tex_text()
    main_ = re.sub(r"\\begin\{deeper\}\[史料说明\].*?\\end\{deeper\}", "", t, flags=re.DOTALL)
    n = t.count("不能")
    print(f"ok “不能” {n} times")
    assert n <= 12, n
    for words in ("本书没有找到", "没能取得", "没有取得", "没有读到", "没有读", "无法访问"):
        assert words not in main_, words                                          # only in the 史料说明
    narrative = re.sub(r"“[^”]*”", "", t)
    for bad in ("这一节回答", "不是因为", "而是", "详见", "\\textsc", "\\underline", "\\clearpage", "值得注意", "如前所述"):
        assert bad not in narrative, bad
    assert not re.search(r"(?<![意看])见\\(?:chref|secref|figref|tabref|exref|eqref)", t)
    # who decided and who paid
    for words in ("谁作的决定？1982 年 11 月 16 日", "代价落在谁身上？调整的代价比谁预料的都大"):
        assert words in main_, words
    assert main_.count("代价落在谁身上？") == 1 and main_.count("谁作的决定？") == 1
    # documents are not the subjects of sentences: the author is named
    for bad in ("报告说", "演讲说", "演说说", "论文说", "书里说", "表说", "网页说", "年报说", "备忘录说", "电报说", "新闻稿也说",
                "文集说", "记录说", "法律说", "讲话说", "信说", "回顾说危机", "官方史说", "摘要说"):
        assert bad not in main_, bad
    # at most one source frame (按……的说法、转述……) in a sentence
    frame = re.compile(r"按[^，。；“”]{0,40}?的(?:说法|转述|解释|估计|叙述|描述|判断|概括|统计|数|记录|计算|整理|表|指数)")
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
        assert s.count("；") <= 1 or s.startswith("\\guideprereq{"), s          # the list of chapters is no sentence
    # the boxes the editor asks for
    assert t.count("\\begin{compare}") == 2 and t.count("\\begin{case}") == 1 and t.count("\\begin{pitfall}") == 0
    assert t.count("\\begin{deeper}[史料说明]") == 1 and t.count("\\begin{deeper}") == 2
    assert t.count("\\begin{keyeq}") == 1 and t.count("\\begin{equation}") == 0
    assert t.count("\\begin{example}") == 2 and t.count("\\fig{") == 3
    assert t.count(GUIDE) == 2
    # the neighbours' topics: a clause or a sentence each
    for label in ("ch:emcrises", "ch:eurocrisis", "ch:japanbubble", "ch:mesopotamia", "ch:silver", "ch:say",
                  "ch:periphery", "ch:development", "ch:ratex", "ch:oil"):
        assert t.count(f"\\chref{{{label}}}") <= 2, label
    # what other chapters own is not retold: hyperinflation and its stabilisation, the Asian crisis, the euro crisis's
    # collective action clauses, the fiscal theory of the price level
    for bad in ("集体行动条款", "价格水平的财政理论", "亚洲金融危机", "货币局"):
        assert bad not in t, bad


def main() -> None:
    df = _rows()
    F, Y, Q = facts(), years(), quotes()
    check_readings(df)
    check_text(df)
    for part in (guide, opening, world, arithmetic_section, example_brazil, y1982, chile, lost, brady, debate, deeper,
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
