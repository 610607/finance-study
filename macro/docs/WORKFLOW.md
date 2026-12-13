# Writing chapters in batches

Chapter 12 set the standard (`STYLE.md` §11, approved 2026-10-13). From Part 3 on, chapters are written
one part at a time, each chapter then reviewed independently; the editor merges, rebuilds and checks
everything, and the author reviews the part as a whole. There are two ways to run a part:

- **Sequential (the author's choice for Part 3, 2026-10-13):** one chapter at a time, in the order of
  the part. The editor writes the chapter on the working branch, then one independent reviewer agent
  reviews it (never more than one agent at a time); the editor checks the review, commits and pushes,
  and goes on to the next chapter. Later chapters can then use labels and results of earlier ones.
- **Parallel:** several writers at once, each in its own git worktree, then one reviewer per chapter
  (§1–§3 below). Faster, but the writers cannot see each other's chapters, so the part's notes file
  must divide the ground between them.

**Language (from 2026-10-15).** Chapters 1–21 were polished to `docs/NARRATIVE.md` (language only;
record in `docs/POLISH.md`). New chapters are written to the same rules from the start: read
`NARRATIVE.md` §3–§8 and `POLISH.md` §3–§4 before writing, and measure the draft against
`NARRATIVE.md` §10.3 with `python3 tools/readability.py zh/chNN_<slug>.tex --all` (also printed at
the end of `tools/check_chapter.py`). Paragraphs that paraphrase snapshot rows end with
`% 据: row_id, ...`, checked by `checks/common.anchors()` (`STYLE.md` §5). The author decided on 2026-10-16 that Chapter 22 onwards is written to
these rules from the start; `docs/agent_prompts/write_template.txt` (rule 9) and `review_template.txt`
(item 7) now carry the checklist of `NARRATIVE.md` §10.2 and ask for the metrics row in the report.
Name a person whose years cannot be verified with “生卒年未详” (`STYLE.md` §3).

## 0. Prepare the session

```bash
cd macro
bash tools/setup_env.sh          # system packages if missing (TeX Live, fonts, pandoc, Java; ~5 min),
                                 # Python packages, the classical-Chinese corpus, epubcheck, STIX Two
export CORPUS=...                # as printed by the script
export EPUBCHECK_JAR=...
bash tools/probe_network.sh      # which source hosts the shell can reach in this session
python3 data/fetch/verify_quotes.py $CORPUS && python3 data/fetch/verify_web_quotes.py \
  && python3 validate_source.py && python3 build.py
```

- `setup_env.sh` ends with a font check. The books are set in STIX Two Text and Math with Noto CJK;
  without them `preamble.tex` falls back to TeX Gyre Termes and Latin Modern Math, and books built
  that way must not be committed to `compiled/`.
- Network access differs between sessions. In the first sessions (early October 2026) the shell
  reached only github.com and PyPI. On 2026-10-13 it reached Wikipedia and Wikisource, ctext,
  archive.org, JSTOR's front pages, NBER, the Bank of England, the GGDC (Maddison), MeasuringWorth,
  GPIH, the Bank of Japan's IMES, the BIS, the ECB, the New York Fed, the World Bank and FRED
  (intermittently), while Wiley, Elsevier, Cambridge, Oxford, Chicago journals, the IMF, CEPR,
  openICPSR and Encyclopaedia Iranica answered 403. Always run the probe rather than trusting this
  list. What can be downloaded is checked in the shell (evidence rule 3 of the brief); the web tools
  are for what cannot.

## 1. Write

- Brief: `docs/agent_prompts/batch_brief.txt` plus the chapter's section of the part's notes file
  (`docs/agent_prompts/part3_notes.md` for Part 3; write a similar file for later parts, dividing the
  ground between the chapters of the part).
- Read the rows of `docs/FORWARD_REFS.md` that point to your chapter and keep those promises; add a
  row for every reference your chapter makes to an unwritten chapter whose content the reader needs.
- Parallel mode: each writer works in its own git worktree of this repository (its own branch),
  commits its chapter there and reports: sources and how each was verified, single-witness numbers,
  things left out, labels for the registry, requests for shared-file changes.
- Sequential mode: the editor writes on the working branch and keeps the same record (it goes into
  the chapter's PLAN.md entry and the commit message).

## 2. Review (one independent reviewer per chapter)

- Brief: `docs/agent_prompts/review_template.txt`, pointed at the chapter (and in parallel mode at the
  writer's worktree), with `$CORPUS`.
- The reviewer checks every quotation in context (`verify_quotes.py` or `verify_web_quotes.py`, and the surrounding passage), every
  cited work, every number against its check script, and the layout; fixes the chapter and its check
  script; reports what it did not fix.
- The editor verifies the reviewer's substantive claims against the sources before accepting them
  (in Chapter 12 they all held; one diagnosis of a layout cause did not).

## 3. Merge and check (editor)

1. Parallel mode: merge each branch. `references_zh.tex` and `data/SOURCES.md` merge as unions
   (`.gitattributes`); remove duplicate `\bibitem` keys.
2. Add the labels the chapters need to the PLAN.md registry; apply or decline shared-file requests.
3. Redraw all figures: `MACRO_LANG=zh python3 figsrc/build.py` and `MACRO_LANG=en python3 figsrc/build.py`.
   Then run `MACRO_LANG=zh python3 tools/figlint.py` and the same with `en`. It reports text that
   prints below 7.5 pt, text off the FIG_W canvas (which widens the cropped file so that `\fig`
   shrinks the whole figure), and text overlapping other text. Then look at every PNG of the part in both languages for text on lines
   or markers, which the script cannot see. English labels are longer and collide more often.
4. Run, all clean: `checks/check_*.py`, `data/fetch/verify_quotes.py $CORPUS`,
   `data/fetch/verify_web_quotes.py` (quotations from modern publications and online editions), `validate_source.py`,
   `tools/check_chapter.py` for each new chapter, `build.py --book all --epub`, epubcheck on the six EPUBs.
5. Update `docs/STATUS.md`; commit and push; ask the author to review the part.

## Status of the batches

- Part 3 (第 10、11、13—17 章): notes in `docs/agent_prompts/part3_notes.md`; written sequentially in
  the order 10, 11, 13, 14, 15, 16, 17, started 2026-10-13; all seven written and reviewed and the figures redrawn
  by 2026-10-13; awaiting the author's review.
- Part 1 (第 2—5 章; 第 1 章 last, after Part 2): notes in `docs/agent_prompts/part1_notes.md`; written
  sequentially in the order 2, 3, 4, 5, started 2026-10-14; Chapters 2, 3, 4 and 5 written and reviewed 2026-10-14.
- Part 2 (第 6—9 章): notes in `docs/agent_prompts/part2_notes.md`; written sequentially in the order
  6, 7, 8, 9, started 2026-10-14; all four written and reviewed 2026-10-14.
- Chapter 1 (`ch:intro`): written and reviewed 2026-10-14, after Part 2; to be revisited when the book is complete
  (PLAN §7).
- Part 4 (第 18—25 章): notes in `docs/agent_prompts/part4_notes.md`; written sequentially in the order
  18, 19, …, 25, started 2026-10-15; Chapters 18, 19, 20 and 21 written and reviewed 2026-10-15; paused after Chapter 21 at the
  author's request. Resumed 2026-10-16 with the narrative plan (NARRATIVE.md, write_template rule 9, batch_brief's NARRATIVE AND
  LANGUAGE): Chapters 22 (`ch:marx`), 23 (`ch:goldstandard`) and 24 (`ch:periphery`) written and reviewed 2026-10-16; Chapter 25 (`ch:wicksell`) written in parallel in its own worktree at the author's request and reviewed (2026-10-16);
  figures redrawn and the book rebuilt; the author's decisions on Part 4 recorded and the branch merged into main
  (2026-10-16); paused before Part 5 at the author's request.

- Part 5 (第 26—34 章): notes in `docs/agent_prompts/part5_notes.md`; written sequentially in the order
  26, 27, …, 34. Chapter 26 (`ch:weimar`): a first version was written outside this workflow on 2026-10-20
  (branch `codex/ch26-weimar`); the editor reviewed it, merged the branch to keep its verified sources and
  data, and had the chapter rewritten to the notes and reviewed by one independent reviewer (2026-10-21). The
  author decided on 2026-10-21 that the remaining chapters are written in this workflow. Merged into main on
  2026-10-22 at the author's request; Chapter 27 (`ch:interwar`) written and reviewed 2026-10-22 and merged into main; at the author's request
  work continues until Book 2 is complete; Chapter 28 (`ch:depressionus`), Chapter 29 (`ch:depressionworld`) and
  Chapter 30 (`ch:alternatives`) written and reviewed 2026-10-22; Chapters 31 (`ch:soviet`), 32 (`ch:generaltheory`), 33 (`ch:islm`) and 34 (`ch:warfinance`) 2026-10-23. Part 5, and with it Book 2 (Parts 4 and 5), is complete (2026-10-23; merged into
  main the same day at the author's request).

- Part 6 (第 35—43 章): notes in `docs/agent_prompts/part6_notes.md`; written sequentially in the order 35, 36, …, 43, started 2026-10-28 at the author's request; Chapters 35 (`ch:reconstruction`) and 36 (`ch:brettonwoods`) written and reviewed 2026-10-28, Chapters 37 (`ch:mundell`), 38 (`ch:phillips`) and 39 (`ch:consumption`) 2026-10-29 after the author asked to continue; paused after Chapter 39 at the author's request ("39章写完后暂停并提交"); Chapters 40 (`ch:solow`) and 41 (`ch:development`) 2026-11-06 after the author asked to continue ("继续"); Chapter 42 started the same day and paused at the author's request ("先保存已有工作并暂停") before any chapter file was written, with the research saved in `docs/agent_prompts/ch42_handoff.md`. Resumed 2026-11-12 after the author asked to continue ("继续"): Chapter 42 written, reviewed and finished; the author then asked that the next chapter's sources be collected while the previous chapter is written ("可以在前一章写作时收集下一章资料": the editor does it in the scratchpad while the writer agent runs, commits nothing to the repository until the agent has finished, and saves the result as `docs/agent_prompts/chNN_research.md` with the chapter's notes; still one agent at a time), and to pause after Chapter 45 ("写到ch45完成后暂停": Chapters 43, 44 and 45 each written, reviewed, finished, built, committed and pushed, then stop). Chapter 43 (`ch:planned`) written, reviewed and finished 2026-11-12, which completes Part 6.
- Part 7 (第 44—52 章): notes in `docs/agent_prompts/part7_notes.md`; written sequentially from Chapter 44 (`ch:naturalrate`), started 2026-11-12 under the same two instructions (sources for the next chapter collected while the previous one is written; pause after Chapter 45). Chapter 44 (`ch:naturalrate`) written, reviewed and finished 2026-11-12; Chapter 45's sources (`docs/agent_prompts/ch45_research.md`) were collected while it was written. Chapter 45 (`ch:monetarism`) written, reviewed and finished 2026-11-12; work then paused at the author's request (“写到ch45完成后暂停”). On 2026-11-27 the author asked for two more chapters (“往后继续写两章”): Chapters 46 and 47, then a pause. Chapter 46's sources (`docs/agent_prompts/ch46_research.md`) were collected by the editor before its writer started; Chapter 47's are collected while Chapter 46 is written. Chapter 46 (`ch:floating`) written, reviewed and finished 2026-11-27. Chapter 47 (`ch:oil`) written, reviewed and finished 2026-11-27; work then paused, as the author asked (two chapters, then a pause). On 2026-12-10 the author asked, in a project thread, for the next chapter (“现在开始写吧，可以去之前的写作会话看看是什么流程”): Chapter 48 (`ch:ratex`) written by the editor without a separate writer, reviewed by one independent reviewer and finished 2026-12-11, and merged into main the same day at the author's request (“以后不需要pr，直接merge”: finished chapters are now merged directly, without a pull request for review); the books in `compiled/` rebuilt the same day (the author: “以后都要重新编译”, so every merge now rebuilds them with `build.py --book all --epub` and epubcheck, committed together). On 2026-12-13 the author asked for the next chapter in a new thread (“继续往后写，开新thread”): Chapter 49 (`ch:credibility`) written by the editor, reviewed by one independent reviewer, merged into main and the books rebuilt the same day; while it was in review Chapter 50 (`ch:budget`) was started in the same thread (“审稿同时开始下一章”“在同一个thread”“之后都这样错开做”: from now on the next chapter is begun while the previous one is in review, and chapters are merged in order). Chapter 50 (`ch:budget`) written, reviewed by one independent reviewer, merged into main and the books rebuilt the same day; while it was in review Chapter 51 (`ch:latamdebt`) was begun in the same thread. Chapter 51 (`ch:latamdebt`) written, reviewed by one independent reviewer, merged into main and the books rebuilt the same day; while it was in review Chapter 52 (`ch:hyperinflation`) was researched in the same thread.
