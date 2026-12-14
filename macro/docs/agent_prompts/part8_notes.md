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
