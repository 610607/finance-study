# Chapter 71 (`ch:heterogeneity`): the editor's research record (2026-12-17)

Chapter 71 was written by the editor in the same project thread as Chapters 49–70 (the author, 2026-12-13:
“审稿同时开始下一章”“在同一个thread”“之后都这样错开做”; 2026-12-17 00:11 UTC: “继续往下写”, no stop point given),
begun while Chapter 70 was in review. Documents were downloaded by shell with plain curl (no browser user agent), each
into its own directory of the session's scratchpad, and read with poppler tools (PDF), as text with the tags removed
(HTML), with openpyxl (the workbook) or as JSON (records); nothing downloaded is committed. The SHA-256 of every
document is in `data/snapshots/heterogeneity_facts.json` (`sources`) and in the `documents` of
`heterogeneity_top10.json`; `data/fetch/heterogeneity71.py` fetches them again (or reads the cache with `--offline`),
compares, finds each quotation on its page, rebuilds the data snapshot (with `--write`; otherwise compares) and runs the
check.

## 1. Sources and how each was read

| key | what | read how |
|---|---|---|
| kuz55_71 | Kuznets, “Economic Growth and Income Inequality”, AER 45 (1), March 1955 (presidential address of 29 December 1954) | the JSTOR scan on Piketty's PSE page (as Chapter 40 read Harrod and Solow there); no text layer: quotations typed from the page images as printed and found in the OCR text of their page (pdftoppm -r 300, tesseract); a plate on PDF pages 2–3, so PDF 1 = p. 1 and printed page = PDF page − 2 from PDF 4 |
| pk15aer_71 | Piketty, “About Capital in the Twenty-First Century”, AER P&P 105 (5), 2015 | his PSE page; printed page = PDF page + 47; his address and e-mail in the first footnote not quoted |
| pk15jep_71 | Piketty, “Putting Distribution Back at the Center of Economics”, JEP 29 (1), 2015 | his PSE page; printed page = PDF page + 66; the e-mail line not quoted |
| piketty9_71 | the workbook of Chapter 9 of the technical appendix of *Capital in the Twenty-First Century* (sheet TS9.4) | openpyxl; title, “(decennial average)”, header row, the year column and the note under the table checked before the numbers are read (`heterogeneity_top10`) |
| kmv18_71 | Kaplan, Moll and Violante, “Monetary Policy According to HANK”, AER 108 (3), 2018 | the copy on Moll's site; printed page = PDF page + 696; the text layer garbles typeset mathematics (rows keep its reading, “e −η”, “Λof”); the authors' addresses, e-mails and thanks not quoted |
| kv18_71 | Kaplan and Violante, “Microeconomic Heterogeneity and Macroeconomic Shocks”, JEP 32 (3), 2018 | Kaplan's page; printed page = PDF page + 166 |
| kvw14_71 | Kaplan, Violante and Weidner, “The Wealthy Hand-to-Mouth”, BPEA Spring 2014 | the Brookings PDF; printed page = PDF page + 76 |
| dg24_71 | Debortoli and Galí, “Heterogeneity and Aggregate Fluctuations: Insights from TANK Models”, UPF working paper 1882 (March 2024) | PDF pages (unnumbered); its fonts draw ff, fi, fl and ffi as other characters, mapped back by the charmap in `sources`; the e-mails and acknowledgements on the abstract page not quoted |
| rog15_71 | Rognlie, “Deciphering the Fall and Rise in the Net Capital Share”, BPEA Spring 2015 | the Brookings PDF; PDF pages = printed pages |
| ar15_71 | Acemoglu and Robinson, “The Rise and Decline of General Laws of Capitalism”, JEP 29 (1), 2015 | Robinson's page at Chicago; printed page = PDF page + 2; affiliations and notes not quoted |
| pyz17_71 | Piketty, Yang and Zucman, “Capital Accumulation, Private Property and Rising Inequality in China, 1978–2015”, WID working paper 2017/6 | the HAL copy; PDF pages (unnumbered); Crossref (xref_pyz71) gives the AER 109 (7), 2019 version, not read; the e-mails after the abstract and the acknowledgement not quoted |
| auc19_71 | Auclert, “Monetary Policy and the Redistribution Channel” (December 2018) | his Stanford page; PDF pages (unnumbered); Crossref (xref_auclert71) gives AER 109 (6), 2019, not read; the thanks and e-mail not quoted |
| bern15c_71 | Bernanke, “Monetary policy and inequality”, Brookings blog, 1 June 2015 | HTML as text; the contact block not quoted |
| loc_piketty71 | the Library of Congress name authority record for Piketty | id.loc.gov JSON (born 1971) |

`data/fetch/verify_web_quotes.py`: `normalize()` now also removes the zero-width space (U+200B) that the AER's PDFs
put around mathematics, as it already removed the soft hyphen and the direction marks; this can only let more
quotations be found, and the fetch scripts of Chapters 63–70 still pass offline.

Software: `sequence-jacobian` 1.0.0 from PyPI (MIT; `requirements.txt` pins it and numba 0.68.1). The check imports
its `examples/hank.py`, checks that the module still holds the calibration, `Tax = r * B`, the monetary rule and
`tax_rule, div_rule = e_grid, e_grid`, and solves the model itself.

Reused rows: consumption_facts (loc_kuznets), depressionus_facts (loc_bernanke). Other chapters' sentences (Ch 2, 16,
21, 22, 39, 40, 41, 50, 59, 62, 70) are checked against their text.

## 2. Decisions

- **Order**: the opening is Kuznets's address and his saving concentrated at the top, then Chapters 39 and 70 for the
  question; the world (the representative agent, HANK, Kaplan–Violante–Weidner's hand-to-mouth, the rebate MPC); two
  households (`eq:heterogeneity-tank`, `ex:heterogeneity-tank`, compare box RANK against HANK); the HANK decomposition
  (KMV's 80/20, Ricardian equivalence through Chapter 50, Auclert's three channels, `ex:heterogeneity-hank`,
  `fig:het_hank`); the long run (Kuznets's data and swing, Chapters 21 and 22's Engels' pause, Piketty, TS9.4,
  `fig:het_top10`, $r-g$, `ex:heterogeneity-rg`, compare box Kuznets against Piketty, case box China 1978–2015); demand
  and the interest rate (Bernanke 2015); two debates; 史料说明; legacy; the ending hands Chapter 72 its question through
  Chapters 62 and 59.
- **Equation (8) of KMV**: the text gives the share of the direct effect in TANK as the first of the two terms KMV write
  (`eq:heterogeneity-tank`, 本书的推导: the step from their sum to the share); the equation number is not used, because
  no row quotes it.
- **The SSJ example**: the package's own one-asset HANK, with two changes said in the text (本书的设定): the skill grid
  from 2 to 7 points and the asset grid from 10 to 500, because the coarse grid puts 30.8% of households at zero and the
  first-year direct effect near zero (said too). The shock: the neutral rate down 0.25 points a quarter, persisting 61%
  a quarter (KMV's η = 0.5). The model's calibration is read from the module (`ast.literal_eval`), not copied.
- **Shares**: KMV compute the shares over the first year; the RANK and TANK shares of `eq:heterogeneity-tank` are at
  impact. `fig:het_hank` (a) marks which is which, and the caption says the four numbers are not on the same footing.
- **TS9.4**: decennial averages labelled 1900, 1910, …; the workbook does not say which years each covers, so the text
  says that the years are the labels (本书的设定). Europe excludes Sweden.
- **Debates**: whether two households are enough (Debortoli–Galí against Kaplan–Violante–Weidner and Kaplan–Violante,
  with Kaplan and Violante's own concession of a strong equivalence for some shocks); whether $r>g$ explains inequality
  (Piketty against Acemoglu–Robinson and Rognlie; Acemoglu and Robinson's own concession that a higher $r$ is probably
  a force for inequality; Piketty's reply in the JEP). Each reply is from its own source.
- **Persons**: Kuznets, Summers, Mankiw, Tobin, Fisher, Marx, Bernanke and Lewis keep earlier chapters' forms; Piketty
  from the Library of Congress (1971 年生); Kaplan, Moll, Violante, Weidner, Debortoli, Galí, Auclert, Rognlie,
  Acemoglu, Robinson, Yang, Zucman and Saez without dates.
- **Readability**: five sentences over 80 characters or with four numbers split before the review.

## 3. Not obtained or not read

Kuznets's book of 1953; *Capital in the Twenty-First Century* itself (only the workbook); Piketty and Saez 2014 (as
Piketty reports it); Bilbiie, Campbell–Mankiw 1989, Tobin 1982 and Johnson–Parker–Souleles 2006 (as KMV, Debortoli–Galí
and Auclert report them); the published versions of Auclert and of Piketty–Yang–Zucman; Auclert, Bardóczy, Rognlie and
Straub (2021) on sequence-space Jacobians (the package only; www.princeton.edu refused). The 史料说明 says so.
