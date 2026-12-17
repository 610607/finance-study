# Chapter 66 (`ch:zlb`): the editor's research record (2026-12-17)

Chapter 66 was written by the editor in the same project thread as Chapters 49–65 (the author, 2026-12-13:
“审稿同时开始下一章”“在同一个thread”“之后都这样错开做”; 2026-12-17 00:11 UTC: “继续往下写”, no stop point given),
begun while Chapter 65 was in review. Documents were downloaded by shell with plain curl (no browser user agent), each
into its own directory of the session's scratchpad, and read with poppler tools (PDF), as text with the tags removed
(HTML) or as CSV; nothing downloaded is committed. The SHA-256 of every document is in
`data/snapshots/zlb_facts.json` (`sources`) and `data/snapshots/zlb_policy.json` (`documents`); `data/fetch/zlb66.py`
fetches them again (or reads the cache with `--offline`), compares, finds each quotation on its page, rebuilds
`zlb_policy` from the BIS's responses (with `--write`; otherwise compares) and runs the check.

## 1. Sources and how each was read

| key | what | read how |
|---|---|---|
| fomc0812_66 … fomc1212_66 | The FOMC's statements of 16 December 2008, 18 March 2009, 3 November 2010, 9 August 2011, 13 September and 12 December 2012 | web pages of the Board (U.S. government works) |
| bern02_66 | Bernanke, “Deflation: Making Sure ‘It’ Doesn't Happen Here”, National Economists Club, 21 November 2002 | web page of the Board |
| bern12_66 | Bernanke, “Monetary Policy since the Onset of the Crisis”, Jackson Hole, 31 August 2012 | web page of the Board |
| ew03_66 | Eggertsson and Woodford, BPEA 2003:1, with Friedman's comment and the general discussion | Brookings PDF; printed page = PDF page + 138 |
| kvj11_66 | Krishnamurthy and Vissing-Jorgensen, BPEA Fall 2011, with the general discussion | Brookings PDF |
| cefj12_66 | Campbell, Evans, Fisher and Justiniano, BPEA Spring 2012, with the general discussion | Brookings PDF |
| dgp12_66 | Del Negro, Giannoni and Patterson, “The Forward Guidance Puzzle”, NY Fed Staff Report 574, revised December 2015 | PDF without printed page numbers (PDF pages cited); the e-mail lines not quoted |
| grrs11_66 | Gagnon, Raskin, Remache and Sack, NY Fed Economic Policy Review, May 2011 | PDF; the correspondence line and thanks not quoted |
| boj06_66 | Bank of Japan, release of 9 March 2006 with its attachment | web page of the Bank of Japan |
| ugai06_66 | Ugai, BoJ Working Paper 06-E-10 (2006) | PDF without printed page numbers; e-mail, address and permission lines not quoted |
| bm16_66 | Bech and Malkhozov, BIS Quarterly Review, March 2016 | PDF; the e-mail line not quoted |
| jtw11_66 | Joyce, Tong and Woods, Bank of England Quarterly Bulletin 2011 Q3 | PDF |
| ecb14_66 | ECB press release of 5 June 2014 (deposit facility rate) | web page; the media contact lines not quoted |
| snb15_66 | SNB press release of 15 January 2015 | PDF without printed page numbers; the contact block not quoted |
| lrg20_66, lrg25_66 | The FOMC's revised statement of 27 August 2020; the Board's page of the statement as amended effective 22 August 2025 | web pages of the Board; the 2025 page shares the bibliography item `fomc2026` with Chapter 3 |

Data: `zlb_policy`, the BIS's central bank policy rates (WS_CBPOL, monthly, end of month) and central bank total assets
in per cent of GDP (WS_CBTA, quarterly, the series adjusted for breaks) for the United States, the euro area, Japan,
the United Kingdom and Switzerland, from 2006, through the SDMX API v2 as CSV. The BIS's COMPILATION field is quoted
in the notes for each country (the Fed's target range by its mid-point; the euro area's main refinancing rate to
17 September 2024 and the deposit facility rate after; the Bank of Japan has no policy rate from 4 April 2013 to
20 September 2016). The BIS's terms ask a translation to say it is not an official BIS translation: the caption of
`fig:zlb_policy` and the bibliography item `bis2026cb` say so. Rows of other snapshots reused: depressionus_facts
(loc_bernanke), latamdebt_facts (loc_krugman, frb_public), japanbubble_facts (Krugman 1998: kr_irresp, kr_415,
kr_serious), alternatives_facts (bjcr), monetarism_facts (ecb_terms).

## 2. Decisions

- **The model** is Eggertsson and Woodford's two-equation New Keynesian model with their parameters (σ = 0.5,
  κ = 0.02, β = 0.99, the natural rate at −2% a year, leaving the trap with probability 0.1 a quarter). SciPy's
  `linalg.solve` finds the trap (gap −14.3%, inflation −10.5% a year; they report the integers 14 and 10), the 1%
  target (−7.0%, −4.3%; they report 7 and 4) and the 2% target that closes the gap. Guidance is modelled as k extra
  quarters at zero after the natural rate returns (k = 4 fills the trap); the puzzle is a one-point cut in a single
  quarter h ahead (0.13%, 0.47% and 3.1% of today's gap for h = 0, 20, 40). All said as 本书的计算 or 本书的核对.
- **Krugman (1998)** is read through Chapter 58's snapshot (japanbubble_facts) and not downloaded again.
- **Debates**: whether QE works through the portfolio-balance (duration) channel (Gagnon et al. 2011 against
  Krishnamurthy and Vissing-Jorgensen 2011, with Gagnon's question and Vissing-Jorgensen's answer in the general
  discussion), and whether forward guidance can be a commitment (Campbell et al. 2012 against Romer and Kohn in the
  general discussion). The general-discussion rows quote the journal's summaries, not words spoken; the 史料说明 says
  so. No reply is made up by the book.
- **The legacy** sets the FOMC's 2020 averaging language beside the 2025 statement, which no longer has it (asserted
  by `zlb66.py` on the 2025 page).
- **Persons**: Bernanke and Krugman keep the format of Chapters 28 and 51; Fisher, Thornton, Cantillon and Wicksell are
  repeated from their chapters with their dates. Cited authors are named without dates.
- **Numbers**: no three-decimal figure in the narrative (the US mid-point 0.125 is told as the range 0 to 0.25%; the
  Bank of Japan's 0.001% as 千分之一个百分点).
- **Chapter 65's promise** (credit policy beyond the policy rate) is met by one recall in `sec:zlb-qe`: the agency MBS
  purchases lower the rate of a kind of private credit (本书的解读).

## 3. Sites not tried

NBER, FRED, ALFRED and the IMF's bulk download are not used under the earlier rules. No site was bypassed and no
mirror of a refusing site was used. Rows are asserted to hold no '@'.
