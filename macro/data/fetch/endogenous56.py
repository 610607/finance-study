"""The sources of Chapter 56: download them into the web cache, compare their hashes, rebuild the data snapshots, check.

    python3 data/fetch/endogenous56.py              # download what is missing from WEB_CACHE, compare, then check
    python3 data/fetch/endogenous56.py --offline    # use the cache only
    python3 data/fetch/endogenous56.py --write      # also rewrite the two data snapshots from the documents

Three snapshots:
  endogenous_facts  the quotations of the chapter's sources with their page: Romer (1990) on the author's site; Aghion
                    and Howitt (1992) in Harvard's DASH repository; Jones's two papers of 1995 and his article on Romer
                    (2019), and Bloom, Jones, Van Reenen and Webb (2020), on Jones's page at Stanford; the scientific
                    backgrounds of the Prize in Economic Sciences 2018 and 2025, the press releases of the two prizes
                    and Aghion's Nobel lecture (nobelprize.org); Crossref records; Library of Congress name authority
                    records
  endogenous_bea    the BEA's national accounts (NipaDataQ.txt and SeriesRegister.txt), 1950Q1-2025Q4: private
                    investment in research and development (Y006RC), government investment in research and development
                    (Y057RC), GDP (A191RC), all in millions of current dollars at a seasonally adjusted annual rate,
                    and the population (B230RC, midperiod, thousands)
  endogenous_tfp    Fernald's series for the US business sector (the Federal Reserve Bank of San Francisco's workbook,
                    sheet 'annual'), 1950-2025: TFP growth, percent

Chapter 56 also reads rows of other snapshots (the records of Lucas and Solow, Young's and Krugman's words on
Singapore, Barro and Sala-i-Martin on the capital share, the BEA's and the Nobel site's terms); the scripts named in
their .json fetch and check them.

The .json of endogenous_facts lists every document with a URL and the SHA-256 of the copy read; the data snapshots
list theirs under "documents". This script fetches each into the cache with verify_web_quotes.fetch (documents only;
no program that comes with a download is run). A PDF or a scan whose hash differs stops the run. A web page, an API or
authority record, a BEA file or the workbook (DATED) is reported and the run goes on: the quotations are checked by
data/fetch/verify_web_quotes.py, and the data snapshots are rebuilt from the documents and compared. Without --write a
difference stops the run. Then:

1. each quotation of a PDF with a text layer (format pdf) is found on the one PDF page its juan column gives
   (pdftotext with and without -layout, normalized as verify_web_quotes does);
2. the rows of Aghion and Howitt (an OCR text layer that runs words together) are found in the text of their PDF page
   once spaces and hyphens are removed from both;
3. the rows of Jones's two scans of 1995 (no text layer) are found the same way in the OCR text of their page when
   tesseract is installed (pdftoppm -r 300, tesseract -l eng); without it they are counted. Rows whose juan says 'read
   from the page image' (equations, two footnotes of the 2025 background) are counted, not checked;
4. the year of each Crossref row is the year the record gives as issued;
5. data/fetch/verify_web_quotes.py checks every quotation of a document with a text layer against the whole
   document, and checks/check_ch56.py runs last.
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
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from verify_web_quotes import fetch, normalize  # noqa: E402

ROOT = HERE.parents[1]
SNAP = ROOT / "data" / "snapshots"
FETCH = "data/fetch/endogenous56.py"
DATED = ("html", "json", "csv", "xlsx")
FACTS, BEA, TFP = "endogenous_facts", "endogenous_bea", "endogenous_tfp"
SQUASHED = ("ah1992_56",)                           # an OCR text layer that runs words together
SCANS = ("jones1995_56", "jones1995q_56")           # no text layer
# (BEA series code, its label, metric and one table:line in SeriesRegister.txt)
SERIES = (("Y006RC", "Research and development", "Current Dollars", "T10505:39"),
          ("Y057RC", "Research and development", "Current Dollars", "T30905:8"),
          ("A191RC", "Gross domestic product", "Current Dollars", "T10105:1"),
          ("B230RC", "Population (midperiod, thousands)", "Persons", "T20100:40"))
FIRST, LAST = 1950, 2025


def meta(name: str) -> dict:
    return json.loads((SNAP / f"{name}.json").read_text(encoding="utf-8"))


def documents() -> dict[str, dict]:
    """Every document of the three snapshots: key -> url, format, sha256."""
    out: dict[str, dict] = {}
    for name, field in ((FACTS, "sources"), (BEA, "documents"), (TFP, "documents")):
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


def bea(paths: dict[str, Path]) -> str:
    """date (the first day of the quarter), the four series: every quarter from 1950Q1 to 2025Q4, the values as the
    BEA's file prints them without the thousands separators. The register must still name each code as above."""
    with paths["bearg_56"].open(encoding="utf-8") as fh:
        register = {r["%SeriesCode"]: r for r in csv.DictReader(fh)}
    for code, label, metric, line in SERIES:
        r = register[code]
        assert (r["SeriesLabel"], r["MetricName"], r["CalculationType"]) == (label, metric, "Level"), (code, r)
        assert line in r["TableId:LineNo"].split("|"), (code, r["TableId:LineNo"])
    codes = {s[0] for s in SERIES}
    cols: dict[str, dict[str, str]] = {c: {} for c in codes}
    with paths["beaq_56"].open(encoding="utf-8") as fh:
        rd = csv.reader(fh)
        assert next(rd) == ["%SeriesCode", "Period", "Value"]
        for code, period, value in rd:
            if code in codes:
                assert period not in cols[code], (code, period)
                cols[code][period] = value
    rows = []
    for year in range(FIRST, LAST + 1):
        for q in range(1, 5):
            vals = []
            for code, *_ in SERIES:
                v = cols[code][f"{year}Q{q}"]
                assert re.fullmatch(r"-?[\d,]+(\.\d+)?", v), (code, year, q, v)
                vals.append(v.replace(",", ""))
            rows.append((f"{year}-{3 * q - 2:02d}-01", *vals))
    return table(["date", *(s[0] for s in SERIES)], rows)


def tfp(path: Path) -> str:
    """year, dtfp: the sheet 'annual' of Fernald's workbook, 1950 to 2025 (repr of the float)."""
    import openpyxl                                     # requirements.txt: openpyxl>=3.1
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    m = meta(TFP)
    readme = [" ".join(str(c) for c in r if c is not None) for r in wb["readme"].iter_rows(values_only=True)]
    readme = [" ".join(s.split()) for s in readme if s]
    for words in (m["vintage"], m["revision"], m["definitions"]["dtfp"]):
        assert any(words in s for s in readme), words
    rows = list(wb["annual"].iter_rows(values_only=True))
    head = list(rows[0])
    assert head[0] == "date" and "dtfp" in head, head[:3]
    i = head.index("dtfp")
    out = [(r[0], repr(float(r[i]))) for r in rows[1:] if isinstance(r[0], int) and FIRST <= r[0] <= LAST]
    assert [y for y, _ in out] == list(range(FIRST, LAST + 1)), out[:2]
    return table(["year", "dtfp"], out)


def page_text(path: Path, page: int) -> str:
    """The text of one PDF page, read with and without -layout."""
    runs = [subprocess.run(["pdftotext", "-enc", "UTF-8", "-f", str(page), "-l", str(page), *opt, str(path), "-"],
                           capture_output=True, text=True, check=True).stdout for opt in ([], ["-layout"])]
    return "\n\f\n".join(runs)


def ocr_text(path: Path, page: int) -> str:
    """The OCR text of one page of a scan: pdftoppm at 300 dpi, then tesseract with its English model."""
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["pdftoppm", "-f", str(page), "-l", str(page), "-r", "300", "-png", str(path),
                        str(Path(tmp) / "p")], check=True)
        png = next(Path(tmp).glob("p*.png"))
        return subprocess.run(["tesseract", str(png), "stdout", "-l", "eng"], capture_output=True, text=True,
                              check=True).stdout


def squash(s: str) -> str:
    return re.sub(r"[\s\-­]", "", normalize(s))


def pdf_page(juan: str) -> int | None:
    m = re.search(r"PDF p\. (\d+)", juan)
    return int(m.group(1)) if m else None


def facts(paths: dict[str, Path]) -> None:
    m = meta(FACTS)
    rows = list(csv.DictReader((SNAP / f"{FACTS}.csv").open(encoding="utf-8")))
    ocr = shutil.which("tesseract") is not None
    on_page = squashed = scanned = counted = images = years = 0
    cache: dict[tuple[str, int], str] = {}
    for r in rows:
        assert "@" not in r["quote"] + r["note"], r["id"]          # no e-mail address is quoted
        src = m["sources"][r["file"]]
        if "read from the page image" in r["juan"]:
            assert src["format"] == "image", r["id"]
            images += 1
        elif src["format"] == "pdf":
            page = pdf_page(r["juan"])
            assert page, (r["id"], r["juan"])
            assert normalize(r["quote"]) in normalize(page_text(paths[r["file"]], page)), \
                f"{r['id']}: not on PDF p. {page} of {r['file']}"
            on_page += 1
        elif r["file"] in SQUASHED:
            page = pdf_page(r["juan"])
            assert page, (r["id"], r["juan"])
            assert squash(r["quote"]) in squash(page_text(paths[r["file"]], page)), \
                f"{r['id']}: not in the text layer of PDF p. {page} of {r['file']} without spaces"
            squashed += 1
        elif r["file"] in SCANS:
            page = pdf_page(r["juan"])
            assert page, (r["id"], r["juan"])
            if ocr:
                key = (r["file"], page)
                if key not in cache:
                    cache[key] = squash(ocr_text(paths[r["file"]], page))
                assert squash(r["quote"]) in cache[key], f"{r['id']}: not in the OCR text of PDF p. {page}"
                scanned += 1
            else:
                counted += 1
        if r["file"].startswith("cr_"):
            rec = json.loads(paths[r["file"]].read_text(encoding="utf-8"))["message"]
            assert int(r["year"]) == rec["issued"]["date-parts"][0][0], (r["id"], rec["issued"])
            years += 1
    print(f"ok {on_page} quotations on their PDF page, {squashed} in an OCR text layer without spaces, "
          f"{scanned} in the OCR text of a scan{f' ({counted} counted: tesseract is not installed)' if counted else ''}"
          f", {images} read from page images, {years} Crossref years")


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
    built = {BEA: bea(paths), TFP: tfp(paths["fernaldtfp_56"])}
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
    subprocess.run([sys.executable, str(ROOT / "checks" / "check_ch56.py")], check=True)


if __name__ == "__main__":
    main("--offline" in sys.argv[1:], "--write" in sys.argv[1:])
