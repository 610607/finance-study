"""The sources of Chapter 63: download them into the web cache, compare their hashes, check the quotations, check.

    python3 data/fetch/minsky63.py              # download what is missing from WEB_CACHE, compare, then check
    python3 data/fetch/minsky63.py --offline    # use the cache only

One snapshot:
  minsky_facts    the quotations of the chapter's sources with their page: Minsky (1992), Levy Working Paper 74; Godley
                  (1999), Seven Unsustainable Processes (a scan) and its page on the Levy Institute's website; Godley
                  and Lavoie (2007), Levy Working Paper 494; Wray (1998), Levy Working Paper 252, and its page; Tymoigne
                  and Wray (2013), Levy Working Paper 778; Wray, Dantas, Fullwiler, Tcherneva and Kelton (2018), the
                  Levy Institute's report on a public service employment program; Galasso and Ravallion (2003), World
                  Bank Policy Research Working Paper 3165; the Clark Center's IGM survey on modern monetary theory (13
                  March 2019); Drumetz and Pfister (2021), Banque de France Working Paper 833; the hearing of 26 February
                  2019 (S. Hrg. 116-2, govinfo.gov); the Bank of Japan's summary of Kuroda's press conference of 25
                  April 2019; the Library of Congress's authority records of Godley, Powell and Kuroda

Chapter 63 also reads rows and series of other snapshots (the BEA's annual national accounts in bea_nipa_annual, the
Bank of Japan's flow of funds in boj_jgb_holders, the Ministry of Finance's yields in mof_jgb_curves, Modigliani in
budget_facts, Stock and Watson in moderation_facts, the records of Minsky, Keynes, Lerner and Modigliani in other
_facts snapshots); the scripts named in their .json fetch and check them.

The .json of minsky_facts lists every document with a URL and the SHA-256 of the copy read. This script fetches each
into the cache with verify_web_quotes.fetch (documents only; no program that comes with a download is run). A PDF whose
hash differs stops the run; a web page or an authority record (they carry the day's scripts and edits) is reported and
the run goes on, since data/fetch/verify_web_quotes.py checks the quotations against it. Then:

1. each quotation of a PDF is found on the one PDF page its juan column gives (pdftotext with and without -layout,
   normalized as verify_web_quotes does); Godley (1999), format "image", is a scan whose text layer runs its columns
   together and joins words: each of its quotations, typed with the printed spacing, is found on its PDF page in the
   text that pdftotext -raw extracts, spaces and hyphens removed from both; no row quotes an e-mail address;
2. data/fetch/verify_web_quotes.py checks every other quotation against the whole document, and checks/check_ch63.py
   runs last.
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
FETCH = "data/fetch/minsky63.py"
DATED = ("html", "json")
FACTS = "minsky_facts"


def meta(name: str) -> dict:
    return json.loads((SNAP / f"{name}.json").read_text(encoding="utf-8"))


def documents() -> dict[str, dict]:
    m = meta(FACTS)
    assert m["fetch"] == FETCH
    return dict(m["sources"])


def page_text(path: Path, page: int, opts: tuple[list[str], ...] = ([], ["-layout"])) -> str:
    """The text of one PDF page, read with each of the pdftotext options given."""
    runs = [subprocess.run(["pdftotext", "-enc", "UTF-8", "-f", str(page), "-l", str(page), *opt, str(path), "-"],
                           capture_output=True, text=True, check=True).stdout for opt in opts]
    return "\n\f\n".join(runs)


def squash(s: str) -> str:
    """normalize, then drop whitespace and hyphens (the scan's text layer joins words and splits them at line ends)."""
    return re.sub(r"[\s\-\u00ad]", "", normalize(s))


def pdf_page(juan: str) -> int | None:
    m = re.search(r"PDF p\. (\d+)", juan)
    return int(m.group(1)) if m else None


def facts(paths: dict[str, Path]) -> None:
    m = meta(FACTS)
    rows = list(csv.DictReader((SNAP / f"{FACTS}.csv").open(encoding="utf-8")))
    on_page = scanned = web = records = 0
    for r in rows:
        assert "@" not in r["quote"] + r["note"], r["id"]          # no e-mail address is quoted
        src = m["sources"][r["file"]]
        if src["format"] in ("pdf", "image"):
            page = pdf_page(r["juan"])
            assert page, (r["id"], r["juan"])
            if src["format"] == "pdf":
                assert normalize(r["quote"]) in normalize(page_text(paths[r["file"]], page)), \
                    f"{r['id']}: not on PDF p. {page} of {r['file']}"
                on_page += 1
            else:
                text = page_text(paths[r["file"]], page, ([], ["-layout"], ["-raw"]))
                assert squash(r["quote"]) in squash(text), f"{r['id']}: not on PDF p. {page} of {r['file']} (scan)"
                scanned += 1
        elif src["format"] == "json":
            assert r["juan"] == "authority record", (r["id"], r["juan"])
            records += 1
        else:
            assert src["format"] == "html" and r["juan"] == "web page", (r["id"], src["format"], r["juan"])
            web += 1
    print(f"ok {on_page} quotations on their PDF page, {scanned} on their page of the scan, {web} on web pages and "
          f"{records} in authority records (checked by verify_web_quotes)")


def main(offline: bool) -> None:
    paths: dict[str, Path] = {}
    for key, src in sorted(documents().items()):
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
    subprocess.run([sys.executable, str(ROOT / "checks" / "check_ch63.py")], check=True)


if __name__ == "__main__":
    main("--offline" in sys.argv[1:])
