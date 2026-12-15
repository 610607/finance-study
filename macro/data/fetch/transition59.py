"""The sources of Chapter 59: download them into the web cache, compare their hashes, rebuild the data snapshot, check.

    python3 data/fetch/transition59.py              # download what is missing from WEB_CACHE, compare, then check
    python3 data/fetch/transition59.py --offline    # use the cache only
    python3 data/fetch/transition59.py --write      # also rewrite transition_wdi.csv from the API's answer

Two snapshots:
  transition_facts  the quotations of the chapter's sources with their page: Lipton and Sachs (1990, Poland) and
                    Lipton and Sachs (1992, Russia) in the Brookings Papers (text layers that run words together: read
                    as from page images); Blanchard and Kremer (1997, the copy in Harvard's DASH repository); Roland
                    (2002, the author's version) and the title page and abstract of Lau, Qian and Roland (2000) on
                    Roland's page at Berkeley, with Crossref's record of the article; the World Bank's World Development
                    Report 1996; India's budget speech of 24 July 1991; the State Council's decisions of 15 and 25
                    December 1993 on the tax-sharing system and on the exchange rate (Chinese Wikisource); the records
                    of the persons named (Library of Congress, GND)
  transition_wdi    the World Bank's API: the official exchange rates of China and India (PA.NUS.FCRF), 1985-2000

Chapter 59 also reads maddison2023_transition (data/fetch/maddison2023_transition59.py), wb_inflation_annual (Chapter 1),
ratex_facts (Chapter 48), planned_facts (Chapter 43), latamdebt_facts (Chapter 51), labor_facts (Chapter 57) and
japanbubble_facts (Chapter 58).

The .json of transition_facts lists every document with a URL and the SHA-256 of the copy read; transition_wdi lists
its answer under "documents". This script fetches each into the cache with verify_web_quotes.fetch (documents only; no
program that comes with a download is run). The two scans of the Brookings Papers are of format "image": they are
fetched too, and each of their quotations is found in the text layer of its PDF page once spaces and hyphens are
removed. A PDF whose hash differs stops the run. A web page, an API answer, a Crossref or authority record or a
Wikisource revision (DATED) is reported and the run goes on: the quotations are checked by
data/fetch/verify_web_quotes.py, and the data snapshot is rebuilt from the answer and compared. Without --write a
difference stops the run. Then each quotation of a PDF is found on the one PDF page its juan column gives (pdftotext with
and without -layout, normalized as verify_web_quotes does), no quotation or note holds an e-mail address,
data/fetch/verify_web_quotes.py checks every quotation that is not "image" against the whole document, and
checks/check_ch59.py runs last.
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
FETCH = "data/fetch/transition59.py"
DATED = ("html", "json", "txt")
FACTS, WDI = "transition_facts", "transition_wdi"
WDI_KEY, WDI_IND = "wdifx_59", "PA.NUS.FCRF"
WDI_COUNTRIES, WDI_YEARS = ("CHN", "IND"), range(1985, 2001)


def meta(name: str) -> dict:
    return json.loads((SNAP / f"{name}.json").read_text(encoding="utf-8"))


def documents() -> dict[str, dict]:
    """Every document of the two snapshots: key -> url, format, sha256."""
    out: dict[str, dict] = {}
    for name, field in ((FACTS, "sources"), (WDI, "documents")):
        m = meta(name)
        assert m["fetch"] == FETCH, name
        for key, src in m[field].items():
            assert key not in out, key
            out[key] = src
    return out


def num(v) -> str:
    return repr(float(v))


def wdi(path: Path) -> str:
    """indicator, countrycode, country, year, value: China and India 1985-2000, the observations the API gives."""
    head, rows = json.loads(path.read_text(encoding="utf-8"))
    assert head["pages"] == 1 and head["sourceid"] == "2", head
    out = []
    for r in rows:
        assert r["indicator"]["id"] == WDI_IND, r["indicator"]
        assert r["indicator"]["value"] == meta(WDI)["definitions"][WDI_IND], r["indicator"]
        assert r["countryiso3code"] in WDI_COUNTRIES and int(r["date"]) in WDI_YEARS, r
        if r["value"] is not None:
            out.append((WDI_IND, r["countryiso3code"], r["country"]["value"], int(r["date"]), num(r["value"])))
    assert len(out) == len(WDI_COUNTRIES) * len(WDI_YEARS), len(out)
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["indicator", "countrycode", "country", "year", "value"])
    w.writerows(sorted(out, key=lambda t: (WDI_COUNTRIES.index(t[1]), t[3])))
    return buf.getvalue()


def page_text(path: Path, page: int) -> str:
    """The text of one PDF page, read with and without -layout."""
    runs = [subprocess.run(["pdftotext", "-enc", "UTF-8", "-f", str(page), "-l", str(page), *opt, str(path), "-"],
                           capture_output=True, text=True, check=True).stdout for opt in ([], ["-layout"])]
    return "\n\f\n".join(runs)


def squash(s: str) -> str:
    return re.sub(r"[\s\-­]", "", normalize(s))


def pdf_page(juan: str) -> int | None:
    m = re.search(r"PDF p\. (\d+)", juan)
    return int(m.group(1)) if m else None


def facts(paths: dict[str, Path]) -> None:
    m = meta(FACTS)
    rows = list(csv.DictReader((SNAP / f"{FACTS}.csv").open(encoding="utf-8")))
    on_page = squashed = by_eye = 0
    for r in rows:
        assert "@" not in r["quote"] + r["note"], r["id"]          # no e-mail address is quoted
        src = m["sources"][r["file"]]
        page = pdf_page(r["juan"])
        if src["format"] == "image":
            assert page, (r["id"], r["juan"])
            if "column headings" in src["version"]:              # read on the rendered image of the page
                by_eye += 1
                continue
            assert squash(r["quote"]) in squash(page_text(paths[r["file"]], page)), \
                f"{r['id']}: not in the text layer of PDF p. {page} of {r['file']} without spaces"
            squashed += 1
        elif src["format"] == "pdf":
            assert page, (r["id"], r["juan"])
            assert normalize(r["quote"]) in normalize(page_text(paths[r["file"]], page)), \
                f"{r['id']}: not on PDF p. {page} of {r['file']}"
            on_page += 1
    print(f"ok {on_page} quotations on their PDF page, {squashed} in a text layer without spaces, "
          f"{by_eye} read on a page image")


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
    text = wdi(paths[WDI_KEY])
    out = SNAP / f"{WDI}.csv"
    if write:
        out.write_text(text, encoding="utf-8")
        print(f"wrote {out.relative_to(ROOT)} ({text.count(chr(10)) - 1} rows)")
    else:
        assert out.read_text(encoding="utf-8") == text, f"{WDI}.csv differs from the answer"
        print(f"ok {WDI}.csv matches the answer ({text.count(chr(10)) - 1} rows)")
    facts(paths)
    subprocess.run([sys.executable, str(HERE / "verify_web_quotes.py"), str(SNAP / f"{FACTS}.csv")]
                   + (["--offline"] if offline else []), check=True)
    subprocess.run([sys.executable, str(ROOT / "checks" / "check_ch59.py")], check=True)


if __name__ == "__main__":
    main("--offline" in sys.argv[1:], "--write" in sys.argv[1:])
