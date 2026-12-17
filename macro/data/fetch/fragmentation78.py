"""The sources of Chapter 78: download them into the web cache, compare their hashes, rebuild the data snapshots, check.

    python3 data/fetch/fragmentation78.py              # download what is missing from WEB_CACHE, compare, then check
    python3 data/fetch/fragmentation78.py --offline    # use the cache only
    python3 data/fetch/fragmentation78.py --write      # also rewrite the three data snapshots from the documents

Four snapshots:
  fragmentation78_facts    the quotations of the chapter's sources with their page: Executive Orders 14257 (2 April
                           2025) and 14266 (9 April 2025) and Proclamation 11012 (20 February 2026) in the Federal
                           Register; the Supreme Court's opinion in Learning Resources, Inc. v. Trump (20 February
                           2026); the speeches of Powell (22 August 2025), Waller (17 July 2025) and Barr (9 October
                           2025) and the Board's biographies of Waller and Barr; Nelson's FEDS paper 2025-037 on
                           "look through"; Amiti, Redding and Weinstein's CEP Discussion Paper 1603 (2019); Gopinath
                           and Neiman's BFI Working Paper 2025-151; Alfaro and Chor's Jackson Hole paper (2023); the
                           WTO's World Trade Report 2023 (section A); the Council of Economic Advisers' note of July
                           2025 on imported goods; Lagarde's speech of 30 September 2025; the statistical communique of
                           China's National Bureau of Statistics for 2025; the Library of Congress's records of
                           Christopher Waller, Brett Kavanaugh and Michael S. Barr
  fragmentation78_trade    the Census Bureau's pages of U.S. trade in goods by country (World, China, Mexico,
                           Vietnam): exports and imports, millions of dollars, not seasonally adjusted, every month of
                           2016-2026 the pages print and the TOTAL row of each year
  fragmentation78_customs  the Monthly Treasury Statement, table 4, the line Customs Duties: gross receipts, refunds and
                           net receipts of each month, dollars, October 2016 to November 2026
  fragmentation78_dollar   the Federal Reserve's G.5 (H.10 release): the nominal broad dollar index, monthly averages,
                           January 2016 to November 2026

Each document is fetched into the cache with verify_web_quotes.fetch. A PDF whose hash differs stops the run. The web
pages, the records and the data files (DATED) are reported and the run goes on: the quotations are checked by
data/fetch/verify_web_quotes.py, and the data snapshots are rebuilt from the documents and compared. Without --write a
difference stops the run. Then each quotation of a PDF is found on the one PDF page its juan column gives (pdftotext
with and without -layout, normalized as verify_web_quotes does); verify_web_quotes checks every quotation against the
whole document, and checks/check_ch78.py runs last.
"""
from __future__ import annotations

import csv
import html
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
FETCH = "data/fetch/fragmentation78.py"
DATED = ("html", "json", "csv")
FACTS, TRADE, CUSTOMS, DOLLAR = ("fragmentation78_facts", "fragmentation78_trade", "fragmentation78_customs",
                                 "fragmentation78_dollar")
# the Census Bureau's country pages: key -> the partner's name in the page's headings
PARTNERS = {"census_world78": "World", "census_china78": "China", "census_mexico78": "Mexico",
            "census_vietnam78": "Vietnam"}
YEARS = tuple(range(2016, 2027))
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December")
MTS_KEY, G5_KEY = "mts_customs78", "g5_dollar78"
MTS_FIELDS = ("current_month_gross_rcpt_amt", "current_month_refund_amt", "current_month_net_rcpt_amt")
MTS_MONTHS = ("2016-10", "2026-11")
G5_SERIES, G5_MONTHS = "JRXWTFB_N.M", ("2016-01", "2026-11")


def meta(name: str) -> dict:
    return json.loads((SNAP / f"{name}.json").read_text(encoding="utf-8"))


def documents() -> dict[str, dict]:
    """Every document of the four snapshots: key -> url, format, sha256."""
    out: dict[str, dict] = {}
    for name, field in ((FACTS, "sources"), (TRADE, "documents"), (CUSTOMS, "documents"), (DOLLAR, "documents")):
        m = meta(name)
        assert m["fetch"] == FETCH, name
        for key, src in m[field].items():
            assert key not in out, key
            out[key] = src
    return out


def table(header: list[str], rows: list[tuple]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(header)
    w.writerows(rows)
    return buf.getvalue()


def number(cell: str) -> str:
    """A figure as the page prints it, without the thousands separators."""
    s = re.sub(r"<[^>]*>", "", cell).strip().replace(",", "")
    assert re.fullmatch(r"-?\d+\.\d", s), cell
    return s


def census(key: str, path: Path) -> list[tuple]:
    """partner, year, month (1-12, or 'total' for the TOTAL row), exports, imports: each table of YEARS on the page."""
    page = html.unescape(path.read_text(encoding="utf-8", errors="replace"))
    name = PARTNERS[key]
    out = []
    for y in YEARS:
        heads = re.findall(rf"<h3 class='hi-litehead'>{y} : U\.S\. trade in goods with {name}(?:, Not Seasonally Adjusted)? </h3>",
                           page)
        assert len(heads) == 1, (key, y)
        body = page.split(heads[0], 1)[1].split("</table>", 1)[0]
        assert "All figures are in millions of U.S. dollars on a nominal basis, not seasonally adjusted" in body, (key, y)
        rows = re.findall(r"<td id='row\d+'>(.*?)</td>\s*<td[^>]*>(.*?)</td>\s*<td[^>]*>(.*?)</td>\s*<td[^>]*>(.*?)</td>",
                          body, re.S)
        months: dict[int, tuple[str, str]] = {}
        total = None
        for label, exp, imp, bal in rows:
            words = re.sub(r"<[^>]*>", " ", label).split()
            e, i, b = number(exp), number(imp), number(bal)
            assert abs(float(e) - float(i) - float(b)) < 0.15, (key, y, words)      # exports - imports = balance
            if words[0] == "TOTAL":
                assert words == ["TOTAL", str(y)] and total is None, (key, y, words)
                total = (e, i)
            else:
                assert len(words) == 2 and words[1] == str(y) and words[0] in MONTHS, (key, y, words)
                m = MONTHS.index(words[0]) + 1
                assert m not in months and m == len(months) + 1, (key, y, m)       # the months in order, none missing
                months[m] = (e, i)
        assert total and len(months) == (10 if y == 2026 else 12), (key, y, len(months))
        for col in (0, 1):                                                          # details may not equal totals
            assert abs(sum(float(v[col]) for v in months.values()) - float(total[col])) < 1.0, (key, y, col)
        out += [(name, y, m, *v) for m, v in months.items()] + [(name, y, "total", *total)]
    return out


def trade(paths: dict[str, Path]) -> str:
    rows = [r for key in PARTNERS for r in census(key, paths[key])]
    return table(["partner", "year", "month", "exports", "imports"], rows)


def customs(path: Path) -> str:
    """month, gross, refund, net: the line Customs Duties of MTS table 4, dollars as the API prints them."""
    d = json.loads(path.read_text(encoding="utf-8"))
    assert d["meta"]["count"] == len(d["data"]) and d["links"]["next"] is None, "a page of the API was not read"
    out, last = [], None
    for r in d["data"]:
        assert r["classification_desc"] == "Customs Duties", r
        month = r["record_date"][:7]
        assert last is None or month > last, month
        last = month
        g, f, n = (r[k] for k in MTS_FIELDS)
        for v in (g, f, n):
            assert re.fullmatch(r"-?\d+\.\d\d", v), r
        assert abs(float(g) - float(f) - float(n)) < 0.02, r                        # gross - refunds = net
        out.append((month, g, f, n))
    assert (out[0][0], out[-1][0]) == MTS_MONTHS and len(out) == 122, (out[0][0], out[-1][0], len(out))
    return table(["month", "gross", "refund", "net"], out)


def dollar(path: Path) -> str:
    """month, broad: the nominal broad dollar index as the G.5 file prints it."""
    lines = list(csv.reader(path.open(encoding="utf-8")))
    assert lines[0][1] == "Broad Dollar Index -- Nominal, Monthly" and lines[5] == ["Time Period", G5_SERIES,
                                                                                     "JRXWTFN_N.M", "JRXWTFO_N.M"], lines[:6]
    out = []
    for row in lines[6:]:
        month, value = row[0], row[1]
        assert re.fullmatch(r"\d{4}-\d\d", month) and re.fullmatch(r"\d+\.\d{4}", value), row
        if G5_MONTHS[0] <= month <= G5_MONTHS[1]:
            out.append((month, value))
    assert (out[0][0], out[-1][0]) == G5_MONTHS and len(out) == 131, len(out)
    return table(["month", "broad"], out)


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
    built = {TRADE: trade(paths), CUSTOMS: customs(paths[MTS_KEY]), DOLLAR: dollar(paths[G5_KEY])}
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
    subprocess.run([sys.executable, str(ROOT / "checks" / "check_ch78.py")], check=True)


if __name__ == "__main__":
    main("--offline" in sys.argv[1:], "--write" in sys.argv[1:])
