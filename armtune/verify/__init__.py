"""Correctness checks: fixed tests, fuzzing, SMT.

`verify` is the single entry point: a candidate counts as correct only if it
assembles, passes the spec's fixed tests and matches the original C on every
fuzzed input. Then Z3 tries to prove it equal for every input in range, which
gives the verdict: proved, tested-only (no proof either way), or failed.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Literal

from armtune.build import BuildError, build_dylib, check_linked_symbols, compile_to_asm, lint_c_candidate, lint_candidate
from armtune.spec import Config, FunctionSpec

if TYPE_CHECKING:
    from armtune.verify.smt import SmtResult

Status = Literal["passed", "rejected", "compile_error", "assemble_error", "test_failed", "fuzz_failed", "smt_failed"]
Verdict = Literal["proved", "tested-only", "failed"]


@dataclass
class Counterexample:
    function: str
    args: dict
    expected: int
    got: int | None  # None when the candidate crashed or hung
    kind: Literal["mismatch", "crash", "timeout"] = "mismatch"
    detail: str = ""

    def __str__(self) -> str:
        call = f"{self.function}({', '.join(f'{k}={_fmt(v)}' for k, v in self.args.items())})"
        if self.kind == "mismatch":
            return f"{call}: expected {self.expected}, got {self.got}"
        what = "crashed" if self.kind == "crash" else "timed out"
        return f"{call}: expected {self.expected}, but the candidate {what} ({self.detail})"


def _fmt(v: int | list[int]) -> str:
    if isinstance(v, list) and len(v) > 16:
        return f"[{', '.join(map(str, v[:16]))}, ... ({len(v)} elements)]"
    return str(v)


@dataclass
class CheckResult:
    passed: bool
    checked: int
    counterexample: Counterexample | None = None


@dataclass
class VerifyResult:
    status: Status
    message: str = ""
    counterexample: Counterexample | None = None
    tests_checked: int = 0
    fuzz_checked: int = 0
    candidate_dylib: Path | None = None
    smt: SmtResult | None = None

    @property
    def passed(self) -> bool:
        return self.status == "passed"

    @property
    def verdict(self) -> Verdict:
        if not self.passed:
            return "failed"
        return "proved" if self.smt is not None and self.smt.verdict == "proved" else "tested-only"


def reference_dylib(spec: FunctionSpec, clang: str = "clang") -> Path:
    """The original C function, compiled as written (-O0): the ground truth."""
    return build_dylib(spec.c_source(), clang=clang)


def verify_c(spec: FunctionSpec, candidate_c: Path, cfg: Config) -> tuple[VerifyResult, Path | None]:
    """A C rewrite: lint it, compile it with clang -O3 (as the baseline is), then `verify`
    the assembly clang produced, so tests, fuzzing and Z3 judge exactly the code that runs.

    Returns the result and the compiled assembly (None if it did not get that far).
    """
    if reason := lint_c_candidate(candidate_c.read_text()):
        return VerifyResult("rejected", reason), None
    asm = candidate_c.with_suffix(".O3.s")
    try:
        compile_to_asm(candidate_c, "O3", asm, cfg.clang, timeout=cfg.timeout_seconds * 3)
    except BuildError as e:
        return VerifyResult("compile_error", e.stderr.strip()), None
    return verify(spec, asm, cfg), asm


def verify(spec: FunctionSpec, candidate_asm: Path, cfg: Config) -> VerifyResult:
    from armtune.runner import reference_function
    from armtune.verify.fuzz import fuzz_check
    from armtune.verify.smt import SmtResult, smt_check
    from armtune.verify.tests import compare, run_fixed_tests

    if reason := lint_candidate(candidate_asm.read_text()):
        return VerifyResult("rejected", reason)
    try:
        cand = build_dylib(candidate_asm, clang=cfg.clang)
    except BuildError as e:
        return VerifyResult("assemble_error", e.stderr.strip())
    if reason := check_linked_symbols(cand, spec.name):
        return VerifyResult("rejected", reason, candidate_dylib=cand)
    ref = reference_dylib(spec, cfg.clang)

    tests = run_fixed_tests(spec, ref, cand, cfg.timeout_seconds)
    if not tests.passed:
        return VerifyResult("test_failed", str(tests.counterexample), tests.counterexample,
                            tests.checked, candidate_dylib=cand)
    fuzz = fuzz_check(spec, ref, cand, cfg.fuzz_count, cfg.fuzz_seed, cfg.timeout_seconds)
    if not fuzz.passed:
        return VerifyResult("fuzz_failed", str(fuzz.counterexample), fuzz.counterexample,
                            tests.checked, fuzz.checked, cand)
    tested = f"{tests.checked} tests and {fuzz.checked} fuzzed inputs match"
    if not cfg.smt:
        return VerifyResult("passed", tested, None, tests.checked, fuzz.checked, cand)

    smt = smt_check(spec, candidate_asm, cfg.smt_timeout_seconds, cfg.clang)
    if smt.verdict == "failed" and smt.kind == "mismatch":
        # Z3 reasons about a model of the code; only the CPU decides that it is wrong.
        expected = reference_function(ref, spec, cfg.timeout_seconds)(**smt.args)
        run = compare(spec, [smt.args], [expected], cand, cfg.timeout_seconds)
        if not run.passed:
            return VerifyResult("smt_failed", f"{run.counterexample} (input found by Z3)", run.counterexample,
                                tests.checked, fuzz.checked, cand, smt)
        smt = SmtResult("unknown", f"Z3's counterexample {smt.args} did not reproduce on the CPU "
                                   "(a gap in the lifter)", paths=smt.paths, seconds=smt.seconds)
    elif smt.verdict == "failed":  # ABI violations: invisible to the harness, so no CPU check
        return VerifyResult("smt_failed", smt.reason, None, tests.checked, fuzz.checked, cand, smt)
    note = "; proved equal by Z3" if smt.verdict == "proved" else f"; not proved ({smt.reason})"
    return VerifyResult("passed", tested + note, None, tests.checked, fuzz.checked, cand, smt)
