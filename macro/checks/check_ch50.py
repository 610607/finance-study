"""Chapter 50 (政府预算约束：李嘉图等价与不愉快的算术): every number and every quotation in zh/ch50_budget.tex.

    python3 checks/check_ch50.py

Inputs:
  budget_facts                  quotations of the chapter's sources with their page: the Considerazioni finali of the
                                Banca d'Italia on 1980 (30 May 1981), its web page and the Bank's terms; Signorini's
                                speech of 24 November 2025 on the Bank's autonomy; Balassone, Francese and Pace
                                (Quaderni di Storia Economica 11, 2011); Sargent and Wallace (1981; the equations, the
                                parameters and the policies on page images) and its web page; Ricardo's 'Funding System'
                                (Works, 1888, the Internet Archive's text layer, checked on page images); Barro (1974,
                                a JSTOR download read on page images); Modigliani's Nobel lecture (1985); Howe's Budget
                                statement of 26 March 1980 (The Fiscal Stance, Hansard); the Economic Report of the
                                President of 1984; the pages of AMECO and of the Commission's legal notice; the records
                                of the persons named (Library of Congress). data/fetch/verify_web_quotes.py checks the
                                quotations against the documents; data/fetch/budget50.py fetches them
  budget_us_1946_1985           ERP 2000, tables B-76, B-77 and B-78: receipts, outlays, the surplus, the debt held by
                                the public, GDP and net interest of the federal government, fiscal years 1946-1985
  budget_italy_1969_1998        AMECO: Italy's general government debt (% of GDP), GDP at current prices, the long-term
                                interest rate, and the net lending and interest of general government
  zh/ch01 ... ch75              the statements of other chapters that this chapter repeats (EVENTS); the chapters that
                                point here (POINTERS)

This script

1. reads the numbers of every row from its quotation by the rules of READINGS and compares them with the value
   column; the misreadings of the text layers and the misprints of the sources are listed in MISPRINTS;
2. finds every “…” of the text among the renderings of TRANSLATIONS, and the words of the source each one renders
   (KEYWORDS) in the rows; the quotations stay short;
3. checks each number of the text with said(): the phrase is in the text and each number is the value of a row, a
   value of the data snapshots, a teaching input, or arithmetic on them (the four examples; the decomposition of the
   American debt; Sargent and Wallace's example solved with scipy.optimize.fsolve; the maximum of the stationary
   seigniorage found with scipy.optimize.minimize_scalar); every Arabic number of the text must lie in a phrase said()
   read (coverage()); every chain a = b of plain arithmetic in the text's math holds (arithmetic());
4. checks the key equations as printed and the claims made of them on random numbers (models(): the debt dynamics,
   the stabilising surplus, the present value of the surpluses, the decomposition of the ERP's ratio, Ricardian
   equivalence with scipy.optimize.minimize_scalar), the data of the figures (figsrc/fig_ch50.py imports the model and
   the data from here), the life dates against the authority records, what other chapters tell, the licences and the
   bibliography block of Chapter 50;
5. lists the rows no "% 据:" anchor of the text names (common.anchors).

Set CH50_TEX to a scratch copy of the chapter to run the checks on it (mutation tests).
"""
from __future__ import annotations
import datetime as dt
import math
import os
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import fsolve, minimize_scalar
from common import ROOT, anchors, load_snapshot, quoted

TEX = Path(os.environ.get("CH50_TEX", ROOT / "zh" / "ch50_budget.tex"))   # a scratch copy for mutation tests
GUIDE = "政府债务最终靠什么偿还：未来的税、通胀，还是违约？"
PREV = GUIDE                                        # Chapter 49's NEXT
NEXT = "美国加息怎样把拉美拖进十年停滞？"               # Chapter 51's question
FETCH = "data/fetch/budget50.py"
US, IT = "budget_us_1946_1985", "budget_italy_1969_1998"
DATA = {US: FETCH, IT: FETCH}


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
    df, m = load_snapshot("budget_facts", dtype=str, keep_default_na=False)
    assert 50 in m["used_in"] and m["fetch"] == FETCH
    assert df["id"].is_unique
    return df


@lru_cache(maxsize=None)
def meta() -> dict:
    return load_snapshot("budget_facts")[1]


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
    assert 50 in m["used_in"] and m["fetch"] == DATA[name], name
    return df


@lru_cache(maxsize=None)
def data_meta(name: str) -> dict:
    return load_snapshot(name)[1]


# ---------------------------------------------------------------------------------------------------
# 1. Readings of the numbers (the same rules wrote the value column when the snapshot was built)
SMALL = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
         "ten": 10, "twenty": 20, "forty": 40, "dieci": 10, "venti": 20}
ORDINAL = {"ventesimo": 20}


def cardinal(s: str) -> float:
    """An English or Italian cardinal: 'forty-five', 'venti'."""
    return float(sum(SMALL.get(w, 0) for w in s.lower().replace("-", " ").split()))


def ordinal(s: str) -> float:
    """An Italian ordinal: 'ventesimo'."""
    return float(ORDINAL[s.lower()])


def half(s: str) -> float:
    """A figure with a vulgar half: '8½' is 8.5."""
    return float(s.replace("½", ".5"))


def figure(s: str) -> float:
    """'1,000', '30.5', '.28', '-0.15' and full-width digits."""
    return float(unicodedata.normalize("NFKC", s).replace(",", "").replace("−", "-"))


def spaced(s: str) -> float:
    """A figure of a title page set in spaced capitals: '3 0' is 30."""
    return float(s.replace(" ", ""))


def italian(s: str) -> float:
    """An Italian figure whose point separates thousands: '12.000' is 12000."""
    return float(s.replace(".", ""))


def itdec(s: str) -> float:
    """An Italian decimal: '3,2' is 3.2."""
    return float(s.replace(",", "."))


def prepare(text: str) -> str:
    """A quotation ready for its figures: the Unicode compatibility forms (full-width digits)."""
    return unicodedata.normalize("NFKC", text)


# a figure with its sign: a minus that follows no letter, digit, bracket, per cent sign or point
FIGURES = re.compile(r"((?<![\w)%.,])[-−])?(\d[\d,]*(?:\.\d+)?|\.\d+)")
HOW = {"num": figure, "card": cardinal, "ord": ordinal, "half": half, "spaced": spaced, "it": italian,
       "itdec": itdec}
# id -> [(phrase, how)], in order. A phrase 'context|word' is searched as a whole and read from `word`. Rows not
# listed are read with all the figures of the prepared quotation, with their signs; an empty list reads nothing.
READINGS: dict[str, list[tuple[str, str]]] = {
    "cf_title": [("G I O R N O |3 0", "spaced"), ("M AG G I O |1 9 8 1", "spaced"), ("ANNO |1980", "num")],
    "cf_q1": [("del |1981", "num"), ("i |12.000", "it"), ("a |4.000", "it")],
    "sg_1993": [("nel |1993", "num")],
    "sg_primary": [("il |3,2", "itdec")],
    "sg_60_120": [("il |60", "num"), ("nel |1982", "num"), ("il |120", "num"), ("nel |1994", "num")],
    "sg_20days": [("fino a |venti", "card")],
    "sg_8000": [("di |8.000", "it"), ("dell'|1", "num")],
    "sg_jan24": [("il |24", "num"), ("gennaio |1983", "num"), ("il |ventesimo", "ord")],
    "bf_down": [("from |11.4", "num"), ("in |1989", "num"), ("to |2.7", "num"), ("in |1997", "num"), ("to |1.7", "num"),
                ("in |1999", "num"), ("almost |6", "num"), ("over |1989", "num"), ("-|1999", "num"),
                ("by |2½", "half")],
    "sw_eq4": [("(|4", "num")],
    "sw_eq10": [("(|10", "num"), ("Cagan (|1956", "num")],
    "ri_third": [("at |5", "num"), ("of |200,000", "num"), ("to |20", "num"), ("in |forty-five", "card"),
                 ("raise |1,200,000", "num"), ("of |20", "num"), ("in |forty-five", "card")],
    "ri_economy": [("for |20", "num"), ("payment, |1", "num"), ("or |1,200,000", "num"), ("for |forty-five", "card")],
    "hw_4pc": [("than |4", "num"), ("in |1980", "num"), ("-|81", "num"), ("about £|8½", "half")],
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


# the misreadings of the text layers and the misprints of the sources, each printed in the quotation and named in the
# snapshot's notes with its row: (row, as printed in the quotation, the words of the notes that name it)
MISPRINTS = [("sg_1993", "nel 199319", "'nel 199319' for 'nel 1993'"),
             ("sg_60_120", "nel 199426", "'nel 199426' for 'nel 1994'"),
             ("ec_twothirds", "twothirds", "'twothirds' for 'two-thirds'"),
             ("ec_date", "D.C,", "'D.C,' for 'D.C.,'"),
             ("ri_third", "/.", "'/.' for 'l.'"),
             ("ri_economy", "/.", "'/.' for 'l.'"),
             ("ri_20000", "/.", "'/.' for 'l.'"),
             ("ri_son", "/.", "'/.' for 'l.'"),
             ("sw_mtable", "0.1202", "'0.1202' for '0.1448'"),
             ("sw_lmtable", "0.1641", "'0.1641' for '0.1645'")]
N_QUOTED = 83
IMAGES = ("sw1981img_50", "barro1974img_50")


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
        assert f"{rid}:" in notes or f"{rid}," in notes or f"{rid} and" in notes, rid   # the notes say how it is read
    assert set(src) == set(df["file"]), sorted(set(src) ^ set(df["file"]))
    # the rows read on page images name a scan without a text layer (or a layer read as if it had none), and the notes
    # say they were read by eye
    for key, s in src.items():
        assert (s["format"] == "image") == (key in IMAGES), key
        if s["format"] == "image":
            assert "without a text layer" in s["version"] and "pdftoppm" in s["version"], key
            assert key in notes, key
    assert "every quotation and number was read on the image" in notes
    # the text layer of Barro's copy runs the words together: the rows typed from the images say so
    assert "runs words together" in src["barro1974img_50"]["version"]
    assert "GovernmentBonds" in src["barro1974img_50"]["version"]
    # Ricardo's text layer: its pages are not marked, the printed pages are read on the images
    assert "pp. 538-540" in src["ricardo_50"]["version"] and "pdftoppm" in src["ricardo_50"]["version"]
    print(f"ok {len(df)} rows; {len(MISPRINTS)} misreadings and misprints named in the notes")


# ---------------------------------------------------------------------------------------------------
# 2. The quotations of the text: each “…” is a rendering of words of rows
TRANSLATIONS = {
    "离婚": ("sg_feb12",),
    "孪生革命": ("sg_twin",),
    "流动性服务": ("ba_considers",),
    "所谓的李嘉图等价命题": ("mo_contrast",),
}
# the words of the source each rendering renders, in the quotation
KEYWORDS = {
    "sg_feb12": ["il divorzio tra Tesoro e Banca d'Italia"],
    "sg_twin": ["rivoluzione gemella"],
    "ba_considers": ['"liquidity services,"'],
    "mo_contrast": ["so called Ricardian Equivalence Proposition"],
}


def tex_text() -> str:
    return "\n".join(l for l in TEX.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("%"))


def text_quotations() -> list[str]:
    """The “…” of the text; the closing question is Chapter 51's and the chapter's own question is in the guide and at
    the end of the opening (both checked by guide() and opening())."""
    t = tex_text().rstrip()
    assert t.endswith(NEXT), "the last words are not Chapter 51's question"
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
    has("sg_interregno", '"divorzio"')                                           # Salvemini's word, too
    print(f"ok {n} quotations of the text found in the snapshot ({len(used)} distinct)")


# ---------------------------------------------------------------------------------------------------
# 3. Numbers: said() and the parts of the text it does not read
UNITS = {"万亿": 10 ** 12, "亿": 10 ** 8, "万": 10 ** 4}
AMOUNT = re.compile(r"(\d[\d,]*(?:\.\d+)?)(?:\s*(万亿|亿|万))?")
# what is not a number of the story: labels, citations, cross-references, the key equations (models() reads them), the
# sub- and superscripts of the math, the numbers of the parts of the examples ((1)-(4)), the figures' labels
MASKS = [re.compile(r"\\begin\{keyeq\}.*?\\end\{keyeq\}", re.DOTALL),
         re.compile(r"\\begin\{equation\}.*?\\end\{equation\}", re.DOTALL),
         re.compile(r"\\(?:label|cite|chref|secref|figref|tabref|exref|eqref|ref|nameref|url|fig)\{[^}]*\}"),
         re.compile(r"_\{[^}]*\}|_\d"),
         re.compile(r"\^\{\d+\}"),
         re.compile(r"（\d）"),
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


N_ARITHMETIC = 9


def arithmetic() -> None:
    """Every chain a = b (or a ≈ b) of the text's math whose parts are plain arithmetic holds, to the rounding of the
    printed result."""
    n = 0
    for m in re.finditer(r"\$([^$]*)\$", tex_text()):
        vals = []
        for part in re.split(r"=|\\approx", m.group(1)):
            e = part.replace("\\times", "*").replace("\\%", "").replace("^{2}", "**2").strip()
            if re.fullmatch(r"[\d.+\-*/() ]+", e) and re.search(r"\d", e):
                vals.append((e, eval(e)))                                       # noqa: S307 - digits and operators only
        for (_, v1), (e2, v2) in zip(vals, vals[1:]):
            decimals = len(e2.split(".")[1]) if re.fullmatch(r"-?\d+\.\d+", e2) else 0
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
MESI = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre",
        "novembre", "dicembre"]


def month(rid: str, name: str) -> int:
    """The month a row prints by its English or Italian name."""
    has(rid, name)
    for names in (MONTHS, MESI):
        if name in names:
            return names.index(name) + 1
    raise KeyError(name)


def day(y: float, m: int, d: float) -> str:
    return dt.date(int(y), m, int(d)).strftime("%A")


# ---------------------------------------------------------------------------------------------------
# The data: ERP 2000 (B-76, B-77, B-78) and AMECO
DECOMP = (1946, 1974)                       # ex:budget-us


@lru_cache(maxsize=None)
def us() -> pd.DataFrame:
    """year -> the federal budget in billions of dollars and the ratios of B-77 (fiscal years)."""
    df = data(US).set_index("year")
    assert list(df.index) == list(range(1946, 1986)) and df.notna().all().all()
    # the ratio of B-77 is the year-end debt over the year's GDP (B-76), to the rounding of B-77
    assert np.allclose(100 * df["debt_public_bn"] / df["gdp_bn"], df["debt_public_pct_gdp"], atol=0.06)
    assert np.allclose(100 * df["surplus_bn"] / df["gdp_bn"], df["surplus_pct_gdp"], atol=0.06)
    assert np.allclose(df["receipts_bn"] - df["outlays_bn"], df["surplus_bn"], atol=0.11)
    return df


@lru_cache(maxsize=None)
def decomposition(y0: int = DECOMP[0], y1: int = DECOMP[1]) -> pd.DataFrame:
    """ex:budget-us: d_t - d_{t-1} = (i_t - g_t)/(1 + g_t) d_{t-1} - p_t + e_t, year by year (fractions of GDP)."""
    U = us()
    D, Y = U["debt_public_bn"], U["gdp_bn"]
    rows = []
    for y in range(y0 + 1, y1 + 1):
        d0, d1 = D[y - 1] / Y[y - 1], D[y] / Y[y]
        g = Y[y] / Y[y - 1] - 1
        i = U.loc[y, "net_interest_bn"] / D[y - 1]
        p = (U.loc[y, "surplus_bn"] + U.loc[y, "net_interest_bn"]) / Y[y]
        ig = (i - g) / (1 + g) * d0
        rows.append(dict(year=y, change=d1 - d0, primary=-p, ig=ig, other=(d1 - d0) - (ig - p), i=i, g=g, p=p))
    return pd.DataFrame(rows).set_index("year")


@lru_cache(maxsize=None)
def italy() -> pd.DataFrame:
    """year -> debt_pct_gdp, long_rate_pct, g_pct (the growth of nominal GDP, the book's calculation), 1970-1998."""
    df = data(IT).set_index("year")
    assert list(df.index) == list(range(1969, 1999))
    assert df[["debt_pct_gdp", "gdp_mrd", "long_rate_pct"]].notna().all().all()
    out = df.copy()
    out["g_pct"] = 100 * (df["gdp_mrd"] / df["gdp_mrd"].shift(1) - 1)
    return out.loc[1970:]


def sstar(r: float, g: float, b: float) -> float:
    """eq:budget-dynamics: the primary surplus that keeps b constant."""
    return (r - g) / (1 + g) * b


# ---------------------------------------------------------------------------------------------------
# The teaching models
EQ_DYN = ("b_{t+1}=\\frac{1+r}{1+g}\\,b_t-s_t,\\qquad s^{*}=\\frac{r-g}{1+g}\\,b,\\qquad b_t=\\sum_{j=0}^{\\infty}"
          "\\Bigl(\\frac{1+g}{1+r}\\Bigr)^{j+1}s_{t+j}\\quad(r>g) .\\label{eq:budget-dynamics}")
EQ_RIC = "c_1+\\frac{c_2}{1+r}=y_1+\\frac{y_2}{1+r}-\\Bigl(G_1+\\frac{G_2}{1+r}\\Bigr) .\\label{eq:budget-ricardo}"
RICARDO = dict(rate=0.05, war=20e6, interest=1e6, sinking=0.2e6, annual=1.2e6, years=45, fortune=20000, perpetual=50,
               single=1000)                                                  # ex:budget-ricardo (Ricardo's numbers)
SELF = dict(b=60.0, r=0.05, g=0.03, g2=0.06, s=1.0, r2=0.04, g3=0.02, cut=100.0, rate=0.05, g94=0.08)   # 自测题

# Sargent and Wallace (1981), the example of their second section: gamma1, gamma2, R, n; T; [H(0) + B(0)]/H(1) =
# 200/164.65; d(t) = .05 for t <= T; theta of the tight and the loose policy
SW = dict(g1=3.0, g2=2.5, R=0.05, n=0.02, T=10, hb0=200.0, h1=164.65, d=0.05, tight=0.106, loose=0.120)
STARTS = dict(tight=1.084, loose=1.07, tight2=1.07, loose2=1.097)            # fsolve's starting points (all periods)


def sw_demand(x):
    """Their (10): per capita real balances m = gamma1/2 - (gamma2/2) x, x = p(t+1)/p(t)."""
    return SW["g1"] / 2 - SW["g2"] / 2 * np.asarray(x)


def sw_path(theta: float, x) -> tuple[np.ndarray, np.ndarray]:
    """m(t) and b(t), t = 1..T, for the inflation x(1..T): the budget constraint of period 1 with [H(0) + B(0)]/H(1)
    given, then b(t) = (1+R)/(1+n) b(t-1) + d(t) - [H(t) - H(t-1)]/[N(t)p(t)], with H(t) = (1+theta) H(t-1)."""
    R, n, T, d = SW["R"], SW["n"], SW["T"], SW["d"]
    K = SW["hb0"] / SW["h1"]
    m = sw_demand(x)
    b = np.empty(T)
    b[0] = m[0] * (K - 1) + d
    for t in range(1, T):
        b[t] = (1 + R) / (1 + n) * b[t - 1] + d - m[t] * theta / (1 + theta)
    return m, b


def sw_equations(x, theta: float) -> list[float]:
    """Their (4) in real terms, m(t)(1+n)x(t-1) = (1+theta) m(t-1), t = 2..T; after T the debt per capita is held at
    b(T) with the inflation of T: m(T)[1 - 1/((1+n)x(T))] = (R-n)/(1+n) b(T)."""
    R, n, T = SW["R"], SW["n"], SW["T"]
    m, b = sw_path(theta, x)
    out = [m[t] * (1 + n) * x[t - 1] - (1 + theta) * m[t - 1] for t in range(1, T)]
    out.append(m[T - 1] * (1 - 1 / ((1 + n) * x[T - 1])) - (R - n) / (1 + n) * b[T - 1])
    return out


def sw_solve(theta: float, start) -> dict[str, np.ndarray] | None:
    """scipy.optimize.fsolve from `start`; None if it does not converge to positive real balances."""
    x0 = np.full(SW["T"], start) if np.isscalar(start) else np.asarray(start)
    x, _, ier, _ = fsolve(sw_equations, x0, args=(theta,), xtol=1e-13, full_output=True)
    if ier != 1 or max(abs(np.array(sw_equations(x, theta)))) > 1e-10:
        return None
    m, b = sw_path(theta, x)
    if (m <= 0).any():
        return None
    return dict(x=x, m=m, b=b)


@lru_cache(maxsize=None)
def sw() -> dict[str, dict[str, np.ndarray]]:
    """The two equilibria of the paper and the second solution of each policy."""
    out = {}
    for key, start in STARTS.items():
        s = sw_solve(SW["tight" if key.startswith("tight") else "loose"], start)
        assert s is not None, key
        out[key] = s
    assert not np.allclose(out["tight"]["x"], out["tight2"]["x"], atol=1e-4)
    assert not np.allclose(out["loose"]["x"], out["loose2"]["x"], atol=1e-4)
    return out


def seigniorage(x: float) -> float:
    """The stationary seigniorage per capita, m [1 - 1/((1+n)x)], m by their (10)."""
    return float(sw_demand(x) * (1 - 1 / ((1 + SW["n"]) * x)))


@lru_cache(maxsize=None)
def peak() -> tuple[float, float]:
    """The x that maximises the stationary seigniorage (scipy.optimize.minimize_scalar, bounded) and the maximum."""
    r = minimize_scalar(lambda x: -seigniorage(x), bounds=(1.0, 1.2), method="bounded", options={"xatol": 1e-12})
    assert r.success and 1.01 < r.x < 1.19, r
    return float(r.x), float(-r.fun)


def needed(b: float) -> float:
    """The seigniorage that holds the debt per capita at b with no deficit: (R-n)/(1+n) b."""
    return (SW["R"] - SW["n"]) / (1 + SW["n"]) * b


def table(rid: str) -> np.ndarray:
    return np.array(facts()[rid])


def models() -> None:
    t = TEX.read_text(encoding="utf-8")
    for eq in (EQ_DYN, EQ_RIC):
        assert eq in t, eq
    rng = np.random.default_rng(50)
    for _ in range(500):
        r, b = rng.uniform(0.0, 0.15), rng.uniform(0.0, 2.0)
        g = rng.uniform(-0.05, r - 0.005)                                         # r > g
        step = lambda bb, s: (1 + r) / (1 + g) * bb - s                           # noqa: E731
        # s* keeps the ratio constant, and is negative when r < g
        assert np.isclose(step(b, sstar(r, g, b)), b)
        assert sstar(g, r, b) < 0 or b == 0
        # with r < g and no primary deficit the ratio falls (the text: 债务即使不还，占 GDP 的比例也会下降)
        assert (1 + g) / (1 + r) * b <= b and ((1 + g) / (1 + r) * b < b or b == 0)
        # the present value: forward from b_0, b_0 = sum q^{j+1} s_j + q^N b_N exactly; with s constant the series
        # sums to (1+g)s/(r-g), the fixed point, and Chapter 13's D* = PS/(r-g) differs by the factor 1+g
        q = (1 + g) / (1 + r)
        N = 200
        s_ = rng.uniform(-0.05, 0.08, N)
        bs = [b]
        for s_j in s_:
            bs.append(step(bs[-1], s_j))
        assert np.isclose(b, sum(q ** (j + 1) * s_[j] for j in range(N)) + q ** N * bs[-1])
        sc = rng.uniform(0.0, 0.05)
        fixed = (1 + g) * sc / (r - g)
        assert np.isclose(step(fixed, sc), fixed) and np.isclose(sum(q ** (j + 1) * sc for j in range(4000)), fixed,
                                                                 rtol=1e-6)
        assert np.isclose(fixed / (sc / (r - g)), 1 + g)
        # the decomposition of the ERP's ratio: with D_t = (1+i) D_{t-1} - P_t and Y_t = (1+g) Y_{t-1}, the residual e
        # is zero
        i_, D0, Y0, P = rng.uniform(0, 0.1), rng.uniform(50, 300), rng.uniform(100, 1000), rng.uniform(-20, 20)
        gg = rng.uniform(-0.02, 0.15)
        D1, Y1 = (1 + i_) * D0 - P, (1 + gg) * Y0
        assert np.isclose(D1 / Y1 - D0 / Y0, (i_ - gg) / (1 + gg) * D0 / Y0 - P / Y1)
        # Ricardian equivalence: a household that lives two periods and borrows freely at r (log utility, discount
        # beta) consumes the same when the government cuts today's tax by Delta and raises tomorrow's by (1+r)Delta;
        # it saves the whole cut; its wealth is eq:budget-ricardo
        y1, y2, beta = rng.uniform(50, 150), rng.uniform(50, 150), rng.uniform(0.8, 1.0)
        G1, G2 = rng.uniform(0, 40), rng.uniform(0, 40)
        tau1 = rng.uniform(0, G1 + G2 / (1 + r))
        tau2 = (G1 + G2 / (1 + r) - tau1) * (1 + r)                                # the government's budget, b_0 = 0
        delta = rng.uniform(0, tau1)

        def choose(t1: float, t2: float) -> float:
            W = y1 - t1 + (y2 - t2) / (1 + r)
            res = minimize_scalar(lambda c1: -(np.log(c1) + beta * np.log((W - c1) * (1 + r))),
                                  bounds=(1e-9, W - 1e-9), method="bounded", options={"xatol": 1e-10})
            assert np.isclose(W, y1 + y2 / (1 + r) - (G1 + G2 / (1 + r)))         # eq:budget-ricardo
            return float(res.x)

        c_a, c_b = choose(tau1, tau2), choose(tau1 - delta, tau2 + (1 + r) * delta)
        assert abs(c_a - c_b) < 1e-5 and abs(c_a - (y1 + y2 / (1 + r) - G1 - G2 / (1 + r)) / (1 + beta)) < 1e-5
        assert abs((y1 - (tau1 - delta) - c_b) - (y1 - tau1 - c_a) - delta) < 1e-5
    # Ricardo's arithmetic: the perpetuity, the annuity of 45 years, the sinking fund, the fortune of 20,000
    R_ = RICARDO
    assert np.isclose(R_["interest"] / R_["rate"], R_["war"])
    assert R_["interest"] == R_["war"] * R_["rate"] and R_["annual"] == R_["interest"] + R_["sinking"]
    assert np.isclose(R_["fortune"] - R_["perpetual"] / R_["rate"], 19000)
    # Sargent and Wallace: the solutions satisfy the equations and the condition of period 1
    S = sw()
    for key, s in S.items():
        theta = SW["tight" if key.startswith("tight") else "loose"]
        assert max(abs(np.array(sw_equations(s["x"], theta)))) < 1e-10, key
        K = SW["hb0"] / SW["h1"]
        assert np.isclose(s["b"][0], s["m"][0] * (K - 1) + SW["d"]), key
    # a search from random starts finds two solutions for each policy, the paper's and one more
    for key in ("tight", "loose"):
        theta = SW[key]
        found = []
        for _ in range(60):
            s = sw_solve(theta, rng.uniform(1.0, 1.12, SW["T"]))
            if s is not None and not any(np.allclose(s["x"], f, atol=1e-6) for f in found):
                found.append(s["x"])
        assert len(found) == 2, (key, len(found))
        for f in found:
            assert any(np.allclose(f, S[k]["x"], atol=1e-6) for k in (key, key + "2")), key
    # the peak of the stationary seigniorage: minimize_scalar against the derivative's root sqrt(a/(c(1+n)))
    x_, smax = peak()
    assert np.isclose(x_, math.sqrt((SW["g1"] / 2) / ((SW["g2"] / 2) * (1 + SW["n"]))), atol=1e-7)
    print("ok the key equations and the claims made of them on 500 random draws; Sargent and Wallace's example "
          "solved (4 solutions)")


# ---------------------------------------------------------------------------------------------------
# 4. The text, section by section
def guide(F, Y, Q):
    t = TEX.read_text(encoding="utf-8")
    assert f"\\guidequestion{{{GUIDE}}}" in t and GUIDE == PREV
    assert chapter("ch49_credibility").rstrip().endswith(PREV)                 # 第 49 章交来的问题
    assert "\\guideprereq{\\chref{ch:credibility}\\enspace\\nameref{ch:credibility}；\\chref{ch:accounts}\\enspace" \
           "\\nameref{ch:accounts}}" in t
    said("写出政府的跨期预算约束与债务动态 $b_{t+1}=\\frac{1+r}{1+g}\\,b_t-s_t$", 1, 1)
    has("ba_source", "Journal of Political Economy")
    said("推导巴罗（1974）的李嘉图等价", F["ba_source"][2])
    has("sw_title", "Some Unpleasant Monetarist Arithmetic")
    said("用萨金特与华莱士（1981）说明", F["sw_title"][0])
    assert "\\chapterstub" not in t


def opening(F, Y, Q):
    C = F["cf_title"]
    has("cf_title", "M AG G I O", "CONSIDERAZIONI FINALI")
    has("rel_gov", "30 maggio 1981", "Considerazioni finali del Governatore sul 1980")
    m = month("rel_gov", "maggio")
    assert F["rel_gov"] == C and day(C[1], m, C[0]) == "Saturday"
    said("1981 年 5 月 30 日是星期六", C[1], m, C[0])
    has("rel_ciampi", "Carlo Azeglio Ciampi Governatore")
    said("在会上宣读了关于 1980 年的《结束语》（Considerazioni finali）", C[2])
    has("cf_constitution", "costituzione monetaria", "spesa pubblica", "distribuzione del reddito")
    has("cf_first", "Prima condizione", "completa autonomia")
    has("cf_urgent", "BOT non aggiudicati alle aste")
    has("cf_second", "Seconda condizione", "equilibrio monetario")
    has("sg_feb12", "lettera del 12 febbraio 1981", "Andreatta")
    has("sg_andreatta", "ministro del Tesoro Beniamino Andreatta")
    said("2 月 12 日，国库部长安德烈亚塔", month("sg_feb12", "febbraio"), F["sg_feb12"][0])
    assert F["sg_feb12"][1] == C[1]                                                # the letter of the same year
    has("sg_letter", "Caro Governatore", "insufficiente autonomia")
    said("钱皮 3 月 6 日回信表示同意", month("sg_mar6", "marzo"), F["sg_mar6"][0])
    has("sg_mar6", "dichiarandosi d'accordo")
    has("sg_feb12", "in sintonia con Ciampi")                                   # 安德烈亚塔与钱皮意见相合
    has("sg_title", "Direttore generale della Banca d'Italia", "Luigi Federico Signorini")
    said("意大利银行总经理 Signorini 2025 年在一篇讲话里引了这封信的开头", F["sg_title"][1])
    has("sg_interregno", "Maria Teresa Salvemini", "caduto nel maggio", "insediatosi a fine giugno")
    said("决定作于 5 月旧政府倒台与 6 月底新政府就职之间", month("sg_interregno", "maggio"), month("sg_interregno", "giugno"))
    said("就职之间，7 月付诸实施", month("sg_interregno", "luglio"))
    has("sg_twin", "maggior disciplina")
    has("sg_10_11", "Dopo dieci anni dal divorzio")
    said("离婚十年以后，国家部门每年的借款需求仍占 GDP 的 10\\%—11\\%", *F["sg_10_11"])
    S = F["sg_60_120"]
    has("sg_primary", "per tutti gli anni Ottanta", "in media")
    said("整个 1980 年代，不算利息的基本赤字平均占 GDP 的 3.2\\%，债务与 GDP 之比 1982 年超过 60\\%，1994 年超过 120\\%", 1980,
         F["sg_primary"][0], S[1], S[0], S[3], S[2])
    I = F["sg_inflation"]
    has("sg_inflation", "toccato il 21 per cento nel 1980", "sotto il 10 per cento nel 1986")
    said("通胀 1980 年达到 21\\%，1986 年降到 10\\% 以下", I[1], I[0], I[3], I[2])
    say("\\chref{ch:credibility}说，中央银行管得住货币，管不住预算（本书的解读）")
    assert paragraph("第二个条件没有跟上").endswith(GUIDE)                         # the opening ends with the question


def world(F, Y, Q):
    B = F["bf_deficits"]
    has("bf_deficits", "1960-64", "just below 1 percent", "7.6 percent in the 1970s", "10.8 in the 1980s and early 1990s")
    said("意大利的赤字 1960—1964 年平均不到 GDP 的 1\\%\\cite{bfp2011}。到 1970 年代，平均是 7.6\\%，1980 年代与 1990 年代初平均是 10.8\\%", B[0],
         1900 + B[1], B[2], B[5], B[4], B[7], B[8], B[6])
    has("bf_title", "Balassone", "Francese", "Pace")
    S = F["sg_feb18src"]
    said("钱皮 1981 年 2 月 18 日公开说", S[1], month("sg_feb18src", "febbraio"), S[0])
    assert F["sg_feb18"][0] == S[0]
    has("sg_underwrite", "sottoscrive a fermo titoli di Stato", "parte non collocata presso il pubblico")
    Q1 = F["cf_q1"]
    has("cf_q1", "Nei primi tre mesi del 1981", "miliardi", "disavanzo")
    said("1981 年头三个月，国家的借款需求达到 12 万亿里拉，上年同期的赤字是 4 万亿里拉", Q1[0], Q1[1] * 1e9, Q1[2] * 1e9)
    U = us()
    assert U.loc[1981, "surplus_pct_gdp"] < 0 and U.loc[1983, "surplus_pct_gdp"] < 0
    said("按 2000 年的《总统经济报告》，联邦赤字 1981 财政年度占 GDP 的 2.6\\%，1983 年升到 6.0\\%", 2000, 1981,
         U.loc[1981, "surplus_pct_gdp"], 1983, U.loc[1983, "surplus_pct_gdp"])
    said("公众持有的联邦债务从 1981 年 GDP 的 25.8\\% 升到 1985 年的 36.4\\%", 1981, U.loc[1981, "debt_public_pct_gdp"],
         1985, U.loc[1985, "debt_public_pct_gdp"])
    assert "February 2000" in data_meta(US)["source"]
    E = F["ec_date"]
    has("ec_date", "LETTER OF TRANSMITTAL", "January 31, 1984")
    has("ec_feldstein", "Martin Feldstein CHAIRMAN")
    said("1984 年 1 月 31 日，费尔德斯坦", E[1], month("ec_date", "January"), E[0])
    has("ec_postpone", "just postpone the time")
    has("ec_twothirds", "about twothirds of all the net domestic saving")
    said("为占国民生产总值 5\\% 的赤字借钱", F["ec_twothirds"][0])
    has("ec_realrate", "real rate of interest must rise")
    H = F["hw_title"]
    has("hw_title", "THE FISCAL STANCE", "26 March 1980")
    said("1980 年 3 月 26 日，财政大臣豪", H[1], month("hw_title", "March"), H[0])
    has("hw_relation", "erratic from year to year", "Government borrowing has made a major contribution")
    has("hw_crowd", "crowding out of business by the State", "held back investment")
    P = F["hw_4pc"]
    has("hw_1to2", "reduced progressively to between 1 per cent. and 2 per cent. of output")
    has("hw_4pc", "national income in 1980-81", "£8½ billion")
    said("他要把赤字逐步压到产出的 1\\%—2\\%\\cite{hansard1980}。1980—1981 年度的公共部门借款需求，他定在国民收入的 4\\% 以内，约合不超过 85 亿英镑",
         *F["hw_1to2"], P[1], 1900 + P[2], P[0], P[3] * 1e9)
    said("这一年度的借款需求后来估计是 135 亿英镑，比 1980 年 3 月的预测多 50 亿英镑", 135e8, 1980, 3, 50e8)   # EVENTS
    has("sw_title", "Fall 1981")
    has("sw_journal", "Federal Reserve Bank of Minneapolis Quarterly Review")
    said("1981 年秋天，明尼阿波利斯联邦储备银行的季刊", F["sw_title"][0])
    has("sw_friedman", "presidential address", "exert substantial control over the inflation rate",
        "especially in the long run")
    said("他们从弗里德曼 1968 年发表的会长演说讲起", F["sw_friedman"][0])
    has("sw_purpose", "open market operations", "expanded to include inflation")


def constraint(F, Y, Q):
    said("那里用收入作分母，是因为 16 世纪卡斯蒂利亚的 GDP 估计，上下限相差 200\\% 以上", 16, 200)   # EVENTS
    said("$s$ 不变时，它就是 $b=(1+g)s/(r-g)$", 1)
    said("$r\\le g$ 时级数不收敛", )
    said("$r<g$ 时，只要不再有基本赤字，债务率就会靠增长降下来", )
    said("第一个式子可以改写成 $b_t=\\frac{1+g}{1+r}(s_t+b_{t+1})$", 1, 1)
    said("德国的国内公共债务 1920 年相当于 GDP 的 52.6\\%，到 1923 年只剩 0.0\\%", 1920, 52.6, 1923, 0.0)   # EVENTS


def us_example(F, Y, Q):
    U, X = us(), decomposition()
    y0, y1 = DECOMP
    D0, Y0, D1, Y1 = U.loc[y0, "debt_public_bn"], U.loc[y0, "gdp_bn"], U.loc[y1, "debt_public_bn"], U.loc[y1, "gdp_bn"]
    r0, r1 = D0 / Y0, D1 / Y1
    said("按 2000 年《总统经济报告》的表 B-76，1946 财政年度末公众持有的联邦债务是 2419 亿美元，当年的 GDP 是 2229 亿美元；"
         "1974 年分别是 3437 亿美元与 14,417 亿美元", 2000, 76, y0, D0 * 1e9, Y0 * 1e9, y1, D1 * 1e9, Y1 * 1e9)
    said("把式~\\eqref{eq:budget-dynamics} 写成 $d_t-d_{t-1}=\\frac{i_t-g_t}{1+g_t}\\,d_{t-1}-p_t+e_t$", 1)
    said("$p_t$ 是当年的基本盈余，即盈余加上表 B-78 的净利息", 78)
    said("（2）把 1947—1974 年逐年相加", y0 + 1, y1)
    said("（1）$241.9/222.9\\approx1.085$，$343.7/1441.7\\approx0.238$，债务率从 108.5\\% 降到 23.8\\%，降了 84.7 个百分点",
         D0, Y0, r0, D1, Y1, r1, 100 * r0, 100 * r1, 100 * (r0 - r1))
    chk("B-77 prints the same ratios", [U.loc[y0, "debt_public_pct_gdp"], U.loc[y1, "debt_public_pct_gdp"]],
        [round(100 * r0, 1), round(100 * r1, 1)])
    tot = X[["change", "primary", "ig", "other"]].sum()
    assert np.isclose(tot["change"], r1 - r0) and np.isclose(tot["primary"] + tot["ig"] + tot["other"], tot["change"])
    said("（2）基本盈余合计贡献 $-26.7$ 个百分点，$i-g$ 一项贡献 $-52.6$ 个百分点，其余 $-5.4$ 个百分点",
         100 * tot["primary"], 100 * tot["ig"], 100 * tot["other"])
    assert tot["primary"] < 0 and tot["ig"] < 0 and tot["other"] < 0
    deficits = [y for y in X.index if X.loc[y, "p"] < 0]
    assert deficits == [1953, 1959, 1962, 1968, 1971, 1972], deficits
    said("这 28 年里，债务的平均利率约为 3.2\\%，名义 GDP 平均每年增长 6.9\\%，其中 6 年是基本赤字", y1 - y0,
         100 * X["i"].mean(), 100 * X["g"].mean(), len(deficits))
    assert X["i"].mean() < X["g"].mean()
    share_ig, share_p = tot["ig"] / tot["change"], tot["primary"] / tot["change"]
    assert 0.6 < share_ig < 0.7 and 0.25 < share_p < 0.35, (share_ig, share_p)
    say("六成多的下降来自利率低于增长，盈余约占三成（本书的计算）")
    assert abs(tot["ig"]) > max(abs(tot["primary"]), abs(tot["other"]))                # 这一项的贡献最大
    say("利率低于增长率时，债务即使不还，占 GDP 的比例也会下降；下面美国的例子里，这一项的贡献最大（本书的计算）")
    # Figure budget_us
    said("美国联邦债务，1946—1985 财政年度", U.index.min(), U.index.max())
    said("(b) 1947—1974 年债务率变化的累计分解", y0 + 1, y1)
    said("数据：2000 年《总统经济报告》，表 B-76、B-77 与 B-78", 2000, 76, 77, 78)
    for k, n in (("erpb76_50", 76), ("erpb77_50", 77), ("erpb78_50", 78)):
        assert f"Table B-{n}" in data_meta(US)["documents"][k]["version"], k


def ricardo(F, Y, Q):
    R_ = RICARDO
    has("ri_supplement", "Funding System", "Supplement to the Encyclopaedia Britannica")
    has("ri_three", "free from debt", "three modes", "20 millions per annum")
    T3 = F["ri_three"]
    said("每年多花 2000 万英镑", T3[0] * 1e6)
    said("第一种是每年征税 2000 万镑", T3[1] * 1e6)
    S2 = F["ri_second"]
    has("ri_second", "perpetual charge of 1 million per annum")
    said("利率若是 5\\%，第一年的开支就带来每年 100 万镑、永远付下去的税", S2[0], S2[1] * 1e6)
    T = F["ri_third"]
    has("ri_third", "in addition to the million for interest", "accumulate to 20 millions in forty-five years")
    said("在 100 万镑利息之外每年再筹 20 万镑，按复利积累，他说 45 年就能积到 2000 万镑", S2[1] * 1e6, T[1], T[3],
         T[2] * 1e6)
    E = F["ri_economy"]
    has("ri_economy", "no real difference", "precisely of the same value", "never so estimate them")
    said("一次付 2000 万镑、每年 100 万镑永远付下去、每年 120 万镑付 45 年", E[0] * 1e6, E[1] * 1e6, E[2], E[3])
    W = F["ri_20000"]
    has("ri_20000", "equally burdensome")
    said("很难让一个有 2 万镑的人相信，每年永远付 50 镑与一次付 1000 镑一样沉重", *W)
    has("ri_son", "leaves his fortune to his son")
    said("留下带着这笔永久税的 2 万镑，与留下不带税的 19,000 镑", *F["ri_son"])
    assert [R_["war"], R_["interest"], R_["sinking"], R_["annual"], R_["years"]] == [T3[0] * 1e6, S2[1] * 1e6, T[1],
                                                                                    T[4], T[3]]
    assert [R_["fortune"], R_["perpetual"], R_["single"]] == W and R_["rate"] * 100 == S2[0] == T[0]
    # ex:budget-ricardo
    said("利率 5\\%。（1）每年 100 万镑、永远付下去的现值是多少？（2）每年 120 万镑、付 45 年的现值是多少？（3）每年 20 万镑按 "
         "5\\% 复利积累，多少年积到 2000 万镑？（4）每年永远付 50 镑的现值是多少？", 100 * R_["rate"], R_["interest"],
         R_["annual"], R_["years"], R_["sinking"], 100 * R_["rate"], R_["war"], R_["perpetual"])
    perp = R_["interest"] / R_["rate"]
    said("（1）$100/0.05=2000$ 万镑，与一次付清相同", 100, R_["rate"], perp / 1e4)
    ann = R_["annual"] * (1 - (1 + R_["rate"]) ** -R_["years"]) / R_["rate"]
    said("（2）$120\\times\\frac{1-1.05^{-45}}{0.05}\\approx2133$ 万镑，比 2000 万镑多约 6.6\\%", 120, 1, 1 + R_["rate"],
         R_["years"], R_["rate"], ann / 1e4, R_["war"], 100 * (ann / R_["war"] - 1))
    k = R_["war"] * R_["rate"] / R_["sinking"] + 1
    n = math.log(k) / math.log(1 + R_["rate"])
    assert np.isclose(R_["sinking"] * ((1 + R_["rate"]) ** n - 1) / R_["rate"], R_["war"])
    said("（3）$20\\times\\frac{1.05^{n}-1}{0.05}=2000$，$1.05^{n}=6$，$n=\\ln6/\\ln1.05\\approx36.7$ 年，不是 45 年", 20, 1.05,
         1, R_["rate"], 2000, 1.05, k, k, 1.05, n, R_["years"])
    said("（4）$50/0.05=1000$ 镑，所以带着永久税的 2 万镑，等于不带税的 19,000 镑", R_["perpetual"], R_["rate"],
         R_["perpetual"] / R_["rate"], R_["fortune"], R_["fortune"] - R_["perpetual"] / R_["rate"])
    assert R_["single"] == R_["perpetual"] / R_["rate"]                            # Ricardo's 1000: the same value
    has("ri_prefer", "preference should be given to the first")
    has("ri_wanton", "wantonly to engage in an expensive contest")
    has("ri_economical", "national capital undiminished")
    has("ri_diminished", "national capital is diminished")
    # Barro
    has("ba_title", "Are Government Bonds Net Wealth?")
    said("1974 年，巴罗（Robert J. Barro，1944 年生）在《政治经济学杂志》发表", F["ba_source"][2], None)
    has("ba_only", "only if their value exceeds the capitalized value")
    has("ba_considers", "finite lives", "imperfect private capital markets", "uncertainty about future tax obligations")
    said("它的预算约束是 $c_1+\\frac{c_2}{1+r}=y_1-\\tau_1+\\frac{y_2-\\tau_2}{1+r}$", 1, 1)
    said("明天就要多征 $(1+r)\\Delta$", 1)
    said("政府没有旧债时，税的现值 $\\tau_1+\\frac{\\tau_2}{1+r}$ 等于支出的现值", 1)
    has("ba_chain", "overlapping-generations model", "chain of operative intergenerational transfers",
        "from old to young", "from young to old")
    has("ba_infinite", "infinitely lived", "no marginal net-wealth effect")
    has("ba_basic", "no persuasive theoretical case")
    has("ba_implications", "no effect on aggregate demand, interest rates, and capital formation")
    has("ba_efficient", "more efficient, at the margin, than the private market")
    has("ba_liquidity", "monopoly power")
    has("ba_risk", "reduce household wealth")
    has("ba_negative", "transaction costs", "could be negative")
    # the pitfall and Modigliani
    has("mo_contrast", "(Barro [1974])")
    assert "9 December 1985" in meta()["sources"]["modigliani1985_50"]["version"]
    said("莫迪利亚尼 1985 年称之为“所谓的李嘉图等价命题”，出处写的是巴罗 1974 年", 1985, F["mo_contrast"][0])
    said("他在 1985 年的诺贝尔奖演讲里说", 1985)
    has("mo_future", "paid by future generations", "paid by the current generation")
    has("mo_independent", "(nearly) independent of the government budget stance")
    has("mo_crowd", "crowd out an equal amount of private capital")
    has("mo_slack", "accommodating monetary policy", "raise income and saving")
    said("{李嘉图等价（巴罗 1974）}{生命周期与凯恩斯式减税（莫迪利亚尼 1985）}", F["ba_source"][2], 1985)


def arithmetic_section(F, Y, Q):
    has("sw_dominate1", "monetary policy dominates fiscal policy", "growth rates for base money")
    has("sw_dominate1b", "permanently control inflation")
    has("sw_dominate2", "fiscal policy dominates monetary policy", "any discrepancy")
    has("sw_rg", "greater than the economy's rate of growth", "either the growth rate of the monetary base or "
        "inflation forever")
    has("sw_arith", "letting the real stock of bonds held by the public grow")
    has("sw_limit", "upper limit")
    has("sw_sooner", "at least in part, by seignorage")
    has("sw_later", "tighter now only by making it looser later")
    has("sw_tomorrow", "for all tomorrows")
    has("sw_eq10", "(γ1/2) − [(γ2/2)p(t+1)/p(t)]", "Cagan")
    said("$m_t=\\gamma_1/2-(\\gamma_2/2)\\,x_t$", 2, 2)
    P = F["sw_params"]
    has("sw_params", "γ1 = 3.0, γ2 = 2.5, R = .05, and n = .02")
    assert [P[1], P[3], P[4], P[5]] == [SW["g1"], SW["g2"], SW["R"], SW["n"]]
    said("$x_t=p_{t+1}/p_t$ 是 1 加上通胀率，$\\gamma_1=3.0$，$\\gamma_2=2.5$，实际利率 5\\%，人口增长 2\\%", 1, P[1], P[3],
         100 * P[4], 100 * P[5])
    Dd = F["sw_d"]
    has("sw_d", "d(t) = .05 for t = 1, 2, ..., 10", "d(t) = 0 for t > 10; T = 10")
    assert Dd[0] == SW["d"] and Dd[3] == Dd[6] == SW["T"]
    said("前 10 期每期的人均赤字是 0.05", SW["T"], SW["d"])
    has("sw_eq4", "H(t) = (1+θ) H(t−1) for t = 2, 3, ..., T")
    Th = F["sw_theta"]
    assert Th == [SW["tight"], SW["loose"]]
    has("sw_policy", "real interest-bearing government debt per capita be held constant")
    said("第 2—10 期，基础货币以固定的速度 $\\theta$ 增长，紧的政策 $\\theta=10.6\\%$，松的政策 $\\theta=12.0\\%$\\cite{sw1981}。第 10 期以后，货币当局让人均实际债务保持在第 10 期的水平",
         2, SW["T"], 100 * Th[0], 100 * Th[1], SW["T"], SW["T"])
    has("sw_h1", "200/164.65")
    assert F["sw_h1"][3:] == [SW["hb0"], SW["h1"]] and F["sw_h164"][1] == SW["h1"]
    # Figure budget_sw and the result
    S = sw()
    xt, xl = S["tight"]["x"], S["loose"]["x"]
    bt, bl = S["tight"]["b"], S["loose"]["b"]
    assert (xt > xl).all() and bt[-1] > bl[-1]
    said("萨金特与华莱士（1981）的例子，本书用 \\texttt{scipy.optimize.fsolve} 复现", F["sw_title"][0])
    said("(a) 每期的通胀率 $p_{t+1}/p_t-1$", 1)
    said("紧的政策（$\\theta=10.6\\%$）每期的通胀都高于松的政策（$\\theta=12.0\\%$），第 10 期的债务也更多", 100 * Th[0],
         100 * Th[1], SW["T"])
    has("sw_tabtitle", "A Spectacular Example")
    has("sw_spectacular", "uniformly better")
    has("sw_fails", "fails to even temporarily reduce inflation")
    TT, TL = table("sw_ttable"), table("sw_ltable")
    said("按原文的表，紧的政策的通胀起初是 8.42\\%，到第 10 期仍是 8.39\\%\\cite{sw1981}。松的政策的通胀从 8.25\\% 降到 5.56\\%",
         100 * (TT[0] - 1), SW["T"], 100 * (TT[-1] - 1), 100 * (TL[0] - 1), 100 * (TL[-1] - 1))
    chk("the table: tight inflation, first and last", [TT[0], TT[-1]], [xt[0], xt[-1]], tol=1e-4)
    chk("the table: loose inflation, first and last", [TL[0], TL[-1]], [xl[0], xl[-1]], tol=1e-4)
    assert (S["tight2"]["x"][:4] < xl[:4]).all()                                  # the other equilibrium (deeper())
    say("同一个紧的政策还有一个原文没有给出的均衡，即图中的灰色点线，那里头几期的通胀低于松的政策（本书的计算）")
    # ex:budget-sw
    R, n = SW["R"], SW["n"]
    said("第 10 期以后人均债务 $b$ 不变", SW["T"])
    said("每期的铸币税要付 $\\frac{r-n}{1+n}\\,b$，$n=2\\%$ 是人口增长率", 1, 100 * n)
    said("稳态的人均铸币税是 $m\\bigl(1-\\frac{1}{(1+n)x}\\bigr)$", 1, 1, 1)
    said("只是按人均算，$m=1.5-1.25x$", SW["g1"] / 2, SW["g2"] / 2)
    said("（1）紧的政策第 10 期的 $b=0.4712$，松的政策 $b=0.4372$", SW["T"], bt[-1], bl[-1])
    chk("the table: the debt of period 10", [table("sw_tbtable")[-1], table("sw_lbtable")[-1]], [0.4712, 0.4372])
    said("（1）紧的政策 $0.03/1.02\\times0.4712\\approx0.013859$，松的政策 $0.03/1.02\\times0.4372\\approx0.012859$", R - n,
         1 + n, 0.4712, needed(0.4712), R - n, 1 + n, 0.4372, needed(0.4372))
    x_, smax = peak()
    assert np.isclose(x_ ** 2, (SW["g1"] / 2) / ((SW["g2"] / 2) * (1 + n)), atol=1e-9)        # the derivative's root
    said("（2）令它对 $x$ 的导数为零，$x^{2}=1.5/(1.25\\times1.02)$，$x\\approx1.085$，最大值约 0.013859",
         SW["g1"] / 2, SW["g2"] / 2, 1 + n, x_, smax)
    say("在顶点左边，要的铸币税越多，通胀就得越高（本书的推导）")
    assert needed(bt[-1]) < smax and smax - needed(0.4712) < 1e-6                  # 几乎正好是顶点
    assert abs(xt[-1] - x_) < 1e-3 and xt[-1] < x_                                  # 顶点附近（低的一边）
    assert np.isclose(seigniorage(xt[-1]), needed(bt[-1])) and np.isclose(seigniorage(xl[-1]), needed(bl[-1]))
    assert smax - needed(bl[-1]) > 0.5e-3                                           # 松的政策留了余地
    said("第 10 期以后的通胀只能停在顶点附近的 8.39\\%；松的政策留了余地，第 10 期以后的通胀是 5.56\\%", SW["T"],
         100 * (xt[-1] - 1), SW["T"], 100 * (xl[-1] - 1))
    has("sw_crucial", "two crucial assumptions", "real rate of interest exceeds the growth")
    has("sw_given", "path of fiscal policy D(t) is given")
    has("sw_who", "Which authority moves first", "Who imposes discipline on whom?")
    has("sw_first_a", "moves first by announcing a fixed")
    has("sw_first", "binding way", "forces the fiscal authority")
    has("sw_gold", "fixed exchange rates", "gold standard")


def case(F, Y, Q):
    J = F["sg_jan24"]
    said("\\begin{case}{意大利 · 1981—1983 · 国库与央行的“离婚”}", F["sg_feb12"][1], J[1])
    has("cf_modifica", "modifica del sistema")
    has("cf_bot", "cesserà di assorbire alle aste tutti i BOT non collocati")
    said("钱皮 5 月说", month("rel_gov", "maggio"))
    has("sg_spadolini", "misure predisposte nel luglio 1981 dal governo da me guidato")
    said("离婚是他领导的政府 1981 年 7 月准备的措施", F["sg_spadolini"][0], month("sg_spadolini", "luglio"))
    has("sg_1993", "centenario della Banca d'Italia")
    said("他 1993 年回顾的步骤里还有一条", F["sg_1993"][0])
    has("sg_14", "scoperto", "automaticamente", "14 per cento delle spese iscritte in bilancio")
    said("限制在预算支出的 14\\%", F["sg_14"][0])
    has("sg_autumn", "autunno del 1982")
    said("新安排 1982 年秋天受到考验", F["sg_autumn"][0])
    has("sg_october", "ripresa dell'inflazione", "registrò un insuccesso")
    said("10 月，通胀有回升的苗头", month("sg_october", "ottobre"))
    has("sg_exhausted", "esaurimento del margine")
    has("sg_nov10", "superamento del limite massimo")
    said("11 月 10 日，钱皮写信给安德烈亚塔", month("sg_nov10", "novembre"), F["sg_nov10"][0])
    has("sg_20days", "sospendere i pagamenti")
    said("这种状况至多持续 20 天", F["sg_20days"][0])
    has("sg_fell", "Il governo Spadolini cadde nello stesso mese")
    has("sg_goria", "nuovo ministro del Tesoro, Giovanni Goria", "decreto-legge", "decisione del Parlamento")
    said("12 月 23 日，钱皮写信给新任国库部长", month("sg_goria", "dicembre"), F["sg_goria"][0])
    assert F["sg_goria"][1] == F["sg_autumn"][0]
    has("sg_8000", "anticipazione straordinaria", "per il periodo di un anno")
    said("8 万亿里拉的特别垫款，期限一年，利率 1\\%", F["sg_8000"][0] * 1e9, F["sg_8000"][1])
    has("sg_jan24", "approvata dal Senato", "ultimo giorno utile", "Era un lunedì")
    assert day(J[1], month("sg_jan24", "gennaio"), J[0]) == "Monday"
    said("参议院 1983 年 1 月 24 日通过，那天是星期一，正是账户透支的第 20 天", J[1], month("sg_jan24", "gennaio"), J[0],
         J[2])
    assert J[2] == F["sg_20days"][0]
    has("sg_cf82src", "Considerazioni Finali", "sul 1982")
    said("钱皮在关于 1982 年的《结束语》里说", F["sg_cf82src"][0])
    has("sg_vchi", "inflessibilmente restrittivo")
    has("sg_cf82", "Non c'è una mano invisibile")


def italy_section(F, Y, Q):
    I = italy()
    low = [y for y in I.index if I.loc[y, "long_rate_pct"] < I.loc[y, "g_pct"]]
    assert low == list(range(1970, 1982)) + [1988], low
    said("意大利，1970—1998 年", I.index.min(), I.index.max())
    said("1981 年以前收益率每年都低于增长率，1982 年以后只有 1988 年例外", 1981, 1982, 1988)
    said("1970—1981 年意大利长期国债的收益率每年都低于名义 GDP 的增长率，1982—1998 年只有 1988 年例外", 1970, 1981, 1982,
         1998, 1988)
    said("债务占 GDP 的比例从 1981 年的 56.5\\% 升到 1994 年的 116.6\\%", 1981, I.loc[1981, "debt_pct_gdp"], 1994,
         I.loc[1994, "debt_pct_gdp"])
    has("bf_main", "mid-1980s", "debt stabilisation")
    said("1980 年代中期起，稳定债务成了", F["bf_main"][0])
    has("bf_initially", "offset by increasing interest expenditure")
    D = F["bf_down"]
    has("bf_down", "almost 6 percentage points", "Interest spending declined")
    said("赤字从 1989 年占 GDP 的 11.4\\% 降到 1997 年的 2.7\\%，1999 年再降到 1.7\\%\\cite{bfp2011}。1989—1999 年，收入占 GDP 的比例上升了将近 "
         "6 个百分点，利息支出下降了 2.5 个百分点", D[1], D[0], D[3], D[2], D[5], D[4], D[7], D[8], D[6], D[9])
    has("sg_1999", "alla vigilia dell'adozione dell'euro")
    said("1999 年，加入欧元前夕，意大利的通胀已降到 2\\% 以下", *F["sg_1999"])
    has("bf_2002ref", "Balassone, F., Franco, D., Momigliano, S. and Monacelli, D. (2002)")
    has("bf_2002src", "(Balassone et al. 2002")
    said("Balassone 等人引 Balassone、Franco、Momigliano 与 Monacelli 2002 年的文章说", F["bf_2002ref"][0])
    has("bf_relied", "significant increases in tax revenues", "sharp reduction in capital expenditure")
    has("bf_hampered", "hampered the growth performance", "expectations of households and companies")
    # ex:budget-italy
    b81, i81, g81 = I.loc[1981, "debt_pct_gdp"], I.loc[1981, "long_rate_pct"], I.loc[1981, "g_pct"]
    b94, i94, g94 = I.loc[1994, "debt_pct_gdp"], I.loc[1994, "long_rate_pct"], I.loc[1994, "g_pct"]
    said("（1）1981 年 $b=56.5\\%$，收益率 19.36\\%，名义 GDP 增长 19.87\\%，$s^{*}$ 是多少？（2）1994 年 $b=116.6\\%$，收益率 "
         "10.52\\%，增长 5.79\\%", 1981, b81, i81, g81, 1994, b94, i94, g94)
    s81, s94 = sstar(i81 / 100, g81 / 100, b81), sstar(i94 / 100, g94 / 100, b94)
    assert s81 < 0 < s94
    said("（1）$\\frac{0.1936-0.1987}{1.1987}\\times56.5\\approx-0.24$，即每年有占 GDP 0.24\\% 的基本赤字", i81 / 100,
         g81 / 100, 1 + g81 / 100, b81, s81, s81)
    said("（2）$\\frac{0.1052-0.0579}{1.0579}\\times116.6\\approx5.21$，要有占 GDP 5.21\\% 的基本盈余", i94 / 100, g94 / 100,
         1 + g94 / 100, b94, s94, s94)
    said("1981 年以前有低于增长的利率帮着消化", 1981)


def debate(F, Y, Q):
    has("ec_transmittal", "1984 Annual Report")
    said("总统经济顾问委员会 1984 年说", F["ec_transmittal"][0])
    N = F["ec_net"]
    has("ec_net", "three-decade period through 1979", "past 3 years")
    said("净私人投资从截至 1979 年的三十年里平均占国民生产总值的 6.7\\%，降到最近三年的 3.2\\%", N[1], N[0], N[2])
    has("ec_cycle", "Much of this decline", "stage of the business cycle")       # 很大一部分, not 大部分
    has("ec_notdollar", "first year or two", "substantial excess capacity")
    has("ec_inflow", "inflow of foreign funds")
    has("ec_netexports", "sharp decline in net exports")
    has("ec_noone", "No one can be sure")
    has("mo_open", "burden on future generations is roughly unchanged")
    has("mo_cyclical", "cyclically balanced budget")
    has("ba_negpos", "as convincing as the argument for a positive effect")
    said("\\chref{ch:generaltheory}讲过，1929 年凯恩斯与亨德森承认", 1929)                    # EVENTS
    X = decomposition()
    assert X["i"].mean() < X["g"].mean()
    said("\\exref{ex:budget-us}里，美国 1947—1974 年债务的平均利率低于名义增长；意大利 1981 年以前也是这样，1982 年以后才反过来",
         DECOMP[0] + 1, DECOMP[1], 1981, 1982)
    said("基本赤字整个 1980 年代都没有收", 1980)
    I = F["sg_inflation"]
    said("可通胀并没有升上去，1986 年降到 10\\% 以下，1999 年降到 2\\% 以下", I[3], I[2], *F["sg_1999"])
    said("最后逼出了 1990 年代的财政整顿", 1990)
    has("bf_decline", "decline in the cost of servicing the debt")
    has("bf_confidence", "increasing confidence in the success of the consolidation effort", "reduction of the "
        "inflation rate")
    has("bf_emu", "EMU", "risk premium")
    has("bf_confidence", "significantly contributed to the outcome")            # 对结果贡献很大
    said("那篇 2002 年的文章说", F["bf_2002ref"][0])
    for d_ in tex_text().split("\\subsubsection{")[1:]:
        assert "至今没有定论" in d_.split("\\begin{deeper}")[0][-60:], d_[:30]


def deeper(F, Y, Q):
    has("sw_reprint", "Articles may be reprinted")
    has("sw_quah", "Danny Quah wrote Appendix C, performed all the computations")
    S = sw()
    xt, xl, mt, ml = S["tight"]["x"], S["loose"]["x"], S["tight"]["m"], S["loose"]["m"]
    bt, bl = S["tight"]["b"], S["loose"]["b"]
    # the replication: inflation and debt within one unit of the last digit of the tables
    for name, got, rid in (("tight x", xt, "sw_ttable"), ("loose x", xl, "sw_ltable"), ("tight b", bt, "sw_tbtable"),
                           ("loose b", bl, "sw_lbtable")):
        diff = float(np.max(np.abs(got - table(rid))))
        assert diff <= 1e-4 + 1e-9, (name, diff)
    say("两种政策的通胀与债务逐期与原文的表相合，差别不超过末位的一个单位（本书的计算）")
    M, LM = table("sw_mtable"), table("sw_lmtable")
    assert np.max(np.abs(mt[1:] - M[1:])) <= 1e-4 and abs(mt[0] - M[0]) > 0.02    # the first: a misprint
    bad = [t for t in range(SW["T"]) if abs(ml[t] - LM[t]) > 1e-4]
    assert bad == [6], bad                                                           # the seventh
    row = float(sw_demand(TL7 := table("sw_ltable")[6]))
    said("人均实际余额有两处对不上。紧的政策第 1 期印作 0.1202，按他们的需求函数与第 1 期的通胀应是 0.1448，表的其余 9 期都在 "
         "0.1448 到 0.1451 之间；松的政策第 7 期印作 0.1641，按同一行的通胀应是 0.1645", 1, M[0], 1, mt[0], SW["T"] - 1,
         M[1:].min(), M[1:].max(), 7, LM[6], row)
    assert np.isclose(float(sw_demand(table("sw_ttable")[0])), mt[0], atol=1e-4) and np.isclose(row, ml[6], atol=1e-4)
    assert TL7 == 1.0684
    has("sw_104", "price level at t = 1 is 1.04 percent higher under the smaller")
    ratio = ml[0] / mt[0] - 1                                     # same H(1) and N(1): p is inversely proportional to m
    said("原文说紧的政策第 1 期的物价高 1.04\\%，按本书复现的第 1 期实际余额算，高 1.42\\%", 1, F["sw_104"][1], 1,
         100 * ratio)
    assert abs(100 * (LM[0] / M[1] - 1) - F["sw_104"][1]) > 0.3                        # the printed balances: 1.45
    x2 = S["tight2"]["x"]
    below = [t + 1 for t in range(SW["T"]) if x2[t] < xl[t]]
    assert below == [1, 2, 3, 4], below
    said("同一个紧的政策还有第二个均衡，通胀从 7.85\\% 降到 6.88\\%，第 1—4 期低于松的政策", 100 * (x2[0] - 1),
         100 * (x2[-1] - 1), below[0], below[-1])
    assert (np.diff(x2) < 0).all()
    xl2 = S["loose2"]["x"]
    x_, _ = peak()
    assert xl2.min() - 1 > 0.095 and xl2[-1] > x_
    said("松的政策也有第二个解，通胀在 9.5\\% 以上，第 10 期以后落在铸币税顶点的高通胀一边", 9.5, SW["T"])
    has("sw_appendixb", "varying b(T) until the specified initial value of b( 1) is found")
    has("sw_h164", "each of which started with H( 1) = 164.65")
    said("附录 B 的解法是试不同的第 10 期债务，直到第 1 期的基础货币相符", SW["T"], 1)
    has("sw_b2title", "Table B2", "Another Spectacular Example")
    has("sw_b2b1", "b( 1) = .08109")
    B2 = table("sw_b2m")
    assert np.array_equal(B2[1:], M[1:]) and B2[0] == 0.1448
    said("附录 B 的表 B2 让两种政策从同一个第 1 期债务出发，紧的政策一列与正文的表几乎相同，第 1 期的实际余额印的是 0.1448",
         F["sw_b2title"][0], 1, 1, B2[0])
    # Ricardo's Works, Barro's copy, Signorini's sources
    has("ri_works", "THE WORKS OF DAVID RICARDO")
    has("ri_imprint", "JOHN MURRAY")
    said("McCulloch 编、1888 年印行的", F["ri_imprint"][0])
    said("并对照了第 538—540 页的页面图像", 538, 540)
    R_ = RICARDO
    n = math.log(R_["war"] * R_["rate"] / R_["sinking"] + 1) / math.log(1 + R_["rate"])
    ann = R_["annual"] * (1 - (1 + R_["rate"]) ** -R_["years"]) / R_["rate"]
    assert not np.isclose(ann, R_["war"], rtol=0.01)
    said("按 5\\% 复利，每年 20 万镑积到 2000 万镑要 36.7 年，不是他说的 45 年，45 年期的年金也不完全等于 2000 万镑",
         100 * R_["rate"], R_["sinking"], R_["war"], n, R_["years"], R_["years"], R_["war"])
    has("ba_jstor", "jstor.org/stable/1830663")
    has("sg_letter_src", "ASBI")
    has("sg_note19", "nota ufficiale", "congiuntamente dal Tesoro e dalla Banca d'Italia")
    said("7 月 19 日的联合公告与钱皮关于 1982 年的《结束语》", month("sg_note19", "luglio"), F["sg_note19"][0],
         F["sg_cf82src"][0])
    has("sg_salvemini", "L'indipendenza della Banca centrale e il 'divorzio'")
    said("Salvemini 2009 年的文章", F["sg_salvemini"][0])
    has("bdi_copy", "citazione parziale di brani", "tra virgolette", "indicazione della fonte")
    # the debt of 1994 three ways
    I = italy()
    has("bf_peak", "almost 122 per cent of GDP in 1994")
    said("1994 年意大利的债务率，AMECO 是 116.6\\%，Signorini 说超过 120\\%，Balassone 等人说将近 122\\%", 1994,
         I.loc[1994, "debt_pct_gdp"], F["sg_60_120"][2], F["bf_peak"][0])
    assert F["sg_60_120"][3] == F["bf_peak"][1] == 1994
    top = I["debt_pct_gdp"].idxmax()
    said("AMECO 的最高点在 1995 年，是 119.1\\%", top, I.loc[top, "debt_pct_gdp"])
    D = data(IT).set_index("year")
    first = [int(D[c].first_valid_index()) for c in ("net_lending_pct_gdp", "interest_pct_gdp")]
    assert first == [1995, 1995], first
    said("AMECO 的意大利赤字与利息支出 1995 年才有数，1980 年代的基本赤字只有 Signorini 的平均数一个来源", first[0], 1980)
    said("美国的分解用的是表 B-78 的净利息", 78)
    assert "not the same as the interest paid on the debt held by the public" in data_meta(US)["notes"]
    has("am_page", "AMECO is the annual macro-economic database")


def legacy(F, Y, Q):
    said("意大利 1981 年以前 $r<g$", 1981)
    has("cf_copertura", "obbligo di copertura")
    has("cf_art81", "L'articolo 81 della Costituzione")
    has("cf_pareggio", "pareggio fra le entrate e le uscite correnti")
    has("cf_three", "Autonomia della banca centrale", "codice della contrattazione collettiva")
    said("钱皮 1981 年说，公共支出要有规则", F["cf_title"][1])
    said("宪法第 81 条想加强这一保障", F["cf_art81"][0])
    said("\\chref{ch:credibility}里伯恩斯 1979 年开的方子", 1979)                                    # EVENTS
    said("\\chref{ch:reconstruction}里日本 1949 年的稳定从预算的盈余开始", 1949)                    # EVENTS


def takeaways(F, Y, Q):
    said("债务的动态是 $b_{t+1}=\\frac{1+r}{1+g}b_t-s_t$，让债务率不变要有 $s^{*}=\\frac{r-g}{1+g}b$ 的基本盈余", 1, 1, 1)
    U = us()
    y0, y1 = DECOMP
    change = U.loc[y0, "debt_public_bn"] / U.loc[y0, "gdp_bn"] - U.loc[y1, "debt_public_bn"] / U.loc[y1, "gdp_bn"]
    said("美国 1946—1974 年的债务率降了 84.7 个百分点，六成多来自利率低于增长", y0, y1, 100 * change)
    I = italy()
    said("意大利 1981 年的“离婚”让货币政策自主，基本赤字却没有收，债务率从 56.5\\% 升到 116.6\\%", 1981,
         I.loc[1981, "debt_pct_gdp"], I.loc[1994, "debt_pct_gdp"])


def selfcheck(F, Y, Q):
    E = SELF
    said("$b=60\\%$，$r=5\\%$，$g=3\\%$，让债务率不变的基本盈余是多少？$g=6\\%$ 呢？", E["b"], 100 * E["r"], 100 * E["g"],
         100 * E["g2"])
    said("$s$ 一直是 1\\%，$r=4\\%$，$g=2\\%$，能维持的债务率是多少？", E["s"], 100 * E["r2"], 100 * E["g3"])
    said("今天减税 100，利率 5\\%，明天要多征多少税？", E["cut"], 100 * E["rate"])
    said("1994 年名义 GDP 若增长 8\\%", 1994, 100 * E["g94"])
    s1, s2 = sstar(E["r"], E["g"], E["b"]), sstar(E["r"], E["g2"], E["b"])
    assert s2 < 0
    said("\\item $0.02/1.03\\times60\\approx1.17\\%$；$g=6\\%$ 时是 $-0.01/1.06\\times60\\approx-0.57\\%$", E["r"] - E["g"],
         1 + E["g"], E["b"], s1, 100 * E["g2"], E["r"] - E["g2"], 1 + E["g2"], E["b"], s2)
    b_ = (1 + E["g3"]) * E["s"] / (E["r2"] - E["g3"])
    said("\\item $b=1.02\\times1/0.02=51\\%$", 1 + E["g3"], E["s"], E["r2"] - E["g3"], b_)
    said("\\item 105；全部 100", (1 + E["rate"]) * E["cut"], E["cut"])
    I = italy()
    i94, b94 = I.loc[1994, "long_rate_pct"] / 100, I.loc[1994, "debt_pct_gdp"]
    said("\\item $\\frac{0.1052-0.08}{1.08}\\times116.6\\approx2.72\\%$", i94, E["g94"], 1 + E["g94"], b94,
         sstar(i94, E["g94"], b94))


def ending(F, Y, Q):
    said("回到 1981 年的意大利", F["cf_title"][1])
    has("cf_matured", "urgentemente, in volontà di realizzazione")
    said("预算的整顿到 1990 年代才见效", 1990)
    ff = float(re.search(r"1981 年升到约 ([\d.]+)\\%", chapter("ch49_credibility")).group(1))
    said("同一年，美国的联邦基金利率按年平均升到约 16.4\\%", ff)                                      # EVENTS
    assert tex_text().rstrip().endswith("是下一章的题目。" + NEXT)
    assert f"\\guidequestion{{{NEXT}}}" in chapter("ch51_latamdebt")


def figures_data() -> None:
    """What the figures and their captions assert of their data."""
    S = sw()
    assert all(len(s["x"]) == SW["T"] for s in S.values())
    X = decomposition()
    assert len(X) == DECOMP[1] - DECOMP[0]
    I = italy()
    assert len(I) == 29 and I["debt_pct_gdp"].max() < 125 and I["long_rate_pct"].max() < 22
    U = us()
    assert U["debt_public_pct_gdp"].max() == U.loc[1946, "debt_public_pct_gdp"]
    print(f"ok the data of the figures: {len(S)} solutions of Sargent and Wallace; {len(U)} fiscal years of ERP; "
          f"{len(I)} years of AMECO")


# ---------------------------------------------------------------------------------------------------
# 5. The book
def lives(F) -> list[tuple[str, int | None, int | None, str, str, str]]:
    """The life dates: words, birth, death, row of the name, the name as that row prints it, the heading of the record
    (in the bibliography item loc50)."""
    return [("Carlo Azeglio Ciampi，1920—2016", F["loc_ciampi"][2], F["loc_ciampi"][4], "loc_ciampi",
             "Carlo Azeglio Ciampi", "Ciampi, Carlo Azeglio"),
            ("Beniamino Andreatta，1928—2007", F["loc_andreatta"][1], F["loc_andreatta"][3], "loc_andreatta",
             "Beniamino Andreatta", "Andreatta, Nino"),
            ("Giovanni Spadolini，1925—1994", F["loc_spadolini"][0], F["loc_spadolini"][1], "loc_spadolini",
             "Giovanni Spadolini", "Spadolini, Giovanni"),
            ("Martin Feldstein，1939—2019", F["loc_feldstein_d"][0], F["loc_feldstein_e"][0], "loc_feldstein",
             "Feldstein, Martin S.", "Feldstein, Martin S.")]


# the life dates other chapters give (checked there against their records): words, chapter
OTHER_LIVES = [("Geoffrey Howe，1926—2015", "ch45_monetarism"),
               ("Thomas J. Sargent，1943 年生", "ch48_ratex"),
               ("Neil Wallace，1939 年生", "ch48_ratex"),
               ("David Ricardo，1772—1823", "ch20_say"),
               ("Franco Modigliani，1918—2003", "ch39_consumption"),
               ("Robert J. Barro，1944 年生", "ch49_credibility")]
# what other chapters tell: (words of this chapter, chapter where it is told, words there)
EVENTS = [("\\chref{ch:credibility}说，中央银行管得住货币，管不住预算（本书的解读）", "ch49_credibility",
           "中央银行管得住货币，管不住预算（本书的解读）"),
          ("\\chref{ch:monetarism}讲过，1980 年 3 月 26 日，财政大臣豪", "ch45_monetarism", "1980 年 3 月 26 日是星期三"),
          ("在预算演说里提出中期财政战略", "ch45_monetarism", "中期财政战略"),
          ("这一年度的借款需求后来估计是 135 亿英镑，比 1980 年 3 月的预测多 50 亿英镑", "ch45_monetarism",
           "135 亿英镑，比 1980 年 3 月的预测多 50 亿英镑"),
          ("他们从弗里德曼 1968 年发表的会长演说讲起（\\chref{ch:naturalrate}）", "ch44_naturalrate",
           "1967 年 12 月 29 日是星期五"),
          ("他们从弗里德曼 1968 年发表的会长演说讲起", "ch44_naturalrate", "演说登在次年 3 月的《美国经济评论"),
          ("从\\chref{ch:intro}的合并预算约束式~\\eqref{eq:intro-budget} 出发", "ch01_intro",
           "\\label{eq:intro-budget}"),
          ("\\chref{ch:accounts}的部门余额里，政府的净借出", "ch02_accounts", "叫作\\textbf{净借出}"),
          ("就是\\chref{ch:silver}的式~\\eqref{eq:silver-debt}，只是分母从王室的收入换成了 GDP", "ch13_silver",
           "d_{t+1}=\\frac{1+r}{1+g}\\,d_t-ps,\\qquad ps^{*}=\\frac{r-g}{1+g}\\,d,\\qquad D^{*}=\\frac{PS}{r-g} ."
           "\\label{eq:silver-debt}"),
          ("16 世纪卡斯蒂利亚的 GDP 估计，上下限相差 200\\% 以上", "ch13_silver", "16 世纪卡斯蒂利亚的 GDP 估计，上下限相差 200\\% 以上"),
          ("\\chref{ch:finrevolution}也用收入作分母，拿它比较了英格兰与腓力二世", "ch15_finrevolution", "英格兰与腓力二世"),
          ("\\chref{ch:silver}的 $D^{*}=PS/(r-g)$ 是它的近似", "ch13_silver",
           "\\frac{1+g}{r-g}\\,ps\\;\\approx\\;\\frac{ps}{r-g}"),
          ("\\chref{ch:warfinance}里多马的上限 $a/r$（那里的 $r$ 是收入的增长率）", "ch34_warfinance",
           "是国民收入每年增长的百分比，不是利率"),
          ("\\chref{ch:weimar}的式~\\eqref{eq:weimar-budget} 算过它", "ch26_weimar", "\\label{eq:weimar-budget}"),
          ("\\chref{ch:medieval}引过奥雷姆的话，君主从中得到多少利润，共同体就必然受到多少损失", "ch11_medieval",
           "君主从中得到多少利润，共同体就必然受到多少损失"),
          ("那一章还说，发行货币得到的收入是持币人手中购买力的转移", "ch11_medieval", "它是持币人手中购买力的转移"),
          ("德国的国内公共债务 1920 年相当于 GDP 的 52.6\\%，到 1923 年只剩 0.0\\%", "ch01_intro",
           "1920 年相当于 GDP 52.6\\% 的国内债务，到 1923 年只剩 0.0\\%"),
          ("\\chref{ch:consumption}讲过，莫迪利亚尼", "ch39_consumption", "是\\chref{ch:budget}的题目"),
          ("\\chref{ch:weimar}说过，谁来调整、何时调整，要看制度与政治", "ch26_weimar", "谁来调整、何时调整，要看制度与政治"),
          ("1929 年凯恩斯与亨德森承认，英格兰银行若执行紧缩政策，财政部出钱的支出就会以别的企业为代价", "ch32_generaltheory",
           "英格兰银行若执行紧缩政策，阻止银行信用的扩张，财政部出钱的支出就会以别的企业为代价"),
          ("1929 年凯恩斯与亨德森承认", "ch32_generaltheory", "1929 年 5 月"),
          ("\\chref{ch:songming}说，今天的法定货币仍然是负债，它的价值取决于政府的预算约束", "ch12_songming",
           "今天的法定货币没有到期日，但它仍然是负债，它的价值仍然取决于政府的预算约束"),
          ("债务很高时物价由谁决定，是\\chref{ch:fiscaldominance}的题目", "ch75_fiscaldominance", "债务很高时，物价由谁决定？"),
          ("恶性通胀怎样靠财政改革结束，在\\chref{ch:hyperinflation}", "ch52_hyperinflation", "\\label{ch:hyperinflation}"),
          ("利率低于增长率时，高债务能维持多久，是\\chref{ch:stagnation}的题目", "ch70_stagnation",
           "利率为什么下降了几十年？低利率下，债务还可怕吗？"),
          ("\\chref{ch:finrevolution}说，让违约或通胀的代价落在决定者身上，是中央银行独立与财政规则的出发点", "ch15_finrevolution",
           "让违约或通胀的代价落在决定者身上，是后来中央银行独立与财政规则的出发点"),
          ("欧元区的赤字与债务上限在\\chref{ch:euro}与\\chref{ch:eurocrisis}", "ch60_euro", "\\label{ch:euro}"),
          ("\\chref{ch:credibility}里伯恩斯 1979 年开的方子，头一项就是修改联邦预算程序，让赤字更难出现", "ch49_credibility",
           "头一项是修改联邦预算程序，让赤字更难出现"),
          ("\\chref{ch:accounts}的误区框说，政府赤字与私人盈余的恒等式有两种读法", "ch02_accounts", "恒等式允许这两种读法"),
          ("政府赤字与私人盈余的恒等式有两种读法", "ch02_accounts", "政府赤字“造成”了私人盈余，或者反过来"),
          ("存量—流量一致模型与功能财政那一边，在\\chref{ch:minsky}", "ch63_minsky", "存量—流量一致模型"),
          ("存量—流量一致模型与功能财政那一边", "ch63_minsky", "功能财政"),
          ("\\chref{ch:reconstruction}里日本 1949 年的稳定从预算的盈余开始", "ch35_reconstruction",
           "1949 年的稳定从预算的盈余开始"),
          ("\\chref{ch:mercantilism}说，约翰·劳的体系里出现过政府股权，收益随经济状况变化", "ch16_mercantilism",
           "政府股权，即政府用一种收益随经济状况变化的凭证，代替固定利息的国债"),
          ("同一年，美国的联邦基金利率按年平均升到约 16.4\\%（\\chref{ch:credibility}）", "ch49_credibility",
           "1981 年升到约 16.4\\%"),
          ("\\chref{ch:intro}的式~\\eqref{eq:intro-budget} 把外币债单列一项", "ch01_intro", "\\label{eq:intro-budget}"),
          ("\\chref{ch:credibility}留下的问题，高利率对拉丁美洲的债务意味着什么，是下一章的题目", "ch49_credibility",
           "高利率对拉丁美洲的债务意味着什么，留到\\chref{ch:latamdebt}再讲"),
          (NEXT, "ch51_latamdebt", f"\\guidequestion{{{NEXT}}}")]
# the chapters this one names, and where their labels are
LATER = {"ch:accounts": "ch02_accounts", "ch:consumption": "ch39_consumption", "ch:credibility": "ch49_credibility",
         "ch:euro": "ch60_euro", "ch:eurocrisis": "ch69_eurocrisis", "ch:finrevolution": "ch15_finrevolution",
         "ch:fiscaldominance": "ch75_fiscaldominance", "ch:generaltheory": "ch32_generaltheory",
         "ch:hyperinflation": "ch52_hyperinflation", "ch:intro": "ch01_intro", "ch:medieval": "ch11_medieval",
         "ch:mercantilism": "ch16_mercantilism", "ch:minsky": "ch63_minsky", "ch:monetarism": "ch45_monetarism",
         "ch:naturalrate": "ch44_naturalrate", "ch:reconstruction": "ch35_reconstruction", "ch:silver": "ch13_silver",
         "ch:songming": "ch12_songming", "ch:stagnation": "ch70_stagnation", "ch:warfinance": "ch34_warfinance",
         "ch:weimar": "ch26_weimar"}
# the chapters that point here
POINTERS = ("ch01_intro", "ch02_accounts", "ch11_medieval", "ch12_songming", "ch13_silver", "ch15_finrevolution",
            "ch16_mercantilism", "ch26_weimar", "ch32_generaltheory", "ch34_warfinance", "ch35_reconstruction",
            "ch39_consumption", "ch45_monetarism", "ch49_credibility", "ch52_hyperinflation", "ch68_multipliers",
            "ch70_stagnation", "ch75_fiscaldominance")


def book(F, Q):
    """Life dates and what other chapters tell."""
    t = tex_text()
    L = lives(F)
    for words, born, died, name_row, name, heading in L:
        assert words in t, words
        assert name in Q[name_row] or name == heading, (name_row, Q[name_row])   # the person of the record
        assert f"{born:.0f}—{died:.0f}" in words, words
        COVERED.append(words)
    # the rows of each person come from one record
    for a, b in (("loc_feldstein", "loc_feldstein_d"), ("loc_feldstein", "loc_feldstein_e")):
        assert column("file")[a] == column("file")[b], (a, b)
    has("loc_ciampi", "b. Dec. 9, 1920", "d. Friday [Sept. 16, 2016], aged 95")
    C = F["loc_ciampi"]
    assert day(C[4], 9, C[3]) == "Friday" and C[4] - C[2] - 1 == C[5]               # born in December: aged 95
    has("loc_andreatta", "b. Aug. 11, 1928", "d. Mar. 26, 2007")
    has("loc_spadolini", "(b. 1925; d. 1994)")
    has("loc_feldstein_d", "1939-11-25")
    has("loc_feldstein_e", "2019-06-11")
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
        assert re.search(r"\\(?:chref|ref|nameref)\{ch:budget\}", chapter(ch)), ch
    print(f"ok {len(L) + len(OTHER_LIVES)} life dates, {len(EVENTS)} statements of other chapters, {len(LATER)} other "
          f"chapters named")


# the bibliography item of each document of the snapshots (the authority records: loc50)
ITEM_OF = {"cf1980_50": "bdi1981", "relpage_50": "bdi1981", "bdicopy_50": "bdi1981", "sg2025_50": "signorini2025",
           "qse11_50": "bfp2011", "sw1981_50": "sw1981", "sw1981img_50": "sw1981", "swpage_50": "sw1981",
           "ricardo_50": "ricardo1888", "barro1974_50": "barro1974", "barro1974img_50": "barro1974",
           "modigliani1985_50": "modigliani1985", "hansard1980_50": "hansard1980", "erp1984_50": "erp1984",
           "amecopage_50": "ameco50", "eclegal_50": "ameco50", "erpb76_50": "erp2000d", "erpb77_50": "erp2000d",
           "erpb78_50": "erp2000d", "ameco_50": "ameco50"}
# the sources of each item whose pages it names (printed pages and PDF pages)
PAGES = {"bdi1981": ("cf1980_50",), "signorini2025": ("sg2025_50",), "bfp2011": ("qse11_50",),
         "sw1981": ("sw1981_50", "sw1981img_50"), "barro1974": ("barro1974_50", "barro1974img_50"),
         "erp1984": ("erp1984_50",)}
OWN = {"ameco50", "barro1974", "bdi1981", "bfp2011", "erp1984", "erp2000d", "loc50", "ricardo1888", "signorini2025",
       "sw1981"}
OTHERS = {"loc32", "loc39", "loc45", "loc48", "loc49", "boe1981", "dv2010", "reinhart2008", "erp2000c",
          "modigliani1985", "hansard1980"}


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
    """The printed pages of the rows of the sources (their juan columns begin 'p. N' or 'pp. N-M')."""
    ps = []
    for r in _rows().itertuples():
        if r.file in srcs:
            m_ = re.match(r"pp?\. (\d+)(?:-(\d+))?\b", r.juan)
            if m_:
                ps += range(int(m_.group(1)), int(m_.group(2) or m_.group(1)) + 1)
    return runs(ps)


def pdf(*srcs: str) -> str:
    """The PDF pages of the rows of the sources."""
    ps = []
    for r in _rows().itertuples():
        if r.file in srcs:
            for a, b in re.findall(r"PDF pp?\. (\d+)(?:-(\d+))?", r.juan):
                ps += range(int(a), int(b or a) + 1)
    return runs(ps)


def block() -> tuple[str, dict[str, str], dict[str, str]]:
    """The bibliography block of Chapter 50, its items and all items of the bibliography."""
    bib = (ROOT / "references_zh.tex").read_text(encoding="utf-8")
    start = bib.index("% ---- 第 50 章")
    following = re.search(r"^% ---- 第 \d+ 章", bib[start + 1:], re.MULTILINE)
    end = start + 1 + following.start() if following else bib.index("\\end{thebibliography}")
    text = bib[start:end]
    assert bib.index("% ---- 第 49 章") < start
    items = {m_.group(1): m_.group(2) for m_ in re.finditer(r"\\bibitem\{([^}]+)\}(.*)", text)}
    allitems = {m_.group(1): m_.group(2) for m_ in re.finditer(r"\\bibitem\{([^}]+)\}(.*)", bib)}
    return text, items, allitems


def documents() -> dict[str, dict]:
    """Every document of the three snapshots of data/fetch/budget50.py."""
    out = dict(meta()["sources"])
    for name in (US, IT):
        for key, src in data_meta(name)["documents"].items():
            assert key not in out or out[key]["sha256"] == src["sha256"], key
            out[key] = src
    return out


def unescape(s: str) -> str:
    return re.sub(r"\\([$%&_#~])", r"\1", re.sub(r"\\url\{([^}]*)\}", r"\1", s)).replace("--", "-")


def witnesses(F, Q):
    """The licences and the bibliography block of the chapter."""
    lic = meta()["license"]
    for rid in ("bdi_copy", "sw_reprint", "hw_copyright", "am_license"):
        assert re.search(r"\(rows? [^)]*\b" + rid + r"\b", lic), rid
    for rid in ("bdi_copy", "sw_reprint"):
        assert Q[rid] in lic, rid
    for words in ("17 U.S.C. § 105", "Open Parliament Licence v3.0", "used only to check the quotations", "CC BY 4.0",
                  "public domain", "no photographs are used"):
        assert words in lic, words
    assert "CC BY 4.0" in data_meta(IT)["license"] and "17 U.S.C. § 105" in data_meta(US)["license"]
    text, items, allitems = block()
    assert FETCH.replace("_", "\\_") in text or FETCH in text
    for n in ("budget\\_facts", "budget\\_us\\_1946\\_1985", "budget\\_italy\\_1969\\_1998"):
        assert n in text, n
    assert f"共 {len(items)} 条" in text
    assert set(items) == OWN, sorted(set(items) ^ OWN)
    assert Q["bdi_copy"] in unescape(items["bdi1981"])
    assert Q["sw_reprint"] in unescape(items["sw1981"])
    assert "页面图像" in items["sw1981"] and "pdftoppm" in items["sw1981"]
    assert "页面图像" in items["barro1974"] and "pdftoppm" in items["barro1974"] and "JSTOR" in items["barro1974"]
    assert "只用来核对引文" in items["barro1974"]
    assert "页面图像" in items["ricardo1888"] and "公有领域" in items["ricardo1888"]
    assert "CC BY 4.0" in items["ameco50"] and Q["am_license"].split(" . ")[0] in unescape(items["ameco50"])
    for key in ("erp1984", "erp2000d"):
        assert "17 U.S.C. § 105" in items[key], key
    assert "公共数据" in items["loc50"]
    assert "24 November 2026" in data_meta(IT)["documents"]["ameco_50"]["version"] and "2026 年 11 月 24 日" in \
        items["ameco50"]
    # every document is named by its URL and SHA-256 (the authority records by their URLs)
    for key, s in documents().items():
        auth = key.startswith("loc_")
        item = "loc50" if auth else ITEM_OF[key]
        body = items.get(item) or allitems[item]
        assert unescape(s["url"]) in unescape(body), key
        if not auth:
            assert s["sha256"] in body, key
    assert set(ITEM_OF) == {k for k in documents() if not k.startswith("loc_")}
    # the pages of each work, as the snapshot's rows have them
    for key, srcs in PAGES.items():
        words = f"第 {printed(*srcs)} 页（PDF 第 {pdf(*srcs)} 页）"
        assert words in items[key], (key, words)
    assert "第 538—540 页" in items["ricardo1888"] and "PDF 第 587—589 页" in items["ricardo1888"]
    assert printed("ricardo_50") == "538—540"
    for k, n in (("erpb76_50", 76), ("erpb77_50", 77), ("erpb78_50", 78)):
        p_ = re.search(r"printed p\. (\d+)", data_meta(US)["documents"][k]["version"]).group(1)
        assert re.search(rf"Table B-{n},[^（]*（第 {p_} 页）", items["erp2000d"]), (k, p_)
    assert "第 1446、1447 栏" in allitems["hansard1980"] and "The Fiscal Stance" in allitems["hansard1980"]
    assert "第 168 页" in allitems["modigliani1985"] or "168、" in allitems["modigliani1985"]
    for words, born, died, name_row, name, heading in lives(F):
        assert heading in items["loc50"], heading
    # the titles of the works as the documents print them
    for rid, key, words in (("cf_title", "bdi1981", "CONSIDERAZIONI FINALI"),
                            ("sg_title", "signorini2025", "L'autonomia della Banca d'Italia fra politica ed economia"),
                            ("bf_title", "bfp2011", "Public Debt and Economic Growth in Italy"),
                            ("sw_title", "sw1981", "Some Unpleasant Monetarist Arithmetic"),
                            ("ba_title", "barro1974", "Are Government Bonds Net Wealth?"),
                            ("ec_cover", "erp1984", "Economic Report of the President"),
                            ("ri_works", "ricardo1888", "THE WORKS OF DAVID RICARDO"),
                            ("hw_title", "hansard1980", "THE FISCAL STANCE")):
        has(rid, words)
        assert words.lower() in unescape(items.get(key) or allitems[key]).lower(), (rid, key)
    cited = {k.strip() for c in re.findall(r"\\cite\{([^}]+)\}", tex_text()) for k in c.split(",")}
    assert cited <= set(allitems), sorted(cited - set(allitems))
    own = set(items)
    others = cited - own
    assert others == OTHERS, sorted(others ^ OTHERS)
    assert own <= cited, sorted(own - cited)
    for key, words in (("loc32", "Ricardo, David, 1772--1823"), ("loc39", "Modigliani, Franco"),
                       ("loc45", "Howe, Geoffrey, 1926--2015"), ("loc48", "Sargent, Thomas J."),
                       ("loc48", "Wallace, Neil, 1939-"), ("loc49", "Barro, Robert J.")):
        assert words in allitems[key], (key, words)
    print(f"ok {len(cited)} works cited, {len(items)} in the bibliography block of Chapter 50")


MARKERS = {"本书的解读": 14, "本书的计算": 13, "本书的推导": 5, "本书的概括": 11}


def counts() -> None:
    """The editor's limits: “不能” at most about a dozen; the forbidden words; who decided and who paid stated; the two
    debates left open; the boxes."""
    t = tex_text()
    main_ = re.sub(r"\\begin\{deeper\}\[史料说明\].*?\\end\{deeper\}", "", t, flags=re.DOTALL)
    n = t.count("不能")
    print(f"ok “不能” {n} times")
    assert n <= 12, n
    for words in ("本书没有找到", "没能取得", "没有取得", "没有读到", "没有读"):
        assert words not in main_, words                                          # only in the 史料说明
    narrative = re.sub(r"“[^”]*”", "", t)
    for bad in ("这一节回答", "不是因为", "而是", "详见", "\\textsc", "\\underline", "\\clearpage", "值得注意", "如前所述"):
        assert bad not in narrative, bad
    assert not re.search(r"(?<![意看])见\\(?:chref|secref|figref|tabref|exref|eqref)", t)
    # who decided and who paid
    for words in ("谁作的决定？2 月 12 日", "代价落在谁身上？Balassone 等人"):
        assert words in main_, words
    assert main_.count("代价落在谁身上？") == 1 and main_.count("谁作的决定？") == 1
    # documents are not the subjects of sentences: the author is named
    for bad in ("报告说", "演讲说", "演说说", "论文说", "书里说", "表说", "网页说", "年报说", "备忘录说", "电报说", "新闻稿也说",
                "文集说", "记录说", "法律说", "讲话说", "信说"):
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
        assert s.count("；") <= 1, s
    # the boxes the editor asks for
    assert t.count("\\begin{compare}") == 2 and t.count("\\begin{case}") == 1 and t.count("\\begin{pitfall}") == 1
    assert t.count("\\begin{deeper}[史料说明]") == 1 and t.count("\\begin{keyeq}") == 2
    assert t.count("\\begin{equation}") == 0 and t.count("\\begin{example}") == 4 and t.count("\\fig{") == 3
    assert t.count(GUIDE) == 2
    # the neighbours' topics: a clause or a sentence each
    for label in ("ch:stagnation", "ch:fiscaldominance", "ch:hyperinflation", "ch:euro", "ch:eurocrisis", "ch:minsky",
                  "ch:medieval", "ch:songming", "ch:mercantilism", "ch:reconstruction", "ch:generaltheory",
                  "ch:warfinance", "ch:consumption", "ch:weimar", "ch:naturalrate", "ch:monetarism"):
        assert t.count(f"\\chref{{{label}}}") <= 2, label
    # what other chapters own is not retold: the debt crisis, the fiscal theory of the price level, functional finance
    # and modern monetary theory, the euro's rules, the low rates of today
    for bad in ("布雷迪", "价格水平的财政理论", "现代货币理论", "稳定与增长公约", "马斯特里赫特", "长期停滞"):
        assert bad not in t, bad


def main() -> None:
    df = _rows()
    F, Y, Q = facts(), years(), quotes()
    check_readings(df)
    check_text(df)
    for part in (guide, opening, world, constraint, us_example, ricardo, arithmetic_section, case, italy_section,
                 debate, deeper, legacy, takeaways, selfcheck, ending):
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
