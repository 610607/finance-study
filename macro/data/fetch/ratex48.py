"""The sources of Chapter 48: download them into the web cache, compare their hashes, rebuild the data snapshots, check.

    python3 data/fetch/ratex48.py              # download what is missing from WEB_CACHE, compare, then check
    python3 data/fetch/ratex48.py --offline    # use the cache only
    python3 data/fetch/ratex48.py --write      # also rewrite the two data snapshots from the documents

Three snapshots:
  ratex_facts      the quotations of the chapter's sources with their page: the Boston Fed's conference volume
                   "After the Phillips Curve" (Edgartown, June 1978: Morris, Lucas and Sargent with their reply,
                   B. M. Friedman, Solow); Muth (1961), Lucas (1973) and Fischer (1977) (text layers); Lucas (1976) and
                   Sargent and Wallace's working paper of 1974 (page images); Ball, Mankiw and Romer (BPEA 1988:1);
                   Ades, Kiguel and Liviatan (World Bank WPS 1087, text version); the Memorias of the Banco Central de
                   la Republica Argentina for 1978, 1980 and 1981 (page images); the Nobel press release of 1995 and
                   the Nobel terms; the licence of the World Development Indicators; the records of the persons named
                   (Library of Congress)
  ratex_lucas73    Lucas (1973), Tables 1 and 2: the eighteen countries' moments of 1952-67 and the estimates of
                   1953-67 (pi and lambda with their standard errors), read from the text layer of the AEA's copy
  ratex_wdi        World Development Indicators for Argentina 1970-1990: the GDP deflator (annual %), the official
                   exchange rate (LCU per US$, period average), GDP growth (annual %) and external debt stocks
                   (current US$)

The .json of ratex_facts lists every document with a URL and the SHA-256 of the copy read; the data snapshots list
theirs under "documents". This script fetches each into the cache with verify_web_quotes.fetch (documents only; no
program that comes with a download is run). A source of format "image" names a PDF whose pages were read by eye on
images rendered with pdftoppm and is not fetched here. A PDF or a text file whose hash differs stops the run. A web page,
an authority record or an API answer (DATED: they carry the day's scripts, record updates and data revisions) is
reported and the run goes on: the quotations are checked by data/fetch/verify_web_quotes.py, and the data snapshots are
rebuilt from the documents and compared. Without --write a difference stops the run. checks/check_ch48.py runs last.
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
from verify_web_quotes import fetch  # noqa: E402

ROOT = HERE.parents[1]
SNAP = ROOT / "data" / "snapshots"
FETCH = "data/fetch/ratex48.py"
DATED = ("html", "json")
DATA = ("ratex_lucas73", "ratex_wdi")
WDI = {"wdidefl_48": "NY.GDP.DEFL.KD.ZG", "wdifx_48": "PA.NUS.FCRF", "wdigdp_48": "NY.GDP.MKTP.KD.ZG",
       "wdidebt_48": "DT.DOD.DECT.CD"}


def documents() -> dict[str, dict]:
    """Every document of the three snapshots: key -> url, format, sha256."""
    out: dict[str, dict] = {}
    for name, field in (("ratex_facts", "sources"), *((d, "documents") for d in DATA)):
        meta = json.loads((SNAP / f"{name}.json").read_text(encoding="utf-8"))
        assert meta["fetch"] == FETCH, name
        for key, src in meta[field].items():
            if key in out:
                assert (out[key]["url"], out[key]["sha256"]) == (src["url"], src["sha256"]), key
            out[key] = src
    return out


def num(v) -> str:
    return "" if v is None else repr(float(v))


def meta(name: str) -> dict:
    return json.loads((SNAP / f"{name}.json").read_text(encoding="utf-8"))


def lucas73(path: Path) -> str:
    """Tables 1 and 2 of Lucas (1973) from the layout text of PDF pp. 6-7 (printed pp. 331-332)."""
    pages = subprocess.run(["pdftotext", "-enc", "UTF-8", "-layout", "-f", "6", "-l", "7", str(path), "-"],
                           capture_output=True, text=True, check=True).stdout
    flat = re.sub(r"\s+", " ", pages)
    for words in meta("ratex_lucas73")["definitions"]["titles"]:     # the titles of the two tables, as printed
        assert words in flat, words
    countries = meta("ratex_lucas73")["definitions"]["countries"]
    t1, t2 = pages.split("TABLE 2")
    rows1, rows2 = {}, {}
    for c in countries:
        m = re.search(rf"^\s*{re.escape(c)}\s+((?:\.\d+\s+){{4}}\.\d+)\s*$", t1, re.M)
        assert m, ("Table 1", c)
        rows1[c] = [float(x) for x in m.group(1).split()]
        m = re.search(rf"^\s*{re.escape(c)}\s+(-?\d?\.\d+)\s+(-?\d?\.\d+)[^\n]*\n\s*\((\s?\.\d+)\)\s+\((\s?\.\d+)\)", t2, re.M)
        assert m, ("Table 2", c)
        rows2[c] = [float(x.replace(" ", "")) for x in m.groups()]
    assert len(rows1) == len(rows2) == 18
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["country", "mean_dy", "mean_dp", "var_yc", "var_dp", "var_dx", "pi", "pi_se", "lambda", "lambda_se"])
    for c in countries:
        pi, lam, pi_se, lam_se = rows2[c]
        w.writerow([c, *[num(x) for x in rows1[c]], num(pi), num(pi_se), num(lam), num(lam_se)])
    return buf.getvalue()


def wdi(paths: dict[str, Path]) -> str:
    """indicator, countrycode, country, year, value: Argentina 1970-1990, the observations the API gives."""
    out = []
    for key, ind in WDI.items():
        head, rows = json.loads(paths[key].read_text(encoding="utf-8"))
        assert head["pages"] == 1, key
        for r in rows:
            assert r["indicator"]["id"] == ind, key
            assert r["indicator"]["value"] == meta("ratex_wdi")["definitions"][ind], key
            if r["value"] is None:
                continue
            out.append((ind, r["countryiso3code"], r["country"]["value"], int(r["date"]), num(r["value"])))
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["indicator", "countrycode", "country", "year", "value"])
    w.writerows(sorted(out, key=lambda t: (list(WDI.values()).index(t[0]), t[3])))
    return buf.getvalue()


def main(offline: bool, write: bool) -> None:
    paths: dict[str, Path] = {}
    for key, src in sorted(documents().items()):
        if src["format"] == "image":
            print(f"-- {key}: read on page images ({src['url']}), not fetched")
            continue
        path, note = fetch(key, src, offline)
        if path is None:
            raise SystemExit(f"{key}: {note}")
        if note and src["format"] not in DATED:
            raise SystemExit(f"{key}: {note}")
        print(f"{'NOTE' if note else 'ok'} {key} {src['sha256'][:16]}{' ' + note if note else ''}")
        paths[key] = path
    built = {"ratex_lucas73": lucas73(paths["lucas1973_48"]), "ratex_wdi": wdi(paths)}
    for name, text in built.items():
        out = SNAP / f"{name}.csv"
        if write:
            out.write_text(text, encoding="utf-8")
            print(f"wrote {out.relative_to(ROOT)} ({text.count(chr(10)) - 1} rows)")
        else:
            assert out.read_text(encoding="utf-8") == text, f"{name}.csv differs from the documents"
            print(f"ok {name}.csv matches the documents ({text.count(chr(10)) - 1} rows)")
    subprocess.run([sys.executable, str(HERE / "verify_web_quotes.py"), str(SNAP / "ratex_facts.csv")]
                   + (["--offline"] if offline else []), check=True)
    subprocess.run([sys.executable, str(ROOT / "checks" / "check_ch48.py")], check=True)


if __name__ == "__main__":
    main("--offline" in sys.argv[1:], "--write" in sys.argv[1:])
