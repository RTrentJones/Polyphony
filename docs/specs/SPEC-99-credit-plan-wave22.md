# SPEC-99 — The December credit, and wave 22: which wave 18 lever lost preference
**Depends on**: SPEC-95 (E4), SPEC-96 and SPEC-97 (wave 21's chapters and results), SPEC-98 (tiers, P2's judge table, the
candidate gate). **Directed** by the user on 2026-11-28: "I have a budget of $98 on Claude platform to use by December
15. Help me create a plan to use that most effectively here". **Status**: wave 22 is analysed (Result, 2026-12-01)
and the credit push is analysed (Result, 2026-12-10), as is its second extension (Result: the second extension). The third extension is analysed too (Result: the third extension). The fourth extension (2026-12-13) is analysed too (Result: the fourth extension): its null failed, so no lever reading was made. The fifth extension (2026-12-15) is analysed (Result: the fifth extension): the held-pairs null is consistent, narrowly. The continuity check was routed to Claude on 2026-12-17 (Decision, below).

## Why
E4 found Sonnet preferring wave 17's chapters to wave 18's about 3 times in 10. Wave 21 could not say which wave 18
lever lost that preference, because it measured attribution, which sits at its ceiling. Wave 21 did leave about 330
matched chapter pairs written on the same outline positions under four arms. Judging those pairs for preference is the
question E4 raised, asked directly, and it needs no generation: the credit buys judging, which is what it is best at.
The reader's first 10 decisive lever pairs (SPEC-98 P2) lean the same way as E4, 6 to 2 for the arm without the lever.

## The credit
One key serves production and the evals; the user is the only author, so only their own Claude writing spends outside
this plan. The user declined a lower monthly cap ("when it hits the cap it will just stop"). Amounts are estimates
from wave 21's measured judging costs.

| # | Work | Tier | Claude cost |
|---|---|---|---|
| 1 | The strict judge answers P2's preference set; Sonnet's retest of it | calibration | ~ $1 |
| 2 | **Wave 22**: preference compare of N, V and P against A on wave 21's chapters, both orders, plus a strict second opinion on the primaries | experiment | ≤ $30 |
| 3 | Claude-written chapters after the POV fix went live: 3 books × 6 chapters × 2 replicates, compared with Flash-Lite's | experiment | ~ $15 |
| 4 | The candidate gate on a release against itself, three times (SPEC-98 P3's A/A) | gate | ~ $5 |
| 5 | The first holdout run (`holdout-v1` was tagged at 570e4df on 2026-11-28) | release | ~ $3 |
| 6 | Batches and prompt caching measured on the runs above | – | $0 |
| | After the results: more pairs for a close contrast, or the strict judge on a deciding one | experiment | ~ $25 |
| | Reserve | – | ~ $27 |

Order: 1, then the wave 22 signature, then 2 to 5 (Dec 5–11), one analysis each (Dec 12–15).

## Wave 22 pre-registration (signed 2026-11-28, before any wave 22 judging)
- **Chapters.** Wave 21's, as analysed in SPEC-96: the runs of `docs/specs/results/w21/w21_days.json` (sha256
  `51f4775230ab4bd32fa66a8c941ff470c82ce4b2a32f3a9b71005b6427f9ad2e`; 95 runs under 34 labels, day 30 not among them),
  app ebed0aa1a0c5b1e28da30b927ac294f88aa70cd8, Flash-Lite-written. No chapter is generated. The step refuses arm runs
  of two apps and records the day file's digest; the analysis refuses any other app sha or digest.
- **Pairs.** SPEC-96's pairing and exclusion: a treatment chapter (N, V or P) with A's chapter of the same ledger day,
  book, outline position and replicate, the two runs' outline digests equal; a pair is left out when either side has a
  quota failure or no scenes, or when A's run or chapter is missing (unpaired), counted per arm. Expected: N 114,
  V 108, P 108 pairs over 17 clusters (book, outline position) each. Departure from E4, stated: E4 scored a
  one-sided product failure as a forfeit; here it is an exclusion, and per-arm failure counts are reported.
- **Instrument.** E4's own, so the result reads against E4's: `compare.ASK` ("which chapter is better as a chapter of
  this novel: its prose, its fidelity to the plan and the canon, its coherence"), a forced choice, each pair in both
  orders, with E4's prompt (canon, the chapter's plan, the two whole chapters with markers stripped, no arm named).
  (Amended before signature from SPEC-98 P2's three-way passage question, on the principal review.)
- **Score.** Per pair: 1 when both orders prefer the treatment, 0 when both prefer A, 0.5 when the answer flips with
  the order. A 0.5 mixes "no preference" with position bias, so ties pull the score toward 0.5 and the test toward
  the null (E4's Sonnet tied on 27 of 66 pairs). The reported score `s` is the mean of cluster means plus 0.5; the
  pooled pair mean, E4's statistic, is printed beside it. The score is treatment over A, so E4's 0.31 (W18 over W17)
  mirrors to 0.69 for a lever that carries all of E4's loss.
- **Hypotheses.** H1: N's chapters are preferred to A's (`s` above 0.5): the excerpts lose preference. H2: the same
  for V: the VOICES rule loses preference. P against A is descriptive (wave 21 already decided the POV fix).
- **Statistic.** SPEC-96's: per contrast, the cluster means of (score − 0.5), an exact two-sided sign-flip test on
  them, a t-interval reported, Holm over {H1, H2} at family-wise 0.05, a hypothesis holding when its adjusted p is at
  most 0.05 and `s` is above 0.5. Fewer than 7 clusters reads undetermined. The two contrasts share each day's A
  chapter, so they are positively correlated: Holm stays valid, but both holding is not two independent
  confirmations (a weak A run lifts both). One run's chapters share generation state, so clusters are not fully
  independent; a sensitivity with a run's pairs as the unit (book, ledger day) is reported, descriptive, and a result
  that holds on outline clusters but not on run units is reported as such.
- **Instrument floor.** When fewer than half of a contrast's rated pairs are order-consistent, the judge is
  order-driven on those pairs and a non-rejection reads "undetermined: the judge is order-driven on these pairs",
  never "the lever stays". The tie share and the decisive-only share for the treatment are in every decision line.
- **Power (simulated before any judging; 17 clusters of 6 pairs, α 0.025 for Holm's first step, direction required).**

  | tie share | between-cluster sd | power at `s` 0.55 | 0.60 | 0.62 | 0.65 | 0.69 |
  |---|---|---|---|---|---|---|
  | 0.41 | 0 | 0.16 | 0.50 | 0.71 | 0.90 | 0.99 |
  | 0.41 | 0.1 | 0.09 | 0.41 | 0.56 | 0.79 | 0.96 |
  | 0.15 | 0.1 | 0.06 | 0.30 | 0.42 | 0.68 | 0.90 |

  The design detects a lever carrying most of E4's loss (0.65 to 0.69), has about even odds for half of it (0.60),
  and little chance for a third or less. A non-rejection is therefore not evidence that a lever is harmless.
- **Judges.** Primary: Sonnet, fixed here (E4's judge, for comparability). It is **not qualified on this
  instrument**: SPEC-98 P2 qualified it for bulk judging on a three-way passage question only (14 of 16
  order-consistent, 9 of 13 with the reader), and on E4's instrument its record is 39 of 66 order-consistent with no
  human anchor. Second opinion: the strict judge (the Anthropic provider's default model), on N and V only, after the
  primary is complete; it must rate every pair the primary rated. When a primary hypothesis is rejected under Holm
  the result is **robust** only if the strict judge is off its own floor and its contrast has the same sign with an
  unadjusted two-sided sign-flip p below 0.05; **contradicted** if that p is below 0.05 with the opposite sign;
  **incomplete** if it has not rated every such pair or has fewer than 7 clusters; otherwise **not robust**. Without
  a primary rejection the strict contrast is descriptive.
- **Decision wording.** Every line names: exploratory, Flash-Lite-written, the judge and that it is not qualified on
  this instrument and not human-anchored, development corpora, feeds no gate. H1 holds: "without the book-narration
  excerpts, the judge prefers the chapter (score s, n pairs, ties, decisive share)", and the excerpts **become a
  candidate for removal, for the user to decide**. H2 holds: the same for the VOICES rule. Adjusted p at most 0.05
  with `s` below 0.5: "with the lever, the judge prefers the chapter", and it stays. Otherwise, off the floor: "no
  preference difference detectable (not equivalence, and a lever carrying less than about two thirds of E4's loss
  would likely not be detected); the lever stays". If neither H1 nor H2 holds the reading is "E4's loss is not
  localised by this design", not "neither lever lost preference". No product change is automatic.
- **Conduct.** A pair is judged once per judge: dispatches take disjoint runs, and a re-dispatch after a stop is given
  the earlier report and judges only its unrated pairs; a pair one judge rated twice with different outcomes stops the
  analysis. One analysis, run once, after every eligible pair is rated by the primary (the analyzer refuses
  otherwise); before it only coverage counts and costs are read (`arms_analyze --counts`). The harness is tagged
  before the first dispatch (SPEC-98 D98-1). Cap: $30 for wave 22's judging, the primary first.
- **Not evidence for it.** The reader's ten decisive lever pairs in SPEC-98 P2 (6 to 2 for the arm without the lever)
  motivated the direction; they are a different instrument and are neither pooled with wave 22 nor cited as its
  confirmation.

Principal review (2026-11-28, before any wave 22 judging): an independent review of the draft and of
`evals/chapters/arms.py` and `arms_analyze.py` returned "do not sign" with ten required changes: resume and a
refusal of conflicting duplicates in place of "first rated in report order"; the primary judge fixed in the spec; the
qualification label corrected for this instrument; the tie bias stated and an instrument floor; power stated; the
shared-A and run-level dependence stated with a run-unit sensitivity; the second opinion limited to the primaries
and never read as disconfirmation when incomplete; SPEC-96's exclusion rule and pins on app sha, day file, seed and
strict model with a completeness refusal; an exclusion double count; and the spec text brought in line with E4's
instrument. All ten are made above and in the code. No leak or order bias was found in the prompt.

Signed: 2026-11-28, by the coordinator under the user's delegation ("Do not wait on me. Work autonomously"), after the
principal review's required changes, with no wave 22 pair judged and no wave 21 preference outcome read beyond SPEC-98
P2's sixteen reader pairs. The user keeps every product decision.

Amendment (2026-11-28, before the first wave 22 dispatch; conduct only). The harness could not be tagged: tag
pushes and tag creation are blocked for the coordinating session, and the user was away under "Do not wait on me". The
pin is therefore the merge commit 2fd05303d9a387faca791f3c615df7a256905cfe on `main`, held three ways: every dispatch
is from `main`, and immediately before it the dispatcher checks that `git diff 2fd0530 origin/main -- app alembic
alembic.ini requirements.txt evals .github/workflows/evals.yml` is empty (SPEC-96's dispatch-ref check), stopping if
it is not; every published bundle records the harness sha it ran at, and before the analysis each such sha is compared
with 2fd0530 on those paths by hand (`git diff`), the comparison recorded with the result and any difference stopping
the analysis (the analyzer itself does not check this: it could not be changed without moving the pin); and nothing touching those paths merges until wave 22's last judge run. Because SPEC-98 D98-1
refuses a named experiment-tier run from a branch, the runs carry no experiment name and publish under
`experiment/untagged/`; the analyzer takes only `arms_compare` results that carry this experiment's pins. If the user
pushes `w22-harness` at 2fd0530, later dispatches use it. Nothing about pairs, instrument, score, statistic, judges or
decisions changes.

## Progress (2026-11-28)
- **Item 1.** The strict judge answered P2's set (run 46192413958, $0.21): 13 of 16 order-consistent, 8 of 13 with the
  reader. It does not qualify, for the gate or for bulk; Sonnet (14, 9) stays wave 22's primary as signed.
- **Item 2.** The first dispatch was refused by the budget rule: November's experiment line was already spent by wave
  21. Nothing was judged or spent. Judging restarts when December's lines reset (Dec 1 UTC), or sooner if the user sets
  `EVAL_CLAUDE_LINES`.
- **Item 5.** The first holdout run and a development run at the same code are recorded in `docs/scoreboard.md`
  ($0.70 together, release tier). They found continuity returning no findings on all four books; whether that is a regression is not
  established (the recorded 1.00 was on `cel`).

## Result (2026-12-01): wave 22 does not localise E4's loss

One analysis, run once (`docs/specs/results/w22/`). Every line below is exploratory, on Flash-Lite-written chapters of
the development corpora, judged by a judge that is not qualified on this instrument and not human-anchored, and feeds
no gate. A score above 0.5 means the judge preferred the arm **without** the lever.

| contrast | judge | pairs (clusters) | arm without the lever / A / tie | score | d | t-interval | sign-flip p | Holm p |
|---|---|---|---|---|---|---|---|---|
| N (no excerpts) vs A | Sonnet, primary | 114 (17) | 42 / 27 / 45 | 0.564 | +0.064 | [−0.014, 0.143] | 0.109 | 0.144 |
| V (no VOICES rule) vs A | Sonnet, primary | 108 (17) | 41 / 24 / 43 | 0.574 | +0.074 | [−0.005, 0.154] | 0.072 | 0.144 |
| P (person and tense fix) vs A | Sonnet, descriptive | 108 (17) | 37 / 30 / 41 | 0.533 | +0.033 | [−0.052, 0.117] | 0.445 | n/a |
| N vs A | strict, descriptive | 114 (17) | 51 / 41 / 22 | 0.541 | +0.041 | [−0.059, 0.142] | 0.399 | n/a |
| V vs A | strict, descriptive | 108 (17) | 55 / 33 / 20 | 0.598 | +0.098 | [0.016, 0.180] | 0.028 | n/a |

- **Decision, as registered.** Neither H1 nor H2 is rejected under Holm (both adjusted p 0.144). Both contrasts are off
  the instrument floor (ties 0.39 and 0.40 for Sonnet). The reading is "E4's loss is not localised by this design":
  for N and for V, no preference difference detectable, which is not equivalence, and a lever carrying less than about
  two thirds of E4's loss would likely not be detected. **Both levers stay.** No product change follows.
- **What it does and does not say.** All five point estimates lean toward the arm without the lever, and none of the
  Sonnet intervals excludes zero. The strict judge's V contrast has an unadjusted p of 0.028; without a primary
  rejection it is descriptive by the rule above and is not read as a finding. It is the one place a follow-up would
  look first. The run-unit sensitivity agrees with the cluster analysis on every line (largest shift in p: V under
  Sonnet, 0.072 to 0.106).
- **The judges agree on barely half the pairs.** Of 222 pairs both rated, their outcomes match on 118 (0.53), with
  three outcomes possible. The strict judge ties half as often (0.19 against 0.39). Two judges that disagree this much
  on single pairs bound what any one-judge preference contrast of this size can establish, and that is the more
  durable result of the wave: a preference instrument on these chapters needs a human anchor before a contrast under
  0.1 can be decided.
- **Coverage.** Sonnet: N 114 rated, V 108, P 108. Strict: N 114, V 108, as required (it rated every pair the primary
  rated on the primaries). Excluded under SPEC-96's rule: six pairs per contrast with no scenes on either side, and
  six unpaired P pairs. No pair was rated twice with different outcomes.
- **Spend.** $24.60 of the $30 cap: Sonnet $10.23, strict $14.38. December's experiment line had $35.

### Conduct notes
- **Pins held.** Seed 20261201, app sha ebed0aa, day-file digest 51f4775, one strict model across all strict reports
  (the analyzer refuses otherwise). All 57 bundles record harness sha efbd508, and `git diff 2fd0530 efbd508 -- app
  alembic alembic.ini requirements.txt evals .github/workflows/evals.yml` is empty, checked by hand before the
  analysis as the amendment requires. Before the analysis only `--counts` output and costs were read.
- **Twenty-seven runs judged nothing, at no API cost.** Two day units hold a primary-arm run with no chapters
  (Frankenstein "W21 day 6", whose N run has no chapter rows; Wuthering "W21 day 5", whose A and V reports hold no
  labelled arm run; both days were re-run in wave 21 as "6r" and "5r", which were judged). The step correctly built
  zero pairs for them, and the coordinator's dispatcher, which counted a unit as done only when a bundle listed its
  pairs, re-sent them 22 and 5 times before it was stopped and corrected. The cost was about seventy minutes of CI
  time and 27 empty bundles on `eval-results`; no pair was judged twice and nothing was read. The dispatcher lives
  outside the repository; the lesson for the next one is to take "zero pairs, not stopped" as done.
- **The strict cap.** The dispatcher first ran the strict judge under a $14 split of the coordinator's own choosing.
  When it became clear that split would stop the pass a few units short, the split was replaced with the registered
  bound (the wave's $30 less Sonnet's $10.23). This was decided on cost and coverage counts alone, before any outcome
  was read, and the wave total stayed under the registered cap.
- **A container restart** stopped the dispatcher once mid-pass; it holds no state and resumed from `eval-results`.
- **The pin on `main` lifts** with the last judge run (46571787397, 2026-12-01). The work that waited on it
  (`docs/scoreboard.md`, follow-ups) can now merge.

### What follows
The plan's line for "more pairs for a close contrast" is not taken up as written: adding Sonnet pairs to a contrast
whose two judges agree on 53% of pairs buys precision on an instrument that is not anchored. The better use of the
remaining credit is the anchor itself and the items that do not depend on this instrument (items 3 to 5).

## The credit push (2026-12-09, directed by the user: "We need to use the credit fast")

About $72 of the credit and six days remained, with $65 spendable inside the budget lines (gate $30, release $20,
experiment $10.40, calibration $5). The lines are not raised. Written before any outcome of these runs is read;
generation of the first run had started, nothing had been judged. Until each analysis only counts and costs are read.

**The sha is a label here, not a code difference.** Commits 350a49a, 9c8a91a and 56a9549 hold the same `app`,
`alembic`, `alembic.ini` and `requirements.txt` trees (checked by tree hash). `chapters_compare` pairs two runs by app
sha and refuses two runs at one sha, so runs of the same code are told apart by which of the three they were booted
with: Claude-written at 350a49a ("A1") and at 56a9549 ("A2"), Flash-Lite-written at 9c8a91a ("F"). All use the frozen
outlines of E4 and wave 21 (Dracula 40651541095, Wuthering 41125885372, Frankenstein 40651268575), chapters 1 to 6,
one replicate. Every run carries a per-run cap.

| Work | Line | What it answers |
|---|---|---|
| **A/A** (item 4): A1 against A2, three books, Sonnet both orders | gate | The preference compare's null on the paid path: what a comparison of the same code with itself returns |
| **Writer** (item 3, reduced): F against A2, three books | experiment | Whether Sonnet and the free chain prefer Claude-written chapters to Flash-Lite-written ones at the same code |
| Claude-written row: holdout from `holdout-v1`, then Dracula, Frankenstein and Wuthering from `main` | release | The scoreboard's steps on the paid writer, holdout beside development |
| Holdout row repeated twice, free writer | release | Whether the first row's holdout gaps exceed draw-to-draw noise |
| Dracula, every step, Claude-written, two passes | gate | A first noise band for the paid path's step scores |
| Sonnet and strict retests of P2's set; strict and Sonnet on the S4 set | calibration | Test-retest agreement of each judge with itself |

**A/A, registered.** Statistic: `evals.chapters.analyze` with `--old 350a49a --new 56a9549`, Sonnet's P(new over
old) pooled over the three books' pairs, cluster bootstrap 95% interval. The expected value is 0.5. The A/A **passes**
if the interval contains 0.5. If it does not, the compare has a bias or the two runs differ in something other than
code, and no preference result from this instrument is read until that is explained. The interval's half-width is
reported whatever the outcome, as the precision of this one estimate and nothing more: it is not a minimum detectable
effect. What a compare of this size can detect is the analyzer's own power calculation (`detectable` in
`evals/chapters/analyze.py`), reported with the tie share and replicate count it assumes.
About 17 pairs are expected (Frankenstein's outline chapter 3 fails on both sides, D98-5).

**Writer, registered.** Same statistic with `--old 9c8a91a --new 56a9549`: P(Claude-written over Flash-Lite-written).
One-sided reading is refused: the result is "Claude preferred" if the interval lies above 0.5, "Flash-Lite preferred"
if below, otherwise "no difference detectable at this size". Sonnet judging Claude's prose is a same-family judge, so
the free chain's verdict is reported beside it and a disagreement in sign reads "judge-dependent". The analyzer's
decision line names waves 17 and 18; it is disregarded. Exploratory, development corpora, not human-anchored, feeds
no gate. The Claude-written side is the A/A's A2 run, so the two results share those chapters and are not independent.

**The rest is descriptive.** The release rows and noise bands are recorded in `docs/scoreboard.md` as measured; the
holdout is recorded and never tuned against (SPEC-94). The calibration retests are read as counts by this session;
scoring against the reader's key is for whoever may read the key.

### Extension (2026-12-10, directed by the user: "Continue, still have $40 credit")

Written with 19 of the queue's runs complete and four still to run, before any judged outcome of the credit push has
been read (costs, counts and run conclusions only). The month's ledger stood at about $58 of $100, and the lines had
about $10 (gate), $9 (experiment), $1 (release, after the two rows still queued) and $3 (calibration) left. The lines
are still not raised, so about $23 of the remaining credit is spendable; the rest needs the owner to change
`EVAL_CLAUDE_LINES`. Because nothing has been read, these additions are not chosen by outcome.

| Work | Line | What it answers |
|---|---|---|
| **Writer, second draw**: fresh Flash-Lite chapters ("F2", booted at 9c8a91a) against the A/A's other Claude run (A1, 350a49a), three books | experiment | Whether the Writer result repeats on chapters that share nothing with the first comparison |
| Continuity on `cel` with the checker on Claude, five passes | experiment | Whether the paid model detects the planted contradictions the free default misses (scoreboard, "Continuity on `cel`, measured") |
| Wuthering and Frankenstein, every step, Claude-written, two passes each | gate | Noise bands for the other two development books on the paid path |
| Sonnet and strict answer P2's set a third time | calibration | A third draw for each judge's agreement with itself |

**Writer, second draw, registered.** Same statistic and the same three-way reading as "Writer, registered", with
`--old 9c8a91a --new 350a49a`, over the three new compare reports only. It shares no chapter with the first Writer
comparison, so the two are independent draws of the same question. The replication **agrees** if both readings fall
in the same one of the three classes, per judge. A pooled estimate over both draws may be reported beside them and is
labelled as pooled; it replaces neither. Exploratory, as before.

**Continuity on Claude, descriptive.** Detected plants of five per pass and control findings per pass, set beside the
recorded Flash-Lite and stronger-Flash runs. Five passes of five plants cannot carry a test worth registering; the
per-plant counts are reported as counts. It informs the open routing decision and does not make it.

The two calibration retests of the S4 set each stopped after three of four books (the app limits registration to
three users an hour and the harness registers one per book); the fourth book is run on its own for each judge.

## Result (2026-12-10): the credit push

All 37 queued runs finished. Each registered analysis was run once, after its last compare run; the outputs are in
`docs/specs/results/credit-push/`. Everything here is exploratory, on development corpora, with no human anchor.

**A/A passes, at the edge, and shows what the instrument does with equal chapters.** Sonnet's P(A2 over A1) is 0.41,
95% interval [0.32, 0.50], over 17 pairs (one pair of 18 was empty on both sides; half-width 0.09). The interval
contains 0.5 only as its upper bound, so the registered reading is a pass and a marginal one. Behind the number:
Sonnet changed its answer with the presentation order on 14 of 17 pairs and held one answer on 3, all three for the
same run. The free chain rated all 17 and held an answer on none. Rubric scores did not separate the two runs
(Sonnet's rubric mean 0.69 against 0.73, difference -0.04 [-0.08, 0.01]). A sign test on the three held answers
cannot reject chance (two-sided p 0.25), so no bias is claimed, and three of three in one direction is recorded as
worth a larger A/A before any small preference effect is believed.

**What a compare of this size can detect.** `detectable(17, ties, 1)` at 80% power returns no win rate at the A/A's
tie share (14 of 17: with that many order-flipped pairs the largest possible win rate is 0.59 and no value reaches
80% power), and 0.82 with no ties (0.85 at 16 pairs). A three-book, six-chapter, one-replicate compare therefore
detects only a large preference, and only when the judge holds its answers across orders.

**Writer: Claude preferred, by Sonnet, in both draws.** First draw (F against A2): Sonnet 1.00 over 17 pairs, the
same answer in both orders on all 17. Second draw (F2 against A1, sharing no chapter with the first): 1.00 over 16
pairs, 16 of 16 order-consistent (Wuthering's free run wrote five of six chapters in 48 minutes, and the analyzer
excluded the sixth pair as quota on the free side). The replication **agrees** for Sonnet. Pooled, and labelled as
pooled: 33 of 33. The bootstrap interval is degenerate at [1, 1] because no pair went the other way; it is not a
statement of certainty. Sonnet's rubric mean is 0.70 against 0.46 (difference 0.24 [0.18, 0.29]) and 0.71 against
0.46 (0.25 [0.20, 0.30]).
- **The free chain's verdict is uninformative, not opposed.** It rated 5 of 17 pairs in the first draw and 3 of 16
  in the second (the rest unrated: its providers' quota), and every rated pair flipped with order. It reads "no
  difference detectable" in both draws, which agrees with itself and neither confirms nor contradicts Sonnet. The
  registered "judge-dependent" reading needs a disagreement in sign, and there is none.
- **Caveats that bound the claim.** The judge is from the writer's family. The Claude-written chapters are about a
  fifth longer (1,825 against 1,502 words a chapter; 1,797 against 1,458), and the compare does not control for
  length. The first draw shares its Claude-written chapters with the A/A. What is established is that this judge
  prefers these chapters consistently and by a wide margin; whether a reader would is P2's unanswered question.

**Continuity on Claude finds every planted contradiction.** Five passes on `cel`, five of five plants in each,
including the object in two places that neither free model found in 14 earlier draws. The checker did run on Claude
(the report's usage shows ten continuity calls, $0.62, and no other provider). It also raised 3, 3, 5, 3 and 4
findings on the control text, the same three in every pass: a character placed in a room the canon does not put
them in, twice, and a timeline that moves faster than the synopsis says. Those may be real disagreements between
the control excerpt and the canon summary, in which case the control is not clean; that is not adjudicated here.
The table is in `docs/scoreboard.md`. The routing decision stays the owner's.

**Release rows and noise bands** are in `docs/scoreboard.md` (2026-12-10).

**Calibration retests, as counts.** No answer was scored against the reader's key.

| Set | Judge | Order-consistent items, per draw | Same answer in both draws of this push |
|---|---|---|---|
| P2's 16 items, both orders | Sonnet | 16 of 16, 15 of 16 (14 on record) | 31 of 32 prompts |
| P2's 16 items, both orders | strict | 14 of 16, 13 of 16 (13 on record) | 31 of 32 prompts |

On the same draws the two judges gave the same answer on 30 and on 28 of 32 prompts. On the S4 set (33 items, one
order: 20 preference items and 13 attribution items) each judge answered once here and the two agree on 26.

### Conduct notes
- **Two noise-band runs were starved by their own caps.** The Wuthering and Frankenstein runs show as failed with a
  poll timeout in the ensemble step. The scene's last state was `paused`: the app pauses generation when the run's
  cost ceiling is reached, and these runs recorded $4.90 of a $5.00 ceiling and $4.47 of $4.60. Dracula's band ran
  at earlier code where the ensemble step was skipped, and its cost was the basis for the caps. So Wuthering has two
  passes of extraction, ingestion and retrieval and one of the rest; Frankenstein has two passes except that the
  second revise was starved (scored 0.00, reported and not read as a quality result) and neither has an ensemble
  score. A full two-pass run with the ensemble needs a ceiling near $8, which the gate line no longer holds.
- **The S4-set retests** stopped at three of four books (three registrations an hour); the fourth ran alone.
- **Runs from tag `holdout-v1`** fail the attribution step on the holdout corpora (fixed on `main` after the tag)
  and show as failed; their other steps are complete. The `cel` continuity run shows as failed because the `cel`
  gate expects an outline step.
- **Spend.** December's ledger stands at about $75.0 of $100: gate $29.87 of $30, experiment $26.89 of $35 (wave 22
  included), release $16.58 of $20, calibration $1.66 of $5. No line was raised and no run was refused.

### What follows
1. The preference compare cannot see small effects on same-code chapters; a wave's "no difference" at this size is
   close to uninformative. A larger A/A (replicates, so that 3 of 17 becomes a rate) comes before any further use of
   the compare for small contrasts.
2. The writer contrast is large enough to matter to the product's free-first tiering, and is one human-anchored
   check away from being a claim: the same pairs put to a reader, length-matched.
3. Open with the owner: routing the continuity check, the control text's three recurring findings, and whether to
   raise `EVAL_CLAUDE_LINES` for the remaining credit.

## Second extension (2026-12-10, directed by the user: "Still have $20 to use")

Written after the result above, so these additions are chosen knowing it; none revisits a registered reading. The
lines are still not raised: gate has $0.13 left, experiment $8.11, release $3.42, calibration $3.34. No new
Claude-written chapters were planned at first, because the work that needs them (a larger A/A) belongs to the gate
line; the last paragraph of this section records the one exception the user approved.

| Work | Line | What it answers |
|---|---|---|
| The A/A's 17 pairs judged twice more by Sonnet, same chapters (compare only, six runs) | experiment | Whether the three held answers belong to those chapter pairs or to the judge's draw |
| Free writer, Dracula, Frankenstein and Wuthering at current `main`, every step, two passes | release | A free-writer development row at the code of the paid row, with a band |
| Sonnet and strict answer the S4 set a second time | calibration | Each judge's agreement with itself on the second set |

**A/A re-judged, registered.** For each of the 17 rated pairs, each judging gives one of three outcomes: held for
A1, held for A2, or flipped with order. Reported: the count of pairs with the same outcome in all three judgings,
and what the three pairs held in the first judging do in the other two. Reading: if at least two of those three are
held for the same run in both re-judgings, the held answers are a property of the chapters (two draws of one code
can differ enough for this judge to see), and the A/A's lean is draw-to-draw variation in the writing. If at most
one is, they are judge noise. Anything between is reported as unresolved. The registered A/A statistic is not
recomputed from the re-judgings and the pass stands as recorded. Judge test-retest is experiment-tier work by
SPEC-95 E1's precedent.

**The rest is descriptive**: the free row and its band go into `docs/scoreboard.md`; the calibration retests are
counts, not scored against the reader's key.

**A third A/A run, one book, on the experiment line (approved by the user, 2026-12-10).** Asked "Charge one book of
a third A/A run (Dracula, about $3.50) to the experiment line?", the user answered "Yes". The A/A is gate-line work
and that line is spent, so this charge is the user's decision and not a reading of the tiers. Dracula's six
chapters are written once more by Claude, booted at 9c8a91a as a label ("A3"; same code, as above), and compared
with A1 and with A2: 12 new same-code pairs, Sonnet in both orders. Registered: the count of pairs held and
flipped, and for held pairs which run they favour, reported beside the first A/A's 3 held of 17. The two compares
share A3's chapters and are not independent. A pooled P over all 29 pairs may be reported, labelled as pooled and
as Dracula-heavy; the first A/A's registered statistic and its pass stand as recorded.

## Result (2026-12-10): the second extension

Fourteen runs, all finished. Analyzer outputs are in `docs/specs/results/credit-push/`.

**The A/A's 17 pairs, judged three times by Sonnet.** The chapters are the first A/A's; only the judging is new.

| Judging | Compare runs | P(A2 over A1) | Held in both orders |
|---|---|---|---|
| first (registered A/A) | 48438868558, 48451749264, 48461811142 | 0.41 [0.32, 0.50] | 3 of 17 |
| second | 48565145619, 48567994385, 48570906859 | 0.47 [0.35, 0.59] | 5 of 17 |
| third | 48572997477, 48575953363, 48578576098 | 0.44 [0.29, 0.59] | 6 of 17 |

Twelve of the 17 pairs have the same outcome in all three judgings: ten flipped with order every time and two were
held for A1 every time. The other five:

| Pair | first | second | third |
|---|---|---|---|
| Frankenstein 5 | A1 | A1 | flipped |
| Frankenstein 6 | A1 | A1 | A1 |
| Wuthering 3 | A1 | A1 | A1 |
| Dracula 4 | flipped | A2 | A2 |
| Frankenstein 1 | flipped | A2 | A2 |
| Dracula 1 | flipped | flipped | A1 |
| Dracula 6 | flipped | flipped | A1 |

(The first three rows are the pairs held in the first judging; two of them are among the twelve.) Frankenstein's
third chapter was empty on both sides in every judging and is excluded as before.

*Reading, as registered.* Two of the three first-held pairs are held for the same run in both re-judgings, so the
held answers are a property of the chapters: two draws of one code can differ enough for this judge to prefer one
in either order, and the first A/A's lean toward A1 is draw-to-draw variation in the writing. Not registered, and
reported as observation: the judge's own draw also moves pairs across the held line (five of 17 pairs changed
outcome between judgings), no pair was ever held for A1 in one judging and A2 in another, and the two pairs held
for A2 in both re-judgings mean the first judging's "all three held pairs favour A1" was partly the draw of the
judge. Across the three judgings the held pairs split 10 for A1 and 4 for A2. The free judge was unavailable in
both re-judgings and rated nothing.

**Third A/A, Dracula (chapters written by run 48557639954, $2.25).** Twelve new same-code pairs, Sonnet in both
orders.

| Compare | Run | Held | Held for | Flipped | P(A3 over the other) |
|---|---|---|---|---|---|
| A3 with A1 | 48560269573 | 3 of 6 | A3, A3, A1 | 3 | 0.58 [0.33, 0.83] |
| A3 with A2 | 48562974871 | 2 of 6 | A3, A2 | 4 | 0.50 [0.25, 0.75] |

Five of 12 held, beside the first A/A's 3 of 17. The two compares share A3's chapters and are not independent.
Pooled over all 29 pairs, later-written run over earlier, the rate is 0.47; this is pooled across three compares
and Dracula-heavy (18 of the 29 pairs), and is not a registered statistic. Mean words per chapter were 1,853 (A3),
1,843 (A1) and 1,829 (A2). The first A/A's registered statistic and its pass stand as recorded.

**What the two together say.** On same-code chapters this judge holds its answer in both orders for somewhere
between a fifth and two fifths of pairs, and the held answers point both ways. A held pair is therefore weak
evidence about code: the preference compare's unit of evidence is the rate over many pairs, and a contrast needs
to clear the same-code held rate (8 of 29 here, first judgings only) and its two-way split before it is read as an
effect. The Writer contrast (33 of 33 held, one direction) does; nothing smaller measured so far does.

**Free-writer development row (run 48581607927, release line, $0.47).** Incomplete. The run wrote on the free
tiers for three hours and forty minutes and exhausted them: Dracula has every step but the ensemble, Frankenstein
lacks the ensemble and has one pass of several steps, and Wuthering has retrieval only (its other steps timed out
waiting on the free quota or were refused with the app's quota message). What was scored is in
`docs/scoreboard.md`; the row has no band for Wuthering and is not a complete free-writer row at the paid row's
code. Three books at two passes in one run is more than a day's free quota; one book per run is the size that fits.

**The S4 set a second time, as counts.** No answer was scored against the reader's key. 33 items, one order.

| Judge | Same answer in both draws |
|---|---|
| Sonnet | 30 of 33 |
| strict | 32 of 33 |

The two judges agree with each other on 26 items in the first draw and 28 in the second, and all four answer sets
agree on 25. On the 13 attribution items (81 attributed lines) strict gave the same line-by-line answer both times
and Sonnet differed on one line.

### Conduct notes
- **Nine dispatches were rejected before doing anything.** The first attempt passed an `experiment` name to
  experiment-tier runs dispatched from `main`; the workflow requires such a run to come from its harness tag
  (SPEC-98 D98-1) and failed each at the guard (runs 48554828090 through 48557450882). Nothing was generated,
  judged or spent. The name was dropped from the inputs, so these runs are experiment-tier by line and carry no
  experiment name in their reports.
- **Two calibration runs show as failed** (48625946329, 48628149782) for the reason recorded above: the `cel` gate
  expects an outline step. Their answers are complete.
- **The free-writer run shows as failed** for the quota exhaustion described above.
- **Spend.** The second extension cost $6.41: experiment $4.91 (the third A/A's chapters $2.25, eight compares
  $2.66), release $0.47, calibration $1.04. December's ledger stands at about $81.4 of $100: gate $29.87 of $30,
  experiment $31.80 of $35, release $17.05 of $20, calibration $2.70 of $5. No line was raised and no run reached
  its ceiling.

### What follows
1. A same-code held rate is now measured (8 of 29) and belongs in the compare's reading rule: the next wave's
   pre-registration should state it and require a contrast to exceed it in one direction.
2. The free-writer development row is still owed, one book per run.
3. Still open with the owner: routing the continuity check, the control text's three recurring findings, and
   `EVAL_CLAUDE_LINES`.

## Third extension (2026-12-10, directed by the user: "Still $14")

Written after the second extension's result, so chosen knowing it; none of it revisits a registered reading. The
lines are still not raised, so of the $14 about $8.6 is reachable: experiment $3.20, release $2.95, calibration
$2.30, gate $0.13.

| Work | Line | What it answers |
|---|---|---|
| A third A/A draw for Frankenstein: six chapters written once more by Claude, compared with A1 and with A2 | experiment | Whether the same-code held rate measured on Dracula holds on a second book |
| The free-writer development row again, one book per run, two passes | release | The row the second extension left incomplete |
| Sonnet and strict answer P2's set twice more and the S4 set once more | calibration | Each judge's agreement with itself over four draws (P2's set) and three (S4 set) |

**Frankenstein's third A/A, on the experiment line (approved by the user, 2026-12-10).** Asked "Charge a
Frankenstein third A/A run to the experiment line?", the user chose "Yes, Frankenstein A/A". As with Dracula's, the
A/A is gate-line work and the charge is the user's decision, not a reading of the tiers. The chapters are written
from the frozen outline at 9c8a91a as a label ("A3"; same code) and compared with A1 and with A2, Sonnet in both
orders. Registered: the count of pairs held and flipped and, for held pairs, which run they favour. A chapter empty
on either side is excluded or forfeited by the analyzer's existing rule and reported as such (Frankenstein's third
chapter was empty in both earlier draws). Also reported: the same-code held rate over first judgings pooled across
the first A/A, Dracula's third and this one, labelled as pooled and as sharing chapters between compares. The pooled
rate is descriptive. Stated before the runs: the second extension's 8 of 29 is the reference, and the rule is
applied to this run's pairs alone. The run agrees with the reference if its held count lies in the central 90
percent of a binomial at 8/29 for the number of rated pairs: 1 to 5 of 10, 1 to 6 of 11 or of 12. Outside that,
the held rate is reported as book-dependent and no single figure is carried into a later pre-registration. At
this size the rule can only reject a large difference (no held pair, or more than half held), and agreement is
reported as "not shown to differ", not as a confirmed rate. The first A/A's registered statistic and pass stand.

**The rest is descriptive**: the free row goes into `docs/scoreboard.md` beside the incomplete one, run one book at
a time after the free tiers' daily reset and repeated on a later day for any book the quota starves again; the
calibration draws are counts, not scored against the reader's key.

## Result (2026-12-11): the third extension

Seventeen runs. Analyzer outputs are in `docs/specs/results/credit-push/`.

**Frankenstein's third A/A (chapters written by run 48675848798, $2.04).** Five of six chapters were written; the
third came out empty, as it did in A1 and in A2, and is excluded as both-empty.

| Compare | Run | Held | Held for | Flipped | P(A3 over the other) |
|---|---|---|---|---|---|
| A3 with A1 | 48677787173 | 2 of 5 | A3, A1 | 3 | 0.50 [0.20, 0.80] |
| A3 with A2 | 48679489408 | 0 of 5 | | 5 | 0.50 [0.50, 0.50] |

*Reading, as registered.* Two of the 10 rated pairs are held, which is inside the registered 1 to 5, so
Frankenstein's same-code held rate is not shown to differ from the reference of 8 of 29. This does not confirm a
rate: the rule could only have rejected no held pair or more than half. Descriptive, pooled over first judgings and
sharing chapters between compares: 10 of 39 same-code pairs held, 6 for the earlier-written run and 4 for the later. Mean words per
chapter were 1,758 (A3), 1,741 (A1) and 1,797 (A2).

**A defect this run isolates.** Frankenstein's third outline chapter has now produced no text in three independent
Claude-written draws from the frozen outline (run 40651268575), while the other five chapters wrote normally each
time. Three for three is not chance at this rate; the chapter step fails on that outline entry, silently as far as
the run's conclusion goes (the run reports "5/6 chapters written" and succeeds). Not diagnosed here. It costs
every Frankenstein compare from this outline one pair in six.

**Calibration draws, as counts.** No answer was scored against the reader's key.

| Set | Judge | Draws | Same answer in every draw | Order-consistent items, per draw |
|---|---|---|---|---|
| P2's 16 items, both orders (32 prompts) | Sonnet | 4 | 31 of 32 | 16, 15, 15, 15 of 16 |
| P2's 16 items, both orders (32 prompts) | strict | 4 | 31 of 32 | 14, 13, 14, 13 of 16 |
| S4 set (33 items, one order) | Sonnet | 3 | 29 of 32 (one answer unparseable in the third draw) | |
| S4 set (33 items, one order) | strict | 3 | 31 of 33 | |

The two judges gave the same answer on 30, 28, 29 and 28 of P2's 32 prompts across the four draws, and on 25, 27
and 26 of the 32 S4 items both answered in every draw; all six S4 answer sets agree on 24. Each judge is far more
stable against itself than the two are against each other, and strict's order-inconsistency on two or three of 16
items recurs in every draw.

**The free-writer development row** is complete for Wuthering and Frankenstein (two passes of every step) and has
at least two draws of every step for Dracula across this run and the second extension's. It is in
`docs/scoreboard.md`. One book per run fits the free tiers; the third run of the morning (Dracula) lost its second
pass to them.

### Conduct notes
- **Three calibration dispatches were wasted by ceilings I set too low.** Two Wuthering runs (48685767798,
  48687057137) answered nothing and cost nothing: the step compares its worst-case estimate ($0.17, priced at the
  strict judge) with the run's ceiling and skips itself, and I had set $0.15 and $0.08. A third (48687901622)
  answered one of six items for $0.02: the app admits a paid call only if what is already spent plus that call's
  worst case fits the ceiling, and $0.20 admits one strict call. The repeats at $0.20 (Sonnet) and $0.40 (strict)
  completed. A run's ceiling needs to clear the step's printed worst case with room for one more call, not the
  cost the previous draw recorded.
- **The reading rule was corrected before any run.** The automated review of the registration pointed out that the
  agreement rule pooled the reference pairs into what it tested; the rule above replaced it in the registration
  itself (pull request 102).
- **The session's container was restarted twice and then replaced** during the queue. Runs execute on Actions and
  none was lost or dispatched twice; the downloaded reports were fetched again by run id.
- **Two calibration runs show as failed** (48684992994, 48686326880) because the `cel` gate expects an outline
  step, and **Dracula's free run shows as failed** (48752352136) for the starved second pass.
- **Spend.** The third extension cost $5.45: experiment $2.68, calibration $1.66, release $1.11. December's ledger
  stands at about $86.8 of $100: gate $29.87 of $30, experiment $34.48 of $35, release $18.16 of $20, calibration
  $4.36 of $5. No line was raised.

### What follows
1. The same-code held rate (10 of 39, both directions) goes into the next pre-registration as the floor a
   contrast must clear in one direction.
2. ~~The empty Frankenstein chapter is a bug to trace before that book is used in another compare.~~ **Corrected
   2026-12-13:** this was already traced, and the line above was my lapse. It is SPEC-98 D98-5 (diagnosed
   2026-11-15, repaired for new outlines 2026-11-19). The third draw's report (run 48675848798) shows the same cause:
   the stored outline the same-code runs reuse (from run 40651268575, 2026-10-28, before the repair) plans chapter 3
   around the creature, who is not in the renamed corpus's cast, so its beats name no cast member and the product
   refuses the chapter with 422 "Pick at least one character from the cast" before any model call. The chapter is
   therefore empty in every draw from that outline, at no cost, and says nothing about the writer. What remains is a
   choice for the next Frankenstein compare: keep the stored outline and five chapters (comparable with these
   draws), or draw a fresh outline under the repair and accept that it is a different outline.
3. The experiment and gate lines are spent. What is left of the credit needs `EVAL_CLAUDE_LINES` raised, which is
   the owner's.

## Fourth extension (2026-12-13, directed by the user: "Credit is back to 110 ... Fan out max usage")

Written before any of these runs exists. The user reports the credit refilled to $110, to be used within three days.
December's ledger stands at about $86.8 of the $100 month, and the lines have $3.13 left between them (experiment
$0.52, release $1.84, calibration $0.64, gate $0.13). **Nothing here can run until the owner raises the lines and
the month's budget**: the coordinating session attempted a dated override in `evals/spend.py` and was refused, as it
should be, so the change is the owner's. **Raised 2026-12-13, by the owner's approval of that one edit:**
`MONTH_LINES` in `evals/spend.py` sets December 2026's experiment line to $125 ($34.48 spent plus $88 planned) and
its release line to $32 ($18.16 spent plus $9.50), and no other month's; the month's budget is each dispatch's
`claude_monthly_usd` of 197. The repository variable `EVAL_CLAUDE_LINES` still overrides both. About $98 is
planned; the rest is margin for estimates.

**Why this and not more of the same.** The pushes so far say three things about the preference compare on
Claude-written chapters: Sonnet holds an answer across orders on about a quarter of same-code pairs (10 of 39);
its rubric mean separates writers tightly (0.24 [0.18, 0.29]) and does not separate one code from itself (-0.04
[-0.08, 0.01]); and wave 22's two levers both leaned against the product on Flash-Lite-written chapters without
either being decided. The credit buys Claude writing and Claude judging, so the question it can answer is wave 22's,
asked where the paid tier is: on Claude-written chapters, with a null written in the same batch.

| Work | Line | Estimate | What it answers |
|---|---|---|---|
| **Levers on the paid writer.** Per book (Dracula, Frankenstein, Wuthering), four runs of six chapters at two replicates from the frozen outlines: shipped twice (S1, S2), `no_voices` (V), `no_excerpts` (N) | experiment | $68 | Chapters for the two rows below |
| Compares, Sonnet in both orders: S1 against S2; V against S1 and against S2; N against S1 and against S2 | experiment | $10 | A same-batch null of about 35 fresh, independent same-code pairs, and each lever read against both shipped runs |
| Every one of those compares judged a second time (compare only) | experiment | $10 | Which held answers belong to the chapters and which to the judge's draw |
| The Claude-written development row a second time (Dracula and Frankenstein, then Wuthering, every step) | release | $9.50 | A band for the paid development row, which has one pass |

The holdout row is not repeated: a holdout run is dispatched from its tag and reads that tag's lines, which only the
variable changes. If the owner sets the variable (`gate=30,experiment=125,release=38,calibration=5` covers it), one
more Claude-written holdout pass ($6.20, release) is the first use of the margin.

**Labels.** The application tree (`app`, `alembic`, `alembic.ini`, `requirements.txt`) is identical at 350a49a,
56a9549, 9c8a91a and 546053a (checked by tree hash, and identical at today's `main`). As before the sha is a label
for which run wrote the chapters: S1 at 350a49a, S2 at 56a9549, V at 9c8a91a with `ablation=no_voices`, N at 546053a
with `ablation=no_excerpts`. Outlines: Dracula 40651541095, Wuthering 41125885372, Frankenstein 40651268575, whose
third chapter cannot be written (D98-5) and is excluded on both sides wherever it appears, so about 35 pairs a
compare are expected (two replicates of 17 or 18 positions). Every run carries a per-run cap; all are dispatched
from one commit of `main`, and nothing touching `app`, `evals` or the workflow merges until the last compare.

**Null, registered.** `evals.chapters.analyze --old 350a49a --new 56a9549` over the three S1-against-S2 reports.
Reported: Sonnet's P with its cluster bootstrap 95% interval, the rubric-mean difference with its interval, and the
count of pairs held in one direction and flipped. The null **passes** if the P interval contains 0.5 and the rubric
interval contains 0. The held count is set beside the reference 10 of 39: it agrees if it lies in the central 90
percent of a binomial at 10/39 for the number of rated pairs (5 to 13 of 33 to 35 pairs), and is otherwise reported
as different from the earlier draws, with this batch's own rate used for the readings below. If the null fails, no
lever reading is made from this batch.

**Levers, registered.** For V and for N: `--old <shipped> --new <lever>` once against S1 and once against S2, so a
score above 0.5 means the judge preferred the arm **without** the lever, as in wave 22. Two readings per comparison,
both from the analyzer's output unchanged: P with its interval, and the rubric-mean difference with its interval.
The classes, fixed now:
- **the lever loses on the paid writer**: against S1 and against S2 alike, the P interval lies above 0.5 or the
  rubric interval lies above 0, and no interval in either comparison lies on the other side;
- **the lever helps on the paid writer**: the mirror image;
- **inconsistent**: the two comparisons give intervals on opposite sides, or the two readings do within one;
- **no difference detectable at this size**: anything else.
The comparisons against S1 and S2 share the lever's chapters, so agreement between them is one draw of the lever
arm against two draws of the shipped arm, not two confirmations. Two levers are read without a multiplicity
correction, and that is stated with any result. Stated before the runs: at a tie share near 0.74 a 35-pair
preference compare can show only a large effect, so the rubric difference is the more sensitive of the two
readings, and "no difference detectable" is not evidence that a lever is harmless. Exploratory, development
corpora, a judge from the writer's family, no human anchor, feeds no gate; the levers stay unless the user decides
otherwise, whatever the class.

**Second judging, registered.** Per pair, the outcome (held for one side, held for the other, flipped) in each of
the two judgings. Reported per compare: pairs with the same outcome twice, and for pairs held in the first judging
what the second gives. The registered statistics above are computed from the first judging only.

**The release row is descriptive** and goes into `docs/scoreboard.md` beside the first pass.

**Amendment (2026-12-13, with all twelve writing runs finished and one compare in six still to run; costs, run
conclusions and chapter counts read, no judged outcome read).** The writing runs cost $49 against the $68 estimated,
so the plan projects to about $81 and would leave some $19 of the raised experiment line unused. It goes to a
**third judging** of all fifteen compares (compare only, about $11), dispatched after everything above. Registered:
per pair, the outcome in each of three judgings and the majority outcome (a pair with three different outcomes has
none). Reported per compare: pairs with one outcome in all three, and the held count by majority beside the
first judging's. As in the second extension, every registered statistic above is computed from the first judging
only; the second and third describe how much of a held answer is the judge's draw. Frankenstein wrote 10 of 12
chapters in each of its four runs (the unwritable third chapter, once per replicate), and Wuthering and Dracula 12
of 12 in the runs read so far.

## Result (2026-12-14): the fourth extension

Fifty-nine runs, every one concluded successfully, all dispatched from one commit of `main` (b98f712; the
third-judging registration, pull request 107, merged after the last run). Analyzer outputs are in
`docs/specs/results/credit-push/` (files `ext4-j1-*` are the first judging and carry the registered statistics;
`ext4-j2-*` and `ext4-j3-*` are the re-judgings, descriptive). Every compare rated 34 pairs: 12 for Dracula, 12 for
Wuthering and 10 for Frankenstein, whose unwritable third chapter (D98-5) is excluded as both-empty in each
replicate. No pair was left unrated.

**The null fails, so no lever reading is made from this batch.** First judging, `--old 350a49a --new 56a9549` over
runs 49079109073, 49109583016 and 49126436726:

| Reading | Value | Registered test | Outcome |
|---|---|---|---|
| Sonnet's P(S2 over S1) | 0.574 [0.515, 0.647] | interval contains 0.5 | **fails** |
| Rubric-mean difference (S2 − S1) | 0.010 [−0.020, 0.039] | interval contains 0 | passes |
| Held in one direction | 5 of 34, all five for S2 | 5 to 13 agrees with 10 of 39 | agrees, at the low edge |

The registered rule needs both intervals to pass, and the P interval does not. The mechanism is visible in the
counts: 29 of 34 pairs flipped and count as ties, and all five held pairs went the same way, so no bootstrap
resample over 17 outline chapters can put a held pair on S1's side and the percentile interval cannot reach 0.5.
Five of five in one direction has a two-sided sign probability of 1 in 16, and in the second and third judgings the
same chapters' held pairs split 3 to 1 and 3 to 2 with P intervals containing 0.5 (0.529 [0.471, 0.588], 0.515
[0.471, 0.559]). None of that changes the registered outcome, which is decided by the first judging alone. What
it does show is a property of the null as written: at this tie share, an A/A whose few held pairs happen to fall
one way fails the P test without any difference between the arms, so a future registration should test the null
on the held pairs (a sign test, or an interval on held pairs only) rather than on P with ties as halves.

**Lever outputs, recorded and not read.** The registration says no lever reading is made when the null fails, so no
class is assigned to either lever. The analyzer's first-judging outputs are kept beside the null's for the record:

| Compare (old → new) | Runs | P(new over old) | Rubric difference | Held |
|---|---|---|---|---|
| S1 → V | 49080595159, 49110867689, 49127831320 | 0.544 [0.456, 0.618] | 0.013 [−0.015, 0.040] | 9 of 34 |
| S2 → V | 49096055676, 49112236271, 49129528667 | 0.515 [0.426, 0.618] | 0.029 [−0.015, 0.074] | 11 of 34 |
| S1 → N | 49097378850, 49113947451, 49131004560 | 0.588 [0.485, 0.691] | −0.019 [−0.046, 0.005] | 12 of 34 |
| S2 → N | 49098488932, 49115479239, 49132845367 | 0.544 [0.471, 0.618] | 0.008 [−0.021, 0.035] | 9 of 34 |

Every one of these eight intervals contains 0.5 or 0. That is stated so nobody has to infer it, and it is not a
reading: had the null passed, both levers would have classed as "no difference detectable at this size", which the
registration already said is not evidence that a lever is harmless.

**Second and third judgings, as registered (descriptive).** Per pair, Sonnet's outcome is held for one side, held
for the other, or flipped. Outcomes from the same chapters judged three times:

| Compare | Same outcome in all three | Held in first judging | Of those, same in second | Of those, opposite in second | Held the same way in all three | Held by majority (first judging's held count) |
|---|---|---|---|---|---|---|
| S1 with S2 | 26 of 34 | 5 | 2 | 0 | 2 | 2 (5) |
| S1 with V | 24 of 34 | 9 | 7 | 0 | 4 | 10 (9) |
| S2 with V | 24 of 34 | 11 | 7 | 1 | 6 | 8 (11) |
| S1 with N | 20 of 34 | 12 | 9 | 0 | 5 | 11 (12) |
| S2 with N | 22 of 34 | 9 | 5 | 0 | 4 | 8 (9) |
| All | 116 of 170 | 46 | 30 | 1 | 21 | 39 (46) |

One pair in S1 with N had three different outcomes and has no majority. Across 170 pairs and three judgings, only
two pairs were ever held in both directions. So a held answer is very rarely reversed on re-judging; about a third
of first-judging held answers decay to a flip, and roughly as many flipped pairs become held, which leaves the held
count by majority close to the first judging's. Held answers belong to the chapters far more than to the judge's
draw, but a single judging's held set is noisy at its edges. The two S1-with-S2 pairs held in all three judgings
are both Wuthering chapters (replicate 1 position 2, replicate 2 position 5), both for S2; the first of them is
also held against S1 by V and by N in every judging, which points to one weak S1 chapter rather than to a
difference between the arms.

**The paid development row, second pass** (Dracula and Frankenstein run 49167105279, Wuthering run 49171410914),
is in `docs/scoreboard.md` beside the first. Same writer, same judge; the code is later (b98f712 against ecf6243
and 1820a68), and every pass draws a fresh outline, so each pass plans a different chapter. Most steps land within
0.1 of the first pass. Two do not: Dracula's attribution (0.43, then 0.53) and Frankenstein's prose (0.57, then
0.16). Frankenstein's second-pass chapter planned an unnamed stranger into its first scene, the judge capped three
of four scenes on cast fidelity (the first pass capped one), and the score fell with those caps. One pass of the prose step is one planned chapter, so a 0.4 swing between passes is
the band to read beside any single prose score.

### Conduct notes
- **The queue stalled three times** for session-worker restarts (about 3 hours on 2026-12-13 morning, 70 minutes
  that evening, 80 minutes overnight). Runs execute on Actions; none was lost or dispatched twice.
- **The writing runs cost $49 against $68 estimated**, which funded the third judging; that amendment was written
  and merged before any judged outcome was read.
- **The analyzer was run once per registered comparison** on the first judging, and once per comparison on each
  re-judging from its own directory (re-judgings share a batch id with the first, so they cannot be analysed
  together).
- **Spend.** The fourth extension cost $90.12: writing $48.91, first judging $10.62, second $10.67, third $10.66
  (experiment, $80.86 together), and the development row's second pass $9.25 (release). December's ledger stands at
  about $176.9 of the $197 month: experiment $115.34 of $125, release $27.41 of $32, gate $29.87 of $30,
  calibration $4.36 of $5. The holdout pass was not run; it needs `EVAL_CLAUDE_LINES`, which is the owner's.

### What follows
1. **The null's test needs rewriting before it gates anything.** P with ties as halves and a percentile bootstrap
   fails an A/A whenever its few held pairs fall one way. The next registration should test the null on held pairs
   (a sign test on held pairs, or an exact interval for their split) and keep the rubric interval as the second
   test.
2. **Same-code held rates now number four independent draws** (10 of 39 earlier; 5 of 34 here in the first
   judging, 4 and 5 of 34 in the re-judgings). At about one held pair in seven to one in four, a 34-pair preference
   compare on Claude-written chapters cannot separate levers of the size wave 22 asked about; the rubric difference,
   whose intervals here run about ±0.03 to ±0.045, is the reading to register first.
3. Wave 22's question (which wave 18 lever lost E4's preference) stays open on the paid writer.

## Fifth extension (2026-12-15, directed by the user: "Spend remaining credit")

Written before any of these runs exists. After the fourth extension, December's lines hold about $9.66 (experiment)
and $4.59 (release), and the credit window closes on 2026-12-16. The fourth extension's first follow-up is to test
the A/A null on held pairs rather than on P with ties as halves; this spends the experiment line on more same-code
pairs for that test, and the release line on a third pass of one development row. No lever is read here, and
nothing below revisits the fourth extension's registered outcome.

| Work | Line | Estimate | What it answers |
|---|---|---|---|
| Wuthering written a third time by the shipped code (S3), six chapters at two replicates from the frozen outline 41125885372 | experiment | $4.55 | Chapters for the two compares below |
| Compares S1 with S3 and S2 with S3 (Wuthering), Sonnet in both orders | experiment | $1.50 | 24 more same-code pairs |
| The three S1-with-S2 compares judged a fourth time | experiment | $2.20 | A fourth draw of the fourth extension's per-pair table |
| The Claude-written Wuthering development row a third time | release | $3.55 | A three-pass band for one development row |

**Label.** S3 is written at deb0511 (today's `main`), whose application tree (`app`, `alembic`, `alembic.ini`,
`requirements.txt`) is identical to 350a49a's, checked by hash. Every run carries a per-run cap below its line's
remainder, and all are dispatched from one commit of `main`.

**Held-pairs null, registered.** Over the first judgings of four same-code compares (the fourth extension's three
S1-with-S2 compares, and S1 with S3 and S2 with S3 here), each pair held in both orders is counted for the
later-labelled arm (`--new`) or the earlier (`--old`). Test: an exact two-sided sign test on the pooled held pairs.
The null is **consistent** if p is at least 0.05 and **rejected** otherwise. Stated now: the four compares share
chapters (S1, S2 and S3 each appear twice), so the pooled held pairs are not independent and the test is a check of
the instrument, not of any code. Reported beside it: the held count of S1 with S3 and of S2 with S3, each set
against the reference 10 of 39 (each compare has 12 pairs, six chapters at two replicates; a count agrees if it
lies in 1 to 6 of 12, the central 90 percent of a binomial at 10/39; corrected before any judging ran, after review
pointed out that the first text applied a 24-pair band to each compare), and each of those two compares' P and rubric-mean difference with their intervals, unread for any class.

**Fourth judging, registered.** The fourth extension's per-pair table for S1 with S2 is extended by a fourth
outcome per pair; reported: pairs with one outcome in all four, and the held count by majority (at least three of
four; otherwise none).

**The release row is descriptive** and goes into `docs/scoreboard.md` beside the first two passes.

## Result (2026-12-15): the fifth extension

Seven runs, every one concluded successfully, all dispatched from one commit of `main` (deb0511; the registration,
pull request 109, merged after the last run). Analyzer outputs are in `docs/specs/results/credit-push/` (`ext5-*`).

**Held-pairs null: consistent, narrowly.** First judgings of the four same-code compares, each held pair counted for
the later-labelled arm (`--new`) or the earlier (`--old`):

| Compare | Runs | Pairs | Held for `--new` | Held for `--old` | Flipped |
|---|---|---|---|---|---|
| S1 with S2, Frankenstein | 49079109073 | 10 | 2 | 0 | 8 |
| S1 with S2, Wuthering | 49109583016 | 12 | 2 | 0 | 10 |
| S1 with S2, Dracula | 49126436726 | 12 | 1 | 0 | 11 |
| S1 with S3, Wuthering | 49447408732 | 12 | 3 | 1 | 8 |
| S2 with S3, Wuthering | 49450224810 | 12 | 1 | 1 | 10 |
| Pooled | | 58 | 9 | 2 | 47 |

The exact two-sided sign test on 9 against 2 gives p = 0.065, which is at least 0.05, so the null is **consistent**
as registered. It is close to the line, and the lean is in one direction: across these compares the later-labelled
arm took nine of eleven held pairs. The registration said the pooled pairs share chapters, so this is a check of the
instrument, and it passes. Whether something in the compare favours the arm passed second (`--new` is the second
entry of `from_runs` in every one of these runs) is not tested here; the fourth extension's second and third
judgings of S1 with S2 split their held pairs 3 to 1 and 3 to 2 for S2 on the same chapters, which does not separate
an order effect from two strong S2 chapters.

Reported beside it, as registered and unread for any class:

| Compare | Held | Agrees with 10 of 39 (1 to 6 of 12) | P(S3 over the other) | Rubric difference (S3 − other) |
|---|---|---|---|---|
| S1 with S3 | 4 of 12 | yes | 0.583 [0.500, 0.667] | 0.018 [−0.015, 0.050] |
| S2 with S3 | 2 of 12 | yes | 0.500 [0.375, 0.625] | −0.001 [−0.042, 0.038] |

**Fourth judging of S1 with S2** (runs 49453263904, 49455447178, 49457227368): P(S2 over S1) 0.544 [0.471, 0.632],
11 of 34 held, rubric difference −0.013 [−0.053, 0.030]. Over four judgings, 20 of 34 pairs had one outcome every
time (18 flipped every time and 2 were held for S2 every time); by majority (three of four), 2 are held, both for S2, 29 flipped, and 3 have no
majority. The two held by majority are the two Wuthering chapters held in all three earlier judgings, and they are
held in the fourth as well. No pair was ever held in both directions across the four.

**The Wuthering development row, third pass** (run 49443574226, at deb0511) is in `docs/scoreboard.md` beside the
first two. Retrieval (0.50) and continuity (1.00) are identical in all three passes; prose reads 0.74, 0.77 and 0.76
with no scene capped; extraction, ingestion and attribution stay within 0.05 of the other passes. Outline (0.74,
0.73, then 0.62) and revise (0.87, 0.84, then 0.79) are the widest.

### Conduct notes
- **One registration error was corrected before any judging ran.** Review of pull request 109 pointed out that the
  agreement band was written for 24 pairs while each compare has 12; the band was corrected to 1 to 6 of 12 while
  the first writing run was still in progress.
- **Spend.** The fifth extension cost $11.64: experiment $8.14 (writing $4.59, five compares $3.55), release $3.50.
  December's ledger stands at about $188.5 of the $197 month: experiment $123.48 of $125, release $30.91 of $32, gate
  $29.87 of $30, calibration $4.36 of $5. What is left on each line is below the cost of any registered unit of work.

### What follows
1. The held-pairs sign test replaces P with ties as halves as the A/A check in the next registration. Its first
   use passed at p = 0.065, which is close enough to the line that the next A/A should be registered to test the
   presentation order too: swap which run is passed second in half the compares.
2. Same-code held rates now stand at 10 of 39, 5 of 34, 4 of 12 and 2 of 12 in first judgings: 21 of 97 pooled, about
   one in five.

## Decision (2026-12-17): the continuity check runs on Claude

Directed by the owner: "Please route the continuity check to Claude, the option your Dec 10 run on cel tested (run
48486113846, about $0.06 a call), knowing it keeps charging after the credit lapses on Dec 15 ... This covers the
continuity checker's model only." This closes the routing item left open in "What follows" of the credit push and of
the second extension.

**What changed.** The app chose a provider per author (R7.9): only authors in `ANTHROPIC_USERS` reached Claude. It
now also chooses per call: a purpose listed in `CLAUDE_PURPOSES` (unset means `continuity`) goes to Anthropic for
every author when `ANTHROPIC_API_KEY` is set (`provider_for_call` in `app/llm/providers.py`), and without the key it
stays where it was. The checker uses the default Claude model, the one the Dec 10 run measured. The continuity
report's recorded model and the check's cost estimate follow the same rule. A staged outline's check against its sources
calls the same checker, so it moves too, and the outline estimate prices that call on Claude and its stages on the
author's provider. No other purpose moves. BRD R7.10.

**Evidence it rests on.** Five passes on `cel` with the checker on Claude found five of five planted contradictions
each time, including the one no free model found in 14 draws (Result, 2026-12-10). Ten calls cost $0.62. The same
passes raised three findings on the control text in every pass; whether the control truly disagrees with the canon
is not adjudicated, so the checker on Claude may report findings an author judges spurious.

**Cost and limits.** About $0.06 a call, one call per 2,500 words checked, so a 25,000-word book costs about $0.60 a
full check. It is charged at list price once the credit lapses, and `MONTHLY_COST_CEILING_USD` is the cap that holds
it, as for R7.9 authors. The model can be moved back without a code change by setting `CLAUDE_PURPOSES` blank.

**Evals.** Push and gate runs carry no key, so their continuity step stays on the free default and the gate's
measurement does not move. A `claude=yes` run that writes with Claude already checked continuity on Claude. A
`claude=yes` run that only judges (`claude_generate=no`) sets `CLAUDE_PURPOSES` blank, so its continuity check stays
free as before.

## What is built
`arms_compare` (`evals/chapters/arms.py`) and its analyzer (`evals/chapters/arms_analyze.py`) implement the above;
`judge=strict` may run `arms_compare` or `calibration_answers` alone. Runs publish to the `eval-results` branch under
`experiment/untagged/` (see the amendment), and the analyzer reads them from there (`--results`).
