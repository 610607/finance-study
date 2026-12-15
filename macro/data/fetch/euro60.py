"""The sources of Chapter 60: download them into the web cache, compare their hashes, rebuild the data snapshots, check.

    python3 data/fetch/euro60.py              # download what is missing from WEB_CACHE, compare, then check
    python3 data/fetch/euro60.py --offline    # use the cache only
    python3 data/fetch/euro60.py --write      # also rewrite euro_bis_fx.csv and euro_emi98.csv from the documents

Three snapshots:
  euro_facts    the quotations of the chapter's sources with their page: the Annual Reports of the Bank for
                International Settlements for 1979, 1993 and 1994 (scans with a text layer made by character
                recognition); Eichengreen and Wyplosz (1993) and Branson's comment in the Brookings Papers (a text layer
                that runs words together); Obstfeld (1994), the author's scan at Berkeley, and the Delors Committee's
                report (1989) on the ECB's website (scans without a text layer); the European Monetary Institute's
                Convergence Report (1998); the ECB's The Monetary Policy of the ECB (2001); Eichengreen (1992) and
                Obstfeld (1998) in the Princeton series; Mongelli (2002); the House of Commons debate of 24 September
                1992 and the historic Hansard page of Norman Lamont; the records of the persons named (Library of
                Congress, GND); the ECB's page on the euro (the fixed conversion rates and the map of the euro area)
  euro_bis_fx   the BIS Data Portal's daily exchange rates against the US dollar (WS_XRU, averages of observations),
                1 January 1992 - 31 December 1993: the pound, the Deutsche Mark, the lira, the French franc, the peseta
                (the last four as the Portal gives them, in euro per dollar) and the Swedish krona
  euro_emi98    Table A of the Convergence Report: HICP inflation, long-term interest rate, general government balance
                and gross debt of the fifteen member states, 1996, 1997 and 1998 (the twelve months to January 1998 for
                the first two; the Commission's spring forecast for the last two)

Chapter 60 also reads rows of other snapshots: monetarism_facts (the ECB's history page and press release of 1998, the
Bundesbank's targets after Gerberding, Worms and Seitz), credibility_facts (the Bundesbank Act of 1957), mundell_facts
(Mundell's record) and floating_facts (the BIS's terms); the scripts named in their .json fetch and check them.

The .json of euro_facts lists every document with a URL and the SHA-256 of the copy read; the data snapshots list theirs
under "documents". This script fetches each into the cache with verify_web_quotes.fetch (documents only; no program that
comes with a download is run). A PDF or a scan whose hash differs stops the run. A web page, an API answer or an
authority record (DATED) is reported and the run goes on: the quotations are checked by data/fetch/verify_web_quotes.py,
and the data snapshots are rebuilt from the documents and compared. Without --write a difference stops the run. Then:

1. each quotation of a PDF with a text layer (format pdf) is found on the one PDF page its juan column gives
   (pdftotext with and without -layout, normalized as verify_web_quotes does);
2. each quotation of the BIS reports and of the Brookings Papers (scans whose text layer was made by character
   recognition or runs words together; format image) is found in the text layer of its PDF page once spaces and hyphens
   are removed from both (where the text layer misreads a full stop as a comma, also once . , ; : and quotation marks are
   removed);
3. the rows typed from page images because their text layer misreads a fraction (½, ¼, ¾; keys *img_60 of the BIS and
   the EMI) are split at the fraction and each part is found in order in the text layer of their page, as in 2;
4. the rows of Obstfeld (1994) and of the Delors report (scans without a text layer) are found the same way in the OCR
   text of their page when tesseract is installed (pdftoppm -r 300 -gray, tesseract -l eng); where the OCR text misreads a
   Greek letter or a symbol, their words of three or more letters must stand in order in it. Obstfeld's equations and the
   lines of his example (key obst94img_60) are counted: they were typed from the page images. Without tesseract the scans'
   rows are counted;
5. data/fetch/verify_web_quotes.py checks every quotation of a document with a text layer against the whole document,
   and checks/check_ch60.py runs last.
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
FETCH = "data/fetch/euro60.py"
DATED = ("html", "json", "txt")
FACTS, FX, EMI = "euro_facts", "euro_bis_fx", "euro_emi98"
SCANS = {"obst94_60", "delors89_60"}                      # no text layer: OCR
TYPED = {"obst94img_60"}                                  # equations and figures typed from the page images
FRACTION = {"bis79img_60", "bis93img_60", "bis94img_60", "emi98img_60"}
FX_COLS = {"gb_gbp": "bisxrugb_60", "de_eur": "bisxrude_60", "it_eur": "bisxruit_60", "fr_eur": "bisxrufr_60",
           "es_eur": "bisxrues_60", "se_sek": "bisxruse_60"}
COUNTRIES = ["Belgium", "Denmark", "Germany", "Greece", "Spain", "France", "Ireland", "Italy", "Luxembourg",
             "Netherlands", "Austria", "Portugal", "Finland", "Sweden", "United Kingdom"]
YEARS = ["1996", "1997", "1998"]


def meta(name: str) -> dict:
    return json.loads((SNAP / f"{name}.json").read_text(encoding="utf-8"))


def documents() -> dict[str, dict]:
    """Every document of the three snapshots: key -> url, format, sha256."""
    out: dict[str, dict] = {}
    for name, field in ((FACTS, "sources"), (FX, "documents"), (EMI, "documents")):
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


def fx(paths: dict[str, Path]) -> str:
    """date and the six series (units per US dollar), the business days on which the Portal gives a value."""
    series: dict[str, dict[str, str]] = {}
    for col, key in FX_COLS.items():
        area, cur = col.split("_")
        got: dict[str, str] = {}
        for r in csv.DictReader(io.StringIO(paths[key].read_text(encoding="utf-8"))):
            assert r["FREQ"] == "D" and r["REF_AREA"] == area.upper() and r["CURRENCY"] == cur.upper(), r
            assert r["COLLECTION"] == "A" and r["TITLE"].strip().startswith("Exchange rates against USD"), r
            assert r["TITLE"].strip().endswith("Daily - Average of observations through period"), r
            if r["OBS_VALUE"] not in ("", "NaN"):
                got[r["TIME_PERIOD"]] = repr(float(r["OBS_VALUE"]))
        series[col] = got
    dates = sorted(set().union(*series.values()))
    assert dates[0] >= "1992-01-01" and dates[-1] <= "1993-12-31", (dates[0], dates[-1])
    return table(["date", *FX_COLS], [(d, *(series[c].get(d, "") for c in FX_COLS)) for d in dates])


def emi98(path: Path) -> str:
    """country, year and the four columns of Table A (PDF p. 33), in the order the text layer gives them."""
    text = subprocess.run(["pdftotext", "-enc", "UTF-8", "-f", "33", "-l", "33", str(path), "-"],
                          capture_output=True, text=True, check=True).stdout
    assert "Table A" in text and "Economic indicators and the Maastricht Treaty convergence criteria" in text
    parts = re.split(r"Long-term\s+interest rate\(b\)|General government\s+surplus \(\+\) or deficit \(-\) \(c\)"
                     r"|General government\s+gross debt\(c\)|Source: European Commission", text)
    assert len(parts) == 5, len(parts)
    hicp, ltr, between, bal_debt = (re.findall(r"-?\d+\.\d", p) for p in parts[:4])
    assert not between                         # the two fiscal headings stand together; their columns follow
    assert len(hicp) == len(ltr) == 45 and len(bal_debt) == 90, (len(hicp), len(ltr), len(bal_debt))
    rows = []
    for i, c in enumerate(COUNTRIES):
        for j, y in enumerate(YEARS):
            k = 3 * i + j
            rows.append((c, y, hicp[k], ltr[k], bal_debt[k], bal_debt[45 + k]))
    return table(["country", "year", "hicp", "long_rate", "balance", "debt"], rows)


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


def bare(s: str) -> str:
    """squash without . , ; : and quotation marks (a scan's text layer often reads a full stop as a comma)."""
    return re.sub(r"[.,;:'\"]", "", squash(s))


def skeleton(s: str) -> str:
    """The words of three or more letters, joined."""
    return "".join(w for w in re.findall(r"[A-Za-z]+", normalize(s)) if len(w) >= 3)


def in_text(quote: str, text: str) -> bool:
    return squash(quote) in squash(text) or bare(quote) in bare(text)


def in_order(quote: str, text: str) -> bool:
    """The parts of the quotation between fractions, found in order in the text (spaces, hyphens, punctuation removed)."""
    t, pos = bare(text), 0
    for part in re.split(r"\d*[½¼¾]", quote):   # the text layer misreads the figure before a fraction too ('Vh')
        b = bare(part)
        if not b:
            continue
        k = t.find(b, pos)
        if k < 0:
            return False
        pos = k + len(b)
    return True


def each_in(quote: str, text: str) -> bool:
    """A line of a table: each of its figures stands in the text layer (which reads the columns one by one and leaves
    out the label of the first line); a line without figures, each of its words."""
    t = bare(text)
    figures = re.findall(r"\d[\d.,]*", quote)
    return all(bare(w) in t for w in (figures or re.split(r"[\s|]+", quote)) if bare(w))


def pdf_page(juan: str) -> int | None:
    m = re.search(r"PDF p\. (\d+)", juan)
    return int(m.group(1)) if m else None


def facts(paths: dict[str, Path]) -> None:
    m = meta(FACTS)
    rows = list(csv.DictReader((SNAP / f"{FACTS}.csv").open(encoding="utf-8")))
    ocr = shutil.which("tesseract") is not None
    on_page = squashed = fractions = lines = scanned = typed = counted = 0
    cache: dict[tuple[str, int], str] = {}

    def ocr_page(key: str, page: int) -> str:
        if (key, page) not in cache:
            cache[(key, page)] = ocr_text(paths[key], page)
        return cache[(key, page)]

    for r in rows:
        assert "@" not in r["quote"] + r["note"], r["id"]          # no e-mail address is quoted
        src, key = m["sources"][r["file"]], r["file"]
        page = pdf_page(r["juan"])
        if src["format"] in ("pdf", "image"):
            assert page, (r["id"], r["juan"])
        if key in TYPED:
            typed += 1
        elif key in FRACTION and re.search(r"[½¼¾]", r["quote"]):
            assert in_order(r["quote"], page_text(paths[key], page)), \
                f"{r['id']}: its parts are not in order in the text layer of PDF p. {page} of {key}"
            fractions += 1
        elif key in FRACTION:
            assert each_in(r["quote"], page_text(paths[key], page)), \
                f"{r['id']}: a word or figure of the table line is not in the text layer of PDF p. {page} of {key}"
            lines += 1
        elif key in SCANS:
            if ocr:
                t = ocr_page(key, page)
                assert in_text(r["quote"], t) or skeleton(r["quote"]) in skeleton(t), \
                    f"{r['id']}: not in the OCR text of PDF p. {page} of {key}"
                scanned += 1
            else:
                counted += 1
        elif src["format"] == "image":
            assert in_text(r["quote"], page_text(paths[key], page)), \
                f"{r['id']}: not in the text layer of PDF p. {page} of {key} without spaces"
            squashed += 1
        elif src["format"] == "pdf":
            assert normalize(r["quote"]) in normalize(page_text(paths[key], page)), \
                f"{r['id']}: not on PDF p. {page} of {key}"
            on_page += 1
    print(f"ok {on_page} quotations on their PDF page, {squashed} in a text layer without spaces, {fractions} with a "
          f"fraction in order in the text layer, {lines} lines of a table figure by figure in the text layer, {scanned} in "
          f"the OCR text of a scan, {typed} typed from page images"
          f"{f' ({counted} counted: tesseract is not installed)' if counted else ''}")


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
    built = {FX: fx(paths), EMI: emi98(paths["emi98tab_60"])}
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
    subprocess.run([sys.executable, str(ROOT / "checks" / "check_ch60.py")], check=True)


if __name__ == "__main__":
    main("--offline" in sys.argv[1:], "--write" in sys.argv[1:])
