"""The sources of Chapter 73: download them into the web cache, compare their hashes, check.

    python3 data/fetch/pandemic73.py              # download what is missing from WEB_CACHE, compare, then check
    python3 data/fetch/pandemic73.py --offline    # use the cache only

One snapshot, pandemic_facts: the quotations of the chapter's sources with their page. The transcripts of Jerome
Powell's press conference call of 15 March 2020 and press conference of 17 March 2021; the FOMC statement of 15 March
2020 and the Federal Reserve's release of 23 March 2020; the ECB's releases of 18 March, 4 June and 10 December 2020;
the Bundestag's report of its sitting of 13 March 2020 and its research service's note on short-time work of 6 May
2020; Public Law 116-136 (the CARES Act) and Public Law 117-2 (the American Rescue Plan Act of 2021); Guerrieri,
Lorenzoni, Straub and Werning (version of September 2021); Giupponi, Landais and Lapeyre (JEP, Spring 2022); Barrero,
Bloom and Davis (Brookings Papers, Summer 2020) with Katharine Abraham's comment and the general discussion; Coibion,
Gorodnichenko and Weber (IZA DP 13604); Blanchard's PIIE blog of 18 February 2021; the FRBSF Economic Letters 2021-27
and 2022-07; the BEA's table of the effects of the pandemic programmes on personal income (2021Q1 second, 27 May
2021; no printed page numbers, so its rows give the PDF page only); the Library of Congress's records of Olaf Scholz
and Hubertus Heil.

The .json of pandemic_facts lists every document with a URL and the SHA-256 of the copy read. This script fetches
each into the cache with verify_web_quotes.fetch (curl's user agent, as each source names). A PDF whose hash differs
stops the run; a web page or a record (DATED) is reported and the run goes on, its quotations being checked by
data/fetch/verify_web_quotes.py. Then:

1. each quotation of a PDF is found on the one PDF page its juan column gives (pdftotext with and without -layout,
   normalized as verify_web_quotes does);
2. data/fetch/verify_web_quotes.py checks every quotation against the whole document, and checks/check_ch73.py runs
   last.

The data series of the chapter (pandemic_series: the BEA, Eurostat, the Bundesagentur fuer Arbeit and the Treasury)
are fetched by data/fetch/pandemic_series.py; zlb_policy by data/fetch/zlb66.py (Chapter 66).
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
FETCH = "data/fetch/pandemic73.py"
DATED = ("html", "json")
FACTS = "pandemic_facts"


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
    subprocess.run([sys.executable, str(ROOT / "checks" / "check_ch73.py")], check=True)


if __name__ == "__main__":
    main("--offline" in sys.argv[1:])
