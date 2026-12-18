"""Chapter 79 (人口、AI 与长期增长): every number and every quotation in zh/ch79_demography.tex.

    python3 checks/check_ch79.py

Inputs:
  demography79_facts        quotations of the chapter's sources with their page: the release of China's National Bureau
                            of Statistics of 17 January 2023 and Wang Pingping's article of 18 January 2023; the
                            Bureau's communique for 2025; Goodhart and Pradhan's BIS Working Paper 656 (2017); Auclert,
                            Malmberg, Martenet and Rognlie's BFI Working Paper 2021-98; Mian, Straub and Sufi's Jackson
                            Hole paper (2021); the speeches of Shirakawa (30 May 2012) and Shirai (September 2012), the
                            Bank of Japan's page on its 30th Governor and Keio University's page on Shirai; Acemoglu's
                            'The Simple Macroeconomics of AI' (12 May 2024); Aghion and Bunel's note (June 2024); Byrne,
                            Fernald and Reinsdorf's FEDS paper 2016-017; Cook's speech of 28 September 2026; the Library of
                            Congress's records of Shirakawa and Shirai.
  demography79_wpp          the United Nations' World Population Prospects 2024 (medium variant): population, the three
                            broad age groups, the total fertility rate and life expectancy of Japan, China, the Republic
                            of Korea, India and the World, 1950-2100. data/fetch/demography79.py fetches the documents,
                            builds this snapshot and checks each quotation (a PDF's on its page).
  endogenous_tfp            Fernald's annual growth of business-sector TFP, 1950-2025 (Chapter 56's snapshot)
  zh/...                    the statements of other chapters that this chapter repeats (EVENTS, told()); the chapters
                            that point here (POINTERS)

This script

1. reads the numbers of every row of demography79_facts from its quotation by the rules of READINGS (or every
   figure, ALL) and compares them with the value column;
2. checks that the text quotes nothing word for word (no “…”);
3. checks each number of the text with said(): the phrase is in the text and each number is the value of a row, a
   number another chapter prints, a number of the data snapshots or a result of the book's model; every Arabic number of
   the text must lie in a phrase said() read (coverage()); every chain a = b of plain arithmetic in the text's math
   holds (arithmetic());
4. checks the life-cycle model with a pay-as-you-go pension (the key equation, the example and fig:dg_life), the
   data of the figures (figsrc/fig_ch79.py imports them from here), the dates, the life dates, what other chapters
   tell, the licences and the bibliography block;
5. lists the rows no "% 据:" anchor of the text names (common.anchors).

SciPy is used as it is: scipy.integrate.quad integrates the wealth and the saving of the life-cycle model over the ages
(the kink at retirement passed as a break point); the closed form of the key equation at zero growth is checked
against it, and the aggregate saving (the integral of each age's saving) against n times the wealth.

Set CH79_TEX to a scratch copy of the chapter to run the checks on it (mutation tests).
"""
from __future__ import annotations
import datetime as dt
import os
import re
import unicodedata
from fractions import Fraction
from functools import lru_cache
from importlib.metadata import version as dist_version
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.integrate import quad

from common import ROOT, anchors, load_snapshot, quoted

TEX = Path(os.environ.get("CH79_TEX", ROOT / "zh" / "ch79_demography.tex"))   # a scratch copy for mutation tests
GUIDE = "老龄化会推高还是压低通胀与利率？AI 能不能扭转生产率的放缓？"             # Chapter 78's last words
NEXT = "宏观经济学只有一个地球、一段历史，怎样判断一个理论是对的？"               # Chapter 80's guide question
FETCH = "data/fetch/demography79.py"
SNAP, WPP, TFP = "demography79_facts", "demography79_wpp", "endogenous_tfp"
MONTHS = {"January": 1, "February": 2, "March": 3, "April": 4, "May": 5, "June": 6, "July": 7, "August": 8,
          "September": 9, "October": 10, "November": 11, "December": 12}
# the numbers some quotations write in words
WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "thirty": 30, "three decades": 30}
LOCS = {"日本": "Japan", "中国": "China", "韩国": "Republic of Korea", "印度": "India", "世界": "World"}


# ---------------------------------------------------------------------------------------------------
# Loaders
def num(s: str) -> float:
    """A number of the value column: '7', '-0.60' or a fraction '1/3'."""
    return float(Fraction(s)) if "/" in s else float(s)


@lru_cache(maxsize=None)
def _rows() -> pd.DataFrame:
    """The rows of demography79_facts."""
    df, m = load_snapshot(SNAP, dtype=str, keep_default_na=False)
    assert m["used_in"] == [79] and m["fetch"] == FETCH and m["retrieved"] == "2026-12-17"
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


# ---------------------------------------------------------------------------------------------------
# The data: the United Nations' population, Fernald's TFP
@lru_cache(maxsize=None)
def wpp() -> pd.DataFrame:
    """(location, year) -> pop, young (0-14), working (15-64), old (65+), thousands; tfr; lex."""
    df, m = load_snapshot(WPP)
    assert m["used_in"] == [79] and m["fetch"] == FETCH and m["retrieved"] == "2026-12-17" and m["citation"] == "unwpp2024"
    assert "@" not in str(m)
    assert "World Population Prospects 2024, medium variant" in m["title"].replace(" (", ", ").replace(")", "")
    assert "CC BY 3.0 IGO" in m["license"] and "could not be read" in m["license"]
    assert "its values from 2024 on are projections" in m["notes"]
    assert "(young + old) / working" in m["notes"] and "old / (young + working + old)" in m["notes"]
    assert set(df["location"]) == set(LOCS.values())
    for loc, g in df.groupby("location"):
        assert list(g["year"]) == list(range(1950, 2101)), loc
    assert (abs(df["pop"] - df[["young", "working", "old"]].sum(axis=1)) < 0.01).all()   # the age groups add up
    return df.set_index(["location", "year"]).sort_index()


def col(loc: str, c: str) -> pd.Series:
    """year -> the column of the location ('日本' or 'Japan')."""
    return wpp().loc[LOCS.get(loc, loc)][c]


def share65(loc: str) -> pd.Series:
    """year -> the share (%) of the population aged 65 and over."""
    g = wpp().loc[LOCS.get(loc, loc)]
    return 100 * g["old"] / (g["young"] + g["working"] + g["old"])


def dependency(loc: str) -> pd.Series:
    """year -> the total dependency ratio: those aged 0-14 and 65+ per hundred aged 15-64 (Shirai's definition)."""
    g = wpp().loc[LOCS.get(loc, loc)]
    return 100 * (g["young"] + g["old"]) / g["working"]


def peak(loc: str, c: str = "pop") -> int:
    return int(col(loc, c).idxmax())


@lru_cache(maxsize=None)
def tfp() -> pd.Series:
    """year -> Fernald's growth of business-sector TFP (%), 1950-2025 (Chapter 56's snapshot)."""
    df, m = load_snapshot(TFP)
    assert 79 in m["used_in"] and 56 in m["used_in"] and m["citation"] == "fernald2014"
    assert "Chapter 79 averages" in m["notes"]
    s = df.set_index("year")["dtfp"]
    assert s.index[0] == 1950 and s.index[-1] == 2025 and len(s) == 76
    return s


def tfp_mean(a: int, b: int) -> float:
    """The average annual TFP growth (%) of the years a to b."""
    return float(tfp().loc[a:b].mean())


# ---------------------------------------------------------------------------------------------------
# The life-cycle model of Chapter 39 with a pay-as-you-go pension (the book's setting)
def lifecycle(n: float, L: float = 50.0, N: float = 40.0, theta: float = 0.0) -> dict[str, float]:
    """Work N years at wage 1, live L years, interest zero, no bequest. Workers pay tau of the wage, retirees get theta
    a year; tau N = theta (L - N) balances the pension without population growth. Consumption c is flat over life; the
    wealth of age a is w(a). With population growing at n (cohorts weighted e^{-na}): W/Y_L is the integral of
    e^{-na} w(a) over the integral of e^{-na} over the working years; the saving rate s = n W/Y_L, checked against the
    integral of each age's saving e^{-na} w'(a) (scipy.integrate.quad, the kink at N as a break point)."""
    tau = theta * (L - N) / N
    c = (N * (1 - tau) + theta * (L - N)) / L
    k = 1 - tau - c                                          # saving a year while working

    def w(a: float) -> float:
        return a * k if a <= N else N * k - (a - N) * (c - theta)

    def dw(a: float) -> float:
        return k if a < N else -(c - theta)

    assert abs(w(L)) < 1e-12 and abs(c - N / L) < 1e-12        # nothing is left; consumption is N/L a year
    W = quad(lambda a: np.exp(-n * a) * w(a), 0, L, points=[N], epsabs=1e-12, epsrel=1e-12)[0]
    YL = quad(lambda a: np.exp(-n * a), 0, N, epsabs=1e-12, epsrel=1e-12)[0]
    S = quad(lambda a: np.exp(-n * a) * dw(a), 0, L, points=[N], epsabs=1e-12, epsrel=1e-12)[0]
    s = n * W / YL
    assert abs(S / YL - s) < 1e-9, (n, L, N, theta)          # aggregate saving = n times the wealth
    return {"W": W / YL, "s": s, "tau": tau, "c": c, "k": k, "share": N / L}


def closed(L: float, N: float, theta: float) -> float:
    """The key equation at n = 0: W/Y_L = (L - N)/2 (1 - theta L/N)."""
    return (L - N) / 2 * (1 - theta * L / N)


@lru_cache(maxsize=None)
def example() -> dict[str, float]:
    """ex:demography-lifecycle: L = 50, N = 40; (1) n from 2% to 0; (2) L = 55; (3) theta = 0.4, and at L = 55 a higher
    tau (theta kept) or a lower theta (tau kept)."""
    a2, a0 = lifecycle(0.02), lifecycle(0.0)
    b0, b2 = lifecycle(0.0, L=55), lifecycle(0.02, L=55)
    p = lifecycle(0.0, theta=0.4)
    up_tau = lifecycle(0.0, L=55, theta=0.4)                   # theta kept: tau rises to 0.4 x 15/40
    theta_low = p["tau"] * 40 / 15                             # tau kept at 0.1: theta falls
    up_theta = lifecycle(0.0, L=55, theta=theta_low)
    for x, (L, th) in ((a0, (50, 0)), (b0, (55, 0)), (p, (50, 0.4)), (up_tau, (55, 0.4)), (up_theta, (55, theta_low))):
        assert abs(x["W"] - closed(L, 40, th)) < 1e-9, (L, th)            # the key equation
    assert abs(up_theta["tau"] - p["tau"]) < 1e-12
    return {"W2": a2["W"], "s2": a2["s"], "W0": a0["W"], "s0": a0["s"], "W55": b0["W"], "s55": b2["s"],
            "share50": a0["share"], "share55": b0["share"], "tau": p["tau"], "Wp": p["W"], "tau55": up_tau["tau"],
            "Wtau": up_tau["W"], "theta55": theta_low, "Wtheta": up_theta["W"],
            "s4": lifecycle(0.04)["s"], "W4": lifecycle(0.04)["W"]}


def hulten() -> dict[str, float]:
    """eq:demography-hulten with Acemoglu's three numbers: exposed share x, profitable share z, cost saving kappa."""
    F = facts()
    x, z, kappa = F["ac_20"][0] / 100, F["ac_23"][0] / 100, F["ac_144"][0] / 100
    return {"x": x, "z": z, "kappa": kappa, "dA": x * z * kappa}


def jones(n: float, lam: float = 1.0, phi: float = 0.5) -> float:
    """Chapter 56's eq:endogenous-jones: g = lambda n/(1 - phi)."""
    return lam * n / (1 - phi)


# ---------------------------------------------------------------------------------------------------
# 1. Readings of the quotations
FIGURES = re.compile(r"((?<![\w)%.,])[-−])?(\d[\d,]*(?:\.\d+)?|\.\d+)")


def figure(s: str) -> float:
    """'7,170', '.27', '-0.4', '−0.75' and full-width digits."""
    return float(unicodedata.normalize("NFKC", s).replace(",", "").replace("−", "-"))


HOW = {"num": figure, "word": lambda s: float(WORDS[s])}
# id -> [(phrase, how)], in order. A phrase 'context|word' is searched from the end of the previous match and read from
# `word`. The Bank of Japan prints the term as 'YYYY. M. D'; Acemoglu writes a range with a minus sign.
READINGS: dict[str, list[tuple[str, str]]] = {
    "bj_term": [("from |2008", "num"), (". |4", "num"), (". |9", "num"), ("to |2013", "num"), (". |3", "num"),
                (".|19", "num")],
    "ac_gdp": [("by |0.93", "num"), ("− |1.16", "num"), ("next |10", "num")],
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


N_QUOTED = 94
# printed page = PDF page + offset
OFFSETS = {"amm_79": -1, "mss_79": 386, "acem_79": -1, "ab_79": 0, "bfr_79": -2}
WEB = ("nbs22_79", "cnstat_79", "nbswpp_79", "shir_79", "shirai_79", "bojgov_79", "keio_79", "cook26_79")
RECORDS = ("loc_shirai79", "loc_shirakawa79")
# Goodhart and Pradhan's paper has no page numbers: the cover of LSE Research Online, then the paper
UNNUMBERED = {("gp_79", p) for p in range(1, 13)} | {("amm_79", 1), ("acem_79", 1), ("bfr_79", 1), ("bfr_79", 2)}


def check_readings(df: pd.DataFrame) -> None:
    src = meta()["sources"]
    n = 0
    bad_rows = []
    for r in df.itertuples():
        assert r.quote, f"{r.id}: no quotation"
        assert "@" not in r.quote + r.note, f"{r.id}: an e-mail address"
        for bad in ("We thank", "wish to thank", "would like to thank", "grateful", "Tel.", "Fax", "Phone", "Acknowledg",
                    "ACKNOWLEDG", "Contact", "CONTACT", "email", "e-mail", "Email", "Department of Econ",
                    "Correspondence", "Reprint", "reprint", "Corresponding", "media@", "Twitter", "enquiries",
                    "dedicat", "Dedicat", "Spokesperson", "Press Office", "Media Relations", "Press and Public",
                    "Avenue", "Boulevard", "Street", "Chuo-ku", "Nihonbashi", "born in", "Born in", "Birthplace",
                    "married", "her children", "his children", "wife", "husband", "Director of", "Outside Director", "homepage",
                    "Homepage", "University of Chicago", "Princeton", "Harvard", "Massachusetts Institute"):
            assert bad not in r.quote, (r.id, bad)                       # no contact, affiliation or personal line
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
    assert set(OFFSETS) | {"gp_79"} | set(WEB) | set(RECORDS) == set(src)
    assert all(s.get("user_agent") == "curl/8.5.0" and s["retrieved"] == "2026-12-17" for s in src.values())
    assert not any(s.get("columns") for s in src.values())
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
            assert (r.file, int(u.group(1))) in UNNUMBERED, (r.id, r.juan)
            continue
        assert r.file != "gp_79", r.id                                   # every page of it is unnumbered
        g = re.fullmatch(r"p\. (-?\d+) \(PDF p\. (\d+)\)", r.juan)
        assert g, (r.id, r.juan)
        printed, pdf = int(g.group(1)), int(g.group(2))
        assert printed == pdf + OFFSETS[r.file], (r.id, r.juan)
        assert not any(f == r.file and pdf <= p_ for f, p_ in UNNUMBERED), r.id    # past the unnumbered front pages
    # the versions
    for key, words in (("nbs22_79", "国家统计局，《2022 年国民经济顶住压力再上新台阶》，2023 年 1 月 17 日"),
                       ("cnstat_79", "《中华人民共和国 2025 年国民经济和社会发展统计公报》，2026 年 2 月 28 日"),
                       ("cnstat_79", "第 78 章读过的同一页，key cnstat_78"),
                       ("nbswpp_79", "王萍萍，《人口总量略有下降 城镇化水平继续提高》，2023 年 1 月 18 日"),
                       ("nbswpp_79", "转载自中国经济网"),
                       ("gp_79", "Charles Goodhart and Manoj Pradhan, 'Demographics will reverse three multi-decade global trends'"),
                       ("gp_79", "BIS Working Papers No 656, 2017"), ("gp_79", "18 May 2017 in LSE Research Online"),
                       ("gp_79", "the cover page of LSE Research Online, then the paper without page numbers"),
                       ("amm_79", "Adrien Auclert, Hannes Malmberg, Frédéric Martenet and Matthew Rognlie"),
                       ("amm_79", "Becker Friedman Institute Working Paper 2021-98, August 2021"),
                       ("amm_79", "the cover unnumbered, then printed page = PDF page - 1"),
                       ("mss_79", "Atif Mian, Ludwig Straub and Amir Sufi, 'What Explains the Decline in r*?"),
                       ("mss_79", "Jackson Hole, 2021, pp. 387 ff."), ("mss_79", "printed page = PDF page + 386"),
                       ("shir_79", "Masaaki Shirakawa, 'Demographic Changes and Macroeconomic Performance: Japanese Experiences'"),
                       ("shir_79", "Tokyo, May 30, 2012"),
                       ("shirai_79", "Sayuri Shirai, 'Have Demographic Changes Affected Japan's Macroeconomic Performance?"),
                       ("shirai_79", "given September 3-7, 2012; the page is dated September 7, 2012"),
                       ("bojgov_79", "'The 30th Governor : Masaaki Shirakawa'"),
                       ("keio_79", "Keio University, Researchers Information System, 'Shirai, Sayuri'"),
                       ("acem_79", "Daron Acemoglu, 'The Simple Macroeconomics of AI'"), ("acem_79", "May 12, 2024"),
                       ("acem_79", "the title page unnumbered, then printed page = PDF page - 1"),
                       ("ab_79", "Philippe Aghion and Simon Bunel, 'AI and Growth: Where Do We Stand?', note, June 2024"),
                       ("ab_79", "printed page = PDF page"),
                       ("bfr_79", "David M. Byrne, John G. Fernald and Marshall B. Reinsdorf"),
                       ("bfr_79", "Finance and Economics Discussion Series 2016-017"), ("bfr_79", "March 2016"),
                       ("bfr_79", "two pages unnumbered, then printed page = PDF page - 2"),
                       ("cook26_79", "Lisa D. Cook"), ("cook26_79", "Oakland, California, September 28, 2026"),
                       ("loc_shirai79", "'Shirai, Sayuri' (no94011424)"),
                       ("loc_shirakawa79", "'Shirakawa, Masaaki' (no2001002607)")):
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
    Chapter 80's question; the chapter quotes nothing word for word."""
    t = tex_text().rstrip()
    assert t.endswith(NEXT), "the last words are not Chapter 80's question"
    assert t.count(GUIDE) == 3 and "\\guidequestion{" + GUIDE in t and "\\cite{acemoglu2024}。" + GUIDE in t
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
# 4. The text, section by section
def guide(F, Y, Q):
    plan = (ROOT / "docs" / "PLAN.md").read_text(encoding="utf-8")
    for goal in ("用生命周期模型分析人口老龄化对储蓄、利率与劳动供给的影响", "对照古德哈特与 Pradhan 关于人口逆转的论点与相反的观点",
                 "概括生产率放缓的证据与关于 AI 影响的早期估计", "讨论数字经济下 GDP 的测量难题"):
        assert goal in plan, goal
        say(f"\\item {goal}")
    say("\\guideprereq{\\chref{ch:endogenous}\\enspace\\nameref{ch:endogenous}；\\chref{ch:stagnation}\\enspace"
        "\\nameref{ch:stagnation}}")


def opening(F, Y, Q):
    d = F["nbs_date"]
    assert dt.date(int(d[0]), int(d[1]), int(d[2])).weekday() == 1                      # a Tuesday
    said("2023 年 1 月 17 日是星期二（本书的核对）", *d)
    has("nbs_head", "人口总量有所减少")
    p = F["nbs_pop"]
    said("2022 年末，全国人口 141,175 万人，比上年末减少 85 万人", Y["nbs_pop"], p[0], p[1])
    b = F["nbs_births"]
    assert b[0] < b[2] and b[4] < 0
    said("全年出生 956 万人，死亡 1,041 万人，死的比生的多", b[0], b[2])
    w = F["wpp_date"]
    assert dt.date(*map(int, w[:3])) - dt.date(*map(int, d)) == dt.timedelta(days=1)
    say("第二天，国家统计局人口和就业统计司司长王萍萍（生卒年未详）撰文解释")
    has("wpp_author", "国家统计局人口和就业统计司司长"), has("wpp_title", "王萍萍")
    say("她说，人口略有下降，主要是因为出生的人少了")
    has("wpp_cause", "略有下降主要是由于出生人口减少")
    c = F["wpp_change"]
    assert c[0] == b[0] and c[3] == b[2]
    said("出生人口比 2021 年少了 106 万，死亡人口多了 27 万", c[1], c[2], c[5])
    has("wpp_change", "减少 106 万人", "增加 27 万人")
    v = F["wpp_women"]
    said("出生减少，一是育龄妇女少了，15—49 岁的少了 400 多万", v[1], v[2], v[4])
    has("wpp_women", "400 多万人")
    said("其中 21—35 岁、生育最旺盛的少了近 500 万", v[5], v[6], v[7])
    has("wpp_women", "近 500 万人"), has("wpp_fert", "生育水平继续下降")
    say("二是生育水平继续下降")
    o = F["nbs_old"]
    said("2022 年末，65 岁及以上的有 20,978 万人，占全国人口的 14.9\\%", Y["nbs_old"], o[3], o[4], o[5])
    k = F["nbs_working"]
    said("16—59 岁的劳动年龄人口占 62.0\\%", k[0], k[1], k[3])
    l = F["wpp_labor"]
    said("按王萍萍，这部分人比 2021 年少了 666 万", l[0], l[3])
    assert (l[1], l[2]) == (k[0], k[1])
    told("ch21_divergence", "如今许多国家的生育率已经低于更替水平，人口减少，劳动变得稀缺")
    say("\\chref{ch:divergence}讲过，如今许多国家的生育率已经低于更替水平，人口减少，劳动变得稀缺。")
    a = F["ac_chatgpt"]
    said("2022 年 11 月 30 日，ChatGPT 发布", a[1], month("ac_chatgpt", "November"), a[0])
    said("按 Acemoglu 的说法，两个月后每月的用户估计就有 1 亿，是历史上传播最快的技术平台", a[2] / 100)
    has("ac_chatgpt", "only two months after launch", "fastest spreading tech platform in history", "estimated")


def world(F, Y, Q):
    df = wpp()
    yrs = df.index.get_level_values("year")
    said("联合国人口司的《世界人口展望》2024 年版，给出各国 1950—2100 年的人口", 2024, yrs.min(), yrs.max())
    said("2024 年以后的数是预测，本书用它的中位方案（本书的设定）", 2024)
    pk = {k: peak(k) for k in ("日本", "韩国", "中国", "世界")}
    said("按这一版，日本的人口 2009 年最多，韩国是 2020 年，中国是 2021 年（本书的计算）", pk["日本"], pk["韩国"], pk["中国"])
    c = col("中国", "pop")
    assert c[2100] < c[pk["中国"]] / 2
    said("到 2100 年，中国只剩约 6.3 亿，不到 2021 年的一半（本书的计算）", 2100, c[2100] / 1e5, pk["中国"])
    said("世界的人口要到 2084 年才最多，约 102.9 亿（本书的计算）", pk["世界"], col("世界", "pop").max() / 1e5)
    say("\\textbf{总和生育率}（total fertility rate）是照某一年各年龄的生育率，一个妇女一生平均生的孩子数（本书的解读）")
    tfr = {k: col(k, "tfr")[2023] for k in ("韩国", "中国", "日本", "世界")}
    said("2023 年，韩国约 0.7，中国约 1.0，日本约 1.2（本书的计算）", 2023, tfr["韩国"], tfr["中国"], tfr["日本"])
    said("世界平均约 2.3（本书的计算）", tfr["世界"])
    j = share65("日本")
    said("65 岁及以上的人占日本人口的比重，1990 年是 12.2\\%，2023 年是 29.6\\%（本书的计算）", 65, 1990, j[1990], 2023, j[2023])
    said("按中位方案，2050 年日本是 37.5\\%，韩国是 39.7\\%（\\figref{fig:dg_pop}；本书的计算）", 2050, j[2050],
         share65("韩国")[2050])
    said("中国从 2023 年的 14.3\\% 升到 2050 年的 30.9\\%（本书的计算）", 2023, share65("中国")[2023], 2050,
         share65("中国")[2050])
    said("世界是从 10.0\\% 升到 16.3\\%（本书的计算）", share65("世界")[2023], share65("世界")[2050])
    said("本书把 15—64 岁的人叫劳动年龄人口（本书的设定）", 15, 64)
    wk = {k: peak(k, "working") for k in ("日本", "中国", "韩国")}
    said("日本的劳动年龄人口 1995 年最多，中国是 2015 年，韩国是 2017 年（本书的计算）", wk["日本"], wk["中国"], wk["韩国"])
    has("si_def", "total dependency ratio", "youth and elderly population over the working-age population")
    said("0—14 岁与 65 岁及以上的人数之和，除以劳动年龄人口，叫\\textbf{总抚养比}（total dependency ratio）", 0, 14, 65)
    dj = dependency("日本")
    said("日本的总抚养比 1992 年最低，每百个劳动年龄人口对应 42.9 人（本书的计算）", int(dj.idxmin()), dj.min())
    said("中国是 2010 年最低，韩国是 2016 年（本书的计算）", int(dependency("中国").idxmin()), int(dependency("韩国").idxmin()))
    said("按中位方案，2050 年日本是 95.0，韩国是 90.5，中国是 69.1（本书的计算）", 2050, dj[2050], dependency("韩国")[2050],
         dependency("中国")[2050])
    # the caption of fig:dg_pop
    said("（a）65 岁及以上的人占总人口的比重，\\%。（b）总抚养比，即 0—14 岁与 65 岁及以上的人数之和除以 15—64 岁的人数，每百人。",
         65, 0, 14, 65, 15, 64)
    say("日本（绿色实线）、中国（琥珀色虚线与方块）、韩国（浅绿色点划线）、世界（灰色点线）。")
    said("1950—2100 年，2024 年以后是中位方案的预测，灰色竖线标出 2024 年。本书的计算与作图。数据：联合国《世界人口展望》2024 年版。",
         1950, 2100, 2024, 2024, 2024)
    # Lewis
    told("ch41_development", "刘易斯说，无限的劳动供给最终来自人口压力，是人口周期的一个阶段")
    said("\\chref{ch:development}讲过，刘易斯（W. Arthur Lewis，1915—1991）说，无限的劳动供给最终来自人口压力，是人口周期的一个阶段",
         *told("ch41_development", "刘易斯（W. Arthur Lewis，1915—1991）"))
    wc = col("中国", "working")
    assert all(wc[y] < wc[wk["中国"]] for y in range(wk["中国"] + 1, 2101))   # never again as many (2024-2027 rise a little)
    said("中国的劳动年龄人口 2015 年约 10.0 亿，按中位方案，2050 年只剩约 7.5 亿（本书的计算）", wk["中国"], wc[wk["中国"]] / 1e5,
         2050, wc[2050] / 1e5)
    say("这个条件在变（本书的解读）")


def lifecycle_section(F, Y, Q):
    said("\\chref{ch:consumption}讲过莫迪利亚尼（Franco Modigliani，1918—2003）的精简模型",
         *told("ch39_consumption", "莫迪利亚尼（Franco Modigliani，1918—2003）"))
    for words in ("收入在退休以前不变，退休以后为零，利率为零，一生的消费保持不变，不留遗产", "财富收入比等于退休年数的一半",
                  "经济增长时，储蓄率等于增长率乘以财富收入比"):
        told("ch39_consumption", words)
        say(words)
    told("ch39_consumption", "工作$N$年，一生$L$年")
    say("一个人工作$N$年，一生$L$年。在静止的经济里，财富收入比等于退休年数的一半。")
    said("本书在模型里加上\\textbf{现收现付}（pay-as-you-go）的养老金：在职者按工资的比例$\\tau$缴费，当年就付给退休者，"
         "每人每年$\\theta$，工资为 1（本书的设定）", 1)
    say("人口不增长时，收支相抵要求$\\tau N=\\theta(L-N)$（本书的推导）")
    x = lifecycle(0.0, theta=0.4)
    assert abs(x["c"] - 40 / 50) < 1e-12 and abs(x["k"] - (1 - x["tau"] - 40 / 50)) < 1e-12
    said("一生的消费仍是每年$N/L$，工作时每年存$1-\\tau-N/L$（本书的推导）", 1)
    say("一生缴的与领的相等，所以一生的消费仍是每年$N/L$")           # tau N = theta (L - N): what is paid is received
    assert abs(x["tau"] * 40 - 0.4 * (50 - 40)) < 1e-12
    say("设人口的增长率为$n$，总储蓄率为$s$，财富为$W$，劳动收入为$Y_L$，则（本书的推导）")
    said("s=n\\,\\frac{W}{Y_L},\\qquad \\frac{W}{Y_L}\\Big|_{n=0}=\\frac{L-N}{2}\\Bigl(1-\\frac{\\theta L}{N}\\Bigr).", 2, 1)   # n=0 is a subscript
    for L, N, th in ((50, 40, 0.0), (60, 45, 0.3), (55, 40, 0.25)):                  # the closed form against quad
        assert abs(lifecycle(0.0, L, N, th)["W"] - closed(L, N, th)) < 1e-9
    assert closed(50, 40, 0) == (50 - 40) / 2
    said("没有养老金时$\\theta=0$，第二个式子就是退休年数的一半（本书的推导）", 0)
    say("老龄化在式里有两股力量（本书的解读）。一股是人口增长放慢，$n$下降。")
    told("ch39_consumption", "财富收入比却随增长率提高而下降，零增长时最大")
    say("\\chref{ch:consumption}讲过，财富收入比却随增长率提高而下降，零增长时最大。")
    e = example()
    assert e["s2"] > e["s0"] == 0 and e["W0"] > e["W2"]
    say("$n$降低，储蓄率降低，财富收入比反而升高（本书的解读）")
    assert lifecycle(0.0, L=55)["W"] > lifecycle(0.0)["W"]
    say("另一股是寿命延长，退休期$L-N$变长，财富收入比升高（本书的推导）")
    # after the example and the figure
    assert e["s55"] > e["s2"]
    said("按同一模型，人口增长 2\\% 时，一生 55 年的储蓄率约 11.9\\%（\\figref{fig:dg_life}；本书的计算）", 2, 55,
         100 * e["s55"])
    said("这比一生 50 年时的约 8.2\\% 高（本书的计算）", 50, 100 * e["s2"])
    say("劳动供给的变化，要看在职者占的比重。工作年数不变，寿命越长，这个比重越低（本书的解读）")
    told("ch42_eastasia", "Krugman 说，新加坡的就业比例差不多翻了一番，不可能再翻一番")
    say("\\chref{ch:eastasia}讲过，Krugman 说，新加坡的就业比例差不多翻了一番，不可能再翻一番\\cite{krugman1994}。")
    hor = "按 Horioka（2024）的综述，人口年龄结构的变化能解释日本家庭储蓄率过去与未来的大部分趋势，近年的下降则更多来自退休老人储蓄率的下降"
    said("\\chref{ch:consumption}讲过，" + hor, *told("ch39_consumption", hor))
    say("模型把利率定为零，只说人们想持有多少财富（本书的解读）")


def example_lifecycle(F, Y, Q):
    e = example()
    said("取\\chref{ch:consumption}的一生$L=50$年、工作$N=40$年，工资为 1，数字为教学输入", 50, 40, 1)
    told("ch39_consumption", "一生$L=50$年，退休 10 年，即$N=40$")
    said("（1）人口增长率从 2\\% 降到零，储蓄率与财富收入比怎样变？（2）工作年数不变，一生延长到 55 年呢？", 1, 2, 2, 55)
    said("（3）有现收现付的养老金，$\\theta=0.4$，$\\tau$是多少？一生延长到 55 年，提高$\\tau$与降低$\\theta$，财富收入比各是多少？",
         3, 0.4, 55)
    w39 = told("ch39_consumption", "财富收入比约 4.08，储蓄率约$0.02\\times4.08\\approx8.2\\%$")
    told("ch39_consumption", "按连续的年龄把各组的人数以每年 2\\% 递减加权")       # population growing at 2%
    assert round(e["W2"], 2) == w39[0] and round(100 * e["s2"], 1) == w39[3]
    said("（1）\\chref{ch:consumption}讲过，人口增长 2\\% 时，财富收入比约 4.08，储蓄率约$0.02\\times4.08\\approx8.2\\%$",
         1, 2, e["W2"], 0.02, e["W2"], 100 * e["s2"])
    assert e["s0"] == 0
    said("零增长时，储蓄率是零，财富收入比是$(50-40)/2=5$（本书的计算）", 50, 40, 2, e["W0"])
    say("储蓄的流量降了，财富的存量升了（本书的解读）")
    assert abs(e["W55"] / e["W0"] - 1.5) < 1e-9
    said("（2）财富收入比是$(55-40)/2=7.5$，升了一半（本书的计算）", 2, 55, 40, 2, e["W55"])
    said("在职者的比重从$40/50=80\\%$降到$40/55\\approx72.7\\%$（本书的计算）", 40, 50, 100 * e["share50"], 40, 55,
         100 * e["share55"])
    said("（3）$\\tau=0.4\\times10/40=0.1$，财富收入比是$5\\times(1-0.4\\times50/40)=2.5$（本书的计算）", 3, 0.4, 10, 40,
         e["tau"], e["W0"], 1, 0.4, 50, 40, e["Wp"])
    said("一生延长到 55 年，$\\theta$不变、$\\tau$提到 0.15，财富收入比是$7.5\\times(1-0.4\\times55/40)=3.375$，只升了 0.875（本书的计算）",
         55, e["tau55"], e["W55"], 1, 0.4, 55, 40, e["Wtau"], e["Wtau"] - e["Wp"])
    said("$\\tau$不变、$\\theta$降到$0.1\\times40/15\\approx0.267$，财富收入比是 4.75，升了 2.25（本书的计算）", e["tau"], 40, 15,
         e["theta55"], e["Wtheta"], e["Wtheta"] - e["Wp"])
    assert e["Wtheta"] - e["Wp"] > e["Wtau"] - e["Wp"] > 0
    # the caption of fig:dg_life
    said("\\chref{ch:consumption}的精简模型：工作 40 年，利率为零，没有养老金（本书的计算）", 40)
    said("（a）总储蓄率与人口增长率，\\%：一生 50 年（绿色实线），一生 55 年（琥珀色虚线与方块）", 50, 55)
    say("（b）财富与劳动收入之比，同样两条线。人口增长率为零时，两条线的储蓄率都是零，财富收入比是退休年数的一半。",
        "本书用 SciPy 的 quad 按年龄积分\\cite{scipy}")
    print(f"ok the life-cycle model: W/Y_L {e['W2']:.4f} and s {e['s2']:.4f} at n = 2%; {e['W0']:.1f} at n = 0; "
          f"{e['W55']:.1f} at L = 55; with the pension {e['Wp']:.2f}, {e['Wtau']:.3f} (tau up), {e['Wtheta']:.2f} "
          f"(theta down)")


def reversal(F, Y, Q):
    g = F["gp_date"]
    said("2017 年 5 月，古德哈特（Charles Goodhart，1936 年生）与 Pradhan 在一篇论文里提出一个论点，论文收入国际清算银行的工作论文", g[1],
         month("gp_date", "May"), *told("ch45_monetarism", "古德哈特（Charles Goodhart，1936 年生）"))
    has("gp_wp", "BIS working papers, 656"), has("gp_copyright", "Bank for International Settlements")
    said("他们说，30 多年来，全球的实际利率下降，发达经济的通胀与实际收入随之走低，不平等则急剧上升", word("gp_trends", "three decades"))
    has("gp_trends", "For over three decades", "global real interest rates have fallen", "inequality has risen sharply")
    said("他们认为，这些趋势出自 1980 年代以来空前的人口变化，加上中国与东欧的劳动力并入全球经济", F["gp_driven"][0])
    has("gp_driven", "unprecedented change in demography", "China and Eastern Europe")
    n = F["gp_numbers"]
    said("他们把 20—64 岁的人算作劳动人口", n[0], n[1])
    said("按他们的数，中国与东欧的劳动人口，1990 年是 8.2 亿，2014 年是 11.2 亿", n[3], n[2] / 100, n[5], n[4] / 100)
    said("工业国的劳动人口，同期从约 6.9 亿增加到约 7.6 亿", n[6] / 100, n[8] / 100)
    assert (n[7], n[9]) == (n[3], n[5])
    said("他们说，这使全球生产可用的劳动力一次性增加了 120\\%", F["gp_onetime"][0])
    has("gp_onetime", "one-time increase")
    c = F["gp_china_trade"]
    said("中国在世界贸易里的份额，1990 年略低于 2\\%，2014 年末将近 12\\%", c[1], c[0], c[3], c[2])
    has("gp_china_trade", "slightly less than 2%", "almost 12% by end-2014")
    said("1990 年中国与东欧的 8.2 亿约是工业国的 120\\%（本书的核对）", n[3], n[2] / 100, 100 * n[2] / n[6])
    has("gp_sweet", "dependency ratio was the critical factor", "sweet spot")
    say("他们说，最关键的是抚养比的下降，它给世界经济造成了一个最有利的时期")
    has("gp_turn", "worsen rapidly"), has("gp_care", "labour-intensive care")
    told("ch11_medieval", "黑死病（1348—1350）使英格兰人口在三年里减少约 46\\%，而且一个世纪没有恢复；土地没有减少，劳动变得稀缺")
    say("\\chref{ch:medieval}讲过，黑死病以后，土地没有减少，劳动变得稀缺。这一回劳动变得稀缺，是因为生得少、活得长（本书的解读）。")
    has("gp_allthree", "all three trends will reverse"), say("他们说，这一切要反过来了")
    has("gp_horizon", "medium and longer run", "temporary effect of central bank policy")
    say("他们说，这是中长期的情形，即央行对短期实际利率的暂时作用消退以后")
    has("gp_key", "lower both desired savings and desired investment", "will fall by more")
    has("gp_controversial", "most controversial proposition")
    has("gp_exante", "ex ante savings and ex ante investment", "falling when desired savings are greater than desired investment",
        "vice versa")
    say("实际利率调节的是事前的储蓄与投资之差，即想要的储蓄与想要的投资之差，前者多时利率下降，反之上升")
    has("gp_flat", "flat, or even rising, with age", "considerable transfer from workers to the old")
    say("他们说，从数据看，按年龄算的消费到老不降，甚至上升")
    has("gp_safety", "key political economy assumption", "safety net will remain in place")
    has("gp_housing", "raise, not lower, the desired stock of housing")
    has("gp_kl", "raising the K/L ratio", "is likely to")
    say("企业很可能多用资本，替代越来越稀缺、越来越贵的劳动")
    has("gp_tax", "tax rates on workers will have to rise markedly")
    has("gp_bargain", "stronger bargaining position", "higher wages")
    has("gp_dependents", "purely consumers", "inflationary impulse")
    has("gp_onechild", "one-child policy, extended for too long")
    has("gp_cnsave", "personal sector savings ratio", "China’s current account balance", "this has already begun")
    say("中国的个人储蓄率与经常账户顺差都会下降，他们说这已经开始了")
    has("gp_pushback", "lower potential output growth and hence real interest rates", "We agree")
    has("gp_same", "equally lessen the need for more capital, houses")
    say("他们说，前一半完全同意，后一半不同意")


def composition(F, Y, Q):
    m = F["amm_month"]
    said("2021 年 8 月，Auclert、Malmberg、Martenet 与 Rognlie 测算了老龄化的\\textbf{构成效应}（compositional effect）", m[0],
         month("amm_month", "August"))
    has("amm_comp", "compositional effect of aging", "holding the age profiles of assets and labor income")
    has("amm_date", "WORKING PAPER", "NO. 2021-98")
    assert F["amm_date"] == [2021, 98] and "Working Paper 2021-98, August 2021" in version("amm_79")
    said("他们用了 25 个国家的住户调查", F["amm_25"][0])
    has("amm_25", "household survey data")
    a = F["amm_50"]
    said("50 岁以上的人在人口里的平均比重，1950 年代以来从 15\\% 升到 25\\%", a[0], a[3], a[1], a[2])
    said("到本世纪末，这个比重预计升到 40\\%", a[4])
    has("amm_50", "by the end of the twenty-first century")
    has("amm_divided", "starkly divided"), has("amm_hyp", "dissaving of the elderly", "interest rates back up")
    t = F["amm_meltdown"]
    said("这个论点 1990 年代以资产市场崩溃假说之名流行，2020 年又以人口大逆转之名复兴，后者出自古德哈特与 Pradhan 的书", t[0], t[3])
    has("amm_meltdown", "“asset market meltdown” hypothesis", "“great demographic reversal”", "Goodhart and Pradhan 2020")
    has("amm_refute", "Our paper refutes this argument", "falling rates of return")
    has("amm_predict", "lower asset returns, and widen global imbalances")
    c = F["amm_central"]
    said("他们的中心估计是，本世纪里全球的回报率降 123 个基点", -c[0])
    said("财富与 GDP 之比升 10\\%，即 47 个百分点", c[1], c[2])
    has("amm_central", "central estimate being -123bp", "47pp in levels")
    p, r = F["amm_period"], F["amm_range"]
    said("各国的构成效应差别很大，2016—2100 年从匈牙利的 48 个百分点到印度的 327 个百分点不等", p[1], p[2], r[0], r[1])
    assert "2016-2100" in note("amm_range") and "2016-2100" in note("amm_china")
    # the paper's 48-327pp are the compositional effects of section 3.1 (age distribution alone); the 47pp is the world's
    # general-equilibrium rise: a world rise below every country's compositional effect shows they are not one quantity
    assert c[2] < r[0]
    said("构成效应只让年龄分布变化，47 个百分点则是全球一般均衡的结果（本书的解读）", c[2])
    has("amm_range", "Hungary", "India")
    ch = F["amm_china"]
    assert (ch[0], ch[2]) == (r[0], r[1])
    said("中国是 237 个百分点，美国是 147 个百分点", ch[1], ch[3])
    has("amm_china", "237pp in China", "147pp increase in the United States")
    has("amm_noreversal", "no great demographic reversal")
    has("amm_flow", "key limitation", "decline in one flow (savings)")
    has("amm_stock", "unambiguously implies a falling rate of return")
    e = example()
    said("这正是\\exref{ex:demography-lifecycle}的第一问：储蓄率降到零，财富收入比却从约 4.1 升到 5（本书的解读）", e["W2"],
         e["W0"])
    has("amm_richer", "bequests, individual savings, and the tax-and-transfer system")
    has("amm_except", "with one exception", "fall entirely either on tax increases or benefit cuts", "close quantitatively",
        "sufficient statistic methodology")
    say("数量上也与直接按构成效应算出的相近，只有财政调整全落在加税或全落在削减福利上这种极端情形是例外")
    has("amm_onesided", "uniformly smaller", "balanced entirely with")
    said("\\exref{ex:demography-lifecycle}的第三问是同一个方向：提高$\\tau$，财富收入比只升约 0.9，降低$\\theta$升约 2.3（本书的计算）",
         e["Wtau"] - e["Wp"], e["Wtheta"] - e["Wp"])
    say("预算若全靠加税来平衡，老龄化的总量效应一律变小；全靠削减福利，一律变大")
    # Summers (Chapter 70) and Mian, Straub and Sufi
    told("ch70_stagnation", "第二，人口增长放慢，自然利率随之下降")
    told("ch70_stagnation", "2014 年 2 月 24 日，萨默斯（Lawrence H. Summers，1954 年生）在全美商业经济协会的政策会议上作主题演讲")
    said("\\chref{ch:stagnation}讲过，萨默斯（Lawrence H. Summers，1954 年生）2014 年说，人口增长放慢，自然利率随之下降",
         *told("ch57_labor", "萨默斯（Lawrence H. Summers，1954 年生）"), 2014)
    s = F["mss_scf"]
    assert "Jackson Hole, 2021" in version("mss_79")
    said("2021 年，Mian、Straub 与 Sufi 用消费者财务调查（SCF+）的微观数据，比较人口结构与收入不平等对 1950—2019 年美国储蓄的作用",
         2021, s[0], s[1])
    has("mss_scf", "Survey of Consumer Finances Plus (SCF+)")
    has("mss_abs", "rising income inequality is more important than the aging of the baby boom generation")
    has("mss_smaller", "smaller", "consistent monotonic shift in income")
    has("mss_within", "within a given birth cohort relative to other households in the same birth cohort")
    say("他们发现，同一出生年代里，高收入家庭的储蓄率明显高于其他家庭", "相比之下，在职的各年龄之间，储蓄率的差别较小",
        "婴儿潮一代指二战以后生育高峰中出生的人（本书的解读）")
    has("mss_boomers", "low saving rate retirement years at the end of the sample")
    said("到样本末尾，美国私人部门的储蓄全由收入最高的 10\\% 产生", F["mss_top10"][0])
    has("mss_top10", "all of the private saving in the U.S. economy")


def japan(F, Y, Q):
    d = F["sh_day"]
    said("2012 年 5 月 30 日，日本银行总裁白川方明（Masaaki Shirakawa，生卒年未详）在该行金融研究所的会议上致开幕词", d[2],
         month("sh_day", "May"), d[1])
    has("sh_day", "Opening Remark", "Institute for Monetary and Economic Studies", "Governor of the Bank of Japan")
    has("sh_date", "Speech by Governor Shirakawa", "BOJ-IMES Conference"), has("sh_title", "Japanese Experiences")
    has("loc_shirakawa", "Shirakawa, Masaaki")
    assert not re.search(r"\d", quotes()["loc_shirakawa"])
    b = F["bj_term"]
    said("他是第 30 任总裁，任期从 2008 年 4 月到 2013 年 3 月", F["bj_30"][0], b[0], b[1], b[3], b[4])
    p = F["sh_peaks"]
    said("他说，日本的总人口与 15—64 岁的劳动年龄人口，分别在 2007 年与 1995 年见顶", p[0], p[1], p[2], p[3])
    s = F["sh_65"]
    said("65 岁以上的人的比重，从 1990 年的 12\\% 升到 2010 年的 23\\%", s[0], s[4], s[3], s[2], s[1])
    j = share65("日本")
    said("联合国的数是 12.2\\% 与 23.1\\%（本书的核对）", j[1990], j[2010])
    assert round(j[1990]) == s[3] and round(j[2010]) == s[1]
    has("sh_two", "past two decades mainly for two reasons", "former half", "latter half", "burst of the bubble")
    say("他说，过去二十年日本的增长逐渐放慢，主要有两个原因")
    has("sh_g7", "per working-age population", "was the highest", "almost the same as the average", "below average")
    h = F["sh_hi"]
    said("1955—1975 年，总人口与劳动年龄人口每年分别增长 1.3\\% 与 1.9\\%", h[0], h[1], h[2], h[3])
    t = F["sh_tfr"]
    said("他说，总和生育率 1950 年代以后大幅下降，2010 年是 1.39", t[0], t[2], t[1])
    has("sh_aberr", "one-off aberration")
    said("官方预测一直假定长期的生育率会回到 2，直到 1992 年才第一次下调到远低于 2", word("sh_proj", "two"), F["sh_proj"][0],
         word("sh_proj", "two"))
    has("sh_proj", "rise to two", "well below two for the first time")
    said("人均实际 GDP 的增长，从 1980 年代的 4\\% 左右降到如今的将近 1\\%", F["sh_percap"][0], word("sh_percap", "four"),
         word("sh_percap", "one"))
    has("sh_percap", "around four percent", "almost one percent")
    has("sh_perm", "lower permanent income", "could undermine"), has("sh_aware", "yet-to-materialize declines")
    say("增长放慢可能压低人们对潜在增长的中长期预期，家庭的永久收入随之降低")
    has("sh_supply", "stagnant supply capacity", "would offset such decline in aggregate demand", "keep the price level unchanged")
    say("他说，潜在增长下降，等于供给能力停滞；总供给相应收缩，本可以抵消总需求的下降，让物价不变")
    say("可还没有发生的增长放慢也被计入了预期，压低了眼前的总需求，这些前瞻的反应是通缩的背景")
    t_ = tex_text()
    assert t_.index("让物价不变") < t_.index("可还没有发生的增长放慢")          # the step comes before the forward-looking demand
    c = F["sh_corr"]
    said("2000 年代，24 个发达经济的人口增长率与通胀正相关，这可能部分来自经济周期造成的共同波动", c[0], c[1])
    has("sh_cycle", "co-movement caused by business cycles")
    has("sh_immig", "impertinent in some countries including Japan", "impact of immigration on the total population is extremely small")
    assert "immigration" in note("sh_immig")
    say("可周期若经由移民影响人口，在日本说不通，移民对日本总人口的影响极小")
    said("他说，单看日本，1990 年代以来通胀与人口增长的正相关越来越强", F["sh_japan"][0])
    has("sh_japan", "increasingly positive correlation between inflation and population growth")
    said("他在脚注里说，加上发展中国家的更大样本，2000 年代与更早都看不到这种正相关", F["sh_broad"][0])
    assert note("sh_broad").startswith("footnote")
    has("sh_broad", "broader sample, including developing countries", "does not detect positive correlation")
    has("sh_delay", "delayed response"), has("sh_options", "increase the labor force")
    # Shirai
    v = F["si_day"]
    said("2012 年 9 月，日本银行政策委员会委员白井早由里（Sayuri Shirai，1963 年生）在芬兰银行等处演讲", v[3],
         month("si_day", "September"), F["loc_shirai"][0])
    has("si_day", "Bank of Finland", "Member of the Policy Board"), has("si_who", "Policy Board member of the Bank of Japan")
    has("keio_boj", "Policy Board Member of the Bank of Japan"), has("loc_shirai", "白井早由里")
    has("si_div", "so-called \"population dividend,\"", "higher economic growth")
    say("她说，二战以后，日本享受过所谓\\textbf{人口红利}（population dividend），助长了较高的增长")
    has("si_def", "decreases drastically")
    r = F["si_repl"]
    said("总和生育率从 1940 年代末的 4 左右，到 1958 年降到 2 左右，仍接近更替水平", r[1], r[0], r[3], r[2])
    has("si_repl", "close to the replacement rate", "(the rate enabling natural population growth)")
    say("她在括号里说，更替水平是使人口能自然增长的生育率")
    s7 = F["si_70s"]
    said("1970 年代以后，总和生育率从 2 以上急降，2011 年是 1.39", s7[1], s7[0], s7[3], s7[2])
    has("si_70s", "from over 2 in the 1970s")
    said("约 20 年后，劳动年龄人口开始减少，1990 年代中期起明显下降", F["si_lag"][0], F["si_mid90"][0])
    has("si_mid90", "from the mid-1990s"), has("si_lag", "after the decline in the TFR")
    has("si_rstar", "decrease in the natural rate of interest"), has("si_debatable", "remains debatable")
    has("si_expect", "structural factors, including demographic changes", "more strongly"), has("si_firms", "conservatively")
    has("si_some", "Bank of Japan's monetary policy")
    say("有人认为，通胀预期的长期下降与日本银行的货币政策有关")
    told("ch67_abenomics", "政策委员会是日本银行的决策机构")
    say("\\chref{ch:abenomics}讲过，政策委员会是日本银行的决策机构。")
    say("反过来，本书把总抚养比上升的时期叫人口负债（本书的设定）。")


def compare_box(F, Y, Q):
    # the first row sets the total dependency ratio against workers to the elderly: the row is the age structure, not one measure
    say("\\cmprow{年龄结构}{孩子减少，总抚养比大幅下降\\cite{shirai2012}}{劳动者与老人之比迅速恶化\\cite{gp2017}}")
    say("\\cmprow{日本}{二战以后，助长了较高的增长\\cite{shirai2012}}{后一个十年，快速的老龄化从多个渠道拖累了经济\\cite{shirakawa2012}}")
    has("sh_two", "rapid population aging")
    said("\\cmprow{世界的劳动}{中国与东欧并入，可用劳动一次增加 120\\%\\cite{gp2017}}{能做先进生产的经济几乎同时老龄化\\cite{gp2017}}",
         F["gp_120"][0])
    has("gp_120", "added 120% to the world's labour force")
    said("\\cmprow{利率}{30 多年里全球的实际利率下降\\cite{gp2017}}{古德哈特与 Pradhan 说上升\\cite{gp2017}，Auclert 等人说继续下降"
         "\\cite{ammr2021}}", word("gp_trends", "three decades"))
    say("\\cmpsum{两者是总抚养比向两个方向的变化；人口的年龄结构不再变化时，两者都消失，式~\\eqref{eq:demography-wealth}的静止经济就是这种情形（本书的解读）。}")


def productivity(F, Y, Q):
    said("按 Fernald 的序列，美国企业部门全要素生产率的增长，1950—1973 年平均每年约 2.2\\%（本书的计算）", 1950, 1973,
         tfp_mean(1950, 1973))
    said("1974—1995 年降到约 0.5\\%，1996—2004 年回升到约 1.8\\%（本书的计算）", 1974, 1995, tfp_mean(1974, 1995), 1996, 2004,
         tfp_mean(1996, 2004))
    said("2005—2019 年又降到约 0.5\\%（本书的计算）", 2005, 2019, tfp_mean(2005, 2019))
    f = "按 Fernald 的序列，美国 2020—2025 年全要素生产率的增长平均每年 1.1\\%，仍低于 1950 年代"
    said("\\chref{ch:endogenous}讲过，" + f, *told("ch56_endogenous", f))
    assert round(tfp_mean(2020, 2025), 1) == 1.1
    told("ch56_endogenous", "g_A=g_{Y/L}=g_{C/L}=g_{K/L}=g\\equiv\\frac{\\lambda n}{1-\\phi} .\\label{eq:endogenous-jones}")
    said("\\chref{ch:endogenous}的式~\\eqref{eq:endogenous-jones}是$g=\\lambda n/(1-\\phi)$，长期增长率与人口增长率成正比", 1)
    told("ch56_endogenous", "取 $\\lambda=1$，$\\phi=0.5$，$n=1\\%$（本书的设定）")
    told("ch56_endogenous", "即每年 2\\%（本书的计算）")
    assert abs(jones(0.01) - 0.02) < 1e-12
    said("那里取$\\lambda=1$，$\\phi=0.5$，$n=1\\%$（本书的设定），得到每年 2\\%", 1, 0.5, 1, 100 * jones(0.01))
    said("人口增长率降到 0.5\\%，长期增长率就降到 1\\%（本书的计算）", 0.5, 100 * jones(0.005))
    assert jones(0.0) == 0
    say("人口不再增长，这个模型里的长期增长也停下来（本书的推导）")
    told("ch40_solow", "$n$越高，每年要给更多新来的工人配上资本，人均资本被摊得越薄，稳态的人均产出就越低。")
    say("\\chref{ch:solow}讲过，$n$越高，每年要给更多新来的工人配上资本，人均资本被摊得越薄，稳态的人均产出就越低。")
    has("gp_agnostic", "agnostic view")
    has("gp_expect", "We fully expect technology to have a significant impact", "agnostic view")
    say("古德哈特与 Pradhan 同意人口会压低潜在增长", "他们完全预期技术会显著影响生产率与实际利率，只是宁可不置可否")


def measure(F, Y, Q):
    b = F["bfr_date"]
    said("2016 年 3 月，Byrne、Fernald 与 Reinsdorf 在美联储的讨论稿里回答这个问题", b[1], month("bfr_date", "March"))
    has("bfr_feds", "2016-017")
    said("他们说，2004 年以后，测得的劳动生产率与全要素生产率的增长都放慢了", F["bfr_slow"][0])
    p = F["bfr_pace"]
    said("1995—2004 年前后的增长异常快，此后每年慢了 1 又四分之三个百分点以上", p[0], p[1], p[2])
    has("bfr_pace", "or so", "by more than 1-"), has("bfr_pace2", "3/4 percent per year")
    assert F["bfr_pace2"] == [3, 4]
    say("这里说的是劳动生产率（本书的解读）")
    q = F["bfr_pace3"]
    said("他们设想生产率照 1995—2004 年每年 3.25\\% 的速度增长下去，工时的增长不变", q[0], q[1], q[2] + q[3] / q[4])
    assert "holding hours growth unchanged" in note("bfr_hole")
    h = F["bfr_hole"]
    said("那么，企业部门的 GDP 到 2014 年要多 2.5 万亿美元，即 21\\%，按 2009 年的美元计", h[2], h[0], h[1], h[3])
    said("到 2015 年要多 3 万亿美元，即 24\\%", h[6], h[4], h[5])
    has("bfr_little", "little evidence", "IT-related goods and services")
    has("bfr_notnew", "not new"), has("bfr_past", "even larger in the past")
    has("bfr_worse", "make the slowdown in labor productivity worse")
    t = F["bfr_tfp"]
    said("他们的调整让劳动生产率的放缓更严重，1 又四分之一个百分点的全要素生产率放缓几乎不变", t[0])
    assert t[1:] == [1, 4]
    has("bfr_tfp", "1-1/4 percentage point TFP slowdown little changed")
    has("bfr_free", "Fracking and free digital services", "a few basis points")
    has("bfr_nonmarket", "smartphones, Google searches, and Facebook"), has("bfr_time", "opportunity cost of time")
    has("bfr_small", "too small to compensate"), has("bfr_welfare", "somewhat less close proxy")
    d = tfp_mean(1996, 2004) - tfp_mean(2005, 2015)
    assert abs(d - (t[0] + t[1] / t[2])) < 0.1
    said("按 Fernald 现在的序列，1996—2004 年与 2005—2015 年的平均之差约 1.3 个百分点，与他们说的 1 又四分之一相合（本书的核对）",
         1996, 2004, 2005, 2015, d, t[0])


def ai(F, Y, Q):
    g = F["ac_gs"]
    said("Acemoglu 转述，高盛 2023 年预测，10 年里全球 GDP 增加 7\\%，即 7 万亿美元", g[0], g[4], g[1], g[2])
    said("美国的生产率增长每年提高 1.5 个百分点", g[3])
    has("ac_gs", "Goldman Sachs (2023) predicts", "$7 trillion", "per annum")
    a = F["ac_date"]
    said("Acemoglu 2024 年 5 月的论文算得小得多（本书的概括）", a[1], month("ac_date", "May"))
    has("ac_hulten", "version of Hulten's theorem", "what fraction of tasks are impacted",
        "average task-level cost savings")
    say("他说，只要 AI 的作用来自任务层面的成本节省，宏观的后果就由某种形式的 Hulten 定理给出")
    say("\\Delta\\ln A\\approx x\\,z\\,\\kappa .")
    h = hulten()
    said("他把各职业按工资总额的比重加权，算出美国的劳动任务有 20\\% 暴露于 AI", 100 * h["x"])
    has("ac_20", "wage bill share in the US economy")
    said("他借用 Svanberg 等人对计算机视觉任务的估计，暴露的任务里有 23\\% 可以由 AI 划算地完成", 100 * h["z"])
    has("ac_23", "Svanberg et al.'s estimate for computer vision tasks", "profitably performed by AI")
    said("劳动成本平均节省 27\\%，用各行业的劳动份额折成总成本，平均节省 14.4\\%", F["ac_27"][0], 100 * h["kappa"])
    has("ac_144", "industry labor shares")
    said("三者相乘约是 0.66\\%（本书的核对）", 100 * h["dA"])
    e = F["ac_066"]
    assert round(100 * h["dA"], 2) == e[0]
    said("他说，10 年里全要素生产率至多提高 0.66\\%", e[1], e[0])
    has("ac_066", "no more than a 0.66% increase in total factor productivity (TFP) over 10 years", "nontrivial but modest")
    has("ac_hard", "easy-to-learn tasks", "hard-to-learn tasks")
    f = F["ac_053"]
    h9 = F["ac_hard090"]
    assert (h9[0], h9[1]) == (f[0], f[1])                          # the same 10 years and 0.53% as the abstract
    said("所以未来 10 年全要素生产率与 GDP 的增益更小，上限分别是 0.53\\% 与 0.90\\%", h9[0], h9[1], h9[2])
    has("ac_hard090", "upper bounded by 0.53% and 0.90%, respectively")
    assert h9[2] < F["ac_gdp"][0]                                  # the hard-task GDP bound lies below the 0.93-1.16%
    has("ac_053", "predicted TFP gains over the next 10 years")
    gd = F["ac_gdp"]
    said("算上投资的增加，10 年里 GDP 约增长 0.9\\% 到 1.2\\%", gd[2], gd[0], gd[1])
    # Acemoglu's 0.93-1.16% goes with the 0.66% of TFP; after the hard tasks his GDP bound is lower (0.90%)
    t_ = tex_text()
    assert t_.index("至多提高 0.66\\%") < t_.index("算上投资的增加") < t_.index("容易学的任务")
    has("ac_gdp", "investment effects incorporated"), has("ac_capital", "widen the gap between capital and labor income")
    b = F["ab_date"]
    said("2024 年 6 月，阿吉翁（Philippe Aghion，1956 年生）与 Bunel 在旧金山联储的网站上发表了一篇短文", b[0],
         month("ab_date", "June"), *told("ch56_endogenous", "阿吉翁（Philippe Aghion，1956 年生）"))
    assert "Federal Reserve Bank of San Francisco's site" in version("ab_79")
    p = F["ab_parallel"]
    said("他们拿过去的技术革命作比照，估计 AI 会让今后 10 年的总生产率每年多增长 0.8 到 1.3 个百分点", 10, p[0], p[1])
    has("ab_parallel", "over the next decade", "per year")
    el, ic = F["ab_elec"], F["ab_ict"]
    said("电力 1920 年代在欧洲的那一波对应 1.3，美国 1990 年代末到 2000 年代初的信息技术对应 0.8", el[0], el[1], ic[0], ic[1],
         ic[2])
    assert (el[1], ic[2]) == (p[1], p[0])
    has("ab_elec", "electricity wave of the 1920s in Europe"), has("ab_ict", "late 1990s and early 2000s in the United States")
    has("ab_transitory", "transitory")
    bb = F["ab_bryn"]
    say("他们在短文开头先举了一项研究")
    assert note("ab_bryn").startswith("introduction")
    said("用上 AI 助手的员工，生产率第一个月提高 14\\%，三个月后稳定在约 25\\%", bb[0], bb[1])
    t_ = tex_text()
    assert t_.index("用上 AI 助手的员工") < t_.index("他们也用 Acemoglu 的任务框架")
    has("ab_bryn", "first month of use", "after three months")
    has("ab_scope", "a particular type of job within a particular firm")
    assert note("ab_scope").startswith("footnote")
    say("他们在注里说，这个结果只适用于一家企业里的一种工作")
    has("ab_delay", "reorganization of work within firms", "additional investment")
    say("他们说，AI 的作用也会有时滞，因为企业要重组工作，还要追加投资")
    said("电力带来的生产率收益，要到发明后约 30 年才出现", word("ab_thirty", "thirty"))
    has("ab_thirty", "did not materialize until about thirty years after the invention")
    has("ab_lag30", "thirty-year lag", "likely to be felt in the next few years")
    assert word("ab_lag30", "thirty") == word("ab_thirty", "thirty")
    said("机器学习 1990 年代兴起，照电力的先例，AI 对生产率的作用很可能在今后几年显现", F["ab_ml"][0])
    has("ab_ml", "machine learning, has gained prominence since the 1990s")
    assert word("ab_bryn", "three") == 3
    r = F["ab_range"]
    said("这样得到的增长，每年多出的幅度相差很大，中位数约 0.7 个百分点", r[2])
    assert r[2] == F["ab_median"][0]
    said("按他们的转述，Acemoglu 的估计是每年 0.07 个百分点", F["ab_acem007"][1])
    assert r[0] == F["ab_acem007"][1]
    has("ab_ideas", "production of ideas")
    said("Acemoglu 不算 AI 对科学过程的改变，因为这类大进展看来不会在 10 年内发生", F["ac_science"][0])
    has("ac_science", "many current discussions focus on automation and task complementarities")
    say("眼下的讨论也多集中在 AI 替代人或辅助人完成任务上")
    say("按式~\\eqref{eq:endogenous-jones}，研究的投入增长得快，长期增长才快（本书的解读）")


def debate(F, Y, Q):
    has("gp_reverse", "savings rate will fall by more than the fall in the investment rate", "Inflation and wage")
    j = F["gp_jt"]
    said("他们转述 Juselius 与 Takats 的研究，用 22 个国家 1955—2014 年的数据", j[0], j[1], j[2])
    assert "Juselius and Takats (2016)" in note("gp_jt")
    said("按这项研究，美国 1975 年以来通胀的下降，有 6.5\\% 可以归于年龄结构", j[4], j[3])
    has("gp_jt", "disinflation in the US from 1975")
    said("Mian、Straub 与 Sufi 说，到 2019 年样本结束时，婴儿潮一代正进入退休期，中性利率却还在降", F["mss_scf"][1])
    has("mss_boomers", "is entering the low saving rate retirement years at the end of the sample", "continue to decline")
    say("他们讲的是过去几十年的下降，不是对今后的预测（本书的解读）")
    said("古德哈特与 Pradhan 已经说，日本的人口在 1970 年代初就转向了，那时全球的人口压力还很温和", F["gp_japan_turned"][0])
    has("gp_japan_turned", "early 1970s", "still benign")
    has("gp_offshore", "offshore production and keep wages from rising", "exactly what they did")
    has("gp_same_time", "almost the entire world that is capable of advanced production systems is ageing at the same time")
    has("gp_concede", "concede freely", "challenge our thesis severely", "not be easy at all to implement")
    say("他们也已经承认，养老承诺的大改动会严重挑战他们的论点，只是他们认为改起来很难")
    said("他们还列出缓和的因素：65 岁以上的人参与劳动可能比预期升得快，印度可能接替中国，机器人与技术可能使劳动变得多余",
         F["gp_mitigants"][0])
    has("gp_two", "derail our hypothesis? Two things.")
    has("gp_renege", "possible though highly unlikely", "renege on their commitments")
    has("gp_derail", "far more likely", "unprecedented increase in leverage globally")
    dl = F["gp_delever"]
    said("他们又说，实际利率的下降缓慢而无可避免地结束，会迫使今后 5—10 年去杠杆，此后人口又会主导全球经济", *dl)
    has("gp_delever", "slow but inexorable end of the decline in real interest rates", "demography will dominate")
    has("amm_debt", "mitigate or even undo"), has("amm_tfp", "difficult for us to quantify")
    has("amm_notrule", "should not be interpreted as ruling them out")
    has("mss_channels", "likely more important"), has("mss_precise", "testable implications")
    say("白川方明在脚注里也说，换用包括发展中国家的更大样本，看不到人口增长与通胀的正相关")
    # AI
    said("阿吉翁与 Bunel 按过去的技术革命估计，每年多 0.8 到 1.3 个百分点", *F["ab_parallel"])
    d = tfp_mean(1996, 2004) - tfp_mean(2005, 2019)
    said("Fernald 序列里 1996—2004 年与 2005—2019 年之差约 1.3 个百分点（本书的计算）", 1996, 2004, 2005, 2019, d)
    assert round(d, 1) == F["ab_parallel"][1]
    say("每年多 0.8 到 1.3 个百分点，他们说这种提高是暂时的")
    has("ab_parallel", "aggregate productivity growth")
    said("他们估计的上限 1.3，与那次放缓的幅度相当；不过他们说的是总生产率，与全要素生产率的口径未必相同（本书的解读）",
         F["ab_parallel"][1])
    say("Acemoglu 说，宏观效应不可忽略，但温和")
    assert years()["ac_date"] == 2024 and month("ac_date", "May") < month("ab_date", "June")     # before Aghion and Bunel
    said("Acemoglu 已经说，加上 Peng 等人更大的增益，或者 GPU 的成本进一步下降，这个数也只在 0.9\\% 左右", F["ac_09"][0])
    assert "Peng et al." in note("ac_09")
    has("ab_barriers", "lack of competition in the upstream segments")
    md, a7 = F["ab_median"][0], F["ab_acem007"][1]
    said("阿吉翁与 Bunel 用同一个任务框架换用别的参数，中位数约是每年 0.7 个百分点，是 Acemoglu 的十倍左右（本书的计算）", md)
    assert 9 < md / a7 < 11 and 9 < md / F["ac_annual"][1] < 11                  # 十倍左右 against 0.07 and 0.064
    say("他们在同一篇短文里也说，他们没有考虑增长的障碍，特别是 AI 价值链上游缺乏竞争")
    # electricity's thirty-year lag is told in the section on AI with its direction: Aghion and Bunel use it to argue that
    # AI's effect, dated from machine learning in the 1990s, is near (PDF p. 4); it is not a concession in the debate
    t_ = tex_text()
    assert t_.count("30 年才出现") == 1 and t_.index("30 年才出现") < t_.index("\\section{争论}")
    say("Byrne 等人的研究提醒，数字技术的好处有许多在 GDP 之外（本书的解读）")


def sources_box(F, Y, Q):
    said("人口的数取自联合国《世界人口展望》2024 年版的中位方案", 2024)
    said("统计局的全国人口包括 31 个省、自治区、直辖市与现役军人，不包括住在那里的港澳台居民与外籍人员", F["nbs_scope"][0])
    has("nbs_scope", "现役军人", "港澳台居民和外籍人员")
    un, nbs = col("中国", "pop")[2022], F["nbs_pop"][0]
    said("联合国 2022 年 7 月 1 日的中国人口约 14.25 亿，比统计局的年末数多约 1,343 万（本书的计算）", 2022, 7, 1, un / 1e5,
         (un - 10 * nbs) / 10)
    c = col("中国", "pop")
    assert peak("中国") == 2021 and c[2022] < c[2021]
    said("按统计局，2022 年末比上年末少了 85 万；联合国的数也是 2021 年最多（本书的核对）", 2022, F["nbs_pop"][1], 2021)
    j = col("日本", "tfr")
    said("白川方明说日本的总人口 2007 年见顶，联合国 2024 年版是 2009 年（本书的计算）", F["sh_peaks"][2], 2024, peak("日本"))
    said("他说 2010 年的总和生育率是 1.39，白井早由里说 2011 年是 1.39，联合国两年都是 1.36（本书的计算）", F["sh_tfr"][2],
         F["sh_tfr"][1], F["si_70s"][3], F["si_70s"][2], j[2010])
    assert round(j[2010], 2) == round(j[2011], 2) == 1.36
    v = F["si_day"]
    said("白井早由里的演讲在 2012 年 9 月 3—7 日，日本银行的页面署 9 月 7 日", v[3], month("si_day", "September"), v[0], v[1], 9,
         v[2])
    has("loc_shirai_keio", "Keiō Gijuku Daigaku"), has("keio_bio", "Keio University")
    say("她的生年据美国国会图书馆的规范档，档里的庆应义塾大学教授与庆应义塾大学的介绍相符")
    say("白川方明的规范档没有日期，日本银行的页面也没有写他的生年；王萍萍的生卒年，本书也没有查到。")
    has("gp_rights", "private study"), has("gp_copyright", "© 2017")
    say("它的封面只许为私人学习下载，本书只转述，不引原文")
    said("人口大逆转一名出自他们 2020 年的书，本书据 Auclert 等人的转述，没有读原书", F["amm_meltdown"][3])
    has("amm_meltdown", "Goodhart and Pradhan 2020")
    a = F["ac_annual"]
    said("Acemoglu 说，10 年至多 0.66\\%，即每年约 0.064 个百分点", F["ac_066"][1], a[0], a[1])
    has("ac_annual", "approximately a 0.064% increase in TFP growth annually")
    said("0.66 除以 10 是 0.066（本书的核对）", a[0], 10, a[0] / 10)
    say("今天还剩什么一节里库克的写法与生卒年，与\\chref{ch:fiscaldominance}的相同\\cite{loc75}")


def legacy(F, Y, Q):
    say("\\textbf{开头的问题。}" + GUIDE)
    say("储蓄的流量会降，财富的存量会升，两者指向相反的方向（本书的解读）")
    p = F["cn25_pop"]
    said("2025 年末，中国的人口是 140,489 万，比上年末又少了 339 万", Y["cn25_pop"], p[0], p[1])
    has("cn25_pop", "减少 339 万人")
    b = F["cn25_births"]
    said("全年出生 792 万人，比 2022 年少了 164 万（本书的计算）", b[0], 2022, F["nbs_births"][0] - b[0])
    c = F["cook_date"]
    said("2026 年 9 月 28 日，美联储理事库克（Lisa D. Cook，生卒年未详）在奥克兰科技周上演讲", c[1], month("cook_date", "September"),
         c[0])
    told("ch75_fiscaldominance", "库克（Lisa D. Cook，生卒年未详）")
    has("cook_where", "Oakland Tech Week")
    said("她说，过去五年，许多因素让通胀一直高于美联储 2\\% 的目标，过去一年里 AI 带动的投资是其中之一", F["cook_above"][0])
    assert word("cook_above", "five") == 5
    has("cook_above", "AI-driven investment")
    has("cook_inputs", "construction labor and energy", "broadly used in many sectors")
    has("cook_spread", "could introduce price pressure to those other sectors"), say("压力可能因此扩散")
    has("cook_horizons", "In the short term", "postponing inflation's return")
    has("cook_modest", "modest disinflation within the next few years")
    has("cook_uncertain", "very uncertain as to the breadth and timing")
    said("她说，9 月她与美联储制定货币政策的联邦公开市场委员会一起投票，加息 25 个基点", month("cook_raise", "September"),
         F["cook_raise"][0])
    i = F["cook_infl"]
    said("截至 8 月的 12 个月，总通胀估计是 3.8\\%，几乎是目标的两倍，核心通胀是 3.4\\%", month("cook_infl", "August"), i[1],
         i[0], i[2])
    has("cook_infl", "almost double our target")
    has("cook_long", "AI-fueled productivity growth can raise living standards for all Americans")


def takeaways(F, Y, Q):
    said("\\item 按联合国 2024 年版，日本的人口 2009 年最多，韩国 2020 年，中国 2021 年；2023 年韩国的总和生育率是 0.72（本书的计算）",
         2024, peak("日本"), peak("韩国"), peak("中国"), 2023, col("韩国", "tfr")[2023])
    say("养老金靠加税平衡时，财富收入比升得少，靠削减养老金时升得多（本书的计算）")
    say("他们承认养老承诺的大改动会严重挑战这个论点")
    said("Auclert 等人说，构成效应使财富与 GDP 之比上升，回报率下降，中心估计是本世纪降 123 个基点；他们说政府债务上升可以减轻甚至抵消人口对利率的作用",
         -F["amm_central"][0])
    said("\\item Byrne、Fernald 与 Reinsdorf 没有找到多少证据，说明 2004 年以后的放缓出自量不准；智能手机、谷歌搜索与脸书的好处许多属于非市场生产，"
         "在 GDP 之外。", F["bfr_slow"][0])
    said("\\item Acemoglu 估计 10 年里全要素生产率至多提高 0.66\\%；阿吉翁与 Bunel 估计每年多 0.8 到 1.3 个百分点，他们说这种提高是暂时的",
         F["ac_066"][1], F["ac_066"][0], *F["ab_parallel"])


def selfcheck(F, Y, Q):
    said("\\item 按\\exref{ex:demography-lifecycle}，人口增长率从 2\\% 降到零，储蓄率与财富收入比各怎样变？", 2)
    said("\\item 按\\exref{ex:demography-lifecycle}，一生延长到 55 年，为什么削减养老金比提高缴费让财富收入比升得多？", 55)
    said("取$\\lambda=1$，$\\phi=0.5$，人口增长率 0.5\\% 时长期增长率是多少？", 1, 0.5, 0.5)


def answers(F, Y, Q):
    e = example()
    said("\\item 退休年数的一半，即$(L-N)/2$（本书的推导）", 2)
    said("\\item 储蓄率从约 8.2\\% 降到零，财富收入比从约 4.08 升到 5（本书的计算）", 100 * e["s2"], e["W2"], e["W0"])
    h = hulten()
    said("\\item $0.20\\times0.23\\times0.144\\approx0.0066$，即 0.66\\%（本书的计算）", h["x"], h["z"], h["kappa"], h["dA"],
         100 * h["dA"])
    said("\\item 每年 1\\%（本书的计算）", 100 * jones(0.005))


def ending(F, Y, Q):
    say("日本先老了，通缩也来了，那时世界的劳动却还很充裕（本书的解读）。古德哈特与 Pradhan 正是这样解释日本的例外\\cite{gp2017}。")
    has("gp_japan_turned", "global demographic pressures were still benign")


# clauses the text keeps from its sources, with the rows that quote them (row, words)
CLAUSES = (("si_rstar", "it is possible"), ("si_debatable", "remains debatable"), ("sh_cycle", "To some extent"),
           ("sh_cycle", "could in part"), ("gp_renege", "possible though highly unlikely"),
           ("gp_derail", "far more likely"), ("gp_concede", "we are comfortable"), ("gp_mitigants", "could rise"),
           ("amm_except", "with one exception"), ("mss_channels", "are likely more important"),
           ("bfr_welfare", "may have become"), ("bfr_small", "appear too small"), ("bfr_little", "little evidence"),
           ("ac_066", "nontrivial but modest"), ("ac_053", "even more modest"), ("ab_transitory", "would be transitory"),
           ("ab_barriers", "does not take into account"), ("cook_uncertain", "very uncertain"),
           ("cook_horizons", "appears to be"), ("cook_infl", "an estimated"), ("ac_science", "do not seem likely"),
           ("amm_50", "expected to rise"), ("ac_chatgpt", "an estimated"), ("bfr_pace", "or so"),
           ("gp_kl", "is likely to"), ("sh_perm", "could undermine"), ("ab_transitory", "would be transitory"),
           ("ab_lag30", "is likely to be felt"), ("sh_supply", "would offset"), ("gp_delever", "we argue"),
           ("cook_spread", "could introduce"))


def clauses(F, Y, Q):
    for rid, words in CLAUSES:
        has(rid, words)
    say("可她也说，这能不能解释长期的产出缺口，仍有争议", "这可能部分来自经济周期造成的共同波动", "他们认为这虽有可能却极不可能",
        "他们认为这要可能得多", "人口影响中性利率的别的渠道，比如老龄化直接影响增长与投资，很可能更重要",
        "市场生产率即使量得准，作为整体福利的代理也可能变得不那么贴切了", "非市场生产的收益看来太小",
        "她也说，对这些渠道的广度与时间，她很不确定", "她说，短期里 AI 看来在给经济添通胀的压力")


def headings(F, Y, Q):
    for s in ("当时的世界", "生命周期里的老龄化", "人口的逆转", "存量与流量", "日本先走一步", "生产率的放缓", "GDP 量得准吗", "人工智能",
              "争论", "今天还剩什么"):
        say(f"\\section{{{s}}}")
    say("\\subsubsection{老龄化会推高还是压低利率与通胀}", "\\subsubsection{AI 能不能扭转生产率的放缓}")
    said("\\begin{case}{日本 · 1990—2012 · 人口先走一步}", 1990, 2012)


# ---------------------------------------------------------------------------------------------------
# 5. The figures (figsrc/fig_ch79.py imports these)
def pop_panel() -> dict:
    """fig:dg_pop: (a) the share (%) aged 65 and over, (b) the total dependency ratio (per hundred aged 15-64), Japan,
    China, Korea and the World, 1950-2100; the projections start in 2024."""
    yrs = np.arange(1950, 2101)
    out = {"years": yrs, "split": 2024}
    for k in ("日本", "中国", "韩国", "世界"):
        out[k] = {"share": share65(k).loc[yrs].to_numpy(), "dep": dependency(k).loc[yrs].to_numpy()}
    return out


def life_panel() -> dict:
    """fig:dg_life: the saving rate (%) and the wealth-labour income ratio against population growth 0 to 4%, for a life
    of 50 and 55 years (work 40 years, no pension)."""
    ns = np.linspace(0.0, 0.04, 41)
    out = {"n": 100 * ns}
    for L in (50, 55):
        xs = [lifecycle(float(n), L=L) for n in ns]
        out[L] = {"s": np.array([100 * x["s"] for x in xs]), "W": np.array([x["W"] for x in xs])}
    return out


def figures_data() -> None:
    a = pop_panel()
    assert len(a["years"]) == 151 and a["split"] == 2024
    assert round(a["日本"]["share"][2050 - 1950], 1) == 37.5 and round(a["韩国"]["share"][-1], 1) > 40
    assert a["韩国"]["share"][2050 - 1950] > a["日本"]["share"][2050 - 1950]          # Korea passes Japan by 2050
    assert all(a[k]["share"].max() < 50 for k in ("日本", "中国", "世界"))
    assert max(a[k]["dep"].max() for k in a if k in LOCS) < 140
    b = life_panel()
    assert b[50]["s"][0] == 0 == b[55]["s"][0] and abs(b[50]["W"][0] - 5) < 1e-9 and abs(b[55]["W"][0] - 7.5) < 1e-9
    assert all(np.diff(b[50]["W"]) < 0) and all(np.diff(b[55]["s"]) > 0)
    assert (b[55]["s"] >= b[50]["s"]).all() and (b[55]["W"] > b[50]["W"]).all()
    assert abs(b[50]["s"][20] - 100 * example()["s2"]) < 1e-9 and abs(b[55]["s"][20] - 100 * example()["s55"]) < 1e-9
    assert abs(b[50]["s"][40] - 100 * example()["s4"]) < 1e-9
    print(f"ok the data of the figures: {len(a['years'])} years of four populations; the model at {len(b['n'])} growth "
          f"rates (s at 4%: {b[50]['s'][-1]:.1f}% and {b[55]['s'][-1]:.1f}%)")


# ---------------------------------------------------------------------------------------------------
# 6. The book
# what other chapters tell: (words of this chapter, chapter where it is told, words there)
EVENTS = [(GUIDE, "ch78_fragmentation", GUIDE),
          ("如今许多国家的生育率已经低于更替水平，人口减少，劳动变得稀缺", "ch21_divergence", "如今许多国家的生育率已经低于更替水平，人口减少，劳动变得稀缺"),
          ("刘易斯（W. Arthur Lewis，1915—1991）", "ch41_development", "刘易斯（W. Arthur Lewis，1915—1991）"),
          ("刘易斯（W. Arthur Lewis，1915—1991）说，无限的劳动供给最终来自人口压力，是人口周期的一个阶段", "ch41_development",
           "刘易斯说，无限的劳动供给最终来自人口压力，是人口周期的一个阶段"),
          ("莫迪利亚尼（Franco Modigliani，1918—2003）", "ch39_consumption", "莫迪利亚尼（Franco Modigliani，1918—2003）"),
          ("收入在退休以前不变，退休以后为零，利率为零，一生的消费保持不变，不留遗产", "ch39_consumption",
           "收入在退休以前不变，退休以后为零，利率为零，一生的消费保持不变，不留遗产"),
          ("财富收入比却随增长率提高而下降，零增长时最大", "ch39_consumption", "财富收入比却随增长率提高而下降，零增长时最大"),
          ("财富收入比约 4.08，储蓄率约$0.02\\times4.08\\approx8.2\\%$", "ch39_consumption",
           "财富收入比约 4.08，储蓄率约$0.02\\times4.08\\approx8.2\\%$"),
          ("近年的下降则更多来自退休老人储蓄率的下降", "ch39_consumption", "近年的下降则更多来自退休老人储蓄率的下降"),
          ("Krugman 说，新加坡的就业比例差不多翻了一番，不可能再翻一番", "ch42_eastasia", "Krugman 说，新加坡的就业比例差不多翻了一番，不可能再翻一番"),
          ("土地没有减少，劳动变得稀缺", "ch11_medieval", "土地没有减少，劳动变得稀缺"),
          ("古德哈特（Charles Goodhart，1936 年生）", "ch45_monetarism", "古德哈特（Charles Goodhart，1936 年生）"),
          ("萨默斯（Lawrence H. Summers，1954 年生）", "ch57_labor", "萨默斯（Lawrence H. Summers，1954 年生）"),
          ("人口增长放慢，自然利率随之下降", "ch70_stagnation", "人口增长放慢，自然利率随之下降"),
          ("按 Fernald 的序列，美国 2020—2025 年全要素生产率的增长平均每年 1.1\\%，仍低于 1950 年代", "ch56_endogenous",
           "按 Fernald 的序列，美国 2020—2025 年全要素生产率的增长平均每年 1.1\\%，仍低于 1950 年代"),
          ("$n$越高，每年要给更多新来的工人配上资本，人均资本被摊得越薄，稳态的人均产出就越低。", "ch40_solow",
           "$n$越高，每年要给更多新来的工人配上资本，人均资本被摊得越薄，稳态的人均产出就越低。"),
          ("阿吉翁（Philippe Aghion，1956 年生）", "ch56_endogenous", "阿吉翁（Philippe Aghion，1956 年生）"),
          ("库克（Lisa D. Cook，生卒年未详）", "ch75_fiscaldominance", "库克（Lisa D. Cook，生卒年未详）"),
          (NEXT, "ch80_evidence", NEXT)]
# the chapters this chapter names, with their files
LATER = {"ch:endogenous": "ch56_endogenous", "ch:stagnation": "ch70_stagnation", "ch:divergence": "ch21_divergence",
         "ch:development": "ch41_development", "ch:consumption": "ch39_consumption", "ch:eastasia": "ch42_eastasia",
         "ch:medieval": "ch11_medieval", "ch:solow": "ch40_solow", "ch:fiscaldominance": "ch75_fiscaldominance",
         "ch:abenomics": "ch67_abenomics"}
# the chapters that point here
POINTERS = ("ch11_medieval", "ch21_divergence", "ch39_consumption", "ch40_solow", "ch41_development", "ch42_eastasia",
            "ch56_endogenous", "ch70_stagnation", "ch78_fragmentation", "ch84_outlook", "parts")
# the persons of this chapter with their dates: their first mention (as a person) gives them
PERSONS = (("王萍萍", "王萍萍（生卒年未详）"), ("刘易斯", "刘易斯（W. Arthur Lewis，1915—1991）"),
           ("莫迪利亚尼", "莫迪利亚尼（Franco Modigliani，1918—2003）"), ("古德哈特", "古德哈特（Charles Goodhart，1936 年生）"),
           ("萨默斯", "萨默斯（Lawrence H. Summers，1954 年生）"), ("白川方明", "白川方明（Masaaki Shirakawa，生卒年未详）"),
           ("白井早由里", "白井早由里（Sayuri Shirai，1963 年生）"), ("阿吉翁", "阿吉翁（Philippe Aghion，1956 年生）"),
           ("库克", "库克（Lisa D. Cook，生卒年未详）"))


def book(F, Q):
    """Life dates and what other chapters tell."""
    t = tex_text()
    for here, ch, there_ in EVENTS:
        assert here in t, here
        assert there_ in chapter(ch), (ch, there_)
    assert chapter("ch78_fragmentation").rstrip().endswith(GUIDE)
    assert "\\guidequestion{" + NEXT + "}" in chapter("ch80_evidence")
    named = set(re.findall(r"\\chref\{(ch:[^}]+)\}", t)) | set(re.findall(r"\\nameref\{(ch:[^}]+)\}", t))
    assert named == set(LATER), sorted(named ^ set(LATER))
    for label, ch in LATER.items():
        assert f"\\label{{{label}}}" in (ROOT / "zh" / f"{ch}.tex").read_text(encoding="utf-8"), (label, ch)
    for ch in POINTERS:
        assert re.search(r"\\(?:chref|ref|nameref)\{ch:demography\}", chapter(ch)), ch
    # the persons are first named in the narrative: the 史料说明 (a note on the sources) is left out
    body = t[t.index("\\end{chapterguide}"):]
    body = re.sub(r"\\begin\{deeper\}\[史料说明\].*?\\end\{deeper\}", "", body, flags=re.DOTALL)
    for name, words in PERSONS:
        assert body.count(words) == 1, name
        assert body.index(name) == body.index(words), name             # the first mention gives the dates
    assert F["loc_shirai"][0] == 1963 and "loc_shirakawa" not in F
    # the Latin-script authors carry no dates
    for name in ("Pradhan", "Auclert", "Malmberg", "Martenet", "Rognlie", "Mian", "Straub", "Sufi", "Byrne", "Fernald",
                 "Reinsdorf", "Acemoglu", "Bunel", "Krugman", "Horioka", "Jones", "Svanberg", "Juselius", "Takats", "Peng"):
        assert name in t, name
        assert not re.search(name + r"（[^）]*(?:年生|\d{4}—\d{4}|生卒年)", t), name
    print(f"ok {len(EVENTS)} statements of other chapters, {len(LATER)} other chapters named, {len(POINTERS)} chapters "
          f"point here, {len(PERSONS)} persons first named with their dates")


# the bibliography item of each document of the snapshot
ITEM_OF = {"nbs22_79": "nbs2023", "cnstat_79": "nbs2026", "nbswpp_79": "wang2023", "gp_79": "gp2017", "amm_79": "ammr2021",
           "mss_79": "mss2021", "shir_79": "shirakawa2012", "shirai_79": "shirai2012", "bojgov_79": "bojgov79",
           "keio_79": "keio79", "acem_79": "acemoglu2024", "ab_79": "ab2024", "bfr_79": "bfr2016", "cook26_79": "cook2026",
           "loc_shirai79": "loc79", "loc_shirakawa79": "loc79"}
# the data snapshot, its documents and its item
DATA = (("demography79_wpp", ("wppdi79", "wppage79"), "unwpp2024"),)
# the works of other chapters' blocks this chapter cites, with what this chapter uses of them
OTHERS = {"nbs2026": "第 79 章另用", "fernald2014": "第 79 章另用", "scipy": "第 79 章另用", "loc39": "第 79 章另用莫迪利亚尼的记录",
          "loc40": "第 79 章另用刘易斯的记录", "loc45": "第 79 章另用古德哈特的记录", "loc57": "第 79 章另用萨默斯的记录",
          "loc56": "第 79 章另用阿吉翁的记录", "loc75": "第 79 章另用库克的记录", "lewisbio1979": "第 79 章另用",
          "krugman1994": "第 79 章另用", "horioka2024": "第 79 章另用", "summers2014": "第 79 章另用", "jones1995": "第 79 章另用"}
OWN = (set(ITEM_OF.values()) - {"nbs2026"}) | {item for _, _, item in DATA}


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


def pages(src: str, which: int) -> list[int]:
    """The printed (which=1) or PDF (which=2) pages of the rows of a PDF."""
    ps = []
    for r in _own().itertuples():
        if r.file != src:
            continue
        m_ = re.fullmatch(r"p\. (-?\d+) \(PDF p\. (\d+)\)", r.juan)
        if m_:
            ps.append(int(m_.group(which)))
    return ps


def unnumbered(src: str) -> list[int]:
    return [int(m_.group(1)) for r in _own().itertuples() if r.file == src
            for m_ in [re.fullmatch(r"unnumbered \(PDF p\. (\d+)\)", r.juan)] if m_]


def page_list(src: str) -> str:
    """What the bibliography says of the pages of a document."""
    front = unnumbered(src)
    if src == "gp_79":
        return f"不编页码的 PDF 第 {runs(front)} 页"
    head = f"不编页码的 PDF 第 {runs(front)} 页与" if front else ""
    printed, pdf = pages(src, 1), pages(src, 2)
    off = OFFSETS[src]
    if off == 0:
        return f"{head}第 {runs(printed)} 页（印刷页码与 PDF 页码相同）"
    return f"{head}第 {runs(printed)} 页（PDF 第 {runs(pdf)} 页；印刷页码 = PDF 页码 {'+' if off >= 0 else '−'} {abs(off)}）"


@lru_cache(maxsize=None)
def block() -> tuple[str, dict[str, str], dict[str, str]]:
    """The bibliography block of Chapter 79, its items and all items of the bibliography."""
    bib = (ROOT / "references_zh.tex").read_text(encoding="utf-8")
    start = bib.index("% ---- 第 79 章")
    following = re.search(r"^% ---- 第 \d+ 章", bib[start + 1:], re.MULTILINE)
    end = start + 1 + following.start() if following else bib.index("\\end{thebibliography}")
    text = bib[start:end]
    assert bib.index("% ---- 第 78 章") < start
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
    for words in ("in the public domain", "the Bank of Japan's speeches and page", "at most a few words quoted",
                  "paraphrased only, never quoted in the book", "short phrases in Chinese translation only, otherwise paraphrased",
                  "The copies read are not committed", "No figure, chart or table of any source is reproduced",
                  "the corresponding author's e-mail address in Goodhart and Pradhan's paper",
                  "the Bank of Japan's address and telephone", "the personal pages and directorships on Keio University's page"):
        assert words in lic, words
    assert "@" not in str(m) and "birthplace" not in str(m)
    for words in ("each PDF quotation was found on the one PDF page its juan column gives",
                  "the Bank of Japan's page gives his term but no date of birth: the book writes 生卒年未详",
                  "the book writes 白井早由里（Sayuri Shirai，1963 年生）", "bfr_pace and bfr_pace2"):
        assert words in m["notes"], words
    assert "nbs2026" in m["citation"]
    text, items, allitems = block()
    assert FETCH in unescape(text)
    assert "demography79\\_facts" in text and "demography79\\_wpp" in text
    assert f"共 {len(items)} 条" in text
    assert set(items) == OWN, sorted(set(items) ^ OWN)
    for key in OWN - {"loc79", "nbs2023", "wang2023", "gp2017", "unwpp2024"}:
        assert "正文里的中文是本书的翻译" in items[key], key
    for key in ("nbs2023", "wang2023"):
        assert "中文原文：正文只用数字与几个字，不引原文" in items[key], key
    assert "只转述，不引原文" in items["gp2017"] and "私人学习" in items["gp2017"]
    for key in ("bfr2016", "cook2026"):
        assert "公有领域" in items[key], key
    assert "CC BY 3.0 IGO" in items["unwpp2024"] and "本书没有读到" in items["unwpp2024"]
    # every document is named by its URL and SHA-256
    for key, s in m["sources"].items():
        body = allitems[ITEM_OF[key]]
        assert unescape(s["url"]) in unescape(body), key
        assert s["sha256"] in body, key
    for snap, keys, item in DATA:
        docs = load_snapshot(snap)[1]["documents"]
        assert set(docs) == set(keys), snap
        for key in keys:
            assert docs[key]["sha256"] in items[item] and unescape(docs[key]["url"]) in unescape(items[item]), key
        assert f"{snap.replace('_', chr(92) + '_')}.csv" in items[item] and "2026 年 12 月 17 日下载" in items[item], item
    # the pages of each PDF, as the snapshot's rows have them
    for src in list(OFFSETS) + ["gp_79"]:
        want = page_list(src)
        assert want in allitems[ITEM_OF[src]], (src, want)
    # the other chapters' items say what this chapter uses
    for item, words in OTHERS.items():
        assert words in allitems[item], item
    assert "第 79 章另用" in allitems["fernald2014"] and "integrate.quad" in allitems["scipy"]
    assert dist_version("scipy") == "1.18.1" and "SciPy 1.18.1" in allitems["scipy"]
    cited = {k.strip() for c in re.findall(r"\\cite\{([^}]+)\}", tex_text()) for k in c.split(",")}
    assert cited <= set(allitems), sorted(cited - set(allitems))
    own = set(items)
    others = cited - own
    assert others == set(OTHERS), sorted(others ^ set(OTHERS))
    assert own <= cited, sorted(own - cited)
    print(f"ok {len(cited)} works cited, {len(items)} in the bibliography block of Chapter 79")


MARKERS = {"本书的解读": 39, "本书的计算": 40, "本书的概括": 15, "本书的设定": 7, "本书的核对": 7, "本书的推导": 9}
KEY_TERMS = (("总和生育率", "total fertility rate"), ("总抚养比", "total dependency ratio"), ("现收现付", "pay-as-you-go"),
             ("构成效应", "compositional effect"), ("人口红利", "population dividend"))


def counts() -> None:
    """The editor's limits: “不能” at most about ten; the forbidden words; the two debates left open; the boxes."""
    t = tex_text()
    main_ = re.sub(r"\\begin\{deeper\}\[史料说明\].*?\\end\{deeper\}", "", t, flags=re.DOTALL)
    n = t.count("不能")
    print(f"ok “不能” {n} times")
    assert n <= 10, n
    for words in ("没能取得", "没有取得", "没有读到", "没有读", "无法访问", "只读到", "查不到", "没有查到"):
        assert words not in main_, words                                      # only in the 史料说明
    for bad in ("这一节回答", "不是因为", "详见", "\\textsc", "\\underline", "\\clearpage", "值得注意", "如前所述"):
        assert bad not in t, bad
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
                "前言说", "短文说", "开幕词说", "讨论稿说", "序列显示", "预测显示", "研究显示", "研究表明", "模型表明"):
        assert bad not in t, bad
    for bad in ("的一方可以说", "一方可以回应", "可以这样回应"):
        assert bad not in t, bad
    frame = re.compile(r"按[^，。；“”]{0,40}?的(?:说法|转述|解释|估计|叙述|描述|判断|概括|统计|数|记录|计算|整理|表|指数|数据库|定义|分类|综述|数据|区分|说明|模型|汇率|大事记|写法|日平均|月平均|口径|资产负债表|年表|模拟|设定|参数|预计|月度数据|整数|序列|工作簿|名义 GDP|日数据|审计|月度指数|数字|CPI 指数|乘数|奥肯定律|规定|实际价格|费雪关系|方程|名单|分法|框架|回顾|年报|周数据|解读|汇总|估算|问答|进展报告|白皮书|看法)")
    for s in re.split(r"(?<=[。？！])|\n", main_):
        assert len(frame.findall(s)) <= 1, s
    # the two debates are left open, each side with its own reply
    part = main_[main_.index("\\section{争论}"):main_.index("\\section{今天还剩什么}")]
    debates = re.split(r"\\subsubsection\{[^}]*\}", part)[1:]
    assert len(debates) == 2
    for d in debates:
        assert re.search(r"至今没有定论。\s*$", d.rstrip()), d[-120:]
        assert "两方各有回应" in d
        assert "已经说" in d                     # a reply made before the other side's claim
    for words, k in MARKERS.items():
        assert t.count(words) == k, (words, t.count(words))
    for s in re.split(r"(?<=[。？！])|\n", main_):
        if s.startswith("\\guideprereq{"):
            continue
        if s.startswith("\\cmprow{"):
            assert all(cell.count("；") <= 1 for cell in s.split("}{")), s
            continue
        assert s.count("；") <= 1, s
    assert t.count("\\begin{compare}") == 1 and t.count("\\begin{case}") == 1 and t.count("\\begin{pitfall}") == 0
    assert t.count("\\cmpsum{") == 1
    raw = TEX.read_text(encoding="utf-8")
    assert len(re.findall(r"\\end\{compare\}\n% 据: ", raw)) == 1 and len(re.findall(r"\\end\{case\}\n", raw)) == 1
    # the compare box comes after the terms it uses
    for term in ("\\textbf{总抚养比}", "\\textbf{人口红利}"):
        assert t.index(term) < t.index("\\begin{compare}"), term
    assert t.count("\\begin{deeper}[史料说明]") == 1 and t.count("\\begin{deeper}") == 1
    assert t.count("\\begin{keyeq}") == 2 and t.count("\\begin{equation}") == 0 and t.count("\\begin{align}") == 0
    assert t.count("\\begin{example}") == 1 and t.count("\\fig{") == 2 and t.count("\\begin{table}") == 0
    for f in ("dg_pop", "dg_life"):
        assert "{fig:" + f + "}" in t and "\\figref{fig:" + f + "}" in t, f
    assert "\\label{ex:demography-lifecycle}" in t and t.count("\\exref{ex:demography-lifecycle}") >= 2
    for label in ("eq:demography-wealth", "eq:demography-hulten"):
        assert f"\\label{{{label}}}" in t and f"\\eqref{{{label}}}" in t, label
    case = t[t.index("\\begin{case}"):t.index("\\end{case}")]
    assert "日本" in case[:20]                                      # the case box is outside the US and Europe
    body = t[t.index("\\end{chapterguide}"):]
    body = re.sub(r"\\(?:sub)*section\{[^}]*\}", lambda m_: " " * len(m_.group(0)), body)
    for term, en in KEY_TERMS:
        bold = f"\\textbf{{{term}}}（{en}）"
        assert t.count(bold) == 1, bold
        assert body.index(term) == body.index(bold) + len("\\textbf{"), term
    # the colours of the captions (STYLE §7): OUTPUT green, AMBER second, a tint of OUTPUT third, MUTED for the World
    for words in ("日本（绿色实线）、中国（琥珀色虚线与方块）、韩国（浅绿色点划线）、世界（灰色点线）", "灰色竖线",
                  "一生 50 年（绿色实线），一生 55 年（琥珀色虚线与方块）"):
        assert words in t, words
    for bad in ("蓝色", "朱红色", "紫色", "橙色"):
        assert bad not in t, bad
    print("ok " + "，".join(f"{w_} {t.count(w_)}" for w_ in MARKERS))


def main() -> None:
    df = _rows()
    F, Y, Q = facts(), years(), quotes()
    check_readings(df)
    check_text()
    for part in (guide, opening, world, lifecycle_section, example_lifecycle, reversal, composition, japan, compare_box,
                 productivity, measure, ai, debate, sources_box, legacy, takeaways, selfcheck, answers, ending, headings,
                 clauses):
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
