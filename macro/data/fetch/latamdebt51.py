"""The sources of Chapter 51: download them into the web cache, compare their hashes, rebuild the data snapshots, check.

    python3 data/fetch/latamdebt51.py              # download what is missing from WEB_CACHE, compare, then check
    python3 data/fetch/latamdebt51.py --offline    # use the cache only
    python3 data/fetch/latamdebt51.py --write      # also rewrite the two data snapshots from the documents

Three snapshots:
  latamdebt_facts   the quotations of the chapter's sources with their page: Boughton's history of the IMF, Silent
                    Revolution (2001; the front matter and chapters 6, 7, 8, 10, 11 and 12 of the IMF's web edition);
                    the FDIC's History of the Eighties, chapter 5, 'The LDC Debt Crisis' (1997); Sims and Romero on
                    Federal Reserve History (2013); the abstract of Krugman (1988) on RePEc; Brady's remarks of
                    10 March 1989 (Treasury press release NB-169, FRASER); Diaz-Alejandro (1984) with Krugman's comment,
                    Sachs (1985), Sachs (1986), Bulow and Rogoff (1988) and Sachs (1988) in the Brookings Papers (text
                    layers that run words together: read as from page images); Diaz-Alejandro (1985); the licences of
                    the World Bank's data and the Federal Reserve Board's website policy; the records of the persons
                    named (Library of Congress, GND)
  latamdebt_rates   the Federal Reserve Board's H.15 (the data download of the release, one zip): the annual averages
                    of the 6-month eurodollar deposit rate and of the federal funds rate, 1971-1992
  latamdebt_wdi     the World Bank's API: World Development Indicators (GDP per capita in constant 2015 dollars, gross
                    capital formation as % of GDP, GDP growth) for Argentina, Brazil, Chile, Mexico, Peru, Venezuela and
                    Korea, 1970-1995; the WDI Database Archives, version 1999 April (total external debt, exports of
                    goods, services and primary income, total debt service as % of those exports) for Argentina,
                    Brazil, Chile, Mexico and Korea, 1970-1995

Chapter 51 also reads credibility_wdi (the American consumer prices), which data/fetch/credibility49.py fetches.

The .json of latamdebt_facts lists every document with a URL and the SHA-256 of the copy read; the data snapshots list
theirs under "documents". This script fetches each into the cache with verify_web_quotes.fetch (documents only; no
program that comes with a download is run). A source of format "image" names a PDF whose quotations were read as from
page images and is not fetched here. A PDF whose hash differs stops the run. A web page, an authority record, an API
answer or the H.15 zip (DATED: they carry the day's scripts, record updates and data revisions; the H.15 file is
regenerated with each release) is reported and the run goes on: the quotations are checked by
data/fetch/verify_web_quotes.py, and the data snapshots are rebuilt from the documents and compared. Without --write a
difference stops the run. checks/check_ch51.py runs last.
"""
from __future__ import annotations

import csv
import io
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from verify_web_quotes import fetch  # noqa: E402

ROOT = HERE.parents[1]
SNAP = ROOT / "data" / "snapshots"
FETCH = "data/fetch/latamdebt51.py"
DATED = ("html", "json", "zip")
RATES, WDI = "latamdebt_rates", "latamdebt_wdi"
H15_KEY, H15_MEMBER = "h15_51", "H15_data.xml"
H15_SERIES = {"eurodollar6m_pct": "RILSPDEPM06_N.A", "fedfunds_pct": "RIFSPFF_N.A"}
RATE_YEARS = range(1971, 1993)
WDI_KEYS = {"wdigdppc_51": "NY.GDP.PCAP.KD", "wdigcf_51": "NE.GDI.TOTL.ZS", "wdigrowth_51": "NY.GDP.MKTP.KD.ZG"}
ARC_KEYS = {"arcdod_51": "DT.DOD.DECT.CD", "arcbx_51": "BX.GSR.TOTL.CD", "arctds_51": "DT.TDS.DECT.EX.ZS"}
WDI_COUNTRIES = ("ARG", "BRA", "CHL", "MEX", "PER", "VEN", "KOR")
ARC_COUNTRIES = ("ARG", "BRA", "CHL", "MEX", "KOR")
YEARS = range(1970, 1996)
WDI_TOTAL, ARC_TOTAL = 182, 335         # the API's totals: 7 countries x 26 years; 5 countries x 67 years (1960-2026)
ARC_VERSION = "199904"


def meta(name: str) -> dict:
    return json.loads((SNAP / f"{name}.json").read_text(encoding="utf-8"))


def documents() -> dict[str, dict]:
    """Every document of the three snapshots: key -> url, format, sha256."""
    out: dict[str, dict] = {}
    for name, field in (("latamdebt_facts", "sources"), (RATES, "documents"), (WDI, "documents")):
        m = meta(name)
        assert m["fetch"] == FETCH, name
        for key, src in m[field].items():
            if key in out:
                assert (out[key]["url"], out[key]["sha256"]) == (src["url"], src["sha256"]), key
            out[key] = src
    return out


def num(v) -> str:
    return "" if v is None else repr(float(v))


def h15(path: Path) -> str:
    """year and the two annual series of H.15, as the release's XML prints them (two decimals)."""
    with zipfile.ZipFile(path) as z:
        xml = z.read(H15_MEMBER).decode("utf-8")
    got: dict[str, dict[int, str]] = {}
    for col, name in H15_SERIES.items():
        m = re.search(r'<kf:Series [^>]*SERIES_NAME="' + re.escape(name) + r'"[^>]*>(.*?)</kf:Series>', xml, re.S)
        assert m, name
        body = m.group(1)
        short = re.search(r"Short Description</common:AnnotationType>\s*<common:AnnotationText>([^<]*)<", body)
        assert short and short.group(1) == meta(RATES)["definitions"][name], (name, short and short.group(1))
        obs = re.findall(r'<frb:Obs OBS_STATUS="A" OBS_VALUE="([^"]+)" TIME_PERIOD="(\d{4})-12-31" />', body)
        assert len(obs) == body.count("<frb:Obs"), name                      # every observation read, none missing
        got[col] = {int(y): v for v, y in obs}
        assert set(RATE_YEARS) <= set(got[col]), (name, sorted(set(RATE_YEARS) - set(got[col])))
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["year", *H15_SERIES])
    for y in RATE_YEARS:
        w.writerow([y, *(got[c][y] for c in H15_SERIES)])
    return buf.getvalue()


def wdi(paths: dict[str, Path]) -> str:
    """dataset, indicator, countrycode, year, value: the observations of the two APIs that are not empty."""
    defs = meta(WDI)["definitions"]
    out = []
    for key, ind in WDI_KEYS.items():
        head, rows = json.loads(paths[key].read_text(encoding="utf-8"))
        assert head["pages"] == 1 and int(head["total"]) == WDI_TOTAL == len(rows), (key, head)
        for r in rows:
            assert r["indicator"]["id"] == ind and r["indicator"]["value"] == defs[ind], (key, r["indicator"])
            assert r["countryiso3code"] in WDI_COUNTRIES and int(r["date"]) in YEARS, (key, r)
            if r["value"] is not None:
                out.append(("wdi", ind, r["countryiso3code"], int(r["date"]), num(r["value"])))
    for key, ser in ARC_KEYS.items():
        d = json.loads(paths[key].read_text(encoding="utf-8"))
        assert d["pages"] == 1 and int(d["total"]) == ARC_TOTAL == len(d["source"]["data"]), (key, d["total"])
        for r in d["source"]["data"]:
            v = {x["concept"]: x for x in r["variable"]}
            assert v["Series"]["id"] == ser and v["Series"]["value"] == defs[ser], (key, v["Series"])
            assert v["Version"]["id"] == ARC_VERSION and v["Country"]["id"] in ARC_COUNTRIES, (key, v)
            y = int(v["Time"]["id"][2:])
            if y in YEARS and r["value"] is not None:
                out.append((f"archive{ARC_VERSION}", ser, v["Country"]["id"], y, num(r["value"])))
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["dataset", "indicator", "countrycode", "year", "value"])
    w.writerows(sorted(out, key=lambda t: (t[0], t[1], t[2], t[3])))
    return buf.getvalue()


def main(offline: bool, write: bool) -> None:
    paths: dict[str, Path] = {}
    for key, src in sorted(documents().items()):
        if src["format"] == "image":
            print(f"-- {key}: read as from page images ({src['url']}), not fetched")
            continue
        path, note = fetch(key, src, offline)
        if path is None:
            raise SystemExit(f"{key}: {note}")
        if note and src["format"] not in DATED:
            raise SystemExit(f"{key}: {note}")
        print(f"{'NOTE' if note else 'ok'} {key} {src['sha256'][:16]}{' ' + note if note else ''}")
        paths[key] = path
    built = {RATES: h15(paths[H15_KEY]), WDI: wdi(paths)}
    for name, text in built.items():
        out = SNAP / f"{name}.csv"
        if write:
            out.write_text(text, encoding="utf-8")
            print(f"wrote {out.relative_to(ROOT)} ({text.count(chr(10)) - 1} rows)")
        else:
            assert out.read_text(encoding="utf-8") == text, f"{name}.csv differs from the documents"
            print(f"ok {name}.csv matches the documents ({text.count(chr(10)) - 1} rows)")
    subprocess.run([sys.executable, str(HERE / "verify_web_quotes.py"), str(SNAP / "latamdebt_facts.csv")]
                   + (["--offline"] if offline else []), check=True)
    subprocess.run([sys.executable, str(ROOT / "checks" / "check_ch51.py")], check=True)


if __name__ == "__main__":
    main("--offline" in sys.argv[1:], "--write" in sys.argv[1:])
