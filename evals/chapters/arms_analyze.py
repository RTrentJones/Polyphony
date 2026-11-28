"""SPEC-99 wave 22: the pre-registered analysis of the arm preference compare.

Reads `arms_compare` results (evals/chapters/arms.py) from eval-report files
or directories, and from the `eval-results` branch's bundles (evals/results).
One pair is (book, ledger day, arm, outline position, replicate), judged once
per judge: a resumed copy of a rated pair is the same judgment, and a pair one
judge rated twice with different outcomes is refused, never chosen between.

Pins. Every result must name the registered app sha (`--app-sha`) and day
file digest (`--days-digest`), one seed, and (for the strict judge) one model;
anything else is refused. The primary judge is Sonnet (SPEC-99), fixed here.

Score. Per pair and judge: 1 when both orders prefer the treatment, 0 when
both prefer A, 0.5 when the answer flips with the order (a tie, E4's rule).
A tie mixes "no preference" with position bias, so ties pull the score
toward 0.5 and the test toward the null.

Statistic (SPEC-96's). Per contrast (N, V, P against A) and judge, the pairs'
(score - 0.5) are averaged within each cluster, an outline chapter (book,
position), and the cluster means are the units: d is their mean, p an exact
two-sided sign-flip test on them, with a 95% t-interval (df = k - 1) and the
cluster bootstrap as a descriptive line (`narration.analyze.test`). The
reported score is d + 0.5; the pooled pair mean (E4's statistic, whose 0.31
for W18 over W17 mirrors to 0.69 here) is printed beside it. Sensitivity,
descriptive: the same test with a run's pairs as the unit (book, ledger day),
since one run's chapters share generation state.

Family. Holm at family-wise 0.05 over H1 (N) and H2 (V) on the primary
judge's p. The two contrasts share each day's A chapter, so both holding is
not two independent confirmations.

Instrument floor. When fewer than half of a contrast's rated pairs are
order-consistent for a judge, that judge is order-driven on those pairs: a
non-rejection reads "undetermined", not "no difference".

Second opinion (the strict judge, N and V only; SPEC-96 Amendment 2's rule).
When the primary rejects, the result is `robust` only when the second judge
rated every pair the primary rated, is off its own floor, and its contrast
has d of the same sign with an unadjusted two-sided p below 0.05;
`contradicted` when that p is below 0.05 with the opposite sign; `incomplete`
when it has not rated every such pair or has fewer than 7 clusters;
otherwise `not robust`. Without a primary rejection it is descriptive.

Conduct. The analysis runs once, after every eligible pair is rated by the
primary: with any unrated it is refused, and so is a set of inputs whose
rated pairs per contrast are not the registered experiment's (`EXPECTED`),
so a report left out cannot shrink the analysis unnoticed. `--counts` prints coverage only (no
outcome), for use before then.

python -m evals.chapters.arms_analyze REPORT_OR_DIR... --app-sha SHA
    --days-digest SHA256 [--results CHECKOUT --experiment NAME] [--counts]
    [--json OUT]
"""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from evals.chapters.arms import CONTROL, PRIMARIES, STEP
from evals.narration import analyze as stats

CONTRASTS = ("N", "V", "P")
FAMILY = PRIMARIES  # H1, H2; P is descriptive
PRIMARY, SECOND = "sonnet", "strict"
LEVER = {
    "N": "the book-narration excerpts",
    "V": "the VOICES rule",
    "P": "the default POV mode",
}
FLOOR = 0.5  # the least share of rated pairs that must be order-consistent
# The registered experiment's pairs per contrast (SPEC-99; SPEC-96's Result):
# the analysis runs only on exactly these, so a report left out of its inputs
# stops it instead of shrinking it.
EXPECTED = {"N": 114, "V": 108, "P": 108}
CAVEAT = (
    "exploratory; Flash-Lite-written; {judge}-judged, a judge not qualified on "
    "this instrument (Sonnet is bulk-qualified on SPEC-98 P2's passage "
    "instrument only, 9 of 13 with the reader) and not human-anchored; "
    "development corpora; feeds no gate"
)


def _results(report: dict) -> dict | None:
    got = ((report.get("steps") or {}).get(STEP) or {}).get("arms")
    return got if isinstance(got, dict) else None


def collect(paths: list[Path], bundles: list[dict] | None = None) -> list[dict]:
    """Every `arms_compare` result, ordered by dispatching run then report id
    (the order no caller chooses)."""
    files: dict[Path, None] = {}
    for p in paths:
        for f in sorted(p.rglob("eval-report-*.json")) if p.is_dir() else [p]:
            files[f.resolve()] = None
    out = []
    for f in files:
        got = _results(json.loads(f.read_text("utf-8")))
        if got:
            out.append(got)
    for bundle in bundles or []:
        for name in sorted(bundle.get("reports") or {}):
            got = _results(bundle["reports"][name])
            if got:
                out.append(got)
    seen, unique = set(), []
    for r in sorted(out, key=lambda r: (int(r.get("run") or 0), str(r["report_id"]))):
        if r["report_id"] not in seen:  # the same report as a file and a bundle
            seen.add(r["report_id"])
            unique.append(r)
    return unique


def check_pins(results: list[dict], app_sha: str, days_digest: str) -> dict:
    """Refuse results that are not the registered experiment's."""
    for r in results:
        if r.get("app_sha") != app_sha:
            raise SystemExit(f"report {r['report_id']}: app sha {r.get('app_sha')}")
        if r.get("days_digest") != days_digest:
            raise SystemExit(f"report {r['report_id']}: another day file")
        if r.get("judge") not in (PRIMARY, SECOND):
            raise SystemExit(f"report {r['report_id']}: judge {r.get('judge')!r}")
    seeds = {r["seed"] for r in results}
    models = {r.get("strict_model") for r in results if r["judge"] == SECOND}
    if len(seeds) > 1 or len(models) > 1:
        raise SystemExit(f"mixed seeds {sorted(seeds)} or strict models {models}")
    return {
        "app_sha": app_sha,
        "days_digest": days_digest,
        "seed": next(iter(seeds), None),
        "strict_model": next(iter(models), None),
        "reports": len(results),
    }


def score(pair: dict) -> float | None:
    o = pair.get("outcome")
    if o is None:
        return None
    return 0.5 if o == "tie" else (1.0 if o == pair["arm"] else 0.0)


def table(results: list[dict]) -> tuple[dict, dict]:
    """({judge: {pair key: pair + book}}, {judge: {arm: counts}}). A rated
    pair wins over an unrated or excluded sighting of it; two different rated
    outcomes for one judge are refused."""
    kept: dict = defaultdict(dict)
    for res in results:
        judge = res["judge"]
        for p in res["pairs"]:
            key = (res["book"], p["day"], p["arm"], p["position"], p["replicate"])
            new = p | {"book": res["book"]}
            old = kept[judge].get(key)
            if old is None:
                kept[judge][key] = new
            elif new.get("outcome") is None:
                # Neither sighting rated: an eligible one outranks an exclusion
                # (a dispatch that lacked the pair's A run), so the pair still
                # counts as unrated and holds the analysis back.
                if (
                    old.get("outcome") is None
                    and old.get("excluded")
                    and not new.get("excluded")
                ):
                    kept[judge][key] = new
            elif old.get("outcome") is None:
                kept[judge][key] = new
            elif old["outcome"] != new["outcome"]:
                raise SystemExit(
                    f"{judge} rated {key} twice: {old['outcome']} and {new['outcome']}"
                )
    counts: dict = {}
    for judge, pairs in kept.items():
        by_arm: dict = defaultdict(Counter)
        for p in pairs.values():
            c = by_arm[p["arm"]]
            if p.get("excluded") and p.get("outcome") is None:
                why = p["excluded"]
                label = why if isinstance(why, str) else "+".join(sorted(why.values()))
                c[f"excluded:{label}"] += 1
            elif p.get("outcome") is None:
                c["unrated"] += 1
            else:
                c["rated"] += 1
        counts[judge] = {a: dict(sorted(c.items())) for a, c in sorted(by_arm.items())}
    return dict(kept), counts


def _mean(xs: list[float]) -> float | None:
    return round(sum(xs) / len(xs), 4) if xs else None


def contrast(pairs: dict, arm: str, resamples: int = stats.RESAMPLES) -> dict:
    """One judge's statistic for one arm, with what qualifies it."""
    clusters: dict = defaultdict(list)
    runs: dict = defaultdict(list)
    tally: Counter = Counter()
    by_book: Counter = Counter()
    words: dict = defaultdict(list)
    scores = []
    for p in pairs.values():
        s = score(p) if p["arm"] == arm else None
        if s is None:
            continue
        scores.append(s)
        clusters[(p["book"], p["position"])].append(s - 0.5)
        runs[(p["book"], p["day"])].append(s - 0.5)
        tally[{1.0: "treatment", 0.0: CONTROL, 0.5: "tie"}[s]] += 1
        by_book[p["book"]] += 1
        for side, n in (p.get("words") or {}).items():
            words[side].append(n)
    out = stats.test(dict(clusters), resamples)
    wins, losses, ties = tally["treatment"], tally[CONTROL], tally["tie"]
    rated = wins + losses + ties
    by_run = stats.test(dict(runs), resamples)
    out |= {
        "score": None if out["d"] is None else round(out["d"] + 0.5, 4),
        "pooled_pair_mean": _mean(scores),
        "outcomes": {"treatment": wins, CONTROL: losses, "tie": ties},
        "tie_share": round(ties / rated, 4) if rated else None,
        "decisive_win_share": (
            round(wins / (wins + losses), 4) if wins + losses else None
        ),
        "at_floor": bool(rated) and (wins + losses) / rated < FLOOR,
        "pairs_by_book": dict(sorted(by_book.items())),
        "mean_words": {k: _mean(v) for k, v in sorted(words.items())},
        "by_run (descriptive)": {
            k: by_run[k] for k in ("d", "p", "t_ci", "n_clusters", "n_pairs")
        },
    }
    return out


def decide(arm: str, t: dict, h: dict | None, judge: str) -> str:
    tail = f" ({CAVEAT.format(judge=judge)})"
    facts = (
        f"score {t['score']}, n = {t['n_pairs']}, ties {t['tie_share']}, "
        f"decisive pairs for the treatment {t['decisive_win_share']}"
    )
    if arm not in FAMILY:
        return f"descriptive only: {facts}, t-interval {t['t_ci']}{tail}"
    if t["n_clusters"] < stats.MIN_CLUSTERS:
        return f"undetermined: too few clusters ({t['n_clusters']}){tail}"
    lever = LEVER[arm]
    if h and h["reject"] and t["d"] > 0:
        return (
            f"without {lever}, the judge prefers the chapter ({facts}); {lever} "
            f"become a candidate for removal, for the user to decide{tail}"
        )
    if h and h["reject"] and t["d"] < 0:
        return f"with {lever}, the judge prefers the chapter ({facts}); the lever stays{tail}"
    if t["at_floor"]:
        return f"undetermined: the judge is order-driven on these pairs ({facts}){tail}"
    return (
        f"no preference difference detectable ({facts}; not equivalence, and a "
        "lever carrying less than about two thirds of E4's loss would likely "
        f"not be detected); the lever stays{tail}"
    )


def second_opinion(arm: str, t: dict, h: dict, o: dict | None, cover: dict) -> str:
    """The strict judge's reading of the primary's result on `arm`."""
    held = h["reject"] and t["n_clusters"] >= stats.MIN_CLUSTERS
    if o is None or not o["n_pairs"]:
        return "none"
    if not held:
        return "descriptive only"
    if cover["missing"] or o["n_clusters"] < stats.MIN_CLUSTERS:
        return (
            f"incomplete (rated {cover['both']} of the primary's "
            f"{cover['primary']} pairs, {o['n_clusters']} clusters)"
        )
    if o["at_floor"]:
        return "not robust: the second judge is order-driven on these pairs"
    significant = o["p"] is not None and o["p"] < 0.05 and o["d"] not in (None, 0)
    if significant and (o["d"] > 0) == (t["d"] > 0):
        return "robust: confirmed by the second judge"
    if significant:
        return "contradicted: the second judge prefers the other side"
    return "not robust: not confirmed by the second judge"


def coverage(kept: dict, arm: str) -> dict:
    mine = {
        k
        for k, p in kept.get(PRIMARY, {}).items()
        if k[2] == arm and p.get("outcome") is not None
    }
    theirs = {
        k
        for k, p in kept.get(SECOND, {}).items()
        if k[2] == arm and p.get("outcome") is not None
    }
    return {
        "primary": len(mine),
        "both": len(mine & theirs),
        "missing": len(mine - theirs),
    }


def analyze(
    results: list[dict],
    resamples: int = stats.RESAMPLES,
    expected: dict[str, int] | None = None,
) -> dict:
    expected = EXPECTED if expected is None else expected
    kept, counts = table(results)
    if PRIMARY not in kept:
        raise SystemExit(f"no `{STEP}` result judged by {PRIMARY}")
    unrated = sum(c.get("unrated", 0) for c in counts[PRIMARY].values())
    if unrated:
        raise SystemExit(
            f"{unrated} eligible pairs are unrated by {PRIMARY}: the analysis "
            "runs once, after every pair is judged (use --counts)"
        )
    rated = {arm: counts[PRIMARY].get(arm, {}).get("rated", 0) for arm in expected}
    if rated != expected:
        raise SystemExit(
            f"{PRIMARY} rated {rated}, the registered experiment has {expected}: "
            "a report is missing from the inputs, or the pairing differs"
        )
    tests = {
        j: {arm: contrast(kept[j], arm, resamples) for arm in CONTRASTS} for j in kept
    }
    holm = stats.holm({arm: tests[PRIMARY][arm]["p"] for arm in FAMILY})
    decisions = {
        arm: decide(arm, tests[PRIMARY][arm], holm.get(arm), PRIMARY)
        for arm in CONTRASTS
    }
    second, agree = {}, None
    if SECOND in kept:
        for arm in FAMILY:
            second[arm] = second_opinion(
                arm,
                tests[PRIMARY][arm],
                holm[arm],
                tests[SECOND][arm],
                coverage(kept, arm),
            )
        both = [
            (kept[PRIMARY][k]["outcome"], kept[SECOND][k]["outcome"])
            for k in kept[PRIMARY]
            if k in kept[SECOND]
            and kept[PRIMARY][k].get("outcome") is not None
            and kept[SECOND][k].get("outcome") is not None
        ]
        agree = {"both_rated": len(both), "agree": sum(a == b for a, b in both)}
    localised = [
        arm for arm in FAMILY if holm[arm]["reject"] and tests[PRIMARY][arm]["d"] > 0
    ]
    return {
        "primary": PRIMARY,
        "second": SECOND if SECOND in kept else None,
        "counts": counts,
        "tests": tests,
        "holm": holm,
        "decisions": decisions,
        "second_opinion": second,
        "agreement": agree,
        "reading": (
            "E4's loss is not localised by this design"
            if not localised
            else "E4's loss is localised to: " + ", ".join(LEVER[a] for a in localised)
        ),
    }


def render_counts(counts: dict, pins: dict) -> str:
    lines = [f"W22 coverage (no outcome read): {json.dumps(pins)}"]
    lines += [f"  {judge}: {json.dumps(arms)}" for judge, arms in counts.items()]
    return "\n".join(lines)


def render(res: dict, pins: dict) -> str:
    lines = [
        f"W22, SPEC-99; primary judge {res['primary']}; second {res['second']}",
        f"pins: {json.dumps(pins)}",
    ]
    for judge, arms in res["tests"].items():
        lines.append(f"{judge}: counts {json.dumps(res['counts'].get(judge))}")
        for arm, t in arms.items():
            if not t["n_pairs"]:
                continue
            lines.append(
                f"  {arm} vs A: score {t['score']} (pooled {t['pooled_pair_mean']}) "
                f"d {t['d']} t {t['t_ci']} p {t['p']} pairs {t['n_pairs']} clusters "
                f"{t['n_clusters']} outcomes {json.dumps(t['outcomes'])} ties "
                f"{t['tie_share']} floor {t['at_floor']} words "
                f"{json.dumps(t['mean_words'])} by-run "
                f"{json.dumps(t['by_run (descriptive)'])}"
            )
    lines.append(f"Holm over {list(FAMILY)}: {json.dumps(res['holm'])}")
    lines += [f"  {arm}: {d}" for arm, d in res["decisions"].items()]
    lines += [
        f"  {arm} second opinion: {d}" for arm, d in res["second_opinion"].items()
    ]
    if res["agreement"]:
        lines.append(f"  judges' agreement: {json.dumps(res['agreement'])}")
    lines.append(f"reading: {res['reading']}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="evals.chapters.arms_analyze")
    ap.add_argument("reports", type=Path, nargs="*")
    ap.add_argument("--app-sha", required=True)
    ap.add_argument("--days-digest", required=True)
    ap.add_argument("--results", type=Path, help="an eval-results checkout")
    ap.add_argument("--experiment", help="with --results: the experiment tag")
    ap.add_argument("--counts", action="store_true", help="coverage only")
    ap.add_argument("--resamples", type=int, default=stats.RESAMPLES)
    ap.add_argument("--json", type=Path)
    a = ap.parse_args(argv)
    bundles = []
    if a.results:
        from evals import results as store

        bundles = store.load(a.results, "experiment", a.experiment)
    results = collect(a.reports, bundles)
    pins = check_pins(results, a.app_sha, a.days_digest)
    if a.counts:
        print(render_counts(table(results)[1], pins))
        return
    res = analyze(results, a.resamples)
    print(render(res, pins))
    if a.json:
        a.json.write_text(json.dumps({"pins": pins} | res, indent=1))


if __name__ == "__main__":
    main()
