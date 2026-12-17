# Chapter 76 (`ch:hierarchy`): the editor's research record (2026-12-17)

Chapter 76 is the fourth chapter of Part 10. It was written by the editor in the same project thread as Chapters 49–75
(the author, 2026-12-13: “审稿同时开始下一章”“在同一个thread”“之后都这样错开做”; 2026-12-17 00:11 UTC: “继续往下写”,
no stop point given), begun while Chapter 75 was in review. Documents were downloaded by shell with plain curl (no
browser user agent), each into its own directory of the session's scratchpad, and read with poppler tools (PDF), as
text with the tags removed (HTML) or as JSON (the record); nothing downloaded is committed. The SHA-256 of every
document is in `data/snapshots/hierarchy76_facts.json` (`sources`); `data/fetch/hierarchy76.py` fetches them again (or
reads the cache with `--offline`), compares, finds each quotation of a PDF on its page, runs `verify_web_quotes.py`,
checks the two data snapshots against their downloads and runs the check.

## 1. Sources and how each was read

| key | what | read how |
|---|---|---|
| js0226_76 | the leaders' joint statement of 26 February 2022 (SWIFT; the Central Bank of Russia's reserves) | the Biden White House archive page |
| jy0612_76 | the Treasury's release jy0612 of 28 February 2022 (the prohibition, the immobilization, the general licence for energy) | home.treasury.gov page |
| era_76, jy2744_76 | the G7 leaders' statement on the ERA loans (25 October 2024); the Treasury's release jy2744 (10 December 2024, the US's $20 billion) | the White House archive; home.treasury.gov |
| ecrl_76 | the Commission's proposal for the Reparations Loan, COM(2025) (3 December 2025) | commission.europa.eu PDF; cover unnumbered, then printed page = PDF page − 1 |
| euco1218_76 | the European Council's conclusions on Ukraine of 18 December 2025 (the assets stay immobilized; €90 billion for 2026–2027) | the EEAS delegation page (consilium.europa.eu refused); the spokespersons' names not copied |
| fed25_76 | Bertaut, von Beschwitz and Curcuru, “The International Role of the U.S. Dollar – 2025 Edition”, FEDS Notes, 18 July 2025 | federalreserve.gov page; signed, so its readings are the authors'; the acknowledgement and address line not copied |
| fed131031_76, fed200319_76, fed200331_76, fed210728_76 | the Board's releases on the standing swap lines (2013), the temporary lines of 2020, the FIMA repo facility (2020) and the standing facilities (2021) | federalreserve.gov pages; media contacts not copied |
| ire2606_76, ire2506_76 | the ECB's The international role of the euro, June 2026 and June 2025 (Box 1 of 2025 by Brüggen, Habib, Gomis and Vallin) | ecb.europa.eu PDFs; printed page = PDF page − 1; one quotation of 2026 starts after a line break that splits “more than two thirds” |
| bkm19_76, wray19_76 | Bonizzi, Kaltenbrunner and Michell, and Wray, in real-world economics review 89 (2019) | paecon.net PDFs (the paper; the whole issue for Wray); printed page = PDF page + 45 for the paper, PDF page for the issue; the acknowledgement footnote not copied |
| pan25_76, panbio_76 | 潘功胜's speech at the Lujiazui Forum of 18 June 2025; the PBoC's page of its leaders (birth year) | pbc.gov.cn pages; Chinese: only a few words quoted, the rest paraphrased |
| rmb26_76 | the PBoC's 2026 RMB Internationalization Report | pbc.gov.cn PDF; summary on PDF pages 2–4 printed 1–3, then printed page = PDF page − 6; the cnfin.com mirror not used |
| grg10_76 | Gourinchas, Rey and Govillot, “Exorbitant Privilege and Exorbitant Duty”, IMES DP 2010-E-20 (the PDF Chapter 36 cites) | imes.boj.or.jp PDF; abstract page unnumbered (PDF p. 3), then printed page = PDF page − 3; p. 1 forbids reprinting, so the text paraphrases only; title-page e-mail, address and grant acknowledgement not copied |
| bce00_76, dol10_76 | the Banco Central del Ecuador's Memoria Anual 2000 (first part) and its ten-year review of dollarization (2010) | contenido.bce.fin.ec PDFs; printed page = PDF page + 31 and PDF page − 1; Spanish, translated by the book |
| bceaoref_76, bceaohist_76 | the BCEAO's release on the reform of the CFA franc (21 December 2019) and its undated history of the CFA franc (the parities of 1945–1999) | bceao.int pages; French, translated by the book |
| ecbcr25_76, ecbbg_76 | the ECB's Convergence Report of June 2025 (Bulgaria's currency board) and its release of 1 January 2026 | ecb.europa.eu PDF (printed page = PDF page − 1) and page; the media contact not copied |
| beaq2_76, beahist_76 | the BEA's release on the international transactions and position, 2026 Q2 (24 September 2026), and its table of historical comparisons | bea.gov PDFs; the release as it prints (“Page N of 6”), the table one unnumbered page |
| loc_mahuad76 | the Library of Congress authority record of Jamil Mahuad | id.loc.gov JSON; no dates in the heading, birth date from the source note, matched by his presidency |

Data: `hierarchy76_fx` (the BIS data portal, WS_DER_OTC_TOV, the triennial surveys' daily turnover by currency, total
and USD, EUR, JPY, GBP, CNY, RUB, 2001–2025; a share is the currency's turnover over the total, and the shares add up
to 200%), `hierarchy76_custody` (the Board's H.4.1 as one zip, RESH4FG_N.WW and RESH4F_N.WW, the Wednesdays from
4 July 2007 to 9 December 2026; the zip is Chapter 64's download, the same SHA-256). FRED and ALFRED are not used.

Other chapters' sentences (Ch 1 Reinhart and Rogoff's 64 countries; Ch 4 the hierarchy within a country; Ch 5 reserve
assets, Sri Lanka's swap, original sin, the primary income and its deficit of 2025, the SDR; Ch 7 Xenophon; Ch 9 coin
valued by its metal; Ch 13 the Ming's silver; Ch 14 the West African pound; Ch 17 the Qing taxpayers; Ch 23 Knapp;
Ch 24 Keynes; Ch 36 Giscard d'Estaing's phrase; Ch 37 the criteria of optimum currency areas; Ch 60 the euro's
conversion rates; Ch 61 Australia and Hong Kong; Ch 63 MMT; Ch 64 the swap lines and Iceland; Ch 69 the money a debt is
paid in; Ch 75 the question) are checked against their text.

## 2. Decisions

- **Order**: the opening on 26–28 February 2022 (the joint statement, the Treasury's prohibition, the Council's
  decision, €210 billion) ends, after Chapter 5's definition of reserves and Sri Lanka, with the question; the world
  (the Fed note, the BIS surveys and `fig:hi_fx`, gold, foreign holdings and `fig:hi_custody`); the hierarchy (earlier
  chapters, Bonizzi and co-authors, Wray); privilege and duty (`eq:hierarchy-income`, `ex:hierarchy-income`, swaps and
  FIMA, Iceland); the freeze (the Commission, the European Council, the G7); giving up one's own money (case box
  Ecuador, the CFA franc and `ex:hierarchy-cfa`, Bulgaria, compare box 1); the evidence on de-dollarization (surveys,
  gold, the renminbi, compare box 2); two debates; 史料说明; legacy; the ending hands Chapter 77 the stablecoins.
- **Debates**: whether the dollar declines after the freeze (Bertaut and co-authors against Pan; each side's concession
  from its own document, marked 已经: the Fed note's longer-run risk, Pan's account of the dollar's dominance since the
  war); whether MMT applies to developing countries (Bonizzi and co-authors against Wray; their partial agreement on
  development banks and his on the managed exchange rate of China, both marked 已经). 至今没有定论.
- **Example**: the primary income on the BEA's quarter annualized, with the threshold of `eq:hierarchy-income`; the text
  says it is a rough calculation, that the quarter's changes in position were mostly prices, and that Gourinchas and
  co-authors measure total returns, which cannot be compared with primary income directly.
- **Persons**: Xenophon, Knapp and Keynes in earlier chapters' forms; Giscard d'Estaing (1926—2020); Mahuad (1949 年生,
  from the LoC); 潘功胜 (1963 年生, from the PBoC's page); authors of papers without dates.

## 3. Not obtained or not read

Gourinchas and Rey (2007), Eichengreen (2011) and Gopinath and co-authors (2020), the plan's candidates, were not read;
Weiss (2022, 2025) is told after the Fed note; Arslanalp, Eichengreen and Simpson-Bell (2023), the World Gold Council's
survey of 2024 and the ECB's two surveys of 2026 after the ECB. The Central Bank of Russia's site serves only a script
shell, so no Russian document is used. Whether the ECO was introduced was not found on the BCEAO's site. The 史料说明
says so.

After the review: Pan's speech names the former governor 周小川. The Library of Congress record
`n88268868` (Zhou, Xiaochuan, 1948-) was found through id.loc.gov, but none of its facts other than the name is in
the chapter's sources (the PBoC's list of governors gives his years in office, 2002.12–2018.3, not his birth), so the
text writes 生卒年未详. The gov.cn biography page cited by search results returned 404. The BEA's release does not
call its 2026 Q2 figures preliminary (only the table of the first quarter's revisions uses the word), so the text does
not either.
