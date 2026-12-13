# Chapter 52 (`ch:hyperinflation`): the editor's research record (2026-12-13)

Chapter 52 was written by the editor in the same project thread as Chapters 49–51, started while Chapter 51 was in
review (the author, 2026-12-13: “审稿同时开始下一章”“在同一个thread”“之后都这样错开做”). It is the last chapter of
Part 7 and of the third volume (第 3 分册, Chapters 35–52); the author asked to pause after that volume (“第三卷写完后
暂停”), so no chapter was begun while it was in review. Documents were downloaded by shell with the User-Agent of
`data/fetch/verify_web_quotes.py` (“Mozilla/5.0 (X11; Linux x86_64) finance-study quotation check”), except the IMF's
and FRASER's files, which answer only `curl/8.5.0` (the `user_agent` of their entries), each into its own directory
of the session's scratchpad, and read with poppler tools; nothing downloaded is committed. The SHA-256 of every
document is in `data/snapshots/hyper_facts.json` (`sources`) and in the `documents` of `hyper_weo.json`,
`hyper_wdi.json` and `hyper_ipca.json`; `data/fetch/hyper52.py` fetches them again, compares and runs the check.

## 1. Sources and how each was read

| key | what | read how |
|---|---|---|
| ds21060 | Bolivia, Decreto Supremo 21060 of 29 August 1985, the text Bolivia filed with the WTO's import licensing site (45 pages, with the index of the Gaceta Oficial) | text layer, by PDF page; articles 1, 2, 41, 42, 55, 75, the considerandos and the signature |
| boughton2001 | Boughton, *Silent Revolution* (IMF, 2001), chapters 10 and 11, the same files as Chapter 51 | text layer; printed page = PDF page + 414 and + 476; the IMF's edition prints ½ and ¼ as “!/2” and “!/4”, kept in the quotations and listed as misreadings |
| boughton2012 | Boughton, *Tearing Down Walls* (IMF, 2012), chapter 9 | text layer; printed page = PDF page + 408; Menem, Bonex, Collor, Cavallo and the Convertibility Law, Cardoso and the Real |
| ley23928, lei9069 | Argentina's Ley 23.928 (1991) and Brazil's Lei 9.069 (1995), the original texts on the Ministry of Justice's and the Chamber of Deputies' sites | web pages, by article |
| kiguel1992 | Kiguel and Liviatan, “When Do Heterodox Stabilization Programs Work?”, *WBRO* 7(1), 1992 | World Bank scan; the text layer runs words together and misreads letters, so each quotation was typed from the page image and found in the layer with spaces and hyphens removed (the corrections are listed in the notes) |
| easterly1992 | Easterly, Mauro and Schmidt-Hebbel, “Money Demand and Seignorage-Maximizing Inflation”, WPS 1049, 1992 | the same; the sentence on the six countries without a Laffer curve (PDF p. 21) only on the image |
| boi1985 | Bank of Israel, *Annual Report 1985*, chapter I | the same; the layer swaps letters (“pirce”) |
| goodfriend1979 | Goodfriend, Richmond Fed Working Paper 79-5 (FRASER scan) | the text layer is unreadable; every quotation and every number of Tables 1–3 typed from the page image; the tables print the coefficients as negatives, and the chapter writes α > 0 as his text does |
| mnb2016 | Magyar Nemzeti Bank, *70 Years of the Forint* (2016): the foreword and chapter II (Eperjesi, Horváth, Vajda) | text layer; printed page = PDF page − 2 |
| koech2011 | Koech, “Hyperinflation in Zimbabwe” (Dallas Fed, 2012), the same file as Chapters 1 and 26 | text layer; Table 1 (after Bernholz 2003, Table 2.1) |
| imfpr19189, imfpr19355 | IMF press releases 19/189 and 19/355 on Zimbabwe (2019) | web pages |
| weo2026 | IMF DataMapper API v1: PCPIPCH and GGXCNL_NGDP (WEO, October 2026) and the list of indicators; the IMF's copyright and terms | JSON; the answer holds every country, and the fetch script keeps eight; the terms let users download and republish Data with attribution, but forbid bulk automated download without permission, so each file was fetched once |
| wdi52 | World Bank WDI API v2: NY.GDP.DEFL.KD.ZG for Argentina, 1975–2000; FP.CPI.TOTL.ZG for Israel, 1979–1986 (added after the review, to check the WEO's 1980); the metadata of both (CC BY 4.0) | JSON |
| ibge1737 | IBGE SIDRA API, table 1737, variable 63 (IPCA, monthly change), 1980–2000; IBGE's open data plan 2018–2019 | JSON; PDF pp. 8 and 47 of the plan |
| loc52 | LC Name Authority File: Paz Estenssoro, Alfonsín, Menem, Collor, Cavallo, Cardoso | MADS/RDF JSON |

Rows of other snapshots cited again (their own scripts check them): Sargent (1982) and Fischer, Sahay and Végh (2002)
from `weimar_facts`; Koech's Table 1 and his sentence on what Zimbabwe lost (`ko_wiped`) from `intro_facts`; Boughton's 23,500%, Bulow and Rogoff's “early 1986” and
Sachs's August 1985 from `latamdebt_facts`. Each of those snapshots now lists 52 in `used_in`.

## 2. Decisions taken while writing

- **Cagan's own book was not obtained.** His definition is given through Fischer, Sahay and Végh (Chapter 26) and
  Koech; his α through Goodfriend's Table 2, which names Cagan's Table 3, p. 43; Sargent's 1977 estimates through
  Goodfriend's Table 3. The example takes Germany's α = 5.46 and exp(γ) = 1 as teaching inputs.
- **Log and simple rates.** The model's π is a log rate; every rate the text prints is converted to a simple monthly
  rate (`simple()` in the check), and the paths of the deeper box start at 30% and 70%, one on each side of the high
  steady state (55.1%). With β = 0.1 the path from 70% explodes (solve_ivp stops it at a log rate of 3).
- **The Hanke–Krus table was not used.** cato.org's copy is behind Incapsula, which counts as a refusal; the
  Wikimedia and Scribd copies and the table the MNB volume reproduces were not used either. Koech's Table 1 (after
  Bernholz) is the chapter's table.
- **Several measures of one inflation.** Bolivia: Boughton's 23,500% for the twelve months before the new government,
  Sachs's 24,000% for August 1985, the WEO's annual average 11,749.6% for 1985; Bulow and Rogoff's “early 1986” and
  the decree agree by Cagan's end only if the relapse at the end of 1985 went above 50% a month, which no monthly
  data in hand can show, so the 史料说明 says the dates possibly agree (changed after the review). Hungary
  1946: the chapter's “within 11 hours” against the foreword's “every 15 hours”; a fall of 348.46% in a day gives
  about 11.1 hours. Brazil: the IPCA rose 4.77% in March 1986, where Boughton says prices were more or less unchanged
  in March and April. All in the 史料说明.
- **Argentina's consumer prices.** The WEO of October 2026 starts Argentina in 1998, so the figure and the text use
  the World Bank's GDP deflator for Argentina.
- **Israel 1980.** The WEO gives 316.6% where the World Development Indicators give 131.0% (1981–1985 agree within
  3 points; the reviewer flagged the jump). The figure draws Israel from 1981 and the 史料说明 gives both numbers;
  `check_ch52.py` asserts the disagreement and the agreement.
- **Persons.** Menem's LC record says “probably 1930, possibly 1935”; the book writes 1930 and says so.
- **Network.** Not retried: NBER (all sites), minneapolisfed.org (403: Darby 1984, Miller and Sargent 1984), CEPAL
  (403), aeaweb. Read only through others: Végh (1991) through Koech; Bruno and Fischer, Kiguel (1989) and Rodríguez
  (1991) through Easterly et al. and Kiguel and Liviatan; Khan (1975) through Goodfriend; Bernholz (2003) through
  Koech.

## 3. Handed on

- Chapter 53: the closing question “衰退会不会只是经济对技术冲击的最优反应？”.
- Chapter 59: Poland 1989–1990 and the former Soviet area; Chapter 75: who sets the price level when the debt is high
  (FORWARD_REFS).
