# ArmTune

An LLM agent that tries to beat `clang -O3` on small C functions for Apple Silicon. The model
writes either a C rewrite or ARM64 assembly. Every attempt is tested, fuzzed and, where possible,
proved equal to the original before it counts. See [SPEC.md](SPEC.md) for the
plan and [REPORT.md](REPORT.md) for the technical report.

## Results so far

**39 benchmark functions, rewritten in C** (full table: [results/claude_c/RESULTS.md](results/claude_c/RESULTS.md)):

| | Model writes C | Model writes assembly |
|---|---|---|
| Really faster than clang -O3 (by over 2%) | **24 of 39** | 24 of 39 |
| Proved equal by Z3 during the run | 21 | 21 |
| Proved now, with the later checks below | **28 of 39** | not re-checked |
| Geometric mean speedup | 2.48× | 2.10× |
| The same without `fib_mod` and `collatz_steps` | 1.86× | 1.78× |
| Wrong answers, all caught by the checks | 1 of 139 rounds | 0 of 123 rounds |

- **14 functions are both proved and really faster**, including `parity` (9.6×),
  `next_power_of_two` (9.5×), `isqrt` (8.7×) and `clz32` (6.4×).
- **The extreme cases are better algorithms**, not clever instructions: `fib_mod` (8455×) replaces
  a loop of up to 100,000 steps with table lookups, and `collatz_steps` (31×) jumps at least 13 steps at once.
- **28 proved** = 21 by Z3 in the run, `char_class` by Z3 after string tables were supported, and 6
  by comparing every possible input (`armtune exhaust`). The other 11 passed the tests and fuzzing
  only: 8 take arrays and 3 take two numbers.
- **C wins where a better algorithm exists. Assembly wins on three array loops** (`sum_array`,
  `sum_abs`, `count_equal`).

**Other results**

- **`popcount`: 9.6× faster**, found by Gemini 3.8 Flash in its first round and proved for all 2³²
  inputs. clang keeps the C's bit-by-bit loop; the model uses the NEON byte count.
- **Real code:** of 11 functions from SQLite, Linux, musl, xxHash and MurmurHash3, 3 are proved and
  faster, the best `sqlite3VarintLen` at 3.47× ([real_world/RESULTS.md](real_world/RESULTS.md)).
- **Z3 proves clang's own -O2/-O3 output equal to the original** for 26 of the 40 benchmark
  functions (52 of 80 proofs), including 16 of the 17 loop-free ones.
- **The proof catches bugs testing misses.** Three hand-written candidates with planted bugs pass
  every fixed test and 10,000 fuzzed inputs, and fail the proof: one wrong only for
  x = 0xdeadbeef, one reading undefined argument-register bits, one clobbering a callee-saved register.

**How to read these numbers**

- **They are throughput:** independent calls that the core overlaps. When each call waits for the
  one before, gains differ: `popcount` drops from 9.6× to about 1.6×.
- **The model in the 39-function runs was a Claude Code session**, not an API model. Before the C run it
  had already written assembly for all 39 functions ([protocol](results/claude_c/PROTOCOL.md)).
- **`max3` is not counted as faster.** It measured 1.32× in the C run, but its code is the same as
  clang's.
- **Not yet measured:** the experiment sweep (does feedback help, how many rounds, which model).
  The runner and report are built; the sweep needs a paid API key. See [REPORT.md](REPORT.md),
  section 4.3.

Benchmark: 40 functions, 8 per category (arithmetic, branches, loops, arrays, bits).

## Setup

Needs an Apple Silicon Mac with Xcode Command Line Tools (`xcode-select --install`) and
Python 3.11+. From a fresh clone:

```bash
make setup
```

That checks the Mac, creates `.venv`, installs ArmTune, creates `.env` from `.env.example`, builds
every clang baseline and runs one end-to-end check: a known-good candidate is assembled, tested,
fuzzed, proved and timed against clang -O3. No API key is needed for any of that. To run the
agent, put a key in `.env` (`ANTHROPIC_API_KEY`, `GEMINI_API_KEY` or `OPENAI_API_KEY`;
`pip install -e '.[openai]'` for OpenAI models).

Other targets: `make test` (harness tests, about 5 minutes), `make smoke` (the end-to-end check),
`make report`, `make prove`, `make dashboard`.

## Optimise your own C code

```bash
.venv/bin/armtune scan path/to/project              # which functions ArmTune can work on, and why not the rest
.venv/bin/armtune optimize path/to/project          # optimise them; propose only proved, faster assembly
.venv/bin/armtune optimize src/hash.c --function mix32 --rounds 3
```

`scan` reads clang's AST of every `.c` file and sorts the functions:

- **Ready:** it takes and returns 32/64-bit integers (or read-only `int32_t` arrays with a
  length), and calls nothing.
- **Skipped, with the reason:** it uses globals, static state, floating point or inline assembly.

For each ready function it writes, under `<project>/.armtune/`:
- **`src/<name>.c`:** the function on its own, with its file's `#include` and `#define` lines.
- **`specs/<name>.yaml`:** types from the code, full input ranges, and test cases that are the
  original's own results.

It then fuzzes the original built with `-fsanitize=undefined` set to trap. If any input in range
has undefined behaviour (say `a + b` overflowing), the function is marked **needs input ranges**,
with the input that failed. Narrow the ranges in its spec and scan again; your ranges are kept.

`optimize` runs the agent loop on every ready function. A result is proposed only if Z3 proves it
equal to the original and it is faster than clang -O3. A proposal is:
- **`.armtune/out/<name>.s`:** the assembly.
- **`.armtune/out/<name>.patch`:** wraps the C definition in
  `#if !(… defined(ARMTUNE_ASM))`, so building with `-DARMTUNE_ASM` and the `.s` file swaps it in.

`.armtune/report.md` lists every function and what happened to it. ArmTune never edits your
files. Your project's code also always runs in a child process, original included.

Measure in your own program before adopting a proposal. ArmTune times calls through a function
pointer; a small C function that the compiler inlines into its callers can beat a call to
assembly in place.

## Hosted dashboard (Docker, Fly.io)

`app/dashboard.py` is a password-protected web dashboard: a small FastAPI server and one
hand-built page (`app/static/`), laid out like a reference manual. It has four sections:

- **A1 Overview:** the best verified result against clang -O3, the benchmark at a glance, and
  how an answer is checked.
- **A2 Function map:** the 40 functions as a die map, coloured by Z3's verdict. Open one to read
  its C beside clang's assembly.
- **A3 Agent runs:** every run, round by round: speedup bars, the model's assembly beside
  clang's, the feedback it got, and its full reply.
- **A4 Proof checker:** paste assembly, or pick one of the example bugs, and Z3 proves it right
  or wrong, live.

It runs in a Linux container, so it shows what this Mac produced and runs only the Z3 proof.
Assembling, tests, fuzzing and timing need macOS. The checker runs one proof at a time, with a
30 s limit and a 20 KB cap. Signing in sets an HttpOnly, SameSite=Strict cookie for 12 hours,
signed with a key derived from the password, so changing the password signs everyone out.

```bash
make dashboard        # build and run it in Docker at http://localhost:8080 (no password locally)
```

To host it on Fly.io (first time):

```bash
brew install flyctl
```
```bash
fly auth login
```
```bash
fly launch --no-deploy --copy-config --name <pick-a-name>
```
```bash
fly secrets set ARMTUNE_DASHBOARD_PASSWORD='<a long password>'
```
```bash
fly deploy
```

After new runs, `armtune report` (if you want fresh charts) and `make deploy` update the hosted
copy. The image holds the database, proofs, charts, benchmark specs and baselines. `.env` and
your API keys are excluded by `.dockerignore`. Without a password set, the hosted dashboard stays
locked. It sleeps when idle (`auto_stop_machines`), so it costs nothing between visits.

## Demo

The demo runs from the command line and needs no API key. A correct candidate is proved; one that
is wrong for a single input passes the tests and fuzzing, and Z3 catches it:

```bash
.venv/bin/armtune verify popcount tests/fixtures/popcount_correct.s
.venv/bin/armtune verify popcount tests/fixtures/popcount_rare_bug.s
```

[DEMO.md](DEMO.md) has a two-minute script. `make dashboard` starts the web dashboard.

## Usage

```bash
.venv/bin/armtune run popcount                           # agent loop (up to 5 rounds), logged to results/armtune.db
.venv/bin/armtune run popcount --single-shot             # one attempt, no feedback
.venv/bin/armtune run popcount --target c                # the model writes C, compiled with clang -O3
.venv/bin/armtune run gcd --model gemini:<model> --rounds 10
.venv/bin/armtune bench --baseline                       # build -O0/-O2/-O3 baselines, run spec tests
.venv/bin/armtune bench gcd popcount                     # time the baselines (median ns/call)
.venv/bin/armtune verify max_array my_max.s              # assemble + fixed tests + 10,000 fuzzed inputs + Z3 proof
.venv/bin/armtune exhaust isqrt results/claude_c/best/isqrt.c  # verify, then compare every possible input
.venv/bin/armtune prove                                  # Z3: clang -O2/-O3 output vs the original (checks the lifter)
.venv/bin/armtune recheck                                # re-check every logged tests-passed attempt; count false passes
.venv/bin/armtune bench popcount --candidate my_pop.s    # verify, then time against clang -O3
.venv/bin/pytest                                         # harness tests
.venv/bin/python experiments/run_all.py --dry-run        # the experiment plan (configs/experiments.yaml)
.venv/bin/python experiments/run_all.py                  # run it: many LLM calls + local checks; resumable
.venv/bin/armtune report                                 # every chart and table, from the database
```

Baseline assembly is written to `benchmarks/baselines/<name>.<opt>.s`.

## The agent loop

`armtune run NAME` sends the model the C source, its input ranges, the clang -O3 assembly and
Apple arm64 ABI notes, and asks for faster assembly. Each round's reply is checked (below);
the model gets back the assembler error, the failing input with expected vs got, the bug the
proof found, or "correct but X% slower/faster than clang -O3", and tries again. The best verified version is
saved to `results/best/`. The run stops after `max_rounds`, or after `patience` (2) rounds
without beating the best by more than `min_gain` (2%, above timing noise).

Every attempt is logged to `results/armtune.db` (SQLite: `runs` and `attempts` tables), with
the assembly, the model's reply, the status, the verdict (proved / tested-only / failed), the
speedup, tokens and cost. `armtune recheck` checks every attempt that passed the fixed tests again
with fuzzing and SMT, records the result in a `rechecks` table, and counts the false passes:
attempts that passed the tests but are wrong.

Models: Claude by name (`claude-opus-5-5`, the default), Gemini by name (`gemini-...`) or as
`gemini:<model>`, OpenAI as `openai:<model>`. Claude prices are built in; add other prices
under `prices` in the config. `effort` and `fallbacks` apply to Claude only. For Claude, server-side
refusal fallback is on (`fallbacks: true`): if the model declines, another model answers, and
the attempt records `served_model` and `fallback_used` so those rounds can be excluded from
per-model comparisons.

LLM output never runs unchecked. Before a candidate is executed it must not contain system
calls or `.include`/`.incbin`, and its library must import no symbols at all and export only
the expected function.

## Experiments and the report

`configs/experiments.yaml` defines the SPEC's experiments as arms that override the default
config: **feedback** (single-shot vs a 5-round loop), **rounds** (one 10-round run per function
with no early stop, read off at rounds 1, 3, 5 and 10) and **models** (one arm per model).
`experiments/run_all.py` runs every (arm, function, repeat) as an agent run tagged
`experiment/arm#repeat` in the `runs` table. Finished runs are skipped, so an interrupted sweep
resumes; three errors in a row (no key, quota) stop it. With 40 functions the full plan is 200
runs and up to 1,040 LLM calls, each followed by verification, a Z3 proof and timing on this Mac,
so start with `--dry-run`, `--only` and `--functions`. The models arm needs a key for each model
(Claude needs `ANTHROPIC_API_KEY`).

`armtune report` reads only the database and regenerates `results/report/` (`report.md` and one
PNG per experiment) and `results/examples/`:

1. **Does feedback help?** correct and correct-and-faster rate per arm.
2. **How many rounds?** the best result within the first k rounds.
3. **Are tests enough?** of the attempts that passed the fixed tests, the share later shown wrong by
   fuzzing or by the proof (attempts logged before SMT count with their `armtune recheck` result).
4. **Where does the agent win?** per function, the loop's best vs clang -O3: faster, tie (within
   `min_gain`), slower, or no correct version, per category.
5. **Which model?** verified functions, median speedup, tokens and cost per verified function.

It also fills in the SPEC's headline sentence, and writes the 3–5 biggest verified wins (one per
function, proved ones first) as side-by-side clang -O3 vs agent assembly.

## How a candidate is checked

1. **Assemble** with clang into a `.dylib`. Assembler errors are reported verbatim.
2. **Fixed tests** from the spec, compared with the expected values.
3. **Fuzzing**: 10,000 inputs (edge-value combinations first, then random values biased
   toward small numbers and powers of two, always inside the spec's ranges), compared with
   the original C. A mismatch is shrunk to a small counterexample, for example
   `max_array(a=[0, 0, 1]): expected 1, got 0`.
4. **Z3 proof** (`armtune/verify/smt.py`): is the candidate equal to the original for *every*
   input in range? The verdict is **proved**, **tested-only** (no proof either way) or
   **failed**.
5. **Every input** (optional, `armtune exhaust`, `armtune/verify/exhaustive.py`): when the inputs
   can be counted, up to one full 32-bit argument (about 4.3 billion), compare them all in a
   locked-down child process. If the candidate builds a table on its first call, it is checked in
   both directions, and the table must be the same after the first call and at the end. That assumes
   the table does not change and change back in between.

A C rewrite (`--target c`) is linted and compiled with clang -O3 first. The checks then run on the
compiled assembly.

### The proof

Both versions are lifted from ARM64 assembly into Z3 bit-vector terms by symbolic execution: the
original is clang -O0 of the C (a literal translation), the candidate is the `.s` file. A
conditional branch forks; a side is only followed if Z3 says some input in range reaches it, so a
loop with a bounded trip count (popcount's 0–32 iterations) is unrolled exactly as far as it can
run. Then Z3 looks for an input where the results differ. Three things are proved:

- **Same result** for every input in the spec's ranges. A counterexample is re-run on the CPU
  before the candidate is called wrong (if it does not reproduce, the verdict is tested-only).
- **No reliance on undefined bits.** In the Apple arm64 ABI the upper 32 bits of a register holding
  a 32-bit argument are undefined. The harness happens to pass zeros, so a candidate that uses
  `x0` instead of `w0` passes every test; the proof gives those bits arbitrary values.
- **Callee-saved registers** (x19–x29, d8–d15, sp) are restored, the platform register x18
  (reserved on Apple platforms) is untouched, and it returns to its caller.

The lifter reads the `.s` text, so any assembler directive that could change the emitted code
(`.rept`, `.if`, `.macro`, `.set`, `.inst`, data, other sections) makes the verdict unknown rather
than being skipped: a `.rept 0` around an instruction would otherwise hide it from the CPU but not
from the proof (`tests/fixtures/popcount_rept_hidden.s`).

`tests/fixtures/` has one candidate for each: `popcount_rare_bug.s` is wrong only for
x = 0xdeadbeef, `popcount_abi_bug.s` counts all 64 bits of x0, `popcount_clobbers_x19.s` uses x19
as scratch. All three pass the fixed tests and 10,000 fuzzed inputs; the proof fails all three.

Before the expensive bit-level query, two cheap sound stages try to prove equality: polynomial
normal form (so `(3x - 5)·x + 7` equals `3x² - 5x + 7` without a multiplier circuit), then
multiplication and division as uninterpreted functions when both sides share them.

The verdict is **unknown** (so tested-only) for array arguments (memory is not modelled beyond
the stack), instructions the lifter does not model (floating point, calls), loops whose trip count
Z3 cannot bound within the budget (gcd, collatz), and queries that time out (`smt_timeout_seconds`,
60 s). Division by a constant is the classic hard case: clang writes `x / 10` as
`(x · 0xcccccccd) >> 35`. The lifter turns that pattern back into `x / 10`, but only when the
Granlund–Montgomery condition on the constants proves the two equal for every input, so the
digit loops are proved. Signed division and the multiply-and-rotate divisibility test are not
covered: `is_leap_year` (`y % 100`) was still unknown to Z3 after 15 minutes, though its best C
rewrite has since been checked on every input.

The lifter itself is tested against the CPU: every clang -O0/-O2/-O3 baseline of the 32
integer-argument functions, plus a fixture of instructions clang does not emit here (bitfields,
flags, wide multiplies, NEON), run concretely through the lifted model and compared with the real
result. `armtune prove` proves clang's own output equal to the original, which checks the
lifter on code it did not write.

Candidate code only ever runs in a child process with a timeout, so crashes and infinite
loops are reported as failures instead of killing ArmTune.

## How timing works

`armtune/bench.py` generates a C driver per function with 1024 fixed inputs baked in. It
`dlopen`s every library being compared, picks a batch size so each sample takes about
0.2 ms (well above `mach_absolute_time`'s resolution), and takes samples round-robin across
the libraries in one process. The result is the median ns/call over 3 separate processes.
Candidate and baseline are always timed together, so the speedup ratio is the reliable number:
it reruns within about 2%, even on battery. Absolute ns/call depends on the Mac's power state
(battery, Low Power Mode, thermals) and can shift by 2x between sessions, so plug in before
comparing absolute numbers across runs.

Floor: every call goes through a function pointer, so the cheapest functions (a few cycles,
0.5–1.5 ns depending on power state) mostly measure call overhead. Improvements smaller than
that are hard to see.

`tests/fixtures/` holds hand-written candidates used by the tests: a correct NEON
`popcount` (about 7x faster than clang -O3), an unrolled `max_array` with a tail bug that
passes every fixed test, and ones that fail to assemble, crash or hang.

## Adding a benchmark function

1. `benchmarks/functions/<name>.c` — integer / `const int32_t *` args, integer return,
   no undefined behaviour for any input in the spec's ranges.
2. `benchmarks/specs/<name>.yaml` — signature, input ranges, 5–10 test cases
   (copy an existing spec; array length args are filled in automatically).
