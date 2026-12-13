# Chapter 49 (`ch:credibility`): the editor's research record (2026-12-13)

Chapter 49 was written by the editor in one project thread, without a separate writer (the author, 2026-12-13:
“继续往后写，开新thread”), so this file records the research after the fact, as for Chapter 48. Downloaded by shell
with the User-Agent "Mozilla/5.0 (X11; Linux x86_64) finance-study quotation check" into the session's scratchpad,
each document in its own directory, read with poppler tools; scans without a text layer, and pages whose text layer
scatters symbols or table columns, rendered with pdftoppm (110–150 dpi) and read on the images. Nothing downloaded
is committed. The SHA-256 of every document is in `data/snapshots/credibility_facts.json` (`sources`),
`credibility_us_1977_1985.json` and `credibility_wdi.json` (`documents`); `data/fetch/credibility49.py` fetches them
again, compares and runs the check.

## 1. Sources and how each was read

| key | what | read how |
|---|---|---|
| pj1979 | Burns, *The Anguish of Central Banking*, Per Jacobsson Lecture, Belgrade, 30 September 1979 | the foundation's scan, no text layer: every quotation and number read on page images (printed = PDF − 8 for the lecture) |
| feds2005 | Lindsey, Orphanides and Rasche, FEDS 2005-02 | text layer; its cover asks that citation be cleared with the authors: short quotations only, as for Ch 45's Fed papers |
| fomctr49 | FOMC transcripts of 6 October and 20 November 1979 | scans with text layers (speaker tags and misreadings kept as printed, named in the notes) |
| fra1977, hh1978 | Public Laws 95-188 and 95-523 in the *Statutes at Large* (GovInfo) | scans with text layers; spaced letters and margin notes kept as printed |
| kp1977 | Kydland and Prescott, *JPE* 1977 | a JSTOR download on a PUC-Rio course page, used only to check; printed pages given |
| bg1983 | Barro and Gordon, *JPE* 1983, reprinted (open access, CC BY 4.0) in *Credit and Capital Markets* 52(4), 2019 | text layer for the prose; equations (1), (3) and (8)–(11) read on page images; the publisher stamps each download with "Generated on", so the hash changes (STAMPED in the fetch script); page numbers are the reprint's |
| rogoff1983 | Rogoff, IFDP 230 (September 1983) | scan without a text layer, page images; the QJE version of 1985 was not obtained. Its title, volume, issue and first page are from Crossref's record of DOI 10.2307/1885679 (row `cr_rogoff`): Debelle and Fischer's references drop “Intermediate” from the title (row `df_ref_rogoff`) |
| df1994 | Debelle and Fischer, Boston Fed Conference Series 38 (1994), with Hall's comment | text layer; Table 1 read on the page image (the layer scrambles its columns); the conference page gives the volume but no date |
| gk2005 | Goodfriend and King, *JME* 2005 | the Richmond Fed's reprint with Elsevier's permission; PDF pages |
| walsh1994 | Walsh, FRBSF Weekly Letter 94-05 | scan with a text layer; Alesina and Summers, Cukierman–Webb–Neyapti and the Bank of Japan through Walsh |
| mp1997 | Mishkin and Posen, FRBNY *Economic Policy Review* 3(3), Part IV (New Zealand) | text layer; Nicholl and Archer (1992) and Lloyd (1992) quoted through them |
| bbk1957 | the Bundesbank's report for 1957 with the Bundesbank Act of 26 July 1957 (Annex 7) | scan with a text layer; German quotations kept as printed, translations the book's |
| bis1985 | BIS, 55th Annual Report (1985) | scan with a text layer |
| nobel2004 | press release of 11 October 2004 and the copyright page | web pages (DATED: the hash changes) |
| wdi49 | WDI API v2, FP.CPI.TOTL.ZG for CHE, DEU, NZL, USA, 1960–1995 | JSON; the licence line from the series metadata; the API names the country “Germany” with no note on the years before 1991, the book writes 联邦德国 |
| erp2000c | ERP 2000, Tables B-3 and B-71 (GovInfo) | text layer; the fetch script asserts the table titles and the row widths for 1977–1985 |
| loc49, gnd49 | LC Name Authority File (ten records), GND (two records) | JSON; lobid.org reset the TLS connection in this session, so the GND files were read from the copies of the research round |

## 2. Decisions taken while writing

- **Notation.** The model is written in the book's notation of Ch 44 (`eq:credibility-phillips` is
  `eq:naturalrate-curve` solved for $u$): Barro and Gordon's $\alpha$ is the book's $1/\alpha$ and their $b/a$ is the
  book's $\chi$. The check script asserts the equivalence on random draws.
- **Rogoff's optimum is computed, not quoted.** IFDP 230 gives the theorem (finite and greater than society's
  weight), not numbers; `ex:credibility-rogoff` uses SciPy's bounded scalar minimisation (`minimize_scalar`,
  bounds 0.01–1000) and the check asserts that the stabilisation term is least at $\chi'=\chi$ and that the loss
  falls in $\chi'$ when $\sigma=0$.
- **The sacrifice ratio.** `ex:credibility-volcker` takes 1980–1984 (to align roughly with Ball's quarterly window
  through Debelle and Fischer), Okun's 3.2 from Ch 44 and a natural rate of 6% (teaching assumption), with Burns's
  5.5% as the variant: 4.0 and 4.9. Ball's own estimate (1.83) is cited through Debelle and Fischer's Table 1.
- **New Zealand.** Mishkin and Posen are the source for the Act, the first PTA (March 1990), the 0–2% band and its
  deferral to 1993, and the breach of 1995; the figure's band starts in 1993. The 480% (1974–1988 inclusive) is
  Nicholl and Archer's through Mishkin and Posen; WDI's mean for 1975–1989 (12.7%) is given beside it, not
  reconciled with it.
- **WDI's Germany.** The text writes 联邦德国 for 1960–1990 and says the series is the World Bank's; the notes say
  that the API gives no territorial note.

## 3. Readings to keep in mind

- Burns's lecture is pessimistic about central banks, but his programme (the ending) starts with the budget: the
  chapter gives the first of its four parts (the budget procedure, a step to a constitutional amendment) and the
  third (binding endorsement of tight money), in his numbering.
- Barro and Gordon's footnote 19 is where the “conservative” idea first appears (principal and agent); the chapter
  credits Rogoff with the analysis and Barro and Gordon with the remark.
- Rogoff says commitment should be measured by incentives, “not … how loudly”; Debelle and Fischer read Rogoff's bank
  as having instrument but not goal independence. Both are attributed.
- Goodfriend and King argue the disinflation was costly *because* it was not credible; Debelle and Fischer cite Ball
  for Germany's higher sacrifice ratio. The debate ends “至今没有定论。”
- Walsh warns that the free-lunch result needs more countries, then reports his own test with the CWN index and a
  larger sample (row `wa_confirm`, added after the review): it confirms Alesina and Summers on growth and its
  volatility. Hall's comment on Debelle and Fischer is named.
- Debelle and Fischer's Table 1 is inconsistent with itself: the US row prints 1980:I–1984:III and 15 quarters
  (19 by the dates), the German row 1981:I–1986:III and 26 (23 by the dates). The 史料说明 says so; Ball (1994)
  was not read, so the periods are given as printed.
- The sacrifice ratio of 4.0 is undiscounted: compare it with Gordon and King's undiscounted 3.0, not the
  discounted 4.3 (the reviewer's correction; the check asserts 3.0 < 4.0 < 4.3).
- The rumours of 2 October 1979 were about the dollar: Lindsey, Orphanides and Rasche say Volcker came back with
  European calls for stern action against the dollar's weakness (row `fd_dollar`, added after the review).

## 4. Left out

- Ball (1994), Alesina and Summers (1993), Cukierman, Webb and Neyapti (1992) and Hall's own papers: not read; cited
  through Debelle and Fischer and Walsh.
- Taylor's rule, the three-equation model and inflation targeting in general (Ch 55); the government budget
  constraint, unpleasant arithmetic and the fiscal theory (Chs 50 and 75); Latin American debt (Ch 51).
