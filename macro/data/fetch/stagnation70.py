"""The sources of Chapter 70: download them into the web cache, compare their hashes, rebuild the data snapshots, check.

    python3 data/fetch/stagnation70.py              # download what is missing from WEB_CACHE, compare, then check
    python3 data/fetch/stagnation70.py --offline    # use the cache only
    python3 data/fetch/stagnation70.py --write      # also rewrite the four data snapshots from the documents

Five snapshots:
  stagnation_facts   the quotations of the chapter's sources with their page: Summers's keynote at the NABE Policy
                     Conference (24 February 2014, Business Economics 2014); Laubach and Williams (FEDS 2001-56);
                     Holston, Laubach and Williams (FRBSF WP 2016-11; Staff Report 1063, 2023); the New York Fed's page
                     on the natural rate and its Terms of Use; Blanchard (PIIE WP 19-4, 2019); Rachel and Summers
                     (Brookings Papers on Economic Activity, Spring 2019) with the comments of Eggertsson and
                     Krishnamurthy and the general discussion; Bernanke's two posts and Summers's reply (Brookings,
                     31 March and 1 April 2015); Reis (BIS WP 939, 2021)
  stagnation_hlw     the New York Fed's current Holston-Laubach-Williams estimates: trend growth g, other determinants
                     z and the natural rate r* of the United States, Canada and the euro area, quarterly 1961Q1-2026Q3
                     (the euro area from 1972Q1; an empty cell where the workbook writes NA)
  stagnation_hlwpar  the same workbook's parameters: the samples, c, and the standard errors of r* and g (sample average
                     and final observation)
  stagnation_us      the Federal Reserve's H.15: the monthly averages of the 1-year and 10-year Treasury constant
                     maturity yields (April 1953 on) and of the 10-year inflation-indexed yield (January 2003 on), to
                     November 2026 (an empty cell before a series starts)
  stagnation_japan   AMECO's Japanese GDP at current prices (UVGD, billion yen) and general government gross debt (UDGG,
                     per cent of GDP), 1980-2025, from the archive Chapter 50 read

The chapter also reads bea_nipa_annual (US nominal GDP) and mof_jgb_curves (the 10-year JGB yield), checked by their own
fetch scripts. The .json of stagnation_facts lists every document with a URL and the SHA-256 of the copy read; the data
snapshots list theirs under "documents". This script fetches each into the cache with verify_web_quotes.fetch. A PDF
whose hash differs stops the run. The web pages, the workbook and the archives (DATED) are reported and the run goes on:
the quotations are checked by data/fetch/verify_web_quotes.py, and the data snapshots are rebuilt from the documents and
compared. Without --write a difference stops the run. Then each quotation of a PDF is found on the one PDF page its
juan column gives (pdftotext with and without -layout, normalized as verify_web_quotes does); verify_web_quotes checks
every quotation against the whole document, and checks/check_ch70.py runs last.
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
from verify_web_quotes import fetch, normalize, remap  # noqa: E402

ROOT = HERE.parents[1]
SNAP = ROOT / "data" / "snapshots"
FETCH = "data/fetch/stagnation70.py"
DATED = ("html", "xlsx", "zip")
FACTS, HLW, HLWPAR, US, JAPAN = ("stagnation_facts", "stagnation_hlw", "stagnation_hlwpar", "stagnation_us",
                                 "stagnation_japan")
HLW_KEY, H15_KEY, AMECO_KEY = "hlwdata_70", "h15_70", "ameco_50"

# ---- the New York Fed's workbook
ESTIMATES, PARAMETERS = "HLW Estimates", "Parameters"
HLW_TITLE = ('This spreadsheet contains updated estimates of the model described in "Measuring the Natural Rate of '
             'Interest after COVID-19," ')
FINAL = "Final data point: 2026Q3"
ONE_SIDED = "All estimates are one-sided"
GROUPS = ("Trend Growth (g), Annualized", "Other Determinants (z)", "Natural Rate (r*)", "Output Gap")
ECONOMIES = ("US", "Canada", "Euro Area")
COLUMNS = ("us_g", "ca_g", "ea_g", "us_z", "ca_z", "ea_z", "us_rstar", "ca_rstar", "ea_rstar")
QUARTER0, QUARTER1 = (1961, 1), (2026, 3)
PARAM_HEAD = ("Parameter", "United States", "Canada", "Euro Area")
# the rows of the Parameters sheet the chapter reads: (label in the sheet, the section it sits under, name in the CSV)
PARAMS = (("Sample", None, "sample"), ("c", None, "c"), ("r*", "S.E. (sample ave.)", "se_rstar_sample"),
          ("g", "S.E. (sample ave.)", "se_g_sample"), ("r*", "S.E. (final obs.)", "se_rstar_final"),
          ("g", "S.E. (final obs.)", "se_g_final"))

# ---- H.15: XML series name -> (short description, column)
H15_MEMBER = "H15_data.xml"
H15_SERIES = (("RIFLGFCY01_N.M", "1-year Treasury constant maturity", "gs1"),
              ("RIFLGFCY10_N.M", "10-year Treasury constant maturity", "gs10"),
              ("RIFLGFCY10_XII_N.M", "10-year inflation indexed Treasury constant maturity", "tips10"))
MONTH0, MONTH1 = (1953, 4), (2026, 11)

# ---- AMECO: column -> (file, code, title, unit)
AMECO = {"gdp": ("AMECO6.TXT", "JPN.1.0.0.0.UVGD", "Gross domestic product at current prices", "Mrd JPY"),
         "debt": ("AMECO18.TXT", "JPN.1.0.319.0.UDGG", "General government consolidated gross debt :- Excessive "
                  "deficit procedure (based on ESA 2010)", "(Percentage of GDP at current prices (excessive deficit "
                  "procedure))")}
YEAR0, YEAR1 = 1980, 2025


def meta(name: str) -> dict:
    return json.loads((SNAP / f"{name}.json").read_text(encoding="utf-8"))


def documents() -> dict[str, dict]:
    """Every document of the five snapshots: key -> url, format, sha256."""
    out: dict[str, dict] = {}
    for name, field in ((FACTS, "sources"), (HLW, "documents"), (HLWPAR, "documents"), (US, "documents"),
                        (JAPAN, "documents")):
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


def cell(v) -> str:
    """A number of the workbook as repr of the float; NA (no estimate) as an empty cell."""
    if v == "NA":
        return ""
    assert isinstance(v, (int, float)), v
    return repr(float(v))


def workbook(path: Path):
    import openpyxl   # read only: the values the workbook stores, not its formulas
    return openpyxl.load_workbook(path, read_only=True, data_only=True)


def quarters() -> list[tuple[int, int]]:
    y, q = QUARTER0
    out = []
    while (y, q) <= QUARTER1:
        out.append((y, q))
        y, q = (y + 1, 1) if q == 4 else (y, q + 1)
    return out


def hlw(path: Path) -> str:
    """quarter ('1961Q1') and g, z and r* of the three economies, from the sheet 'HLW Estimates'. The header rows must
    be the ones read; every quarter must be there once, in order, and the sheet must end with the final data point."""
    rows = [r for r in workbook(path)[ESTIMATES].iter_rows(values_only=True)]
    assert rows[0][0] == HLW_TITLE, rows[0][0]
    assert [c for c in rows[2] if c is not None] == [FINAL, ONE_SIDED], rows[2]
    # an empty column after the date and after each group: the groups start in columns 2, 6, 10 and 14
    assert [rows[4][2 + 4 * gi] for gi in range(4)] == list(GROUPS), rows[4]
    assert rows[5][0] == "Date" and all(rows[5][2 + 4 * gi + ei] == e for gi in range(4)
                                        for ei, e in enumerate(ECONOMIES)), rows[5]
    assert all(rows[5][i] is None for i in (1, 5, 9, 13)), rows[5]
    data = [r for r in rows[6:] if r[0] is not None]
    got = []
    for (y, q), r in zip(quarters(), data, strict=True):
        assert (r[0].year, r[0].month, r[0].day) == (y, 3 * q - 2, 1), (y, q, r[0])
        assert all(r[i] is None for i in (1, 5, 9, 13)), r
        vals = [r[2 + 4 * gi + ei] for gi in range(3) for ei in range(3)]     # g, z and r*; not the output gap
        got.append((f"{y}Q{q}", *[cell(v) for v in vals]))
    # the euro area has no estimate before 1972Q1 and one from then on
    for row in got:
        y = int(row[0][:4])
        assert all((row[i] == "") == (y < 1972) for i in (3, 6, 9)), row
        assert all(row[i] != "" for i in (1, 2, 4, 5, 7, 8)), row
    return table(["quarter", *COLUMNS], got)


def hlwpar(path: Path) -> str:
    """parameter, us, ca, ea: the rows PARAMS names, from the sheet 'Parameters' (the label and the section it sits
    under must be the ones read)."""
    rows = [r for r in workbook(path)[PARAMETERS].iter_rows(values_only=True) if any(c is not None for c in r)]
    head = [str(c).strip() for c in rows[1]]
    assert tuple(head) == PARAM_HEAD, head
    section, found = None, {}
    for r in rows[2:]:
        label = str(r[0]).strip()
        if label.startswith("S.E. ("):
            section = label
            continue
        for want, sec, name in PARAMS:
            if label == want and (sec is None or sec == section):
                assert name not in found, name
                found[name] = r[1:4]
    out = []
    for _, _, name in PARAMS:
        vals = found[name]
        out.append((name, *[v if name == "sample" else repr(float(v)) for v in vals]))
    return table(["parameter", "us", "ca", "ea"], out)


def us(path: Path) -> str:
    """month ('1953-04'), gs1, gs10, tips10: the monthly averages as the XML prints them (TIME_PERIOD is the last day
    of the month). Each series must keep its short description, every observation must be read, and each must run
    without a gap from its first month to MONTH1."""
    with zipfile.ZipFile(path) as z:
        xml = z.read(H15_MEMBER).decode("utf-8")
    got: dict[str, dict[tuple[int, int], str]] = {}
    for name, short_name, col in H15_SERIES:
        m = re.search(r'<kf:Series [^>]*SERIES_NAME="' + re.escape(name) + r'"[^>]*>(.*?)</kf:Series>', xml, re.S)
        assert m, name
        body = m.group(1)
        short = re.search(r"Short Description</common:AnnotationType>\s*<common:AnnotationText>([^<]*)<", body)
        assert short and short.group(1) == short_name, (name, short and short.group(1))
        obs = re.findall(r'<frb:Obs OBS_STATUS="A" OBS_VALUE="([^"]+)" TIME_PERIOD="(\d{4})-(\d{2})-\d{2}" />', body)
        assert len(obs) == body.count("<frb:Obs"), f"an observation of {name} was not read"
        got[col] = {(int(y), int(mo)): v for v, y, mo in obs}
        months = sorted(got[col])
        assert months[-1] == MONTH1, (name, months[-1])
        y, mo = months[0]
        while (y, mo) <= MONTH1:
            assert (y, mo) in got[col], (name, y, mo)
            y, mo = (y + 1, 1) if mo == 12 else (y, mo + 1)
    rows = []
    y, mo = MONTH0
    while (y, mo) <= MONTH1:
        vals = [got[col].get((y, mo), "") for _, _, col in H15_SERIES]
        assert all(v == "" or re.fullmatch(r"-?\d+\.\d\d", v) for v in vals), (y, mo, vals)
        rows.append((f"{y}-{mo:02d}", *vals))
        y, mo = (y + 1, 1) if mo == 12 else (y, mo + 1)
    assert rows[0][1] and rows[0][2], rows[0]
    return table(["month", *(c for _, _, c in H15_SERIES)], rows)


def japan(path: Path) -> str:
    """year, gdp, debt of Japan (an empty cell where AMECO has NA)."""
    got: dict[str, dict[int, str]] = {}
    with zipfile.ZipFile(path) as z:
        for col, (name, code, title, unit) in AMECO.items():
            lines = z.read(name).decode("latin-1").splitlines()
            head = [h.strip() for h in lines[0].split(";")]
            assert head[:5] == ["CODE", "COUNTRY", "SUB-CHAPTER", "TITLE", "UNIT"], head[:5]
            rows = [ln.split(";") for ln in lines[1:] if ln.startswith(f"{code};")]
            assert len(rows) == 1, (code, len(rows))
            r = rows[0]
            assert r[1] == "Japan" and r[3].strip() == title and r[4].strip() == unit, (code, r[1:5])
            vals = {int(h): v.strip() for h, v in zip(head[5:], r[5:]) if h}
            got[col] = {y: "" if vals[y] == "NA" else repr(float(vals[y])) for y in range(YEAR0, YEAR1 + 1)}
    assert all(got["gdp"][y] for y in range(YEAR0, YEAR1 + 1))
    return table(["year", *AMECO], [(y, *[got[c][y] for c in AMECO]) for y in range(YEAR0, YEAR1 + 1)])


def page_text(path: Path, page: int) -> str:
    """The text of one PDF page, read with and without -layout."""
    runs = [subprocess.run(["pdftotext", "-enc", "UTF-8", "-f", str(page), "-l", str(page), *opt, str(path), "-"],
                           capture_output=True, text=True, check=True).stdout for opt in ([], ["-layout"])]
    return "\n\f\n".join(runs)


def facts(paths: dict[str, Path]) -> None:
    m = meta(FACTS)
    rows = list(csv.DictReader((SNAP / f"{FACTS}.csv").open(encoding="utf-8")))
    on_page = web = 0
    for r in rows:
        assert "@" not in r["quote"] + r["note"], r["id"]          # no e-mail address is quoted
        src = m["sources"][r["file"]]
        if src["format"] == "pdf":
            p = re.search(r"PDF p\. (\d+)", r["juan"])
            assert p, (r["id"], r["juan"])
            text = normalize(remap(page_text(paths[r["file"]], int(p.group(1))), src))
            assert normalize(r["quote"]) in text, f"{r['id']}: not on PDF p. {p.group(1)} of {r['file']}"
            on_page += 1
        else:
            assert src["format"] == "html" and r["juan"] == "web page", (r["id"], r["juan"])
            web += 1
    print(f"ok {on_page} quotations on their PDF page, {web} on a web page (checked by verify_web_quotes)")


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
    built = {HLW: hlw(paths[HLW_KEY]), HLWPAR: hlwpar(paths[HLW_KEY]), US: us(paths[H15_KEY]),
             JAPAN: japan(paths[AMECO_KEY])}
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
    subprocess.run([sys.executable, str(ROOT / "checks" / "check_ch70.py")], check=True)


if __name__ == "__main__":
    main("--offline" in sys.argv[1:], "--write" in sys.argv[1:])
