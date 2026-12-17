"""The sources of Chapter 77: download them into the web cache, compare their hashes, check each quotation.

    python3 data/fetch/digitalmoney77.py              # download what is missing from WEB_CACHE, compare, then check
    python3 data/fetch/digitalmoney77.py --offline    # use the cache only

One snapshot:
  digitalmoney77_facts  the quotations of the chapter's sources with their page: the Federal Reserve's Financial
                        Stability Reports of November 2021 to November 2026 (eleven issues) and the joint statement of
                        the Treasury, the Federal Reserve and the FDIC of 12 March 2023; the BIS Annual Economic
                        Reports 2018, 2022 and 2025 (the chapters on cryptocurrencies, the future monetary system and
                        the next-generation monetary system), BIS Bulletin no 69 and BIS Papers no 159; Nakamoto's
                        white paper; the GENIUS Act (Public Law 119-27); Executive Order 14178; the Treasury's
                        statement of 18 July 2025, Bessent's remarks of 12 November 2025 and his biography page;
                        Lane's speech of 20 March 2025 and his curriculum vitae; the ECB's progress report on the
                        digital euro (2 December 2026), its FAQ and its technical annex on financial stability; the
                        People's Bank of China's white paper on the e-CNY (2021) and its China Financial Stability
                        Report 2026; El Salvador's Ley Bitcoin as reformed in 2025, its regulation, the FIDEBITCOIN law
                        and the reform of 2025, and two releases of its central bank on remittances; the Central Bank
                        of Nigeria's paper on the eNaira; the Library of Congress's record of Nayib Bukele

Each document is fetched into the cache with verify_web_quotes.fetch. A PDF whose hash differs stops the run. The web
pages and the record (DATED) are reported and the run goes on: their quotations are checked by
data/fetch/verify_web_quotes.py. Then each quotation of a PDF is found on the one PDF page its juan column gives
(pdftotext with and without -layout, and each half of the page for a PDF set in two columns, normalized as
verify_web_quotes does); verify_web_quotes checks every quotation against the whole document, and checks/check_ch77.py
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
from verify_web_quotes import column_opts, fetch, normalize  # noqa: E402

ROOT = HERE.parents[1]
SNAP = ROOT / "data" / "snapshots"
FETCH = "data/fetch/digitalmoney77.py"
DATED = ("html", "json")
FACTS = "digitalmoney77_facts"


def meta() -> dict:
    return json.loads((SNAP / f"{FACTS}.json").read_text(encoding="utf-8"))


def page_text(path: Path, page: int, columns: list[int] | None) -> str:
    """The text of one PDF page, read with and without -layout (and each half of a page set in two columns)."""
    runs = [subprocess.run(["pdftotext", "-enc", "UTF-8", "-f", str(page), "-l", str(page), *opt, str(path), "-"],
                           capture_output=True, text=True, check=True).stdout for opt in column_opts(columns)]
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
                cache[k] = normalize(page_text(paths[key], k[1], src.get("columns")))
            assert normalize(r["quote"]) in cache[k], f"{r['id']}: not on PDF p. {k[1]} of {key}"
            on_page += 1
        else:
            assert src["format"] in DATED and r["juan"] in ("web page", "authority record"), (r["id"], r["juan"])
            other += 1
    print(f"ok {on_page} quotations on their PDF page, {other} on a web page or in a record "
          f"(checked by verify_web_quotes)")


def main(offline: bool) -> None:
    m = meta()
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
    subprocess.run([sys.executable, str(ROOT / "checks" / "check_ch77.py")], check=True)


if __name__ == "__main__":
    main("--offline" in sys.argv[1:])
