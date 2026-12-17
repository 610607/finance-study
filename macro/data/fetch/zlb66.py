"""The sources of Chapter 66: download them into the web cache, compare their hashes, rebuild the data snapshot, check.

    python3 data/fetch/zlb66.py              # download what is missing from WEB_CACHE, compare, then check
    python3 data/fetch/zlb66.py --offline    # use the cache only
    python3 data/fetch/zlb66.py --write      # also rewrite zlb_policy.csv from the BIS's responses

Two snapshots:
  zlb_facts    the quotations of the chapter's sources with their page: the FOMC's statements of 16 December 2008, 18
               March 2009, 3 November 2010, 9 August 2011, 13 September 2012 and 12 December 2012; Bernanke's speeches
               of 21 November 2002 and 31 August 2012; Eggertsson and Woodford (BPEA 2003); Krishnamurthy and
               Vissing-Jorgensen (BPEA 2011); Campbell, Evans, Fisher and Justiniano (BPEA 2012); Del Negro, Giannoni
               and Patterson (FRBNY Staff Report 574, revised December 2015); Gagnon, Raskin, Remache and Sack (FRBNY
               Economic Policy Review, May 2011); the Bank of Japan's release of 9 March 2006; Ugai (Bank of Japan WP
               06-E-10); Bech and Malkhozov (BIS Quarterly Review, March 2016); Joyce, Tong and Woods (Bank of England
               Quarterly Bulletin 2011 Q3); the ECB's press release of 5 June 2014; the Swiss National Bank's press
               release of 15 January 2015; the FOMC's Statement on Longer-Run Goals and Monetary Policy Strategy as
               amended in August 2020 (the Board's press release) and in August 2025
  zlb_policy   the BIS's central bank policy rates (dataset WS_CBPOL, monthly, end of period) and central bank total
               assets as a percentage of GDP (dataset WS_CBTA, quarterly, the BIS-spliced series adjusted for breaks),
               SDMX API v2, CSV, for the United States, the euro area, Japan, the United Kingdom and Switzerland, every
               period from 2006 that the BIS publishes

Chapter 66 also reads the records of Bernanke and Krugman (depressionus_facts, latamdebt_facts), Krugman (1998) and
the Bank of Japan's statement of 19 March 2001 (japanbubble_facts, islm_facts); the scripts named in their .json fetch
and check them.

The .json of zlb_facts lists every document with a URL and the SHA-256 of the copy read; zlb_policy.json lists the ten
responses of the BIS under "documents". This script fetches each into the cache with verify_web_quotes.fetch. A PDF
whose hash differs stops the run. A web page or a response of the BIS (DATED: the BIS revises its statistics and
appends a period at each release) is reported and the run goes on: the quotations are checked by
data/fetch/verify_web_quotes.py, and zlb_policy is rebuilt from the responses and compared (without --write a
difference stops the run). Then:

1. each quotation of a PDF is found on the one PDF page its juan column gives (pdftotext with and without -layout,
   normalized as verify_web_quotes does), and no row quotes an e-mail address;
2. data/fetch/verify_web_quotes.py checks every quotation against the whole document, and checks/check_ch66.py runs last.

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
from verify_web_quotes import fetch, normalize, remap, text_of  # noqa: E402

ROOT = HERE.parents[1]
SNAP = ROOT / "data" / "snapshots"
FETCH = "data/fetch/zlb66.py"
DATED = ("html", "json", "csv")
FACTS, POLICY = "zlb_facts", "zlb_policy"
COUNTRIES = {"US": "United States", "XM": "Euro area", "JP": "Japan", "GB": "United Kingdom", "CH": "Switzerland"}
START = "2006"
# the columns of each response that name its series, with the values this snapshot asks for
RATE_COLS = {"FREQ": "M", "UNIT_MEASURE": "368", "DECIMALS": "4"}
ASSET_COLS = {"FREQ": "Q", "COMP_METHOD": "B", "UNIT_MEASURE": "XDF_R_B1GQ", "CURRENCY": "_Z", "TRANSFORMATION": "B"}
# words of the BIS's definition of each policy rate (the COMPILATION column) that the chapter and zlb_policy.json repeat
DEFINITIONS = {"US": ("From 19 Dec 1985 onwards: mid-point of the Federal Reserve target rate",),
               "XM": ("From 18 Sep 2024 onwards: official central bank steering rate is the deposit facility rate",
                      "from 15 Oct 2008 to 17 Sep 2024: official central bank liquidity providing, main refinancing "
                      "operations, fixed rate"),
               "JP": ("from 4 Apr 2013 to 20 Sep 2016: no policy rate",),
               "GB": ("From 3 Aug 2006 onwards: official bank rate",),
               "CH": ("From 13 June 2019 onwards SNB Policy rate", "From 1 Jan 2000 to 12 June 2019 mid-point of the SNB "
                      "target range")}


def meta(name: str) -> dict:
    return json.loads((SNAP / f"{name}.json").read_text(encoding="utf-8"))


def documents() -> dict[str, dict]:
    out: dict[str, dict] = {}
    for name, field in ((FACTS, "sources"), (POLICY, "documents")):
        m = meta(name)
        assert m["fetch"] == FETCH, name
        for key, src in m[field].items():
            assert key not in out, key
            out[key] = src
    return out


def key(series: str, country: str) -> str:
    return f"bis{series}_{country.lower()}_66"


def response(path: Path, country: str, cols: dict[str, str], title: str, period: str) -> dict[str, str]:
    """period -> value of one response, from START on, as the response prints it."""
    got: dict[str, str] = {}
    with path.open(encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            assert r["REF_AREA"] == country, (country, r["REF_AREA"])
            assert all(r[k] == v for k, v in cols.items()), (country, {k: r[k] for k in cols})
            assert r["TITLE"].strip() == title, (country, r["TITLE"])
            if "COMPILATION" in r:
                for words in DEFINITIONS[country]:
                    assert words in r["COMPILATION"], (country, words)
            assert r["OBS_STATUS"] == "A", (country, r["TIME_PERIOD"], r["OBS_STATUS"])
            assert re.fullmatch(period, r["TIME_PERIOD"]) and r["TIME_PERIOD"] not in got, (country, r["TIME_PERIOD"])
            assert re.fullmatch(r"-?\d+(\.\d+)?", r["OBS_VALUE"]), (country, r["TIME_PERIOD"], r["OBS_VALUE"])
            if r["TIME_PERIOD"] >= START:
                got[r["TIME_PERIOD"]] = r["OBS_VALUE"]
    return got


def policy(paths: dict[str, Path]) -> str:
    """series, country, period, value: each country's policy rate (per cent, end of month) and total assets (per cent of
    GDP, quarterly), every period from 2006 the BIS publishes, the values as the responses print them."""
    rows = []
    for c, name in COUNTRIES.items():
        rate = response(paths[key("pol", c)], c, RATE_COLS,
                        f"Central bank policy rates - {name} - Monthly - End of period", r"\d{4}-(0[1-9]|1[0-2])")
        assets = response(paths[key("ta", c)], c, ASSET_COLS,
                          f"{name} - Central bank, assets, total, BIS-spliced, GDP, break-adjusted", r"\d{4}-Q[1-4]")
        rows += [("rate", c, p, v) for p, v in sorted(rate.items())]
        rows += [("assets", c, p, v) for p, v in sorted(assets.items())]
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["series", "country", "period", "value"])
    w.writerows(rows)
    return buf.getvalue()


def page_text(path: Path, page: int, src: dict) -> str:
    runs = [subprocess.run(["pdftotext", "-enc", "UTF-8", "-f", str(page), "-l", str(page), *opt, str(path), "-"],
                           capture_output=True, text=True, check=True).stdout for opt in ([], ["-layout"])]
    return remap("\n\f\n".join(runs), src)


def facts(paths: dict[str, Path]) -> None:
    m = meta(FACTS)
    rows = list(csv.DictReader((SNAP / f"{FACTS}.csv").open(encoding="utf-8")))
    on_page = web = 0
    for r in rows:
        assert "@" not in r["quote"] + r["note"], r["id"]          # no e-mail address is quoted
        src = m["sources"][r["file"]]
        if src["format"] == "pdf":
            page = re.search(r"PDF p\. (\d+)", r["juan"])
            assert page, (r["id"], r["juan"])
            assert normalize(r["quote"]) in normalize(page_text(paths[r["file"]], int(page.group(1)), src)), \
                f"{r['id']}: not on PDF p. {page.group(1)} of {r['file']}"
            on_page += 1
        else:
            assert src["format"] == "html" and r["juan"] == "web page", (r["id"], src["format"], r["juan"])
            web += 1
    print(f"ok {on_page} quotations on their PDF page and {web} on web pages (checked by verify_web_quotes)")
    # the chapter's check (本书的核对): the statement as amended in August 2025 no longer has the words of 2020
    page = normalize(text_of(paths["lrg25_66"], "html"))
    assert normalize("as amended effective August 22, 2025") in page
    for words in ("averages 2 percent over time", "moderately above 2 percent"):
        assert normalize(words) not in page, words
    print("ok the 2025 statement has neither 'averages 2 percent over time' nor 'moderately above 2 percent'")


def main(offline: bool, write: bool) -> None:
    paths: dict[str, Path] = {}
    for k, src in sorted(documents().items()):
        path, note = fetch(k, src, offline)
        if path is None:
            raise SystemExit(f"{k}: {note}")
        if note and src["format"] not in DATED:
            raise SystemExit(f"{k}: {note}")
        print(f"{'NOTE' if note else 'ok'} {k} {src['sha256'][:16]}{' ' + note if note else ''}")
        paths[k] = path
    text = policy(paths)
    out = SNAP / f"{POLICY}.csv"
    if write:
        out.write_text(text, encoding="utf-8")
        print(f"wrote {out.relative_to(ROOT)} ({text.count(chr(10)) - 1} rows)")
    else:
        assert out.read_text(encoding="utf-8") == text, f"{POLICY}.csv differs from the responses"
        print(f"ok {POLICY}.csv matches the responses ({text.count(chr(10)) - 1} rows)")
    facts(paths)
    subprocess.run([sys.executable, str(HERE / "verify_web_quotes.py"), str(SNAP / f"{FACTS}.csv")]
                   + (["--offline"] if offline else []), check=True)
    subprocess.run([sys.executable, str(ROOT / "checks" / "check_ch66.py")], check=True)


if __name__ == "__main__":
    main("--offline" in sys.argv[1:], "--write" in sys.argv[1:])
