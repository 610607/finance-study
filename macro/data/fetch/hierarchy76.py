"""The sources of Chapter 76: download them into the web cache, compare their hashes, rebuild the data snapshots, check.

    python3 data/fetch/hierarchy76.py              # download what is missing from WEB_CACHE, compare, then check
    python3 data/fetch/hierarchy76.py --offline    # use the cache only
    python3 data/fetch/hierarchy76.py --write      # also rewrite the two data snapshots from the documents

Three snapshots:
  hierarchy76_facts    the quotations of the chapter's sources with their page: the joint statement of 26 February
                       2022 and the Treasury's release of 28 February 2022; the European Commission's proposal of the
                       Reparations Loan (3 December 2025) and the European Council's conclusions of 18 December 2025;
                       the G7 leaders' statement of 25 October 2024 and the Treasury's release of 10 December 2024 (ERA
                       loans); the Federal Reserve's note on the international role of the dollar (18 July 2025) and its
                       releases of 31 October 2013, 19 and 31 March 2020 and 28 July 2021 (swap lines, FIMA repo); the
                       ECB's reports on the international role of the euro of June 2025 and June 2026; Pan Gongsheng's
                       speech of 18 June 2025, the People's Bank's page of its leaders and its RMB internationalization
                       report of 2026; Gourinchas, Rey and Govillot (2010); the Bureau of Economic Analysis's release
                       of 24 September 2026 and its table of historical comparisons; Bonizzi, Kaltenbrunner and Michell
                       (2019) and Wray (2019) in the real-world economics review no. 89; the Banco Central del
                       Ecuador's annual report of 2000 and its study of ten years of dollarization (2010); the BCEAO's
                       pages on the history of the CFA franc and on its reform of 21 December 2019; the ECB's
                       Convergence Report of June 2025 and its release of 1 January 2026 (Bulgaria); the Library of
                       Congress's record of Jamil Mahuad
  hierarchy76_fx       the BIS Triennial Survey: global foreign exchange turnover, all instruments, net-net basis,
                       millions of US dollars a day in April, in total and by currency (USD, EUR, JPY, GBP, CNY, RUB),
                       2001-2025
  hierarchy76_custody  the Federal Reserve's H.4.1: securities held in custody for foreign official and international
                       accounts, marketable U.S. Treasury securities and the total, millions of dollars, every
                       Wednesday from 4 July 2007 (the first week the release prints a value) to 9 December 2026

Each document is fetched into the cache with verify_web_quotes.fetch. The H.4.1 zip is the file Chapter 64 downloaded
the same day (key h41_64, the same SHA-256). A PDF whose hash differs stops the run. The web pages, the records, the
CSV file and the zip (DATED) are reported and the run goes on: the quotations are checked by
data/fetch/verify_web_quotes.py, and the data snapshots are rebuilt from the documents and compared. Without --write a
difference stops the run. Then each quotation of a PDF is found on the one PDF page its juan column gives (pdftotext
with and without -layout, normalized as verify_web_quotes does); verify_web_quotes checks every quotation against the
whole document, and checks/check_ch76.py runs last.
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
from verify_web_quotes import fetch, normalize  # noqa: E402

ROOT = HERE.parents[1]
SNAP = ROOT / "data" / "snapshots"
FETCH = "data/fetch/hierarchy76.py"
DATED = ("html", "json", "csv", "zip")
FACTS, FX, CUSTODY = "hierarchy76_facts", "hierarchy76_fx", "hierarchy76_custody"
FX_KEY, H41_KEY = "bis_fx76", "h41_64"
# the BIS series: A.U.A.B.5J.A.5J.A.<currency>.TO1.A.A.3.C (annual; turnover; all instruments; foreign exchange; all
# reporting countries; all counterparties; all currencies against; net-net basis)
FX_KEY_TAIL = ("A", "U", "A", "B", "5J", "A", "5J", "A", None, "TO1", "A", "A", "3", "C")
CURRENCIES = ("TO1", "USD", "EUR", "JPY", "GBP", "CNY", "RUB")
FX_YEARS = tuple(range(2001, 2026, 3))
# H.4.1, memorandum items: custody holdings for foreign official and international accounts
H41_SERIES = (("RESH4FG_N.WW", "treasury"), ("RESH4F_N.WW", "total"))
H41_DAYS = ("2007-07-04", "2026-12-09")


def meta(name: str) -> dict:
    return json.loads((SNAP / f"{name}.json").read_text(encoding="utf-8"))


def documents() -> dict[str, dict]:
    """Every document of the three snapshots: key -> url, format, sha256."""
    out: dict[str, dict] = {}
    for name, field in ((FACTS, "sources"), (FX, "documents"), (CUSTODY, "documents")):
        m = meta(name)
        assert m["fetch"] == FETCH, name
        for key, src in m[field].items():
            if key in out:
                assert (out[key]["url"], out[key]["sha256"]) == (src["url"], src["sha256"]), key
            out[key] = src
    return out


def table(header: list[str], rows: list[tuple]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(header)
    w.writerows(rows)
    return buf.getvalue()


def fx(path: Path) -> str:
    """year, currency, turnover: the BIS figures as printed (millions of US dollars a day), every survey of FX_YEARS."""
    rows = list(csv.DictReader(path.open(encoding="utf-8")))
    dims = ("FREQ", "DER_TYPE", "DER_INSTR", "DER_RISK", "DER_REP_CTY", "DER_SECTOR_CPY", "DER_CPC", "DER_SECTOR_UDL",
            "DER_CURR_LEG1", "DER_CURR_LEG2", "DER_ISSUE_MAT", "DER_RATING", "DER_EX_METHOD", "DER_BASIS")
    got: dict[tuple[int, str], str] = {}
    for r in rows:
        for dim, want in zip(dims, FX_KEY_TAIL):
            assert want is None or r[dim] == want, (dim, r[dim])
        assert r["UNIT_MEASURE"] == "USD" and r["UNIT_MULT"] == "6", r
        y = int(r["TIME_PERIOD"])
        if r["OBS_VALUE"] == "NaN":
            assert r["OBS_STATUS"] == "M" and y not in FX_YEARS, r            # the years between the surveys
            continue
        assert re.fullmatch(r"\d+\.\d+", r["OBS_VALUE"]), r
        if y in FX_YEARS:
            got[(y, r["DER_CURR_LEG1"])] = r["OBS_VALUE"]
    assert sorted(got) == sorted((y, c) for y in FX_YEARS for c in CURRENCIES), "a survey or a currency is missing"
    return table(["year", "currency", "turnover"], [(y, c, got[(y, c)]) for y in FX_YEARS for c in CURRENCIES])


def custody(path: Path) -> str:
    """date, treasury, total: the Wednesday levels as the XML prints them (millions of dollars), every week of H41_DAYS;
    each series keeps its short description (see 'definitions' in the snapshot's .json)."""
    with zipfile.ZipFile(path) as z:
        xml = z.read("H41_data.xml").decode("utf-8")
    defs = meta(CUSTODY)["definitions"]
    cols: dict[str, dict[str, str]] = {}
    for code, col in H41_SERIES:
        m = re.search(r'<kf:Series [^>]*SERIES_NAME="' + re.escape(code) + r'"[^>]*>(.*?)</kf:Series>', xml, re.S)
        assert m, code
        body = m.group(1)
        short = re.search(r"Short Description</common:AnnotationType>\s*<common:AnnotationText>([^<]*)<", body)
        assert short and short.group(1) == defs[code], (code, short and short.group(1))
        obs = re.findall(r'<frb:Obs OBS_STATUS="(\w+)" OBS_VALUE="([^"]+)" TIME_PERIOD="(\d{4}-\d\d-\d\d)" />', body)
        assert len(obs) == body.count("<frb:Obs"), f"an observation of {code} was not read"
        got = {}
        for status, value, day in obs:
            assert status == "A" and re.fullmatch(r"\d+", value), (code, day, status, value)
            if day < H41_DAYS[0]:
                assert value == "0", (code, day)                             # the weeks before the line begins
            elif day <= H41_DAYS[1]:
                assert value != "0", (code, day)
                got[day] = value
        assert min(got) == H41_DAYS[0] and max(got) == H41_DAYS[1], code
        cols[col] = got
    days = sorted(cols["treasury"])
    assert sorted(cols["total"]) == days
    return table(["date", *(c for _, c in H41_SERIES)], [(d, *(cols[c][d] for _, c in H41_SERIES)) for d in days])


def page_text(path: Path, page: int) -> str:
    """The text of one PDF page, read with and without -layout."""
    runs = [subprocess.run(["pdftotext", "-enc", "UTF-8", "-f", str(page), "-l", str(page), *opt, str(path), "-"],
                           capture_output=True, text=True, check=True).stdout for opt in ([], ["-layout"])]
    return "\n\f\n".join(runs)


def facts(paths: dict[str, Path]) -> None:
    m = meta(FACTS)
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
                cache[k] = normalize(page_text(paths[key], k[1]))
            assert normalize(r["quote"]) in cache[k], f"{r['id']}: not on PDF p. {k[1]} of {key}"
            on_page += 1
        else:
            assert src["format"] in DATED and r["juan"] in ("web page", "authority record"), (r["id"], r["juan"])
            other += 1
    print(f"ok {on_page} quotations on their PDF page, {other} on a web page or in a record "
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
    built = {FX: fx(paths[FX_KEY]), CUSTODY: custody(paths[H41_KEY])}
    for name, text in built.items():
        out = SNAP / f"{name}.csv"
        if write:
            out.write_text(text, encoding="utf-8")
            print(f"wrote {out.relative_to(ROOT)} ({text.count(chr(10)) - 1} rows)")
        else:
            assert out.read_text(encoding="utf-8") == text, f"{name}.csv differs from the documents"
            print(f"ok {name}.csv matches the documents ({text.count(chr(10)) - 1} rows)")
    facts(paths)
    subprocess.run([sys.executable, str(HERE / "verify_web_quotes.py"), str(SNAP / f"{FACTS}.csv")]
                   + (["--offline"] if offline else []), check=True)
    subprocess.run([sys.executable, str(ROOT / "checks" / "check_ch76.py")], check=True)


if __name__ == "__main__":
    main("--offline" in sys.argv[1:], "--write" in sys.argv[1:])
