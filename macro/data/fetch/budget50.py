"""The sources of Chapter 50: download them into the web cache, compare their hashes, rebuild the data snapshots, check.

    python3 data/fetch/budget50.py              # download what is missing from WEB_CACHE, compare, then check
    python3 data/fetch/budget50.py --offline    # use the cache only
    python3 data/fetch/budget50.py --write      # also rewrite the two data snapshots from the documents

Three snapshots:
  budget_facts             the quotations of the chapter's sources with their page: the Banca d'Italia's Considerazioni
                           finali on 1980 (30 May 1981), its page and the Bank's terms; Signorini's speech of 24
                           November 2025; Balassone, Francese and Pace (Quaderni di Storia Economica 11, 2011); Sargent
                           and Wallace (Quarterly Review, Fall 1981, with its equations read on page images) and its
                           page; Ricardo's 'Funding System' (Works, 1888, the Internet Archive's text layer); Barro
                           (1974, JSTOR copy, read on page images); Modigliani's Nobel lecture; Howe's Budget statement
                           of 26 March 1980 (The Fiscal Stance); the Economic Report of the President of 1984 (FRASER);
                           the pages of AMECO and of the Commission's legal notice; the records of the persons named
                           (Library of Congress)
  budget_us_1946_1985      tables B-76, B-77 and B-78 of the Economic Report of the President of 2000 (federal receipts,
                           outlays, surplus, debt held by the public, GDP, net interest), read from the -layout text
  budget_italy_1969_1998   AMECO (European Commission): Italy's general government gross debt (UDGG, % of GDP), GDP at
                           current prices (UVGD), the nominal long-term interest rate (ILN), and the net lending and
                           the interest of general government (UBLGE, UYIGE, % of GDP; from 1995 only)

The .json of budget_facts lists every document with a URL and the SHA-256 of the copy read; the data snapshots list
theirs under "documents". This script fetches each into the cache with verify_web_quotes.fetch (documents only; no
program that comes with a download is run). A source of format "image" names a PDF whose pages were read by eye on
images rendered with pdftoppm and is not fetched here. A PDF whose hash differs stops the run. A web page, an authority
record, a text layer or the AMECO archive (DATED: they carry the day's scripts, record updates and data revisions; AMECO
is revised with each forecast) is reported and the run goes on: the quotations are checked by
data/fetch/verify_web_quotes.py, and the data snapshots are rebuilt from the documents and compared. Without --write a
difference stops the run. checks/check_ch50.py runs last.
"""
from __future__ import annotations

import csv
import io
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from verify_web_quotes import fetch  # noqa: E402

ROOT = HERE.parents[1]
SNAP = ROOT / "data" / "snapshots"
FETCH = "data/fetch/budget50.py"
DATED = ("html", "json", "txt", "zip")
US, IT = "budget_us_1946_1985", "budget_italy_1969_1998"
US_YEARS, IT_YEARS = range(1946, 1986), range(1969, 1999)
TITLES = {"erpb76_50": "TABLE B–76.—Federal receipts, outlays, surplus or deficit, and debt, selected fiscal years, "
                       "1939–2001",
          "erpb77_50": "TABLE B–77.—Federal budget receipts, outlays, surplus or deficit, and debt, as percent of "
                       "gross domestic",
          "erpb78_50": "TABLE B–78.—Federal receipts and outlays, by major category, and surplus or deficit, fiscal "
                       "years"}
WIDTH = {"erpb76_50": 12, "erpb77_50": 6}       # the figures of a full annual row (B-78's rows leave blanks: '....')
AMECO_KEY = "ameco_50"
AMECO_FILES = {"UDGG": "AMECO18.TXT", "UVGD": "AMECO6.TXT", "ILN": "AMECO13.TXT", "UBLGE": "AMECO16.TXT",
               "UYIGE": "AMECO16.TXT"}
AMECO_CODES = {"UDGG": "ITA.1.0.319.0.UDGG", "UVGD": "ITA.1.0.0.0.UVGD", "ILN": "ITA.1.1.0.0.ILN",
               "UBLGE": "ITA.1.0.319.0.UBLGE", "UYIGE": "ITA.1.0.319.0.UYIGE"}


def meta(name: str) -> dict:
    return json.loads((SNAP / f"{name}.json").read_text(encoding="utf-8"))


def documents() -> dict[str, dict]:
    """Every document of the three snapshots: key -> url, format, sha256."""
    out: dict[str, dict] = {}
    for name, field in (("budget_facts", "sources"), (US, "documents"), (IT, "documents")):
        m = meta(name)
        assert m["fetch"] == FETCH, name
        for key, src in m[field].items():
            if key in out:
                assert (out[key]["url"], out[key]["sha256"]) == (src["url"], src["sha256"]), key
            out[key] = src
    return out


def number(s: str) -> float:
    """A figure of the ERP tables: '.6' -> 0.6, '−.0' -> -0.0, '1,013.7' -> 1013.7."""
    return float(s.replace("−", "-").replace(",", ""))


FIG = re.compile(r"[−-]?[\d,]*\.?\d+")


def erp_rows(key: str, path: Path) -> dict[int, list[float]]:
    """The annual rows of an ERP table from pdftotext -layout: year -> the figures of the row (US_YEARS only)."""
    text = subprocess.run(["pdftotext", "-enc", "UTF-8", "-layout", str(path), "-"], capture_output=True, text=True,
                          check=True).stdout
    assert TITLES[key] in text, (key, "title")
    out: dict[int, list[float]] = {}
    for line in text.splitlines():
        m = re.match(r"\s*(\d{4}) \.{3,}\s+(.*)$", line)
        if m and int(m.group(1)) in US_YEARS:
            year, figs = int(m.group(1)), [t for t in m.group(2).split() if FIG.fullmatch(t)]
            assert year not in out, (key, year)
            assert key not in WIDTH or len(figs) == WIDTH[key], (key, year, figs)
            out[year] = [number(t) for t in figs]
    assert set(out) == set(US_YEARS), (key, sorted(set(US_YEARS) - set(out)))
    return out


def fig(v: float) -> str:
    return f"{v:.1f}"


def us_series(paths: dict[str, Path]) -> str:
    b76, b77, b78 = (erp_rows(k, paths[k]) for k in ("erpb76_50", "erpb77_50", "erpb78_50"))
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["year", "receipts_bn", "outlays_bn", "surplus_bn", "debt_public_bn", "gdp_bn", "surplus_pct_gdp",
                "debt_public_pct_gdp", "net_interest_bn"])
    for y in US_YEARS:
        r76, r77, r78 = b76[y], b77[y], b78[y]
        assert r78[-1] == r76[2], (y, "the surplus of B-78 and B-76")
        assert r77[3] * r76[2] >= 0, (y, "the sign of the surplus in B-77 and B-76")
        w.writerow([y, fig(r76[0]), fig(r76[1]), fig(r76[2]), fig(r76[10]), fig(r76[11]), fig(r77[3]), fig(r77[5]),
                    fig(r78[-3])])
    return buf.getvalue()


def ameco_series(path: Path) -> str:
    """year, the five series for Italy (AMECO's 'NA' left empty)."""
    got: dict[str, dict[int, str]] = {}
    with zipfile.ZipFile(path) as z:
        for name, member in AMECO_FILES.items():
            lines = z.read(member).decode("latin-1").splitlines()
            head = [h.strip() for h in lines[0].split(";")]
            assert head[:5] == ["CODE", "COUNTRY", "SUB-CHAPTER", "TITLE", "UNIT"], member
            rows = [ln.split(";") for ln in lines[1:] if ln.startswith(AMECO_CODES[name] + ";")]
            assert len(rows) == 1, (name, len(rows))
            vals = {int(h): v.strip() for h, v in zip(head[5:], rows[0][5:]) if h}
            assert rows[0][4].strip() == meta(IT)["units"][name], (name, rows[0][4])
            got[name] = {y: ("" if vals[y] == "NA" else repr(float(vals[y]))) for y in IT_YEARS}
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["year", "debt_pct_gdp", "gdp_mrd", "long_rate_pct", "net_lending_pct_gdp", "interest_pct_gdp"])
    for y in IT_YEARS:
        w.writerow([y, got["UDGG"][y], got["UVGD"][y], got["ILN"][y], got["UBLGE"][y], got["UYIGE"][y]])
    return buf.getvalue()


def main(offline: bool, write: bool) -> None:
    paths: dict[str, Path] = {}
    for key, src in sorted(documents().items()):
        if src["format"] == "image":
            print(f"-- {key}: read on page images ({src['url']}), not fetched")
            continue
        path, note = fetch(key, src, offline)
        if path is None:
            raise SystemExit(f"{key}: {note}")
        if note and src["format"] not in DATED:
            raise SystemExit(f"{key}: {note}")
        print(f"{'NOTE' if note else 'ok'} {key} {src['sha256'][:16]}{' ' + note if note else ''}")
        paths[key] = path
    built = {US: us_series(paths), IT: ameco_series(paths[AMECO_KEY])}
    for name, text in built.items():
        out = SNAP / f"{name}.csv"
        if write:
            out.write_text(text, encoding="utf-8")
            print(f"wrote {out.relative_to(ROOT)} ({text.count(chr(10)) - 1} rows)")
        else:
            assert out.read_text(encoding="utf-8") == text, f"{name}.csv differs from the documents"
            print(f"ok {name}.csv matches the documents ({text.count(chr(10)) - 1} rows)")
    subprocess.run([sys.executable, str(HERE / "verify_web_quotes.py"), str(SNAP / "budget_facts.csv")]
                   + (["--offline"] if offline else []), check=True)
    subprocess.run([sys.executable, str(ROOT / "checks" / "check_ch50.py")], check=True)


if __name__ == "__main__":
    main("--offline" in sys.argv[1:], "--write" in sys.argv[1:])
