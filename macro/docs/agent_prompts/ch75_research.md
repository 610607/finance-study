# Chapter 75 (`ch:fiscaldominance`): the editor's research record (2026-12-17)

Chapter 75 is the third chapter of Part 10. It was written by the editor in the same project thread as Chapters 49–74
(the author, 2026-12-13: “审稿同时开始下一章”“在同一个thread”“之后都这样错开做”; 2026-12-17 00:11 UTC: “继续往下写”,
no stop point given), begun while Chapter 74 was in review. Documents were downloaded by shell with plain curl (no
browser user agent), each into its own directory of the session's scratchpad, and read with poppler tools (PDF), as
text with the tags removed (HTML) or as JSON (the records); nothing downloaded is committed. The SHA-256 of every
document is in `data/snapshots/fiscal75_facts.json` (`sources`); `data/fetch/fiscal75.py` fetches them again (or reads
the cache with `--offline`), compares, finds each quotation of a PDF on its page, runs `verify_web_quotes.py`, checks
the three data snapshots against their downloads and runs the check.

## 1. Sources and how each was read

| key | what | read how |
|---|---|---|
| ukgp22_75 | HM Treasury, The Growth Plan 2022 (CP 743, 23 September 2022): the energy price guarantee, the taxes, tables 4.1 and 4.2 | GOV.UK PDF; printed page = PDF page − 2; the enquiries e-mail not copied |
| boe220928_75, boelegal_75 | the Bank of England's release of 28 September 2022 (temporary purchases of long-dated gilts, “whatever scale is necessary”, the Treasury's indemnity, gilt sales postponed to 31 October) and its legal page (the Database under the OGL) | bankofengland.co.uk pages |
| boeqb23_75 | Alexander, Fakhoury, Horn, Panjwani and Roberts-Sklar, “Financial stability buy/sell tools: a gilt market case study”, Quarterly Bulletin 2023 (20 November 2023) | bankofengland.co.uk page; signed by five authors, so its readings are theirs in the text; the feedback e-mail not copied |
| hunt221017_75, hmt221017_75, truss221020_75 | Hunt's statement in the Commons and the Treasury's news story of 17 October 2022; Truss's statement of 20 October 2022 | GOV.UK pages |
| ukkwarteng_75, ukhunt_75, uktruss_75 | the GOV.UK pages of the three ministers (dates of office) | GOV.UK pages; Truss's social-media handle not copied |
| leeper91_75 | Leeper, “Equilibria under ‘active’ and ‘passive’ monetary and fiscal policies”, JME 27 (1991) 129–147 | Elsevier's scan on Leeper's site; printed page = PDF page + 128; the text layer garbles the equations, so the rules (2.6)–(2.7) of p. 134 and the roots and four regions of p. 138 were read from the page images; the first footnote not copied |
| sims16_75 | Sims, “Fiscal Policy, Monetary Policy and Central Bank Independence”, Jackson Hole 2016, pp. 313–325 | the Kansas City Fed's PDF; printed page = PDF page + 312 |
| buiter01_75 | Buiter, “The fallacy of the fiscal theory of the price level, again”, Bank of England WP 141 (2001) | the Bank's PDF; abstract p. 5 on PDF page 3, then PDF page + 3; the acknowledgements and contact block not copied |
| cochrane23_75 | Cochrane, The Fiscal Theory of the Price Level, the shortened manuscript on his site (copyright 2021, preface December 2021) | the manuscript leaves out chapters, so each row gives its printed and PDF page; the Princeton book (2023) not read; dedication, permissions and acknowledgements not copied |
| cochrane24_75, cochrane25_75 | Cochrane's comment “Fiscal Narratives for US Inflation” (29 January 2024) and “Monetary-Fiscal Interactions” (5 September 2025) | his site's PDFs; printed page = PDF page; the title-page footnotes not copied |
| boj251219_75 | the Bank of Japan's statement of 19 December 2025 (0.75%, unanimous; the Ministry's attendance) | boj.or.jp page; the address and telephone not copied |
| powell260111_75 | Powell's statement of 11 January 2026 | federalreserve.gov page |
| fed260515_75, fed260522_75, fed261209_75, fedcook_75 | the Board's releases of 15 May (Powell chair pro tempore), 22 May (Warsh sworn in; the FOMC's unanimous choice) and 9 December 2026 (the FOMC raises the range to 4–4¼%, 12–0), and Cook's biography | federalreserve.gov pages; media contacts and telephone not copied |
| scotus26_75 | Trump v. Cook, 609 U.S. 528 (2026), the preliminary print | supremecourt.gov PDF; printed page = PDF page + 526; the text layer drops the ligature ‘fi’; the syllabus is the Reporter's, so the text uses it only for facts and says so; the notice of the print not copied |
| schnabel260507_75 | Schnabel, “The quiet erosion of central bank independence”, Goodhart Lecture, London, 7 May 2026 | ecb.europa.eu page; the IMF's projections only as she gives them; the contact block not copied |
| loc_*75 | Library of Congress authority records of Truss, Kwarteng, Hunt, Trump, Warsh, Cook and Schnabel | id.loc.gov JSON |

Data: `fiscal75_gilts` (the Bank of England Database's 10-year and 20-year nominal par yields, IUDMNPY and IUDLNPY,
1 September to 30 December 2022), `fiscal75_jgb` (the Ministry of Finance's jgbcme_all.csv, 10Y and 30Y, 4 January 2024
to 30 November 2026; the days it shares with Chapter 3's copy `mof_jgb_curves` agree), `fiscal75_ameco` (AMECO's UDGG,
UYIGE and UBLGIE for six governments, 2000–2025, from the archive Chapter 50 read; Japan's 2025 interest and primary
balance are NA). Reused: Chapter 70's `stagnation_us` (H.15, the 10-year yield), Chapter 74's `inflation21_series`
(the BIS policy rates and CPI) and five rows of Chapter 63's `minsky_facts` (Tymoigne and Wray, Drumetz and Pfister);
their `used_in` name 75. FRED and ALFRED are not used.

Other chapters' sentences (Ch 1 the two closures, Law and Lerner; Ch 4 the TGA; Ch 7 Rome; Ch 12 fiat money as a
liability; Ch 13 the floor of demand; Ch 16 Law's System; Ch 17 the Genroku tax; Ch 19 Cannan; Ch 26 Weimar; Ch 30
Takahashi; Ch 34 the ⅜% peg; Ch 49 the condition of independence; Ch 50 the present-value equation and Sargent and
Wallace; Ch 52 Sargent's Germany; Ch 55 the MPC; Ch 63 MMT, Powell and the Bank of Japan's holdings; Ch 66 QE and the
2.5% cap; Ch 67 the open question; Ch 69 Japan and Italy; Ch 70 the 3.07 points; Ch 74 the energy prices and the
question) are checked against their text.

## 2. Decisions

- **Order**: the opening on 22–28 September 2022 (the MPC's hike to 2.25%, the Growth Plan, the gilt market, the Bank's
  operation) ends with the question; the world (debt and interest of 2025 on AMECO, Schnabel's lecture,
  `fig:fd_debt`); active and passive (Leeper's rules `eq:fiscaldominance-rules`, the four regions,
  `ex:fiscaldominance-regions`, Sargent and Wallace, compare box 1); the fiscal theory (the valuation equation
  `eq:fiscaldominance-valuation`, Sims's $20 and $10,000, Ch 12 and Ch 13, `ex:fiscaldominance-ftpl`, long debt, the
  cost of higher rates, Sims on Brazil); fiscal dominance before (told by earlier chapters); MMT against the fiscal
  theory (compare box 2); the Bank of England's thirteen days (LDI, `fig:fd_gilt`, the purchases and sales, Hunt's
  reversal, Truss); after rates came back (case box 日本 · 2025—2026, `ex:fiscaldominance-japan`, Powell's statement,
  Cook, the Court, Warsh and the hikes, `fig:fd_yields`); two debates; 史料说明; legacy; the ending hands Chapter 76
  its question.
- **The Court**: words of the opinion are the Chief Justice's or the Court's; the syllabus only for facts (Trump's
  post and his remark to reporters, then “three days later” the removal), marked 据判决书前的提要的转述.
- **The Quarterly Bulletin**: the article is signed, so its readings (fire-sale dynamics, the yields not defended, the
  minimal spillover) are given to Alexander and his co-authors, its facts (amounts, dates) cited plainly.
- **Debates**: whether the fiscal theory stands (Buiter against Cochrane; Buiter's own concessions that it can mimic and
  that long debt matters; Cochrane's that the controversy is understandable and his 1998 use of the term); why
  inflation fell after 2022 (Cochrane's fiscal shock against Schnabel's monetary dominance; Cochrane's earlier “could
  have brought inflation down earlier” and Schnabel's footnote on the fiscal theory marked 已经).
- **Persons**: Powell, Law, Lerner and Takahashi in earlier chapters' forms; Kwarteng (1975, from the LoC source note),
  Truss, Hunt, Trump and Warsh with dates from the LoC; Cook and Schnabel 生卒年未详 (their records give none; the ECB's
  CV page returned 404); authors of papers without dates.

## 3. Not obtained or not read

Sims (1994) and Woodford (1995) are told after Cochrane's manuscript; Loyo (2000) after Sims; the Princeton edition of
Cochrane's book was not read. The IMF's projections are Schnabel's. The 史料说明 says so.
