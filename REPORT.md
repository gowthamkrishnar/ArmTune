# ArmTune: verified LLM-written ARM64 assembly

Technical report, November 2026. Status: the system is complete. The full experiment sweep has
not been run, so the experimental results below come from a small sample and are labelled as such.

## 1. Question

Can an LLM, given a small C function and the assembly `clang -O3` makes from it, write ARM64
assembly that is faster on Apple Silicon, and how do we know its version is correct? A
speedup is only worth reporting if the code is right. The second question turned out to be the
harder one.

## 2. Setup

**Benchmark.** 40 C functions, 8 in each of five categories: arithmetic, branches, loops,
arrays and bit manipulation. Each has a spec with its signature, the input ranges where the C
is free of undefined behaviour (so the original is a valid reference everywhere in range), and
5–10 hand-checked test cases. clang builds every function at -O0, -O2 and -O3, and all three pass
the tests.

**Agent loop.** The model gets the C source, the input ranges, clang's -O3 assembly and notes
on the Apple arm64 calling convention, and returns assembly. Each reply is assembled, checked
and timed. The model is then told what went wrong (assembler error, failing input, proof
failure) or how fast it was, and tries again: up to 5 rounds, stopping after 2 rounds without
a gain above 2%. Every attempt is logged to SQLite. The adapter supports Claude, Gemini and
OpenAI models.

**Safety.** Model output never runs in ArmTune's own process. A candidate is rejected if it
contains system calls or includes files, and its library must import no symbols and export
only the expected function. It then runs in a child process with a timeout.

## 3. Checking a candidate

1. **Assemble** into a shared library.
2. **Fixed tests** from the spec.
3. **Fuzzing**: 10,000 inputs inside the spec's ranges, edge values first (0, the bounds, ±1,
   INT_MIN/INT_MAX, empty arrays). A mismatch is shrunk to a small counterexample.
4. **Z3 proof**: equal to the original for every input in range.

Each candidate gets a verdict: **proved**, **tested-only** (passed 1–3, no proof either way) or
**failed**.

### 3.1 The proof

ArmTune lifts both versions from ARM64 assembly into Z3 bit-vector terms by symbolic
execution. The original is clang -O0 of the C, a literal translation; the candidate is the model's
`.s` file. A conditional branch forks the execution, and each side is followed only if Z3 finds
an input in range that reaches it. So a loop with a bounded trip count, such as popcount's 0–32
iterations, unrolls exactly as far as it can run. Z3 is then asked for an input where the two
return values differ.

The proof also checks two things that testing cannot:

- **Undefined argument bits.** In the Apple arm64 ABI the upper 32 bits of a register holding a
  32-bit argument are undefined. The test harness happens to pass zeros, so a candidate that
  reads `x0` instead of `w0` passes every test. The proof gives the candidate arbitrary upper
  bits and the original clean ones.
- **Callee-saved state.** x19–x29, d8–d15 and sp are restored, x18 (reserved on Apple
  platforms) is untouched, and the candidate returns to its caller, for any argument bits.
- **Only code the CPU runs.** Assembler directives that can change the emitted code (`.rept`,
  `.if`, `.macro`, `.inst`, data) make the verdict unknown. A code review found the first version
  skipped them, so `.rept 0` around an instruction could hide it from the CPU but not the proof.

A counterexample from Z3 is re-run on the CPU before the candidate is called wrong. If it does
not reproduce, the verdict falls back to tested-only.

**Making the queries tractable.** Bit-blasting multipliers and dividers is where SAT solvers
struggle. Two cheap, sound stages run first:

| Technique | Example | Before | After |
|---|---|---|---|
| Polynomial normal form (constant shifts as multiplications, `a - b` instead of `a + ~b + 1`) | `poly_eval`: `(3x−5)·x + 7` vs `3x² − 5x + 7` | no answer in 15 min | 4 ms |
| Shared multiply/divide as uninterpreted functions | `mod_floor`: both compute `a − (a/b)·b` | 381 s | 0.1 s |
| One merged query first, then one query per pair of paths | `median3` | 9.6 s | 1.2 s |
| Stack stores remembered as whole words, not bytes | -O0 code that spills to the stack | split 8-bit arithmetic | original terms |
| Compiler division-by-constant turned back into division (below) | `sum_digits`: `n / 10` vs `(n · 0xcccccccd) >> 35` | no answer in 60 s | 0.4 s |

**Division by a constant.** clang computes `x / 10` as the top bits of `x · 0xcccccccd` shifted
right by 35, and Z3 cannot relate that to a division in reasonable time. The lifter recognises
a multiply-high of a zero-extended value by a constant and rewrites it to `x / d`, but only when
a theorem of Granlund and Montgomery (1994) guarantees the two are equal for every n-bit `x`:
with `e = M·d − 2^s`, `0 ≤ e` and `(2^n − 1)·e < 2^s`. That is exact integer arithmetic on the
constants, so a rewrite never changes a value. A wrong constant fails the check and is left
as a multiplication, so the code is never proved wrongly. A test tries about 13,000 (M, s) pairs at
8 bits and checks every pair the condition accepts against all 256 inputs. Signed division and the
multiply-and-rotate divisibility test (`is_leap_year`) are not covered yet.

**Trusting the lifter.** A proof is only as good as the model of the instructions. The lifter is
tested in two ways:

- **Against the real CPU:** for each clang -O0/-O2/-O3 baseline of the 32 integer-argument
  functions, the lifted model is run concretely on the spec tests plus random inputs and
  compared with the hardware. The same is done for a fixture of instructions clang does not emit
  here (bitfields, flags, 128-bit multiplies, division, NEON, partial stack reloads). There
  have been no mismatches.
- **Against clang's own output:** `armtune prove` proves clang's -O2 and -O3 output equal to its
  -O0 output, on code the lifter's author did not write.

## 4. Results

### 4.1 What the proof covers (clang -O2/-O3 vs the original)

80 proofs (40 functions × 2 levels): **52 proved, 28 unknown, 0 failed.**

| Group | Proved | Not proved, and why |
|---|---|---|
| Loop-free functions (17) | 16 | `is_leap_year`: `y % 100` vs clang's multiply-and-rotate divisibility test; no answer in 15 min |
| Bounded loops | 10: popcount, parity, clz32, ctz32, reverse_bits, is_power_of_two, next_power_of_two, count_digits, sum_digits, reverse_digits | gcd, collatz_steps, fib_mod: trip count not bounded within the budget; isqrt: over 4,000 paths; pow_u32: terms too large |
| Arrays (8) | 0 | memory beyond the stack is not modelled |

The two levels agree for every function. The proofs take a median of under 0.2 s; the slowest
proved one is reverse_digits at about 23 s. The three digit loops depend on the division
rewrite in section 3.1: without it, sum_digits and reverse_digits were unknown at 60 s and
count_digits took about 40 s (now 0.2 s).

### 4.2 Bugs only the proof finds

Three hand-written popcount candidates pass all fixed tests and 10,000 fuzzed inputs:

| Candidate | Bug | Proof result |
|---|---|---|
| `popcount_rare_bug.s` | returns 0 for x = 0xdeadbeef only | Z3 finds x = 3735928559; the CPU confirms 0 instead of 24 |
| `popcount_abi_bug.s` | counts all 64 bits of x0 | reads undefined upper argument bits |
| `popcount_clobbers_x19.s` | uses x19 without saving it | does not preserve x19 |

Fuzzing still matters: `max_array_wrong.s` skips the last element when n is odd, passes every
fixed test, and fuzzing shrinks it to `max_array(a=[0, 0, 1]): expected 1, got 0`.

### 4.3 The agent (sample only)

Gemini 3.8 Flash on the free tier; no Claude key was available.

| Function | Runs | Best verified result |
|---|---|---|
| popcount | 4 | **9.5–9.6×** faster than clang -O3, every time, all proved |
| clamp | 1 complete | 1.00× (a tie: clang's `cmp`/`csel` is already minimal) |

The popcount win is the expected one. clang -O3 keeps the C's bit-by-bit loop, and the model
replaces it with the NEON byte count (`cnt`) and a horizontal add. That is 0.68 vs 6.48 ns per
call, measured round-robin in one process. All 14 logged attempts were proved equal by Z3,
so there were no false passes in the sample.

The sample is too small to answer the SPEC's experiment questions: whether feedback helps, how
many rounds are worth it, wins per category, and which model is best. The runner
(`experiments/run_all.py`, 200 runs, up to 1,040 LLM calls) and the report (`armtune report`) are
built and tested on synthetic data. Gemini's free tier allows only a few dozen calls a day, so the
sweep needs a paid key.

## 5. Timing

A generated C driver per function holds 1,024 fixed inputs; 64 inputs were too few, because the
branch predictor learned them. The driver calibrates batches to about 0.2 ms, samples candidate
and baseline round-robin in one process on a performance core, and reports the median over 3
processes. The speedup ratio repeats within about 2%. Absolute ns/call moved by up to 2× between
sessions on battery, so only ratios are compared. Calls go through a function pointer, so
functions that take a few cycles (0.5–1.5 ns) mostly measure call overhead. That is the floor:
the popcount candidate sits on it.

## 6. Limitations

- **Experiments not run.** The headline numbers on feedback, rounds, categories and models do
  not exist yet.
- **Proof coverage.** Arrays are not modelled. Unsigned division by a constant is handled
  (section 3.1), but signed division by a constant and the multiply-and-rotate divisibility test
  are not, so `is_leap_year` stays unknown. Floating point and calls are out of scope.
- **What "proved" assumes.** The lifter's semantics are tested against the CPU but not formally
  verified. The reference is clang -O0, so a clang -O0 miscompile would go unnoticed. The ABI
  checks cover the argument registers, callee-saved registers, sp and the return address; they
  do not cover memory outside the stack frame (stores there make the verdict unknown) or timing
  side effects.
- **One machine, one compiler**: Apple clang 21 on one Apple Silicon Mac.

## 7. Next steps

1. Run the sweep with a paid key and at least two models, then regenerate the report.
2. Extend the division rewrite (unsigned multiply-high is done) to signed division and to the
   multiply-and-rotate divisibility test, for `is_leap_year`.
3. Model memory for array arguments as a Z3 array over a symbolic buffer of bounded length.
4. For one-argument functions, exhaustive checking of all 2³² inputs on the CPU (about 10 s per
   function) as a second, lifter-free proof.

## 8. Beyond the benchmark: real projects

`armtune scan` and `armtune optimize` run the same loop on functions from any C project.

- **Finding functions:** they are found from clang's JSON AST. Typedefs are resolved to canonical
  types, and every function that doesn't qualify is listed with the reason.
- **Writing specs:** each spec comes from the code. Ranges default to the full type, and the test
  cases are the original's own results.
- **The undefined-behaviour check:** this check matters most for code ArmTune didn't write. The
  original is fuzzed in a build that traps on undefined behaviour, and any input that traps is
  reported, so the person narrows the ranges. Without it a signed overflow in the original would
  make it an invalid reference.
- **Proposals:** only results that are proved and faster are proposed, as a `.s` file plus a patch.
  On a sample project, the NEON version of a bit-counting loop was proposed at 9.5×; the patch
  applied, the program built with the assembly in place of the C, and gave the right results.

Limits for real code:
- Static functions are skipped (no symbol to replace).
- Functions that need project-specific compiler flags to build alone are skipped.
- Isolated timing ignores inlining.

## 9. Reproducing

```bash
make setup                                       # check the Mac, install, build baselines, end-to-end check
.venv/bin/armtune prove                          # section 4.1
.venv/bin/armtune verify popcount tests/fixtures/popcount_rare_bug.s   # section 4.2
.venv/bin/armtune run popcount                   # section 4.3 (needs a key in .env)
.venv/bin/python experiments/run_all.py          # the sweep (long; resumable)
.venv/bin/armtune report                         # every chart and table from the database
```
