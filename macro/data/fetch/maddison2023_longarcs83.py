"""GDP per head of Japan, Argentina, China and the United States, 1870-2022, from the Maddison Project Database 2023
(Chapter 83).

    python3 data/fetch/maddison2023_longarcs83.py          # use (or download) ~/.cache/finance-study/maddison2023
    python3 data/fetch/maddison2023_longarcs83.py DIR      # use a copy of mpd2023_web.xlsx already in DIR

The workbook, its URL and its headings are those of data/fetch/maddison2023.py (Chapter 21). The script keeps every
year of 1870-2022 in which the workbook gives a GDP per head for the economy (the United States has every year; Japan,
Argentina and above all China have gaps before 1950, which the snapshot leaves out rather than fills), and writes
data/snapshots/maddison2023_longarcs.csv (country, year, gdppc_2011usd). The citation policy of the workbook ('Notes'
sheet) asks that the original papers be cited when the data are shown in a graph or when fewer than twelve countries
are used: the script prints, for each economy, the rows of the sheets 'Sources' and 'Maddison original sources' whose
period touches 1870-2022, in the form the snapshot's .json keeps them ('sources_by_country'), and the SHA-256 of the
workbook, to be compared with the one in the .json.
"""
from __future__ import annotations

import csv
import hashlib
import re
import sys
from pathlib import Path

import openpyxl

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from maddison2023 import HEAD, fetch

OUT = HERE.parent / "snapshots" / "maddison2023_longarcs.csv"
FIRST, LAST = 1870, 2022
COUNTRIES = ("JPN", "ARG", "CHN", "USA")


def covers(period: str) -> bool:
    """'1990-2008', '1950 -', '1913-50': does the period touch FIRST..LAST?"""
    years = [int(y) for y in re.findall(r"\d{2,4}", period)]
    if not years:
        return False
    a = years[0]
    b = years[1] if len(years) > 1 else 9999
    if b < 100:                                        # '1913-50'
        b += a // 100 * 100
    return a <= LAST and b >= FIRST


def sources(wb) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {c: [] for c in COUNTRIES}
    for sheet in ("Sources", "Maddison original sources"):
        code = None
        for r in wb[sheet].iter_rows(values_only=True):
            if r and isinstance(r[0], str) and re.fullmatch(r"[A-Z]{3}", r[0]):
                code = r[0]
                continue
            if code in out and r and r[0] is None and r[1] and r[2] and covers(str(r[1])):
                out[code].append(f"{sheet}, {str(r[1]).strip()}: {str(r[2]).strip()}")
    return out


def main(dest: Path) -> None:
    path = fetch(dest)
    print("SHA-256", hashlib.sha256(path.read_bytes()).hexdigest())
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    rows = wb["Full data"].iter_rows(values_only=True)
    head = tuple(next(rows))[:6]
    if head != HEAD:
        raise ValueError(f"headings {head}, expected {HEAD}")
    got: dict[tuple[str, int], float] = {}
    for r in rows:
        code, _, _, year, gdppc = r[:5]
        if code in COUNTRIES and FIRST <= year <= LAST and gdppc is not None:
            if (code, int(year)) in got:
                raise ValueError(f"{code} {year} appears twice")
            got[(code, int(year))] = float(gdppc)
    if any(("USA", y) not in got for y in range(FIRST, LAST + 1)):
        raise ValueError("the United States lacks a year")
    if any((c, y) not in got for c in COUNTRIES for y in range(1950, LAST + 1)):
        raise ValueError("an economy lacks a year after 1950")
    with OUT.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["country", "year", "gdppc_2011usd"])
        for c in COUNTRIES:
            for y in range(FIRST, LAST + 1):
                if (c, y) in got:
                    w.writerow([c, y, round(got[(c, y)], 3)])
    print(f"{len(got)} rows, {len(COUNTRIES)} economies, {FIRST}-{LAST} -> {OUT}")
    for c in COUNTRIES:
        print(c, "years missing:", [y for y in range(FIRST, LAST + 1) if (c, y) not in got])
    for c, s in sources(wb).items():
        print(c, s)
    general = [f"Sources: {str(r[0]).strip()}" for r in wb["Sources"].iter_rows(values_only=True)
               if r and isinstance(r[0], str) and r[0].startswith("GDP pc:")]
    print("sources_all", general)


if __name__ == "__main__":
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / ".cache" / "finance-study" / "maddison2023"
    folder.mkdir(parents=True, exist_ok=True)
    main(folder)
