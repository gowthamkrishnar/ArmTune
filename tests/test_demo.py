from pathlib import Path

from armtune.cli import load_script
from armtune.spec import load_config, load_spec
from armtune.store import Store

demo = load_script("app/demo.py", "armtune_demo")
FIXTURES = Path(__file__).parent / "fixtures"
CFG = load_config().model_copy(update={"fuzz_count": 200, "timeout_seconds": 5})


def test_imports_without_streamlit_and_groups_functions():
    groups = demo.functions_by_category()
    assert sorted(groups) == ["arithmetic", "arrays", "bits", "branches", "loops"]
    assert all(len(v) == 8 for v in groups.values())


def test_readable_asm_keeps_only_code():
    asm = "\t.globl\t_f ; export\n_f:\n\tcnt\tv0.8b, v0.8b // count\n\n\tret\n"
    assert demo.readable_asm(asm) == "_f:\n\tcnt\tv0.8b, v0.8b\n\tret"


def test_check_assembly_gives_the_verdict():
    spec = load_spec("popcount")
    ok = demo.check_assembly(spec, (FIXTURES / "popcount_correct.s").read_text(), CFG, time_it=False)
    assert ok.status == "passed" and ok.verdict == "proved"
    bad = demo.check_assembly(spec, (FIXTURES / "popcount_rare_bug.s").read_text(), CFG, time_it=False)
    assert bad.status == "smt_failed" and bad.verdict == "failed" and "3735928559" in bad.message


def test_logged_runs_and_round_words(tmp_path):
    assert demo.logged_runs(tmp_path / "none.db") == []
    s = Store(tmp_path / "t.db")
    rid = s.start_run("popcount", "bits", "m", 3, {})
    s.finish_run(rid, outcome="faster", best_speedup=9.5, rounds_used=2, input_tokens=10, output_tokens=5)
    s.close()
    rows = demo.logged_runs(tmp_path / "t.db")
    assert rows[0]["function"] == "popcount" and rows[0]["tokens"] == 15
    assert demo.describe_round("passed", "proved", 9.5) == "verified (proved), 9.50x vs clang -O3"
    assert demo.describe_round("fuzz_failed", "failed", None) == "failed fuzzing"
