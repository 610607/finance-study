"""The sources of Chapter 71: download them into the web cache, compare their hashes, rebuild the data snapshot, check.

    python3 data/fetch/heterogeneity71.py              # download what is missing from WEB_CACHE, compare, then check
    python3 data/fetch/heterogeneity71.py --offline    # use the cache only
    python3 data/fetch/heterogeneity71.py --write      # also rewrite heterogeneity_top10.csv from the workbook

Two snapshots:
  heterogeneity_facts  the quotations of the chapter's sources with their page: Kuznets's presidential address of
                       29 December 1954 (The American Economic Review, March 1955; the JSTOR copy on Thomas Piketty's
                       page, a scan without a text layer); Piketty (AER Papers and Proceedings, May 2015; JEP, Winter
                       2015); Acemoglu and Robinson (JEP, Winter 2015); Rognlie (Brookings Papers, Spring 2015); Kaplan,
                       Moll and Violante (AER, March 2018); Kaplan and Violante (JEP, Summer 2018); Kaplan, Violante and
                       Weidner (Brookings Papers, Spring 2014); Debortoli and Galí (UPF Working Paper 1882, March
                       2024); Auclert (December 2018); Piketty, Yang and Zucman (WIL Working Paper 2017/6); Bernanke's
                       post of 1 June 2015; the Library of Congress's record of Piketty; the Crossref records of
                       Auclert (2019) and Piketty, Yang and Zucman (2019)
  heterogeneity_top10  the share of the top decile in total income, decennial averages (the rows 1900, 1910, ...,
                       2010 of the workbook), for the United States, the United Kingdom, Germany, France and Europe
                       without Sweden: table S9.4 of the workbook of Chapter 9 of Piketty's Capital in the Twenty-First
                       Century (piketty.pse.ens.fr)

The .json of heterogeneity_facts lists every document with a URL and the SHA-256 of the copy read; heterogeneity_top10
lists its workbook under "documents". This script fetches each into the cache with verify_web_quotes.fetch. A PDF or a
scan whose hash differs stops the run. The web page, the records and the workbook (DATED) are reported and the run goes
on: the quotations are checked by data/fetch/verify_web_quotes.py, and heterogeneity_top10 is rebuilt from the workbook
and compared. Without --write a difference stops the run. Then:

1. each quotation of a PDF with a text layer is found on the one PDF page its juan column gives (pdftotext with and
   without -layout, normalized as verify_web_quotes does, Debortoli and Galí's ligatures mapped back by their charmap);
2. each quotation of Kuznets (1955), a scan without a text layer (format image), is found in the OCR text of its page
   when tesseract is installed (pdftoppm -r 300 -gray, tesseract -l eng) once spaces and hyphens are removed (or also
   . , ; : and quotation marks), or, where the OCR text misreads a character (it reads the printed '13½' as '1314'),
   its words of three or more letters stand in order in it. Without tesseract these rows are counted;
3. data/fetch/verify_web_quotes.py checks every quotation of a document with a text layer against the whole document,
   and checks/check_ch71.py runs last.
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
from verify_web_quotes import fetch, normalize, remap  # noqa: E402

ROOT = HERE.parents[1]
SNAP = ROOT / "data" / "snapshots"
FETCH = "data/fetch/heterogeneity71.py"
DATED = ("html", "json", "xlsx")
FACTS, TOP10 = "heterogeneity_facts", "heterogeneity_top10"
SCANS = {"kuz55_71"}                                      # no text layer: OCR
BOOK_KEY = "piketty9_71"

# ---- the workbook of Chapter 9: sheet TS9.4
SHEET = "TS9.4"
TITLE = "Table S9.4. Share of the top income in the total income: Europe and the USA 1900-2010"
HEAD = ("Top 10% (incl. Sweden)", "Top 10% (without Suède)", "U.S.", "U.K.", "Germany", "France", "Sweden",
        "Europe (incl. Sweden)", "Europe (without Suède)")
# column of the CSV -> the header of the sheet (row 5)
COLUMNS = {"us": "U.S.", "uk": "U.K.", "de": "Germany", "fr": "France", "europe": "Europe (without Suède)"}
DECADES = tuple(range(1900, 2011, 10))
NOTE = "Top income shares series based upon WTID series; missing values interpolated using moving averages"


def meta(name: str) -> dict:
    return json.loads((SNAP / f"{name}.json").read_text(encoding="utf-8"))


def documents() -> dict[str, dict]:
    """Every document of the two snapshots: key -> url, format, sha256."""
    out: dict[str, dict] = {}
    for name, field in ((FACTS, "sources"), (TOP10, "documents")):
        m = meta(name)
        assert m["fetch"] == FETCH, name
        for key, src in m[field].items():
            assert key not in out, key
            out[key] = src
    return out


def table(head: list[str], rows: list[tuple]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(head)
    w.writerows(rows)
    return buf.getvalue()


def top10(path: Path) -> str:
    """year and the five columns of COLUMNS at the decennial rows. The title, the note '(decennial average)' and the
    header row must be the ones read; the decennial columns must have a value at each decade and none between."""
    import openpyxl   # read only: the values the workbook stores
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    rows = [r for r in wb[SHEET].iter_rows(values_only=True)]
    assert str(rows[2][0]).startswith(TITLE), rows[2][0]
    assert rows[3][1] == "Europe" and rows[3][3] == "(decennial average)", rows[3]
    assert tuple(rows[4][1:10]) == HEAD, rows[4]
    col = {h: 1 + i for i, h in enumerate(HEAD)}
    years = []
    for r in rows[5:]:                       # the years, down to the notes under the table
        if not isinstance(r[0], (int, float)):
            break
        years.append(r)
    note = next(str(r[0]) for r in rows[5 + len(years):] if r[0] is not None)
    assert note.startswith(NOTE), note
    assert [int(r[0]) for r in years] == list(range(1900, 1900 + len(years))), "the years are not 1900, 1901, ..."
    by_year = {int(r[0]): r for r in years}
    for y, r in by_year.items():
        for c, h in COLUMNS.items():
            assert (r[col[h]] is not None) == (y in DECADES), (y, c, r[col[h]])
    out = [(y, *[repr(float(by_year[y][col[h]])) for h in COLUMNS.values()]) for y in DECADES]
    return table(["year", *COLUMNS], out)


def page_text(path: Path, page: int, src: dict) -> str:
    """The text of one PDF page, read with and without -layout, the source's charmap applied."""
    runs = [subprocess.run(["pdftotext", "-enc", "UTF-8", "-f", str(page), "-l", str(page), *opt, str(path), "-"],
                           capture_output=True, text=True, check=True).stdout for opt in ([], ["-layout"])]
    return remap("\n\f\n".join(runs), src)


def ocr_text(path: Path, page: int) -> str:
    """The OCR text of one page: pdftoppm at 300 dpi in grey, then tesseract with its English model."""
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["pdftoppm", "-f", str(page), "-l", str(page), "-r", "300", "-gray", "-png", str(path),
                        str(Path(tmp) / "p")], check=True)
        png = next(Path(tmp).glob("p*.png"))
        return subprocess.run(["tesseract", str(png), "stdout", "-l", "eng"], capture_output=True, text=True,
                              check=True).stdout


def squash(s: str) -> str:
    return re.sub(r"[\s\-\xad]", "", normalize(s))


def bare(s: str) -> str:
    """squash without . , ; : and quotation marks."""
    return re.sub(r"[.,;:'\"]", "", squash(s))


def skeleton(s: str) -> str:
    """The words of three or more letters, joined."""
    return "".join(w for w in re.findall(r"[A-Za-z]+", normalize(s)) if len(w) >= 3)


def in_ocr(quote: str, text: str) -> bool:
    return squash(quote) in squash(text) or bare(quote) in bare(text) or skeleton(quote) in skeleton(text)


def facts(paths: dict[str, Path]) -> None:
    m = meta(FACTS)
    rows = list(csv.DictReader((SNAP / f"{FACTS}.csv").open(encoding="utf-8")))
    ocr = shutil.which("tesseract") is not None
    on_page = scanned = counted = other = 0
    cache: dict[tuple[str, int], str] = {}
    for r in rows:
        assert "@" not in r["quote"] + r["note"], r["id"]          # no e-mail address is quoted
        src, key = m["sources"][r["file"]], r["file"]
        p = re.search(r"PDF p\. (\d+)", r["juan"])
        if key in SCANS:
            assert src["format"] == "image" and p, (r["id"], r["juan"])
            if not ocr:
                counted += 1
                continue
            k = (key, int(p.group(1)))
            if k not in cache:
                cache[k] = ocr_text(paths[key], k[1])
            assert in_ocr(r["quote"], cache[k]), f"{r['id']}: not in the OCR text of PDF p. {k[1]} of {key}"
            scanned += 1
        elif src["format"] == "pdf":
            assert p, (r["id"], r["juan"])
            text = normalize(page_text(paths[key], int(p.group(1)), src))
            assert normalize(r["quote"]) in text, f"{r['id']}: not on PDF p. {p.group(1)} of {key}"
            on_page += 1
        else:
            assert src["format"] in ("html", "json") and r["juan"] in ("web page", "authority record",
                                                                       "Crossref record"), (r["id"], r["juan"])
            other += 1
    print(f"ok {on_page} quotations on their PDF page, {scanned} in the OCR text of their page of a scan, {other} on a "
          f"web page or in a record (checked by verify_web_quotes)"
          f"{f'; {counted} of a scan counted: tesseract is not installed' if counted else ''}")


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
    text = top10(paths[BOOK_KEY])
    out = SNAP / f"{TOP10}.csv"
    if write:
        out.write_text(text, encoding="utf-8")
        print(f"wrote {out.relative_to(ROOT)} ({text.count(chr(10)) - 1} rows)")
    else:
        assert out.read_text(encoding="utf-8") == text, f"{TOP10}.csv differs from the workbook"
        print(f"ok {TOP10}.csv matches the workbook ({text.count(chr(10)) - 1} rows)")
    facts(paths)
    subprocess.run([sys.executable, str(HERE / "verify_web_quotes.py"), str(SNAP / f"{FACTS}.csv")]
                   + (["--offline"] if offline else []), check=True)
    subprocess.run([sys.executable, str(ROOT / "checks" / "check_ch71.py")], check=True)


if __name__ == "__main__":
    main("--offline" in sys.argv[1:], "--write" in sys.argv[1:])
