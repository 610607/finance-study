"""The sources of Chapter 67: download them into the web cache, compare their hashes, rebuild the data snapshot, check.

    python3 data/fetch/abenomics67.py              # download what is missing from WEB_CACHE, compare, then check
    python3 data/fetch/abenomics67.py --offline    # use the cache only
    python3 data/fetch/abenomics67.py --write      # also rewrite abenomics_data.csv from the answers

Two snapshots:
  abenomics_facts  the quotations of the chapter's sources with their page: the Bank of Japan's statements on monetary
                   policy of 22 January 2013 (with the joint statement of the Government and the Bank), 4 April 2013,
                   31 October 2014, 29 January 2016 (with the key points), 21 September 2016, 31 July 2018, 19 March
                   2021, 20 December 2022, 28 July 2023, 31 October 2023, 19 March 2024, 31 July 2024, 24 January 2025,
                   19 December 2025, 16 June 2026 (with the plan for JGB purchases), 18 September 2026 and 30 October
                   2026 (with the Outlook Report); the Bank's Review of Monetary Policy from a Broad Perspective
                   (December 2024); the Governor's profile; Hausman and Wieland (BPEA Spring 2014, with the comments and
                   the general discussion; BPEA Fall 2015); the Reserve Bank of Australia's Review of the Yield Target
                   (2022) and its copyright notice; the Library of Congress's record of Shinzō Abe
  abenomics_data   monthly, from January 2012: the Bank of Japan's accounts at the end of each month (Japanese
                   government bonds, ETFs, total assets, banknotes, current deposits; BS01), the monetary base (average
                   amount outstanding; MD01) and the yen-dollar rate (monthly average, Tokyo, 17:00; FM08), from the
                   Bank of Japan's Time-Series Data Search API; the BIS's consumer prices for Japan (WS_LONG_CPI, year-on-
                   year change, per cent)

Chapter 67 also reads the Ministry of Finance's yields (mof_jgb_curves), the records of Bernanke, Rogoff, Krugman and
Kuroda (depressionus_facts, credibility_facts, latamdebt_facts, minsky_facts), Chapter 66's rows of Bernanke (2002) and
Ugai (2006) (zlb_facts), Chapter 30's rows of the Bank of Japan's history (alternatives_facts) and the Bank of Japan's
terms (alternatives_facts, japanbubble_facts); the scripts named in their .json fetch and check them.

The .json of abenomics_facts lists every document with a URL and the SHA-256 of the copy read; abenomics_data.json
lists the four answers under "documents". This script fetches each into the cache with verify_web_quotes.fetch (the
Bank of Japan's API with the agent string its entry names). A PDF whose hash differs stops the run. A web page, the JSON
record or an answer of an API (DATED: the Bank of Japan's answers begin with the time they were made, and the BIS revises
its statistics) is reported and the run goes on: the quotations are checked by data/fetch/verify_web_quotes.py, and
abenomics_data is rebuilt from the answers and compared (without --write a difference stops the run). Then:

1. each quotation of a PDF is found on the one PDF page its juan column gives (pdftotext with and without -layout,
   normalized as verify_web_quotes does), and no row quotes an e-mail address;
2. the chapter's checks on the statements (本书的核对): the statements of July 2024, January 2025 and December 2025
   say that real rates will remain significantly negative, those of June and September 2026 do not;
3. data/fetch/verify_web_quotes.py checks every quotation against the whole document, and checks/check_ch67.py runs
   last.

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
FETCH = "data/fetch/abenomics67.py"
DATED = ("html", "json", "csv", "txt")
FACTS, DATA = "abenomics_facts", "abenomics_data"
START = "2012-01"
# series -> (document, code, name, unit) of the Bank of Japan's API
BOJ = {"jgb": ("bojbs_67", "MABJMA5B", "Bank of Japan Accounts/Assets/Japanese Government Securities/Japanese "
                                       "Government Bonds", "100 million yen"),
       "etf": ("bojbs_67", "MABJMA003", "Bank of Japan Accounts/Assets/Pecuniary Trusts (Index-Linked Exchange-Traded "
                                        "Funds Held as Trust Property) (k)", "100 million yen"),
       "total": ("bojbs_67", "MABJMTA", "Bank of Japan Accounts/Assets/Total (Assets, or Liabilities and Net Assets) "
                                        "(s)", "100 million yen"),
       "banknotes": ("bojbs_67", "MABJML1", "Bank of Japan Accounts/Liabilities and Net Assets/Banknotes",
                     "100 million yen"),
       "current": ("bojbs_67", "MABJML11", "Bank of Japan Accounts/Liabilities and Net Assets/Current Deposits",
                   "100 million yen"),
       "base": ("bojmd_67", "MABS1AN11", "Monetary Base/Average Amounts Outstanding", "100 million yen"),
       "yen": ("bojfx_67", "FXERM07", "US.Dollar/Yen Spot Rate at 17:00 in JST, Average in the Month, Tokyo Market",
               "Yen per U.S. Dollar")}
# the columns of the BIS's answer that name its series
CPI_COLS = {"FREQ": "M", "REF_AREA": "JP", "UNIT_MEASURE": "771", "UNIT_MULT": "0", "OBS_STATUS": "A"}


def meta(name: str) -> dict:
    return json.loads((SNAP / f"{name}.json").read_text(encoding="utf-8"))


def documents() -> dict[str, dict]:
    out: dict[str, dict] = {}
    for name, field in ((FACTS, "sources"), (DATA, "documents")):
        m = meta(name)
        assert m["fetch"] == FETCH, name
        for key, src in m[field].items():
            assert key not in out, key
            out[key] = src
    return out


def boj_rows(path: Path, code: str, name: str, unit: str) -> dict[str, str]:
    """YYYY-MM -> value of one series in an answer of the Bank of Japan's API (CSV, English), after its header."""
    lines = list(csv.reader(path.read_text(encoding="utf-8").splitlines()))
    assert lines[0] == ["STATUS", "200"], lines[0]
    k = lines.index(["SERIES_CODE", "NAME_OF_TIME_SERIES", "UNIT", "FREQUENCY", "CATEGORY", "LAST_UPDATE",
                     "SURVEY_DATES", "VALUES"])
    out = {}
    for r in lines[k + 1:]:
        if r and r[0] == code:
            assert r[1] == name and r[2] == unit and r[3] == "MONTHLY", (code, r[1], r[2], r[3])
            p = f"{r[6][:4]}-{r[6][4:]}"
            assert re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", p) and p not in out, (code, r[6])
            assert re.fullmatch(r"\d+(\.\d+)?", r[7]), (code, r[6], r[7])
            out[p] = r[7]
    assert out, code
    return out


def bis_cpi(path: Path) -> dict[str, str]:
    """YYYY-MM -> the year-on-year change of Japan's consumer prices (per cent), as the BIS's answer prints it."""
    out = {}
    with path.open(encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            assert all(r[k] == v for k, v in CPI_COLS.items()), {k: r[k] for k in CPI_COLS}
            assert re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", r["TIME_PERIOD"]) and r["TIME_PERIOD"] not in out
            assert re.fullmatch(r"-?\d+(\.\d+)?", r["OBS_VALUE"]), (r["TIME_PERIOD"], r["OBS_VALUE"])
            out[r["TIME_PERIOD"]] = r["OBS_VALUE"]
    return out


def data(paths: dict[str, Path]) -> str:
    """series, period, value: the monthly series from START, the values as the answers print them."""
    rows = []
    for series, (doc, code, name, unit) in BOJ.items():
        s = boj_rows(paths[doc], code, name, unit)
        rows += [(series, p, v) for p, v in sorted(s.items()) if p >= START]
    rows += [("cpi", p, v) for p, v in sorted(bis_cpi(paths["biscpi_67"]).items()) if p >= START]
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["series", "period", "value"])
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
        elif src["format"] == "json":
            assert r["juan"] == "MADS/RDF record", (r["id"], r["juan"])
            web += 1
        else:
            assert src["format"] == "html" and r["juan"] == "web page", (r["id"], src["format"], r["juan"])
            web += 1
    print(f"ok {on_page} quotations on their PDF page and {web} on web pages or records (checked by "
          f"verify_web_quotes)")
    # the chapter's check (本书的核对): which statements say that real rates remain significantly negative
    words = normalize("Real interest rates are expected to remain significantly negative")
    for key in ("bj2407_67", "bj2501_67", "bj2512_67"):
        assert words in normalize(text_of(paths[key], "html")), key
    for key in ("bj2606a_67", "bj2609_67"):
        assert normalize("significantly negative") not in normalize(text_of(paths[key], "pdf")), key
    print("ok 'significantly negative' in the statements of July 2024, January 2025 and December 2025, "
          "not in those of June and September 2026")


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
    text = data(paths)
    out = SNAP / f"{DATA}.csv"
    if write:
        out.write_text(text, encoding="utf-8")
        print(f"wrote {out.relative_to(ROOT)} ({text.count(chr(10)) - 1} rows)")
    else:
        assert out.read_text(encoding="utf-8") == text, f"{DATA}.csv differs from the answers"
        print(f"ok {DATA}.csv matches the answers ({text.count(chr(10)) - 1} rows)")
    facts(paths)
    subprocess.run([sys.executable, str(HERE / "verify_web_quotes.py"), str(SNAP / f"{FACTS}.csv")]
                   + (["--offline"] if offline else []), check=True)
    subprocess.run([sys.executable, str(ROOT / "checks" / "check_ch67.py")], check=True)


if __name__ == "__main__":
    main("--offline" in sys.argv[1:], "--write" in sys.argv[1:])
