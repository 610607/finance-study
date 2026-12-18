# Chapter 84 (`ch:outlook`): the editor's research record (2026-12-18)

Chapter 84 is the last chapter of the book (Part 11). It was written by the editor in the same project thread as
Chapters 49–83 (the author, 2026-12-13: “审稿同时开始下一章”“在同一个thread”“之后都这样错开做”; 2026-12-17 00:11 UTC:
“继续往下写”, no stop point given), begun while Chapter 83 was in review. Documents were downloaded by shell with plain
curl (no browser user agent), each into its own directory of the session's scratchpad, and read with poppler tools
(PDF) or as text with the tags removed (HTML); nothing downloaded is committed. The SHA-256 of every document is in
`data/snapshots/outlook84_facts.json` (`sources`) and in the `documents` of `outlook84_wpp.json`;
`data/fetch/outlook84.py` fetches them again (or reads the cache with `--offline`), compares, rebuilds the population
snapshot from the two United Nations files, finds each quotation of a PDF on its page, runs `verify_web_quotes.py` and
the check.

PLAN rule 9: this chapter is to be revised from time to time. Each revision is logged at the end of
`docs/STATUS.md` with its date and the snapshots it used.

## 1. Sources and how each was read

| key | what | read how |
|---|---|---|
| bern07_84 | Bernanke, “The economic outlook”, testimony before the Joint Economic Committee, 28 March 2007 | the Board's web page (public domain); the subprime share, delinquencies, “seems likely to be contained”, the risks |
| bd09_84 | Borio and Drehmann, “Assessing the risk of banking crises – revisited”, BIS Quarterly Review, March 2009 | the BIS PDF; printed page = PDF page + 28; the gaps, thresholds, two definitions, in- and out-of-sample results, misses and false alarms, the role of judgment |
| rs09_84 | Rose and Spiegel, “Cross-Country Causes and Consequences of the 2008 Crisis: Early Warning”, FRBSF WP 2009-17 (July 2009) | the bank's PDF; cover and abstract unnumbered, then printed = PDF − 2; 107 countries, over sixty causes, the negative finding, their own caveats |
| ht17_84 | Haldane and Turrell, “An interdisciplinary model for macroeconomics”, BoE Staff WP 696 (2017) | the Bank's PDF (© Bank of England 2017; short phrases); cover unnumbered, pages 'N/28' = PDF − 1; the housing-market model and the 15% limit |
| grs05_84 | Giannone, Reichlin and Small, “Nowcasting GDP and Inflation”, FEDS 2005-42 | the Board's PDF; cover and abstract unnumbered, then printed = PDF − 2; the updating formula, “news”, the Philadelphia survey |
| mmw21_84 | Maliar, Maliar and Winant, “Deep learning for solving dynamic economic models”, JME 122 (2021) | the published version on the author's Stanford page (© Elsevier; short phrases); printed = PDF + 75; the abstract only |
| ngfsov_84 | NGFS, “Phase V: High-level overview”, November 2024 | the NGFS PDF (© NGFS; short phrases, no figure or number series reproduced); the new damage function and the losses of Phases IV and V |
| ngfsportal_84 | NGFS Scenarios Portal | the web page; the glossary (“neither predictions nor forecasts”), the four categories and seven scenarios |
| ngfsv_84 | NGFS, Phase V page with the notice to users (updated 24 September 2026) | the web page; the retraction, tipping points, the next release at the end of 2026 |
| kotz24_84, kotzret_84 | Kotz, Levermann and Wenz (Nature 2024) and their retraction note (Nature 648, 2025) | the article pages (CC BY 4.0); only the dates of the article, the note's reasons, the corrected data, the ranges, “too substantial for a correction”, the intended resubmission |
| bhh25_84, schotz25_84 | Bearpark, Hogan and Hsiang; Schötz: the two Matters Arising (Nature 644, 2025) | the article pages (© Springer Nature; short phrases); Uzbekistan, spatial correlation, 62% and 3 times in the 史料说明 |
| wppmed84, wppov84 | United Nations, World Population Prospects 2024: Demographic Indicators, medium and other variants | the gzipped CSV files; China, India and Sub-Saharan Africa; the medium 2023–2100 and eight other variants 2024–2100 |

## 2. What the check establishes about the United Nations' variants

- The medium variant equals the median of the probabilistic projection within 0.001 thousand (one person) for the
  three locations, 2024–2100: the text says 中位方案就是这个区间的中位数（本书的核对）.
- The high and low variants move the total fertility rate by 0.25 in 2024–2028, 0.4 in 2029–2033 and 0.5 from 2034:
  to the printed digits for China and India, within 0.001 (2024–2033) and 0.01 (from 2034) for Sub-Saharan Africa,
  a region whose rate is a sum of countries.
- The constant-fertility variant holds each country's rate of 2023 (China 0.9995, India 1.9754) in every year; the
  region's rate moves (4.33 to 4.77). The text says 若各国的生育率一直停在今天的水平.
- The numbers of the case box (14.2, 6.3, 4.0–8.9, 5.3; India's peak of 2061 at 17.0; 12.4 and 33.5; widths 4.9 and
  17.6) and the figure's titles are computed and asserted.

## 3. Not used, and why

- Keynes (1930), CBO's long-term budget outlook (cbo.gov refused), Azinovic, Gaegauf and Scheidegger (2022) (SSRN and
  Wiley not tried): the PLAN's candidates, not needed once the chapter told Chapters 50, 70 and 75 for debt and
  Maliar, Maliar and Winant for deep learning.
- Hansen (1939) is told through Chapter 70 (Bernanke's account), not read again.
- The IMF's World Economic Outlook (imf.org avoided), FRED and ALFRED (never for new data), news sites.
- Kotz et al.'s own results are not used: only the dates and the retraction note. NGFS scenario numbers beyond the
  overview's loss ranges are not reproduced.

## 4. Form

- Three markers of the debate as in Chapters 80–83: 一方说 / 另一方说, 两方各有回应, each side's replies from its own
  paper (“在同一篇文章里也说”), ending 至今没有定论。
- The table `tab:outlook-watch` tells numbers of Chapters 70, 75, 76, 78 and 79 in their words; the check takes them
  with told().
- The number words (一成, 四类, 七个, 六条, 半个, 两篇, 三年, 两种, 三年后) are generated in the check from rows, counts
  and data.

## 5. Review and the editor's round (2026-12-18)

- The reviewer read every source in the cache offline and recommended 12 rows, which the editor added to the
  snapshot; the editor added 4 more (bd_broadwhy, rs_caveat, ng_wide, kr_diverge). See `docs/STATUS.md`.
- Each side of the debate now carries its own caveats next to its claims: Borio and Drehmann's false signals and
  out-of-sample noise, their answer on the missed countries; Rose and Spiegel's one robust predictor and the
  caveat on early evidence attached to their conclusion.
- NGFS's losses keep their scope (chronic physical risk, two named scenarios, a baseline without climate change, a
  wide confidence interval); the retraction note's second change (99% to 90%) is told with the first.

