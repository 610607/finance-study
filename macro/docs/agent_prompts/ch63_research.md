# Chapter 63 (`ch:minsky`): the editor's research record (2026-12-17)

Chapter 63 was written by the editor in the same project thread as Chapters 49–62 (the author, 2026-12-13:
“审稿同时开始下一章”“在同一个thread”“之后都这样错开做”; 2026-12-17 00:11 UTC: “继续往下写”, no stop point given).
Documents were downloaded by shell with plain curl, each into its own directory of the session's scratchpad, and read
with poppler tools (PDF), as text with the tags removed (HTML) or as JSON; nothing downloaded is committed. The SHA-256
of every document is in `data/snapshots/minsky_facts.json` (`sources`); `data/fetch/minsky63.py` fetches them again (or
reads the cache with `--offline`), compares, finds each quotation on its page and runs the check. The chapter's data are
other chapters' snapshots: `bea_nipa_annual` (Chapter 2), `boj_jgb_holders` and `mof_jgb_curves` (Chapter 1).

## 1. Sources and how each was read

| key | what | read how |
|---|---|---|
| min92_63 | Minsky, “The Financial Instability Hypothesis”, Levy WP 74, May 1992 (for Arestis and Sawyer's *Handbook of Radical Political Economy*, 1993) | text layer; printed page = PDF page − 1 |
| god99_63 | Godley, *Seven Unsustainable Processes*, Levy Special Report, 1999 | a scan whose text layer runs the two columns together: format `image`, quotations typed with the printed spacing and checked against `pdftotext -raw` with spaces and hyphens removed; printed page = PDF page |
| godpg_63 | the Levy Institute's page of Godley (1999) | web page; it dates the report 1 January 1999, the report cites the CBO's outlook of July (gd_cbo) |
| gl07_63 | Godley and Lavoie, “Fiscal Policy in a Stock-Flow Consistent (SFC) Model”, Levy WP 494, April 2007 | text layer; printed page = PDF page; Table 2 read one row per line |
| wray98_63, wray98pg_63 | Wray, “Modern Money”, Levy WP 252, and its page (1 September 1998) | text layer, no printed page numbers (“PDF p. N”) |
| tw13_63 | Tymoigne and Wray, “Modern Money Theory 101: A Reply to Critics”, Levy WP 778, November 2013 | text layer; printed page = PDF page − 1 |
| pse18_63 | Wray, Dantas, Fullwiler, Tcherneva and Kelton, *Public Service Employment*, Levy Research Project Report, April 2018 | text layer; printed page = PDF page − 4 |
| gr03_63 | Galasso and Ravallion, “Social Protection in a Crisis: Argentina's Plan Jefes y Jefas”, World Bank PRWP 3165, November 2003 | text layer; printed page = PDF page; the address line of the first page not quoted |
| igm19_63 | the Clark Center Forum's poll of its US Economic Experts Panel, 13 March 2019 | web page; the per-person table agrees with the counts of the summary (checked by hand from the page) |
| bdf21_63 | Drumetz and Pfister, “The Meaning of MMT”, Banque de France WP 833, September 2021 | text layer; front matter i–iii, then printed page = PDF page − 3; Kelton (2020) quoted at second hand from it |
| pow19_63 | the Senate Banking Committee's hearing of 26 February 2019, S. Hrg. 116-2 (govinfo) | web page (a U.S. government work) |
| boj19_63 | the Bank of Japan's summary of Kuroda's press conference of 25 April 2019 | web page; the address and telephone lines at its foot not quoted |
| loc_godley63, loc_powell63, loc_kuroda63 | Library of Congress name authority records | MADS/RDF JSON |

The rows of other snapshots reused: budget_facts (mo_independent, mo_crowd, mo_slack, mo_cyclical: Modigliani 1985,
Chapter 50), moderation_facts (sw_temp, sw_again: Stock and Watson 2003, Chapter 62).

## 2. Decisions

- **Minsky** is read from his own summary of 1992; the book of 1986 (*Stabilizing an Unstable Economy*, the PLAN's
  candidate) was not obtained. His sentence that floating-debt governments, commercial-paper issuers and banks are
  “typically hedge units” follows the definition of speculative units; the 史料说明 reads it as speculative.
- **The three classes** get a teaching example (`ex:minsky-ponzi`): D = 100, F = 10, a = 4%, the recursion
  D_t = (1+i)D_{t−1} − F, the threshold i = F/D found with SciPy's brentq.
- **The sector balances** are Chapter 2's from the BEA (the rest of the world as minus the nation's net lending); Godley's
  1999Q1 figures (−5.2, +2.2) differ from today's annual data and are drawn as open circles.
- **The SFC model** is Godley and Lavoie's (2007) simulated period by period with NumPy (`checks/check_ch63.py`: step()).
  Their Table 2 prints ι = .2; its numbers follow from ι = 2 (with .2 the base α1 would be 0.898). The middle column's
  deficit (2.2) disagrees with its own outlays less taxes (3.2); the text uses only the first and last columns. The last
  column's primary surplus is 4.87 in the model and is printed 4.8 (cut). The government's debt is tied to private wealth
  each period (the balance sheet); carried separately, a rounding error grows by (1 + rr)/(1 + gr) a period at the 10%
  rate — the instability that the self-check's second question asks about.
- **MMT** is read from Wray (1998), Tymoigne and Wray (2013) and the PSE report (2018); Kelton's book (2020) was not
  obtained. Its critics: the IGM poll, Powell's testimony, Drumetz and Pfister (2021), and the post-Keynesian critics
  Tymoigne and Wray name (Palley, Lavoie).
- **Japan**: the Bank of Japan's share of JGBs (Chapter 1's flow of funds), the MOF's 10-year yield, Kuroda's answer of
  25 April 2019.
- **The case** is Argentina's Plan Jefes y Jefas (2002), outside the US and the UK as STYLE §12 asks; Galasso and
  Ravallion count households, Wray and others workers, and their 20 hours (per week or month unstated) match Wray and
  others' four hours a day on five days.
- **The two debates**: whether deficits in one's own currency have a fiscal limit; whether instability comes from inside
  the economy or from shocks (Minsky against Chapter 53 and Stock and Watson).
- **The term** 存量–流量一致模型 is written with an en dash, as the chapter's title in the PLAN; Chapters 22 and 50, the
  glossary of STYLE.md and the PLAN were brought into line (2026-12-17).

## 3. Sites not tried

NBER, FRED and ALFRED are not used under the earlier rules. No site was bypassed and no mirror of a refusing site was
used. Godley's PDF names an e-mail address and a telephone number of the Institute on its inside cover; neither is
quoted (rows are asserted to hold no '@').

## 4. After the review

The editor's round added ten rows from documents already read (Powell's “whether that is fair”; Galasso and Ravallion
p. 20 on May–October 2002 and on the 78%; the PSE report's net budget cost, p. 1; Tymoigne and Wray p. 45 on the job
guarantee and the near-zero overnight rate; the rest of Kuroda's answer) and one authority record: Hart, Oliver D.
(LoC n84233966, source note “born 9 Oct. 1948”; GND 124080243 agrees). For Senator David Perdue, the LoC record
no2004120026 (“Perdue, David J.”, from a book of 2004) cannot be matched to him and the GND has no dates; the Congress's
biographical directory answered the plain download with a Cloudflare page, read as a refusal and not retried.
