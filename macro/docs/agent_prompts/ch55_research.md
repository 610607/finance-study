# Chapter 55 (`ch:consensus`): the editor's research record (2026-12-14)

Chapter 55 was written by the editor in the same project thread as Chapters 49–54 and begun while Chapter 54 was in
review (the author, 2026-12-13: “审稿同时开始下一章”“在同一个thread”“之后都这样错开做”; 2026-12-14: “继续往下写”, then
“到55章结束就停”: this is the last chapter before the stop). Documents were downloaded by shell, each into its own
directory of the session's scratchpad, and read with poppler tools (PDF), as page images where the text layer fails, or
as HTML or JSON; nothing downloaded is committed. The SHA-256 of every document is in
`data/snapshots/consensus_facts.json` (`sources`) and in `consensus_us.json` and `consensus_wdi.json` (`documents`);
`data/fetch/consensus55.py` fetches them again, compares, finds each quotation on its page, rebuilds the two data files
and runs the check.

## 1. Sources and how each was read

| key | what | read how |
|---|---|---|
| taylor1993_55 | Taylor, “Discretion versus Policy Rules in Practice”, *Carnegie-Rochester Conference Series on Public Policy* 39 (1993) (his Stanford page) | a scan with a text layer; printed page = PDF page + 194 |
| woodford2001_55, woodford2001img_55 | Woodford, “The Taylor Rule and Optimal Monetary Policy”, manuscript of January 2001 (his Columbia page; published *AER* 91(2), 2001, pp. 232–237) | text layer, cited by PDF page; inequality (2.5) typed from the page image of PDF p. 4 (the text layer drops its symbols), a separate source key of format `image` for the same file |
| cgg1999_55 | Clarida, Galí and Gertler, “The Science of Monetary Policy: A New Keynesian Perspective”, April 1999 version (UPF Economics Working Paper 356; *JEL* 37(4), 1999) | the fonts map every character three code points up: decoded with `chr(ord(c) - 3)` for code points 36–126; the text layer drops the ligatures (ff, fi, fl, ffi), so the rows are format `image` and each is found on its page once spaces, hyphens and the letters of the ligatures are removed from both; printed page = PDF page − 1, the title page unnumbered; equations (2.1)–(2.4), (7.3), the parameters of Taylor's rule and Table 1 typed from the page images (six rows) |
| gk1998_55 | Goodfriend and King, “The New Neoclassical Synthesis and the Role of Monetary Policy”, Richmond Fed Working Paper 98-5 (for the *NBER Macroeconomics Annual 1997*) | same font shift and ligatures as cgg1999_55; only the abstract on PDF p. 2 |
| hammond2012_55 | Hammond, “State of the art of inflation targeting”, CCBS Handbook No. 29, Bank of England, February 2012 version | text layer and layout text (Table A); printed page = PDF page − 2; the 27 countries of Table A are found by the fetch script in the first column of the layout text and must equal the list in the row's note |
| mp1997uk_55 | Mishkin and Posen, “Inflation Targeting: Lessons from Four Countries”, Part VI, United Kingdom, FRBNY *Economic Policy Review* 3(3), 1997 | text layer; printed page = PDF page + 70; Chapter 49's bibitem `mp1997`, which gains “第 55 章另用 Part VI” |
| boeqb1997_55 | Rodgers, “Changes at the Bank of England”, *Bank of England Quarterly Bulletin*, August 1997 | text layer; printed page = PDF page + 240 |
| boe1998_55 | Bank of England Act 1998, section 11, on legislation.gov.uk | HTML (the section as it stands today); Open Government Licence |
| fomc2012_55 | Federal Reserve press release of 25 January 2012, the FOMC's statement of longer-run goals | HTML |
| frbsf1997_55 | Spiegel, “British Central Bank Independence and Inflation Expectations”, FRBSF Economic Letter 97-36 | HTML; the page asks for written permission to reprint portions: short phrases only; the contact e-mail at its foot is not quoted |
| orph1998_55 | Orphanides, “Monetary Policy Rules Based on Real-Time Data”, FEDS 1998-03, December 1997 | text layer without the ligatures, checked as cgg1999_55; printed page = PDF page − 1 |
| pc2009_55 | Pérez Caldentey, “Can balance-of-payments constrained economies pursue inflation targeting? A look at the case of Chile”, *Investigación Económica* 68 (número especial), 2009 (SciELO México) | text layer; printed page = PDF page + 102 |
| cr_* | Crossref records of Taylor (1993), Woodford (2001), Clarida, Galí and Gertler (1999), Goodfriend and King (1997) | JSON; titles, volumes and pages of the published versions |
| loc_brown55, loc_greenspan55 | Library of Congress name authority records of Gordon Brown and Alan Greenspan | JSON (MADS/RDF) |
| beaq_55, bearg_55 | the BEA's NipaDataQ.txt and SeriesRegister.txt (the copies of Chapter 53, same SHA-256) | A191RX (table 1.1.6) and A191RD (table 1.1.9), 1983Q1–1992Q4 |
| h15_55 | the Board's H.15 data download (the copy of Chapter 51, same SHA-256) | RIFSPFF_N.M, the monthly federal funds rate |
| wdicpi_55 | WDI API v2, FP.CPI.TOTL.ZG for CAN, CHL, GBR, NZL and SWE, 1985–2007 | JSON |

Rows of other chapters used again (their own scripts check them): `loc_friedman` and `loc_wicksell` of
`naturalrate_facts` (Chapter 44), `loc_sargent` and `loc_wallace` of `ratex_facts` (Chapter 48), `loc_taylor` of
`newkeynesian_facts` (Chapter 54), `loc_volcker`, `loc_volcker_head` and `loc_volcker_obit` of `floating_facts`
(Chapter 46), `bea_pd` of `rbc_facts` (Chapter 53), `frb_public` of `latamdebt_facts` (Chapter 51) and `wdi_license`
of `credibility_facts` (Chapter 49), all now listing 55 in `used_in`. The e-mail addresses printed on the first pages of
Clarida, Galí and Gertler, Hammond, Orphanides and Pérez Caldentey and at the foot of Spiegel's page are quoted by no
row (the fetch script and the check assert that no quotation or note holds an '@').

## 2. Decisions taken while writing

- **The model.** Clarida, Galí and Gertler's (2.1)–(2.4) are copied; their $x$ (gap), $\varphi$, $\lambda$, $g$, $u$,
  $\mu$ and $\rho$ are renamed $y$, $\sigma$, $\phi$, $d$, $\varepsilon$, $\rho_d$ and $\rho_\varepsilon$ (Appendix B;
  said where the equations are copied). The policy rule is the book's Taylor-type rule $i=\gamma_\pi\pi+\gamma_y y$ in
  deviations (本书的设定), with Taylor's coefficients converted to a quarterly model: $\gamma_\pi=1.5$,
  $\gamma_y=0.5/4$ (本书的换算). β = 0.99 and φ = 0.075 are Chapter 54's (the check imports `check_ch54` and asserts
  them); σ = 1 and ρ = 0.5 are the book's.
- **Solved with linearsolve 3.6.3.** The model is linear (`log_linear=False`), no change of usage. To count the
  generalized eigenvalues where linearsolve exits (indeterminacy), the check passes the library's own matrices `a` and
  `b` to `scipy.linalg.eigvals`: at γπ = 0.983 two lie outside the unit circle and linearsolve exits, at 0.984 three,
  and it solves. The closed forms of the deeper box are checked against linearsolve on 200 random draws, the
  determinacy condition (Woodford's (2.5) in the book's symbols) on 240.
- **Taylor's rule on today's data.** Taylor gives the trend's growth (2.2% a year, 1984.1–1992.3); Orphanides (p. 10)
  says his potential output came from log-linear detrending of output over 1984–1992. The book applies that method to
  today's data: a least-squares trend over the same quarters (`numpy.polyfit`, 3.0% a year) gives 3.39% in 1992Q3
  against 3.26%, a correlation of 0.94 over 1987–1992, but on average 0.9 points below the actual rate. Taylor's 2.2%
  carried over to today's data (levelled so the gap averages zero, 本书的设定) gives a correlation of 0.77 and puts
  1992Q3's gap at +2.0% and the rule at 5.10%; Taylor himself (p. 203) says the economy fell below trend in the 1990–91
  recession and the gap had narrowed only slightly since, so the positive gap is an artefact of the old growth rate on
  revised data (本书的解读). Taylor's deviation of 1987 (easing after the crash) shows only as a narrowing gap: the
  actual rate is above both rules in all four quarters of 1987, and the gap shrinks most in 1987Q4. Orphanides used the
  data of January 1993, which the book does not have; said in the 史料说明.
- **Chile's three dates.** Pérez Caldentey's text says January 1991 and his footnote 21 September 1990 (the first target
  range); Hammond's Table A gives September 1999 (formal adoption, his note to Figure 1). The figure marks September
  1990 and September 1999 (史料说明).
- **Hammond's 27.** The handbook's 27 “fully fledged” targeters are the countries of Table A; the check asserts that the
  list has 27 names and no United States, euro area or Switzerland (本书的核对).
- **Names.** Brown and Greenspan from their LoC records (Greenspan's record gives his death on 22 June 2026);
  华莱士 (Neil Wallace, 1939 年生) and the others as in earlier chapters. Literature authors (Goodfriend, King, Clarida,
  Galí, Gertler, Woodford, McCallum, Orphanides, Hammond, Spiegel, Pérez Caldentey, Ball, Sheridan, Hyvonen, Vega,
  Winkelried, Bullard, Mitra) by their original names.

## 3. Sites that refused or were not tried

cbo.gov (403), rbnz.govt.nz (403), econ.nyu.edu (403), bcentral.cl (an Incapsula challenge, counted as a refusal) and
bis.org/review/r051025b.pdf (an HTML challenge); and those refused in earlier chapters (minneapolisfed.org,
sciencedirect.com, journals.uchicago.edu, academic.oup.com, scholar.harvard.edu, web.archive.org, johnbtaylor.com,
klenow.com, fhayashi.fc2web.com, CEPAL, imf.org). NBER, aeaweb (JEP) and FRED/ALFRED were not tried under earlier rules.
None was retried or bypassed, and no mirror of a refusing site was used. Woodford (2003), Galí (2015), Svensson's and
Ball's papers, Ball and Sheridan (2003), Hyvonen (2004), Vega and Winkelried (2005) and Bullard and Mitra are reported
only through the authors who cite them.
