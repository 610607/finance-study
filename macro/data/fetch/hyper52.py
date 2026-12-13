"""The sources of Chapter 52: download them into the web cache, compare their hashes, rebuild the data snapshots, check.

    python3 data/fetch/hyper52.py              # download what is missing from WEB_CACHE, compare, then check
    python3 data/fetch/hyper52.py --offline    # use the cache only
    python3 data/fetch/hyper52.py --write      # also rewrite the three data snapshots from the documents

Four snapshots:
  hyper_facts   the quotations of the chapter's sources with their page: Bolivia's Decreto Supremo 21060 (1985);
                Boughton's histories of the IMF, Silent Revolution (2001, chapters 10 and 11) and Tearing Down Walls
                (2012, chapter 9); Argentina's Ley 23.928 (1991) and Brazil's Lei 9.069 (1995); Kiguel and Liviatan
                (1992), Easterly, Mauro and Schmidt-Hebbel (1992) and the Bank of Israel's Annual Report 1985 (scans
                read as from page images); Goodfriend (1979, a scan typed from the page images); the Magyar Nemzeti
                Bank's 70 Years of the Forint (2016); Koech (2011); two IMF press releases on Zimbabwe (2019); the
                IMF's terms for data, the World Bank's licence, IBGE's open data plan; the records of the persons named
  hyper_weo     the IMF's World Economic Outlook database (October 2026, DataMapper API): inflation of average consumer
                prices for Bolivia, Israel, Brazil, Peru, Nicaragua, Venezuela, Zimbabwe and Argentina, and general
                government net lending for Bolivia, Venezuela and Zimbabwe, 1980-2022
  hyper_wdi     the World Bank's API: inflation of Argentina's GDP deflator, 1975-2000, and of Israel's consumer
                prices, 1979-1986 (to check the WEO's 1980)
  hyper_ipca    IBGE's SIDRA, table 1737: the monthly change of Brazil's IPCA, January 1980 to December 2000

Chapter 52 also reads rows of weimar_facts (Sargent 1982; Fischer, Sahay and Végh 2002), intro_facts (Koech's Table
1 and his sentence on what Zimbabwe lost) and latamdebt_facts (Boughton, Sachs), which data/fetch/weimar26.py, data/fetch/verify_web_quotes.py and
data/fetch/latamdebt51.py fetch and check.

The .json of hyper_facts lists every document with a URL and the SHA-256 of the copy read; the data snapshots list
theirs under "documents". This script fetches each into the cache with verify_web_quotes.fetch (documents only; no
program that comes with a download is run). A source of format "image" names a PDF whose quotations were read as from
page images and is not fetched here. A PDF whose hash differs stops the run. A web page, an authority record or an
API answer (DATED: they carry the day's scripts, record updates and data revisions) is reported and the run goes on:
the quotations are checked by data/fetch/verify_web_quotes.py, and the data snapshots are rebuilt from the documents
and compared. Without --write a difference stops the run. checks/check_ch52.py runs last.
"""
from __future__ import annotations

import csv
import io
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from verify_web_quotes import fetch  # noqa: E402

ROOT = HERE.parents[1]
SNAP = ROOT / "data" / "snapshots"
FETCH = "data/fetch/hyper52.py"
DATED = ("html", "json")
WEO, WDI, IPCA = "hyper_weo", "hyper_wdi", "hyper_ipca"
WEO_KEYS = {"weo_pcpi_52": ("PCPIPCH", ("ARG", "BOL", "BRA", "ISR", "NIC", "PER", "VEN", "ZWE")),
            "weo_ggx_52": ("GGXCNL_NGDP", ("BOL", "VEN", "ZWE"))}
WEO_INDICATORS = "weo_ind_52"
WEO_YEARS = range(1980, 2023)            # the chapter uses no year after 2022
WDI_KEYS = {"wdidefl_52": ("NY.GDP.DEFL.KD.ZG", "ARG", range(1975, 2001)),     # stands in for consumer prices
            "wdicpi_52": ("FP.CPI.TOTL.ZG", "ISR", range(1979, 1987))}          # checks the WEO's Israel, 1980
IPCA_KEY, IPCA_VAR = "sidra1737_52", "63"
IPCA_MONTHS = [f"{y}{m:02d}" for y in range(1980, 2001) for m in range(1, 13)]


def meta(name: str) -> dict:
    return json.loads((SNAP / f"{name}.json").read_text(encoding="utf-8"))


def documents() -> dict[str, dict]:
    """Every document of the four snapshots: key -> url, format, sha256."""
    out: dict[str, dict] = {}
    for name, field in (("hyper_facts", "sources"), (WEO, "documents"), (WDI, "documents"), (IPCA, "documents")):
        m = meta(name)
        assert m["fetch"] == FETCH, name
        for key, src in m[field].items():
            if key in out:
                assert (out[key]["url"], out[key]["sha256"]) == (src["url"], src["sha256"]), key
            out[key] = src
    return out


def num(v) -> str:
    return "" if v is None else repr(float(v))


def table(header: list[str], rows: list[tuple]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(header)
    w.writerows(rows)
    return buf.getvalue()


def weo(paths: dict[str, Path]) -> str:
    """indicator, countrycode, year, value: the DataMapper's answers, which hold every country, cut to the chapter's."""
    defs = meta(WEO)["definitions"]
    ind = json.loads(paths[WEO_INDICATORS].read_text(encoding="utf-8"))["indicators"]
    out = []
    for key, (code, countries) in WEO_KEYS.items():
        d = ind[code]
        assert [d["label"], d["unit"], d["source"]] == defs[code], (code, d["label"], d["unit"], d["source"])
        values = json.loads(paths[key].read_text(encoding="utf-8"))["values"]
        assert list(values) == [code, ""] and values[""] is None, (key, list(values))   # the API adds an empty key
        for c in countries:
            series = values[code][c]
            assert all(int(y) <= 2031 for y in series), (key, c)
            out += [(code, c, int(y), num(v)) for y, v in series.items() if int(y) in WEO_YEARS]
    return table(["indicator", "countrycode", "year", "value"], sorted(out))


def wdi(paths: dict[str, Path]) -> str:
    """indicator, countrycode, year, value: Argentina's GDP deflator and Israel's consumer prices, every year of the
    answers."""
    out = []
    for key, (ind, cc, years) in WDI_KEYS.items():
        head, rows = json.loads(paths[key].read_text(encoding="utf-8"))
        assert head["pages"] == 1 and int(head["total"]) == len(years) == len(rows), head
        for r in rows:
            assert r["indicator"]["id"] == ind and r["indicator"]["value"] == meta(WDI)["definitions"][ind], r
            assert r["countryiso3code"] == cc and int(r["date"]) in years, r
            if r["value"] is not None:
                out.append((ind, cc, int(r["date"]), num(r["value"])))
    return table(["indicator", "countrycode", "year", "value"], sorted(out))


def ipca(path: Path) -> str:
    """month (YYYYMM), pct: the monthly change of the IPCA as SIDRA prints it (two decimals)."""
    head, *rows = json.loads(path.read_text(encoding="utf-8"))
    assert head["V"] == "Valor" and head["D3N"] == "Mês", head
    assert [r["D3C"] for r in rows] == IPCA_MONTHS, "the months of the answer"
    for r in rows:
        assert (r["NN"], r["MN"], r["D2C"], r["D2N"]) == ("Brasil", "%", IPCA_VAR, "IPCA - Variação mensal"), r
        float(r["V"])
    return table(["month", "pct"], [(r["D3C"], r["V"]) for r in rows])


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
    built = {WEO: weo(paths), WDI: wdi(paths), IPCA: ipca(paths[IPCA_KEY])}
    for name, text in built.items():
        out = SNAP / f"{name}.csv"
        if write:
            out.write_text(text, encoding="utf-8")
            print(f"wrote {out.relative_to(ROOT)} ({text.count(chr(10)) - 1} rows)")
        else:
            assert out.read_text(encoding="utf-8") == text, f"{name}.csv differs from the documents"
            print(f"ok {name}.csv matches the documents ({text.count(chr(10)) - 1} rows)")
    subprocess.run([sys.executable, str(HERE / "verify_web_quotes.py"), str(SNAP / "hyper_facts.csv")]
                   + (["--offline"] if offline else []), check=True)
    subprocess.run([sys.executable, str(ROOT / "checks" / "check_ch52.py")], check=True)


if __name__ == "__main__":
    main("--offline" in sys.argv[1:], "--write" in sys.argv[1:])
