import shutil
from pathlib import Path

import pytest

from armtune.llm import FakeLLM
from armtune.project import extract, optimize, resolve, scan
from armtune.build import build_dylib
from armtune.runner import OriginalFailed, reference_function
from armtune.spec import Arg, FunctionSpec, load_config
from armtune.store import Store

FIXTURES = Path(__file__).parent / "fixtures"
CFG = load_config().model_copy(update={"fuzz_count": 500, "timeout_seconds": 5, "timing_runs": 1,
                                       "timing_max_seconds": 0.05})


@pytest.fixture
def project(tmp_path):
    dst = tmp_path / "sample_project"
    shutil.copytree(FIXTURES / "sample_project", dst)
    return dst


def status(found):
    return {f.name: "ready" if f.ready else "ranges" if f.ub else f"skip: {f.reason}" for f in found}


def test_scan_sorts_functions_and_says_why(project):
    s = status(scan(project, CFG))
    assert {k for k, v in s.items() if v == "ready"} == {"count_bits", "rotl7_low", "max_of"}
    assert s["add_three"] == "ranges"  # a + b + c overflows for large inputs
    assert "static" in s["helper"] and "global variable counter" in s["uses_global"]
    assert "calls another function" in s["calls_helper"] and "double" in s["scale"]
    assert "short" in s["narrow"] and "write through" in s["clear"] and "static state" in s["remember"]


def test_specs_types_and_tests_come_from_the_code(project):
    found = {f.name: f for f in scan(project, CFG)}
    rot = found["rotl7_low"].spec  # u32 is a typedef in include/util.h
    assert rot.returns == "uint32" and rot.args[0].type == "uint32" and len(rot.tests) == 8
    mx = found["max_of"].spec
    assert [a.type for a in mx.args] == ["int32_array", "int32"] and mx.args[0].length_arg == "n"
    assert found["count_bits"].spec.category == "loops"
    assert (project / ".armtune" / "specs" / "count_bits.yaml").read_text().startswith("# Generated")


def test_undefined_behaviour_names_the_input_and_narrowed_ranges_are_kept(project):
    ub = next(f for f in scan(project, CFG) if f.name == "add_three")
    assert "-2147483648" in ub.ub and "add_three.yaml" in ub.ub
    y = project / ".armtune" / "specs" / "add_three.yaml"
    y.write_text(y.read_text().replace("range:\n  - -2147483648\n  - 2147483647", "range: [-100000000, 100000000]"))
    again = next(f for f in scan(project, CFG) if f.name == "add_three")
    assert again.ready and all(a.range == (-100000000, 100000000) for a in again.spec.args)


def test_typedefs_resolve_to_canonical_types():
    tds = {"u32": "uint32_t", "uint32_t": "unsigned int", "cint": "const int"}
    assert resolve("u32", tds) == "unsigned int"
    assert resolve("const u32 *", tds) == "const unsigned int *"
    assert resolve("cint *", tds) == "const int *"
    assert resolve("long", tds) == "long"


def test_extracted_function_brings_its_includes_and_defines(project):
    f = next(f for f in scan(project, CFG) if f.name == "rotl7_low")
    src = extract(f)
    assert '#include "' + str((project / "include" / "util.h").resolve()) + '"' in src
    assert "#define LOW_MASK 0xffu" in src and src.rstrip().endswith("& ~LOW_MASK; }")


def test_extracted_function_brings_file_level_typedefs(tmp_path):
    (tmp_path / "varint.c").write_text(
        "#include <stdint.h>\ntypedef uint64_t u64;\n\n"
        "int varint_len(u64 v) {\n    int i;\n    for (i = 1; (v >>= 7) != 0; i++) {\n    }\n    return i;\n}\n")
    f = next(f for f in scan(tmp_path, CFG) if f.name == "varint_len")
    assert f.ready, f.reason
    assert "typedef uint64_t u64;" in extract(f)


def test_optimize_proposes_only_proved_faster_code(project, tmp_path, monkeypatch):
    monkeypatch.setattr("armtune.agent.BEST_DIR", tmp_path / "best")
    neon = (FIXTURES / "popcount_correct.s").read_text().replace("_popcount", "_count_bits")
    store = Store(tmp_path / "t.db")
    # NEON popcount under count_bits' name: faster than clang's loop, and provable.
    llm = FakeLLM([f"```asm\n{neon}```"])
    found, proposals = optimize(project / "bits.c", CFG, llm, store, functions=["count_bits"], rounds=1,
                                log=lambda s: None)
    p = next(p for p in proposals if p.found.name == "count_bits")
    assert p.verdict == "proved" and p.speedup > 1 and p.asm_path.exists()
    patch = p.patch_path.read_text()
    assert "+#if !(defined(__APPLE__) && defined(__aarch64__) && defined(ARMTUNE_ASM))" in patch
    assert "+#endif" in patch and "uint32_t count_bits(uint32_t x) {" in patch
    report = (project / ".armtune" / "report.md").read_text()
    assert "proposed: " in report and "count_bits" in report and "inlines" in report
    # The project's own files are never changed.
    assert (project / "bits.c").read_text() == (FIXTURES / "sample_project" / "bits.c").read_text()
    run = store.run(p.run_id)
    assert run["experiment"].startswith("optimize:")
    assert store.tests_passed_attempts() == []  # project runs stay out of benchmark rechecks
    store.close()


def test_correct_but_not_faster_is_not_proposed(project, tmp_path, monkeypatch):
    monkeypatch.setattr("armtune.agent.BEST_DIR", tmp_path / "best")
    store = Store(tmp_path / "t.db")
    scan(project / "bits.c", CFG)
    from armtune.build import compile_to_asm

    src = project / ".armtune" / "src" / "rotl7_low.c"
    clang_o3 = compile_to_asm(src, "O3", tmp_path / "rot.O3.s").read_text()
    llm = FakeLLM([f"```asm\n{clang_o3}```"])
    _, proposals = optimize(project / "bits.c", CFG, llm, store, functions=["rotl7_low"], rounds=1,
                            log=lambda s: None)
    p = proposals[0]
    assert p.asm_path is None and p.outcome in ("verified_not_faster", "faster")
    if p.outcome == "faster":  # timing noise on a near-tie: still never proposed unless proved
        assert p.verdict == "proved"
    store.close()


def test_someone_elses_original_runs_out_of_process(tmp_path):
    src = tmp_path / "spin.c"
    src.write_text("#include <stdint.h>\nint32_t spin(int32_t x) { while (x == 7) {} return x; }\n")
    spec = FunctionSpec(name="spin", category="loops", returns="int32", tests=[], source=str(src),
                        args=[Arg(name="x", type="int32")])
    ref = reference_function(build_dylib(src), spec, timeout=1)
    assert ref.many([{"x": 1}, {"x": 2}]) == [1, 2]
    with pytest.raises(OriginalFailed, match="did not finish"):
        ref(x=7)
