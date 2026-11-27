from pathlib import Path

import pytest

from armtune.cli import load_script, main
from armtune.store import Store

report = load_script("analysis/report.py", "armtune_report")

ASM = "\t.globl\t_popcount\n_popcount:\n\tfmov\ts0, w0 ; move\n\tcnt\tv0.8b, v0.8b\n\tret\n"


def run(s, fn, cat, exp, outcome, best=None, attempts=(), model="m", tokens=(1000, 500), cost=0.01):
    rid = s.start_run(fn, cat, model, 5, {"min_gain": 0.02}, exp)
    for rnd, status, speedup, verdict in attempts:
        s.log_attempt(rid, rnd, status, speedup=speedup, verdict=verdict, asm=ASM,
                      baseline_ns=2.0 if speedup else None, candidate_ns=2.0 / speedup if speedup else None)
    best_round = next((a[0] for a in attempts if a[2] == best), None) if best else None
    s.finish_run(rid, outcome=outcome, best_round=best_round, best_speedup=best,
                 best_asm=ASM if best else None, input_tokens=tokens[0], output_tokens=tokens[1], cost_usd=cost)
    return rid


@pytest.fixture
def db(tmp_path):
    path = tmp_path / "r.db"
    s = Store(path)
    run(s, "popcount", "bits", "feedback/single_shot#1", "faster", 3.0, [(1, "passed", 3.0, "proved")])
    run(s, "gcd", "loops", "feedback/single_shot#1", "no_verified", None, [(1, "test_failed", None, "failed")])
    run(s, "popcount", "bits", "feedback/loop#1", "faster", 9.5,
        [(1, "fuzz_failed", None, "failed"), (2, "passed", 9.5, "proved")])
    run(s, "gcd", "loops", "feedback/loop#1", "verified_not_faster", 1.01,
        [(1, "smt_failed", None, "failed"), (2, "passed", 1.01, "tested-only")])
    run(s, "clamp", "branches", "feedback/loop#1", "verified_not_faster", 0.8, [(1, "passed", 0.8, "proved")])
    run(s, "isqrt", "loops", "rounds/no_early_stop#1", "faster", 1.5,
        [(1, "test_failed", None, "failed"), (2, "passed", 0.9, "tested-only"), (4, "passed", 1.5, "tested-only")])
    run(s, "popcount", "bits", "models/a#1", "faster", 4.0, [(1, "passed", 4.0, "proved")], model="a",
        tokens=(3000, 1000), cost=0.5)
    run(s, "popcount", "bits", "models/b#1", "no_verified", None, [(1, "test_failed", None, "failed")], model="b",
        tokens=(500, 500), cost=None)
    rid = s.start_run("gcd", "loops", "m", 5, {}, None)
    s.finish_run(rid, outcome="error", error="quota")  # errors are left out
    s.close()
    return path


def test_experiment_numbers(db):
    runs = report.load_runs(db)
    assert len(runs) == 8

    fb = report.feedback(runs)
    # clamp has only a loop run, so both arms are compared on popcount and gcd.
    assert fb["single_shot"] == {"runs": 2, "correct": 50.0, "faster": 50.0, "dropped": []}
    assert fb["loop"] == {"runs": 2, "correct": 100.0, "faster": 50.0, "dropped": ["clamp"]}

    rd = report.rounds(runs)
    assert rd[1]["correct"] == 0 and rd[3]["correct"] == 100 and rd[3]["faster"] == 0
    assert rd[5]["faster"] == 100 and rd[10]["median_speedup"] == 1.5

    ck = report.checks(runs)
    # Across every run, 9 attempts passed the fixed tests; 2 of them were wrong.
    assert ck["caught_by_fuzz"] == 1 and ck["caught_by_smt"] == 1
    assert ck["tests_passed"] == 9 and ck["proved"] == 4 and ck["tested_only"] == 3

    cat = report.categories(runs)  # the loop arm only
    assert cat["bits"]["win"] == 1 and cat["loops"]["tie"] == 1 and cat["branches"]["loss"] == 1

    md = report.models(runs)
    assert md["a"]["verified"] == 1 and md["a"]["tokens_per_verified"] == 4000 and md["a"]["cost_per_verified"] == 0.5
    assert md["b"]["verified"] == 0 and md["b"]["tokens_per_verified"] is None


def test_headline_fills_in_the_spec_sentence(db):
    runs = report.load_runs(db)
    h = report.headline(report.feedback(runs), report.checks(runs))
    assert h == ("With feedback, the agent produced correct, faster code for 50% of functions vs 50% single-shot "
                 "(2 functions), "
                 "and stronger verification caught 22% of outputs that passed tests but were wrong.")


def test_one_command_regenerates_every_chart(db, tmp_path, capsys):
    out = tmp_path / "report"
    assert main(["report", "--db", str(db), "--out", str(out)]) == 0
    assert sorted(p.name for p in out.glob("*.png")) == [
        "1_feedback.png", "2_rounds.png", "3_checks.png", "4_categories.png", "5_models.png"]
    md = (out / "report.md").read_text()
    assert "**With feedback" in md and "| loop | 2 | 100% | 50% |" in md and "left out" in md and "clamp" in md
    examples = sorted((tmp_path / "examples").glob("*.md"))
    # One per function that beat clang: popcount (best 9.5x) and isqrt; proved first.
    assert [p.name for p in examples] == ["1_popcount.md", "2_isqrt.md"]
    ex = examples[0].read_text()
    assert "9.50x faster" in ex and "proved equal by Z3" in ex and "`cnt v0.8b, v0.8b`" in ex
    assert ".globl" not in ex


def test_empty_database_still_makes_a_report(tmp_path):
    Store(tmp_path / "e.db").close()
    path = report.make_report(tmp_path / "e.db", tmp_path / "rep", tmp_path / "ex")
    assert "No `feedback` runs yet" in path.read_text() and not list((tmp_path / "rep").glob("*.png"))


def test_missing_database_is_an_error(tmp_path, capsys):
    assert main(["report", "--db", str(tmp_path / "nope.db")]) == 2
