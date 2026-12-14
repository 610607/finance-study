# Chapter 54 (`ch:newkeynesian`): the editor's research record (2026-12-14)

Chapter 54 was written by the editor in the same project thread as Chapters 49–53 and begun while Chapter 53 was in
review (the author, 2026-12-13: “审稿同时开始下一章”“在同一个thread”“之后都这样错开做”; 2026-12-14: “继续往下写”, then
“到55章结束就停”). Documents were downloaded by shell, each into its own directory of the session's scratchpad, and
read with poppler tools (PDF), as page images where the text layer fails, or as JSON; nothing downloaded is committed.
The SHA-256 of every document is in `data/snapshots/newkeynesian_facts.json` (`sources`); `data/fetch/newkeynesian54.py`
fetches them again, compares, finds each quotation on its page and runs the check.

## 1. Sources and how each was read

| key | what | read how |
|---|---|---|
| akerlof2001_54 | Akerlof, “Behavioral Macroeconomics and Macroeconomic Behavior”, Prize Lecture, 8 December 2001 (nobelprize.org) | a scan whose text layer spaces out the letters: rows typed from the page images, each found in its page's text layer with spaces and hyphens removed; printed page = PDF page + 364 |
| bmr1988_54 | Ball, Mankiw and Romer, “The New Keynesian Economics and the Output-Inflation Trade-off”, *BPEA* 1988(1) (brookings.edu; Chapter 48's item) | text layer (words run together, kept as they are); printed page = PDF page; equation (1) and $M/P$ (read as 'MIP') from the page image |
| taylor1979_54 | Taylor, “Staggered Wage Setting in a Macro Model”, *AER* 69(2), Papers and Proceedings, 1979 (his Stanford page) | text layer; printed page = PDF page + 107 |
| taylor1980_54 | Taylor, “Aggregate Dynamics and Staggered Contracts”, *JPE* 88(1), 1980 (his Stanford page) | no usable text layer on the pages used: rows typed from the page images (format `image`); printed page = PDF page; Table 2's column for 4-quarter contracts not used (lag 2 damaged in the scan) |
| king2000_54 | King, “The New IS-LM Model: Language, Logic, and Limits”, Richmond Fed *Economic Quarterly* 86(3), 2000 | text layer; printed page = PDF page + 44 |
| wolman1999_54 | Wolman, “Sticky Prices, Marginal Cost, and the Behavior of Inflation”, Richmond Fed *Economic Quarterly* 85(4), 1999 | text layer; printed page = PDF page + 28 |
| adv2006_54, adv2011_54 | The Royal Swedish Academy of Sciences, scientific backgrounds for the prizes of 2006 (Phelps) and 2011 (Sargent and Sims) | text layer, cited by PDF page |
| ecbwp524_54 | Dhyne et al., “Price Setting in the Euro Area: Some Stylized Facts from Individual Consumer Price Data”, ECB Working Paper 524 (2005) | text layer and layout text (Tables 2 and 3); printed page = PDF page − 1; permits reproduction for educational and noncommercial purposes |
| ecbwp535_54 | Fabiani et al., “The Pricing Behaviour of Firms in the Euro Area: New Survey Evidence”, ECB Working Paper 535 (2005) | text layer; printed page = PDF page − 1; all rights reserved: short phrases and numbers only; only the euro-area averages of the theory scores are used (the country columns do not line up in the text layer) |
| ecbocp46_54 | Altissimo, Ehrmann and Smets, “Inflation Persistence and Price-Setting Behaviour in the Euro Area”, ECB Occasional Paper 46 (2006) | text layer; printed page = PDF page − 1; all rights reserved, as above |
| ns2008_54 | Nakamura and Steinsson, “Five Facts about Prices: A Reevaluation of Menu Cost Models”, *QJE* 123(4), 2008 (Steinsson's Berkeley page) | text layer; printed page = PDF page + 1414 |
| cr_* | Crossref records of Taylor (1980), Calvo (1983), Mankiw (1985), Akerlof and Yellen (1985), Bils and Klenow (2004) | JSON; titles, volumes and pages for the works not obtained |
| loc_* | Library of Congress name authority records of Akerlof, Yellen, Taylor, Calvo and Mankiw | JSON (MADS/RDF); life dates and headings; Yellen's offices from her record |

Rows of other chapters used again (their own scripts check them): `adv_title`, `adv_nk`, `adv_nk2`, `adv_nk3`,
`adv_nktools`, `epl_ckm` and `reb_nomoney` of `rbc_facts` (Chapter 53), and `nbc_quote` of `credibility_facts`
(Chapter 49), both now listing 54 in `used_in`. The life dates of Lucas, Sargent, Barro, Prescott, Kydland, Phelps and
Friedman are those of earlier chapters (`loc48`, `loc49`, `gnd44`, `gnd49`, `loc44`). The e-mail addresses printed in
the ECB papers are quoted by no row (the check asserts that no row and no field of the metadata holds an '@').

## 2. Decisions taken while writing

- **One model, King's.** King (2000) gives the Calvo price level (his (11)), the forward-looking price (his (12) and
  (13)), the shortcut $\psi_t=h\,y_t$ (his (14)) and the curve (his (15)), and solves it with exogenous nominal income
  (his (16) and (17)). The chapter copies the equations without the price-shock terms (said each time), renames
  $P^{*}_t$ to $x_t$ and Ball, Mankiw and Romer's $\pi$ and $P^{*}$ to $\Pi$ and $P^{o}$ (the star is the neutral
  rate, $\pi$ inflation; Appendix B), and supplies the middle step of his Appendix A (marked 本书的推导).
- **Solved with linearsolve 3.6.3**, the version pinned for Chapter 53. The model is linear, so `log_linear=False` and
  the library's rule is the exact solution; no change of usage is needed. States: the growth of nominal income (white
  noise) and last period's gap. The check asserts $\theta$ against the smaller root of the quadratic, $\theta=\eta$ when
  $h=1$, and the same on 300 random draws.
- **From monthly frequencies to $\eta$.** $\eta=(1-f)^3$ assumes the months independent (本书的设定, said in the 史料说明).
  Frequencies: Dhyne et al.'s 50-product sample (15.1% euro area, 24.8% US); Nakamura and Steinsson's median range of
  9–12% for regular prices.
- **King's θ = 0.20.** His Figure 2 and footnote give θ = 0.20 with β = 0.99 and φ = 0.05; by his (16) the smaller
  root is 0.80 and the price level's first response 0.20. The chapter says the 0.20 seems to be $1-\theta$ (史料说明).
- **Taylor's ARMA.** statsmodels' `arma2ma` turns Taylor's footnoted ARMA(2, 1) into moving-average weights: the first
  three agree with his Table 2's observed weights, later ones differ by 0.01–0.03 (two-decimal coefficients).
- **Not obtained.** The texts of Calvo (1983) (sciencedirect.com: 403), Mankiw (1985) and Akerlof and Yellen (1985)
  (academic.oup.com: 403), Bils and Klenow (2004) (journals.uchicago.edu: 403). Titles, volumes and pages are
  Crossref's; content through King, Akerlof's lecture, the 2006 background and Nakamura and Steinsson. Phelps and
  Taylor (1977), Chari, Kehoe and McGrattan (2000), Kiley (1998), Dotsey, King and Wolman (1999), Blinder et al.
  (1998) and Ball and Mankiw (1994) are reported only through the authors who cite them.
- **Mankiw's name.** Earlier chapters cite him as a literature author (Mankiw); in this chapter he is a subject of the
  story and is introduced as 曼昆 (N. Gregory Mankiw, 1958 年生) at his first mention (his LoC record carries the
  Chinese form).

## 3. Sites that refused or were not tried

academic.oup.com (403), johnbtaylor.com (522), klenow.com (no answer), and those already refused in Chapter 53
(sciencedirect.com, journals.uchicago.edu, minneapolisfed.org); NBER, aeaweb (JEP), CEPAL and FRED/ALFRED not tried
under earlier rules. None was retried or bypassed, and no mirror of a refusing site was used.
