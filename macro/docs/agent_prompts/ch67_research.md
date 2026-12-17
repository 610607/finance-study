# Chapter 67 (`ch:abenomics`): the editor's research record (2026-12-17)

Chapter 67 was written by the editor in the same project thread as Chapters 49–66 (the author, 2026-12-13:
“审稿同时开始下一章”“在同一个thread”“之后都这样错开做”; 2026-12-17 00:11 UTC: “继续往下写”, no stop point given),
begun while Chapter 66 was in review. Documents were downloaded by shell with plain curl (no browser user agent), each
into its own directory of the session's scratchpad, and read with poppler tools (PDF), as text with the tags removed
(HTML), as JSON strings or as CSV; nothing downloaded is committed. The SHA-256 of every document is in
`data/snapshots/abenomics_facts.json` (`sources`) and `data/snapshots/abenomics_data.json` (`documents`);
`data/fetch/abenomics67.py` fetches them again (or reads the cache with `--offline`), compares, finds each quotation on
its page, rebuilds `abenomics_data` from the Bank of Japan's and the BIS's responses (with `--write`; otherwise
compares) and runs the check.

## 1. Sources and how each was read

| key | what | read how |
|---|---|---|
| bj1301a_67, bj1301c_67 | The Bank of Japan's statement of 22 January 2013 (the 2% target) and the joint statement of the Cabinet Office, the Ministry of Finance and the Bank | PDFs (the statement's printed page = PDF page; the joint statement's = PDF page − 1) |
| bj1304_67, bj1410_67 | QQE (4 April 2013, with its attachment) and its expansion (31 October 2014) | PDFs |
| bj1601a_67, bj1601b_67, bj1609a_67 | The negative rate (29 January 2016), its key points with questions and answers (amended later; the version read in December 2026, Q8 added 3 February and revised 15 March 2016), and yield curve control (21 September 2016) | PDFs; 1601a and 1609a share Chapter 3's items `boj2016a` and `boj2016b` |
| bj1807_67 … bj2310_67 | The statements of 31 July 2018, 19 March 2021, 20 December 2022, 28 July and 31 October 2023 | web pages, read as text |
| bj2403_67 | The exit of 19 March 2024 | PDF; shares Chapter 3's item `boj2024` |
| bj2407_67, bj2501_67, bj2512_67 | The rises of 31 July 2024 (with the plan to reduce purchases), 24 January and 19 December 2025 | web pages |
| bj2412b_67 | Review of Monetary Policy from a Broad Perspective (December 2024), English translation by the Bank's staff, with Tsuru Kotaro's comment | PDF; printed page = PDF page − 7; front matter cited by PDF page; the permission notice and contact lines not quoted |
| bj2606a_67, bj2606b_67, bj2609_67, bj2610a_67, bj2610b_67 | The rise of 16 June 2026 and the purchase plan, the rise of 18 September 2026, the statement and the Outlook Report of 30 October 2026 | PDFs (the Outlook Report's first page prints no page number) |
| hw14_67 | Hausman and Wieland, BPEA Spring 2014, with Bernanke's and Krugman's comments and the general discussion | Brookings PDF; printed page = PDF page; the thanks not quoted |
| hw15_67 | Hausman and Wieland, BPEA Fall 2015 | Brookings PDF; printed page = PDF page + 384; the acknowledgments not quoted |
| rba22_67, rbacopy_67 | The Reserve Bank of Australia's Review of the Yield Target (undated; 2022 by its text) and the RBA's copyright page (CC BY 4.0) | PDF (printed page = PDF page − 1) and web page |
| ueda_67 | The Bank of Japan's page on Governor Ueda | web page; the address and telephone lines not quoted |
| loc_abe67 | The Library of Congress's authority record for Abe Shinzō, 1954–2022 | MADS/RDF JSON (U.S. government work) |

Data: `abenomics_data`, the Bank of Japan's Time-Series Data Search API (BS01: JGBs, ETFs, total assets, banknotes and
current deposits at the end of month; MD01: the monetary base, monthly average; FM08: yen per dollar, 17:00 in Tokyo,
monthly average), January 2012 to November 2026, and the BIS's long series of consumer prices for Japan
(WS_LONG_CPI, M.JP.771, year on year, all items) to September 2026. The yields are Chapter 3's `mof_jgb_curves` (the
Ministry of Finance's constant-maturity yields). Rows of other snapshots reused: minsky_facts (loc_kuroda),
depressionus_facts (loc_bernanke), credibility_facts (loc_rogoff), latamdebt_facts (loc_krugman), zlb_facts (Bernanke
2002 and Ugai 2006, seven rows), alternatives_facts (the Bank's history and Shizume, and the Bank's terms, bjcr),
japanbubble_facts (boj_copy, boj_api).

## 2. Decisions

- **Order**: the opening is QQE of 4 April 2013 (the question follows from it); the world before it (the stagnation,
  Abe's platform and the three arrows, Bernanke's “regime change”, the government's pressure on the Bank, the
  Governor replaced, Chapter 49's Rogoff); QQE (the two compare boxes: the underwriting of 1932–1936 against the
  purchases after 2013, and the two QEs of 2001–2006 and 2013); the negative rate (the three tiers, `ex:abenomics-tiers`
  from the Bank's Q8); yield curve control (the comprehensive assessment, the bands of 2016–2023, the fixed-rate
  purchases, the compare box QE against YCC, `fig:abe_ycc`); the case box (Australia, 2020–2021); the exit (19 March
  2024, the rises to 1.25%, the purchase plans, the ETF sales, `ex:abenomics-exit`, the review of December 2024, the
  three difficulties as 本书的概括); two debates; 史料说明; legacy; the ending hands Chapter 68 its question through
  Hausman and Wieland's tax multiplier.
- **The figure of the yield** uses the Ministry of Finance's constant-maturity 10-year yield, not the newly issued
  10-year bond the Bank targeted; the caption says so, and the yield crosses the bands on some days (e.g. −0.286% in
  2019 against ±0.1, 0.294 against 0.25). The bands are what the Bank stated or described: about 0.1 from 21 September
  2016 (the Bank's statement of March 2021: “previously”), about double from 31 July 2018, 0.25 from 19 March 2021,
  0.5 from 20 December 2022 to 27 July 2023, then 1.0% as the rate of the daily fixed-rate purchases and, from 31
  October 2023, a reference, to 18 March 2024.
- **Persons**: Kuroda, Bernanke, Rogoff and Krugman keep the format of Chapters 63, 28, 49 and 51; Abe (1954—2022)
  from the Library of Congress; Ueda (born 1951) from the Bank's page. Board members and cited authors (Sato, Kiuchi,
  Ishida, Shirai, Harada, Nakamura, Noguchi, Takata, Hausman, Wieland, Tsuru, Gagnon, Orphanides) are named without dates.
- **Debates**: whether an announcement can raise expectations (Hausman and Wieland and Krugman's “timidity trap”
  against Bernanke's adaptive learning, the Bank's assessments of 2016 and 2024 and Tsuru), and whether the purchases
  finance the treasury (the Bank 2013, the joint statement and the review against the criticism the review records and
  Tsuru; the general discussion's Gagnon, Orphanides and Hausman). Each reply is from its own source; the
  general-discussion rows quote the journal's summaries, and the 史料说明 says so.
- **Real rates**: the phrase “Real interest rates are expected to remain significantly negative” is in the statements
  of July 2024, January 2025 and December 2025 and is no longer in those of June and September 2026 (asserted by the
  fetch script); the text says what each says.
- **Consumer prices**: the BIS's all-items series is not the Bank's core measure (said in the 史料说明); before April
  2022 the only months at 2% or more are April 2014 to March 2015, the year of the tax rise (asserted on the data).

## 3. Sites not tried

NBER, FRED, ALFRED and the IMF's bulk download are not used under the earlier rules. Japanese government and index
sites that refuse automated fetches were not retried, and no mirror was used: the facts are taken from the Bank of
Japan's documents and Hausman and Wieland (for example the Nikkei's rise of 57% in 2013). No site was bypassed. Rows
are asserted to hold no '@', no telephone number and no street address.
