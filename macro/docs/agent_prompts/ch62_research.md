# Chapter 62 (`ch:moderation`): the editor's research record (2026-12-15)

Chapter 62 was written by the editor in the same project thread as Chapters 49–61 (the author, 2026-12-13:
“审稿同时开始下一章”“在同一个thread”“之后都这样错开做”; 2026-12-15 10:00 UTC: “往下写五章”; 13:22 UTC: “62写完停”, so
the thread stops after this chapter), begun while Chapter 61 was in review. Documents were downloaded by shell with plain
curl, each into its own directory of the session's scratchpad, and read with poppler tools (PDF), as text with the tags
removed (HTML), with pandas/xlrd (Shiller's workbooks) or as JSON; nothing downloaded is committed. The SHA-256 of every
document is in `data/snapshots/moderation_facts.json` (`sources`) and in the `documents` of the five data snapshots;
`data/fetch/moderation62.py` fetches them again (or reads the cache with `--offline`), compares, finds each quotation on
its page, rebuilds the data snapshots (with `--write`) and runs the check.

## 1. Sources and how each was read

| key | what | read how |
|---|---|---|
| bern04_62 | Bernanke, “The Great Moderation”, Eastern Economic Association, 20 February 2004 (federalreserve.gov) | web page, tags removed |
| bern05_62 | Bernanke, “The Global Saving Glut and the U.S. Current Account Deficit”, Sandridge Lecture, 10 March 2005 | web page; Table 1 read as one row per country (b5_t1_de, b5_t1_cn) |
| gs96_62 | Greenspan, “The Challenge of Central Banking in a Democratic Society”, AEI, 5 December 1996 | web page |
| gs02_62 | Greenspan, “Economic volatility”, Jackson Hole, 30 August 2002 | web page |
| gs05_62 | Greenspan, testimony to the Senate Banking Committee, 16 February 2005 | web page; its title prints 2004 (g05_title) |
| sw03_62 | Stock and Watson, “Has the Business Cycle Changed? Evidence and Explanations”, Jackson Hole, August 2003, the authors' copy at Princeton | text layer; printed page = PDF page − 1; the acknowledgement footnote left out |
| kmp02_62 | Kahn, McConnell and Perez-Quiros, *FRBNY Economic Policy Review* 8(1), May 2002, pp. 183–202 | text layer; printed page = PDF page + 182; the author footnote left out |
| bs01_62 | Blanchard and Simon, “The Long and Large Decline in U.S. Output Volatility”, *BPEA* 2001(1) (Brookings) | text layer; printed page = PDF page + 134; the acknowledgement note left out |
| alw02_62 | Ahmed, Levin and Wilson, IFDP 730, July 2002 (federalreserve.gov) | text layer; abstract on PDF p. 2; printed page = PDF page − 2; the author footnote left out |
| bg99_62 | Bernanke and Gertler, “Monetary Policy and Asset Price Volatility”, Jackson Hole 1999 (KC Fed) | text layer; printed page = PDF page + 76 |
| rajan05_62 | Rajan, “Has Financial Development Made the World Riskier?”, Jackson Hole 2005 (KC Fed) | text layer; printed page = PDF page + 312 |
| kohn05_62 | Kohn, comments on Rajan's paper, 27 August 2005, the typescript in FRASER (fraser.stlouisfed.org/files/…) | text layer; PDF p. 1 is the title page, typescript p. 1 unnumbered, printed page = PDF page − 1; the acknowledgement footnote left out |
| or09_62 | Obstfeld and Rogoff, “Global Imbalances and the Financial Crisis: Products of Common Causes”, FRBSF Asia Economic Policy Conference 2009 | text layer; printed page = PDF page + 130 |
| bd11_62 | Borio and Disyatat, BIS WP 346, May 2011 | text layer; abstract on p. iii (PDF p. 3); printed page = PDF page − 6; BIS terms as bis1972 |
| bl02_62 | Borio and Lowe, BIS WP 114, July 2002 | text layer; copyright page (PDF p. 2, row bl_copyright), abstract (PDF p. 3); printed page = PDF page − 6; the address and e-mail of the copyright page left out |
| shillerpg_62 | Shiller's “Online Data” page at Yale | web page: the description of the data only |
| beaq_62, bearg_62 | BEA NipaDataQ.txt and SeriesRegister.txt (A191RX, A191RD) | the same copies as Chapter 56 (endogenous_bea) |
| h15_62 | H.15 data download (RIFSPFF_N.M, RIFLGFCY10_N.M) | the same zip as Chapter 55 (consensus_us) |
| wdica_62, wdicag_62, wdires_62 | World Bank API v2: BN.CAB.XOKA.CD, BN.CAB.XOKA.GD.ZS, FI.RES.TOTL.CD, eight economies, 1990–2007 | JSON; Japan's current account starts in 1996 and Russia's in 1994 in this data (the five-economy sum of `fig:mod_imb` starts in 1996) |
| shiller_62 | Shiller's ie_data.xls (sheet Data; Disclaimer) | pandas/xlrd; columns date, price, dividend, GS10, real price, CAPE; kept to 2007 |
| shillerhp_62 | Shiller's Fig3-1.xls (real home price index, 1890 = 100) | pandas/xlrd; annual to 1952, monthly from 1953; kept to 2007 |

The rows of other snapshots reused: external_facts (dfg_periphery, dfg_asia: Dooley, Folkerts-Landau and Garber,
Chapter 5; its NBER URL not fetched), oil_facts (bg_four, bg_all: Blanchard and Galí, Chapter 47), latamdebt_facts
(frb_public), rbc_facts (bea_pd), credibility_facts (wdi_license).

## 2. Decisions

- **The three explanations** follow Bernanke (2004) and Ahmed, Levin and Wilson (2002); good luck is given its best case
  from Stock and Watson (2003) (the counterfactual policy simulations, the shocks of the G7), structural change from
  Kahn, McConnell and Perez-Quiros (inventories, durables). Stock and Watson's NBER Macroeconomics Annual paper of 2002
  (the PLAN's candidate) is an NBER publication and was not fetched; their Jackson Hole paper of 2003 is used instead.
- **The Taylor curve** is the book's own two-shock model (`eq:mod-taylor`), with the central bank's choice of θ by
  SciPy's minimize_scalar and the variance formulas checked by simulation; the three changes of `ex:mod-taylor`
  reproduce Bernanke's distinction (moving to the curve against the curve shifting).
- **The counterfactual** of `ex:mod-ar` is statsmodels' AutoReg (four lags and a constant) on 400·Δln real GDP for
  1960–1983 and 1984–2007, with the gain m from SciPy's solve_discrete_lyapunov on the companion matrix. It agrees with
  Blanchard and Simon's finding that the decline comes from smaller shocks, not weaker propagation.
- **The saving glut** is read with a two-region model of net saving (`eq:mod-glut`, brentq for the world rate): the same
  deficit from foreign saving or from US dissaving, told apart by the direction of the rate; H.15's monthly rates of
  June 2004 to June 2005 show the conundrum.
- **The bubble** uses Shiller's CAPE and Chapter 58's valuation formula with dividends (the long rate less the dividend
  yield as the market's g − ρ); the policy debate is Bernanke–Gertler (1999) and Greenspan (2002) against Borio and Lowe
  (2002). Shiller's book *Irrational Exuberance* (2000) was not read; only his data and data page.
- **Housing**: Shiller's real home price index; the peak is December 2005 (not 2006), 74% above January 1997 and close
  to half again above any value before 1997.
- **The two debates**: the root of the imbalances (Bernanke 2005 against Obstfeld and Rogoff 2009 and Borio and Disyatat
  2011); whether financial development made the world riskier (Rajan 2005 against Kohn 2005).
- **The case** is China and Germany, 2000–2007 (WDI), outside the US and the UK as STYLE §12 asks.

## 3. Sites not tried

NBER (Stock and Watson 2002; Dooley, Folkerts-Landau and Garber's working paper) and FRED/ALFRED are not used under the
earlier rules. No site was bypassed and no mirror of a refusing site was used.
