"""The sources of Chapter 57: download them into the web cache, compare their hashes, rebuild the data snapshots, check.

    python3 data/fetch/labor57.py              # download what is missing from WEB_CACHE, compare, then check
    python3 data/fetch/labor57.py --offline    # use the cache only
    python3 data/fetch/labor57.py --write      # also rewrite the three data snapshots from the documents

Four snapshots:
  labor_facts   the quotations of the chapter's sources with their page: the scientific backgrounds of the Prize in
                Economic Sciences of 2010 and 2001, the press release of 2010 and the Nobel lectures of Pissarides,
                Mortensen and Stiglitz (nobelprize.org); Lindbeck and Snower's survey (IZA DP 534); Blanchard and
                Summers (1986), a JSTOR copy on Summers's site; Bentolila, Dolado and Jimeno (2012); Blanchard (2017,
                PIIE); the ONS's bulletin of May 2022, a series file and its terms; Spain's Real Decreto-ley 32/2021
                (BOE); Eurostat's copyright notice; Crossref records; Library of Congress name authority records
  labor_uk      the ONS's unemployment rate (MGSX), unemployed (MGSC, thousands) and vacancies (AP2Y, thousands), the
                release of 17 November 2026: every quarter from 2001Q2 to 2025Q4 and every three-month period (named
                by its middle month, as the ONS names it) from 2001-05 to 2025-11
  labor_ameco   AMECO's unemployment rate (ZUTN, Eurostat's definition) of eight countries, 1960-2025
  labor_temp    Eurostat's temporary employees as a share of all employees aged 15-64 (lfsa_etpgan), 1995-2025, with
                Eurostat's flags

Chapter 57 also reads rows of other snapshots (Friedman's words and record, Rebelo, the 2004 and 2025 backgrounds,
AMECO's licence); the scripts named in their .json fetch and check them.

The .json of labor_facts lists every document with a URL and the SHA-256 of the copy read; the data snapshots list
theirs under "documents". This script fetches each into the cache with verify_web_quotes.fetch (documents only; no
program that comes with a download is run). A PDF or a scan whose hash differs stops the run. A web page, an API or
authority record, a series file, the AMECO archive or the Eurostat extract (DATED) is reported and the run goes on: the
quotations are checked by data/fetch/verify_web_quotes.py, and the data snapshots are rebuilt from the documents and
compared. Without --write a difference stops the run. Then:

1. each quotation of a PDF with a text layer (format pdf) is found on the one PDF page its juan column gives
   (pdftotext with and without -layout, normalized as verify_web_quotes does);
2. the rows of Stiglitz's lecture (a text layer that spaces the letters apart) are found in the text of their PDF page
   once spaces and hyphens are removed from both;
3. the rows of the 2001 background (a scan) and of Blanchard and Summers (a text layer clipped at the right edge) are
   found the same way in the OCR text of their page when tesseract is installed (pdftoppm -r 300 -gray, tesseract
   -l eng); the rows typed from page images (the 2010 background's lines with symbols or the ligatures its text layer
   drops; Blanchard and Summers's equations) must have their words of three or more letters, in order, in the OCR text
   of their page. Without tesseract they are counted;
4. the year of each Crossref row is the year the record gives as issued;
5. data/fetch/verify_web_quotes.py checks every quotation of a document with a text layer against the whole
   document, and checks/check_ch57.py runs last.
"""
from __future__ import annotations

import csv
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from verify_web_quotes import fetch, normalize  # noqa: E402

ROOT = HERE.parents[1]
SNAP = ROOT / "data" / "snapshots"
FETCH = "data/fetch/labor57.py"
DATED = ("html", "json", "txt", "zip")
FACTS, UK, AMECO, TEMP = "labor_facts", "labor_uk", "labor_ameco", "labor_temp"
SQUASHED = ("stiglec_57",)                          # a text layer that spaces the letters of its words apart
SCANS = ("nb01_57", "bs1986_57")                    # a scan; a text layer clipped at the right edge
TYPED = ("nb10img_57", "bs1986img_57")              # lines typed from the page images
IMG = "read from the page image"
# the ONS's series: CDID -> the key of its file
ONS = {"MGSX": "onsmgsx_57", "MGSC": "onsmgsc_57", "AP2Y": "onsap2y_57"}
ONS_TITLES = {"MGSX": "Unemployment rate (aged 16 and over, seasonally adjusted): %",
              "MGSC": "LFS: Unemployed: UK: All: Aged 16+: 000s: SA: Annual = 4 quarter average",
              "AP2Y": "UK Vacancies (thousands) - Total"}
RELEASE = "17-11-2026"
Q0, Q1 = (2001, 2), (2025, 4)                       # the first and the last quarter
MONTHS = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
AMECO_KEY, AMECO_FILE = "ameco_50", "AMECO1.TXT"
COUNTRIES = ("USA", "GBR", "FRA", "DEU", "ESP", "ITA", "SWE", "JPN")
AMECO_TITLE = "Unemployment rate: total :- Member States: definition EUROSTAT"
AMECO_UNIT = "(Percentage of active population)"
YEAR0, YEAR1 = 1960, 2025
LINK = 1991                                         # AMECO links Germany to West Germany before this year
ESTAT_KEY = "estat_57"
GEOS = ("EU27_2020", "DE", "ES", "FR", "IT", "PT")
ESTAT_Y0, ESTAT_Y1 = 1995, 2025


def meta(name: str) -> dict:
    return json.loads((SNAP / f"{name}.json").read_text(encoding="utf-8"))


def documents() -> dict[str, dict]:
    """Every document of the four snapshots: key -> url, format, sha256."""
    out: dict[str, dict] = {}
    for name, field in ((FACTS, "sources"), (UK, "documents"), (AMECO, "documents"), (TEMP, "documents")):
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


def ons_series(path: Path, cdid: str) -> dict[str, str]:
    """label -> value of one of the ONS's CSV files ('2022 Q1', '2022 FEB'), after checking its header."""
    rows = list(csv.reader(path.read_text(encoding="utf-8").splitlines()))
    head = {r[0]: (r[1] if len(r) > 1 else "") for r in rows[:8]}
    assert head["CDID"] == cdid and head["Title"] == ONS_TITLES[cdid], (cdid, head)
    assert head["Release date"] == RELEASE, (cdid, head["Release date"])
    out = {}
    for r in rows[8:]:
        if len(r) == 2 and re.fullmatch(r"\d{4}( Q[1-4]| [A-Z]{3})?", r[0]):
            assert r[0] not in out, (cdid, r[0])
            out[r[0]] = r[1]
    return out


def uk(paths: dict[str, Path]) -> str:
    """period, kind, rate, unemployed, vacancies. A quarter's value must be its middle month's: the ONS names each
    three-month period by its middle month ('2022 FEB' is January to March)."""
    s = {cdid: ons_series(paths[key], cdid) for cdid, key in ONS.items()}
    rows = []
    y, q = Q0
    while (y, q) <= Q1:
        vals = [s[c][f"{y} Q{q}"] for c in ONS]
        mid = [s[c][f"{y} {MONTHS[3 * q - 2]}"] for c in ONS]
        assert vals == mid, (y, q, vals, mid)
        rows.append((f"{y}Q{q}", "quarter", *vals))
        y, q = (y + 1, 1) if q == 4 else (y, q + 1)
    y, mth = Q0[0], 3 * Q0[1] - 1
    while (y, mth) <= (Q1[0], 3 * Q1[1] - 1):
        rows.append((f"{y}-{mth:02d}", "month", *[s[c][f"{y} {MONTHS[mth - 1]}"] for c in ONS]))
        y, mth = (y + 1, 1) if mth == 12 else (y, mth + 1)
    for r in rows:
        assert re.fullmatch(r"\d+\.\d", r[2]) and r[3].isdigit() and r[4].isdigit(), r
    return table(["period", "kind", "rate", "unemployed", "vacancies"], rows)


def ameco(path: Path) -> str:
    """year, the unemployment rate (ZUTN) of the eight countries ('NA' left empty)."""
    with zipfile.ZipFile(path) as z:
        lines = z.read(AMECO_FILE).decode("latin-1").splitlines()
    head = [h.strip() for h in lines[0].split(";")]
    assert head[:5] == ["CODE", "COUNTRY", "SUB-CHAPTER", "TITLE", "UNIT"], head[:5]
    got = {}
    for c in COUNTRIES:
        rows = [ln.split(";") for ln in lines[1:] if ln.startswith(f"{c}.1.0.0.0.ZUTN;")]
        assert len(rows) == 1, (c, len(rows))
        r = rows[0]
        assert r[3].strip() == AMECO_TITLE and r[4].strip() == AMECO_UNIT, (c, r[3], r[4])
        vals = {int(h): v.strip() for h, v in zip(head[5:], r[5:]) if h}
        got[c] = {y: ("" if vals[y] == "NA" else repr(float(vals[y]))) for y in range(YEAR0, YEAR1 + 1)}
        if c == "DEU":
            west = [ln.split(";") for ln in lines[1:] if ln.startswith("D_W.1.0.0.0.ZUTN;")]
            assert len(west) == 1 and west[0][1] == "West Germany", west
            w = {int(h): v.strip() for h, v in zip(head[5:], west[0][5:]) if h}
            ratio = float(vals[LINK]) / float(w[LINK])
            for y in range(YEAR0, LINK):                # 1960-1990: West Germany's rate times the ratio of 1991
                assert abs(float(vals[y]) - round(float(w[y]) * ratio, 3)) < 5e-4, (y, vals[y], w[y])
            assert w[LINK + 1] != "NA" and abs(float(vals[LINK + 1]) / float(w[LINK + 1]) - ratio) > 0.01
    return table(["year", *COUNTRIES], [(y, *[got[c][y] for c in COUNTRIES]) for y in range(YEAR0, YEAR1 + 1)])


def temp(path: Path) -> str:
    """year, geo, share, flag: Eurostat's JSON-stat, every year and country of the extract."""
    d = json.loads(path.read_text(encoding="utf-8"))
    assert d["label"] == "Temporary employees by citizenship - % of total employees", d["label"]
    assert d["id"] == ["freq", "unit", "sex", "age", "citizen", "geo", "time"], d["id"]
    fixed = {"freq": "A", "unit": "PC", "sex": "T", "age": "Y15-64", "citizen": "TOTAL"}
    for dim, code in fixed.items():
        assert list(d["dimension"][dim]["category"]["index"]) == [code], dim
    geo = d["dimension"]["geo"]["category"]["index"]
    time = d["dimension"]["time"]["category"]["index"]
    assert tuple(geo) == GEOS, list(geo)
    assert d["extension"]["status"]["label"] == {"b": "break in time series",
                                                 "bd": "break in time series, definition differs (see metadata)",
                                                 "d": "definition differs (see metadata)"}
    assert list(time) == [str(y) for y in range(ESTAT_Y0, ESTAT_Y1 + 1)], list(time)
    nt = len(time)
    rows = []
    for g, gi in geo.items():
        for t, ti in time.items():
            k = str(gi * nt + ti)
            v = d["value"].get(k)
            rows.append((t, g, "" if v is None else repr(float(v)), d["status"].get(k, "")))
    rows.sort(key=lambda r: (r[1], r[0]))
    return table(["year", "geo", "share", "flag"], rows)


def page_text(path: Path, page: int) -> str:
    """The text of one PDF page, read with and without -layout."""
    runs = [subprocess.run(["pdftotext", "-enc", "UTF-8", "-f", str(page), "-l", str(page), *opt, str(path), "-"],
                           capture_output=True, text=True, check=True).stdout for opt in ([], ["-layout"])]
    return "\n\f\n".join(runs)


def ocr_text(path: Path, page: int) -> str:
    """The OCR text of one page: pdftoppm at 300 dpi in grey, then tesseract with its English model."""
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["pdftoppm", "-f", str(page), "-l", str(page), "-r", "300", "-gray", "-png", str(path),
                        str(Path(tmp) / "p")], check=True)
        png = next(Path(tmp).glob("p*.png"))
        return subprocess.run(["tesseract", str(png), "stdout", "-l", "eng"], capture_output=True, text=True,
                              check=True).stdout


def squash(s: str) -> str:
    return re.sub(r"[\s\-­]", "", normalize(s))


def skeleton(s: str) -> str:
    """The words of three or more letters, joined."""
    return "".join(w for w in re.findall(r"[A-Za-z]+", normalize(s)) if len(w) >= 3)


def pdf_page(juan: str) -> int | None:
    m = re.search(r"PDF p\. (\d+)", juan)
    return int(m.group(1)) if m else None


def facts(paths: dict[str, Path]) -> None:
    m = meta(FACTS)
    rows = list(csv.DictReader((SNAP / f"{FACTS}.csv").open(encoding="utf-8")))
    ocr = shutil.which("tesseract") is not None
    on_page = squashed = scanned = typed = counted = years = 0
    cache: dict[tuple[str, int], str] = {}

    def ocr_page(key: str, page: int) -> str:
        if (key, page) not in cache:
            cache[(key, page)] = ocr_text(paths[key], page)
        return cache[(key, page)]

    for r in rows:
        assert "@" not in r["quote"] + r["note"], r["id"]          # no e-mail address is quoted
        src = m["sources"][r["file"]]
        page = pdf_page(r["juan"])
        if IMG in r["juan"]:
            assert src["format"] == "image" and r["file"] in TYPED, r["id"]
            assert page, (r["id"], r["juan"])
            if ocr:
                assert skeleton(r["quote"]) in skeleton(ocr_page(r["file"], page)), \
                    f"{r['id']}: its words are not in the OCR text of PDF p. {page}"
                typed += 1
            else:
                counted += 1
        elif r["file"] in SQUASHED:
            assert page, (r["id"], r["juan"])
            assert squash(r["quote"]) in squash(page_text(paths[r["file"]], page)), \
                f"{r['id']}: not in the text layer of PDF p. {page} of {r['file']} without spaces"
            squashed += 1
        elif r["file"] in SCANS:
            assert page, (r["id"], r["juan"])
            if ocr:
                assert squash(r["quote"]) in squash(ocr_page(r["file"], page)), \
                    f"{r['id']}: not in the OCR text of PDF p. {page}"
                scanned += 1
            else:
                counted += 1
        elif src["format"] == "pdf":
            assert page, (r["id"], r["juan"])
            assert normalize(r["quote"]) in normalize(page_text(paths[r["file"]], page)), \
                f"{r['id']}: not on PDF p. {page} of {r['file']}"
            on_page += 1
        if r["file"].startswith("cr_"):
            rec = json.loads(paths[r["file"]].read_text(encoding="utf-8"))["message"]
            assert int(r["year"]) == rec["issued"]["date-parts"][0][0], (r["id"], rec["issued"])
            years += 1
    print(f"ok {on_page} quotations on their PDF page, {squashed} in a spaced-out text layer without spaces, "
          f"{scanned} in the OCR text of a page without spaces, {typed} typed from page images with their words in "
          f"the OCR text{f' ({counted} counted: tesseract is not installed)' if counted else ''}, {years} Crossref "
          f"years")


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
    built = {UK: uk(paths), AMECO: ameco(paths[AMECO_KEY]), TEMP: temp(paths[ESTAT_KEY])}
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
    subprocess.run([sys.executable, str(ROOT / "checks" / "check_ch57.py")], check=True)


if __name__ == "__main__":
    main("--offline" in sys.argv[1:], "--write" in sys.argv[1:])
