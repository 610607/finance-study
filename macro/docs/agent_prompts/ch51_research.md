# Chapter 51 (`ch:latamdebt`): the editor's research record (2026-12-13)

Chapter 51 was written by the editor in the same project thread as Chapters 49 and 50, started while Chapter 50 was
in review (the author, 2026-12-13: “审稿同时开始下一章”“在同一个thread”“之后都这样错开做”), so this file records the
research after the fact, as for Chapters 48–50. Documents were downloaded by shell with the User-Agent
"Mozilla/5.0 (X11; Linux x86_64) finance-study quotation check" into the session's scratchpad, each in its own
directory, and read with poppler tools; the Brookings scans, whose text layer runs words together, were searched
with spaces and hyphens removed and the quotations read on page images rendered with pdftoppm. Nothing
downloaded is committed. The SHA-256 of every document is in `data/snapshots/latamdebt_facts.json` (`sources`),
`latamdebt_rates.json` and `latamdebt_wdi.json`; `data/fetch/latamdebt51.py` fetches them again, compares and runs
the check.

## 1. Sources and how each was read

| key | what | read how |
|---|---|---|
| boughton2001 | Boughton, *Silent Revolution: The IMF 1979–1989* (IMF, 2001): front matter and chapters 6, 7, 8, 10, 11 and 12 | the IMF's PDFs, text layer; printed page = PDF page + the offset of each chapter file (265, 280, 318, 414, 476, 537); Mexico 1982 (ch. 7), Chile (ch. 6), concerted lending, the Baker and Brady plans (ch. 10, 11), the retrospective on liquidity and solvency (ch. 12) |
| fdic1997 | FDIC, *History of the Eighties*, vol. I, ch. 5 “The LDC Debt Crisis” | text layer; the debt figures, LIBOR, Burns, Seidman, the OCC's ruling, the provisions and the forbearance |
| simsromero2013 | Sims and Romero, “Latin American Debt Crisis of the 1980s”, Federal Reserve History (2013) | web page; the Board's website policy as a row |
| krugman1988 | Krugman, “Financing vs. forgiving a debt overhang”, *JDE* 29(3), 1988 | the RePEc abstract only (RePEc says it is borrowed from another version); the NBER working paper was refused |
| brady1989 | Brady's remarks of 10 March 1989, Treasury press release NB-169 (FRASER scan) | text layer |
| dalejandro1984, krugman1984 | Díaz-Alejandro, “Latin American Debt: I Don't Think We Are in Kansas Anymore”, *BPEA* 1984(2), with Krugman's comment | Brookings scan, read on page images |
| sachs1985, sachs1986, sachs1988 | Sachs, *BPEA* 1985(2), 1986(2), 1988(2) | Brookings scans, read on page images; Table 4 of 1985 for the Korea–Brazil box |
| bulowrogoff1988 | Bulow and Rogoff, “The Buyback Boondoggle”, *BPEA* 1988(2) | Brookings scan, read on page images |
| dalejandro1985 | Díaz-Alejandro, “Good-bye financial repression, hello financial crash”, *JDE* 19 (1985) | a copy of the journal pages on a University of Vermont course page, text layer |
| h15data | Federal Reserve H.15: six-month eurodollar deposit rate and federal funds rate, annual averages | the data of `latamdebt_rates` |
| wdi51 | World Bank WDI (v2) and the WDI Database Archives of April 1999 (source 57): debt, exports of goods, services and primary income, debt service, GDP per capita, gross capital formation | the data of `latamdebt_wdi`; the metadata and CC BY 4.0 licence as rows |
| loc51, gnd51 | LC Name Authority File (de Larosière, Díaz-Alejandro, Sachs, Krugman, Bulow, Brady, Baker, Pinochet, Wriston, Robichek, Seidman, Regan, Juárez, López Portillo); GND for Silva Herzog | JSON and MARC XML |

## 2. Decisions taken while writing

- **Notation.** `eq:latamdebt-dynamics` divides Chapter 50's equation by this year's dollar exports, $d_{t+1} =
  \frac{1+i}{1+x}d_t - n_t$, and assumes the debt changes only with the current account (no reserves, no capital
  flight in the identity); the reviewer asked for both to be said, and they are.
- **Two bases for the same ratio.** Sachs's Table 4 (DRI debt, IFS exports) and the World Bank archive give Korea's
  1981 debt-export ratio as 76.6% and 124.1%; the compare box reports both (a quarter or two-fifths of Brazil's) and
  the 史料说明 says the cause is not found.
- **Chile's fall.** Díaz-Alejandro's real GNP fell about 14% in 1982; WDI's real GDP fell 11.5%. Both are given, with
  a clause that GNP subtracts the net factor payments abroad (the book's reading).
- **What was not obtained.** The NBER (all of its sites) and CEPAL refused automated visits; they were not
  retried. Robichek's speech of January 1980 is read only through Díaz-Alejandro and Boughton.

## 3. Handed on

- Chapter 52: Bolivia's hyperinflation from April 1984 (Sachs 1988); Bulow and Rogoff date its end “early 1986”,
  which Chapter 52 squares with the decree of 29 August 1985 (FORWARD_REFS).
- Chapter 58: forbearance; Chapter 61: Mexico 1994; Chapter 69: bond exchanges and holdouts.
