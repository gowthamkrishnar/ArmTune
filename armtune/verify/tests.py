"""Fixed unit tests from the spec, original vs candidate."""

from __future__ import annotations

from pathlib import Path

from armtune.runner import reference_function, run_isolated
from armtune.spec import FunctionSpec
from armtune.verify import CheckResult, Counterexample


class SpecError(Exception):
    """The original C disagrees with its own spec's expected value."""


def run_fixed_tests(spec: FunctionSpec, reference: Path, candidate: Path, timeout: float) -> CheckResult:
    inputs = [t.args for t in spec.tests]
    ref = reference_function(reference, spec, timeout)
    for t, got in zip(spec.tests, ref.many(inputs)):
        if got != t.expected:
            raise SpecError(f"{spec.name}{t.args}: spec expects {t.expected}, original returns {got}")
    return compare(spec, inputs, [t.expected for t in spec.tests], candidate, timeout)


def compare(spec: FunctionSpec, inputs: list[dict], expected: list[int], candidate: Path,
            timeout: float) -> CheckResult:
    """Run the candidate in a child process and return the first disagreement."""
    run = run_isolated(candidate, spec, inputs, timeout)
    for i, (want, got) in enumerate(zip(expected, run.outputs)):
        if want != got:
            return CheckResult(False, i + 1, Counterexample(spec.name, inputs[i], want, got))
    if not run.ok:
        i = len(run.outputs)
        return CheckResult(False, i + 1,
                           Counterexample(spec.name, inputs[i], expected[i], None, run.error, run.detail))
    return CheckResult(True, len(inputs))
