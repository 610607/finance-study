# Chapter 78 (`ch:fragmentation`): the editor's research record (2026-12-17)

Chapter 78 is the sixth chapter of Part 10. It was written by the editor in the same project thread as Chapters 49–77
(the author, 2026-12-13: “审稿同时开始下一章”“在同一个thread”“之后都这样错开做”; 2026-12-17 00:11 UTC: “继续往下写”,
no stop point given), begun while Chapter 77 was in review. Documents were downloaded by shell with plain curl (no
browser user agent), each into its own directory of the session's scratchpad, and read with poppler tools (PDF), as
text with the tags removed (HTML) or as JSON (the records and the Treasury's API); nothing downloaded is committed.
The SHA-256 of every document is in `data/snapshots/fragmentation78_facts.json` (`sources`);
`data/fetch/fragmentation78.py` fetches them again (or reads the cache with `--offline`), compares, finds each
quotation of a PDF on its page, runs `verify_web_quotes.py`, rebuilds the three data snapshots and runs the check.

## 1. Sources and how each was read

| key | what | read how |
|---|---|---|
| eo14257_78, eo14266_78 | Executive Orders 14257 (2 April 2025) and 14266 (9 April 2025) | govinfo.gov Federal Register PDFs; printed page = PDF page + 15040 and + 15624; the GPO's printing artifacts not copied |
| p11012_78 | Proclamation 11012 of 20 February 2026 (section 122 surcharge) | govinfo.gov Federal Register PDF; printed page = PDF page + 9338 |
| scotus_78 | Learning Resources, Inc. v. Trump, No. 24-1287 (with No. 25-250), decided 20 February 2026 | supremecourt.gov slip opinion; parts by their own page numbers (syllabus, opinion of the Court from PDF page 7, Kavanaugh's dissent from PDF page 108); the facts only from the opinion, the syllabus only for who joined; the NOTICE's e-mail not copied |
| powell_78, waller_78, barr_78 | Powell at Jackson Hole (22 August 2025), Waller (17 July 2025), Barr (9 October 2025) | federalreserve.gov pages |
| wallerbio_78, barrbio_78 | the Board's biographies of Waller and Barr | federalreserve.gov pages (Barr took office on 19 July 2022) |
| nelson_78 | Nelson, “A Look Back at ‘Look Through’”, FEDS 2025-037 | federalreserve.gov PDF; two pages unnumbered, then printed page = PDF page − 2; the e-mail address not copied |
| arw_78 | Amiti, Redding and Weinstein, CEP Discussion Paper 1603 (March 2019) | LSE Research Online PDF; printed page = PDF page − 2; the title page forbids reproduction, so the text paraphrases only; the acknowledgements and affiliations not copied |
| gn_78 | Gopinath and Neiman, BFI Working Paper 2025-151 (December 2025) | bfi.uchicago.edu PDF; cover unnumbered, then printed page = PDF page − 1; the e-mail addresses not copied |
| ac_78 | Alfaro and Chor, Jackson Hole paper (draft of 12 August 2023) | kansascityfed.org PDF; printed page = PDF page − 1 |
| wto_78 | WTO, World Trade Report 2023, section A | wto.org PDF of the section; printed page = PDF page + 15 |
| cea_78 | Council of Economic Advisers, note of July 2025 on imported goods | whitehouse.gov PDF; cover unnumbered, then printed page = PDF page − 1 |
| lagarde_78 | Lagarde in Helsinki, 30 September 2025 | ecb.europa.eu page |
| cnstat_78 | 国家统计局《2025 年国民经济和社会发展统计公报》 | stats.gov.cn page; only the numbers are used, nothing quoted |
| loc_waller78, loc_kavanaugh78, loc_barr78 | Library of Congress name authority records | id.loc.gov JSON; only the heading year and the note matching the person; Kavanaugh's birth place not copied |
| trade | Census Bureau, U.S. trade in goods by country (World, China, Mexico, Vietnam), monthly, 2016–2026 | census.gov HTML tables, not seasonally adjusted, millions of dollars |
| customs | Monthly Treasury Statement, table 4, Customs Duties (gross, refunds, net), October 2016 to November 2026 | api.fiscaldata.treasury.gov JSON |
| dollar | Federal Reserve G.5/H.10 nominal broad dollar index, monthly averages, 2016–2026 | federalreserve.gov datadownload CSV (FRED not used) |

## 2. Decisions

- **Order**: the opening on 2 April 2025 (EO 14257, the 10% and the annex rates, China's 34% then 84%, 125% and 145%,
  the 90-day pause, Lagarde's Smoot-Hawley) ends, after Chapter 47's oil shock, with the question; the world (the
  effective rate, `fig:fr_tariff`); prices (`eq:fragmentation-pass` after Gopinath and Neiman, `ex:fragmentation-china`,
  `eq:fragmentation-cpi`, Waller's estimate); the dollar (`eq:fragmentation-dollar`, `ex:fragmentation-mundell` after
  Chapter 37, compare box 关税与本币贬值); the rerouting (ARW 2019, Alfaro and Chor 2023, case box 越南与墨西哥,
  `fig:fr_shares`, Chapter 42's World Bank verdict); the court and the balance of payments (the opinion, Kavanaugh's
  dissent, Proclamation 11012, Chapter 5's identity); the cost of fragmentation (WTO 2023, Prebisch after Chapter 41,
  Lagarde, the NBS); look-through (Nelson 2025, Samuelson in 1973–1974, Chapter 47's `eq:oil-curve`, Chapter 74's
  Bernanke and Blanchard, `ex:fragmentation-steps`); two debates; 史料说明; legacy; the ending hands Chapter 79 its
  question.
- **Effective rate**: the book's own ratio, customs duties gross (no refunds subtracted) over the Census Bureau's
  imports of the same month, not seasonally adjusted; Gopinath and Neiman's own effective rate (14.1% in September,
  by exporter and tariff line) is reported beside it and the difference of weights stated in the 史料说明.
- **Model**: the pass-through equation and the dollar's response are Gopinath and Neiman's notation as the book reads
  it (本书的推导 where derived); the examples' numbers are the book's settings.
- **Debates**: who paid the tariffs (the CEA's note against Gopinath and Neiman; the CEA's “does not identify the
  counterfactual” and energy weights, Gopinath and Neiman's aggregate index and Japanese cars, each from its own
  document, marked 已经); should the Fed look through (Waller against Barr, Powell between; Waller's own question
  about 2021–2022 and his condition, Barr's slack labour market and gradual pass-through). 至今没有定论.
- **Persons**: Trump (Chapter 75's form); Lagarde (Chapter 74's form); Powell, Bernanke, Blanchard, Samuelson, Taylor,
  Prebisch in their earlier chapters' forms; Waller (1959 年生) and Kavanaugh (1965 年生) from the LoC; Barr 生卒年未详
  (his LoC record and the Board's biography give no year; the 史料说明 says so); Roberts (1955 年生) from the Court's
  page as in Chapter 75; authors of papers without dates.

## 3. Not obtained or not read

Fajgelbaum and co-authors (2020), a candidate of the plan, was not read; the IMF's 2023 work on geoeconomic
fragmentation was not used (imf.org avoided). ARW's journal version (2019) was not read; the discussion paper is used
and paraphrased only. Gopinath and Neiman's weights were not checked against the book's ratio. The 史料说明 says so.
