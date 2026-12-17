"""The sources of Chapter 75: download them into the web cache, compare their hashes, rebuild the data snapshots, check.

    python3 data/fetch/fiscal75.py              # download what is missing from WEB_CACHE, compare, then check
    python3 data/fetch/fiscal75.py --offline    # use the cache only
    python3 data/fetch/fiscal75.py --write      # also rewrite the three data snapshots from the documents

Four snapshots:
  fiscal75_facts   the quotations of the chapter's sources with their page: the Growth Plan 2022 (CP 743); the Bank of
                   England's release of 28 September 2022, its Quarterly Bulletin article of 20 November 2023 on the gilt
                   market and its legal page; HM Treasury's statement and news story of 17 October 2022 and Liz Truss's
                   statement of 20 October 2022; Leeper (JME 1991); Sims (Jackson Hole 2016); Buiter (Bank of England
                   WP 141, 2001); Cochrane's book (the website manuscript), his comment of 29 January 2024 and his paper
                   of 5 September 2025; the Bank of Japan's statement of 19 December 2025; Jerome Powell's statement of
                   11 January 2026; the Federal Reserve's releases of 15 and 22 May and 9 December 2026 and its biography
                   of Lisa D. Cook; Trump v. Cook, 609 U.S. 528 (2026), the preliminary print, and the Court's page of
                   its members (Roberts and Thomas); Isabel Schnabel's Goodhart
                   Lecture of 7 May 2026; the GOV.UK pages of Kwasi Kwarteng, Jeremy Hunt and Elizabeth Truss; seven
                   records of the Library of Congress
  fiscal75_gilts   the Bank of England Database: the daily 10-year and 20-year nominal par yields of British government
                   stocks (IUDMNPY, IUDLNPY), 1 September to 30 December 2022
  fiscal75_jgb     the Ministry of Finance's constant-maturity JGB yields, 10 and 30 years, every business day from
                   4 January 2024 to 30 November 2026
  fiscal75_ameco   AMECO: general government gross debt (UDGG), interest (UYIGE) and net lending excluding interest
                   (UBLGIE), per cent of GDP, of the United States, Japan, the United Kingdom, Italy, Germany and France,
                   2000-2025, from the archive Chapter 50 read (an empty cell where AMECO writes NA)

The chapter also reads stagnation_us (the 10-year Treasury yield) and inflation21_series (the policy rates and consumer
prices), checked by their own fetch scripts. Each document is fetched into the cache with verify_web_quotes.fetch.
A PDF whose hash differs stops the run. The web pages, the records, the CSV files and the archive (DATED) are reported and
the run goes on: the quotations are checked by data/fetch/verify_web_quotes.py, and the data snapshots are rebuilt from
the documents and compared. Without --write a difference stops the run. Then each quotation of a PDF is found on the one
PDF page its juan column gives (pdftotext with and without -layout, normalized as verify_web_quotes does);
verify_web_quotes checks every quotation against the whole document, and checks/check_ch75.py runs last.
"""
from __future__ import annotations

import csv
import datetime as dt
import io
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from verify_web_quotes import fetch, normalize  # noqa: E402

ROOT = HERE.parents[1]
SNAP = ROOT / "data" / "snapshots"
FETCH = "data/fetch/fiscal75.py"
DATED = ("html", "json", "csv", "zip")
FACTS, GILTS, JGB, AMECO_SNAP = "fiscal75_facts", "fiscal75_gilts", "fiscal75_jgb", "fiscal75_ameco"
GILT_KEY, JGB_KEY, AMECO_KEY = "boe_iadb75", "mof_jgb75", "ameco_50"

GILT_COLS = {"IUDMNPY": "gilt10", "IUDLNPY": "gilt20"}
GILT_DAYS = ("2022-09-01", "2022-12-30")
JGB_COLS = {"10Y": "jgb10", "30Y": "jgb30"}
JGB_DAYS = ("2024-01-04", "2026-11-30")
COUNTRIES = {"USA": "United States", "JPN": "Japan", "GBR": "United Kingdom", "ITA": "Italy", "DEU": "Germany",
             "FRA": "France"}
UNIT = "(Percentage of GDP at current prices (excessive deficit procedure))"
AMECO = {"debt": ("AMECO18.TXT", "UDGG", "General government consolidated gross debt :- Excessive deficit procedure "
                  "(based on ESA 2010)"),
         "interest": ("AMECO16.TXT", "UYIGE", "Interest: general government :- Excessive deficit procedure"),
         "primary": ("AMECO16.TXT", "UBLGIE", "Net lending (+) or net borrowing (-) excluding interest: general "
                     "government :- Excessive deficit procedure (Including one-off proceeds relative to the allocation "
                     "of mobile phone licences (UMTS))")}
YEAR0, YEAR1 = 2000, 2025


def meta(name: str) -> dict:
    return json.loads((SNAP / f"{name}.json").read_text(encoding="utf-8"))


def documents() -> dict[str, dict]:
    """Every document of the four snapshots: key -> url, format, sha256."""
    out: dict[str, dict] = {}
    for name, field in ((FACTS, "sources"), (GILTS, "documents"), (JGB, "documents"), (AMECO_SNAP, "documents")):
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


def gilts(path: Path) -> str:
    """date (ISO), gilt10, gilt20: the Database's figures as printed, every day it prints."""
    lines = path.read_text(encoding="utf-8").splitlines()
    head = lines[0].split(",")
    assert head == ["DATE", *GILT_COLS], head
    rows = []
    for ln in lines[1:]:
        d, *vals = ln.split(",")
        day = dt.datetime.strptime(d, "%d %b %Y").date().isoformat()
        assert all(re.fullmatch(r"\d+\.\d+", v) for v in vals), ln
        rows.append((day, *vals))
    assert [r[0] for r in rows] == sorted(r[0] for r in rows) and (rows[0][0], rows[-1][0]) == GILT_DAYS
    return table(["date", *GILT_COLS.values()], rows)


def jgb(path: Path) -> str:
    """date (ISO), jgb10, jgb30: the Ministry's figures as printed, every business day of JGB_DAYS."""
    lines = path.read_text(encoding="latin-1").splitlines()
    assert lines[0].startswith("Interest Rate,") and "(Unit : %)" in lines[0], lines[0]
    head = lines[1].split(",")
    assert head[0] == "Date" and all(c in head for c in JGB_COLS), head
    idx = [head.index(c) for c in JGB_COLS]
    rows = []
    for ln in lines[2:]:
        c = ln.split(",")
        y, m, d = (int(x) for x in c[0].split("/"))
        day = dt.date(y, m, d).isoformat()
        if JGB_DAYS[0] <= day <= JGB_DAYS[1]:
            vals = [c[i] for i in idx]
            assert all(re.fullmatch(r"-?\d+(\.\d+)?", v) for v in vals), ln
            rows.append((day, *vals))
    assert (rows[0][0], rows[-1][0]) == JGB_DAYS and len({r[0] for r in rows}) == len(rows)
    return table(["date", *JGB_COLS.values()], rows)


def ameco(path: Path) -> str:
    """country, year, debt, interest, primary (an empty cell where AMECO has NA)."""
    got: dict[tuple[str, str], dict[int, str]] = {}
    with zipfile.ZipFile(path) as z:
        for col, (name, var, title) in AMECO.items():
            lines = z.read(name).decode("latin-1").splitlines()
            head = [h.strip() for h in lines[0].split(";")]
            assert head[:5] == ["CODE", "COUNTRY", "SUB-CHAPTER", "TITLE", "UNIT"], head[:5]
            for iso, country in COUNTRIES.items():
                code = f"{iso}.1.0.319.0.{var}"
                rows = [ln.split(";") for ln in lines[1:] if ln.startswith(f"{code};")]
                assert len(rows) == 1, (code, len(rows))
                r = rows[0]
                assert r[1] == country and r[3].strip() == title and r[4].strip() == UNIT, (code, r[1:5])
                vals = {int(h): v.strip() for h, v in zip(head[5:], r[5:]) if h}
                got[(iso, col)] = {y: "" if vals[y] == "NA" else repr(float(vals[y])) for y in range(YEAR0, YEAR1 + 1)}
    assert all(got[(iso, "debt")][y] for iso in COUNTRIES for y in range(YEAR0, YEAR1 + 1))
    return table(["country", "year", *AMECO],
                 [(iso, y, *[got[(iso, c)][y] for c in AMECO]) for iso in COUNTRIES for y in range(YEAR0, YEAR1 + 1)])


def page_text(path: Path, page: int) -> str:
    """The text of one PDF page, read with and without -layout."""
    runs = [subprocess.run(["pdftotext", "-enc", "UTF-8", "-f", str(page), "-l", str(page), *opt, str(path), "-"],
                           capture_output=True, text=True, check=True).stdout for opt in ([], ["-layout"])]
    return "\n\f\n".join(runs)


def facts(paths: dict[str, Path]) -> None:
    m = meta(FACTS)
    rows = list(csv.DictReader((SNAP / f"{FACTS}.csv").open(encoding="utf-8")))
    on_page = other = 0
    cache: dict[tuple[str, int], str] = {}
    for r in rows:
        assert "@" not in r["quote"] + r["note"], r["id"]          # no e-mail address is quoted
        src, key = m["sources"][r["file"]], r["file"]
        if src["format"] == "pdf":
            p = re.search(r"PDF p\. (\d+)", r["juan"])
            assert p, (r["id"], r["juan"])
            k = (key, int(p.group(1)))
            if k not in cache:
                cache[k] = normalize(page_text(paths[key], k[1]))
            assert normalize(r["quote"]) in cache[k], f"{r['id']}: not on PDF p. {k[1]} of {key}"
            on_page += 1
        else:
            assert src["format"] in DATED and r["juan"] in ("web page", "authority record"), (r["id"], r["juan"])
            other += 1
    print(f"ok {on_page} quotations on their PDF page, {other} on a web page or in a record "
          f"(checked by verify_web_quotes)")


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
    built = {GILTS: gilts(paths[GILT_KEY]), JGB: jgb(paths[JGB_KEY]), AMECO_SNAP: ameco(paths[AMECO_KEY])}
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
    subprocess.run([sys.executable, str(ROOT / "checks" / "check_ch75.py")], check=True)


if __name__ == "__main__":
    main("--offline" in sys.argv[1:], "--write" in sys.argv[1:])
