"""SPEC-99 wave 22: the arm preference compare step and its analysis."""

import json
from types import SimpleNamespace

import pytest

import evals.run  # noqa: F401 — registers every step in the runner's order first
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


async def test_spending_reaches_the_report_when_the_judge_raises(setup):
    calls = []

    def pick(prompt):
        calls.append(prompt)
        if len(calls) == 2:
            raise RuntimeError("provider connection lost")
        return 1

    _, ctx = setup(pick)
    with pytest.raises(RuntimeError):
        await arms.step_arms_compare(ctx)
    assert ctx.judge.cost_usd == 0.5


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
    assert a["app_sha"] == "a" * 40 and len(a["days_digest"]) == 64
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
    # Apart from the two chapter bodies, the two orders' prompts are identical.
    one, two = judge.prompts[0], judge.prompts[1]

    def swap(t):
        return (
            t.replace("TREATED", "\0")
            .replace("CONTROL", "TREATED")
            .replace("\0", "CONTROL")
        )

    assert swap(one) == two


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


async def test_the_strict_judge_sees_the_primaries_only_and_a_redispatch_resumes(
    setup, tmp_path, monkeypatch
):
    import os
    from pathlib import Path

    root = Path(os.environ["EVAL_PRIOR_REPORTS"])
    _report(root, "4", "pov_fix", [_row(1, "TREATED pov")])
    days = Path(os.environ[arms.DAYS_ENV])
    days.write_text(json.dumps(json.loads(days.read_text()) | {"4": "W21 day 1"}))
    judge, ctx = setup(lambda p: 1 if _treated_first(p) else 2, name="strict")
    monkeypatch.setenv("EVAL_JUDGE_MODE", "strict")
    res = await arms.step_arms_compare(ctx)
    assert {p["arm"] for p in res["arms"]["pairs"]} == {"N", "V"}  # no P
    monkeypatch.delenv("EVAL_JUDGE_MODE")
    # A re-dispatch given the earlier report judges only what it left unrated.
    first = res["arms"]
    first["pairs"][1]["outcome"] = None  # as if the run had stopped there
    d = root / "77" / "eval-report-77"
    d.mkdir(parents=True)
    (d / "eval-report-dracula.json").write_text(
        json.dumps({"book": "dracula", "steps": {"arms_compare": {"arms": first}}})
    )
    judge, ctx = setup(lambda p: 2 if _treated_first(p) else 1, name="strict")
    monkeypatch.setenv("EVAL_JUDGE_MODE", "strict")
    again = (await arms.step_arms_compare(ctx))["arms"]
    by = {(p["arm"], p["position"]): p for p in again["pairs"]}
    assert by[("N", 1)]["resumed"] and by[("N", 1)]["outcome"] == "N"  # verbatim
    assert by[("N", 2)]["outcome"] == "A" and len(judge.prompts) == 2
    assert again["resumed_from"] == [first["report_id"]]
    # A report made under another seed is another configuration: refused.
    (d / "eval-report-dracula.json").write_text(
        json.dumps(
            {
                "book": "dracula",
                "steps": {"arms_compare": {"arms": first | {"seed": 7}}},
            }
        )
    )
    with pytest.raises(SystemExit, match="cannot be resumed"):
        await arms.step_arms_compare(ctx)
    # Two earlier reports that rated one pair differently are refused too.
    (d / "eval-report-dracula.json").write_text(
        json.dumps({"book": "dracula", "steps": {"arms_compare": {"arms": first}}})
    )
    clash = json.loads(json.dumps(first))
    clash["report_id"] = "other"
    clash["pairs"][0]["outcome"] = "A"
    d2 = root / "78" / "eval-report-78"
    d2.mkdir(parents=True)
    (d2 / "eval-report-dracula.json").write_text(
        json.dumps({"book": "dracula", "steps": {"arms_compare": {"arms": clash}}})
    )
    with pytest.raises(SystemExit, match="twice in from_runs"):
        await arms.step_arms_compare(ctx)


async def test_runs_of_two_apps_are_refused_and_a_product_failure_with_text_stays_in(
    setup, monkeypatch
):
    import os
    from pathlib import Path

    assert arms.excluded(_row(1, "text", failure="product")) is None  # SPEC-96's rule
    assert arms.excluded(_row(1, "text", failure="quota")) == "quota"
    assert arms.excluded(None) == "not_attempted"
    root = Path(os.environ["EVAL_PRIOR_REPORTS"])
    f = root / "2" / "eval-report-2" / "eval-report-dracula.json"
    f.write_text(json.dumps(json.loads(f.read_text()) | {"app_sha": "b" * 40}))
    _, ctx = setup(lambda p: 1)
    with pytest.raises(SystemExit, match="2 app shas"):
        await arms.step_arms_compare(ctx)


SHA, DIGEST = "a" * 40, "d" * 64


def _result(judge, outcomes, book="dracula", run="1", **kw):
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
                    "words": {arm: 900, "A": 1000},
                }
            )
    return {
        "book": book,
        "judge": judge,
        "pairs": pairs,
        "seed": 1,
        "run": run,
        "report_id": f"{judge}-{run}",
        "app_sha": SHA,
        "days_digest": DIGEST,
        "strict_model": "m" if judge == "strict" else None,
    } | kw


def _an(results, **kw):
    """analyze() with the expected inventory taken from the primary's own rated
    pairs (each test builds a small experiment of its own)."""
    exp = {}
    for r in results:
        if r["judge"] == "sonnet":
            for p in r["pairs"]:
                if p["outcome"] is not None:
                    exp[p["arm"]] = exp.get(p["arm"], 0) + 1
    return arms_analyze.analyze(results, resamples=200, expected=exp, **kw)


WINS = {("N", pos): ["N", "N", "tie"] for pos in range(1, 9)}  # 8 clusters prefer N
FLAT = {("V", pos): ["V", "A"] for pos in range(1, 9)}  # no difference


def test_the_analysis_scores_clusters_and_applies_holm_and_the_floor():
    res = _an([_result("sonnet", WINS | FLAT | {("P", 1): ["A", "A"]})])
    n, v = res["tests"]["sonnet"]["N"], res["tests"]["sonnet"]["V"]
    assert n["score"] == pytest.approx(0.8333, abs=1e-3) and n["n_clusters"] == 8
    assert n["pooled_pair_mean"] == pytest.approx(0.8333, abs=1e-3)
    assert n["outcomes"] == {"treatment": 16, "A": 0, "tie": 8}
    assert n["tie_share"] == pytest.approx(0.3333, abs=1e-3)
    assert n["decisive_win_share"] == 1.0 and not n["at_floor"]
    assert n["mean_words"] == {"A": 1000.0, "N": 900.0}
    assert n["by_run (descriptive)"]["n_clusters"] == 3  # the three day-runs
    assert v["score"] == 0.5 and v["p"] == 1.0
    assert res["holm"]["N"]["reject"] and not res["holm"]["V"]["reject"]
    assert "candidate for removal, for the user to decide" in res["decisions"]["N"]
    assert "not qualified on this instrument" in res["decisions"]["N"]
    assert "two thirds of E4's loss" in res["decisions"]["V"]
    assert res["decisions"]["P"].startswith("descriptive only")
    assert res["reading"].startswith("E4's loss is localised to: the book-narration")
    floor = _an(
        [
            _result(
                "sonnet",
                FLAT
                | {("N", 1): ["tie", "tie", "tie"]}
                | {("N", p): ["tie", "tie", "A", "N"] for p in range(2, 9)},
            )
        ]
    )
    assert floor["tests"]["sonnet"]["N"]["at_floor"]
    assert "order-driven" in floor["decisions"]["N"]
    assert floor["reading"] == "E4's loss is not localised by this design"
    helps = _result("sonnet", {("N", pos): ["A", "A"] for pos in range(1, 9)} | FLAT)
    assert "the lever stays" in _an([helps])["decisions"]["N"]
    small = _result("sonnet", {("N", pos): ["N", "N"] for pos in range(1, 4)} | FLAT)
    assert "too few clusters" in _an([small])["decisions"]["N"]


@pytest.mark.parametrize(
    ("strict", "want"),
    [
        ({k: ["N", "N", "N"] for k in WINS}, "robust"),
        ({k: ["A", "A", "A"] for k in WINS}, "contradicted"),
        ({k: ["N", "A", "tie"] for k in WINS}, "not robust: not confirmed"),
        (
            {k: ["tie", "tie", "N"] for k in WINS},
            "not robust: the second judge is order-driven",
        ),
        ({k: ["N", "N"] for k in WINS}, "incomplete"),
    ],
)
def test_the_second_opinion_is_robust_contradicted_incomplete_or_not_robust(
    strict, want
):
    res = _an([_result("sonnet", WINS | FLAT), _result("strict", strict | FLAT)])
    assert res["second_opinion"]["N"].startswith(want)
    assert res["second_opinion"]["V"] == "descriptive only"
    assert res["agreement"]["both_rated"] > 0


def test_the_analysis_refuses_conflicts_unrated_pairs_and_foreign_reports(tmp_path):
    first = _result("sonnet", {("N", 1): [None, "N"]} | FLAT)
    same = _result("sonnet", {("N", 1): ["A", "N"]}, run="2")
    kept, counts = arms_analyze.table([first, same])
    got = {k[1]: p["outcome"] for k, p in kept["sonnet"].items() if k[2] == "N"}
    assert got == {"d0": "A", "d1": "N"}  # the unrated one filled, the rated one kept
    assert counts["sonnet"]["N"] == {"rated": 2}
    clash = _result("sonnet", {("N", 1): ["A", "A"]}, run="3")
    with pytest.raises(SystemExit, match="rated .* twice"):
        arms_analyze.table([first, same, clash])
    # A report left out of the inputs stops the analysis, not shrinks it.
    whole = _result("sonnet", WINS | FLAT)
    with pytest.raises(SystemExit, match="registered experiment"):
        arms_analyze.analyze([whole], resamples=200)  # the real inventory
    with pytest.raises(SystemExit, match="registered experiment"):
        arms_analyze.analyze(
            [whole], resamples=200, expected={"N": 24, "V": 16, "P": 6}
        )
    assert arms_analyze.EXPECTED == {"N": 114, "V": 108, "P": 108}
    with pytest.raises(SystemExit, match="unrated"):
        _an([first])
    # An excluded sighting that is later rated counts once, as rated.
    gone = _result("sonnet", {("N", 1): [None]})
    gone["pairs"][0]["excluded"] = "unpaired"
    seen = _result("sonnet", {("N", 1): ["N"]}, run="2")
    assert arms_analyze.table([gone, seen])[1]["sonnet"]["N"] == {"rated": 1}
    assert arms_analyze.table([gone])[1]["sonnet"]["N"] == {"excluded:unpaired": 1}
    # Neither rated: the eligible sighting wins in either order, so it is unrated.
    open_ = _result("sonnet", {("N", 1): [None]}, run="2")
    for order in ([gone, open_], [open_, gone]):
        assert arms_analyze.table(order)[1]["sonnet"]["N"] == {"unrated": 1}
    for bad in ({"app_sha": "b" * 40}, {"days_digest": "e" * 64}, {"judge": "free"}):
        with pytest.raises(SystemExit):
            arms_analyze.check_pins([first | bad], SHA, DIGEST)
    with pytest.raises(SystemExit, match="mixed"):
        arms_analyze.check_pins([first, same | {"seed": 2}], SHA, DIGEST)
    assert arms_analyze.check_pins([first, same], SHA, DIGEST)["reports"] == 2
    # Files and bundles are both read; one report seen twice is one report.
    bundle = {
        "reports": {
            "eval-report-dracula.json": {"steps": {"arms_compare": {"arms": first}}}
        }
    }
    f = tmp_path / "eval-report-x.json"
    f.write_text(json.dumps({"steps": {"arms_compare": {"arms": first}}}))
    g = tmp_path / "eval-report-y.json"
    g.write_text(json.dumps({"steps": {"arms_compare": {"arms": same}}}))
    got = arms_analyze.collect([g, f], [bundle])
    assert [r["report_id"] for r in got] == ["sonnet-1", "sonnet-2"]  # by run


def test_counts_mode_prints_coverage_without_an_outcome(tmp_path, capsys):
    f = tmp_path / "eval-report-x.json"
    part = _result("sonnet", {("N", 1): [None, "N"]})
    f.write_text(json.dumps({"steps": {"arms_compare": {"arms": part}}}))
    arms_analyze.main([str(f), "--app-sha", SHA, "--days-digest", DIGEST, "--counts"])
    out = capsys.readouterr().out
    assert '"rated": 1' in out and '"unrated": 1' in out
    assert "score" not in out and "outcomes" not in out
