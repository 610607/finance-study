# Chapter 59 (`ch:transition`): the editor's research record (2026-12-15)

Chapter 59 was written by the editor in the same project thread as Chapters 49–58 (the author, 2026-12-13:
“审稿同时开始下一章”“在同一个thread”“之后都这样错开做”; 2026-12-15 05:46 UTC: “接着写两章”, so Chapters 58 and 59, then
stop), begun while Chapter 58 was in review. Documents were downloaded by shell with plain curl, each into its own
directory of the session's scratchpad, and read with poppler tools (PDF), as page images where the text layer fails, or
as JSON and wikitext; nothing downloaded is committed. The SHA-256 of every document is in
`data/snapshots/transition_facts.json` (`sources`) and `data/snapshots/transition_wdi.json` (`documents`);
`data/fetch/transition59.py` fetches them again, compares, finds each quotation on its page, rebuilds
`transition_wdi.csv` and runs the check. The output numbers come from Penn World Table 10.01 (rgdpna/pop; the workbook
of Chapters 40, 42 and 47) through `data/fetch/pwt1001_transition59.py`; the Maddison numbers (the workbook of Chapter
21, through `data/fetch/maddison2023_transition59.py`) are used only in the 史料说明, as a comparison. The first draft
used Maddison throughout; the reviewer found its Russia and Ukraine far off the national accounts (section 5).

## 1. Sources and how each was read

| key | what | read how |
|---|---|---|
| ls90_59, ls90img_59 | Lipton and Sachs, “Creating a Market Economy in Eastern Europe: The Case of Poland”, *BPEA* 1990(1) (Brookings) | the text layer runs words together: format `image`; each quotation is typed from the page and found in the page's text layer once spaces and hyphens are removed; printed page = PDF page + 74; Table 4's column headings read on the image of PDF p. 36 (pdftoppm, 110 dpi); each month's row of Table 4 is one row of the snapshot |
| ls92_59 | Lipton and Sachs, “Prospects for Russia's Economic Reforms”, *BPEA* 1992(2) (Brookings) | as ls90_59; printed page = PDF page + 212 |
| bk97_59 | Blanchard and Kremer, “Disorganization”, *QJE* 112(4), 1997 (Harvard DASH, Other Posted Material) | text layer; printed page = PDF page + 1089; PDF p. 1 is DASH's cover sheet; the layer prints '2' for the minus sign, ',' for '<' and '(1/2)n' for (1/2)^n, kept in the quotations; the acknowledgement footnote not quoted |
| rol02_59 | Roland, “The Political Economy of Transition”, *JEP* 16(1), 2002, author's version on his Berkeley page | text layer, cited by PDF page; the author note not quoted |
| lqr_59, crlqr_59 | Lau, Qian and Roland, “Reform without Losers”, *JPE* 108(1), 2000: the title page and abstract on Roland's page (2 PDF pages), and Crossref's record of DOI 10.1086/262113 | text layer and JSON; the acknowledgement footnote not quoted; the full article was not available, so the model of the chapter is the book's own setting after the abstract and Roland (2002) |
| wdr96_59 | World Bank, *World Development Report 1996: From Plan to Market* (Documents & Reports PDF, 260 pages) | text layer; printed page = PDF page − 12 from PDF p. 13; the layer drops em dashes and reads some 'CEE' as 'GEE', kept; 'All rights reserved' (row wd_rights96) |
| bs91_59 | India's budget speech of 24 July 1991, Part A (indiabudget.gov.in) | text layer; printed page = PDF page |
| tax85_59, fx89_59 | The State Council's decisions of 15 and 25 December 1993 (国发〔1993〕85 号 and 89 号), Chinese Wikisource revisions 2083976 and 2105930 (raw wikitext) | wikitext; the first transcribed from the State Council's Gazette 1993 no. 30, the second marked 50% proofread |
| loc_*59, gnd_singh59 | LoC authority records of Balcerowicz, Gaidar, Deng Xiaoping and Manmohan Singh; GND 119241374 (Singh) | JSON |
| wdifx_59 | World Bank API v2, PA.NUS.FCRF for China and India, 1985–2000 | JSON, one page; `transition_wdi.csv` is rebuilt from it |

Reused: Chapter 1's `wb_inflation_annual` (Russia 1993–1999), Chapter 43's `planned_facts` (Kornai's and Mao's
records, Kornai's note on “shortage”), Chapter 48's `ratex_facts` (the WDI licence), Chapter 51's `latamdebt_facts`
(Sachs), Chapter 57's `labor_facts` (Blanchard), Chapter 58's `japanbubble_facts` (Caballero, Hoshi and Kashyap on the
transition economies).

## 2. What could not be had

- Naughton (1995) and Kornai's *The Road to a Free Economy*: not read.
- The full text of Lau, Qian and Roland (2000) (journal site refused): title page, abstract and Crossref only.
- The Shenzhen government's copy of the 1993 decisions (www.sz.gov.cn, TLS failure; not retried).
- The World Bank's consumer prices for Poland, China and India (the API timed out repeatedly); Russia's come from
  Chapter 1's snapshot, which has none before 1993.
- Hosts refused or blocked and not retried, as in the earlier chapters (imf.org, NBER, web.archive.org and the others
  listed in the thread's rules).

## 3. Inconsistencies between the sources (all in the 史料说明)

- Lipton and Sachs give Russia's consumer price rise of January 1992 as 250% (p. 231) and as 245% (p. 244).
- Table 4 chained month by month gives 7.4 times for 1989; their note to Table 3 says 636% (7.36 times) from December
  1988 to December 1989. The two differ by less than 1%; rounding alone does not close the gap (with every monthly rate
  at the bottom of its rounding the chain is still above 7.365, the top of 636% rounded; asserted in the check), so the
  text does not blame the rounding.
- Poland's fall: Roland about 20% in the two years after 1989; Penn World Table's real GDP 18% from 1989 to 1991.
- Russia's fall: Roland about 40% in the four years after 1991; the WDR about 40% in 1990–95; Penn World Table 35% in
  1991–95 and 38% in 1990–95.
- China 1984–1994: Roland almost 80%; Penn World Table 76%.
- The Maddison Project Database 2023 against Penn World Table: Russia's GDP per head back to its 1989 level by 2003
  and 1.7 times it in 2010 (Penn World Table: its 1990 level regained in 2006, 1.11 times it in 2010); Ukraine 95% of
  1989 in 2010 (Penn World Table: 71% of 1990). Maddison names no source by country for Russia after 1984.

## 4. Notes for later chapters

- Chapter 60 takes the question “欧洲为什么在 1992 年的汇率危机之后，反而走向了单一货币？”; Chapter 59 ends on central
  Europe anchoring itself on the West and the prospect of EU entry (Roland).
- Chapter 61 (crises where an exchange rate meets a budget) and Chapter 72 (China's state firms, local governments and
  bank credit) are named in `sec:transition-legacy`.
- The Maddison workbook names no source by country for Poland, Russia, Ukraine or India after 1984 (only the general
  line for 2008–2022); China's 1952–2008 source is Wu (2014). Russia's row in 'Sources' is for 1860–1885 only, and the
  former USSR (SUN) is not used.
- A person named in an earlier chapter keeps that chapter's form (Sachs as in Chapter 51, Kornai and Mao as in Chapter
  43, Blanchard as in Chapter 57).

## 5. The review and the editor's round

One independent reviewer, offline (verify_web_quotes and the fetch scripts with `--offline` only). It edited the text
in place (wording, the reading of $k$ in the overhang example, the chain example's numbers, the side of Roland's point
on democracy, markers) and reported what it could not settle. The editor then:
- switched the output numbers and `fig:tr_output` from Maddison to Penn World Table 10.01 (new snapshot
  `pwt1001_transition`, fetch script `data/fetch/pwt1001_transition59.py`, licence and citation rows `pwt_license` and
  `pwt_cite` of Chapter 47's `oil_facts`); the figure is indexed to 1990 = 100 because PWT's Russia starts in 1990, and
  the compare box measures the recovery to the year before each reform (Poland 1996, Russia 2006: six and fourteen years
  after the start);
- dropped the reviewer's unsourced timing of Gaidar's title (no row dates it);
- added rows for Lipton and Sachs's own words that they were advisers to the Polish and Russian governments (body text of
  p. 246, not the authors' note), the title “'Shock Therapy' and Real Incomes” they cite (p. 223) for the name 休克疗法,
  Roland's view that a dual track in Russia would probably have failed after the government's collapse (PDF p. 18),
  and Blanchard and Kremer's “limited” case for gradualism with factors outside the model against subsidies (p. 1123),
  the last two as replies in the first debate;
- wrote the World Bank's “eleven NIS” as 前苏联的 11 个新独立国家 (not 独联体) and marked the months of the Poland/Russia
  compare row as the third and the eighth month of each reform.
Left as it is: China's rate of 1993 against 1994 is the official rate only; the rates of the swap markets before the
unification are in none of the chapter's sources (the 1993 decision does not give them), so the text says 官方汇率.
