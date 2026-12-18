"""The sources of Appendix A (mathematical tools): download them into the web cache, compare their hashes, check.

    python3 data/fetch/appendixA.py              # download what is missing from WEB_CACHE, compare, then check
    python3 data/fetch/appendixA.py --offline    # use the cache only

One snapshot, appA_facts: the quotations of Cochrane's account of the Blanchard-Kahn solution method (The Fiscal Theory
of the Price Level, the author's shortened manuscript, p. 579; the copy Chapter 75 reads, under the same cache key) and
the bibliographic data of Blanchard and Kahn (1980) on the Econometric Society's page of the article.

Each document is fetched into the cache with verify_web_quotes.fetch. A PDF whose hash differs stops the run; the web
page is reported and the run goes on (its quotations are checked by data/fetch/verify_web_quotes.py). Each quotation of
the PDF is found on the one PDF page its juan column gives (pdftotext with and without -layout, normalized as
verify_web_quotes does), and checks/check_appA.py runs last.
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
FETCH = "data/fetch/appendixA.py"
FACTS = "appA_facts"


def meta() -> dict:
    return json.loads((SNAP / f"{FACTS}.json").read_text(encoding="utf-8"))


def page_text(path: Path, page: int) -> str:
    """The text of one PDF page, read with and without -layout."""
    runs = [subprocess.run(["pdftotext", "-enc", "UTF-8", "-f", str(page), "-l", str(page), *opt, str(path), "-"],
                           capture_output=True, text=True, check=True).stdout for opt in ([], ["-layout"])]
    return "\n\f\n".join(runs)


def facts(paths: dict[str, Path]) -> None:
    m = meta()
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


def main(offline: bool) -> None:
    m = meta()
    assert m["fetch"] == FETCH
    paths: dict[str, Path] = {}
    for key, src in sorted(m["sources"].items()):
        path, note = fetch(key, src, offline)
        if path is None:
            raise SystemExit(f"{key}: {note}")
        if note and src["format"] != "html":
            raise SystemExit(f"{key}: {note}")
        print(f"{'NOTE' if note else 'ok'} {key} {src['sha256'][:16]}{' ' + note if note else ''}")
        paths[key] = path
    facts(paths)
    subprocess.run([sys.executable, str(HERE / "verify_web_quotes.py"), str(SNAP / f"{FACTS}.csv")]
                   + (["--offline"] if offline else []), check=True)
    subprocess.run([sys.executable, str(ROOT / "checks" / "check_appA.py")], check=True)


if __name__ == "__main__":
    main("--offline" in sys.argv[1:])
