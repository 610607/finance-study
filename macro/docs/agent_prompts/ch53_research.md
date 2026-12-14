# Chapter 53 (`ch:rbc`): the editor's research record (2026-12-14)

Chapter 53 was written by the editor in the same project thread as Chapters 49–52, after the author lifted the pause
that followed Book 3 (2026-12-14: “继续往下写”). It is the first chapter of Part 8 and of the fourth volume (第 4
分册); Chapter 54 is begun while it is in review (the author, 2026-12-13: “审稿同时开始下一章”“在同一个thread”“之后都
这样错开做”). Documents were downloaded by shell, each into its own directory of the session's scratchpad, and read
with poppler tools (PDF) or as text (web pages, JSON, the BEA's flat files, the San Francisco Fed's workbook with
openpyxl); nothing downloaded is committed. The SHA-256 of every document is in `data/snapshots/rbc_facts.json`
(`sources`) and in the `documents` of `rbc_us_quarterly.json` and `rbc_tfp.json`; `data/fetch/rbc53.py` fetches them
again, compares and runs the check.

## 1. Sources and how each was read

| key | what | read how |
|---|---|---|
| epl2004 | Prescott, “The Transformation of Macroeconomic Policy and Research”, Prize Lecture, 8 December 2004 (nobelprize.org) | text layer; printed page = PDF page + 369 |
| fkl2004 | Kydland, “Quantitative Aggregate Theory”, Prize Lecture, 8 December 2004 | text layer; printed page = PDF page + 340 |
| adv2004 | The Royal Swedish Academy of Sciences, scientific background (“Advanced information”) for the 2004 prize, 11 October 2004 | text layer, cited by PDF page; Table 1 (Cooley and Prescott's statistics) on PDF p. 23, quoted from the layout text |
| rebelo2005 | Rebelo, “Real Business Cycle Models: Past, Present, and Future”, the author's version of March 2005 on his Northwestern page (published *SJE* 107(2), 2005, pp. 217–238, per Crossref) | text layer; printed page = PDF page; the text says the pages are those of this version |
| hayashi2003 | Hayashi, “Japan's Lost Decade”, slides on RIETI's site (PDF of 2 June 2003) | text layer, cited by PDF page; Table 1 from the layout text |
| hpabs | EconPapers' record of Hayashi and Prescott (2002), with the abstract (marked “Copyright: Elsevier”) | web page |
| kawamoto2005 | Kawamoto, “What Do the Purified Solow Residuals Tell Us about Japan's Lost Decade?”, *Monetary and Economic Studies*, February 2005 (IMES, Bank of Japan) | text layer; printed page = PDF page + 112; the journal prints “DO NOT REPRINT OR REPRODUCE WITHOUT PERMISSION.” (short phrases only, numbers as facts) |
| frbsftfp, frbsfpol, fernaldtfp | The San Francisco Fed's TFP page, its site policies, and Fernald's workbook `quarterly_tfp.xlsx` (produced 6 November 2026) | web pages; the workbook's sheets `readme` and `quarterly` (five columns kept, 1954:Q1–2019:Q4) |
| beaq, bearg, beafaq | The BEA's bulk files `NipaDataQ.txt` and `SeriesRegister.txt` (apps.bea.gov/national/Release/TXT/) and its FAQ 145 on reuse | CSV; the register is checked for each code's label, metric and table line |
| smhp | statsmodels 0.14.4 documentation of `hpfilter` (the formula and λ = 1600 for quarterly data) | web page; the installed version is 0.14.5 |
| cr_* | Crossref records of Kydland and Prescott (1982), Hodrick and Prescott (1997), Klein (2000), Rebelo (2005), Hayashi and Prescott (2002) | JSON; the rows quote the record's strings from the pages to the volume |

Rows and snapshots of other chapters used again (their own scripts check them): `nbc_quote` of `credibility_facts`
(the Nobel site's terms) and `naturalrate_us_1959_1985` (ERP 2000, table B-40: 9.7% in 1982, 5.8% in 1979), both
now listing 53 in `used_in`. Kydland's and Prescott's life dates are Chapter 49's (`gnd49`, `loc49`).

## 2. Decisions taken while writing

- **FRED is not used.** A first draft took the quarterly series and the monthly unemployment rate from FRED's
  fredgraph files. FRED's terms say “Don't do any data mining, scraping or extraction of FRED data” and forbid
  storing or caching its content; Parts 5–7 had already ruled FRED out. The draft was rebuilt before it was
  committed: the BEA's series come from the BEA's own bulk files (the values are identical to FRED's copies), the
  unemployment rate from ERP 2000 as in Chapter 49 (the monthly peak of 10.8% and the record until April 2020 were
  dropped from the opening), and hours and output per hour from Fernald's workbook (below). The cached FRED files
  were deleted.
- **Hours and output per hour.** The BLS site refuses automated requests (403). Fernald's workbook gives the business
  sector's output (`dY`, the average of the product and income sides) and hours (`dhours`) as quarterly rates at an
  annual rate (400 × Δln). Their cumulated sums divided by 400 are the logs up to a constant, which the HP trend
  absorbs. Against the BLS's nonfarm business series (as read on FRED in the discarded draft) the moments differ
  little: hours 1.81% against 1.83%, the productivity correlation 0.38 against 0.41, 0.57 against 0.62 for
  1954–1991, −0.03 against −0.12 for 1984–2019.
- **The model.** linearsolve 3.6.3 (MIT, Brian C. Jenkins; the `klein()` docstring says the algorithm is based on
  Klein 2000; it uses SciPy's `ordqz`). Under pandas 3, `log_linear=True` fails (`'Series' object has no attribute
  'ravel'`). The library is not patched: the model is written in the logs of its variables (`set_ss(np.log(ss))`,
  `log_linear=False`); `models()` asserts the failure and that the log rules equal the level rules scaled by the
  steady state. Calibration: the scientific background's K/Y = 8, r = 0.015, α = 0.35, l = 0.2, ρ = 0.95, σ = 0.7%.
  Simulation: Cooley and Prescott's 100 runs of 150 quarters (as the scientific background reports them), 300
  quarters dropped at the start of each run, seeds 0–99.
- **Data window.** 1954Q1–2019Q4 (the year 2020 excluded so that the pandemic does not drive the statistics);
  1954Q1–1991Q2 is Cooley and Prescott's sample; 1984Q1–2019Q4 for the later productivity correlation. No recession
  dating is used (NBER is not to be retried; FRED's USRECQ is NBER-derived).
- **Not obtained.** Kydland and Prescott (1982) (JSTOR), Long and Plosser (1983) (journals.uchicago.edu: 403),
  Prescott (1986) (minneapolisfed.org and researchdatabase.minneapolisfed.org: 403), the text of Hayashi and
  Prescott (2002) (sciencedirect.com: 403). The chapter relies on the lectures, the scientific background, Rebelo
  and the abstract; Prescott's 75% and Galí's results are cited through Rebelo. Summers (1986) was dropped: no
  source was obtained. RIETI's event pages (403) were not used; only the slides.
- **Kydland and Prescott's end page**: 1371 in the scientific background's references, 1370 in Kydland's lecture;
  Crossref gives the first page only. Said in the 史料说明 and the bibliography.

## 3. Sites that refused or were not tried

minneapolisfed.org and researchdatabase.minneapolisfed.org (403), journals.uchicago.edu (403), sciencedirect.com
(403), scholar.harvard.edu (403), bls.gov (403), web.archive.org (connection reset), rieti.go.jp event pages (403);
NBER, aeaweb (JEP), CEPAL and the IMF's bulk download are not tried under earlier rules. None was retried or
bypassed, and no mirror of a refusing site was used.

## Added in the editor's round after the review

- Prescott's Prize Lecture, pp. 385–387 (already cached): footnote 9 (the lottery commodity point; lottery equilibria
  equivalent to Arrow–Debreu equilibria), Heckman and MaCurdy (1980) on married women, the low micro regression
  coefficient against the aggregate elasticity, and the G-7 test (marginal tax rates near 0.40 and 0.60; Western
  Europeans working a third less). Rows `epl_lottery`, `epl_heckman`, `epl_lowcoef`, `epl_g7`, `epl_g7rates`,
  `epl_g7pred`.
- Kawamoto (2005), pp. 114, 124, 127: the naive TFP of the JIP database (0.5% a year in 1990–98 against 1.6% in the
  1980s), the 54 industries of the non-farm, non-mining private economy out of 84, labour input not adjusted for
  quality. Rows `kaw_jip`, `kaw_54`, `kaw_nonqa`. Table 1's layout text reads '0.52' and '1.21' where the page image
  shows 0.5 and 1.2 with note marks 2 and 1, so the prose sentence is quoted instead.
