# Chapter 83 (`ch:longarcs`): the editor's research record (2026-12-18)

Chapter 83 follows Chapter 82 in Part 11. It was written by the editor in the same project thread as Chapters 49–82
(the author, 2026-12-13: “审稿同时开始下一章”“在同一个thread”“之后都这样错开做”; 2026-12-17 00:11 UTC: “继续往下写”, no
stop point given), begun while Chapter 82 was in review. Documents were downloaded by shell with plain curl (no browser
user agent), each into its own directory of the session's scratchpad, and read with poppler tools (PDF), xlrd (the
BCRA workbook) or as text with the tags removed (HTML); nothing downloaded is committed. The SHA-256 of every document
is in `data/snapshots/longarcs83_facts.json` (`sources`) and in the `documents` of the CPI snapshot;
`data/fetch/longarcs83.py` fetches them again (or reads the cache with `--offline`), compares, rebuilds the CPI
snapshot, reads the five exchange rates from the workbook, finds each quotation of a PDF on its page, runs
`verify_web_quotes.py` and the check. `data/fetch/maddison2023_longarcs83.py` rebuilds `maddison2023_longarcs` from
Chapter 21's copy of the Maddison workbook (same SHA-256).

## 1. Sources and how each was read

| key | what | read how |
|---|---|---|
| taylor18_83 | Taylor, “The Argentina Paradox: microexplanations and macropuzzles”, Latin American Economic Review 27:3 (2018) | Springer's PDF (CC BY 4.0); printed page = PDF page; the trade and investment-wedge accounts, the saying of the four economies, the deep determinants |
| cg18_83 | Campante and Glaeser, “Yet another tale of two cities: Buenos Aires and Chicago”, LAER 27:2 (2018) | Springer's PDF (CC BY 4.0); printed page = PDF page; the wages, schooling, the regressions and their own caveats |
| gdl18_83 | Glaeser, Di Tella and Llach, “Introduction to Argentine exceptionalism”, LAER 27:1 (2018) | Springer's PDF (CC BY 4.0); printed page = PDF page; the four groups of explanations, the defaults, the 53 years, the editors' synthesis |
| hac2024_83 | Ministerio de Economía (Hacienda), the fiscal result of 2024, 17 January 2025 | the web page on argentina.gob.ar (CC BY 4.0); 0.3% and 1.8% of GDP, the first surplus since 2010, “ancla fiscal” |
| cepo25_83 | Ministerio de Desregulación y Transformación del Estado, the end of the “cepo”, 14 April 2025 | the web page on argentina.gob.ar (CC BY 4.0); the gap above 170%, 25.5% and 2.2%, “el viernes”, the IMF agreement; after the review: the exporters' regime of Decree 28/2023 (80% / 20%), its repeal by DNU 269/2025, and the page's credit to the government's “ajuste fiscal y estabilización monetaria” (told as the government's own account). The page names the president and two ministers; the book does not name them (their dates would need records; the Library of Congress's record of the president, n2015032735, gives 1970-10-22, but no row was made) |
| bcrapage_83, bcra3500_83 | the BCRA's statistics page and the workbook com3500.xls (the wholesale reference rate of Communication A 3500) | the page for what the series is; xlrd for five days of the workbook (12 and 13 December 2023, 11 and 14 April 2025, 17 December 2026); “Todos los derechos reservados”: numbers only, the workbook not committed, its metadata (a person's name) and the page's telephone number not copied |
| indecpol_83 | INDEC, “Políticas de difusión estadística” (2018) | INDEC's PDF; the licence (Creative Commons, reproduction allowed with attribution, changes stated) on the unnumbered legal page (PDF page 2) and on page 17 (printed 17, = PDF page) |
| indec_csv83 | INDEC, serie_ipc_divisiones.csv | the national general level, December 2016 to November 2026 (120 months); the snapshot `longarcs83_cpi` keeps four columns, with the changes stated in its notes |
| mpd2023 workbook | Maddison Project Database 2023 (Bolt and van Zanden), Chapter 21's copy | `maddison2023_longarcs` (JPN, ARG, CHN, USA, 1870–2022); the sources by country printed into the bibliography item `mpd83src` (the workbook's citation policy for a figure of fewer than twelve countries) |

Told from earlier chapters (told()/tell() assert the words): Chapters 1, 5, 20, 24, 29, 30, 35, 42, 43, 48, 51, 52, 58,
59, 61, 67, 72, 75, 79, 81 and 82; 19 of their bibliography items say how Chapter 83 uses them.

Not read, told after Taylor: Llach's paper on education and health, Hall and Jones (1999), Berlinski (2003) and the
model of Estevadeordal and Taylor (2013) (each named in the text as Taylor's). The issue's other five papers (seven with
those two) were not read. The December 2023 devaluation announcement (Caputo) was found only on news sites, so it is not used;
the new government that took office in December 2023 is not named for the same reason (no primary page read). The
“four economies” saying is told as Taylor tells it (“possibly apocryphal”), without the attributions found elsewhere.

## 2. Decisions

- **Measure**: each economy's GDP per head relative to the United States in the same year (本书的设定); 1966 and 2020
  are the first years Japan and China are ahead of Argentina and stay ahead (`passed()` in the check).
- **Order**: the saying, then the arcs (`fig:longarcs_rel`), then Japan, Argentina (with the case box of 2023–2026 and
  `fig:longarcs_arg`), China, the three together (`tab:longarcs-layers`, the compare box on borrowing in own and
  foreign currency), what holds, the example, the debate, the 史料说明, what remains.
- **Debate**: Campante and Glaeser (human capital) against Taylor (trade and the investment wedge), each side's
  replies from its own paper (“在同一篇论文里也说”), the editors' synthesis, “至今没有定论”. Taylor's 0.500 for a 50%
  wedge is told as his; the exact 0.405 is in the 史料说明.
- **Dates inferred**: the announcement of 14 April 2025 (a Monday) says “el viernes”: 11 April 2025 (本书的推算),
  the weekday asserted in the check.
- **The 1890s peak**: 1894–1896 are the only years before 1913 above 70% of the United States; the cause was not
  found (said in the 史料说明).
- **Persons**: 高桥是清 (Chapter 30's form and dates) and 毛泽东 (Chapter 43's); the Latin-script authors without dates.
- **Quotation**: the CC BY articles paraphrased with short quotes; the BCRA's rates as numbers only; affiliations and
  acknowledgements of the authors not copied.
