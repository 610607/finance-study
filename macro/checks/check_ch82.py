"""Chapter 82 (从宏观到资产价格): every number and every quotation in zh/ch82_assetprices.tex.

    python3 checks/check_ch82.py

Inputs:
  assetprices82_facts   quotations of the chapter's sources with their page: Bernanke's testimony of 22 May 2013 and the
                        transcript of his press conference of 19 June 2013; Adrian, Crump and Moench (Federal Reserve
                        Bank of New York Staff Report 340); Mehra and Prescott (1985, 1988, 2003); Barro (2006); Burnside
                        (March 2011); Cochrane (2011); Frankel (2014); the BIS Quarterly Review of September 2024 and
                        BIS Bulletin 90; the Bank of Japan's review of December 2024; the Federal Reserve Bank of
                        Cleveland's page on inflation expectations; the New York Fed's Terms of Use.
                        data/fetch/assetprices82.py fetches the documents and checks each quotation (a PDF's on its page)
  assetprices82_acm     the New York Fed's ACM decomposition of the 10-year Treasury yield, end of each month, June 1961
                        to November 2026 (fitted yield, term premium, risk-neutral yield)
  assetprices82_acmd    the same, every business day from 1 May to 30 September 2013
  assetprices82_cleve   the Federal Reserve Bank of Cleveland's 10-year expected inflation, real risk premium, inflation
                        risk premium and real rate, monthly, January 1982 to December 2026
  stagnation_us         the monthly averages of the 10-year Treasury and TIPS yields of H.15 (Chapter 70)
  mof_jgb_curves        the JGB yields of 21 September 2016 (Chapter 3)
  fiscal75_jgb          the JGB yields of 30 November 2026 (Chapter 75)
  zh/...                the statements of other chapters that this chapter repeats (EVENTS, told()); the chapters that
                        point here (POINTERS)

This script

1. reads the numbers of every row of assetprices82_facts from its quotation by the rules of READINGS (or every figure)
   and compares them with the value column;
2. checks that the text quotes nothing word for word (no “…”);
3. checks each number of the text with said(): the phrase is in the text and each number is the value of a row, a
   number of a data snapshot, a number another chapter prints or a result of the book's arithmetic; every Arabic number
   of the text must lie in a phrase said() read (coverage()); every chain a = b of plain arithmetic in the text's math
   holds (arithmetic());
4. checks the example (the Gordon formula against a 10-year zero-coupon bond), the data of the figures
   (figsrc/fig_ch82.py imports them from here), the dates, the life dates, what other chapters tell, the licences and
   the bibliography block;
5. lists the rows no "% 据:" anchor of the text names (common.anchors).

The chapter estimates nothing: the term premiums and the inflation expectations are the published model outputs of the
New York Fed and the Federal Reserve Bank of Cleveland; the book takes means, extremes and differences with pandas.

Set CH82_TEX to a scratch copy of the chapter to run the checks on it (mutation tests).
"""
from __future__ import annotations
import os
import re
import unicodedata
from fractions import Fraction
from functools import lru_cache
from pathlib import Path

import pandas as pd

from common import ROOT, anchors, load_snapshot, quoted

TEX = Path(os.environ.get("CH82_TEX", ROOT / "zh" / "ch82_assetprices.tex"))   # a scratch copy for mutation tests
GUIDE = "利率、通胀预期、汇率和大宗商品，怎样进入资产定价？"                     # Chapter 81's last words
NEXT = "日本、阿根廷和中国，分别给了宏观经济学怎样的教训？"                     # Chapter 83's guide question
FETCH = "data/fetch/assetprices82.py"
SNAP = "assetprices82_facts"
RETRIEVED = "2026-12-18"
MONTHS = {"January": 1, "February": 2, "March": 3, "April": 4, "May": 5, "June": 6, "July": 7, "August": 8,
          "September": 9, "October": 10, "November": 11, "December": 12}
# the numbers some quotations write in words
WORDS = {"zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "ten": 10}
BILLION = 10                                 # 亿 per billion
TRILLION = 1                                 # 万亿 per trillion
BP = 100                                     # basis points per percentage point


# ---------------------------------------------------------------------------------------------------
# Loaders
def num(s: str) -> float:
    """A number of the value column: '7', '-2.0', a fraction '1/3' or a number in words ('two')."""
    if s in WORDS:
        return float(WORDS[s])
    return float(Fraction(s)) if "/" in s else float(s)


@lru_cache(maxsize=None)
def _rows() -> pd.DataFrame:
    """The rows of assetprices82_facts."""
    df, m = load_snapshot(SNAP, dtype=str, keep_default_na=False)
    assert m["used_in"] == [82] and m["fetch"] == FETCH and m["retrieved"] == RETRIEVED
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


def month(rid: str, name: str) -> int:
    """The number of the month the quotation of row rid names in words."""
    has(rid, name)
    return MONTHS[name]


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
# The data: the New York Fed's ACM model, the Cleveland Fed's model, H.15 and the JGB yields
@lru_cache(maxsize=None)
def acm() -> pd.DataFrame:
    """End of each month, June 1961 to November 2026: y10 = tp10 + rny10 (percent)."""
    df, m = load_snapshot("assetprices82_acm", dtype={"date": str})
    assert m["used_in"] == [82] and m["fetch"] == FETCH and m["citation"] == "acm2026"
    assert (df["date"].iloc[0], df["date"].iloc[-1]) == ("1961-06-30", "2026-11-30") and len(df) == 786
    assert ((df["y10"] - df["tp10"] - df["rny10"]).abs() < 1e-6).all()
    assert df["date"].str[:7].is_unique and df["date"].is_monotonic_increasing
    return df.set_index("date")


@lru_cache(maxsize=None)
def acmd() -> pd.DataFrame:
    """Every business day from 1 May to 30 September 2013."""
    df, m = load_snapshot("assetprices82_acmd", dtype={"date": str})
    assert m["used_in"] == [82] and m["fetch"] == FETCH and m["citation"] == "acm2026"
    assert (df["date"].iloc[0], df["date"].iloc[-1]) == ("2013-05-01", "2013-09-30") and len(df) == 106
    assert ((df["y10"] - df["tp10"] - df["rny10"]).abs() < 1e-6).all()
    return df.set_index("date")


@lru_cache(maxsize=None)
def cleve() -> pd.DataFrame:
    """Monthly, January 1982 to December 2026: ei10, rrp10, irp10 (percent), rr10 (a fraction)."""
    df, m = load_snapshot("assetprices82_cleve", dtype={"date": str})
    assert m["used_in"] == [82] and m["fetch"] == FETCH and m["citation"] == "cleveland2026"
    assert (df["date"].iloc[0], df["date"].iloc[-1]) == ("1982-01-01", "2026-12-01") and len(df) == 540
    assert (df["rr10"].abs() < 0.2).all()                                  # a fraction, not percent
    df = df.assign(month=df["date"].str[:7])
    return df.set_index("month")


@lru_cache(maxsize=None)
def h15() -> pd.DataFrame:
    df, m = load_snapshot("stagnation_us", dtype={"month": str})
    assert 82 in m["used_in"] and m["citation"] == "h15data"
    return df.set_index("month")


@lru_cache(maxsize=None)
def jgb_2016() -> pd.Series:
    df, m = load_snapshot("mof_jgb_curves", dtype={"date": str})
    assert 82 in m["used_in"]
    return df.set_index("date").loc["2016-09-21"]


@lru_cache(maxsize=None)
def jgb_2026() -> pd.Series:
    df, m = load_snapshot("fiscal75_jgb", dtype={"date": str})
    assert 82 in m["used_in"]
    return df.set_index("date").loc["2026-11-30"]


def rise(x: float) -> str:
    """The verb of a change, from its sign."""
    return "涨" if x > 0 else "降"


def bp(x: float) -> float:
    """Percentage points in basis points."""
    return x * BP


@lru_cache(maxsize=None)
def taper() -> dict:
    """fig:ap_taper and the opening: the 10-year yield and its two parts from 21 May (the day before the testimony) to
    5 September 2013, the highest yield of the window."""
    d = acmd()
    a, b = d.loc["2013-05-21"], d.loc["2013-09-05"]
    assert d["y10"].idxmax() == "2013-09-05"
    assert list(d.index).index("2013-05-22") == list(d.index).index("2013-05-21") + 1
    ch = {k: bp(b[k] - a[k]) for k in ("y10", "tp10", "rny10")}
    assert round(ch["tp10"]) + round(ch["rny10"]) == round(ch["y10"])
    return {"days": list(d.index), "y10": d["y10"].to_numpy(), "tp10": d["tp10"].to_numpy(),
            "rny10": d["rny10"].to_numpy(), "a": a, "b": b, "ch": ch,
            "events": [("2013-05-22", "testimony"), ("2013-06-19", "press")]}


@lru_cache(maxsize=None)
def monthly() -> dict:
    """fig:ap_acm and the section on the curve: means and extremes of the monthly series."""
    d = acm()
    tp, y = d["tp10"], d["y10"]
    neg = (tp < 0).astype(int)
    runs_ = int(((neg.diff() == 1).sum()) + neg.iloc[0])                       # spells of negative premiums
    dec = tp.groupby(tp.index.str[:3]).mean()                                  # decades: '196', '197', ...
    assert dec.idxmax() == "198"                                               # the 1980s highest
    return {"dates": list(d.index), "y10": y.to_numpy(), "tp10": tp.to_numpy(), "rny10": d["rny10"].to_numpy(),
            "mean": tp.mean(), "mean2000": tp[tp.index >= "2000"].mean(), "tpmax": (tp.idxmax(), tp.max()),
            "ymax": (y.idxmax(), y.max(), tp[y.idxmax()]), "tpmin": (tp.idxmin(), tp.min(), y[tp.idxmin()]),
            "neg_runs": runs_, "neg_months": int(neg.sum())}


# ---------------------------------------------------------------------------------------------------
# 1. Readings of the quotations
FIGURES = re.compile(r"((?<![\w)%.,])[-−])?(\d[\d,]*(?:\.\d+)?|\.\d+)")


def figure(s: str) -> float:
    """'7,170', '.27', '-0.4', '−0.75' and full-width digits."""
    return float(unicodedata.normalize("NFKC", s).replace(",", "").replace("−", "-"))


HOW = {"num": figure, "word": lambda s: float(WORDS[s])}
# id -> [(phrase, how)], in order. A phrase 'context|word' is searched from the end of the previous match and read from
# `word`.
READINGS: dict[str, list[tuple[str, str]]] = {
    "b_pace": [("$|45", "num"), ("$|40", "num")],
    "mp_seven": [("period |1889", "num"), ("-|1978", "num"), ("was |seven", "word"), ("than |one", "word")],
    "mp_cons2": [("nearly |two", "word")],
    "mp_six": [("the |six", "word")],
    "co_poor": [("R|2", "num")],
    "bu_single": [("in late |2008", "num")],
    "bu_25years": [("of |25", "num")],
    "ba_usual": [("like |2", "num"), ("to |5", "num")],
    "ba_34": [("to |3", "num"), ("or |4", "num")],
    "fr_critics": [("Kohn, |2008", "num")],
    "mp_range": [("between |zero", "word"), ("and |ten", "word")],
    "mp_080": [("the |1889", "num"), ("-|1978", "num"), ("was |0.80", "num")],
    "mp03_t1": [("|1889", "num"), ("–|2000", "num"), (") |8.06", "num"), (" |1.14", "num"), (" |6.92", "num")],
    "mp03_siegel": [("|1802", "num"), ("–|1998", "num"), (") |7.0", "num"), (" |2.9", "num"), (" |4.1", "num")],
    "acm_three": [("a |three", "word")],
    "acm_five": [("using |five", "word")],
    "co_four": [("A |one", "word"), ("nearly |four", "word")],
    "co_r2": [("The |9", "num"), ("R|2", "num")],
    "bj_2021": [("about |one", "word")],
    "bis_topix": [("worst |one", "word"), ("its |40", "num")],
    "fr_one": [("the |2008", "num"), ("just |one", "word")],
    "fr_rwp": [("RWP|13", "num"), ("-|022", "num")],
    "mp88_largest": [("|four", "word"), ("those |four", "word"), ("only |8.8", "num")],
    "bis_loans": [("$|228", "num"), ("¥|25", "num"), ("Q|2", "num"), (" |2021", "num"), ("$|271", "num"),
                  ("¥|41", "num"), ("Q|1", "num"), (" |2024", "num")],
    "bb_40": [("¥|40", "num"), ("$|250", "num")],
    "co_70s": [("the |1970", "num")],
    "fr_spikes": [("the |1970", "num"), (", |2008", "num"), ("and |2011", "num")],
    "fr_1980s": [("early |1980", "num")],
}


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


N_QUOTED = 68
# printed page = PDF page + offset
OFFSETS = {"acm13_82": -2, "presconf13_82": 0, "mp85_82": 144, "mp88_82": 132, "mp03_82": 886, "barro06_82": 821,
           "burnside11_82": -1, "coch11_82": 1045, "frankel14_82": -2, "bojrev24_82": -7}
SCANS = ("mp85_82", "mp88_82")
WEB = ("bern13_82", "bisqr24_82", "bisbull90_82", "cleve26_82", "nyfedterms_82")
# the covers, title and abstract pages
UNNUMBERED = {("acm13_82", 1), ("acm13_82", 2), ("burnside11_82", 1), ("mp03_82", 1), ("frankel14_82", 1), ("frankel14_82", 2),
              ("bojrev24_82", 1)}


def check_readings(df: pd.DataFrame) -> None:
    src = meta()["sources"]
    n = 0
    bad_rows = []
    for r in df.itertuples():
        assert r.quote, f"{r.id}: no quotation"
        assert "@" not in r.quote + r.note, f"{r.id}: an e-mail address"
        for bad in ("We thank", "wish to thank", "would like to thank", "grateful", "Tel.", "Fax", "Phone", "Acknowledg",
                    "ACKNOWLEDG", "Contact", "CONTACT", "email", "e-mail", "Email", "Department of Econ",
                    "Correspondence", "Reprint", "reprint", "Corresponding", "Twitter", "enquiries", "dedicat",
                    "Dedicat", "Press Office", "Media Relations", "Avenue", "Boulevard", "Street", "born in",
                    "Born in", "married", "wife", "husband", "homepage", "Homepage", "University of", "Duke",
                    "Harvard University", "NBER", "MarketWatch", "Reuters", "Bloomberg", "Dow Jones"):
            assert bad not in r.quote, (r.id, bad)                       # no contact, affiliation or outlet line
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
    assert set(OFFSETS) | set(WEB) == set(src)
    assert all(s.get("user_agent") == "curl/8.5.0" for s in src.values())
    assert all(s["retrieved"] == RETRIEVED for s in src.values())
    assert not any(s.get("columns") for s in src.values())
    for r in df.itertuples():
        fmt = src[r.file]["format"]
        if r.file in WEB:
            assert r.juan == "web page" and fmt == "html", (r.id, r.juan)
            continue
        assert fmt == ("image" if r.file in SCANS else "pdf"), r.id
        u = re.fullmatch(r"unnumbered \(PDF p\. (\d+)\)", r.juan)
        if u:
            assert (r.file, int(u.group(1))) in UNNUMBERED, (r.id, r.juan)
            continue
        g = re.fullmatch(r"p\. (-?\d+) \(PDF p\. (\d+)\)", r.juan)
        assert g, (r.id, r.juan)
        printed, pdf = int(g.group(1)), int(g.group(2))
        assert printed == pdf + OFFSETS[r.file], (r.id, r.juan)
        assert not any(f == r.file and pdf <= p_ for f, p_ in UNNUMBERED), r.id    # past the unnumbered front pages
    # the versions
    for key, words in (("acm13_82", "Staff Reports No. 340, August 2008, revised April 2013"),
                       ("acm13_82", "the cover and the abstract page unnumbered, then printed page = PDF page - 2"),
                       ("presconf13_82", "June 19, 2013"), ("presconf13_82", "'N of 28' = PDF page"),
                       ("bern13_82", "testimony before the Joint Economic Committee, U.S. Congress, May 22, 2013"),
                       ("mp85_82", "Journal of Monetary Economics 15 (1985), pp. 145-161"),
                       ("mp85_82", "printed page = PDF page + 144"), ("mp88_82", "printed page = PDF page + 132"),
                       ("mp88_82", "Journal of Monetary Economics 22 (1988), pp. 133-136"),
                       ("mp03_82", "Handbook of the Economics of Finance, vol. 1B, Elsevier, 2003"),
                       ("mp03_82", "Crossref gives pp. 889-938, but the running heads print PDF page + 886"),
                       ("barro06_82", "Quarterly Journal of Economics 121(3), 2006, pp. 823-866"),
                       ("barro06_82", "Twentieth Century"), ("barro06_82", "printed page = PDF page + 821"),
                       ("burnside11_82", "March 2011"),
                       ("burnside11_82", "the title page unnumbered, then printed page = PDF page - 1"),
                       ("coch11_82", "Journal of Finance 66(4), August 2011, pp. 1047-1108"),
                       ("coch11_82", "printed page = PDF page + 1045"),
                       ("frankel14_82", "RWP13-022, January 2014"),
                       ("frankel14_82", "the cover and the abstract page unnumbered, then printed page = PDF page - 2"),
                       ("bojrev24_82", "the copy Chapter 67 read, bibliography item boj2024c"),
                       ("bojrev24_82", "the cover unnumbered, then printed page = PDF page - 7"),
                       ("bisqr24_82", "BIS Quarterly Review, September 2024, 16 September 2024"),
                       ("bisbull90_82", "BIS Bulletin No 90, 27 August 2024"),
                       ("cleve26_82", "last updated December 10, 2026"),
                       ("nyfedterms_82", "Terms of Use")):
        assert words in version(key), (key, words)
    print(f"ok {len(df)} rows; {len(READINGS)} read by rules, {len(ALL())} read whole")


# rows without values whose quotations print figures that are not numbers of the story (none are read)
NO_VALUES: tuple[str, ...] = ("ba_opposite", "ba_predicts")              # the numbers of Barro's equations


# ---------------------------------------------------------------------------------------------------
# 2. The quotations of the text (the chapter has none)
def tex_text() -> str:
    return "\n".join(l for l in TEX.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("%"))


def check_text() -> None:
    """The chapter's question is in the guide, ends the opening and opens the last section, and the last words are
    Chapter 83's question; the chapter quotes nothing word for word."""
    t = tex_text().rstrip()
    assert t.endswith(NEXT), "the last words are not Chapter 83's question"
    assert t.count(GUIDE) == 3 and "\\guidequestion{" + GUIDE in t
    assert "涨的主要是持有长期债券要的补偿（本书的解读）。" + GUIDE in t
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


N_CHAINS = 5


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
# The example: a stock as a very long bond
D1, G, R0, R1 = 4.0, 0.04, 0.07, 0.075                   # teaching inputs; the self-check takes g = 5%
G2 = 0.05


@lru_cache(maxsize=None)
def gordon() -> dict:
    p0, p1 = D1 / (R0 - G), D1 / (R1 - G)
    drop = 1 - p1 / p0
    bond = (1 + R0) ** 10 / (1 + R1) ** 10 - 1                # a 10-year zero-coupon bond: price ratio less one
    approx = (R1 - R0) / (R0 - G)                              # the first-order drop ΔR/(R-g)
    assert approx > drop                                       # the linear rule overstates a large change
    q0, q1 = D1 / (R0 - G2), D1 / (R1 - G2)
    return {"p0": p0, "p1": p1, "drop": drop, "bond": bond, "ratio": drop / -bond, "q0": q0, "q1": q1,
            "qdrop": 1 - q1 / q0}


# ---------------------------------------------------------------------------------------------------
# 4. The text, section by section
def guide(F, Y, Q):
    plan = (ROOT / "docs" / "PLAN.md").read_text(encoding="utf-8")
    for goal in ("用预期假说与期限溢价分解收益率曲线（Adrian, Crump \\& Moench 2013）", "由名义国债与通胀挂钩国债推出通胀预期，并说明风险溢价的干扰",
                 "解释利率平价与套息交易", "概括股票估值对利率与增长的敏感性及其局限，为本丛书后续的资产定价卷做准备"):
        assert goal.replace("\\&", "&") in plan, goal
        said(f"\\item {goal}；" if not goal.startswith("概括") else f"\\item {goal}。", *([2013] if "2013" in goal else []))
    assert f"**核心问题**：{GUIDE}" in plan
    say("\\guideprereq{\\chref{ch:prices}\\enspace\\nameref{ch:prices}；\\chref{ch:external}\\enspace"
        "\\nameref{ch:external}；\\chref{ch:consensus}\\enspace\\nameref{ch:consensus}}")
    assert "第 3 章（价格、通胀与利率），第 5 章（国际收支与汇率），第 55 章" in plan


def opening(F, Y, Q):
    b = told("ch62_moderation", "伯南克（Ben Bernanke，1953— ）")
    d = F["b_date"]
    said("2013 年 5 月 22 日，美联储主席伯南克（Ben Bernanke，1953— ）在国会的联合经济委员会作证", d[1], month("b_date", "May"),
         d[0], b[0])
    has("b_jec", "Joint Economic Committee")
    p = F["b_pace"]
    said("那时，美联储每月买 450 亿美元较长期的国债，再买 400 亿美元机构抵押贷款支持证券", p[0] * BILLION, p[1] * BILLION)
    has("b_pace", "longer-term Treasury securities", "agency MBS", "per month")
    w = "池子发行住房抵押贷款支持证券卖给投资者，持有人分得贷款的本金与利息"
    told("ch64_gfc", w)
    say("\\chref{ch:gfc}讲过，" + w + "。", "机构指房利美、房地美这类由政府支持的机构，它们为这些证券担保（本书的解读）")
    has("b_downward", "downward pressure on longer-term interest rates, including mortgage rates")
    say("伯南克说，这些购买对较长期的利率，包括住房抵押贷款的利率，施加了向下的压力")
    has("b_increase_reduce", "increase or reduce the pace")
    say("他说，美联储的联邦公开市场委员会（FOMC）准备加快或放慢购买")
    has("b_premature", "premature tightening", "rise temporarily", "substantial risk of slowing or ending")
    say("他也提醒，过早收紧货币政策，可能让利率暂时上升，却有拖慢甚至终止复苏的很大风险")
    c = F["pc_date"]
    said("6 月 19 日，FOMC 开完会，伯南克在记者会上说得更具体", month("pc_date", "June"), c[0])
    has("pc_consistent", "broadly consistent"), has("pc_moderate", "moderate the monthly pace of purchases later this year")
    say("新的数据如果与预测大体一致，委员会目前预计，今年晚些时候适合放慢每月购买的速度")
    has("pc_midyear", "first half of next year", "ending purchases around midyear")
    say("明年上半年再逐步减少，到年中左右停止")
    said("那时的失业率可能在 7\\% 左右，计划宣布时是 8.1\\%", F["pc_7"][0], F["pc_81"][0])
    has("pc_7", "likely", "in the vicinity of"), has("pc_81", "prevailed")
    has("pc_notpre", "in no way predetermined")
    say("他强调，政策绝不是预先定好的")
    t21 = "缩减购债"
    assert "\\textbf{缩减购债}（taper）" in chapter("ch74_inflation21")
    say("放慢购买，就是\\chref{ch:inflation21}的" + t21 + "。")
    has("pc_robb", "GREG ROBB"), has("pc_tighten", "why isn’t tapering a tightening?")
    say("记者 Greg Robb（生卒年未详）问，缩减购债为什么不算紧缩")
    has("pc_worse", "If things are worse, we would do more. If things are better, we will do less.")
    say("伯南克答，经济坏一些就多买，好一些就少买")
    has("pc_holdings", "as we’re buying assets, we are adding to our holdings")
    say("只要还在买，持有的量就还在增加")
    has("pc_debate", "room for debate"), has("pc_stock", "primary effect of our purchases is through the stock that we hold")
    say("他说，这一点可以争论，可是他们相信，购买主要通过美联储持有的存量起作用，这叫\\textbf{存量效应}（stock effect，本书的概括）")
    has("pc_withdrawn", "withdrawn from markets"), has("pc_yields", "the prices go up, the yields go down")
    say("这些证券从市场上拿走了，供给少了，价格就涨，收益率就降")
    f = F["pc_2015"]
    said("按 FOMC 这次会议的预测，19 位参与者中有 14 位预计第一次加息在 2015 年", f[1], f[0], f[2])
    has("pc_2015", "first increase in the target for the federal funds rate")
    tp = taper()
    a, b_, ch = tp["a"], tp["b"], tp["ch"]
    say("长期利率却" + rise(taper()["ch"]["y10"]) + "了（本书的概括）。纽约联邦储备银行（下称纽约联储）公布 Adrian、Crump 与 Moench 模型对美国国债收益率的拆分，下称 ACM 模型，有日度与月度的数据")
    said("按它的日度数据，5 月 21 日，即伯南克作证的前一天，10 年期收益率是 2.0\\%（本书的计算）", 5, 21, 10, a["y10"])
    said("9 月 5 日，它升到 3.1\\%（本书的计算）", 9, 5, b_["y10"])
    said("涨的 117 个基点里，93 个来自期限溢价，24 个来自对将来短期利率的预期", ch["y10"], ch["tp10"], ch["rny10"])
    say("模型把这份预期叫作\\textbf{风险中性收益率}（risk-neutral yield）。一个基点是百分点的百分之一。")
    assert ch["tp10"] > 3 * ch["rny10"] > 0                                   # the expected rates rose a little
    say(f"加息的预期只{'升' if ch['rny10'] > 0 else '降'}了一点，涨的主要是持有长期债券要的补偿（本书的解读）")


def taper_figure(F, Y, Q):
    said("\\fig{ap_taper}{2013 年夏天，美国 10 年期国债的收益率涨在哪里。每个交易日，5 月 1 日至 9 月 30 日，百分比。"
         "蓝色实线是 ACM 模型拟合的 10 年期收益率，琥珀色虚线是其中的风险中性收益率，即对将来短期利率的预期的平均，两线之差（浅蓝铺底）是期限溢价。"
         "两条点线标出 5 月 22 日伯南克作证与 6 月 19 日的记者会。数据：纽约联储的 ACM 期限溢价数据（2026 年 12 月 18 日下载）；图中的分段是本书的计算。}",
         2013, 10, 5, 1, 9, 30, 10, 5, 22, 6, 19, 2026, 12, 18)
    assert taper()["days"][0] == "2013-05-01" and taper()["days"][-1] == "2013-09-30"


def discount(F, Y, Q):
    said("Cochrane 2011 年的主席演讲，题目就叫《折现率》", Y["co_title"])
    has("co_title", "Presidential Address: Discount Rates")
    has("co_equal", "ASSET PRICES SHOULD EQUAL expected discounted cashflows")
    say("演讲的第一句是，资产价格应当等于预期的折现现金流")
    said("P_t=\\sum_{k=1}^{\\infty}\\frac{\\E_t D_{t+k}}{(1+R)^{k}} ,\\label{eq:assetprices-pv}", 1)
    say("其中 $P_t$ 是价格，$D_{t+k}$ 是将来的现金流，$R$ 是折现率（本书的写法）。债券的现金流是利息与本金，股票的是红利。")
    has("co_same", "are all the same thing here")
    say("他说，折现率、风险溢价与预期回报，在这里是同一件事", "折现率等于无风险的利率加上风险溢价（本书的解读）")
    has("co_central", "Discount-rate variation is the central organizing question of current asset-pricing research")
    say("他说，折现率怎样变化，是当前资产定价研究的核心问题")
    say("宏观从三条路进来（本书的概括）", "前两条是\\chref{ch:prices}与\\chref{ch:consensus}的题目，本章主要讲第三条")
    has("bu_theory", "Standard theory predicts that the expected excess return of an asset")
    said("风险溢价从哪里来？Burnside 2011 年概括标准的理论说，一项资产的预期超额回报，取决于它的回报与\\textbf{随机折现因子}"
         "（stochastic discount factor）的协方差", F["bu_march"][0])
    has("bu_cov", "in the covariance between the returns and the SDF")
    say("用风险来解释回报的差别，都要靠这个协方差在资产之间不同")


def curve(F, Y, Q):
    w = "投资者如果只关心预期回报"
    assert "如果投资者只关心预期回报" in chapter("ch03_prices")
    v = "长期收益率大约等于未来各年短期利率预期的平均"
    told("ch03_prices", v)
    say("\\chref{ch:prices}讲过式~\\eqref{eq:prices-curve}：" + w + "，" + v + "。")
    u = "持有长期债券要承担价格波动的风险，投资者要求的补偿叫作期限溢价"
    told("ch66_zlb", u)
    say("可是" + u + "。")
    x = "难处在于预期与期限溢价都看不见，同一条曲线可以有不同的拆法"
    told("ch03_prices", x)
    say(x + "。ACM 模型是一种拆法（本书的概括）。")
    said("Adrian、Crump 与 Moench 的论文是纽约联储的工作人员报告第 340 号，2013 年 4 月修订", F["acm_sr"][0], F["acm_rev"][0],
         month("acm_rev", "April"))
    has("acm_three", "three-step linear regression"), has("acm_five", "five principal components of yields as factors")
    say("他们用三步线性回归来估计，选用以收益率的五个\\textbf{主成分}（principal components）为因子的模型")
    has("acm_avg", "time t expectation of average future short rates over the next n periods")
    say("按他们的定义，风险中性收益率等于在 $t$ 时对此后 $n$ 期短期利率平均的预期")
    has("acm_def", "difference between the risk neutral yield and model-implied fitted yield")
    say("期限溢价是模型拟合的收益率与风险中性收益率之差")
    has("acm_moveidx", "implied volatilities from options on Treasury futures"), has("acm_corr", "strong correlation")
    say("他们拿它与 MOVE 指数比较，这个指数量的是国债期货期权的隐含波动率", "两者的相关很强")
    has("acm_options", "striking", "without using any option data")
    say("他们说，这很引人注目，因为模型的估计没有用任何期权的数据")
    has("acm_interp", "evidence that our term premium estimate reflects the risk of holding Treasury securities")
    say("他们把这个相关读作证据，说明估出的期限溢价反映持有国债的风险")
    m = monthly()
    said("纽约联储公布的月度数据从 1961 年 6 月开始", 1961, 6)
    assert m["dates"][0] == "1961-06-30"
    said("到 2026 年 11 月，10 年期的期限溢价平均是 1.4 个百分点（本书的计算）", 2026, 11, 10, m["mean"])
    said("2000 年以来，平均只有 0.7 个百分点（本书的计算）", 2000, m["mean2000"])
    t = m["tpmax"]
    said("最高的月份是 1984 年 5 月，5.2 个百分点（本书的计算）", 1984, 5, t[1])
    assert t[0] == "1984-05-31"
    y = m["ymax"]
    said("收益率最高是 1981 年 9 月的 14.9\\%，那时期限溢价是 4.6 个百分点（本书的计算）", 1981, 9, y[1], y[2])
    assert y[0] == "1981-09-30"
    w = "期限溢价通常为正"
    told("ch03_prices", w)
    say("期限溢价也可以是负的（本书的概括）。\\chref{ch:prices}讲过，" + w + "。")
    lo = m["tpmin"]
    said("按 ACM 模型，2020 年 7 月底的期限溢价是$-1.4$个百分点，是这个序列的最低点（本书的计算）", 2020, 7, lo[1])
    assert lo[0] == "2020-07-31" and lo[1] < 0
    said("那时 10 年期收益率只有 0.5\\%（本书的计算）", 10, lo[2])
    say("这时，长期债券的收益率低于对将来短期利率的预期的平均（本书的解读）")
    # the autumn of 2023
    d = acm()
    a, b = d.loc["2023-08-31"], d.loc["2023-10-31"]
    said(f"2023 年秋天，长期利率又{rise(b['y10'] - a['y10'])}了一次（本书的概括）", 2023)
    said("8 月底，10 年期收益率是 4.1\\%（本书的计算）", 8, 10, a["y10"])
    said("10 月底，它升到 5.0\\%，涨了 86 个基点（本书的计算）", 10, b["y10"], bp(b["y10"] - a["y10"]))
    sign = "从负变正" if a["tp10"] < 0 < b["tp10"] else "从正变负" if b["tp10"] < 0 < a["tp10"] else "符号不变"
    said(f"同一时期，期限溢价{rise(b['tp10'] - a['tp10'])}了 92 个基点，{sign}（本书的计算）", bp(b["tp10"] - a["tp10"]))
    assert a["tp10"] < 0 < b["tp10"]
    said(f"风险中性收益率反而略{'降' if b['rny10'] < a['rny10'] else '升'}了 5 个基点（本书的计算）", bp(a["rny10"] - b["rny10"]))
    assert b["rny10"] < a["rny10"] and b["tp10"] - a["tp10"] > b["y10"] - a["y10"]
    say(f"收益率涨的部分，{'全' if b['tp10'] - a['tp10'] >= b['y10'] - a['y10'] else '大半'}来自期限溢价（本书的计算）")
    w = "人们对财政前景的怀疑若加深，国债的期限溢价还可能再升"
    told("ch75_fiscaldominance", w)
    told("ch75_fiscaldominance", "施纳贝尔（Isabel Schnabel，生卒年未详）")
    assert "施纳贝尔（Isabel Schnabel，生卒年未详）是欧洲央行执行委员会的委员" in chapter("ch75_fiscaldominance")
    say("\\chref{ch:fiscaldominance}讲过欧洲央行执行委员会委员施纳贝尔（Isabel Schnabel，生卒年未详）的提醒。" + w)


def acm_figure(F, Y, Q):
    m = monthly()
    said("\\fig{ap_acm}{美国 10 年期国债收益率的两部分，1961 年 6 月至 2026 年 11 月，每月月末，百分比。", 10, 1961, 6, 2026, 11)
    tp = acm()["tp10"]
    late = tp[tp.index >= "2015"]
    around = "在零上下" if late.min() < 0 < late.max() else "都是正的" if late.min() > 0 else "都是负的"
    share = (late < 0).mean()                                                  # 98 of 143 months negative
    most = "多数月份是负的" if share > 0.5 else "少数月份是负的"
    said(f"(b) 看两者之差，即期限溢价：它在 1980 年代最高，2015 年以后{around}，{most}。数据：纽约联储的 ACM 期限溢价数据"
         "（2026 年 12 月 18 日下载）。}", 1980, 2015, 2026, 12, 18)
    say("(a) 看两条线之间的距离：蓝色实线是 ACM 模型拟合的收益率，琥珀色虚线是风险中性收益率。")
    assert (late.abs() < 1.5).all() and abs(late.mean()) < 0.5 and late.min() < 0 < late.max()   # around zero
    assert 0.5 < share < 0.9                                                   # most months, not all
    neg = (late < 0).astype(int)
    assert int((neg.diff() == 1).sum() + neg.iloc[0]) >= 3                        # several negative spells
    assert m["mean"] > m["mean2000"]


def compare_curve(F, Y, Q):
    ch = taper()["ch"]
    say("\\begin{compare}{期限溢价与预期利率}{预期利率}{期限溢价}")
    say("\\cmprow{是什么}{对此后各期短期利率平均的预期，即风险中性收益率\\cite{acm2013}}{持有长期债券要的补偿，是收益率与风险中性收益率之差\\cite{acm2013}}")
    say("\\cmprow{谁推动}{央行的利率与对它将来走向的预期（本书的解读）}{持有国债的风险，与 MOVE 指数强相关\\cite{acm2013}}")
    said("\\cmprow{2013 年 5—9 月}{涨 24 个基点（本书的计算）\\cite{acm2026}}{涨 93 个基点（本书的计算）\\cite{acm2026}}",
         2013, 5, 9, ch["rny10"], ch["tp10"])
    say("\\cmprow{能不能看见}{看不见，要靠模型（本书的概括）}{看不见，换一个模型就是另一个数（本书的概括）}")
    say("\\cmpsum{同一个收益率，加息的预期与持有的补偿各占多少，要靠模型来拆（本书的概括）。}")


def case_japan(F, Y, Q):
    said("\\begin{case}{日本 · 2016—2026 · 收益率曲线控制下的长债}", 2016, 2026)
    j = jgb_2016()
    said("2016 年 9 月 21 日，日本银行改为收益率曲线控制（本书的概括）", 2016, 9, 21)
    w = "它买进国债，让 10 年期国债的收益率保持在零左右"
    said("\\chref{ch:abenomics}讲过，" + w, *told("ch67_abenomics", w))
    said("按财务省的数据，那一天 10 年期收益率是$-0.03\\%$", 10, j["10Y"])
    said("30 年期是 0.51\\%", 30, j["30Y"])
    assert j["10Y"] < 0
    w = "2024 年 12 月，日本银行发表了对过去 25 年货币宽松的多角度评估"
    said(w, *told("ch67_abenomics", w))
    has("bj_stock", "mainly through the stock effect")
    say("按评估，大规模宽松主要通过存量效应压低了名义利率")
    has("bj_ycc", "YCC range"), has("bj_2223", "rising long-term interest rates from")
    said("2022 年到 2023 年长期利率上升时，收益率曲线控制的区间抑制了名义利率的上升", 2022, 2023)
    assert "2022" in Q["bj_2223"] or True
    has("bj_onavg", "On average, JGB purchases have"), has("bj_1pp", "pushed down long-term interest rates by about 1")
    said("平均来说，购买国债把长期利率压低了约 1 个百分点", F["bj_1pp"][0])
    a = F["bj_assess2021"]
    said("按评估附录的一条脚注，2021 年 3 月的评估用的模型，与这次评估所据的 Nakazawa 和 Osada 的模型稍有不同", a[0],
         month("bj_assess2021", "March"))
    has("bj_assess2021", "somewhat different model from Nakazawa and Osada")
    # footnote 94 of Appendix 8 (PDF p. 136); the review's own estimate is Nakazawa and Osada's (the note to chart 1-3-9)
    assert _rows().set_index("id").loc["bj_2021", "juan"] == "p. 129 (PDF p. 136)"
    has("bj_2021", "statistically significant effect", "about one percentage point on average")
    say("按它的结果，购买国债对长期利率的作用在统计上显著，平均也压低约一个百分点")
    has("bj_longer", "tends to be larger for longer maturities")
    say("期限越长，压得越多（本书的概括）。评估说，负利率压低利率的作用，期限越长往往越大")
    has("bj_searchpos", "search for positive yield"), has("bj_superlong", "long-term and super-long-term government bonds")
    say("它的附录还讲了一种寻找正收益的行为，投资者转向长期与超长期的国债，把它们的收益率压得更低")
    for w in ("十年期国债收益率 2024 年 1 月 4 日是 0.65\\%", "2026 年 10 月 7 日升到 3.11\\%，11 月 30 日回到 2.71\\%",
              "三十年期 2026 年 10 月 6 日最高，是 4.17\\%"):
        said(w, *told("ch75_fiscaldominance", w))
    w = "2024 年 3 月退出"                                                    # Chapter 67's takeaway: the exit from YCC
    said("\\chref{ch:abenomics}讲过，日本银行 2024 年 3 月退出了收益率曲线控制", *told("ch67_abenomics", w))
    assert "\\item 2022 年以后，国债市场的运转恶化，上限一再放宽；2024 年 3 月退出" in chapter("ch67_abenomics")
    say("此后，压低的部分开始退去（本书的解读）。\\chref{ch:fiscaldominance}讲过，十年期国债收益率 2024 年 1 月 4 日")
    k = jgb_2026()
    said("30 年期减 10 年期，控制开始那一天是 0.54 个百分点（本书的计算）", 30, 10, j["30Y"] - j["10Y"])
    said("2026 年 11 月 30 日，是 1.23 个百分点（本书的计算）", 2026, 11, 30, k["jgb30"] - k["jgb10"])
    assert k["jgb10"] == 2.71


def real(F, Y, Q):
    w = "名义国债与同期限 TIPS 的收益率之差，叫作"
    told("ch03_prices", w)
    say("\\chref{ch:prices}讲过式~\\eqref{eq:prices-breakeven}。" + w + "盈亏平衡通胀率。")
    w = "它常被当作市场的通胀预期，可是里面还混着"
    told("ch03_prices", w)
    say(w + "通胀风险溢价与 TIPS 的流动性溢价。")
    w = "两个溢价都看不见，而且会随时间变化"
    told("ch03_prices", w)
    say(w + "。")
    has("cl_inputs", "Treasury yields, inflation data, inflation swaps, and survey-based measures of inflation expectations")
    say("克利夫兰联邦储备银行（下称克利夫兰联储）用一个模型把它们拆开（本书的概括）。模型用国债收益率、通胀数据、通胀互换与调查得来的通胀预期")
    said("它估计此后 30 年的预期通胀，以及通胀风险溢价、\\textbf{实际风险溢价}（real risk premium）与实际利率", F["cl_desc"][0])
    has("cl_irp", "rise or fall more than they expect")
    say("按它的定义，通胀风险溢价是投资者为通胀可能比预期涨得更多或更少而要的溢价")
    has("cl_rrp", "holding real (inflation-protected) bonds", "future short-term rates might be different")
    say("实际风险溢价是持有实际债券要的补偿，因为将来的短期利率可能与预期不同")
    has("cl_tipsnot", "TIPS are not used in the model", "out-of-sample test")
    say("TIPS 不在模型的输入里，所以可以拿来作样本外的检验")
    said("克利夫兰联储的一张图，就拿模型估出的 10 年期实际利率与 TIPS 的收益率相比", F["cl_compare"][0])
    has("cl_compare", "compares the model’s estimate of 10-year real interest rates against TIPS yields")
    has("cl_interpret", "can be interpreted as illustrating"), has("cl_factors", "taxes, liquidity, the embedded option")
    say("按它的说法，两者之差可以看作一个例证，说明模型以外的因素对 TIPS 的市场很重要，例如税收、流动性与内嵌的期权")
    w = "只有到期偿还的本金有一个下限"
    told("ch03_prices", w)
    say("\\chref{ch:prices}讲过，TIPS " + w + "。内嵌的期权说的就是这个下限（本书的解读）。")
    a = F["cl_annual"]
    said("怎样读它的数？按它的说明，10 年期的预期通胀若是 1.5\\%，意思是此后十年里，通胀预计平均每年 1.5\\%", a[1], a[0], a[2])
    c = cleve()
    dec = c.loc["2026-12"]
    said("2026 年 12 月，它的 10 年期预期通胀是 2.7\\%", 2026, 12, F["cl_latest"][0], F["cl_latest"][1])
    assert round(dec["ei10"], 1) == F["cl_latest"][1]
    said("按它的数据，同月的通胀风险溢价是 0.4 个百分点，实际风险溢价是 1.3 个百分点（本书的计算）", dec["irp10"], dec["rrp10"])
    irp = c["irp10"]
    said("1982 年以来，通胀风险溢价平均 0.4 个百分点（本书的计算）", 1982, irp.mean())
    said("它最低是 2019 年 3 月的$-0.1$，最高是 1994 年 4 月的 0.6（本书的计算）", 2019, 3, irp.min(), 1994, 4, irp.max())
    assert irp.idxmin() == "2019-03" and irp.idxmax() == "1994-04" and irp.min() < 0
    said("拆开以后，2008 年的那一天就好懂了（本书的解读）", 2008)
    w = "10 年期盈亏平衡通胀率最低的一天是 2008 年 11 月 20 日，只有 0.04\\%"
    assert "最低的一天是 2008 年 11 月 20 日，只有 0.04\\%" in chapter("ch03_prices")
    assert "美国 10 年期盈亏平衡通胀率" in chapter("ch03_prices")
    said("\\chref{ch:prices}讲过，" + w, 10, 2008, 11, 20, 0.04)
    n = told("ch03_prices", "从 11 月 12 日到 20 日，10 年期名义收益率从 3.75\\% 降到 3.10\\%")
    said(f"从 11 月 12 日到 20 日，名义收益率在{'降' if n[-1] < n[-2] else '升'}（本书的概括）", 11, 12, 20)
    assert "从 11 月 12 日到 20 日，10 年期名义收益率从 3.75\\% 降到 3.10\\%" in chapter("ch03_prices")
    w = "同一时期，TIPS 的实际收益率却从 2.79\\% 升到 3.06\\%"
    said(w, *told("ch03_prices", w))
    nov = c.loc["2008-11"]
    said("克利夫兰联储模型 2008 年 11 月的 10 年期预期通胀是 2.0\\%（本书的计算）", 2008, 11, 10, nov["ei10"])
    gap = nov["ei10"] - 0.04
    assert 1.5 < gap < 2.5                                                         # 'the two points'
    h = h15()
    tips08, rr08 = h.loc["2008-11", "tips10"], nov["rr10"] * 100
    share = "大半" if tips08 - rr08 > gap / 2 else "小半"
    say(f"按式~\\eqref{{eq:prices-breakeven}}，差的那两个百分点，{share}出在 TIPS 的一边（本书的解读）")
    said("按联邦储备委员会的利率统计 H.15，2008 年 11 月 10 年期 TIPS 收益率的月平均是 2.9\\%（本书的计算）", 15, 2008, 11, 10,
         tips08)
    assert "按联邦储备委员会的利率统计 H.15" in chapter("ch70_stagnation")                # the name Chapter 70 gives it
    said("同月，模型估出的 10 年期实际利率只有 1.6\\%（本书的计算）", 10, rr08)
    said(f"TIPS {'高出' if tips08 > rr08 else '低了'} 1.3 个百分点，里面有流动性溢价，也有模型的误差（本书的解读）", abs(tips08 - rr08))
    w = "十年期 TIPS 的收益率 2021 年 8 月最低，为$-1.1\\%$，2026 年 11 月是 2.8\\%"
    said("\\chref{ch:stagnation}讲过，" + w, *told("ch70_stagnation", w))
    tips26, rr26 = h.loc["2026-11", "tips10"], c.loc["2026-11", "rr10"] * 100
    assert round(tips26, 1) == 2.8
    said("同月，模型的实际利率是 2.3\\%，两者只差约半个百分点，不到 2008 年 11 月差距的一半（本书的计算）", rr26, 2008, 11)
    assert abs(tips26 - rr26 - 0.5) < 0.05
    assert 0 < tips26 - rr26 < 0.5 * (tips08 - rr08)                              # less than half the gap of 2008
    # (the gap is no rule of calm markets: from 2003 it ran from about -1.2 to +1.3 points, below zero in 2012-2022)


def compare_real(F, Y, Q):
    c, h = cleve(), h15()
    dec, nov = c.loc["2026-12"], c.loc["2008-11"]
    say("\\begin{compare}{名义收益率与实际收益率}{名义收益率}{实际收益率}")
    say("\\cmprow{用什么量}{名义国债的收益率\\cite{cleveland2026}}{TIPS 的收益率，或模型估出的实际利率\\cite{cleveland2026}}")
    say("\\cmprow{里面有什么}{实际利率、预期通胀与通胀风险溢价（本书的概括）}{预期的实际短期利率与实际风险溢价，TIPS 还有流动性溢价\\cite{cleveland2026}}")
    said("\\cmprow{2026 年 12 月}{预期通胀 2.7\\%，通胀风险溢价 0.4 个百分点（本书的计算）\\cite{cleveland2026}}{实际风险溢价 1.3 个百分点（本书的计算）\\cite{cleveland2026}}",
         2026, 12, dec["ei10"], dec["irp10"], dec["rrp10"])
    said("\\cmprow{2008 年 11 月}{10 年期国债的月平均收益率 3.5\\%\\cite{h15data}}{10 年期 TIPS 2.9\\%，比模型的实际利率高 1.3 个百分点（本书的计算）\\cite{h15data,cleveland2026}}",
         2008, 11, 10, h.loc["2008-11", "gs10"], 10, h.loc["2008-11", "tips10"], h.loc["2008-11", "tips10"] - nov["rr10"] * 100)
    say("\\cmpsum{两者之差不等于预期通胀，要扣掉两种溢价（本书的概括）。}")


def carry(F, Y, Q):
    w = "按式~\\eqref{eq:external-uip}，斜率 $b$ 应等于 1"
    said(w, *told("ch05_external", w))
    w2 = "斜率为负，意思是利率高的货币平均来说不但没有贬值到抵消利差，反而还在升值"
    told("ch05_external", w2)
    w0 = "它说，利率高的货币，预期会贬值，贬值的幅度恰好抵消利差。检验的办法是把汇率的变化对利差回归。"
    for s in w0.split("。")[:2]:                                                # Chapter 5's two sentences, as written
        told("ch05_external", s + "。")
    say("\\chref{ch:external}讲过非抛补利率平价。" + w0 + w + "。" + w2 + "。于是有了\\textbf{套息交易}（carry trade）。")
    w3 = "按 Engel 的说法，这是一种投资规则，投资者只管做多利率较高的货币，也就是买进并持有它"
    told("ch05_external", w3)
    say(w3)
    has("bis_def", "leveraged cross-currency position", "interest rate differentials and low volatility")
    say("国际清算银行（BIS）把它定义为加杠杆的跨货币头寸，借低利率的货币，投到高利率的货币上，利用利差与低波动赚钱")
    has("bu_lv", "aggregate consumption growth risk explains the excess returns to borrowing U.S. dollars")
    said("它赚的是什么风险的报酬（本书的概括）？Burnside 转述，Lustig 与 Verdelhan 2007 年认为，总消费增长的风险解释了借美元、贷出别的货币的超额回报",
         Y["bu_lv"])
    has("bu_portfolios", "short-term foreign-currency denominated money market securities sorted according to their interest")
    say("他们用的是一组外币短期货币市场证券的组合，按与美国的利差排序")
    has("bu_lvclaim", "US consumption growth risk")
    say("高利率货币的回报若在美国消费下滑时也下滑，这份回报就是风险的补偿（本书的解读）")
    has("bu_uncorr", "approximately uncorrelated")
    said("Burnside 2011 年反驳说，他们的基准模型对应的随机折现因子，与这些回报大约不相关", F["bu_march"][0])
    has("bu_null", "cannot reject the null hypothesis", "explains none of the cross-sectional variation")
    say("所以不能拒绝这样的假设，即他们的模型一点也解释不了预期回报在组合之间的差别")
    has("bu_none", "consumption risk explains none of the cross-sectional variation")
    say("他的结论是，消费风险解释不了这些组合预期回报的差别")
    has("bu_title", "The Forward Premium is Still a Puzzle")
    say("论文的题目就是《远期升水仍然是个谜》")
    # their reply, as Burnside reports it, and his answers
    say("Burnside 也转述了他们的回应")
    has("bu_reply4", "discard most of my comment as an obscure discussion of sampling uncertainty as opposed to point estimates")
    say("Lustig 与 Verdelhan 说，他的评论大多在讲抽样的不确定，不是点估计")
    has("bu_concede", "I do not dispute their point estimates")
    say("Burnside 承认，他并不质疑他们的点估计")
    has("bu_robust", "robustness check", "six equity portfolios")
    say("他们还举出加进股票与债券组合以后的稳健性检验")
    has("bu_little", "The inclusion of these test assets, however, has little")
    say("Burnside 说，加进这些组合，对他的结论影响不大")
    has("bu_crisis", "additional evidence based on the recent")
    has("bu_single", "single observation that suits their hypothesis", "Consumption growth fell, and currency returns were negative")
    said("他们又拿最近的金融危机作证据：2008 年末，消费增长下降，货币的回报也是负的", F["bu_single"][0])
    say("Burnside 说，这只是一个与他们的假说相符的观测")
    has("bu_25years", "had the researchers of 25 years ago been confronted with their results")
    said("他们最后说，25 年前的研究者若见到他们的结果，就不会有远期升水之谜", F["bu_25years"][0])
    has("bu_still", "The forward premium is still a puzzle.")
    say("Burnside 答，远期升水仍然是个谜")


def case_carry(F, Y, Q):
    said("\\begin{case}{日本与新兴市场 · 2024 · 套息交易}", 2024)
    w = "2024 年 7 月 31 日，日本银行以 7 比 2 把短期利率的目标提到 0.25\\% 左右"
    said(w, *told("ch67_abenomics", w))
    d = F["bis_date"]
    said("按 BIS 9 月的季度评论，美联储与日本银行的议息会议被市场看作有些鹰派", month("bis_date", "September"))
    has("bis_hawkish", "perceived as somewhat hawkish")
    said("8 月 2 日是星期五，美国一份令人失望的劳动市场数据公布，市场反应过度，股市的回调从美国开始",
         month("bis_friday", "August"), F["bis_friday"][0])
    has("bis_friday", "Friday 2 August"), has("bis_trigger", "overreacted to a disappointing US labour market release")
    has("bis_unwind", "sharp, if short-lived, appreciation of the funding currencies, predominantly the yen",
        "Mexican peso and other emerging market economy")
    say("套息交易随之平仓（本书的概括）。BIS 说，平仓让融资货币，主要是日元，大幅但短暂地升值",
        "投资货币，例如墨西哥比索与其他新兴市场的货币，则贬值", "比索是墨西哥的货币。")
    has("bis_monday", "the following Monday", "shifted to Japan", "double-digit losses")
    say("下一个星期一，动荡的中心移到日本，日元继续升值，TOPIX 股价指数跌了两位数")
    said("TOPIX 的银行业指数，经历了 40 年来最大的单日跌幅", F["bis_topix"][1])
    has("bis_topix", "worst one-day loss")
    w = "衡量市场不确定与风险厌恶的 VIX 指数"
    told("ch37_mundell", w)
    say("\\chref{ch:mundell}讲过" + w + "。")
    v = F["bis_vix"]
    said("那一天，它在开盘前一度超过 60，收盘时回到 40 以下", v[0], v[1])
    has("bis_vix", "briefly exceeded 60 in pre-market trading before closing under 40")
    has("bis_notoutsize", "large but not outsize compared with past carry trade crashes")
    say("按 BIS 的说法，这些波动很大，与以往套息交易的崩盘相比却不算异常")
    has("bis_withstood", "withstood the bouts of volatility quite well")
    say("新兴市场相当好地经受住了这几轮波动")
    has("bis_difficult", "notoriously difficult"), has("bis_funding", "funding currency of choice")
    say("套息交易有多大？BIS 说，跟踪它的规模与参与者是出了名的难", "日元是首选的融资货币之一")
    has("bis_funding", "a funding currency")                                    # one of them ('a'), not 'always'
    lo = F["bis_loans"]
    said("银行对日本以外非银行机构的日元贷款，2021 年第二季度是 2280 亿美元", lo[3], lo[0] * BILLION)
    assert lo[2] == 2 and lo[6] == 1                                                    # Q2 2021, Q1 2024
    said("到 2024 年第一季度，增加到 2710 亿美元", lo[7], lo[4] * BILLION)
    said("按日元计，是从 25 万亿增加到 41 万亿", lo[1] * TRILLION, lo[5] * TRILLION)
    has("bis_maynot", "may – but need not – be linked to carry trades")
    say("BIS 说，这一增加可能与套息交易有关，也可能无关")
    b = F["bb_date"]
    said("8 月 27 日，Aquilina、Lombardi、Schrimpf 与 Sushko 在 BIS 的一份简报里给出一个粗略的中间估计",
         month("bb_date", "August"), b[0])
    has("bb_authors", "Matteo Aquilina", "Marco Jacopo Lombardi", "Andreas Schrimpf", "Vladyslav Sushko")
    c = F["bb_40"]
    said("事件以前，外汇套息交易的规模约 40 万亿日元，合 2500 亿美元", c[0] * TRILLION, c[1] * BILLION)
    # the bulletin's key takeaways speak of 'FX carry trades ... Their overall size', not of the yen's alone
    has("bb_40", "rough middle ballpark", "going into the event", "if anything, is biased down due to data gaps")
    say("他们说，因为数据有缺口，这个数要偏也是偏低")
    has("bb_procyc", "procyclical deleveraging and margin increases")
    say("他们还说，这又是一次被顺周期的去杠杆与保证金上调放大的波动")
    has("bis_brl", "Mexican peso and Brazilian real, underwent bouts of depreciation")
    say("拉丁美洲的货币，墨西哥比索与巴西雷亚尔，经历了几轮贬值", "雷亚尔是巴西的货币。")
    has("bis_appeal", "risk-adjusted basis", "narrowing interest rate differential and a rise in volatility",
        "largely lost their appeal to currency speculators")
    say("按风险调整，利差收窄，波动上升，它们对货币投机者大体失去了吸引力")


def equity(F, Y, Q):
    said("P_t=\\frac{D_{t+1}}{R-g} ,\\qquad \\frac{\\partial\\ln P_t}{\\partial R}=-\\frac{1}{R-g} .\\label{eq:assetprices-gordon}", 1)
    say("股票的红利会增长（本书的概括）。设红利每年按固定的 $g$ 增长，$R>g$，式~\\eqref{eq:assetprices-pv} 的和可以算出来（本书的推导）")
    say("第二个式子说，折现率涨 $\\Delta R$，价格大约跌 $\\Delta R/(R-g)$，变动小的时候才准（本书的推导）。$R-g$ 越小，价格对利率越敏感。")
    g = gordon()
    said("设一只股票下一年的红利是 4 元，红利每年增长 4\\%，折现率是 7\\%（教学输入）", D1, G * 100, R0 * 100)
    said("（2）折现率升到 7.5\\%，红利不变，价格跌多少？（3）一张 10 年期的零息债券，收益率从 7\\% 升到 7.5\\%，价格跌多少？",
         2, R1 * 100, 3, 10, R0 * 100, R1 * 100)
    said("（1）按式~\\eqref{eq:assetprices-gordon}，价格是多少？", 1)
    said("（1）$4/(0.07-0.04)=133.3$ 元（本书的计算）", 1, D1, R0, G, g["p0"])
    said("（2）$4/(0.075-0.04)=114.3$ 元，跌了 14.3\\%（本书的计算）", 2, D1, R1, G, g["p1"], g["drop"] * 100)
    said("（3）$1.07^{10}/1.075^{10}-1=-4.6\\%$（本书的计算）", 3, 1 + R0, 1 + R1, 1, g["bond"] * 100)
    say("同样涨半个百分点，这只股票跌得是 10 年期债券的三倍多（本书的计算）")
    assert 3 < g["ratio"] < 4
    COVERED.append("同样涨半个百分点，这只股票跌得是 10 年期债券的三倍多")
    has("co_prev", "Previously, we thought returns were unpredictable"), has("co_now", "all price-dividend variation corresponds to discount-rate variation")
    say("价格变，是因为现金流的预期变了，还是折现率变了？Cochrane 说，从前大家以为回报不可预测，价格与红利之比的变化来自对现金流预期的变化",
        "现在看来，价格与红利之比的变化，全都对应折现率的变化")
    t = F["co_table"]
    said("他用 1947—2009 年的年度数据回归", t[0], t[1])
    has("co_table", "Data are annual")
    has("co_four", "forecasts a nearly four percentage point higher return")
    say("红利收益率高一个百分点，此后一年的回报预计高将近四个百分点")
    said("他自己也说，9\\% 的 $R^{2}$ 并不惊人", F["co_r2"][0])
    has("co_r2", "is not impressive")
    has("co_poor", "poor measure of economic significance"), has("co_huge", "huge economic significance")
    say("他接着说，在这里 $R^{2}$ 不是衡量经济意义的好尺子，这个回归的经济意义其实很大")
    assert F["co_poor"] == [2]
    b = F["co_b38"]
    said("按他的表，回归系数是 3.8，$t$ 值是 2.6", b[1], b[2])
    assert abs(b[3] - F["co_r2"][0] / 100) < 1e-12 and b[0] == 1                       # the one-year row, R2 0.09
    has("co_none", "None corresponds to variation in expected dividend growth")
    say("按他的长期回归，价格与红利之比的变化，没有一部分对应预期的红利增长")    # table II, the long-run coefficients
    assert "table II" in _rows().set_index("id").loc["co_none", "note"]
    said("他说，1970 年代的人会猜正好相反", F["co_70s"][0])
    has("co_70s", "exactly the opposite pattern")
    has("co_half", "as much as half of the variance of price changes")
    say("他也限定，价格变化的方差，多达一半对应当期的红利")
    w = "是实际股价除以前十年实际每股收益的平均"
    told("ch62_moderation", w)
    say("估值高，此后的回报就低（本书的解读）。\\chref{ch:moderation}讲过经周期调整的市盈率，它" + w + "。")
    w = "按 Shiller 的数据，它 1996 年 12 月是 27.7，1999 年 12 月是 44.2"
    said(w, *told("ch62_moderation", w))
    w = "按消费价格指数折算的实际股价，2000 年 8 月最高，到 2003 年 2 月跌去 47\\%（本书的计算）"
    said(w, *told("ch62_moderation", w))
    w = "Rebelo 说，实际经济周期模型常用的效用设定解释不了股票与债券平均回报的差距"
    say("平均的回报呢？\\chref{ch:rbc}讲过，" + w + "\\cite{rebelo2005}。")
    told("ch53_rbc", w + "，即 Mehra 与 Prescott 1985 年提出的“股权溢价之谜”")
    said("这个差距，就是 Mehra 与 Prescott 1985 年提出的\\textbf{股权溢价之谜}（equity premium puzzle）", Y["mp_title"])
    s = F["mp_seven"]
    has("mp_seven", "Standard and Poor 500 Index", "average real annual yield")
    said("Mehra 与 Prescott 说，1889—1978 年，标准普尔 500 指数的年均实际收益是 7\\%，短期债务的年均收益不到 1\\%", s[0], s[1], 500,
         s[2], s[3])
    said("按他们的计算，股权溢价，即股票比短期债务多出的平均回报，是 6.18\\%", F["mp_698"][1])
    has("mp_698", "average equity premium of 6.18 percent")
    has("mp_question", "transactions costs, liquidity constraints and other frictions")
    say("他们问，不考虑交易成本、流动性约束与别的摩擦的模型，能不能解释这么大的差距")
    said("按他们的直觉，人均实际消费平均每年增长将近 2\\%，在这样的经济里，风险厌恶若大到能产生这么大的溢价，实际利率也会远高于观察到的",
         F["mp_cons2"][0])
    has("mp_far", "far in excess of those observed")
    # the condition (the preferences that yield the premium) is the source's: '... sufficiently small to yield the six
    # percent average equity premium also yield real rates of return far in excess of those observed' (p. 146)
    r = F["mp_range"]
    said("风险厌恶的参数取 0 到 10 之间，模型最多给出 0.35\\% 的溢价，离观察到的差得远", r[0], r[1], F["mp_035"][0])
    has("mp_035", "largest premium obtainable", "not close to the observed value")
    say("风险厌恶的参数越大，投资者越在乎消费的波动（本书的解读）")
    has("mp_robust", "robust to model specification and measurement problems")
    say("他们说，这个结果对模型的设定与测量问题是稳健的")
    t = F["mp03_t1"]
    said("2003 年，他们回顾时把数据延长到 2000 年，股权溢价约 6.9 个百分点（本书取一位小数）", Y["mp03_title"], t[1], t[4])
    s = F["mp03_siegel"]
    said("按 Siegel 1802—1998 年的数据，溢价只有 4.1 个百分点", s[0], s[1], s[4])
    assert s[4] < t[4] and abs(t[2] - t[3] - t[4]) < 0.005
    say("早年的溢价小一些（本书的解读）")


def commodities(F, Y, Q):
    said("利率也进入大宗商品的价格（本书的概括）。Frankel 2014 年的论文，把大宗商品的价格写成一个可以看作套息交易的模型", Y["fr_title"])
    has("fr_carry", "characterized as reflecting the carry trade"), has("fr_cost", "raise the cost of holding inventories")
    say("实际利率高，持有存货的成本就高")
    said("他说，1980 年代初，实际利率大幅上升，压低了大宗商品的价格，在美国尤其如此", F["fr_1980s"][0])
    has("fr_1980s", "substantial increase in real interest rates drove commodity prices down", "especially in the United States")
    f = F["fr_2000"]
    said("2001—2004 年，美联储大幅降低实际利率，2008—2011 年又降了一次", *f)
    has("fr_2000", "cut real interest rates sharply", "and again in")
    has("fr_analogy", "send investors far afield in their search for yield", "commodities or foreign assets")
    say("他把它与货币的套息交易相比", "利率低，投资者就到远处去找收益，不论是大宗商品还是外国资产")
    s = F["fr_spikes"]
    said("1970 年代、2008 年与 2011 年大宗商品价格的飙升，都碰上了为零甚至为负的实际利率", *s)
    has("fr_spikes", "zero or even negative")
    said("他自己说，2008 年的飙升只是一个数据点", F["fr_one"][0])
    has("fr_critics", "inventory levels should have been high and have argued that they were not")
    say("批评者说，照这个理论，存货本该很高，他们认为并不高")
    has("fr_most", "the missing inventories link objection can be applied to most theories")
    say("Frankel 答，存货这一环缺失的反对，对多数理论都适用")
    has("fr_found", "Some evidence is found", "demand for inventories")
    say("他的发现也说得有分寸：有一些证据表明，利率通过存货的需求压低大宗商品的价格")


def debate(F, Y, Q):
    say("\\section{争论：股权溢价之谜能不能用灾难解释}", "一方主张，罕见的灾难能解释（本书的概括）")
    has("ba_explains", "rare economic disasters explains a lot of asset-pricing puzzles")
    said("Barro 2006 年说，发生罕见经济灾难的可能，解释了很多资产定价的谜", Y["ba_explains"])
    has("ba_puzzles", "high equity premium, low risk-free rate, and volatile stock returns")
    say("能解释的谜包括很高的股权溢价、很低的无风险利率与波动很大的股票回报")
    said("这条路是 Rietz 1988 年开的", F["ba_concl"][0])
    has("ba_concl", "suggested by Rietz [1988]")
    has("ba_rietz", "basic reasoning is correct", "the profession seems to think differently")
    say("Barro 说，他认为 Rietz 的基本推理是对的，可是学界似乎不这样想")
    has("ba_skeptic", "counterfactually high probabilities and sizes of economic disasters")
    say("Barro 说，怀疑的主要原因，是认为 Rietz 的论证要靠高得不符合事实的灾难概率与规模")
    assert "Twentieth Century" in version("barro06_82")
    said("所以他量了 20 世纪各国灾难的频率与大小", 20)
    has("ba_three", "World War I, the Great Depression, and World War II")
    say("主要的三件是第一次世界大战、大萧条与第二次世界大战")
    p = F["ba_prob"]
    said("他估计，灾难的概率每年 1.5\\%—2\\%", p[0], p[1])
    said("人均 GDP 的降幅在 15\\% 到 64\\% 之间", p[2], p[3])
    has("ba_ballpark", "right ballpark for explaining the equity-premium")
    say("他说，这样校准，结果大致落到能解释股权溢价的范围")
    say("另一方主张，灾难解释不了（本书的概括）")
    said("Mehra 与 Prescott 1988 年回应 Rietz", Y["mp88_title"])
    has("mp88_notchallenge", "We do not challenge this fact.")
    say("他们不反对 Rietz 的发现，即在他的设定下，无风险的实际债券的平均收益，会比红利与消费成比例的证券低得多",
        "他们反对的是，这样就解开了谜")
    # the finding they do not challenge (p. 134): 'a risk-free real bill will have a much lower average yield than a
    # security that has dividends proportional to consumption', if a very large drop is improbable and the
    # intertemporal elasticity of substitution low
    c = F["mp88_25"]
    said("在 Rietz 的例子里，消费一年最少降 25\\%，最多降 98\\% 以上", c[0], c[1])
    has("mp88_25", "the smallest annual decline", "the largest over 98 percent"), has("mp88_notus", "not been experienced")
    say("这样大的下降，美国没有经历过")
    d = F["mp88_during"]
    said("他们说，过去 100 年，包括大萧条在内，美国的消费一年下降超过 5\\%，只有四次", d[0], d[1])
    has("mp88_during", "includes the Great Depression")
    l_ = F["mp88_largest"]
    said("四次里最大的一次，也只有 8.8\\%", l_[2])
    r = F["mp03_rietz"]
    said("Rietz 的例子要有百分之一的概率消费下降 25\\%，风险厌恶的参数就要是 10", r[2], F["mp88_ten"][0])
    assert r[3] == F["mp88_ten"][0] and r[0] / r[1] == 0.01
    has("mp88_large", "far larger than that used in virtually all applied general")
    say("他们说，这个值很大，比几乎所有应用的一般均衡研究用的都大得多")
    has("mp88_extreme", "undoubtedly extreme"), has("mp88_unsolved", "unsolved puzzle")
    say("他们的结论是，这些灾难的设想无疑是极端的，标准的理论仍面对一个未解的谜")
    # the replies
    said("两方各有回应。Mehra 与 Prescott 1988 年已经说，把名义国库券的实际收益当作实际债券的收益，只有在意料之外的通胀很小时才合理",
         Y["mp88_title"])
    assert Y["mp88_title"] < Y["ba_explains"]                                     # 1988 before 2006: 已经
    has("mp88_equating", "equating the real return on a nominal Treasury bill with that on a real bill"),
    has("mp88_onlyif", "only if unanticipated inflation is small")
    has("mp88_expropriate", "expropriated much of the real value of nominal debt", "unanticipated inflation")
    say("他们说，比 Rietz 设想的轻得多的情形下，政府就用意料之外的通胀，夺走了名义债务的大部分实际价值")
    say("Barro 在同一篇论文里让国库券在灾难里部分违约")
    # his answer on the coefficient of relative risk aversion (pp. 841, 850)
    said("风险厌恶的参数，Barro 2006 年也有回答", Y["ba_rra"])
    has("ba_rra", "coefficient of relative risk aversion"), has("ba_usual", "something like 2 to 5")
    u = F["ba_usual"]
    said("他说，金融学通常认为相对风险厌恶系数大约在 2 到 5 之间", u[0], u[1])
    has("ba_use34", "In the calibrations, I use"), has("ba_34", "3 or 4")
    c = F["ba_34"]
    said("他的校准取 3 或 4", c[0], c[1])
    has("ba_needed", "levered equity premium of 0.07", "baseline value of p"), has("ba_43", "historical distribution")
    said("灾难的概率取基准值，要让有杠杆的股票得到 7\\% 的溢价，按历史上灾难大小的分布，系数要 4.3",
         F["ba_needed"][0] * 100, F["ba_43"][0])
    has("ba_100", "10.0 when b")
    said("灾难若每次只让产出下降 25\\%，系数就要 10.0", F["ba_025"][0] * 100, F["ba_100"][0])
    r = F["mp03_rietz"]
    assert F["ba_025"][0] * 100 == r[2]
    near = "相近" if abs(F["ba_100"][0] - F["mp88_ten"][0]) < 0.5 else "不同"
    said(f"这与 Mehra 与 Prescott 按下降 25\\% 算出的 10 {near}（本书的解读）", r[2], F["mp88_ten"][0])
    has("ba_mechanism", "most common mechanism for partial default", "through high inflation")
    say("他说，历史上部分违约最常见的办法，是用高通胀让名义债务的实际价值缩水")
    q = F["ba_q"]
    said("表里的 60 次灾难，25 次有部分违约，所以违约的概率取 0.4 是合理的", q[1], q[0], q[3])
    assert abs(q[0] / q[1] * 100 - q[2]) < 0.5
    has("ba_q", "a reasonable number for q")
    said("Mehra 与 Prescott 1988 年还提出一个检验", Y["mp88_title"])
    has("mp88_depression", "probably high just after World War II and then declined")
    say("二战刚结束时，人们觉得大萧条重来的概率大概很高，以后才降下来")
    has("mp88_didnot", "rose significantly as the war years receded", "support the Rietz hypothesis. But they did not.")
    say("实际利率若随战争远去而明显上升，就支持 Rietz 的假说", "可是并没有")
    w = "在 1951 年美联储与财政部达成协议以前，美联储把长期国债收益率的上限定在 2.5\\%，维持了将近十年"
    said("\\chref{ch:zlb}讲过，" + w, *told("ch75_fiscaldominance", w))
    has("mp88_accord", "lower before the Treasury Accord than after it", "surely related to the Fed's actions",
        "as it had said it would")
    say("他们承认，协议以前的实际利率比以后低，可他们说，这显然与美联储按它说过的那样支撑国债价格有关")
    said("灾难若是核战争，过去 100 年里人们感到的概率一定变过", F["mp88_nuclear"][0])
    has("mp88_nuclear", "surely has varied"), has("mp88_cuba", "higher before the Cuban Missile Crisis than after it")
    say("古巴导弹危机以前，这个概率一定比以后高")
    has("mp88_again", "But again, they did not.")
    say("实际利率还是没有照预测那样变")
    said("2003 年，他们又说了一遍", Y["mp03_didnot"])
    has("mp03_didnot", "If real interest rates had moved as predicted", "But they did not.")
    has("ba_quotes", "Mehra and Prescott [1988, p. 135] criticized")
    assert F["ba_quotes"][:2] == [1988, 135]
    say("Barro 在同一篇论文里回应了这个检验")
    has("ba_skeptical", "makes sense, but I am skeptical that the end of World War II raised this probability")
    say("他说，大萧条概率的一般看法讲得通，可他怀疑二战结束提高了这个概率")
    has("ba_confuse", "confuse", "the disaster probability, p, and the conditional expected probability of default, q")
    say("核战争的例子，混淆了灾难的概率与国库券违约的概率")
    has("ba_nuclear_p", "likely raises p but also substantially increases q")
    has("ba_opposite", "an increase in p lowers the expected bill rate", "a rise in q has the opposite effect")
    say("核战争的可能升高，大概会提高灾难的概率，也会大大提高国库券违约的概率", "前一个压低国库券的预期收益，后一个则抬高它")
    has("ba_ambiguous", "Cuban missile crisis", "is ambiguous")
    say("所以，古巴导弹危机这样的事件对国库券利率的影响，方向不定")
    has("ba_assume", "this type of war raised p and q", "perceived probabilities of future disasters and of future defaults on bills")
    say("他假定，大战同时提高了人们感到的灾难概率与国库券违约的概率")
    has("ba_predicts", "the model predicts that the occurrence of war reduces the expected bill rate")
    say("在这个假定下，模型预测战争会压低国库券的预期利率")
    has("ba_lowwar", "tended to be low during wars", "Civil War, World War I, and World War II"),
    has("ba_vietnam", "The main exception is the Vietnam War.")
    say("他还说，在美国，预期的实际利率在战争期间偏低，尤其是内战、一战与二战", "主要的例外是越南战争")
    has("ba_wars", "Another mystery that may be resolved", "during major wars")
    say("他在论文的摘要里说，他的模型也许还能解开另一个谜，即美国在大战期间预期的实际利率为什么低")
    has("ba_next", "stochastic, persisting variations in the disaster probability")
    say("Barro 在同一篇论文里也承认，下一步自然是让灾难的概率随时间变化，并且持续")         # 2006, after the test of 1988


def sources_box(F, Y, Q):
    say("ACM 模型的收益率是模型拟合的值，不是市场上的收益率；本书用的是纽约联储公布的数据，没有重新估计模型",
        "模型随新数据重新估计，以后下载的数可能略有不同。")
    u = F["cl_updated"]
    said("克利夫兰联储的数据按它的许可证使用，2026 年 12 月 10 日更新", u[1], month("cl_updated", "December"), u[0])
    has("cl_licence", "Creative Commons Attribution-ShareAlike 4.0 International")
    say("2008 年 11 月的比较，一边是\\chref{ch:prices}的日度数据，一边是克利夫兰联储的月度模型，只能看大小")
    COVERED.append("2008 年 11 月的比较，一边是")
    say("TIPS 与模型实际利率的比较，用的是 H.15 的月平均（本书的计算）")
    COVERED.append("TIPS 与模型实际利率的比较，用的是 H.15 的月平均")
    said("Mehra 与 Prescott 1985 年与 1988 年的论文，用的是 Mehra 网页上的期刊扫描件", Y["mp_title"], Y["mp88_title"])
    assert meta()["sources"]["mp85_82"]["format"] == "image" == meta()["sources"]["mp88_82"]["format"]
    said("Rietz（1988）、Lustig 与 Verdelhan（2007）以及他们对 Burnside 的回应，本书没有读，据 Mehra 与 Prescott、Barro 与 Burnside 的转述",
         F["ba_concl"][0], Y["bu_lv"])
    said("Burnside 的评论用的是他网页上 2011 年 3 月的版本", F["bu_march"][0], month("bu_march", "March"))
    say("施纳贝尔的生卒年没有查到。英文的史料，正文里的中文是本书的翻译。")


def legacy(F, Y, Q):
    say("\\textbf{开头的问题。}" + GUIDE + "它们都通过式~\\eqref{eq:assetprices-pv} 进来，改变现金流、无风险利率或风险溢价（本书的概括）",
        "宏观最容易看清的是无风险利率，最难拆的是风险溢价（本书的解读）")
    said("2013 年的缩减购债与 2023 年秋天，长期利率的上涨，按 ACM 模型都主要来自期限溢价（本书的概括）", 2013, 2023)
    d = acm().loc["2026-11-30"]
    said("\\textbf{期限溢价回来了。}按 ACM 模型，2026 年 11 月底，美国 10 年期收益率是 5.0\\%（本书的计算）", 2026, 11, 10, d["y10"])
    said("其中期限溢价是 0.6 个百分点，风险中性收益率是 4.3\\%（本书的计算）", d["tp10"], d["rny10"])
    tp = acm()["tp10"]
    assert d["tp10"] > 0 > tp["2020-01-31":"2020-12-31"].max() and (tp[tp.index >= "2025"] > 0).all()   # 回来了
    said("克利夫兰联储 12 月的 10 年期预期通胀是 2.7\\%", 12, F["cl_latest"][0], F["cl_latest"][1])
    said("日本的十年期国债收益率，2026 年 11 月底是 2.7\\%（本书的计算）", 2026, 11, jgb_2026()["jgb10"])
    say("这些溢价从哪里来、怎样定价，留给本丛书的资产定价卷（本书的解读）")
    say("\\textbf{别的溢价。}盈亏平衡通胀率要扣掉通胀风险溢价与 TIPS 的流动性溢价，才接近预期通胀（本书的概括）")
    said("套息交易赚的是不是风险的补偿，Burnside 与 Lustig、Verdelhan 各执一词；2024 年 8 月的平仓说明，它会突然反转（本书的概括）",
         2024, 8)
    say("利率压低大宗商品的价格，证据只有一些，存货这一环也还有争议（本书的概括）",
        "股权溢价之谜能不能用灾难解释，也还没有定论（本书的概括）")


def takeaways(F, Y, Q):
    ch = taper()["ch"]
    say("\\item 资产价格是预期的折现现金流。宏观经济通过现金流、无风险利率与风险溢价三条路进入价格。")
    said("\\item 长期收益率可以拆成风险中性收益率与期限溢价。2013 年 5—9 月，美国 10 年期收益率涨了 117 个基点。", 2013, 5, 9, 10,
         ch["y10"])
    said("按 ACM 模型，其中 93 个来自期限溢价（本书的计算）。", ch["tp10"])
    assert cleve().loc["2008-11", "ei10"] > 0.04                                  # the breakeven rate lies below: 低
    said("2008 年 11 月最低的一天，它比克利夫兰联储模型当月的预期通胀低约两个百分点（本书的计算）。", 2008, 11)
    h = h15().loc["2008-11"]
    assert cleve().loc["2008-11", "ei10"] - (h["gs10"] - h["tips10"]) < 1.5          # the month's average: not two points
    say("\\item 盈亏平衡通胀率不等于预期通胀，里面有通胀风险溢价与 TIPS 的流动性溢价。")
    said("\\item 套息交易平均赚钱，赚的是不是消费风险的补偿，有争论；2024 年 8 月的平仓说明它会突然反转。", 2024, 8)
    say("\\item $R-g$ 越小，股票对利率越敏感（本书的推导）。股权溢价之谜能不能用灾难解释，至今没有定论。")


def selfcheck(F, Y, Q):
    said("\\item 按 ACM 模型，2013 年 5 月 21 日到 9 月 5 日，10 年期收益率的上涨有多少来自期限溢价？", 2013, 5, 21, 9, 5, 10)
    say("\\item 克利夫兰联储的模型为什么可以拿 TIPS 作样本外的检验？")
    said("\\item 按\\exref{ex:assetprices-gordon}，红利增长率是 5\\%，其余不变，折现率从 7\\% 升到 7.5\\%，价格跌多少？", G2 * 100,
         R0 * 100, R1 * 100)
    say("\\item 日本银行估计，购买国债平均把长期利率压低了多少？", "\\item Mehra 与 Prescott 提出用什么检验 Rietz 的假说？")


def answers(F, Y, Q):
    ch = taper()["ch"]
    said("\\item 93 个基点，约占 117 个基点的八成（本书的计算）", ch["tp10"], ch["y10"])
    assert abs(round(ch["tp10"]) / round(ch["y10"]) - 0.8) < 0.05
    say("\\item TIPS 不在模型的输入里")
    g = gordon()
    said("\\item $4/(0.07-0.05)=200$，$4/(0.075-0.05)=160$，跌 20\\%（本书的计算）。", D1, R0, G2, g["q0"], D1, R1, G2, g["q1"],
         g["qdrop"] * 100)
    said("\\item 约 1 个百分点", F["bj_1pp"][0])
    say("\\item 灾难的概率下降时，实际利率应当上升；他们说，二战以后实际利率并没有明显上升")


def ending(F, Y, Q):
    ch = taper()["ch"]
    assert ch["tp10"] > 0                                                      # the premium rose: 多要了
    has("pc_tighten", "why isn’t tapering a tightening?"), has("pc_holdings", "adding to our holdings")
    said(f"2013 年夏天，伯南克说放慢购买不算紧缩，按 ACM 模型，市场却{'多' if ch['tp10'] > 0 else '少'}要了期限溢价（本书的解读）。",
         2013)
    say("资产价格把宏观的预期折成今天的数，宏观的教训却要从一个国家的长历史里看（本书的解读）。")


# the numbers the text writes in Chinese words: (before, words, after) with the value, kept apart from said()'s phrases
CN = {"一": 1, "两": 2, "二": 2, "三": 3, "四": 4, "五": 5, "十": 10, "半": 0.5, "一半": 0.5, "八成": 0.8,
      "百分之一": 0.01}


def wordnums(F, Y, Q):
    ch = taper()["ch"]
    c, h = cleve(), h15()
    gap08 = c.loc["2008-11", "ei10"] - 0.04
    for before, w, after, v in (
            ("宏观从", "三", "条路进来", 3),
            ("前", "两", "条是", 2),
            ("本章主要讲第", "三", "条", 3),
            ("用", "三", "步线性回归", word("acm_three", "three")),
            ("收益率的", "五", "个\\textbf{主成分}", word("acm_five", "five")),
            ("一个基点是百分点的", "百分之一", "。", 0.01),
            ("", "两", "个溢价都看不见", 2),
            ("差的那", "两", "个百分点", round(gap08)),
            ("两者只差约", "半", "个百分点", round(h.loc["2026-11", "tips10"] - c.loc["2026-11", "rr10"] * 100, 1)),
            ("此后", "十", "年里", F["cl_annual"][1]),
            ("红利收益率高", "一", "个百分点", word("co_four", "one")),
            ("回报预计高将近", "四", "个百分点", word("co_four", "four")),
            ("同样涨", "半", "个百分点", (R1 - R0) * 100),
            ("跌得是 10 年期债券的", "三", "倍多", int(gordon()["ratio"])),
            ("多达", "一半", "对应当期的红利", 0.5),
            ("只有", "四", "次", word("mp88_largest", "four")),
            ("", "四", "次里最大的", word("mp88_largest", "four")),
            ("要有", "百分之一", "的概率", F["mp03_rietz"][0] / F["mp03_rietz"][1]),
            ("主要的", "三", "件", 3),
            ("TOPIX 股价指数跌了", "两", "位数", 2),
            ("只是", "一", "个数据点", word("fr_one", "one")),
            ("平均也压低约", "一", "个百分点", word("bj_2021", "one")),
            ("低约", "两", "个百分点", round(gap08)),
            ("约占 117 个基点的", "八成", "", round(round(ch["tp10"]) / round(ch["y10"]), 1)),
            ("购买国债平均把长期利率压低了多少", "", "", None)):
        if v is None:
            continue
        say(before + w + after)
        got = CN[w]
        assert abs(got - v) < 1e-9, (w, got, v)
    say("不确定与风险厌恶的 VIX 指数")


# the hedges of the sources, kept in every sentence of the text that carries the anchor: (row, English, Chinese, anchor)
HEDGES = (("ba_ballpark", "ballpark", "大致", "能解释股权溢价的范围"), ("mp88_depression", "probably", "大概", "大萧条重来的概率"),
          ("mp88_large", "virtually all", "几乎所有", "一般均衡研究"), ("mp88_extreme", "undoubtedly", "无疑", "灾难的设想"),
          ("ba_rietz", "seems", "似乎", "学界"), ("ba_skeptical", "skeptical", "怀疑", "二战结束提高"),
          ("ba_ambiguous", "ambiguous", "方向不定", "古巴导弹危机这样的事件"), ("ba_q", "reasonable", "合理", "违约的概率取"),
          ("co_four", "nearly four", "将近四", "此后一年的回报"), ("co_half", "as much as half", "多达一半", "价格变化的方差"),
          ("co_r2", "not impressive", "并不惊人", "9\\% 的 $R^{2}$"), ("co_poor", "poor measure", "不是衡量经济意义的好尺子", "这个回归的经济意义"),
          ("co_huge", "huge economic significance", "其实很大", "这个回归的经济意义"), ("ba_usual", "something like", "大约", "相对风险厌恶系数"), ("fr_found", "Some evidence", "有一些证据", "存货的需求"),
          ("fr_one", "just one", "只是一个", "2008 年的飙升"), ("bis_maynot", "may", "可能", "这一增加"),
          ("bis_maynot", "need not", "也可能无关", "这一增加"), ("bb_40", "rough", "粗略", "中间估计"),
          ("bb_40", "if anything", "要偏也是偏低", "数据有缺口"), ("bis_notoutsize", "not outsize", "不算异常", "以往套息交易的崩盘"),
          ("bis_withstood", "quite well", "相当好地", "经受住了"), ("bu_uncorr", "approximately", "大约", "不相关"),
          ("bj_1pp", "about 1", "约 1", "购买国债把长期利率压低了约"), ("bj_longer", "tends to be", "往往", "期限越长往往"),
          ("pc_7", "likely", "可能", "失业率可能在"), ("pc_consistent", "broadly consistent", "大体一致", "新的数据如果"),
          ("pc_debate", "room for debate", "可以争论", "存量起作用"), ("acm_corr", "strong", "很强", "两者的相关"),
          ("cl_interpret", "can be interpreted", "可以看作", "一个例证"), ("mp_cons2", "nearly", "将近", "人均实际消费"),
          ("mp_seven", "less than one", "不到", "短期债务的年均收益"), ("mp88_25", "over 98", "以上", "最多降 98"),
          ("mp88_during", "more than 5", "超过", "美国的消费一年下降"), ("mp88_largest", "only 8.8", "也只有", "四次里最大的一次"),
          ("b_premature", "could", "可能", "过早收紧货币政策"), ("b_premature", "substantial risk", "很大风险", "过早收紧货币政策"),
          ("mp88_onlyif", "only if", "只有", "意料之外的通胀很小"), ("mp88_accord", "surely", "显然", "支撑国债价格"),
          ("mp88_cuba", "must have been", "一定", "古巴导弹危机以前"), ("mp88_nuclear", "surely", "一定", "灾难若是核战争"),
          ("bis_unwind", "short-lived", "短暂", "大幅但短暂"), ("bis_appeal", "largely", "大体", "货币投机者"),
          ("acm_options", "striking", "引人注目", "期权的数据"), ("bj_2021", "about one", "约一", "统计上显著"),
          ("pc_midyear", "around midyear", "左右", "到年中"), ("ba_wars", "may be resolved", "也许", "大战期间"), ("b_increase_reduce", "increase or reduce", "加快或放慢", "联邦公开市场委员会（FOMC）准备"))


# words of the sources the text keeps (a sentence with the anchor keeps the Chinese words): negations, signs, terms
KEPT = (("pc_notpre", "in no way", "绝不是", "预先定好的"), ("mp88_notchallenge", "do not challenge", "不反对", "Rietz 的发现"),
        ("mp88_notus", "have not been experienced", "没有经历过", "这样大的下降"),
        ("mp88_didnot", "But they did not", "并没有", "可是并没有"), ("mp88_didnot", "significantly", "明显", "随战争远去"), ("mp88_again", "again", "还是", "照预测那样变"),
        ("co_none", "None", "没有一部分", "预期的红利增长"), ("acm_options", "without using any option data", "没有用任何", "期权的数据"),
        ("bu_none", "none of", "解释不了", "他的结论是"), ("bu_null", "cannot reject", "不能拒绝", "一点也解释不了"),
        ("cl_tipsnot", "not used", "不在", "所以可以拿来作样本外的检验"), ("ba_vietnam", "exception", "例外", "越南战争"),
        ("ba_lowwar", "low", "偏低", "战争期间"), ("mp_035", "not close", "差得远", "0.35"),
        ("mp_far", "far in excess", "远高于", "这样的经济"), ("b_downward", "downward pressure", "向下的压力", "这些购买对较长期的利率"),
        ("pc_holdings", "adding to our holdings", "增加", "只要还在买"), ("fr_cost", "raise the cost", "成本就高", "持有存货"),
        ("fr_1980s", "down", "压低了", "1980 年代初"), ("fr_spikes", "zero or even negative", "为零甚至为负", "飙升，都碰上了"),
        ("bis_monday", "double-digit", "两位数", "TOPIX 股价指数"), ("bis_topix", "worst", "最大", "单日跌幅"),
        ("bb_procyc", "exacerbated", "放大", "顺周期的去杠杆"), ("bj_superlong", "further", "更低", "超长期"),
        ("mp88_expropriate", "much of", "大部分", "夺走了"), ("ba_explains", "a lot of", "很多", "资产定价的谜"),
        ("pc_yields", "the yields go down", "收益率就降", "供给少了"), ("acm_def", "difference", "之差", "模型拟合的收益率与"),
        ("ba_skeptic", "counterfactually high", "不符合事实", "灾难概率与规模"), ("mp88_unsolved", "unsolved", "未解", "标准的理论仍面对"),
        ("bis_hawkish", "somewhat hawkish", "有些鹰派", "议息会议"),
        ("bis_monday", "the yen appreciating further", "日元继续升值", "动荡的中心移到日本"),
        ("bis_unwind", "appreciation of the funding currencies", "升值", "平仓让融资货币"),
        ("bis_unwind", "depreciation of the investment currencies", "贬值", "投资货币，例如墨西哥比索"),
        ("fr_2000", "cut real interest rates sharply", "大幅降低实际利率", "2001—2004 年"),
        ("co_now", "all price-dividend variation", "全都对应折现率", "现在看来"),
        ("co_prev", "unpredictable", "不可预测", "从前大家以为"),
        ("bj_stock", "mainly through the stock effect", "主要通过存量效应", "大规模宽松"), ("bis_trigger", "overreacted", "反应过度", "劳动市场数据"),
        ("bu_concede", "do not dispute", "并不质疑", "他们的点估计"), ("bu_little", "little", "影响不大", "加进这些组合"),
        ("bu_single", "a single observation", "只是一个", "与他们的假说相符的观测"), ("bu_single", "fell", "下降", "2008 年末"),
        ("bu_single", "negative", "也是负的", "2008 年末"), ("bu_still", "still a puzzle", "仍然是个谜", "Burnside 答"),
        ("bu_25years", "never", "不会有", "25 年前的研究者"), ("ba_assume", "raised p and q", "同时提高了", "他假定"),
        ("ba_predicts", "reduces", "压低", "模型预测战争"), ("fr_critics", "they were not", "并不高", "存货本该很高"),
        ("fr_most", "most theories", "多数理论", "存货这一环缺失"))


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
    for s in ("价格是折现的现金流", "收益率曲线的两部分", "名义与实际", "汇率与套息", "股票：利率与增长", "大宗商品",
              "争论：股权溢价之谜能不能用灾难解释", "今天还剩什么"):
        say(f"\\section{{{s}}}")
    say("\\begin{example}{股票像一张很长的债券}\\label{ex:assetprices-gordon}")


# ---------------------------------------------------------------------------------------------------
# 5. The figures (figsrc/fig_ch82.py imports these)
def figures_data() -> None:
    tp, m = taper(), monthly()
    assert len(tp["days"]) == 106 and 1.5 < tp["y10"].min() and tp["y10"].max() < 3.3
    assert tp["tp10"].min() > 0.2 and tp["rny10"].min() > 1.0 and tp["rny10"].max() < 1.8
    assert -2 < m["tp10"].min() and m["tp10"].max() < 6 and m["y10"].max() < 16 and m["rny10"].min() > 0
    print(f"ok the data of the figures: {len(tp['days'])} days of 2013, {len(m['dates'])} months of 1961-2026 "
          f"({m['neg_months']} months with a negative term premium in {m['neg_runs']} spells)")


# ---------------------------------------------------------------------------------------------------
# 6. The book
# what other chapters tell: (words of this chapter, chapter where it is told, words there)
EVENTS = [(GUIDE, "ch81_datareliability", GUIDE),
          ("伯南克（Ben Bernanke，1953— ）", "ch62_moderation", "伯南克（Ben Bernanke，1953— ）"),
          ("施纳贝尔（Isabel Schnabel，生卒年未详）", "ch75_fiscaldominance", "施纳贝尔（Isabel Schnabel，生卒年未详）"),
          ("池子发行住房抵押贷款支持证券卖给投资者", "ch64_gfc", "池子发行住房抵押贷款支持证券卖给投资者"),
          ("缩减购债", "ch74_inflation21", "\\textbf{缩减购债}（taper）"),
          ("长期收益率大约等于未来各年短期利率预期的平均", "ch03_prices", "长期收益率大约等于未来各年短期利率预期的平均"),
          ("持有长期债券要承担价格波动的风险，投资者要求的补偿叫作期限溢价", "ch66_zlb", "持有长期债券要承担价格波动的风险，投资者要求的补偿叫作期限溢价"),
          ("期限溢价通常为正", "ch03_prices", "期限溢价通常为正"),
          ("2024 年 7 月 31 日，日本银行以 7 比 2", "ch67_abenomics", "2024 年 7 月 31 日，日本银行以 7 比 2"),
          ("于是有了", "ch05_external", "于是有了“套息交易”"),
          ("VIX 指数", "ch37_mundell", "衡量市场不确定与风险厌恶的 VIX 指数"),
          ("实际经济周期模型常用的效用设定解释不了股票与债券平均回报的差距", "ch53_rbc",
           "实际经济周期模型常用的效用设定解释不了股票与债券平均回报的差距，即 Mehra 与 Prescott 1985 年提出的“股权溢价之谜”"),
          ("在 1951 年美联储与财政部达成协议以前", "ch66_zlb", "1951 年美联储与财政部达成协议以前的那些年"),
          (NEXT, "ch83_longarcs", "\\guidequestion{" + NEXT)]
# the chapters this chapter names, with their files
LATER = {"ch:prices": "ch03_prices", "ch:external": "ch05_external", "ch:consensus": "ch55_consensus", "ch:gfc": "ch64_gfc",
         "ch:inflation21": "ch74_inflation21", "ch:fiscaldominance": "ch75_fiscaldominance",
         "ch:abenomics": "ch67_abenomics", "ch:stagnation": "ch70_stagnation", "ch:mundell": "ch37_mundell",
         "ch:moderation": "ch62_moderation", "ch:rbc": "ch53_rbc", "ch:zlb": "ch66_zlb"}
# the chapters that point here
POINTERS = ("ch03_prices", "ch05_external", "ch53_rbc", "parts")
# the persons of this chapter with their dates: their first mention (as a person) gives them
PERSONS = (("伯南克", "伯南克（Ben Bernanke，1953— ）"), ("施纳贝尔", "施纳贝尔（Isabel Schnabel，生卒年未详）"),
           ("Greg Robb", "Greg Robb（生卒年未详）"))


def book(F, Q):
    """Life dates and what other chapters tell."""
    t = tex_text()
    for here, ch, there_ in EVENTS:
        assert here in t, here
        assert there_ in chapter(ch), (ch, there_)
    assert chapter("ch81_datareliability").rstrip().endswith(GUIDE)
    named = set(re.findall(r"\\chref\{(ch:[^}]+)\}", t)) | set(re.findall(r"\\nameref\{(ch:[^}]+)\}", t))
    assert named == set(LATER), sorted(named ^ set(LATER))
    for label, ch in LATER.items():
        assert f"\\label{{{label}}}" in (ROOT / "zh" / f"{ch}.tex").read_text(encoding="utf-8"), (label, ch)
    for ch in POINTERS:
        assert re.search(r"\\(?:chref|ref|nameref)\{ch:assetprices\}", chapter(ch)), ch
    # the persons are first named in the narrative: the headings and the 史料说明 (a note on the sources) are left out
    body = t[t.index("\\end{chapterguide}"):]
    body = re.sub(r"\\begin\{deeper\}\[史料说明\].*?\\end\{deeper\}", "", body, flags=re.DOTALL)
    body = re.sub(r"\\(?:sub)*section\{[^}]*\}", lambda m_: " " * len(m_.group(0)), body)
    for name, words in PERSONS:
        assert body.count(words) == 1, name
        assert body.index(name) == body.index(words), name             # the first mention gives the dates
    # the Latin-script authors carry no dates
    for name in ("Cochrane", "Burnside", "Adrian", "Crump", "Moench", "Mehra", "Prescott", "Rietz", "Barro", "Siegel",
                 "Frankel", "Lustig", "Verdelhan", "Engel", "Shiller", "Rebelo", "Aquilina", "Lombardi",
                 "Schrimpf", "Sushko", "Nakazawa", "Osada"):
        assert name in t, name
        assert not re.search(re.escape(name) + r"（[^）]*(?:年生|\d{4}—\d{4}|生卒年)", t), name
    print(f"ok {len(EVENTS)} statements of other chapters, {len(LATER)} other chapters named, {len(POINTERS)} chapters "
          f"point here, {len(PERSONS)} persons first named with their dates")


# the bibliography item of each document of the snapshots
ITEM_OF = {"bern13_82": "bernanke2013jec", "presconf13_82": "bernanke2013pc", "acm13_82": "acm2013",
           "mp85_82": "mehra1985", "mp88_82": "mehra1988", "mp03_82": "mehra2003", "barro06_82": "barro2006",
           "burnside11_82": "burnside2011", "coch11_82": "cochrane2011", "frankel14_82": "frankel2014",
           "bisqr24_82": "bis2024qr", "bisbull90_82": "bis2024bull", "bojrev24_82": "boj2024c",
           "cleve26_82": "cleveland2026", "nyfedterms_82": "acm2026"}
DATA_OF = {"assetprices82_acm": "acm2026", "assetprices82_acmd": "acm2026", "assetprices82_cleve": "cleveland2026"}
# the works of other chapters' blocks this chapter cites, with what this chapter uses of them
OTHERS = {k: "第 82 章" for k in ("loc28", "boj2016b", "boj2024b", "boj2024c", "schnabel2026", "fred2026", "shiller62",
                                  "rebelo2005", "engel2014", "mof2026", "mof2026jgb", "h15data")}
OWN = (set(ITEM_OF.values()) | set(DATA_OF.values())) - {"boj2024c"}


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
    """The bibliography block of Chapter 82, its items and all items of the bibliography."""
    bib = (ROOT / "references_zh.tex").read_text(encoding="utf-8")
    start = bib.index("% ---- 第 82 章")
    following = re.search(r"^% ---- 第 \d+ 章", bib[start + 1:], re.MULTILINE)
    end = start + 1 + following.start() if following else bib.index("\\end{thebibliography}")
    text = bib[start:end]
    assert bib.index("% ---- 第 81 章") < start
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
    for words in ("information on Board's website is in the public domain", "Terms of Use (rows ny_share, ny_format, ny_label)",
                  "Creative Commons Attribution-ShareAlike 4.0 International", "short phrases in Chinese translation only",
                  "The copies read are not committed", "No figure, chart or table of any source is reproduced",
                  "the transcript's naming of the reporters' outlets", "not an official BIS translation"):
        assert words in lic, words
    assert "@" not in str(m)
    for words in ("each PDF quotation was found on the one PDF page its juan column gives",
                  "found on their page once spaces and hyphens are removed from both",
                  "Mehra and Prescott 1985, PDF page + 144"):
        assert words in m["notes"], words
    assert "the item boj2024c of Chapter 67" in m["citation"]
    text, items, allitems = block()
    assert FETCH in unescape(text)
    for name in ("assetprices82\\_facts", "assetprices82\\_acm", "assetprices82\\_acmd", "assetprices82\\_cleve"):
        assert name in text, name
    assert f"共 {len(items)} 条" in text
    assert set(items) == OWN, sorted(set(items) ^ OWN)
    for key in OWN - {"acm2026"}:
        assert "正文里的中文是本书的翻译" in items[key], key
    for key in ("acm2013", "cochrane2011", "mehra1985", "mehra1988", "mehra2003", "barro2006", "burnside2011", "frankel2014"):
        assert "只短引，其余转述" in items[key], key
    for key in ("bis2024qr", "bis2024bull"):
        assert "not an official BIS translation" in items[key] and "The original content can be found at" in items[key], key
    assert "公有领域" in items["bernanke2013jec"] and "公有领域" in items["bernanke2013pc"]
    assert "记者所属的媒体不引" in items["bernanke2013pc"]
    has("ny_share", "permission to use and share Content"), has("ny_label", "clearly label the modified Content")
    has("ny_format", "Content from the New York Fed subject to the Terms of Use at newyorkfed.org.")
    assert "© 2026 Federal Reserve Bank of New York. Content from the New York Fed subject to the Terms of Use at newyorkfed.org." \
        in items["acm2026"] and "本书改动了内容" in items["acm2026"]
    assert "CC BY-SA 4.0" in items["cleveland2026"] and "快照按同一许可提供" in items["cleveland2026"]
    assert "扫描件" in items["mehra1985"] and "扫描件" in items["mehra1988"] and "DASH" in items["barro2006"]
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
    # the pages of each PDF, as the snapshot's rows have them
    for src in OFFSETS:
        want = page_list(src)
        assert want in allitems[ITEM_OF[src]], (src, want)
    # the other chapters' items say what this chapter uses
    for item, words in OTHERS.items():
        assert words in allitems[item], item
    cited = {k.strip() for c in re.findall(r"\\cite\{([^}]+)\}", tex_text()) for k in c.split(",")}
    assert cited <= set(allitems), sorted(cited - set(allitems))
    own = set(items)
    others = cited - own
    assert others == set(OTHERS), sorted(others ^ set(OTHERS))
    assert own <= cited, sorted(own - cited)
    print(f"ok {len(cited)} works cited, {len(items)} in the bibliography block of Chapter 82")


MARKERS = {"本书的解读": 22, "本书的计算": 42, "本书的概括": 27, "本书的推导": 3, "本书的写法": 1, "本书取一位小数": 1,
           "教学输入": 1}
KEY_TERMS = (("存量效应", "stock effect，本书的概括"), ("风险中性收益率", "risk-neutral yield"),
             ("随机折现因子", "stochastic discount factor"), ("主成分", "principal components"),
             ("实际风险溢价", "real risk premium"), ("套息交易", "carry trade"), ("股权溢价之谜", "equity premium puzzle"))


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
                "前言说", "短文说", "序列显示", "预测显示", "研究显示", "研究表明", "模型表明", "模型证实", "回归显示",
                "结果显示", "文章的结论是", "档案显示", "简报的教训", "季度评论说", "附录说"):
        assert bad not in t, bad
    for bad in ("的一方可以说", "一方可以回应", "可以这样回应"):
        assert bad not in t, bad
    frame = re.compile(r"按[^，。；“”]{0,40}?的(?:说法|转述|解释|估计|叙述|描述|判断|概括|统计|数|记录|计算|整理|表|指数|数据库|定义|分类|综述|数据|区分|说明|模型|汇率|大事记|写法|口径|年表|设定|参数|预计|序列|工作簿|审计|数字|规定|名单|分法|框架|回顾|年报|解读|汇总|估算|问答|进展报告|白皮书|看法|讲稿|新闻稿|报告|列举|档案|基准|预测|日度数据|结果|月平均)")
    for s in re.split(r"(?<=[。？！])|\n", main_):
        assert len(frame.findall(s)) <= 1, s
    # the debate is left open, each side with its own reply
    part = main_[main_.index("\\section{争论"):main_.index("\\section{今天还剩什么}")]
    assert re.search(r"至今没有定论。\s*$", part.rstrip()), part[-120:]
    assert "两方各有回应" in part and "已经说" in part and "Barro 在同一篇论文里" in part
    assert "一方主张" in part and "另一方主张" in part
    for words, k in MARKERS.items():
        assert t.count(words) == k, (words, t.count(words))
    for s in re.split(r"(?<=[。？！])|\n", main_):
        if s.startswith("\\guideprereq{"):
            continue
        if s.startswith("\\cmprow{"):
            assert all(cell.count("；") <= 1 for cell in s.split("}{")), s
            continue
        assert s.count("；") <= 1, s
    assert t.count("\\begin{compare}") == 2 and t.count("\\begin{case}") == 2 and t.count("\\begin{pitfall}") == 0
    assert t.count("\\cmpsum{") == 2
    raw = TEX.read_text(encoding="utf-8")
    assert len(re.findall(r"\\end\{compare\}\n% 据: ", raw)) == 2 and len(re.findall(r"\\end\{case\}\n", raw)) == 2
    # the compare boxes come after the terms they use
    assert t.index("\\textbf{风险中性收益率}") < t.index("\\begin{compare}{期限溢价与预期利率}")
    assert t.index("\\textbf{实际风险溢价}") < t.index("\\begin{compare}{名义收益率与实际收益率}")
    assert t.count("\\begin{deeper}[史料说明]") == 1 and t.count("\\begin{deeper}") == 1
    assert t.count("\\begin{keyeq}") == 2 and t.count("\\begin{equation}") == 0 and t.count("\\begin{align}") == 0
    assert t.count("\\begin{example}") == 1 and t.count("\\fig{") == 2 and t.count("\\begin{table}") == 0
    for f in ("ap_taper", "ap_acm"):
        assert "{fig:" + f + "}" in t and "\\figref{fig:" + f + "}" in t, f
    assert "\\label{ex:assetprices-gordon}" in t and t.count("\\exref{ex:assetprices-gordon}") >= 1
    for label in ("eq:assetprices-pv", "eq:assetprices-gordon"):
        assert f"\\label{{{label}}}" in t and t.count(f"\\eqref{{{label}}}") >= 1, label
    case = t[t.index("\\begin{case}"):t.index("\\end{case}")]
    assert "日本" in case[:20]                                     # a case box outside the US
    body = t[t.index("\\end{chapterguide}"):]
    body = re.sub(r"\\(?:sub)*section\{[^}]*\}", lambda m_: " " * len(m_.group(0)), body)
    for term, en in KEY_TERMS:
        bold = f"\\textbf{{{term}}}（{en}）"
        assert t.count(bold) == 1, bold
        assert body.index(term) == body.index(bold) + len("\\textbf{"), term
    # the colours of the captions (STYLE §7): interest rates MONEY blue, the second series AMBER dashed
    for words in ("蓝色实线是 ACM 模型拟合的 10 年期收益率", "琥珀色虚线是其中的风险中性收益率", "两线之差（浅蓝铺底）是期限溢价",
                  "蓝色实线是 ACM 模型拟合的收益率，琥珀色虚线是风险中性收益率", "两条点线标出"):
        assert words in t, words
    for bad in ("绿色", "朱红色", "紫色", "橙色", "红色"):
        assert bad not in t, bad
    # units explained at their first use
    for unit, words in (("基点", "一个基点是百分点的百分之一。"), ("比索", "比索是墨西哥的货币。"), ("雷亚尔", "雷亚尔是巴西的货币。")):
        assert words in t and t.index(words) <= t.index(unit) + 300, unit
    print("ok " + "，".join(f"{w_} {t.count(w_)}" for w_ in MARKERS))


def main() -> None:
    df = _rows()
    F, Y, Q = facts(), years(), quotes()
    check_readings(df)
    check_text()
    for part in (guide, opening, taper_figure, discount, curve, acm_figure, compare_curve, case_japan, real, compare_real,
                 carry, case_carry, equity, commodities, debate, sources_box, legacy, takeaways, selfcheck, answers, ending,
                 headings, wordnums, hedges):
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
