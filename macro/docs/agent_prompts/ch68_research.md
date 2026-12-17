# Chapter 68 (`ch:multipliers`): the editor's research record (2026-12-17)

Chapter 68 was written by the editor in the same project thread as Chapters 49–67 (the author, 2026-12-13:
“审稿同时开始下一章”“在同一个thread”“之后都这样错开做”; 2026-12-17 00:11 UTC: “继续往下写”, no stop point given),
begun while Chapter 67 was in review. Documents were downloaded by shell with plain curl (no browser user agent), each
into its own directory of the session's scratchpad, and read with poppler tools (PDF), as text with the tags removed
(HTML), as JSON strings, or with pandas (Stata); nothing downloaded is committed. The SHA-256 of every document is in
`data/snapshots/multipliers_facts.json` (`sources`), `data/snapshots/multipliers_hap.json` and
`data/snapshots/multipliers_ameco.json` (`documents`); `data/fetch/multipliers68.py` fetches them again (or reads the
cache with `--offline`), compares, finds each quotation on its page, rebuilds the two data snapshots (with `--write`;
otherwise compares) and runs the check.

## 1. Sources and how each was read

| key | what | read how |
|---|---|---|
| cer_68 | Christiano, Eichenbaum and Rebelo, “When Is the Government Spending Multiplier Large?”, December 2010 | PDF on Rebelo's Kellogg page; printed page = PDF page − 1; the fonts' private-use glyphs mapped back by the page image (U+F014 is κ in one font and ≤ in another, so it maps to nothing and is read by eye) |
| rr10_68 | Reinhart and Rogoff, “Growth in a Time of Debt”, AER P&P 100(2), May 2010 | PDF in Harvard's DASH; printed page = PDF page + 571; the footnote with the authors' addresses not quoted |
| rrerr_68, rrpage_68 | Reinhart and Rogoff's errata of 5 May 2013 and Reinhart's page “Debt and growth” (responses of 26 and 30 April 2013) | PDF (printed = PDF page) and web page on carmenreinhart.com; the errata's thanks line and the page's characterizations of the critics not quoted |
| hap13_68, haptech_68 | Herndon, Ash and Pollin, PERI WP322 (April 2013), and Ash and Pollin's technical critique (29 April 2013) | PDFs on peri.umass.edu; printed page = PDF page − 1 for both; the first page's e-mail and thanks not quoted |
| hapdata_68 | Herndon, Ash and Pollin's published data and code (BSD 2-clause) | zip; only RR-processed.dta is read, with pandas; the R code is never run; the licence quoted from the first three lines of RR.R |
| ds12_68 | DeLong and Summers, “Fiscal Policy in a Depressed Economy”, BPEA Spring 2012, with the comments and the general discussion (Ramey, Hall, Feldstein, Summers) | Brookings PDF; printed page = PDF page + 232; the acknowledgments not quoted |
| ec10_68, ecp460_68 | The European Commission's “The Economic Adjustment Programme for Greece” (Occasional Paper 61, May 2010) and Boussard, de Castro and Salto, Economic Papers 460 (2012) | PDFs on ec.europa.eu; the programme cited by PDF page, Economic Papers 460 printed page = PDF page − 2; the authors' e-mail lines not quoted |
| aa10_68 | Alesina and Ardagna, “Large Changes in Fiscal Policy: Taxes versus Spending”, Tax Policy and the Economy 24 (2010) | PDF in Harvard's DASH; printed page = PDF page + 33; the JSTOR download line not quoted |
| jt13_68 | Jordà and Taylor, “The Time for Austerity”, FRBSF Working Paper 2013-25 | PDF on frbsf.org; printed page = PDF page − 2; the first page's thanks and addresses not quoted |
| romer10_68 | Romer and Romer, “The Macroeconomic Effects of Tax Changes”, AER June 2010 | PDF on eml.berkeley.edu; printed page = PDF page + 762; the thanks footnote not quoted |
| erp14_68 | Economic Report of the President 2014, chapter 3 (the Recovery Act five years later) | govinfo PDF; printed page = PDF page + 90; public domain (17 U.S.C. § 105) |
| obr12_68, obr13_68, obr17_68, obr26_68 | The OBR's forecast evaluation reports of October 2012, 2013 and 2017 and June 2026 | PDFs (obr.uk; 2026 on GOV.UK); cited by PDF page; Open Government Licence; the contact lines not quoted |
| loc_reinhart68 | The Library of Congress's authority record “Reinhart, Carmen M.” (no92022371) | MADS/RDF JSON; no dates in the record |

Data: `multipliers_hap`, the 1,175 country-years of RR-processed.dta with both the debt ratio and growth (20
advanced economies, 1946–2009), and `multipliers_ameco`, Greece's real GDP (AMECO6 OVGD), gross debt (AMECO18 UDGG)
and unemployment (AMECO1 ZUTN), 2000–2025, from Chapter 50's AMECO archive (its files dated 24 November 2026). Rows of
other snapshots reused: credibility_facts (loc_rogoff), labor_facts (loc_summers, loc_blanchard), budget_facts
(Feldstein's records and the AMECO licence), consumption_facts (loc_hall), generaltheory_facts (bnf_kahn).

## 2. Decisions

- **Order**: the opening is Greece's programme of 2 May 2010 against its outcome, with Reinhart and Rogoff's paper of
  the same month and its critique of 2013 (the question follows from both); the world (the Recovery Act, Kahn, the
  rebates of 2008, the turn of 2010); what the multiplier is; the zero lower bound (`ex:multipliers-zlb`); the
  arithmetic of the debt ratio (`ex:multipliers-critical`, `fig:mult_zlb`, the self-financing arithmetic); the 90%
  threshold (the replication); how multipliers are estimated (two compare boxes); after 2010 (the UK, the US, the case
  box Greece 2010–2014); two debates; 史料说明; legacy; the ending hands Chapter 69 its question.
- **The model**: the multiplier is computed from Christiano, Eichenbaum and Rebelo's equation (3.8) with their
  baseline parameters; κ is their rounded 0.03 (the exact κ = (1−θ)(1−βθ)/θ = 0.0280 gives 3.05, not their 3.7, so the
  rounded value is the one they used); the zero of Δ (p ≈ 0.819) is found with SciPy's brentq. The figure stops at
  p = 0.81, where Δ is still positive.
- **The critical multiplier**: m > 1/(b + ε) is derived from the debt dynamics for a cut of 1% of GDP and matches
  Boussard, de Castro and Salto's equation (12); all 27 rows of their Table 3 are checked to the printed decimal.
- **The replication**: the corrected means and counts of Herndon, Ash and Pollin's Table 3, the 14 country-years
  excluded, the seven countries, the UK's 19 years and New Zealand's 1951 are all computed from RR-processed.dta.
  Reinhart and Rogoff's way gives −0.02 (their table prints 0.0); with New Zealand transcribed as −7.9 it gives −0.06,
  which rounds to the published −0.1. The text says which is computed and which is printed.
- **Two counts of observations**: Reinhart and Rogoff's text says 1,186 annual observations, their figure note 1,180
  (and its four groups sum to 1,180); the 史料说明 says so. 110 − 14 = 96 is asserted.
- **Debates**: whether high debt slows growth (Reinhart and Rogoff's responses and errata against Herndon, Ash and
  Pollin and Ash and Pollin's technical critique) and whether a fiscal expansion in a slump pays for itself (DeLong
  and Summers against Ramey and Feldstein in the discussion, with Summers's answer there). Each reply is from its own
  source; nothing is said for a side that its own text does not say.
- **Persons**: Rogoff, Summers, Blanchard, Feldstein, Hall and Kahn keep the format of Chapters 49, 57, 50, 39 and 32;
  Reinhart and the other cited authors are named without dates (the Library of Congress's record has none, and the
  史料说明 says so).
- **Not obtained**: Blanchard and Leigh's working paper and the IMF's reports (imf.org is not used) are cited as the
  OBR reports them; Ramey (2011), Nakamura and Steinsson, and Auerbach and Gorodnichenko as DeLong and Summers report
  them; the 史料说明 says so.

## 3. Sites not tried

NBER, FRED, ALFRED, the IMF and the other hosts refused in earlier chapters were not tried, and no mirror was used.
No site was bypassed. Rows are asserted to hold no '@'.
