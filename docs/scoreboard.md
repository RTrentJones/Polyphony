# Release scoreboard

One row per measured release (SPEC-98 P5): the same code on the frozen holdout books and on development books, with
the same judge. The holdout is the headline; a holdout number is recorded and never tuned against (SPEC-94). Scores
are each step's own (see `evals/README.md`); Sonnet-judged where a judge is involved, not human-anchored (SPEC-98 P2).

## 2026-11-28 — production at 6ddcda6 (code at tag `holdout-v1`, 570e4df)

The first holdout run the project has made. Runs: holdout 46194297438 (100 writer calls, all answered; $0.48),
development 46195838323 ($0.22; the writer's daily quota ran out during Frankenstein, so that column is partial).

| step | holdout-a | holdout-b | Dracula (dev) | Frankenstein (dev) |
|---|---|---|---|---|
| extraction (cast F1) | 0.56 | 0.42 | 0.74 | 0.60 |
| ingestion (voices grounded) | 0.79 | 0.47 | 0.56 | 0.69 |
| retrieval (voice separation) | 0.53 | 0.50 | 0.82 | 0.81 |
| outline | 0.44 | 0.26 | 0.29 | not measured (quota) |
| continuity (planted errors found) | 0.00 | 0.00 | 0.00 | 0.00 |
| prose (one planned chapter) | 0.00 | 0.53 | 0.00 | not measured (quota) |
| revise | 0.76 | 0.80 | 0.69 | not measured (quota) |
| attribution | step error | step error | 0.47 | not measured (quota) |

### What the row says
- **The holdout gap is in voice, not in writing.** Retrieval is 0.50–0.53 on the holdout against 0.81–0.82 on the
  development books, and cast extraction 0.42–0.56 against 0.60–0.74 (holdout precision 0.27–0.44: it reports
  characters who are not cast). Outline, prose and revise are no worse on the holdout than on development.
- **Continuity finds nothing on these four books.** 0 of 2 planted contradictions on each, with no finding of any
  kind returned (the check ran: one writer call each, job succeeded). It is on development books too, so it is not a
  holdout effect. Whether it is a regression is **not established**: the 1.00 on record (wave 11, SPEC-80) was on the
  `cel` corpus, which this row did not run, and the record holds no clean Dracula or Frankenstein continuity score to
  compare with (the audit found Dracula's recall a false constant near 0 for a harness reason, since fixed). The eval
  does not keep the checker's raw answer, so the cause is unknown too.
  **Follow-up the same day:** `cel` at this code (run 46201758680, free) found 2 of its 5 planted contradictions
  (0.40: the timeline inversion and the broken alias; it missed the eye colour, the dead character who speaks and the
  object in two places). So the checker runs and can find contradictions; it is not returning nothing by construction.
  Against wave 11's 5 of 5 that is a fall, but each number is one draw of five items, so it is suggestive of a decline
  (in the checker or in the free writer behind it), not a measured one.
- **A planned chapter can score zero on a deterministic check.** On holdout-a and Dracula both scenes were capped
  because the chapter's cast was never named in the prose (`cast_named` 0.0), while the judged rubrics were ordinary
  (R3 0.65–0.88, R5 0.67–0.71).
- **Harness faults, not product results.** The attribution step raises `KeyError: 'voice_situation'` on both holdout
  corpora (a field the frozen corpora lack), and the ensemble step is skipped on the free tier.

### What this row is not
A trend: it is the first row. The earlier per-wave numbers in `evals/history.csv` and the specs were development-only,
judged by the free chain, and are not comparable with a Sonnet-judged row. The next release's row is the first
comparison.

### Follow-ups this row opens (none is a holdout "fix")
1. Measure continuity properly: several draws on `cel` at this code and at the wave 11 code (875e129), with the
   checker's raw answer kept in the eval report, to tell a real decline from one-draw noise and from drift in the
   free writer.
2. Make the attribution step tolerate a corpus without `voice_situation`, so the holdout measures it.
3. Rerun Frankenstein's development column on a day with quota.
All three waited for wave 22's last judge run, which was on 2026-12-01 (SPEC-99, Result); the pin on the eval and app
paths has lifted. Item 2 has landed. Item 1 is answered below.

### Continuity on `cel`, measured (2026-12-01; follow-up 1)

Five draws each, free tier, the same harness (df96d1c) and the same day. The report now keeps the checker's findings
for every draw, so a miss can be read (`per_pass` in the continuity step).

| app under test | writer behind the checker | planted errors found, per draw (of 5) | findings on the clean control |
|---|---|---|---|
| current (df96d1c), run 46580564253 | Flash-Lite, the app's free default | 3, 3, 3, 1, 3 | none in 5 draws |
| wave 11 (875e129), run 46580828870 | the free tier's stronger Flash, that app's default | 4, 4, 3, 3, 4 as graded; 4 in every draw as read | 5 findings over 3 of 5 draws |
| current (df96d1c) with the stronger Flash, run 46581569946 | the stronger Flash, by dispatch input | 4, 4, 4, 4 (the fifth draw ran out of that model's daily quota) | 2 findings in 1 of 4 draws |

- **The fall is the model, not the checker's code.** The dead character who speaks is found in 0 of 5 draws with
  Flash-Lite and in all 9 draws with the stronger model, at either code (Fisher exact, two-sided, p 0.0005). Between
  the two commits the checker gained only a deterministic date ledger; its prompt is unchanged. What changed is the
  app's free default model, after the stronger model's free quota fell to 20 requests a day.
- **Wave 11's 1.00 does not reproduce.** The object in two places is found in none of the 14 draws, by either model.
  The recorded 5 of 5 was one draw; the checker's level on this corpus was about 4 of 5 then and is about 3 of 5 on
  the free default now.
- **The grader under-credits.** In two wave 11 draws the checker reported the dead character speaking and quoted the
  earlier side of the contradiction ("had been sent under"), away from the planted span, and the matcher gave it no
  credit. Read by hand, those draws found 4, not 3.
- **The stronger model is noisier on clean text.** Its control findings are all of one kind: that the excerpt covers
  more of the plot than a first chapter should. Flash-Lite raised none.
- The three runs show as failed in Actions because the `cel` gate asks for the outline step, which these runs did not
  include; the continuity results are complete.

What this leaves open, for the user: whether the continuity check should ask for the stronger model while its daily
quota lasts and fall back to the default after (a check is one call per chunk, and the quota is 20 a day), and a
grader fix so a finding that quotes the other side of a planted contradiction is credited. Neither is made here.

**2026-12-13: the grader fix is made** (SPEC-94 D19-8, amended). The two refused findings each quoted both sides
in one string joined by an ellipsis, which stands nowhere in the text. The matcher now locates such a quote
passage by passage, treats single and double quotation marks alike, and credits a quote on a passage the ground
truth declares as the other side when the detail names the planted replacement. Re-graded from their stored
findings, wave 11's five draws read 4, 4, 4, 4, 4, which is the hand reading; the recorded values above stand
as graded at the time. The checker's model routing was decided on 2026-12-17: the owner routed it to Claude
(BRD R7.10, SPEC-99).


## 2026-12-10 — the paid writer beside the free one (SPEC-99, the credit push)

Claude-written rows: holdout at tag `holdout-v1` (run 48441774785, $6.23), Dracula and Frankenstein at ecf6243 (run
48453242307, $5.73), Wuthering at 1820a68 (run 48481595504, $3.52). One pass each, Sonnet-judged. The development
rows ran at later commits of `main` than the tag, so the holdout and development columns are not one code.

| step | holdout-a | holdout-b | Dracula (dev) | Frankenstein (dev) | Wuthering (dev) |
|---|---|---|---|---|---|
| extraction (cast F1) | 0.60 | 0.49 | 0.52 | 0.70 | 0.67 |
| ingestion (voices grounded) | 0.62 | 0.53 | 0.67 | 0.67 | 0.67 |
| retrieval (voice separation) | 0.53 | 0.50 | 0.82 | 0.81 | 0.50 |
| outline | 0.48 | 0.50 | 0.68 | 0.77 | 0.74 |
| continuity (planted errors found) | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| prose (one planned chapter) | 0.30 | 0.67 | 0.78 | 0.57 | 0.74 |
| revise | 0.80 | 0.85 | 0.77 | 0.82 | 0.87 |
| attribution | step error | step error | 0.43 | 0.70 | 0.70 |

The same development rows a second time (2026-12-14, SPEC-99's fourth extension: Dracula and Frankenstein run
49167105279, Wuthering run 49171410914, $9.25 together, at b98f712). Same writer and judge as the first pass; each
pass draws its own outline, so the prose step judges a different planned chapter each time. First pass; second pass:

| step | Dracula (dev) | Frankenstein (dev) | Wuthering (dev) |
|---|---|---|---|
| extraction (cast F1) | 0.52; 0.64 | 0.70; 0.70 | 0.67; 0.65 |
| ingestion (voices grounded) | 0.67; 0.65 | 0.67; 0.77 | 0.67; 0.65 |
| retrieval (voice separation) | 0.82; 0.82 | 0.81; 0.81 | 0.50; 0.50 |
| outline | 0.68; 0.67 | 0.77; 0.71 | 0.74; 0.73 |
| continuity (planted errors found) | 1.00; 1.00 | 1.00; 1.00 | 1.00; 1.00 |
| prose (one planned chapter) | 0.78; 0.74 | 0.57; 0.16 | 0.74; 0.77 |
| revise | 0.77; 0.76 | 0.82; 0.73 | 0.87; 0.84 |
| attribution | 0.43; 0.53 | 0.70; 0.67 | 0.70; 0.70 |

Frankenstein's second-pass prose chapter planned an unnamed stranger into its first scene, and the judge capped
three of its four scenes on cast fidelity (one in the first pass). A single prose score on this row moves by as
much as 0.4 between passes.

Wuthering a third time (2026-12-15, SPEC-99's fifth extension, run 49443574226, $3.50, at deb0511). First; second;
third pass:

| step | Wuthering (dev) |
|---|---|
| extraction (cast F1) | 0.67; 0.65; 0.69 |
| ingestion (voices grounded) | 0.67; 0.65; 0.65 |
| retrieval (voice separation) | 0.50; 0.50; 0.50 |
| outline | 0.74; 0.73; 0.62 |
| continuity (planted errors found) | 1.00; 1.00; 1.00 |
| prose (one planned chapter) | 0.74; 0.77; 0.76 |
| revise | 0.87; 0.84; 0.79 |
| attribution | 0.70; 0.70; 0.65 |

The free writer's holdout row again, two passes (run 48477593489, $1.10), beside the first row's single pass:

| step | holdout-a: 2026-11-28, then two passes | holdout-b: 2026-11-28, then two passes |
|---|---|---|
| extraction | 0.56; 0.78, 0.67 | 0.42; 0.49, 0.44 |
| ingestion | 0.79; 0.53, 0.64 | 0.47; 0.52, 0.61 |
| retrieval | 0.53; 0.53, 0.53 | 0.50; 0.50, 0.50 |
| outline | 0.44; 0.43, 0.53 | 0.26; 0.40, 0.32 |
| continuity | 0.00; 0.00, 0.00 | 0.00; 0.00, 0.00 |
| prose | 0.00; 0.00, 0.26 | 0.53; 0.22, 0.39 |
| revise | 0.76; 0.69, 0.69 | 0.80; 0.78, 0.68 |

### What these rows say
- **Continuity is the model.** The free default finds none of the planted contradictions on the holdout in three
  passes; Claude finds all of them on all five books, and five of five in each of five passes on `cel` (below).
- **The retrieval gap is stable and is not a holdout effect.** 0.53 and 0.50 in every draw, with either writer (the
  step is deterministic given the cast). Wuthering, a development book, scores 0.50 too, so the first row's "the
  holdout gap is in voice" is better read as two of three development books separating voices well and the other
  three books not.
- **The first row's extraction gap on holdout-a was one draw.** Three free draws span 0.56 to 0.78, which covers the
  development books' range. Holdout-b's 0.42 to 0.49 stays below it.
- **Outline is where the paid writer and development differ from the holdout**: 0.48 and 0.50 on the holdout against
  0.68 to 0.77 on development with the same writer. One pass per book; see the bands below before reading it as a
  gap.
- **Prose on one chapter is too noisy to rank anything.** Holdout-a's free draws are 0.00, 0.00 and 0.26, and the
  bands below show the same code moving by 0.3 between passes.

### Noise bands, paid writer, two passes of the same code

| step | Dracula (48472627665) | Wuthering (48504611816) | Frankenstein (48516085877) |
|---|---|---|---|
| extraction | 0.64, 0.61 | 0.69, 0.67 | 0.70, 0.61 |
| ingestion | 0.67, 0.69 | 0.68, 0.65 | 0.77, 0.69 |
| retrieval | 0.82, 0.82 | 0.50, 0.50 | 0.81, 0.81 |
| outline | 0.73, 0.78 | 0.68 (one pass) | 0.58, 0.82 |
| continuity | 1.00, 1.00 | 1.00 (one pass) | 1.00, 1.00 |
| prose | 0.71, 0.39 | 0.74 (one pass) | 0.17, 0.18 |
| revise | 0.79, 0.82 | 0.80 (one pass) | 0.83, then starved |
| attribution | 0.53, 0.60 | 0.70 (one pass) | 0.73 (one pass) |

- With the release rows above, each development book has three paid draws of prose: Dracula 0.78, 0.71, 0.39;
  Frankenstein 0.57, 0.17, 0.18; Wuthering 0.74, 0.74. Frankenstein's low draws carry the deterministic cast cap (three of four scenes capped
  in the reported pass), which is not a judged fall in quality. A single-chapter prose score
  cannot gate a release at this spread; a gate on it needs the cap reported apart from the judged rubrics.
- Outline moves by up to 0.24 between passes (Frankenstein). The holdout's 0.2 to 0.3 deficit in the paid row is
  larger than Dracula's band and about the size of Frankenstein's, so it is suggestive only.
- Extraction, ingestion, revise and attribution hold within about 0.1; retrieval and continuity do not move.
- The Wuthering and Frankenstein runs ran into their own cost ceilings before the ensemble step, which is why some
  cells hold one pass and no band has an ensemble score (SPEC-99, Result 2026-12-10, conduct notes).

### Continuity on `cel` with the checker on Claude (run 48486113846, $0.62)

| writer behind the checker | planted errors found, per draw (of 5) | findings on the control |
|---|---|---|
| Claude, by dispatch input, at 1820a68 | 5, 5, 5, 5, 5 | 3, 3, 5, 3, 4 |

Every plant is found in every draw, including the object in two places, which neither free model found in 14 draws
(table of 2026-12-01 above). The control findings are the same three in each draw (two characters placed in rooms
the canon summary does not put them in, and a timeline faster than the synopsis states) plus, in two draws, one or
two more. They are consistent enough that the control text may really disagree with the canon summary; if so the
free models' silence on it was a miss, not a clean bill. Reading the control against the canon is the next step,
and it is not done here. At about $0.06 a call, routing continuity to the paid model is affordable per chapter;
the owner made that decision on 2026-12-17 (BRD R7.10).

## 2026-12-10 — the free writer on the development books (SPEC-99, second extension)

Run 48581607927 at 0bb9641, the free default writing, Sonnet judging ($0.47). Two passes were asked of every step
on three books in one run, which exhausted the free tiers part-way: this is an incomplete row, kept because the
cells that were scored are real.

| step | Dracula | Frankenstein | Wuthering |
|---|---|---|---|
| extraction | 0.74, 0.67 | 0.63, 0.82 | not scored |
| ingestion | 0.69 (one pass) | 0.50, 0.55 | not scored |
| retrieval | 0.82, 0.82 | 0.81, 0.81 | 0.50, 0.50 |
| outline | 0.30, 0.45 | 0.23, 0.23 | not scored |
| continuity | 0.00, 0.00 | 0.00, 0.00 | not scored |
| prose | 0.32 (one pass) | 0.00 (one pass) | not scored |
| revise | 0.70 (one pass) | 0.53 (one pass) | not scored |
| attribution | 0.53, 0.40 | 0.63 (one pass) | not scored |

- Beside the paid rows above at nearby code: extraction and retrieval sit in the same range with either writer;
  ingestion is lower on Frankenstein (0.50, 0.55 against 0.67 to 0.77) and level on Dracula; outline is 0.23 to 0.45 free against 0.58 to 0.82 paid on the same two books; continuity is 0.00 free
  against 1.00 paid, as on the holdout; revise and prose are lower on the free writer, on one pass each.
- The outline difference is the one new reading: the free holdout rows (0.26 to 0.53) looked like a holdout gap
  beside paid development scores, and the free writer scores as low on development books. The gap follows the
  writer and not the corpus.
- No ensemble score, and nothing for Wuthering beyond retrieval. The row is to be re-run one book per run
  (SPEC-99, Result: the second extension).

## 2026-12-11 — the free-writer development row, complete (SPEC-99, third extension)

One book per run at 546053a, the free default writing, Sonnet judging: Wuthering (48743672370, $0.49), Frankenstein
(48747793906, $0.42), Dracula (48752352136, $0.20). Two passes each; Dracula's second pass was starved by the free
tiers, so its column joins this run's pass to the two partial passes of 2026-12-10 above (earlier draws first).

| step | Dracula | Frankenstein | Wuthering |
|---|---|---|---|
| extraction | 0.74, 0.67; 0.67 | 0.67, 0.63 | 0.53, 0.72 |
| ingestion | 0.69; 0.69 | 0.54, 0.54 | 0.71, 0.72 |
| retrieval | 0.82, 0.82; 0.82 | 0.81, 0.81 | 0.50, 0.50 |
| outline | 0.30, 0.45; 0.50 | 0.30, 0.21 | 0.33, 0.39 |
| continuity | 0.00, 0.00; 0.00 | 0.00, 0.00 | 0.00, 0.00 |
| prose | 0.32; 0.29 | 0.00, 0.00 | 0.50, 0.34 |
| revise | 0.70; 0.71 | 0.58, 0.70 | 0.71, 0.77 |
| attribution | 0.53, 0.40 | 0.53, 0.67 | 0.65, 0.75 |

The ensemble step has no score on this tier: it runs ensemble scenes as ordinary prose and the step reports itself
skipped.

Beside the paid writer's rows and bands of 2026-12-10, same books:

- **Outline: 0.21 to 0.50 free, 0.58 to 0.82 paid**, with no overlap on any of the three books across seven free
  and eight paid draws. This is the largest step difference between the writers after continuity, and it settles
  the earlier question: the low outline scores on the holdout were the writer, not the corpus.
- **Continuity: 0.00 in every free draw, 1.00 in every paid draw.**
- **Prose: 0.00 to 0.50 free against 0.17 to 0.78 paid.** Frankenstein's 0.00 in both passes, with yesterday's
  0.00, is the cast cap applied to every scene; the paid writer's Frankenstein draws (0.57, 0.17, 0.18) carry it
  too. One planned chapter per pass is still too little to rank the writers on prose.
- **Revise is lower by about 0.1** (0.58 to 0.77 against 0.77 to 0.87).
- **Extraction, retrieval and attribution do not separate the writers**, and ingestion does only on Frankenstein
  (0.54 free against 0.67 to 0.77 paid). Retrieval is identical to two decimals on every book, as expected of a
  step that is deterministic given the cast.

