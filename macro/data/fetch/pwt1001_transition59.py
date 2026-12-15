"""Real GDP and population of Poland, Russia, Ukraine, China and India, 1984-2010, from Penn World Table 10.01
(Chapter 59).

    python3 data/fetch/pwt1001_transition59.py              # download pwt1001.xlsx if it is not in WEB_CACHE, check
    python3 data/fetch/pwt1001_transition59.py --offline    # use the cache only
    python3 data/fetch/pwt1001_transition59.py --write      # also (re)write pwt1001_transition.csv

The workbook is the copy of Chapters 40, 42 and 47 (the same URL and SHA-256, recorded in the snapshot's .json under
'documents'); it is fetched into the web cache with verify_web_quotes.fetch under the key pwt1001_xlsx, the key of
data/fetch/eastasia42.py and data/fetch/oil47.py. The script checks the words of the sheet Legend against the
snapshot's 'definitions', then reads the sheet Data: countrycode, country, year, rgdpna, pop and the workbook's flags
i_outlier and i_xr of the five economies for 1984-2010, the rows that have a figure (the workbook's Russia and Ukraine
start in 1990). The figures are written as the workbook stores them (Python's repr of the float). It compares what it
reads with data/snapshots/pwt1001_transition.csv (or writes it with --write), then runs checks/check_ch59.py.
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
SNAP = ROOT / "data" / "snapshots" / "pwt1001_transition.csv"
FETCH = "data/fetch/pwt1001_transition59.py"
CODES = ("POL", "RUS", "UKR", "CHN", "IND")
FIRST, LAST = 1984, 2010
COLUMNS = ["countrycode", "country", "year", "rgdpna", "pop", "i_outlier", "i_xr"]


def meta() -> dict:
    data = json.loads(SNAP.with_suffix(".json").read_text(encoding="utf-8"))
    assert data["fetch"] == FETCH
    return data


def num(v) -> str:
    return "" if v is None else repr(float(v))


def workbook(path: Path, definitions: dict[str, str]) -> str:
    import openpyxl
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    legend = {r[0]: r[1] for r in wb["Legend"].iter_rows(values_only=True) if r and r[0]}
    for var, words in definitions.items():
        assert legend[var] == words, (var, legend.get(var))
    rows = wb["Data"].iter_rows(values_only=True)
    head = list(next(rows))
    out = []
    for r in rows:
        d = dict(zip(head, r))
        if d["countrycode"] in CODES and FIRST <= int(d["year"]) <= LAST and d["rgdpna"] is not None:
            if d["pop"] is None:
                raise ValueError(f"{d['countrycode']} {d['year']}: rgdpna without pop")
            out.append((d["countrycode"], d["country"], int(d["year"]), num(d["rgdpna"]), num(d["pop"]),
                        d["i_outlier"] or "", d["i_xr"] or ""))
    out.sort(key=lambda t: (CODES.index(t[0]), t[2]))
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(COLUMNS)
    w.writerows(out)
    return buf.getvalue()


def main(offline: bool, write: bool) -> None:
    m = meta()
    (key, src), = m["documents"].items()
    path, note = fetch(key, src, offline)
    if path is None or note:
        raise SystemExit(f"{key}: {note}")
    print(f"ok {key} {src['sha256'][:16]}")
    text = workbook(path, m["definitions"])
    if write:
        SNAP.write_text(text, encoding="utf-8")
        print(f"wrote {SNAP.relative_to(ROOT)}")
    assert SNAP.read_text(encoding="utf-8") == text, f"{SNAP.name} differs from the workbook"
    print(f"ok {SNAP.name}: {text.count(chr(10)) - 1} rows read again from the workbook")
    subprocess.run([sys.executable, str(ROOT / "checks" / "check_ch59.py")], check=True)


if __name__ == "__main__":
    main("--offline" in sys.argv[1:], "--write" in sys.argv[1:])
