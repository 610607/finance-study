"""China's credit, residential property prices and the renminbi in August 2015 for Chapter 72, from the BIS Data Portal
(SDMX API v2): credit to the non-financial sectors, quarterly (dataset WS_TC, total credit statistics); selected
residential property prices, quarterly (dataset WS_SPP); the renminbi per US dollar, daily (dataset WS_XRU).

    python3 data/fetch/bis_china_credit.py          # query the API and write the three snapshots
    python3 data/fetch/bis_china_credit.py DIR      # keep the responses in DIR (DIR/<column>.csv); those already there
                                                    # are read, not downloaded again

Series (dataset, key; what each response must carry):
  data/snapshots/bis_china_credit.csv, quarter and (percent of GDP, all lenders, "Adjusted for breaks")
    total_pct       WS_TC Q.CN.C.A.M.770.A  credit to the non-financial sector, market value
    private_pct     WS_TC Q.CN.P.A.M.770.A  credit to the private non-financial sector, market value
    household_pct   WS_TC Q.CN.H.A.M.770.A  credit to households and NPISHs, market value
    corporate_pct   WS_TC Q.CN.N.A.M.770.A  credit to non-financial corporations, market value
    government_pct  WS_TC Q.CN.G.A.N.770.A  credit to the general government, nominal value
    (the WS_TC responses carry the title in column TITLE_TS)
  data/snapshots/bis_china_spp.csv, quarter and (index, 2010 = 100)
    real_idx        WS_SPP Q.CN.R.628       residential property prices, real
    nominal_idx     WS_SPP Q.CN.N.628       residential property prices, nominal
    (the WS_SPP responses carry no title: REF_AREA, VALUE and UNIT_MEASURE are checked instead)
  data/snapshots/bis_cny_daily.csv, day and
    cny_usd         WS_XRU D.CN.CNY.A           renminbi per US dollar, daily, average of observations through
                    period, August 2015 (startPeriod=2015-08-01, endPeriod=2015-08-31)
Prints the SHA-256 of each response. BIS terms: "The use of the statistics is unrestricted, provided that ... the
BIS must be cited ... as the source" and translations carry a note that they are not official BIS translations
(https://data.bis.org/help/legal). Modeled on data/fetch/bis_credit_gov.py (Chapter 1); the changes: the WS_SPP responses
have no title, so their keys are checked; the daily series is asked for one month only (startPeriod, endPeriod), and
its first column is the day.
"""
from __future__ import annotations

import csv
import hashlib
import io
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
SNAP = HERE.parent / "snapshots"
API = "https://stats.bis.org/api/v2/data/dataflow/BIS/{flow}/{ver}/{key}?format=csv{extra}"
DAILY = "&startPeriod=2015-08-01&endPeriod=2015-08-31"
T = "China - Credit to {b} from All sectors at {v} value - Percentage of GDP - Adjusted for breaks"
SNAPSHOTS = {
    "bis_china_credit": {
        "total_pct": ("WS_TC", "2.0", "Q.CN.C.A.M.770.A", T.format(b="Non financial sector", v="Market")),
        "private_pct": ("WS_TC", "2.0", "Q.CN.P.A.M.770.A", T.format(b="Private non-financial sector", v="Market")),
        "household_pct": ("WS_TC", "2.0", "Q.CN.H.A.M.770.A", T.format(b="Households and NPISHs", v="Market")),
        "corporate_pct": ("WS_TC", "2.0", "Q.CN.N.A.M.770.A", T.format(b="Non-financial corporations", v="Market")),
        "government_pct": ("WS_TC", "2.0", "Q.CN.G.A.N.770.A", T.format(b="General government", v="Nominal")),
    },
    "bis_china_spp": {
        "real_idx": ("WS_SPP", "1.0", "Q.CN.R.628", ("CN", "R", "628")),
        "nominal_idx": ("WS_SPP", "1.0", "Q.CN.N.628", ("CN", "N", "628")),
    },
    "bis_cny_daily": {
        "cny_usd": ("WS_XRU", "1.0", "D.CN.CNY.A",
                    "Exchange rates against USD China - Renminbi - Daily - Average of observations through period"),
    },
}
FIRST = {"bis_china_credit": "quarter", "bis_china_spp": "quarter", "bis_cny_daily": "day"}


def read(col: str, flow: str, ver: str, key: str, ident, folder: Path) -> dict[str, float]:
    path = folder / f"{col}.csv"
    if not path.exists():
        url = API.format(flow=flow, ver=ver, key=key, extra=DAILY if key.startswith("D.") else "")
        req = urllib.request.Request(url, headers={"User-Agent": "curl/8"})
        for attempt in range(4):
            try:
                with urllib.request.urlopen(req, timeout=120) as r:
                    path.write_bytes(r.read())
                break
            except urllib.error.URLError:
                if attempt == 3:
                    raise
                time.sleep(2 ** (attempt + 1))
        time.sleep(1)
    raw = path.read_bytes()
    print(f"{col}: sha256 {hashlib.sha256(raw).hexdigest()}")
    rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8"))))
    if flow in ("WS_TC", "WS_XRU"):
        got = {(r.get("TITLE_TS") or r.get("TITLE") or "").strip() for r in rows}
        want = {ident}
    else:
        got = {(r["REF_AREA"], r["VALUE"], r["UNIT_MEASURE"]) for r in rows}
        want = {ident}
    if got != want:
        raise ValueError(f"{col}: unexpected series {got}")
    if {r["UNIT_MULT"] for r in rows} != {"0"}:
        raise ValueError(f"{col}: unexpected unit multiplier")
    return {r["TIME_PERIOD"]: float(r["OBS_VALUE"]) for r in rows if r["OBS_VALUE"] not in ("", "NaN")}


def main(folder: Path | None) -> None:
    folder = folder or Path(tempfile.mkdtemp(prefix="bis_"))   # downloads stay out of the repository
    folder.mkdir(parents=True, exist_ok=True)
    for name, series in SNAPSHOTS.items():
        data = {col: read(col, *spec, folder) for col, spec in series.items()}
        quarters = sorted(set().union(*data.values()))
        with (SNAP / f"{name}.csv").open("w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow([FIRST[name]] + list(series))
            for q in quarters:
                w.writerow([q] + [repr(data[c][q]) if q in data[c] else "" for c in series])
        print(f"wrote {name}.csv ({len(quarters)} {FIRST[name]}s, {quarters[0]} to {quarters[-1]})")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1].startswith("-"):       # '--help' is not a download folder
        print(__doc__)
        sys.exit(0)
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else None)
