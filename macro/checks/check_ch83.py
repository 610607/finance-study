"""Chapter 83 (综合复盘：三条长弧): every number and every quotation in zh/ch83_longarcs.tex.

    python3 checks/check_ch83.py

Inputs:
  longarcs83_facts      quotations of the chapter's sources with their page: Taylor, 'The Argentina Paradox' (2018),
                        Campante and Glaeser, 'Yet another tale of two cities' (2018), and Glaeser, Di Tella and Llach,
                        'Introduction to Argentine exceptionalism' (2018), all in the Latin American Economic Review
                        27; the pages of Argentina's Ministry of Economy (17 January 2025) and Ministry of Deregulation
                        (14 April 2025); the Central Bank of Argentina's statistics page and five values of its
                        exchange-rate workbook com3500.xls; INDEC's dissemination policy.
                        data/fetch/longarcs83.py fetches the documents and checks each quotation (a PDF's on its page)
                        and the five exchange rates against the workbook
  longarcs83_cpi        INDEC's national consumer price index with its monthly and twelve-month changes, December 2016
                        to November 2026
  maddison2023_longarcs GDP per head of Japan, Argentina, China and the United States, 1870-2022 (Maddison Project
                        Database 2023)
  zh/...                the statements of other chapters that this chapter repeats (told(), EVENTS); the chapters that
                        point here (POINTERS)

This script

1. reads the numbers of every row of longarcs83_facts from its quotation by the rules of READINGS (or every figure;
   the Spanish pages write decimal commas) and compares them with the value column;
2. checks that the text quotes nothing word for word (no “…”);
3. checks each number of the text with said(): the phrase is in the text and each number is the value of a row, a
   number of a data snapshot, a number another chapter prints or a result of the book's arithmetic; every Arabic number
   of the text must lie in a phrase said() read (coverage()); every chain a = b of plain arithmetic in the text's math
   holds (arithmetic());
4. checks the ratios to the United States and the years in which Japan and China passed Argentina, the peaks and the
   troughs; Argentina's inflation, its exchange rate and the example; the data of the figures (figsrc/fig_ch83.py
   imports them from here), the life dates, what other chapters tell, the licences and the bibliography block;
5. lists the rows no "% 据:" anchor of the text names (common.anchors).

The chapter estimates nothing: the ratios, changes and differences are taken with pandas from the published series.

Set CH83_TEX to a scratch copy of the chapter to run the checks on it (mutation tests).
"""
from __future__ import annotations
import datetime as dt
import math
import os
import re
import unicodedata
from fractions import Fraction
from functools import lru_cache
from pathlib import Path

import pandas as pd

from common import ROOT, anchors, load_snapshot, quoted

TEX = Path(os.environ.get("CH83_TEX", ROOT / "zh" / "ch83_longarcs.tex"))   # a scratch copy for mutation tests
GUIDE = "日本、阿根廷和中国，分别给了宏观经济学怎样的教训？"                     # Chapter 82's last words
NEXT = "站在 2026 年，我们已经能看到哪些裂缝？什么样的证据会告诉我们哪条裂缝真的在扩大？"   # Chapter 84's guide question
FETCH = "data/fetch/longarcs83.py"
MADDISON_FETCH = "data/fetch/maddison2023_longarcs83.py"
SNAP = "longarcs83_facts"
RETRIEVED = "2026-12-18"
# the numbers some quotations write in words
WORDS = {"one": 1, "three": 3, "four": 4, "seven": 7, "nineteenth": 19}
COUNTRIES = ("JPN", "ARG", "CHN")


# ---------------------------------------------------------------------------------------------------
# Loaders
def num(s: str) -> float:
    """A number of the value column: '7', '-2.0', a fraction '1/3' or a number in words ('four')."""
    if s in WORDS:
        return float(WORDS[s])
    return float(Fraction(s)) if "/" in s else float(s)


@lru_cache(maxsize=None)
def _rows() -> pd.DataFrame:
    """The rows of longarcs83_facts."""
    df, m = load_snapshot(SNAP, dtype=str, keep_default_na=False)
    assert m["used_in"] == [83] and m["fetch"] == FETCH and m["retrieved"] == RETRIEVED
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
    return {r.id: [num(x) for x in r.value.split(";")] for r in _rows().itertuples() if r.value}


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


def word(rid: str, name: str) -> float:
    """The number the quotation of row rid writes in words."""
    has(rid, name)
    return float(WORDS[name])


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
# The data: Maddison's GDP per head, INDEC's prices, the Central Bank's exchange rate
@lru_cache(maxsize=None)
def mpd() -> pd.DataFrame:
    """GDP per head (2011 international dollars), one column per economy, one row per year 1870-2022."""
    df, m = load_snapshot("maddison2023_longarcs")
    assert m["used_in"] == [83] and m["fetch"] == MADDISON_FETCH and m["retrieved"] == RETRIEVED
    assert "mpd83src" in m["license"] and "CC BY 4.0" in m["license"] and "touches 1870-2022" in m["license"]
    assert "ecc5916ca12789b983fc4be437f8a354bbf4291323605324ac3e0aea4c57cbb6" in m["notes"]
    p = df.pivot(index="year", columns="country", values="gdppc_2011usd")
    assert set(p.columns) == {"JPN", "ARG", "CHN", "USA"} and (p.index.min(), p.index.max()) == (1870, 2022)
    assert p["USA"].notna().all() and len(df) == 531
    return p


@lru_cache(maxsize=None)
def rel() -> pd.DataFrame:
    """Each economy's GDP per head as a percentage of that of the United States in the same year."""
    p = mpd()
    return p[list(COUNTRIES)].div(p["USA"], axis=0) * 100


def gdp(c: str, y: int) -> float:
    return float(mpd().loc[y, c])


def r_(c: str, y: int) -> float:
    return float(rel().loc[y, c])


def passed(a: str, b: str) -> int:
    """The first year in which a's GDP per head exceeds b's; a stays ahead every year after."""
    p = mpd()[[a, b]].dropna()
    ahead = p[a] > p[b]
    first = int(ahead[ahead].index.min())
    assert ahead.loc[first:].all(), (a, b)
    return first


@lru_cache(maxsize=None)
def cpi() -> pd.DataFrame:
    """INDEC's national CPI, December 2016 = 100: index, mom and yoy (percent), by month 'YYYY-MM'."""
    df, m = load_snapshot("longarcs83_cpi", dtype={"month": str})
    assert m["used_in"] == [83] and m["fetch"] == FETCH and m["citation"] == "indec2026" and m["retrieved"] == RETRIEVED
    assert (df["month"].iloc[0], df["month"].iloc[-1]) == ("2016-12", "2026-11") and len(df) == 120
    d = df.set_index("month")
    assert abs(d.loc["2016-12", "index"] - 100) < 1e-9
    assert d["mom"].first_valid_index() == "2017-01" and d["yoy"].first_valid_index() == "2017-12"
    # the published changes agree with the index, to INDEC's rounding of the index
    ratio = (d["index"] / d["index"].shift(1) - 1) * 100
    assert ((ratio - d["mom"]).abs().dropna() < 0.1).all()
    return d


def fx(day: str) -> float:
    """The wholesale reference rate of Communication A 3500 on a day, from the row of the workbook."""
    rid = {"2023-12-12": "bc_1212", "2023-12-13": "bc_1213", "2025-04-11": "bc_0411", "2025-04-14": "bc_0414",
           "2026-12-17": "bc_1217"}[day]
    r = _rows().set_index("id").loc[rid]
    assert r.juan == f"sheet 'TCR diario y TCNPM', row of {day}" and r.quote == "", rid
    return facts()[rid][0]


def pct(a: float, b: float) -> float:
    """The change from a to b, percent."""
    return (b / a - 1) * 100


@lru_cache(maxsize=None)
def peso() -> dict:
    """The devaluation of 13 December 2023, the end of the controls of April 2025 and the three years after."""
    a, b = fx("2023-12-12"), fx("2023-12-13")
    c, d = fx("2025-04-11"), fx("2025-04-14")
    e = fx("2026-12-17")
    k = cpi()["index"]
    out = {"up": pct(a, b), "down": (1 - a / b) * 100, "apr": pct(c, d), "fx3": e / b,
           "cpi3": k["2026-11"] / k["2023-12"]}
    assert out["down"] > 50                                                      # 贬值过半
    assert dt.date(2025, 4, 11).weekday() == 4 and dt.date(2025, 4, 14).weekday() == 0   # Friday, Monday
    assert dt.date(2023, 12, 12).weekday() == 1 and dt.date(2023, 12, 13).weekday() == 2  # one business day apart
    assert out["cpi3"] > out["fx3"]                                              # the peso rose in real terms
    return out


# ---------------------------------------------------------------------------------------------------
# 1. Readings of the quotations
FIGURES = re.compile(r"((?<![\w)%.,])[-−])?(\d[\d,]*(?:\.\d+)?|\.\d+)")


def figure(s: str) -> float:
    """'7,170', '.27', '-0.4', '−0.75' and full-width digits."""
    return float(unicodedata.normalize("NFKC", s).replace(",", "").replace("−", "-"))


def spanish(s: str) -> float:
    """'25,5' and '1.764.786': a decimal comma and points between thousands."""
    return float(s.replace(".", "").replace(",", "."))


HOW = {"num": figure, "word": lambda s: float(WORDS[s]), "es": spanish}
# id -> [(phrase, how)], in order. A phrase 'context|word' is searched from the end of the previous match and read from
# `word`.
READINGS: dict[str, list[tuple[str, str]]] = {
    "ta_saying": [("only |four", "word")],
    "ta_onlyone": [("only |one", "word")],
    "gd_four": [("|four", "word")],
    "gd_three": [("other |three", "word")],
    "gd_seven": [("the |seven", "word")],
    "cg_19th": [("the |nineteenth", "word")],
    "hc_surplus": [("año |2024", "num"), ("(|0,3", "es")],
    "hc_primary": [("(|1,8", "es")],
    "cp_inflation": [("del |25,5", "es"), ("de |2023", "num"), ("al |2,2", "es"), ("de |2025", "num")],
}


@lru_cache(maxsize=None)
def ALL() -> tuple[str, ...]:
    """The rows that read every figure they print: the rows with values and quotations that READINGS does not name."""
    return tuple(r.id for r in _own().itertuples() if r.value and r.quote and r.id not in READINGS)


def read_rule(rid: str, text: str) -> list[float]:
    got, pos = [], 0
    for phrase, how in READINGS[rid]:
        context, _, word_ = phrase.rpartition("|")
        k = text.find(context + word_, pos)
        assert k >= 0, f"{rid}: {phrase!r} not found (in order)"
        pos = k + len(context + word_)
        got.append(HOW[how](word_))
    return got


def read_text(rid: str, text: str) -> list[float]:
    """The numbers of a quotation, by READINGS or ALL, or none."""
    if rid in READINGS:
        return read_rule(rid, text)
    return [(-1 if sign else 1) * figure(n.rstrip(",")) for sign, n in
            FIGURES.findall(unicodedata.normalize("NFKC", text))]


N_QUOTED = 75
# printed page = PDF page + offset
OFFSETS = {"taylor18_83": 0, "cg18_83": 0, "gdl18_83": 0, "indecpol_83": 0}
WEB = ("hac2024_83", "cepo25_83", "bcrapage_83")
XLS = "bcra3500_83"                       # the workbook: five values, no quotation
# the legal page of INDEC's policy
UNNUMBERED = {("indecpol_83", 2)}


def check_readings(df: pd.DataFrame) -> None:
    src = meta()["sources"]
    n = 0
    bad_rows = []
    for r in df.itertuples():
        assert "@" not in r.quote + r.note, f"{r.id}: an e-mail address"
        if r.file == XLS:                                                # a value of the workbook, no quotation
            assert r.quote == "" and r.value and ";" not in r.value, r.id
            assert re.fullmatch(r"sheet 'TCR diario y TCNPM', row of \d{4}-\d{2}-\d{2}", r.juan), r.id
            assert r.juan[-10:-6] == r.year, r.id
            continue
        assert r.quote, f"{r.id}: no quotation"
        for bad in ("We thank", "wish to thank", "would like to thank", "thank the", "grateful", "Tel.", "Fax", "Phone",
                    "Acknowledg", "ACKNOWLEDG", "Contact", "CONTACT", "email", "e-mail", "Email", "Department of Econ",
                    "Correspondence", "Reprint", "reprint", "Corresponding", "Twitter", "dedicated to the memory", "Dedicat",
                    "Avenue", "Boulevard", "Street", "born in", "Born in", "married", "wife", "husband", "homepage",
                    "University", "Universidad", "NBER", "Reconquista", "4348", "Teléfono", "Prepared for",
                    "Received:", "Accepted:"):
            assert bad not in r.quote, (r.id, bad)                       # no contact, affiliation or thanks line
        vals = [num(x) for x in r.value.split(";")] if r.value else []
        got = read_text(r.id, " ".join(r.quote.split())) if (r.id in READINGS or r.id in ALL()) else []
        n += bool(vals)
        if [round(g, 6) for g in got] != [round(v, 6) for v in vals]:
            bad_rows.append(f"{r.id}: read {got}, value column {vals}")
        if not vals:                                                    # a row without values prints no figure
            if FIGURES.findall(unicodedata.normalize("NFKC", " ".join(r.quote.split()))) and r.id not in NO_VALUES:
                bad_rows.append(f"{r.id}: prints {FIGURES.findall(r.quote)} but has no values")
    for b in bad_rows:
        print("   ", b)
    assert not bad_rows, f"{len(bad_rows)} rows read otherwise"
    quoted("rows with values, each read from its quotation", n, N_QUOTED)
    assert set(READINGS) <= set(df["id"]) and set(NO_VALUES) <= set(df["id"])
    assert set(src) == set(df["file"]), sorted(set(src) ^ set(df["file"]))
    assert set(OFFSETS) | set(WEB) | {XLS} == set(src)
    assert all(s.get("user_agent") == "curl/8.5.0" for s in src.values())
    assert all(s["retrieved"] == RETRIEVED for s in src.values())
    for r in df.itertuples():
        fmt = src[r.file]["format"]
        if r.file == XLS:
            assert fmt == "xls"
            continue
        if r.file in WEB:
            assert r.juan == "web page" and fmt == "html", (r.id, r.juan)
            continue
        assert fmt == "pdf", r.id
        u = re.fullmatch(r"unnumbered \(PDF p\. (\d+)\)", r.juan)
        if u:
            assert (r.file, int(u.group(1))) in UNNUMBERED, (r.id, r.juan)
            continue
        g = re.fullmatch(r"p\. (-?\d+) \(PDF p\. (\d+)\)", r.juan)
        assert g, (r.id, r.juan)
        printed, pdf = int(g.group(1)), int(g.group(2))
        assert printed == pdf + OFFSETS[r.file], (r.id, r.juan)
    # the versions
    for key, words in (("taylor18_83", "Latin American Economic Review 27:3 (2018), 17 pages, doi:10.1007/s40503-017-0051-8"),
                       ("cg18_83", "Latin American Economic Review 27:2 (2018), 33 pages, doi:10.1007/s40503-017-0052-7"),
                       ("gdl18_83", "Latin American Economic Review 27:1 (2018), 22 pages, doi:10.1007/s40503-017-0055-4"),
                       ("taylor18_83", "Creative Commons Attribution 4.0"), ("cg18_83", "Creative Commons Attribution 4.0"),
                       ("gdl18_83", "Creative Commons Attribution 4.0"),
                       ("taylor18_83", "'Page N of 17' = PDF page"), ("cg18_83", "'Page N of 33' = PDF page"),
                       ("gdl18_83", "'Page N of 22' = PDF page"),
                       ("hac2024_83", "Ministerio de Economía"), ("hac2024_83", "17 de enero de 2025"),
                       ("cepo25_83", "Ministerio de Desregulación y Transformación del Estado"),
                       ("cepo25_83", "14 de abril de 2025"),
                       ("bcrapage_83", "Tipo de Cambio Mayorista ($ por USD) Comunicación A 3500 - Referencia"),
                       ("bcra3500_83", "sheet 'TCR diario y TCNPM'"), ("bcra3500_83", "All rights reserved"),
                       ("indecpol_83", "1st edition, 2018, ISBN 978-950-896-527-1")):
        assert words in version(key), (key, words)
    print(f"ok {len(df)} rows; {len(READINGS)} read by rules, {len(ALL())} read whole, "
          f"{sum(df['file'] == XLS)} values of the workbook")


# rows without values whose quotations print figures that are not numbers of the story (none are read)
NO_VALUES: tuple[str, ...] = ()


# ---------------------------------------------------------------------------------------------------
# 2. The quotations of the text (the chapter has none)
def tex_text() -> str:
    return "\n".join(l for l in TEX.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("%"))


def check_text() -> None:
    """The chapter's question is in the guide, ends the opening and opens the last section, and the last words are
    Chapter 84's question; the chapter quotes nothing word for word."""
    t = tex_text().rstrip()
    assert t.endswith(NEXT), "the last words are not Chapter 84's question"
    assert t.count(GUIDE) == 2 and "\\guidequestion{" + GUIDE in t
    assert "以及数据与政策观测量。" + GUIDE in t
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


def tell(ch: str, words: str, before: str = "", after: str = "") -> None:
    """The text repeats words of another chapter, with the numbers that chapter prints."""
    said(before + words + after, *told(ch, words))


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


N_CHAINS = 1


def arithmetic() -> None:
    """Every chain a = b (or a < b, a > b) of the text's inline math whose parts are plain arithmetic holds, to the
    rounding of the printed result; a per cent sign divides by 100."""
    n = 0
    for m in re.finditer(r"\$([^$]*)\$", tex_text()):
        parts = re.split(r"(=|\\approx|<|>)", m.group(1))
        vals = []
        for part in parts[::2]:
            e = part.replace("\\times", "*").replace("\\%", "*0.01").replace("^{", "**(").replace("}", ")").strip()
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
# The wedge of Taylor's decomposition: y/y0 = (MPK0/MPK)^(alpha/(1-alpha))
ALPHA = Fraction(1, 3)


@lru_cache(maxsize=None)
def wedge() -> dict:
    e = ALPHA / (1 - ALPHA)
    assert e == Fraction(1, 2)
    F = facts()
    log50 = math.log(1 + F["ta_mpk50"][0] / 100)                  # 50% higher, in log points
    return {"exp": e, "log50": log50, "exact": float(e) * log50, "taylor": float(e) * F["ta_log"][1],
            "share": float(e) * F["ta_log"][1] / F["ta_gap"][0]}


# ---------------------------------------------------------------------------------------------------
# 4. The text, section by section
def guide(F, Y, Q):
    plan = (ROOT / "docs" / "PLAN.md").read_text(encoding="utf-8")
    for goal, nums in (("用全书的四层读法复盘日本（1868—2026）、阿根廷（独立以来的多次违约与通胀）与中国（1949—2026）",
                        (1868, 2026, 1949, 2026)),
                       ("比较三国的货币主权、财政与汇率制度", ()),
                       ("说明哪些理论在三个案例中都站得住，哪些只在特定制度下成立", ()),
                       ("练习写一份有证据、并说明不确定性的宏观分析", ())):
        assert f"  - {goal}" in plan, goal
        said(f"\\item {goal}{'。' if goal.startswith('练习') else '；'}", *nums)
    assert f"**核心问题**：{GUIDE}" in plan
    say("\\guideprereq{\\chref{ch:japanbubble}\\enspace\\nameref{ch:japanbubble}；\\chref{ch:hyperinflation}\\enspace"
        "\\nameref{ch:hyperinflation}；\\chref{ch:chinacredit}\\enspace\\nameref{ch:chinacredit}}")
    assert "第 58 章（日本：泡沫与失去的年代），第 52 章（恶性通胀怎样开始、怎样结束），第 72 章" in plan


def opening(F, Y, Q):
    has("ta_saying", "only four kinds of economies in the world: advanced, developing, Japan, and Argentina")
    say("经济学家之间流传着一句老话：世界上只有四种经济，发达的、发展中的、日本和阿根廷")
    has("ta_apocryphal", "possibly apocryphal, and of unclear")
    say("Alan M. Taylor 引这句话时说，它也许是杜撰的，出处也不清楚")
    has("ta_japan", "once-poor countries that are now rich include Japan"), has("ta_korea", "Korea and Taiwan")
    say("他说，从穷国变成富国的有日本，后来还有韩国与台湾")
    has("ta_onlyone", "only one notable case", "started life relatively rich and ended up comparatively poor")
    say("反方向的显著例子只有一个，就是起初相对富裕、后来相对贫穷的阿根廷")
    said("Maddison 项目的 2023 年版以 2011 年国际元计人均 GDP，本章下同", 2023, 2011)
    tell("ch81_datareliability", "国际元是一种为跨国比较设计的记账单位", "\\chref{ch:datareliability}讲过，")
    said("按它，1913 年阿根廷的人均 GDP 是 6,052，日本是 2,431", 1913, gdp("ARG", 1913), gdp("JPN", 1913))
    said("1966 年，日本超过了阿根廷（本书的计算）", passed("JPN", "ARG"))
    said("2020 年，中国也超过了阿根廷（本书的计算）", passed("CHN", "ARG"))
    said("2022 年，日本是 38,269", 2022, gdp("JPN", 2022))
    said("中国是 19,238，阿根廷是 18,292", gdp("CHN", 2022), gdp("ARG", 2022))
    say("本章用\\chref{ch:intro}的四层读法，把这些线索放在一起")
    tell("ch01_intro", "全书用四层来拆每一个宏观论断", "那一章讲过，")
    tell("ch01_intro", "依次是会计恒等式、行为关系、均衡与预期的闭合方式，以及数据与政策观测量")


def arcs(F, Y, Q):
    say("比较三个国家，先要一把共同的尺子。本章把各国的人均 GDP 除以同年美国的数，看它离最富的大国有多远（本书的设定）")
    said("\\figref{fig:longarcs_rel}画出了 1870—2022 年的这个比值", int(rel().index.min()), int(rel().index.max()))
    said("\\fig{longarcs_rel}{三条长弧：人均 GDP 相对于美国，1870—2022 年（美国 = 100，本书的计算）。"
         "绿色实线是日本，琥珀色虚线是阿根廷，浅绿色实线是中国；中国 1950 年以前只有个别年份的数，用圆点标出，点与点之间连成直线。"
         "日本与阿根廷缺数的年份留空，缺口前孤立的年份也用圆点标出。"
         "灰色点线标出 1966 年日本超过阿根廷、2020 年中国超过阿根廷。"
         "数据：Maddison 项目数据库 2023 年版（2011 年国际元），各国的原始来源见参考文献 mpd83src。}",
         1870, 2022, 100, 1950, passed("JPN", "ARG"), passed("CHN", "ARG"), 2023, 2011, 83)
    c = rel()["CHN"]
    assert c.loc[:1949].notna().sum() < 20 and c.loc[1950:].notna().all()          # 个别年份
    a = rel()["ARG"]
    said("1870 年，它的人均 GDP 是美国的 48.7\\%（本书的计算）", 1870, r_("ARG", 1870))
    assert r_("ARG", 1870) > max(r_("JPN", 1870), r_("CHN", 1870))                  # 一开始离美国最近
    say("阿根廷一开始离美国" + ("最近" if r_("ARG", 1870) == max(r_(x, 1870) for x in ("ARG", "JPN", "CHN")) else "?"))
    said("1896 年一度到了 83.0\\%，四年后又回到 57.0\\%（本书的计算）", 1896, r_("ARG", 1896), r_("ARG", 1900))
    top = a.sort_values(ascending=False).index[:3]
    assert a.idxmax() == 1896 and sorted(top) == [1894, 1895, 1896]                 # 只维持了三年
    assert a.loc[1893] < 65 and a.loc[1897] < 65
    peak = a.loc[:1912][a.loc[:1912] > 70].index                                 # the years of the peak (above 70%), contiguous
    assert list(peak) == list(range(peak.min(), peak.max() + 1))
    held = {1: "一", 2: "两", 3: "三", 4: "四"}[len(peak)]
    said("1913 年是 59.9\\%（本书的计算）", 1913, r_("ARG", 1913))
    low = a.loc[1913:1979]
    first40 = int(a[a < 40].index.min())
    assert low.min() > 40 and 1980 <= first40 <= 1989
    said("到 1970 年代，比值大体还在四成以上；1980 年代跌到四成以下，2002 年最低，只有 26.1\\%（本书的计算）", 1970, 1980,
         int(a.idxmin()), a.min())
    j = rel()["JPN"]
    said("1870 年，它是美国的 32.9\\%（本书的计算）", 1870, r_("JPN", 1870))
    said("1946 年，战败后的日本只有 18.7\\%（本书的计算）", 1946, r_("JPN", 1946))
    ext = "最高" if j.loc[1991] == j.max() else ("最低" if j.loc[1991] == j.min() else "?")
    said(f"此后它追赶了四十多年，1991 年到了 84.6\\%，是这 150 多年里{ext}的（本书的计算）", 1991, j.loc[1991], None)
    assert 150 < 2022 - 1870 < 160 and 40 < int(j.idxmax()) - 1946 < 50
    said("2022 年，比值降到 65.4\\%（本书的计算）", 2022, r_("JPN", 2022))
    said("1870 年，它的人均 GDP 是美国的 19.7\\%；1913 年是 9.7\\%，1950 年只有 5.2\\%（本书的计算）", 1870, r_("CHN", 1870),
         1913, r_("CHN", 1913), 1950, r_("CHN", 1950))
    assert r_("CHN", 1870) > r_("CHN", 1913) > r_("CHN", 1950)                     # 越落越远
    low = "低" if r_("CHN", 1870) == min(r_(x, 1870) for x in ("ARG", "JPN", "CHN")) else "?"
    fall = "越落越远" if r_("CHN", 1870) > r_("CHN", 1913) > r_("CHN", 1950) else "?"
    say(f"中国的起点{low}，而且{fall}")
    said("1961 年是最低的 4.8\\%（本书的计算）", int(c.idxmin()), c.min())
    flat = c.loc[1961:1978]
    still = "变化不大" if flat.max() - flat.min() < 1.5 and flat.notna().all() else "?"
    years_ = {1: "十", 2: "十几"}[1 + (1978 - 1961 > 10)]
    said(f"此后{years_}年{still}，1978 年也只有 6.0\\%（本书的计算）", 1978, r_("CHN", 1978))
    assert 10 < 1978 - 1961 < 20 and r_("CHN", 2000) > 1.5 * r_("CHN", 1978)       # 再往后才追了上来
    said("再往后它才追了上来，2022 年是美国的 32.9\\%，是 1870 年以来最高的（本书的计算）", 2022, r_("CHN", 2022), 1870)
    assert c.idxmax() == 2022
    tell("ch81_datareliability", "Bolt 与 van Zanden 2020 年按 Wu（2014）的估计更新了中国的序列", "\\chref{ch:datareliability}讲过，")
    tell("ch81_datareliability", "1952—2011 年中国的平均增长低于此前的官方数", "按这些估计，")
    said(f"阿根廷 1890 年代中期的高点只维持了{held}年（本书的计算）。它当年到底多富，下文还要讲（本书的解读）", 1890)


def japan(F, Y, Q):
    tell("ch24_periphery", "日本 1882 年设日本银行，1897 年用甲午赔款换来的英镑改用金本位", "\\chref{ch:periphery}讲过，")
    tell("ch24_periphery", "日本 1899 年改用英镑发债", "那一章也讲过，", "。")      # Japan once borrowed in sterling
    tell("ch30_alternatives", "日本 1931 年 12 月禁止黄金出口，日元一年里对美元贬值约六成", "\\chref{ch:alternatives}讲过，")
    tell("ch30_alternatives", "高桥是清（1854—1936）第五次出任大藏大臣", "那一章也讲过，那个月")
    assert "1931 年 12 月 13 日" in chapter("ch30_alternatives")                  # 那个月
    say("大藏大臣是主管财政的大臣。")
    tell("ch30_alternatives", "上任当天，高桥就下令禁止黄金出口")
    tell("ch30_alternatives", "1932 年 11 月起日本银行直接承购国债，再卖给银行。")
    tell("ch30_alternatives", "高桥想压缩赤字，与军部冲突，1936 年 2 月 26 日被杀，此后日本转入战时财政。")
    tell("ch35_reconstruction", "1944—1948 年，日本银行券的平均发行额增加到 20 倍，批发物价涨到 55.1 倍", "\\chref{ch:reconstruction}讲过，")
    tell("ch35_reconstruction", "1949 年道奇计划带来预算的盈余与 360 日元的单一汇率，紧缩的代价是裁员与物价下跌，朝鲜战争的特需结束了它")
    tell("ch42_eastasia", "1956—1973 年，日本的实际国内总支出平均每年增长约 9.2\\%", "\\chref{ch:eastasia}讲过，")
    tell("ch58_japanbubble", "广场协议以后日元急升，日本银行在国际协调的框架下把贴现率降到 2.5\\%，并维持了两年多",
         "\\chref{ch:japanbubble}讲过，")
    tell("ch58_japanbubble", "日本银行从 1999 年 2 月起已经实行零利率政策", "泡沫破了以后，到 Okina 等人写作时，")
    tell("ch67_abenomics", "2013 年，政府与日本银行一起宣布了体制转变：2\\% 的目标、约两年为期、基础货币翻番", "\\chref{ch:abenomics}讲过，")
    tell("ch67_abenomics", "通胀一度回升，但 2022 年以前，涨幅只在加税那一年到过 2\\%", "那一章也讲过，")
    tell("ch01_intro", "2026 年第一季度，日本一般政府发行的债券面值 1,267 万亿日元，其中以外币计价的只有 1.0 万亿日元，占 0.08\\%。",
         "第一层是恒等式。\\chref{ch:intro}讲过，")
    say("付不出外币的危机，不在今天日本的选项里（本书的解读）。第二层是行为，债主多在国内。")
    tell("ch01_intro", "2026 年 6 月末，中央政府债券（含财投债）有 46.70\\% 在日本银行手里", "那一章也讲过，")
    assert "财投债，那也是日本政府发行的债券" in chapter("ch01_intro")
    say("财投债也是日本政府发行的债券。")
    tell("ch01_intro", "除日本银行以外，国内的机构与家庭合计 45.36\\%；海外持有 7.94\\%，不到一成")
    tell("ch01_intro", "货币主导还是财政主导，仍有争议", "第三层是闭合，即谁让步。\\chref{ch:intro}的说法是，")
    tell("ch30_alternatives", "日本银行的承购成了战时通胀的通道", "日本两种情形都有过：\\chref{ch:alternatives}讲过，",
         "；道奇计划又用预算的盈余把通胀压了下去（本书的解读）。")
    assert "1949 年道奇计划带来预算的盈余" in chapter("ch35_reconstruction")
    tell("ch01_intro", "按国际清算银行（BIS）的统计", "第四层是数据。\\chref{ch:intro}讲过，")
    tell("ch01_intro", "日本一般政府的债务按面值计，2020 年末是 GDP 的 220.3\\%，2026 年第一季度是 193.6\\%",
         "按国际清算银行（BIS）的统计，")
    said("同一季度按市值计是 175.6\\%", told("ch01_intro", "按市值计是 175.6\\%")[0])
    say("借本币，危机就换了样子（本书的解读）。付不出外币的违约不在选项里，剩下的风险是通胀与利率（本书的解读）。")
    said("日本战后经历过通胀；1990 年代以后却是零利率与通缩，利率的风险到近年才露头（本书的概括）", 1990)
    tell("ch75_fiscaldominance", "2026 年，日本的十年期收益率一度升到 3\\% 以上", "\\chref{ch:fiscaldominance}讲过，")


def argentina(F, Y, Q):
    tell("ch20_say", "按 Reinhart 与 Rogoff 表 3 的独立年份，阿根廷是 1816 年", "\\chref{ch:say}讲过，")
    tell("ch20_say", "到 1828 年，除巴西以外，整个拉丁美洲都违约了", "他们说，")
    say("比索是阿根廷的货币。")
    tell("ch24_periphery", "阿根廷用纸比索的收入背黄金的债，1890 年巴林危机以后违约约 4,800 万英镑，实际 GDP 下降 11\\%",
         "\\chref{ch:periphery}讲过，")
    has("gd_collection", "collection dedicated to exploring the puzzle of Argentina's economic performance")
    has("gd_notinexplicable", "Argentina's bad 20th century")
    said("2018 年，《拉丁美洲经济评论》（Latin American Economic Review）出了一组专刊，讨论阿根廷 20 世纪的经济表现为什么是个谜",
         2018, F["gd_notinexplicable"][0])
    assert "(2018)" in version("gdl18_83")
    has("gd_seven", "This introductory essay reviews the seven papers")
    say("Glaeser、Di Tella 与 Llach 为这组七篇论文写了导言")
    has("gd_richer", "richer than France or Germany, almost twice as prosperous as Spain")
    said("他们说，1913 年的阿根廷比法国或德国富，几乎是西班牙的两倍", F["gd_richer"][0])
    has("gd_riche", "foolishly rich"), has("gd_until30", "Until the 1930s")
    said("直到 1930 年代，法国人形容一个人阔得冒傻气，还会说他富得像个阿根廷人", F["gd_until30"][0])
    tell("ch29_depressionworld", "1929 年 12 月 16 日，它关闭了兑换局，纸币从此不再按固定的比价兑换黄金", "\\chref{ch:depressionworld}讲过，")
    tell("ch29_depressionworld", "1935 年的货币与银行改革设立了阿根廷中央银行，它是一家公私合营的机构")
    tell("ch48_ratex", "阿根廷 1978—1981 年预先公布汇率，通胀降得比贬值慢，比索实际升值，储备流失", "\\chref{ch:ratex}讲过，")
    tell("ch48_ratex", "1981 年，国内生产总值下降 6.1\\%")
    tell("ch51_latamdebt", "1980 年代换成了美元：收入是本币，债是美元，利率还浮动", "\\chref{ch:latamdebt}讲过，")
    tell("ch51_latamdebt", "1990 年的人均实际 GDP，阿根廷是 1980 年的 79.0\\%", "按世界银行的世界发展指标，")
    tell("ch52_hyperinflation", "阿根廷 1985 年 6 月推出新货币奥斯特拉尔，钉住美元", "\\chref{ch:hyperinflation}讲过，")
    tell("ch52_hyperinflation", "阿根廷与巴西一再冻结而不调整财政，人们学会了抢先涨价，1989—1990 年陷进恶性通胀")
    tell("ch52_hyperinflation", "阿根廷的转折在 1991 年", "那一章也讲过，")
    tell("ch52_hyperinflation", "3 月 27 日，国会通过《兑换法》")
    tell("ch52_hyperinflation", "法律规定，1991 年 4 月 1 日起，1 万奥斯特拉尔兑 1 美元")
    tell("ch52_hyperinflation", "中央银行的储备不得少于基础货币的 100\\%，合同里也不得再有按物价指数调整的条款")
    tell("ch61_emcrises", "货币局是最硬的一种钉住", "\\chref{ch:emcrises}讲过，")
    say("《兑换法》下的阿根廷就是一种货币局（本书的解释）。")
    tell("ch61_emcrises", "阿根廷 2002 年，货币局掩盖的美元负债让退出的代价极高", "那一章也讲过，")
    tell("ch61_emcrises", "比索跌去七成以上，每 1 美元负债按市场汇率折成比索多 2.3 倍以上，银行与企业的资产负债表随之崩溃", "那一章还讲过，")
    say("Glaeser、Di Tella 与 Llach 举过阿根廷的三次违约。")
    has("gd_default", "debt in 1890 (with a constitutional government), 1982 (military government)")
    has("gd_regimes", "2001 (democracy)")
    said("他们说，阿根廷在 1890 年、1982 年与 2001 年都对公债违约过", *F["gd_default"], F["gd_regimes"][0])
    say("三次分别发生在宪政政府、军政府与民主政府之下")
    has("gd_seems", "seems to"), has("gd_independent", "independent of the political regime in place")
    say("他们说，这种违约看来与在位的政体无关")
    has("gd_notprotect", "has not necessarily meant legal protection for investors")
    say("民主的稳定也不一定保护投资者")
    has("gd_deposits", "terms forcefully changed"), has("gd_democratic", "democratic governments.")
    said("1990 年与 2001 年，民主政府都强行改变了银行存款的条款", *F["gd_deposits"])
    c = F["gd_coups"]
    has("gd_coups", "years of military coups and instability"), has("gd_1983", "functioned as a democracy")
    said("按他们的统计，1930—1983 年，阿根廷有 53 年处在军事政变与动荡之中", c[1], F["gd_1983"][0], c[0])
    said("1983 年以后，它一直是民主国家", F["gd_1983"][0])
    has("gd_inflation", "stubbornly high", "often above 100% per year")
    said("1975—1990 年，通胀居高不下，常常每年超过 100\\%", *F["gd_inflation"])
    has("gd_fastest", "fastest relative decline")
    say("他们说，这也是阿根廷相对下降最快的时期")
    say("用四层来读（本书的解读）。第一层，借的是黄金与美元，付不出外币就在选项里。第二层，人们一次次学会保护自己，抢先涨价、换成美元。")
    tell("ch52_hyperinflation", "阿根廷的《兑换法》用法律管住了中央银行，十年后的崩溃出在财政上", "第三层，\\chref{ch:hyperinflation}的解读是，")
    # the other reading of 2001 that Chapter 61 tells (the BIS's reasons)
    tell("ch61_emcrises", "国际清算银行列了几条原因", "这次崩溃，\\chref{ch:emcrises}讲过另一种读法：", "。")
    tell("ch61_emcrises", "一是阿根廷很封闭，负债又重", "", "。")
    tell("ch61_emcrises", "二是公私部门都有大量美元负债，挣美元的资产却很少", "", "。第四层是数据")
    say("第四层是数据，阿根廷当年到底有多富，说法不一。")
    has("ta_1913", "at its relative peak", "at most 70–80% of US or UK levels")
    said("Taylor 说，即使在 1913 年这个相对的高点，阿根廷的收入至多是美国或英国的 70\\%—80\\%", *F["ta_1913"])
    said("按 Maddison 项目 2023 年版，1913 年是美国的 59.9\\%（本书的计算）", 2023, 1913, r_("ARG", 1913))
    has("gd_controversy", "There is some controversy"), has("gd_westeurope", "really wealthier than Western Europe",
                                                            "there is little doubt")
    has("gd_prosperous", "quite prosperous by world standards")
    say("Glaeser、Di Tella 与 Llach 说，阿根廷是否真比西欧富，有争议；它按世界的标准相当富裕，则少有疑问")


def case_arg(F, Y, Q):
    p = peso()
    said("\\begin{case}{阿根廷 · 2023—2026 · 又一次稳定}", 2023, 2026)
    said("2023 年 12 月中旬，比索一天之内贬值过半（本书的概括）", 2023, 12)
    has("bc_series", "Comunicación A 3500 - Referencia", "Mayorista ($ por USD)")
    said("阿根廷中央银行每天公布按第 A 3500 号通知算出的批发参考汇率，即批发市场上 1 美元合多少比索", F["bc_series"][0], 1)
    said("12 日是 366.5 比索，第二天是 799.975 比索", 12, fx("2023-12-12"), fx("2023-12-13"))
    said("一美元的比索价格涨了 118.3\\%，比索的美元价值少了 54.2\\%（本书的计算）", p["up"], p["down"])
    has("cp_friday", "fin del cepo cambiario para la compra de dólares por parte de individuos")
    say("为什么一天跌这么多？那时实行外汇管制，个人买美元受限")
    say("平行市场是管制之外私下买卖美元的市场（本书的解释）。")
    d = F["cp_date"]
    has("cp_date", "abril")
    said("阿根廷放松管制与国家转型部 2025 年 4 月 14 日发了一份公告", d[1], 4, d[0])
    has("cp_dec2023", "diciembre de 2023", "fuerte inestabilidad económica"), has("cp_gap", "brecha cambiaria superior al")
    said("按这份公告，2023 年 12 月经济很不稳定，官方汇率与平行市场汇率之差超过 170\\%", F["cp_dec2023"][0], 12, F["cp_gap"][0])
    said("也就是说，平行市场上一美元的比索价格，是官方的 2.7 倍以上（本书的计算）", 1 + F["cp_gap"][0] / 100)
    say("官方汇率一次调整，缩小了与平行市场的差（本书的解读）。")
    assert fx("2023-12-13") / fx("2023-12-12") < 1 + F["cp_gap"][0] / 100       # 缩小了，没有抹平
    k = cpi()
    say("阿根廷国家统计与普查局（INDEC）编的全国消费物价")
    said("2023 年 12 月一个月涨了 25.5\\%", 2023, 12, k.loc["2023-12", "mom"])
    assert k["mom"].idxmax() == "2023-12"
    said("这一轮的年涨幅 2024 年 4 月最高，是 289.4\\%", 2024, 4, k["yoy"].max())
    assert k["yoy"].idxmax() == "2024-04"
    said("2025 年 1 月，月涨幅降到 2.2\\%", 2025, 1, k.loc["2025-01", "mom"])
    has("cp_credit", "mejoró notablemente", "ajuste fiscal y estabilización monetaria", "Gobierno nacional")
    who = "政府" if "Ministerio de Desregulación y Transformación del Estado" in version("cepo25_83") else "?"   # a ministry speaks
    say("放松管制与国家转型部说，经济明显好转，靠的是政府的财政调整与货币稳定政策", f"这是{who}自己的说法（本书的解读）。")
    said("\\figref{fig:longarcs_arg}画出了 2017 年以来的年涨幅与月涨幅", int(k["mom"].first_valid_index()[:4]))
    ci = F["cp_inflation"]                                                     # the Ministry's page gives the same two
    assert (ci[0], ci[2]) == (k.loc["2023-12", "mom"], k.loc["2025-01", "mom"]) and (ci[1], ci[3]) == (2023, 2025)
    h = F["hc_date"]
    has("hc_date", "enero"), has("hc_spn", "Sector Público Nacional"), has("hc_surplus", "superávit financiero")
    said("阿根廷经济部 2025 年 1 月 17 日公布，2024 年国家公共部门的财政收支有盈余，相当于 GDP 的 0.3\\%", h[1], 1, h[0],
         F["hc_surplus"][0], F["hc_surplus"][1])
    say("国家公共部门是全国一级的政府，连同它的国有企业与信托基金（本书的解释）。")
    has("hc_first", "por primera vez desde el 2010")
    said("这是 2010 年以来第一次", F["hc_first"][0])
    has("hc_primary", "primario")
    said("不算利息的基本盈余相当于 GDP 的 1.8\\%", F["hc_primary"][0])
    has("hc_anchor", "ancla fiscal del programa de gobierno")
    say("按经济部的说法，这是政府计划的财政之锚")
    has("cp_monday", "este lunes")
    say("管制后放。按同一份公告，政府在前一个星期五宣布，取消个人买美元的管制")
    has("cp_imf", "acuerdo con el Fondo Monetario Internacional", "fortalecerá las reservas")
    d = F["cp_dnu"]
    has("cp_dnu", "publicado hoy", "derogó"), has("cp_exporters", "mercado oficial", "operaciones con bonos")
    assert F["cp_date"][0] == 14                                                 # hoy: the page's date
    said(f"14 日，政府又用第 {d[0]:.0f}/{d[1]:.0f} 号必要与紧急法令，废除了 2023 年的第 {d[2]:.0f}/{d[3]:.0f} 号法令", F["cp_date"][0],
         d[0], d[1], d[3], d[2], d[3])
    say("必要与紧急法令是阿根廷总统发布、有法律效力的法令（本书的解释）。")
    said(f"第 {d[2]:.0f}/{d[3]:.0f} 号法令给出口商定了特别制度：外汇的 80\\% 走官方市场，其余 20\\% 通过债券交易换汇", d[2], d[3],
         *F["cp_exporters"])
    assert sum(F["cp_exporters"]) == 100
    say("放松管制与国家转型部在公告里还提到，政府与国际货币基金组织签了协议，以加强储备")
    said("批发参考汇率从 4 月 11 日的 1,078.375 比索升到 14 日的 1,182.4167 比索，涨了 9.6\\%（本书的计算）", 4, 11, fx("2025-04-11"),
         14, fx("2025-04-14"), p["apr"])
    still = "没有降下来" if k.loc["2026-11", "yoy"] >= k.loc["2025-12", "yoy"] else "?"
    said(f"最后一段{still}（本书的概括）。年涨幅 2025 年 12 月是 31.5\\%，2026 年 11 月是 31.9\\%", 2025, 12,
         k.loc["2025-12", "yoy"], 2026, 11, k.loc["2026-11", "yoy"])
    assert (k.loc["2025-01":, "yoy"] > 30).all()                                 # 没有降下来
    said("2023 年 12 月到 2026 年 11 月，消费物价涨到原来的 3.67 倍（本书的计算）", 2023, 12, 2026, 11, p["cpi3"])
    said("一美元的比索价格，从 2023 年 12 月 13 日到 2026 年 12 月 17 日只涨到约 2.02 倍，最后一天是 1,617.6793 比索（本书的计算）",
         2023, 12, 13, 2026, 12, 17, p["fx3"], fx("2026-12-17"))
    more = "多" if p["cpi3"] > p["fx3"] else "少"
    real = "升值" if p["cpi3"] > p["fx3"] else "贬值"
    say(f"物价涨得比汇率{more}，比索实际{real}了，这还没有扣除美国自己的通胀（本书的解读）。")
    tell("ch48_ratex", "阿根廷 1978—1981 年预先公布汇率，通胀降得比贬值慢，比索实际升值，储备流失")
    say("这一次会不会重演，写作时还看不出来（本书的解读）。")


def arg_figure(F, Y, Q):
    k = cpi()
    said("\\fig{longarcs_arg}{阿根廷的通胀，2017—2026 年（全国消费物价，2016 年 12 月 = 100）。(a) 年涨幅：与 12 个月以前相比，"
         "2017 年 12 月至 2026 年 11 月，百分比。(b) 月涨幅：与上月相比，2017 年 1 月至 2026 年 11 月，百分比。"
         "朱红色实线是国家统计与普查局公布的涨幅；两条灰色点线标出 2023 年 12 月比索大幅贬值与 2025 年 4 月取消个人购汇管制。"
         "数据：阿根廷国家统计与普查局（INDEC），消费物价指数，按地区与类别的序列，2026 年 12 月 18 日下载。}",
         2017, 2026, 2016, 12, 100, 12, 2017, 12, 2026, 11, 2017, 1, 2026, 11, 2023, 12, 2025, 4, 2026, 12, 18)
    assert k["yoy"].first_valid_index() == "2017-12" and k["mom"].first_valid_index() == "2017-01"
    assert k.index[-1] == "2026-11" and RETRIEVED == "2026-12-18"


def compare_arg(F, Y, Q):
    k = cpi()
    say("\\begin{compare}{阿根廷的两次稳定}{1991 年}{2023 年以后}")
    COVERED.append("\\begin{compare}{阿根廷的两次稳定}{1991 年}{2023 年以后}")
    v = told("ch52_hyperinflation", "中央银行的储备不得少于基础货币的 100\\%")
    said("\\cmprow{锚}{汇率：按《兑换法》，储备不得少于基础货币的 100\\%\\cite{ley23928}}{财政：2024 年有盈余，经济部称之为财政之锚",
         v[0], F["hc_surplus"][0])
    said("\\cmprow{开始时}{1989—1990 年陷进恶性通胀}{2023 年 12 月，物价一个月涨 25.5\\%", 1989, 1990, 2023, 12,
         k.loc["2023-12", "mom"])
    said("\\cmprow{汇率}{钉住美元，十年后比索跌去七成以上}{先贬值过半，2025 年 4 月取消个人购汇管制", 2025, 4)
    assert 2002 - 1991 >= 10                                                     # 十年后
    told("ch52_hyperinflation", "十年后的崩溃出在财政上"), told("ch61_emcrises", "公私部门都有大量美元负债")   # 两种读法
    said("\\cmprow{后来}{十年后崩溃，原因有财政与美元负债两种读法}{2026 年 11 月，年涨幅仍有 31.9\\%", 2026, 11,
         k.loc["2026-11", "yoy"])
    assert k.loc["2026-11", "yoy"] < k["yoy"].max() / 5                           # 降了一大截
    still = "没有降下来" if k.loc["2026-11", "yoy"] >= k.loc["2025-12", "yoy"] else "?"
    said(f"\\cmpsum{{1991 年靠法律钉住汇率，十年后崩溃；2023 年以后先调财政，通胀降了一大截，最后一段还{still}（本书的概括）。}}",
         1991, 2023)


def china(F, Y, Q):
    said("毛泽东（1893—1976）时期的中国，是\\chref{ch:planned}的题目之一", *told("ch43_planned", "毛泽东（1893—1976）"))
    tell("ch43_planned", "1959—1961 年的中国饥荒，用官方死亡率算出的超额死亡约 1,340 万到 1,460 万", "那一章讲过，")
    tell("ch43_planned", "学者的估计从 1,650 万到 3,000 万，最高的接近 4,000 万")
    say("决定的是毛泽东与中央，付出生命的主要是农村的人（本书的概括）")
    tell("ch59_transition", "中国的双轨制冻结计划内的数量与价格，计划外按市场定价", "\\chref{ch:transition}讲过，")
    tell("ch59_transition", "1994 年，中国用分税制应对中央财政收入比重的下降，又用汇率并轨结束了汇率的双轨")
    tell("ch72_chinacredit", "每样都管住一部分：汇率有管理地浮动，资本项目按自己的日程表开放，利率由国内定",
         "此后的办法，按\\chref{ch:chinacredit}的概括，是")
    tell("ch72_chinacredit", "到 2015 年 8 月，一年里少了 3000 多亿美元", "管不住的部分变成了储备的增减：")
    # the qualification Chapter 72 gives next to the fall, with its speaker
    assert "一年里少了 3000 多亿美元，易纲说其中一块只是估值的变化" in chapter("ch72_chinacredit")
    assert "出席的有副行长、国家外汇管理局局长易纲（1958 年生）" in chapter("ch72_chinacredit")
    said("当时的人民银行副行长易纲（1958 年生）说，其中一块只是估值的变化", *told("ch72_chinacredit", "易纲（1958 年生）"))
    tell("ch72_chinacredit", "中国非金融部门的债务 2008 年第四季度是 GDP 的 133.0\\%", "按国际清算银行的数据，")
    tell("ch72_chinacredit", "2026 年第二季度，这个比率是 303.8\\%")
    say("用四层来读（本书的解读）。第一层，债主要在国内，管住资本以后，外部的挤兑先打在储备上。",
        "第二层，地方与企业的预算约束软，借钱的冲动大。第三层，利率由国内定，这是资本管制换来的。第四层是数据：官方的增长数可能偏高。")
    tell("ch72_chinacredit", "按 Dollar 的转述，两种办法估出的高估，每年在 0.6 到 1.8 个百分点之间（本书的概括）",
         "\\chref{ch:chinacredit}讲过，")
    say("人口也在转向，这是\\chref{ch:demography}的题目之一。")
    tell("ch79_demography", "联合国 2024 年版", "那一章用的是", "的预测")
    tell("ch79_demography", "日本的人口 2009 年最多，韩国是 2020 年，中国是 2021 年（本书的计算）", "按这一版，")


def compare_section(F, Y, Q):
    say("\\tabref{tab:longarcs-layers}把三个国家按四层排开（本书的概括）",
        "日本与阿根廷的差别，主要在第一层：一个借本币，一个借外币。中国与另外两国的差别，主要在第三层：它用资本管制换来了利率的自主（本书的解读）")
    share = told("ch01_intro", "占 0.08\\%")[0]
    hold = told("ch01_intro", "有 46.70\\% 在日本银行手里")[0]
    face, mkt = told("ch01_intro", "按面值计是 GDP 的 193.6\\%，按市值计是 175.6\\%")
    lo, hi = told("ch72_chinacredit", "每年在 0.6 到 1.8 个百分点之间")
    said("恒等式 & 外币债只占政府债券的 0.08\\% & 黄金（1890 年）与美元（1980 年代、2001 年）的债 & 债主要在国内", share, 1890, 1980,
         F["gd_regimes"][0])
    said("行为 & 日本银行持有 46.70\\% & 人们学会了抢先涨价 & 地方与企业的预算约束软", hold)
    say("闭合 & 货币主导还是财政主导，仍有争议 & 十年后崩溃，一种读法是出在财政上 & 管住资本，利率由国内定")
    said("数据 & 面值 193.6\\%，市值 175.6\\%（GDP 的百分比） & 1913 年到底多富，说法不一 & 增长可能每年高估 0.6 到 1.8 个百分点", face, mkt,
         1913, lo, hi)
    said("\\datasource{本章与第 1、52、61、72 章所引的史料与数据，包括国际清算银行与日本银行的统计、Taylor（2018）以及 Glaeser、Di Tella 与 Llach（2018）。各格的出处见正文。}",
         1, 52, 61, 72, 2018, 2018)
    say("\\begin{compare}{借本币与借外币}{日本}{阿根廷}")
    said("\\cmprow{主要的债}{外币债只占政府债券的 0.08\\%}{1890 年是黄金，1980 年代与 2001 年是美元}", share, 1890, 1980, 2001)
    said("\\cmprow{本币贬值时}{2013 年日元对美元贬值 21\\%}{2002 年，比索跌去七成以上，每 1 美元负债按市场汇率折成比索多 2.3 倍以上}",
         *told("ch67_abenomics", "2013 年日元对美元贬值 21\\%"), 2002,
         *told("ch61_emcrises", "比索跌去七成以上，每 1 美元负债按市场汇率折成比索多 2.3 倍以上"))
    said("\\cmprow{最坏的时候}{1944—1948 年批发物价涨到 55.1 倍", *told("ch35_reconstruction", "1944—1948 年，日本银行券的平均发行额增加到 20 倍，批发物价涨到 55.1 倍")[:2],
         told("ch35_reconstruction", "批发物价涨到 55.1 倍")[0])
    said("{1890 年、1982 年与 2001 年对公债违约", *F["gd_default"], F["gd_regimes"][0])
    say("\\cmpsum{借本币，付不出外币的危机不在选项里，剩下的风险是通胀；借外币，贬值直接加重债务（本书的概括）。}")


def theories(F, Y, Q):
    say("\\textbf{恒等式到处成立。}三个国家的预算约束都闭合，只是闭合的方式不同（本书的解读）。",
        "\\chref{ch:intro}的式~\\eqref{eq:intro-budget}在三个国家都用得上。")
    tell("ch05_external", "固定汇率、资本自由流动与独立的货币政策三者不能兼得", "\\textbf{三角也到处成立。}\\chref{ch:external}讲过，")
    said("阿根廷 1991 年选了固定汇率与资本流动（本书的解读）", 1991)
    tell("ch61_emcrises", "钉住别国货币的经济，货币条件由别人决定", "\\chref{ch:emcrises}讲过，")
    say("中国选了管住资本，日本选了浮动（本书的概括）")
    tell("ch24_periphery", "阿根廷用纸比索的收入还黄金的债，比索一贬值，债务就变重", "\\textbf{货币错配也到处成立。}\\chref{ch:periphery}讲过，")
    say("今天的日本几乎没有外币债，这一条在今天的日本没有用武之地（本书的解读）")
    said("\\textbf{印钱必然通胀，只在特定制度下成立。}阿根廷 1989 年与日本战后，印钱都带来了高通胀（本书的概括）", 1989)
    said("日本 2013 年以后基础货币翻番，涨幅只在加税那一年到过 2\\%（\\chref{ch:abenomics}）",
         told("ch67_abenomics", "2013 年，政府与日本银行一起宣布了体制转变")[0], told("ch67_abenomics", "涨幅只在加税那一年到过 2\\%")[0])
    say("差别在闭合：财政靠中央银行时，钱多了就涨价；人们相信中央银行会管住物价时，钱多了也未必（本书的解读）")
    j = rel()["JPN"]
    said("\\textbf{赶上以后，增长会慢下来。}日本 1991 年追到美国的 84.6\\%，此后比值下降（本书的计算）", int(j.idxmax()), j.max())
    assert j.loc[2022] < j.loc[1991] and j.loc[2010:].max() < j.loc[1991]
    say("中国离美国还远，这一条能不能用在中国，还要看以后（本书的解读）")


def example(F, Y, Q):
    say("\\begin{example}{日本会不会变成阿根廷}\\label{ex:longarcs-japan}")
    told("ch01_intro", "日本政府的债务约为 GDP 的两倍")
    say("有一种说法：日本的债务约为 GDP 的两倍，比阿根廷高得多，迟早要走到阿根廷那一步。用四层读法写一段分析，每层给一条证据，并说明哪里不确定。")
    share = told("ch01_intro", "占 0.08\\%")[0]
    told("ch61_emcrises", "政府在国内的债务也多以美元计价")
    said("\\solution 第一层：日本的外币债只占政府债券的 0.08\\%（\\chref{ch:intro}），阿根廷 2001 年的政府在国内的债务也多以美元计价",
         share, 2001)
    say("付不出美元的那种违约，在日本不在选项里（本书的解读）")
    hold = told("ch01_intro", "有 46.70\\% 在日本银行手里")[0]
    dom, abroad = told("ch01_intro", "除日本银行以外，国内的机构与家庭合计 45.36\\%；海外持有 7.94\\%")
    assert abs(hold + dom + abroad - 100) < 0.02
    said("第二层：日本国债有 46.70\\% 在日本银行，国内其他持有者 45.36\\%，海外 7.94\\%，债主很少会一起跑出国去（本书的解读）",
         hold, dom, abroad)
    say("第三层：货币主导还是财政主导，仍有争议（\\chref{ch:fiscaldominance}）；阿根廷十年后的崩溃，一种读法是出在财政上，日本的问题也在财政，不在汇率（本书的解读）")
    face, mkt = told("ch01_intro", "按面值计是 GDP 的 193.6\\%，按市值计是 175.6\\%")
    said("第四层：面值 193.6\\%，市值 175.6\\%，同一笔债，量法不同就差 18.0 个百分点（本书的计算）", face, mkt, face - mkt)
    say("结论：像阿根廷那样付不出外币，在第一层就不成立；靠通胀还债会不会发生，在第三层仍不确定（本书的解读）")
    said("最大的不确定是利率：2026 年，十年期收益率一度升到 3\\% 以上，旧债换新债时利息会增加（本书的解读）",
         *told("ch75_fiscaldominance", "2026 年，日本的十年期收益率一度升到 3\\% 以上"))
    assert "\\label{ch:fiscaldominance}" in (ROOT / "zh" / "ch75_fiscaldominance.tex").read_text(encoding="utf-8")


def debate(F, Y, Q):
    say("\\section{争论：阿根廷为什么掉队}")
    has("gd_four", "four basic hypotheses")
    say("Glaeser、Di Tella 与 Llach 把各种解释归成四类")
    has("gd_three", "The other three hypotheses")
    say("一类说阿根廷当初没那么富、如今也没那么穷；其余三类分别怪制度、政策与国际市场上的坏运气")
    has("gd_order", "only an attempt to order the discussion"), has("gd_complement", "often complement one another")
    say("他们说，这种分类只是为了理清讨论，四类常常互相补充", "下面是专刊里的两种说法。")
    say("一方主张，起点就不同，差在人力资本（本书的概括）。Campante 与 Glaeser 比较了布宜诺斯艾利斯与芝加哥")
    has("cg_similar", "conduits for moving meat and grain"), has("cg_hinterland", "fertile hinterlands to eastern markets")
    said("19 世纪，两座城市都把肥沃腹地的肉与粮食运往东边的市场", word("cg_19th", "nineteenth"))
    has("cg_1910", "By 1910"), has("cg_wage70", "about 70% higher in Chicago", "substantially less than the gap")
    said("到 1910 年，芝加哥的实际工资约高 70\\%，比 1890 年或今天的差距小得多", F["cg_1910"][0], F["cg_wage70"][0], 1890)
    has("cg_enrol", "broadly similar after 1884 Argentine education reform")
    said("两座城市的入学率在 1884 年阿根廷的教育改革以后看来大体相近", F["cg_enrol"][0])
    has("cg_educated", "seem to have been much less educated")
    say("可是进入布宜诺斯艾利斯的成年人，受的教育看来少得多")
    has("cg_migrants", "much better educated")
    say("他们说，主要原因是美国从乡村进城的人受的教育好得多")
    has("cg_german", "German immigrants, who were relatively well educated"), has("cg_spain", "Spain and Italy")
    say("芝加哥还有较多教育较好的德国移民，布宜诺斯艾利斯的移民多来自教育较差的西班牙与意大利")
    said("两个数取自然对数以后的差，叫\\textbf{对数点}（log points）；差 1 个对数点，约是 2.7 倍（本书的计算）", 1, math.e)
    say("Campante 与 Glaeser 用跨国的回归来估")
    has("cg_04", "initial income levels would only predict a 0.4 log point"), has("cg_fifth", "one-fifth of the total difference")
    has("cg_49", "about 49%")
    said("按 1900 年的收入，阿根廷今天只该比美国低约 0.4 个对数点，也就是美国高出约 49\\%", 1900, F["cg_04"][0], F["cg_49"][0])
    assert abs((math.exp(F["cg_04"][0]) - 1) * 100 - F["cg_49"][0]) < 0.5         # e^0.4 - 1
    # their fifth: 49% against the gap in per cent (PDF p. 24). Their "today" is GDP of 2000 (PDF p. 24); with Maddison 2023
    # for 2000 the fifth holds in per cent (49% of a gap of ~219%), not in log points (0.4 of ~1.16 is about a third).
    a = r_("ARG", 2000) / 100
    by_pct, by_log = (math.exp(F["cg_04"][0]) - 1) / (1 / a - 1), F["cg_04"][0] / -math.log(a)
    assert abs(by_pct - 0.2) < 0.05 and abs(by_log - 0.2) > 0.1
    say(f"这约为实际差距的五分之一，比的是{'百分比' if abs(by_pct - 0.2) < abs(by_log - 0.2) else '对数点'}")
    has("cg_range", "ranges from 7.5 to 14.5")
    said("1900 年入学率的系数在 7.5 到 14.5 之间", 1900, *F["cg_range"])
    has("cg_75", "can explain 75% of the"), has("cg_more", "more than")
    said("取 7.5，入学的差别能解释今天收入差距的 75\\%；取 14.5，能解释的还多于全部", *F["cg_75"], F["cg_more"][0])
    has("cg_lion", "human capital in 1900 seems to predict the")
    said("他们的结论是，1900 年的人力资本看来预测了大部分差距", F["cg_lion"][0])
    has("cg_proxy", "tells us nothing about whether schooling is actually determining the gap"),
    has("cg_proxy2", "just proxying for something else")
    say("他们也承认，这个关系本身说明不了，是教育在决定差距，还是教育只代表了别的东西")
    has("cg_ifthat", "If that lower range of"), has("cg_third", "education levels in the U.S.", "less than one-third of the difference")
    say("若按个人层面研究的估计，美国较高的教育水平能解释的不到三分之一")
    say("另一方主张，差在后来的政策与冲击（本书的概括）")
    has("ta_twofifths", "about two-fifths of that in the rich world Western Europe")
    say("Taylor 拿今天的阿根廷与富裕的西欧比，阿根廷的人均收入约是西欧的五分之二")
    has("ta_gap", "just under 1.000 log")
    assert -math.log(2 / 5) < F["ta_gap"][0]                                    # just under one log point
    said("取对数，要解释的差距将近 1 个对数点", F["ta_gap"][0])
    has("ta_trade80", "80% or more on the eve of")
    said("第一次世界大战前夕，阿根廷的进出口加起来占 GDP 的 80\\% 以上", F["ta_trade80"][0])
    has("ta_trade20", "below 20% in the 1920s and 1930s")
    said("1920—1930 年代降到 20\\% 以下，此后一直如此", F["ta_trade20"][1], F["ta_trade20"][2], F["ta_trade20"][0])
    say("他算的第一笔账是贸易")
    has("ta_costs", "higher trade costs raise the costs of imported capital goods and intermediate")
    say("贸易的成本高了，进口的资本品与中间投入就贵")
    has("ta_assume50", "trade costs increase by 50%"), has("ta_burden", "the rough magnitude of the trade tax burden since 1950")
    said("他假定贸易壁垒让贸易成本提高 50\\%，这大致是 1950 年以来贸易税的负担", F["ta_assume50"][0], F["ta_burden"][0])
    has("ta_imports40", "imports in the initially open economy would be 40% of GDP"), has("ta_1910", "last seen in Argentina circa 1910")
    said("他又假定开放时进口占 GDP 的 40\\%，阿根廷上一次有这个比例是 1910 年前后", F["ta_imports40"][0], F["ta_1910"][0])
    has("ta_et2013", "Estevadeordal and Taylor (2013) standard open-economy"), has("ta_taxes", "lower GDP by roughly 0.200")
    said("按 Estevadeordal 与 Taylor（2013）的开放经济模型，贸易税长期使 GDP 降低约 0.2 个对数点", F["ta_et2013"][0],
         F["ta_taxes"][0])
    has("ta_tech", "5% or just 0.050 log points")
    has("ta_upper", "upper bound")
    said("技术引进变慢，他算的是上限，也只再加约 5\\%", F["ta_tech"][0])
    has("ta_hazard", "cannot hazard a precise answer")
    say("他说，精确的答案给不出来，只能借模型与计量的估计")
    say("第二笔账是投资。他用 Hall 与 Jones 的办法，把收入的差距拆开")
    has("ta_hj", "following Hall and Jones (1999)")
    say("\\frac{y}{y_0}=\\frac{A}{A_0}\\left(\\frac{\\mathit{MPK}_0}{\\mathit{MPK}}\\right)^{\\alpha/(1-\\alpha)}")
    said("$y$ 是每个劳动者的产出，$A$ 是全要素生产率，$\\mathit{MPK}$ 是资本的边际产品，下标 0 是参照国", 0)
    has("ta_omitted", "human capital terms are omitted for simplicity")
    say("他说，为了简单，式里略去了人力资本的项")          # 'additional human capital terms are omitted for simplicity' (PDF p. 8)
    has("ta_alpha", "a = 1/3")
    said("资本份额 $\\alpha$ 取 1/3", *F["ta_alpha"])
    said("这样，指数是 1/2（本书的计算）", wedge()["exp"].numerator, wedge()["exp"].denominator)
    has("ta_hj1988", "used 1988 data"), has("ta_hj5", "explained about 5% of the income difference")
    said("Hall 与 Jones 用 1988 年的数据算，这一项只解释了阿根廷与美国收入差距的约 5\\%", F["ta_hj1988"][0], F["ta_hj5"][0])
    has("ta_unusual", "quite an unusual year")
    say("Taylor 的数不同。他说，Hall 与 Jones 用的那一年很不寻常")
    has("ta_slump", "output was depressed", "slumped into recession"), has("ta_underused", "hyperinflation",
                                                                         "heavy underutilization")
    said("1988—1990 年，阿根廷的产出因衰退与恶性通胀而低迷，装好的资本大量闲置", F["ta_slump"][0], 1900 + F["ta_slump"][1])
    has("ta_1960", "Using data back to 1960"), has("ta_mpk50", "appears to be on average 50%"), has("ta_wedge", "a considerable wedge")
    said("用 1960 年以来的数据，阿根廷的 $\\mathit{MPK}$ 看来平均比美国高 50\\%，他说这是一个相当大的\\textbf{投资楔子}（investment wedge）",
         F["ta_1960"][0], F["ta_mpk50"][0])
    has("ta_025", "explains 25% or 0.250 log points")
    say("按式~\\eqref{eq:longarcs-wedge}，它又解释了差距的四分之一")
    assert abs(wedge()["share"] - 0.25) < 1e-9
    has("ta_round", "If capital price distortions (e.g., trade policy) explain 0.250 log points")
    has("ta_half", "one half of the 1.000 log point income difference")
    say("他把贸易那笔账算作四分之一，两笔账合起来，就解释了差距的一半")
    assert abs(F["ta_taxes"][0] + F["ta_tech"][1] - F["ta_round"][0]) < 1e-9       # 0.200 + 0.050 = 0.250
    has("ta_rare", "macroeconomic rare events"), has("ta_default", "default risk and property rights")
    has("ta_cannot", "cannot quantify every possible channel"), has("ta_scrutiny", "may warrant further scrutiny")
    say("楔子从哪里来？他说，每一条可能的渠道他都量化不了，只提出几条候选的解释，都值得进一步检验",
        "他举的第一条是宏观上罕见的崩溃，第二条是违约与产权")
    has("ta_excessive", "often appear excessive given what seem like")
    say("他说，按看来合理的风险厌恶模型，有风险的投资的回报往往显得过高")
    has("ta_mp85", "(Mehra and Prescott 1985)")
    said("他引的是 Mehra 与 Prescott（1985），也就是\\chref{ch:assetprices}的股权溢价之谜", F["ta_mp85"][0])
    tell("ch82_assetprices", "Barro 2006 年说，发生罕见经济灾难的可能，解释了很多资产定价的谜", "那一章讲过，")
    has("ta_rietz", "(Rietz 1988; Barro 2005)"), has("ta_maywell", "may well be sufficient to resolve this puzzle")
    say("Taylor 引了 Rietz 与 Barro，说崩溃的可能也许足以解开这个谜")
    has("ta_crashes", "undoubtedly", "filled with many")
    say("他说，阿根廷的历史上无疑有许多崩溃")
    has("ta_demand", "more crash prone in Argentina", "may demand"), has("ta_compensation", "as compensation")
    has("ta_mpkeq", "higher equilibrium MPK")
    say("在阿根廷投资的回报若更容易崩溃，投资者可能要更高的回报作补偿，均衡的 $\\mathit{MPK}$ 也就更高")
    say("两方各有回应。Campante 与 Glaeser 在同一篇论文里也检验了别的解释")
    has("cg_manuf13", "share of manufacturing in output around 1913"), has("cg_manuf", "than a quarter of the current difference")
    said("1913 年前后制造业的比重，至多能解释今天差距的四分之一", F["cg_manuf13"][0])
    has("cg_politics07", "more than half of the")
    say("只看政治的不稳定，它能预测一半以上的差距")
    has("cg_controls", "the coefficient on manufacturing is very small"), has("cg_politics", "politics becomes insignificant")
    say("可是控制了入学率以后，制造业的系数很小，政治变量也不显著")
    has("cg_channel", "its direct effect", "the connection between education and political instability")
    both = "既有" if "both because of its direct effect" in quotes()["cg_channel"] else "?"
    say(f"他们说，人力资本起作用，{both}直接的效果，也通过教育与政治不稳定之间的联系")
    has("cg_natres", "far more dependent on"), has("cg_stage", "set the stage for the declines of the 1930s")
    said("他们还说，布宜诺斯艾利斯更依赖自然资源，为 1930 年代资源价格暴跌时的衰退埋下了伏笔", F["cg_stage"][0])
    has("ta_deep", "the origins of its legal system"), has("ta_poorly", "may be poorly")
    say("Taylor 在同一篇论文里也说，地理、殖民经历与法律起源这些\\textbf{深层决定因素}（deep determinants），有些放在阿根廷也许不大合适")
    has("ta_school", "by 1900 this"), has("ta_decent", "a decent schooling system")
    said("到 1900 年，阿根廷已是富国，有像样的学校，人力资本在当时也说得过去", F["ta_school"][0])
    has("ta_canada", "Argentina resembled Canada more than Cameroon in 1900.")
    said("他说，1900 年的阿根廷更像加拿大，而不像喀麦隆", F["ta_canada"][0])
    has("ta_llach", "Argentina lagged its rich country rivals")
    say("他也承认，按 Llach 的研究，阿根廷的教育与健康落后于富裕的对手")
    has("ta_exog", "one important exogenous factor")
    say("他看重的是外部的环境")
    has("ta_autarky", "worldwide retreat to"), has("ta_imposed", "imposed from abroad in the 1920s and 1930s")
    said("1914 年以后，世界退回自给自足，阿根廷先是在 1920—1930 年代被外面逼着关上门", 1914, *F["ta_imposed"])
    has("ta_reinforced", "reinforced by autarkic domestic"), has("ta_1940s", "policies which emerged in the 1940s and 1950s")
    said("1940—1950 年代，它自己的政策又把门关得更紧", *F["ta_1940s"])
    say("三位编者把两边放在一起")
    has("gd_start", "different at the start of the 20th century")
    has("gd_less", "less education, technology, and probably also weaker political institutions")
    said("他们说，阿根廷在 20 世纪初就与众不同：教育与技术较少，大概政治制度也较弱", F["gd_start"][0])
    has("gd_vulnerable", "particularly vulnerable to economic shocks"), has("gd_dire", "dire political consequences")
    say("这让它特别经不起经济冲击，这种脆弱又带来严重的政治后果")
    has("gd_notinexplicable", "surprising, but it is not")
    said("他们说，阿根廷 20 世纪的表现令人意外，却不是无法解释的", F["gd_notinexplicable"][0])
    has("gd_outcome", "adverse shocks, and policies that responded to"), has("gd_natres", "only natural-resource-driven prosperity")
    say("那是不利的冲击与应对冲击的政策，打在一个只靠自然资源致富的国家身上的结果")
    say("Glaeser 既是导言的作者之一，也是人力资本一方那篇论文的作者之一。至今没有定论。")


def sources_box(F, Y, Q):
    has("ta_maddison", "Source: Maddison (2007)"), has("cg_maddison", "Maddison (2008)")
    said("Taylor 画图用的是 Maddison（2007），Campante 与 Glaeser 用的是 Maddison（2008），本章的图用的是 2023 年版",
         F["ta_maddison"][0], F["cg_maddison"][0], 2023)
    said("按 2023 年版，阿根廷 1913 年是美国的 59.9\\%，1896 年一度到 83.0\\%（本书的计算）", 2023, 1913, r_("ARG", 1913), 1896,
         r_("ARG", 1896))
    assert r_("ARG", 1913) <= F["ta_1913"][2]
    said("Taylor 说的是至多七到八成，与 2023 年版并不矛盾；1894—1896 年的这个高点，本书没有查清原因。", 2023, 1894, 1896)
    has("ta_log", "50% or 0.500 log points")
    said("Taylor 把 $\\mathit{MPK}$ 高出 50\\% 当作 0.500 个对数点", *F["ta_log"])
    w = wedge()
    said("严格地算，高出 50\\% 是 0.405 个对数点，乘以 1/2 是 0.203（本书的计算）", F["ta_mpk50"][0], w["log50"], 1, 2, w["exact"])
    said("本章不用这两个数。他们的五分之一按百分比比，入学的 75\\% 按对数点比，两者不能直接相比（本书的解读）", F["cg_75"][1])
    # 75% is in log points: a coefficient of 7.5 explains 75%, so 10 explains all of it, and 14.5 more than all (rows)
    assert abs(F["cg_75"][0] / (F["cg_75"][1] / 100) - 10) < 1e-9 and F["cg_more"][0] > 10
    has("cg_abstract", "about 2.25 times more capital per")
    said("Campante 与 Glaeser 在摘要里说，芝加哥每个劳动者的资本约是 2.25 倍", F["cg_abstract"][0])
    has("cg_244", "2.44 times higher in Chicago than in Buenos Aires in 1914")
    has("cg_va", "2.25 times higher in Chicago")
    said("正文里，1914 年每个劳动者的资本约是 2.44 倍、增加值看来是 2.25 倍", F["cg_244"][1], F["cg_244"][0], F["cg_va"][0])
    say("本章不用这两个数。")
    said("Llach 的那一篇、Hall 与 Jones（1999）、Berlinski（2003）与 Estevadeordal 与 Taylor（2013）的模型，本书没有读，据 Taylor 的转述",
         F["ta_hj"][0], F["ta_berlinski"][0], F["ta_et2013"][0])
    k = cpi()
    said("本章用的阿根廷国家统计与普查局的全国消费物价，从 2016 年 12 月开始，以那个月为 100", 2016, 12, k.loc["2016-12", "index"])
    has("in_licence", "licencia Creative Commons"), has("in_repro", "Se permite su reproducción con atribución de la fuente.")
    has("in_site", "INDEC posee la licencia Creative Commons"), has("in_changes", "se cite la fuente primaria y se especifiquen cambios")
    say("它用的是知识共享许可，可以复制，要注明出处与改动")
    has("bc_rights", "Todos los derechos reservados")
    say("阿根廷中央银行的网站保留一切权利，本章只用了它的汇率里的五个数")
    assert sum(_rows()["file"] == XLS) == 5
    has("ar_licence", "Creative Commons Atribución 4.0 Internacional")
    said("经济部与放松管制与国家转型部的两份公告，按阿根廷政府网站的知识共享署名 4.0 许可使用", F["ar_licence"][0])
    has("cp_monday", "este lunes"), has("cp_friday", "el viernes")
    said("取消购汇管制的日期，放松管制与国家转型部只说是前一个星期五，即 2025 年 4 月 11 日（本书的推算）", 2025, 4, 11)
    read = "没有" if not any(w in q for q in quotes().values() for w in ("pobreza", "poverty", "jubilaci", "recesi")) else "?"
    say(f"这一轮调整的代价，比如衰退、贫困与退休金的实际购买力，本章{read}读到一手的数据，没有写。")   # no row on them


def legacy(F, Y, Q):
    say("\\section{今天还剩什么}", "\\textbf{开头的问题。}日本说明，借本币可以借得很多，代价落在通胀与利率上（本书的概括）",
        "阿根廷说明，借外币、财政又靠中央银行，汇率与物价会一再出事（本书的概括）",
        "中国说明，管住资本可以换来利率的自主，压力落在储备与国内的债上（本书的概括）")
    said("\\textbf{三条弧都还在走。}日本的十年期收益率 2026 年一度升到 3\\% 以上，闭合的问题又回来了（本书的解读）", 2026,
         told("ch75_fiscaldominance", "日本的十年期收益率一度升到 3\\% 以上")[0])
    said("阿根廷的年涨幅 2026 年 11 月仍有 31.9\\%", 2026, 11, cpi().loc["2026-11", "yoy"])
    said("中国非金融部门的债务 2026 年第二季度是 GDP 的 303.8\\%", 2026, told("ch72_chinacredit", "这个比率是 303.8\\%")[0])
    say("\\textbf{争论也还在。}阿根廷为什么掉队，人力资本与政策冲击两种说法至今没有定论（本书的概括）",
        "数据本身的误差，是\\chref{ch:datareliability}的题目。")


def takeaways(F, Y, Q):
    j = rel()["JPN"]
    said("\\item 按 Maddison 项目，日本 1966 年、中国 2020 年先后超过阿根廷（本书的计算）。阿根廷 1913 年是美国的 59.9\\%，日本 1991 年最高到 84.6\\%。",
         passed("JPN", "ARG"), passed("CHN", "ARG"), 1913, r_("ARG", 1913), int(j.idxmax()), j.max())
    share = told("ch01_intro", "占 0.08\\%")[0]
    said("\\item 日本今天借本币，外币债只占政府债券的 0.08\\%；它经历过战后的高通胀，也经历过零利率，2026 年十年期收益率一度升到 3\\% 以上。",
         share, *told("ch75_fiscaldominance", "2026 年，日本的十年期收益率一度升到 3\\% 以上"))
    k = cpi()
    said("\\item 阿根廷借黄金与美元，1890 年、1982 年与 2001 年对公债违约；2023 年 12 月一个月物价涨 25.5\\%，2026 年 11 月年涨幅仍有 31.9\\%。",
         *F["gd_default"], F["gd_regimes"][0], 2023, 12, k.loc["2023-12", "mom"], 2026, 11, k.loc["2026-11", "yoy"])
    a, b = told("ch72_chinacredit", "中国非金融部门的债务 2008 年第四季度是 GDP 的 133.0\\%")
    said("\\item 中国管住资本，利率由国内定，压力落在储备上；非金融部门的债务从 2008 年的 133.0\\% 升到 2026 年的 303.8\\%。", a, b, 2026,
         told("ch72_chinacredit", "这个比率是 303.8\\%")[0])
    say("\\item 恒等式、三角与货币错配三国都成立，印钱必然通胀只在特定的闭合下成立（本书的解读）。阿根廷为什么掉队，至今没有定论。")


def selfcheck(F, Y, Q):
    say("\\item 按 Maddison 项目，哪一年日本的人均 GDP 超过了阿根廷？", "\\item 为什么说付不出外币的危机不在今天日本的选项里？")
    said("\\item 2023 年 12 月 13 日，一美元的比索价格涨了多少？", 2023, 12, 13)
    said("\\item 按式~\\eqref{eq:longarcs-wedge}，资本份额取 1/3，$\\mathit{MPK}$ 高出 0.5 个对数点，收入低多少？", *F["ta_alpha"],
         F["ta_log"][1])
    say("\\item Campante 与 Glaeser 承认，他们的回归说明不了什么？")


def answers(F, Y, Q):
    said("\\item 1966 年（本书的计算）", passed("JPN", "ARG"))
    said("\\item 日本的外币债只占政府债券的 0.08\\%（\\chref{ch:intro}）", told("ch01_intro", "占 0.08\\%")[0])
    p = peso()
    said("\\item 从 366.5 比索到 799.975 比索，涨了 118.3\\%（本书的计算）", fx("2023-12-12"), fx("2023-12-13"), p["up"])
    w = wedge()
    said("\\item 指数是 $\\alpha/(1-\\alpha)=1/2$，$0.5\\times1/2=0.25$ 个对数点（本书的计算）", 1, 1, 2, F["ta_log"][1], 1, 2,
         w["taylor"])
    say("\\item 说明不了教育是在决定差距，还是只代表了别的东西")


def ending(F, Y, Q):
    said("三条长弧都还没有走完。" + NEXT, 2026)


# the numbers the text writes in Chinese words: (before, words, after) with the value, kept apart from said()'s phrases
CN = {"一": 1, "两": 2, "三": 3, "四": 4, "五": 5, "七": 7, "四成": 0.4, "七成": 0.7, "一成": 0.1, "六成": 0.6,
      "四分之一": 0.25, "一半": 0.5, "五分之一": 0.2, "五分之二": 0.4, "三分之一": 1 / 3, "两倍": 2, "七到八成": (0.7, 0.8),
      "四十多": 40, "几十": 10}


def wordnums(F, Y, Q):
    j, a = rel()["JPN"], rel()["ARG"]
    for before, w, after, v in (
            ("世界上只有", "四", "种经济", word("ta_saying", "four")),
            ("反方向的显著例子只有", "一", "个", word("ta_onlyone", "one")),
            ("本章用\\chref{ch:intro}的", "四", "层读法", 4),
            ("全书用", "四", "层来拆", 4),
            ("", "四", "年后又回到", 1900 - 1896),
            ("比值大体还在", "四成", "以上", a.loc[1913:1979].min() // 10 / 10),
            ("1980 年代跌到", "四成", "以下", 0.4),
            ("此后它追赶了", "四十多", "年", (int(j.idxmax()) - 1946) // 10 * 10),
            ("为这组", "七", "篇论文", word("gd_seven", "seven")),
            ("几乎是西班牙的", "两倍", "", 2),
            ("", "三", "次分别发生在", len(F["gd_default"]) + len(F["gd_regimes"])),
            ("举过阿根廷的", "三", "次违约", len(F["gd_default"]) + len(F["gd_regimes"])),
            ("海外持有 7.94\\%，不到", "一成", "", 0.1),
            ("把各种解释归成", "四", "类", word("gd_four", "four")),
            ("其余", "三", "类", word("gd_three", "three")),
            ("下面是专刊里的", "两", "种说法", 2),
            ("约为实际差距的", "五分之一", "", 0.2),
            ("美国较高的教育水平能解释的不到", "三分之一", "", 1 / 3),
            ("他们的", "五分之一", "按百分比比", 0.2),
            ("阿根廷的人均收入约是西欧的", "五分之二", "", 0.4),
            ("它又解释了差距的", "四分之一", "", wedge()["share"]),
            ("他把贸易那笔账算作", "四分之一", "", F["ta_round"][0] / F["ta_gap"][0]),
            ("就解释了差距的", "一半", "", (F["ta_round"][0] + F["ta_025"][1]) / F["ta_gap"][0]),
            ("至多能解释今天差距的", "四分之一", "", 0.25),
            ("它能预测", "一半", "以上的差距", 0.5),
            ("Taylor 说的是至多", "七到八成", "", None)):
        if v is None:
            continue
        say(before + w + after)
        got = CN[w]
        assert abs(got - v) < 1e-9, (w, got, v)
    assert CN["七到八成"] == (F["ta_1913"][1] / 100, F["ta_1913"][2] / 100)
    assert F["cg_politics07"][0] / F["ta_gap"][0] > 0.5                          # 'more than half' (of their own gap)


# the hedges of the sources, kept in every sentence of the text that carries the anchor: (row, English, Chinese, anchor)
HEDGES = (("ta_apocryphal", "possibly", "也许", "它也许是杜撰的"), ("gd_seems", "seems", "看来", "这种违约"),
          ("cg_educated", "seem", "看来", "进入布宜诺斯艾利斯的成年人"), ("cg_lion", "seems", "看来", "1900 年的人力资本"),
          ("ta_mpk50", "appears", "看来", "用 1960 年以来的数据"), ("ta_maywell", "may well", "也许", "崩溃的可能"),
          ("ta_poorly", "may be", "也许", "深层决定因素"), ("gd_less", "probably", "大概", "政治制度也较弱"),
          ("ta_demand", "may demand", "可能", "在阿根廷投资的回报若更容易崩溃"), ("ta_excessive", "appear excessive", "显得过高", "风险厌恶模型"),
          ("ta_excessive", "what seem like", "看来", "风险厌恶模型"), ("cg_wage70", "about 70%", "约高", "芝加哥的实际工资"),
          ("cg_04", "only predict", "只该", "按 1900 年的收入"), ("ta_taxes", "roughly", "约", "贸易税长期"),
          ("ta_hj5", "about 5%", "约 5", "Hall 与 Jones 用 1988 年"), ("ta_gap", "just under", "将近", "要解释的差距"),
          ("ta_twofifths", "about two-fifths", "约是", "西欧的五分之二"), ("cg_abstract", "about 2.25", "约是", "在摘要里说"),
          ("ta_burden", "rough magnitude", "大致", "1950 年以来"), ("ta_1910", "circa", "前后", "上一次有这个比例"),
          ("ta_1913", "at most", "至多", "这个相对的高点"), ("gd_inflation", "often", "常常", "通胀居高不下"),
          ("cg_enrol", "seem", "看来", "两座城市的入学率"), ("ta_tech", "just", "只", "技术引进变慢"), ("ta_upper", "upper bound", "上限", "技术引进变慢"),
          ("ta_scrutiny", "may warrant", "值得进一步检验", "候选的解释"),
          ("ta_cannot", "cannot quantify", "量化不了", "候选的解释"), ("cp_credit", "notablemente", "明显", "货币稳定政策"),
          ("cg_channel", "political instability", "政治不稳定之间的联系", "人力资本起作用"),

          ("cg_244", "about 2.44", "约是 2.44", "1914 年每个劳动者的资本"), ("cg_va", "appears", "看来", "增加值看来"))


# words of the sources the text keeps (a sentence with the anchor keeps the Chinese words): negations, signs, terms
KEPT = (("ta_onlyone", "only one", "只有一个", "反方向的显著例子"), ("gd_independent", "independent", "无关", "这种违约"),
        ("gd_notprotect", "has not necessarily", "不一定", "民主的稳定"), ("gd_deposits", "forcefully", "强行", "银行存款的条款"),
        ("gd_democratic", "democratic", "民主政府", "银行存款的条款"), ("gd_fastest", "fastest", "最快", "相对下降"),
        ("gd_westeurope", "little doubt", "少有疑问", "按世界的标准"), ("gd_controversy", "controversy", "有争议", "是否真比西欧富"),
        ("gd_notinexplicable", "not", "不是无法解释的", "令人意外"), ("gd_vulnerable", "particularly", "特别", "经不起经济冲击"),
        ("cg_wage70", "substantially less", "小得多", "芝加哥的实际工资"), ("cg_educated", "much less", "少得多", "进入布宜诺斯艾利斯的成年人"),
        ("cg_migrants", "much better", "好得多", "从乡村进城"), ("cg_german", "relatively well educated", "教育较好", "德国移民"), ("cg_more", "more than", "多于全部", "取 14.5"),
        ("cg_proxy", "nothing", "说明不了", "这个关系本身"), ("cg_third", "less than one-third", "不到三分之一", "个人层面"),
        ("cg_manuf", "than a quarter", "至多", "制造业的比重"), ("cg_politics07", "more than half", "一半以上", "政治的不稳定"),
        ("cg_controls", "very small", "很小", "控制了入学率以后"), ("cg_politics", "insignificant", "不显著", "控制了入学率以后"),
        ("cg_natres", "far more dependent", "更依赖", "资源价格暴跌"), ("ta_hazard", "cannot hazard", "给不出来", "精确的答案"),
        ("ta_unusual", "unusual", "很不寻常", "Hall 与 Jones 用的那一年"), ("ta_underused", "underutilization", "闲置", "装好的资本"),
        ("ta_slump", "depressed", "低迷", "1988—1990 年"), ("ta_wedge", "considerable", "相当大", "投资楔子"),
        ("ta_crashes", "undoubtedly", "无疑", "阿根廷的历史上"), ("ta_mpkeq", "higher equilibrium MPK", "更高", "均衡的"),
        ("ta_imposed", "imposed from abroad", "被外面逼着", "世界退回自给自足"), ("ta_reinforced", "reinforced", "更紧", "自己的政策"),
        ("ta_llach", "lagged", "落后于", "Llach 的研究"), ("ta_canada", "more than Cameroon", "而不像喀麦隆", "更像加拿大"),
        ("ta_decent", "decent", "像样", "有像样的学校"), ("gd_complement", "complement", "互相补充", "四类常常"),
        ("gd_order", "only an attempt", "只是为了", "这种分类"), ("hc_first", "por primera vez", "第一次", "2010 年以来"),
        ("cp_gap", "superior al", "超过", "平行市场汇率之差"), ("ta_trade80", "or more", "以上", "进出口加起来"),
        ("ta_trade20", "below", "以下", "降到 20"), ("gd_prosperous", "quite prosperous", "相当富裕", "按世界的标准"),
        ("ta_poorly", "some of these theories", "有些", "深层决定因素"), ("cp_gap", "superior al", "以上", "是官方的"))


def hedges(F, Y, Q):
    sentences = re.split(r"(?<=[。？！])|\n", tex_text())
    bad = []
    for rid, en, zh, anchor in HEDGES + KEPT:
        has(rid, en)
        hits = [s for s in sentences if anchor in s]
        if not hits:
            bad.append((rid, anchor, "no sentence"))
        bad += [(rid, zh, s) for s in hits if zh not in s]
    for b in bad:
        print("   ", b)
    assert not bad, f"{len(bad)} hedges or words lost"
    print(f"ok {len(HEDGES)} hedges and {len(KEPT)} other words of the sources kept")


def headings(F, Y, Q):
    for s in ("三条长弧", "日本：从英镑债到本币债", "阿根廷：借外币的两百年", "中国：管住资本的七十年", "三国放在一起",
              "哪些道理站得住", "争论：阿根廷为什么掉队", "今天还剩什么"):
        say(f"\\section{{{s}}}")
    # the spans the headings name (本书的概括)
    assert 2026 - 1816 > 200 and 70 <= 2026 - 1949 < 80
    assert "日本 1899 年改用英镑发债" in chapter("ch24_periphery")                  # 英镑债


# ---------------------------------------------------------------------------------------------------
# 5. The figures (figsrc/fig_ch83.py imports these)
@lru_cache(maxsize=None)
def rel_figure() -> dict:
    r = rel()
    return {"years": r.index.to_numpy(), "JPN": r["JPN"].to_numpy(), "ARG": r["ARG"].to_numpy(), "CHN": r["CHN"].to_numpy(),
            "passed": (passed("JPN", "ARG"), passed("CHN", "ARG")), "chn_dots": r["CHN"].loc[:1949].dropna()}


@lru_cache(maxsize=None)
def arg_figure_data() -> dict:
    k = cpi()
    yoy, mom = k["yoy"].dropna(), k["mom"].dropna()
    return {"yoy": yoy, "mom": mom, "events": ("2023-12", "2025-04")}


def figures_data() -> None:
    d = rel_figure()
    assert len(d["years"]) == 153 and 0 < min(x for x in d["CHN"] if x == x) and max(d["JPN"]) < 90
    assert len(d["chn_dots"]) == 16
    a = arg_figure_data()
    assert len(a["yoy"]) == 108 and len(a["mom"]) == 119 and a["yoy"].max() < 300 and a["mom"].max() < 30
    assert a["mom"].min() > -1
    print(f"ok the data of the figures: {len(d['years'])} years of 1870-2022, {len(a['mom'])} months of 2017-2026")


# ---------------------------------------------------------------------------------------------------
# 6. The book
# what other chapters tell: (words of this chapter, chapter where it is told, words there)
EVENTS = [(GUIDE, "ch82_assetprices", GUIDE),
          ("高桥是清（1854—1936）", "ch30_alternatives", "高桥是清（1854—1936）"),
          ("毛泽东（1893—1976）", "ch43_planned", "毛泽东（1893—1976）"),
          ("易纲（1958 年生）", "ch72_chinacredit", "易纲（1958 年生）"),
          ("股权溢价之谜", "ch82_assetprices", "\\textbf{股权溢价之谜}（equity premium puzzle）"),
          ("货币局是最硬的一种钉住", "ch61_emcrises", "货币局是最硬的一种钉住"),
          (NEXT, "ch84_outlook", "\\guidequestion{" + NEXT)]
# the chapters this chapter names, with their files
LATER = {"ch:japanbubble": "ch58_japanbubble", "ch:hyperinflation": "ch52_hyperinflation",
         "ch:chinacredit": "ch72_chinacredit", "ch:intro": "ch01_intro", "ch:datareliability": "ch81_datareliability",
         "ch:periphery": "ch24_periphery", "ch:alternatives": "ch30_alternatives", "ch:reconstruction": "ch35_reconstruction",
         "ch:eastasia": "ch42_eastasia", "ch:abenomics": "ch67_abenomics", "ch:fiscaldominance": "ch75_fiscaldominance",
         "ch:say": "ch20_say", "ch:depressionworld": "ch29_depressionworld", "ch:ratex": "ch48_ratex",
         "ch:latamdebt": "ch51_latamdebt", "ch:emcrises": "ch61_emcrises", "ch:planned": "ch43_planned",
         "ch:transition": "ch59_transition", "ch:demography": "ch79_demography", "ch:external": "ch05_external",
         "ch:assetprices": "ch82_assetprices"}
# the chapters that point here
POINTERS = ("ch01_intro", "ch72_chinacredit", "parts")
# the persons of this chapter with their dates: their first mention (as a person) gives them
PERSONS = (("高桥是清", "高桥是清（1854—1936）"), ("毛泽东", "毛泽东（1893—1976）"), ("易纲", "易纲（1958 年生）"))


def book(F, Q):
    """Life dates and what other chapters tell."""
    t = tex_text()
    for here, ch, there_ in EVENTS:
        assert here in t, here
        assert there_ in chapter(ch), (ch, there_)
    assert chapter("ch82_assetprices").rstrip().endswith(GUIDE)
    named = set(re.findall(r"\\chref\{(ch:[^}]+)\}", t)) | set(re.findall(r"\\nameref\{(ch:[^}]+)\}", t))
    assert named == set(LATER), sorted(named ^ set(LATER))
    for label, ch in LATER.items():
        assert f"\\label{{{label}}}" in (ROOT / "zh" / f"{ch}.tex").read_text(encoding="utf-8"), (label, ch)
    for ch in POINTERS:
        assert re.search(r"\\(?:chref|ref|nameref)\{ch:longarcs\}", chapter(ch)), ch
    # the persons are first named in the narrative: the headings and the 史料说明 (a note on the sources) are left out
    body = t[t.index("\\end{chapterguide}"):]
    body = re.sub(r"\\begin\{deeper\}\[史料说明\].*?\\end\{deeper\}", "", body, flags=re.DOTALL)
    body = re.sub(r"\\(?:sub)*section\{[^}]*\}", lambda m_: " " * len(m_.group(0)), body)
    for name, words in PERSONS:
        assert body.count(words) == 1, name
        assert body.index(name) == body.index(words), name             # the first mention gives the dates
    # the Latin-script authors carry no dates
    for name in ("Taylor", "Campante", "Glaeser", "Di Tella", "Llach", "Hall", "Jones", "Rietz", "Barro", "Mehra",
                 "Prescott", "Okina", "Reinhart", "Rogoff", "Bolt", "van Zanden", "Wu", "Dollar", "Berlinski",
                 "Estevadeordal", "Maddison"):
        assert name in t, name
        assert not re.search(re.escape(name) + r"（[^）]*(?:年生|\d{4}—\d{4}|生卒年)", t), name
    print(f"ok {len(EVENTS)} statements of other chapters, {len(LATER)} other chapters named, {len(POINTERS)} chapters "
          f"point here, {len(PERSONS)} persons first named with their dates")


# the bibliography item of each document of the snapshots
ITEM_OF = {"taylor18_83": "taylor2018", "cg18_83": "cg2018", "gdl18_83": "gdl2018", "hac2024_83": "arghac2025",
           "cepo25_83": "argcepo2025", "bcrapage_83": "bcra2026", "bcra3500_83": "bcra2026", "indecpol_83": "indec2026"}
DATA_OF = {"longarcs83_cpi": "indec2026"}
# the works of other chapters' blocks this chapter cites, with what this chapter uses of them
OTHERS = {k: "第 83 章" for k in ("mpd2023", "boltvanzanden2020", "shizume2009", "ndl2026", "mof2010", "okina2001",
                                  "boj2026ff", "bis2026", "reinhart2008tid", "frb1931", "bcra2025", "bcra1981", "wdi51",
                                  "boughton2012", "ley23928", "bis2002", "brief2015", "unwpp2024", "barro2006")}
OWN = set(ITEM_OF.values()) | set(DATA_OF.values()) | {"mpd83src"}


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


def pages(src: str, which: int, pat: str = r"p\. (-?\d+) \(PDF p\. (\d+)\)") -> list[int]:
    """The printed (which=1) or PDF (which=2) pages of the rows of a PDF."""
    ps = []
    for r in _own().itertuples():
        if r.file != src:
            continue
        m_ = re.fullmatch(pat, r.juan)
        if m_:
            ps.append(int(m_.group(which)))
    return ps


def unnumbered(src: str) -> list[int]:
    return [int(m_.group(1)) for r in _own().itertuples() if r.file == src
            for m_ in [re.fullmatch(r"unnumbered \(PDF p\. (\d+)\)", r.juan)] if m_]


def page_list(src: str) -> str:
    """What the bibliography says of the pages of a document."""
    front = unnumbered(src)
    head = f"不编页码的 PDF 第 {runs(front)} 页与" if front else ""
    printed, pdf = pages(src, 1), pages(src, 2)
    off = OFFSETS[src]
    if off == 0:
        return f"{head}第 {runs(printed)} 页（印刷页码与 PDF 页码相同）"
    return f"{head}第 {runs(printed)} 页（PDF 第 {runs(pdf)} 页；印刷页码 = PDF 页码 {'+' if off >= 0 else '−'} {abs(off)}）"


@lru_cache(maxsize=None)
def block() -> tuple[str, dict[str, str], dict[str, str]]:
    """The bibliography block of Chapter 83, its items and all items of the bibliography."""
    bib = (ROOT / "references_zh.tex").read_text(encoding="utf-8")
    start = bib.index("% ---- 第 83 章")
    following = re.search(r"^% ---- 第 \d+ 章", bib[start + 1:], re.MULTILINE)
    end = start + 1 + following.start() if following else bib.index("\\end{thebibliography}")
    text = bib[start:end]
    assert bib.index("% ---- 第 82 章") < start
    items = {m_.group(1): m_.group(2) for m_ in re.finditer(r"\\bibitem\{([^}]+)\}(.*)", text)}
    allitems = {m_.group(1): m_.group(2) for m_ in re.finditer(r"\\bibitem\{([^}]+)\}(.*)", bib)}
    keys = re.findall(r"\\bibitem\{([^}]+)\}", bib)
    assert len(keys) == len(set(keys)), "a key is used twice"
    for k, body in items.items():
        assert not re.search(r"(?<!\\)%", body), k                     # a % in a URL must be written \%
        assert body.count("（") == body.count("）") and body.count("{") == body.count("}"), k
    return text, items, allitems


def unescape(s: str) -> str:
    return re.sub(r"\\([$%&_#~])", r"\1", re.sub(r"\\url\{([^}]*)\}", r"\1", s)).replace("--", "-")


def witnesses(F, Q):
    """The licences and the bibliography block of the chapter."""
    m = meta()
    lic = m["license"]
    for words in ("Creative Commons Attribution 4.0 International licence", "Creative Commons Atribución 4.0 Internacional",
                  "Todos los derechos reservados", "the workbook is not committed and no series of it is reproduced",
                  "the workbook's document properties (which name a person) are not read or copied",
                  "reproduction allowed with attribution"):
        assert words in lic, words
    assert "@" not in str(m) and "4348" not in str(m)
    for words in ("each PDF quotation was found on the one PDF page its juan column gives",
                  "the value column writes the decimal with a point", "are checked against the workbook"):
        assert words in m["notes"], words
    text, items, allitems = block()
    assert FETCH in unescape(text) and MADDISON_FETCH in unescape(text)
    for name in ("longarcs83\\_facts", "longarcs83\\_cpi", "maddison2023\\_longarcs"):
        assert name in text, name
    assert f"共 {len(items)} 条" in text
    assert set(items) == OWN, sorted(set(items) ^ OWN)
    for key in OWN - {"mpd83src", "bcra2026"}:
        assert "正文里的中文是本书的翻译" in items[key], key
    for key in ("taylor2018", "cg2018", "gdl2018"):
        assert "只短引，其余转述" in items[key] and "CC BY 4.0" in items[key] and "所属机构不引" in items[key], key
    for key in ("arghac2025", "argcepo2025"):
        assert "知识共享署名 4.0 国际许可（CC BY 4.0）" in items[key], key
    assert "保留一切权利（Todos los derechos reservados）" in items["bcra2026"] and "不提交工作簿" in items["bcra2026"]
    assert "本书的改动" in items["indec2026"] and "注明原始来源并说明改动" in items["indec2026"]
    # every document is named by its URL and SHA-256
    for key, s in m["sources"].items():
        body = allitems[ITEM_OF[key]]
        assert unescape(s["url"]) in unescape(body), key
        assert s["sha256"] in body, key
    for name, item in DATA_OF.items():
        for key, s in load_snapshot(name)[1]["documents"].items():
            body = allitems[item]
            assert unescape(s["url"]) in unescape(body), key
            assert s["sha256"] in body, key
    # the original sources of Maddison's series, as the snapshot lists them
    mm = load_snapshot("maddison2023_longarcs")[1]
    for c, srcs in mm["sources_by_country"].items():
        for s in srcs:
            assert unescape(s)[:60] in unescape(items["mpd83src"]), c
    assert unescape(mm["sources_all"][0])[:60] in unescape(items["mpd83src"])
    assert mm["url"] in items["mpd83src"]
    # the pages of each PDF, as the snapshot's rows have them
    for src in OFFSETS:
        want = page_list(src)
        assert want in allitems[ITEM_OF[src]], (src, want)
    # the other chapters' items say what this chapter uses
    for item, words in OTHERS.items():
        assert words in allitems[item], item
    assert "mpd83src" in allitems["mpd2023"]
    cited = {k.strip() for c in re.findall(r"\\cite\{([^}]+)\}", tex_text()) for k in c.split(",")}
    assert cited <= set(allitems), sorted(cited - set(allitems))
    own = set(items)
    others = cited - own
    assert others == set(OTHERS), sorted(others ^ set(OTHERS))
    assert own <= cited, sorted(own - cited)
    print(f"ok {len(cited)} works cited, {len(items)} in the bibliography block of Chapter 83")


MARKERS = {"本书的解读": 25, "本书的计算": 33, "本书的概括": 17, "本书的解释": 4, "本书的设定": 1, "本书的推算": 1}
KEY_TERMS = (("对数点", "log points"), ("投资楔子", "investment wedge"), ("深层决定因素", "deep determinants"))


def counts() -> None:
    """The editor's limits: “不能” at most about ten; the forbidden words; the debate left open; the boxes."""
    t = tex_text()
    main_ = re.sub(r"\\begin\{deeper\}\[史料说明\].*?\\end\{deeper\}", "", t, flags=re.DOTALL)
    n = t.count("不能")
    print(f"ok “不能” {n} times")
    assert n <= 10, n
    for words in ("没能取得", "没有取得", "没有读到", "没有读", "无法访问", "只读到", "查不到", "没有查到", "没有查清"):
        assert words not in main_, words                                      # only in the 史料说明
    for bad in ("这一节回答", "不是因为", "详见", "\\textsc", "\\underline", "\\clearpage", "值得注意", "如前所述"):
        assert bad not in t, bad
    assert not re.search(r"(?<![意看])见\\(?:chref|secref|figref|tabref|exref|eqref)", t)
    assert "图~\\ref" not in t                                   # figures by \figref
    # pointers to other chapters only as "X 是\chref{…}的题目", "\chref{…}讲过" or "\chref{…}的…"
    for m_ in re.finditer(r"\\chref\{[^}]+\}", main_):
        after = main_[m_.end():m_.end() + 8]
        before = main_[max(0, m_.start() - 12):m_.start()]
        ok = (after.startswith("讲过") or after.startswith("的") or after.startswith("\\enspace") or after.startswith("）")
              or after.startswith("，本书") or "是" in before[-2:])
        assert ok, main_[max(0, m_.start() - 20):m_.end() + 12]
    for box in re.findall(r"\\begin\{compare\}.*?\\end\{compare\}", t, flags=re.DOTALL):
        assert "\\chref" not in box, box[:60]
    # documents are not the subjects of sentences: the author is named
    for bad in ("报告说", "演讲说", "演说说", "论文说", "书里说", "表说", "表注说", "注说", "网页说", "备忘录说", "新闻稿说",
                "记录说", "讲话说", "摘要说", "讲稿说", "综述说", "文档说", "工作簿说", "脚注说", "手册说", "声明说",
                "信说", "评述说", "公报说", "序言说", "法令说", "决定说", "通知说", "文章说", "统计说", "计划说",
                "数据显示", "调查显示", "正文说", "演讲里写", "条约说", "年报说", "报告提出", "法令要求", "报告用",
                "幻灯片说", "证词说", "数据就是", "方案说", "调查说", "指引说", "专栏说", "工作论文说", "纪要说",
                "检讨说", "问答说", "图注说", "回应说", "评论说明", "表里说", "记者会说", "模型显示", "博客说",
                "工作簿给", "论文估计", "图显示", "统计量表明", "公告说", "文件说", "解读说", "附注说", "报道说",
                "摘要显示", "报告显示", "框架说", "回顾说", "意见说", "结论说", "页面说", "简报说", "附件说",
                "前言说", "短文说", "序列显示", "公告也提到", "公告只说", "的图用的是 Maddison", "预测显示", "研究显示", "研究表明", "模型表明", "模型证实", "回归显示",
                "结果显示", "文章的结论是", "档案显示", "简报的教训", "季度评论说", "附录说", "导言说", "专刊说"):
        assert bad not in t, bad
    for bad in ("的一方可以说", "一方可以回应", "可以这样回应"):
        assert bad not in t, bad
    frame = re.compile(r"按[^，。；“”]{0,40}?的(?:说法|转述|解释|估计|叙述|描述|判断|概括|统计|数|记录|计算|整理|表|指数|数据库|定义|分类|综述|数据|区分|说明|模型|汇率|大事记|写法|口径|年表|设定|参数|预计|序列|工作簿|审计|数字|规定|名单|分法|框架|回顾|年报|解读|汇总|估算|问答|进展报告|白皮书|看法|讲稿|新闻稿|报告|列举|档案|基准|预测|日度数据|结果|月平均|研究)")
    for s in re.split(r"(?<=[。？！])|\n", main_):
        assert len(frame.findall(s)) <= 1, s
    # the debate is left open, each side with its own reply
    part = main_[main_.index("\\section{争论"):main_.index("\\section{今天还剩什么}")]
    assert re.search(r"至今没有定论。\s*$", part.rstrip()), part[-120:]
    assert "两方各有回应" in part and "在同一篇论文里也检验了" in part and "Taylor 在同一篇论文里也说" in part
    assert "一方主张" in part and "另一方主张" in part and "已经" not in part
    for words, k in MARKERS.items():
        assert t.count(words) == k, (words, t.count(words))
    for s in re.split(r"(?<=[。？！])|\n", main_):
        if s.startswith("\\guideprereq{"):
            continue
        if s.startswith("\\cmprow{"):
            assert all(cell.count("；") <= 1 for cell in s.split("}{")), s
            continue
        assert s.count("；") <= 1, s
    assert t.count("\\begin{compare}") == 2 and t.count("\\begin{case}") == 1 and t.count("\\begin{pitfall}") == 0
    assert t.count("\\cmpsum{") == 2
    raw = TEX.read_text(encoding="utf-8")
    assert len(re.findall(r"\\end\{compare\}\n% 据: ", raw)) == 2 and len(re.findall(r"\\end\{case\}\n", raw)) == 1
    # the compare boxes come after the terms and facts they use
    assert t.index("《兑换法》") < t.index("\\begin{compare}{阿根廷的两次稳定}")
    assert t.index("财政之锚") < t.index("\\begin{compare}{阿根廷的两次稳定}")
    assert t.index("外币计价的只有") < t.index("\\begin{compare}{借本币与借外币}")
    assert t.count("\\begin{deeper}[史料说明]") == 1 and t.count("\\begin{deeper}") == 1
    assert t.count("\\begin{keyeq}") == 1 and t.count("\\begin{equation}") == 0 and t.count("\\begin{align}") == 0
    assert t.count("\\begin{example}") == 1 and t.count("\\fig{") == 2 and t.count("\\begin{table}") == 1
    for f in ("longarcs_rel", "longarcs_arg"):
        assert "{fig:" + f + "}" in t and "\\figref{fig:" + f + "}" in t, f
    assert "\\label{tab:longarcs-layers}" in t and "\\tabref{tab:longarcs-layers}" in t
    assert "\\label{ex:longarcs-japan}" in t
    for label in ("eq:longarcs-wedge",):
        assert f"\\label{{{label}}}" in t and t.count(f"\\eqref{{{label}}}") >= 1, label
    case = t[t.index("\\begin{case}"):t.index("\\end{case}")]
    assert "阿根廷" in case[:20]
    body = t[t.index("\\end{chapterguide}"):]
    body = re.sub(r"\\(?:sub)*section\{[^}]*\}", lambda m_: " " * len(m_.group(0)), body)
    for term, en in KEY_TERMS:
        bold = f"\\textbf{{{term}}}（{en}）"
        assert t.count(bold) == 1, bold
        assert body.index(term) == body.index(bold) + len("\\textbf{"), term
    # the colours of the captions (STYLE §7): output green with a tint, the second series AMBER, prices vermillion
    for words in ("绿色实线是日本，琥珀色虚线是阿根廷，浅绿色实线是中国", "灰色点线标出", "朱红色实线是国家统计与普查局公布的涨幅"):
        assert words in t, words
    for bad in ("蓝色", "紫色", "橙色", "红色实线"):
        assert bad not in t.replace("朱红色", ""), bad
    # units and institutions explained at their first use
    for unit, words in (("比索", "比索是阿根廷的货币。"), ("大藏大臣", "大藏大臣是主管财政的大臣。"),
                        ("平行市场", "平行市场是管制之外私下买卖美元的市场"), ("对数点", "两个数取自然对数以后的差，叫"),
                        ("国家公共部门", "国家公共部门是全国一级的政府"), ("国际元", "国际元是一种为跨国比较设计的记账单位"),
                        ("财投债", "财投债也是日本政府发行的债券。"), ("奥斯特拉尔", "推出新货币奥斯特拉尔")):
        assert words in t and t.index(words) <= t.index(unit) + 300, unit
    print("ok " + "，".join(f"{w_} {t.count(w_)}" for w_ in MARKERS))


def main() -> None:
    df = _rows()
    F, Y, Q = facts(), years(), quotes()
    check_readings(df)
    check_text()
    for part in (guide, opening, arcs, japan, argentina, case_arg, arg_figure, compare_arg, china, compare_section,
                 theories, example, debate, sources_box, legacy, takeaways, selfcheck, answers, ending, headings,
                 wordnums, hedges):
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
