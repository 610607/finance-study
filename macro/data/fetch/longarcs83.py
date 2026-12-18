"""The sources of Chapter 83: download them into the web cache, compare their hashes, rebuild the CPI snapshot, check.

    python3 data/fetch/longarcs83.py              # download what is missing from WEB_CACHE, compare, then check
    python3 data/fetch/longarcs83.py --offline    # use the cache only
    python3 data/fetch/longarcs83.py --write      # also rewrite longarcs83_cpi from INDEC's file

Two snapshots:
  longarcs83_facts  the quotations of the chapter's sources with their page: Taylor (2018), Campante and Glaeser (2018)
                    and Glaeser, Di Tella and Llach (2018), Latin American Economic Review 27 (CC BY 4.0); the pages of
                    Argentina's Ministry of Economy (17 January 2025) and Ministry of Deregulation (14 April 2025) on
                    argentina.gob.ar (CC BY 4.0); the Central Bank of Argentina's statistics page; INDEC's dissemination
                    policy (2018). Five rows give values of the Central Bank's workbook com3500.xls (the wholesale
                    reference exchange rate of Communication A 3500) without a quotation: the Bank reserves all rights,
                    so no series of it is kept, and this script reads the five values from the workbook.
  longarcs83_cpi    INDEC's national consumer price index (December 2016 = 100) with its monthly and twelve-month
                    changes as INDEC publishes them, December 2016 to November 2026 (serie_ipc_divisiones.csv, the
                    rows of the general level for the region 'Nacional').

The chapter also reads maddison2023_longarcs (data/fetch/maddison2023_longarcs83.py). Each document is fetched into the
cache with verify_web_quotes.fetch. A PDF whose hash differs stops the run; the web pages, the workbook and the CSV
(DATED) are reported and the run goes on: the quotations of the pages are checked by verify_web_quotes.py, the five
exchange rates are read from the workbook, and the CPI snapshot is rebuilt from the CSV and compared (a difference
stops the run unless --write). Then each quotation of a PDF is found on the one PDF page its juan column gives, and
checks/check_ch83.py runs last.
"""
from __future__ import annotations

import csv
import io
import json
import re
import subprocess
import sys
from pathlib import Path

import xlrd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from verify_web_quotes import fetch, normalize  # noqa: E402

ROOT = HERE.parents[1]
SNAP = ROOT / "data" / "snapshots"
FETCH = "data/fetch/longarcs83.py"
DATED = ("html", "xls", "csv")
FACTS, CPI = "longarcs83_facts", "longarcs83_cpi"
CPI_KEY, BCRA_KEY = "indec_csv83", "bcra3500_83"
CPI_HEAD = ["Codigo", "Descripcion", "Clasificador", "Periodo", "Indice_IPC", "v_m_IPC", "v_i_a_IPC", "Region"]
CPI_MONTHS = ("2016-12", "2026-11")
BCRA_SHEET = "TCR diario y TCNPM"


def meta(name: str) -> dict:
    return json.loads((SNAP / f"{name}.json").read_text(encoding="utf-8"))


def documents() -> dict[str, dict]:
    """Every document of the two snapshots: key -> url, format, sha256."""
    out: dict[str, dict] = {}
    for name, field in ((FACTS, "sources"), (CPI, "documents")):
        m = meta(name)
        assert m["fetch"] == FETCH, name
        for key, src in m[field].items():
            assert key not in out, key
            out[key] = src
    return out


def es(s: str) -> str:
    """INDEC's figures use a decimal comma and 'NA' for a missing change: '25,5' -> '25.5', 'NA' -> ''."""
    if s == "NA":
        return ""
    assert re.fullmatch(r"-?\d+(,\d+)?", s), s
    return s.replace(",", ".")


def cpi(path: Path, encoding: str) -> str:
    """month (YYYY-MM), index, mom, yoy: the national general level, as INDEC prints it (decimal comma made a point)."""
    lines = path.read_bytes().decode(encoding).replace("\r\n", "\n").splitlines()
    rows = list(csv.reader(lines, delimiter=";"))
    assert rows[0] == CPI_HEAD, rows[0]
    out = []
    for r in rows[1:]:
        if r[0] == "0" and r[7] == "Nacional":
            assert r[1] == "NIVEL GENERAL", r
            month = f"{r[3][:4]}-{r[3][4:]}"
            out.append((month, es(r[4]), es(r[5]), es(r[6])))
    months = [r[0] for r in out]
    assert months == sorted(set(months)) and (months[0], months[-1]) == CPI_MONTHS, (months[0], months[-1])
    assert len(months) == 120 and out[0][1] == "100"
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["month", "index", "mom", "yoy"])
    w.writerows(out)
    return buf.getvalue()


def bcra(path: Path) -> None:
    """The five rows of the workbook: each value equal to the workbook's on the day the juan column names."""
    s = xlrd.open_workbook(str(path)).sheet_by_name(BCRA_SHEET)
    days = {}
    for r in range(s.nrows):
        v = s.cell_value(r, 2)
        if isinstance(v, float) and v > 30000:
            days[xlrd.xldate_as_datetime(v, 0).date().isoformat()] = s.cell_value(r, 3)
    assert min(days) == "2002-03-04" and max(days) == "2026-12-17", (min(days), max(days))
    rows = [r for r in csv.DictReader((SNAP / f"{FACTS}.csv").open(encoding="utf-8")) if r["file"] == BCRA_KEY]
    for r in rows:
        day = re.search(r"row of (\d{4}-\d{2}-\d{2})", r["juan"]).group(1)
        assert not r["quote"] and float(r["value"]) == days[day], (r["id"], r["value"], days.get(day))
    print(f"ok {len(rows)} exchange rates read from {BCRA_KEY} ({len(days)} days, {min(days)} to {max(days)})")


def page_text(path: Path, page: int) -> str:
    """The text of one PDF page, read with and without -layout."""
    runs = [subprocess.run(["pdftotext", "-enc", "UTF-8", "-f", str(page), "-l", str(page), *opt, str(path), "-"],
                           capture_output=True, text=True, check=True).stdout for opt in ([], ["-layout"])]
    return "\n\f\n".join(runs)


def facts(paths: dict[str, Path]) -> None:
    m = meta(FACTS)
    rows = list(csv.DictReader((SNAP / f"{FACTS}.csv").open(encoding="utf-8")))
    on_page = web = values = 0
    cache: dict[tuple[str, int], str] = {}
    for r in rows:
        assert "@" not in r["quote"] + r["note"], r["id"]          # no e-mail address is quoted
        src, key = m["sources"][r["file"]], r["file"]
        if src["format"] == "pdf":
            p = re.search(r"PDF p\. (\d+)", r["juan"])
            assert p, (r["id"], r["juan"])
            k = (key, int(p.group(1)))
            if k not in cache:
                cache[k] = page_text(paths[key], k[1])
            assert normalize(r["quote"]) in normalize(cache[k]), f"{r['id']}: not on PDF p. {k[1]} of {key}"
            on_page += 1
        elif src["format"] == "xls":
            values += 1
        else:
            assert src["format"] == "html" and r["juan"] == "web page", (r["id"], r["juan"])
            web += 1
    print(f"ok {on_page} quotations on their PDF page, {web} on a web page (checked by verify_web_quotes), "
          f"{values} values of a workbook")


def main(offline: bool, write: bool) -> None:
    paths: dict[str, Path] = {}
    docs = documents()
    for key, src in sorted(docs.items()):
        path, note = fetch(key, src, offline)
        if path is None:
            raise SystemExit(f"{key}: {note}")
        if note and src["format"] not in DATED:
            raise SystemExit(f"{key}: {note}")
        print(f"{'NOTE' if note else 'ok'} {key} {src['sha256'][:16]}{' ' + note if note else ''}")
        paths[key] = path
    text = cpi(paths[CPI_KEY], docs[CPI_KEY]["encoding"])
    out = SNAP / f"{CPI}.csv"
    if write:
        out.write_text(text, encoding="utf-8")
        print(f"wrote {out.relative_to(ROOT)} ({text.count(chr(10)) - 1} rows)")
    else:
        assert out.read_text(encoding="utf-8") == text, f"{CPI}.csv differs from INDEC's file"
        print(f"ok {CPI}.csv matches INDEC's file ({text.count(chr(10)) - 1} rows)")
    bcra(paths[BCRA_KEY])
    facts(paths)
    subprocess.run([sys.executable, str(HERE / "verify_web_quotes.py"), str(SNAP / f"{FACTS}.csv")]
                   + (["--offline"] if offline else []), check=True)
    subprocess.run([sys.executable, str(ROOT / "checks" / "check_ch83.py")], check=True)


if __name__ == "__main__":
    main("--offline" in sys.argv[1:], "--write" in sys.argv[1:])
