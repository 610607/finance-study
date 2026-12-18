# Chapter 80 (`ch:evidence`): the editor's research record (2026-12-18)

Chapter 80 is the eighth chapter of Part 10. It was written by the editor in the same project thread as Chapters 49–79
(the author, 2026-12-13: “审稿同时开始下一章”“在同一个thread”“之后都这样错开做”; 2026-12-17 00:11 UTC: “继续往下写”,
no stop point given), begun while Chapter 79 was in review. Documents were downloaded by shell with plain curl (no
browser user agent), each into its own directory of the session's scratchpad, and read with poppler tools (PDF) or as
text with the tags removed (HTML); nothing downloaded is committed. The SHA-256 of every document is in
`data/snapshots/evidence80_facts.json` (`sources`) and `evidence80_unemp.json` (`documents`); `data/fetch/evidence80.py`
fetches them again (or reads the cache with `--offline`), compares, finds each quotation of a PDF on its page (the
scan's once spaces and hyphens are removed), runs `verify_web_quotes.py`, rebuilds the unemployment snapshot and runs
the check.

## 1. Sources and how each was read

| key | what | read how |
|---|---|---|
| nobel11pr_80 | the Royal Swedish Academy of Sciences' press release of 10 October 2011 on Sargent's and Sims's prize | NobelPrize.org page; the contacts and the laureates' birthplaces and universities not copied (only Sargent's year of birth, which the LoC record of Chapter 48 also gives) |
| simslec_80 | Sims, “Statistical Modeling of Monetary Policy and Its Effects”, Prize Lecture, 8 December 2011 | NobelPrize.org PDF; printed page = PDF page |
| adv2011_80 | the Academy's scientific background of 2011, “Empirical Macroeconomics” | the copy Chapter 54 read (`nobel2011adv`); printed page = PDF page − 2; only page 9 (Sargent's “The Ends of Four Big Inflations”) is new |
| rr89_80 | Romer and Romer, “Does Monetary Policy Matter? A New Test in the Spirit of Friedman and Schwartz”, NBER Macroeconomics Annual 1989, pp. 121–170 | the reprint on Christina Romer's page at eml.berkeley.edu (not the NBER, which is never fetched); a scan whose text layer runs words together, so the format is `image`; printed page = PDF page + 120; acknowledgements not copied |
| rr04_80 | Romer and Romer, “A New Measure of Monetary Shocks: Derivation and Implications”, AER 94(4), September 2004, pp. 1055–1084 | the journal's pages on David Romer's page at eml.berkeley.edu; printed page = PDF page + 1054; the authors' e-mails not copied |
| ramey16_80 | Ramey, “Macroeconomic Shocks and Their Propagation”, Handbook of Macroeconomics vol. 2A (2016), pp. 71–162 | the corrected published chapter on Ramey's page at econweb.ucsd.edu; printed page = PDF page + 70; acknowledgements not copied |
| ns18_80 | Nakamura and Steinsson, “Identification in Macroeconomics”, slides, February 2018 | Nakamura's page at eml.berkeley.edu; 65 slides on 70 PDF pages (a slide built up over several pages appears more than once): cited by slide and PDF page; the affiliation line not copied |
| nobel21_80 | the Committee's scientific background of 2021, “Answering Causal Questions Using Observational Data” | NobelPrize.org PDF; the cover and the pages of figures unnumbered (PDF 3, 8, 10, 17, 30 are printed 1, 6, 8, 15, 28); the Academy's address not copied |
| rt17_80 | Reifschneider and Tulip, “Gauging the Uncertainty of the Economic Outlook Using Historical Forecasting Errors: The Federal Reserve's Approach”, FEDS 2017-020 | federalreserve.gov PDF; two pages unnumbered, then printed page = PDF page − 2; the authors' e-mails (PDF p. 2) not copied; public domain |
| sep26_80 | the Summary of Economic Projections of 9 December 2026, accessible version | federalreserve.gov page; public domain |
| erpb33_80 | Economic Report of the President, February 2000, Table B-33 (Civilian population and labor force, 1929–99) | GovInfo's PDF of the table; the last column; 1947 is printed twice (14 and over, then 16 and over), the snapshot takes the 16-and-over row; the monthly rows of 1998–1999 left out |

Not obtained: Nakamura and Steinsson's paper in the Journal of Economic Perspectives (2018); two candidate URLs returned
404, and aeaweb.org and the NBER are not fetched. The slides of February 2018 are used and the
史料说明 says so. FRED is not used (the unemployment rate is the ERP's).

## 2. Decisions

- **Order**: the press release of 10 October 2011 and Sims's lecture of 8 December 2011 open the chapter (the lecture's
  “replaced rather than resolved” and “a climb to higher ground” lead to the question). Then the world (Tinbergen after
  Chapter 38, Keynes, Haavelmo, the large models; Friedman and Schwartz after Chapter 28, Tobin, Sims 1972; Sims's
  verdict on monetarism leaves a question); correlation and causation (the 2021 background, Nakamura and Steinsson,
  the book's model and its bias, `ex:evidence-ols`, `fig:ev_sim`; Romer and Romer's and Ramey's statements of the
  same point; Black and Sims 1989 answer the question of the first section); VARs; narrative identification
  (`fig:ev_romer`); natural experiments and regions; the compare and case boxes; calibration, estimation and
  forecasting; the practice section; two debates; 史料说明; legacy; the ending hands Chapter 81 its question.
- **Model**: $y=-bi+u$, $i=au+e$ with $u$ and $e$ independent: the book's setting, the textbook omitted-variable
  bias of a regression on an endogenous regressor. The closed form of the slope, its limit without surprises and the
  bias peak at $a=\sigma_e/\sigma_u$ are the book's derivation; the check compares them with SciPy's `stats.linregress`
  on 400,000 draws (NumPy's `random.default_rng`) and finds the peak with `optimize.minimize_scalar`. The example's
  numbers ($b=0.5$, $\sigma_u=\sigma_e=1$) are teaching inputs; the figure draws 400 observations with seed 80.
- **The figure of Romer and Romer**: their six dates over the annual unemployment rate of the ERP (the book's own
  figure, not a figure of theirs). The text says that the figure alone cannot separate the tightenings from other
  causes; the check asserts that after each date one of the next three years has a higher rate than the date's year.
- **Debates**: monetary surprises as the main source (Romer and Romer 1989 against Sims's lecture and Ramey 2016;
  Romer and Romer's 2004 replies and their own admission of 1989 come before Ramey's chapter and the lecture's summary,
  so 已经; Sims's and Ramey's further points are 在同一次演讲里也说 and 在同一章里也说); the Lucas critique (Lucas 1976
  after Chapter 48 against Sims's lecture; Lucas's reply on the early part of the inflation is in his paper, so 已经;
  the Academy's statement of Sargent's method is the other side's evidence; Sims's concession 在同一次演讲里也说). Both
  end “至今没有定论。”. The two sides of the first debate measure different things (unemployment's variation against
  the variance of forecast errors); the text says so.
- **Hedges**: 31 hedges of the sources (几乎肯定, 可能, 看来, 大致, 约, 也许 and the like) are kept in the Chinese and
  asserted by the check in every sentence that tells the finding.
- **Second-hand findings**: Card and Krueger after the 2021 background; CEE and Smets and Wouters, Mehra, Haavelmo,
  Tinbergen, Keynes and Sims's own earlier papers after the lecture; Barro and Redlick, Blanchard and Perotti and
  Hoover and Perez after the slides; Cochrane after Ramey. Each is told as the citing document's report (按 Sims, 按他们
  的讲稿) and listed in the 史料说明.
- **Persons**: Sargent, Tinbergen, Keynes, Friedman, Schwartz, Tobin, Lucas, Blanchard, Kydland and Prescott in their
  earlier chapters' forms with dates; Sims, Romer, Ramey, Nakamura, Steinsson, Reifschneider and Tulip in Latin script
  without dates.
