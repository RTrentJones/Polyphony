"""SPEC-99 wave 22: the pre-registered analysis of the arm preference compare.

Reads `arms_compare` results (evals/chapters/arms.py) from eval-report files
or directories, and from the `eval-results` branch's bundles (evals/results).
One pair is (book, ledger day, arm, outline position, replicate); a pair
judged more than once by a judge keeps its first rated outcome in report
order (the others are counted as `duplicates`).

Score. Per pair and judge: 1 when both orders prefer the treatment, 0 when
both prefer A, 0.5 when the answer flips with the order (a tie, E4's rule).
An unrated pair has no score and is counted.

Statistic (SPEC-96's). Per contrast (N, V, P against A) and judge, the pairs'
(score - 0.5) are averaged within each cluster, an outline chapter (book,
position), and the cluster means are the units: d is their mean, p an exact
two-sided sign-flip test on them, with a 95% t-interval (df = k - 1) and the
cluster bootstrap as a descriptive line (`narration.analyze.test`).

Family. Holm at family-wise 0.05 over H1 (N) and H2 (V) on the primary
judge's p. A hypothesis holds when its adjusted p is at most 0.05 and d is
above 0 (the judge prefers the chapter written without the lever); adjusted
p at most 0.05 with d below 0 reads "the lever helps"; fewer than 7 clusters
reads undetermined. P is descriptive.

Second opinion. When a hypothesis holds for the primary judge it is `robust`
only when the other judge's contrast has d of the same sign and an unadjusted
two-sided sign-flip p below 0.05 (SPEC-96 Amendment 2's rule); otherwise
`not robust`. In every other case the second judge is descriptive.

python -m evals.chapters.arms_analyze REPORT_OR_DIR... --primary sonnet
    [--results CHECKOUT --experiment NAME] [--json OUT]
"""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from evals.chapters.arms import CONTROL, STEP
from evals.narration import analyze as stats

CONTRASTS = ("N", "V", "P")
FAMILY = ("N", "V")  # H1, H2; P is descriptive
LEVER = {
    "N": "the book-narration excerpts",
    "V": "the VOICES rule",
    "P": "the default POV mode",
}
JUDGES = ("sonnet", "strict")
CAVEAT = (
    "exploratory; Flash-Lite-written, {judge}-judged, not human, development corpora"
)


def _results(report: dict) -> dict | None:
    got = ((report.get("steps") or {}).get(STEP) or {}).get("arms")
    return got if isinstance(got, dict) else None


def collect(paths: list[Path], bundles: list[dict] | None = None) -> list[dict]:
    """Every `arms_compare` result, in path then name order."""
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
    return out


def score(pair: dict) -> float | None:
    o = pair.get("outcome")
    if o is None:
        return None
    return 0.5 if o == "tie" else (1.0 if o == pair["arm"] else 0.0)


def table(results: list[dict]) -> tuple[dict, dict]:
    """({judge: {pair key: pair + book}}, counts): the first rated outcome per
    pair and judge; exclusions and unrated pairs counted per judge and arm."""
    kept: dict = defaultdict(dict)
    counts: dict = defaultdict(lambda: defaultdict(Counter))
    for res in results:
        judge = res["judge"]
        for p in res["pairs"]:
            key = (res["book"], p["day"], p["arm"], p["position"], p["replicate"])
            c = counts[judge][p["arm"]]
            if p.get("excluded"):
                if key not in kept[judge]:
                    kept[judge][key] = p | {"book": res["book"]}
                    c["excluded"] += 1
                continue
            old = kept[judge].get(key)
            if old is not None and old.get("outcome") is not None:
                c["duplicates"] += 1
                continue
            kept[judge][key] = p | {"book": res["book"]}
    for judge, pairs in kept.items():
        for p in pairs.values():
            if not p.get("excluded"):
                c = counts[judge][p["arm"]]
                c["rated" if p.get("outcome") is not None else "unrated"] += 1
                if p.get("outcome") == "tie":
                    c["ties"] += 1
    return dict(kept), {
        j: {a: dict(c) for a, c in v.items()} for j, v in counts.items()
    }


def contrast(pairs: dict, arm: str, resamples: int = stats.RESAMPLES) -> dict:
    """The statistic for one judge and arm, with its win, loss and tie counts."""
    clusters: dict = defaultdict(list)
    tally: Counter = Counter()
    by_book: Counter = Counter()
    for p in pairs.values():
        s = score(p) if p["arm"] == arm and not p.get("excluded") else None
        if s is None:
            continue
        clusters[(p["book"], p["position"])].append(s - 0.5)
        tally[{1.0: "treatment", 0.0: CONTROL, 0.5: "tie"}[s]] += 1
        by_book[p["book"]] += 1
    out = stats.test(dict(clusters), resamples)
    out["score"] = None if out["d"] is None else round(out["d"] + 0.5, 4)
    out["outcomes"] = dict(tally)
    out["pairs_by_book"] = dict(sorted(by_book.items()))
    return out


def decide(arm: str, t: dict, h: dict | None, judge: str) -> str:
    tail = f" ({CAVEAT.format(judge=judge)})"
    n = t["n_pairs"]
    if arm not in FAMILY:
        return f"descriptive only: score {t['score']}, t-interval {t['t_ci']}, n = {n}{tail}"
    if t["n_clusters"] < stats.MIN_CLUSTERS:
        return f"undetermined: too few clusters ({t['n_clusters']}){tail}"
    if h and h["reject"] and t["d"] > 0:
        return (
            f"without {LEVER[arm]}, the judge prefers the chapter (score "
            f"{t['score']}, n = {n}); removing them is proposed to the user{tail}"
        )
    if h and h["reject"] and t["d"] < 0:
        return f"{LEVER[arm]} help: the judge prefers the shipped chapter (score {t['score']}, n = {n}){tail}"
    return f"no preference difference detectable at n = {n} (not equivalence); the lever stays{tail}"


def analyze(
    results: list[dict], primary: str, resamples: int = stats.RESAMPLES
) -> dict:
    kept, counts = table(results)
    if primary not in kept:
        raise SystemExit(f"no `{STEP}` result judged by {primary}")
    other = next((j for j in JUDGES if j != primary and j in kept), None)
    tests = {
        j: {arm: contrast(kept[j], arm, resamples) for arm in CONTRASTS} for j in kept
    }
    holm = stats.holm({arm: tests[primary][arm]["p"] for arm in FAMILY})
    decisions, second = {}, {}
    for arm in CONTRASTS:
        t = tests[primary][arm]
        decisions[arm] = decide(arm, t, holm.get(arm), primary)
        if other is None:
            continue
        o = tests[other][arm]
        held = (
            arm in FAMILY
            and holm[arm]["reject"]
            and t["n_clusters"] >= stats.MIN_CLUSTERS
        )
        if not held:
            second[arm] = "descriptive only"
        elif (
            o["d"] is not None
            and (o["d"] > 0) == (t["d"] > 0)
            and o["d"] != 0
            and o["p"] is not None
            and o["p"] < 0.05
        ):
            second[arm] = f"robust: confirmed by the {other} judge"
        else:
            second[arm] = f"not robust: not confirmed by the {other} judge"
    agree = None
    if other is not None:
        both = [
            (kept[primary][k]["outcome"], kept[other][k]["outcome"])
            for k in kept[primary]
            if k in kept[other]
            and kept[primary][k].get("outcome") is not None
            and kept[other][k].get("outcome") is not None
        ]
        agree = {"both_rated": len(both), "agree": sum(a == b for a, b in both)}
    return {
        "primary": primary,
        "second": other,
        "counts": counts,
        "tests": tests,
        "holm": holm,
        "decisions": decisions,
        "second_opinion": second,
        "agreement": agree,
    }


def render(res: dict) -> str:
    lines = [f"W22, SPEC-99; primary judge {res['primary']}; second {res['second']}"]
    for judge, arms in res["tests"].items():
        lines.append(f"{judge}: counts {json.dumps(res['counts'].get(judge))}")
        for arm, t in arms.items():
            lines.append(
                f"  {arm} vs A: score {t['score']} d {t['d']} t {t['t_ci']} "
                f"p {t['p']} pairs {t['n_pairs']} clusters {t['n_clusters']} "
                f"outcomes {json.dumps(t['outcomes'])}"
            )
    lines.append(f"Holm over {list(FAMILY)}: {json.dumps(res['holm'])}")
    lines += [f"  {arm}: {d}" for arm, d in res["decisions"].items()]
    if res["second"]:
        lines += [
            f"  {arm} second opinion: {d}" for arm, d in res["second_opinion"].items()
        ]
        lines.append(f"  judges' agreement: {json.dumps(res['agreement'])}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="evals.chapters.arms_analyze")
    ap.add_argument("reports", type=Path, nargs="*")
    ap.add_argument("--primary", choices=JUDGES, required=True)
    ap.add_argument("--results", type=Path, help="an eval-results checkout")
    ap.add_argument("--experiment", help="with --results: the experiment tag")
    ap.add_argument("--resamples", type=int, default=stats.RESAMPLES)
    ap.add_argument("--json", type=Path)
    a = ap.parse_args(argv)
    bundles = []
    if a.results:
        from evals import results as store

        bundles = store.load(a.results, "experiment", a.experiment)
    res = analyze(collect(a.reports, bundles), a.primary, a.resamples)
    print(render(res))
    if a.json:
        a.json.write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
