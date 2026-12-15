# Chapter 60 (`ch:euro`): the editor's research record (2026-12-15)

Chapter 60 was written by the editor in the same project thread as Chapters 49–59 (the author, 2026-12-13:
“审稿同时开始下一章”“在同一个thread”“之后都这样错开做”; 2026-12-15 10:00 UTC: “往下写五章”, so Chapters 60–64, then
stop). Documents were downloaded by shell with plain curl, each into its own directory of the session's scratchpad, and
read with poppler tools (PDF), as page images where the text layer fails, with Tesseract where a scan has no text
layer, or as HTML and JSON; nothing downloaded is committed. The SHA-256 of every document is in
`data/snapshots/euro_facts.json` (`sources`), `data/snapshots/euro_bis_fx.json` and `data/snapshots/euro_emi98.json`
(`documents`); `data/fetch/euro60.py` fetches them again, compares, finds each quotation on its page (OCR for the two
scans without a text layer), rebuilds `euro_bis_fx.csv` and `euro_emi98.csv` and runs the check.

## 1. Sources and how each was read

| key | what | read how |
|---|---|---|
| bis79_60, bis79img_60 | BIS, 49th Annual Report (June 1979), chapter VI | scan with a character-recognition layer that spaces letters apart: format `image`; each quotation typed from the page and found in the layer once spaces and hyphens are removed; printed page = PDF page − 5; the ECU basket table (p. 145) checked figure by figure, sentences with fractions part by part |
| bis93_60, bis93img_60 | BIS, 63rd Annual Report (June 1993), chapter VIII | as bis79_60; printed page = PDF page − 7 |
| bis94_60, bis94img_60 | BIS, 64th Annual Report (June 1994), chapter VII | as bis79_60; printed page = PDF page − 7 |
| ew93_60, br93_60 | Eichengreen and Wyplosz, “The Unstable EMS”, *BPEA* 1993(1), with Branson's comment (Brookings) | the text layer runs words together: format `image`, as Chapters 51 and 59; printed page = PDF page + 50; the acknowledgement footnote not quoted |
| obst94_60, obst94img_60, obstcc_60 | Obstfeld, “The Logic of Currency Crises”, *Cahiers économiques et monétaires* 43 (1994), the author's scan at Berkeley, and his page for it (the Banque de France's letter of 20 October 1998 permitting the copy) | no text layer: each quotation typed from the page image and checked against `pdftoppm -r 300 -gray` + `tesseract -l eng` (squeezed, or the words of three or more letters in order where symbols are misread); equations and the example's figures typed from the images (obst94img_60); printed page = PDF page + 188; the author footnote not quoted |
| delors89_60 | Committee for the Study of Economic and Monetary Union, the Delors report (1989), the ECB's scan | as obst94_60; printed page = PDF page + 3; the year and publisher from Eichengreen 1992's references (row ei_delors) |
| emi98_60, emi98img_60, emi98tab_60 | EMI, Convergence Report (March 1998) | text layer; printed page = PDF page − 8; '1½' printed as '1‰' in the layer (two sentences read on the page images); Table A (PDF p. 33) parsed into `euro_emi98.csv` by its four headings |
| ecb01_60 | ECB, *The Monetary Policy of the ECB* (2001) | text layer; printed page = PDF page − 1; the Treaty's articles from its annex |
| s74_60, e209_60 | Eichengreen, *Should the Maastricht Treaty Be Saved?* (PSIF 74, 1992); Obstfeld, *EMU: Ready or Not?* (EIF 209, 1998) | text layer; printed page = PDF page − 6 |
| mong_60 | Mongelli, ECB Working Paper 138 (2002), the file of Chapter 37 | text layer |
| hans92_60, hpl_60 | Commons debate of 24 September 1992 (historic Hansard); the People page of Norman Lamont | HTML |
| ecbconv_60 | the ECB's “Introduction to the euro” (fixed conversion rates, the member states) | HTML |
| loc_delors60, gnd_schlesinger60 | LoC n85315383 (Delors), GND 118759345 (Schlesinger, MARC XML from d-nb.info) | JSON, XML read as text |
| bisxru{gb,de,it,fr,es,se}_60 | BIS Data Portal, WS_XRU daily rates against the dollar, 1992–1993 (SDMX API, CSV) | `euro_bis_fx.csv`; the euro series converted back at the ECB's fixed rates |

Reused: Chapter 37's `mundell_facts` (Mundell's GND record, Mongelli), Chapter 45's `monetarism_facts` (the ECB's
history page, Gerberding, Worms and Seitz), Chapter 46's `floating_facts` (the BIS's terms and the Data Portal's legal
page), Chapter 49's `credibility_facts` (the Bundesbank Act of 1957).

## 2. What could not be had or was not used

- The Treaty on European Union itself: eur-lex.europa.eu answered with an empty 202 and an AWS WAF challenge (a
  refusal; not retried). The articles come from the extracts in the Convergence Report and the ECB's book.
- www.cvce.eu (403), imf.org, NBER and the other hosts refused in earlier chapters: not tried again.
- The European Commission's *One Market, One Money* (1990) was downloaded (a 341-page scan) but not used; its estimate
  of the cost of exchanging currencies is taken from Eichengreen (1992), as the 史料说明 says.
- Obstfeld (1996, *EER*), a PLAN candidate, was not used; the 1994 paper carries the model.

## 3. Inconsistencies between the sources (all in the 史料说明)

- Obstfeld (1994) gives the expected devaluation of his second equilibrium as 5.71% per period; his eq. (34) with his
  parameters gives about 4.56% at the threshold he reports, while his 1.23% for the first agrees with (34).
- His eq. (29) prints the first term as λu_t; (27) and (28) give λu_t/α (the same in his example, α = 1).
- His thresholds 0.0099 and −0.0234 come with a value of c he does not print; the book sets √(2c) = 0.03 and gets
  0.0098 and −0.0234.
- Eichengreen and Wyplosz's Table 5 sums to 106.2% and does not state its base; the table gives the six shares as
  printed and the datasource says they add to 106.2% (the book's calculation).

## 4. Notes for later chapters

- Chapter 61 takes the question “储备看起来还够的时候，投机攻击为什么会突然发生？” and the first-generation model,
  which Chapter 60 names as its subject (FORWARD_REFS).
- Chapter 69 takes the two gaps of Obstfeld (1998): no statutory lender of last resort for the ECB and no common
  fiscal arm (FORWARD_REFS).
- The BIS Annual Reports before about 1995 are scans with a character-recognition layer: treat their quotations as
  read from the page (format `image`), find them in the layer with spaces and hyphens removed, and read fractions and
  tables on the page images.
- A scan without a text layer (Obstfeld 1994, the Delors report): type the quotation from the page image and check it
  against a Tesseract reading made for that purpose only (pdftoppm -r 300 -gray, tesseract -l eng); do not quote the
  OCR text itself.
- The BIS Data Portal's SDMX API gives daily series as CSV with labels (`D.<country>.<currency>.A`, `startPeriod`,
  `endPeriod`); the euro-area currencies before 1999 come as euros per dollar and are converted back at the fixed rates.
