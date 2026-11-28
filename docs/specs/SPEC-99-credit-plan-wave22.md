# SPEC-99 — The December credit, and wave 22: which wave 18 lever lost preference
**Depends on**: SPEC-95 (E4), SPEC-96 and SPEC-97 (wave 21's chapters and results), SPEC-98 (tiers, P2's judge table, the
candidate gate). **Directed** by the user on 2026-11-28: "I have a budget of $98 on Claude platform to use by December
15. Help me create a plan to use that most effectively here". **Status**: plan; wave 22's pre-registration below is a
draft until it is signed, and nothing of wave 22 is judged before that.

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
| 2 | **Wave 22**: preference compare of N, V and P against A on wave 21's chapters, both orders, plus a strict second opinion on the primaries | experiment | ~ $22 |
| 3 | Claude-written chapters after the POV fix went live: 3 books × 6 chapters × 2 replicates, compared with Flash-Lite's | experiment | ~ $15 |
| 4 | The candidate gate on a release against itself, three times (SPEC-98 P3's A/A) | gate | ~ $5 |
| 5 | The first holdout run (`holdout-v1` was tagged at 570e4df on 2026-11-28) | release | ~ $3 |
| 6 | Batches and prompt caching measured on the runs above | – | $0 |
| | After the results: more pairs for a close contrast, or the strict judge on a deciding one | experiment | ~ $25 |
| | Reserve | – | ~ $27 |

Order: 1, then the wave 22 signature, then 2 to 5 (Dec 5–11), one analysis each (Dec 12–15).

## Wave 22 pre-registration (draft; to be signed before any wave 22 judging)
- **Chapters.** Wave 21's, as analysed in SPEC-96: the runs of `docs/specs/results/w21/w21_days.json` (day 30 stays
  out), app ebed0aa, Flash-Lite-written. No chapter is generated.
- **Pairs.** SPEC-96's pairing: a treatment chapter (N, V or P) with A's chapter of the same ledger day, book, outline
  position and replicate; a pair is left out when either side has no scenes. Expected: N 114, V 108, P 108 pairs over
  17 clusters (book, outline position) each.
- **Question.** The whole chapter pair with the chapter's planned summary, and P2's question (which is the better
  writing for the plan: clearer, more vivid, truer to it; A, B or none), each pair in both orders.
- **Score.** Per pair: 1 when both orders pick the treatment, 0 when both pick A, 0.5 otherwise (none, or the orders
  disagree; the share of order-inconsistent pairs is reported per contrast).
- **Hypotheses.** H1: N's chapters are preferred to A's (mean score above 0.5): the excerpts lose preference. H2: the
  same for V: the VOICES rule loses preference. P against A is descriptive (wave 21 already decided the POV fix).
- **Statistic.** SPEC-96's: per contrast, the cluster means of (score − 0.5), an exact two-sided sign-flip test on
  them, a t-interval reported, Holm over {H1, H2} at family-wise 0.05, a hypothesis holding when its adjusted p is at
  most 0.05 and its mean is above 0.5. Fewer than 7 clusters reads undetermined.
- **Judge.** The judge P2 qualifies for the gate; if the strict judge qualifies under item 1 it judges, otherwise
  Sonnet does and every line says "bulk-qualified judge, not human-anchored (9 of 13 with the reader)". The other of
  the two judges the same pairs as a second opinion, reported beside it under SPEC-96 Amendment 2's "robust" rule.
- **Decision wording.** H1 holds: "without the book-narration excerpts, the judge prefers the chapter (score s, n
  pairs)", and removing the excerpts is proposed to the user. H2 holds: the same for the VOICES rule. Not holding: "no
  preference difference detectable at n pairs (not equivalence)", and the lever stays. A mean below 0.5 with adjusted
  p at most 0.05 reads "the lever helps", and it stays. No product change is automatic; the user decides.
- **Conduct.** One analysis, after every pair is judged; only counts and costs are read before it. The harness is
  tagged before the first dispatch (SPEC-98 D98-1). Cap: $25 for wave 22's judging, strict second opinion included.

## What must be built first
The chapter-compare step pairs chapters by release (E4); wave 22 needs it to pair by arm within a ledger day, with
P2's three-way answer and the score above. That, its analyzer, and this pre-registration's signature come before any
wave 22 dispatch. `judge=strict` with `steps=calibration_answers` (item 1) is built with this spec.
