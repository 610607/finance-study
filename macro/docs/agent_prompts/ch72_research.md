# Chapter 72 (`ch:chinacredit`): the editor's research record (2026-12-17)

Chapter 72 was written by the editor in the same project thread as Chapters 49–71 (the author, 2026-12-13:
“审稿同时开始下一章”“在同一个thread”“之后都这样错开做”; 2026-12-17 00:11 UTC: “继续往下写”, no stop point given),
begun while Chapter 71 was in review. Documents were downloaded by shell with plain curl (no browser user agent), each
into its own directory of the session's scratchpad, and read with poppler tools (PDF), as text with the tags removed
(HTML) or as JSON (records); nothing downloaded is committed. The SHA-256 of every document is in
`data/snapshots/chinacredit_facts.json` (`sources`); `data/fetch/chinacredit72.py` fetches them again (or reads the
cache with `--offline`), compares, finds each quotation of a PDF on its page and runs `verify_web_quotes.py` and the
check. The BIS series are fetched by `data/fetch/bis_china_credit.py` (the SHA-256 of each response in the notes of
its three snapshots and in the item bis2026).

## 1. Sources and how each was read

| key | what | read how |
|---|---|---|
| brief15_72 | the transcript of the PBoC's briefing of 13 August 2015 (Yi Gang, Zhang Xiaohui) | SAFE Shanghai's page of 26 August 2015, HTML as text; SAFE's legal statement allows only licensed non-commercial reprinting (Chapter 5's precedent): short quotations, the page not committed or distributed |
| pbc05_72 | PBoC announcement 2005 No. 16 (21 July 2005) | the PBoC's page (curl -L) |
| pbcpar_72 | the central parity of 11 August 2015 | the PBoC's page |
| cm16_72 | chinamoney's special commentator, 7 January 2016 | chinamoney's page |
| mpr15_72 | the PBoC's Monetary Policy Report, 2015 Q3 (6 November 2015) | the PBoC's PDF; printed page = PDF page − 6; the cover (PDF p. 1) for the authors |
| xh08_72 | Xinhua, 9 November 2008, on the State Council meeting of 5 November | the Ministry of Finance's repost (the gov.cn pages of 2008 return 404); full-width digits read after NFKC |
| bhs16_72 | Bai, Hsieh and Song, “The Long Shadow of China's Fiscal Expansion”, BPEA Fall 2016, with Obstfeld's and Tesar's comments and the general discussion | the Brookings PDF; printed page = PDF page + 128; the affiliations and the ACKNOWLEDGMENTS (PDF p. 35) not quoted |
| cchs19_72 | Chen, Chen, Hsieh and Song, “A Forensic Examination of China's National Accounts”, BPEA Spring 2019, with Dollar's and Xiong's comments and the general discussion | the Brookings PDF; printed page = PDF page + 76; the Conflict of Interest Disclosure (PDF p. 1) not quoted |
| fhs19_72 | Fernald, Hsu and Spiegel, “Is China Fudging Its GDP Figures?”, FRBSF WP 2019-19 | the FRBSF PDF; the abstract on PDF p. 2, printed page = PDF page − 2 from PDF p. 3; the footnote of thanks and e-mails (PDF p. 2) not quoted |
| nbsppi_72, nbscpi_72 | the NBS releases of 9 December 2026 on November's PPI and CPI, with their notes (definitions, coverage, method, base) | NBS pages |
| nbs1609_72, nbs16_72, nbs2603_72, nbs25_72 | NBS statisticians' readings of September 2016, of 2016, of March 2026 and of 2025 | NBS pages |
| mof21_72, mof25_72 | the Treasury Department of the Ministry of Finance, fiscal revenue and spending in 2021 and 2025 | MOF pages |
| mof24_72 | the press conference of 8 November 2024 (Lan Fo'an), the MOF's transcript of 9 November | the MOF's mobile page, GB2312, read as gb18030 (the new “encoding” key of `verify_web_quotes.py`) |
| loc_yigang72, loc_wen72, loc_li72 | the Library of Congress name authority records of Yi Gang (b. 1958), Wen Jiabao (b. 1942) and Li Keqiang (1955–2023) | id.loc.gov JSON; Zhang Xiaohui and Lan Fo'an were searched (id.loc.gov suggest2) and not found: 生卒年未详 |

Data: BIS total credit statistics for China (WS_TC: total, private, household, corporate at market value; government
at nominal value), selected residential property prices (WS_SPP, real and nominal, 2010 = 100) and the daily
renminbi per dollar for August 2015 (WS_XRU); Chapter 5's `bis_fx` (monthly rate, NEER, REER) and
`wb_external_annual` (reserves, CPI) are reused (`used_in` now names 72). The NBS database (data.stats.gov.cn) refused
access (WAF 403), so no monthly PPI or CPI series is drawn; the numbers come from the releases.

`data/fetch/verify_web_quotes.py`: a source may name its `encoding` (default UTF-8); the fetch scripts of Chapters
69–71 still pass offline.

Other chapters' sentences (Ch 2, 3, 5, 29, 37, 43, 59, 62, 64, 71) are checked against their text; the forward pointer
to Ch 74 against the plan's PPI note.

## 2. Decisions

- **Order**: the opening is the PBoC's briefing of 13 August 2015 (the central parity, Zhang's 3% gap, Yi's example of
  10 August, the “综合协调的框架”) with Ch 37's trilemma for the question; the world (Ch 59's unification of 1994, the
  reform of 21 July 2005 and its two rules, `eq:chinacredit-band`, the effective rates checked on BIS, current-account
  convertibility, Ch 62's investment and saving, Ch 64's Lehman); the stimulus and the financing vehicles (Xinhua's
  ten measures, Bai–Hsieh–Song, the soft budget constraint of Ch 43 and Ch 59, BIS credit, `fig:chn_credit`); the
  exchange rate and capital controls (Yi's three parts of the fall of the reserves, the risk reserve on forward sales,
  compare boxes 三角的两个角 and 两次汇改, chinamoney's 33 points, `ex:chinacredit-parity`, `fig:chn_fx`); property
  and local finance (Ch 71's housing, BIS household debt and house prices, land-sale revenue, case box 中国 · 2024 ·
  化债, `ex:chinacredit-debt`); data (PPI after the author's note of 2026-11-09, compare box CPI vs PPI, Ch 2's and
  Ch 29's wholesale prices as PPI's forerunner, the two long PPI falls, CCHS 2019, FHS 2019); two debates; 史料说明;
  legacy; the ending hands Chapter 73 its question.
- **Yi's example**: “当前的收盘价比如是在 6.21” is an example (他举的收盘价); the 1000 points and the 1.6% are the
  book's arithmetic; Zhang's “约 3%” is a cumulative gap and is said to differ in measure.
- **Reserves**: Yi's 3.99 − 3.65 is 3400 hundred-million dollars, he said “大数降了 3000 亿” and later “美元少了 3000
  多亿”; the text gives the difference (本书的计算) and uses “3000 多亿” in the box, the legacy and the takeaway.
- **Effective rates**: BIS's indices begin in January 1994; January 1994 to July 2015 gives 71.4% and 98.7%, Yi's 71%
  and 98% with the decimals dropped (said so).
- **BIS credit**: households and firms jump at 2007-Q1 (+7.4 and −5.3 points, the private total +1.6): a change of
  classification, no BIS note found; text and figure start in 2007 and the 史料说明 says why. The government series is
  at nominal value, the others at market value (caption).
- **PPI**: defined from the NBS's notes; the 54 months (March 2012 to August 2016) and 41 months (October 2022 to
  February 2026) counted by the check. 2015's −5.2% is the book's arithmetic from 2016's −1.4% and 3.8 points. Core CPI
  is “扣除食品和能源价格的核心CPI” from the March 2026 reading.
- **Debates**: the long shadow (Bai–Hsieh–Song's “is likely an important force” against Obstfeld and Tesar; Bai, Hsieh
  and Song's earlier hedge marked 已经; Hsieh's replies in the general discussion marked 据纪要的转述; Cohen; Obstfeld's
  and Tesar's own concessions); how much growth was overstated (CCHS's 1.8 points against Dollar's two approaches and
  robust 1 point; Dollar's own concessions; Hsieh's reply on rebates, which does not name Dollar, marked as such).
- **Persons**: Yi Gang, Wen Jiabao and Li Keqiang with the Library of Congress's dates; Zhang Xiaohui and Lan Fo'an
  生卒年未详 (search described in the 史料说明); Bai, Hsieh, Song, Obstfeld, Tesar, Cohen, Chen, Dollar, Shambaugh,
  Fernald, Hsu and Spiegel without dates. The NBS statisticians are not named in the text (the institution speaks);
  the bibliography gives the department.
- **Readability**: dec2 2.0 per thousand (over the advisory 1): exchange rates are given to two decimals as the sources
  print them (6.11, 6.21, 8.11, 8.28) and the parity of 11 August to four; the book's own rates are rounded (6.21,
  6.40, 6.9, 7.3).

## 3. Not obtained or not read

The NBS database (WAF 403): no monthly PPI/CPI series. The gov.cn pages of 2008 (404). The Wikileaks cable FHS cite.
Song, Storesletten and Zilibotti (2011) and Rogoff and Yang (2021) from the plan's candidates were not used. Where the
BIS classifies the debt of the financing vehicles was not found. The 史料说明 says so.
