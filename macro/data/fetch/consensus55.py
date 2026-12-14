"""The sources of Chapter 55: download them into the web cache, compare their hashes, rebuild the data snapshots, check.

    python3 data/fetch/consensus55.py              # download what is missing from WEB_CACHE, compare, then check
    python3 data/fetch/consensus55.py --offline    # use the cache only
    python3 data/fetch/consensus55.py --write      # also rewrite the two data snapshots from the documents

Three snapshots:
  consensus_facts  the quotations of the chapter's sources with their page: Taylor (1993) on his page at Stanford;
                   Woodford's manuscript of January 2001 on 'The Taylor Rule and Optimal Monetary Policy'; Clarida,
                   Gali and Gertler's working paper of April 1999 (UPF 356); Goodfriend and King's working paper of 1998
                   (Federal Reserve Bank of Richmond 98-5); Hammond's handbook on inflation targeting (Bank of England,
                   CCBS Handbook 29, 2012); Mishkin and Posen (1997) on the United Kingdom (Federal Reserve Bank of New
                   York); the Bank of England Quarterly Bulletin of August 1997; section 11 of the Bank of England Act
                   1998 (legislation.gov.uk); Spiegel's FRBSF Economic Letter 97-36; Orphanides (1997, FEDS 1998-03);
                   Perez Caldentey (2009) on Chile; the FOMC's statement of 25 January 2012; Crossref records; Library
                   of Congress name authority records
  consensus_us     the BEA's national accounts (NipaDataQ.txt and SeriesRegister.txt), 1983Q1-1992Q4: real GDP
                   (A191RX) and the implicit price deflator of GDP (A191RD); the Federal Reserve Board's H.15 (the data
                   download of the release, one zip): the monthly federal funds effective rate (RIFSPFF_N.M), the three
                   months of each quarter
  consensus_wdi    the World Bank's API: inflation, consumer prices (annual %), FP.CPI.TOTL.ZG, for Canada, Chile, the
                   United Kingdom, New Zealand and Sweden, 1985-2007

Chapter 55 also reads rows of other snapshots (the records of Friedman, Sargent, Taylor, Wicksell and Volcker, and the
documents cited for the terms of reuse); the scripts named in their .json fetch and check them.

The .json of consensus_facts lists every document with a URL and the SHA-256 of the copy read; the data snapshots list
theirs under "documents". This script fetches each into the cache with verify_web_quotes.fetch (documents only; no
program that comes with a download is run). A PDF whose hash differs stops the run. A web page, an API or authority
record, a BEA file or the H.15 zip (DATED: they carry the day's scripts, record updates and data revisions; the H.15
file is regenerated with each release) is reported and the run goes on: the quotations are checked by
data/fetch/verify_web_quotes.py, and the data snapshots are rebuilt from the documents and compared. Without --write a
difference stops the run. Then:

1. each quotation of a PDF (format pdf) is found on the one PDF page its juan column gives (pdftotext with and without
   -layout, normalized as verify_web_quotes does);
2. the 27 countries of Hammond's Table A (row ha_table) are the first column of the table on its PDF page;
3. Clarida, Gali and Gertler, Goodfriend and King, and Orphanides are format image: their text layers drop the
   ligatures ff, fi, fl and ffi, and the first two are typeset in fonts that map every character three code points up
   (the layer is decoded with chr(ord(c) - 3) for code points 36-126). Each of their rows with a PDF page is found in
   the text of that page once spaces, hyphens, control characters and the letters of the ligatures are removed from
   both. Rows whose juan says 'read from the page image' (equations and a table) are counted, not checked;
4. the year of each Crossref row is the year the record gives as issued;
5. data/fetch/verify_web_quotes.py checks every quotation of a document with a text layer against the whole
   document, and checks/check_ch55.py runs last.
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
from verify_web_quotes import fetch, normalize  # noqa: E402

ROOT = HERE.parents[1]
SNAP = ROOT / "data" / "snapshots"
FETCH = "data/fetch/consensus55.py"
DATED = ("html", "json", "csv", "zip")
FACTS, US, WDI = "consensus_facts", "consensus_us", "consensus_wdi"
SHIFTED = ("cgg1999_55", "gk1998_55")               # fonts three code points up
LIGATURES = ("cgg1999_55", "gk1998_55", "orph1998_55")
# (BEA series code, its label, metric and one table:line in SeriesRegister.txt)
SERIES = (("A191RX", "Gross domestic product", "Chained Dollars", "T10106:1"),
          ("A191RD", "Gross domestic product", "Chained Dollar IPDs", "T10109:1"))
FIRST_Q, LAST_Q = 1983, 1992
H15_KEY, H15_MEMBER, H15_SERIES = "h15_55", "H15_data.xml", "RIFSPFF_N.M"
WDI_KEY, WDI_IND = "wdicpi_55", "FP.CPI.TOTL.ZG"
WDI_COUNTRIES = ("CAN", "CHL", "GBR", "NZL", "SWE")
WDI_YEARS = range(1985, 2008)
WDI_TOTAL = 115                                     # 5 countries x 23 years


def meta(name: str) -> dict:
    return json.loads((SNAP / f"{name}.json").read_text(encoding="utf-8"))


def documents() -> dict[str, dict]:
    """Every document of the three snapshots: key -> url, format, sha256."""
    out: dict[str, dict] = {}
    for name, field in ((FACTS, "sources"), (US, "documents"), (WDI, "documents")):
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


def us(paths: dict[str, Path]) -> str:
    """date (the first day of the quarter), A191RX, A191RD, ff_m1, ff_m2, ff_m3: every quarter from 1983Q1 to 1992Q4,
    the BEA's values as its file prints them without the thousands separators, the federal funds rate of the three
    months of the quarter as the H.15 XML prints it. The register must still name each BEA code as above, and the
    H.15 series must keep its short description."""
    with paths["bearg_55"].open(encoding="utf-8") as fh:
        register = {r["%SeriesCode"]: r for r in csv.DictReader(fh)}
    for code, label, metric, line in SERIES:
        r = register[code]
        assert (r["SeriesLabel"], r["MetricName"], r["CalculationType"]) == (label, metric, "Level"), (code, r)
        assert line in r["TableId:LineNo"].split("|"), (code, r["TableId:LineNo"])
    codes = {s[0] for s in SERIES}
    cols: dict[str, dict[str, str]] = {c: {} for c in codes}
    with paths["beaq_55"].open(encoding="utf-8") as fh:
        rd = csv.reader(fh)
        assert next(rd) == ["%SeriesCode", "Period", "Value"]
        for code, period, value in rd:
            if code in codes:
                assert period not in cols[code], (code, period)
                cols[code][period] = value
    with zipfile.ZipFile(paths[H15_KEY]) as z:
        xml = z.read(H15_MEMBER).decode("utf-8")
    m = re.search(r'<kf:Series [^>]*SERIES_NAME="' + re.escape(H15_SERIES) + r'"[^>]*>(.*?)</kf:Series>', xml, re.S)
    assert m, H15_SERIES
    body = m.group(1)
    short = re.search(r"Short Description</common:AnnotationType>\s*<common:AnnotationText>([^<]*)<", body)
    assert short and short.group(1) == meta(US)["definitions"][H15_SERIES], short and short.group(1)
    obs = re.findall(r'<frb:Obs OBS_STATUS="A" OBS_VALUE="([^"]+)" TIME_PERIOD="(\d{4})-(\d{2})-\d{2}" />', body)
    assert len(obs) == body.count("<frb:Obs"), "an observation of the federal funds rate was not read"
    ff = {(int(y), int(mo)): v for v, y, mo in obs}
    rows = []
    for year in range(FIRST_Q, LAST_Q + 1):
        for q in range(1, 5):
            vals = []
            for code, *_ in SERIES:
                v = cols[code][f"{year}Q{q}"]
                assert re.fullmatch(r"-?[\d,]+(\.\d+)?", v), (code, year, q, v)
                vals.append(v.replace(",", ""))
            months = [ff[(year, 3 * q - 2 + k)] for k in range(3)]
            assert all(re.fullmatch(r"\d+\.\d\d", v) for v in months), (year, q, months)
            rows.append((f"{year}-{3 * q - 2:02d}-01", *vals, *months))
    return table(["date", *(s[0] for s in SERIES), "ff_m1", "ff_m2", "ff_m3"], rows)


def wdi(path: Path) -> str:
    """indicator, countrycode, country, year, value: the observations of the API answer that are not empty."""
    defn = meta(WDI)["definitions"][WDI_IND]
    head, rows = json.loads(path.read_text(encoding="utf-8"))
    assert head["pages"] == 1 and int(head["total"]) == WDI_TOTAL == len(rows), head
    out = []
    for r in rows:
        assert r["indicator"]["id"] == WDI_IND and r["indicator"]["value"] == defn, r["indicator"]
        assert r["countryiso3code"] in WDI_COUNTRIES and int(r["date"]) in WDI_YEARS, r
        if r["value"] is not None:
            out.append((WDI_IND, r["countryiso3code"], r["country"]["value"], int(r["date"]), repr(float(r["value"]))))
    return table(["indicator", "countrycode", "country", "year", "value"], sorted(out, key=lambda t: (t[1], t[3])))


def page_text(path: Path, page: int, shifted: bool) -> str:
    """The text of one PDF page, read with and without -layout (decoded first if its fonts are shifted)."""
    runs = [subprocess.run(["pdftotext", "-enc", "UTF-8", "-f", str(page), "-l", str(page), *opt, str(path), "-"],
                           capture_output=True, text=True, check=True).stdout for opt in ([], ["-layout"])]
    text = "\n\f\n".join(runs)
    if shifted:
        text = "".join(chr(ord(c) - 3) if 36 <= ord(c) <= 126 else c for c in text)
    return text


def unlig(s: str) -> str:
    """A text without the letters of the ligatures, spaces, hyphens and control characters."""
    s = re.sub(r"ffi|ffl|ff|fi|fl", "", normalize(s))
    return re.sub(r"[\s\-­!\x00-\x1f]", "", s)


def pdf_page(juan: str) -> int | None:
    m = re.search(r"PDF p\. (\d+)", juan) or re.fullmatch(r"p\. (\d+)", juan)
    return int(m.group(1)) if m else None


def table_a(path: Path, row: dict) -> None:
    """The countries of Hammond's Table A: the first column of the table on the row's PDF page (pdftotext -layout),
    the names the row's note lists, and 27 of them."""
    page = pdf_page(row["juan"])
    text = subprocess.run(["pdftotext", "-enc", "UTF-8", "-layout", "-f", str(page), "-l", str(page), str(path), "-"],
                          capture_output=True, text=True, check=True).stdout
    found = [m.group(1) for m in re.finditer(r"^([A-Z][A-Za-z ]+?) {2,}(?:G and CB|G|CB)\b", text, re.MULTILINE)]
    listed = row["note"].split("(TABLE_A): ")[1].split(", ")
    assert found == listed and len(found) == 27, (found, listed)


def facts(paths: dict[str, Path]) -> None:
    m = meta(FACTS)
    rows = list(csv.DictReader((SNAP / f"{FACTS}.csv").open(encoding="utf-8")))
    table_a(paths["hammond2012_55"], next(r for r in rows if r["id"] == "ha_table"))
    on_page = ligs = images = years = 0
    for r in rows:
        assert "@" not in r["quote"] + r["note"], r["id"]          # no e-mail address is quoted
        src = m["sources"][r["file"]]
        if "read from the page image" in r["juan"]:
            assert src["format"] == "image", r["id"]
            images += 1
        elif src["format"] == "pdf":
            page = pdf_page(r["juan"])
            assert page, (r["id"], r["juan"])
            assert normalize(r["quote"]) in normalize(page_text(paths[r["file"]], page, False)), \
                f"{r['id']}: not on PDF p. {page} of {r['file']}"
            on_page += 1
        elif r["file"] in LIGATURES:
            page = pdf_page(r["juan"])
            assert page, (r["id"], r["juan"])
            layer = unlig(normalize(page_text(paths[r["file"]], page, r["file"] in SHIFTED)))
            assert unlig(r["quote"]) in layer, f"{r['id']}: not in the text layer of PDF p. {page} of {r['file']}"
            ligs += 1
        if r["file"].startswith("cr_"):
            rec = json.loads(paths[r["file"]].read_text(encoding="utf-8"))["message"]
            assert int(r["year"]) == rec["issued"]["date-parts"][0][0], (r["id"], rec["issued"])
            years += 1
    print(f"ok {on_page} quotations on their PDF page, {ligs} in a text layer without ligatures, "
          f"{images} read from page images, {years} Crossref years")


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
    built = {US: us(paths), WDI: wdi(paths[WDI_KEY])}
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
    subprocess.run([sys.executable, str(ROOT / "checks" / "check_ch55.py")], check=True)


if __name__ == "__main__":
    main("--offline" in sys.argv[1:], "--write" in sys.argv[1:])
