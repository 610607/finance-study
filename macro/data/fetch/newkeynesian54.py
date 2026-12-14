"""The sources of Chapter 54: download them into the web cache, compare their hashes, check the quotations, check.

    python3 data/fetch/newkeynesian54.py              # download what is missing from WEB_CACHE, compare, then check
    python3 data/fetch/newkeynesian54.py --offline    # use the cache only

One snapshot, newkeynesian_facts: the quotations of the chapter's sources with their page: Akerlof's Prize Lecture
(2001); Ball, Mankiw and Romer (1988, Brookings); Taylor (1979, 1980) on his page at Stanford; King (2000) and Wolman
(1999) in the Federal Reserve Bank of Richmond's Economic Quarterly; the Royal Swedish Academy of Sciences' scientific
backgrounds for the prizes of 2006 and 2011; three papers of the Eurosystem's Inflation Persistence Network (ECB
Working Papers 524 and 535, Occasional Paper 46); Nakamura and Steinsson (2008) on Steinsson's page; Crossref records;
Library of Congress name authority records.

Chapter 54 also reads rows of rbc_facts (data/fetch/rbc53.py) and the row nbc_quote of credibility_facts
(data/fetch/credibility49.py); those scripts fetch and check them.

The .json lists every document with a URL and the SHA-256 of the copy read. This script fetches each into the cache
with verify_web_quotes.fetch (documents only; no program that comes with a download is run). A PDF whose hash differs
stops the run; an API or authority record (DATED: records are updated) is reported and the run goes on. Then:

1. each quotation of a PDF is found on the one PDF page its juan column gives (pdftotext with and without -layout,
   normalized as verify_web_quotes does);
2. Akerlof's lecture is a scan whose text layer spaces out the letters (format image): each of its quotations is
   found in the text layer of its PDF page once spaces and hyphens are removed from both;
3. Taylor (1980) has no usable text layer on the pages quoted (format image): its rows are counted, not checked;
4. the year of each Crossref row is the year the record gives as issued;
5. data/fetch/verify_web_quotes.py checks every quotation of a document with a text layer against the whole
   document, and checks/check_ch54.py runs last.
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
FETCH = "data/fetch/newkeynesian54.py"
FACTS = "newkeynesian_facts"
DATED = ("json",)
SQUEEZED = ("akerlof2001_54",)                      # format image, checked in the text layer without spaces


def meta() -> dict:
    m = json.loads((SNAP / f"{FACTS}.json").read_text(encoding="utf-8"))
    assert m["fetch"] == FETCH
    return m


def page_text(path: Path, page: int) -> str:
    """The text of one PDF page, read with and without -layout."""
    runs = [subprocess.run(["pdftotext", "-enc", "UTF-8", "-f", str(page), "-l", str(page), *opt, str(path), "-"],
                           capture_output=True, text=True, check=True).stdout for opt in ([], ["-layout"])]
    return "\n\f\n".join(runs)


def squeeze(s: str) -> str:
    return re.sub(r"[\s\-­]", "", s)


def pdf_page(juan: str) -> int | None:
    """The PDF page of a row: 'PDF p. N' or, where the printed page is the PDF page, 'p. N'."""
    m = re.search(r"PDF p\. (\d+)", juan) or re.fullmatch(r"p\. (\d+)", juan)
    return int(m.group(1)) if m else None


def main(offline: bool) -> None:
    m = meta()
    paths: dict[str, Path] = {}
    for key, src in sorted(m["sources"].items()):
        path, note = fetch(key, src, offline)
        if path is None:
            raise SystemExit(f"{key}: {note}")
        if note and src["format"] not in DATED:
            raise SystemExit(f"{key}: {note}")
        print(f"{'NOTE' if note else 'ok'} {key} {src['sha256'][:16]}{' ' + note if note else ''}")
        paths[key] = path
    rows = list(csv.DictReader((SNAP / f"{FACTS}.csv").open(encoding="utf-8")))
    on_page = squeezed = images = years = 0
    for r in rows:
        src = m["sources"][r["file"]]
        if src["format"] == "pdf":
            page = pdf_page(r["juan"])
            assert page, (r["id"], r["juan"])
            assert normalize(r["quote"]) in normalize(page_text(paths[r["file"]], page)), \
                f"{r['id']}: not on PDF p. {page} of {r['file']}"
            on_page += 1
        elif r["file"] in SQUEEZED:
            page = pdf_page(r["juan"])
            layer = squeeze(normalize(page_text(paths[r["file"]], page)))
            assert squeeze(normalize(r["quote"])) in layer, f"{r['id']}: not in the text layer of PDF p. {page}"
            squeezed += 1
        elif src["format"] == "image":
            assert "read from the page image" in r["juan"], r["id"]
            images += 1
        if r["file"].startswith("cr_"):
            rec = json.loads(paths[r["file"]].read_text(encoding="utf-8"))["message"]
            assert int(r["year"]) == rec["issued"]["date-parts"][0][0], (r["id"], rec["issued"])
            years += 1
    print(f"ok {on_page} quotations on their PDF page, {squeezed} in a scan's text layer without spaces, "
          f"{images} read from page images, {years} Crossref years")
    subprocess.run([sys.executable, str(HERE / "verify_web_quotes.py"), str(SNAP / f"{FACTS}.csv")]
                   + (["--offline"] if offline else []), check=True)
    subprocess.run([sys.executable, str(ROOT / "checks" / "check_ch54.py")], check=True)


if __name__ == "__main__":
    main("--offline" in sys.argv[1:])
