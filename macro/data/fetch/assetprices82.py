"""The sources of Chapter 82: download them into the web cache, compare their hashes, rebuild the data snapshots, check.

    python3 data/fetch/assetprices82.py              # download what is missing from WEB_CACHE, compare, then check
    python3 data/fetch/assetprices82.py --offline    # use the cache only
    python3 data/fetch/assetprices82.py --write      # also rewrite the three data snapshots from the workbooks

Four snapshots:
  assetprices82_facts  the quotations of the chapter's sources with their page: Bernanke's testimony of 22 May 2013 and
                       the transcript of his press conference of 19 June 2013; Adrian, Crump and Moench (Federal Reserve
                       Bank of New York Staff Report 340); Mehra and Prescott (1985, 1988, scans of the journal pages;
                       2003); Barro (2006); Burnside (March 2011); Cochrane (2011); Frankel (2014); the BIS Quarterly
                       Review of September 2024 and BIS Bulletin 90; the Bank of Japan's review of December 2024 (the
                       copy Chapter 67 read); the Federal Reserve Bank of Cleveland's page on inflation expectations; the
                       New York Fed's Terms of Use
  assetprices82_acm    the New York Fed's ACM workbook, sheet 'ACM Monthly': the 10-year fitted yield, term premium and
                       risk-neutral yield at the end of each month, June 1961 to November 2026
  assetprices82_acmd   the same workbook, sheet 'ACM Daily': the same three columns, every business day from 1 May to
                       30 September 2013
  assetprices82_cleve  the Federal Reserve Bank of Cleveland's workbook: 10-year expected inflation, real risk premium and
                       inflation risk premium (sheet 'Ten-year Expected Chart') and the 10-year real rate (sheet 'Real
                       Interest Rate'), monthly, January 1982 to December 2026

The chapter also reads stagnation_us (the monthly 10-year TIPS yield of H.15), mof_jgb_curves and fiscal75_jgb (the JGB
yields), checked by their own fetch scripts. Each document is fetched into the cache with verify_web_quotes.fetch.
A PDF (or a scan) whose hash differs stops the run. The web pages and the workbooks (DATED) are reported and the run
goes on: the quotations of the pages are checked by data/fetch/verify_web_quotes.py, and the data snapshots are rebuilt
from the workbooks and compared. Without --write a difference stops the run (the ACM model is re-estimated as data come
in, so a later workbook may print other figures for past months). Then each quotation of a PDF is found on the one PDF
page its juan column gives (pdftotext with and without -layout, normalized as verify_web_quotes does); a quotation of a
scan (format image) is found on its page once spaces and hyphens are removed from both; verify_web_quotes checks every
quotation of a PDF or a page against the whole document, and checks/check_ch82.py runs last.
"""
from __future__ import annotations

import csv
import datetime as dt
import io
import json
import re
import subprocess
import sys
from pathlib import Path

import openpyxl
import xlrd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from verify_web_quotes import fetch, normalize  # noqa: E402

ROOT = HERE.parents[1]
SNAP = ROOT / "data" / "snapshots"
FETCH = "data/fetch/assetprices82.py"
DATED = ("html", "xls", "xlsx")
FACTS, ACM, ACMD, CLEVE = "assetprices82_facts", "assetprices82_acm", "assetprices82_acmd", "assetprices82_cleve"
ACM_KEY, CLEVE_KEY = "acm_xls82", "cleve_xlsx82"

ACM_COLS = {"ACMY10": "y10", "ACMTP10": "tp10", "ACMRNY10": "rny10"}
ACM_MONTHS = ("1961-06-30", "2026-11-30")
ACM_DAYS = ("2013-05-01", "2013-09-30")
CLEVE_SHEET = "Ten-year Expected Chart"
CLEVE_COLS = {"10 year Expected Inflation": "ei10", "Real Risk Premium": "rrp10", "Inflation Risk Premium": "irp10"}
CLEVE_MONTHS = ("1982-01-01", "2026-12-01")
REAL_SHEET, REAL_COL = "Real Interest Rate", "Real Rate 10-year"


def meta(name: str) -> dict:
    return json.loads((SNAP / f"{name}.json").read_text(encoding="utf-8"))


def documents() -> dict[str, dict]:
    """Every document of the four snapshots: key -> url, format, sha256."""
    out: dict[str, dict] = {}
    for name, field in ((FACTS, "sources"), (ACM, "documents"), (ACMD, "documents"), (CLEVE, "documents")):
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


def acm(path: Path, sheet: str, span: tuple[str, str]) -> str:
    """date (ISO), y10, tp10, rny10: the workbook's 10-year columns (percent), every row of `span`, figures as stored."""
    s = xlrd.open_workbook(str(path)).sheet_by_name(sheet)
    head = s.row_values(0)
    assert head[0] == "DATE" and all(c in head for c in ACM_COLS), head
    idx = [head.index(c) for c in ACM_COLS]
    rows = []
    for r in range(1, s.nrows):
        day = dt.datetime.strptime(s.cell_value(r, 0), "%d-%b-%Y").date().isoformat()
        if span[0] <= day <= span[1]:
            vals = [s.cell_value(r, i) for i in idx]
            assert all(isinstance(v, float) for v in vals), (day, vals)
            y, tp, rny = vals
            assert abs(y - tp - rny) < 1e-6, (day, vals)          # the yield is the premium plus the risk-neutral yield
            rows.append((day, *[repr(v) for v in vals]))
    assert (rows[0][0], rows[-1][0]) == span and len({r[0] for r in rows}) == len(rows), (rows[0][0], rows[-1][0])
    assert [r[0] for r in rows] == sorted(r[0] for r in rows)
    return table(["date", *ACM_COLS.values()], rows)


def cleve(path: Path) -> str:
    """date (ISO, the first of the month), ei10, rrp10, irp10 (the sheet 'Ten-year Expected Chart', percent) and rr10
    (the column 'Real Rate 10-year' of the sheet 'Real Interest Rate', a fraction as the workbook stores it), as stored.
    The workbook has no file extension in the cache name the fetch gives it, so it is read from its bytes."""
    wb = openpyxl.load_workbook(io.BytesIO(path.read_bytes()), read_only=True, data_only=True)

    def sheet(name: str, cols) -> dict[str, list[float]]:
        it = wb[name].iter_rows(values_only=True)
        head = [h.strip() if isinstance(h, str) else h for h in next(it)]
        assert head[0] == "Model Output Date" and all(c in head for c in cols), head
        idx = [head.index(c) for c in cols]
        out = {}
        for r in it:
            if r[0] is None:
                continue
            vals = [r[i] for i in idx]
            assert all(isinstance(v, float) for v in vals), (r[0], vals)
            out[r[0].date().isoformat()] = vals
        return out

    a = sheet(CLEVE_SHEET, CLEVE_COLS)
    b = sheet(REAL_SHEET, [REAL_COL])
    assert list(a) == list(b), "the two sheets cover different months"
    rows = [(d, *[repr(v) for v in a[d] + b[d]]) for d in a]
    assert (rows[0][0], rows[-1][0]) == CLEVE_MONTHS, (rows[0][0], rows[-1][0])
    assert all(abs(float(r[4])) < 0.2 for r in rows)                  # rr10 is a fraction, not percent
    return table(["date", *CLEVE_COLS.values(), "rr10"], rows)


def page_text(path: Path, page: int) -> str:
    """The text of one PDF page, read with and without -layout."""
    runs = [subprocess.run(["pdftotext", "-enc", "UTF-8", "-f", str(page), "-l", str(page), *opt, str(path), "-"],
                           capture_output=True, text=True, check=True).stdout for opt in ([], ["-layout"])]
    return "\n\f\n".join(runs)


def squash(s: str) -> str:
    """A scan's text layer runs letters apart: compare without spaces and hyphens."""
    return re.sub(r"[\s\-\u00ad]", "", normalize(s))


def facts(paths: dict[str, Path]) -> None:
    m = meta(FACTS)
    rows = list(csv.DictReader((SNAP / f"{FACTS}.csv").open(encoding="utf-8")))
    on_page = squashed = other = 0
    cache: dict[tuple[str, int], str] = {}
    for r in rows:
        assert "@" not in r["quote"] + r["note"], r["id"]          # no e-mail address is quoted
        src, key = m["sources"][r["file"]], r["file"]
        if src["format"] in ("pdf", "image"):
            p = re.search(r"PDF p\. (\d+)", r["juan"])
            assert p, (r["id"], r["juan"])
            k = (key, int(p.group(1)))
            if k not in cache:
                cache[k] = page_text(paths[key], k[1])
            if src["format"] == "pdf":
                assert normalize(r["quote"]) in normalize(cache[k]), f"{r['id']}: not on PDF p. {k[1]} of {key}"
                on_page += 1
            else:
                assert squash(r["quote"]) in squash(cache[k]), \
                    f"{r['id']}: not in the text layer of PDF p. {k[1]} of {key} without spaces"
                squashed += 1
        else:
            assert src["format"] == "html" and r["juan"] == "web page", (r["id"], r["juan"])
            other += 1
    print(f"ok {on_page} quotations on their PDF page, {squashed} in the text layer of a scan without spaces, {other} on "
          f"a web page (checked by verify_web_quotes)")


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
    built = {ACM: acm(paths[ACM_KEY], "ACM Monthly", ACM_MONTHS), ACMD: acm(paths[ACM_KEY], "ACM Daily", ACM_DAYS),
             CLEVE: cleve(paths[CLEVE_KEY])}
    for name, text in built.items():
        out = SNAP / f"{name}.csv"
        if write:
            out.write_text(text, encoding="utf-8")
            print(f"wrote {out.relative_to(ROOT)} ({text.count(chr(10)) - 1} rows)")
        else:
            assert out.read_text(encoding="utf-8") == text, f"{name}.csv differs from the workbook"
            print(f"ok {name}.csv matches the workbook ({text.count(chr(10)) - 1} rows)")
    facts(paths)
    subprocess.run([sys.executable, str(HERE / "verify_web_quotes.py"), str(SNAP / f"{FACTS}.csv")]
                   + (["--offline"] if offline else []), check=True)
    subprocess.run([sys.executable, str(ROOT / "checks" / "check_ch82.py")], check=True)


if __name__ == "__main__":
    main("--offline" in sys.argv[1:], "--write" in sys.argv[1:])
