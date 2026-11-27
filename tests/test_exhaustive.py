"""Exhaustive checking: every input in range, original vs candidate, in a locked-down child process."""

from __future__ import annotations

from pathlib import Path

import pytest

from armtune.build import _run, build_dylib
from armtune.spec import Arg, FunctionSpec, load_spec
from armtune.verify import reference_dylib
from armtune.verify.exhaustive import (
    NotEligible,
    _run_pass,
    count_inputs,
    exhaustive_check,
    has_writable_data,
)

ORIGINAL = "#include <stdint.h>\nint32_t twice(int32_t x) { return 2 * x; }\n"


def _spec(tmp_path: Path, original: str = ORIGINAL, name: str = "twice",
          args: list[Arg] | None = None) -> FunctionSpec:
    src = tmp_path / f"{name}_original.c"
    src.write_text(original)
    args = args or [Arg(name="x", type="int32", range=(-1000, 1000))]
    return FunctionSpec(name=name, category="arithmetic", returns="int32", args=args, tests=[], source=str(src))


def _lib(tmp_path: Path, code: str, stem: str) -> Path:
    c = tmp_path / f"{stem}.c"
    c.write_text("#include <stdint.h>\n" + code)
    return build_dylib(c, out=tmp_path / f"{stem}.dylib")


def _check(tmp_path, spec, code, stem, timeout=60):
    return exhaustive_check(spec, reference_dylib(spec), _lib(tmp_path, code, stem), timeout=timeout)


def test_a_correct_stateless_candidate_is_proved(tmp_path):
    spec = _spec(tmp_path)
    r = _check(tmp_path, spec, "int32_t twice(int32_t x) { return x + x; }", "good")
    assert r.passed and not r.stateful
    assert r.checked == r.total == 2001


def test_a_single_wrong_input_is_found(tmp_path):
    spec = _spec(tmp_path)
    r = _check(tmp_path, spec, "int32_t twice(int32_t x) { return x + x + (x == -777); }", "bad")
    assert not r.passed
    assert r.counterexample.args == {"x": -777}
    assert (r.counterexample.expected, r.counterexample.got) == (-1554, -1553)


def test_the_range_bounds_are_both_checked(tmp_path):
    spec = _spec(tmp_path)
    for stem, x in (("lo", -1000), ("hi", 1000)):
        r = _check(tmp_path, spec, f"int32_t twice(int32_t x) {{ return x + x + (x == {x}); }}", stem)
        assert r.counterexample.args == {"x": x}


def test_two_arguments_are_enumerated_together(tmp_path):
    args = [Arg(name="a", type="int32", range=(-5, 5)), Arg(name="b", type="uint32", range=(0, 7))]
    spec = _spec(tmp_path, "#include <stdint.h>\nint32_t f(int32_t a, uint32_t b) { return a * (int32_t)b; }\n",
                 "f", args)
    assert count_inputs(spec) == 11 * 8
    good = _check(tmp_path, spec, "int32_t f(int32_t a, uint32_t b) { return (int32_t)b * a; }", "f_good")
    assert good.passed and good.checked == 88
    bad = _check(tmp_path, spec, "int32_t f(int32_t a, uint32_t b) { return a * (int32_t)b + (a == 3 && b == 6); }",
                 "f_bad")
    assert bad.counterexample.args == {"a": 3, "b": 6}


def test_full_32_bit_bounds_decode_correctly(tmp_path):
    # The driver adds an offset to lo's 64-bit pattern; check the extremes of each type.
    for t, lo, hi in (("int32", -(2**31), -(2**31) + 3), ("uint32", 2**32 - 4, 2**32 - 1),
                      ("int64", 2**63 - 4, 2**63 - 1), ("uint64", 2**64 - 4, 2**64 - 1)):
        ct = {"int32": "int32_t", "uint32": "uint32_t", "int64": "int64_t", "uint64": "uint64_t"}[t]
        orig = f"#include <stdint.h>\nint32_t g({ct} x) {{ return (int32_t)(x & 7); }}\n"
        spec = _spec(tmp_path, orig, "g", [Arg(name="x", type=t, range=(lo, hi))])
        stem = f"g_{t}"
        r = _check(tmp_path, spec, f"int32_t g({ct} x) {{ return (int32_t)(x & 7) + (x == ({ct}){hi}u{'ll' if '64' in t else ''}); }}",
                   stem)
        assert r.counterexample.args == {"x": hi}, t


def test_a_crash_is_a_failure(tmp_path):
    spec = _spec(tmp_path)
    r = _check(tmp_path, spec,
               "int32_t twice(int32_t x) { if (x == 500) { volatile int32_t *p = 0; return *p; } return 2 * x; }",
               "crash")
    assert not r.passed and r.counterexample is None
    assert "signal" in r.message


def test_a_hang_is_stopped_by_the_timeout(tmp_path):
    spec = _spec(tmp_path)
    r = _check(tmp_path, spec,
               "int32_t twice(int32_t x) { volatile int y = 1; if (x == 9) while (y) {} return 2 * x; }",
               "hang", timeout=2)
    assert not r.passed and "within 2s" in r.message


TABLE = """
static int32_t table[2001];
static int ready;
int32_t twice(int32_t x) {
    if (!ready) { for (int i = 0; i < 2001; i++) table[i] = 2 * (i - 1000); ready = 1; }
    return table[x + 1000];
}
"""


def test_a_lazily_built_table_is_checked_both_ways(tmp_path):
    spec = _spec(tmp_path)
    r = _check(tmp_path, spec, TABLE, "table")
    assert r.passed and r.stateful
    assert "descending" in r.message


def test_state_that_keeps_changing_is_refused(tmp_path):
    # Right on every input, but it counts its calls: its answers could depend on history.
    spec = _spec(tmp_path)
    r = _check(tmp_path, spec, "static int64_t calls;\nint32_t twice(int32_t x) { calls++; return 2 * x; }", "count")
    assert not r.passed and r.stateful
    assert "call order" in r.message


def test_state_that_depends_on_the_first_input_is_refused(tmp_path):
    spec = _spec(tmp_path)
    code = "static int32_t first = 12345;\nint32_t twice(int32_t x) { if (first == 12345) first = x; return 2 * x; }"
    r = _check(tmp_path, spec, code, "first")
    assert not r.passed and "call order" in r.message


def test_writable_data_is_detected(tmp_path):
    assert has_writable_data(_lib(tmp_path, TABLE, "t"))
    assert not has_writable_data(_lib(tmp_path, "static const int32_t k[3] = {1, 2, 3};\n"
                                      "int32_t twice(int32_t x) { return k[x & 1] * x; }", "c"))


def test_arrays_and_huge_spaces_are_not_eligible(tmp_path):
    with pytest.raises(NotEligible):
        exhaustive_check(load_spec("sum_array"), Path("x"), Path("y"))
    with pytest.raises(NotEligible):
        exhaustive_check(load_spec("gcd"), Path("x"), Path("y"))  # two full 32-bit args


def test_the_child_cannot_write_files_and_gets_no_environment(tmp_path):
    # Stand-in for the driver: reports what a candidate in the child could do.
    probe = tmp_path / "probe.c"
    probe.write_text(r"""
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
extern char **environ;
int main(int argc, char **argv) {
    signal(SIGXFSZ, SIG_IGN);
    FILE *f = fopen(argv[1], "w");
    size_t wrote = f ? fwrite("secret", 1, 6, f) : 0;
    if (f) fflush(f), wrote = ferror(f) ? 0 : wrote, fclose(f);
    int nenv = 0;
    while (environ[nenv]) nenv++;
    if (wrote == 0 && nenv == 0) printf("OK 1\n");
    else printf("WROTE %zu ENV %d\n", wrote, nenv);
    return 0;
}
""")
    exe = tmp_path / "probe"
    _run(["clang", "-O1", "-o", str(exe), str(probe)])
    target = tmp_path / "written.txt"
    p = _run_pass(exe, target, Path("unused"), "up", timeout=20)
    assert p.ok, p
    assert not target.exists() or target.read_bytes() == b""


def test_real_benchmark_collatz_with_its_lookup_table(tmp_path):
    # The best C-mode collatz_steps builds a table on the first call: 1,000,000 inputs, both orders.
    spec = load_spec("collatz_steps")
    best = Path(__file__).parent.parent / "results" / "claude_c" / "best" / "collatz_steps.c"
    if not best.exists():
        pytest.skip("no C-mode result for collatz_steps")
    lib = build_dylib(best, out=tmp_path / "collatz_best.dylib", flags=("-O3",))
    r = exhaustive_check(spec, reference_dylib(spec), lib, timeout=600)
    assert r.passed and r.stateful and r.checked == 1_000_000
