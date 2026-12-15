# Chapter 57 (`ch:labor`): the editor's research record (2026-12-15)

Chapter 57 was written by the editor in the same project thread as Chapters 49–56 (the author, 2026-12-13:
“审稿同时开始下一章”“在同一个thread”“之后都这样错开做”; 2026-12-14 23:23 UTC: “继续写两章”, so Chapters 56 and 57, then
stop). Documents were downloaded by shell, each into its own directory of the session's scratchpad, and read with
poppler tools (PDF), Tesseract (scans without a usable text layer), as page images where the text layer fails, or as
HTML, JSON or CSV; nothing downloaded is committed. The SHA-256 of every document is in
`data/snapshots/labor_facts.json` (`sources`) and in `labor_uk.json`, `labor_ameco.json` and `labor_temp.json`
(`documents`); `data/fetch/labor57.py` fetches them again, compares, finds each quotation on its page, rebuilds the
three data files and runs the check.

## 1. Sources and how each was read

| key | what | read how |
|---|---|---|
| nb10_57, nb10img_57 | The 2010 scientific background, “Markets with Search Frictions” (nobelprize.org) | text layer; printed page = PDF page − 1; equations (5), (10), (13) and footnotes 6–7 typed from the page images and compared word by word with Tesseract's reading |
| pr10_57 | The press release of 11 October 2010 | HTML; the page's contact lines are not quoted |
| pisslec_57 | Pissarides, Prize Lecture, 8 December 2010 | text layer; printed page = PDF page + 395 |
| mortlec_57 | Mortensen, Prize Lecture, 8 December 2010 | text layer; printed page = PDF page + 358; only p. 359 used |
| nb01_57 | The 2001 “Advanced information”, “Markets with Asymmetric Information” | no text layer: Tesseract (pdftoppm at 300 dpi, English model); printed page = PDF page − 1 |
| stiglec_57 | Stiglitz, Prize Lecture, 8 December 2001 | the text layer spaces the letters out: quotations found once spaces are removed from both; printed page = PDF page + 471; its reference list (p. 533) gives Shapiro and Stiglitz (1984)'s volume, issue, month and pages |
| iza534_57 | Lindbeck and Snower, “The Insider-Outsider Theory: A Survey”, IZA DP 534, July 2002 | text layer; printed page = PDF page − 3; PDF pp. 2–3 (contact addresses) not quoted |
| bs1986_57, bs1986img_57 | Blanchard and Summers, “Hysteresis and the European Unemployment Problem”, *NBER Macroeconomics Annual* 1986 (the JSTOR copy on larrysummers.com) | the text layer cuts the line ends: Tesseract, quotations taken from whole stretches; printed page = PDF page + 13; equations typed from the page images; JSTOR's cover and footer lines not quoted |
| bdj2012_57 | Bentolila, Dolado and Jimeno, “Reforming an insider-outsider labor market: the Spanish experience”, *IZA JELS* 2012 (Springer, open access) | text layer; Table 1 read from the page; PDF p. 1's e-mail not quoted |
| piie1714_57 | Blanchard, “Should We Reject the Natural Rate Hypothesis?”, PIIE WP 17-14 | text layer; printed page = PDF page |
| onsmay22_57 | ONS, “Labour market overview, UK: May 2022” | HTML; the contact line not quoted |
| onsmgsx_57 and `labor_uk` | ONS LMS series MGSX, MGSC, AP2Y, released 17 November 2026 (CSV generator) | CSV; each file's title, CDID and release date checked; a three-month period is labelled by its middle month, so a quarter equals its middle month's three-month figure |
| `labor_ameco` | AMECO (the files of 24 November 2026, Chapter 50's `ameco_50`), ZUTN | Germany before 1991 is West Germany (D_W) times the ratio of the two in 1991, as AMECO links them; the fetch script checks the link |
| `labor_temp` | Eurostat `lfsa_etpgan`, 15–64, total citizenship, 1995–2025 (JSON-stat) | the dataset's flags kept: b (break in series), d (definition differs) |
| boe2021_57 | Real Decreto-ley 32/2021 (BOE consolidated text) | HTML |
| onsterms_57, estatcopy_57 | The ONS's terms (Open Government Licence) and Eurostat's copyright notice | HTML |
| cr_*, loc_*57 | Two Crossref records (Blanchard–Summers 1986; BDJ 2012) and seven LoC authority records | JSON |

Reused rows: Friedman (1968) and the authority records of Friedman and Phelps (Chapter 44), Hall's (Chapter 39) and Hicks's (Chapter 33), Rebelo (2005) and the 2004 background (Chapter
53), the 2025 background (Chapter 56), the European Commission's legal notice (Chapter 50) and the 2004 background's
version date.

## 2. Not obtained

- Shapiro and Stiglitz (1984): on JSTOR; scans on personal and course sites were not used. The mechanism is told
  through Stiglitz's lecture and the 2001 background; `eq:labor-nsc` is the book's simplified version, said in the
  bibliography and the 史料说明.
- Mortensen and Pissarides (1994), Pissarides (1985), Shimer (2005), Hall (2005), Hagedorn and Manovskii (2008),
  Jackman, Layard and Pissarides (1989), Blanchard and Diamond (1990), Petrongolo and Pissarides (2001): through the
  2010 background and Pissarides's lecture. Layard et al.'s estimates of the non-inflationary rate: through Blanchard
  and Summers.
- The OECD's data API (sdmx.oecd.org, 403) and the BLS (403): AMECO's ZUTN and Eurostat instead. NBER pages were not
  tried (the project's rule).

## 3. The book's models and recomputation (all in `checks/check_ch57.py`)

- DMP as the 2010 background writes Pissarides (1985): (5) $u=\phi/(\phi+\alpha(\theta))$, (10) and (13), matching
  $Au^{\lambda}v^{1-\lambda}$; the book writes ψ for the background's q, p for y, z for b, X for V. A quarter is one
  period: $p=1$, $z=0.4$, $k=0.5$, $\beta=\lambda=0.5$, $A=1.35$, $\phi=0.10$, $r=0.012$; θ by SciPy's `brentq`
  (1.03; u 6.8%, v 7.0%). `tab:labor-dmp` changes one parameter at a time. The derivation of (13) is checked on 2,000
  random draws; Hosios ($\beta=\lambda$) against the planner at $r=0$ with `minimize_scalar`.
- Shimer's puzzle in the debate: productivity 1% lower moves θ 1.8% (u 6.80% → 6.86%); with $z=0.95$ and $k$
  recalibrated to keep θ, θ falls 21.4% (u 7.60%).
- The book's simplified no-shirking condition `eq:labor-nsc` ($z=0$, $\gamma=0.2$, $d=0.5$, $\phi=0.1$, $r=0.05$, a year a
  period): wages 0.62, 1.02, 2.22, 4.22 at u = 10%, 5%, 2%, 1%; u = 5.13% at w = 1.
- Blanchard and Summers's insider rule `eq:labor-bs` with a fixed membership against one renewed each period.
- Persistence on AMECO 1960–2025 (the UK from 1971): AR(1) by OLS; the ADF regression (Δu on a constant, the lagged
  level and one lagged change) with statsmodels' OLS and `mackinnonp`, because statsmodels 0.14.5's `adfuller` fails
  on import under pandas 3 (the check asserts the failure). Only the US rejects a unit root (p < 0.01).
- The power of that test (added in the review): 2,000 simulated stationary AR(1) series with coefficient 0.95 and
  66 years (numpy's generator, seed 57); under one in ten reject the unit root at 5% (`adf_power()`).
