# Chapter 70 (`ch:stagnation`): the editor's research record (2026-12-17)

Chapter 70 was written by the editor in the same project thread as Chapters 49–69 (the author, 2026-12-13:
“审稿同时开始下一章”“在同一个thread”“之后都这样错开做”; 2026-12-17 00:11 UTC: “继续往下写”, no stop point given),
begun while Chapter 69 was in review. Documents were downloaded by shell with plain curl (no browser user agent), each
into its own directory of the session's scratchpad, and read with poppler tools (PDF), as text with the tags removed
(HTML), with openpyxl (the workbook) or as XML (H.15); nothing downloaded is committed. The SHA-256 of every document is
in `data/snapshots/stagnation_facts.json` (`sources`) and in the `documents` of the four data snapshots;
`data/fetch/stagnation70.py` fetches them again (or reads the cache with `--offline`), compares, finds each quotation on
its page, rebuilds the data snapshots (with `--write`; otherwise compares) and runs the check.

## 1. Sources and how each was read

| key | what | read how |
|---|---|---|
| summers14_70 | Summers, “U.S. Economic Prospects: Secular Stagnation, Hysteresis, and the Zero Lower Bound”, Business Economics 49 (2), 2014 (NABE keynote, 24 February 2014) | PDF on his own site; printed page = PDF page + 64; a figure breaks the sentence on capital goods, so row su_r4 stops at “the relative price”; Figure 12's numbers read from its text layer and recomputed, not reproduced; his thanks and biographical footnote not quoted |
| bern15a_70, bern15b_70, summ15_70 | Bernanke's blog posts of 31 March and 1 April 2015 (parts 2 and 3) and Summers's reply of 1 April 2015 | Brookings pages as text; the contact block not quoted |
| rstar_70, nyfedtou_70 | The New York Fed's r-star page and its Terms of Use | HTML as text; the page drops its first letter into a decorated capital, so row ny_models begins with “Laubach-Williams”; the contact e-mail not quoted |
| hlwdata_70 | The New York Fed's workbook of current HLW estimates (December 2026; last data point 2026Q3, one-sided) | openpyxl; the title row, the one-sided note, the group headers and the separating columns are checked before the numbers are read (`stagnation_hlw`, `stagnation_hlwpar`) |
| lw01_70 | Laubach and Williams, FEDS 2001-56 (November 2001) | Board PDF; PDF pages; the New York Fed's page lists it as the working-paper version of the 2003 article (not obtained) |
| hlw16_70 | Holston, Laubach and Williams, FRBSF Working Paper 2016-11 | PDF; PDF pages; the authors' e-mails not quoted |
| hlw23_70 | Holston, Laubach and Williams, New York Fed Staff Report 1063 (June 2023) | PDF; PDF pages; the authors' e-mails not quoted |
| rs19_70, rs19page_70 | Rachel and Summers, BPEA Spring 2019, with Eggertsson's and Krishnamurthy's comments and the general discussion; its Brookings page | PDF (PDF pages); the discussion is the journal's summary (“讨论纪要里，X 说”); the Conflict of Interest Disclosure not quoted |
| blanchard19_70 | Blanchard, “Public Debt and Low Interest Rates”, PIIE Working Paper 19-4 (February 2019) | PDF; PDF pages; the Author's Note not quoted at all; the PIIE address and phone not copied |
| reis21_70 | Reis, “The constraint on public debt when r < g but g < m”, BIS Working Papers No 939 (May 2021) | PDF; PDF pages; the BIS notice allows brief excerpts and translation with the source stated (row re_license); the author's e-mail and thanks not quoted |

Data: `stagnation_hlw` (r*, trend growth and z for the United States, Canada and the euro area, 1961Q1–2026Q3) and
`stagnation_hlwpar` (samples, c and the standard errors) from the workbook; `stagnation_us`, the Federal Reserve Board's
H.15 (the whole release as one zip, H15_data.xml; the 1-year and 10-year constant-maturity yields from April 1953 and
the 10-year inflation-indexed yield from January 2003 to November 2026, monthly averages; the XML header's contact
e-mail never copied); `stagnation_japan`, Japan's nominal GDP (UVGD) and debt ratio (UDGG) from Chapter 50's AMECO
archive. Reused: `bea_nipa_annual` (US nominal GDP, A191RC), `mof_jgb_curves` (Japan's 10-year yield; month-ends only
before 2013); Germany's yields are Chapter 69's sentence, checked against its text. Rows of other snapshots reused: budget_facts (the AMECO
licence), latamdebt_facts (the Board's public-domain notice), labor_facts (loc_summers, loc_blanchard),
depressionus_facts (loc_bernanke).

## 2. Decisions

- **Order**: the opening is Summers's keynote and its three propositions, then H.15's 10-year yield and Chapters 25,
  50 and 69 for the question; the world (the recovery, the bubble, Japan, Hansen and Keynes); the neutral rate
  (`eq:stagnation-rstar`, `ex:stagnation-rstar`, compare box HLW against Rachel–Summers, `fig:stag_rstar`); why it
  fell (Summers's six reasons, `ex:stagnation-tax`, Rachel–Summers, the savings glut and safe assets with two compare
  boxes, the zero lower bound and hysteresis); $r$ against $g$ (Blanchard, `ex:stagnation-rollover`, the rollover
  history, compare box, case box Japan, `fig:stag_rg`); after rates rose; two debates; 史料说明; legacy; the ending
  hands Chapter 71 its question through Summers's third reason.
- **Symbols**: the workbook's trend growth g is written γ, since g is nominal growth in Chapter 50's debt dynamics;
  STYLE allows r^{*} and s^{*} in this chapter.
- **The band**: ±1.645 final standard errors (a normal approximation) is the book's own setting, said in the text.
- **Blanchard's means**: he started in 1950 with annual data of his own; the book recomputes 1954–2025 from H.15 and
  BEA. The means differ by up to a few tenths; his count of decades with the rate below growth is the same.
- **Rollover**: a debt of 100 with no primary balance at the year's mean 10-year rate, divided by nominal growth (the
  book's setting); Blanchard used after-tax rates, said in the text.
- **Japan**: the annual yield is the mean of MOF's month-end values (month-ends only before 2013); 1992–2012 (19 of 21
  years above nominal growth) and 2013–2025 (12 of 13 below).
- **Debates**: whether low rates are secular stagnation (Summers 2015 against Bernanke 2015) and whether debt has a cost
  when $r<g$ (Blanchard 2019 against Reis 2021). Each reply is from its own source.
- **Persons**: Summers, Bernanke and Blanchard keep earlier chapters' forms (the Library of Congress); Hansen, Keynes,
  Wicksell, Domar and Samuelson keep theirs; Rachel, Laubach, Williams, Holston, Krishnamurthy, Eggertsson and Reis
  without dates.
- **Readability**: narrative values rounded to one decimal (dec2 from 6.2 to 0.4 per thousand); the examples keep the
  workbook's precision.

## 3. Not obtained

Laubach and Williams's published article of 2003, Summers's IMF speech that Bernanke names as the first statement,
Caballero, Farhi and Gourinchas on safe assets (the plan's candidate; the safe-asset view is cited from Krishnamurthy's
comment) and Sheiner 2018 (only as Blanchard reports it). The 史料说明 says so.

## 4. Sites not tried or refused

NBER, FRED, ALFRED, the IMF and the other hosts refused in earlier chapters were not tried, and no mirror was used. No
site was bypassed. Rows are asserted to hold no '@'.
