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
paths has lifted. Item 2 is the first to land.
