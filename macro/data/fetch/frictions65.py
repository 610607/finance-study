"""The sources of Chapter 65: download them into the web cache, compare their hashes, rebuild the data snapshot, check.

    python3 data/fetch/frictions65.py              # download what is missing from WEB_CACHE, compare, then check
    python3 data/fetch/frictions65.py --offline    # use the cache only
    python3 data/fetch/frictions65.py --write      # also rewrite frictions_gap.csv from the BIS's responses

Two snapshots:
  frictions_facts  the quotations of the chapter's sources with their page: Bernanke's speech of 15 June 2007; Gertler
                   and Kiyotaki (February 2010); Iacoviello (AER 2005); Trichet's address of 18 November 2010;
                   Christiano, Motto and Rostagno (ECB WP 1192, 2010); the press release of the Basel Committee's Group
                   of Governors and Heads of Supervision of 12 September 2010; the Committee's guidance on the
                   countercyclical capital buffer (December 2010); Borio (BIS WP 128, 2003); Stein's speech of 7
                   February 2013; Yellen's of 2 July 2014; Svensson (draft of 6 September 2016); the BIS Annual Report
                   2016, chapter IV; Edge and Meisenzahl (FEDS 2011-37); Drehmann and Tsatsaronis (BIS Quarterly
                   Review, March 2014); Saurina (Estabilidad Financiera 17, 2009); Jiménez, Ongena, Peydró and Saurina
                   (UPF WP 1315, August 2015); the Federal Reserve Board's stress-test release of 24 June 2026; the
                   Library of Congress's authority record of Trichet
  frictions_gap    the BIS's credit-to-GDP gaps (dataset WS_CREDIT_GAP, SDMX API v2, CSV), Spain and the United States,
                   credit to the private non-financial sector from all sectors, quarterly: the ratio to GDP (CG_DTYPE
                   A), its one-sided HP trend (B) and the gap (C), every quarter the BIS publishes

Chapter 65 also reads the records of Bernanke and Yellen (depressionus_facts, newkeynesian_facts) and the Board's
website policy (latamdebt_facts); the scripts named in their .json fetch and check them.

The .json of frictions_facts lists every document with a URL and the SHA-256 of the copy read; frictions_gap.json lists
the six responses of the BIS under "documents". This script fetches each into the cache with verify_web_quotes.fetch. A
PDF whose hash differs stops the run. A web page, an authority record or a response of the BIS (DATED: the BIS revises
its statistics and appends a quarter at each release) is reported and the run goes on: the quotations are checked by
data/fetch/verify_web_quotes.py, and frictions_gap is rebuilt from the responses and compared (without --write a
difference stops the run). Then:

1. each quotation of a PDF is found on the one PDF page its juan column gives (pdftotext with and without -layout, the
   source's "charmap" applied, normalized as verify_web_quotes does), and no row quotes an e-mail address;
2. data/fetch/verify_web_quotes.py checks every quotation against the whole document, and checks/check_ch65.py runs last.

BIS terms (https://data.bis.org/help/legal): "The use of the statistics is unrestricted, provided that ... the BIS must
be cited ... as the source" and a translation must say that it is not an official BIS translation.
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
from verify_web_quotes import fetch, normalize, remap  # noqa: E402

ROOT = HERE.parents[1]
SNAP = ROOT / "data" / "snapshots"
FETCH = "data/fetch/frictions65.py"
DATED = ("html", "json", "csv")
FACTS, GAP = "frictions_facts", "frictions_gap"
COUNTRIES = ("ES", "US")
KINDS = (("A", "ratio"), ("B", "trend"), ("C", "gap"))
# the columns of a response of WS_CREDIT_GAP that name its series, with the values this snapshot asks for
KEY_COLS = {"FREQ": "Q", "TC_BORROWERS": "P", "TC_LENDERS": "A", "UNIT_MEASURE": "770"}


def meta(name: str) -> dict:
    return json.loads((SNAP / f"{name}.json").read_text(encoding="utf-8"))


def documents() -> dict[str, dict]:
    out: dict[str, dict] = {}
    for name, field in ((FACTS, "sources"), (GAP, "documents")):
        m = meta(name)
        assert m["fetch"] == FETCH, name
        for key, src in m[field].items():
            assert key not in out, key
            out[key] = src
    return out


def gap_key(country: str, kind: str) -> str:
    return f"bisgap_{country.lower()}_{kind.lower()}_65"


def gap(paths: dict[str, Path]) -> str:
    """country, quarter, ratio, trend, gap: every quarter of each country's ratio, the trend and the gap where the BIS
    publishes them (the gap starts ten years after the ratio), the values as the responses print them."""
    rows = []
    for c in COUNTRIES:
        series: dict[str, dict[str, str]] = {}
        for kind, col in KINDS:
            with paths[gap_key(c, kind)].open(encoding="utf-8") as fh:
                got: dict[str, str] = {}
                for r in csv.DictReader(fh):
                    assert r["BORROWERS_CTY"] == c and r["CG_DTYPE"] == kind, (c, kind, r["BORROWERS_CTY"])
                    assert all(r[k] == v for k, v in KEY_COLS.items()), (c, kind, {k: r[k] for k in KEY_COLS})
                    assert re.fullmatch(r"\d{4}-Q[1-4]", r["TIME_PERIOD"]) and r["TIME_PERIOD"] not in got
                    assert re.fullmatch(r"-?\d+(\.\d+)?", r["OBS_VALUE"]), (c, kind, r["TIME_PERIOD"], r["OBS_VALUE"])
                    got[r["TIME_PERIOD"]] = r["OBS_VALUE"]
            series[col] = got
        quarters = sorted(series["ratio"])
        assert sorted(series["trend"]) == sorted(series["gap"]), c
        assert set(series["gap"]) <= set(quarters) and sorted(series["gap"]) == quarters[-len(series["gap"]):], c
        for q in quarters:
            if q in series["gap"]:
                # the gap is the ratio less the trend, to the BIS's four decimals
                g = float(series["ratio"][q]) - float(series["trend"][q])
                assert abs(g - float(series["gap"][q])) < 2e-4, (c, q, g, series["gap"][q])
            rows.append((c, q, series["ratio"][q], series["trend"].get(q, ""), series["gap"].get(q, "")))
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["country", "quarter", "ratio", "trend", "gap"])
    w.writerows(rows)
    return buf.getvalue()


def page_text(path: Path, page: int, src: dict) -> str:
    runs = [subprocess.run(["pdftotext", "-enc", "UTF-8", "-f", str(page), "-l", str(page), *opt, str(path), "-"],
                           capture_output=True, text=True, check=True).stdout for opt in ([], ["-layout"])]
    return remap("\n\f\n".join(runs), src)


def facts(paths: dict[str, Path]) -> None:
    m = meta(FACTS)
    rows = list(csv.DictReader((SNAP / f"{FACTS}.csv").open(encoding="utf-8")))
    on_page = web = records = 0
    for r in rows:
        assert "@" not in r["quote"] + r["note"], r["id"]          # no e-mail address is quoted
        src = m["sources"][r["file"]]
        if src["format"] == "pdf":
            page = re.search(r"PDF p\. (\d+)", r["juan"])
            assert page, (r["id"], r["juan"])
            assert normalize(r["quote"]) in normalize(page_text(paths[r["file"]], int(page.group(1)), src)), \
                f"{r['id']}: not on PDF p. {page.group(1)} of {r['file']}"
            on_page += 1
        elif src["format"] == "json":
            assert r["juan"] == "authority record", (r["id"], r["juan"])
            records += 1
        else:
            assert src["format"] == "html" and r["juan"] == "web page", (r["id"], src["format"], r["juan"])
            web += 1
    print(f"ok {on_page} quotations on their PDF page, {web} on web pages and {records} in authority records "
          f"(checked by verify_web_quotes)")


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
    text = gap(paths)
    out = SNAP / f"{GAP}.csv"
    if write:
        out.write_text(text, encoding="utf-8")
        print(f"wrote {out.relative_to(ROOT)} ({text.count(chr(10)) - 1} rows)")
    else:
        assert out.read_text(encoding="utf-8") == text, f"{GAP}.csv differs from the responses"
        print(f"ok {GAP}.csv matches the responses ({text.count(chr(10)) - 1} rows)")
    facts(paths)
    subprocess.run([sys.executable, str(HERE / "verify_web_quotes.py"), str(SNAP / f"{FACTS}.csv")]
                   + (["--offline"] if offline else []), check=True)
    subprocess.run([sys.executable, str(ROOT / "checks" / "check_ch65.py")], check=True)


if __name__ == "__main__":
    main("--offline" in sys.argv[1:], "--write" in sys.argv[1:])
