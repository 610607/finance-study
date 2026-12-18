"""The sources of Chapter 80: download them into the web cache, compare their hashes, rebuild the data snapshot, check.

    python3 data/fetch/evidence80.py              # download what is missing from WEB_CACHE, compare, then check
    python3 data/fetch/evidence80.py --offline    # use the cache only
    python3 data/fetch/evidence80.py --write      # also rewrite the data snapshot from Table B-33

Two snapshots:
  evidence80_facts  the quotations of the chapter's sources with their page: the Royal Swedish Academy of Sciences'
                    press release of 10 October 2011 and its scientific background on the prize of 2011; Sims's Prize
                    Lecture of 8 December 2011; Romer and Romer (NBER Macroeconomics Annual 1989, a scan; American
                    Economic Review, September 2004); Ramey (Handbook of Macroeconomics, vol. 2A, 2016); Nakamura and
                    Steinsson's slides 'Identification in Macroeconomics' (February 2018); the prize committee's
                    scientific background of 11 October 2021; Reifschneider and Tulip (FEDS 2017-020); the Federal
                    Reserve's Summary of Economic Projections of 9 December 2026
  evidence80_unemp  the civilian unemployment rate of the United States, annual averages 1947-1999 (persons 16 years of
                    age and over): the last column of Table B-33 of the Economic Report of the President of 2000, read
                    from the -layout text

Each document is fetched into the cache with verify_web_quotes.fetch. A PDF whose hash differs stops the run. The web
pages are reported and the run goes on: their quotations are checked by data/fetch/verify_web_quotes.py, and the data
snapshot is rebuilt from the table and compared. Without --write a difference stops the run. Then each quotation of a
PDF is found on the one PDF page its juan column gives (pdftotext with and without -layout, normalized as
verify_web_quotes does). The scan of Romer and Romer (1989) is of format "image": its text layer runs the words
together, so each of its quotations is found on its page once spaces and hyphens are removed from both (verify_web_quotes
skips this format). verify_web_quotes checks every other quotation against the whole document, and checks/check_ch80.py
runs last.
"""
from __future__ import annotations

import csv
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
FETCH = "data/fetch/evidence80.py"
DATED = ("html",)
FACTS, UNEMP = "evidence80_facts", "evidence80_unemp"
ERP_KEY = "erpb33_80"
TITLE = "TABLE B–33.—Civilian population and labor force, 1929–99"
HEAD16 = "Thousands of persons 16 years of age and over"   # the heading of the rows from the second 1947
YEARS = range(1947, 2000)
WIDTH = 10                                   # the figures of a full annual row from 1940 on


def meta(name: str) -> dict:
    return json.loads((SNAP / f"{name}.json").read_text(encoding="utf-8"))


def documents() -> dict[str, dict]:
    """Every document of the two snapshots: key -> url, format, sha256."""
    out: dict[str, dict] = {}
    for name, field in ((FACTS, "sources"), (UNEMP, "documents")):
        m = meta(name)
        assert m["fetch"] == FETCH, name
        for key, src in m[field].items():
            assert key not in out, key
            out[key] = src
    return out


def unemployment(path: Path) -> str:
    """year, rate: the annual rows of persons 16 and over (from the second row of 1947), the last figure of each."""
    text = subprocess.run(["pdftotext", "-enc", "UTF-8", "-layout", str(path), "-"], capture_output=True, text=True,
                          check=True).stdout
    first = text.split("\f")[0]                                       # the annual rows; page 2 is monthly
    assert TITLE in first and first.count(HEAD16) == 1, "title or heading"
    block = first[first.index(HEAD16):]
    out: dict[int, str] = {}
    for line in block.splitlines():
        m = re.match(r"\s*(\d{4})(?: \d)? \.{5,}\s+(.*)$", line)          # a year, perhaps a footnote mark, dots
        if not m:
            continue
        year, figs = int(m.group(1)), m.group(2).split()
        if year not in YEARS:
            continue
        assert year not in out and len(figs) == WIDTH, (year, figs)
        assert re.fullmatch(r"\d+\.\d", figs[-1]), (year, figs[-1])
        out[year] = figs[-1]
    assert sorted(out) == list(YEARS), sorted(out)
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["year", "rate"])
    w.writerows((y, out[y]) for y in YEARS)
    return buf.getvalue()


def page_text(path: Path, page: int) -> str:
    """The text of one PDF page, read with and without -layout."""
    runs = [subprocess.run(["pdftotext", "-enc", "UTF-8", "-f", str(page), "-l", str(page), *opt, str(path), "-"],
                           capture_output=True, text=True, check=True).stdout for opt in ([], ["-layout"])]
    return "\n\f\n".join(runs)


def squash(s: str) -> str:
    """A text without spaces and hyphens (the scan's text layer runs the words together)."""
    return re.sub(r"[\s\-\u00ad]", "", normalize(s))


def facts(paths: dict[str, Path]) -> None:
    m = meta(FACTS)
    rows = list(csv.DictReader((SNAP / f"{FACTS}.csv").open(encoding="utf-8")))
    on_page = squashed = other = 0
    cache: dict[tuple[str, int], str] = {}
    for r in rows:
        assert "@" not in r["quote"] + r["note"], r["id"]          # no e-mail address is quoted
        src, key = m["sources"][r["file"]], r["file"]
        if src["format"] in ("pdf", "image"):
            p = re.search(r"PDF p\. (\d+)", r["juan"])
            assert p, (r["id"], r["juan"])
            k = (key, int(p.group(1)))
            if k not in cache:
                cache[k] = page_text(paths[key], k[1])
            if src["format"] == "image":
                assert squash(r["quote"]) in squash(cache[k]), f"{r['id']}: not on PDF p. {k[1]} of {key} without spaces"
                squashed += 1
            else:
                assert normalize(r["quote"]) in normalize(cache[k]), f"{r['id']}: not on PDF p. {k[1]} of {key}"
                on_page += 1
        else:
            assert src["format"] in DATED and r["juan"] == "web page", (r["id"], r["juan"])
            other += 1
    print(f"ok {on_page} quotations on their PDF page, {squashed} in a text layer without spaces, {other} on a web "
          f"page (checked by verify_web_quotes)")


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
    text = unemployment(paths[ERP_KEY])
    out = SNAP / f"{UNEMP}.csv"
    if write:
        out.write_text(text, encoding="utf-8")
        print(f"wrote {out.relative_to(ROOT)} ({text.count(chr(10)) - 1} rows)")
    else:
        assert out.read_text(encoding="utf-8") == text, f"{UNEMP}.csv differs from Table B-33"
        print(f"ok {UNEMP}.csv matches Table B-33 ({text.count(chr(10)) - 1} rows)")
    facts(paths)
    subprocess.run([sys.executable, str(HERE / "verify_web_quotes.py"), str(SNAP / f"{FACTS}.csv")]
                   + (["--offline"] if offline else []), check=True)
    subprocess.run([sys.executable, str(ROOT / "checks" / "check_ch80.py")], check=True)


if __name__ == "__main__":
    main("--offline" in sys.argv[1:], "--write" in sys.argv[1:])
