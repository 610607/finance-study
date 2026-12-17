"""The pandemic and the fiscal response for Chapter 73: US personal income, saving and real GDP (BEA), unemployment
rates and real GDP (Eurostat), German short-time work (Statistik der Bundesagentur fuer Arbeit) and US federal
receipts, outlays and deficits by fiscal year (Treasury, Monthly Treasury Statement).

    python3 data/fetch/pandemic_series.py          # download the files and write the snapshot
    python3 data/fetch/pandemic_series.py DIR      # keep the downloads in DIR; files already there are read, not
                                                   # downloaded again

Writes data/snapshots/pandemic_series.csv (columns series, country, period, value) and prints the SHA-256 of each
download (recorded in data/snapshots/pandemic_series.json). Series:
  BEA, flat files of the NIPA release (apps.bea.gov/national/Release/TXT/: NipaDataM.txt, NipaDataQ.txt and
  SeriesRegister.txt), from 2019; the label of every code is checked in SeriesRegister.txt:
    income       A065RC  Personal income (table 2.6, line 1), millions of dollars, monthly, seasonally adjusted at
                         annual rates
    wages        A034RC  Wages and salaries (line 3)
    benefits     A063RC  Government social benefits to persons (line 17)
    ui           W825RC  Unemployment insurance (line 21)
    benefits_oth W827RC  Other (line 23: government social benefits other than social security, Medicare, Medicaid,
                         unemployment insurance and veterans' benefits)
    dpi          A067RC  Disposable personal income (line 27)
    pce          DPCERC  Personal consumption expenditures (line 29)
    saving_rate  A072RC  Personal saving as a percentage of disposable personal income (line 35)
    gdp_real     A191RX  Gross domestic product, millions of chained (2017) dollars, quarterly (table 1.1.6, line 1)
    gdp_growth   A191RL  Gross domestic product, real, percent change at an annual rate, quarterly (table 1.1.1, line 1)
  Eurostat (API, JSON-stat; "Reuse ... is authorised provided the source is acknowledged"):
    unemp        une_rt_m, monthly, seasonally adjusted, total, percentage of the labour force, US, DE and JP, from
                 2019-01
    gdp_real     namq_10_gdp, quarterly, chain-linked volumes (2010), million euro, seasonally and calendar adjusted,
                 GDP, DE and EA20, from 2019-Q1
  Statistik der Bundesagentur fuer Arbeit, "Angezeigte und realisierte Kurzarbeit" (workbook, Zeitreihe; "Daten und
  Tabellen duerfen uneingeschraenkt verwendet werden ... mit Quellenangabe"), Germany, monthly, from 2008-01:
    kug_workers  Tabelle 2 (sheet "Kurzarbeit ab 1992"), Kurzarbeiter, all kinds of short-time work
    kug_firms    the same table, Betriebe
    kug_fte      the same table, Beschaeftigungsaequivalent (full-time equivalents of the hours lost)
    kug_rate     Tabelle 9 (sheet "KuGQuote_polGeb"), konjunkturelle Kurzarbeiterquote: cyclical short-time workers as a
                 percentage of employees subject to social insurance
  Treasury, Fiscal Data API, Monthly Treasury Statement table 1, the September statement of each fiscal year, the
  line "Year-to-Date" under "FY <year>", billions of dollars:
    fy_receipts, fy_outlays, fy_deficit (deficit positive), US, FY2019 to FY2026
The BEA files and the BA workbook are replaced at each release, so a later download can differ (revisions); the
snapshot keeps the values as downloaded on the date in its .json. Modeled on data/fetch/bis_china_credit.py.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
SNAP = HERE.parent / "snapshots"
BEA = "https://apps.bea.gov/national/Release/TXT/"
ESTAT = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"
BA = ("https://statistik.arbeitsagentur.de/Statistikdaten/Detail/Aktuell/iiia7/kurzarbeit-zr2/"
      "kurzarbeit-zr2-dwolkraa-0-xlsm.xlsm?__blob=publicationFile&v=1")
MTS = ("https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/mts/mts_table_1"
       "?filter=record_date:in:({dates})&page%5Bsize%5D=1000")
FILES = {
    "NipaDataM.txt": BEA + "NipaDataM.txt",
    "NipaDataQ.txt": BEA + "NipaDataQ.txt",
    "SeriesRegister.txt": BEA + "SeriesRegister.txt",
    "une_rt_m.json": ESTAT + ("une_rt_m?format=JSON&lang=EN&geo=US&geo=DE&geo=JP&s_adj=SA&age=TOTAL&sex=T&unit=PC_ACT"
                              "&sinceTimePeriod=2019-01"),
    "namq_10_gdp.json": ESTAT + ("namq_10_gdp?format=JSON&lang=EN&geo=DE&geo=EA20&unit=CLV10_MEUR&s_adj=SCA"
                                 "&na_item=B1GQ&sinceTimePeriod=2019-Q1"),
    "kurzarbeit.xlsm": BA,
    "mts_table_1.json": MTS.format(dates=",".join(f"{y}-09-30" for y in range(2019, 2027))),
}
MONTHLY = [("income", "A065RC", "Equals: Personal income", "T20600:1"),
           ("wages", "A034RC", "Wages and salaries", "T20600:3"),
           ("benefits", "A063RC", "Government social benefits to persons", "T20600:17"),
           ("ui", "W825RC", "Unemployment insurance", "T20600:21"),
           ("benefits_oth", "W827RC", "Other", "T20600:23"),
           ("dpi", "A067RC", "Disposable personal income", "T20600:27"),
           ("pce", "DPCERC", "Personal consumption expenditures", "T20600:29"),
           ("saving_rate", "A072RC", "Personal saving as a percentage of disposable personal income", "T20600:35")]
QUARTERLY = [("gdp_real", "A191RX", "Gross domestic product", "T10106:1"),
             ("gdp_growth", "A191RL", "Gross domestic product", "T10101:1")]
GERMAN_MONTHS = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober",
                 "November", "Dezember"]


def fetch(name: str, folder: Path) -> bytes:
    path = folder / name
    if not path.exists():
        req = urllib.request.Request(FILES[name], headers={"User-Agent": "curl/8"})
        for attempt in range(4):
            try:
                with urllib.request.urlopen(req, timeout=300) as r:
                    path.write_bytes(r.read())
                break
            except urllib.error.URLError:
                if attempt == 3:
                    raise
                time.sleep(2 ** (attempt + 1))
    data = path.read_bytes()
    print(f"{name}: {len(data)} bytes, sha256 {hashlib.sha256(data).hexdigest()}")
    return data


def number(s: str) -> float:
    return float(s.replace(",", ""))


def bea(folder: Path, out: list) -> None:
    reg = {}
    for row in csv.reader(io.StringIO(fetch("SeriesRegister.txt", folder).decode("utf-8"))):
        if row and not row[0].startswith("%"):
            reg[row[0]] = (row[1], row[5].split("|"))
    for kind, table, first in (("M", MONTHLY, "2019M01"), ("Q", QUARTERLY, "2019Q1")):
        want = {code: (col, label, line) for col, code, label, line in table}
        for code, (col, label, line) in want.items():
            assert reg[code][0] == label and line in reg[code][1], (code, reg[code])
        text = fetch(f"NipaData{kind}.txt", folder).decode("utf-8")
        for row in csv.reader(io.StringIO(text)):
            if row and row[0] in want and row[1] >= first:
                period = row[1].replace("M", "-") if kind == "M" else row[1][:4] + "-" + row[1][4:]
                out.append((want[row[0]][0], "US", period, number(row[2])))


def eurostat(name: str, series: str, folder: Path, out: list) -> None:
    d = json.loads(fetch(name, folder))
    dims, size = d["id"], d["size"]
    assert dims[-2:] == ["geo", "time"] and all(n == 1 for n in size[:-2]), (dims, size)
    geo = {i: k for k, i in d["dimension"]["geo"]["category"]["index"].items()}
    time_ = {i: k for k, i in d["dimension"]["time"]["category"]["index"].items()}
    labels = {k: list(v["category"]["label"].values())[0] for k, v in d["dimension"].items() if k not in ("geo", "time")}
    if series == "unemp":
        assert labels["unit"] == "Percentage of population in the labour force" and labels["s_adj"].startswith(
            "Seasonally adjusted"), labels
    else:
        assert labels["unit"] == "Chain linked volumes (2010), million euro" and labels["na_item"].startswith(
            "Gross domestic product"), labels
    nt = len(time_)
    for k, v in d["value"].items():
        g, t = divmod(int(k), nt)
        out.append((series, geo[g], time_[t].replace("-Q", "-Q"), float(v)))


def month_of(label) -> str | None:
    if hasattr(label, "year"):
        return f"{label.year}-{label.month:02d}"
    parts = str(label).split()
    if len(parts) == 2 and parts[0] in GERMAN_MONTHS and parts[1].isdigit():
        return f"{parts[1]}-{GERMAN_MONTHS.index(parts[0]) + 1:02d}"
    return None


def kurzarbeit(folder: Path, out: list) -> None:
    import openpyxl
    fetch("kurzarbeit.xlsm", folder)
    wb = openpyxl.load_workbook(folder / "kurzarbeit.xlsm", read_only=True, data_only=True)
    rows = list(wb["Kurzarbeit ab 1992"].iter_rows(values_only=True))
    assert str(rows[35][0]).startswith("Tabelle 2: Kurzarbeit") and rows[43][1] == "Betriebe" \
        and rows[43][4] == "Kurzarbeiter" and str(rows[43][9]).startswith("Beschäftigungs"), rows[43]
    for r in rows[45:]:
        m = month_of(r[0])
        if m and m >= "2008-01" and isinstance(r[4], (int, float)):
            out += [("kug_firms", "DE", m, float(r[1])), ("kug_workers", "DE", m, float(r[4])),
                    ("kug_fte", "DE", m, float(r[9]))]
    rows = list(wb["KuGQuote_polGeb"].iter_rows(values_only=True))
    assert str(rows[2][0]).startswith("Tabelle 9: Kurzarbeit - konjunkturelle Kurzarbeiterquote") \
        and str(rows[7][0]).startswith("Die Kurzarbeiterquote stellt den Anteil der Kurzarbeiter an den "
                                       "sozialversicherungspflichtig Beschäftigten dar"), rows[2]
    head, de = rows[10], rows[11]
    assert de[0] == "Deutschland", de[:2]
    for h, v in zip(head, de):
        m = month_of(h)
        if m and m >= "2008-01" and isinstance(v, (int, float)):
            out.append(("kug_rate", "DE", m, float(v)))


def treasury(folder: Path, out: list) -> None:
    d = json.loads(fetch("mts_table_1.json", folder))
    rows = d["data"]
    fy = {r["classification_id"]: r["classification_desc"] for r in rows if r["sequence_level_nbr"] == "1"}
    seen = set()
    for r in rows:
        parent = fy.get(r["parent_id"], "")
        if r["classification_desc"] == "Year-to-Date" and parent.startswith("FY ") \
                and r["record_date"][:4] == parent[3:] and parent not in seen:
            seen.add(parent)
            y = parent[3:]
            out += [("fy_receipts", "US", y, round(float(r["current_month_gross_rcpt_amt"]) / 1e9, 3)),
                    ("fy_outlays", "US", y, round(float(r["current_month_gross_outly_amt"]) / 1e9, 3)),
                    ("fy_deficit", "US", y, round(float(r["current_month_dfct_sur_amt"]) / 1e9, 3))]
    assert {f"FY {y}" for y in range(2019, 2027)} <= seen, seen


def main() -> None:
    if len(sys.argv) > 1 and sys.argv[1].startswith("-"):
        print(__doc__)
        sys.exit(0)
    if len(sys.argv) > 1:
        folder = Path(sys.argv[1])
        folder.mkdir(parents=True, exist_ok=True)
        run(folder)
    else:
        with tempfile.TemporaryDirectory() as tmp:
            run(Path(tmp))


def run(folder: Path) -> None:
    out: list = []
    bea(folder, out)
    eurostat("une_rt_m.json", "unemp", folder, out)
    eurostat("namq_10_gdp.json", "gdp_real", folder, out)
    kurzarbeit(folder, out)
    treasury(folder, out)
    out.sort(key=lambda r: (r[0], r[1], r[2]))
    path = SNAP / "pandemic_series.csv"
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["series", "country", "period", "value"])
        for s, c, p, v in out:
            w.writerow([s, c, p, repr(v) if not float(v).is_integer() else int(v)])
    print(f"wrote {path} ({len(out)} rows)")


if __name__ == "__main__":
    main()
