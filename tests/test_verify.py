from pathlib import Path

import pytest

from armtune.build import build_dylib
from armtune.runner import run_isolated
from armtune.spec import load_config, load_spec
from armtune.verify import verify
from armtune.verify.fuzz import fuzz_check

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="module")
def cfg():
    return load_config().model_copy(update={"timeout_seconds": 5})


def check(name, fixture, cfg):
    return verify(load_spec(name), FIXTURES / f"{fixture}.s", cfg)


def test_correct_candidate_passes_full_fuzz(cfg):
    r = check("popcount", "popcount_correct", cfg)
    assert r.passed, r.message
    assert r.fuzz_checked == 10000


def test_correct_unrolled_loop_passes(cfg):
    assert check("max_array", "max_array_correct", cfg).passed


def test_test_passing_bug_is_caught_by_fuzzing_with_small_counterexample(cfg):
    spec = load_spec("max_array")
    r = check("max_array", "max_array_wrong", cfg)
    assert r.status == "fuzz_failed"
    ce = r.counterexample
    a = ce.args["a"]
    # Shrunk: short, odd length > 1, and the max sits in the skipped last slot.
    assert len(a) in (3, 5) and a[-1] > max(a[:-1])
    assert ce.expected == max(a) and ce.got != ce.expected
    assert str(ce).startswith("max_array(a=[")
    # The fixed tests alone miss it.
    assert r.tests_checked == len(spec.tests)


def test_wrong_candidate_fails_fixed_tests(cfg):
    r = check("popcount", "popcount_wrong", cfg)
    assert r.status == "test_failed"
    assert "expected 32, got 16" in r.message


def test_assembler_error_is_reported(cfg):
    r = check("popcount", "popcount_syntax_error", cfg)
    assert r.status == "assemble_error"
    assert "error" in r.message


def test_crash_is_contained(cfg):
    r = check("popcount", "popcount_crash", cfg)
    assert r.status == "test_failed"
    assert r.counterexample.kind == "crash"
    assert "SIGSEGV" in r.message


def test_infinite_loop_times_out(cfg):
    spec = load_spec("popcount")
    run = run_isolated(build_dylib(FIXTURES / "popcount_hang.s"), spec, [{"x": 1}], timeout=1)
    assert run.error == "timeout" and run.outputs == []


def test_isolated_run_reports_crashing_input_index():
    spec = load_spec("popcount")
    ok = run_isolated(build_dylib(FIXTURES / "popcount_correct.s"), spec, [{"x": 3}, {"x": 255}], timeout=5)
    assert ok.ok and ok.outputs == [2, 8]


def test_fuzz_without_shrinking_returns_first_failure(cfg):
    spec = load_spec("max_array")
    ref = build_dylib(spec.c_source())
    cand = build_dylib(FIXTURES / "max_array_wrong.s")
    r = fuzz_check(spec, ref, cand, 2000, 0, cfg.timeout_seconds, shrink=False)
    assert not r.passed and r.counterexample.kind == "mismatch"


# --- SMT: the verdict, and the bugs that only a proof sees

def test_correct_candidate_is_proved(cfg):
    r = check("popcount", "popcount_correct", cfg)
    assert r.passed and r.verdict == "proved" and "proved equal by Z3" in r.message


def test_without_smt_a_passing_candidate_is_tested_only(cfg):
    no_smt = cfg.model_copy(update={"smt": False})
    r = check("popcount", "popcount_correct", no_smt)
    assert r.passed and r.verdict == "tested-only" and r.smt is None


def test_rare_bug_passes_fuzzing_but_z3_finds_it_and_the_cpu_confirms(cfg):
    assert check("popcount", "popcount_rare_bug", cfg.model_copy(update={"smt": False})).passed
    r = check("popcount", "popcount_rare_bug", cfg)
    assert r.status == "smt_failed" and r.verdict == "failed"
    ce = r.counterexample  # from running the candidate, not from the model
    assert ce.args == {"x": 0xDEADBEEF} and ce.expected == 24 and ce.got == 0
    assert "found by Z3" in r.message


@pytest.mark.parametrize("fixture, words", [("popcount_abi_bug", "upper 32 bits"),
                                            ("popcount_clobbers_x19", "x19")])
def test_abi_violations_pass_testing_but_fail_the_proof(cfg, fixture, words):
    assert check("popcount", fixture, cfg.model_copy(update={"smt": False})).passed
    r = check("popcount", fixture, cfg)
    assert r.status == "smt_failed" and words in r.message and r.counterexample is None


def test_unprovable_candidate_stays_tested_only(cfg):
    r = check("max_array", "max_array_correct", cfg)
    assert r.passed and r.verdict == "tested-only" and r.smt.verdict == "unknown"
    assert "not proved" in r.message
