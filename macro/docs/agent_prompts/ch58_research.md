# Chapter 58 (`ch:japanbubble`): the editor's research record (2026-12-15)

Chapter 58 was written by the editor in the same project thread as Chapters 49–57 (the author, 2026-12-13:
“审稿同时开始下一章”“在同一个thread”“之后都这样错开做”; 2026-12-15 05:46 UTC: “接着写两章”, so Chapters 58 and 59, then
stop). Documents were downloaded by shell with plain curl, each into its own directory of the session's scratchpad, and
read with poppler tools (PDF), as page images where the text layer fails, or as HTML, JSON or CSV; nothing downloaded
is committed. The SHA-256 of every document is in `data/snapshots/japanbubble_facts.json` (`sources`) and in the five
data snapshots (`documents`); `data/fetch/japanbubble58.py` fetches them again, compares, finds each quotation on its
page, rebuilds the data files and runs the check.

## 1. Sources and how each was read

| key | what | read how |
|---|---|---|
| plaza_58, louvre_58 | The Plaza communiqué (22 September 1985) and the Louvre statement (22 February 1987), G8 Information Centre, University of Toronto | HTML; the pages' contact line (an e-mail address) is not quoted |
| okina_58 | Okina, Shirakawa and Shiratsuka, “The Asset Price Bubble and Monetary Policy”, *Monetary and Economic Studies* 19 (S-1), 2001 (IMES) | text layer; printed page = PDF page + 394; the authors' e-mail lines on PDF p. 1 not quoted; Mieno (2000) and Bernanke–Gertler (1999), Kent–Lowe (1997) only through this paper |
| nakaso_58 | Nakaso, “The financial crisis in Japan during the 1990s”, BIS Papers No 6, October 2001 | text layer; printed page = PDF page − 6; the cover and inside cover read for the date and the BIS notice; the publications@ line not quoted; Hutchison and McDill only through his references (1998 working paper, revised July 1999; his text spells the name “Hutchinson”) |
| chk_58 | Caballero, Hoshi and Kashyap, “Zombie Lending and Depressed Restructuring in Japan”, *AER* 98(5), 2008 (MIT department copy) | text layer; printed page = PDF page + 1942; the author e-mail footnote on PDF p. 1 not quoted; Hoshi and Kashyap (2004) only through its reference list |
| koo_58 | Koo, “The world in balance sheet recession”, *real-world economics review* 58, 2011 | text layer; printed page = PDF page + 18; his 2009 book only through the source line of Exhibit 17 |
| krug_58 | Krugman, “It's Baaack”, *BPEA* 2:1998 (Brookings) | the text layer runs some words together: quotations only where they match word for word (SQUASHED in the check); printed page = PDF page + 136 |
| bern_58 | Bernanke, “Some Thoughts on Monetary Policy in Japan”, 31 May 2003 (Federal Reserve Board) | HTML; public domain |
| riks_58 | Bäckström, “The Swedish Experience”, 29 August 1997 (Riksbank web archive) | HTML; the registry address not quoted |
| pfr_58 | FSA, “Program for Financial Revival”, provisional translation, 30 October 2002 | text layer; printed page = PDF page |
| fsaterms_58, bojterms_58, bojapi_58 | The FSA's terms (PDL 1.0), the Bank of Japan's terms and the notice on its API | HTML and PDF; the e-mail lines not quoted |
| nomura_58 | Nomura's China Investor Forum, the keynote speaker's biography (Koo) | HTML |
| loc_mieno58, loc_koo58, loc_backstrom58 | Library of Congress name authority records | MADS/RDF JSON |
| `japanbubble_boj` | Bank of Japan Time-Series Data Search, API (`getDataCode`), FXERM07 (yen per dollar, monthly average) and MADR1M (the official discount rate, end of month), 1980–2000 | CSV, fetched with the user agent `curl/8.5.0`; MADR1M shows exactly ten changes in 1986–1990 |
| `japanbubble_fof` | Bank of Japan Flow of Funds, annual by fiscal year, financial surplus or deficit of corporations, government, households and the rest of the world, FY1981–2025 | CSV from the same API; the break between the 1993 SNA (to FY2004) and the 2008 SNA (from FY2005) kept in a `basis` column |
| `japanbubble_land` | The Japan Real Estate Institute's urban land price index of commercial land (six largest cities; all urban), as reported to the BIS (WS_CPP), end of March and September, 1980–2025 | CSV from the BIS API; Chapter 46's BIS terms |
| `japanbubble_fsa` | FSA, the status of non-performing loans at the end of March 2006 (release of 8 August 2006), tables 1 and 5 | the table's PDF; notes 1–4, 10 and 11 checked word for word (NFKC, spaces removed) by the fetch script |
| `japanbubble_ameco` | AMECO OVGD (real GDP) and PVGD (deflator), Japan and Sweden | Chapter 50's archive (files of 24 November 2026), AMECO6.TXT |

Reused rows: Krugman's record (Chapter 51), Bernanke's (28), Takahashi Korekiyo's dates (30), Prescott's (49),
Hayashi–Prescott's abstract and Kawamoto (53), AMECO's unemployment rates (57's `labor_ameco`), AMECO's licence (50),
the BIS terms (46).

## 2. Refused or not obtained (not retried, no mirrors)

- The Nikkei 225 site (indexes.nikkei.co.jp, 403): no original stock price series; the stock numbers follow Okina et
  al. and Caballero et al. (said in the 史料说明).
- The Deposit Insurance Corporation (www.dic.go.jp, 403); the Ministry of Foreign Affairs' and the Cabinet's 2002 pages
  (403, 404); the NDL search (no answer); RIETI event pages (403); FRASER (502).
- Hoshi and Kashyap (2004) (JEP, the AEA refuses) and Koo's 2009 book; Hayashi and Prescott (2002): the abstract only
  (Chapter 53's row).
- FRED and ALFRED not used.

## 3. Decisions

- People of earlier chapters keep their earlier form: Bernanke “伯南克（Ben Bernanke，1953— ）” as in Chapter 28.
- The FSA's risk management loans change definition in March 1996 (note 10) and, by the book's reading, in March 1998
  (the notes do not say what the later figures include): the text says 本书的解读, `fig:jb_banks`(b) draws both lines.
- Before March 1996 the table's all-bank figures are the major banks' alone: `fig:jb_banks`(b) does not draw them, and
  the check asserts that they are equal.
- Koo says the deficit rose from 22 to 38 trillion yen, “68%”; the two integers give 73% (said in the 史料说明, with the
  other inconsistencies of the sources).
- The flow of funds shows corporations in deficit in every fiscal year 1981–1993 and in surplus in every year
  1998–2004, but in deficit again in FY2005, FY2006 and FY2020; the text says “到 1998—2004 财年才年年还债”.
- The yield-spread formula (`eq:japanbubble-spread`) writes out Okina et al.'s definition (the long rate minus the
  earnings yield equals expected growth minus the risk premium) with the constant-growth price; the check tests the
  identity at three parameter sets and the two claims the text makes of it.
