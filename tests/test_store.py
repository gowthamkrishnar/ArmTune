from armtune.store import Store


def test_run_and_attempts_round_trip(tmp_path):
    s = Store(tmp_path / "t.db")
    run = s.start_run("popcount", "bits", "fake", 3, {"a": 1})
    s.log_attempt(run, 1, "assemble_error", message="bad", input_tokens=10, output_tokens=5)
    s.log_attempt(run, 2, "passed", speedup=2.5)
    s.finish_run(run, outcome="faster", best_round=2, best_speedup=2.5, rounds_used=2)
    r = s.run(run)
    assert r["outcome"] == "faster" and r["finished_at"]
    att = s.attempts(run)
    assert [a["status"] for a in att] == ["assemble_error", "passed"]
    assert att[1]["speedup"] == 2.5
    s.close()


def test_old_database_gets_new_columns(tmp_path):
    import sqlite3

    from armtune.store import SCHEMA

    path = tmp_path / "old.db"
    db = sqlite3.connect(path)
    db.executescript(SCHEMA.split("CREATE TABLE IF NOT EXISTS rechecks")[0])  # the pre-Phase-4 tables
    db.close()
    s = Store(path)
    cols = {r["name"] for r in s.db.execute("PRAGMA table_info(attempts)")}
    assert {"verdict", "smt_verdict", "smt_detail"} <= cols
    run = s.start_run("popcount", "bits", "fake", 1, {})
    a = s.log_attempt(run, 1, "passed", verdict="proved", smt_verdict="proved", asm="ret")
    s.log_recheck(a, "passed", "proved", "proved", "ok", "fine")
    assert [r["id"] for r in s.tests_passed_attempts()] == [a]
    s.close()
