# Chapter 69 (`ch:eurocrisis`): the editor's research record (2026-12-17)

Chapter 69 was written by the editor in the same project thread as Chapters 49–68 (the author, 2026-12-13:
“审稿同时开始下一章”“在同一个thread”“之后都这样错开做”; 2026-12-17 00:11 UTC: “继续往下写”, no stop point given),
begun while Chapter 68 was in review. Documents were downloaded by shell with plain curl (no browser user agent), each
into its own directory of the session's scratchpad, and read with poppler tools (PDF), as text with the tags removed
(HTML) or as JSON strings; nothing downloaded is committed. The SHA-256 of every document is in
`data/snapshots/eurocrisis_facts.json` (`sources`), `data/snapshots/eurocrisis_yields.json` and
`data/snapshots/eurocrisis_ameco.json` (`documents`); `data/fetch/eurocrisis69.py` fetches them again (or reads the
cache with `--offline`), compares, finds each quotation on its page, rebuilds the two data snapshots (with `--write`;
otherwise compares) and runs the check.

## 1. Sources and how each was read

| key | what | read how |
|---|---|---|
| draghi12_69 | Draghi, speech at the Global Investment Conference, London, 26 July 2012 | ECB page as text; the text layer runs place and date together (“London26 July 2012”), read as London, 26 July (said in the 史料说明) |
| smp10_69, ecb110807_69, omt12_69, pc120906_69 | The ECB's press releases on the SMP (10 May 2010), the President's statement of 7 August 2011, OMT's technical features (6 September 2012) and the press conference of 6 September 2012 | ECB pages as text; the contact blocks not quoted |
| sham12_69 | Shambaugh, “The Euro's Three Crises”, BPEA Spring 2012, with Reis's and Rey's comments and the general discussion | Brookings PDF; printed page = PDF page + 156; the discussion is the journal's summary, not a transcript (said in the 史料说明) |
| ecp497_69 | Lane, “Capital Flows in the Euro Area”, Economic Papers 497 (April 2013) | Commission PDF; printed page = PDF page − 3; PDF pp. 3–4 (contact and acknowledgements) not quoted |
| esgr10_69 | The Commission's report on Greek government deficit and debt statistics, COM(2010) 1 (8 January 2010) | PDF on Eurostat's site; PDF pages |
| ec76_69, ec79_69, ec94_69, ec118_69 | The Commission's Occasional Papers 76 (Ireland), 79 (Portugal), 94 (Greece's second programme) and 118 (Spain's financial sector) | PDFs on ec.europa.eu; PDF pages; the contact lines not quoted |
| cjeu15_69 | The Court of Justice's press release 70/15 on Gauweiler (16 June 2015) | PDF on curia.europa.eu; the press contacts not quoted |
| bverfg14_69, bverfg16_69 | The Federal Constitutional Court's press releases 9/2014 and 34/2016 (English pages) | HTML as text; the court's address and telephone not quoted |
| five15_69, fivepage_69 | The Five Presidents' Report (22 June 2015) and its publication page | PDF (no date inside; the date from the page) |
| esms_69 | Eurostat's metadata of the EMU convergence criterion series (irt_lt_mcby) | HTML as text; the definition of the yield (secondary market, about ten years' residual maturity, before tax) |
| loc_draghi69 | The Library of Congress's record of Draghi (n79048482) | MADS/RDF JSON; “b. 1947” |

Data: `eurocrisis_yields`, Eurostat's irt_lt_mcby_m (JSON-stat 2.0 from the dissemination API on ec.europa.eu), 239
months from January 2007 to November 2026 for Greece, Ireland, Portugal, Spain, Italy and Germany (Greece has no value
for July 2015, when its market was closed), and `eurocrisis_ameco`, the current account (AMECO10 UBCA), the net lending
of general government (AMECO16 UBLG), gross debt (AMECO18 UDGG) and unemployment (AMECO1 ZUTN), 2000–2025, for Greece,
Ireland, Portugal, Spain, Italy, Germany and Japan, from Chapter 50's AMECO archive (AMECO's “NA” is an empty cell).
Japan's 10-year yield of 30 November 2011 is read from Chapter 3's `mof_jgb_curves`. Rows of other snapshots reused:
budget_facts (Feldstein's records and the AMECO licence), labor_facts (loc_blanchard and Eurostat's reuse notice).

## 2. Decisions

- **Order**: the opening is Draghi's speech and Spain's yield that month, then OMT and the fall by December, then
  Chapter 60's design for the question; the world (convergence, capital flowing south, `ex:eurocrisis-sectors`, the
  fiscal story and the sudden stop); five countries (the case box is Ireland); the doom loop (compare box on US states,
  `ex:eurocrisis-debt`); the ECB (compare box on SMP and OMT, `fig:euro_yields`); adjustment without an exchange rate
  (compare box on Japan and Italy, `fig:euro_balances`); repairing the institutions (`ex:eurocrisis-psi`, the Five
  Presidents); two debates; 史料说明; legacy; the ending hands Chapter 70 its question with Germany's yields.
- **Monthly yields**: Eurostat's series are monthly averages, so the text says “按欧盟统计局的月度数据” and never
  gives a day's yield; the compare box says Japan's is the end of November and Italy's the monthly figure.
- **Sector balances**: the private balance is the current account less the government's net lending (Chapter 5's
  `eq:external-sectors`), computed on AMECO; the figure's caption says so.
- **Anglo Irish Bank**: Shambaugh's about 25 billion euros against the Commission staff's 29.3 billion; both quoted,
  the 史料说明 says their dates and scope may differ.
- **EFSF**: Shambaugh writes “European Financial Stabilization Fund”, the Commission “European Financial Stability
  Facility”; the book follows the Commission (said in the 史料说明).
- **Debates**: what the spreads reflect (Draghi's press conference and the ECB as the courts report it, against the
  Bundesbank as the Federal Constitutional Court reports it; the Court of Justice's ruling of 2015 and the
  Constitutional Court's of 2016 as the two answers) and whether competitiveness was the root (Shambaugh and Blanchard
  against Reis and Benjamin Friedman, with Shambaugh's own answer in the paper and the discussion). Each reply is
  from its own source.
- **Persons**: Draghi named with his year of birth (the Library of Congress); Feldstein and Blanchard keep Chapters 50
  and 57's form; Shambaugh, Reis, Rey, Lane and the discussants without dates.

## 3. Not obtained

De Grauwe's papers on the fragility of the euro area (the plan's candidate) and Lane's 2012 article in the Journal of
Economic Perspectives (aeaweb is refused; Lane's view is cited from his 2013 paper); Acharya et al. and Mody and Sandri
only as Shambaugh reports them. The 史料说明 says so.

## 4. Sites not tried or refused

NBER, FRED, ALFRED, the IMF and the other hosts refused in earlier chapters were not tried, and no mirror was used.
Refused while researching this chapter and not retried: data-api.ecb.europa.eu, ceps.eu and cdn.ceps.eu,
consilium.europa.eu, esm.europa.eu, cesifo.org, repec.cepr.org, ojs.tchpc.tcd.ie, gov.ie, two BIS review PDFs, a
Bundesbank topic page and a PIIE working paper. No site was bypassed. Rows are asserted to hold no '@'.
