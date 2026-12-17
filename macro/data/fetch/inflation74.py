"""The sources of Chapter 74: download them into the web cache, compare their hashes, check.

    python3 data/fetch/inflation74.py              # download what is missing from WEB_CACHE, compare, then check
    python3 data/fetch/inflation74.py --offline    # use the cache only

One snapshot, inflation21_facts: the quotations of the chapter's sources with their page. The FOMC statements of 16
September 2020, 28 April, 3 November and 15 December 2021 and 16 March 2022; the Summaries of Economic Projections of
March and December 2021; the transcript of Jerome Powell's press conference of 15 December 2021; Powell's Jackson Hole
speeches of 27 August 2021 and 22 August 2025; the ECB's monetary policy statement and press conference of 16 December
2021, its decisions of 21 July 2022 and its strategy release of 30 June 2025; the executive summary of the Banco
Central do Brasil's Inflation Report of March 2021; four press releases on interest rates of the Central Bank of the
Republic of Turkiye and its list of governors; three pages of China's National Bureau of Statistics on October 2021;
Bernanke and Blanchard (Hutchins Center WP 86, June 2023); Benigno and Eggertsson (version of 29 October 2025);
Eggertsson and Kohn (Hutchins Center WP 87, August 2023); the Library of Congress's record of Christine Lagarde.

The .json of inflation21_facts lists every document with a URL and the SHA-256 of the copy read. This script fetches
each into the cache with verify_web_quotes.fetch (curl's user agent, as each source names). A PDF whose hash differs
stops the run; a web page or a record (DATED) is reported and the run goes on, its quotations being checked by
data/fetch/verify_web_quotes.py. Then:

1. each quotation of a PDF is found on the one PDF page its juan column gives (pdftotext with and without -layout,
   normalized as verify_web_quotes does);
2. data/fetch/verify_web_quotes.py checks every quotation against the whole document, and checks/check_ch74.py runs
   last.

The data series of the chapter (inflation21_series: the BIS, Eurostat and the BEA) are fetched by
data/fetch/inflation21_series.py, which asks for a folder to download into; stagnation_us by
data/fetch/stagnation70.py (Chapter 70) and oil_pinksheet by data/fetch/oil47.py (Chapter 47).
"""
from __future__ import annotations

import csv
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
FETCH = "data/fetch/inflation74.py"
DATED = ("html", "json")
FACTS = "inflation21_facts"


def meta() -> dict:
    m = json.loads((SNAP / f"{FACTS}.json").read_text(encoding="utf-8"))
    assert m["fetch"] == FETCH
    return m


def page_text(path: Path, page: int) -> str:
    """The text of one PDF page, read with and without -layout."""
    runs = [subprocess.run(["pdftotext", "-enc", "UTF-8", "-f", str(page), "-l", str(page), *opt, str(path), "-"],
                           capture_output=True, text=True, check=True).stdout for opt in ([], ["-layout"])]
    return "\n\f\n".join(runs)


def facts(paths: dict[str, Path]) -> None:
    m = meta()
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


def main(offline: bool) -> None:
    paths: dict[str, Path] = {}
    for key, src in sorted(meta()["sources"].items()):
        path, note = fetch(key, src, offline)
        if path is None:
            raise SystemExit(f"{key}: {note}")
        if note and src["format"] not in DATED:
            raise SystemExit(f"{key}: {note}")
        print(f"{'NOTE' if note else 'ok'} {key} {src['sha256'][:16]}{' ' + note if note else ''}")
        paths[key] = path
    facts(paths)
    subprocess.run([sys.executable, str(HERE / "verify_web_quotes.py"), str(SNAP / f"{FACTS}.csv")]
                   + (["--offline"] if offline else []), check=True)
    subprocess.run([sys.executable, str(ROOT / "checks" / "check_ch74.py")], check=True)


if __name__ == "__main__":
    main("--offline" in sys.argv[1:])
