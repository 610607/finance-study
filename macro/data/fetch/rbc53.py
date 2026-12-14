"""The sources of Chapter 53: download them into the web cache, compare their hashes, rebuild the data snapshots, check.

    python3 data/fetch/rbc53.py              # download what is missing from WEB_CACHE, compare, then check
    python3 data/fetch/rbc53.py --offline    # use the cache only
    python3 data/fetch/rbc53.py --write      # also rewrite the two data snapshots from the documents

Three snapshots:
  rbc_facts          the quotations of the chapter's sources with their page: Prescott's and Kydland's Prize Lectures
                     (2004); the Royal Swedish Academy of Sciences' scientific background for the 2004 prize; Rebelo's
                     survey (the author's version of March 2005); Hayashi's slides on Japan's lost decade (RIETI,
                     2003); the abstract of Hayashi and Prescott (2002) on EconPapers; Kawamoto (2005); the Federal
                     Reserve Bank of San Francisco's page on Fernald's quarterly TFP and its site policies; BEA's terms
                     of reuse; the statsmodels documentation of hpfilter; Crossref records
  rbc_us_quarterly   the BEA's national accounts (its bulk file of quarterly NIPA values, NipaDataQ.txt, and the
                     register of the series, SeriesRegister.txt), 1954Q1-2019Q4: real GDP (A191RX), real personal
                     consumption expenditures (DPCERX), the quantity indexes of nondurable goods, services and durable
                     goods (DNDGRA, DSERRA, DDURRA), real gross private domestic investment (A006RX)
  rbc_tfp            Fernald's quarterly series for the US business sector (the Federal Reserve Bank of San
                     Francisco's workbook, sheet 'quarterly'), 1954:Q1-2019:Q4: output, hours, TFP, utilization and
                     utilization-adjusted TFP, percent change at an annual rate

Chapter 53 also reads the row nbc_quote of credibility_facts (the Nobel site's terms), which data/fetch/credibility49.py
fetches and checks.

The .json of rbc_facts lists every document with a URL and the SHA-256 of the copy read; the data snapshots list
theirs under "documents". This script fetches each into the cache with verify_web_quotes.fetch (documents only; no
program that comes with a download is run). A PDF whose hash differs stops the run. A web page, an API record, a
BEA file or the workbook (DATED: they carry the day's scripts, record updates and data revisions) is reported and the
run goes on: the quotations are checked by data/fetch/verify_web_quotes.py, and the data snapshots are rebuilt from
the documents and compared. Without --write a difference stops the run. checks/check_ch53.py runs last.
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
from verify_web_quotes import fetch, normalize, text_of  # noqa: E402

ROOT = HERE.parents[1]
SNAP = ROOT / "data" / "snapshots"
FETCH = "data/fetch/rbc53.py"
DATED = ("html", "json", "csv", "xlsx")
FACTS, QUARTERLY, TFP = "rbc_facts", "rbc_us_quarterly", "rbc_tfp"
# (BEA series code, its label, metric and one table:line in SeriesRegister.txt)
SERIES = (("A191RX", "Gross domestic product", "Chained Dollars", "T10106:1"),
          ("DPCERX", "Personal consumption expenditures", "Chained Dollars", "T10106:2"),
          ("DNDGRA", "Nondurable goods", "Fisher Quantity Index", "T20303:8"),
          ("DSERRA", "Services", "Fisher Quantity Index", "T20303:13"),
          ("DDURRA", "Durable goods", "Fisher Quantity Index", "T20303:3"),
          ("A006RX", "Gross private domestic investment", "Chained Dollars", "T10106:7"))
FIRST_Q, LAST_Q = 1954, 2019
TFP_COLUMNS = ("dY", "dhours", "dtfp", "dutil", "dtfp_util")


def meta(name: str) -> dict:
    return json.loads((SNAP / f"{name}.json").read_text(encoding="utf-8"))


def documents() -> dict[str, dict]:
    """Every document of the four snapshots: key -> url, format, sha256."""
    out: dict[str, dict] = {}
    for name, field in ((FACTS, "sources"), (QUARTERLY, "documents"), (TFP, "documents")):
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


def quarterly(paths: dict[str, Path]) -> str:
    """date (the first day of the quarter), the six series: every quarter from 1954Q1 to 2019Q4, the values as the
    BEA's file prints them without the thousands separators. The register must still name each code as above."""
    with paths["bearg_53"].open(encoding="utf-8") as fh:
        register = {r["%SeriesCode"]: r for r in csv.DictReader(fh)}
    for code, label, metric, line in SERIES:
        r = register[code]
        assert (r["SeriesLabel"], r["MetricName"], r["CalculationType"]) == (label, metric, "Level"), (code, r)
        assert line in r["TableId:LineNo"].split("|"), (code, r["TableId:LineNo"])
    codes = {s[0] for s in SERIES}
    cols: dict[str, dict[str, str]] = {c: {} for c in codes}
    with paths["beaq_53"].open(encoding="utf-8") as fh:
        rd = csv.reader(fh)
        assert next(rd) == ["%SeriesCode", "Period", "Value"]
        for code, period, value in rd:
            if code in codes:
                assert period not in cols[code], (code, period)
                cols[code][period] = value
    rows = []
    for year in range(FIRST_Q, LAST_Q + 1):
        for q in range(1, 5):
            vals = []
            for code, *_ in SERIES:
                v = cols[code][f"{year}Q{q}"]
                assert re.fullmatch(r"-?[\d,]+(\.\d+)?", v), (code, year, q, v)
                vals.append(v.replace(",", ""))
            rows.append((f"{year}-{3 * q - 2:02d}-01", *vals))
    return table(["date", *(s[0] for s in SERIES)], rows)


def tfp(path: Path) -> str:
    """date, dY, dhours, dtfp, dutil, dtfp_util: the sheet 'quarterly' of Fernald's workbook, 1954:Q1 to 2019:Q4."""
    import openpyxl                                     # requirements.txt: openpyxl>=3.1
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    m = meta(TFP)
    readme = [" ".join(str(c) for c in r if c is not None) for r in wb["readme"].iter_rows(values_only=True)]
    readme = [" ".join(s.split()) for s in readme if s]
    for words in (m["vintage"], m["revision"], m["definitions"]["dtfp"], m["definitions"]["dtfp_util"]):
        assert any(words in s for s in readme), words
    rows = list(wb["quarterly"].iter_rows(values_only=True))
    assert " ".join(str(rows[0][0]).split()).startswith(
        "Note: All variables are percent change at an annual rate (=400 * change in natural log).")
    head = list(rows[1])
    assert head[0] == "date", head[:3]
    idx = [head.index(c) for c in TFP_COLUMNS]
    out = []
    for r in rows[2:]:
        if not re.fullmatch(r"\d{4}:Q[1-4]", str(r[0])):           # blank rows and notes below the data
            continue
        y, qq = str(r[0]).split(":Q")
        if (1954, 1) <= (int(y), int(qq)) <= (2019, 4):
            out.append((r[0], *(repr(float(r[i])) for i in idx)))
    assert len(out) == 4 * (2019 - 1954 + 1) and out[0][0] == "1954:Q1" and out[-1][0] == "2019:Q4"
    return table(["date", *TFP_COLUMNS], out)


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
    built = {QUARTERLY: quarterly(paths), TFP: tfp(paths["fernaldtfp_53"])}
    for name, text in built.items():
        out = SNAP / f"{name}.csv"
        if write:
            out.write_text(text, encoding="utf-8")
            print(f"wrote {out.relative_to(ROOT)} ({text.count(chr(10)) - 1} rows)")
        else:
            assert out.read_text(encoding="utf-8") == text, f"{name}.csv differs from the documents"
            print(f"ok {name}.csv matches the documents ({text.count(chr(10)) - 1} rows)")
    subprocess.run([sys.executable, str(HERE / "verify_web_quotes.py"), str(SNAP / f"{FACTS}.csv")]
                   + (["--offline"] if offline else []), check=True)
    subprocess.run([sys.executable, str(ROOT / "checks" / "check_ch53.py")], check=True)


if __name__ == "__main__":
    main("--offline" in sys.argv[1:], "--write" in sys.argv[1:])
