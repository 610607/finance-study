"""Chapter 77 (数字货币：加密资产、稳定币与央行数字货币): every number and every quotation in zh/ch77_digitalmoney.tex.

    python3 checks/check_ch77.py

Inputs:
  digitalmoney77_facts  quotations of the chapter's sources with their page: eleven Financial Stability Reports of the
                        Federal Reserve (November 2021 to November 2026) and the joint statement of the Treasury, the
                        Federal Reserve and the FDIC of 12 March 2023; the BIS Annual Economic Reports 2018 (chapter
                        V), 2022 (chapter III) and 2025 (chapter III), BIS Bulletin no 69 (Auer et al., 2023) and BIS
                        Papers no 159 (Illes, Kosse and Wierts, 2025); Nakamoto's white paper; the GENIUS Act
                        (Public Law 119-27) and Executive Order 14178; the Treasury's statement of 18 July 2025,
                        Bessent's remarks of 12 November 2025 and his biography page; Lane's speech of 20 March 2025
                        and his curriculum vitae; the ECB's progress report on the digital euro (2 December 2026), its
                        FAQ and its technical annex (October 2025); the People's Bank of China's white paper on the
                        e-CNY (July 2021) and its China Financial Stability Report 2026; El Salvador's Ley Bitcoin as
                        reformed in 2025, its regulation, the law of the FIDEBITCOIN trust and the reform of 2025, and
                        two releases of the Banco Central de Reserva; Adedipe's paper on the eNaira (Central Bank of
                        Nigeria, Economic and Financial Review, December 2022); the Library of Congress's records of
                        Bukele and Gruenberg.
                        data/fetch/digitalmoney77.py fetches the documents and checks each quotation (a PDF's on its
                        page)
  zh/...                the statements of other chapters that this chapter repeats (EVENTS, told()); the chapters
                        that point here (POINTERS)

This script

1. reads the numbers of every row of digitalmoney77_facts from its quotation by the rules of READINGS (or every
   figure, ALL) and compares them with the value column;
2. checks that the text quotes nothing word for word (no “…”);
3. checks each number of the text with said(): the phrase is in the text and each number is the value of a row, a
   number another chapter prints or a result of the book's examples; every Arabic number of the text must lie in a
   phrase said() read (coverage()); every chain a = b of plain arithmetic in the text's math holds (arithmetic());
4. checks the two examples (the discount of USDC; the holding limit of the digital euro), the data of the figure
   (figsrc/fig_ch77.py imports them from here), the weekdays and the dates, the life dates, what other chapters tell,
   the licences and the bibliography block;
5. lists the rows no "% 据:" anchor of the text names (common.anchors).

Set CH77_TEX to a scratch copy of the chapter to run the checks on it (mutation tests).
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

TEX = Path(os.environ.get("CH77_TEX", ROOT / "zh" / "ch77_digitalmoney.tex"))   # a scratch copy for mutation tests
GUIDE = "比特币、稳定币和央行数字货币，分别挑战了货币的哪一种职能？"          # Chapter 76's last words
NEXT = "全球分工倒退时，通胀与增长会怎样？"                                     # Chapter 78's guide question
FETCH = "data/fetch/digitalmoney77.py"
SNAP = "digitalmoney77_facts"
MONTHS = {"January": 1, "February": 2, "March": 3, "April": 4, "May": 5, "June": 6, "July": 7, "August": 8,
          "September": 9, "October": 10, "November": 11, "December": 12,
          "enero": 1, "junio": 6, "agosto": 8, "septiembre": 9, "noviembre": 11}
# the Spanish decrees write some numbers in words
WORDS = {"ocho": 8, "veintisiete": 27, "treinta y un": 31, "setenta": 70, "noventa": 90}


# ---------------------------------------------------------------------------------------------------
# Loaders
@lru_cache(maxsize=None)
def _rows() -> pd.DataFrame:
    """The rows of digitalmoney77_facts."""
    df, m = load_snapshot(SNAP, dtype=str, keep_default_na=False)
    assert m["used_in"] == [77] and m["fetch"] == FETCH and m["retrieved"] == "2026-12-17"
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


def word(rid: str, name: str) -> int:
    """The number the quotation of row rid writes in Spanish words."""
    has(rid, name)
    return WORDS[name]


@lru_cache(maxsize=None)
def _notes() -> dict[str, str]:
    return {r.id: r.note for r in _rows().itertuples()}


def note(rid: str) -> str:
    return _notes()[rid]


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


def weekday(y: float, m: int, d: float, name: str, rid: str) -> None:
    """The day is the weekday the row names (Monday ... Sunday)."""
    has(rid, name)
    days = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
    assert days[dt.date(int(y), m, int(d)).weekday()] == name, (y, m, d, name)


# ---------------------------------------------------------------------------------------------------
# 1. Readings of the quotations
FIGURES = re.compile(r"((?<![\w)%.,])[-−])?(\d[\d,]*(?:\.\d+)?|\.\d+)")


def figure(s: str) -> float:
    """'7,170', '.27', '-0.4', '−0.75' and full-width digits."""
    return float(unicodedata.normalize("NFKC", s).replace(",", "").replace("−", "-"))


HOW = {"num": figure}
# id -> [(phrase, how)], in order. A phrase 'context|word' is searched from the end of the previous match and read from
# `word`. No row needs one: every row reads all the figures its quotation prints.
READINGS: dict[str, list[tuple[str, str]]] = {}


@lru_cache(maxsize=None)
def ALL() -> tuple[str, ...]:
    """The rows that read every figure they print: the rows with values that READINGS does not name."""
    return tuple(r.id for r in _own().itertuples() if r.value and r.id not in READINGS)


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


N_QUOTED = 111
# printed page = PDF page + offset
FSR = ("fsr2111_77", "fsr2205_77", "fsr2211_77", "fsr2305_77", "fsr2310_77", "fsr2404_77", "fsr2411_77", "fsr2504_77",
       "fsr2511_77", "fsr2605_77", "fsr2611_77")
OFFSETS = {"fsr2111_77": -6, "fsr2205_77": -12, "fsr2211_77": -10, **{k: -8 for k in FSR[3:]}, "bb69_77": -2,
           "bp159_77": -2, "nak_77": 0, "deannex_77": 0, "eo14178_77": 8646, "ecnywp_77": -1, "pbcfsr26_77": -8,
           "cbnenaira_77": 170}
STAT = {"genius_77": 418}                       # the public law: 139 Stat. = PDF page + 418
WEB = ("js230312_77", "aer18_77", "aer22_77", "aer25_77", "sb0197_77", "sb0314_77", "bessentbio_77", "lane_77",
       "lanecv_77", "depro_77", "defaq_77", "svref_77", "bcr2211_77", "bcr2312_77")
RECORDS = ("loc_bukele77", "loc_gruenberg77")
# the decrees of El Salvador print no page numbers; the unnumbered front pages of the other PDFs
NO_PAGES = ("svlaw_77", "sv27_77", "sv137_77")
UNNUMBERED = {("bb69_77", 1), ("bb69_77", 2), ("ecnywp_77", 1)}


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
                    "Press and Public", "Avenue", "Boulevard", "Street", "MD/CEO", "Consult", "PROD", "VerDate",
                    "Jkt", "b. Apr", "New York, N.Y.", "married", "children", "wife"):
            assert bad not in r.quote, (r.id, bad)                       # no contact, affiliation or printing line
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
    assert set(OFFSETS) | set(STAT) | set(WEB) | set(RECORDS) | set(NO_PAGES) == set(src)
    assert all(s.get("user_agent") == "curl/8.5.0" and s["retrieved"] == "2026-12-17" for s in src.values())
    assert src["pbcfsr26_77"].get("columns") == [595, 808] and all(
        not s.get("columns") for k, s in src.items() if k != "pbcfsr26_77")    # only the report is read by columns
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
        u = re.fullmatch(r"unnumbered \(PDF p\. (\d+)\)", r.juan)
        if u:
            assert r.file in NO_PAGES or (r.file, int(u.group(1))) in UNNUMBERED, (r.id, r.juan)
            continue
        assert r.file not in NO_PAGES, r.id
        s = re.fullmatch(r"139 Stat\. (\d+) \(PDF p\. (\d+)\)", r.juan)
        if s:
            assert r.file in STAT and int(s.group(1)) == int(s.group(2)) + STAT[r.file], (r.id, r.juan)
            continue
        g = re.fullmatch(r"p\. (-?\d+) \(PDF p\. (\d+)\)", r.juan)
        assert g, (r.id, r.juan)
        printed, pdf = int(g.group(1)), int(g.group(2))
        assert printed == pdf + OFFSETS[r.file], (r.id, r.juan)
        assert not any(f == r.file and pdf <= p_ for f, p_ in UNNUMBERED), r.id    # past the unnumbered front pages
    # the versions
    pubs = ("November 2021", "May 2022", "November 2022", "May 2023", "October 2023", "April 2024", "November 2024",
            "April 2025", "November 2025", "May 2026", "November 2026")
    for key, p_ in zip(FSR, pubs):
        assert f"Financial Stability Report, {p_} (PDF" in version(key), key
    for key, words in (("js230312_77", "'Joint Statement by Treasury, Federal Reserve, and FDIC', March 12, 2023"),
                       ("aer18_77", "Annual Economic Report 2018, chapter V, 'Cryptocurrencies: looking beyond the hype'"),
                       ("aer22_77", "Annual Economic Report 2022, chapter III, 'The future monetary system'"),
                       ("aer25_77", "Annual Economic Report 2025, chapter III"),
                       ("bb69_77", "Raphael Auer, Giulio Cornelli, Sebastian Doerr, Jon Frost and Leonardo Gambacorta"),
                       ("bb69_77", "BIS Bulletin no 69, 20 February 2023"),
                       ("bb69_77", "the cover and the editor's page unnumbered, then printed page = PDF page - 2"),
                       ("bp159_77", "Anamaria Illes, Anneke Kosse and Peter Wierts"),
                       ("bp159_77", "results of the 2024 BIS survey on central bank digital currencies and crypto"),
                       ("bp159_77", "BIS Papers no 159, 2025"),
                       ("nak_77", "'Bitcoin: A Peer-to-Peer Electronic Cash System'"),
                       ("nak_77", "printed page = PDF page; the copy on bitcoin.org"),
                       ("genius_77", "Public Law 119-27"), ("genius_77", "approved July 18, 2025"),
                       ("eo14178_77", "'Strengthening American Leadership in Digital Financial Technology'"),
                       ("eo14178_77", "printed page = PDF page + 8646"),
                       ("sb0197_77", "on Enactment of the GENIUS Act', July 18, 2025"),
                       ("sb0314_77", "before the Treasury Market Conference', November 12, 2025"),
                       ("bessentbio_77", "officials: Scott Bessent (biography page)"),
                       ("lane_77", "'The digital euro: maintaining the autonomy of the monetary system', speech, 20 March 2025"),
                       ("lanecv_77", "curriculum vitae of Philip R. Lane"),
                       ("depro_77", "'Progress on the digital euro', progress report, 2 December 2026"),
                       ("defaq_77", "'Digital euro: frequently asked questions'"),
                       ("deannex_77", "'Technical annex on the financial stability impact of the digital euro', October 2025"),
                       ("ecnywp_77", "《中国数字人民币的研发进展白皮书》，2021 年 7 月"),
                       ("pbcfsr26_77", "《中国金融稳定报告 2026》"), ("pbcfsr26_77", "印刷页码 = PDF 页码 - 8"),
                       ("svlaw_77", "Decreto No. 57, Ley Bitcoin, 8 June 2021, text with the reforms of Decreto Legislativo No. 199 of 2025"),
                       ("sv27_77", "Decreto No. 27, Reglamento de la Ley Bitcoin, 27 August 2021"),
                       ("sv137_77", "Decreto No. 137, Ley de Creación del Fideicomiso Bitcoin (FIDEBITCOIN), 31 August 2021"),
                       ("svref_77", "Decreto Legislativo No. 199, Reformas a la Ley Bitcoin, 29 January 2025"),
                       ("bcr2211_77", "al mes de noviembre de 2022', 19 December 2022"),
                       ("bcr2312_77", "'Las remesas familiares superaron los US$8,000 millones en 2023', 26 January 2024"),
                       ("cbnenaira_77", "Economic and Financial Review, vol. 60, no. 4, December 2022, pp. 171-180"),
                       ("cbnenaira_77", "printed page = PDF page + 170"),
                       ("loc_bukele77", "'Bukele Ortez, Nayib Armando, 1981-' (no2019011480)"),
                       ("loc_gruenberg77", "'Gruenberg, Martin James, 1953-' (no2006019847)")):
        assert words in version(key), (key, words)
    print(f"ok {len(df)} rows; {len(READINGS)} read by rules, {len(ALL())} read whole")


# rows without values whose quotations print figures that are not numbers of the story (none are read)
NO_VALUES: tuple[str, ...] = ("wp_m0",)                  # the name of the aggregate M0


# ---------------------------------------------------------------------------------------------------
# 2. The quotations of the text (the chapter has none)
def tex_text() -> str:
    return "\n".join(l for l in TEX.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("%"))


def check_text() -> None:
    """The chapter's question is in the guide, ends the opening and opens the last section, and the last words are
    Chapter 78's question; the chapter quotes nothing word for word."""
    t = tex_text().rstrip()
    assert t.endswith(NEXT), "the last words are not Chapter 78's question"
    assert t.count(GUIDE) == 3 and "\\guidequestion{" + GUIDE in t and "（本书的解读）？" + GUIDE in t
    assert "\\textbf{开头的问题。}" + GUIDE in t
    assert "“" not in t and "”" not in t
    print("ok the chapter quotes nothing word for word")


# ---------------------------------------------------------------------------------------------------
# 3. Numbers: said() and the parts of the text it does not read
AMOUNT = re.compile(r"(\d[\d,]*(?:\.\d+)?)")
# what is not a number of the story: labels, citations, cross-references, the sub- and superscripts of the math, the
# name of the aggregate M0
MASKS = [re.compile(r"\\(?:label|cite|chref|secref|figref|tabref|exref|eqref|ref|nameref|url|fig)\{[^}]*\}"),
         re.compile(r"_\{[^}]*\}|_\d"),
         re.compile(r"\^\{[^}]*\}|\^\d"),
         re.compile(r"\{(?:fig|tab):[^}]*\}"),
         re.compile(r"(?<![A-Za-z])M0(?![\d.])")]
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


N_CHAINS = 6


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
def usdc() -> dict[str, float]:
    """The example of USDC: the share s of the reserves held at SVB (per cent) and the value v (per cent of a dollar)
    of a coin if those reserves were lost (theta = 0) by the key equation v = 1 - s (1 - theta)."""
    F = facts()
    size, at_svb = F["usdc_31"]
    s = 100 * at_svb / size
    return {"size": size, "svb": at_svb, "s": s, "v": 100 - round(s, 1), "v_exact": 100 * (1 - at_svb / size)}


def example_usdc(F) -> None:
    x = usdc()
    has("usdc_31", "$31 billion stablecoin USD Coin", "$3.3 billion in dollar reserves held at SVB")
    said("2023 年 3 月，USDC 的规模是 310 亿美元，存在 SVB 的储备是 33 亿美元", F["usdc_mar10"][1], month("usdc_mar10", "March"),
         10 * x["size"], 10 * x["svb"])
    said("（1）按式~\\eqref{eq:digitalmoney-value}，$s$约是多少？（2）SVB 的存款若全部损失，每枚 USDC 值多少？", 1, 2)
    said("（3）市场上的最低价 87 美分，与（2）相比如何？", 3, F["usdc_87"][1], 2)
    said("（1）$s\\approx3.3/31\\approx10.6\\%$（本书的计算）", 1, x["svb"], x["size"], x["s"])
    said("（2）$\\theta=0$时，$v=1-10.6\\%=89.4\\%$，每枚约值 89 美分（本书的计算）", 2, 0, 1, x["s"], x["v"], x["v_exact"])
    assert x["v_exact"] > F["usdc_87"][1]                                 # the market price was below even v
    said("（3）87 美分比 89 美分还低，比 SVB 的存款全部损失的情形还差（本书的推导）", 3, F["usdc_87"][1], x["v_exact"])
    said("3 月 12 日存款得到全额保护，相当于$\\theta=1$，价格回到了 1 美元附近", month("js_date", "March"), F["js_date"][0], 1,
         F["usdc_stab"][0])
    has("js_svb", "fully protects all depositors"), has("usdc_stab", "stabilized near $1")
    # the key equation
    say("v=(1-s)+s\\,\\theta=1-s\\,(1-\\theta) .")
    said("v=(1-s)+s\\,\\theta=1-s\\,(1-\\theta) .", 1, 1, 1)
    said("$\\theta=1$时储备全部收回，$v=1$；$\\theta=0$时那部分全部损失，$v=1-s$（本书的推导）", 1, 1, 0, 1)
    for s_, th in ((0.1, 0.0), (0.1, 1.0), (0.3, 0.4)):
        assert abs(((1 - s_) + s_ * th) - (1 - s_ * (1 - th))) < 1e-12
    said("存款保险与政府的担保，作用就是把$\\theta$提到 1（本书的解读）", 1)
    print(f"ok USDC: s {x['s']:.2f}%, v {x['v_exact']:.2f} cents against the low of {F['usdc_87'][1]:.0f}")


def limit() -> dict[str, float]:
    """The example of the holding limit: the outflows (100 million euros, 亿) at the limits of 500 and 3,000 euros, the
    retail overnight deposits they imply (亿) and the ratio of the outflows."""
    a = facts()["ann_fts"]
    out500, lim500, out3000, lim3000, share = 10 * a[0], a[1], 10 * a[4], a[5], a[7]
    return {"out500": out500, "lim500": lim500, "out3000": out3000, "lim3000": lim3000, "share": share,
            "ratio_lim": lim3000 / lim500, "ratio_out": out3000 / out500, "deposits": out3000 / (share / 100)}


def example_limit(F) -> None:
    x = limit()
    c = F["ann_cyprus"]
    has("ann_fts", "€500 holding limit", "€3,000 holding limit", "total retail sight deposits")
    said("（1）上限从 500 欧元提到 3,000 欧元，上限是原来的几倍，存款外流是原来的几倍？", 1, x["lim500"], x["lim3000"])
    said("（2）6,990 亿欧元相当于零售活期存款的 8.2\\%，零售活期存款约有多少？", 2, x["out3000"], x["share"])
    said("（3）8.2\\% 与塞浦路斯 2013 年的 20.9\\% 相比如何？", 3, x["share"], c[1], c[0])
    said("（1）$3000/500=6$，$6990/1560\\approx4.48$，外流只到原来的约 4.5 倍（本书的计算）", 1, x["lim3000"], x["lim500"],
         x["ratio_lim"], x["out3000"], x["out500"], x["ratio_out"], x["ratio_out"])
    said("（2）$6990/0.082\\approx85244$亿欧元，约 8.5 万亿欧元（本书的计算）", 2, x["out3000"], x["share"] / 100,
         x["deposits"], x["deposits"] / 1e4)
    assert x["share"] < c[0] / 2
    said("（3）$8.2<20.9/2$，不到塞浦路斯那次的一半（本书的计算）", 3, x["share"], c[0], 2)
    said("20.9\\% 的分母是全部零售存款，比零售活期存款大，换成同一个分母，8.2\\% 只会更低（本书的推导）", c[0], x["share"])
    print(f"ok the holding limit: outflows x{x['ratio_out']:.2f} for limits x{x['ratio_lim']:.0f}, deposits "
          f"{x['deposits'] / 1e4:.2f} trillion euros")


# ---------------------------------------------------------------------------------------------------
# 5. The text, section by section
def guide(F, Y, Q):
    plan = (ROOT / "docs" / "PLAN.md").read_text(encoding="utf-8")
    assert "分析比特币（2009）的设计与价格波动" in plan and "分析萨尔瓦多 2021 年把比特币定为法定货币的实验" in plan
    said("分析比特币（2009）的设计与价格波动", F["b25_firstbtc"][0])
    said("分析萨尔瓦多 2021 年把比特币定为法定货币的实验", Y["sv_57"])


def opening(F, Y, Q):
    w = F["svb_week"]
    has("svb_week", "late in the week of March 6, 2023")
    d8 = F["svb_wed8"][0]
    weekday(w[1], 3, d8, "Wednesday", "svb_wed8")
    assert w[0] < d8 < w[0] + 7
    said("2023 年 3 月 8 日是星期三（本书的核对）", w[1], month("svb_week", "March"), d8)
    s = F["svb_silvergate"]
    has("svb_silvergate", "supervised by the Federal Reserve", "voluntarily wind down")
    said("它 2022 年末有 110 亿美元的资产", s[1], 10 * s[0])
    b = F["svb_209"]
    has("svb_209", "AFS securities portfolio"), has("svb_209", "supervised by the Federal Reserve")
    said("卖掉了 210 亿美元的可供出售证券", 10 * b[2])
    said("SVB 2022 年末有 2,090 亿美元的资产", b[1], 10 * b[0])
    f = F["svb_42"]
    weekday(w[1], 3, f[1], "Thursday", "svb_42")
    assert f[1] == d8 + 1
    said("第二天是 3 月 9 日星期四，客户在一个营业日里从 SVB 提走了 420 亿美元的存款", 3, f[1], 10 * f[0])
    has("svb_42", "single business day")
    h = F["svb_100"]
    weekday(w[1], 3, h[0], "Friday", "svb_100")
    said("3 月 10 日星期五上午，SVB 告诉监管者，当天预计还有 1,000 亿美元要提走", month("svb_100", "March"), h[0],
         10 * h[1])
    has("svb_100", "morning", "scheduled or expected"), has("svb_insolvent", "appointed the FDIC as receiver")
    assert "State of California" in note("svb_insolvent")
    said("规模 310 亿美元", 10 * F["usdc_31"][0])
    has("st_def", "relative to a national currency or another reference asset")
    said("3 月 10 日，SVB 的未保险存款大量流出的消息传开", month("usdc_mar10", "March"), F["usdc_mar10"][0])
    said("Circle 披露，它有 33 亿美元的美元储备存在 SVB", 10 * F["usdc_31"][1])
    u = F["usdc_87"]
    said("USDC 一度跌破 1 美元的目标，最低到 87 美分", u[0], u[1])
    has("usdc_87", "temporarily")
    j = F["js_date"]
    assert j[1] == w[1]
    assert dt.date(int(j[1]), 3, int(j[0])).weekday() == 6
    has("js_funding", "on Sunday")
    said("3 月 12 日是星期日（本书的核对）", month("js_date", "March"), j[0])
    has("js_who", "Secretary of the Treasury Janet L. Yellen", "Federal Reserve Board Chair Jerome H. Powell",
        "FDIC Chairman Martin J. Gruenberg")
    said("一位是财政部长耶伦（Janet L. Yellen，1946 年生）", *told("ch54_newkeynesian", "耶伦（Janet L. Yellen，1946 年生）"))
    said("一位是美联储主席鲍威尔（Jerome H. Powell，1953 年生）", *told("ch63_minsky", "鲍威尔（Jerome H. Powell，1953 年生）"))
    has("loc_gruen", "Gruenberg, Martin James"), has("loc_gruen_fdic", "Martin J. Gruenberg", "Federal Deposit Insurance Corporation")
    said("还有一位是联邦存款保险公司董事长格伦伯格（Martin J. Gruenberg，1953 年生）", F["loc_gruen"][0])
    a = F["js_access"]
    weekday(j[1], 3, a[0], "Monday", "js_access")
    assert a[0] == j[0] + 1
    said("存款人从 3 月 13 日星期一起，可以取用全部存款", month("js_access", "March"), a[0])
    has("js_signature", "Signature Bank, New York", "closed today by its state chartering authority", "systemic risk exception")
    has("js_taxpayer", "borne by the taxpayer"), has("js_share", "will not be protected")
    has("js_special", "special assessment on banks"), has("js_funding", "eligible depository institutions")
    said("USDC 的价格回到了 1 美元附近", F["usdc_stab"][0])
    has("usdc_stab", "government interventions")


def world(F, Y, Q):
    a = F["st_2111"]
    said("稳定币的总市值 2021 年 10 月约 1,300 亿美元，约为 12 个月前的五倍", a[1], month("st_2111", "October"), 10 * a[0],
         F["st_2111five"][0])
    has("st_2111", "around $130 billion"), has("st_2111five", "about fivefold")
    b = F["st_2205"]
    said("到 2022 年 3 月，超过了 1,800 亿美元", b[1], month("st_2205", "March"), 10 * b[0])
    has("st_2205", "more than $180 billion")
    said("合占总市值的 80\\% 以上", F["st_2205top3"][0])
    has("st_2205top3", "Tether, USD Coin, and Binance USD", "more than 80 percent")
    said("稳定币的价格约为 1 美元（本书的解读）", F["usdc_87"][0])
    t = F["terra_18"]
    said("2022 年 5 月，稳定币 TerraUSD 崩溃", t[1], month("terra_18", "May"))
    c = F["st_130_23"]
    assert "May 2023" in version("fsr2305_77")
    said("到 2023 年 5 月，总市值比 2022 年初少了 21\\%，只剩 1,300 亿美元", Y["st_130_23"], 5, c[1], c[0], 10 * c[2])
    has("st_130_23", "since the beginning of 2022")
    d = F["st_2411"]
    assert "November 2024" in version("fsr2411_77")
    said("2024 年 11 月初，总市值超过 1,700 亿美元，略低于 2022 年 4 月 Terra 崩溃前的高点", Y["st_2411"],
         month("st_2411", "November"), 10 * d[0], d[1], month("st_2411", "April"))
    has("st_2411", "more than $170 billion by the beginning of November", "just a notch below", "before Terra's collapse")
    e = F["st_2504"]
    said("2025 年 4 月初约 2,350 亿美元，超过了那个高点", Y["st_2504"], month("st_2504", "April"), 10 * e[0])
    has("st_2504", "By early April", "approximately $235 billion", "above the previous high observed in April 2022")
    g = F["st_2511b"]
    said("到 2025 年 10 月中旬，总市值创下新高，约 3,000 亿美元", Y["st_2511"], month("st_2511", "October"), 10 * g[0])
    has("st_2511", "In mid-October", "all-time high around")
    said("12 个月里涨了 70\\% 以上", F["st_2511g"][1], F["st_2511g"][0])
    has("st_2511g", "more than 70 percent")
    assert "May 2026" in version("fsr2605_77") and "November 2026" in version("fsr2611_77")
    said("2026 年 5 月是 3,200 亿美元，集中在最大的两家发行者", Y["st_2605"], 5, 10 * F["st_2605"][0])
    has("st_2605", "currently $320 billion"), has("st_2611two", "two largest issuers")
    said("到 2026 年 11 月，\\textbf{加密资产}（crypto-asset）的价格走低，稳定币一年里大体持平，约 3,100 亿美元",
         Y["st_2611"], 11, 10 * F["st_2611"][0])
    has("st_2611", "relatively flat", "over the past year", "lower crypto-asset prices")
    has("st_2605crypto", "mostly used to facilitate crypto-trading activities")
    p = stable_points()
    said("\\fig{dm_stable}{稳定币的总市值，美联储各期《金融稳定报告》正文里的数，2021 年 10 月至 2026 年 11 月，亿美元（蓝色）",
         p[0][0], p[0][1], p[-1][0], p[-1][1])
    said("两条灰色点线：2022 年 5 月 TerraUSD 崩溃；2025 年 7 月，美国监管稳定币的 GENIUS 法签署", t[1], 5,
         F["g_approved"][1], month("g_approved", "July"))
    said("数据：美联储《金融稳定报告》2021 年 11 月至 2026 年 11 月共 11 期", 2021, 11, 2026, 11, len(FSR))
    assert "November 2021" in version(FSR[0]) and "November 2026" in version(FSR[-1])
    said("按美联储 2026 年 11 月的说法，约 99\\% 的稳定币市值以美元计值", Y["st_2611_99"], 11, F["st_2611_99"][0])
    said("\\chref{ch:hierarchy}讲过，约 99\\% 的稳定币市值与美元挂钩", *told("ch76_hierarchy", "约 99\\% 的稳定币市值与美元挂钩"))
    said("按国际清算银行 2025 年的说法，在用不到美元的新兴市场经济体", Y["b25_ramps"])
    has("b25_ramps", "lacking access to the dollar")
    # CBDCs
    e = F["eo_date"]
    said("按美国 2025 年第 14178 号行政令的定义", e[2], e[0])
    has("eo_def", "denominated in the national unit of account", "direct liability of the central bank")
    has("bp_93", "retail CBDC, a wholesale CBDC or both")
    said("国际清算银行 2024 年调查了 93 家中央银行", 2024, F["bp_93"][0])
    assert "results of the 2024 BIS survey" in version("bp159_77")
    b = F["bp_93"]
    assert round(100 * b[2] / b[0]) == b[1]
    said("按 Illes、Kosse 与 Wierts 2025 年的汇总，91\\%（85 家）在研究零售型、批发型或两种 CBDC", Y["bp_93"], b[1], b[2])
    q = F["bp_94"]
    said("这个比例比 2023 年的 94\\% 略低", q[0], q[1])
    has("bp_94", "slightly lower"), has("bp_three", "three central banks", "The Bahamas, Jamaica and Nigeria")
    said("2024 年没有新的零售型 CBDC 推出", F["bp_nonew"][0])
    said("美国 2025 年 1 月禁止联邦机构推出 CBDC，7 月签署了监管稳定币的 GENIUS 法", e[2], month("eo_date", "January"),
         month("g_approved", "July"))
    assert F["g_approved"][1] == e[2]
    said("中国从 2026 年起把银行客户持有的数字人民币改为商业银行的负债", F["pf_2026"][0])
    said("欧元区准备 2027 年下半年试点数字欧元", F["dep_h2"][0])
    has("dep_h2", "second half of 2027")


def functions(F, Y, Q):
    say("\\chref{ch:money}讲过，货币通常被认为有三种职能：交换媒介、计价单位与价值储藏。")
    has("b18_roles", "three fundamental and complementary roles")
    said("国际清算银行 2018 年的年度经济报告有一章讲加密货币", Y["b18_roles"])
    assert "Annual Economic Report 2018, chapter V" in version("aer18_77")
    has("b18_unit", "yardstick"), has("b18_medium", "in the expectation that somebody else will do the same")
    has("b18_store", "transfer purchasing power over time")
    said("欧洲央行执行委员会委员莱恩（Philip R. Lane，1969 年生）", F["lanecv_born"][1])
    has("lane_title", "Member of the Executive Board of the ECB")
    d = F["lane_date"]
    has("lane_date", "Cork"), has("lane_three", "unit of account", "medium of exchange", "store of value")
    said("2025 年 3 月 20 日，他在爱尔兰的科克讲数字欧元", d[1], month("lane_date", "March"), d[0])
    has("lane_coord", "basic coordination problem")
    said("一条面包标价 2 欧元，比标价 10 个苹果容易得多", F["lane_bread"][0], F["lane_apples"][0])
    has("lane_bread", "€2"), has("lane_apples", "10 apples")
    has("lane_inside", "convert bank deposits into banknotes"), has("lane_cash", "outside money in the form of banknotes")
    said("按国际清算银行 2018 年的说法，好货币的本质一向是人们相信它的价值稳定", Y["b18_trust"])


def bitcoin(F, Y, Q):
    has("b18_nakamoto", "anonymous programmer (or group of programmers)")
    has("nak_abs", "without going through a financial institution"), has("nak_ttp", "double-spending")
    has("nak_need", "cryptographic proof instead of trust"), has("nak_secure", "honest nodes collectively control more CPU power")
    has("nak_noauth", "no central authority"), has("nak_gold", "gold miners"), has("nak_cpu", "CPU time and electricity")
    has("nak_inflation", "completely inflation free")
    said("比特币的协议规定最多只能有 2,100 万枚", 100 * F["b18_21m"][0])
    has("b18_21m", "no more than 21 million bitcoins")
    has("nak_privacy", "without information linking the transaction to anyone")
    said("第一枚比特币 2009 年挖出", F["b25_firstbtc"][0])
    assert F["b22_2009"][0] == F["b25_firstbtc"][0]
    said("按它 2018 年的说法，比特币挖矿的总耗电，已与瑞士这样的中等经济体相当", Y["b18_swiss"])
    has("b18_swiss", "Switzerland"), has("b18_disaster", "environmental disaster")
    g = F["b18_170"]
    said("比特币的区块链每年约增加 50 GB，当时已有约 170 GB", g[0], g[1])
    has("b18_fees", "fees soar"), has("b18_queue", "several hours"), has("b18_more", "the more cumbersome payments become")
    has("b18_elastic", "supplied elastically"), has("b18_volatile", "extremely volatile")
    b = F["bb_date"]
    said("Auer 等人 2023 年 2 月 20 日在国际清算银行的简报里统计", b[1], month("bb_date", "February"), b[0])
    p = F["bb_250"]
    said("2015 年 8 月到 2021 年 11 月的高点，比特币从 250 美元涨到 69,000 美元", p[0], month("bb_250", "August"), p[1],
         month("bb_250", "November"), p[2], p[3])
    q = F["bb_75"]
    said("2022 年里，比特币等许多加密币的价格跌了约 75\\%", q[0], q[1])
    has("bb_75", "bitcoin and ether"), has("bb_retail", "smaller retail investors buying")
    f = F["bb_ftx"]
    said("2022 年 11 月因人们担心它的流动性与偿付能力而遭挤兑", f[0], month("bb_ftx", "November"))
    has("bb_ftx", "liquidity and solvency")
    said("各买 100 美元的比特币", F["bb_assume"][0])
    has("bb_assume", "in the month of the first app download and in each subsequent month")
    has("bb_majority", "a majority of investors probably lost money")
    m = F["bb_431"]
    assert 0.45 < m[0] / m[2] < 0.5
    said("中位数的投资者到 2022 年 12 月会亏 431 美元，将近投入的 900 美元的一半", m[1], month("bb_431", "December"), m[0],
         m[2])
    has("bb_431", "almost half")
    has("b18_fragile", "Trust can evaporate at any time"), has("b18_daiusd", "one to one")
    d = F["b18_dai"]
    said("2017 年底推出几周后，最低跌到 0.72 美元", d[1], d[0])
    has("b18_dai", "a few weeks after its launch in late 2017"), has("b18_substitute", "poor substitute")


def salvador(F, Y, Q):
    said("\\begin{case}{萨尔瓦多 · 2021—2025 · 比特币当法定货币}", Y["sv_57"], F["sv_reform"][2])
    say("\\chref{ch:hierarchy}讲过美元化，即不再发行本币，直接用美元。")
    has("sv_dollar", "moneda de curso legal")
    d = F["sv_201"]
    said("按 2000 年 11 月 30 日的第 201 号立法令，萨尔瓦多以美元为法定货币", d[2], month("sv_201", "noviembre"), d[1], d[0])
    said("2021 年 6 月 8 日，立法会议应总统的提议，通过第 57 号令，即《比特币法》", Y["sv_dado"], month("sv_dado", "junio"),
         word("sv_dado", "ocho"), F["sv_57"][0])
    has("sv_init", "a iniciativa del presidente de la República")
    has("sv_signed", "NAYIB ARMANDO BUKELE ORTEZ"), has("sv_pres", "PRESIDENTE DE LA REPÚBLICA")
    has("loc_bukele", "Bukele Ortez, Nayib Armando"), has("loc_bukele_pres", "president of El Salvador")
    said("总统布克莱（Nayib Bukele，1981 年生）签署并公布了这部法律", F["loc_bukele"][0])
    word("sv_70", "setenta")
    say("立法会议在前言里说，约七成人口用不上传统的金融服务")
    has("sv_free", "exclusivamente a criterios de libre mercado")
    said("按 2021 年 8 月 27 日施行条例的概括", Y["r27_date"], month("r27_date", "agosto"), word("r27_date", "veintisiete"))
    has("r27_date", "dos mil veintiuno"), has("r27_orig", "ilimitado en cualquier transacción")
    has("sv_art2", "establecido libremente por el mercado"), has("sv_art6", "moneda de referencia")
    has("r27_state", "inclusión financiera"), has("r27_nofee", "no generen comisión")
    said("条例 2021 年 9 月 8 日生效", Y["r27_vigor"], month("r27_vigor", "septiembre"), word("r27_vigor", "ocho"))
    has("r27_vigor", "de dos mil veintiuno")
    said("8 月 31 日，立法会议设立了比特币信托基金（FIDEBITCOIN），规模最多 1.5 亿美元", month("f137_dado", "agosto"),
         word("f137_dado", "treinta y un"), F["f137_150"][0] / 1e8)
    has("f137_conv", "convertibilidad automática e instantánea")
    # remittances
    t = F["bcr22_total"]
    has("bcr22_total", "entre enero y noviembre de 2022")
    said("按它的统计，2022 年 1—11 月的侨汇共约 69.8 亿美元", t[0], month("bcr22_total", "enero"),
         month("bcr22_total", "noviembre"), t[1] / 100)
    c = F["bcr22_crypto"]
    assert abs(100 * c[0] / t[1] - c[1]) < 0.05
    said("经加密货币数字钱包收到的约 1.16 亿美元，占 1.7\\%", c[0] / 100, c[1])
    k = F["bcr22_cash"]
    assert abs(100 * k[0] / t[1] - k[1]) < 0.05
    said("现金寄来的约 1.20 亿美元，也占 1.7\\%", k[0] / 100, k[1])
    u, v = F["bcr23_total"][0], F["bcr23_crypto"][0]
    assert "en 2023" in version("bcr2312_77")
    said("2023 年全年侨汇约 81.8 亿美元，经加密钱包的约 8,290 万美元，约占 1.0\\%（本书的计算）", 2023, u / 100, 100 * v,
         100 * v / u)
    r = F["sv_reform"]
    said("2025 年 1 月 29 日，立法会议又应总统的提议，通过第 199 号立法令，修改《比特币法》", r[2], month("sv_reform", "enero"),
         r[1], r[0])
    has("d199_init", "a iniciativa del presidente de la República")
    has("d199_obj", "impulsar el crecimiento económico"), has("d199_need", "eficacia y permanencia")
    said("它在前言里说，2021 年的法律是要推动经济增长、增加国民财富", Y["sv_57"])
    has("sv_curso", "curso legal"), has("sv_art1", "aceptación voluntaria"), has("sv_art7", "Únicamente las personas")
    has("sv_art12", "en las monedas que fueron contraídas")
    g = F["d199_derog"]
    said("原法的第 4、8、9 条被废止", *g)


def stable(F, Y, Q):
    a = F["g_approved"]
    said("2025 年 7 月 18 日，美国的《指导与建立美国稳定币国家创新法》签署成为法律，简称 GENIUS 法", a[1],
         month("g_approved", "July"), a[0])
    has("st_2511genius", "Guiding and Establishing National Innovation for U.S. Stablecoins Act (GENIUS Act)")
    has("g_pay", "means of payment or settlement"), has("g_redeem", "fixed amount of monetary value")
    has("g_stable", "stable value")
    said("国际清算银行 2022 年把稳定币分成两类", Y["b22_types"])
    has("b22_types", "asset-backed and algorithmic"), has("b22_assetbacked", "Tether, USD Coin and Binance USD")
    has("b22_assets", "government bonds, short-term corporate debt or bank deposits")
    has("b22_algo", "TerraUSD before its implosion")
    said("TerraUSD 曾是第三大稳定币，市值最高时 187 亿美元", 10 * F["b22_187"][0])
    has("b22_187", "third largest"), has("b22_luna", "Luna"), has("b22_intrinsic", "no intrinsic value")
    said("为了吸引新用户，相关的借贷协议 Anchor 给 UST 的存款约 20\\% 的利率", F["b22_anchor"][0])
    has("b22_anchor", "To attract new users", "around 20%")
    c = F["b22_cents"]
    said("按国际清算银行的说法，2022 年 5 月，TerraUSD 陷入死亡螺旋，几天里从 1 美元跌到只剩几美分", c[0],
         month("b22_cents", "May"), c[1])
    has("b22_cents", "death spiral", "a few cents"), has("terra_lacked", "largely lacked assets")
    has("terra_run", "within days")
    said("它一度跌到 0.95 美元，随后恢复", F["b22_tether"][0])
    said("此后几周，它流出了 100 多亿美元", 10 * F["b22_outflow"][0])
    has("b22_outflow", "over $10 billion"), has("b22_reserves", "has been linked to")
    has("b22_usdc", "probably coming from Tether")
    assert "May 2022" in version("fsr2205_77")
    said("美联储 2022 年 5 月的看法是", Y["st_2205mmf"], 5)
    has("st_2205mmf", "convertible, at par, to dollars", "prime and tax-exempt MMFs")
    lehman = told("ch64_gfc", "2008 年 9 月 15 日")
    said("\\chref{ch:gfc}讲过，2008 年 9 月雷曼兄弟申请破产保护的第二天，货币市场基金 Reserve Primary Fund 遭到挤兑，"
         "每份的净值跌到 1 美元以下", lehman[0], lehman[1], *told("ch64_gfc", "每份的净值跌到 1 美元以下"))
    said("此后两年里，共有 62 只货币市场基金靠发起人出钱，才没有跌破面值",
         *told("ch64_gfc", "两年里，共有 62 只货币市场基金靠发起人出钱，才没有跌破面值"))
    said("铁钱以文、贯为单位，一贯等于 1,000 文", *told("ch12_songming", "一贯为 1000 文"))
    said("国际清算银行 2022 年说，加密世界缺一个稳定的名义锚", Y["b22_flaws"])
    has("b22_flaws", "stable nominal anchor"), has("b22_piggy", "piggyback"), has("b22_peg", "currency peg")
    has("b22_without", "credibility of the central bank operating the peg"), has("b22_primary", "primary role")
    has("b22_lessstable", "less stable than their issuers claim")
    # GENIUS
    has("g_reserves", "at least 1 to 1 basis")
    assert F["g_reserves"] == [1, 1]
    has("g_coins", "Federal Reserve Bank"), has("g_demand", "demand deposits"), has("g_repo", "repurchase agreements")
    said("还有剩余期限 93 天以内的美国国债、回购协议下收到的钱等", F["g_93"][0])
    assert "Treasury bills, notes, or bonds" in note("g_93")
    has("g_93", "93 days or less"), has("g_monthly", "monthly composition")
    has("g_interest", "any form of interest or yield"), has("g_nofaith", "full faith and credit")
    has("g_priority", "shall have priority")
    has("g_earlier", "the earlier of")
    said("法律在签署后 18 个月或主管机关发布最终规则后 120 天生效，取早的一个", F["g_18m"][0], F["g_120"][0])
    eff = F["st_2611eff"]
    start = dt.date(int(a[1]), 7, int(a[0]))
    d18 = dt.date(start.year + (start.month - 1 + 18) // 12, (start.month - 1 + 18) % 12 + 1, start.day)
    assert d18 == dt.date(int(eff[1]), month("st_2611eff", "January"), int(eff[0])) == dt.date(2027, 1, 18)
    said("按美联储 2026 年 11 月的说法，GENIUS 法将在 2027 年 1 月 18 日生效", Y["st_2611eff"], 11, eff[1], 1, eff[0])
    has("st_2611occ", "Comptroller of the Currency has finalized its rules")
    said("美联储 2025 年 11 月说，就储备与赎回定规则", Y["st_2511rules"], 11)
    assert "November 2025" in version("fsr2511_77")
    has("st_2511rules", "help mitigate run risks"), has("st_2511backing", "loans and other digital assets")
    said("国际清算银行 2025 年用三项检验来衡量稳定币", Y["b25_tests"])
    has("b25_tests", "three key"), has("b25_single", "without hesitation"), has("b25_par", "central bank reserves")
    has("b25_elastic", "large-value payments"), has("b25_integrity", "financial crime")
    has("b25_attrs", "some attributes of money")
    said("就像 19 世纪美国自由银行时代流通的私人银行券", F["b25_tagged"][0])
    has("b25_tagged", "Free Banking era"), has("b25_rates", "varying exchange rates"), has("b25_nosettle", "no settlement")
    has("b25_red", "red dollars"), has("b25_cia", "cash-in-advance"), has("b25_illicit", "go-to choice for illicit use")
    has("b25_subsidiary", "subsidiary role"), has("b25_uncertain", "remains uncertain")
    has("lane_relevance", "Of particular relevance"), has("lane_narrow", "so-called narrow bank")
    # the compare box
    said("{支付稳定币（GENIUS 法）}{货币市场基金（2008 年）}", told("ch64_gfc", "2008 年 9 月 15 日")[0])
    said("{发起人隐含地承诺每份净值保持 1 美元", *told("ch64_gfc", "发起人却隐含地承诺每份净值保持 1 美元"))
    said("硬币与纸币、联储账户余额、活期存款、93 天以内的国债等", F["g_93"][0])
    said("\\cmprow{挤兑}{GENIUS 法以前，2023 年 3 月 USDC 最低到 87 美分", F["usdc_mar10"][1], 3, F["usdc_87"][1])
    said("{Reserve Primary Fund 每份的净值跌到 1 美元以下", *told("ch64_gfc", "每份的净值跌到 1 美元以下"))


def cbdc(F, Y, Q):
    c = F["dep_cards"]
    has("dep_cards", "for the first time, cards were used more often than cash")
    said("银行卡第一次比现金用得多，占 45\\%，现金占 44\\%", c[0], c[1])
    said("中国人民银行 2014 年成立了法定数字货币研究小组，2016 年成立了数字货币研究所", F["wp_2014"][0], F["wp_2016"][0])
    has("wp_2014", "法定数字货币研究小组"), has("wp_2016", "数字货币研究所")
    said("2017 年末，经国务院批准，人民银行开始组织商业机构共同研发", F["wp_2017"][0])
    w = F["wp_date"]
    said("按人民银行 2021 年 7 月的白皮书", w[0], w[1])
    has("wp_def", "价值尺度、交易媒介、价值贮藏"), has("wp_liab", "央行对公众的负债"), has("wp_m0", "现金类支付凭证（M0）")
    has("wp_twotier", "中心化管理、双层运营"), has("wp_unit", "记账单位的统一性"), has("wp_compete", "降低与银行存款的竞争")
    has("wp_friction", "制度摩擦"), has("wp_limits", "交易金额和钱包余额上限")
    said("2026 年，数字人民币改了版", Y["pf_leap"])
    v = F["pf_leap"]
    said("按人民银行的《中国金融稳定报告 2026》，数字人民币由现金型的 1.0 版升为存款货币型的 2.0 版", Y["pf_leap"], v[0], v[1])
    has("pf_leap", "现金型1.0版", "存款货币型2.0版")
    p = F["pf_action"]
    said("依据是 2025 年 7 月的一份行动方案", p[0], p[1])
    said("从 2026 年起，银行类运营机构的客户持有的数字人民币", F["pf_2026"][0])
    has("pf_2026", "由央行直接负债调整为商业银行直接负债"), has("pf_reserve", "纳入存款准备金制度框架管理", "实名钱包余额计息")
    has("pf_avoid", "货币派生能力"), has("pf_tech", "仅是技术形态不同"), has("pf_same", "准备金和存款保险机制")
    has("pf_central", "跨机构资金结算"), has("pf_store", "一定的价值储藏功能")
    said("这与 2021 年白皮书的说法不同，那里已把价值贮藏列为它的基本功能之一（本书的核对）", w[0])
    has("wp_def", "价值贮藏等基本功能")
    t = F["pf_195"]
    said("到 2025 年末，试点地区的数字人民币累计交易 19.5 万亿元，35.7 亿笔", t[0], t[1], t[2])
    k = F["pf_wallets"]
    said("个人钱包开了 2.3 亿个，企业等单位的钱包约 1,908 万个", k[0], k[1])
    n = F["pf_20"]
    said("2026 年 3 月与 8 月，人民银行分两批新增了银行类运营机构", n[0], n[1], n[2])
    said("新增的共 20 家，运营机构增到 30 家", n[3], F["pf_30"][0])
    m = F["pf_mbridge"]
    said("到 2025 年末，它累计处理了约 5,000 亿元的跨境支付", m[0], m[1])
    has("pf_mbridge", "货币桥累计处理跨境支付业务")
    # the digital euro
    has("faq_cash", "digital form of cash"), has("faq_liab", "direct liabilities of the Eurosystem")
    has("faq_eurosystem", "European Central Bank and the national central banks"), has("faq_interest", "no interest")
    has("faq_limited", "a limited amount"), has("faq_link", "cover any shortfall or excess instantly")
    said("欧洲央行测算了每人最多 3,000 欧元的几种假设的上限", F["faq_3000"][0])
    assert F["ann_request"][0] == F["faq_3000"][0]
    has("faq_3000", "co-legislators asked to be tested"), has("faq_daytoday", "would not harm financial stability")
    assert "October 2025" in version("deannex_77")
    said("欧洲央行 2025 年 10 月在一份技术附件里设想了一种逃向安全的情形", 2025, 10)
    has("ann_unlikely", "flight-to-safety", "highly unlikely")
    said("欧元 25 年里从没发生过", F["ann_never"][0])
    x = limit()
    said("上限 500 欧元时，存款外流 1,560 亿欧元", x["lim500"], x["out500"])
    a = F["ann_fts"]
    said("上限 3,000 欧元时，外流 6,990 亿欧元，占银行业总资产的 2.2\\%", x["lim3000"], x["out3000"], a[6])
    has("ann_fts", "total banking sector assets")
    said("这相当于零售活期存款的 8.2\\%", a[7])
    c = F["ann_cyprus"]
    said("2013 年塞浦路斯的银行危机里，零售存款流出了 20.9\\%", c[1], c[0])
    said("2015 年希腊的债务危机里，流出了 25.9\\%", c[3], c[2])
    said("比利时政府推出一种吸引家庭的储蓄工具时，流出了 6.4\\%", c[4])
    has("ann_cyprus", "6.4% of retail deposits in Belgium", "attractive saving instrument for households")
    said("这三个比例的分母是全部零售存款，8.2\\% 的分母只是其中的活期存款（本书的核对）", a[7])
    has("ann_cyprus", "of retail deposits"), has("ann_fts", "total retail sight deposits")
    has("ann_cyprus", "banking crisis in Cyprus", "Greek debt crisis")
    pr = F["dep_period"]
    said("按欧洲央行 2026 年 12 月 2 日的进展报告", pr[3], 12, 2)
    assert "2 December 2026" in version("depro_77")
    has("dep_trilogue", "respective positions")
    said("2026 年 7 月开始了三方谈判", pr[3], month("dep_trilogue", "July"))
    said("试点定在 2027 年下半年，为期 12 个月", F["dep_h2"][0], F["dep_12m"][0])
    s = F["dep_36"]
    said("欧元体系收到 50 多份申请，选了 36 家支付服务提供者", s[0], s[1])
    has("dep_36", "more than 50 applications"), has("dep_only", "once the corresponding Regulation has been adopted")
    # the compare box
    said("\\cmprow{谁的负债}{2026 年起，银行类运营机构客户持有的是商业银行的直接负债", F["pf_2026"][0])
    said("\\cmprow{利息}{2021 年不计利息；2026 年起为实名钱包余额付息", w[0], F["pf_2026"][0])
    said("每人设持有上限，测算到 3,000 欧元", F["faq_3000"][0])
    said("\\cmprow{进度}{到 2025 年末累计交易 19.5 万亿元", t[0], t[1])
    said("{2027 年下半年试点，为期 12 个月", F["dep_h2"][0], F["dep_12m"][0])
    said("\\cmpsum{数字人民币 2.0 把银行客户持有的部分并回银行存款", v[1])
    # Nigeria
    assert "December 2022" in version("cbnenaira_77")
    said("尼日利亚中央银行的《经济与金融评论》2022 年 12 月那一期，登了 Adedipe 的一篇文章", 2022, 12)
    said("他说，eNaira 于 2021 年 10 月作为央行数字货币推出", F["en_launch"][0], month("en_launch", "October"))
    has("en_launch", "unit of account, store of value and medium of exchange"), has("en_cashbased", "cash-based")
    said("到 2022 年 11 月的情况相当令人鼓舞", F["en_nov22"][0], month("en_nov22", "November"))
    has("en_nov22", "seeming slow adoption", "quite encouraging")
    e = F["en_927"]
    said("那时应用的下载超过 92.7 万次，激活的钱包 317,560 个", e[0] / 1e4, e[1])
    has("en_927", "over 927,000 application downloads")
    f = F["en_700"]
    said("交易超过 70 万笔，金额超过 80 亿奈拉", f[0] / 1e4, 10 * f[1])
    assert "'N': naira" in note("en_700")
    # the United States
    o = F["eo_date"]
    said("2025 年 1 月 23 日，总统特朗普（Donald Trump，1946 年生）签署第 14178 号行政令", o[2], month("eo_date", "January"),
         o[1], *told("ch75_fiscaldominance", "特朗普（Donald Trump，1946 年生）"), o[0])
    has("eo_cbdc", "stability of the financial system, individual privacy, and the sovereignty of the United States")
    has("eo_ban", "prohibiting the establishment, issuance, circulation, and use of a CBDC")
    has("eo_agencies", "Except to the extent required by law", "or abroad")
    r = F["eo_revoke"]
    said("它还撤销了 2022 年 3 月 9 日关于负责任地发展数字资产的第 14067 号行政令", r[2], month("eo_revoke", "March"), r[1],
         r[0])
    has("eo_revoke", "Ensuring Responsible Development of Digital Assets")


def debate(F, Y, Q):
    said("\\chref{ch:goldstandard}讲过门格尔（Carl Menger，1840—1921）与克纳普（Georg Friedrich Knapp，1842—1926）的问题",
         *told("ch23_goldstandard", "门格尔（Carl Menger，1840—1921）"),
         *told("ch23_goldstandard", "克纳普（Georg Friedrich Knapp，1842—1926）"))
    said("萨尔瓦多 2021 年用法律给了它法定货币的地位", Y["r27_orig"])
    has("r27_orig", "públicas o priv")
    has("b25_almost20", "almost 20 years later")
    said("按国际清算银行 2025 年的说法，比特币问世以后近 20 年", Y["b25_almost20"], F["b25_almost20"][0])
    has("b25_almost20", "However, almost 20 years later")
    assert "peer-to-peer payment system" in note("b25_almost20")
    assert Y["b25_almost20"] - F["b25_nak2008"][0] < F["b25_almost20"][0]          # 2025 - 2008 = 17: "almost"
    has("b25_notcurrency", "not a currency in any meaningful sense"), has("b25_notused", "nor do they serve as a unit of account")
    has("b25_spec", "speculative assets"), has("lane_bitcoin", "high price volatility")
    said("萨尔瓦多的立法会议 2025 年也已经把接受比特币改为自愿", F["sv_reform"][2])
    has("b18_promise", "could have promise"), has("b18_tested", "remains to be tested")
    # the second debate
    has("eo_dollar", "lawful and legitimate dollar-backed stablecoins")
    said("按第 14178 号行政令，美国的政策之一是保护美元的主权", F["eo_date"][0])
    s = F["sb197_date"]
    said("2025 年 7 月 18 日 GENIUS 法签署那天，财政部长贝森特（Scott Bessent，生卒年未详）发表了声明", s[1],
         month("sb197_date", "July"), s[0])
    assert s == F["g_approved"]
    said("他是美国第 79 任财政部长", F["bes_bio"][0])
    has("sb197_rev", "revolution"), has("sb197_buttress", "global reserve currency", "billions")
    has("sb197_trillion", "multitrillion-dollar industry")
    d = F["sb314_date"]
    said("2025 年 11 月 12 日，他在国债市场会议上讲国债的发行", d[1], month("sb314_date", "November"), d[0])
    said("贝森特 11 月说，财政部在密切关注", month("sb314_date", "November"))
    said("他说，稳定币市场约 3,000 亿美元，靠 GENIUS 法带来的创新，到这个十年结束时可能增长到十倍", 10 * F["sb314_300"][0])
    has("sb314_300", "could grow tenfold by the end of the decade")
    has("lane_dollarisation", "digital dollarisation"), has("lane_limit", "foreign digital currencies")
    said("按国际清算银行 2025 年的说法，超过 99\\% 的稳定币以美元计值", Y["b25_99"], F["b25_99"][0])
    has("b25_99", "Over 99%"), has("b25_stealth", "stealth dollarisation"), has("b25_regulation", "can only go so far")
    has("sb314_monitor", "closely monitoring")
    g = F["sb314_mmf"]
    said("他说，货币市场基金现在约 7.5 万亿美元，仅去年一年就增加了将近 1 万亿美元", g[0], g[1])
    has("sb314_mmf", "about $7.5 trillion", "nearly $1 trillion"), has("sb314_bills", "Treasury bills")
    has("lane_tail", "hard to quantify", "tail-type scenarios"), has("b25_tests", "promise on tokenisation")
    has("b25_understand", "understandable from a user perspective")


def sources_box(F, Y, Q):
    plan = (ROOT / "docs" / "PLAN.md").read_text(encoding="utf-8")
    assert "Nakamoto (2008)；Gorton & Zhang (2023)" in plan
    said("本章计划里的候选文献 Gorton 与 Zhang 2023 年的论文，本书没有读", 2023)
    said("国际清算银行 2025 年把它引作 2008 年，2018 年引作 2009 年，本书从 2025 年的引法", Y["b25_nak2008"],
         F["b25_nak2008"][0], Y["b18_nak2009"], F["b18_nak2009"][0], Y["b25_nak2008"])
    has("st_2611src", "DeFiLlama")
    said("那是收入了 2025 年修改的现行文本，改过或废止的条文都标了记号", F["sv_reform"][2])
    say("这些条文 2021 年的原文，本书没有取得")
    said("这些条文 2021 年的原文", Y["sv_57"])
    said("2021 年的原意据当年施行条例的概括", Y["r27_orig"])
    b = F["loc_bukele_pres"]
    said("一条引自维基百科的来源注写着他从 2019 年起是萨尔瓦多第 43 任总统", b[1], b[0])
    assert "Wikipedia" in note("loc_bukele_pres") and b[1] < Y["sv_57"]          # president when he signed the law
    pr = F["dep_period"]
    said("进展报告覆盖 2025 年 11 月 1 日到 2026 年 10 月 31 日，所以是 2026 年 7 月（本书的推导）", pr[1],
         month("dep_period", "November"), pr[0], pr[3], month("dep_period", "October"), pr[2], pr[3],
         month("dep_trilogue", "July"))
    said("欧洲央行说的三方谈判开始于 7 月", month("dep_trilogue", "July"))
    said("《中国金融稳定报告 2026》是两栏排版的 PDF", Y["pf_leap"])
    say("中本聪是化名，本书不给生卒年。", "贝森特的生卒年，本书没有查到", "中文史料只短引几个词，其余转述",
        "英文与西班牙文的史料，正文里的中文都是本书的翻译")


def legacy(F, Y, Q):
    said("按国际清算银行 2025 年的说法，没有支持的加密资产既没有广泛用于支付，也不充当计价单位", Y["b25_notused"])
    said("数字人民币 2.0 开始付息", F["pf_leap"][1])
    said("按美联储 2026 年 11 月的说法，稳定币的总市值约 3,100 亿美元，约 99\\% 以美元计值", Y["st_2611"], 11,
         10 * F["st_2611"][0], F["st_2611_99"][0])
    e = F["st_2611eff"]
    said("GENIUS 法将在 2027 年 1 月 18 日生效\\cite{frbfsr77}。", e[1], 1, e[0])
    said("萨尔瓦多 2025 年修了法", F["sv_reform"][2])
    said("数字人民币的银行类运营机构，2026 年增到 30 家", F["pf_20"][0], F["pf_30"][0])
    said("数字欧元准备 2027 年下半年试点", F["dep_h2"][0])
    said("数字人民币 2.0 里银行客户持有的部分，从最上面一层移到了银行存款那一层（本书的解读）", F["pf_leap"][1])
    say("美国的行政令禁止联邦机构推出央行数字货币，法律另有要求的除外\\cite{eo14178}。")


def takeaways(F, Y, Q):
    said("按国际清算银行（2018）", Y["b18_elastic"])
    said("萨尔瓦多 2021 年把比特币定为与美元并行的法定货币，2025 年改为只由私人自愿接受", Y["sv_57"], F["sv_reform"][2])
    said("2023 年，经加密钱包的侨汇约占 1.0\\%（本书的计算）", 2023, 100 * F["bcr23_crypto"][0] / F["bcr23_total"][0])
    said("稳定币借中央银行的计价单位（国际清算银行 2022）", Y["b22_piggy"])
    said("USDC 2023 年 3 月最低到 87 美分", F["usdc_mar10"][1], 3, F["usdc_87"][1])
    e = F["st_2611eff"]
    said("稳定币不受存款保险，将在 2027 年 1 月 18 日生效", e[1], 1, e[0])
    has("eo_agencies", "Except to the extent required by law")
    say("美国的行政令禁止联邦机构推出，法律另有要求的除外。")
    has("sb314_300", "by the end of the decade"), has("b25_subsidiary", "at best")
    say("贝森特说稳定币市场到这个十年结束时可能增长到十倍，国际清算银行说稳定币至多可能当个配角。至今没有定论。")
    said("数字人民币 2026 年起把银行客户持有的部分改为商业银行的负债并付息", F["pf_2026"][0])


def answers(F, Y, Q):
    said("\\item $v=1-s$（本书的推导）", 1)
    x = usdc()
    said("\\item 约 89 美分；市场的最低价 87 美分，比它还低（本书的计算）", x["v_exact"], F["usdc_87"][1])
    said("\\item 约 8.5 万亿欧元（本书的计算）", limit()["deposits"] / 1e4)
    said("\\item 数字人民币 2.0 与 1.0 最大的不同是什么？", F["pf_leap"][1], F["pf_leap"][0])


def ending(F, Y, Q):
    j = F["js_date"]
    said("2023 年 3 月的那个周末，USDC 回到 1 美元附近", j[1], month("js_date", "March"), F["usdc_stab"][0])
    has("sv_art6", "moneda de referencia")
    has("sb197_buttress", "US Treasuries, which back stablecoins")
    say("货币的网络会不会随贸易的网络一起分裂（本书的解读）？")


# clauses the review of the chapter added to the text, with the rows that quote them (row, words)
CLAUSES = (("svb_silvergate", "and to fully repay all deposits"), ("svb_209", "at an after-tax loss"),
           ("svb_offering", "commencing a public offering to raise capital"),
           ("svb_confidence", "These announcements led to a loss of confidence in the bank"),
           ("svb_unable", "The bank was unable to pay those obligations"),
           ("js_svb", "and consulting with the President"),
           ("b18_elastic", "requires that supply be predetermined by a protocol"),
           ("b18_volatile", "any fluctuation in demand translates into changes in valuation"),
           ("b18_instab", "unlikely to be fully overcome by better protocols or financial engineering"),
           ("b22_convert", "convertible into one dollar's worth of Luna"),
           ("b22_crucial", "if Luna's market capitalisation exceeded that of UST"),
           ("b22_burn", "Users burned their UST on a large scale"), ("b22_collapse", "and so the price of Luna collapsed"),
           ("b22_reserves", "high-quality assets that could be liquidated to support the peg"),
           ("b22_usdc", "This argument is supported by the inflows"),
           ("lane_credit", "would disrupt the role of commercial banks in credit provision"),
           ("lane_privacy", "privacy benefits associated with cash"),
           ("wp_run", "在危机时可能会加剧商业银行挤提问题"), ("wp_runno", "而非仅从商业银行存款转移至央行数字货币"),
           ("pf_micro", "实现商业银行权责利一致"),
           ("ann_bias", "may overestimate the maximum possible deposit outflows"),
           ("ann_bias", "assume that term and saving deposits are not withdrawn"),
           ("ann_absent", "would also materialise even in the absence of a digital euro"),
           ("ann_banknote", "significant banknote withdrawals"),
           ("ann_stable", "particularly stablecoins"),
           ("ann_sight", "provided they have sufficient sight deposits"),
           ("nak_incentive", "The incentive may help encourage nodes to stay honest"),
           ("nak_rules", "more profitable to play by the rules"),
           ("b25_understand", "Factually, such currency competition will heighten the importance"),
           ("sb314_evolve", "does not mean that Treasury's issuance policy cannot or should not evolve"))


def clauses(F, Y, Q):
    for rid, words in CLAUSES:
        has(rid, words)


def headings(F, Y, Q):
    for s in ("当时的世界", "货币的三种职能", "比特币", "稳定币", "央行数字货币", "争论", "今天还剩什么"):
        say(f"\\section{{{s}}}")
    say("\\subsubsection{比特币算不算货币}", "\\subsubsection{私人的稳定币，还是公共的数字货币}")


# ---------------------------------------------------------------------------------------------------
# 6. The figure (figsrc/fig_ch77.py imports these)
# the points of fig:dm_stable: (row of the value, the place of the value in it, the row naming the month and the month,
# or None for the month of the report)
POINTS = (("st_2111", 0, "st_2111", "October"), ("st_2205", 0, "st_2205", "March"), ("st_2211", 1, None, None),
          ("st_130_23", 2, None, None), ("st_2310", 2, None, None), ("st_2404", 0, None, None),
          ("st_2411", 0, "st_2411", "November"), ("st_2504", 0, "st_2504", "April"),
          ("st_2511b", 0, "st_2511", "October"), ("st_2605", 0, None, None), ("st_2611", 0, None, None))


def stable_points() -> list[tuple[int, int, float, str]]:
    """(year, month, 100 million dollars, the report) of each point of fig:dm_stable: the total market capitalization
    of stablecoins the Financial Stability Reports print in their text, at the month they name or else at the month of
    the report."""
    F = facts()
    src = dict(zip(_rows()["id"], _rows()["file"]))
    out = []
    for rid, k, mrow, mname in POINTS:
        key = src[rid]
        pub_m, pub_y = re.search(r"Financial Stability Report, (\w+) (\d{4})", version(key)).groups()
        m = month(mrow, mname) if mrow else MONTHS[pub_m]
        out.append((int(pub_y), m, 10 * F[rid][k], key))
    return out


def stable_panel() -> dict:
    """fig:dm_stable: x (a fractional year at the middle of the month), y (100 million dollars), the dotted lines at May
    2022 (TerraUSD) and July 2025 (the GENIUS Act)."""
    p = stable_points()
    F = facts()
    terra = (int(F["terra_18"][1]), month("terra_18", "May"))
    genius = (int(F["g_approved"][1]), month("g_approved", "July"))
    x = lambda y, m: y + (m - 0.5) / 12                                     # noqa: E731
    return {"x": np.array([x(y, m) for y, m, _, _ in p]), "y": np.array([v for _, _, v, _ in p]),
            "dates": [(y, m) for y, m, _, _ in p], "events": [x(*terra), x(*genius)]}


def figures_data() -> None:
    p = stable_points()
    assert [k for _, _, _, k in p] == list(FSR)                          # one point from each report, in order
    assert [(y, m) for y, m, _, _ in p] == [(2021, 10), (2022, 3), (2022, 11), (2023, 5), (2023, 10), (2024, 4),
                                            (2024, 11), (2025, 4), (2025, 10), (2026, 5), (2026, 11)]
    assert [v for _, _, v, _ in p] == [1300, 1800, 1430, 1300, 1300, 1500, 1700, 2350, 3000, 3200, 3100]
    assert all(a < b for a, b in zip(stable_panel()["x"], stable_panel()["x"][1:]))
    F = facts()
    assert F["st_2211"][1] == 143 and F["st_2310"][2] == 130 and F["st_130_23"][2] == 130 and F["st_2404"][0] == 150
    has("st_2211", "has fallen 7 percent to $143 billion"), has("st_2310", "to $130 billion")
    has("st_2404", "around $150 billion")
    say("报告写了月份的按那个月画，没写的按报告发布的月份画；约数与超过某数的，都按所写的数画（本书的整理）")
    print(f"ok the data of the figure: {len(p)} points, {p[0][2]:.0f} to {max(v for *_, v, _ in p):.0f} (100 million "
          f"dollars)")


# ---------------------------------------------------------------------------------------------------
# 7. The book
# what other chapters tell: (words of this chapter, chapter where it is told, words there)
EVENTS = [(GUIDE, "ch76_hierarchy", GUIDE),
          ("中央银行的负债在最上面，银行存款在它下面，再往下是各种承诺按面值兑换存款的负债", "ch04_money",
           "中央银行的负债在最上面，银行存款在它下面，再往下是各种承诺按面值兑换存款的负债"),
          ("耶伦（Janet L. Yellen，1946 年生）", "ch54_newkeynesian", "耶伦（Janet L. Yellen，1946 年生）"),
          ("鲍威尔（Jerome H. Powell，1953 年生）", "ch63_minsky", "鲍威尔（Jerome H. Powell，1953 年生）"),
          ("约 99\\% 的稳定币市值与美元挂钩", "ch76_hierarchy", "约 99\\% 的稳定币市值与美元挂钩"),
          ("货币通常被认为有三种职能：交换媒介、计价单位与价值储藏", "ch04_money", "货币通常被认为有三种职能"),
          ("计价单位与支付手段可以分开", "ch06_mesopotamia", "计价单位用来报价、记账，支付手段是结账时实际交出去的东西"),
          ("付的却是手杖和蜂蜜", "ch06_mesopotamia", "付的却是手杖和蜂蜜"),
          ("Kocherlakota 的看法：货币是一种记账的工具", "ch14_africa", "货币是一种记账的工具"),
          ("如果记忆足够完备，货币是多余的。", "ch14_africa", "如果记忆足够完备，货币是多余的。"),
          ("争论的正是由谁来记账、记下什么、谁能看到这本账", "ch14_africa", "争论的正是由谁来记账、记下什么、谁能看到这本账"),
          ("美元化，即不再发行本币，直接用美元", "ch76_hierarchy", "不再发行本币，直接用美元"),
          ("2008 年 9 月雷曼兄弟申请破产保护的第二天", "ch64_gfc", "雷曼兄弟按美国破产法第 11 章申请破产保护"),
          ("的第二天，货币市场基金 Reserve Primary Fund 遭到挤兑", "ch64_gfc", "第二天，货币市场基金 Reserve Primary Fund 遭到挤兑"),
          ("这类基金用起来像银行账户，份额每天都能按稳定的价格赎回", "ch64_gfc", "这类基金用起来像银行账户，份额每天都能按稳定的价格赎回"),
          ("两年里，共有 62 只货币市场基金靠发起人出钱，才没有跌破面值", "ch64_gfc",
           "两年里，共有 62 只货币市场基金靠发起人出钱，才没有跌破面值"),
          ("成都富商的私交子，它是存款收据", "ch12_songming", "这时的交子还只是一张存款收据"),
          ("一贯交子只能兑到七八百文", "ch12_songming", "一千文的收据只能换回七八百文"),
          ("价值来自能换回铁钱的承诺", "ch12_songming", "价值完全来自能换回铁钱的承诺"),
          ("Frost、Shin 与 Wierts 把阿姆斯特丹银行称作早期的稳定币，它最后在冲击与缺乏财政支持之下崩溃",
           "ch15_finrevolution", "Frost、Shin 与 Wierts 把阿姆斯特丹银行称作早期的“稳定币”。它以金属为准备，暗中放款，最后在冲击与缺乏财政支持之下崩溃"),
          ("发起人隐含地承诺每份净值保持 1 美元", "ch64_gfc", "发起人却隐含地承诺每份净值保持 1 美元"),
          ("优质基金投资高评级证券", "ch64_gfc", "投资高评级证券的优质货币市场基金"),
          ("不受联邦存款保险的保护", "ch64_gfc", "它们不受联邦存款保险的保护"),
          ("准备金只在银行与中央银行之间流通，家庭从来用不到它", "ch04_money", "准备金只在银行与中央银行之间流通，家庭从来用不到它"),
          ("法定准备金是法规要求银行按存款的一定比例持有的准备金，这个比例在中国叫存款准备金率", "ch04_money",
           "法定准备金是法规要求银行按存款的一定比例持有的准备金，这个比例叫法定准备金率（中国叫存款准备金率）"),
          ("银行发放贷款，资产与负债同时增加，存款就创造出来了", "ch04_money", "银行的资产（贷款）与负债（存款）同时增加"),
          ("特朗普（Donald Trump，1946 年生）", "ch75_fiscaldominance", "特朗普（Donald Trump，1946 年生）"),
          ("门格尔（Carl Menger，1840—1921）", "ch23_goldstandard", "门格尔（Carl Menger，1840—1921）"),
          ("克纳普（Georg Friedrich Knapp，1842—1926）", "ch23_goldstandard", "克纳普（Georg Friedrich Knapp，1842—1926）"),
          ("货币是交换中自发产生的，还是法律与税收造出来的？", "ch23_goldstandard", "货币是法律的创造物"),
          (NEXT, "ch78_fragmentation", NEXT)]
# the chapters this chapter names, with their files
LATER = {"ch:money": "ch04_money", "ch:hierarchy": "ch76_hierarchy", "ch:mesopotamia": "ch06_mesopotamia",
         "ch:africa": "ch14_africa", "ch:gfc": "ch64_gfc", "ch:songming": "ch12_songming",
         "ch:finrevolution": "ch15_finrevolution", "ch:goldstandard": "ch23_goldstandard"}
# the chapters that point here
POINTERS = ("ch01_intro", "ch04_money", "ch06_mesopotamia", "ch12_songming", "ch14_africa", "ch15_finrevolution",
            "ch23_goldstandard", "ch76_hierarchy", "parts")
# the persons of this chapter with their dates: their first mention (as a person) gives them
PERSONS = (("耶伦", "耶伦（Janet L. Yellen，1946 年生）"), ("鲍威尔", "鲍威尔（Jerome H. Powell，1953 年生）"),
           ("格伦伯格", "格伦伯格（Martin J. Gruenberg，1953 年生）"), ("莱恩", "莱恩（Philip R. Lane，1969 年生）"),
           ("布克莱", "布克莱（Nayib Bukele，1981 年生）"), ("特朗普", "特朗普（Donald Trump，1946 年生）"),
           ("门格尔", "门格尔（Carl Menger，1840—1921）"), ("克纳普", "克纳普（Georg Friedrich Knapp，1842—1926）"),
           ("贝森特", "贝森特（Scott Bessent，生卒年未详）"))


def book(F, Q):
    """Life dates and what other chapters tell."""
    t = tex_text()
    for here, ch, there_ in EVENTS:
        assert here in t, here
        assert there_ in chapter(ch), (ch, there_)
    assert chapter("ch76_hierarchy").rstrip().endswith(GUIDE)
    named = set(re.findall(r"\\chref\{(ch:[^}]+)\}", t)) | set(re.findall(r"\\nameref\{(ch:[^}]+)\}", t))
    assert named == set(LATER), sorted(named ^ set(LATER))
    for label, ch in LATER.items():
        assert f"\\label{{{label}}}" in (ROOT / "zh" / f"{ch}.tex").read_text(encoding="utf-8"), (label, ch)
    for ch in POINTERS:
        assert re.search(r"\\(?:chref|ref|nameref)\{ch:digitalmoney\}", chapter(ch)), ch
    body = t[t.index("\\end{chapterguide}"):]
    for name, words in PERSONS:
        assert body.count(words) == 1, name
        assert body.index(name) == body.index(words), name             # the first mention gives the dates
    assert F["lanecv_born"][1] == 1969 and F["loc_bukele"][0] == 1981 and F["loc_gruen"][0] == 1953
    # the Latin-script authors and the pseudonym carry no dates
    for name in ("Auer", "Cornelli", "Doerr", "Frost", "Gambacorta", "Illes", "Kosse", "Wierts", "Adedipe",
                 "Kocherlakota", "Shin", "Gorton", "Zhang"):
        assert not re.search(name + r"（[^）]*(?:年生|\d{4}—\d{4}|生卒年)", t), name
    assert not re.search(r"中本聪（", t)
    print(f"ok {len(EVENTS)} statements of other chapters, {len(LATER)} other chapters named, {len(POINTERS)} chapters "
          f"point here, {len(PERSONS)} persons first named with their dates")


# the bibliography item of each document of the snapshot
ITEM_OF = {**{k: "frbfsr77" for k in FSR}, "js230312_77": "js2023", "aer18_77": "bis2018aer", "aer22_77": "bis2022aer",
           "aer25_77": "bis2025aer", "bb69_77": "auer2023", "bp159_77": "illes2025", "nak_77": "nakamoto2008",
           "genius_77": "genius2025", "eo14178_77": "eo14178", "sb0197_77": "bessent2025", "sb0314_77": "bessent2025",
           "bessentbio_77": "bessent2025", "lane_77": "lane2025", "lanecv_77": "lane2025", "depro_77": "ecbde77",
           "defaq_77": "ecbde77", "deannex_77": "ecbde77", "ecnywp_77": "pbcwp2021", "pbcfsr26_77": "pbcfsr2026",
           "svlaw_77": "svley2021", "sv27_77": "svreg2021", "sv137_77": "svfide2021", "svref_77": "svref2025",
           "bcr2211_77": "bcr77", "bcr2312_77": "bcr77", "cbnenaira_77": "adedipe2022", "loc_bukele77": "loc77",
           "loc_gruenberg77": "loc77"}
# the works of other chapters' blocks this chapter cites (the authority records of Yellen, Powell and Trump; the FCIC)
OTHERS = {"loc54", "loc63", "loc75", "fcic2011"}
OWN = set(ITEM_OF.values())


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
    """The printed (which=1) or PDF (which=2) pages of the rows of a PDF ('p.' or '139 Stat.')."""
    ps = []
    for r in _own().itertuples():
        m_ = re.fullmatch(re.escape(kind) + r" (-?\d+) \(PDF p\. (\d+)\)", r.juan)
        if r.file == src and m_:
            ps.append(int(m_.group(which)))
    return ps


def unnumbered(src: str) -> list[int]:
    return [int(m_.group(1)) for r in _own().itertuples() if r.file == src
            for m_ in [re.fullmatch(r"unnumbered \(PDF p\. (\d+)\)", r.juan)] if m_]


def page_list(src: str) -> str:
    """What the bibliography says of the pages of a document."""
    if src in NO_PAGES:
        return f"不编页码，PDF 第 {runs(unnumbered(src))} 页"
    if src in STAT:
        return f"139 Stat. {runs(pages(src, 1, '139 Stat.'))}（PDF 第 {runs(pages(src, 2, '139 Stat.'))} 页；" \
               f"Stat. 页码 = PDF 页码 + {STAT[src]}）"
    front = unnumbered(src)
    head = f"不编页码的 PDF 第 {runs(front)} 页与" if front else ""
    printed, pdf = pages(src, 1), pages(src, 2)
    off = OFFSETS[src]
    if off == 0:
        return f"{head}第 {runs(printed)} 页（印刷页码 = PDF 页码）"
    return f"{head}第 {runs(printed)} 页（PDF 第 {runs(pdf)} 页；印刷页码 = PDF 页码 {'+' if off >= 0 else '−'} {abs(off)}）"


@lru_cache(maxsize=None)
def block() -> tuple[str, dict[str, str], dict[str, str]]:
    """The bibliography block of Chapter 77, its items and all items of the bibliography."""
    bib = (ROOT / "references_zh.tex").read_text(encoding="utf-8")
    start = bib.index("% ---- 第 77 章")
    following = re.search(r"^% ---- 第 \d+ 章", bib[start + 1:], re.MULTILINE)
    end = start + 1 + following.start() if following else bib.index("\\end{thebibliography}")
    text = bib[start:end]
    assert bib.index("% ---- 第 76 章") < start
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
    for words in ("in the public domain", "'Brief excerpts may be reproduced or translated provided the source is stated', row bb_excerpts",
                  "'Reproduction is permitted provided that the source is acknowledged', row ecb_repro",
                  "short phrases in Chinese translation only, otherwise paraphrased", "The copies read are not committed",
                  "No figure, chart or table of any source is reproduced",
                  "the author's affiliation footnote of Adedipe's paper",
                  "the printing marks of the GPO's PDFs", "the family details of the Treasury's biography page"):
        assert words in lic, words
    has("bb_excerpts", "Brief excerpts may be reproduced or translated provided the source is stated")
    has("ecb_repro", "Reproduction is permitted provided that the source is acknowledged")
    assert "@" not in str(m)
    for words in ("each PDF quotation was found on the one PDF page its juan column gives",
                  "the book follows the report of 2025", "the original wording of the articles reformed or repealed in 2025 was not obtained",
                  "the book uses only the numbers the reports print in their text", "which matches the signature of the Ley Bitcoin"):
        assert words in m["notes"], words
    text, items, allitems = block()
    assert FETCH in unescape(text)
    assert "digitalmoney77\\_facts" in text
    assert f"共 {len(items)} 条" in text
    assert set(items) == OWN, sorted(set(items) ^ OWN)
    for key in OWN - {"loc77", "pbcwp2021", "pbcfsr2026"}:
        assert "正文里的中文是本书的翻译" in items[key], key
    for key in ("pbcwp2021", "pbcfsr2026"):                             # Chinese sources: a few words quoted
        assert "中文原文：正文只短引几个词，其余转述" in items[key], key
    for key in ("frbfsr77", "js2023", "genius2025", "eo14178", "bessent2025"):
        assert "公有领域" in items[key], key
    assert "只引短句，转述为主" in items["nakamoto2008"]
    assert "不是国际清算银行的官方译文" in items["bis2018aer"]
    # every document is named by its URL and SHA-256
    for key, s in m["sources"].items():
        body = allitems[ITEM_OF[key]]
        assert unescape(s["url"]) in unescape(body), key
        assert s["sha256"] in body, key
    # the pages of each PDF, as the snapshot's rows have them
    for src in list(OFFSETS) + list(STAT) + list(NO_PAGES):
        want = page_list(src)
        assert want in allitems[ITEM_OF[src]], (src, want)
    # the other chapters' items say what this chapter uses
    for item in OTHERS:
        assert "第 77 章另用" in allitems[item], item
    cited = {k.strip() for c in re.findall(r"\\cite\{([^}]+)\}", tex_text()) for k in c.split(",")}
    assert cited <= set(allitems), sorted(cited - set(allitems))
    own = set(items)
    others = cited - own
    assert others == OTHERS, sorted(others ^ OTHERS)
    assert own <= cited, sorted(own - cited)
    print(f"ok {len(cited)} works cited, {len(items)} in the bibliography block of Chapter 77")


MARKERS = {"本书的解读": 46, "本书的计算": 9, "本书的概括": 31, "本书的设定": 1, "本书的核对": 4, "本书的推导": 6, "本书的整理": 1}
KEY_TERMS = (("稳定币", "stablecoin"), ("加密资产", "crypto-asset"),
             ("中央银行数字货币", "central bank digital currency，CBDC；本书的概括"), ("区块链", "blockchain；本书的解读"),
             ("挖矿", "mining；本书的解读"), ("算法稳定币", "algorithmic stablecoin"), ("货币的单一性", "singleness of money"),
             ("窄银行", "narrow bank"), ("持有上限", "holding limit"))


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
                "提案说", "页面说", "协议说", "结论里说", "公报里说", "行政令说", "白皮书说", "简报说", "附件说",
                "法令规定", "法律要求", "行政令要求", "条例要求", "白皮书提出", "前言说"):
        assert bad not in t, bad
    for bad in ("的一方可以说", "一方可以回应", "可以这样回应"):
        assert bad not in t, bad
    frame = re.compile(r"按[^，。；“”]{0,40}?的(?:说法|转述|解释|估计|叙述|描述|判断|概括|统计|数|记录|计算|整理|表|指数|数据库|定义|分类|综述|数据|区分|说明|模型|汇率|大事记|写法|日平均|月平均|口径|资产负债表|年表|模拟|设定|参数|预计|月度数据|整数|序列|工作簿|名义 GDP|日数据|审计|月度指数|数字|CPI 指数|乘数|奥肯定律|规定|实际价格|费雪关系|方程|名单|分法|框架|回顾|年报|周数据|解读|汇总|估算|问答|进展报告|白皮书|看法)")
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
    assert len(re.findall(r"\\end\{compare\}\n% 据: ", raw)) == 2 and len(re.findall(r"\\end\{case\}\n% 据: ", raw)) == 1
    # a compare box comes after the terms it uses
    for term, box in (("稳定币", "两种按面值兑换的承诺：稳定币与货币市场基金"), ("持有上限", "两种央行数字货币：数字人民币与数字欧元")):
        assert t.index("\\textbf{" + term + "}") < t.index(box), term
    assert t.index("GENIUS 法") < t.index("两种按面值兑换的承诺") and t.index("数字人民币 2.0") > 0
    assert t.count("\\begin{deeper}[史料说明]") == 1 and t.count("\\begin{deeper}") == 1
    assert t.count("\\begin{keyeq}") == 1 and t.count("\\begin{equation}") == 0 and t.count("\\begin{align}") == 0
    assert t.count("\\begin{example}") == 2 and t.count("\\fig{") == 1 and t.count("\\begin{table}") == 0
    assert "{fig:dm_stable}" in t and "\\figref{fig:dm_stable}" in t
    for label in ("ex:digitalmoney-usdc", "ex:digitalmoney-limit"):
        assert f"\\label{{{label}}}" in t and f"\\exref{{{label}}}" in t, label
    assert "\\label{eq:digitalmoney-value}" in t and "\\eqref{eq:digitalmoney-value}" in t
    case = t[t.index("\\begin{case}"):t.index("\\end{case}")]
    assert "萨尔瓦多" in case[:20]                               # the case box is outside the US and Europe
    body = t[t.index("\\end{chapterguide}"):]
    body = re.sub(r"\\(?:sub)*section\{[^}]*\}", lambda m_: " " * len(m_.group(0)), body)
    for term, en in KEY_TERMS:
        bold = f"\\textbf{{{term}}}（{en}）"
        assert t.count(bold) == 1, bold
        assert body.index(term) == body.index(bold) + len("\\textbf{"), term
    for words in ("（蓝色）", "灰色点线"):                     # a stock of money: MONEY blue (STYLE §7)
        assert words in t, words
    for bad in ("紫色", "橙色", "琥珀色"):
        assert bad not in t, bad
    print("ok " + "，".join(f"{w_} {t.count(w_)}" for w_ in MARKERS))


def main() -> None:
    df = _rows()
    F, Y, Q = facts(), years(), quotes()
    check_readings(df)
    check_text()
    example_usdc(F)
    example_limit(F)
    for part in (guide, opening, world, functions, bitcoin, salvador, stable, cbdc, debate, sources_box, legacy,
                 takeaways, answers, ending, headings, clauses):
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
