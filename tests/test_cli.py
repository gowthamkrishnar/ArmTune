import re
from pathlib import Path

from armtune.cli import main

FIXTURES = Path(__file__).parent / "fixtures"


def test_bench_baseline_one_function(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr("armtune.build.BUILD_DIR", tmp_path / "build")
    monkeypatch.setattr("armtune.build.BASELINE_DIR", tmp_path / "baselines")
    assert main(["bench", "--baseline", "popcount"]) == 0
    out = capsys.readouterr().out
    assert "popcount" in out and "all tests passed" in out
    assert (tmp_path / "baselines" / "popcount.O3.s").exists()


def test_verify_exit_codes(capsys):
    assert main(["verify", "popcount", str(FIXTURES / "popcount_correct.s")]) == 0
    assert main(["verify", "max_array", str(FIXTURES / "max_array_wrong.s")]) == 1
    out = capsys.readouterr().out
    assert "PASSED" in out and "FUZZ FAILED" in out


def test_bench_candidate_refuses_unverified(capsys):
    assert main(["bench", "popcount", "--candidate", str(FIXTURES / "popcount_wrong.s")]) == 1
    assert "ns/call" not in capsys.readouterr().out


def test_verify_prints_the_verdict(capsys):
    assert main(["verify", "popcount", str(FIXTURES / "popcount_rare_bug.s")]) == 1
    out = capsys.readouterr().out
    assert "SMT FAILED" in out and "verdict: failed" in out and "3735928559" in out


def test_prove_baselines(capsys):
    assert main(["prove", "abs_diff", "max_array", "--opt", "O3", "--timeout", "30"]) == 0
    out = capsys.readouterr().out
    assert "abs_diff" in out and "proved" in out and "array" in out
    assert "2 proofs: 1 proved, 1 unknown, 0 failed" in out


def test_recheck_counts_false_passes(tmp_path, capsys):
    from armtune.cli import recheck_cmd
    from armtune.store import Store

    db = tmp_path / "t.db"
    s = Store(db)
    run = s.start_run("popcount", "bits", "fake", 3, {})
    # As logged before SMT existed: the rare bug was "passed".
    for k, (status, fixture) in enumerate([("passed", "popcount_rare_bug"), ("passed", "popcount_correct"),
                                           ("test_failed", "popcount_wrong")], 1):
        s.log_attempt(run, k, status, asm=(FIXTURES / f"{fixture}.s").read_text())
    run2 = s.start_run("max_array", "arrays", "fake", 1, {})
    s.log_attempt(run2, 1, "fuzz_failed", asm=(FIXTURES / "max_array_wrong.s").read_text())
    s.close()

    assert recheck_cmd(None, None, db) == 0
    out = capsys.readouterr().out
    assert "3 attempt(s) passed the fixed tests" in out
    assert re.search(r"caught by fuzzing\s+1\n", out) and re.search(r"caught by SMT after fuzzing\s+1\n", out)
    assert re.search(r"proved equal by Z3\s+1\n", out)
    assert "false passes: 2 of 3" in out
    s = Store(db)
    assert s.db.execute("SELECT COUNT(*) FROM rechecks").fetchone()[0] == 3
    s.close()
