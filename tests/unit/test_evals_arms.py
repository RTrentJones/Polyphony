"""SPEC-99 wave 22: the arm preference compare step and its analysis."""

import json
from types import SimpleNamespace

import pytest

from evals.chapters import arms, arms_analyze

pytestmark = pytest.mark.unit


def _row(pos, text, failure=None):
    return {
        "position": pos,
        "replicate": 1,
        "title": f"Chapter {pos}",
        "summary": f"what changes in {pos}",
        "planned_beats": [{"title": "opening"}],
        "failure": failure,
        "scenes": [{"content": text}] if text else [],
    }


def _report(root, run, ablation, rows, book="dracula", digest="d1"):
    d = root / run / f"eval-report-{run}"
    d.mkdir(parents=True)
    body = {
        "book": book,
        "app_sha": "a" * 40,
        "ablation": ablation,
        "steps": {"chapters": {"outline_digest": digest, "chapters": rows}},
    }
    (d / f"eval-report-{book}.json").write_text(json.dumps(body))


class _Judge:
    provider_id, exhausted, cost_usd = "anthropic", False, 0.5

    def __init__(self, pick):
        self.pick, self.prompts = pick, []

    async def ask_json(self, prompt):
        self.prompts.append(prompt)
        return {"preferred": self.pick(prompt)}


@pytest.fixture
def setup(tmp_path, monkeypatch):
    root = tmp_path / "prior"
    _report(
        root, "1", None, [_row(1, "CONTROL one"), _row(2, "CONTROL two"), _row(3, "")]
    )
    _report(
        root,
        "2",
        "no_excerpts",
        [_row(1, "TREATED one"), _row(2, "TREATED two"), _row(3, "TREATED three")],
    )
    _report(root, "3", "no_voices", [_row(1, "LONE one")])  # its day has no A
    _report(root, "9", "no_voices", [_row(1, "UNLABELLED")])
    days = tmp_path / "days.json"
    days.write_text(json.dumps({"1": "W21 day 1", "2": "W21 day 1", "3": "W21 day 2"}))
    monkeypatch.setenv("EVAL_PRIOR_REPORTS", str(root))
    monkeypatch.setenv(arms.DAYS_ENV, str(days))
    monkeypatch.delenv("CHAPTERS_SEED", raising=False)
    ctx = SimpleNamespace(
        book="dracula",
        judge=SimpleNamespace(cost_usd=0.0),
        ground_truth={"synopsis": "a castle", "cast": ["Aldous Kerr"]},
    )

    def run(pick, name="sonnet"):
        judge = _Judge(pick)
        monkeypatch.setattr(arms, "judge_for_mode", lambda: (name, judge, None))
        return judge, ctx

    return run


def _treated_first(prompt):
    return prompt.index("TREATED") < prompt.index("CONTROL")


async def test_each_treatment_chapter_meets_its_days_control_blind_in_both_orders(
    setup,
):
    judge, ctx = setup(lambda p: 1 if _treated_first(p) else 2)  # always the treatment
    res = await arms.step_arms_compare(ctx)
    a = res["arms"]
    by = {(p["arm"], p["position"]): p for p in a["pairs"]}
    assert by[("N", 1)]["outcome"] == "N" and by[("N", 2)]["outcome"] == "N"
    assert by[("N", 3)]["excluded"] == {"A": "no_scenes"}
    assert by[("V", 1)]["excluded"] == "unpaired"  # no A under its day label
    assert a["counts"] == {"pairs": 4, "eligible": 2, "rated": 2, "excluded": 2}
    assert len(judge.prompts) == 4  # two pairs, both orders
    orders = [_treated_first(p) for p in judge.prompts]
    assert orders[0] != orders[1] and orders[2] != orders[3]
    for p in judge.prompts:
        for word in ("no_excerpts", "no_voices", "pov_fix", "UNLABELLED", "W21 day"):
            assert word not in p
        assert "<canon>" in p and "PLAN (the outline's chapter)" in p
    assert ctx.judge.cost_usd == 0.5  # the judge's spend reaches the report
    assert a["judge"] == "sonnet" and a["book"] == "dracula"


async def test_an_answer_that_follows_the_order_is_a_tie(setup):
    _, ctx = setup(lambda p: 1)  # always the first chapter shown
    res = await arms.step_arms_compare(ctx)
    assert {p["outcome"] for p in res["arms"]["pairs"] if not p["excluded"]} == {"tie"}


async def test_no_judge_or_no_run_skips_and_two_controls_are_refused(
    setup, tmp_path, monkeypatch
):
    _, ctx = setup(lambda p: 1)
    monkeypatch.setattr(arms, "judge_for_mode", lambda: ("strict", None, "m"))
    assert (await arms.step_arms_compare(ctx))["skipped"]
    other = SimpleNamespace(
        book="wuthering", judge=ctx.judge, ground_truth=ctx.ground_truth
    )
    assert (await arms.step_arms_compare(other))["skipped"]
    runs = [
        {"run": "1", "day": "d", "arm": "A"},
        {"run": "2", "day": "d", "arm": "A"},
    ]
    with pytest.raises(SystemExit, match="two A runs"):
        arms.units(runs)


def _result(judge, outcomes, book="dracula"):
    """outcomes: {(arm, position): [outcome per day]}."""
    pairs = []
    for (arm, pos), per_day in outcomes.items():
        for day, o in enumerate(per_day):
            pairs.append(
                {
                    "day": f"d{day}",
                    "arm": arm,
                    "position": pos,
                    "replicate": 1,
                    "excluded": None,
                    "outcome": o,
                }
            )
    return {"book": book, "judge": judge, "pairs": pairs}


def test_the_analysis_scores_clusters_and_applies_holm_and_the_second_opinion():
    wins = {("N", pos): ["N", "N", "tie"] for pos in range(1, 9)}  # 8 clusters prefer N
    flat = {("V", pos): ["V", "A"] for pos in range(1, 9)}  # no difference
    few = {("P", 1): ["A", "A"]}
    primary = _result("sonnet", wins | flat | few)
    agrees = _result("strict", {k: ["N", "N"] for k in wins} | flat)
    res = arms_analyze.analyze([primary, agrees], "sonnet", resamples=200)
    n, v = res["tests"]["sonnet"]["N"], res["tests"]["sonnet"]["V"]
    assert n["score"] == pytest.approx(0.8333, abs=1e-3) and n["n_clusters"] == 8
    assert n["outcomes"] == {"treatment": 16, "tie": 8}
    assert v["score"] == 0.5 and v["p"] == 1.0
    assert res["holm"]["N"]["reject"] and not res["holm"]["V"]["reject"]
    assert "removing them is proposed" in res["decisions"]["N"]
    assert "the lever stays" in res["decisions"]["V"]
    assert res["decisions"]["P"].startswith("descriptive only")
    assert res["second_opinion"]["N"].startswith("robust")
    assert res["second_opinion"]["V"] == "descriptive only"
    disagrees = _result("strict", {k: ["N", "A"] for k in wins})
    res = arms_analyze.analyze([primary, disagrees], "sonnet", resamples=200)
    assert res["second_opinion"]["N"].startswith("not robust")
    helps = _result("sonnet", {("N", pos): ["A", "A"] for pos in range(1, 9)} | flat)
    assert (
        "help"
        in arms_analyze.analyze([helps], "sonnet", resamples=200)["decisions"]["N"]
    )
    small = _result("sonnet", {("N", pos): ["N", "N"] for pos in range(1, 4)} | flat)
    assert (
        "too few clusters"
        in arms_analyze.analyze([small], "sonnet", resamples=200)["decisions"]["N"]
    )


def test_a_rejudged_pair_keeps_its_first_rated_outcome_and_bundles_are_read(tmp_path):
    first = _result("sonnet", {("N", 1): [None, "N"]})
    again = _result("sonnet", {("N", 1): ["A", "A"]})
    kept, counts = arms_analyze.table([first, again])
    got = {k[1]: p["outcome"] for k, p in kept["sonnet"].items()}
    assert got == {"d0": "A", "d1": "N"}  # the unrated one is filled, the rated kept
    assert counts["sonnet"]["N"]["duplicates"] == 1
    bundle = {
        "reports": {
            "eval-report-dracula.json": {"steps": {"arms_compare": {"arms": first}}}
        }
    }
    f = tmp_path / "eval-report-x.json"
    f.write_text(json.dumps({"steps": {"arms_compare": {"arms": again}}}))
    assert len(arms_analyze.collect([f], [bundle])) == 2
    with pytest.raises(SystemExit, match="judged by strict"):
        arms_analyze.analyze([first], "strict")
