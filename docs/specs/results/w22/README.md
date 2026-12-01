# Wave 22 analysis output (2026-12-01)

The one analysis SPEC-99 registered, kept here because the reading should not depend on a branch checkout.

- `w22-analysis-2fd0530.txt` and `.json`: `python -m evals.chapters.arms_analyze --results <eval-results at 2ab2118>
  --experiment untagged --app-sha ebed0aa… --days-digest 51f4775…`, run once after `--counts` showed every eligible
  pair rated by both judges. The strict judge's model name is redacted in these copies (the bundles on `eval-results`
  carry the pin); nothing else is changed.
- The inputs are the 57 bundles under `experiment/untagged/` on `eval-results`: 12 Sonnet reports, 18 strict reports
  that hold pairs, and 27 runs that judged nothing (see SPEC-99, Result, "Conduct notes").
