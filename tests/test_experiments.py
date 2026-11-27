from pathlib import Path

import pytest

from armtune.cli import load_script
from armtune.llm import FakeLLM
from armtune.spec import load_config
from armtune.store import Store

run_all = load_script("experiments/run_all.py", "armtune_run_all")
FIXTURES = Path(__file__).parent / "fixtures"


def test_plan_covers_the_spec_experiments():
    plan = run_all.load_plan()
    assert set(plan.experiments) == {"feedback", "rounds", "models"}
    jobs = run_all.make_jobs(plan)
    n = len({j.function for j in jobs})
    assert n == 40
    arms = {(j.experiment, j.arm) for j in jobs}
    assert ("feedback", "single_shot") in arms and ("rounds", "no_early_stop") in arms
    assert len(jobs) == n * sum(len(e.arms) for e in plan.experiments.values()) * plan.repeats


def test_arm_overrides_become_the_run_config():
    plan = run_all.load_plan()
    base = load_config()
    by = {(j.experiment, j.arm): j for j in run_all.make_jobs(plan, functions=["popcount"])}
    assert by["feedback", "single_shot"].config(base, None).max_rounds == 1
    rounds = by["rounds", "no_early_stop"].config(base, None)
    assert rounds.max_rounds == 10 and rounds.patience == 10 and rounds.model == base.model
    assert by["models", "gemini-3.8-flash"].config(base, None).model == "gemini-3.8-flash"
    assert by["feedback", "loop"].tag == "feedback/loop#1"


def test_bad_plans_are_rejected():
    plan = run_all.Plan.model_validate({"experiments": {"x": {"arms": {"a": {"max_roundz": 3}}}}})
    with pytest.raises(ValueError, match="max_roundz"):
        run_all.make_jobs(plan, functions=["popcount"])
    with pytest.raises(ValueError, match="nope"):
        run_all.make_jobs(run_all.load_plan(), only=["nope"])


def test_dry_run_describes_without_running(capsys, monkeypatch, tmp_path):
    monkeypatch.setattr("armtune.store.Store.__init__.__defaults__", (tmp_path / "t.db",))
    assert run_all.main(["--dry-run", "--only", "feedback", "--functions", "popcount", "gcd"]) == 0
    out = capsys.readouterr().out
    assert "4 runs planned, 0 already done, 4 to run" in out and "at most 12 LLM calls" in out


def test_sweep_runs_tags_and_resumes(tmp_path, monkeypatch):
    monkeypatch.setattr("armtune.agent.BEST_DIR", tmp_path / "best")
    fenced = f"```asm\n{(FIXTURES / 'popcount_correct.s').read_text()}```"
    plan = run_all.Plan.model_validate({"experiments": {"feedback": {"arms": {
        "single_shot": {"max_rounds": 1}, "loop": {"max_rounds": 2}}}}})
    base = load_config().model_copy(update={"fuzz_count": 200, "timing_runs": 1, "timing_max_seconds": 0.05,
                                            "smt": False})
    jobs = run_all.make_jobs(plan, functions=["popcount"])
    store = Store(tmp_path / "t.db")
    made = []

    def fake(model, cfg):
        made.append(model)
        return FakeLLM([fenced] * cfg.max_rounds)

    assert run_all.run_jobs(jobs, plan, base, store, fake, log=lambda s: None) == \
        {"skipped": 0, "ran": 2, "errors": 0}
    tags = [r["experiment"] for r in store.db.execute("SELECT experiment FROM runs ORDER BY id")]
    assert tags == ["feedback/single_shot#1", "feedback/loop#1"]
    # A second sweep finds both done.
    assert run_all.run_jobs(jobs, plan, base, store, fake, log=lambda s: None)["skipped"] == 2
    assert len(made) == 2
    store.close()


def test_repeated_errors_stop_the_sweep(tmp_path):
    plan = run_all.Plan.model_validate({"experiments": {"feedback": {"arms": {"single_shot": {"max_rounds": 1}}}}})
    jobs = run_all.make_jobs(plan, functions=["popcount", "gcd", "clamp", "sign"])
    store = Store(tmp_path / "t.db")

    def broken(model, cfg):
        raise RuntimeError("no API key")

    t = run_all.run_jobs(jobs, plan, load_config(), store, broken, log=lambda s: None)
    assert t == {"skipped": 0, "ran": 0, "errors": 3}
    store.close()
