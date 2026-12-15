"""GDP per head of Poland, Russia, Ukraine, China and India, 1984-2010, from the Maddison Project Database 2023
(Chapter 59).

    python3 data/fetch/maddison2023_transition59.py          # use (or download) ~/.cache/finance-study/maddison2023
    python3 data/fetch/maddison2023_transition59.py DIR      # use a copy of mpd2023_web.xlsx already in DIR

The workbook, its URL and its headings are those of data/fetch/maddison2023.py (Chapter 21). The script keeps the two
economies of the chapter's "shock therapy" (Poland, Russia), Ukraine, China (the dual track) and India (the case of
1991) for 1984-2010, and writes data/snapshots/maddison2023_transition.csv (country, year, gdppc_2011usd,
pop_thousands). Every economy has a GDP per head and a population for every year. The citation policy of the workbook
('Notes' sheet) asks that the original papers be cited when the data are shown in a graph or when fewer than twelve
countries are used: the script prints, for each economy, the rows of the sheets 'Sources' and 'Maddison original
sources' whose period covers any of 1984-2010, in the form the snapshot's .json keeps them ('sources_by_country'), and
the SHA-256 of the workbook, to be compared with the one in the .json.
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

OUT = HERE.parent / "snapshots" / "maddison2023_transition.csv"
FIRST, LAST = 1984, 2010
COUNTRIES = ("POL", "RUS", "UKR", "CHN", "IND")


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
    got: dict[tuple[str, int], tuple[float, float]] = {}
    for r in rows:
        code, _, _, year, gdppc, pop = r[:6]
        if code in COUNTRIES and FIRST <= year <= LAST:
            if gdppc is None or pop is None:
                raise ValueError(f"{code} {year}: no GDP per head or population")
            if (code, int(year)) in got:
                raise ValueError(f"{code} {year} appears twice")
            got[(code, int(year))] = (float(gdppc), float(pop))
    missing = [(c, y) for c in COUNTRIES for y in range(FIRST, LAST + 1) if (c, y) not in got]
    if missing:
        raise ValueError(f"missing {missing[:5]}")
    with OUT.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["country", "year", "gdppc_2011usd", "pop_thousands"])
        for c in COUNTRIES:
            for y in range(FIRST, LAST + 1):
                g, p = got[(c, y)]
                w.writerow([c, y, round(g, 3), round(p, 3)])
    print(f"{len(got)} rows, {len(COUNTRIES)} economies, {FIRST}-{LAST} -> {OUT}")
    for c, s in sources(wb).items():
        print(c, s)
    general = [f"Sources: {str(r[0]).strip()}" for r in wb["Sources"].iter_rows(values_only=True)
               if r and isinstance(r[0], str) and r[0].startswith("GDP pc:")]
    print("sources_all", general)


if __name__ == "__main__":
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / ".cache" / "finance-study" / "maddison2023"
    folder.mkdir(parents=True, exist_ok=True)
    main(folder)
