# Chapter 79 (`ch:demography`): the editor's research record (2026-12-17)

Chapter 79 is the seventh chapter of Part 10. It was written by the editor in the same project thread as Chapters 49–78
(the author, 2026-12-13: “审稿同时开始下一章”“在同一个thread”“之后都这样错开做”; 2026-12-17 00:11 UTC: “继续往下写”,
no stop point given), begun while Chapter 78 was in review. Documents were downloaded by shell with plain curl (no
browser user agent), each into its own directory of the session's scratchpad, and read with poppler tools (PDF), as
text with the tags removed (HTML) or as JSON (the records); nothing downloaded is committed. The SHA-256 of every
document is in `data/snapshots/demography79_facts.json` (`sources`) and `demography79_wpp.json` (`documents`);
`data/fetch/demography79.py` fetches them again (or reads the cache with `--offline`), compares, finds each quotation
of a PDF on its page, runs `verify_web_quotes.py`, rebuilds the WPP snapshot and runs the check.

## 1. Sources and how each was read

| key | what | read how |
|---|---|---|
| nbs22_79 | 国家统计局's communiqué on the 2022 national economy (dated 17 January 2023 under its title) | stats.gov.cn page; only the numbers and a few words |
| nbswpp_79 | 王萍萍《人口总量略有下降 城镇化水平继续提高》 (18 January 2023, reprinted from 中国经济网) | stats.gov.cn page; only the numbers and a few words; her dates not found |
| cnstat_79 | 国家统计局《2025 年国民经济和社会发展统计公报》 | stats.gov.cn page; the same document as Chapter 78's `nbs2026`, so no new item |
| gp_79 | Goodhart and Pradhan, “Demographics will reverse three multi-decade global trends”, BIS Working Paper 656 (the authors' version dated 18 May 2017) | LSE Research Online PDF (the BIS's own link served HTML); pages unnumbered (PDF page 1 is LSE Research Online's cover); the notice allows one copy for private study, so the text paraphrases only; the corresponding author's e-mail not copied |
| amm_79 | Auclert, Malmberg, Martenet and Rognlie, “Demographics, Wealth, and Global Imbalances in the Twenty-First Century”, BFI Working Paper 2021-98 (August 2021) | bfi.uchicago.edu PDF; cover unnumbered, then printed page = PDF page − 1; e-mails and acknowledgements not copied |
| mss_79 | Mian, Straub and Sufi, “What Explains the Decline in r*? Rising Income Inequality Versus Demographic Shifts”, Jackson Hole 2021 | kansascityfed.org PDF; printed page = PDF page + 386 |
| shir_79 | Shirakawa, “Demographic Changes and Macroeconomic Performance: Japanese Experiences”, opening remarks at the IMES conference, 30 May 2012 | boj.or.jp page; the Bank's address not copied |
| shirai_79 | Shirai, “Have Demographic Changes Affected Japan's Macroeconomic Performance?”, speeches at the Bank of Finland, the Riksbank and Stockholm University, 3–7 September 2012 (the page dated 7 September) | boj.or.jp page |
| bojgov_79 | the Bank of Japan's page on its 30th governor | boj.or.jp page; it gives the term but no date of birth |
| keio_79 | Keio University's page on Shirai | keio.ac.jp page; only the professorship that matches the LoC record; her homepage and directorships not copied |
| acem_79 | Acemoglu, “The Simple Macroeconomics of AI” (12 May 2024) | economics.mit.edu PDF; cover unnumbered, then printed page = PDF page − 1; e-mail and acknowledgements not copied |
| ab_79 | Aghion and Bunel, “AI and Growth: Where Do We Stand?” (June 2024) | frbsf.org PDF; printed page = PDF page |
| bfr_79 | Byrne, Fernald and Reinsdorf, “Does the United States Have a Productivity Slowdown or a Measurement Problem?”, FEDS 2016-017 (1 March 2016) | federalreserve.gov PDF; two pages unnumbered, then printed page = PDF page − 2; e-mails and affiliations not copied |
| cook26_79 | Cook, “An Update on AI and the Economy”, Oakland Tech Week, 28 September 2026 | federalreserve.gov page; the media contacts not copied |
| loc_shirai79, loc_shirakawa79 | Library of Congress name authority records | id.loc.gov JSON; Shirai's heading gives 1963; Shirakawa's has no date |
| wppdi79, wppage79 | UN, World Population Prospects 2024: Demographic Indicators and Population by 5-year age groups, medium variant | population.un.org CSV.gz files (the site's pages are a JavaScript shell and its publication files returned 404, so only these two files are used) |
| endogenous_tfp | Fernald's quarterly TFP workbook, as Chapter 56's snapshot holds it | no new download; Chapter 79's averages are noted in the snapshot |

## 2. Decisions

- **Order**: the NBS communiqué of 17 January 2023 and Wang Pingping's explanation open the chapter; Chapter 21's
  fertility below replacement and ChatGPT lead to the question. Then the world (WPP 2024, `fig:dg_pop`, Lewis after
  Chapter 41); the life cycle (`eq:demography-wealth`, `ex:demography-lifecycle`, `fig:dg_life`, Krugman after
  Chapter 42, Horioka after Chapter 39); Goodhart and Pradhan; Auclert and co-authors and Mian, Straub and Sufi
  (Summers after Chapter 70); the case box on Japan (Shirakawa and Shirai) and the compare box; productivity (Fernald,
  Jones after Chapter 56, Solow after Chapter 40); measurement (Byrne, Fernald and Reinsdorf); AI (Acemoglu,
  `eq:demography-hulten`; Aghion and Bunel); two debates; 史料说明; legacy (the NBS 2025 communiqué, Cook); the ending
  hands Chapter 80 its question.
- **Model**: Chapter 39's simple life-cycle model (constant income until retirement, none after, zero interest,
  flat consumption, no bequests) with a pay-as-you-go pension added (the book's setting). The closed form at $n=0$ and
  the saving rate $s=nW/Y_L$ are the book's derivation; the check integrates the wealth profile over ages with SciPy's
  `integrate.quad` and compares it with the closed form. Numbers are teaching inputs ($L=50$, $N=40$ as in Chapter 39).
- **Working age**: 15–64 for the UN's numbers (the book's setting); 16–59 where the NBS counts; 20–64 where Goodhart
  and Pradhan count, each stated where used.
- **China's working-age population**: not monotone after its 2015 peak (it rises again in 2024–2027 in WPP 2024), so
  the text gives 2015 and 2050 and the check asserts that the 2015 level is never reached again.
- **Debates**: ageing and interest rates (Goodhart and Pradhan against Auclert and co-authors and Mian, Straub and
  Sufi; Goodhart and Pradhan's Japan and their concession on pension promises are in their 2017 paper, before the
  others, so 已经; Auclert and co-authors' government debt and Mian, Straub and Sufi's other channels are in the same
  papers, so 在同一篇论文里也说; Shirakawa's footnote 在脚注里也说); AI and the slowdown (Aghion and Bunel against
  Acemoglu; Acemoglu's 0.9% with Peng and co-authors' gain is in his paper, before Aghion and Bunel's, so 已经; Aghion
  and Bunel's barriers and the thirty years of electricity 在同一篇短文里也说). 至今没有定论.
- **Persons**: Lewis, Modigliani, Krugman, Summers, Aghion, Goodhart, Cook in their earlier chapters' forms; Shirai
  (1963 年生) from the LoC record matched by Keio's page; Shirakawa, Wang Pingping and Cook 生卒年未详 (the 史料说明
  says so); authors of papers in Latin script without dates.

## 3. Not obtained or not read

Gordon (2016), a candidate of the plan, was not read: no author- or publisher-hosted copy was found (his papers were
only on a course page, not used). Goodhart and Pradhan's book of 2020 was not read; its name is told after Auclert and
co-authors. Juselius and Takats, Goldman Sachs, Svanberg and co-authors and the study of the AI assistant are told
after the papers that cite them. Japan's official statistics were not checked against the UN's. The UN Population
Division's terms of use could not be read on its site. The 史料说明 says so.
