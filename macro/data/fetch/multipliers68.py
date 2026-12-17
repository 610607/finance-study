"""The sources of Chapter 68: download them into the web cache, compare their hashes, rebuild the data snapshots, check.

    python3 data/fetch/multipliers68.py              # download what is missing from WEB_CACHE, compare, then check
    python3 data/fetch/multipliers68.py --offline    # use the cache only
    python3 data/fetch/multipliers68.py --write      # also rewrite the two data snapshots from the documents

Three snapshots:
  multipliers_facts  the quotations of the chapter's sources with their page: the Commission staff's programme for
                     Greece (May 2010) and Boussard, de Castro and Salto (2012); Reinhart and Rogoff (2010), their
                     responses (April 2013) and errata (May 2013); Herndon, Ash and Pollin (2013) and Ash and Pollin's
                     supplement; Christiano, Eichenbaum and Rebelo (2010); DeLong and Summers (2012) with the comments
                     and the discussion; Alesina and Ardagna (2010); Jorda and Taylor (2013); Romer and Romer (2010);
                     the Economic Report of the President 2014, chapter 3; the OBR's forecast evaluation reports of
                     2012, 2013, 2017 and 2026; the Library of Congress's record of Carmen M. Reinhart
  multipliers_hap    the country-years of Reinhart and Rogoff's postwar working spreadsheet (1946-2009) as Herndon,
                     Ash and Pollin published them (RR-processed.dta in their archive of 17 May 2013): country, year,
                     debt/GDP (per cent), real GDP growth (per cent), the rows with both
  multipliers_ameco  AMECO's Greece: real GDP (OVGD), general government gross debt (UDGG, per cent of GDP) and the
                     unemployment rate (ZUTN), 2000-2025, from the archive Chapter 50 read

The .json of multipliers_facts lists every document with a URL and the SHA-256 of the copy read; the data snapshots
list theirs under "documents". This script fetches each into the cache with verify_web_quotes.fetch (documents only;
no program that comes with a download is run: the R code in Herndon, Ash and Pollin's archive is not executed, its
processed data file is read with pandas). A PDF whose hash differs stops the run. The web page, the record and the
two archives (DATED) are reported and the run goes on: the quotations are checked by data/fetch/verify_web_quotes.py, and the data
snapshots are rebuilt from the documents and compared. Without --write a difference stops the run. Then each
quotation of a PDF is found on the one PDF page its juan column gives (pdftotext with and without -layout, the
source's charmap applied, normalized as verify_web_quotes does); data/fetch/verify_web_quotes.py checks every
quotation against the whole document, and checks/check_ch68.py runs last.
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
from verify_web_quotes import fetch, normalize, remap  # noqa: E402

ROOT = HERE.parents[1]
SNAP = ROOT / "data" / "snapshots"
FETCH = "data/fetch/multipliers68.py"
DATED = ("html", "json", "zip")
FACTS, HAP, AMECO = "multipliers_facts", "multipliers_hap", "multipliers_ameco"
HAP_KEY, HAP_FILE, HAP_CODE = "hapdata_68", "RR-processed.dta", "RR.R"
HAP_LICENCE = "## This code and the related data are open-source under the BSD 2-clause license."
HAP_AUTHORS = "## Michael Ash, Thomas Herndon, and Robert Pollin April-May 2013"
HAP_Y0, HAP_Y1 = 1946, 2009
AMECO_KEY = "ameco_50"
# code -> (file, title, unit)
SERIES = {
    "GRC.1.1.0.0.OVGD": ("AMECO6.TXT", "Gross domestic product at 2020 reference levels", "Mrd EURO-GRD"),
    "GRC.1.0.319.0.UDGG": ("AMECO18.TXT", "General government consolidated gross debt :- Excessive deficit procedure "
                           "(based on ESA 2010)", "(Percentage of GDP at current prices (excessive deficit procedure))"),
    "GRC.1.0.0.0.ZUTN": ("AMECO1.TXT", "Unemployment rate: total :- Member States: definition EUROSTAT",
                         "(Percentage of active population)"),
}
COLUMNS = {"GRC.1.1.0.0.OVGD": "rgdp", "GRC.1.0.319.0.UDGG": "debt", "GRC.1.0.0.0.ZUTN": "unemployment"}
YEAR0, YEAR1 = 2000, 2025


def meta(name: str) -> dict:
    return json.loads((SNAP / f"{name}.json").read_text(encoding="utf-8"))


def documents() -> dict[str, dict]:
    """Every document of the three snapshots: key -> url, format, sha256."""
    out: dict[str, dict] = {}
    for name, field in ((FACTS, "sources"), (HAP, "documents"), (AMECO, "documents")):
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


def hap(path: Path) -> str:
    """country, year, debtgdp, drgdp: every country-year of RR-processed.dta, 1946-2009, with both numbers."""
    import pandas as pd
    with zipfile.ZipFile(path) as z:
        code = z.read(HAP_CODE).decode("utf-8").splitlines()
        assert code[0].strip() == HAP_LICENCE and code[2].strip() == HAP_AUTHORS, code[:3]
        d = pd.read_stata(io.BytesIO(z.read(HAP_FILE)))
    d = d[["Country", "Year", "debtgdp", "dRGDP"]].dropna()
    rows = sorted((str(c), int(y), repr(float(b)), repr(float(g))) for c, y, b, g in d.itertuples(index=False))
    assert all(HAP_Y0 <= r[1] <= HAP_Y1 for r in rows)
    assert len({(r[0], r[1]) for r in rows}) == len(rows)
    assert len({r[0] for r in rows}) == 20, sorted({r[0] for r in rows})
    return table(["country", "year", "debtgdp", "drgdp"], rows)


def ameco(path: Path) -> str:
    """year, Greece's real GDP, debt ratio and unemployment rate."""
    got: dict[str, dict[int, str]] = {}
    with zipfile.ZipFile(path) as z:
        for code, (name, title, unit) in SERIES.items():
            lines = z.read(name).decode("latin-1").splitlines()
            head = [h.strip() for h in lines[0].split(";")]
            assert head[:5] == ["CODE", "COUNTRY", "SUB-CHAPTER", "TITLE", "UNIT"], head[:5]
            rows = [ln.split(";") for ln in lines[1:] if ln.startswith(code + ";")]
            assert len(rows) == 1, (code, len(rows))
            r = rows[0]
            assert r[1] == "Greece" and r[3].strip() == title and r[4].strip() == unit, (code, r[1:5])
            vals = {int(h): v.strip() for h, v in zip(head[5:], r[5:]) if h}
            got[code] = {y: repr(float(vals[y])) for y in range(YEAR0, YEAR1 + 1)}
    return table(["year", *COLUMNS.values()], [(y, *[got[c][y] for c in COLUMNS]) for y in range(YEAR0, YEAR1 + 1)])


def page_text(path: Path, page: int) -> str:
    """The text of one PDF page, read with and without -layout."""
    runs = [subprocess.run(["pdftotext", "-enc", "UTF-8", "-f", str(page), "-l", str(page), *opt, str(path), "-"],
                           capture_output=True, text=True, check=True).stdout for opt in ([], ["-layout"])]
    return "\n\f\n".join(runs)


def facts(paths: dict[str, Path]) -> None:
    m = meta(FACTS)
    rows = list(csv.DictReader((SNAP / f"{FACTS}.csv").open(encoding="utf-8")))
    on_page = web = 0
    for r in rows:
        assert "@" not in r["quote"] + r["note"], r["id"]          # no e-mail address is quoted
        src = m["sources"][r["file"]]
        if src["format"] == "pdf":
            p = re.search(r"PDF p\. (\d+)", r["juan"])
            assert p, (r["id"], r["juan"])
            text = normalize(remap(page_text(paths[r["file"]], int(p.group(1))), src))
            assert normalize(r["quote"]) in text, f"{r['id']}: not on PDF p. {p.group(1)} of {r['file']}"
            on_page += 1
        elif src["format"] == "json":
            assert r["juan"] == "MADS/RDF record", (r["id"], r["juan"])
            web += 1
        else:
            assert src["format"] == "html" and r["juan"] == "web page", (r["id"], r["juan"])
            web += 1
    print(f"ok {on_page} quotations on their PDF page, {web} on the web page or the record (checked by "
          f"verify_web_quotes)")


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
    built = {HAP: hap(paths[HAP_KEY]), AMECO: ameco(paths[AMECO_KEY])}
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
    subprocess.run([sys.executable, str(ROOT / "checks" / "check_ch68.py")], check=True)


if __name__ == "__main__":
    main("--offline" in sys.argv[1:], "--write" in sys.argv[1:])
