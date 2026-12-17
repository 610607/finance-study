# Chapter 77 (`ch:digitalmoney`): the editor's research record (2026-12-17)

Chapter 77 is the fifth chapter of Part 10. It was written by the editor in the same project thread as Chapters 49–76
(the author, 2026-12-13: “审稿同时开始下一章”“在同一个thread”“之后都这样错开做”; 2026-12-17 00:11 UTC: “继续往下写”,
no stop point given), begun while Chapter 76 was in review. Documents were downloaded by shell with plain curl (no
browser user agent), each into its own directory of the session's scratchpad, and read with poppler tools (PDF), as
text with the tags removed (HTML) or as JSON (the records); nothing downloaded is committed. The SHA-256 of every
document is in `data/snapshots/digitalmoney77_facts.json` (`sources`); `data/fetch/digitalmoney77.py` fetches them
again (or reads the cache with `--offline`), compares, finds each quotation of a PDF on its page, runs
`verify_web_quotes.py` and runs the check.

## 1. Sources and how each was read

| key | what | read how |
|---|---|---|
| fsr2111_77 … fsr2611_77 | the Board's Financial Stability Reports, November 2021 to November 2026 (eleven issues): the stablecoins' market value, Box 3.1 of May 2023 on the bank stresses of March 2023, the comparison with prime and tax-exempt MMFs (May 2022), the GENIUS Act's effective date (November 2026) | federalreserve.gov PDFs; printed page = PDF page − 6 (Nov 2021), − 12 (May 2022), − 10 (Nov 2022), − 8 (the others), for the body; the charts' credit to DeFiLlama noted, its data not used |
| js230312_77 | the joint statement of Treasury, the Federal Reserve and the FDIC, 12 March 2023 (signed by Yellen, Powell and Gruenberg) | federalreserve.gov page; media contacts not copied |
| aer18_77, aer22_77, aer25_77 | the BIS's Annual Economic Reports: chapter V of 2018 (cryptocurrencies), chapter III of 2022 with Box A (TerraUSD), chapter III of 2025 (the three tests) | bis.org web pages |
| bb69_77 | Auer, Cornelli, Doerr, Frost and Gambacorta, “Crypto shocks and retail losses”, BIS Bulletin no 69 (20 February 2023) | bis.org PDF; cover and editor's page unnumbered, then printed page = PDF page − 2; the authors' e-mail addresses not copied |
| bp159_77 | Illes, Kosse and Wierts, “Advancing in tandem”, BIS Papers no 159 (2025), the 2024 survey of 93 central banks | bis.org PDF; printed page = PDF page − 2 |
| nak_77 | Nakamoto's white paper | bitcoin.org PDF; undated; the title page's e-mail address not copied |
| genius_77 | Public Law 119-27, the GENIUS Act, 18 July 2025 | govinfo.gov PDF; printed page (139 Stat.) = PDF page + 418; the GPO's printing artifacts not copied |
| eo14178_77 | Executive Order 14178 of 23 January 2025 | govinfo.gov PDF (Federal Register); printed page = PDF page + 8646; the printing artifacts not copied |
| sb0197_77, sb0314_77, bessentbio_77 | Bessent's statement on the GENIUS Act (18 July 2025), his remarks at the Treasury Market Conference (12 November 2025), his biography page | home.treasury.gov pages; the biography's family details not copied; no dates there |
| lane_77, lanecv_77 | Lane's speech in Cork (20 March 2025) and his CV | ecb.europa.eu pages; the address and phone not copied |
| depro_77, defaq_77, deannex_77 | the ECB's progress report of 2 December 2026, its FAQ on the digital euro, and the technical annex of October 2025 on financial stability | ecb.europa.eu pages and PDF (printed page = PDF page) |
| ecnywp_77 | the PBoC's white paper on e-CNY, July 2021 | pbc.gov.cn PDF; cover unnumbered, then printed page = PDF page − 1; Chinese, quoted at most a few words |
| pbcfsr26_77 | the PBoC's 《中国金融稳定报告 2026》, 专题四 (e-CNY 2.0) | pbc.gov.cn PDF set in two columns; printed page = PDF page − 8; each column read on its own (`columns` in `verify_web_quotes.py`) |
| svlaw_77, sv27_77, sv137_77, svref_77 | El Salvador's Ley Bitcoin (current text with the 2025 reforms marked), its regulation (Decreto 27, 2021), the FIDEBITCOIN law (Decreto 137, 2021), Decreto Legislativo 199 (2025) | jurisprudencia.gob.sv PDFs (unnumbered) and HTML; Spanish number words asserted by the check |
| bcr2211_77, bcr2312_77 | the Banco Central de Reserva's releases on remittances (November 2022; 2023) | bcr.gob.sv pages |
| cbnenaira_77 | Adedipe, “Adoption of the eNaira: Issues and the Way Forward”, CBN Economic and Financial Review 60(4), December 2022, pp. 171–180 | cbn.gov.ng PDF; printed page = PDF page + 170; the author's affiliation footnote not copied |
| loc_bukele77, loc_gruenberg77 | Library of Congress name authority records (Bukele, 1981-; Gruenberg, 1953-) | id.loc.gov JSON; Gruenberg's matched by full name and the FDIC nomination note; only the heading year used |

## 2. Decisions

- **Order**: the opening on 8–13 March 2023 (SVB, USDC at 87 cents, the joint statement) ends, after Chapter 4's
  hierarchy, with the question; the world (`fig:dm_stable` from the FSRs' own numbers, 99% dollar, the BIS survey);
  the three functions (the BIS 2018, Lane; Chapters 6 and 14 recalled); bitcoin (the white paper, the BIS's costs,
  Auer and co-authors; case box El Salvador); stablecoins (the GENIUS Act, the BIS 2022 and TerraUSD, the Fed's MMF
  comparison, Chapters 12 and 15 recalled, `eq:digitalmoney-value`, `ex:digitalmoney-usdc`, the BIS's three tests,
  Lane's narrow bank, compare box 1); CBDCs (e-CNY 1.0 and 2.0, the digital euro and its holding limit,
  `ex:digitalmoney-limit`, compare box 2, the eNaira, EO 14178); two debates; 史料说明; legacy; the ending hands
  Chapter 78 its question.
- **Debates**: is bitcoin money (Nakamoto and El Salvador's law against the BIS 2025 and Lane; Nakamoto's honest-
  majority condition, El Salvador's 2025 reform and the BIS 2018's “may have promise … remains to be tested” as the
  concessions, each from its own document, marked 已经); private stablecoins or public digital money (EO 14178 and
  Bessent against Lane and the BIS 2025; Bessent's monitoring of MMFs and stablecoins, Lane's “hard to quantify” and
  the BIS's tokenisation as the concessions). 至今没有定论.
- **Model**: `eq:digitalmoney-value` is the book's (本书的设定/推导): reserves equal to coins, a share $s$ stuck at a
  failed bank with recovery $\theta$; `ex:digitalmoney-usdc` gives 89 cents at $\theta=0$, above the market's 87.
- **Figure**: the FSRs' numbers as written (approximations and lower bounds), dated by the month stated or, if none,
  the report's month; DeFiLlama not used.
- **Persons**: Yellen and Powell in Chapters 54 and 63's forms; Gruenberg (1953 年生, LoC); Lane (1969 年生, ECB CV);
  Bukele (1981 年生, LoC); Trump (Chapter 75's form); Menger and Knapp (Chapter 23's forms); Bessent 生卒年未详;
  Nakamoto a pseudonym without dates; authors of papers without dates.

## 3. Not obtained or not read

Gorton and Zhang (2023), the plan's candidate, was not read. The 2021 wording of the Ley Bitcoin's reformed articles
was not obtained (the Centro de Documentación Judicial serves the current text, the reformed articles marked); the
2021 intent is told after the regulation. The Asamblea Legislativa's site and enaira.gov.ng returned no answer.
Bessent's dates: not on the Treasury's page, and no Library of Congress record found. The Coin Metrics community API
(no documented licence) and DeFiLlama were not used. The 史料说明 says so.
