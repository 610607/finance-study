"""The sources of Chapter 79: download them into the web cache, compare their hashes, rebuild the data snapshot, check.

    python3 data/fetch/demography79.py              # download what is missing from WEB_CACHE, compare, then check
    python3 data/fetch/demography79.py --offline    # use the cache only
    python3 data/fetch/demography79.py --write      # also rewrite the data snapshot from the two data files

Two snapshots:
  demography79_facts  the quotations of the chapter's sources with their page: the National Bureau of Statistics'
                      release of 17 January 2023 on the population of 2022 and Wang Pingping's article of the next day;
                      Goodhart and Pradhan's BIS Working Paper 656 (2017, LSE Research Online's copy); Auclert,
                      Malmberg, Martenet and Rognlie's BFI Working Paper 2021-98; Mian, Straub and Sufi's Jackson Hole
                      paper (2021); the speeches of Shirakawa (30 May 2012) and Shirai (September 2012) at the Bank of
                      Japan's site, the Bank's page on its governors and Keio University's page on Shirai; Acemoglu's
                      'The Simple Macroeconomics of AI' (12 May 2024); Aghion and Bunel's note (June 2024); Byrne,
                      Fernald and Reinsdorf's FEDS paper 2016-017; Cook's speech of 28 September 2026; the Library of
                      Congress's records of Shirakawa and Shirai
  demography79_wpp    the United Nations' World Population Prospects 2024, medium variant: Japan, China, the Republic
                      of Korea, India and the World, 1950-2100: the population on 1 July, the population aged 0-14,
                      15-64 and 65 and over (the sums of the five-year age groups), the total fertility rate and the
                      life expectancy at birth

Each document is fetched into the cache with verify_web_quotes.fetch. A PDF whose hash differs stops the run. The web
pages, the records and the two data files are reported and the run goes on: the quotations are checked by
data/fetch/verify_web_quotes.py, and the data snapshot is rebuilt from the data files and compared. Without --write a
difference stops the run. Then each quotation of a PDF is found on the one PDF page its juan column gives (pdftotext
with and without -layout, normalized as verify_web_quotes does); verify_web_quotes checks every quotation against the
whole document, and checks/check_ch79.py runs last.
"""
from __future__ import annotations

import csv
import gzip
import io
import json
import re
import subprocess
import sys
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from verify_web_quotes import fetch, normalize  # noqa: E402

ROOT = HERE.parents[1]
SNAP = ROOT / "data" / "snapshots"
FETCH = "data/fetch/demography79.py"
DATED = ("html", "json", "csv.gz")
FACTS, WPP = "demography79_facts", "demography79_wpp"
DI_KEY, AGE_KEY = "wppdi79", "wppage79"
# the locations as the files name them, in the order of the snapshot
LOCATIONS = ("Japan", "China", "Republic of Korea", "India", "World")
YEARS = (1950, 2100)
AGES = tuple(range(0, 101, 5))                       # the starts of the age groups: 0-4, 5-9, ..., 95-99, 100+


def meta(name: str) -> dict:
    return json.loads((SNAP / f"{name}.json").read_text(encoding="utf-8"))


def documents() -> dict[str, dict]:
    """Every document of the two snapshots: key -> url, format, sha256."""
    out: dict[str, dict] = {}
    for name, field in ((FACTS, "sources"), (WPP, "documents")):
        m = meta(name)
        assert m["fetch"] == FETCH, name
        for key, src in m[field].items():
            assert key not in out, key
            out[key] = src
    return out


def table(header: list[str], rows: list[tuple]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(header)
    w.writerows(rows)
    return buf.getvalue()


def reader(path: Path):
    """The rows of a gzipped WPP file (UTF-8 with a byte-order mark)."""
    with gzip.open(path, "rt", encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f)


def indicators(path: Path) -> dict[tuple[str, int], tuple[str, str, str]]:
    """(location, year) -> the population on 1 July (thousands), the total fertility rate and the life expectancy at
    birth, as the file prints them."""
    out = {}
    for r in reader(path):
        if r["Location"] not in LOCATIONS or not r["TPopulation1July"]:     # the file has empty rows after 2100
            continue
        assert r["Variant"] == "Medium", r["Variant"]
        k = (r["Location"], int(r["Time"]))
        assert k not in out, k
        for f in ("TPopulation1July", "TFR", "LEx"):
            assert re.fullmatch(r"\d+(\.\d+)?", r[f]), (k, f, r[f])
        out[k] = (r["TPopulation1July"], r["TFR"], r["LEx"])
    return out


def ages(path: Path) -> dict[tuple[str, int], tuple[Decimal, Decimal, Decimal]]:
    """(location, year) -> the population aged 0-14, 15-64 and 65 and over (thousands): sums of the five-year groups."""
    groups: dict[tuple[str, int], dict[int, Decimal]] = defaultdict(dict)
    for r in reader(path):
        if r["Location"] not in LOCATIONS:
            continue
        assert r["Variant"] == "Medium", r["Variant"]
        k, a = (r["Location"], int(r["Time"])), int(r["AgeGrpStart"])
        assert a not in groups[k], (k, a)
        assert r["AgeGrp"] == (f"{a}-{a + 4}" if a < 100 else "100+"), (k, r["AgeGrp"])
        groups[k][a] = Decimal(r["PopTotal"])
    out = {}
    for k, g in groups.items():
        assert tuple(sorted(g)) == AGES, (k, sorted(g))
        out[k] = (sum(v for a, v in g.items() if a < 15), sum(v for a, v in g.items() if 15 <= a < 65),
                  sum(v for a, v in g.items() if a >= 65))
    return out


def wpp(paths: dict[str, Path]) -> str:
    di, ag = indicators(paths[DI_KEY]), ages(paths[AGE_KEY])
    rows = []
    for loc in LOCATIONS:
        for y in range(YEARS[0], YEARS[1] + 1):
            pop, tfr, lex = di[(loc, y)]
            young, working, old = ag[(loc, y)]
            assert abs(young + working + old - Decimal(pop)) < Decimal("0.01"), (loc, y)  # the groups add up
            rows.append((loc, y, pop, young, working, old, tfr, lex))
    assert len(rows) == len(LOCATIONS) * (YEARS[1] - YEARS[0] + 1)
    return table(["location", "year", "pop", "young", "working", "old", "tfr", "lex"], rows)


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
    text = wpp(paths)
    out = SNAP / f"{WPP}.csv"
    if write:
        out.write_text(text, encoding="utf-8")
        print(f"wrote {out.relative_to(ROOT)} ({text.count(chr(10)) - 1} rows)")
    else:
        assert out.read_text(encoding="utf-8") == text, f"{WPP}.csv differs from the data files"
        print(f"ok {WPP}.csv matches the data files ({text.count(chr(10)) - 1} rows)")
    facts(paths)
    subprocess.run([sys.executable, str(HERE / "verify_web_quotes.py"), str(SNAP / f"{FACTS}.csv")]
                   + (["--offline"] if offline else []), check=True)
    subprocess.run([sys.executable, str(ROOT / "checks" / "check_ch79.py")], check=True)


if __name__ == "__main__":
    main("--offline" in sys.argv[1:], "--write" in sys.argv[1:])
