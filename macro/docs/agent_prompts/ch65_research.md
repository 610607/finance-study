# Chapter 65 (`ch:frictions`): the editor's research record (2026-12-17)

Chapter 65 was written by the editor in the same project thread as Chapters 49–64 (the author, 2026-12-13:
“审稿同时开始下一章”“在同一个thread”“之后都这样错开做”; 2026-12-17 00:11 UTC: “继续往下写”, no stop point given),
begun while Chapter 64 was in review. Documents were downloaded by shell with plain curl (no browser user agent), each
into its own directory of the session's scratchpad, and read with poppler tools (PDF), as text with the tags removed
(HTML), as JSON or as CSV; nothing downloaded is committed. The SHA-256 of every document is in
`data/snapshots/frictions_facts.json` (`sources`) and `data/snapshots/frictions_gap.json` (`documents`);
`data/fetch/frictions65.py` fetches them again (or reads the cache with `--offline`), compares, finds each quotation on
its page, rebuilds `frictions_gap` from the BIS's responses (with `--write`; otherwise compares) and runs the check.

## 1. Sources and how each was read

| key | what | read how |
|---|---|---|
| bern07_65 | Bernanke, “The Financial Accelerator and the Credit Channel”, Atlanta Fed conference, 15 June 2007 | web page of the Board (U.S. government work) |
| gk10_65 | Gertler and Kiyotaki, “Financial Intermediation and Credit Policy in Business Cycle Analysis”, version of February 2010, for the Handbook of Monetary Economics (San Francisco Fed's copy) | text layer; its TeX fonts put the ligatures fi, fl, ff on U+2026, U+2021, U+00A4: the snapshot's `charmap` maps them back (verify_web_quotes.py's `remap` now accepts a non-private-use character when it maps to a ligature); page numbers fall inside sentences, so quotations stop before them; printed page = PDF page |
| iac05_65 | Iacoviello, AER 95(3), June 2005, pp. 739–764 (the author's copy) | text layer; printed page = PDF page + 738; the references to Kiyotaki–Moore (1997) and Bernanke–Gertler–Gilchrist (1999) are split by a running head, two rows each |
| tri10_65 | Trichet's opening address, ECB Central Banking Conference, 18 November 2010 | web page of the ECB (reproduction permitted with the source) |
| cmr10_65 | Christiano, Motto and Rostagno, ECB WP 1192, May 2010 | text layer (drops fi and fl; no quotation spans them); a cover, then printed page = PDF page − 1 |
| ghos10_65 | The GHOS press release of 12 September 2010 (BIS) | web page; its annex not used |
| b187_65 | BCBS, Guidance for national authorities operating the countercyclical capital buffer, December 2010 | text layer; cover, then printed page = PDF page − 6; the orders lines not quoted |
| bor03_65 | Borio, BIS WP 128, February 2003 | text layer; cover, printed page = PDF page − 4; Table 1 quoted as one row and turned into the book's own compare box |
| stein13_65, yel14_65 | Stein, 7 February 2013; Yellen, 2 July 2014 | web pages of the Board |
| sv16_65 | Svensson, draft of 6 September 2016 (Norges Bank's copy) | text layer; title page, printed page = PDF page − 3 |
| bis16_65 | BIS 86th Annual Report (2016), chapter IV | text layer; printed page = PDF page + 62 |
| em11_65 | Edge and Meisenzahl, FEDS 2011-37, 21 August 2011 | text layer; cover and title page, printed page = PDF page − 2; the authors' footnote not quoted |
| dt14_65 | Drehmann and Tsatsaronis, BIS Quarterly Review, March 2014, pp. 55–73 | text layer; printed page = PDF page + 54; the e-mail line under the title not quoted |
| sau09_65 | Saurina, Estabilidad Financiera 17, November 2009 | text layer (drops the Greek letters; the text describes the two parameters in words); printed page = PDF page + 8; the author's footnote not quoted |
| jops15_65 | Jiménez, Ongena, Peydró and Saurina, UPF WP 1315, August 2015 | text layer; cover, the preprint's note (JPE 125(6), December 2017), title page, printed page = PDF page − 3; addresses, telephones and thanks not quoted |
| dfast26_65 | The Board's stress-test release of 24 June 2026 (updated 2 July 2026) | web page; the media-inquiries line not quoted |
| loc_trichet65 | Library of Congress record of Jean-Claude Trichet | MADS/RDF JSON |

Data: `frictions_gap`, the BIS's credit-to-GDP gaps (dataset WS_CREDIT_GAP) through the SDMX API v2 as CSV, Spain and
the United States, credit to the private non-financial sector from all sectors: the ratio (A), the one-sided HP trend
(B) and the gap (C), every quarter to 2026-Q2. The BIS's terms allow reproduction with the BIS named and ask a
translation to say it is not official: the caption of `fig:frictions_gap` and the bibliography item say so. The rows
of other snapshots reused: depressionus_facts (loc_bernanke), newkeynesian_facts (loc_yellen); latamdebt_facts
(frb_public) for the Board's website policy. Minsky's dates follow Chapter 63 (loc45, gnd45).

## 2. Decisions

- **Kiyotaki and Moore (1997) and Bernanke, Gertler and Gilchrist (1999)** were not obtained from their publishers; the
  copies found on the web sit on other people's course pages and were not used. The chapter describes both through
  Iacoviello (2005), who builds on them, Gertler and Kiyotaki (2010) and Bernanke (2007), and says so in the 史料说明.
  The PLAN's first goal (derive the KM model and the financial accelerator) became: show the amplification with a
  collateral-constraint example of the book's own, and the external finance premium and accelerator from Bernanke's
  speech.
- **The example** is the book's own (本书的设定): holdings 100 at price 1, debt 80 (m = 0.8), a surprise fall to 0.98,
  and a fire-sale feedback of 0.001 per unit sold; SciPy's `minimize_scalar` and `brentq` find the consistent price
  (0.966) and the threshold of m (0.88, where everything is sold: Q̄ − γK₀). The figure plots the falls against m.
- **The reference buffer** is the guidance's linear rule (2 to 10 points → 0 to 2.5%); the BIS's published gaps are
  used, and the book recomputes each quarter's trend with statsmodels' `hpfilter` on the data up to that quarter
  (λ = 400,000): the BIS's trend is matched to its four decimals in all 275 US and 186 Spanish quarters (本书的核对).
  The two-sided filter on the whole sample gives the end-point comparison of the second debate.
- **The case** is Spain's dynamic provisioning (outside the US and the UK as STYLE §12 asks), from Saurina (2009) and
  Jiménez et al. (2015). Saurina's 5.78% of bank capital was dropped from the text: his 27.1% is of core capital, and
  1.33/5.78 would give 23%, which a reader would take for an inconsistency.
- **The two debates** each give both sides' replies in their own sources' words: Svensson (2016) against the BIS
  (2016) on leaning against the wind (Svensson's own account of the BIS box, the studies the BIS cites on a one-off tightening and its
  admission that its analysis is partial); Edge and Meisenzahl (2011) against Drehmann and Tsatsaronis (2014) on the
  credit gap (DT's reasons for λ; EM's point that a rule with macro conditions still leaves wide discretion). No reply
  is made up by the book.
- **Persons**: Bernanke and Yellen keep the format and records of Chapters 28 and 54; Trichet has his LoC record;
  Minsky's dates follow Chapter 63. Greenspan, Prescott and Akerlof are not named (each would need dates). Stein,
  Borio, Svensson, Saurina and the other authors are named as cited authors.
- **Symbols**: Appendix B reserves q for the real exchange rate, b and s; the asset price is Q (said in the example)
  and the reference buffer κ.

## 3. Sites not tried

NBER, FRED, ALFRED and the IMF's bulk download are not used under the earlier rules. princeton.edu (Kiyotaki's page) and
markus.scholar.princeton.edu refused (a Cloudflare page counts as a refusal); course-page copies of Kiyotaki–Moore and
Bernanke–Gertler–Gilchrist are third-party mirrors and were not used. No site was bypassed and no mirror of a refusing
site was used. Rows are asserted to hold no '@'.
