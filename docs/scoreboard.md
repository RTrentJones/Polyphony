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

