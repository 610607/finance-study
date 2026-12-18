# Part 10 (第十部分 疫情通胀与当下，2020—2026 年): notes for the chapter writers

Parts 1–9 are written and reviewed, so Part 10 is written against them. It opens Book 5 (第 5 分册). Chapters are
written by the editor in the same project thread as Parts 8 and 9, staggered with the reviews: while one chapter is in
independent review the next is begun, and they are merged in order (the author, 2026-12-13: “审稿同时开始下一章”“在
同一个thread”“之后都这样错开做”; 2026-12-17: “继续往下写”, no stop point given). Each chapter's research record is
`docs/agent_prompts/chNN_research.md`.

Part 10 is where the pandemic, the return of inflation and high debt pushed the line between fiscal and monetary
policy back into view.

## Rules carried over (every Part 10 chapter)

The rules of Parts 5–9 apply, condensed in `docs/STYLE.md` §12 (the version to read); `part8_notes.md` (which holds
Parts 8 and 9) records the later editor's rounds and the data and sites as found in December 2026. A new general rule
goes into §12, not here. The author's rule of 2026-12-16 applies: give readers the background and the cause and
effect, and explain institutions and terms at first use.

## 第 73 章 `ch:pandemic` 疫情冲击与财政应对 (`zh/ch73_pandemic.tex`)

Written by the editor; research record `docs/agent_prompts/ch73_research.md`. Powell's press conferences of 15 March
2020 and 17 March 2021, the FOMC's statement of 15 March and the Fed's release of 23 March 2020, the ECB's PEPP and
its two increases, the Bundestag's report of 13 March 2020 and its research service's note of 6 May 2020, Public Laws
116-136 (CARES) and 117-2 (ARP), Guerrieri–Lorenzoni–Straub–Werning (September 2021 version), Giupponi–Landais–Lapeyre
(JEP 2022), Barrero–Bloom–Davis (BPEA Summer 2020) with Abraham's comment and the general discussion,
Coibion–Gorodnichenko–Weber (IZA DP 13604), Blanchard's blog of 18 February 2021, Barnichon–Oliveira–Shapiro (FRBSF EL
2021-27) and Jordà–Liu–Nechio–Rivera-Reyes (FRBSF EL 2022-07). Data: BEA NIPA flat files, Eurostat, the
Bundesagentur's short-time work workbook and the Monthly Treasury Statement (`data/fetch/pandemic_series.py`);
Chapter 66's `zlb_policy`. Answers Chapter 72's question and hands Chapter 74 its own.

Promises made to later chapters (rows in `docs/FORWARD_REFS.md`): Ch 74 (the inflation of 2021–2023 and the question
why almost every central bank was late), Ch 75 (whether the deficits and debt press the central bank).

Notes for the later chapters:
- US unemployment: the BLS refuses access and FRED is not used. Eurostat's `une_rt_m` carries the US series
  (seasonally adjusted; April 2020 = 14.8, against the BLS's first 14.7); it has no value for 2025-10.
- BEA's monthly flat file `NipaDataM.txt` (36 MB) has table 2.6; codes are checked in `SeriesRegister.txt`. Monthly
  values are at annual rates: divide by 12 for a month and say so.
- The Monthly Treasury Statement comes from `api.fiscaldata.treasury.gov` (table 1, `page[size]=1000`, written
  `page%5Bsize%5D` in the URL and `page\%5Bsize\%5D` in the bibliography). Fiscal years end on 30 September.
- The Bundesagentur's workbook gives short-time work on all legal bases; the share of employees counts only the
  cyclical kind. Its May 2009 count (1.469 million) differs from the research service's “约 140 万”; no explanation
  was found (said in the 史料说明).
- The general discussion of a Brookings Paper is the editors' summary: mark it 据纪要的转述. The Bundestag's report
  of a sitting gives speeches partly in Konjunktiv: mark that as 据联邦议院报道的转述.
- Do not run `data/fetch/pandemic_series.py` without a folder in a review: it downloads (the BEA, Eurostat, the
  Bundesagentur and the Treasury, all allowed hosts). Reviewers run only `data/fetch/pandemic73.py --offline`.
- Not to copy: GLSW's title-page footnote (PDF p. 1), GLL's affiliations and e-mails (PDF p. 2) and the LSE cover's
  contact line, BBD's Conflict of Interest Disclosure (PDF p. 1) and acknowledgements, CGW's corresponding author's
  address and e-mail (PDF p. 3) and the IZA address block, the FRBSF's reprint-permission line, the GPO's user tags.
- Other chapters' checks read Chapter 74's file: the title `\chapter{2021—2023 年通胀}` (Ch 38, 47, 55, 57, 66), and
  phrases of the plan's stub: “分解需求、能源与供应链、劳动市场对通胀的贡献” (Ch 47), “这一判断为什么出错” (Ch 55),
  “劳动市场对通胀的贡献” (Ch 57). Keep them in the written chapter (the guide's goals) or bring those checks up to date
  when Chapter 74 is written; run every chapter's check before the commit. `checks/check_ch57.py`'s expectation of
  Chapter 70 (a phrase of its stub) was brought up to date with Chapter 73.
- A table without printed page numbers (the BEA's effects table in Chapter 73) is cited by its PDF page alone:
  juan “PDF p. N”, a SPECIAL entry in the check, and “PDF 第 N 页（表上没有印刷页码）” in the bibliography.
- Explain at first use every institution and legal term a reader may not know (the author, 2026-12-16): Chapter 73's
  review found 合格的孩子, 户主身份, 条例, 联邦劳动局, 外汇稳定基金, 机构抵押贷款支持证券 and the ECB's Governing
  Council unexplained. A pointer to the chapter that explained a term (\chref{ch:gfc}讲过…) is enough.
- Chapter 74's series: `data/fetch/inflation21_series.py` (BIS policy rates and long CPI for 30 economies, Eurostat's
  euro-area PPI and HICP, the BEA's PCE prices) prints its doc and exits unless given exactly one folder: reviewers do
  not run it. www.resmigazete.gov.tr (Turkey's Official Gazette) timed out: not retried, so the dismissals of the
  CBRT's governors are not dated from it.


## Chapter 74 (2021—2023 年通胀)

- The BEA revises PCE: Powell's 4.2% and 3.6% of August 2021 are 4.4% and 3.8% in today's data. Quote what the
  speaker said, compute today's number separately and say so in the 史料说明.
- The BIS gives the US policy rate as the midpoint of the target range (0.125 at the floor) and the euro area as the
  main refinancing rate spliced to the deposit facility rate from 18 September 2024. Brazil's Selic is at 13.75% again
  from September 2026: restrict a run of equal values to the period the text names.
- A count of months between two hikes: March 2022 to July 2023 is 16 months (the difference of the months), as Powell
  says; do not add one.
- A correlation by lag (PPI against HICP) is a correlation: the text says what it does not show.
- When a source prints rounded or truncated values of a model the book reruns (BB's 0.06 and 0.34 against 0.069 and
  0.342), print the book's values and say how they differ in the 史料说明.
- `check_ch74.py`'s `counts()` cuts the caption of a figure from `\fig{name}` to the next `{fig:name}` after it: a
  `\figref{fig:name}` earlier in the text must not end the slice.
- Rows collected but not used are dropped from the snapshot before the review (17 dropped this time), unless a check
  names them; the pages each bibliography item lists follow the rows that remain (`page_list()`).
- Review: compare what a source compares (BE's “factor of ten” is against the constant-slope fit, not the slope below
  the threshold); keep a source's horizon and hedges (“at the relevant horizon”, “closer to”, “at least for the short
  run”); a peak a paper computes from quarterly averages is not the monthly peak.
- Before writing 生卒年未详, look at the records already downloaded: Erkan's LoC record (1979) was in the cache. Match a
  record to the person by full name and one more fact (here her doctorate), and say so in the 史料说明.
- A clause the reviewer adds from a source needs its row extended in the same round, so `has()` can see it.

## Chapter 75 (财政主导与财政价格理论)

- A signed article in an institution's bulletin (the Bank of England's Quarterly Bulletin of 2023, five authors) is the
  authors': give its readings to them and cite its facts plainly; quote the byline in a row.
- A court's syllabus is the Reporter's, not the Court's: take the facts from the opinion's own statement of the case
  (Trump v. Cook, part I-B, gives the intervals more exactly: less than 30 minutes, two days, three days after that),
  and use the syllabus only for what the opinion does not say (who joined the majority), marked 按判决书前的提要. Quote
  the Reporter's Note on the syllabus's status. Name the Justices, with birth years from the Court's page of its
  members (supremecourt.gov/about/biographies.aspx).
- A statement over a period of years needs its interval: Japan's interest was the lowest of the three only from 2005
  (in 2000–2004 Britain paid less); the caption says “2005 年以后” and the check asserts both sides of the boundary.
- When the same daily series is in an older snapshot (`mof_jgb_curves`), check that the days both copies hold agree
  before using the newer one.
- `said()` counts the numbers of a whole phrase, so a guide item like “（Sims 2016；Cochrane 2023）” also meets the
  semicolon rule: write “与”.
- Rows for persons: match a Library of Congress record by full name and one more fact (Kwarteng's book and seat,
  Hunt's guide and birth date, Warsh's and Cook's nomination hearings) and say so in the 史料说明.
- Chapter 75's review: a comparison of two countries needs the number behind the adjective (Italy's interest “重” was
  lower than the US's); keep a source's next sentence when it qualifies the one quoted (Buiter's “Even then, anomalies
  abound”, Cochrane's “Not all of that spending was inappropriate”, Sims's footnote on the long run); a footnote is
  said to be a footnote; explain every institution at first use (国民保险缴费, 大陪审团, the ECB's Executive Board).

## Chapter 76 (货币等级、制裁与去美元化之争)

- A paper whose first page says it may not be reprinted without permission (Gourinchas, Rey and Govillot 2010, the
  IMES copy) is paraphrased only: no words of it in quotation marks, and the 史料说明 says why. The check asserts that
  the chapter quotes nothing word for word.
- One side of a story may be out of reach (the Central Bank of Russia's site serves only a script shell): say so in the
  史料说明 and use none of that side's data or statements; do not fill the gap from news sites or mirrors.
- When a report gives a change without its interval (the ECB's “$82 billion” in March 2026), compute the change from
  the data for a stated interval and say that the interval is the book's.
- A data file another chapter downloaded the same day (H.4.1, `h41_64`) is reused only after the check asserts the same
  SHA-256.
- The BIS's turnover shares add up to 200% (two currencies in every trade); say “出现在 X% 的成交里”, never “占”.
- Chinese-language primary sources (the PBoC's speech and report): quote at most a few words and paraphrase the rest;
  the licence note in the bibliography says so, and the check asserts it.
- A Library of Congress record without dates in its heading (Mahuad) can still give the birth date in a source note;
  match it to the person by one more fact from another source (the Banco Central del Ecuador calls him president).
- Drop the snapshot rows the text does not use before the review (eleven went here), so `has()` and the anchors see only
  what the text says.
- From the review: when a text is backed by only some of a body's members (25 of 27 heads of the European Council),
  say whose text it is in every sentence that rests on it; count the measures a statement lists before writing "两条".
- An earlier chapter's bold definition (初次收入, Chapter 5) is the definition: restate it, and assert it with a
  statement of that chapter.
- A person a source names (Pan's "前行长周小川") is named in the text; if no record can be matched by a second fact,
  write 生卒年未详 and say in the 史料说明 why a record found was not used.
- A word such as "初步" needs the source's own label; a table of an earlier quarter's revisions is not that label.
- Colours follow STYLE §7 by meaning, not by the chapter before: currencies MONEY, external holdings EXTERNAL. AMBER is
  too close to EXTERNAL to stand beside it, so an EXTERNAL panel has one series.

## Chapter 77 (数字货币：加密资产、稳定币与央行数字货币)

- Check what a source is before citing it by its publisher: the CBN's PDF on the eNaira is Adedipe's signed article
  in the Economic and Financial Review (vol. 60, no. 4, December 2022), not a research department's paper; its
  readings are his, its pages the journal's (PDF page + 170).
- A bulletin or paper may have printed page numbers that differ from the PDF's (BIS Bulletin 69: cover and editor's
  page unnumbered, then PDF page − 2): open the PDF and look before setting the offset.
- A statement signed by several officials (the joint statement of 12 March 2023) names all of them in the text, with
  dates; a new person (Gruenberg) is matched to a Library of Congress record by full name and one more fact (the FDIC
  nomination), and only the heading year is used.
- A law served only in its current, amended text (the Ley Bitcoin after Decreto 199 of 2025): do not list the amended
  articles from memory; say in the 史料说明 that the 2021 wording was not obtained and tell the 2021 intent after the
  regulation of that year.
- Market values the Fed's charts take from a private data source (DeFiLlama): use only the numbers the reports print,
  drawn as written (approximations and lower bounds), and say so in the caption and the 史料说明.
- A two-column Chinese PDF (the PBoC's Financial Stability Report 2026) is read one column at a time
  (`columns` in `verify_web_quotes.py`); pdftotext otherwise reads across the gutter.
- Spanish legal texts write numbers in words (veintisiete, noventa): the check maps the words it needs and asserts
  them like digits.
- From the review: keep a source's causal chain (SVB's after-tax loss, the offering, the loss of confidence, the run;
  the joint statement's legal steps), not only its outcome.
- An example a source gives belongs to the claim it supports (Dai illustrates the BIS's valuation instability, not
  its point on supply).
- Keep the source's degree ("poor substitute" is 远不如, not 不如).
- Read a statute's full asset list before naming what it allows (Treasury bills, notes or bonds of 93 days or less).
- Check the denominators of compared ratios (retail deposits against retail sight deposits) and say which is which.
- A remark is not a concession unless it was made in that debate's context (Bessent).
- Restate an earlier chapter's fact exactly as that chapter states it (Chapter 12's jiaozi and iron coins), and
  assert it with `told()`.
- When the review restores qualifying clauses, add a check that the rows keep them (`clauses()` in check_ch77).

## Chapter 78 (关税、碎片化与供给冲击)

- A Federal Register PDF prints its own page numbers (90 FR 15041 …): set the offset from the first page and check
  the last; the GPO's printing lines in the margins are not part of the text and are never copied.
- A slip opinion has three page series (syllabus, opinion of the Court, each separate opinion); give the check a
  table of parts and their first PDF pages and cite by part and printed page.
- An executive order that amends an earlier one: say which order raised what (EO 14266 tells of the raise of 8 April
  in another order); the Court's opinion is the source for the summary figures (84%, 145%), said so in the text.
- A rate the book computes from two series (customs duties over imports) is the book's: say its numerator, its
  denominator and what is left out (refunds, seasonal adjustment) in the 史料说明, and set it beside the source's own
  rate without claiming the two agree.
- Times in a quotation (12:01 a.m.) are numbers: the value column lists them too.
- A discussion paper whose title page forbids reproduction (CEP DP 1603) is paraphrased only, never quoted.
- A short rule for the guide's “看穿冲击”: checks of Chapters 47 and 55 assert the goal's wording, so the quotation marks
  stay there and nowhere else in the text.
- Delete rows of a data file by parsing it (Python's `ast`, by line numbers), not by a regular expression.
- From the review: read the syllabus's join lists before calling a passage the Court's. A part joined by fewer than
  five Justices (Part III, the Chief Justice with Gorsuch and Barrett) is a plurality; give it its own part in the check,
  and quote the majority's own sentence for the holding. A page header naming the plurality can sit over the end of a
  majority part.
- Read a finding's whole clause before naming its subject: EO 14257's threat is the underlying conditions, and the
  deficits are only “as indicated by”. A section that opens “Except as otherwise provided” is not 一律.
- A date a document sets for its own end is a plan (定在 … 到期), not a fact, unless a later document confirms it.
- Each side of a debate gets its own replies from its own source (the CEA's energy argument and its core-goods
  sentence; Kavanaugh's conclusion), and a later speech's concession is 在同一次讲话里也说, not 已经.

## Chapter 79 (人口、AI 与长期增长)

- A projection series (WPP 2024's medium variant) is a forecast from its publication year on: say where the
  projection starts in the text and on the figure (a grey line at 2024), and say which variant.
- A peak in a projected series need not be the last high: China's working-age population rises again in 2024–2027
  after its 2015 peak. Give two years' values instead of 一直下降, and assert in the check what the text implies
  (the 2015 level is never reached again).
- Two counts of one country (the UN's 1 July population and the NBS's year-end count) differ in scope: state both
  definitions and the gap in the 史料说明, and check the direction they share (both peak in 2021).
- A model the book extends (Chapter 39's simple life-cycle model plus a pension) is the book's derivation: integrate
  it numerically with a library (SciPy's `quad`, with the kink at retirement as a break point) and compare with the
  closed form; never trust the closed form alone.
- An estimate quoted second-hand (Goldman Sachs, Juselius and Takats, Svanberg) is told as the citing paper's
  report (Acemoglu 转述, 按这项研究) and listed in the 史料说明.
- Keep a paper's own figure for a per-year rate when it gives one (Aghion and Bunel report Acemoglu's 0.07 points a
  year); the book's own division (0.066) is a 核对 beside it, not a correction.
- A key term whose first occurrence sits in a quotation of a speaker (人口红利) is still bold at that first
  occurrence; the definition follows in the speaker's words.
- A parenthetical remark of a speaker is told as 她在括号里说; 注说 and the like are on the forbidden list.
- From the review: read a source's direction before calling a sentence a concession (Aghion and Bunel use the
  thirty-year lag of electricity to argue that AI's effect is near, not far). Keep a source's scope: a compositional
  effect is not the general-equilibrium one; a range of GDP goes with the TFP number it was computed from; a study's
  footnoted scope (one job in one firm) stays with it. Keep the comparator of a finding (within a birth cohort; the
  view the speaker answers).

## Chapter 80 (怎样判断一个宏观理论是对的)

- A mutation that changes the text and the script's phrase together (mode B) is caught only by what the script reads
  from the source, not from the text: numbers in words (五分之一, 十分之四, 两年半) need their own check against the
  quotation, and so do the hedges (几乎肯定, 可能, 看来, 约). The check lists each hedge with its row, the English word
  and an anchor of the Chinese sentence, and every sentence that carries the anchor must keep the hedge. Make the
  anchor specific: a generic one (a year, a common word) matches sentences that tell something else.
- A scan whose text layer runs words together is of format `image`: type each quotation with the printed spacing and
  find it on its page once spaces and hyphens are removed from both; say so in the snapshot's notes and in the
  史料说明.
- Slides that build one slide over several PDF pages are cited by the PDF page (the slide number repeats); the
  snapshot's page column gives both.
- A model the book sets up to show a bias (a regression on an endogenous regressor) is checked three ways: the closed
  form, a large-sample regression with a library (SciPy's `linregress` on draws of NumPy's `default_rng`), and an
  optimizer for the claim about its maximum (`minimize_scalar`). The figure's slopes are asserted from the same draws
  and printed in the panel titles.
- A figure drawn from another series than the paper's (the ERP's annual unemployment under Romer and Romer's dates)
  is the book's own figure: say so in the caption, say what it cannot show, and assert in the check the one reading
  the text draws from it.
- Restating an earlier chapter (told()) is word for word: when the earlier chapter's sentence does not fit, rewrite
  the new sentence to match it (Lucas's 1976 claim after Chapter 48) rather than paraphrasing again.
- Forbidden subject frames found in this chapter: 在演讲的结论里说 (now 在演讲末尾总结说) and X 的模型证实了 (now X 建了一个
  模型，证实了).
- After the review (2026-12-18): a debate side is stated with the source's own strength ("more than a fifth", "a major
  source"), not as yes or no; a concession stays attached to the claim it qualifies (Sims's "no doubt still somewhat
  controversial" is about the no-empirical-support argument, not the destructive one).
- A footnote that qualifies a headline number belongs next to it: the 6% of Romer and Romer is the PPI for finished
  goods, and Card and Krueger's result was disputed (footnote 16 of the 2021 background).
- A mutation that changes a sign or a negation in both the text and the script's say() phrase is missed unless a
  separate assertion ties the Chinese words to the source's words: KEPT lists (row, English words, Chinese words,
  anchor), checked like the hedges.

## Chapter 81 (宏观数据的可靠性)

- A table read from a PDF's text layer: quote each row as the layer runs it (the last word or words of the label and
  the figures), say in the snapshot's notes what the columns are, and let the check assert what the table's own
  structure implies (Harrison's table 1: every row shares one NMP and one GNP, printed from the largest; the
  Commission's table 1: the components add up to the revision within rounding).
- A component computed by the book (September less March less military) is drawn as its own segment and the caption
  says it is the book's calculation; the figure's colours follow the caption (grey for what was corrected, amber
  hatched for the one item singled out, green for what stood).
- A told() sentence that does not match the earlier chapter word for word is rewritten to the earlier chapter's
  wording (帝国银行的账上没有单列 MEFO 票据 is not Chapter 30's sentence; the new one is), and the subject the earlier
  chapter gives (日本一般政府的债务, 第一次全国经济普查) is kept.
- An institution first named in a figure's labels (the DIA, William T. Lee) is named in the text before the figure.
- Phrases a document's author asks not to cite (“preliminary draft, please do not cite”) are not used at all, even
  as background.
- From the review: a debate needs each side's main argument, not only its method and the other side's test
  (Bolt and others' "unmooring" and the price-income relationship; Bolt and van Zanden's two tests). A compare box's
  rows must put each witness on the side it tests (satellites and partner data check the official numbers).
- A conditional the source denies (China below subsistence "if growth were unchanged") is followed by what the source
  found (Wu's lower growth), not left as a hypothetical.
- An earlier chapter's pointer to this chapter that the chapter does not take up is removed in the earlier chapter, the
  check's POINTERS list and FORWARD_REFS together.

## Chapter 82 (从宏观到资产价格)

- A model's published output (the ACM term premium, the Cleveland Fed's expected inflation) is data, not an estimate of
  the book: the snapshot keeps the columns as published, the check asserts their identities (y = TP + RNY), and the
  史料说明 says the models are re-estimated, so later downloads may differ.
- A word of the book's calculation that states a direction or a share (涨/降, 从负变正, 全来自, 大半, 高出, a caption's
  在零上下) is generated in the check from the data, not typed in the script's phrase: a mutation that changes it in
  both the text and the script is then caught.
- A told() sentence that is too long with this chapter's key term is split: tell the earlier chapter's words up to the
  comma, then a new sentence with the bold term (Rebelo's sentence of Chapter 53 and 股权溢价之谜).
- A compare box's row of the book's calculation names its data (H.15's monthly average, the model's real rate), and the
  史料说明 says when the two sides are of different frequency (Chapter 3's daily breakeven against a monthly model).
- A reused snapshot of an earlier chapter gets the new chapter in its `used_in`; if the earlier check asserts `used_in`
  exactly, it is changed there to allow it (fiscal75_jgb in check_ch75.py).

- From the review: a debate's reply that the book could not read is told as the critic reports it, with the critic's
  answer next to each point (Lustig and Verdelhan's four grounds after Burnside, his concession on the point
  estimates); a side's answer to the obvious objection (Barro's coefficient of relative risk aversion, 3 or 4 against
  the 10 of Mehra and Prescott) belongs in the debate, not left to the reader.
- A chapter in a handbook can carry page numbers that differ from Crossref's (Mehra and Prescott 2003: Crossref
  889-938, the running heads PDF page + 886); the bibliography gives both, and OFFSETS follows the running heads.
- A text layer that prints θ, = or a ligature as another character (Barro's U+242A and U+2AFD, Burnside's ff as a
  currency sign) is not quoted across those characters: quote the words before, or the number alone, and say in the
  row's note what the printed symbol stands for.
- A model's reading that rests on an assumption keeps the assumption next to the prediction (Barro: "My assumption is
  that ... this type of war raised p and q"; then the model predicts lower bill rates).

## Chapter 83 (综合复盘：三条长弧)

- A synthesis chapter tells most of its facts from earlier chapters: each is told() in the earlier chapter's words
  (高桥's sentence of Chapter 30, the 46.70% of Chapter 1, the 《兑换法》 of Chapter 52), and a fact the earlier chapter
  did not state needs its own source and row (按市值计 175.6%).
- A source in Spanish prints a decimal comma (25,5%): the check reads such quoted numbers with a reading `es`, and
  the fetch script converts INDEC's csv (commas, 'NA') to points when it rebuilds the snapshot, as its notes say.
- A data source that reserves all rights (the BCRA's workbook) gives rows with a value and no quotation: the fetch
  script reads the value from the workbook and the check asserts it; the workbook is not committed, and its metadata
  (a person's name) and the page's telephone number are not copied.
- A claim of duration or rank from a series (“只维持了三年”, “最高的”, “越落越远”, “没有降下来”) is generated in the
  check from the data, not typed in the phrase: the first draft's “1896 年的高点只有一年” was false (1894–1896 were
  the top three years), and the mutation test caught such words only once they were generated.
- A paraphrase anchor narrows to the sentence it supports: an anchor row whose words also appear in a neighbouring
  sentence (ta_demand, cg_educated) let a dropped hedge pass until the anchor phrase was narrowed.
- A date a source gives relative to its own (“el viernes” in an announcement of Monday 14 April 2025) is the book's
  inference (本书的推算), with the weekday asserted in the check.
- From the review: a heading must hold over its whole span (日本：借本币的一百五十年 was false, Japan borrowed in
  sterling from 1899); a crisis that earlier chapters read two ways (2001: fiscal in Chapter 52, dollar liabilities
  in Chapter 61) gets both readings wherever the synthesis names its cause, in the text, the boxes and the table.
- From the editor's round: a government's account of its own success (the Ministry's “gracias a las políticas…”) is
  told as its own account, and a cost the chapter cannot source (recession, poverty) is said to be left out in the
  史料说明 rather than passed over; an estimate its author calls an upper bound keeps the word (上限).

## Chapter 84 (展望：下一场“解释不了的危机”会从哪里来)

- An outlook chapter separates forecasts (a most likely path with a stated error: the SEP's 70%, the United Nations'
  95% interval) from scenarios (no probability: the NGFS says its scenarios are neither predictions nor forecasts, and
  the United Nations' high, low and constant-fertility variants). The check asserts what each variant is from the
  data (the medium equals the median; the high and low variants' fertility; the constant variant holds each country's
  rate of 2023), and the text says only what the data show.
- A source that was retracted (Kotz et al., used by NGFS Phase V) is told with the critics' Matters Arising, the
  authors' own retraction note (what they corrected, the wider range, “too substantial for a correction”, their
  intended resubmission) and the user's notice: the authors' account sits next to the critics'.
- A watch list is a table of numbers other chapters already state; each cell is told() in that chapter's words, so
  the list changes when those chapters are revised.
- The bibliography block names each PDF's unnumbered pages separately (不编页码的 PDF 第 N 页与…), as the snapshot's
  juan column has them.
- From the review: a source's numbers that name scenarios (NGFS's 2% for Net Zero 2050 and 5% for Current Policies)
  are not a range; a loss figure keeps its scope (chronic physical risk, against a baseline without climate change);
  two estimates of different measures (cumulative TFP over ten years, yearly total productivity) are not set as one
  range in a table; a source's "contributed to" is one cause (一个原因), not the cause; "seems likely" keeps 很可能.
- From the editor's round: a conclusion that its authors qualify (Rose and Spiegel's "with the caveat that the data …
  represent only early evidence") carries the qualification in the same place; a compare-box cell that retells an
  earlier chapter is built in the check from that chapter's words, or a change to the cell and the script together
  passes.

