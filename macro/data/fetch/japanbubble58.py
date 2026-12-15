"""The sources of Chapter 58: download them into the web cache, compare their hashes, rebuild the data snapshots, check.

    python3 data/fetch/japanbubble58.py              # download what is missing from WEB_CACHE, compare, then check
    python3 data/fetch/japanbubble58.py --offline    # use the cache only
    python3 data/fetch/japanbubble58.py --write      # also rewrite the five data snapshots from the documents

Six snapshots:
  japanbubble_facts  the quotations of the chapter's sources with their page: the Plaza and Louvre statements (the G8
                     Information Centre of the University of Toronto); Okina, Shirakawa and Shiratsuka (2001, IMES);
                     Nakaso (2001, BIS Papers No 6); Caballero, Hoshi and Kashyap (2008, the copy on MIT's economics
                     site); Koo (2011, real-world economics review); Krugman (1998, BPEA, Brookings's copy); Bernanke
                     (2003, federalreserve.gov); Baeckstroem (1997, the Riksbank's web archive); the FSA's programme of
                     2002 and its terms; the Bank of Japan's terms and its API notice; Nomura's biography of Koo;
                     Library of Congress name authority records
  japanbubble_boj    the Bank of Japan's basic discount rate (MADR1M, end of month) and the yen-dollar rate (FXERM07,
                     the monthly average of the 17:00 rate in Tokyo), every month 1980-01 to 2012-12, from the API of
                     the Time-Series Data Search
  japanbubble_fof    the financial surplus or deficit of private nonfinancial corporations, general government,
                     households and the overseas sector, fiscal years 1981-2025 (the Bank of Japan's flow of funds,
                     annual, fiscal year from April; 1993 SNA to fiscal 2004, 2008 SNA from fiscal 2005)
  japanbubble_land   the Japan Real Estate Institute's commercial land price index of the six large city areas and of
                     all urban areas, end of March and September, 1980 to 2025, from the BIS's commercial property
                     price data (WS_CPP)
  japanbubble_fsa    the FSA's table 5 (losses on the disposal of non-performing loans of all banks, their sum since
                     fiscal 1992, risk management loans) and the major banks' NPL ratio under the Financial
                     Reconstruction Law (table 1), the release of 8 August 2006
  japanbubble_ameco  AMECO's real GDP of Japan and Sweden (OVGD) and Japan's GDP deflator (PVGD), 1980-2025

The .json of japanbubble_facts lists every document with a URL and the SHA-256 of the copy read; the data snapshots
list theirs under "documents". This script fetches each into the cache with verify_web_quotes.fetch (documents only; no
program that comes with a download is run). A PDF whose hash differs stops the run. A web page, an API record, an
authority record, a CSV answer of an API or the AMECO archive (DATED) is reported and the run goes on: the quotations
are checked by data/fetch/verify_web_quotes.py, and the data snapshots are rebuilt from the documents and compared
(the Bank of Japan's answers carry the time of the request, so their hash changes with every download). Without
--write a difference stops the run. Then each quotation of a PDF is found on the one PDF page its juan column gives
(pdftotext with and without -layout, normalized as verify_web_quotes does; for Krugman's paper, whose text layer drops
some spaces, once spaces and hyphens are removed from both), no quotation or note holds an e-mail address,
data/fetch/verify_web_quotes.py checks every quotation against the whole document, and checks/check_ch58.py runs last.
"""
from __future__ import annotations

import csv
import io
import json
import re
import subprocess
import sys
import unicodedata
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from verify_web_quotes import fetch, normalize  # noqa: E402

ROOT = HERE.parents[1]
SNAP = ROOT / "data" / "snapshots"
FETCH = "data/fetch/japanbubble58.py"
DATED = ("html", "json", "txt", "zip")
FACTS, BOJ, FOF, LAND, FSA, AMECO = ("japanbubble_facts", "japanbubble_boj", "japanbubble_fof", "japanbubble_land",
                                     "japanbubble_fsa", "japanbubble_ameco")
SQUASHED = ("krug_58",)                            # a text layer that drops some spaces between words
# the Bank of Japan's answers: key -> (series code, its name, its unit)
BOJ_SERIES = {"bojodr_58": ("MADR1M", "The Basic Discount Rate and Basic Loan Rate", "Percent per annum"),
              "bojfx_58": ("FXERM07", "US.Dollar/Yen Spot Rate at 17:00 in JST, Average in the Month, Tokyo Market",
                           "Yen per U.S. Dollar")}
M0, M1 = (1980, 1), (2012, 12)
FOF_KEY = "bojff_58"
FOF_SERIES = {"corporations": ("FOF_FFYF411L700", "Private nonfinancial corporations"),
              "government": ("FOF_FFYF420L700", "General government"),
              "households": ("FOF_FFYF430L700", "Households"),
              "overseas": ("FOF_FFYF500L700", "Overseas")}
FY0, FY1, SNA08 = 1981, 2025, 2005                 # fiscal years kept; the first on the 2008 SNA
LAND_KEY = "biscpp_58"
LAND_AREAS = {"six_cities": ("4", "Japan - Commercial land price index, 6 large city areas, per square meter"),
              "all_urban": ("9", "Japan - Commercial land price index, all urban areas, per square meter")}
Y0_LAND, Y1_LAND = 1980, 2025
FSA_T5, FSA_T1 = "fsa06t5_58", "fsa06t1_58"
AMECO_KEY = "ameco_50"
AMECO_ROWS = {"jpn_gdp": ("AMECO6.TXT", "JPN.1.1.0.0.OVGD", "Gross domestic product at 2020 reference levels",
                          "Mrd JPY"),
              "swe_gdp": ("AMECO6.TXT", "SWE.1.1.0.0.OVGD", "Gross domestic product at 2020 reference levels",
                          "Mrd SEK"),
              "jpn_deflator": ("AMECO6.TXT", "JPN.3.1.0.0.PVGD", "Price deflator gross domestic product",
                               "(National currency: 2020 = 100)")}
Y0_AM, Y1_AM = 1980, 2025


def meta(name: str) -> dict:
    return json.loads((SNAP / f"{name}.json").read_text(encoding="utf-8"))


def documents() -> dict[str, dict]:
    """Every document of the six snapshots: key -> url, format, sha256."""
    out: dict[str, dict] = {}
    for name, field in ((FACTS, "sources"), (BOJ, "documents"), (FOF, "documents"), (LAND, "documents"),
                        (FSA, "documents"), (AMECO, "documents")):
        m = meta(name)
        assert m["fetch"] == FETCH, name
        for key, src in m[field].items():
            if key in out:
                assert (out[key]["url"], out[key]["sha256"]) == (src["url"], src["sha256"]), key
            out[key] = src
    return out


def table(header: list[str], rows: list[tuple]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(header)
    w.writerows(rows)
    return buf.getvalue()


def boj_rows(path: Path, code: str, name: str, unit: str) -> dict[str, str]:
    """period -> value of one series in an answer of the Bank of Japan's API (CSV, English), after its header."""
    lines = list(csv.reader(path.read_text(encoding="utf-8").splitlines()))
    assert lines[0] == ["STATUS", "200"], lines[0]
    k = lines.index(["SERIES_CODE", "NAME_OF_TIME_SERIES", "UNIT", "FREQUENCY", "CATEGORY", "LAST_UPDATE",
                     "SURVEY_DATES", "VALUES"])
    out = {}
    for r in lines[k + 1:]:
        if r and r[0] == code:
            assert r[1] == name and r[2] == unit, (code, r[1], r[2])
            assert r[6] not in out, (code, r[6])
            out[r[6]] = r[7]
    assert out, code
    return out


def boj(paths: dict[str, Path]) -> str:
    """month, discount_rate, yen_per_dollar."""
    s = {key: boj_rows(paths[key], *spec) for key, spec in BOJ_SERIES.items()}
    rows = []
    y, m = M0
    while (y, m) <= M1:
        k = f"{y}{m:02d}"
        rows.append((f"{y}-{m:02d}", s["bojodr_58"][k], s["bojfx_58"][k]))
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    for r in rows:
        assert re.fullmatch(r"\d+(\.\d+)?", r[1]) and re.fullmatch(r"\d+(\.\d+)?", r[2]), r
    return table(["month", "discount_rate", "yen_per_dollar"], rows)


def fof(path: Path) -> str:
    """fiscal_year, the four sectors' financial surplus (+) or deficit (-) in 100 million yen, basis."""
    s = {}
    for col, (code, sector) in FOF_SERIES.items():
        s[col] = boj_rows(path, code, f"Liabilities/Financial surplus or deficit/{sector}/Flow", "100 million yen")
    rows = []
    for fy in range(FY0, FY1 + 1):
        vals = [s[c][str(fy)] for c in FOF_SERIES]
        assert all(re.fullmatch(r"-?\d+", v) for v in vals), (fy, vals)
        rows.append((fy, *vals, "2008SNA" if fy >= SNA08 else "1993SNA"))
    return table(["fiscal_year", *FOF_SERIES, "basis"], rows)


def land(path: Path) -> str:
    """period (YYYY-Q1 for the end of March, YYYY-Q3 for the end of September), the two indices."""
    got = {}
    for col, (area, title) in LAND_AREAS.items():
        rows = [r for r in csv.DictReader(path.open(encoding="utf-8"))
                if (r["COVERED_AREA"], r["RE_TYPE"], r["RE_VINTAGE"], r["COMPILING_ORG"], r["PRICED_UNIT"],
                    r["UNIT_MEASURE"]) == (area, "M", "1", "4", "1", "853")]
        assert rows and {r["TITLE_GRP"] for r in rows} == {title}, (col, {r["TITLE_GRP"] for r in rows})
        got[col] = {r["TIME_PERIOD"]: r["OBS_VALUE"] for r in rows}
    out = []
    for y in range(Y0_LAND, Y1_LAND + 1):
        for q in ("Q1", "Q3"):
            p = f"{y}-{q}"
            vals = [got[c].get(p, "NaN") for c in LAND_AREAS]
            if all(v != "NaN" for v in vals):
                assert all(re.fullmatch(r"\d+(\.\d+)?", v) for v in vals), (p, vals)
                out.append((p, *vals))
    for col in LAND_AREAS:                          # only the ends of March and September are reported
        assert not any(p[-2:] in ("Q2", "Q4") and v != "NaN" for p, v in got[col].items()), col
    return table(["period", *LAND_AREAS], out)


def layout(path: Path) -> list[str]:
    return subprocess.run(["pdftotext", "-enc", "UTF-8", "-layout", str(path), "-"], capture_output=True, text=True,
                          check=True).stdout.splitlines()


NUM = re.compile(r"\(?(▲ ?)?([\d,]+(?:\.\d+)?)\)?")


def numbers(s: str) -> list[float]:
    return [(-1 if neg else 1) * float(n.replace(",", "")) for neg, n in NUM.findall(s)]


def heisei_march(label: str) -> int:
    """'5年3月期' -> 1993 (Heisei 5): the calendar year of the end of March that closes the fiscal year."""
    m = re.fullmatch(r"(\d+)年3月期", label)
    assert m, label
    return 1988 + int(m.group(1))


def fsa(t5: Path, t1: Path) -> str:
    """march (the end of March closing the fiscal year), fiscal_year, losses, cumulative, risk_loans (all banks),
    risk_loans_major (city, long-term credit and trust banks), npl_ratio_major (%, the major banks under the Financial
    Reconstruction Law, from March 1999); the amounts in 100 million yen."""
    lines = layout(t5)
    assert "不良債権処分損等の推移(全国銀行）" in lines[0], lines[0]
    # the notes of the table the chapter and the metadata rely on (NFKC, without spaces): the coverage before and after
    # March 1996 and the brackets (1, 2), failed banks (3), the nationalised banks (4), the risk loans' definition (10),
    # the half-year columns (11)
    flat = re.sub(r"\s+", "", unicodedata.normalize("NFKC", "\n".join(lines)))
    for words in ("1.7年3月期以前の計数は、都銀・長信銀・信託を集計。", "2.8年3月期以降の計数は、都銀・長信銀等・信託",
                  "なお、()内は、都銀・長信銀等・信託のみの計数。", "3.10年3月期以降の計数は、北海道拓殖、徳陽シティ",
                  "4.不良債権処分損については、10年9月期~11年9月期の計数には日本長期信用銀行(現新生銀行)及び日本債券信用銀行"
                  "(現あおぞら銀行)を含まず",
                  "10.リスク管理債権の金額については、7年3月期以前は破綻先債権、延滞債権の合計額、8年3月期~9年3月期は破綻先債権、"
                  "延滞債権、金利減免等債権の合計額としている。", "11.9月期(網掛け)は半期の、3月期は通期の計数。"):
        assert words in flat, words
    blocks, cur = [], None
    for ln in lines:
        heads = re.findall(r"\d+年[39]月期", ln)
        if len(heads) >= 5:
            cur = {"heads": heads, "rows": {}}
            blocks.append(cur)
            continue
        if cur is None:
            continue
        for label, key in (("不良債権処分損", "losses"), ("４年度以降の累計", "cumulative"),
                           ("リスク管理債権残高", "risk")):
            if ln.strip().startswith(label):
                cur["rows"][key] = numbers(ln[ln.index(label) + len(label):])
                cur["last"] = key
                break
        else:
            if ln.strip().startswith("(") and cur.get("last"):
                cur["rows"][cur["last"] + "_major"] = numbers(ln)
                cur["last"] = None
            elif ln.strip():
                cur["last"] = None
    assert len(blocks) == 2, len(blocks)
    data: dict[str, dict[str, float]] = {}
    for b in blocks:
        n = len(b["heads"])
        for key in ("losses", "cumulative", "risk"):
            assert len(b["rows"][key]) == n, (key, b["heads"], b["rows"][key])
            vals = b["rows"][key]
            for h, v in zip(b["heads"], vals):
                data.setdefault(h, {})[key] = v
            maj = b["rows"][key + "_major"]                # the bracketed figures stand under the last columns
            for h, v in zip(b["heads"][n - len(maj):], maj):
                data[h][key + "_major"] = v
    ratio = {}
    lines1 = layout(t1)
    assert "金" in lines1[0] and "推" in lines1[0], lines1[0]
    heads1 = re.findall(r"\d+年[39]月期", lines1[1])
    start = next(i for i, ln in enumerate(lines1) if ln.lstrip().startswith("主要行"))
    row = next(ln for ln in lines1[start:] if "不 良 債 権 比 率" in ln)
    vals = numbers(row.split(")")[-1])
    assert len(vals) == len(heads1) == 15, (len(vals), heads1)
    for h, v in zip(heads1, vals):
        ratio[h] = v
    out, cum = [], 0.0
    for h in sorted((h for h in data if h.endswith("3月期")), key=heisei_march):
        mar = heisei_march(h)
        d = data[h]
        cum += d["losses"]
        assert abs(cum - d["cumulative"]) < 0.5, (h, cum, d["cumulative"])   # the cumulative row adds the years
        major = d.get("risk_major", d["risk"] if mar <= 1995 else None)     # before March 1996 all banks = majors
        out.append((mar, mar - 1, *(f"{v:.0f}" for v in (d["losses"], d["cumulative"], d["risk"], major)),
                    "" if h not in ratio else f"{ratio[h]:.1f}"))
    return table(["march", "fiscal_year", "losses", "cumulative", "risk_loans", "risk_loans_major",
                  "npl_ratio_major"], out)


def ameco(path: Path) -> str:
    """year, the four AMECO rows (repr of the float)."""
    got = {}
    with zipfile.ZipFile(path) as z:
        for col, (fname, code, title, unit) in AMECO_ROWS.items():
            lines = z.read(fname).decode("latin-1").splitlines()
            head = [h.strip() for h in lines[0].split(";")]
            assert head[:5] == ["CODE", "COUNTRY", "SUB-CHAPTER", "TITLE", "UNIT"], head[:5]
            rows = [ln.split(";") for ln in lines[1:] if ln.startswith(code + ";")]
            assert len(rows) == 1, (code, len(rows))
            r = rows[0]
            assert r[3].strip() == title and r[4].strip() == unit, (code, r[3], r[4])
            vals = {int(h): v.strip() for h, v in zip(head[5:], r[5:]) if h}
            got[col] = {y: repr(float(vals[y])) for y in range(Y0_AM, Y1_AM + 1)}
    return table(["year", *AMECO_ROWS], [(y, *[got[c][y] for c in AMECO_ROWS]) for y in range(Y0_AM, Y1_AM + 1)])


def page_text(path: Path, page: int) -> str:
    """The text of one PDF page, read with and without -layout."""
    runs = [subprocess.run(["pdftotext", "-enc", "UTF-8", "-f", str(page), "-l", str(page), *opt, str(path), "-"],
                           capture_output=True, text=True, check=True).stdout for opt in ([], ["-layout"])]
    return "\n\f\n".join(runs)


def squash(s: str) -> str:
    return re.sub(r"[\s\-­]", "", normalize(s))


def pdf_page(juan: str) -> int | None:
    m = re.search(r"PDF p\. (\d+)", juan)
    return int(m.group(1)) if m else None


def facts(paths: dict[str, Path]) -> None:
    m = meta(FACTS)
    rows = list(csv.DictReader((SNAP / f"{FACTS}.csv").open(encoding="utf-8")))
    on_page = squashed = 0
    for r in rows:
        assert "@" not in r["quote"] + r["note"], r["id"]          # no e-mail address is quoted
        src = m["sources"][r["file"]]
        page = pdf_page(r["juan"])
        if r["file"] in SQUASHED:
            assert page, (r["id"], r["juan"])
            assert squash(r["quote"]) in squash(page_text(paths[r["file"]], page)), \
                f"{r['id']}: not in the text layer of PDF p. {page} of {r['file']} without spaces"
            squashed += 1
        elif src["format"] == "pdf":
            assert page, (r["id"], r["juan"])
            assert normalize(r["quote"]) in normalize(page_text(paths[r["file"]], page)), \
                f"{r['id']}: not on PDF p. {page} of {r['file']}"
            on_page += 1
    print(f"ok {on_page} quotations on their PDF page, {squashed} in a text layer without spaces")


def main(offline: bool, write: bool) -> None:
    paths: dict[str, Path] = {}
    for key, src in sorted(documents().items()):
        path, note = fetch(key, src, offline)
        if path is None:
            raise SystemExit(f"{key}: {note}")
        if note and src["format"] not in DATED:
            raise SystemExit(f"{key}: {note}")
        print(f"{'NOTE' if note else 'ok'} {key} {src['sha256'][:16]}{' ' + note if note else ''}")
        paths[key] = path
    built = {BOJ: boj(paths), FOF: fof(paths[FOF_KEY]), LAND: land(paths[LAND_KEY]),
             FSA: fsa(paths[FSA_T5], paths[FSA_T1]), AMECO: ameco(paths[AMECO_KEY])}
    for name, text in built.items():
        out = SNAP / f"{name}.csv"
        if write:
            out.write_text(text, encoding="utf-8")
            print(f"wrote {out.relative_to(ROOT)} ({text.count(chr(10)) - 1} rows)")
        else:
            assert out.read_text(encoding="utf-8") == text, f"{name}.csv differs from the documents"
            print(f"ok {name}.csv matches the documents ({text.count(chr(10)) - 1} rows)")
    facts(paths)
    subprocess.run([sys.executable, str(HERE / "verify_web_quotes.py"), str(SNAP / f"{FACTS}.csv")]
                   + (["--offline"] if offline else []), check=True)
    subprocess.run([sys.executable, str(ROOT / "checks" / "check_ch58.py")], check=True)


if __name__ == "__main__":
    main("--offline" in sys.argv[1:], "--write" in sys.argv[1:])
