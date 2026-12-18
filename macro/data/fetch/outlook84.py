"""The sources of Chapter 84: download them into the web cache, compare their hashes, rebuild the data snapshot, check.

    python3 data/fetch/outlook84.py              # download what is missing from WEB_CACHE, compare, then check
    python3 data/fetch/outlook84.py --offline    # use the cache only
    python3 data/fetch/outlook84.py --write      # also rewrite the data snapshot from the two data files

Two snapshots:
  outlook84_facts  the quotations of the chapter's sources with their page: Bernanke's testimony of 28 March 2007 (the
                   Federal Reserve Board's page); Borio and Drehmann, BIS Quarterly Review, March 2009; Rose and
                   Spiegel, Federal Reserve Bank of San Francisco Working Paper 2009-17; Haldane and Turrell, Bank of
                   England Staff Working Paper 696 (2017); Giannone, Reichlin and Small, FEDS 2005-42; Maliar, Maliar
                   and Winant, Journal of Monetary Economics 122 (2021); the NGFS's high-level overview of its Phase V
                   scenarios (November 2024), its scenarios portal and its Phase V page with the notice to users; Kotz,
                   Levermann and Wenz in Nature (2024), their retraction note (2025) and the two Matters Arising
                   (Bearpark, Hogan and Hsiang; Schötz)
  outlook84_wpp    the United Nations' World Population Prospects 2024: China, India and Sub-Saharan Africa, the
                   population on 1 July and the total fertility rate of the medium variant (2023-2100) and of the
                   other variants of the standard files (2024-2100): the median and the 80 and 95 per cent bounds of
                   the probabilistic projection, the high and low variants and the constant-fertility variant

Each document is fetched into the cache with verify_web_quotes.fetch. A PDF whose hash differs stops the run. The web
pages and the two data files are reported and the run goes on: the quotations are checked by
data/fetch/verify_web_quotes.py, and the data snapshot is rebuilt from the data files and compared. Without --write a
difference stops the run. Then each quotation of a PDF is found on the one PDF page its juan column gives (pdftotext
with and without -layout, normalized as verify_web_quotes does), and checks/check_ch84.py runs last.
"""
from __future__ import annotations

import csv
import gzip
import io
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from verify_web_quotes import fetch, normalize  # noqa: E402

ROOT = HERE.parents[1]
SNAP = ROOT / "data" / "snapshots"
FETCH = "data/fetch/outlook84.py"
DATED = ("html", "csv.gz")
FACTS, WPP = "outlook84_facts", "outlook84_wpp"
MED_KEY, OV_KEY = "wppmed84", "wppov84"
# the locations as the files name them, in the order of the snapshot
LOCATIONS = ("China", "India", "Sub-Saharan Africa")
# the variants of the snapshot: the medium variant from its own file, the others from the file of the other variants
VARIANTS = ("Medium", "Median PI", "Lower 80 PI", "Upper 80 PI", "Lower 95 PI", "Upper 95 PI", "Low", "High",
            "Constant fertility")
YEARS = {"Medium": (2023, 2100)} | {v: (2024, 2100) for v in VARIANTS[1:]}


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


def reader(path: Path):
    """The rows of a gzipped WPP file (UTF-8 with a byte-order mark)."""
    with gzip.open(path, "rt", encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f)


def variants(path: Path, wanted: tuple[str, ...]) -> dict[tuple[str, str, int], tuple[str, str]]:
    """(location, variant, year) -> the population on 1 July (thousands) and the total fertility rate, as the file
    prints them, for the years of YEARS."""
    out = {}
    for r in reader(path):
        if r["Location"] not in LOCATIONS or r["Variant"] not in wanted:
            continue
        y = int(r["Time"])
        lo, hi = YEARS[r["Variant"]]
        if not lo <= y <= hi:
            continue
        k = (r["Location"], r["Variant"], y)
        assert k not in out, k
        for f in ("TPopulation1July", "TFR"):
            assert re.fullmatch(r"\d+(\.\d+)?", r[f]), (k, f, r[f])
        out[k] = (r["TPopulation1July"], r["TFR"])
    return out


def wpp(paths: dict[str, Path]) -> str:
    got = variants(paths[MED_KEY], VARIANTS[:1]) | variants(paths[OV_KEY], VARIANTS[1:])
    rows = []
    for loc in LOCATIONS:
        for v in VARIANTS:
            lo, hi = YEARS[v]
            for y in range(lo, hi + 1):
                rows.append((loc, v, y, *got.pop((loc, v, y))))
    assert not got, sorted(got)[:5]
    assert len(rows) == len(LOCATIONS) * (78 + 8 * 77)
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["location", "variant", "year", "pop", "tfr"])
    w.writerows(rows)
    return buf.getvalue()


def page_text(path: Path, page: int) -> str:
    """The text of one PDF page, read with and without -layout."""
    runs = [subprocess.run(["pdftotext", "-enc", "UTF-8", "-f", str(page), "-l", str(page), *opt, str(path), "-"],
                           capture_output=True, text=True, check=True).stdout for opt in ([], ["-layout"])]
    return "\n\f\n".join(runs)


def facts(paths: dict[str, Path]) -> None:
    m = meta(FACTS)
    rows = list(csv.DictReader((SNAP / f"{FACTS}.csv").open(encoding="utf-8")))
    on_page = web = 0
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
            assert src["format"] == "html" and r["juan"] == "web page", (r["id"], r["juan"])
            web += 1
    print(f"ok {on_page} quotations on their PDF page, {web} on a web page (checked by verify_web_quotes)")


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
    subprocess.run([sys.executable, str(ROOT / "checks" / "check_ch84.py")], check=True)


if __name__ == "__main__":
    main("--offline" in sys.argv[1:], "--write" in sys.argv[1:])
