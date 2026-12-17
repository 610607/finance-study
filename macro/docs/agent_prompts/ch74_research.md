# Chapter 74 (`ch:inflation21`): the editor's research record (2026-12-17)

Chapter 74 is the second chapter of Part 10. It was written by the editor in the same project thread as Chapters
49–73 (the author, 2026-12-13: “审稿同时开始下一章”“在同一个thread”“之后都这样错开做”; 2026-12-17 00:11 UTC:
“继续往下写”, no stop point given), begun while Chapter 73 was in review. Documents were downloaded by shell with
plain curl (no browser user agent), each into its own directory of the session's scratchpad, and read with poppler
tools (PDF), as text with the tags removed (HTML) or as JSON (the record); nothing downloaded is committed. The SHA-256
of every document is in `data/snapshots/inflation21_facts.json` (`sources`); `data/fetch/inflation74.py` fetches them
again (or reads the cache with `--offline`), compares, finds each quotation of a PDF on its page and runs
`verify_web_quotes.py` and the check. The data series are fetched by `data/fetch/inflation21_series.py` (the SHA-256 of
each download in `documents` of `inflation21_series.json`).

## 1. Sources and how each was read

| key | what | read how |
|---|---|---|
| fed200916_74 … fed220316_74 | the FOMC's statements of 16 September 2020 (the forward guidance), 28 April, 3 November and 15 December 2021 (“transitory”, the taper and its doubling) and 16 March 2022 (the first hike) | federalreserve.gov pages; the page of 3 November prints “November 03, 2021” |
| sep2103_74, sep2112_74 | the Summaries of Economic Projections of 17 March and 15 December 2021 | the Fed's PDFs; “Page N of 17” = PDF page N; table 1's medians and ranges only |
| pc2112_74 | the transcript of Powell's press conference of 15 December 2021 | the Fed's PDF; “Page N of 31” = PDF page N |
| jh21_74, jh25_74 | Powell at Jackson Hole, 27 August 2021 (“Monetary Policy in the Time of COVID”) and 22 August 2025 (“Monetary Policy and the Fed's Framework Review”) | federalreserve.gov pages |
| ecb211216_74, ecb220721_74, ecb250630_74 | the ECB's press conference of 16 December 2021 (statement and questions: Lagarde's “very unlikely” is an answer), its decisions of 21 July 2022 and its strategy update of 30 June 2025 | ecb.europa.eu pages; the contact block not copied; each page's reproduction line checked |
| bcb2103_74 | the BCB's Inflation Report of March 2021, executive summary (Copom's 237th meeting) | bcb.gov.br PDF; printed page = PDF page + 6 |
| tcmb2113_74, tcmb2116_74, tcmb2159_74, tcmb2322_74, tcmbgov_74 | the CBRT's rate releases 2021-13, 2021-16, 2021-59 and 2023-22 (signed by the governors) and its list of governors | tcmb.gov.tr pages; the address, telephone and fax footer not copied |
| nbsppi_74, nbscpi_74, nbsjd_74 | the NBS's releases on October 2021's PPI and CPI and Dong Lijuan's interpretation | stats.gov.cn pages; the interpretation prints 2021/11/10 09:30 (the URL's 202302 is the site's archive) |
| bb23_74 | Bernanke and Blanchard, “What Caused the U.S. Pandemic-Era Inflation?”, Hutchins Center WP 86, June 2023 | the Brookings PDF; printed page = PDF page − 1; published AEJ: Macro 17(3), 2025, 1–35 (Crossref), not read; the Acknowledgments and the donor paragraph not copied |
| be25_74 | Benigno and Eggertsson, “It's Baaack…”, version of 29 October 2025 | Eggertsson's site; printed page = PDF page − 1; first draft NBER WP 31197 (April 2023, Crossref), not read; the title-page footnote and affiliations not copied; tables 1 and 4 cited for their numbers |
| ek23_74 | Eggertsson and Kohn, “The Inflation Surge of the 2020s: The Role of Monetary Policy”, Hutchins Center WP 87, August 2023 | Eggertsson's site; printed page = PDF page − 1; the title page's text layer spaces the letters of its date; acknowledgments not copied |
| loc_lagarde74 | the Library of Congress name authority record of Christine Lagarde (b. 1956) | id.loc.gov JSON |

Data (`inflation21_series`): the BIS's WS_CBPOL (policy rates, end of month; the US as the midpoint of the target
range; the euro area spliced to the deposit facility rate from 18 September 2024) and WS_LONG_CPI (year-on-year CPI,
unit 771) for 30 economies; Eurostat's sts_inppd_m (domestic producer prices of industry excluding construction and
sewerage, B-E36) and prc_hicp_manr (HICP, energy, core) for EA20; the BEA's monthly PCE price indexes (DPCERG,
DPCCRG) from NipaDataM.txt, codes checked in SeriesRegister.txt. Reused: Chapter 70's `stagnation_us` (H.15, the 10-year
breakeven as gs10 − tips10) and Chapter 47's `oil_pinksheet` (the real price of crude); their `used_in` name 74. FRED
and ALFRED are not used; the BLS refuses access, so US consumer prices are the BIS's series.

Other chapters' sentences (Ch 3 the three US price indexes, Fisher and the breakeven; Ch 4 the FOMC; Ch 28 Bernanke;
Ch 38 Phillips; Ch 44 adaptive expectations; Ch 47 the real oil price; Ch 55 the 2% of 2012 and Taylor on 1990; Ch 57
θ, Beveridge and Blanchard; Ch 63 Powell; Ch 66 the 2020 framework, the ELB and agency MBS; Ch 68 the 2009 law; Ch 70
the 10-year yields; Ch 72 the PPI's definition; Ch 73 the saving rate, Powell's one-time bulge and Blanchard's
warning) are checked against their text.

## 2. Decisions

- **Order**: the opening on the week of 17 March 2021 (Copom's hike to 2.75%, the FOMC's median of 0.1% to 2023, the
  CBRT's hike to 19% on 18 March and the new governor of April), the three paths that followed and Bernanke and
  Blanchard's “failed to predict”; the world (30 economies, `fig:infl_world`, PCE and core, the fiscal packages, the
  ECB, energy, oil); transitory or persistent (the 2020 framework and guidance, Powell's five reasons of August 2021,
  the taper, “transitory” dropped in December, the March 2022 hike, the ECB in July 2022, Powell 2025 looking back);
  price shocks or the labour market (BB's four equations, `eq:inflation21-bb`, `ex:inflation21-feedback`,
  `fig:infl_bb`, the estimates and their results, compare box 通胀的两种来源); the steeper curve (BE's Beveridge
  threshold, table 1's six surges, `eq:inflation21-be`, the tests and their weak identification,
  `ex:inflation21-be`); PPI and CPI (euro-area correlations by lag, `fig:infl_ppi`, China in October 2021); early
  movers and the cut against inflation (Brazil, case box 土耳其 · 2021—2023, compare box 巴西与土耳其,
  `ex:inflation21-real`); the 2025 reviews (Fed and ECB, compare box 美联储的框架); two debates; 史料说明; legacy
  (three layers of answer, the breakeven, today's data); the ending hands Chapter 75 its question.
- **BB's simulation**: the book runs equations 3–6 with x = z_w = 0 and a permanent unit shock to z_p; its long-run
  values 0.069 and 0.342 against their printed 0.06 and 0.34 (truncated, the 史料说明 says so).
- **BE's example**: the short-sample column (4) of table 4 with the other terms at 0, a static reading; their “roughly
  above 5%” against the book's 6.0% is explained in the 史料说明.
- **PPI**: the plan's PPI note (the author, 2026-11-09) is delivered as a lag correlation on 2019–2025, read as a
  correlation, not a cause; core lags about ten months.
- **Debates**: how much the labour market mattered (BB against BE and EK's footnote; BB's earlier concessions marked
  已经, BB's condition that the share may grow, BE's own residuals and global test); whether the 2020 framework was to
  blame (EK and BE's reading against Powell 2025; EK's concessions: deliberate, the delay not long, overweighting by
  design, no quantification, no claim that a prompt response would have prevented the surge; Powell's 2022 words only
  据 Eggertsson 与 Kohn 的引述).
- **Persons**: Powell, Bernanke, Blanchard, Lagarde, Taylor, Phillips and Beveridge with dates (earlier chapters' name
  forms); Ağbal, Kavcıoğlu, Erkan and Dong Lijuan 生卒年未详 (not in the Library of Congress; the NBS page gives none);
  the authors of papers without dates.

## 3. Not obtained or not read

The published versions of BB (AEJ: Macro 2025) and BE's NBER first draft were not read; BE and EK cite BB's and EK's
2024 versions, not read. Powell's remarks at Brookings of November 2022 are only as EK quote them. Turkey's Official
Gazette (resmigazete.gov.tr) timed out and was not retried: the governors' dismissals are not dated. The BEA has
revised PCE since Powell's August 2021 figures (4.2 and 3.6 then, 4.4 and 3.8 now). The 史料说明 says so.
