# Chapter 64 (`ch:gfc`): the editor's research record (2026-12-17)

Chapter 64 was written by the editor in the same project thread as Chapters 49–63 (the author, 2026-12-13:
“审稿同时开始下一章”“在同一个thread”“之后都这样错开做”; 2026-12-17 00:11 UTC: “继续往下写”, no stop point given),
begun while Chapter 63 was in review. Documents were downloaded by shell with plain curl (no browser user agent), each
into its own directory of the session's scratchpad, and read with poppler tools (PDF), as text with the tags removed
(HTML) or as JSON; nothing downloaded is committed. The SHA-256 of every document is in
`data/snapshots/gfc_facts.json` (`sources`) and in the data snapshots' `documents`; `data/fetch/gfc64.py` fetches them
again (or reads the cache with `--offline`), compares, finds each quotation on its page, rebuilds the data snapshots
from the Federal Reserve Board's data download program and runs the check.

## 1. Sources and how each was read

| key | what | read how |
|---|---|---|
| fcic_64 | The Financial Crisis Inquiry Report, Official Government Edition, January 2011 (govinfo) | text layer; its fonts put the digits and $, %, €, ( ) and - in Unicode's private use area: the snapshot's `charmap` maps them back (verify_web_quotes.py's `remap`); front matter in Roman numerals (roman(PDF − 1)), then printed page = PDF page − 29; the dissent of Hennessey, Holtz-Eakin and Thomas gives the timeline of September 2008 and the note on the three policymakers |
| gor08_64 | Gorton, “The Panic of 2007”, Kansas City Fed symposium, August 2008, pp. 131–262 | text layer; printed page = PDF page + 130 |
| gm09_64 | Gorton and Metrick, “Securitized Banking and the Run on Repo”, Yale ICF WP 09-14, version of 13 November 2009 | text layer; two title pages, then printed page = PDF page − 2; Table 2 Panel D read one row per line, only the haircut (the last figure) read; the acknowledgement footnote of the title page not quoted |
| tay07_64 | Taylor, “Housing and Monetary Policy”, Kansas City Fed symposium, 2007, pp. 463–476 | text layer; printed page = PDF page + 462 |
| sic2_64, sic21_64, sicpg_64 | Iceland's Special Investigation Commission: chapters 2 and 21 in English and the English page | text layer, printed page = PDF page; web page |
| scap09_64 | The Supervisory Capital Assessment Program: Overview of Results, 7 May 2009 | text layer (some words spaced out letter by letter; no quotation spans them); a cover, then printed page = PDF page − 1 |
| bt10_64, bs09_64, bs08_64, ba10_64 | Bernanke's testimony of 2 September 2010 and speeches of 21 August 2009, 13 May 2008 and 3 January 2010 | web pages of the Board (U.S. government works) |
| swap08_64, cut08_64 | the Board's press releases of 13 and 8 October 2008 | web pages |
| g20_64 | the G20's Pittsburgh statement, 24–25 September 2009 (University of Toronto's G20 Information Centre) | web page |
| loc_paulson64 | Library of Congress record of Henry M. Paulson | MADS/RDF JSON |

Data: the Board's data download program (not FRED): commercial paper (`gfc_cp`, DTBSPCKA and DTBSPCKF, weekly), H.4.1
(`gfc_fed`, 22 lines, Wednesdays; the release's −999999 for ended lines left empty), H.15 (`gfc_rates`, the same zip as
Chapter 62's `moderation_rates`); Shiller's Fig3-1.xls (`gfc_home`, the same copy as Chapter 62's); the BEA's A191RX
(`gfc_us`, the same files as Chapter 62's). The rows of other snapshots reused: depressionus_facts (loc_bernanke),
newkeynesian_facts (loc_taylor), goldstandard_facts (bg_ultimate, bg_first, sp_knick, sp_lcdef, sp_lc1907,
sp_premium, fr_preamble), smith_facts (rk_300k), japanbubble_facts (loc_backstrom).

## 2. Decisions

- **Gorton and Metrick (2009)** in place of Gorton (2010) and Gorton and Metrick (2012) of the PLAN's candidates: the
  book and the journal version were not obtained; the Yale working paper (version of November 2009) has the definitions,
  the example of 100, 80 and 88 dollars and Table 2. The guide's goal names it, and the PLAN's goal was changed to match.
  Bernanke's memoir (2015) was not used: his speeches and testimony of 2008–2010 instead.
- **Bernanke and the inquiry commission** are both sides of the Lehman debate; the 史料说明 says that the report rests on
  interviews after the fact and that Bernanke was a decision maker.
- **The data of today against the sources**: Gorton's fall of $404 billion in ABCP to December 2007 against $382
  billion in the Board's series; Bernanke's “nearly 6 percent” annual pace of 2008Q4–2009Q1 against 6.5% in today's
  BEA data; Northern Rock's nationalization in September 2007 (Bernanke) against 22 February 2008 (the Icelandic
  commission, which the text follows). All three are said in the 史料说明.
- **The examples**: tranches and a CDO of mezzanine tranches with exact fractions (`fractions.Fraction`), the threshold
  of 8% by SciPy's brentq; the haircut and forced sale, A ≤ E/h.
- **The Federal Reserve's assets** are grouped by the book into seven groups (`checks/check_ch64.py`: GROUPS); the
  check finds that the lending groups account for more than all of the rise from 3 September to 17 December 2008 and
  that Chapter 4's ratio of 2.47 holds in this copy of H.4.1.
- **The spread** is the three-month eurodollar deposit rate less the three-month Treasury bill rate from H.15 (the
  LIBOR–OIS spread would need data the book does not use).
- **The case** is Iceland (outside the US and the UK as STYLE §12 asks), from the commission's chapters in English.
- **The two debates**: whether low rates caused the housing bubble (Taylor 2007 against Bernanke 2010); whether Lehman
  could have been saved (Bernanke 2009 and 2010 against the commission's majority).
- **Persons**: Bernanke, Taylor, Bagehot and Bäckström keep the format and records of Chapters 28, 54, 23 and 58;
  Paulson has his LoC record; Shiller, Gorton, Metrick, Rajan, Nakaso and Rockoff are named as cited authors.

## 3. Sites not tried

NBER, FRED and ALFRED are not used under the earlier rules (Rockoff 2009 is cited from Chapter 18's row, not fetched).
No site was bypassed and no mirror of a refusing site was used. The inquiry report's front matter has the Government
Printing Office's sales, telephone and mail lines, and Gorton and Metrick's title page an acknowledgement footnote;
none is quoted (rows are asserted to hold no '@').
