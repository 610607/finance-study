"""The sources of Chapter 62: download them into the web cache, compare their hashes, rebuild the data snapshots, check.

    python3 data/fetch/moderation62.py              # download what is missing from WEB_CACHE, compare, then check
    python3 data/fetch/moderation62.py --offline    # use the cache only
    python3 data/fetch/moderation62.py --write      # also rewrite the five data snapshots from the documents

Six snapshots:
  moderation_facts    the quotations of the chapter's sources with their page: Bernanke's remarks of 20 February 2004
                      and 10 March 2005 and Greenspan's of 5 December 1996, 30 August 2002 and 16 February 2005 (pages of
                      the Federal Reserve Board's website); Stock and Watson (2003); Kahn, McConnell and Perez-Quiros
                      (2002); Blanchard and Simon (2001); Ahmed, Levin and Wilson (2002); Bernanke and Gertler (1999);
                      Rajan (2005); Kohn (2005); Obstfeld and Rogoff (2009); Borio and Disyatat (2011); Borio and Lowe
                      (2002); Shiller's data page
  moderation_us       the BEA's national accounts (NipaDataQ.txt and SeriesRegister.txt), 1947Q1-2007Q4: real GDP
                      (A191RX) and the implicit price deflator of GDP (A191RD)
  moderation_rates    the Federal Reserve Board's H.15 (the data download of the release, one zip), 1999-01 to 2007-12:
                      the monthly averages of the federal funds effective rate (RIFSPFF_N.M) and of the 10-year Treasury
                      constant maturity yield (RIFLGFCY10_N.M)
  moderation_wdi      the World Bank's API: the current account balance in US dollars (BN.CAB.XOKA.CD) and in per cent of
                      GDP (BN.CAB.XOKA.GD.ZS) and total reserves including gold (FI.RES.TOTL.CD), for the United States,
                      China, Germany, Japan, Saudi Arabia, Russia, Korea and the world, 1990-2007
  moderation_shiller  Shiller's workbook ie_data.xls, 1881-01 to 2007-12: the S&P composite price, its dividend, the
                      10-year rate GS10, the real price and the cyclically adjusted price-earnings ratio (CAPE)
  moderation_home     Shiller's workbook Fig3-1.xls, 1890-2007: his real home price index (annual to 1952, monthly from
                      January 1953)

Chapter 62 also reads rows of other snapshots (Dooley, Folkerts-Landau and Garber in external_facts, Blanchard and Gali in
oil_facts, the records of Bernanke, Greenspan, Taylor and Keynes, and the Board's website policy in latamdebt_facts); the
scripts named in their .json fetch and check them.

The .json of moderation_facts lists every document with a URL and the SHA-256 of the copy read; the data snapshots list
theirs under "documents". This script fetches each into the cache with verify_web_quotes.fetch (documents only; no
program that comes with a download is run; no macro of a workbook is run: pandas reads its cells). A PDF whose hash
differs stops the run. A web page, an API answer, a BEA file, the H.15 zip or one of Shiller's workbooks (DATED: they
carry the day's scripts, data revisions and monthly updates) is reported and the run goes on: the quotations are checked
by data/fetch/verify_web_quotes.py, and the data snapshots are rebuilt from the documents and compared. Without --write a
difference stops the run. Then:

1. each quotation of a PDF is found on the one PDF page its juan column gives (pdftotext with and without -layout,
   normalized as verify_web_quotes does), and no row quotes an e-mail address;
2. data/fetch/verify_web_quotes.py checks every quotation against the whole document, and checks/check_ch62.py runs last.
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

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from verify_web_quotes import fetch, normalize  # noqa: E402

ROOT = HERE.parents[1]
SNAP = ROOT / "data" / "snapshots"
FETCH = "data/fetch/moderation62.py"
DATED = ("html", "json", "csv", "zip", "xls")
FACTS, US, RATES, WDI, STOCKS, HOMES = ("moderation_facts", "moderation_us", "moderation_rates", "moderation_wdi",
                                        "moderation_shiller", "moderation_home")
# (BEA series code, its label, metric and one table:line in SeriesRegister.txt)
SERIES = (("A191RX", "Gross domestic product", "Chained Dollars", "T10106:1"),
          ("A191RD", "Gross domestic product", "Chained Dollar IPDs", "T10109:1"))
FIRST_Q, LAST_Q = 1947, 2007
H15_KEY, H15_MEMBER = "h15_62", "H15_data.xml"
H15_SERIES = (("RIFSPFF_N.M", "ff"), ("RIFLGFCY10_N.M", "gs10"))
FIRST_M, LAST_M = 1999, 2007
WDI_KEYS = {"wdica_62": "BN.CAB.XOKA.CD", "wdicag_62": "BN.CAB.XOKA.GD.ZS", "wdires_62": "FI.RES.TOTL.CD"}
WDI_COUNTRIES = ("USA", "CHN", "DEU", "JPN", "SAU", "RUS", "KOR", "WLD")
WDI_YEARS = range(1990, 2008)
WDI_TOTAL = 144                                     # 8 economies x 18 years
# Shiller's ie_data.xls, sheet Data: the column, its heading (the words of rows 1-8 joined) and the snapshot's name
STOCK_COLS = ((0, "Date", "date"), (1, "S&P Comp. P", "price"), (2, "Dividend D", "dividend"),
              (6, "Long Interest Rate GS10", "gs10"), (7, "Real Price", "real_price"),
              (12, "Cyclically Adjusted Price Earnings Ratio P/E10 or CAPE", "cape"))
FIRST_S, LAST_S = 1881, 2007
FIRST_H, LAST_H, MONTHLY_FROM = 1890, 2007, 1953


def meta(name: str) -> dict:
    return json.loads((SNAP / f"{name}.json").read_text(encoding="utf-8"))


def documents() -> dict[str, dict]:
    """Every document of the six snapshots: key -> url, format, sha256."""
    out: dict[str, dict] = {}
    for name, field in ((FACTS, "sources"), (US, "documents"), (RATES, "documents"), (WDI, "documents"),
                        (STOCKS, "documents"), (HOMES, "documents")):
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


def us(paths: dict[str, Path]) -> str:
    """date (the first day of the quarter), A191RX, A191RD: every quarter from 1947Q1 to 2007Q4, the BEA's values as
    its file prints them without the thousands separators. The register must still name each code as above."""
    with paths["bearg_62"].open(encoding="utf-8") as fh:
        register = {r["%SeriesCode"]: r for r in csv.DictReader(fh)}
    for code, label, metric, line in SERIES:
        r = register[code]
        assert (r["SeriesLabel"], r["MetricName"], r["CalculationType"]) == (label, metric, "Level"), (code, r)
        assert line in r["TableId:LineNo"].split("|"), (code, r["TableId:LineNo"])
    codes = {s[0] for s in SERIES}
    cols: dict[str, dict[str, str]] = {c: {} for c in codes}
    with paths["beaq_62"].open(encoding="utf-8") as fh:
        rd = csv.reader(fh)
        assert next(rd) == ["%SeriesCode", "Period", "Value"]
        for code, period, value in rd:
            if code in codes:
                assert period not in cols[code], (code, period)
                cols[code][period] = value
    rows = []
    for year in range(FIRST_Q, LAST_Q + 1):
        for q in range(1, 5):
            vals = []
            for code, *_ in SERIES:
                v = cols[code][f"{year}Q{q}"]
                assert re.fullmatch(r"-?[\d,]+(\.\d+)?", v), (code, year, q, v)
                vals.append(v.replace(",", ""))
            rows.append((f"{year}-{3 * q - 2:02d}-01", *vals))
    return table(["date", *(s[0] for s in SERIES)], rows)


def rates(path: Path) -> str:
    """date (the first day of the month), ff, gs10: the monthly averages of the two H.15 series as the XML prints them
    (TIME_PERIOD is the last day of the month), 1999-01 to 2007-12. Each series must keep its short description and
    every one of its observations must be read."""
    with zipfile.ZipFile(path) as z:
        xml = z.read(H15_MEMBER).decode("utf-8")
    defs = meta(RATES)["definitions"]
    got: dict[str, dict[tuple[int, int], str]] = {}
    for name, short_name in H15_SERIES:
        m = re.search(r'<kf:Series [^>]*SERIES_NAME="' + re.escape(name) + r'"[^>]*>(.*?)</kf:Series>', xml, re.S)
        assert m, name
        body = m.group(1)
        short = re.search(r"Short Description</common:AnnotationType>\s*<common:AnnotationText>([^<]*)<", body)
        assert short and short.group(1) == defs[name], (name, short and short.group(1))
        obs = re.findall(r'<frb:Obs OBS_STATUS="A" OBS_VALUE="([^"]+)" TIME_PERIOD="(\d{4})-(\d{2})-\d{2}" />', body)
        assert len(obs) == body.count("<frb:Obs"), f"an observation of {name} was not read"
        got[short_name] = {(int(y), int(mo)): v for v, y, mo in obs}
    rows = []
    for year in range(FIRST_M, LAST_M + 1):
        for month in range(1, 13):
            vals = [got[s][(year, month)] for _, s in H15_SERIES]
            assert all(re.fullmatch(r"\d+\.\d\d", v) for v in vals), (year, month, vals)
            rows.append((f"{year}-{month:02d}-01", *vals))
    return table(["date", *(s for _, s in H15_SERIES)], rows)


def wdi(paths: dict[str, Path]) -> str:
    """indicator, countrycode, country, year, value: the observations of the three API answers that are not empty."""
    defs = meta(WDI)["definitions"]
    out = []
    for key, ind in WDI_KEYS.items():
        head, rows = json.loads(paths[key].read_text(encoding="utf-8"))
        assert head["pages"] == 1 and int(head["total"]) == WDI_TOTAL == len(rows), (key, head)
        for r in rows:
            assert r["indicator"]["id"] == ind and r["indicator"]["value"] == defs[ind], r["indicator"]
            assert r["countryiso3code"] in WDI_COUNTRIES and int(r["date"]) in WDI_YEARS, r
            if r["value"] is not None:
                out.append((ind, r["countryiso3code"], r["country"]["value"], int(r["date"]), repr(float(r["value"]))))
    return table(["indicator", "countrycode", "country", "year", "value"], sorted(out, key=lambda t: (t[0], t[1], t[3])))


def month_of(stamp: float) -> tuple[int, int]:
    """Shiller writes October as .1 (1999.1 is October 1999, 1999.01 January)."""
    year = int(stamp)
    return year, int(round((stamp - year) * 100))


def stocks(path: Path) -> str:
    """date (the first day of the month), price, dividend, gs10, real_price, cape: the cells of the sheet Data, rounded
    to ten significant figures (Excel's floating values; the printed ones have at most eight), 1881-01 to 2007-12. The
    headings must be as above."""
    sheet = pd.read_excel(path, sheet_name="Data", header=None)
    for col, heading, _ in STOCK_COLS:
        cells = sheet.iloc[1:8, col] if col else sheet.iloc[7:8, col]     # column A above row 8 holds the title
        words = " ".join(str(v).strip() for v in cells if pd.notna(v) and str(v).strip())
        assert words == heading, (col, words)
    data = sheet.iloc[8:]
    rows, seen = [], set()
    for _, r in data.iterrows():
        stamp = pd.to_numeric(r[0], errors="coerce")
        if pd.isna(stamp):
            continue
        year, month = month_of(float(stamp))
        assert 1 <= month <= 12 and (year, month) not in seen, (stamp, year, month)
        seen.add((year, month))
        if not FIRST_S <= year <= LAST_S:
            continue
        vals = []
        for col, _, name in STOCK_COLS[1:]:
            v = float(r[col])
            assert v == v, (year, month, name)                   # no empty cell in 1881-2007
            vals.append(f"{v:.10g}")
        rows.append((f"{year}-{month:02d}-01", *vals))
    assert len(rows) == 12 * (LAST_S - FIRST_S + 1), len(rows)
    return table(["date", *(c[2] for c in STOCK_COLS[1:])], rows)


def homes(path: Path) -> str:
    """year, month (empty for the annual values to 1952), index: Shiller's real home price index (column 0, the date;
    column 1, the index), 1890-2007. A monthly date is year + (month - 0.5)/12."""
    sheet = pd.read_excel(path, sheet_name="Data", header=None)
    head = [" ".join(str(sheet.iloc[i, c]) for i in (3, 4, 5, 6)) for c in (0, 1)]
    assert head == ["nan nan nan Date", "Real Home Price Index"], head
    rows = []
    for t, v in zip(pd.to_numeric(sheet.iloc[7:, 0], errors="coerce"), pd.to_numeric(sheet.iloc[7:, 1], errors="coerce")):
        if pd.isna(t) or pd.isna(v):
            continue
        year = int(t)
        if year > LAST_H:
            break
        if year < MONTHLY_FROM:
            assert t == year, t
            rows.append((year, "", f"{v:.10g}"))
        else:
            month = round((t - year) * 12 + 0.5)
            assert 1 <= month <= 12 and abs(t - (year + (month - 0.5) / 12)) < 1e-6, t
            rows.append((year, month, f"{v:.10g}"))
    assert len(rows) == (MONTHLY_FROM - FIRST_H) + 12 * (LAST_H - MONTHLY_FROM + 1), len(rows)
    assert rows[0][0] == FIRST_H and float(rows[0][2]) == 100, rows[0]
    return table(["year", "month", "index"], rows)


def page_text(path: Path, page: int) -> str:
    """The text of one PDF page, read with and without -layout."""
    runs = [subprocess.run(["pdftotext", "-enc", "UTF-8", "-f", str(page), "-l", str(page), *opt, str(path), "-"],
                           capture_output=True, text=True, check=True).stdout for opt in ([], ["-layout"])]
    return "\n\f\n".join(runs)


def pdf_page(juan: str) -> int | None:
    m = re.search(r"PDF p\. (\d+)", juan)
    return int(m.group(1)) if m else None


def facts(paths: dict[str, Path]) -> None:
    m = meta(FACTS)
    rows = list(csv.DictReader((SNAP / f"{FACTS}.csv").open(encoding="utf-8")))
    on_page = web = 0
    for r in rows:
        assert "@" not in r["quote"] + r["note"], r["id"]          # no e-mail address is quoted
        src = m["sources"][r["file"]]
        if src["format"] == "pdf":
            page = pdf_page(r["juan"])
            assert page, (r["id"], r["juan"])
            assert normalize(r["quote"]) in normalize(page_text(paths[r["file"]], page)), \
                f"{r['id']}: not on PDF p. {page} of {r['file']}"
            on_page += 1
        else:
            assert src["format"] == "html" and r["juan"] == "web page", (r["id"], src["format"], r["juan"])
            web += 1
    print(f"ok {on_page} quotations on their PDF page, {web} on web pages (checked by verify_web_quotes)")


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
    built = {US: us(paths), RATES: rates(paths[H15_KEY]), WDI: wdi(paths),
             STOCKS: stocks(paths["shiller_62"]), HOMES: homes(paths["shillerhp_62"])}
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
    subprocess.run([sys.executable, str(ROOT / "checks" / "check_ch62.py")], check=True)


if __name__ == "__main__":
    main("--offline" in sys.argv[1:], "--write" in sys.argv[1:])
