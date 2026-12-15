# Chapter 56 (`ch:endogenous`): the editor's research record (2026-12-15)

Chapter 56 was written by the editor in the same project thread as Chapters 49–55 (the author, 2026-12-13:
“审稿同时开始下一章”“在同一个thread”“之后都这样错开做”; 2026-12-14 23:23 UTC: “继续写两章”, so Chapters 56 and 57, then
stop). Documents were downloaded by shell, each into its own directory of the session's scratchpad, and read with
poppler tools (PDF), Tesseract (scans without a text layer), as page images where the text layer fails, or as HTML or
JSON; nothing downloaded is committed. The SHA-256 of every document is in `data/snapshots/endogenous_facts.json`
(`sources`) and in `endogenous_bea.json` and `endogenous_tfp.json` (`documents`); `data/fetch/endogenous56.py` fetches
them again, compares, finds each quotation on its page, rebuilds the two data files and runs the check.

## 1. Sources and how each was read

| key | what | read how |
|---|---|---|
| romer1990_56, romer1990img_56 | Romer, “Endogenous Technological Change”, *JPE* 98(5, Part 2), 1990 (the author's site, paulromer.net) | a scan with a text layer good enough to search; printed page = S + (PDF page + 70); equations (1′), (3), (11)–(14) and the Euler equation typed from the page images (the text layer gives 8 for δ, q for η) |
| nb18_56 | The 2018 scientific background, “Economic Growth, Technological Change, and Climate Change” (nobelprize.org) | text layer; printed page = PDF page − 2 |
| nb25_56, nb25img_56 | The 2025 scientific background, “Sustained Economic Growth through Technological Progress” | text layer; printed page = PDF page − 2; the text layer reads the stars as “?” and drops the fraction bars, so equations (4), (9), (10), (14) and footnotes 26, 29, 32 are typed from the page images |
| pr18_56, pr25_56 | The press releases of 8 October 2018 and 13 October 2025 | HTML |
| aghlec_56, aghlecimg_56 | Aghion's Prize Lecture, “The Economics of Creative Destruction” (slides, 55 pages) | text layer, cited by PDF page; the equation of slide 33 (Acemoglu, Aghion and Zilibotti) typed from the page image |
| ah1992_56 | Aghion and Howitt, “A Model of Growth Through Creative Destruction”, *Econometrica* 60(2), 1992 (Harvard's DASH, terms for Other Posted Material) | the scanner's OCR layer runs words together: rows are format `image` and found in the page's text once spaces and hyphens are removed from both; PDF p. 1 is DASH's cover; printed page = PDF page + 321; only the abstract and the first page of the introduction are used |
| jones1995_56 | Jones, “R & D-Based Models of Economic Growth”, *JPE* 103(4), 1995 (JSTOR scan on his Stanford page) | no text layer: Tesseract (pdftoppm at 300 dpi, English model), each quotation compared with the page image; printed page = PDF page + 757; equations (4)–(8) typed from the page images; the JSTOR cover's contact address is not quoted |
| jones1995q_56 | Jones, “Time Series Tests of Endogenous Growth Models”, *QJE* 110(2), 1995 (JSTOR scan) | as jones1995_56; printed page = PDF page + 493 |
| jones2019_56, jones2019img_56 | Jones, “Paul Romer: Ideas, Nonrivalry, and Endogenous Growth”, *Scandinavian Journal of Economics* 121(3), 2019 | text layer; printed page = PDF page + 858; equations (1)–(3) typed from the page images (the text layer drops the dots) |
| bloom2020_56 | Bloom, Jones, Van Reenen and Webb, “Are Ideas Getting Harder to Find?”, *AER* 110(4), 2020 (Jones's page) | text layer; printed page = PDF page + 1103; p. 1104 prints the authors' e-mail addresses: not quoted |
| cr_*_56 | Crossref records of Romer 1990 and 1986, Lucas 1988, Aghion–Howitt, Jones 1995 (two), Jones 2019, Bloom et al., SciPy 1.0 | JSON |
| loc_*56 | LoC authority records of Romer (n86005012), Aghion (n88043542), Howitt (n86029896) | MADS/RDF JSON |
| beaq_56, bearg_56 (`endogenous_bea`) | the BEA's NipaDataQ.txt and SeriesRegister.txt (the same copies as Chapter 55) | Y006RC, Y057RC, A191RC, B230RC, 1950Q1–2025Q4 |
| fernaldtfp_56 (`endogenous_tfp`) | Fernald's workbook quarterly_tfp.xlsx (the copy of Chapter 53) | sheet `annual`, column dtfp, 1950–2025 |

Reused rows: the LoC records of Lucas and Solow (`ratex_facts`, Chapter 48); Young (1992) with Krugman's and Barro's
comments and Hsieh's abstract (`eastasia_facts`, Chapter 42); Barro and Sala-i-Martin's capital share (`solow_facts`,
Chapter 40); the BEA's and the San Francisco Fed's terms (`rbc_facts`); the Nobel site's terms (`credibility_facts`).

## 2. Not obtained

- Lucas (1988): the publisher refuses automated reading, and Duke University's repository answered with a bot
  challenge (Anubis); that is a refusal and was not circumvented; course-page copies count as mirrors and were not used.
  The chapter describes Lucas's model through Romer (1990), the 2018 background and Jones (2019) and writes its own
  minimal version, said in the 史料说明.
- Romer (1986), Rebelo (1991), Kremer (1993), Aghion et al. (2005), Acemoglu, Aghion and Zilibotti (2006), Jones and
  Williams (1998, 2000): through the backgrounds, Jones (2019) and Aghion's slides.
- The BLS's private business sector MFP (Bloom et al.'s output measure): bls.gov refuses; Fernald's series is used.
- The National Science Foundation's counts of scientists and engineers: through Jones (1995).

## 3. The book's models and recomputation (all in `checks/check_ch56.py`)

- AK: Jones's (1)–(3); $A=0.3$, $\delta=0.05$; the Solow comparison simulated with `scipy.integrate.solve_ivp`
  (capital share 1/3, $n+g+\delta=0.06$).
- The minimal human-capital model $\dot h=B(1-u)h$ (the book's own, said to be not Lucas's equations).
- Romer's (11)–(14) with $\alpha=\beta=0.35$, $\rho=0.02$, $\sigma=2$, $\xi H=0.12$.
- The 2025 background's discrete Aghion–Howitt (4), (5), (9), (10), (14): the deeper box proves that with drastic
  innovations ($\gamma>\alpha^{-\alpha/(1-\alpha)}$, footnote 26) the decentralized rate is always below the planner's
  ($f=G/\alpha\ge G/(G-1)$ since $G\ge e^{\alpha}\ge1+\alpha$); checked on 20,000 random draws.
- Jones's (7)–(8): after the share of researchers doubles, $g_A$ follows a logistic; solve_ivp (RK45, tolerances
  tightened, no other change of usage) against the closed form; half-life $100\ln1.5$ years, level limit
  $2^{\lambda/(1-\phi)}=4$.
- Research productivity, after Bloom et al.'s footnote 9: (business + government R&D) / (nominal GDP per person),
  Fernald's TFP growth over it, decade means 1950–2019.
