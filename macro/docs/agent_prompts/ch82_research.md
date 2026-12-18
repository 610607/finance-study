# Chapter 82 (`ch:assetprices`): the editor's research record (2026-12-18)

Chapter 82 follows Chapter 81 in Part 11. It was written by the editor in the same project thread as Chapters 49–81
(the author, 2026-12-13: “审稿同时开始下一章”“在同一个thread”“之后都这样错开做”; 2026-12-17 00:11 UTC: “继续往下写”, no
stop point given), begun while Chapter 81 was in review. Documents were downloaded by shell with plain curl (no browser
user agent), each into its own directory of the session's scratchpad, and read with poppler tools (PDF), xlrd and
openpyxl (the two workbooks) or as text with the tags removed (HTML); nothing downloaded is committed. The SHA-256 of
every document is in `data/snapshots/assetprices82_facts.json` (`sources`) and in the `documents` of the three data
snapshots; `data/fetch/assetprices82.py` fetches them again (or reads the cache with `--offline`), compares, rebuilds
the three data snapshots, finds each quotation of a PDF on its page, runs `verify_web_quotes.py` and the check.

## 1. Sources and how each was read

| key | what | read how |
|---|---|---|
| bern13_82 | Bernanke, “The Economic Outlook”, testimony before the Joint Economic Committee, 22 May 2013 | the Board's web page; the pace of purchases, the downward pressure, the warning on premature tightening |
| presconf13_82 | Transcript of Chairman Bernanke's press conference, 19 June 2013 | the Board's PDF; pages printed “N of 28” = PDF page; the reporters' outlets not copied (Greg Robb named only) |
| acm13_82 | Adrian, Crump and Moench, “Pricing the Term Structure with Linear Regressions”, NY Fed Staff Report 340 (revised April 2013) | the New York Fed's PDF; the cover and the abstract page unnumbered, then printed page = PDF page − 2 |
| acm_xls82 | the New York Fed's ACM term premium workbook (ACMTermPremium.xls) | xlrd; the monthly sheet (June 1961 to November 2026) and the daily sheet (May to September 2013); y = TP + RNY asserted |
| cleve26_82, cleve_xlsx82 | the Federal Reserve Bank of Cleveland's page on inflation expectations and its workbook | the page (definitions, the TIPS comparison, CC BY-SA 4.0); openpyxl for the 10-year columns, January 1982 to December 2026 |
| nyfedterms_82 | the New York Fed's Terms of Use | the web page: permission to use and share, the attribution line, the label for modified content |
| mp85_82, mp88_82 | Mehra and Prescott, “The Equity Premium: A Puzzle” (1985) and “The Equity Risk Premium: A Solution?” (1988) | scans of the journal pages on Mehra's web page (format image): quotations typed as printed and found once spaces and hyphens are removed |
| mp03_82 | Mehra and Prescott, “The Equity Premium in Retrospect”, Handbook of the Economics of Finance 1B (2003) | Mehra's PDF; printed page = PDF page + 888; table 1 and Siegel's figures |
| barro06_82 | Barro, “Rare Disasters and Asset Markets in the Twentieth Century”, QJE 121 (2006) | Harvard's DASH repository; a cover page added, then printed page = PDF page + 821 |
| burnside11_82 | Burnside, “The Forward Premium is Still a Puzzle”, March 2011 | the author's PDF on his Duke page; the title page unnumbered, then printed page = PDF page − 1 |
| coch11_82 | Cochrane, “Presidential Address: Discount Rates”, JF 66 (2011) | the PDF on Cochrane's web page; printed page = PDF page + 1045 |
| frankel14_82 | Frankel, “Effects of Speculation and Interest Rates in a ‘Carry Trade’ Model of Commodity Prices”, HKS RWP13-022 (January 2014) | the Kennedy School's PDF; the cover and the abstract page unnumbered, then printed page = PDF page − 2 |
| bisqr24_82, bisbull90_82 | BIS Quarterly Review, September 2024 (“Carry off, carry on”), and BIS Bulletin 90 (Aquilina, Lombardi, Schrimpf and Sushko) | the BIS's HTML publication pages (the PDFs are served as HTML); the BIS's translation statement in the bibliography |
| bojrev24_82 | Bank of Japan, Review of Monetary Policy from a Broad Perspective (December 2024) | the copy Chapter 67 read (`boj2024c`); the cover unnumbered, then printed page = PDF page − 7 |

Reused snapshots: `stagnation_us` (H.15 monthly 10-year Treasury and TIPS yields, Chapter 70), `mof_jgb_curves`
(21 September 2016, Chapter 3) and `fiscal75_jgb` (30 November 2026, Chapter 75); 82 added to their `used_in`, and
`checks/check_ch75.py` allows it for `fiscal75_jgb`.

Not used: Rietz (1988) exists only on a course page; Lustig and Verdelhan (2007) and their reply to Burnside are told
after Burnside (the reply's copies are on NBER and MIT's DSpace, neither used); Brunnermeier, Nagel and Pedersen not obtained; the VIX is told from
Chapter 37 (a Cboe page was downloaded but not used); FRED is not used (Chapter 3's breakeven sentences are told, cited
`fred2026`). Schnabel's dates are told from Chapter 75 (生卒年未详).

## 2. Decisions

- **Order**: the taper tantrum opens the chapter (Bernanke's testimony of 22 May 2013 and his press conference of 19
  June; the 117 basis points the ACM 10-year yield rose from 21 May to 5 September, 93 of them term premium). Then the
  present-value formula and three channels (Cochrane); the yield curve's two parts (ACM; the MOVE correlation; the
  monthly series; 2023's autumn; Japan under yield-curve control as the case box); nominal and real (the Cleveland
  Fed's model, TIPS as its out-of-sample test, November 2008 read with H.15 and the model's real rate); the carry trade
  (Chapter 5's UIP slope, Lustig–Verdelhan and Burnside's comment; August 2024 as the case box); stocks (Gordon,
  the example of a stock as a long bond, Cochrane's predictability, the equity premium of Mehra and Prescott);
  commodities (Frankel); the debate on rare disasters; what remains.
- **Debate**: Barro (2006) against Mehra and Prescott (1988, 2003). Each side's replies from its own paper: Mehra and
  Prescott 1988 had already said that equating the real return of a nominal bill with that of a real bill is right
  only if unanticipated inflation is small, and that governments expropriated nominal debt by inflation; Barro in the
  same paper lets bills default partly (q = 0.4) and answers the post-war test (World War II, the nuclear example,
  Cuba, wars and Vietnam). Mehra and Prescott's concession on the Accord stays next to their test. Left open.
- **The book's calculations**: the changes of the ACM series in basis points, the means and extremes of the monthly
  series, the Cleveland Fed's December 2026 split, the gap between H.15's TIPS yield and the model's real rate, the
  30-year less 10-year JGB spreads, the example. Numbers are rounded to one decimal outside the boxes (dec2 1.0 per
  thousand).
- **Licences**: the Board's pages are public domain; the New York Fed's data carry its attribution line and a
  statement that the book modified the content; the Cleveland Fed's data are CC BY-SA 4.0 and the snapshot is offered
  under the same licence; the BIS pages carry the BIS's statement for translations; copyrighted papers short phrases
  only, the rest paraphrased.
