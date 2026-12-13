"""The sources of Chapter 49: download them into the web cache, compare their hashes, rebuild the data snapshots, check.

    python3 data/fetch/credibility49.py              # download what is missing from WEB_CACHE, compare, then check
    python3 data/fetch/credibility49.py --offline    # use the cache only
    python3 data/fetch/credibility49.py --write      # also rewrite the two data snapshots from the documents

Three snapshots:
  credibility_facts          the quotations of the chapter's sources with their page: Burns's Per Jacobsson Lecture of
                             1979 (page images); Lindsey, Orphanides and Rasche (FEDS 2005-02); the FOMC transcripts of
                             6 October and 20 November 1979; Public Laws 95-188 and 95-523 (Statutes at Large); Kydland
                             and Prescott (1977, JSTOR copy); Barro and Gordon (the open-access reprint of 2019, with
                             its equations read on page images); Rogoff's IFDP 230 (page images); Debelle and Fischer
                             (Boston Fed Conference Series 38, Table 1 read on the page image) and the page of the
                             series; Goodfriend and King (2005, the authors' version); Walsh (FRBSF Weekly Letter
                             94-05); Mishkin and Posen (FRBNY Economic Policy Review, August 1997) and its web page; the
                             Bundesbank's report for 1957 with the Act of 1957; the BIS Annual Report of 1985; the Nobel
                             press release of 2004 and the Nobel terms; the licence of the World Development Indicators;
                             the records of the persons named (Library of Congress, GND)
  credibility_us_1977_1985   tables B-3 (real GDP, percent change) and B-71 (ten-year Treasury yield, federal funds
                             rate) of the Economic Report of the President of 2000, read from the -layout text
  credibility_wdi            World Development Indicators: FP.CPI.TOTL.ZG for the United States, Germany, New Zealand
                             and Switzerland, 1960-1995

Chapter 49 also reads naturalrate_us_1959_1985 (tables B-40 and B-62), which data/fetch/naturalrate44.py fetches.

The .json of credibility_facts lists every document with a URL and the SHA-256 of the copy read; the data snapshots list
theirs under "documents". This script fetches each into the cache with verify_web_quotes.fetch (documents only; no
program that comes with a download is run). A source of format "image" names a PDF whose pages were read by eye on
images rendered with pdftoppm and is not fetched here. A PDF whose hash differs stops the run, except a download that
carries the time it was generated (STAMPED: the reprint of Barro and Gordon ends with a line 'Generated on' and the
time), which is reported. A web page, an authority record or an API answer (DATED: they carry the day's scripts, record
updates and data revisions) is reported and the run goes on: the quotations are checked by
data/fetch/verify_web_quotes.py, and the data snapshots are rebuilt from the documents and compared. Without --write a
difference stops the run. checks/check_ch49.py runs last.
"""
from __future__ import annotations

import csv
import io
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from verify_web_quotes import fetch  # noqa: E402

ROOT = HERE.parents[1]
SNAP = ROOT / "data" / "snapshots"
FETCH = "data/fetch/credibility49.py"
DATED = ("html", "json")
STAMPED = {"bg1983_49"}                     # a PDF generated at each download: its hash changes, its text does not
US, WDI = "credibility_us_1977_1985", "credibility_wdi"
US_YEARS = range(1977, 1986)
WDI_KEY, WDI_IND, WDI_TOTAL = "wdicpi_49", "FP.CPI.TOTL.ZG", 144
TITLES = {"erpb3_49": "TABLE B–3.—Quantity and price indexes for gross domestic product, and percent changes, 1959–99",
          "erpb71_49": "TABLE B–71.—Bond yields and interest rates, 1929–99"}
WIDTH = {"erpb3_49": 8, "erpb71_49": 13}        # the figures of a full annual row


def meta(name: str) -> dict:
    return json.loads((SNAP / f"{name}.json").read_text(encoding="utf-8"))


def documents() -> dict[str, dict]:
    """Every document of the three snapshots: key -> url, format, sha256."""
    out: dict[str, dict] = {}
    for name, field in (("credibility_facts", "sources"), (US, "documents"), (WDI, "documents")):
        m = meta(name)
        assert m["fetch"] == FETCH, name
        for key, src in m[field].items():
            if key in out:
                assert (out[key]["url"], out[key]["sha256"]) == (src["url"], src["sha256"]), key
            out[key] = src
    return out


def num(v) -> str:
    return "" if v is None else repr(float(v))


def number(s: str) -> float:
    """A figure of the ERP tables: '.0' -> 0.0, '−1.9' -> -1.9."""
    return float(s.replace("−", "-"))


def erp_rows(key: str, path: Path) -> dict[int, list[float]]:
    """The annual rows of an ERP table from pdftotext -layout: year -> the figures of the row (US_YEARS only, all full)."""
    text = subprocess.run(["pdftotext", "-enc", "UTF-8", "-layout", str(path), "-"], capture_output=True, text=True,
                          check=True).stdout
    assert TITLES[key] in text, (key, "title")
    out: dict[int, list[float]] = {}
    for line in text.splitlines():
        m = re.match(r"\s*(\d{4}) \.{5,}\s+(.*)$", line)
        if m and int(m.group(1)) in US_YEARS:
            year, figs = int(m.group(1)), m.group(2).split()
            assert year not in out and len(figs) == WIDTH[key], (key, year, figs)
            out[year] = [number(t) for t in figs]
    assert set(out) == set(US_YEARS), (key, sorted(out))
    return out


def us_series(paths: dict[str, Path]) -> str:
    b3, b71 = erp_rows("erpb3_49", paths["erpb3_49"]), erp_rows("erpb71_49", paths["erpb71_49"])
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["year", "real_gdp_pct", "tsy10_pct", "fedfunds_pct"])
    for y in US_YEARS:
        w.writerow([y, b3[y][5], b71[y][3], b71[y][12]])
    return buf.getvalue()


def wdi(path: Path) -> str:
    """indicator, countrycode, country, year, value: the observations the API gives."""
    head, rows = json.loads(path.read_text(encoding="utf-8"))
    assert head["pages"] == 1 and int(head["total"]) == WDI_TOTAL == len(rows), head
    out = []
    for r in rows:
        assert r["indicator"]["id"] == WDI_IND
        assert r["indicator"]["value"] == meta(WDI)["definitions"][WDI_IND]
        if r["value"] is None:
            continue
        out.append((WDI_IND, r["countryiso3code"], r["country"]["value"], int(r["date"]), num(r["value"])))
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["indicator", "countrycode", "country", "year", "value"])
    w.writerows(sorted(out, key=lambda t: (t[1], t[3])))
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
        if note and src["format"] not in DATED and key not in STAMPED:
            raise SystemExit(f"{key}: {note}")
        print(f"{'NOTE' if note else 'ok'} {key} {src['sha256'][:16]}{' ' + note if note else ''}")
        paths[key] = path
    built = {US: us_series(paths), WDI: wdi(paths[WDI_KEY])}
    for name, text in built.items():
        out = SNAP / f"{name}.csv"
        if write:
            out.write_text(text, encoding="utf-8")
            print(f"wrote {out.relative_to(ROOT)} ({text.count(chr(10)) - 1} rows)")
        else:
            assert out.read_text(encoding="utf-8") == text, f"{name}.csv differs from the documents"
            print(f"ok {name}.csv matches the documents ({text.count(chr(10)) - 1} rows)")
    subprocess.run([sys.executable, str(HERE / "verify_web_quotes.py"), str(SNAP / "credibility_facts.csv")]
                   + (["--offline"] if offline else []), check=True)
    subprocess.run([sys.executable, str(ROOT / "checks" / "check_ch49.py")], check=True)


if __name__ == "__main__":
    main("--offline" in sys.argv[1:], "--write" in sys.argv[1:])
