# Part 8 (第八部分 大缓和、新共识与转轨，1982—2007 年): notes for the chapter writers

Parts 1–7 are written and reviewed, so Part 8 is written against them. It opens Book 4 (第 4 分册). Chapters are
written by the editor in one project thread, staggered with the reviews: while one chapter is in independent review
the next is begun, and they are merged in order (the author, 2026-12-13: “审稿同时开始下一章”“在同一个thread”“之后都
这样错开做”; resumed 2026-12-14: “继续往下写”). Each chapter's research record is `docs/agent_prompts/chNN_research.md`.

Part 8 is where the new classical and New Keynesian programmes met in a common model, central banks became
independent and targeted inflation, growth and labour-market theory were rebuilt, and the planned economies went
through transition, while Japan's bubble, the euro and the emerging-market crises showed what the calm left out.

## Rules carried over (every Part 8 chapter)

The rules of Parts 5–7 apply, condensed in `docs/STYLE.md` §12 (the version to read); the "Carried over from the
editor's round on Chapter NN" sections of `part5_notes.md`, `part6_notes.md` and `part7_notes.md` are the record of
where each came from. A new general rule goes into §12, not here.

## Data and sites (as found in December 2026; run `tools/probe_network.sh` first)

- **FRED and ALFRED are not used**: FRED's terms say “Don't do any data mining, scraping or extraction of FRED data”
  and forbid storing or caching its content. Take US series from the agencies: the BEA's bulk NIPA files
  (`apps.bea.gov/national/Release/TXT/`: `NipaDataA.txt`, `NipaDataQ.txt`, `SeriesRegister.txt`; public domain, credit
  “Source: U.S. Bureau of Economic Analysis”, row `bea_pd` of `rbc_facts`), the *Economic Report of the President*
  on GovInfo (public domain), federalreserve.gov (H.15 and other releases).
- **BLS** (bls.gov, download.bls.gov) answers 403. For hours and productivity Chapter 53 used Fernald's quarterly
  workbook (the San Francisco Fed; its site policies allow reproduction with credit, not for private gain); for the
  unemployment rate, ERP tables.
- Refused and not retried: minneapolisfed.org and its research database, journals.uchicago.edu, sciencedirect.com,
  scholar.harvard.edu, web.archive.org (reset), rieti.go.jp event pages; NBER (including conference.nber.org),
  aeaweb (JEP), CEPAL, cato.org; the IMF's bulk download is prohibited. Do not use mirrors of refusing sites.
- Reachable in December 2026: nobelprize.org (lectures and scientific backgrounds; the site's terms are row
  `nbc_quote` of `credibility_facts`), Crossref's API, EconPapers, kellogg.northwestern.edu, imes.boj.or.jp,
  frbsf.org, bea.gov, govinfo.gov, statsmodels.org, PyPI.
- Model libraries: open source only, pinned in `requirements.txt`, any change of usage stated with its reason
  (Chapter 53: linearsolve 3.6.3 with the model written in logs because its own log-linearization fails under
  pandas 3).

## 第 53 章 `ch:rbc` 实际经济周期 (`zh/ch53_rbc.tex`)

Written by the editor; research record `docs/agent_prompts/ch53_research.md`. One model (the scientific background's
special case of Kydland and Prescott, calibrated as it says, solved with linearsolve, simulated as Cooley and Prescott
did) and a data test (the US cycle facts of 1954–2019 from the BEA and Fernald; Fernald's utilization-adjusted TFP;
Japan's lost decade in Hayashi and Prescott against Kawamoto; Galí's evidence through Rebelo). Hands Chapter 54 its
question (“理性的企业为什么不随时调价？”).

Promises made to later chapters (rows in `docs/FORWARD_REFS.md`): Ch 54 (menu costs; the New Keynesian model as the
RBC core plus price-adjustment costs), Ch 55 (the Phillips curve of forward-looking price setting), Ch 56 (where
technology comes from), Ch 57 (search, matching and unemployment), Ch 58 (Japan's bubble and banks), Ch 65 (credit
frictions), Ch 82 (the equity premium puzzle).

Carried over from the editor's round on Chapter 53 (for the later chapters of Part 8):
- A debate section gives each side its own best reply from its own source: Chapter 53's labour-supply debate first
  had Rebelo's micro evidence alone; Prescott's lecture answers it (pp. 385–387). Look for the reply before closing.
- A case box compares like with like. Chapter 53 first set Kawamoto's purified technology against Hayashi and
  Prescott's TFP (another series); the comparison that holds is the naive and the purified residual on the same 54 JIP
  industries and years (Kawamoto pp. 114, 124). When a table's layout text runs note marks into figures ('0.52' for
  0.5 with note 2), quote the prose that states the figure instead.
- Two to four compare boxes (STYLE §12): the first draft had one.
- Cells of a compare box that state a direction (上升/下降) are built from the computed signs in the check script, so
  the mutation test cannot pass by changing the text and the script together.
- Open after Chapter 53: Summers (1986) (minneapolisfed.org refused); a source criticizing the HP filter; the
  investment measure (GPDI with inventories); the scientific background as grammatical subject (科学院说) many times.

## 第 54 章 `ch:newkeynesian` 新凯恩斯：名义刚性 (`zh/ch54_newkeynesian.tex`)

Written by the editor; research record `docs/agent_prompts/ch54_research.md`. One model (King 2000: Calvo pricing, the
New Keynesian Phillips curve and its solution with exogenous nominal income, solved with linearsolve) and a micro test
(the frequencies of price changes of Dhyne et al. and Nakamura and Steinsson; the euro-area firm surveys of Fabiani et
al.). Hands Chapter 55 its question (“一条利率规则怎样同时稳住通胀与产出？”).

Promises made to later chapters (rows in `docs/FORWARD_REFS.md`): Ch 55 (`eq:nk-nkpc` as the supply side of the
three-equation model; the backward-looking term; persistence and the policy regime).

Notes for the later chapters of Part 8:
- Symbols taken from a source are renamed to Appendix B and the renaming said where the equation is copied: King's
  $P^{*}_t$ is $x_t$, Ball, Mankiw and Romer's $\pi$ and $P^{*}$ are $\Pi$ and $P^{o}$ (the star is the neutral rate,
  $\pi$ inflation). Chapter 55 should keep $x_t$ free for this use or say otherwise.
- A source's figure that its own equations contradict (King's θ = 0.20) goes into the 史料说明 with the computation,
  not silently corrected.
- ECB Working Paper 524 permits reproduction for education; WP 535 and Occasional Paper 46 reserve all rights. The
  ECB's papers print the authors' e-mail addresses on their first pages: no row may quote them.
- Display equations in the main text count toward sentence length in `tools/readability.py`: keep the words around a
  display short, or move a gloss into its own sentence.

## 第 55 章 `ch:consensus` 新共识：三方程模型、泰勒规则与通胀目标制 (`zh/ch55_consensus.tex`)

Written by the editor; research record `docs/agent_prompts/ch55_research.md`. One model (Clarida, Galí and Gertler's
(2.1)–(2.4) with a Taylor-type rule, solved with linearsolve; Woodford's determinacy condition checked on the
eigenvalues) and one recomputation on today's data (Taylor's rule with the BEA's GDP and deflator and the H.15 federal
funds rate). The institutions: Hammond's handbook (2012), the Bank of England in 1997 and the Act of 1998, the FOMC's
statement of 2012, Chile through Pérez Caldentey. Hands Chapter 56 its question (“技术进步从哪里来？”). This was the
last chapter before the author's stop point (2026-12-14: “到55章结束就停”).

Promises made to later chapters (rows in `docs/FORWARD_REFS.md`): Ch 66 (the zero bound; making up past shortfalls),
Ch 74 (why the 2021–2023 inflation was misjudged as temporary), Ch 78 (looking through frequent supply shocks), Ch 70
(a falling $r^{*}$), Ch 64 and 65 (credit frictions), Ch 56 (where technology comes from).

Notes for the later chapters:
- A recomputation of a published rule on today's data can disagree with the author's verdict (Taylor's “fits
  remarkably well” against a 2.2% trend that today's GDP outgrew). Say both, mark the book's numbers 本书的计算, and give
  the data vintage the author used (Orphanides: January 1993) when the book cannot get it.
- Where linearsolve exits (no unique stable solution) it returns nothing; counting the generalized eigenvalues of its
  own matrices `a` and `b` with SciPy is the documented way to show which side of a determinacy boundary a parameter
  lies (see `checks/check_ch55.py`, `outside()`).
- Documents whose fonts are shifted (Clarida, Galí and Gertler; Goodfriend and King) or whose text layer drops the
  ligatures (also Orphanides) are checked as format `image` with the comparison of `data/fetch/consensus55.py`
  (`unlig`); an unnumbered title page is `title page (PDF p. 1)` in the juan column.
- Hammond's handbook is the source for the inflation-targeting countries and dates until 2012; later chapters that
  need later dates must find another source (the BIS and RBNZ pages refused).

## 第 56 章 `ch:endogenous` 内生增长 (`zh/ch56_endogenous.tex`)

Written by the editor; research record `docs/agent_prompts/ch56_research.md`. Four models from their sources (the AK
model as Jones 2019 writes it; Romer's (11)–(14); the 2025 scientific background's discrete Aghion–Howitt; Jones's
(7)–(8), integrated with SciPy's `solve_ivp`) and the book's own minimal human-capital model (Lucas 1988 was not
obtained). One recomputation on today's data: research productivity after Bloom et al.'s footnote 9 (BEA R&D over
nominal GDP per person; Fernald's TFP growth), 1950–2019. Hands Chapter 57 its question (“为什么同时存在大量空缺岗位和
大量失业者？”), through the churning that creative destruction brings.

Promises made to later chapters (rows in `docs/FORWARD_REFS.md`): Ch 57 (churning and unemployment), Ch 70 (the
productivity slowdown and low rates), Ch 79 (population growth and AI in the semi-endogenous model).

Notes for the later chapters:
- Scans without a text layer (Jones 1995, both papers) can be read with Tesseract (`pdftoppm -r 300`, `tesseract
  … eng`); each quotation is compared with the page image and found in the OCR text with spaces and hyphens removed.
  Record this in the source's `version` and repeat it in the fetch script when tesseract is installed.
- A scientific background that writes stars for steady-state values (the 2025 one) clashes with the book's reserved
  star (r*): drop the stars and say so; Romer's g* becomes g^SP. Say every renaming in the text and in the snapshot's
  notes.
- A claim the book derives beyond its source (here: with drastic innovations the decentralized rate is always below
  the planner's) goes in a deeper box marked 本书的推导, and the script checks it on random draws.
- Duke University's repository answers with an Anubis bot challenge: a refusal, not retried; copies on course pages
  are mirrors and are not used.
- B230RC (population) is in thousands, so R&D / (GDP / B230RC) is in thousands of persons.

## 第 57 章 `ch:labor` 劳动市场与失业 (`zh/ch57_labor.tex`)

Written by the editor; research record `docs/agent_prompts/ch57_research.md`. The DMP model as the 2010 scientific
background writes Pissarides (1985), solved with SciPy's `brentq` in a quarterly example; the book's simplified
no-shirking condition (Shapiro and Stiglitz 1984 not obtained; told through Stiglitz's lecture and the 2001
background); Blanchard and Summers's insider rule. Three data sets: the ONS's MGSX, MGSC and AP2Y (release of 17
November 2026), AMECO's ZUTN for eight countries (Germany linked to West Germany before 1991, as AMECO does), Eurostat's
`lfsa_etpgan` with its flags. Hands Chapter 58 its question (“广场协议之后的日本发生了什么？泡沫破裂为什么让经济停滞了这么久？”)
through Japan's low unemployment after the bubble.

Promises made to later chapters (rows in `docs/FORWARD_REFS.md`): Ch 58 (Japan's question), Ch 74 (the labour market
in the 2021–2023 inflation), Ch 70 (hysteresis after the crisis and secular stagnation).

Notes for the later chapters:
- statsmodels 0.14.5's `adfuller` fails on import under pandas 3 (`deprecate_kwarg()` missing an argument). Run the
  ADF regression with the library's OLS and take the p-value from `statsmodels.tsa.adfvalues.mackinnonp`, as
  `adfuller` does; say the change in the text and the bibliography, and assert the failure in the check so that a
  fixed library is noticed.
- ONS three-month figures are labelled by their middle month (the “Feb–Apr” period is “2022 MAR”); a quarter equals
  its middle month's figure. The ONS's CSV generator gives each series' title, CDID and release date in its header.
- Eurostat's JSON-stat carries flags (b, d); keep them in the snapshot, draw flagged years apart and say what a break
  means for the comparison.
- The Stiglitz lecture's text layer spaces the letters out: find quotations with spaces removed. The 2001 background
  has no text layer: Tesseract.

## 第 58 章 `ch:japanbubble` 日本：泡沫与失去的年代 (`zh/ch58_japanbubble.tex`)

Written by the editor; research record `docs/agent_prompts/ch58_research.md`. The story follows Okina, Shirakawa and
Shiratsuka (2001) for the bubble, Nakaso (2001) and the FSA's table 5 for the banks, and three explanations of the
stagnation (Koo's balance-sheet recession, Caballero, Hoshi and Kashyap's zombie lending, Krugman's and Bernanke's
liquidity trap), with Sweden as the case of a quick clean-up. Five data sets through official APIs or files: the Bank
of Japan's FXERM07, MADR1M and flow of funds, the land price index through the BIS, the FSA's table, AMECO. Hands
Chapter 59 its question (“从计划到市场，该一步到位，还是双轨渐进？”) through zombie lending beside the transition
economies.

Promises made to later chapters (rows in `docs/FORWARD_REFS.md`): Ch 59 (the question), Ch 64 (bank crises after
2008), Ch 66 (the zero rate and quantitative easing), Ch 67 (yield-curve control).

Notes for the later chapters:
- The Bank of Japan's Time-Series Data Search API answers plain curl (user agent `curl/8.5.0`); its CSV begins with
  the request's status and time, so a later download changes the hash: compare the data, not the file.
- The flow of funds changes from the 1993 SNA to the 2008 SNA between FY2004 and FY2005: keep a `basis` column, draw
  the break, and do not compare levels across it without saying so.
- The FSA's table 5 changes coverage (March 1996 adds the regional banks) and definition (risk management loans, note
  10); the all-bank figures before March 1996 are the major banks' alone. Check the notes word for word after NFKC
  normalization with spaces removed.
- A person named in an earlier chapter keeps that chapter's form and source (Bernanke “1953— ” as in Chapter 28).
- Nikkei's index site, the Deposit Insurance Corporation and the NDL search refuse automated access: say so in the
  史料说明 and use the secondary accounts.

## 第 59 章 `ch:transition` 苏联解体与转轨：休克疗法与双轨渐进 (`zh/ch59_transition.tex`)

Written by the editor; research record `docs/agent_prompts/ch59_research.md`. The story follows Lipton and Sachs (1990,
1992) for Poland and Russia, the World Development Report 1996 and Roland (2002) for China's dual track, the title page
and abstract of Lau, Qian and Roland (2000) for the reform without losers (the model is the book's own example),
Blanchard and Kremer (1997) for disorganization, and India's budget speech of July 1991 as the case. Data: Lipton and
Sachs's Table 4 (monthly, from the scan), Penn World Table 10.01 (rgdpna/pop, the workbook of Chapters 40, 42 and 47;
the Maddison Project Database only as a comparison in the 史料说明), the World Bank's
official exchange rates of China and India, Chapter 1's consumer prices for Russia. Hands Chapter 60 its question
(“欧洲为什么在 1992 年的汇率危机之后，反而走向了单一货币？”) through central Europe's wish to anchor itself on the West.

Promises made to later chapters (rows in `docs/FORWARD_REFS.md`): Ch 60 (the question), Ch 61 (Russia 1998 and crises
where an exchange rate meets a budget), Ch 72 (China's state firms, local governments and credit).

Notes for the later chapters:
- The Brookings Papers scans have a text layer that runs words together: type each quotation from the page and find it
  in the page's text layer with spaces and hyphens removed (format `image`, as for Sachs 1985 in Chapter 51); read
  table headings on a page image.
- The World Bank's API timed out for the consumer price series (FP.CPI.TOTL.ZG) of several countries; the official
  exchange rate (PA.NUS.FCRF) came back in one page for two countries. Ask for few countries at a time.
- The Maddison workbook names no source by country for Poland, Russia, Ukraine or India after 1984, only its general
  line for 2008–2022; the former USSR (SUN) is not used.
- For the former Soviet republics use Penn World Table (it starts in 1990), not the Maddison Project Database 2023:
  the reviewer found Maddison's Russia far off the national accounts (back to its 1989 level by 2003 and 1.7 times it
  in 2010, against PWT's 1990 level regained only in 2006 and 1.11 times it in 2010; Ukraine 95% of 1989 against PWT's
  71% of 1990). Chapter 59 switched in the editor's round and gives the difference in its 史料说明.
- Before writing a number from a sample, compare it with the sources' own statements (Roland's and the World Bank's
  falls): a database that disagrees with all of them by a third is the first thing to doubt.
- The two State Council decisions of December 1993 are on Chinese Wikisource (raw wikitext by revision id); the
  Shenzhen government's copy failed with a TLS error.

## 第 60 章 `ch:euro` 欧元的诞生 (`zh/ch60_euro.tex`)

Written by the editor; research record `docs/agent_prompts/ch60_research.md`. The story follows the BIS Annual Reports
of 1979, 1993 and 1994, Eichengreen and Wyplosz (1993) with their survey of traders, Obstfeld (1994) for the
second-generation model (the book's eq. (29) corrects his λu_t to λu_t/α and writes his y* as ỹ, the star being kept
for the neutral rate), the Delors report, the EMI's Convergence Report (Table A), the ECB's 2001 book, Eichengreen (1992)
and Obstfeld (1998); Sweden 1992 is the case. Data: the BIS Data Portal's daily rates (1992–1993) and Table A. Hands
Chapter 61 its question (“储备看起来还够的时候，投机攻击为什么会突然发生？”) and the first-generation model, and
Chapter 69 the two gaps of the design.

Promises made to later chapters (rows in `docs/FORWARD_REFS.md`): Ch 61 (the first-generation model, the question),
Ch 69 (the lender of last resort and the fiscal gap).

Notes for the later chapters:
- Scans with a character-recognition layer (BIS reports before the mid-1990s): format `image`, quotations typed from
  the page and found in the layer with spaces and hyphens removed; printed fractions (½, ¼, ¾) are misread by the
  layer, so check the parts between them in order and read the fraction from the image (rule `frac`).
- Scans without a text layer: check each typed quotation against a Tesseract reading of the page (300 dpi, grey),
  squeezed, or by its words of three or more letters in order where symbols are misread.
- A document is never the subject of a sentence: “公报说”, “报告提出” and “报告用” were caught by the check; name the
  people or the institution (“各国在正式公报里强调”, “委员会在报告里主张”).
- When an author's numerical example disagrees with his own formula, recompute it with SciPy, use the computed value in
  the text and say in the 史料说明 which printed figure disagrees and by how much.

Carried over from the review of Chapter 60:
- Read an author's footnote to its end before citing it for a claim: Obstfeld's note on Sweden's reserves goes on to
  say they were arguably below zero, so it could not support "reserves were not exhausted".
- In a debate, give each side the reply that answers the other side's point; check the chronology of a "why only
  after" reply (capital controls ended in 1990, the treaty was signed in 1991).
- A compare box needs its one-line `\cmpsum`; it summarizes, it does not point to another section.
- Treaty articles: say which numbering a source prints (the ECB's book gives the Amsterdam numbering with the
  Maastricht one as "ex Article").

## 第 61 章 `ch:emcrises` 新兴市场的货币危机 (`zh/ch61_emcrises.tex`)

Written by the editor; research record `docs/agent_prompts/ch61_research.md`. The first-generation model follows
Obstfeld (1994) §1.2 (Krugman 1979 read only through its Crossref record and Krugman 1999's references); the third
generation Krugman (1999)'s balance-sheet model, with the book's example of three equilibria. The crises follow the BIS
Annual Reports of 1995, 1998, 1999 and 2002, Radelet and Sachs (1998) with Table 5, Sachs, Tornell and Velasco (1996),
Chiodo and Owyang (2002) for the full story of Russia 1998, and the HKMA's slides for Hong Kong; original sin follows
Eichengreen and Hausmann (1999), Australia as the counter-case. Korea 1997 is the case. Data: the BIS Data Portal's
daily rates of nine currencies (1994–2002). Hands Chapter 62 its question and Chapter 76 original sin.

Promises made to later chapters (rows in `docs/FORWARD_REFS.md`): Ch 62 (the question), Ch 76 (why some currencies
can borrow abroad).

Notes for the later chapters:
- A model's numerical example that the book sets itself (the parameters of `ex:em-third`) is marked 本书的设定 and every
  derived number is computed in the check (brentq for the equilibria and the leverage threshold).
- When two documents of one institution date an event differently (the BIS's chronologies of 1998 and 1999 for the
  won's float), give both in the 史料说明; the narrative follows one of them, cited.
- A document is never the subject of a sentence: “大事记说” was caught by the check (“国际清算银行在大事记里记下的，是…”).

## 第 62 章 `ch:moderation` 全球失衡与大缓和 (`zh/ch62_moderation.tex`)

Written by the editor; research record `docs/agent_prompts/ch62_research.md`. The Great Moderation follows Bernanke
(2004), Blanchard and Simon (2001), Kahn, McConnell and Perez-Quiros (2002), Ahmed, Levin and Wilson (2002) and Stock and
Watson (2003), with the BEA's data; the saving glut Bernanke (2005), Greenspan's conundrum (2005) and Obstfeld and Rogoff
(2009); the bubble Greenspan (1996, 2002), Bernanke and Gertler (1999), Borio and Lowe (2002) and Shiller's data; the
debates Borio and Disyatat (2011), Rajan (2005) and Kohn (2005). China and Germany 2000–2007 is the case. Hands Chapter
63 its question, Chapter 64 the end of the moderation, Chapter 65 lean against clean, Chapter 69 the euro area's
imbalances.

Promises made to later chapters (rows in `docs/FORWARD_REFS.md`): Ch 63 (the question), Ch 64, Ch 65, Ch 69.

Notes for the later chapters:
- Sums in the text (the five surplus economies; Saudi Arabia and Russia) are computed from the unrounded data, not
  from rounded parts: the check caught two drafts that added rounded figures.
- The World Bank's current accounts of Japan start in 1996 and of Russia in 1994 (API v2, 2026-11): a sum over them
  starts in 1996, and the caption says so.
- Shiller's workbooks carry no terms of use: keep only the columns and years used, cite him, draw the book's own charts.
- When a source dates a document wrongly (Greenspan's testimony of 16 February 2005, whose page title prints 2004), say
  so in the 史料说明 and cite the date the page gives in its head.

## 第 63 章 `ch:minsky` 另一条线：明斯基、存量–流量一致模型与 MMT (`zh/ch63_minsky.tex`)

Written by the editor; research record `docs/agent_prompts/ch63_research.md`. Minsky from his own summary of 1992;
Godley's sector balances from his report of 1999 with the BEA's data; Godley and Lavoie's SFC model (2007) simulated
with NumPy; MMT from Wray (1998), Tymoigne and Wray (2013) and the PSE report (2018); Argentina's Plan Jefes (Galasso
and Ravallion 2003) as the case; Japan with the BOJ's share and Kuroda's answer of 2019; the critics (IGM 2019, Powell
2019, Drumetz and Pfister 2021). Hands Chapter 64 its question, and names Chapters 65, 67 and 75.

Promises made to later chapters (rows in `docs/FORWARD_REFS.md`): Ch 64 (the question; 2008 and the rescues), Ch 65,
Ch 67, Ch 75.

Notes for the later chapters:
- A scanned source whose text layer runs columns together can still be quoted: register it with format `image`, type
  each quotation with the printed spacing, and check it against `pdftotext -raw` with spaces and hyphens removed.
- When a model in a source is reproduced, assert the printed table against the simulation column by column; the check
  found a misprinted parameter (ι), a column whose deficit disagrees with its own outlays and taxes, and an entry cut
  rather than rounded. Say the first two in the 史料说明.
- A simulated stock that the accounts tie to another (debt and wealth) should be tied in the code too: carried as two
  states, a rounding error grows when the real rate exceeds the growth rate.

## 第 64 章 `ch:gfc` 2008 年金融危机 (`zh/ch64_gfc.tex`)

Written by the editor; research record `docs/agent_prompts/ch64_research.md`. The Financial Crisis Inquiry Report
(2011) for the events; Gorton (2008) and Gorton and Metrick (2009) for the run on repo; Bernanke's speeches and
testimony of 2008–2010 and the Board's press releases for the response; the SCAP (2009); Iceland's Special Investigation
Commission (2010) for the case; Taylor (2007) against Bernanke (2010) on low rates, Bernanke against the commission on
Lehman. Data from the Board's data download program (commercial paper, H.15, H.4.1), Shiller and the BEA. Hands
Chapter 65 its question, and names Chapters 66 and 76.

Promises made to later chapters (rows in `docs/FORWARD_REFS.md`): Ch 65 (the question; frictions in the mainstream
models), Ch 66 (large purchases of long-term securities), Ch 76 (the hierarchy of money).

Notes for the later chapters:
- Some PDFs (the inquiry report) put digits and signs in Unicode's private use area: give the source a `charmap` in the
  snapshot (private-use characters only) and let verify_web_quotes.py's `remap` map them back before comparing.
- The Board's data download program gives whole releases as zips of SDMX-style XML; H.4.1 and commercial paper are in
  millions; an ended line is −999999 (H.4.1) and a missing day −9999 (H.15). Leave them empty and say so in the notes.
- When the book groups the lines of a balance sheet, name the groups in the snapshot's notes and the caption, compute
  'other' as the total less the groups, and assert it is not negative.

## 第 65 章 `ch:frictions` 金融摩擦与宏观审慎 (`zh/ch65_frictions.tex`)

Written by the editor; research record `docs/agent_prompts/ch65_research.md`. Bernanke (2007) for the financial
accelerator, Iacoviello (2005) and Gertler and Kiyotaki (2010) for frictions in the models (Kiyotaki–Moore 1997 and
Bernanke–Gertler–Gilchrist 1999 not obtained, described through them), Christiano, Motto and Rostagno (2010) and
Trichet (2010) for a central bank's view, the GHOS release and BCBS (2010) for Basel III and the countercyclical
buffer, Borio (2003) for the macroprudential view, Stein (2013), Yellen (2014), Svensson (2016) and the BIS (2016) on
leaning against the wind, Edge and Meisenzahl (2011) and Drehmann and Tsatsaronis (2014) on the credit gap, Saurina
(2009) and Jiménez et al. (2015) for Spain's dynamic provisioning (the case), the Board's 2026 stress-test release.
Data: the BIS's credit-to-GDP gaps (Spain, the United States). Answers Chapter 64's question and hands Chapter 66 its
own (what a central bank can do once rates reach zero).

Promises made to later chapters (rows in `docs/FORWARD_REFS.md`): Ch 66 (the question; credit policy as a tool beyond
the policy rate).

Notes for the later chapters:
- TeX fonts can draw the ligatures fi, fl and ff on ordinary code points (Gertler–Kiyotaki: U+2026, U+2021, U+00A4).
  verify_web_quotes.py's `remap` accepts a charmap entry for a non-private-use character only when it maps to a
  ligature; say the mapping in the snapshot's notes.
- The BIS's data portal answers the SDMX API v2 with CSV (`stats.bis.org/api/v2/data/dataflow/BIS/WS_CREDIT_GAP/1.0/
  Q.<country>.P.A.<A|B|C>?format=csv`); assert the key columns and that gap = ratio − trend. Its terms allow
  reproduction with the BIS named and ask a translation to say it is not an official BIS translation: say so in the
  caption and the bibliography item.
- The BIS's one-sided trend is reproduced by running statsmodels' `hpfilter` (λ = 400,000) on the data up to each
  quarter, to its four decimals; the two-sided filter on the whole sample shows the end-point problem.

## 第 66 章 `ch:zlb` 零利率下限、量化宽松与前瞻指引 (`zh/ch66_zlb.tex`)

Written by the editor; research record `docs/agent_prompts/ch66_research.md`. The FOMC's statements of 2008–2012 and
its longer-run statements of 2020 and 2025, Bernanke (2002, 2012) for the zero bound and QE, Eggertsson and Woodford
(2003) for the model, Krugman (1998) through Chapter 58's snapshot, Gagnon et al. (2011) and Krishnamurthy and
Vissing-Jorgensen (2011) on QE's channels, Campbell et al. (2012) and Del Negro, Giannoni and Patterson (2015) on
forward guidance, Joyce, Tong and Woods (2011) for the Bank of England, the ECB (2014), the SNB (2015) and Bech and
Malkhozov (2016) on negative rates, the Bank of Japan (2006) and Ugai (2006) for Japan's QE of 2001–2006 (the case).
Data: the BIS's policy rates and central bank total assets (five central banks). Answers Chapter 65's question and
hands Chapter 67 its own (how the Bank of Japan capped the long rate, and why exit is hard).

Promises made to later chapters (rows in `docs/FORWARD_REFS.md`): Ch 67 (the question; Japan's negative rate),
68 (multipliers at zero), 70 (a natural rate low for long), 73 (the pandemic purchases), 74 (inflation after 2020's
averaging), 75 (whether purchases finance the treasury).

Notes for the later chapters:
- The BIS's policy rates (`WS_CBPOL/1.0/M.<cc>?format=csv`) and central bank total assets
  (`WS_CBTA/1.0/Q.<cc>.B.XDF_R_B1GQ._Z.B?format=csv`, adjusted for breaks) answer the SDMX API v2 as CSV; quote each
  country's COMPILATION field in the snapshot's notes. The Fed's rate is the mid-point of its target range (0.125 at
  zero); the euro area's is the main refinancing rate to 17 September 2024 and the deposit facility rate after; the
  Bank of Japan has no policy rate from 4 April 2013 to 20 September 2016 (the end-of-month series is empty from May
  2013 to August 2016, 40 months; with the first two months of 2006, 42 missing): leave them empty in figures and say
  so in the caption.
- The Brookings Papers' PDFs carry the comments and general discussions: the discussions are the journal's summaries,
  not words spoken; say so when quoting them.

## 第 67 章 `ch:abenomics` 安倍经济学与收益率曲线控制 (`zh/ch67_abenomics.tex`)

Written by the editor; research record `docs/agent_prompts/ch67_research.md`. The Bank of Japan's statements of
January 2013 to October 2026 (the 2% target and the joint statement, QQE and its expansion, the negative rate and its
questions and answers, yield curve control and its changes of 2018–2023, the exit of March 2024, the rises to 1.25%,
the purchase plans of 2024 and 2026, the Outlook Report of October 2026), its review of December 2024 (with Tsuru's
comment), Hausman and Wieland (BPEA 2014, with Bernanke's and Krugman's comments, and 2015), the Reserve Bank of
Australia's Review of the Yield Target (the case). Data: the Bank of Japan's accounts, monetary base and yen per
dollar, the BIS's consumer prices for Japan, Chapter 3's yields. Answers Chapter 66's question and hands Chapter 68
its own (whether cutting deficits in a recession lowers or raises the debt ratio).

Promises made to later chapters (rows in `docs/FORWARD_REFS.md`): Ch 68 (the question; Hausman and Wieland's large
tax multiplier of 2014), 75 (fiscal dominance in Japan).

Notes for the later chapters:
- The Bank of Japan's Time-Series Data Search answers
  `https://www.stat-search.boj.or.jp/api/v1/getDataCode?format=csv&lang=en&db=<DB>&startDate=YYYYMM&endDate=YYYYMM&code=<codes>`
  with a header that carries the time of the answer (its hash changes every time; compare the data rows). BS01 holds
  the Bank's accounts at the end of month (MABJMA5B JGBs, MABJMA003 ETFs, MABJMTA total assets, MABJML1 banknotes,
  MABJML11 current deposits, 100 million yen); MD01 the monetary base (MABS1AN11, monthly average); FM08 yen per
  dollar (FXERM07, 17:00 in Tokyo, monthly average). Assert the series' names in the header.
- The BIS's long consumer prices: `WS_LONG_CPI/1.0/M.JP.771?format=csv` (year on year, all items, monthly): not the
  Bank of Japan's core measure; say so.
- The Ministry of Finance's constant-maturity yields (`mof_jgb_curves`) differ from the newly issued 10-year bond the
  Bank targeted: a figure of YCC says so, and the yield crosses the stated bands on some days.
- The Bank of Japan's statements of July 2018 to December 2025 are mostly web pages (`state_YYYY/kYYMMDDa.htm`);
  earlier ones, that of March 2024 and those of 2026 are PDFs (`mpr_YYYY/kYYMMDDa.pdf`). Its questions and answers of January 2016 were amended later: say which
  version was read.
- The Bank's review of December 2024 is an English translation by its staff; its printed page = PDF page − 7, with two
  unnumbered front pages; its cover carries a permission notice and contact lines that are not quoted.
- The review of Chapter 67 found no high-severity problem. It restored several hedges and conditions that the first
  draft had dropped (the Bank's "as long as necessary", Hausman and Wieland's own estimates, Bernanke's reason before
  his conclusion, the small part of the 2014 tax rise that the sources could not quantify) and explained the terms at
  first use (the Policy Board, current accounts, the consumption tax and fiscal year, underlying inflation). In the
  editor's round, every added reason got its own row (`n16_sato`, `hw_yencpi`, `bc_credible`, `bc_modest`,
  `hw15_vary`); for the later chapters, quote the condition with the claim when a source states both.

## 第 68 章 `ch:multipliers` 财政乘数与紧缩之争 (`zh/ch68_multipliers.tex`)

Written by the editor; research record `docs/agent_prompts/ch68_research.md`. Christiano, Eichenbaum and Rebelo
(December 2010, Rebelo's page), Reinhart and Rogoff (AER P&P 2010, their errata of May 2013 and their page of
responses of April 2013), Herndon, Ash and Pollin (PERI WP322, with Ash and Pollin's technical critique and their
published data), DeLong and Summers (BPEA Spring 2012, with the comments and the general discussion), Boussard, de
Castro and Salto (Economic Papers 460), the Commission's programme for Greece (Occasional Paper 61), Alesina and
Ardagna (2010), Jordà and Taylor (FRBSF WP 2013-25), Romer and Romer (AER 2010), the Economic Report of the President
2014 (chapter 3), the OBR's forecast evaluation reports of 2012, 2013, 2017 and 2026. Data: Herndon, Ash and Pollin's
post-war data (RR-processed.dta, read with pandas; their R code is not run) and Greece on Chapter 50's AMECO archive.
Answers Chapter 67's question and hands Chapter 69 its own (how a country without its own currency handles a crisis).

Promises made to later chapters (rows in `docs/FORWARD_REFS.md`): Ch 69 (the question; Greece, Ireland and Portugal
without their own rates; how the crisis spread and the sovereign–bank loop; Greece's programme and its outcome), 73
(the pandemic's direct transfers). Independently reviewed (offline), then the editor's round; the 2012 exchange of
Greek bonds, which explains the dip of the debt ratio in 2012, is left to Chapter 69.

Notes for the later chapters:
- Christiano, Eichenbaum and Rebelo's PDF puts Greek letters, the minus sign and the ff/ffi ligatures in the
  private-use area, and one code point (U+F014) is κ in one font and ≤ in another: map it by the page image, not by
  a table, and say so in the 史料说明.
- Herndon, Ash and Pollin's archive holds RR-processed.dta (1,175 country-years with both debt and growth); group
  with `pd.cut(..., [0, 30, 60, 90, inf], right=True)`. Reinhart and Rogoff's way is: drop Australia, Austria,
  Belgium, Canada and Denmark (the spreadsheet), drop the early years of Australia, Canada (1946–1950) and New Zealand
  (1946–1949), then average the country means; with New Zealand's mean transcribed as −7.9 it gives −0.06.
- The Commission's programme tables (Occasional Paper 61) give Greece's GDP growth and debt path to 2014; AMECO's
  series for the outcome are AMECO6 OVGD (real GDP), AMECO18 UDGG (gross debt) and AMECO1 ZUTN (unemployment). The
  lowest real GDP before the pandemic is 2013; 2020 is lower.
- Blanchard and Leigh (2013) and the IMF's reports were not obtained (imf.org refused); the chapter cites them as the
  OBR reports them, and says so. NBER was not tried.
- Pages with e-mail addresses or thanks (HAP p. 1, Romer and Romer p. 1, the OBR's contact lines, the Commission's
  authors' lines, Jordà and Taylor p. 1, Reinhart and Rogoff's footnote) are not quoted; rows assert no '@'.

## 第 69 章 `ch:eurocrisis` 欧债危机 (`zh/ch69_eurocrisis.tex`)

Written by the editor; research record `docs/agent_prompts/ch69_research.md`. Draghi's London speech (26 July 2012),
the ECB's press releases on the SMP (May 2010), the statement of 7 August 2011, OMT's technical features and the press
conference of 6 September 2012, Shambaugh's “The Euro's Three Crises” (BPEA Spring 2012, with Reis's and Rey's
comments and the general discussion), Lane's Economic Papers 497 (2013), the Commission's report on Greek statistics
(January 2010) and Occasional Papers 76, 79, 94 and 118 (Ireland, Portugal, Greece's second programme, Spain's banks),
the Court of Justice's press release on Gauweiler (2015), the Federal Constitutional Court's press releases of 2014 and
2016, and the Five Presidents' Report (2015). Data: Eurostat's monthly convergence yields (irt_lt_mcby_m) and seven
countries on Chapter 50's AMECO archive. Answers Chapter 68's question and hands Chapter 70 its own (why interest rates
fell for decades, and whether debt is still frightening when they are low).

Promises made to later chapters (rows in `docs/FORWARD_REFS.md`): Ch 70 (the question; Germany's yield from 4.02% to
0.59%; Japan against Italy in 2011), 75 (Japan against Italy; whether capping one member's spreads is monetary or
economic policy, with the two courts' rulings).

Notes for the later chapters:
- Eurostat's irt_lt_mcby_m comes from the dissemination API on ec.europa.eu as JSON-stat 2.0 (data-api.ecb.europa.eu
  is refused); values are monthly averages, so say “月度数据” and never a day's yield. Greece has no value for July
  2015. The metadata page (irt_lt_mcby_esms.htm) defines the yield.
- The ECB's speech page runs place and date together in its text layer (“London26 July 2012”).
- Shambaugh's BPEA PDF: printed page = PDF page + 156; the general discussion is the journal's summary, so write
  “讨论纪要里，X 说/答道”. Lane's Economic Papers 497: printed page = PDF page − 3, PDF pp. 3–4 not quoted.
- The Commission's Occasional Papers are cited by PDF page. Anglo Irish Bank is 29.3 billion euros in Occasional Paper
  76 against Shambaugh's about 25 billion; quote both.
- The courts' press releases are used for the OMT litigation (eur-lex and the judgments' full texts were not used);
  never copy the courts' addresses, telephones or press contacts.
- AMECO writes “NA” where it has no value (Japan's net lending of 2025 in this vintage): write an empty cell.
- AMECO's UBLA (net lending of the total economy) is the current account plus the capital account. Greece's capital
  account was about 2.2% of GDP in 2007, so the example adds it: the government's share of the nation's net borrowing
  is about 0.56 against 0.48 of the current account. Say “一半上下”, not “约一半”, where both are meant.
- Lessons of the review: “diabolical loop” was named by the Euro-nomics group (Shambaugh p. 161), Reis used it; the
  real depreciation in Shambaugh is a fall of the home currency's real value (a rise of q = eP^f/P); “primary law” is
  the EU treaties; the minimum period between issue and purchase is the ECB's explanation, the conclusion the Court's;
  give an order's own date, not its press release's; keep qualifiers such as “by mid-2011, not including guarantees”.

## 第 70 章 `ch:stagnation` 长期停滞、中性利率与低利率下的债务 (`zh/ch70_stagnation.tex`)

Written by the editor; research record `docs/agent_prompts/ch70_research.md`. Summers's NABE keynote of 24 February
2014 (the Business Economics text on his own site), Bernanke's two Brookings blog posts of 31 March and 1 April 2015 and
Summers's reply, the New York Fed's r-star page, Terms of Use and its workbook of current Holston–Laubach–Williams
estimates (December 2026), Laubach and Williams's FEDS working paper of 2001, Holston, Laubach and Williams (FRBSF
working paper 2016-11; New York Fed Staff Report 1063, 2023), Rachel and Summers in BPEA Spring 2019 (with
Krishnamurthy's comment and the general discussion), Blanchard's PIIE working paper 19-4 and Reis's BIS working paper
939. Data: the Federal Reserve Board's H.15 (one zip of XML), BEA's annual nominal GDP, Chapter 3's MOF yields and
Chapter 50's AMECO archive for Japan. Answers Chapter 69's question and hands Chapter 71 its own (why “who gets the
money” decides what a policy does).

Promises made to later chapters (rows in `docs/FORWARD_REFS.md`): Ch 71 (the question), 73 (the pandemic deficits and
the US $r-g$ gap), 74 (the rise of rates from 2022), 75 (who pays the debt; Japan), 79 (population).

Notes for the later chapters:
- The New York Fed's workbook is revised with every update; quote the copy and say “这一版”. Its estimates are
  one-sided. The workbook writes trend growth g; Ch 70 writes it γ (g is nominal growth in the debt dynamics). The 90%
  band (±1.645 final standard errors, normal) is the book's own setting.
- H.15's whole release comes as one zip (Output.aspx?rel=H15&filetype=zip); the XML header carries a contact e-mail
  that is never copied. Monthly series start in April 1953, so full-year means start in 1954. The release name “H.15”
  is masked in the check script so that it is not read as a number.
- MOF's JGB curves keep only month-ends before 2013: Japan's annual 10-year yield is the mean of month-end values
  (the case box says so).
- Rachel and Summers's BPEA PDF carries Krishnamurthy's comment and the discussion; write “讨论纪要里，X 说”. Summers
  2014: printed page = PDF page + 64. Blanchard 2019: do not quote the Author's Note.
- Readability: the first draft had dec2 at 6.2 per thousand. Narrative values are rounded to one decimal; the examples
  keep the workbook's precision (1.085, 5.001 and so on), so a reader can redo them.
- Not obtained: Laubach and Williams's published version of 2003, Summers's IMF speech (Bernanke's account only),
  Caballero–Farhi–Gourinchas on safe assets, Sheiner 2018 (only as Blanchard reports it). The 史料说明 says so.
- After the review: r − g in the legacy is the gap by which nominal growth exceeds the 10-year yield (9.6 points in 2021,
  0.7 in 2025); say which way round. A debate gives each side its own concessions from its own source (Bernanke's
  credit-risk caveat, Summers's “I agree with Ben” on the open economy); a commentator who argues both ways
  (Krishnamurthy: more fiscal space with high convenience yields, but too much debt is no longer safe) goes on both
  sides. Blanchard prefers his tax-adjusted Figure 6, whose low average rate largely reflects the non-neutrality of
  taxation to inflation in the 1970s and 1980s.

## 第 71 章 `ch:heterogeneity` 异质性与不平等 (`zh/ch71_heterogeneity.tex`)

Written by the editor; research record `docs/agent_prompts/ch71_research.md`. Kuznets's presidential address (AER 1955,
the JSTOR scan on Piketty's PSE page), Piketty's AER and JEP articles of 2015 and the workbook of Chapter 9 of the
technical appendix (table S9.4), Kaplan–Moll–Violante (AER 2018), Kaplan–Violante (JEP 2018), Kaplan–Violante–Weidner
(BPEA 2014), Debortoli–Galí (UPF working paper, 2024), Auclert (2018 version; AER 2019 by Crossref), Rognlie (BPEA
2015), Acemoglu–Robinson (JEP 2015), Piketty–Yang–Zucman (WID working paper 2017; AER 2019 by Crossref) and Bernanke's
Brookings post of 1 June 2015. Software: sequence-jacobian 1.0.0 (MIT), its one-asset HANK solved by the check script.
Answers Chapter 70's question and hands Chapter 72 its own (how an economy manages the exchange rate, capital flows and
the interest rate at once).

Promises made to later chapters (rows in `docs/FORWARD_REFS.md`): Ch 72 (real estate and local finance, from the China
case box; the question), 73 (transfers to households in 2020).

Notes for the later chapters:
- `verify_web_quotes.normalize()` now removes U+200B (the AER's PDFs put zero-width spaces around mathematics), with the
  soft hyphen and the direction marks; it can only let more quotations be found (the fetch scripts of Chapters 63–70
  still pass offline).
- sequence-jacobian: the package's own `examples/hank.py` is imported, its calibration read from the module source with
  `ast.literal_eval` (inspect.getsource fails on a SimpleBlock), and the module's rules (`Tax = r * B`, the Taylor rule,
  `tax_rule, div_rule = e_grid, e_grid`) checked as strings. Its default grid (2 skill points, 10 asset points) is too
  coarse: 30.8% of households at zero assets and a first-year direct effect of about zero. Ch 71 uses 7 and 500 and
  says so (本书的设定). The rule's rate is paid the next quarter, so the impact fall of the real rate comes from surprise
  inflation. Pins: `sequence-jacobian==1.0.0`, `numba==0.68.1`.
- Kaplan–Moll–Violante's text layer garbles typeset mathematics (“e −η”, “Λof”); rows keep the text layer's reading.
  Debortoli–Galí's fonts draw ligatures as other characters (charmap in `sources`). Kuznets 1955 is a scan: OCR check;
  a plate on PDF pages 2–3.
- KMV's shares are over the first year; eq. (8)'s RANK/TANK shares are at impact. Say which, in the text and in the
  figure.
- `said()` slack and None: as in Ch 70, approximate numbers are None with their own assertion.
- Not to copy: KMV's, D–G's, Auclert's and PYZ's e-mails, addresses and thanks; Piketty's AER footnote address and his
  JEP e-mail line; the package's setup.cfg e-mail; Acemoglu–Robinson's affiliations and notes.
- Lessons of the review: a condition of a result goes with it wherever it is repeated (KMV's TANK equals RANK only
  without government debt or without transfers to the hand-to-mouth; takeaway too); “such as” in a definition
  (direct effects “such as” intertemporal substitution) is part of the definition; a compare box goes after the
  terms it uses; a hedge of the source (“simple simulations”, “taken literally”, “can approach”, “approaching”,
  “by comparison”) is kept; a concession dated before the other side's claim is not a reply (say “已经”); a remark
  that does not name the opponent is marked as such; a single-panel figure has no title, and a third series of the
  same quantity is a tint of the first colour (STYLE §7.1).

## 第 72 章 `ch:chinacredit` 中国：信贷、资本管制与有管理的汇率 (`zh/ch72_chinacredit.tex`)

Written by the editor; research record `docs/agent_prompts/ch72_research.md`. The PBoC's briefing of 13 August 2015
(SAFE Shanghai's transcript), the PBoC's announcement of 21 July 2005, its central parity of 11 August 2015 and its
Monetary Policy Report for 2015 Q3, chinamoney's commentator of 7 January 2016, Xinhua's report of the State Council
meeting of 5 November 2008 (the MOF's repost), Bai–Hsieh–Song (BPEA Fall 2016) and Chen–Chen–Hsieh–Song (BPEA Spring
2019) with their comments and discussions, Fernald–Hsu–Spiegel (FRBSF WP 2019-19), the NBS's PPI and CPI releases of
December 2026 with their notes and four readings by its statisticians, the MOF's fiscal accounts for 2021 and 2025 and
its press conference of 8 November 2024. Data: BIS total credit, property prices and daily exchange rates
(`data/fetch/bis_china_credit.py`), Chapter 5's `bis_fx` and `wb_external_annual`. Answers Chapter 71's question and
hands Chapter 73 its own.

Promises made to later chapters (rows in `docs/FORWARD_REFS.md`): Ch 73 (the question), 74 (whether PPI leads CPI in
2021–2022), 81 (how reliable the statistics are), 83 (the long arcs).

Notes for the later chapters:
- `verify_web_quotes.py` takes an `encoding` per source (default UTF-8): the MOF's mobile page is GB2312, read as
  gb18030. The fetch scripts of Chapters 69–71 still pass offline.
- SAFE's legal statement allows only licensed non-commercial reprinting: quote short passages, never commit its pages.
- BIS WS_TC (key `770.A`, “adjusted for breaks”) still jumps at 2007-Q1 for China's households (+7.4 points) and
  non-financial corporations (−5.3), the private total moving 1.6: a change of classification with no note found.
  Start these two series in 2007 and say so in the 史料说明; the check asserts the jump. The government series is at
  nominal value, the others at market value.
- Yi Gang's reserve numbers: 3.99 − 3.65 trillion is 3400 hundred-million dollars, his own words are “3000 亿” and
  “3000 多亿”. Give the difference as the book's arithmetic and quote his phrase; do not round his words.
- The NBS database (data.stats.gov.cn) refuses access (WAF 403): take PPI and CPI from the releases and readings.
  Their notes define PPI and core CPI; quote those definitions.
- Do not pass `--help` to a fetch script that takes a folder: `bis_china_credit.py` once read it as a folder and
  made a request (to an allowed host) before failing; it now prints its docstring for any argument starting with “-”
  and creates the folder.
- Not to copy: Fernald–Hsu–Spiegel's footnote of thanks and e-mails (PDF p. 2), CCHS's Conflict of Interest
  Disclosure (PDF p. 1), BHS's affiliations and ACKNOWLEDGMENTS (PDF p. 35).
- Readability: dec2 2.0 per thousand (advisory target 1): exchange rates keep the sources' two decimals (6.11, 6.21,
  8.28) and the parity of 11 August its four; the book's own rates are rounded.
- Lessons of the review: an analyst's estimate of an accumulated deviation is not the gap between two prices; read
  the number's own subject in the source (Zhang Xiaohui's “偏差大约累积了 3% 左右” against Yi Gang's 1000 points)
  before setting it beside another, and check it against the rule it must obey (a 3% gap cannot sit inside a 2%
  band). A speaker's own reading of a fall in reserves (Yi Gang: 藏汇于民, a normal range) goes beside the book's.
  Concessions in the general discussions are each side's own (Hsieh on the anticorruption campaign; Fischer and
  Wright, opposite ways, in the second debate). The page's own date wins over the date in its URL (MOF's 2021
  accounts: 29 January 2022, URL 20220128). Interpretations signed by an NBS statistician are cited to the signer.
