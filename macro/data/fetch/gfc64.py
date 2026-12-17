"""The sources of Chapter 64: download them into the web cache, compare their hashes, rebuild the data snapshots, check.

    python3 data/fetch/gfc64.py              # download what is missing from WEB_CACHE, compare, then check
    python3 data/fetch/gfc64.py --offline    # use the cache only
    python3 data/fetch/gfc64.py --write      # also rewrite the five data snapshots from the documents

Six snapshots:
  gfc_facts   the quotations of the chapter's sources with their page: the Financial Crisis Inquiry Report (2011);
              Gorton (2008) and Taylor (2007), papers of the Kansas City Fed's Jackson Hole symposia; Gorton and
              Metrick (2009), Yale ICF Working Paper 09-14; two chapters of the report of Iceland's Special
              Investigation Commission in English and its English page; the Federal Reserve's results of the
              Supervisory Capital Assessment Program (7 May 2009); Bernanke's speeches of 13 May 2008, 21 August 2009
              and 3 January 2010 and his testimony of 2 September 2010; the Federal Reserve's press releases of 8 and
              13 October 2008; the G20's Pittsburgh statement; the Library of Congress's authority record of Paulson
  gfc_cp      the Federal Reserve Board's commercial paper release (the data download of the release, one zip), every
              Wednesday of 2006-2009: asset-backed and financial commercial paper outstanding, not seasonally adjusted
  gfc_rates   the Board's H.15 (the data download of the release, one zip), every business day of 2006-2009: the
              3-month eurodollar deposit rate and the 3-month Treasury bill rate (secondary market)
  gfc_fed     the Board's H.4.1 (the data download of the release, one zip), every Wednesday of 2007-2010: the Federal
              Reserve's total assets and the 21 lines of assets the chapter sorts into its seven groups
  gfc_home    Shiller's workbook Fig3-1.xls, 1990-01 to 2012-12: his real home price index, monthly
  gfc_us      the BEA's national accounts (NipaDataQ.txt and SeriesRegister.txt), 2005Q1-2011Q4: real GDP (A191RX)

Chapter 64 also reads rows of other snapshots (Sprague, Bagehot and the Federal Reserve Act in goldstandard_facts and
other _facts snapshots, Rockoff in smith_facts, the records of Bernanke, Taylor and Backstrom, the Board's website policy
in latamdebt_facts); the scripts named in their .json fetch and check them.

The .json of gfc_facts lists every document with a URL and the SHA-256 of the copy read; the data snapshots list theirs
under "documents". This script fetches each into the cache with verify_web_quotes.fetch (documents only; no program that
comes with a download is run; no macro of a workbook is run: pandas reads its cells). A PDF whose hash differs stops the
run. A web page, an authority record, a BEA file, a zip of the Board's data download or Shiller's workbook (DATED: they
carry the day's scripts, data revisions and monthly updates) is reported and the run goes on: the quotations are checked
by data/fetch/verify_web_quotes.py, and the data snapshots are rebuilt from the documents and compared. Without --write a
difference stops the run. Then:

1. each quotation of a PDF is found on the one PDF page its juan column gives (pdftotext with and without -layout, the
   source's "charmap" applied, normalized as verify_web_quotes does), and no row quotes an e-mail address;
2. data/fetch/verify_web_quotes.py checks every quotation against the whole document, and checks/check_ch64.py runs last.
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

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from verify_web_quotes import fetch, normalize, remap  # noqa: E402

ROOT = HERE.parents[1]
SNAP = ROOT / "data" / "snapshots"
FETCH = "data/fetch/gfc64.py"
DATED = ("html", "json", "csv", "zip", "xls")
FACTS, CP, RATES, FED, HOMES, US = "gfc_facts", "gfc_cp", "gfc_rates", "gfc_fed", "gfc_home", "gfc_us"
# The Board's data download: (snapshot, document key, member of the zip, (series, column) ..., first and last date)
CP_SERIES = (("DTBSPCKA_N.WW", "abcp"), ("DTBSPCKF_N.WW", "financial"))
RATE_SERIES = (("RILSPDEPM03_N.B", "eurodollar"), ("RIFSGFSM03_N.B", "tbill"))
FED_SERIES = (
    ("RESPPMA_N.WW", "total"),
    ("RESPPALGUO_N.WW", "treasury"), ("RESPPALGAO_N.WW", "agency"), ("RESPPALGASMO_N.WW", "mbs"),
    ("RESPPALT_N.WW", "taf"), ("RESPPALDP_N.WW", "primary"), ("RESPPALDQ_N.WW", "secondary"),
    ("RESPPALDS_N.WW", "seasonal"),
    ("H0.RESPPALDD_N.WW", "pdcf"), ("H0.RESPPALDF_N.WW", "amlf"), ("H0.RESPPAACH_N.WW", "cpff"),
    ("H0.RESPPAAMMIH_N.WW", "mmiff"), ("H0.RESPPALDT_N.WW", "talf"), ("H0.RESPPAATALH_N.WW", "talf_llc"),
    ("RESPPAAML1H_N.WW", "ml1"), ("RESPPAAML2H_N.WW", "ml2"), ("RESPPAAML3H_N.WW", "ml3"),
    ("H0.RESPPALDG_N.WW", "aig"), ("H0.RESPPAAAAAI_N.WW", "aia_alico"),
    ("RESH4SCS_N.WW", "swaps"),
    ("RESPPALGTR_N.WW", "repo"), ("RESPPALDC_N.WW", "other_credit"),
)
DDP = {CP: ("cp_64", "CP_data.xml", CP_SERIES, "2006-01-01", "2009-12-31"),
       RATES: ("h15_62", "H15_data.xml", RATE_SERIES, "2006-01-01", "2009-12-31"),
       FED: ("h41_64", "H41_data.xml", FED_SERIES, "2007-01-01", "2010-12-31")}
# The missing-value codes of the releases (OBS_STATUS ND: no data that day; NA: the line had ended)
MISSING = {"-9999", "-999999"}
FIRST_H, LAST_H = 1990, 2012
BEA_CODE, BEA_LABEL, BEA_METRIC, BEA_LINE = "A191RX", "Gross domestic product", "Chained Dollars", "T10106:1"
FIRST_Q, LAST_Q = 2005, 2011


def meta(name: str) -> dict:
    return json.loads((SNAP / f"{name}.json").read_text(encoding="utf-8"))


def documents() -> dict[str, dict]:
    """Every document of the six snapshots: key -> url, format, sha256."""
    out: dict[str, dict] = {}
    for name, field in ((FACTS, "sources"), (CP, "documents"), (RATES, "documents"), (FED, "documents"),
                        (HOMES, "documents"), (US, "documents")):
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


def ddp(name: str, path: Path) -> str:
    """date and one column per series: every observation of the window as the XML prints it, empty where the release
    has no value (its missing-value code). Each series must keep its short description (see 'definitions' in the
    snapshot's .json) and every one of its observations must be read; the series of one snapshot share their dates."""
    _, member, series, first, last = DDP[name]
    with zipfile.ZipFile(path) as z:
        xml = z.read(member).decode("utf-8")
    defs = meta(name)["definitions"]
    cols: dict[str, dict[str, str]] = {}
    for code, col in series:
        m = re.search(r'<kf:Series [^>]*SERIES_NAME="' + re.escape(code) + r'"[^>]*>(.*?)</kf:Series>', xml, re.S)
        assert m, code
        body = m.group(1)
        short = re.search(r"Short Description</common:AnnotationType>\s*<common:AnnotationText>([^<]*)<", body)
        assert short and short.group(1) == defs[code], (code, short and short.group(1))
        obs = re.findall(r'<frb:Obs OBS_STATUS="(\w+)" OBS_VALUE="([^"]+)" TIME_PERIOD="(\d{4}-\d\d-\d\d)" />', body)
        assert len(obs) == body.count("<frb:Obs"), f"an observation of {code} was not read"
        got = {}
        for status, value, day in obs:
            if first <= day <= last:
                if status == "A":
                    assert re.fullmatch(r"-?\d+(\.\d+)?", value) and value not in MISSING, (code, day, value)
                    got[day] = value
                else:
                    assert status in ("ND", "NA") and value in MISSING, (code, day, status, value)
                    got[day] = ""
        cols[col] = got
    days = sorted(next(iter(cols.values())))
    assert all(sorted(c) == days for c in cols.values()), f"{name}: the series do not share their dates"
    return table(["date", *(c for _, c in series)], [(d, *(cols[c][d] for _, c in series)) for d in days])


def homes(path: Path) -> str:
    """year, month, index: Shiller's real home price index (column 0, the date, year + (month - 0.5)/12; column 1, the
    index, 1890 = 100), every month of 1990-2012, the cells to ten significant figures."""
    sheet = pd.read_excel(path, sheet_name="Data", header=None)
    head = [" ".join(str(sheet.iloc[i, c]) for i in (3, 4, 5, 6)) for c in (0, 1)]
    assert head == ["nan nan nan Date", "Real Home Price Index"], head
    rows = []
    for t, v in zip(pd.to_numeric(sheet.iloc[7:, 0], errors="coerce"), pd.to_numeric(sheet.iloc[7:, 1], errors="coerce")):
        if pd.isna(t) or pd.isna(v):
            continue
        year = int(t)
        if not FIRST_H <= year <= LAST_H:
            continue
        month = round((t - year) * 12 + 0.5)
        assert 1 <= month <= 12 and abs(t - (year + (month - 0.5) / 12)) < 1e-6, t
        rows.append((year, month, f"{v:.10g}"))
    assert [(y, m) for y, m, _ in rows] == [(y, m) for y in range(FIRST_H, LAST_H + 1) for m in range(1, 13)]
    return table(["year", "month", "index"], rows)


def us(paths: dict[str, Path]) -> str:
    """date (the first day of the quarter), A191RX: real GDP, chained dollars, every quarter of 2005-2011, as the BEA's
    file prints it without the thousands separators. The register must still name the code as above."""
    with paths["bearg_62"].open(encoding="utf-8") as fh:
        register = {r["%SeriesCode"]: r for r in csv.DictReader(fh)}
    r = register[BEA_CODE]
    assert (r["SeriesLabel"], r["MetricName"], r["CalculationType"]) == (BEA_LABEL, BEA_METRIC, "Level"), r
    assert BEA_LINE in r["TableId:LineNo"].split("|"), r["TableId:LineNo"]
    got: dict[str, str] = {}
    with paths["beaq_62"].open(encoding="utf-8") as fh:
        rd = csv.reader(fh)
        assert next(rd) == ["%SeriesCode", "Period", "Value"]
        for code, period, value in rd:
            if code == BEA_CODE:
                assert period not in got, period
                got[period] = value
    rows = []
    for year in range(FIRST_Q, LAST_Q + 1):
        for q in range(1, 5):
            v = got[f"{year}Q{q}"]
            assert re.fullmatch(r"[\d,]+(\.\d+)?", v), (year, q, v)
            rows.append((f"{year}-{3 * q - 2:02d}-01", v.replace(",", "")))
    return table(["date", BEA_CODE], rows)


def page_text(path: Path, page: int, src: dict) -> str:
    """The text of one PDF page, read with and without -layout, the source's charmap applied."""
    runs = [subprocess.run(["pdftotext", "-enc", "UTF-8", "-f", str(page), "-l", str(page), *opt, str(path), "-"],
                           capture_output=True, text=True, check=True).stdout for opt in ([], ["-layout"])]
    return remap("\n\f\n".join(runs), src)


def pdf_page(juan: str) -> int | None:
    m = re.search(r"PDF p\. (\d+)", juan)
    return int(m.group(1)) if m else None


def facts(paths: dict[str, Path]) -> None:
    m = meta(FACTS)
    rows = list(csv.DictReader((SNAP / f"{FACTS}.csv").open(encoding="utf-8")))
    on_page = web = records = 0
    for r in rows:
        assert "@" not in r["quote"] + r["note"], r["id"]          # no e-mail address is quoted
        src = m["sources"][r["file"]]
        if src["format"] == "pdf":
            page = pdf_page(r["juan"])
            assert page, (r["id"], r["juan"])
            assert normalize(r["quote"]) in normalize(page_text(paths[r["file"]], page, src)), \
                f"{r['id']}: not on PDF p. {page} of {r['file']}"
            on_page += 1
        elif src["format"] == "json":
            assert r["juan"] == "authority record", (r["id"], r["juan"])
            records += 1
        else:
            assert src["format"] == "html" and r["juan"] == "web page", (r["id"], src["format"], r["juan"])
            web += 1
    print(f"ok {on_page} quotations on their PDF page, {web} on web pages and {records} in authority records "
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
    built = {name: ddp(name, paths[DDP[name][0]]) for name in DDP}
    built[HOMES] = homes(paths["shillerhp_62"])
    built[US] = us(paths)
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
    subprocess.run([sys.executable, str(ROOT / "checks" / "check_ch64.py")], check=True)


if __name__ == "__main__":
    main("--offline" in sys.argv[1:], "--write" in sys.argv[1:])
