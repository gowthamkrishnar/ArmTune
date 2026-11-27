"""C target: the model writes C, clang -O3 compiles it, and the compiled assembly is verified."""

from pathlib import Path

import pytest

from armtune.agent import run_agent
from armtune.build import lint_c_candidate
from armtune.llm import SYSTEM_PROMPT_C, FakeLLM, extract_c, initial_prompt
from armtune.spec import load_config, load_spec
from armtune.store import Store
from armtune.verify import verify_c

POPCOUNT_C = "#include <stdint.h>\n\nint32_t popcount(uint32_t x) {\n    return __builtin_popcount(x);\n}\n"
POPCOUNT_WRONG_C = "#include <stdint.h>\n\nint32_t popcount(uint32_t x) {\n    return __builtin_popcount(x & 0xffff);\n}\n"


@pytest.fixture(scope="module")
def cfg():
    return load_config().model_copy(update={"timeout_seconds": 5, "fuzz_count": 1000, "smt_timeout_seconds": 30})


def write(tmp_path: Path, text: str, name: str = "cand.c") -> Path:
    p = tmp_path / name
    p.write_text(text)
    return p


# --- lint

def test_plain_c_with_standard_headers_and_intrinsics_is_allowed():
    ok = ("#include <stdint.h>\n#include <arm_neon.h>\n#define N 4\n#if N > 2\n"
          "static const uint32_t T[N] = {1, 2, 3, 4};\n#endif\n"
          "uint32_t f(uint32_t x) { return T[x & 3] + __builtin_clz(x | 1); }\n")
    assert lint_c_candidate(ok) is None


@pytest.mark.parametrize("bad, why", [
    ('#include "/Users/me/project/.env"\n', "#include"),
    ("#include <stdio.h>\n", "#include"),
    ("  #  include <../../etc/passwd>\n", "#include"),
    ("%:include <stdint.h.evil>\n", "#include"),
    ("#import <stdint.h>\n", "#import"),
    ("#embed </etc/hosts>\n", "#embed"),
    ("#pragma clang optimize off\n", "#pragma"),
    ('_Pragma("clang optimize off")\n', "_Pragma"),
    ('int f(void) { __asm__("svc #0x80"); return 0; }\n', "__asm__"),
    ('int f(void) { asm("nop"); return 0; }\n', "asm"),
    ("#if __has_include(</secret>)\n#endif\n", "__has_include"),
    ("#line 1 \"x\"\n", "#line"),
])
def test_unsafe_or_unfair_c_is_rejected(bad, why):
    reason = lint_c_candidate(bad)
    assert reason is not None and why in reason


# --- verify_c

def test_correct_c_rewrite_is_compiled_at_O3_verified_and_proved(tmp_path, cfg):
    r, asm = verify_c(load_spec("popcount"), write(tmp_path, POPCOUNT_C), cfg)
    assert r.passed, r.message
    assert r.verdict == "proved"
    assert asm is not None and asm.suffix == ".s" and "_popcount:" in asm.read_text()


def test_wrong_c_rewrite_fails_with_a_counterexample(tmp_path, cfg):
    r, _ = verify_c(load_spec("popcount"), write(tmp_path, POPCOUNT_WRONG_C), cfg)
    assert not r.passed and r.status in ("test_failed", "fuzz_failed") and r.counterexample is not None


def test_compile_error_is_reported(tmp_path, cfg):
    r, asm = verify_c(load_spec("popcount"), write(tmp_path, "int32_t popcount(uint32_t x) { return x +; }\n"), cfg)
    assert r.status == "compile_error" and "error" in r.message and asm is None


def test_rejected_before_compiling(tmp_path, cfg):
    r, asm = verify_c(load_spec("popcount"), write(tmp_path, '#include "secret.h"\n'), cfg)
    assert r.status == "rejected" and asm is None


def test_library_calls_are_rejected_after_linking(tmp_path, cfg):
    src = ("#include <stdint.h>\nint abs(int);\n"
           "int32_t popcount(uint32_t x) { return abs((int)__builtin_popcount(x)); }\n")
    r, _ = verify_c(load_spec("popcount"), write(tmp_path, src), cfg)
    # clang may fold abs() of a non-negative value away; if it calls it, the symbol check rejects it.
    assert r.passed or (r.status == "rejected" and "external symbols" in r.message)


# --- prompts

def test_c_prompts():
    p = initial_prompt(load_spec("popcount"), "_popcount:\n\tret\n", target="c")
    assert "in C" in p and "clang -O3 output" in p
    assert "Return only the assembly" in initial_prompt(load_spec("popcount"), "")
    for needle in ("```c", "<arm_neon.h>", "undefined behaviour", "algorithm"):
        assert needle in SYSTEM_PROMPT_C


def test_extract_c_prefers_last_c_block():
    text = "First:\n```c\nint a;\n```\nBetter:\n```c\nint b;\n```\n"
    assert extract_c(text) == "int b;\n"
    assert extract_c("```\nint c;\n```") == "int c;\n"
    assert extract_c("no code here") is None


# --- agent loop

def test_agent_in_c_mode_feeds_back_and_keeps_the_best_c(tmp_path, monkeypatch):
    monkeypatch.setattr("armtune.agent.BEST_DIR", tmp_path / "best")
    cfg = load_config().model_copy(update={
        "target": "c", "fuzz_count": 500, "timing_runs": 1, "timing_max_seconds": 0.1, "timeout_seconds": 5,
        "smt": False})
    store = Store(tmp_path / "t.db")
    fenced = lambda src: f"```c\n{src}```\n"  # noqa: E731
    llm = FakeLLM(["no code, sorry", fenced("int32_t popcount(uint32_t x) { return x +; }\n"),
                   fenced(POPCOUNT_WRONG_C), fenced(POPCOUNT_C)])
    res = run_agent(load_spec("popcount"), llm, cfg, store, max_rounds=4)
    store.close()

    assert [r.status for r in res.rounds] == ["no_assembly", "compile_error", "test_failed", "passed"]
    assert llm.system == SYSTEM_PROMPT_C and "in C" in llm.sent[0]
    assert "```c" in llm.sent[1]
    assert "failed to compile" in llm.sent[2] and "complete corrected C file" in llm.sent[2]
    assert "complete C file" in llm.sent[3]
    assert res.best_round == 4 and res.best_path.suffix == ".c" and res.best_path.read_text() == POPCOUNT_C
