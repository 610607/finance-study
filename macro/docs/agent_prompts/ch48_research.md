# Chapter 48 (`ch:ratex`): the editor's research record (2026-12-11)

Chapter 48 was written by the editor in one project thread, without a separate writer (the author, 2026-12-10:
“现在开始写吧，可以去之前的写作会话看看是什么流程”), so this file records the research after the fact instead of
briefing a writer. Downloaded by shell with the User-Agent "Mozilla/5.0 (X11; Linux x86_64) finance-study quotation
check" into the session's scratchpad, each document in its own directory, read with poppler tools; scans without a
text layer rendered with pdftoppm (100–140 dpi) and read on the images, tesseract (eng, spa) used only to find the
passages. Nothing downloaded is committed. The SHA-256 of every document is in `data/snapshots/ratex_facts.json`
(`sources`) and `ratex_wdi.json` (`documents`); `data/fetch/ratex48.py` fetches them again and compares.

## 1. Sources and how each was read

| key | what | read how |
|---|---|---|
| boston1978 | *After the Phillips Curve* (Boston Fed Conference Series No. 19, Edgartown, June 1978): Morris, Lucas–Sargent and their reply, B. M. Friedman, Solow | text layer, misreadings named in the notes; the first page of Morris's remarks has no printed number (p. 7 by the contents) |
| muth1961 | Muth, *Econometrica* 1961 | JSTOR copy on a PSE page, to verify only; printed pages given |
| lucas1973 | Lucas, *AER* 1973 | the AEA's “top 20” copy, text layer; Tables 1 and 2 typed into `ratex_lucas73` and checked against the layer |
| lucas1976 | Lucas, Carnegie-Rochester 1 (1976) | a course scan at SGH Warsaw without a text layer; every quotation and number read on page images (printed = PDF + 18) |
| sargentwallace1974 | Sargent and Wallace, Minneapolis Fed WP 25 (April 1974) | typescript scan, page images (printed = PDF − 2); the JPE version of 1975 was not obtained and is named only as where the paper appeared |
| fischer1977 | Fischer, *JPE* 1977 | JSTOR copy on the MIT site, to verify only |
| bmr1988 | Ball, Mankiw and Romer, *BPEA* 1988:1 | text layer that runs words together; quotations kept as printed |
| wps1087 | Ades, Kiguel and Liviatan, WPS 1087 (1993) | the World Bank's text version; Ramos's numbers are cited through it |
| bcra1978, bcra1980, bcra1981 | BCRA *Memoria Anual* | scans without text layers, page images (printed = PDF − 3); Spanish decimal commas |
| nobel1995 | press release of 10 October 1995 and the copyright page | web pages; the copyright page allows excerpts of press releases |
| wdi48 | WDI API v2, Argentina 1970–1990: deflator, official rate, growth, external debt | JSON; the licence line from the metadata of PA.NUS.FCRF |
| loc48 | LC Name Authority File, eight records | JSON; Muth's death and Morris's dates are not in the records |

## 2. Decisions taken while writing

- **Lucas (1973), not (1972).** The PLAN entry names the 1972 *JET* model. The chapter uses the simpler model of
  Lucas (1973), which carries the cross-country test the chapter needs; 1972 is named in one clause.
- **Sargent and Wallace's 1974 working paper**, not the 1975 JPE article (not obtained). The text says where the
  paper appeared; every quotation is from the working paper.
- **γ = 5 and τ² = 0.0001 in `ex:ratex-psi` and `fig:ratex_lucas73`.** With γ = 10 the fixed-point equation
  `eq:ratex-psi` has three roots for σx² between about 0.00356 and 0.00372, and the drawn curve jumps. With γ = 5
  the root is unique on the whole axis; the check script asserts this (one sign change on a grid, and the iteration
  converges to the same root). The parameters are marked 教学用的假设: they rank the two countries correctly but
  understate the United States' ψ and overstate Argentina's (the example says so).
- **Inflation of 1979.** Ramos's table (WPS 1087) gives 159.5% for consumer prices; WDI's GDP deflator gives 147.4%.
  The case uses WDI for the deflator–exchange-rate comparison and names the difference in the 史料说明, as it does
  for growth (Ramos 7.6% and the BCRA's −6.1% against WDI's 10.2% and −5.2%).
- **The official rate's unit.** WDI's PA.NUS.FCRF for 1979 is 1.317 × 10⁻⁸ pesos per dollar (today's peso after
  the redenominations); the 史料说明 says so (“亿分之 1.3 比索”), and the text uses only its percentage changes.

## 3. Readings to keep in mind

- Lucas (1976) calls the rule of his example a random walk with drift and writes “Over a sample period during which
  π and σ² remain roughly constant”; the chapter's simulation is the book's, not his.
- Lucas and Sargent's note 13: “this belief” refers to the caricature that “economic policy does not matter”; they
  name Sargent and Wallace as perhaps one main source of it. The chapter quotes it as their words, not as a
  verdict.
- The BCRA's report of 1981 grants some influence to the recession of the industrial countries before saying that
  internal factors were decisive; the chapter keeps both halves.
- The BCRA's report for 1978 (p. 6) marks the April 1979 schedule (4.3% in September, 3.7% in December) with note 3
  on the sentence about public-utility prices: it extends the tariff table, not the exchange-rate table. The first
  draft misread it as a devaluation path; the independent reviewer caught it on the page image.
- The BCRA's report for 1981 (p. 3) gives two reasons why the growth of money demand slowed (prices rose more
  slowly, and the schedule was expected to be abandoned) and says domestic credit offset the external contraction.
- Solow's grades (B, occasionally B minus) and “suicide” are his; the chapter marks its own summary of his view.

## 4. Left out

- Barro's regressions: only through B. M. Friedman's discussion at the conference.
- Lucas (1972) derivation, Sargent's “The Ends of Four Big Inflations” (named for Ch 52), the Volcker
  disinflation (Ch 49).
- Argentina after 1981: the debt is handed to Ch 51.
