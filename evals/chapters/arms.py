"""The `arms_compare` eval step (SPEC-99, wave 22): arm chapters judged blind
for preference against their day's control.

Wave 21 wrote each outline chapter under a control arm (A, the product as
shipped) and treatment arms (`pov_fix` P, `no_excerpts` N, `no_voices` V) on
the same ledger day. This step reads those `chapters` runs from
EVAL_PRIOR_REPORTS (evals.yml's from_runs), pairs each treatment chapter with
A's chapter of the same ledger day, book, outline position and replicate
(SPEC-96's pairing; the day labels come from EVAL_ARMS_DAYS, default the
committed wave 21 day file), and asks one judge E4's question, in both
orders, with E4's prompt (`compare.prompt`: canon, plan, the two chapters
with markers stripped, no arm named). An answer that flips with the order is
a tie; a refused or unparseable answer leaves the pair unrated.

One judge a dispatch: Sonnet (`judge=claude`), or the strict judge
(`judge=strict`, the Anthropic provider's default model; its model is
recorded). A pair is left out, counted, when either side failed or has no
text (SPEC-96's exclusion), when A's run of that day is not among from_runs
(`unpaired`), or when the two runs' outlines differ.

The strict judge is the second opinion on the two primaries only: under
judge=strict the P runs are not judged. A pair is judged once per judge: an
earlier `arms_compare` report of the same judge passed in from_runs is
resumed (its rated pairs are copied verbatim, marked `resumed`; only unrated
pairs are asked), as E4's compare resumes.

The result keeps outcomes by arm, and records what pins it: the day file's
digest, the arm runs' app sha (one, or the step refuses), the seed, the judge
and the dispatching run. evals.chapters.arms_analyze aggregates the results.
No chapter is generated and nothing is written to the app.
"""

from __future__ import annotations

import hashlib
import json
import os
import random
import uuid
from pathlib import Path

from evals.chapters import compare
from evals.chapters.generate import STEP as GENERATE
from evals.chapters.generate import prior_reports
from evals.narration import contract
from evals.steps.base import StepContext, step

STEP = "arms_compare"
DEFAULT_SEED = 20261201
DAYS_ENV = "EVAL_ARMS_DAYS"
DEFAULT_DAYS = (
    Path(__file__).resolve().parents[2] / "docs/specs/results/w21/w21_days.json"
)
ARMS = {"": "A", "pov_fix": "P", "no_excerpts": "N", "no_voices": "V"}
CONTROL = "A"
PRIMARIES = ("N", "V")  # SPEC-99's H1 and H2; the strict judge sees only these


def days() -> tuple[dict[str, str], str]:
    """({run id: ledger day label}, the day file's sha256): a run without a
    label is never paired, and the digest says which file paired them."""
    path = Path(os.getenv(DAYS_ENV) or DEFAULT_DAYS)
    raw = path.read_bytes()
    doc = json.loads(raw.decode("utf-8"))
    if not isinstance(doc, dict) or not doc:
        raise SystemExit(f"{STEP}: {path} holds no day labels")
    labels = {str(k): str(v) for k, v in doc.items()}
    return labels, hashlib.sha256(raw).hexdigest()


def arm_runs(book: str, labels: dict[str, str]) -> list[dict]:
    """This book's labelled `chapters` runs from from_runs:
    [{run, day, arm, digest, rows: {(replicate, position): row}}]."""
    out, seen = [], set()
    for r in prior_reports(book):
        res = (r.get("steps") or {}).get(GENERATE)
        if not (isinstance(res, dict) and res.get("chapters")):
            continue
        run = contract.run_id(Path(r["_file"]), r)
        if run is None or run not in labels or run in seen:
            continue
        seen.add(run)
        flag = contract.ablation(r)
        if flag not in ARMS:
            raise SystemExit(f"{STEP}: run {run} has an unknown ablation {flag!r}")
        out.append(
            {
                "run": run,
                "day": labels[run],
                "arm": ARMS[flag],
                "app_sha": r.get("app_sha"),
                "digest": res.get("outline_digest"),
                "rows": {compare._key(c): c for c in res["chapters"]},
            }
        )
    return out


def units(runs: list[dict]) -> list[tuple[dict, dict | None]]:
    """[(treatment run, its day's A run or None)], in day then arm order. Two
    A runs under one day label are refused, as SPEC-96's analyzer refuses."""
    control: dict[str, dict] = {}
    for r in runs:
        if r["arm"] == CONTROL:
            if r["day"] in control:
                raise SystemExit(f"{STEP}: two A runs on {r['day']}")
            control[r["day"]] = r
    treated = sorted(
        (r for r in runs if r["arm"] != CONTROL), key=lambda r: (r["day"], r["arm"])
    )
    return [(t, control.get(t["day"])) for t in treated]


def excluded(row: dict | None) -> str | None:
    """SPEC-96's exclusion (`narration.analyze.excluded`): a quota failure, or
    no scenes. A chapter the run never reached is `not_attempted`. A product
    failure that left text stays in, as it does in SPEC-96's pairs."""
    if row is None:
        return "not_attempted"
    if row.get("failure") == "quota":
        return "quota"
    return None if compare.chapter_text(row) else "no_scenes"


def prior(book: str, judge: str, pins: dict) -> tuple[dict, list[str]]:
    """({pair key: rated pair}, [report ids]) from this judge's earlier
    `arms_compare` reports in from_runs: what a re-dispatch resumes. A report
    made under other pins (seed, app sha, day file, strict model) is refused:
    its judgments are another configuration's and are never copied in."""
    done: dict = {}
    ids: list[str] = []
    for r in prior_reports(book):
        got = ((r.get("steps") or {}).get(STEP) or {}).get("arms")
        if not isinstance(got, dict) or got.get("judge") != judge:
            continue
        other = {k: got.get(k) for k in pins}
        if other != pins:
            raise SystemExit(
                f"{STEP}: report {got.get('report_id')} was made under {other}, "
                f"not {pins}: it cannot be resumed"
            )
        ids.append(str(got.get("report_id")))
        for p in got.get("pairs") or []:
            if p.get("outcome") is None:
                continue
            old = done.setdefault(pair_key(p), p)
            if old["outcome"] != p["outcome"]:  # as arms_analyze.table refuses
                raise SystemExit(
                    f"{STEP}: {judge} rated {pair_key(p)} twice in from_runs: "
                    f"{old['outcome']} and {p['outcome']}"
                )
    return done, ids


def pair_key(p: dict) -> tuple:
    return (p["day"], p["arm"], p["replicate"], p["position"])


def outcome(x: int | None, y: int | None, first: str, second: str) -> str | None:
    """`compare.outcome` over arm names: order (first, second) answered x and
    the swapped order y. The winner's arm, "tie" on a flip, None if unrated."""
    return compare.outcome(x, y, first, second)


def judge_for_mode() -> tuple[str, object | None, str | None]:
    """(name, Judge or None when its chain resolved elsewhere, model or None):
    the strict judge under judge=strict, else Sonnet."""
    if os.getenv("EVAL_JUDGE_MODE") == "strict":
        from evals.narration import judges as nj

        return nj.STRICT, nj.strict_judges()[nj.STRICT], nj.strict_model()
    return "sonnet", compare.judges()["sonnet"], None


@step(STEP, needs_api=True, repeatable=False)
async def step_arms_compare(ctx: StepContext) -> dict:
    from app.llm.errors import QuotaExhaustedError

    seed = int(os.getenv("CHAPTERS_SEED") or DEFAULT_SEED)
    labels, days_digest = days()
    runs = arm_runs(ctx.book, labels)
    if not runs:
        return {"skipped": True, "reason": f"no labelled arm run of {ctx.book}"}
    shas = sorted({str(r["app_sha"]) for r in runs})
    if len(shas) != 1:
        raise SystemExit(f"{STEP}: the arm runs name {len(shas)} app shas: {shas}")
    name, judge, model = judge_for_mode()
    if judge is None:
        return {"skipped": True, "reason": f"the {name} judge is unavailable"}
    if os.getenv("EVAL_JUDGE_MODE") == "strict":  # the second opinion: primaries only
        runs = [r for r in runs if r["arm"] in (CONTROL, *PRIMARIES)]
    pins = {
        "seed": seed,
        "app_sha": shas[0],
        "days_digest": days_digest,
        "strict_model": model,
    }
    done, resumed_from = prior(ctx.book, name, pins)
    gt = ctx.ground_truth
    canon = f"<canon>\n{gt['synopsis']}\nCast: {', '.join(gt['cast'])}\n</canon>"
    pairs, stopped = [], None
    try:
        for treat, ctrl in units(runs):
            for rep, pos in sorted(treat["rows"]):
                t_row = treat["rows"][(rep, pos)]
                c_row = ctrl["rows"].get((rep, pos)) if ctrl else None
                pair: dict = {
                    "day": treat["day"],
                    "arm": treat["arm"],
                    "runs": {treat["arm"]: treat["run"], CONTROL: ctrl and ctrl["run"]},
                    "position": pos,
                    "replicate": rep,
                    "excluded": None,
                    "orders": None,
                    "outcome": None,
                }
                if ctrl is None:
                    pair["excluded"] = "unpaired"
                elif treat["digest"] != ctrl["digest"]:
                    pair["excluded"] = "outline_differs"
                else:
                    why = {treat["arm"]: excluded(t_row), CONTROL: excluded(c_row)}
                    if c_row is None:
                        pair["excluded"] = "unpaired"  # A never reached this chapter
                    elif any(why.values()):
                        pair["excluded"] = {k: v for k, v in why.items() if v}
                old = done.get(pair_key(pair))
                if old is not None and not pair["excluded"]:
                    pairs.append(old | {"resumed": True})  # verbatim
                    continue
                if pair["excluded"] or stopped or judge.exhausted:
                    pairs.append(pair)
                    continue
                texts = {
                    treat["arm"]: compare.chapter_text(t_row),
                    CONTROL: compare.chapter_text(c_row),
                }
                plan = compare.plan_text(t_row)
                if plan != compare.plan_text(c_row):
                    raise SystemExit(f"{STEP}: plans differ on {treat['day']} at {pos}")
                pair["words"] = {k: len(v.split()) for k, v in texts.items()}
                first, second = random.Random(
                    f"{seed}|{ctx.book}|{treat['day']}|{treat['arm']}|{rep}|{pos}"
                ).sample([treat["arm"], CONTROL], 2)
                try:
                    x = await compare.preferred(
                        judge, compare.prompt(canon, plan, texts[first], texts[second])
                    )
                    y = await compare.preferred(
                        judge, compare.prompt(canon, plan, texts[second], texts[first])
                    )
                except QuotaExhaustedError as e:  # the spend ceiling, or a spent cap
                    stopped = f"{type(e).__name__}: {e}"[:300]
                    pairs.append(pair)
                    continue
                pair["orders"] = [
                    [first, second, x["answer"], x["status"]],
                    [second, first, y["answer"], y["status"]],
                ]
                pair["outcome"] = outcome(x["answer"], y["answer"], first, second)
                pairs.append(pair)
    finally:
        # Spending reaches the report (its judge_cost_usd reads ctx.judge) even
        # when a provider error ends the step partway.
        if judge is not ctx.judge:
            ctx.judge.cost_usd = getattr(ctx.judge, "cost_usd", 0.0) + getattr(
                judge, "cost_usd", 0.0
            )
    eligible = [p for p in pairs if not p["excluded"]]
    rated = [p for p in eligible if p["outcome"] is not None]
    return {
        "score": None,  # aggregate with evals.chapters.arms_analyze
        "judge_explanation": f"{STEP}: {len(rated)}/{len(eligible)} pairs rated"
        + (f"; stopped: {stopped}" if stopped else ""),
        "arms": {
            "book": ctx.book,
            "seed": seed,
            "judge": name,
            "judge_provider": judge.provider_id,
            "strict_model": model,
            "report_id": uuid.uuid4().hex[:12],
            "resumed_from": resumed_from,
            "run": os.getenv("GITHUB_RUN_ID"),
            "app_sha": shas[0],
            "days_digest": days_digest,
            "stopped": stopped,
            "counts": {
                "pairs": len(pairs),
                "eligible": len(eligible),
                "rated": len(rated),
                "excluded": len(pairs) - len(eligible),
            },
            "pairs": pairs,
        },
    }
