"""Chapter 48 (理性预期与卢卡斯批判): every number and every quotation in zh/ch48_ratex.tex.

    python3 checks/check_ch48.py

Inputs:
  ratex_facts                   quotations of the chapter's sources with their page: the Federal Reserve Bank of Boston's
                                conference volume "After the Phillips Curve" (Edgartown, June 1978: Morris, Lucas and
                                Sargent with their reply, B. M. Friedman, Solow; text layer); Muth (1961), Lucas (1973),
                                Fischer (1977) and Ball, Mankiw and Romer (1988) (text layers); Lucas (1976) and Sargent
                                and Wallace's working paper of April 1974 (page images); Ades, Kiguel and Liviatan (World
                                Bank WPS 1087, text version); the Memorias of the Banco Central de la Republica Argentina
                                for 1978, 1980 and 1981 (page images); the Nobel press release of 1995 and the Nobel terms;
                                the licence of the World Development Indicators; the records of the persons named (Library
                                of Congress). data/fetch/verify_web_quotes.py checks the quotations against the documents;
                                data/fetch/ratex48.py fetches them
  ratex_lucas73                 Lucas (1973), Tables 1 and 2: the moments of the eighteen countries and the estimates of pi
                                (the book's psi) and lambda with their standard errors
  ratex_wdi                     World Development Indicators, Argentina 1970-1990: the GDP deflator, the official exchange
                                rate, GDP growth and external debt
  zh/ch33, ch38, ch39, ch44 ... the statements of other chapters that this chapter repeats (EVENTS); the stubs of Chapters
                                49, 51-55 for what is handed on

This script

1. reads the numbers of every row from its quotation by the rules of READINGS and compares them with the value
   column; the misreadings of the text layers are listed in MISPRINTS;
2. finds every “…” of the text among the renderings of TRANSLATIONS, and the words of the source each one renders
   (KEYWORDS) in the rows; the quotations stay short;
3. checks each number of the text with said(): the phrase is in the text and each number is the value of a row, a
   value of the data snapshots, a teaching input, or arithmetic on them (the two examples, the fixed point of
   eq:ratex-psi solved with scipy.optimize.brentq, the simulation of eq:ratex-lucas76); every Arabic number of the text
   must lie in a phrase said() read (coverage()); every chain a = b of plain arithmetic in the text's math holds
   (arithmetic());
4. checks the key equations as printed and the claims made of them on random numbers (models()), the data of the
   figures (figsrc/fig_ch48.py imports the paths, the fixed point and the simulation from here), the life dates against
   the authority records, what other chapters tell, the licences and the bibliography block of Chapter 48;
5. lists the rows no "% 据:" anchor of the text names (common.anchors).

Set CH48_TEX to a scratch copy of the chapter to run the checks on it (mutation tests).
"""
from __future__ import annotations
import os
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import brentq
from common import ROOT, anchors, load_snapshot, quoted

TEX = Path(os.environ.get("CH48_TEX", ROOT / "zh" / "ch48_ratex.tex"))   # a scratch copy for mutation tests
GUIDE = "人们会预期政策时，政策还有效吗？用历史数据估计的模型，为什么会在政策改变后失效？"
PREV = GUIDE                                        # Chapter 47's NEXT
NEXT = "为什么要把印钞权交给不经选举的人？"            # Chapter 49's question (its stub)
FETCH = "data/fetch/ratex48.py"


def chk(what: str, value, expected=None, tol: float = 1e-6, rel: float = 0.0) -> float:
    """quoted() with a tolerance for floating-point error; a list is compared element by element."""
    if isinstance(value, (list, tuple)):
        assert expected is not None and len(value) == len(expected), (what, value, expected)
        for i, (v, e) in enumerate(zip(value, expected)):
            quoted(f"{what} [{i + 1}]", float(v), e, tol=tol, rel=rel)
        return float(value[0])
    return quoted(what, float(value), expected, tol=tol, rel=rel)


# ---------------------------------------------------------------------------------------------------
# Loaders
@lru_cache(maxsize=None)
def _rows() -> pd.DataFrame:
    df, m = load_snapshot("ratex_facts", dtype=str, keep_default_na=False)
    assert 48 in m["used_in"] and m["fetch"] == FETCH
    assert df["id"].is_unique
    return df


@lru_cache(maxsize=None)
def meta() -> dict:
    return load_snapshot("ratex_facts")[1]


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


def page(rid: str) -> int:
    """The first printed page number of a row's juan column: 'p. 18 (PDF p. 19)' -> 18."""
    return int(re.search(r"pp?\. (\d+)", column("juan")[rid]).group(1))


def chapter(name: str) -> str:
    """Another chapter's text without its comment lines."""
    t = (ROOT / "zh" / f"{name}.tex").read_text(encoding="utf-8")
    return "\n".join(l for l in t.splitlines() if not l.lstrip().startswith("%"))


@lru_cache(maxsize=None)
def data(name: str) -> pd.DataFrame:
    df, m = load_snapshot(name)
    assert 48 in m["used_in"] and m["fetch"] == FETCH, name
    return df


@lru_cache(maxsize=None)
def data_meta(name: str) -> dict:
    return load_snapshot(name)[1]


# ---------------------------------------------------------------------------------------------------
# 1. Readings of the numbers (the same rules wrote the value column when the snapshot was built)
SMALL = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
         "ten": 10, "eleven": 11, "twelve": 12, "sixteen": 16, "eighteen": 18}


def cardinal(s: str) -> float:
    """An English cardinal: 'eighteen'."""
    return float(sum(SMALL.get(w, 0) for w in s.lower().replace("-", " ").split()))


def figure(s: str) -> float:
    """'1,000', '30.5', '.28', '-0.15' and full-width digits."""
    return float(unicodedata.normalize("NFKC", s).replace(",", "").replace("−", "-"))


def spanish(s: str) -> float:
    """A Spanish figure: a point between thousands, a decimal comma ('7.288,3' is 7288.3)."""
    return float(s.replace(".", "").replace(",", "."))


def prepare(text: str) -> str:
    """A quotation ready for its figures: the Unicode compatibility forms (full-width digits)."""
    return unicodedata.normalize("NFKC", text)


# a figure with its sign: a minus that follows no letter, digit, bracket, per cent sign or point
FIGURES = re.compile(r"((?<![\w)%.,])[-−])?(\d[\d,]*(?:\.\d+)?|\.\d+)")
HOW = {"num": figure, "es": spanish, "card": cardinal}
# id -> [(phrase, how)], in order. A phrase 'context|word' is searched as a whole and read from `word`. Rows not
# listed are read with all the figures of the prepared quotation, with their signs; an empty list reads nothing.
READINGS: dict[str, list[tuple[str, str]]] = {
    "ls_contracts": [], "ls_fn13a": [], "lr_caution": [], "mu_nerlove": [], "kl_temporary": [], "bmr_corr": [],
    "l73_1972": [("my |1972", "num")],
    "l73_data": [("from |eighteen", "card"), ("years |1951", "num"), ("-|67", "num")],
    "l73_range": [("the |sixteen", "card"), ("from |.287", "num"), ("to |.910", "num"), ("the |two", "card"),
                  ("of |10", "num")],
    "l76_offon": [("of |5", "num"), ("of |one", "card")],
    "l76_rates": [("of |.14", "num"), ("of |.15", "num")],
    "loc_muth_note": [("b. |1930", "num")],
    "b78_tariffs": [("de |5,9", "es"), ("de |4,5", "es")],
    "b78_fn": [("abril de |1979", "num"), ("cuatrimestre de |1979", "num"), ("del |4,3", "es"), ("al |3,7", "es")],
    "b80_deficit": [("Durante |1980", "num"), ("del |3,0", "es"), ("en |1979", "num"), ("del |1,6", "es")],
    "b81_gdp": [("disminuyó |6,1", "es"), ("manufacturero |16,0", "es")],
    "b81_reserves": [("Dls. |7.288,3", "es"), ("diciembre de |1980", "num"), ("Dls. |4.289,8", "es"),
                     ("marzo de |1981", "num")],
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
MISPRINTS = [("mo_tenyears", "LucasSargent", "'LucasSargent' for 'Lucas-Sargent'"),
             ("ls_title", "Eo", "'Eo' for 'E.'"),
             ("ls_xpercent", "noffeedback", "'noffeedback' for 'no-feedback'"),
             ("ls_fn13a", "maeroeconomic", "'maeroeconomic' for 'macroeconomic'"),
             ("mu_notassert", "I t", "'I t' for 'It'"),
             ("l73_title", "Output-InflationTradeofs", "'Output-InflationTradeofs' for 'Output-Inflation Tradeoffs'"),
             ("l73_range", "*", "'*' for 'π'"),
             ("l73_t1head", "TABLE1-DESCRIPTIVESTATISTICS", "'TABLE1-DESCRIPTIVESTATISTICS' for 'TABLE 1-DESCRIPTIVE "
                                                            "STATISTICS'"),
             ("bmr_004", "ax", "'ax' for 'σx'"),
             ("kl_infl", "IIrflation", "'IIrflation' for 'Inflation'"),
             ("kl_t1head", " j ", "'j' for '|'")]
N_QUOTED = 71
IMAGES = ("lucas1976img_48", "sw1974img_48", "bcra1978img_48", "bcra1980img_48", "bcra1981img_48")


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
    # the rows read on page images name a scan without a text layer, and the notes say they were read by eye
    for key, s in src.items():
        assert (s["format"] == "image") == (key in IMAGES), key
        if s["format"] == "image":
            assert "without a text layer" in s["version"] and "pdftoppm" in s["version"], key
            assert key in notes, key
    assert "every quotation and number was read on the image" in notes
    print(f"ok {len(df)} rows; {len(MISPRINTS)} misreadings named in the notes")


# ---------------------------------------------------------------------------------------------------
# 2. The quotations of the text: each “…” is a rendering of words of rows
TRANSLATIONS = {
    "部分的理论真空": ("mo_vacuum",),
    "陷入混乱": ("mo_disarray",),
    "大规模的计量经济学失败": ("ls_highest",),
    "简单的事实": ("ls_wild",),
    "子弹却是真的": ("so_guns",),
    "一律是否定的": ("l76_uniform",),
    "理性的": ("mu_rational",),
    "内行人": ("mu_insider",),
    "调整系数": ("mu_nerlove",),
    "有利": ("l73_two",),
    "只要不去用它": ("l73_us_b",),
    "或者滥用": ("l73_fade",),
    "理性": ("sw_cover",),
    "借口": ("sw_adhoc",),
    "非积极": ("ls_contracts",),
    "神秘的转变": ("l76_mysterious",),
    "卢卡斯批判": ("nb_critique",),
    "长期": ("l76_nobearing",),
    "毫无关系": ("l76_nobearing",),
    "不利": ("l76_initial",),
    "噪声": ("l76_noise",),
    "游戏规则": ("ls_rules",),
    "肮脏战争": ("loc_videla_note",),
    "明确的参照框架": ("b78_aim",),
    "小表": ("kl_tablita",),
    "缺席": ("kl_absent",),
    "被预期的货币增长": ("bf_lag",),
    "童贞": ("so_virginity",),
    "自杀": ("so_grades",),
}
# the words of the source each rendering renders, in the quotation
KEYWORDS = {
    "mo_vacuum": ["a partial vacuum of economic theory"],
    "mo_disarray": ["in disarray"],
    "ls_highest": ["econometric failure on a grand scale"],
    "ls_wild": ["simple matters of fact"],
    "so_guns": ["the bullets are real"],
    "l76_uniform": ["the results are uniformly negative"],
    "mu_rational": ['"rational."'],
    "mu_insider": ['"insider"'],
    "mu_nerlove": ['"coefficient of adjustment"'],
    "l73_two": ['"favorable"'],
    "l73_us_b": ["as long as it remains unused"],
    "l73_fade": ["or abused"],
    "sw_cover": ['"Rational" Expectations'],
    "sw_adhoc": ["our excuse"],
    "ls_contracts": ['"nonactivist"'],
    "l76_mysterious": ["mysterious transformation"],
    "nb_critique": ['"Lucas critique"'],
    "l76_nobearing": ['"long-run"', "has no bearing"],
    "l76_initial": ['"adverse"'],
    "l76_noise": ['"noise"'],
    "ls_rules": ['"rules of the game,"'],
    "loc_videla_note": ["so-called Dirty War"],
    "b78_aim": ["marco de referencia explícito"],
    "kl_tablita": ["the Tablita"],
    "kl_absent": ["that of being absent"],
    "bf_lag": ['"anticipated money growth"'],
    "so_virginity": ["loss of virginity"],
    "so_grades": ["suggests suicide"],
}


def tex_text() -> str:
    return "\n".join(l for l in TEX.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("%"))


def text_quotations() -> list[str]:
    """The “…” of the text; the closing question is Chapter 49's and the chapter's own question is in the guide and at
    the end of the opening (both checked by guide() and opening())."""
    t = tex_text().rstrip()
    assert t.endswith(NEXT), "the last words are not Chapter 49's question"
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
# what is not a number of the story: labels, citations, cross-references, the key equations (models() reads them), the
# sub- and superscripts of the math, the numbers of the parts of the examples ((1)-(3)), the figures' labels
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
    assert n >= 12, n
    print(f"ok {n} equalities of plain arithmetic in the text")


def paragraph(start: str) -> str:
    """The paragraph of the text that contains `start`, from `start` to its end."""
    t = tex_text()
    return t[t.index(start):].split("\n")[0]


MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "setiembre", "octubre",
         "noviembre", "diciembre"]                    # the Memorias spell September 'setiembre'


def month(rid: str, name: str) -> int:
    """The month a row prints by its English or Spanish name."""
    has(rid, name)
    low = name.lower()
    return ([m.lower() for m in MONTHS].index(low) if low in [m.lower() for m in MONTHS] else MESES.index(low)) + 1


def decade(rid: str, k: int = 0) -> int:
    """A decade a row names ('the 1970s'): the value, checked to be printed with its 's'."""
    v = int(facts()[rid][k])
    has(rid, f"{v}s")
    return v


# ---------------------------------------------------------------------------------------------------
# The data: Lucas (1973) and the World Development Indicators
VOLATILE = ("Argentina", "Paraguay")                 # Lucas's two volatile price countries


@lru_cache(maxsize=None)
def lucas73() -> pd.DataFrame:
    """Lucas (1973), Tables 1 and 2, one row a country."""
    df = data("ratex_lucas73").set_index("country")
    assert df.index.is_unique and len(df) == 18 and df.notna().all().all()
    return df


def stable() -> pd.DataFrame:
    return lucas73().drop(list(VOLATILE))


@lru_cache(maxsize=None)
def wdi_values() -> dict[tuple[str, int], float]:
    df = data("ratex_wdi")
    assert set(df["countrycode"]) == {"ARG"}
    out = {(r.indicator, int(r.year)): float(r.value) for r in df.itertuples()}
    assert len(out) == len(df)
    return out


DEFL, FX, GDP, DEBT = "NY.GDP.DEFL.KD.ZG", "PA.NUS.FCRF", "NY.GDP.MKTP.KD.ZG", "DT.DOD.DECT.CD"


def wdi(ind: str, y: int) -> float:
    return wdi_values()[(ind, y)]


def fx_rise(y: int) -> float:
    """The rise of pesos a dollar from y - 1 to y, per cent."""
    return 100 * (wdi(FX, y) / wdi(FX, y - 1) - 1)


def deflator(y: int) -> float:
    return wdi(DEFL, y)


# ---------------------------------------------------------------------------------------------------
# The teaching models
EX = dict(a=1.0, c=0.8, u1=-1.0, c2=0.5, T=4)                       # ex:ratex-cobweb and Figure ratex_cobweb
PSI = dict(gamma=5.0, tau2=0.0001)                                 # ex:ratex-psi and Figure ratex_lucas73
SIM = dict(seed=48, n=30, pibar=(2.0, 8.0), tg=0.5, sd_pi=1.5, sd_y=0.5)   # Figure ratex_critique
EQ_COBWEB = "p_t=-\\frac{c}{a}\\,p^{e}_t-\\frac{u_t}{a} .\\label{eq:ratex-cobweb}"
EQ_RE = "p^{e}_t=\\E_{t-1}\\,p_t ,\\label{eq:ratex-re}"
EQ_ADAPTIVE = "p^{e}_t=p^{e}_{t-1}+\\eta\\,(p_{t-1}-p^{e}_{t-1}),\\qquad \\eta=\\frac{a}{a+c} ,\\label{eq:ratex-adaptive}"
EQ_SUPPLY = ("y_t=\\theta\\gamma\\,(\\pi_t-\\E_{t-1}\\pi_t)+\\lambda\\,y_{t-1},\\qquad \\theta=\\frac{\\tau^{2}}"
             "{\\sigma^{2}+\\tau^{2}} ,\\label{eq:ratex-supply}")
EQ_OUTPUT = ("y_t=\\psi\\,(\\Delta x_t-\\delta)+\\lambda\\,y_{t-1},\\qquad \\psi=\\frac{\\theta\\gamma}{1+\\theta\\gamma} ,"
             "\\label{eq:ratex-output}")
EQ_PSI = "\\psi=\\frac{\\gamma\\tau^{2}}{(1-\\psi)^{2}\\sigma^{2}_{x}+(1+\\gamma)\\tau^{2}} ,\\label{eq:ratex-psi}"
EQ_RULE = "\\Delta m_t=\\mu+\\kappa\\,y_{t-1}+\\varepsilon_t \\label{eq:ratex-rule}"
EQ_SW = "y_t=\\psi\\,\\varepsilon_t+\\lambda\\,y_{t-1} ,\\label{eq:ratex-sw}"
EQ_LUCAS76 = "y_t=\\theta\\gamma\\,(\\pi_t-\\bar\\pi) .\\label{eq:ratex-lucas76}"


def cobweb(T: int, a: float = EX["a"], c: float = EX["c"], u1: float = EX["u1"], rational: bool = False) -> np.ndarray:
    """Prices of periods 0..T of eq:ratex-cobweb, from equilibrium, a shock u1 in period 1 only: expectations the last
    price (naive) or rational (the shock unforeseen: p^e = 0)."""
    p = [0.0]
    for t in range(1, T + 1):
        u = u1 if t == 1 else 0.0
        pe = 0.0 if rational else p[-1]
        p.append(-c / a * pe - u / a)
    return np.array(p)


def eta(a: float, c: float) -> float:
    return a / (a + c)


def psi(varx: float, gamma: float = PSI["gamma"], tau2: float = PSI["tau2"]) -> float:
    """The fixed point of eq:ratex-psi in (0, gamma/(1+gamma)], by scipy.optimize.brentq."""
    f = lambda s: s - gamma * tau2 / ((1 - s) ** 2 * varx + (1 + gamma) * tau2)  # noqa: E731
    hi = gamma / (1 + gamma)
    if varx == 0:
        return hi
    return brentq(f, 1e-12, hi)


def unique_psi(varx: float, gamma: float = PSI["gamma"], tau2: float = PSI["tau2"]) -> bool:
    """eq:ratex-psi has one root in (0, gamma/(1+gamma)) (the sign changes on a fine grid), and the plain iteration
    psi <- right side, started at gamma/(1+gamma), converges to it."""
    s = np.linspace(1e-9, gamma / (1 + gamma), 20001)
    f = s - gamma * tau2 / ((1 - s) ** 2 * varx + (1 + gamma) * tau2)
    x = gamma / (1 + gamma)
    for _ in range(500):
        x = gamma * tau2 / ((1 - x) ** 2 * varx + (1 + gamma) * tau2)
    return int(np.sum(np.diff(np.sign(f)) != 0)) == 1 and np.isclose(x, psi(varx, gamma, tau2))


@lru_cache(maxsize=None)
def simulation() -> dict:
    """Figure ratex_critique: eq:ratex-lucas76 for 2 x 30 years; mean inflation 2 then 8, inflation about its mean with
    sd 1.5, output with an extra disturbance of sd 0.5; OLS of output on inflation over the first 30 years
    (numpy.linalg.lstsq)."""
    S = SIM
    rng = np.random.default_rng(S["seed"])
    e = rng.standard_normal((2, 2 * S["n"]))
    pibar = np.r_[np.full(S["n"], S["pibar"][0]), np.full(S["n"], S["pibar"][1])]
    pi = pibar + S["sd_pi"] * e[0]
    y = S["tg"] * (pi - pibar) + S["sd_y"] * e[1]
    A = slice(0, S["n"])
    X = np.c_[np.ones(S["n"]), pi[A]]
    beta = np.linalg.lstsq(X, y[A], rcond=None)[0]
    return dict(pi=pi, y=y, pibar=pibar, a=beta[0], b=beta[1], predicted=beta[0] + beta[1] * S["pibar"][1],
                actual=y[S["n"]:].mean())


def ratio_transitory(r: float, d: float) -> float:
    """Lucas's ratio for a frequently imposed, always transitory credit."""
    return (2 + r - d) / (r + d)


def ratio_offon(r: float, d: float, q: float) -> float:
    """Lucas's ratio for a credit off on average 1/q years and on for one: [1 + r + q(1 - d)]/(r + d)."""
    return (1 + r + q * (1 - d)) / (r + d)


def models() -> None:
    t = TEX.read_text(encoding="utf-8")
    for eq in (EQ_COBWEB, EQ_RE, EQ_ADAPTIVE, EQ_SUPPLY, EQ_OUTPUT, EQ_PSI, EQ_RULE, EQ_SW, EQ_LUCAS76):
        assert eq in t, eq
    rng = np.random.default_rng(48)
    for _ in range(500):
        a, c = rng.uniform(0.2, 3, 2)
        # eq:ratex-cobweb: demand -a p, supply c p^e + u, cleared
        pe, u = rng.normal(size=2)
        p = -c / a * pe - u / a
        assert np.isclose(-a * p, c * pe + u)
        # eq:ratex-re with an unforeseeable shock: p^e = 0 is the expectation of the price it gives
        assert np.isclose(np.mean(-c / a * 0.0 - rng.normal(size=1) * 0), 0.0)
        # eq:ratex-adaptive: with u a random walk, the rational p^e_t = -u_{t-1}/(a+c) follows the adaptive rule
        T = 30
        uu = np.cumsum(rng.normal(size=T))
        pe = np.r_[0.0, -uu[:-1] / (a + c)]                                       # p^e_t for t = 0..T-1 (u_{-1} = 0)
        pp = -c / a * pe - uu / a
        for k in range(1, T):
            assert np.isclose(pe[k], pe[k - 1] + eta(a, c) * (pp[k - 1] - pe[k - 1]))
        # the naive cobweb multiplies the price by -c/a each period
        P = cobweb(8, a, c, rng.uniform(-2, 2))
        assert np.allclose(P[2:], -c / a * P[1:-1])
        # eq:ratex-supply: the signal extraction and the sum over markets
        s2, t2, g = rng.uniform(0.01, 2, 3)
        th = t2 / (s2 + t2)
        Pbar, Pt, z = rng.normal(size=3)
        est = th * Pbar + (1 - th) * (Pt + z)                                    # the best estimate (normal prior/noise)
        assert np.isclose(g * ((Pt + z) - est), g * th * (Pt + z - Pbar))
        # eq:ratex-output: the solution satisfies supply, demand (x = P + y) and rational expectations
        lam, delta = rng.uniform(-0.5, 0.95), rng.uniform(0, 0.1)
        ps = th * g / (1 + th * g)
        y_prev = rng.normal()
        dx = delta + rng.normal()
        y = ps * (dx - delta) + lam * y_prev
        pi = dx - (y - y_prev)
        epi = delta - (lam * y_prev - y_prev)                                    # E_{t-1} pi_t under the solution
        assert np.isclose(y, th * g * (pi - epi) + lam * y_prev)
        assert np.isclose(pi - epi, (1 - ps) * (dx - delta))
        # eq:ratex-psi: the fixed point gives psi = theta gamma/(1 + theta gamma) with sigma^2 = (1-psi)^2 sigma_x^2
        vx, gg, tt = rng.uniform(1e-5, 0.05), rng.uniform(1, 20), rng.uniform(1e-5, 1e-3)
        s = psi(vx, gg, tt)
        thx = tt / ((1 - s) ** 2 * vx + tt)
        assert np.isclose(s, thx * gg / (1 + thx * gg))
        assert psi(vx * 2, gg, tt) < s < gg / (1 + gg)                         # less stable demand, smaller psi
        # eq:ratex-sw: under the rule eq:ratex-rule the output path does not depend on mu or kappa
        eps = rng.normal(size=20)
        out = {}
        for mu, kappa in ((0.0, 0.0), (rng.uniform(0, 0.1), rng.uniform(-2, 0))):
            yy, ys = 0.0, []
            for k in range(20):
                dx = mu + kappa * yy + eps[k]
                edx = mu + kappa * yy                                            # the public knows the rule
                y_new = ps * (dx - edx) + lam * yy
                pi = dx - (y_new - yy)
                epi = edx - (lam * yy - yy)
                assert np.isclose(y_new, th * g * (pi - epi) + lam * yy)
                yy = y_new
                ys.append(yy)
            out[(mu, kappa)] = np.array(ys)
        v = list(out.values())
        assert np.allclose(v[0], v[1])
        # with pi^e = pi_{t-1} the rule matters: the first period after a shock differs with kappa
        def adaptive(kappa):
            yy, pim, ys = 0.0, 0.0, []
            for k in range(6):
                dx = kappa * yy + (1.0 if k == 0 else 0.0)
                # y - lam y_prev = theta gamma (pi - pi_prev), pi = dx - (y - y_prev): solve for y
                y_new = (th * g * (dx + yy - pim) + lam * yy) / (1 + th * g)
                pim = dx - (y_new - yy)
                yy = y_new
                ys.append(yy)
            return np.array(ys)
        assert not np.allclose(adaptive(0.0), adaptive(-0.5))
        # Lucas's ratios
        r, d = rng.uniform(0.01, 0.3, 2)
        assert ratio_transitory(r, d) > ratio_offon(r, d, 0.2) > 1                 # both above Hall and Jorgenson's
    print("ok the key equations and the claims made of them on 500 random draws")


# ---------------------------------------------------------------------------------------------------
# 4. The text, section by section
def guide(F, Y, Q):
    t = TEX.read_text(encoding="utf-8")
    assert f"\\guidequestion{{{GUIDE}}}" in t and GUIDE == PREV
    assert chapter("ch47_oil").rstrip().endswith(PREV)                          # 第 47 章交来的问题
    assert "\\guideprereq{\\chref{ch:naturalrate}\\enspace\\nameref{ch:naturalrate}；\\chref{ch:phillips}\\enspace" \
           "\\nameref{ch:phillips}}" in t
    said("推导卢卡斯（1972）的不完全信息模型", F["nb_1972"][0])
    said("（按他 1973 年的简化形式）", int(re.search(r"June (\d{4})", documents()["lucas1973_48"]["version"]).group(1)))
    said("说明卢卡斯批判（1976）对宏观计量模型的含义", F["nb_critique"][0])
    said("评估萨金特与华莱士（1975）政策无效命题的条件与证据", F["ls_ref30"][1])
    assert "\\chapterstub" not in t


def opening(F, Y, Q):
    has("c19_title", "Edgartown, Massachusetts", "THE FEDERAL RESERVE BANK OF BOSTON", "AFTER THE PHILLIPS CURVE")
    said("1978 年 6 月，波士顿联邦储备银行在马萨诸塞州的埃德加敦开了一次会", F["c19_title"][0], month("c19_title", "June"))
    has("c19_series", "Conference Series No.")
    said("是该行会议丛书的第 19 种", F["c19_series"][0])
    has("mo_who", "President, Federal Reserve Bank of Boston")
    has("c19_toc", "Opening Remarks FRANK E. MORRIS")
    has("mo_disarray", "Lucas and Sargent suggest")
    has("mo_kennedy", "Kennedy Treasury")
    has("mo_sixties", "small econometric models", "early sixties")
    has("mo_school", "a new school of theory")
    has("mo_tenyears", "in ten years")
    has("mo_retire", "ten years from now")
    has("ls_who", "University of Chicago", "University of Minnesota")
    has("ls_title", "After Keynesian Macroeconomics")
    said("1970 年代给宏观计量模型来了一次决定性的检验", decade("ls_test"))
    has("ls_four", "late 1960s", "4 percent annual rate of inflation")
    said("1960 年代后期的模型预言，美国的失业率可以持续保持在 4\\%，同时通胀每年 4\\%", decade("ls_four"), *F["ls_four"][1:])
    has("ls_urged", "a deliberate policy of inflation")
    said("本该带来 1940 年代以来最低的平均失业率", decade("ls_lowest"))
    said("实际上，失业是 1930 年代以来最高的", decade("ls_highest"))
    has("ls_wild", "wildly incorrect", "fundamentally flawed")
    has("bf_who", "Harvard University")
    has("bf_rhetoric", "a lower rhetorical profile")
    has("so_who", "Massachusetts Institute of Technology")
    has("so_guns", "streets of Edgartown", "antique pop guns", "fired at you by the Federal Reserve")
    assert paragraph("讨论人的话也不客气").endswith(GUIDE)                       # the opening ends with the question


def world(F, Y, Q):
    said("卢卡斯 1976 年说，据他所知，最早含有交替关系的工资—物价部分，在 1955 年版的克莱因—戈德伯格模型里",
         F["ls_ref17"][3], F["l76_kg"][0])
    has("l76_kg", "(as far as I know)", "Klein-Goldberger")
    has("l76_persisted", "minimal conceptual change", "all current generation forecasting models")
    has("l76_uniform", "Phelps-Friedman hypothesis", "will not alter the average rate of unemployment",
        "simulation experiments")
    has("so_supply", "utterly neglected")
    has("so_shocks", "food, oil, nonfuel minerals, and the depreciation of the dollar", "by surprise")
    said("1970 年代来自粮食、石油、非燃料矿产与美元贬值的一连串供给冲击", decade("so_shocks"))
    said("解释得了 1970 年代的故事", decade("so_rebuild"))
    said("按 1995 年诺贝尔奖新闻稿的说法，理性预期假说的第一个精确表述", F["nb_prize"][1])
    said("1961 年提出的", F["nb_muth"][0])
    said("这个假说直到 1970 年代才受到重视", F["nb_muth"][1])
    assert F["nb_muth"][0] == F["mu_journal"][2]                                  # the paper of July 1961
    has("mu_cit", "Carnegie Institute of Technology")
    has("loc_muth_note", "Carnegie Inst. of Technology")
    has("nb_adaptive", "adaptive expectations")
    has("l73_gsia", "Carnegie-Mellon University")
    said("卢卡斯 1973 年的论文署卡内基—梅隆大学的工业管理研究生院", Y["l73_gsia"])
    said("1978 年他已在芝加哥大学", Y["ls_who"])
    has("sw_support", "Federal Reserve Bank of Minneapolis", "does not necessarily endorse the conclusions")
    said("1974 年的工作论文由明尼阿波利斯联邦储备银行资助", F["sw_cover"][0])


def muth(F, Y, Q):
    has("mu_def", "informed predictions of future events", "the relevant economic theory")
    has("mu_insider", "inventory speculation", "operating a firm", "selling a price forecasting service")
    has("mu_market", "isolated market", "fixed production lag", "cannot be stored")
    has("mu_weather", "weather")
    said("$a,c>0$（本书的推导）", 0)
    said("即预期等于模型本身在 $t-1$ 期给出的条件期望", 1)
    said("$\\E_{t-1}u_t=0$，就得到 $p^{e}_t=0$", 0, 0)
    has("mu_equals", "expected price equals the equilibrium price")
    has("mu_permanent", "all future conditions of supply")
    has("mu_trend", "technological change differed from its trend")
    has("mu_geometric", "geometrically weighted moving average")
    has("mu_nerlove", "Nerlove", "supply elasticity", "demand and the supply coefficients")
    said("15 年后，卢卡斯把同样的道理用到整个宏观计量模型上", F["ls_ref17"][3] - F["mu_journal"][2])
    # ex:ratex-cobweb
    E = EX
    said("设 $a=1$，$c=0.8$，价格原在均衡，第 1 期歉收，$u_1=-1$，以后 $u_t=0$", E["a"], E["c"], 1, E["u1"], 0)
    said("前 4 期的价格各是多少", E["T"])
    said("$c=0.5$ 时又是多少", E["c2"])
    P, R = cobweb(E["T"]), cobweb(E["T"], rational=True)
    said("（1）$p^{e}_1=p_0=0$，$p_1=-u_1/a=1$", 0, P[1])
    said("此后 $p_2=-0.8\\times1=-0.8$，$p_3=0.64$，$p_4=-0.512$，正负交替，幅度每期缩小两成", E["c"] / E["a"], P[1], P[2],
         P[3], P[4])
    assert np.isclose(abs(P[3] / P[2]), 0.8) and np.all(np.sign(P[1:]) == [1, -1, 1, -1])   # 两成; 正负交替
    said("（2）$p^{e}_t=0$，$p_1=1$，第 2 期起回到 0", 0, R[1], 2, R[2])
    assert np.allclose(R[2:], 0)
    said("（3）$\\eta=1/1.8\\approx0.56$，$c=0.5$ 时 $\\eta=1/1.5\\approx0.67$", 1, E["a"] + E["c"], eta(E["a"], E["c"]),
         E["c2"], 1, E["a"] + E["c2"], eta(E["a"], E["c2"]))
    assert eta(E["a"], E["c2"]) > eta(E["a"], E["c"])                            # 供给越不敏感，预期跟得越快
    said("第 1 期歉收，$u_1=-1$，参数是教学用的假设", 1, E["u1"])
    said("琥珀色虚线按理性预期，第 2 期起回到均衡", 2)
    said("按理性预期，供给者知道歉收不会重演，第 2 期就照常生产", 2)
    has("mu_notassert", "scratch work of entrepreneurs", "perfect", "all the same")
    has("mu_cross", "negligible", "not strongly correlated")
    has("l76_divining", "unnatural powers of instantly divining")
    said("卢卡斯 1976 年也说，这种看法并不认为人们有瞬间看穿政策真实结构的非凡本领", Y["l76_divining"])


def lucas(F, Y, Q):
    has("nb_1972", "short run but vertical in the long run")
    said("卢卡斯 1972 年的一项研究", F["nb_1972"][0])
    said("卢卡斯 1973 年说，供给者行为大致如此的一般均衡模型，在他 1972 年的论文里", Y["l73_1972"], F["l73_1972"][0])
    said("本章按 1973 年那篇的简化写法推导", Y["l73_1972"])
    has("l73_scattered", "scattered, competitive markets")
    has("l73_perceived", "outside observer")
    has("l73_inference", "exact inference of the log of the current general price level")
    said("$\\theta\\bar P_t+(1-\\theta)(P_t+z_t)$", 1)
    said("$\\theta$ 接近 1，价格的变动多半是相对价格的变动", 1)
    said("物价水平波动很大，$\\theta$ 接近 0", 0)
    has("l73_vertical", "nearly vertical")
    has("l73_demand", "log of nominal GNP")   # Lucas's own assumption: Δx independent normal, mean δ (text layer garbled)
    said("通胀的意外是 $(1-\\psi)(\\Delta x_t-\\delta)$，方差 $\\sigma^{2}=(1-\\psi)^{2}\\sigma^{2}_{x}$", 1, 1)
    has("l73_two", "will not increase average output", "the higher the variance in average prices")
    D, St = lucas73(), stable()
    assert set(D.index) == set(data_meta("ratex_lucas73")["definitions"]["countries"])
    assert len(D) == F["l73_data"][0]
    said("他检验用的是 18 个国家 1951—1967 年的年度时间序列", F["l73_data"][0], F["l73_data"][1], 1900 + F["l73_data"][2])
    # the two volatile price countries are those of the largest variance of prices
    assert set(D["var_dp"].nlargest(2).index) == set(VOLATILE)
    R = F["l73_range"]
    assert len(St) == R[0] and np.isclose(St["pi"].min(), R[1]) and np.isclose(St["pi"].max(), R[2])
    assert len(VOLATILE) == R[3] and D.loc[list(VOLATILE), "pi"].max() < R[1] / R[4]   # smaller by a factor of 10
    said("16 个物价稳定的国家约在 0.3 到 0.9 之间，两个物价波动大的国家要小到十分之一", R[0], R[1], R[2])
    assert St["pi"].idxmax() == "United States"
    said("这两国是阿根廷与巴拉圭，估计值分别是 0.011 与 0.022，美国在 16 国中最高", D.loc["Argentina", "pi"],
         D.loc["Paraguay", "pi"], len(St))
    us = D.loc["United States", "var_dx"]
    said("名义 GNP 增长的方差，阿根廷是美国的 24 倍，巴拉圭是 54 倍", D.loc["Argentina", "var_dx"] / us, D.loc["Paraguay", "var_dx"] / us)
    said("高通胀国家的需求方差约为稳定国家的 10 倍", F["l73_var10"][0])
    has("l73_var10", "on the order of 10 times")
    said("卢卡斯（1973）18 个国家的 $\\psi$ 估计值", Y["l73_data"], len(D))
    said("琥珀色虚线是式~\\eqref{eq:ratex-psi}在 $\\gamma=5$、$\\tau^{2}=0.0001$ 时的值", PSI["gamma"], PSI["tau2"])
    said("数据：Lucas（1973）表 1、表 2", Y["l73_data"], 1, 2)
    has("l73_t1head", "TABLE1"), has("l73_t2head", "BY COUNTRY")
    has("l73_us_a", "United States", "increase nomi-")
    has("l73_us_b", "large initial effect on real output", "small, positive initial effect", "favorable")
    has("l73_arg", "Argentina", "equal, contemporaneous price movements", "no discernible effect")
    has("l73_fade", "fade away the more frequently it is used")
    vd = D.loc[list(VOLATILE)]
    assert (vd["var_dx"] > St["var_dx"].max()).all() and (vd["pi"] < St["pi"].min()).all()   # 右下角
    assert St["var_dx"].max() * 10 < vd["var_dx"].min()   # 左半边 of the log axis
    said("其余 16 国散在左半边", len(St))
    # the countries named in the figure (figsrc/fig_ch48.py) are those the caption describes
    assert set(St.index[St["pi"] == St["pi"].min()]) == {"Sweden", "Honduras"} and St["var_dx"].idxmin() == "United Kingdom"
    fig_src = (ROOT / "figsrc" / "fig_ch48.py").read_text(encoding="utf-8")
    assert all(f'"{c_}": (' in fig_src for c_ in ("United States", "Sweden", "Honduras", "United Kingdom", *VOLATILE))
    say("标出名字的，是 $\\psi$ 估计值最高的美国、最低的瑞典与洪都拉斯、需求方差最小的英国，以及两个物价波动大的国家")
    r = np.corrcoef(St["var_dx"], St["pi"])[0, 1]
    said("这 16 国之间，需求方差与 $\\psi$ 的估计值的相关系数只有 $-0.20$", len(St), r)
    assert -0.3 < r < 0
    # ex:ratex-psi
    g, t2 = PSI["gamma"], PSI["tau2"]
    said("设 $\\gamma=5$，$\\tau^{2}=0.0001$（教学用的假设）", g, t2)
    said("（2）按卢卡斯表 1 的方差，美国 $\\sigma^{2}_{x}=0.00064$，阿根廷是 0.01555", 1, us, D.loc["Argentina", "var_dx"])
    said("（1）$\\sigma^{2}_{x}=0$ 时 $\\sigma^{2}=0$，$\\theta=1$，$\\psi=\\gamma/(1+\\gamma)=5/6\\approx0.83$", 0, 0, 1, 1, g,
         g + 1, psi(0.0))
    pu, pa = psi(us), psi(D.loc["Argentina", "var_dx"])
    said("美国 $\\psi\\approx0.799$，验算：$0.0005/(0.201^{2}\\times0.00064+0.0006)\\approx0.799$", pu, g * t2, 1 - pu, us,
         (1 + g) * t2, pu)
    said("阿根廷 $\\psi\\approx0.033$", pa)
    said("卢卡斯的估计是 0.910 与 0.011", D.loc["United States", "pi"], D.loc["Argentina", "pi"])
    assert pu < D.loc["United States", "pi"] and pa > D.loc["Argentina", "pi"]       # 低估美国，高估阿根廷
    assert unique_psi(us) and unique_psi(D.loc["Argentina", "var_dx"])


def sw(F, Y, Q):
    has("sw_cover", "April 1974", "Working Paper #25", "Thomas J. Sargent and Neil Wallace")
    said("他们 1974 年 4 月的工作论文", F["sw_cover"][0], month("sw_cover", "April"))
    has("ls_ref30", "Journal of Political Economy")
    said("1975 年刊于《政治经济学杂志》第 83 卷", F["ls_ref30"][1], F["ls_ref30"][0])
    has("sw_versions", "fixed autoregressive schemes", "objective (mathematical) expectations",
        "rules governing monetary and fiscal policy")
    has("sw_independent", "independent of the deterministic money supply rule")
    has("sw_noneof", "None of these results emerges from the autoregressive version", "exploitable tradeoffs")
    has("sw_precisely", "rational expectations in conjunction with Lucas's aggregate supply hypothesis",
        "most of our results")
    has("sw_seriously", "must be taken seriously", "so many objections")
    said("$\\kappa<0$ 是逆周期的规则", 0)
    said("卢卡斯与萨金特 1978 年概括说", Y["ls_activist"])
    has("ls_activist", "systematic activist policy")
    has("ls_xpercent", "X-percent rule")
    has("ls_caricature", "caricatured", '"economic policy does not matter"')
    has("ls_fn13a", "A main source of this belief is probably Sargent and Wallace")
    has("ls_fn13b", "of no value")
    has("ls_fn13c", "all policy is ineffective in all contexts")
    has("fi_two", "two periods")
    said("Fischer 1977 年设每份劳动合同签两期", F["fi_journal"][0])
    has("fi_activist", "rational expectations notwithstanding")
    has("fi_longrun", "no effects on long-run output")
    said("卢卡斯与萨金特 1978 年也说，Fischer 等人表明", Y["ls_contracts"])
    has("ls_contracts", "Stanley Fischer", "period-by-period market clearing", "long-term contracts",
        "exogenously imposed", "independent of monetary and fiscal regimes")
    has("ls_infoset", "not immutable", "costs and benefits to collecting")
    has("ls_unlikely", "seems to us unlikely that major modifications")
    say("他们认为，沿这个方向扩展均衡模型，似乎不大会大改它对货币与财政政策的含义")


def critique(F, Y, Q):
    has("l76_title", "ECONOMETRIC POLICY EVALUATION: A CRITIQUE")
    has("ls_ref17", "Carnegie-Rochester Conference Series on Public Policy, 1:19-46")
    said("1976 年，卢卡斯发表《计量经济学的政策评价：一个批判》，收在卡内基—罗切斯特公共政策会议丛书第 1 卷", F["ls_ref17"][3],
         F["ls_ref17"][0])
    has("l76_mysterious", "obvious fallacy to cornerstone")
    has("l76_noinfo", "no useful information")
    has("l76_syllogism", "a single syllogism", "optimal decision rules",
        "any change in policy will systematically alter the structure")
    say("他在结语里说，全文阐述的是一个三段论")
    has("l76_invariant", "invariant under changes in the true behavior of these shocks")
    has("l76_meaningless", "meaningless")
    has("l76_uniform", "A third example")
    has("l76_features", "rational agents, cleared markets, incomplete information")
    has("l76_stable", "stable trade-off between inflation and real output")
    has("l76_sustained", "a sustained increase in the inflation rate", "will not affect real output")
    has("l76_initial", "initial phase of the current inflation")
    S, sim = SIM, simulation()
    said("蓝点是前 30 年，平均通胀 2\\%；琥珀色方块是后 30 年，平均通胀 8\\%。黑色实线是用前 30 年回归的直线", S["n"],
         S["pibar"][0], S["n"], S["pibar"][1], S["n"])
    said("$\\theta\\gamma=0.5$，通胀与产出的随机扰动都是教学用的假设", S["tg"])
    said("设 $\\theta\\gamma=0.5$，前 30 年平均通胀为 2\\%（教学用的假设）", S["tg"], S["n"], S["pibar"][0])
    said("后 30 年政策把平均通胀改为 8\\%", S["n"], S["pibar"][1])
    said("用前 30 年的数据回归，斜率约为 0.5，截距约为 $-1$", S["n"], sim["b"], sim["a"])
    said("按这条线，通胀 8\\% 时产出缺口应是 2.9\\%，实际的平均缺口却只有 0.3\\%", S["pibar"][1], sim["predicted"],
         sim["actual"])
    # investment credit
    has("l76_hj", "permanent or once-and-for-all change")
    has("l76_1962", "Hall and Jorgenson")
    said("霍尔与乔根森研究过 1962 年的投资抵免", F["l76_1962"][0])
    R7, r45, rates = F["l76_ratio7"], F["l76_ratio45"], F["l76_rates"]
    has("l76_ratio7", "(2 + r - δ)/(r + δ)")
    assert R7[1:3] == rates == r45[:2] and round(ratio_transitory(*rates)) == R7[3]
    said("$(2+r-d)/(r+d)$，按 $r=0.14$、$d=0.15$ 约为 7", R7[0], rates[0], rates[1], R7[3])   # his δ is d here
    has("l76_rates", "cost of capital", "depreciation rate", "(for manufacturing equipment)", "annual rates")
    said("$r$ 是资本成本，$d$ 是制造业设备的折旧率，都是年率")
    said("$(2+0.14-0.15)/(0.14+0.15)=1.99/0.29\\approx6.9$", 2, rates[0], rates[1], rates[0], rates[1],
         2 + rates[0] - rates[1], sum(rates), ratio_transitory(*rates))
    O = F["l76_offon"]
    said("抵免平均停 5 年、开 1 年，这时比值约为 4.5", O[0], O[1], r45[2])
    q = O[1] / O[0]
    assert round(ratio_offon(*rates, q), 1) == r45[2]
    said("$(1+0.14+0.85/5)/0.29=1.31/0.29\\approx4.5$", 1, rates[0], 1 - rates[1], O[0], sum(rates),
         1 + rates[0] + q * (1 - rates[1]), sum(rates), ratio_offon(*rates, q))
    has("l76_minor", "quantitatively minor")
    has("l76_several", "somewhat smaller under a more satisfactory lag structure", "even taking this into account",
        "several times greater than the Hall-Jorgenson estimates")
    has("l76_scientific", "comparisons of the consequences of alternative policy rules")
    has("l76_noise", "no discussed or pre-announced pattern", "only gradually")
    has("ls_rules", "Should this intellectual arbitrage prove successful", "Most fundamentally",
        "well understood by economic agents")
    say("均衡方法若能成功用到经济周期上，最根本的一条")
    has("l76_confidence", "take the latter into their confidence", "democratic decision making")
    said("卢卡斯 1976 年的最后一段说", Y["l76_confidence"])
    said("卢卡斯与萨金特 1978 年也说，均衡方法若能成功用到经济周期上", Y["ls_rules"])


def case(F, Y, Q):
    said("阿根廷 · 1978—1981 · 预先公布的汇率表", Y["b78_reorder"], Y["b81_gdp"])
    has("loc_videla_note", "military junta leader", "political killings and forced disappearances",
        "against dissidents in the mid-1970s")
    said("在 1970 年代中期主持了针对异见者的所谓", decade("loc_videla_note"))
    has("loc_mdh", "economics minister during Argentina's dictatorship")
    P = F["b78_program"]
    said("经济计划始于 1976 年 4 月", P[1], month("b78_program", "abril"))
    has("b78_reorder", "servicios públicos", "política arancelaria", "política cambiaria", "política monetaria")
    said("1978 年 12 月，政府宣布调整经济计划", F["b78_reorder"][0], month("b78_reorder", "diciembre"))
    has("b78_fx", "cotizaciones diarias")
    said("把到 1979 年 8 月为止每一天的汇率事先定下并公布", F["b78_fx"][0], month("b78_fx", "agosto"))
    N = F["b78_fn"]
    # note 3 of the Memoria is the mark of the sentence on the prices of public services (PDF p. 9, read on the
    # image): the schedule of April 1979 extends the tariff table, not the exchange-rate table
    said("1979 年 4 月，公用事业的调价表又延到年底，9 月 4.3\\%，到 12 月降到 3.7\\%", N[0], month("b78_fn", "abril"),
         month("b78_fn", "setiembre"), N[2], month("b78_fn", "diciembre"), N[3])
    T_ = F["b78_tariffs"]
    has("b78_tariffs", "reajustes tarifarios")
    said("公用事业价格每月的调幅也事先定下，从 1 月的 5.9\\% 逐步降到 8 月的 4.5\\%",
         month("b78_tariffs", "enero"), T_[0], month("b78_tariffs", "agosto"), T_[1])
    said("同一时期，最低工资与协议基本工资每月调 4\\%", F["b78_wages"][0])
    assert not re.search(r"贬值 ?4\.3|4\.3\\%[^。]*贬值", tex_text())                 # not the exchange-rate path
    has("b78_wages", "salario mínimo vital", "salarios básicos de convenio")
    has("b78_aim", "sector privado", "precios claves", "incertidumbre")
    has("kl_tablita", "preannounced path of devaluations")
    has("kl_fn1", "announced and believed several periods ahead", "unlikely in a high inflation country")
    said("1980 年，当局再次预先公布了贬值率", F["b80_again"][0])
    # the World Development Indicators
    d79, d80 = deflator(1979), deflator(1980)
    f79, f80 = fx_rise(1979), fx_rise(1980)
    said("GDP 平减指数 1979 年上涨 147.4\\%，1980 年上涨 95.8\\%，每美元合多少比索（即阿根廷的货币）的官方汇率同期只上升 65.5\\% 与 39.5\\%",
         1979, d79, 1980, d80, f79, f80)
    P2, X2 = (1 + d79 / 100) * (1 + d80 / 100), (1 + f79 / 100) * (1 + f80 / 100)
    said("物价涨到 $2.474\\times1.958\\approx4.84$ 倍，汇率只升到 $1.655\\times1.395\\approx2.31$ 倍，以美元计的阿根廷物价涨到约 2.1 倍",
         1 + d79 / 100, 1 + d80 / 100, P2, 1 + f79 / 100, 1 + f80 / 100, X2, P2 / X2)
    # Ramos's table in WPS 1087: the columns 1950-70, 1978, 1979, 1980, 1981 (four values: no 1950-70)
    H = F["kl_t1head"]
    cols = [None, int(H[4]), int(H[5]), int(H[6]), int(H[7])]
    assert H[2:4] == [1950, 70] and cols[1:] == [1978, 1979, 1980, 1981]

    def ramos(rid: str, y: int) -> float:
        v = F[rid]
        return v[cols.index(y)] if len(v) == 5 else v[cols.index(y) - 1]
    said("按 Ramos 的数，实际有效汇率指数从 1978 年的 102.9 降到 1980 年的 69.2", 1978, ramos("kl_rer", 1978), 1980,
         ramos("kl_rer", 1980))
    # the fall of the index is the real appreciation the paper names for the pattern Argentina fits (kl_collapse), and
    # the index rises again in 1981, the year of the devaluations
    has("kl_collapse", "real exchange rate appreciation")
    assert ramos("kl_rer", 1980) < ramos("kl_rer", 1979) < ramos("kl_rer", 1978) and ramos("kl_rer", 1981) > ramos("kl_rer", 1980)
    say("降到 1980 年的 69.2，比索实际升值")
    said("经常账户赤字 1980 年达到出口的 48.3\\%", 1980, ramos("kl_ca", 1980))
    assert ramos("kl_ca", 1980) < 0
    has("kl_source", "Ramos (1986)")
    said("1979 年 GDP 增长 7.6\\%，私人消费增长 14.4\\%", 1979, ramos("kl_gdp", 1979), ramos("kl_cons", 1979))
    has("kl_absent", "speculative boom", "future reversals of policy")
    has("kl_temporary", "only temporary", "future consumption and investment")
    has("kl_collapse", "real exchange rate appreciation", "collapse of the plan")
    has("b80_control", "no controla la totalidad de los recursos monetarios")
    has("b80_reserves", "expansión crediticia interna", "nivel de reservas")
    said("中央银行在 1980 年的年报里从货币一侧解释", Y["b80_control"])
    B = F["b80_deficit"]
    said("1980 年国库赤字占 GDP 的 3.0\\%，1979 年是 1.6\\%", *B)
    has("b80_crisis", "necesidad de financiamiento a la Tesorería", "crisis bancaria", "expectativas acerca de la política cambiaria")
    said("它说，1980 年国内信贷的扩张，与国库的融资需要、4 月到 7 月那场银行危机的货币后果以及对汇率政策的预期都有关",
         Y["b80_crisis"], month("b80_crisis", "abril"), month("b80_crisis", "julio"))
    has("b81_rates", "tasas de interés reales", "relativamente altas", "expectativas de devaluación")
    said("中央银行 1981 年说，从 1980 年 7 月起", Y["b81_rates"], F["b81_rates"][0], month("b81_rates", "julio"))
    has("b81_expect", "demanda de dinero fue reducida", "por serlo también la de los precios", "abandono de la pauta cambiaria")
    has("b81_credit", "crédito interno compensara el efecto monetario contractivo del balance de pagos")
    R = F["b81_reserves"]
    has("b81_reserves", "millones", "fines de diciembre", "fines de marzo")
    # p. 3 (PDF p. 6, on the image): the growth of money demand was reduced because that of prices was too, and by the
    # expected abandonment of the schedule (b81_expect); domestic credit offset the external contraction (b81_credit)
    # and the reserves fell. The text gives both reasons.
    said("国际储备从 1980 年底的约 73 亿美元降到 1981 年 3 月底的约 43 亿美元", R[1], R[0] * 1e6, R[3],
         month("b81_reserves", "marzo"), R[2] * 1e6)
    say("物价涨得慢了，人们又预期汇率表会被放弃，货币需求的增长因此放慢")
    say("国内信贷却抵消了国际收支带来的货币收缩")
    E = F["b81_29"]
    said("1981 年 3 月底上任的经济当局，从 4 月 2 日起把美元的汇率提高 29\\%", E[0], month("b81_29", "marzo"),
         month("b81_29", "abril"), E[2], E[1])
    has("b81_method", "varió totalmente el método", "subsistió el sistema de tipo de cambio fijo")
    has("kl_finance", "inability to finance the growing current account deficits")
    G = F["b81_gdp"]
    said("代价落在谁身上？1981 年，国内生产总值下降 6.1\\%，制造业下降 16.0\\%", Y["b81_gdp"], *G)
    has("b81_internal", "países industrializados", "factores internos")
    said("实际工资 1980 年是 92.8，1981 年降到 83.0", 1980, ramos("kl_wage", 1980), 1981, ramos("kl_wage", 1981))
    said("外债从 1978 年的 135.1 亿美元增加到 1981 年的 358.1 亿美元", 1978, wdi(DEBT, 1978), 1981, wdi(DEBT, 1981))


def debate(F, Y, Q):
    has("bmr_both", "Keynesian and new classical theories explain Lucas's results")
    has("bmr_irrelevant", "average inflationis irrelevantto the output-inflationtrade-off")
    has("bmr_frequent", "adjustprices more frequentlyto keep up")
    said("Ball、Mankiw 与 Romer 1988 年认为", Y["bmr_both"])
    has("bmr_43", "industrializedcountries")
    has("bmr_corr", "mean inflationand the standarddeviationof nominalGNP growth")
    said("他们用 43 个工业化国家的数据算出，平均通胀与名义 GNP 增长的标准差的相关系数是 0.92", F["bmr_43"][0],
         F["bmr_092"][0])
    has("bmr_signif", "statistically significantdeterminant", "demand variabilityis not")
    has("bmr_022", "reduce the trade-off by 0.22", "UnitedStates")
    has("bmr_004", "increases the trade-off by 0.04")
    said("平均通胀从 5\\% 升到 10\\%，交替的系数会降低 0.22", *F["bmr_022"])
    said("需求增长的标准差从 5\\% 升到 10\\%，系数反倒升高 0.04", *F["bmr_004"])
    has("bmr_consistent", "consistent with the Keynesian explanation", "inconsistentwith the classical explanation")
    has("bf_barro", "only with the unanticipated component of money growth")
    has("bf_lag", "two-period lag", "Federal expenditures and the unemployment rate")
    has("bf_small", "David Small", "especially during wars", "the covariance with unemployment")
    has("lr_after", "after the conclusion of the Conference")
    has("lr_caution", "technical considerations raised in Sargent")
    has("so_postulates", "optimizing behavior and perpetual market clearing")
    has("so_meaningless", "self-evident", "I regard as false")
    has("ls_principle", "not verifiable by direct observation")
    has("bf_cobbler", "cobbler", "price of leather")
    has("bf_decrease", "decrease production")
    has("bf_iff", "if, and only if")
    has("so_credit", "reacting to its own past")
    said("1960 年代到 1970 年代之间发生的", decade("so_virginity", 0), decade("so_virginity", 1))
    has("so_grades", "a B minus")
    has("nb_notall", "not all attempts have been successful")
    has("nb_program", "avoid the mistakes forewarned by the Lucas critique", "new research program")
    has("nb_equilibrium", "equilibrium models\" with rational expectations")
    said("按 1995 年诺贝尔奖新闻稿的说法，为避开卢卡斯批判所警告的错误，卢卡斯提出了一个研究纲领，即建立带理性预期的均衡模型", F["nb_prize"][1])


def deeper(F, Y, Q):
    src = meta()["sources"]
    assert "scan with a text layer" in src["conf19_48"]["version"]
    has("c19_toc", "7")
    assert "used to check the quotations only" in src["muth1961_48"]["version"] and \
        "used to check the quotations only" in src["fischer1977_48"]["version"]
    said("卢卡斯 1976 年的论文、萨金特与华莱士的工作论文", Y["l76_title"])
    said("卢卡斯 1972 年的论文本书没有读，正文只按诺贝尔奖新闻稿与卢卡斯 1973 年的说法介绍它", F["nb_1972"][0], Y["l73_1972"])
    assert "Lucas 1972 not read" in meta()["notes"] or "1972" in meta()["notes"]
    said("萨金特与华莱士 1975 年在《政治经济学杂志》上的版本本书没有取得，读的是 1974 年 4 月的工作论文，刊物的卷期据卢卡斯与萨金特 1978 年的参考文献",
         F["ls_ref30"][1], F["sw_cover"][0], month("sw_cover", "April"), Y["ls_ref30"] + 3)
    said("卢卡斯 1973 年把式~\\eqref{eq:ratex-output}里的 $\\psi$ 记作 $\\pi$", Y["l73_range"])
    said("他 1976 年把供给的斜率记作 $\\beta$", Y["l76_title"])
    assert "θγ for his θβ" in meta()["notes"] and "π_t - π̄ for his p_t - p_{t-1} - π" in meta()["notes"]
    has("loc_muth", "1930-")                                                       # an open date: no death year
    M = F["loc_morris"]
    has("loc_morris", "president Reserve Bank of Boston")
    said("规范记录只说他 1968—1988 年任波士顿联邦储备银行行长", *M)
    assert "no dates for Frank E. Morris" in meta()["notes"]
    I = F["kl_infl"]
    said("阿根廷 1979 年的通胀，Ramos 的数是 159.5\\%，世界发展指标的 GDP 平减指数是 147.4\\%", 1979, I[2], deflator(1979))
    said("世界发展指标 1979 年是 10.2\\%、1981 年是 $-5.2\\%$，与正文所引 Ramos 的 7.6\\% 和中央银行的 $-6.1\\%$ 不同",
         1979, wdi(GDP, 1979), 1981, wdi(GDP, 1981), F["kl_gdp"][2], F["b81_gdp"][0])
    assert wdi(GDP, 1981) < 0
    said("1979 年每美元只合亿分之 1.3 比索", 1979, wdi(FX, 1979) * 1e8)
    assert "pesos of 1992 and later" in data_meta("ratex_wdi")["notes"]


def legacy(F, Y, Q):
    N = F["nb_prize"]
    has("nb_prize", "10 October 1995", "Robert E. Lucas, Jr.")
    said("1995 年 10 月 10 日，瑞典皇家科学院把当年的经济学奖授予卢卡斯", N[1], month("nb_prize", "October"), N[0])
    has("nb_for", "developed and applied the hypothesis of rational expectations")
    has("l76_delegate", "delegating economic decision-making authority to some individual or group")
    has("l76_cannot", "cannot in principle be substantiated empirically")
    said("卢卡斯 1976 年说，似乎没有理论上的论据能排除这种可能", Y["l76_delegate"])
    has("l76_delegate", "There seems to be", "(by some criterion)")


def takeaways(F, Y, Q):
    D = lucas73()
    said("穆思 1961 年把理性预期定义为", F["mu_journal"][2])
    said("美国的估计是 0.910，阿根廷是 0.011", D.loc["United States", "pi"], D.loc["Argentina", "pi"])
    said("阿根廷 1978—1981 年预先公布汇率", Y["b78_reorder"], Y["b81_gdp"])
    said("1981 年 4 月起汇率大幅调整，当年产出下降 6.1\\%", F["b81_29"][0], month("b81_29", "abril"), F["b81_gdp"][0])


def selfcheck(F, Y, Q):
    said("若 $c=0.5$，按上一期的价格预期，前 3 期的价格各是多少", 0.5, 3)
    said("若 $\\gamma=4$，需求完全稳定时", 4)
    said("设 $\\psi=0.5$，$\\lambda=0.5$，$y_0=0$，第 1 期 $\\varepsilon_1=2$，以后为 0。第 1、2 期的产出缺口是多少？"
         "把规则里的 $\\kappa$ 从 0 改成 $-0.5$", 0.5, 0.5, 0, 1, 2, 0, 1, 2, 0, 0.5)
    said("$\\theta\\gamma=0.5$，计量经济学家在 $\\bar\\pi=2$ 时估出 $y=-1+0.5\\,\\pi$。政策把平均通胀提到 8\\%", 0.5, 2, 1,
         0.5, 8)
    said("若 $r=0.1$，$d=0.1$，卢卡斯的比值 $(2+r-d)/(r+d)$ 是多少", 0.1, 0.1, 2)
    said("阿根廷 1979 年的 GDP 平减指数上涨 147.4\\%，每美元合多少比索的官方汇率上升 65.5\\%", 1979, deflator(1979),
         fx_rise(1979))
    P = cobweb(3, c=0.5)
    said("\\item $p_1=1$，$p_2=-0.5$，$p_3=0.25$。", P[1], P[2], P[3])
    said("\\item $4/5=0.8$。", 4, 5, 4 / 5)
    y1 = 0.5 * 2
    y2 = 0.5 * y1
    said("\\item $y_1=0.5\\times2=1$，$y_2=0.5\\times1=0.5$。", 0.5, 2, y1, 0.5, y1, y2)
    # the answer in the model: the rational solution does not depend on kappa (models() checks it on random draws)
    said("\\item 预测 $-1+0.5\\times8=3$，实际是 0。", 1, 0.5, 8, -1 + 0.5 * 8, 0)
    said("\\item $(2+0.1-0.1)/(0.1+0.1)=10$。", 2, 0.1, 0.1, 0.1, 0.1, ratio_transitory(0.1, 0.1))
    r = (1 + deflator(1979) / 100) / (1 + fx_rise(1979) / 100)
    said("\\item $2.474/1.655\\approx1.495$，涨了约 49.5\\%。", 1 + deflator(1979) / 100, 1 + fx_rise(1979) / 100, r,
         100 * (r - 1))


def ending(F, Y, Q):
    said("回到 1978 年 6 月的埃德加敦", F["c19_title"][0], month("c19_title", "June"))
    assert tex_text().rstrip().endswith("（本书的解读）。" + NEXT)
    assert f"\\guidequestion{{{NEXT}}}" in chapter("ch49_credibility")


def figures_data() -> None:
    """What the figures and their captions assert of their data."""
    D = lucas73()
    assert (D["var_dx"] > 0).all() and (D["pi_se"] > 0).all()                    # a log axis; the error bars
    xs = np.geomspace(D["var_dx"].min() / 2, D["var_dx"].max() * 2, 60)
    curve = np.array([psi(x) for x in xs])
    assert all(unique_psi(x) for x in xs[::6])                                    # one root: a smooth curve
    assert np.all(np.diff(curve) < 0) and 0 < curve.min() < curve.max() < 1
    P, R = cobweb(8), cobweb(8, rational=True)
    assert len(P) == len(R) == 9
    sim = simulation()
    assert len(sim["pi"]) == 2 * SIM["n"]
    print(f"ok the data of the figures: {len(D)} countries; 9 periods of the cobweb; {len(sim['pi'])} simulated years")


# ---------------------------------------------------------------------------------------------------
# 5. The book
# the life dates: words -> (row of the birth year, index), (row of the death year, index) or None, row of the name,
# the name as that row prints it, the heading of the record (in the bibliography item loc48)
LIVES = {"Robert E. Lucas Jr.，1937—2023": (("loc_lucas_b", 1), ("loc_lucas_d", 2), "loc_lucas_b", "Robert E. Lucas, Jr.",
                                          "Lucas, Robert E., Jr."),
         "Thomas J. Sargent，1943 年生": (("loc_sargent", 0), None, "loc_sargent_name", "Thomas J. Sargent",
                                       "Sargent, Thomas J."),
         "Neil Wallace，1939 年生": (("loc_wallace", 0), None, "loc_wallace", "Wallace, Neil", "Wallace, Neil"),
         "John F. Muth，1930 年生，卒年未详": (("loc_muth", 0), None, "loc_muth", "Muth, John F.", "Muth, John F."),
         "Robert M. Solow，1924—2023": (("loc_solow_b", 1), ("loc_solow_d", 0), "loc_solow_b", "Robert M. Solow",
                                       "Solow, Robert M."),
         "Jorge Rafael Videla，1925—2013": (("loc_videla", 0), ("loc_videla", 1), "loc_videla", "Videla, Jorge Rafael",
                                           "Videla, Jorge Rafael"),
         "José Alfredo Martínez de Hoz，1925—2013": (("loc_mdh", 1), ("loc_mdh", 3), "loc_mdh",
                                                    "José Alfredo Martínez de Hoz", "Martínez de Hoz, José Alfredo"),
         "Frank E. Morris，生卒年未详": (None, None, "loc_morris", "Frank E. Morris", "Morris, Frank E.")}
# what other chapters tell: (words of this chapter, chapter where it is told, words there)
EVENTS = [("\\chref{ch:phillips}讲过，克莱因的路后来通向布鲁金斯与沃顿的大模型", "ch38_phillips",
           "克莱因的路后来通向布鲁金斯—社会科学研究会的大模型、沃顿的预测模型"),
          ("用历史数据估计的方程在政策规则改变以后还靠不靠得住，是\\chref{ch:phillips}留下的问题", "ch38_phillips",
           "用历史数据估计的方程在政策规则改变以后还靠不靠得住，是卢卡斯批判的题目（\\chref{ch:ratex}）"),
          ("\\chref{ch:naturalrate}按去年的通胀预期今年，$\\pi^{e}_t=\\pi_{t-1}$，就是最简单的一种", "ch44_naturalrate",
           "最简单的假设是\\textbf{适应性预期}（adaptive expectations），即按去年的通胀预期今年，$\\pi^{e}_t=\\pi_{t-1}$"),
          ("石油冲击怎样同时推高通胀与失业，在\\chref{ch:oil}", "ch47_oil", "油价冲击为什么同时推高通胀和失业？"),
          ("\\chref{ch:monetarism}的古德哈特定律说，观察到的统计规律一旦被用来控制，就会趋于瓦解", "ch45_monetarism",
           "任何观察到的统计规律，一旦为了控制而对它施加压力，就会趋于瓦解"),
          ("\\chref{ch:monetarism}的古德哈特定律说", "ch45_monetarism", "这条法则有一个近亲，就是\\chref{ch:ratex}的卢卡斯批判"),
          ("\\chref{ch:consumption}说过，暂时的抵免会让企业把投资提前", "ch39_consumption",
           "照这个结论，暂时的抵免会让企业把投资提前（本书的解读）"),
          ("\\chref{ch:consumption}说过，霍尔的消费欧拉方程是理性预期的一种用法", "ch39_consumption",
           "这是\\textbf{理性预期}的一种用法，它的理论在\\chref{ch:ratex}"),
          ("霍尔的消费欧拉方程", "ch39_consumption", "霍尔的式~\\eqref{eq:consumption-euler}"),
          ("\\chref{ch:floating}里多恩布什说，完全预见的路径是理性预期在确定情形下的对应物", "ch46_floating",
           "多恩布什说，完全预见的路径是理性预期在确定情形下的对应物"),
          ("\\chref{ch:islm}里 Eggertsson 与 Pugsley 用一个带黏性价格与理性预期的模型解释罗斯福任内的一次衰退", "ch33_islm",
           "他们用的是一个带黏性价格与理性预期的模型"),
          ("解释罗斯福任内的一次衰退", "ch33_islm", "罗斯福、联邦储备体系与几位官员在价格目标上的“混乱的沟通”，是这次衰退的原因"),
          ("把衰退看作对技术冲击的最优反应，是\\chref{ch:rbc}的实际经济周期理论", "ch53_rbc",
           "衰退会不会只是经济对技术冲击的最优反应？"),
          ("是\\chref{ch:newkeynesian}的新凯恩斯主义", "ch54_newkeynesian", "\\chapter{新凯恩斯：名义刚性}"),
          ("萨金特后来研究恶性通胀怎样结束，在\\chref{ch:hyperinflation}", "ch52_hyperinflation",
           "用萨金特（1982）的“四次大通胀的终结”说明财政体制转变的作用"),
          ("利率规则怎样同时稳住通胀与产出，在\\chref{ch:consensus}", "ch55_consensus", "一条利率规则怎样同时稳住通胀与产出？"),
          ("债务后来怎样，在\\chref{ch:latamdebt}", "ch51_latamdebt", "美国加息怎样把拉美拖进十年停滞？"),
          (NEXT, "ch49_credibility", f"\\guidequestion{{{NEXT}}}")]
# the chapters this one names, and where their labels are
LATER = {"ch:naturalrate": "ch44_naturalrate", "ch:phillips": "ch38_phillips", "ch:oil": "ch47_oil",
         "ch:monetarism": "ch45_monetarism", "ch:consumption": "ch39_consumption", "ch:floating": "ch46_floating",
         "ch:islm": "ch33_islm", "ch:rbc": "ch53_rbc", "ch:newkeynesian": "ch54_newkeynesian",
         "ch:hyperinflation": "ch52_hyperinflation", "ch:consensus": "ch55_consensus", "ch:latamdebt": "ch51_latamdebt"}
# the chapters that point here
POINTERS = ("ch01_intro", "ch33_islm", "ch38_phillips", "ch39_consumption", "ch44_naturalrate", "ch45_monetarism",
            "ch46_floating", "ch49_credibility", "ch52_hyperinflation", "ch53_rbc", "ch80_evidence")


def book(F, Q):
    """Life dates and what other chapters tell."""
    t = tex_text()
    for words, (born, died, name_row, name, heading) in LIVES.items():
        assert words in t, words
        assert name in Q[name_row], (name_row, Q[name_row])                     # the person of the record
        rows = [r for r in (born and born[0], died and died[0], name_row) if r]
        assert len({column("file")[r] for r in rows}) == 1 and column("file")[name_row].startswith("loc_"), words
        if born and died:
            assert f"{F[born[0]][born[1]]:.0f}—{F[died[0]][died[1]]:.0f}" in words, words
        elif born:
            assert words.endswith(f"{F[born[0]][born[1]]:.0f} 年生") or f"{F[born[0]][born[1]]:.0f} 年生，卒年未详" in words
        else:
            assert words.endswith("生卒年未详"), words
        COVERED.append(words)
    has("loc_lucas_d", "died May 15, 2023")
    has("loc_sargent_name", "(b. 7-19-43)")
    assert F["loc_sargent"][0] == 1900 + F["loc_sargent_name"][2] and F["loc_sargent"][1:] == F["loc_sargent_name"][:2]
    has("loc_solow_b", "b. Aug. 23, 1924")
    M = F["loc_mdh"]
    assert M[4] == M[3] - M[1] - 1                                                # aged 87: born in August, died in March
    for here, ch, there_ in EVENTS:
        assert here in t, here
        assert there_ in chapter(ch), (ch, there_)
    named = set(re.findall(r"\\chref\{(ch:[^}]+)\}", t)) | set(re.findall(r"\\nameref\{(ch:[^}]+)\}", t))
    assert named == set(LATER), sorted(named ^ set(LATER))
    for label, ch in LATER.items():
        assert f"\\label{{{label}}}" in (ROOT / "zh" / f"{ch}.tex").read_text(encoding="utf-8"), (label, ch)
    for ch in POINTERS:
        assert re.search(r"\\(?:chref|ref|nameref)\{ch:ratex\}", chapter(ch)), ch
    print(f"ok {len(LIVES)} life dates, {len(EVENTS)} statements of other chapters, {len(LATER)} other chapters named")


# the bibliography item of each document of the three snapshots (the authority records: loc48)
ITEM_OF = {"conf19_48": "boston1978", "muth1961_48": "muth1961", "lucas1973_48": "lucas1973",
           "lucas1976img_48": "lucas1976", "sw1974img_48": "sargentwallace1974", "fischer1977_48": "fischer1977",
           "bmr1988_48": "bmr1988", "wps1087_48": "wps1087", "bcra1978img_48": "bcra1978",
           "bcra1980img_48": "bcra1980", "bcra1981img_48": "bcra1981", "nobel1995_48": "nobel1995",
           "nobelcopy_48": "nobel1995", "wdimeta_48": "wdi48", "wdidefl_48": "wdi48", "wdifx_48": "wdi48",
           "wdigdp_48": "wdi48", "wdidebt_48": "wdi48"}
# the sources of each item whose pages it names (printed pages and PDF pages)
PAGES = {"boston1978": "conf19_48", "muth1961": "muth1961_48", "lucas1973": "lucas1973_48",
         "lucas1976": "lucas1976img_48", "sargentwallace1974": "sw1974img_48", "fischer1977": "fischer1977_48",
         "bmr1988": "bmr1988_48", "bcra1978": "bcra1978img_48", "bcra1980": "bcra1980img_48",
         "bcra1981": "bcra1981img_48"}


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


def printed(src: str) -> str:
    """The printed pages of the rows of a source (their juan columns begin 'p. N' or 'pp. N-M')."""
    ps = []
    for r in _rows().itertuples():
        if r.file == src:
            m_ = re.match(r"pp?\. (\d+)(?:-(\d+))?\b", r.juan)
            if m_:
                ps += range(int(m_.group(1)), int(m_.group(2) or m_.group(1)) + 1)
    return runs(ps)


def pdf(src: str) -> str:
    """The PDF pages of the rows of a source."""
    ps = []
    for r in _rows().itertuples():
        if r.file == src:
            for a, b in re.findall(r"PDF pp?\. (\d+)(?:-(\d+))?", r.juan):
                ps += range(int(a), int(b or a) + 1)
    return runs(ps)


def pages_words(src: str) -> str:
    return f"第 {printed(src)} 页（PDF 第 {pdf(src)} 页）"


def block() -> tuple[str, dict[str, str], dict[str, str]]:
    """The bibliography block of Chapter 48, its items and all items of the bibliography."""
    bib = (ROOT / "references_zh.tex").read_text(encoding="utf-8")
    start = bib.index("% ---- 第 48 章")
    following = re.search(r"^% ---- 第 \d+ 章", bib[start + 1:], re.MULTILINE)
    end = start + 1 + following.start() if following else bib.index("\\end{thebibliography}")
    text = bib[start:end]
    assert bib.index("% ---- 第 47 章") < start
    items = {m_.group(1): m_.group(2) for m_ in re.finditer(r"\\bibitem\{([^}]+)\}(.*)", text)}
    allitems = {m_.group(1): m_.group(2) for m_ in re.finditer(r"\\bibitem\{([^}]+)\}(.*)", bib)}
    return text, items, allitems


def documents() -> dict[str, dict]:
    """Every document of the three snapshots of data/fetch/ratex48.py."""
    out = dict(meta()["sources"])
    for name in ("ratex_lucas73", "ratex_wdi"):
        for key, src in data_meta(name)["documents"].items():
            assert key not in out or out[key]["sha256"] == src["sha256"], key
            out[key] = src
    return out


def witnesses(F, Q):
    """The licences and the bibliography block of the chapter."""
    lic = meta()["license"]
    for rid in ("nbc_quote", "wdi_license"):
        assert re.search(r"\(rows? [^)]*\b" + rid + r"\b", lic), rid
        assert Q[rid] in lic, rid
    for words in ("no photographs are used", "Copyright © Nobel Prize Outreach 2026", "JSTOR downloads"):
        assert words in lic, words
    assert Q["wdi_license"] in data_meta("ratex_wdi")["license"]
    text, items, allitems = block()
    assert FETCH.replace("_", "\\_") in text or FETCH in text
    assert all(n in text for n in ("ratex_facts", "ratex_lucas73", "ratex_wdi"))
    assert f"共 {len(items)} 条" in text
    unescape = lambda s: re.sub(r"\\([$%&_#~])", r"\1", re.sub(r"\\url\{([^}]*)\}", r"\1", s)).replace("--", "-")  # noqa: E731
    assert Q["wdi_license"] in unescape(items["wdi48"]) and "CC BY 4.0" in items["wdi48"]
    assert Q["nbc_quote"] in unescape(items["nobel1995"]) and "Copyright © Nobel Prize Outreach 2026" in items["nobel1995"]
    for key in ("muth1961", "fischer1977"):
        assert "JSTOR" in items[key] and "只用来核对引文" in items[key], key
    for key in ("lucas1976", "sargentwallace1974", "bcra1978", "bcra1980", "bcra1981"):
        assert "没有文字层" in items[key] and "pdftoppm" in items[key], key
    assert "公共数据" in items["loc48"]
    # every document is named by its URL and SHA-256 (the authority records by their URLs)
    for key, s in documents().items():
        auth = key.startswith("loc_")
        item = "loc48" if auth else ITEM_OF[key]
        assert unescape(s["url"]) in unescape(items[item]), key
        if not auth:
            assert s["sha256"] in items[item], key
    assert set(ITEM_OF) == {k for k in documents() if not k.startswith("loc_")}
    # the pages of each work, as the snapshot's rows have them
    for key, src in PAGES.items():
        assert pages_words(src) in items[key], (key, pages_words(src))
    assert set(PAGES.values()) == {k for k, s in meta()["sources"].items() if s["format"] in ("pdf", "image")}
    assert f"第 {printed('wps1087_48')} 页" in items["wps1087"]
    for words, (_, _, _, _, heading) in LIVES.items():
        assert heading in items["loc48"], heading
    # the titles of the works as the documents print them
    for rid, key, words in (("c19_title", "boston1978", "AFTER THE PHILLIPS CURVE"),
                            ("c19_series", "boston1978", "Conference Series No. 19"),
                            ("sw_cover", "sargentwallace1974", "Working Paper #25"),
                            ("kl_cover", "wps1087", "WPS 1087"),
                            ("mu_journal", "muth1961", "Econometrica"),
                            ("fi_journal", "fischer1977", "Journal of Political Economy"),
                            ("ls_ref30", "sargentwallace1974", "Journal of Political Economy 83 (1975)")):
        has(rid, words)
        assert words.lower().split(" (")[0] in unescape(items[key]).lower(), (rid, key)
    has("l73_title", "Some International Evidence on Output-InflationTradeofs")
    cited = {k.strip() for c in re.findall(r"\\cite\{([^}]+)\}", tex_text()) for k in c.split(",")}
    assert cited <= set(allitems), sorted(cited - set(allitems))
    assert set(items) == cited, sorted(set(items) ^ cited)
    print(f"ok {len(cited)} works cited, {len(items)} in the bibliography block of Chapter 48")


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
    for words in ("谁作的决定？阿根廷当时由军政府统治", "代价落在谁身上？1981 年，国内生产总值下降"):
        assert words in main_, words
    assert main_.count("代价落在谁身上？") == 1 and main_.count("谁作的决定？") == 1
    # documents are not the subjects of sentences: the author is named
    for bad in ("报告说", "演讲说", "演说说", "论文说", "书里说", "表说", "网页说", "年报说", "备忘录说", "电报说", "新闻稿说",
                "新闻稿也说", "文集说"):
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
    for words, k in (("本书的解读", 20), ("本书的计算", 10), ("本书的推导", 18), ("本书的核对", 1), ("本书的概括", 5),
                     ("教学用的假设", 6)):
        assert main_.count(words) >= k, (words, main_.count(words))
    # sentences: one semicolon at most
    for s in re.split(r"(?<=[。？！])|\n", re.sub(r"“[^”]*”", "“”", main_)):
        assert s.count("；") <= 1, s
    # the boxes the editor asks for
    assert t.count("\\begin{compare}") == 2 and t.count("\\begin{case}") == 1 and t.count("\\begin{pitfall}") == 1
    assert t.count("\\begin{deeper}[史料说明]") == 1 and t.count("\\begin{keyeq}") == 4
    assert t.count("\\begin{equation}") == 5 and t.count("\\begin{example}") == 2 and t.count("\\fig{") == 3
    assert t.count(GUIDE) == 2
    # the neighbours' topics: a clause or a sentence each
    for label in ("ch:credibility", "ch:latamdebt", "ch:rbc", "ch:newkeynesian", "ch:consensus", "ch:hyperinflation",
                  "ch:consumption", "ch:floating", "ch:oil", "ch:monetarism", "ch:islm"):
        assert t.count(f"\\chref{{{label}}}") <= 2, label
    # what other chapters own is not retold: the Volcker disinflation, time inconsistency, the debt crisis, Taylor
    for bad in ("牺牲率", "沃尔克", "时间不一致", "布雷迪", "泰勒规则", "卡甘"):
        assert bad not in t, bad


def main() -> None:
    df = _rows()
    F, Y, Q = facts(), years(), quotes()
    check_readings(df)
    check_text(df)
    for part in (guide, opening, world, muth, lucas, sw, critique, case, debate, deeper, legacy, takeaways, selfcheck,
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
