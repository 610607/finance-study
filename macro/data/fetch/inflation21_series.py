"""The inflation of 2021-2023 for Chapter 74: policy rates and consumer price inflation of 30 economies (BIS), the euro
area's producer prices and HICP (Eurostat) and the US PCE price indexes (BEA).

    python3 data/fetch/inflation21_series.py DIR    # download into DIR (files already there are read, not downloaded
                                                    # again) and write the snapshot

Without DIR the script prints this text and stops: it never downloads into a temporary folder. Writes
data/snapshots/inflation21_series.csv (columns series, country, period, value) and prints the SHA-256 of each file
(recorded in data/snapshots/inflation21_series.json). Series:
  BIS Data Portal (SDMX API v2, CSV; "The use of the statistics is unrestricted, provided that ... the BIS must be cited
  ... as the source"), monthly, from 2019-01; country = the BIS's REF_AREA (XM = the euro area):
    policy_rate  WS_CBPOL M.<area>, central bank policy rates, per cent, end of month (the United States: the midpoint
                 of the target range of the federal funds rate)
    cpi_yoy      WS_LONG_CPI M.<area>.771, consumer prices, year-on-year change, per cent
  Eurostat (API, JSON-stat; "Reuse ... is authorised provided the source is acknowledged"), the euro area (EA20),
  monthly, from 2019-01:
    ppi_dom      sts_inppd_m, producer prices in industry, domestic market (PRC_PRR_DOM), mining and quarrying,
                 manufacturing, electricity, gas, steam and air conditioning supply and water collection (B-E36), not
                 seasonally adjusted, percentage change on the same period of the previous year (PCH_SM)
    hicp         prc_hicp_manr, HICP, all items (CP00), annual rate of change (RCH_A)
    hicp_energy  the same, energy (NRG)
    hicp_core    the same, overall index excluding energy, food, alcohol and tobacco (TOT_X_NRG_FOOD)
  BEA, the NIPA flat files (apps.bea.gov/national/Release/TXT/: NipaDataM.txt and SeriesRegister.txt), monthly, from
  2019-01 (index, 2017 = 100; the label of every code is checked in SeriesRegister.txt):
    pce_price    DPCERG  Personal consumption expenditures, Fisher price index (table 2.8.4, line 1)
    pce_core     DPCCRG  PCE excluding food and energy (table 2.8.4, line 25)
The BIS, Eurostat and the BEA revise their series, so a later download can differ; the snapshot keeps the values as
downloaded on the date in its .json. Modeled on data/fetch/pandemic_series.py (Chapter 73), which downloads even
without a folder; this script asks for one.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
SNAP = HERE.parent / "snapshots"
AREAS = ("US", "XM", "GB", "JP", "CA", "AU", "NZ", "NO", "SE", "CH", "KR", "BR", "MX", "CL", "CO", "PE", "CZ", "HU",
         "PL", "TR", "ZA", "IN", "ID", "RU", "IS", "IL", "TH", "PH", "MY", "CN")
BIS = "https://stats.bis.org/api/v2/data/dataflow/BIS/{flow}/1.0/{key}?format=csv&startPeriod=2019-01"
ESTAT = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"
BEA = "https://apps.bea.gov/national/Release/TXT/"
FILES = {
    "cbpol.csv": BIS.format(flow="WS_CBPOL", key="M." + "+".join(AREAS)),
    "long_cpi.csv": BIS.format(flow="WS_LONG_CPI", key="M." + "+".join(AREAS) + ".771"),
    "sts_inppd_m.json": ESTAT + ("sts_inppd_m?format=JSON&lang=EN&geo=EA20&indic_bt=PRC_PRR_DOM&nace_r2=B-E36"
                                 "&s_adj=NSA&unit=PCH_SM&sinceTimePeriod=2019-01"),
    "prc_hicp_manr.json": ESTAT + ("prc_hicp_manr?format=JSON&lang=EN&geo=EA20&unit=RCH_A&coicop=CP00&coicop=NRG"
                                   "&coicop=TOT_X_NRG_FOOD&sinceTimePeriod=2019-01"),
    "NipaDataM.txt": BEA + "NipaDataM.txt",
    "SeriesRegister.txt": BEA + "SeriesRegister.txt",
}
PCE = [("pce_price", "DPCERG", "Personal consumption expenditures", "T20804:1"),
       ("pce_core", "DPCCRG", "PCE excluding food and energy", "T20804:25")]
HICP = {"CP00": "hicp", "NRG": "hicp_energy", "TOT_X_NRG_FOOD": "hicp_core"}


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


def bis(name: str, series: str, folder: Path, out: list) -> None:
    rows = list(csv.DictReader(io.StringIO(fetch(name, folder).decode("utf-8-sig"))))
    seen = set()
    for r in rows:
        assert r["FREQ"] == "M" and r["REF_AREA"] in AREAS, (r["FREQ"], r["REF_AREA"])
        if series == "policy_rate":
            assert r["TITLE"].strip().startswith("Central bank policy rates") and r["TITLE"].strip().endswith(
                "Monthly - End of period"), r["TITLE"]
        else:
            assert r["UNIT_MEASURE"] == "771", r["UNIT_MEASURE"]
        if r["OBS_VALUE"].strip() == "" or r["OBS_VALUE"] == "NaN":
            continue
        key = (r["REF_AREA"], r["TIME_PERIOD"])
        assert key not in seen, key
        seen.add(key)
        out.append((series, r["REF_AREA"], r["TIME_PERIOD"], float(r["OBS_VALUE"])))
    assert {"US", "XM", "GB", "BR", "TR", "JP"} <= {a for a, _ in seen}, sorted({a for a, _ in seen})


def eurostat(name: str, folder: Path, out: list) -> None:
    d = json.loads(fetch(name, folder))
    dims, size = d["id"], d["size"]
    assert dims[-1] == "time" and dims[-2] == "geo", dims
    time_ = {i: k for k, i in d["dimension"]["time"]["category"]["index"].items()}
    geo = d["dimension"]["geo"]["category"]["index"]
    assert list(geo) == ["EA20"], geo
    labels = {k: v["category"]["label"] for k, v in d["dimension"].items() if k not in ("geo", "time")}
    nt = len(time_)
    if name.startswith("sts"):
        assert all(n == 1 for n in size[:-1]), (dims, size)
        assert labels["unit"] == {"PCH_SM": "Percentage change compared to same period in previous year"}, labels
        assert labels["s_adj"] == {"NSA": "Unadjusted data (i.e. neither seasonally adjusted nor calendar adjusted "
                                          "data)"}, labels["s_adj"]
        assert list(labels["indic_bt"]) == ["PRC_PRR_DOM"] and list(labels["nace_r2"]) == ["B-E36"], labels
        for k, v in d["value"].items():
            out.append(("ppi_dom", "EA20", time_[int(k)], float(v)))
    else:
        assert dims == ["freq", "unit", "coicop", "geo", "time"], dims
        assert labels["unit"] == {"RCH_A": "Annual rate of change"}, labels["unit"]
        coicop = {i: k for k, i in d["dimension"]["coicop"]["category"]["index"].items()}
        assert set(coicop.values()) == set(HICP), coicop
        for k, v in d["value"].items():
            c, t = divmod(int(k), nt)
            out.append((HICP[coicop[c]], "EA20", time_[t], float(v)))


def bea(folder: Path, out: list) -> None:
    reg = {}
    for row in csv.reader(io.StringIO(fetch("SeriesRegister.txt", folder).decode("utf-8"))):
        if row and not row[0].startswith("%"):
            reg[row[0]] = (row[1], row[2], row[5].split("|"))
    want = {}
    for col, code, label, line in PCE:
        assert reg[code][0] == label and reg[code][1] == "Fisher Price Index" and line in reg[code][2], (code, reg[code])
        want[code] = col
    for row in csv.reader(io.StringIO(fetch("NipaDataM.txt", folder).decode("utf-8"))):
        if row and row[0] in want and row[1] >= "2019M01":
            out.append((want[row[0]], "US", row[1].replace("M", "-"), float(row[2].replace(",", ""))))


def main() -> None:
    if len(sys.argv) != 2 or sys.argv[1].startswith("-"):
        print(__doc__)
        sys.exit(0)
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    out: list = []
    bis("cbpol.csv", "policy_rate", folder, out)
    bis("long_cpi.csv", "cpi_yoy", folder, out)
    eurostat("sts_inppd_m.json", folder, out)
    eurostat("prc_hicp_manr.json", folder, out)
    bea(folder, out)
    out.sort(key=lambda r: (r[0], r[1], r[2]))
    path = SNAP / "inflation21_series.csv"
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["series", "country", "period", "value"])
        for s, c, p, v in out:
            w.writerow([s, c, p, repr(v) if not float(v).is_integer() else int(v)])
    print(f"wrote {path} ({len(out)} rows)")


if __name__ == "__main__":
    main()
