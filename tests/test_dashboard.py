from pathlib import Path

from armtune.cli import load_script, save_proof
from armtune.store import Store

dash = load_script("app/dashboard.py", "armtune_dashboard")
FIXTURES = Path(__file__).parent / "fixtures"


def test_locked_without_a_password(monkeypatch):
    monkeypatch.delenv("ARMTUNE_DASHBOARD_PASSWORD", raising=False)
    monkeypatch.delenv("ARMTUNE_DASHBOARD_OPEN", raising=False)
    assert dash.password_state() == "locked" and not dash.password_ok("")
    monkeypatch.setenv("ARMTUNE_DASHBOARD_PASSWORD", "s3cret-horse")
    assert dash.password_state() == "password"
    assert dash.password_ok("s3cret-horse") and not dash.password_ok("s3cret") and not dash.password_ok("")
    monkeypatch.setenv("ARMTUNE_DASHBOARD_OPEN", "1")
    assert dash.password_state() == "open"


def test_runs_attempts_and_summary(tmp_path):
    s = Store(tmp_path / "t.db")
    a = s.start_run("popcount", "bits", "m", 2, {})
    s.log_attempt(a, 1, "passed", speedup=9.5, verdict="proved", asm="ret")
    s.finish_run(a, outcome="faster", best_round=1, best_speedup=9.5, input_tokens=10, output_tokens=5)
    b = s.start_run("mine", "loops", "m", 1, {}, "optimize:proj")
    s.finish_run(b, outcome="faster", best_speedup=20.0)
    s.close()
    rows = dash.runs(tmp_path / "t.db")
    assert [r["source"] for r in rows] == ["your project", "benchmark"] and rows[1]["tokens"] == 15
    att = dash.attempts(a, tmp_path / "t.db")
    assert att[0]["verdict"] == "proved" and att[0]["asm"] == "ret"
    proofs = [{"function": "f", "category": "bits", "opt": o, "verdict": v, "seconds": 0.1, "note": n}
              for o, v, n in [("O2", "proved", ""), ("O3", "unknown", "too slow")]]
    sm = dash.summary(rows, proofs)
    # Project runs don't count toward the benchmark's numbers.
    assert sm == {"functions": 1, "proved_o3": 0, "runs": 1, "best_speedup": 9.5,
                  "best_function": "popcount", "best_run": a}
    assert dash.proof_table(proofs) == [{"function": "f", "category": "bits", "O2": "proved", "O3": "unknown",
                                          "O3 seconds": 0.1, "why not proved": "too slow"}]
    assert dash.runs(tmp_path / "none.db") == []


def test_save_proof_keeps_the_latest_per_function_and_level(tmp_path):
    path = tmp_path / "p.json"
    save_proof("f", "bits", "O3", "unknown", 60.0, "Z3 ran out of time", path)
    save_proof("f", "bits", "O2", "proved", 0.1, "", path)
    save_proof("f", "bits", "O3", "proved", 0.4, "", path)
    rows = dash.proofs(path)
    assert [(r["opt"], r["verdict"], r["note"]) for r in rows] == [("O2", "proved", ""), ("O3", "proved", "")]


def test_live_checker_proves_and_refutes_without_a_compiler():
    spec = dash.provable_specs()["popcount"]
    ok = dash.check_proof(spec, (FIXTURES / "popcount_correct.s").read_text())
    assert ok.verdict == "proved" and dash.explain(ok).startswith("Proved")
    bad = dash.check_proof(spec, (FIXTURES / "popcount_rare_bug.s").read_text())
    assert bad.verdict == "failed" and "3735928559" in dash.explain(bad)
    big = dash.check_proof(spec, "nop\n" * 10_000)
    assert big.verdict == "unknown" and "KB" in big.reason
    assert "max_array" not in dash.provable_specs()  # arrays are not modelled
    assert all((FIXTURES / f).exists() for _, f in dash.EXAMPLES.values())


# --- the web server

from fastapi.testclient import TestClient  # noqa: E402


def client(monkeypatch, password="horse-battery", open_=False):
    monkeypatch.delenv("ARMTUNE_DASHBOARD_OPEN", raising=False)
    monkeypatch.delenv("ARMTUNE_DASHBOARD_PASSWORD", raising=False)
    if password:
        monkeypatch.setenv("ARMTUNE_DASHBOARD_PASSWORD", password)
    if open_:
        monkeypatch.setenv("ARMTUNE_DASHBOARD_OPEN", "1")
    return TestClient(dash.create_app(), follow_redirects=False)


def test_everything_but_health_and_sign_in_needs_a_session(monkeypatch):
    c = client(monkeypatch)
    assert c.get("/healthz").text == "ok"
    assert c.get("/").headers["location"] == "/login"
    assert c.get("/login").status_code == 200 and c.get("/static/app.css").status_code == 200
    for path in ("/api/overview", "/api/function/popcount", "/api/run/5", "/api/examples"):
        assert c.get(path).status_code == 401, path
    assert c.post("/api/prove", json={"function": "popcount", "asm": "ret"}).status_code == 401


def test_sign_in_sets_a_cookie_that_a_new_password_revokes(monkeypatch):
    c = client(monkeypatch)
    bad = c.post("/login", data={"password": "nope"})
    assert bad.headers["location"] == "/login?wrong=1" and dash.COOKIE not in bad.cookies
    ok = c.post("/login", data={"password": "horse-battery"})
    assert ok.headers["location"] == "/" and "httponly" in ok.headers["set-cookie"].lower()
    assert "samesite=strict" in ok.headers["set-cookie"].lower()
    c.cookies.set(dash.COOKIE, ok.cookies[dash.COOKIE])
    assert c.get("/").status_code == 200 and c.get("/api/overview").status_code == 200
    monkeypatch.setenv("ARMTUNE_DASHBOARD_PASSWORD", "a-new-one")
    assert c.get("/api/overview").status_code == 401


def test_sessions_expire_and_cannot_be_forged(monkeypatch):
    client(monkeypatch)
    good = dash.make_session(now=1000.0)
    assert dash.session_ok(good, now=1001.0)
    assert not dash.session_ok(good, now=1000.0 + dash.SESSION_HOURS * 3600 + 1)
    expires, sig = good.split(".")
    assert not dash.session_ok(f"{int(expires) + 99999}.{sig}", now=1001.0)
    assert not dash.session_ok("garbage", now=1001.0) and not dash.session_ok(None)


def test_locked_without_a_password_and_open_locally(monkeypatch):
    c = client(monkeypatch, password=None)
    assert c.get("/api/access").json() == {"state": "locked"}
    assert c.post("/login", data={"password": ""}).headers["location"] == "/login?locked=1"
    assert c.get("/api/overview").status_code == 401
    o = client(monkeypatch, password=None, open_=True)
    assert o.get("/api/overview").status_code == 200


def test_data_and_proofs_over_the_api(monkeypatch):
    c = client(monkeypatch, open_=True)
    ov = c.get("/api/overview").json()
    assert ov["summary"]["functions"] == 40 and len(ov["functions"]) == 40
    pc = next(f for f in ov["functions"] if f["function"] == "popcount")
    assert pc["signature"] == "int32_t popcount(uint32_t x)" and pc["provable"]
    d = c.get("/api/function/popcount").json()
    assert "while" in d["c"] and "_popcount:" in d["clang_o3"]
    assert c.get("/api/function/nope").status_code == 404
    assert {e["id"] for e in c.get("/api/examples").json()} == set(dash.EXAMPLES)
    rare = (FIXTURES / "popcount_rare_bug.s").read_text()
    v = c.post("/api/prove", json={"function": "popcount", "asm": rare}).json()
    assert v["verdict"] == "failed" and v["args"] == {"x": 3735928559} and v["got"] == 0
    assert c.post("/api/prove", json={"function": "max_array", "asm": "ret"}).status_code == 400
    assert c.get("/").headers["x-frame-options"] == "DENY"
