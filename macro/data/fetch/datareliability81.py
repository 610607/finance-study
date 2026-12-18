"""The sources of Chapter 81: download them into the web cache, compare their hashes, check the quotations, check.

    python3 data/fetch/datareliability81.py              # download what is missing from WEB_CACHE, compare, then check
    python3 data/fetch/datareliability81.py --offline    # use the cache only

One snapshot:
  datareliability81_facts  the quotations of the chapter's sources with their page: Harrison's essay in the Hoover
                           Digest (2009 No. 1), his Warwick Economic Research Paper 662 (2003) and the postprint of his
                           article in the Journal of Comparative Economics (2011); Bolt and van Zanden (Maddison-Project
                           Working Paper WP-15, 2020); Bolt, Inklaar, de Jong and van Zanden (GGDC Research Memorandum
                           174, 2018); Martinez (Becker Friedman Institute Working Paper 2021-78); Fixler, de Francisco
                           and Schaaf (Survey of Current Business, August 2024); the European Commission's report on
                           Greek government deficit and debt statistics (8 January 2010); the announcement and the
                           interview of China's National Bureau of Statistics on the revision of 2023 GDP (27 December
                           2024); the Library of Congress's authority records of Gorbachev and Akhromeev

Each document is fetched into the cache with verify_web_quotes.fetch. A PDF whose hash differs stops the run. The web
pages and the records are reported and the run goes on: their quotations are checked by
data/fetch/verify_web_quotes.py. Each quotation of a PDF is found on the one PDF page its juan column gives (pdftotext
with and without -layout, normalized as verify_web_quotes does); verify_web_quotes checks every quotation against the
whole document, and checks/check_ch81.py runs last. The chapter has no data table: its figures (fig:dr_soviet,
fig:dr_greece) draw numbers of the rows.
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
FETCH = "data/fetch/datareliability81.py"
DATED = ("html", "json")
FACTS = "datareliability81_facts"


def meta(name: str) -> dict:
    return json.loads((SNAP / f"{name}.json").read_text(encoding="utf-8"))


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
                cache[k] = page_text(paths[key], k[1])
            assert normalize(r["quote"]) in normalize(cache[k]), f"{r['id']}: not on PDF p. {k[1]} of {key}"
            on_page += 1
        else:
            assert src["format"] in DATED and r["juan"] in ("web page", "authority record"), (r["id"], r["juan"])
            other += 1
    print(f"ok {on_page} quotations on their PDF page, {other} on a web page or in a record (checked by "
          f"verify_web_quotes)")


def main(offline: bool) -> None:
    m = meta(FACTS)
    assert m["fetch"] == FETCH
    paths: dict[str, Path] = {}
    for key, src in sorted(m["sources"].items()):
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
    subprocess.run([sys.executable, str(ROOT / "checks" / "check_ch81.py")], check=True)


if __name__ == "__main__":
    main("--offline" in sys.argv[1:])
