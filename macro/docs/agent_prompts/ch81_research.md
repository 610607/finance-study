# Chapter 81 (`ch:datareliability`): the editor's research record (2026-12-18)

Chapter 81 is the first chapter of Part 11 after Chapter 80. It was written by the editor in the same project thread as
Chapters 49–80 (the author, 2026-12-13: “审稿同时开始下一章”“在同一个thread”“之后都这样错开做”; 2026-12-17 00:11 UTC:
“继续往下写”, no stop point given), begun while Chapter 80 was in review. Documents were downloaded by shell with plain
curl (no browser user agent), each into its own directory of the session's scratchpad, and read with poppler tools
(PDF) or as text with the tags removed (HTML); nothing downloaded is committed. The SHA-256 of every document is in
`data/snapshots/datareliability81_facts.json` (`sources`); `data/fetch/datareliability81.py` fetches them again (or
reads the cache with `--offline`), compares, finds each quotation of a PDF on its page, runs `verify_web_quotes.py` and
the check.

## 1. Sources and how each was read

| key | what | read how |
|---|---|---|
| hoover09_81 | Harrison, “A No-Longer-Useful Lie”, Hoover Digest 2009 No. 1 | the Hoover Institution's web page; the opening (Gorbachev's speech of 30 May 1989), the 1987 memo, the three-fifths verdict |
| harrison03_81 | Harrison, “How Much Did the Soviets Really Spend on Defence?”, Warwick Economic Research Paper 662 (2003) | the WRAP PDF; printed page = PDF page − 2; table 1 (nine estimates for 1980) read row by row from the text layer |
| harrison11_81 | Harrison, “Forging Success: Soviet Managers and Accounting Fraud, 1943 to 1962”, J. Comparative Economics 39 (2011) | the author's postprint on his Warwick page; printed page = PDF page − 1; tank factory no. 255, pripiski |
| bvz20_81 | Bolt and van Zanden, “Maddison style estimates … A new 2020 update”, GGDC Research Memorandum / Maddison WP 15 | the University of Groningen's PDF; printed page = PDF page − 1 |
| bijz18_81 | Bolt, Inklaar, de Jong and van Zanden, “Rebasing ‘Maddison’”, GGDC Research Memorandum 174 (2018) | the University of Groningen's PDF; printed page = PDF page − 1 |
| martinez21_81 | Martinez, “How Much Should We Trust the Dictator's GDP Growth Estimates?”, BFI Working Paper 2021-78 | the Becker Friedman Institute's PDF (bfi.uchicago.edu, not the refused repec.bfi host); printed page = PDF page − 2; the e-mail and acknowledgements not copied |
| bea24_81 | Fixler, de Francisco and Schaaf, “Revisions to GDP, GDI and Their Major Components”, Survey of Current Business, August 2024 | apps.bea.gov PDF; printed page = PDF page; a work of the US government |
| com2010_81 | European Commission, Report on Greek Government Deficit and Debt Statistics, COM(2010) 1 final | the Eurostat PDF Chapter 69 read (`com2010`); table 1 (the revision of 2004) read row by row |
| nbs23rev_81, nbs23qa_81 | 国家统计局 2024 年 12 月 27 日的修订公告与核算司负责人答记者问 | stats.gov.cn web pages; numbers only, the rest paraphrased |
| loc_gorbachev81, loc_akhromeev81 | Library of Congress name authority records | id.loc.gov JSON (dates of Gorbachev and Akhromeev) |

Not used: Harrison's draft on the “real” Soviet budget is marked “preliminary draft, please do not cite”; Ritschl (2002)
on Nazi accounts had no full text open to plain curl (researchonline.lse.ac.uk), and core.ac.uk, zora.uzh.ch (bot
protection, a site block) and research.rug.nl refused; Maddison (2001, 2003), Berliner (1957), Nove (1956), Merridale
(1996) and Davies are told after Harrison, Martinez and Bolt and van Zanden. Khanin and the unchanged prices of 1926/27
are told only through Chapter 31; Mao's China through Chapter 43 (Smil, Meng–Qian–Yared); Nazi finance through
Chapter 30 (MEFO bills, the Reichsbank directors' memorandum). Kataev's dates were not found (the LoC suggest API
returned no matching person), nor Beliakov's: 生卒年未详 in the 史料说明.

## 2. Decisions

- **Order**: Gorbachev's speech of 30 May 1989 opens the chapter (the archive's 77.3 billion rubles, the published
  20.2 billion within them; the Soviet and American shares side by side; the West's guesses; Harrison's three fifths).
  Then how numbers go wrong (three kinds: mismeasurement, coverage, deliberate distortion; Martinez's motive
  and the census of 1937 after Merridale; Harrison: half truths rather than two sets of books); the planned economy (the two lies of 1930 and 1960s; the 1986–1989 memo; the nine estimates
  and `fig:dr_soviet`; pripiski and factory no. 255; growth rates after Chapter 31, Mao after Chapter 43, MEFO after
  Chapter 30); premodern GDP (Maddison's extrapolation `eq:datareliability-extrap`, the subsistence check,
  `ex:datareliability-rebase`, Broadberry–Guan–Li's grades after Chapter 21); today's statistics (BEA's revisions,
  coverage: BIS face and market value of Japan's debt after Chapter 1, China's 2004 census after Chapter 2; pressure:
  the Greek case box with `fig:dr_greece`, Martinez's night lights, `ex:datareliability-compound`, Chapter 72's China
  studies); the compare box; seven questions to ask of data; one debate; 史料说明; legacy (the NBS revision of 2023).
- **Debate**: which year's price ratios for historical income: multiple benchmarks (Bolt et al. 2018) against 1990
  (Bolt and van Zanden 2020). The 2018 paper's judgemental adjustments come before 2020, so 已经; the 2020 paper's
  concessions are 在同一篇论文里也说. Ends “至今没有定论。”.
- **Figures**: `fig:dr_soviet`, the nine rows of Harrison's table 1 as % of GNP, grey for the six at 13–17%, green for
  the two at about 8%, amber hatched for the published 2.8% (single panel, no title). `fig:dr_greece`: (a) the
  deficits of 2000–2003 notified in March 2004 (grey), the military expenditure added in September (amber hatched)
  and the rest (green, computed); (b) the October 2009 revision of 2008 and of the planned 2009 deficit. Data from
  `soviet()` and `greece()` of the check; titles asserted.
- **Hedges and negations**: 30 hedges and 25 other words of the sources (negations, signs, scope) are bound to their
  English in the check (HEDGES, KEPT).
- **Persons**: Gorbachev, Stalin, Akhromeev and the earlier chapters' persons with dates; Kataev and Beliakov 生卒年未详;
  Latin-script authors without dates.

## 3. Open points

- The 1989 share of the budget: 15.7% in the Hoover article's table against Masliukov and Glubokov's 16.1% quoted in
  2003; the denominators may differ (said in the 史料说明).
- Chapter 22's Clark against Feinstein, Chapter 21's spliced Maddison series and Chapter 1's float date of the rouble
  are not taken up (FORWARD_REFS).
- Five rows of the snapshot are not used in the text (hv_bestEffort, hv_hanged, r_notsame, r_pwt, r_sensitive).
