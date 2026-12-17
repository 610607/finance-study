# Chapter 73 (`ch:pandemic`): the editor's research record (2026-12-17)

Chapter 73 opens Part 10 and Book 5. It was written by the editor in the same project thread as Chapters 49–72 (the
author, 2026-12-13: “审稿同时开始下一章”“在同一个thread”“之后都这样错开做”; 2026-12-17 00:11 UTC: “继续往下写”,
no stop point given), begun while Chapter 72 was in review. Documents were downloaded by shell with plain curl (no
browser user agent), each into its own directory of the session's scratchpad, and read with poppler tools (PDF), as
text with the tags removed (HTML) or as JSON (records); nothing downloaded is committed. The SHA-256 of every document
is in `data/snapshots/pandemic_facts.json` (`sources`); `data/fetch/pandemic73.py` fetches them again (or reads the
cache with `--offline`), compares, finds each quotation of a PDF on its page and runs `verify_web_quotes.py` and the
check. The data series are fetched by `data/fetch/pandemic_series.py` (the SHA-256 of each download in the notes of
`pandemic_series.json`).

## 1. Sources and how each was read

| key | what | read how |
|---|---|---|
| pc20_73 | the transcript of Powell's press conference of 15 March 2020 (a Sunday) | the Fed's PDF |
| fed0315_73, fed0323_73 | the FOMC's statement of 15 March 2020; the Fed's release of 23 March 2020 (purchases “in the amounts needed”, PMCCF and SMCCF, TALF, the ESF's equity) | federalreserve.gov pages |
| ecb0318_73, ecb0604_73, ecb1210_73 | the ECB's PEPP (18 March 2020) and its two increases (4 June, 10 December 2020) | ecb.europa.eu pages |
| bt0313_73 | the Bundestag's report of the sitting of 13 March 2020 on the short-time work law (Scholz's speech partly in direct quotation, partly in Konjunktiv) | bundestag.de page |
| btwd20_73 | Wissenschaftliche Dienste des Deutschen Bundestages, “Kurzarbeit in der COVID-19-Pandemie”, Aktueller Begriff Nr. 05/20 (6 May 2020) | bundestag.de PDF; printed page = PDF page |
| cares_73, arp_73 | Public Law 116-136 (CARES Act) and Public Law 117-2 (American Rescue Plan Act of 2021) | GovInfo PDFs; printed page of the Statutes at Large = PDF page + 280 (134 STAT.) and + 2 (135 STAT.); the GPO's user tags not copied |
| glsw21_73 | Guerrieri, Lorenzoni, Straub and Werning, “Macroeconomic Implications of COVID-19: Can Negative Supply Shocks Cause Demand Shortages?”, September 2021 version | Lorenzoni's page at Northwestern; printed page = PDF page; published AER 112(5) 2022, 1437–1474 (Crossref), not read; the title-page footnote not copied |
| gll22_73 | Giupponi, Landais and Lapeyre, “Should We Insure Workers or Jobs during Recessions?”, JEP 36(2), 2022 | the LSE's repository copy of the published article; the affiliations, e-mails and the cover's contact line not copied |
| bbd20_73, bbdc20_73 | Barrero, Bloom and Davis, “COVID-19 Is Also a Reallocation Shock”, BPEA Summer 2020; Abraham's comment and the general discussion | Brookings PDFs; the Conflict of Interest Disclosure and acknowledgements not copied; the general discussion is the editors' summary (据纪要的转述) |
| cgw20_73 | Coibion, Gorodnichenko and Weber, “How Did U.S. Consumers Use Their Stimulus Payments?”, IZA DP 13604 (August 2020) | IZA's PDF; printed page = PDF page − 2; the corresponding author's address and the IZA address block not copied |
| blanchard21_73 | Blanchard, “In defense of concerns over the $1.9 trillion relief plan”, PIIE RealTime Economics, 18 February 2021 | PIIE page; its table's last row joined with spaces as extracted |
| pc21_73 | the transcript of Powell's press conference of 17 March 2021 | the Fed's PDF |
| bos21_73 | Barnichon, Oliveira and Shapiro, FRBSF Economic Letter 2021-27 | FRBSF PDF; the reprint-permission line not copied |
| jlnr22_73 | Jordà, Liu, Nechio and Rivera-Reyes, FRBSF Economic Letter 2022-07 | FRBSF PDF |
| loc_scholz73, loc_heil73 | the Library of Congress name authority records of Olaf Scholz (b. 1958) and Hubertus Heil (no dates in the heading; its source note cites a book of 2006: born 1972) | id.loc.gov JSON |

Data (`pandemic_series`): BEA's NIPA flat files (monthly personal income, wages, government social benefits and their
parts, disposable income, consumption and the saving rate; quarterly real GDP and its annualized growth; codes checked
in SeriesRegister.txt), Eurostat (une_rt_m for the US, Germany and Japan; namq_10_gdp for Germany and EA20), the
Bundesagentur's workbook “Angezeigte und realisierte Kurzarbeit” (November 2026) and the Treasury's Monthly Treasury
Statement table 1 (Fiscal Data API). Chapter 66's `zlb_policy` (BIS central-bank total assets as % of GDP) is reused;
its `used_in` now names 73. FRED and ALFRED are not used; the BLS refuses access, so the US unemployment rate is
Eurostat's series (the 史料说明 explains 14.8% against the BLS's first 14.7%).

Other chapters' sentences (Ch 20 Say, 38 Okun, 39 the 2008 rebates and Japan's saving rate, 50 and 68 Feldstein, 54
Yellen, 57 Blanchard and Summers, 63 Powell, 66 QE and the BIS ratios, 70 the 9.6 points, 71 the MPCs, 72 the 2008
shock) are checked against their text.

## 2. Decisions

- **Order**: the opening on the evening of 15 March 2020 (Powell: the Fed has no tools to reach households; only
  fiscal policy can) and the Bundestag's unanimous vote of 13 March (Scholz: “我们有这方面的经验”), CARES on 27 March
  and GLL's “opposite in nature”; the world (GDP falls and unemployment diverging, GLL's two systems, the traditional
  view of a supply shock); supply or demand (GLSW's Keynesian supply shock, `eq:pandemic-rate` and
  `eq:pandemic-cond`, `ex:pandemic-rate`, the policy implications, compare box 两种看法); the US (CARES and ARP
  section by section, `ex:pandemic-rebate`, BEA's income, benefits and saving in `fig:pan_us`, CGW's survey, Ch 71's
  MPCs); jobs (case box 德国 · 2020 · 短时工作 after the WD's note and the Bundesagentur's numbers, `fig:pan_jobs`,
  GLL on insuring jobs or workers, compare box 保收入与保岗位, the EU's SURE); central banks (FOMC, the Fed's 23
  March, PEPP and its increases, the BIS ratios); size and inflation (the MTS deficits, Feldstein recalled, Blanchard's
  arithmetic in `ex:pandemic-gap`, his Phillips-curve argument and the 1960s); two debates; 史料说明; legacy; the
  ending hands Chapter 74 its question.
- **Benefits_oth**: the three highest months (April 2020, January 2021, March 2021) are a data check; that each
  followed a relief law is the book's reading (the December 2020 law from Barnichon et al. and Blanchard only).
- **CGW's 40%**: spent plus planned to spend, with no time limit; the text says it is a different measure from Ch
  71's quarterly MPCs.
- **Debates**: whether insuring jobs slows reallocation (BBD and Abraham, the general discussion 据纪要的转述 three
  times; BBD's own continuity-value hedge marked 已经; GLL as later evidence); whether $1.9 trillion was too much
  (Blanchard and Summers via Barnichon et al., against Powell 2021 and Barnichon et al.; Blanchard's concessions marked
  已经; Jordà et al.'s 3 points with their imprecision and their deflation counterfactual).
- **Persons**: Powell, Scholz, Heil, Yellen, Blanchard, Summers, Say, Okun and Feldstein with dates (earlier chapters'
  name forms); the authors of papers and Abraham without dates.
- **Readability**: dec2 0.7 per thousand after rounding the BEA amounts (3.2, 6.4, 2.9 trillion; 2,400 hundred-million)
  and GLL's 1.5 to 2.5 dollars; the MTS deficits keep the Treasury's figures in hundred-millions.

## 3. Not obtained or not read

CBO, OECD, GAO and congress.gov refused access: no CBO estimates or bill summaries; the December 2020 relief of $900
billion is only as Barnichon et al. and Blanchard report it. Summers's own article was not read (quoted after
Barnichon et al.). The published AER version of GLSW was not checked. BLS refused access. The 史料说明 says so.

## 4. After the review

The editor's round added the BEA's table “Effects of Selected Federal Pandemic Response Programs on Personal Income,
2021Q1 Second” (release date 27 May 2021; www.bea.gov answered 200): table 2.6's line “Other” of government social
benefits holds the economic impact payments (an “Of which” line, its note 5). The table prints no page numbers: its
rows give “PDF p. 1” and `checks/check_ch73.py` treats it as a special case. The FPUC amount after December 2020 was
not found in the sources read: ARP section 9013 only strikes “March 14, 2021” and inserts “September 6, 2021”; the
December 2020 law was not obtained (congress.gov refuses), so the text gives no weekly amount for 2021.

