from pathlib import Path

import pytest

from armtune.agent import run_agent
from armtune.llm import FakeLLM
from armtune.spec import load_config, load_spec
from armtune.store import Store

FIXTURES = Path(__file__).parent / "fixtures"


def fenced(name):
    return f"Here you go:\n```asm\n{(FIXTURES / f'{name}.s').read_text()}```\n"


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setattr("armtune.agent.BEST_DIR", tmp_path / "best")
    cfg = load_config().model_copy(update={
        "fuzz_count": 1000, "timing_runs": 1, "timing_max_seconds": 0.1, "timeout_seconds": 5})
    store = Store(tmp_path / "t.db")
    yield cfg, store
    store.close()


def test_feedback_loop_reaches_verified_faster_version(env):
    cfg, store = env
    llm = FakeLLM([fenced("popcount_syntax_error"), fenced("popcount_wrong"), fenced("popcount_correct"),
                   fenced("popcount_correct"), fenced("popcount_correct"), fenced("popcount_correct")])
    res = run_agent(load_spec("popcount"), llm, cfg, store, max_rounds=6)

    assert [r.status for r in res.rounds] == ["assemble_error", "test_failed", "passed", "passed", "passed"]
    # Stopped by patience: two rounds with no gain after the best (round 3).
    assert res.best_round == 3 and res.outcome == "faster" and res.best_speedup > 1
    assert res.best_path.read_text() == (FIXTURES / "popcount_correct.s").read_text()

    # Each failure was fed back to the model.
    assert "C source" in llm.sent[0] and "clang -O3 output" in llm.sent[0]
    assert "failed to build" in llm.sent[1] and "error" in llm.sent[1]
    assert "expected 32, got 16" in llm.sent[2]
    assert "x as fast as clang -O3" in llm.sent[3]

    run = store.run(res.run_id)
    assert run["outcome"] == "faster" and run["rounds_used"] == 5 and run["best_asm"]
    rows = store.attempts(res.run_id)
    assert len(rows) == 5 and rows[2]["speedup"] > 1 and rows[2]["fuzz_checked"] == 1000


def test_single_shot_failure_is_clear(env):
    cfg, store = env
    res = run_agent(load_spec("max_array"), FakeLLM([fenced("max_array_wrong")]), cfg, store, max_rounds=1)
    assert len(res.rounds) == 1 and res.rounds[0].status == "fuzz_failed"
    assert res.outcome == "no_verified" and res.best_path is None
    assert store.run(res.run_id)["outcome"] == "no_verified"


def test_reply_without_assembly_asks_again(env):
    cfg, store = env
    llm = FakeLLM(["I think the loop could be vectorized.", fenced("popcount_correct")])
    res = run_agent(load_spec("popcount"), llm, cfg, store, max_rounds=2)
    assert [r.status for r in res.rounds] == ["no_assembly", "passed"]
    assert "```asm" in llm.sent[1]


def test_system_calls_are_rejected_before_running(env):
    cfg, store = env
    evil = "```asm\n.globl _popcount\n.p2align 2\n_popcount:\n  mov x16, #1\n  svc #0x80\n  ret\n```"
    res = run_agent(load_spec("popcount"), FakeLLM([evil]), cfg, store, max_rounds=1)
    assert res.rounds[0].status == "rejected" and "svc" in res.rounds[0].message


def test_external_calls_are_rejected(env):
    cfg, store = env
    calls_libc = ("```asm\n.globl _popcount\n.p2align 2\n_popcount:\n  stp x29, x30, [sp, #-16]!\n"
                  "  bl _abort\n  ldp x29, x30, [sp], #16\n  ret\n```")
    res = run_agent(load_spec("popcount"), FakeLLM([calls_libc]), cfg, store, max_rounds=1)
    assert res.rounds[0].status in ("rejected", "assemble_error")
    assert "_abort" in res.rounds[0].message


def test_proof_failure_is_fed_back_and_verdicts_are_logged(env):
    cfg, store = env
    llm = FakeLLM([fenced("popcount_abi_bug"), fenced("popcount_correct")])
    res = run_agent(load_spec("popcount"), llm, cfg, store, max_rounds=2)

    assert [r.status for r in res.rounds] == ["smt_failed", "passed"]
    assert "Z3 proof" in llm.sent[1] and "upper 32 bits" in llm.sent[1]
    assert res.rounds[1].verdict == "proved" and res.best_round == 2
    rows = store.attempts(res.run_id)
    assert [(r["verdict"], r["smt_verdict"]) for r in rows] == [("failed", "failed"), ("proved", "proved")]


def test_a_timing_failure_is_a_round_not_a_crashed_run(env, monkeypatch):
    import subprocess

    import armtune.agent as agent

    real = agent.compare_to_baseline
    calls = []

    def flaky(spec, dylib, cfg):
        calls.append(1)
        if len(calls) == 1:
            raise subprocess.TimeoutExpired(["timing"], 12)
        return real(spec, dylib, cfg)

    monkeypatch.setattr(agent, "compare_to_baseline", flaky)
    cfg, store = env
    llm = FakeLLM([fenced("popcount_correct"), fenced("popcount_correct")])
    res = run_agent(load_spec("popcount"), llm, cfg, store, max_rounds=2)

    assert [r.status for r in res.rounds] == ["timing_failed", "passed"]
    assert res.rounds[0].verdict == "proved" and "too slow" in llm.sent[1]
    assert res.best_round == 2 and store.run(res.run_id)["outcome"] == "faster"


class QuotaAfter(FakeLLM):
    """Answers `ok` times, then fails the way an exhausted API quota does."""

    def __init__(self, replies, ok):
        super().__init__(replies)
        self.ok = ok

    def send(self, text):
        if len(self.sent) >= self.ok:
            raise RuntimeError("429 RESOURCE_EXHAUSTED")
        return super().send(text)


def test_an_api_error_after_a_verified_round_keeps_the_result(env):
    cfg, store = env
    res = run_agent(load_spec("popcount"), QuotaAfter([fenced("popcount_correct")] * 3, ok=1), cfg, store,
                    max_rounds=3)

    assert len(res.rounds) == 1 and res.best_round == 1 and res.best_path.exists()
    assert "RESOURCE_EXHAUSTED" in res.stopped_by
    row = store.run(res.run_id)
    assert row["outcome"] == "faster" and "RESOURCE_EXHAUSTED" in row["error"]


def test_an_api_error_before_any_verified_round_still_fails_the_run(env):
    cfg, store = env
    with pytest.raises(RuntimeError, match="RESOURCE_EXHAUSTED"):
        run_agent(load_spec("popcount"), QuotaAfter([fenced("popcount_wrong")] * 3, ok=1), cfg, store,
                  max_rounds=3)
