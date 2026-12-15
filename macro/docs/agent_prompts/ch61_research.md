# Chapter 61 (`ch:emcrises`): the editor's research record (2026-12-15)

Chapter 61 was written by the editor in the same project thread as Chapters 49–60 (the author, 2026-12-13:
“审稿同时开始下一章”“在同一个thread”“之后都这样错开做”; 2026-12-15 10:00 UTC: “往下写五章”, so Chapters 60–64, then
stop), begun while Chapter 60 was in review. Documents were downloaded by shell with plain curl, each into its own
directory of the session's scratchpad, and read with poppler tools (PDF), as page images where the text layer fails,
with Tesseract where a scan has no text layer, or as JSON; nothing downloaded is committed. The SHA-256 of every
document is in `data/snapshots/emcrises_facts.json` (`sources`) and `data/snapshots/em_bis_fx.json` (`documents`);
`data/fetch/emcrises61.py` fetches them again, compares, finds each quotation on its page, rebuilds `em_bis_fx.csv`
(with `--write`) and runs the check.

## 1. Sources and how each was read

| key | what | read how |
|---|---|---|
| bis95_61 | BIS, 65th Annual Report (June 1995), chapter VII, the section on the Mexican crisis | scan with a character-recognition layer: format `image`, each quotation typed from the page and found in the layer once spaces and hyphens are removed; printed page = PDF page − 7 |
| bis98_61, bis98img_61 | BIS, 68th Annual Report (June 1998), chapters III and VII (the chronology of the Asian crisis, Korea, the rupiah's band, Table VII.8) | text layer; two sentences with printed fractions (6½, ±2¼) read on the page images (rule `frac`); printed page = PDF page − 8 |
| bis99_61, bis99img_61 | BIS, 69th Annual Report (June 1999), chapters III and VIII (Hong Kong's “double market play”, the chronology, the two poles) | text layer prints the per cent sign as '0/0', read as '%'; printed page = PDF page − 8 |
| bis02_61, bis02img_61 | BIS, 72nd Annual Report (July 2002), chapter III, the box on Argentina | text layer; '4½' read on the page image; printed page = PDF page − 10 |
| hkl_61 | HKMA, “The Linked Exchange Rate system of Hong Kong” (slides, undated, charts to 2015) | text layer; the boxes of the flow charts in the layer's order; slide = PDF page |
| kr99_61, kr99img_61 | Krugman, “Balance Sheets, the Transfer Problem, and Financial Crises”, *ITPF* 6 (1999), the copy at the Stone Center (CUNY) | text layer; the equations typed from the page; printed page = PDF page + 458; the author line of p. 1 left out |
| obst94_61, obst94img_61 | Obstfeld, “The Logic of Currency Crises” (1994), the author's scan at Berkeley, as Chapter 60 | no text layer: quotations checked against a Tesseract reading (pdftoppm -r 300 -gray, tesseract -l eng); §1.2's equations (4)–(9) typed from the page; printed page = PDF page + 188 |
| rs98_61 | Radelet and Sachs, “The East Asian Financial Crisis”, *BPEA* 1998(1) (Brookings) | text layer runs words together: format `image`, as Chapters 51 and 59; Table 5's lines matched in the -layout text; printed page = PDF page |
| stv96_61 | Sachs, Tornell and Velasco, “Financial Crises in Emerging Markets: The Lessons from 1995”, *BPEA* 1996(1) | as rs98_61; printed page = PDF page + 146 |
| eh99_61 | Eichengreen and Hausmann, “Exchange Rates and Financial Fragility” (Jackson Hole, 1999), the KC Fed's PDF | text layer; printed page = PDF page + 328; the bibliography's NBER URL of Chapter 5 not fetched |
| co02_61 | Chiodo and Owyang (2002), FRASER's file of the whole issue, the file of Chapter 1 | text layer; printed page = PDF page |
| xref_krugman61 | Crossref record of DOI 10.2307/1991793 (Krugman 1979) | JSON; the article itself not read |
| bisxru{mx,th,id,kr,my,ph,hk,ru,ar}_61 | BIS Data Portal, WS_XRU daily rates against the dollar, 1994–2002 (SDMX API, CSV) | `em_bis_fx.csv` |

Reused: Chapter 1's `intro_facts` (Chiodo and Owyang on Russia), Chapter 60's `euro_facts` (Obstfeld's second model and
the Banque de France's permission), Chapter 46's `floating_facts` (the BIS's terms and the Data Portal's legal page).

## 2. What could not be had or was not used

- Krugman (1979) itself: only its Crossref record; the journal and pages from Krugman (1999)'s references, the model
  from Obstfeld (1994) §1.2 (said in the 史料说明).
- Flood and Garber (1984): Crossref answered 429 twice; not retried, not cited.
- Obstfeld (1996, *EER*), a PLAN candidate, was not used; the 1994 paper carries both models.
- NBER, imf.org, minneapolisfed.org and the other hosts refused in earlier chapters: not tried again.
- Sachs, Tornell and Velasco's regressions are not re-run; the chapter cites their result only.

## 3. Inconsistencies between the sources (all in the 史料说明)

- Thailand's current-account deficit of 1996: the BIS 1998 says 8% of GDP, Krugman (1999) about 10%.
- The won's float: the BIS 1998 chronology gives 16 December 1997, the 1999 chronology 6 December.
- The rouble's float: Chiodo and Owyang's text 17 August 1998, their chronology 2 September; the BIS 1999 records the end
  of support on 1 September.
- The rupiah's low: the BIS 1998 says beyond 15,000 per dollar in late January 1998; the Data Portal's daily averages
  give 13,600 on 26 January as January's weakest day and 15,250 on 17 June as the year's (the book's check).
- Eichengreen and Hausmann say 44% of Australia's external debt is in its own currency and, on the same page, that a
  depreciation reduces the domestic value of the debt; at 44% its Australian-dollar value still rises (by about 14%
  for 20%), and only its dollar value falls (the book's check).

## 4. Notes for later chapters

- Chapter 62 takes the question “经济波动为什么变小了？平静之下积累了什么？” (FORWARD_REFS).
- Chapter 76 takes why some currencies can borrow abroad and others cannot (original sin, Australia) (FORWARD_REFS).
- The BIS's Annual Reports of 1998 and later have a text layer; the 1999 report prints '%' as '0/0'. Before about 1996
  they are scans (format `image`).
- The BIS Data Portal's daily series have gaps on holidays and while markets were closed (Argentina, January 2002); a
  figure by calendar day avoids calling the observations business days.
