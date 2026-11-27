import random
import subprocess
from pathlib import Path

import pytest

from armtune.bench import baseline_dylib
from armtune.build import BASELINE_DIR, build_dylib
from armtune.runner import load_function, run_isolated
from armtune.spec import Arg, FunctionSpec, load_all_specs, load_config, load_spec
from armtune.verify.fuzz import generate_inputs
from armtune.verify.smt import Unsupported, evaluate, parse, prove, reference_asm, smt_check

FIXTURES = Path(__file__).parent / "fixtures"
SCALAR = [s for s in load_all_specs() if all(a.type != "int32_array" for a in s.args)]


def asm(name: str) -> str:
    return (FIXTURES / f"{name}.s").read_text()


def baseline(name: str, opt: str) -> str:
    return (BASELINE_DIR / f"{name}.{opt}.s").read_text()


# --- parsing

def test_parse_tabs_labels_comments_and_apple_suffixes():
    p = parse("_f:\t\t; entry\n\tcnt.8b\tv0, v0\n\tmov.s\tw0, v0[1]\n1:\tb.ne\t1b // loop\n\tret\n")
    assert [i.op for i in p.instrs] == ["cnt", "mov", "b.ne", "ret"]
    assert p.instrs[0].ops == ["v0.8b", "v0.8b"]
    assert p.instrs[1].ops == ["w0", "v0.s[1]"]
    assert p.labels["_f"] == 0 and p.target("1b", 2) == 2


def test_numeric_labels_resolve_forward_and_back():
    p = parse("_f:\n1:\tnop\n\tb 1f\n1:\tnop\n\tb 1b\n")
    assert p.target("1f", 1) == 2 and p.target("1b", 3) == 2 and p.target("1b", 1) == 0


def test_data_the_cpu_would_execute_is_never_skipped():
    """0xd65f03c0 is `ret`: modelling it as data would reason about code the CPU never runs."""
    r = prove(load_spec("popcount"), baseline("popcount", "O0"), "_popcount:\n\t.word 0xd65f03c0\n")
    assert r.verdict == "unknown" and "data inside the code" in r.reason
    fall = "_popcount:\n\tmov w0, #0\nLt:\n\t.long 0xd65f03c0\n"
    r = prove(load_spec("popcount"), baseline("popcount", "O0"), fall)
    assert r.verdict == "unknown" and "data inside the code" in r.reason


def test_constant_data_is_parsed_into_isolated_regions():
    p = parse("\t.section __TEXT,__literal16,16byte_literals\n\t.p2align 4\nlCPI0_0:\n\t.long 1, -1\n"
              "\t.short 2\nlCPI0_1:\n\t.quad 0x0102030405060708\n\t.section __TEXT,__text,regular\n"
              "_f:\n\tret\nLtab:\n\t.byte 9\n")
    a, b, t = p.data["lCPI0_0"], p.data["lCPI0_1"], p.data["Ltab"]
    assert len({a, b, t}) == 3 and a % 4096 == 0 and abs(b - a) >= 2**32
    assert [p.rodata[a + k] for k in range(10)] == [1, 0, 0, 0, 255, 255, 255, 255, 2, 0]
    assert [p.rodata[b + k] for k in range(8)] == [8, 7, 6, 5, 4, 3, 2, 1] and p.rodata[t] == 9
    assert [i.op for i in p.instrs] == ["ret", "<data>"] and p.labels["_f"] == 0


@pytest.mark.parametrize("bad, why", [("\t.long _f - 4\n", "not a plain number"), ("\t.byte 300\n", "does not fit"),
                                      ("\t.section __TEXT,__const\n\tret\n", "instruction in a data section")])
def test_data_that_is_not_plain_constants_is_not_modelled(bad, why):
    with pytest.raises(Unsupported, match=why):
        parse(f"\t.section __TEXT,__const\nLd:\n{bad}")


def test_a_lookup_table_proof_and_a_wrong_table_entry():
    spec = load_spec("count_digits")
    r = prove(spec, baseline("count_digits", "O0"), asm("count_digits_table"))
    assert r.verdict == "proved", r.reason
    r = prove(spec, baseline("count_digits", "O0"), asm("count_digits_wrong_table"))
    assert r.verdict == "failed" and r.kind == "mismatch"
    assert r.args["n"] in (1000, 1001)  # 1000 | 1 = 1001 < 1002, so both count as 3 digits



def test_a_string_table_proof_and_a_wrong_entry():
    """clang emits a byte table whose last byte is 0 as `.asciz "\\000..."` (char_class)."""
    spec = load_spec("char_class")
    r = prove(spec, baseline("char_class", "O0"), asm("char_class_table"))
    assert r.verdict == "proved", r.reason
    r = prove(spec, baseline("char_class", "O0"), asm("char_class_wrong_table"))
    assert r.verdict == "failed" and r.kind == "mismatch"
    assert r.args["c"] == 9  # the wrong table gives '\t' class 3 instead of 4


STRINGS = ('\t.section __TEXT,__const\nLs:\n'
           '\t.ascii "a\\tb\\\\\\"\\x7f;//\\n\\r\\b\\f", "\\101\\0\\377\\18"\n'
           '\t.asciz "xy" ; a comment\n\t.string "z", ""\n\t.byte 7\n')


def test_string_bytes_match_the_assembler(tmp_path):
    """Every escape the lifter accepts decodes to the bytes Apple clang actually assembles."""
    src = tmp_path / "s.s"
    src.write_text(STRINGS)
    obj = tmp_path / "s.o"
    cfg = load_config()
    subprocess.run([cfg.clang, "-c", str(src), "-o", str(obj)], check=True, timeout=60)
    dump = subprocess.run(["otool", "-X", "-s", "__TEXT", "__const", str(obj)],
                          check=True, capture_output=True, text=True, timeout=60).stdout
    # otool prints little-endian 32-bit words (a shorter group at the end): 61 09 62 5c -> "5c620961"
    want = [b for line in dump.splitlines() if "\t" in line
            for word in line.split("\t", 1)[1].split() for b in bytes.fromhex(word)[::-1]]
    p = parse(STRINGS)
    base = p.data["Ls"]
    got = [p.rodata[base + k] for k in range(len(p.rodata))]
    assert got == want


@pytest.mark.parametrize("bad", ['"\\q"', '"\\\'"', '"\\x123"', '"ok" junk', "unquoted", '"open'])
def test_strings_the_lifter_cannot_read_exactly_are_refused(bad):
    with pytest.raises(Unsupported):
        parse(f"\t.section __TEXT,__const\nLs:\n\t.ascii {bad}\n")

def test_loads_past_a_table_are_unknown_not_the_next_table():
    spec = FunctionSpec(name="f", category="bits", returns="uint32", tests=[], args=[Arg(name="x", type="uint32")])
    code = "_f:\n\tadr x8, La\n\tldr w0, [x8, #4]\n\tret\nLa:\n\t.long 1\nLb:\n\t.long 7\n"
    with pytest.raises(Unsupported, match="not concrete"):
        evaluate(spec, code, {"x": 0})


def test_data_addresses_are_symbolic():
    """The linker decides where tables go: a label's own page + offset is exact; anything else is unknown."""
    spec = FunctionSpec(name="f", category="bits", returns="uint32", tests=[], args=[Arg(name="x", type="uint32")])
    tables = "\t.section __TEXT,__const\nLa:\n\t.long 1\nLb:\n\t.long 7\n"
    exact = "_f:\n\tadrp x8, Lb@PAGE\n\tadd x8, x8, Lb@PAGEOFF\n\tldr w0, [x8]\n\tret\n" + tables
    assert evaluate(spec, exact, {"x": 0}) == 7
    for body in ("adrp x8, La@PAGE\n\tldr w0, [x8, Lb@PAGEOFF]",  # one label's page + another's offset
                 "adr x8, La\n\tadr x9, Lb\n\tsub w0, w9, w8",       # the distance between two tables
                 "adr x8, La\n\tand w0, w8, #0xfff"):                 # address bits
        with pytest.raises(Unsupported, match="not concrete"):
            evaluate(spec, f"_f:\n\t{body}\n\tret\n" + tables, {"x": 0})


def test_clang_vector_constants_lift_like_the_cpu():
    """clang -O3 of the C sum_digits rewrite: literal16 tables, umull/umull2, uzp2, ushl."""
    from armtune.verify.smt import Machine  # noqa: F401  (the module, not the class, is under test)
    spec = load_spec("sum_digits")
    code = asm("sum_digits_c_O3")
    for a in [t.args for t in spec.tests] + generate_inputs(spec, 40, seed=5):
        assert evaluate(spec, code, a) == sum(map(int, str(a["n"])))


# --- the lifter agrees with the CPU

@pytest.mark.parametrize("spec", [s for s in SCALAR if s.name != "fib_mod"], ids=lambda s: s.name)
def test_lifted_clang_output_matches_the_cpu(spec):
    """Concrete runs of the lifted model of clang's -O0/-O2/-O3 output vs the real thing."""
    cfg = load_config()
    inputs = [t.args for t in spec.tests] + generate_inputs(spec, 12, seed=7)
    for opt in ("O0", "O2", "O3"):
        fn = load_function(baseline_dylib(spec, opt, cfg), spec)
        code = baseline(spec.name, opt)
        for a in inputs:
            assert evaluate(spec, code, a) == fn(**a), (opt, a)


MIX = FunctionSpec(name="mix", category="bits", returns="uint32", tests=[],
                   args=[Arg(name="x", type="uint32"), Arg(name="y", type="uint32")])


def test_lifted_instruction_mix_matches_the_cpu():
    """Bitfields, flags, wide multiplies, division, NEON, stack reloads of part of a word."""
    rng = random.Random(3)
    values = [0, 1, 2**31, 2**32 - 1, 0xff00, 7]
    cases = [{"x": x, "y": y} for x in values for y in values]
    cases += [{"x": rng.getrandbits(32), "y": rng.getrandbits(32)} for _ in range(60)]
    run = run_isolated(build_dylib(FIXTURES / "mix.s"), MIX, cases, timeout=10)  # hand-written: out of process
    assert run.ok, run.detail
    for a, got in zip(cases, run.outputs):
        assert evaluate(MIX, asm("mix"), a) == got, a


def test_saved_and_restored_callee_saved_register_is_fine():
    r = prove(MIX, asm("mix"), asm("mix"), timeout=60)
    assert r.verdict == "proved", r


# --- proofs

@pytest.mark.parametrize("name", ["abs_diff", "avg_floor", "bswap32", "bucket", "char_class", "clamp", "clz32",
                                  "ctz32", "div_round_up", "iabs", "is_power_of_two", "max3", "median3",
                                  "mod_floor", "mul_hi_u32", "next_power_of_two", "parity", "poly_eval",
                                  "popcount", "reverse_bits", "sat_add", "sign"])
def test_clang_O3_is_proved_equal_to_the_original(name):
    r = prove(load_spec(name), baseline(name, "O0"), baseline(name, "O3"), timeout=60)
    assert r.verdict == "proved", r


def test_correct_neon_popcount_is_proved():
    r = prove(load_spec("popcount"), baseline("popcount", "O0"), asm("popcount_correct"))
    assert r.verdict == "proved", r
    assert r.paths[0] == 33 and r.paths[1] == 1  # the C loop runs 0..32 times


def test_one_wrong_input_in_four_billion_is_found():
    r = prove(load_spec("popcount"), baseline("popcount", "O0"), asm("popcount_rare_bug"))
    assert r.verdict == "failed" and r.kind == "mismatch"
    assert r.args == {"x": 0xDEADBEEF} and r.expected == 24 and r.got == 0


def test_counterexample_is_real():
    spec = load_spec("clamp")
    r = prove(spec, baseline("clamp", "O0"), asm("clamp_hi_first"))
    assert r.verdict == "failed" and r.kind == "mismatch"
    x, lo, hi = r.args["x"], r.args["lo"], r.args["hi"]
    assert x >= lo > hi  # the only inputs where the two orders differ
    ref = load_function(baseline_dylib(spec, "O0", load_config()), spec)
    cand = run_isolated(build_dylib(FIXTURES / "clamp_hi_first.s"), spec, [r.args], timeout=10)
    assert ref(**r.args) == r.expected and cand.outputs == [r.got] and r.got != r.expected


def test_reading_the_undefined_upper_half_of_an_argument_fails():
    r = prove(load_spec("popcount"), baseline("popcount", "O0"), asm("popcount_abi_bug"))
    assert r.verdict == "failed" and r.kind == "abi"
    assert "upper 32 bits" in r.reason and "x0" in r.reason


def test_clobbering_a_callee_saved_register_fails():
    r = prove(load_spec("popcount"), baseline("popcount", "O0"), asm("popcount_clobbers_x19"))
    assert r.verdict == "failed" and r.kind == "callee_saved" and "x19" in r.reason


def test_unknown_for_arrays_unmodelled_code_and_timeouts():
    r = prove(load_spec("max_array"), "", "")
    assert r.verdict == "unknown" and "array" in r.reason

    fp = "_popcount:\n\tscvtf\ts0, w0\n\tfcvtzu\tw0, s0\n\tret\n"
    r = prove(load_spec("popcount"), baseline("popcount", "O0"), fp)
    assert r.verdict == "unknown" and "not modelled" in r.reason

    # Division by 100 vs clang's multiply-and-rotate divisibility test: too hard for Z3 in 2s.
    r = prove(load_spec("is_leap_year"), baseline("is_leap_year", "O0"), baseline("is_leap_year", "O3"), timeout=2)
    assert r.verdict == "unknown" and "time" in r.reason


def test_runaway_loop_hits_the_step_budget():
    hang = asm("popcount_hang")
    r = prove(load_spec("popcount"), baseline("popcount", "O0"), hang, timeout=20, max_steps=5000)
    assert r.verdict == "unknown" and "instructions executed" in r.reason


def test_smt_check_runs_in_a_child_process():
    spec = load_spec("popcount")
    assert reference_asm(spec).read_text().count("_popcount:") == 1
    assert smt_check(spec, FIXTURES / "popcount_correct.s", timeout=60).verdict == "proved"
    r = smt_check(spec, FIXTURES / "popcount_rare_bug.s", timeout=60)
    assert r.verdict == "failed" and r.args == {"x": 0xDEADBEEF}


@pytest.mark.parametrize("directive", [".rept 0\n\tcnt v0.8b, v0.8b\n\t.endr", ".if 0\n\tcnt v0.8b, v0.8b\n\t.endif",
                                       ".set N, 3", ".inst 0x0e205800", ".macro m\n\t.endm"])
def test_directives_that_change_the_code_make_the_verdict_unknown(directive):
    code = f"_popcount:\n\tfmov s0, w0\n\t{directive}\n\tuaddlv h0, v0.8b\n\tfmov w0, s0\n\tret\n"
    with pytest.raises(Unsupported, match="directive"):
        parse(code)


def test_code_hidden_by_rept_is_not_proved():
    """The assembler drops the cnt (checked with objdump); proving it would be a false proof."""
    r = prove(load_spec("popcount"), baseline("popcount", "O0"), asm("popcount_rept_hidden"))
    assert r.verdict == "unknown" and ".rept" in r.reason


def test_code_outside_the_text_section_is_not_modelled():
    with pytest.raises(Unsupported, match="only read-only __TEXT"):
        parse("\t.section\t__DATA,__data\n_popcount:\n\tret\n")


def test_writing_the_reserved_platform_register_fails():
    r = prove(load_spec("popcount"), baseline("popcount", "O0"), asm("popcount_clobbers_x18"))
    assert r.verdict == "failed" and r.kind == "callee_saved" and "x18" in r.reason and "reserved" in r.reason


# --- division by a constant

def test_magic_divisor_condition_is_exact_where_it_accepts():
    """Brute force over every 8-bit x: an accepted (M, s) really divides by d; most are refused."""
    from armtune.verify.smt import MagicDivision

    accepted = 0
    for s in range(1, 14):
        for m in range(1, 1 << 10):
            d = MagicDivision.divisor(m, s, 8)
            if d is None:
                continue
            accepted += 1
            assert all((x * m) >> s == x // d for x in range(256)), (m, s, d)
    assert accepted > 50
    assert MagicDivision.divisor(0xCCCCCCCD, 35, 32) == 10  # clang's x / 10
    assert MagicDivision.divisor(0xCCCCCCCC, 35, 32) is None  # one off: wrong for x = 10


def test_magic_multiply_becomes_a_division():
    import z3

    from armtune.verify.smt import INIT, Machine, State

    st = State()
    st.x, st.v, st.sp = list(INIT["x"]), list(INIT["v"]), INIT["sp"]
    code = ("_f:\n\tmov w10, #52429\n\tmovk w10, #52428, lsl #16\n\tumull x11, w8, w10\n"
            "\tlsr x11, x11, #35\n\tmov w9, #10\n\tmsub w12, w11, w9, w8\n\tret\n")
    m = Machine(parse(code), INIT["sp"])
    for i in range(6):
        m.step(st, i)
    x = z3.Extract(31, 0, INIT["x"][8])
    assert z3.is_true(z3.simplify(st.x[11] == z3.ZeroExt(32, z3.UDiv(x, 10))))
    assert z3.is_true(z3.simplify(z3.Extract(31, 0, st.x[12]) == x - 10 * z3.UDiv(x, 10)))


@pytest.mark.parametrize("name", ["count_digits", "sum_digits"])
def test_digit_loops_with_magic_division_are_proved(name):
    r = prove(load_spec(name), baseline(name, "O0"), baseline(name, "O3"), timeout=60)
    assert r.verdict == "proved", r


def test_a_wrong_magic_constant_is_never_proved():
    wrong = baseline("sum_digits", "O3").replace("#52429", "#52428")  # 0xcccccccc: x / 10 off for x = 10
    assert wrong != baseline("sum_digits", "O3")
    r = prove(load_spec("sum_digits"), baseline("sum_digits", "O0"), wrong, timeout=15)
    assert r.verdict != "proved"
