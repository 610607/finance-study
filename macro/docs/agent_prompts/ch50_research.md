# Chapter 50 (`ch:budget`): the editor's research record (2026-12-13)

Chapter 50 was written by the editor in the same project thread as Chapter 49, started while Chapter 49 was in
review (the author, 2026-12-13: “审稿同时开始下一章”“在同一个thread”“之后都这样错开做”), so this file records the
research after the fact, as for Chapters 48 and 49. Documents were downloaded by shell with the User-Agent
"Mozilla/5.0 (X11; Linux x86_64) finance-study quotation check" into the session's scratchpad, each in its own
directory, and read with poppler tools; scans whose text layer garbles symbols or runs words together were rendered
with pdftoppm (110–170 dpi) and read on the images. Nothing downloaded is committed. The SHA-256 of every document is
in `data/snapshots/budget_facts.json` (`sources`), `budget_us_1946_1985.json` and `budget_italy_1969_1998.json`;
`data/fetch/budget50.py` fetches them again, compares and runs the check.

## 1. Sources and how each was read

| key | what | read how |
|---|---|---|
| bdi1981 | Banca d'Italia, *Considerazioni finali* on 1980 (Rome, 30 May 1981), with the web page of the Relazione annuale and the Bank's copyright page | the Bank's typeset PDF, text layer; printed page = PDF page; the copyright page allows partial quotation in quotation marks with the source |
| signorini2025 | Signorini, “L'autonomia della Banca d'Italia fra politica ed economia”, Florence, 24 November 2025 | text layer; Andreatta's letter of 12 February 1981, Ciampi's reply of 6 March, the lecture of 18 February, Salvemini (2009) on the interregnum, Spadolini's speech of 1993 and the joint note of 19 July are all read through this speech (its notes give the archive references) |
| bfp2011 | Balassone, Francese and Pace, Quaderni di Storia Economica 11 (2011) | text layer; printed page = PDF page − 1; Italy's deficits by decade, the debt peak of about 122% in 1994, the reading of the consolidation of the 1990s (with the 2002 paper it cites) |
| sw1981 | Sargent and Wallace, “Some Unpleasant Monetarist Arithmetic”, FRB Minneapolis *Quarterly Review* 5(3), 1981 | scan with a text layer for the prose and the tables (printed = PDF − 2); equations (4) and (10), the parameters and the two policies read on page images (`sw1981img_50`); the site refused a later visit (403), so Darby's and Miller and Sargent's replies in the same review were not obtained |
| ricardo1888 | Ricardo, “Funding System”, in McCulloch's *Works* (1888), Internet Archive scan | the djvu text layer, checked against the images of pp. 538–540; the layer reads the pound sign l. as “/.”, kept as printed |
| barro1974 | Barro, “Are Government Bonds Net Wealth?”, *JPE* 1974 | a JSTOR download on a Berkeley course page, used only to check; the layer runs words together, so the quotations were read on page images (`barro1974img_50`) and also found in the layer with spaces removed |
| modigliani1985 | Modigliani's Nobel lecture (1985), NobelPrize.org | text layer; printed = PDF + 149 |
| hansard1980 | Howe's Budget statement of 26 March 1980, “The Fiscal Stance” (historic Hansard) | web page |
| erp1984 | *Economic Report of the President* 1984 (FRASER scan) | text layer; printed = PDF − 4; Feldstein's council on deficits and crowding out |
| erp2000d | ERP 2000, Tables B-76, B-77 and B-78 (GovInfo) | the data of `budget_us_1946_1985`; the fetch script asserts the table titles and row widths |
| ameco50 | AMECO (European Commission): Italy's general government debt, GDP, long-term rate, net lending and interest | the data of `budget_italy_1969_1998`; the page and the Commission's legal notice as rows |
| loc50, loc48 | LC Name Authority File (Ciampi, Andreatta, Spadolini, Feldstein, Barro; Sargent and Wallace from Ch 48) | JSON |

## 2. Decisions taken while writing

- **Notation.** `eq:budget-dynamics` divides by next year's GDP so that the stabilising surplus is
  $s^{*}=\frac{r-g}{1+g}b$; Chapter 13's `eq:silver-debt` is the same equation with revenue as the denominator (kept
  by the author, 2026-10). The ERP's ratio is year-end debt over the same year's GDP, so `ex:budget-us` writes the
  decomposition in that timing and puts what is left (the gap between net interest and the interest on debt held by
  the public, and other items) in $e_t$; the check asserts that $e_t=0$ when the accounting is exact.
- **Sargent and Wallace solved, not quoted.** `ex:budget-sw` solves their example with `scipy.optimize.fsolve`
  (their demand function, the parameters on the page images). Inflation and debt agree with their table within one unit of
  the last digit; real balances disagree in two cells (tight m(1) printed 0.1202, should be 0.1448; loose m(7) 0.1641, should
  be 0.1645), and their “1.04%” for the price level of period 1 is 1.42% on the replication. A search from random
  starts finds a second solution for each policy; the 史料说明 says so, and the text says the tight policy has a
  second equilibrium with lower early inflation.
- **Italy's figures.** AMECO for the figure and the example (116.6% in 1994, peak 119.1% in 1995); Signorini (over
  120%) and Balassone et al. (nearly 122%) use the Bank's reconstructed series; the three are given side by side.
  AMECO's deficit and interest for Italy start in 1995, so the primary deficit of the 1980s has one source
  (Signorini's average of 3.2%).
- **Ricardo.** The essay argues that the three ways of paying are equivalent and then prefers the first; the pitfall
  box says why (taxpayers do not reckon so; paying at once deters wars). The 45 years of his sinking fund are not
  36.7 at 5% compound; the example shows both.

## 3. Readings to keep in mind

- Ciampi's three presuppositions (central-bank autonomy, budget procedure, rules for wage bargaining) are given as
  his; the text only discusses the first two, and says so.
- The 14% overdraft limit is reported as one of the steps of the separation that Spadolini recalled in 1993, through
  Signorini; its legal origin (an earlier law) is not claimed.
- The “other reading” of the 1990s consolidation (falling debt service from growing confidence and lower
  inflation, the risk premium lowered by EMU) is the 2002 paper's through Balassone et al.

## 4. Left out

- Barro (1989) and Bernheim (1989) in the *JEP*, Darby (1984) “Some Pleasant Monetarist Arithmetic”, and Miller and
  Sargent's reply: not obtained. Ricardian equivalence therefore has no empirical test in the chapter.
- The EMS and the reform of the *scala mobile* as alternative explanations of Italy's disinflation; the worldwide
  rise of real rates in the 1980s.
- The fiscal theory of the price level (Ch 75); debt at low rates (Ch 70); hyperinflations (Ch 52); dollar debt
  (Ch 51).
