"""The sources of Chapter 69: download them into the web cache, compare their hashes, rebuild the data snapshots, check.

    python3 data/fetch/eurocrisis69.py              # download what is missing from WEB_CACHE, compare, then check
    python3 data/fetch/eurocrisis69.py --offline    # use the cache only
    python3 data/fetch/eurocrisis69.py --write      # also rewrite the two data snapshots from the documents

Three snapshots:
  eurocrisis_facts   the quotations of the chapter's sources with their page: Mario Draghi's speech in London (26 July
                     2012); the European Central Bank's press releases (10 May 2010, 7 August 2011, 6 September 2012)
                     and the press conference of 6 September 2012; Shambaugh (2012) with the comments of Ricardo Reis
                     and Helene Rey and the general discussion; Lane (2013); the Commission's report on Greek
                     statistics (January 2010); the Commission staff's programmes for Ireland, Portugal, Greece (the
                     second) and Spain's financial sector; the Court of Justice's press release of 16 June 2015; the
                     Federal Constitutional Court's press releases of 7 February 2014 and 21 June 2016; the Five
                     Presidents' Report (22 June 2015) and its page; Eurostat's metadata of the convergence bond
                     yields; the Library of Congress's record of Mario Draghi
  eurocrisis_yields  Eurostat's EMU convergence criterion bond yields (irt_lt_mcby_m), monthly, Greece, Ireland,
                     Portugal, Spain, Italy and Germany, January 2007 to November 2026 (an empty cell where Eurostat
                     has no value)
  eurocrisis_ameco   AMECO's current account (UBCA), general government net lending (UBLG) and gross debt (UDGG), all
                     per cent of GDP, the unemployment rate (ZUTN) and the net lending of the total economy (UBLA, per
                     cent of GDP: the current account plus the capital account): Greece, Ireland, Portugal, Spain,
                     Italy, Germany and Japan, 2000-2025, from the archive Chapter 50 read (an empty cell where AMECO
                     has NA)

The .json of eurocrisis_facts lists every document with a URL and the SHA-256 of the copy read; the data snapshots
list theirs under "documents". This script fetches each into the cache with verify_web_quotes.fetch (documents only).
A PDF whose hash differs stops the run. The web pages, the record, the JSON-stat file and the archive (DATED) are
reported and the run goes on: the quotations are checked by data/fetch/verify_web_quotes.py, and the data snapshots
are rebuilt from the documents and compared. Without --write a difference stops the run. Then each quotation of a PDF
is found on the one PDF page its juan column gives (pdftotext with and without -layout, normalized as
verify_web_quotes does); data/fetch/verify_web_quotes.py checks every quotation against the whole document, and
checks/check_ch69.py runs last.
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
FETCH = "data/fetch/eurocrisis69.py"
DATED = ("html", "json", "zip")
FACTS, YIELDS, AMECO = "eurocrisis_facts", "eurocrisis_yields", "eurocrisis_ameco"
YIELDS_KEY, AMECO_KEY = "esyields_69", "ameco_50"
# Eurostat's codes, in the order of the CSV's columns
GEO = ("EL", "IE", "PT", "ES", "IT", "DE")
MONTH0, MONTH1 = "2007-01", "2026-11"
# AMECO: column -> (file, code suffix, title, unit)
SERIES = {
    "ca": ("AMECO10.TXT", "1.0.310.0.UBCA", "Balance on current transactions with the rest of the world (National "
           "accounts)", "(Percentage of gross domestic product at current prices)"),
    "gov": ("AMECO16.TXT", "1.0.319.0.UBLG", "Net lending (+) or net borrowing (-): general government :- ESA 2010 "
            "(Including one-off proceeds relative to the allocation of mobile phone licences)",
            "(Percentage of GDP at current prices (excessive deficit procedure))"),
    "debt": ("AMECO18.TXT", "1.0.319.0.UDGG", "General government consolidated gross debt :- Excessive deficit "
             "procedure (based on ESA 2010)", "(Percentage of GDP at current prices (excessive deficit procedure))"),
    "unemployment": ("AMECO1.TXT", "1.0.0.0.ZUTN", "Unemployment rate: total :- Member States: definition EUROSTAT",
                     "(Percentage of active population)"),
    "nation": ("AMECO10.TXT", "1.0.310.0.UBLA", "Net lending (+) or net borrowing (-): total economy",
               "(Percentage of gross domestic product at current prices)"),
}
COUNTRIES = {"GRC": "Greece", "IRL": "Ireland", "PRT": "Portugal", "ESP": "Spain", "ITA": "Italy", "DEU": "Germany",
             "JPN": "Japan"}
YEAR0, YEAR1 = 2000, 2025


def meta(name: str) -> dict:
    return json.loads((SNAP / f"{name}.json").read_text(encoding="utf-8"))


def documents() -> dict[str, dict]:
    """Every document of the three snapshots: key -> url, format, sha256."""
    out: dict[str, dict] = {}
    for name, field in ((FACTS, "sources"), (YIELDS, "documents"), (AMECO, "documents")):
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


def months() -> list[str]:
    y, m = map(int, MONTH0.split("-"))
    out = []
    while f"{y:04d}-{m:02d}" <= MONTH1:
        out.append(f"{y:04d}-{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def yields(path: Path) -> str:
    """month and the six countries' yields, from Eurostat's JSON-stat (the value of geo g at month t sits at
    index g * len(time) + t, the dimensions freq and int_rt having one category each)."""
    d = json.loads(path.read_text(encoding="utf-8"))
    assert d["id"] == ["freq", "int_rt", "geo", "time"] and d["size"][:2] == [1, 1], (d["id"], d["size"])
    assert d["extension"]["id"] == "IRT_LT_MCBY_M" and d["label"] == "EMU convergence criterion series - monthly data"
    assert list(d["dimension"]["int_rt"]["category"]["index"]) == ["MCBY"]
    geo, time = d["dimension"]["geo"]["category"]["index"], d["dimension"]["time"]["category"]["index"]
    assert set(geo) == set(GEO) and list(time) == months(), (sorted(geo), list(time)[:2], list(time)[-2:])
    T = len(time)
    rows = []
    for t, k in time.items():
        cells = []
        for g in GEO:
            v = d["value"].get(str(geo[g] * T + k))
            cells.append("" if v is None else repr(float(v)))
        rows.append((t, *cells))
    return table(["month", *[g.lower() for g in GEO]], rows)


def ameco(path: Path) -> str:
    """country, year and the four series of each country."""
    got: dict[tuple[str, str], dict[int, str]] = {}
    with zipfile.ZipFile(path) as z:
        for col, (name, suffix, title, unit) in SERIES.items():
            lines = z.read(name).decode("latin-1").splitlines()
            head = [h.strip() for h in lines[0].split(";")]
            assert head[:5] == ["CODE", "COUNTRY", "SUB-CHAPTER", "TITLE", "UNIT"], head[:5]
            for c, cname in COUNTRIES.items():
                rows = [ln.split(";") for ln in lines[1:] if ln.startswith(f"{c}.{suffix};")]
                assert len(rows) == 1, (c, suffix, len(rows))
                r = rows[0]
                assert r[1] == cname and r[3].strip() == title and r[4].strip() == unit, (c, suffix, r[1:5])
                vals = {int(h): v.strip() for h, v in zip(head[5:], r[5:]) if h}
                # AMECO writes NA where it has no value (Japan's net lending of 2025 in this vintage)
                got[(c, col)] = {y: "" if vals[y] == "NA" else repr(float(vals[y])) for y in range(YEAR0, YEAR1 + 1)}
    out = [(c, y, *[got[(c, col)][y] for col in SERIES]) for c in COUNTRIES for y in range(YEAR0, YEAR1 + 1)]
    return table(["country", "year", *SERIES], out)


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
    print(f"ok {on_page} quotations on their PDF page, {web} on a web page or the record (checked by "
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
    built = {YIELDS: yields(paths[YIELDS_KEY]), AMECO: ameco(paths[AMECO_KEY])}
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
    subprocess.run([sys.executable, str(ROOT / "checks" / "check_ch69.py")], check=True)


if __name__ == "__main__":
    main("--offline" in sys.argv[1:], "--write" in sys.argv[1:])
